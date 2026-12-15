"""Run via run-with-temp. Uses only local, content-pinned images and a loopback-only network."""
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import signal
import ssl
import subprocess
import sys
import tempfile
import time
from uuid import uuid4

HERE = Path(__file__).resolve().parent
IMAGES = {
    "api": "sha256:159ce7303f983e007c3b34bba0ffba1ab9d021c85a332e8b05e5e096763dec36",
    "store": "sha256:397189418d1a00e500c0605ad18d1baf3b541a1004d768448c367e48071622e5",
    "python": "sha256:4766d8b510c428e595d74b9cc5bbb2fae8e26316fffb4adc89908d79aacd58a2",
}
LABEL = "s414-lab=" + uuid4().hex
USERS = {"admin": "lab-admin", "unrelated": "lab-other", "replacement": "lab-retired-shared"}
USERS.update({"old-" + r: "lab-retired-" + r for r in ("shared", "env", "app", "observer")})
USERS.update({"fresh-" + r: "lab-current-" + r for r in ("shared", "env", "observer")})


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def cmd(*argv, limit=30):
    return subprocess.run(argv, env=ENV, check=True, stdout=subprocess.PIPE, timeout=limit).stdout.decode().strip()


def docker(*args, limit=30):
    return cmd("/usr/bin/docker", *args, limit=limit)


def write(folder, name, data):
    (folder / name).write_text(json.dumps(data))


def generate():
    def openssl(*args):
        cmd("/usr/bin/openssl", *args)
    def key(name):
        openssl("genpkey", "-algorithm", "EC", "-pkeyopt", "ec_paramgen_curve:P-256",
                "-out", str(BASE / (name + ".key")))
    key("ca")
    key("service")
    openssl("req", "-new", "-x509", "-key", str(BASE / "ca.key"), "-subj", "/CN=ephemeral-lab-ca",
            "-days", "1", "-addext", "basicConstraints=critical,CA:TRUE", "-out", str(BASE / "ca.crt"))
    for folder in (API, TEST, DENY):
        folder.mkdir()
        shutil.copyfile(BASE / "ca.crt", folder / "ca.crt")
    shutil.move(BASE / "service.key", API / "service.key")
    openssl("pkey", "-in", str(API / "service.key"), "-pubout", "-out", str(API / "service.pub"))
    expected = {}
    for serial, (label, user) in enumerate([("server", "localhost"), *USERS.items()], 1):
        key(label)
        subject = "/CN=" + user + ("/O=system:masters" if label == "admin" else "")
        openssl("req", "-new", "-key", str(BASE / (label + ".key")), "-subj", subject, "-out", str(BASE / "req"))
        ext = "extendedKeyUsage=serverAuth\nsubjectAltName=IP:127.0.0.1" if label == "server" else "extendedKeyUsage=clientAuth"
        (BASE / "ext").write_text(ext + "\n")
        openssl("x509", "-req", "-in", str(BASE / "req"), "-CA", str(BASE / "ca.crt"),
                "-CAkey", str(BASE / "ca.key"), "-set_serial", str(serial), "-days", "1",
                "-extfile", str(BASE / "ext"), "-out", str(BASE / (label + ".crt")))
        for folder in ((API, DENY) if label == "server" else (TEST,)):
            for ext in (".key", ".crt"):
                shutil.copyfile(BASE / (label + ext), folder / (label + ext))
        if label.startswith("old-"):
            der = ssl.PEM_cert_to_DER_cert((TEST / (label + ".crt")).read_text())
            expected[user] = {"id": "X509SHA256=" + sha256(der).hexdigest(), "label": label}
    write(TEST, "users.json", USERS)
    write(DENY, "expected.json", expected)
    shutil.copyfile(HERE / "probe.py", TEST / "probe.py")
    shutil.copyfile(HERE / "deny.py", DENY / "deny.py")
    write(API, "hook.json", {"apiVersion": "v1", "kind": "Config", "current-context": "lab",
          "clusters": [{"name": "local", "cluster": {"server": "https://127.0.0.1:9443",
                                                      "certificate-authority": "/lab/ca.crt"}}],
          "users": [{"name": "local", "user": {}}],
          "contexts": [{"name": "lab", "context": {"cluster": "local", "user": "local"}}]})
    extra = '"authentication.kubernetes.io/credential-id"'
    ids = json.dumps([v["id"] for v in expected.values()])
    expr = (f'!has(request.extra) || !({extra} in request.extra) || size(request.extra[{extra}]) != 1'
            f' || request.extra[{extra}][0] in {ids}')
    hook = {"type": "Webhook", "name": "lab-deny", "webhook": {
        "authorizedTTL": "0s", "unauthorizedTTL": "0s", "cacheAuthorizedRequests": False,
        "cacheUnauthorizedRequests": False, "timeout": "1s", "subjectAccessReviewVersion": "v1",
        "matchConditionSubjectAccessReviewVersion": "v1", "failurePolicy": "Deny",
        "connectionInfo": {"type": "KubeConfigFile", "kubeConfigFile": "/lab/hook.json"},
        "matchConditions": [{"expression": "request.user in " + json.dumps(list(expected))}, {"expression": expr}]}}
    write(API, "authorization.json", {"apiVersion": "apiserver.config.k8s.io/v1", "kind": "AuthorizationConfiguration",
          "authorizers": [hook, {"type": "Node", "name": "node"}, {"type": "RBAC", "name": "rbac"}]})


