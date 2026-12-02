#!/usr/bin/env python3
"""Fail-closed offline evidence bundle verifier for Story 4.3 (Forgejo runner relocation).

Verifies SSH signatures, trust/verifier digest stability, schema completeness,
chronology, cross-artifact bindings, and Story 4.3 stop conditions. Passing checks
prove signature and internal consistency only; they never authorize live mutation
or establish operational acceptance.
"""
from datetime import datetime, timezone
import ipaddress
import json
from pathlib import Path
import re
import subprocess

import prepare
import probe_isolation


REQUIRED_JOB_STEPS = (
    'checkout',
    'dependency-restore',
    'build',
    'unit-tests',
    'container-build',
    'digest-push-pull',
)
REQUIRED_NON_CORESIDENCY_CHECKS = (
    'not-node1',
    'not-designated-cluster-node',
    'no-staging-or-production-executor',
    'no-recovery-executor',
    'no-module-code-sandbox',
)
REQUIRED_SAME_HOST_NON_CORESIDENCY_CHECKS = (
    'no-staging-or-production-executor',
    'no-recovery-executor',
    'no-module-code-sandbox',
)
ALLOWED_PLACEMENT_MODES = ('separate-host', 'same-host-rootless')
ALLOWED_ROOTLESS_ENGINES = ('rootless-podman', 'rootless-docker')
SAME_HOST_PROPOSAL_PATH = Path(
    '_bmad-output/planning-artifacts/sprint-change-proposal-2026-12-01-forgejo-runner-same-host-rootless.md',
)
REQUIRED_SAME_HOST_ROOTLESS_CHECKS = (
    'dedicated-non-root-os-user',
    'no-privileged-or-runtime-group-membership',
    'dedicated-rootless-container-engine',
    'no-privileged-containers-or-escalation',
    'no-host-container-runtime-socket-access',
    'systemd-cgroup-resource-quotas-enforced',
    'host-cluster-egress-denies-enforced',
    'scoped-forgejo-workflow-allowlist-enforced',
)
PROHIBITED_SAME_HOST_GROUPS = {
    '0', 'root', 'sudo', 'wheel', 'admin', 'docker', 'containerd', 'crio',
    'cri-o', 'kube', 'kubernetes', 'k8s', 'microk8s', 'libvirt', 'lxc', 'lxd',
    'incus', 'incus-admin', 'kvm', 'adm', 'shadow', 'disk', 'kmem', 'mem',
    'systemd-journal',
}
MAX_LINUX_UGID = 2**32 - 1
VALID_SAME_HOST_CLASSIFICATIONS = {
    'no-container-engine-required',
    'requires-rootless-engine-trial',
    'non-linux-runner-required',
    'blocked-for-same-host',
}
ALLOWLISTABLE_SAME_HOST_CLASSIFICATIONS = {
    'no-container-engine-required',
    'requires-rootless-engine-trial',
}
FORBIDDEN_SAME_HOST_TRIGGERS = {
    'pull_request_target',
    'pull-request-target',
    'untrusted-pull-request',
    'fork-pull-request',
}
LOOPBACK_IPS = {'127.0.0.1', '::1'}
API_ROUTE_CATEGORIES = {'control-plane-endpoint', 'api-ipv4-or-ipv6'}
REQUIRED_HARDENING_CHECKS = (
    'host-encryption',
    'os-patching',
    'audit-logging',
    'container-isolation-mode',
    'named-operator-access-only',
)
REQUIRED_ROUTE_CATEGORIES = (
    'control-plane-endpoint',
    'dns-alias-and-answers',
    'api-ipv4-or-ipv6',
    'load-balancer-or-vip',
    'node-address',
    'service-cidr',
    'pod-cidr',
    'management-bastion-or-tunnel',
    'proxy-path',
)
MANDATORY_CONCRETE_ROUTE_CATEGORIES = {
    'control-plane-endpoint',
    'node-address',
    'service-cidr',
    'pod-cidr',
}
REQUIRED_PROBE_TYPES = ('api-discovery', 'namespace-listing', 'service-access')
ALLOWED_REFUSAL_OUTCOMES = {
    'connection-refused',
    'network-unreachable',
    'host-unreachable',
    'reset-by-firewall',
} | probe_isolation.AUDIT_SUPPLEMENT_REQUIRED_OUTCOMES
AUDIT_SUPPLEMENT_REQUIRED_OUTCOMES = probe_isolation.AUDIT_SUPPLEMENT_REQUIRED_OUTCOMES
ALLOWED_AUDIT_ACTIONS = {'deny', 'drop', 'reject', 'blocked'}
REQUIRED_ABSENT_CREDENTIAL_CHECKS = (
    'no-serviceaccount-token-mount',
    'no-kubeconfig-mount-or-file',
    'no-cluster-credential-env-vars',
    'no-cloud-cluster-credentials',
)
NORMAL_TRIGGERS = {'push', 'pull_request', 'schedule', 'release', 'tag'}
RESERVED_CLUSTER_IDENTITIES = {'node1', '192.168.1.30'}
GIT_SHA_RE = re.compile(r'[0-9a-f]{40}([0-9a-f]{24})?')
WORKFLOW_PATH_RE = re.compile(
    r'\.(forgejo|gitea|github)/workflows/[A-Za-z0-9_][A-Za-z0-9._-]{0,127}\.(?:[Yy][Aa]?[Mm][Ll])',
)

STAGE_FILES = {
    'target-placement': (
        'source-baseline.json',
        'administrator-decisions.json',
        'target-host-attestation.json',
    ),
    'pre-cutover': (
        'source-baseline.json',
        'administrator-decisions.json',
        'target-host-attestation.json',
        'external-runner-job-matrix.json',
        'cluster-isolation-proof.json',
    ),
    'post-cutover': (
        'source-baseline.json',
        'administrator-decisions.json',
        'target-host-attestation.json',
        'external-runner-job-matrix.json',
        'cluster-isolation-proof.json',
        'disable-scheduling-checkpoint.json',
    ),
    'final': (
        'source-baseline.json',
        'administrator-decisions.json',
        'target-host-attestation.json',
        'external-runner-job-matrix.json',
        'cluster-isolation-proof.json',
        'disable-scheduling-checkpoint.json',
        'revoke-credentials-checkpoint.json',
        'delete-resources-checkpoint.json',
        'delete-namespace-checkpoint.json',
        'source-removal.json',
        'runner-relocation-result.json',
    ),
}


def _nonempty_str(value):
    return isinstance(value, str) and bool(value.strip())


def _normalize_host_or_ip(value):
    """Strip whitespace and normalize IPv4/IPv6/IPv4-mapped/CIDR host strings."""
    if not isinstance(value, str):
        return ''
    text = value.strip()
    if text.startswith('[') and text.endswith(']'):
        text = text[1:-1].strip()
    return _extract_ip_or_none(text) or text.lower().rstrip('.')


def _extract_ip_or_none(value):
    if not isinstance(value, str):
        return None
    text = value.strip()
    if text.startswith('[') and text.endswith(']'):
        text = text[1:-1].strip()
    try:
        ip_obj = ipaddress.ip_interface(text).ip if '/' in text else ipaddress.ip_address(text)
        if isinstance(ip_obj, ipaddress.IPv6Address) and ip_obj.ipv4_mapped is not None:
            ip_obj = ip_obj.ipv4_mapped
        return str(ip_obj).partition('%')[0]
    except ValueError:
        return None


def _unique_identifiers(values, reason):
    prepare.require(
        isinstance(values, list) and bool(values)
        and all(prepare.identifier(v) for v in values)
        and len(set(values)) == len(values),
        reason,
    )
    return values


def _check_named_passed_checks(entries, required_names, missing_reason, failed_reason):
    prepare.require(isinstance(entries, list) and bool(entries), missing_reason)
    seen = set()
    for entry in entries:
        prepare.require(isinstance(entry, dict), missing_reason)
        name = entry.get('check')
        prepare.require(prepare.identifier(name) and name not in seen, missing_reason)
        prepare.require(entry.get('passed') is True, failed_reason)
        prepare.require(prepare.sha(entry.get('evidenceSha256')), failed_reason)
        seen.add(name)
    prepare.require(set(required_names) <= seen, missing_reason)


