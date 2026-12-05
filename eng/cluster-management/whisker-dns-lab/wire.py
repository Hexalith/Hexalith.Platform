"""Small, closed-scope DNS codec shared by the fixture and the wire observer."""
import ipaddress
import json
import struct
from pathlib import Path

CLIENT = "192.0.2.2"
FIXTURE = "192.0.2.3"
GOLDMANE = "goldmane.whisker.test."
TXT_NAME = "_grpc_config." + GOLDMANE
A, AAAA, TXT, IN = 1, 28, 16, 1
PRIMARY = (GOLDMANE, A, IN)
ANCILLARY = {(GOLDMANE, AAAA, IN), (TXT_NAME, TXT, IN)}
CASES = ("normal-udp", "truncated-udp", "missing-tcp-answer")
MARKER = "whisker-lab-synthetic-flow"
RPC = "/goldmane.Flows/List"
CLIENT_CERT = "whisker-lab-client"
RESOLVER = f"nameserver {FIXTURE}\noptions ndots:1 timeout:2 attempts:1\n"
HOSTS = "127.0.0.1 localhost\n"
TRIGGER = f"HTTP GET http://{CLIENT}:8080/flows"
REPORT = Path("/report")


def write_json(path, data):
    temporary = path.with_suffix(".writing")
    temporary.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
    temporary.replace(path)


def name_at(data, offset):
    labels = []
    end = None
    visited = set()
    while True:
        if offset >= len(data) or offset in visited or len(visited) >= 128:
            raise ValueError("invalid-dns-name")
        visited.add(offset)
        length = data[offset]
        offset += 1
        if not length:
            return ".".join(labels).lower() + ".", end or offset
        if length & 0xC0 == 0xC0 and offset < len(data):
            if end is None:
                end = offset + 1
            target = ((length & 0x3F) << 8) | data[offset]
            if target >= offset - 1:
                raise ValueError("invalid-dns-pointer")
            offset = target
        elif length <= 63 and offset + length <= len(data):
            label = data[offset:offset + length].decode("ascii").lower()
            if any(not (ch.isalnum() or ch in "-_") for ch in label):
                raise ValueError("invalid-dns-label")
            labels.append(label)
            offset += length
        else:
            raise ValueError("invalid-dns-label")


def encode_name(name):
    labels = name.rstrip(".").encode("ascii").split(b".")
    return b"".join(bytes((len(label),)) + label for label in labels) + b"\0"


def decode(data):
    if len(data) < 12:
        raise ValueError("short-dns-header")
    txid, flags, questions, answers, authority, additional = struct.unpack_from("!6H", data)
    if questions != 1 or flags & 0x7800:
        raise ValueError("unexpected-dns-header")
    name, offset = name_at(data, 12)
    types = struct.unpack_from("!HH", data, offset)
    question = (name, *types)
    if question != PRIMARY and question not in ANCILLARY:
        raise ValueError("unexpected-dns-question")
    offset += 4
    records = []
    for index in range(answers + authority + additional):
        rr_name, offset = name_at(data, offset)
        kind, rrclass, ttl, length = struct.unpack_from("!HHIH", data, offset)
        offset += 10
        end = offset + length
        if end > len(data):
            raise ValueError("short-dns-record")
        if index < answers:
            if (rr_name, kind, rrclass, length) != (GOLDMANE, A, IN, 4):
                raise ValueError("unexpected-dns-answer")
            address = str(ipaddress.IPv4Address(data[offset:end]))
            if address != FIXTURE:
                raise ValueError("unexpected-dns-answer-address")
            records.append(address)
        elif index < answers + authority or rr_name != "." or kind != 41:
            raise ValueError("unexpected-dns-record")
        offset = end
    if offset != len(data):
        raise ValueError("unexpected-dns-trailing-bytes")
    return {
        "id": txid, "response": bool(flags & 0x8000), "tc": bool(flags & 0x0200),
        "rcode": flags & 0xF, "name": name, "qtype": types[0], "qclass": types[1],
        "addresses": records,
    }


def respond(data, case, transport):
    query = decode(data)
    if query["response"] or query["tc"] or query["rcode"] or query["addresses"]:
        raise ValueError("invalid-dns-query")
    primary = (query["name"], query["qtype"], query["qclass"]) == PRIMARY
    if transport == "tcp" and (not primary or case == "normal-udp"):
        raise ValueError("unexpected-tcp-question")
    if transport == "tcp" and case == "missing-tcp-answer":
        return None
    truncated = primary and transport == "udp" and case != "normal-udp"
    complete = primary and not truncated
    flags = 0x8080 | (struct.unpack_from("!H", data, 2)[0] & 0x0100)
    if truncated:
        flags |= 0x0200
    question = encode_name(query["name"]) + struct.pack("!HH", query["qtype"], query["qclass"])
    answer = struct.pack("!HHHIH4s", 0xC00C, A, IN, 0, 4, ipaddress.IPv4Address(FIXTURE).packed)
    return struct.pack("!6H", query["id"], flags, 1, int(complete), 0, 0) + question + (answer if complete else b"")
