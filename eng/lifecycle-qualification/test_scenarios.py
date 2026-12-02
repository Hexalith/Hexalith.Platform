"""Resource-free checks of the scenario driver's summary extraction and row verdicts."""
import copy
import io
import json
import os
import signal
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scenarios  # noqa: E402

OWNER, ATTACHED, PEER, ENVIRONMENT = 'a' * 32, 'b' * 32, 'c' * 32, 'e' * 32
TERMINALS = {'passed': 'tests-completed', 'failed': 'test-failure', 'cancelled': 'run-cancelled', 'withdrawn': 'hold-expired'}


def document(outcome='passed', cause=None, run_id=OWNER, role='owner', retention='not-retained', cleanup='complete',
             leftovers=(), actual=181.25, override='not-overridden', recorded='2026-11-18T10:00:00.0000000Z'):
    """A sample hexalith.test-result.v1 document with the fields 6.3.0 publishes."""
    return {
        'schema': 'hexalith.test-result.v1', 'policyId': 'hexalith.platform.candidate-and-attachment-policy.v1',
        'bindings': {
            'run': {'runId': run_id, 'role': role, 'ownerRunId': OWNER, 'environmentId': ENVIRONMENT, 'attemptId': 'f' * 32,
                    'attemptSequence': 1},
            'tool': {'state': 'populated', 'name': 'hexalith-module', 'version': '6.3.0', 'contentIdentity': 'sha256:' + '1' * 64},
            'deadlines': {'startup': {'state': 'populated', 'origin': 'environment-requested', 'effectiveSeconds': 600,
                                      'actualDurationSeconds': actual, 'override': {'state': override},
                                      'originAt': '2026-11-18T09:50:00Z', 'expiresAt': '2026-11-18T10:00:00Z'}},
            'environment': {'executionContext': {'kind': 'local'}, 'mode': 'package'},
            'attachments': {'state': 'populated', 'holds': []}},
        'terminal': {'outcome': outcome, 'cause': cause or TERMINALS[outcome], 'recordedAt': recorded, 'diagnosticIds': ['lifecycle']},
        'retention': {'state': 'populated', 'disposition': retention, 'failureRunIds': [], 'retainedResourceIds': []},
        'cleanup': {'state': 'populated', 'disposition': cleanup, 'observedAt': '2026-11-18T10:00:30Z',
                    'leftoverResourceIds': list(leftovers), 'ownedResourceIds': ['resource:redis'], 'failures': []},
        'diagnostics': [{'id': 'lifecycle', 'reference': 'lifecycle-0.json'}]}


def run(doc, exit_code=0, retention_at_exit=None, containers_at_exit=0, final=None, rules=(), run_id=OWNER, down_exit_code=0):
    first = scenarios.extract(doc)
    return {'runId': run_id, 'environmentId': ENVIRONMENT, 'exitCode': exit_code, 'downExitCode': down_exit_code,
            'ruleIds': list(rules), 'first': first, 'final': scenarios.extract(final or doc),
            'listedAtExit': {'retention': retention_at_exit} if retention_at_exit else None,
            'containersAtExit': containers_at_exit, 'containersAfter': 0, 'listedAfter': False}


def row(scenario, runs, facts=None):
    return {'scenario': scenario, 'runs': [scenarios.summarize(role, value) for role, value in runs.items()],
            'facts': facts or {}, 'foreign': {'unchanged': True, 'containers': 5, 'listEntries': 28}}


def passing_rows():
    retained = document('failed', retention='failure-retained', cleanup='not-requested')
    released = document('failed', retention='released')
    timeout = document('failed', 'startup-timeout', retention='failure-retained', cleanup='not-requested', actual=600.4)
    timed_out = document('failed', 'startup-timeout', retention='released', actual=600.4)
    attached_failed = document('failed', run_id=ATTACHED, role='attached')
    return {
        'success': row('success', {'owner': run(document())}),
        'failure': row('failure', {'owner': run(retained, 4, 'failure-retained', 6, released)}),
        'startup-timeout': row('startup-timeout', {'owner': run(timeout, 3, 'failure-retained', 4, timed_out, ['HXR021'])},
                               {'startupFailureRecorded': True, 'unreadyResources': ['parties']}),
        'cancellation': row('cancellation', {'owner': run(document('cancelled'), 130)}),
        'collision': row('collision', {'owner': run(document()), 'peer': {'exitCode': 3, 'ruleIds': ['HXR031']}},
                         {'namesFirstRun': True, 'firstUnaffected': True}),
        'owner-finish-hold': row('owner-finish-hold', {'owner': run(document())},
                                 {'holdAdmitted': True, 'passedWhileHeld': True, 'cleanupPending': True,
                                  'refusal': ['HXR035', 'owner-passed'], 'refusalExitCode': 3, 'holdEnded': True}),
        'owner-cancel-attached': row('owner-cancel-attached',
                                     {'owner': run(document('cancelled'), 130), 'attached': run(document('withdrawn', 'owner-cancelled', ATTACHED, 'attached'), 130, run_id=ATTACHED)},
                                     {'attachedEnd': ['withdrawn', 'owner-cancelled'], 'withdrawnBeforeTeardown': True}),
        'attached-failure-expiry': row('attached-failure-expiry',
                                       {'owner': run(document(retention='failure-retained', cleanup='not-requested'), 0, 'failure-retained', 6, document(retention='released')),
                                        'attached': run(attached_failed, 4, run_id=ATTACHED),
                                        'expiring': run(document('withdrawn', run_id=PEER, role='attached'), 130, run_id=PEER)},
                                       {'retainedAfterAttachedFailure': True, 'ownerUntouched': True, 'expiryEnd': ['withdrawn', 'expired'],
                                        'expiryUnchanged': True, 'retryRefused': True, 'retryReasons': ['attachment-expired']}),
        'failure-then-cancellation': row('failure-then-cancellation',
                                         {'owner': run(document('cancelled', retention='failure-retained', cleanup='not-requested'), 130, 'failure-retained', 6,
                                                       document('cancelled', retention='released')),
                                          'attached': run(attached_failed, 4, run_id=ATTACHED)},
                                         {'attachmentUnchanged': True, 'retentionUnchanged': True, 'secondEndFirstOutcome': True}),
    }


class ManifestSuitesTests(unittest.TestCase):
    def manifest(self, tests):
        return {'schema': 'hexalith.module-manifest.v2', 'modules': [{'tests': tests}]}

    def test_resolves_renamed_and_legacy_attached_suite_paths_in_profile_order(self):
        renamed = self.manifest([
            {'name': 'attached-lifecycle-package',
             'entry': 'tests/Hexalith.Parties.Platform.AttachedLifecycleTests/Hexalith.Parties.Platform.AttachedLifecycleQualification.Tests.csproj'},
            {'name': 'platform-package', 'entry': 'tests/Other/Other.csproj'},
            {'name': 'lifecycle-package',
             'entry': 'tests/Hexalith.Parties.Platform.LifecycleTests/Hexalith.Parties.Platform.LifecycleTests.csproj'},
        ])
        self.assertEqual(
            scenarios.manifest_suites(renamed),
            ('tests/Hexalith.Parties.Platform.LifecycleTests/Hexalith.Parties.Platform.LifecycleTests.csproj',
             'tests/Hexalith.Parties.Platform.AttachedLifecycleTests/Hexalith.Parties.Platform.AttachedLifecycleQualification.Tests.csproj'),
        )
        legacy = self.manifest([
            {'name': 'lifecycle-package', 'entry': 'tests/Owner/Owner.csproj'},
            {'name': 'attached-lifecycle-package', 'entry': 'tests/Attached/Attached.csproj'},
        ])
        self.assertEqual(scenarios.manifest_suites(legacy), ('tests/Owner/Owner.csproj', 'tests/Attached/Attached.csproj'))

    def test_rejects_missing_blank_duplicate_or_unsafe_suite_entries(self):
        cases = (
            (None, 'missing or invalid'),
            (self.manifest([{'name': 'lifecycle-package', 'entry': 'tests/Owner.csproj'}]), 'missing test profiles: attached-lifecycle-package'),
            (self.manifest([{'name': 'lifecycle-package', 'entry': ''},
                            {'name': 'attached-lifecycle-package', 'entry': 'tests/Attached.csproj'}]), 'has no entry path'),
            (self.manifest([{'name': 'lifecycle-package', 'entry': '/etc/passwd'},
                            {'name': 'attached-lifecycle-package', 'entry': 'tests/Attached.csproj'}]), 'invalid relative entry path'),
            (self.manifest([{'name': 'lifecycle-package', 'entry': '../escape.csproj'},
                            {'name': 'attached-lifecycle-package', 'entry': 'tests/Attached.csproj'}]), 'invalid relative entry path'),
            (self.manifest([{'name': 'lifecycle-package', 'entry': 'tests/A.csproj'},
                            {'name': 'lifecycle-package', 'entry': 'tests/B.csproj'},
                            {'name': 'attached-lifecycle-package', 'entry': 'tests/C.csproj'}]), 'duplicate test profile'),
        )
        for doc, pattern in cases:
            with self.subTest(pattern=pattern), self.assertRaisesRegex(ValueError, pattern):
                scenarios.manifest_suites(doc)

    def test_prepare_builds_suites_declared_in_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            checkout, work = root / 'parties', root / 'work'
            work.mkdir()
            manifest_path = checkout / scenarios.MANIFEST
            manifest_path.parent.mkdir(parents=True)
            manifest_path.write_text(json.dumps(self.manifest([
                {'name': 'lifecycle-package', 'entry': 'tests/Owner/Owner.csproj'},
                {'name': 'attached-lifecycle-package', 'entry': 'tests/Attached/AttachedQualification.Tests.csproj'},
            ])))
            driver = scenarios.Driver(checkout, work)
            with (patch.object(driver, 'tool', return_value=(0, {'buildPreparation': {'environment': {'X': '1'}, 'mappingHash': 'h'}})),
                  patch.object(scenarios.subprocess, 'run', return_value=SimpleNamespace(returncode=0)) as run_cmd):
                self.assertEqual(driver.prepare(), 'h')
            built = [call.args[0][2] for call in run_cmd.call_args_list]
            self.assertEqual(built, ['tests/Owner/Owner.csproj', 'tests/Attached/AttachedQualification.Tests.csproj'])
            for call in run_cmd.call_args_list:
                self.assertEqual(call.kwargs['env']['X'], '1')
                self.assertIn('-c', call.args[0])
                self.assertIn('Release', call.args[0])
                self.assertIn('-p:UseHexalithProjectReferences=false', call.args[0])
                self.assertIn('-p:UseNuGetDeps=true', call.args[0])

            # Nonzero prepare-build exit raises SystemExit with rule ids
            with (patch.object(driver, 'tool', return_value=(3, {'outcome': {'ruleId': 'HXP020'}})),
                  self.assertRaisesRegex(SystemExit, 'prepare-build refused: HXP020')):
                driver.prepare()

            # Nonzero dotnet build exit raises SystemExit naming compiler error codes
            def fail_build(cmd, **kwargs):
                kwargs['stdout'].write('Foo.cs(1,1): error CS1061: missing member\n')
                return SimpleNamespace(returncode=1)

            with (patch.object(driver, 'tool', return_value=(0, {'buildPreparation': {'environment': {'X': '1'}, 'mappingHash': 'h'}})),
                  patch.object(scenarios.subprocess, 'run', side_effect=fail_build),
                  self.assertRaisesRegex(SystemExit, r'Owner does not build in package mode \(CS1061\)')):
                driver.prepare()


