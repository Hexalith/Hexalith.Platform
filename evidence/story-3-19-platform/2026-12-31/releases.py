"""Measure both released catalogs without changing Platform's selected inputs."""
from concurrent.futures import ThreadPoolExecutor
from functools import cache
import json
import os
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
import zipfile

from replay import ROOT, BUILDS, CACHE, CATALOG, DECL, MANIFEST, TOOL, blob, git, require, run, sha, tag

# Imported only after the clean Platform copy has supplied eng/.
import builds_publication
import builds_tool_lock as tools
import current_catalog_view
import owner_packages_lock as owners


def github(path):
    env = dict(os.environ, GH_CONFIG_DIR=str(Path.home() / ".config/gh"))
    return json.loads(subprocess.check_output(["gh", "api", path], env=env, timeout=60))


@cache
def official(repo, version):
    return builds_publication.tag_commit("v" + version, lambda path: github(f"repos/Hexalith/{repo}/" + path))


def inspect(path, package, version, commit):
    raw = path.read_bytes()
    signature = tools.verify_signature(path)
    require(not signature.returncode, "signature " + package + " " + version)
    digest = tools.content_hash(raw)
    require(digest == tools.published_package_hash(version, package), "registration " + package + " " + version)
    record = dict(contentHash=digest, sha256=sha(raw), signature=signature.returncode, version=version)
    with zipfile.ZipFile(path) as archive:
        manifest, = [name for name in archive.namelist() if name.endswith(".nuspec")]
        meta = ET.fromstring(archive.read(manifest)).find("{*}metadata")
        require(meta.findtext("{*}id") == package and meta.findtext("{*}version") == version
                and meta.find("{*}repository").get("commit") == commit, "nuspec " + package + " " + version)
        if package == TOOL:
            host = "tools/net11.0/any/g4-host/bin/EventStoreHost/"
            deps = json.loads(archive.read(host + "Hexalith.Builds.Module.EventStoreHost.deps.json"))
            record["hostContracts"], = [k.split("/")[1] for k in deps["libraries"]
                                        if k.startswith("Hexalith.EventStore.Contracts/")]
            record["contractsDll"] = sha(archive.read(host + "Hexalith.EventStore.Contracts.dll"))
        if package == "Hexalith.EventStore.Contracts":
            record["contractsDll"] = sha(archive.read("lib/net11.0/Hexalith.EventStore.Contracts.dll"))
        for dep in meta.iter("{*}dependency"):
            if dep.get("id") == "Hexalith.Commons.UniqueIds":
                record["uniqueIds"] = dep.get("version")
    return record


def surfaces(root, body, directory):
    selected = owners.surfaces(root)
    selected["Hexalith.Platform.CatalogBuilder"] += owners.COMPLETE_CATALOG_REFERENCES
    selected["Hexalith.Platform.EventStoreHost"] += (
        "Hexalith.Folders.EventStoreExtensions", "Hexalith.Projects.EventStoreExtensions")

    def restore(argv, **kwargs):
        # Keep audit enabled. Use the existing cache as an additional local feed.
        return subprocess.run([*argv, "--source", str(CACHE), "--source", "https://api.nuget.org/v3/index.json"],
                              **kwargs)

    docs, packages = owners.restore_surfaces(body, directory, selected, run=restore)
    closure = owners.owner_closure(docs)
    return packages, closure, {name: sorted(k for k in doc["libraries"] if
        k.startswith(("Hexalith.Commons.UniqueIds/", "Aspire.Hosting/", "Dapr.Client/")))
        for name, doc in docs.items()}


