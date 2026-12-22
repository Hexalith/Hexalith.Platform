"""Offline role and wire controls, including actual TLS over memory BIOs."""
import datetime
import ipaddress
import ssl
import sys
import tempfile
import unittest
from dataclasses import asdict
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

import decision_fixtures
import enrollment
import keycloak_admin
import operator_service
import peers
import recovery
from enrollment_fixtures import RUN, simulation
from operator_service import _canonical, _parse, _require

PORT = 19101
ENDPOINT = f"https://127.0.0.1:{PORT}"


def _certificates(path):
    keys, certs = {}, {}
    now = datetime.datetime.now(datetime.UTC)
    for name in ("ca", "foreign", "operator", "gateway", "server", "unknown", "no-eku"):
        key = keys[name] = ec.generate_private_key(ec.SECP256R1())
        ca = name in ("ca", "foreign")
        subject = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, name)])
        builder = (x509.CertificateBuilder().subject_name(subject).public_key(key.public_key())
                   .serial_number(x509.random_serial_number()).not_valid_before(now - datetime.timedelta(minutes=1))
                   .not_valid_after(now + datetime.timedelta(hours=1))
                   .issuer_name(subject if ca else certs["ca"].subject)
                   .add_extension(x509.BasicConstraints(ca=ca, path_length=None), True))
        if not ca:
            builder = builder.add_extension(x509.SubjectAlternativeName(
                [x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]), False)
            if name != "no-eku":
                builder = builder.add_extension(x509.ExtendedKeyUsage([x509.ExtendedKeyUsageOID.SERVER_AUTH,
                                                                     x509.ExtendedKeyUsageOID.CLIENT_AUTH]), False)
        cert = certs[name] = builder.sign(key if ca else keys["ca"], hashes.SHA256())
        (path / name).write_bytes(cert.public_bytes(serialization.Encoding.PEM))
        (path / (name + ".key")).write_bytes(key.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    return {r: peers._spki(certs[r]) for r in ("server", "operator", "gateway")}


def _request(operation, resource=None, value=None):
    return {"Operation": operation, "RequestId": str(uuid4()), "Deadline": peers._now() + 30000,
            "RunId": RUN, "Resource": asdict(resource) if resource else None, "Value": value}


def _frame(request, extra=b""):
    data = _canonical(request)
    return (f"POST /registry HTTP/1.1\r\nHost: 127.0.0.1:{PORT}\r\nContent-Type: application/json\r\n"
            f"Connection: close\r\nContent-Length: {len(data)}\r\n".encode() + extra + b"\r\n" + data)


def _exchange(operator, path, role, frame):
    incoming, outgoing = ssl.MemoryBIO(), ssl.MemoryBIO()
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_verify_locations(cafile=path / "ca")
    context.load_cert_chain(path / role, path / (role + ".key"))
    client = context.wrap_bio(incoming, outgoing, server_hostname="127.0.0.1")
    connection = operator.connection(("127.0.0.1", PORT), ("127.0.0.1", 1))
    try:
        for _ in range(5):
            try:
                client.do_handshake()
                break
            except ssl.SSLWantReadError:
                incoming.write(connection.feed(outgoing.read()))
        client.write(frame)
        incoming.write(connection.feed(outgoing.read()))
        return client.read(32768)
    except ssl.SSLError:
        return b""


def wire_fixture():
    """Serve independent .NET TLS exchanges over anonymous pipes. Never bind a port."""
    path = Path(sys.argv[1])
    pins = _certificates(path)
    pins["recovery"] = peers._spki(x509.load_pem_x509_certificate((path / "unknown").read_bytes()))
    operator = peers.Operator(RUN, ENDPOINT, path / "ca", path / "operator", path / "operator.key", pins)
    # Translate only the static fixture window to the consuming process's clock.
    offset = datetime.datetime.now(datetime.UTC).replace(microsecond=0) - decision_fixtures.NOW
    utc = operator_service._utc
    with (patch.object(operator_service, "_utc", lambda instant: utc(instant + offset)),
          simulation(custody=path / "custody") as (first, _, _)):
        _require(enrollment.enroll(RUN, first.number))
        first.login()
        sys.stdout.buffer.write(b"1")
        sys.stdout.buffer.flush()
        # Independent selection, server selection + secret, direct read, observe/remove/observe.
        # Separate recovery identity checks both starts and replays the final observation.
        # The server also registers intent, creation and publication over TLS.
        for _ in range(14):
            channel = operator.connection(("127.0.0.1", PORT), ("127.0.0.1", 1))
            while not channel.done:
                incoming = sys.stdin.buffer.read1(65536)
                _require(incoming)
                sys.stdout.buffer.write(channel.feed(incoming))
                sys.stdout.buffer.flush()
        _require(enrollment.observe(first.resource).SessionsRevoked)


class PeerTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.pins = _certificates(self.path)
        self.operator = self.trust()

    def trust(self, ca="ca", endpoint=ENDPOINT, **pins):
        return peers.Operator(RUN, endpoint, self.path / ca, self.path / "operator",
                              self.path / "operator.key", self.pins | pins)

    def call(self, role, operation, resource=None, value=None, deny=False):
        request = _request(operation, resource, value)
        reply = _exchange(self.operator, self.path, role, _frame(request))
        if deny:
            self.assertTrue(reply == peers._DENIED)
            return
        header, data = reply.split(b"\r\n\r\n")
        self.assertTrue(header.startswith(b"HTTP/1.1 200 OK\r\n"))
        result = _parse(data)
        value = result.pop("Result")
        del request["Value"]
        self.assertTrue(result == request)
        return value

    def test_both_starts_recheck_selection_and_retired_record(self):
        with simulation() as (first, second, switch):
            for realm in (first, second):
                resource = realm.resource
                start = enrollment.enroll(RUN, realm.number).Selection
                for role in ("server", "gateway"):
                    self.assertTrue(self.call(role, "select") == asdict(start))
                self.assertTrue(self.call("server", "secret", resource) ==
                                {"Selection": asdict(start), "Secret": realm.handoff["secret"]})
                realm.login()
                self.assertTrue(self.call("server", "read", resource, realm.session) == _parse(realm.read().serialize()))
                self.call("server", "read", resource, str(uuid4()), deny=True)
                if realm is first:
                    self.assertFalse(self.call("server", "observe", resource)["GrantsRemoved"])
                    self.assertTrue(self.call("server", "remove", resource))
                    self.assertTrue(self.call("server", "observe", resource)["SessionsRevoked"])
                    self.call("gateway", "select", deny=True)
                    switch()
                else:
                    self.call("server", "secret", first.resource, deny=True)
                    self.call("server", "read", first.resource, deny=True)
                    self.assertTrue(self.call("server", "observe", first.resource)["GrantsRemoved"])
                    self.assertTrue(self.call("server", "remove", first.resource))
                    self.assertTrue(realm.read())

    def test_expiry_withholds_start_but_permits_fenced_revocation(self):
        with simulation() as (realm, _, _):
            self.assertTrue(enrollment.enroll(RUN, 1))
            realm.now += 4000
            self.call("server", "secret", realm.resource, deny=True)
            self.call("gateway", "select", deny=True)
            self.call("server", "read", realm.resource, deny=True)
            self.assertTrue(self.call("server", "remove", realm.resource))
            self.assertTrue(self.call("server", "observe", realm.resource)["SessionsRevoked"])

    def test_role_denials_precede_resource_access(self):
        with simulation() as (realm, _, _):
            self.assertTrue(enrollment.enroll(RUN, 1))
            realm.requests.clear()
            for operation in ("secret", "read", "remove", "observe", "enroll", "admin", "decision"):
                self.call("gateway", operation, realm.resource, deny=True)
            for operation in ("admin", "enroll", "decision"):
                self.call("server", operation, realm.resource, deny=True)
            self.assertFalse(realm.requests)

    def test_plaintext_foreign_ca_wrong_pin_and_role(self):
        request = _frame(_request("select"))
        with patch.object(enrollment, "selection") as read:
            self.operator.connection(("127.0.0.1", PORT), ("127.0.0.1", 1)).feed(request)
            for operator, role in [(self.trust(ca="foreign"), "server"),
                                   (self.trust(server="af"*32), "server"),
                                   (self.operator, "operator"), (self.operator, "unknown")]:
                self.assertNotIn(b"200 OK", _exchange(operator, self.path, role, request))
            read.assert_not_called()
        for endpoint in (ENDPOINT.replace("https", "http"), ENDPOINT + "/", ENDPOINT + "?x", "https://localhost:19101"):
            with self.assertRaisesRegex(ValueError, "^registry-unavailable$"):
                self.trust(endpoint=endpoint)
        with self.assertRaises(ValueError):
            self.trust(gateway=self.pins["server"])
        with self.assertRaises(ValueError):
            self.operator.connection(("127.0.0.1", PORT), ("192.0.2.1", 1))

    def test_pinned_leaf_requires_explicit_purpose(self):
        leaf = x509.load_pem_x509_certificate((self.path / "no-eku").read_bytes())
        pin = peers._spki(leaf)
        with patch.object(enrollment, "selection") as read:
            reply = _exchange(self.trust(gateway=pin), self.path, "no-eku", _frame(_request("select")))
            self.assertNotIn(b"200 OK", reply)
            read.assert_not_called()
        for name in ("no-eku", "ca"):
            with self.assertRaises(ValueError):
                peers.Operator(RUN, ENDPOINT, self.path / "ca", self.path / name, self.path / (name + ".key"),
                               self.pins | {"operator": peers._spki(x509.load_pem_x509_certificate(
                                   (self.path / name).read_bytes()))})

    def test_peer_deadline_stops_admin_before_request_and_restores_context(self):
        with simulation() as (first, _, _):
            self.assertTrue(enrollment.enroll(RUN, first.number))
            first.requests.clear()
            now = peers.time.monotonic()
            with patch.object(operator_service, "time") as clock:
                clock.monotonic.return_value = now

                def expire(host, port, timeout):
                    self.assertTrue(0 < timeout <= 1)
                    clock.monotonic.return_value = now + 2
                    return first

                with patch.object(keycloak_admin, "HTTPConnection", expire):
                    with self.assertRaises(ValueError):
                        peers._dispatch("server", RUN, _request("secret", first.resource), now + 1)
                self.assertFalse(first.requests)
                self.assertEqual(operator_service._deadline.get(), float("inf"))
            self.assertTrue(enrollment.remove(first.resource))

    def test_peer_deadline_stops_cleanup_provider_and_preserves_withdrawal(self):
        with simulation() as (first, _, _):
            self.assertTrue(enrollment.enroll(RUN, 1))
            now = peers.time.monotonic()
            with patch.object(operator_service, "time") as clock:
                clock.monotonic.return_value = now

                def expire(binding, action, label, identity=None):
                    if action == "revoke":
                        clock.monotonic.return_value = now + 2
                    return first.host.call(binding, action, label, identity)

                with patch.object(recovery, "_call", expire), self.assertRaises(ValueError):
                    peers._dispatch("server", RUN, _request("remove", first.resource), now + 1)
            self.assertTrue((enrollment._STATE / "1.withdrawing").exists())
            self.assertIsNone(first.read(False))
            self.assertEqual(recovery.service(), 0)
            self.assertTrue(enrollment.observe(first.resource).SessionsRevoked)

    def test_closed_http_and_deadline(self):
        request = _request("select")
        frames = [_frame(request, header + b": inert\r\n") for header in
                  (b"Forwarded", b"X-Forwarded-Proto", b"X-Client-Cert", b"Proxy-Authorization",
                   b"Content-Length", b"Authorization", b"Cookie", b"Traceparent")]
        frames += [_frame(request).replace(b"/registry", b"/%72egistry"),
                   _frame(request).replace(b"127.0.0.1", b"127.0.0.2"),
                   _frame(request | {"Deadline": peers._now() - 1}),
                   _frame(request | {"Deadline": peers._now() + 65000}),
                   _frame(request | {"Role": "server"}), _frame(request | {"Value": "unexpected"}),
                   _frame(request | {"Value": "x"*17000})]
        with patch.object(enrollment, "selection") as read:
            for frame in frames:
                self.assertTrue(_exchange(self.operator, self.path, "gateway", frame) == peers._DENIED)
            read.assert_not_called()
