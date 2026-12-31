"""Offline cross-checks for the dated observations. A successful replay confirms drift."""
import argparse
import contextlib
import copy
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from replay import ROOT, SM3, blob, require
from normalize import normalized

HERE = Path(__file__).resolve().parent
MATRIX = HERE / "matrix.json"


def compare(release, executor=None, provenance=None, digest=None):
    errors = []
    if not executor:
        errors.append("CLI source unavailable")
    elif executor != release["tool"]["version"] + "+" + release["commit"]:
        errors.append("CLI source mismatch")
    owner = release["owners"]["eventstore"]
    if not provenance or not digest:
        errors.append("EventStore snapshot unavailable")
    elif digest != owner["sha256"] or any(provenance.get(k) != owner[k] for k in ("commit", "version", "sha256")):
        errors.append("EventStore snapshot mismatch")
    return errors


def controls(data):
    # The published 6.25.1 executor and committed release snapshot are a real matching pair.
    # This positive comparison intentionally has no authority over the active gitlink.
    current = data["current"]
    peer = data["releases"]["6.27.1"]
    original = dict(executor=current["executor"], provenance=current["provenance"],
                    digest=current["sources"]["snapshotSha256"]["eventstore"])
    cases = [
        ({}, ""),
        ({"executor": "6.25.1+" + peer["commit"]}, "CLI source mismatch"),
        ({"executor": None}, "CLI source unavailable"),
        ({"provenance": peer["owners"]["eventstore"]}, "EventStore snapshot mismatch"),
        ({"digest": current["sources"]["snapshotSha256"]["tenants"]}, "EventStore snapshot mismatch"),
        ({"digest": None}, "EventStore snapshot unavailable"),
    ]
    with tempfile.TemporaryDirectory(dir=os.environ["TMPDIR"]) as temp:
        path = Path(temp) / "inputs.json"
        for changes, expected in cases:
            path.write_text(json.dumps(original | changes))
            proc = subprocess.run([sys.executable, "-B", __file__, "--pair", path], capture_output=True, text=True)
            require(proc.returncode == int(bool(expected)) and proc.stdout.strip() == expected and not proc.stderr,
                    "control failed " + repr(changes))
            print(proc.returncode, expected or "matching pair")


def differences(retained, observed, field="matrix"):
    """Identify changed or absent inputs without printing untrusted values."""
    if isinstance(retained, dict) and isinstance(observed, dict):
        for key in sorted(retained):
            if key not in observed:
                yield f"{field}.{key} unavailable"
            else:
                yield from differences(retained[key], observed[key], f"{field}.{key}")
        if observed.keys() - retained.keys():
            yield field + " unexpected fields"
    elif type(retained) is not type(observed) or retained != observed:
        yield field + (" unavailable" if observed is None else " changed")


