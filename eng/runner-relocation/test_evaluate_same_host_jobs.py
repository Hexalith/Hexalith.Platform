"""Unit tests for Story 4.3 same-host workflow evaluation (offline only)."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import evaluate_same_host_jobs as evaluator
import prepare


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

    def test_privileged_flags_and_container_runtime_sockets(self):
        cases = (
            ('yaml_priv', 'jobs:\n  a:\n    runs-on: ubuntu-latest\n    privileged: true\n', 'declares-privileged-execution'),
            ('eq_priv', 'jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: docker run --privileged=true alpine\n', 'declares-privileged-execution'),
            ('cap_add', 'jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: docker run --cap-add=SYS_ADMIN alpine\n', 'declares-privileged-execution'),
            ('pid_host', 'jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: docker run --pid=host alpine\n', 'declares-privileged-execution'),
            ('net_host', 'jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: docker run --network=host alpine\n', 'declares-privileged-execution'),
            ('ipc_host', 'jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: docker run --ipc=host alpine\n', 'declares-privileged-execution'),
            ('device', 'jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: docker run --device=/dev/fuse alpine\n', 'declares-privileged-execution'),
            ('seccomp', 'jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: docker run --security-opt seccomp=unconfined alpine\n', 'declares-privileged-execution'),
            ('apparmor', 'jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: docker run --security-opt=apparmor=unconfined alpine\n', 'declares-privileged-execution'),
            ('run_docker', 'jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: ls /run/docker.sock\n', 'requires-host-docker-socket'),
            ('containerd_run', 'jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: ls /run/containerd/containerd.sock\n', 'requires-host-docker-socket'),
            ('containerd_var', 'jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: ls /var/run/containerd/containerd.sock\n', 'requires-host-docker-socket'),
            ('crio', 'jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: ls /var/run/crio/crio.sock\n', 'requires-host-docker-socket'),
        )
        for name, body, expected_blocker in cases:
            with self.subTest(case=name):
                wf = self._write(f'.github/workflows/{name}.yml', body)
                res = evaluator.analyze_workflow(self.root, wf, source_kind='github')
                self.assertEqual('blocked-for-same-host', res['classification'])
                self.assertIn(expected_blocker, res['sameHostBlockers'])
                self.assertEqual(prepare.file_digest(wf), res['sha256'])

    def test_reusable_workflows_and_shared_actions(self):
        # Empty integration-test-projects ('') and aspire-test-project ("") must NOT trigger dapr/sudo
        empty_ci = self._write('.github/workflows/empty-ci.yml', """
jobs:
  ci:
    uses: Hexalith/Hexalith.Builds/.github/workflows/domain-ci.yml@deadbeef
    with:
      integration-test-projects: ''
      aspire-test-project: ""
""")
        res_empty = evaluator.analyze_workflow(self.root, empty_ci, source_kind='github')
        self.assertFalse(res_empty['signals']['usesDaprInit'])
        self.assertFalse(res_empty['signals']['usesSudo'])
        self.assertEqual('no-container-engine-required', res_empty['classification'])

        # Non-empty integration-test-projects on domain-ci-v2.yaml triggers rootless trial
        int_ci = self._write('.github/workflows/int-ci.yml', """
jobs:
  ci:
    uses: Hexalith/Hexalith.Builds/.github/workflows/domain-ci-v2.yaml@deadbeef
    with:
      integration-test-projects: |
        tests/Mod.IntegrationTests
""")
        res_int = evaluator.analyze_workflow(self.root, int_ci, source_kind='github')
        self.assertEqual(['domain-ci-v2'], res_int['buildsReusableWorkflows'])
        self.assertTrue(res_int['signals']['usesDaprInit'])
        self.assertEqual('requires-rootless-engine-trial', res_int['classification'])

        # Non-empty aspire-test-project / aspire-browser-project propagates sudo + dapr-init
        for field in ('aspire-test-project', 'aspire-browser-project'):
            wf = self._write(f'.github/workflows/{field}.yml', f"""
jobs:
  ci:
    uses: Hexalith/Hexalith.Builds/.github/workflows/domain-ci.yml@deadbeef
    with:
      {field}: tests/Mod.AppHost.Tests
""")
            res = evaluator.analyze_workflow(self.root, wf, source_kind='github')
            self.assertTrue(res['signals']['usesSudo'])
            self.assertTrue(res['signals']['usesDaprInit'])
            self.assertEqual(['requires-host-sudo'], res['sameHostBlockers'])

        # domain-release.yml implies QEMU binfmt + dapr-init
        rel_wf = self._write('.github/workflows/rel.yml', """