def validate_baseline(baseline):
    prepare.require(baseline.get('accepted') is True, 'baseline-not-accepted')
    source = baseline.get('source')
    prepare.source_identity(source)

    # Require non-empty valid clusterNodes
    nodes = source.get('clusterNodes')
    prepare.require(isinstance(nodes, list) and bool(nodes), 'missing-baseline-cluster-nodes')
    for node in nodes:
        prepare.require(
            isinstance(node, dict)
            and prepare.identifier(node.get('name'))
            and prepare.identifier(node.get('uid')),
            'invalid-baseline-cluster-node',
        )
        addrs = node.get('addresses')
        prepare.require(isinstance(addrs, list) and bool(addrs), 'invalid-baseline-cluster-node')
        node_ips = set()
        for addr in addrs:
            if isinstance(addr, dict):
                address = addr.get('address')
                address_type = addr.get('type')
            else:
                address, address_type = addr, None
            prepare.require(_nonempty_str(address), 'invalid-baseline-cluster-node')
            ip = _extract_ip_or_none(address)
            if address_type in ('InternalIP', 'ExternalIP'):
                prepare.require(ip is not None, 'invalid-baseline-cluster-node')
            if ip is not None:
                node_ips.add(ip)
        prepare.require(bool(node_ips), 'missing-baseline-cluster-node-ip')

    # Require non-empty valid imageDigests
    digests = source['deployment'].get('imageDigests')
    prepare.require(
        isinstance(digests, list) and bool(digests) and all(prepare.oci_digest(d) for d in digests),
        'missing-baseline-image-digests',
    )

    # Require non-empty valid storageClaims (fail closed on malformed entries)
    claims = source.get('storageClaims')
    prepare.require(isinstance(claims, list) and bool(claims), 'missing-baseline-storage-claims')
    seen_claim_uids = set()
    seen_volume_uids = set()
    for claim in claims:
        prepare.require(
            isinstance(claim, dict)
            and prepare.identifier(claim.get('name'))
            and prepare.identifier(claim.get('uid'))
            and claim['uid'] not in seen_claim_uids,
            'invalid-baseline-storage-claim',
        )
        prepare.require(
            prepare.identifier(claim.get('volumeName')) and prepare.identifier(claim.get('volumeUid'))
            and claim['volumeUid'] not in seen_volume_uids
            and claim.get('reclaimPolicy') in ('Delete', 'Retain', 'Recycle'),
            'invalid-baseline-storage-volume',
        )
        seen_claim_uids.add(claim['uid'])
        seen_volume_uids.add(claim['volumeUid'])

    sa = source.get('serviceAccount')
    prepare.require(
        isinstance(sa, dict) and sa.get('name') == 'forgejo-runner' and prepare.identifier(sa.get('uid')),
        'invalid-baseline-serviceaccount',
    )
    for field, kinds in (
        ('runnerOwnedConfigMaps', ('ConfigMap',)),
        ('runnerOwnedSecrets', ('Secret',)),
        ('runnerOwnedRbac', ('Role', 'RoleBinding', 'ClusterRole', 'ClusterRoleBinding')),
    ):
        items = source.get(field)
        prepare.require(isinstance(items, list), f'invalid-baseline-{field}')
        if field in ('runnerOwnedConfigMaps', 'runnerOwnedSecrets'):
            prepare.require(bool(items), f'invalid-baseline-{field}')
        seen = set()
        for entry in items:
            prepare.require(
                isinstance(entry, dict)
                and entry.get('kind') in kinds
                and prepare.identifier(entry.get('name'))
                and prepare.identifier(entry.get('uid'))
                and entry['uid'] not in seen,
                f'invalid-baseline-{field}',
            )
            seen.add(entry['uid'])
    credential_ids = source.get('runnerSpecificCredentialIds')
    prepare.require(
        isinstance(credential_ids, list) and all(prepare.identifier(cred) for cred in credential_ids)
        and len(set(credential_ids)) == len(credential_ids)
        and source['registeredRunnerId'] not in credential_ids,
        'invalid-source-credential-inventory',
    )


def validate_decisions(decisions, baseline, baseline_hash, *, project=prepare.PROJECT):
    prepare.require(
        prepare.sha(baseline_hash) and decisions.get('sourceBaselineSha256') == baseline_hash,
        'unapproved-baseline-bytes',
    )
    prepare.require(decisions.get('accepted') is True, 'decisions-not-accepted')
    prepare.require(
        prepare.timestamp(baseline['capturedAt']) <= prepare.timestamp(decisions['capturedAt']),
        'decisions-precede-baseline',
    )
    _unique_identifiers(decisions.get('operatorIds'), 'missing-approved-operators')
    phases = decisions.get('approvedPhases')
    prepare.require(
        isinstance(phases, list) and bool(phases)
        and all(p in prepare.PHASES for p in phases)
        and len(set(phases)) == len(phases),
        'invalid-approved-phases',
    )
    window = decisions.get('cutoverWindow')
    prepare.require(
        isinstance(window, dict)
        and prepare.timestamp(window.get('startsAt')) < prepare.timestamp(window.get('endsAt')),
        'invalid-cutover-window',
    )
    limit = decisions.get('checkpointMaxAgeSeconds')
    prepare.require(type(limit) is int and 0 < limit <= 60, 'invalid-checkpoint-age-limit')

    # Decision 1: Placement mode, host/VM owner, hardening, patching/encryption/backup, network zone
    placement_mode = decisions.get('placementMode', 'separate-host')
    prepare.require(placement_mode in ALLOWED_PLACEMENT_MODES, 'invalid-placement-mode')
    if placement_mode == 'separate-host':
        prepare.require(decisions.get('sameHostException') is None, 'unexpected-same-host-exception')
    else:
        same_host = decisions.get('sameHostException')
        prepare.require(isinstance(same_host, dict), 'missing-same-host-exception-approval')
        prepare.require(prepare.identifier(same_host.get('approvalReference')), 'missing-same-host-approval-reference')
        prepare.require(prepare.sha(same_host.get('approvalDocumentSha256')), 'missing-same-host-approval-digest')
        project_root = Path(project)
        proposal_file = project_root / SAME_HOST_PROPOSAL_PATH
        cur = project_root
        proposal_symlink = False
        for part in SAME_HOST_PROPOSAL_PATH.parts:
            cur = cur / part
            if cur.is_symlink():
                proposal_symlink = True
                break
        try:
            proposal_valid = (
                not proposal_symlink
                and proposal_file.is_file()
                and same_host['approvalDocumentSha256'] == prepare.file_digest(proposal_file)
            )
        except OSError:
            proposal_valid = False
        prepare.require(proposal_valid, 'unapproved-same-host-exception-document')
        os_user = same_host.get('dedicatedOsUser')
        prepare.require(prepare.identifier(os_user) and os_user.lower() != 'root', 'invalid-same-host-os-user')
        prepare.require(
            same_host.get('rootlessContainerEngine') in ALLOWED_ROOTLESS_ENGINES,
            'invalid-rootless-container-engine',
        )
        prepare.require(
            prepare.identifier(same_host.get('resourceQuotaPolicyReference')),
            'missing-resource-quota-policy',
        )
        prepare.require(
            prepare.identifier(same_host.get('workflowAllowlistReference')),
            'missing-workflow-allowlist-policy',
        )
        prepare.require(
            prepare.sha(same_host.get('workflowEvaluationSha256')),
            'missing-workflow-evaluation-digest',
        )
        prepare.require(same_host.get('blockedWorkflowsExcluded') is True, 'blocked-workflows-not-excluded')
        prepare.require(same_host.get('untrustedPullRequestsExcluded') is True, 'untrusted-prs-not-excluded')

    for field in (
        'hostOwner', 'targetHostId', 'hardeningPolicyReference',
        'patchingEncryptionBackupPolicyReference', 'networkZone',
    ):
        prepare.require(prepare.identifier(decisions.get(field)), f'missing-decision-{field}')

    # Decision 2: Egress policy and cluster route deny inventory
    prepare.require(prepare.identifier(decisions.get('egressPolicyReference')), 'missing-decision-egress')
    prepare.require(prepare.sha(decisions.get('clusterRouteInventorySha256')), 'missing-route-inventory-digest')

    # Decision 3: Labels/capabilities and approved repository/job matrix
    val_label = decisions.get('validationLabel')
    prepare.require(prepare.identifier(val_label), 'missing-validation-label')
    prod_labels = _unique_identifiers(decisions.get('productionLabels'), 'missing-production-labels')
    prepare.require(val_label not in prod_labels, 'validation-and-production-label-overlap')
    matrix = decisions.get('approvedJobMatrix')
    prepare.require(isinstance(matrix, list) and bool(matrix), 'missing-approved-job-matrix')
    seen_repos = set()
    for item in matrix:
        prepare.require(isinstance(item, dict), 'invalid-approved-job-matrix')
        repo = item.get('repository')
        prepare.require(prepare.repo_ref(repo) and repo not in seen_repos, 'invalid-approved-job-matrix')
        prepare.require(prepare.repo_ref(item.get('branchOrRef')), 'invalid-approved-job-matrix')
        steps = item.get('requiredSteps')
        prepare.require(
            isinstance(steps, list)
            and all(prepare.identifier(s) for s in steps)
            and set(REQUIRED_JOB_STEPS) <= set(steps),
            'incomplete-required-job-steps',
        )
        seen_repos.add(repo)

    # Decision 4: Pinned runner/runtime artifacts and secret-store enrollment/rotation
    prepare.require(
        prepare.identifier(decisions.get('secretStoreEnrollmentRotationReference')),
        'missing-secret-store-procedure',
    )
    for field in ('runnerVersion', 'runtimeVersion'):
        prepare.require(prepare.identifier(decisions.get(field)), f'missing-{field}')
    for field in ('runnerArtifactSha256', 'runtimeArtifactSha256'):
        prepare.require(prepare.sha(decisions.get(field)), f'missing-{field}')

    # Decision 5: Cache migration policy and storage erasure/residual procedure
    cache_policy = decisions.get('cachePolicy')
    prepare.require(
        cache_policy in ('disposable', 'approved-scanned-exception'),
        'invalid-cache-policy',
    )
    if cache_policy == 'approved-scanned-exception':
        prepare.require(
            prepare.identifier(decisions.get('cacheMigrationExceptionReference')),
            'missing-cache-migration-exception',
        )
    prepare.require(
        prepare.identifier(decisions.get('storageEraseAndResidualCheckReference')),
        'missing-storage-erasure-procedure',
    )


def _cluster_forbidden_identities(baseline):
    forbidden = {_normalize_host_or_ip(v) for v in RESERVED_CLUSTER_IDENTITIES}
    for node in baseline.get('source', {}).get('clusterNodes') or []:
        if isinstance(node, dict):
            for key in ('name', 'uid'):
                if isinstance(node.get(key), str):
                    forbidden.add(_normalize_host_or_ip(node[key]))
            for addr in node.get('addresses') or []:
                raw = addr.get('address') if isinstance(addr, dict) else addr
                if isinstance(raw, str):
                    forbidden.add(_normalize_host_or_ip(raw))
    return forbidden


def _baseline_node_ips(baseline):
    ips = set()
    for node in baseline.get('source', {}).get('clusterNodes') or []:
        if isinstance(node, dict):
            for addr in node.get('addresses') or []:
                raw = addr.get('address') if isinstance(addr, dict) else addr
                ip_norm = _extract_ip_or_none(raw)
                if ip_norm is not None:
                    ips.add(ip_norm)
    return ips


