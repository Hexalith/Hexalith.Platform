"""Decode synthetic traffic on the Whisker-side veth without writing packet captures."""
import json
import socket
import struct
import time
from pathlib import Path

from wire import CLIENT, FIXTURE, HOSTS, REPORT, RESOLVER, decode, write_json

ETH_ALL = 3
SOL_PACKET, PACKET_STATISTICS = 263, 6
SO_TIMESTAMPNS = getattr(socket, "SO_TIMESTAMPNS", 35)  # Linux amd64
IFACE = "eth0"
PEERS = {CLIENT, FIXTURE}
LINK_SETUP_SECONDS = 4


class DnsStream:
    """Track one TCP direction. Fail closed if a capture gap cannot be decoded."""
    def __init__(self):
        self.base = None
        self.data = bytearray()
        self.pending = {}
        self.consumed = 0

    def segment(self, sequence, syn, payload, timestamp):
        if syn:
            base = (sequence + 1) & 0xFFFFFFFF
            if self.base not in (None, base):
                raise ValueError("dns-tcp-unexpected-syn")
            self.base = base
            sequence = base
        if not payload:
            return []
        if self.base is None:
            raise ValueError("dns-tcp-missing-syn")
        offset = (sequence - self.base) & 0xFFFFFFFF
        if offset + len(payload) > 65536 or len(self.pending) >= 128:
            raise ValueError("dns-tcp-stream-limit")
        if offset > len(self.data):
            if offset in self.pending:
                if self.pending[offset][0] != payload:
                    raise ValueError("dns-tcp-conflicting-retransmission")
            else:
                self.pending[offset] = (payload, timestamp)
            return []
        emit = self.append(offset, payload, timestamp)
        while self.pending and (first := min(self.pending)) <= len(self.data):
            segment, stamp = self.pending.pop(first)
            emit.extend(self.append(first, segment, max(stamp, timestamp)))
        return emit

    def append(self, offset, payload, timestamp):
        overlap = min(len(self.data) - offset, len(payload))
        if self.data[offset:offset + overlap] != payload[:overlap]:
            raise ValueError("dns-tcp-conflicting-retransmission")
        self.data.extend(payload[overlap:])
        emit = []
        while len(self.data) >= self.consumed + 2:
            length, = struct.unpack_from("!H", self.data, self.consumed)
            if length < 12:
                raise ValueError("dns-tcp-short-message")
            start = self.consumed + 2
            end = start + length
            if end > len(self.data):
                break
            emit.append((bytes(self.data[start:end]), timestamp))
            self.consumed = end
        return emit

    def complete(self):
        return not self.pending and self.consumed == len(self.data)


class Capture:
    def __init__(self):
        self.events = []
        self.streams = {}
        self.errors = set()

    def record(self, **event):
        if len(self.events) >= 256:
            raise ValueError("capture-event-limit")
        self.events.append(event)

    def packet(self, data, stamped_ns):
        try:
            self._packet(data, stamped_ns)
        except (ValueError, struct.error) as error:
            # Never persist arbitrary names, peers, or payloads from a refused packet.
            self.errors.add(str(error) if type(error) is ValueError else "malformed-packet")

    def _packet(self, data, stamped_ns):
        if len(data) < 14:
            raise ValueError("short-ethernet-frame")
        ether, = struct.unpack_from("!H", data, 12)
        body = data[14:]
        if ether == 0x0806:
            if len(body) < 28 or body[:6] != b"\x00\x01\x08\x00\x06\x04":
                raise ValueError("invalid-arp-frame")
            arp_source, arp_target = socket.inet_ntoa(body[14:18]), socket.inet_ntoa(body[24:28])
            if arp_target not in PEERS or arp_source not in PEERS | {"0.0.0.0"}:
                raise ValueError("unexpected-arp-peer")
            return
        if ether != 0x0800 or len(body) < 20 or body[0] >> 4 != 4:
            raise ValueError("unexpected-ethernet-frame")
        ihl = (body[0] & 15) * 4
        size, = struct.unpack_from("!H", body, 2)
        flags, = struct.unpack_from("!H", body, 6)
        if ihl < 20 or not ihl <= size <= len(body) or flags & 0x3FFF:
            raise ValueError("invalid-or-fragmented-ipv4-packet")
        src, dst = socket.inet_ntoa(body[12:16]), socket.inet_ntoa(body[16:20])
        if {src, dst} != PEERS:
            raise ValueError("unexpected-ip-peer")
        transport = body[9]
        payload = body[ihl:size]
        sport, dport = struct.unpack_from("!HH", payload)
        endpoint = {"src": src, "dst": dst, "sport": sport, "dport": dport}
        fixture_port, client_port = (dport, sport) if src == CLIENT else (sport, dport)
        if transport == 17:
            if fixture_port != 53 or client_port < 1024:
                raise ValueError("unexpected-udp-endpoint")
            length, = struct.unpack_from("!H", payload, 4)
            if length != len(payload) or length < 8:
                raise ValueError("invalid-udp-length")
            self.record(kind="dns", transport="udp", at_ns=stamped_ns, **endpoint, **decode(payload[8:]))
            return
        if transport != 6 or len(payload) < 20:
            raise ValueError("unexpected-ip-protocol")
        offset = (payload[12] >> 4) * 4
        if not 20 <= offset <= len(payload):
            raise ValueError("invalid-tcp-header")
        syn = bool(payload[13] & 2)
        initial_syn = syn and not payload[13] & 16
        if fixture_port == 53 and client_port >= 1024:
            key = (src, sport, dst, dport)
            if key not in self.streams:
                if len(self.streams) == 64:
                    raise ValueError("capture-stream-limit")
                self.streams[key] = DnsStream()
            seq, = struct.unpack_from("!I", payload, 4)
            for message, stamp in self.streams[key].segment(seq, syn, payload[offset:], stamped_ns):
                self.record(kind="dns", transport="tcp", at_ns=stamp, **endpoint, **decode(message))
        elif fixture_port == 7443 and client_port >= 1024:
            if initial_syn:
                if src != CLIENT:
                    raise ValueError("unexpected-grpc-connection-direction")
                self.record(kind="grpc-connect", at_ns=stamped_ns, **endpoint)
        elif client_port == 8080 and fixture_port >= 1024:
            if initial_syn:
                if src != FIXTURE:
                    raise ValueError("unexpected-http-connection-direction")
                self.record(kind="http-connect", at_ns=stamped_ns, **endpoint)
        else:
            raise ValueError("unexpected-tcp-endpoint")


