"""Check the lab template against synthetic identities and a disposable v1.36.7 API server."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rehearse
import run as lab

require = lab.require
TEMPLATE = HERE / "authorization.template.json"
SOURCES = ("run.py", "probe.py", "deny.py", "rehearse.py", "recovery_probe.py", "preflight.py")


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON field")
    return result


def render(template, expected, reviewed):
    # Only the two synthetic selectors may vary. Compare to the independently generated
    # lab contract including mode order, cache, failure policy, versions and endpoint.
    config = json.loads(template.decode("utf-8"), object_pairs_hook=unique)
    conditions = config["authorizers"][0]["webhook"]["matchConditions"]
    for row, marker, values in ((conditions[0], "{{LAB_USERS}}", list(expected)),
                                (conditions[1], "{{LAB_IDS}}", [x["id"] for x in expected.values()])):
        require(row["expression"].count(marker) == 1, "invalid substitution")
        row["expression"] = row["expression"].replace(marker, json.dumps(values))
    exact = json.dumps(config, allow_nan=False).encode()
    require(exact == reviewed, "configuration differs from reviewed synthetic contract")
    return exact


def verify_files(bound):
    for path, digest in bound.items():
        require(path.is_file() and not path.is_symlink() and sha256(path.read_bytes()).hexdigest() == digest,
                "preflight input changed")


def check_outcome(results, calls, control, expected_uid):
    require(set(results) == set(lab.USERS), "missing or extra identity")
    expected = Counter({"ready": 1})
    for label, item in results.items():
        retired = label.startswith("old-")
        require((item["selfReview"], item["readControl"]) == ((403, 403) if retired else (201, 200)),
                "expected denial or positive control missing")
        if retired:
            expected[label] = 2
    require(Counter(calls) == expected, "missing or unexpected fingerprint callbacks")
    require(control["independentAdmin"] == "verified" and control["bootstrapGroupAbsent"] is True
            and expected_uid and control["bindingUid"] == expected_uid,
            "independent Administrator check failed")


def isolated_store():
    store = lab.launch("store", "--data-dir=/store/data", "--listen-client-urls=http://127.0.0.1:2379",
                       "--advertise-client-urls=http://127.0.0.1:2379", "--listen-peer-urls=http://127.0.0.1:2380",
                       "--initial-advertise-peer-urls=http://127.0.0.1:2380", "--initial-cluster=default=http://127.0.0.1:2380",
                       entry="/usr/local/bin/etcd")
    require(lab.docker("inspect", "-f", "{{.HostConfig.NetworkMode}}", store) == "none", "isolation failed")
    return "container:" + store


def running_id(cid):
    state = json.loads(lab.docker("inspect", "-f", "{{json .State}}", cid))
    require(state["Running"] is True, "baseline is down")
    return state["StartedAt"], state["Pid"]


def preflight(template, self_test):
    raw = template.read_bytes()
    sources = {f: sha256((HERE / f).read_bytes()).hexdigest() for f in SOURCES}
    previous = json.loads((HERE / "rehearsal-result.json").read_bytes())
    require(previous["images"] == lab.IMAGES and previous["version"] == "v1.36.7"
            and all(sources[f] == previous["sources"][f] for f in SOURCES[:-1]), "lab source or image drift")
    rehearse.identities()
    path = lab.API / "authorization.json"
    expected = json.loads((lab.DENY / "expected.json").read_bytes())
    candidate = render(raw, expected, path.read_bytes())
    bound = {HERE / name: value for name, value in sources.items()}
    bound[template] = sha256(raw).hexdigest()
    for file in (path, lab.API / "hook.json", lab.DENY / "expected.json", lab.DENY / "deny.py",
                 lab.TEST / "probe.py", lab.BASE / "independent" / "recovery_probe.py"):
        bound[file] = sha256(file.read_bytes()).hexdigest()
    verify_files(bound)
    checks = {}
    if self_test:
        # Keep a separate baseline process, data directory and network alive. Its API mount
        # never receives the invalid bytes used for the negative startup test.
        original_dir = lab.API
        lab.API = lab.BASE / "baseline"
        lab.API.mkdir()
        for filename in ("server.crt", "server.key", "ca.crt", "service.key", "service.pub"):
            (lab.API / filename).write_bytes((original_dir / filename).read_bytes())
        baseline = isolated_store()
        baseline_id = lab.api(baseline, False)
        lab.API = original_dir
        started = running_id(baseline_id)
        lab.probe(baseline, "baseline")
        binding = rehearse.admin(baseline, "bootstrap")
        before = rehearse.admin(baseline)
        require(binding["bindingUid"] == before["bindingUid"], "baseline identity drift")

    net = isolated_store()
    if self_test:
        require(net != baseline, "shared network or storage")
        broken = json.loads(candidate)
        broken["authorizers"][0]["type"] = rehearse.MARKER
        # Exercise the actual binary's parser independently of the strict template check.
        rehearse.replace_config(json.dumps(broken).encode())
        checks["invalidStartup"] = rehearse.invalid_start(net)
        checks["baselineAccessibleAfterRefusal"] = rehearse.admin(baseline) == before
        require(checks["baselineAccessibleAfterRefusal"], "baseline unavailable after rejection")
        print("Invalid startup rejected. Independent baseline access preserved.", file=sys.stderr)

    rehearse.replace_config(candidate)
    verify_files(bound)
    hook = lab.launch("python", "python3", "-B", "/lab/deny.py", folder=lab.DENY, net=net)
    cid = lab.api(net, True)
    # Bootstrap the harmless grant in this new, empty store. The probe verifies /readyz,
    # v1.36.7, mTLS fingerprints and explicit denial responses before returning its matrix.
    results = json.loads(lab.launch("python", "python3", "-B", "/lab/probe.py", "baseline",
                                    folder=lab.TEST, net=net, once=True))
    grant = rehearse.admin(net, "bootstrap")
    control = rehearse.admin(net)
    calls = rehearse.logs(hook)
    check_outcome(results, calls, control, grant["bindingUid"])
    require(running_id(cid) and rehearse.admin(net) == control, "candidate identity drift")
    if self_test:
        checks["baselineUnrestarted"] = running_id(baseline_id) == started and rehearse.admin(baseline) == before
        require(checks["baselineUnrestarted"], "baseline changed")
    verify_files(bound)
    return {"offlinePreflightPassed": True, "syntheticOnly": True, "network": "loopback-only",
            "templateSha256": bound[template], "renderedLabConfigSha256": bound[path],
            "webhookClientConfigSha256": bound[lab.API / "hook.json"], "sources": sources, "images": lab.IMAGES,
            "version": "v1.36.7", "matrix": results, "independentControl": control,
            "matchedFingerprintRequests": len(calls) - 1, "selfTest": checks, "liveClusterContacted": False,
            "effectiveFenceVerified": False, "authorizationGranted": False, "liveAcceptance": False,
            "restartAuthorized": False, "stage1Released": False, "applicationDeploymentAuthority": "withheld"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", help="also prove invalid startup leaves a second lab API intact")
    args = parser.parse_args()
    os.umask(0o077)
    signal.signal(signal.SIGTERM, lab.interrupted)
    try:
        require(TEMPLATE.is_file() and not TEMPLATE.is_symlink(), "template unavailable")
        with tempfile.TemporaryDirectory(dir=os.environ["TMPDIR"]) as tmp:
            lab.BASE = Path(tmp)
            lab.API, lab.TEST, lab.DENY = [lab.BASE / name for name in ("api", "test", "deny")]
            lab.ENV = {"PATH": "/usr/bin:/bin", "HOME": tmp, "DOCKER_CONFIG": tmp + "/docker",
                       "DOCKER_HOST": "unix:///var/run/docker.sock", "OPENSSL_CONF": "/dev/null"}
            Path(lab.ENV["DOCKER_CONFIG"]).mkdir()
            try:
                outcome = preflight(TEMPLATE, args.self_test)
            finally:
                for cid in lab.containers():
                    lab.stop(cid)
                require(not lab.containers(), "lab containers remain")
        require(not lab.BASE.exists(), "lab workspace remains")
        verify_files({TEMPLATE: outcome["templateSha256"]})
    except (OSError, ValueError, TypeError, KeyError, IndexError, RuntimeError, subprocess.SubprocessError) as error:
        print("refused: offline configuration, lab controls or cleanup failed", type(error).__name__, file=sys.stderr)
        return 2
    print(json.dumps({**outcome, "cleanupVerified": True,
                      "completedAtUtc": datetime.now(timezone.utc).isoformat()}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