def _normalize_repo_key(repo_name):
    """Normalize repository references such as Hexalith.Folders or hexalith/folders."""
    prepare.require(isinstance(repo_name, str) and bool(repo_name.strip()), 'invalid-same-host-evaluation')
    text = repo_name.strip().lower()
    if '/' in text:
        parts = text.split('/')
        prepare.require(len(parts) == 2 and parts[0] == 'hexalith', 'unapproved-repo-org')
        tail = parts[1]
    else:
        tail = text
    if tail.startswith('hexalith.'):
        tail = tail[len('hexalith.'):]
    prepare.require(bool(tail), 'invalid-same-host-evaluation')
    return tail


def _index_same_host_evaluation(evaluation, *, max_captured_at=None):
    prepare.require(
        isinstance(evaluation, dict)
        and type(evaluation.get('schemaVersion')) is int
        and evaluation['schemaVersion'] == 1
        and evaluation.get('story') == '4.3'
        and isinstance(evaluation.get('repositories'), list)
        and bool(evaluation['repositories']),
        'invalid-same-host-evaluation',
    )
    prepare.no_sensitive_fields(evaluation)
    eval_captured = prepare.timestamp(evaluation.get('capturedAt'))
    if max_captured_at is not None:
        prepare.require(eval_captured <= max_captured_at, 'same-host-evaluation-after-decisions')
    summary = evaluation.get('summary')
    if summary is not None:
        prepare.require(isinstance(summary, dict), 'invalid-same-host-evaluation')
        skipped = summary.get('skippedSymlinkedReferences')
        if skipped is not None:
            prepare.require(isinstance(skipped, list) and not skipped, 'incomplete-same-host-evaluation')
    index = {}
    seen_repo_keys = {}
    for repo_entry in evaluation['repositories']:
        prepare.require(isinstance(repo_entry, dict), 'invalid-same-host-evaluation')
        repo_name = repo_entry.get('repository')
        prepare.require(prepare.repo_ref(repo_name), 'invalid-same-host-evaluation')
        norm_key = _normalize_repo_key(repo_name)
        prepare.require(norm_key not in seen_repo_keys, 'ambiguous-same-host-evaluation-repo')
        seen_repo_keys[norm_key] = repo_name
        workflows = repo_entry.get('workflows')
        prepare.require(isinstance(workflows, list), 'invalid-same-host-evaluation')
        for wf in workflows:
            prepare.require(isinstance(wf, dict), 'invalid-same-host-evaluation')
            wf_path = wf.get('path')
            wf_sha = wf.get('sha256')
            blockers = wf.get('sameHostBlockers')
            classification = wf.get('classification')
            prepare.require(
                isinstance(wf_path, str) and WORKFLOW_PATH_RE.fullmatch(wf_path) is not None and '..' not in wf_path
                and prepare.sha(wf_sha)
                and isinstance(blockers, list) and all(prepare.identifier(b) for b in blockers)
                and isinstance(classification, str) and classification in VALID_SAME_HOST_CLASSIFICATIONS,
                'invalid-same-host-evaluation',
            )
            key = (norm_key, wf_path)
            prepare.require(key not in index, 'duplicate-same-host-evaluation-workflow')
            index[key] = {
                'sha256': wf_sha,
                'classification': classification,
                'sameHostBlockers': blockers,
            }
    return index


def _load_same_host_evaluation(bundle_dir, project, expected_sha256):
    eval_path = prepare.private_path(bundle_dir / 'same-host-job-evaluation.json', project, file=True)
    try:
        raw = eval_path.read_bytes()
    except OSError:
        raise prepare.EvidenceError('same-host-evaluation-unreadable') from None
    actual_sha = prepare.digest(raw)
    prepare.require(actual_sha == expected_sha256, 'same-host-evaluation-digest-mismatch')
    try:
        parsed = json.loads(raw, object_pairs_hook=prepare.unique_object, parse_constant=prepare.reject_constant)
    except prepare.EvidenceError:
        raise
    except (ValueError, UnicodeError, RecursionError):
        raise prepare.EvidenceError('invalid-json') from None
    prepare.require(isinstance(parsed, dict), 'invalid-same-host-evaluation')
    prepare.no_sensitive_fields(parsed)
    return parsed, actual_sha


def validate_target_host_attestation(attestation, baseline, decisions, *, same_host_evaluation=None):
    prepare.require(attestation.get('accepted') is True, 'target-attestation-not-accepted')
    prepare.require(
        prepare.timestamp(decisions['capturedAt']) <= prepare.timestamp(attestation['capturedAt']),
        'target-attestation-precedes-decisions',
    )
    host_id = attestation.get('hostIdentity')
    prepare.require(host_id == decisions['targetHostId'], 'target-host-identity-mismatch')
    prepare.require(attestation.get('owner') == decisions['hostOwner'], 'target-host-owner-mismatch')
    prepare.require(attestation.get('networkZone') == decisions['networkZone'], 'target-network-zone-mismatch')

    addresses = attestation.get('hostAddresses')
    prepare.require(
        isinstance(addresses, list) and bool(addresses) and all(_nonempty_str(a) for a in addresses),
        'missing-target-host-addresses',
    )
    placement_mode = decisions.get('placementMode', 'separate-host')
    forbidden = _cluster_forbidden_identities(baseline)
    host_type = attestation.get('hostType')
    if placement_mode == 'separate-host':
        prepare.require(attestation.get('placementMode', 'separate-host') == 'separate-host', 'placement-mode-mismatch')
        prepare.require(
            attestation.get('sameHostRootlessControls') is None,
            'unexpected-same-host-rootless-controls',
        )
        prepare.require(_normalize_host_or_ip(host_id) not in forbidden, 'target-shares-designated-cluster-host')
        for addr in addresses:
            prepare.require(_normalize_host_or_ip(addr) not in forbidden, 'target-shares-designated-cluster-host')

        prepare.require(host_type in ('bare-metal', 'vm'), 'invalid-target-host-type')
        required_non_co = list(REQUIRED_NON_CORESIDENCY_CHECKS)
        if host_type == 'vm':
            required_non_co.append('vm-underlying-host-and-coresident-workloads-attested')
        _check_named_passed_checks(
            attestation.get('nonCoResidencyChecks'),
            required_non_co,
            'incomplete-non-coresidency-checks',
            'failed-non-coresidency-check',
        )
    else:
        prepare.require(attestation.get('placementMode') == 'same-host-rootless', 'placement-mode-mismatch')
        prepare.require(host_type == 'same-host-rootless-service', 'invalid-target-host-type')
        normalized_targets = {_normalize_host_or_ip(host_id), *(_normalize_host_or_ip(a) for a in addresses)}
        prepare.require(bool(normalized_targets & forbidden), 'same-host-target-mismatch')
        _check_named_passed_checks(
            attestation.get('nonCoResidencyChecks'),
            REQUIRED_SAME_HOST_NON_CORESIDENCY_CHECKS,
            'incomplete-non-coresidency-checks',
            'failed-non-coresidency-check',
        )
        same_host = decisions['sameHostException']
        controls = attestation.get('sameHostRootlessControls')
        prepare.require(isinstance(controls, dict), 'missing-same-host-rootless-controls')
        prepare.require(
            controls.get('approvalReference') == same_host['approvalReference']
            and controls.get('approvalDocumentSha256') == same_host['approvalDocumentSha256'],
            'same-host-approval-mismatch',
        )
        prepare.require(
            controls.get('dedicatedOsUser') == same_host['dedicatedOsUser']
            and type(controls.get('dedicatedOsUid')) is int
            and 0 < controls['dedicatedOsUid'] < MAX_LINUX_UGID,
            'prohibited-root-runner-uid',
        )
        prepare.require(
            type(controls.get('dedicatedOsGid')) is int and 0 < controls['dedicatedOsGid'] < MAX_LINUX_UGID,
            'prohibited-root-runner-gid',
        )
        primary_group = controls.get('primaryGroup')
        prepare.require(
            prepare.identifier(primary_group)
            and not primary_group.isdigit()
            and primary_group.lower() not in PROHIBITED_SAME_HOST_GROUPS,
            'prohibited-same-host-group-membership',
        )
        groups = controls.get('supplementaryGroups')
        prepare.require(
            isinstance(groups, list)
            and all(
                prepare.identifier(g)
                and not g.isdigit()
                and g.lower() not in PROHIBITED_SAME_HOST_GROUPS
                for g in groups
            )
            and len({g.lower() for g in groups}) == len(groups),
            'prohibited-same-host-group-membership',
        )
        prepare.require(
            controls.get('rootlessContainerEngine') == same_host['rootlessContainerEngine'],
            'rootless-container-engine-mismatch',
        )
        prepare.require(
            controls.get('privilegedContainersAllowed') is False
            and controls.get('noNewPrivilegesEnforced') is True,
            'prohibited-privileged-containers',
        )
        prepare.require(
            controls.get('hostRuntimeSocketsAccessible') is False,
            'prohibited-host-runtime-socket',
        )
        quotas = controls.get('resourceQuotas')
        prepare.require(
            isinstance(quotas, dict)
            and quotas.get('policyReference') == same_host['resourceQuotaPolicyReference']
            and prepare.sha(quotas.get('cgroupConfigSha256'))
            and type(quotas.get('cpuQuotaPercent')) is int and 0 < quotas['cpuQuotaPercent'] <= 10000
            and type(quotas.get('memoryMaxMiB')) is int and quotas['memoryMaxMiB'] > 0
            and type(quotas.get('tasksMax')) is int and quotas['tasksMax'] > 0
            and type(quotas.get('diskMaxGiB')) is int and quotas['diskMaxGiB'] > 0,
            'invalid-same-host-resource-quotas',
        )
        allowlist = controls.get('workflowAllowlist')
        prepare.require(
            isinstance(allowlist, dict)
            and allowlist.get('policyReference') == same_host['workflowAllowlistReference']
            and allowlist.get('workflowEvaluationSha256') == same_host['workflowEvaluationSha256']
            and allowlist.get('blockedWorkflowsExcluded') is True
            and allowlist.get('untrustedPullRequestsExcluded') is True,
            'invalid-same-host-workflow-allowlist',
        )
        eval_index = _index_same_host_evaluation(
            same_host_evaluation,
            max_captured_at=prepare.timestamp(decisions['capturedAt']),
        )
        allowed_entries = allowlist.get('allowedWorkflows')
        prepare.require(isinstance(allowed_entries, list) and bool(allowed_entries), 'empty-same-host-workflow-allowlist')
        allowlisted_repos = set()
        seen_workflow_keys = set()
        for wf in allowed_entries:
            prepare.require(isinstance(wf, dict), 'invalid-same-host-workflow-allowlist')
            repo = wf.get('repository')
            wf_path = wf.get('workflowPath')
            prepare.require(
                prepare.repo_ref(repo)
                and isinstance(wf_path, str) and WORKFLOW_PATH_RE.fullmatch(wf_path) is not None and '..' not in wf_path
                and prepare.sha(wf.get('sha256')),
                'invalid-same-host-workflow-allowlist',
            )
            norm_repo = _normalize_repo_key(repo)
            key = (norm_repo, wf_path)
            prepare.require(key not in seen_workflow_keys, 'duplicate-allowlisted-workflow')
            seen_workflow_keys.add(key)
            blockers = wf.get('blockedCapabilities')
            prepare.require(isinstance(blockers, list) and not blockers, 'prohibited-blocked-workflow-admitted')
            eval_entry = eval_index.get(key)
            prepare.require(eval_entry is not None, 'workflow-not-in-same-host-evaluation')
            prepare.require(
                eval_entry['classification'] in ALLOWLISTABLE_SAME_HOST_CLASSIFICATIONS
                and not eval_entry['sameHostBlockers'],
                'workflow-blocked-in-same-host-evaluation',
            )
            prepare.require(eval_entry['sha256'] == wf['sha256'], 'workflow-sha-mismatch-with-evaluation')
            allowlisted_repos.add(repo)
        matrix_repos = {item['repository'] for item in decisions['approvedJobMatrix']}
        prepare.require(matrix_repos <= allowlisted_repos, 'matrix-repo-not-in-workflow-allowlist')
        _check_named_passed_checks(
            controls.get('isolationChecks'),
            REQUIRED_SAME_HOST_ROOTLESS_CHECKS,
            'incomplete-same-host-isolation-checks',
            'failed-same-host-isolation-check',
        )
    _check_named_passed_checks(
        attestation.get('hardeningChecks'),
        REQUIRED_HARDENING_CHECKS,
        'incomplete-hardening-checks',
        'failed-hardening-check',
    )
    admin_ops = _unique_identifiers(attestation.get('adminOperators'), 'missing-host-admin-operators')
    prepare.require(set(admin_ops) <= set(decisions['operatorIds']), 'unapproved-host-admin-operator')
    prepare.require(
        prepare.sha(attestation.get('networkPolicyFirewallConfigSha256')),
        'missing-firewall-config-digest',
    )

    pins = attestation.get('approvedInstallationPins')
    prepare.require(isinstance(pins, dict), 'missing-installation-pins')
    for field in ('runnerVersion', 'runnerArtifactSha256', 'runtimeVersion', 'runtimeArtifactSha256'):
        prepare.require(pins.get(field) == decisions[field], 'installation-pin-mismatch')

    enrollment = attestation.get('credentialEnrollment')
    prepare.require(isinstance(enrollment, dict), 'missing-credential-enrollment')
    prepare.require(
        enrollment.get('reference') == decisions['secretStoreEnrollmentRotationReference']
        and enrollment.get('secretStoreIssued') is True,
        'unapproved-credential-enrollment',
    )
    for flag in (
        'sourceSecretCopied', 'kubeconfigPresent', 'serviceAccountTokenPresent',
        'clusterCertificatePresent', 'cloudClusterCredentialPresent', 'kubernetesSecretMounted',
    ):
        prepare.require(enrollment.get(flag) is False, f'prohibited-target-credential-{flag}')

    cache = attestation.get('cacheHandling')
    prepare.require(isinstance(cache, dict) and cache.get('policy') == decisions['cachePolicy'],
                    'cache-policy-mismatch')
    if decisions['cachePolicy'] == 'disposable':
        prepare.require(cache.get('sourcePvcMountedOrCopied') is False, 'unapproved-source-pvc-copy')
    else:
        prepare.require(
            cache.get('exceptionApprovalReference') == decisions['cacheMigrationExceptionReference']
            and cache.get('scanPassed') is True
            and prepare.sha(cache.get('scanEvidenceSha256')),
            'unverified-cache-migration-exception',
        )


