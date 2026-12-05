"""Stage pinned dependencies, run the three offline Docker cases, and save decoded evidence."""
import argparse
import datetime as dt
import hashlib
import json
import os
import secrets
import signal
import subprocess
import time
import urllib.request
import zipfile
from contextlib import contextmanager
from pathlib import Path

from verdict import DEADLINE_CLOCK_TOLERANCE_NS, NOT_PROVEN, PROVEN, disposition, preflight_complete
from wire import CASES, CLIENT, CLIENT_CERT, FIXTURE, GOLDMANE, HOSTS, RESOLVER, TRIGGER, write_json

SOURCES = Path(__file__).resolve().parent
DOCKER = ("docker", "--host", "unix:///var/run/docker.sock")
INDEX = "sha256:785ad4b727954d4fa6ec2129f3a7097c864a109717f027d6098ab0dad149c9a9"
WHISKER = "quay.io/calico/whisker-backend@sha256:d634dbcf4e8e00de92fea436a9becacd173359f449fe7d57f593918a495cfbe2"
PYTHON = "docker.io/library/python@sha256:1284ed9f6807edb3fb05db99bce501971395b964ea445bc6d19d4eb5712ffeb6"
WHEELS = {
    "https://files.pythonhosted.org/packages/2b/94/8c12319a6369434e7a184b987e8e9f3b49a114c489b8315f029e24de4837/grpcio-1.76.0-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.whl":
        "61f69297cba3950a524f61c7c8ee12e55c486cb5f7db47ff9dcee33da6f0d3ae",
    "https://files.pythonhosted.org/packages/18/67/36e9267722cc04a6b9f15c7f3441c2363321a3ea07da7ae0c0707beb2a9c/typing_extensions-4.15.0-py3-none-any.whl":
        "f0fa19c6845758ab08074a0cfa8b7aecb71c999ca73d62883bc25cc018c4e548",
}
STARTUP, OBSERVATION, TEARDOWN = 10, 8, 5
SUBNET = "192.0.2.0/29"
ENV = {
    "GOLDMANE_HOST": f"{GOLDMANE}:7443",
    "TLS_CERT_PATH": "/tls/client.crt",
    "TLS_KEY_PATH": "/tls/client.key",
    "CA_CERT_PATH": "/tls/ca.crt",
}


class LabError(ValueError):
    pass


class Interrupted(KeyboardInterrupt):
    pass


interrupt_pending = False
interrupt_deferred = False


def interrupt(_signum, _frame):
    global interrupt_pending
    if not interrupt_deferred:
        raise Interrupted("lab-interrupted")
    interrupt_pending = True


def check_interruption():
    if interrupt_pending:
        raise Interrupted("lab-interrupted")


@contextmanager
def defer_interruption():
    global interrupt_deferred
    was_deferred = interrupt_deferred
    interrupt_deferred = True
    try:
        yield
    finally:
        interrupt_deferred = was_deferred


def fail(reason):
    raise LabError(reason)


def command(reason, args, *, deadline=None, timeout=30, during_teardown=False):
    if not during_teardown:
        check_interruption()
    if deadline is not None:
        timeout = deadline - time.monotonic()
    if timeout <= 0:
        fail(reason + "-deadline")
    try:
        process = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout,
                                 check=False, start_new_session=during_teardown)
    except subprocess.TimeoutExpired:
        fail(reason + "-deadline")
    except OSError:
        fail(reason + "-unavailable")
    if not during_teardown:
        check_interruption()
    if process.returncode:
        # CLI output may contain unrelated daemon or environment details. Do not retain it.
        fail(reason)
    return process.stdout.decode()


def dc(reason, *args, **kwargs):
    return command(reason, (*DOCKER, *args), **kwargs)


def json_command(reason, *args, **kwargs):
    return json.loads(dc(reason, *args, **kwargs))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def utc(nanoseconds):
    return dt.datetime.fromtimestamp(nanoseconds / 1e9, tz=dt.timezone.utc).isoformat()


