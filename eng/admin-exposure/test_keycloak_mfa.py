"""Synthetic exports and local files only. No Docker or external service required."""
import json
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

import mfa_scenario as scenario


class RecoveryWatcherTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / 'events.json'
        self.outbox = self.root / 'outbox'
        self.outbox.mkdir(mode=0o700)
        self.data = {
            'realm': 'master', 'realmId': 'realm', 'recoveryClientUuid': 'internal',
            'events': [{'id': 'first', 'time': 100, 'realmId': 'realm', 'type': 'CLIENT_LOGIN',
                        'clientId': 'hexalith-recovery', 'details': {'secret': 'private-marker'}},
                       {'id': 'second', 'time': 100, 'realmId': 'realm', 'type': 'CLIENT_LOGIN_ERROR',
                        'clientId': 'hexalith-recovery'}],
            'adminEvents': [{'id': 'third', 'time': 101, 'realmId': 'realm', 'operationType': 'UPDATE',
                             'representation': 'private-marker',
                             'authDetails': {'realmId': 'realm', 'clientId': 'internal'}}]
        }

    def invoke(self, *, unseal=False, ok=True, content=None, mode=0o600):
        self.source.write_text(content or json.dumps(self.data))
        self.source.chmod(mode)
        command = ['--unseal'] if unseal else ['--export', self.source]
        process = subprocess.run([sys.executable, '-B', Path(__file__).with_name('recovery_watcher.py'),
                                  *command, self.outbox], capture_output=True, timeout=10)
        self.assertEqual(process.returncode, 0 if ok else 1, process.stderr)
        self.assertEqual(process.stdout, b'')
        self.assertIn(process.stderr, [b'', 'HOLD · check private event export and alert outbox\n'.encode()])

    def test_overlap_restart_and_unseal(self):
        self.invoke()
        self.invoke()
        self.invoke(unseal=True)
        kinds = []
        for path in self.outbox.iterdir():
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            self.assertNotIn('private-marker', path.read_text())
            actual = json.loads(path.read_text())
            self.assertEqual(set(actual), {'clientId', 'type', 'eventTimeMs', 'receivedTimeMs', 'reference'})
            self.assertEqual(actual['clientId'], 'hexalith-recovery')
            self.assertEqual(path.stem, actual['reference'])
            kinds.append(actual['type'])
        self.assertCountEqual(kinds, ['CLIENT_LOGIN', 'CLIENT_LOGIN_ERROR', 'ADMIN_EVENT', 'CUSTODY_UNSEAL'])

    def test_only_exact_master_actor(self):
        self.data['events'][0]['clientId'] += '-other'
        self.data['events'][1]['type'] = 'LOGIN'
        actor = self.data['adminEvents'][0]['authDetails']
        actor['realmId'] = 'another-realm'
        self.invoke()
        self.assertFalse(list(self.outbox.iterdir()))
        actor.update(realmId='realm', clientId='hexalith-recovery')
        self.invoke()
        self.assertEqual(len(list(self.outbox.iterdir())), 1)

    def test_refuse_malformed_event_or_insecure_files(self):
        self.invoke(content='{"realm": "private-marker", "realm": "master"}', ok=False)
        self.invoke(mode=0o644, ok=False)
        self.outbox.chmod(0o755)
        self.invoke(ok=False)
        self.outbox.chmod(0o700)
        for key, value in [('time', True), ('time', 1.2), ('time', '1'), ('id', ''), ('realmId', 'foreign')]:
            with self.subTest(key=key):
                event = self.data['events'][0]
                before = event[key]
                event[key] = value
                self.invoke(ok=False)
                event[key] = before
        self.assertFalse(list(self.outbox.iterdir()))

    def test_existing_receipt_cannot_be_redirected(self):
        self.invoke()
        path = next(self.outbox.iterdir())
        path.unlink()
        path.symlink_to(self.root / 'elsewhere')
        self.invoke(ok=False)
        self.assertFalse(path.exists())