def verify(data):
    old, new = (data["releases"][v] for v in ("6.25.1", "6.27.1"))
    fixed = json.loads((SM3 / "observations.json").read_bytes())
    require(set(data["roots"]) == set(fixed["roots"]), "root inventory")
    for name, pair in data["roots"].items():
        recorded = fixed["roots"][name]
        for field in ("revision", "platform", "builds", "directCount"):
            require(pair["snapshot"][field] == recorded[field], name + " " + field)
        require(pair["snapshot"]["executor"] == recorded["toolVersion"], name + " CLI source")
        for label, row in pair.items():
            binding = row["platformBinding"]
            require(row["platformDeclared"] == row["platformTool"]["version"] == binding["version"]
                    and binding["releaseTag"] == "v" + binding["version"],
                    name + " " + label + " Platform manifest or binding")
            for ref, commit in row["directTags"].items():
                require(commit in (None, row["builds"]), name + " conflicting local tag " + ref)
            if row["ciConfig"]:
                require(row["ciRefs"] == {row["ciConfig"]["buildsTag"]: row["builds"]}, name + " CI source")
            lock = row["platformTool"]
            require(lock["contentHash"] == data["tools"][lock["version"]]["contentHash"], name + " tool lock")
            require(row["restore"] == 0 and row["version"] == int(name == "Tenants"), name + " tool exits")
            if name != "Tenants":
                require(row["executor"].split("+")[0] == row["declared"], name + " CLI version")
            else:
                require(row["executor"] is None and row["declared"] is None, "Tenants missing CLI")
    for version, release in data["releases"].items():
        require(release["marker"] == release["commit"] and release["appHostExit"] == 0,
                version + " release or AppHost")
        require(release["localTag"] in (None, release["commit"]), version + " conflicting Builds tag")
        require(release["tool"]["signature"] == 0 and release["consumers"] == 44, version + " tool or catalog")
        for package, archive in release["archives"].items():
            owner = release["owners"][package.split(".")[1].lower()]
            require(archive["version"] == owner["version"] and archive["signature"] == 0,
                    version + " " + package + " package identity")
            require(owner["localTag"] in (None, owner["commit"]), version + " " + package + " release tag")
        contracts = release["archives"]["Hexalith.EventStore.Contracts"]
        require(release["tool"]["hostContracts"] == contracts["version"]
                and release["tool"]["contractsDll"] == contracts["contractsDll"], version + " host Contracts")
        require(len(release["owners"]) == 8 and len(release["archives"]) == 24, version + " package closure")
        require(not compare(release, release["tool"]["executor"], release["owners"]["eventstore"],
                            release["owners"]["eventstore"]["sha256"]), version + " release identities")
    require(not old["ownerLockDrift"] and len(new["ownerLockDrift"]) == 20, "owner lock differences")
    for label, platform in data["roots"]["Platform"].items():
        probe = data[label]
        sources = probe["sources"]
        require(probe["exit"]["audit"] == 1 and probe["auditSteps"]["published-artifacts"] == 1 and
                all(value == 0 for key, value in probe["exit"].items() if key != "audit"), label + " audit")
        require(platform["builds"] == new["commit"] and probe["catalog"]["blob"] == new["blob"]
                and probe["catalog"]["sha256"] == new["sha256"], label + " catalog")
        require(platform["platformTagCommit"] == old["commit"] and platform["platformRange"] == "[6.25.1, 7.0.0-0)"
                and probe["executor"] == old["tool"]["executor"] == platform["executor"], label + " CLI source")
        require(platform["eventStoreTree"] == new["owners"]["eventstore"]["sourceTree"]
                != old["owners"]["eventstore"]["sourceTree"], label + " EventStore source tree")
        require(set(sources["staleBindings"]) == {"eventstore", "tenants", "parties", "memories"},
                label + " active bindings")
        require(sources["provenanceSha256"] == sources["boundProvenanceSha256"], label + " provenance binding")
        inputs = (probe["executor"], probe["provenance"], sources["snapshotSha256"]["eventstore"])
        require(not compare(old, *inputs), label + " published pair")
        require(compare(new, *inputs) == ["CLI source mismatch", "EventStore snapshot mismatch"],
                label + " expected drift")
        for name, row in old["owners"].items():
            require(row["matchesProvenance"] and sources["snapshotSha256"][name] == row["sha256"],
                    label + " " + name + " snapshot")
        lock = json.loads(blob(ROOT, platform["revision"], "eng/owner-packages.lock.json"))
        for entry in lock["packages"]:
            archived = old["archives"][entry["id"]]
            require(all(entry[k] == archived[k] for k in ("version", "contentHash")), entry["id"])
    tests = fixed["modules"]["EventStore"]["tests"]
    require(all(tests[p]["rules"] == ["HXP020"] and tests[p]["exit"] == 3
                for p in ("platform-source", "platform-package")), "SM-3 EventStore attempts")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--pair", type=Path, help="compare measured inputs to 6.25.1")
    mode.add_argument("--controls", action="store_true")
    mode.add_argument("--gate", action="store_true", help="refuse the recorded Platform inputs against their gitlink")
    parser.add_argument("matrix", type=Path, nargs="?", default=MATRIX)
    args = parser.parse_args()
    data = json.loads(args.matrix.read_bytes())
    if args.matrix != MATRIX:
        with contextlib.redirect_stderr(io.StringIO()):
            retained = normalized(json.loads(MATRIX.read_bytes()))
            observed = normalized(copy.deepcopy(data))
        changes = list(differences(retained, observed))
        if changes:
            sys.exit("\n".join(changes))
    if args.pair:
        errors = compare(data["releases"]["6.25.1"], **json.loads(args.pair.read_bytes()))
    elif args.gate:
        row = data["current"]
        release, = [r for r in data["releases"].values() if r["commit"] == row["catalog"]["sourceRevision"]]
        errors = compare(release, row["executor"], row["provenance"], row["sources"]["snapshotSha256"]["eventstore"])
        platform = data["roots"]["Platform"]["current"]
        version = release["tool"]["version"]
        if platform["platformTagCommit"] != platform["builds"]:
            errors.append("Builds release tag differs from gitlink")
        if platform["declared"] != version:
            errors.append("CLI manifest differs from producer")
        if platform["platformRange"] != f"[{version}, 7.0.0-0)":
            errors.append("Platform range floor differs from producer")
        if platform["platformTool"]["contentHash"] != release["tool"]["contentHash"]:
            errors.append("Builds tool lock differs from producer")
        errors.extend("stale source binding " + name for name in row["sources"]["staleBindings"])
        errors.extend("release provenance mismatch " + name for name, owner in release["owners"].items()
                      if not owner["matchesProvenance"])
        errors.extend("owner lock mismatch " + name for name in release["ownerLockDrift"])
    else:
        verify(data)
        if args.controls:
            controls(data)
        print("Five roots, two releases. Recorded incompatibilities reproduced. No qualification.")
        return
    for error in errors:
        print(error)
    sys.exit(int(bool(errors)))


if __name__ == "__main__":
    main()