jobs:
  release:
    uses: Hexalith/Hexalith.Builds/.github/workflows/domain-release.yml@deadbeef
""")
        res_rel = evaluator.analyze_workflow(self.root, rel_wf, source_kind='github')
        self.assertIn('requires-qemu-binfmt-privilege', res_rel['sameHostBlockers'])
        self.assertTrue(res_rel['signals']['usesDaprInit'])

        # Local references/Hexalith.Builds composite actions for dapr-init and initialize-apt
        for prefix in ('Hexalith/Hexalith.Builds', './references/Hexalith.Builds', './.hexalith/builds-execution'):
            dapr_wf = self._write(f'.github/workflows/dapr-{abs(hash(prefix))}.yml', f"""
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - uses: {prefix}/Github/dapr-init
""")
            self.assertEqual('requires-rootless-engine-trial',
                             evaluator.analyze_workflow(self.root, dapr_wf, source_kind='github')['classification'])
            apt_wf = self._write(f'.github/workflows/apt-{abs(hash(prefix))}.yml', f"""
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - uses: {prefix}/Github/initialize-apt
""")
            self.assertIn('requires-host-sudo',
                          evaluator.analyze_workflow(self.root, apt_wf, source_kind='github')['sameHostBlockers'])

    def test_container_services_docker_actions_and_hidden_host_privilege_commands(self):
        for name, body in (
            ('job-container', 'jobs:\n  a:\n    runs-on: ubuntu-latest\n    container:\n      image: mcr.microsoft.com/dotnet/sdk:11.0\n'),
            ('job-services', 'jobs:\n  a:\n    runs-on: ubuntu-latest\n    services:\n      redis:\n        image: redis:8\n'),
            ('docker-action-url', 'jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: docker://alpine:3.21\n'),
            ('build-push', 'jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: docker/build-push-action@v6\n'),
            ('setup-buildx', 'jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: docker/setup-buildx-action@v3\n'),
            ('docker-login', 'jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: docker/login-action@v3\n'),
        ):
            with self.subTest(container_case=name):
                wf = self._write(f'.github/workflows/{name}.yml', body)
                res = evaluator.analyze_workflow(self.root, wf, source_kind='github')
                self.assertTrue(res['signals']['usesDockerCli'])
                self.assertEqual('requires-rootless-engine-trial', res['classification'])

        for name, cmd in (
            ('pw-with-deps', 'pwsh tests/E2E/playwright.ps1 install --with-deps chromium'),
            ('pw-install-deps', 'npx playwright install-deps'),
            ('bare-apt-get', 'apt-get update && apt-get install -y --no-install-recommends python3'),
        ):
            with self.subTest(priv_case=name):
                wf = self._write(f'.github/workflows/{name}.yml', f'jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: {cmd}\n')
                res = evaluator.analyze_workflow(self.root, wf, source_kind='github')
                self.assertTrue(res['signals']['usesSudo'])
                self.assertIn('requires-host-sudo', res['sameHostBlockers'])

    def test_local_script_propagation_subprocess_powershell_and_symlink_traversal_guards(self):
        self._write('scripts/py-list.py', 'import subprocess\nsubprocess.run(["sudo", "id"])\nsubprocess.run(["docker", "info"])\nsubprocess.run(["kind", "get", "clusters"])\n')
        self._write('tools/sock.sh', 'test -S /run/docker.sock\ndapr init\n')
        self._write('Tools/priv.ps1', 'Invoke-Checked docker info\nInvoke-Checked kind create cluster\ndocker run --cap-add=NET_ADMIN alpine\ndotnet publish /t:PublishContainer\n')
        self._write('tests/k8s.sh', 'kubectl version --client\n')
        self._write('eng/qemu.sh', 'docker run tonistiigi/binfmt --install all\n')

        wf = self._write('.github/workflows/scripts.yml', """
jobs:
  s:
    runs-on: ubuntu-latest
    steps:
      - run: python3 -B scripts/py-list.py
      - run: bash "tools/sock.sh"
      - run: pwsh Tools/priv.ps1
      - run: bash tests/k8s.sh
      - run: ./eng/qemu.sh
