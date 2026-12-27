"""Execute target-host evidence; never promote supporting checks to AD-20 acceptance."""
import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
import os
import socket
import stat
import sys
from pathlib import Path
import subprocess
import tempfile
import tarfile
import time
import re
import xml.etree.ElementTree as ET
import zipfile

import isolated_daprd
import retained_works_host
import works_host_snapshot
import works_toolchain
import works_managed_runtime
from current_catalog_view import evaluate_views
from builds_tool_lock import content_hash, published_package_hash
from works_verifier_command import run_owned

from verify_works_producer import (BUILD_FILES, REALM_MANIFEST, builds_input_snapshot, producer_source_files, qualify_runtime_source,
                                   require_unchanged_runtime_source, runtime_source_snapshot)

CATALOG = "references/Hexalith.Builds/Props/Directory.Packages.props"
VERIFIER_HELPERS = (
    "verify_works_producer.py", "works_toolchain.py", "isolated_daprd.py", "retained_works_host.py",
    "retained-works-host/manifest.json", "retained-works-host/works-source.tar.gz",
    "works_host_snapshot.py", "works_verifier_command.py", "works_managed_runtime.py",
    "current_catalog_view.py", "builds_tuple.py", "builds_tool_lock.py",
)

ROWS = {
    "R1": ("Aspire/Dapr composition", "Hexalith.EventStore.Aspire", "AddHexalithEventStore/AddEventStoreDomainModule", "P/src/Hexalith.Platform.Composition/WorksPreviewModel.cs"),
    "R2": ("SDK defaults, readiness and telemetry", "Hexalith.EventStore.DomainService", "AddEventStoreDomainService", "src/Hexalith.Works/Runtime/WorksHost.cs"),
    "R3": ("Origin, redelivery and quarantine", "Hexalith.EventStore.DomainService", "UseEventStoreDomainService", "src/Hexalith.Works/Runtime/WorksHost.cs"),
    "R4": ("Projection family and fenced rebuild", "Hexalith.EventStore.Client", "SharedProjectionEpochCoordinator", "src/Hexalith.Works/Projections/SharedRebuild/WorkItemSharedProjectionRebuildHandler.cs"),
    "R5": ("Authorized and filtered queries", "Hexalith.EventStore.DomainService", "IDomainQueryHandler", "src/Hexalith.Works/Queries/WhatsNextQueryHandler.cs"),
    "R6": ("Typed reminders and lost firing/HA", "Hexalith.EventStore.DomainService", "AddEventStoreReminders", "src/Hexalith.Works/Runtime/WorksRecoveryExtensions.cs"),
    "R7": ("Paged process, reissue and restart", "Hexalith.EventStore.DomainService", "AddEventStoreProcesses", "src/Hexalith.Works/Recovery/WorksProcessTranslator.cs"),
    "R8": ("Recovery operations, audit and alerts", "Hexalith.EventStore.DomainService", "ProcessDispositionService", "src/Hexalith.Works/Recovery/WorksProcessDispositionEndpoints.cs"),
    "R9": ("Works SDK consumption", "Hexalith.EventStore.DomainService", "AddEventStoreDomainService/UseEventStoreDomainService", "src/Hexalith.Works/Runtime/WorksHost.cs"),
    "R10": ("AD-24 transport and production admission", "Hexalith.EventStore.ServiceDefaults", "EventStoreWorkloadAuthenticationDefaults", "src/Hexalith.Works/Runtime/WorksDomainAdapters.cs"),
    "R11": ("Trusted submission and receipt replay", "Hexalith.EventStore.Client", "HttpTrustedEffectSubmitter", "src/Hexalith.Works/Recovery/WorksProcessDelegationProvider.cs"),
}


TARGET_COMMAND_NAMES = (
    "retained-host-preflight",
    "platform-recovery",
    "platform-registry",
    "platform-historical",
    "platform-ha",
    "platform-mtls",
    "platform-projection",
)


def target_commands(commands, row=None):
    """Return executed live and retained-readiness commands, optionally scoped to one proof row."""
    names = set(TARGET_COMMAND_NAMES) if row is None else row_target_command_names(row)
    return [entry for entry in commands if entry["name"] in names]


def verification_profile(name):
    """CI checks public-package Release consumers; full local qualification also checks source Debug."""
    if name not in ("full", "ci"):
        raise ValueError("Unknown Works verification profile: " + str(name))
    profile = {"name": name, "consumerConfigurations": ["Debug", "Release"] if name == "full" else ["Release"],
               "sourceConformance": "required" if name == "full" else "not-requested; full-local-profile-only",
               "liveProofs": "all-R1-R11-and-complete-fleet-rollback"}
    if name == "ci":
        # The deployed Works coordinator still requires this legacy profile field.
        profile["agentsConfiguration"] = "Release"
    return profile


def consumer_build_command(project, configuration, version, output=None, extra=()):
    """Keep each consumer's configuration and dependency mode coupled in both profiles."""
    command = ["dotnet", "build", project, "-c", configuration, "-p:TreatWarningsAsErrors=true",
               "-p:NuGetAudit=true", "-p:NuGetAuditMode=all", "-p:NuGetAuditLevel=low", "-p:Version=" + version, "-p:MinVerVersionOverride=" + version,
               "-p:MSBuildWarningsAsErrors=MSB3277",
               "-p:UseHexalithProjectReferences=" + ("true" if configuration == "Debug" else "false"),
               "-p:UseNuGetDeps=" + ("false" if configuration == "Debug" else "true"),
               "-p:HexalithEventStoreFromSource=" + ("true" if configuration == "Debug" else "false"),
               "-p:HexalithPolymorphicSerializationsFromSource=" + ("true" if configuration == "Debug" else "false")]
    if output:
        command += ["--artifacts-path", str(output)]
    command += ["-p:AspireUseCliBundle=true"] if project.endswith(".cs") else ["-m:1"]
    return command + list(extra)



def file_host_directory(output):
    """Bind one complete fresh file-host output across the SDK10 and SDK11 layouts."""
    output = Path(output)
    candidates = (output / "bin/release", output / "bin/apphost.cs/release")
    required = ("apphost.dll", "Hexalith.Platform.Composition.dll", "Hexalith.Platform.Works.Runtime.dll")
    present = [path for path in candidates if any((path / name).is_file() for name in required)]
    if len(present) != 1 or any(not (present[0] / name).is_file() for name in required):
        raise ValueError("The fresh Platform file host requires exactly one complete known output layout.")
    return present[0]

def consumer_model_environment(works, sdk_root, configuration, version, output):
    """Keep selected-child preparation on the loaded SDK's actual compilation and output context."""
    return os.environ.copy() | {
        "Platform__Works__SourceRoot": str(works), "ArtifactsPath": str(output), "UseArtifactsOutput": "true",
        "Configuration": configuration, "Version": version, "MinVerVersionOverride": version,
        "HexalithEventStoreVersion": version, "HexalithEventStoreRoot": str(sdk_root),
        "UseHexalithProjectReferences": "true" if configuration == "Debug" else "false",
        "UseNuGetDeps": "false" if configuration == "Debug" else "true",
        "HexalithEventStoreFromSource": "true" if configuration == "Debug" else "false",
        "HexalithPolymorphicSerializationsFromSource": "true" if configuration == "Debug" else "false",
    }


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require_archive_assembly(artifact, assembly):
    """Bind the executed package consumer assembly to its selected archive, including extracted-cache contents."""
    assembly = Path(assembly)
    digest = sha256(assembly)
    with zipfile.ZipFile(artifact) as archive:
        matches = [name for name in archive.namelist() if name.startswith("lib/") and Path(name).name == assembly.name
                   and hashlib.sha256(archive.read(name)).hexdigest() == digest]
    if not matches:
        raise ValueError("Consumer assembly differs from its selected public archive: " + str(assembly))
    return {"consumerAssemblySha256": digest, "archiveAssemblyEntry": matches[0]}


def published_producers(assets_path, consumer_directory, version):
    """Bind consumer DLLs to exact archive bytes authenticated by the public NuGet catalog."""
    packages = json.loads(Path(assets_path).read_text())
    producer_evidence = {}
    for key, library in packages["libraries"].items():
        if not key.startswith("Hexalith.EventStore.") or library["type"] != "package":
            continue
        package, restored = key.split("/")
        if restored != version:
            raise ValueError("Unexpected published producer: " + key)
        folder = next(Path(root) / library["path"] for root in packages["packageFolders"] if (Path(root) / library["path"]).exists())
        artifact = folder / (package.lower() + "." + restored + ".nupkg")
        metadata = json.loads((folder / ".nupkg.metadata").read_text())
        if metadata.get("source") != "https://api.nuget.org/v3/index.json":
            raise ValueError("Published producer lacks public NuGet provenance: " + package)
        raw = artifact.read_bytes()
        public_hash = published_package_hash(restored, package)
        if content_hash(raw) != public_hash:
            raise ValueError("Restored archive differs from the nuget.org packageHash: " + key)
        snapshot = io.BytesIO(raw)
        with zipfile.ZipFile(snapshot) as archive:
            nuspec_name = next(name for name in archive.namelist() if name.endswith(".nuspec"))
            repository = ET.fromstring(archive.read(nuspec_name)).find(".//{*}repository")
        if repository is None or not repository.get("commit"):
            raise ValueError("Published producer lacks a repository commit: " + package)
        producer_evidence[package] = {"version": restored, "sha256": hashlib.sha256(raw).hexdigest(), "source": metadata["source"],
            "publicPackageSha512": public_hash, "nugetSha512": library.get("sha512"),
            "repositoryCommit": repository.get("commit"), "repositoryUrl": repository.get("url")}
        producer_evidence[package].update(require_archive_assembly(snapshot, consumer_directory / (package + ".dll")))
    return producer_evidence


def file_host_sdk_identity(output, version):
    """Bind the file host's actual restored SDK and deployed DLLs to public archives."""
    output = Path(output)
    candidates = [path for path in (output / "obj/project.assets.json", output / "obj/apphost.cs/project.assets.json")
                  if path.is_file()]
    if len(candidates) != 1:
        raise ValueError("The fresh file host requires exactly one restored assets graph.")
    libraries = json.loads(candidates[0].read_text())["libraries"]
    sdk = {name: library for name, library in libraries.items() if name.startswith("Hexalith.EventStore.")}
    if not sdk or any(name.rsplit("/", 1)[-1] != version or library["type"] != "package"
                      for name, library in sdk.items()):
        raise ValueError("The Platform file host did not restore the selected public SDK " + version)
    observed = published_producers(candidates[0], file_host_directory(output), version)
    if not {"Hexalith.EventStore.Aspire", "Hexalith.EventStore.ServiceDefaults"}.issubset(observed):
        raise ValueError("The Platform file host has no complete public hosting SDK identity.")
    return observed


_DEFAULT_EVENTSTORE_CONDITIONS = ("", "'$(HexalithEventStoreVersion)'==''", '"$(HexalithEventStoreVersion)"==""')


def _unconditioned_eventstore_defaults(root):
    """Read the public catalog default; ignore Choose/When and other conditioned ancestors."""
    defaults = []

    def visit(node, conditioned=False):
        conditioned = conditioned or bool((node.get("Condition") or "").strip())
        if node.tag == "PropertyGroup" and not conditioned:
            defaults.extend(
                item.text for item in node
                if item.tag == "HexalithEventStoreVersion"
                and re.sub(r"\s+", "", item.get("Condition", "")) in _DEFAULT_EVENTSTORE_CONDITIONS)
        for child in node:
            visit(child, conditioned)

    visit(root)
    return defaults


def selected_sdk_version(catalog):
    """Evaluate the current public SDK independently of retained named consumer cohorts."""
    raw = Path(catalog).read_bytes()
    defaults = _unconditioned_eventstore_defaults(ET.fromstring(raw))
    if len(defaults) != 1 or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", (defaults[0] or "").strip()):
        raise ValueError("The Builds catalog must select exactly one stable public EventStore version: " + str(catalog))
    observed = evaluate_views(raw, consumer_names=("Unqualified.Consumer",))
    selected = defaults[0].strip()
    if len(observed) != 1 or observed[0].get("Identity") != "Unqualified.Consumer" or observed[0].get("Sdk") != selected:
        raise ValueError("The Builds catalog's evaluated current SDK differs from its stable default: " + str(catalog))
    return selected


def require_consumer_pin(props, version):
    """The Works consumer's own default must name the producer this run qualifies."""
    values = [item.text for item in ET.parse(props).getroot().iter("HexalithEventStoreVersion")]
    if len(values) != 1 or (values[0] or "").strip() != version:
        raise ValueError("Works consumer default EventStore pin " + ", ".join(str(value) for value in values)
                         + " differs from the Platform catalog selection " + version + ": " + str(props))
    return {"path": str(props), "version": version, "sha256": sha256(props)}


# Directory.Build.props sets the effective conditional default before Directory.Packages.props is imported,
# so both Works files must name the qualified producer.
CONSUMER_PIN_FILES = ("Directory.Build.props", "Directory.Packages.props")


def require_consumer_pins(works, version):
    return {name: require_consumer_pin(Path(works) / name, version) for name in CONSUMER_PIN_FILES}


HOST_PACKAGE = re.compile(r"^#:package\s+(Hexalith\.EventStore\.[A-Za-z0-9.]+)@(\S+)\s*$")


def require_host_package_pins(apphost, version):
    """The file host's own EventStore package directives must select the catalog producer."""
    pins = {}
    for line in Path(apphost).read_text().splitlines():
        match = HOST_PACKAGE.match(line.strip())
        if match:
            if match.group(1) in pins:
                raise ValueError("The Platform file host repeats an EventStore package directive: " + match.group(1))
            pins[match.group(1)] = match.group(2)
    if not pins:
        composition = Path(apphost).parent / "src/Hexalith.Platform.Composition/Hexalith.Platform.Composition.csproj"
        text = Path(apphost).read_text()
        if "#:project src/Hexalith.Platform.Composition/Hexalith.Platform.Composition.csproj" not in text or not composition.is_file():
            raise ValueError("The Platform file host declares no EventStore package directive or canonical mapped project: " + str(apphost))
        model = ET.parse(composition).getroot()
        for package in ("Hexalith.EventStore.Aspire", "Hexalith.EventStore.ServiceDefaults"):
            packages = model.findall(".//PackageReference[@Include='" + package + "']")
            projects = model.findall(".//ProjectReference[@Include='$(HexalithEventStoreRoot)/src/" + package + "/" + package + ".csproj']")
            if len(packages) != 1 or len(projects) != 1 or packages[0].get("Version") or packages[0].get("VersionOverride"):
                raise ValueError("The canonical mapped hosting dependency is absent or overrides its catalog: " + package)
        return {"path": str(apphost), "version": version, "packages": ["Hexalith.EventStore.Aspire", "Hexalith.EventStore.ServiceDefaults"],
                "sha256": sha256(apphost), "mappedProject": str(composition), "mappedProjectSha256": sha256(composition)}
    differing = sorted(name + "@" + pinned for name, pinned in pins.items() if pinned != version)
    if differing:
        raise ValueError("Platform file host EventStore packages differ from the catalog selection " + version + ": " + ", ".join(differing))
    return {"path": str(apphost), "version": version, "packages": sorted(pins), "sha256": sha256(apphost)}


def require_passed_tests(path, required_methods=(), required_types=()):
    """Reject empty results, test failures, skips, and filters that miss required methods."""
    root = ET.parse(path).getroot()
    assemblies = root.findall("assembly")
    tests = root.findall(".//test")
    if not assemblies or not tests:
        raise ValueError("No executed tests in " + str(path))
    for assembly in assemblies:
        for key in ("errors", "failed", "skipped", "not-run"):
            if int(assembly.get(key, "0")):
                raise ValueError(f"{path}: {key} must be zero")
        if int(assembly.get("total", "0")) != len(assembly.findall(".//test")):
            raise ValueError(f"{path}: test count does not match execution inventory")
    if any(test.get("result") != "Pass" for test in tests):
        raise ValueError(str(path) + ": every required test must execute and pass")
    methods = {test.get("method") for test in tests}
    if not set(required_methods).issubset(methods):
        raise ValueError(str(path) + ": required test methods did not execute")
    if not set(required_types).issubset({test.get("type") for test in tests}):
        raise ValueError(str(path) + ": required test classes did not execute")
    return {"total": len(tests), "passed": len(tests), "skipped": 0, "sha256": sha256(path)}


