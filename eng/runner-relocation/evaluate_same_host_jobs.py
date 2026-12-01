#!/usr/bin/env python3
"""Read-only, offline evaluation of repository CI workflows for Story 4.3 same-host placement.

Scans Hexalith.Platform and all direct references/* repositories for `.forgejo/workflows/`
and `.github/workflows/` definitions, identifies container/privilege/socket/Kubernetes/OS
requirements, and classifies each workflow for same-host rootless runner feasibility.

This script performs no network, cluster, Forgejo, or host mutations and never authorizes
same-host placement, G1 relaxation, or cutover.
"""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import re
import sys

import prepare


WORKFLOW_SUFFIXES = ('.yml', '.yaml')

RUNS_ON_RE = re.compile(r'^(\s*)runs-on:\s*(.*)$')
RUNNER_GROUP_RE = re.compile(r'^\s*group:\s*(.+)$')
LABELS_SELF_HOSTED_RE = re.compile(r'\bself-hosted\b', re.IGNORECASE)
NON_LINUX_RUNNER_RE = re.compile(r'\b(windows|macos)-[A-Za-z0-9_.-]+\b', re.IGNORECASE)

USES_BUILDS_REUSABLE_RE = re.compile(
    r'uses:\s*["\']?Hexalith/Hexalith\.Builds/\.github/workflows/([A-Za-z0-9_.-]+)\.yml',
)
USES_DAPR_INIT_ACTION_RE = re.compile(r'uses:\s*["\']?(?:\./\.hexalith/builds-execution|Hexalith/Hexalith\.Builds)/Github/dapr-init\b')
INTEGRATION_TEST_PROJECTS_RE = re.compile(r'^\s*integration-test-projects:\s*(?:\||>|\S)')
USES_INITIALIZE_APT_RE = re.compile(r'uses:\s*["\']?Hexalith/Hexalith\.Builds/Github/initialize-apt\b')

DOCKER_SOCK_RE = re.compile(r'/var/run/docker\.sock\b|unix:///var/run/docker\.sock')
QEMU_BINFMT_RE = re.compile(r'docker/setup-qemu-action\b|tonistiigi/binfmt\b|\bbinfmt_misc\b')
KIND_CLUSTER_RE = re.compile(r'kubernetes-sigs/kind\b|\bkind\s+(?:create|delete|get|load|export)\b|HEXALITH_PP_KIND\b')
PRIVILEGED_FLAG_RE = re.compile(r'(?:^|\s)--privileged(?:\s|$)|^\s*privileged:\s*true\b')
SUDO_COMMAND_RE = re.compile(r'(?:^|[;&|(\s{])sudo(?:\s|$)')

DAPR_INIT_CMD_RE = re.compile(r'(?:^|[;&|(\s])dapr\s+init\b')
DOCKER_CMD_RE = re.compile(
    r'(?:^|[;&|(\s])docker\s+(?:info|ps|pull|run|build|buildx|login|network|volume|image|container|context|rm|exec|cp|compose)\b'
    r'|command\s+-v\s+docker\b',
)
KUBECTL_USAGE_RE = re.compile(r'azure/setup-kubectl\b|(?:^|[;&|(\s])kubectl(?:\s|$)')
PUBLISH_CONTAINER_RE = re.compile(r'\bPublishContainer\b')
LOCAL_SCRIPT_CALL_RE = re.compile(r'(?:^|[;&|(\s])\./((?:scripts|tests/tools)/[A-Za-z0-9_./-]+\.(?:sh|ps1|py))\b')


def _strip_comment_lines(text):
    return [line for line in text.splitlines() if not line.lstrip().startswith('#')]


