"""Synthetic Kubernetes observations only."""
from copy import deepcopy
from unittest import TestCase

from keycloak_proxy_guard import ProxyLifetime, Withdrawal, observe, proxy_pulse


UID = '1c267636-6479-4da5-8ce5-f38dac03e253'
PULSE = proxy_pulse(UID)
PEER = '10.244.78.11'
PRIVATE = '10.244.78.12'
GATE = 'platform.hexalith.io/private-proxy-verified'


def pod(name, ip):
    conditions = ['Ready', 'ContainersReady'] + ([GATE] if name == 'proxy' else [])
    return {
        'apiVersion': 'v1', 'kind': 'Pod',
        'metadata': dict(namespace=name, name=name, uid=name, resourceVersion='v1'),
        'status': dict(phase='Running', podIP=ip,
                       conditions=[dict(type=t, status='True') for t in conditions],
                       containerStatuses=[dict(ready=True, state={'running': {}},
                                               containerID='containerd://' + name, restartCount=0)]),
    }


def fixture():
    return {
        'edge': pod('edge', PEER), 'proxy': pod('proxy', PRIVATE),
        'slices': [{
            'apiVersion': 'discovery.k8s.io/v1', 'kind': 'EndpointSlice',
            'metadata': dict(namespace='proxy', name='slice', uid='slice', resourceVersion='opaque',
                             labels={'kubernetes.io/service-name': 'private-tls'}),
            'addressType': 'IPv4', 'ports': [dict(name='tls', protocol='TCP', port=9443)],
            'endpoints': [dict(addresses=[PRIVATE], conditions=dict(ready=True, serving=True, terminating=False),
                               targetRef=dict(kind='Pod', namespace='proxy', name='proxy', uid='proxy'))],
        }],
        'peer_ip': PEER, 'listener_ip': PRIVATE,
    }


class WithdrawalTests(TestCase):
    def setUp(self):
        self.expected = observe(**fixture())
        self.now = 1

    def monitor(self):
        return Withdrawal(self.expected, 10, lambda: self.now)

    def verify_withdrawal(self, changed):
        guard = self.monitor()
        self.assertFalse(guard.required(lambda: observe(**fixture())))
        self.assertTrue(guard.required(lambda: observe(**changed)))
        self.assertTrue(guard.required(lambda: self.fail('unexpected revalidation')))

    def test_loss_of_either_peer(self):
        for key in ('edge', 'proxy'):
            for path, value in [
                (('metadata', 'deletionTimestamp'), 'now'), (('metadata', 'uid'), 'replacement'),
                (('metadata', 'resourceVersion'), 'different'), (('status', 'phase'), 'Pending'),
                (('status', 'podIP'), '10.244.78.13'), (('status', 'conditions', 0, 'status'), 'False'),
                (('status', 'containerStatuses', 0, 'ready'), False),
                (('status', 'containerStatuses', 0, 'containerID'), 'new'),
                (('status', 'containerStatuses', 0, 'restartCount'), 1),
                (('status', 'containerStatuses', 0, 'restartCount'), False),
            ]:
                with self.subTest(key=key, path=path, value=value):
                    change = fixture()
                    target = change[key]
                    for part in path[:-1]:
                        target = target[part]
                    target[path[-1]] = value
                    self.verify_withdrawal(change)

    def test_proxy_replacement_at_same_address_even_with_matching_reference(self):
        change = fixture()
        change['proxy']['metadata']['uid'] = 'new'
        change['slices'][0]['endpoints'][0]['targetRef']['uid'] = 'new'
        self.verify_withdrawal(change)

    def test_missing_false_or_duplicate_gate(self):
        for flags in ([], ['False'], ['Unknown'], ['True', 'True']):
            change = fixture()
            conditions = change['proxy']['status']['conditions']
            conditions[-1:] = [dict(type=GATE, status=s) for s in flags]
            self.verify_withdrawal(change)

    def test_endpoint_set_and_service_identity(self):
        for path, value in [
            (('metadata', 'uid'), 'other'), (('metadata', 'resourceVersion'), 'v2'),
            (('metadata', 'labels', 'kubernetes.io/service-name'), 'public'),
            (('ports', 0, 'port'), 443), (('ports', 0, 'protocol'), 'UDP'),
            (('endpoints', 0, 'conditions', 'ready'), 1),
            (('endpoints', 0, 'conditions', 'terminating'), True),
            (('endpoints', 0, 'conditions', 'serving'), False),
            (('endpoints', 0, 'targetRef', 'uid'), 'different'),
            (('endpoints', 0, 'addresses'), [PRIVATE, PEER]),
        ]:
            with self.subTest(path=path):
                change = fixture()
                target = change['slices'][0]
                for part in path[:-1]:
                    target = target[part]
                target[path[-1]] = value
                self.verify_withdrawal(change)
        for factor in (0, 2):
            change = fixture()
            change['slices'] *= factor
            self.verify_withdrawal(change)
            change = fixture()
            change['slices'][0]['endpoints'] *= factor
            self.verify_withdrawal(change)

    def test_read_failure_latches(self):
        for failure in (TimeoutError, ConnectionError, ValueError, KeyError):
            def unavailable():
                raise failure()
            guard = self.monitor()
            self.assertTrue(guard.required(unavailable))
            self.assertTrue(guard.required(lambda: self.expected))

    def test_exclusive_deadline_and_slow_read(self):
        def delayed():
            self.now = 10
            return deepcopy(self.expected)
        guard = self.monitor()
        self.assertTrue(guard.required(delayed))
        with self.assertRaises(ValueError):
            self.monitor()
        self.now = 1
        self.assertTrue(guard.required(lambda: self.expected))