def launch(image, *args, folder=None, net="none", entry=None, once=False):
    flags = ["run", "--pull=never", "--label", LABEL, "--network", net, "--cap-drop=ALL",
             "--security-opt=no-new-privileges", "--read-only", "--tmpfs=/tmp:rw,noexec,nosuid,size=64m",
             "--user", f"{os.getuid()}:{os.getgid()}", "--pids-limit=256", "--env=GOMAXPROCS=2"]
    if image == "api":
        flags += ["--cap-add=NET_BIND_SERVICE"]
    if image == "store":
        flags += ["--tmpfs=/store:rw,noexec,nosuid,size=256m,mode=1777"]
    if folder:
        flags += ["--mount", f"type=bind,src={folder},dst=/lab,readonly"]
    if entry:
        flags += ["--entrypoint", entry]
    flags += ["--rm"] if once else ["--detach"]
    return docker(*flags, IMAGES[image], *args, limit=80)


def stop(cid):
    docker("rm", "-fv", cid)


def api(net, fenced):
    auth = "--authorization-config=/lab/authorization.json" if fenced else "--authorization-mode=Node,RBAC"
    cid = launch("api", "--etcd-servers=http://127.0.0.1:2379", "--bind-address=127.0.0.1",
                 "--advertise-address=127.0.0.1", "--secure-port=6443", "--service-cluster-ip-range=10.247.0.0/24",
                 "--endpoint-reconciler-type=none", "--client-ca-file=/lab/ca.crt", "--tls-cert-file=/lab/server.crt",
                 "--tls-private-key-file=/lab/server.key", "--service-account-issuer=https://lab.invalid",
                 "--service-account-key-file=/lab/service.pub", "--service-account-signing-key-file=/lab/service.key",
                 "--anonymous-auth=false", auth, net=net, folder=API, entry="/usr/local/bin/kube-apiserver")
    time.sleep(2)
    require(docker("inspect", "-f", "{{.State.Running}}", cid) == "true", "API stopped at startup")
    return cid


def probe(net, phase):
    results = json.loads(launch("python", "python3", "-B", "/lab/probe.py", phase, once=True, folder=TEST, net=net))
    require(set(results) == set(USERS), "missing lab identity")
    print(phase, Counter((r["selfReview"], r["readControl"]) for r in results.values()), file=sys.stderr)
    for name, result in results.items():
        codes = (result["selfReview"], result["readControl"])
        if phase == "outage" and name.startswith("old-"):
            # Preserve observed errors as errors. They cannot qualify as a verified fence.
            require(codes == (500, 500), "unexpected outage behavior for " + name)
        elif phase != "baseline" and name.startswith("old-"):
            require(codes == (403, 403), "missing explicit lab denial for " + name)
        else:
            require(codes == (201, 200), "control failed for " + name)
    return results


