"""Unit tests for Story 4.3 same-host workflow evaluation (offline only)."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import evaluate_same_host_jobs as evaluator


class SameHostJobEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def _write(self, rel_path, content):
        path = self.root / rel_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')
        return path

    def test_classifies_all_workflow_categories_and_ignores_comments_and_concurrency_groups(self):
        # Pure .NET job with concurrency.group (must NOT be misclassified as self-hosted runner group)
        self._write('.github/workflows/pure.yml', """
name: Pure
concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true
jobs:
  build:
    runs-on: ubuntu-24.04
    steps:
      # Never runs docker info or sudo apt-get or kind create cluster
      - run: dotnet test
""")
        # Rootless trial via local script calling docker
        self._write('tests/tools/smoke.ps1', """
# smoke test
docker network create tmp-net
docker run --rm alpine:3.21 true
""")
        self._write('.github/workflows/smoke.yml', """
name: Smoke
jobs:
  smoke:
    runs-on: ubuntu-latest
    steps:
      - run: ./tests/tools/smoke.ps1
""")
        # Hard blocker: /var/run/docker.sock
        self._write('.github/workflows/socket.yml', """
name: Socket
jobs:
  check:
    runs-on: ubuntu-24.04
    steps:
      - run: readlink -f /var/run/docker.sock
""")
        # Hard blocker: QEMU binfmt + sudo + privileged + kind + self-hosted runner group
        self._write('references/Sample.Mod/.github/workflows/blocked.yml', """
name: Blocked
jobs:
  priv:
    runs-on:
      group: custom-private-pool
      labels: [self-hosted, linux, x64]
    steps:
      - uses: docker/setup-qemu-action@v4
      - run: sudo apt-get update && kind create cluster && docker run --privileged alpine
""")
        # Forgejo workflow detection + non-linux runner
        self._write('references/Sample.Mod/.forgejo/workflows/win.yml', """
name: Win
jobs:
  win:
    runs-on: windows-latest
    steps:
      - run: dotnet build
""")
        # Reusable domain-ci with integration-test-projects implies rootless trial
        self._write('references/Sample.Trial/.github/workflows/ci.yml', """
name: DomainCI
jobs:
  ci:
    uses: Hexalith/Hexalith.Builds/.github/workflows/domain-ci.yml@deadbeef
    with:
      integration-test-projects: |
        tests/Sample.IntegrationTests
""")

        report = evaluator.evaluate_workspace(self.root)
        self.assertFalse(report['signed'])
        self.assertFalse(report['remoteMutationPerformed'])
        self.assertFalse(report['g1SeparateHostRequirementSatisfied'])
        self.assertFalse(report['sameHostQualificationComplete'])
        self.assertFalse(report['liveForgejoWorkflowCompatibilityVerified'])
        self.assertFalse(report['cutoverAuthorized'])
        self.assertFalse(report['operationalAcceptance'])

        summary = report['summary']
        self.assertEqual(3, summary['repositoriesScanned'])
        self.assertEqual(1, summary['forgejoWorkflowFiles'])
        self.assertEqual(5, summary['githubWorkflowFiles'])
        self.assertEqual(2, summary['blockedForSameHost'])
        self.assertEqual(2, summary['requiresRootlessEngineTrial'])
        self.assertEqual(1, summary['noContainerEngineRequired'])
        self.assertEqual(1, summary['nonLinuxRunnerRequired'])

        by_repo = {r['repository']: r for r in report['repositories']}
        platform_wfs = {w['path']: w for w in by_repo['Hexalith.Platform']['workflows']}
        self.assertEqual('no-container-engine-required', platform_wfs['.github/workflows/pure.yml']['classification'])
        self.assertEqual([], platform_wfs['.github/workflows/pure.yml']['runnerGroups'])
        self.assertEqual('requires-rootless-engine-trial', platform_wfs['.github/workflows/smoke.yml']['classification'])
        self.assertEqual(['tests/tools/smoke.ps1'], platform_wfs['.github/workflows/smoke.yml']['referencedLocalScripts'])
        self.assertEqual(['requires-host-docker-socket'], platform_wfs['.github/workflows/socket.yml']['sameHostBlockers'])

        mod = by_repo['Sample.Mod']
        self.assertTrue(mod['hasForgejoDirectory'])
        self.assertEqual(1, mod['forgejoWorkflowCount'])
        mod_wfs = {w['path']: w for w in mod['workflows']}
        self.assertEqual(
            {
                'requires-qemu-binfmt-privilege',
                'requires-disposable-kind-cluster',
                'declares-privileged-execution',
                'requires-host-sudo',
                'requires-dedicated-self-hosted-runner-group',
            },
            set(mod_wfs['.github/workflows/blocked.yml']['sameHostBlockers']),
        )
        self.assertEqual('non-linux-runner-required', mod_wfs['.forgejo/workflows/win.yml']['classification'])

        trial = by_repo['Sample.Trial']
        self.assertEqual('requires-rootless-engine-trial', trial['summaryStatus'])
        self.assertTrue(trial['workflows'][0]['signals']['usesDaprInit'])

    def test_cli_output_writes_json_and_missing_root_exits_2(self):
        self._write('.github/workflows/ci.yml', 'jobs:\n  b:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n')
        out = self.root / 'out/eval.json'
        script = Path(__file__).resolve().parent / 'evaluate_same_host_jobs.py'
        ok = subprocess.run(
            [sys.executable, str(script), '--project-root', str(self.root), '--output', str(out)],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(0, ok.returncode, ok.stderr)
        data = json.loads(out.read_text(encoding='utf-8'))
        self.assertEqual(1, data['summary']['repositoriesScanned'])
        self.assertFalse(data['cutoverAuthorized'])

        bad = subprocess.run(
            [sys.executable, str(script), '--project-root', str(self.root / 'missing')],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(2, bad.returncode)


if __name__ == '__main__':
    unittest.main()