def stage(scratch):
    for image in (WHISKER, PYTHON):
        try:
            config, = json_command("pinned-image-inspect-failed", "image", "inspect", image)
        except LabError:
            dc("pinned-image-pull-failed", "pull", "--platform=linux/amd64", image, timeout=180)
            config, = json_command("pinned-image-inspect-failed", "image", "inspect", image)
        if config["Os"] != "linux" or config["Architecture"] != "amd64" or not any(
            item.endswith("@" + image.split("@")[1]) for item in config["RepoDigests"]
        ):
            fail("pinned-image-mismatch")
        if image == WHISKER and (config["Config"]["Cmd"] != ["/whisker-backend"]
                or config["Config"].get("Entrypoint")
                or any(item.startswith("GODEBUG=") for item in config["Config"].get("Env", []))):
            fail("whisker-command-or-resolver-mismatch")
    dependencies = scratch / "dependencies"
    dependencies.mkdir()
    for url, digest in WHEELS.items():
        wheel = scratch / url.rsplit("/", 1)[1]
        try:
            with urllib.request.urlopen(url, timeout=30) as reply:
                wheel.write_bytes(reply.read(32 << 20))
        except OSError:
            fail("pinned-wheel-download-failed")
        if sha(wheel) != digest:
            fail("pinned-wheel-checksum-mismatch")
        with zipfile.ZipFile(wheel) as safe_wheel:
            safe_wheel.extractall(dependencies)
    # Import the exact staged gRPC package offline before creating any lab peer.
    dc("offline-fixture-dependency-check-failed", "run", "--rm", "--pull=never", "--network=none",
       "--cap-drop=ALL", "--mount", mount(dependencies, "/packages"), PYTHON, "python", "-B", "-c",
       'import sys; sys.path.insert(0,"/packages"); import grpc; assert grpc.__version__ == "1.76.0"')
    return dependencies


