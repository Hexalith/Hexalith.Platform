"""Offline unit tests for repair_native_runtime.py journal preservation and validation."""
from copy import deepcopy
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import native_journal
import repair_native_runtime as repair_module

NS = repair_module.NS
EVENTSTORE_IMAGE = 'registry.hexalith.com/ext-secrets-1-eventstore@sha256:' + 'a' * 64
INVENTORY_IMAGE = 'registry.hexalith.com/ext-secrets-1-inventory@sha256:' + 'b' * 64


class FakeCluster:
    """In-memory mock cluster tracking deployment replicas, scale calls, and pods."""

    def __init__(self, *, eventstore_replicas=1, tenants_replicas=2, fail_on_redis_restart=False,
                 fail_restore_for=None, mutate_uid_before_restore=None):
        self.uids = {
            'eventstore': 'uid-eventstore',
            'tenants': 'uid-tenants',
            'inventory': 'uid-inventory',
        }
        self.component_uids = {
            'statestore': 'uid-comp-statestore',
            'pubsub': 'uid-comp-pubsub',
            'configstore': 'uid-comp-configstore',
        }
        self.replicas = {
            'eventstore': eventstore_replicas,
            'tenants': tenants_replicas,
            'inventory': 1,
        }
        self.scale_history = []
        self.kube_calls = []
        self.created_components = []
        self.redis_pod_uid = 'uid-redis-old'
        self.redis_deleted = False
        self.fail_on_redis_restart = fail_on_redis_restart
        self.fail_restore_for = set(fail_restore_for or ())
        self.mutate_uid_before_restore = dict(mutate_uid_before_restore or {})
        self.journal_seen_at_first_scale = None
        self.evidence = None

    def references(self):
        installed = {
            'Deployment/' + NS + '/' + name: {'uid': uid}
            for name, uid in self.uids.items()
        }
        for name, uid in self.component_uids.items():
            installed['Component/' + NS + '/' + name] = {'uid': uid}
        return {'installedResources': installed}

    def deployment(self, name):
        return {
            'metadata': {'name': name, 'namespace': NS, 'uid': self.uids[name]},
            'spec': {
                'replicas': self.replicas[name],
                'template': {
                    'spec': {
                        'containers': [
                            {
                                'name': name,
                                'image': 'registry.hexalith.com/ext-secrets-1-' + name + '@sha256:' + '0' * 64,
                                'env': [{'name': 'Inventory__CallerAuthority', 'value': 'legacy'}],
                            }
                        ]
                    }
                },
            },
        }

    def kjson(self, *args):
        kind = args[1]
        if kind == 'deployment':
            return self.deployment(args[2])
        if kind == 'pods':
            items = []
            if self.redis_deleted:
                items.append({
                    'metadata': {'name': 'registry-state-0', 'labels': {'app': 'registry-state'}},
                    'status': {'conditions': [{'type': 'Ready', 'status': 'True'}]},
                })
                items[-1]['metadata']['uid'] = 'uid-redis-new'
            return {'items': items}
        if kind == 'component':
            return {'metadata': {'name': args[2], 'uid': self.component_uids[args[2]]}}
        if kind == 'pod' and args[2] == 'registry-state-0':
            return {'metadata': {'name': 'registry-state-0', 'uid': self.redis_pod_uid}}
        raise AssertionError('unexpected kjson call: ' + repr(args))

    def kube(self, *args, data=None, allowed=(0,), timeout=90):
        self.kube_calls.append(args)
        verb = args[0]
        if verb == 'scale':
            name = args[2]
            target = int(args[5].split('=', 1)[1])
            if target == 0 and self.journal_seen_at_first_scale is None and self.evidence is not None:
                journal_path = self.evidence / repair_module.JOURNAL_NAME
                if journal_path.exists():
                    self.journal_seen_at_first_scale = json.loads(journal_path.read_text())
            if target > 0 and name in self.fail_restore_for:
                raise RuntimeError('simulated-restore-scale-failure:' + name)
            self.replicas[name] = target
            self.scale_history.append((name, target))
            return SimpleNamespace(stdout=b'')
        if verb == 'delete' and args[1] == 'pod' and args[2] == 'registry-state-0':
            if self.fail_on_redis_restart:
                for target_name, new_uid in self.mutate_uid_before_restore.items():
                    self.uids[target_name] = new_uid
                raise RuntimeError('simulated-mid-repair-failure')
            self.redis_deleted = True
            return SimpleNamespace(stdout=b'')
        if verb == 'exec':
            # ACL DRYRUN <app> HGET <key> value
            app = args[args.index('DRYRUN') + 1]
            key = args[args.index('HGET') + 1]
            allowed_reply = b'OK\n' if key.startswith(app + '||') else b'NOPERM\n'
            return SimpleNamespace(stdout=allowed_reply)
        if verb in ('patch', 'rollout'):
            return SimpleNamespace(stdout=b'')
        raise AssertionError('unexpected kube call: ' + repr(args))


class RepairNativeRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temporary = TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)

    def make_installer(self, cluster):
        cluster.evidence = self.directory
        (self.directory / 'installation-references.json').write_text(json.dumps(cluster.references()))
        return SimpleNamespace(
            evidence=self.directory,
            create=lambda obj: cluster.created_components.append(obj['metadata']['name']),
            secret_field=lambda name, key: 'offline-secret-' + key,
        )

    def valid_journal(self, *, phase='Prepared', writers=None):
        return {
            'writers': writers if writers is not None else [
                {'name': 'eventstore', 'uid': 'uid-eventstore', 'replicas': 1},
                {'name': 'tenants', 'uid': 'uid-tenants', 'replicas': 2},
            ],
            'phase': phase,
            'nativeInitializationRepeated': False,
            'contractOperations': 0,
        }

    def run_repair(self, cluster, installer, *, track_writes=None):
        real_durable_write = repair_module.durable_write

        def recording_write(path, value, create_only=False):
            if track_writes is not None:
                track_writes.append((Path(path).name, deepcopy(value), create_only))
            return real_durable_write(path, value, create_only=create_only)

        with patch.object(repair_module, 'kjson', side_effect=cluster.kjson), \
                patch.object(repair_module, 'kube', side_effect=cluster.kube), \
                patch.object(repair_module, 'preload') as preload_mock, \
                patch.object(repair_module, 'durable_write', side_effect=recording_write), \
                patch.object(repair_module.time, 'sleep'):
            repair_module.repair(installer, EVENTSTORE_IMAGE, INVENTORY_IMAGE)
            return preload_mock

    def test_first_run_captures_nonzero_replicas_durably_and_restores_them(self):
        cluster = FakeCluster(eventstore_replicas=1, tenants_replicas=2)
        installer = self.make_installer(cluster)
        writes = []

        preload_mock = self.run_repair(cluster, installer, track_writes=writes)

        self.assertEqual(preload_mock.call_count, 2)
        expected_writers = [
            {'name': 'eventstore', 'uid': 'uid-eventstore', 'replicas': 1},
            {'name': 'tenants', 'uid': 'uid-tenants', 'replicas': 2},
        ]
        self.assertEqual(cluster.journal_seen_at_first_scale['phase'], 'Prepared')
        self.assertEqual(cluster.journal_seen_at_first_scale['writers'], expected_writers)
        self.assertEqual(writes[0][0], repair_module.JOURNAL_NAME)
        self.assertTrue(writes[0][2])  # create_only=True on initial write
        self.assertEqual(writes[0][1]['writers'], expected_writers)
        self.assertEqual(cluster.scale_history, [('eventstore', 0), ('tenants', 0), ('eventstore', 1), ('tenants', 2)])
        self.assertEqual(cluster.replicas['eventstore'], 1)
        self.assertEqual(cluster.replicas['tenants'], 2)

        final_journal = json.loads((self.directory / repair_module.JOURNAL_NAME).read_text())
        self.assertEqual(final_journal['phase'], 'ReadyForReadOnlyVerification')
        self.assertEqual(final_journal['writers'], expected_writers)
        self.assertEqual(final_journal['eventstoreImage'], EVENTSTORE_IMAGE)
        self.assertEqual(final_journal['inventoryImage'], INVENTORY_IMAGE)

    def test_restart_after_full_or_partial_scale_down_preserves_existing_journal_counts(self):
        cases = [
            ('full-scale-down-prepared', 'Prepared', 0, 0, None),
            ('partial-scale-down-prepared', 'Prepared', 0, 2, None),
            ('full-scale-down-mid-phase', 'ScopedComponentsAndAclWritten', 0, 0, None),
            ('reversed-writer-order-in-journal', 'Prepared', 0, 0, [
                {'name': 'tenants', 'uid': 'uid-tenants', 'replicas': 2},
                {'name': 'eventstore', 'uid': 'uid-eventstore', 'replicas': 1},
            ]),
        ]
        expected_writers = [
            {'name': 'eventstore', 'uid': 'uid-eventstore', 'replicas': 1},
            {'name': 'tenants', 'uid': 'uid-tenants', 'replicas': 2},
        ]
        for label, phase, live_eventstore, live_tenants, initial_writers in cases:
            with self.subTest(case=label), TemporaryDirectory() as tmp:
                self.directory = Path(tmp)
                cluster = FakeCluster(eventstore_replicas=live_eventstore, tenants_replicas=live_tenants)
                installer = self.make_installer(cluster)
                journal_path = self.directory / repair_module.JOURNAL_NAME
                native_journal.durable_write(journal_path, self.valid_journal(phase=phase, writers=initial_writers))
                writes = []

                self.run_repair(cluster, installer, track_writes=writes)

                # Must never overwrite with Prepared or live 0 replicas at startup.
                self.assertTrue(all(not create_only for _, _, create_only in writes))
                self.assertTrue(all(entry['writers'] == expected_writers for _, entry, _ in writes))
                self.assertEqual(cluster.journal_seen_at_first_scale['writers'], initial_writers or expected_writers)
                self.assertEqual(cluster.scale_history, [('eventstore', 0), ('tenants', 0), ('eventstore', 1), ('tenants', 2)])
                self.assertEqual(cluster.replicas['eventstore'], 1)
                self.assertEqual(cluster.replicas['tenants'], 2)

                final_journal = json.loads(journal_path.read_text())
                self.assertEqual(final_journal['phase'], 'ReadyForReadOnlyVerification')
                self.assertEqual(final_journal['writers'], expected_writers)

    def test_failure_mid_repair_after_scale_down_then_retry_restores_original_nonzero_counts(self):
        # Simulate a failure mid-repair where restore also fails, leaving both writers at 0.
        first_cluster = FakeCluster(
            eventstore_replicas=1,
            tenants_replicas=3,
            fail_on_redis_restart=True,
            fail_restore_for={'eventstore', 'tenants'},
        )
        first_installer = self.make_installer(first_cluster)
        with self.assertRaisesRegex(RuntimeError, 'simulated-restore-scale-failure'):
            self.run_repair(first_cluster, first_installer)

        self.assertEqual(first_cluster.replicas['eventstore'], 0)
        self.assertEqual(first_cluster.replicas['tenants'], 0)
        expected_writers = [
            {'name': 'eventstore', 'uid': 'uid-eventstore', 'replicas': 1},
            {'name': 'tenants', 'uid': 'uid-tenants', 'replicas': 3},
        ]
        journal_path = self.directory / repair_module.JOURNAL_NAME
        mid_journal = json.loads(journal_path.read_text())
        self.assertEqual(mid_journal['phase'], 'ScopedComponentsAndAclWritten')
        self.assertEqual(mid_journal['writers'], expected_writers)

        # Retry while the cluster still reports 0 replicas for both writers.
        retry_cluster = FakeCluster(eventstore_replicas=0, tenants_replicas=0)
        retry_installer = self.make_installer(retry_cluster)
        retry_writes = []
        self.run_repair(retry_cluster, retry_installer, track_writes=retry_writes)

        self.assertTrue(all(entry['writers'] == expected_writers for _, entry, _ in retry_writes))
        self.assertEqual(retry_cluster.scale_history, [('eventstore', 0), ('tenants', 0), ('eventstore', 1), ('tenants', 3)])
        self.assertEqual(retry_cluster.replicas['eventstore'], 1)
        self.assertEqual(retry_cluster.replicas['tenants'], 3)
        final_journal = json.loads(journal_path.read_text())
        self.assertEqual(final_journal['phase'], 'ReadyForReadOnlyVerification')
        self.assertEqual(final_journal['writers'], expected_writers)

    def test_mid_repair_failure_restores_writers_immediately_and_preserves_journal(self):
        cluster = FakeCluster(eventstore_replicas=2, tenants_replicas=1, fail_on_redis_restart=True)
        installer = self.make_installer(cluster)
        with self.assertRaisesRegex(RuntimeError, 'simulated-mid-repair-failure'):
            self.run_repair(cluster, installer)

        self.assertEqual(cluster.scale_history, [('eventstore', 0), ('tenants', 0), ('eventstore', 2), ('tenants', 1)])
        self.assertEqual(cluster.replicas['eventstore'], 2)
        self.assertEqual(cluster.replicas['tenants'], 1)
        persisted = json.loads((self.directory / repair_module.JOURNAL_NAME).read_text())
        self.assertEqual(persisted['writers'], [
            {'name': 'eventstore', 'uid': 'uid-eventstore', 'replicas': 2},
            {'name': 'tenants', 'uid': 'uid-tenants', 'replicas': 1},
        ])

    def test_corrupt_invalid_or_mismatched_existing_journal_fails_closed_without_overwrite_or_scaling(self):
        valid = self.valid_journal()
        cases = [
            ('corrupt-json', b'{truncated', 'native-runtime-repair-journal-corrupt'),
            ('empty-file', b'', 'native-runtime-repair-journal-corrupt'),
            ('invalid-utf8', b'\xff\xfe\x00', 'native-runtime-repair-journal-corrupt'),
            ('non-dict-list', b'[]', 'native-runtime-repair-journal-invalid-schema'),
            ('non-dict-string', b'"hello"', 'native-runtime-repair-journal-invalid-schema'),
            ('unexpected-top-level-field', json.dumps(dict(valid, injected='bad')).encode(), 'native-runtime-repair-journal-unexpected-fields'),
            ('invalid-phase', json.dumps(dict(valid, phase='Tampered')).encode(), 'native-runtime-repair-journal-invalid-phase'),
            ('missing-phase', json.dumps({k: v for k, v in valid.items() if k != 'phase'}).encode(), 'native-runtime-repair-journal-invalid-phase'),
            ('init-repeated-true', json.dumps(dict(valid, nativeInitializationRepeated=True)).encode(), 'native-runtime-repair-journal-invalid-schema'),
            ('contract-ops-nonzero', json.dumps(dict(valid, contractOperations=1)).encode(), 'native-runtime-repair-journal-invalid-schema'),
            ('contract-ops-bool-false', json.dumps(dict(valid, contractOperations=False)).encode(), 'native-runtime-repair-journal-invalid-schema'),
            ('writers-not-list', json.dumps(dict(valid, writers={})).encode(), 'native-runtime-repair-journal-invalid-writers'),
            ('writer-entry-not-dict', json.dumps(dict(valid, writers=['eventstore'])).encode(), 'native-runtime-repair-journal-invalid-writer-entry'),
            ('writer-entry-extra-key', json.dumps(dict(valid, writers=[
                {'name': 'eventstore', 'uid': 'uid-eventstore', 'replicas': 1, 'extra': True},
                {'name': 'tenants', 'uid': 'uid-tenants', 'replicas': 2},
            ])).encode(), 'native-runtime-repair-journal-invalid-writer-entry'),
            ('missing-writer', json.dumps(dict(valid, writers=[
                {'name': 'eventstore', 'uid': 'uid-eventstore', 'replicas': 1},
            ])).encode(), 'native-runtime-repair-journal-missing-writers:tenants'),
            ('extra-unknown-writer', json.dumps(dict(valid, writers=[
                {'name': 'eventstore', 'uid': 'uid-eventstore', 'replicas': 1},
                {'name': 'tenants', 'uid': 'uid-tenants', 'replicas': 2},
                {'name': 'inventory', 'uid': 'uid-inventory', 'replicas': 1},
            ])).encode(), 'native-runtime-repair-journal-unexpected-writer'),
            ('duplicate-writer', json.dumps(dict(valid, writers=[
                {'name': 'eventstore', 'uid': 'uid-eventstore', 'replicas': 1},
                {'name': 'eventstore', 'uid': 'uid-eventstore', 'replicas': 1},
            ])).encode(), 'native-runtime-repair-journal-duplicate-writer:eventstore'),
            ('uid-mismatch', json.dumps(dict(valid, writers=[
                {'name': 'eventstore', 'uid': 'uid-other', 'replicas': 1},
                {'name': 'tenants', 'uid': 'uid-tenants', 'replicas': 2},
            ])).encode(), 'native-runtime-repair-journal-writer-uid-mismatch:eventstore'),
            ('negative-replicas', json.dumps(dict(valid, writers=[
                {'name': 'eventstore', 'uid': 'uid-eventstore', 'replicas': -1},
                {'name': 'tenants', 'uid': 'uid-tenants', 'replicas': 2},
            ])).encode(), 'native-runtime-repair-invalid-replicas:eventstore'),
            ('bool-true-replicas', json.dumps(dict(valid, writers=[
                {'name': 'eventstore', 'uid': 'uid-eventstore', 'replicas': True},
                {'name': 'tenants', 'uid': 'uid-tenants', 'replicas': 2},
            ])).encode(), 'native-runtime-repair-invalid-replicas:eventstore'),
            ('bool-false-replicas', json.dumps(dict(valid, writers=[
                {'name': 'eventstore', 'uid': 'uid-eventstore', 'replicas': False},
                {'name': 'tenants', 'uid': 'uid-tenants', 'replicas': 2},
            ])).encode(), 'native-runtime-repair-invalid-replicas:eventstore'),
            ('string-replicas', json.dumps(dict(valid, writers=[
                {'name': 'eventstore', 'uid': 'uid-eventstore', 'replicas': '1'},
                {'name': 'tenants', 'uid': 'uid-tenants', 'replicas': 2},
            ])).encode(), 'native-runtime-repair-invalid-replicas:eventstore'),
            ('float-replicas', json.dumps(dict(valid, writers=[
                {'name': 'eventstore', 'uid': 'uid-eventstore', 'replicas': 1.5},
                {'name': 'tenants', 'uid': 'uid-tenants', 'replicas': 2},
            ])).encode(), 'native-runtime-repair-invalid-replicas:eventstore'),
            ('none-replicas', json.dumps(dict(valid, writers=[
                {'name': 'eventstore', 'uid': 'uid-eventstore', 'replicas': None},
                {'name': 'tenants', 'uid': 'uid-tenants', 'replicas': 2},
            ])).encode(), 'native-runtime-repair-invalid-replicas:eventstore'),
        ]

        for label, payload, expected_error in cases:
            with self.subTest(case=label), TemporaryDirectory() as tmp:
                self.directory = Path(tmp)
                cluster = FakeCluster(eventstore_replicas=1, tenants_replicas=2)
                installer = self.make_installer(cluster)
                journal_path = self.directory / repair_module.JOURNAL_NAME
                journal_path.write_bytes(payload)

                with patch.object(repair_module, 'kjson') as kjson_mock, \
                        patch.object(repair_module, 'kube') as kube_mock, \
                        patch.object(repair_module, 'preload') as preload_mock:
                    with self.assertRaisesRegex(RuntimeError, expected_error):
                        repair_module.repair(installer, EVENTSTORE_IMAGE, INVENTORY_IMAGE)
                    kjson_mock.assert_not_called()
                    kube_mock.assert_not_called()
                    preload_mock.assert_not_called()
                # Corrupt/mismatched file must remain byte-for-byte untouched.
                self.assertEqual(journal_path.read_bytes(), payload)

    def test_symlink_directory_fifo_and_oversized_journal_fail_closed(self):
        # Symlink to valid target file
        with self.subTest(case='symlink-to-valid'), TemporaryDirectory() as tmp:
            self.directory = Path(tmp)
            cluster = FakeCluster()
            installer = self.make_installer(cluster)
            target = self.directory / 'external-target.json'
            target_bytes = json.dumps(self.valid_journal()).encode()
            target.write_bytes(target_bytes)
            journal_path = self.directory / repair_module.JOURNAL_NAME
            os.symlink(target, journal_path)

            with patch.object(repair_module, 'kjson') as kjson_mock, \
                    patch.object(repair_module, 'kube') as kube_mock, \
                    patch.object(repair_module, 'preload') as preload_mock:
                with self.assertRaisesRegex(RuntimeError, 'native-runtime-repair-journal-symlink-refused'):
                    repair_module.repair(installer, EVENTSTORE_IMAGE, INVENTORY_IMAGE)
                kjson_mock.assert_not_called()
                kube_mock.assert_not_called()
                preload_mock.assert_not_called()
            self.assertTrue(journal_path.is_symlink())
            self.assertEqual(target.read_bytes(), target_bytes)

        # Dangling symlink
        with self.subTest(case='dangling-symlink'), TemporaryDirectory() as tmp:
            self.directory = Path(tmp)
            cluster = FakeCluster()
            installer = self.make_installer(cluster)
            journal_path = self.directory / repair_module.JOURNAL_NAME
            os.symlink(self.directory / 'does-not-exist.json', journal_path)

            with patch.object(repair_module, 'kjson') as kjson_mock, \
                    patch.object(repair_module, 'kube') as kube_mock, \
                    patch.object(repair_module, 'preload') as preload_mock:
                with self.assertRaisesRegex(RuntimeError, 'native-runtime-repair-journal-symlink-refused'):
                    repair_module.repair(installer, EVENTSTORE_IMAGE, INVENTORY_IMAGE)
                kjson_mock.assert_not_called()
                kube_mock.assert_not_called()
                preload_mock.assert_not_called()
            self.assertTrue(journal_path.is_symlink())

        # Directory in place of journal
        with self.subTest(case='directory-journal'), TemporaryDirectory() as tmp:
            self.directory = Path(tmp)
            cluster = FakeCluster()
            installer = self.make_installer(cluster)
            journal_path = self.directory / repair_module.JOURNAL_NAME
            journal_path.mkdir()

            with patch.object(repair_module, 'kjson') as kjson_mock, \
                    patch.object(repair_module, 'kube') as kube_mock, \
                    patch.object(repair_module, 'preload') as preload_mock:
                with self.assertRaisesRegex(RuntimeError, 'native-runtime-repair-journal-not-regular-file'):
                    repair_module.repair(installer, EVENTSTORE_IMAGE, INVENTORY_IMAGE)
                kjson_mock.assert_not_called()
                kube_mock.assert_not_called()
                preload_mock.assert_not_called()
            self.assertTrue(journal_path.is_dir())

        # FIFO (named pipe) must fail closed without blocking
        with self.subTest(case='fifo-journal'), TemporaryDirectory() as tmp:
            self.directory = Path(tmp)
            cluster = FakeCluster()
            installer = self.make_installer(cluster)
            journal_path = self.directory / repair_module.JOURNAL_NAME
            os.mkfifo(journal_path)

            with patch.object(repair_module, 'kjson') as kjson_mock, \
                    patch.object(repair_module, 'kube') as kube_mock, \
                    patch.object(repair_module, 'preload') as preload_mock:
                with self.assertRaisesRegex(RuntimeError, 'native-runtime-repair-journal-not-regular-file'):
                    repair_module.repair(installer, EVENTSTORE_IMAGE, INVENTORY_IMAGE)
                kjson_mock.assert_not_called()
                kube_mock.assert_not_called()
                preload_mock.assert_not_called()

        # Oversized journal
        with self.subTest(case='oversized-journal'), TemporaryDirectory() as tmp:
            self.directory = Path(tmp)
            cluster = FakeCluster()
            installer = self.make_installer(cluster)
            journal_path = self.directory / repair_module.JOURNAL_NAME
            journal_path.write_bytes(b' ' * (repair_module.MAX_JOURNAL_BYTES + 1))

            with patch.object(repair_module, 'kjson') as kjson_mock, \
                    patch.object(repair_module, 'kube') as kube_mock, \
                    patch.object(repair_module, 'preload') as preload_mock:
                with self.assertRaisesRegex(RuntimeError, 'native-runtime-repair-journal-too-large'):
                    repair_module.repair(installer, EVENTSTORE_IMAGE, INVENTORY_IMAGE)
                kjson_mock.assert_not_called()
                kube_mock.assert_not_called()
                preload_mock.assert_not_called()

    def test_lock_symlink_and_concurrent_lock_fail_closed(self):
        cluster = FakeCluster()
        installer = self.make_installer(cluster)
        lock_path = self.directory / repair_module.LOCK_NAME
        os.symlink(self.directory / 'other.lock', lock_path)

        with patch.object(repair_module, 'kjson') as kjson_mock, \
                patch.object(repair_module, 'kube') as kube_mock, \
                patch.object(repair_module, 'preload') as preload_mock:
            with self.assertRaisesRegex(RuntimeError, 'native-runtime-repair-lock-symlink-refused'):
                repair_module.repair(installer, EVENTSTORE_IMAGE, INVENTORY_IMAGE)
            kjson_mock.assert_not_called()
            kube_mock.assert_not_called()
            preload_mock.assert_not_called()

        lock_path.unlink()
        with native_journal.journal_lock(lock_path):
            with patch.object(repair_module, 'kjson') as kjson_mock, \
                    patch.object(repair_module, 'kube') as kube_mock, \
                    patch.object(repair_module, 'preload') as preload_mock:
                with self.assertRaises(BlockingIOError):
                    repair_module.repair(installer, EVENTSTORE_IMAGE, INVENTORY_IMAGE)
                kjson_mock.assert_not_called()
                kube_mock.assert_not_called()
                preload_mock.assert_not_called()

    def test_first_run_invalid_live_replicas_fails_closed_before_preload_or_journal(self):
        for bad_value in (-1, True, False, '1', None):
            with self.subTest(replicas=bad_value), TemporaryDirectory() as tmp:
                self.directory = Path(tmp)
                cluster = FakeCluster(eventstore_replicas=bad_value, tenants_replicas=2)
                installer = self.make_installer(cluster)
                with patch.object(repair_module, 'kjson', side_effect=cluster.kjson), \
                        patch.object(repair_module, 'kube') as kube_mock, \
                        patch.object(repair_module, 'preload') as preload_mock:
                    with self.assertRaisesRegex(RuntimeError, 'native-runtime-repair-invalid-replicas:eventstore'):
                        repair_module.repair(installer, EVENTSTORE_IMAGE, INVENTORY_IMAGE)
                    preload_mock.assert_not_called()
                    kube_mock.assert_not_called()
                self.assertFalse((self.directory / repair_module.JOURNAL_NAME).exists())

    def test_existing_journal_with_zero_replicas_is_valid_and_preserved(self):
        cluster = FakeCluster(eventstore_replicas=0, tenants_replicas=0)
        installer = self.make_installer(cluster)
        zero_writers = [
            {'name': 'eventstore', 'uid': 'uid-eventstore', 'replicas': 0},
            {'name': 'tenants', 'uid': 'uid-tenants', 'replicas': 0},
        ]
        journal_path = self.directory / repair_module.JOURNAL_NAME
        native_journal.durable_write(journal_path, self.valid_journal(writers=zero_writers))

        self.run_repair(cluster, installer)

        self.assertEqual(cluster.scale_history, [('eventstore', 0), ('tenants', 0), ('eventstore', 0), ('tenants', 0)])
        self.assertEqual(json.loads(journal_path.read_text())['writers'], zero_writers)

    def test_finally_restore_skips_changed_uid_and_continues_restoring_remaining_writers(self):
        # Case 1: eventstore UID changes before restore -> eventstore skipped, tenants still restored.
        cluster = FakeCluster(
            eventstore_replicas=1,
            tenants_replicas=2,
            fail_on_redis_restart=True,
            mutate_uid_before_restore={'eventstore': 'uid-eventstore-replaced'},
        )
        installer = self.make_installer(cluster)
        with self.assertRaisesRegex(RuntimeError, 'simulated-mid-repair-failure'):
            self.run_repair(cluster, installer)
        self.assertEqual(cluster.scale_history, [('eventstore', 0), ('tenants', 0), ('tenants', 2)])
        self.assertEqual(cluster.replicas['eventstore'], 0)
        self.assertEqual(cluster.replicas['tenants'], 2)

        # Case 2: restoring eventstore fails -> tenants still gets restored before error propagates.
        with TemporaryDirectory() as tmp:
            self.directory = Path(tmp)
            cluster2 = FakeCluster(
                eventstore_replicas=1,
                tenants_replicas=2,
                fail_restore_for={'eventstore'},
            )
            installer2 = self.make_installer(cluster2)
            with self.assertRaisesRegex(RuntimeError, 'simulated-restore-scale-failure:eventstore'):
                self.run_repair(cluster2, installer2)
            self.assertEqual(cluster2.scale_history, [('eventstore', 0), ('tenants', 0), ('tenants', 2)])
            self.assertEqual(cluster2.replicas['tenants'], 2)

    def test_live_workload_uid_change_with_existing_journal_fails_closed_without_mutation(self):
        cluster = FakeCluster(eventstore_replicas=0, tenants_replicas=0)
        installer = self.make_installer(cluster)
        journal_path = self.directory / repair_module.JOURNAL_NAME
        original_journal = self.valid_journal()
        native_journal.durable_write(journal_path, original_journal)
        before_bytes = journal_path.read_bytes()
        cluster.uids['tenants'] = 'uid-tenants-replaced'

        with patch.object(repair_module, 'kjson', side_effect=cluster.kjson), \
                patch.object(repair_module, 'kube') as kube_mock, \
                patch.object(repair_module, 'preload') as preload_mock:
            with self.assertRaisesRegex(RuntimeError, 'new-workload-uid-changed:tenants'):
                repair_module.repair(installer, EVENTSTORE_IMAGE, INVENTORY_IMAGE)
            preload_mock.assert_not_called()
            kube_mock.assert_not_called()
        self.assertEqual(journal_path.read_bytes(), before_bytes)

    def test_first_run_create_only_refuses_to_overwrite_journal_appearing_before_scale_down(self):
        cluster = FakeCluster(eventstore_replicas=0, tenants_replicas=0)
        installer = self.make_installer(cluster)
        journal_path = self.directory / repair_module.JOURNAL_NAME
        preserved = self.valid_journal()

        def appear_during_preload(*args):
            if not journal_path.exists():
                native_journal.durable_write(journal_path, preserved)

        with patch.object(repair_module, 'kjson', side_effect=cluster.kjson), \
                patch.object(repair_module, 'kube') as kube_mock, \
                patch.object(repair_module, 'preload', side_effect=appear_during_preload):
            with self.assertRaises(FileExistsError):
                repair_module.repair(installer, EVENTSTORE_IMAGE, INVENTORY_IMAGE)
            kube_mock.assert_not_called()
        self.assertEqual(json.loads(journal_path.read_text()), preserved)


if __name__ == '__main__':
    unittest.main()
