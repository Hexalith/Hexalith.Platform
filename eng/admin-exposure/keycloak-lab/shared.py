"""Shared fixture only. Verify each SNI selection and continuity on the same socket address."""
import hashlib
import http.client
import socket
import ssl
import sys
import time

PUBLIC = 'login.example.test'
PRIVATE = 'admin.lan.test'
ADDRESS = '10.218.76.10'


def check_leaf(sock, name, expected):
    if (sock.getpeercert()['subjectAltName'] != (('DNS', name),)
            or hashlib.sha256(sock.getpeercert(binary_form=True)).hexdigest() != expected):
        raise RuntimeError('Unexpected fixture identity')


def public(path, host, fingerprint):
    client = http.client.HTTPSConnection(PUBLIC, context=ssl.create_default_context(cafile='/ca.pem'), timeout=5)
    try:
        client.connect()
        check_leaf(client.sock, PUBLIC, fingerprint)
        client.request('GET', path, headers={'Host': host})
        response = client.getresponse()
        return response.status, response.read()
    finally:
        client.close()


def check(public_hash, private_hash):
    for name in (PUBLIC, PRIVATE):
        if {row[4][0] for row in socket.getaddrinfo(name, 443, type=socket.SOCK_STREAM)} != {ADDRESS}:
            raise RuntimeError('Unexpected fixture destination')
    for _ in range(20):
        try:
            if public('/ping', PUBLIC, public_hash) != (200, b'OK'):
                raise RuntimeError('Public control unavailable')
            break
        except ConnectionRefusedError:
            time.sleep(0.25)
    else:
        raise RuntimeError('Edge unavailable')
    for host in (PUBLIC, PRIVATE):
        for path in ('/admin/', '/admin/realms', '/realms/master'):
            if public(path, host, public_hash)[0] not in (404, 421):
                raise RuntimeError('Unexpected public route')

    context = ssl.create_default_context(cafile='/ca.pem')
    context.hostname_checks_common_name = False
    for _ in range(24):
        with socket.create_connection((ADDRESS, 443), timeout=5) as raw:
            try:
                with context.wrap_socket(raw, server_hostname=PRIVATE) as tls:
                    if private_hash != 'contained':
                        check_leaf(tls, PRIVATE, private_hash)
                        return
            except (ConnectionResetError, ssl.SSLEOFError):
                if private_hash == 'excluded':
                    return
                raise
            except ssl.SSLError as error:
                if private_hash == 'contained' and 'UNRECOGNIZED_NAME' in error.reason:
                    if public('/ping', PUBLIC, public_hash) != (200, b'OK'):
                        raise RuntimeError('Public control lost during containment')
                    return
                raise
        # The file provider debounces configuration updates.
        time.sleep(0.25)
    raise RuntimeError('Private route still active')


if __name__ == '__main__':
    if sys.argv[0] != '/checks/shared.py' or len(sys.argv) != 3:
        sys.exit('Run through keycloak_https_lab.py')
    check(*sys.argv[1:])
