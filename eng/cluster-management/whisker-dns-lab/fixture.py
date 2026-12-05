"""Private deterministic DNS and mTLS Goldmane List fixture; also issues one trigger."""
import io
import json
import socket
import socketserver
import struct
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException, HTTPResponse
from pathlib import Path

import grpc

from observer import namespace_checks
from wire import CASES, CLIENT, CLIENT_CERT, FIXTURE, HOSTS, MARKER, REPORT, RESOLVER, RPC, respond, write_json

CERT = Path("/tls")


def varint(number):
    data = bytearray()
    while number > 127:
        data.append((number & 127) | 128)
        number >>= 7
    return bytes(data) + bytes((number,))


def integer(field, number):
    return varint(field << 3) + varint(number)


def field_bytes(field, data):
    return varint((field << 3) | 2) + varint(len(data)) + data


def list_result():
    # Calico v3.32.4 goldmane/proto/api.proto.
    # FlowListResult{meta, flows:[FlowResult{id, flow:Flow{key, start_time, end_time}}]}.
    meta = integer(1, 1) + integer(2, 1)
    key = field_bytes(1, MARKER.encode()) + field_bytes(2, b"whisker-lab") + integer(3, 1)
    key += field_bytes(4, b"whisker-lab-destination") + field_bytes(5, b"whisker-lab") + integer(6, 1)
    key += integer(7, 7443) + field_bytes(12, b"tcp") + integer(13, 1) + integer(14, 1)
    flow = field_bytes(1, key) + integer(2, 1_767_225_600) + integer(3, 1_767_225_615)
    return field_bytes(1, meta) + field_bytes(2, integer(1, 1) + field_bytes(2, flow))


def read_exact(sock, length):
    data = bytearray()
    while len(data) < length:
        chunk = sock.recv(length - len(data))
        if not chunk:
            raise ValueError("fixture-incomplete-tcp-dns")
        data.extend(chunk)
    return data


def remaining_time(deadline):
    remaining = (deadline - time.monotonic_ns()) / 1e9
    if remaining <= 0:
        raise TimeoutError
    return remaining


class DeadlineReader(io.RawIOBase):
    """Recompute the socket budget on each underlying HTTP header/body read."""

    def __init__(self, sock, deadline):
        self.sock, self.deadline = sock, deadline

    def makefile(self, mode):
        return io.BufferedReader(self)

    def readable(self):
        return True

    def readinto(self, buffer):
        self.sock.settimeout(remaining_time(self.deadline))
        return self.sock.recv_into(buffer)


class Fixture:
    def __init__(self, case):
        self.case = case
        self.stop = threading.Event()
        self.lock = threading.Lock()
        self.errors = set()
        self.calls = []

    def error(self, code):
        with self.lock:
            self.errors.add(code)

    def dns_reply(self, data, transport, peer):
        if peer[0] != CLIENT or peer[1] < 1024:
            raise ValueError("fixture-unexpected-dns-peer")
        return respond(data, self.case, transport)

    def list(self, request, context):
        auth = context.auth_context()
        expected_cn = CLIENT_CERT.encode()
        peer = context.peer().split(":")
        if (len(peer) != 3 or peer[:2] != ["ipv4", CLIENT] or not peer[2].isdecimal()
                or auth.get("transport_security_type") != [b"ssl"]
                or auth.get("x509_common_name") != [expected_cn]):
            self.error("fixture-unexpected-grpc-peer-or-certificate")
            context.abort(grpc.StatusCode.PERMISSION_DENIED, "fixture peer")
        with self.lock:
            if len(self.calls) >= 1:
                self.errors.add("fixture-extra-list")
                context.abort(grpc.StatusCode.RESOURCE_EXHAUSTED, "fixture allows one List")
            self.calls.append({
                "at_ns": time.time_ns(), "method": RPC, "peer": CLIENT, "peer_port": int(peer[2]),
                "address": FIXTURE, "port": 7443, "mtls": True,
                "client_identity": CLIENT_CERT, "marker": MARKER,
            })
        return list_result()

    def trigger(self, deadline):
        result = {"requested_ns": time.time_ns(), "attempted": True, "status": None,
                  "marker_matches": False, "protocol": "http", "get_started": False, "get_sent": False}
        try:
            # Numeric IPv4 socket with pinned source and destination. Never opens a DNS socket.
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as raw:
                raw.bind((FIXTURE, 0))
                result["source_port"] = raw.getsockname()[1]
                raw.settimeout(remaining_time(deadline))
                raw.connect((CLIENT, 8080))
                raw.settimeout(remaining_time(deadline))
                result["get_started"] = True
                raw.sendall(f"GET /flows HTTP/1.1\r\nHost: {CLIENT}:8080\r\nConnection: close\r\n\r\n".encode("ascii"))
                result["get_sent"] = True
                with HTTPResponse(DeadlineReader(raw, deadline), method="GET") as response:
                    response.begin()
                    result["status"] = response.status
                    body = response.read(65537)
                remaining_time(deadline)
                if len(body) > 65536:
                    self.error("fixture-http-body-limit")
                elif response.status == 200:
                    result["marker_matches"] = includes_marker(json.loads(body))
        except TimeoutError:
            if time.monotonic_ns() >= deadline:
                result["deadline_timeout_ns"] = time.time_ns()
            else:
                self.error("fixture-http-premature-timeout")
        except (OSError, ValueError, HTTPException):
            self.error("fixture-http-request-failed")
        result["completed_ns"] = time.time_ns()
        write_json(REPORT / "http.json", result)


