"""Measure each workspace's inputs independently of its direct Platform tool lock."""
import json
import re
import xml.etree.ElementTree as ET

from replay import (BUILDS, CACHE, CATALOG, DECL, MANIFEST, ROOT, TOOL, TOOLS, blob, clean, clone,
                    git, links, observe_tool, require, sha, tag)
import builds_tool_lock
import current_tuple_source as source
import owner_packages_lock
from releases import inspect


def workspace(name, store, rev, work, platform_tool=None):
    direct = links(store, rev)
    builds = direct["Hexalith.Builds"]
    technical = name == "Platform"
    platform = rev if technical else direct["Hexalith.Platform"]
    platform_repo = store if technical else store / "references/Hexalith.Platform"
    producer = links(platform_repo, platform)["Hexalith.Builds"]
    binding = json.loads(blob(platform_repo, platform, "eng/builds-tuple.json"))
    lock = json.loads(blob(platform_repo, platform, "eng/builds-tool.lock.json"))
    pinned = builds_tool_lock.locked_entry(lock, binding["version"])
    path = owner_packages_lock.archive_path(CACHE, TOOL, pinned["version"])
    require(path.is_file(), f"unavailable Platform archive {name} {pinned['version']}")
    builds_tool_lock.require_locked(pinned, path.read_bytes())
    if technical:
        root = store
        tool = {key: platform_tool[key] for key in ("restore", "version", "executor")}
        workflow = ".github/workflows/tuple-ci.yml"
    else:
        root = work / (name + "-" + rev)
        clone(store, root, rev)
        tool = observe_tool(root)
        workflow = ".github/workflows/ci.yml"
    clean(root)
    manifest = json.loads((root / TOOLS).read_bytes())["tools"] if (root / TOOLS).exists() else {}
    declared = manifest.get(TOOL.lower(), {}).get("version")
    ci = root / ".github/hexalith-ci.json"
    config = json.loads(ci.read_bytes()) if ci.exists() else {}
    callers = sorted(set(re.findall(r"Hexalith/Hexalith\.Builds/\.github/workflows/[^@]+@([\w.-]+)",
                                    (root / workflow).read_text())))
    refs = {ref: git(BUILDS, "rev-parse", ref + "^{commit}") for ref in callers}
    ref = store / "references/Hexalith.Builds"
    tags = git(BUILDS, "tag", "--points-at", builds, "--list", "v*").splitlines()
    executor = tool["executor"]
    if declared:
        require(executor and not tool["restore"], name + " CLI unavailable " + declared)
        require(executor == declared + "+" + str(tag(BUILDS, declared)), name + " CLI source")
    else:
        require(not executor and tool["version"] != 0, name + " unexpected fallback CLI")
    props = ET.fromstring(blob(ref, builds, CATALOG))
    es = store / "references/Hexalith.EventStore"
    es_rev = direct["Hexalith.EventStore"]
    return dict(revision=rev, directCount=len(direct), builds=builds, eventStore=es_rev,
                eventStoreManifest=sha(blob(es, es_rev, MANIFEST)),
                eventStoreTree=git(es, "rev-parse", es_rev + ":src"),
                platformBinding=binding,
                platformDeclared=json.loads(blob(platform_repo, platform, TOOLS))["tools"][TOOL.lower()]["version"],
                platform=platform, platformBuilds=producer, platformTool=pinned,
                platformRange=json.loads(blob(platform_repo, platform, "hexalith-platform.json"))["toolVersionRange"],
                platformTagCommit=tag(BUILDS, binding["version"]),
                platformEventStore=links(platform_repo, platform)["Hexalith.EventStore"],
                platformSnapshot=json.loads(blob(platform_repo, platform, DECL + "/provenance.json"))["eventstore"],
                ciCd=direct.get("Hexalith.CiCd"), ciWorkflow=workflow, ciRefs=refs,
                ciConfig={k: config[k] for k in ("buildsTag", "dotnetTools", "moduleManifest") if k in config},
                siblingTags=tags, directTags={t: tag(ref, t[1:]) for t in tags},
                catalogBlob=git(ref, "rev-parse", builds + ":" + CATALOG),
                catalog={k: props.findtext("PropertyGroup/Hexalith" + k + "Version") for k in
                         ("EventStore", "AspireAppHostSdk", "DaprCli", "DaprRuntime", "Commons")},
                declared=declared, **tool)


def selection(root, rev):
    recorded = source.decode(blob(root, rev, source.BINDING))
    actual = source.create_binding(root, rev)
    stale = {}
    for owner, row in actual["ownerSources"].items():
        if recorded["ownerSources"][owner] != row:
            stale[owner] = dict(recorded=recorded["ownerSources"][owner], active=row)
    try:
        source.verify_checkout(root, rev)
        refusal = None
    except ValueError as error:
        refusal = str(error)
    provenance = source.decode(blob(root, rev, source.PROVENANCE))
    snapshots = {name: sha(blob(root, rev, DECL + "/" + name + ".json")) for name in provenance}
    mcp = ET.fromstring(blob(root / "references/Hexalith.McpCli", "HEAD", "Directory.Build.props"))
    return dict(staleBindings=stale, checkoutRefusal=refusal, snapshotSha256=snapshots,
                provenanceSha256=sha(blob(root, rev, source.PROVENANCE)),
                boundProvenanceSha256=recorded["packageProvenanceSha256"],
                mcpUniqueIds=mcp.find(".//PackageVersion[@Update='Hexalith.Commons.UniqueIds']").get("Version"),
                qualifications=len(json.loads(blob(root, rev, "eng/tool-qualification/active.v1.json"))["records"]))


def roots(work, snapshot, heads, copies, reports):
    result = {}
    for name, old in snapshot.items():
        repo = ROOT if name == "Platform" else ROOT.parent / name.lower()
        latest = heads[name]
        for label, rev in (("snapshot", old["revision"]), ("current", latest)):
            if name == "Platform":
                row = workspace(name, copies[label], rev, work, reports[label])
            elif label == "snapshot" or rev != old["revision"]:
                row = workspace(name, repo, rev, work)
            else:
                row = result[name]["snapshot"]
            if label == "snapshot":
                require(old["toolVersion"] == row["executor"], name + " SM-3 CLI source")
            result.setdefault(name, {})[label] = row
    versions = {row["declared"] for pair in result.values() for row in pair.values()} - {None}
    versions.update(row["platformTool"]["version"] for pair in result.values() for row in pair.values())
    archives = {v: inspect(owner_packages_lock.archive_path(CACHE, TOOL, v), TOOL, v, tag(BUILDS, v))
                for v in sorted(versions)}
    return result, archives