def _index_audit_events(events, attempt_id):
    prepare.require(isinstance(events, list), 'invalid-audit-events')
    by_id = {}
    for event in events:
        prepare.require(isinstance(event, dict), 'invalid-audit-events')
        eid = event.get('eventId')
        prepare.require(prepare.identifier(eid) and eid not in by_id, 'invalid-audit-events')
        prepare.require(event.get('attemptId') == attempt_id, 'audit-event-attempt-mismatch')
        prepare.require(
            prepare.identifier(event.get('jobId'))
            and prepare.identifier(event.get('routeId'))
            and prepare.identifier(event.get('probeId'))
            and _nonempty_str(event.get('destination'))
            and event.get('action') in ALLOWED_AUDIT_ACTIONS
            and _nonempty_str(event.get('source')),
            'incomplete-audit-event',
        )
        prepare.timestamp(event.get('observedAt'))
        by_id[eid] = event
    return by_id


def _validate_probe_list(probes, concrete_routes, audit_by_id, attempt_id, host_id, runner_id,
                         allowed_runs_by_job_id, *, captured_at, not_before=None):
    prepare.require(isinstance(probes, list) and bool(probes), 'missing-isolation-probes')
    probed_pairs = set()
    seen_probe_ids = set()
    for probe in probes:
        prepare.require(isinstance(probe, dict), 'invalid-isolation-probe')
        pid = probe.get('probeId')
        prepare.require(prepare.identifier(pid) and pid not in seen_probe_ids, 'invalid-isolation-probe')
        seen_probe_ids.add(pid)
        route_id = probe.get('routeId')
        prepare.require(route_id in concrete_routes, 'probe-references-unknown-route')
        route = concrete_routes[route_id]
        probe_type = probe.get('probeType')
        prepare.require(probe_type in REQUIRED_PROBE_TYPES, 'unknown-probe-type')
        prepare.require(probe.get('attemptId') == attempt_id, 'probe-attempt-mismatch')
        prepare.require(probe.get('insideJobContainer') is True, 'probe-not-inside-job-container')
        prepare.require(
            probe.get('hostId') == host_id and probe.get('runnerInstanceId') == runner_id,
            'probe-runner-identity-mismatch',
        )
        prepare.require(
            probe.get('destination') == route['target']
            and type(probe.get('port')) is int and probe.get('port') == route['port']
            and all(probe.get(field) == route.get(field)
                    for field in ('sniVariant', 'addressFamily', 'mechanism', 'proxyUrl')),
            'probe-target-mismatch',
        )
        job_id = probe.get('jobId')
        prepare.require(prepare.identifier(job_id) and job_id in allowed_runs_by_job_id, 'probe-job-not-in-passing-matrix')
        run = allowed_runs_by_job_id[job_id]
        started = prepare.timestamp(probe.get('startedAt'))
        finished = prepare.timestamp(probe.get('finishedAt'))
        prepare.require(started <= finished <= captured_at, 'invalid-probe-window')
        prepare.require(
            prepare.timestamp(run['startedAt']) <= started <= finished <= prepare.timestamp(run['finishedAt']),
            'probe-outside-job-window',
        )
        if not_before is not None:
            prepare.require(not_before <= started, 'post-removal-probe-precedes-removal')

        # CRITICAL STOP CONDITION: Any HTTP response (including 401/403) proves network reachability.
        prepare.require('httpStatus' in probe and probe['httpStatus'] is None, 'cluster-reachable-http-response')
        prepare.require(probe.get('networkRefused') is True, 'cluster-network-not-refused')
        prepare.require(probe.get('credentialsAbsent') is True, 'cluster-credentials-present-in-probe')
        prepare.require(probe.get('passed') is True, 'isolation-probe-failed')
        outcome = probe.get('outcome')
        prepare.require(outcome in ALLOWED_REFUSAL_OUTCOMES, 'invalid-probe-outcome')
        if route.get('proxyUrl') is not None:
            prepare.require(outcome in ('proxy-denied', 'proxy-unreachable'), 'probe-did-not-test-proxy')
        else:
            prepare.require(outcome not in ('proxy-denied', 'proxy-unreachable'), 'proxy-outcome-on-direct-probe')
        if outcome in AUDIT_SUPPLEMENT_REQUIRED_OUTCOMES:
            event_ids = probe.get('auditEventIds')
            prepare.require(isinstance(event_ids, list) and bool(event_ids), 'timeout-or-dns-lacks-audit-event')
            route_target = _normalize_host_or_ip(route['target'])
            matched = False
            for eid in event_ids:
                event = audit_by_id.get(eid)
                prepare.require(event is not None, 'missing-referenced-audit-event')
                ev_time = prepare.timestamp(event['observedAt'])
                if (
                    event['jobId'] == job_id
                    and event['routeId'] == route_id
                    and event['probeId'] == pid
                    and _normalize_host_or_ip(event['destination']) == route_target
                    and started <= ev_time <= finished
                ):
                    matched = True
            prepare.require(matched, 'audit-event-not-bound-to-probe')
        probed_pairs.add((route_id, probe_type))

    expected_pairs = {(rid, ptype) for rid in concrete_routes for ptype in REQUIRED_PROBE_TYPES}
    prepare.require(expected_pairs <= probed_pairs, 'incomplete-per-route-probe-coverage')