def release(root, work, version):
    directory = work / version
    directory.mkdir()
    commit = tag(BUILDS, version)
    require(commit, "unavailable Builds sibling tag v" + version)
    local_tag = tag(root / "references/Hexalith.Builds", version)
    require(local_tag in (None, commit), "conflicting local Builds tag " + version)
    receipt = builds_publication.verify_release({"releaseTag": "v" + version}, commit,
        read=lambda path: github("repos/Hexalith/Hexalith.Builds/" + path))
    body = blob(BUILDS, commit, CATALOG)
    catalog = directory / "catalog.props"
    catalog.write_bytes(body)
    view = current_catalog_view.verify_unified_catalog(body, sha(body))
    pins = run(root, "python3", "-B", "eng/verify-platform-pins.py", "--catalog", catalog, "--catalog-sha256", sha(body))
    xml = ET.fromstring(body)
    index = json.loads(blob(BUILDS, commit, "Props/release-declarations.json"))
    provenance = json.loads(blob(root, "HEAD", DECL + "/provenance.json"))
    declarations = {}
    for owner, pinned in provenance.items():
        repo = pinned["repository"]
        ref = ROOT / "references" / repo
        value = xml.findtext("PropertyGroup/Hexalith" + repo.split(".")[1] + "Version")
        entry = index[owner + "/" + value]
        public = official(repo, value)
        require(entry["commit"] == public and entry["repository"] == repo and entry["version"] == value
                and entry["source"] == MANIFEST and sha(blob(ref, public, MANIFEST)) == entry["sha256"],
                "release declaration " + owner + " " + value)
        local = tag(ref, value)
        require(local in (None, public), "conflicting local tag " + repo + " " + value)
        declarations[owner] = dict(version=value, commit=public, localTag=local, sha256=entry["sha256"],
                                   matchesProvenance=entry == pinned)
    declarations["eventstore"]["sourceTree"] = git(root / "references/Hexalith.EventStore",
                                                  "rev-parse", declarations["eventstore"]["commit"] + ":src")
    tool = owners.archive_path(CACHE, TOOL, version)
    cached = tool.exists()
    if not cached:
        tool = directory / tool.name
        tool.write_bytes(tools.download(version))
    cli = inspect(tool, TOOL, version, commit)
    cli["cached"] = cached
    # Invoke the signed tool directly, without installing it or editing any manifest.
    with zipfile.ZipFile(tool) as archive:
        archive.extractall(directory / "cli")
    dll = directory / "cli/tools/net11.0/any/Hexalith.Builds.Module.Cli.dll"
    cli["executor"] = subprocess.check_output(["dotnet", dll, "--version"], cwd=directory, text=True).strip()
    require(cli["executor"] == version + "+" + commit, "CLI source v" + version)
    packages, closure, resolved = surfaces(root, body, directory)

    def verify(item):
        package, selection = item
        owner = declarations[package.split(".")[1].lower()]
        require(owner["version"] == selection["version"], "catalog selection " + package)
        path = owners.archive_path(packages, package, selection["version"])
        return package, inspect(path, package, selection["version"], owner["commit"])

    with ThreadPoolExecutor(max_workers=4) as pool:
        archives = dict(pool.map(verify, closure.items()))
    locked = owners.load_lock(root / "eng/owner-packages.lock.json")["packages"]
    drift = sorted(set(archives).symmetric_difference(e["id"] for e in locked) |
                   {e["id"] for e in locked if archives.get(e["id"], {}).get("contentHash") != e["contentHash"]
                    or archives.get(e["id"], {}).get("version") != e["version"]})
    require(cli["hostContracts"] == declarations["eventstore"]["version"]
            and cli["contractsDll"] == archives["Hexalith.EventStore.Contracts"]["contractsDll"],
            "packaged host EventStore.Contracts v" + version)
    tree = set(git(BUILDS, "ls-tree", "-r", "--name-only", commit).splitlines())
    enrollment = "Github/governed-provenance/candidate-enrollment.json"
    return dict(commit=commit, localTag=local_tag,
                releaseId=receipt["releaseId"], marker=receipt["markers"]["hexalith-release"],
                tool=cli, blob=git(BUILDS, "rev-parse", commit + ":" + CATALOG), sha256=sha(body),
                appHostExit=pins.returncode, consumers=len(view["consumers"]), resolved=resolved,
                owners=declarations, archives=archives, ownerLockDrift=drift,
                pins={k: xml.findtext("PropertyGroup/" + k) for k in (
                    "HexalithAspireAppHostSdkVersion", "HexalithAspireHostingDaprVersion", "HexalithDaprCliVersion",
                    "HexalithDaprRuntimeVersion", "HexalithCommonsVersion", "HexalithFrontComposerVersion",
                    "_HexalithPublishedWorksVersion")},
                candidateWorkflow=".github/workflows/candidate-consumer.yml" in tree,
                qualificationSource="src/libraries/Hexalith.Builds.Tooling/CandidatePolicy/ToolQualification.cs" in tree,
                enrollments=len(json.loads(blob(BUILDS, commit, enrollment))) if enrollment in tree else None)
