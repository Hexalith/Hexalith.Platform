"""Read-only, offline replay of the proposed design. No decision or evidence authority."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = Path(os.environ.get("NUGET_PACKAGES", Path.home() / ".nuget/packages"))
MEM = "Hexalith.Memories."
TEST = MEM + "Platform.CandidateTests"
READER = "Hexalith.Platform.CatalogBuilder"
CLIENT = "Hexalith.McpCli"
# The owner and Platform point at distinct direct McpCli Git objects.
# This is an object store only. Never resolve a project through the surrounding checkout.
CLIENT_OBJECTS = Path(os.environ.get("MEMORIES_MCPCLI_OBJECTS",
                                     ROOT.parent / "memories/references/Hexalith.McpCli")).resolve()
MANIFEST = "module/hexalith.module-manifest.v2.json"
COMPOSITION = "src/Hexalith.Platform.Composition/"
DECLARATIONS = COMPOSITION + "Declarations/"
PROPS = "Props/Directory.Packages.props"
EXCLUDED = {"parties", "projects", "eventstore"}
IDS = [TEST + ".IngestSearch." + name for name in ("FindsAcceptedItem", "RejectsAnonymousSearch")]
TOOL = "Hexalith.Builds.Module.Cli"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate " + key)
        result[key] = value
    return result


def read_plan():
    return json.loads((HERE / "inventory.v1.json").read_bytes(), object_pairs_hook=unique)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def git(owner, *args):
    repo = ROOT / ("references/Hexalith." + owner) if owner else ROOT
    if owner == "OwnerClient":
        repo = CLIENT_OBJECTS
    return subprocess.check_output(["git", "-c", "core.commitGraph=false", "-C", repo, *args],
                                   env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="file"))


def blob(owner, sha, path):
    return git(owner, "show", sha + ":" + path)


def links(owner, sha):
    return {line.split("/")[-1].removeprefix("Hexalith."): line.split()[2]
            for line in git(owner, "ls-tree", sha, "references/").decode().splitlines()
            if line.startswith("160000 ")}


def compare(expected, actual, label):
    for name in sorted(expected.keys() | actual.keys()):
        require(name in expected and name in actual and actual[name] == expected[name], label + " " + name)


def owners(direct):
    """Inspect every direct gitlink, including repos without a canonical owner declaration."""
    rows = []
    for name, revision in direct.items():
        paths = git(name, "ls-tree", "--name-only", revision, "module/").decode().splitlines()
        manifest = next((p for p in paths if p.endswith("module-manifest.v2.json")), None)
        modules = json.loads(blob(name, revision, manifest))["modules"] if manifest else []
        platform = links(name, revision).get("Platform")
        rows.append(dict(owner=name, revision=revision, manifest=manifest, platform=platform,
                         profiles=[t["name"] + "/" + t["mode"] for m in modules for t in m.get("tests", [])],
                         servers=[s["id"] for m in modules for s in m["identity"]["servers"]],
                         flows=[f["name"] for m in modules for f in m["lifecycle"]["criticalFlows"]]))
    return rows


def tool_identity(plan):
    tool = plan["tool"]
    require(tool["id"] == TOOL and tool["version"] == "6.25.0", TOOL)
    require(json.loads((ROOT / "eng/builds-tuple.json").read_bytes()) ==
            dict(schemaVersion=2, version="6.25.0", releaseTag="v6.25.0"), "Builds tuple")
    require(json.loads((ROOT / "hexalith-platform.json").read_bytes())["toolVersionRange"] == "[6.25.0, 7.0.0-0)",
            "Platform tool range")
    manifest = json.loads((ROOT / ".config/dotnet-tools.json").read_bytes())
    require(manifest["isRoot"] and manifest["tools"][TOOL.lower()] ==
            dict(version="6.25.0", commands=["hexalith-module"], rollForward=False), TOOL + " manifest")
    lock, = json.loads((ROOT / "eng/builds-tool.lock.json").read_bytes())["packages"]
    path = CACHE / TOOL.lower() / "6.25.0"
    package = path / (TOOL.lower() + ".6.25.0.nupkg")
    raw = package.read_bytes()
    require(digest(raw) == tool["sha256"] and lock == dict(id=TOOL, version="6.25.0",
            contentHash=base64.b64encode(hashlib.sha512(raw).digest()).decode()), TOOL + " archive")
    folder = "tools/net11.0/any/"
    with zipfile.ZipFile(package) as archive:
        for name in [TOOL, "Hexalith.Builds.Tooling", "g4-host/Hexalith.Builds.Module.AppHost",
                     "g4-host/bin/EventStoreHost/Hexalith.Builds.Module.EventStoreHost"]:
            member = folder + name + ".dll"
            require(archive.read(member) == (path / member).read_bytes(), name + " archive member")
    actual = subprocess.check_output(["dotnet", "tool", "run", "hexalith-module", "--", "--version"],
                                     cwd=ROOT, text=True, timeout=30, env=dict(os.environ,
                                     DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1")).strip()
    require(actual == "6.25.0+" + plan["builds"], TOOL + " executing version")
    return actual


def source_inputs(plan):
    require(plan["memories"] == "2a1431bc7e9392a18a0376e6df5949e76cc98c22"
            and plan["pickup"] == "9793896cb39e93581307e7317acd49b11ae3b699"
            and plan["original"] == "a3e72d37149838834c89703927538691d4221887", "Memories source")
    require(plan["buildsMain"] == "29b3dcba9735912b0e321dc5b2287313eb6d490e", "Builds main")
    require(plan["schema"] == "platform-candidate-design.v1", "inventory schema")
    for key in ["platform", "builds", "buildsMain", "memories", "original", "client"]:
        require(re.fullmatch("[0-9a-f]{40}", plan[key]), key)
    base, builds, main = plan["platform"], plan["builds"], plan["memories"]
    require(base == "5d083df0625d6172adf8352393ad470e8b55b80b", "Platform baseline")
    direct = links("", base)
    compare(direct, links("", "HEAD"), "Platform gitlink")
    compare(direct, plan["platformDirect"], "Platform pin")
    compare(links("Memories", main), plan["ownerDirect"], "Memories pin")
    for key in ["original", "pickup"]:
        compare(plan["originalDirect"], links("Memories", plan[key]), key+" pin")
    require(builds == direct["Builds"] == plan["ownerDirect"]["Builds"]
            == git("Builds", "rev-parse", "v6.25.0^{commit}").decode().strip(), "Builds")
    require(plan["client"] == plan["ownerDirect"]["McpCli"], CLIENT)
    for name, old, new, tree in [("Builds", builds, plan["buildsMain"], "src"),
                                  ("Memories", main, plan["original"], "src")]:
        require(git(name, "rev-parse", old + ":" + tree) == git(name, "rev-parse", new + ":" + tree),
                name + " source drift")
    catalog = blob("Builds", builds, PROPS)
    require(catalog != blob("Builds", plan["buildsMain"], PROPS), "Builds main catalog")
    prior = plan["originalDirect"]["Platform"]
    composition = plan["ownerDirect"]["Platform"]
    require(git("", "rev-parse", "v2.33.0^{commit}").decode().strip() == composition
            and links("", composition)["Builds"] == builds, "Platform release")
    for path in ["eng/builds-tuple.json", ".config/dotnet-tools.json", "eng/owner-packages.lock.json",
                 "eng/builds-tool.lock.json", "hexalith-platform.json", "src"]:
        require(git("", "rev-parse", composition+":"+path) == git("", "rev-parse", base+":"+path),
                "Platform release " + path)
    require(git("McpCli", "rev-parse", direct["McpCli"]+":src") ==
            git("OwnerClient", "rev-parse", plan["client"]+":src"), CLIENT+" source")
    cli = ET.fromstring(blob("OwnerClient", plan["client"], "src/Hexalith.McpCli/Hexalith.McpCli.csproj"))
    require([p.get("Include") for p in cli.findall(".//PackageReference[@HexalithContracts='true']")] ==
            ["Hexalith.Projects.Contracts", "Hexalith.Parties.Contracts", "Hexalith.Tenants.Contracts"],
            CLIENT+" flagged Contracts")
    require(json.loads(blob("", prior, "eng/builds-tuple.json"))["version"] == "6.24.3"
            and links("", prior)["Builds"] != builds, "Memories Platform tuple")
    require(not git("Memories", "ls-tree", main, ".config/dotnet-tools.json"), "Memories tool manifest")
    for path in ["eng/owner-packages.lock.json", "eng/builds-tool.lock.json", DECLARATIONS+"provenance.json",
                 COMPOSITION+"PlatformServerBindings.cs", COMPOSITION+"PlatformCandidateProof.cs"]:
        require((ROOT / path).read_bytes().replace(b"\r\n", b"\n") == blob("", base, path).replace(b"\r\n", b"\n"), path)
    provenance = json.loads(blob("", base, DECLARATIONS+"provenance.json"))
    snapshots = {}
    for owner, row in provenance.items():
        data = (ROOT / (DECLARATIONS + owner + ".json")).read_bytes()
        require(digest(data) == row["sha256"], owner + " snapshot")
        snapshots[owner] = data
    release = provenance["memories"]
    require(plan["version"] == release["version"] == "4.3.0", "Memories version")
    for rev in (release["commit"], direct["Memories"]):
        require(blob("Memories", rev, MANIFEST) == snapshots["memories"], "Memories release declaration")
    data = blob("Memories", main, MANIFEST)
    require(digest(data) == plan["declarationSha256"]
            and all(data == blob("Memories", plan[k], MANIFEST) for k in ("original", "pickup"))
            and data != snapshots["memories"], "Memories declaration")
    module, = json.loads(data)["modules"]
    old, = json.loads(snapshots["memories"])["modules"]
    require(module["tests"] == old["tests"] and len(module["tests"]) == 1 and
            [module["tests"][0][k] for k in ("name", "mode", "executor")] ==
            ["functional-retention", "source", "python3"], "functional-retention")
    additions = [e for e in module["runtime"]["extensions"] if e not in old["runtime"]["extensions"]]
    require(len(additions) == 1 and additions[0]["packageId"] == MEM+"Server", "Memories bindings")
    inputs = additions[0]["configurationInputs"]
    require(len(inputs) == 12 and len([i for i in inputs if i["source"] == "secret"]) == 3, "workload inputs")
    secrets = [s for s in module["integration"]["secrets"] if s not in old["integration"]["secrets"]]
    require(sorted(s["configurationKey"] for s in secrets) ==
            sorted(i["key"] for i in inputs if i["source"] == "secret"), "workload secrets")
    egress = [e for e in module["integration"]["egress"] if e not in old["integration"]["egress"]]
    require([e["name"] for e in egress] == ["workload-issuer-explicit-token", "workload-issuer-discovered-token"]
            and all(e["protocol"] == "https" for e in egress), "workload egress")
    require(module["identity"]["dependencies"] == ["eventstore"] and not module["runtime"].get("eventStoreExtensions")
            and module["lifecycle"]["criticalFlows"] == [dict(name="ingest-and-search", surface="memories-api",
                                                              operations=["ingest", "search"])], "Memories flow")
    pins = ET.fromstring(catalog)
    require(pins.findtext(".//HexalithMemoriesVersion") == plan["version"], "Memories catalog version")
    return module, snapshots, provenance, pins, inputs


def suite(plan, module):
    profile = plan["profile"]
    expected = dict(name="platform-candidate", executor="mtp", mode="package", reportFormat="trx",
                    entry=f"tests/{TEST}/{TEST}.csproj", executionTimeoutSeconds=300, stopTimeoutSeconds=90)
    require(encode(profile) == encode(expected), "platform-candidate profile")
    require(plan["requiredTestIds"] == IDS, "requiredTestIds")
    config = plan["configuration"]
    require(config["client"] == [CLIENT, "modules", "--strict"] and config["agentEligibilityChange"] is False,
            CLIENT + " discovery")
    require(encode(config) == encode(dict(startupSeconds=600, pollSeconds=2, searchLimitSeconds=120,
            requestLimitSeconds=10, resource="memories", endpoint="dapr-invocation", surface="memories-api",
            invocationPrefix="/v1.0/invoke/memories/method/api/v1/", credentialSchema="hexalith.test-endpoint-credentials.v1",
            keepTransportOnRefusal=True, refusalChallenge="Bearer", caseQuery="cases",
            operations=["ingest", "search"], axis="syntactic", refusal=401, success=[202, 200],
            client=[CLIENT, "modules", "--strict"], agentEligibilityChange=False, selector="all",
            caseSource="runner-created-active-case", policyId="hexalith.platform.candidate-and-attachment-policy.v1")),
            "configuration")
    surface, = [s for s in module["surfaces"]["interfaces"] if s["name"] == config["surface"]]
    require(surface["server"] == "server" and surface["routePrefix"] == "/api/v1"
            and surface["protocol"] == "http" and surface["exposure"] == "public"
            and {o["name"]: o["kind"] for o in surface["operations"] if o["authorizationPolicy"] == "authenticated"}
            == dict(ingest="command", search="query", cases="query", tenant="command"), "memories-api")
    proposed = {**module, "tests": module["tests"] + [profile]}
    return encode({"schema": "hexalith.module-manifest.v2", "modules": [proposed]})


def check_closure(snapshots, supplied, verified_active):
    """Model the proposed selection, preparation and replay rule. Never authenticates an input."""
    compare({name: verified_active if name == "memories" and verified_active is not None else digest(data)
             for name, data in snapshots.items()},
            {name: digest(data) for name, data in supplied.items()}, "declaration")


def index(rows):
    return unique((row["id"], row) for row in rows)


def processes(plan, module):
    servers = {s["id"] for s in module["identity"]["servers"] if s["enabled"] and s["required"]}
    bindings = blob("", plan["platform"], COMPOSITION+"PlatformServerBindings.cs").decode()
    services = dict(re.findall(r'\["memories/(\w+)"\] = "(src/[^"]+\.csproj)"', bindings))
    require(servers == services.keys() == {"server", "domain", "clock", "telemetry"}, "Memories services")
    entries = {s: Path(path).stem for s, path in services.items()}
    entries.update(reader=READER, gateway="Hexalith.Builds.Module.EventStoreHost", model="Hexalith.Builds.Module.AppHost",
                   client=CLIENT, suite=TEST)
    expected = {key: dict(entry=name, role={"client": "mcpcli", "suite": "tests"}.get(key, "composed-host"))
                for key, name in entries.items()}
    compare(expected, plan["processes"], "consumer")
    tools = {entries[key]: [key] for key in ["reader", "gateway", "model", "client"]}
    tools.update({TOOL: ["runner"], "Hexalith.Builds.Tooling": ["runner", "model"],
                  "Hexalith.Platform.Composition": ["model"], CLIENT+".Core": ["client"], CLIENT+".Mcp": ["client"]})
    compare(tools, {name: row["loads"] for name, row in index(plan["tools"]).items()}, "tool")
    return services


def candidate_graph(plan, services, catalog):
    """Walk actual project edges from all four services and add the proposed consumers."""
    projects = {Path(path).stem: path for path in services.values()}
    dependencies = {}
    pending = list(projects)
    while pending:
        name = pending.pop()
        root = ET.fromstring(blob("Memories", plan["memories"], projects[name]))
        deps = set()
        for ref in root.findall(".//ProjectReference"):
            child = Path(ref.get("Include").replace("\\", "/")).stem
            deps.add(child)
            if child.startswith(MEM) and child not in projects:
                projects[child] = "src/" + child + "/" + child + ".csproj"
                pending.append(child)
        dependencies[name] = sorted(deps)
        if name not in {Path(p).stem for p in services.values()}:
            private = name == MEM + "AccessTelemetry.Contracts"
            require(root.findtext(".//IsPackable") == ("false" if private else "true"), name + " packability")
            pin = catalog.find(f".//PackageVersion[@Include='{name}']")
            require(pin is None if private else pin is not None and pin.get("Version") == "$(HexalithMemoriesVersion)",
                    name + " catalog")
    projects[TEST] = plan["profile"]["entry"]
    contracts = [MEM+"AccessTelemetry.Contracts", MEM+"Contracts"]
    dependencies[TEST] = contracts
    expected = {name: set() for name in projects}

    def trace(name, consumer):
        if name in expected and consumer not in expected[name]:
            expected[name].add(consumer)
            for child in dependencies[name]:
                trace(child, consumer)

    for key, project in services.items():
        trace(Path(project).stem, key)
    for key in ("gateway", "reader"):
        trace(MEM+"EventStoreExtensions", key)
    for name in contracts:
        trace(name, "client")
    trace(MEM+"Contracts", "model")
    trace(TEST, "suite")
    rows = index(plan["candidate"])
    compare(projects, {name: row["project"] for name, row in rows.items()}, "candidate project")
    require(next(reversed(rows)) == TEST, TEST + " must be last")
    available = set(index(plan["released"]))
    stage = 0
    for name, row in rows.items():
        kind = ("test" if name == TEST else "service" if row["project"] in services.values()
                else "contracts" if name in contracts else "extension" if name == MEM+"EventStoreExtensions" else "server")
        rank = {"contracts": 0, "server": 1, "extension": 1, "service": 2, "test": 2}[kind]
        require(row["kind"] == kind and rank >= stage, name + " kind/order")
        stage = rank
        require(row["proof"] == ("private-nupkg" if rank < 2 else "release-dll"), name + " boundary")
        require(dependencies[name] == row["packages"], name + " package references")
        for dep in row["packages"]:
            require(dep in available, name + " dependency " + dep)
        require(sorted(row["loads"]) == sorted(expected[name]), name + " required loads " + str(sorted(expected[name])))
        if rank < 2:
            available.add(name)


# Independent process expectations for the chosen flow. Archive presence never proves a load.
RELEASE_LOADS = {
    "EventStore.Admin.Abstractions": "gateway", "EventStore.Aspire": "model",
    "EventStore.Client": "model server domain gateway reader client",
    "EventStore.Contracts": "model server domain gateway reader client",
    "EventStore.DomainService": "model server domain gateway reader",
    "EventStore.Gateway": "gateway", "EventStore.Server": "gateway",
    "EventStore.ServiceDefaults": "model server domain gateway reader",
    "McpCli.Abstractions": "client reader", "Parties.Contracts": "client", "Projects.Contracts": "client",
    "Tenants.Contracts": "model reader gateway client", "Tenants.Server": "model reader gateway",
    "Commons.UniqueIds": "model gateway",
}


def releases(plan, provenance, catalog):
    rows = index(plan["released"])
    compare({"Hexalith."+k: sorted(v.split()) for k, v in RELEASE_LOADS.items()},
            {k: sorted(v["loads"]) for k, v in rows.items()}, "released loads")
    locked = index(json.loads((ROOT / "eng/owner-packages.lock.json").read_bytes())["packages"])
    for name, row in rows.items():
        version = row["version"]
        owner = name.split(".")[1]
        kind = ("contracts" if name.endswith(".Contracts") else
                "server" if owner == "EventStore" or name.endswith(".Server") else "other")
        require(row["kind"] == kind, name + " kind")
        require(row["repository"] == "Hexalith/Hexalith." + owner, name + " owner")
        pin = catalog.find(f".//PackageVersion[@Include='{name}']")
        require(pin is not None and pin.get("Version") == "$(Hexalith"+owner+"Version)"
                and catalog.findtext(".//Hexalith"+owner+"Version") == version, name + " catalog")
        if owner == "Commons":
            require(name not in locked and row["commit"] == "1e57c417aa9b8717a1179867c6658429e76a5abf",
                    name + " refresh lock gap")
        else:
            require(locked.get(name) == dict(id=name, version=version, contentHash=row["archiveSha512"])
                    and provenance[owner.lower()]["commit"] == row["commit"], name + " release pin")
        path = CACHE / name.lower() / version / f"{name.lower()}.{version}.nupkg"
        require(base64.b64encode(hashlib.sha512(path.read_bytes()).digest()).decode() == row["archiveSha512"],
                name + " archive")
        with zipfile.ZipFile(path) as archive:
            require(digest(archive.read("lib/net11.0/" + name + ".dll")) == row["assemblySha256"], name + " member")
            meta = ET.fromstring(archive.read(name + ".nuspec")).find("{*}metadata")
            repo = meta.find("{*}repository")
            require(meta.findtext("{*}id") == name and meta.findtext("{*}version") == version
                    and repo.get("commit") == row["commit"] and repo.get("url") == "https://github.com/" + row["repository"],
                    name + " nuspec")
            deps = {d.get("id") for d in meta.findall(".//{*}dependency") if d.get("id").startswith("Hexalith.")}
            require(sorted(deps) == row["packages"] and deps <= rows.keys(), name + " transitive packages")
    intake = json.loads((ROOT / "eng/module-intake.json").read_bytes())["modules"]["tenants"]["releases"]
    tenant = provenance["tenants"]
    match = [r for r in intake if r["version"] == tenant["version"] and r["commit"] == tenant["commit"]]
    require(len(match) == 1 and match[0]["images"] == plan["images"] and len(plan["images"]) == 2, "Tenants images")
    platform = plan["ownerDirect"]["Platform"]
    snapshot = json.loads(blob("", platform, DECLARATIONS+"tenants.json"))
    task, = snapshot["modules"][0]["lifecycle"]["tasks"]
    path = task["executable"]
    script = blob("Tenants", tenant["commit"], path)
    require(plan["startupTask"] == dict(task, owner="tenants", sha256=digest(script))
            and blob("", platform, DECLARATIONS+path) == script, "Tenants task " + task["name"])


def select(plan, exclude=()):
    root = plan["candidateRoot"]
    module = root["module"]
    require(module.casefold() not in EXCLUDED, module + " excluded before ranking")
    require(root == dict(caller="Hexalith/Hexalith.Memories", module="memories", mode="package",
                         platform="references/Hexalith.Platform", additionalFixtureOwners=["tenants"],
                         eventStoreExtensions=[]), "unsupported candidate root " + module)
    owner, snapshots, provenance, catalog, inputs = source_inputs(plan)
    actual = tool_identity(plan)
    proposed = suite(plan, owner)
    check_closure(snapshots, {**snapshots, module: proposed}, plan["proposalSha256"])
    services = processes(plan, owner)
    candidate_graph(plan, services, catalog)
    releases(plan, provenance, catalog)
    rows = owners(plan["platformDirect"])
    allowed = [r["owner"].lower() for r in rows if r["owner"].lower() not in EXCLUDED | set(exclude)]
    selected = module if module in allowed else None  # Only this owner has a checked design.
    return dict(selected=selected, status="implementation-only" if selected else "blocked",
                reason=None if selected else "no allowed owner with a demonstrated package design",
                owners=rows, tool=actual, release=provenance[module], ownerInputs=inputs,
                source=owner["tests"], proposalSha256=digest(proposed), requiredSetSha256=digest(encode(IDS)),
                inventory=plan)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exclude", action="append", default=[], type=str.lower)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        result = select(read_plan(), args.exclude)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError, ET.ParseError, zipfile.BadZipFile) as exc:
        print("blocked:", exc, file=sys.stderr)
        return 1
    if args.json:
        print(encode(result).decode())
    else:
        print(result["status"], result["selected"] or result["reason"], "|", result["tool"])
        print("Existing:", result["source"], "Proposed:", result["inventory"]["profile"])
        for row in result["inventory"]["candidate"] + result["inventory"]["released"]:
            print(row["id"], row["kind"], *row["loads"])
    return 0 if result["selected"] else 1


if __name__ == "__main__":
    sys.exit(main())