def run():
    generate()
    store = launch("store", "--data-dir=/store/data", "--listen-client-urls=http://127.0.0.1:2379",
                   "--advertise-client-urls=http://127.0.0.1:2379", "--listen-peer-urls=http://127.0.0.1:2380",
                   "--initial-advertise-peer-urls=http://127.0.0.1:2380", "--initial-cluster=default=http://127.0.0.1:2380",
                   entry="/usr/local/bin/etcd")
    net = "container:" + store
    require(docker("inspect", "-f", "{{.HostConfig.NetworkMode}}", store) == "none", "isolation failed")
    baseline = api(net, False)
    results = {"baseline": probe(net, "baseline")}
    stop(baseline)
    hook = launch("python", "python3", "-B", "/lab/deny.py", folder=DENY, net=net)
    fenced_api = api(net, True)
    results["restricted"] = probe(net, "restricted")
    calls = Counter(docker("logs", hook).splitlines())
    require(calls == Counter({"ready": 1, **{k: 2 for k in USERS if k.startswith("old-")}}),
            "authorizer did not see the exact retired identities and fingerprints")
    stop(hook)
    results["outage"] = probe(net, "outage")
    # The outage response is plain text. Correlate each error with the isolated API server's log.
    logs = subprocess.run(["/usr/bin/docker", "logs", fenced_api], check=True, env=ENV,
                          capture_output=True, timeout=10)
    errors = [line for line in (logs.stdout + logs.stderr).splitlines()
              if b"Failed to make webhook authorizer request" in line and b"127.0.0.1:9443" in line
              and b"connection refused" in line]
    require(len(errors) == 8, "could not attribute every outage error to the stopped webhook")
    restored = launch("python", "python3", "-B", "/lab/deny.py", folder=DENY, net=net)
    for _ in range(30):
        if "ready" in docker("logs", restored).splitlines():
            break
        time.sleep(0.1)
    results["restored"] = probe(net, "restored")
    require(Counter(docker("logs", restored).splitlines()) == calls, "restored fingerprint matches differ")
    return {"results": results, "matchedWebhookCallsPerHealthyPhase": {k: v for k, v in calls.items() if k != "ready"},
            "outageExplicitDenialVerified": False, "outageOutcome": "inconclusive-internal-error-stop",
            "outageWebhookConnectionErrors": len(errors),
            "effectiveFenceVerified": False}


def containers():
    return docker("ps", "-aq", "--no-trunc", "--filter", "label=" + LABEL).splitlines()


def interrupted(*args):
    raise InterruptedError()


if __name__ == "__main__":
    os.umask(0o077)
    signal.signal(signal.SIGTERM, interrupted)
    with tempfile.TemporaryDirectory(dir=os.environ["TMPDIR"]) as tmp:
        BASE = Path(tmp)
        API, TEST, DENY = [BASE / name for name in ("api", "test", "deny")]
        ENV = {"PATH": "/usr/bin:/bin", "HOME": tmp, "DOCKER_CONFIG": tmp + "/docker",
               "DOCKER_HOST": "unix:///var/run/docker.sock", "OPENSSL_CONF": "/dev/null"}
        Path(ENV["DOCKER_CONFIG"]).mkdir()
        try:
            outcome = run()
        except Exception:
            for cid in containers():
                if docker("inspect", "-f", "{{.Image}}", cid) == IMAGES["api"]:
                    docker("logs", "--tail", "6", cid)
            raise
        finally:
            for cid in containers():
                stop(cid)
            require(not containers(), "lab containers remain")
    print(json.dumps({**outcome, "images": IMAGES, "version": "v1.36.7", "network": "loopback-only",
                      "cleanupVerified": not BASE.exists(), "completedAtUtc": datetime.now(timezone.utc).isoformat(),
                      "syntheticOnly": True, "liveClusterContacted": False, "stage1Released": False,
                      "liveAcceptance": False, "authorizationGranted": False,
                      "sources": {name: sha256((HERE / name).read_bytes()).hexdigest()
                                  for name in ("run.py", "probe.py", "deny.py")}}, indent=2))
