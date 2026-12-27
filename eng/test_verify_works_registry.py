"""Unit tests for eng/verify_works_registry.py."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

ENG_DIR = Path(__file__).resolve().parent
if str(ENG_DIR) not in sys.path:
    sys.path.insert(0, str(ENG_DIR))

import verify_works_registry
import works_registry_evidence as evidence

REPO_ROOT = ENG_DIR.parent
SAMPLE_COMMIT = "3e30a833d585ff4e54e6a8c163b3e813679e6e9a"


def _make_nupkg(
    cache_dir: Path,
    pkg_id: str,
    version: str,
    source: str,
    repo_url: str = verify_works_registry.OFFICIAL_REPOSITORY_URL,
    commit: str = SAMPLE_COMMIT,
) -> Path:
    pkg_dir = cache_dir / pkg_id.lower() / version.lower()
    pkg_dir.mkdir(parents=True, exist_ok=True)
    nupkg = pkg_dir / f"{pkg_id.lower()}.{version.lower()}.nupkg"
    nuspec = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<package xmlns="http://schemas.microsoft.com/packaging/2013/05/nuspec.xsd">'
        "<metadata>"
        f"<id>{pkg_id}</id>"
        f"<version>{version}</version>"
        f'<repository type="git" url="{repo_url}" commit="{commit}" />'
        "</metadata>"
        "</package>"
    )
    with zipfile.ZipFile(nupkg, "w") as archive:
        archive.writestr(f"{pkg_id}.nuspec", nuspec)
    (pkg_dir / ".nupkg.metadata").write_text(json.dumps({"version": 2, "source": source}), encoding="utf-8")
    return nupkg


class VerifyWorksRegistryTests(unittest.TestCase):
    def test_parse_stable_version_enforces_7_2_0_floor_and_rejects_prerelease(self):
        self.assertEqual(verify_works_registry.parse_stable_version("7.2.0"), (7, 2, 0))
        self.assertEqual(verify_works_registry.parse_stable_version("7.2.1"), (7, 2, 1))
        self.assertEqual(verify_works_registry.parse_stable_version("8.0.0"), (8, 0, 0))
        for bad in ("7.1.0", "7.1.99", "7.2.0-works61.g3e30a833d585", "v7.2.0", "7.2", ""):
            with self.assertRaises(ValueError, msg=bad):
                verify_works_registry.parse_stable_version(bad)

    def test_require_github_hosted_ci_rejects_local_and_non_hosted_environments(self):
        valid_env = {
            "GITHUB_ACTIONS": "true",
            "CI": "true",
            "RUNNER_ENVIRONMENT": "github-hosted",
            "RUNNER_OS": "Linux",
            "RUNNER_ARCH": "X64",
            "RUNNER_NAME": "GitHub Actions 42",
            "GITHUB_REPOSITORY": "Hexalith/Hexalith.Platform",
            "GITHUB_RUN_ID": "123456789",
            "GITHUB_RUN_ATTEMPT": "2",
            "GITHUB_SHA": SAMPLE_COMMIT,
            "GITHUB_REF": "refs/heads/main",
            "GITHUB_WORKFLOW": "Works Registry qualification",
            "GITHUB_JOB": "works-registry-qualification",
        }
        ci = verify_works_registry.require_github_hosted_ci(valid_env)
        self.assertEqual(ci["runnerEnvironment"], "github-hosted")
        self.assertEqual(ci["githubRunId"], "123456789")
        self.assertEqual(ci["githubRunAttempt"], "2")
        self.assertEqual(ci["runUrl"], "https://github.com/Hexalith/Hexalith.Platform/actions/runs/123456789")

        for key, bad_val in (
            ("GITHUB_ACTIONS", "false"),
            ("CI", "false"),
            ("RUNNER_ENVIRONMENT", "self-hosted"),
            ("RUNNER_OS", "Windows"),
            ("RUNNER_ARCH", "ARM64"),
        ):
            mutated = dict(valid_env)
            mutated[key] = bad_val
            with self.assertRaises(ValueError, msg=f"{key}={bad_val}"):
                verify_works_registry.require_github_hosted_ci(mutated)

        for key in (
            "GITHUB_REPOSITORY",
            "GITHUB_RUN_ID",
            "GITHUB_RUN_ATTEMPT",
            "GITHUB_SHA",
            "GITHUB_WORKFLOW",
            "GITHUB_REF",
        ):
            mutated = dict(valid_env)
            mutated[key] = "   "
            with self.assertRaises(ValueError, msg=f"empty {key}"):
                verify_works_registry.require_github_hosted_ci(mutated)

        for key, value in (("GITHUB_JOB", "foreign"), ("GITHUB_RUN_ID", "0"),
                           ("GITHUB_RUN_ATTEMPT", "1.5"), ("GITHUB_REPOSITORY", "foreign/repo")):
            with self.assertRaises(ValueError):
                verify_works_registry.require_github_hosted_ci({**valid_env, key: value})

        bad_sha = dict(valid_env)
        bad_sha["GITHUB_SHA"] = "not-a-sha"
        with self.assertRaises(ValueError):
            verify_works_registry.require_github_hosted_ci(bad_sha)

        with self.assertRaises(ValueError):
            verify_works_registry.require_github_hosted_ci({})

    def test_require_clean_official_platform_checkout_enforces_clean_tree_and_head_match(self):
        with tempfile.TemporaryDirectory(prefix="works-reg-git-") as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            subprocess.run(["git", "-C", str(repo), "init"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.com"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test"], check=True, capture_output=True)
            (repo / "file.txt").write_text("clean\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "file.txt"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-m", "init"], check=True, capture_output=True)
            head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()

            self.assertEqual(verify_works_registry.require_clean_official_platform_checkout(repo, head), head)

            with self.assertRaises(ValueError):
                verify_works_registry.require_clean_official_platform_checkout(repo, "0" * 40)

            (repo / "untracked.txt").write_text("dirty\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                verify_works_registry.require_clean_official_platform_checkout(repo, head)
            (repo / "untracked.txt").unlink()

            (repo / "file.txt").write_text("modified\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                verify_works_registry.require_clean_official_platform_checkout(repo, head)

    def test_pinned_builds_environment_pins_root_reference_builds_and_strips_ambient_catalog_overrides(self):
        with tempfile.TemporaryDirectory(prefix="works-reg-builds-") as tmp:
            root = Path(tmp) / "platform"
            props = root / "references/Hexalith.Builds/Props/Directory.Packages.props"
            props.parent.mkdir(parents=True)
            props.write_text("<Project />", encoding="utf-8")

            env = verify_works_registry.pinned_builds_environment(
                root,
                {
                    "HexalithBuildsRoot": "/some/foreign/sibling/Hexalith.Builds",
                    "HexalithEventStoreVersion": "9.9.9",
                    "HexalithTenantsVersion": "8.8.8",
                    "HexalithRedisImage": "evil/redis",
                    "HexalithRedisImageTag": "latest",
                    "HexalithRedisImageDigest": "sha256:000",
                    "KEEP_ME": "yes",
                },
            )
            self.assertEqual(env["HexalithBuildsRoot"], str((root / "references/Hexalith.Builds").resolve()))
            self.assertEqual(env["KEEP_ME"], "yes")
            for stripped in (
                "HexalithEventStoreVersion",
                "HexalithTenantsVersion",
                "HexalithRedisImage",
                "HexalithRedisImageTag",
                "HexalithRedisImageDigest",
            ):
                self.assertNotIn(stripped, env)

    def test_run_qualification_handles_shallow_daprd_path_via_works_registry_daprd_path(self):
        with tempfile.TemporaryDirectory(prefix="works-reg-shallow-") as tmp:
            tmp_path = Path(tmp)
            shallow_daprd = Path("/tmp") / f"works-reg-shallow-daprd-{tmp_path.name}"
            shallow_daprd.write_bytes(b"fake")
            feed = tmp_path / "feed"
            feed.mkdir()
            artifacts = tmp_path / "artifacts"
            captured_envs: list[dict[str, str]] = []

            def fake_run_checked(command, cwd, env, log_path, commands_ledger=None, timeout=300):
                captured_envs.append(dict(env))
                raise RuntimeError("stop-after-first-command")

            try:
                with (
                    mock.patch.object(
                        verify_works_registry.works_toolchain,
                        "qualify",
                        return_value={"runtime": str(shallow_daprd.resolve()), "runtimeSha256": "a" * 64},
                    ),
                    mock.patch.object(verify_works_registry, "_run_checked", side_effect=fake_run_checked),
                ):
                    with self.assertRaisesRegex(RuntimeError, "stop-after-first-command"):
                        verify_works_registry.run_qualification(
                            root=REPO_ROOT,
                            eventstore_version="7.2.0-works61.g3e30a833d585",
                            eventstore_commit=SAMPLE_COMMIT,
                            artifacts_path=artifacts,
                            daprd_path=shallow_daprd,
                            development_feed=feed,
                            environ={"PATH": "/usr/bin"},
                        )

                self.assertEqual(len(captured_envs), 1)
                self.assertEqual(captured_envs[0]["WORKS_REGISTRY_DAPRD_PATH"], str(shallow_daprd.resolve()))
                self.assertNotIn("HEXALITH_DAPR_HOME", captured_envs[0])
            finally:
                if shallow_daprd.exists():
                    shallow_daprd.unlink()

    def test_run_checked_records_failed_command_in_ledger_before_raising(self):
        with tempfile.TemporaryDirectory(prefix="works-reg-cmd-") as tmp:
            tmp_path = Path(tmp)
            log_path = tmp_path / "logs/fail.log"
            commands: list[dict[str, object]] = []
            with self.assertRaises(RuntimeError):
                verify_works_registry._run_checked(
                    [sys.executable, "-c", "import sys; sys.stderr.write('boom\\n'); sys.exit(7)"],
                    tmp_path,
                    {},
                    log_path,
                    commands_ledger=commands,
                )
            self.assertEqual(len(commands), 1)
            self.assertEqual(commands[0]["exitCode"], 7)
            self.assertEqual(commands[0]["logFile"], str(log_path))
            self.assertTrue(len(str(commands[0]["logSha256"])) == 64)
            self.assertTrue(log_path.is_file())

    def test_verify_restored_official_packages_checks_every_discovered_eventstore_package(self):
        with tempfile.TemporaryDirectory(prefix="works-reg-pkgs-") as tmp:
            tmp_path = Path(tmp)
            cache = tmp_path / "cache"
            assets = tmp_path / "project.assets.json"
            all_ids = sorted(verify_works_registry.CORE_EVENTSTORE_PACKAGES | {"Hexalith.EventStore.SignalR"})
            libraries = {f"{pkg}/7.2.0": {"type": "package"} for pkg in all_ids}
            libraries["Shouldly/4.3.0"] = {"type": "package"}
            assets.write_text(json.dumps({"libraries": libraries}), encoding="utf-8")

            for pkg in all_ids:
                _make_nupkg(cache, pkg, "7.2.0", verify_works_registry.OFFICIAL_NUGET_SOURCE)

            verified = verify_works_registry.verify_restored_official_packages(
                assets_path=assets,
                packages_cache=cache,
                expected_version="7.2.0",
                expected_commit=SAMPLE_COMMIT,
                official=True,
            )
            self.assertEqual([item["id"] for item in verified], all_ids)

            # Tamper with the 8th (non-core) EventStore package's commit -> MUST fail!
            _make_nupkg(
                cache,
                "Hexalith.EventStore.SignalR",
                "7.2.0",
                verify_works_registry.OFFICIAL_NUGET_SOURCE,
                commit="0" * 40,
            )
            with self.assertRaises(ValueError):
                verify_works_registry.verify_restored_official_packages(
                    assets_path=assets,
                    packages_cache=cache,
                    expected_version="7.2.0",
                    expected_commit=SAMPLE_COMMIT,
                    official=True,
                )

            # Tamper with source provenance in official mode -> MUST fail!
            _make_nupkg(
                cache,
                "Hexalith.EventStore.SignalR",
                "7.2.0",
                "/tmp/local-feed",
                commit=SAMPLE_COMMIT,
            )
            with self.assertRaises(ValueError):
                verify_works_registry.verify_restored_official_packages(
                    assets_path=assets,
                    packages_cache=cache,
                    expected_version="7.2.0",
                    expected_commit=SAMPLE_COMMIT,
                    official=True,
                )

    def test_build_effective_routing_and_tenant_policy_reads_caller_root_dynamically(self):
        # First verify against the real repository root.
        live = verify_works_registry.build_effective_routing_and_tenant_policy(REPO_ROOT)
        self.assertIn("wildcard_work-tree_v1", live["routing"]["domainServiceRegistrations"])
        self.assertEqual(live["routing"]["domainServiceRegistrations"]["wildcard_work-tree_v1"]["AppId"], "works")
        self.assertEqual(live["routing"]["topicOverrides"]["work-tree"], "work-tree.events")
        self.assertEqual(len(live["trustedEffectRules"]), 12)
        self.assertEqual(live["workTreeTenantPolicy"]["defaultMaxDepth"], 32)
        self.assertEqual(live["workTreeTenantPolicy"]["realmBoundDomains"], ["work", "work-tree"])
        self.assertEqual(
            [sub["file"] for sub in live["subscriptions"]],
            [
                "DaprComponents/works/subscription.work.events.yaml",
                "DaprComponents/works/subscription.work-tree.events.yaml",
            ],
        )

        # Now copy the relevant files to an unrelated temp root and mutate them to prove zero global ROOT coupling.
        rel_files = [
            "DaprComponents/pubsub.yaml",
            "DaprComponents/works/subscription.work.events.yaml",
            "DaprComponents/works/subscription.work-tree.events.yaml",
            "DaprComponents/accesscontrol.yaml",
            "DaprComponents/accesscontrol.works.yaml",
            "src/Hexalith.Platform.Composition/WorksPreviewModel.cs",
            "src/Hexalith.Platform.Composition/PlatformLocalRealm.cs",
            "src/Hexalith.Platform.Works.Runtime/WorksTrustedEffectPolicy.cs",
            "src/Hexalith.Platform.Works.Runtime/WorksWorkTreePolicy.cs",
            "config/works-production-profile.schema.json",
        ]
        with tempfile.TemporaryDirectory(prefix="works-reg-custom-root-") as tmp:
            custom_root = Path(tmp) / "other-platform"
            for rel in rel_files:
                dst = custom_root / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(REPO_ROOT / rel, dst)

            # Mutate DefaultMaxDepth in the synthetic root and confirm the parser reads the mutated value.
            wt_file = custom_root / "src/Hexalith.Platform.Works.Runtime/WorksWorkTreePolicy.cs"
            wt_file.write_text(
                wt_file.read_text(encoding="utf-8").replace("DefaultMaxDepth = 32;", "DefaultMaxDepth = 48;"),
                encoding="utf-8",
            )
            extracted = verify_works_registry.build_effective_routing_and_tenant_policy(custom_root)
            self.assertEqual(extracted["platformRoot"], str(custom_root.resolve()))
            self.assertEqual(extracted["workTreeTenantPolicy"]["defaultMaxDepth"], 48)
            self.assertEqual(
                extracted["subscriptions"][1]["file"],
                "DaprComponents/works/subscription.work-tree.events.yaml",
            )

    def test_fixture_requires_bound_policy_persisted_outcomes_and_current_run(self):
        rules = verify_works_registry._parse_trusted_effect_rules(REPO_ROOT)
        cases = {
            "GH88-01": dict(resolvedWorkTreeAppId="works", resolvedWorkTreeMethod="process",
                            resolvedWorkTreeDomain="work-tree", registryStream="tenant-a:work-tree:registry",
                            reserveSequence=1, authorizeSequence=2, subscriberDeliveredEvents=["EdgeReserved", "ChildCreateAuthorized"],
                            subscriberRoute="/work-tree/events", daprAclWorksToEventStoreDeniedStatus=403,
                            daprAclEventStoreToWorksDeniedStatus=403, unlistedPublishStatus=403),
            "GH88-02": dict(goldenVectorsVerified=True, missingAdapterStatus=503, duplicateAdapterStatus=503,
                            unreadableHistoryStatus=503, initialDisposition="Success", replayedAfterAttachAndRestart=True,
                            childInvocationCount=1, childHeadAfterReplay=1, sixFieldMismatchDisposition="Denied",
                            sixFieldMismatchChildSequence=0, effectId="A"*51+"0", receiptSha256="a"*64,
                            replayedReceiptSha256="a"*64, auditRecordCount=1),
            "GH88-03": dict(missingAssertionStatus=401, wrongPurposeStatus=403, crossTenantStatus=403,
                            targetChildSequence=0, targetChildInvocations=0, disallowedWorkloadStatus=403,
                            callerConflictStatus=401, auditedDenialsRecorded=2),
            "GH88-04": dict(sharedChildId="shared-child-gh88-04", tenantAStream="tenant-iso-a:work:shared-child-gh88-04",
                            tenantBStream="tenant-iso-b:work:shared-child-gh88-04", crossTenantReferenceDisposition="Denied",
                            crossTenantChildInvocations=0, tenantAEffectId="B"*51+"0", tenantBEffectId="C"*51+"0"),
            "GH88-05": dict(defaultMaxDepthExceededAccepted=False, defaultMaxDepthEdgeReservedCount=0,
                            customMaxDepthExceededAccepted=False, customMaxDepthEdgeReservedCount=0,
                            missingQuotaAccepted=False, missingQuotaEdgeReservedCount=0,
                            exhaustedQuotaAccepted=False, exhaustedQuotaEdgeReservedCount=2),
        }
        report = dict(kind="gh88-fixture", runId="run-1", rules=rules, daprdPath="/daprd", scenarios=cases)
        evidence.verify_fixture(report, "run-1", rules, "/daprd")
        for key, value in (("runId", "old"), ("rules", rules[:-1]), ("kind", "deployment"),
                           ("scenarios", dict.fromkeys(cases, {})), ("daprdPath", "/other")):
            with self.assertRaises(ValueError, msg=key):
                evidence.verify_fixture({**report, key: value}, "run-1", rules, "/daprd")
        for case, key, value in (("GH88-01", "authorizeSequence", 1), ("GH88-02", "childInvocationCount", 2),
                                 ("GH88-02", "childHeadAfterReplay", True), ("GH88-02", "duplicateAdapterStatus", 200),
                                 ("GH88-02", "replayedReceiptSha256", "b"*64), ("GH88-03", "targetChildSequence", 1),
                                 ("GH88-04", "tenantBEffectId", "B"*51+"0"), ("GH88-05", "missingQuotaAccepted", True)):
            bad = copy.deepcopy(report)
            bad["scenarios"][case][key] = value
            with self.assertRaises(ValueError, msg=key):
                evidence.verify_fixture(bad, "run-1", rules, "/daprd")

    def test_delivery_binds_rendered_config_release_and_both_links(self):
        sources = dict.fromkeys(("Works", "CiCd", "Builds", "EventStore"), SAMPLE_COMMIT)
        tag = evidence.load_report(REPO_ROOT / "eng/builds-tuple.json")["releaseTag"]
        config = json.dumps({"buildsTag": tag}).encode()
        good = [config, config, tag.encode(), SAMPLE_COMMIT, SAMPLE_COMMIT]
        for index, replacement in ((None, None), (0, b'{}'), (1, b'{}'), (2, b'v6.17.6'), (3, '0'*40), (4, '0'*40)):
            responses = good.copy()
            if index is not None:
                responses[index] = replacement
            with mock.patch.object(subprocess, "check_output", side_effect=responses):
                result = verify_works_registry.works_delivery(REPO_ROOT, REPO_ROOT, REPO_ROOT, sources)
                self.assertEqual(bool(result["gaps"]), index is not None)

    def test_owner_diagnostics_are_bound_to_actual_outcomes_and_never_qualify(self):
        revision = "c64fd8387379d8ab3fe06978d135f79d5032e7f5"
        common = dict(platformRevision=SAMPLE_COMMIT, worksRevision=revision, runId="run-1",
                      candidateAcceptance=False, registryDeploymentQualified=False)
        actor = dict(**common, kind="actor-startup-diagnostic", actorSha256="a"*64, worksSha256="b"*64,
                     worksServerSha256="c"*64, catalogRoot="d"*64, instance="e"*32, intentCount=21,
                     registryIntents=["work/CreateWorkItem", "work-tree/ReserveWorkTreeEdge",
                                      "work-tree/AuthorizeChildCreation", "work-tree/AttachWorkTreeEdge",
                                      "work/SpawnChild", "work/AdmitChild", "work/RecordChildConflict", "work-tree/RequestChild"],
                     registration=dict(pid=123, startup="", catalogSha256="d"*64, assemblies={
                         "Hexalith.Works": "b"*64, "Hexalith.Works.Server": "c"*64,
                         "Hexalith.Works.Contracts": "5"*64, "Hexalith.EventStore.Server": "6"*64}),
                     incompleteIntentCount=20, incompleteRoot="f"*64,
                     refusals={
                         "incompleteCatalog": "DependencyNotAvailable: Works Registry declared adapters differ from catalog.",
                         "changedGrant": "Works Registry actor host policy differs from the composed policy.",
                         "missingConflict": "DependencyNotAvailable: Works Registry declared adapters differ from catalog.",
                         "changedConflict": "Works Registry actor host policy differs from the composed policy.",
                         "corruptedRoot": "The catalog instance differs from this environment descriptor binding.",
                     })
        owner = dict(**common, kind="synthetic-owner-diagnostic", tenant="tenant-alpha", source="ChildRequested",
                     sourceSequence=1, parent="work-001", parentBefore=4, parentAfter=5, admission="ChildAdmitted",
                     admissions=1, otherParentHead=4, adapterStatuses={"0": 503, "2": 503}, unreadableStatus=503,
                     child="child-001", authorizationSequence=3, created="WorkItemCreated", childHead=1, creations=1,
                     attached="EdgeAttached", replayHead=1, replayed=True, effectId="A"*51+"0", receiptSha256="a"*64,
                     replayedReceiptSha256="a"*64, registryHead=4, parentHead=5, childSha256="c"*64, replayedChildSha256="c"*64,
                     conflictProof=dict(source=5, parentHead=6, conflicts=1, replayed=True),
                     stale=dict(effectId="A"*51+"0", authorizationSequence=3, registryHead=4, disposition="Denied",
                                replayed=False, childHead=0, creations=0, receiptSha256="b"*64),
                     refusals=dict.fromkeys(("otherParent", "command", "domain", "tenant", "occurrence", "workload",
                                             "purpose", "source", "ordinal", "bytes", "token"), 403))
        args = ("run-1", SAMPLE_COMMIT, revision)
        evidence.verify_owner_diagnostics(actor, owner, *args)
        for key, value in (("otherParentHead", 5), ("creations", 2), ("refusals", {}), ("registryDeploymentQualified", True),
                           ("replayHead", True), ("replayedReceiptSha256", "d"*64), ("runId", "old"), ("adapterStatuses", {})):
            with self.assertRaises(ValueError, msg=key):
                evidence.verify_owner_diagnostics(actor, {**owner, key: value}, *args)
        for change in (dict(authorizationSequence=4), dict(replayed=True), dict(childHead=1), dict(creations=1),
                       dict(receiptSha256=owner["receiptSha256"]), dict(effectId="B"*51+"0"), dict(disposition="Success")):
            with self.assertRaises(ValueError):
                evidence.verify_owner_diagnostics(actor, owner | dict(stale=owner["stale"] | change), *args)
        for key in ("stale", "conflictProof", "childSha256", "replayedChildSha256", "registryHead", "parentHead"):
            with self.assertRaises(ValueError):
                evidence.verify_owner_diagnostics(actor, {k: v for k, v in owner.items() if k != key}, *args)
        for key in actor:
            bad = actor.copy()
            del bad[key]
            with self.assertRaises(ValueError, msg=key):
                evidence.verify_owner_diagnostics(bad, owner, *args)
        for key, value in (("registration", {}), ("worksServerSha256", "9"*64),
                           ("intentCount", 15), ("intentCount", 20), ("intentCount", 21.0),
                           ("incompleteIntentCount", 21), ("incompleteRoot", actor["catalogRoot"]),
                           ("incompleteRoot", "invalid"), ("instance", 10**31), ("missing", None),
                           ("candidateAcceptance", True), ("registryDeploymentQualified", True),
                           ("registryIntents", actor["registryIntents"][:-1])):
            with self.assertRaises(ValueError, msg=key):
                evidence.verify_owner_diagnostics({**actor, key: value}, owner, *args)
        for reason in actor["refusals"]:
            bad = copy.deepcopy(actor)
            del bad["refusals"][reason]
            with self.assertRaises(ValueError, msg=reason):
                evidence.verify_owner_diagnostics(bad, owner, *args)
            bad["refusals"][reason] = "generic startup failure"
            with self.assertRaises(ValueError, msg=reason):
                evidence.verify_owner_diagnostics(bad, owner, *args)

        historical = {key: value for key, value in actor.items() if key not in
                      ("registryIntents", "incompleteIntentCount", "incompleteRoot", "refusals")}
        historical.update(intentCount=15, missing="DependencyNotAvailable: Works live intent work/AdmitChild.")
        with self.assertRaises(ValueError):
            evidence.verify_owner_diagnostics(historical, owner, *args)
        previous = "4b6fd48e5a1b866329f4afc7e584fa9e0a0bcd94"
        historical["worksRevision"] = previous
        old_owner = dict(owner, worksRevision=previous)
        evidence.verify_owner_diagnostics(historical, old_owner, "run-1", SAMPLE_COMMIT, previous)
        del historical["missing"]
        with self.assertRaises(ValueError):
            evidence.verify_owner_diagnostics(historical, old_owner, "run-1", SAMPLE_COMMIT, previous)

    def test_owner_diagnostics_require_distinct_stale_and_replay_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            startup = dict(kind="actor-startup-diagnostic", runId="run", platformRevision="platform",
                           worksRevision=SAMPLE_COMMIT, candidateAcceptance=False, registryDeploymentQualified=False,
                           actorSha256="a"*64, worksServerSha256="b"*64, worksSha256="c"*64, eventStoreServerSha256="d"*64,
                           missing="DependencyNotAvailable: Works live intent work/AdmitChild.", intentCount=15)
            (root / "actor-startup.json").write_text(json.dumps(startup))
            methods = ["ActorHostValidatesRunScopedOwnerIntentsBeforeServing",
                       "OnlyTheRequestedParentInTheOriginalTenantCanAdmit",
                       "ActorRegistrationReadsOwnerBytesAndRequiresCurrentCreating",
                       "OwnerAdmissionAndFencedCreationPersistAcrossActorRestart",
                       "OwnerAdmissionAndFencedCreationPersistAcrossActorRestart"]
            (root / "owner.xml").write_text("<assembly>" + "".join(
                f'<test method="{name}" result="Pass"/>' for name in methods) + "</assembly>")
            first = dict(kind="seeded-owner-diagnostic", runId="run", owner=SAMPLE_COMMIT, outcome="stale",
                         requestSequence=1, admissionSequence=5, authorizationSequence=3, registryHead=4,
                         requestedParentHead=5, otherParentHead=4, childHead=0, admissions=1, creations=0,
                         receiptSha256=None)
            replayed = dict(first, outcome="replayed", childHead=1, creations=1, receiptSha256="a"*64)
            (root / "stale.json").write_text(json.dumps(first))
            (root / "replayed.json").write_text(json.dumps(replayed))
            evidence.verify_owner(root, "run", SAMPLE_COMMIT, "platform")
            with self.assertRaises(ValueError):
                evidence.verify_owner(root, "run", SAMPLE_COMMIT, "other")
            for change in (dict(owner="unrelated"), dict(runId="different"), dict(creations=2),
                           dict(otherParentHead=5), dict(receiptSha256=None), dict(outcome="stale")):
                (root / "replayed.json").write_text(json.dumps(replayed | change))
                with self.assertRaises(ValueError):
                    evidence.verify_owner(root, "run", SAMPLE_COMMIT, "platform")

    def test_owner_gaps_distinguishes_conditional_refusal_from_missing_delegation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            provider = root / "src/Hexalith.Works/Recovery/WorksProcessDelegationProvider.cs"
            provider.parent.mkdir(parents=True)
            refusal = 'if (streams is null) throw new InvalidOperationException("Registry delegation is unavailable for this occurrence.");'
            check = 'if (!await streams.MatchesEffectAsync(identity, causationId, command, payload, token)) throw new InvalidOperationException();'
            request = 'await authority.GetDelegationTokenAsync(request, token);'
            gap = "occurrence-bound Registry producer"
            provider.write_text("\n".join((refusal, check, request)))
            self.assertNotIn(gap, evidence.owner_gaps(root))
            for incomplete in (refusal, check, request, request + check):
                provider.write_text(incomplete)
                self.assertIn(gap, evidence.owner_gaps(root))

    def test_absent_owner_and_duplicate_proof_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertIn("RegistryChildCreationEvidenceAdapter", evidence.owner_gaps(root))
            self.assertIn("works.registry-admit delegation", evidence.owner_gaps(root))
            self.assertIn("works.registry-conflict delegation", evidence.owner_gaps(root))
            proof = root / "proof.json"
            proof.write_text('{"runId": "old", "runId": "new"}')
            with self.assertRaises(ValueError):
                evidence.load_report(proof)

    def test_verify_gate_xml_rejects_skips_failures_and_wrong_counts(self):
        with tempfile.TemporaryDirectory(prefix="works-reg-xml-") as tmp:
            xml_path = Path(tmp) / "platform-recovery.xml"
            methods = "".join(f'<test type="{verify_works_registry.FIXTURE_CLASS}" method="{name}" result="Pass" />'
                              for name in verify_works_registry.FIXTURE_METHODS)
            valid = '<assemblies><assembly total="5" passed="5" failed="0" skipped="0" errors="0">' + methods + '</assembly></assemblies>'
            xml_path.write_text(valid, encoding="utf-8")
            summary = verify_works_registry.verify_gate_xml(xml_path, expected_total=5)
            self.assertEqual(summary["passed"], 5)

            for mutated in (valid.replace("GH88_01", "foreign"), valid.replace("Pass", "Skip"), valid.replace(methods, "")):
                xml_path.write_text(mutated, encoding="utf-8")
                with self.assertRaises(ValueError):
                    verify_works_registry.verify_gate_xml(xml_path)

            for bad_attrs in (
                'total="5" passed="4" failed="0" skipped="1" errors="0"',
                'total="5" passed="4" failed="1" skipped="0" errors="0"',
                'total="4" passed="4" failed="0" skipped="0" errors="0"',
                'total="5" passed="5" failed="0" skipped="0" errors="1"',
            ):
                xml_path.write_text(
                    f"<assemblies><assembly {bad_attrs}>{methods}</assembly></assemblies>",
                    encoding="utf-8",
                )
                with self.assertRaises(ValueError, msg=bad_attrs):
                    verify_works_registry.verify_gate_xml(xml_path, expected_total=5)


if __name__ == "__main__":
    unittest.main()
