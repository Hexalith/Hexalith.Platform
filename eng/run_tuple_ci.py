"""Build and test one recorded Platform tuple in package-only GitHub CI; never grant candidate acceptance."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import datetime
import platform
import signal
import threading
import xml.etree.ElementTree as ET
import zipfile

from current_catalog_view import verify_unified_catalog
from prepare_builds_artifacts import source_state
from builds_tuple import TOOL_PACKAGE, load_binding, resolve_builds_root, tool_framework, validate_owner_pins, verify_catalog
from builds_tool_lock import load_lock, locked_entry, require_locked

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_TOTALS = {"current": 488, "base": 29, "extensions": 27}
_REAL_SUBPROCESS_RUN = subprocess.run
_SOURCE_BUILD_SELECTORS = (
    "PlatformCompleteEnvironmentTests",
    "PlatformAppModelTests.ActualDaprCliListenersAndTokensRemainServerScopedAsync",
    "PlatformAppModelTests.GraphHasSevenDeclaredServersAndNoOptionalOrLegacyHosts",
    "PlatformCurrentOwnerHandoffTests.CurrentSignedHostAndToolingPairCannotBeCrossed",
)
_HEAVY_SELECTOR_WEIGHTS = (
    ("PlatformCurrentOwnerPackageTests", 100),
    ("PlatformCompleteEnvironmentTests", 95),
    ("PlatformPartiesCatalogHandoffTests", 90),
    ("PlatformCurrentOwnerHandoffTests.PublishedCurrentValidation", 85),
    ("PlatformCurrentPackageArtifactTests", 80),
    ("PlatformCurrentOwnerPreparationTests", 75),
    ("PlatformMemoriesContainerTransportTests", 70),
    ("PlatformPartiesPackageEntryTests", 65),
    ("PlatformAppModelTests.ActualDaprCliListeners", 60),
    ("PlatformCurrentPackageEntryTests", 55),
    ("PlatformCurrentOwnerHandoffTests.CurrentSignedHost", 50),
)


def _group_uses_shared_source_build(group):
    return any(token in selector for selector in group["selectors"] for token in _SOURCE_BUILD_SELECTORS)


def _group_priority(group):
    for token, weight in _HEAVY_SELECTOR_WEIGHTS:
        if any(token in selector for selector in group["selectors"]):
            return weight
    return group["requiredCount"]


def _worker_count(total):
    if total <= 1 or subprocess.run is not _REAL_SUBPROCESS_RUN:
        return 1
    return min(total, max(1, min(4, os.cpu_count() or 4)))


def suite_controls(suite):
    """Return suite-specific pre-restore verification commands."""
    if suite not in REQUIRED_TOTALS:
        raise ValueError("Unknown tuple CI suite: " + str(suite))
    if suite == "current":
        return (
            ("historical-security-package-controls", [sys.executable, "-B", "eng/test_historical_security_packages.py"]),
            ("gitlink-catalog-view-controls", [sys.executable, "-B", "eng/test_current_catalog_view.py", "UnifiedGitlinkCatalogTests"]),
            ("test-environment-contract-mirror-controls", [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests/contracts", "-p", "test_*.py", "-v"]),
        )
    return ()


def collector_for(group, suite):
    """Every remaining control executes on the candidate's current collector."""
    if suite not in ("current", "base", "extensions") or group.get("collector") != "current":
        raise ValueError("Every candidate profile requires its explicit current collector context.")
    return "current"


def require_collector_framework(document, expected):
    """Refuse a mixed or changed target before any collector may execute tests."""
    if expected != "net11.0" or set(document["project"]["frameworks"]) != {expected}:
        raise ValueError("Collector assets differ from their exact recorded target framework.")


def require_collector_execution(counts, expected):
    """The executed assembly and actual runtime must match the selected collector."""
    import re
    framework = ".NETCoreApp,Version=v" + expected.removeprefix("net")
    runtime = re.search(r"(?:^|\s)\.NET ([0-9]+)\.[0-9]+\.[0-9]+(?:\s|$)", counts.get("environment", ""))
    if counts.get("target-framework") != framework or runtime is None \
            or runtime.group(1) != expected.removeprefix("net").split(".")[0]:
        raise ValueError("Executed tests do not match their collector target and actual managed runtime.")


def require_collector_source(root, source):
    """A receipt cannot substitute for the actual unchanged source and direct checkouts."""
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    status = subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=normal"], cwd=root, text=True)
    if revision != source or status.strip():
        raise ValueError("Collector source identity or clean recorded owner checkouts changed.")


def tuple_runtime_context(binding, source, suite, profile_sha256):
    """Select the pinned generation's NET11 runtime; old package data grants no execution authority."""
    version = binding["version"]
    if suite not in ("current", "base", "extensions") or tool_framework(version) != "net11.0":
        raise ValueError("Current runtime qualification requires the pinned NET11 Builds generation.")
    return {"purpose": "current-net11-with-catalog-sdk", "targetFramework": "net11.0",
            "toolVersion": version, "buildsSource": source, "profileSha256": profile_sha256,
            "nativeAcceptance": False}