""")
        res = evaluator.analyze_workflow(self.root, wf, source_kind='github')
        self.assertEqual(
            ['Tools/priv.ps1', 'eng/qemu.sh', 'scripts/py-list.py', 'tests/k8s.sh', 'tools/sock.sh'],
            res['referencedLocalScripts'],
        )
        for sig in ('requiresDockerSocket', 'requiresQemuBinfmt', 'requiresKindCluster',
                    'declaresPrivileged', 'usesSudo', 'usesKubectlBinary',
                    'usesDaprInit', 'usesDockerCli', 'usesPublishContainer'):
            self.assertTrue(res['signals'][sig], f'expected {sig}=True')

        # Traversal and symlinked local scripts must be ignored (never read)
        outside = Path(self.temp.name).parent / f'outside-{self.root.name}.sh'
        outside.write_text('sudo rm -rf /\n', encoding='utf-8')
        try:
            (self.root / 'scripts').mkdir(exist_ok=True)
            link_script = self.root / 'scripts/link.sh'
            link_script.symlink_to(outside)
            safe_wf = self._write('.github/workflows/safe.yml', """
jobs:
  s:
    runs-on: ubuntu-latest
    steps:
      - run: bash scripts/link.sh
      - run: bash scripts/../../outside.sh
""")
            res_safe = evaluator.analyze_workflow(self.root, safe_wf, source_kind='github')
            self.assertEqual([], res_safe['referencedLocalScripts'])
            self.assertFalse(res_safe['signals']['usesSudo'])
        finally:
            outside.unlink(missing_ok=True)

        # Dict subscript access like receipt["kind"] / cfg['docker'] must not false-positive as subprocess list args
        self._write('scripts/dict-only.py', 'x = receipt["kind"]\ny = cfg["docker"]\nz = cfg["sudo"]\n')
        dict_wf = self._write('.github/workflows/dict.yml', 'jobs:\n  d:\n    runs-on: ubuntu-latest\n    steps:\n      - run: python3 scripts/dict-only.py\n')
        res_dict = evaluator.analyze_workflow(self.root, dict_wf, source_kind='github')
        self.assertEqual('no-container-engine-required', res_dict['classification'])
        self.assertFalse(res_dict['signals']['requiresKindCluster'])
        self.assertFalse(res_dict['signals']['usesDockerCli'])
        self.assertFalse(res_dict['signals']['usesSudo'])

    def test_runs_on_mixed_os_matrix_flow_mapping_same_indent_and_inline_comments(self):
        # Mixed OS (ubuntu + windows) -> non-linux-runner-required
        mixed = self._write('.github/workflows/mixed.yml', """
jobs:
  linux:
    runs-on: ubuntu-latest # linux job
    steps:
      - run: echo "hash # not a comment" # inline comment: sudo docker run --privileged
  win:
    runs-on: windows-latest
    steps:
      - run: dotnet test
""")
        res_mixed = evaluator.analyze_workflow(self.root, mixed, source_kind='github')
        self.assertEqual('non-linux-runner-required', res_mixed['classification'])
        self.assertEqual(['windows-latest'], res_mixed['nonLinuxRunners'])
        self.assertEqual([], res_mixed['sameHostBlockers'])

        # Matrix expression resolved to macos-latest
        mat = self._write('.github/workflows/mat.yml', """
