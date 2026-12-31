"""Run the public CLI with only the local runtime and a private empty home."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

root = Path("eng/ext-secrets-base-1/synthetic")
dotnet = shutil.which("dotnet")
binary = Path(sys.argv[1]) / "bin/SecretsVerifier/release"
cases = json.loads((root / "cases.json").read_bytes())
assert len(cases) == len({row["id"] for row in cases}) == 131


def invoke(*args, expected=2):
    run = subprocess.run([dotnet, binary / "SecretsVerifier.dll", *args], capture_output=True,
                         env={"HOME": directory, "TMPDIR": directory, "DOTNET_CLI_TELEMETRY_OPTOUT": "1"},
                         text=True, timeout=30)
    assert run.returncode == expected, (args[0], run.returncode)
    if expected:
        assert not run.stdout and run.stderr.startswith("refused check=")
        assert run.stderr.endswith(" receipt=false calls=0\n")
        assert "canary" not in run.stderr
    else:
        lines = run.stdout.splitlines()
        assert "credentials=0 calls=0 receipt=false" in lines[0]
        assert [line.split()[0] for line in lines[1:]] == [row["id"] for row in cases]
        for line, row in zip(lines[1:], cases, strict=True):
            assert f'expected={row["expected"]} reads={row["reads"]}' in line and "Dapr" in line and "evidence=" in line
        assert "services=[control,observer]" in next(line for line in lines if line.startswith("P2.absent.A "))
        assert "profiles,access,inventory,store" in next(line for line in lines if line.startswith("P1.current.A "))
        print(lines[0])


with tempfile.TemporaryDirectory() as directory:
    invoke("preflight", expected=0)
    invoke("installed")
    invoke("installed", root)
    invoke("canary")
    for kind in ("missing", "duplicate", "disabled", "replaced", "bundled", "october", "reversed", "self-pinned"):
        path = Path(directory) / kind
        shutil.copytree(root, path)
        manifest = json.loads((path / "manifest.json").read_bytes())
        changed = list(cases)
        if kind == "missing":
            changed.pop()
        elif kind == "duplicate":
            changed.append(changed[0])
        elif kind in ("disabled", "replaced"):
            changed[0] = dict(changed[0], id="canary" if kind == "replaced" else changed[0]["id"], enabled=False)
        elif kind == "bundled":
            manifest["id"] = "EXT-SECRETS-1"
        elif kind == "self-pinned":
            manifest["pins"] = manifest["files"]
        else:
            field = "versions" if kind == "october" else "workloads"
            data = b'{"inventory":"13cc18a07a6e19e4615f21f8f230bf5dbcfd2f1b2a92aa882aa6a76fe9a8e9a1"}' if kind == "october" else b'{"metadata":"reversed-operator"}'
            (path / (field + ".json")).write_bytes(data)
            manifest["files"][field] = hashlib.sha256(data).hexdigest()
        if changed != cases:
            (path / "cases.json").write_text(json.dumps(changed))
            manifest["cases"] = hashlib.sha256((path / "cases.json").read_bytes()).hexdigest()
        (path / "manifest.json").write_text(json.dumps(manifest))
        invoke("preflight", path)
    print("11 expected CLI refusals, zero installed receipts")