PLATFORM_RUNTIME = "Hexalith.Platform.Works.Runtime"
# Platform's host output and the Works consumer compile the same runtime project in different artifact roots. Mapping
# each root to one deterministic path makes the embedded PDB path, and therefore every byte, identical.
DETERMINISTIC_BUILD_ROOT = "/_/hexalith-works-platform-build"
# Every failure inside the run, whatever its Exception type (for example http.client.IncompleteRead from a tag
# receipt fetch), is recorded in the ledger before the nonzero exit. Only the empty-artifacts precondition refuses
# without a ledger, because writing one would overwrite existing evidence.
RECORDED_FAILURES = (Exception,)


def failure_text(error):
    return str(error) if isinstance(error, ValueError) else type(error).__name__ + ": " + str(error)


def path_map(output):
    return "-p:PathMap=" + str(output) + "=" + DETERMINISTIC_BUILD_ROOT


def require_identical_runtime(host_runtime, consumer_runtime):
    """The runtime DLL the live hook loads (the consumer's compile) must be byte-identical to Platform's host output."""
    host, consumer = sha256(host_runtime), sha256(consumer_runtime)
    if host != consumer:
        raise ValueError("Path-mapped deterministic builds still differ: Platform host-output " + PLATFORM_RUNTIME + ".dll "
                         + host + " versus the consumer's " + consumer + "; the live hook would not load Platform's bytes")
    return {"hostOutput": str(host_runtime), "consumer": str(consumer_runtime), "sha256": host, "identical": True,
            "deterministicBuildRoot": DETERMINISTIC_BUILD_ROOT}


def fixture_sources(works):
    """Bind test projects, helper sources, copied resources and runner settings outside build outputs."""
    works = Path(works)
    files = []
    for name in ("Hexalith.Works.IntegrationTests", "Hexalith.Works.Testing"):
        root = works / "tests" / name
        if root.is_symlink():
            raise ValueError("Fixture input cannot be a symbolic link: " + str(root))
        for path in root.rglob("*"):
            if {"bin", "obj", "__pycache__", "TestResults"}.intersection(path.relative_to(root).parts):
                continue
            if path.is_symlink():
                raise ValueError("Fixture input cannot be a symbolic link: " + str(path))
            if path.is_file():
                files.append(path)
    for path in (works / "xunit.runner.json", works / "src/Hexalith.Works.AppHost/ProjectMetadataPaths.cs"):
        if path.is_symlink():
            raise ValueError("Fixture input cannot be a symbolic link: " + str(path))
        if path.is_file():
            files.append(path)
    return {str(path.relative_to(works)): sha256(path) for path in sorted(files)}


def require_unchanged_fixture_sources(works, baseline):
    """Refuse changed bytes, added files and removed files since the pre-command fixture inventory."""
    current = fixture_sources(works)
    if current != baseline:
        changed = sorted(name for name in current.keys() | baseline.keys() if current.get(name) != baseline.get(name))
        raise ValueError("Qualified fixtures changed since the pre-command baseline: " + ", ".join(changed))


# Deterministic Works consumer classes the admission gate runs on the Release qualification consumer. They support,
# and never substitute for, the live target phases.
SUPPORTING_CLASSES = ("WorksSdkPartitionedRebuildTests", "WorksSdkProjectionQueryTests",
                      "WorkItemSharedProjectionRebuildHandlerTests", "WorksSdkProtectedHttpTests",
                      "WorksQueryPolicyDeadlineTests", "WorksSdkProofRedisOwnershipTests",
                      "WorksPlatformDispositionProbeTests", "WorksPlatformSelectedSdkPathsTests",
                      "WorksPlatformFleetRestoreTests", "WorksAppHostDiscoveryIsolationTests",
                      "WorksPlatformHostingCompositionTests", "WorksPlatformTelemetryCollectorTests",
                      "WorksPlatformIdentityFixtureTests", "WorksPlatformCompositionGuardTests",
                      "WorksAppHostSelectionTests", "WorksSdkPackageContractTests", "WorksDeclaredProofRuntimeTests",
                      "WorksQualifiedRuntimeContextTests", "WorksSdkProofPreparationTests")


def supporting_classes_for(configuration):
    """Public SDK preparation belongs to Release; retain every source-compatible Debug class."""
    if configuration not in ("Debug", "Release"):
        raise ValueError("Unknown supporting consumer configuration: " + str(configuration))
    return tuple(name for name in SUPPORTING_CLASSES
                 if configuration == "Release" or name != "WorksSdkProofPreparationTests")


PLATFORM_HOSTING_STARTUP = PLATFORM_RUNTIME + ".WorksRecoveryHostingStartup"
PROOF_HOSTING_ASSEMBLY = "Hexalith.Works.IntegrationTests"


def require_declared_proof(record, resource, proof_manifest, runtime_artifacts):
    """Bind the ordinary proof dependency for both current and retained child hosts."""
    observed = (record.get("hostingStartups") or {}).get(resource)
    if not isinstance(observed, dict):
        raise ValueError("A live start did not record its declared proof in " + resource)
    hooks = observed.get("startupHooks") or []
    startups = {entry.get("name"): entry for entry in observed.get("startups") or [] if isinstance(entry, dict)}
    if PROOF_HOSTING_ASSEMBLY not in (observed.get("hostingStartupAssemblies") or []):
        raise ValueError("The declared proof hosting startup is absent in " + resource)
    if hooks:
        raise ValueError("Unsupported runtime startup hook in " + resource)
    declared = observed.get("declaredProofRuntime")
    if not isinstance(declared, dict) or declared.get("declared") is not True:
        raise ValueError("The proof is not a declared runtime dependency in " + resource)
    for key in ("dependencies", "assembly", "manifest", "targets"):
        path, digest = declared.get(key + "Path"), declared.get(key + "Sha256")
        if not path or not Path(path).is_file() or Path(path).is_symlink() or sha256(path) != digest:
            raise ValueError("Unbound declared proof " + key + " in " + resource)
    if proof_manifest is None:
        raise ValueError("Missing authoritative frozen proof runtime manifest for " + resource)
    if declared["manifestPath"] != proof_manifest["path"] or declared["manifestSha256"] != proof_manifest["sha256"]:
        raise ValueError("The running proof substituted the frozen manifest in " + resource)
    manifest = proof_manifest["document"]
    if json.loads(Path(declared["manifestPath"]).read_bytes()) != manifest:
        raise ValueError("The running proof manifest bytes differ from the frozen inputs in " + resource)
    modules = [module for module in record.get("runtimeModules", []) if module.get("resource") == resource]
    if len(modules) != 1:
        raise ValueError("The running proof has no unique actual child entry for " + resource)
    entry = Path(modules[0]["entry"])
    expected_deps = entry.with_suffix(".deps.json")
    expected_assembly = entry.parent / (PROOF_HOSTING_ASSEMBLY + ".dll")
    if (declared["dependenciesPath"] != str(expected_deps) or declared["assemblyPath"] != str(expected_assembly)
            or runtime_artifacts is None or runtime_artifacts.get(str(expected_deps)) != declared["dependenciesSha256"]
            or runtime_artifacts.get(str(expected_assembly)) != declared["assemblySha256"]):
        raise ValueError("The declared proof is outside the actual prebuilt child deployment in " + resource)
    proof_startup = startups.get(PROOF_HOSTING_ASSEMBLY) or {}
    if (proof_startup.get("loaded") is not True or proof_startup.get("location") != str(expected_assembly)
            or str(proof_startup.get("sha256", "")).lower() != declared["assemblySha256"]
            or PROOF_HOSTING_ASSEMBLY + ".WorksSdkProofHostingStartup" not in (proof_startup.get("hostingStartupTypes") or [])):
        raise ValueError("The loaded proof hosting startup differs from its declared dependency in " + resource)
    if (manifest.get("schema") != PROOF_MANIFEST_SCHEMA
            or manifest.get("assemblySha256") != declared["assemblySha256"]
            or manifest.get("targetsPath") != declared["targetsPath"]
            or manifest.get("targetsSha256") != declared["targetsSha256"]):
        raise ValueError("Declared proof manifest differs from the running dependency in " + resource)
    dependencies = json.loads(Path(declared["dependenciesPath"]).read_bytes())
    if sum(Path(asset).name == PROOF_HOSTING_ASSEMBLY + ".dll"
           for target in dependencies.get("targets", {}).values() for library in target.values()
           for asset in library.get("runtime", {})) != 1:
        raise ValueError("Proof assembly is absent from ordinary runtime dependencies in " + resource)
    return observed


def require_platform_hosting(record, resource, host_runtime=None, proof_manifest=None, runtime_artifacts=None):
    """A Platform Works host runs its declared hosting startup before the declared proof dependency.

    With host_runtime the loaded Platform runtime remains byte-identical to the actual host-output DLL.
    No runtime startup hook may substitute for the child's ordinary dependency closure."""
    observed = require_declared_proof(record, resource, proof_manifest, runtime_artifacts)
    names = observed.get("hostingStartupAssemblies") or []
    startups = {entry.get("name"): entry for entry in observed.get("startups") or [] if isinstance(entry, dict)}
    platform = startups.get(PLATFORM_RUNTIME) or {}
    if (PLATFORM_RUNTIME not in names or PROOF_HOSTING_ASSEMBLY not in names
            or names.index(PLATFORM_RUNTIME) > names.index(PROOF_HOSTING_ASSEMBLY)):
        raise ValueError("Platform's hosting startup must load before the proof in " + resource)
    if platform.get("loaded") is not True or PLATFORM_HOSTING_STARTUP not in (platform.get("hostingStartupTypes") or []):
        raise ValueError("Platform's WorksRecoveryHostingStartup did not load in " + resource)
    location = platform.get("location")
    if not location or not Path(location).is_file() or str(platform.get("sha256", "")).lower() != sha256(location):
        raise ValueError("Platform's loaded hosting startup is not bound to its artifact in " + resource)
    if host_runtime is not None:
        expected = sha256(host_runtime)
        if str(platform.get("sha256", "")).lower() != expected:
            raise ValueError("The loaded Platform runtime differs from Platform's host-output " + PLATFORM_RUNTIME + ".dll in " + resource)
    if observed.get("platformRuntimeEnabled") is not True or observed.get("platformTelemetryRegisteredBeforeProof") is not True:
        raise ValueError("Platform's WORKS_PLATFORM_RUNTIME hosting startup did not run before the proof in " + resource)
    if observed.get("telemetryPublisherRegistrations") != 1:
        raise ValueError("Works recovery telemetry must be registered exactly once in " + resource)
    return {"resource": resource, "hostingStartupAssemblies": names, "platformHostingStartupSha256": platform["sha256"].lower()}


# The only Platform-composed keys a fixture may write on a platform-target start, and the shape each must keep.
PERMITTED_OVERLAPS = {
    "ASPNETCORE_HOSTINGSTARTUPASSEMBLIES": "extends-composed-list",
    "APP_API_TOKEN": "captured-restorable-synthetic-secret",
    "OTEL_EXPORTER_OTLP_ENDPOINT": "redirects-otlp-export-to-owned-loopback-collector",
    "OTEL_EXPORTER_OTLP_PROTOCOL": "redirects-otlp-export-to-owned-loopback-collector",
    "OTEL_METRIC_EXPORT_INTERVAL": "redirects-otlp-export-to-owned-loopback-collector",
}
TRACKED_KEYS = ("DOTNET_ENVIRONMENT", "DOTNET_ROLL_FORWARD", "Works__Recovery__UseSdkRuntime", "Works__Projection__UseSdkDelivery")
TRACKED_PREFIXES = ("EventStore__RateLimiting__", "Authentication__Workload__AllowedCallers__")
# Each Platform resource must compose these tracked literal families; the values come from Platform's own source.
REQUIRED_COMPOSITION = {"eventstore": ("EventStore__RateLimiting__",),
                        "works": ("Authentication__Workload__AllowedCallers__", "Works__Recovery__UseSdkRuntime", "Works__Projection__UseSdkDelivery")}
COMPOSED_RESOURCES = ("eventstore", "works", "eventstore-operations", "eventstore-admin")
LITERAL_TUPLE = re.compile(r'\("([A-Za-z0-9_]+)",\s*"([^"]*)"\)')
LITERAL_ENVIRONMENT = re.compile(r'\.WithEnvironment\("([A-Za-z0-9_]+)",\s*"([^"]*)"\)')


def tracked(key):
    return key in TRACKED_KEYS or key.startswith(TRACKED_PREFIXES)


def platform_composition_literals(source):
    """Read the tracked literal values Platform's Works preview composes, straight from its bound source."""
    text = Path(source).read_text()
    managed = Path(source).with_name("WorksPreviewManagedRuntime.cs")
    if managed.is_file():
        text += "\n" + managed.read_text()
    literals = {}
    for key, value in LITERAL_TUPLE.findall(text) + LITERAL_ENVIRONMENT.findall(text):
        if tracked(key):
            if key in literals and literals[key] != value:
                raise ValueError("Platform composes conflicting literals for " + key)
            literals[key] = value
    if not any(key.startswith("EventStore__RateLimiting__") for key in literals) or \
            not any(key.startswith("Authentication__Workload__AllowedCallers__") for key in literals):
        raise ValueError("Platform's Works preview composition literals could not be read: " + str(source))
    return literals


def require_platform_composition(record, literals):
    """A platform-target start runs at Platform's composition: the fixture set no composed key it may not, and every
    tracked effective value equals the value Platform's own callbacks composed, which equals Platform's source literal."""
    guard = record.get("compositionGuard")
    effective = record.get("effectiveEnvironment")
    if not isinstance(guard, dict) or not isinstance(effective, dict):
        raise ValueError("A platform-target start did not record Platform's composition and the effective environment")
    for resource in COMPOSED_RESOURCES:
        entry = guard.get(resource)
        if not isinstance(entry, dict) or not isinstance(entry.get("composition"), dict):
            raise ValueError("A platform-target start did not record Platform's composition for " + resource)
        overlap = set(entry.get("platformComposedKeys") or []) & set(entry.get("fixtureKeys") or [])
        permitted = {item.get("key"): item.get("rule") for item in entry.get("permittedOverlaps") or [] if isinstance(item, dict)}
        offending = sorted((overlap ^ set(permitted)) | {key for key, rule in permitted.items() if PERMITTED_OVERLAPS.get(key) != rule})
        if offending:
            raise ValueError("The fixture set a key Platform composed for " + resource + ": " + ", ".join(offending))
        composition = entry["composition"]
        if composition.get("DOTNET_ENVIRONMENT") != "Development":
            raise ValueError("Platform did not compose the Development environment for " + resource)
        for prefix in REQUIRED_COMPOSITION.get(resource, ()):
            expected = {key: value for key, value in literals.items() if key.startswith(prefix)}
            actual = {key: value for key, value in composition.items() if key.startswith(prefix)}
            if not expected or actual != expected:
                raise ValueError("Platform's composed " + prefix + " values for " + resource + " differ from its source")
        for key, value in composition.items():
            if key in literals and value != literals[key]:
                raise ValueError("Platform's composed " + key + " for " + resource + " differs from its source literal")
    observed = {}
    for resource in [*COMPOSED_RESOURCES, "works-ha"]:
        if resource not in effective:
            if resource == "works-ha":
                continue
            raise ValueError("A platform-target start did not record the effective environment of " + resource)
        # The HA replica is fixture-composed and mirrors exactly Platform's composition for its works host.
        expected = guard["works" if resource == "works-ha" else resource]["composition"]
        views = [("launched", effective[resource])]
        hosting = (record.get("hostingStartups") or {}).get(resource)
        if resource in ("eventstore", "works", "works-ha"):
            if not isinstance(hosting, dict) or not isinstance(hosting.get("environment"), dict):
                raise ValueError("A platform-target host did not record its in-process environment: " + resource)
            views.append(("in-process", hosting["environment"]))
        for view, values in views:
            values = {key: value for key, value in values.items() if tracked(key)} if isinstance(values, dict) else None
            if values != expected:
                raise ValueError("The " + view + " effective environment of " + resource + " differs from Platform's composition")
        observed[resource] = expected
    return observed


REGISTRY_CLASS = "Hexalith.Works.IntegrationTests.WorksSdkRecoveryPipelineSmokeTests"
REGISTRY_METHOD = "TwoParentsRaceThroughRegistryAndPersistOneChildAndAttachedEdge"
REGISTRY_INPUTS = ("WORKS_REGISTRY_TENANT", "WORKS_REGISTRY_BEARER_FILE")
REGISTRY_OPTIONAL_INPUTS = ("WORKS_REGISTRY_SYNTHETIC_CALLER",)
REGISTRY_BLOCKED = "Registry requires approved server custody and exact gateway enforcement"
FIXTURE_SETTINGS = ("Platform__Works__ProofRuntimeManifest", "HexalithWorksProofAssembly",
                    "CustomAfterMicrosoftCommonTargets", "WORKS_PLATFORM_QUALIFIED_RUNTIME_MANIFEST")