def includes_marker(document):
    if isinstance(document, dict):
        return document.get("source_name") == MARKER or document.get("sourceName") == MARKER or any(
            includes_marker(value) for value in document.values()
        )
    if isinstance(document, list):
        return any(includes_marker(value) for value in document)
    return False


class DNSUDP(socketserver.BaseRequestHandler):
    def handle(self):
        data, sock = self.request
        fixture = self.server.fixture
        try:
            reply = fixture.dns_reply(data, "udp", self.client_address)
            sock.sendto(reply, self.client_address)
        except (ValueError, struct.error, OSError):
            fixture.error("fixture-unexpected-udp-query-or-io")


class DNSTCP(socketserver.BaseRequestHandler):
    def handle(self):
        fixture = self.server.fixture
        try:
            self.request.settimeout(2)
            length, = struct.unpack("!H", read_exact(self.request, 2))
            if length > 4096:
                raise ValueError("fixture-dns-length-limit")
            reply = fixture.dns_reply(read_exact(self.request, length), "tcp", self.client_address)
            if reply is None:
                # The connection stays open, even if the client deadline expires sooner than ours.
                fixture.stop.wait(12)
            else:
                self.request.sendall(struct.pack("!H", len(reply)) + reply)
        except (ValueError, struct.error, OSError):
            fixture.error("fixture-unexpected-tcp-query-or-io")


class TCPServer(socketserver.ThreadingTCPServer):
    daemon_threads = True


class OnlyList(grpc.ServerInterceptor):
    def __init__(self, fixture):
        self.fixture = fixture

    def intercept_service(self, continuation, details):
        if details.method != RPC:
            self.fixture.error("fixture-unexpected-grpc-method")
        return continuation(details)


def main(case):
    fixture = Fixture(case)
    credentials = grpc.ssl_server_credentials(
        (((CERT / "peer.key").read_bytes(), (CERT / "peer.crt").read_bytes()),),
        root_certificates=(CERT / "ca.crt").read_bytes(), require_client_auth=True,
    )
    with ThreadPoolExecutor(max_workers=2) as pool, \
            socketserver.ThreadingUDPServer((FIXTURE, 53), DNSUDP) as udp, TCPServer((FIXTURE, 53), DNSTCP) as tcp:
        server = grpc.server(pool, interceptors=(OnlyList(fixture),))
        server.add_generic_rpc_handlers((grpc.method_handlers_generic_handler("goldmane.Flows", {
            "List": grpc.unary_unary_rpc_method_handler(fixture.list),
        }),))
        if server.add_secure_port(f"{FIXTURE}:7443", credentials) != 7443:
            raise RuntimeError("fixture-grpc-not-bound")
        server.start()
        for listener in (udp, tcp):
            listener.fixture = fixture
            threading.Thread(target=listener.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        fixture_checks = {
            **namespace_checks(), "mtls_listener_bound": True, "dns_listeners_bound": True,
            "resolver_contents_verified": Path("/etc/resolv.conf").read_text() == RESOLVER,
            "hosts_contents_verified": Path("/etc/hosts").read_text() == HOSTS,
        }
        write_json(REPORT / "fixture-ready.json", {"checks": fixture_checks, "at_ns": time.time_ns()})
        request = None
        try:
            while not (REPORT / "stop-fixture").exists():
                if request is None and (REPORT / "trigger.json").exists():
                    deadline = json.loads((REPORT / "trigger.json").read_text())["monotonic_ns"]
                    request = threading.Thread(target=fixture.trigger, args=(deadline,), daemon=True)
                    request.start()
                time.sleep(0.01)
            if request is not None:
                request.join(timeout=1)
                if request.is_alive():
                    fixture.error("fixture-http-request-not-collected")
        finally:
            fixture.stop.set()
            for listener in (udp, tcp):
                listener.shutdown()
            server.stop(0).wait(timeout=1)
            write_json(REPORT / "fixture.json", {
                "calls": fixture.calls, "errors": sorted(fixture.errors), "stopped_ns": time.time_ns(),
            })


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=CASES)
    main(parser.parse_args().case)
