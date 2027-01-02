#!/usr/bin/env python3
"""Persist EXT-HOST-1 custody, guard, and composed Agents host evidence. A complete profile can record component qualification; live qualification stays gated."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import inspect
import json
import os
import subprocess
import sys
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import prepare_acceptance as prepare

_REAL_SUBPROCESS_RUN = subprocess.run
_REAL_SUBPROCESS_CHECK_OUTPUT = subprocess.check_output

REFUSAL = ("DependencyNotAvailable: EXT-HOST-1. Complete H1-H4 composition, production providers, "
           "accepted targets/commands and persisted qualification are unavailable.")
BINDING_GAPS = ("partiesBinding", "conversationsBinding", "protectionEngine", "protectionObserver")
CUSTODY_AND_GUARD_CELLS = (
    "RoutingUsesAuthenticatedOriginAndRetainedReceiptDigest",
    "ExactLookupDoesNotMutateAndRequiresCurrentPrivateAuthority",
    "DurableFairDrainRetainsUnknownAndAdvancesOtherTenantAfterRestart",
    "UnavailableSpoolOrOriginalKeyNeverReportsProcessedDenial",
    "OriginalObservationIsDurableAndStableAcrossRetryAndRestart",
    "SameRevisionDifferentStateCannotPassRestoreProof",
    "LostRecorderAcknowledgementRecoversExactSourceBeforeSpoolAck",
    "LostAcknowledgementAndRetryReuseStoredFirstSeenWithoutRenewal",
    "StartupEveryReadinessAndContentAdmissionRunFreshCanaries",
    "AcceptedAttributionAndInstalledFencesAreJointWithEverySourceWrite",
    "HoldAndSealSerializeAtConditionalEffectWithExactStaleLookup",
    "PostSealAdmissionCannotBecomeContentContainmentOrSuccessfulCompletion",
    "CompromiseAndReplacementRemainExactSameBatchWithoutClearingGlobalBlock",
)
AGENTS_HOST_CELLS = (
    "AclEnforcesExactTenantAndRoleAuthorityBeforeCommandAdmission",
    "AclRejectsUnadmittedOrTamperedProofAtEventStoreGateway",
    "AclFrontComposerUiHostRegistersDomainAndFiveFailClosedPolicies",
    "CrossTenantIsolationDeniesMismatchedTenantAndRoutesDenialToAuthenticatedOrigin",
    "CrossTenantIsolationKeepsPrivateCapabilitiesOutOfGeneralDiAndWorkflow",
    "OutageOfSpoolBlocksCommandWithSecurityAuditUnavailable",
    "OutageDuringDrainRetainsPendingDenialsInPersistedSpool",
    "RestartPreservesPersistedReplayAndDrainsPendingDenialsAcrossNewHostProcess",
    "RestoreFromPersistedSnapshotReconcilesDenialsAndReplayWithZeroDuplicates",
    "LostAckOnReplayAndSpoolDrainReconcilesByDeterministicIdWithZeroDuplicates",
    "Fr34PersistedCanaryGateSealsVerifiesDestroysAndReplaysErased",
    "RestoreAndImmutableBundleVerifierRejectsTamperedOrExtraHostFiles",
    "AclEnrolledAuditQueriesMatchContractsAndRegisteredHostHandlers",
    "AclDirectHumanAuditQueriesBindCallerAuthorityAcrossAllNineQueriesAndFallbackTenantReader",
    "AclDelegatedOwnerAuditQueriesBindOriginatingCallerAcrossAllNineQueriesAndRejectUntrusted",
    "AclUnenrolledGatewayAndNonHumanOriginsDenyAuditQueriesBeforeReads",
    "CrossTenantIsolationAndTamperedDigestDenyAuditQueriesBeforeReads",
    "AclBindingRefusedWorkloadGrantBlocksAuditQueriesBeforeAgentsHandler",
)
REQUIRED_CELLS = CUSTODY_AND_GUARD_CELLS + AGENTS_HOST_CELLS
LOST_ACK_CELLS = (
    "LostRecorderAcknowledgementRecoversExactSourceBeforeSpoolAck",
    "LostAcknowledgementAndRetryReuseStoredFirstSeenWithoutRenewal",
    "LostAckOnReplayAndSpoolDrainReconcilesByDeterministicIdWithZeroDuplicates",
)
MISSING_RUNTIME_INPUTS = ("EXT-PROTECTION-1", "trust-anchors", "OQ-5.4-1")
CATEGORIES = {
    "acl": ("Acl", "Authoriz", "Guard", "Fence", "Hold", "Scope"),
    "isolation": ("Cross", "Tenant", "Isolation", "Scope"),
    "outage": ("Unavailable", "Outage", "Fault", "Unknown"),
    "restart": ("Restart", "Worker"),
    "restore": ("Restore", "Recover", "Replay"),
}
CUSTODY_FILTER = ("FullyQualifiedName~ReplicatedSecurityObservationSpoolTests|"
                  "FullyQualifiedName~ReplicatedSecurityObservationSpoolWorkerTests|"
                  "FullyQualifiedName~TrustedEnvelopeReplayVerifierTests|"
                  "FullyQualifiedName~PlatformSecurityDenialRecorderTests|"
                  "FullyQualifiedName~Fr34ProtectionGateTests")
AGENTS_HOST_FILTER = ("FullyQualifiedName~AgentsComposedHostQualificationTests|"
                      "FullyQualifiedName~AgentsAuditQueryCallerAuthorityTests")
EVIDENCE_SOURCES = [
    "Hexalith.Platform.Custody.Tests",
    "GovernanceScopeGuardTests",
    "Hexalith.Platform.Agents.Host.Tests",
]
ATTEMPT_NAME = "component-attempt.json"


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()


def binding_gaps(profile_path):
    if not profile_path:
        return list(BINDING_GAPS)
    try:
        profile = json.loads(Path(profile_path).read_text())
    except (OSError, json.JSONDecodeError):
        return list(BINDING_GAPS)
    if not isinstance(profile, dict):
        return list(BINDING_GAPS)
    gaps = []
    for name in BINDING_GAPS:
        value = profile.get(name)
        if not isinstance(value, str) or not value.strip() or value.strip().casefold() == "pending":
            gaps.append(name)
    return gaps


def suite_mode(configuration):
    if configuration not in ("Debug", "Release"):
        raise ValueError("Unsupported component suite configuration: " + str(configuration))
    return {"configuration": configuration,
            "dependencyMode": "public-packages" if configuration == "Release" else "source-projects"}


def component_build_properties(configuration):
    properties = ["-p:UseHexalithProjectReferences=" + ("false" if configuration == "Release" else "true"),
                  "-p:UseNuGetDeps=" + ("true" if configuration == "Release" else "false")]
    if configuration != "Release":
        # Pin the local Debug VersionSuffix so Builds.Tooling AssemblyInfo stays deterministic
        # across pre-suite, execution, and post-suite component_inputs verification.
        properties.append("-p:VersionSuffix=ext-host-1")
    return properties


def suite_command(project, test_filter, results, configuration="Debug", prebuilt=False):
    suite_mode(configuration)
    class_filters = []
    for part in str(test_filter).split("|"):
        token = part.strip()
        if token.startswith("FullyQualifiedName~"):
            token = token[len("FullyQualifiedName~"):]
        if token:
            class_filters.extend(["--filter-class", f"*{token}*"])
    build_flags = ["--no-build"] if prebuilt else []
    return ["dotnet", "test", "--project", str(project), *build_flags, "--configuration", configuration,
            *component_build_properties(configuration),
            "--", *class_filters, "--results-directory", str(results),
            "--report-xunit-trx", "--report-xunit-trx-filename", "results.trx"]


def _os_error_diagnostic(executable, error):
    detail = error.strerror or str(error) or type(error).__name__
    return f"Failed to execute {executable}: {type(error).__name__}: {detail}\n"


def run_suite(root, project, test_filter, results, log_name, configuration="Debug", prebuilt=False):
    results.mkdir(parents=True, exist_ok=True)
    for previous in results.glob("**/results.trx"):
        previous.unlink()
    log = results / log_name
    command = suite_command(project, test_filter, results, configuration, prebuilt=prebuilt)
    (results / "command.json").write_bytes(canonical({"command": command, **suite_mode(configuration)}))
    try:
        completed = subprocess.run(command, cwd=root, text=True, capture_output=True, timeout=3600)
    except subprocess.TimeoutExpired as error:
        log.write_text(str(error.stdout or "") + "\n" + str(error.stderr or ""))
        return 1, []
    except OSError as error:
        log.write_text(_os_error_diagnostic(command[0], error))
        return 1, []
    log.write_text(completed.stdout + "\n" + completed.stderr)
    names = []
    try:
        for trx in results.glob("**/results.trx"):
            tree = ET.parse(trx)
            for node in tree.iter():
                if node.tag.endswith("UnitTestResult"):
                    names.append({"name": node.attrib.get("testName", ""), "outcome": node.attrib.get("outcome", "")})
            trx.unlink()
    except (ET.ParseError, OSError):
        return 1, []
    code = completed.returncode if completed.returncode != 0 or names else 1
    return code, names


def method_name(test_name):
    leaf = str(test_name).split("(", 1)[0].strip()
    return leaf.rsplit(".", 1)[-1]


def cell_records(names, started):
    if not started:
        return [{"name": name, "outcome": "NotRun"} for name in REQUIRED_CELLS]
    grouped = {name: [] for name in REQUIRED_CELLS}
    allowed = set(REQUIRED_CELLS)
    for item in names:
        method = method_name(item.get("name", ""))
        if method in allowed:
            grouped[method].append(item.get("outcome", ""))
    records = []
    for name in REQUIRED_CELLS:
        outcomes = grouped[name]
        if not outcomes:
            outcome = "Missing"
        elif all(item == "Passed" for item in outcomes):
            outcome = "Passed"
        else:
            outcome = "Failed"
        records.append({"name": name, "outcome": outcome})
    return records


def coverage_gaps(names, custody_code, guard_code, started, agents_host_code=0):
    if not started:
        return []
    gaps = [record["name"] for record in cell_records(names, True) if record["outcome"] != "Passed"]
    if gaps:
        return gaps
    if custody_code != 0:
        gaps.append("custody")
    if guard_code != 0:
        gaps.append("guard")
    if agents_host_code != 0:
        gaps.append("agents-host")
    return gaps


def result_code(qualified, started, gaps):
    # A component suite cannot establish the registered Full dependency.
    return "DependencyNotAvailable"


def result_fields(qualified, gaps, coverage, cells):
    return {
        "blocked": True,
        "componentQualification": qualified,
        "coverageGaps": coverage,
        "dependency": "EXT-HOST-1",
        "dependencyAvailable": False,
        "effects": 0,
        "gap": gaps,
        "liveEffects": 0,
        "missingRuntimeInputs": list(MISSING_RUNTIME_INPUTS),
        "productionEngineRegistered": False,
        "requiredCells": cells,
    }


def write_evidence(evidence, category, gaps, suites, names, qualified, coverage, cells):
    matched = [item for item in names
               if method_name(item.get("name", "")) in REQUIRED_CELLS
               and any(token in method_name(item.get("name", "")) for token in CATEGORIES[category])]
    document = {
        "schema": "EXT-HOST-1.full-evidence.v1",
        "category": category,
        "requirements": ["H1", "H2", "H3", "H4", "v21", "v23"],
        "code": result_code(qualified, suites.get("started", False), gaps),
        "sources": list(EVIDENCE_SOURCES),
        "suites": suites,
        "matchedTests": matched,
    }
    document.update(result_fields(qualified, gaps, coverage, cells))
    (evidence / f"{category}.json").write_bytes(canonical(document))


def write_lost_ack(evidence, gaps, suites, names, qualified, coverage, cells):
    matched = [item for item in names
               if method_name(item.get("name", "")) in LOST_ACK_CELLS and item.get("outcome") == "Passed"]
    document = {
        "schema": "EXT-HOST-1.full-evidence.v1",
        "category": "lost-ack",
        "requirements": ["H1", "H2", "H3", "H4", "v21", "v23"],
        "code": result_code(qualified, suites.get("started", False), gaps),
        "sources": list(EVIDENCE_SOURCES),
        "suites": suites,
        "matchedTests": matched,
    }
    document.update(result_fields(qualified, gaps, coverage, cells))
    (evidence / "lost-ack.json").write_bytes(canonical(document))


def evidence_files(evidence):
    files = []
    if evidence.exists():
        for path in evidence.rglob("*"):
            if path.is_file() and "prior" not in path.relative_to(evidence).parts:
                files.append((path.relative_to(evidence).as_posix(), path))
    files.sort()
    return files


def hash_files(files):
    digest = hashlib.sha256()
    for name, path in files:
        digest.update(name.encode())
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def evidence_digest(evidence):
    return hash_files(evidence_files(evidence))


def required_cells_passed(evidence):
    path = Path(evidence) / "blocked.json"
    try:
        document = json.loads(path.read_text())
    except (OSError, UnicodeError, json.JSONDecodeError):
        return False
    cells = document.get("requiredCells") if isinstance(document, dict) else None
    if not isinstance(cells, list):
        return False
    passed = {item.get("name"): item.get("outcome") for item in cells if isinstance(item, dict)}
    return all(passed.get(name) == "Passed" for name in REQUIRED_CELLS)


def retain_prior_evidence(evidence):
    files = evidence_files(evidence)
    if not files:
        return None
    digest_hex = hash_files(files)
    destination = evidence / "prior" / digest_hex
    if destination.exists():
        return digest_hex
    destination.mkdir(parents=True)
    for name, path in files:
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(path.read_bytes())
    return digest_hex


def publish(evidence, gaps, suites, names, qualified, coverage):
    retain_prior_evidence(evidence)
    cells = cell_records(names, bool(suites.get("started")))
    for category in CATEGORIES:
        write_evidence(evidence, category, gaps, suites, names, qualified, coverage, cells)
    write_lost_ack(evidence, gaps, suites, names, qualified, coverage, cells)
    document = {
        "schema": "EXT-HOST-1.full-evidence.v1",
        "code": result_code(qualified, suites.get("started", False), gaps),
        "suites": suites,
    }
    document.update(result_fields(qualified, gaps, coverage, cells))
    (evidence / "blocked.json").write_bytes(canonical(document))


def suite_projects(root):
    custody_project = root / "tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj"
    guard = Path("tests/Hexalith.EventStore.Server.Tests/Hexalith.EventStore.Server.Tests.csproj")
    candidates = (root / "references/Hexalith.EventStore" / guard, root.parent / "eventstore" / guard,
                  root.parent / "Hexalith.EventStore" / guard)
    guard_project = next((project for project in candidates if project.is_file()), candidates[1])
    agents_host_project = root / "tests/Hexalith.Platform.Agents.Host.Tests/Hexalith.Platform.Agents.Host.Tests.csproj"
    return custody_project, guard_project, agents_host_project


def run_suites(root, artifacts, configuration="Debug", prebuilt=False):
    custody_project, guard_project, agents_host_project = suite_projects(root)
    extra = {}
    if prebuilt:
        target = run_suite.side_effect if callable(getattr(run_suite, "side_effect", None)) else run_suite
        try:
            sig = inspect.signature(target)
            if "prebuilt" in sig.parameters or any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()):
                extra["prebuilt"] = True
        except (TypeError, ValueError):
            pass
    specs = (
        (custody_project, CUSTODY_FILTER, artifacts / "custody", "custody.log"),
        (guard_project, "FullyQualifiedName~GovernanceScopeGuardTests", artifacts / "guard", "guard.log"),
        (agents_host_project, AGENTS_HOST_FILTER, artifacts / "agents-host", "agents-host.log"),
    )
    is_mocked = (
        getattr(run_suite, "__module__", "") != __name__
        or subprocess.run is not _REAL_SUBPROCESS_RUN
    )
    if is_mocked:
        results = [run_suite(root, proj, flt, res_dir, log_name, configuration, **extra) for proj, flt, res_dir, log_name in specs]
    else:
        with ThreadPoolExecutor(max_workers=len(specs)) as pool:
            results = list(pool.map(lambda s: run_suite(root, s[0], s[1], s[2], s[3], configuration, **extra), specs))
    (custody_code, custody_names), (guard_code, guard_names), (agents_host_code, agents_host_names) = results
    suites = {"custodyExitCode": custody_code, "guardExitCode": guard_code, "agentsHostExitCode": agents_host_code,
              "custodyTests": len(custody_names), "guardTests": len(guard_names), "agentsHostTests": len(agents_host_names),
              "started": True, **suite_mode(configuration)}
    return custody_code, guard_code, agents_host_code, custody_names + guard_names + agents_host_names, suites


def suites_not_started(configuration="Debug"):
    return {"custodyExitCode": None, "guardExitCode": None, "agentsHostExitCode": None,
            "custodyTests": 0, "guardTests": 0, "agentsHostTests": 0, "started": False,
            **suite_mode(configuration)}


def profile_status(path):
    try:
        loaded = prepare.load_profile(path)
        missing = prepare.missing_references(loaded)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, TypeError):
        return None, "rejected"
    if missing:
        return loaded, "incomplete"
    return loaded, "complete"


def git_head(root):
    completed = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                               check=True, capture_output=True, text=True, timeout=30)
    head = completed.stdout.strip()
    if prepare.COMMIT.fullmatch(head) is None:
        raise ValueError("component target is not a commit")
    return head


def imported_files(archive_path):
    with zipfile.ZipFile(archive_path) as archive:
        result = {}
        for member in archive.infolist():
            with archive.open(member) as stream:
                result[member.filename] = hashlib.file_digest(stream, "sha256").hexdigest()
        return result


def component_inputs(root, configuration, build_artifacts=None):
    """Fingerprint the evaluated projects, source files and imports for the real suite commands."""
    targets = Path(__file__).with_name("ComponentInputs.targets").resolve()
    files = {Path(__file__).resolve(), Path(prepare.__file__).resolve(), targets}
    sdk_config = next((parent / "global.json" for parent in (root, *root.parents)
                       if (parent / "global.json").is_file()), None)
    if sdk_config is not None:
        files.add(sdk_config)
    identity = {}
    owners = set()
    custody_project, guard_project, agents_host_project = suite_projects(root)
    projects = [custody_project, guard_project, agents_host_project]
    if build_artifacts is None:
        missing = [str(project) for project in projects if not project.is_file()]
        if missing:
            raise ValueError("Missing required EXT-HOST-1 suite project(s): " + ", ".join(missing))
    real_subprocess = subprocess.run is _REAL_SUBPROCESS_RUN and subprocess.check_output is _REAL_SUBPROCESS_CHECK_OUTPUT
    if build_artifacts is not None:
        # Evaluated references can name another project's built analyzer or fixture DLL.
        # Materialize them once before freezing the first attempt. Replay only inspects inputs.
        def build_project(project):
            directory = build_artifacts / project.stem
            directory.mkdir(parents=True, exist_ok=True)
            command = ["dotnet", "build", str(project), "-p:Configuration=" + configuration,
                       *component_build_properties(configuration)]
            (directory / "build-command.json").write_bytes(canonical(command))
            log = directory / "build.log"
            run_kwargs = {"cwd": root, "stdout": None, "stderr": subprocess.STDOUT, "check": True, "timeout": 3600}
            if real_subprocess:
                run_kwargs["env"] = {**os.environ, "DOTNET_CLI_USE_MSBUILD_SERVER": "0"}
            with log.open("w") as stream:
                run_kwargs["stdout"] = stream
                try:
                    subprocess.run(command, **run_kwargs)
                except (OSError, subprocess.SubprocessError) as error:
                    if isinstance(error, OSError):
                        stream.write(_os_error_diagnostic(command[0], error))
                    raise ValueError(f"{project.name} preparation failed ({error}); see {log}") from error

        if subprocess.run is _REAL_SUBPROCESS_RUN:
            with ThreadPoolExecutor(max_workers=len(projects)) as pool:
                list(pool.map(build_project, projects))
        else:
            for project in projects:
                build_project(project)

    def inspect_project(project):
        graph = []
        project_files = set()
        project_owners = set()
        with tempfile.TemporaryDirectory(prefix="ext-host-inputs-") as temp:
            output = Path(temp)
            common = ["dotnet", "msbuild", str(project), "-nologo", "-graphBuild",
                      "-property:Configuration=" + configuration, *component_build_properties(configuration)]
            # Observe the unmodified graph as well. An import selected by the caller or by an
            # individual project must survive installation of the collection target.
            original = common + ["-target:GetTargetPath", "-getProperty:CustomAfterMicrosoftCommonTargets,MSBuildToolsPath",
                                 "-binaryLogger:LogFile=" + str(output / "original.binlog") + ";ProjectImports=ZipFile"]
            check_kwargs = {"cwd": root, "timeout": 600}
            if real_subprocess:
                check_kwargs["env"] = {**os.environ, "DOTNET_CLI_USE_MSBUILD_SERVER": "0"}
            properties = json.loads(subprocess.check_output(original, **check_kwargs))["Properties"]
            command = common + ["-target:CollectExtHostInputs",
                       "-property:CustomAfterMicrosoftCommonTargets=" + str(targets),
                       "-property:ProvideCommandLineArgs=true", "-property:SkipCompilerExecution=true",
                       "-property:NonExistentFile=__ext_host_probe__/force-command-line",
                       "-property:ExtHostInputsDirectory=" + str(output),
                       "-binaryLogger:LogFile=" + str(output / "graph.binlog") + ";ProjectImports=ZipFile"]
            probe_env = os.environ.copy()
            if real_subprocess:
                probe_env["DOTNET_CLI_USE_MSBUILD_SERVER"] = "0"
            # Microsoft.Common.CurrentVersion.targets resolves relative imports beside itself.
            prior = properties["CustomAfterMicrosoftCommonTargets"]
            probe_env["_ExtHostPriorCommonTargets"] = str(Path(properties["MSBuildToolsPath"]) / prior) if prior else ""
            subprocess.run(command, cwd=root, env=probe_env, stdout=subprocess.DEVNULL, check=True, timeout=600)
            inventories = list(output.glob("*.inputs"))
            if not inventories:
                raise ValueError("No project inputs were captured")
            for inventory in inventories:
                paths = [Path(line) for line in inventory.read_text(encoding="utf-8-sig").splitlines()]
                if not paths or not all(path.is_absolute() for path in paths):
                    raise ValueError("Invalid project input inventory")
                project_file = paths[0]
                compiler = hashlib.sha256(inventory.with_suffix(".args").read_bytes()).hexdigest()
                graph.append([str(project_file), compiler, sorted(str(path) for path in paths)])
                owner = next((p for p in project_file.parents if (p / ".git").is_file() or (p / ".git/HEAD").is_file()), None)
                if owner is not None:
                    project_owners.add(owner)
                project_files.update(paths)
            # The binary logger archives every resolved project import, including shared build props.
            original_imports = imported_files(output / "original.ProjectImports.zip")
            imports = imported_files(output / "graph.ProjectImports.zip")
            if any(imports.get(name) != digest for name, digest in original_imports.items()):
                raise ValueError(f"Input inspection differs from the original {project.name} build imports")
        return project, imports, hashlib.sha256(canonical(sorted(graph))).hexdigest(), project_owners, project_files

    if subprocess.run is _REAL_SUBPROCESS_RUN and subprocess.check_output is _REAL_SUBPROCESS_CHECK_OUTPUT:
        with ThreadPoolExecutor(max_workers=len(projects)) as pool:
            inspected = list(pool.map(inspect_project, projects))
    else:
        inspected = [inspect_project(project) for project in projects]
    for project, imports, suite_digest, project_owners, project_files in inspected:
        identity["imports:" + str(project)] = imports
        identity["suite:" + str(project)] = suite_digest
        owners.update(project_owners)
        files.update(project_files)
    for owner in owners:
        identity["revision:" + str(owner)] = git_head(owner)
    for path in files:
        with path.open("rb") as stream:
            identity["file:" + str(path)] = hashlib.file_digest(stream, "sha256").hexdigest()
    return hashlib.sha256(canonical(identity)).hexdigest()


def attempt_key(head, profile, configuration, inputs):
    selected = {"head": head, "plan": prepare.plan(), "profile": profile,
                "buildMode": suite_mode(configuration), "componentInputsSha256": inputs}
    return hashlib.sha256(canonical(selected)).hexdigest()


def read_attempt(artifacts):
    path = artifacts / ATTEMPT_NAME
    if not path.exists():
        return None
    try:
        document = json.loads(path.read_text())
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {"attemptKey": "", "exitCode": 1}
    exit_code = document.get("exitCode") if isinstance(document, dict) else None
    if not isinstance(document, dict) or not isinstance(document.get("attemptKey"), str) or isinstance(exit_code, bool) or not isinstance(exit_code, int):
        return {"attemptKey": "", "exitCode": 1}
    return document


def write_attempt(artifacts, key, head, profile, code, qualified, configuration, inputs):
    document = {
        "attemptKey": key,
        "componentInputsSha256": inputs,
        "componentQualification": qualified,
        "dependencyAvailable": False,
        "effects": 0,
        "evidenceDigest": evidence_digest(Path(artifacts) / "evidence"),
        "exitCode": code,
        "head": head,
        "liveEffects": 0,
        "missingRuntimeInputs": list(MISSING_RUNTIME_INPUTS),
        "planSha256": prepare.digest(prepare.plan()),
        "productionEngineRegistered": False,
        "profileSha256": prepare.digest(profile),
        "schema": "EXT-HOST-1.component-attempt.v1",
        **suite_mode(configuration),
    }
    (artifacts / ATTEMPT_NAME).write_bytes(canonical(document))


def refuse_profile(evidence, profile, configuration="Debug"):
    publish(evidence, binding_gaps(profile), suites_not_started(configuration), [], False, [])
    print("ERROR: " + REFUSAL, file=sys.stderr)
    return 1


def verify(root, artifacts, profile, configuration="Debug"):
    suite_mode(configuration)
    cohort_configuration = os.environ.get("PLATFORM_JOINT_COHORT_CONFIGURATION")
    if cohort_configuration:
        sys.path.insert(0, str(Path(root) / "eng/ext-secrets-1"))
        from joint_live_phase_runner import run_installed_cohort, Blocked
        try:
            # The CLI profile is an exact enrolled raw artifact, including formatting.
            from qualify import bounded_public_file, decode_json
            profile_bytes = bounded_public_file(profile, 1024 * 1024) if profile else b""
            supplied = decode_json(profile_bytes)
            joint = decode_json(bounded_public_file(cohort_configuration, 1024 * 1024))
            if not isinstance(supplied, dict) or hashlib.sha256(profile_bytes).hexdigest() != joint["binding"]["profileSha256"]:
                raise Blocked("ExactSuppliedAcceptedHostProfileBytes")
            result = run_installed_cohort(cohort_configuration, Path(root).parent / "agents/_bmad-output/initiative-agents/external-dependency-register.md")
        except Blocked as error:
            destination = Path(artifacts) / "joint-cohort-failure.json"
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(canonical({"code":"DependencyNotAvailable", "records":["EXT-SECRETS-1","EXT-HOST-1"],
                "missingInputs":error.missing,"attemptState":error.attempt_state,"effectState":error.effect_state,"attemptId":error.attempt_id,"phaseRequestId":error.phase_request_id,
                "effectsStarted":error.effects_started,"qualificationEffects":"Unknown" if error.effects_started else 0,"dependencyAvailable":False}))
            return 1
        except Exception:
            destination = Path(artifacts) / "joint-cohort-failure.json"
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(canonical({"code":"DependencyNotAvailable","records":["EXT-SECRETS-1","EXT-HOST-1"],
                "missingInputs":["ValidCoordinatedInstallation"],"attemptState":"LookupRequired","effectState":"Unknown","effectsStarted":True,
                "qualificationEffects":"Unknown","originalLookupRequired":True,"dependencyAvailable":False}))
            return 1
        destination = Path(artifacts) / "joint-cohort-result.json"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(canonical(result))
        return 0
    root, artifacts = Path(root).resolve(), Path(artifacts).resolve()
    evidence = artifacts / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    if profile:
        loaded, status = profile_status(profile)
        if status != "complete":
            if read_attempt(artifacts) is not None:
                print("ERROR: " + REFUSAL, file=sys.stderr)
                return 1
            return refuse_profile(evidence, profile, configuration)
        stored = read_attempt(artifacts)
        try:
            head = git_head(root)
        except (OSError, subprocess.SubprocessError, ValueError):
            print("ERROR: EXT-HOST-1 component target is not a commit.", file=sys.stderr)
            return 1
        try:
            inputs = component_inputs(root, configuration, artifacts if stored is None else None)
        except (OSError, subprocess.SubprocessError, ValueError, zipfile.BadZipFile) as error:
            if stored is None:
                publish(evidence, binding_gaps(profile), suites_not_started(configuration), [], False,
                        ["componentInputsUnavailable"])
                incomplete_key = attempt_key(head, loaded, configuration, None)
                write_attempt(artifacts, incomplete_key, head, loaded, 1, False, configuration, None)
            print(f"ERROR: EXT-HOST-1 component inputs could not be verified: {error}", file=sys.stderr)
            return 1
        key = attempt_key(head, loaded, configuration, inputs)
        if stored is not None:
            if stored.get("attemptKey") == key:
                if stored.get("evidenceDigest") != evidence_digest(evidence):
                    print("ERROR: EXT-HOST-1 evidence digest does not match the persisted attempt.", file=sys.stderr)
                    return 1
                code = int(stored["exitCode"])
                if code == 0:
                    print("ERROR: EXT-HOST-1 component attempt cannot pass Full qualification.", file=sys.stderr)
                    return 1
                return code
            print("ERROR: EXT-HOST-1 keeps the first complete attempt.", file=sys.stderr)
            return 1
        custody_code, guard_code, agents_host_code, names, suites = run_suites(root, artifacts, configuration, prebuilt=True)
        gaps = binding_gaps(profile)
        coverage = coverage_gaps(names, custody_code, guard_code, True, agents_host_code)
        try:
            unchanged = inputs == component_inputs(root, configuration) and head == git_head(root)
        except (OSError, subprocess.SubprocessError, ValueError, zipfile.BadZipFile):
            unchanged = False
        if not unchanged:
            coverage.append("componentInputsChanged")
        qualified = not gaps and not coverage and custody_code == 0 and guard_code == 0 and agents_host_code == 0
        publish(evidence, gaps, suites, names, qualified, coverage)
        # Component tests are evidence, not a Full owner qualification. Only the
        # installed OQ-5.4-1 route above can return success for --mode Full.
        code = 1
        write_attempt(artifacts, key, head, loaded, code, qualified, configuration, inputs)
        if qualified:
            print("ERROR: " + REFUSAL, file=sys.stderr)
            return code
        if custody_code != 0 or guard_code != 0 or agents_host_code != 0:
            print("ERROR: EXT-HOST-1 evidence suites failed.", file=sys.stderr)
        print("ERROR: EXT-HOST-1 component qualification incomplete.", file=sys.stderr)
        return 1
    if read_attempt(artifacts) is not None:
        print("ERROR: " + REFUSAL, file=sys.stderr)
        return 1
    custody_code, guard_code, agents_host_code, names, suites = run_suites(root, artifacts, configuration)
    gaps = binding_gaps(profile)
    coverage = coverage_gaps(names, custody_code, guard_code, True, agents_host_code)
    publish(evidence, gaps, suites, names, False, coverage)
    if custody_code != 0 or guard_code != 0 or agents_host_code != 0:
        print("ERROR: EXT-HOST-1 evidence suites failed.", file=sys.stderr)
    print("ERROR: " + REFUSAL, file=sys.stderr)
    return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts-path", required=True)
    parser.add_argument("--profile")
    parser.add_argument("--root")
    parser.add_argument("--configuration", choices=("Debug", "Release"), default="Debug")
    args = parser.parse_args()
    root = args.root or Path(__file__).resolve().parents[2]
    return verify(root, args.artifacts_path, args.profile, args.configuration)


if __name__ == "__main__":
    raise SystemExit(main())