def reject_registry_overrides(names):
    for name in names:
        key = name.replace("__", ":").casefold()
        if (key == "platform:works:registryui" or key.startswith("platform:works:registryui:")
                or key == "platform:works:registrysyntheticcaller"
                or (name.upper().startswith("WORKS_REGISTRY_")
                    and name not in REGISTRY_INPUTS and name not in REGISTRY_OPTIONAL_INPUTS)):
            raise ValueError("Unexpected Registry caller input")


def registry_environment(base, runtime, owner, artifacts, inputs):
    """Validate both verifier inputs. Never pass the private file location to child processes."""
    blocked = {name.casefold() for name in (*FIXTURE_SETTINGS, "DOTNET_STARTUP_HOOKS",
               "ASPNETCORE_HOSTINGSTARTUPASSEMBLIES", "WORKS_SDK_REGISTRY_PROOF",
               "Platform__Works__SyntheticIdentity", "PlatformEventStoreExtensionBindings",
               "Works__Authentication__DevSigningKey", "Authentication__JwtBearer__SigningKey",
               "Authentication__WorkloadJwtBearer__SigningKey", "RegistryBindingRoot", "RegistryBindingRevision")}
    reject_registry_overrides((*base, *inputs))
    if any(value and (name.replace(":", "__").casefold() in blocked or
           (name.replace(":", "__").casefold() == "platform__identity__enabled" and value.casefold() != "false") or
           (name.upper().startswith("WORKS_SDK_PROOF_") and name != "WORKS_SDK_PROOF_EVIDENCE_PATH"))
           for source in (base, inputs) for name, value in source.items()):
        raise ValueError("Registry forbids inherited proof settings or injection")
    if inputs.get("WORKS_REGISTRY_SYNTHETIC_CALLER") not in (None, "", "1"):
        raise ValueError("Unexpected Registry caller input")
    tenant, path = (inputs.get(name) for name in REGISTRY_INPUTS)
    if (not re.fullmatch("sdk415-tree-[a-z0-9-]{0,51}[a-z0-9]", tenant or "")
            or not path or not Path(path).is_absolute()):
        raise ValueError("Registry requires one synthetic tenant and a private user credential path")
    credential = Path(path)
    excluded = [owner, artifacts, runtime, Path(__file__).resolve().parents[1],
                *(Path(base[key]) for key in ("WORKS_PLATFORM_ROOT", "WORKS_PLATFORM_WORKS_ROOT",
                                               "WORKS_PLATFORM_SDK_SOURCE_ROOT") if base.get(key))]
    try:
        if (str(credential) != path or credential.resolve() != credential
                or any(credential.is_relative_to(root.resolve()) for root in excluded)):
            raise ValueError
    except (OSError, ValueError, RuntimeError):
        raise ValueError("Registry credential must be outside source and evidence directories on a physical path") from None
    return {k: v for k, v in base.items() if k.upper() not in ("WORKS_REGISTRY_BEARER_FILE", "WORKS_REGISTRY_SYNTHETIC_CALLER")} | {
        "WORKS_REGISTRY_TENANT": tenant,
        "WORKS_PLATFORM_WORKS_ROOT": str(owner), "Platform__Works__SourceRoot": str(owner),
        "WORKS_PLATFORM_HOST_EVIDENCE": str(artifacts / "registry-starts.jsonl"),
        "Platform__Works__RegistryCallbacks": str(artifacts / "registry-callbacks"),
        "ArtifactsPath": str(runtime), "WORKS_PLATFORM_RUNTIME_ARTIFACTS": str(runtime),
        "PathMap": str(runtime) + "=" + DETERMINISTIC_BUILD_ROOT,
    }


def require_registry_access(environment, *, allow_synthetic=False):
    """Metadata only. The verifier is outside the confidential server and must never read access bytes."""
    try:
        path = Path(environment["WORKS_REGISTRY_BEARER_FILE"])
        parent = path.parent.lstat()
        info = path.lstat()
        if (sys.platform != "linux" or not stat.S_ISDIR(parent.st_mode) or parent.st_uid != os.geteuid()
                or stat.S_IMODE(parent.st_mode) != 0o700
                or not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
                or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) not in (0o400, 0o600)
                or not 1 <= info.st_size <= 32768):
            raise ValueError
    except (OSError, ValueError):
        raise ValueError("Registry requires a private bounded regular file") from None
    if allow_synthetic and environment.get("WORKS_REGISTRY_SYNTHETIC_CALLER") == "1":
        return
    raise ValueError(REGISTRY_BLOCKED)


def registry_access_gate(platform, artifacts, base, inputs, *, allow_synthetic=False):
    registry_environment(base, artifacts / "registry-runtime", platform / "references/Hexalith.Works",
                         artifacts, inputs)
    require_registry_access(inputs, allow_synthetic=allow_synthetic)


def check_registry_access(args):
    """Standalone fail-closed handoff for 13.2. No host, test runner or evidence writer."""
    platform = Path(__file__).resolve().parents[1]
    artifacts = args.artifacts_path or platform
    base = {"WORKS_PLATFORM_WORKS_ROOT": str(args.works_root),
            "WORKS_PLATFORM_SDK_SOURCE_ROOT": str(args.runtime_sdk_root or platform / "references/Hexalith.EventStore")}
    try:
        registry_access_gate(platform, artifacts, base, os.environ)
    except ValueError as error:
        print(str(error))
        return 1
    return 1


def require_registry_start(record, platform, tenant, files, host_runtime):
    guard = record.get("compositionGuard", {})
    if any(guard.get(resource, {}).get("fixtureKeys") != []
           or guard[resource].get("permittedOverlaps") != [] for resource in COMPOSED_RESOURCES):
        raise ValueError("Registry forbids all fixture callbacks")
    modules = record["runtimeModules"]
    if (len(modules) != 4 or {item["resource"] for item in modules} != set(COMPOSED_RESOURCES)
            or record.get("worksReadinessExpectation") != "Healthy"):
        raise ValueError("Registry requires one healthy writer and its complete fleet")
    by_name = {item["resource"]: item for item in modules}
    writer = record["hostingStartups"]["works"]
    actor = record["hostingStartups"]["eventstore"]
    if (not re.fullmatch("[a-f0-9]{64}", writer.get("catalogSha256", ""))
            or writer["catalogSha256"] != actor.get("catalogSha256")
            or writer.get("maxDepth") != 32 or writer.get("topologyQuota") != 1
            or type(writer["topologyQuota"]) is not int):
        raise ValueError("Registry requires the same catalog and the race tenant policy on this start")
    expected = {"works": platform / works_host_snapshot.WORKS_OWNER / "src/Hexalith.Works/Hexalith.Works.csproj",
                "eventstore": platform / "src/Hexalith.Platform.EventStoreHost/Hexalith.Platform.EventStoreHost.csproj"}
    for resource, project in expected.items():
        module = by_name[resource]
        if Path(module["project"]) != project or Path(module["entry"]).stem != project.stem:
            raise ValueError("Registry selected a foreign project")
        child = next(item for item in record["managedRuntime"]["resources"] if item["resource"] == resource)
        observed = record["hostingStartups"][resource]
        runtime = str(Path(module["entry"]).parent / (PLATFORM_RUNTIME + ".dll"))
        if (observed["pid"] != child["pid"] or observed["resource"] != resource or observed["tenant"] != tenant
                or observed["startup"] != (PLATFORM_RUNTIME if resource == "works" else "")
                or observed["location"] != runtime or observed["sha256"] != files[runtime]
                or files[runtime] != sha256(host_runtime)):
            raise ValueError("Registry startup identity differs from the prebuilt runtime")


def registry_callbacks(directory, starts, tenant):
    """Require both successful SDK callbacks in each distinct writer process."""
    expected = {}
    for start in starts:
        pid = start["hostingStartups"]["works"]["pid"]
        if type(pid) is not int or pid <= 0 or str(pid) + ".json" in expected:
            raise ValueError("Unbound Registry callback process")
        expected[str(pid) + ".json"] = {"pid": pid, "tenant": tenant,
            "topics": ["work.events", "work-tree.events"], "routes": ["/work/events", "/work-tree/events"]}
    records = []
    if not directory.is_dir() or directory.is_symlink():
        raise ValueError("Missing Registry callback directory")
    for path in sorted(directory.iterdir()):
        if (path.name not in expected or not path.is_file() or path.is_symlink() or path.stat().st_size > 1024
                or json.loads(path.read_bytes()) != expected[path.name]):
            raise ValueError("Unbound Registry callback evidence")
        records.append(expected[path.name])
    if len(expected) != 2 or len(records) != len(expected):
        raise ValueError("Both Works starts must complete both Registry subscriptions")
    return records


def run_registry(build, run, platform, artifacts, executable, runtime_sdk, version, adapter, environment,
                 assembly, host_runtime, summary, inputs=None):
    inputs = os.environ if inputs is None else inputs
    registry_access_gate(platform, artifacts, environment, inputs, allow_synthetic=True)
    expected = works_host_snapshot.pinned_owner(platform)
    identity = works_host_snapshot.registry_owner_identity(platform, expected)
    owner = Path(identity["root"])
    require_consumer_pins(owner, version)
    runtime = artifacts / "registry-runtime"
    live = registry_environment(environment, runtime, owner, artifacts, inputs)
    binding = platform / "src/Hexalith.Platform.EventStoreHost/WorksRegistry.props"
    child_projects = [owner / "src/Hexalith.Works/Hexalith.Works.csproj",
                      binding.parent / "Hexalith.Platform.EventStoreHost.csproj",
                      *[runtime_sdk / "src" / name / (name + ".csproj") for name in
                        ("Hexalith.EventStore.Operations", "Hexalith.EventStore.Admin.Server.Host")]]
    directories = []
    for project in child_projects:
        properties = ["-p:HexalithEventStoreRoot=" + str(runtime_sdk),
                      "-p:HexalithEventStoreVersion=" + version, "-p:HexalithAspireHostingDaprVersion=" + adapter,
                      "-p:PlatformWorksRuntimeRoot=" + str(platform), path_map(runtime)]
        if project.parent == binding.parent:
            properties += ["-p:PlatformEventStoreExtensionBindings=" + str(binding),
                           "-p:RegistryBindingRevision=" + expected, "-p:RegistryBindingRoot=" + str(owner)]
        build("registry-" + project.stem, str(project), "Release", platform, runtime, extra=properties)
        directories.append(runtime / "bin" / project.stem / "release")
    files = runtime_artifacts(directories)
    if any(Path(path).name.startswith(PROOF_HOSTING_ASSEMBLY) for path in files):
        raise ValueError("Registry runtime contains a proof dependency")
    server = "Hexalith.Works.Server.dll"
    if files[str(directories[0] / server)] != files[str(directories[1] / server)]:
        raise ValueError("Registry actor and Works writer differ on the deployed Works.Server")
    summary["registryDeployment"] = {"owner": identity, "bindingSha256": sha256(binding),
                                     "artifacts": files, "tenant": live["WORKS_REGISTRY_TENANT"]}
    summary["runtimeArtifacts"].update(files)
    summary["runtimeDirectories"].extend(map(str, directories))
    callbacks = artifacts / "registry-callbacks"
    callbacks.mkdir(mode=0o700)
    xml = artifacts / "platform-recovery.xml"
    run("platform-registry", [executable, "-noLogo", "-explicit", "on", "-method",
        REGISTRY_CLASS + "." + REGISTRY_METHOD, "-result-xml", xml], platform, live)
    check = require_passed_tests(xml, [REGISTRY_METHOD], [REGISTRY_CLASS])
    if check["total"] != 1:
        raise ValueError("Registry race must execute exactly once")
    summary["checks"]["liveRecovery"] = check
    if works_host_snapshot.registry_owner_identity(platform, expected) != identity:
        raise ValueError("Registry owner drifted during execution")
    summary["registryStartsPath"] = str(artifacts / "registry-starts.jsonl")
    starts = verify_host_records(artifacts / "registry-starts.jsonl", assembly, platform, version,
        runtime_artifacts=files, host_runtime=host_runtime, registry_tenant=live["WORKS_REGISTRY_TENANT"],
        composition_literals=platform_composition_literals(platform / "src/Hexalith.Platform.Composition/WorksPreviewModel.cs"),
        control_plane_ports=summary["controlPlanePorts"], managed_inventory=summary["managedRuntimeInventory"])
    summary["registryDeployment"]["callbacks"] = registry_callbacks(callbacks, starts, live["WORKS_REGISTRY_TENANT"])
    return starts


def verify_host_records(path, assembly, platform, version, runtime_artifacts=None, host_runtime=None, composition_literals=None, control_plane_ports=None, retained_assembly=None, retained_preflight=False, managed_inventory=None, proof_manifest=None, registry_tenant=None):
    """Bind target starts and the deliberate retained-host rollback to their exact artifacts."""
    assembly_version = version + ".0"
    records = [json.loads(line) for line in Path(path).read_text().splitlines() if line]
    target = [record for record in records if record.get("role") == "platform-target"]
    if registry_tenant is not None:
        if (len(records) != 2 or any(record.get("role") != "platform-registry" for record in records)
                or records[0]["schedulerVolume"] != records[1]["schedulerVolume"]
                or managed_inventory is None or composition_literals is None or proof_manifest is not None):
            raise ValueError("Registry requires exactly two isolated starts on the same owned backend")
    elif retained_preflight:
        # The current native protocol starts the same archive before and after its
        # complete owned-fleet restore. Its test asserts sequence and successor epoch;
        # these records independently bind both starts, without supplying matrix proof.
        if (len(records) != 2 or retained_assembly is None
                or any(record.get("role") != "retained-rollback" for record in records)):
            raise ValueError("Retained startup preflight requires exactly two separately bound historical starts; it cannot supply parity or rollback proof")
        if managed_inventory is None:
            raise ValueError("Retained startup preflight requires the measured managed runtime inventory")
        for key in ("schedulerVolume", "directory"):
            if (not isinstance(records[0].get(key), str) or not records[0][key]
                    or records[0][key] != records[1].get(key)):
                raise ValueError("Retained startup preflight did not restart the same owned backend and source directory")
    else:
        if not target:
            raise ValueError("No actual Platform starts were recorded")
        if not any("works-ha" in {module.get("resource") for module in record.get("runtimeModules", [])} for record in target):
            raise ValueError("No platform-target start bound the independent works-ha replica module")
    for record in records:
        if managed_inventory is not None:
            works_managed_runtime.require_start(record, managed_inventory)
        if control_plane_ports is not None and record.get("controlPlanePorts") != control_plane_ports:
            raise ValueError("A live start did not bind the run-owned control-plane ports")
        if control_plane_ports is not None and record.get("dependencyBuildsSuppressed") is not True:
            raise ValueError("A live start did not preserve the serially prebuilt dependency outputs")
        binary = Path(record["assembly"])
        if binary.parent.name != "release":
            raise ValueError("A qualifying host must use the selected Release deployment output")
        if not binary.is_file() or record["sha256"].lower() != sha256(binary):
            raise ValueError("A live start used an unbound or changed host artifact")
        if not record["schedulerVolume"].startswith("works-sdk416-"):
            raise ValueError("A parity start did not own its isolated Scheduler fleet")
        if record.get("actorType") != "WorksSdkReminderActor":
            raise ValueError("A parity start did not consume the SDK reminder actor")
        expectation = record.get("worksReadinessExpectation")
        if expectation == "Healthy":
            if record.get("readinessPassed") is not True:
                raise ValueError("A selected host that never passed readiness cannot qualify as a live start")
        elif expectation == "Degraded":
            # The fixture disabled periodic writers, so Works only reached Running and asserts Degraded itself.
            if record.get("readinessPassed") is not False or record.get("role") != "platform-target":
                raise ValueError("A Degraded-expected start must record that Works readiness did not pass")
        else:
            raise ValueError("A live start did not record its Works readiness expectation")
        modules = record.get("runtimeModules", [])
        if not {"eventstore", "works", "eventstore-operations", "eventstore-admin"}.issubset({module["resource"] for module in modules}):
            raise ValueError("A live start did not bind the complete runtime module set")
        for module in modules:
            if module.get("configuration") != "Release" or Path(module["entry"]).parent.name != "release":
                raise ValueError("A qualifying live module must bind its actual Release configuration and output")
            if sha256(module["entry"]) != module["entrySha256"].lower() or not module["sdkAssemblies"]:
                raise ValueError("A live module used an unbound deployment artifact")
            if runtime_artifacts is not None and runtime_artifacts.get(module["entry"]) != module["entrySha256"].lower():
                raise ValueError("A live module entry is not one of the prebuilt runtime artifacts: " + module["entry"])
            for sdk in module["sdkAssemblies"]:
                sdk_path = Path(sdk["path"])
                if (not sdk.get("name", "").startswith("Hexalith.EventStore.")
                        or sdk_path != Path(module["entry"]).parent / (sdk["name"] + ".dll")
                        or sdk["version"] != assembly_version or sha256(sdk_path) != sdk["sha256"].lower()
                        or runtime_artifacts is None or runtime_artifacts.get(str(sdk_path)) != sdk["sha256"].lower()):
                    raise ValueError("A live module used an unbound or unpublished runtime SDK assembly")
        # The top-level list is the test runner's loaded SDK assemblies; hosts bind theirs per module above.
        sdk_assemblies = record.get("sdkAssemblies", [])
        if not sdk_assemblies:
            raise ValueError("A live start did not bind the test runner's loaded SDK assemblies")
        for sdk in sdk_assemblies:
            if not sdk["name"].startswith("Hexalith.EventStore.") or sdk["version"] != assembly_version or sha256(sdk["path"]) != sdk["sha256"].lower():
                raise ValueError("A live start's test runner used an unbound or unpublished SDK assembly")
        if registry_tenant is not None:
            if binary.resolve() != assembly.resolve() or Path(record["directory"]).resolve() != platform.resolve():
                raise ValueError("Registry used a foreign AppHost")
            require_registry_start(record, platform, registry_tenant, runtime_artifacts, host_runtime)
            require_platform_composition(record, composition_literals)
        elif record.get("role") == "platform-target":
            if binary.resolve() != assembly.resolve() or Path(record["directory"]).resolve() != platform.resolve():
                raise ValueError("A target start used another host or source root")
            record["platformHosting"] = [require_platform_hosting(record, resource, host_runtime, proof_manifest, runtime_artifacts) for resource in ("works", "works-ha")
                                         if resource in {module["resource"] for module in modules}]
            if composition_literals is not None:
                record["platformComposition"] = require_platform_composition(record, composition_literals)
        elif record.get("role") == "retained-rollback":
            if (binary.resolve() == assembly.resolve() or "Hexalith.Works.AppHost" not in binary.name
                    or (retained_assembly is not None and binary.resolve() != Path(retained_assembly).resolve())):
                raise ValueError("Rollback did not select the retained Works host")
            for resource in ("works", "works-ha"):
                if resource in {module["resource"] for module in modules}:
                    require_declared_proof(record, resource, proof_manifest, runtime_artifacts)
        else:
            raise ValueError("An unknown host role cannot qualify parity")
    if retained_preflight or registry_tenant is not None:
        managed = [record["managedRuntime"] for record in records]
        expected_resources = {"eventstore", "eventstore-admin", "eventstore-operations", "works"}
        if (managed[0]["host"]["pid"] != managed[1]["host"]["pid"]
                or any({item["resource"] for item in value["resources"]} != expected_resources for value in managed)
                or {item["pid"] for item in managed[0]["resources"]}
                & {item["pid"] for item in managed[1]["resources"]}):
            raise ValueError("Retained startup preflight or Registry requires two distinct complete resource fleets in one test host")
    return records


