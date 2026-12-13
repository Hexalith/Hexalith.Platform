"""Offline unit tests for atomic writes, pre-create intent journaling, and reconciliation in install_isolated_registry."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import types
import unittest
from unittest.mock import patch

import install_isolated_registry as registry
import native_journal


def make_installer(directory):
    installer = registry.Installer.__new__(registry.Installer)
    installer.evidence = Path(directory)
    installer.created = []
    installer.token = bytearray(b'offline-operator')
    return installer


def configmap_manifest(name='public-config', namespace=None, labels=None):
    metadata = {'name': name}
    if namespace is not None:
        metadata['namespace'] = namespace
    if labels is not None:
        metadata['labels'] = dict(labels)
    return {
        'apiVersion': 'v1',
        'kind': 'ConfigMap',
        'metadata': metadata,
        'data': {'key': 'public-value'},
    }


def created_json_bytes(manifest, uid='uid-1', rv='11'):
    obj = json.loads(json.dumps(manifest))
    obj['metadata']['uid'] = uid
    obj['metadata']['resourceVersion'] = rv
    return json.dumps(obj).encode('utf-8')


def secret_reconcile_line(name, intent_id, *, namespace=registry.NS, uid='sec-uid-1', rv='21', secret_type='Opaque',
                          kind='Secret', api_version='v1'):
    return '\t'.join((kind, api_version, namespace or '', name, uid, rv, intent_id, secret_type)).encode('utf-8') + b'\n'


class InstallerAtomicWriteTests(unittest.TestCase):
    def test_write_is_atomic_on_interrupted_replace_and_refuses_symlinks_non_regular_and_traversal(self):
        with tempfile.TemporaryDirectory() as directory:
            evidence = Path(directory) / 'evidence'
            evidence.mkdir()
            installer = make_installer(evidence)

            installer.write('created-resource-references.json', ['ConfigMap/ns/first'])
            target = evidence / 'created-resource-references.json'
            original_bytes = target.read_bytes()
            self.assertEqual(json.loads(original_bytes), ['ConfigMap/ns/first'])

            # Interrupted atomic replace preserves original bytes and leaves no temporary file behind.
            with patch.object(native_journal.os, 'replace', side_effect=OSError('interrupted-replace')):
                with self.assertRaises(OSError):
                    installer.write('created-resource-references.json', ['ConfigMap/ns/first', 'ConfigMap/ns/second'])
            self.assertEqual(target.read_bytes(), original_bytes)
            self.assertEqual([p.name for p in evidence.iterdir()], ['created-resource-references.json'])

            # Symlink target is refused without modifying the symlink target file.
            outside = Path(directory) / 'outside.json'
            outside.write_text('{"untouched":true}\n', encoding='utf-8')
            symlink_target = evidence / 'linked.json'
            os.symlink(outside, symlink_target)
            with self.assertRaisesRegex(RuntimeError, 'evidence-file-symlink-refused'):
                installer.write('linked.json', {'should': 'fail'})
            self.assertEqual(outside.read_text(encoding='utf-8'), '{"untouched":true}\n')

            # Directory target is refused.
            (evidence / 'subdir.json').mkdir()
            with self.assertRaisesRegex(RuntimeError, 'evidence-file-not-regular-file'):
                installer.write('subdir.json', {'should': 'fail'})

            # Symlinked evidence directory is refused.
            symlink_dir = Path(directory) / 'evidence-link'
            os.symlink(evidence, symlink_dir)
            symlink_installer = make_installer(symlink_dir)
            with self.assertRaisesRegex(RuntimeError, 'evidence-directory-symlink-refused'):
                symlink_installer.write('fresh.json', {'ok': False})

            # Path traversal / invalid filenames are refused.
            for bad_name in ('', '.', '..', '../escape.json', 'nested/file.json', 'nested\\file.json'):
                with self.subTest(bad_name=bad_name):
                    with self.assertRaisesRegex(RuntimeError, 'evidence-filename-invalid'):
                        installer.write(bad_name, {'bad': True})


class InstallerIntentJournalingTests(unittest.TestCase):
    def test_create_journals_pre_create_intent_before_kube_create_and_records_ledger_for_public_secret_and_namespace(self):
        with tempfile.TemporaryDirectory() as directory:
            evidence = Path(directory)
            installer = make_installer(evidence)
            journal_path = evidence / registry.RESOURCE_CREATION_JOURNAL_FILENAME
            ledger_path = evidence / registry.CREATED_REFERENCES_FILENAME

            seen_pre_create = []

            def fake_kube(*args, **kwargs):
                if args[0] == 'get':
                    return types.SimpleNamespace(stdout=b'')
                self.assertEqual(args[0], 'create')
                sent = json.loads(kwargs['data'].decode('utf-8'))
                # Journal MUST already contain durable CreationStarted entry BEFORE kube create executes.
                on_disk = json.loads(journal_path.read_text(encoding='utf-8'))
                current = on_disk[-1]
                self.assertEqual(current['phase'], 'CreationStarted')
                intent_id = current['intentId']
                self.assertEqual(sent['metadata']['labels'][registry.CREATION_INTENT_LABEL], intent_id)
                self.assertEqual(current['ownershipLabel'], {registry.CREATION_INTENT_LABEL: intent_id})
                seen_pre_create.append((sent['kind'], intent_id))
                if sent['kind'] == 'Secret':
                    self.assertIn('jsonpath={.metadata.uid}{" "}{.metadata.resourceVersion}', args)
                    self.assertNotIn('json', args)
                    return types.SimpleNamespace(stdout=b'sec-uid-1 41')
                self.assertIn('json', args)
                return types.SimpleNamespace(stdout=created_json_bytes(sent, uid='uid-' + sent['kind'], rv='10'))

            caller_cm = configmap_manifest('app-cm', labels={'app': 'registry'})
            caller_cm_before = json.loads(json.dumps(caller_cm))
            secret_value = 'super-secret-do-not-journal-9f8e7d6c'

            with patch.object(registry, 'kube', side_effect=fake_kube):
                cm_id = installer.create(caller_cm)
                sec_id = installer.secret('app-secret', {'token': secret_value})
                ns_id = installer.create({'apiVersion': 'v1', 'kind': 'Namespace', 'metadata': {'name': 'isolated-ns'}})

            # Caller manifest was not mutated in place.
            self.assertEqual(caller_cm, caller_cm_before)
            self.assertEqual(cm_id, {'uid': 'uid-ConfigMap', 'resourceVersion': '10'})
            self.assertEqual(sec_id, {'uid': 'sec-uid-1', 'resourceVersion': '41'})
            self.assertEqual(ns_id, {'uid': 'uid-Namespace', 'resourceVersion': '10'})
            self.assertEqual([kind for kind, _ in seen_pre_create], ['ConfigMap', 'Secret', 'Namespace'])
            self.assertEqual(len({intent_id for _, intent_id in seen_pre_create}), 3)

            # Backward-compatible created-resource-references.json schema (list of reference strings).
            expected_refs = [
                'ConfigMap/' + registry.NS + '/app-cm',
                'Secret/' + registry.NS + '/app-secret',
                'Namespace/_cluster/isolated-ns',
            ]
            self.assertEqual(json.loads(ledger_path.read_text(encoding='utf-8')), expected_refs)
            self.assertEqual(installer.created, expected_refs)

            # Journal records confirmed identities without any Secret value or Secret payload hash.
            journal_text = journal_path.read_text(encoding='utf-8')
            self.assertNotIn(secret_value, journal_text)
            self.assertNotIn(registry.sha(secret_value.encode()), journal_text)
            journal = json.loads(journal_text)
            self.assertEqual(len(journal), 3)
            self.assertTrue(all(item['phase'] == 'Created' for item in journal))
            self.assertEqual(journal[1]['secretDataKeys'], ['token'])
            self.assertEqual(journal[1]['secretType'], 'Opaque')
            self.assertNotIn('publicSpecSha256', journal[1])
            self.assertIsNone(journal[2]['namespace'])

    def test_create_pre_create_refusals_do_not_journal_or_call_kube_create(self):
        with tempfile.TemporaryDirectory() as directory:
            evidence = Path(directory)
            installer = make_installer(evidence)
            journal_path = evidence / registry.RESOURCE_CREATION_JOURNAL_FILENAME

            # Pre-existing cluster resource fails before journaling or create.
            with patch.object(registry, 'kube', return_value=types.SimpleNamespace(stdout=b'configmap/existing\n')) as native:
                with self.assertRaisesRegex(RuntimeError, 'create-name-already-exists:ConfigMap/existing'):
                    installer.create(configmap_manifest('existing'))
            self.assertEqual(native.call_count, 1)
            self.assertEqual(native.call_args.args[0], 'get')
            self.assertFalse(journal_path.exists())

            # Reserved creation-intent label fails before any kube call.
            with patch.object(registry, 'kube') as native:
                with self.assertRaisesRegex(RuntimeError, 'resource-creation-intent-label-reserved'):
                    installer.create(configmap_manifest('spoofed', labels={registry.CREATION_INTENT_LABEL: 'spoof'}))
            native.assert_not_called()

            # Invalid manifest fails before any kube call.
            for bad_obj in (None, {}, {'kind': 'ConfigMap'}, {'apiVersion': 'v1', 'kind': 'ConfigMap', 'metadata': {}}):
                with self.subTest(bad_obj=bad_obj), patch.object(registry, 'kube') as native:
                    with self.assertRaisesRegex(RuntimeError, 'resource-creation-manifest-invalid'):
                        installer.create(bad_obj)
                    native.assert_not_called()

            # Pre-create journal write failure stops before kube create executes.
            with patch.object(registry, 'kube', return_value=types.SimpleNamespace(stdout=b'')) as native, \
                    patch.object(registry, 'durable_write', side_effect=OSError('disk-full')):
                with self.assertRaises(OSError):
                    installer.create(configmap_manifest('disk-fail'))
            self.assertEqual(native.call_count, 1)
            self.assertEqual(native.call_args.args[0], 'get')
            self.assertFalse(journal_path.exists())

    def test_lost_create_response_or_timeout_preserves_pending_intent_and_blocks_blind_create(self):
        for failure in (
            RuntimeError('command-failed:kubectl:1'),
            subprocess.TimeoutExpired(cmd=['kubectl', 'create'], timeout=90),
        ):
            with self.subTest(failure=type(failure).__name__), tempfile.TemporaryDirectory() as directory:
                evidence = Path(directory)
                installer = make_installer(evidence)
                journal_path = evidence / registry.RESOURCE_CREATION_JOURNAL_FILENAME
                ledger_path = evidence / registry.CREATED_REFERENCES_FILENAME

                def fake_kube(*args, **kwargs):
                    if args[0] == 'get':
                        return types.SimpleNamespace(stdout=b'')
                    raise failure

                with patch.object(registry, 'kube', side_effect=fake_kube):
                    with self.assertRaises(type(failure)):
                        installer.create(configmap_manifest('lost-cm'))

                journal = json.loads(journal_path.read_text(encoding='utf-8'))
                self.assertEqual(len(journal), 1)
                self.assertEqual(journal[0]['phase'], 'CreationUnknown')
                self.assertEqual(journal[0]['reference'], 'ConfigMap/' + registry.NS + '/lost-cm')
                self.assertFalse(ledger_path.exists())
                self.assertEqual(installer.created, [])

                # Subsequent create refuses fail-closed before any kube call while pending intent exists.
                with patch.object(registry, 'kube') as native:
                    with self.assertRaisesRegex(RuntimeError, 'resource-creation-pending-reconciliation-required'):
                        installer.create(configmap_manifest('next-cm'))
                native.assert_not_called()

    def test_best_effort_unknown_write_failure_still_preserves_durable_creation_started_intent(self):
        with tempfile.TemporaryDirectory() as directory:
            evidence = Path(directory)
            installer = make_installer(evidence)
            journal_path = evidence / registry.RESOURCE_CREATION_JOURNAL_FILENAME

            real_durable_write = registry.durable_write
            calls = {'count': 0}

            def fail_second_write(path, value, create_only=False):
                calls['count'] += 1
                if calls['count'] == 2:
                    raise OSError('journal-fs-offline')
                return real_durable_write(path, value, create_only=create_only)

            def fake_kube(*args, **kwargs):
                if args[0] == 'get':
                    return types.SimpleNamespace(stdout=b'')
                raise RuntimeError('lost-create-response')

            with patch.object(registry, 'durable_write', side_effect=fail_second_write), \
                    patch.object(registry, 'kube', side_effect=fake_kube):
                with self.assertRaisesRegex(RuntimeError, 'lost-create-response'):
                    installer.create(configmap_manifest('offline-cm'))

            journal = json.loads(journal_path.read_text(encoding='utf-8'))
            self.assertEqual(journal[0]['phase'], 'CreationStarted')
            self.assertEqual(journal[0]['reference'], 'ConfigMap/' + registry.NS + '/offline-cm')

    def test_malformed_or_mismatched_create_response_preserves_pending_intent_without_leaking_stdout(self):
        secret_marker = 'SENSITIVE-MARKER-DO-NOT-ECHO-7788'
        cases = [
            ('non_secret_truncated_json', False, b'{"kind":"ConfigMap","leak":"' + secret_marker.encode()),
            ('non_secret_invalid_utf8', False, b'\xff\xfe' + secret_marker.encode()),
            ('non_secret_non_dict', False, b'["not-an-object"]'),
            ('non_secret_missing_uid', False, json.dumps({'apiVersion': 'v1', 'kind': 'ConfigMap', 'metadata': {'name': 'bad', 'namespace': registry.NS, 'resourceVersion': '1'}}).encode()),
            ('non_secret_wrong_label', False, json.dumps({'apiVersion': 'v1', 'kind': 'ConfigMap', 'metadata': {'name': 'bad', 'namespace': registry.NS, 'uid': 'u1', 'resourceVersion': '1', 'labels': {registry.CREATION_INTENT_LABEL: 'wrong'}}}).encode()),
            ('secret_empty', True, b''),
            ('secret_single_token', True, secret_marker.encode()),
            ('secret_invalid_utf8', True, b'\xff\xfe' + secret_marker.encode()),
        ]
        for label, is_secret, bad_stdout in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as directory:
                evidence = Path(directory)
                installer = make_installer(evidence)
                journal_path = evidence / registry.RESOURCE_CREATION_JOURNAL_FILENAME
                ledger_path = evidence / registry.CREATED_REFERENCES_FILENAME

                def fake_kube(*args, **kwargs):
                    if args[0] == 'get':
                        return types.SimpleNamespace(stdout=b'')
                    return types.SimpleNamespace(stdout=bad_stdout)

                with patch.object(registry, 'kube', side_effect=fake_kube):
                    with self.assertRaises(RuntimeError) as ctx:
                        if is_secret:
                            installer.secret('bad', {'token': secret_marker})
                        else:
                            installer.create(configmap_manifest('bad'))

                self.assertEqual(str(ctx.exception), 'original-create-response-identity-unavailable')
                self.assertNotIn(secret_marker, str(ctx.exception))
                journal = json.loads(journal_path.read_text(encoding='utf-8'))
                self.assertEqual(journal[0]['phase'], 'CreationUnknown')
                self.assertNotIn(secret_marker, journal_path.read_text(encoding='utf-8'))
                self.assertFalse(ledger_path.exists())

    def test_interrupted_ledger_write_after_create_preserves_existing_ledger_and_committed_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            evidence = Path(directory)
            installer = make_installer(evidence)
            ledger_path = evidence / registry.CREATED_REFERENCES_FILENAME
            journal_path = evidence / registry.RESOURCE_CREATION_JOURNAL_FILENAME

            prior_refs = ['ServiceAccount/' + registry.NS + '/existing-sa']
            installer.write(registry.CREATED_REFERENCES_FILENAME, prior_refs)
            installer.created = list(prior_refs)
            prior_ledger_bytes = ledger_path.read_bytes()

            real_replace = native_journal.os.replace

            def fail_ledger_replace(src, dst):
                if Path(dst).name == registry.CREATED_REFERENCES_FILENAME:
                    raise OSError('interrupted-ledger-write')
                return real_replace(src, dst)

            def fake_kube(*args, **kwargs):
                if args[0] == 'get':
                    return types.SimpleNamespace(stdout=b'')
                sent = json.loads(kwargs['data'].decode('utf-8'))
                return types.SimpleNamespace(stdout=created_json_bytes(sent, uid='committed-uid-9', rv='55'))

            with patch.object(registry, 'kube', side_effect=fake_kube), \
                    patch.object(native_journal.os, 'replace', side_effect=fail_ledger_replace):
                with self.assertRaises(OSError):
                    installer.create(configmap_manifest('after-prior'))

            # Existing ledger on disk is untouched and uncorrupted; in-memory list not prematurely mutated.
            self.assertEqual(ledger_path.read_bytes(), prior_ledger_bytes)
            self.assertEqual(installer.created, prior_refs)

            # Journal durably records CreationCommittedPendingLedger with exact confirmed identity.
            journal = json.loads(journal_path.read_text(encoding='utf-8'))
            self.assertEqual(len(journal), 1)
            self.assertEqual(journal[0]['phase'], 'CreationCommittedPendingLedger')
            self.assertEqual(journal[0]['creationIdentity'], {'uid': 'committed-uid-9', 'resourceVersion': '55'})

            # New create refuses until reconciled.
            with patch.object(registry, 'kube') as native:
                with self.assertRaisesRegex(RuntimeError, 'resource-creation-pending-reconciliation-required'):
                    installer.create(configmap_manifest('blocked'))
            native.assert_not_called()

    def test_interrupted_final_journal_transition_recovers_without_duplicating_ledger_entry(self):
        with tempfile.TemporaryDirectory() as directory:
            evidence = Path(directory)
            installer = make_installer(evidence)
            ledger_path = evidence / registry.CREATED_REFERENCES_FILENAME
            journal_path = evidence / registry.RESOURCE_CREATION_JOURNAL_FILENAME

            real_durable_write = registry.durable_write
            journal_writes = {'count': 0}

            def fail_third_journal_write(path, value, create_only=False):
                if Path(path).name == registry.RESOURCE_CREATION_JOURNAL_FILENAME:
                    journal_writes['count'] += 1
                    if journal_writes['count'] == 3:
                        raise OSError('interrupted-final-journal-write')
                return real_durable_write(path, value, create_only=create_only)

            sent_holder = {}

            def fake_kube(*args, **kwargs):
                if args[0] == 'get':
                    return types.SimpleNamespace(stdout=b'')
                sent = json.loads(kwargs['data'].decode('utf-8'))
                sent_holder['manifest'] = sent
                return types.SimpleNamespace(stdout=created_json_bytes(sent, uid='uid-dup-check', rv='12'))

            with patch.object(registry, 'kube', side_effect=fake_kube), \
                    patch.object(registry, 'durable_write', side_effect=fail_third_journal_write):
                with self.assertRaises(OSError):
                    installer.create(configmap_manifest('dup-check'))

            expected_ref = 'ConfigMap/' + registry.NS + '/dup-check'
            self.assertEqual(json.loads(ledger_path.read_text(encoding='utf-8')), [expected_ref])
            self.assertEqual(json.loads(journal_path.read_text(encoding='utf-8'))[0]['phase'], 'CreationCommittedPendingLedger')

            live = created_json_bytes(sent_holder['manifest'], uid='uid-dup-check', rv='13')
            with patch.object(registry, 'kube', return_value=types.SimpleNamespace(stdout=live)):
                summary = installer.reconcile_pending_creations()

            self.assertEqual(summary['pendingRemaining'], 0)
            self.assertEqual(len(summary['recovered']), 1)
            self.assertEqual(json.loads(ledger_path.read_text(encoding='utf-8')), [expected_ref])
            self.assertEqual(installer.created, [expected_ref])
            journal = json.loads(journal_path.read_text(encoding='utf-8'))
            self.assertEqual(journal[0]['phase'], 'Created')
            self.assertEqual(journal[0]['reconciledResourceVersion'], '13')


class InstallerIdentityReconciliationTests(unittest.TestCase):
    def test_reconcile_recovers_created_non_secret_and_secret_after_lost_response_and_interrupted_ledger(self):
        with tempfile.TemporaryDirectory() as directory:
            evidence = Path(directory)
            installer = make_installer(evidence)
            journal_path = evidence / registry.RESOURCE_CREATION_JOURNAL_FILENAME
            ledger_path = evidence / registry.CREATED_REFERENCES_FILENAME

            # 1) Lost create response on ConfigMap.
            sent_cm = {}

            def lose_cm(*args, **kwargs):
                if args[0] == 'get':
                    return types.SimpleNamespace(stdout=b'')
                sent_cm['manifest'] = json.loads(kwargs['data'].decode('utf-8'))
                raise RuntimeError('lost-cm-response')

            with patch.object(registry, 'kube', side_effect=lose_cm):
                with self.assertRaisesRegex(RuntimeError, 'lost-cm-response'):
                    installer.create(configmap_manifest('recovered-cm'))

            live_cm = created_json_bytes(sent_cm['manifest'], uid='cm-uid-100', rv='77')
            with patch.object(registry, 'kube', return_value=types.SimpleNamespace(stdout=live_cm)) as reconcile_kube:
                summary = installer.reconcile_pending_creations()

            self.assertEqual(summary['absent'], [])
            self.assertEqual(summary['pendingRemaining'], 0)
            self.assertEqual(summary['recovered'], [{
                'reference': 'ConfigMap/' + registry.NS + '/recovered-cm',
                'intentId': sent_cm['manifest']['metadata']['labels'][registry.CREATION_INTENT_LABEL],
                'creationIdentity': {'uid': 'cm-uid-100', 'resourceVersion': '77'},
            }])
            self.assertEqual(reconcile_kube.call_args.args[-2:], ('-o', 'json'))
            self.assertEqual(json.loads(ledger_path.read_text(encoding='utf-8')), ['ConfigMap/' + registry.NS + '/recovered-cm'])
            self.assertEqual(installer.created, ['ConfigMap/' + registry.NS + '/recovered-cm'])

            # 2) Lost create response on Secret -> reconciles with metadata-only jsonpath (never reads .data).
            sent_sec = {}

            def lose_secret(*args, **kwargs):
                if args[0] == 'get':
                    return types.SimpleNamespace(stdout=b'')
                sent_sec['manifest'] = json.loads(kwargs['data'].decode('utf-8'))
                raise RuntimeError('lost-secret-response')

            with patch.object(registry, 'kube', side_effect=lose_secret):
                with self.assertRaisesRegex(RuntimeError, 'lost-secret-response'):
                    installer.secret('recovered-sec', {'token': 'top-secret-value'})

            sec_intent = sent_sec['manifest']['metadata']['labels'][registry.CREATION_INTENT_LABEL]
            live_sec = secret_reconcile_line('recovered-sec', sec_intent, uid='sec-uid-200', rv='88')
            with patch.object(registry, 'kube', return_value=types.SimpleNamespace(stdout=live_sec)) as reconcile_kube:
                summary = installer.reconcile_pending_creations()

            self.assertEqual(reconcile_kube.call_args.args[-2:], ('-o', registry.SECRET_RECONCILE_JSONPATH))
            self.assertNotIn('.data', reconcile_kube.call_args.args[-1])
            self.assertEqual(summary['pendingRemaining'], 0)
            self.assertEqual(summary['recovered'][0]['creationIdentity'], {'uid': 'sec-uid-200', 'resourceVersion': '88'})
            expected_refs = [
                'ConfigMap/' + registry.NS + '/recovered-cm',
                'Secret/' + registry.NS + '/recovered-sec',
            ]
            self.assertEqual(json.loads(ledger_path.read_text(encoding='utf-8')), expected_refs)
            self.assertEqual(installer.created, expected_refs)

            # 3) Idempotent second reconcile issues zero kube calls.
            with patch.object(registry, 'kube') as native:
                noop = installer.reconcile_pending_creations()
            native.assert_not_called()
            self.assertEqual(noop, {'recovered': [], 'absent': [], 'pendingRemaining': 0})

            # 4) Subsequent create succeeds cleanly after reconciliation.
            def ok_create(*args, **kwargs):
                if args[0] == 'get':
                    return types.SimpleNamespace(stdout=b'')
                sent = json.loads(kwargs['data'].decode('utf-8'))
                return types.SimpleNamespace(stdout=created_json_bytes(sent, uid='cm-uid-300', rv='99'))

            with patch.object(registry, 'kube', side_effect=ok_create):
                next_id = installer.create(configmap_manifest('after-reconcile'))
            self.assertEqual(next_id, {'uid': 'cm-uid-300', 'resourceVersion': '99'})
            self.assertEqual(len(json.loads(journal_path.read_text(encoding='utf-8'))), 3)

    def test_reconcile_clears_not_found_pending_intent_and_allows_retry_with_new_intent_id(self):
        with tempfile.TemporaryDirectory() as directory:
            evidence = Path(directory)
            installer = make_installer(evidence)
            journal_path = evidence / registry.RESOURCE_CREATION_JOURNAL_FILENAME
            ledger_path = evidence / registry.CREATED_REFERENCES_FILENAME

            def lose_create(*args, **kwargs):
                if args[0] == 'get':
                    return types.SimpleNamespace(stdout=b'')
                raise RuntimeError('never-reached-apiserver')

            with patch.object(registry, 'kube', side_effect=lose_create):
                with self.assertRaisesRegex(RuntimeError, 'never-reached-apiserver'):
                    installer.create(configmap_manifest('absent-cm'))

            first_intent = json.loads(journal_path.read_text(encoding='utf-8'))[0]['intentId']

            with patch.object(registry, 'kube', return_value=types.SimpleNamespace(stdout=b'')):
                summary = installer.reconcile_pending_creations()

            self.assertEqual(summary, {
                'recovered': [],
                'absent': ['ConfigMap/' + registry.NS + '/absent-cm'],
                'pendingRemaining': 0,
            })
            self.assertFalse(ledger_path.exists())
            journal = json.loads(journal_path.read_text(encoding='utf-8'))
            self.assertEqual(journal[0]['phase'], 'Absent')

            # Retry of the same resource succeeds with a fresh intentId.
            def ok_retry(*args, **kwargs):
                if args[0] == 'get':
                    return types.SimpleNamespace(stdout=b'')
                sent = json.loads(kwargs['data'].decode('utf-8'))
                return types.SimpleNamespace(stdout=created_json_bytes(sent, uid='retry-uid-1', rv='5'))

            with patch.object(registry, 'kube', side_effect=ok_retry):
                identity = installer.create(configmap_manifest('absent-cm'))

            self.assertEqual(identity, {'uid': 'retry-uid-1', 'resourceVersion': '5'})
            journal = json.loads(journal_path.read_text(encoding='utf-8'))
            self.assertEqual(len(journal), 2)
            self.assertEqual(journal[0]['phase'], 'Absent')
            self.assertEqual(journal[1]['phase'], 'Created')
            self.assertNotEqual(journal[1]['intentId'], first_intent)
            self.assertEqual(json.loads(ledger_path.read_text(encoding='utf-8')), ['ConfigMap/' + registry.NS + '/absent-cm'])

    def test_reconcile_fails_closed_when_committed_pending_ledger_resource_is_missing(self):
        with tempfile.TemporaryDirectory() as directory:
            evidence = Path(directory)
            installer = make_installer(evidence)
            journal_path = evidence / registry.RESOURCE_CREATION_JOURNAL_FILENAME
            intent_id = 'a' * 32
            native_journal.durable_write(journal_path, [{
                'intentId': intent_id,
                'reference': 'ConfigMap/' + registry.NS + '/vanished',
                'kind': 'ConfigMap',
                'apiVersion': 'v1',
                'namespace': registry.NS,
                'name': 'vanished',
                'ownershipLabel': {registry.CREATION_INTENT_LABEL: intent_id},
                'phase': 'CreationCommittedPendingLedger',
                'startedAt': '2026-12-13T00:00:00+00:00',
                'uid': 'uid-vanished',
                'resourceVersion': '4',
                'creationIdentity': {'uid': 'uid-vanished', 'resourceVersion': '4'},
            }])

            with patch.object(registry, 'kube', return_value=types.SimpleNamespace(stdout=b'')):
                with self.assertRaisesRegex(RuntimeError, 'resource-creation-reconciliation-committed-resource-missing'):
                    installer.reconcile_pending_creations()

            self.assertEqual(json.loads(journal_path.read_text(encoding='utf-8'))[0]['phase'], 'CreationCommittedPendingLedger')
            self.assertFalse((evidence / registry.CREATED_REFERENCES_FILENAME).exists())

    def test_reconcile_fails_closed_on_unowned_or_conflicting_live_resource(self):
        intent_id = 'b' * 32
        base_cm_entry = {
            'intentId': intent_id,
            'reference': 'ConfigMap/' + registry.NS + '/target',
            'kind': 'ConfigMap',
            'apiVersion': 'v1',
            'namespace': registry.NS,
            'name': 'target',
            'ownershipLabel': {registry.CREATION_INTENT_LABEL: intent_id},
            'phase': 'CreationUnknown',
            'startedAt': '2026-12-13T00:00:00+00:00',
        }
        base_secret_entry = {
            'intentId': intent_id,
            'reference': 'Secret/' + registry.NS + '/target-sec',
            'kind': 'Secret',
            'apiVersion': 'v1',
            'namespace': registry.NS,
            'name': 'target-sec',
            'ownershipLabel': {registry.CREATION_INTENT_LABEL: intent_id},
            'phase': 'CreationUnknown',
            'startedAt': '2026-12-13T00:00:00+00:00',
            'secretType': 'Opaque',
            'secretDataKeys': ['token'],
        }

        cases = [
            ('cm_no_labels', base_cm_entry, json.dumps({'apiVersion': 'v1', 'kind': 'ConfigMap', 'metadata': {'name': 'target', 'namespace': registry.NS, 'uid': 'foreign-uid', 'resourceVersion': '1'}}).encode(), 'ownership-mismatch'),
            ('cm_wrong_intent_label', base_cm_entry, json.dumps({'apiVersion': 'v1', 'kind': 'ConfigMap', 'metadata': {'name': 'target', 'namespace': registry.NS, 'uid': 'foreign-uid', 'resourceVersion': '1', 'labels': {registry.CREATION_INTENT_LABEL: 'c' * 32}}}).encode(), 'ownership-mismatch'),
            ('cm_wrong_namespace', base_cm_entry, json.dumps({'apiVersion': 'v1', 'kind': 'ConfigMap', 'metadata': {'name': 'target', 'namespace': 'other-ns', 'uid': 'u1', 'resourceVersion': '1', 'labels': {registry.CREATION_INTENT_LABEL: intent_id}}}).encode(), 'identity-mismatch'),
            ('cm_wrong_uid_vs_committed', {**base_cm_entry, 'phase': 'CreationCommittedPendingLedger', 'uid': 'orig-uid', 'resourceVersion': '1', 'creationIdentity': {'uid': 'orig-uid', 'resourceVersion': '1'}}, json.dumps({'apiVersion': 'v1', 'kind': 'ConfigMap', 'metadata': {'name': 'target', 'namespace': registry.NS, 'uid': 'replaced-uid', 'resourceVersion': '2', 'labels': {registry.CREATION_INTENT_LABEL: intent_id}}}).encode(), 'identity-mismatch'),
            ('cm_malformed_json', base_cm_entry, b'{truncated', 'observation-malformed'),
            ('sec_missing_intent_label', base_secret_entry, secret_reconcile_line('target-sec', ''), 'ownership-mismatch'),
            ('sec_wrong_intent_label', base_secret_entry, secret_reconcile_line('target-sec', 'd' * 32), 'ownership-mismatch'),
            ('sec_wrong_type', base_secret_entry, secret_reconcile_line('target-sec', intent_id, secret_type='kubernetes.io/tls'), 'identity-mismatch'),
            ('sec_changed_rv_vs_committed', {**base_secret_entry, 'phase': 'CreationCommittedPendingLedger', 'uid': 'sec-uid-1', 'resourceVersion': '21', 'creationIdentity': {'uid': 'sec-uid-1', 'resourceVersion': '21'}}, secret_reconcile_line('target-sec', intent_id, uid='sec-uid-1', rv='22'), 'identity-mismatch'),
            ('sec_malformed_fields', base_secret_entry, b'only\tthree\tfields\n', 'observation-malformed'),
            ('sec_invalid_utf8', base_secret_entry, b'\xff\xfe\xfd', 'observation-malformed'),
        ]

        for label, entry, observed_stdout, expected_error in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as directory:
                evidence = Path(directory)
                installer = make_installer(evidence)
                journal_path = evidence / registry.RESOURCE_CREATION_JOURNAL_FILENAME
                ledger_path = evidence / registry.CREATED_REFERENCES_FILENAME
                native_journal.durable_write(journal_path, [entry])

                with patch.object(registry, 'kube', return_value=types.SimpleNamespace(stdout=observed_stdout)):
                    with self.assertRaisesRegex(RuntimeError, expected_error):
                        installer.reconcile_pending_creations()

                self.assertFalse(ledger_path.exists())
                self.assertEqual(installer.created, [])
                self.assertEqual(json.loads(journal_path.read_text(encoding='utf-8'))[0]['phase'], entry['phase'])

    def test_corrupt_symlinked_non_regular_oversized_or_locked_files_fail_closed_before_kube(self):
        valid_entry = {
            'intentId': 'e' * 32,
            'reference': 'ConfigMap/' + registry.NS + '/good',
            'kind': 'ConfigMap',
            'apiVersion': 'v1',
            'namespace': registry.NS,
            'name': 'good',
            'ownershipLabel': {registry.CREATION_INTENT_LABEL: 'e' * 32},
            'phase': 'Created',
            'startedAt': '2026-12-13T00:00:00+00:00',
            'uid': 'u1',
            'resourceVersion': '1',
            'creationIdentity': {'uid': 'u1', 'resourceVersion': '1'},
        }

        def assert_both_refuse(installer, expected_regex):
            with patch.object(registry, 'kube') as native:
                with self.assertRaisesRegex(RuntimeError, expected_regex):
                    installer.create(configmap_manifest('blocked'))
                with self.assertRaisesRegex(RuntimeError, expected_regex):
                    installer.reconcile_pending_creations()
            native.assert_not_called()

        # Symlinked journal, ledger, lock, and evidence dir.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outside = root / 'outside.json'
            outside.write_text('[]\n', encoding='utf-8')

            for target_name, expected in (
                (registry.RESOURCE_CREATION_JOURNAL_FILENAME, 'resource-creation-journal-symlink-refused'),
                (registry.CREATED_REFERENCES_FILENAME, 'created-resource-references-symlink-refused'),
                (registry.RESOURCE_CREATION_LOCK_FILENAME, 'resource-creation-lock-symlink-refused'),
            ):
                ev = root / ('ev-sym-' + target_name)
                ev.mkdir()
                os.symlink(outside, ev / target_name)
                with self.subTest(symlink=target_name):
                    assert_both_refuse(make_installer(ev), expected)

            # Directory in place of journal / ledger / lock.
            for target_name, expected in (
                (registry.RESOURCE_CREATION_JOURNAL_FILENAME, 'resource-creation-journal-not-regular-file'),
                (registry.CREATED_REFERENCES_FILENAME, 'created-resource-references-not-regular-file'),
                (registry.RESOURCE_CREATION_LOCK_FILENAME, 'resource-creation-lock-not-regular-file'),
            ):
                ev = root / ('ev-dir-' + target_name)
                ev.mkdir()
                (ev / target_name).mkdir()
                with self.subTest(directory=target_name):
                    assert_both_refuse(make_installer(ev), expected)

            # Corrupt / malformed journal payloads and schema violations.
            bad_journals = [
                ('invalid_json', b'{not-json'),
                ('invalid_utf8', b'\xff\xfe'),
                ('non_list', json.dumps({'not': 'a-list'}).encode()),
                ('bad_phase', json.dumps([{**valid_entry, 'phase': 'Bogus'}]).encode()),
                ('duplicate_intent', json.dumps([valid_entry, valid_entry]).encode()),
                ('ref_mismatch', json.dumps([{**valid_entry, 'reference': 'ConfigMap/' + registry.NS + '/other'}]).encode()),
                ('bad_ownership', json.dumps([{**valid_entry, 'ownershipLabel': {'wrong': 'label'}}]).encode()),
                ('unexpected_key', json.dumps([{**valid_entry, 'extra': 1}]).encode()),
                ('missing_identity_on_created', json.dumps([{k: v for k, v in valid_entry.items() if k != 'creationIdentity'}]).encode()),
                ('secret_with_spec_hash', json.dumps([{**valid_entry, 'kind': 'Secret', 'reference': 'Secret/' + registry.NS + '/good', 'publicSpecSha256': 'nope'}]).encode()),
            ]
            for name, raw in bad_journals:
                ev = root / ('ev-bad-' + name)
                ev.mkdir()
                (ev / registry.RESOURCE_CREATION_JOURNAL_FILENAME).write_bytes(raw)
                with self.subTest(bad_journal=name):
                    assert_both_refuse(make_installer(ev), 'resource-creation-journal-malformed')

            # Corrupt created-resource-references.json.
            ev_bad_ledger = root / 'ev-bad-ledger'
            ev_bad_ledger.mkdir()
            (ev_bad_ledger / registry.CREATED_REFERENCES_FILENAME).write_text('{"not":"a-list"}\n', encoding='utf-8')
            assert_both_refuse(make_installer(ev_bad_ledger), 'created-resource-references-malformed')

            # Oversized journal refuses before parsing.
            ev_big = root / 'ev-big'
            ev_big.mkdir()
            (ev_big / registry.RESOURCE_CREATION_JOURNAL_FILENAME).write_bytes(b' ' * (registry.MAX_JOURNAL_BYTES + 1))
            assert_both_refuse(make_installer(ev_big), 'resource-creation-journal-too-large')

            # Held lock fails closed with BlockingIOError before kube.
            ev_locked = root / 'ev-locked'
            ev_locked.mkdir()
            lock_path = ev_locked / registry.RESOURCE_CREATION_LOCK_FILENAME
            installer = make_installer(ev_locked)
            with native_journal.journal_lock(lock_path), patch.object(registry, 'kube') as native:
                with self.assertRaises(BlockingIOError):
                    installer.create(configmap_manifest('locked'))
                with self.assertRaises(BlockingIOError):
                    installer.reconcile_pending_creations()
            native.assert_not_called()


if __name__ == '__main__':
    unittest.main()
