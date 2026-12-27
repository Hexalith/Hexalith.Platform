"""Fresh TLS connections inside a disposable Keycloak network namespace. No proxy or redirects."""
import http.client
import json
import socket
import ssl
import sys
import urllib.parse


class Loopback(http.client.HTTPSConnection):
    def connect(self):
        raw = socket.create_connection(('127.0.0.1', 8443), timeout=10)
        self.sock = self._context.wrap_socket(raw, server_hostname='server.lan.test')


def request(method, path, token=None, body=None, form=None):
    if method == 'probe':
        try:
            with socket.create_connection(('127.0.0.1', 8080), timeout=3):
                return [200, 'open']
        except ConnectionRefusedError:
            return [0, 'refused']
    headers = {}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    if form is not None:
        headers['Content-Type'] = 'application/x-www-form-urlencoded'
        body = urllib.parse.urlencode(form)
    elif body is not None:
        headers['Content-Type'] = 'application/json'
        body = json.dumps(body)
    client = Loopback('server.lan.test', 8443, context=ssl.create_default_context(cafile='/backend.pem'))
    client.request(method, path, body, headers)
    response = client.getresponse()
    content = response.read()
    return [response.status, json.loads(content) if content else None]


for line in sys.stdin:
    print(json.dumps(request(**json.loads(line))), flush=True)