# Each row binds its four proofs to named live phases and the qualifying state fields those phases must carry.
# Supporting unit suites never supply these phase records. A proof is passed only when every listed phase
# exists exactly once and every field resolves to a qualifying value; nothing is inferred from phase names.
MISSING = object()


def _resolve(state, path):
    value = state
    for part in [segment for segment in path.split(".") if segment]:
        if isinstance(value, dict) and part in value:
            value = value[part]
        elif isinstance(value, list) and part.isdigit() and int(part) < len(value):
            value = value[int(part)]
        else:
            return MISSING
    return value


def _integer(value):
    return isinstance(value, int) and not isinstance(value, bool)


def is_true(value):
    return value is True


def is_false(value):
    return value is False


def equals(expected):
    return lambda value: type(value) is type(expected) and value == expected


def one_of(*expected):
    return lambda value: any(type(value) is type(item) and value == item for item in expected)


def positive(value):
    return _integer(value) and value > 0


def at_least(minimum):
    return lambda value: _integer(value) and value >= minimum


def refused_status(value):
    return _integer(value) and 400 <= value <= 599


def count(expected):
    return lambda value: isinstance(value, (list, dict)) and len(value) == expected


def nonempty(value):
    return isinstance(value, (list, dict, str)) and len(value) > 0


def digest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def prefixed(prefix):
    return lambda value: isinstance(value, str) and value.startswith(prefix) and len(value) > len(prefix)


def same(first, second):
    """Both state paths resolve to one equal, present value."""
    return lambda state: (_resolve(state, first) is not MISSING and _resolve(state, first) == _resolve(state, second))


def greater(first, second):
    return lambda state: (_integer(_resolve(state, first)) and _integer(_resolve(state, second))
                          and _resolve(state, first) > _resolve(state, second))


TIMESTAMP = re.compile(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d{1,7}))?(Z|[+-]\d{2}:\d{2})")


def utc_ticks(value):
    """Exact 100-nanosecond UTC ticks of an ISO-8601 timestamp with an explicit offset, as .NET serializes a
    DateTimeOffset; None when the value is absent or malformed. Seven fractional digits are kept, never rounded."""
    match = TIMESTAMP.fullmatch(value) if isinstance(value, str) else None
    if match is None:
        return None
    try:
        whole = datetime.fromisoformat(match.group(1) + match.group(3))
    except ValueError:
        return None
    return int(whole.timestamp()) * 10_000_000 + int((match.group(2) or "").ljust(7, "0"))


def timestamp(value):
    return utc_ticks(value) is not None


def alert_raised_after(name, points_field, observed_field):
    """An alert=1 point the collector received strictly after the phase's observed Degraded state. The publisher starts
    Unavailable and exports alert=1 before any health publish. Both export and receipt must follow the observation."""
    def check(state):
        if not isinstance(state, dict):
            return False
        observed, points = utc_ticks(_resolve(state, observed_field)), _resolve(state, points_field)
        if observed is None or not isinstance(points, list):
            return False
        return any(isinstance(point, dict) and point.get("Name") == name and point.get("Value") == 1
                   and (utc_ticks(point.get("ReceivedAt")) or 0) > observed
                   and _integer(point.get("UnixTimeNanoseconds")) and point["UnixTimeNanoseconds"] > observed * 100 for point in points)
    return check


def alert_cleared_after_raise(name):
    """A recovery alert was raised and a later exported point (by exporter time) clears it."""
    def check(points):
        if not isinstance(points, list):
            return False
        valid = [point for point in points if isinstance(point, dict) and point.get("Name") == name and _integer(point.get("UnixTimeNanoseconds"))]
        raised = [point["UnixTimeNanoseconds"] for point in valid if point.get("Value") == 1]
        cleared = [point["UnixTimeNanoseconds"] for point in valid if point.get("Value") == 0]
        return bool(raised) and bool(cleared) and max(cleared) > max(raised)
    return check


def delegated_identity(value):
    """A delegated Executor query under the composed gateway workload, resolved through the Parties identity."""
    return (isinstance(value, dict) and value.get("isDelegated") is True and value.get("authenticatedWorkloadId") == "eventstore"
            and isinstance(value.get("originalActorId"), str) and len(value["originalActorId"]) > 0
            and value.get("originalActorId") == value.get("userId") == value.get("resolvedActor")
            and isinstance(value.get("partyId"), str) and len(value["partyId"]) > 0 and value.get("partyId") == value.get("resolvedParty")
            and isinstance(value.get("tenant"), str) and len(value["tenant"]) > 0 and value.get("tenant") == value.get("resolvedTenant")
            and positive(value.get("identityCalls")))


DUMP_INVENTORY = "redis-full-value-inventory-sha256"


def restored_fleet_matches(restored, snapshot):
    """The re-observed restored fleet equals the snapshot on every entry a re-observation can reproduce."""
    if not isinstance(restored, dict) or not isinstance(snapshot, dict) or DUMP_INVENTORY in restored or DUMP_INVENTORY not in snapshot:
        return False
    expected = {key: value for key, value in snapshot.items() if key != DUMP_INVENTORY}
    return bool(expected) and restored == expected


def every(field, predicate):
    return lambda items: isinstance(items, list) and len(items) > 0 and all(
        isinstance(item, dict) and predicate(_resolve(item, field)) for item in items)


def all_of(*predicates):
    return lambda value: all(predicate(value) for predicate in predicates)


def converged_heads(expected):
    def check(heads):
        return isinstance(heads, dict) and len(heads) == expected and all(
            isinstance(head, dict) and isinstance(head.get("observed"), dict)
            and _integer(head.get("expectedOwnerSequence")) and head["observed"].get("OwnerSequenceNumber") == head["expectedOwnerSequence"]
            and _integer(head.get("expectedGlobalPosition")) and head["observed"].get("Position") == head["expectedGlobalPosition"]
            for head in heads.values())
    return check


ALERT = "eventstore.domain.recovery.alert"
RESTORE_PHASE = "complete-restore-retained-host-query-and-receipt-replay"
SNAPSHOT_PHASE = "complete-platform-fleet-snapshot"
HISTORICAL = "platform-historical-lifecycle-tree-concurrent-claim-persisted"
HISTORICAL_RESTART = "platform-historical-restart-replay-and-family"
REFUSALS = "platform-executor-filtering-and-origin-tenant-publish-refusals"
REDELIVERY = "platform-named-redelivery-capture-through-commit-complete-family"
RESTART_CONVERGENCE = "platform-initial-projection-convergence"
FOCUSED_REBUILD = "platform-focused-projection-rebuild"
QUERY_REPLAY = "platform-query-and-explicit-receipt-replay"
HA = "platform-two-host-ha-lost-firing-stale-callback-recovery"
CALLBACK = "successful-callback-no-periodic-recovery"
DISPOSITION = "protected-scoped-disposition-audit-before-mutation"
CALLBACK_DISPOSITION = "callback-protected-scoped-disposition-audit-before-mutation"
ALERT_CLEAR = "durable-recovery-alert-export-and-clear"
COVERAGE = "complete-supported-process-coverage"
LEGACY_ROUTE = "platform-sdk-named-mode-legacy-route-refused"
QUARANTINE = "platform-named-conflict-durable-quarantine-with-unchanged-family"