class RehearsalTests(unittest.TestCase):
    def test_exact_flow_and_no_conditional_alternative(self):
        def step(level, name, requirement):
            return dict(level=level, providerId=name, displayName=name, requirement=requirement)

        browser = [step(0, 'auth-cookie', 'ALTERNATIVE'), step(0, 'auth-spnego', 'DISABLED'),
                   step(0, 'identity-provider-redirector', 'DISABLED'),
                   dict(level=0, displayName='browser-admin-webauthn forms', requirement='ALTERNATIVE'),
                   step(1, 'auth-username-password-form', 'REQUIRED'),
                   step(1, 'webauthn-authenticator', 'REQUIRED'), step(1, 'auth-otp-form', 'DISABLED')]
        direct = [step(0, 'deny-access-authenticator', 'REQUIRED')]
        scenario.verify_flows(browser, direct)
        for index, key, value in [(2, 'requirement', 'ALTERNATIVE'), (4, 'requirement', 'DISABLED'),
                                  (5, 'level', 2), (5, 'requirement', 'CONDITIONAL'),
                                  (6, 'requirement', 'ALTERNATIVE')]:
            changed = browser.copy()
            changed[index] = {**browser[index], key: value}
            with self.assertRaises(ValueError):
                scenario.verify_flows(changed, direct)
        with self.assertRaises(ValueError):
            scenario.verify_flows(browser + [step(1, 'conditional-user-configured', 'REQUIRED')], direct)
        with self.assertRaises(ValueError):
            scenario.verify_flows(browser, [])

    def setUp(self):
        details = dict(auth_type='code', auth_method='openid-connect', credential_type='webauthn',
                       web_authn_authenticator_user_verification_checked='true', public_key_credential_id='key',
                       code_id='code', redirect_uri='https://admin.lan.test/admin/master/console/')
        self.login = dict(type='LOGIN', userId='subject', sessionId='session', realmId='realm', time=101,
                          ipAddress='fixture', clientId='security-admin-console', details=details)
        self.exchange = dict(self.login, type='CODE_TO_TOKEN', time=102, details=dict(code_id='code', token_id='issued'))
        self.actor = dict(realmId='realm', userId='subject', clientId='internal', sessionId='session')
        self.read = dict(time=104, realmId='realm', authDetails=self.actor, operationType='READ',
                         resourceType='REALM', resourcePath='master')
        self.events = [self.login, self.exchange]
        self.admin = []
        self.result = dict(session='session', user='subject', uv=True, amr=['pwd', 'webauthn'],
                           idAmr=['webauthn', 'pwd'], tokenId='issued', expiresMs=150, reads=[
                               dict(node=i, served=i, startMs=103+i*3, endMs=105+i*3, status=200, tokenMatch=True,
                                    method='GET', path='/admin/realms/master', realm='master', realmId='realm',
                                    browserFlow=scenario.BROWSER, directGrantFlow=scenario.DENY)
                               for i in range(2)])
        self.binding = dict(realm='realm', client='internal', user='subject', readyMs=100,
                            policySha256='a'*64, run='run', routes=['route0','route1'])

    def correlate(self):
        return scenario.audit_login(self.events, self.admin, self.binding, self.result, 'key', 110)

    def test_receipt_without_native_read_or_update(self):
        result = self.correlate()
        pair = result['recordD']
        self.assertFalse(pair['nativeReadObserved'])
        self.assertEqual(pair['method'], 'session-bound-get-v1')
        self.assertEqual([r['replica'] for r in pair['reads']], [0, 1])
        self.assertEqual(len(pair['readsSha256']), 64)
        self.assertNotIn('"issued"', json.dumps(result))
        self.assertNotIn('"session"', json.dumps(result))
        self.exchange['details'].pop('token_id')
        self.correlate()

    def test_reject_ambiguous_or_incomplete_events(self):
        for event in (self.login, self.exchange):
            for change in ({}, dict(clientId='other'), dict(realmId='other'), dict(sessionId='other')):
                self.events.append(dict(event, **change))
                with self.assertRaises(ValueError):
                    self.correlate()
                self.events.pop()
        self.events.pop()
        with self.assertRaises(ValueError):
            self.correlate()

    def test_native_read_must_agree_and_update_cannot_replace_pair(self):
        self.admin = [self.read]
        self.assertTrue(self.correlate()['recordD']['nativeReadObserved'])
        for change in (dict(time=109), dict(authDetails={}), dict(error='denied'), dict(resourcePath='other'),
                       *(dict(authDetails=dict(self.actor, **{key: 'wrong'})) for key in self.actor)):
            self.admin = [dict(self.read, **change)]
            with self.assertRaises(ValueError):
                self.correlate()
        self.admin = [dict(self.read, operationType='UPDATE')]
        self.result['reads'].clear()
        with self.assertRaises(ValueError):
            self.correlate()

    def test_invalid_event_claim_and_read_fields(self):
        for obj, changes in [
                (self.login, dict(time=100, clientId='internal', realmId='other', error='denied', userId='other')),
                (self.exchange, dict(sessionId='other', time=104, userId='other', clientId='other', realmId='other')),
                (self.exchange['details'], dict(code_id='wrong', token_id='different')),
                (self.login['details'], dict(web_authn_authenticator_user_verification_checked=True,
                                             credential_type='otp', public_key_credential_id='unknown', redirect_uri='wrong')),
                (self.result, dict(amr=['pwd'], idAmr=['pwd'], expiresMs=108, uv=False, user='other')),
                (self.result['reads'][1], dict(node=0, served=0, startMs=109, endMs=111, tokenMatch=1,
                                              method='PUT', path='/other', status=302, realm='other', realmId='wrong',
                                              browserFlow='browser', directGrantFlow='direct grant'))]:
            for key, value in changes.items():
                with self.subTest(key=key):
                    original = obj.copy()
                    obj[key] = value
                    with self.assertRaises(ValueError):
                        self.correlate()
                    obj.clear()
                    obj.update(original)

    def test_limit_is_not_a_complete_export(self):
        class Export:
            def call(self, path):
                return [{}] * 500 if path.startswith('/admin-events') else []

        with self.assertRaises(ValueError):
            scenario.events(Export())

    def test_fresh_binding_excludes_earlier_switch(self):
        binding = dict(browserFlow=scenario.BROWSER, directGrantFlow=scenario.DENY)
        change = dict(time=101, realmId='realm', authDetails=self.actor, operationType='UPDATE',
                      resourceType='REALM', representation=json.dumps(binding))
        disabled = dict(change, resourceType='CLIENT', resourcePath='clients/cli',
                        representation='{"directAccessGrantsEnabled":false}')
        events = [change, disabled, dict(disabled, time=199), dict(change, time=200)]

        def verify():
            return scenario.binding_events(events, 'realm', 'internal', 'cli', binding, 198, 'run')

        binding_proof = verify()
        self.assertEqual(binding_proof['boundMs'], 200)
        self.assertEqual(binding_proof['bindingDigest'], scenario.digest(scenario.canonical(binding_proof['changes'])))
        self.assertEqual(binding_proof['changes'], scenario.native_evidence('run', [], events[2:][::-1])['admin'])
        for replacement in [dict(change, time=201, error='failed'), dict(change, time=101),
                            dict(change, time=201, authDetails=dict(self.actor, clientId='other'))]:
            events[-1] = replacement
            with self.assertRaises(ValueError):
                verify()

    def test_digests_and_distinct_sign_ins_gate_cleanup(self):
        primary = self.correlate()
        with self.assertRaises(ValueError):
            scenario.verify_pair([primary, primary], self.binding)
        self.login['sessionId'] = self.exchange['sessionId'] = self.result['session'] = 'new'
        self.login['details']['public_key_credential_id'] = 'backup'
        self.exchange['details']['code_id'] = self.login['details']['code_id'] = 'new-code'
        backup = scenario.audit_login(self.events, self.admin, self.binding, self.result, 'backup', 110)
        scenario.verify_pair([primary, backup], self.binding)
        backup['recordD']['reads'][0]['status'] = 401
        with self.assertRaises(ValueError):
            scenario.verify_pair([primary, backup], self.binding)

    def test_require_complete_post_removal_proof_and_fresh_session(self):
        def proof(key, session, offset):
            self.login['sessionId'] = self.exchange['sessionId'] = self.result['session'] = session
            self.login['details']['public_key_credential_id'] = key
            self.exchange['details']['code_id'] = self.login['details']['code_id'] = 'code-' + session
            self.login['time'], self.exchange['time'] = 101 + offset, 102 + offset
            for i, read in enumerate(self.result['reads']):
                read.update(startMs=103 + offset + i*3, endMs=105 + offset + i*3)
            return scenario.audit_login(self.events, self.admin, self.binding, self.result, key, 110 + offset)

        primary, backup, repeat = proof('key', 'first', 0), proof('backup', 'second', 10), proof('key', 'third', 20)
        report = dict(self.binding, signIns=[primary, backup], postRemoval=repeat,
                      revocation=dict(completedMs=120, remainingSessions=0, remainingOtp=0))
        scenario.verify_complete(report)
        for replacement in [None, primary, proof('key', 'first', 20), proof('backup', 'third', 20)]:
            with self.assertRaises(ValueError):
                scenario.verify_complete(dict(report, postRemoval=replacement))
        repeat['recordD']['reads'].pop()
        with self.assertRaises(ValueError):
            scenario.verify_complete(report)

    def test_require_the_actual_baseline_session_before_cleanup(self):
        scenario.confirm_profile('A', [{'id': 'A'}, {'id': 'B'}])
        with self.assertRaises(ValueError):
            scenario.confirm_profile('A', [{'id': 'B'}])

    def test_retain_reviewable_native_projections_only(self):
        self.read['representation'] = 'private-marker'
        self.login['details']['secret'] = 'private-marker'
        evidence = scenario.native_evidence('run', self.events, [self.read])
        self.assertEqual(evidence['userCount'], 2)
        self.assertEqual(evidence['adminCount'], 1)
        self.assertEqual(evidence['users'][0]['codeRef'], evidence['users'][1]['codeRef'])
        self.assertEqual(evidence['users'][0]['sessionRef'], evidence['admin'][0]['sessionRef'])
        for marker in ('private-marker', '"session"', '"subject"', '"issued"'):
            self.assertNotIn(marker, json.dumps(evidence))

    def test_missing_read_never_closes_profile_or_mutates_credentials(self):
        class NoAccess:
            def __getattr__(self, _name):
                raise AssertionError('unexpected cleanup request')

        with self.assertRaises(ValueError):
            scenario.cleanup_credentials(dict(signIns=[self.correlate()]), NoAccess(), '/fixture', [], 'A',
                                         lambda: self.fail('unexpected profile close'))