def _inspect_local_scripts(repo_root, lines):
    script_signals = {
        'dockerCli': False,
        'dockerSocket': False,
        'daprInit': False,
        'privilegedFlag': False,
        'publishContainer': False,
        'sudoCommand': False,
        'kindCluster': False,
        'referencedScripts': [],
    }
    seen = set()
    repo_resolved = repo_root.resolve()
    for line in lines:
        for match in LOCAL_SCRIPT_CALL_RE.finditer(line):
            rel = match.group(1)
            if rel in seen:
                continue
            seen.add(rel)
            candidate = (repo_root / rel).resolve()
            if repo_resolved not in candidate.parents or not candidate.is_file():
                continue
            script_signals['referencedScripts'].append(rel)
            script_lines = _strip_comment_lines(candidate.read_text(encoding='utf-8', errors='replace'))
            script_body = '\n'.join(script_lines)
            if DOCKER_CMD_RE.search(script_body):
                script_signals['dockerCli'] = True
            if DOCKER_SOCK_RE.search(script_body):
                script_signals['dockerSocket'] = True
            if DAPR_INIT_CMD_RE.search(script_body):
                script_signals['daprInit'] = True
            if PRIVILEGED_FLAG_RE.search(script_body):
                script_signals['privilegedFlag'] = True
            if PUBLISH_CONTAINER_RE.search(script_body):
                script_signals['publishContainer'] = True
            if SUDO_COMMAND_RE.search(script_body):
                script_signals['sudoCommand'] = True
            if KIND_CLUSTER_RE.search(script_body):
                script_signals['kindCluster'] = True
    script_signals['referencedScripts'].sort()
    return script_signals


def _extract_runs_on(lines):
    runs_on = set()
    runner_groups = set()
    non_linux = set()
    uses_self_hosted = False
    i = 0
    while i < len(lines):
        line = lines[i]
        match = RUNS_ON_RE.match(line)
        if not match:
            i += 1
            continue
        indent = len(match.group(1))
        value = match.group(2).strip()
        if value:
            runs_on.add(value)
            if LABELS_SELF_HOSTED_RE.search(value):
                uses_self_hosted = True
            for m in NON_LINUX_RUNNER_RE.finditer(value):
                non_linux.add(m.group(0).lower())
            i += 1
            continue
        i += 1
        while i < len(lines):
            child = lines[i]
            if not child.strip():
                i += 1
                continue
            child_indent = len(child) - len(child.lstrip(' '))
            if child_indent <= indent:
                break
            stripped = child.strip()
            grp = RUNNER_GROUP_RE.match(child)
            if grp:
                runner_groups.add(grp.group(1).strip())
                uses_self_hosted = True
            else:
                runs_on.add(stripped)
            if LABELS_SELF_HOSTED_RE.search(stripped):
                uses_self_hosted = True
            for m in NON_LINUX_RUNNER_RE.finditer(stripped):
                non_linux.add(m.group(0).lower())
            i += 1
    return sorted(runs_on), sorted(runner_groups), sorted(non_linux), uses_self_hosted


