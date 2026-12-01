#!/usr/bin/env python3
"""Read-only, offline evaluation of repository CI workflows for Story 4.3 same-host placement.

Scans Hexalith.Platform and all direct references/* repositories for `.forgejo/workflows/`,
`.gitea/workflows/`, and `.github/workflows/` definitions, identifies container, privilege,
socket, Kubernetes, and OS requirements, and classifies each workflow for same-host rootless
runner feasibility.

This script performs no network, cluster, Forgejo, or host mutations and never authorizes
same-host placement, G1 relaxation, or cutover.
"""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import re
import subprocess
import sys

import prepare


WORKFLOW_SUFFIXES = ('.yml', '.yaml')
COMMIT_SHA_RE = re.compile(r'[0-9a-f]{40}([0-9a-f]{24})?')

RUNS_ON_RE = re.compile(r'^(\s*)runs-on:\s*(.*)$')
RUNNER_GROUP_RE = re.compile(r'^\s*group:\s*(.+)$')
FLOW_GROUP_RE = re.compile(r'(?:^|[{,\s])group\s*:\s*([^,}]+)')
FLOW_LABELS_RE = re.compile(r'(?:^|[{,\s])labels\s*:\s*(\[[^\]]*\]|[^,}]+)')
MATRIX_EXPR_RE = re.compile(r'\$\{\{\s*matrix\.([A-Za-z0-9_-]+)\s*\}\}')
LABELS_SELF_HOSTED_RE = re.compile(r'\bself-hosted\b', re.IGNORECASE)
NON_LINUX_RUNNER_RE = re.compile(r'\b(windows|macos)-[A-Za-z0-9_.-]+\b', re.IGNORECASE)

USES_BUILDS_REUSABLE_RE = re.compile(
    r'uses:\s*["\']?Hexalith/Hexalith\.Builds/\.github/workflows/([A-Za-z0-9_.-]+)\.ya?ml',
)
USES_DAPR_INIT_ACTION_RE = re.compile(
    r'uses:\s*["\']?(?:\./\.hexalith/builds-execution|\./references/Hexalith\.Builds|Hexalith/Hexalith\.Builds)/Github/dapr-init\b',
)
USES_INITIALIZE_APT_RE = re.compile(
    r'uses:\s*["\']?(?:\./\.hexalith/builds-execution|\./references/Hexalith\.Builds|Hexalith/Hexalith\.Builds)/Github/initialize-apt\b',
)
INTEGRATION_TEST_PROJECTS_RE = re.compile(
    r'^\s*integration-test-projects:\s*(?!["\']\s*["\']\s*$)(?!null\s*$)(?:\||>|\S)',
)
ASPIRE_PROJECT_INPUT_RE = re.compile(
    r'^\s*aspire-(?:test|browser)-project:\s*(?!["\']\s*["\']\s*$)(?!null\s*$)(?:\||>|\S)',
)

DOCKER_SOCK_RE = re.compile(
    r'/(?:var/)?run/docker\.sock\b'
    r'|unix:///(?:var/)?run/docker\.sock\b'
    r'|/(?:var/)?run/containerd/containerd\.sock\b'
    r'|/(?:var/)?run/crio/crio\.sock\b',
)
QEMU_BINFMT_RE = re.compile(r'docker/setup-qemu-action\b|tonistiigi/binfmt\b|\bbinfmt_misc\b')
KIND_CLUSTER_RE = re.compile(
    r'kubernetes-sigs/kind\b'
    r'|helm/kind-action\b'
    r'|\bkind\s+(?:create|delete|get|load|export)\b'
    r'|HEXALITH_PP_KIND\b'
    r'|(?<![A-Za-z0-9_)\]])\[\s*["\']kind["\']\s*,'
    r'|\bInvoke-Checked\s+["\']?kind["\']?(?:\s|$)',
    re.MULTILINE,
)
PRIVILEGED_FLAG_RE = re.compile(
    r'(?:^|\s)--privileged(?:=true)?(?:\s|$)'
    r'|^\s*privileged:\s*true\b'
    r'|(?:^|\s)--cap-add(?:=|\s)\S+'
    r'|(?:^|\s)--(?:pid|network|ipc)(?:=|\s+)host(?:\s|$)'
    r'|(?:^|\s)--device(?:=|\s)\S+'
    r'|(?:^|\s)--security-opt(?:=|\s+)(?:seccomp|apparmor)=unconfined(?:\s|$)',
    re.MULTILINE,
)
SUDO_COMMAND_RE = re.compile(
    r'(?:^|[;&|(\s{])sudo(?:\s|$)'
    r'|(?<![A-Za-z0-9_)\]])\[\s*["\']sudo["\']\s*,'
    r'|\bplaywright(?:\.ps1)?\s+install(?:-deps|\s+(?:[^\n]*\s)?--with-deps)\b'
    r'|(?:^|[;&|(\s{])apt-get\s+(?:[^\n;&|]*\s)?install\b',
    re.MULTILINE,
)