class ExtractTests(unittest.TestCase):
    def test_projects_only_bounded_public_fields(self):
        value = scenarios.extract(document('failed', 'startup-timeout', retention='failure-retained', leftovers=['resource:redis']))
        self.assertEqual(value['runId'], OWNER)
        self.assertEqual(value['environmentId'], ENVIRONMENT)
        self.assertEqual((value['toolVersion'], value['toolContentIdentity']), ('6.3.0', 'sha256:' + '1' * 64))
        self.assertEqual((value['outcome'], value['cause']), ('failed', 'startup-timeout'))
        self.assertEqual(value['startup'], {'effectiveSeconds': 600, 'actualDurationSeconds': 181.25, 'override': 'not-overridden'})
        self.assertEqual((value['retention'], value['cleanup'], value['leftovers']), ('failure-retained', 'complete', ['resource:redis']))
        self.assertEqual(value['diagnosticIds'], ['lifecycle'])
        self.assertNotIn('diagnostics', value)

    def test_unpopulated_or_missing_documents(self):
        self.assertIsNone(scenarios.extract(None))
        sparse = scenarios.extract({'terminal': {'outcome': 'failed'}})
        self.assertEqual(sparse['startup'], {'effectiveSeconds': None, 'actualDurationSeconds': None, 'override': None})
        self.assertEqual(sparse['leftovers'], [])

    def test_hold_view_and_command_output(self):
        attachment = {'attachedRunId': ATTACHED, 'originalAttachmentRequestId': PEER, 'requestedHoldSeconds': 45,
                      'effectiveHoldSeconds': 45, 'acceptedAtUtc': 'x', 'expiresAtUtc': 'y', 'endedAtUtc': 'y',
                      'endReason': 'expired', 'outcome': 'withdrawn', 'execution': {'profile': 'attached-lifecycle-package'},
                      'termination': {'ownedWork': []}}
        view = scenarios.hold_view(attachment)
        self.assertEqual(view['kind'], 'attached-suite')
        self.assertNotIn('termination', view)
        self.assertEqual(scenarios.hold_view({**attachment, 'execution': None})['kind'], 'hold-only')
        output = scenarios.last_json('noise\n' + json.dumps({'outcome': {'ruleId': 'HXR035'}, 'diagnostics': [
            {'ruleId': 'HXR035', 'field': 'owner-passed', 'message': '/home/someone/x'}]}))
        self.assertEqual(scenarios.rule_ids(output), ['HXR035'])
        self.assertEqual(scenarios.reasons(output), ['owner-passed'])
        self.assertEqual(scenarios.last_json(''), {})

    def test_first_outcome_stability_compares_terminal_fields(self):
        stable = scenarios.summarize('owner', run(document('failed'), final=document('failed', retention='released')))
        self.assertTrue(stable['firstOutcomeStable'])
        moved = scenarios.summarize('owner', run(document('failed'), final=document('failed', recorded='2026-11-18T10:05:00Z')))
        self.assertFalse(moved['firstOutcomeStable'])

    def test_startup_failure_facts_accepts_startup_failure_or_runner_summary_report(self):
        failure = {'ruleId': 'HXR021', 'resource': 'parties',
                   'unreadyResources': [{'name': 'parties', 'state': 'Unhealthy'}, {'name': 'redis', 'state': 'Healthy'}]}
        self.assertEqual(scenarios.startup_failure_facts(failure, None),
                         {'startupFailureRecorded': True, 'failingResource': 'parties', 'unreadyResources': ['parties']})
        report = {'schema': 'hexalith.g4-startup-report.v1', 'ruleId': 'HXR021',
                  'resources': [{'name': 'redis', 'state': 'Healthy'}, {'name': 'eventstore', 'state': 'Unhealthy'},
                                {'name': 'parties', 'state': 'Unhealthy'}]}
        self.assertEqual(scenarios.startup_failure_facts(None, report),
                         {'startupFailureRecorded': True, 'failingResource': 'eventstore', 'unreadyResources': ['eventstore', 'parties']})
        self.assertEqual(scenarios.startup_failure_facts(None, {'schema': 'hexalith.g4-startup-report.v1', 'ruleId': 'HXR021',
                                                                'resources': [{'name': 'redis', 'state': 'Healthy'}]}),
                         {'startupFailureRecorded': False, 'failingResource': None, 'unreadyResources': None})
        self.assertEqual(scenarios.startup_failure_facts(None, None),
                         {'startupFailureRecorded': False, 'failingResource': None, 'unreadyResources': None})


class VerdictTests(unittest.TestCase):
    def test_every_scenario_has_checks_and_its_passing_sample_passes(self):
        rows = passing_rows()
        self.assertEqual(set(rows), set(scenarios.SCENARIOS))
        self.assertEqual(set(scenarios.CHECKS), set(scenarios.SCENARIOS))
        for name, value in rows.items():
            with self.subTest(name):
                self.assertEqual(scenarios.verdict(name, value, '6.3.0'), [])

    def mutate(self, name, change):
        value = copy.deepcopy(passing_rows()[name])
        change(value)
        return scenarios.verdict(name, value, '6.3.0')

    def owner(self, value):
        return scenarios._run(value, 'owner')

    def test_wrong_outcomes_and_exit_codes_fail(self):
        self.assertEqual(self.mutate('success', lambda r: self.owner(r).update(outcome='failed', cause='test-failure')),
                         ['passed', 'tests-completed'])
        self.assertEqual(self.mutate('failure', lambda r: self.owner(r).update(exitCode=3)), ['exit-4'])
        self.assertEqual(self.mutate('cancellation', lambda r: self.owner(r).update(exitCode=4, outcome='failed')),
                         ['exit-130', 'cancelled'])

    def test_leftovers_and_listing_fail_cleanup(self):
        self.assertEqual(self.mutate('success', lambda r: self.owner(r).update(leftovers=['resource:redis'])), ['clean'])
        self.assertEqual(self.mutate('success', lambda r: self.owner(r).update(listedAfter=True)), ['clean'])
        self.assertEqual(self.mutate('cancellation', lambda r: self.owner(r).update(containersAtExit=2)), ['no-leftovers-at-exit'])
        self.assertEqual(self.mutate('failure', lambda r: self.owner(r).update(retentionAtExit='not-retained')), ['failure-retained'])

    def test_startup_deadline_requires_the_untouched_default(self):
        self.assertEqual(self.mutate('startup-timeout', lambda r: self.owner(r)['startup'].update(override='declared')),
                         ['not-overridden'])
        self.assertEqual(self.mutate('startup-timeout', lambda r: self.owner(r)['startup'].update(actualDurationSeconds=420.0)),
                         ['default-600-elapsed'])
        self.assertEqual(self.mutate('startup-timeout', lambda r: self.owner(r)['startup'].update(effectiveSeconds=900)),
                         ['default-600-elapsed'])
        self.assertEqual(self.mutate('startup-timeout', lambda r: self.owner(r).update(firstOutcomeStable=False)),
                         ['first-outcome-stable'])

    def test_attachment_rows_require_their_recorded_facts(self):
        self.assertEqual(self.mutate('owner-finish-hold', lambda r: r['facts'].update(refusal=['HXR035', 'owner-finished'])),
                         ['refused-owner-passed'])
        self.assertEqual(self.mutate('owner-cancel-attached', lambda r: r['facts'].update(attachedEnd=['cancelled', 'terminal-outcome'])),
                         ['attached-withdrawn'])
        self.assertEqual(self.mutate('attached-failure-expiry', lambda r: scenarios._run(r, 'expiring').update(cause='owner-cancelled')),
                         ['hold-expired'])
        self.assertEqual(self.mutate('collision', lambda r: scenarios._run(r, 'peer').update(ruleIds=['HXR021'])), ['refused-HXR031'])
        self.assertEqual(self.mutate('failure-then-cancellation', lambda r: r['facts'].update(secondEndFirstOutcome=False)),
                         ['second-end-first-outcome'])

    def test_foreign_change_tool_version_and_driver_error_fail(self):
        self.assertEqual(self.mutate('success', lambda r: r['foreign'].update(unchanged=False)), ['foreign-unchanged'])
        self.assertEqual(self.mutate('success', lambda r: self.owner(r).update(toolVersion='6.2.0')), ['tool-version'])
        self.assertEqual(self.mutate('success', lambda r: r.update(error='owner execution: process exited first')),
                         ['driver:owner execution: process exited first'])


