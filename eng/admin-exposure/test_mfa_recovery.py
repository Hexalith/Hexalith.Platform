"""Offline recovery, cutoff, cleanup and evidence failures."""
import unittest
from unittest.mock import Mock, patch

import mfa_recovery as recovery
import mfa_scenario as scenario
from prepare import canonical, digest


class WindowTests(unittest.TestCase):
    def setUp(self):
        self.transport = Mock()
        self.window = recovery.Window(self.transport)
        self.write = dict(method='PUT', path=scenario.MASTER)

    def test_tier_zero_and_containment_matrix(self):
        public = Mock()
        result = recovery.stop_cases(lambda: ['left', 'left'], public)
        self.assertEqual(result['before'], result['after'])
        gates = {'authority', 'staging', 'production', 'expiry'}
        for tier, causes in [(0, gates | {'alert', 'recovery'}),
                             (2, gates | {'recovery unavailable', 'timeout', 'replica disagreement',
                                          'unexpected access', 'drift'})]:
            rows = [r for r in result['simulated'] if r['tier'] == tier]
            self.assertCountEqual([r['cause'] for r in rows], causes)
            for row in rows:
                self.assertEqual(row['writes'], int(tier == 2))
                self.assertEqual(row['disposition'], 'HOLD')
                self.assertTrue(row['publicVerified'] and row['frozen'])
                self.assertEqual(row['owner'], 'Administrator')
                if row['cause'] == 'unexpected access':
                    self.assertEqual(row['withdrawal'], 'private route only, separate approval')
        with self.assertRaises(ValueError):
            recovery.stop_cases(Mock(side_effect=[['A', 'B'], ['A', 'changed']]), public)
        with self.assertRaises(ValueError):
            recovery.stop_cases(lambda: ['A', 'B'], Mock(side_effect=RuntimeError))

    def test_preflight_scope_and_switch_order(self):
        self.window.custody = scenario.MASTER + '/clients/service'
        with self.assertRaisesRegex(recovery.Stop, 'scope'):
            self.window(0, self.write)
        self.window.custody = None
        for field in ('proven', 'alerts', 'uv'):
            setattr(self.window, field, 1)
            with self.assertRaises(recovery.Stop):
                self.window.check(switch=True)
            setattr(self.window, field, True)
        self.window.check(switch=True)
        self.transport.assert_not_called()

    def test_partial_preparation_is_a_change_even_on_lost_reply(self):
        self.window.proven = self.window.alerts = True
        self.transport.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            self.window(0, self.write)
        self.window.authority = False
        with self.assertRaisesRegex(recovery.Stop, 'authority'):
            self.window(0, self.write)
        row = self.window.hold('authority', lambda: None)
        self.assertEqual((row['tier'], row['writes']), (2, 1))
        self.window.authority = True
        with self.assertRaisesRegex(recovery.Stop, 'frozen'):
            self.window(0, self.write)
        self.transport.assert_called_once()

    @patch('mfa_recovery.time.monotonic_ns')
    def test_timeout_is_exclusive_before_next_write_and_at_confirmation(self, clock):
        self.window.proven = self.window.alerts = True
        clock.return_value = 10
        self.window.start()
        clock.return_value += 299_999_000_000
        self.window.check()
        clock.return_value += 1_000_000
        with self.assertRaisesRegex(recovery.Stop, 'timeout'):
            self.window(0, self.write)
        with self.assertRaisesRegex(recovery.Stop, 'timeout'):
            self.window.finish()
        self.transport.assert_not_called()

    def test_real_failure_returns_redacted_hold(self):
        def fail(window, *args):
            window.proven = window.alerts = True
            window(0, self.write)
            raise RuntimeError('private-marker')

        with patch.object(scenario, 'exercise', fail), patch('builtins.print'):
            report = scenario.rehearse(self.transport, None, None, None, [], None, lambda: None)
        self.assertEqual(report['containment']['tier'], 2)
        self.assertEqual(report['gaps'], ['verification failure'])
        self.assertNotIn(b'private-marker', canonical(report))

    def test_all_denials_required_before_closing_a(self):
        report = dict(readyMs=10, cancelMs=12, denials=[
            dict(grant=400, error='unauthorized_client', anonymous=401, crossRealm=[401, 403]) for _ in range(2)],
            reader=dict(master=[403, 403], realms=403, deleted=404, effectiveRealmRoles=[], clientMappings=[]))
        recovery.verify_cleanup_inputs(report)
        for obj, change in [(report, dict(cancelMs=True)), (report['reader'], dict(deleted=200)),
                            (report['reader'], dict(master=[403, 200])), (report['reader'], dict(realms=401)),
                            (report['denials'][0], dict(grant=200)), (report['denials'][1], dict(anonymous=403)),
                            (report['denials'][1], dict(crossRealm=[401, 200]))]:
            initial = obj.copy()
            obj.update(change)
            api, close = Mock(), Mock()
            with patch.object(scenario, 'verify_pair'), self.assertRaises(ValueError):
                scenario.cleanup_credentials(dict(report, signIns=[]), api, '', [], 'A', close)
            close.assert_not_called()
            self.assertFalse(api.mock_calls)
            obj.update(initial)


