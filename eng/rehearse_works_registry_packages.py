#!/usr/bin/env python3
"""Offline, nonqualifying Registry rehearsal in disposable direct-only source exports."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

from owner_packages_lock import ROOT, content_hash, registry_lock

ES = "Hexalith.EventStore."
WORKS = "Hexalith.Works."
HOST = "Hexalith.Platform.EventStoreHost"
IDENTITY = "Hexalith.Platform.Identity.Tests"
STARTUP = "Hexalith.Platform.Works.Tests"
REQUIRED = (ES + "Gateway", ES + "Server", WORKS + "Server", WORKS + "Contracts")
JOINED = ("ConfidentialRequestsReachAuthenticatedMvcRoutesWithoutAListener",
          "JoinedGatewayChecksSignedIdentityAndOwnerShapeBeforeMediator",
          "GatewayRefusesAmbiguousOrUnreadyBootstrapBeforeRegistering",
          "RegistryCatalogAndLoadedOwnersMatchTheSelection")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(root, *args):
    return subprocess.check_output(["git", "-c", "submodule.recurse=false", *args], cwd=root,
                                   env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1"))


def source_identity(root):
    revision = git(root, "rev-parse", "HEAD").decode().strip()
    delta = hashlib.sha256(git(root, "diff", "--binary", "HEAD", "--", ".", ":(exclude)references"))
    for name in sorted(git(root, "ls-files", "-o", "--exclude-standard", "-z").split(b"\0")):
        if name:
            path = root / os.fsdecode(name)
            require(path.is_file() and not path.is_symlink(), "Invalid export")
            delta.update(name + b"\0" + hashlib.sha256(path.read_bytes()).digest())
    return dict(revision=revision, overlaySha256=delta.hexdigest())


def package(path, name, version, revision):
    with zipfile.ZipFile(path) as archive:
        manifests = [n for n in archive.namelist() if n.endswith(".nuspec")]
        require(len(manifests) == 1 and len(archive.namelist()) == len(set(archive.namelist())), "Ambiguous archive")
        metadata = ET.fromstring(archive.read(manifests[0])).find("{*}metadata")
        repo = metadata.find("{*}repository")
        producer = "Hexalith.Works" if name.startswith(WORKS) else "Hexalith.EventStore"
        require(metadata.findtext("{*}id") == name and metadata.findtext("{*}version") == version
                and repo is not None and repo.get("commit") == revision
                and repo.get("url", "").removesuffix(".git").lower() == "https://github.com/hexalith/" + producer.lower(),
                "Wrong producer or revision for " + name)
        member = "lib/net11.0/" + name + ".dll"
        return dict(version=version, contentHash=content_hash(path.read_bytes()), assemblySha256=sha(archive.read(member)))


def selection(report):
    """Require the complete owner CI inventory for both modes before reporting success."""
    for mode in ("source", "package"):
        row = report[mode]
        intents = row["selection"]["intents"]
        require(row["tests"] == sorted(JOINED) and row["selection"]["root"] == report["catalogDigest"]
                and len(intents) == 20 and all(intents.values()), "Missing joined inventory")
    require(report["source"] == report["package"], "Joined selections differ")
    require(len(report["WorksRegistryStartupTests"]) == 5 and len(report["WorksRegistryBindingTests"]) == 1,
            "Missing startup inventory")
    require(report["prebuild"] == report["launcher"] and set(report["prebuild"]) == set(REQUIRED)
            and report["writer"][WORKS + "Server"] == report["launcher"][WORKS + "Server"],
            "Inconsistent owner selection")
    require(report["qualifying"] is False and report["writerClearance"] == "withheld", "Invalid rehearsal scope")


def check_tests(xml, expected):
    rows = ET.parse(xml).findall(".//test")
    require(sorted(row.get("method") for row in rows) == sorted(expected)
            and all(row.get("result") == "Pass" for row in rows), "Required Registry tests missing or unsuccessful")
    return sorted(expected)


def validate_output(directory, packages, required):
    result = {}
    for name in required:
        dll = directory / (name + ".dll")
        digest = sha(dll.read_bytes())
        require(packages[name]["assemblySha256"] == digest, "Loaded owner differs from package " + name)
        result[name] = digest
    return result


def pack(root, feed, version, revision, run, eventstore):
    # Use the same manifests and pack settings as the release tools. Only build
    # the owner closure needed by the host, writer and offline startup suites.
    if eventstore:
        sys.path.insert(0, str(root / "tools"))
        packer = runpy.run_path(str(root / "tools/pack-release-packages.py"))
        projects = {p.package_id: p.project for p in packer["load_release_manifest"]()}
        names = [ES + n for n in ("Contracts", "Client", "ServiceDefaults", "DomainService", "Server",
                                  "Admin.Abstractions", "Gateway", "Testing", "Aspire")]
    else:
        packer = runpy.run_path(str(root / "scripts/pack-release-packages.py"))
        projects = {p.package_id: p.project for p in packer["load_manifest"]()}
        names = list(projects)
    result = {}
    props = dict(Version=version, PackageVersion=version, SourceRevisionId=revision,
                 RepositoryCommit=revision, UseHexalithProjectReferences="false", ContinuousIntegrationBuild="true")
    for name in names:
        project = root / projects[name]
        if eventstore:
            run(["dotnet", "restore", project, "-p:Configuration=Release"], root, props)
            command, _ = packer["_build_pack_command"](str(project), feed, version, False)
        else:
            # IntegrationTests restored and built all five manifest projects.
            # Pack those exact outputs without a second compilation.
            command = ["dotnet", "pack", project, "-c", "Release", "--output", feed,
                       "--no-build", "--artifacts-path", feed.parent / "writer"]
        run([*command, "--no-restore"], root, props)
        result[name] = package(feed / f"{name}.{version}.nupkg", name, version, revision)
    if not eventstore:
        packer["validate_output_inventory"](feed, packer["load_manifest"](), version)
    return result


def export(root, directory):
    identity = source_identity(root)
    git(root, "clone", "-q", "--shared", "--no-checkout", "--", str(root), str(directory))
    git(directory, "checkout", "-q", "--detach", identity["revision"])
    changes = git(root, "diff", "--name-only", "-z", "HEAD", "--", ".", ":(exclude)references")
    untracked = git(root, "ls-files", "-o", "--exclude-standard", "-z", "--", ".", ":(exclude)references")
    for name in (changes + untracked).split(b"\0"):
        if not name:
            continue
        path = Path(os.fsdecode(name))
        destination = directory / path
        require(not (root / path).is_symlink() and not destination.is_symlink(), "Unsupported linked source")
        if (root / path).is_file():
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / path, destination)
        else:
            destination.unlink(missing_ok=True)
    require(source_identity(directory) == identity, "Source export changed")
    return identity


def rehearsal(works, eventstore, work, report):
    producers = work / "producers"
    producers.mkdir()
    es, owner = producers / "eventstore", producers / "works"
    roots = {"eventstore": eventstore, "works": works, "platform": ROOT,
             "builds": Path(os.environ["HexalithBuildsRoot"]).resolve()}
    platform = work / "consumer/platform"
    platform.parent.mkdir()
    builds = work / "catalog"
    identities = report["inputs"] = {key: export(roots[key], dest) for key, dest in
                                      (("eventstore", es), ("works", owner), ("platform", platform), ("builds", builds))}
    revision = identities["works"]["revision"]
    for root in (owner, es):
        link = root / "references/Hexalith.Builds"
        if link.is_dir():
            link.rmdir()
        link.symlink_to(builds, target_is_directory=True)
    os.environ.setdefault("HexalithPartiesRoot", str(ROOT / "references/Hexalith.Parties"))
    require(git(roots["works"], "rev-parse", "HEAD:references/Hexalith.Parties").decode().strip()
            == git(Path(os.environ["HexalithPartiesRoot"]), "rev-parse", "HEAD").decode().strip(), "Wrong Parties input")
    (owner / "references/Hexalith.Platform").rmdir()
    (owner / "references/Hexalith.Platform").symlink_to(platform, target_is_directory=True)
    # Reuse the Works verifier's hash-checked tool extraction.
    # Require a cache-only audit configuration for the disposable owner feeds.
    g5 = runpy.run_path(str(owner / "scripts/verify-registry-g5.py"))
    tool = g5["tool_root"](owner, work)
    cache = Path(os.environ.get("NUGET_PACKAGES", Path.home() / ".nuget/packages")).resolve()
    packages = work / "packages"
    packages.mkdir()
    for entry in cache.iterdir():
        if entry.is_dir() and os.access(entry, os.R_OK | os.X_OK) and not entry.name.lower().startswith((ES.lower(), WORKS.lower())):
            private = packages / entry.name
            private.mkdir()
            for version in entry.iterdir():
                if version.is_dir():
                    (private / version.name).symlink_to(version, target_is_directory=True)
    feed = work / "feed"
    feed.mkdir()
    if not os.environ.get("RestoreConfigFile"):
        offline, args = g5["offline_restore"](work / "offline")
        os.environ.update(offline, **dict(arg[3:].split("=", 1) for arg in args))
    config = Path(os.environ["RestoreConfigFile"])
    doc = ET.parse(config)
    require([entry.get("value") for entry in doc.findall("./auditSources/add")] == [g5["AUDIT"] + "index.json"],
            "Cached audit data required")
    sources = doc.find("packageSources")
    sources.clear()
    ET.SubElement(sources, "clear")
    ET.SubElement(sources, "add", key="rehearsal", value=str(feed))
    doc.write(work / "NuGet.Config")
    env = dict(os.environ, HexalithBuildsRoot=str(builds), HexalithBuildsPublishedToolRoot=str(tool),
               NUGET_PACKAGES=str(packages), RestorePackagesPath=str(packages), RestoreSources=str(feed),
               RestoreConfigFile=str(work / "NuGet.Config"), RestoreAdditionalProjectSources="",
               HEXALITH_PLATFORM_ROOT=str(platform), DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="true",
               MSBUILDDISABLENODEREUSE="1", DOTNET_CLI_TELEMETRY_OPTOUT="1")
    for key in ("WorksRegistryOwnerBin", "WorksRegistryOwnerRoot", "WorksRegistryOwnerRevision", "HexalithEventStoreRoot",
                "HexalithEventStoreVersion", "HexalithWorksVersion", "WorksRegistryPackageBinding", "PlatformEventStoreExtensionBindings",
                "RegistryBindingRoot", "RegistryBindingRevision", "WorksAllowLocalEventStoreCandidate", "GITHUB_ENV"):
        env.pop(key, None)

    def run(command, cwd=platform, props=None):
        args = [str(arg) for arg in command]
        if props:
            args.extend(f"-p:{key}={value}" for key, value in props.items())
        print("Running", *args[:3], flush=True)
        subprocess.run(args, cwd=cwd, env=env, check=True, timeout=600)

    esversion, wversion = "99.0.0", "99.0.1"
    inventory = report["archives"] = pack(es, feed, esversion, identities["eventstore"]["revision"], run, True)
    env.update(HexalithEventStoreVersion=esversion, WorksAllowLocalEventStoreCandidate="true",
               WorksSdkCandidateFeed=str(feed), WorksPlatformCandidateFeed=str(feed))
    works_feed = work / "works-feed"
    works_feed.mkdir()

    def build(root, name, key, props, folder="tests"):
        destination = work / key
        run(["dotnet", "build", root / folder / name / (name + ".csproj"), "-c", "Release",
             "--artifacts-path", destination, "-m:3"], root, props)
        return destination / "bin" / name / "release"

    writer = build(owner, "Hexalith.Works.IntegrationTests", "writer",
                   dict(PlatformWorksRuntimeRoot=str(platform), Version=wversion, PackageVersion=wversion, SourceRevisionId=revision,
                        RepositoryCommit=revision, ContinuousIntegrationBuild="true", UseHexalithProjectReferences="false"))
    inventory.update(pack(owner, works_feed, wversion, revision, run, False))
    ET.SubElement(sources, "add", key="works", value=str(works_feed))
    doc.write(work / "NuGet.Config")
    env["RestoreSources"] = str(feed) + ";" + str(works_feed)

    report["writer"] = validate_output(writer, inventory, [WORKS + "Server", WORKS + "Contracts"])
    for key in ("WorksAllowLocalEventStoreCandidate", "WorksSdkCandidateFeed", "WorksPlatformCandidateFeed"):
        env.pop(key)
    env.update(WorksRegistryOwnerRoot=str(owner), WorksRegistryOwnerBin=str(writer), WorksRegistryOwnerRevision=revision,
               WORKS_REGISTRY_REHEARSAL=str(work))
    startup = build(platform, STARTUP, "startup", dict(HexalithWorksRegistryQualification="true"))
    for cls, method, count in (("WorksRegistryStartupTests", "ActorStartupRequiresOneOwnerAdapterAndOneDelegationVerifier", 5),
                               ("WorksRegistryBindingTests", "ExportOwnerCatalogAndLauncherBinding", 1)):
        xml = work / (cls + ".xml")
        run(["dotnet", startup / (STARTUP + ".dll"), "-class", STARTUP + "." + cls, "-xml", xml])
        report[cls] = check_tests(xml, [method] * count)
    env.update(WORKS_REGISTRY_CATALOG=str(work / "catalog.json"), WORKS_REGISTRY_DIGEST=(work / "digest").read_text())
    report["catalogDigest"] = env["WORKS_REGISTRY_DIGEST"]
    report["catalogSha256"] = sha((work / "catalog.json").read_bytes())

    def joined(mode, binary):
        xml = work / (mode + ".xml")
        env["WORKS_REGISTRY_SELECTION"] = str(work / (mode + ".json"))
        filters = [item for name in JOINED for item in ("-method", IDENTITY + ".WorksRegistryServerTests." + name)]
        run(["dotnet", binary / (IDENTITY + ".dll"), *filters, "-xml", xml])
        report[mode] = dict(tests=check_tests(xml, JOINED), selection=json.loads(Path(env["WORKS_REGISTRY_SELECTION"]).read_bytes()))

    validate_output(startup, inventory, [WORKS + "Server", WORKS + "Contracts"])
    joined("source", build(platform, IDENTITY, "source",
                           dict(UseHexalithProjectReferences="true", HexalithEventStoreRoot=str(es))))
    for key in ("WorksRegistryOwnerRoot", "WorksRegistryOwnerBin", "HexalithPartiesRoot", "WORKS_ROOT", "EVENTSTORE_ROOT", "HexalithCatalogOfflineEventStore"):
        env.pop(key, None)
    # Protection embeds one owner data file in every host. Preserve only the
    # bytes at Platform's recorded gitlink and reject a changed successor plan.
    plan = "tools/ext-protection-1/plan.json"
    pin = git(platform, "rev-parse", "HEAD:references/Hexalith.EventStore").decode().strip()
    data = git(es, "show", f"{pin}:{plan}")
    require((es / plan).read_bytes() == data, "Protection owner plan drift")
    resource = platform / "references/Hexalith.EventStore" / plan
    resource.parent.mkdir(parents=True, exist_ok=True)
    resource.write_bytes(data)
    report["protectionPlanSha256"] = sha(data)
    shutil.rmtree(producers)
    require(not owner.exists() and not es.exists(), "Source fallback available")
    props = dict(UseHexalithProjectReferences="false", WorksRegistryPackageBinding="true",
                 HexalithWorksVersion=wversion, HexalithEventStoreVersion=esversion)
    static = platform / "src" / HOST / "WorksRegistry.props"
    generated = work / "works-registry.props"
    graphs = {}
    report["imports"] = {}

    for key, binding in (("prebuild", static), ("launcher", generated)):
        options = dict(props, PlatformEventStoreExtensionBindings=str(binding))
        if key == "prebuild":
            options["RegistryBindingRevision"] = revision
        project = platform / "src" / HOST / (HOST + ".csproj")
        evaluate = ["dotnet", "msbuild", str(project), "-nologo", "-p:Configuration=Release",
                    *(f"-p:{name}={value}" for name, value in options.items())]
        evaluated = json.loads(subprocess.check_output([*evaluate,
            "-getProperty:DefineConstants,RegistryBindingRevision,RegistryBindingRoot", "-getItem:PackageReference,ProjectReference"],
            cwd=platform, env=env, timeout=90))
        properties, items = evaluated["Properties"], evaluated["Items"]
        symbols = properties["DefineConstants"].split(";")
        require(properties["RegistryBindingRevision"] == revision and not properties["RegistryBindingRoot"]
                and all(symbols.count(flag) == 1 for flag in ("HEXALITH_WORKS_REGISTRY", "HEXALITH_WORKS_REGISTRY_UI"))
                and {WORKS + "Server", WORKS + "Contracts"}.issubset({i["Identity"] for i in items["PackageReference"]})
                and all(Path(i["FullPath"]).resolve().is_relative_to(platform) for i in items["ProjectReference"]),
                "Wrong Registry import")
        report["imports"][key] = dict(sha256=sha(binding.read_bytes()), revision=revision)
        missing = subprocess.run([*evaluate, "-t:RequireRegistryBinding", "-p:DefineConstants=HEXALITH_WORKS_REGISTRY"],
                                 cwd=platform, env=env, capture_output=True, timeout=90)
        require(missing.returncode != 0 and b"both binding symbols" in missing.stdout + missing.stderr,
                "Missing UI symbol did not refuse")
        binary = build(platform, HOST, key, options, "src")
        report[key] = validate_output(binary, inventory, REQUIRED)
        graphs[key] = json.loads((work / key / "obj" / HOST / "project.assets.json").read_bytes())
    binary = build(platform, IDENTITY, "package", props)
    graphs["package"] = json.loads((work / "package/obj" / IDENTITY / "project.assets.json").read_bytes())
    validate_output(binary, inventory, REQUIRED)
    lock = registry_lock(graphs, packages, inventory)
    env["WORKS_REGISTRY_LOCK"] = str(work / "registry.lock.json")
    Path(env["WORKS_REGISTRY_LOCK"]).write_text(json.dumps(lock, indent=2))
    joined("package", binary)
    selection(report)
    require(all(source_identity(path) == identities[key] for key, path in roots.items()), "Input changed")
    report["result"] = "passed"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("works-root", "eventstore-root", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    require(sys.platform == "linux", "The protected peer fixtures require Linux")
    output = args.output.resolve()
    require(output.is_relative_to(Path(os.environ["TMPDIR"]).resolve()), "Use run-with-temp")
    output.mkdir()
    report = {"qualifying": False, "result": "refused", "writerClearance": "withheld"}
    try:
        rehearsal(args.works_root.resolve(), args.eventstore_root.resolve(), output, report)
    finally:
        (output / "report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()