def analyze_workflow(repo_root, workflow_path, *, source_kind):
    raw_text = workflow_path.read_text(encoding='utf-8', errors='replace')
    lines = _strip_comment_lines(raw_text)
    body = '\n'.join(lines)

    runs_on, runner_groups, non_linux, uses_self_hosted = _extract_runs_on(lines)

    builds_reusable = sorted({m.group(1) for m in USES_BUILDS_REUSABLE_RE.finditer(body)})
    uses_builds_domain_ci = any(w in ('domain-ci', 'domain-ci-v2') for w in builds_reusable)
    uses_builds_domain_release = 'domain-release' in builds_reusable
    has_integration_tests = any(INTEGRATION_TEST_PROJECTS_RE.match(line) for line in lines)
    uses_dapr_init_action = bool(USES_DAPR_INIT_ACTION_RE.search(body))
    uses_initialize_apt = bool(USES_INITIALIZE_APT_RE.search(body))

    local_scripts = _inspect_local_scripts(repo_root, lines)

    requires_docker_socket = bool(DOCKER_SOCK_RE.search(body)) or local_scripts['dockerSocket']
    requires_qemu_binfmt = bool(QEMU_BINFMT_RE.search(body)) or uses_builds_domain_release
    requires_kind_cluster = bool(KIND_CLUSTER_RE.search(body)) or local_scripts['kindCluster']
    declares_privileged = bool(PRIVILEGED_FLAG_RE.search(body)) or local_scripts['privilegedFlag']
    uses_sudo = bool(SUDO_COMMAND_RE.search(body)) or local_scripts['sudoCommand'] or uses_initialize_apt
    uses_kubectl = bool(KUBECTL_USAGE_RE.search(body))

    uses_dapr_init = (
        bool(DAPR_INIT_CMD_RE.search(body))
        or uses_dapr_init_action
        or local_scripts['daprInit']
        or (uses_builds_domain_ci and has_integration_tests)
        or uses_builds_domain_release
    )
    uses_docker_cli = (
        bool(DOCKER_CMD_RE.search(body))
        or local_scripts['dockerCli']
        or uses_dapr_init
    )
    uses_publish_container = bool(PUBLISH_CONTAINER_RE.search(body)) or local_scripts['publishContainer']

    blockers = []
    if requires_docker_socket:
        blockers.append('requires-host-docker-socket')
    if requires_qemu_binfmt:
        blockers.append('requires-qemu-binfmt-privilege')
    if requires_kind_cluster:
        blockers.append('requires-disposable-kind-cluster')
    if declares_privileged:
        blockers.append('declares-privileged-execution')
    if uses_sudo:
        blockers.append('requires-host-sudo')
    if uses_self_hosted:
        blockers.append('requires-dedicated-self-hosted-runner-group')

    if blockers:
        classification = 'blocked-for-same-host'
    elif non_linux and not any('ubuntu' in r.lower() or 'linux' in r.lower() for r in runs_on):
        classification = 'non-linux-runner-required'
    elif uses_docker_cli or uses_dapr_init:
        classification = 'requires-rootless-engine-trial'
    else:
        classification = 'no-container-engine-required'

    rel_path = workflow_path.relative_to(repo_root).as_posix()
    return {
        'path': rel_path,
        'sourceKind': source_kind,
        'runsOn': runs_on,
        'runnerGroups': runner_groups,
        'nonLinuxRunners': non_linux,
        'buildsReusableWorkflows': builds_reusable,
        'referencedLocalScripts': local_scripts['referencedScripts'],
        'signals': {
            'requiresDockerSocket': requires_docker_socket,
            'requiresQemuBinfmt': requires_qemu_binfmt,
            'requiresKindCluster': requires_kind_cluster,
            'declaresPrivileged': declares_privileged,
            'usesSudo': uses_sudo,
            'usesSelfHostedRunner': uses_self_hosted,
            'usesKubectlBinary': uses_kubectl,
            'usesDaprInit': uses_dapr_init,
            'usesDockerCli': uses_docker_cli,
            'usesPublishContainer': uses_publish_container,
        },
        'sameHostBlockers': blockers,
        'classification': classification,
    }


