"""Unit tests for read-only cluster collector and in-job isolation probe."""
import errno
import json
from pathlib import Path
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock

import collect_source
import prepare
import probe_isolation


class CollectSourceTests(unittest.TestCase):
    def test_kubectl_wrapper_refuses_mutations_raw_config_and_secret_queries(self):
        for bad_args in (
            ['delete', 'namespace', 'forgejo-runner'],
            ['apply', '-f', 'x.yaml'],
            ['patch', 'deployment', 'forgejo-runner'],
            ['exec', 'pod-1', '--', 'sh'],
            ['auth', 'reconcile', '-f', 'x.yaml'],
        ):
            with self.subTest(bad_args=bad_args), self.assertRaisesRegex(
                ValueError, 'non-readonly-kubectl-verb-refused',
            ):
                collect_source._run_kubectl(bad_args)

        for bad_cfg in (
            ['config', 'set-context', 'x'],
            ['config', 'use-context', 'x'],
            ['config', 'view'],
            ['config', 'current-context', '--extra'],
            ['config', 'view', '--minify', '-o', 'json'],
        ):
            with self.subTest(bad_cfg=bad_cfg), self.assertRaisesRegex(
                ValueError, 'non-readonly-kubectl-config-refused',
            ):
                collect_source._run_kubectl(bad_cfg)

        for raw_args in (
            ['config', 'view', '--minify', '--raw'],
            ['get', '--raw', '/api/v1/namespaces/forgejo-runner/secrets'],
            ['get', '--raw=/api/v1/nodes'],
        ):
            with self.subTest(raw_args=raw_args), self.assertRaisesRegex(
                ValueError, 'raw-kubectl-query-refused',
            ):
                collect_source._run_kubectl(raw_args)

        for secret_args in (
            ['get', 'secret', '-n', 'forgejo-runner'],
            ['get', 'secrets', '-A', '-o', 'json'],
            ['get', 'secret/forgejo-runner-credentials', '-n', 'forgejo-runner'],
            ['get', 'configmaps,secrets', '-n', 'forgejo-runner'],
            ['get', 'secrets.v1', '-n', 'forgejo-runner'],
        ):
            with self.subTest(secret_args=secret_args), self.assertRaisesRegex(
                ValueError, 'secret-query-refused',
            ):
                collect_source._run_kubectl(secret_args)

        for unsafe_get in (
            ['get', 'unknown-alias', '-o', 'json'],
            ['get', 'pods', '--filename=source.yaml', '-o', 'json'],
            ['get', 'pods', '-n', '--all-namespaces', '-o', 'json'],
        ):
            with self.subTest(args=unsafe_get), self.assertRaisesRegex(ValueError, 'unapproved-kubectl-resource-query'):
                collect_source._run_kubectl(unsafe_get)

    def _base_responses(self, *, api_url='https://192.168.1.30:6443'):
        digest_runner = 'sha256:' + 'a' * 64
        digest_dind = 'sha256:' + 'b' * 64
        digest_init = 'sha256:' + 'c' * 64
        return {
            ('config', 'current-context'): (0, 'jpiquot@local\n', ''),
            ('config', 'view', '--minify', '-o', 'jsonpath={.clusters[0].cluster.server}'): (
                0, api_url, '',
            ),
            ('get', 'namespace', 'kube-system', '-o', 'json'): (
                0, json.dumps({'metadata': {'uid': 'cluster-uid-1'}}), '',
            ),
            ('get', 'nodes', '-o', 'json'): (
                0, json.dumps({'items': [{
                    'metadata': {'name': 'node1', 'uid': 'node1-uid', 'resourceVersion': '100'},
                    'spec': {'podCIDR': '10.233.65.0/24', 'podCIDRs': ['10.233.65.0/24']},
                    'status': {
                        'addresses': [{'type': 'InternalIP', 'address': '192.168.1.30'}],
                        'nodeInfo': {'kubeletVersion': 'v1.34.9'},
                    },
                }]}), '',
            ),
            ('get', 'namespace', 'forgejo-runner', '-o', 'json'): (
                0, json.dumps({
                    'metadata': {
                        'name': 'forgejo-runner', 'uid': 'ns-uid', 'resourceVersion': '10',
                        'labels': {'pod-security.kubernetes.io/enforce': 'privileged'},
                    },
                    'spec': {'finalizers': ['kubernetes']},
                }), '',
            ),
            ('get', 'deployment', 'forgejo-runner', '-n', 'forgejo-runner', '-o', 'json'): (
                0, json.dumps({
                    'metadata': {'name': 'forgejo-runner', 'uid': 'dep-uid', 'resourceVersion': '20'},
                    'spec': {
                        'replicas': 1,
                        'template': {
                            'spec': {
                                'serviceAccountName': 'forgejo-runner',
                                'automountServiceAccountToken': False,
                                'imagePullSecrets': [{'name': 'regcred-runner'}],
                                'volumes': [
                                    {'name': 'cfg', 'configMap': {'name': 'forgejo-runner-config'}},
                                    {'name': 'cred', 'secret': {'secretName': 'forgejo-runner-credentials'}},
                                ],
                                'initContainers': [
                                    {'name': 'init-prep', 'image': f'docker.io/library/busybox@{digest_init}',
                                     'securityContext': {'privileged': False}},
                                ],
                                'containers': [
                                    {'name': 'runner', 'image': f'data.forgejo.org/forgejo/runner@{digest_runner}'},
                                    {'name': 'dind', 'image': f'docker.io/library/docker@{digest_dind}',
                                     'securityContext': {'privileged': True}},
                                ],
                            },
                        },
                    },
                    'status': {'readyReplicas': 1},
                }), '',
            ),
            ('get', 'pods', '-n', 'forgejo-runner', '-o', 'json'): (
                0, json.dumps({'items': [{
                    'metadata': {'name': 'forgejo-runner-abc', 'uid': 'pod-uid', 'resourceVersion': '30'},
                    'spec': {'nodeName': 'node1'},
                    'status': {'phase': 'Running'},
                }]}), '',
            ),
            ('get', 'pods', '-A', '-o', 'json'): (
                0, json.dumps({'items': [
                    {
                        'metadata': {'namespace': 'forgejo-runner', 'name': 'forgejo-runner-abc', 'uid': 'pod-uid'},
                        'spec': {
                            'nodeName': 'node1',
                            'containers': [{'name': 'runner', 'image': f'data.forgejo.org/forgejo/runner@{digest_runner}'}],
                        },
                    },
                    {
                        'metadata': {'namespace': 'other-ns', 'name': 'sneaky-pod', 'uid': 'pod-uid-2'},
                        'spec': {
                            'nodeName': 'node1',
                            'ephemeralContainers': [{'name': 'dbg', 'image': f'docker.io/library/docker@{digest_dind}'}],
                        },
                        'status': {
                            'containerStatuses': [
                                {'name': 'app', 'image': 'docker:latest',
                                 'imageID': f'docker-pullable://docker.io/library/busybox@{digest_init}'},
                            ],
                        },
                    },
                ]}), '',
            ),
            ('get', 'serviceaccount', 'forgejo-runner', '-n', 'forgejo-runner', '-o', 'json'): (
                0, json.dumps({'metadata': {'name': 'forgejo-runner', 'uid': 'sa-uid', 'resourceVersion': '5'}}), '',
            ),
            ('get', 'rolebinding', '-n', 'forgejo-runner', '-o', 'json'): (0, json.dumps({'items': []}), ''),
            ('get', 'role', '-n', 'forgejo-runner', '-o', 'json'): (0, json.dumps({'items': []}), ''),
            ('get', 'clusterrolebinding', '-o', 'json'): (
                0, json.dumps({'items': [
                    {
                        'metadata': {'name': 'calico-tiered-policy-passthrough', 'uid': 'crb-calico'},
                        'roleRef': {'name': 'calico-tiered-policy-passthrough'},
                        'subjects': [{'kind': 'Group', 'name': 'system:authenticated'}],
                    },
                    {
                        'metadata': {'name': 'system-discovery', 'uid': 'crb-disc'},
                        'roleRef': {'name': 'system:discovery'},
                        'subjects': [{'kind': 'Group', 'name': 'system:authenticated'}],
                    },
                    {
                        'metadata': {'name': 'runner-user-binding', 'uid': 'crb-user'},
                        'roleRef': {'name': 'runner-extra'},
                        'subjects': [{'kind': 'User', 'name': 'system:serviceaccount:forgejo-runner:forgejo-runner'}],
                    },
                    {
                        'metadata': {'name': 'runner-group-binding', 'uid': 'crb-group'},
                        'roleRef': {'name': 'runner-ns-group'},
                        'subjects': [{'kind': 'Group', 'name': 'system:serviceaccounts:forgejo-runner'}],
                    },
                ]}), '',
            ),
            ('auth', 'can-i', '--list', '-n', 'forgejo-runner', '--as=system:serviceaccount:forgejo-runner:forgejo-runner',
             '--as-group=system:authenticated', '--as-group=system:serviceaccounts',
             '--as-group=system:serviceaccounts:forgejo-runner'): (
                0,
                'Resources  Non-Resource URLs  Resource Names  Verbs\n'
                'networkpolicies.projectcalico.org  []  []  [get list create delete]\n'
                '                                   [/version]  []  [get]\n',
                '',
            ),
            ('get', 'pvc', '-n', 'forgejo-runner', '-o', 'json'): (
                0, json.dumps({'items': [{
                    'metadata': {'name': 'forgejo-runner-actions-cache', 'uid': 'pvc-uid', 'resourceVersion': '6'},
                    'spec': {'volumeName': 'pv-1', 'storageClassName': 'openebs-hostpath'},
                    'status': {'phase': 'Bound', 'capacity': {'storage': '10Gi'}},
                }]}), '',
            ),
            ('get', 'pv', 'pv-1', '-o', 'json'): (
                0, json.dumps({
                    'metadata': {'name': 'pv-1', 'uid': 'pv-uid', 'resourceVersion': '7'},
                    'spec': {
                        'persistentVolumeReclaimPolicy': 'Delete',
                        'local': {'path': '/var/openebs/local/pv-1'},
                        'nodeAffinity': {'required': {'nodeSelectorTerms': [{
                            'matchExpressions': [{'key': 'kubernetes.io/hostname', 'values': ['node1']}],
                        }]}},
                    },
                    'status': {'phase': 'Bound'},
                }), '',
            ),
            ('api-resources', '--api-group=snapshot.storage.k8s.io', '-o', 'name'): (0, '', ''),
            ('get', 'service', 'kubernetes', '-n', 'default', '-o', 'json'): (
                0, json.dumps({'spec': {'clusterIPs': ['10.233.0.1']}}), '',
            ),
            ('get', 'configmap', 'kubeadm-config', '-n', 'kube-system', '-o', 'json'): (
                0, json.dumps({'data': {'ClusterConfiguration': (
                    'controlPlaneEndpoint: 192.168.1.30:6443\n'
                    'networking:\n'
                    '  podSubnet: 10.233.64.0/18\n'
                    '  serviceSubnet: 10.233.0.0/18\n'
                )}}), '',
            ),
        }

    def test_collect_observation_handles_init_pull_secrets_ephemeral_imageid_rbac_and_dns_api(self):
        responses = self._base_responses(api_url='https://api.cluster.internal')

        def fake_runner(args):
            key = tuple(args)
            self.assertIn(key, responses, f'Unexpected kubectl query: {key}')
            return responses[key]

        obs = collect_source.collect_observation(runner=fake_runner)
        prepare.no_sensitive_fields(obs)
        self.assertFalse(obs['signed'])
        self.assertFalse(obs['remoteMutationPerformed'])
        self.assertFalse(obs['storyAcceptanceSatisfied'])
        self.assertEqual(['regcred-runner'], obs['deployment']['imagePullSecrets'])
        self.assertEqual(['forgejo-runner-credentials', 'regcred-runner'], obs['deployment']['referencedSecretNames'])
        self.assertEqual(1, len(obs['deployment']['initContainers']))
        self.assertTrue(prepare.sha(obs['deployment']['configSha256']))
        self.assertEqual(3, len(obs['deployment']['imageDigests']))
        # Both forgejo-runner pod AND other-ns sneaky pod (ephemeral + status.imageID) detected
        self.assertEqual(2, len(obs['podsRunningSourceImagesClusterWide']))
        # Both User & Group runner bindings captured in runnerOwnedRbac
        owned_names = {r['name'] for r in obs['runnerOwnedRbac']}
        self.assertEqual({'runner-user-binding', 'runner-group-binding'}, owned_names)
        # Both Calico and non-Calico system:authenticated bindings captured in sharedGroupInheritedRbac
        shared_names = {r['name'] for r in obs['sharedGroupInheritedRbac']}
        self.assertEqual({'calico-tiered-policy-passthrough', 'system-discovery'}, shared_names)
        # DNS API URL classified as 'dns' with default port 443
        cp_route = next(r for r in obs['observedClusterRoutes'] if r['routeId'] == 'k8s-control-plane-endpoint')
        self.assertEqual('dns', cp_route['addressFamily'])
        self.assertEqual(443, cp_route['port'])
        # Non-resource URL parsed cleanly
        non_res = [p for p in obs['effectivePermissionsSummary'] if p['nonResourceUrls'] == '[/version]']
        self.assertEqual(1, len(non_res))
        self.assertEqual('', non_res[0]['resource'])

    def test_required_query_failure_fails_closed(self):
        responses = self._base_responses()
        responses[('get', 'deployment', 'forgejo-runner', '-n', 'forgejo-runner', '-o', 'json')] = (
            1, '', 'Forbidden',
        )
        with self.assertRaisesRegex(RuntimeError, 'required-kubectl-query-failed'):
            collect_source.collect_observation(runner=lambda args: responses[tuple(args)])

    def test_explicit_context_and_mixed_cluster_role_bindings_do_not_imply_ownership(self):
        responses = self._base_responses()
        del responses[('config', 'current-context')]
        key = ('get', 'clusterrolebinding', '-o', 'json')
        data = json.loads(responses[key][1])
        exact_runner = {'kind': 'ServiceAccount', 'name': 'forgejo-runner', 'namespace': 'forgejo-runner'}
        unrelated = {'kind': 'ServiceAccount', 'name': 'another-account', 'namespace': 'forgejo-runner'}
        data['items'].extend([
            {'metadata': {'name': 'mixed-binding', 'uid': 'crb-mixed'}, 'subjects': [exact_runner, unrelated]},
            {'metadata': {'name': 'other-account-only', 'uid': 'crb-other'}, 'subjects': [unrelated]},
        ])
        responses[key] = (0, json.dumps(data), '')
        report = collect_source.collect_observation(context='selected-context', runner=lambda args: responses[tuple(args)])
        self.assertEqual('selected-context', report['context'])
        owned = {obj['name'] for obj in report['runnerOwnedRbac']}
        shared = {obj['name']: obj for obj in report['sharedGroupInheritedRbac']}
        self.assertNotIn('mixed-binding', owned)
        self.assertNotIn('other-account-only', owned)
        self.assertTrue(shared['mixed-binding']['doNotDeleteSharedClusterRbac'])

    def test_cli_output_writes_file_and_exits_2_on_failure(self):
        with tempfile.TemporaryDirectory(prefix='collect-cli-') as td:
            out_file = Path(td) / 'obs.json'
            fake_kubectl = Path(td) / 'fake-kubectl'
            fake_kubectl.write_text('#!/bin/sh\nexit 1\n')
            fake_kubectl.chmod(0o700)
            bad = subprocess.run(
                [sys.executable, str(prepare.PROJECT / 'eng/runner-relocation/collect_source.py'),
                 '--kubectl', str(fake_kubectl), '--output', str(out_file)],
                capture_output=True, text=True, timeout=15,
            )
            self.assertEqual(2, bad.returncode)
            self.assertFalse(out_file.exists())

            # Test --output happy path via patched runner
            responses = self._base_responses()
            with mock.patch.object(collect_source, '_run_kubectl', side_effect=lambda a, **kw: responses[tuple(a)]):
                with mock.patch.object(sys, 'argv', ['collect_source.py', '--output', str(out_file)]):
                    collect_source.main()
            self.assertTrue(out_file.is_file())
            written = json.loads(out_file.read_text())
            self.assertEqual('cluster-uid-1', written['clusterUid'])


class ProbeIsolationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='runner-probe-test-')
        self.root = Path(self.temp.name)
        self.mounts_ok = self.root / 'mounts'
        self.mounts_ok.write_text('tmpfs /tmp tmpfs rw 0 0\n')
        self.addCleanup(self.temp.cleanup)

    def test_refused_and_timeout_routes_classify_accurately(self):
        routes = [
            {'routeId': 'r-cp', 'category': 'control-plane-endpoint', 'addressFamily': 'ipv4',
             'target': '192.168.1.30', 'port': 6443, 'sniVariant': '192.168.1.30', 'mechanism': 'direct-https'},
            {'routeId': 'r-dns', 'category': 'dns-alias-and-answers', 'addressFamily': 'dns',
             'target': 'kube.internal.example', 'port': 6443, 'sniVariant': 'kube.internal.example',
             'mechanism': 'direct-https'},
            {'routeId': 'r-timeout', 'category': 'node-address', 'addressFamily': 'ipv4',
             'target': '192.168.1.30', 'port': 10250, 'sniVariant': 'node1', 'mechanism': 'direct-tcp'},
        ]

        def fake_connect(host, port, timeout):
            if host == 'kube.internal.example':
                raise socket.gaierror(-2, 'Name or service not known')
            if port == 10250:
                raise TimeoutError('timed out')
            raise OSError(errno.ECONNREFUSED, 'Connection refused')

        report = probe_isolation.run_probes(
            routes,
            attempt_id='attempt-1',
            job_id='job-1',
            host_id='ext-host-1',
            runner_instance_id='ext-runner-1',
            connector=fake_connect,
            env={'PATH': '/usr/bin', 'HOME': str(self.root)},
            home_dir=self.root,
            mounts_path=str(self.mounts_ok),
            sa_mount_dir=str(self.root / 'no-sa'),
            kubeconfig_paths=(),
        )
        self.assertTrue(report['passed'])
        self.assertTrue(report['allProbesRefused'])
        self.assertTrue(report['allCredentialsAbsent'])
        self.assertEqual(6, report['requiresAuditEventSupplementationCount'])

    def test_post_connect_ssl_error_and_unknown_errno_fail_closed(self):
        # Connect to plain-HTTP server using direct-https -> triggers ssl.SSLError after TCP connect -> MUST FAIL
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.bind(('127.0.0.1', 0))
        port = srv.getsockname()[1]
        srv.listen(5)

        def serve_plain():
            conn, _ = srv.accept()
            try:
                conn.recv(64)
                conn.sendall(b'HTTP/1.1 400 Bad Request\r\n\r\n')
            finally:
                conn.close()
                srv.close()

        thread = threading.Thread(target=serve_plain, daemon=True)
        thread.start()
        route = {
            'routeId': 'r-tls-err', 'category': 'control-plane-endpoint', 'addressFamily': 'ipv4',
            'target': '127.0.0.1', 'port': port, 'sniVariant': '127.0.0.1', 'mechanism': 'direct-https',
        }
        res = probe_isolation.probe_route(
            route, 'api-discovery',
            attempt_id='a1', job_id='j1', host_id='h1', runner_instance_id='r1',
            credentials_absent=True,
        )
        thread.join(timeout=3)
        self.assertFalse(res['networkRefused'])
        self.assertFalse(res['passed'])
        self.assertEqual('post-connect-tls-error', res['outcome'])

        # Unknown OSError errno on connect fails closed instead of defaulting to connection-refused
        def weird_connect(host, port, timeout):
            raise OSError(errno.EINVAL, 'Invalid argument')

        res2 = probe_isolation.probe_route(
            route, 'api-discovery',
            attempt_id='a1', job_id='j1', host_id='h1', runner_instance_id='r1',
            connector=weird_connect, credentials_absent=True,
        )
        self.assertFalse(res2['networkRefused'])
        self.assertFalse(res2['passed'])
        self.assertEqual('unknown-connect-error', res2['outcome'])

    @unittest.skipUnless(shutil.which('openssl'), 'openssl unavailable')
    def test_direct_https_401_and_403_from_self_signed_tls_server_fail_isolation(self):
        cert = self.root / 'cert.pem'
        key = self.root / 'key.pem'
        subprocess.run(
            ['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-keyout', str(key), '-out', str(cert),
             '-days', '1', '-nodes', '-subj', '/CN=127.0.0.1'],
            check=True, capture_output=True,
        )
        for status_code in (401, 403):
            with self.subTest(status_code=status_code):
                ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                ctx.load_cert_chain(certfile=str(cert), keyfile=str(key))
                srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                srv.bind(('127.0.0.1', 0))
                port = srv.getsockname()[1]
                srv.listen(5)

                def serve_tls(code=status_code, server_sock=srv, ssl_ctx=ctx):
                    conn, _ = server_sock.accept()
                    try:
                        with ssl_ctx.wrap_socket(conn, server_side=True) as tls:
                            tls.recv(1024)
                            tls.sendall(f'HTTP/1.1 {code} Denied\r\nContent-Length: 0\r\n\r\n'.encode())
                    finally:
                        server_sock.close()

                t = threading.Thread(target=serve_tls, daemon=True)
                t.start()
                route = {
                    'routeId': f'r-https-{status_code}', 'category': 'control-plane-endpoint',
                    'addressFamily': 'ipv4', 'target': '127.0.0.1', 'port': port,
                    'sniVariant': '127.0.0.1', 'mechanism': 'direct-https',
                }
                res = probe_isolation.probe_route(
                    route, 'api-discovery',
                    attempt_id='a1', job_id='j1', host_id='h1', runner_instance_id='r1',
                    credentials_absent=True,
                )
                t.join(timeout=3)
                self.assertEqual(status_code, res['httpStatus'])
                self.assertFalse(res['networkRefused'])
                self.assertFalse(res['passed'])

    def test_proxy_connect_403_passes_while_200_400_and_socks_fail_and_ipv6_bracketed(self):
        # 1. SOCKS unsupported scheme fails closed
        socks_route = {
            'routeId': 'r-socks', 'category': 'proxy-path', 'addressFamily': 'proxy',
            'target': '192.168.1.30', 'port': 6443, 'sniVariant': '192.168.1.30',
            'mechanism': 'socks5', 'proxyUrl': 'socks5://127.0.0.1:1080',
        }
        res_socks = probe_isolation.probe_route(
            socks_route, 'service-access',
            attempt_id='a1', job_id='j1', host_id='h1', runner_instance_id='r1',
            credentials_absent=True,
        )
        self.assertFalse(res_socks['networkRefused'])
        self.assertEqual('unsupported-route-mechanism', res_socks['outcome'])

        # 2. Proxy returning 403 on IPv6 target verifies IPv6 bracketing & passes
        seen_req = []
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.bind(('127.0.0.1', 0))
        port = srv.getsockname()[1]
        srv.listen(5)

        def serve_403():
            conn, _ = srv.accept()
            try:
                seen_req.append(conn.recv(1024).decode('ascii', errors='replace'))
                conn.sendall(b'HTTP/1.1 403 Forbidden\r\n\r\n')
            finally:
                conn.close()
                srv.close()

        t = threading.Thread(target=serve_403, daemon=True)
        t.start()
        ipv6_proxy_route = {
            'routeId': 'r-proxy-v6', 'category': 'proxy-path', 'addressFamily': 'proxy',
            'target': 'fd00::1', 'port': 6443, 'sniVariant': 'fd00::1',
            'mechanism': 'http-proxy', 'proxyUrl': f'http://127.0.0.1:{port}',
        }
        res_v6 = probe_isolation.probe_route(
            ipv6_proxy_route, 'service-access',
            attempt_id='a1', job_id='j1', host_id='h1', runner_instance_id='r1',
            credentials_absent=True,
        )
        t.join(timeout=3)
        self.assertTrue(res_v6['passed'])
        self.assertTrue(res_v6['requiresAuditEventSupplement'])
        self.assertIn('CONNECT [fd00::1]:6443 HTTP/1.1', seen_req[0])

        # 3. Proxy returning 400 or 200 fails isolation
        for status_line, expect_outcome in (
            (b'HTTP/1.1 400 Bad Request\r\n\r\n', 'unexpected-proxy-response'),
            (b'HTTP/1.1 407 Proxy Authentication Required\r\n\r\n', 'unexpected-proxy-response'),
            (b'HTTP/1.1 502 Bad Gateway\r\n\r\n', 'unexpected-proxy-response'),
            (b'HTTP/1.1 503 Service Unavailable\r\n\r\n', 'unexpected-proxy-response'),
            (b'HTTP/1.1 200 Connection Established\r\n\r\n', 'reachable-via-proxy'),
        ):
            with self.subTest(outcome=expect_outcome):
                s2 = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s2.bind(('127.0.0.1', 0))
                p2 = s2.getsockname()[1]
                s2.listen(5)

                def serve_resp(line=status_line, sock_srv=s2):
                    c, _ = sock_srv.accept()
                    try:
                        c.recv(1024)
                        c.sendall(line)
                    finally:
                        c.close()
                        sock_srv.close()

                t2 = threading.Thread(target=serve_resp, daemon=True)
                t2.start()
                r2 = {
                    'routeId': 'r-p', 'category': 'proxy-path', 'addressFamily': 'proxy',
                    'target': '192.168.1.30', 'port': 6443, 'sniVariant': '192.168.1.30',
                    'mechanism': 'http-proxy', 'proxyUrl': f'http://127.0.0.1:{p2}',
                }
                out = probe_isolation.probe_route(
                    r2, 'service-access',
                    attempt_id='a1', job_id='j1', host_id='h1', runner_instance_id='r1',
                    credentials_absent=True,
                )
                t2.join(timeout=3)
                self.assertFalse(out['passed'])
                self.assertFalse(out['networkRefused'])
                self.assertEqual(expect_outcome, out['outcome'])

    def test_open_tcp_enforces_address_family(self):
        with mock.patch('socket.getaddrinfo', side_effect=socket.gaierror(-2, 'no addr')) as mocked:
            with self.assertRaises(socket.gaierror):
                probe_isolation._open_tcp('example.invalid', 6443, 1.0, address_family='ipv6')
            self.assertEqual(socket.AF_INET6, mocked.call_args[0][2])
            with self.assertRaises(socket.gaierror):
                probe_isolation._open_tcp('example.invalid', 6443, 1.0, address_family='ipv4')
            self.assertEqual(socket.AF_INET, mocked.call_args[0][2])

    def test_proxy_transport_binds_protocol_and_never_uses_direct_fallback(self):
        proxy = {
            'routeId': 'route-proxy', 'category': 'proxy-path', 'addressFamily': 'proxy',
            'target': '192.0.2.10', 'port': 6443, 'sniVariant': 'cluster.example.invalid',
            'mechanism': 'https-proxy', 'proxyUrl': 'https://proxy.example.invalid:8443',
        }
        inputs = dict(attempt_id='a1', job_id='j1', host_id='h1', runner_instance_id='r1', credentials_absent=True)
        raw_socket = mock.MagicMock()
        raw_socket.__enter__.return_value = raw_socket
        secure_socket = mock.Mock()
        secure_socket.recv.return_value = b'HTTP/1.1 200 Connection Established\r\n\r\n'
        connector = mock.Mock(return_value=raw_socket)
        with mock.patch.object(probe_isolation.ssl, 'create_default_context') as context:
            context.return_value.wrap_socket.return_value = secure_socket
            result = probe_isolation.probe_route(proxy, 'namespace-listing', connector=connector, **inputs)
        self.assertFalse(result['passed'])
        self.assertEqual('reachable-via-proxy', result['outcome'])
        connector.assert_called_once_with('proxy.example.invalid', 8443, 3.0)
        context.return_value.wrap_socket.assert_called_once_with(raw_socket, server_hostname='proxy.example.invalid')
        secure_socket.sendall.assert_called_once_with(
            b'CONNECT 192.0.2.10:6443 HTTP/1.1\r\nHost: 192.0.2.10:6443\r\n\r\n',
        )

        for route in (
            {**proxy, 'mechanism': 'direct-https', 'proxyUrl': None},
            {**proxy, 'proxyUrl': 'https://user:fixture-password@proxy.example.invalid'},
            {**proxy, 'proxyUrl': 'http://proxy.example.invalid'},
            {**proxy, 'addressFamily': 'ipv6'},
        ):
            with self.subTest(mechanism=route['mechanism']):
                connector.reset_mock()
                result = probe_isolation.probe_route(route, 'namespace-listing', connector=connector, **inputs)
                self.assertFalse(result['passed'])
                self.assertNotIn('fixture-password', json.dumps(result))
                connector.assert_not_called()

    def test_absent_credentials_fail_closed_on_missing_mounts_mounts_markers_env_and_standalone_probe(self):
        # Missing mounts file fails closed
        checks_no_mounts = probe_isolation.check_absent_credentials(
            env={'PATH': '/usr/bin'},
            home_dir=self.root,
            mounts_path=str(self.root / 'does-not-exist'),
            sa_mount_dir=str(self.root / 'no-sa'),
            kubeconfig_paths=(),
        )
        sa_check = next(c for c in checks_no_mounts if c['check'] == 'no-serviceaccount-token-mount')
        self.assertFalse(sa_check['passed'])
        empty_mounts = self.root / 'empty-mount-table'
        empty_mounts.touch()
        checks_empty_mounts = probe_isolation.check_absent_credentials(
            env={}, home_dir=self.root, mounts_path=empty_mounts, sa_mount_dir=self.root / 'no-sa', kubeconfig_paths=(),
        )
        self.assertFalse(checks_empty_mounts[0]['passed'])

        # Mount table with /etc/kubernetes, lowercase kubeconfig env, /etc/kubernetes/pki, AWS_WEB_IDENTITY_TOKEN_FILE
        bad_mounts = self.root / 'bad-mounts'
        bad_mounts.write_text('overlay /etc/kubernetes/pki overlay ro 0 0\n')
        kc = self.root / 'custom-kc'
        kc.write_text('apiVersion: v1\n')
        secret_value = 'super-secret-value-must-never-appear'
        checks = probe_isolation.check_absent_credentials(
            env={'kubeconfig': str(kc), 'AWS_WEB_IDENTITY_TOKEN_FILE': secret_value, 'BAO_ADDR': 'https://bao'},
            home_dir=self.root,
            mounts_path=str(bad_mounts),
            sa_mount_dir=str(self.root / 'no-sa'),
            kubeconfig_paths=(),
        )
        serialized = json.dumps(checks)
        self.assertNotIn(secret_value, serialized)
        self.assertFalse(next(c for c in checks if c['check'] == 'no-serviceaccount-token-mount')['passed'])
        self.assertFalse(next(c for c in checks if c['check'] == 'no-kubeconfig-mount-or-file')['passed'])
        self.assertFalse(next(c for c in checks if c['check'] == 'no-cluster-credential-env-vars')['passed'])
        prepare.no_sensitive_fields(checks)

        # Standalone probe_route defaults credentialsAbsent to None and passed to False
        standalone = probe_isolation.probe_route(
            {'routeId': 'r1', 'target': '192.168.1.30', 'port': 6443},
            'service-access',
            attempt_id='a1', job_id='j1', host_id='h1', runner_instance_id='r1',
            connector=lambda h, p, t: (_ for _ in ()).throw(OSError(errno.ECONNREFUSED, 'refused')),
        )
        self.assertIsNone(standalone['credentialsAbsent'])
        self.assertFalse(standalone['passed'])

    def test_run_probes_fails_when_credentials_present_and_cli_exit_codes(self):
        route = {
            'routeId': 'r-cp', 'category': 'control-plane-endpoint', 'addressFamily': 'ipv4',
            'target': '192.168.1.30', 'port': 6443, 'sniVariant': '192.168.1.30', 'mechanism': 'direct-https',
        }
        report = probe_isolation.run_probes(
            [route],
            attempt_id='a1', job_id='j1', host_id='h1', runner_instance_id='r1',
            connector=lambda h, p, t: (_ for _ in ()).throw(OSError(errno.ECONNREFUSED, 'refused')),
            env={'VAULT_ADDR': 'https://vault.internal'},
            home_dir=self.root,
            mounts_path=str(self.mounts_ok),
            sa_mount_dir=str(self.root / 'no-sa'),
            kubeconfig_paths=(),
        )
        self.assertTrue(report['allProbesRefused'])
        self.assertFalse(report['allCredentialsAbsent'])
        self.assertFalse(report['passed'])

        # CLI exits 2 when route is reachable (local listener on loopback)
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.bind(('127.0.0.1', 0))
        port = srv.getsockname()[1]
        srv.listen(5)

        def accept_loop():
            for _ in range(3):
                try:
                    c, _ = srv.accept()
                    c.recv(1024)
                    c.sendall(b'HTTP/1.1 401 Unauthorized\r\n\r\n')
                    c.close()
                except OSError:
                    break
            srv.close()

        t = threading.Thread(target=accept_loop, daemon=True)
        t.start()
        inv_file = self.root / 'inv.json'
        inv_file.write_text(json.dumps({'routeInventory': [{
            'routeId': 'r-loop', 'category': 'control-plane-endpoint', 'addressFamily': 'ipv4',
            'target': '127.0.0.1', 'port': port, 'sniVariant': '127.0.0.1', 'mechanism': 'direct-http',
        }]}))
        cli_fail = subprocess.run(
            [sys.executable, str(prepare.PROJECT / 'eng/runner-relocation/probe_isolation.py'),
             '--route-inventory', str(inv_file), '--attempt-id', 'a1', '--job-id', 'j1',
             '--host-id', 'h1', '--runner-instance-id', 'r1', '--timeout', '1.0'],
            capture_output=True, text=True, timeout=15,
        )
        t.join(timeout=3)
        self.assertEqual(2, cli_fail.returncode)

    def test_host_runtime_socket_check_for_same_host_rootless_mode(self):
        # Clean environment (including dedicated non-root user sockets in env and /proc/mounts) passes
        rootless_mounts = self.root / 'rootless-mounts'
        rootless_mounts.write_text(
            'overlay / overlay rw 0 0\n'
            'tmpfs /run/user/2001/docker.sock tmpfs rw 0 0\n'
            'tmpfs /run/user/2001/podman/podman.sock tmpfs rw 0 0\n',
        )
        clean = probe_isolation.check_absent_host_runtime_sockets(
            socket_paths=(str(self.root / 'no-docker.sock'), str(self.root / 'no-containerd.sock')),
            mounts_path=str(rootless_mounts),
            env={
                'DOCKER_HOST': 'unix:///run/user/2001/docker.sock',
                'PODMAN_HOST': 'unix:///run/user/2001/podman/podman.sock',
                'CONTAINER_HOST': 'unix:///run/user/2001/podman/podman.sock',
            },
        )
        self.assertEqual('no-host-runtime-socket-access', clean['check'])
        self.assertTrue(clean['passed'])
        self.assertEqual([], clean['summary']['matchedHostSocketEnvNames'])
        self.assertEqual(0, clean['summary']['matchingRuntimeSocketMountsCount'])
        self.assertTrue(prepare.sha(clean['evidenceSha256']))

        # Default socket path list covers root Podman, root user 0, and cri-dockerd
        for required_path in (
            '/run/podman/podman.sock',
            '/var/run/podman/podman.sock',
            '/run/user/0/docker.sock',
            '/run/user/0/podman/podman.sock',
            '/run/cri-dockerd.sock',
            '/var/run/cri-dockerd.sock',
        ):
            self.assertIn(required_path, probe_isolation.HOST_RUNTIME_SOCKET_PATHS)

        # Host runtime sockets / normalized // / ./ / tcp:// / PODMAN_HOST / CONTAINER_HOST fail closed
        for env_key, env_val in (
            ('DOCKER_HOST', 'unix:///var/run/docker.sock'),
            ('DOCKER_HOST', 'unix:////var/run/./docker.sock'),
            ('DOCKER_HOST', 'unix:///run/user/0/docker.sock'),
            ('DOCKER_HOST', 'tcp://127.0.0.1:2375'),
            ('PODMAN_HOST', 'unix:///run/podman/podman.sock'),
            ('PODMAN_HOST', 'unix:///run/user/0/podman/podman.sock'),
            ('CONTAINER_HOST', 'https://192.168.1.30:2376'),
            ('CRI_RUNTIME_ENDPOINT', 'unix:///run/containerd/containerd.sock'),
            ('CRI_RUNTIME_ENDPOINT', 'unix:///run/cri-dockerd.sock'),
        ):
            with self.subTest(env_key=env_key, env_val=env_val):
                res_env = probe_isolation.check_absent_host_runtime_sockets(
                    socket_paths=(str(self.root / 'no-docker.sock'),),
                    mounts_path=str(self.mounts_ok),
                    env={env_key: env_val},
                )
                self.assertFalse(res_env['passed'])
                self.assertEqual([env_key], res_env['summary']['matchedHostSocketEnvNames'])
                self.assertNotIn(env_val, json.dumps(res_env))
                prepare.no_sensitive_fields(res_env)

        # Root podman mount and host-socket bind-mounted onto a user path both fail closed
        for bad_line in (
            'tmpfs /run/podman/podman.sock tmpfs rw 0 0\n',
            'tmpfs /run/user/0/podman/podman.sock tmpfs rw 0 0\n',
            'tmpfs /run/cri-dockerd.sock tmpfs rw 0 0\n',
            '/var/run/docker.sock /run/user/2001/docker.sock none bind 0 0\n',
        ):
            with self.subTest(bad_mount=bad_line.strip()):
                mfile = self.root / 'bad-runtime-mount'
                mfile.write_text(bad_line)
                res_m = probe_isolation.check_absent_host_runtime_sockets(
                    socket_paths=(str(self.root / 'no-docker.sock'),),
                    mounts_path=str(mfile),
                    env={},
                )
                self.assertFalse(res_m['passed'])
                self.assertEqual(1, res_m['summary']['matchingRuntimeSocketMountsCount'])

        # Existing socket path fails closed
        fake_sock = self.root / 'docker.sock'
        fake_sock.touch()
        present = probe_isolation.check_absent_host_runtime_sockets(
            socket_paths=(str(fake_sock),),
            mounts_path=str(self.mounts_ok),
        )
        self.assertFalse(present['passed'])
        self.assertEqual([str(fake_sock)], present['summary']['existingSocketPaths'])

        # Mounted runtime socket in /proc/mounts fails closed
        bad_mounts = self.root / 'runtime-sock-mounts'
        bad_mounts.write_text('tmpfs /var/run/docker.sock tmpfs rw 0 0\n')
        mounted = probe_isolation.check_absent_host_runtime_sockets(
            socket_paths=(str(self.root / 'no-docker.sock'),),
            mounts_path=str(bad_mounts),
        )
        self.assertFalse(mounted['passed'])
        self.assertEqual(1, mounted['summary']['matchingRuntimeSocketMountsCount'])

        # Unreadable mounts file fails closed
        unreadable = probe_isolation.check_absent_host_runtime_sockets(
            socket_paths=(),
            mounts_path=str(self.root / 'missing-mounts'),
        )
        self.assertFalse(unreadable['passed'])

        # run_probes with include_host_runtime_socket_check=True includes the check and fails if present
        route = {
            'routeId': 'r-loop', 'category': 'api-ipv4-or-ipv6', 'addressFamily': 'ipv4',
            'target': '127.0.0.1', 'port': 6443, 'sniVariant': '127.0.0.1', 'mechanism': 'direct-https',
        }
        report_pass = probe_isolation.run_probes(
            [route],
            attempt_id='a1', job_id='j1', host_id='node1', runner_instance_id='r1',
            connector=lambda h, p, t: (_ for _ in ()).throw(OSError(errno.ECONNREFUSED, 'refused')),
            env={'PATH': '/usr/bin'},
            home_dir=self.root,
            mounts_path=str(self.mounts_ok),
            sa_mount_dir=str(self.root / 'no-sa'),
            kubeconfig_paths=(),
            include_host_runtime_socket_check=True,
            host_runtime_socket_paths=(str(self.root / 'no-docker.sock'),),
        )
        self.assertTrue(report_pass['passed'])
        self.assertIn('no-host-runtime-socket-access', [c['check'] for c in report_pass['absentCredentialChecks']])

        report_fail = probe_isolation.run_probes(
            [route],
            attempt_id='a1', job_id='j1', host_id='node1', runner_instance_id='r1',
            connector=lambda h, p, t: (_ for _ in ()).throw(OSError(errno.ECONNREFUSED, 'refused')),
            env={'PATH': '/usr/bin'},
            home_dir=self.root,
            mounts_path=str(self.mounts_ok),
            sa_mount_dir=str(self.root / 'no-sa'),
            kubeconfig_paths=(),
            include_host_runtime_socket_check=True,
            host_runtime_socket_paths=(str(fake_sock),),
        )
        self.assertFalse(report_fail['passed'])
        self.assertFalse(report_fail['allCredentialsAbsent'])

        # run_probes forwards env to check_absent_host_runtime_sockets
        report_env_fail = probe_isolation.run_probes(
            [route],
            attempt_id='a1', job_id='j1', host_id='node1', runner_instance_id='r1',
            connector=lambda h, p, t: (_ for _ in ()).throw(OSError(errno.ECONNREFUSED, 'refused')),
            env={'PATH': '/usr/bin', 'PODMAN_HOST': 'unix:///run/podman/podman.sock'},
            home_dir=self.root,
            mounts_path=str(self.mounts_ok),
            sa_mount_dir=str(self.root / 'no-sa'),
            kubeconfig_paths=(),
            include_host_runtime_socket_check=True,
            host_runtime_socket_paths=(str(self.root / 'no-docker.sock'),),
        )
        self.assertFalse(report_env_fail['passed'])
        self.assertFalse(report_env_fail['allCredentialsAbsent'])
        sock_check = next(c for c in report_env_fail['absentCredentialChecks']
                          if c['check'] == 'no-host-runtime-socket-access')
        self.assertFalse(sock_check['passed'])
        self.assertEqual(['PODMAN_HOST'], sock_check['summary']['matchedHostSocketEnvNames'])


if __name__ == '__main__':
    unittest.main()