jobs:
  build:
    strategy:
      matrix:
        os: [ubuntu-24.04, macos-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - run: dotnet build
""")
        res_mat = evaluator.analyze_workflow(self.root, mat, source_kind='github')
        self.assertEqual('non-linux-runner-required', res_mat['classification'])
        self.assertEqual(['macos-latest'], res_mat['nonLinuxRunners'])

        # Flow-mapping runs-on: { group: ..., labels: [...] }
        flow = self._write('.github/workflows/flow.yml', """
jobs:
  a:
    runs-on: { group: private-pool, labels: [self-hosted, linux] }
    steps:
      - run: echo ok
""")
        res_flow = evaluator.analyze_workflow(self.root, flow, source_kind='github')
        self.assertEqual(['private-pool'], res_flow['runnerGroups'])
        self.assertIn('requires-dedicated-self-hosted-runner-group', res_flow['sameHostBlockers'])

        # Same-indent YAML sequence runs-on:\n- self-hosted
        seq = self._write('.github/workflows/seq.yml', """
jobs:
  a:
    runs-on:
    - self-hosted
    - linux
    steps:
      - run: echo ok
""")
        res_seq = evaluator.analyze_workflow(self.root, seq, source_kind='github')
        self.assertIn('requires-dedicated-self-hosted-runner-group', res_seq['sameHostBlockers'])

    def test_workspace_statuses_gitea_symlink_guards_and_cli_refusals(self):
        # Platform: no-container-engine-required
        self._write('.github/workflows/pure.yml', 'jobs:\n  b:\n    runs-on: ubuntu-24.04\n    steps:\n      - run: echo ok\n')
        # Repo 1: no workflows -> no-workflows-found
        (self.root / 'references/Empty.Repo').mkdir(parents=True)
        # Repo 2: gitea workflow -> requires-non-linux-runner
        self._write('references/Gitea.Repo/.gitea/workflows/mac.yml', 'jobs:\n  m:\n    runs-on: macos-latest\n    steps:\n      - run: echo ok\n')
        # Repo 3: forgejo workflow -> requires-rootless-engine-trial
        self._write('references/Forgejo.Repo/.forgejo/workflows/ci.yml', 'jobs:\n  c:\n    runs-on: ubuntu-latest\n    steps:\n      - run: docker info\n')
        # Repo 4: has-same-host-blockers (multi-blocker)
        self._write('references/Blocked.Repo/.github/workflows/blk.yml', 'jobs:\n  b:\n    runs-on: ubuntu-latest\n    steps:\n      - run: sudo apt-get install -y curl && ls /run/docker.sock\n')
        # Symlinked reference child is skipped and recorded
        target_dir = self.root / 'outside_ref'
        target_dir.mkdir()
        (self.root / 'references/Linked.Repo').symlink_to(target_dir, target_is_directory=True)

        report = evaluator.evaluate_workspace(self.root)
        summary = report['summary']
        self.assertEqual(5, summary['repositoriesScanned'])
        self.assertEqual(1, summary['forgejoWorkflowFiles'])
        self.assertEqual(1, summary['giteaWorkflowFiles'])
        self.assertEqual(2, summary['githubWorkflowFiles'])
        self.assertEqual(['Linked.Repo'], summary['skippedSymlinkedReferences'])
        self.assertEqual({'requires-host-docker-socket': 1, 'requires-host-sudo': 1}, summary['blockerWorkflowCounts'])

        by_repo = {r['repository']: r for r in report['repositories']}
        self.assertEqual('no-container-engine-required', by_repo['Hexalith.Platform']['summaryStatus'])
        self.assertEqual('no-workflows-found', by_repo['Empty.Repo']['summaryStatus'])
        self.assertEqual('requires-non-linux-runner', by_repo['Gitea.Repo']['summaryStatus'])
        self.assertTrue(by_repo['Gitea.Repo']['hasGiteaDirectory'])
        self.assertEqual(1, by_repo['Gitea.Repo']['giteaWorkflowCount'])
        self.assertEqual('requires-rootless-engine-trial', by_repo['Forgejo.Repo']['summaryStatus'])
        self.assertEqual('has-same-host-blockers', by_repo['Blocked.Repo']['summaryStatus'])

        # Symlinked workflow file fails closed
        ext_wf = self.root / 'outside.yml'
        ext_wf.write_text('jobs:\n  x:\n    runs-on: ubuntu-latest\n', encoding='utf-8')
        (self.root / '.github/workflows/sym.yml').symlink_to(ext_wf)
        with self.assertRaisesRegex(prepare.EvidenceError, '^symlink-in-workflow-path$'):
            evaluator.evaluate_workspace(self.root)
        (self.root / '.github/workflows/sym.yml').unlink()

        # CLI stdout mode works
        script = Path(__file__).resolve().parent / 'evaluate_same_host_jobs.py'
        stdout_run = subprocess.run(
            [sys.executable, str(script), '--project-root', str(self.root)],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(0, stdout_run.returncode, stdout_run.stderr)
        self.assertEqual(5, json.loads(stdout_run.stdout)['summary']['repositoriesScanned'])

        # CLI --output '' fails closed with constant refusal code
        empty_out = subprocess.run(
            [sys.executable, str(script), '--project-root', str(self.root), '--output', ''],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(2, empty_out.returncode)
        self.assertEqual('invalid-output-path', empty_out.stderr.strip())

        # CLI --output through symlink fails closed with constant refusal code
        out_link = self.root / 'out_link'
        out_link.symlink_to(target_dir, target_is_directory=True)
        sym_out = subprocess.run(
            [sys.executable, str(script), '--project-root', str(self.root), '--output', str(out_link / 'eval.json')],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(2, sym_out.returncode)
        self.assertEqual('symlink-in-output-path', sym_out.stderr.strip())

        # Missing project root fails closed with constant refusal code
        missing = subprocess.run(
            [sys.executable, str(script), '--project-root', str(self.root / 'does-not-exist')],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(2, missing.returncode)
        self.assertEqual('missing-project-root', missing.stderr.strip())

        # Symlinked references/ dir fails closed
        sym_root = self.root / 'sym_root'
        sym_root.mkdir()
        (sym_root / 'references').symlink_to(target_dir, target_is_directory=True)
        with self.assertRaisesRegex(prepare.EvidenceError, '^symlink-in-references-dir$'):
            evaluator.evaluate_workspace(sym_root)


if __name__ == '__main__':
    unittest.main()
