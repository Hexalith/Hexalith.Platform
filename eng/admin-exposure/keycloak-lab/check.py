"""Client inside the fixture bridge, never run against the shared server."""
import http.client
import json
import socket
import ssl
import sys
import time
import unittest

HOST = 'admin.lan.test'
PORT = 443 if '--shared-edge' in sys.argv else 9443
ORIGIN = 'https://admin.lan.test' + ('' if PORT == 443 else ':9443')


def request(path, headers=None, *, trust=True):
    context = ssl.create_default_context(cafile='/ca.pem' if trust else None)
    client = http.client.HTTPSConnection(HOST, PORT, context=context, timeout=5)
    try:
        client.request('GET', path, headers=headers or {})
        response = client.getresponse()
        return response.status, response.read()
    finally:
        client.close()


class Boundary(unittest.TestCase):
    def test_route(self):
        destinations = socket.getaddrinfo(HOST, PORT, type=socket.SOCK_STREAM)
        self.assertEqual({row[4][0] for row in destinations}, {'10.218.76.10'})
        for _ in range(20):
            try:
                status, _ = request('/')
                break
            except (ConnectionRefusedError, ConnectionResetError, ssl.SSLEOFError):
                time.sleep(0.5)
        else:
            self.fail('listener not ready')
        if mode == 'wrong-ca':
            self.assertIn(status, (301, 302, 307, 308))
            self.assertIn(request('/realms/master')[0], (500, 502))
            return
        if mode == 'excluded':
            self.assertEqual(status, 403)
            for path in ('/admin/master/console/', '/admin/realms', '/realms/master',
                         '/realms/master/.well-known/openid-configuration', '/resources/'):
                status, _ = request(path, {'X-Forwarded-For': '10.218.76.40', 'Forwarded': 'for=10.218.76.40'})
                self.assertEqual(status, 403)
            return
        self.assertIn(status, (301, 302, 307, 308))
        with self.assertRaises(ssl.SSLCertVerificationError):
            request('/', trust=False)
        self.assertEqual(request('/admin/realms')[0], 401)
        self.assertEqual(request('/realms/other')[0], 404)
        self.assertEqual(request('/admin/', {'Host': 'login.example.test'})[0], 404)
        status, data = request('/realms/master/.well-known/openid-configuration')
        self.assertEqual(status, 200)
        metadata = json.loads(data)
        self.assertEqual(metadata['issuer'], ORIGIN + '/realms/master')
        self.assertEqual(metadata['authorization_endpoint'], ORIGIN + '/realms/master/protocol/openid-connect/auth')


if __name__ == '__main__':
    if PORT == 443:
        sys.argv.remove("--shared-edge")
    if sys.argv[0] != '/checks/check.py' or sys.argv[1:] not in (['pilot'], ['excluded'], ['wrong-ca']):
        sys.exit('Run through keycloak_https_lab.py')
    mode = sys.argv.pop()
    unittest.main()