class ProxyLifetimeTests(TestCase):
    def setUp(self):
        self.now = 100
        self.guard = ProxyLifetime(lambda: self.now, interval=6, maximum=15, pod_uid=UID)

    def test_replacement_at_same_address_cannot_use_previous_pulse(self):
        old = proxy_pulse('1c267636-6479-4da5-8ce5-f38dac03e252')
        for message in (old, b'1', PULSE[:-1], PULSE + b'x', None):
            for started in (True, False):
                with self.subTest(message=message, started=started):
                    guard = ProxyLifetime(lambda: self.now, 6, 15, pod_uid=UID)
                    if started:
                        self.assertTrue(guard.confirm(self.now, PULSE))
                    self.now += 1
                    self.assertFalse(guard.confirm(self.now, message))
                    self.assertFalse(guard.active())
                    self.assertFalse(guard.confirm(self.now, PULSE))

    def test_missing_or_malformed_local_uid_prevents_start(self):
        for uid in (None, '', UID.upper(), UID + '\n', '0' * 36, '00000000-0000-0000-0000-000000000000'):
            with self.subTest(uid=uid), self.assertRaises(ValueError):
                ProxyLifetime(lambda: self.now, 6, 15, pod_uid=uid)

    def test_closed_before_first_confirmation(self):
        for value in (99, 101, float('nan'), float('inf')):
            self.assertFalse(self.guard.confirm(value, PULSE))
            self.assertFalse(self.guard.active())
        self.assertTrue(self.guard.confirm(100, PULSE))
        self.assertTrue(self.guard.active())

    def test_read_time_counts_towards_expiry(self):
        self.now = 105
        self.assertTrue(self.guard.confirm(100, PULSE))
        self.now = 106
        self.assertFalse(self.guard.active())
        self.assertFalse(self.guard.confirm(106, PULSE))

    def test_late_result_cannot_reopen_after_missed_poll(self):
        self.assertTrue(self.guard.confirm(100, PULSE))
        self.now = 107
        self.assertFalse(self.guard.confirm(105, PULSE))
        self.assertFalse(self.guard.active())

    def test_only_new_observations_can_extend_the_deadline(self):
        self.assertTrue(self.guard.confirm(100, PULSE))
        self.now = 104
        self.assertTrue(self.guard.confirm(103, PULSE))
        self.assertFalse(self.guard.confirm(103, PULSE))
        self.assertFalse(self.guard.confirm(102, PULSE))
        self.now = 108
        self.assertTrue(self.guard.active())
        self.now = 109
        self.assertFalse(self.guard.active())

    def test_refresh_never_extends_total_limit(self):
        for self.now in (100, 105, 110, 114):
            self.assertTrue(self.guard.confirm(self.now, PULSE))
        self.now = 115
        self.assertFalse(self.guard.active())
        self.assertFalse(self.guard.confirm(115, PULSE))

    def test_clock_regression_and_invalid_clock_latch_closed(self):
        for value in (99, float('nan'), float('inf')):
            guard = ProxyLifetime(lambda: self.now, 6, 15, pod_uid=UID)
            self.assertTrue(guard.confirm(100, PULSE))
            self.now = value
            self.assertFalse(guard.active())
            self.now = 100
            self.assertFalse(guard.confirm(100, PULSE))

    def test_refuse_unbounded_or_inverted_windows(self):
        for interval, maximum in [(0, 15), (-1, 15), (16, 15), (6, float('inf')), (float('nan'), 15)]:
            with self.assertRaises(ValueError):
                ProxyLifetime(lambda: self.now, interval, maximum, pod_uid=UID)