def evaluate_workspace(project_root):
    project_root = Path(project_root).resolve()
    repos = [('Hexalith.Platform', project_root)]
    references_dir = project_root / 'references'
    if references_dir.is_dir():
        for child in sorted(references_dir.iterdir(), key=lambda p: p.name):
            if child.is_dir() and not child.is_symlink():
                repos.append((child.name, child))

    repo_reports = []
    totals = {
        'repositoriesScanned': 0,
        'forgejoWorkflowFiles': 0,
        'githubWorkflowFiles': 0,
        'blockedForSameHost': 0,
        'requiresRootlessEngineTrial': 0,
        'noContainerEngineRequired': 0,
        'nonLinuxRunnerRequired': 0,
    }
    blocker_counts = {}

    for repo_name, repo_path in repos:
        totals['repositoriesScanned'] += 1
        workflows = []
        for source_kind, subdir in (('forgejo', '.forgejo/workflows'), ('github', '.github/workflows')):
            wf_dir = repo_path / subdir
            if not wf_dir.is_dir():
                continue
            for wf in sorted(wf_dir.iterdir(), key=lambda p: p.name):
                if wf.is_file() and wf.suffix.lower() in WORKFLOW_SUFFIXES:
                    entry = analyze_workflow(repo_path, wf, source_kind=source_kind)
                    workflows.append(entry)
                    if source_kind == 'forgejo':
                        totals['forgejoWorkflowFiles'] += 1
                    else:
                        totals['githubWorkflowFiles'] += 1
                    cls = entry['classification']
                    if cls == 'blocked-for-same-host':
                        totals['blockedForSameHost'] += 1
                    elif cls == 'requires-rootless-engine-trial':
                        totals['requiresRootlessEngineTrial'] += 1
                    elif cls == 'non-linux-runner-required':
                        totals['nonLinuxRunnerRequired'] += 1
                    else:
                        totals['noContainerEngineRequired'] += 1
                    for blocker in entry['sameHostBlockers']:
                        blocker_counts[blocker] = blocker_counts.get(blocker, 0) + 1

        repo_blockers = sorted({b for wf in workflows for b in wf['sameHostBlockers']})
        if any(wf['classification'] == 'blocked-for-same-host' for wf in workflows):
            repo_status = 'has-same-host-blockers'
        elif any(wf['classification'] == 'requires-rootless-engine-trial' for wf in workflows):
            repo_status = 'requires-rootless-engine-trial'
        elif any(wf['classification'] == 'non-linux-runner-required' for wf in workflows):
            repo_status = 'requires-non-linux-runner'
        else:
            repo_status = 'no-container-engine-required'

        repo_reports.append({
            'repository': repo_name,
            'hasForgejoDirectory': (repo_path / '.forgejo').is_dir(),
            'forgejoWorkflowCount': sum(1 for wf in workflows if wf['sourceKind'] == 'forgejo'),
            'githubWorkflowCount': sum(1 for wf in workflows if wf['sourceKind'] == 'github'),
            'summaryStatus': repo_status,
            'distinctSameHostBlockers': repo_blockers,
            'workflows': workflows,
        })

    report = {
        'schemaVersion': 1,
        'story': '4.3',
        'capturedAt': datetime.now(timezone.utc).isoformat(),
        'scope': (
            'Read-only static evaluation of checked-in workflow requirements across '
            'Hexalith.Platform and direct references/* submodules for Story 4.3 '
            'same-host placement assessment.'
        ),
        'signed': False,
        'remoteMutationPerformed': False,
        'g1SeparateHostRequirementSatisfied': False,
        'sameHostQualificationComplete': False,
        'liveForgejoWorkflowCompatibilityVerified': False,
        'cutoverAuthorized': False,
        'operationalAcceptance': False,
        'summary': {
            **totals,
            'blockerWorkflowCounts': dict(sorted(blocker_counts.items())),
        },
        'repositories': repo_reports,
    }
    prepare.no_sensitive_fields(report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-root', default=str(prepare.PROJECT),
                        help='Platform repository root to evaluate')
    parser.add_argument('--output', default=None, help='Optional output JSON file path')
    args = parser.parse_args()

    try:
        root = Path(args.project_root)
        prepare.require(root.is_dir(), 'missing-project-root')
        report = evaluate_workspace(root)
        rendered = prepare.canonical(report)
        if args.output:
            out_path = Path(args.output)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_bytes(rendered)
        else:
            print(rendered.decode(), end='')
    except (ValueError, OSError, UnicodeError, RecursionError):
        sys.stderr.write('Same-host job evaluation failed closed.\n')
        sys.exit(2)


if __name__ == '__main__':
    main()