class RecoveryEvidenceTests(unittest.TestCase):
    def setUp(self):
        users = [dict(type='CLIENT_LOGIN', clientId=scenario.RECOVERY) for _ in range(5)]
        users += [dict(type='CLIENT_LOGIN_ERROR', clientId=scenario.RECOVERY, error='failed') for _ in range(4)]
        self.export = dict(realmId='realm', recoveryClientUuid='internal', events=users,
                           adminEvents=[dict(operationType='UPDATE', resourceType='REALM',
                                             authDetails=dict(clientId='internal', userId='service', realmId='realm'))])
        self.notices = [dict(type='CUSTODY_UNSEAL', reference='one', clientId=scenario.RECOVERY,
                             eventTimeMs=100, receivedTimeMs=101)]
        for stream in ('events', 'adminEvents'):
            for i, event in enumerate(self.export[stream]):
                event.update(id=str(i), time=110, realmId='realm')
                self.notices.append(dict(type=event.get('type', 'ADMIN_EVENT'), clientId=scenario.RECOVERY,
                                         reference=digest(canonical(['realm', stream, str(i)])),
                                         eventTimeMs=110, receivedTimeMs=60110))

    def verify(self):
        recovery.verify_alerts(self.export, self.notices, 100, 'service', [('UPDATE', 'REALM', '')])

    def test_missing_duplicate_substituted_and_late_alerts(self):
        self.verify()
        for i in range(len(self.notices)):
            saved = self.notices.pop(i)
            with self.assertRaises(ValueError):
                self.verify()
            self.notices.insert(i, saved)
        for field, value in [('eventTimeMs', 109), ('receivedTimeMs', 60111), ('receivedTimeMs', 109),
                             ('reference', self.notices[2]['reference']), ('clientId', 'some-other-client')]:
            before = self.notices[1].copy()
            self.notices[1][field] = value
            with self.assertRaises(ValueError):
                self.verify()
            self.notices[1] = before
        self.export['adminEvents'][0]['authDetails']['userId'] = 'bootstrap'
        with self.assertRaises(ValueError):
            self.verify()

    @patch('mfa_recovery.time.sleep')
    def test_withdrawal_checks_every_token_on_both_nodes(self, sleep):
        send = Mock(return_value=(401, {}))
        service = recovery.Recovery(send, None, 'fixture', 'synthetic', 'realm', 'actor', 'run')
        tokens = [Mock(token='a'), Mock(token='b')]
        for api in tokens:
            api.call.return_value = {'id': 'realm'}
        self.assertEqual(service.withdraw(tokens)['denied'], [[401, 401], [401, 401]])
        self.assertEqual([(i, data['token']) for (i, data), _ in send.call_args_list],
                         [(0, 'a'), (1, 'a'), (0, 'b'), (1, 'b')])
        tokens[0].call.return_value = {'id': 'other'}
        with self.assertRaisesRegex(ValueError, 'inactive before withdrawal'):
            service.withdraw(tokens)
        tokens[0].call.return_value = {'id': 'realm'}
        send.side_effect = [(401, {}), (200, {})]
        with self.assertRaisesRegex(ValueError, 'withdrawal'):
            service.withdraw(tokens)

    def test_incomplete_or_divergent_recovery_never_passes(self):
        for inputs, cause in [
                ((False, ['A', 'A'], 'A', True, True), 'recovery unavailable'),
                ((True, ['A'], 'A', True, True), 'replica disagreement'),
                ((True, ['A', 'B'], 'A', True, True), 'replica disagreement'),
                ((True, ['B', 'B'], 'A', True, True), 'drift'),
                ((True, ['A', 'A'], 'A', False, True), 'drift'),
                ((True, ['A', 'A'], 'A', True, False), 'unexpected access')]:
            with self.assertRaisesRegex(recovery.Stop, cause):
                recovery.check_state(*inputs)

    def test_ordinary_grants_cannot_enter_recovery_process(self):
        send = Mock()
        window = recovery.Window(send)
        window.custody = scenario.MASTER + "/clients/service"
        for client, grant in [(scenario.RECOVERY, 'password'), ('lab-setup', 'client_credentials')]:
            with self.assertRaisesRegex(ValueError, 'unexpected recovery grant'):
                window(0, dict(method='POST', path='/realms/master/protocol/openid-connect/token',
                               form=dict(client_id=client, grant_type=grant)), isolated=True)
        send.assert_not_called()