# row -> proof -> [(phase, {field path: (predicate, qualifying description)})]. An empty path checks the whole state.
PROOFS = {
    "R1": {
        "persisted": [(HISTORICAL, {"familyDigest": (digest, "SHA-256 family digest"), "claimOutcomes": (count(2), "two concurrent claims"),
                                    "lifecycle.Events": (count(7), "complete seven-event lifecycle"), "replay.Status": (equals("Completed"), "replayed Completed")})],
        "negative": [(REFUSALS, {"wrongCaller": (refused_status, "wrong caller refused"), "wrongPort": (refused_status, "direct application port refused"),
                                 "forbiddenPublish": (equals(403), "forbidden publisher refused")})],
        "restart": [(HISTORICAL_RESTART, {"completed": (is_true, "lifecycle replays Completed after restart"), "claimCount": (equals(1), "one claim after restart"),
                                          "familyDigest": (digest, "family digest after restart")})],
        "rollback": [(RESTORE_PHASE, {"convergence.query.found": (is_true, "retained host query finds the item"),
                                      "convergence.queryIdentity": (delegated_identity, "retained host query is a delegated Executor query"),
                                      "restoredConfigurationVerified": (is_true, "restored configuration bytes verified")})],
    },
    "R2": {
        "persisted": [(COVERAGE, {"Complete": (is_true, "complete recovery sweep"), "Unresolved": (equals(0), "zero unresolved"),
                                  "RetainedCandidates": (equals(12), "twelve retained candidates")})],
        "negative": [("periodic-writers-disabled-readiness-degraded", {"status": (equals("Degraded"), "SDK readiness Degraded with periodic writers disabled")}),
                     ("disabled-recovery-otlp-alert-export", {"degradedObservedAt": (timestamp, "the phase's Degraded observation time"),
                                                              "": (alert_raised_after(ALERT, "points", "degradedObservedAt"),
                                                                   "OTLP recovery alert received after the observed Degraded state")})],
        "restart": [(ALERT_CLEAR, {"": (alert_cleared_after_raise(ALERT), "recovery alert clears after its last raise, after restart")})],
        "rollback": [(RESTORE_PHASE, {"convergence.restoredSweep.Complete": (is_true, "restored sweep complete"),
                                      "convergence.restoredSweep.Unresolved": (equals(0), "restored sweep has zero unresolved")})],
    },
    "R3": {
        "persisted": [(REDELIVERY, {"redelivered.Outcomes.0.Status": (one_of(0, 1), "redelivery Completed or AlreadyCompleted"),
                                    "concurrentDelivery.redeliveryLogicalCount": (equals(1), "one logical redelivery"),
                                    "queryIdentity": (delegated_identity, "rebuild queries are delegated Executor queries"),
                                    "": (same("before.Digest", "after.Digest"), "redelivery and capture preserve the family digest")})],
        "negative": [(QUARANTINE, {"": (same("acceptedFamilySha256", "unchangedFamilySha256"), "conflict leaves the accepted family unchanged"),
                                   "repeatedConflictCount": (equals(1), "repeated conflict keeps one evidence record"),
                                   "queryIdentity": (delegated_identity, "the refused query is a delegated Executor query"),
                                   "conflict.SourceStream": (nonempty, "durable conflict evidence")}),
                     (REFUSALS, {"forbiddenPublish": (equals(403), "forbidden origin publish refused")})],
        "restart": [(RESTART_CONVERGENCE, {"naturalCatchUp": (is_true, "natural catch-up after restarts"),
                                           "heads": (converged_heads(12), "all twelve owner/global heads converged")})],
        "rollback": [(RESTORE_PHASE, {"convergence.receipt.Replayed": (is_true, "retained host replays the receipt")})],
    },
    "R4": {
        "persisted": [(FOCUSED_REBUILD, {"concurrentDelivery.automaticCatchUpAfterCommit": (is_true, "automatic catch-up after Commit"),
                                         "concurrentDelivery.oldGenerationStayedReadable": (is_true, "old generation readable during capture"),
                                         "": (same("concurrentDelivery.after.Digest", "concurrentDelivery.expectedDigest"), "committed family equals the independent fold"),
                                         "queryIdentity": (delegated_identity, "focused rebuild queries are delegated Executor queries"),
                                         "sources": (count(11), "eleven captured sources"), "committed.Phase": (equals(3), "rebuild Committed")})],
        "negative": [(REDELIVERY, {"fenced.Outcomes.0.Status": (equals(2), "delivery during capture is fenced Retryable"),
                                   "negatives.wrongOrigin": (refused_status, "wrong origin refused"), "negatives.wrongOperation": (equals(403), "wrong operation refused")})],
        "restart": [(RESTART_CONVERGENCE, {"heads": (converged_heads(12), "named projection heads converge after restarts")})],
        "rollback": [(RESTORE_PHASE, {"convergence.query.conversationCorrelationId.value": (prefixed("synthetic-capture-416-"), "restored family includes the post-capture event"),
                                      "convergence.queryIdentity": (delegated_identity, "restored family read by a delegated Executor query")})],
    },
    "R5": {
        "persisted": [(REFUSALS, {"own.found": (is_true, "executor reads own item"), "visible": (count(3), "executor queue view"),
                                  "queryIdentity": (delegated_identity, "historical queries are delegated Executor queries")})],
        "negative": [(REFUSALS, {"hidden.found": (is_false, "foreign item filtered"), "wrongActor": (equals("Forbidden"), "wrong actor denied"),
                                 "wrongTenant": (equals("Forbidden"), "wrong tenant denied")}),
                     (QUERY_REPLAY, {"nonDelegatedFullTenantQuery.error": (equals("Forbidden"), "non-delegated full-tenant query refused"),
                                     "nonDelegatedFullTenantQuery.isDelegated": (is_false, "the refused query carried no delegated identity"),
                                     "nonDelegatedFullTenantQuery.authenticatedWorkloadId": (equals("eventstore"), "refused under the composed gateway workload"),
                                     "nonDelegatedFullTenantQuery.identityCalls": (equals(0), "refused before any identity resolution")})],
        "restart": [(QUERY_REPLAY, {"query.found": (is_true, "query usable after restarts"), "query.latestAcceptedSourceSequence": (positive, "query reflects accepted source"),
                                    "queryIdentity": (delegated_identity, "restart query is a delegated Executor query")})],
        "rollback": [(RESTORE_PHASE, {"convergence.query.found": (is_true, "retained host query usable"),
                                      "convergence.queryIdentity": (delegated_identity, "retained host query is a delegated Executor query")})],
    },
    "R6": {
        "persisted": [(CALLBACK, {"witness.entries": (count(1), "persisted SDK reminder witness"), "processCandidate": (is_true, "process candidate persisted")})],
        "negative": [(HA, {"actualStaleCallbackObserved": (is_true, "stale Scheduler callback observed"), "staleSchedulerFireResumed": (equals(1), "stale firing caused no second resume"),
                           "resumeCountAtPrimaryStop": (equals(0), "no resume committed when the primary stopped"),
                           "primaryStoppedBeforeDue": (is_true, "primary stopped before the scheduled date"),
                           "retiredReminderRemovedAfterFiring": (is_true, "retired reminder removed"), "": (greater("afterCallbacks", "beforeCallbacks"), "a real callback fired")})],
        "restart": [("cascade-expiry-restart-receipt-and-checkpoint", {"replay.ReplayObserved": (is_true, "lost receipt replayed after restart"),
                                                                       "childExpired": (equals(1), "one child expiry"), "expiryReceipt.disposition": (equals(0), "expiry receipt Success")}),
                    ("concurrent-sdk-reminder-reissue-after-lost-scheduler-wakeup", {"callers": (equals(2), "two concurrent reissuers"),
                                                                                    "persistedSchedulerReminder.actorType": (equals("WorksSdkReminderActor"), "reissued SDK reminder persisted")})],
        "rollback": [(RESTORE_PHASE, {"dateResumed": (equals(1), "one date resume after restore"), "childExpired": (equals(1), "one child expiry after restore")})],
    },
    "R7": {
        "persisted": [("paged-process-candidates-pre-restart", {"expectedSources": (equals(12), "twelve process sources"), "pages": (count(4), "four linked candidate pages")})],
        "negative": [("canonical-related-child-creation-gap", {"creationGap.ReasonCode": (equals("evidence-unavailable"), "missing child evidence refuses the cascade"),
                                                               "existingChildCancellations": (equals(0), "no partial cascade effect"), "readiness": (equals("Degraded"), "readiness Degraded")})],
        "restart": [("paged-process-restart-and-shared-store-owner-fencing", {"linkedPages": (equals(4), "pages relinked after restart"), "candidates": (count(12), "twelve candidates"),
                                                                              "staleOwnerWriteRefused": (is_true, "stale owner write refused"), "concurrentOwners": (equals(1), "one owner"),
                                                                              "": (greater("successorFence", "priorFence"), "successor fence advanced")})],
        "rollback": [(RESTORE_PHASE, {"convergence.restoredSweep.RetainedCandidates": (equals(12), "restored sweep retains twelve candidates"),
                                      "childCancelled": (equals(1), "one child cancellation after restore")})],
    },
    "R8": {
        "persisted": [(DISPOSITION, {"audit.Attempts": (count(1), "one attributed audit record"), "acceptedCallerStatus": (equals(204), "authorized disposition accepted"),
                                     "": (greater("afterGeneration", "beforeGeneration"), "SDK disposition mutated after audit")})],
        "negative": [(CALLBACK_DISPOSITION, {"wrongPurpose.receiverStatus": (equals(403), "wrong purpose refused"), "wrongTenant.receiverStatus": (equals(403), "wrong tenant refused"),
                                             "wrongAggregate.receiverStatus": (equals(403), "wrong aggregate refused"), "auditOutage.receiverStatus": (equals(500), "audit outage refuses before mutation")})],
        "restart": [(ALERT_CLEAR, {"": (alert_cleared_after_raise(ALERT), "alert clears after its last raise, after restart")})],
        "rollback": [(RESTORE_PHASE, {"convergence.restoredOperatorAuditAttempts": (equals(1), "restored attributed operator audit")})],
    },
    "R9": {
        "persisted": [(CALLBACK, {"processCandidate": (is_true, "SDK process registration from a real callback"), "witness.entries": (count(1), "SDK reminder registration")})],
        "negative": [(LEGACY_ROUTE, {"legacyRouteStatus": (equals(404), "named-mode host serves no legacy route"), "missingChannelStatus": (equals(401), "uncredentialed request refused"),
                                     "": (same("acceptedFamilySha256", "unchangedFamilySha256"), "refusals leave the family unchanged")})],
        "restart": [("child-resume-noop-restart-receipt-and-checkpoint", {"replay.ReplayObserved": (is_true, "SDK process replays after restart"),
                                                                          "replay.Disposition": (equals(2), "NoOp receipt"), "checkpoint.Checkpoint": (equals(4), "checkpoint advanced")})],
        "rollback": [(RESTORE_PHASE, {"convergence.receipt.Disposition": (equals(2), "restored NoOp receipt"), "convergence.resumedCount": (equals(1), "one resume")})],
    },
    "R10": {
        "persisted": [(REFUSALS, {"unchangedFamily": (digest, "refused traffic leaves the persisted family unchanged"), "wrongPort": (refused_status, "direct port refused")})],
        "negative": [(HA, {"trust.trustedClientAcceptedByServer": (is_true, "configured-root client accepted"),
                           "trust.noClientCertificateRefusedByServer": (is_true, "server refuses a client without a certificate"),
                           "trust.foreignCaClientRefusedByServer": (is_true, "server refuses a foreign-CA client"),
                           "trust.nameMismatchRejectedByProbe": (is_true, "probe rejects a server identity mismatch"),
                           "trust.serverIdentity": (equals("spiffe://public/ns/default/works"), "exact SPIFFE server identity")})],
        "restart": [(DISPOSITION, {"wrongTenant.receiverStatus": (equals(403), "receiver refuses wrong tenant after restarts"),
                                   "wrongAggregate.receiverStatus": (equals(403), "receiver refuses wrong aggregate after restarts")})],
        "rollback": [(RESTORE_PHASE, {"restoredConfigurationVerified": (is_true, "restored trust and policy bytes verified")})],
    },
    "R11": {
        "persisted": [("five-child-persisted-target-receipts", {"": (all_of(count(5), every("receipt.purpose", equals("works.cascade-cancel")),
                                                                            every("receipt.disposition", equals(0)), every("cancelled", equals(1))),
                                                                     "five persisted Success cascade receipts, each child cancelled once")})],
        "negative": [(QUERY_REPLAY, {"conflictingReplayStatus": (refused_status, "conflicting replay refused"), "durableCollisionCount": (equals(1), "one durable collision"),
                                     "attributedCollisionAudit": (is_true, "attributed collision audit")})],
        "restart": [("cascade-restart-receipt-and-checkpoint", {"": (same("receipt.effectId", "committedEffect"), "persisted receipt names the committed effect"),
                                                                "checkpoint.Checkpoint": (at_least(7), "checkpoint advanced past the cascade")})],
        "rollback": [(RESTORE_PHASE, {"convergence.receipt.Replayed": (is_true, "restored receipt replays"), "convergence.durableCollisionCount": (equals(1), "restored collision evidence")})],
    },
}
PROOF_NAMES = ("persisted", "negative", "restart", "rollback")

# Bindings of one phase to another, so a restart or restore cannot pass against unrelated state. Each phase records its
# own re-observation; the optional comparator states how a re-observation must match the captured value.
CROSS_CHECKS = [
    (HISTORICAL_RESTART, "familyDigest", HISTORICAL, "familyDigest", "restart preserves the persisted historical family", None),
    (RESTORE_PHASE, "fleet", SNAPSHOT_PHASE, "fleet", "restored fleet equals the complete snapshot", restored_fleet_matches),
    (RESTORE_PHASE, "runtimeHashes", SNAPSHOT_PHASE, "runtimeHashes", "restored runtime binaries equal the snapshot", None),
    (RESTORE_PHASE, "convergence.receipt.EffectId", QUERY_REPLAY, "receipt.EffectId", "retained host replays the Platform-written receipt", None),
]


def required_phases():
    """Derive every required phase from the proof map and cross-checks."""
    phases = {phase for proofs in PROOFS.values() for requirements in proofs.values() for phase, _ in requirements}
    phases.update(name for check in CROSS_CHECKS for name in (check[0], check[2]))
    return phases


# Live commands that emit each persisted proof phase (plus cross-check phases).
PHASE_COMMANDS = {
    RESTORE_PHASE: "platform-recovery",
    SNAPSHOT_PHASE: "platform-recovery",
    HISTORICAL: "platform-historical",
    HISTORICAL_RESTART: "platform-historical",
    REFUSALS: "platform-historical",
    REDELIVERY: "platform-recovery",
    RESTART_CONVERGENCE: "platform-recovery",
    FOCUSED_REBUILD: "platform-projection",
    QUERY_REPLAY: "platform-recovery",
    HA: "platform-ha",
    CALLBACK: "platform-recovery",
    DISPOSITION: "platform-recovery",
    CALLBACK_DISPOSITION: "platform-recovery",
    ALERT_CLEAR: "platform-recovery",
    COVERAGE: "platform-recovery",
    LEGACY_ROUTE: "platform-recovery",
    QUARANTINE: "platform-recovery",
    "periodic-writers-disabled-readiness-degraded": "platform-recovery",
    "disabled-recovery-otlp-alert-export": "platform-recovery",
    "cascade-expiry-restart-receipt-and-checkpoint": "platform-recovery",
    "concurrent-sdk-reminder-reissue-after-lost-scheduler-wakeup": "platform-recovery",
    "paged-process-candidates-pre-restart": "platform-recovery",
    "canonical-related-child-creation-gap": "platform-recovery",
    "paged-process-restart-and-shared-store-owner-fencing": "platform-recovery",
    "child-resume-noop-restart-receipt-and-checkpoint": "platform-recovery",
    "five-child-persisted-target-receipts": "platform-recovery",
    "cascade-restart-receipt-and-checkpoint": "platform-recovery",
}

# Live commands whose qualifying proof is an explicit test lane without a persisted JSONL phase.
ROW_EXTRA_TARGET_COMMANDS = {
    "R10": ("platform-mtls",),
}


def row_target_command_names(row):
    """Derive the live command names that supply evidence for one proof row."""
    if row not in PROOFS:
        raise ValueError("Unknown Works proof row: " + str(row))
    phases = {phase for requirements in PROOFS[row].values() for phase, _ in requirements}
    missing = sorted(phases - set(PHASE_COMMANDS))
    if missing:
        raise ValueError(f"Unmapped proof phases for {row}: {', '.join(missing)}")
    names = {PHASE_COMMANDS[phase] for phase in phases}
    names.update(ROW_EXTRA_TARGET_COMMANDS.get(row, ()))
    invalid = sorted((names - set(TARGET_COMMAND_NAMES)) | (names & {"retained-host-preflight"}))
    if invalid:
        raise ValueError(f"Invalid row target commands for {row}: {', '.join(invalid)}")
    return frozenset(names)


def validate_persisted_prefix(path):
    """Validate every available envelope without requiring phases from later commands."""
    path = Path(path)
    by_phase = {}
    locations = {}
    if not path.is_file():
        raise ValueError(f"{path}:1: No persisted outcome envelopes were produced")
    for number, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip():
            continue
        location = f"{path}:{number}"
        try:
            record = json.loads(line)
        except json.JSONDecodeError as error:
            raise ValueError(f"{location}: malformed persisted outcome JSON: {error.msg}") from error
        phase = record.get("phase") if isinstance(record, dict) else None
        if not isinstance(phase, str) or not phase.strip() or "state" not in record:
            raise ValueError(f"{location}: A persisted outcome record has no phase or state")
        if phase in by_phase:
            raise ValueError(f"{location}: Duplicate persisted outcome phase: {phase} (first at {locations[phase]})")
        by_phase[phase] = record
        locations[phase] = location
    if not by_phase:
        raise ValueError(f"{path}:1: No persisted outcome envelopes were produced")
    return by_phase


def bind_persisted_outcomes(path, rows, starts):
    by_phase = validate_persisted_prefix(path)
    missing = sorted(required_phases() - set(by_phase))
    if missing:
        raise ValueError("Required target outcomes did not execute: " + ", ".join(missing))
    retained = [record for record in starts if record.get("role") == "retained-rollback"]
    if not retained:
        raise ValueError("No retained-host restore start was observed")
    snapshot_volume = by_phase[SNAPSHOT_PHASE]["state"].get("schedulerVolume")
    if not isinstance(snapshot_volume, str) or any(record.get("schedulerVolume") != snapshot_volume for record in retained):
        raise ValueError("The retained-host rollback start did not use the snapshot's Scheduler volume")
    for first, first_path, second, second_path, description, comparator in CROSS_CHECKS:
        left, right = _resolve(by_phase[first]["state"], first_path), _resolve(by_phase[second]["state"], second_path)
        if left is MISSING or right is MISSING or not (comparator(left, right) if comparator else left == right):
            raise ValueError("Cross-phase binding failed: " + description)
    if set(PROOFS) != set(ROWS) or any(set(proofs) != set(PROOF_NAMES) for proofs in PROOFS.values()):
        raise ValueError("Every row must map all four proofs to named phases")
    for key, row in rows.items():
        proofs = {}
        for name in PROOF_NAMES:
            bound = []
            for phase, fields in PROOFS[key][name]:
                state = by_phase[phase]["state"]
                for field, (predicate, description) in fields.items():
                    value = _resolve(state, field) if field else state
                    if value is MISSING:
                        raise ValueError(f"{key} {name} proof: {phase} lacks required field {field}")
                    if not predicate(value):
                        raise ValueError(f"{key} {name} proof: {phase} field {field or '<state>'} does not qualify ({description})")
                bound.append({"phase": phase, "recordSha256": hashlib.sha256(json.dumps(by_phase[phase], sort_keys=True).encode()).hexdigest(),
                              "fields": {field or "<state>": description for field, (_, description) in fields.items()}})
            proofs[name] = {"passed": True, "evidence": bound}
        row["requiredProofs"] = proofs
        row["evidence"] = [item for proof in proofs.values() for item in proof["evidence"]]
        row["status"] = "passed"
    return {"complete": True, "snapshot": by_phase[SNAPSHOT_PHASE]["state"], "restored": by_phase[RESTORE_PHASE]["state"],
            "crossChecks": [check[4] for check in CROSS_CHECKS], "evidenceSha256": sha256(path)}


def source_snapshot(root, allow_archive=False, producer=False):
    """Record source provenance independently of public NuGet archive identity.

    A producer snapshot binds central build files, the realm manifest and every src/** file outside
    build output directories. The Works consumer inventory records its C# and project sources."""
    root = Path(root)
    if producer:
        files = producer_source_files(root)
    else:
        files = [path for path in (root / "src").rglob("*") if path.is_file() and path.suffix in (".cs", ".csproj")
                 and not {"bin", "obj"}.intersection(path.relative_to(root).parts)]
        files += [root / name for name in ("Directory.Build.props", "Directory.Build.targets", "Directory.Packages.props") if (root / name).is_file()]
    inventory = {path.relative_to(root).as_posix(): sha256(path) for path in sorted(files)}
    commit = None
    try:
        owner = subprocess.check_output(["git", "-C", str(root), "rev-parse", "--show-toplevel"], text=True, stderr=subprocess.DEVNULL).strip()
        if Path(owner).resolve() != root.resolve():
            raise ValueError("Source directory is not its own Git checkout: " + str(root))
        commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL).strip()
    except (subprocess.CalledProcessError, ValueError):
        if not allow_archive:
            raise ValueError("Source directory requires an owning Git checkout unless an explicit archive root was selected: " + str(root))
    snapshot = {"root": str(root), "commit": commit, "provenance": "owning Git checkout" if commit else "explicit filesystem archive; no Git HEAD",
                "sourceFiles": inventory, "inventorySha256": hashlib.sha256(json.dumps(inventory, sort_keys=True).encode()).hexdigest()}
    if producer:
        snapshot["buildsInputs"] = builds_input_snapshot(root)
    return snapshot


