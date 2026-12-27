"""Check the release-tagged composition in private repositories using the real resolver."""
import json
import os
from pathlib import Path
import subprocess
import io
import tarfile

from replay import ROOT, CACHE, MANIFEST, require


def export(repo, revision, dest, *paths):
    data = subprocess.check_output(["git", "-C", ROOT / repo, "archive", revision, "--", *paths],
                                   env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="file"))
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        archive.extractall(dest, filter="data")


def resolve(work, root, plan):
    platform = root / "references/Hexalith.Platform"
    builds = root / "references/Hexalith.Builds"
    env = dict(PATH=os.environ["PATH"], HOME=str(work), TMPDIR=str(work), TMP=str(work), TEMP=str(work),
               GIT_ALLOW_PROTOCOL="file", GIT_NO_LAZY_FETCH="1", DOTNET_CLI_TELEMETRY_OPTOUT="1",
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", DOTNET_NOLOGO="1", MSBUILDDISABLENODEREUSE="1")

    def git(directory, *args):
        return subprocess.check_output(["git", "-c", "submodule.recurse=false", "-c", "user.name=Offline",
                                        "-c", "user.email=offline@example.invalid", *args],
                                       cwd=directory, env=env, text=True, timeout=60).strip()

    def commit(directory, refs):
        git(directory, "init", "-q")
        if refs:
            (directory / ".gitmodules").write_text("".join(
                f'[submodule "references/{name}"]\n path = references/{name}\n url = file:///unavailable/{name}\n'
                for name in refs))
        git(directory, "add", "--", *[p.name for p in directory.iterdir() if p.name not in {".git", "references"}])
        for name, revision in refs.items():
            (directory / "references" / name).mkdir(parents=True, exist_ok=True)
            git(directory, "update-index", "--add", "--cacheinfo", f"160000,{revision},references/{name}")
        git(directory, "commit", "-qm", "Synthetic resolver fixture")
        return git(directory, "rev-parse", "HEAD")

    composition = plan["ownerDirect"]["Platform"]
    git(root, "clone", "-qn", "--shared", str(ROOT), str(platform))
    git(platform, "sparse-checkout", "set", "eng", ".config", "src", "module")
    git(platform, "checkout", "-q", "--detach", composition)
    export(".", plan["platform"], root, ".config/dotnet-tools.json")
    git(root, "clone", "-qn", "--shared", str(ROOT / "references/Hexalith.Builds"), str(builds))
    git(builds, "sparse-checkout", "set", "Props")
    git(builds, "checkout", "-q", "--detach", plan["builds"])
    links = {"Hexalith." + name: revision for name, revision in plan["ownerDirect"].items()}
    candidate = commit(root, links)
    cli = CACHE / "hexalith.builds.module.cli/6.25.0/tools/net11.0/any/Hexalith.Builds.Module.Cli.dll"

    def prepare(name):
        return subprocess.run(["dotnet", cli, "prepare-build", "--manifest", MANIFEST, "--mode", "package",
                               "--workspace", work / name], cwd=root, env=env, text=True, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, timeout=90)

    result = prepare("aligned")
    require(result.returncode == 0, "aligned Platform " + result.stdout)
    mapping = json.loads((work / "aligned/source-mapping/mapping.json").read_bytes())
    identity = mapping["PlatformIdentity"]
    require(mapping["Mode"] == "package" and mapping["Root"] == str(root)
            and mapping["ActiveModule"] == root.name and git(root, "rev-parse", "HEAD") == candidate,
            "Memories package root")
    require(all(identity[key] == composition for key in ("Commit", "CompositionCommit", "CheckoutCommit"))
            and identity["ReleaseTag"] == "v2.33.0" and identity["CatalogCommit"] == plan["builds"] and not identity["IsPlatformRepository"],
            "Platform composition identity")
    require({x["Identity"]: x["Origin"] for x in mapping["Entries"]} ==
            {**dict.fromkeys(links, "package"), root.name: "source"}, "direct references")
    git(root, "update-index", "--cacheinfo", "160000," + plan["originalDirect"]["Platform"]
        + ",references/Hexalith.Platform")
    drift = prepare("drift")
    require(drift.returncode and "HXW008" in drift.stdout, "Platform drift " + drift.stdout)
    print("Disposable package root aligned to v2.33.0. Rejected a changed Platform identity.")
    git(root, "restore", "--staged", "--", "references/Hexalith.Platform")
    require(not git(root, "status", "--porcelain", "--ignored=matching"), "dirty fixture")
    return candidate
