"""Run the signed local Builds fixture against a disposable, tracked Memories input."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import base64
import hashlib
import zipfile
import json
import os
from pathlib import Path
import re
import shutil
import xml.etree.ElementTree as ET
import subprocess
import tempfile
import threading

from isolation import verify_during_run

from probe import exercise
from replay import CACHE, HERE, ROOT, read_plan, require
from root_probe import export


def inspect_result(root, artifacts):
    producer, = (root / "state/diagnostics").glob("*/candidate-producer.json")
    record = json.loads((producer.parent / "selected-test.json").read_bytes())
    proof = json.loads(producer.read_bytes())
    require(record["cleanupDisposition"] == "complete" and record["remainingResources"]["isEmpty"]
            and not record["remainingResources"]["unverified"], "service cleanup")
    bindings = record["environmentBindings"]
    loads = bindings["artifacts"]["loaded"]["items"]
    expected = {(row["Id"], entry, role) for row in artifacts for entry, role in row["Consumers"].items()}
    require(len(loads) == len(expected) and {(r["artifactId"], r["consumerId"], r["consumerKind"]) for r in loads}
            == expected, "consumer matrix")
    hashes = proof["artifactContentIdentities"]
    require(set(hashes) == {row["Id"] for row in artifacts}
            and all(re.fullmatch("sha256:[a-f0-9]{64}", h) for h in [*hashes.values(), proof["artifactEvidenceIdentity"]])
            and all(hashes[r["artifactId"]] == r["contentIdentity"] for r in loads)
            and all(hashes[r["Id"]] == r["Catalog"]["ContentIdentity"] for r in artifacts if "Catalog" in r),
            "terminal artifact evidence")
    report, = (producer.parent / "entries").glob("*/native.trx")
    results = ET.parse(report).findall(".//{*}UnitTestResult")
    require(len(results) == 2 and all(r.get("outcome") == "Passed" for r in results)
            and sorted(r.get("testName") for r in results) == sorted(design["requiredTestIds"]), "native results")
    print("Verified producer", proof["artifactEvidenceIdentity"], len(loads), "loads, cleanup complete")
    for result in results:
        print("TRX", producer.parent.name, result.get("testName"), result.get("outcome"))
    for row in loads:
        print("Observer", "+".join((row["artifactId"], row["consumerId"], row["contentIdentity"][7:])))


def verify(owner, revision):
    builds = owner.parent / "builds"
    source = ROOT.parent / "builds"
    export("references/Hexalith.Builds", design["builds"], builds)
    for folder in ("src", "test"):
        git = ["git", "-C", source]
        changed = subprocess.check_output([*git, "diff", "--name-only", "29b3dcba9735912b0e321dc5b2287313eb6d490e", "--", folder], text=True)
        untracked = subprocess.check_output([*git, "ls-files", "-o", "--exclude-standard", "--", folder], text=True)
        for file in (changed + untracked).splitlines():
            shutil.copy(source / file, builds / file)
    tests = "Hexalith.Builds.Module.Tests"
    project = builds / "test" / tests
    shutil.copy(HERE / "Signed.cs.txt", project / "SignedMemoriesTests.cs")
    subprocess.run(["dotnet", "build", project, "-m:1", "-p:Version=6.25.0", "-p:InformationalVersion=6.25.0"], cwd=builds, check=True)
    processes = design["processes"]
    artifacts = [dict(Id=row["id"], Kind=row["kind"], Version=design["version"], Project=row["project"],
                      Consumers={processes[k]["entry"]: processes[k]["role"] for k in row["loads"]})
                 for row in design["candidate"]]
    for row in design["released"]:
        # Additional consumers measured during real Tenants and Memories provisioning.
        loads = row["loads"] + {
            "Hexalith.McpCli.Abstractions": ["gateway", "model"],
            "Hexalith.Commons.UniqueIds": ["server", "domain"],
        }.get(row["id"], [])
        artifacts.append(dict(Id=row["id"], Kind=row["kind"], Version=row["version"],
                              Catalog=dict(ModuleId=row["repository"].split(".")[-1].lower(), Repository=row["repository"],
                                           CommittedRevision=row["commit"], ContentIdentity="sha256:" + row["assemblySha256"]),
                              Consumers={processes[k]["entry"]: processes[k]["role"] for k in loads}))
    env = dict(os.environ, FIXTURE_ROOT=str(owner), FIXTURE_HEAD=revision, FIXTURE_INVENTORY=json.dumps(artifacts))
    release = CACHE / "hexalith.memories.contracts/4.3.0/hexalith.memories.contracts.4.3.0.nupkg"
    published = json.loads((ROOT / "eng/owner-packages.lock.json").read_bytes())["packages"]
    expected, = (row["contentHash"] for row in published if row["id"] == "Hexalith.Memories.Contracts" and row["version"] == "4.3.0")
    require(base64.b64encode(hashlib.sha512(release.read_bytes()).digest()).decode() == expected, "baseline Contracts")
    env["FIXTURE_RELEASED_CONTRACTS"] = str(release)
    if args.services:
        # Run the changed AppHost with the exact packaged gateway shim and binaries.
        host = builds / "src/hosts/Hexalith.Builds.Module.AppHost/bin/Debug/net11.0"
        package = CACHE / "hexalith.builds.module.cli/6.25.0/hexalith.builds.module.cli.6.25.0.nupkg"
        locked, = json.loads((ROOT / "eng/builds-tool.lock.json").read_bytes())["packages"]
        require(locked["version"] == "6.25.0" and locked["id"] == "Hexalith.Builds.Module.Cli"
                and base64.b64encode(hashlib.sha512(package.read_bytes()).digest()).decode() == locked["contentHash"], "gateway seed")
        prefix = "tools/net11.0/any/g4-host/"
        with zipfile.ZipFile(package) as archive:
            for name in archive.namelist():
                if name.startswith((prefix + "projects/EventStore/", prefix + "bin/EventStoreHost/")) and not name.endswith("/"):
                    path = host / name.removeprefix(prefix)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(archive.read(name))
        # Keep the existing CandidateGateFixture's simulated job context local to the test process.
        for key in list(env):
            if key.startswith(("GITHUB_", "GH_", "ACTIONS_")):
                del env[key]
        env.update(FIXTURE_SERVICES="1", CI="true", GITHUB_ACTIONS="true", GITHUB_REPOSITORY="Hexalith/Hexalith.Memories",
                   GITHUB_RUN_ID="101", GITHUB_RUN_ATTEMPT="1", GITHUB_JOB="integration", RUNNER_OS="Linux",
                   RUNNER_ENVIRONMENT="github-hosted", RUNNER_TEMP=str(owner.parent), GIT_ALLOW_PROTOCOL="file")
    command = ["dotnet", project / "bin/Debug/net11.0" / (tests + ".dll"), "-class", "*SignedMemoriesTests"]
    if not args.services:
        subprocess.run(command, cwd=builds, env=env, check=True)
        return
    finished = threading.Event()
    with ThreadPoolExecutor(max_workers=1) as pool:
        baseline = pool.submit(verify_during_run, owner.parent, design["version"], expected, finished)
        try:
            subprocess.run(command, cwd=builds, env=env, check=True)
        finally:
            finished.set()
        baseline.result()
    inspect_result(owner.parent, artifacts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--services", action="store_true")
    args = parser.parse_args()
    design = read_plan()
    with tempfile.TemporaryDirectory(dir=os.environ["TMPDIR"]) as scratch:
        exercise(Path(scratch), design, implementation=True, signed=verify)
