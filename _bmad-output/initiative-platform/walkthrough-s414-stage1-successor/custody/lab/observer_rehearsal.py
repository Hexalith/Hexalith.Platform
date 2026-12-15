"""Offline Story 4.14 rehearsal. Only generated marker files are ever probed."""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile


APPLY = "apply/control.marker"
KEY = "observer/key.marker"
CONFIG = "observer/config.marker"
MARKERS = (APPLY, KEY, CONFIG)
JOBS = ("apply", "observer")
# Both jobs see the same synthetic tree. Only Landlock read permissions differ.
PROBE = """
import errno, json, sys

def check(name):
    try:
        with open('/fixtures/' + name, 'rb') as f:
            if f.read() == ('dummy ' + name).encode():
                return 'read'
            return 'wrong-marker'
    except OSError as err:
        if err.errno == errno.EACCES:
            return 'denied'
        return 'missing' if err.errno == errno.ENOENT else 'error'

print(json.dumps({name: check(name) for name in sys.argv[1:]}))
"""


def run_job(root, grants):
    command = [
        "/usr/bin/bwrap", "--unshare-all", "--die-with-parent", "--new-session",
        "--ro-bind", "/usr/bin", "/usr/bin",
        "--ro-bind", "/usr/lib", "/usr/lib",
        "--ro-bind", "/usr/lib64", "/usr/lib64",
        "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
        "--ro-bind", str(root), "/fixtures",
        "--", "/usr/bin/setpriv", "--no-new-privs", "--landlock-access", "fs:read-file",
        "--landlock-rule", "path-beneath:read-file:/usr",
    ]
    for grant in grants:
        command.extend(["--landlock-rule", "path-beneath:read-file:/fixtures/" + grant])
    command.extend(["--", "/usr/bin/python3", "-I", "-B", "-S", "-c", PROBE, *MARKERS])
    result = subprocess.run(command, env={"PATH": "/usr/bin:/bin"}, check=True,
                            stdin=subprocess.DEVNULL, capture_output=True, timeout=10)
    if result.stderr:
        raise RuntimeError("unexpected worker diagnostic")
    return json.loads(result.stdout)


def classify(matrix):
    if not isinstance(matrix, dict) or set(matrix) != set(JOBS):
        return "inconclusive"
    for row in matrix.values():
        if not isinstance(row, dict) or set(row) != set(MARKERS):
            return "inconclusive"
    if "read" in (matrix["apply"][KEY], matrix["apply"][CONFIG], matrix["observer"][APPLY]):
        return "shared-access"
    if matrix == {
        "apply": {APPLY: "read", KEY: "denied", CONFIG: "denied"},
        "observer": {APPLY: "denied", KEY: "read", CONFIG: "read"},
    }:
        return "isolated"
    return "inconclusive"


# name, apply grants, observer grants, omitted fixture, expected result
CASES = (
    ("separate", ("apply",), ("observer",), None, "isolated"),
    ("shared", JOBS, JOBS, None, "shared-access"),
    ("key-only", ("apply", KEY), ("observer",), None, "shared-access"),
    ("config-only", ("apply", CONFIG), ("observer",), None, "shared-access"),
    ("reverse", ("apply",), JOBS, None, "shared-access"),
    ("missing-config", ("apply",), ("observer",), CONFIG, "inconclusive"),
    ("observer-blocked", ("apply",), (), None, "inconclusive"),
    ("apply-blocked", (), ("observer",), None, "inconclusive"),
)


def rehearse():
    rows = []
    with tempfile.TemporaryDirectory(dir=os.environ["TMPDIR"]) as tmp:
        for name, apply, observer, omitted, expected in CASES:
            root = Path(tmp) / name
            root.mkdir(mode=0o700)
            for job in JOBS:
                (root / job).mkdir(mode=0o700)
            for marker in MARKERS:
                if marker != omitted:
                    with open(root / marker, "xb", opener=private_file) as stream:
                        stream.write(("dummy " + marker).encode())
            matrix = {"apply": run_job(root, apply), "observer": run_job(root, observer)}
            actual = classify(matrix)
            if actual != expected:
                raise RuntimeError("unexpected outcome in " + name)
            rows.append({"case": name, "outcome": actual, "observations": matrix})
    if Path(tmp).exists():
        raise RuntimeError("synthetic tree cleanup failed")
    return {
        "story": "4.14", "scope": "Offline synthetic marker reads only",
        "completedAtUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "scriptSha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "cases": rows, "fixtureTreeRemoved": True,
        "independentObserverCustody": False, "effectiveFenceVerified": False,
        "liveAcceptance": False, "authorizationGranted": False, "stage1Released": False,
    }


def private_file(path, flags):
    return os.open(path, flags, 0o600)


if __name__ == "__main__":
    print(json.dumps(rehearse(), indent=2))