def validate_profile(profile):
    groups = profile.get("groups")
    if not isinstance(groups, list) or not groups:
        raise ValueError("Required profile has no groups.")
    for group in groups:
        if type(group.get("requiredCount")) is not int or group["requiredCount"] <= 0:
            raise ValueError("Each group requires a positive integer test count.")
        if group.get("filter") not in ["-class", "-method"] or not isinstance(group.get("selectors"), list) or not group["selectors"]:
            raise ValueError("Each group requires an explicit filter and nonempty selectors.")
        if any(not isinstance(name, str) or not name.strip() or name.startswith("-") for name in group["selectors"]):
            raise ValueError("Invalid test selector.")
    return sum(group["requiredCount"] for group in groups)


COMPOSITION_TEST_DEPENDENCIES = (
    "Hexalith.EventStore.Contracts.dll",
    "Hexalith.EventStore.ServiceDefaults.dll",
    "Hexalith.EventStore.Client.dll",
    "Hexalith.EventStore.DomainService.dll",
    "Hexalith.Tenants.Contracts.dll",
)


ATTEMPT_STORE_TEST_DEPENDENCIES = (
    "Hexalith.Platform.AttemptStore.dll",
    "Hexalith.Builds.Tooling.dll",
)


def _snapshot_test_outputs(assembly, dependencies):
    """Observe actual test/output files and host context without granting cohort admission."""
    assembly = Path(assembly).resolve(strict=True)

    def identity(path):
        path = path.resolve(strict=True)
        return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

    return {
        "os": platform.system(),
        "architecture": platform.machine(),
        "testAssembly": identity(assembly),
        "dependencies": {name: identity(assembly.parent / name) for name in dependencies},
    }


def snapshot_composition_test_outputs(assembly):
    return _snapshot_test_outputs(assembly, COMPOSITION_TEST_DEPENDENCIES)


def snapshot_attempt_store_test_outputs(assembly):
    return _snapshot_test_outputs(assembly, ATTEMPT_STORE_TEST_DEPENDENCIES)


