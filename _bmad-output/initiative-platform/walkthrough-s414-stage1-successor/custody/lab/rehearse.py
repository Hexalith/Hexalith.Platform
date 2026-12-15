"""Offline transition and recovery lab. Run through run-with-temp. No external targets."""
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run as lab

require = lab.require
HERE = lab.HERE
MARKER = "LabInvalidAuthorizer"


def logs(container):
    result = subprocess.run(["/usr/bin/docker", "logs", container], check=True, env=lab.ENV,
                            capture_output=True, timeout=10)
    return (result.stdout + result.stderr).decode(errors="replace").splitlines()


def replace_config(data):
    temporary = lab.API / "new.json"
    temporary.write_bytes(data)
    temporary.replace(lab.API / "authorization.json")
    require((lab.API / "authorization.json").read_bytes() == data, "configuration mismatch")


def identities():
    # Keep the original three sources intact. Issue one extra synthetic, non-system:masters identity.
    lab.USERS["independent"] = "lab-independent-administrator"
    lab.generate()
    del lab.USERS["independent"]
    lab.write(lab.TEST, "users.json", lab.USERS)
    for label in ("admin", "independent"):
        folder = lab.BASE / label
        folder.mkdir()
        shutil.copyfile(lab.TEST / "ca.crt", folder / "ca.crt")
        shutil.copyfile(HERE / "recovery_probe.py", folder / "recovery_probe.py")
        for ext in (".key", ".crt"):
            shutil.copyfile(lab.TEST / (label + ext), folder / ("client" + ext))
    for ext in (".key", ".crt"):
        (lab.TEST / ("independent" + ext)).unlink()


def admin(net, action="verify"):
    folder = lab.BASE / ("admin" if action == "bootstrap" else "independent")
    return json.loads(lab.launch("python", "python3", "-B", "/lab/recovery_probe.py", action,
                                 folder=folder, net=net, once=True))


def invalid_start(net):
    original = set(lab.containers())
    try:
        lab.api(net, True)
    except RuntimeError as error:
        require(str(error) == "API stopped at startup", "unexpected startup exception")
    else:
        raise RuntimeError("invalid configuration reached running state")
    failed, = set(lab.containers()) - original
    exit_code = int(lab.docker("inspect", "-f", "{{.State.ExitCode}}", failed))
    require(exit_code != 0 and any(MARKER in line for line in logs(failed)),
            "failed startup not attributed to injected error")
    result = admin(net, "unavailable")
    lab.stop(failed)
    return {"startupExitCode": exit_code, "injectedErrorConfirmed": True, **result}


def run():
    identities()
    config = lab.API / "authorization.json"
    original = config.read_bytes()
    backup = lab.BASE / "verified.json"
    backup.write_bytes(original)
    expected_digest = sha256(original).hexdigest()
    malformed = json.loads(original)
    malformed["authorizers"][0]["type"] = MARKER
    invalid = json.dumps(malformed).encode()
    store = lab.launch("store", "--data-dir=/store/data", "--listen-client-urls=http://127.0.0.1:2379",
                       "--advertise-client-urls=http://127.0.0.1:2379", "--listen-peer-urls=http://127.0.0.1:2380",
                       "--initial-advertise-peer-urls=http://127.0.0.1:2380", "--initial-cluster=default=http://127.0.0.1:2380",
                       entry="/usr/local/bin/etcd")
    require(lab.docker("inspect", "-f", "{{.HostConfig.NetworkMode}}", store) == "none", "isolation failed")
    net = "container:" + store
    phases = {}
    api = lab.api(net, False)
    baseline = lab.probe(net, "baseline")
    grant = admin(net, "bootstrap")
    control = admin(net)
    require(control["bindingUid"] == grant["bindingUid"], "independent binding changed")
    phases["baseline"] = {"matrix": baseline, "control": control}
    hook = lab.launch("python", "python3", "-B", "/lab/deny.py", folder=lab.DENY, net=net)
    lab.stop(api)
    phases["transitionGap"] = admin(net, "unavailable")
    api = lab.api(net, True)

    def verify(phase, count):
        matrix = lab.probe(net, phase)
        check = admin(net)
        require(check == control, "independent Administrator access or stored state changed")
        expected = Counter({"ready": 1, **{k: 2 * count for k in lab.USERS if k.startswith("old-")}})
        require(Counter(logs(hook)) == expected, "authorizer did not see the expected fingerprint set")
        phases[phase] = {"matrix": matrix, "control": check, "matchedFingerprintRequests": 8}

    verify("restricted", 1)
    replace_config(invalid)
    # A probe before a reload attempt would give a misleading result.
    for _ in range(90):
        if any(MARKER in line for line in logs(api)):
            break
        time.sleep(1)
    else:
        raise RuntimeError("invalid reload was not observed")
    require(lab.docker("inspect", "-f", "{{.State.Running}}", api) == "true", "running API failed during reload")
    verify("invalidReload", 2)
    phases["invalidReload"]["injectedErrorConfirmed"] = True
    lab.stop(api)
    phases["invalidStartup"] = invalid_start(net)
    print("invalid startup refused, independent access unavailable", file=sys.stderr, flush=True)
    # Model host-level recovery without Kubernetes access. Restore only the verified fenced bytes.
    data = backup.read_bytes()
    require(sha256(data).hexdigest() == expected_digest, "recovery configuration digest changed")
    replace_config(data)
    lab.api(net, True)
    verify("recovered", 3)
    return {"phases": phases, "restoredFencedConfigurationDigestMatched": True,
            "continuousApiAvailability": False, "version": "v1.36.7", "images": lab.IMAGES,
            "network": "loopback-only", "syntheticOnly": True, "liveClusterContacted": False,
            "effectiveFenceVerified": False, "liveAcceptance": False, "authorizationGranted": False,
            "stage1Released": False}


if __name__ == "__main__":
    os.umask(0o077)
    signal.signal(signal.SIGTERM, lab.interrupted)
    with tempfile.TemporaryDirectory(dir=os.environ["TMPDIR"]) as tmp:
        lab.BASE = Path(tmp)
        lab.API, lab.TEST, lab.DENY = [lab.BASE / name for name in ("api", "test", "deny")]
        lab.ENV = {"PATH": "/usr/bin:/bin", "HOME": tmp, "DOCKER_CONFIG": tmp + "/docker",
                   "DOCKER_HOST": "unix:///var/run/docker.sock", "OPENSSL_CONF": "/dev/null"}
        Path(lab.ENV["DOCKER_CONFIG"]).mkdir()
        try:
            outcome = run()
        finally:
            for cid in lab.containers():
                lab.stop(cid)
            require(not lab.containers(), "lab containers remain")
    print(json.dumps({**outcome, "cleanupVerified": not lab.BASE.exists(),
                      "completedAtUtc": datetime.now(timezone.utc).isoformat(),
                      "sources": {name: sha256((HERE / name).read_bytes()).hexdigest()
                                  for name in ("run.py", "probe.py", "deny.py", "rehearse.py", "recovery_probe.py")}}, indent=2))