DAPR_INIT_CMD_RE = re.compile(r'(?:^|[;&|(\s])dapr\s+init\b', re.MULTILINE)
DOCKER_CMD_RE = re.compile(
    r'(?:^|[;&|(\s])docker\s+(?:info|ps|pull|run|build|buildx|login|network|volume|image|container|context|rm|exec|cp|compose)\b'
    r'|command\s+-v\s+docker\b'
    r'|(?<![A-Za-z0-9_)\]])\[\s*["\']docker["\']\s*,'
    r'|\bInvoke-Checked\s+["\']?docker["\']?(?:\s|$)',
    re.MULTILINE,
)
JOB_CONTAINER_YAML_RE = re.compile(
    r'^\s*(?:container|services):'
    r'|uses:\s*["\']?docker://'
    r'|docker/(?:build-push|setup-buildx|login)-action\b',
    re.MULTILINE,
)
KUBECTL_USAGE_RE = re.compile(r'azure/setup-kubectl\b|(?:^|[;&|(\s])kubectl(?:\s|$)', re.MULTILINE)
PUBLISH_CONTAINER_RE = re.compile(r'\bPublishContainer\b')
LOCAL_SCRIPT_CALL_RE = re.compile(
    r'(?:^|[;&|(\s"\'])(?:\./)?((?:scripts|tools|Tools|tests/tools|tests|eng)/[A-Za-z0-9_./-]+\.(?:sh|ps1|py))(?=$|[;&|)\s"\'])',
)


def _strip_inline_comment(line):
    in_single = False
    in_double = False
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if in_single:
            if ch == "'":
                if i + 1 < n and line[i + 1] == "'":
                    i += 2
                    continue
                in_single = False
        elif in_double:
            if ch == '\\' and i + 1 < n:
                i += 2
                continue
            if ch == '"':
                in_double = False
        else:
            if ch == "'":
                in_single = True
            elif ch == '"':
                in_double = True
            elif ch == '#' and (i == 0 or line[i - 1].isspace()):
                return line[:i].rstrip()
        i += 1
    return line


def _strip_comments(text):
    result = []
    for raw in text.splitlines():
        if raw.lstrip().startswith('#'):
            continue
        cleaned = _strip_inline_comment(raw)
        if cleaned.strip():
            result.append(cleaned)
    return result


def _has_symlink_component(path, stop_at):
    current = path
    while current != stop_at and current != current.parent:
        if current.is_symlink():
            return True
        current = current.parent
    return False


