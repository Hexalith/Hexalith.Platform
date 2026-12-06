#!/usr/bin/env python3
"""Rehearse the native K3s SQLite recovery path using only fresh synthetic data."""

import errno
import hashlib
import http.client
import json
import os
from pathlib import Path
import shutil
import socket
import sqlite3
import ssl
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager, closing


VERSION = "v1.36.7+k3s1"
BINARY_SHA256 = "4fb5ac92de0e3a374e84120d2b4b593aa70e2b48a15a5f75fe5b609bf056122f"
HOST, PORT = "192.0.2.1", 6443
ORIGIN = f"https://{HOST}:{PORT}"
CANARY = "s428-native-restore"
CANARY_URL = f"/api/v1/namespaces/{CANARY}/configmaps/{CANARY}"
NAMESPACES = ("user", "net", "mnt", "uts", "pid")


class LabError(Exception):
    pass


def require(condition, code):
    if not condition:
        raise LabError(code)


def run_command(*args, input_text=None, timeout=15, env=None):
    return subprocess.run(
        args, input=input_text, text=True, capture_output=True, check=True, timeout=timeout,
        env=env,
    ).stdout


def namespaces():
    return tuple(os.readlink(f"/proc/self/ns/{kind}") for kind in NAMESPACES)


def establish_fence(parent_namespaces):
    uid_map = Path("/proc/self/uid_map").read_text().split()
    require(os.getpid() == 1 and os.geteuid() == 0
            and len(uid_map) == 3 and uid_map[0] == "0" and uid_map[2] == "1",
            "lab-child-not-in-rootless-namespaces")
    require(len(parent_namespaces) == len(NAMESPACES), "invalid-parent-namespaces")
    require(all(child != parent for child, parent in zip(namespaces(), parent_namespaces)),
            "lab-namespaces-not-isolated")
    # K3s needs a writable /etc/rancher even without an agent. Never direct it to
    # the host /etc or expose host sockets under /run.
    for path in ("/etc", "/run"):
        run_command("mount", "-t", "tmpfs", "-o", "mode=0755", "tmpfs", path)
    run_command("hostname", "s428-native-restore-lab")
    run_command("ip", "link", "set", "lo", "up")
    run_command("ip", "addr", "add", f"{HOST}/32", "dev", "lo")
    assert_fenced()


def assert_fenced():
    links = json.loads(run_command("ip", "-j", "link", "show"))
    require([link["ifname"] for link in links] == ["lo"], "non-loopback-interface")
    for family, address in ((socket.AF_INET, "198.51.100.1"),
                            (socket.AF_INET6, "2001:db8::1")):
        with socket.socket(family, socket.SOCK_DGRAM) as witness:
            require(witness.connect_ex((address, 443)) == errno.ENETUNREACH, "external-route-present")


class Server:
    def __init__(self, binary, root):
        self.binary = str(binary)
        self.state = root / "state"
        self.config = root / "kubeconfig.yaml"
        self.log = root / "server.log"
        self.root = root

    def kubectl(self, *args, input_text=None, timeout=12):
        return run_command(self.binary, "kubectl", "--kubeconfig", str(self.config),
                           "--server", ORIGIN, "--request-timeout=5s", *args,
                           input_text=input_text, timeout=timeout,
                           env={**os.environ, "K3S_DATA_DIR": str(self.state)})

    @contextmanager
    def running(self):
        assert_fenced()
        flags = (
            "--config", "/dev/null", "--disable-agent", "--egress-selector-mode", "disabled",
            "--node-ip", HOST, "--advertise-address", HOST, "--bind-address", HOST,
            "--disable", "traefik,servicelb,metrics-server,local-storage,coredns",
            "--disable-network-policy", "--disable-cloud-controller",
            "--data-dir", str(self.state), "--write-kubeconfig", str(self.config),
            "--write-kubeconfig-mode", "0600",
        )
        with self.log.open("xb") as log:
            process = subprocess.Popen([self.binary, "server", *flags], cwd=self.root,
                                       stdout=log, stderr=log)
            startup_error = f"{self.root.name}-k3s-exited-before-ready"
            try:
                deadline = time.monotonic() + 60
                while True:
                    require(process.poll() is None, startup_error)
                    require(time.monotonic() < deadline, "k3s-ready-timeout")
                    if self.config.is_file():
                        try:
                            if self.kubectl("get", "--raw=/readyz", timeout=7).strip() == "ok":
                                break
                        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                            pass
                    time.sleep(0.5)
                require(json.loads(self.kubectl("get", "--raw=/version"))["gitVersion"] == VERSION,
                        "unexpected-k3s-version")
                yield self
            finally:
                if process.poll() is None:
                    process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)

    def ca(self):
        return self.state / "server/tls/server-ca.crt"

    def canary_access(self, token):
        tls = ssl.create_default_context(cafile=str(self.ca()))
        with closing(http.client.HTTPSConnection(HOST, PORT, context=tls, timeout=5)) as api:
            api.request("GET", CANARY_URL, headers={"Authorization": f"Bearer {token}"})
            with api.getresponse() as response:
                return response.status

    def await_canary_access(self, token, expected):
        for _ in range(25):
            status = self.canary_access(token)
            if status == expected:
                return
            require(status in (200, 403), "unexpected-canary-authentication")
            time.sleep(0.2)
        raise LabError("canary-authorization-not-enforced")

    def canary(self):
        return json.loads(self.kubectl("get", "--raw=" + CANARY_URL))

    def revoke(self, token):
        self.kubectl("-n", CANARY, "delete", "rolebinding", CANARY)
        # Authorization informer updates are asynchronous.
        self.await_canary_access(token, 403)