class RenderTests(unittest.TestCase):
    def test_readme_links_ci_runs_states_deferral_and_has_no_paths(self):
        rows = list(passing_rows().values())
        for value in rows:
            value.update(verdict='passed', failedChecks=[])
        text = scenarios.render({'tool': {'version': '6.3.0', 'contentIdentity': 'sha256:' + '1' * 64},
                                 'source': {'revision': '8' * 40, 'buildsRevision': '7' * 40}, 'rows': rows})
        for url in scenarios.CI_RUNS:
            self.assertIn(url, text)
        self.assertIn('Story 2.14 and CiCd story 21', text)
        self.assertEqual(text.count('| passed |'), 9)
        self.assertNotIn('/home/', text)
        self.assertNotIn('/tmp/', text)


class CampaignTests(unittest.TestCase):
    def test_product_refusal_skips_all_remaining_rows(self):
        source = {'revision': 'a' * 40, 'buildsRevision': 'b' * 40}
        tool = {'version': '6.4.4'}
        with (tempfile.TemporaryDirectory() as directory,
              patch.object(scenarios, 'Driver') as driver_type,
              patch.object(scenarios.signal, 'signal'),
              redirect_stdout(io.StringIO())):
            driver = driver_type.return_value
            driver.preflight.return_value = source, tool
            driver.prepare.return_value = 'c' * 64
            driver.row.return_value = {'scenario': 'success', 'verdict': 'failed', 'refusal': True,
                                       'failedChecks': ['driver:HXP020'], 'runs': []}
            driver.residue.return_value = {'listedIssuedRuns': [], 'issuedContainers': 0}
            root = Path(directory)
            evidence = root / 'evidence'

            result = scenarios.main(['--checkout', str(root / 'parties'), '--evidence', str(evidence)])
            summary = json.loads((evidence / 'summary.json').read_text())

        self.assertEqual(result, 1)
        driver.row.assert_called_once_with('success', source['revision'], tool['version'])
        driver.release.assert_called_once()
        self.assertEqual([row['scenario'] for row in summary['rows']], list(scenarios.SCENARIOS))
        self.assertEqual([row['verdict'] for row in summary['rows']], ['failed'] + ['not-run'] * 8)

    def test_attached_exit_before_readiness_records_diagnostics_and_stops_campaign(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            controls = root / 'controls'
            owner_ready = controls / OWNER / 'execution-ready.json'
            owner_ready.parent.mkdir(parents=True)
            owner_ready.touch()
            output = root / 'attached.json'
            output.write_text(json.dumps({'diagnostics': [{'ruleId': 'HXT006'}]}) + '\n')
            driver = scenarios.Driver(root / 'parties', root / 'work')
            owner = {'label': 'owner', 'runId': OWNER, 'proc': SimpleNamespace(poll=lambda: None)}
            attached = {'label': 'attached', 'runId': ATTACHED, 'stdout': output,
                        'proc': SimpleNamespace(poll=lambda: 4, wait=lambda _: 4)}
            snapshot = {'containers': [], 'list': []}

            def admit_attached(*_):
                driver.current['attached'] = attached
                return attached

            def observe_result(run_id):
                release.assert_called_once()
                self.assertEqual(run_id, ATTACHED)
                return scenarios.extract(document('failed', run_id=ATTACHED, role='attached'))

            with (patch.object(scenarios, 'Driver', return_value=driver),
                  patch.object(scenarios, 'CONTROLS', controls),
                  patch.object(scenarios.signal, 'signal'),
                  patch.object(driver, 'preflight', return_value=(
                      {'revision': 'a' * 40, 'buildsRevision': 'b' * 40}, {'version': '6.3.0'})),
                  patch.object(driver, 'owner', return_value=owner),
                  patch.object(driver, 'attached', side_effect=admit_attached) as admit,
                  patch.object(driver, 'foreign', return_value=snapshot),
                  patch.object(driver, 'release') as release,
                  patch.object(driver, 'residue', return_value={'listedIssuedRuns': [], 'issuedContainers': 0}),
                  patch.object(driver, 'result', side_effect=observe_result),
                  redirect_stdout(io.StringIO())):
                evidence = root / 'evidence'
                result = scenarios.main(['--checkout', str(driver.checkout), '--evidence', str(evidence),
                                         '--scenario', 'owner-cancel-attached', '--scenario', 'attached-failure-expiry',
                                         '--skip-prepare'])
                summary = json.loads((evidence / 'summary.json').read_text())

        self.assertEqual(result, 1)
        admit.assert_called_once()
        self.assertEqual(release.call_count, 2)
        self.assertEqual([row['verdict'] for row in summary['rows']], ['failed', 'not-run'])
        row = summary['rows'][0]
        self.assertEqual(row['failedChecks'], ['driver:attached refused before execution: HXT006'])
        self.assertEqual(row['runs'][0]['exitCode'], 4)
        self.assertEqual(row['runs'][0]['ruleIds'], ['HXT006'])
        self.assertEqual(row['runs'][0]['diagnosticIds'], ['lifecycle'])
        self.assertTrue(row['foreign']['unchanged'])

    def test_attached_readiness_timeout_and_failure_after_readiness_are_not_refusals(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            driver = scenarios.Driver(root / 'parties', root / 'work')
            run = {'label': 'attached', 'runId': ATTACHED, 'proc': SimpleNamespace(poll=lambda: None)}
            with patch.object(scenarios, 'CONTROLS', root):
                with self.assertRaisesRegex(scenarios.Failure, 'attached execution: timed out') as error:
                    driver.ready(run, seconds=0)
                self.assertIs(type(error.exception), scenarios.Failure)

                ready = root / ATTACHED / 'execution-ready.json'
                ready.parent.mkdir()
                ready.touch()
                run['proc'] = SimpleNamespace(poll=lambda: 4)
                driver.ready(run)
                self.assertTrue(run['executing'])

    def test_unknown_final_inventory_fails_campaign_even_with_passing_rows(self):
        with (tempfile.TemporaryDirectory() as directory,
              patch.object(scenarios, 'Driver') as driver_type,
              patch.object(scenarios.signal, 'signal'),
              redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO())):
            driver = driver_type.return_value
            driver.preflight.return_value = {'revision': 'a' * 40, 'buildsRevision': 'b' * 40}, {'version': '6.4.4'}
            driver.row.return_value = dict(passing_rows()['success'], verdict='passed', failedChecks=[])
            driver.residue.side_effect = scenarios.InventoryFailure('Runner inventory failed (HXR024)')
            root = Path(directory)
            evidence = root / 'evidence'

            result = scenarios.main(['--checkout', str(root / 'parties'), '--evidence', str(evidence),
                                     '--scenario', 'success', '--skip-prepare'])
            summary = json.loads((evidence / 'summary.json').read_text())
            readme = (evidence / 'README.md').read_text()

        self.assertEqual(result, 1)
        driver.release.assert_called_once()
        self.assertEqual(summary['passed'], 1)
        self.assertEqual(summary['residue'], {'listedIssuedRuns': None, 'issuedContainers': None,
                                             'error': 'Runner inventory failed (HXR024)'})
        self.assertIn('Final cleanup inventory unavailable. Runner inventory failed (HXR024).', readme)


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.driver = scenarios.Driver(Path('.'), Path('.'))

    def test_docker_failure_and_incomplete_runner_listing_are_rejected(self):
        with patch.object(scenarios.subprocess, 'run', side_effect=subprocess.CalledProcessError(1, ['docker', 'ps'])) as command:
            with self.assertRaisesRegex(scenarios.InventoryFailure, 'Docker inventory failed'):
                self.driver.containers(OWNER)
            self.assertTrue(command.call_args.kwargs['check'])

        for code, output, detail in ((3, {'environments': [], 'outcome': {'ruleId': 'HXR024'}}, 'HXR024'),
                                     (0, {}, 'JSON is invalid')):
            with self.subTest(code=code), patch.object(self.driver, 'tool', return_value=(code, output)):
                with self.assertRaisesRegex(scenarios.InventoryFailure, detail):
                    self.driver.listing()
        with patch.object(self.driver, 'tool', return_value=(0, {'environments': []})):
            self.assertEqual(self.driver.listing(), [])

    def test_missing_snapshot_fails_the_row_and_preserves_cleanup(self):
        snapshot = {'containers': [], 'list': []}
        failure = scenarios.InventoryFailure('Docker inventory failed')
        for snapshots, calls in (([failure, snapshot], 0), ([snapshot, failure], 1)):
            with (self.subTest(snapshot=snapshots),
                  patch.object(self.driver, 'foreign', side_effect=snapshots),
                  patch.object(self.driver, 'success', return_value={}) as run,
                  patch.object(self.driver, 'release') as release):
                row = self.driver.row('success', 'a' * 40, '6.4.4')

                self.assertEqual(row['verdict'], 'failed')
                self.assertEqual(row['failedChecks'], ['driver:Docker inventory failed'])
                self.assertIsNone(row['foreign']['unchanged'])
                self.assertEqual(run.call_count, calls)
                release.assert_called_once()


class OwnershipTests(unittest.TestCase):
    def test_discovery_requires_the_launched_process_to_own_the_run(self):
        with tempfile.TemporaryDirectory() as directory:
            state_dir = Path(directory)
            diagnostics = state_dir / 'diagnostics'
            driver = scenarios.Driver(state_dir, state_dir)
            driver.manifest_hash = 'a' * 64
            for run_id in (OWNER, PEER):
                state = {'runId': run_id, 'manifestHash': driver.manifest_hash, 'executionContext': {'kind': 'local'}}
                (state_dir / f'{run_id}.json').write_text(json.dumps(state))
            owner_dir = diagnostics / OWNER
            owner_dir.mkdir(parents=True)
            proc = SimpleNamespace(pid=os.getpid(), poll=lambda: None)

            with patch.object(scenarios, 'STATE', state_dir), patch.object(scenarios, 'DIAGNOSTICS', diagnostics):
                self.assertIsNone(driver.discover(proc, set()))
                with (owner_dir / 'provisioning.lock').open('w'):
                    self.assertEqual(driver.discover(proc, set())['runId'], OWNER)
                    self.assertIsNone(driver.discover(proc, {OWNER}))

    def test_final_release_retries_an_unsuccessful_down(self):
        driver = scenarios.Driver(Path('.'), Path('.'))
        driver.bind({}, OWNER, ENVIRONMENT)
        with patch.object(driver, 'tool', side_effect=[(3, {}), (0, {})]) as tool:
            driver._release()
            self.assertNotIn(OWNER, driver.downed)
            driver._release()
            driver._release()

        self.assertIn(OWNER, driver.downed)
        self.assertEqual(tool.call_count, 2)

    def test_terminal_output_only_binds_new_run_ids(self):
        driver = scenarios.Driver(Path('.'), Path('.'))
        driver.bind({}, OWNER, ENVIRONMENT)
        peer = {'knownStates': {ATTACHED}}
        with patch.object(scenarios, 'read_json', return_value=None) as read_state:
            for run_id in (OWNER, ATTACHED, '../unexpected'):
                driver.bind_reported_owner(peer, {'runId': run_id})
            self.assertNotIn('runId', peer)
            read_state.assert_not_called()
            driver.bind_reported_owner(peer, {'runId': PEER})

        self.assertEqual(peer['runId'], PEER)
        self.assertEqual(driver.owners, [OWNER, PEER])


class HardeningAndEvidenceTests(unittest.TestCase):
    def test_committed_evidence_summary_passes_tightened_verdict(self):
        evidence_path = (Path(__file__).resolve().parents[2]
                         / '_bmad-output/implementation-artifacts/evidence/2-10/local-6-10-0-20261201/summary.json')
        summary = json.loads(evidence_path.read_text())
        self.assertEqual((summary['passed'], summary['total']), (9, 9))
        self.assertEqual(summary['residue'], {'listedIssuedRuns': [], 'issuedContainers': 0})
        version = summary['tool']['version']
        for item in summary['rows']:
            with self.subTest(item['scenario']):
                self.assertEqual(scenarios.verdict(item['scenario'], item, version), [])

    def test_tightened_checks_summarize_and_verdict(self):
        rows = passing_rows()
        # Non-retained rows check containersAtExit == 0
        for name in ('success', 'collision', 'owner-finish-hold', 'owner-cancel-attached'):
            sample = copy.deepcopy(rows[name])
            scenarios._run(sample, 'owner')['containersAtExit'] = 1
            with self.subTest(non_retained=name):
                self.assertIn('no-leftovers-at-exit', scenarios.verdict(name, sample, '6.3.0'))

        # startup-timeout checks exitCode == 3 and outcome == 'failed'
        st = copy.deepcopy(rows['startup-timeout'])
        scenarios._run(st, 'owner').update(exitCode=4, outcome='cancelled')
        self.assertEqual(scenarios.verdict('startup-timeout', st, '6.3.0'), ['exit-3', 'failed'])

        # collision checks peer exitCode == 3, peer containersAtExit == 0, and _clean('peer') when peer issued a run
        col = copy.deepcopy(rows['collision'])
        scenarios._run(col, 'peer').update(exitCode=4, runId=PEER, environmentId=ENVIRONMENT, attemptId='f' * 32,
                                           diagnosticIds=['lifecycle'], startup={'override': 'not-overridden'},
                                           toolVersion='6.3.0', toolContentIdentity='sha256:' + '1' * 64,
                                           downExitCode=0, containersAtExit=1, cleanup='pending',
                                           leftovers=[], containersAfter=1, listedAfter=False)
        failed = scenarios.verdict('collision', col, '6.3.0')
        self.assertIn('peer-exit-3', failed)
        self.assertIn('peer-no-leftovers-at-exit', failed)
        self.assertIn('peer-clean', failed)

        # owner-finish-hold accepts superset refusal and rejects exit code 0 or explicit None
        ofh = copy.deepcopy(rows['owner-finish-hold'])
        ofh['facts'].update(refusal=['HXR035', 'owner-passed', 'extra'], refusalExitCode=3)
        self.assertEqual(scenarios.verdict('owner-finish-hold', ofh, '6.3.0'), [])
        for bad_code in (0, None, True):
            ofh['facts']['refusalExitCode'] = bad_code
            self.assertEqual(scenarios.verdict('owner-finish-hold', ofh, '6.3.0'), ['refused-owner-passed'])

        # owner-cancel-attached checks attached outcome/cause/exitCode
        oca = copy.deepcopy(rows['owner-cancel-attached'])
        scenarios._run(oca, 'attached').update(outcome='failed', cause='test-failure', exitCode=4)
        self.assertEqual(scenarios.verdict('owner-cancel-attached', oca, '6.3.0'),
                         ['attached-outcome', 'attached-cause', 'attached-exit-130'])

        # attached-failure-expiry checks owner/attached/expiring fields, retryReasons, and non-None expiresAtUtc
        afe = copy.deepcopy(rows['attached-failure-expiry'])
        scenarios._run(afe, 'owner').update(exitCode=4, outcome='failed', cause='test-failure',
                                            retentionAtExit='not-retained', containersAtExit=0, retention='failure-retained',
                                            firstOutcomeStable=False)
        scenarios._run(afe, 'attached').update(exitCode=3, cause='startup-failure')
        scenarios._run(afe, 'expiring').update(exitCode=4, outcome='failed')
        afe['facts']['hold'] = {'expiresAtUtc': None}
        afe['facts']['retryReasons'] = ['other']
        afe_failed = scenarios.verdict('attached-failure-expiry', afe, '6.3.0')
        for expected in ('owner-exit-0', 'owner-passed', 'owner-tests-completed', 'owner-failure-retained',
                         'resources-retained', 'released-after-down', 'first-outcome-stable',
                         'attached-exit-4', 'attached-test-failure', 'expiring-exit-130', 'expiring-withdrawn',
                         'expiry-unchanged', 'retry-expired-reason'):
            self.assertIn(expected, afe_failed)

        # failure-then-cancellation checks owner/attached fields
        ftc = copy.deepcopy(rows['failure-then-cancellation'])
        scenarios._run(ftc, 'owner').update(exitCode=4, cause='test-failure', retentionAtExit='not-retained',
                                            containersAtExit=0, retention='failure-retained', firstOutcomeStable=False)
        scenarios._run(ftc, 'attached').update(exitCode=3, cause='startup-failure')
        ftc_failed = scenarios.verdict('failure-then-cancellation', ftc, '6.3.0')
        for expected in ('attached-exit-4', 'attached-test-failure', 'owner-exit-130', 'owner-run-cancelled',
                         'owner-failure-retained', 'resources-retained', 'released-after-down', 'first-outcome-stable'):
            self.assertIn(expected, ftc_failed)

        # _clean rejects nonzero and explicit None downExitCode; summarize preserves explicit final=None
        for bad_down_code in (3, None):
            bad_down = copy.deepcopy(rows['success'])
            scenarios._run(bad_down, 'owner')['downExitCode'] = bad_down_code
            self.assertEqual(scenarios.verdict('success', bad_down, '6.3.0'), ['clean'])

        missing_final = scenarios.summarize('owner', {**run(document()), 'final': None, 'downExitCode': 2})
        self.assertEqual(missing_final['downExitCode'], 2)
        self.assertIsNone(missing_final['cleanup'])
        self.assertFalse(missing_final['firstOutcomeStable'])

        empty_terminal = scenarios.summarize('owner', {'runId': OWNER, 'first': {'outcome': None, 'cause': None, 'recordedAt': None}})
        self.assertFalse(empty_terminal['firstOutcomeStable'])

        # verdict rejects None toolVersion, missing/conflicting toolContentIdentity, and missing env/attempt/diag/override
        missing_ver = copy.deepcopy(rows['success'])
        scenarios._run(missing_ver, 'owner').update(toolVersion=None, toolContentIdentity=None,
                                                    environmentId=None, attemptId='', diagnosticIds=[],
                                                    startup={'override': 'declared'})
        self.assertEqual(scenarios.verdict('success', missing_ver, '6.3.0'),
                         ['tool-version', 'tool-content-identity', 'environment-id', 'attempt-id',
                          'diagnostic-ids', 'not-overridden'])

        conflict_cid = copy.deepcopy(rows['owner-cancel-attached'])
        scenarios._run(conflict_cid, 'attached')['toolContentIdentity'] = 'sha256:' + '2' * 64
        self.assertEqual(scenarios.verdict('owner-cancel-attached', conflict_cid, '6.3.0'), ['tool-content-identity'])

    def test_real_foreign_and_residue(self):
        driver = scenarios.Driver(Path('.'), Path('.'))
        driver.bind({}, OWNER, ENVIRONMENT)
        driver.bind({}, ATTACHED, ENVIRONMENT, owner=False)
        docker_rows = [f'c-owned\trunning\t{OWNER}', 'c-foreign-1\trunning\tother', 'c-foreign-2\texited\t']
        list_rows = [{'ownerRunId': OWNER, 'retention': 'released', 'cleanup': 'complete'},
                     {'ownerRunId': PEER, 'retention': None, 'cleanup': 'pending',
                      'attachedRunIds': [ATTACHED], 'failureRunIds': []}]
        with (patch.object(driver, 'docker_inventory', return_value=docker_rows),
              patch.object(driver, 'listing', return_value=list_rows)):
            snapshot = driver.foreign()
        self.assertEqual(snapshot, {'containers': [('c-foreign-1', 'running'), ('c-foreign-2', 'exited')],
                                    'list': [(PEER, '', 'pending', (ATTACHED,), ())]})

        # Container state change or foreign attachment mutation changes snapshot
        docker_stopped = [f'c-owned\trunning\t{OWNER}', 'c-foreign-1\texited\tother', 'c-foreign-2\texited\t']
        with (patch.object(driver, 'docker_inventory', return_value=docker_stopped),
              patch.object(driver, 'listing', return_value=list_rows)):
            self.assertNotEqual(driver.foreign(), snapshot)

        with (patch.object(driver, 'listing', return_value=list_rows),
              patch.object(driver, 'containers', side_effect=lambda rid: ['c-owned'] if rid == OWNER else [])):
            self.assertEqual(driver.residue(), {'listedIssuedRuns': sorted([OWNER, ATTACHED]), 'issuedContainers': 1})

    def test_release_handles_killpg_wait_stdout_and_down_errors_and_binds_post_exit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            driver = scenarios.Driver(root, root)
            reported_stdout = root / 'owner.json'
            reported_stdout.write_text(json.dumps({'runId': OWNER}) + '\n', encoding='utf-8')
            missing_stdout = root / 'missing.json'
            p1_exited = False

            def p1_wait(timeout):
                if timeout == 180:
                    raise subprocess.TimeoutExpired('x', timeout)
                raise subprocess.TimeoutExpired('x', timeout)

            p1 = SimpleNamespace(pid=101, poll=lambda: None if not p1_exited else -9, wait=p1_wait)
            p2 = SimpleNamespace(pid=102, poll=lambda: 0 if p2_killed[0] else None, wait=lambda timeout: (p2_killed.__setitem__(0, True), 0)[1])
            p2_killed = [False]
            driver.procs = [p1, p2]
            driver.current = {
                'owner': {'label': 'owner', 'proc': p1, 'stdout': reported_stdout, 'knownStates': set()},
                'peer': {'label': 'peer', 'proc': p2, 'stdout': missing_stdout, 'knownStates': set()},
            }
            driver.bind({}, PEER, ENVIRONMENT)

            kill_calls = []

            def fake_killpg(pid, sig):
                kill_calls.append((pid, sig))
                raise PermissionError if pid == 102 else ProcessLookupError

            down_calls = []

            def fake_tool(*args, **kwargs):
                down_calls.append(args)
                if args[2] == PEER:
                    raise OSError('transient')
                return 0, {}

            discover_calls = [0]

            def fake_discover(proc, known):
                discover_calls[0] += 1
                # Second call (before SIGKILL on p1) discovers newly written state
                return None

            with (patch.object(driver, 'discover', side_effect=fake_discover),
                  patch.object(scenarios.os, 'killpg', side_effect=fake_killpg),
                  patch.object(scenarios, 'read_json', return_value={'environmentId': ENVIRONMENT}),
                  patch.object(driver, 'tool', side_effect=fake_tool)):
                driver._release()

            self.assertEqual(kill_calls, [(101, signal.SIGINT), (102, signal.SIGINT), (101, signal.SIGKILL)])
            # p1 timed out after SIGKILL so remains tracked for retry; p2 exited and was pruned
            self.assertEqual(driver.procs, [p1])
            self.assertGreaterEqual(discover_calls[0], 3)  # Initial discover x2 + pre-SIGKILL discover for p1
            self.assertEqual(driver.current['owner']['runId'], OWNER)
            self.assertEqual([call[2] for call in down_calls], [PEER, OWNER])
            self.assertEqual(driver.downed, {OWNER})

    def test_launch_blocks_signals_in_parent_and_unblocks_in_child(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            driver = scenarios.Driver(root, root)
            driver.dll = root / 'Cli.dll'
            events = []
            fake_proc = SimpleNamespace(pid=42, poll=lambda: None)

            def fake_mask(how, mask):
                events.append(('mask', how, set(mask)))
                return set()

            def fake_popen(*args, **kwargs):
                events.append(('popen', len(driver.procs), callable(kwargs.get('preexec_fn'))))
                return fake_proc

            with (patch.object(scenarios.signal, 'pthread_sigmask', side_effect=fake_mask),
                  patch.object(scenarios.subprocess, 'Popen', side_effect=fake_popen),
                  patch.object(driver, 'states', return_value=set())):
                launched = driver.launch('owner', 'test')

            self.assertIs(launched['proc'], fake_proc)
            self.assertEqual(driver.procs, [fake_proc])
            self.assertEqual(events[0], ('mask', signal.SIG_BLOCK, scenarios._SIGNALS))
            self.assertEqual(events[1], ('popen', 0, True))
            self.assertEqual(events[2], ('mask', signal.SIG_SETMASK, set()))

        # Real subprocess proof: child inherits unblocked SIGINT/SIGTERM/SIGHUP even when parent masks them
        blocked = signal.pthread_sigmask(signal.SIG_BLOCK, scenarios._SIGNALS)
        try:
            probe = subprocess.run(
                [sys.executable, '-c',
                 'import signal; print(sorted(s.name for s in signal.pthread_sigmask(signal.SIG_BLOCK, set())))'],
                capture_output=True, text=True, preexec_fn=lambda: scenarios._unblock_signals(blocked), check=True,
            )
            self.assertEqual(probe.stdout.strip(), '[]')
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, blocked)

    def test_pause_resume_pidfd_ownership_and_starting_guards(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            driver = scenarios.Driver(root, root)
            run_entry = {'label': 'owner', 'runId': OWNER, 'proc': SimpleNamespace(pid=500, poll=lambda: None)}
            sent, closed = [], []

            # pidfd happy path + resume closes fd
            with (patch.object(driver, 'starting', return_value=777),
                  patch.object(driver, 'group', return_value=500),
                  patch.object(scenarios.os, 'pidfd_open', return_value=99, create=True),
                  patch.object(scenarios.signal, 'pidfd_send_signal', side_effect=lambda fd, sig: sent.append((fd, sig)), create=True),
                  patch.object(scenarios.os, 'close', side_effect=closed.append),
                  patch.object(Path, 'read_bytes', return_value=f'HEXALITH_G4_RUN_ID={OWNER}\0'.encode())):
                self.assertEqual(driver.pause(run_entry), 777)
                self.assertEqual(sent, [(99, signal.SIGSTOP)])
                self.assertEqual(closed, [])
                driver.resume()
            self.assertEqual(sent, [(99, signal.SIGSTOP), (99, signal.SIGCONT)])
            self.assertEqual(closed, [99])
            self.assertEqual(driver.paused, [])

            # Ownership mismatch (wrong group or wrong HEXALITH_G4_RUN_ID) sends no SIGSTOP and closes pidfd
            for group_id, env_bytes in ((999, f'HEXALITH_G4_RUN_ID={OWNER}\0'.encode()),
                                        (500, f'HEXALITH_G4_RUN_ID={PEER}\0'.encode())):
                sent.clear()
                closed.clear()
                with (self.subTest(group_id=group_id),
                      patch.object(driver, 'starting', return_value=777),
                      patch.object(driver, 'group', return_value=group_id),
                      patch.object(scenarios.os, 'pidfd_open', return_value=77, create=True),
                      patch.object(scenarios.signal, 'pidfd_send_signal', side_effect=lambda fd, sig: sent.append((fd, sig)), create=True),
                      patch.object(scenarios.os, 'close', side_effect=closed.append),
                      patch.object(Path, 'read_bytes', return_value=env_bytes),
                      self.assertRaisesRegex(scenarios.Failure, 'not owned by this run')):
                    driver.pause(run_entry)
                self.assertEqual(sent, [])
                self.assertEqual(closed, [77])

            # Starting predicate rejects non-starting status, non-int/bool/non-positive pid, and empty containers
            with (patch.object(scenarios, 'read_json', return_value={'status': 'ready', 'appHostProcessId': 777}),
                  self.assertRaisesRegex(scenarios.Failure, 'startup window missed')):
                driver.pause(run_entry)

            states = iter([
                {'status': 'starting', 'appHostProcessId': True},
                {'status': 'starting', 'appHostProcessId': 777},
                {'status': 'starting', 'appHostProcessId': 777},
            ])
            containers = iter([[], ['c-1']])
            sent.clear()
            closed.clear()
            with (patch.object(scenarios, 'read_json', side_effect=lambda _: next(states)),
                  patch.object(driver, 'containers', side_effect=lambda _: next(containers)),
                  patch.object(scenarios.time, 'sleep'),
                  patch.object(driver, 'group', return_value=500),
                  patch.object(scenarios.os, 'pidfd_open', return_value=66, create=True),
                  patch.object(scenarios.signal, 'pidfd_send_signal', side_effect=lambda fd, sig: sent.append((fd, sig)), create=True),
                  patch.object(scenarios.os, 'close', side_effect=closed.append),
                  patch.object(Path, 'read_bytes', return_value=f'HEXALITH_G4_RUN_ID={OWNER}\0'.encode())):
                self.assertEqual(driver.pause(run_entry), 777)
                driver.resume()
            self.assertEqual(sent, [(66, signal.SIGSTOP), (66, signal.SIGCONT)])
            self.assertEqual(closed, [66])

            # OSError on /proc/{pid}/environ closes pidfd and raises Failure
            closed.clear()
            with (patch.object(driver, 'starting', return_value=777),
                  patch.object(driver, 'group', return_value=500),
                  patch.object(scenarios.os, 'pidfd_open', return_value=88, create=True),
                  patch.object(scenarios.signal, 'pidfd_send_signal', create=True),
                  patch.object(scenarios.os, 'close', side_effect=closed.append),
                  patch.object(Path, 'read_bytes', side_effect=FileNotFoundError)):
                with self.assertRaisesRegex(scenarios.Failure, 'could not be paused'):
                    driver.pause(run_entry)
            self.assertEqual(closed, [88])
            self.assertEqual(driver.paused, [])

    def test_starting_propagates_inventory_failure_and_timeout_even_after_late_exit(self):
        driver = scenarios.Driver(Path('.'), Path('.'))
        waited = []
        proc = SimpleNamespace(poll=lambda: None, wait=lambda t: waited.append(t))
        run_entry = {'label': 'owner', 'runId': OWNER, 'proc': proc, 'stdout': Path('/nonexistent')}

        with self.assertRaisesRegex(scenarios.InventoryFailure, 'Docker inventory failed'):
            driver.starting(run_entry, lambda: (_ for _ in ()).throw(scenarios.InventoryFailure('Docker inventory failed')), 10, ' partial startup')
        with self.assertRaisesRegex(scenarios.Failure, 'startup window missed') as error:
            driver.starting(run_entry, lambda: (_ for _ in ()).throw(scenarios.Failure('startup window missed')), 10, ' partial startup')
        self.assertIs(type(error.exception), scenarios.Failure)
        self.assertEqual(waited, [])

        # Timeout or callback failure is never misclassified as Refused even if proc exits nonzero right after
        exited_proc = SimpleNamespace(poll=lambda: 3)
        run_exited = {'label': 'owner', 'runId': OWNER, 'proc': exited_proc, 'stdout': Path('/nonexistent')}
        with self.assertRaisesRegex(scenarios.Failure, 'startup window missed') as error:
            driver.starting(run_exited, lambda: (_ for _ in ()).throw(scenarios.Failure('startup window missed')), 10, ' partial startup')
        self.assertIs(type(error.exception), scenarios.Failure)
        with self.assertRaisesRegex(scenarios.Failure, 'owner execution: timed out') as error:
            driver.starting(run_exited, lambda: False, 0, ' execution')
        self.assertIs(type(error.exception), scenarios.Failure)

    def test_attached_pre_admission_nonzero_exit_raises_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            driver = scenarios.Driver(root, root)
            stdout = root / 'attached.json'
            stdout.write_text(json.dumps({'outcome': {'ruleId': 'HXR035'}}) + '\n', encoding='utf-8')
            launched = {'label': 'attached', 'proc': SimpleNamespace(poll=lambda: 3), 'stdout': stdout}
            with (patch.object(driver, 'attachments', return_value=[]),
                  patch.object(driver, 'launch', return_value=launched)):
                with self.assertRaisesRegex(scenarios.Refused, 'attached refused before execution: HXR035'):
                    driver.attached({'runId': OWNER}, 60)

    def test_env_scrubbing_settle_close_and_preflight_gates(self):
        # Driver.__init__ scrubs CI, GITHUB_*, RUNNER_*, XDG_DATA_HOME and preserves unrelated vars
        fake_env = {
            'PATH': '/usr/bin', 'HOME': '/tmp/home', 'KEEP_ME': 'yes',
            'CI': 'true', 'GITHUB_ACTIONS': 'true', 'GITHUB_WORKFLOW': 'ci',
            'RUNNER_TEMP': '/tmp/r', 'XDG_DATA_HOME': '/tmp/xdg',
        }
        with patch.dict(scenarios.os.environ, fake_env, clear=True):
            scrubbed = scenarios.Driver(Path('.'), Path('.'))
        for forbidden in ('CI', 'GITHUB_ACTIONS', 'GITHUB_WORKFLOW', 'RUNNER_TEMP', 'XDG_DATA_HOME'):
            self.assertNotIn(forbidden, scrubbed.env)
        self.assertEqual(scrubbed.env['KEEP_ME'], 'yes')
        self.assertTrue(scrubbed.env['PATH'].startswith('/tmp/home/.dotnet/tools' + os.pathsep))
        self.assertEqual(scrubbed.env['MSBUILDDISABLENODEREUSE'], '1')
        self.assertEqual(scrubbed.env['DOTNET_CLI_USE_MSBUILD_SERVER'], '0')

        # Driver.settle binds reported owner/peer runId, records exit inventory, survives missing stdout, raises on timeout
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            driver = scenarios.Driver(root, root)
            stdout = root / 'peer.json'
            stdout.write_text(json.dumps({'runId': PEER, 'outcome': {'ruleId': 'HXR031'}}) + '\n', encoding='utf-8')
            peer_run = {'label': 'peer', 'proc': SimpleNamespace(wait=lambda s: 3), 'stdout': stdout, 'knownStates': set()}
            with (patch.object(scenarios, 'read_json', return_value={'environmentId': ENVIRONMENT}),
                  patch.object(driver, 'result', return_value=scenarios.extract(document('failed', run_id=PEER))),
                  patch.object(driver, 'containers', return_value=['c-1']),
                  patch.object(driver, 'listing', return_value={'retention': 'failure-retained'})):
                settled = driver.settle(peer_run, 10)
            self.assertEqual(settled['runId'], PEER)
            self.assertEqual(settled['exitCode'], 3)
            self.assertEqual(settled['containersAtExit'], 1)
            self.assertEqual(settled['listedAtExit'], {'retention': 'failure-retained'})
            self.assertIn(PEER, driver.owners)

            missing_out = {'label': 'owner', 'proc': SimpleNamespace(wait=lambda s: 0), 'stdout': root / 'gone.json', 'knownStates': set()}
            self.assertEqual(driver.settle(missing_out, 10)['output'], {})

            timeout_run = {'label': 'owner', 'proc': SimpleNamespace(wait=lambda s: (_ for _ in ()).throw(subprocess.TimeoutExpired('x', s)))}
            with self.assertRaisesRegex(scenarios.Failure, 'owner did not exit'):
                driver.settle(timeout_run, 1)

            # Driver.close marks downed only on code == 0 and records downExitCode/final/containersAfter/listedAfter
            owner_run = {'label': 'owner', 'runId': OWNER}
            with (patch.object(driver, 'tool', return_value=(3, {})),
                  patch.object(driver, 'result', return_value=None),
                  patch.object(driver, 'containers', return_value=['c-1']),
                  patch.object(driver, 'listing', return_value={'retention': 'failure-retained'})):
                driver.close(owner_run)
            self.assertNotIn(OWNER, driver.downed)
            self.assertEqual((owner_run['downExitCode'], owner_run['containersAfter'], owner_run['listedAfter']), (3, 1, True))

            with (patch.object(driver, 'tool', return_value=(0, {})),
                  patch.object(driver, 'result', return_value=scenarios.extract(document())),
                  patch.object(driver, 'containers', return_value=[]),
                  patch.object(driver, 'listing', return_value=None)):
                driver.close(owner_run)
            self.assertIn(OWNER, driver.downed)
            self.assertEqual((owner_run['downExitCode'], owner_run['containersAfter'], owner_run['listedAfter']), (0, 0, False))

            # Driver.preflight: happy path (including relative NUGET_PACKAGES and mixed-case prerelease) and all refusal gates
            checkout, work = root / 'parties', root / 'work'
            (checkout / '.config').mkdir(parents=True)
            (checkout / 'module').mkdir(parents=True)
            (checkout / 'references/Hexalith.Builds').mkdir(parents=True)
            (checkout / scenarios.MANIFEST).write_text('{}', encoding='utf-8')
            work.mkdir()
            pf = scenarios.Driver(checkout, work)
            dll = checkout / '.nuget-local/hexalith.builds.module.cli/6.10.0-preview.1/tools/net11.0/any/Hexalith.Builds.Module.Cli.dll'
            dll.parent.mkdir(parents=True)
            dll.touch()
            (checkout / '.config/dotnet-tools.json').write_text(json.dumps({
                'tools': {'hexalith.builds.module.cli': {'version': ' 6.10.0-Preview.1 '}}
            }), encoding='utf-8')
            pf.env['NUGET_PACKAGES'] = '.nuget-local'

            with (patch.object(pf, 'git', side_effect=['b' * 40, '', 'b' * 40, '', 'a' * 40]),
                  patch.object(scenarios.subprocess, 'run', side_effect=[
                      SimpleNamespace(returncode=0),
                      SimpleNamespace(returncode=0, stdout='6.10.0-preview.1+' + 'b' * 40 + '\n'),
                  ])):
                src, tool_info = pf.preflight()
            self.assertEqual(src['revision'], 'a' * 40)
            self.assertEqual(src['buildsRevision'], 'b' * 40)
            self.assertEqual(tool_info['version'], '6.10.0-Preview.1')
            self.assertEqual(pf.dll, dll.resolve())

            # Dirty checkout
            with (patch.object(pf, 'git', side_effect=['b' * 40, ' M file.cs']),
                  self.assertRaisesRegex(SystemExit, 'tracked changes')):
                pf.preflight()
            # Mismatched Builds gitlink
            with (patch.object(pf, 'git', side_effect=['b' * 40, '', 'c' * 40]),
                  self.assertRaisesRegex(SystemExit, 'Initialize references/Hexalith.Builds')):
                pf.preflight()
            # Dirty Builds submodule
            with (patch.object(pf, 'git', side_effect=['b' * 40, '', 'b' * 40, ' M Props/a.props']),
                  self.assertRaisesRegex(SystemExit, 'Hexalith.Builds has tracked changes')):
                pf.preflight()
            # Version mismatch
            with (patch.object(pf, 'git', side_effect=['b' * 40, '', 'b' * 40, '']),
                  patch.object(scenarios.subprocess, 'run', side_effect=[
                      SimpleNamespace(returncode=0),
                      SimpleNamespace(returncode=0, stdout='6.9.0+abc\n'),
                  ]),
                  self.assertRaisesRegex(SystemExit, 'does not report the manifest version')):
                pf.preflight()
            # Zero DLLs found
            pf.env['NUGET_PACKAGES'] = str(root / 'empty-nuget')
            with (patch.object(pf, 'git', side_effect=['b' * 40, '', 'b' * 40, '']),
                  patch.object(scenarios.subprocess, 'run', return_value=SimpleNamespace(returncode=0)),
                  self.assertRaisesRegex(SystemExit, 'Expected exactly one restored')):
                pf.preflight()

    def test_preflight_prepare_bind_group_provisioning_and_scenario_guards(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            checkout, work = root / 'parties', root / 'work'
            (checkout / '.config').mkdir(parents=True)
            (checkout / 'module').mkdir(parents=True)
            (checkout / 'references/Hexalith.Builds').mkdir(parents=True)
            (checkout / 'module/hexalith.module-manifest.v2.json').write_text('{}', encoding='utf-8')
            work.mkdir()
            driver = scenarios.Driver(checkout, work)

            # preflight: malformed dotnet-tools.json
            (checkout / '.config/dotnet-tools.json').write_text('{}', encoding='utf-8')
            with (patch.object(driver, 'git', side_effect=['abc', '', 'abc', '']),
                  self.assertRaisesRegex(SystemExit, 'missing hexalith.builds.module.cli version')):
                driver.preflight()

            # preflight: lowercases version under NUGET_PACKAGES and checks --version returncode
            nuget = root / 'nuget'
            dll = nuget / 'hexalith.builds.module.cli/6.10.0-preview.1/tools/net11.0/any/Hexalith.Builds.Module.Cli.dll'
            dll.parent.mkdir(parents=True)
            dll.touch()
            (checkout / '.config/dotnet-tools.json').write_text(json.dumps({
                'tools': {'hexalith.builds.module.cli': {'version': '6.10.0-Preview.1'}}
            }), encoding='utf-8')
            driver.env['NUGET_PACKAGES'] = str(nuget)
            with (patch.object(driver, 'git', side_effect=['abc', '', 'abc', '']),
                  patch.object(scenarios.subprocess, 'run', side_effect=[SimpleNamespace(returncode=0), SimpleNamespace(returncode=1, stdout='')]),
                  self.assertRaisesRegex(SystemExit, 'failed to report its version')):
                driver.preflight()

            # prepare: missing buildPreparation
            (checkout / scenarios.MANIFEST).write_text(json.dumps({'modules': [{'tests': [
                {'name': 'lifecycle-package', 'entry': 'a.csproj'},
                {'name': 'attached-lifecycle-package', 'entry': 'b.csproj'},
            ]}]}), encoding='utf-8')
            with (patch.object(driver, 'tool', return_value=(0, {})),
                  self.assertRaisesRegex(SystemExit, 'invalid buildPreparation')):
                driver.prepare()

            # discover skips non-dict JSON and non-32-hex stems cleanly
            state_dir = root / 'states'
            state_dir.mkdir()
            (state_dir / 'not-a-run-id.json').write_text(json.dumps({'runId': 'not-a-run-id'}), encoding='utf-8')
            (state_dir / f'{OWNER}.json').write_text('[1, 2, 3]', encoding='utf-8')
            driver.manifest_hash = 'a' * 64
            with patch.object(scenarios, 'STATE', state_dir), patch.object(driver, 'provisioning_ids', return_value={OWNER}):
                self.assertIsNone(driver.discover(SimpleNamespace(pid=os.getpid(), poll=lambda: None), set()))

            # bind rejects invalid run_id
            for bad in (None, 'short', 'g' * 32, '../escape'):
                with self.subTest(bad_run_id=bad), self.assertRaisesRegex(scenarios.Failure, 'invalid run id'):
                    driver.bind({}, bad, ENVIRONMENT)

            # group rejects non-positive/bool/non-int and OSError
            for bad in (None, False, True, 0, -5, '123'):
                self.assertIsNone(driver.group(bad))
            with patch.object(scenarios.os, 'getpgid', side_effect=PermissionError):
                self.assertIsNone(driver.group(1234))

            # provisioning_ids catches PermissionError and resolves DIAGNOSTICS
            with patch.object(Path, 'iterdir', side_effect=PermissionError):
                self.assertEqual(driver.provisioning_ids(SimpleNamespace(pid=os.getpid(), poll=lambda: None)), set())

            # manifest_suites rejects non-list modules/tests; _unready_names rejects empty names
            with self.assertRaisesRegex(ValueError, 'invalid modules list'):
                scenarios.manifest_suites({'modules': 'bad'})
            with self.assertRaisesRegex(ValueError, 'invalid tests list'):
                scenarios.manifest_suites({'modules': [{'tests': 'bad'}]})
            self.assertEqual(scenarios._unready_names([{'name': '', 'state': 'Unhealthy'}, {'name': '  ', 'state': 'Unhealthy'},
                                                       {'name': 'parties', 'state': 'Unhealthy'}, '']), ['parties'])

            # owner_cancel_attached handles malformed timestamps and still calls close(owner)
            owner_run = {'label': 'owner', 'runId': OWNER, 'first': {'cleanupObservedAt': 'not-a-timestamp'}}
            attached_run = {'label': 'attached', 'runId': ATTACHED}
            with (patch.object(driver, 'owner', return_value=owner_run),
                  patch.object(driver, 'ready'),
                  patch.object(driver, 'attached', return_value=attached_run),
                  patch.object(driver, 'sigint'),
                  patch.object(driver, 'settle'),
                  patch.object(driver, 'attachment', return_value={'outcome': 'withdrawn', 'endReason': 'owner-cancelled', 'endedAtUtc': 'bad'}),
                  patch.object(driver, 'close') as close_mock):
                facts = driver.owner_cancel_attached()
            self.assertFalse(facts['withdrawnBeforeTeardown'])
            close_mock.assert_called_once_with(owner_run)

            # attached_failure_expiry requires nonzero retry exit code, non-None expiresAtUtc, and ends leaked hold on bypass
            expiring_run = {'label': 'expiring', 'runId': PEER, 'admitted': {'expiresAtUtc': None},
                            'lineage': {'originalAttachmentRequestId': 'r' * 32}}
            owner_live = {'label': 'owner', 'runId': OWNER, 'proc': SimpleNamespace(poll=lambda: None)}
            with (patch.object(driver, 'owner', return_value=owner_live),
                  patch.object(driver, 'ready'),
                  patch.object(driver, 'attached', side_effect=[attached_run, expiring_run]),
                  patch.object(driver, 'control'),
                  patch.object(driver, 'settle'),
                  patch.object(driver, 'listing', return_value={'retention': 'failure-retained', 'failureRunIds': [ATTACHED]}),
                  patch.object(driver, 'recorded', return_value=None),
                  patch.object(scenarios, 'read_json', return_value={'status': 'ready'}),
                  patch.object(driver, 'attachment', return_value={'outcome': 'withdrawn', 'endReason': 'expired', 'expiresAtUtc': None}),
                  patch.object(driver, 'admit', return_value=(0, {'diagnostics': [{'ruleId': 'HXR036'}], 'attachment': {'attachedRunId': 'd' * 32}})),
                  patch.object(driver, 'tool', return_value=(0, {})) as end_tool,
                  patch.object(driver, 'close')):
                afe_facts = driver.attached_failure_expiry()
            self.assertFalse(afe_facts['expiryUnchanged'])
            self.assertFalse(afe_facts['retryRefused'])
            end_tool.assert_called_once_with('attach', '--owner-run-id', OWNER, '--end', '--attached-run-id', 'd' * 32, '--outcome', 'cancelled')

            # failure_then_cancellation rejects None == None and checks second_code == 0 and failureRunIds
            with (patch.object(driver, 'owner', return_value=owner_live),
                  patch.object(driver, 'ready'),
                  patch.object(driver, 'attached', return_value=attached_run),
                  patch.object(driver, 'control'),
                  patch.object(driver, 'settle'),
                  patch.object(driver, 'sigint'),
                  patch.object(driver, 'listing', return_value={'retention': 'failure-retained', 'failureRunIds': []}),
                  patch.object(driver, 'attachment', return_value=None),
                  patch.object(driver, 'tool', return_value=(0, {})),
                  patch.object(driver, 'close')):
                ftc_facts = driver.failure_then_cancellation()
            self.assertFalse(ftc_facts['secondEndFirstOutcome'])
            self.assertFalse(ftc_facts['retentionUnchanged'])

            # owner_finish_hold skips attach --end on failed initial admit and ends leaked hold on refusal bypass
            with (patch.object(driver, 'owner', return_value=owner_live),
                  patch.object(driver, 'ready'),
                  patch.object(driver, 'admit', side_effect=[(3, {}), (0, {'attachment': {'attachedRunId': 'd' * 32}})]),
                  patch.object(driver, 'control'),
                  patch.object(driver, 'poll', return_value='passed'),
                  patch.object(driver, 'listing', return_value={'cleanup': 'pending'}),
                  patch.object(driver, 'containers', return_value=['c-1']),
                  patch.object(scenarios.time, 'sleep'),
                  patch.object(driver, 'tool', return_value=(0, {})) as ofh_tool,
                  patch.object(driver, 'settle'),
                  patch.object(driver, 'close')):
                ofh_facts = driver.owner_finish_hold()
            self.assertFalse(ofh_facts['holdAdmitted'])
            self.assertFalse(ofh_facts['holdEnded'])
            ofh_tool.assert_called_once_with('attach', '--owner-run-id', OWNER, '--end', '--attached-run-id', 'd' * 32, '--outcome', 'cancelled')

    def test_main_flaky_retry_dedup_disjoint_paths_residue_and_identity_gates(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            # Disjoint paths check
            with self.assertRaisesRegex(SystemExit, 'must be disjoint'):
                scenarios.main(['--checkout', str(root / 'p'), '--work', str(root / 'p/sub'), '--evidence', str(root / 'ev')])
            with self.assertRaisesRegex(SystemExit, 'must be disjoint'):
                scenarios.main(['--checkout', str(root / 'p'), '--evidence', str(root / 'p/ev')])

            source = {'revision': 'a' * 40, 'buildsRevision': 'b' * 40}
            tool = {'version': '6.3.0'}
            failed_first = dict(passing_rows()['success'], verdict='failed', failedChecks=['foreign-unchanged'])
            passed_retry = dict(passing_rows()['success'], verdict='passed', failedChecks=[])

            # Flaky retry + (flaky) README rendering + --scenario deduplication
            with (patch.object(scenarios, 'Driver') as driver_type,
                  patch.object(scenarios.signal, 'signal'),
                  redirect_stdout(io.StringIO())):
                driver = driver_type.return_value
                driver.preflight.return_value = source, tool
                driver.row.side_effect = [failed_first, passed_retry]
                driver.residue.return_value = {'listedIssuedRuns': [], 'issuedContainers': 0}
                ev = root / 'ev-flaky'
                code = scenarios.main(['--checkout', str(root / 'parties'), '--evidence', str(ev),
                                       '--scenario', 'success', '--scenario', 'success', '--skip-prepare'])
                readme = (ev / 'README.md').read_text()
            self.assertEqual(code, 0)
            self.assertEqual(driver.row.call_count, 2)
            self.assertIn('| passed (flaky) |', readme)

            # Single-sided residue failure (listedIssuedRuns non-empty or issuedContainers > 0)
            for residue in ({'listedIssuedRuns': [OWNER], 'issuedContainers': 0},
                            {'listedIssuedRuns': [], 'issuedContainers': 1}):
                with (self.subTest(residue=residue),
                      patch.object(scenarios, 'Driver') as driver_type,
                      patch.object(scenarios.signal, 'signal'),
                      redirect_stdout(io.StringIO())):
                    driver = driver_type.return_value
                    driver.preflight.return_value = source, tool
                    driver.row.return_value = dict(passing_rows()['success'], verdict='passed', failedChecks=[])
                    driver.residue.return_value = residue
                    code = scenarios.main(['--checkout', str(root / 'parties'), '--evidence', str(root / 'ev-res'),
                                           '--scenario', 'success', '--skip-prepare'])
                self.assertEqual(code, 1)

            # Missing, whitespace, multi-row partial missing, or conflicting tool content identities fail main()
            missing_id = copy.deepcopy(passed_retry)
            missing_id['runs'][0]['toolContentIdentity'] = None
            blank_id = copy.deepcopy(passed_retry)
            blank_id['runs'][0]['toolContentIdentity'] = '   '
            conflict_a = copy.deepcopy(passed_retry)
            conflict_b = copy.deepcopy(passed_retry)
            conflict_b['runs'][0]['toolContentIdentity'] = 'sha256:' + '2' * 64
            for seq in ([missing_id], [blank_id], [conflict_a, missing_id], [conflict_a, conflict_b]):
                with (self.subTest(identities=len(seq)),
                      patch.object(scenarios, 'Driver') as driver_type,
                      patch.object(scenarios.signal, 'signal'),
                      redirect_stdout(io.StringIO())):
                    driver = driver_type.return_value
                    driver.preflight.return_value = source, tool
                    driver.row.side_effect = seq
                    driver.residue.return_value = {'listedIssuedRuns': [], 'issuedContainers': 0}
                    args = ['--checkout', str(root / 'parties'), '--evidence', str(root / 'ev-id'), '--skip-prepare',
                            '--scenario', 'success']
                    if len(seq) == 2:
                        args += ['--scenario', 'failure']
                    code = scenarios.main(args)
                self.assertEqual(code, 1)


if __name__ == '__main__':
    unittest.main()
