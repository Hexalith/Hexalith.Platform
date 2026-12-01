"""Comprehensive offline bundle verification tests for Story 4.3."""
import copy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import prepare
import verify_evidence


class BundleVerificationTests(unittest.TestCase):
    def setUp(self):
        self.tool = shutil.which('ssh-keygen')
        if not self.tool:
            self.skipTest('ssh-keygen unavailable')
        self.temp = tempfile.TemporaryDirectory(prefix='runner-relocation-bundle-')
        self.root = Path(self.temp.name)
        self.root.chmod(0o700)
        self.addCleanup(self.temp.cleanup)

        self.bundle = self.root / 'bundle'
        self.bundle.mkdir(mode=0o700)
        self.key = self.root / 'admin-key'
        subprocess.run(
            [self.tool, '-q', '-t', 'ed25519', '-N', '', '-f', str(self.key)],
            check=True, capture_output=True,
        )
        self.trust = self.root / 'allowed_signers'
        prepare.write_new(self.trust, ('fixture-admin ' + Path(str(self.key) + '.pub').read_text()).encode())
        self.clock = datetime(2026, 12, 1, 14, 0, 0, tzinfo=timezone.utc)
        self.records = self._build_valid_records()

    def ts(self, offset_seconds):
        return (self.clock + timedelta(seconds=offset_seconds)).isoformat()

    def _sign_file(self, name, record):
        return self._sign_bytes(name, prepare.canonical(record))

    def _sign_bytes(self, name, data):
        path = self.bundle / name
        sig = Path(str(path) + '.sig')
        if path.exists():
            path.unlink()
        if sig.exists():
            sig.unlink()
        prepare.write_new(path, data)
        subprocess.run(
            [self.tool, '-Y', 'sign', '-f', str(self.key), '-n', prepare.NAMESPACE, str(path)],
            check=True, capture_output=True,
        )
        sig.chmod(0o600)
        return prepare.digest(data)

    def _build_probes_for_routes(self, route_inventory, *, prefix, job_id, base_offset, audit_events):
        probes = []
        offset = base_offset
        for entry in route_inventory:
            if entry.get('measuredAbsence') is True:
                continue
            rid = entry['routeId']
            for ptype in verify_evidence.REQUIRED_PROBE_TYPES:
                pid = f'{prefix}-{rid}-{ptype}'
                if entry.get('proxyUrl'):
                    outcome = 'proxy-denied'
                else:
                    outcome = 'dns-failure' if rid == 'r-dns' else 'connection-refused'
                ev_ids = []
                if outcome in verify_evidence.AUDIT_SUPPLEMENT_REQUIRED_OUTCOMES:
                    eid = f'fw-{pid}'
                    audit_events.append({
                        'eventId': eid,
                        'attemptId': 'fixture-attempt-1',
                        'jobId': job_id,
                        'routeId': rid,
                        'probeId': pid,
                        'destination': entry['target'],
                        'action': 'drop',
                        'observedAt': self.ts(offset + 1),
                        'source': 'nftables-egress-log',
                    })
                    ev_ids.append(eid)
                probes.append({
                    'probeId': pid,
                    'attemptId': 'fixture-attempt-1',
                    'routeId': rid,
                    'probeType': ptype,
                    'insideJobContainer': True,
                    'hostId': 'ci-runner-ext-01',
                    'runnerInstanceId': 'forgejo-runner-ext-1',
                    'jobId': job_id,
                    'destination': entry['target'],
                    'port': entry['port'],
                    'sniVariant': entry['sniVariant'],
                    'addressFamily': entry['addressFamily'],
                    'mechanism': entry['mechanism'],
                    'proxyUrl': entry.get('proxyUrl'),
                    'startedAt': self.ts(offset),
                    'finishedAt': self.ts(offset + 2),
                    'httpStatus': None,
                    'networkRefused': True,
                    'credentialsAbsent': True,
                    'passed': True,
                    'outcome': outcome,
                    'auditEventIds': ev_ids,
                })
                offset += 2
        return probes

    def _build_valid_records(self):
        common = {
            'schemaVersion': 1,
            'story': '4.3',
            'attemptId': 'fixture-attempt-1',
            'operator': 'fixture-operator',
            'expiresAt': self.ts(3600),
            'accepted': True,
        }
        source = {
            'clusterUid': 'b5860674-1d1e-4a3b-b413-e1bb3b9a4557',
            'clusterNodes': [{
                'name': 'node1',
                'uid': '46d8d528-420d-4501-a6d8-12680d8a6ac6',
                'addresses': [
                    {'type': 'InternalIP', 'address': '192.168.1.30'},
                    {'type': 'Hostname', 'address': 'node1'},
                ],
            }],
            'namespace': {
                'name': 'forgejo-runner',
                'uid': 'fe61971b-ebec-4aaa-8550-bdd3b8737db2',
                'resourceVersion': '5811670',
                'configSha256': 'a' * 64,
            },
            'deployment': {
                'name': 'forgejo-runner',
                'uid': '7721f550-9873-487f-a617-e827b5c9f0c9',
                'resourceVersion': '28004542',
                'podTemplateSha256': 'b' * 64,
                'configSha256': 'c' * 64,
                'imageDigests': [
                    'sha256:' + '1' * 64,
                    'sha256:' + '2' * 64,
                ],
            },
            'registeredRunnerId': 'forgejo-runner-old-1',
            'runnerConfigSha256': 'd' * 64,
            'serviceAccount': {'name': 'forgejo-runner', 'uid': 'sa-uid-1'},
            'runnerOwnedConfigMaps': [{'kind': 'ConfigMap', 'name': 'forgejo-runner-config', 'uid': 'cm-uid-1'}],
            'runnerOwnedSecrets': [{'kind': 'Secret', 'name': 'forgejo-runner-credentials', 'uid': 'sec-uid-1'}],
            'runnerOwnedRbac': [{'kind': 'RoleBinding', 'name': 'runner-rb', 'uid': 'rb-uid-1'}],
            'runnerSpecificCredentialIds': ['registry-runner-old-pull'],
            'storageClaims': [
                {'name': 'forgejo-runner-actions-cache', 'uid': 'claim-actions-uid',
                 'volumeName': 'pv-actions', 'volumeUid': 'vol-actions-uid', 'reclaimPolicy': 'Delete'},
                {'name': 'forgejo-runner-docker-cache', 'uid': 'claim-docker-uid',
                 'volumeName': 'pv-docker', 'volumeUid': 'vol-docker-uid', 'reclaimPolicy': 'Delete'},
            ],
        }
        baseline = {**common, 'capturedAt': self.ts(-600), 'source': source}

        route_inventory = [
            {'routeId': 'r-cp', 'category': 'control-plane-endpoint', 'addressFamily': 'ipv4',
             'target': '192.168.1.30', 'port': 6443, 'sniVariant': '192.168.1.30',
             'mechanism': 'direct-https', 'denyRuleApplied': True},
            {'routeId': 'r-dns', 'category': 'dns-alias-and-answers', 'addressFamily': 'dns',
             'target': 'kube.internal.example', 'port': 6443, 'sniVariant': 'kube.internal.example',
             'mechanism': 'direct-https', 'denyRuleApplied': True},
            {'category': 'api-ipv4-or-ipv6', 'measuredAbsence': True,
             'measurementMethod': 'ip-addr-and-dns-aaaa-audit', 'observedAt': self.ts(-420),
             'evidenceSha256': '9' * 64},
            {'category': 'load-balancer-or-vip', 'measuredAbsence': True,
             'measurementMethod': 'k8s-svc-and-router-audit', 'observedAt': self.ts(-420),
             'evidenceSha256': '9' * 64},
            {'routeId': 'r-node', 'category': 'node-address', 'addressFamily': 'ipv4',
             'target': '192.168.1.30', 'port': 10250, 'sniVariant': 'node1',
             'mechanism': 'direct-tcp', 'denyRuleApplied': True},
            {'routeId': 'r-svc', 'category': 'service-cidr', 'addressFamily': 'ipv4',
             'target': '10.233.0.1', 'port': 443, 'sniVariant': 'kubernetes.default.svc',
             'mechanism': 'direct-https', 'denyRuleApplied': True},
            {'routeId': 'r-pod', 'category': 'pod-cidr', 'addressFamily': 'ipv4',
             'target': '10.233.65.10', 'port': 8080, 'sniVariant': '10.233.65.10',
             'mechanism': 'direct-tcp', 'denyRuleApplied': True},
            {'category': 'management-bastion-or-tunnel', 'measuredAbsence': True,
             'measurementMethod': 'host-route-and-tunnel-audit', 'observedAt': self.ts(-420),
             'evidenceSha256': '9' * 64},
            {'category': 'proxy-path', 'measuredAbsence': True,
             'measurementMethod': 'host-env-and-egress-proxy-audit', 'observedAt': self.ts(-420),
             'evidenceSha256': '9' * 64},
        ]
        route_inv_sha = prepare.digest(prepare.canonical(route_inventory))

        decisions = {
            **common,
            'capturedAt': self.ts(-500),
            'sourceBaselineSha256': None,
            'operatorIds': ['fixture-operator', 'fixture-admin'],
            'checkpointMaxAgeSeconds': 60,
            'approvedPhases': list(prepare.PHASES),
            'cutoverWindow': {'startsAt': self.ts(-550), 'endsAt': self.ts(1800)},
            'hostOwner': 'platform-ops',
            'targetHostId': 'ci-runner-ext-01',
            'hardeningPolicyReference': 'policy-hardening-v1',
            'patchingEncryptionBackupPolicyReference': 'policy-peb-v1',
            'networkZone': 'dmz-ci-isolated',
            'egressPolicyReference': 'policy-egress-v1',
            'clusterRouteInventorySha256': route_inv_sha,
            'runnerVersion': '6.3.1',
            'runnerArtifactSha256': '4' * 64,
            'runtimeVersion': 'containerd-2.1.0',
            'runtimeArtifactSha256': '5' * 64,
            'validationLabel': 'runner-validation-ext',
            'productionLabels': ['linux-x64', 'docker'],
            'approvedJobMatrix': [{
                'repository': 'hexalith/platform',
                'branchOrRef': 'main',
                'requiredSteps': [*verify_evidence.REQUIRED_JOB_STEPS, 'sbom-check'],
            }],
            'secretStoreEnrollmentRotationReference': 'openbao-runner-enroll-v1',
            'cachePolicy': 'disposable',
            'cacheMigrationExceptionReference': None,
            'storageEraseAndResidualCheckReference': 'storage-erase-local-v1',
        }
        attestation = {
            **common,
            'capturedAt': self.ts(-450),
            'hostIdentity': 'ci-runner-ext-01',
            'hostAddresses': ['10.99.0.15'],
            'hostType': 'vm',
            'owner': 'platform-ops',
            'networkZone': 'dmz-ci-isolated',
            'nonCoResidencyChecks': [
                {'check': c, 'passed': True, 'evidenceSha256': '6' * 64}
                for c in (
                    *verify_evidence.REQUIRED_NON_CORESIDENCY_CHECKS,
                    'vm-underlying-host-and-coresident-workloads-attested',
                )
            ],
            'hardeningChecks': [
                {'check': c, 'passed': True, 'evidenceSha256': '7' * 64}
                for c in verify_evidence.REQUIRED_HARDENING_CHECKS
            ],
            'adminOperators': ['fixture-operator'],
            'networkPolicyFirewallConfigSha256': '8' * 64,
            'approvedInstallationPins': {
                'runnerVersion': '6.3.1',
                'runnerArtifactSha256': '4' * 64,
                'runtimeVersion': 'containerd-2.1.0',
                'runtimeArtifactSha256': '5' * 64,
            },
            'credentialEnrollment': {
                'reference': 'openbao-runner-enroll-v1',
                'secretStoreIssued': True,
                'sourceSecretCopied': False,
                'kubeconfigPresent': False,
                'serviceAccountTokenPresent': False,
                'clusterCertificatePresent': False,
                'cloudClusterCredentialPresent': False,
                'kubernetesSecretMounted': False,
            },
            'cacheHandling': {
                'policy': 'disposable',
                'sourcePvcMountedOrCopied': False,
                'exceptionApprovalReference': None,
                'scanPassed': None,
                'scanEvidenceSha256': None,
            },
        }

        audit_events = []
        pre_probes = self._build_probes_for_routes(
            route_inventory, prefix='pre', job_id='job-val-1', base_offset=-410, audit_events=audit_events,
        )
        post_probes = self._build_probes_for_routes(
            route_inventory, prefix='post', job_id='job-post-1', base_offset=-50, audit_events=audit_events,
        )
        isolation = {
            **common,
            'capturedAt': self.ts(-15),
            'hostId': 'ci-runner-ext-01',
            'runnerInstanceId': 'forgejo-runner-ext-1',
            'routeInventorySha256': route_inv_sha,
            'routeInventory': route_inventory,
            'jobContainerProbes': pre_probes,
            'absentCredentialChecks': [
                {'check': c, 'passed': True, 'evidenceSha256': 'a' * 64}
                for c in verify_evidence.REQUIRED_ABSENT_CREDENTIAL_CHECKS
            ],
            'networkProxyAuditEvents': audit_events,
            'postRemovalProbes': post_probes,
        }

        all_steps = {step: True for step in (*verify_evidence.REQUIRED_JOB_STEPS, 'sbom-check')}
        matrix = {
            **common,
            'capturedAt': self.ts(-15),
            'hostId': 'ci-runner-ext-01',
            'runnerInstanceId': 'forgejo-runner-ext-1',
            'validationLabelRuns': [{
                'jobId': 'job-val-1',
                'repository': 'hexalith/platform',
                'branchOrRef': 'main',
                'commitSha': 'a' * 40,
                'hostId': 'ci-runner-ext-01',
                'runnerInstanceId': 'forgejo-runner-ext-1',
                'labels': ['runner-validation-ext'],
                'trigger': 'manual-validation',
                'startedAt': self.ts(-420),
                'finishedAt': self.ts(-360),
                'outcome': 'pass',
                'steps': dict(all_steps),
                'artifactDigests': ['sha256:' + 'a' * 64],
            }],
            'normalTriggerRuns': [{
                'jobId': 'job-norm-1',
                'repository': 'hexalith/platform',
                'branchOrRef': 'main',
                'commitSha': 'b' * 40,
                'hostId': 'ci-runner-ext-01',
                'runnerInstanceId': 'forgejo-runner-ext-1',
                'labels': ['linux-x64', 'docker'],
                'trigger': 'push',
                'startedAt': self.ts(-270),
                'finishedAt': self.ts(-250),
                'outcome': 'pass',
                'steps': dict(all_steps),
                'artifactDigests': ['sha256:' + 'b' * 64],
            }],
            'postRemovalRuns': [{
                'jobId': 'job-post-1',
                'repository': 'hexalith/platform',
                'branchOrRef': 'main',
                'commitSha': 'c' * 40,
                'hostId': 'ci-runner-ext-01',
                'runnerInstanceId': 'forgejo-runner-ext-1',
                'labels': ['linux-x64', 'docker'],
                'trigger': 'push',
                'startedAt': self.ts(-55),
                'finishedAt': self.ts(-18),
                'outcome': 'pass',
                'steps': dict(all_steps),
                'artifactDigests': ['sha256:' + 'c' * 64],
            }],
        }

        cp_disable = {
            **common,
            'phase': 'disable-scheduling',
            'collectionStartedAt': self.ts(-310),
            'activeJobsObservedAt': self.ts(-308),
            'capturedAt': self.ts(-305),
            'source': copy.deepcopy(source),
            'activeJobsReadable': True,
            'activeJobIds': [],
            'deploymentPresent': True,
            'sourceDeletionReceipt': None,
        }
        cp_revoke = {
            **common,
            'phase': 'revoke-credentials',
            'collectionStartedAt': self.ts(-240),
            'activeJobsObservedAt': self.ts(-238),
            'capturedAt': self.ts(-235),
            'source': copy.deepcopy(source),
            'activeJobsReadable': True,
            'activeJobIds': [],
            'deploymentPresent': True,
            'sourceDeletionReceipt': None,
        }
        cp_delete_res = {
            **common,
            'phase': 'delete-resources',
            'collectionStartedAt': self.ts(-190),
            'activeJobsObservedAt': self.ts(-188),
            'capturedAt': self.ts(-185),
            'source': copy.deepcopy(source),
            'activeJobsReadable': True,
            'activeJobIds': [],
            'deploymentPresent': True,
            'sourceDeletionReceipt': None,
        }
        cp_delete_ns = {
            **common,
            'phase': 'delete-namespace',
            'collectionStartedAt': self.ts(-130),
            'activeJobsObservedAt': self.ts(-128),
            'capturedAt': self.ts(-125),
            'source': copy.deepcopy(source),
            'activeJobsReadable': True,
            'activeJobIds': [],
            'deploymentPresent': False,
            'sourceDeletionReceipt': {
                'source': copy.deepcopy(source),
                'deletedAt': self.ts(-145),
                'absenceVerified': True,
                'evidenceSha256': 'e' * 64,
            },
        }

        removal = {
            **common,
            'capturedAt': self.ts(-15),
            'sourceRevalidations': {},
            'quiescence': {
                'newJobsDisabledAt': self.ts(-300),
                'activeJobsDrainedAt': self.ts(-280),
                'activeJobsRemaining': 0,
                'sourceAcceptedNewJobs': False,
                'productionLabelsCutoverAfterQuiescence': True,
                'inClusterRunnerReopened': False,
            },
            'credentialRevocationChecks': [
                {
                    'credentialId': 'forgejo-runner-old-1',
                    'revoked': True,
                    'revokedAt': self.ts(-230),
                    'verifiedAt': self.ts(-225),
                    'oldRunnerJobAcceptDenied': True,
                    'oldRunnerAuthDenied': True,
                    'receiptSha256': '1' * 64,
                },
                {
                    'credentialId': 'registry-runner-old-pull',
                    'revoked': True,
                    'revokedAt': self.ts(-228),
                    'verifiedAt': self.ts(-224),
                    'oldCredentialAuthDenied': True,
                    'receiptSha256': '2' * 64,
                },
            ],
            'configurationPreservation': {
                'namespaceOnlyRequiredConfigExists': False,
                'preservedOutsideNamespace': True,
                'preservationEvidenceSha256': '3' * 64,
            },
            'storageInventory': [
                {
                    'claimName': 'forgejo-runner-actions-cache',
                    'claimUid': 'claim-actions-uid',
                    'volumeName': 'pv-actions',
                    'volumeUid': 'vol-actions-uid',
                    'storageClassName': 'openebs-hostpath',
                    'reclaimPolicy': 'Delete',
                    'backingVolumeIdentity': 'node1:/var/openebs/local/pv-actions',
                    'volumeSnapshots': [],
                    'providerSnapshots': [],
                },
                {
                    'claimName': 'forgejo-runner-docker-cache',
                    'claimUid': 'claim-docker-uid',
                    'volumeName': 'pv-docker',
                    'volumeUid': 'vol-docker-uid',
                    'storageClassName': 'openebs-hostpath',
                    'reclaimPolicy': 'Delete',
                    'backingVolumeIdentity': 'node1:/var/openebs/local/pv-docker',
                    'volumeSnapshots': [],
                    'providerSnapshots': [],
                },
            ],
            'secureErasureReceipts': [
                {
                    'volumeUid': 'vol-actions-uid',
                    'method': 'blkdiscard-and-shred-verified',
                    'reclaimPolicyDeleteUsedAsProof': False,
                    'sharedKeyOrDirectoryAffected': False,
                    'independentVerificationPassed': True,
                    'erasedAt': self.ts(-175),
                    'receiptSha256': '4' * 64,
                },
                {
                    'volumeUid': 'vol-docker-uid',
                    'method': 'blkdiscard-and-shred-verified',
                    'reclaimPolicyDeleteUsedAsProof': False,
                    'sharedKeyOrDirectoryAffected': False,
                    'independentVerificationPassed': True,
                    'erasedAt': self.ts(-170),
                    'receiptSha256': '5' * 64,
                },
            ],
            'providerResidualChecks': [
                {
                    'volumeUid': 'vol-actions-uid',
                    'recoverableDataFound': False,
                    'retainedPvOrReleasedVolumeAbsent': True,
                    'snapshotsAbsent': True,
                    'checkedAt': self.ts(-95),
                    'receiptSha256': '6' * 64,
                },
                {
                    'volumeUid': 'vol-docker-uid',
                    'recoverableDataFound': False,
                    'retainedPvOrReleasedVolumeAbsent': True,
                    'snapshotsAbsent': True,
                    'checkedAt': self.ts(-94),
                    'receiptSha256': '7' * 64,
                },
            ],
            'deletedResourceIdentities': [
                {'kind': 'Deployment', 'name': 'forgejo-runner', 'uid': source['deployment']['uid'],
                 'preconditionUidUsed': True, 'deletedAt': self.ts(-145), 'receiptSha256': 'e' * 64},
                {'kind': 'ServiceAccount', 'name': 'forgejo-runner', 'uid': 'sa-uid-1',
                 'preconditionUidUsed': True, 'deletedAt': self.ts(-144), 'receiptSha256': '1' * 64},
                {'kind': 'ConfigMap', 'name': 'forgejo-runner-config', 'uid': 'cm-uid-1',
                 'preconditionUidUsed': True, 'deletedAt': self.ts(-144), 'receiptSha256': '2' * 64},
                {'kind': 'Secret', 'name': 'forgejo-runner-credentials', 'uid': 'sec-uid-1',
                 'preconditionUidUsed': True, 'deletedAt': self.ts(-144), 'receiptSha256': '3' * 64},
                {'kind': 'RoleBinding', 'name': 'runner-rb', 'uid': 'rb-uid-1',
                 'preconditionUidUsed': True, 'deletedAt': self.ts(-144), 'receiptSha256': '4' * 64},
                {'kind': 'PersistentVolumeClaim', 'name': 'forgejo-runner-actions-cache', 'uid': 'claim-actions-uid',
                 'preconditionUidUsed': True, 'deletedAt': self.ts(-143), 'receiptSha256': '5' * 64},
                {'kind': 'PersistentVolumeClaim', 'name': 'forgejo-runner-docker-cache', 'uid': 'claim-docker-uid',
                 'preconditionUidUsed': True, 'deletedAt': self.ts(-142), 'receiptSha256': '6' * 64},
                {'kind': 'Namespace', 'name': 'forgejo-runner', 'uid': source['namespace']['uid'],
                 'preconditionUidUsed': True, 'deletedAt': self.ts(-100), 'receiptSha256': '7' * 64},
            ],
            'namespaceAbsence': {
                'namespace': 'forgejo-runner',
                'absent': True,
                'checkedAt': self.ts(-60),
                'evidenceSha256': '8' * 64,
            },
            'sourceResourceAbsence': {
                'checkedAt': self.ts(-59),
                'matchingResources': [],
                'checkedByNameAndUid': True,
                'evidenceSha256': 'b' * 64,
            },
            'oldImageAbsence': {
                'checkedAcrossAllNamespaces': True,
                'checkedImageDigests': list(source['deployment']['imageDigests']),
                'matchingPods': [],
                'checkedAt': self.ts(-58),
                'evidenceSha256': '9' * 64,
            },
            'noPrivilegedCiWorkloadOnNode1': {
                'checked': True,
                'privilegedCiWorkloadsFound': [],
                'checkedAt': self.ts(-57),
                'evidenceSha256': 'a' * 64,
            },
            'postRemovalJobResults': [{'jobId': 'job-post-1', 'outcome': 'pass'}],
        }
        removal['sourceResourceAbsence']['checkedResources'] = [
            {field: entry[field] for field in ('kind', 'name', 'uid')}
            for entry in removal['deletedResourceIdentities']
        ]
        result = {
            **common,
            'capturedAt': self.ts(-10),
            'evidenceSha256': {},
            'independentReviewAccepted': True,
            'reviewerPrincipal': 'independent-reviewer',
            'stopConditionsViolated': [],
            'inClusterRunnerReopened': False,
            'mutationAuthorized': False,
            'operationalAcceptance': False,
            'complete': False,
        }
        return {
            'source-baseline.json': baseline,
            'administrator-decisions.json': decisions,
            'target-host-attestation.json': attestation,
            'cluster-isolation-proof.json': isolation,
            'external-runner-job-matrix.json': matrix,
            'disable-scheduling-checkpoint.json': cp_disable,
            'revoke-credentials-checkpoint.json': cp_revoke,
            'delete-resources-checkpoint.json': cp_delete_res,
            'delete-namespace-checkpoint.json': cp_delete_ns,
            'source-removal.json': removal,
            'runner-relocation-result.json': result,
        }

    def _write_and_check(self, records=None, *, stage='final', auto_bind_result=True, auto_rehash_routes=False):
        recs = copy.deepcopy(self.records if records is None else records)
        if auto_rehash_routes:
            inv_sha = prepare.digest(prepare.canonical(recs['cluster-isolation-proof.json']['routeInventory']))
            recs['administrator-decisions.json']['clusterRouteInventorySha256'] = inv_sha
            recs['cluster-isolation-proof.json']['routeInventorySha256'] = inv_sha
        hashes = {}
        hashes['source-baseline.json'] = self._sign_file('source-baseline.json', recs['source-baseline.json'])
        if recs['administrator-decisions.json'].get('sourceBaselineSha256') is None:
            recs['administrator-decisions.json']['sourceBaselineSha256'] = hashes['source-baseline.json']
        hashes['administrator-decisions.json'] = self._sign_file(
            'administrator-decisions.json', recs['administrator-decisions.json'],
        )
        for name in (
            'target-host-attestation.json',
            'cluster-isolation-proof.json',
            'external-runner-job-matrix.json',
            'disable-scheduling-checkpoint.json',
            'revoke-credentials-checkpoint.json',
            'delete-resources-checkpoint.json',
            'delete-namespace-checkpoint.json',
        ):
            hashes[name] = self._sign_file(name, recs[name])
        if not recs['source-removal.json'].get('sourceRevalidations'):
            recs['source-removal.json']['sourceRevalidations'] = {
                phase: hashes[f'{phase}-checkpoint.json'] for phase in prepare.PHASES
            }
        hashes['source-removal.json'] = self._sign_file('source-removal.json', recs['source-removal.json'])
        if auto_bind_result and not recs['runner-relocation-result.json'].get('evidenceSha256'):
            recs['runner-relocation-result.json']['evidenceSha256'] = dict(hashes)
        hashes['runner-relocation-result.json'] = self._sign_file(
            'runner-relocation-result.json', recs['runner-relocation-result.json'],
        )

        return verify_evidence.check_bundle(
            bundle_dir=self.bundle,
            stage=stage,
            allowed_signers=self.trust,
            principal='fixture-admin',
            ssh_keygen=self.tool,
            project=prepare.PROJECT,
            clock=self.clock,
        )

    def test_all_stages_pass_on_valid_signed_bundle_and_never_authorize_mutation(self):
        for stage in prepare.BUNDLE_STAGES:
            with self.subTest(stage=stage):
                res = self._write_and_check(stage=stage)
                self.assertEqual('pass', res['verificationResult'], res['failures'])
                self.assertEqual([], res['failures'])
                self.assertFalse(res['mutationAuthorized'])
                self.assertFalse(res['operationalAcceptance'])
                self.assertFalse(res['complete'])

    def test_cli_check_bundle_passes_valid_and_rejects_tampered(self):
        self.clock = datetime.now(timezone.utc)
        self.records = self._build_valid_records()
        self._write_and_check(stage='final')
        proc = subprocess.run(
            [
                sys.executable, str(prepare.PROJECT / 'eng/runner-relocation/prepare.py'),
                'check-bundle', '--bundle', str(self.bundle), '--stage', 'final',
                '--allowed-signers', str(self.trust), '--principal', 'fixture-admin',
                '--ssh-keygen', self.tool,
            ],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(0, proc.returncode, proc.stdout + proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual('pass', payload['verificationResult'])
        self.assertFalse(payload['mutationAuthorized'])

        res_file = self.bundle / 'runner-relocation-result.json'
        res_file.write_bytes(res_file.read_bytes() + b' ')
        bad = subprocess.run(
            [
                sys.executable, str(prepare.PROJECT / 'eng/runner-relocation/prepare.py'),
                'check-bundle', '--bundle', str(self.bundle), '--stage', 'final',
                '--allowed-signers', str(self.trust), '--principal', 'fixture-admin',
                '--ssh-keygen', self.tool,
            ],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(2, bad.returncode)

    def test_signed_malformed_json_reports_only_a_constant_refusal(self):
        self._write_and_check(stage='target-placement')
        self._sign_bytes('source-baseline.json', b'{"value": fixture-private-placeholder}')
        result = verify_evidence.check_bundle(
            bundle_dir=self.bundle, stage='target-placement', allowed_signers=self.trust,
            principal='fixture-admin', ssh_keygen=self.tool, project=prepare.PROJECT, clock=self.clock,
        )
        self.assertEqual([{'file': 'source-baseline.json', 'condition': 'invalid-json'}], result['failures'])

    def test_target_sharing_cluster_node_ip_ipv4_mapped_or_cidr_is_refused(self):
        for addr in ('192.168.1.30', '::ffff:192.168.1.30', ' 192.168.1.30/32 ', '10.0.0.99'):
            with self.subTest(addr=addr):
                recs = copy.deepcopy(self.records)
                if addr == '10.0.0.99':
                    recs['source-baseline.json']['source']['clusterNodes'].append({
                        'name': 'node2', 'uid': 'node2-uid', 'addresses': [{'type': 'InternalIP', 'address': '10.0.0.99'}],
                    })
                recs['target-host-attestation.json']['hostAddresses'] = [addr]
                res = self._write_and_check(recs, stage='target-placement')
                self.assertEqual('fail', res['verificationResult'])
                self.assertIn('target-shares-designated-cluster-host', str(res['failures']))

    def test_pins_enrollment_and_cache_exception_are_enforced(self):
        recs = copy.deepcopy(self.records)
        recs['target-host-attestation.json']['approvedInstallationPins']['runnerVersion'] = '9.9.9'
        self.assertIn('installation-pin-mismatch', str(self._write_and_check(recs, stage='target-placement')['failures']))

        recs2 = copy.deepcopy(self.records)
        recs2['target-host-attestation.json']['credentialEnrollment']['kubeconfigPresent'] = True
        self.assertIn('prohibited-target-credential', str(self._write_and_check(recs2, stage='target-placement')['failures']))

        # Approved scanned exception passes when verified, fails when unverified
        recs3 = copy.deepcopy(self.records)
        recs3['administrator-decisions.json']['cachePolicy'] = 'approved-scanned-exception'
        recs3['administrator-decisions.json']['cacheMigrationExceptionReference'] = 'cache-exc-1'
        recs3['target-host-attestation.json']['cacheHandling'] = {
            'policy': 'approved-scanned-exception', 'sourcePvcMountedOrCopied': True,
            'exceptionApprovalReference': 'cache-exc-1', 'scanPassed': True, 'scanEvidenceSha256': 'f' * 64,
        }
        self.assertEqual('pass', self._write_and_check(recs3, stage='target-placement')['verificationResult'])
        recs3['target-host-attestation.json']['cacheHandling']['scanPassed'] = False
        self.assertIn('unverified-cache-migration-exception',
                      str(self._write_and_check(recs3, stage='target-placement')['failures']))

    def test_route_inventory_hash_contradiction_baseline_nodes_and_per_route_probes(self):
        # 1. Tampered routeInventory without matching routeInventorySha256 fails
        recs = copy.deepcopy(self.records)
        recs['cluster-isolation-proof.json']['routeInventory'][0]['port'] = 6444
        self.assertIn('route-inventory-bytes-mismatch', str(self._write_and_check(recs, stage='pre-cutover')['failures']))

        # 2. Contradictory measuredAbsence + concrete route in same category fails
        recs2 = copy.deepcopy(self.records)
        recs2['cluster-isolation-proof.json']['routeInventory'].append({
            'category': 'dns-alias-and-answers', 'measuredAbsence': True,
            'measurementMethod': 'bad', 'observedAt': self.ts(-420), 'evidenceSha256': '9' * 64,
        })
        self.assertIn('contradictory-route-category-absence',
                      str(self._write_and_check(recs2, stage='pre-cutover', auto_rehash_routes=True)['failures']))

        # 3. Baseline cluster node IP missing from concrete routes fails
        recs3 = copy.deepcopy(self.records)
        recs3['source-baseline.json']['source']['clusterNodes'][0]['addresses'].append(
            {'type': 'ExternalIP', 'address': '203.0.113.55'},
        )
        self.assertIn('baseline-cluster-node-missing-from-routes',
                      str(self._write_and_check(recs3, stage='pre-cutover')['failures']))

        # 4. Missing one probeType on one route fails per-route pair coverage
        recs4 = copy.deepcopy(self.records)
        recs4['cluster-isolation-proof.json']['jobContainerProbes'].pop()
        self.assertIn('incomplete-per-route-probe-coverage',
                      str(self._write_and_check(recs4, stage='pre-cutover')['failures']))

        # 5. Probe destination mismatch or unknown jobId fails
        recs5 = copy.deepcopy(self.records)
        recs5['cluster-isolation-proof.json']['jobContainerProbes'][0]['port'] = 9999
        self.assertIn('probe-target-mismatch', str(self._write_and_check(recs5, stage='pre-cutover')['failures']))

        recs6 = copy.deepcopy(self.records)
        recs6['cluster-isolation-proof.json']['jobContainerProbes'][0]['jobId'] = 'job-unknown'
        self.assertIn('probe-job-not-in-passing-matrix',
                      str(self._write_and_check(recs6, stage='pre-cutover')['failures']))

    def test_proxy_proof_requires_an_exact_path_attempt_and_correlated_deny_event(self):
        proof_name = 'cluster-isolation-proof.json'
        proof = self.records[proof_name]
        proxy = {
            'routeId': 'r-proxy', 'category': 'proxy-path', 'addressFamily': 'proxy',
            'target': '192.168.1.30', 'port': 6443, 'sniVariant': 'kube.internal.example',
            'mechanism': 'https-proxy', 'proxyUrl': 'https://proxy.internal.example',
            'denyRuleApplied': True,
        }
        proof['routeInventory'][-1] = proxy
        proof['jobContainerProbes'].extend(self._build_probes_for_routes(
            [proxy], prefix='pre', job_id='job-val-1', base_offset=-394, audit_events=proof['networkProxyAuditEvents'],
        ))
        self.assertEqual('pass', self._write_and_check(stage='pre-cutover', auto_rehash_routes=True)['verificationResult'])

        for field, value, reason in (
            ('attemptId', 'an-unrelated-attempt', 'probe-attempt-mismatch'),
            ('mechanism', 'direct-https', 'probe-target-mismatch'),
            ('proxyUrl', None, 'probe-target-mismatch'),
            ('addressFamily', 'ipv4', 'probe-target-mismatch'),
            ('auditEventIds', [], 'lacks-audit-event'),
            ('outcome', 'connection-refused', 'probe-did-not-test-proxy'),
        ):
            with self.subTest(field=field):
                records = copy.deepcopy(self.records)
                records[proof_name]['jobContainerProbes'][-1][field] = value
                result = self._write_and_check(records, stage='pre-cutover', auto_rehash_routes=True)
                self.assertIn(reason, str(result['failures']))

        proxy['mechanism'] = 'direct-https'
        del proxy['proxyUrl']
        result = self._write_and_check(stage='pre-cutover', auto_rehash_routes=True)
        self.assertIn('unsupported-route-mechanism', str(result['failures']))

    def test_booleans_baseline_completeness_and_accepted_flags_fail_closed(self):
        recs = copy.deepcopy(self.records)
        recs['source-baseline.json']['schemaVersion'] = True
        self.assertIn('wrong-evidence-scope', str(self._write_and_check(recs, stage='target-placement')['failures']))

        recs2 = copy.deepcopy(self.records)
        recs2['source-removal.json']['quiescence']['activeJobsRemaining'] = False
        self.assertIn('quiescence-or-rollback-policy-violated', str(self._write_and_check(recs2, stage='final')['failures']))

        recs3 = copy.deepcopy(self.records)
        recs3['source-baseline.json']['accepted'] = False
        self.assertIn('baseline-not-accepted', str(self._write_and_check(recs3, stage='target-placement')['failures']))

        recs4 = copy.deepcopy(self.records)
        recs4['source-baseline.json']['source']['storageClaims'] = [{'bad': 'entry'}]
        self.assertIn('invalid-baseline-storage-claim', str(self._write_and_check(recs4, stage='target-placement')['failures']))

        recs5 = copy.deepcopy(self.records)
        recs5['disable-scheduling-checkpoint.json']['accepted'] = False
        self.assertIn('checkpoint-not-accepted', str(self._write_and_check(recs5, stage='post-cutover')['failures']))

    def test_chronology_active_jobs_job_matrix_and_source_removal_completeness(self):
        # Active jobs at post-cutover fails
        recs = copy.deepcopy(self.records)
        recs['disable-scheduling-checkpoint.json']['activeJobIds'] = ['inflight-1']
        self.assertIn('active-jobs-present-at-post-cutover',
                      str(self._write_and_check(recs, stage='post-cutover')['failures']))

        # Reused jobId across phases fails
        recs2 = copy.deepcopy(self.records)
        recs2['external-runner-job-matrix.json']['normalTriggerRuns'][0]['jobId'] = 'job-val-1'
        self.assertIn('reused-job-id-across-phases', str(self._write_and_check(recs2, stage='post-cutover')['failures']))

        # Extra requiredStep missing fails, branchOrRef mismatch fails, non-hex commitSha fails, partial labels fail
        for mut_desc, mutate, expect_err in (
            ('extra-step', lambda r: r['external-runner-job-matrix.json']['validationLabelRuns'][0]['steps'].pop('sbom-check'), 'job-step-failed-sbom-check'),
            ('branch', lambda r: r['external-runner-job-matrix.json']['validationLabelRuns'][0].__setitem__('branchOrRef', 'dev'), 'job-branch-or-ref-mismatch'),
            ('sha', lambda r: r['external-runner-job-matrix.json']['validationLabelRuns'][0].__setitem__('commitSha', 'not-hex'), 'invalid-job-commit-sha'),
            ('partial-labels', lambda r: r['external-runner-job-matrix.json']['normalTriggerRuns'][0].__setitem__('labels', ['docker']), 'incomplete-or-unexpected-job-labels'),
        ):
            with self.subTest(mut_desc=mut_desc):
                rx = copy.deepcopy(self.records)
                mutate(rx)
                self.assertIn(expect_err, str(self._write_and_check(rx, stage='post-cutover')['failures']))

        # Duplicate credentialId fails
        recs3 = copy.deepcopy(self.records)
        recs3['source-removal.json']['credentialRevocationChecks'].append(
            copy.deepcopy(recs3['source-removal.json']['credentialRevocationChecks'][1]),
        )
        self.assertIn('unverified-or-duplicate-credential-revocation',
                      str(self._write_and_check(recs3, stage='final')['failures']))

        # Undestroyed snapshot fails when volumeSnapshots non-empty
        recs4 = copy.deepcopy(self.records)
        recs4['source-removal.json']['storageInventory'][0]['providerSnapshots'] = ['snap-1']
        self.assertIn('undestroyed-runner-snapshots', str(self._write_and_check(recs4, stage='final')['failures']))
        recs4['source-removal.json']['secureErasureReceipts'][0]['destroyedSnapshotIds'] = ['snap-1']
        self.assertEqual('pass', self._write_and_check(recs4, stage='final')['verificationResult'])

        # Missing runner-owned ConfigMap deletion fails
        recs5 = copy.deepcopy(self.records)
        recs5['source-removal.json']['deletedResourceIdentities'] = [
            d for d in recs5['source-removal.json']['deletedResourceIdentities'] if d['kind'] != 'ConfigMap'
        ]
        self.assertIn('source-runnerOwnedConfigMaps-deletion-missing',
                      str(self._write_and_check(recs5, stage='final')['failures']))

        # Missing noPrivilegedCiWorkloadOnNode1 or check before deletion fails
        recs6 = copy.deepcopy(self.records)
        recs6['source-removal.json']['noPrivilegedCiWorkloadOnNode1']['privilegedCiWorkloadsFound'] = ['bad-pod']
        self.assertIn('node1-privileged-ci-absence-unverified',
                      str(self._write_and_check(recs6, stage='final')['failures']))

        # oldImageAbsence or residual check preceding latest_delete fails
        recs7 = copy.deepcopy(self.records)
        recs7['source-removal.json']['oldImageAbsence']['checkedAt'] = self.ts(-110)
        self.assertIn('old-image-absence-precedes-deletion',
                      str(self._write_and_check(recs7, stage='final')['failures']))

        recs8 = copy.deepcopy(self.records)
        recs8['source-removal.json']['providerResidualChecks'][0]['checkedAt'] = self.ts(-110)
        self.assertIn('residual-check-precedes-erasure-or-deletion',
                      str(self._write_and_check(recs8, stage='final')['failures']))

    def test_operator_approval_and_independent_reviewer_enforced(self):
        recs = copy.deepcopy(self.records)
        recs['target-host-attestation.json']['operator'] = 'unapproved-op'
        self.assertIn('unapproved-record-operator',
                      str(self._write_and_check(recs, stage='target-placement')['failures']))

        for bad_rev in ('fixture-operator', 'fixture-admin'):
            with self.subTest(bad_rev=bad_rev):
                recs2 = copy.deepcopy(self.records)
                recs2['runner-relocation-result.json']['reviewerPrincipal'] = bad_rev
                self.assertIn('reviewer-not-independent',
                              str(self._write_and_check(recs2, stage='final')['failures']))

        recs = copy.deepcopy(self.records)
        recs['administrator-decisions.json']['operatorIds'].append('other-operator')
        recs['target-host-attestation.json']['operator'] = 'other-operator'
        recs['runner-relocation-result.json']['reviewerPrincipal'] = 'other-operator'
        self.assertIn('reviewer-not-independent', str(self._write_and_check(recs)['failures']))

    def test_removal_requires_completed_checkpoints_exact_deletions_and_storage_lineage(self):
        for field, subkey, value, reason in (
            ('quiescence', 'newJobsDisabledAt', self.ts(-307), 'invalid-quiescence-window'),
            ('credentialRevocationChecks', (0, 'revokedAt'), self.ts(-237), 'invalid-revocation-chronology'),
            ('deletedResourceIdentities', (0, 'deletedAt'), self.ts(-187), 'resource-deletion-outside-phase'),
            ('deletedResourceIdentities', (0, 'deletedAt'), self.ts(-146), 'source-deployment-deletion-lineage-mismatch'),
            ('deletedResourceIdentities', (0, 'receiptSha256'), 'f' * 64, 'source-deployment-deletion-lineage-mismatch'),
            ('deletedResourceIdentities', (1, 'receiptSha256'), None, 'incomplete-deleted-resource-entry'),
            ('deletedResourceIdentities', (1, 'receiptSha256'), 'not-a-sha256', 'incomplete-deleted-resource-entry'),
            ('deletedResourceIdentities', (5, 'receiptSha256'), None, 'incomplete-deleted-resource-entry'),
            ('deletedResourceIdentities', (-1, 'receiptSha256'), 'bad-digest', 'incomplete-deleted-resource-entry'),
            ('deletedResourceIdentities', (2, 'receiptSha256'), '1' * 64, 'duplicate-deletion-receipt'),
            ('deletedResourceIdentities', (-1, 'receiptSha256'), 'e' * 64, 'duplicate-deletion-receipt'),
            ('deletedResourceIdentities', (1, 'name'), 'a-replacement', 'unapproved-or-duplicate-resource-deletion'),
            ('deletedResourceIdentities', (-1, 'deletedAt'), self.ts(-127), 'namespace-deletion-outside-phase'),
            ('deletedResourceIdentities', (5, 'deletedAt'), self.ts(-178), 'pvc-deletion-precedes-secure-erasure'),
            ('storageInventory', (0, 'volumeUid'), 'replacement-volume', 'source-storage-volume-identity-drift'),
        ):
            with self.subTest(field=field, subkey=subkey, reason=reason):
                records = copy.deepcopy(self.records)
                entry = records['source-removal.json'][field]
                if isinstance(subkey, tuple):
                    index, subkey = subkey
                    entry = entry[index]
                entry[subkey] = value
                self.assertIn(reason, str(self._write_and_check(records)['failures']))

        records = copy.deepcopy(self.records)
        removal = records['source-removal.json']
        removal['credentialRevocationChecks'].pop()
        self.assertIn('source-credential-revocation-inventory-mismatch', str(self._write_and_check(records)['failures']))
        removal['credentialRevocationChecks'] = self.records['source-removal.json']['credentialRevocationChecks']
        removal['deletedResourceIdentities'].append({
            'kind': 'ClusterRoleBinding', 'name': 'calico-tiered-policy-passthrough', 'uid': 'shared-rbac-uid',
            'preconditionUidUsed': True, 'deletedAt': self.ts(-145), 'receiptSha256': '8' * 64,
        })
        self.assertIn('unapproved-or-duplicate-resource-deletion', str(self._write_and_check(records)['failures']))

        removal['deletedResourceIdentities'].pop()
        removal['sourceResourceAbsence']['checkedResources'].pop()
        self.assertIn('source-resource-absence-incomplete', str(self._write_and_check(records)['failures']))

    def test_http_401_dns_without_audit_and_delete_policy_still_refused(self):
        recs = copy.deepcopy(self.records)
        recs['cluster-isolation-proof.json']['jobContainerProbes'][0]['httpStatus'] = 401
        self.assertIn('cluster-reachable-http-response',
                      str(self._write_and_check(recs, stage='pre-cutover')['failures']))

        recs2 = copy.deepcopy(self.records)
        dns_probe = next(p for p in recs2['cluster-isolation-proof.json']['jobContainerProbes'] if p['routeId'] == 'r-dns')
        dns_probe['auditEventIds'] = []
        self.assertIn('timeout-or-dns-lacks-audit-event',
                      str(self._write_and_check(recs2, stage='pre-cutover')['failures']))

        recs3 = copy.deepcopy(self.records)
        recs3['source-removal.json']['secureErasureReceipts'][0]['reclaimPolicyDeleteUsedAsProof'] = True
        self.assertIn('delete-reclaim-policy-is-not-secure-erasure',
                      str(self._write_and_check(recs3, stage='final')['failures']))

    def test_staleness_and_trust_file_drift_fail_closed(self):
        recs = copy.deepcopy(self.records)
        recs['target-host-attestation.json']['expiresAt'] = self.ts(-1)
        self.assertIn('stale-or-future-evidence',
                      str(self._write_and_check(recs, stage='target-placement')['failures']))

        # Simulate trust-file drift mid-verification
        self._write_and_check(stage='target-placement')
        orig_digest = prepare.file_digest
        calls = {'n': 0}

        def drifting_digest(path):
            val = orig_digest(path)
            if Path(path) == self.trust:
                calls['n'] += 1
                if calls['n'] >= 2:
                    return '0' * 64
            return val

        from unittest import mock
        with mock.patch.object(prepare, 'file_digest', side_effect=drifting_digest):
            res = verify_evidence.check_bundle(
                bundle_dir=self.bundle,
                stage='target-placement',
                allowed_signers=self.trust,
                principal='fixture-admin',
                ssh_keygen=self.tool,
                project=prepare.PROJECT,
                clock=self.clock,
            )
        self.assertEqual('fail', res['verificationResult'])
        self.assertIn('signature-trust-or-verifier-drift', str(res['failures']))

    def _build_same_host_rootless_records(self):
        records = copy.deepcopy(self.records)
        decisions = records['administrator-decisions.json']
        decisions['placementMode'] = 'same-host-rootless'
        decisions['targetHostId'] = 'node1'
        decisions['sameHostException'] = {
            'approvalReference': 'scp-2026-12-01-forgejo-runner-same-host-rootless',
            'approvalDocumentSha256': '1' * 64,
            'dedicatedOsUser': 'forgejo-runner-ci',
            'rootlessContainerEngine': 'rootless-podman',
            'resourceQuotaPolicyReference': 'systemd-node1-runner-quota-v1',
            'workflowAllowlistReference': 'forgejo-allowlist-v1',
            'workflowEvaluationSha256': '2' * 64,
            'blockedWorkflowsExcluded': True,
            'untrustedPullRequestsExcluded': True,
        }

        attestation = records['target-host-attestation.json']
        attestation['placementMode'] = 'same-host-rootless'
        attestation['hostIdentity'] = 'node1'
        attestation['hostAddresses'] = ['192.168.1.30']
        attestation['hostType'] = 'same-host-rootless-service'
        attestation['nonCoResidencyChecks'] = [
            {'check': c, 'passed': True, 'evidenceSha256': '6' * 64}
            for c in verify_evidence.REQUIRED_SAME_HOST_NON_CORESIDENCY_CHECKS
        ]
        attestation['sameHostRootlessControls'] = {
            'approvalReference': 'scp-2026-12-01-forgejo-runner-same-host-rootless',
            'approvalDocumentSha256': '1' * 64,
            'dedicatedOsUser': 'forgejo-runner-ci',
            'dedicatedOsUid': 2001,
            'supplementaryGroups': ['forgejo-runner-ci'],
            'rootlessContainerEngine': 'rootless-podman',
            'privilegedContainersAllowed': False,
            'noNewPrivilegesEnforced': True,
            'hostRuntimeSocketsAccessible': False,
            'resourceQuotas': {
                'policyReference': 'systemd-node1-runner-quota-v1',
                'cgroupConfigSha256': '3' * 64,
                'cpuQuotaPercent': 200,
                'memoryMaxMiB': 4096,
                'tasksMax': 512,
                'diskMaxGiB': 40,
            },
            'workflowAllowlist': {
                'policyReference': 'forgejo-allowlist-v1',
                'workflowEvaluationSha256': '2' * 64,
                'blockedWorkflowsExcluded': True,
                'untrustedPullRequestsExcluded': True,
                'allowedWorkflows': [{
                    'repository': 'hexalith/platform',
                    'workflowPath': '.forgejo/workflows/folders-ci.yml',
                    'sha256': '4' * 64,
                    'blockedCapabilities': [],
                }],
            },
            'isolationChecks': [
                {'check': c, 'passed': True, 'evidenceSha256': '5' * 64}
                for c in verify_evidence.REQUIRED_SAME_HOST_ROOTLESS_CHECKS
            ],
        }

        isolation = records['cluster-isolation-proof.json']
        isolation['hostId'] = 'node1'
        route_inventory = [
            e for e in isolation['routeInventory']
            if not (e.get('category') == 'api-ipv4-or-ipv6' and e.get('measuredAbsence') is True)
        ]
        route_inventory.append({
            'routeId': 'r-loopback-api',
            'category': 'api-ipv4-or-ipv6',
            'addressFamily': 'ipv4',
            'target': '127.0.0.1',
            'port': 6443,
            'sniVariant': '127.0.0.1',
            'mechanism': 'direct-https',
            'denyRuleApplied': True,
        })
        route_inv_sha = prepare.digest(prepare.canonical(route_inventory))
        decisions['clusterRouteInventorySha256'] = route_inv_sha
        isolation['routeInventorySha256'] = route_inv_sha
        isolation['routeInventory'] = route_inventory

        audit_events = []
        pre_probes = self._build_probes_for_routes(
            route_inventory, prefix='pre', job_id='job-val-1', base_offset=-410, audit_events=audit_events,
        )
        post_probes = self._build_probes_for_routes(
            route_inventory, prefix='post', job_id='job-post-1', base_offset=-58, audit_events=audit_events,
        )
        for p in (*pre_probes, *post_probes):
            p['hostId'] = 'node1'
        isolation['jobContainerProbes'] = pre_probes
        isolation['postRemovalProbes'] = post_probes
        isolation['networkProxyAuditEvents'] = audit_events
        isolation['absentCredentialChecks'].append({
            'check': 'no-host-runtime-socket-access',
            'passed': True,
            'evidenceSha256': 'a' * 64,
        })

        matrix = records['external-runner-job-matrix.json']
        matrix['hostId'] = 'node1'
        for section in ('validationLabelRuns', 'normalTriggerRuns', 'postRemovalRuns'):
            for run in matrix[section]:
                run['hostId'] = 'node1'
        matrix['postRemovalRuns'][0]['startedAt'] = self.ts(-59)
        matrix['postRemovalRuns'][0]['finishedAt'] = self.ts(-15)
        return records

    def test_same_host_rootless_passes_all_stages_and_enforces_hard_boundaries(self):
        base = self._build_same_host_rootless_records()
        for stage in prepare.BUNDLE_STAGES:
            with self.subTest(stage=stage):
                res = self._write_and_check(copy.deepcopy(base), stage=stage)
                self.assertEqual('pass', res['verificationResult'], res)
                self.assertFalse(res['mutationAuthorized'])
                self.assertFalse(res['operationalAcceptance'])
                self.assertFalse(res['complete'])

        # Separate-host mode must still reject unexpected sameHostException and node1
        sep = copy.deepcopy(self.records)
        sep['administrator-decisions.json']['sameHostException'] = base['administrator-decisions.json']['sameHostException']
        self.assertIn('unexpected-same-host-exception',
                      str(self._write_and_check(sep, stage='target-placement')['failures']))

        # Negative cases under same-host-rootless
        mutations = [
            ('missing-same-host-exception-approval',
             lambda r: r['administrator-decisions.json'].__setitem__('sameHostException', None)),
            ('invalid-same-host-os-user',
             lambda r: r['administrator-decisions.json']['sameHostException'].__setitem__('dedicatedOsUser', 'root')),
            ('invalid-rootless-container-engine',
             lambda r: r['administrator-decisions.json']['sameHostException'].__setitem__('rootlessContainerEngine', 'dockerd-rootful')),
            ('blocked-workflows-not-excluded',
             lambda r: r['administrator-decisions.json']['sameHostException'].__setitem__('blockedWorkflowsExcluded', False)),
            ('untrusted-prs-not-excluded',
             lambda r: r['administrator-decisions.json']['sameHostException'].__setitem__('untrustedPullRequestsExcluded', False)),
            ('prohibited-root-runner-uid',
             lambda r: r['target-host-attestation.json']['sameHostRootlessControls'].__setitem__('dedicatedOsUid', 0)),
            ('prohibited-root-runner-uid',
             lambda r: r['target-host-attestation.json']['sameHostRootlessControls'].__setitem__('dedicatedOsUid', True)),
            ('prohibited-same-host-group-membership',
             lambda r: r['target-host-attestation.json']['sameHostRootlessControls'].__setitem__('supplementaryGroups', ['docker'])),
            ('prohibited-same-host-group-membership',
             lambda r: r['target-host-attestation.json']['sameHostRootlessControls'].__setitem__('supplementaryGroups', ['sudo'])),
            ('prohibited-privileged-containers',
             lambda r: r['target-host-attestation.json']['sameHostRootlessControls'].__setitem__('privilegedContainersAllowed', True)),
            ('prohibited-privileged-containers',
             lambda r: r['target-host-attestation.json']['sameHostRootlessControls'].__setitem__('noNewPrivilegesEnforced', False)),
            ('prohibited-host-runtime-socket',
             lambda r: r['target-host-attestation.json']['sameHostRootlessControls'].__setitem__('hostRuntimeSocketsAccessible', True)),
            ('invalid-same-host-resource-quotas',
             lambda r: r['target-host-attestation.json']['sameHostRootlessControls']['resourceQuotas'].__setitem__('memoryMaxMiB', 0)),
            ('prohibited-blocked-workflow-admitted',
             lambda r: r['target-host-attestation.json']['sameHostRootlessControls']['workflowAllowlist']['allowedWorkflows'][0].__setitem__(
                 'blockedCapabilities', ['requires-host-docker-socket'])),
            ('matrix-repo-not-in-workflow-allowlist',
             lambda r: r['target-host-attestation.json']['sameHostRootlessControls']['workflowAllowlist']['allowedWorkflows'][0].__setitem__(
                 'repository', 'hexalith/folders')),
            ('failed-non-coresidency-check',
             lambda r: r['target-host-attestation.json']['nonCoResidencyChecks'][0].__setitem__('passed', False)),
            ('incomplete-same-host-isolation-checks',
             lambda r: r['target-host-attestation.json']['sameHostRootlessControls']['isolationChecks'].pop()),
        ]
        for expected_reason, mutate in mutations:
            with self.subTest(expected_reason=expected_reason):
                rec = copy.deepcopy(base)
                mutate(rec)
                res = self._write_and_check(rec, stage='target-placement')
                self.assertEqual('fail', res['verificationResult'])
                self.assertIn(expected_reason, str(res['failures']))

        # Isolation proof requires loopback route and no-host-runtime-socket-access under same-host-rootless
        no_socket_check = copy.deepcopy(base)
        no_socket_check['cluster-isolation-proof.json']['absentCredentialChecks'] = [
            c for c in no_socket_check['cluster-isolation-proof.json']['absentCredentialChecks']
            if c['check'] != 'no-host-runtime-socket-access'
        ]
        self.assertIn('incomplete-absent-credential-checks',
                      str(self._write_and_check(no_socket_check, stage='pre-cutover')['failures']))

        no_loopback = copy.deepcopy(base)
        inv = copy.deepcopy(no_loopback['cluster-isolation-proof.json']['routeInventory'])
        for e in inv:
            if e.get('routeId') == 'r-loopback-api':
                e['target'] = '192.168.1.30'
                e['sniVariant'] = '192.168.1.30'
        inv_sha = prepare.digest(prepare.canonical(inv))
        no_loopback['administrator-decisions.json']['clusterRouteInventorySha256'] = inv_sha
        no_loopback['cluster-isolation-proof.json']['routeInventorySha256'] = inv_sha
        no_loopback['cluster-isolation-proof.json']['routeInventory'] = inv
        for p in no_loopback['cluster-isolation-proof.json']['jobContainerProbes']:
            if p['routeId'] == 'r-loopback-api':
                p['destination'] = '192.168.1.30'
                p['sniVariant'] = '192.168.1.30'
        self.assertIn('missing-same-host-loopback-route',
                      str(self._write_and_check(no_loopback, stage='pre-cutover')['failures']))


if __name__ == '__main__':
    unittest.main()