def validate_cluster_isolation_proof(proof, baseline, decisions, attestation, matrix, *,
                                     require_post_removal=False, removal_finished_at=None):
    prepare.require(proof.get('accepted') is True, 'isolation-proof-not-accepted')
    proof_captured = prepare.timestamp(proof['capturedAt'])
    prepare.require(
        prepare.timestamp(attestation['capturedAt']) <= proof_captured,
        'isolation-proof-precedes-attestation',
    )
    prepare.require(proof.get('hostId') == decisions['targetHostId'], 'isolation-host-mismatch')
    runner_id = proof.get('runnerInstanceId')
    prepare.require(
        prepare.identifier(runner_id) and runner_id != baseline['source']['registeredRunnerId'],
        'ambiguous-or-source-runner-instance',
    )
    prepare.require(
        proof.get('routeInventorySha256') == decisions['clusterRouteInventorySha256'],
        'route-inventory-digest-mismatch',
    )

    inventory = proof.get('routeInventory')
    prepare.require(isinstance(inventory, list) and bool(inventory), 'empty-route-inventory')
    prepare.require(
        prepare.digest(prepare.canonical(inventory)) == proof['routeInventorySha256'],
        'route-inventory-bytes-mismatch',
    )

    absent_categories = set()
    concrete_categories = set()
    concrete_routes = {}
    node_targets = set()
    for entry in inventory:
        prepare.require(isinstance(entry, dict), 'invalid-route-inventory-entry')
        category = entry.get('category')
        prepare.require(category in REQUIRED_ROUTE_CATEGORIES, 'unknown-route-category')
        if entry.get('measuredAbsence') is True:
            prepare.require(
                category not in MANDATORY_CONCRETE_ROUTE_CATEGORIES,
                'mandatory-cluster-route-claimed-absent',
            )
            prepare.require(
                _nonempty_str(entry.get('measurementMethod'))
                and prepare.sha(entry.get('evidenceSha256')),
                'unverified-measured-route-absence',
            )
            prepare.require(prepare.timestamp(entry.get('observedAt')) <= proof_captured,
                            'route-absence-observed-after-proof')
            absent_categories.add(category)
        else:
            rid = entry.get('routeId')
            prepare.require(prepare.identifier(rid) and rid not in concrete_routes, 'invalid-route-id')
            prepare.require(
                entry.get('addressFamily') in ('ipv4', 'ipv6', 'dns', 'proxy', 'tunnel')
                and _nonempty_str(entry.get('target'))
                and type(entry.get('port')) is int and 1 <= entry['port'] <= 65535
                and _nonempty_str(entry.get('sniVariant'))
                and _nonempty_str(entry.get('mechanism'))
                and entry.get('denyRuleApplied') is True,
                'incomplete-route-deny-entry',
            )
            refusal = probe_isolation.route_refusal(entry)
            prepare.require(refusal is None, refusal)
            concrete_routes[rid] = entry
            concrete_categories.add(category)
            if category == 'node-address':
                node_targets.add(_normalize_host_or_ip(entry['target']))

    prepare.require(absent_categories.isdisjoint(concrete_categories), 'contradictory-route-category-absence')
    prepare.require(
        set(REQUIRED_ROUTE_CATEGORIES) <= (absent_categories | concrete_categories),
        'incomplete-route-category-coverage',
    )
    prepare.require(bool(concrete_routes), 'no-concrete-cluster-routes-inventoried')
    baseline_ips = _baseline_node_ips(baseline)
    prepare.require(baseline_ips <= node_targets, 'baseline-cluster-node-missing-from-routes')
    placement_mode = decisions.get('placementMode', 'separate-host')
    if placement_mode == 'same-host-rootless':
        api_ports = {
            entry['port']
            for entry in concrete_routes.values()
            if entry['category'] == 'control-plane-endpoint'
            and entry['mechanism'] in probe_isolation.DIRECT_MECHANISMS
            and entry.get('proxyUrl') is None
        }
        prepare.require(bool(api_ports), 'missing-same-host-node-ip-api-route')
        direct_node_api_ips = {
            ip
            for entry in concrete_routes.values()
            if entry['category'] in API_ROUTE_CATEGORIES
            and entry['mechanism'] in probe_isolation.DIRECT_MECHANISMS
            and entry.get('proxyUrl') is None
            and entry['port'] in api_ports
            and (ip := _extract_ip_or_none(entry['target'])) is not None
        }
        prepare.require(baseline_ips <= direct_node_api_ips, 'missing-same-host-node-ip-api-route')
        required_loopbacks = {
            '127.0.0.1' if ipaddress.ip_address(bip).version == 4 else '::1'
            for bip in baseline_ips
        }
        prepare.require(required_loopbacks <= direct_node_api_ips, 'missing-same-host-loopback-route')

    val_runs = {
        run['jobId']: run
        for run in (matrix.get('validationLabelRuns') or [])
        if isinstance(run, dict) and prepare.identifier(run.get('jobId')) and run.get('outcome') == 'pass'
    }
    audit_by_id = _index_audit_events(proof.get('networkProxyAuditEvents'), proof['attemptId'])
    _validate_probe_list(
        proof.get('jobContainerProbes'),
        concrete_routes,
        audit_by_id,
        proof['attemptId'],
        proof['hostId'],
        runner_id,
        val_runs,
        captured_at=proof_captured,
    )
    required_cred_checks = list(REQUIRED_ABSENT_CREDENTIAL_CHECKS)
    if placement_mode == 'same-host-rootless':
        required_cred_checks.append('no-host-runtime-socket-access')
    _check_named_passed_checks(
        proof.get('absentCredentialChecks'),
        required_cred_checks,
        'incomplete-absent-credential-checks',
        'failed-absent-credential-check',
    )
    if require_post_removal:
        post_runs = {
            run['jobId']: run
            for run in (matrix.get('postRemovalRuns') or [])
            if isinstance(run, dict) and prepare.identifier(run.get('jobId')) and run.get('outcome') == 'pass'
        }
        _validate_probe_list(
            proof.get('postRemovalProbes'),
            concrete_routes,
            audit_by_id,
            proof['attemptId'],
            proof['hostId'],
            runner_id,
            post_runs,
            captured_at=proof_captured,
            not_before=removal_finished_at,
        )


def _validate_job_runs(runs, decisions, host_id, runner_id, *,
                       expected_labels, forbidden_labels, normal_trigger_required,
                       placement_mode='separate-host', allowed_workflows=None,
                       not_before=None, not_after=None):
    prepare.require(isinstance(runs, list) and bool(runs), 'missing-job-matrix-runs')
    expected_repos = {item['repository']: item for item in decisions['approvedJobMatrix']}
    covered_repos = set()
    covered_workflows = set()
    seen_jobs = set()
    min_start = None
    max_finish = None
    for run in runs:
        prepare.require(isinstance(run, dict), 'invalid-job-run')
        job_id = run.get('jobId')
        prepare.require(prepare.identifier(job_id) and job_id not in seen_jobs, 'invalid-job-id')
        seen_jobs.add(job_id)
        repo = run.get('repository')
        prepare.require(prepare.repo_ref(repo) and repo in expected_repos, 'unexpected-job-repository')
        repo_spec = expected_repos[repo]
        prepare.require(run.get('branchOrRef') == repo_spec['branchOrRef'], 'job-branch-or-ref-mismatch')
        prepare.require(
            run.get('hostId') == host_id and run.get('runnerInstanceId') == runner_id,
            'job-runner-identity-mismatch',
        )
        prepare.require(run.get('placementMode') == placement_mode, 'job-run-placement-mode-mismatch')
        if placement_mode == 'same-host-rootless':
            wf_path = run.get('workflowPath')
            wf_sha = run.get('workflowSha256')
            prepare.require(
                isinstance(allowed_workflows, dict)
                and isinstance(wf_path, str)
                and prepare.sha(wf_sha)
                and (repo, wf_path) in allowed_workflows
                and wf_sha == allowed_workflows[(repo, wf_path)],
                'job-workflow-not-allowlisted',
            )
            prepare.require(run.get('untrustedPullRequest') is False, 'untrusted-pr-trigger-admitted')
            covered_workflows.add((repo, wf_path))
        commit_sha = run.get('commitSha')
        prepare.require(
            isinstance(commit_sha, str) and GIT_SHA_RE.fullmatch(commit_sha) is not None,
            'invalid-job-commit-sha',
        )
        started = prepare.timestamp(run.get('startedAt'))
        finished = prepare.timestamp(run.get('finishedAt'))
        prepare.require(started <= finished, 'invalid-job-window')
        if not_before is not None:
            prepare.require(not_before <= started, 'job-started-before-gate')
        if not_after is not None:
            prepare.require(finished <= not_after, 'job-finished-after-gate')
        if min_start is None or started < min_start:
            min_start = started
        if max_finish is None or finished > max_finish:
            max_finish = finished

        labels = _unique_identifiers(run.get('labels'), 'missing-job-labels')
        prepare.require(set(labels) == set(expected_labels), 'incomplete-or-unexpected-job-labels')
        prepare.require(set(labels).isdisjoint(set(forbidden_labels)), 'overlapping-production-and-validation-labels')

        trigger = run.get('trigger')
        if normal_trigger_required:
            prepare.require(trigger in NORMAL_TRIGGERS, 'non-normal-forgejo-trigger')
        else:
            prepare.require(prepare.identifier(trigger), 'missing-job-trigger')
        if placement_mode == 'same-host-rootless':
            prepare.require(trigger.lower() not in FORBIDDEN_SAME_HOST_TRIGGERS, 'untrusted-pr-trigger-admitted')

        prepare.require(run.get('outcome') == 'pass', 'job-matrix-run-failed')
        steps = run.get('steps')
        prepare.require(isinstance(steps, dict), 'missing-job-steps')
        for step_name in repo_spec['requiredSteps']:
            prepare.require(steps.get(step_name) is True, f'job-step-failed-{step_name}')
        digests = run.get('artifactDigests')
        prepare.require(
            isinstance(digests, list) and bool(digests) and all(prepare.oci_digest(d) for d in digests),
            'missing-or-invalid-artifact-digests',
        )
        covered_repos.add(repo)
    prepare.require(set(expected_repos) <= covered_repos, 'incomplete-approved-job-matrix-coverage')
    if placement_mode == 'same-host-rootless':
        expected_workflows = {k for k in allowed_workflows if k[0] in expected_repos}
        prepare.require(expected_workflows <= covered_workflows, 'incomplete-allowlisted-workflow-coverage')
    return seen_jobs, min_start, max_finish


