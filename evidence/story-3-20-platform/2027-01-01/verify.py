"""Recheck the approved ordinary selection using the 3.19 readers after the expected refusals are fixed."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "evidence/story-3-19-platform/2026-12-31"))
import replay
from replay import clean, git, require


def verify(work):
    revision = git(ROOT, "rev-parse", "HEAD")
    root = work / "Platform"
    replay.platform_copy(root, revision)
    # The source reader also needs Git objects for the release-only declarations.
    links = replay.links(root, revision)
    baseline = replay.links(root, "f82b0a1c53e9224183223114d0c526cfff5d5687")
    for folder in sorted(set(links) | set(baseline)):
        if folder not in {"Hexalith.Builds", "Hexalith.EventStore"}:
            require(folder in links and links[folder] == baseline.get(folder), "unapproved gitlink " + folder)
    for name in ("Folders", "Projects", "Conversations"):
        folder = "Hexalith." + name
        path = Path("references") / folder
        replay.clone(ROOT / path, root / path, links[folder])
    sys.path.insert(0, str(root / "eng"))
    import builds_tuple
    import releases
    import roots
    from check import compare

    binding = builds_tuple.load_binding()
    builds_tuple.validate_owner_pins(binding, root)
    require(binding["version"] == "6.27.1", "unexpected Builds pin")
    selection = roots.selection(root, revision)
    require(not selection["checkoutRefusal"], selection["checkoutRefusal"])
    measured = replay.observe_tool(root)
    platform = roots.workspace("Platform", root, revision, work, measured)
    release = releases.release(root, work, binding["version"])
    require(platform["builds"] == release["commit"] == "2d3665a65ca6647b57537dffa4351f0e4e8e659d", "Builds gitlink")
    require(platform["catalogBlob"] == release["blob"] == "960020a7672ceb053a34822870e12ba2f045bad4", "catalog blob")
    require(platform["platformTool"]["contentHash"] == release["tool"]["contentHash"], "tool lock")
    require(not release["appHostExit"], "AppHost pin mismatch")
    require(not release["ownerLockDrift"], "owner lock mismatch: " + ", ".join(release["ownerLockDrift"]))
    require(len(release["archives"]) == 24 and len(release["owners"]) == 8, "owner closure")
    for owner, row in release["owners"].items():
        require(row["matchesProvenance"], "release provenance mismatch: " + owner)
        require(selection["snapshotSha256"][owner] == row["sha256"], "snapshot digest mismatch: " + owner)
    event = release["owners"]["eventstore"]
    require(event["commit"] == "73f7c664e8323be142acf45e5019de3c5e33e31b" and event["version"] == "8.2.0", "EventStore release")
    require(platform["eventStore"] == "23bcf15b2730e408a3cf2667663bda2960015d31"
            and platform["eventStoreTree"] == event["sourceTree"], "EventStore active source")
    cli, snapshot = platform["executor"], platform["platformSnapshot"]
    digest = selection["snapshotSha256"]["eventstore"]
    errors = compare(release, cli, snapshot, digest)
    require(not errors, ", ".join(errors))
    require(compare(release, "6.27.1+" + "0" * 40, snapshot, digest) == ["CLI source mismatch"], "CLI control")
    require(compare(release, cli, dict(snapshot, commit=platform["eventStore"]), digest)
            == ["EventStore snapshot mismatch"], "snapshot control")

    rows = {"Platform": platform}
    for owner in ("Tenants", "Parties", "Folders", "Projects"):
        repo = ROOT.parent / owner.lower()
        rows[owner] = roots.workspace(owner, repo, git(repo, "rev-parse", "HEAD"), work)
    for owner, row in rows.items():
        repo = ROOT if owner == "Platform" else ROOT.parent / owner.lower()
        require(row["revision"] == git(repo, "rev-parse", "HEAD"), owner + " moved during comparison")
    clean(root)
    print(json.dumps(dict(roots=rows, release=release, sources=selection, candidateAcceptance=False),
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    for key in ("GH_TOKEN", "GITHUB_TOKEN"):
        os.environ.pop(key, None)
    os.environ["GH_CONFIG_DIR"] = str(Path.home() / ".config/gh")
    require(git(ROOT, "rev-parse", "--show-toplevel") == str(ROOT), "Platform root")
    require(subprocess.check_output(["gh", "api", "user", "--jq", ".login"], text=True).strip() == "jpiquot",
            "GitHub profile unavailable")
    with tempfile.TemporaryDirectory(dir=os.environ["TMPDIR"]) as temporary:
        work = Path(temporary)
        os.environ.update(DOTNET_CLI_HOME=str(work / "home"), DOTNET_NOLOGO="1", DOTNET_CLI_TELEMETRY_OPTOUT="1",
                          NUGET_PACKAGES=str(work / "packages"), NUGET_HTTP_CACHE_PATH=str(work / "http"),
                          DOTNET_PROCESSOR_COUNT="4", MSBUILDDISABLENODEREUSE="1", GIT_NO_LAZY_FETCH="1")
        verify(work)