def fixture_identity():
    files = {path: sha(SOURCES / path) for path in ("wire.py", "observer.py", "fixture.py", "runner.py", "verdict.py")}
    identity = {"python_image": PYTHON,
                "wheel_sha256": {url.rsplit("/", 1)[1]: digest for url, digest in WHEELS.items()},
                "fixture_source_sha256": files}
    digest = hashlib.sha256(json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {**identity, "fixture_digest": "sha256:" + digest}


def populate_tls(scratch, deadline):
    # Fresh CA and individually mounted private keys for each test case.
    ca_dir, backend, peer = (scratch / name for name in ("ca", "tls-backend", "tls-peer"))
    for directory in (ca_dir, backend, peer):
        directory.mkdir()
    ca_key, ca_cert = ca_dir / "ca.key", ca_dir / "ca.crt"
    command("synthetic-ca-generation-failed", ("openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
            "-days", "1", "-subj", "/CN=whisker-lab-ca", "-addext", "basicConstraints=critical,CA:TRUE",
            "-addext", "keyUsage=critical,keyCertSign,cRLSign",
            "-keyout", ca_key, "-out", ca_cert), deadline=deadline)
    for folder, stem, identity, san, usage in (
        (backend, "client", CLIENT_CERT, f"IP:{CLIENT}", "clientAuth,serverAuth"),
        (peer, "peer", GOLDMANE.rstrip("."), f"DNS:{GOLDMANE.rstrip('.')},DNS:{GOLDMANE}", "serverAuth"),
    ):
        key, crt, csr, ext = (folder / f"{stem}.{suffix}" for suffix in ("key", "crt", "csr", "ext"))
        (folder / "ca.crt").write_bytes(ca_cert.read_bytes())
        ext.write_text(f"subjectAltName={san}\nextendedKeyUsage={usage}\nkeyUsage=digitalSignature,keyEncipherment\n")
        command("synthetic-csr-generation-failed", ("openssl", "req", "-newkey", "rsa:2048", "-nodes",
                "-subj", f"/CN={identity}", "-keyout", key, "-out", csr), deadline=deadline)
        command("synthetic-cert-signing-failed", ("openssl", "x509", "-req", "-in", csr, "-CA", ca_cert,
                "-CAkey", ca_key, "-set_serial", "0x" + secrets.token_hex(16), "-days", "1",
                "-extfile", ext, "-out", crt), deadline=deadline)
        key.chmod(0o644)  # Test material lives under the private TMPDIR, but UID 10001 must read its bind mount.
        ext.unlink()
        csr.unlink()
    for folder, cert, usage, identity in (
        (backend, "client.crt", "sslserver", ("-verify_ip", CLIENT)),
        (backend, "client.crt", "sslclient", ()),
        (peer, "peer.crt", "sslserver", ("-verify_hostname", GOLDMANE.rstrip("."))),
    ):
        command("synthetic-certificate-verification-failed", (
            "openssl", "verify", "-x509_strict", "-purpose", usage, *identity,
            "-CAfile", folder / "ca.crt", folder / cert,
        ), deadline=deadline)
    return backend, peer


def mount(source, destination, readonly=True):
    return f"type=bind,src={source},dst={destination}" + (",readonly" if readonly else "")


def read(path):
    return json.loads(path.read_text())


def wait_file(path, deadline, reason):
    while time.monotonic() < deadline:
        check_interruption()
        if path.is_file():
            return read(path)
        time.sleep(0.02)
    fail(reason + "-deadline")


def secured(inspect):
    host = inspect["HostConfig"]
    return (not host["Privileged"] and not host["PublishAllPorts"]
            and not host["PortBindings"] and host["ReadonlyRootfs"]
            and host["CapDrop"] == ["ALL"]
            and all(value is None for value in (inspect["NetworkSettings"].get("Ports") or {}).values()))


def mounted(inspect, local, location):
    return any(item["Type"] == "bind" and item["Source"] == str(local)
               and item["Destination"] == location and not item["RW"] for item in inspect["Mounts"])


def check_docker(network, name, bridge_name, scratch, deadline):
    peer, observer, backend = json_command("container-inspect-failed", "inspect",
        f"{name}-peer", f"{name}-observer", f"{name}-backend", deadline=deadline)
    bridge, = json_command("bridge-inspect-failed", "network", "inspect", network, deadline=deadline)
    expected_peers = {observer["Id"]: CLIENT + "/29", peer["Id"]: FIXTURE + "/29"}
    return {
        "internal_isolated_bridge": (bridge["Driver"] == "bridge" and bridge["Scope"] == "local"
            and bridge["Internal"] and bridge["EnableIPv4"] and not bridge["EnableIPv6"]
            and bridge["Options"].get("com.docker.network.bridge.gateway_mode_ipv4") == "isolated"
            and bridge["Options"].get("com.docker.network.bridge.name") == bridge_name
            and [cfg["Subnet"] for cfg in bridge["IPAM"]["Config"]] == [SUBNET]),
        "only_lab_peers": ({key: cfg["IPv4Address"] for key, cfg in bridge["Containers"].items()}
                          == expected_peers and all(not cfg["IPv6Address"] for cfg in bridge["Containers"].values())
                          and all(set(c["NetworkSettings"]["Networks"]) == {network} for c in (peer, observer))
                          and backend["HostConfig"]["NetworkMode"] == "container:" + observer["Id"]),
        "no_published_ports_or_privileged_peers": all(secured(c) for c in (peer, observer, backend)),
        "original_backend_and_resolver_selection": (backend["Path"] == "/whisker-backend" and not backend["Args"]
             and backend["Config"]["Image"] == WHISKER and not backend["State"]["Running"]
             and not any(item.startswith("GODEBUG=") for item in backend["Config"]["Env"])),
        "backend_resolver_and_hosts_mounts_readonly": all(
            mounted(c, scratch / filename, f"/etc/{filename}") for c in (peer, observer, backend)
            for filename in ("resolv.conf", "hosts")),
    }


def cleanup(name, deadline):
    filters = ("--filter", f"label=whisker-dns-lab={name}")
    args = {"deadline": deadline, "during_teardown": True}
    try:
        containers = dc("cleanup-container-discovery", "ps", "-aq", *filters, **args).split()
        if containers:
            dc("cleanup-container-removal", "rm", "-f", *containers, **args)
        networks = dc("cleanup-network-discovery", "network", "ls", "-q", *filters, **args).split()
        if networks:
            dc("cleanup-network-removal", "network", "rm", *networks, **args)
        return not any((
            dc("cleanup-container-verification", "ps", "-aq", *filters, **args).strip(),
            dc("cleanup-network-verification", "network", "ls", "-q", *filters, **args).strip(),
        ))
    except LabError:
        return False


def case(name, scratch, dependencies, metadata):
    startup_end = time.monotonic() + STARTUP
    started = time.time_ns()
    report = scratch / "report"
    report.mkdir(parents=True)
    # Capabilities are dropped in both lab peers, including DAC_OVERRIDE.
    # Only the host runner and these peers can reach this bind under private TMPDIR.
    report.chmod(0o1777)
    (scratch / "resolv.conf").write_text(RESOLVER)
    (scratch / "hosts").write_text(HOSTS)
    result = {**metadata, "case": name, "start_utc": utc(started), "preflight": {},
              "backend_started": False, "errors": [], "window": {}}
    label = "wlab-" + secrets.token_hex(6)
    bridge_name = label.replace("-", "")[:15]  # Linux interface names are limited to 15 bytes.
    report_names = {"capture": "observer.json", "fixture": "fixture.json", "http": "http.json"}
    mounts = tuple(arg for filename in ("resolv.conf", "hosts")
                   for arg in ("--mount", mount(scratch / filename, f"/etc/{filename}")))
    base = ("--pull=never", "--platform=linux/amd64", "--label", f"whisker-dns-lab={label}",
            "--read-only", "--security-opt=no-new-privileges", "--cap-drop=ALL", "--log-driver=none", *mounts)
    python_mounts = ("--mount", mount(SOURCES, "/code"),
                     "--mount", mount(report, "/report", readonly=False),
                     "--env", "PYTHONPATH=/packages:/code")
    ipv6_off = ("--sysctl", "net.ipv6.conf.all.disable_ipv6=1",
                "--sysctl", "net.ipv6.conf.default.disable_ipv6=1")
    try:
        backend_tls, peer_tls = populate_tls(scratch, startup_end)
        dc("isolated-bridge-create-failed", "network", "create", "--driver=bridge", "--internal", "--ipv6=false",
           "--subnet", SUBNET, "--opt", "com.docker.network.bridge.gateway_mode_ipv4=isolated", "--opt",
           f"com.docker.network.bridge.name={bridge_name}", "--label", f"whisker-dns-lab={label}",
           label, deadline=startup_end)
        dc("fixture-start-failed", "run", "-d", "--name", f"{label}-peer", *base,
           "--network", label, "--ip", FIXTURE, *ipv6_off, "--cap-add=NET_BIND_SERVICE", *python_mounts,
           "--mount", mount(dependencies, "/packages"), "--mount", mount(peer_tls, "/tls"),
           PYTHON, "python", "-B", "/code/fixture.py", name, deadline=startup_end)
        observer = dc("observer-start-failed", "run", "-d", "--name", f"{label}-observer", *base,
                      "--network", label, "--ip", CLIENT, *ipv6_off, "--cap-add=NET_RAW",
                      *python_mounts, PYTHON, "python", "-B", "/code/observer.py", deadline=startup_end).strip()
        dc("whisker-create-failed", "create", "--name", f"{label}-backend", *base,
           "--network", "container:" + observer, "--mount", mount(backend_tls, "/tls"),
           *(value for key, val in ENV.items() for value in ("--env", f"{key}={val}")),
           WHISKER, deadline=startup_end)

        fixture_ready = wait_file(report / "fixture-ready.json", startup_end, "fixture-startup")
        capture_ready = wait_file(report / "observer-ready.json", startup_end, "capture-startup")
        result["window"]["capture_active_ns"] = capture_ready["at_ns"]
        result["preflight"] = {
            **check_docker(label, label, bridge_name, scratch, startup_end),
            **{f"fixture_{key}": val for key, val in fixture_ready["checks"].items()},
            **{f"observer_{key}": val for key, val in capture_ready["checks"].items()},
            "capture_no_preflight_errors": not (report / "capture-error").exists(),
        }
        if not preflight_complete(result["preflight"]):
            fail("preflight-check-failed")
        result["window"]["backend_start_ns"] = time.time_ns()
        dc("whisker-start-failed", "start", f"{label}-backend", deadline=startup_end)
        result["backend_started"] = True
        result["window"]["http_listener_ready_ns"] = wait_file(report / "http-ready.json", startup_end,
                                                             "whisker-startup")["at_ns"]
        check_interruption()
        requested_ns = time.time_ns()
        cutoff_ns = time.monotonic_ns() + OBSERVATION * 10**9
        result["window"]["trigger_enabled_ns"] = requested_ns
        result["window"]["observation_deadline_ns"] = requested_ns + OBSERVATION * 10**9
        write_json(report / "observe-until.json", {"monotonic_ns": cutoff_ns})
        write_json(report / "trigger.json", {"monotonic_ns": cutoff_ns})
        while (remaining := (cutoff_ns - time.monotonic_ns()) / 10**9) > 0:
            check_interruption()
            if (report / "capture-error").exists():
                fail("capture-rejected-observation")
            time.sleep(min(0.02, remaining))
        # A local-clock step would make wire and fixture timestamps unsafe to compare.
        if abs(time.time_ns() - requested_ns - OBSERVATION * 10**9) > DEADLINE_CLOCK_TOLERANCE_NS:
            fail("observation-deadline-or-clock-discontinuity")
    except (LabError, Interrupted) as error:
        result["errors"].append(str(error))
        if isinstance(error, Interrupted):
            result["interrupted"] = True
    except (KeyError, OSError, TypeError, ValueError):
        result["errors"].append("local-case-execution-error")
    finally:
        teardown_end = time.monotonic() + TEARDOWN
        try:
            if "observation_deadline_ns" not in result["window"] or result["errors"]:
                (report / "stop-observer").touch()
            (report / "stop-fixture").touch()
        except OSError:
            result["errors"].append("collection-stop-marker-failed")
        collect_until = min(teardown_end, time.monotonic() + 1.5)
        while time.monotonic() < collect_until:
            if all((report / file).is_file() for file in report_names.values()):
                break
            time.sleep(0.02)
        for key, filename in report_names.items():
            try:
                result[key] = read(report / filename)
            except (OSError, ValueError):
                if not result["errors"]:
                    result["errors"].append(f"missing-{key}-report")
        if result["backend_started"]:
            try:
                dc("backend-orderly-stop-failed", "stop", "-t", "1", f"{label}-backend",
                   deadline=min(teardown_end, time.monotonic() + 2), during_teardown=True)
            except LabError as error:
                result["errors"].append(str(error))
        result["cleanup_verified"] = cleanup(label, teardown_end)
        if not result["cleanup_verified"]:
            result["errors"].append("orderly-teardown-failed")
            result["cleanup_verified"] = cleanup(label, time.monotonic() + TEARDOWN)
        if interrupt_pending and not result.get("interrupted"):
            result["interrupted"] = True
            result["errors"].append("lab-interrupted")
        result["finish_utc"] = utc(time.time_ns())
        result["disposition"] = disposition(name, result)
    return result


def scratch_path():
    root = Path(os.environ.get("TMPDIR", "/")).resolve()
    if not root.name.startswith("hexalith-job.") or Path(os.environ.get("TMP", "/")).resolve() != root \
            or Path(os.environ.get("TEMP", "/")).resolve() != root or root not in SOURCES.parents:
        fail("use-run-lab-with-run-with-temp-and-detached-worktree")
    return root


def summary(paths, results, errors, metadata, evidence):
    cases = {item["case"]: item["disposition"] for item in results}
    proven = (not errors and len(results) == len(CASES) and cases.keys() == set(CASES)
              and all(item["pass"] is True for item in cases.values()))
    write_json(evidence / "summary.json", {
        **metadata, "verdict": PROVEN if proven else NOT_PROVEN, "errors": errors,
        "cases": cases,
        "cleanup_verified": all(item["cleanup_verified"] is True for item in results),
        "scope": ("Synthetic isolated Docker lab only. No cluster or Story 4.28 pre-rollout validation "
                  "was accessed or performed. This does not establish live resolver behavior, blocking rules, or policy acceptance."),
    })
    names = sorted(["summary.json", *paths])
    (evidence / "SHA256SUMS").write_text("".join(f"{sha(evidence / name)}  {name}\n" for name in names))
    print(PROVEN if proven else NOT_PROVEN, flush=True)
    return 0 if proven else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path, help="new directory outside the temporary workspace")
    args = parser.parse_args()
    root = scratch_path()
    revision = command("source-revision-unavailable", ("git", "-C", SOURCES, "rev-parse", "HEAD")).strip()
    if command("worktree-status-unavailable", ("git", "-C", SOURCES, "status", "--porcelain")).strip():
        fail("worktree-not-clean")
    evidence = args.evidence.resolve()
    if evidence.is_relative_to(root):
        fail("evidence-must-be-outside-scratch")
    evidence.mkdir(parents=True, exist_ok=False)
    metadata = {
        "schema": "whisker-dns-lab-v1", "source_revision": revision,
        "whisker_image": WHISKER, "retained_whisker_index_digest": INDEX,
        "command": ["/whisker-backend"], "platform": "linux/amd64",
        "resolver_selection": "Image-selected (no resolver implementation forced)",
        "resolver_file": RESOLVER,
        "retained_first_hop_candidate": "169.254.25.10:53",
        "live_process_resolver_and_search_configuration_captured": False,
        "trigger": TRIGGER,
        "trigger_protocol_correction": (
            "The pinned v3.32.4 backend calls ListenAndServe, which runs the plain HTTP listener. "
            "The trigger uses that listener directly. The separate Goldmane connection still requires mTLS."
        ),
        "limits_seconds": {"startup": STARTUP, "observation": OBSERVATION, "teardown": TEARDOWN},
        **fixture_identity(),
    }
    errors, paths, results = [], [], []
    in_flight = None
    try:
        dependencies = stage(root)
        for name in CASES:
            filename = name + ".json"
            with defer_interruption():
                in_flight = name
                result = case(name, root / name, dependencies, metadata)
                write_json(evidence / filename, result)
                paths.append(filename)
                results.append(result)
                in_flight = None
            check_interruption()
            print(f"{name} {result['disposition']['reason']}", flush=True)
            if result.get("interrupted") or not result["cleanup_verified"] or not result["backend_started"]:
                errors.append("remaining-cases-not-started-after-interruption-preflight-or-cleanup-failure")
                break
    except (LabError, Interrupted) as error:
        errors.append(str(error))
    except (OSError, TypeError, ValueError):
        errors.append("local-staging-or-evidence-error")
    for name in CASES[len(results):]:
        filename = name + ".json"
        untracked = name == in_flight
        result = {
            **metadata, "case": name, "executed": None if untracked else False,
            "errors": errors or ["case-not-started"], "cleanup_verified": None if untracked else True,
            "disposition": {"pass": False, "verdict": NOT_PROVEN,
                            "reason": "case-uncollected" if untracked else "case-not-started",
                            "tcp_question_observed": False},
        }
        write_json(evidence / filename, result)
        paths.append(filename)
        results.append(result)
    return summary(paths, results, errors, metadata, evidence)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, interrupt)
    signal.signal(signal.SIGINT, interrupt)
    try:
        raise SystemExit(main())
    except LabError as error:
        raise SystemExit(str(error))