def _verify_test_outputs_unchanged(record, snapshot, label):
    """Retain the final observation and refuse changed/missing outputs or host context."""
    record["afterCapturedUtc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    record["after"] = None
    record["unchanged"] = False
    record.pop("afterError", None)
    try:
        record["after"] = snapshot(record["before"]["testAssembly"]["path"])
    except Exception as error:
        record["afterError"] = str(error)
        raise
    record["unchanged"] = record["before"] == record["after"]
    if not record["unchanged"]:
        raise ValueError(label + " test outputs or platform context changed during required tests.")


def verify_composition_test_outputs_unchanged(record):
    _verify_test_outputs_unchanged(record, snapshot_composition_test_outputs, "Composition")


def verify_attempt_store_test_outputs_unchanged(record):
    _verify_test_outputs_unchanged(record, snapshot_attempt_store_test_outputs, "AttemptStore")


ATTEMPT_STORE_ARTIFACT_MEMBERS = (("Hexalith.Builds.Tooling.dll", "Hexalith.Builds.Tooling.dll"),)
BUILDS_ARTIFACT_MEMBERS = (*ATTEMPT_STORE_ARTIFACT_MEMBERS,
    ("Hexalith.Builds.Module.EventStoreHost.dll", "g4-host/bin/EventStoreHost/Hexalith.Builds.Module.EventStoreHost.dll"))


def builds_artifact_identities(receipt, lock, builds_source, collectors, identities=None, *, members=BUILDS_ARTIFACT_MEMBERS):
    """AR-12: expected = per-file SHA-256 of the lock-verified archive; loaded = the built outputs.

    Records both identities for each collector, then refuses any difference.
    """
    identities = {} if identities is None else identities
    if receipt.get("toolLock") != lock or receipt.get("buildsRevision") != builds_source:
        raise ValueError("The artifact receipt differs from the locked tool and recorded Builds gitlink.")
    for name, collector in collectors.items():
        selected_tool = Path(collector["toolRoot"])
        for filename, member in members:
            output = Path(collector["assembly"]).parent / filename
            loaded = hashlib.sha256(output.read_bytes()).hexdigest()
            if loaded != hashlib.sha256((selected_tool / member).read_bytes()).hexdigest():
                raise ValueError("Collector output differs from its authenticated published artifact: " + filename)
            expected = receipt["files"].get(receipt["toolPrefix"] + member)
            identities.setdefault(name, {})[filename] = {"archiveMember": receipt["toolPrefix"] + member,
                "expectedSha256": expected, "loadedPath": str(output), "loadedSha256": loaded}
            if loaded != expected:
                raise ValueError("Collector output differs from its lock-verified archive member: " + filename)
    return identities


def verify_collecting_cohort(assets, cohort):
    """Require the actual public package graph, including every collected Memories body."""
    packages = {"Hexalith.EventStore.DomainService": cohort["HexalithEventStoreVersion"],
                "Hexalith.Tenants.Contracts": cohort["HexalithTenantsVersion"],
                "Hexalith.Tenants.Server": cohort["HexalithTenantsVersion"],
                "Hexalith.Memories.Contracts": cohort["HexalithMemoriesVersion"],
                "Hexalith.Memories.EventStore": cohort["HexalithMemoriesVersion"],
                "Hexalith.Memories.EventStoreExtensions": cohort["HexalithMemoriesVersion"],
                "Hexalith.Parties.Contracts": cohort["HexalithPartiesVersion"],
                "Hexalith.Parties.EventStoreExtensions": cohort["HexalithPartiesVersion"],
                "Hexalith.McpCli.Abstractions": cohort["HexalithMcpCliVersion"]}
    libraries = assets["libraries"]
    for name, version in packages.items():
        identities = [key for key in libraries if key.startswith(name + "/")]
        if identities != [name + "/" + version] or libraries[identities[0]].get("type") != "package":
            raise ValueError("The collecting graph differs from its exact public cohort: " + name)
    sdk_packages = {name: item for name, item in libraries.items() if name.startswith("Hexalith.EventStore.")}
    if any(name.rpartition("/")[2] != cohort["HexalithEventStoreVersion"] or item.get("type") != "package"
           for name, item in sdk_packages.items()):
        raise ValueError("Every restored EventStore package must match the exact collecting cohort.")
    return {"packages": packages, "eventStorePackages": sorted(sdk_packages), "scope": "Catalog package graph for this collector",
            "candidateAcceptance": False, "runtimeAcceptance": False}


def verify_test_sdk(assembly, version, memories_version=None):
    """Require real package dependencies for the selected isolated test build before invoking any cases."""
    if version is None:
        return
    dependencies = json.loads(Path(assembly).with_suffix(".deps.json").read_bytes())["libraries"]
    for name in COMPOSITION_TEST_DEPENDENCIES:
        if not name.startswith("Hexalith.EventStore."):
            continue
        identity = name.removesuffix(".dll") + "/" + version
        if dependencies.get(identity, {}).get("type") != "package":
            raise ValueError("The actual test binary does not resolve the selected SDK package: " + identity)
    if memories_version is not None:
        for name in ("Contracts", "EventStore", "EventStoreExtensions"):
            identity = "Hexalith.Memories." + name + "/" + memories_version
            if dependencies.get(identity, {}).get("type") != "package":
                raise ValueError("The actual test binary does not resolve the selected collection companion: " + identity)


def _subprocess_environment(name, environment=None, *, metadata_token=None):
    """Keep the job token out of ordinary commands, including explicit environments."""
    child = dict(os.environ if environment is None else environment)
    child.pop("GH_TOKEN", None)
    if name == "published-artifacts" and metadata_token is not None:
        child["GH_TOKEN"] = metadata_token
    if name.startswith("graph-"):
        child.setdefault("DOTNET_CLI_USE_MSBUILD_SERVER", "0")
    return child


def main():
    metadata_token = os.environ.pop("GH_TOKEN", None)
    try:
        _run_tuple_ci(metadata_token)
    finally:
        if metadata_token is not None:
            os.environ["GH_TOKEN"] = metadata_token


def _run_tuple_ci(metadata_token):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--evidence-prefix", type=Path)
    parser.add_argument("--artifacts", type=Path)
    parser.add_argument("--tool-dir", type=Path)
    parser.add_argument("--audit-only", action="store_true")
    parser.add_argument("--suite", choices=["extensions", "base", "current", "registry"])
    parser.add_argument("--suites", nargs="+", choices=["current", "base", "extensions"])
    args = parser.parse_args()
    if bool(args.suite) == bool(args.suites):
        raise ValueError("Specify either --suite with --evidence, or --suites with --evidence-prefix.")
    if args.suite == "registry":
        # Separate, explicitly requested engineering check. No published tuple result.
        if args.audit_only or args.artifacts or args.evidence is None:
            raise ValueError("Registry requires the complete isolated rehearsal.")
        from rehearse_works_registry_packages import selection
        subprocess.run([sys.executable, "-B", ROOT / "eng/rehearse_works_registry_packages.py",
                        "--works-root", os.environ["WORKS_ROOT"], "--eventstore-root", os.environ["EVENTSTORE_ROOT"],
                        "--output", args.evidence.resolve()], cwd=ROOT, check=True)
        report = json.loads((args.evidence / "report.json").read_bytes())
        selection(report)
        if report["result"] != "passed":
            raise ValueError("Missing Registry package rehearsal.")
        return

    profile_paths = {"extensions": "eng/tuple-ci-extension-suites.json", "base": "eng/tuple-ci-base-suites.json",
                     "current": "eng/tuple-ci-current-suites.json"}
    if args.suite is not None:
        if args.evidence is None or args.evidence_prefix is not None:
            raise ValueError("--suite requires --evidence.")
        selected_suites = [args.suite]
        evidence_dirs = {args.suite: args.evidence.resolve()}
    else:
        if args.evidence_prefix is None or args.evidence is not None:
            raise ValueError("--suites requires --evidence-prefix.")
        if len(set(args.suites)) != len(args.suites):
            raise ValueError("Duplicate suite names in --suites.")
        selected_suites = list(args.suites)
        prefix = args.evidence_prefix.resolve()
        evidence_dirs = {suite: Path(str(prefix) + "-" + suite) for suite in selected_suites}

    for suite_dir in evidence_dirs.values():
        if suite_dir.exists():
            raise ValueError("Choose a new evidence directory.")
    for suite_dir in evidence_dirs.values():
        suite_dir.mkdir(parents=True)

    primary_suite = selected_suites[0]
    evidence = evidence_dirs[primary_suite]
    results = {
        suite: {"kind": "tuple-ci-preflight", "candidateAcceptance": False, "status": "running", "tests": [], "commands": [], "suite": suite}
        for suite in selected_suites
    }
    result = results[primary_suite]
    state_lock = threading.Lock()

    def checkpoint(target_suite=None):
        with state_lock:
            targets = [target_suite] if target_suite is not None else selected_suites
            for suite_name in targets:
                (evidence_dirs[suite_name] / "tuple-ci-result.json").write_text(json.dumps(results[suite_name], indent=2) + "\n")

    def interrupted(signum, _frame):
        for suite_name in selected_suites:
            results[suite_name]["status"] = "cancelled"
            results[suite_name]["blocker"] = "CI command interrupted by signal " + str(signum)
        checkpoint()
        raise SystemExit(128 + signum)

    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGINT, interrupted)

    def run(name, argv, *, cwd=ROOT, environment=None, target_suite=None, record_shared=True, save_checkpoint=True):
        suite_key = primary_suite if target_suite is None else target_suite
        out_dir = evidence_dirs[suite_key]
        command = {"name": name, "argv": argv, "cwd": str(cwd), "exitCode": None, "startedUtc": datetime.datetime.now(datetime.timezone.utc).isoformat(), "timeoutSeconds": 1200}
        if environment is not None:
            command["managedRuntimeRollForward"] = environment.get("DOTNET_ROLL_FORWARD")
        with state_lock:
            if target_suite is None and record_shared:
                for suite_name in selected_suites:
                    results[suite_name]["commands"].append(command)
            else:
                results[suite_key]["commands"].append(command)
        checkpoint_target = suite_key if target_suite is not None or not record_shared else primary_suite
        if save_checkpoint:
            checkpoint(checkpoint_target)
        try:
            with (out_dir / (name + ".stdout")).open("w") as stdout, (out_dir / (name + ".stderr")).open("w") as stderr:
                child_environment = _subprocess_environment(name, environment, metadata_token=metadata_token)
                completed = subprocess.run(argv, cwd=cwd, env=child_environment, stdout=stdout, stderr=stderr, text=True, timeout=1200)
        except subprocess.TimeoutExpired:
            command["timedOut"] = True
            checkpoint(None if (target_suite is None and record_shared) else suite_key)
            raise RuntimeError(name + " timed out; streamed output and start metadata are retained.")
        command["exitCode"] = completed.returncode
        command["finishedUtc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        if save_checkpoint:
            checkpoint(checkpoint_target)
        if completed.returncode:
            raise RuntimeError(name + " failed; retained command output is authoritative.")
        return (out_dir / (name + ".stdout")).read_text()

    def set_shared(key, value):
        for suite_name in selected_suites:
            results[suite_name][key] = copy.deepcopy(value)

    try:
        revision = run("revision", ["git", "rev-parse", "HEAD"]).strip()
        set_shared("platformRevision", revision)
        platform_source_state = source_state()
        set_shared("platformSourceState", platform_source_state)
        set_shared("python", sys.version)
        set_shared("platform", platform.platform())
        set_shared("runner", {name: os.environ.get(name) for name in ["RUNNER_OS", "RUNNER_ARCH", "ImageOS", "ImageVersion", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT"]})
        run("dotnet-info", ["dotnet", "--info"])
        binding = load_binding()
        set_shared("tupleBinding", binding)
        version = binding["version"]
        validate_owner_pins(binding, ROOT)
        lock = locked_entry(load_lock(), version)
        set_shared("toolLock", lock)
        builds_source = run("builds-pin", ["git", "rev-parse", "HEAD:references/Hexalith.Builds"]).strip()
        if not args.audit_only and platform_source_state["dirty"]:
            raise ValueError("CI requires clean recorded Platform source with the exact approved Builds pin.")
        runtime_contexts = {}
        if not args.audit_only:
            for suite_name in selected_suites:
                ctx = tuple_runtime_context(binding, builds_source, suite_name, hashlib.sha256((ROOT / profile_paths[suite_name]).read_bytes()).hexdigest())
                runtime_contexts[suite_name] = ctx
                results[suite_name]["runtimeBuildContext"] = ctx
            run("runtime-context-controls", [sys.executable, "-B", "eng/test_tuple_runtime_context.py"])
            run("collector-context-controls", [sys.executable, "-B", "eng/test_tuple_collectors.py"])
        runtime_context = runtime_contexts.get(primary_suite)
        builds_root = resolve_builds_root(ROOT)
        # The catalog comes from the gitlink blob; the checkout must hold those exact bytes.
        catalog, catalog_body, catalog_identity = verify_catalog(builds_source, builds_root)
        set_shared("buildsCatalog", catalog_identity)
        unified_view = verify_unified_catalog(catalog_body, catalog_identity["sha256"])
        set_shared("extensionCatalogView", unified_view)
        collecting_cohort = unified_view["properties"]
        set_shared("eventStoreSdk", collecting_cohort["HexalithEventStoreVersion"])
        for suite_dir in evidence_dirs.values():
            (suite_dir / "authenticated-catalog.props").write_bytes(catalog_body)
        profiles = {}
        required_totals = {}
        for suite_name in selected_suites:
            profile = json.loads((ROOT / profile_paths[suite_name]).read_bytes())
            required_total = validate_profile(profile)
            selected_collectors = {collector_for(group, suite_name) for group in profile["groups"]}
            if required_total != REQUIRED_TOTALS[suite_name]:
                raise ValueError("The candidate suite differs from its measured required inventory.")
            # Profiles carry measured positive per-group counts; all execute on this candidate.
            if selected_collectors != {"current"}:
                raise ValueError("Candidate inventories cannot select an alternate collector.")
            profiles[suite_name] = profile
            required_totals[suite_name] = required_total
        if not args.audit_only:
            if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("CI") != "true":
                raise ValueError("Release execution belongs to GitHub CI; local use supports --audit-only.")
            if os.environ.get("PLATFORM_CANDIDATE_SHA") != revision:
                raise ValueError("The full selected candidate SHA must equal the actual checkout.")
            if platform_source_state["dirty"]:
                raise ValueError("Tracked source is dirty.")
        if args.artifacts:
            receipt_path = args.artifacts.resolve() / "artifact-identity.json"
            identity = json.loads(receipt_path.read_bytes())
            tool = args.artifacts.resolve() / ("published/tools/" + tool_framework(version) + "/any")
            if Path(identity["toolRoot"]).resolve() != tool or identity["version"] != version or identity["buildsRevision"] != builds_source \
                    or identity.get("tupleBinding") != binding or identity.get("toolLock") != lock:
                raise ValueError("Artifact receipt names another tool root or tuple.")
            archive = args.artifacts.resolve() / (TOOL_PACKAGE.lower() + "." + version + ".nupkg")
            require_locked(lock, archive.read_bytes())
            # Local graph diagnostics can reuse an already verified archive, but recheck every extracted byte.
            with zipfile.ZipFile(archive) as package:
                for name in package.namelist():
                    if not name.endswith("/") and (args.artifacts / "published" / name).read_bytes() != package.read(name):
                        raise ValueError("Extracted artifact changed: " + name)
            if not args.audit_only:
                raise ValueError("CI must prepare fresh signed artifacts instead of reusing a caller receipt.")
        else:
            tool_output = args.tool_dir.resolve() if args.tool_dir is not None else (evidence / "builds")
            receipt_path = tool_output / "artifact-identity.json"
            tool = Path(run("published-artifacts", [sys.executable, str(ROOT / "eng/prepare_builds_artifacts.py"), "--output", str(tool_output), "--require-recorded"]).strip())
            # Retain lightweight provenance receipts inside every suite directory without duplicating the 174 MB extracted binaries.
            for suite_name, suite_dir in evidence_dirs.items():
                builds_receipt_dir = suite_dir / "builds"
                if builds_receipt_dir.resolve() == tool_output.resolve():
                    continue
                builds_receipt_dir.mkdir(parents=True, exist_ok=True)
                for filename in ("artifact-identity.json", "signature.stdout", "signature.stderr"):
                    source_file = tool_output / filename
                    if source_file.is_file():
                        shutil.copyfile(source_file, builds_receipt_dir / filename)
        set_shared("toolRoot", str(tool))
        properties = ["-p:Configuration=Release", "-p:UseHexalithProjectReferences=false",
                      "-p:HexalithBuildsRoot=" + str(builds_root), "-p:HexalithBuildsPublishedToolRoot=" + str(tool)]
        set_shared("collectingPackageSelection", {"properties": collecting_cohort, "scope": "Authenticated Builds catalog",
                                                  "candidateAcceptance": False, "runtimeAcceptance": False})
        projects = [ROOT / x.attrib["Path"] for x in ET.parse(ROOT / "Hexalith.Platform.slnx").iter("Project")]
        seen = {project.resolve() for project in projects}
        evaluated_cursor = 0
        while evaluated_cursor < len(projects):
            batch = list(enumerate(projects[evaluated_cursor:], start=evaluated_cursor))
            evaluated_cursor = len(projects)
            workers = _worker_count(len(batch))
            if workers == 1:
                batch_results = [(number, json.loads(run("graph-" + str(number), ["dotnet", "msbuild", str(project), "-nologo", *properties, "-getItem:ProjectReference,Reference"], save_checkpoint=False)))
                                 for number, project in batch]
            else:
                def eval_project(item):
                    number, project = item
                    return number, json.loads(run("graph-" + str(number), ["dotnet", "msbuild", str(project), "-nologo", *properties, "-getItem:ProjectReference,Reference"], save_checkpoint=False))

                with ThreadPoolExecutor(max_workers=workers) as pool:
                    batch_results = sorted(pool.map(eval_project, batch), key=lambda pair: pair[0])
            for _, evaluated in batch_results:
                for reference in evaluated["Items"]["ProjectReference"]:
                    if not Path(reference["FullPath"]).resolve().is_relative_to(ROOT):
                        raise ValueError("Foreign project reference: " + reference["FullPath"])
                    child = Path(reference["FullPath"]).resolve()
                    if child not in seen:
                        seen.add(child)
                        projects.append(child)
                for reference in evaluated["Items"]["Reference"]:
                    if reference["Identity"].startswith("Hexalith.Builds.") and not Path(reference["HintPath"]).resolve().is_relative_to(tool):
                        raise ValueError("Builds assembly lies outside verified published closure.")
        if args.audit_only:
            set_shared("projectGraphPaths", [str(x.relative_to(ROOT)) for x in projects])
            set_shared("status", "graph-verified")
            return
        checkpoint(primary_suite)
        run("tuple-binding-controls", [sys.executable, "-B", "eng/test_builds_tuple.py"])
        seen_controls = set()
        for suite_name in selected_suites:
            for control_name, control_argv in suite_controls(suite_name):
                if control_name not in seen_controls:
                    seen_controls.add(control_name)
                    run(control_name, control_argv)
        run("composition-output-identity-controls", [sys.executable, "-B", "eng/test_tuple_output_identity.py"])
        run("binding-regressions", [sys.executable, "-B", "eng/test_host_builds_resolution.py"])
        file_catalog = evidence / "authenticated-catalog.props"
        file_catalog_sha256 = catalog_identity["sha256"]
        file_catalog_binding = ROOT / "eng/builds-tuple.json"
        run("file-host-pin-controls", [sys.executable, "-B", "eng/test_verify_platform_pins.py"])
        run("pin-alignment", [sys.executable, "eng/verify-platform-pins.py", "--catalog", str(file_catalog),
            "--catalog-sha256", file_catalog_sha256, "--producer-binding", str(file_catalog_binding)])
        run("collector-package-cohort-controls", [sys.executable, "-B", "eng/test_tuple_collection_graph.py",
            "--catalog", str(file_catalog), "--catalog-sha256", file_catalog_sha256,
            "--producer-binding", str(file_catalog_binding), "--evidence", str(evidence / "collector-package-cohort")])
        run("restore", ["dotnet", "restore", "Hexalith.Platform.slnx", *properties])
        if collecting_cohort is not None:
            collecting_assets = ROOT / "tests/Hexalith.Platform.Composition.Tests/obj/project.assets.json"
            set_shared("collectingPackageCohort", verify_collecting_cohort(json.loads(collecting_assets.read_bytes()), collecting_cohort))
        run("source-sdk-propagation-controls", [sys.executable, "-B", "eng/test_source_sdk_propagation.py", "--evidence", str(evidence / "source-sdk-metadata"), "--published-tool-root", str(tool)])
        assets = evidence / "assets"
        assets.mkdir()
        for number, project in enumerate(projects):
            path = project.parent / "obj/project.assets.json"
            payload = path.read_bytes()
            document = json.loads(payload)
            if runtime_context is not None and set(document["project"]["frameworks"]) != {runtime_context["targetFramework"]}:
                raise ValueError("Restored graph does not match the exact current runtime context.")
            for name, library in document["libraries"].items():
                if library["type"] == "project":
                    source = (project.parent / library["msbuildProject"]).resolve()
                    if source not in seen or not source.is_relative_to(ROOT):
                        raise ValueError("Restored foreign/unevaluated source fallback: " + name)
            (assets / (str(number) + ".project.assets.json")).write_bytes(payload)
        run("build", ["dotnet", "build", "Hexalith.Platform.slnx", "--no-restore", "-c", "Release", *properties])
        for suite_name in selected_suites:
            results[suite_name]["requiredProfile"] = profiles[suite_name]
        composition_project = ROOT / "tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj"
        attempt_store_project = ROOT / "tests/Hexalith.Platform.AttemptStore.Tests/Hexalith.Platform.AttemptStore.Tests.csproj"
        if composition_project not in projects:
            raise ValueError("Composition test outputs are absent from the owner solution.")

        def measure_collector(name, root, project, selected_properties, selected_tool, selected_binding, expected_framework, source):
            measured = json.loads(run(name + "-test-path", ["dotnet", "msbuild", str(project), "-nologo",
                *selected_properties, "-getProperty:TargetPath,TargetFramework,ProjectAssetsFile"], cwd=root))["Properties"]
            framework = measured["TargetFramework"]
            if framework not in ("net10.0", "net11.0") or expected_framework is not None and framework != expected_framework:
                raise ValueError("The actual collector target differs from its selected runtime context.")
            assembly = Path(measured["TargetPath"]).resolve(strict=True)
            asset_path = Path(measured["ProjectAssetsFile"]).resolve(strict=True)
            require_collector_framework(json.loads(asset_path.read_bytes()), framework)
            if project == composition_project:
                verify_test_sdk(assembly, result["eventStoreSdk"],
                    collecting_cohort["HexalithMemoriesVersion"] if name == "current" and collecting_cohort is not None else None)
            return {"source": source, "root": str(root), "project": str(project), "assembly": str(assembly),
                "properties": selected_properties, "targetFramework": framework, "toolRoot": str(selected_tool),
                "toolVersion": selected_binding["version"],
                "buildsSource": builds_source, "tupleBinding": selected_binding,
                "packageAssets": str(asset_path), "packageAssetsSha256": hashlib.sha256(asset_path.read_bytes()).hexdigest(),
                "nativeAcceptance": False}

        collectors = {"current": measure_collector("current", ROOT, composition_project, properties, tool, binding,
            runtime_context["targetFramework"] if runtime_context else None, revision)}
        set_shared("collectors", collectors)
        snapshots = []
        comp_record = {"beforeCapturedUtc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                       "before": snapshot_composition_test_outputs(collectors["current"]["assembly"])}
        for suite_name in selected_suites:
            results[suite_name]["compositionTestOutputs"] = comp_record
        snapshots.append((verify_composition_test_outputs_unchanged, comp_record))
        attempt_store_collector = None
        attempt_store_suites = [suite_name for suite_name in selected_suites
                                if any(ROOT / group["project"] == attempt_store_project for group in profiles[suite_name]["groups"])]
        if attempt_store_suites:
            if attempt_store_project not in projects:
                raise ValueError("AttemptStore test outputs are absent from the owner solution.")
            attempt_store_collector = measure_collector(
                "attempt-store", ROOT, attempt_store_project, properties, tool, binding, runtime_context["targetFramework"], revision)
            attempt_record = {
                "beforeCapturedUtc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "before": snapshot_attempt_store_test_outputs(attempt_store_collector["assembly"]),
            }
            snapshots.append((verify_attempt_store_test_outputs_unchanged, attempt_record))
            identities = builds_artifact_identities(json.loads(receipt_path.read_bytes()), lock, builds_source,
                {"attemptStore": attempt_store_collector}, {}, members=ATTEMPT_STORE_ARTIFACT_MEMBERS)
            for filename, artifact in identities["attemptStore"].items():
                if attempt_record["before"]["dependencies"][filename]["sha256"] != artifact["expectedSha256"]:
                    raise ValueError("AttemptStore output snapshot differs from its lock-verified archive member: " + filename)
            for suite_name in attempt_store_suites:
                results[suite_name]["attemptStoreCollector"] = copy.deepcopy(attempt_store_collector)
                results[suite_name]["attemptStoreTestOutputs"] = attempt_record
                results[suite_name].setdefault("buildsArtifactIdentities", {}).update(copy.deepcopy(identities))
        checkpoint()

        # Build the full worklist across all selected suites; schedule heaviest groups first (LPT).
        work_items = []
        for suite_name in selected_suites:
            for number, group in enumerate(profiles[suite_name]["groups"]):
                project = ROOT / group["project"]
                if project not in projects:
                    raise ValueError("Required test project is absent from the owner solution.")
                role = collector_for(group, suite_name)
                collector = collectors[role]
                if project != composition_project:
                    if project != attempt_store_project or attempt_store_collector is None:
                        raise ValueError("Required test project has no output identity configuration: " + project.stem)
                    collector = attempt_store_collector
                work_items.append((suite_name, number, group, project, role, collector))

        ordered_items = sorted(work_items, key=lambda item: (-_group_priority(item[2]), item[0], item[1]))
        source_build_lock = threading.Lock()
        suite_test_entries = {suite_name: {} for suite_name in selected_suites}

        def execute_group(item):
            suite_name, number, group, project, role, collector = item
            assembly = collector["assembly"]
            xml = evidence_dirs[suite_name] / ("required-" + str(number) + ".xml")
            selectors = [argument for name in group["selectors"] for argument in [group["filter"], name]]
            environment = dict(os.environ, DOTNET_ROLL_FORWARD="LatestPatch")
            if _group_uses_shared_source_build(group):
                with source_build_lock:
                    run("test-" + str(number), ["dotnet", assembly, *selectors, "-result-xml", str(xml)],
                        cwd=Path(collector["root"]), environment=environment, target_suite=suite_name, record_shared=False, save_checkpoint=False)
            else:
                run("test-" + str(number), ["dotnet", assembly, *selectors, "-result-xml", str(xml)],
                    cwd=Path(collector["root"]), environment=environment, target_suite=suite_name, record_shared=False, save_checkpoint=False)
            counts = ET.parse(xml).getroot().find("assembly").attrib
            require_collector_execution(counts, collector["targetFramework"])
            if int(counts["total"]) != group["requiredCount"] or int(counts["total"]) <= 0 or int(counts["passed"]) != int(counts["total"]) or any(int(counts.get(key, "0")) for key in ["failed", "errors", "skipped", "not-run"]):
                raise ValueError("Incomplete/nonpassing required suite: " + project.stem)
            return suite_name, number, {"project": str(project.relative_to(ROOT)), "purpose": group.get("purpose", "recorded-tuple-boundary"),
                "selectors": group["selectors"], "platformSource": collector["source"], "currentSource": revision,
                "collector": role, "targetFramework": collector["targetFramework"], "toolVersion": collector["toolVersion"], "counts": counts}

        test_failure = False
        try:
            workers = _worker_count(len(ordered_items) + (1 if "extensions" in selected_suites else 0))
            signed_component_future = None
            if workers == 1:
                for item in work_items:
                    suite_name, number, entry = execute_group(item)
                    suite_test_entries[suite_name][number] = entry
                    results[suite_name]["tests"].append(entry)
            else:
                with ThreadPoolExecutor(max_workers=workers) as pool:
                    futures = [pool.submit(execute_group, item) for item in ordered_items]
                    if "extensions" in selected_suites:
                        ext_component = evidence_dirs["extensions"] / "signed-fixture-component"
                        signed_component_future = pool.submit(
                            run, "signed-fixture-component",
                            [sys.executable, "-B", "eng/test-extension-release/qualify-signed-component.py",
                             "--tool-root", str(tool), "--evidence", str(ext_component)],
                            target_suite="extensions", record_shared=False,
                        )
                    for future in as_completed(futures):
                        suite_name, number, entry = future.result()
                        suite_test_entries[suite_name][number] = entry
                    if signed_component_future is not None:
                        signed_component_future.result()
                for suite_name in selected_suites:
                    results[suite_name]["tests"] = [suite_test_entries[suite_name][i] for i in range(len(profiles[suite_name]["groups"]))]
            for suite_name in selected_suites:
                if sum(int(group["counts"]["passed"]) for group in results[suite_name]["tests"]) != required_totals[suite_name]:
                    raise ValueError("Declared required test total did not execute.")
        except BaseException:
            test_failure = True
            raise
        finally:
            verification_failure = None
            for verify, record in snapshots:
                try:
                    verify(record)
                except Exception as error:
                    if verification_failure is None: verification_failure = error
            checkpoint()
            if verification_failure is not None and not test_failure:
                raise verification_failure
        for collector in collectors.values():
            require_collector_source(Path(collector["root"]), collector["source"])
        collector_identities = builds_artifact_identities(json.loads(receipt_path.read_bytes()), lock, builds_source, collectors, {})
        for suite_name in selected_suites:
            results[suite_name].setdefault("buildsArtifactIdentities", {}).update(copy.deepcopy(collector_identities))
        if "extensions" in selected_suites:
            ext_component = evidence_dirs["extensions"] / "signed-fixture-component"
            if signed_component_future is None:
                run("signed-fixture-component", [sys.executable, "-B", "eng/test-extension-release/qualify-signed-component.py",
                    "--tool-root", str(tool), "--evidence", str(ext_component)], target_suite="extensions", record_shared=False)
            results["extensions"]["signedFixtureComponent"] = json.loads((ext_component / "fixture225-signed-host-component.json").read_bytes())
            require_collector_source(ROOT, revision)
        set_shared("status", "passed")
    except Exception as error:
        for suite_name in selected_suites:
            results[suite_name]["status"] = "failed"
            results[suite_name]["blocker"] = str(error)
        raise
    finally:
        set_shared("limitation", "CI build/test preflight only. Fresh authenticated candidate-decision and live generated/direct-host runtime evidence remain separate mandatory gates.")
        checkpoint()


if __name__ == "__main__":
    main()
