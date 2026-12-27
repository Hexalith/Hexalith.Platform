"""Evidence gates reject successful exits with incomplete or substituted execution."""
import copy
from contextlib import ExitStack
import hashlib
import http.client
import io
import itertools
import json
import os
import shutil
import socket
import subprocess
from pathlib import Path
import tempfile
import tarfile
import unittest
import zipfile
from unittest.mock import patch

import verify_works_host
from verify_works_host import (CROSS_CHECKS, DUMP_INVENTORY, PROOF_NAMES, PROOFS, RESTORE_PHASE, ROWS, SNAPSHOT_PHASE, SUPPORTING_CLASSES,
                               alert_cleared_after_raise, alert_raised_after, bind_persisted_outcomes, delegated_identity, fixture_sources,
                               platform_composition_literals, published_producers, require_unchanged_fixture_sources, utc_ticks,
                               require_archive_assembly, require_consumer_pin, require_consumer_pins, require_host_package_pins, require_identical_runtime,
                               require_passed_tests, require_published_runtime_source, required_phases, restored_fleet_matches,
                               selected_sdk_version, sha256, verify_host_records)

VERSION = '3.125.1'
DIGEST = 'a' * 64
HOOK_TYPE = 'Hexalith.Platform.Works.Runtime.WorksRecoveryHostingStartup'
VOLUME = 'works-sdk416-owned'
RETAINED = [{'role': 'retained-rollback', 'schedulerVolume': VOLUME}]
PREVIEW_MODEL = Path(__file__).resolve().parents[1] / 'src/Hexalith.Platform.Composition/WorksPreviewModel.cs'
LITERALS = {'DOTNET_ROLL_FORWARD': 'LatestMajor', 'EventStore__RateLimiting__PermitLimit': '8192', 'EventStore__RateLimiting__ConsumerPermitLimit': '8192',
            'Authentication__Workload__AllowedCallers__0': 'eventstore', 'Authentication__Workload__AllowedCallers__1': 'eventstore-admin',
            'Works__Recovery__UseSdkRuntime': 'true', 'Works__Projection__UseSdkDelivery': 'true'}


def identity(calls=2):
    actor = '01ARZ3NDEKTSV4RRFFQ69G5FAV'
    return {'tenant': 'sdk415-tenant', 'isDelegated': True, 'authenticatedWorkloadId': 'eventstore', 'originalActorId': actor,
            'userId': actor, 'partyId': 'party-416-executor', 'resolvedTenant': 'sdk415-tenant', 'resolvedParty': 'party-416-executor',
            'resolvedActor': actor, 'identityCalls': calls}


def compositions():
    """Platform's composed tracked values per resource, as the harness records them."""
    common = {'DOTNET_ENVIRONMENT': 'Development', 'DOTNET_ROLL_FORWARD': 'LatestMajor'}
    return {'eventstore': common | {key: value for key, value in LITERALS.items() if key.startswith('EventStore__RateLimiting__')},
            'works': common | {key: value for key, value in LITERALS.items() if not key.startswith('EventStore__RateLimiting__')},
            'eventstore-operations': dict(common), 'eventstore-admin': dict(common)}


def heads(count):
    return {f'source-{index}': {'expectedOwnerSequence': 2, 'expectedGlobalPosition': 10 + index,
                                'observed': {'OwnerSequenceNumber': 2, 'Position': 10 + index}} for index in range(count)}


def valid_states():
    """The smallest state per required phase that carries every qualifying proof field."""
    refused = {'receiverStatus': 403, 'callerStatus': 403}
    disposition = {'audit': {'Attempts': [{'Actor': 'synthetic-operator-416'}]}, 'acceptedCallerStatus': 204, 'beforeGeneration': 0,
                   'afterGeneration': 2, 'wrongPurpose': refused, 'wrongTenant': refused, 'wrongAggregate': refused,
                   'auditOutage': {'receiverStatus': 500, 'callerStatus': 500}}
    fleet = {'certificates/ca.crt': 'b' * 64, 'redis-key-count': '682'}
    runtime = {'/runtime/Hexalith.Works.dll': 'c' * 64}
    return {
        'platform-historical-lifecycle-tree-concurrent-claim-persisted': {'familyDigest': DIGEST, 'claimOutcomes': ['Completed', 'Rejected'],
                                                                         'lifecycle': {'Events': [{}] * 7}, 'replay': {'Status': 'Completed'}},
        'platform-historical-restart-replay-and-family': {'completed': True, 'claimCount': 1, 'familyDigest': DIGEST},
        'platform-executor-filtering-and-origin-tenant-publish-refusals': {'wrongCaller': 401, 'wrongPort': 401, 'forbiddenPublish': 403,
                                                                           'own': {'found': True}, 'visible': ['mine', 'queued', 'race'],
                                                                           'hidden': {'found': False}, 'wrongActor': 'Forbidden',
                                                                           'wrongTenant': 'Forbidden', 'unchangedFamily': DIGEST,
                                                                           'queryIdentity': identity()},
        'complete-supported-process-coverage': {'Complete': True, 'Unresolved': 0, 'RetainedCandidates': 12},
        'periodic-writers-disabled-readiness-degraded': {'status': 'Degraded'},
        # The startup point precedes the observed Degraded state; only the later raise qualifies.
        'disabled-recovery-otlp-alert-export': {'degradedObservedAt': '2026-10-19T07:00:05.1234567+00:00',
                                                'points': [{'Name': 'eventstore.domain.recovery.alert', 'Value': 1, 'ReceivedAt': '2026-10-19T07:00:01.0000000+00:00', 'UnixTimeNanoseconds': utc_ticks('2026-10-19T07:00:01Z') * 100},
                                                           {'Name': 'eventstore.domain.recovery.alert', 'Value': 1, 'ReceivedAt': '2026-10-19T07:00:06.0000000+00:00', 'UnixTimeNanoseconds': utc_ticks('2026-10-19T07:00:06Z') * 100}]},
        'durable-recovery-alert-export-and-clear': [{'Name': 'eventstore.domain.recovery.alert', 'Value': 1, 'UnixTimeNanoseconds': 10},
                                                    {'Name': 'eventstore.domain.recovery.alert', 'Value': 0, 'UnixTimeNanoseconds': 20}],
        'platform-named-redelivery-capture-through-commit-complete-family': {
            'redelivered': {'Outcomes': [{'Status': 1}]}, 'fenced': {'Outcomes': [{'Status': 2}]},
            'concurrentDelivery': {'redeliveryLogicalCount': 1}, 'before': {'Digest': DIGEST}, 'after': {'Digest': DIGEST},
            'negatives': {'wrongOrigin': 401, 'wrongOperation': 403}, 'queryIdentity': identity()},
        'platform-named-conflict-durable-quarantine-with-unchanged-family': {'acceptedFamilySha256': DIGEST, 'unchangedFamilySha256': DIGEST,
                                                                             'repeatedConflictCount': 1, 'conflict': {'SourceStream': 'item'},
                                                                             'queryIdentity': identity(1)},
        'platform-initial-projection-convergence': {'naturalCatchUp': True, 'heads': heads(12)},
        'platform-focused-projection-rebuild': {'concurrentDelivery': {'automaticCatchUpAfterCommit': True, 'oldGenerationStayedReadable': True,
                                                                       'after': {'Digest': DIGEST}, 'expectedDigest': DIGEST},
                                                'sources': ['source'] * 11, 'committed': {'Phase': 3}, 'queryIdentity': identity(4)},
        'platform-query-and-explicit-receipt-replay': {'query': {'found': True, 'latestAcceptedSourceSequence': 7},
                                                       'queryIdentity': identity(1),
                                                       'nonDelegatedFullTenantQuery': {'error': 'Forbidden', 'isDelegated': False,
                                                                                       'authenticatedWorkloadId': 'eventstore', 'identityCalls': 0},
                                                       'receipt': {'EffectId': 'EFFECT'}, 'conflictingReplayStatus': 500,
                                                       'durableCollisionCount': 1, 'attributedCollisionAudit': True},
        'successful-callback-no-periodic-recovery': {'witness': {'entries': [{}]}, 'processCandidate': True},
        'platform-two-host-ha-lost-firing-stale-callback-recovery': {
            'actualStaleCallbackObserved': True, 'staleSchedulerFireResumed': 1, 'retiredReminderRemovedAfterFiring': True,
            'beforeCallbacks': 1, 'afterCallbacks': 2, 'resumeCountAtPrimaryStop': 0, 'primaryStoppedBeforeDue': True,
            'trust': {'trustedClientAcceptedByServer': True, 'noClientCertificateRefusedByServer': True, 'foreignCaClientRefusedByServer': True,
                      'nameMismatchRejectedByProbe': True, 'serverIdentity': 'spiffe://public/ns/default/works'}},
        'cascade-expiry-restart-receipt-and-checkpoint': {'replay': {'ReplayObserved': True}, 'childExpired': 1, 'expiryReceipt': {'disposition': 0}},
        'concurrent-sdk-reminder-reissue-after-lost-scheduler-wakeup': {'callers': 2, 'persistedSchedulerReminder': {'actorType': 'WorksSdkReminderActor'}},
        'paged-process-candidates-pre-restart': {'expectedSources': 12, 'pages': [{}, {}, {}, {}]},
        'canonical-related-child-creation-gap': {'creationGap': {'ReasonCode': 'evidence-unavailable'}, 'existingChildCancellations': 0, 'readiness': 'Degraded'},
        'paged-process-restart-and-shared-store-owner-fencing': {'linkedPages': 4, 'candidates': [{}] * 12, 'staleOwnerWriteRefused': True,
                                                                 'concurrentOwners': 1, 'priorFence': 32, 'successorFence': 33},
        'protected-scoped-disposition-audit-before-mutation': disposition,
        'callback-protected-scoped-disposition-audit-before-mutation': copy.deepcopy(disposition),
        'platform-sdk-named-mode-legacy-route-refused': {'legacyRouteStatus': 404, 'missingChannelStatus': 401,
                                                         'acceptedFamilySha256': DIGEST, 'unchangedFamilySha256': DIGEST},
        'child-resume-noop-restart-receipt-and-checkpoint': {'replay': {'ReplayObserved': True, 'Disposition': 2}, 'checkpoint': {'Checkpoint': 4}},
        'five-child-persisted-target-receipts': [{'receipt': {'purpose': 'works.cascade-cancel', 'disposition': 0}, 'cancelled': 1}] * 5,
        'cascade-restart-receipt-and-checkpoint': {'receipt': {'effectId': 'CASCADE'}, 'committedEffect': 'CASCADE', 'checkpoint': {'Checkpoint': 7}},
        SNAPSHOT_PHASE: {'fleet': fleet | {DUMP_INVENTORY: 'd' * 64}, 'runtimeHashes': runtime, 'schedulerVolume': VOLUME},
        RESTORE_PHASE: {'convergence': {'query': {'found': True, 'conversationCorrelationId': {'value': 'synthetic-capture-416-0123456789'}},
                                        'queryIdentity': identity(1),
                                        'receipt': {'Replayed': True, 'Disposition': 2, 'EffectId': 'EFFECT'}, 'resumedCount': 1,
                                        'restoredSweep': {'Complete': True, 'Unresolved': 0, 'RetainedCandidates': 12},
                                        'durableCollisionCount': 1, 'restoredOperatorAuditAttempts': 1},
                        'fleet': copy.deepcopy(fleet), 'runtimeHashes': copy.deepcopy(runtime), 'dateResumed': 1, 'childCancelled': 1,
                        'childExpired': 1, 'restoredConfigurationVerified': True},
    }


