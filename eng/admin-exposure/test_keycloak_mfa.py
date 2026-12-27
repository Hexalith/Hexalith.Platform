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

    def test_correlation_requires_enrolled_key_exchange_and_actor(self):
        details = dict(auth_type='code', auth_method='openid-connect', credential_type='webauthn',
                       web_authn_authenticator_user_verification_checked='true', public_key_credential_id='key',
                       code_id='code', redirect_uri='https://admin.lan.test/admin/master/console/')
        login = dict(type='LOGIN', userId='subject', sessionId='session', realmId='realm', time=101,
                     ipAddress='fixture', clientId='security-admin-console', details=details)
        exchange = dict(login, type='CODE_TO_TOKEN', time=102, details=dict(code_id='code'))
        actor = dict(realmId='realm', userId='subject', clientId='internal')
        update = dict(time=103, realmId='realm', authDetails=actor, operationType='UPDATE', resourceType='REALM',
                      representation='{"browserFlow":"browser-admin-webauthn"}')

        extra = []

        def correlate():
            return scenario.audit_login([login, exchange], [update, *extra], 'subject', 'session', 'realm',
                                        'internal', 100, {'key'}, [102, 103])

        self.assertFalse(correlate()['readEvent'])
        read = dict(update, operationType='READ', resourcePath='master', authDetails=dict(actor, sessionId='session'))
        for change in (dict(time=104), dict(authDetails=actor), dict(error='denied'),
                       dict(resourcePath='other'), dict(authDetails=dict(actor, sessionId='other'))):
            extra[:] = [{**read, **change}]
            self.assertFalse(correlate()['readEvent'])
        extra[:] = [read]
        self.assertTrue(correlate()['readEvent'])
        self.assertEqual(len(correlate()['readsSha256']), 64)
        extra.clear()
        for record, key, value in [(login, 'time', 100), (exchange, 'sessionId', 'other'),
                                   (exchange['details'], 'code_id', 'other'), (details, 'public_key_credential_id', 'other'),
                                   (details, 'web_authn_authenticator_user_verification_checked', True),
                                   (actor, 'clientId', 'security-admin-console'), (update, 'time', 99)]:
            before = record[key]
            record[key] = value
            with self.assertRaises(ValueError):
                correlate()
            record[key] = before