def require_published_runtime_source(snapshot, published_producers):
    """Runtime-built SDK code must match the published producer, regardless of checkout HEAD metadata."""
    commits = {producer["repositoryCommit"] for producer in published_producers.values()}
    if len(commits) != 1:
        raise ValueError("Published SDK archives do not identify one compatible producer commit")
    commit = commits.pop()
    archive = subprocess.check_output([
        "git", "-C", snapshot["root"], "archive", "--format=tar", "--", commit, "src",
        "Directory.Build.props", "Directory.Build.targets", "Directory.Packages.props", "global.json",
        "module/hexalith.module-manifest.v2.json",
    ])
    with tarfile.open(fileobj=io.BytesIO(archive)) as source:
        members = source.getmembers()
        if any(not (entry.isfile() or entry.isdir()) for entry in members):
            raise ValueError("Published producer " + commit + " source contains a link or special file")
        published = {entry.name: hashlib.sha256(source.extractfile(entry).read()).hexdigest()
                     for entry in members if entry.isfile()
                     and not {"bin", "obj"}.intersection(Path(entry.name).parts)}
    if snapshot["sourceFiles"] != published:
        changed = sorted(name for name in snapshot["sourceFiles"].keys() | published.keys()
                         if snapshot["sourceFiles"].get(name) != published.get(name))
        raise ValueError("Runtime SDK differs from published producer " + commit + ": " + ", ".join(changed))
    return {"repositoryCommit": commit, "sourceInventorySha256": snapshot["inventorySha256"],
            "checkoutCommit": snapshot["commit"], "matchesPublishedProducer": True}


def host_ephemeral_port_range(path=Path("/proc/sys/net/ipv4/ip_local_port_range")):
    """Read the actual allocator range used by later Aspire application bind(0) calls."""
    try:
        values = Path(path).read_text().split()
        if len(values) != 2:
            raise ValueError("Expected exactly two range bounds")
        lower, upper = map(int, values)
        if not 1024 <= lower <= upper <= 65535:
            raise ValueError("Invalid unprivileged port range")
        return lower, upper
    except (OSError, ValueError) as error:
        raise ValueError("Cannot establish the host ephemeral application-port range: " + str(path)) from error


def host_reserved_port_ranges(path=Path("/proc/sys/net/ipv4/ip_local_reserved_ports")):
    """Respect administrator-reserved ports without changing the host's networking policy."""
    try:
        value = Path(path).read_text().strip()
        ranges = []
        for token in value.split(",") if value else []:
            if not re.fullmatch(r"[0-9]+(?:-[0-9]+)?", token):
                raise ValueError("Invalid reserved port range")
            bounds = [int(part) for part in token.split("-")]
            lower, upper = bounds[0], bounds[-1]
            if not 1 <= lower <= upper <= 65535:
                raise ValueError("Invalid reserved port range")
            ranges.append((lower, upper))
        return tuple(ranges)
    except (OSError, ValueError) as error:
        raise ValueError("Cannot establish the host reserved-port ranges: " + str(path)) from error


def select_control_plane_ports(ephemeral_range=None, reserved_ranges=None):
    """Use available dual-stack ports outside application and administrator-reserved ranges."""
    lower, upper = host_ephemeral_port_range() if ephemeral_range is None else ephemeral_range
    reserved = host_reserved_port_ranges() if reserved_ranges is None else reserved_ranges
    listeners = []
    try:
        selected = {}
        for name in ("sentry", "placement", "scheduler"):
            # Docker Desktop's WSL proxy accepts bind(65535), but publishing that boundary port
            # leaves even an Alpine container in Created until the start API times out. The exact
            # owned-container counterexample is retained with Story 4.9; adjacent ports pass.
            for port in range(65534, 1023, -1):
                if lower <= port <= upper or any(start <= port <= end for start, end in reserved):
                    continue
                ipv4 = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                ipv6 = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
                try:
                    ipv4.bind(("127.0.0.1", port))
                    ipv6.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
                    ipv6.bind(("::1", port))
                except OSError:
                    ipv4.close()
                    ipv6.close()
                    continue
                listeners.extend((ipv4, ipv6))
                selected[name] = port
                break
            else:
                raise ValueError("No free dual-stack loopback port outside the host ephemeral range for the owned " + name)
        return selected
    finally:
        for listener in listeners:
            listener.close()


def require_toolchain_authority(qualified, platform):
    """The qualified toolchain must be derived from the same Builds catalog that selects the SDK and control plane."""
    if Path(qualified["catalog"]).resolve() != (Path(platform) / CATALOG).resolve() or qualified["catalogSha256"] != sha256(Path(platform) / CATALOG):
        raise ValueError("The Works proof toolchain was not derived from the Platform Builds catalog: " + str(qualified["catalog"]))
    return qualified


def require_qualified_runtime(binding, qualified):
    """An isolated launch adapter may only execute the exact Platform-qualified daprd bytes."""
    if binding["runtimeSha256"] != qualified["runtimeSha256"] or binding["runtimeSha256"] != qualified["linuxAmd64DaprdSha256"] \
            or Path(binding["runtime"]) != Path(qualified["runtime"]):
        raise ValueError("The isolated daprd differs from the qualified Works proof runtime")
    return binding


def canonical_source_snapshot(root, *, execution_root=None):
    """Bind full canonical revisions and all ordinary build, source, fixture and verifier inputs."""
    output = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"])
    names = [name for name in output.decode().strip("\0").split("\0") if name]
    directories = {"src", "tests", "eng", "DaprComponents", "config", "schemas", ".config"}
    inventory = {name: sha256(root / name) for name in sorted(set(names))
                 if (len(Path(name).parts) == 1 or Path(name).parts[0] in directories) and (root / name).is_file()}
    return {"root": str(root), "commit": subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip(),
            "sourceFiles": inventory, "inventorySha256": hashlib.sha256(json.dumps(inventory, sort_keys=True).encode()).hexdigest(),
            "dependencyInputs": works_host_snapshot.dependency_inputs(execution_root or root)}


def linked_fixture_snapshot(works, composition_root):
    """Bind the explicitly source-only Identity/Composition graphs and Parties Compile links used by the proof.

    Composition is bound from the Platform root the consumer actually compiles (its PlatformWorksRuntimeRoot),
    never from the Works dependency copy that the parity consumer build does not select.
    """
    parties = works / "references/Hexalith.Parties"
    identity = works / "references/Hexalith.Platform/src/Hexalith.Platform.Identity"
    composition = Path(composition_root) / "src/Hexalith.Platform.Composition"
    def inputs(paths, owner):
        return {path for path in paths if not {"bin", "obj"}.intersection(path.relative_to(owner).parts)}

    files = inputs(set(identity.rglob("*.cs")) | {identity / "Hexalith.Platform.Identity.csproj"}, identity)
    files |= inputs(set(composition.rglob("*.cs")) | {composition / "Hexalith.Platform.Composition.csproj"}, composition)
    # Composition also consumes explicitly linked sources and embedded resources from its actual root.
    for item in ET.parse(composition / "Hexalith.Platform.Composition.csproj").getroot().iter():
        if item.tag not in ("Compile", "EmbeddedResource"):
            continue
        include = item.get("Include", "")
        if include and "$(" not in include and "*" not in include:
            files |= inputs({Path(os.path.normpath(composition / include.replace("\\", "/")))}, Path(composition_root))
    project = works / "tests/Hexalith.Works.IntegrationTests/Hexalith.Works.IntegrationTests.csproj"
    for item in ET.parse(project).getroot().iter("Compile"):
        include = item.get("Include", "")
        if include.startswith("$(HexalithPartiesRoot)/"):
            files |= inputs({parties / include.removeprefix("$(HexalithPartiesRoot)/")}, parties)
    return {"sourceFiles": {str(path): sha256(path) for path in sorted(files)},
            "compositionRoot": str(composition_root),
            "commits": {str(root): subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
                        for root in (parties, identity.parents[1])}}


def platform_consumer_sources(platform):
    """Bind complete source membership as well as bytes for the Platform consumer."""
    paths = [platform / "apphost.cs", *sorted((platform / "src").rglob("*.cs")),
             *sorted((platform / "src").rglob("*.csproj"))]
    return {str(path.relative_to(platform)): sha256(path) for path in paths
            if not {"obj", "bin"}.intersection(path.relative_to(platform).parts)}


PROOF_TARGETS = "tests/Hexalith.Works.IntegrationTests/WorksPlatformProofRuntime.targets"
PROOF_MANIFEST_SCHEMA = "hexalith.works-proof-runtime.v1"


def create_proof_runtime_manifest(works, consumer, output):
    """Freeze the already built proof consumer before any child imports its ordinary binary reference."""
    targets = (Path(works) / PROOF_TARGETS).resolve(strict=True)
    if (Path(works) / PROOF_TARGETS).is_symlink():
        raise ValueError("Proof runtime targets must be a regular tracked fixture input")
    consumer = Path(consumer).resolve(strict=True)
    assembly = consumer / "Hexalith.Works.IntegrationTests.dll"
    files = consumer_artifacts(consumer)
    required = {str(consumer / ("Hexalith.Works.IntegrationTests" + suffix))
                for suffix in (".dll", ".deps.json", ".runtimeconfig.json")}
    if not required.issubset(files):
        raise ValueError("Proof runtime preparation requires the complete prebuilt consumer closure")
    document = {"schema": PROOF_MANIFEST_SCHEMA, "targetsPath": str(targets), "targetsSha256": sha256(targets),
                "assemblyPath": str(assembly), "assemblySha256": files[str(assembly)], "files": files}
    output = Path(output)
    with output.open("x", encoding="utf-8") as target:
        target.write(json.dumps(document, indent=2) + "\n")
    output.chmod(0o400)
    return {"path": str(output), "sha256": sha256(output), "document": document}


def create_qualified_runtime_manifest(works, directory, sources, output):
    """Freeze the real post-reference Works build separately from its original proof consumer."""
    works, directory, output = Path(works).resolve(), Path(directory).resolve(), Path(output)
    project, entry = works / "src/Hexalith.Works/Hexalith.Works.csproj", directory / "Hexalith.Works.dll"
    files = {str(path): sha256(path) for path in sorted(directory.rglob("*")) if path.is_file()}
    if (any(Path(path).is_symlink() for path in files) or str(entry) not in files
            or sources["sourceFiles"].get("src/Hexalith.Works/Hexalith.Works.csproj") != sha256(project)):
        raise ValueError("The qualified Works runtime requires its actual ordinary deployment and bound project source")
    document = {"schema": "hexalith.works-qualified-runtime.v1", "projectPath": str(project),
        "entryPath": str(entry), "entrySha256": files[str(entry)], "files": files,
        "sourceFiles": {str(works / name): digest for name, digest in sources["sourceFiles"].items()}}
    with output.open("x") as stream:
        json.dump(document, stream, sort_keys=True)
    output.chmod(0o400)
    return {"path": str(output), "sha256": sha256(output), "document": document}


def require_unchanged_proof_runtime(binding):
    """Keep original proof inputs and the import declaration immutable through final acceptance."""
    path = Path(binding["path"])
    document = binding["document"]
    if path.is_symlink() or sha256(path) != binding["sha256"] or json.loads(path.read_bytes()) != document:
        raise ValueError("Frozen proof runtime manifest changed")
    for name, digest in {document["targetsPath"]: document["targetsSha256"], **document["files"]}.items():
        source = Path(name)
        if source.is_symlink() or not source.is_file() or sha256(source) != digest:
            raise ValueError("Frozen proof runtime input changed: " + name)


def runtime_artifacts(directories):
    """Inventory each prebuilt runtime output, including files in nested resource directories."""
    files = {}
    for root in directories:
        root = Path(root)
        if root.is_symlink() or not root.is_dir():
            raise ValueError("Expected an ordinary runtime output directory: " + str(root))
        pending = [root]
        while pending:
            for path in pending.pop().iterdir():
                if path.is_symlink():
                    raise ValueError("Runtime artifact cannot be a symbolic link: " + str(path))
                if path.is_dir():
                    pending.append(path)
                elif path.is_file():
                    files[str(path)] = sha256(path)
                else:
                    raise ValueError("Expected an ordinary runtime artifact: " + str(path))
    return dict(sorted(files.items()))


def consumer_artifacts(root):
    """Bind the executed consumer, copied resources, runner configuration and compiled test dependencies."""
    root = Path(root)
    if not root.is_dir() or root.is_symlink():
        raise ValueError("Consumer artifacts require an ordinary output directory: " + str(root))
    name = "Hexalith.Works.IntegrationTests"
    paths = {root / (name + suffix) for suffix in ("", ".dll", ".deps.json", ".runtimeconfig.json")}
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError("Consumer artifact cannot be a symbolic link: " + str(path))
        if path.is_file():
            paths.add(path)
    return {str(path): sha256(path) for path in sorted(paths)}


def require_unchanged_inputs(summary, works, platform, snapshot_manifest, ephemeral_range, reserved_ranges):
    """Recheck every qualified input and artifact before accepting live evidence."""
    if "registryDeployment" in summary:
        deployment = summary["registryDeployment"]
        expected = works_host_snapshot.pinned_owner(platform)
        if (works_host_snapshot.registry_owner_identity(platform, expected) != deployment["owner"]
                or sha256(platform / "src/Hexalith.Platform.EventStoreHost/WorksRegistry.props") != deployment["bindingSha256"]):
            raise ValueError("Registry source or build binding changed")
        directory = Path(summary["registryStartsPath"]).parent / "registry-callbacks"
        if registry_callbacks(directory, summary["registryStarts"], deployment["tenant"]) != deployment["callbacks"]:
            raise ValueError("Registry callbacks changed")
    if "proofRuntimeManifest" in summary:
        require_unchanged_proof_runtime(summary["proofRuntimeManifest"])
    if "qualifiedWorksRuntime" in summary:
        binding = summary["qualifiedWorksRuntime"]
        if sha256(binding["path"]) != binding["sha256"] or json.loads(Path(binding["path"]).read_bytes()) != binding["document"]:
            raise ValueError("The independently frozen Works runtime manifest changed")
        for path, digest in (binding["document"]["files"] | binding["document"]["sourceFiles"]).items():
            if Path(path).is_symlink() or sha256(path) != digest:
                raise ValueError("The independently qualified Works runtime or source changed: " + path)
    for source in summary["sourceProducers"].values():
        current = require_unchanged_runtime_source(source) if source["commit"] is None else source_snapshot(source["root"], producer=True)
        if current != source:
            raise ValueError("A qualified SDK source graph changed during execution: " + source["root"])
    works_source = source_snapshot(works)
    if works_source["commit"] != summary["worksConsumerSource"]["commit"] or works_source["inventorySha256"] != summary["worksConsumerSource"]["inventorySha256"]:
        raise ValueError("The qualified Works consumer source graph changed during execution")
    if platform_consumer_sources(platform) != summary["platformConsumerSources"]:
        raise ValueError("The qualified Platform consumer source membership or bytes changed during execution")
    if runtime_artifacts(summary["runtimeDirectories"]) != summary["runtimeArtifacts"]:
        raise ValueError("A qualified runtime artifact membership or bytes changed during execution")
    if consumer_artifacts(summary["consumer"]["root"]) != summary["consumer"]["artifacts"]:
        raise ValueError("A qualified Works consumer artifact membership or bytes changed during execution")
    for binary, digest in summary["platformAdapterAssemblies"].items():
        if sha256(binary) != digest:
            raise ValueError("A qualified Platform adapter assembly changed during execution: " + binary)
    for package, identity in summary.get("platformHostSdk", {}).items():
        assembly = Path(summary["host"]["assembly"]).parent / (package + ".dll")
        if sha256(assembly) != identity["consumerAssemblySha256"]:
            raise ValueError("A qualified file-host SDK assembly changed during execution: " + str(assembly))
    if sha256(Path(__file__)) != summary["verifierSha256"]:
        raise ValueError("The verifier changed during execution")
    for name, digest in summary["verifierHelpers"].items():
        if sha256(Path(__file__).parent / name) != digest:
            raise ValueError("A verifier helper changed during execution: " + name)
    require_unchanged_fixture_sources(works, summary["fixtureSources"])
    retained_works_host.verify(summary["retainedHostSource"])
    if linked_fixture_snapshot(works, platform) != summary["linkedFixtureSources"]:
        raise ValueError("Explicit linked test-only fixture sources changed during execution")
    for name, baseline in summary["canonicalSources"].items():
        if name == "Platform" and snapshot_manifest:
            observed = works_host_snapshot.verify(snapshot_manifest, platform)
            if observed["manifestSha256"] != summary["platformSourceSnapshot"]["manifestSha256"]:
                raise ValueError("The Platform snapshot manifest changed during execution")
            if works_host_snapshot.dependency_inputs(platform) != baseline["dependencyInputs"]:
                raise ValueError("Platform build dependency selection or inputs changed during execution")
            summary["platformSourceSnapshotFinal"] = observed
            continue
        current = canonical_source_snapshot(Path(baseline["root"]))
        if current != baseline:
            raise ValueError("Canonical " + name + " revision or ordinary build/source/test/verifier inputs changed during execution")
    if "managedRuntimeInventory" in summary and works_managed_runtime.inventory() != summary["managedRuntimeInventory"]:
        raise ValueError("The selected managed runtime inventory or shared runtime files changed during execution")
    if host_ephemeral_port_range() != ephemeral_range:
        raise ValueError("The host ephemeral application-port range changed during execution")
    if host_reserved_port_ranges() != reserved_ranges:
        raise ValueError("The host reserved-port ranges changed during execution")


