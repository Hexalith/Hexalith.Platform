"""Read-only comparison. Run under run-with-temp from Platform. JSON goes to stdout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SM3 = ROOT / "evidence/story-3-12-platform/2026-12-31"
BUILDS = ROOT.parent / "builds"
CACHE = Path.home() / ".nuget/packages"
TOOL = "Hexalith.Builds.Module.Cli"
CATALOG = "Props/Directory.Packages.props"
MANIFEST = "module/hexalith.module-manifest.v2.json"
DECL = "src/Hexalith.Platform.Composition/Declarations"
TOOLS = ".config/dotnet-tools.json"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def run(root, *args):
    return subprocess.run(args, cwd=root, capture_output=True, timeout=600)



def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, stderr=subprocess.PIPE).decode().strip()


def blob(root, revision, path):
    return subprocess.check_output(["git", "show", revision + ":" + path], cwd=root, stderr=subprocess.PIPE)


def tag(repo, version):
    p = run(repo, "git", "rev-parse", "--verify", "refs/tags/v" + version + "^{commit}")
    return p.stdout.decode().strip() if p.returncode == 0 else None


def links(repo, rev):
    return {folder: commit for line in git(repo, "ls-tree", rev + ":references").splitlines()
            for mode, kind, commit, folder in [line.split()] if mode == "160000"}


def clean(repo):
    require(not git(repo, "status", "--porcelain", "-uall"), f"dirty copy {repo.name}")


def clone(store, path, rev):
    require((store / ".git").exists(), "unavailable object store " + store.name)
    git(store, "-c", "submodule.recurse=false", "clone", "-q", "--shared", "--no-checkout", "--", str(store), str(path))
    git(path, "checkout", "-q", "--no-recurse-submodules", "--detach", rev)
    require(git(path, "rev-parse", "HEAD") == rev, path.name + " revision")


def platform_copy(path, rev):
    clone(ROOT, path, rev)
    git(path, "submodule", "init")
    for folder, commit in links(path, rev).items():
        # These six direct checkouts supply every working file or source-reader repository.
        # Release-only declarations are read by immutable object ID in the original direct stores.
        if folder not in {"Hexalith." + name for name in ("Builds", "EventStore", "Tenants", "Memories", "Parties", "McpCli")}:
            continue
        sub = Path("references") / folder
        clone(ROOT / sub, path / sub, commit)
        require(not list((path / sub).glob("references/*/.git")), "nested checkout " + folder)
    clean(path)


def observe_tool(root):
    # Pre-warm only the declared tools from a flat feed in private scratch.
    private = Path(os.environ["NUGET_PACKAGES"]).parent / (root.name + "-tools")
    private.mkdir()
    env = dict(os.environ, DOTNET_CLI_HOME=str(private), NUGET_PACKAGES=str(private / "packages"))
    if (root / TOOLS).exists():
        for package, row in json.loads((root / TOOLS).read_bytes())["tools"].items():
            v = row["version"]
            path = CACHE / package / v / f"{package}.{v}.nupkg"
            require(path.exists(), f"unavailable cached archive {package} {v}")
            shutil.copyfile(path, private / path.name)
        config = private / "NuGet.Config"
        config.write_text(f'<configuration><packageSources><clear/><add key="local" value="{private}"/></packageSources></configuration>')
        subprocess.run(["dotnet", "tool", "restore", "--configfile", config], cwd=root, env=env,
                       capture_output=True, check=True)
    # Repeat the ticket commands with the original project configuration.
    restore = subprocess.run(["dotnet", "tool", "restore"], cwd=root, env=env, capture_output=True)
    version = subprocess.run(["dotnet", "tool", "run", "hexalith-module", "--", "--version"], cwd=root, env=env, capture_output=True)
    observed = version.stdout.decode().strip() if not version.returncode else None
    if observed is not None:
        require(re.fullmatch(r"\d+\.\d+\.\d+\+[0-9a-f]{40}", observed), root.name + " CLI identity")
    return dict(restore=restore.returncode, version=version.returncode, executor=observed)


def commands(root, work):
    codes = {}

    def record(key, cwd, *args):
        p = run(cwd, *args)
        codes[key] = p.returncode
        return p.stdout.decode().strip()

    rev = record("revision", root, "git", "rev-parse", "HEAD")
    source = record("buildsTuple", root, "python3", "-B", "eng/builds_tuple.py")
    builds = root / "references/Hexalith.Builds"
    release = record("releaseTag", root, "jq", "-r", ".releaseTag", "eng/builds-tuple.json")
    commit = record("peelTag", builds, "git", "rev-parse", release + "^{commit}")
    catalog = record("catalog", builds, "git", "show", source + ":" + CATALOG)
    line = subprocess.run(["grep", "<HexalithEventStoreVersion "], input=catalog, text=True, capture_output=True)
    codes["eventStoreProperty"] = line.returncode
    packages = record("packages", root, "jq", '-c', '.packages[] | select(.id | startswith("Hexalith.EventStore."))',
                      "eng/owner-packages.lock.json")
    provenance = record("provenance", root, "jq", ".eventstore", DECL + "/provenance.json")
    tool = observe_tool(root)
    record("appHost", root, "python3", "-B", "eng/verify-platform-pins.py")
    audit = work / ("audit-" + rev)
    record("audit", root, "python3", "-B", "eng/run_tuple_ci.py", "--audit-only", "--suite", "current",
           "--evidence", str(audit))
    receipt = json.loads((audit / "tuple-ci-result.json").read_bytes())
    err = (audit / "published-artifacts.stderr").read_text()
    reason = f"Builds release tag {release} names commit {commit}, but the recorded Builds gitlink is {source}."
    require(reason in err, "published-artifacts did not reproduce tag conflict for " + release)
    require(receipt["platformSourceState"]["dirty"] is False, "dirty audit")
    clean(root)
    return dict(exit=codes, **tool, catalog=receipt["buildsCatalog"], eventStore=line.stdout.strip(),
                eventStoreLock=[json.loads(line)["id"] for line in packages.splitlines()],
                provenance=json.loads(provenance), refusal=reason,
                auditSteps={c["name"]: c["exitCode"] for c in receipt["commands"]})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--recorded", action="store_true", help="use both recorded cuts after a HEAD advances")
    mode.add_argument("--refresh", action="store_true", help="recheck domain heads that moved during collection")
    args = parser.parse_args()
    for key in ("GH_TOKEN", "GITHUB_TOKEN"):
        os.environ.pop(key, None)
    work = Path(tempfile.mkdtemp(dir=os.environ["TMPDIR"]))
    os.environ.update(GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1",
                      DOTNET_CLI_HOME=str(work / "dotnet"), DOTNET_NOLOGO="1", DOTNET_CLI_TELEMETRY_OPTOUT="1",
                      NUGET_PACKAGES=str(work / "packages"), NUGET_HTTP_CACHE_PATH=str(work / "http"),
                      XDG_DATA_HOME=str(work / "data"), XDG_CACHE_HOME=str(work / "cache"),
                      XDG_STATE_HOME=str(work / "state"), MSBUILDDISABLENODEREUSE="1", DOTNET_PROCESSOR_COUNT="4")
    subprocess.run(["python3", "-B", SM3 / "verify.py"], check=True, stdout=sys.stderr)
    snapshot = json.loads((SM3 / "observations.json").read_bytes())["roots"]
    if args.recorded:
        saved = json.loads((HERE / "matrix.json").read_bytes())["roots"]
        heads = {name: saved[name]["current"]["revision"] for name in snapshot}
    else:
        heads = {name: git(ROOT if name == "Platform" else ROOT.parent / name.lower(), "rev-parse", "HEAD")
                 for name in snapshot}
    if args.refresh:
        saved = json.loads((HERE / "matrix.json").read_bytes())["roots"]
        require(heads["Platform"] == saved["Platform"]["current"]["revision"], "Platform moved, run full replay")
        checkout = work / "platform"
        clone(ROOT, checkout, heads["Platform"])
        sys.path.insert(0, str(checkout / "eng"))
        import roots
        changes = {}
        for name, revision in heads.items():
            previous = saved[name]["current"]
            if revision != previous["revision"]:
                row = roots.workspace(name, ROOT.parent / name.lower(), revision, work)
                require(row["executor"] == previous["executor"], name + " CLI changed, run full replay")
                changes[name] = row
        for name, revision in heads.items():
            repo = ROOT if name == "Platform" else ROOT.parent / name.lower()
            require(git(repo, "rev-parse", "HEAD") == revision, name + " HEAD moved during refresh")
        print(json.dumps(changes, indent=2, sort_keys=True))
        return
    report, copies = {}, {}
    for label, rev in (("snapshot", snapshot["Platform"]["revision"]), ("current", heads["Platform"])):
        root = work / label
        platform_copy(root, rev)
        report[label] = commands(root, work)
        copies[label] = root
        print(label, rev, report[label]["executor"], report[label]["refusal"], file=sys.stderr)
    sys.path.insert(0, str(root / "eng"))
    import releases
    import roots
    require(releases.github("user")["login"] == "jpiquot", "GitHub profile unavailable")
    for label, checkout in copies.items():
        report[label]["sources"] = roots.selection(checkout, git(checkout, "rev-parse", "HEAD"))
    report["roots"], report["tools"] = roots.roots(work, snapshot, heads, copies, report)
    report["releases"] = {v: releases.release(root, work, v) for v in ("6.25.1", "6.27.1")}
    if not args.recorded:
        for name, revision in heads.items():
            repo = ROOT if name == "Platform" else ROOT.parent / name.lower()
            require(git(repo, "rev-parse", "HEAD") == revision, name + " HEAD moved during collection")
    for checkout in copies.values():
        clean(checkout)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