class ReviewRegressionTests(unittest.TestCase):
    def test_equal_but_divergent_snapshots_block_dispatch(self):
        with self.assertRaisesRegex(recovery.Stop, 'replica disagreement'):
            recovery.stop_cases(lambda: ['left', 'right'], lambda: None)

    def test_clock_includes_detection_latency(self):
        window = recovery.Window(Mock())
        window.proven = window.alerts = True
        with self.assertRaisesRegex(recovery.Stop, 'timeout'):
            window.start(scenario.now() - 300_000)
            window(0, dict(method='PUT', path=scenario.MASTER))
        window.send.assert_not_called()

    def test_hold_preserves_unseal_if_grant_unavailable(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as root:
            send = Mock(side_effect=TimeoutError)
            service = recovery.Recovery(send, Path(root), 'client', 'synthetic', 'realm', 'actor', 'run')
            with self.assertRaises(TimeoutError):
                service.open('late')
            evidence = service.partial
            self.assertEqual(evidence['notices'][0]['type'], 'CUSTODY_UNSEAL')
            self.assertEqual(evidence['phase'], 'late')
            self.assertNotIn(b'synthetic', canonical(evidence))
            send.assert_called_once()

    def test_incomplete_response_times_out(self):
        import os
        import keycloak_mfa_lab as launcher
        request_r, request_w = os.pipe()
        reply_r, reply_w = os.pipe()
        with (os.fdopen(request_r, 'rb'), os.fdopen(request_w, 'wb') as stdin,
              os.fdopen(reply_r, 'rb') as stdout, os.fdopen(reply_w, 'wb') as writer):
            writer.write(b'[')
            writer.flush()
            with self.assertRaises(TimeoutError):
                launcher.exchange(stdin, stdout, {}, timeout=0.02)

    def test_public_failure_remains_a_hold_receipt(self):
        public = Mock(side_effect=RuntimeError('private-marker'))

        def fail(window, *args):
            window.proven = window.alerts = True
            window(0, dict(method='PUT', path=scenario.MASTER))
            public()

        with patch.object(scenario, 'exercise', fail), patch('builtins.print'):
            report = scenario.rehearse(Mock(), None, None, None, [], None, public)
        self.assertEqual(report['containment']['tier'], 2)
        self.assertFalse(report['containment']['publicVerified'])
        self.assertTrue(report['gaps'])

    def test_enforcement_entry_blocks_missing_proofs(self):
        for gate in ('uv', 'proven', 'alerts'):
            window = recovery.Window(Mock())
            window.uv = window.proven = window.alerts = True
            setattr(window, gate, False)
            api = Mock()
            with self.assertRaises(recovery.Stop):
                scenario.switch(window, api, 'actor', 'cli', 'realm', {}, 'run')
            api.put.assert_not_called()

    def test_partial_switch_requires_containment_on_lost_fence(self):
        window = recovery.Window(Mock())
        window.uv = window.proven = window.alerts = True
        api = Mock()

        def dispatch(path, body):
            window(0, dict(method='PUT', path=scenario.MASTER + path, body=body))
            window.fences.pop('production')

        api.put.side_effect = dispatch
        with patch.object(scenario, 'audit_settings'), self.assertRaisesRegex(recovery.Stop, 'production'):
            scenario.switch(window, api, 'actor', 'cli', 'realm', {}, 'run')
        self.assertEqual(window.send.call_count, 1)
        self.assertEqual(window.send.call_args.args[1]['body'], {'directAccessGrantsEnabled': False})
        self.assertEqual(window.hold('production', lambda: None)['tier'], 2)

    def test_mismatch_prevents_repair(self):
        for hashes, cause in [(['A', 'B'], 'replica disagreement'), (['B', 'B'], 'drift')]:
            nodes = [Mock(), Mock()]
            with patch.object(recovery, 'baseline_digest', side_effect=hashes), self.assertRaisesRegex(
                    recovery.Stop, cause):
                recovery.check_fault(nodes, ['A', 'A'], 'fixture')
            for node in nodes:
                node.put.assert_not_called()

    def test_late_proof_requires_more_than_rebind(self):
        import copy
        routes = ['left', 'right']

        def proof(time, key, revision):
            login = dict(credential=key, sessionRef=str(time), timeMs=time, uv=True)
            exchange = dict(timeMs=time + 1)
            reads = [dict(replica=i, routeRef=routes[i], status=200, endMs=time + 2 + i) for i in range(2)]
            correlation = digest(canonical([login, exchange]))
            return dict(login=login, exchange=exchange, policySha256=revision, correlation=correlation,
                        recordD=dict(exchangeRef=correlation, reads=reads,
                                     readsSha256=scenario.reference('run', revision, correlation, reads)))

        def custody(start):
            return dict(initialWithdrawal=dict(denied=[[401, 401]] * 2, cutoff=start),
                        finalWithdrawal=dict(denied=[[401, 401]] * 3, cutoff=start + 2),
                        startMs=start * 1000, rotationMs=(start + 1) * 1000, simulatedResealMs=(start + 3) * 1000,
                        oldSecret=[401, 401], wrongSecret=[401, 401], newSecret=[200, 200])

        rebind = dict(timeMs=12100)
        revision = digest(canonical([{}, rebind]))
        late = dict(signIn=proof(12500, 'primary', revision), before=['A', 'A'], after=['A', 'A'],
                    controls=['control', 'control'], readyMs=12400, rebind=rebind, detectedMs=11000,
                    target='revision', recovery=custody(12), confirmedMs=12900, rollbackMs=1900,
                    denials=[dict(replica=i, cancelMs=12600 + i, grant=400, remainingOtp=0) for i in range(2)])
        report = dict(run='run', routes=routes, readyMs=8000, snapshot={}, policySha256='revision',
                      preflight=custody(1), preparationMs=4100, canary=dict(timeMs=4200, uv=True),
                      trialBinding=dict(boundMs=4500), recovery=custody(5), missingAuditStop=True,
                      signIns=[proof(8100, 'primary', 'revision'), proof(8200, 'backup', 'revision')],
                      revocation=dict(completedMs=9000, remainingSessions=0, remainingOtp=0),
                      postRemoval=proof(9100, 'primary', 'revision'), controls=['control', 'control'], late=late)
        recovery.verify_recovery(report)
        for path, replacement in [
                (['signIn', 'recordD', 'reads'], []), (['signIn', 'login', 'sessionRef'], '9100'),
                (['rollbackMs'], 300_000), (['confirmedMs'], 11000), (['after'], ['A', 'B']),
                (['denials'], []), (['denials', 1, 'grant'], 200), (['controls'], []),
                (['recovery', 'initialWithdrawal', 'denied'], []), (['recovery', 'newSecret'], [200, 401]),
                (['recovery', 'oldSecret'], [401, 200]), (['recovery', 'finalWithdrawal', 'denied'], [])]:
            bad = copy.deepcopy(late)
            obj = bad
            for key in path[:-1]:
                obj = obj[key]
            obj[path[-1]] = replacement
            with self.subTest(path=path), self.assertRaises(ValueError):
                recovery.verify_recovery(dict(report, late=bad))

    def test_partial_profile_reply_cannot_block_containment(self):
        import subprocess
        import sys
        import keycloak_mfa_lab as launcher
        exchange = launcher.exchange
        popen = subprocess.Popen

        def bounded(stdin, stdout, data, timeout):
            self.assertEqual(timeout, 60)
            return exchange(stdin, stdout, data, timeout=0.25)

        def partial(command, **kwargs):
            nonlocal child
            script = "import sys, time; sys.stdin.readline(); print('{', end='', flush=True); time.sleep(2)"
            child = popen([sys.executable, '-IBc', script], **kwargs)
            return child

        child = None
        with (patch.object(launcher.subprocess, 'Popen', partial),
              patch.object(launcher, 'exchange', bounded),
              self.assertRaises(TimeoutError), launcher.profiles('pilot') as (browse, _)):
            browse(dict(mode='baseline'))
        self.assertIsNotNone(child.poll())
