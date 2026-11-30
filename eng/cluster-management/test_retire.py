"""Real detached signatures and injected native transport exercise fail-closed execution."""
import copy
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from evidence import Attempt, canonical, digest, file_digest, write_new
from qualify import project_resource
import retire
from retire import Native as ProductionNative
from rehearse import api_path, PhaseExecutor, Fixture


def object_(api, kind, name, namespace=None, **fields):
    meta = {'name': name, 'uid': kind + '-' + name, 'resourceVersion': '1'}
    if namespace:
        meta['namespace'] = namespace
    return {'apiVersion': api, 'kind': kind, 'metadata': meta, **fields}


class MemoryNative(retire.Native):
    """Keep real phase guards, explicit dispatch and signing; inject only API observations."""
    live = {}
    fault = None
    sent = []

    def __init__(self, args, attempt):
        super().__init__(args, attempt)
        self.live = copy.deepcopy(type(self).live)

    def census(self):
        self.raw_inventory_by_uid = copy.deepcopy(self.live)
        self.observe_bound_leases()
        inventory = [project_resource(v) for v in self.live.values()]
        self.discovery = {(v['apiVersion'], v['kind']): (v['kind'].lower() + 's', bool(v['namespace'])) for v in inventory}
        source = {'sourceClusterUid': 'Namespace-kube-system', 'nativeEndpoint': 'https://native.test:6443',
                  'capturedAt': retire.now(), 'resources': inventory, 'coverage': []}
        source['resolvedNativeConfigurationSha256'] = self.resolved_configuration()
        return inventory, source

    def resolved_configuration(self):
        credential = getattr(self.args, 'referenced_credential', None)
        return digest(self.args.kubeconfig.read_bytes() + (credential.read_bytes() if credential else b''))

    def settled_inventory(self):
        return self.census()[0], True

    def transport(self, argv, input=None, **kwargs):
        verb = next(v for v in argv if v in ('get', 'delete', 'replace'))
        path = argv[argv.index('--raw') + 1]
        raw = next((v for v in self.live.values() if api_path(self.discovery, project_resource(v)) == path), None)
        if verb == 'get':
            return subprocess.CompletedProcess(argv, 0, canonical(raw), b'') if raw else subprocess.CompletedProcess(
                argv, 1, b'', b'Error from server (NotFound): absent\n')
        type(self).sent.append((verb, path, json.loads(input)))
        if type(self).fault == 'conflict':
            return subprocess.CompletedProcess(argv, 1, b'', b'Error from server (Conflict): changed\n')
        if verb == 'delete':
            del self.live[raw['metadata']['uid']]
        else:
            self.live[raw['metadata']['uid']] = json.loads(input)
        if type(self).fault == 'protected-deletion':
            self.live.pop('PersistentVolumeClaim-data', None)
        if type(self).fault == 'authority-drift':
            self.live['ClusterRoleBinding-jpiquot-cluster-admin']['roleRef']['name'] = 'view'
        if type(self).fault == 'recreate':
            changed = copy.deepcopy(raw)
            changed['metadata']['uid'] += '-recreated'
            self.live[changed['metadata']['uid']] = changed
        if type(self).fault == 'activate-authority':
            account = object_('v1', 'ServiceAccount', 'kubesphere.users.jpiquot', 'kubesphere-system')
            self.live[account['metadata']['uid']] = account
        return subprocess.CompletedProcess(argv, 0, b'{}', b'')


