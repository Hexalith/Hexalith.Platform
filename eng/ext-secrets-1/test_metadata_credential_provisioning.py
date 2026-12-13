"""Offline unit tests for metadata-credential pre-issuance recovery identity and cleanup."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import install_current_inventory as inventory
from native_journal import durable_write, journal_lock


class MetadataCredentialProvisioningTests(unittest.TestCase):
    def setUp(self):
        self.temporary = TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)
        self.journal_path = self.directory / inventory.METADATA_JOURNAL_FILENAME

    def _read_journal(self):
        return json.loads(self.journal_path.read_text())

    def test_pre_issuance_recovery_identity_is_durably_written_before_create_orphan(self):
        observed_before_create = {}
        sent_payload = {}

        def bao(*args, data=None, **kwargs):
            if args == ('policy', 'list', '-format=json'):
                return SimpleNamespace(stdout=b'[]')
            if args[:2] == ('policy', 'write'):
                return SimpleNamespace(stdout=b'')
            if args[:3] == ('write', '-format=json', 'auth/token/create-orphan'):
                self.assertTrue(self.journal_path.exists())
                observed_before_create.update(self._read_journal())
                sent_payload.update(json.loads(data.decode()))
                return SimpleNamespace(
                    stdout=json.dumps({
                        'auth': {
                            'client_token': 'offline-fresh-secret-token',
                            'accessor': 'public-accessor-1',
                            'lease_duration': 86400,
                        }
                    }).encode()
                )
            raise AssertionError(f'unexpected bao call: {args}')

        installer = SimpleNamespace(
            evidence=self.directory,
            bao=bao,
            secret=Mock(return_value={'uid': 'secret-uid-1', 'resourceVersion': '42'}),
        )
        with patch.object(inventory, 'kube', return_value=SimpleNamespace(stdout=b'')):
            token, accessor, duration, policy = inventory.create_metadata_credential(installer)

        self.assertEqual(bytes(token), b'offline-fresh-secret-token')
        self.assertEqual(accessor, 'public-accessor-1')
        self.assertEqual(duration, 86400)
        self.assertIn('ext-secrets-1-isolated/metadata', policy)

        # Pre-issuance journal existed before create-orphan with exact recovery identity.
        self.assertEqual(observed_before_create['phase'], 'IssuanceStarted')
        self.assertIsNone(observed_before_create['accessor'])
        self.assertEqual(observed_before_create['secretCreationPhase'], 'NotStarted')
        self.assertEqual(observed_before_create['policy'], inventory.METADATA_POLICY_NAME)
        issuance_id = observed_before_create['issuanceId']
        self.assertTrue(isinstance(issuance_id, str) and len(issuance_id) >= 32)
        expected_display = inventory.METADATA_DISPLAY_NAME_PREFIX + '-' + issuance_id
        self.assertEqual(observed_before_create['displayName'], expected_display)
        self.assertEqual(sent_payload['display_name'], expected_display)
        self.assertEqual(sent_payload['meta'], observed_before_create['recoveryMeta'])
        self.assertEqual(sent_payload['meta']['issuance_id'], issuance_id)
        self.assertEqual(sent_payload['meta']['policy'], inventory.METADATA_POLICY_NAME)

        # Final journal transitioned cleanly to Stored with zero token leakage.
        raw_final = self.journal_path.read_text()
        self.assertNotIn('offline-fresh-secret-token', raw_final)
        final = json.loads(raw_final)
        self.assertEqual(final['phase'], 'Stored')
        self.assertEqual(final['issuanceId'], issuance_id)
        self.assertEqual(final['displayName'], expected_display)
        self.assertEqual(final['accessor'], 'public-accessor-1')
        self.assertEqual(final['leaseDuration'], 86400)
        self.assertEqual(final['secretCreationPhase'], 'Created')
        self.assertEqual(final['secretIdentity'], {'uid': 'secret-uid-1', 'resourceVersion': '42'})

    def test_pre_issuance_journal_write_failure_deletes_policy_without_calling_create_orphan(self):
        calls = []

        def bao(*args, **kwargs):
            calls.append(args)
            return SimpleNamespace(stdout=b'[]' if args[:2] == ('policy', 'list') else b'')

        installer = SimpleNamespace(evidence=self.directory, bao=bao, secret=Mock())
        with patch.object(inventory, 'kube', return_value=SimpleNamespace(stdout=b'')), \
                patch.object(inventory, 'durable_write', side_effect=OSError('disk-full')):
            with self.assertRaisesRegex(OSError, 'disk-full'):
                inventory.create_metadata_credential(installer)

        self.assertFalse(any(len(args) >= 3 and args[2] == 'auth/token/create-orphan' for args in calls))
        self.assertEqual(calls[-1], ('policy', 'delete', inventory.METADATA_POLICY_NAME))
        self.assertFalse(self.journal_path.exists())
        installer.secret.assert_not_called()

    def test_lost_create_orphan_response_preserves_recovery_identity_and_strips_policy(self):
        for policy_delete_fails in (False, True):
            with self.subTest(policy_delete_fails=policy_delete_fails), TemporaryDirectory() as temp:
                evidence = Path(temp)
                journal_path = evidence / inventory.METADATA_JOURNAL_FILENAME
                sent_payload = {}

                def bao(*args, data=None, **kwargs):
                    if args == ('policy', 'list', '-format=json'):
                        return SimpleNamespace(stdout=b'[]')
                    if args[:2] == ('policy', 'write'):
                        return SimpleNamespace(stdout=b'')
                    if args[:3] == ('write', '-format=json', 'auth/token/create-orphan'):
                        sent_payload.update(json.loads(data.decode()))
                        raise RuntimeError('command-failed:kubectl:137')
                    if args == ('policy', 'delete', inventory.METADATA_POLICY_NAME):
                        if policy_delete_fails:
                            raise RuntimeError('policy-delete-timeout')
                        return SimpleNamespace(stdout=b'')
                    raise AssertionError(f'unexpected bao call: {args}')

                installer = SimpleNamespace(evidence=evidence, bao=bao, secret=Mock())
                with patch.object(inventory, 'kube', return_value=SimpleNamespace(stdout=b'')):
                    with self.assertRaisesRegex(RuntimeError, 'command-failed:kubectl:137'):
                        inventory.create_metadata_credential(installer)

                installer.secret.assert_not_called()
                state = json.loads(journal_path.read_text())
                self.assertEqual(state['phase'], 'IssuanceUnknown')
                self.assertIsNone(state['accessor'])
                self.assertEqual(state['displayName'], sent_payload['display_name'])
                self.assertEqual(state['recoveryMeta'], sent_payload['meta'])
                self.assertEqual(state['scopePolicyRemoved'], not policy_delete_fails)

    def test_malformed_json_or_missing_auth_leaves_issuance_unknown_without_leaking_stdout(self):
        secret_marker = 'super-secret-truncated-token-value'
        payloads = [
            b'',
            b'not-json-at-all ' + secret_marker.encode(),
            b'{"auth":{"client_token":"' + secret_marker.encode(),
            b'\xff\xfe\xfd',
            b'[]',
            b'{"data":{}}',
            b'{"auth":null}',
            b'{"auth":{}}',
        ]
        for raw_stdout in payloads:
            with self.subTest(raw_stdout=raw_stdout), TemporaryDirectory() as temp:
                evidence = Path(temp)
                journal_path = evidence / inventory.METADATA_JOURNAL_FILENAME
                calls = []

                def bao(*args, data=None, **kwargs):
                    calls.append(args)
                    if args == ('policy', 'list', '-format=json'):
                        return SimpleNamespace(stdout=b'[]')
                    if args[:3] == ('write', '-format=json', 'auth/token/create-orphan'):
                        return SimpleNamespace(stdout=raw_stdout)
                    return SimpleNamespace(stdout=b'')

                installer = SimpleNamespace(evidence=evidence, bao=bao, secret=Mock())
                with patch.object(inventory, 'kube', return_value=SimpleNamespace(stdout=b'')), \
                        patch.object(inventory, 'application_request') as app_req:
                    with self.assertRaises(RuntimeError) as context:
                        inventory.create_metadata_credential(installer)

                self.assertEqual(str(context.exception), 'metadata-credential-issuance-response-malformed')
                self.assertNotIn(secret_marker, str(context.exception))
                app_req.assert_not_called()
                installer.secret.assert_not_called()
                self.assertEqual(calls[-1], ('policy', 'delete', inventory.METADATA_POLICY_NAME))
                raw_journal = journal_path.read_text()
                self.assertNotIn(secret_marker, raw_journal)
                state = json.loads(raw_journal)
                self.assertEqual(state['phase'], 'IssuanceUnknown')
                self.assertIsNone(state['accessor'])
                self.assertTrue(state['scopePolicyRemoved'])
                self.assertTrue(state['issuanceId'])
                self.assertTrue(state['displayName'].endswith(state['issuanceId']))

    def test_partial_response_with_accessor_revokes_via_revoke_accessor_and_deletes_policy(self):
        secret_value = 'partial-secret-token-never-logged'
        cases = [
            {'accessor': 'partial-accessor-1'},
            {'accessor': 'partial-accessor-2', 'client_token': ''},
            {'accessor': 'partial-accessor-3', 'client_token': secret_value},
            {'accessor': 'partial-accessor-4', 'client_token': secret_value, 'lease_duration': '86400'},
            {'accessor': 'partial-accessor-5', 'client_token': secret_value, 'lease_duration': True},
            {'accessor': 'partial-accessor-6', 'client_token': secret_value, 'lease_duration': 0},
        ]
        for auth in cases:
            with self.subTest(auth=auth), TemporaryDirectory() as temp:
                evidence = Path(temp)
                journal_path = evidence / inventory.METADATA_JOURNAL_FILENAME
                revoked_accessors = []
                calls = []

                def bao(*args, data=None, **kwargs):
                    calls.append(args)
                    if args == ('policy', 'list', '-format=json'):
                        return SimpleNamespace(stdout=b'[]')
                    if args[:3] == ('write', '-format=json', 'auth/token/create-orphan'):
                        return SimpleNamespace(stdout=json.dumps({'auth': dict(auth)}).encode())
                    if args[:2] == ('write', 'auth/token/revoke-accessor'):
                        # Journal must record CleanupPending + Started + accessor before revoking.
                        mid = json.loads(journal_path.read_text())
                        self.assertEqual(mid['phase'], 'CleanupPending')
                        self.assertEqual(mid['revocationPhase'], 'Started')
                        self.assertEqual(mid['accessor'], auth['accessor'])
                        revoked_accessors.append(json.loads(data.decode())['accessor'])
                        return SimpleNamespace(stdout=b'')
                    return SimpleNamespace(stdout=b'')

                installer = SimpleNamespace(evidence=evidence, bao=bao, secret=Mock())
                with patch.object(inventory, 'kube', return_value=SimpleNamespace(stdout=b'')), \
                        patch.object(inventory, 'application_request') as app_req:
                    with self.assertRaisesRegex(RuntimeError, 'metadata-credential-issuance-response-malformed'):
                        inventory.create_metadata_credential(installer)

                self.assertEqual(revoked_accessors, [auth['accessor']])
                self.assertEqual(calls[-1], ('policy', 'delete', inventory.METADATA_POLICY_NAME))
                app_req.assert_not_called()
                installer.secret.assert_not_called()
                raw_journal = journal_path.read_text()
                self.assertNotIn(secret_value, raw_journal)
                state = json.loads(raw_journal)
                self.assertEqual(state['phase'], 'RevokedAndPolicyRemoved')
                self.assertEqual(state['accessor'], auth['accessor'])
                self.assertEqual(state['revocationPhase'], 'Acknowledged')
                self.assertTrue(state['scopePolicyRemoved'])

    def test_partial_response_with_accessor_preserves_cleanup_pending_when_revoke_accessor_fails(self):
        calls = []

        def bao(*args, data=None, **kwargs):
            calls.append(args)
            if args == ('policy', 'list', '-format=json'):
                return SimpleNamespace(stdout=b'[]')
            if args[:3] == ('write', '-format=json', 'auth/token/create-orphan'):
                return SimpleNamespace(stdout=json.dumps({'auth': {'accessor': 'stuck-accessor'}}).encode())
            if args[:2] == ('write', 'auth/token/revoke-accessor'):
                raise RuntimeError('revoke-accessor-timeout')
            return SimpleNamespace(stdout=b'')

        installer = SimpleNamespace(evidence=self.directory, bao=bao, secret=Mock())
        with patch.object(inventory, 'kube', return_value=SimpleNamespace(stdout=b'')):
            with self.assertRaisesRegex(RuntimeError, 'revoke-accessor-timeout'):
                inventory.create_metadata_credential(installer)

        self.assertEqual(calls[-1], ('policy', 'delete', inventory.METADATA_POLICY_NAME))
        state = self._read_journal()
        self.assertEqual(state['phase'], 'CleanupPending')
        self.assertEqual(state['accessor'], 'stuck-accessor')
        self.assertEqual(state['revocationPhase'], 'Started')
        self.assertTrue(state['scopePolicyRemoved'])

        # Re-entry must fail closed without touching OpenBao or Kubernetes.
        retry_installer = SimpleNamespace(evidence=self.directory, bao=Mock(), secret=Mock())
        with patch.object(inventory, 'kube') as kube:
            with self.assertRaisesRegex(RuntimeError, 'metadata-credential-issuance-recovery-required-no-repeat'):
                inventory.create_metadata_credential(retry_installer)
        retry_installer.bao.assert_not_called()
        kube.assert_not_called()

    def test_partial_response_with_client_token_but_missing_accessor_revokes_self_and_wipes_token(self):
        for revoke_fails in (False, True):
            with self.subTest(revoke_fails=revoke_fails), TemporaryDirectory() as temp:
                evidence = Path(temp)
                journal_path = evidence / inventory.METADATA_JOURNAL_FILENAME
                captured_tokens = []

                def bao(*args, data=None, **kwargs):
                    if args == ('policy', 'list', '-format=json'):
                        return SimpleNamespace(stdout=b'[]')
                    if args[:3] == ('write', '-format=json', 'auth/token/create-orphan'):
                        return SimpleNamespace(
                            stdout=json.dumps({
                                'auth': {'client_token': 'orphan-no-accessor-secret', 'lease_duration': 86400}
                            }).encode()
                        )
                    return SimpleNamespace(stdout=b'')

                def fake_revoke(token, *args):
                    captured_tokens.append((token, bytes(token)))
                    if revoke_fails:
                        raise RuntimeError('revoke-self-failed')
                    return SimpleNamespace(stdout=b'')

                installer = SimpleNamespace(evidence=evidence, bao=bao, secret=Mock())
                with patch.object(inventory, 'kube', return_value=SimpleNamespace(stdout=b'')), \
                        patch.object(inventory, 'application_request', side_effect=fake_revoke):
                    expected_err = 'revoke-self-failed' if revoke_fails else 'metadata-credential-issuance-response-malformed'
                    with self.assertRaisesRegex(RuntimeError, expected_err):
                        inventory.create_metadata_credential(installer)

                self.assertEqual(len(captured_tokens), 1)
                token_buf, snapshot_bytes = captured_tokens[0]
                self.assertEqual(snapshot_bytes, b'orphan-no-accessor-secret')
                self.assertTrue(all(byte == 0 for byte in token_buf))
                installer.secret.assert_not_called()

                raw_journal = journal_path.read_text()
                self.assertNotIn('orphan-no-accessor-secret', raw_journal)
                state = json.loads(raw_journal)
                self.assertIsNone(state['accessor'])
                self.assertTrue(state['scopePolicyRemoved'])
                if revoke_fails:
                    self.assertEqual(state['phase'], 'IssuanceUnknown')
                else:
                    self.assertEqual(state['phase'], 'RevokedAndPolicyRemoved')
                    self.assertEqual(state['revocationPhase'], 'Acknowledged')

    def test_issued_journal_write_failure_revokes_without_touching_secret_and_keeps_pre_issuance_record(self):
        real_durable_write = inventory.durable_write
        write_count = {'n': 0}

        def failing_second_write(path, value, create_only=False):
            write_count['n'] += 1
            if write_count['n'] == 1:
                return real_durable_write(path, value, create_only=create_only)
            raise OSError('evidence-fs-readonly')

        calls = []

        def bao(*args, **kwargs):
            calls.append(args)
            if args == ('policy', 'list', '-format=json'):
                return SimpleNamespace(stdout=b'[]')
            if args[:3] == ('write', '-format=json', 'auth/token/create-orphan'):
                return SimpleNamespace(
                    stdout=json.dumps({
                        'auth': {'client_token': 'offline-issued-token', 'accessor': 'acc-disk-fail', 'lease_duration': 86400}
                    }).encode()
                )
            return SimpleNamespace(stdout=b'')

        captured_tokens = []

        def fake_revoke(token, *args):
            captured_tokens.append(token)
            return SimpleNamespace(stdout=b'')

        installer = SimpleNamespace(evidence=self.directory, bao=bao, secret=Mock())
        with patch.object(inventory, 'kube', return_value=SimpleNamespace(stdout=b'')), \
                patch.object(inventory, 'durable_write', side_effect=failing_second_write), \
                patch.object(inventory, 'application_request', side_effect=fake_revoke), \
                patch.object(inventory, 'delete_matching_credential_secret') as delete_secret:
            with self.assertRaisesRegex(OSError, 'evidence-fs-readonly'):
                inventory.create_metadata_credential(installer)

        self.assertEqual(len(captured_tokens), 1)
        self.assertTrue(all(byte == 0 for byte in captured_tokens[0]))
        installer.secret.assert_not_called()
        delete_secret.assert_not_called()
        self.assertEqual(calls[-1], ('policy', 'delete', inventory.METADATA_POLICY_NAME))
        # Durable pre-issuance IssuanceStarted record survived intact on disk.
        survived = self._read_journal()
        self.assertEqual(survived['phase'], 'IssuanceStarted')
        self.assertNotIn('offline-issued-token', self.journal_path.read_text())

    def test_stored_journal_write_failure_deletes_secret_with_pinned_identity(self):
        real_durable_write = inventory.durable_write
        write_count = {'n': 0}

        def fail_on_stored(path, value, create_only=False):
            write_count['n'] += 1
            if value.get('phase') == 'Stored':
                raise OSError('stored-write-failed')
            return real_durable_write(path, value, create_only=create_only)

        def bao(*args, **kwargs):
            if args == ('policy', 'list', '-format=json'):
                return SimpleNamespace(stdout=b'[]')
            if args[:3] == ('write', '-format=json', 'auth/token/create-orphan'):
                return SimpleNamespace(
                    stdout=json.dumps({
                        'auth': {'client_token': 'offline-stored-fail-token', 'accessor': 'acc-stored-fail', 'lease_duration': 86400}
                    }).encode()
                )
            return SimpleNamespace(stdout=b'')

        deleted = []
        installer = SimpleNamespace(
            evidence=self.directory,
            bao=bao,
            secret=Mock(return_value={'uid': 'created-uid-9', 'resourceVersion': '99'}),
        )
        with patch.object(inventory, 'kube', return_value=SimpleNamespace(stdout=b'')), \
                patch.object(inventory, 'durable_write', side_effect=fail_on_stored), \
                patch.object(inventory, 'application_request') as revoke, \
                patch.object(
                    inventory,
                    'delete_matching_credential_secret',
                    side_effect=lambda name, token, *, identity=None: deleted.append((name, bytes(token), identity)),
                ):
            with self.assertRaisesRegex(OSError, 'stored-write-failed'):
                inventory.create_metadata_credential(installer)

        revoke.assert_called_once()
        self.assertEqual(
            deleted,
            [(inventory.METADATA_SECRET_NAME, b'offline-stored-fail-token', {'uid': 'created-uid-9', 'resourceVersion': '99'})],
        )
        state = self._read_journal()
        self.assertEqual(state['phase'], 'RevokedAndPolicyRemoved')
        self.assertEqual(state['secretRemovalPhase'], 'Acknowledged')
        self.assertNotIn('offline-stored-fail-token', self.journal_path.read_text())

    def test_unresolved_or_corrupt_prior_journal_refuses_reentry_without_mutations(self):
        unresolved_journals = [
            {'phase': 'IssuanceStarted', 'issuanceId': 'id-1'},
            {'phase': 'IssuanceUnknown', 'issuanceId': 'id-2', 'accessor': None},
            {'phase': 'Issued', 'issuanceId': 'id-3', 'accessor': 'acc-3'},
            {'phase': 'CleanupPending', 'issuanceId': 'id-4', 'accessor': 'acc-4'},
            {'phase': 'Stored', 'issuanceId': 'id-5', 'accessor': 'acc-5'},
            {'phase': 'Revoked', 'issuanceId': 'id-6', 'accessor': 'acc-6', 'scopePolicyRemoved': False},
            {'phase': 'RevokedAndPolicyRemoved', 'scopePolicyRemoved': False},
            {'phase': 'RevokedAndPolicyRemoved', 'revocationPhase': 'Started'},
            {'phase': 'RevokedAndPolicyRemoved', 'secretCreationPhase': 'Created'},
        ]
        for prior in unresolved_journals:
            with self.subTest(prior=prior), TemporaryDirectory() as temp:
                evidence = Path(temp)
                path = evidence / inventory.METADATA_JOURNAL_FILENAME
                durable_write(path, prior)
                original_bytes = path.read_bytes()
                installer = SimpleNamespace(evidence=evidence, bao=Mock(), secret=Mock())
                with patch.object(inventory, 'kube') as kube:
                    with self.assertRaisesRegex(RuntimeError, 'metadata-credential-issuance-recovery-required-no-repeat'):
                        inventory.create_metadata_credential(installer)
                installer.bao.assert_not_called()
                installer.secret.assert_not_called()
                kube.assert_not_called()
                self.assertEqual(path.read_bytes(), original_bytes)

        # Corrupt JSON, invalid UTF-8, non-dict JSON, oversized file.
        bad_payloads = [
            (b'{truncated', 'metadata-credential-journal-malformed'),
            (b'\xff\xfe', 'metadata-credential-journal-malformed'),
            (b'[]', 'metadata-credential-journal-malformed'),
            (b' ' * (inventory.MAX_JOURNAL_BYTES + 1), 'metadata-credential-journal-too-large'),
        ]
        for raw, expected in bad_payloads:
            with self.subTest(expected=expected, size=len(raw)), TemporaryDirectory() as temp:
                evidence = Path(temp)
                path = evidence / inventory.METADATA_JOURNAL_FILENAME
                path.write_bytes(raw)
                installer = SimpleNamespace(evidence=evidence, bao=Mock(), secret=Mock())
                with patch.object(inventory, 'kube') as kube:
                    with self.assertRaisesRegex(RuntimeError, expected):
                        inventory.create_metadata_credential(installer)
                installer.bao.assert_not_called()
                kube.assert_not_called()

        # Symlink (valid + dangling), directory, FIFO, lock symlink, held lock.
        with TemporaryDirectory() as temp:
            evidence = Path(temp)
            target = evidence / 'outside.json'
            target.write_text('{"phase":"RevokedAndPolicyRemoved"}')
            (evidence / inventory.METADATA_JOURNAL_FILENAME).symlink_to(target)
            with self.assertRaisesRegex(RuntimeError, 'metadata-credential-journal-symlink-refused'):
                inventory.create_metadata_credential(SimpleNamespace(evidence=evidence, bao=Mock(), secret=Mock()))

        with TemporaryDirectory() as temp:
            evidence = Path(temp)
            (evidence / inventory.METADATA_JOURNAL_FILENAME).symlink_to(evidence / 'does-not-exist.json')
            with self.assertRaisesRegex(RuntimeError, 'metadata-credential-journal-symlink-refused'):
                inventory.create_metadata_credential(SimpleNamespace(evidence=evidence, bao=Mock(), secret=Mock()))

        with TemporaryDirectory() as temp:
            evidence = Path(temp)
            (evidence / inventory.METADATA_JOURNAL_FILENAME).mkdir()
            with self.assertRaisesRegex(RuntimeError, 'metadata-credential-journal-not-regular-file'):
                inventory.create_metadata_credential(SimpleNamespace(evidence=evidence, bao=Mock(), secret=Mock()))

        with TemporaryDirectory() as temp:
            evidence = Path(temp)
            os.mkfifo(evidence / inventory.METADATA_JOURNAL_FILENAME)
            with self.assertRaisesRegex(RuntimeError, 'metadata-credential-journal-not-regular-file'):
                inventory.create_metadata_credential(SimpleNamespace(evidence=evidence, bao=Mock(), secret=Mock()))

        with TemporaryDirectory() as temp:
            evidence = Path(temp)
            (evidence / inventory.METADATA_LOCK_FILENAME).symlink_to(evidence / 'lock-target')
            with self.assertRaisesRegex(RuntimeError, 'metadata-credential-lock-symlink-refused'):
                inventory.create_metadata_credential(SimpleNamespace(evidence=evidence, bao=Mock(), secret=Mock()))

        with TemporaryDirectory() as temp:
            evidence = Path(temp)
            lock_path = evidence / inventory.METADATA_LOCK_FILENAME
            with journal_lock(lock_path):
                with self.assertRaises(BlockingIOError):
                    inventory.create_metadata_credential(SimpleNamespace(evidence=evidence, bao=Mock(), secret=Mock()))

    def test_reconcile_finds_and_revokes_lost_response_orphan_and_unblocks_fresh_issuance(self):
        # Step 1: First issuance loses create-orphan response, leaving an orphaned token on OpenBao.
        policies = set()
        tokens_on_server = {
            'operator-acc': {'accessor': 'operator-acc', 'orphan': True, 'display_name': 'token-root', 'meta': None},
            'other-orphan': {
                'accessor': 'other-orphan',
                'orphan': True,
                'display_name': 'token-ext-secrets-1-inventory-metadata-unrelated',
                'meta': {'issuance_id': 'unrelated', 'policy': inventory.METADATA_POLICY_NAME},
            },
        }
        revoked = []
        fail_first_create = {'armed': True}

        def bao(*args, data=None, **kwargs):
            if args == ('policy', 'list', '-format=json'):
                return SimpleNamespace(stdout=json.dumps(sorted(policies)).encode())
            if args[:2] == ('policy', 'write'):
                policies.add(args[2])
                return SimpleNamespace(stdout=b'')
            if args[:2] == ('policy', 'delete'):
                policies.discard(args[2])
                return SimpleNamespace(stdout=b'')
            if args[:3] == ('write', '-format=json', 'auth/token/create-orphan'):
                body = json.loads(data.decode())
                if fail_first_create['armed']:
                    fail_first_create['armed'] = False
                    # Server actually minted the orphan token with OpenBao's 'token-' prefix,
                    # then the response was lost in transit.
                    tokens_on_server['leaked-orphan-acc'] = {
                        'accessor': 'leaked-orphan-acc',
                        'orphan': True,
                        'display_name': 'token-' + body['display_name'],
                        'meta': body['meta'],
                    }
                    raise RuntimeError('lost-response-after-server-create')
                tokens_on_server['fresh-acc-2'] = {
                    'accessor': 'fresh-acc-2',
                    'orphan': True,
                    'display_name': 'token-' + body['display_name'],
                    'meta': body['meta'],
                }
                return SimpleNamespace(
                    stdout=json.dumps({
                        'auth': {
                            'client_token': 'offline-second-attempt-token',
                            'accessor': 'fresh-acc-2',
                            'lease_duration': 86400,
                        }
                    }).encode()
                )
            if args == ('list', '-format=json', 'auth/token/accessors'):
                return SimpleNamespace(stdout=json.dumps(sorted(tokens_on_server)).encode())
            if args[:3] == ('write', '-format=json', 'auth/token/lookup-accessor'):
                acc = json.loads(data.decode())['accessor']
                return SimpleNamespace(stdout=json.dumps({'data': tokens_on_server[acc]}).encode())
            if args[:2] == ('write', 'auth/token/revoke-accessor'):
                acc = json.loads(data.decode())['accessor']
                revoked.append(acc)
                tokens_on_server.pop(acc, None)
                return SimpleNamespace(stdout=b'')
            raise AssertionError(f'unexpected bao call: {args}')

        installer = SimpleNamespace(
            evidence=self.directory,
            bao=bao,
            secret=Mock(return_value={'uid': 'uid-2', 'resourceVersion': '2'}),
        )
        with patch.object(inventory, 'kube', return_value=SimpleNamespace(stdout=b'')):
            with self.assertRaisesRegex(RuntimeError, 'lost-response-after-server-create'):
                inventory.create_metadata_credential(installer)

        first_state = self._read_journal()
        self.assertEqual(first_state['phase'], 'IssuanceUnknown')
        self.assertIsNone(first_state['accessor'])
        first_issuance_id = first_state['issuanceId']

        # Step 2: Blind retry refuses without creating a second token.
        with patch.object(inventory, 'kube', return_value=SimpleNamespace(stdout=b'')):
            with self.assertRaisesRegex(RuntimeError, 'metadata-credential-issuance-recovery-required-no-repeat'):
                inventory.create_metadata_credential(installer)
        self.assertNotIn('fresh-acc-2', tokens_on_server)

        # Step 3: Explicit reconciliation locates and revokes only the exact orphaned token.
        reconciled = inventory.reconcile_pending_metadata_credential(installer)
        self.assertEqual(revoked, ['leaked-orphan-acc'])
        self.assertNotIn('leaked-orphan-acc', tokens_on_server)
        self.assertIn('other-orphan', tokens_on_server)
        self.assertEqual(reconciled['phase'], 'RevokedAndPolicyRemoved')
        self.assertEqual(reconciled['accessor'], 'leaked-orphan-acc')
        self.assertTrue(reconciled['orphanedTokenFound'])
        self.assertEqual(reconciled['revocationPhase'], 'Acknowledged')
        self.assertTrue(reconciled['scopePolicyRemoved'])

        # Step 4: Fresh issuance now archives the reconciled journal and succeeds with a new identity.
        with patch.object(inventory, 'kube', return_value=SimpleNamespace(stdout=b'')):
            token, accessor, duration, _policy = inventory.create_metadata_credential(installer)
        self.assertEqual(bytes(token), b'offline-second-attempt-token')
        self.assertEqual(accessor, 'fresh-acc-2')
        self.assertEqual(duration, 86400)
        second_state = self._read_journal()
        self.assertEqual(second_state['phase'], 'Stored')
        self.assertNotEqual(second_state['issuanceId'], first_issuance_id)
        archived = list(self.directory.glob('metadata-credential-provisioning-prior-*.json'))
        self.assertEqual(len(archived), 1)
        self.assertEqual(json.loads(archived[0].read_text())['issuanceId'], first_issuance_id)

    def test_reconcile_handles_absent_orphan_and_refuses_ambiguous_or_unsafe_states(self):
        # Absent orphan on server still reconciles cleanly and deletes lingering policy.
        durable_write(self.journal_path, {
            'phase': 'IssuanceUnknown',
            'issuanceId': 'id-absent',
            'displayName': 'ext-secrets-1-inventory-metadata-id-absent',
            'policy': inventory.METADATA_POLICY_NAME,
            'accessor': None,
            'secretCreationPhase': 'NotStarted',
            'revocationPhase': 'NotStarted',
            'scopePolicyRemoved': False,
        })
        deleted_policies = []

        def bao_absent(*args, data=None, **kwargs):
            if args == ('list', '-format=json', 'auth/token/accessors'):
                return SimpleNamespace(stdout=b'[]')
            if args == ('policy', 'list', '-format=json'):
                return SimpleNamespace(stdout=json.dumps([inventory.METADATA_POLICY_NAME]).encode())
            if args == ('policy', 'delete', inventory.METADATA_POLICY_NAME):
                deleted_policies.append(args[2])
                return SimpleNamespace(stdout=b'')
            raise AssertionError(f'unexpected bao call: {args}')

        result = inventory.reconcile_pending_metadata_credential(SimpleNamespace(evidence=self.directory, bao=bao_absent))
        self.assertEqual(result['phase'], 'RevokedAndPolicyRemoved')
        self.assertFalse(result['orphanedTokenFound'])
        self.assertEqual(deleted_policies, [inventory.METADATA_POLICY_NAME])

        # Ambiguous matches fail closed without revoking either token.
        with TemporaryDirectory() as temp:
            evidence = Path(temp)
            durable_write(evidence / inventory.METADATA_JOURNAL_FILENAME, {
                'phase': 'IssuanceUnknown',
                'issuanceId': 'id-dup',
                'displayName': 'ext-secrets-1-inventory-metadata-id-dup',
                'policy': inventory.METADATA_POLICY_NAME,
                'accessor': None,
                'secretCreationPhase': 'NotStarted',
                'revocationPhase': 'NotStarted',
                'scopePolicyRemoved': True,
            })

            def bao_ambiguous(*args, data=None, **kwargs):
                if args == ('list', '-format=json', 'auth/token/accessors'):
                    return SimpleNamespace(stdout=b'["dup-1","dup-2"]')
                if args[:3] == ('write', '-format=json', 'auth/token/lookup-accessor'):
                    acc = json.loads(data.decode())['accessor']
                    return SimpleNamespace(stdout=json.dumps({
                        'data': {
                            'accessor': acc,
                            'orphan': True,
                            'display_name': 'token-ext-secrets-1-inventory-metadata-id-dup',
                            'meta': {'issuance_id': 'id-dup', 'policy': inventory.METADATA_POLICY_NAME},
                        }
                    }).encode())
                raise AssertionError(f'must not revoke on ambiguity: {args}')

            with self.assertRaisesRegex(RuntimeError, 'metadata-credential-reconciliation-ambiguous-match'):
                inventory.reconcile_pending_metadata_credential(SimpleNamespace(evidence=evidence, bao=bao_ambiguous))

        # Unsupported phase (Stored) and uncleaned Secret fail closed.
        for state, expected in [
            ({'phase': 'Stored', 'issuanceId': 'x', 'displayName': 'd', 'policy': 'p'}, 'unsupported-phase'),
            ({'phase': 'Revoked', 'issuanceId': 'x', 'displayName': 'd', 'policy': 'p', 'secretCreationPhase': 'Started'}, 'secret-reconciliation-required'),
        ]:
            with self.subTest(expected=expected), TemporaryDirectory() as temp:
                evidence = Path(temp)
                durable_write(evidence / inventory.METADATA_JOURNAL_FILENAME, state)
                with self.assertRaisesRegex(RuntimeError, expected):
                    inventory.reconcile_pending_metadata_credential(SimpleNamespace(evidence=evidence, bao=Mock()))


if __name__ == '__main__':
    unittest.main()
