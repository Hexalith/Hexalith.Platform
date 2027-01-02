#!/usr/bin/env python3
"""Run the actual catalog executable and published SDK activation-binding controls."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import uuid
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[2]
BASELINE = "68b785b6a929050771e70d78f83ff10fea3daabc"


def package_source():
    if os.environ.get("HexalithCatalogOfflineEventStore"):
        feed = Path(os.environ["RestoreSources"])
        if not feed.is_absolute() or not feed.is_dir():
            raise ValueError("A local catalog feed is required")
        return str(feed)
    return "https://api.nuget.org/v3/index.json"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def retain_execution(project, output, name, evidence, expected_sdk, expected_tenants=None):
    destination = evidence / "executed" / name
    destination.mkdir(parents=True)
    files = {}
    for artifact in sorted(output.glob("*")):
        if artifact.name.endswith((".dll", ".deps.json", ".runtimeconfig.json")):
            files[artifact.name] = digest(artifact)
        if artifact.name.endswith((".deps.json", ".runtimeconfig.json")) or artifact.name in {
                "Hexalith.Platform.CatalogBuilder.dll", "CatalogActivationProbe.dll",
                "Hexalith.Platform.CatalogBuilder.SampleFixture.dll", "Hexalith.EventStore.Sample.Contracts.dll",
                "Hexalith.EventStore.Client.dll", "Hexalith.EventStore.Contracts.dll", "Hexalith.EventStore.ServiceDefaults.dll"}:
            shutil.copyfile(artifact, destination / artifact.name)
    assets = project.parent / "obj/project.assets.json"
    data = json.loads(assets.read_text())
    versions = {key.split("/", 1)[0]: key.split("/", 1)[1] for key in data["libraries"]
                if key.startswith("Hexalith.EventStore.")}
    assert versions and all(version == expected_sdk for version in versions.values()), versions
    tenants = {key.split("/", 1)[0]: key.split("/", 1)[1] for key in data["libraries"]
               if key.startswith("Hexalith.Tenants.")}
    if expected_tenants is not None:
        assert {"Hexalith.Tenants.Contracts", "Hexalith.Tenants.Server"}.issubset(tenants), tenants
        assert all(version == expected_tenants for version in tenants.values()), tenants
    record = {"files": files, "projectAssetsSha256": digest(assets), "resolvedSdkPackages": versions,
              "packageSources": list(data["project"]["restore"]["sources"]),
              "projectFileSha256": digest(project),
              "resolvedTenantsPackages": tenants,
              "copiedCatalogSourceSha256": {name: digest(project.parent / name) for name in
                  ["Program.cs", "OwnerPackageLock.cs"] if (project.parent / name).is_file()}}
    assert record["packageSources"] == [package_source()]
    (destination / "identity.json").write_text(json.dumps(record, indent=2) + "\n")
    return record


def sample_fixture(work, args):
    directory = work / "sample"
    directory.mkdir()
    releases = json.loads((args.builds_root / "Props/release-declarations.json").read_bytes())
    release = releases["eventstore/" + args.sdk_version]
    if release["repository"] != "Hexalith.EventStore" or release["version"] != args.sdk_version:
        raise ValueError("Unexpected EventStore sample source")
    commit = release["commit"]
    groups = {
        "contracts": ["Counter/Commands/IncrementCounter.cs", "Counter/Commands/DecrementCounter.cs",
                      "Counter/Commands/ResetCounter.cs", "Counter/Commands/CloseCounter.cs",
                      "Counter/CounterCatalogDeclarations.cs", "Counter/Queries/GetCounterStatusQuery.cs",
                      "Counter/Queries/CounterStatusPayload.cs"],
        "host": ["Counter/SampleCatalog.cs", "Counter/SampleCatalogAdapters.cs",
                 "Greeting/GreetingCatalogDeclarations.cs", "Greeting/Commands/SendGreeting.cs",
                 "Counter/Projections/CounterProjection.cs", "Counter/Projections/CounterProjectionHandler.cs",
                 "Counter/State/CounterState.cs", "Counter/Events/CounterIncremented.cs",
                 "Counter/Events/CounterDecremented.cs", "Counter/Events/CounterReset.cs", "Counter/Events/CounterClosed.cs"],
    }
    retained = args.evidence / "genuine-sample-source"
    retained.mkdir()
    hashes = {}
    artifacts = {}
    local = os.environ.get("HexalithCatalogOfflineEventStore")
    fetch_specs = []
    for kind, paths in groups.items():
        (directory / kind).mkdir()
        sample_name = "Hexalith.EventStore.Sample.Contracts" if kind == "contracts" else "Hexalith.EventStore.Sample"
        for index, relative in enumerate(paths):
            fetch_specs.append((kind, sample_name, index, relative))

    def fetch_source(spec):
        kind, sample_name, index, relative = spec
        path = directory / kind / f"Source{index}.cs"
        if local:
            raw = subprocess.check_output(
                ["git", "-C", local, "--no-replace-objects", "show", f"{commit}:samples/{sample_name}/{relative}"],
                env=dict(os.environ, GIT_NO_LAZY_FETCH="1"))
            url = f"git:{commit}:samples/{sample_name}/{relative}"
        else:
            url = f"https://raw.githubusercontent.com/Hexalith/Hexalith.EventStore/{commit}/samples/{sample_name}/{relative}"
            with urllib.request.urlopen(url, timeout=45) as response:
                raw = response.read()
        path.write_bytes(raw)
        shutil.copyfile(path, retained / f"{kind}-{path.name}")
        return f"{sample_name}/{relative}", {"source": url, "sha256": digest(path)}

    with ThreadPoolExecutor(max_workers=min(8, len(fetch_specs))) as pool:
        for key, metadata in pool.map(fetch_source, fetch_specs):
            hashes[key] = metadata

    for kind in groups:
        project_dir = directory / kind
        project = ET.Element("Project", {"Sdk": "Microsoft.NET.Sdk"})
        props = ET.SubElement(project, "PropertyGroup")
        for key, value in {"TargetFramework": "net11.0", "ImplicitUsings": "enable", "Nullable": "enable",
                           "IsPackable": "false", "IsPublishable": "false", "TreatWarningsAsErrors": "true"}.items():
            ET.SubElement(props, key).text = value
        items = ET.SubElement(project, "ItemGroup")
        ET.SubElement(items, "PackageReference", {"Include": "Hexalith.EventStore.Contracts"})
        if kind == "host":
            ET.SubElement(items, "PackageReference", {"Include": "Hexalith.EventStore.DomainService"})
            reference = ET.SubElement(items, "Reference", {"Include": "Hexalith.EventStore.Sample.Contracts"})
            ET.SubElement(reference, "HintPath").text = str(artifacts["contracts"] / "Hexalith.EventStore.Sample.Contracts.dll")
        for filename in ["Directory.Packages.props", "Directory.Build.props"]:
            project.insert(0, ET.Element("Import", {"Project": str(ROOT / filename)}))
        assembly = "Hexalith.EventStore.Sample.Contracts" if kind == "contracts" else "Hexalith.Platform.CatalogBuilder.SampleFixture"
        path = project_dir / f"{assembly}.csproj"
        ET.ElementTree(project).write(path, encoding="unicode")
        output = project_dir / "output"
        execute(["dotnet", "build", str(path), "-c", "Release", "--output", str(output), "-nr:false", "-warnaserror",
                 *properties(args.builds_root, args.sdk_version, args.tenants_version)], args.evidence / f"genuine-sample-{kind}-build.log")
        artifacts[kind] = output
        artifacts[kind + "Identity"] = retain_execution(path, output, f"sample-{kind}", args.evidence, args.sdk_version)
    assets = json.loads((directory / "contracts/obj/project.assets.json").read_text())
    package_root = Path(next(iter(assets["packageFolders"])))
    archive = package_root / "hexalith.eventstore.contracts" / args.sdk_version / f"hexalith.eventstore.contracts.{args.sdk_version}.nupkg"
    import zipfile
    with zipfile.ZipFile(archive) as package:
        nuspec = ET.fromstring(package.read(next(name for name in package.namelist() if name.endswith(".nuspec"))))
        assert nuspec.find(".//{*}id").text == "Hexalith.EventStore.Contracts"
        assert nuspec.find(".//{*}version").text == args.sdk_version
        assert nuspec.find(".//{*}repository").attrib["commit"] == commit
        dll = package.read("lib/net11.0/Hexalith.EventStore.Contracts.dll")
    identity = {"publishedSource": commit, "sourceFiles": hashes, "publicContractsArchiveSha256": digest(archive),
                "publicContractsDllSha256": hashlib.sha256(dll).hexdigest(),
                "contracts": artifacts["contractsIdentity"], "host": artifacts["hostIdentity"],
                "fixtureOnlyNotPublished": True}
    return artifacts["host"], identity


def execute(command, evidence, expected=0):
    env = {**os.environ, "DOTNET_CLI_USE_MSBUILD_SERVER": "0"}
    result = subprocess.run(command, cwd=ROOT, env=env, text=True, capture_output=True, check=False)
    evidence.write_text(result.stdout + result.stderr)
    if (result.returncode == 0) != (expected == 0):
        raise AssertionError(f"Unexpected exit {result.returncode}; see {evidence}")
    return result


def properties(builds, sdk, tenants):
    return [f"-p:HexalithBuildsRoot={builds}", f"-p:HexalithEventStoreVersion={sdk}",
            f"-p:HexalithTenantsVersion={tenants}", "-p:UseHexalithProjectReferences=false",
            "-p:CentralPackageVersionsFileImported=true",
            "-p:RestoreSources=" + package_source()]


def make_project(path, *, probe=False, program=None):
    if probe:
        project = ET.Element("Project", {"Sdk": "Microsoft.NET.Sdk"})
        props = ET.SubElement(project, "PropertyGroup")
        for name, value in {"OutputType": "Exe", "TargetFramework": "net11.0", "ImplicitUsings": "enable",
                            "Nullable": "enable", "TreatWarningsAsErrors": "true"}.items():
            ET.SubElement(props, name).text = value
        items = ET.SubElement(project, "ItemGroup")
        ET.SubElement(items, "Compile", {"Include": str(Path(__file__).with_name("CatalogActivationProbe.cs"))})
        for name in ["Hexalith.EventStore.Client", "Hexalith.EventStore.ServiceDefaults"]:
            ET.SubElement(items, "PackageReference", {"Include": name})
    else:
        project = ET.parse(ROOT / "src/Hexalith.Platform.CatalogBuilder/Hexalith.Platform.CatalogBuilder.csproj").getroot()
        (path.parent / "Program.cs").write_text(program)
        shutil.copyfile(ROOT / "src/Hexalith.Platform.CatalogBuilder/OwnerPackageLock.cs",
                        path.parent / "OwnerPackageLock.cs")
    for filename in ["Directory.Packages.props", "Directory.Build.props"]:
        project.insert(0, ET.Element("Import", {"Project": str(ROOT / filename)}))
    ET.ElementTree(project).write(path, encoding="unicode")


def invalid_adapter_replacements(owners):
    """Choose absent/foreign adapter sources, including a valid one-owner fixture."""
    foreign = next((owner["adapterAssembly"] for owner in owners[1:]
                    if owner["adapterAssembly"] != owners[0]["adapterAssembly"]), "Hexalith.EventStore.Contracts")
    return [owners[0]["assembly"], foreign]


def qualify(args):
    with tempfile.TemporaryDirectory(prefix="catalog-builder-check-") as temporary:
        work = Path(temporary)
        executed = {}
        bindings = ET.Element("Project")
        items = ET.SubElement(bindings, "ItemGroup")
        if args.owners:
            fixture = json.loads(args.owners.read_text())
            owners = fixture["owners"]
            chosen = {}
            for directory in fixture["closureDirectories"]:
                for dll in sorted(Path(directory).glob("*.dll")):
                    if dll.stem in {"Hexalith.EventStore.Client", "Hexalith.EventStore.Contracts", "Hexalith.EventStore.ServiceDefaults"}:
                        continue
                    chosen.setdefault(dll.stem, dll)
            for owner in owners:
                chosen[owner["assembly"]] = Path(owner["assemblyPath"])
                chosen[owner["adapterAssembly"]] = Path(owner["adapterPath"])
            for name, dll in chosen.items():
                reference = ET.SubElement(items, "Reference", {"Include": name})
                ET.SubElement(reference, "HintPath").text = str(dll)
        else:
            # Read the routing inventory from the selected release of each owner.
            sample_output, sample_identity = sample_fixture(work, args)
            executed["sample"] = sample_identity
            fixture = {"expectedPolicies": "owner", "expectedProjectionQueries": "owner", "expectedSampleRoutes": "owner"}
            owners = [{"assembly": "Hexalith.Tenants.Contracts", "adapterAssembly": "Hexalith.Tenants.Server",
                       "appId": "tenants-binding-check"},
                      {"assembly": "Hexalith.Platform.CatalogBuilder.SampleFixture",
                       "adapterAssembly": "Hexalith.Platform.CatalogBuilder.SampleFixture", "appId": "sample-binding-check"}]
            for package in ["Hexalith.Tenants.Contracts", "Hexalith.Tenants.Server"]:
                ET.SubElement(items, "PackageReference", {"Include": package})
            for assembly in ["Hexalith.Platform.CatalogBuilder.SampleFixture", "Hexalith.EventStore.Sample.Contracts"]:
                reference = ET.SubElement(items, "Reference", {"Include": assembly})
                ET.SubElement(reference, "HintPath").text = str(sample_output / f"{assembly}.dll")
        binding_path = work / "bindings.props"
        ET.ElementTree(bindings).write(binding_path, encoding="unicode")
        source = ROOT / "src/Hexalith.Platform.CatalogBuilder/Program.cs"
        original = source.read_text()
        baseline = subprocess.run(["git", "show", f"{BASELINE}:src/Hexalith.Platform.CatalogBuilder/Program.cs"],
                                  cwd=ROOT, capture_output=True, text=True, check=True).stdout
        workers = min(6, max(2, os.cpu_count() or 4))
        variant_specs = [
            ("baseline", baseline),
            ("actual", original),
            ("default-consumer", original.replace("Bind(command, generation, gatewayAppId)", "Bind(command, generation)")),
            ("foreign-consumer", original.replace("Bind(command, generation, gatewayAppId)",
                                                  'Bind(command, generation, "eventstore-foreign")')),
        ]
        legacy_dir = work / "legacy"
        legacy_output = legacy_dir / "output"

        def build_variant(spec):
            kind, text = spec
            directory = work / kind
            directory.mkdir()
            project = directory / "Hexalith.Platform.CatalogBuilder.csproj"
            make_project(project, program=text)
            output = directory / "output"
            execute(["dotnet", "build", str(project), "-c", "Release", "--output", str(output), "-nr:false",
                     "-warnaserror", f"-p:PlatformCatalogBindings={binding_path}",
                     *properties(args.builds_root, args.sdk_version, args.tenants_version)], args.evidence / f"{kind}-build.log")
            record = retain_execution(project, output, kind, args.evidence, args.sdk_version,
                                      args.tenants_version if not args.owners else None)
            if not args.owners:
                assert record["files"]["Hexalith.EventStore.Contracts.dll"] == sample_identity["publicContractsDllSha256"]
            return kind, output / "Hexalith.Platform.CatalogBuilder.dll", record

        def build_probe():
            probe_dir = work / "probe"
            probe_dir.mkdir()
            probe_project = probe_dir / "CatalogActivationProbe.csproj"
            make_project(probe_project, probe=True)
            execute(["dotnet", "build", str(probe_project), "-c", "Release", "-nr:false", "-warnaserror",
                     *properties(args.builds_root, args.sdk_version, args.tenants_version)], args.evidence / "probe-build.log")
            probe_dll = probe_dir / "bin/Release/net11.0/CatalogActivationProbe.dll"
            return probe_dll, retain_execution(probe_project, probe_dll.parent, "probe", args.evidence, args.sdk_version)

        def build_legacy():
            legacy_dir.mkdir()
            legacy_project = legacy_dir / "Hexalith.Platform.CatalogBuilder.csproj"
            make_project(legacy_project, program="#undef HEXALITH_SCOPED_CONSUMER_BINDING\n" + original)
            legacy_bindings = legacy_dir / "bindings.props"
            legacy_xml = ET.Element("Project")
            legacy_items = ET.SubElement(legacy_xml, "ItemGroup")
            for package in ["Hexalith.Tenants.Contracts", "Hexalith.Tenants.Server"]:
                ET.SubElement(legacy_items, "PackageReference", {"Include": package})
            ET.ElementTree(legacy_xml).write(legacy_bindings, encoding="unicode")
            execute(["dotnet", "build", str(legacy_project), "-c", "Release", "--output", str(legacy_output),
                     "-nr:false", "-warnaserror", f"-p:PlatformCatalogBindings={legacy_bindings}",
                     *properties(args.builds_root, args.sdk_version, args.tenants_version)], args.evidence / "without-scoped-bindings-build.log")
            return retain_execution(legacy_project, legacy_output, "without-scoped-bindings", args.evidence, args.sdk_version)

        outputs = {}
        with ThreadPoolExecutor(max_workers=workers) as pool:
            variant_futures = [pool.submit(build_variant, spec) for spec in variant_specs]
            probe_future = pool.submit(build_probe)
            legacy_future = pool.submit(build_legacy) if not args.owners else None
            for future in variant_futures:
                kind, dll_path, record = future.result()
                outputs[kind] = dll_path
                executed[kind] = record
            probe, executed["probe"] = probe_future.result()
            legacy_record = legacy_future.result() if legacy_future is not None else None

        primary_specs = [
            (index, kind, gateway) for index, (kind, gateway) in enumerate([
                ("baseline", "eventstore-binding-check"),
                ("actual", "eventstore-binding-check"),
                ("actual", "eventstore-second-check"),
                ("default-consumer", "eventstore-binding-check"),
                ("foreign-consumer", "eventstore-binding-check"),
            ])
        ]

        def run_primary_case(spec):
            index, kind, gateway = spec
            name = f"{kind}-{index}"
            target = work / name
            target.mkdir()
            request = {"generation": 1, "instanceId": "catalog-binding-check", "gatewayAppId": gateway,
                       "outputDirectory": str(target), "owners": owners}
            path = work / f"{name}.json"
            path.write_text(json.dumps(request))
            execute(["dotnet", str(outputs[kind]), str(path)], args.evidence / f"{name}-generate.log")
            result = execute(["dotnet", str(probe), str(path), str(fixture["expectedPolicies"]),
                              str(fixture["expectedProjectionQueries"]), "accept" if kind == "actual" else "refuse",
                              str(fixture.get("expectedSampleRoutes", 0)), str(outputs[kind].parent)],
                             args.evidence / f"{name}-activation.log")
            for filename in ["catalog.json", "receipt.json"]:
                shutil.copyfile(target / filename, args.evidence / f"{name}-{filename}")
            return {"case": name, **json.loads(result.stdout)}

        def run_invalid_adapter(spec):
            index, replacement = spec
            target = work / f"invalid-adapter-{index}"
            target.mkdir()
            wrong = [dict(owner) for owner in owners]
            wrong[0]["adapterAssembly"] = replacement
            request = {"generation": 1, "instanceId": "catalog-binding-check", "gatewayAppId": "eventstore-binding-check",
                       "outputDirectory": str(target), "owners": wrong}
            path = work / f"invalid-adapter-{index}.json"
            path.write_text(json.dumps(request))
            execute(["dotnet", str(outputs["actual"]), str(path)], args.evidence / f"invalid-adapter-{index}.log", expected=1)
            assert not list(target.iterdir()), "Invalid adapter emitted output"
            return {"case": f"invalid-adapter-{index}", "refusedBeforeOutput": True}

        def run_invalid_gateway(spec):
            index, gateway = spec
            target = work / f"invalid-{index}"
            target.mkdir()
            request = {"generation": 1, "instanceId": "catalog-binding-check", "gatewayAppId": gateway,
                       "outputDirectory": str(target), "owners": owners}
            if gateway == "missing":
                del request["gatewayAppId"]
            path = work / f"invalid-{index}.json"
            path.write_text(json.dumps(request))
            result = execute(["dotnet", str(outputs["actual"]), str(path)], args.evidence / f"invalid-{index}.log", expected=1)
            assert "gatewayAppId" in result.stderr and not list(target.iterdir()), result.stderr
            return {"case": f"invalid-{index}", "refusedBeforeOutput": True}

        def run_legacy_case(gateway):
            target = legacy_dir / gateway
            target.mkdir()
            path = legacy_dir / f"{gateway}.json"
            path.write_text(json.dumps({"generation": 1, "instanceId": "legacy-binding-check", "gatewayAppId": gateway,
                                        "outputDirectory": str(target), "owners": owners[:1]}))
            result = execute(["dotnet", str(legacy_output / "Hexalith.Platform.CatalogBuilder.dll"), str(path)],
                             args.evidence / f"without-scoped-bindings-{gateway}.log", expected=0 if gateway == "eventstore" else 1)
            if gateway == "eventstore":
                result = execute(["dotnet", str(probe), str(path), "owner", "owner", "accept", "0", str(legacy_output)],
                                 args.evidence / "without-scoped-bindings-activation.log")
                return {"case": "without-scoped-bindings-explicit-eventstore", **json.loads(result.stdout)}
            assert "qualified SDK" in result.stderr and not list(target.iterdir())
            return {"case": "without-scoped-bindings-scoped", "refusedBeforeOutput": True}

        with ThreadPoolExecutor(max_workers=workers) as pool:
            primary_futures = [pool.submit(run_primary_case, spec) for spec in primary_specs]
            adapter_futures = [pool.submit(run_invalid_adapter, spec) for spec in enumerate(invalid_adapter_replacements(owners))]
            invalid_futures = [pool.submit(run_invalid_gateway, spec) for spec in enumerate(["missing", "", " \t", None, 123, True])]
            legacy_case_futures = [pool.submit(run_legacy_case, gateway) for gateway in ["eventstore", "eventstore-scoped"]] if not args.owners else []
            cases = [f.result() for f in primary_futures]
            cases.extend(f.result() for f in adapter_futures)
            before = json.loads((args.evidence / "baseline-0-catalog.json").read_text())
            after = json.loads((args.evidence / "actual-1-catalog.json").read_text())
            for key in ["schemaVersion", "generation", "profile", "allowRuntimeOverrides", "declarations", "routes",
                        "operations", "retainedIdempotency", "routeFacetDigest"]:
                assert before[key] == after[key], f"Consumer-only fix changed {key}"
            def policy_without_consumer(policy):
                return {key: value for key, value in policy.items() if key not in {"consumerAppId", "contentDigest"}}
            assert [policy_without_consumer(policy) for policy in before["idempotency"]] == [
                policy_without_consumer(policy) for policy in after["idempotency"]]
            cases.extend(f.result() for f in invalid_futures)
            if not args.owners:
                executed["without-scoped-bindings"] = legacy_record
                cases.extend(f.result() for f in legacy_case_futures)
        report = {"sdk": args.sdk_version, "toolSourceSha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                  "toolSourceClosureSha256": {name: digest(source.parent / name) for name in
                      ["Hexalith.Platform.CatalogBuilder.csproj", "Program.cs", "OwnerPackageLock.cs"]},
                  "genuineOwnerAssemblies": [owner["assembly"] for owner in owners], "tenants": args.tenants_version, "cases": cases,
                  "baseline": BASELINE, "allDeclarationsBindingsAndOperationsUnchanged": True,
                  "policyFieldsExceptConsumerAndDigestUnchanged": True,
                  "executedArtifacts": executed,
                  "authorityRegistered": False, "originalProducerWrites": False}
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--builds-root", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--owners", type=Path, help="Optional copied genuine owner DLL closure manifest.")
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT / "eng"))
    from current_catalog_view import catalog_cohort
    selection = catalog_cohort((args.builds_root / "Props/Directory.Packages.props").read_bytes())
    args.sdk_version = selection["HexalithEventStoreVersion"]
    args.tenants_version = selection["HexalithTenantsVersion"]
    args.evidence = args.evidence.resolve()
    state = {"attempt": uuid.uuid4().hex, "startedUtc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
             "status": "started", "candidateAcceptance": False}
    result = args.evidence / "result.json"
    if args.evidence.exists():
        if result.is_file():
            previous = args.evidence / f"prior-result-{digest(result)}.json"
            if not previous.exists():
                shutil.copyfile(result, previous)
        state.update(status="failed", error="Evidence directory must be fresh; no qualification executed.")
        if args.evidence.is_dir():
            result.write_text(json.dumps(state, indent=2) + "\n")
        raise RuntimeError(state["error"])
    args.evidence.mkdir(parents=True)
    result.write_text(json.dumps(state, indent=2) + "\n")
    try:
        report = qualify(args)
    except Exception as error:
        state.update(status="failed", error=f"{type(error).__name__}: {error}")
        result.write_text(json.dumps(state, indent=2) + "\n")
        raise
    state.update(report)
    state.update(status="passed", candidateAcceptance=False, consumerBindingVerified=True,
                 completedUtc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    result.write_text(json.dumps(state, indent=2) + "\n")
    print(json.dumps(state, indent=2))


if __name__ == "__main__":
    main()
