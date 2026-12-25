"""Only synthetic records and temporary files. No live target."""
from ipaddress import IPv4Network
import json
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

import keycloak_https as https


ROOT = Path(__file__).resolve().parent
EXAMPLE = (ROOT / 'keycloak-https.example.json').read_bytes()


class PrivateRouteTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.directory = Path(scratch.name)
        self.source = self.directory / 'input.json'
        self.output = self.directory / 'candidate.json'

    def render(self, data, mode=0o600):
        self.source.write_bytes(data)
        self.source.chmod(mode)
        return subprocess.run([sys.executable, '-B', ROOT / 'keycloak_https.py', self.source, self.output],
                              capture_output=True, timeout=10)

    def test_candidate_has_one_private_entrypoint_and_preserves_issuer(self):
        result = self.render(EXAMPLE)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(stat.S_IMODE(self.output.stat().st_mode), 0o600)
        self.assertNotIn(b'lan.test', result.stdout + result.stderr)
        plan = json.loads(self.output.read_bytes())
        self.assertEqual(plan['disposition'], 'HOLD')
        self.assertEqual(plan['traefik.yml']['entryPoints'], {'admin': {'address': '10.218.76.10:9443'}})
        self.assertEqual(plan['keycloak'], {
            'KC_HOSTNAME_ADMIN': 'https://admin.lan.test:9443',
            'master.attributes.frontendUrl': 'https://admin.lan.test:9443',
            'preservePublicOrigin': 'https://login.example.test',
        })
        self.assertEqual(plan['dnsReview'], {'name': 'admin.lan.test', 'A': ['10.218.76.10'],
                                             'AAAA': [], 'HTTPS': []})
        self.assertEqual(self.render(EXAMPLE).returncode, 1)
        self.assertEqual(plan, json.loads(self.output.read_bytes()))

    def test_malformed_private_inputs_leave_no_artifact_or_diagnostic_values(self):
        for data, mode in [(EXAMPLE.replace(b'"wifi":', b'"wifi": null, "wifi":'), 0o600),
                           (EXAMPLE, 0o644), (b'{"password":"synthetic"}', 0o600)]:
            result = self.render(data, mode)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, b'')
            self.assertEqual(result.stderr, b'HOLD: private route preparation refused\n')
            self.assertFalse(self.output.exists())

    def test_refuse_worktrees_and_redirected_output(self):
        destination = self.directory / 'untouched.json'
        self.output.symlink_to(destination)
        self.assertEqual(self.render(EXAMPLE).returncode, 1)
        self.assertFalse(destination.exists())
        self.output.unlink()
        (self.directory / '.git').touch()
        self.assertEqual(self.render(EXAMPLE).returncode, 1)
        self.assertFalse(self.output.exists())

    def test_complete_source_ranges_exclude_every_forwarder(self):
        data = json.loads(EXAMPLE)
        data['network']['forwarders'].extend(['10.218.76.52', '10.218.76.90'])
        middlewares = https.candidate(data)['routes.yml']['http']['middlewares']
        acl = middlewares['main-lan']['ipAllowList']
        self.assertEqual(set(acl), {'sourceRange'})
        allowed = {str(ip) for cidr in acl['sourceRange'] for ip in IPv4Network(cidr)}
        self.assertEqual(allowed, {f'10.218.76.{i}' for i in range(32, 96) if i not in (33, 52, 90)})

    def test_refuse_unbound_route_and_ambiguous_network(self):
        for section, key, value in [
            ('network', 'installationSha256', 'd' * 64),
            ('network', 'origin', 'https://admin.lan.test'),
            ('network', 'backend', 'https://different.lan.test:8443'),
            ('network', 'listener', '0.0.0.0'), ('network', 'listener', '127.0.0.1'),
            ('network', 'listener', '203.0.113.1'), ('network', 'listener', '::'),
            ('network', 'sourceMode', 'forwarded'), ('network', 'forwarders', []),
            ('network', 'guest', ['10.218.76.32/28']), ('network', 'vpn', ['10.218.76.0/24']),
            ('network', 'wired', ['10.218.76.35/32']), ('network', 'wifi', []),
            ('network', 'wired', ['10.218.76.32/255.255.255.224']),
            ('network', 'wired', ['10.218.76.33/27']), ('network', 'wifi', ['0.0.0.0/0']),
            ('network', 'wifi', ['fd00::/64']), ('network', 'vpn', None),
            ('certificate', 'hostname', '*.lan.test'), ('certificate', 'renewalOwner', ''),
            ('certificate', 'anchorSha256', ''), ('administrator', 'publicOrigin', 'https://admin.lan.test'),
        ]:
            with self.subTest(section=section, key=key, value=value):
                record = json.loads(EXAMPLE)
                record[section][key] = value
                with self.assertRaises(ValueError):
                    https.candidate(record)

    def test_exact_origins_only(self):
        for origin in ['http://admin.lan.test', 'https://localhost', 'https://127.0.0.1',
                       'https://admin.lan.test/', 'https://admin.lan.test?', 'https://admin.lan.test#',
                       'https://user@admin.lan.test', ' https://admin.lan.test', 'https://admin.lan.test:0',
                       'https://admin.lan.test:09443', 'https://admin.lan.test:65536',
                       'https://admin.lan.test\n', 'https://*.lan.test', 'https://admin.lan.test:']:
            with self.subTest(origin=origin), self.assertRaises(ValueError):
                https.origin(origin)

    def test_shared_segment_and_default_port(self):
        data = json.loads(EXAMPLE.replace(b':9443', b''))
        data['network']['wifi'] = data['network']['wired']
        plan = https.candidate(data)
        self.assertEqual(plan['traefik.yml']['entryPoints']['admin']['address'], '10.218.76.10:443')
        self.assertEqual(plan['keycloak']['KC_HOSTNAME_ADMIN'], 'https://admin.lan.test')