def namespace_checks():
    ipv4_routes = [row.split() for row in Path("/proc/net/route").read_text().splitlines()[1:]]
    return {
        "only_lab_subnet_route": len(ipv4_routes) == 1
        and ipv4_routes[0][0:3] == [IFACE, "000200C0", "00000000"]
        and ipv4_routes[0][7] == "F8FFFFFF",
        "ipv6_disabled": all(
            Path(f"/proc/sys/net/ipv6/conf/{iface}/disable_ipv6").read_text().strip() == "1"
            for iface in ("all", "default", IFACE)
        ),
    }


def listening(port):
    for proc in ("/proc/net/tcp", "/proc/net/tcp6"):
        path = Path(proc)
        if path.exists() and any(
            row[1].endswith(f":{port:04X}") and row[3] == "0A"
            for line in path.read_text().splitlines()[1:] if (row := line.split())
        ):
            return True
    return False


def main():
    wire = Capture()
    report = REPORT
    # Docker's bridge can emit its own multicast during virtual link setup, even
    # when IPv6 is disabled on each endpoint. Keep Whisker stopped until after
    # setup and packet-capture activation. Do not filter frames once active.
    time.sleep(LINK_SETUP_SECONDS)
    # ETH_P_ALL retains unexpected frames as failures. No application sockets are opened here.
    with socket.socket(socket.AF_PACKET, socket.SOCK_RAW, 0) as sock:
        sock.setsockopt(socket.SOL_SOCKET, SO_TIMESTAMPNS, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 20)
        sock.settimeout(0.03)
        sock.bind((IFACE, ETH_ALL))
        active = time.time_ns()
        results = {
            **namespace_checks(),
            "resolver_contents_verified": Path("/etc/resolv.conf").read_text() == RESOLVER,
            "hosts_contents_verified": Path("/etc/hosts").read_text() == HOSTS,
            "capture_active": sock.getsockname()[:2] == (IFACE, ETH_ALL),
        }
        write_json(report / "observer-ready.json", {"checks": results, "at_ns": active})
        readiness_checked = 0
        ready = False
        end = None
        while True:
            if end is None and (report / "observe-until.json").exists():
                end = json.loads((report / "observe-until.json").read_text())["monotonic_ns"]
            try:
                data, ancillary, flags, _ = sock.recvmsg(65536, socket.CMSG_SPACE(16))
            except TimeoutError:
                if (end is not None and time.monotonic_ns() >= end) or (report / "stop-observer").exists():
                    break
            else:
                timestamp = next((raw for level, kind, raw in ancillary if
                                  level == socket.SOL_SOCKET and kind == SO_TIMESTAMPNS), None)
                if flags & (socket.MSG_TRUNC | socket.MSG_CTRUNC) or timestamp is None:
                    wire.errors.add("capture-missing-packet-or-timestamp")
                else:
                    seconds, nanos = struct.unpack("@ll", timestamp)
                    wire.packet(data, seconds * 1_000_000_000 + nanos)
                if wire.errors:
                    (report / "capture-error").touch()
                    break
                if end is not None and time.monotonic_ns() > end + 500_000_000:
                    wire.errors.add("capture-drain-deadline")
                    break
            now = time.monotonic()
            if not ready and now > readiness_checked:
                readiness_checked = now + 0.05
                if listening(8080):
                    write_json(report / "http-ready.json", {"at_ns": time.time_ns()})
                    ready = True
        packets, dropped = struct.unpack("=II", sock.getsockopt(SOL_PACKET, PACKET_STATISTICS, 8))
        if any(not stream.complete() for stream in wire.streams.values()):
            wire.errors.add("capture-incomplete-dns-stream")
        write_json(report / "observer.json", {
            "events": wire.events, "packets": packets, "drops": dropped,
            "errors": sorted(wire.errors), "stopped_ns": time.time_ns(),
        })


if __name__ == "__main__":
    main()