def _inspect_local_scripts(repo_root, lines):
    script_signals = {
        'dockerCli': False,
        'dockerSocket': False,
        'daprInit': False,
        'privilegedFlag': False,
        'publishContainer': False,
        'sudoCommand': False,
        'kindCluster': False,
        'qemuBinfmt': False,
        'kubectlBinary': False,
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
            rel_path = Path(rel)
            if rel_path.is_absolute() or '..' in rel_path.parts:
                continue
            raw_candidate = repo_root / rel_path
            if _has_symlink_component(raw_candidate, repo_root):
                continue
            candidate = raw_candidate.resolve()
            if repo_resolved not in candidate.parents or not candidate.is_file():
                continue
            script_signals['referencedScripts'].append(rel)
            script_body = '\n'.join(_strip_comments(candidate.read_text(encoding='utf-8', errors='replace')))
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
            if QEMU_BINFMT_RE.search(script_body):
                script_signals['qemuBinfmt'] = True
            if KUBECTL_USAGE_RE.search(script_body):
                script_signals['kubectlBinary'] = True
    script_signals['referencedScripts'].sort()
    return script_signals


def _clean_yaml_scalar(value):
    text = value.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in ("'", '"'):
        return text[1:-1].strip()
    return text


def _split_flow_list(text):
    inner = text.strip()
    if inner.startswith('[') and inner.endswith(']'):
        inner = inner[1:-1]
    return [_clean_yaml_scalar(part) for part in inner.split(',') if _clean_yaml_scalar(part)]


def _extract_matrix_values(lines):
    values = {}
    i = 0
    n = len(lines)
    while i < n:
        m = re.match(r'^(\s*)matrix:\s*$', lines[i])
        if not m:
            i += 1
            continue
        matrix_indent = len(m.group(1))
        i += 1
        while i < n:
            line = lines[i]
            indent = len(line) - len(line.lstrip(' '))
            if indent <= matrix_indent:
                break
            kv = re.match(r'^(\s*)([A-Za-z0-9_-]+):\s*(.*)$', line)
            if not kv:
                i += 1
                continue
            key_indent = len(kv.group(1))
            key = kv.group(2)
            val = kv.group(3).strip()
            if key == 'exclude':
                i += 1
                while i < n:
                    sub = lines[i]
                    sub_indent = len(sub) - len(sub.lstrip(' '))
                    if sub_indent < key_indent or (sub_indent == key_indent and not sub.lstrip().startswith('-')):
                        break
                    i += 1
                continue
            if key == 'include':
                i += 1
                while i < n:
                    sub = lines[i]
                    sub_indent = len(sub) - len(sub.lstrip(' '))
                    if sub_indent < key_indent or (sub_indent == key_indent and not sub.lstrip().startswith('-')):
                        break
                    inc_kv = re.match(r'^\s*(?:-\s*)?([A-Za-z0-9_-]+):\s*(\S.*)$', sub)
                    if inc_kv:
                        values.setdefault(inc_kv.group(1), []).append(_clean_yaml_scalar(inc_kv.group(2)))
                    i += 1
                continue
            if val.startswith('[') and val.endswith(']'):
                values.setdefault(key, []).extend(_split_flow_list(val))
                i += 1
            elif val:
                values.setdefault(key, []).append(_clean_yaml_scalar(val))
                i += 1
            else:
                i += 1
                while i < n:
                    sub = lines[i]
                    sub_indent = len(sub) - len(sub.lstrip(' '))
                    if sub_indent < key_indent or (sub_indent == key_indent and not sub.lstrip().startswith('-')):
                        break
                    item = re.match(r'^\s*-\s*(.+)$', sub)
                    if item:
                        values.setdefault(key, []).append(_clean_yaml_scalar(item.group(1)))
                    i += 1
    return values


def _extract_runs_on(lines):
    matrix_values = _extract_matrix_values(lines)
    runs_on = set()
    runner_groups = set()
    non_linux = set()
    uses_self_hosted = False

    def inspect_text(raw_value):
        nonlocal uses_self_hosted
        candidates = [raw_value]
        for match in MATRIX_EXPR_RE.finditer(raw_value):
            resolved = matrix_values.get(match.group(1), [])
            candidates.extend(resolved)
        for text in candidates:
            if LABELS_SELF_HOSTED_RE.search(text):
                uses_self_hosted = True
            for m in NON_LINUX_RUNNER_RE.finditer(text):
                non_linux.add(m.group(0).lower())

    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        match = RUNS_ON_RE.match(line)
        if not match:
            i += 1
            continue
        indent = len(match.group(1))
        value = match.group(2).strip()
        if value:
            if value.startswith('{') and value.endswith('}'):
                grp = FLOW_GROUP_RE.search(value)
                if grp:
                    runner_groups.add(_clean_yaml_scalar(grp.group(1)))
                    uses_self_hosted = True
                lbl = FLOW_LABELS_RE.search(value)
                if lbl:
                    for item in _split_flow_list(lbl.group(1)):
                        runs_on.add(item)
                        inspect_text(item)
                else:
                    runs_on.add(value)
                    inspect_text(value)
            else:
                runs_on.add(value)
                inspect_text(value)
            i += 1
            continue
        i += 1
        while i < n:
            child = lines[i]
            child_indent = len(child) - len(child.lstrip(' '))
            stripped = child.strip()
            if child_indent < indent or (child_indent == indent and not stripped.startswith('-')):
                break
            grp = RUNNER_GROUP_RE.match(child)
            if grp:
                runner_groups.add(_clean_yaml_scalar(grp.group(1)))
                uses_self_hosted = True
            else:
                runs_on.add(stripped)
            inspect_text(stripped)
            i += 1
    return sorted(runs_on), sorted(runner_groups), sorted(non_linux), uses_self_hosted


def _read_head_commit(repo_path):
    if not (repo_path / '.git').exists():
        return None
    try:
        completed = subprocess.run(
            ['git', '-C', str(repo_path), 'rev-parse', 'HEAD'],
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if completed.returncode != 0:
        return None
    sha = completed.stdout.strip()
    return sha if COMMIT_SHA_RE.fullmatch(sha) else None


def analyze_workflow(repo_root, workflow_path, *, source_kind):
    raw_bytes = workflow_path.read_bytes()
    raw_text = raw_bytes.decode('utf-8', errors='replace')
    lines = _strip_comments(raw_text)
    body = '\n'.join(lines)

    runs_on, runner_groups, non_linux, uses_self_hosted = _extract_runs_on(lines)

    builds_reusable = sorted({m.group(1) for m in USES_BUILDS_REUSABLE_RE.finditer(body)})
    uses_builds_domain_ci = any(w in ('domain-ci', 'domain-ci-v2') for w in builds_reusable)
    uses_builds_domain_release = 'domain-release' in builds_reusable
    has_integration_tests = any(INTEGRATION_TEST_PROJECTS_RE.match(line) for line in lines)
    has_aspire_project = any(ASPIRE_PROJECT_INPUT_RE.match(line) for line in lines)
    uses_dapr_init_action = bool(USES_DAPR_INIT_ACTION_RE.search(body))
    uses_initialize_apt = bool(USES_INITIALIZE_APT_RE.search(body))

    local_scripts = _inspect_local_scripts(repo_root, lines)

    requires_docker_socket = bool(DOCKER_SOCK_RE.search(body)) or local_scripts['dockerSocket']
    requires_qemu_binfmt = (
        bool(QEMU_BINFMT_RE.search(body))
        or local_scripts['qemuBinfmt']
        or uses_builds_domain_release
    )
    requires_kind_cluster = bool(KIND_CLUSTER_RE.search(body)) or local_scripts['kindCluster']
    declares_privileged = bool(PRIVILEGED_FLAG_RE.search(body)) or local_scripts['privilegedFlag']
    uses_sudo = (
        bool(SUDO_COMMAND_RE.search(body))
        or local_scripts['sudoCommand']
        or uses_initialize_apt
        or (uses_builds_domain_ci and has_aspire_project)
    )
    uses_kubectl = bool(KUBECTL_USAGE_RE.search(body)) or local_scripts['kubectlBinary']

    uses_dapr_init = (
        bool(DAPR_INIT_CMD_RE.search(body))
        or uses_dapr_init_action
        or local_scripts['daprInit']
        or (uses_builds_domain_ci and (has_integration_tests or has_aspire_project))
        or uses_builds_domain_release
    )
    uses_docker_cli = (
        bool(DOCKER_CMD_RE.search(body))
        or bool(JOB_CONTAINER_YAML_RE.search(body))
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
    elif non_linux:
        classification = 'non-linux-runner-required'
    elif uses_docker_cli or uses_dapr_init:
        classification = 'requires-rootless-engine-trial'
    else:
        classification = 'no-container-engine-required'

    rel_path = workflow_path.relative_to(repo_root).as_posix()
    return {
        'path': rel_path,
        'sha256': prepare.digest(raw_bytes),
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
    project_root = Path(project_root)
    prepare.require(project_root.is_dir(), 'missing-project-root')
    project_resolved = project_root.resolve()

    repos = [('Hexalith.Platform', project_resolved)]
    skipped_symlinked_references = []
    references_dir = project_resolved / 'references'
    if references_dir.is_symlink():
        raise prepare.EvidenceError('symlink-in-references-dir')
    if references_dir.is_dir():
        for child in sorted(references_dir.iterdir(), key=lambda p: p.name):
            if child.is_symlink():
                skipped_symlinked_references.append(child.name)
            elif child.is_dir():
                repos.append((child.name, child))

    repo_reports = []
    totals = {
        'repositoriesScanned': 0,
        'forgejoWorkflowFiles': 0,
        'giteaWorkflowFiles': 0,
        'githubWorkflowFiles': 0,
        'blockedForSameHost': 0,
        'requiresRootlessEngineTrial': 0,
        'noContainerEngineRequired': 0,
        'nonLinuxRunnerRequired': 0,
    }
    blocker_counts = {}

    for repo_name, repo_path in repos:
        totals['repositoriesScanned'] += 1
        repo_resolved = repo_path.resolve()
        workflows = []
        for source_kind, subdir in (
            ('forgejo', '.forgejo/workflows'),
            ('gitea', '.gitea/workflows'),
            ('github', '.github/workflows'),
        ):
            top_dir = repo_path / Path(subdir).parts[0]
            wf_dir = repo_path / subdir
            prepare.require(not top_dir.is_symlink() and not wf_dir.is_symlink(), 'symlink-in-workflow-path')
            if not wf_dir.is_dir():
                continue
            prepare.require(repo_resolved in wf_dir.resolve().parents, 'workflow-path-outside-repository')
            for wf in sorted(wf_dir.iterdir(), key=lambda p: p.name):
                if wf.suffix.lower() not in WORKFLOW_SUFFIXES:
                    continue
                prepare.require(not wf.is_symlink(), 'symlink-in-workflow-path')
                prepare.require(repo_resolved in wf.resolve().parents, 'workflow-path-outside-repository')
                if not wf.is_file():
                    continue
                entry = analyze_workflow(repo_resolved, wf, source_kind=source_kind)
                workflows.append(entry)
                if source_kind == 'forgejo':
                    totals['forgejoWorkflowFiles'] += 1
                elif source_kind == 'gitea':
                    totals['giteaWorkflowFiles'] += 1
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
        if not workflows:
            repo_status = 'no-workflows-found'
        elif any(wf['classification'] == 'blocked-for-same-host' for wf in workflows):
            repo_status = 'has-same-host-blockers'
        elif any(wf['classification'] == 'requires-rootless-engine-trial' for wf in workflows):
            repo_status = 'requires-rootless-engine-trial'
        elif any(wf['classification'] == 'non-linux-runner-required' for wf in workflows):
            repo_status = 'requires-non-linux-runner'
        else:
            repo_status = 'no-container-engine-required'

        repo_reports.append({
            'repository': repo_name,
            'headCommit': _read_head_commit(repo_resolved),
            'hasForgejoDirectory': (repo_resolved / '.forgejo').is_dir(),
            'hasGiteaDirectory': (repo_resolved / '.gitea').is_dir(),
            'forgejoWorkflowCount': sum(1 for wf in workflows if wf['sourceKind'] == 'forgejo'),
            'giteaWorkflowCount': sum(1 for wf in workflows if wf['sourceKind'] == 'gitea'),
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
            'skippedSymlinkedReferences': skipped_symlinked_references,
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
        out_path = None
        if args.output is not None:
            prepare.require(bool(args.output.strip()), 'invalid-output-path')
            out_path = Path(args.output).absolute()
            prepare.require(
                not any(p.is_symlink() for p in (out_path, *out_path.parents)),
                'symlink-in-output-path',
            )
        report = evaluate_workspace(Path(args.project_root))
        rendered = prepare.canonical(report)
        if out_path is not None:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_bytes(rendered)
        else:
            print(rendered.decode(), end='')
    except prepare.EvidenceError as err:
        sys.stderr.write(f'{err}\n')
        sys.exit(2)
    except (ValueError, OSError, UnicodeError, RecursionError):
        sys.stderr.write('same-host-job-evaluation-failed\n')
        sys.exit(2)


if __name__ == '__main__':
    main()
