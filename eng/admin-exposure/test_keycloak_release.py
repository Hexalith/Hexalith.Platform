"""Private temporary records and ephemeral test keys. No cluster or executor."""
import copy
from datetime import datetime, timedelta, timezone
from ipaddress import IPv4Address, IPv4Network
import json
from pathlib import Path
import ssl
import subprocess
import sys
import tempfile
import unittest

import keycloak_release as release
from keycloak_https import canonical, digest, shared_candidate


HERE = Path(__file__).resolve().parent


def fixture(now):
    route = json.loads((HERE / 'keycloak-https.example.json').read_text().replace(':9443', ''))
    route['edge'] = {'peer': '10.218.78.10', 'privateListener': '10.218.78.11'}

    def stamp(seconds):
        return (now + timedelta(seconds=seconds)).strftime('%Y-%m-%dT%H:%M:%SZ')

    scope = {
        'action': 'activate-private-tcp-route', 'installationSha256': route['administrator']['installationSha256'],
        'routeSha256': digest(canonical(shared_candidate(route))), 'workflowSha256': 'c' * 64,
        'artifactsSha256': 'd' * 64, 'browserLeafSha256': 'e' * 64, 'backendLeafSha256': 'f' * 64,
        'backendAnchorSha256': '1' * 64,
    }
    attempts = {
        env: {'environment': env, 'executor': env + '-fixture', 'attemptSha256': digest(env.encode()),
              'attemptKind': 'shared-infrastructure',
              'revision': 10, 'epoch': 3, 'fencedEpoch': 3, 'fenceSha256': digest(('fence-' + env).encode()),
              'activeStop': False, 'outcome': 'in-progress'}
        for env in release.ENVIRONMENTS
    }
    binding = {'decisionRef': 'fixture', 'scope': scope, 'attempts': attempts,
               'evidence': {key: digest(key.encode()) for key in release.EVIDENCE}}
    decision = dict(binding, operator='writer', reviewer='reader', startUtc=stamp(-60),
                    endExclusiveUtc=stamp(1200), maxSeconds=300, evidenceDestinationRef='fixture-private')
    observed = dict(copy.deepcopy(binding), capturedUtc=stamp(-10), validUntilExclusiveUtc=stamp(600))
    return decision, observed, route


class ReleaseComparisonTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime.now(timezone.utc).replace(microsecond=0)
        self.decision, self.observed, self.route = fixture(self.now)

    def no_routed_sources(self):
        net = self.route['network']
        for key, mode in [('guest', 'internet-only'), ('vpn', 'no-inbound')]:
            net[key] = dict(mode=mode, origin=net['origin'], listener=net['listener'],
                            installationSha256=net['installationSha256'], gateway=net['forwarders'][0],
                            networkIsolationSha256=self.decision['evidence']['networkIsolation'],
                            observedUtc=self.observed['capturedUtc'],
                            validUntilExclusiveUtc=self.observed['validUntilExclusiveUtc'])
        return net

    def bind_proposal(self):
        plan = shared_candidate(self.route, now=self.now)
        for item in (self.decision, self.observed):
            item['scope']['routeSha256'] = digest(canonical(plan))
        return plan

    def test_isolated_guests_and_no_inbound_vpn_do_not_expand_allowlist(self):
        before = shared_candidate(self.route)['sharedEdgeReview']['middlewareTCP']
        net = self.no_routed_sources()
        plan = self.bind_proposal()
        self.assertEqual(plan['sharedEdgeReview']['middlewareTCP'], before)
        self.assertEqual(plan['routes.yml']['http']['middlewares']['main-lan'], before)
        self.assertFalse(any(IPv4Address(net['guest']['gateway']) in IPv4Network(cidr)
                             for cidr in before['ipAllowList']['sourceRange']))
        self.assertEqual(release.compare_controls(self.decision, self.observed, self.route, self.now),
                         self.now + timedelta(seconds=300))

    def test_unverified_exclusion_or_overlap_refuses_proposal(self):
        for key in ('guest', 'vpn'):
            for field, value in [('mode', 'unknown'), ('gateway', '10.218.76.40'),
                                 ('networkIsolationSha256', None), ('installationSha256', '3' * 64),
                                 ('listener', '10.218.76.55'), ('origin', 'https://other.example.test'),
                                 ('validUntilExclusiveUtc', self.observed['capturedUtc']),
                                 ('observedUtc', self.observed['validUntilExclusiveUtc'])]:
                with self.subTest(key=key, field=field), self.assertRaises(ValueError):
                    self.no_routed_sources()[key][field] = value
                    shared_candidate(self.route, now=self.now)
            with self.subTest(overlap=key), self.assertRaises(ValueError):
                self.no_routed_sources()[key] = ['10.218.76.32/27']
                shared_candidate(self.route, now=self.now)

    def test_exclusion_must_match_network_review_and_cover_full_workflow(self):
        for field, value in [('networkIsolationSha256', '9' * 64),
                             ('observedUtc', self.now.strftime('%Y-%m-%dT%H:%M:%SZ')),
                             ('validUntilExclusiveUtc', (self.now + timedelta(seconds=300)).strftime('%Y-%m-%dT%H:%M:%SZ'))]:
            with self.subTest(field=field):
                self.no_routed_sources()['vpn'][field] = value
                self.bind_proposal()
                with self.assertRaises(ValueError):
                    release.compare_controls(self.decision, self.observed, self.route, self.now)

    def test_expired_decision_evidence_and_unbounded_workflow(self):
        for field, value in [('startUtc', '9999-12-01T00:00:00Z'), ('endExclusiveUtc', '2020-01-01T00:00:00Z'),
                             ('maxSeconds', 600), ('maxSeconds', True), ('maxSeconds', 0),
                             ('reviewer', 'Writer'), ('evidenceDestinationRef', None)]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                release.compare_controls({**self.decision, field: value}, self.observed, self.route, self.now)
        for field in ('capturedUtc', 'validUntilExclusiveUtc'):
            with self.subTest(field=field), self.assertRaises(ValueError):
                changed = '9999-01-01T00:00:00Z' if field == 'capturedUtc' else '2020-01-01T00:00:00Z'
                release.compare_controls(self.decision, {**self.observed, field: changed}, self.route, self.now)

    def test_drift_or_missing_prerequisite(self):
        for section in ('evidence', 'scope'):
            for key in self.observed[section]:
                with self.subTest(key=key), self.assertRaises(ValueError):
                    observed = copy.deepcopy(self.observed)
                    observed[section][key] = '0' * 64
                    release.compare_controls(self.decision, observed, self.route, self.now)
        self.route['network']['forwarders'].append('10.218.76.50')
        with self.assertRaises(ValueError):
            release.compare_controls(self.decision, self.observed, self.route, self.now)

    def test_each_environment_is_required_and_fenced(self):
        for env in release.ENVIRONMENTS:
            for field, value in [('environment', 'other'), ('revision', 1), ('epoch', True), ('activeStop', True),
                                 ('outcome', 'working'), ('fenceSha256', None), ('fencedEpoch', 2),
                                 ('attemptKind', 'release')]:
                with self.subTest(env=env, field=field), self.assertRaises(ValueError):
                    decision, observed, route = fixture(self.now)
                    for item in (decision, observed):
                        item['attempts'][env][field] = value
                    release.compare_controls(decision, observed, route, self.now)
            observed = copy.deepcopy(self.observed)
            observed['attempts'][env]['revision'] += 1
            with self.assertRaises(ValueError):
                release.compare_controls(self.decision, observed, self.route, self.now)
            del observed['attempts'][env]
            with self.assertRaises(ValueError):
                release.compare_controls(self.decision, observed, self.route, self.now)

    def test_saved_chains_and_refusals(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)

            def run(*args):
                subprocess.run(['openssl', *args], cwd=directory, check=True, capture_output=True, timeout=15)

            def fingerprint(name):
                path = directory / (name + '.pem')
                path.chmod(0o600)
                return digest(ssl.PEM_cert_to_DER_cert(path.read_text()))

            scope = self.decision['scope']
            for role, host in [('browser', 'admin.lan.test'), ('backend', 'server.lan.test')]:
                ca = role + '-root'
                run('req', '-new', '-x509', '-newkey', 'ec', '-pkeyopt', 'ec_paramgen_curve:prime256v1',
                    '-nodes', '-days', '1', '-subj', '/CN=' + ca, '-addext', 'basicConstraints=critical,CA:TRUE',
                    '-keyout', ca + '.key', '-out', ca + '.pem')
                run('req', '-new', '-newkey', 'ec', '-pkeyopt', 'ec_paramgen_curve:prime256v1', '-nodes',
                    '-subj', '/CN=' + host, '-keyout', role + '.key', '-out', 'request')
                (directory / 'san').write_text(f'subjectAltName=DNS:{host}\nextendedKeyUsage=serverAuth\n')
                run('x509', '-req', '-in', 'request', '-CA', ca + '.pem', '-CAkey', ca + '.key',
                    '-days', '1', '-extfile', 'san', '-out', role + '.pem')
                scope[role + 'LeafSha256'] = fingerprint(role)
                if role == 'browser':
                    self.route['certificate']['anchorSha256'] = fingerprint(ca)
                else:
                    scope['backendAnchorSha256'] = fingerprint(ca)
            scope['routeSha256'] = digest(canonical(shared_candidate(self.route)))
            self.observed['scope'] = scope
            for name, body in [('records', self.route), ('decision', self.decision), ('observed', self.observed)]:
                release.write_new(directory / (name + '.json'), canonical(body))
            actual = datetime.now(timezone.utc)
            args = (directory, 'browser', 'admin.lan.test', scope['browserLeafSha256'],
                    self.route['certificate']['anchorSha256'], actual)
            with self.assertRaises(subprocess.CalledProcessError):
                release.verify_leaf(*args, actual + timedelta(days=2))
            with self.assertRaises(ValueError):
                release.verify_leaf(directory, 'browser', 'other.lan.test', *args[3:], actual)
            output = directory / 'review.json'
            cmd = [sys.executable, '-B', HERE / 'keycloak_release.py', directory, output]
            subprocess.run(cmd, check=True, capture_output=True, timeout=15)
            result = json.loads(output.read_text())
            self.assertFalse(result['deploymentAuthorized'])
            self.assertEqual(result['disposition'], 'HOLD')
            self.assertNotEqual(subprocess.run(cmd, capture_output=True, timeout=15).returncode, 0)
            output.unlink()
            (directory / 'backend.pem').write_bytes((directory / 'browser.pem').read_bytes())
            denied = subprocess.run(cmd, capture_output=True, timeout=15)
            self.assertEqual(denied.returncode, 1)
            self.assertEqual(denied.stderr, b'HOLD: release comparison refused\n')
            self.assertFalse(output.exists())