@unittest.skipUnless(shutil.which('ssh-keygen'), 'SSH signatures require ssh-keygen')
class RetirementTests(unittest.TestCase):
    sealed = {}
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.repo = self.root / 'repo'
        (self.repo / 'eng/kubernetes-upgrade').mkdir(parents=True)
        (self.repo / 'eng/kubernetes-upgrade/MAINTENANCE.md').write_text('immutable maintenance proposal')
        self.key = self.root / 'signer'
        subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', str(self.key)], check=True)
        self.trust = self.root / 'allowed_signers'
        self.trust.write_text('admin namespaces="hexalith-recovery,hexalith-retirement" ' + self.key.with_suffix('.pub').read_text())
        self.trust.chmod(0o600)
        self.kubeconfig = self.root / 'native-config'
        self.kubeconfig.write_text('explicit native configuration')
        self.kubeconfig.chmod(0o600)
        self.age = self.root / 'age'
        self.age.write_text('#!/bin/sh\nexit 0\n')
        self.age.chmod(0o700)
        self.preflight = self.root / 'preflight'
        self.backup = self.root / 'backup'
        self.preflight.mkdir(mode=0o700)
        self.backup.mkdir(mode=0o700)
        raw = [object_('v1', 'Namespace', 'kube-system'), object_('v1', 'Namespace', 'kubesphere-system'),
               object_('v1', 'PersistentVolumeClaim', 'data', 'application-data', spec={'volumeName': 'data-pv'}, status={'phase': 'Bound'}),
               object_('v1', 'PersistentVolume', 'data-pv', spec={'claimRef': {'uid': 'PersistentVolumeClaim-data',
                   'namespace': 'application-data', 'name': 'data'}}),
               object_('rbac.authorization.k8s.io/v1', 'ClusterRoleBinding', 'native-admin', roleRef={
                   'apiGroup': 'rbac.authorization.k8s.io', 'kind': 'ClusterRole', 'name': 'cluster-admin'},
                   subjects=[{'kind': 'User', 'name': 'independent-administrator'}])]
        raw += [object_('postgresql.cnpg.io/v1', 'Cluster', 'keycloak-postgres', 'keycloak')]
        raw += [object_('apps/v1', 'StatefulSet', name, namespace, spec={'replicas': 1})
                for namespace, name in [('openbao', 'hexalith-keys'), ('hexalith-memories', 'redis-stack'),
                                        ('hexalith-memories', 'falkordb'), ('hexalith-memories', 'access-telemetry-postgresql')]]
        for api, kind, namespace, name in sorted(retire.AUTHORITY, key=str):
            fields = {'roleRef': {'apiGroup': 'rbac.authorization.k8s.io', 'kind': 'ClusterRole', 'name': 'cluster-admin'}} \
                if kind == 'ClusterRoleBinding' else {}
            raw.append(object_(api, kind, name, namespace, **fields))
        for name in ('manager-a', 'manager-b'):
            manager = object_('apps/v1', 'Deployment', name, 'kubesphere-system', spec={'replicas': 1, 'template': {'spec': {'containers': []}}})
            manager['metadata']['annotations'] = {'meta.helm.sh/release-name': 'ks-core',
                'meta.helm.sh/release-namespace': 'kubesphere-system'}
            raw.append(manager)
        MemoryNative.live = {v['metadata']['uid']: v for v in raw}
        MemoryNative.sent, MemoryNative.fault = [], None
        self.created_native = []
        type(self).sealed = {}
        self.original_run = subprocess.run
        self.encrypt_patch = patch.object(Attempt, 'encrypt', self.seal)
        self.encrypt_patch.start()
        self.native_patch = patch('retire.Native', self.native)
        self.native_patch.start()
        self.transport_patch = patch('retire.subprocess.run', self.dispatch)
        self.transport_patch.start()
        self.rehearsals = {'catalog': {'records': 'unit-test-injected-receipts'}, 'namespaces': {'records': 'unit-test-injected-receipts'}}
        self.rehearsal_patch = patch('retire.validate_rehearsals', return_value=self.rehearsals)
        self.rehearsal_patch.start()
        self.args = retire.parser().parse_args(['--attempt-id', 'planning', '--execution-attempt-id', 'execution',
            '--operator', 'admin', '--context', 'explicit-native', '--recipient', 'admin-recipient',
            '--readback-recipient', 'readback-recipient', '--administrator-principal', 'admin',
            '--project-root', str(self.repo), '--evidence-root', str(self.root / 'custody'), '--kubeconfig', str(self.kubeconfig),
            '--kubectl', '/usr/bin/true', '--helm', '/usr/bin/true', '--age', str(self.age), '--ssh-keygen', shutil.which('ssh-keygen'),
            '--readback-identity', str(self.key), '--allowed-signers', str(self.trust), '--receipt-key', str(self.key),
            '--catalog-rehearsal', str(self.root / 'catalog'), '--namespace-rehearsal', str(self.root / 'namespaces')])

    def tearDown(self):
        for p in (self.rehearsal_patch, self.transport_patch, self.native_patch, self.encrypt_patch):
            p.stop()
        self.temp.cleanup()

    @staticmethod
    def seal(self, name, plaintext, age, recipient):
        # Crypto lifecycle itself has dedicated tests in test_evidence.py. This injection keeps
        # arbitrary raw content out of records and allows real SSH verification in the integration path.
        ciphertext = b'SEALED:' + digest(plaintext).encode()
        RetirementTests.sealed[ciphertext] = plaintext
        write_new(self.directory / (name + '.age'), ciphertext)
        entry = {'file': name + '.age', 'plaintextSha256': digest(plaintext), 'ciphertextSha256': digest(ciphertext),
                 'ciphertextBytes': len(ciphertext), 'recipientStanzas': [], 'readbackVerified': True}
        self.exports.append(entry)
        return entry

    def native(self, args, attempt):
        result = MemoryNative(args, attempt)
        self.created_native.append(result)
        return result

    def dispatch(self, argv, **kwargs):
        if '--decrypt' in argv:
            return subprocess.CompletedProcess(argv, 0, type(self).sealed[kwargs['input']], b'')
        if '--raw' in argv:
            return self.created_native[-1].transport(argv, **kwargs)
        return self.original_run(argv, **kwargs)

    def signed(self, directory, name, value, namespace='hexalith-retirement'):
        path = directory / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(canonical(value))
        path.chmod(0o600)
        self.original_run(['ssh-keygen', '-Y', 'sign', '-n', namespace, '-f', str(self.key), str(path)],
                          check=True, capture_output=True)
        Path(str(path) + '.sig').chmod(0o600)
        return digest(path.read_bytes())

    def recent(self, **values):
        return {'capturedAt': retire.now(), 'expiresAt': (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(), **values}

    def plan(self):
        directory, state = retire.run(self.args)
        self.assertEqual(state, 'proposed', json.loads((directory / 'result.json').read_bytes()))
        self.assertEqual(MemoryNative.sent, [])
        self.assertFalse((self.repo / '_bmad-output/implementation-artifacts/evidence/epic-4/4-26').exists())
        plan_path = directory / 'plan.json'
        plan = json.loads(plan_path.read_bytes())
        self.assertEqual(plan['attemptId'], 'execution')
        self.assertFalse(plan['productionApproved'])
        self.assertEqual(len(plan['retainedAuthorityUids']),
                         4 if self.args.retained_audit_absence_decision else 5)
        self.args.plan = plan_path
        self.args.attempt_id, self.args.execute, self.args.arm_attempt = 'execution', True, 'execution'
        self.args.preflight, self.args.backup_bundle, self.args.approval = self.preflight, self.backup, self.root / 'approval.json'
        self.populate_gate(plan)
        return plan

    def populate_gate(self, plan):
        policy = self.recent(trustRootSha256=file_digest(self.trust), administratorPrincipal='admin',
                             maximumValidationAgeSeconds=900, maximumRecoveryAgeSeconds=3600, maximumPlanAgeSeconds=900)
        hashes = {'retirement-policy.json': self.signed(self.preflight, 'retirement-policy.json', policy)}
        if plan.get('retainedAuditAbsenceDecision'):
            path = self.args.retained_audit_absence_decision
            hashes['retained-audit-absence-decision.json'] = self.signed(path.parent, path.name,
                                                                          json.loads(path.read_bytes()))
        backup_hashes = {}
        policy40 = {'recoveryId': 'current-recovery', 'systems': {w: {'maximumProofAgeSeconds': 3600}
                                                                  for w in ('keycloak', 'openbao', 'memories')}}
        policy40['systems']['memories'].update(requiredStores=['access-telemetry-postgresql', 'falkordb', 'redis-stack'], rpoSeconds=1800)
        telemetry = self.recent(sourceClusterUid=plan['sourceClusterUid'], sourceUid='StatefulSet-access-telemetry-postgresql',
            measuredRpo={'seconds': 1, 'withinPolicy': True}, artifactEncrypted=True,
            artifact={'key': 'memories/current-recovery/telemetry-postgresql.dump.age', 'versionId': 'immutable-version',
                      'bytes': 123, 'sha256': 'a' * 64},
            isolatedTargetUids={k: 'isolated-' + k for k in ('namespace', 'statefulSet', 'pvc', 'pv')},
            checks={k: True for k in ('snapshotHolderAliveThroughDump', 'sameSnapshotDumpAndCanaries',
                'quiescedSequencesStable', 'completeObjectCoverage', 'sourceAndTargetCanariesEqual',
                'targetRolesNoLoginOrSuperuser', 'sourceFenced', 'isolatedTarget', 'sourceResumedAndHealthy',
                'targetCleanupComplete', 'independentValidatorReadback')},
            evidence={k: {'path': 'memories/telemetry/' + k + '.json', 'sha256': digest(k.encode())}
                      for k in ('capture', 'isolation', 'comparison', 'restore', 'resume', 'cleanup')})
        retention = (datetime.now(timezone.utc) + timedelta(days=31)).isoformat()
        manifest = dict(policy40, objects=[dict(telemetry['artifact'], system='memories', readBy='validator',
            contentLength=123, readBackSha256='a' * 64, serverSideEncryption='AES256', objectLockMode='COMPLIANCE',
            objectLockRetainUntil=retention, retentionApi={'mode': 'COMPLIANCE', 'retainUntil': retention})],
            localEvidence=list(telemetry['evidence'].values()))
        namespace = 'hexalith-recovery'
        for name in retire.BACKUP_FILES[:2]:
            backup_hashes[name] = self.signed(self.backup, name, manifest if name.startswith('manifest/') else policy40, namespace)
        proof_uids = {'keycloak': 'Cluster-keycloak-postgres', 'openbao': 'StatefulSet-hexalith-keys',
                      'memories': {'redis-stack': 'StatefulSet-redis-stack', 'falkordb': 'StatefulSet-falkordb',
                                   'access-telemetry-postgresql': 'StatefulSet-access-telemetry-postgresql'}}
        for name in (retire.BACKUP_FILES[2], *retire.BACKUP_FILES[4:7], retire.BACKUP_FILES[3]):
            record = self.recent(recoveryId='current-recovery', verificationResult='pass',
                policySha256=backup_hashes[retire.BACKUP_FILES[0]], evidenceManifestSha256=backup_hashes[retire.BACKUP_FILES[1]],
                assembledAt=retire.now(), sourceUid='Namespace-kube-system', measuredRpo={'withinPolicy': True})
            if name in retire.BACKUP_FILES[4:7]:
                system = name.split('/')[0]
                record.update(system=system, runKind='final', sourceUid=proof_uids[system])
                if system == 'memories':
                    record['telemetryPostgresql'] = telemetry
            if name == retire.BACKUP_FILES[3]:
                record['proofs'] = {system: {'sha256': backup_hashes[proof],
                    'signatureSha256': file_digest(str(self.backup / proof) + '.sig')}
                    for system, proof in zip(('keycloak', 'openbao', 'memories'), retire.BACKUP_FILES[4:7])}
            backup_hashes[name] = self.signed(self.backup, name, record, namespace)
        validation = self.recent(recoveryId='current-recovery', verificationResult='pass', dryRun=False,
            policySha256=backup_hashes[retire.BACKUP_FILES[0]], evidenceManifestSha256=backup_hashes[retire.BACKUP_FILES[1]],
            gateSha256=backup_hashes['gate/backup-gate.json'], validatedAt=retire.now(), inputs={name: {
                'sha256': sha, 'signatureSha256': file_digest(str(self.backup / name) + '.sig'), 'signatureVerified': True}
                for name, sha in backup_hashes.items()}, summary={'fail': 0, 'skipped': 0},
            checks=[{'status': 'pass'}, {'id': 'memories-telemetry-postgresql', 'status': 'pass',
                                       'proofSha256': digest(canonical(telemetry))}],
            providerReadBack={'manifestObjectsReRead': 3, 'manifestObjectsMatching': 3})
        backup_hashes[retire.BACKUP_FILES[-1]] = self.signed(self.backup, retire.BACKUP_FILES[-1], validation, namespace)
        base = dict(attemptId='execution', planSha256=file_digest(self.args.plan),
                    sourceClusterUid=plan['sourceClusterUid'], verificationResult='pass')
        records = {
            'recovery-validation.json': dict(backupInputs=backup_hashes, independentOffNodeReadback=True, readOnlyValidatorCredentialUsed=True),
            'console-closure.json': dict(story='4.2', accepted=True, externalPathIndependent=True, publicConsoleDenied=True, publicOidcPassed=True),
            'external-etcd-recovery-point.json': dict(snapshotIntegrityVerified=True, encrypted=True, immutableOffNodeVersion='version-1',
                independentReadbackVerified=True, sourceMemberId='source-member', revision=10, keyCount=20,
                keyHash='1' * 64, canarySha256='2' * 64, configurationSha256='3' * 64),
            'external-etcd-isolated-restore.json': dict(targetClusterUid='distinct-restored-target', targetMemberId='new-member',
                sourceFenced=True, isolated=True, memberHealthy=True, cleanupVerified=True, revision=10, keyCount=20,
                keyHash='1' * 64, canarySha256='2' * 64),
            'node-recovery-bundle.json': dict(encrypted=True, independentReadbackVerified=True, configurationMatchesSource=True,
                ownerModesPreserved=True, testedRecoveryProcedure=True, immutableOffNodeVersion='node-version-1', configurationSha256='3' * 64),
            'native-access.json': dict(clusterAdminBindingUid='ClusterRoleBinding-native-admin', directPrivateAccess=True,
                administratorAccessVerified=True, independentCustodyReadback=True, breakGlassIndependent=True),
            'pre-retirement-health.json': dict(nativeApi=True, dns=True, cni=True, storage=True, admission=True,
                publicApplications=True, publicOidc=True, authenticatedWorkloads={w: True for w in retire.WORKLOADS})}
        for name in retire.GATE_FILES:
            if name in ('external-etcd-isolated-restore.json', 'node-recovery-bundle.json'):
                records[name]['recoveryPointSha256'] = hashes['external-etcd-recovery-point.json']
            hashes[name] = self.signed(self.preflight, name, self.recent(**base, **records[name]))
        approval = self.recent(kind='production-retirement-approval', approvedBy='Administrator', **base,
            preflightInputs=hashes, backupInputs=backup_hashes, rehearsals=plan['rehearsals'],
            **{k: plan[k] for k in ('codeSha256', 'procedureSha256', 'toolSha256', 'maintenanceSha256')},
            allowlistSha256=digest(canonical(plan['actions'])), outageScope='approved workload interruption scope',
            incidentOwner='Administrator', recoveryOwner='Administrator', operator='admin', incidentChannel='approved-channel',
            stopConditions='stop at first refusal or failed outcome', recoveryConditions='new incident decision; isolated restore only',
            windowStart=(datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(),
            windowEnd=(datetime.now(timezone.utc) + timedelta(hours=1)).isoformat())
        self.signed(self.root, 'approval.json', approval)

    def result(self):
        directory, state = retire.run(self.args)
        return state, json.loads((directory / 'result.json').read_bytes())

    def telemetry_contract(self):
        plan = self.plan()
        load = lambda name: json.loads((self.backup / name).read_bytes())
        return [load('memories/memories-restore-proof.json'), load('policy/recovery-policy.json'),
                load('manifest/evidence-manifest.json'), load('validation/validation.json'), plan, 3600]

    def test_complete_three_store_signed_handoff_requires_explicit_telemetry_semantics(self):
        values = self.telemetry_contract()
        retire.validate_memories_telemetry(*values)
        attacks = [lambda x: x[0].pop('telemetryPostgresql'),
                   lambda x: x[0]['sourceUid'].pop('access-telemetry-postgresql'),
                   lambda x: x[1]['systems']['memories'].pop('requiredStores'),
                   lambda x: x[0]['telemetryPostgresql'].update(sourceUid='wrong-source'),
                   lambda x: x[0]['telemetryPostgresql'].update(sourceClusterUid='wrong-cluster')]
        for attack in attacks:
            changed = copy.deepcopy(values)
            attack(changed)
            with self.subTest(attack=attack), self.assertRaises(ValueError):
                retire.validate_memories_telemetry(*changed)
        for check in values[0]['telemetryPostgresql']['checks']:
            for mutation in ('omit', 'false'):
                changed = copy.deepcopy(values)
                checks = changed[0]['telemetryPostgresql']['checks']
                if mutation == 'omit':
                    checks.pop(check)
                else:
                    checks[check] = False
                with self.subTest(check=check, mutation=mutation), self.assertRaises(ValueError):
                    retire.validate_memories_telemetry(*changed)

    def test_telemetry_artifact_and_independent_validator_binding_cannot_be_substituted(self):
        values = self.telemetry_contract()
        attacks = [lambda x: x[0]['telemetryPostgresql'].update(artifactEncrypted=False),
                   lambda x: x[0]['telemetryPostgresql']['artifact'].update(key='memories/other/telemetry-postgresql.dump.age'),
                   lambda x: x[0]['telemetryPostgresql']['artifact'].update(versionId='other-version'),
                   lambda x: x[0]['telemetryPostgresql']['artifact'].update(bytes=124),
                   lambda x: x[0]['telemetryPostgresql']['artifact'].update(sha256='b' * 64),
                   lambda x: x[2].update(objects=[]),
                   lambda x: x[2]['objects'].append(copy.deepcopy(x[2]['objects'][0])),
                   lambda x: x[2]['objects'][0].update(readBy='writer'),
                   lambda x: x[2]['objects'][0].update(contentLength=124),
                   lambda x: x[2]['objects'][0].update(serverSideEncryption=None),
                   lambda x: x[2]['objects'][0].update(objectLockMode='GOVERNANCE'),
                   lambda x: x[2]['objects'][0]['retentionApi'].update(mode='GOVERNANCE'),
                   lambda x: x[2]['objects'][0].update(objectLockRetainUntil=retire.now())]
        for attack in attacks:
            changed = copy.deepcopy(values)
            attack(changed)
            with self.subTest(attack=attack), self.assertRaises(ValueError):
                retire.validate_memories_telemetry(*changed)

    def test_telemetry_actual_evidence_and_final_validation_digest_are_required(self):
        values = self.telemetry_contract()
        attacks = [lambda x: x[0]['telemetryPostgresql']['evidence'].pop('resume'),
                   lambda x: x[0]['telemetryPostgresql']['evidence']['cleanup'].update(sha256='b' * 64),
                   lambda x: x[0]['telemetryPostgresql']['evidence']['restore'].update(path='memories/telemetry/../other'),
                   lambda x: x[2].update(localEvidence=[]),
                   lambda x: x[3].update(checks=[]),
                   lambda x: x[3]['checks'][1].update(status='fail'),
                   lambda x: x[3]['checks'][1].update(proofSha256='c' * 64),
                   lambda x: x[3]['checks'].append(copy.deepcopy(x[3]['checks'][1]))]
        for attack in attacks:
            changed = copy.deepcopy(values)
            attack(changed)
            with self.subTest(attack=attack), self.assertRaises(ValueError):
                retire.validate_memories_telemetry(*changed)

    def test_telemetry_freshness_rpo_and_distinct_target_identity_are_required(self):
        values = self.telemetry_contract()
        attacks = [lambda x: x[0]['telemetryPostgresql'].update(expiresAt=retire.now()),
                   lambda x: x[0]['telemetryPostgresql'].update(capturedAt=(datetime.now(timezone.utc)-timedelta(hours=2)).isoformat()),
                   lambda x: x[0]['telemetryPostgresql']['measuredRpo'].update(seconds=1801),
                   lambda x: x[0]['telemetryPostgresql']['measuredRpo'].update(seconds=True),
                   lambda x: x[0]['telemetryPostgresql']['measuredRpo'].update(withinPolicy=False),
                   lambda x: x[0]['telemetryPostgresql']['isolatedTargetUids'].update(statefulSet='StatefulSet-access-telemetry-postgresql'),
                   lambda x: x[0]['telemetryPostgresql']['isolatedTargetUids'].update(pvc='isolated-pv')]
        for attack in attacks:
            changed = copy.deepcopy(values)
            attack(changed)
            with self.subTest(attack=attack), self.assertRaises(ValueError):
                retire.validate_memories_telemetry(*changed)

    def authenticated_telemetry_refusal(self, mutate, expected):
        self.plan()
        memory_path = self.backup / 'memories/memories-restore-proof.json'
        proof = json.loads(memory_path.read_bytes())
        mutate(proof)
        self.modify_signed(memory_path, proof, namespace='hexalith-recovery')
        memory_sha = file_digest(memory_path)
        self.modify_signed(self.backup / 'gate/backup-gate.json', {
            'proofs': {**json.loads((self.backup / 'gate/backup-gate.json').read_bytes())['proofs'],
                       'memories': {'sha256': memory_sha, 'signatureSha256': file_digest(str(memory_path) + '.sig')}}},
                           namespace='hexalith-recovery')
        validation = json.loads((self.backup / 'validation/validation.json').read_bytes())
        for name in retire.BACKUP_FILES[:-1]:
            validation['inputs'][name] = {'sha256': file_digest(self.backup / name), 'signatureVerified': True,
                                         'signatureSha256': file_digest(str(self.backup / name) + '.sig')}
        validation['gateSha256'] = file_digest(self.backup / 'gate/backup-gate.json')
        validation['checks'][1]['proofSha256'] = digest(canonical(proof.get('telemetryPostgresql')))
        self.modify_signed(self.backup / 'validation/validation.json', validation, namespace='hexalith-recovery')
        hashes = {name: file_digest(self.backup / name) for name in retire.BACKUP_FILES}
        self.modify_signed(self.preflight / 'recovery-validation.json', {'backupInputs': hashes})
        approval = json.loads(self.args.approval.read_bytes())
        approval['backupInputs'] = hashes
        approval['preflightInputs']['recovery-validation.json'] = file_digest(self.preflight / 'recovery-validation.json')
        self.modify_signed(self.args.approval, approval)
        state, result = self.result()
        self.assertEqual(state, 'failed-closed', result)
        self.assertEqual(expected, result['reasonCode'])
        self.assertEqual(MemoryNative.sent, [])

    def test_real_signed_rebound_old_pair_only_proof_refuses_before_mutation(self):
        def old_pair(proof):
            proof['sourceUid'].pop('access-telemetry-postgresql')
            proof.pop('telemetryPostgresql')
        self.authenticated_telemetry_refusal(old_pair, 'workload-proof-source-drift')

    def test_real_signed_rebound_missing_telemetry_proof_refuses_before_mutation(self):
        self.authenticated_telemetry_refusal(lambda p: p.pop('telemetryPostgresql'), 'memories-telemetry-recovery-incomplete')

    def test_real_signed_rebound_false_same_snapshot_refuses_before_mutation(self):
        self.authenticated_telemetry_refusal(
            lambda p: p['telemetryPostgresql']['checks'].update(sameSnapshotDumpAndCanaries=False),
            'memories-telemetry-recovery-incomplete')

    def test_real_signed_rebound_wrong_immutable_telemetry_version_refuses_before_mutation(self):
        self.authenticated_telemetry_refusal(
            lambda p: p['telemetryPostgresql']['artifact'].update(versionId='substituted-version'),
            'memories-telemetry-recovery-incomplete')

    def modify_signed(self, path, update, namespace='hexalith-retirement'):
        value = json.loads(path.read_bytes())
        value.update(update)
        Path(str(path) + '.sig').unlink()
        self.signed(path.parent, path.name, value, namespace)

    def test_shared_phase_execution_and_real_plan_to_execute_handoff(self):
        self.assertIs(Fixture.native_retire, PhaseExecutor.native_retire)
        plan = self.plan()
        state, result = self.result()
        self.assertEqual(state, 'retired-awaiting-acceptance', result)
        self.assertEqual(len(MemoryNative.sent), 2)
        self.assertFalse(result['productionRetirementAccepted'])
        self.assertEqual(result['upgradeGate'], 'closed')
        self.assertTrue((self.root / 'custody/retirement/planning/result.json').exists())
        self.assertTrue((self.root / 'custody/retirement/execution/result.json.sig').exists())
        self.assertEqual({body['preconditions']['uid'] for _, _, body in MemoryNative.sent},
                         {a['uid'] for a in plan['actions']})

    def approve_existing_audit_absence(self):
        uid = next(uid for uid, raw in MemoryNative.live.items()
                   if (raw['apiVersion'], raw['kind'], raw['metadata'].get('namespace'), raw['metadata']['name'])
                   == retire.RETAINED_AUDIT)
        del MemoryNative.live[uid]
        survivors = [project_resource(raw) for raw in MemoryNative.live.values()
                     if retire.key(project_resource(raw)) in retire.AUTHORITY]
        decision = {'kind': 'retained-audit-absence-decision', 'approvedBy': 'Administrator', 'accepted': True,
                    'disposition': 'accept-existing-absence', 'sourceClusterUid': 'Namespace-kube-system',
                    'historicalObject': {'apiVersion': retire.RETAINED_AUDIT[0], 'kind': retire.RETAINED_AUDIT[1],
                                         'namespace': None, 'name': retire.RETAINED_AUDIT[3],
                                         'uid': retire.RETAINED_AUDIT_UID},
                    'survivingRetainedObjects': survivors, 'proposalSha256': digest(b'reviewed-proposal'),
                    'decisionNoteSha256': digest(b'reviewed-note')}
        path = self.root / 'retained-audit-decision.json'
        path.write_bytes(canonical(decision))
        path.chmod(0o600)
        self.args.retained_audit_absence_decision = path
        return path

    def test_exact_accepted_audit_absence_binds_plan_signed_gate_and_preserves_four_objects(self):
        path = self.approve_existing_audit_absence()
        plan = self.plan()
        self.assertEqual(plan['retainedAuditAbsenceDecision']['sha256'], file_digest(path))
        state, result = self.result()
        self.assertEqual(state, 'retired-awaiting-acceptance', result)
        self.assertEqual(len(plan['retainedAuthorityUids']), 4)
        self.assertTrue(set(plan['retainedAuthorityUids']) <= set(MemoryNative.live))
        self.assertNotIn(retire.RETAINED_AUDIT_UID, {v['metadata']['uid'] for v in MemoryNative.live.values()})
        approval = json.loads(self.args.approval.read_bytes())
        self.assertEqual(approval['preflightInputs']['retained-audit-absence-decision.json'], file_digest(path))

    def test_missing_audit_still_requires_explicit_decision(self):
        self.approve_existing_audit_absence()
        self.args.retained_audit_absence_decision = None
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'retained-authority-incomplete')
        self.assertEqual(MemoryNative.sent, [])

    def test_pending_wrong_historical_uid_or_surviving_uid_cannot_authorize_absence(self):
        path = self.approve_existing_audit_absence()
        original = json.loads(path.read_bytes())
        updates = [lambda d: d.update(accepted=False),
                   lambda d: d['historicalObject'].update(uid='unapproved-uid'),
                   lambda d: d['survivingRetainedObjects'][0].update(uid='changed-live-uid')]
        for update in updates:
            decision = copy.deepcopy(original)
            update(decision)
            path.write_bytes(canonical(decision))
            with self.subTest(decision=decision), self.assertRaises(ValueError):
                retire.retained_audit_absence_binding(self.args,
                    [project_resource(v) for v in MemoryNative.live.values()], {'sourceClusterUid': 'Namespace-kube-system'})
        self.assertEqual(MemoryNative.sent, [])

    def test_accepted_audit_absence_does_not_allow_other_retained_objects_missing(self):
        self.approve_existing_audit_absence()
        del MemoryNative.live['User-jpiquot']
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'retained-authority-incomplete')
        self.assertEqual(MemoryNative.sent, [])

    def test_unsigned_audit_decision_refuses_before_mutation(self):
        path = self.approve_existing_audit_absence()
        self.plan()
        Path(str(path) + '.sig').unlink()
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(MemoryNative.sent, [])

    def test_changed_decision_refuses_before_mutation(self):
        path = self.approve_existing_audit_absence()
        self.plan()
        self.modify_signed(path, {'decisionNoteSha256': digest(b'different-note')})
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(MemoryNative.sent, [])

    def test_signed_approval_must_bind_the_signed_audit_decision(self):
        self.approve_existing_audit_absence()
        self.plan()
        approval = json.loads(self.args.approval.read_bytes())
        del approval['preflightInputs']['retained-audit-absence-decision.json']
        self.modify_signed(self.args.approval, {'preflightInputs': approval['preflightInputs']})
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'execution-approval-binding-mismatch')
        self.assertEqual(MemoryNative.sent, [])

    def test_audit_recreation_after_approved_absence_refuses_before_mutation(self):
        self.approve_existing_audit_absence()
        self.plan()
        raw = object_(retire.RETAINED_AUDIT[0], 'LoginRecord', retire.RETAINED_AUDIT[3])
        MemoryNative.live[raw['metadata']['uid']] = raw
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(MemoryNative.sent, [])

    def test_unarmed_gate_is_zero_mutations(self):
        self.plan()
        self.args.arm_attempt = None
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['mutationRequests'], 0)
        self.assertEqual(MemoryNative.sent, [])

    def test_stale_approval_is_zero_mutations(self):
        self.plan()
        self.modify_signed(self.args.approval, {'expiresAt': '2000-01-01T00:00:00Z'})
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'stale-or-future-evidence')
        self.assertEqual(MemoryNative.sent, [])

    def test_caller_verified_flag_cannot_replace_actual_signature(self):
        self.plan()
        value = json.loads(self.args.approval.read_bytes())
        value['signatureVerified'] = True
        self.args.approval.write_bytes(canonical(value))
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'unverified-evidence-signature')
        self.assertEqual(MemoryNative.sent, [])

    def test_plan_content_drift_is_zero_mutations(self):
        self.plan()
        MemoryNative.live['Deployment-manager-a']['spec']['replicas'] = 2
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'plan-full-content-drift')
        self.assertEqual(MemoryNative.sent, [])

    def test_conflict_stops_first_request_without_retry(self):
        self.plan()
        MemoryNative.fault = 'conflict'
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(len(MemoryNative.sent), 1)
        self.assertTrue(result['incidentDecisionRequired'])
        self.assertFalse(result['automaticRecoveryPerformed'])

    def test_unexpected_protected_deletion_stops_before_next_request(self):
        self.plan()
        MemoryNative.fault = 'protected-deletion'
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(len(MemoryNative.sent), 1)
        self.assertEqual(result['reasonCode'], 'unexpected-deletion-during-retirement')

    def test_retained_authority_change_stops_before_next_request(self):
        self.plan()
        MemoryNative.fault = 'authority-drift'
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(len(MemoryNative.sent), 1)
        self.assertEqual(result['reasonCode'], 'retained-full-content-drift')

    def test_recreated_controller_stops_before_next_request(self):
        self.plan()
        MemoryNative.fault = 'recreate'
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(len(MemoryNative.sent), 1)
        self.assertIn(result['reasonCode'], ('preserved-identity-or-binding-changed', 'controller-recreated-retired-object'))

    def test_failed_authenticated_health_is_zero_mutations(self):
        self.plan()
        self.modify_signed(self.preflight / 'pre-retirement-health.json', {'authenticatedWorkloads': {'keycloak': False}})
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'pre-retirement-authenticated-health-failed')
        self.assertEqual(MemoryNative.sent, [])

    def test_missing_recovery_or_console_gate_is_zero_mutations(self):
        self.plan()
        (self.preflight / 'console-closure.json.sig').unlink()
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(MemoryNative.sent, [])

    def test_tool_changed_after_first_request_stops_before_second(self):
        self.plan()
        original = MemoryNative.transport
        def changed(native, argv, **kwargs):
            result = original(native, argv, **kwargs)
            if len(MemoryNative.sent) == 1:
                self.age.write_text('#!/bin/sh\nexit 1\n')
            return result
        with patch.object(MemoryNative, 'transport', changed):
            state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(len(MemoryNative.sent), 1)
        self.assertEqual(result['reasonCode'], 'execution-input-changed')

    def test_credential_changed_after_first_request_stops_before_second(self):
        self.plan()
        original = MemoryNative.transport
        def changed(native, argv, **kwargs):
            result = original(native, argv, **kwargs)
            if len(MemoryNative.sent) == 1:
                self.kubeconfig.write_text('a different cluster context')
            return result
        with patch.object(MemoryNative, 'transport', changed):
            state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(len(MemoryNative.sent), 1)
        self.assertEqual(result['reasonCode'], 'execution-input-changed')

    def test_only_named_namespace_finalizer_changes_and_no_namespace_delete(self):
        namespace = MemoryNative.live['Namespace-kube-system']
        namespace['metadata']['finalizers'] = [retire.SYSTEM_WORKSPACE_FINALIZER, 'unrelated.example/retain']
        namespace['spec'] = {'finalizers': ['kubernetes']}
        self.plan()
        state, result = self.result()
        self.assertEqual(state, 'retired-awaiting-acceptance', result)
        calls = [(verb, body) for verb, path, body in MemoryNative.sent if path.endswith('/namespaces/kube-system')]
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], 'replace')
        self.assertEqual(calls[0][1]['metadata']['finalizers'], ['unrelated.example/retain'])
        self.assertEqual(calls[0][1]['spec']['finalizers'], ['kubernetes'])

    def test_live_source_identity_change_stops_before_next_request(self):
        self.plan()
        original = MemoryNative.census
        def drifted(native):
            inventory, source = original(native)
            if len(MemoryNative.sent) == 1:
                source['sourceClusterUid'] = 'different-cluster'
            return inventory, source
        with patch.object(MemoryNative, 'census', drifted):
            state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(len(MemoryNative.sent), 1)
        self.assertEqual(result['reasonCode'], 'live-source-identity-changed')

    def postflight(self, before_execute=None):
        self.plan()
        if before_execute:
            before_execute()
        state, execution = self.result()
        self.assertEqual(state, 'retired-awaiting-acceptance', execution)
        MemoryNative.live = copy.deepcopy(self.created_native[-1].live)
        self.args.assess_result = self.root / 'custody/retirement/execution/result.json'
        self.args.attempt_id, self.args.execute, self.args.arm_attempt = 'assessment', False, None
        self.args.postflight = self.root / 'postflight'
        self.args.postflight.mkdir(mode=0o700)
        base = dict(executionAttemptId='execution', planSha256=execution['outcome']['planSha256'],
                    sourceClusterUid='Namespace-kube-system', verificationResult='pass')
        records = {
            'post-retirement-health.json': dict(nativeApi=True, privateAdministration=True, dns=True, cni=True, storage=True,
                admission=True, publicApplications=True, publicOidc=True, authenticatedWorkloads={w: True for w in retire.WORKLOADS}),
            'external-console-denial.json': dict(externalPathIndependent=True, publicConsoleDenied=True),
            'external-etcd-recovery-point.json': dict(snapshotIntegrityVerified=True, encrypted=True, independentReadbackVerified=True,
                immutableOffNodeVersion='fresh-etcd-version', configurationSha256='1' * 64,
                sourceMemberId='fresh-source-member', revision=100, keyCount=200, keyHash='2' * 64, canarySha256='3' * 64),
            'node-recovery-bundle.json': dict(encrypted=True, independentReadbackVerified=True, configurationMatchesSource=True,
                ownerModesPreserved=True, testedRecoveryProcedure=True, immutableOffNodeVersion='fresh-node-version', configurationSha256='1' * 64)}
        hashes = {}
        for name, fields in records.items():
            if name == 'node-recovery-bundle.json':
                fields['recoveryPointSha256'] = hashes['external-etcd-recovery-point.json']
            hashes[name] = self.signed(self.args.postflight, name, self.recent(**base, **fields))
        return execution

    def test_failed_post_retirement_health_leaves_acceptance_and_hop_closed(self):
        self.postflight()
        self.modify_signed(self.args.postflight / 'post-retirement-health.json', {'storage': False})
        prior_requests = len(MemoryNative.sent)
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'post-retirement-authenticated-health-failed')
        self.assertEqual(len(MemoryNative.sent), prior_requests)
        self.assertFalse(result['productionRetirementAccepted'])
        self.assertEqual(result['upgradeGate'], 'closed')

    def accepted_assessment(self, setup=True):
        if setup:
            self.postflight()
        state, assessed = self.result()
        self.assertEqual(state, 'assessed-awaiting-administrator-acceptance', assessed)
        self.assertFalse(assessed['productionRetirementAccepted'])
        outcome = assessed['outcome']
        acceptance = self.recent(kind='retirement-acceptance', approvedBy='Administrator', accepted=True,
            executionAttemptId='execution', outcomeSha256=outcome['assessmentOutcomeSha256'],
            postflightInputs=outcome['postflightInputs'], executionResultSha256=outcome['executionResultSha256'],
            retainedObjects=outcome['retainedObjects'], incidents=[])
        self.signed(self.root, 'acceptance.json', acceptance)
        self.args.acceptance = self.root / 'acceptance.json'
        self.args.attempt_id = 'accepted-assessment'

    def test_signed_postflight_and_exact_administrator_acceptance(self):
        self.accepted_assessment()
        prior_requests = len(MemoryNative.sent)
        state, result = self.result()
        self.assertEqual(state, 'accepted', result)
        self.assertTrue(result['productionRetirementAccepted'])
        self.assertEqual(result['upgradeGate'], 'closed')
        self.assertEqual(len(MemoryNative.sent), prior_requests)
        path = self.root / 'custody/retirement/accepted-assessment/result.json'
        verified = self.original_run(['ssh-keygen', '-Y', 'verify', '-f', str(self.trust), '-I', 'admin',
            '-n', 'hexalith-retirement', '-s', str(path) + '.sig'], input=path.read_bytes(), capture_output=True)
        self.assertEqual(verified.returncode, 0)

    def test_assessment_refuses_appended_trust_signer_before_census(self):
        self.postflight()
        prior_requests = len(MemoryNative.sent)
        self.trust.write_text(self.trust.read_text() + 'unapproved namespaces="hexalith-retirement" ' + self.key.with_suffix('.pub').read_text())
        with patch.object(MemoryNative, 'census', side_effect=AssertionError('changed trust must fail before census')):
            state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'assessment-trust-context-or-principal-changed')
        self.assertEqual(result['mutationRequests'], 0)
        self.assertEqual(len(MemoryNative.sent), prior_requests)

    def test_assessment_refuses_wrong_receipt_key_before_census(self):
        self.postflight()
        wrong = self.root / 'assessment-wrong-key'
        self.original_run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', str(wrong)], check=True)
        self.args.receipt_key = wrong
        with patch.object(MemoryNative, 'census', side_effect=AssertionError('wrong key must fail before census')):
            state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'assessment-execution-input-changed')
        self.assertEqual(result['mutationRequests'], 0)

    def test_assessment_refuses_changed_administrator_principal(self):
        self.postflight()
        self.args.administrator_principal = 'unapproved'
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'assessment-trust-context-or-principal-changed')
        self.assertEqual(result['mutationRequests'], 0)

    def test_assessment_refuses_changed_tool_before_census(self):
        tool = self.root / 'bound-kubectl'
        shutil.copyfile('/usr/bin/true', tool)
        tool.chmod(0o700)
        self.args.kubectl = tool
        self.postflight()
        tool.write_bytes(tool.read_bytes() + b'changed tool bytes')
        with patch.object(MemoryNative, 'census', side_effect=AssertionError('changed tool must fail before census')):
            state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'assessment-execution-input-changed')
        self.assertEqual(result['mutationRequests'], 0)

    def test_assessment_refuses_cloned_cluster_uid_on_different_endpoint(self):
        self.postflight()
        original = MemoryNative.census
        def clone(native):
            inventory, source = original(native)
            source['nativeEndpoint'] = 'https://isolated-clone.test:6443'
            return inventory, source
        with patch.object(MemoryNative, 'census', clone):
            state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'assessment-source-endpoint-changed')
        self.assertEqual(result['mutationRequests'], 0)

    def test_assessment_refuses_referenced_credential_drift_with_unchanged_kubeconfig(self):
        credential = self.root / 'assessment-referenced-key'
        credential.write_text('synthetic original key')
        credential.chmod(0o600)
        self.args.referenced_credential = credential
        self.postflight()
        original_sha = file_digest(self.kubeconfig)
        credential.write_text('synthetic replaced key')
        with patch.object(MemoryNative, 'census', side_effect=AssertionError('credential drift must fail before census')):
            state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'resolved-native-configuration-changed')
        self.assertEqual(file_digest(self.kubeconfig), original_sha)
        self.assertEqual(result['mutationRequests'], 0)

    def test_accepted_receipt_wrong_actual_signer_is_never_persisted_as_accepted(self):
        self.accepted_assessment()
        wrong = self.root / 'wrong-actual-signer'
        self.original_run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', str(wrong)], check=True)
        original_dispatch = self.dispatch
        def substituted_signer(argv, **kwargs):
            if '-Y' in argv and 'sign' in argv:
                changed = list(argv)
                changed[changed.index('-f') + 1] = str(wrong)
                return self.original_run(changed, **kwargs)
            return original_dispatch(argv, **kwargs)
        with patch('retire.subprocess.run', substituted_signer):
            state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'receipt-signing-failed')
        self.assertFalse(result['productionRetirementAccepted'])
        self.assertEqual(result['mutationRequests'], 0)

    def test_missing_postflight_recovery_measurements_leave_acceptance_closed(self):
        self.postflight()
        path = self.args.postflight / 'external-etcd-recovery-point.json'
        original = json.loads(path.read_bytes())
        for field in ('sourceMemberId', 'revision', 'keyCount', 'keyHash', 'canarySha256', 'configurationSha256'):
            with self.subTest(field=field):
                value = copy.deepcopy(original)
                value.pop(field)
                Path(str(path) + '.sig').unlink()
                self.signed(path.parent, path.name, value)
                self.args.attempt_id = 'missing-point-' + field.lower()
                state, result = self.result()
                self.assertEqual(state, 'failed-closed')
                self.assertEqual(result['reasonCode'], 'external-etcd-recovery-point-incomplete')
                self.assertFalse(result['productionRetirementAccepted'])
                self.assertEqual(result['mutationRequests'], 0)

    def test_invalid_postflight_recovery_measurements_leave_acceptance_closed(self):
        self.postflight()
        path = self.args.postflight / 'external-etcd-recovery-point.json'
        original = json.loads(path.read_bytes())
        invalid = {'sourceMemberId': False, 'revision': 0, 'keyCount': True,
                   'keyHash': {}, 'canarySha256': 'not-a-digest', 'configurationSha256': 'G' * 64}
        for field, bad in invalid.items():
            with self.subTest(field=field):
                value = dict(original, **{field: bad})
                Path(str(path) + '.sig').unlink()
                self.signed(path.parent, path.name, value)
                self.args.attempt_id = 'invalid-point-' + field.lower()
                state, result = self.result()
                self.assertEqual(state, 'failed-closed')
                self.assertEqual(result['reasonCode'], 'external-etcd-recovery-point-incomplete')
                self.assertFalse(result['productionRetirementAccepted'])
                self.assertEqual(result['mutationRequests'], 0)

    def expire_after_receipt_verification(self):
        original_dispatch = self.dispatch
        class Clock(datetime):
            current = datetime.now(timezone.utc)
            @classmethod
            def now(cls, tz=None):
                return cls.current.astimezone(tz) if tz else cls.current.replace(tzinfo=None)
        final_signature = str(self.root / 'custody/retirement/accepted-assessment/result.json.sig')
        observed = []
        def delayed_verification(argv, **kwargs):
            response = original_dispatch(argv, **kwargs)
            if '-Y' in argv and 'verify' in argv and final_signature in argv:
                observed.append(True)
                Clock.current += timedelta(minutes=10)
            return response
        with patch('retire.datetime', Clock), patch('retire.subprocess.run', delayed_verification):
            state, result = self.result()
        self.assertEqual(observed, [True])
        self.assertEqual(state, 'failed-closed')
        self.assertFalse(result['productionRetirementAccepted'])
        self.assertEqual(result['mutationRequests'], 0)

    def test_postflight_expiry_during_final_signing_prevents_accepted_persistence(self):
        self.postflight()
        path = self.args.postflight / 'external-etcd-recovery-point.json'
        self.modify_signed(path, {'expiresAt': (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()})
        self.modify_signed(self.args.postflight / 'node-recovery-bundle.json', {'recoveryPointSha256': file_digest(path)})
        self.accepted_assessment(setup=False)
        self.expire_after_receipt_verification()

    def test_acceptance_expiry_during_final_signing_prevents_accepted_persistence(self):
        self.accepted_assessment()
        self.modify_signed(self.args.acceptance, {'expiresAt': (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()})
        self.expire_after_receipt_verification()

    def test_custom_iam_binding_cannot_substitute_for_independent_native_access(self):
        MemoryNative.live['ClusterRoleBinding-native-admin']['apiVersion'] = 'iam.kubesphere.io/v1beta1'
        self.plan()
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'independent-native-authority-incomplete')
        self.assertEqual(result['mutationRequests'], 0)
        self.assertEqual(MemoryNative.sent, [])

    def test_independent_native_binding_requires_native_role_reference_group(self):
        MemoryNative.live['ClusterRoleBinding-native-admin']['roleRef']['apiGroup'] = 'iam.kubesphere.io'
        self.plan()
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'independent-native-authority-incomplete')
        self.assertEqual(result['mutationRequests'], 0)
        self.assertEqual(MemoryNative.sent, [])

    def test_independent_native_binding_requires_cluster_role_reference_kind(self):
        MemoryNative.live['ClusterRoleBinding-native-admin']['roleRef']['kind'] = 'GlobalRole'
        self.plan()
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'independent-native-authority-incomplete')
        self.assertEqual(result['mutationRequests'], 0)
        self.assertEqual(MemoryNative.sent, [])

    def add_node_lease(self):
        lease = object_('coordination.k8s.io/v1', 'Lease', 'synthetic-node', 'kube-node-lease',
                        spec={'holderIdentity': 'synthetic-node', 'renewTime': '2026-10-05T10:00:00Z',
                              'leaseDurationSeconds': 40, 'leaseTransitions': 1, 'acquireTime': '2026-10-05T09:00:00Z'})
        MemoryNative.live[lease['metadata']['uid']] = lease
        return lease['metadata']['uid']

    def test_signed_plan_binds_exact_native_lease_identity_and_other_content(self):
        uid = self.add_node_lease()
        plan = self.plan()
        binding = plan['leaseRenewalBindings'][uid]
        self.assertEqual({field: binding[field] for field in retire.LEASE_IDENTITY_FIELDS},
                         {field: project_resource(MemoryNative.live[uid])[field] for field in retire.LEASE_IDENTITY_FIELDS})
        self.assertEqual(binding['originalRenewTime'], '2026-10-05T10:00:00Z')
        self.assertEqual(binding['contentWithoutRenewTimeSha256'], retire.lease_content_digest(MemoryNative.live[uid]))
        self.assertFalse(any(v['uid'] == uid for v in plan['actions']))

    def test_bound_node_lease_renewal_accepts_signed_handoff_without_lease_mutation(self):
        uid = self.add_node_lease()
        plan = self.plan()
        MemoryNative.live[uid]['spec']['renewTime'] = '2026-10-05T10:00:10.123456789Z'
        state, result = self.result()
        self.assertEqual(state, 'retired-awaiting-acceptance', result)
        self.assertEqual(len(MemoryNative.sent), 2)
        self.assertFalse(any('/leases/' in path for _, path, _ in MemoryNative.sent))
        native = self.created_native[-1]
        self.assertNotEqual(native.reviewed_content_digests[uid], plan['fullContentSha256'][uid])
        self.assertEqual(native.reviewed_content_digests[uid], retire.content_review_digest(native.original_raw[uid]))

    def test_unbound_legacy_node_lease_renewal_stays_strict_and_zero_mutations(self):
        uid = self.add_node_lease()
        with patch('retire.make_lease_bindings', return_value={}):
            self.plan()
        MemoryNative.live[uid]['spec']['renewTime'] = '2026-10-05T10:00:10Z'
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'plan-full-content-drift')
        self.assertEqual(result['mutationRequests'], 0)
        self.assertEqual(MemoryNative.sent, [])

    def test_legacy_plan_without_renewal_field_uses_full_content_digest(self):
        uid = self.add_node_lease()
        plan = self.plan()
        plan.pop('leaseRenewalBindings')
        retire.validate_plan_content(plan, MemoryNative.live)
        MemoryNative.live[uid]['spec']['renewTime'] = '2026-10-05T10:00:01Z'
        with self.assertRaisesRegex(ValueError, 'plan-full-content-drift'):
            retire.validate_plan_content(plan, MemoryNative.live)
        self.assertEqual(MemoryNative.sent, [])

    def test_bound_lease_holder_change_at_handoff_is_zero_mutations(self):
        uid = self.add_node_lease()
        self.plan()
        MemoryNative.live[uid]['spec']['renewTime'] = '2026-10-05T10:00:10Z'
        MemoryNative.live[uid]['spec']['holderIdentity'] = 'unapproved-holder'
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'lease-renewal-other-content-drift')
        self.assertEqual(result['mutationRequests'], 0)
        self.assertEqual(MemoryNative.sent, [])

    def test_bound_lease_invalid_or_missing_time_refuses_read_only_validation(self):
        uid = self.add_node_lease()
        plan = self.plan()
        for value in [None, False, '', '2026-10-05', '2026-10-05T10:00:00',
                      '2026-10-05T10:00:00.1234567890Z', '2026-10-05T10:00:00+00:99',
                      '2026-02-30T10:00:00Z', '2026-10-05T10:00:60Z']:
            with self.subTest(value=value):
                raw = copy.deepcopy(MemoryNative.live)
                raw[uid]['spec']['renewTime'] = value
                with self.assertRaisesRegex(ValueError, 'lease-renewal-invalid-time'):
                    retire.validate_plan_content(plan, raw)
                self.assertEqual(MemoryNative.sent, [])

    def test_bound_lease_future_time_is_zero_mutations(self):
        uid = self.add_node_lease()
        self.plan()
        MemoryNative.live[uid]['spec']['renewTime'] = (datetime.now(timezone.utc) + timedelta(minutes=1)).isoformat()
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'lease-renewal-future-time')
        self.assertEqual(result['mutationRequests'], 0)
        self.assertEqual(MemoryNative.sent, [])

    def test_bound_lease_nanosecond_regression_is_zero_mutations(self):
        uid = self.add_node_lease()
        MemoryNative.live[uid]['spec']['renewTime'] = '2026-10-05T10:00:00.123456789Z'
        self.plan()
        MemoryNative.live[uid]['spec']['renewTime'] = '2026-10-05T10:00:00.123456788Z'
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'lease-renewal-backwards-time')
        self.assertEqual(result['mutationRequests'], 0)

    def test_bound_lease_cannot_change_other_spec_owner_metadata_or_identity(self):
        uid = self.add_node_lease()
        plan = self.plan()
        changes=[('spec', 'leaseDurationSeconds', 41), ('spec', 'leaseTransitions', 2),
                 ('spec', 'acquireTime', '2026-10-05T09:00:01Z'),
                 ('metadata', 'ownerReferences', [{'uid': 'new-owner', 'kind': 'Node', 'name': 'new-node'}]),
                 ('metadata', 'labels', {'promoted': 'true'}), ('metadata', 'annotations', {'unknown': 'changed'}),
                 ('metadata', 'finalizers', ['unapproved-finalizer']), ('metadata', 'name', 'other-node'),
                 ('metadata', 'namespace', 'kube-system'), ('metadata', 'uid', 'recreated-lease')]
        for section, field, value in changes:
            with self.subTest(field=field):
                raw=copy.deepcopy(MemoryNative.live);raw[uid][section][field]=value
                with self.assertRaises(ValueError):
                    retire.validate_plan_content(plan, raw)
                self.assertEqual(MemoryNative.sent, [])

    def test_renewal_binding_cannot_promote_custom_lease_or_change_approved_digest(self):
        uid = self.add_node_lease()
        plan = self.plan()
        for update in [{'apiVersion':'example.test/v1'}, {'uid':'new-uid'}, {'originalRenewTime':'invalid'},
                       {'contentWithoutRenewTimeSha256':'1'*64}, {'extraExcludedField':'holderIdentity'}]:
            with self.subTest(update=update):
                changed=copy.deepcopy(plan);changed['leaseRenewalBindings'][uid].update(update)
                with self.assertRaises(ValueError):
                    retire.validate_plan_content(changed, MemoryNative.live)
                self.assertEqual(MemoryNative.sent, [])
        changed=copy.deepcopy(plan)
        changed['leaseRenewalBindings'][uid]['originalRenewTime']='2026-10-05T09:59:00Z'
        with self.assertRaisesRegex(ValueError, 'lease-renewal-binding-content-mismatch'):
            retire.validate_plan_content(changed, MemoryNative.live)

    def test_bound_retained_lease_renewal_is_checked_between_writes(self):
        uid = self.add_node_lease()
        self.plan()
        original=MemoryNative.census
        def renew(native):
            if len(MemoryNative.sent)==1:
                native.live[uid]['spec']['renewTime']='2026-10-05T10:00:10Z'
            return original(native)
        with patch.object(MemoryNative,'census',renew):
            state,result=self.result()
        self.assertEqual(state,'retired-awaiting-acceptance',result)
        self.assertEqual(len(MemoryNative.sent),2)

    def test_bound_retained_lease_other_content_drift_stops_before_second_write(self):
        uid=self.add_node_lease();self.plan();original=MemoryNative.census
        def drift(native):
            if len(MemoryNative.sent)==1:
                native.live[uid]['spec']['holderIdentity']='other-holder'
            return original(native)
        with patch.object(MemoryNative,'census',drift):
            state,result=self.result()
        self.assertEqual(state,'failed-closed')
        self.assertEqual(result['reasonCode'],'lease-renewal-other-content-drift')
        self.assertEqual(len(MemoryNative.sent),1)

    def test_bound_retained_lease_cannot_regress_below_previously_observed_renewal(self):
        uid=self.add_node_lease();self.plan();original=MemoryNative.census;advanced=[]
        def regress(native):
            if native.armed and not advanced:
                native.live[uid]['spec']['renewTime']='2026-10-05T10:00:20Z'
                advanced.append(True)
            elif len(MemoryNative.sent)==1:
                native.live[uid]['spec']['renewTime']='2026-10-05T10:00:10Z'
            return original(native)
        with patch.object(MemoryNative,'census',regress):
            state,result=self.result()
        self.assertEqual(state,'failed-closed')
        self.assertEqual(result['reasonCode'],'lease-renewal-backwards-time')
        self.assertEqual(len(MemoryNative.sent),1)

    def test_expired_approval_is_not_bypassed_by_bound_lease_renewal(self):
        uid=self.add_node_lease();self.plan()
        MemoryNative.live[uid]['spec']['renewTime']='2026-10-05T10:00:10Z'
        self.modify_signed(self.args.approval,{'expiresAt':'2000-01-01T00:00:00Z'})
        state,result=self.result()
        self.assertEqual(state,'failed-closed')
        self.assertEqual(result['reasonCode'],'stale-or-future-evidence')
        self.assertEqual(MemoryNative.sent,[])

    def test_assessment_accepts_validated_renewed_execution_baseline_and_later_renewal(self):
        uid=self.add_node_lease()
        self.postflight(before_execute=lambda:MemoryNative.live[uid]['spec'].update(renewTime='2026-10-05T10:00:10Z'))
        MemoryNative.live[uid]['spec']['renewTime']='2026-10-05T10:00:20Z'
        self.accepted_assessment(setup=False)
        MemoryNative.live[uid]['spec']['renewTime']='2026-10-05T10:00:30Z'
        prior=len(MemoryNative.sent);state,result=self.result()
        self.assertEqual(state,'accepted',result)
        self.assertEqual(len(MemoryNative.sent),prior)
        self.assertEqual(result['mutationRequests'],0)

    def test_assessment_refuses_renewal_regression_from_encrypted_execution_baseline(self):
        uid=self.add_node_lease()
        self.postflight(before_execute=lambda:MemoryNative.live[uid]['spec'].update(renewTime='2026-10-05T10:00:20Z'))
        MemoryNative.live[uid]['spec']['renewTime']='2026-10-05T10:00:10Z'
        prior=len(MemoryNative.sent);state,result=self.result()
        self.assertEqual(state,'failed-closed')
        self.assertEqual(result['reasonCode'],'lease-renewal-backwards-time')
        self.assertEqual(result['mutationRequests'],0)
        self.assertEqual(len(MemoryNative.sent),prior)

    def test_assessment_refuses_other_content_change_in_encrypted_execution_baseline(self):
        uid=self.add_node_lease();self.postflight()
        execution=json.loads(self.args.assess_result.read_bytes())
        export=next(v for v in execution['rawExports'] if v['file']=='production-before-inventory.age')
        cipher=(self.args.assess_result.parent/export['file']).read_bytes()
        raw=json.loads(type(self).sealed[cipher]);raw[uid]['spec']['holderIdentity']='unapproved-holder'
        type(self).sealed[cipher]=canonical(raw)
        prior=len(MemoryNative.sent);state,result=self.result()
        self.assertEqual(state,'failed-closed')
        self.assertEqual(result['reasonCode'],'lease-renewal-other-content-drift')
        self.assertEqual(result['mutationRequests'],0)
        self.assertEqual(len(MemoryNative.sent),prior)

    def test_relative_tool_basename_is_refused_before_native_access_or_path_lookup(self):
        local=self.root/'true';local.write_text('#!/bin/sh\nexit 99\n');local.chmod(0o700)
        self.args.kubectl=Path('true');original=Path.cwd()
        try:
            os.chdir(self.root)
            with patch.dict(os.environ,{'PATH':'/usr/bin'}),patch.object(MemoryNative,'census',side_effect=AssertionError('no native access')):
                with self.assertRaisesRegex(ValueError,'absolute-execution-tool-required'):
                    retire.run(self.args)
        finally:
            os.chdir(original)
        self.assertEqual(MemoryNative.sent,[])
        self.assertEqual(self.created_native,[])

    def add_manager_lease(self):
        raw=object_('coordination.k8s.io/v1','Lease','ks-controller-manager-leader-election','kubesphere-system',
                    spec={'holderIdentity':'ks-controller-manager','renewTime':'2026-10-05T10:00:00Z',
                          'leaseDurationSeconds':15,'leaseTransitions':1,'acquireTime':'2026-10-05T09:00:00Z'})
        MemoryNative.live[raw['metadata']['uid']]=raw
        return raw['metadata']['uid']

    def test_manager_lease_keeps_exact_checkpoint_after_validated_handoff_renewal(self):
        uid=self.add_manager_lease();self.plan()
        MemoryNative.live[uid]['spec']['renewTime']='2026-10-05T10:00:10Z'
        original=MemoryNative.transport
        def final_renewal(native,argv,**kwargs):
            if 'get' in argv and '/leases/ks-controller-manager-leader-election' in argv[argv.index('--raw')+1]:
                native.live[uid]['spec']['renewTime']='2026-10-05T10:00:20.123456789Z'
            return original(native,argv,**kwargs)
        with patch.object(MemoryNative,'transport',final_renewal),patch('rehearse.time.sleep',return_value=None):
            state,result=self.result()
        self.assertEqual(state,'retired-awaiting-acceptance',result)
        self.assertEqual(len(MemoryNative.sent),3)
        self.assertEqual(MemoryNative.sent[-1][0],'delete')
        native=self.created_native[-1]
        self.assertEqual(native.original_raw[uid]['spec']['renewTime'],'2026-10-05T10:00:10Z')
        self.assertEqual(native.reviewed_raw_by_uid[uid]['spec']['renewTime'],'2026-10-05T10:00:20.123456789Z')
        self.assertTrue((native.attempt.directory/'leader-lease-renewal-transition.json').is_file())

    def test_manager_checkpoint_object_get_refuses_nanosecond_regression_below_observed_floor(self):
        uid=self.add_manager_lease();self.plan();original=MemoryNative.transport;reads=[]
        def regressing_get(native,argv,**kwargs):
            if 'get' in argv and '/leases/ks-controller-manager-leader-election' in argv[argv.index('--raw')+1]:
                native.live[uid]['spec']['renewTime']='2026-10-05T10:00:20.123456789Z' if not reads else '2026-10-05T10:00:20.123456788Z'
                reads.append(True)
            return original(native,argv,**kwargs)
        with patch.object(MemoryNative,'transport',regressing_get),patch('rehearse.time.sleep',return_value=None):
            state,result=self.result()
        self.assertEqual(state,'failed-closed')
        self.assertEqual(result['reasonCode'],'lease-renewal-backwards-time')
        self.assertEqual(len(reads),2)
        self.assertEqual(len(MemoryNative.sent),2)
        self.assertFalse(any('/leases/' in path for _,path,_ in MemoryNative.sent))

    def manager_delete_termination(self, holder_changed=False):
        uid=self.add_manager_lease()
        config=object_('v1','ConfigMap','manager-config','kubesphere-system',data={'setting':'reviewed'})
        config['metadata']['annotations']={'meta.helm.sh/release-name':'ks-core',
                                            'meta.helm.sh/release-namespace':'kubesphere-system'}
        MemoryNative.live[config['metadata']['uid']]=config
        self.plan();original=MemoryNative.transport
        def terminating(native,argv,**kwargs):
            deleting='delete' in argv and '/leases/ks-controller-manager-leader-election' in argv[argv.index('--raw')+1]
            saved=copy.deepcopy(native.live[uid]) if deleting else None
            result=original(native,argv,**kwargs)
            if deleting:
                saved['metadata'].update(deletionTimestamp=retire.now(),deletionGracePeriodSeconds=0,
                                         finalizers=['foregroundDeletion'])
                if holder_changed:
                    saved['spec']['holderIdentity']='unapproved-holder'
                native.live[uid]=saved
            return result
        return uid,terminating

    def test_bound_lease_holder_drift_after_accepted_delete_stops_further_requests(self):
        uid,terminating=self.manager_delete_termination(holder_changed=True)
        with patch.object(MemoryNative,'transport',terminating),patch('rehearse.time.sleep',return_value=None):
            state,result=self.result()
        self.assertEqual(state,'failed-closed')
        self.assertEqual(result['reasonCode'],'lease-renewal-other-content-drift')
        self.assertEqual(len(MemoryNative.sent),3)
        self.assertFalse(any('/configmaps/' in path for _,path,_ in MemoryNative.sent))

    def test_bound_lease_legitimate_foreground_termination_preserves_content_until_absent(self):
        uid,terminating=self.manager_delete_termination();original=MemoryNative.census;seen=[]
        def collect(native):
            result=original(native)
            if uid in native.accepted_deletes and uid in native.live:
                seen.append(True)
                native.live.pop(uid)
            return result
        with patch.object(MemoryNative,'transport',terminating),patch.object(MemoryNative,'census',collect),patch('rehearse.time.sleep',return_value=None):
            state,result=self.result()
        self.assertEqual(state,'retired-awaiting-acceptance',result)
        self.assertEqual(len(seen),1)
        self.assertEqual(len(MemoryNative.sent),4)
        self.assertTrue(any('/configmaps/' in path for _,path,_ in MemoryNative.sent))

    def bound_terminating_lease_guard(self):
        uid=self.add_manager_lease()
        plan=self.plan();native=self.created_native[-1];native.plan=plan
        native.original_raw=copy.deepcopy(MemoryNative.live)
        # Isolate retention normalization: planning independently rejects an unreviewed
        # manager finalizer, while this guard must still preserve every original finalizer.
        native.original_raw[uid]['metadata']['finalizers']=['retained.example/finalizer']
        plan['fullContentSha256'][uid]=retire.content_review_digest(native.original_raw[uid])
        plan['leaseRenewalBindings'][uid]=retire.make_lease_bindings({uid:native.original_raw[uid]})[uid]
        native.accepted_deletes.add(uid)
        raw=copy.deepcopy(native.original_raw[uid])
        raw['metadata'].update(deletionTimestamp=retire.now(),deletionGracePeriodSeconds=0,
                               finalizers=['retained.example/finalizer','foregroundDeletion'])
        native.observe_bound_lease(raw)
        return native,uid,raw

    def test_bound_lease_termination_cannot_remove_original_finalizers(self):
        native,uid,raw=self.bound_terminating_lease_guard()
        for value in [None,[],['foregroundDeletion']]:
            with self.subTest(finalizers=value):
                changed=copy.deepcopy(raw)
                if value is None:
                    changed['metadata'].pop('finalizers')
                else:
                    changed['metadata']['finalizers']=value
                with self.assertRaisesRegex(ValueError,'lease-delete-state-unverified'):
                    native.observe_bound_lease(changed)
        self.assertEqual(MemoryNative.sent,[])

    def test_bound_lease_locked_termination_timestamp_cannot_disappear(self):
        native,uid,raw=self.bound_terminating_lease_guard()
        for present in [False,True]:
            with self.subTest(explicitNone=present):
                changed=copy.deepcopy(native.original_raw[uid])
                if present:
                    changed['metadata']['deletionTimestamp']=None
                with self.assertRaisesRegex(ValueError,'lease-delete-state-changed'):
                    native.observe_bound_lease(changed)
        self.assertEqual(MemoryNative.sent,[])

    def test_expiry_during_final_configuration_validation_blocks_first_write(self):
        self.plan();original=MemoryNative.resolved_configuration;delayed=[]
        class Clock(datetime):
            current=datetime.now(timezone.utc)
            @classmethod
            def now(cls,tz=None):
                return cls.current.astimezone(tz) if tz else cls.current.replace(tzinfo=None)
        def resolve(native):
            result=original(native)
            if native.armed and native.last_step.startswith('native-retire-') and not delayed:
                delayed.append(True);Clock.current+=timedelta(minutes=20)
            return result
        with patch('retire.datetime',Clock),patch.object(MemoryNative,'resolved_configuration',resolve):
            state,result=self.result()
        self.assertEqual(delayed,[True])
        self.assertEqual(state,'failed-closed')
        self.assertEqual(result['reasonCode'],'stale-or-future-evidence')
        self.assertEqual(result['mutationRequests'],0)
        self.assertEqual(MemoryNative.sent,[])

    def test_window_expiry_during_final_configuration_validation_blocks_first_write(self):
        self.plan()
        self.modify_signed(self.args.approval,{'windowEnd':(datetime.now(timezone.utc)+timedelta(seconds=20)).isoformat()})
        original=MemoryNative.resolved_configuration;delayed=[]
        class Clock(datetime):
            current=datetime.now(timezone.utc)
            @classmethod
            def now(cls,tz=None):
                return cls.current.astimezone(tz) if tz else cls.current.replace(tzinfo=None)
        def resolve(native):
            result=original(native)
            if native.armed and native.last_step.startswith('native-retire-') and not delayed:
                delayed.append(True);Clock.current+=timedelta(seconds=30)
            return result
        with patch('retire.datetime',Clock),patch.object(MemoryNative,'resolved_configuration',resolve):
            state,result=self.result()
        self.assertEqual(delayed,[True])
        self.assertEqual(state,'failed-closed')
        self.assertEqual(result['reasonCode'],'approved-gate-expired')
        self.assertEqual(result['mutationRequests'],0)
        self.assertEqual(MemoryNative.sent,[])

    def test_window_expiry_during_final_configuration_validation_stops_second_write(self):
        self.plan()
        self.modify_signed(self.args.approval,{'windowEnd':(datetime.now(timezone.utc)+timedelta(seconds=20)).isoformat()})
        original=MemoryNative.resolved_configuration;delayed=[]
        class Clock(datetime):
            current=datetime.now(timezone.utc)
            @classmethod
            def now(cls,tz=None):
                return cls.current.astimezone(tz) if tz else cls.current.replace(tzinfo=None)
        def resolve(native):
            result=original(native)
            if native.armed and len(MemoryNative.sent)==1 and native.last_step.startswith('native-retire-') and not delayed:
                delayed.append(True);Clock.current+=timedelta(seconds=30)
            return result
        with patch('retire.datetime',Clock),patch.object(MemoryNative,'resolved_configuration',resolve):
            state,result=self.result()
        self.assertEqual(delayed,[True])
        self.assertEqual(state,'failed-closed')
        self.assertEqual(result['reasonCode'],'approved-gate-expired')
        self.assertEqual(len(MemoryNative.sent),1)
        self.assertEqual(result['mutationRequests'],1)
        self.assertTrue(result['incidentDecisionRequired'])

    def namespace_only_plan(self):
        MemoryNative.live = {uid: v for uid, v in MemoryNative.live.items() if v['kind'] != 'Deployment'}
        MemoryNative.live['Namespace-kube-system']['metadata']['finalizers'] = [retire.SYSTEM_WORKSPACE_FINALIZER]
        return self.plan()

    def test_direct_protected_delete_is_refused_even_inside_approved_namespace_phase(self):
        self.namespace_only_plan()
        def invalid_delete(native, path, reviewed):
            return native.kube('wrong-action', 'delete', '--raw', path, '-f', '-', obj={
                'preconditions': {'uid': reviewed['uid'], 'resourceVersion': reviewed['resourceVersion']},
                'propagationPolicy': 'Foreground'})
        with patch.object(MemoryNative, 'remove_namespace_finalizer', invalid_delete):
            state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'request-delete-precondition-mismatch')
        self.assertEqual(result['mutationRequests'], 0)
        self.assertEqual(MemoryNative.sent, [])

    def test_direct_put_with_unrelated_content_is_refused_before_request(self):
        self.namespace_only_plan()
        def invalid_put(native, path, reviewed):
            body = copy.deepcopy(native.live[reviewed['uid']])
            body['metadata']['finalizers'] = []
            body['metadata']['annotations'] = {'unrelated.example/authority': 'new-value'}
            return native.kube('wrong-content', 'replace', '--raw', path, '-f', '-', obj=body)
        with patch.object(MemoryNative, 'remove_namespace_finalizer', invalid_put):
            state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'unapproved-finalizer-put-content')
        self.assertEqual(result['mutationRequests'], 0)
        self.assertEqual(MemoryNative.sent, [])

    def test_new_dangling_authority_subject_stops_before_second_request(self):
        self.plan()
        MemoryNative.fault = 'activate-authority'
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(len(MemoryNative.sent), 1)
        self.assertEqual(result['reasonCode'], 'retained-authority-subject-activated')

    def test_changed_helm_annotation_cannot_promote_retained_crd(self):
        raw = object_('apiextensions.k8s.io/v1', 'CustomResourceDefinition', 'retained.example', spec={})
        raw['metadata']['annotations'] = {'meta.helm.sh/release-name': 'ks-core',
                                         'meta.helm.sh/release-namespace': 'kubesphere-system'}
        MemoryNative.live[raw['metadata']['uid']] = raw
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'protected-resource-in-production-scope')
        self.assertEqual(MemoryNative.sent, [])

    def test_shared_workload_cannot_enter_scope_through_helm_annotation(self):
        raw = object_('apps/v1', 'Deployment', 'shared-identity', 'keycloak', spec={})
        raw['metadata']['annotations'] = {'meta.helm.sh/release-name': 'ks-core',
                                         'meta.helm.sh/release-namespace': 'kubesphere-system'}
        MemoryNative.live[raw['metadata']['uid']] = raw
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'shared-component-outside-manager-namespace-in-scope')
        self.assertEqual(MemoryNative.sent, [])

    def test_untrusted_receipt_signing_key_is_refused_before_arming(self):
        wrong = self.root / 'wrong-receipt-key'
        self.original_run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', str(wrong)], check=True)
        self.args.receipt_key = wrong
        self.plan()
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'unverified-evidence-signature')
        self.assertEqual(result['mutationRequests'], 0)
        self.assertEqual(MemoryNative.sent, [])

    def test_qualified_cross_namespace_counterpart_requires_exact_phase_and_labels(self):
        raw = object_('rbac.authorization.k8s.io/v1', 'RoleBinding',
                      'kubesphere:iam:system-workspace:system-workspace-admin', 'kube-system')
        raw['metadata']['labels'] = {'iam.kubesphere.io/workspacerolebinding-ref': 'system-workspace-admin',
                                     'kubesphere.io/workspace': 'system-workspace'}
        v = project_resource(raw)
        action = {**v, 'action': 'delete', 'phase': 'workspace-role-bindings'}
        retire.validate_production_scope([v], [action])
        with self.assertRaisesRegex(ValueError, 'shared-component-outside-manager-namespace-in-scope'):
            retire.validate_production_scope([v], [{**action, 'phase': 'remaining-release-objects'}])

    def test_new_manager_deployment_without_pod_refuses_required_absence_phase(self):
        self.namespace_only_plan()
        original = MemoryNative.remove_namespace_finalizer
        def new_manager(native, path, reviewed):
            raw = object_('apps/v1', 'Deployment', 'recreated-new-name', 'kubesphere-system', spec={'replicas': 1})
            native.live[raw['metadata']['uid']] = raw
            return original(native, path, reviewed)
        with patch.object(MemoryNative, 'remove_namespace_finalizer', new_manager):
            state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'manager-runtime-present-before-request')
        self.assertEqual(result['mutationRequests'], 0)
        self.assertEqual(MemoryNative.sent, [])

    def test_non_namespace_finalizer_put_requires_observed_prior_delete(self):
        MemoryNative.live = {uid: v for uid, v in MemoryNative.live.items() if v['kind'] != 'Deployment'}
        raw = object_('tenant.kubesphere.io/v1beta1', 'Workspace', 'system-workspace')
        raw['metadata']['finalizers'] = [retire.SYSTEM_WORKSPACE_FINALIZER]
        MemoryNative.live[raw['metadata']['uid']] = raw
        self.plan()
        def invalid_put(native, path, uid, finalizer):
            body = copy.deepcopy(native.live[uid])
            body['metadata']['finalizers'] = []
            return native.kube('no-delete-put', 'replace', '--raw', path, '-f', '-', obj=body)
        with patch.object(MemoryNative, 'native_retire', return_value={'outcome': 'native-delete-accepted'}), \
             patch.object(MemoryNative, 'remove_named_finalizer', invalid_put):
            state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'named-finalizer-delete-state-unverified')
        self.assertEqual(result['mutationRequests'], 0)
        self.assertEqual(MemoryNative.sent, [])

    def test_cluster_scoped_shared_kinds_cannot_enter_scope_through_helm_annotation(self):
        for api, kind in [('v1', 'Node'), ('storage.k8s.io/v1', 'CSIDriver')]:
            with self.subTest(kind=kind):
                raw = object_(api, kind, 'shared-cluster-component')
                raw['metadata']['annotations'] = {'meta.helm.sh/release-name': 'ks-core',
                                                 'meta.helm.sh/release-namespace': 'kubesphere-system'}
                v = project_resource(raw)
                with self.assertRaisesRegex(ValueError, 'cluster-shared-kind-outside-reviewed-manager-catalog'):
                    retire.validate_production_scope([v], [{**v, 'action': 'delete'}])
        raw = object_('storage.k8s.io/v1', 'CSIDriver', 'shared-driver')
        raw['metadata']['annotations'] = {'meta.helm.sh/release-name': 'ks-core',
                                         'meta.helm.sh/release-namespace': 'kubesphere-system'}
        MemoryNative.live[raw['metadata']['uid']] = raw
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['mutationRequests'], 0)
        self.assertEqual(MemoryNative.sent, [])

    def test_cluster_admin_role_used_by_retained_native_bindings_cannot_enter_scope(self):
        role = object_('rbac.authorization.k8s.io/v1', 'ClusterRole', 'cluster-admin', rules=[])
        role['metadata']['annotations'] = {'meta.helm.sh/release-name': 'ks-core',
                                          'meta.helm.sh/release-namespace': 'kubesphere-system'}
        MemoryNative.live[role['metadata']['uid']] = role
        state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'retained-native-binding-consumes-retired-role')
        self.assertEqual(result['mutationRequests'], 0)
        self.assertEqual(MemoryNative.sent, [])

    def test_referenced_credential_change_with_unchanged_kubeconfig_refuses_next_write(self):
        credential = self.root / 'referenced-client-key'
        credential.write_text('synthetic original client key')
        credential.chmod(0o600)
        self.args.referenced_credential = credential
        self.plan()
        kubeconfig_sha = file_digest(self.args.kubeconfig)
        original = MemoryNative.transport
        def changed(native, argv, **kwargs):
            result = original(native, argv, **kwargs)
            if len(MemoryNative.sent) == 1:
                credential.write_text('synthetic changed client key')
            return result
        with patch.object(MemoryNative, 'transport', changed):
            state, result = self.result()
        self.assertEqual(state, 'failed-closed')
        self.assertEqual(result['reasonCode'], 'resolved-native-configuration-changed')
        self.assertEqual(file_digest(self.args.kubeconfig), kubeconfig_sha)
        self.assertEqual(len(MemoryNative.sent), 1)

    def test_unbound_exec_and_auth_provider_hooks_fail_closed(self):
        for hook in ('exec', 'auth-provider', 'tokenFile'):
            with self.subTest(hook=hook), self.assertRaisesRegex(ValueError, 'unbound-native-credential-hook'):
                retire.resolved_configuration_sha({'users': [{'user': {hook: {'command': 'unbound-helper'}}}]})

    def test_unsupported_hook_runs_only_offline_config_view_before_refusal(self):
        attempt = Attempt(self.repo, self.root / 'offline-custody', 'unsupported-hook', 'retirement',
                          readback_recipient='readback', readback_identity=self.key)
        native = ProductionNative(self.args, attempt)
        response = subprocess.CompletedProcess([], 0, canonical({'users': [{'user': {'exec': {'command': 'unbound-helper'}}}]}), b'')
        with patch('retire.subprocess.run', return_value=response) as run:
            with self.assertRaisesRegex(ValueError, 'unbound-native-credential-hook'):
                native.census()
        self.assertEqual(run.call_count, 1)
        argv = run.call_args.args[0]
        self.assertIn('config', argv)
        self.assertIn('view', argv)
        self.assertNotIn('version', argv)
        self.assertNotIn('get', argv)
        self.assertEqual(native.mutation_requests, 0)

    def test_native_list_missing_typemeta_keeps_matching_private_baseline(self):
        attempt = Attempt(self.repo, self.root / 'capture-custody', 'native-capture', 'retirement',
                          readback_recipient='readback', readback_identity=self.key)
        capture = retire.NativeCapture(self.args, retire.CaptureSink(attempt, self.args, 'capture'))
        raw = object_('v1', 'Namespace', 'synthetic-namespace')
        raw.pop('apiVersion')
        raw.pop('kind')
        listing = {'apiVersion': 'v1', 'kind': 'NamespaceList', 'items': [raw], 'metadata': {}}
        with patch.object(capture, 'kube', return_value=listing):
            capture.list_resource('v1', '/api/v1', {'name': 'namespaces', 'kind': 'Namespace'}, 'namespace-list')
        self.assertEqual(len(capture.inventory), 1)
        self.assertEqual(project_resource(capture.raw_by_uid[raw['metadata']['uid']]), capture.inventory[0])