class WorksEvidenceGateTests(unittest.TestCase):
    def test_file_host_identity_requires_the_actual_selected_public_graph_and_deployment(self):
        output = self.directory()
        host = output / 'bin/apphost.cs/release'
        host.mkdir(parents=True)
        for name in ('apphost.dll', 'Hexalith.Platform.Composition.dll', 'Hexalith.Platform.Works.Runtime.dll'):
            (host / name).write_bytes(b'fresh host fixture')
        assets = output / 'obj/apphost.cs/project.assets.json'
        assets.parent.mkdir(parents=True)
        libraries = {name + '/' + VERSION: {'type': 'package'} for name in
                     ('Hexalith.EventStore.Aspire', 'Hexalith.EventStore.ServiceDefaults')}
        assets.write_text(json.dumps({'libraries': libraries}))
        observed = {name.rsplit('/', 1)[0]: {'version': VERSION} for name in libraries}
        with patch('verify_works_host.published_producers', return_value=observed) as bind:
            self.assertEqual(verify_works_host.file_host_sdk_identity(output, VERSION), observed)
            bind.assert_called_once_with(assets, host, VERSION)
            for mutated in ({'Hexalith.EventStore.Aspire/4.2.0': {'type': 'package'}},
                            {'Hexalith.EventStore.Aspire/' + VERSION: {'type': 'project'}}, {}):
                assets.write_text(json.dumps({'libraries': mutated}))
                with self.subTest(mutated=mutated), self.assertRaisesRegex(ValueError, 'selected public SDK'):
                    verify_works_host.file_host_sdk_identity(output, VERSION)
            assets.write_text(json.dumps({'libraries': libraries}))
            other = output / 'obj/project.assets.json'
            other.write_bytes(assets.read_bytes())
            with self.assertRaisesRegex(ValueError, 'exactly one restored assets graph'):
                verify_works_host.file_host_sdk_identity(output, VERSION)

    def test_works_execution_helpers_are_explicitly_hash_bound(self):
        helpers = set(verify_works_host.VERIFIER_HELPERS)
        self.assertEqual(helpers, {
            "verify_works_producer.py", "works_toolchain.py", "isolated_daprd.py", "retained_works_host.py",
            "retained-works-host/manifest.json", "retained-works-host/works-source.tar.gz",
            "works_host_snapshot.py", "works_verifier_command.py", "works_managed_runtime.py",
            "current_catalog_view.py", "builds_tuple.py", "builds_tool_lock.py",
        })
        self.assertEqual(len(helpers), len(verify_works_host.VERIFIER_HELPERS))
        for name in helpers:
            self.assertTrue((Path(__file__).parent / name).is_file(), name)

    def test_full_and_ci_profiles_record_their_real_dependency_checks_and_same_live_requirement(self):
        full = verify_works_host.verification_profile('full')
        ci = verify_works_host.verification_profile('ci')
        self.assertEqual(full['consumerConfigurations'], ['Debug', 'Release'])
        self.assertNotIn('agentsConfiguration', full)
        self.assertEqual(ci['consumerConfigurations'], ['Release'])
        self.assertEqual(ci['agentsConfiguration'], 'Release')
        self.assertEqual(ci['sourceConformance'], 'not-requested; full-local-profile-only')
        self.assertEqual(full['liveProofs'], ci['liveProofs'])
        with self.assertRaises(ValueError): verify_works_host.verification_profile('reduced')

    def test_ci_consumer_builds_are_release_and_package_only(self):
        for project in ['apphost.cs', 'tests/consumer.csproj']:
            for configuration in verify_works_host.verification_profile('ci')['consumerConfigurations']:
                command = verify_works_host.consumer_build_command(project, configuration, VERSION)
                self.assertEqual(command[command.index('-c') + 1], 'Release')
                self.assertIn('-p:NuGetAudit=true', command)
                self.assertIn('-p:NuGetAuditMode=all', command)
                self.assertIn('-p:NuGetAuditLevel=low', command)
                self.assertNotIn('-p:NuGetAudit=false', command)
                self.assertIn('-p:UseHexalithProjectReferences=false', command)
                self.assertIn('-p:UseNuGetDeps=true', command)
                self.assertIn('-p:HexalithEventStoreFromSource=false', command)
                self.assertIn('-p:HexalithPolymorphicSerializationsFromSource=false', command)
                self.assertNotIn('-p:UseHexalithProjectReferences=true', command)
        debug = verify_works_host.consumer_build_command('consumer.csproj', 'Debug', VERSION)
        self.assertIn('-p:NuGetAudit=true', debug)
        self.assertIn('-p:NuGetAuditMode=all', debug)
        self.assertIn('-p:NuGetAuditLevel=low', debug)
        self.assertIn('-p:UseHexalithProjectReferences=true', debug)
        self.assertIn('-p:UseNuGetDeps=false', debug)
        self.assertIn('-p:HexalithEventStoreFromSource=true', debug)
        self.assertIn('-p:HexalithPolymorphicSerializationsFromSource=true', debug)

    def test_file_host_outputs_bind_exactly_one_complete_sdk_layout(self):
        required = ('apphost.dll', 'Hexalith.Platform.Composition.dll', 'Hexalith.Platform.Works.Runtime.dll')
        for relative in ('bin/release', 'bin/apphost.cs/release'):
            with self.subTest(layout=relative):
                output = self.directory()
                expected = output / relative
                expected.mkdir(parents=True)
                for name in required:
                    (expected / name).write_bytes(b'actual test body')
                self.assertEqual(verify_works_host.file_host_directory(output), expected)
                (expected / required[-1]).unlink()
                with self.assertRaisesRegex(ValueError, 'exactly one complete known output'):
                    verify_works_host.file_host_directory(output)
        output = self.directory()
        with self.assertRaisesRegex(ValueError, 'exactly one complete known output'):
            verify_works_host.file_host_directory(output)
        for relative in ('bin/release', 'bin/apphost.cs/release'):
            directory = output / relative
            directory.mkdir(parents=True)
            for name in required:
                (directory / name).write_bytes(b'ambiguous test body')
        with self.assertRaisesRegex(ValueError, 'exactly one complete known output'):
            verify_works_host.file_host_directory(output)

    def test_r10_points_at_the_current_workload_policy_and_attaches_all_live_commands(self):
        self.assertEqual(ROWS['R10'][3], 'src/Hexalith.Works/Runtime/WorksDomainAdapters.cs')
        names = ['retained-host-preflight', 'platform-registry', 'platform-recovery', 'platform-historical', 'platform-ha', 'platform-mtls', 'platform-projection']
        commands = [{'name': name, 'exitCode': 0} for name in names + ['build-only']]
        self.assertEqual(verify_works_host.target_commands(commands), commands[:-1])

    def test_proof_rows_scope_target_commands_to_each_rows_actual_live_lanes(self):
        self.assertEqual(verify_works_host.required_phases(), set(verify_works_host.PHASE_COMMANDS))
        names = ['retained-host-preflight', 'platform-registry', 'platform-recovery', 'platform-historical', 'platform-ha', 'platform-mtls', 'platform-projection']
        commands = [{'name': name, 'exitCode': 0} for name in names + ['build-only']]
        expected_by_row = {
            'R1': ['platform-recovery', 'platform-historical'],
            'R2': ['platform-recovery'],
            'R3': ['platform-recovery', 'platform-historical'],
            'R4': ['platform-recovery', 'platform-projection'],
            'R5': ['platform-recovery', 'platform-historical'],
            'R6': ['platform-recovery', 'platform-ha'],
            'R7': ['platform-recovery'],
            'R8': ['platform-recovery'],
            'R9': ['platform-recovery'],
            'R10': ['platform-recovery', 'platform-historical', 'platform-ha', 'platform-mtls'],
            'R11': ['platform-recovery'],
        }
        self.assertEqual(set(expected_by_row), set(ROWS))
        for row, expected_names in expected_by_row.items():
            with self.subTest(row=row):
                scoped = verify_works_host.target_commands(commands, row=row)
                self.assertEqual([entry['name'] for entry in scoped], expected_names)
                self.assertNotIn('retained-host-preflight', [entry['name'] for entry in scoped])
                self.assertNotIn('build-only', [entry['name'] for entry in scoped])
        self.assertEqual(
            {name for expected_names in expected_by_row.values() for name in expected_names},
            {'platform-recovery', 'platform-historical', 'platform-ha', 'platform-mtls', 'platform-projection'},
        )
        with self.assertRaisesRegex(ValueError, r'^Unknown Works proof row: R99$'):
            verify_works_host.target_commands(commands, row='R99')
        trimmed = {phase: command for phase, command in verify_works_host.PHASE_COMMANDS.items() if phase != verify_works_host.FOCUSED_REBUILD}
        with patch.object(verify_works_host, 'PHASE_COMMANDS', trimmed), \
                self.assertRaisesRegex(ValueError, r'^Unmapped proof phases for R4: platform-focused-projection-rebuild$'):
            verify_works_host.target_commands(commands, row='R4')
        with patch.object(verify_works_host, 'ROW_EXTRA_TARGET_COMMANDS', {'R10': ('retained-host-preflight',)}), \
                self.assertRaisesRegex(ValueError, r'^Invalid row target commands for R10: retained-host-preflight$'):
            verify_works_host.target_commands(commands, row='R10')

    def test_linked_composition_source_exception_is_bound_from_the_compiled_root_and_detects_mutation(self):
        works = self.directory()
        platform = self.directory()
        identity = works / 'references/Hexalith.Platform/src/Hexalith.Platform.Identity'
        stale = works / 'references/Hexalith.Platform/src/Hexalith.Platform.Composition'
        compiled = platform / 'src/Hexalith.Platform.Composition'
        for directory, project in ((identity, 'Identity'), (stale, 'Composition'), (compiled, 'Composition')):
            directory.mkdir(parents=True)
            (directory / 'Adapter.cs').write_text('// original ' + project)
            (directory / 'bin').mkdir()
            (directory / 'bin/Generated.cs').write_text('// excluded')
        (identity / 'Hexalith.Platform.Identity.csproj').write_text('<Project />')
        (stale / 'Hexalith.Platform.Composition.csproj').write_text('<Project />')
        (compiled / 'Hexalith.Platform.Composition.csproj').write_text(
            '<Project><ItemGroup><Compile Include="../../DaprSelfHostedMtls.cs" Link="DaprSelfHostedMtls.cs" />'
            '<EmbeddedResource Include="../../eng/ext-secrets-1/public-joint-plan.json" /></ItemGroup></Project>')
        linked = platform / 'DaprSelfHostedMtls.cs'
        linked.write_text('// linked control plane')
        resource = platform / 'eng/ext-secrets-1/public-joint-plan.json'
        resource.parent.mkdir(parents=True)
        resource.write_text('{"plan":"compiled"}')
        test_project = works / 'tests/Hexalith.Works.IntegrationTests/Hexalith.Works.IntegrationTests.csproj'
        test_project.parent.mkdir(parents=True)
        test_project.write_text('<Project />')
        with patch('verify_works_host.subprocess.check_output', return_value='fixture-commit\n'):
            before = verify_works_host.linked_fixture_snapshot(works, platform)
            self.assertEqual(before['compositionRoot'], str(platform))
            self.assertIn(str(compiled / 'Adapter.cs'), before['sourceFiles'])
            self.assertIn(str(linked), before['sourceFiles'])
            self.assertIn(str(resource), before['sourceFiles'])
            self.assertIn(str(identity / 'Adapter.cs'), before['sourceFiles'])
            self.assertFalse(any(name.startswith(str(stale)) for name in before['sourceFiles']))
            self.assertFalse(any('/bin/' in name for name in before['sourceFiles']))
            # The uncompiled Works dependency copy is not the bound exception.
            (stale / 'Adapter.cs').write_text('// changed uncompiled copy')
            self.assertEqual(verify_works_host.linked_fixture_snapshot(works, platform), before)
            for path in (compiled / 'Adapter.cs', linked, resource):
                with self.subTest(path=path.name):
                    original = path.read_text()
                    path.write_text('// changed compiled composition')
                    after = verify_works_host.linked_fixture_snapshot(works, platform)
                    self.assertNotEqual(before['sourceFiles'][str(path)], after['sourceFiles'][str(path)])
                    path.write_text(original)
            resource.unlink()
            with self.assertRaises(FileNotFoundError):
                verify_works_host.linked_fixture_snapshot(works, platform)

    def test_linked_fixture_sources_remain_bound_below_output_named_workspace_parents(self):
        for parent in ('bin', 'obj'):
            with self.subTest(parent=parent):
                workspace = self.directory() / parent
                works, platform = workspace / 'works', workspace / 'platform'
                identity = works / 'references/Hexalith.Platform/src/Hexalith.Platform.Identity'
                composition = platform / 'src/Hexalith.Platform.Composition'
                parties = works / 'references/Hexalith.Parties'
                for directory, name in ((identity, 'Identity'), (composition, 'Composition')):
                    directory.mkdir(parents=True)
                    (directory / 'Adapter.cs').write_text('// source')
                    (directory / ('Hexalith.Platform.' + name + '.csproj')).write_text('<Project />')
                    for output in ('bin', 'obj'):
                        (directory / output).mkdir()
                        (directory / output / 'Generated.cs').write_text('// excluded')
                (composition / 'Hexalith.Platform.Composition.csproj').write_text(
                    '<Project><Compile Include="../../Linked.cs" /><Compile Include="../../obj/Generated.cs" /></Project>')
                (platform / 'Linked.cs').write_text('// linked')
                project = works / 'tests/Hexalith.Works.IntegrationTests/Hexalith.Works.IntegrationTests.csproj'
                project.parent.mkdir(parents=True)
                project.write_text('<Project><Compile Include="$(HexalithPartiesRoot)/src/Authority.cs" />'
                                   '<Compile Include="$(HexalithPartiesRoot)/obj/Generated.cs" /></Project>')
                authority = parties / 'src/Authority.cs'
                authority.parent.mkdir(parents=True)
                authority.write_text('// authority')
                with patch('verify_works_host.subprocess.check_output', return_value='a' * 40 + '\n'):
                    before = verify_works_host.linked_fixture_snapshot(works, platform)
                    expected = {str(identity / 'Adapter.cs'), str(identity / 'Hexalith.Platform.Identity.csproj'),
                                str(composition / 'Adapter.cs'), str(composition / 'Hexalith.Platform.Composition.csproj'),
                                str(platform / 'Linked.cs'), str(authority)}
                    self.assertEqual(set(before['sourceFiles']), expected)
                    for path in (identity / 'Adapter.cs', composition / 'Adapter.cs', platform / 'Linked.cs', authority):
                        original = path.read_text()
                        path.write_text('// changed')
                        self.assertNotEqual(before, verify_works_host.linked_fixture_snapshot(works, platform))
                        path.write_text(original)

    def test_ci_execution_records_release_checks_without_claiming_absent_debug_success(self):
        works = self.directory()
        artifacts = self.directory() / 'evidence'
        args = type('Args', (), {'works_root': works, 'runtime_sdk_root': None, 'artifacts_path': artifacts,
                                'prepare_only': False, 'profile': 'ci'})()
        snapshot = {'root': str(works), 'commit': 'c', 'sourceFiles': {'src/Hexalith.Works/Hexalith.Works.csproj': DIGEST}, 'inventorySha256': 'i'}
        def command(arguments, **kwargs):
            name = Path(kwargs['stdout'].name).stem
            if name == 'platform-file-host-release': raise RuntimeError('stopped after profile checks')
            return subprocess.CompletedProcess(arguments, 0)
        with patch('verify_works_host.selected_sdk_version', return_value=VERSION), \
                patch('verify_works_host.works_managed_runtime.inventory', return_value={'version': '11.0.1'}), \
                patch('verify_works_host.require_consumer_pins', return_value={}), \
                patch('verify_works_host.require_host_package_pins', return_value={}), \
                patch('verify_works_host.source_snapshot', return_value=snapshot), \
                patch('verify_works_host.fixture_sources', return_value={}), \
                patch('verify_works_host.canonical_source_snapshot', return_value=snapshot), \
                patch('verify_works_host.linked_fixture_snapshot', return_value={}) as linked, \
                patch('verify_works_host.sha256', return_value=DIGEST), \
                patch('verify_works_host.require_passed_tests', return_value={'total': 1, 'passed': 1, 'skipped': 0}), \
                patch('verify_works_host.run_owned', side_effect=command):
            self.assertEqual(verify_works_host.run_verification(args), 1)
        # The Composition exception is bound from the Platform tree passed to the consumer as PlatformWorksRuntimeRoot.
        platform = Path(verify_works_host.__file__).resolve().parents[1]
        self.assertEqual(linked.call_args.args, (works, platform))
        ledger = json.loads((artifacts / 'ledger.json').read_text())
        self.assertEqual(ledger['profile']['name'], 'ci')
        self.assertIn('Release', ledger['checks'])
        self.assertNotIn('Debug', ledger['checks'])
        self.assertNotIn('agentsFull', ledger['checks'])
        self.assertNotIn('agentsProducerContext', ledger)
        self.assertNotIn('catalogContexts', ledger)
        self.assertEqual(set(ledger['sourceProducers']), {'worksRuntimeSdk'})
        self.assertIn('stopped after profile checks', ledger['failure'])
        self.assertEqual([entry['name'] for entry in ledger['commands']],
                         ['platform-tests-build-release', 'platform-tests-release', 'platform-file-host-release'])
        for entry in ledger['commands']:
            if entry['command'][0] == 'dotnet':
                self.assertIn('-p:UseHexalithProjectReferences=false', entry['command'])
                self.assertIn('-p:UseNuGetDeps=true', entry['command'])

    def run_until_live_lanes(self, runtime_bytes, isolated_hash=None, finish=False, final_error=None,
                            observed_runtime_envs=None, profile='ci', observed_model_envs=None, runtime_sdk_root=None,
                            command_effect=None, monotonic_clock=None, prepare_only=False,
                            platform_source_binding=None, producers=None, omit_consumer_files=(),
                            snapshot_verify_result=None, snapshot_verify_error=None,
                            observed_canonical_calls=None, observed_snapshot_calls=None):
        """Drive the real gate sequence through toolchain qualification and optionally final acceptance."""
        works = self.directory()
        omitted = set(omit_consumer_files)
        for _, _, _, consumer in ROWS.values():
            if not consumer.startswith('P/') and consumer not in omitted:
                (works / consumer).parent.mkdir(parents=True, exist_ok=True)
                (works / consumer).write_text('// consumer')
        project = works / "src/Hexalith.Works/Hexalith.Works.csproj"
        project.parent.mkdir(parents=True, exist_ok=True)
        project.write_text("<Project/>")
        targets = works / verify_works_host.PROOF_TARGETS
        targets.parent.mkdir(parents=True, exist_ok=True)
        targets.write_text('<Project/>')
        artifacts = self.directory() / 'evidence'
        runtime = self.directory() / 'daprd'
        runtime.write_bytes(runtime_bytes)
        runtime.chmod(0o755)
        platform = Path(verify_works_host.__file__).resolve().parents[1]
        qualified = hashlib.sha256(b'qualified runtime').hexdigest()
        pins = {'daprCli': '1.18.2', 'daprRuntime': '1.18.7', 'linuxAmd64DaprdSha256': qualified,
                'catalog': str(platform / verify_works_host.CATALOG), 'catalogSha256': DIGEST}
        args = type('Args', (), {'works_root': works, 'runtime_sdk_root': runtime_sdk_root, 'artifacts_path': artifacts,
                                'prepare_only': prepare_only, 'profile': profile,
                                'platform_source_binding': platform_source_binding})()
        snapshot = {'root': str(works), 'commit': 'c', 'sourceFiles': {'src/Hexalith.Works/Hexalith.Works.csproj': DIGEST}, 'inventorySha256': 'i'}
        if producers is None:
            producers = {package: {'version': VERSION} for _, package, _, _ in ROWS.values()} | {'Hexalith.EventStore.Client': {'version': VERSION}}

        def canonical_stub(root, *, execution_root=None):
            if observed_canonical_calls is not None:
                observed_canonical_calls.append((Path(root), execution_root))
            return snapshot | {'root': str(root)}

        def snapshot_verify_stub(manifest, target_platform):
            if observed_snapshot_calls is not None:
                observed_snapshot_calls.append((manifest, target_platform))
            if snapshot_verify_error is not None:
                raise snapshot_verify_error
            return snapshot_verify_result

        def command(arguments, **kwargs):
            if monotonic_clock is not None:
                monotonic_clock[0] += 2.5
            name = Path(kwargs['stdout'].name).stem
            if observed_model_envs is not None and name in ('platform-tests-debug', 'platform-tests-release'):
                observed_model_envs.append((name, kwargs['env']))
            if observed_runtime_envs is not None and verify_works_host.target_commands([{'name': name}]):
                observed_runtime_envs.append(kwargs['env'])
            if verify_works_host.target_commands([{'name': name}]) and not finish:
                raise RuntimeError('stopped at live lane ' + name)
            if name == 'platform-file-host-release':
                output = artifacts / 'host/bin/release'
                output.mkdir(parents=True)
                for filename in ('apphost.dll', 'Hexalith.Platform.Composition.dll', 'Hexalith.Platform.Works.Runtime.dll'):
                    (output / filename).write_bytes(b'fresh test host output')
            if name == 'works-consumer-release':
                output = artifacts / 'consumer/bin/Hexalith.Works.IntegrationTests/release'
                output.mkdir(parents=True)
                for suffix in ('', '.dll', '.deps.json', '.runtimeconfig.json'):
                    (output / ('Hexalith.Works.IntegrationTests' + suffix)).write_text('qualified output')
            if name.startswith('runtime-release-prebuild-'):
                project = next(Path(arg) for arg in arguments if str(arg).endswith('.csproj'))
                output = artifacts / 'runtime/bin' / project.stem / 'release'
                output.mkdir(parents=True)
                (output / (project.stem + '.dll')).write_bytes(b'actual post-reference Works body')
            if name.startswith('registry-Hexalith.'):
                output = artifacts / 'registry-runtime/bin' / name.removeprefix('registry-') / 'release'
                output.mkdir(parents=True)
                (output / 'Hexalith.Works.Server.dll').write_bytes(b'owner')
            if name == 'works-consumer-supporting':
                consumer = json.loads((artifacts / 'ledger.json').read_text())['consumer']
                self.assertEqual(Path(consumer['root']), Path(arguments[0]).parent)
                self.assertEqual(len(consumer['artifacts']), 4)
            if name in ('selected-runtime-binaries', 'retained-host-preflight'):
                path = Path(kwargs['env']['WORKS_SDK_PROOF_EVIDENCE_PATH'])
                path.write_text(json.dumps({'phase': name, 'state': {'files': 1}}) + '\n')
            if command_effect is not None:
                result = command_effect(name, arguments, kwargs)
                if result is not None:
                    return result
            return subprocess.CompletedProcess(arguments, 0)

        prepare = verify_works_host.isolated_daprd.prepare

        def isolated(directory, path, port):
            binding = prepare(directory, path, port)
            return binding | ({'runtimeSha256': isolated_hash} if isolated_hash else {})

        with ExitStack() as final_checks, \
                patch('verify_works_host.selected_sdk_version', return_value=VERSION), \
                patch('verify_works_host.works_managed_runtime.inventory', return_value={'version': '11.0.1'}), \
                patch('verify_works_host.require_consumer_pins', return_value={}), \
                patch('verify_works_host.require_host_package_pins', return_value={}), \
                patch('verify_works_host.source_snapshot', return_value=snapshot), \
                patch('verify_works_host.fixture_sources', return_value={}), \
                patch('verify_works_host.canonical_source_snapshot', side_effect=canonical_stub), \
                patch('verify_works_host.linked_fixture_snapshot', return_value={}), \
                patch('verify_works_host.sha256', return_value=DIGEST), \
                patch('verify_works_host.require_passed_tests', return_value={'total': 1, 'passed': 1, 'skipped': 0}), \
                patch('verify_works_host.published_producers', return_value=producers), \
                patch('verify_works_host.require_published_runtime_source', return_value={}), \
                patch('verify_works_host.ET.parse', return_value=verify_works_host.ET.ElementTree(verify_works_host.ET.fromstring(
                    '<Project><HexalithAspireHostingDaprVersion>1.0.0</HexalithAspireHostingDaprVersion></Project>'))), \
                patch('verify_works_host.select_control_plane_ports', return_value={'sentry': 41001, 'placement': 41002, 'scheduler': 41003}), \
                patch('verify_works_host.isolated_daprd.prepare', side_effect=isolated), \
                patch('works_toolchain.load', return_value=pins), \
                patch('works_toolchain.subprocess.check_output', return_value='CLI version: 1.18.2\nRuntime version: 1.18.7'), \
                patch.dict(os.environ, {'WORKS_PLATFORM_DAPRD': str(runtime)}), \
                patch('verify_works_host.run_owned', side_effect=command):
            if platform_source_binding is not None:
                final_checks.enter_context(
                    patch('verify_works_host.works_host_snapshot.verify', side_effect=snapshot_verify_stub))
            if monotonic_clock is not None:
                final_checks.enter_context(patch('verify_works_host.time.monotonic', side_effect=lambda: monotonic_clock[0]))
            final_checks.enter_context(patch('verify_works_host.works_host_snapshot.pinned_owner', return_value='a' * 40))
            # Exercise the historical parity pipeline only with the command runner mocked.
            final_checks.enter_context(patch('verify_works_host.require_registry_access'))
            final_checks.enter_context(patch('verify_works_host.works_host_snapshot.registry_owner_identity',
                                             return_value={'root': str(works), 'commit': 'a' * 40}))
            final_checks.enter_context(patch.dict(os.environ, {'WORKS_REGISTRY_TENANT': 'sdk415-tree-probe',
                                                               'WORKS_REGISTRY_BEARER_FILE': str(works.parent / 'credential')}))
            final_checks.enter_context(patch('verify_works_host.file_host_sdk_identity', return_value=producers))
            final_checks.enter_context(patch('verify_works_host.runtime_source_snapshot',
                                             side_effect=lambda root: snapshot | {'root': str(root)}))
            final_checks.enter_context(patch('verify_works_host.qualify_runtime_source', return_value={}))
            for target, value in (('require_identical_runtime', {}), ('retained_works_host.prepare', {}),
                                  ('verify_host_records', []), ('registry_callbacks', []), ('isolated_daprd.verify', {})):
                final_checks.enter_context(patch('verify_works_host.' + target, return_value=value))
            closure = final_checks.enter_context(patch('verify_works_host.require_unchanged_inputs', side_effect=final_error))
            outcomes = final_checks.enter_context(patch('verify_works_host.bind_persisted_outcomes', return_value={'complete': True}))
            try:
                exit_code = verify_works_host.run_verification(args)
            finally:
                ledger_path = artifacts / 'ledger.json'
                if ledger_path.is_file():
                    platform_tests_artifacts = json.loads(ledger_path.read_text()).get('platformTestsArtifacts')
                    if platform_tests_artifacts:
                        self.addCleanup(shutil.rmtree, platform_tests_artifacts, ignore_errors=True)
            expected_exit = 0 if (finish or prepare_only) and final_error is None and snapshot_verify_error is None else 1
            self.assertEqual(exit_code, expected_exit)
            if finish and snapshot_verify_error is None:
                closure.assert_called_once()
                self.assertEqual(closure.call_args.args[1:4], (works, platform, platform_source_binding))
                if final_error is None:
                    outcomes.assert_called_once()
                else:
                    outcomes.assert_not_called()
            elif prepare_only:
                closure.assert_not_called()
                outcomes.assert_not_called()
        return json.loads((artifacts / 'ledger.json').read_text()), artifacts, qualified

    def test_malformed_first_binary_record_refuses_before_telemetry_or_any_topology_start(self):
        def malformed(name, arguments, kwargs):
            if name == 'selected-runtime-binaries':
                # The failed hosted writer put the payload beside phase instead of inside state.
                Path(kwargs['env']['WORKS_SDK_PROOF_EVIDENCE_PATH']).write_text(
                    json.dumps({'phase': 'selected-runtime-binary-capture-preflight', 'files': 42, 'totalBytes': 128}) + '\n')
        ledger, artifacts, _ = self.run_until_live_lanes(b'qualified runtime', command_effect=malformed)
        names = [entry['name'] for entry in ledger['commands']]
        self.assertEqual(names[-1], 'selected-runtime-binaries')
        self.assertFalse(set(names) & {'platform-telemetry', 'retained-host-preflight', 'platform-recovery'})
        self.assertIn(str(artifacts / 'persisted-states.jsonl') + ':1:', ledger['failure'])
        self.assertIn('no phase or state', ledger['failure'])
        self.assertEqual(ledger['commands'][-1]['exitCode'], 0)
        self.assertIn('failure', ledger['commands'][-1])

    def test_valid_incomplete_prefix_and_list_state_continue_to_later_commands(self):
        def append_list(name, arguments, kwargs):
            if name == 'selected-runtime-binaries':
                with Path(kwargs['env']['WORKS_SDK_PROOF_EVIDENCE_PATH']).open('a') as output:
                    output.write(json.dumps({'phase': 'five-child-persisted-target-receipts', 'state': [1, 2]}) + '\n')
        ledger, _, _ = self.run_until_live_lanes(b'qualified runtime', command_effect=append_list)
        self.assertIn('stopped at live lane retained-host-preflight', ledger['failure'])
        binary = next(entry for entry in ledger['commands'] if entry['name'] == 'selected-runtime-binaries')
        self.assertEqual(binary['persistedPrefix']['records'], 2)
        self.assertIn('platform-telemetry', [entry['name'] for entry in ledger['commands']])

    def test_command_timings_survive_success_nonzero_timeout_and_launch_error(self):
        for failure in ('nonzero', 'nonzero_bad_evidence', 'timeout', 'launch_error'):
            clock = [100.0]
            def command_failure(name, arguments, kwargs):
                if name == 'platform-telemetry':
                    clock[0] += 4.75
                    if failure == 'launch_error':
                        raise FileNotFoundError('missing verifier executable')
                    kwargs['stdout'].write('retained command output')
                    if failure == 'timeout':
                        raise subprocess.TimeoutExpired(arguments, 1800)
                    if failure == 'nonzero_bad_evidence':
                        Path(kwargs['env']['WORKS_SDK_PROOF_EVIDENCE_PATH']).write_text('{broken')
                    return subprocess.CompletedProcess(arguments, 17)
            with self.subTest(failure=failure):
                ledger, artifacts, _ = self.run_until_live_lanes(b'qualified runtime', command_effect=command_failure, monotonic_clock=clock)
                expected = {'timeout': 'TimeoutExpired', 'launch_error': 'FileNotFoundError: missing verifier executable'}
                self.assertIn(expected.get(failure, 'platform-telemetry failed'), ledger['failure'])
                for entry in ledger['commands']:
                    started = verify_works_host.datetime.fromisoformat(entry['startedAtUtc'])
                    finished = verify_works_host.datetime.fromisoformat(entry['finishedAtUtc'])
                    self.assertEqual(started.utcoffset().total_seconds(), 0)
                    self.assertGreaterEqual(finished, started)
                    self.assertEqual(entry['elapsedSeconds'], 7.25 if entry['name'] == 'platform-telemetry' else 2.5)
                    self.assertIn('sha256', entry)
                failed = ledger['commands'][-1]
                self.assertIn('failure', failed)
                self.assertEqual((artifacts / failed['log']).read_text(), '' if failure == 'launch_error' else 'retained command output')
                if failure not in ('timeout', 'launch_error'):
                    self.assertEqual(failed['exitCode'], 17)
                    self.assertNotIn('persistedPrefix', failed)
                    self.assertNotIn('malformed', ledger['failure'])
                else:
                    self.assertNotIn('exitCode', failed)

    def test_model_owner_preparation_reuses_the_parent_sdk_build_context_in_both_profiles(self):
        for profile, explicit_sdk in (('full', False), ('full', True), ('ci', False), ('ci', True)):
            observed = []
            sdk = self.directory() / 'selected-sdk' if explicit_sdk else None
            default_sdk = Path(verify_works_host.__file__).resolve().parents[1] / 'references/Hexalith.EventStore'
            expected_sdk = sdk or default_sdk
            with self.subTest(profile=profile, explicit_sdk=explicit_sdk), patch.dict(os.environ, {
                    'ArtifactsPath': '/unrelated/output', 'UseArtifactsOutput': 'false',
                    'Configuration': 'Custom', 'Version': '0.0.1', 'MinVerVersionOverride': '0.0.1',
                    'HexalithEventStoreVersion': '0.0.1', 'UseHexalithProjectReferences': 'invalid',
                    'HexalithEventStoreRoot': '/unrelated/sdk', 'HexalithEventStoreFromSource': 'invalid',
                    'HexalithPolymorphicSerializationsFromSource': 'invalid',
                    'UseNuGetDeps': 'invalid'}):
                ledger, _, _ = self.run_until_live_lanes(b'qualified runtime', profile=profile,
                                                       observed_model_envs=observed, runtime_sdk_root=sdk)
            self.assertEqual(len(observed), 2 if profile == 'full' else 1)
            for name, environment in observed:
                configuration = 'Debug' if name.endswith('debug') else 'Release'
                output = Path(ledger['platformTestsArtifacts']) / configuration.lower()
                self.assertEqual(environment['ArtifactsPath'], str(output))
                self.assertEqual(environment['UseArtifactsOutput'], 'true')
                self.assertEqual(environment['Configuration'], configuration)
                for key in ('Version', 'MinVerVersionOverride', 'HexalithEventStoreVersion'):
                    self.assertEqual(environment[key], VERSION)
                source = 'true' if configuration == 'Debug' else 'false'
                self.assertEqual(environment['UseHexalithProjectReferences'], source)
                self.assertEqual(environment['HexalithEventStoreFromSource'], source)
                self.assertEqual(environment['HexalithPolymorphicSerializationsFromSource'], source)
                self.assertEqual(environment['HexalithEventStoreRoot'], str(expected_sdk))
                self.assertEqual(environment['UseNuGetDeps'], 'false' if configuration == 'Debug' else 'true')
                self.assertEqual(environment['Platform__Works__SourceRoot'], ledger['worksConsumerSource']['root'])
                build = next(row for row in ledger['commands'] if row['name'] == name.replace('tests-', 'tests-build-'))
                self.assertIn('-p:HexalithEventStoreRoot=' + str(expected_sdk), build['command'])

    def test_consumer_source_roots_override_ambient_roots_and_match_the_linked_fixture_binding(self):
        alternate = self.directory()
        environment = {'HexalithPartiesRoot': str(alternate / 'Parties'),
                       'HexalithPlatformRoot': str(alternate / 'Platform')}
        platform = Path(verify_works_host.__file__).resolve().parents[1]
        for profile, names in (('full', ['works-consumer-debug', 'works-consumer-release']),
                               ('ci', ['works-consumer-release'])):
            with self.subTest(profile=profile), patch.dict(os.environ, environment):
                ledger, _, _ = self.run_until_live_lanes(b'qualified runtime', profile=profile)
                builds = [entry for entry in ledger['commands'] if entry['name'] in names]
                self.assertEqual([entry['name'] for entry in builds], names)
                for entry in builds:
                    works = Path(entry['cwd'])
                    for key, root in (('HexalithPartiesRoot', works / 'references/Hexalith.Parties'),
                                      ('HexalithPlatformRoot', works / 'references/Hexalith.Platform'),
                                      ('PlatformWorksRuntimeRoot', platform)):
                        properties = [value for value in entry['command'] if value.startswith('-p:' + key + '=')]
                        self.assertEqual(properties, ['-p:' + key + '=' + str(root)])
                    self.assertNotEqual(works / 'references/Hexalith.Platform', platform)
                host = next(entry for entry in ledger['commands'] if entry['name'] == 'platform-file-host-release')
                self.assertIn('-p:HexalithEventStoreVersion=' + VERSION, host['command'])
                retained = [entry for entry in ledger['commands'] if entry['name'].startswith('runtime-release-prebuild-')
                            and any('/retained-works-source/' in argument for argument in entry['command'])]
                self.assertEqual(len(retained), 2)
                for entry in retained:
                    self.assertIn('-p:TargetFramework=net11.0', entry['command'])
                    self.assertIn('-p:TargetFrameworks=net11.0', entry['command'])
                    self.assertIn('-p:ArtifactsPivots=release', entry['command'])
                    self.assertIn('-p:HexalithWorksRetainedQualification=true', entry['command'])
                    self.assertIn('-p:RuntimeFrameworkVersion=11.0.1', entry['command'])
                self.assertIn('stopped at live lane retained-host-preflight', ledger['failure'])

    def test_prebuilt_proof_is_frozen_only_after_consumer_build_and_selected_for_runtime_children(self):
        ledger, _, _ = self.run_until_live_lanes(b'qualified runtime')
        manifest = ledger['proofRuntimeManifest']
        self.assertEqual(manifest['document']['schema'], verify_works_host.PROOF_MANIFEST_SCHEMA)
        self.assertEqual(manifest['document']['files'], ledger['consumer']['artifacts'])
        consumer = next(row for row in ledger['commands'] if row['name'] == 'works-consumer-release')
        self.assertFalse(any('CustomAfterMicrosoftCommonTargets=' in value for value in consumer['command']))
        for row in ledger['commands']:
            if row['name'].startswith('runtime-release-prebuild-'):
                self.assertIn('-p:CustomAfterMicrosoftCommonTargets=' + manifest['document']['targetsPath'], row['command'])
                self.assertIn('-p:HexalithWorksProofAssembly=' + manifest['document']['assemblyPath'], row['command'])
        self.assertEqual(ledger['runtimeEnvironment']['Platform__Works__ProofRuntimeManifest'], manifest['path'])

    def test_frozen_proof_manifest_rejects_changed_import_and_original_binary(self):
        works = self.directory()
        project = works / "src/Hexalith.Works/Hexalith.Works.csproj"
        project.parent.mkdir(parents=True, exist_ok=True)
        project.write_text("<Project/>")
        targets = works / verify_works_host.PROOF_TARGETS
        targets.parent.mkdir(parents=True)
        targets.write_text('<Project/>')
        consumer = works / 'consumer'
        consumer.mkdir()
        for suffix in ('', '.dll', '.deps.json', '.runtimeconfig.json'):
            (consumer / ('Hexalith.Works.IntegrationTests' + suffix)).write_text('original body')
        binding = verify_works_host.create_proof_runtime_manifest(works, consumer, works / 'manifest.json')
        verify_works_host.require_unchanged_proof_runtime(binding)
        for path in (targets, consumer / 'Hexalith.Works.IntegrationTests.dll'):
            original = path.read_bytes()
            path.write_bytes(original + b'changed')
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, 'Frozen proof runtime input changed'):
                verify_works_host.require_unchanged_proof_runtime(binding)
            path.write_bytes(original)
        path = Path(binding['path'])
        path.chmod(0o600)
        path.write_text('{}')
        with self.assertRaisesRegex(ValueError, 'Frozen proof runtime manifest changed'):
            verify_works_host.require_unchanged_proof_runtime(binding)

    def test_release_dependency_record_names_every_accepted_test_only_source_exception(self):
        ledger, _, _ = self.run_until_live_lanes(b'qualified runtime')
        self.assertEqual(ledger['dependencyModes']['Release'],
                         'public NuGet ' + VERSION + ' consumer graph plus explicitly named test-only '
                         'Platform.Identity, Platform.Composition, conditional Platform.Works.Runtime '
                         'and linked Parties authority/query source')

    def test_source_fetch_token_is_not_inherited_by_the_live_runtime(self):
        observed = []
        with patch.dict(os.environ, {'GITHUB_TOKEN': 'synthetic-source-fetch-token'}):
            self.run_until_live_lanes(b'qualified runtime', observed_runtime_envs=observed)
        self.assertTrue(observed)
        for environment in observed:
            self.assertFalse('GITHUB_TOKEN' in environment)

    def test_registry_overrides_refuse_all_profiles_before_children_or_evidence(self):
        artifacts = self.directory() / "evidence"
        for flags in (["--profile", "full"], ["--profile", "ci"], ["--prepare-only"]):
            for name in ("Platform__Works__RegistryUi", "Platform:Works:RegistryUi",
                         "PLATFORM__WORKS__REGISTRYUI__Enabled", "Platform:Works:RegistryUi:Secret",
                         "Platform__Works:RegistryUi__RedirectUri", "WORKS_REGISTRY_TOKEN"):
                with self.subTest(flags=flags, key=name), patch.dict(os.environ, {name: "private"}, clear=True), \
                        patch("sys.argv", ["verifier", *flags, "--artifacts-path", str(artifacts)]), \
                        patch("verify_works_host.run_owned") as launch, patch("subprocess.Popen") as child, \
                        patch("sys.stdout", new_callable=io.StringIO) as output:
                    self.assertEqual(verify_works_host.main(), 1)
                    self.assertEqual(output.getvalue(), "Unexpected Registry caller input\n")
                    launch.assert_not_called()
                    child.assert_not_called()
                    self.assertFalse(artifacts.exists())

    def test_registry_path_is_absent_during_snapshot_and_restored_after_failure(self):
        inputs = dict(zip(verify_works_host.REGISTRY_INPUTS, ("sdk415-tree-probe", "/private/marker")))

        def snapshot(args, original):
            self.assertTrue(inputs.keys().isdisjoint(os.environ))
            self.assertEqual(inputs, original)
            raise ValueError("snapshot stopped")

        with patch.dict(os.environ, inputs, clear=True), patch("verify_works_host._run_verification", side_effect=snapshot):
            with self.assertRaisesRegex(ValueError, "snapshot stopped"):
                verify_works_host.run_verification(None)
            self.assertEqual(inputs, dict(os.environ))

    def test_registry_rejects_proof_injection_and_unbound_tenant(self):
        root = self.directory()
        inputs = {"WORKS_REGISTRY_TENANT": "sdk415-tree-a", "WORKS_REGISTRY_BEARER_FILE": str(root / "identity")}
        for key in (*verify_works_host.FIXTURE_SETTINGS, "WORKS_SDK_REGISTRY_PROOF", "WORKS_SDK_PROOF_CALLBACKS",
                    "ASPNETCORE_HOSTINGSTARTUPASSEMBLIES", "DOTNET_STARTUP_HOOKS", "RegistryBindingRoot",
                    "Works__Authentication__DevSigningKey", "Authentication__WorkloadJwtBearer__SigningKey"):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "injection"):
                verify_works_host.registry_environment({key: "x"}, root, root, root, inputs)
        with self.assertRaisesRegex(ValueError, "synthetic tenant"):
            verify_works_host.registry_environment({}, root, root, root, {})
        with self.assertRaisesRegex(ValueError, "outside source and evidence"):
            verify_works_host.registry_environment({}, root, root, root, inputs)

    def test_registry_lane_has_physical_owner_runtime_and_no_proof_reference(self):
        environments = []
        ledger, artifacts, _ = self.run_until_live_lanes(b'qualified runtime', finish=True,
                                                         observed_runtime_envs=environments)
        self.assertTrue(all("WORKS_REGISTRY_BEARER_FILE" not in env for env in environments))
        selected = [env for env in environments if "WORKS_REGISTRY_TENANT" in env]
        self.assertEqual(len(selected), 1)
        self.assertTrue(set(verify_works_host.FIXTURE_SETTINGS).isdisjoint(selected[0]))
        self.assertEqual(selected[0]["WORKS_PLATFORM_RUNTIME_ARTIFACTS"], str(artifacts / "registry-runtime"))
        builds = [item["command"] for item in ledger["commands"] if item["name"].startswith("registry-Hexalith.")]
        self.assertEqual(len(builds), 4)
        self.assertFalse(any("Proof" in arg for command in builds for arg in command))
        live = next(item["command"] for item in ledger["commands"] if item["name"] == "platform-registry")
        fixtures = next(item["command"] for item in ledger["commands"] if item["name"] == "platform-recovery")
        race = verify_works_host.REGISTRY_CLASS + "." + verify_works_host.REGISTRY_METHOD
        self.assertEqual(live[live.index("-method") + 1], race)
        self.assertEqual(fixtures[fixtures.index("-method-") + 1], race)
        self.assertEqual(live[-1], str(artifacts / "platform-recovery.xml"))
        self.assertEqual(fixtures[-1], str(artifacts / "platform-recovery-fixtures.xml"))

    def test_standalone_access_and_race_refuse_before_launch_without_disclosing_inputs(self):
        root = self.directory()
        credential = root / "private-marker"
        credential.write_text("inert-marker")
        credential.chmod(0o600)
        artifacts = root / "evidence"
        valid = dict(zip(verify_works_host.REGISTRY_INPUTS, ("sdk415-tree-probe", str(credential))))
        with patch("verify_works_host.run_owned") as launch, patch("verify_works_host.run_registry") as race, \
                patch("verify_works_host.run_verification") as parity, patch("sys.argv", [
                    "verifier", "--registry-access", "--artifacts-path", str(artifacts)]):
            for changes, diagnostic in [
                ({}, verify_works_host.REGISTRY_BLOCKED),
                ({"WORKS_REGISTRY_TENANT": ""}, "synthetic tenant"),
                ({"WORKS_REGISTRY_TENANT": "sdk415-tree-A"}, "synthetic tenant"),
                ({"WORKS_REGISTRY_TENANT": "sdk415-tree-a-"}, "synthetic tenant"),
                ({"WORKS_REGISTRY_TENANT": "sdk415-tree-" + "a" * 53}, "synthetic tenant"),
                ({"WORKS_REGISTRY_BEARER": "inert-marker"}, "Unexpected Registry"),
                ({"Platform__Works__RegistryUi__Secret": "inert-marker"}, "Unexpected Registry"),
                ({"Platform__Identity__Enabled": "true"}, "injection"),
                ({"Platform__Works__SyntheticIdentity": "true"}, "injection"),
                ({"WORKS_REGISTRY_BEARER_FILE": str(root / "absent")}, "private bounded"),
                ({"WORKS_REGISTRY_BEARER_FILE": str(artifacts / "unsafe")}, "outside source"),
            ]:
                with patch.dict(os.environ, valid | changes, clear=True), patch("sys.stdout", new_callable=io.StringIO) as output:
                    self.assertEqual(verify_works_host.main(), 1)
                    self.assertIn(diagnostic, output.getvalue())
                    for value in ("private-marker", "inert-marker", "sdk415-tree-probe"):
                        self.assertNotIn(value, output.getvalue())
            launch.assert_not_called()
            race.assert_not_called()
            parity.assert_not_called()
        with patch.dict(os.environ, valid, clear=True), patch("verify_works_host.run_owned") as run:
            with self.assertRaisesRegex(ValueError, verify_works_host.REGISTRY_BLOCKED):
                verify_works_host.run_registry(run, run, root / "platform", artifacts, None, None, None, None,
                                               {}, None, None, {})
            run.assert_not_called()
        self.assertFalse(artifacts.exists())

    def test_registry_metadata_rejects_unsafe_file_without_reading_it(self):
        root = self.directory()
        path = root / "marker"
        inputs = {"WORKS_REGISTRY_TENANT": "sdk415-tree-a", "WORKS_REGISTRY_BEARER_FILE": str(path)}
        for size in (1, 32768):
            path.write_bytes(b"x" * size)
            path.chmod(0o600)
            with self.assertRaisesRegex(ValueError, verify_works_host.REGISTRY_BLOCKED):
                verify_works_host.require_registry_access(inputs)
        with patch("os.geteuid", return_value=-1), self.assertRaisesRegex(ValueError, "private bounded"):
            verify_works_host.require_registry_access(inputs)
        root.chmod(0o710)
        with self.assertRaisesRegex(ValueError, "private bounded"):
            verify_works_host.require_registry_access(inputs)
        root.chmod(0o700)
        for size, mode in [(0, 0o600), (32769, 0o600), (10, 0o640)]:
            path.write_bytes(b"x" * size)
            path.chmod(mode)
            with self.assertRaisesRegex(ValueError, "private bounded"):
                verify_works_host.require_registry_access(inputs)
        path.chmod(0o600)
        os.link(path, root / "alias")
        with self.assertRaisesRegex(ValueError, "private bounded"):
            verify_works_host.require_registry_access(inputs)
        path.unlink()
        os.mkfifo(path, 0o600)
        with self.assertRaisesRegex(ValueError, "private bounded"):
            verify_works_host.require_registry_access(inputs)

    def test_registry_synthetic_caller_requires_valid_metadata_and_stays_refused_in_standalone_mode(self):
        root = self.directory()
        path = root / "marker"
        path.write_bytes(b"synthetic-gate-marker")
        path.chmod(0o600)
        inputs = {
            "WORKS_REGISTRY_TENANT": "sdk415-tree-q61",
            "WORKS_REGISTRY_BEARER_FILE": str(path),
            "WORKS_REGISTRY_SYNTHETIC_CALLER": "1",
        }
        # Standalone mode still refuses unconditionally.
        with self.assertRaisesRegex(ValueError, verify_works_host.REGISTRY_BLOCKED):
            verify_works_host.require_registry_access(inputs, allow_synthetic=False)
        # Explicit Development synthetic caller passes metadata check without reading bytes.
        verify_works_host.require_registry_access(inputs, allow_synthetic=True)
        # Invalid opt-in value or unsafe file metadata still refuses.
        with self.assertRaisesRegex(ValueError, "Unexpected Registry"):
            verify_works_host.registry_environment({}, root / "rt", root / "owner", root / "ev",
                                                   inputs | {"WORKS_REGISTRY_SYNTHETIC_CALLER": "true"})
        env = verify_works_host.registry_environment({"WORKS_REGISTRY_SYNTHETIC_CALLER": "1"}, root / "rt",
                                                     root / "owner", root / "ev", inputs)
        self.assertNotIn("WORKS_REGISTRY_SYNTHETIC_CALLER", env)
        self.assertNotIn("WORKS_REGISTRY_BEARER_FILE", env)

    def test_complete_pipeline_checks_final_inputs_before_accepting_persisted_evidence(self):
        ledger, _, _ = self.run_until_live_lanes(b'qualified runtime', finish=True)
        self.assertEqual(ledger['status'], 'passed-disposable-synthetic-parity-and-rollback')
        self.assertEqual(ledger['rollback'], {'complete': True})
        self.assertNotIn('failure', ledger)
        self.assertEqual(
            [entry['name'] for entry in verify_works_host.target_commands(ledger['commands'])],
            ['retained-host-preflight', 'platform-registry', 'platform-recovery', 'platform-historical', 'platform-ha', 'platform-mtls', 'platform-projection'],
        )
        expected_by_row = {
            'R1': ['platform-recovery', 'platform-historical'],
            'R2': ['platform-recovery'],
            'R3': ['platform-recovery', 'platform-historical'],
            'R4': ['platform-recovery', 'platform-projection'],
            'R5': ['platform-recovery', 'platform-historical'],
            'R6': ['platform-recovery', 'platform-ha'],
            'R7': ['platform-recovery'],
            'R8': ['platform-recovery'],
            'R9': ['platform-recovery'],
            'R10': ['platform-recovery', 'platform-historical', 'platform-ha', 'platform-mtls'],
            'R11': ['platform-recovery'],
        }
        for row, expected_names in expected_by_row.items():
            with self.subTest(row=row):
                self.assertEqual([entry['name'] for entry in ledger['rows'][row]['targetCommands']], expected_names)

    def test_final_input_refusal_prevents_pipeline_acceptance_and_persisted_evidence_binding(self):
        ledger, _, _ = self.run_until_live_lanes(b'qualified runtime', finish=True,
                                                final_error=ValueError('Final source input drift'))
        self.assertEqual(ledger['status'], 'incomplete')
        self.assertEqual(ledger['failure'], 'Final source input drift')
        self.assertFalse(ledger['rollback']['complete'])

    def test_unqualified_runtime_refuses_before_any_live_platform_lane(self):
        ledger, artifacts, _ = self.run_until_live_lanes(b'unqualified runtime')
        self.assertIn("qualified Works proof runtime hash", ledger['failure'])
        self.assertEqual(verify_works_host.target_commands(ledger['commands']), [])
        self.assertNotIn('qualifiedToolchain', ledger)
        self.assertNotIn('isolatedRuntime', ledger)
        self.assertFalse((artifacts / 'isolated-daprd').exists())
        # Preparation did run, so the refusal is the toolchain gate and not an earlier stop.
        self.assertIn('works-consumer-release', [entry['name'] for entry in ledger['commands']])

    def test_isolated_runtime_other_than_the_qualified_bytes_refuses_before_any_live_platform_lane(self):
        ledger, _, qualified = self.run_until_live_lanes(b'qualified runtime', isolated_hash='f' * 64)
        self.assertIn('isolated daprd differs', ledger['failure'])
        self.assertEqual(ledger['qualifiedToolchain']['runtimeSha256'], qualified)
        self.assertEqual(verify_works_host.target_commands(ledger['commands']), [])

    def test_qualified_runtime_binds_toolchain_and_both_isolated_launchers_before_live_lanes(self):
        ledger, _, qualified = self.run_until_live_lanes(b'qualified runtime')
        self.assertIn('stopped at live lane retained-host-preflight', ledger['failure'])
        self.assertEqual(ledger['qualifiedToolchain']['runtimeSha256'], qualified)
        self.assertEqual(ledger['qualifiedToolchain']['linuxAmd64DaprdSha256'], qualified)
        self.assertEqual(ledger['isolatedRuntime']['runtimeSha256'], qualified)
        self.assertEqual(ledger['retainedPreflightRuntime']['runtimeSha256'], qualified)
        self.assertEqual([entry['name'] for entry in verify_works_host.target_commands(ledger['commands'])], ['retained-host-preflight'])

    def test_toolchain_must_be_derived_from_the_platform_builds_catalog(self):
        platform = Path(verify_works_host.__file__).resolve().parents[1]
        catalog = str(platform / verify_works_host.CATALOG)
        with patch('verify_works_host.sha256', return_value=DIGEST):
            verify_works_host.require_toolchain_authority({'catalog': catalog, 'catalogSha256': DIGEST}, platform)
            for qualified in ({'catalog': str(self.directory() / 'Directory.Packages.props'), 'catalogSha256': DIGEST},
                              {'catalog': catalog, 'catalogSha256': 'b' * 64}):
                with self.subTest(qualified=qualified), self.assertRaisesRegex(ValueError, 'Builds catalog'):
                    verify_works_host.require_toolchain_authority(qualified, platform)

    def test_agents_scaffold_defaults_to_source_debug_but_accepts_package_release(self):
        directory = self.directory()
        commands = directory / 'bin'
        commands.mkdir()
        captured = directory / 'dotnet-args'
        pins = directory / 'pin-args'
        context_args = directory / 'context-args'
        full_context = directory / 'full-context'
        bound = directory / 'bound-producer'
        for name, body in {'python3': '#!/bin/sh\ncase "$1" in\n'
                           '*/bound_builds.py) printf "%s\\n" "$@" > "$AGENTS_CONTEXT_ARGS";\n'
                           'if [ "$2" = "--output" ]; then printf "%s\\n" "$3"; else printf "%s\\n" "$AGENTS_BOUND_BUILDS"; fi;;\n'
                           '-) printf "%s\\n" "$AGENTS_CATALOG_SHA";;\n'
                           '*/ext-host-1/verify_full.py) printf "%s\\n" "$HexalithBuildsRoot" > "$AGENTS_FULL_CONTEXT";\n'
                           'echo "DependencyNotAvailable: EXT-HOST-1"; exit 1;;\n'
                           '*/verify-platform-pins.py) printf "%s\\n" "$@" > "$AGENTS_PIN_ARGS";;\nesac\nexit 0\n',
                           'dotnet': '#!/bin/sh\nprintf "%s\\n" "$@" > "$AGENTS_BUILD_ARGS"\n'}.items():
            executable = commands / name
            executable.write_text(body)
            executable.chmod(0o755)
        environment = os.environ.copy() | {'PATH': str(commands) + os.pathsep + os.environ['PATH'], 'AGENTS_BUILD_ARGS': str(captured),
            'AGENTS_BOUND_BUILDS': str(bound), 'AGENTS_CATALOG_SHA': DIGEST, 'AGENTS_PIN_ARGS': str(pins),
            'AGENTS_CONTEXT_ARGS': str(context_args),
            'AGENTS_FULL_CONTEXT': str(full_context),
            'HexalithBuildsRoot': '/unrelated/ambient/catalog'}
        script = Path(__file__).parent / 'verify-agents-host.sh'
        for configuration in ['Debug', 'Release']:
            options = [] if configuration == 'Debug' else ['--configuration', 'Release']
            result = subprocess.run(['bash', script, '--mode', 'LocalScaffold', *options, '--builds-root', bound,
                                     '--artifacts-path', directory / configuration],
                                    env=environment, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            self.assertEqual(result.returncode, 0, result.stdout)
            arguments = captured.read_text().splitlines()
            self.assertEqual(arguments[arguments.index('-c') + 1], configuration)
            self.assertIn('-p:NuGetAudit=true', arguments)
            self.assertIn('-p:NuGetAuditMode=all', arguments)
            self.assertIn('-p:NuGetAuditLevel=low', arguments)
            self.assertNotIn('-p:NuGetAudit=false', arguments)
            self.assertIn('-p:UseNuGetDeps=' + ('true' if configuration == 'Release' else 'false'), arguments)
            self.assertIn('-p:UseHexalithProjectReferences=' + ('false' if configuration == 'Release' else 'true'), arguments)
            self.assertIn('-p:HexalithBuildsRoot=' + str(bound), arguments)
            pin_arguments = pins.read_text().splitlines()
            self.assertEqual(pin_arguments[pin_arguments.index('--catalog') + 1], str(bound / 'Props/Directory.Packages.props'))
            self.assertEqual(pin_arguments[pin_arguments.index('--catalog-sha256') + 1], DIGEST)
            self.assertEqual(Path(pin_arguments[pin_arguments.index('--producer-binding') + 1]), script.parent / 'builds-tuple.json')
        relative = subprocess.run(['bash', script.resolve(), '--mode', 'LocalScaffold', '--builds-root', 'bound-producer',
                                   '--artifacts-path', directory / 'relative'], cwd=directory, env=environment,
                                  capture_output=True, text=True)
        self.assertEqual(relative.returncode, 0, relative.stdout + relative.stderr)
        context_arguments = context_args.read_text().splitlines()
        self.assertEqual(context_arguments[context_arguments.index('--verify-root') + 1], str(bound))
        for mode, expected in (('LocalScaffold', 0), ('Full', 1)):
            for attempt in range(2):
                result = subprocess.run(['bash', script, '--mode', mode, '--artifacts-path', directory / 'reused'],
                                        env=environment, capture_output=True, text=True)
                self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                context_arguments = context_args.read_text().splitlines()
                owned = Path(context_arguments[context_arguments.index('--output') + 1])
                self.assertEqual(owned.parent.parent, directory / 'reused')
                self.assertFalse(owned.parent.exists(), f'{mode} attempt {attempt} leaked its producer checkout')
                if mode == 'Full':
                    self.assertEqual(full_context.read_text().strip(), str(owned))
        captured.unlink()
        refused = subprocess.run(['bash', script, '--configuration', 'Custom'], env=environment,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.assertNotEqual(refused.returncode, 0)
        self.assertFalse(captured.exists())

    def result(self, attributes='', test='<test method="Required" result="Pass" />'):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / 'result.xml'
        path.write_text(f'<assemblies><assembly total="1" {attributes}>{test}</assembly></assemblies>')
        return path

    def directory(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        return Path(temporary.name)

    def test_skipped_failed_error_and_not_run_counts_are_refused(self):
        for key in ['skipped', 'failed', 'errors', 'not-run']:
            with self.subTest(key=key), self.assertRaises(ValueError):
                require_passed_tests(self.result(f'{key}="1"'))

    def test_empty_filtered_or_nonpassing_execution_is_refused(self):
        for test in ['', '<test method="Required" result="Skip" />', '<test method="Required" result="Fail" />']:
            with self.subTest(test=test), self.assertRaises(ValueError):
                require_passed_tests(self.result(test=test))
        with self.assertRaises(ValueError):
            require_passed_tests(self.result(), ['Missing'])

    def test_passed_required_method_has_exact_result_hash(self):
        path = self.result()
        self.assertEqual(require_passed_tests(path, ['Required']), {'total': 1, 'passed': 1, 'skipped': 0, 'sha256': sha256(path)})

    def test_required_supporting_classes_must_execute(self):
        with self.assertRaises(ValueError):
            require_passed_tests(self.result(), required_types=["RequiredClass"])
        path = self.result(test='<test type="RequiredClass" method="Required" result="Pass" />')
        self.assertEqual(require_passed_tests(path, required_types=["RequiredClass"])["total"], 1)

    def test_release_public_sdk_preparation_class_is_mandatory(self):
        required = verify_works_host.supporting_classes_for('Release')
        public = 'WorksSdkProofPreparationTests'
        self.assertIn(public, required)
        base = [name for name in required if name != public]
        path = self.directory() / 'supporting.xml'
        def write(names):
            tests = ''.join(f'<test type="Hexalith.Works.IntegrationTests.{name}" result="Pass" />' for name in names)
            path.write_text(f'<assemblies><assembly total="{len(names)}">{tests}</assembly></assemblies>')
        required_types = ['Hexalith.Works.IntegrationTests.' + name for name in required]
        write(base)
        with self.assertRaisesRegex(ValueError, 'required test classes did not execute'):
            require_passed_tests(path, required_types=required_types)
        write(required)
        self.assertEqual(require_passed_tests(path, required_types=required_types)['passed'], len(required))

    def test_debug_source_classes_exclude_only_public_release_preparation(self):
        self.assertEqual(verify_works_host.supporting_classes_for('Debug'),
                         tuple(name for name in SUPPORTING_CLASSES if name != 'WorksSdkProofPreparationTests'))
        with self.assertRaisesRegex(ValueError, 'Unknown supporting consumer configuration'):
            verify_works_host.supporting_classes_for('Custom')

    def archive(self, files):
        archive = io.BytesIO()
        with tarfile.open(fileobj=archive, mode='w') as output:
            for name, content in files.items():
                member = tarfile.TarInfo(name)
                member.size = len(content)
                output.addfile(member, io.BytesIO(content))
        return archive.getvalue()

    def test_runtime_source_must_match_public_archive_producer(self):
        content = b'public producer source'
        snapshot = {'root': '/fixture/sdk', 'commit': 'metadata-only-new-head',
                    'sourceFiles': {'src/Producer.cs': hashlib.sha256(content).hexdigest()}, 'inventorySha256': 'bound-inventory'}
        producers = {'Published.SDK': {'repositoryCommit': 'public-producer'}}
        with patch('verify_works_host.subprocess.check_output', return_value=self.archive({'src/Producer.cs': content})):
            result = require_published_runtime_source(snapshot, producers)
            self.assertTrue(result['matchesPublishedProducer'])
            self.assertEqual(result['repositoryCommit'], 'public-producer')
            snapshot['sourceFiles']['src/Producer.cs'] = 'unpublished-patch'
            with self.assertRaises(ValueError):
                require_published_runtime_source(snapshot, producers)

    def test_consumer_prebuild_and_prebuilt_child_select_sdk_from_their_working_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            consumer, producer = root / 'works', root / 'producer'
            project = producer / 'src/Probe/Probe.csproj'
            consumer.mkdir()
            project.parent.mkdir(parents=True)
            pin = (Path(__file__).resolve().parents[1] / 'global.json').read_text()
            (consumer / 'global.json').write_text(pin)
            selector = producer / 'global.json'
            selector.write_text(pin)
            (root / 'NuGet.Config').write_text('<configuration><packageSources><clear/></packageSources></configuration>')
            project.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net11.0</TargetFramework>'
                               '<OutputType>Exe</OutputType></PropertyGroup></Project>')
            (project.parent / 'Program.cs').write_text('System.Console.WriteLine("child launched");')
            env = os.environ | {'DOTNET_CLI_HOME': str(root / 'cli'), 'DOTNET_NOLOGO': 'true'}

            def dotnet(cwd, *args, check=True):
                return subprocess.run(['dotnet', *args], cwd=cwd, env=env, stdout=subprocess.PIPE,
                                      stderr=subprocess.STDOUT, text=True, timeout=90, check=check)

            build = ('build', str(project), '-c', 'Release')
            launch = ('run', '--project', str(project), '-c', 'Release', '--no-restore', '--no-build')
            dotnet(consumer, *build)
            self.assertIn('child launched', dotnet(project.parent, *launch).stdout)
            selector.write_text('{"sdk":{"version":"99.0.100","rollForward":"disable"}}')
            dotnet(consumer, *build, '--no-restore', '-t:Rebuild')
            refused = dotnet(project.parent, *launch, check=False)
            self.assertNotEqual(0, refused.returncode)
            self.assertIn(str(selector), refused.stdout)
            self.assertIn('99.0.100', refused.stdout)

    def test_every_published_runtime_input_is_compared(self):
        manifest = verify_works_host.REALM_MANIFEST
        files = {'src/Producer.cs': b'source', 'src/Directory.Build.props': b'<Project />',
                 'src/appsettings.json': b'{}', 'global.json': b'{"sdk": {"version": "11.0.100"}}',
                 manifest: b'{"schema":"hexalith.module-manifest.v2"}'}
        snapshot = {'root': '/fixture/sdk', 'commit': None, 'inventorySha256': 'bound-inventory',
                    'sourceFiles': {name: hashlib.sha256(content).hexdigest() for name, content in files.items()}}
        producers = {'Published.SDK': {'repositoryCommit': 'public-producer'}}
        with patch('verify_works_host.subprocess.check_output', return_value=self.archive(files)) as archive:
            self.assertTrue(require_published_runtime_source(snapshot, producers)['matchesPublishedProducer'])
            self.assertEqual(archive.call_args.args[0][4:],
                             ['--format=tar', '--', 'public-producer', 'src', *verify_works_host.BUILD_FILES, manifest])
            for name in ['src/Directory.Build.props', 'src/appsettings.json', 'global.json', manifest]:
                changed = copy.deepcopy(snapshot)
                changed['sourceFiles'][name] = 'unpublished-input'
                with self.subTest(name=name), self.assertRaisesRegex(ValueError, name):
                    require_published_runtime_source(changed, producers)
                removed = copy.deepcopy(snapshot)
                del removed['sourceFiles'][name]
                with self.subTest(removed=name), self.assertRaisesRegex(ValueError, name):
                    require_published_runtime_source(removed, producers)

    def host_record(self, root, role='platform-target', ha=False):
        assembly = root / 'bin/release/apphost.dll'
        assembly.parent.mkdir(parents=True, exist_ok=True)
        assembly.write_bytes(b'bound fixture')
        runtime = root / 'consumer/Hexalith.Platform.Works.Runtime.dll'
        runtime.parent.mkdir(parents=True, exist_ok=True)
        runtime.write_bytes(b'platform runtime')
        # Path-mapped deterministic builds give Platform's host output the same bytes the hook loads.
        (root / 'bin/release/Hexalith.Platform.Works.Runtime.dll').write_bytes(b'platform runtime')
        sdk_body = assembly.parent / 'Hexalith.EventStore.Aspire.dll'
        sdk_body.write_bytes(b'actual SDK body')
        sdk = [{'name': 'Hexalith.EventStore.Aspire', 'version': VERSION + '.0', 'path': str(sdk_body), 'sha256': sha256(sdk_body)}]
        proof = runtime.parent / 'Hexalith.Works.IntegrationTests.dll'
        proof.write_bytes(b'controlled proof body')
        original_proof = proof
        proof = assembly.parent / proof.name
        proof.write_bytes(original_proof.read_bytes())
        dependencies = assembly.with_suffix('.deps.json')
        dependencies.write_text(json.dumps({'targets': {'net11': {'proof': {'runtime': {proof.name: {}}}}}}))
        targets = root / 'proof.targets'
        targets.write_bytes(b'controlled reference declaration')
        manifest = root / 'proof-runtime.json'
        manifest.write_text(json.dumps({'schema': verify_works_host.PROOF_MANIFEST_SCHEMA,
            'assemblyPath': str(original_proof), 'assemblySha256': sha256(proof), 'files': {str(original_proof): sha256(proof)},
            'targetsPath': str(targets), 'targetsSha256': sha256(targets)}))
        declared = {'declared': True}
        for key, path in (('dependencies', dependencies), ('assembly', proof), ('manifest', manifest), ('targets', targets)):
            declared[key + 'Path'], declared[key + 'Sha256'] = str(path), sha256(path)
        names = ['eventstore', 'works', 'eventstore-operations', 'eventstore-admin'] + (['works-ha'] if ha else [])
        hosting = {'hostingStartupAssemblies': ['Hexalith.Platform.Works.Runtime', 'Hexalith.Works.IntegrationTests'],
                   'startupHooks': [], 'declaredProofRuntime': declared,
                   'startups': [{'name': 'Hexalith.Platform.Works.Runtime', 'loaded': True, 'location': str(runtime), 'sha256': sha256(runtime),
                                 'hostingStartupTypes': [HOOK_TYPE]},
                                {'name': 'Hexalith.Works.IntegrationTests', 'loaded': True, 'location': str(proof), 'sha256': sha256(proof),
                                 'hostingStartupTypes': ['Hexalith.Works.IntegrationTests.WorksSdkProofHostingStartup']}],
                   'platformRuntimeEnabled': True, 'platformTelemetryRegisteredBeforeProof': True, 'telemetryPublisherRegistrations': 1,
                   'environment': compositions()['works']}
        composed = compositions()
        overlaps = [{'key': 'APP_API_TOKEN', 'rule': 'captured-restorable-synthetic-secret'}]
        guard = {name: {'platformComposedKeys': sorted([*values, 'APP_API_TOKEN', 'OTEL_SERVICE_NAME']), 'fixtureKeys': ['APP_API_TOKEN', 'WORKS_SDK_PROOF'],
                        'permittedOverlaps': copy.deepcopy(overlaps), 'composition': values} for name, values in composed.items()}
        effective = copy.deepcopy(composed) | ({'works-ha': copy.deepcopy(composed['works'])} if ha else {})
        startups = {name: copy.deepcopy(hosting) for name in ('works', 'works-ha') if name in names}
        startups['eventstore'] = {'environment': copy.deepcopy(composed['eventstore'])}
        return assembly, {'assembly': str(assembly), 'sha256': sha256(assembly), 'directory': str(root), 'schedulerVolume': VOLUME,
                          'role': role, 'actorType': 'WorksSdkReminderActor', 'readinessPassed': True, 'worksReadinessExpectation': 'Healthy',
                          'sdkAssemblies': sdk,
                          'runtimeModules': [{'resource': name, 'configuration': 'Release', 'entry': str(assembly), 'entrySha256': sha256(assembly),
                                              'sdkAssemblies': sdk} for name in names],
                          'hostingStartups': startups, 'compositionGuard': guard, 'effectiveEnvironment': effective}

    def verify(self, root, assembly, *records, runtime_artifacts=None, control_plane_ports=None, managed_inventory=None):
        path = root / 'starts.jsonl'
        path.write_text(''.join(json.dumps(record) + '\n' for record in records))
        return verify_host_records(path, assembly, root, VERSION,
                                   runtime_artifacts={str(path): sha256(path) for path in assembly.parent.iterdir() if path.is_file()} if runtime_artifacts is None else runtime_artifacts,
                                   host_runtime=root / 'bin/release/Hexalith.Platform.Works.Runtime.dll', composition_literals=LITERALS,
                                   control_plane_ports=control_plane_ports, managed_inventory=managed_inventory,
                                   proof_manifest={'path': str(root / 'proof-runtime.json'), 'sha256': sha256(root / 'proof-runtime.json'),
                                       'document': json.loads((root / 'proof-runtime.json').read_bytes())})

    def test_registry_callbacks_require_both_topics_in_each_bound_process(self):
        directory = self.directory() / "callbacks"
        directory.mkdir(mode=0o700)
        starts = [{"hostingStartups": {"works": {"pid": pid}}} for pid in (42, 43)]
        tenant = "sdk415-tree-probe"

        def verify():
            return verify_works_host.registry_callbacks(directory, starts, tenant)

        both = {"pid": 42, "tenant": tenant, "topics": ["work.events", "work-tree.events"],
                "routes": ["/work/events", "/work-tree/events"]}
        with self.assertRaisesRegex(ValueError, "Both Works starts"):
            verify()
        path = directory / "42.json"
        for field, invalid in (("pid", 43), ("tenant", "foreign"), ("topics", ["work.events"]),
                               ("routes", ["/work/events", "/work/events"])):
            path.write_text(json.dumps(both | {field: invalid}))
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "Unbound"):
                verify()
        path.write_text(json.dumps(both))
        with self.assertRaisesRegex(ValueError, "Both Works starts"):
            verify()
        second = directory / "43.json"
        second.write_text(json.dumps(both | {"pid": 43}))
        self.assertEqual(verify(), [both, both | {"pid": 43}])
        with self.assertRaisesRegex(ValueError, "Unbound"):
            verify_works_host.registry_callbacks(directory, [starts[0], starts[0]], tenant)
        second.unlink()
        second.symlink_to(path)
        with self.assertRaisesRegex(ValueError, "Unbound"):
            verify()

    def test_registry_binds_exact_child_processes_and_binaries_before_and_after_restart(self):
        root = self.directory()
        assembly, start = self.host_record(root, role="platform-registry")
        tenant = "sdk415-tree-test"
        runtime = assembly.parent / "Hexalith.Platform.Works.Runtime.dll"
        starts, files = [], {}
        for generation in range(2):
            record = copy.deepcopy(start)
            for guard in record["compositionGuard"].values():
                guard.update(fixtureKeys=[], permittedOverlaps=[])
            record["managedRuntime"] = {"host": {"pid": 42}, "resources": []}
            for offset, module in enumerate(record["runtimeModules"]):
                name = module["resource"]
                pid = generation * 10 + offset + 1
                record["managedRuntime"]["resources"].append({"resource": name, "pid": pid})
                if name not in ("works", "eventstore"):
                    continue
                project = (root / "references/Hexalith.Works/src/Hexalith.Works/Hexalith.Works.csproj"
                           if name == "works" else root / "src/Hexalith.Platform.EventStoreHost/Hexalith.Platform.EventStoreHost.csproj")
                entry = assembly.parent / (project.stem + ".dll")
                entry.write_bytes(assembly.read_bytes())
                module.update(project=str(project), entry=str(entry))
                record["hostingStartups"][name] = {
                    "resource": name, "pid": pid, "tenant": tenant,
                    "catalogSha256": "a" * 64, "topologyQuota": 1, "maxDepth": 32,
                    "startup": verify_works_host.PLATFORM_RUNTIME if name == "works" else "",
                    "location": str(runtime), "sha256": sha256(runtime), "environment": compositions()[name],
                }
            starts.append(record)
        files = {str(path): sha256(path) for path in assembly.parent.iterdir() if path.is_file()}

        def verify(records):
            path = root / "registry-starts.jsonl"
            path.write_text("".join(json.dumps(item) + "\n" for item in records))
            with patch("verify_works_host.works_managed_runtime.require_start"):
                return verify_host_records(path, assembly, root, VERSION, files, runtime, LITERALS,
                                           managed_inventory={}, registry_tenant=tenant)

        self.assertEqual(len(verify(starts)), 2)
        changed = copy.deepcopy(starts)
        changed[0]["compositionGuard"]["works"]["fixtureKeys"].append("WORKS_SDK_PROOF")
        with self.assertRaisesRegex(ValueError, "fixture callbacks"):
            verify(changed)
        for key, value in (("catalogSha256", "b" * 64), ("topologyQuota", 0), ("topologyQuota", 2),
                           ("topologyQuota", True), ("maxDepth", 31)):
            changed = copy.deepcopy(starts)
            changed[1]["hostingStartups"]["works"][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "same catalog"):
                verify(changed)
        for key, value in (("pid", 999), ("tenant", "foreign"), ("startup", "proof"), ("sha256", DIGEST)):
            changed = copy.deepcopy(starts)
            changed[1]["hostingStartups"]["works"][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "Registry startup identity"):
                verify(changed)
        with self.assertRaisesRegex(ValueError, "distinct complete resource fleets"):
            verify([starts[0], starts[0]])

    def test_platform_and_retained_starts_require_actual_managed_runtime_evidence(self):
        root = self.directory()
        assembly, target = self.host_record(root, ha=True)
        _, retained = self.host_record(root, role='retained-rollback')
        archived = root / 'retained/bin/release/Hexalith.Works.AppHost.dll'
        archived.parent.mkdir(parents=True)
        archived.write_bytes(b'bound retained fixture')
        retained.update(assembly=str(archived), sha256=sha256(archived))
        expected = {}
        for name in ('coreLib', 'json'):
            path = root / (name + '.dll')
            path.write_bytes(name.encode())
            expected[name] = verify_works_host.works_managed_runtime.file_identity(path)
        process = {'pid': 100, 'coreVersion': '11.0.1', **expected}
        for record in (target, retained):
            record['managedRuntime'] = {'schema': verify_works_host.works_managed_runtime.SCHEMA, 'host': process,
                'resources': [dict(process, resource=module['resource'], pid=index + 200)
                              for index, module in enumerate(record['runtimeModules'])]}
        self.assertEqual(len(self.verify(root, assembly, target, retained, managed_inventory=expected)), 2)
        for index in (0, 1):
            changed = copy.deepcopy([target, retained])
            del changed[index]['managedRuntime']
            with self.subTest(role=changed[index]['role']), self.assertRaisesRegex(ValueError, 'managed runtime evidence'):
                self.verify(root, assembly, *changed, managed_inventory=expected)

    def test_every_start_binds_run_owned_ports_and_preserves_prebuilt_dependencies(self):
        root = self.directory()
        assembly, record = self.host_record(root, ha=True)
        ports = {'sentry': 61001, 'placement': 61005, 'scheduler': 61006}
        record.update(controlPlanePorts=ports, dependencyBuildsSuppressed=True)
        self.assertEqual(len(self.verify(root, assembly, record, control_plane_ports=ports)), 1)
        for changed in [record | {'controlPlanePorts': None}, record | {'controlPlanePorts': ports | {'sentry': 50001}},
                        record | {'dependencyBuildsSuppressed': False}, record | {'dependencyBuildsSuppressed': None}]:
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                self.verify(root, assembly, changed, control_plane_ports=ports)

    def test_control_plane_port_selection_uses_distinct_unprivileged_ports(self):
        ports = verify_works_host.select_control_plane_ports()
        self.assertEqual(set(ports), {'sentry', 'placement', 'scheduler'})
        self.assertEqual(len(set(ports.values())), 3)
        self.assertTrue(all(type(port) is int and 1024 <= port < 65535 for port in ports.values()))
        lower, upper = verify_works_host.host_ephemeral_port_range()
        self.assertTrue(all(not lower <= port <= upper for port in ports.values()))

    def test_control_plane_ports_cannot_collide_with_later_application_allocator(self):
        # A very wide allocator forces explicit selection into its small complement.
        with patch.object(verify_works_host, 'host_ephemeral_port_range', return_value=(1024, 65000)):
            ports = verify_works_host.select_control_plane_ports()
        self.assertTrue(all(65000 < port < 65535 for port in ports.values()))
        with self.assertRaisesRegex(ValueError, 'outside the host ephemeral range'):
            verify_works_host.select_control_plane_ports((1024, 65535))

    def test_docker_wsl_boundary_port_cannot_be_selected_even_when_socket_bind_succeeds(self):
        # A free socket is insufficient: an actual owned Alpine publish on 65535 times out.
        with patch.object(verify_works_host.socket, 'socket') as socket_factory:
            ports = verify_works_host.select_control_plane_ports((1024, 65531), ())
        self.assertTrue(all(65531 < port < 65535 for port in ports.values()))
        self.assertNotIn(65535, [call.args[0][1] for call in socket_factory.return_value.bind.call_args_list])
        with self.assertRaisesRegex(ValueError, 'outside the host ephemeral range'):
            verify_works_host.select_control_plane_ports((1024, 65534), ())

    def test_administrator_reserved_ports_are_never_selected(self):
        ports = verify_works_host.select_control_plane_ports((1024, 65000), ((65530, 65534),))
        self.assertTrue(all(65000 < port < 65530 for port in ports.values()))
        with self.assertRaisesRegex(ValueError, 'outside the host ephemeral range'):
            verify_works_host.select_control_plane_ports((1024, 65000), ((65001, 65535),))

    def test_reserved_port_ranges_are_read_and_invalid_or_unreadable_policy_refuses(self):
        path = self.directory() / 'reserved-ports'
        with self.assertRaisesRegex(ValueError, 'Cannot establish'):
            verify_works_host.host_reserved_port_ranges(path)
        for value, expected in [('', ()), ('15001,65000-65010', ((15001, 15001), (65000, 65010)))]:
            path.write_text(value)
            self.assertEqual(verify_works_host.host_reserved_port_ranges(path), expected)
        for value in ('invalid', '65000-1024', '0', '1024,', '65536', '1-2-3'):
            with self.subTest(value=value):
                path.write_text(value)
                with self.assertRaisesRegex(ValueError, 'Cannot establish'):
                    verify_works_host.host_reserved_port_ranges(path)

    def test_control_plane_selection_rejects_an_ipv6_only_occupied_port(self):
        candidate = verify_works_host.select_control_plane_ports()['sentry']
        with socket.socket(socket.AF_INET6, socket.SOCK_STREAM) as occupied:
            occupied.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
            occupied.bind(('::1', candidate))
            self.assertNotIn(candidate, verify_works_host.select_control_plane_ports().values())
            # The failed IPv6 attempt must release its successful IPv4 probe too.
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as ipv4:
                ipv4.bind(('127.0.0.1', candidate))

    def test_unreadable_or_invalid_host_ephemeral_range_refuses(self):
        path = self.directory() / 'ephemeral-range'
        with self.assertRaisesRegex(ValueError, 'Cannot establish'):
            verify_works_host.host_ephemeral_port_range(path)
        for value in ('invalid', '32768', '65000 1024', '0 65535', '1024 65536'):
            with self.subTest(value=value):
                path.write_text(value)
                with self.assertRaisesRegex(ValueError, 'Cannot establish'):
                    verify_works_host.host_ephemeral_port_range(path)

    def test_another_host_or_scheduler_cannot_qualify_platform(self):
        root = self.directory()
        assembly, record = self.host_record(root)
        _, ha = self.host_record(root, ha=True)
        self.assertEqual(len(self.verify(root, assembly, record, ha)), 2)
        for key, value in [('sha256', 'changed'), ('assembly', str(root / 'old-host.dll')), ('directory', str(root / 'works')), ('schedulerVolume', 'hexalith-works-dapr-scheduler'), ('role', 'unknown'), ('actorType', 'DateReminderActor'), ('readinessPassed', False), ('runtimeModules', []), ('sdkAssemblies', []), ('sdkAssemblies', [{'name': 'Hexalith.EventStore.Aspire', 'version': '3.124.0.0', 'path': str(assembly), 'sha256': sha256(assembly)}]), ('sdkAssemblies', [{'name': 'Hexalith.EventStore.Aspire', 'version': '3.125.2.0', 'path': str(assembly), 'sha256': sha256(assembly)}])]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.verify(root, assembly, record | {key: value}, ha)

    def test_ha_start_must_bind_the_independent_replica_module(self):
        root = self.directory()
        assembly, record = self.host_record(root)
        with self.assertRaisesRegex(ValueError, 'works-ha'):
            self.verify(root, assembly, record)
        _, ha = self.host_record(root, ha=True)
        del ha['hostingStartups']['works-ha']
        with self.assertRaisesRegex(ValueError, 'works-ha'):
            self.verify(root, assembly, record, ha)

    def test_platform_start_must_load_platform_hosting_startup_before_the_proof(self):
        root = self.directory()
        assembly, record = self.host_record(root, ha=True)
        self.assertEqual([item['resource'] for item in self.verify(root, assembly, record)[0]['platformHosting']], ['works', 'works-ha'])
        mutations = {
            'absent record': lambda hosting: hosting.clear(),
            'proof only': lambda hosting: hosting.update(hostingStartupAssemblies=['Hexalith.Works.IntegrationTests']),
            'proof first': lambda hosting: hosting.update(hostingStartupAssemblies=['Hexalith.Works.IntegrationTests', 'Hexalith.Platform.Works.Runtime']),
            'injected hook': lambda hosting: hosting.update(startupHooks=['/foreign/hook.dll']),
            'undeclared proof': lambda hosting: hosting.pop('declaredProofRuntime'),
            'changed proof body': lambda hosting: hosting['declaredProofRuntime'].update(assemblySha256='0' * 64),
            'misbound loaded proof': lambda hosting: hosting['startups'][1].update(location='/foreign/proof.dll'),
            'proof not loaded': lambda hosting: hosting['startups'][1].update(loaded=False),
            'not loaded': lambda hosting: hosting['startups'][0].update(loaded=False),
            'no hosting type': lambda hosting: hosting['startups'][0].update(hostingStartupTypes=[]),
            'unbound artifact': lambda hosting: hosting['startups'][0].update(sha256='0' * 64),
            'runtime gate off': lambda hosting: hosting.update(platformRuntimeEnabled=False),
            'did not run first': lambda hosting: hosting.update(platformTelemetryRegisteredBeforeProof=False),
            'duplicate telemetry': lambda hosting: hosting.update(telemetryPublisherRegistrations=2),
        }
        for name, mutate in mutations.items():
            for resource in ['works', 'works-ha']:
                changed = copy.deepcopy(record)
                mutate(changed['hostingStartups'][resource])
                with self.subTest(name=name, resource=resource), self.assertRaisesRegex(ValueError, resource):
                    self.verify(root, assembly, changed)

    def test_alternate_self_consistent_proof_files_cannot_replace_the_frozen_manifest(self):
        root = self.directory()
        assembly, record = self.host_record(root, ha=True)
        changed = copy.deepcopy(record)
        alternate = root / 'alternate-manifest.json'
        alternate.write_bytes((root / 'proof-runtime.json').read_bytes())
        changed['hostingStartups']['works']['declaredProofRuntime'].update(
            manifestPath=str(alternate), manifestSha256=sha256(alternate))
        with self.assertRaisesRegex(ValueError, 'substituted the frozen manifest'):
            self.verify(root, assembly, changed)
        changed = copy.deepcopy(record)
        alternate = root / 'alternate.deps.json'
        alternate.write_bytes(assembly.with_suffix('.deps.json').read_bytes())
        changed['hostingStartups']['works']['declaredProofRuntime'].update(
            dependenciesPath=str(alternate), dependenciesSha256=sha256(alternate))
        with self.assertRaisesRegex(ValueError, 'actual prebuilt child deployment'):
            self.verify(root, assembly, changed)

    def test_degraded_expected_start_records_unpassed_readiness_only(self):
        root = self.directory()
        assembly, record = self.host_record(root, ha=True)
        degraded = record | {'readinessPassed': False, 'worksReadinessExpectation': 'Degraded'}
        self.assertEqual(len(self.verify(root, assembly, degraded)), 1)
        for changed in [degraded | {'readinessPassed': True}, record | {'readinessPassed': False},
                        record | {'worksReadinessExpectation': None}, degraded | {'role': 'retained-rollback'}]:
            with self.subTest(changed={key: changed.get(key) for key in ('readinessPassed', 'worksReadinessExpectation', 'role')}), self.assertRaises(ValueError):
                self.verify(root, assembly, changed)

    def test_retained_rollback_must_bind_the_retained_works_host(self):
        root = self.directory()
        assembly, record = self.host_record(root, ha=True)
        retained = root / 'runtime/bin/Hexalith.Works.AppHost/release/Hexalith.Works.AppHost.dll'
        retained.parent.mkdir(parents=True)
        retained.write_bytes(b'retained host')
        rollback = record | {'role': 'retained-rollback', 'assembly': str(retained), 'sha256': sha256(retained),
                             'directory': str(root / 'works')}
        self.assertEqual(len(self.verify(root, assembly, record, rollback)), 2)
        other = root / 'runtime/bin/Other.AppHost/release/Other.AppHost.dll'
        other.parent.mkdir(parents=True)
        other.write_bytes(b'other host')
        debug = root / 'runtime/bin/Hexalith.Works.AppHost/debug/Hexalith.Works.AppHost.dll'
        debug.parent.mkdir(parents=True)
        debug.write_bytes(b'debug host')
        for name, changed in [('platform host relabeled', rollback | {'assembly': str(assembly), 'sha256': sha256(assembly)}),
                              ('foreign host', rollback | {'assembly': str(other), 'sha256': sha256(other)}),
                              ('debug host', rollback | {'assembly': str(debug), 'sha256': sha256(debug)}),
                              ('changed binary', rollback | {'sha256': '0' * 64}),
                              ('shared scheduler', rollback | {'schedulerVolume': 'hexalith-works-dapr-scheduler'})]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.verify(root, assembly, record, changed)

    def retained_preflight_records(self):
        root = self.directory()
        assembly, record = self.host_record(root)
        retained = root / 'runtime/bin/Hexalith.Works.AppHost/release/Hexalith.Works.AppHost.dll'
        retained.parent.mkdir(parents=True)
        retained.write_bytes(b'exact historical host')
        ports = {'sentry': 61001, 'placement': 61005, 'scheduler': 61006}
        record.update(role='retained-rollback', assembly=str(retained), sha256=sha256(retained),
                      controlPlanePorts=ports, dependencyBuildsSuppressed=True)
        inventory = {}
        for name in ('coreLib', 'json'):
            path = root / (name + '.dll')
            path.write_bytes(name.encode())
            inventory[name] = verify_works_host.works_managed_runtime.file_identity(path)
        host = {'pid': 100, 'coreVersion': '11.0.1', **inventory}
        records = []
        for offset in (200, 300):
            current = copy.deepcopy(record)
            current['managedRuntime'] = {'schema': verify_works_host.works_managed_runtime.SCHEMA,
                'host': copy.deepcopy(host), 'resources': [dict(host, resource=module['resource'], pid=offset + index)
                    for index, module in enumerate(current['runtimeModules'])]}
            records.append(current)
        arguments = {'retained_assembly': retained, 'retained_preflight': True, 'managed_inventory': inventory,
                     'control_plane_ports': ports, 'runtime_artifacts': {str(path): sha256(path) for path in assembly.parent.iterdir() if path.is_file()},
                     'proof_manifest': {'path': str(root / 'proof-runtime.json'), 'sha256': sha256(root / 'proof-runtime.json'),
                         'document': json.loads((root / 'proof-runtime.json').read_bytes())}}
        return root, assembly, records, arguments

    def verify_preflight_records(self, root, assembly, records, arguments):
        path = root / 'preflight.jsonl'
        path.write_text(''.join(json.dumps(record) + '\n' for record in records))
        return verify_host_records(path, assembly, root, VERSION, **arguments)

    def test_retained_startup_preflight_cannot_supply_platform_or_rollback_parity(self):
        root, assembly, records, arguments = self.retained_preflight_records()
        self.assertEqual(len(self.verify_preflight_records(root, assembly, records, arguments)), 2)
        with self.assertRaisesRegex(ValueError, 'No actual Platform starts'):
            self.verify_preflight_records(root, assembly, records, arguments | {'retained_preflight': False})
        with self.assertRaisesRegex(ValueError, 'exactly two'):
            self.verify_preflight_records(root, assembly, records, arguments | {'retained_assembly': None})

    def test_retained_preflight_refuses_incomplete_extra_target_or_unknown_starts(self):
        root, assembly, records, arguments = self.retained_preflight_records()
        invalid = [[], records[:1], records + [copy.deepcopy(records[0])]]
        for index in range(2):
            for role in ('platform-target', 'unknown'):
                changed = copy.deepcopy(records)
                changed[index]['role'] = role
                invalid.append(changed)
        for changed in invalid:
            with self.subTest(roles=[item['role'] for item in changed]), self.assertRaisesRegex(ValueError, 'exactly two'):
                self.verify_preflight_records(root, assembly, changed, arguments)

    def test_retained_preflight_refuses_duplicate_fleets_or_mixed_host_backend_and_source(self):
        root, assembly, records, arguments = self.retained_preflight_records()
        mutations = {
            'duplicate observation': lambda value: value.update(managedRuntime=copy.deepcopy(records[0]['managedRuntime'])),
            'one reused resource PID': lambda value: value['managedRuntime']['resources'][0].update(pid=200),
            'another test host': lambda value: value['managedRuntime']['host'].update(pid=101),
            'another owned backend': lambda value: value.update(schedulerVolume=VOLUME + '-other'),
            'another source directory': lambda value: value.update(directory=str(root / 'another-source')),
            'missing source directory': lambda value: value.pop('directory'),
        }
        for name, mutate in mutations.items():
            changed = copy.deepcopy(records)
            mutate(changed[1])
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.verify_preflight_records(root, assembly, changed, arguments)

    def test_both_retained_preflight_starts_retain_full_artifact_readiness_sdk_and_port_checks(self):
        root, assembly, records, arguments = self.retained_preflight_records()
        other = root / 'other/release/Hexalith.Works.AppHost.dll'
        other.parent.mkdir(parents=True)
        other.write_bytes(b'independently hashed foreign host')
        mutations = {
            'another archive': lambda value: value.update(assembly=str(other), sha256=sha256(other)),
            'changed archive body': lambda value: value.update(sha256='0' * 64),
            'missing readiness': lambda value: value.pop('readinessPassed'),
            'degraded archive': lambda value: value.update(readinessPassed=False, worksReadinessExpectation='Degraded'),
            'missing SDK bodies': lambda value: value.update(sdkAssemblies=[]),
            'unsupported proof hook': lambda value: value['hostingStartups']['works'].update(startupHooks=['/foreign/hook.dll']),
            'undeclared proof': lambda value: value['hostingStartups']['works'].pop('declaredProofRuntime'),
            'unbound module body': lambda value: value['runtimeModules'][0].update(entrySha256='0' * 64),
            'foreign ports': lambda value: value.update(controlPlanePorts=value['controlPlanePorts'] | {'sentry': 50001}),
            'mutable dependency builds': lambda value: value.update(dependencyBuildsSuppressed=False),
        }
        for index in range(2):
            for name, mutate in mutations.items():
                changed = copy.deepcopy(records)
                mutate(changed[index])
                with self.subTest(start=index, name=name), self.assertRaises(ValueError):
                    self.verify_preflight_records(root, assembly, changed, arguments)

    def test_both_retained_preflight_starts_require_measured_complete_independent_managed_maps(self):
        root, assembly, records, arguments = self.retained_preflight_records()
        with self.assertRaisesRegex(ValueError, 'measured managed runtime inventory'):
            self.verify_preflight_records(root, assembly, records, arguments | {'managed_inventory': None})
        mutations = {
            'absent managed map': lambda value: value.pop('managedRuntime'),
            'missing resource': lambda value: value['managedRuntime']['resources'].pop(),
            'forged shared JSON': lambda value: value['managedRuntime']['resources'][0]['json'].update(sha256='0' * 64),
            'no observed PID': lambda value: value['managedRuntime']['resources'][0].update(pid=0),
            'extra resource': lambda value: (value['runtimeModules'].append(dict(value['runtimeModules'][0], resource='works-ha')),
                value['managedRuntime']['resources'].append(dict(value['managedRuntime']['resources'][0], resource='works-ha', pid=900))),
        }
        for index in range(2):
            for name, mutate in mutations.items():
                changed = copy.deepcopy(records)
                mutate(changed[index])
                with self.subTest(start=index, name=name), self.assertRaises(ValueError):
                    self.verify_preflight_records(root, assembly, changed, arguments)

    def test_mixed_or_missing_fleet_configuration_cannot_qualify(self):
        root = self.directory()
        release, record = self.host_record(root, ha=True)
        debug = root / 'bin/debug/apphost.dll'
        debug.parent.mkdir(parents=True)
        debug.write_bytes(b'valid independently hashed artifact')
        modules = record['runtimeModules']
        for configuration in [None, 'Debug', 'Custom']:
            changed = [modules[0] | {'configuration': configuration}, *modules[1:]]
            with self.subTest(configuration=configuration), self.assertRaisesRegex(ValueError, 'Release configuration'):
                self.verify(root, release, record | {'runtimeModules': changed})
        changed = [modules[0] | {'entry': str(debug), 'entrySha256': sha256(debug)}, *modules[1:]]
        with self.assertRaisesRegex(ValueError, 'Release configuration'):
            self.verify(root, release, record | {'runtimeModules': changed})
        with self.assertRaisesRegex(ValueError, 'Release deployment'):
            self.verify(root, debug, record | {'assembly': str(debug), 'sha256': sha256(debug)})

    def test_live_module_cannot_substitute_an_independently_hashed_foreign_sdk(self):
        root = self.directory()
        assembly, record = self.host_record(root, ha=True)
        foreign = root / 'foreign/Hexalith.EventStore.Aspire.dll'
        foreign.parent.mkdir()
        foreign.write_bytes(b'independently hashed SDK substitution')
        record['runtimeModules'][0]['sdkAssemblies'] = [record['sdkAssemblies'][0] | {'path': str(foreign), 'sha256': sha256(foreign)}]
        with self.assertRaisesRegex(ValueError, 'unpublished runtime SDK assembly'):
            self.verify(root, assembly, record)

    def test_live_module_from_another_sdk_version_cannot_qualify(self):
        root = self.directory()
        assembly, record = self.host_record(root, ha=True)
        record['runtimeModules'][0]['sdkAssemblies'] = [record['sdkAssemblies'][0] | {'version': '3.124.0.0'}]
        with self.assertRaisesRegex(ValueError, 'unpublished runtime SDK assembly'):
            self.verify(root, assembly, record)

    def outcomes(self, states, extra=()):
        path = self.directory() / 'states.jsonl'
        path.write_text(''.join(json.dumps({'phase': phase, 'state': state}) + '\n' for phase, state in [*states.items(), *extra]))
        return path

    def test_prefix_envelopes_refuse_bad_json_missing_state_and_duplicates_with_locations(self):
        path = self.directory() / 'states.jsonl'
        valid = json.dumps({'phase': 'first', 'state': []})
        cases = [('{broken', 'malformed persisted outcome JSON'),
                 (json.dumps({'phase': 'first', 'files': 1}), 'no phase or state'),
                 ('[]', 'no phase or state'),
                 (valid, 'Duplicate persisted outcome phase')]
        for line, message in cases:
            path.write_text(valid + '\n' + line + '\n')
            with self.subTest(line=line), self.assertRaises(ValueError) as error:
                verify_works_host.validate_persisted_prefix(path)
            self.assertIn(str(path) + ':2:', str(error.exception))
            self.assertIn(message, str(error.exception))
        for content in ('', '\n'):
            path.write_text(content)
            with self.assertRaisesRegex(ValueError, ':1: No persisted outcome envelopes'):
                verify_works_host.validate_persisted_prefix(path)
        path.unlink()
        with self.assertRaisesRegex(ValueError, ':1: No persisted outcome envelopes'):
            verify_works_host.validate_persisted_prefix(path)

    def test_valid_prefix_preserves_list_state_but_final_binding_still_requires_all_proofs(self):
        path = self.outcomes({'five-child-persisted-target-receipts': valid_states()['five-child-persisted-target-receipts']})
        prefix = verify_works_host.validate_persisted_prefix(path)
        self.assertIsInstance(prefix['five-child-persisted-target-receipts']['state'], list)
        with self.assertRaisesRegex(ValueError, 'Required target outcomes did not execute'):
            bind_persisted_outcomes(path, {key: {} for key in ROWS}, RETAINED)

    def test_valid_outcomes_derive_every_rows_four_proofs_from_named_phases(self):
        rows = {key: {} for key in ROWS}
        result = bind_persisted_outcomes(self.outcomes(valid_states()), rows, RETAINED)
        self.assertTrue(result['complete'])
        self.assertEqual(len(result['crossChecks']), len(CROSS_CHECKS))
        for key, row in rows.items():
            self.assertEqual(row['status'], 'passed')
            self.assertEqual(set(row['requiredProofs']), set(PROOF_NAMES))
            for name, proof in row['requiredProofs'].items():
                self.assertTrue(proof['passed'])
                self.assertEqual([item['phase'] for item in proof['evidence']], [phase for phase, _ in PROOFS[key][name]])
                self.assertTrue(all(item['fields'] for item in proof['evidence']))

    def test_every_mapped_proof_field_is_load_bearing(self):
        for key, proofs in PROOFS.items():
            for name, requirements in proofs.items():
                for phase, fields in requirements:
                    for field, (predicate, _) in fields.items():
                        states = valid_states()
                        with self.subTest(row=key, proof=name, phase=phase, field=field):
                            if not field:
                                # A whole-state predicate accepts the qualifying state and refuses an empty one.
                                self.assertTrue(predicate(states[phase]))
                                self.assertFalse(predicate({} if isinstance(states[phase], dict) else []))
                                continue
                            *parents, leaf = field.split('.')
                            container = states[phase]
                            for part in parents:
                                container = container[int(part)] if isinstance(container, list) else container[part]
                            del container[leaf]
                            with self.assertRaisesRegex(ValueError, 'lacks required field|Cross-phase binding failed'):
                                bind_persisted_outcomes(self.outcomes(states), {key: {}}, RETAINED)

    def test_non_qualifying_values_are_refused(self):
        cases = [
            ('platform-two-host-ha-lost-firing-stale-callback-recovery', ('trust', 'foreignCaClientRefusedByServer'), False, 'R10'),
            ('platform-two-host-ha-lost-firing-stale-callback-recovery', ('trust', 'serverIdentity'), 'spiffe://public/ns/default/eventstore', 'R10'),
            ('platform-sdk-named-mode-legacy-route-refused', ('legacyRouteStatus',), 200, 'R9'),
            ('platform-sdk-named-mode-legacy-route-refused', ('unchangedFamilySha256',), 'b' * 64, 'R9'),
            ('platform-executor-filtering-and-origin-tenant-publish-refusals', ('hidden', 'found'), True, 'R5'),
            ('platform-focused-projection-rebuild', ('concurrentDelivery', 'automaticCatchUpAfterCommit'), False, 'R4'),
            ('platform-initial-projection-convergence', ('heads', 'source-3', 'observed', 'Position'), 2, 'R3'),
            ('periodic-writers-disabled-readiness-degraded', ('status',), 'Healthy', 'R2'),
            ('platform-executor-filtering-and-origin-tenant-publish-refusals', ('wrongPort',), 200, 'R1'),
            ('protected-scoped-disposition-audit-before-mutation', ('afterGeneration',), 0, 'R8'),
            ('paged-process-restart-and-shared-store-owner-fencing', ('staleOwnerWriteRefused',), 'true', 'R7'),
            (RESTORE_PHASE, ('dateResumed',), 2, 'R6'),
            (RESTORE_PHASE, ('convergence', 'receipt', 'Replayed'), False, 'R11'),
        ]
        for phase, path, value, row in cases:
            states = valid_states()
            container = states[phase]
            for part in path[:-1]:
                container = container[part]
            container[path[-1]] = value
            with self.subTest(phase=phase, path=path), self.assertRaisesRegex(ValueError, row + ' .*does not qualify'):
                bind_persisted_outcomes(self.outcomes(states), {row: {}}, RETAINED)
        states = valid_states()
        states['five-child-persisted-target-receipts'] = states['five-child-persisted-target-receipts'][:4]
        with self.assertRaisesRegex(ValueError, 'R11 persisted'):
            bind_persisted_outcomes(self.outcomes(states), {key: {} for key in ROWS}, RETAINED)

    def test_duplicate_missing_or_unbound_phases_cannot_accept_rows(self):
        states = valid_states()
        with self.assertRaisesRegex(ValueError, 'Duplicate persisted outcome phase'):
            bind_persisted_outcomes(self.outcomes(states, [('platform-initial-projection-convergence', states['platform-initial-projection-convergence'])]),
                                    {}, RETAINED)
        for phase in sorted(required_phases()):
            missing = valid_states()
            del missing[phase]
            with self.subTest(phase=phase), self.assertRaisesRegex(ValueError, 'did not execute: ' + phase):
                bind_persisted_outcomes(self.outcomes(missing), {}, RETAINED)
        with self.assertRaisesRegex(ValueError, 'retained-host restore start'):
            bind_persisted_outcomes(self.outcomes(valid_states()), {}, [{'role': 'platform-target'}])
        malformed = self.directory() / 'states.jsonl'
        malformed.write_text(json.dumps({'phase': 'no-state'}) + '\n')
        with self.assertRaisesRegex(ValueError, 'no phase or state'):
            bind_persisted_outcomes(malformed, {}, RETAINED)

    def test_restore_and_restart_must_bind_the_captured_platform_state(self):
        for phase, path, value, message in [
            (RESTORE_PHASE, ('fleet', 'redis-key-count'), '681', 'restored fleet equals the complete snapshot'),
            (RESTORE_PHASE, ('runtimeHashes', '/runtime/Hexalith.Works.dll'), 'd' * 64, 'restored runtime binaries'),
            (RESTORE_PHASE, ('convergence', 'receipt', 'EffectId'), 'OTHER', 'Platform-written receipt'),
            ('platform-historical-restart-replay-and-family', ('familyDigest',), 'e' * 64, 'persisted historical family'),
        ]:
            states = valid_states()
            container = states[phase]
            for part in path[:-1]:
                container = container[part]
            container[path[-1]] = value
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                bind_persisted_outcomes(self.outcomes(states), {key: {} for key in ROWS}, RETAINED)

    def test_focused_projection_rebuild_is_a_required_r4_outcome(self):
        self.assertIn('platform-focused-projection-rebuild', [phase for phase, _ in PROOFS['R4']['persisted']])
        states = valid_states()
        del states['platform-focused-projection-rebuild']
        with self.assertRaisesRegex(ValueError, 'platform-focused-projection-rebuild'):
            bind_persisted_outcomes(self.outcomes(states), {key: {} for key in ROWS}, RETAINED)

    def test_every_row_maps_all_four_proofs_to_real_phases(self):
        self.assertEqual(set(PROOFS), set(ROWS))
        for key, proofs in PROOFS.items():
            self.assertEqual(set(proofs), set(PROOF_NAMES), key)
            for name, requirements in proofs.items():
                self.assertTrue(requirements, key + ' ' + name)
                self.assertTrue(all(fields for _, fields in requirements), key + ' ' + name)
        self.assertNotEqual(PROOFS['R9']['negative'][0][0], PROOFS['R9']['persisted'][0][0])

    def catalog(self, body, name='Directory.Packages.props', root=None):
        root = root or self.directory()
        path = root / name
        path.write_text('<Project><PropertyGroup>' + body + '</PropertyGroup></Project>')
        return path

    def test_catalog_selects_exactly_one_stable_public_sdk_version(self):
        selected = self.catalog("<HexalithEventStoreVersion Condition=\"'$(HexalithEventStoreVersion)' == ''\">3.125.1</HexalithEventStoreVersion>")
        self.assertEqual(selected_sdk_version(selected), VERSION)
        for body in ['', '<HexalithEventStoreVersion>3.125.1-story416.1</HexalithEventStoreVersion>',
                     '<HexalithEventStoreVersion>3.125.1</HexalithEventStoreVersion><HexalithEventStoreVersion>3.125.0</HexalithEventStoreVersion>',
                     '<HexalithEventStoreVersion>$(Other)</HexalithEventStoreVersion>']:
            with self.subTest(body=body), self.assertRaises(ValueError):
                selected_sdk_version(self.catalog(body))

    def test_current_sdk_evaluation_keeps_named_retained_cohorts_separate(self):
        selected = self.catalog(
            "<HexalithEventStoreVersion Condition=\"'$(MSBuildProjectName)' == 'Hexalith.Platform.Composition'\">4.2.0</HexalithEventStoreVersion>"
            "<HexalithEventStoreVersion Condition=\"'$(HexalithEventStoreVersion)' == ''\">5.2.0</HexalithEventStoreVersion>")
        with patch.dict(os.environ, {"HexalithEventStoreVersion": "99.0.0"}):
            self.assertEqual(selected_sdk_version(selected), "5.2.0")

    def test_conditioned_catalog_choose_does_not_count_as_public_default(self):
        path = self.directory() / 'Directory.Packages.props'
        path.write_text(
            '<Project>'
            '<Choose><When Condition="$([System.Text.RegularExpressions.Regex]::IsMatch('
            "'$(MSBuildProjectName)', '^Hexalith\\.(Projects|Tenants|Folders|EventStore)(\\.|$)'))\">"
            '<PropertyGroup>'
            "<HexalithEventStoreVersion Condition=\"'$(HexalithEventStoreVersion)' == ''\">5.6.0</HexalithEventStoreVersion>"
            '</PropertyGroup></When></Choose>'
            '<PropertyGroup>'
            "<HexalithEventStoreVersion Condition=\"'$(HexalithEventStoreVersion)' == ''\">5.8.0</HexalithEventStoreVersion>"
            '</PropertyGroup></Project>')
        self.assertEqual(selected_sdk_version(path), '5.8.0')

    def test_current_sdk_default_must_agree_with_its_evaluated_context(self):
        selected = self.catalog(
            "<HexalithEventStoreVersion Condition=\"'$(MSBuildProjectName)' == 'Unqualified.Consumer'\">4.2.0</HexalithEventStoreVersion>"
            "<HexalithEventStoreVersion Condition=\"'$(HexalithEventStoreVersion)' == ''\">5.2.0</HexalithEventStoreVersion>")
        with self.assertRaisesRegex(ValueError, "evaluated current SDK differs"):
            selected_sdk_version(selected)

    def test_works_consumer_default_pin_must_name_the_qualified_producer(self):
        pinned = self.catalog('<HexalithEventStoreVersion>3.125.1</HexalithEventStoreVersion>')
        self.assertEqual(require_consumer_pin(pinned, VERSION)['sha256'], sha256(pinned))
        for body in ['<HexalithEventStoreVersion>3.124.0</HexalithEventStoreVersion>', '']:
            with self.subTest(body=body), self.assertRaisesRegex(ValueError, 'differs from the Platform catalog'):
                require_consumer_pin(self.catalog(body), VERSION)

    def test_both_works_props_files_must_name_the_qualified_producer(self):
        pin = '<HexalithEventStoreVersion>3.125.1</HexalithEventStoreVersion>'
        root = self.directory()
        self.catalog(pin, 'Directory.Build.props', root)
        self.catalog(pin, 'Directory.Packages.props', root)
        self.assertEqual(set(require_consumer_pins(root, VERSION)), {'Directory.Build.props', 'Directory.Packages.props'})
        for name in ['Directory.Build.props', 'Directory.Packages.props']:
            changed = self.directory()
            for other in ['Directory.Build.props', 'Directory.Packages.props']:
                self.catalog('<HexalithEventStoreVersion>3.124.0</HexalithEventStoreVersion>' if other == name else pin, other, changed)
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, name):
                require_consumer_pins(changed, VERSION)

    def test_file_host_eventstore_packages_must_match_the_catalog(self):
        def host(*lines):
            path = self.directory() / 'apphost.cs'
            path.write_text('\n'.join(['#!/usr/bin/env dotnet', '#:sdk Aspire.AppHost.Sdk@13.6.1', '#:package Aspire.Hosting.Redis@13.6.1', *lines, 'var x = 1;']) + '\n')
            return path
        pinned = host('#:package Hexalith.EventStore.Aspire@3.125.1', '#:package Hexalith.EventStore.ServiceDefaults@3.125.1')
        self.assertEqual(require_host_package_pins(pinned, VERSION)['packages'], ['Hexalith.EventStore.Aspire', 'Hexalith.EventStore.ServiceDefaults'])
        for lines in [('#:package Hexalith.EventStore.Aspire@3.125.1', '#:package Hexalith.EventStore.ServiceDefaults@3.124.0'),
                      ('#:package Hexalith.EventStore.Aspire@3.125.2',), (),
                      ('#:package Hexalith.EventStore.Aspire@3.125.1', '#:package Hexalith.EventStore.Aspire@3.125.1')]:
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                require_host_package_pins(host(*lines), VERSION)

    def test_file_host_canonical_mapping_keeps_the_catalog_selection(self):
        root = self.directory()
        host = root / 'apphost.cs'
        host.write_text('#:project src/Hexalith.Platform.Composition/Hexalith.Platform.Composition.csproj\n')
        project = root / 'src/Hexalith.Platform.Composition/Hexalith.Platform.Composition.csproj'
        project.parent.mkdir(parents=True)
        references = ''.join(f'<PackageReference Include="{package}"/><ProjectReference Include="$(HexalithEventStoreRoot)/src/{package}/{package}.csproj"/>'
                             for package in ['Hexalith.EventStore.Aspire', 'Hexalith.EventStore.ServiceDefaults'])
        project.write_text('<Project><ItemGroup>' + references + '</ItemGroup></Project>')
        result = require_host_package_pins(host, VERSION)
        self.assertEqual(result['version'], VERSION)
        self.assertEqual(result['mappedProject'], str(project))
        project.write_text(project.read_text().replace('<PackageReference ', '<PackageReference VersionOverride="0.0.0" '))
        with self.assertRaisesRegex(ValueError, 'overrides'):
            require_host_package_pins(host, VERSION)

    def test_contract_requires_every_row(self):
        self.assertEqual(set(ROWS), {f'R{index}' for index in range(1, 12)})

    def test_loaded_platform_runtime_must_equal_the_host_output_dll(self):
        root = self.directory()
        assembly, record = self.host_record(root, ha=True)
        self.assertEqual(len(self.verify(root, assembly, record)), 1)
        (root / 'bin/release/Hexalith.Platform.Works.Runtime.dll').write_bytes(b'consumer compile with another pdb path')
        with self.assertRaisesRegex(ValueError, 'host-output Hexalith.Platform.Works.Runtime.dll in works'):
            self.verify(root, assembly, record)
        host, consumer = root / 'host.dll', root / 'consumer.dll'
        host.write_bytes(b'same')
        consumer.write_bytes(b'same')
        self.assertTrue(require_identical_runtime(host, consumer)['identical'])
        consumer.write_bytes(b'different')
        with self.assertRaisesRegex(ValueError, 'Path-mapped deterministic builds still differ'):
            require_identical_runtime(host, consumer)

    def test_every_live_module_entry_must_be_a_prebuilt_runtime_artifact(self):
        root = self.directory()
        assembly, record = self.host_record(root, ha=True)
        for artifacts in [{}, {str(assembly): '0' * 64}, {str(root / 'other.dll'): sha256(assembly)}]:
            with self.subTest(artifacts=artifacts), self.assertRaisesRegex(ValueError, 'prebuilt runtime artifacts'):
                self.verify(root, assembly, record, runtime_artifacts=artifacts)

    def test_platform_target_must_run_at_platform_composition(self):
        root = self.directory()
        assembly, record = self.host_record(root, ha=True)
        self.assertIn('works-ha', self.verify(root, assembly, record)[0]['platformComposition'])
        mutations = {
            'missing guard': (lambda r: r.pop('compositionGuard'), 'did not record Platform'),
            'missing resource': (lambda r: r['compositionGuard'].pop('eventstore-admin'), 'composition for eventstore-admin'),
            'equal-value overlap': (lambda r: r['compositionGuard']['works']['fixtureKeys'].append('DOTNET_ENVIRONMENT'), 'DOTNET_ENVIRONMENT'),
            'unlisted overlap': (lambda r: r['compositionGuard']['works']['platformComposedKeys'].append('WORKS_SDK_PROOF'), 'WORKS_SDK_PROOF'),
            'wrong rule': (lambda r: r['compositionGuard']['works']['permittedOverlaps'][0].update(rule='extends-composed-list'), 'APP_API_TOKEN'),
            'phantom permission': (lambda r: r['compositionGuard']['eventstore']['permittedOverlaps'].append({'key': 'OTEL_EXPORTER_OTLP_ENDPOINT', 'rule': 'redirects-otlp-export-to-owned-loopback-collector'}), 'eventstore'),
            'production environment': (lambda r: r['compositionGuard']['eventstore-operations']['composition'].update(DOTNET_ENVIRONMENT='Production'), 'Development'),
            'composed limit differs from source': (lambda r: r['compositionGuard']['eventstore']['composition'].update(EventStore__RateLimiting__PermitLimit='100000'), 'differ from its source'),
            'composed callers differ from source': (lambda r: r['compositionGuard']['works']['composition'].pop('Authentication__Workload__AllowedCallers__1'), 'differ from its source'),
            'launched limit differs': (lambda r: r['effectiveEnvironment']['eventstore'].update(EventStore__RateLimiting__PermitLimit='100000'), 'launched effective environment of eventstore'),
            'launched extra caller': (lambda r: r['effectiveEnvironment']['works'].update(Authentication__Workload__AllowedCallers__2='works'), 'launched effective environment of works'),
            'replica flag differs': (lambda r: r['effectiveEnvironment']['works-ha'].update(Works__Recovery__UseSdkRuntime='false'), 'works-ha'),
            'in-process caller differs': (lambda r: r['hostingStartups']['works']['environment'].update(Authentication__Workload__AllowedCallers__0='works'), 'in-process effective environment of works'),
            'missing in-process record': (lambda r: r['hostingStartups']['eventstore'].pop('environment'), 'in-process environment: eventstore'),
            'missing launched environment': (lambda r: r['effectiveEnvironment'].pop('eventstore-operations'), 'effective environment of eventstore-operations'),
        }
        for name, (mutate, message) in mutations.items():
            changed = copy.deepcopy(record)
            mutate(changed)
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, message):
                self.verify(root, assembly, changed)

    def test_platform_composition_literals_are_read_from_platform_source(self):
        literals = platform_composition_literals(PREVIEW_MODEL)
        self.assertEqual({key: value for key, value in literals.items() if key.startswith('EventStore__RateLimiting__')},
                         {'EventStore__RateLimiting__PermitLimit': '8192', 'EventStore__RateLimiting__ConsumerPermitLimit': '8192',
                          'EventStore__RateLimiting__TenantPermitLimits__anonymous': '8192', 'EventStore__RateLimiting__ConsumerPermitLimits__anonymous': '8192'})
        self.assertEqual(literals['Authentication__Workload__AllowedCallers__1'], 'eventstore-admin')
        self.assertEqual(literals['Works__Recovery__UseSdkRuntime'], 'true')
        unreadable = self.directory() / 'WorksPreviewModel.cs'
        unreadable.write_text('builder.WithEnvironment("Other", "value");')
        with self.assertRaisesRegex(ValueError, 'could not be read'):
            platform_composition_literals(unreadable)
        conflicting = self.directory() / 'WorksPreviewModel.cs'
        conflicting.write_text(PREVIEW_MODEL.read_text() + '\n.WithEnvironment("Authentication__Workload__AllowedCallers__0", "works")')
        with self.assertRaisesRegex(ValueError, 'conflicting literals'):
            platform_composition_literals(conflicting)

    def test_alert_clear_must_follow_the_last_raise(self):
        check = alert_cleared_after_raise('eventstore.domain.recovery.alert')
        def point(value, at):
            return {'Name': 'eventstore.domain.recovery.alert', 'Value': value, 'UnixTimeNanoseconds': at}
        self.assertTrue(check([point(1, 10), point(0, 20)]))
        self.assertTrue(check([point(1, 10), point(0, 5), point(1, 15), point(0, 30)]))
        for points in [[point(0, 5), point(1, 10)], [point(1, 10), point(0, 20), point(1, 30)], [point(0, 20)], [point(1, 10)],
                       [{'Name': 'eventstore.domain.recovery.alert', 'Value': 0}, point(1, 10)], 'not points']:
            with self.subTest(points=points):
                self.assertFalse(check(points))

    def test_alert_raise_must_follow_the_observed_degraded_state(self):
        check = alert_raised_after('eventstore.domain.recovery.alert', 'points', 'degradedObservedAt')
        observed = '2026-10-19T07:00:05.1234567+00:00'
        def state(*points, at=observed):
            return {'degradedObservedAt': at, 'points': [{'Name': 'eventstore.domain.recovery.alert', 'Value': value, 'ReceivedAt': received}
                                                         | {'UnixTimeNanoseconds': utc_ticks(received) * 100} for value, received in points]}
        self.assertTrue(check(state((1, '2026-10-19T07:00:05.1234568+00:00'))))
        self.assertTrue(check(state((1, '2026-10-19T09:00:06+02:00'))))
        self.assertTrue(check(state((1, '2026-10-19T07:00:06Z'))))
        delayed = state((1, '2026-10-19T07:00:06Z'))
        delayed['points'][0]['UnixTimeNanoseconds'] = utc_ticks('2026-10-19T07:00:01Z') * 100
        self.assertFalse(check(delayed), 'A buffered startup export received later must not qualify')
        delayed['points'][0]['UnixTimeNanoseconds'] = utc_ticks(observed) * 100
        self.assertFalse(check(delayed), 'An export at the same observed tick must not qualify')
        del delayed['points'][0]['UnixTimeNanoseconds']
        self.assertFalse(check(delayed), 'A missing exporter timestamp must not qualify')
        early_receipt = state((1, '2026-10-19T07:00:01Z'))
        early_receipt['points'][0]['UnixTimeNanoseconds'] = utc_ticks('2026-10-19T07:00:06Z') * 100
        self.assertFalse(check(early_receipt), 'A late export with an early receipt must not qualify')
        float_export = state((1, '2026-10-19T07:00:06Z'))
        float_export['points'][0]['UnixTimeNanoseconds'] = float(utc_ticks('2026-10-19T07:00:06Z') * 100)
        self.assertFalse(check(float_export), 'Exporter time must be an integer, never a float')
        # True and False compare as 1 and 0 ns; only a pre-epoch observation lets the time order accept those values.
        pre_epoch = state((1, '1970-01-01T00:00:01Z'), at='1969-12-31T23:59:59Z')
        for export_time, qualifies in [(1, True), (0, True), (True, False), (False, False)]:
            pre_epoch['points'][0]['UnixTimeNanoseconds'] = export_time
            with self.subTest(export_time=export_time):
                self.assertEqual(check(pre_epoch), qualifies, 'Exporter time must be an integer, never a boolean')
        for name, refused in [
                ('startup point only', state((1, '2026-10-19T07:00:01+00:00'))),
                ('same tick', state((1, observed))),
                ('one tick earlier', state((1, '2026-10-19T07:00:05.1234566+00:00'))),
                ('earlier in another offset', state((1, '2026-10-19T09:00:05+02:00'))),
                ('later clear only', state((1, '2026-10-19T07:00:01+00:00'), (0, '2026-10-19T07:00:06+00:00'))),
                ('unreceived point', {'degradedObservedAt': observed, 'points': [{'Name': 'eventstore.domain.recovery.alert', 'Value': 1}]}),
                ('another gauge', {'degradedObservedAt': observed, 'points': [{'Name': 'eventstore.domain.recovery.ready', 'Value': 1, 'ReceivedAt': '2026-10-19T07:00:06Z'}]}),
                ('no observation', state((1, '2026-10-19T07:00:06Z'), at=None)),
                ('offsetless observation', state((1, '2026-10-19T07:00:06Z'), at='2026-10-19T07:00:05')),
                ('malformed observation', state((1, '2026-10-19T07:00:06Z'), at='yesterday')),
                ('points list', [{'Name': 'eventstore.domain.recovery.alert', 'Value': 1, 'ReceivedAt': '2026-10-19T07:00:06Z'}])]:
            with self.subTest(name=name):
                self.assertFalse(check(refused))
        self.assertEqual(utc_ticks('2026-10-19T07:00:05.1234567+00:00') - utc_ticks('2026-10-19T07:00:05Z'), 1234567)
        self.assertEqual(utc_ticks('2026-10-19T09:00:05.5+02:00'), utc_ticks('2026-10-19T07:00:05.5000000Z'))
        for malformed in [None, 5, '', '2026-10-19', '2026-10-19T07:00:05', '2026-10-19T07:00:05.12345678Z', '2026-13-19T07:00:05Z']:
            with self.subTest(malformed=malformed):
                self.assertIsNone(utc_ticks(malformed))
        states = valid_states()
        states['disabled-recovery-otlp-alert-export']['points'].pop()
        with self.assertRaisesRegex(ValueError, 'R2 negative proof: disabled-recovery-otlp-alert-export .*does not qualify'):
            bind_persisted_outcomes(self.outcomes(states), {'R2': {}}, RETAINED)

    def test_supporting_classes_include_every_deterministic_admission_class(self):
        # Every class is pinned: a class dropped from this tuple runs in no admission lane.
        self.assertEqual(SUPPORTING_CLASSES, (
            'WorksSdkPartitionedRebuildTests', 'WorksSdkProjectionQueryTests', 'WorkItemSharedProjectionRebuildHandlerTests',
            'WorksSdkProtectedHttpTests', 'WorksQueryPolicyDeadlineTests', 'WorksSdkProofRedisOwnershipTests',
            'WorksPlatformDispositionProbeTests', 'WorksPlatformSelectedSdkPathsTests', 'WorksPlatformFleetRestoreTests',
            'WorksAppHostDiscoveryIsolationTests', 'WorksPlatformHostingCompositionTests', 'WorksPlatformTelemetryCollectorTests',
            'WorksPlatformIdentityFixtureTests', 'WorksPlatformCompositionGuardTests', 'WorksAppHostSelectionTests',
            'WorksSdkPackageContractTests', 'WorksDeclaredProofRuntimeTests',
            'WorksQualifiedRuntimeContextTests', 'WorksSdkProofPreparationTests'))

    def test_query_identity_must_be_a_resolved_delegated_executor(self):
        self.assertTrue(delegated_identity(identity()))
        for key, value in [('isDelegated', False), ('authenticatedWorkloadId', 'works'), ('userId', 'workload:eventstore'), ('originalActorId', ''),
                           ('partyId', 'party-416-other'), ('tenant', 'foreign'), ('identityCalls', 0), ('identityCalls', True), ('resolvedActor', 'other')]:
            with self.subTest(key=key, value=value):
                self.assertFalse(delegated_identity(identity() | {key: value}))
        self.assertFalse(delegated_identity(None))

    def test_retained_rollback_must_use_the_snapshot_scheduler_volume(self):
        rows = {key: {} for key in ROWS}
        self.assertTrue(bind_persisted_outcomes(self.outcomes(valid_states()), rows, RETAINED)['complete'])
        for starts in [[{'role': 'retained-rollback', 'schedulerVolume': 'works-sdk416-other'}], [{'role': 'retained-rollback'}],
                       [*RETAINED, {'role': 'retained-rollback', 'schedulerVolume': 'works-sdk416-other'}]]:
            with self.subTest(starts=starts), self.assertRaisesRegex(ValueError, "snapshot's Scheduler volume"):
                bind_persisted_outcomes(self.outcomes(valid_states()), {key: {} for key in ROWS}, starts)
        states = valid_states()
        del states[SNAPSHOT_PHASE]['schedulerVolume']
        with self.assertRaisesRegex(ValueError, "snapshot's Scheduler volume"):
            bind_persisted_outcomes(self.outcomes(states), {key: {} for key in ROWS}, RETAINED)

    def test_restored_fleet_is_an_independent_re_observation_of_the_snapshot(self):
        snapshot = {'certificates/ca.crt': 'b' * 64, 'redis-key-count': '682', DUMP_INVENTORY: 'd' * 64}
        self.assertTrue(restored_fleet_matches({'certificates/ca.crt': 'b' * 64, 'redis-key-count': '682'}, snapshot))
        for restored in [dict(snapshot), {'certificates/ca.crt': 'b' * 64}, {'certificates/ca.crt': 'b' * 64, 'redis-key-count': '681'},
                         {'certificates/ca.crt': 'b' * 64, 'redis-key-count': '682', 'extra': 'e' * 64}, 'fleet']:
            with self.subTest(restored=restored):
                self.assertFalse(restored_fleet_matches(restored, snapshot))
        self.assertFalse(restored_fleet_matches({'redis-key-count': '682'}, {'redis-key-count': '682'}))

    def test_every_integration_test_source_is_a_bound_fixture(self):
        works = self.directory()
        root = works / 'tests/Hexalith.Works.IntegrationTests'
        for relative in ['WorksSdkProofResponseHandler.cs', 'Nested/WorksSdkProofProducer.cs', 'bin/Release/Generated.cs', 'obj/Release/Generated.cs', 'notes.md']:
            (root / relative).parent.mkdir(parents=True, exist_ok=True)
            (root / relative).write_text('// ' + relative)
        (works / 'src/Hexalith.Works.AppHost').mkdir(parents=True)
        (works / 'src/Hexalith.Works.AppHost/ProjectMetadataPaths.cs').write_text('// paths')
        self.assertEqual(sorted(fixture_sources(works)), ['src/Hexalith.Works.AppHost/ProjectMetadataPaths.cs',
                                                          'tests/Hexalith.Works.IntegrationTests/Nested/WorksSdkProofProducer.cs',
                                                          'tests/Hexalith.Works.IntegrationTests/WorksSdkProofResponseHandler.cs',
                                                          'tests/Hexalith.Works.IntegrationTests/notes.md'])

    def test_fixture_projects_runner_helpers_and_copied_resources_are_bound(self):
        works = self.directory() / 'bin/obj/works'
        names = ['tests/Hexalith.Works.IntegrationTests/Hexalith.Works.IntegrationTests.csproj',
                 'tests/Hexalith.Works.IntegrationTests/SchemaEvolution/Golden/event.json',
                 'tests/Hexalith.Works.IntegrationTests/xunit.runner.json',
                 'tests/Hexalith.Works.Testing/WorkItemStateBuilder.cs',
                 'tests/Hexalith.Works.Testing/Hexalith.Works.Testing.csproj', 'xunit.runner.json']
        for name in [*names, 'tests/Hexalith.Works.Testing/obj/Generated.cs',
                     'tests/Hexalith.Works.IntegrationTests/bin/copied.json']:
            path = works / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('original fixture')
        baseline = fixture_sources(works)
        self.assertEqual(set(baseline), set(names))
        for name in names:
            path = works / name
            for change in ('mutation', 'removal'):
                with self.subTest(name=name, change=change):
                    if change == 'removal':
                        path.unlink()
                    else:
                        path.write_text('changed fixture')
                    with self.assertRaisesRegex(ValueError, 'Qualified fixtures changed'):
                        require_unchanged_fixture_sources(works, baseline)
                    path.write_text('original fixture')
        for name in ('tests/Hexalith.Works.Testing/Added.cs',
                     'tests/Hexalith.Works.IntegrationTests/SchemaEvolution/Golden/Added.json'):
            path = works / name
            path.write_text('new input')
            with self.assertRaisesRegex(ValueError, 'Qualified fixtures changed'):
                require_unchanged_fixture_sources(works, baseline)
            path.unlink()
        require_unchanged_fixture_sources(works, baseline)

    def test_fixture_inventory_refuses_linked_source_files_and_directories(self):
        works = self.directory()
        root = works / 'tests/Hexalith.Works.IntegrationTests'
        root.mkdir(parents=True)
        outside = self.directory()
        (outside / 'Fixture.cs').write_text('// linked fixture')
        for kind in ('file', 'directory'):
            link = root / ('Linked.cs' if kind == 'file' else 'Linked')
            target = outside / 'Fixture.cs' if kind == 'file' else outside
            with self.subTest(kind=kind):
                link.symlink_to(target, target_is_directory=kind == 'directory')
                with self.assertRaisesRegex(ValueError, 'symbolic link'):
                    fixture_sources(works)
                link.unlink()

    def test_fixture_inventory_refuses_additions_removals_and_changed_bytes(self):
        works = self.directory()
        root = works / 'tests/Hexalith.Works.IntegrationTests'
        root.mkdir(parents=True)
        fixture = root / 'Fixture.cs'
        fixture.write_text('// original fixture')
        resolver = works / 'src/Hexalith.Works.AppHost/ProjectMetadataPaths.cs'
        resolver.parent.mkdir(parents=True)
        resolver.write_text('// paths')
        baseline = fixture_sources(works)
        require_unchanged_fixture_sources(works, baseline)
        added = root / 'AddedBeforeCompilation.cs'
        added.write_text('// compiled without an original binding')
        with self.assertRaisesRegex(ValueError, 'pre-command baseline: .*AddedBeforeCompilation.cs'):
            require_unchanged_fixture_sources(works, baseline)
        added.unlink()
        fixture.unlink()
        with self.assertRaisesRegex(ValueError, 'pre-command baseline: .*Fixture.cs'):
            require_unchanged_fixture_sources(works, baseline)
        fixture.write_text('// changed fixture')
        with self.assertRaisesRegex(ValueError, 'pre-command baseline: .*Fixture.cs'):
            require_unchanged_fixture_sources(works, baseline)
        fixture.write_text('// original fixture')
        require_unchanged_fixture_sources(works, baseline)

    @patch('verify_works_host.published_package_hash')
    def test_published_producer_loop_binds_the_consumer_dll_to_the_public_archive(self, public_hash):
        root = self.directory()
        cache = root / 'packages'
        consumer = root / 'consumer'
        consumer.mkdir()
        package = 'Hexalith.EventStore.Client'
        restored = VERSION
        relative = package.lower() + '/' + restored
        folder = cache / relative
        folder.mkdir(parents=True)
        artifact = folder / (package.lower() + '.' + restored + '.nupkg')
        entry = 'lib/net10.0/' + package + '.dll'
        contents = b'official-package-assembly'
        commit = 'b' * 40
        repository = 'https://github.com/Hexalith/Hexalith.EventStore'
        nuspec = f'<package><metadata><repository url="{repository}" commit="{commit}" /></metadata></package>'
        with zipfile.ZipFile(artifact, 'w') as archive:
            archive.writestr(package + '.nuspec', nuspec)
            archive.writestr(entry, contents)
        public_hash.return_value = verify_works_host.content_hash(artifact.read_bytes())
        (folder / '.nupkg.metadata').write_text(json.dumps({'source': 'https://api.nuget.org/v3/index.json'}))
        assets = root / 'project.assets.json'
        assets.write_text(json.dumps({'libraries': {
            package + '/' + restored: {'type': 'package', 'path': relative, 'sha512': 'restore-sha512'},
            'Hexalith.EventStore.Source/' + restored: {'type': 'project'},
            'Other.Package/1.0.0': {'type': 'package'}}, 'packageFolders': {str(cache): {}}}))
        assembly = consumer / (package + '.dll')
        assembly.write_bytes(contents)
        self.assertEqual(published_producers(assets, consumer, restored), {package: {
            'version': restored, 'sha256': sha256(artifact), 'source': 'https://api.nuget.org/v3/index.json',
            'publicPackageSha512': public_hash.return_value,
            'nugetSha512': 'restore-sha512', 'repositoryCommit': commit, 'repositoryUrl': repository,
            'consumerAssemblySha256': sha256(assembly), 'archiveAssemblyEntry': entry}})
        public_hash.assert_called_once_with(restored, package)
        assembly.write_bytes(b'altered-extracted-consumer-dll')
        with self.assertRaisesRegex(ValueError, 'Consumer assembly differs from its selected public archive'):
            published_producers(assets, consumer, restored)
        # Keep the archive, deployed DLL, and restore metadata mutually consistent.
        with zipfile.ZipFile(artifact, 'w') as archive:
            archive.writestr(package + '.nuspec', nuspec)
            archive.writestr(entry, assembly.read_bytes())
        altered_hash = verify_works_host.content_hash(artifact.read_bytes())
        assets_document = json.loads(assets.read_bytes())
        assets_document['libraries'][package + '/' + restored]['sha512'] = altered_hash
        assets.write_text(json.dumps(assets_document))
        (folder / '.nupkg.metadata').write_text(json.dumps({
            'source': 'https://api.nuget.org/v3/index.json', 'contentHash': altered_hash}))
        with self.assertRaisesRegex(ValueError, 'differs from the nuget.org packageHash'):
            published_producers(assets, consumer, restored)
        public_hash.side_effect = OSError('catalog unavailable')
        with self.assertRaisesRegex(OSError, 'catalog unavailable'):
            published_producers(assets, consumer, restored)

    def test_extracted_package_assembly_must_match_the_selected_archive(self):
        root = self.directory()
        assembly = root / 'Hexalith.EventStore.Client.dll'
        assembly.write_bytes(b'published-assembly')
        artifact = root / 'package.nupkg'
        with zipfile.ZipFile(artifact, 'w') as archive:
            archive.writestr('lib/net10.0/' + assembly.name, assembly.read_bytes())
        bound = require_archive_assembly(artifact, assembly)
        self.assertEqual(bound['consumerAssemblySha256'], sha256(assembly))
        self.assertEqual(bound['archiveAssemblyEntry'], 'lib/net10.0/' + assembly.name)
        assembly.write_bytes(b'modified-extracted-assembly')
        with self.assertRaisesRegex(ValueError, 'differs from its selected public archive'):
            require_archive_assembly(artifact, assembly)

    def test_canonical_inventory_binds_full_revision_and_ordinary_test_changes(self):
        root = self.directory()
        fixture = root / 'tests' / 'fixture.cs'
        fixture.parent.mkdir()
        fixture.write_text('original fixture')
        helper = root / 'eng' / 'helper.py'
        helper.parent.mkdir()
        helper.write_text('helper')
        head = 'a' * 40
        names = b'tests/fixture.cs\0eng/helper.py\0_bmad-output/evidence.json\0'
        with patch('verify_works_host.subprocess.check_output', side_effect=[names, head + '\n', names, head + '\n']):
            before = verify_works_host.canonical_source_snapshot(root)
            fixture.write_text('changed fixture')
            after = verify_works_host.canonical_source_snapshot(root)
        self.assertEqual(before['commit'], head)
        self.assertEqual(set(before['sourceFiles']), {'tests/fixture.cs', 'eng/helper.py'})
        self.assertNotEqual(before['inventorySha256'], after['inventorySha256'])
        self.assertNotEqual(before['sourceFiles']['tests/fixture.cs'], after['sourceFiles']['tests/fixture.cs'])

    def test_fixture_inventory_is_bound_before_the_first_command(self):
        works = self.directory()
        artifacts = self.directory() / 'evidence'
        args = type('Args', (), {'works_root': works, 'runtime_sdk_root': None, 'artifacts_path': artifacts, 'prepare_only': False})()
        snapshot = {'root': str(works), 'commit': 'c', 'sourceFiles': {'src/Hexalith.Works/Hexalith.Works.csproj': DIGEST}, 'inventorySha256': 'i'}
        fixtures = {'tests/Hexalith.Works.IntegrationTests/fixture.cs': DIGEST}
        def command(*unused, **kwargs):
            self.assertEqual(json.loads((artifacts / 'ledger.json').read_text())['fixtureSources'], fixtures)
            raise RuntimeError('stopped after checking the pre-command inventory')
        with patch('verify_works_host.selected_sdk_version', return_value=VERSION), \
                patch('verify_works_host.works_managed_runtime.inventory', return_value={'version': '11.0.1'}), \
                patch('verify_works_host.require_consumer_pins', return_value={}), \
                patch('verify_works_host.require_host_package_pins', return_value={}), \
                patch('verify_works_host.source_snapshot', return_value=snapshot), \
                patch('verify_works_host.fixture_sources', return_value=fixtures), \
                patch('verify_works_host.canonical_source_snapshot', return_value=snapshot), \
                patch('verify_works_host.linked_fixture_snapshot', return_value={}), \
                patch('verify_works_host.sha256', return_value=DIGEST), \
                patch('verify_works_host.run_owned', side_effect=command):
            self.assertEqual(verify_works_host.run_verification(args), 1)
        self.assertIn('pre-command inventory', json.loads((artifacts / 'ledger.json').read_text())['failure'])

    def test_unexpected_failure_types_are_recorded_in_the_ledger(self):
        snapshot = {'commit': 'c', 'sourceFiles': {}, 'inventorySha256': 'i'}
        cases = [
            ('command', {'run': KeyError('unexpected-ledger-key')}, "KeyError: 'unexpected-ledger-key'"),
            ('command', {'run': RuntimeError('unexpected runtime failure')}, 'RuntimeError: unexpected runtime failure'),
            ('command', {'run': http.client.IncompleteRead(b'partial', 10)}, 'IncompleteRead: IncompleteRead(7 bytes read, 10 more expected)'),
            # The inventory before the first command is recorded too, not only failures inside a command.
            ('inventory', {'snapshot': RuntimeError('unreadable consumer source')}, 'RuntimeError: unreadable consumer source'),
            ('selection', {'version': RuntimeError('unreadable catalog')}, 'RuntimeError: unreadable catalog'),
        ]
        for stage, failures, expected in cases:
            works = self.directory()
            artifacts = self.directory() / 'evidence'
            args = type('Args', (), {'works_root': works, 'runtime_sdk_root': None, 'artifacts_path': artifacts, 'prepare_only': False})()
            with self.subTest(stage=stage, expected=expected), \
                    patch('verify_works_host.selected_sdk_version', return_value=VERSION, side_effect=failures.get('version')), \
                    patch('verify_works_host.works_managed_runtime.inventory', return_value={'version': '11.0.1'}), \
                    patch('verify_works_host.require_consumer_pins', return_value={}), \
                    patch('verify_works_host.require_host_package_pins', return_value={}), \
                    patch('verify_works_host.source_snapshot', return_value=snapshot | {'root': str(works)}, side_effect=failures.get('snapshot')), \
                    patch('verify_works_host.fixture_sources', return_value={}), \
                    patch('verify_works_host.canonical_source_snapshot', return_value=snapshot | {'root': str(works)}), \
                    patch('verify_works_host.linked_fixture_snapshot', return_value={}), \
                    patch('verify_works_host.sha256', return_value=DIGEST), \
                    patch('verify_works_host.run_owned', side_effect=failures.get('run', AssertionError('no command expected'))):
                self.assertEqual(verify_works_host.run_verification(args), 1)
                ledger = json.loads((artifacts / 'ledger.json').read_text())
                self.assertEqual(ledger['failure'], expected)
                self.assertEqual(ledger['status'], 'incomplete')

    def test_run_verification_refuses_non_empty_artifacts_directory_without_overwriting_evidence(self):
        works = self.directory()
        artifacts = self.directory() / 'existing-evidence'
        artifacts.mkdir()
        sentinel = artifacts / 'sentinel.txt'
        sentinel.write_text('preserved-prior-evidence')
        args = type('Args', (), {'works_root': works, 'runtime_sdk_root': None, 'artifacts_path': artifacts,
                                'prepare_only': False, 'profile': 'ci'})()
        with patch('verify_works_host.selected_sdk_version', side_effect=AssertionError('must refuse before selection')), \
                patch('verify_works_host.run_owned', side_effect=AssertionError('must refuse before commands')), \
                self.assertRaisesRegex(
                    ValueError, r'^Artifacts directory must be empty; existing evidence cannot be reused or overwritten$'
                ):
            verify_works_host.run_verification(args)
        self.assertEqual(sentinel.read_text(), 'preserved-prior-evidence')
        self.assertFalse((artifacts / 'ledger.json').exists())
        self.assertEqual(list(artifacts.iterdir()), [sentinel])

    def test_run_verification_records_consumer_and_host_pin_failures_in_the_ledger(self):
        cases = (
            ('consumer_pins', 'verify_works_host.require_consumer_pins', 'Works consumer pin differs from selected SDK 3.125.1'),
            ('host_pins', 'verify_works_host.require_host_package_pins', 'File host apphost.cs package pin differs from selected SDK 3.125.1'),
        )
        for label, target, message in cases:
            works = self.directory()
            artifacts = self.directory() / 'evidence'
            args = type('Args', (), {'works_root': works, 'runtime_sdk_root': None, 'artifacts_path': artifacts,
                                    'prepare_only': False, 'profile': 'ci'})()
            with self.subTest(case=label), \
                    patch('verify_works_host.selected_sdk_version', return_value=VERSION), \
                    patch('verify_works_host.sha256', return_value=DIGEST), \
                    patch('verify_works_host.require_consumer_pins', return_value={}), \
                    patch('verify_works_host.require_host_package_pins', return_value={}), \
                    patch(target, side_effect=ValueError(message)), \
                    patch('verify_works_host.run_owned', side_effect=AssertionError('no command expected')):
                self.assertEqual(verify_works_host.run_verification(args), 1)
                ledger = json.loads((artifacts / 'ledger.json').read_text())
                self.assertEqual(ledger['status'], 'incomplete')
                self.assertEqual(ledger['failure'], message)
                self.assertEqual(ledger['commands'], [])
                self.assertNotIn('selectedSdk', ledger)

    def test_run_verification_refuses_rows_with_absent_published_producer_or_consumer(self):
        incomplete_producers = (
            {package: {'version': VERSION} for _, package, _, _ in ROWS.values() if package != 'Hexalith.EventStore.ServiceDefaults'}
            | {'Hexalith.EventStore.Client': {'version': VERSION}}
        )
        ledger, _, _ = self.run_until_live_lanes(b'qualified runtime', producers=incomplete_producers)
        self.assertEqual(ledger['status'], 'incomplete')
        self.assertEqual(ledger['failure'], 'A row has an absent published producer or consumer: ' + ROWS['R10'][0])
        self.assertEqual(verify_works_host.target_commands(ledger['commands']), [])

        ledger, _, _ = self.run_until_live_lanes(b'qualified runtime', omit_consumer_files=(ROWS['R5'][3],))
        self.assertEqual(ledger['status'], 'incomplete')
        self.assertEqual(ledger['failure'], 'A row has an absent published producer or consumer: ' + ROWS['R5'][0])
        self.assertIsNone(ledger['rows']['R5']['consumerSha256'])
        self.assertEqual(verify_works_host.target_commands(ledger['commands']), [])

    def test_run_verification_verifies_and_forwards_platform_source_binding(self):
        platform = Path(verify_works_host.__file__).resolve().parents[1]
        manifest = self.directory() / 'platform-snapshot.json'
        manifest.write_text('{}')
        origin_root = self.directory() / 'platform-origin'
        verified = {'manifestSha256': DIGEST, 'originRoot': str(origin_root), 'originCommit': 'b' * 40}

        canonical_calls = []
        snapshot_calls = []
        ledger, _, _ = self.run_until_live_lanes(
            b'qualified runtime', finish=True, platform_source_binding=manifest,
            snapshot_verify_result=verified, observed_canonical_calls=canonical_calls,
            observed_snapshot_calls=snapshot_calls)
        self.assertEqual(ledger['status'], 'passed-disposable-synthetic-parity-and-rollback')
        self.assertEqual(ledger['platformSourceSnapshot'], verified)
        self.assertEqual(ledger['canonicalSources']['Platform']['root'], str(origin_root))
        self.assertEqual(snapshot_calls, [(manifest, platform)])
        self.assertIn((origin_root, platform), canonical_calls)

        invalid_calls = []
        ledger, _, _ = self.run_until_live_lanes(
            b'qualified runtime', finish=False, platform_source_binding=manifest,
            snapshot_verify_error=ValueError('Platform snapshot manifest does not match execution export'),
            observed_snapshot_calls=invalid_calls)
        self.assertEqual(ledger['status'], 'incomplete')
        self.assertEqual(ledger['failure'], 'Platform snapshot manifest does not match execution export')
        self.assertEqual(ledger['commands'], [])
        self.assertNotIn('platformSourceSnapshot', ledger)
        self.assertEqual(invalid_calls, [(manifest, platform)])

    def test_run_verification_prepare_only_exits_zero_without_running_live_lanes(self):
        ledger, _, _ = self.run_until_live_lanes(b'qualified runtime', prepare_only=True)
        self.assertEqual(ledger['status'], 'preparation-passed; parity-incomplete')
        self.assertFalse(ledger['rollback']['complete'])
        self.assertNotIn('failure', ledger)
        self.assertEqual(verify_works_host.target_commands(ledger['commands']), [])
        command_names = [entry['name'] for entry in ledger['commands']]
        self.assertNotIn('selected-runtime-binaries', command_names)
        self.assertNotIn('platform-telemetry', command_names)
        self.assertNotIn('qualifiedToolchain', ledger)
        self.assertNotIn('isolatedRuntime', ledger)
        self.assertIn('proofRuntimeManifest', ledger)
        self.assertIn('qualifiedWorksRuntime', ledger)
        self.assertIn('runtimeArtifacts', ledger)

    def test_run_verification_records_called_process_error_in_the_ledger(self):
        def raise_called_process_error(name, arguments, kwargs):
            if name == 'platform-telemetry':
                kwargs['stdout'].write('telemetry stderr output')
                raise subprocess.CalledProcessError(23, arguments)

        ledger, artifacts, _ = self.run_until_live_lanes(b'qualified runtime', command_effect=raise_called_process_error)
        self.assertEqual(ledger['status'], 'incomplete')
        self.assertFalse(ledger['rollback']['complete'])
        self.assertTrue(ledger['failure'].startswith('CalledProcessError: '))
        self.assertIn('returned non-zero exit status 23', ledger['failure'])
        failed = ledger['commands'][-1]
        self.assertEqual(failed['name'], 'platform-telemetry')
        self.assertEqual(failed['failure'], ledger['failure'])
        self.assertIn('elapsedSeconds', failed)
        self.assertIn('sha256', failed)
        self.assertEqual((artifacts / failed['log']).read_text(), 'telemetry stderr output')

    def run_with_real_input_closure(self, mid_run_tamper=None, *, dapr_runtime_version=None,
                                    pinned_dapr_runtime='1.18.7', dapr_cli_version='1.18.2',
                                    dapr_cli_output=None, runtime_setup=None, extra_patches=(),
                                    observed_dapr_cli_calls=None):
        """Drive run_verification end to end with real sha256 and unpatched require_unchanged_inputs."""
        workspace = self.directory()
        platform = workspace / 'platform'
        works = workspace / 'works'
        runtime_sdk = works / 'references/Hexalith.EventStore'
        artifacts = workspace / 'evidence'
        runtime_bin = workspace / 'daprd'
        runtime_bin.write_bytes(b'qualified runtime')
        runtime_bin.chmod(0o755)
        if runtime_setup is not None:
            runtime_bin = runtime_setup(workspace, runtime_bin)

        def write(path, content):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)

        # Platform tree
        write(platform / 'apphost.cs', '// file host')
        write(platform / 'src/Hexalith.Platform.EventStoreHost/WorksRegistry.props', '<Project />')
        catalog_props = '<HexalithAspireHostingDaprVersion>1.0.0</HexalithAspireHostingDaprVersion>'
        if dapr_runtime_version is not None:
            catalog_props += (
                '<HexalithDaprRuntimeVersion>' + dapr_runtime_version + '</HexalithDaprRuntimeVersion>'
                '<HexalithDaprCliVersion>' + dapr_cli_version + '</HexalithDaprCliVersion>'
            )
        write(
            platform / verify_works_host.CATALOG,
            '<Project><PropertyGroup>' + catalog_props + '</PropertyGroup></Project>',
        )
        qualified_daprd = hashlib.sha256(b'qualified runtime').hexdigest()
        if dapr_runtime_version is not None:
            write(
                platform / verify_works_host.works_toolchain.PIN,
                json.dumps({'qualifiedDaprRuntime': pinned_dapr_runtime, 'linuxAmd64DaprdSha256': qualified_daprd}),
            )
        write(platform / 'DaprComponents/accesscontrol.yaml', 'apiVersion: dapr.io/v1alpha1\n')
        write(platform / 'config/works-production-profile.schema.json', '{}')
        write(platform / 'src/Hexalith.Platform.Composition/Hexalith.Platform.Composition.csproj', '<Project />')
        write(platform / 'src/Hexalith.Platform.Composition/WorksPreviewModel.cs', '// preview model')
        write(platform / 'src/Hexalith.Platform.Composition/WorksProductionProfile.cs', '// production profile')
        fake_verifier = platform / 'eng/verify_works_host.py'
        write(fake_verifier, '# verifier')
        for helper in verify_works_host.VERIFIER_HELPERS:
            write(platform / 'eng' / helper, '# ' + helper)

        # Works tree
        for _, _, _, consumer in ROWS.values():
            if not consumer.startswith('P/'):
                write(works / consumer, '// consumer')
        write(works / 'src/Hexalith.Works/Hexalith.Works.csproj', '<Project />')
        for name in ('Directory.Build.props', 'Directory.Build.targets', 'Directory.Packages.props'):
            write(works / name, '<Project />')
        write(
            works / 'tests/Hexalith.Works.IntegrationTests/Hexalith.Works.IntegrationTests.csproj',
            '<Project><ItemGroup><Compile Include="$(HexalithPartiesRoot)/src/Authority.cs" /></ItemGroup></Project>',
        )
        write(works / 'tests/Hexalith.Works.IntegrationTests/Fixture.cs', '// fixture')
        write(works / verify_works_host.PROOF_TARGETS, '<Project />')
        write(works / 'tests/Hexalith.Works.Testing/Hexalith.Works.Testing.csproj', '<Project />')
        write(works / 'tests/Hexalith.Works.Testing/Builder.cs', '// builder')
        write(works / 'xunit.runner.json', '{"failSkips":true}')
        write(works / 'references/Hexalith.Parties/src/Authority.cs', '// authority')
        write(works / 'references/Hexalith.Platform/src/Hexalith.Platform.Identity/Hexalith.Platform.Identity.csproj', '<Project />')
        write(works / 'references/Hexalith.Platform/src/Hexalith.Platform.Identity/Identity.cs', '// identity')

        # Embedded EventStore SDK checkout under Works
        write(runtime_sdk / 'src/Domain/Domain.cs', '// sdk domain')
        write(runtime_sdk / 'src/Domain/Domain.csproj', '<Project />')
        for name in verify_works_host.BUILD_FILES:
            write(runtime_sdk / name, '<Project />')
        write(runtime_sdk / verify_works_host.REALM_MANIFEST, '{"schema":"hexalith.module-manifest.v2"}')
        write(runtime_sdk / 'references/Hexalith.Builds/Props/Directory.Packages.props', '<Project />')
        write(runtime_sdk / 'references/Hexalith.Builds/Props/Hexalith.Build.props', '<Project />')

        def fake_check_output(command, **kwargs):
            if command == ['dapr', '--version']:
                if observed_dapr_cli_calls is not None:
                    observed_dapr_cli_calls.append((command, dict(kwargs)))
                if isinstance(dapr_cli_output, BaseException):
                    raise dapr_cli_output
                if dapr_cli_output is not None:
                    return dapr_cli_output
                return 'CLI version: ' + dapr_cli_version + '\nRuntime version: ' + pinned_dapr_runtime
            self.assertEqual(command[:2], ['git', '-C'])
            owner = Path(command[2])
            arguments = command[3:]
            if arguments == ['rev-parse', '--show-toplevel']:
                return str(owner) + '\n'
            if arguments == ['rev-parse', 'HEAD']:
                return 'a' * 40 + '\n'
            self.assertEqual(arguments, ['ls-files', '-z', '--cached', '--others', '--exclude-standard'])
            return '\0'.join(
                path.relative_to(owner).as_posix() for path in sorted(owner.rglob('*')) if path.is_file()
            ).encode() + b'\0'

        def fake_retained_prepare(bundle, works_root, output):
            output = Path(output)
            write(output / 'Program.cs', '// retained source')
            (output / 'references').mkdir()
            return {
                'root': str(output),
                'sourceFiles': {'Program.cs': sha256(output / 'Program.cs')},
                'dependencyLinks': {},
            }

        producers = {package: {'version': VERSION} for _, package, _, _ in ROWS.values()} | {'Hexalith.EventStore.Client': {'version': VERSION}}

        def fake_file_host_sdk_identity(host_output, version):
            host_dir = verify_works_host.file_host_directory(host_output)
            return {
                'Hexalith.EventStore.Aspire': {
                    'version': version,
                    'consumerAssemblySha256': sha256(host_dir / 'Hexalith.EventStore.Aspire.dll'),
                }
            }

        def command(arguments, **kwargs):
            name = Path(kwargs['stdout'].name).stem
            if name == 'platform-file-host-release':
                output = artifacts / 'host/bin/release'
                output.mkdir(parents=True)
                for filename in (
                    'apphost.dll', 'Hexalith.Platform.Composition.dll',
                    'Hexalith.Platform.Works.Runtime.dll', 'Hexalith.EventStore.Aspire.dll',
                ):
                    (output / filename).write_bytes(b'deterministic-platform-runtime')
            elif name == 'works-consumer-release':
                output = artifacts / 'consumer/bin/Hexalith.Works.IntegrationTests/release'
                output.mkdir(parents=True)
                for suffix in ('', '.dll', '.deps.json', '.runtimeconfig.json'):
                    (output / ('Hexalith.Works.IntegrationTests' + suffix)).write_text('qualified consumer output')
                (output / 'Hexalith.Platform.Works.Runtime.dll').write_bytes(b'deterministic-platform-runtime')
                (output / 'Hexalith.Platform.Identity.dll').write_bytes(b'identity-assembly')
            elif name.startswith('registry-Hexalith.'):
                output = artifacts / 'registry-runtime/bin' / name.removeprefix('registry-') / 'release'
                output.mkdir(parents=True)
                (output / 'Hexalith.Works.Server.dll').write_bytes(b'owner')
            elif name.startswith('runtime-release-prebuild-'):
                project = next(Path(arg) for arg in arguments if str(arg).endswith('.csproj'))
                output = artifacts / 'runtime/bin' / project.stem / 'release'
                output.mkdir(parents=True)
                (output / (project.stem + '.dll')).write_bytes(('prebuilt-' + project.stem).encode())
            elif name in ('selected-runtime-binaries', 'retained-host-preflight'):
                path = Path(kwargs['env']['WORKS_SDK_PROOF_EVIDENCE_PATH'])
                path.write_text(json.dumps({'phase': name, 'state': {'files': 1}}) + '\n')
            if mid_run_tamper is not None:
                mid_run_tamper(name, artifacts, works, platform)
            return subprocess.CompletedProcess(arguments, 0)

        pins = {
            'daprCli': dapr_cli_version, 'daprRuntime': pinned_dapr_runtime, 'linuxAmd64DaprdSha256': qualified_daprd,
            'catalog': str(platform / verify_works_host.CATALOG),
            'catalogSha256': sha256(platform / verify_works_host.CATALOG),
        }
        args = type('Args', (), {'works_root': works, 'runtime_sdk_root': None, 'artifacts_path': artifacts,
                                'prepare_only': False, 'profile': 'ci'})()
        clean_env = {k: v for k, v in os.environ.items() if k not in ('HexalithBuildsRoot', 'HexalithEventStoreRoot')}
        clean_env['WORKS_PLATFORM_DAPRD'] = str(runtime_bin)
        clean_env['WORKS_REGISTRY_TENANT'] = 'sdk415-tree-probe'
        clean_env['WORKS_REGISTRY_BEARER_FILE'] = str(workspace / 'identity')

        patches = [
            patch.object(verify_works_host, '__file__', str(fake_verifier)),
            patch('verify_works_host.require_registry_access'),
            patch('verify_works_host.works_host_snapshot.pinned_owner', return_value='a' * 40),
            patch('verify_works_host.works_host_snapshot.registry_owner_identity',
                  return_value={'root': str(works), 'commit': 'a' * 40}),
            patch('verify_works_host.subprocess.check_output', side_effect=fake_check_output),
            patch('verify_works_host.selected_sdk_version', return_value=VERSION),
            patch('verify_works_host.works_managed_runtime.inventory', return_value={'version': '11.0.1'}),
            patch('verify_works_host.require_consumer_pins', return_value={}),
            patch('verify_works_host.require_host_package_pins', return_value={}),
            patch('verify_works_host.require_passed_tests', return_value={'total': 1, 'passed': 1, 'skipped': 0}),
            patch('verify_works_host.published_producers', return_value=producers),
            patch('verify_works_host.file_host_sdk_identity', side_effect=fake_file_host_sdk_identity),
            patch('verify_works_host.require_published_runtime_source', return_value={}),
            patch('verify_works_host.retained_works_host.prepare', side_effect=fake_retained_prepare),
            patch('verify_works_host.host_ephemeral_port_range', return_value=(32768, 60999)),
            patch('verify_works_host.host_reserved_port_ranges', return_value=((20000, 20999),)),
            patch('verify_works_host.select_control_plane_ports', return_value={'sentry': 41001, 'placement': 41002, 'scheduler': 41003}),
            patch('verify_works_host.verify_host_records', return_value=[]),
            patch('verify_works_host.registry_callbacks', return_value=[]),
            patch('verify_works_host.platform_composition_literals', return_value={}),
            patch('verify_works_host.isolated_daprd.verify', return_value={}),
            patch.dict(os.environ, clean_env, clear=True),
            patch('verify_works_host.run_owned', side_effect=command),
            *extra_patches,
        ]
        if dapr_runtime_version is None:
            patches.append(patch('works_toolchain.load', return_value=pins))
        with ExitStack() as stack:
            for item in patches:
                stack.enter_context(item)
            outcomes = stack.enter_context(
                patch('verify_works_host.bind_persisted_outcomes', return_value={'complete': True})
            )
            exit_code = verify_works_host.run_verification(args)

        return exit_code, json.loads((artifacts / 'ledger.json').read_text()), artifacts, outcomes

    def test_run_verification_end_to_end_real_require_unchanged_inputs_rejects_mid_run_tamper(self):
        # Positive control: unpatched require_unchanged_inputs passes when nothing mutates mid-run.
        exit_code, ledger, _, outcomes = self.run_with_real_input_closure()
        self.assertEqual(exit_code, 0)
        self.assertEqual(ledger['status'], 'passed-disposable-synthetic-parity-and-rollback')
        self.assertEqual(ledger['rollback'], {'complete': True})
        outcomes.assert_called_once()

        def mutate_registry_owner(name, artifacts, works, platform):
            if name == 'platform-recovery':
                (artifacts / 'registry-runtime/bin/Hexalith.Works/release/Hexalith.Works.Server.dll').write_bytes(b'other')

        def mutate_runtime_artifact(name, artifacts, works, platform):
            if name == 'platform-recovery':
                (artifacts / 'runtime/bin/Hexalith.EventStore/release/Hexalith.EventStore.dll').write_bytes(b'tampered-eventstore')

        def mutate_qualified_works_dll(name, artifacts, works, platform):
            if name == 'platform-ha':
                (artifacts / 'runtime/bin/Hexalith.Works/release/Hexalith.Works.dll').write_bytes(b'tampered-works')

        def mutate_qualified_works_manifest(name, artifacts, works, platform):
            if name == 'platform-projection':
                manifest = artifacts / 'qualified-works-runtime.json'
                manifest.chmod(0o600)
                manifest.write_text('{}')

        cases = (
            (
                'registry_owner',
                mutate_registry_owner,
                lambda artifacts: 'A qualified runtime artifact membership or bytes changed during execution',
            ),
            (
                'runtime_artifact',
                mutate_runtime_artifact,
                lambda artifacts: 'A qualified runtime artifact membership or bytes changed during execution',
            ),
            (
                'qualified_works_dll',
                mutate_qualified_works_dll,
                lambda artifacts: 'The independently qualified Works runtime or source changed: '
                + str((artifacts / 'runtime/bin/Hexalith.Works/release/Hexalith.Works.dll').resolve()),
            ),
            (
                'qualified_works_manifest',
                mutate_qualified_works_manifest,
                lambda artifacts: 'The independently frozen Works runtime manifest changed',
            ),
        )
        for label, tamper, expected_failure in cases:
            with self.subTest(tamper=label):
                exit_code, ledger, artifacts, outcomes = self.run_with_real_input_closure(mid_run_tamper=tamper)
                self.assertEqual(exit_code, 1)
                self.assertEqual(ledger['status'], 'incomplete')
                self.assertEqual(ledger['failure'], expected_failure(artifacts))
                self.assertFalse(ledger['rollback']['complete'])
                outcomes.assert_not_called()

    def test_run_verification_refuses_mismatched_dapr_runtime_pin_and_toolchain_failures(self):
        post_toolchain_commands = {
            'selected-runtime-binaries', 'platform-telemetry', 'retained-host-preflight',
            'platform-recovery', 'platform-historical', 'platform-ha', 'platform-mtls', 'platform-projection',
        }
        cli_calls = []
        # Positive control: real works_toolchain.load + qualify + require_toolchain_authority pass on matching pins.
        exit_code, ledger, _, outcomes = self.run_with_real_input_closure(
            dapr_runtime_version='1.19.1',
            pinned_dapr_runtime='1.19.1',
            dapr_cli_version='1.19.1',
            dapr_cli_output='CLI version: 1.19.1\nRuntime version: 1.18.3',
            observed_dapr_cli_calls=cli_calls,
        )
        self.assertEqual(exit_code, 0)
        self.assertEqual(ledger['status'], 'passed-disposable-synthetic-parity-and-rollback')
        self.assertEqual(ledger['qualifiedToolchain']['daprRuntime'], '1.19.1')
        self.assertEqual(ledger['qualifiedToolchain']['daprCli'], '1.19.1')
        self.assertEqual(len(cli_calls), 1)
        self.assertEqual(cli_calls[0][1].get('timeout'), verify_works_host.works_toolchain.DEFAULT_TIMEOUT)
        outcomes.assert_called_once()

        def mutate_bytes(workspace, runtime_bin):
            runtime_bin.write_bytes(b'unqualified runtime')
            return runtime_bin

        def non_executable(workspace, runtime_bin):
            runtime_bin.chmod(0o600)
            return runtime_bin

        def make_directory(workspace, runtime_bin):
            directory = workspace / 'daprd-dir'
            directory.mkdir()
            return directory

        def make_fifo(workspace, runtime_bin):
            fifo = workspace / 'daprd-fifo'
            os.mkfifo(fifo)
            return fifo

        def missing_path(workspace, runtime_bin):
            return workspace / 'missing-daprd'

        cases = [
            (
                'mismatched_catalog_pin',
                {'dapr_runtime_version': '1.19.4', 'pinned_dapr_runtime': '1.19.1', 'dapr_cli_version': '1.19.1'},
                r'Builds catalog selects Dapr runtime 1\.19\.4.*1\.19\.1.*requalify',
                0,
            ),
            (
                'mismatched_daprd_hash',
                {'dapr_runtime_version': '1.19.1', 'pinned_dapr_runtime': '1.19.1', 'dapr_cli_version': '1.19.1',
                 'runtime_setup': mutate_bytes},
                r'Installed daprd differs from Platform\'s qualified Works proof runtime hash',
                0,
            ),
            (
                'mismatched_cli_version',
                {'dapr_runtime_version': '1.19.1', 'pinned_dapr_runtime': '1.19.1', 'dapr_cli_version': '1.19.1',
                 'dapr_cli_output': 'CLI version: 1.18.0\nRuntime version: 1.19.1'},
                r'Installed Dapr differs from Platform\'s qualified Works proof toolchain',
                1,
            ),
            (
                'cli_timeout',
                {'dapr_runtime_version': '1.19.1', 'pinned_dapr_runtime': '1.19.1', 'dapr_cli_version': '1.19.1',
                 'dapr_cli_output': subprocess.TimeoutExpired(['dapr', '--version'], 30)},
                r'^TimeoutExpired: ',
                1,
            ),
            (
                'hash_timeout',
                {'dapr_runtime_version': '1.19.1', 'pinned_dapr_runtime': '1.19.1', 'dapr_cli_version': '1.19.1',
                 'extra_patches': (
                     patch.object(
                         verify_works_host.works_toolchain.time,
                         'monotonic',
                         side_effect=itertools.count(100.0, 20.0),
                     ),
                 )},
                r'^TimeoutError: Timed out hashing daprd',
                0,
            ),
            (
                'non_regular_daprd_dir',
                {'dapr_runtime_version': '1.19.1', 'pinned_dapr_runtime': '1.19.1', 'dapr_cli_version': '1.19.1',
                 'runtime_setup': make_directory},
                r'qualified daprd must be a regular file',
                0,
            ),
            (
                'non_executable_daprd',
                {'dapr_runtime_version': '1.19.1', 'pinned_dapr_runtime': '1.19.1', 'dapr_cli_version': '1.19.1',
                 'runtime_setup': non_executable},
                r'^PermissionError: The qualified daprd is not executable',
                0,
            ),
            (
                'missing_daprd',
                {'dapr_runtime_version': '1.19.1', 'pinned_dapr_runtime': '1.19.1', 'dapr_cli_version': '1.19.1',
                 'runtime_setup': missing_path},
                r'^FileNotFoundError: ',
                0,
            ),
        ]
        if hasattr(os, 'mkfifo'):
            cases.append((
                'non_regular_daprd_fifo',
                {'dapr_runtime_version': '1.19.1', 'pinned_dapr_runtime': '1.19.1', 'dapr_cli_version': '1.19.1',
                 'runtime_setup': make_fifo},
                r'qualified daprd must be a regular file',
                0,
            ))

        for label, options, expected_pattern, expected_cli_calls in cases:
            with self.subTest(case=label):
                observed_calls = []
                exit_code, ledger, artifacts, outcomes = self.run_with_real_input_closure(
                    observed_dapr_cli_calls=observed_calls, **options
                )
                self.assertEqual(exit_code, 1)
                self.assertEqual(ledger['status'], 'incomplete')
                self.assertRegex(ledger['failure'], expected_pattern)
                self.assertEqual(verify_works_host.target_commands(ledger['commands']), [])
                self.assertFalse(post_toolchain_commands & {entry['name'] for entry in ledger['commands']})
                self.assertNotIn('qualifiedToolchain', ledger)
                self.assertNotIn('isolatedRuntime', ledger)
                self.assertFalse((artifacts / 'isolated-daprd').exists())
                self.assertEqual(len(observed_calls), expected_cli_calls)
                outcomes.assert_not_called()


if __name__ == '__main__':
    unittest.main()