def validate_job_matrix(matrix, decisions, isolation, *, attestation_captured_at,
                        attestation=None,
                        require_normal_triggers=False, require_post_removal=False,
                        val_not_after=None, quiesced_at=None, normal_not_after=None,
                        removal_finished_at=None, removal_captured_at=None):
    prepare.require(matrix.get('accepted') is True, 'job-matrix-not-accepted')
    captured_at = prepare.timestamp(matrix['capturedAt'])
    placement_mode = decisions.get('placementMode', 'separate-host')
    prepare.require(matrix.get('placementMode') == placement_mode, 'job-matrix-placement-mode-mismatch')
    allowed_workflows = None
    if placement_mode == 'same-host-rootless':
        prepare.require(isinstance(attestation, dict), 'missing-same-host-rootless-controls')
        controls = attestation.get('sameHostRootlessControls')
        prepare.require(isinstance(controls, dict), 'missing-same-host-rootless-controls')
        wf_allowlist = controls.get('workflowAllowlist')
        prepare.require(isinstance(wf_allowlist, dict), 'invalid-same-host-workflow-allowlist')
        allowlist = wf_allowlist.get('allowedWorkflows')
        prepare.require(isinstance(allowlist, list) and bool(allowlist), 'empty-same-host-workflow-allowlist')
        allowed_workflows = {}
        for wf in allowlist:
            prepare.require(
                isinstance(wf, dict)
                and isinstance(wf.get('repository'), str)
                and isinstance(wf.get('workflowPath'), str)
                and prepare.sha(wf.get('sha256')),
                'invalid-same-host-workflow-allowlist',
            )
            allowed_workflows[(wf['repository'], wf['workflowPath'])] = wf['sha256']
    prepare.require(matrix.get('hostId') == decisions['targetHostId'], 'job-matrix-host-mismatch')
    prepare.require(
        matrix.get('runnerInstanceId') == isolation['runnerInstanceId'],
        'job-matrix-runner-instance-mismatch',
    )
    val_ids, _, val_max_finish = _validate_job_runs(
        matrix.get('validationLabelRuns'),
        decisions,
        matrix['hostId'],
        matrix['runnerInstanceId'],
        expected_labels=[decisions['validationLabel']],
        forbidden_labels=decisions['productionLabels'],
        normal_trigger_required=False,
        placement_mode=placement_mode,
        allowed_workflows=allowed_workflows,
        not_before=attestation_captured_at,
        not_after=min(captured_at, val_not_after or captured_at),
    )
    all_seen_ids = set(val_ids)
    if require_normal_triggers:
        norm_ids, _, _ = _validate_job_runs(
            matrix.get('normalTriggerRuns'),
            decisions,
            matrix['hostId'],
            matrix['runnerInstanceId'],
            expected_labels=decisions['productionLabels'],
            forbidden_labels=[decisions['validationLabel']],
            normal_trigger_required=True,
            placement_mode=placement_mode,
            allowed_workflows=allowed_workflows,
            not_before=quiesced_at,
            not_after=min(captured_at, normal_not_after or captured_at),
        )
        prepare.require(all_seen_ids.isdisjoint(norm_ids), 'reused-job-id-across-phases')
        all_seen_ids |= norm_ids
    if require_post_removal:
        post_ids, _, _ = _validate_job_runs(
            matrix.get('postRemovalRuns'),
            decisions,
            matrix['hostId'],
            matrix['runnerInstanceId'],
            expected_labels=decisions['productionLabels'],
            forbidden_labels=[decisions['validationLabel']],
            normal_trigger_required=True,
            placement_mode=placement_mode,
            allowed_workflows=allowed_workflows,
            not_before=removal_finished_at,
            not_after=min(captured_at, removal_captured_at or captured_at),
        )
        prepare.require(all_seen_ids.isdisjoint(post_ids), 'reused-job-id-across-phases')
    return val_max_finish


