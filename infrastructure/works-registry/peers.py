"""One private mTLS exchange per connection. No listening socket or admin route.

The protected run owner supplies a dedicated trust root, operator keypair,
distinct SPKI pins and the reserved IPv4 loopback endpoint. The caller pumps
encrypted bytes through feed(). Only this module sees authenticated plaintext.
"""
import hashlib
import re
import ssl
import time
from dataclasses import asdict

from cryptography import x509
from cryptography.x509.oid import ExtendedKeyUsageOID
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

import enrollment
import recovery
from operator_service import _budget, _canonical, _hash, _parse, _require, _uuid

_MAX = 16384
_DENIED = b"HTTP/1.1 403 Forbidden\r\nCache-Control: no-store\r\nConnection: close\r\nContent-Length: 0\r\n\r\n"


def _now():
    return time.time_ns() // 1_000_000


def _leaf_pin(certificate, purpose):
    _require(not certificate.extensions.get_extension_for_class(x509.BasicConstraints).value.ca
             and purpose in certificate.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value)
    return _spki(certificate)


def _spki(certificate):
    key = certificate.public_key().public_bytes(Encoding.DER, PublicFormat.SubjectPublicKeyInfo)
    return hashlib.sha256(key).hexdigest()


def _frame(port, data):
    # Closed HTTP/1.1 profile. Reject all extra (including proxy) headers,
    # duplicate lengths, alternate targets, pipelining and transfer encodings.
    header, separator, body = data.partition(b"\r\n\r\n")
    _require(len(header) <= 512 and len(body) <= _MAX)
    if not separator:
        return None
    prefix = (f"POST /registry HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nContent-Type: application/json\r\n"
              "Connection: close\r\nContent-Length: ").encode("ascii")
    _require(header.startswith(prefix))
    size = header.removeprefix(prefix)
    _require(re.fullmatch(rb"[1-9][0-9]{0,4}", size) and len(body) <= int(size) <= _MAX)
    return _parse(body) if len(body) == int(size) else None


def _dispatch(role, run, request, connection_end):
    deadline = request["Deadline"]
    _require(type(deadline) is int)
    remaining = deadline - _now()
    _require(0 < remaining <= 30000)
    with _budget(min(connection_end, time.monotonic() + remaining / 1000)):
        return _handle(role, run, request)


def _handle(role, run, request):
    operation = request["Operation"]
    _require(operation in {
        "gateway": ("select",),
        "server": ("select", "secret", "read", "remove", "observe", "stage", "created", "publish"),
        "recovery": ("remove-all", "observe-all"),
    }[role])
    _require(set(request) == {"Operation", "RequestId", "Deadline", "RunId", "Resource", "Value"}
             and _uuid(request["RunId"]) == run and _uuid(request["RequestId"]))
    deadline = request["Deadline"]
    _require(type(deadline) is int and 0 < deadline - _now() <= 30000)
    value = request["Value"]
    tracking = operation in ("stage", "created", "publish")
    if tracking:
        _require(type(value) is str and len(value) <= 78)
    else:
        _require(value is None or operation == "read" and _uuid(value))
    if operation == "select":
        _require(request["Resource"] is None)
        result = asdict(enrollment.selection(run))
    else:
        resource = enrollment.WorksRegistryResource(**request["Resource"])
        _require(resource.RunId == run and len({_uuid(v) for v in asdict(resource).values()}) == 3)
        if operation == "secret":
            start, secret = enrollment.confidential_bootstrap(resource)
            result = {"Selection": asdict(start), "Secret": secret}
        elif operation == "read":
            result = asdict(enrollment.read_registry_start(
                resource.EnrollmentId, resource.RealmInstance, value, run_id=run))
        elif tracking:
            recovery.track(resource, operation, value)
            result = True
        elif operation == "observe-all":
            result = asdict(recovery.observe_all(resource))
        elif operation == "remove-all":
            _require(recovery.remove_all(resource))
            result = True
        elif operation == "observe":
            result = asdict(enrollment.observe(resource))
        else:
            _require(enrollment.remove(resource))
            result = True
    payload = _canonical({k: v for k, v in request.items() if k != "Value"} | {"Result": result})
    _require(len(payload) <= _MAX and _now() < deadline)
    return (b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nCache-Control: no-store\r\n"
            b"Connection: close\r\nContent-Length: " + str(len(payload)).encode("ascii") + b"\r\n\r\n" + payload)


class Operator:
    """Trust and role assignment never come from request data or certificate names."""

    def __init__(self, run, endpoint, ca, certificate, key, pins):
        try:
            self.run = _uuid(run)
            self.port = int(endpoint.rsplit(":", 1)[1])
            _require(0 < self.port <= 65535 and self.port != 19090
                     and endpoint == f"https://127.0.0.1:{self.port}")
            roles = {"operator", "gateway", "server"}
            _require(set(pins) in (roles, roles | {"recovery"})
                     and len({_hash(v) for v in pins.values()}) == len(pins))
            leaf = x509.load_pem_x509_certificate(certificate.read_bytes())
            _require(_leaf_pin(leaf, ExtendedKeyUsageOID.SERVER_AUTH) == pins["operator"])
            self._roles = {pins[r]: r for r in pins if r != "operator"}
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.minimum_version = ssl.TLSVersion.TLSv1_3
            context.num_tickets = 0
            context.verify_mode = ssl.CERT_REQUIRED
            context.load_verify_locations(cafile=ca)
            context.load_cert_chain(certificate, key, password=lambda: b"")
            self._context = context
        except Exception:
            raise ValueError("registry-unavailable") from None

    def connection(self, local, remote):
        _require(local == ("127.0.0.1", self.port) and remote[0] == "127.0.0.1")
        return _Connection(self)


class _Connection:
    def __init__(self, owner):
        self._owner = owner
        self._end = time.monotonic() + 30
        self._input, self._output = ssl.MemoryBIO(), ssl.MemoryBIO()
        self._tls = owner._context.wrap_bio(self._input, self._output, server_side=True)
        self._data = b""
        self.done = False

    def feed(self, encrypted):
        try:
            _require(not self.done and time.monotonic() < self._end and len(encrypted) <= 65536)
            self._input.write(encrypted)
            self._tls.do_handshake()
            peer = x509.load_der_x509_certificate(self._tls.getpeercert(binary_form=True))
            role = self._owner._roles[_leaf_pin(peer, ExtendedKeyUsageOID.CLIENT_AUTH)]
            while True:
                block = self._tls.read(_MAX + 513)
                _require(block)
                self._data += block
                request = _frame(self._owner.port, self._data)
                if request is not None:
                    _require(not self._tls.pending() and time.monotonic() < self._end)
                    reply = _dispatch(role, self._owner.run, request, self._end)
                    _require(time.monotonic() < self._end and self._tls.write(reply) == len(reply))
                    self.done = True
                    break
        except ssl.SSLWantReadError:
            pass
        except Exception:
            if not self.done:
                self.done = True
                try:
                    self._tls.write(_DENIED)
                except ssl.SSLError:
                    pass
        return self._output.read()