def seed(server):
    server.kubectl("create", "namespace", CANARY)
    server.kubectl("-n", CANARY, "create", "configmap", CANARY, "--from-literal=cut=synthetic")
    server.kubectl("-n", CANARY, "create", "serviceaccount", CANARY)
    server.kubectl("-n", CANARY, "create", "role", CANARY,
                   "--verb=get", "--resource=configmaps", "--resource-name", CANARY)
    server.kubectl("-n", CANARY, "create", "rolebinding", CANARY,
                   "--role", CANARY, "--serviceaccount", f"{CANARY}:{CANARY}")
    token = server.kubectl("-n", CANARY, "create", "token", CANARY, "--duration=20m").strip()
    require(bool(token), "missing-synthetic-token")
    return token


def snapshot(source, restored):
    source_dir = source.state / "server"
    restored_dir = restored.state / "server"
    (restored_dir / "db").mkdir(parents=True, mode=0o700)
    with closing(sqlite3.connect((source_dir / "db/state.db").as_uri() + "?mode=ro", uri=True)) as live:
        with closing(sqlite3.connect(restored_dir / "db/state.db")) as copied:
            live.backup(copied)
            require(copied.execute("PRAGMA integrity_check").fetchall() == [("ok",)],
                    "snapshot-integrity-failed")
            require(copied.execute("SELECT COUNT(*) FROM kine").fetchone()[0] > 0,
                    "snapshot-missing-k3s-state")
    shutil.copyfile(source_dir / "token", restored_dir / "token")
    # K3s rebuilds its TLS directory from the datastore bootstrap data and the
    # token. Keep the source CA out of that directory so the independent
    # comparison can detect a replacement CA rather than merely a copied file.


def rehearse(work):
    source = Server(work / "k3s", work / "source")
    restored = Server(work / "k3s", work / "restored")
    source.root.mkdir(mode=0o700)
    restored.root.mkdir(mode=0o700)
    with source.running():
        token = seed(source)
        expected = source.canary()
        source.await_canary_access(token, 200)
        snapshot(source, restored)
        expected_ca = source.ca().read_bytes()
        source.revoke(token)
    # Remove the source before booting the copy, to rule out accidentally
    # checking the original API/configuration and to model source loss.
    shutil.rmtree(source.root)
    with restored.running():
        actual = restored.canary()
        require(actual["metadata"]["uid"] == expected["metadata"]["uid"]
                and actual["data"] == expected["data"], "restored-canary-mismatch")
        require(restored.ca().read_bytes() == expected_ca, "restored-api-ca-mismatch")
        restored.await_canary_access(token, 200)
        restored.revoke(token)
        assert_fenced()
    return {
        "schemaVersion": 1,
        "status": "passed",
        "scope": "synthetic-native-k3s-sqlite-only",
        "version": VERSION,
        "binarySha256": BINARY_SHA256,
        "sourceRemovedBeforeRestoredBoot": True,
        "restoredApiReady": True,
        "restoredCanaryUidAndDataMatched": True,
        "restoredCaMatched": True,
        "preCutSyntheticGrantHttp": 200,
        "postCutSyntheticRevocationHttp": 403,
        "externalRouteAbsent": True,
        "rancherStarted": False,
        "productionInputsUsed": False,
    }


def main(argv):
    # No production kubeconfig, backups, targets or credentials can be supplied.
    if len(argv) == 1 and argv[0] not in ("-h", "--help"):
        with tempfile.TemporaryDirectory(prefix="s428-native-lab-") as tmp:
            work = Path(tmp)
            binary = work / "k3s"
            shutil.copyfile(argv[0], binary)
            require(hashlib.sha256(binary.read_bytes()).hexdigest() == BINARY_SHA256,
                    "k3s-binary-digest-mismatch")
            binary.chmod(0o700)
            env = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "HOME": tmp, "TMPDIR": tmp}
            return subprocess.run(
                ["unshare", "--user", "--map-root-user", "--net", "--mount",
                 "--propagation", "private", "--uts", "--pid", "--fork", "--kill-child",
                 "--mount-proc", "--", sys.executable, "-B", str(Path(__file__).resolve()),
                 "--isolated-child", tmp, *namespaces()],
                env=env, check=False,
            ).returncode
    if len(argv) == 2 + len(NAMESPACES) and argv[0] == "--isolated-child":
        work = Path(argv[1])
        require(list(work.iterdir()) == [work / "k3s"]
                and hashlib.sha256((work / "k3s").read_bytes()).hexdigest() == BINARY_SHA256,
                "lab-workspace-not-fresh-and-pinned")
        establish_fence(argv[2:])
        print(json.dumps(rehearse(work), indent=2))
        return 0
    print("usage: rancher_native_restore_lab.py <retained-stage-p3-k3s-binary>")
    return 0 if argv in (["-h"], ["--help"]) else 2


if __name__ == "__main__":
    os.umask(0o077)
    try:
        raise SystemExit(main(sys.argv[1:]))
    except LabError as exc:
        print(f"lab refused: {exc}", file=sys.stderr)
        raise SystemExit(1) from None
    except (OSError, ValueError, sqlite3.Error, subprocess.SubprocessError):
        print("lab failed: local-io-or-process", file=sys.stderr)
        raise SystemExit(1) from None