class NativeDiagnosticTests(unittest.TestCase):
    """The observed Calico diagnostic cannot hide missing persistent identities."""

    @staticmethod
    def default_profile():
        return {'apiVersion': 'projectcalico.org/v3', 'kind': 'Profile',
                'metadata': {'name': 'projectcalico-default-allow',
                             'resourceVersion': '1', 'creationTimestamp': None},
                'spec': {direction: [{'action': 'Allow', 'source': {}, 'destination': {}}]
                         for direction in ('ingress', 'egress')}}

    def capture(self, items, api='projectcalico.org/v3', pages=None):
        capture = retire.NativeCapture(SimpleNamespace(), None)
        listing = {'apiVersion': api, 'kind': 'ProfileList', 'metadata': {}, 'items': items}
        original = copy.deepcopy(listing)
        with patch.object(capture, 'kube', side_effect=pages or [listing]):
            capture.list_resource(api, '/apis/' + api, {'name': 'profiles', 'kind': 'Profile'}, 'profiles')
        self.assertEqual(listing, original, 'the original encrypted response must stay intact')
        return capture

    def test_exact_nonpersistent_view_retains_persistent_profiles_and_diagnostic_digest(self):
        persistent = object_('projectcalico.org/v3', 'Profile', 'kns.synthetic')
        capture = self.capture([self.default_profile(), persistent])
        self.assertEqual(capture.coverage, [])
        self.assertEqual([v['uid'] for v in capture.inventory], [persistent['metadata']['uid']])
        self.assertEqual(set(capture.raw_by_uid), {persistent['metadata']['uid']})
        self.assertEqual(len(capture.diagnostic_views), 1)
        diagnostic = capture.diagnostic_views[0]
        self.assertFalse(diagnostic['persistent'])
        self.assertFalse(diagnostic['deletionAuthority'])
        self.assertEqual(diagnostic['contentSha256'], retire.content_review_digest(self.default_profile()))

    def test_changed_diagnostic_or_unknown_missing_identity_keeps_coverage_closed(self):
        variants = []
        for field, value in [('name', 'unreviewed'), ('resourceVersion', '2'), ('namespace', 'application'),
                             ('uid', ''), ('finalizers', ['unexpected']), ('ownerReferences', [])]:
            changed = self.default_profile()
            changed['metadata'][field] = value
            variants.append(changed)
        changed = self.default_profile()
        changed['spec']['ingress'][0]['action'] = 'Deny'
        variants.append(changed)
        changed = self.default_profile()
        changed['spec']['labelsToApply'] = {'unreviewed': 'value'}
        variants.append(changed)
        changed = self.default_profile()
        changed['kind'] = 'OtherProfile'
        variants.append(changed)
        for raw in variants:
            with self.subTest(raw=raw):
                capture = self.capture([raw])
                self.assertTrue(capture.coverage)
                self.assertTrue(all(v['state'] == 'invalid-schema' for v in capture.coverage))
                self.assertEqual(capture.diagnostic_views, [])
                self.assertEqual(capture.inventory, [])

    def test_exact_view_on_other_api_path_is_not_excluded(self):
        capture = self.capture([self.default_profile()], api='unreviewed.example/v3')
        self.assertTrue(capture.coverage)
        self.assertEqual(capture.diagnostic_views, [])

    def test_duplicate_diagnostic_in_one_page_refuses(self):
        capture = self.capture([self.default_profile(), self.default_profile()])
        self.assertTrue(capture.coverage)
        self.assertEqual(capture.diagnostic_views, [])

    def test_duplicate_diagnostic_across_pages_refuses(self):
        first = {'metadata': {'continue': 'second'}, 'items': [self.default_profile()]}
        second = {'metadata': {}, 'items': [self.default_profile()]}
        capture = self.capture([], pages=[first, second])
        self.assertTrue(capture.coverage)
        self.assertEqual(len(capture.diagnostic_views), 1)


