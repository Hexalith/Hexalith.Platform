# /// script
# requires-python = ">=3.11"
# dependencies = ["dnspython==2.8.0"]
# ///
"""Exercise real SmartDNS with a deterministic upstream. Never contact the real router."""
import argparse
import hashlib
import ipaddress
import re
import socket
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import dns.rrset

from lan_dns import BINARY, BOX, HOST, check_free, clients, inventory, render
from probe import answers, ask, excluded, private_pass, require

RECORDS = {
    "A": ["203.0.113.12", "203.0.113.14"],
    "AAAA": ["2001:db8::33"],
    "HTTPS": ["1 . ipv4hint=203.0.113.12 ipv6hint=2001:db8::33"],
    "MX": ["10 mail.example."],
    "TXT": ['"test-record"'],
    "PTR": ["forwarded.example."],
}


def reply(query):
    response = dns.message.make_response(query, recursion_available=True)
    question = query.question[0]
    kind = dns.rdatatype.to_text(question.rdtype)
    if question.name.labels[0] == b"missing":
        response.set_rcode(dns.rcode.NXDOMAIN)
    elif kind in RECORDS:
        values = ["203.0.113.17"] if question.name.is_subdomain(dns.name.from_text("load.test")) else RECORDS[kind]
        response.answer.append(dns.rrset.from_text(question.name, 120, "IN", kind, *values))
    return response


def serve(sock, stop, seen):
    sock.settimeout(0.1)
    while not stop.is_set():
        try:
            packet, addr = sock.recvfrom(4096)
        except TimeoutError:
            continue
        query = dns.message.from_wire(packet)
        seen.append((query.question[0].name, query.question[0].rdtype))
        sock.sendto(reply(query).to_wire(), addr)


def rss(pid):
    # Foreground single-process smartdns, not the Python generator or strace.
    return int(Path(f"/proc/{pid}/smaps_rollup").read_text().split("Rss:")[1].split()[0])


def exercise(names, server, port, upstream, denied, pid):
    seen = []
    stop = threading.Event()
    thread = threading.Thread(target=serve, args=(upstream, stop, seen))
    thread.start()

    def lookup(name, kind, tcp=False):
        return ask(name, kind, tcp, server, port)

    try:
        time.sleep(0.65)
        idle = rss(pid)
        private_pass(names, lookup)
        excluded(lambda name, kind, tcp: ask(name, kind, tcp, server, port, denied, 0.6))
        require(not seen, "local or denied query reached upstream")
        apex = next(n for n in names if n.count(".") == 1)
        controls = [(apex, "MX"), (apex, "TXT"), ("missing.test", "A"),
                    ("smartdns", "A"), ("smartdns", "PTR"), ("30.1.168.192.in-addr.arpa", "PTR")]
        for base in [*names, "unrelated.test"]:
            controls.extend(("child." + base, kind) for kind in ("A", "AAAA", "HTTPS"))
        for index, (name, kind) in enumerate(controls):
            query = dns.message.make_query(name, kind)
            expected = answers(reply(query))
            before = len(seen)
            for tcp in (False, True):
                require(answers(lookup(name, kind, tcp)) == expected, f"forwarding case {index} {kind}")
            require(len(seen) > before, f"cold miss {index}")
            if kind == "A" and expected[1]:
                require(len(seen) == before + 1, "cache miss for repeated A")
        print(f"{len(controls)} cold and repeated controls OK, positive A cache hit")
        before = len(seen)
        for i in range(1000):
            name = f"q{i}.load.test"
            result = lookup(name, "A")
            require(answers(result) == answers(reply(dns.message.make_query(name, "A"))), "load answer")
        time.sleep(0.25)
        warm = rss(pid)
        require(len(set(seen[before:])) == 1000, "load miss count")
        print(f"RSS idle={idle} KiB after 1000={warm} KiB")
        require(warm <= 32768, "RSS limit")
    finally:
        stop.set()
        thread.join()
        upstream.close()

    private_pass(names, lookup)
    try:
        failure = lookup("outage.test", "A")
    except dns.exception.Timeout:
        pass
    else:
        require(failure.rcode() == dns.rcode.SERVFAIL and not failure.answer, "outage did not fail")
    print("Disconnected upstream OK")


def check_trace(text, server, port, upstream):
    require("AF_INET6" not in text, "unexpected IPv6 destination")
    endpoint = re.compile(r'sin_port=htons\((\d+)\), sin_addr=inet_addr\("([^"]+)"\)')
    listener = f"<UDP:[{server}:{port}]>"
    clients = set()
    pending = {}
    destinations = set()
    for line in text.splitlines():
        # strace interleaves worker threads while a system call is pending.
        tid = line.split(maxsplit=1)[0]
        if "<unfinished ...>" in line:
            pending[tid] = line.partition("<unfinished ...>")[0]
            continue
        if " resumed>" in line:
            line = pending.pop(tid) + line.partition(" resumed>")[2]
        for value, address in endpoint.findall(line):
            peer = (address, int(value))
            if listener in line and "recvmsg(" in line:
                clients.add(peer)
            elif listener in line and "sendmsg(" in line and peer in clients:
                continue
            else:
                destinations.add(peer)
    require(destinations == {upstream}, "unexpected or missing upstream address or port")


def run(binary, names, lab):
    require(hashlib.sha256(binary.read_bytes()).hexdigest() == BINARY, "unapproved executable")
    server, router, denied, port = "127.0.0.1", "127.0.0.2", "127.0.0.3", 15553
    if lab:
        # Guard against accidental execution on a real LAN.
        require(socket.if_nameindex() == [(1, "lo")], "requires a loopback-only network namespace")
        server, router, denied, port = HOST, BOX, "127.0.0.1", 53
    with tempfile.TemporaryDirectory() as work, socket.socket(type=socket.SOCK_DGRAM) as upstream:
        upstream.bind((router, 53 if lab else 15554))
        check_free(server, port)
        for kind in (socket.SOCK_DGRAM, socket.SOCK_STREAM):
            with socket.socket(type=kind) as owner:
                owner.bind((server, port))
                try:
                    check_free(server, port)
                except OSError as exc:
                    require(exc.errno == 98 and owner.getsockname() == (server, port), "owner changed")
                else:
                    raise RuntimeError("busy socket accepted")
        print("Busy UDP and TCP refused")
        cidr = ipaddress.IPv4Network(server)
        networks = clients([str(cidr)], cidr) if lab else [cidr]
        config = Path(work) / "smartdns.conf"
        config.write_text(render(names, networks, f"{server}:{port}", "%s:%d" % upstream.getsockname()))
        trace = Path(work) / "trace"
        destination = upstream.getsockname()
        command = ["strace", "-D", "-f", "-yy", "-s", "0", "-o", str(trace),
                   "-e", "trace=connect,sendto,sendmsg,sendmmsg,recvmsg",
                   str(binary), "-f", "-p", "-", "-c", str(config)]
        with subprocess.Popen(command, cwd=work) as process:
            try:
                exercise(names, server, port, upstream, denied, process.pid)
            finally:
                process.terminate()
                process.wait(timeout=5)
        check_free(server, port)
        check_trace(trace.read_text(), server, port, destination)
        print("Only controlled upstream observed, sockets released")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("binary", type=Path)
    parser.add_argument("inventory")
    parser.add_argument("--namespace", action="store_true")
    args = parser.parse_args()
    run(args.binary.resolve(), inventory(args.inventory), args.namespace)