def run_verification(args):
    try:
        reject_registry_overrides(os.environ)
    except ValueError as error:
        print(str(error))
        return 1
    # Snapshot helpers also launch subprocesses without an explicit env. Keep the two
    # caller inputs private for the entire CLI invocation, including preparation.
    inputs = dict(os.environ)
    private = {key: os.environ.pop(key) for key in (*REGISTRY_INPUTS, *REGISTRY_OPTIONAL_INPUTS) if key in os.environ}
    try:
        return _run_verification(args, inputs)
    finally:
        os.environ.update(private)


def _run_verification(args, registry_inputs):
    platform = Path(__file__).resolve().parents[1]
    profile = verification_profile(getattr(args, "profile", "full"))
    works = args.works_root.resolve()
    runtime_sdk = args.runtime_sdk_root.resolve() if args.runtime_sdk_root else works / "references/Hexalith.EventStore"
    model_sdk = runtime_sdk if args.runtime_sdk_root else platform / "references/Hexalith.EventStore"
    artifacts = args.artifacts_path.resolve() if args.artifacts_path else Path(tempfile.mkdtemp(prefix="works-platform-proof-"))
    if artifacts.exists() and any(artifacts.iterdir()):
        raise ValueError("Artifacts directory must be empty; existing evidence cannot be reused or overwritten")
    artifacts.mkdir(parents=True, exist_ok=True)
    summary = {"status": "incomplete", "scope": "disposable-synthetic", "profile": profile, "commands": [], "checks": {}, "rows": {},
               "rollback": {"complete": False, "missing": "Platform-write -> complete fleet restore -> retained Works host queries and receipt replay"}}

    def save():
        (artifacts / "ledger.json").write_text(json.dumps(summary, indent=2) + "\n")

    try:
        version = selected_sdk_version(platform / CATALOG)
        summary["selectedSdk"] = {"version": version, "catalog": str(platform / CATALOG), "catalogSha256": sha256(platform / CATALOG),
                                  "worksConsumerPins": require_consumer_pins(works, version),
                                  "hostPackagePins": require_host_package_pins(platform / "apphost.cs", version)}
    except RECORDED_FAILURES as error:
        summary["failure"] = failure_text(error)
        save()
        print(summary["failure"], flush=True)
        return 1

    def run(name, command, cwd=platform, environment=None):
        if name != "platform-registry":
            inherited = os.environ if environment is None else environment
            environment = {key: value for key, value in inherited.items() if not key.upper().startswith("WORKS_REGISTRY_")}
        log = artifacts / (name + ".log")
        entry = {"name": name, "command": [str(value) for value in command], "cwd": str(cwd), "log": log.name,
                 "startedAtUtc": datetime.now(timezone.utc).isoformat()}
        started = time.monotonic()
        summary["commands"].append(entry)
        save()
        print(name + ": " + str(log), flush=True)
        try:
            with log.open("w") as output:
                result = run_owned(entry["command"], cwd=cwd, env=environment, stdout=output, timeout=1800)
            entry["exitCode"] = result.returncode
            if result.returncode:
                raise ValueError(name + " failed; see " + str(log))
            if environment and (evidence := environment.get("WORKS_SDK_PROOF_EVIDENCE_PATH")):
                prefix = validate_persisted_prefix(evidence)
                entry["persistedPrefix"] = {"path": evidence, "records": len(prefix), "sha256": sha256(evidence)}
        except BaseException as error:
            entry["failure"] = failure_text(error)
            raise
        finally:
            entry["finishedAtUtc"] = datetime.now(timezone.utc).isoformat()
            entry["elapsedSeconds"] = time.monotonic() - started
            if log.is_file():
                entry["sha256"] = sha256(log)
            save()

    def build(name, project, configuration, root, output=None, extra=()):
        run(name, consumer_build_command(project, configuration, version, output, extra), root)

    try:
        for row, (title, package, api, consumer) in ROWS.items():
            consumer_path = platform / consumer[2:] if consumer.startswith("P/") else works / consumer
            summary["rows"][row] = {"title": title, "status": "open", "producer": {"package": package, "version": version, "api": api},
                "consumer": consumer, "consumerRoot": "Platform" if consumer.startswith("P/") else "Works", "consumerSha256": sha256(consumer_path) if consumer_path.is_file() else None,
                "requiredProofs": {"persisted": False, "negative": False, "restart": False, "rollback": False}}
        summary["rows"]["R8"]["additionalSeams"] = {"package": "Hexalith.EventStore.Client", "version": version, "api": "IProcessDispositionAuthorizer/IProcessDispositionAuditSink"}
        summary["rows"]["R10"]["configurationConsumers"] = [{"path": str(path.relative_to(platform)), "sha256": sha256(path)}
            for path in sorted((platform / "DaprComponents").rglob("*.yaml"))
            ] + [{"path": str(path.relative_to(platform)), "sha256": sha256(path)} for path in
                [platform / "config/works-production-profile.schema.json", platform / "src/Hexalith.Platform.Composition/WorksProductionProfile.cs"]]
        runtime_source_key = "worksDebugAndRuntimeSdk" if profile["name"] == "full" else "worksRuntimeSdk"
        summary["sourceProducers"] = {runtime_source_key: runtime_source_snapshot(runtime_sdk) if args.runtime_sdk_root is not None else source_snapshot(runtime_sdk, producer=True)}
        if profile["name"] == "full":
            summary["sourceProducers"]["platformDebugSdk"] = runtime_source_snapshot(runtime_sdk) if args.runtime_sdk_root is not None else source_snapshot(platform / "references/Hexalith.EventStore", producer=True)
        summary["platformConsumerSources"] = platform_consumer_sources(platform)
        summary["worksConsumerSource"] = source_snapshot(works)
        summary["fixtureSources"] = fixture_sources(works)
        snapshot_manifest = getattr(args, "platform_source_binding", None)
        summary["canonicalSources"] = {"Works": canonical_source_snapshot(works)}
        if snapshot_manifest:
            summary["platformSourceSnapshot"] = works_host_snapshot.verify(snapshot_manifest, platform)
            summary["canonicalSources"]["Platform"] = canonical_source_snapshot(
                Path(summary["platformSourceSnapshot"]["originRoot"]), execution_root=platform)
        else:
            summary["canonicalSources"]["Platform"] = canonical_source_snapshot(platform)
        summary["linkedFixtureSources"] = linked_fixture_snapshot(works, platform)
        summary["verifierSha256"] = sha256(Path(__file__))
        summary["verifierHelpers"] = {name: sha256(Path(__file__).parent / name) for name in VERIFIER_HELPERS}
        summary["managedRuntimeInventory"] = works_managed_runtime.inventory()
        save()
        # These tests locate their checkout through artifact ancestors. Keep their private
        # outputs under Platform while avoiding shared default bin/obj deployment directories.
        (platform / "artifacts").mkdir(exist_ok=True)
        platform_test_output = Path(tempfile.mkdtemp(prefix="works-parity-tests-", dir=platform / "artifacts"))
        summary["platformTestsArtifacts"] = str(platform_test_output)
        for configuration in profile["consumerConfigurations"]:
            build("platform-tests-build-" + configuration.lower(), "tests/Hexalith.Platform.Works.Tests/Hexalith.Platform.Works.Tests.csproj", configuration, platform,
                  platform_test_output / configuration.lower(),
                  extra=["-p:HexalithEventStoreRoot=" + str(model_sdk), "-p:HexalithEventStoreVersion=" + version])
            executable = platform_test_output / configuration.lower() / "bin/Hexalith.Platform.Works.Tests" / configuration.lower() / "Hexalith.Platform.Works.Tests"
            xml = artifacts / ("platform-" + configuration.lower() + ".xml")
            run("platform-tests-" + configuration.lower(), [executable, "-noLogo", "-result-xml", xml],
                environment=consumer_model_environment(
                    works, model_sdk, configuration, version, platform_test_output / configuration.lower()))
            summary["checks"][configuration] = require_passed_tests(xml)
            if configuration == "Debug":
                summary["platformDebugSdkAssemblies"] = {path.name: sha256(path) for path in
                    sorted(executable.parent.glob("Hexalith.EventStore.*.dll"))}
        host_output, consumer_output = artifacts / "host", artifacts / "consumer"
        build("platform-file-host-release", "./apphost.cs", "Release", platform, host_output,
              extra=[path_map(host_output), "-p:HexalithEventStoreVersion=" + version])
        # Qualify against the target's adapter in an isolated output. The retained Works graph keeps its own pin.
        catalog = ET.parse(platform / CATALOG).getroot()
        adapter = next(item.text for item in catalog.findall(".//HexalithAspireHostingDaprVersion") if not item.get("Condition"))
        # Match the root-declared Identity and Parties inputs in linkedFixtureSources,
        # regardless of ambient source overrides. Composition retains its selected Platform root.
        consumer_sources = ["-p:HexalithPartiesRoot=" + str(works / "references/Hexalith.Parties"),
                            "-p:HexalithPlatformRoot=" + str(works / "references/Hexalith.Platform")]
        if "Debug" in profile["consumerConfigurations"]:
            build("works-consumer-debug", "tests/Hexalith.Works.IntegrationTests/Hexalith.Works.IntegrationTests.csproj", "Debug", works, artifacts / "consumer-debug",
                  ["-p:HexalithAspireHostingDaprVersion=" + adapter, "-p:PlatformWorksRuntimeRoot=" + str(platform),
                   "-p:HexalithEventStoreRoot=" + str(runtime_sdk), "-p:HexalithEventStoreVersion=" + version, *consumer_sources])
        build("works-consumer-release", "tests/Hexalith.Works.IntegrationTests/Hexalith.Works.IntegrationTests.csproj", "Release", works, consumer_output,
              ["-p:HexalithAspireHostingDaprVersion=" + adapter, "-p:PlatformWorksRuntimeRoot=" + str(platform),
               "-p:HexalithEventStoreRoot=" + str(runtime_sdk), "-p:HexalithEventStoreVersion=" + version, *consumer_sources, path_map(consumer_output)])
        host_directory = file_host_directory(host_output)
        summary["platformHostSdk"] = file_host_sdk_identity(host_output, version)
        host_runtime = host_directory / (PLATFORM_RUNTIME + ".dll")
        summary["platformRuntimeIdentity"] = require_identical_runtime(
            host_runtime, consumer_output / "bin/Hexalith.Works.IntegrationTests/release" / (PLATFORM_RUNTIME + ".dll"))
        consumer_directory = consumer_output / "bin/Hexalith.Works.IntegrationTests/release"
        summary["consumer"] = {"configuration": "Release", "root": str(consumer_directory),
                               "artifacts": consumer_artifacts(consumer_directory)}
        save()
        supporting_xml = artifacts / "works-consumer-supporting.xml"
        supporting_classes = list(supporting_classes_for("Release"))
        supporting_command = [consumer_output / "bin/Hexalith.Works.IntegrationTests/release/Hexalith.Works.IntegrationTests", "-noLogo"]
        for name in supporting_classes:
            supporting_command += ["-class", "Hexalith.Works.IntegrationTests." + name]
        run("works-consumer-supporting", supporting_command + ["-result-xml", supporting_xml], works)
        summary["checks"]["supportingConsumer"] = require_passed_tests(supporting_xml,
            required_types=["Hexalith.Works.IntegrationTests." + name for name in supporting_classes])
        if "Debug" in profile["consumerConfigurations"]:
            summary["worksDebugSdkAssemblies"] = {path.name: sha256(path) for path in
                sorted((artifacts / "consumer-debug/bin/Hexalith.Works.IntegrationTests/debug").glob("Hexalith.EventStore.*.dll"))}
        assembly = host_directory / "apphost.dll"
        summary["host"] = {"source": str(platform / "apphost.cs"), "sourceSha256": sha256(platform / "apphost.cs"),
                           "assembly": str(assembly), "sha256": sha256(assembly), "configuration": "Release"}
        summary["platformAdapterAssemblies"] = {str(path): sha256(path) for path in [
            assembly.parent / "Hexalith.Platform.Composition.dll", assembly.parent / "Hexalith.Platform.Works.Runtime.dll",
            consumer_output / "bin/Hexalith.Works.IntegrationTests/release/Hexalith.Platform.Works.Runtime.dll"]}
        producer_evidence = published_producers(
            consumer_output / "obj/Hexalith.Works.IntegrationTests/project.assets.json", consumer_directory, version)
        summary["publishedProducers"] = producer_evidence
        identity_root = works / "references/Hexalith.Platform/src/Hexalith.Platform.Identity"
        summary["identityProvenance"] = {"scope": "explicit-test-only-source; no published Platform.Identity package",
            "project": str(identity_root / "Hexalith.Platform.Identity.csproj"),
            "projectSha256": sha256(identity_root / "Hexalith.Platform.Identity.csproj"),
            "qualifiedAssemblySha256": sha256(consumer_output / "bin/Hexalith.Works.IntegrationTests/release/Hexalith.Platform.Identity.dll")}
        summary["dependencyModes"] = {"Release": "public NuGet " + version + " consumer graph plus explicitly named test-only Platform.Identity, Platform.Composition, conditional Platform.Works.Runtime and linked Parties authority/query source"}
        if "Debug" in profile["consumerConfigurations"]:
            summary["dependencyModes"]["Debug"] = "sibling source project graph; independently built and hashed"
        for row in summary["rows"].values():
            producer = producer_evidence.get(row["producer"]["package"])
            if producer is None or row["consumerSha256"] is None:
                raise ValueError("A row has an absent published producer or consumer: " + row["title"])
            row["producer"].update(producer)
            if "additionalSeams" in row:
                row["additionalSeams"].update(producer_evidence[row["additionalSeams"]["package"]])
        save()
        if args.runtime_sdk_root is not None:
            summary["runtimeProducerQualification"] = qualify_runtime_source(
                summary["sourceProducers"][runtime_source_key], producer_evidence, tag="v" + version)
        else:
            summary["runtimeProducerQualification"] = require_published_runtime_source(
                summary["sourceProducers"][runtime_source_key], producer_evidence)
        save()
        # These projects run through dotnet run at host startup and are not all consumer references.
        # Prepare their exact owned output graph serially, so a clean checkout never relies
        # on coincidental prior builds or races concurrent SDK/Commons reference-assembly writes.
        runtime_projects = [works / "src/Hexalith.Works/Hexalith.Works.csproj", *[
            runtime_sdk / "src" / name / (name + ".csproj") for name in
            ("Hexalith.EventStore", "Hexalith.EventStore.Operations", "Hexalith.EventStore.Admin.Server.Host")]]
        retained_root = artifacts / "retained-works-source"
        summary["retainedHostSource"] = retained_works_host.prepare(platform / "eng/retained-works-host", works, retained_root)
        runtime_projects += [retained_root / "src/Hexalith.Works.ServiceDefaults/Hexalith.Works.ServiceDefaults.csproj",
                             retained_root / "src/Hexalith.Works.AppHost/Hexalith.Works.AppHost.csproj"]
        runtime_output = artifacts / "runtime"
        summary["proofRuntimeManifest"] = create_proof_runtime_manifest(
            works, consumer_directory, artifacts / "proof-runtime-manifest.json")
        proof_inputs = summary["proofRuntimeManifest"]["document"]
        proof_properties = ["-p:CustomAfterMicrosoftCommonTargets=" + proof_inputs["targetsPath"],
                            "-p:HexalithWorksProofAssembly=" + proof_inputs["assemblyPath"],
                            "-p:PlatformWorksRuntimeRoot=" + str(platform)]
        runtime_properties = ["-p:Version=" + version, "-p:MinVerVersionOverride=" + version,
            "-p:UseHexalithProjectReferences=false", "-p:UseNuGetDeps=true",
            "-p:HexalithEventStoreRoot=" + str(runtime_sdk), "-p:HexalithEventStoreVersion=" + version,
            "-p:HexalithAspireHostingDaprVersion=" + adapter, path_map(runtime_output), *proof_properties]
        retained_properties = ["-p:TargetFramework=net11.0", "-p:TargetFrameworks=net11.0",
                               "-p:ArtifactsPivots=release", "-p:HexalithWorksRetainedQualification=true",
                               "-p:RuntimeFrameworkVersion=" + works_managed_runtime.VERSION]
        summary["retainedHostSource"]["compilationContext"] = {
            "targetFramework": "net11.0", "restoreTargetFrameworks": "net11.0", "artifactsPivots": "release",
            "projectReferenceTargetFramework": "net11.0", "qualificationSelector": "HexalithWorksRetainedQualification=true",
            "aspireAppHostPackageVersion": "from-current-HexalithAspireAppHostSdkVersion-catalog-property", "runtimeFrameworkVersion": works_managed_runtime.VERSION,
            "eventStoreVersion": version, "scope": "immutable historical topology sources rebuilt for current qualification; not original historical binaries"}
        runtime_directories = []
        for index, project in enumerate(runtime_projects):
            # The immutable rollback source is rebuilt only for this qualification's managed-runtime context.
            properties = runtime_properties + (retained_properties if project.is_relative_to(retained_root) else [])
            if "Hexalith.Works.AppHost" in project.stem:
                properties += ["-p:BuildProjectReferences=false"]
            build("runtime-release-prebuild-" + str(index), str(project), "Release", works, runtime_output, extra=properties)
            runtime_directories.append(runtime_output / "bin" / project.stem / "release")
        retained_assembly = runtime_output / "bin/Hexalith.Works.AppHost/release/Hexalith.Works.AppHost.dll"
        summary["retainedHostSource"]["assembly"] = str(retained_assembly)
        summary["retainedHostSource"]["assemblySha256"] = sha256(retained_assembly)
        summary["runtimeDirectories"] = [str(directory) for directory in runtime_directories]
        summary["runtimeArtifacts"] = runtime_artifacts(runtime_directories)
        summary["qualifiedWorksRuntime"] = create_qualified_runtime_manifest(works,
            runtime_output / "bin/Hexalith.Works/release", summary["worksConsumerSource"], artifacts / "qualified-works-runtime.json")
        save()
        if args.prepare_only:
            summary["status"] = "preparation-passed; parity-incomplete"
            return 0
        environment = os.environ.copy()
        environment.pop("GITHUB_TOKEN", None)
        ephemeral_range = host_ephemeral_port_range()
        reserved_ranges = host_reserved_port_ranges()
        control_plane_ports = select_control_plane_ports(ephemeral_range, reserved_ranges)
        summary["controlPlanePorts"] = control_plane_ports
        summary["controlPlanePortSelection"] = {"ephemeralRangePath": "/proc/sys/net/ipv4/ip_local_port_range",
            "excludedEphemeralRange": list(ephemeral_range),
            "reservedRangesPath": "/proc/sys/net/ipv4/ip_local_reserved_ports",
            "excludedReservedRanges": [list(bounds) for bounds in reserved_ranges],
            "excludedDockerBoundaryPorts": [65535], "selected": control_plane_ports,
            "policy": "Distinct dual-stack available ports outside application/reserved ranges; Docker WSL boundary port 65535 excluded"}
        summary["qualifiedToolchain"] = require_toolchain_authority(works_toolchain.qualify(platform,
            os.environ.get("WORKS_PLATFORM_DAPRD", str(Path.home() / ".dapr/bin/daprd"))), platform)
        save()
        isolated_runtime = artifacts / "isolated-daprd"
        summary["isolatedRuntime"] = require_qualified_runtime(isolated_daprd.prepare(isolated_runtime,
            os.environ.get("WORKS_PLATFORM_DAPRD", str(Path.home() / ".dapr/bin/daprd")), control_plane_ports["sentry"]),
            summary["qualifiedToolchain"])
        runtime_environment = {"WORKS_PLATFORM_APPHOST_ASSEMBLY": str(assembly), "WORKS_PLATFORM_APPHOST_SHA256": sha256(assembly),
            "WORKS_PLATFORM_ROOT": str(platform), "WORKS_PLATFORM_WORKS_ROOT": str(works),
            "WORKS_PLATFORM_QUALIFIED_RUNTIME_MANIFEST": summary["qualifiedWorksRuntime"]["path"],
            "WORKS_RETAINED_HOST_ROOT": str(retained_root), "WORKS_RETAINED_HOST_ASSEMBLY": str(retained_assembly),
            "WORKS_RETAINED_HOST_SHA256": sha256(retained_assembly),
            "Platform__Works__SourceRoot": str(works), "Platform__Identity__Enabled": "false",
            "Platform__Works__ProofRuntimeManifest": summary["proofRuntimeManifest"]["path"],
            "CustomAfterMicrosoftCommonTargets": proof_inputs["targetsPath"],
            "HexalithWorksProofAssembly": proof_inputs["assemblyPath"], "PlatformWorksRuntimeRoot": str(platform),
            "Version": version, "MinVerVersionOverride": version,
            "ArtifactsPath": str(runtime_output), "UseArtifactsOutput": "true", "WORKS_PLATFORM_RUNTIME_ARTIFACTS": str(runtime_output),
            "PathMap": str(runtime_output) + "=" + DETERMINISTIC_BUILD_ROOT,
            # Every dependency was built serially above. Parallel dotnet-run resource starts must not
            # rewrite those shared outputs; the final artifact hash checks remain authoritative.
            "BuildProjectReferences": "false",
            "WORKS_PLATFORM_SENTRY_PORT": str(control_plane_ports["sentry"]),
            "WORKS_PLATFORM_PLACEMENT_PORT": str(control_plane_ports["placement"]),
            "WORKS_PLATFORM_SCHEDULER_PORT": str(control_plane_ports["scheduler"]),
            "WORKS_PLATFORM_DAPRD_RUNTIME_PATH": str(isolated_runtime),
            "UseHexalithProjectReferences": "false", "UseNuGetDeps": "true",
            "HexalithEventStoreRoot": str(runtime_sdk), "HexalithEventStoreVersion": version, "HexalithAspireHostingDaprVersion": adapter,
            "Platform__Works__EventStoreSourceRoot": str(runtime_sdk), "WORKS_PLATFORM_SDK_SOURCE_ROOT": str(runtime_sdk),
            "WORKS_PLATFORM_HOST_EVIDENCE": str(artifacts / "host-starts.jsonl"),
            "WORKS_SDK_PROOF_EVIDENCE_PATH": str(artifacts / "persisted-states.jsonl"), "WORKS_APPHOST_TEST_STARTUP_TIMEOUT_SECONDS": "180"}
        environment = {key: value for key, value in environment.items() if not key.upper().startswith("WORKS_REGISTRY_")}
        registry_base = environment | {key: value for key, value in runtime_environment.items() if key not in FIXTURE_SETTINGS}
        environment.update(runtime_environment)
        summary["runtimeEnvironment"] = runtime_environment
        save()
        executable = consumer_output / "bin/Hexalith.Works.IntegrationTests/release/Hexalith.Works.IntegrationTests"
        binary_xml = artifacts / "selected-runtime-binaries.xml"
        run("selected-runtime-binaries", [executable, "-noLogo", "-explicit", "on", "-method",
            "Hexalith.Works.IntegrationTests.WorksPlatformRollbackBinaryTests.ActualSelectedRuntimeBinariesCaptureWithoutMutation",
            "-result-xml", binary_xml], works, environment)
        summary["checks"]["selectedRuntimeBinaries"] = require_passed_tests(binary_xml,
            ["ActualSelectedRuntimeBinariesCaptureWithoutMutation"])
        telemetry_xml = artifacts / "platform-telemetry.xml"
        telemetry_output = artifacts / "telemetry-composition"
        run("platform-telemetry", [executable, "-noLogo", "-explicit", "on", "-method",
            "Hexalith.Works.IntegrationTests.WorksPlatformTelemetryAdmissionTests.ActualPreviewComposesExporterKeysAndRefusesForeignFixtureTelemetry",
            "-result-xml", telemetry_xml], works,
            environment | {"ArtifactsPath": str(telemetry_output), "WORKS_PLATFORM_RUNTIME_ARTIFACTS": str(telemetry_output)})
        summary["checks"]["platformTelemetry"] = require_passed_tests(telemetry_xml,
            ["ActualPreviewComposesExporterKeysAndRefusesForeignFixtureTelemetry"])
        # The archive must actually start before expensive write/snapshot/restore scenarios begin.
        # Its isolated evidence never enters the matrix's actualStarts or rollback phase records.
        preflight_runtime = artifacts / "isolated-daprd-retained-preflight"
        summary["retainedPreflightRuntime"] = require_qualified_runtime(isolated_daprd.prepare(preflight_runtime,
            os.environ.get("WORKS_PLATFORM_DAPRD", str(Path.home() / ".dapr/bin/daprd")), control_plane_ports["sentry"]),
            summary["qualifiedToolchain"])
        preflight_environment = environment | {"WORKS_PLATFORM_HOST_EVIDENCE": str(artifacts / "retained-preflight-starts.jsonl"),
            "WORKS_SDK_PROOF_EVIDENCE_PATH": str(artifacts / "retained-preflight-states.jsonl"),
            "WORKS_PLATFORM_DAPRD_RUNTIME_PATH": str(preflight_runtime)}
        preflight_xml = artifacts / "retained-preflight.xml"
        run("retained-host-preflight", [executable, "-noLogo", "-explicit", "on", "-class",
            "Hexalith.Works.IntegrationTests.WorksPlatformRetainedHostPreflightTests", "-result-xml", preflight_xml], works, preflight_environment)
        summary["checks"]["retainedStartupPreflight"] = require_passed_tests(preflight_xml, ["ArchivedTopologyReachesHealthyReadiness"])
        summary["retainedPreflightStarts"] = verify_host_records(artifacts / "retained-preflight-starts.jsonl", assembly, platform, version,
            runtime_artifacts=summary["runtimeArtifacts"], control_plane_ports=control_plane_ports,
            retained_assembly=retained_assembly, retained_preflight=True, managed_inventory=summary["managedRuntimeInventory"], proof_manifest=summary["proofRuntimeManifest"])
        summary["retainedPreflightRuntimeEvidence"] = isolated_daprd.verify(preflight_runtime,
            summary["retainedPreflightRuntime"], summary["retainedPreflightStarts"])
        save()
        registry_starts = run_registry(build, run, platform, artifacts, executable, runtime_sdk, version, adapter,
                                       registry_base, assembly, host_runtime, summary, registry_inputs)
        summary["registryStarts"] = registry_starts
        xml = artifacts / "platform-recovery-fixtures.xml"
        run("platform-recovery", [executable, "-noLogo", "-explicit", "on", "-class", REGISTRY_CLASS,
            "-method-", REGISTRY_CLASS + "." + REGISTRY_METHOD, "-result-xml", xml], works, environment)
        summary["checks"]["liveRecoveryFixtures"] = require_passed_tests(xml,
            ["SuccessfulCallbacksRegisterSdkReminderAndProcessWithoutPeriodicRecovery", "SdkRemindersAndCascadeConvergeThroughPersistedReceiptsAcrossRestart"])
        historical_xml = artifacts / "platform-historical.xml"
        run("platform-historical", [executable, "-noLogo", "-explicit", "on", "-method", "Hexalith.Works.IntegrationTests.WorksPlatformHistoricalPipelineSmokeTests.PlatformLifecycleTreeClaimFilteringAndSecuritySurviveRestart", "-result-xml", historical_xml], works, environment)
        summary["checks"]["liveHistorical"] = require_passed_tests(historical_xml, ["PlatformLifecycleTreeClaimFilteringAndSecuritySurviveRestart"])
        ha_xml = artifacts / "platform-ha.xml"
        run("platform-ha", [executable, "-noLogo", "-explicit", "on", "-method", "Hexalith.Works.IntegrationTests.WorksPlatformHaPipelineSmokeTests.TwoWorksHostsRecoverLostFiringAfterPrimaryStopsWithoutDuplicateEffect", "-result-xml", ha_xml], works, environment)
        summary["checks"]["liveHa"] = require_passed_tests(ha_xml, ["TwoWorksHostsRecoverLostFiringAfterPrimaryStopsWithoutDuplicateEffect"])
        mtls_xml = artifacts / "platform-mtls.xml"
        run("platform-mtls", [executable, "-noLogo", "-explicit", "on", "-class", "Hexalith.Works.IntegrationTests.WorksMtlsAuthorizationSmokeTests", "-result-xml", mtls_xml], works, environment)
        summary["checks"]["liveMtls"] = require_passed_tests(mtls_xml, ["Mtls_allows_event_store_and_denies_an_unauthorized_caller_at_works_process"])
        # The focused eleven-source rebuild is the exact fact that failed on public 3.124.0; R4 binds its outcome.
        projection_xml = artifacts / "platform-projection.xml"
        run("platform-projection", [executable, "-noLogo", "-explicit", "on", "-method", "Hexalith.Works.IntegrationTests.WorksPlatformProjectionPipelineSmokeTests.ActualPlatformSharedRebuildAndConcurrentCatchUpPreserveCompleteFamily", "-result-xml", projection_xml], works, environment)
        summary["checks"]["liveProjection"] = require_passed_tests(projection_xml, ["ActualPlatformSharedRebuildAndConcurrentCatchUpPreserveCompleteFamily"])
        summary["actualStarts"] = verify_host_records(artifacts / "host-starts.jsonl", assembly, platform, version,
            runtime_artifacts=summary["runtimeArtifacts"], host_runtime=host_runtime,
            composition_literals=platform_composition_literals(platform / "src/Hexalith.Platform.Composition/WorksPreviewModel.cs"),
            control_plane_ports=control_plane_ports, retained_assembly=retained_assembly, managed_inventory=summary["managedRuntimeInventory"], proof_manifest=summary["proofRuntimeManifest"])
        summary["isolatedRuntimeEvidence"] = isolated_daprd.verify(isolated_runtime, summary["isolatedRuntime"],
            registry_starts + summary["actualStarts"])
        for key, row in summary["rows"].items():
            row["targetCommands"] = target_commands(summary["commands"], row=key)
        require_unchanged_inputs(summary, works, platform, snapshot_manifest, ephemeral_range, reserved_ranges)
        summary["rollback"] = bind_persisted_outcomes(artifacts / "persisted-states.jsonl", summary["rows"], summary["actualStarts"])
        summary["status"] = "passed-disposable-synthetic-parity-and-rollback"
        return 0
    except RECORDED_FAILURES as error:
        summary["failure"] = failure_text(error)
        print(summary["failure"], flush=True)
        return 1
    finally:
        save()
        print("Evidence: " + str(artifacts / "ledger.json"), flush=True)