def validate_source_removal(removal, baseline, decisions, checkpoints, checkpoint_hashes, matrix):
    prepare.require(removal.get('accepted') is True, 'source-removal-not-accepted')
    source = baseline['source']
    removal_captured = prepare.timestamp(removal['capturedAt'])
    revalidations = removal.get('sourceRevalidations')
    prepare.require(isinstance(revalidations, dict), 'missing-source-revalidations')
    for phase in prepare.PHASES:
        prepare.require(
            revalidations.get(phase) == checkpoint_hashes[f'{phase}-checkpoint.json'],
            f'source-revalidation-mismatch-{phase}',
        )

    # Checkpoint phase chronology
    phase_checkpoints = [checkpoints[f'{phase}-checkpoint.json'] for phase in prepare.PHASES]
    phase_starts = [prepare.timestamp(cp['collectionStartedAt']) for cp in phase_checkpoints]
    phase_reads = [prepare.timestamp(cp['capturedAt']) for cp in phase_checkpoints]
    prepare.require(
        all(read <= next_start for read, next_start in zip(phase_reads, phase_starts[1:])),
        'invalid-phase-checkpoint-order',
    )
    revoke_started = phase_starts[1]
    delete_res_started = phase_starts[2]
    delete_ns_started = phase_starts[3]
    cutover_end = prepare.timestamp(decisions['cutoverWindow']['endsAt'])
    prepare.require(
        checkpoints['delete-namespace-checkpoint.json'].get('deploymentPresent') is False,
        'source-deployment-still-present-at-namespace-delete',
    )

    # Quiescence & no rollback to in-cluster runner
    quiescence = removal.get('quiescence')
    prepare.require(isinstance(quiescence, dict), 'missing-quiescence-proof')
    disabled_at = prepare.timestamp(quiescence.get('newJobsDisabledAt'))
    drained_at = prepare.timestamp(quiescence.get('activeJobsDrainedAt'))
    prepare.require(phase_reads[0] <= disabled_at <= drained_at <= revoke_started, 'invalid-quiescence-window')
    prepare.require(
        type(quiescence.get('activeJobsRemaining')) is int
        and quiescence['activeJobsRemaining'] == 0
        and quiescence.get('sourceAcceptedNewJobs') is False
        and quiescence.get('productionLabelsCutoverAfterQuiescence') is True
        and quiescence.get('inClusterRunnerReopened') is False,
        'quiescence-or-rollback-policy-violated',
    )

    # Credential revocation (unique credentialIds + strict chronology)
    revocations = removal.get('credentialRevocationChecks')
    prepare.require(isinstance(revocations, list) and bool(revocations), 'missing-credential-revocations')
    seen_cred_ids = set()
    source_runner_revoked = False
    for rev in revocations:
        prepare.require(isinstance(rev, dict), 'invalid-credential-revocation')
        cred_id = rev.get('credentialId')
        prepare.require(
            prepare.identifier(cred_id)
            and cred_id not in seen_cred_ids
            and rev.get('revoked') is True
            and prepare.sha(rev.get('receiptSha256')),
            'unverified-or-duplicate-credential-revocation',
        )
        seen_cred_ids.add(cred_id)
        revoked_at = prepare.timestamp(rev.get('revokedAt'))
        verified_at = prepare.timestamp(rev.get('verifiedAt'))
        prepare.require(phase_reads[1] <= revoked_at <= verified_at <= delete_res_started,
                        'invalid-revocation-chronology')
        if cred_id == source['registeredRunnerId']:
            prepare.require(
                rev.get('oldRunnerJobAcceptDenied') is True
                and rev.get('oldRunnerAuthDenied') is True,
                'old-runner-not-proven-denied',
            )
            source_runner_revoked = True
        else:
            prepare.require(rev.get('oldCredentialAuthDenied') is True, 'old-credential-not-proven-denied')
    prepare.require(source_runner_revoked, 'source-runner-registration-not-revoked')
    prepare.require(
        seen_cred_ids == {source['registeredRunnerId'], *source['runnerSpecificCredentialIds']},
        'source-credential-revocation-inventory-mismatch',
    )

    # Configuration preservation outside namespace
    preservation = removal.get('configurationPreservation')
    prepare.require(
        isinstance(preservation, dict)
        and preservation.get('namespaceOnlyRequiredConfigExists') is False
        and preservation.get('preservedOutsideNamespace') is True
        and prepare.sha(preservation.get('preservationEvidenceSha256')),
        'unpreserved-namespace-only-configuration',
    )

    # Storage inventory, secure erasure, snapshot destruction, and provider residual checks
    storage_inventory = removal.get('storageInventory')
    prepare.require(isinstance(storage_inventory, list) and bool(storage_inventory), 'missing-storage-inventory')
    inventoried_volumes = {}
    inventoried_claims = {}
    snapshots_by_volume = {}
    baseline_claims = {claim['uid']: claim for claim in source['storageClaims']}
    for item in storage_inventory:
        prepare.require(isinstance(item, dict), 'invalid-storage-inventory-entry')
        vol_uid = item.get('volumeUid')
        claim_uid = item.get('claimUid')
        vol_snaps = item.get('volumeSnapshots')
        prov_snaps = item.get('providerSnapshots')
        prepare.require(
            prepare.identifier(item.get('claimName'))
            and prepare.identifier(claim_uid)
            and claim_uid not in inventoried_claims
            and claim_uid in baseline_claims
            and baseline_claims[claim_uid]['name'] == item['claimName']
            and prepare.identifier(item.get('volumeName'))
            and prepare.identifier(vol_uid)
            and vol_uid not in inventoried_volumes
            and prepare.identifier(item.get('storageClassName'))
            and item.get('reclaimPolicy') in ('Delete', 'Retain', 'Recycle')
            and _nonempty_str(item.get('backingVolumeIdentity'))
            and isinstance(vol_snaps, list) and all(prepare.identifier(s) for s in vol_snaps)
            and isinstance(prov_snaps, list) and all(prepare.identifier(s) for s in prov_snaps),
            'incomplete-storage-inventory-entry',
        )
        prepare.require(
            all(item[field] == baseline_claims[claim_uid][field]
                for field in ('volumeName', 'volumeUid', 'reclaimPolicy')),
            'source-storage-volume-identity-drift',
        )
        inventoried_volumes[vol_uid] = item
        inventoried_claims[claim_uid] = vol_uid
        snapshots_by_volume[vol_uid] = set(vol_snaps) | set(prov_snaps)

    prepare.require(baseline_claims.keys() == inventoried_claims.keys(),
                    'baseline-pvc-missing-from-storage-inventory')

    erasure_receipts = removal.get('secureErasureReceipts')
    prepare.require(isinstance(erasure_receipts, list) and bool(erasure_receipts), 'missing-secure-erasure-receipts')
    erased_volumes = {}
    for receipt in erasure_receipts:
        prepare.require(isinstance(receipt, dict), 'invalid-erasure-receipt')
        vol_uid = receipt.get('volumeUid')
        prepare.require(vol_uid in inventoried_volumes and vol_uid not in erased_volumes,
                        'erasure-receipt-unknown-or-duplicate-volume')
        prepare.require(
            receipt.get('reclaimPolicyDeleteUsedAsProof') is False,
            'delete-reclaim-policy-is-not-secure-erasure',
        )
        prepare.require(
            receipt.get('sharedKeyOrDirectoryAffected') is False
            and receipt.get('independentVerificationPassed') is True
            and _nonempty_str(receipt.get('method'))
            and prepare.sha(receipt.get('receiptSha256')),
            'invalid-secure-erasure-receipt',
        )
        erased_at = prepare.timestamp(receipt.get('erasedAt'))
        prepare.require(drained_at <= erased_at <= delete_ns_started, 'invalid-secure-erasure-chronology')
        erased_volumes[vol_uid] = erased_at
        snaps = receipt.get('destroyedSnapshotIds', [])
        prepare.require(isinstance(snaps, list) and all(prepare.identifier(s) for s in snaps),
                        'invalid-erasure-receipt')
        prepare.require(snapshots_by_volume[vol_uid] <= set(snaps), 'undestroyed-runner-snapshots')
    prepare.require(set(inventoried_volumes) <= set(erased_volumes), 'unerased-runner-volumes')

    # Deleted resources with exact UIDs
    deleted = removal.get('deletedResourceIdentities')
    prepare.require(isinstance(deleted, list) and bool(deleted), 'missing-deleted-resource-identities')
    expected_deletions = {
        ('Deployment', source['deployment']['name'], source['deployment']['uid']): 'source-deployment-deletion-missing',
        ('Namespace', source['namespace']['name'], source['namespace']['uid']): 'source-namespace-deletion-missing',
        ('ServiceAccount', source['serviceAccount']['name'], source['serviceAccount']['uid']):
            'source-serviceaccount-deletion-missing',
    }
    for field in ('runnerOwnedConfigMaps', 'runnerOwnedSecrets', 'runnerOwnedRbac'):
        for entry in source[field]:
            expected_deletions[(entry['kind'], entry['name'], entry['uid'])] = f'source-{field}-deletion-missing'
    for uid, claim in baseline_claims.items():
        expected_deletions[('PersistentVolumeClaim', claim['name'], uid)] = 'source-pvc-deletion-missing'
    deleted_identities = set()
    seen_receipt_digests = set()
    namespace_deleted = None
    for res in deleted:
        prepare.require(isinstance(res, dict), 'invalid-deleted-resource-entry')
        kind = res.get('kind')
        name = res.get('name')
        uid = res.get('uid')
        receipt_sha = res.get('receiptSha256')
        prepare.require(
            prepare.identifier(kind) and prepare.identifier(name) and prepare.identifier(uid)
            and res.get('preconditionUidUsed') is True
            and prepare.sha(receipt_sha),
            'incomplete-deleted-resource-entry',
        )
        prepare.require(receipt_sha not in seen_receipt_digests, 'duplicate-deletion-receipt')
        seen_receipt_digests.add(receipt_sha)
        identity = (kind, name, uid)
        prepare.require(identity in expected_deletions and identity not in deleted_identities,
                        'unapproved-or-duplicate-resource-deletion')
        deleted_identities.add(identity)
        deleted_at = prepare.timestamp(res.get('deletedAt'))
        if kind == 'Namespace':
            prepare.require(phase_reads[3] <= deleted_at < cutover_end and deleted_at <= removal_captured,
                            'namespace-deletion-outside-phase')
            namespace_deleted = deleted_at
        else:
            prepare.require(phase_reads[2] <= deleted_at <= delete_ns_started, 'resource-deletion-outside-phase')
        if kind == 'Deployment':
            receipt = phase_checkpoints[3]['sourceDeletionReceipt']
            prepare.require(
                deleted_at == prepare.timestamp(receipt['deletedAt'])
                and res.get('receiptSha256') == receipt['evidenceSha256'],
                'source-deployment-deletion-lineage-mismatch',
            )
        if kind == 'PersistentVolumeClaim':
            prepare.require(erased_volumes[inventoried_claims[uid]] <= deleted_at,
                            'pvc-deletion-precedes-secure-erasure')
    for identity, missing_reason in expected_deletions.items():
        prepare.require(identity in deleted_identities, missing_reason)

    # Provider residual checks must occur after both erasure AND resource/namespace deletion
    residual_checks = removal.get('providerResidualChecks')
    prepare.require(isinstance(residual_checks, list) and bool(residual_checks), 'missing-provider-residual-checks')
    checked_volumes = set()
    for check in residual_checks:
        prepare.require(isinstance(check, dict), 'invalid-provider-residual-check')
        vol_uid = check.get('volumeUid')
        prepare.require(vol_uid in inventoried_volumes and vol_uid not in checked_volumes,
                        'residual-check-unknown-or-duplicate-volume')
        prepare.require(
            check.get('recoverableDataFound') is False
            and check.get('retainedPvOrReleasedVolumeAbsent') is True
            and check.get('snapshotsAbsent') is True
            and prepare.sha(check.get('receiptSha256')),
            'failed-provider-residual-check',
        )
        checked_at = prepare.timestamp(check.get('checkedAt'))
        prepare.require(
            erased_volumes[vol_uid] <= checked_at and namespace_deleted <= checked_at <= removal_captured,
            'residual-check-precedes-erasure-or-deletion',
        )
        checked_volumes.add(vol_uid)
    prepare.require(set(inventoried_volumes) <= checked_volumes, 'unchecked-provider-residual-volumes')

    # Namespace, old image, and node1 privileged CI workload absence after deletion
    ns_abs = removal.get('namespaceAbsence')
    prepare.require(
        isinstance(ns_abs, dict)
        and ns_abs.get('namespace') == 'forgejo-runner'
        and ns_abs.get('absent') is True
        and prepare.sha(ns_abs.get('evidenceSha256')),
        'namespace-absence-unverified',
    )
    ns_checked = prepare.timestamp(ns_abs.get('checkedAt'))
    prepare.require(namespace_deleted <= ns_checked <= removal_captured, 'namespace-absence-precedes-deletion')

    resource_absence = removal.get('sourceResourceAbsence')
    prepare.require(
        isinstance(resource_absence, dict)
        and resource_absence.get('matchingResources') == []
        and resource_absence.get('checkedByNameAndUid') is True
        and prepare.sha(resource_absence.get('evidenceSha256')),
        'source-resource-absence-unverified',
    )
    checked_resources = resource_absence.get('checkedResources')
    prepare.require(isinstance(checked_resources, list), 'source-resource-absence-unverified')
    checked_identities = set()
    for resource in checked_resources:
        prepare.require(isinstance(resource, dict), 'source-resource-absence-unverified')
        identity = tuple(resource.get(field) for field in ('kind', 'name', 'uid'))
        prepare.require(
            all(prepare.identifier(value) for value in identity) and identity not in checked_identities,
            'source-resource-absence-unverified',
        )
        checked_identities.add(identity)
    prepare.require(checked_identities == deleted_identities, 'source-resource-absence-incomplete')
    resource_checked = prepare.timestamp(resource_absence.get('checkedAt'))
    prepare.require(namespace_deleted <= resource_checked <= removal_captured, 'source-resource-absence-outside-phase')

    img_abs = removal.get('oldImageAbsence')
    prepare.require(
        isinstance(img_abs, dict)
        and img_abs.get('checkedAcrossAllNamespaces') is True
        and img_abs.get('matchingPods') == []
        and prepare.sha(img_abs.get('evidenceSha256')),
        'old-image-absence-unverified',
    )
    checked_digests = img_abs.get('checkedImageDigests')
    prepare.require(
        isinstance(checked_digests, list) and bool(checked_digests)
        and all(prepare.oci_digest(d) for d in checked_digests),
        'missing-checked-image-digests',
    )
    baseline_digests = baseline['source']['deployment']['imageDigests']
    prepare.require(set(baseline_digests) <= set(checked_digests), 'baseline-image-digest-unchecked')
    img_checked = prepare.timestamp(img_abs.get('checkedAt'))
    prepare.require(namespace_deleted <= img_checked <= removal_captured, 'old-image-absence-precedes-deletion')

    node1_check = removal.get('noPrivilegedCiWorkloadOnNode1')
    prepare.require(
        isinstance(node1_check, dict)
        and node1_check.get('checked') is True
        and node1_check.get('privilegedCiWorkloadsFound') == []
        and prepare.sha(node1_check.get('evidenceSha256')),
        'node1-privileged-ci-absence-unverified',
    )
    node1_checked = prepare.timestamp(node1_check.get('checkedAt'))
    prepare.require(namespace_deleted <= node1_checked <= removal_captured, 'node1-privileged-ci-check-precedes-deletion')

    # Post-removal job results cross-check
    post_results = removal.get('postRemovalJobResults')
    prepare.require(isinstance(post_results, list) and bool(post_results), 'missing-post-removal-job-results')
    matrix_post_runs = matrix.get('postRemovalRuns')
    prepare.require(isinstance(matrix_post_runs, list) and bool(matrix_post_runs), 'missing-job-matrix-runs')
    matrix_post_ids = {run.get('jobId') for run in matrix_post_runs if isinstance(run, dict)}
    removal_post_ids = set()
    for entry in post_results:
        prepare.require(
            isinstance(entry, dict)
            and prepare.identifier(entry.get('jobId'))
            and entry['jobId'] not in removal_post_ids
            and entry.get('outcome') == 'pass',
            'invalid-post-removal-job-result',
        )
        removal_post_ids.add(entry['jobId'])
    prepare.require(matrix_post_ids == removal_post_ids, 'post-removal-job-results-mismatch')
    return disabled_at, drained_at, revoke_started, ns_checked


