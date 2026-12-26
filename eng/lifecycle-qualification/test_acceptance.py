"""Offline cross-checks for the dated Story 2.10 acceptance record."""
import json
import math
import unittest
from pathlib import Path

from scenarios import SCENARIOS


EVIDENCE = Path(__file__).resolve().parents[2] / '_bmad-output/implementation-artifacts/evidence'
STORY_28 = EVIDENCE / '2-8/focused-hosted-proof-20261108'
ACCEPTANCE = EVIDENCE / '2-10/ci-and-tool-acceptance-6-24-3-20261226'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


class AcceptanceTests(unittest.TestCase):
    def assert_source(self, record, runtime):
        self.assertRegex(record['platformRevision'], r'^[0-9a-f]{40}\Z')
        self.assertRegex(record['buildsCatalogSha256'], r'^[0-9a-f]{64}\Z')
        self.assertRegex(record['ownerPackagesLockSha256'], r'^[0-9a-f]{64}\Z')
        self.assertEqual(record['daprPrerequisiteVersions'], {'cli': '1.19.1', 'daprd': runtime})

    def test_local_reference_matches_the_original_campaign(self):
        reference = read(ACCEPTANCE / 'summary.json')['localReferenceQualification']
        campaign = read(ACCEPTANCE / reference['evidenceSummary'])
        self.assert_source(reference, '1.19.2')
        self.assertEqual(reference['partiesSourceRevision'], campaign['source']['revision'])
        self.assertEqual(reference['buildsCatalogRevision'], campaign['source']['buildsRevision'])
        self.assertEqual(reference['toolVersion'], campaign['tool']['build'])
        self.assertEqual(reference['toolContentIdentity'], campaign['tool']['contentIdentity'])
        rows = campaign['rows']
        self.assertCountEqual([row['scenario'] for row in rows], SCENARIOS)
        passed = sum(row['verdict'] == 'passed' for row in rows)
        self.assertEqual(passed, len(rows))
        self.assertEqual((reference['scenariosPassed'], reference['scenariosTotal']), (passed, len(rows)))
        self.assertEqual((campaign['passed'], campaign['total']), (passed, len(rows)))
        self.assertEqual(reference['flaky'], [row['scenario'] for row in rows if row.get('flaky')])
        self.assertIs(reference['foreignUnchanged'], all(row['foreign']['unchanged'] for row in rows))
        self.assertEqual(reference['leftovers'], sum(len(r['leftovers']) for row in rows for r in row['runs']))
        timeout = next(row for row in rows if row['scenario'] == 'startup-timeout')
        self.assertEqual(reference['partialStartup']['runId'], timeout['runs'][0]['runId'])
        self.assertIs(reference['rerunOn6_24_3'], False)

    def test_story_28_runs_keep_their_original_identities(self):
        runs = read(ACCEPTANCE / 'summary.json')['hostedCancellationRuns']
        scenarios = {
            'lifecycle-matrix': ('matrix', 42521615234),
            'startup-cancellation': ('cancel-startup', 42526256372),
            'execution-cancellation': ('cancel-execution', 42528046681),
        }
        version = read(STORY_28 / 'campaign-inventory.json')['executingTool']['version']
        self.assertCountEqual([run['kind'] for run in runs], scenarios)
        for run in runs:
            with self.subTest(kind=run['kind']):
                scenario, run_id = scenarios[run['kind']]
                audit = read(STORY_28 / f'hosted-{scenario}-{run_id}.json')
                self.assertEqual(audit['scenario'], scenario)
                self.assertEqual(run['workflowRunId'], audit['run']['id'])
                self.assertEqual(run['url'], audit['run']['html_url'])
                self.assertEqual(run['partiesSourceRevision'], audit['run']['head_sha'])
                self.assertEqual(run['toolVersion'], version)
                qualification = next(job for job in audit['jobs'] if job['name'] == 'qualification')
                self.assertEqual([step['conclusion'] for step in qualification['steps']
                                  if step['name'] == 'Independently finalize every exact same-job owner'], ['success'])
                controller = audit['controller']
                owners = [owner['runId'] for owner in controller['owners']]
                self.assertEqual(len(owners), 5 if scenario == 'matrix' else 1)
                self.assertTrue(controller['finalizer'])
                for finalizer in controller['finalizer']:
                    self.assertEqual(finalizer['issuedOwners'], len(owners))
                    self.assertIs(finalizer['issuedOwnersCleanupVerified'], True)
                    self.assertEqual(finalizer['failures'], [])
                inventories = controller['finalExactInventoryPerOwner']
                self.assertCountEqual(inventories, owners)
                for inventory in inventories.values():
                    self.assertEqual(inventory['outcome'], 'Success')
                    self.assertIs(inventory['allInventoriesEmpty'], True)

    def test_shared_ci_finalizes_every_owned_environment(self):
        record = read(ACCEPTANCE / 'summary.json')
        accepted = record['platformAcceptedTool']
        expected = {
            51998897303: ('6.24.3', 'success', []),
            51993378473: ('6.24.3', 'success', []),
            51805592357: ('6.23.4', 'failure', [('lifecycle-package', 'HXT008', 6)]),
            51621807991: ('6.23.2', 'failure', [('platform-package', 'HXR021', 3)]),
        }
        runs = record['hostedPartiesCiRuns']
        self.assertCountEqual([run['workflowRunId'] for run in runs], expected)
        self.assertCountEqual([r['headSha'] for r in runs if r['conclusion'] == 'success'],
                              accepted['partiesMainPins']['verifiedCommits'])
        run_ids, owner_environments = set(), set()
        for run in runs:
            with self.subTest(run=run['workflowRunId']):
                version, status, failures = expected[run['workflowRunId']]
                self.assert_source(run, '1.19.3')
                self.assertRegex(run['headSha'], r'^[0-9a-f]{40}\Z')
                self.assertRegex(run['referencedWorkflow']['sha'], r'^[0-9a-f]{40}\Z')
                if run['workflowRunId'] != 51621807991:
                    self.assertEqual(run['buildsCatalogCommit'], run['referencedWorkflow']['sha'])
                self.assertEqual(run['toolVersion'], version)
                self.assertEqual(run['referencedWorkflow']['path'],
                                 f'Hexalith/Hexalith.Builds/.github/workflows/ci.yml@v{version}')
                self.assertEqual(run['conclusion'], status)
                if status == 'success':
                    self.assertEqual(run['toolVersion'], accepted['version'])
                    self.assertEqual(run['toolContentIdentity'], accepted['executingToolContentIdentity'])
                    self.assertEqual(run['buildsCatalogCommit'], accepted['buildsCommit'])
                    self.assertEqual(run['referencedWorkflow']['sha'], accepted['buildsCommit'])
                    self.assertEqual(run['platformRevision'], accepted['partiesMainPins']['platformGitlink'])
                    self.assertEqual(run['ownerPackagesLockSha256'], accepted['platformPins']['ownerPackagesLockSha256'])
                step = run['alwaysRunFinalizerStep']
                self.assertEqual(step['name'], 'Finalize exact runner-owned integration session')
                self.assertEqual(step['conclusion'], 'success')
                profiles = run['profiles']
                names = ['platform-package']
                if run['workflowRunId'] != 51621807991:
                    names.extend(['lifecycle-package', 'attached-lifecycle-package'])
                self.assertCountEqual([profile['name'] for profile in profiles], names)
                self.assertEqual([(p['name'], p['executionRuleId'], p['executionExitCode']) for p in profiles
                                  if p.get('executionStatus') == 'failed'], failures)
                for profile in profiles:
                    name = profile['name']
                    self.assertRegex(profile['runId'], r'^[0-9a-f]{32}\Z')
                    self.assertNotIn(profile['runId'], run_ids)
                    run_ids.add(profile['runId'])
                    self.assertRegex(profile['environmentId'], r'^[0-9a-f]{32}\Z')
                    self.assertEqual(profile['startupEffectiveSeconds'], 600)
                    self.assertEqual(profile['startupOverride'], 'not-overridden')
                    duration = profile['startupActualDurationSeconds']
                    self.assertIn(type(duration), (int, float))
                    self.assertTrue(math.isfinite(duration) and duration >= 0)
                    self.assertEqual(profile['leftoverResourceIds'], [])
                    result = profile['outcome'], profile['cause']
                    if run['workflowRunId'] == 51621807991:
                        self.assertEqual(result, ('failed', 'startup-timeout'))
                        self.assertIn('HXR021', profile['ruleIds'])
                        self.assertGreaterEqual(duration, 600)
                        self.assertEqual(profile['startupStoppedAt'], 'before-readiness')
                        self.assertEqual(profile['reportedResource'], 'apphost-start')
                        self.assertEqual(profile['preciseStartupStage'], 'unverified')
                    elif run['workflowRunId'] == 51805592357 and name == 'attached-lifecycle-package':
                        self.assertEqual(result, ('failed', 'startup-failure'))
                        self.assertIn('HXT008', profile['ruleIds'])
                    else:
                        self.assertEqual(result, ('passed', 'tests-completed'))
                    if name == 'attached-lifecycle-package':
                        owner = next(p for p in profiles if p['name'] == 'lifecycle-package')
                        self.assertEqual(profile['role'], 'attached')
                        self.assertEqual(profile['ownerRunId'], owner['runId'])
                        self.assertEqual(profile['environmentId'], owner['environmentId'])
                        continue
                    self.assertEqual(profile['role'], 'owner')
                    self.assertNotIn(profile['environmentId'], owner_environments)
                    owner_environments.add(profile['environmentId'])
                    self.assertEqual(profile['cleanupDisposition'], 'complete')
                    self.assertIs(profile['cleanup1VerifiedEmpty'], True)
                    cleanup = profile['cleanup2AlwaysRun']
                    self.assertEqual(cleanup['jobStatus'], status)
                    self.assertEqual(cleanup['status'], 'completed')
                    self.assertEqual(cleanup['processExitCode'], 0)
                    self.assertIs(cleanup['verified'], True)
                    self.assertIs(cleanup['remainingResourcesIsEmpty'], True)
                    self.assertIs(cleanup['remainingResourcesUnverified'], False)