class CalicoAndArmedCensusTests(unittest.TestCase):
    def _native_with_baseline(self, baseline_raw, phases, completed=None, active=None):
        native = retire.Native(SimpleNamespace(), SimpleNamespace())
        resources = [retire.project_resource(v) for v in baseline_raw]
        native.plan = {
            'resources': resources,
            'phases': phases,
            'fullContentSha256': {v['uid']: retire.content_review_digest(r) for v, r in zip(resources, baseline_raw)},
            'leaseRenewalBindings': {},
            'nativeEndpoint': 'https://192.168.1.30:6443',
        }
        native.original_raw = {r['metadata']['uid']: copy.deepcopy(r) for r in baseline_raw}
        native.raw_inventory_by_uid = {r['metadata']['uid']: copy.deepcopy(r) for r in baseline_raw}
        native.retirement_uids = {uid for p in phases for uid in p['expected']}
        native.completed_retirement_phases = set(completed or ())
        native.active_phase = active
        return native, resources

    def test_calico_ipam_block_spec_update_allowed_but_deletion_refused(self):
        ns = object_('v1', 'Namespace', 'kube-system')
        block = object_('crd.projectcalico.org/v1', 'IPAMBlock', '10-233-102-128-26', spec={'unallocated': [1, 2]})
        native, resources = self._native_with_baseline([ns, block], [])
        native.raw_inventory_by_uid[block['metadata']['uid']]['spec']['unallocated'] = [1, 2, 3]
        native.check_preservation(resources)
        with self.assertRaisesRegex(ValueError, 'unexpected-deletion-during-retirement'):
            native.check_preservation([r for r in resources if r['kind'] != 'IPAMBlock'])

    def test_calico_ipam_handle_and_retired_sa_profile_disappearance_scoped(self):
        ns = object_('v1', 'Namespace', 'kube-system')
        sa = object_('v1', 'ServiceAccount', 'kubesphere', namespace='kubesphere-system')
        pod = object_('v1', 'Pod', 'ks-apiserver-abc', namespace='kubesphere-system')
        prof_retired = object_('projectcalico.org/v3', 'Profile', 'ksa.kubesphere-system.kubesphere')
        prof_other = object_('projectcalico.org/v3', 'Profile', 'kns.kubesphere-system')
        handle_pod = object_('crd.projectcalico.org/v1', 'IPAMHandle', 'k8s-pod-network.abcdef')
        handle_tunnel = object_('crd.projectcalico.org/v1', 'IPAMHandle', 'ipip-tunnel-addr-node1')
        phases = [
            {'phase': 'kubesphere-service-accounts', 'expected': [sa['metadata']['uid']]},
            {'phase': 'controllers-and-services', 'expected': [pod['metadata']['uid']]},
        ]
        all_raw = [ns, sa, pod, prof_retired, prof_other, handle_pod, handle_tunnel]
        native, resources = self._native_with_baseline(all_raw, phases, completed={'kubesphere-service-accounts'})
        # Retired SA profile may disappear once SA phase is active/completed
        after_sa = [r for r in resources if r['uid'] not in {sa['metadata']['uid'], prof_retired['metadata']['uid']}]
        native.check_preservation(after_sa)
        # IPAMHandle cannot disappear before pod phase is active/completed
        with self.assertRaisesRegex(ValueError, 'unexpected-deletion-during-retirement'):
            native.check_preservation([r for r in after_sa if r['uid'] != handle_pod['metadata']['uid']])
        # Unrelated kns.* Profile cannot disappear
        with self.assertRaisesRegex(ValueError, 'unexpected-deletion-during-retirement'):
            native.check_preservation([r for r in after_sa if r['uid'] != prof_other['metadata']['uid']])
        # Once pod phase completes, k8s-pod-network.* handle may disappear, but tunnel handle still cannot
        native.completed_retirement_phases.add('controllers-and-services')
        after_pod = [r for r in after_sa if r['uid'] not in {pod['metadata']['uid'], handle_pod['metadata']['uid']}]
        native.check_preservation(after_pod)
        with self.assertRaisesRegex(ValueError, 'unexpected-deletion-during-retirement'):
            native.check_preservation([r for r in after_pod if r['uid'] != handle_tunnel['metadata']['uid']])

    def test_armed_census_paginates_filters_default_allow_and_fails_closed(self):
        ns = object_('v1', 'Namespace', 'kube-system')
        prof = object_('projectcalico.org/v3', 'Profile', 'kns.kube-system')
        native = retire.Native(
            SimpleNamespace(kubectl='/bin/kubectl', kubeconfig='/priv/kc', context='jpiquot@local'),
            SimpleNamespace(),
        )
        native.armed = True
        native.plan = {'resources': [retire.project_resource(ns), retire.project_resource(prof)],
                       'leaseRenewalBindings': {}, 'nativeEndpoint': 'https://192.168.1.30:6443'}
        native.discovery = {('v1', 'Namespace'): ('namespaces', False),
                            ('projectcalico.org/v3', 'Profile'): ('profiles', False)}

        def fake_run(argv, **kwargs):
            raw_path = argv[argv.index('--raw') + 1]
            if raw_path.startswith('/api/v1/namespaces'):
                body = {'items': [ns], 'metadata': {}}
            elif 'continue=p2' in raw_path:
                body = {'items': [prof], 'metadata': {}}
            else:
                body = {'items': [copy.deepcopy(retire.CALICO_DEFAULT_ALLOW)], 'metadata': {'continue': 'p2'}}
            return SimpleNamespace(returncode=0, stdout=json.dumps(body).encode(), stderr=b'')

        with patch.object(native, 'resolved_configuration', return_value='a' * 64), \
             patch.object(retire.subprocess, 'run', side_effect=fake_run):
            inv, src = native.census()
        self.assertEqual({v['uid'] for v in inv}, {ns['metadata']['uid'], prof['metadata']['uid']})
        self.assertEqual(src['sourceClusterUid'], ns['metadata']['uid'])

        # Nonzero kubectl exit must fail closed
        with patch.object(native, 'resolved_configuration', return_value='a' * 64), \
             patch.object(retire.subprocess, 'run', return_value=SimpleNamespace(returncode=1, stdout=b'', stderr=b'err')):
            with self.assertRaisesRegex(ValueError, 'native-census-coverage-incomplete'):
                native.census()

    def test_validate_plan_content_allows_ephemeral_endpoints_and_ipam_block_churn(self):
        ep = object_('v1', 'Endpoints', 'openebs.io-local', namespace='kube-system')
        ep['metadata']['annotations'] = {'control-plane.alpha.kubernetes.io/leader': '{"renewTime":"2026-11-30T07:57:36Z"}'}
        block = object_('crd.projectcalico.org/v1', 'IPAMBlock', '10-233-102-128-26', spec={'unallocated': [1, 2]})
        cm = object_('v1', 'ConfigMap', 'app-config', namespace='default', data={'k': 'v1'})
        plan = {
            'resources': [retire.project_resource(v) for v in (ep, block, cm)],
            'fullContentSha256': {v['metadata']['uid']: retire.content_review_digest(v) for v in (ep, block, cm)},
            'leaseRenewalBindings': {},
        }
        updated = {v['metadata']['uid']: copy.deepcopy(v) for v in (ep, block, cm)}
        updated[ep['metadata']['uid']]['metadata']['annotations']['control-plane.alpha.kubernetes.io/leader'] = '{"renewTime":"2026-11-30T08:00:26Z"}'
        updated[block['metadata']['uid']]['spec']['unallocated'] = [1, 2, 3]
        retire.validate_plan_content(plan, updated)
        updated[cm['metadata']['uid']]['data'] = {'k': 'v2'}
        with self.assertRaisesRegex(ValueError, 'plan-full-content-drift'):
            retire.validate_plan_content(plan, updated)

    def test_service_parentref_ipaddress_gc_allowed_only_for_retired_services(self):
        ns = object_('v1', 'Namespace', 'kube-system')
        svc_ret = object_('v1', 'Service', 'ks-console', namespace='kubesphere-system')
        svc_keep = object_('v1', 'Service', 'keycloak', namespace='keycloak')
        ip_ret = object_('networking.k8s.io/v1', 'IPAddress', '10.233.58.2',
                         spec={'parentRef': {'resource': 'services', 'namespace': 'kubesphere-system', 'name': 'ks-console'}})
        ip_keep = object_('networking.k8s.io/v1', 'IPAddress', '10.233.10.1',
                          spec={'parentRef': {'resource': 'services', 'namespace': 'keycloak', 'name': 'keycloak'}})
        phases = [{'phase': 'controllers-and-services', 'expected': [svc_ret['metadata']['uid']]}]
        native, resources = self._native_with_baseline([ns, svc_ret, svc_keep, ip_ret, ip_keep], phases)
        # Before service phase is active/completed, IPAddress cannot disappear
        with self.assertRaisesRegex(ValueError, 'unexpected-deletion-during-retirement'):
            native.check_preservation([r for r in resources if r['uid'] != ip_ret['metadata']['uid']])
        # Once service phase is active/completed, its parentRef IPAddress may disappear, but unrelated IPAddress still refuses
        native.completed_retirement_phases.add('controllers-and-services')
        after_ret = [r for r in resources if r['uid'] not in {svc_ret['metadata']['uid'], ip_ret['metadata']['uid']}]
        native.check_preservation(after_ret)
        with self.assertRaisesRegex(ValueError, 'unexpected-deletion-during-retirement'):
            native.check_preservation([r for r in after_ret if r['uid'] != ip_keep['metadata']['uid']])

    def test_retire_phase_permits_scoped_derived_deletions_and_refuses_unrelated(self):
        ns = object_('v1', 'Namespace', 'kube-system')
        sa = object_('v1', 'ServiceAccount', 'kubesphere', namespace='kubesphere-system')
        svc = object_('v1', 'Service', 'ks-console', namespace='kubesphere-system')
        pod = object_('v1', 'Pod', 'ks-console-abc', namespace='kubesphere-system')
        prof_ret = object_('projectcalico.org/v3', 'Profile', 'ksa.kubesphere-system.kubesphere')
        prof_other = object_('projectcalico.org/v3', 'Profile', 'kns.kubesphere-system')
        ip_ret = object_('networking.k8s.io/v1', 'IPAddress', '10.233.58.2',
                         spec={'parentRef': {'resource': 'services', 'namespace': 'kubesphere-system', 'name': 'ks-console'}})
        ip_other = object_('networking.k8s.io/v1', 'IPAddress', '10.233.10.1',
                           spec={'parentRef': {'resource': 'services', 'namespace': 'keycloak', 'name': 'keycloak'}})
        handle_pod = object_('crd.projectcalico.org/v1', 'IPAMHandle', 'k8s-pod-network.abcdef')
        handle_other = object_('crd.projectcalico.org/v1', 'IPAMHandle', 'ipip-tunnel-addr-node1')

        phase_sa = {'phase': 'kubesphere-service-accounts', 'order': 8, 'mode': 'delete',
                    'controllersRunning': True, 'managerAbsentRequired': False,
                    'roots': [sa['metadata']['uid']], 'expected': [sa['metadata']['uid']]}
        phase_ctrl = {'phase': 'controllers-and-services', 'order': 13, 'mode': 'delete',
                      'controllersRunning': True, 'managerAbsentRequired': False,
                      'roots': [svc['metadata']['uid']], 'expected': [svc['metadata']['uid'], pod['metadata']['uid']]}
        all_raw = [ns, sa, svc, pod, prof_ret, prof_other, ip_ret, ip_other, handle_pod, handle_other]
        native, resources = self._native_with_baseline(all_raw, [phase_sa, phase_ctrl])
        native.attempt = SimpleNamespace(record=lambda *a, **kw: None)
        baseline_uids = {r['uid'] for r in resources}
        by_uid = {r['uid']: r for r in resources}
        discovery = {
            ('v1', 'ServiceAccount'): ('serviceaccounts', True),
            ('v1', 'Service'): ('services', True),
        }

        # 1. Retired SA drops its ksa.* Calico Profile during retire_phase -> passes
        after_sa = [r for r in resources if r['uid'] not in {sa['metadata']['uid'], prof_ret['metadata']['uid']}]
        seq = iter([(resources, True), (after_sa, True)])
        with patch.object(native, 'census', return_value=(resources, {})), \
             patch.object(native, 'settled_inventory', side_effect=lambda: next(seq)), \
             patch.object(native, 'native_retire', return_value={'outcome': 'native-delete-accepted'}), \
             patch.object(native, 'wait_absent', return_value=True):
            result = native.retire_phase(phase_sa, baseline_uids, by_uid, discovery)
        self.assertEqual(result, after_sa)

        # 2. Retired Service + Pod drops parentRef IPAddress + k8s-pod-network.* IPAMHandle -> passes
        after_ctrl = [r for r in after_sa if r['uid'] not in {
            svc['metadata']['uid'], pod['metadata']['uid'], ip_ret['metadata']['uid'], handle_pod['metadata']['uid']}]
        seq2 = iter([(after_sa, True), (after_ctrl, True)])
        with patch.object(native, 'census', return_value=(after_sa, {})), \
             patch.object(native, 'settled_inventory', side_effect=lambda: next(seq2)), \
             patch.object(native, 'native_retire', return_value={'outcome': 'native-delete-accepted'}), \
             patch.object(native, 'wait_absent', return_value=True):
            result2 = native.retire_phase(phase_ctrl, baseline_uids, by_uid, discovery)
        self.assertEqual(result2, after_ctrl)

        # 3. Unrelated Profile / IPAddress / IPAMHandle disappearing still fails closed inside assert_phase
        for bad_uid in (prof_other['metadata']['uid'], ip_other['metadata']['uid'], handle_other['metadata']['uid']):
            native_bad, resources_bad = self._native_with_baseline(all_raw, [phase_sa, phase_ctrl])
            native_bad.attempt = SimpleNamespace(record=lambda *a, **kw: None)
            after_bad = [r for r in resources_bad if r['uid'] not in {sa['metadata']['uid'], prof_ret['metadata']['uid'], bad_uid}]
            seq_bad = iter([(resources_bad, True), (after_bad, True)])
            with patch.object(native_bad, 'census', return_value=(resources_bad, {})), \
                 patch.object(native_bad, 'settled_inventory', side_effect=lambda: next(seq_bad)), \
                 patch.object(native_bad, 'native_retire', return_value={'outcome': 'native-delete-accepted'}), \
                 patch.object(native_bad, 'wait_absent', return_value=True):
                with self.assertRaisesRegex(ValueError, 'unexpected-or-incomplete-deletion'):
                    native_bad.retire_phase(phase_sa, baseline_uids, by_uid, discovery)

    def test_kubesphere_license_quota_secret_content_churn_allowed_but_deletion_and_other_secrets_refused(self):
        ns = object_('v1', 'Namespace', 'kube-system')
        quota = object_('v1', 'Secret', 'io.kubesphere.license.quota.v3.global', namespace='kubesphere-system', data={'data': 'v1'})
        other_ks = object_('v1', 'Secret', 'kubeconfig-jpiquot', namespace='kubesphere-system', data={'data': 'v1'})
        other_ns = object_('v1', 'Secret', 'io.kubesphere.license.quota.v3.other', namespace='keycloak', data={'data': 'v1'})
        native, resources = self._native_with_baseline([ns, quota, other_ks, other_ns], [])
        # Content churn on kubesphere-system/io.kubesphere.license.quota.v3.* is permitted in check_preservation and validate_plan_content
        native.raw_inventory_by_uid[quota['metadata']['uid']]['data'] = {'data': 'v2'}
        native.check_preservation(resources)
        retire.validate_plan_content(native.plan, native.raw_inventory_by_uid)
        # Deletion of the quota secret is still refused
        with self.assertRaisesRegex(ValueError, 'unexpected-deletion-during-retirement'):
            native.check_preservation([r for r in resources if r['uid'] != quota['metadata']['uid']])
        # Content drift on any other secret in kubesphere-system or same name in another namespace still refuses
        for bad in (other_ks, other_ns):
            native_bad, resources_bad = self._native_with_baseline([ns, quota, other_ks, other_ns], [])
            native_bad.raw_inventory_by_uid[bad['metadata']['uid']]['data'] = {'data': 'v2'}
            with self.assertRaisesRegex(ValueError, 'retained-full-content-drift'):
                native_bad.check_preservation(resources_bad)
            with self.assertRaisesRegex(ValueError, 'plan-full-content-drift'):
                retire.validate_plan_content(native_bad.plan, native_bad.raw_inventory_by_uid)

    def test_namespace_finalizer_removal_handles_omitted_and_empty_finalizers(self):
        ns = object_('v1', 'Namespace', 'kubekey-system')
        ns['metadata']['finalizers'] = [retire.SYSTEM_WORKSPACE_FINALIZER]
        native, resources = self._native_with_baseline([ns], [])
        uid = ns['metadata']['uid']
        native.namespace_modified.add(uid)
        # Real Kubernetes omits metadata.finalizers when the last finalizer is removed
        updated_omitted = copy.deepcopy(ns)
        updated_omitted['metadata'].pop('finalizers')
        native.raw_inventory_by_uid[uid] = updated_omitted
        native.check_preservation([retire.project_resource(updated_omitted)])
        # Empty list form also passes
        updated_empty = copy.deepcopy(ns)
        updated_empty['metadata']['finalizers'] = []
        native.raw_inventory_by_uid[uid] = updated_empty
        native.check_preservation([retire.project_resource(updated_empty)])
        # Any unexpected label/annotation drift still fails closed
        updated_drifted = copy.deepcopy(updated_omitted)
        updated_drifted['metadata']['annotations'] = {'unexpected': 'true'}
        native.raw_inventory_by_uid[uid] = updated_drifted
        with self.assertRaisesRegex(ValueError, 'retained-full-content-drift'):
            native.check_preservation([retire.project_resource(updated_drifted)])


if __name__ == '__main__':
    unittest.main()