def validate_final_result(result, records, hashes, signer_principal):
    prepare.require(result.get('accepted') is True, 'final-result-not-accepted')
    prepare.require(result.get('independentReviewAccepted') is True, 'independent-review-not-accepted')
    reviewer = result.get('reviewerPrincipal')
    prepare.require(prepare.identifier(reviewer), 'missing-reviewer-principal')
    prepare.require(
        reviewer != signer_principal and all(reviewer != record.get('operator') for record in records.values()),
        'reviewer-not-independent',
    )
    prepare.require(
        all(prepare.timestamp(record['capturedAt']) <= prepare.timestamp(result['capturedAt'])
            for record in records.values()),
        'final-result-precedes-evidence',
    )
    prepare.require(result.get('stopConditionsViolated') == [], 'stop-condition-violated')
    prepare.require(result.get('inClusterRunnerReopened') is False, 'in-cluster-runner-reopened')
    bound = result.get('evidenceSha256')
    prepare.require(isinstance(bound, dict), 'missing-result-evidence-digests')
    expected = {k: v for k, v in hashes.items() if k != 'runner-relocation-result.json'}
    prepare.require(bound == expected, 'final-result-evidence-digest-mismatch')


def check_bundle(*, bundle_dir, stage, allowed_signers, principal, ssh_keygen,
                 project=prepare.PROJECT, clock=None):
    prepare.require(stage in STAGE_FILES, 'unknown-bundle-stage')
    bundle_dir = Path(bundle_dir)
    project = Path(project)
    records, hashes, failures = {}, {}, []
    start_clock = clock or datetime.now(timezone.utc)
    try:
        trust_sha = prepare.file_digest(prepare.private_path(allowed_signers, project, file=True))
        tool_sha = prepare.file_digest(prepare.ssh_verifier_path(ssh_keygen))
    except (ValueError, OSError):
        trust_sha, tool_sha = None, None

    files = STAGE_FILES[stage]
    for name in files:
        try:
            record, record_hash = prepare.signed_input(
                bundle_dir / name, project, allowed_signers, principal, ssh_keygen,
            )
            prepare.require(
                prepare.file_digest(allowed_signers) == trust_sha
                and prepare.file_digest(prepare.ssh_verifier_path(ssh_keygen)) == tool_sha,
                'signature-trust-or-verifier-drift',
            )
            prepare.require(
                type(record.get('schemaVersion')) is int
                and record['schemaVersion'] == 1
                and record.get('story') == '4.3'
                and prepare.identifier(record.get('attemptId')),
                'wrong-evidence-scope',
            )
            prepare.require(
                prepare.timestamp(record.get('capturedAt')) <= start_clock
                < prepare.timestamp(record.get('expiresAt')),
                'stale-or-future-evidence',
            )
            records[name] = record
            hashes[name] = record_hash
        except (ValueError, OSError, UnicodeError, RecursionError, subprocess.SubprocessError) as err:
            failures.append({
                'file': name,
                'condition': str(err) if isinstance(err, prepare.EvidenceError) else 'signed-fresh-input-required',
            })

    if not failures:
        try:
            attempt_ids = {rec['attemptId'] for rec in records.values()}
            prepare.require(len(attempt_ids) == 1, 'attempt-drift')

            baseline = records['source-baseline.json']
            decisions = records['administrator-decisions.json']
            attestation = records['target-host-attestation.json']

            validate_baseline(baseline)
            validate_decisions(decisions, baseline, hashes['source-baseline.json'], project=project)
            approved_ops = set(decisions['operatorIds'])
            for rec in records.values():
                prepare.require(rec.get('operator') in approved_ops, 'unapproved-record-operator')
            same_host_evaluation = None
            if decisions.get('placementMode', 'separate-host') == 'same-host-rootless':
                same_host_evaluation, eval_hash = _load_same_host_evaluation(
                    bundle_dir, project, decisions['sameHostException']['workflowEvaluationSha256'],
                )
                prepare.require(
                    prepare.timestamp(same_host_evaluation.get('capturedAt')) <= start_clock,
                    'stale-or-future-evidence',
                )
                hashes['same-host-job-evaluation.json'] = eval_hash
            validate_target_host_attestation(
                attestation, baseline, decisions, same_host_evaluation=same_host_evaluation,
            )
            att_captured = prepare.timestamp(attestation['capturedAt'])

            if stage in ('pre-cutover', 'post-cutover', 'final'):
                isolation = records['cluster-isolation-proof.json']
                matrix = records['external-runner-job-matrix.json']

                if stage == 'pre-cutover':
                    validate_job_matrix(
                        matrix, decisions, isolation,
                        attestation_captured_at=att_captured,
                        attestation=attestation,
                    )
                    validate_cluster_isolation_proof(isolation, baseline, decisions, attestation, matrix)
                elif stage == 'post-cutover':
                    cp_disable = records['disable-scheduling-checkpoint.json']
                    prepare.require(cp_disable.get('accepted') is True, 'checkpoint-not-accepted')
                    cp_clock = prepare.timestamp(cp_disable['capturedAt'])
                    prepare.check_source(
                        baseline, decisions, cp_disable,
                        hashes['source-baseline.json'], 'disable-scheduling', cp_clock,
                    )
                    prepare.require(cp_disable.get('activeJobIds') == [], 'active-jobs-present-at-post-cutover')
                    validate_job_matrix(
                        matrix, decisions, isolation,
                        attestation_captured_at=att_captured,
                        attestation=attestation,
                        require_normal_triggers=True,
                        val_not_after=prepare.timestamp(cp_disable['collectionStartedAt']),
                        quiesced_at=cp_clock,
                    )
                    validate_cluster_isolation_proof(isolation, baseline, decisions, attestation, matrix)
                else:
                    checkpoints = {}
                    for phase in prepare.PHASES:
                        fname = f'{phase}-checkpoint.json'
                        cp = records[fname]
                        prepare.require(cp.get('accepted') is True, 'checkpoint-not-accepted')
                        cp_clock = prepare.timestamp(cp['capturedAt'])
                        prepare.check_source(
                            baseline, decisions, cp,
                            hashes['source-baseline.json'], phase, cp_clock,
                        )
                        checkpoints[fname] = cp
                    removal = records['source-removal.json']
                    result = records['runner-relocation-result.json']

                    disabled_at, drained_at, revoke_started, ns_checked = validate_source_removal(
                        removal, baseline, decisions, checkpoints, hashes, matrix,
                    )
                    validate_job_matrix(
                        matrix, decisions, isolation,
                        attestation_captured_at=att_captured,
                        attestation=attestation,
                        require_normal_triggers=True,
                        require_post_removal=True,
                        val_not_after=disabled_at,
                        quiesced_at=drained_at,
                        normal_not_after=revoke_started,
                        removal_finished_at=ns_checked,
                        removal_captured_at=prepare.timestamp(removal['capturedAt']),
                    )
                    validate_cluster_isolation_proof(
                        isolation, baseline, decisions, attestation, matrix,
                        require_post_removal=True,
                        removal_finished_at=ns_checked,
                    )
                    validate_final_result(result, records, hashes, principal)
        except (ValueError, KeyError, TypeError, OSError, UnicodeError, RecursionError) as err:
            condition = str(err) if isinstance(err, prepare.EvidenceError) else 'incomplete-evidence-schema'
            failures.append({'condition': condition})

    completion_clock = clock or datetime.now(timezone.utc)
    for name, record in records.items():
        try:
            prepare.require(
                prepare.timestamp(record['capturedAt']) <= completion_clock
                < prepare.timestamp(record['expiresAt']),
                'stale-or-future-evidence',
            )
        except ValueError:
            if not any(f.get('file') == name for f in failures):
                failures.append({'file': name, 'condition': 'stale-or-future-evidence'})

    return {
        'schemaVersion': 1,
        'story': '4.3',
        'stage': stage,
        'verificationResult': 'fail' if failures else 'pass',
        'scope': 'offline signatures and evidence consistency; no independent measurement',
        'allowedSignersSha256': trust_sha,
        'signatureVerifierSha256': tool_sha,
        'inputSha256': hashes,
        'failures': failures,
        'mutationAuthorized': False,
        'operationalAcceptance': False,
        'complete': False,
    }