def registry_access_only():
    """Distinct, protected entry. No parity options, build hooks or harness."""
    inputs = dict(os.environ)
    try:
        # Even helpers that inherit the environment must never see the private leaf.
        reject_registry_overrides(inputs)
        if sys.argv[1:] != ["--registry-access-only"]:
            raise ValueError
        platform = Path(__file__).resolve().parents[1]
        registry_environment({}, platform, platform / works_host_snapshot.WORKS_OWNER, platform, inputs)
        os.environ.clear()
        os.environ.update(PATH="/usr/bin:/bin", LC_ALL="C", GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0")
        from works_host_access import exercise
        exercise(platform, inputs)
        print("Registry caller reports ready for review. Qualification withheld.")
        return 0
    except (Exception, KeyboardInterrupt, SystemExit):
        print("Registry access refused. Withhold handoff and verify independent cleanup.")
        return 1
    finally:
        os.environ.clear()
        os.environ.update(inputs)


def main():
    if "--registry-access-only" in sys.argv[1:]:
        return registry_access_only()
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--works-root", type=Path, default=Path(__file__).resolve().parents[2] / "works")
    parser.add_argument("--artifacts-path", type=Path)
    parser.add_argument("--runtime-sdk-root", type=Path, help="Explicit producer source directory; independently qualified against official commit trees and exact Git blobs")
    parser.add_argument("--platform-source-binding", type=Path, help="Explicit adjacent manifest for this run-owned immutable Platform export; exact export and current canonical bytes must remain equal")
    parser.add_argument("--prepare-only", action="store_true", help="Run build/profile checks only; never accepts parity")
    parser.add_argument("--registry-access-only", action="store_true", help="Protected two-start caller check only")
    parser.add_argument("--registry-access", action="store_true", help="Check Registry caller prerequisites without launch")
    parser.add_argument("--profile", choices=("full", "ci"), default="full", help="full: source Debug plus package Release; ci: package Release only; both require every live proof and complete rollback")
    args = parser.parse_args()
    if args.registry_access:
        return check_registry_access(args)
    return run_verification(args)


if __name__ == "__main__":
    raise SystemExit(main())
