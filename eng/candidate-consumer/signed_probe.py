"""Run the signed local Builds fixture against a disposable, tracked Memories input."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from probe import exercise
from replay import HERE, ROOT, read_plan
from root_probe import export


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
        artifacts.append(dict(Id=row["id"], Kind=row["kind"], Version=row["version"],
                              Catalog=dict(ModuleId=row["repository"].split(".")[-1].lower(), Repository=row["repository"],
                                           CommittedRevision=row["commit"], ContentIdentity="sha256:" + row["assemblySha256"]),
                              Consumers={processes[k]["entry"]: processes[k]["role"] for k in row["loads"]}))
    env = dict(os.environ, FIXTURE_ROOT=str(owner), FIXTURE_HEAD=revision, FIXTURE_INVENTORY=json.dumps(artifacts))
    subprocess.run(["dotnet", project / "bin/Debug/net11.0" / (tests + ".dll"), "-class", "*SignedMemoriesTests"],
                   cwd=builds, env=env, check=True)


if __name__ == "__main__":
    design = read_plan()
    with tempfile.TemporaryDirectory(dir=os.environ["TMPDIR"]) as scratch:
        exercise(Path(scratch), design, implementation=True, signed=verify)
