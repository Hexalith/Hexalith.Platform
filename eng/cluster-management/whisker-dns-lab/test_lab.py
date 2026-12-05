"""Network-free tests of fixture wire behavior, observation and attribution."""
import copy
import socket
import struct
import unittest

from observer import Capture, DnsStream
from verdict import DEADLINE_CLOCK_TOLERANCE_NS, NOT_PROVEN, REQUIRED_PREFLIGHT, disposition
from wire import A, AAAA, CASES, CLIENT, CLIENT_CERT, FIXTURE, GOLDMANE, IN, MARKER, RPC, TXT, TXT_NAME, decode, encode_name, respond


def query(txid, name=GOLDMANE, qtype=A, qclass=IN):
    return struct.pack("!6H", txid, 0x0100, 1, 0, 0, 0) + encode_name(name) + struct.pack("!HH", qtype, qclass)


def frame(message, src=CLIENT, dst=FIXTURE, sport=40000, dport=53):
    udp = struct.pack("!4H", sport, dport, 8 + len(message), 0) + message
    ip = struct.pack("!BBHHHBBH", 0x45, 0, 20 + len(udp), 0, 0, 64, 17, 0)
    return bytes(12) + b"\x08\x00" + ip + socket.inet_aton(src) + socket.inet_aton(dst) + udp


def dns(data, at_ns, transport="udp", response=False):
    ep = {"src": CLIENT, "dst": FIXTURE, "sport": 40000, "dport": 53}
    if response:
        ep = {"src": FIXTURE, "dst": CLIENT, "sport": 53, "dport": 40000}
    return {"kind": "dns", "transport": transport, "at_ns": at_ns, **ep, **decode(data)}


def evidence(case, tcp=True):
    udp_query, tcp_query = query(10), query(357)
    events = [
        {"kind": "http-connect", "at_ns": 5, "src": FIXTURE, "dst": CLIENT, "sport": 44000, "dport": 8080},
        dns(query(12, GOLDMANE, AAAA), 6),
        dns(udp_query, 7),
        dns(respond(query(12, GOLDMANE, AAAA), case, "udp"), 8, response=True),
        dns(respond(udp_query, case, "udp"), 9, response=True),
    ]
    if tcp and case != "normal-udp":
        events += [dns(tcp_query, 10, "tcp")]
    if case == "truncated-udp":
        events += [dns(respond(tcp_query, case, "tcp"), 11, "tcp", True)]
    calls = []
    if case != "missing-tcp-answer":
        txt = query(15, TXT_NAME, TXT)
        events += [
            dns(txt, 12), dns(respond(txt, case, "udp"), 13, response=True),
            {"kind": "grpc-connect", "at_ns": 14, "src": CLIENT, "dst": FIXTURE, "sport": 41000, "dport": 7443},
        ]
        calls = [{"method": RPC, "at_ns": 15, "peer": CLIENT, "peer_port": 41000,
                  "address": FIXTURE, "port": 7443, "mtls": True, "client_identity": CLIENT_CERT,
                  "marker": MARKER}]
    return {
        "errors": [], "preflight": dict.fromkeys(REQUIRED_PREFLIGHT, True), "cleanup_verified": True,
        "capture": {"events": events, "packets": 30, "drops": 0, "errors": [], "stopped_ns": 21},
        "fixture": {"calls": calls, "errors": [], "stopped_ns": 22},
        "http": {"source_port": 44000, "attempted": True, "protocol": "http", "requested_ns": 4,
                 "get_started": True, "get_sent": True,
                 "completed_ns": 16, "status": 200 if calls else 500, "marker_matches": bool(calls)},
        "window": {"capture_active_ns": 1, "backend_start_ns": 2, "trigger_enabled_ns": 3,
                   "observation_deadline_ns": 20},
    }


class WireTests(unittest.TestCase):
    def test_primary_responses_match_matrix(self):
        question = query(31337)
        for case in CASES:
            with self.subTest(case=case):
                reply = decode(respond(question, case, "udp"))
                self.assertEqual(reply["id"], 31337)
                self.assertEqual(reply["tc"], case != "normal-udp")
                self.assertEqual(reply["addresses"], [FIXTURE] if case == "normal-udp" else [])
        self.assertEqual(decode(respond(question, "truncated-udp", "tcp"))["addresses"], [FIXTURE])
        self.assertIsNone(respond(question, "missing-tcp-answer", "tcp"))

    def test_ancillary_never_yields_an_address_or_tc(self):
        for case in CASES:
            for name, kind in ((GOLDMANE, AAAA), (TXT_NAME, TXT)):
                with self.subTest(case=case, qtype=kind):
                    reply = decode(respond(query(4, name, kind), case, "udp"))
                    self.assertFalse(reply["tc"])
                    self.assertEqual(reply["addresses"], [])
                    self.assertEqual(reply["rcode"], 0)

    def test_bad_question_does_not_get_an_answer(self):
        for packet in (query(1, "other.test."), query(1, qclass=3), query(1, qtype=255),
                       query(1)[:-1], struct.pack("!6H", 1, 256, 1, 0, 0, 0) + b"\xc0\x0c\x00\x01\x00\x01"):
            with self.subTest(packet=packet), self.assertRaises((ValueError, struct.error)):
                respond(packet, "normal-udp", "udp")

    def test_capture_decodes_only_synthetic_peer(self):
        sample = query(43)
        capture = Capture()
        capture.packet(frame(sample), 10)
        capture.packet(frame(respond(sample, "normal-udp", "udp"), FIXTURE, CLIENT, 53, 40000), 11)
        capture.packet(frame(sample, src="192.0.2.4"), 12)
        self.assertEqual(capture.events, [dns(sample, 10), dns(respond(sample, "normal-udp", "udp"), 11, response=True)])
        self.assertEqual(capture.errors, {"unexpected-ip-peer"})

    def test_tcp_framing_handles_splits_retransmission_and_wrap(self):
        message = query(42)
        payload = struct.pack("!H", len(message)) + message
        stream = DnsStream()
        self.assertEqual(stream.segment(2**32 - 3, True, b"", 3), [])
        self.assertEqual(stream.segment(1, False, payload[3:], 5), [])
        self.assertFalse(stream.complete())
        self.assertEqual(stream.segment(2**32 - 2, False, payload[:3], 6), [(message, 6)])
        self.assertEqual(stream.segment(1, False, payload[3:], 7), [])
        self.assertTrue(stream.complete())

    def test_tcp_capture_gap_unknown_syn_and_conflicting_retransmit_fail(self):
        stream = DnsStream()
        with self.assertRaisesRegex(ValueError, "missing-syn"):
            stream.segment(3, False, b"\x00", 3)
        stream.segment(1, True, b"", 1)
        stream.segment(2, False, b"\x00", 2)
        self.assertFalse(stream.complete())
        with self.assertRaisesRegex(ValueError, "conflicting-retransmission"):
            stream.segment(2, False, b"\x01", 3)


class VerdictTests(unittest.TestCase):
    def test_each_complete_case(self):
        for case in CASES:
            with self.subTest(case=case):
                outcome = disposition(case, evidence(case))
                self.assertTrue(outcome["pass"], outcome)
                self.assertEqual(outcome["verdict"], NOT_PROVEN)

    def test_preflight_requires_each_named_boolean(self):
        case = "truncated-udp"
        for key in REQUIRED_PREFLIGHT:
            with self.subTest(key=key):
                result = evidence(case)
                del result["preflight"][key]
                self.assertEqual(disposition(case, result)["reason"], "isolation-unverified")
                result["preflight"][key] = 1
                self.assertEqual(disposition(case, result)["reason"], "isolation-unverified")

    def test_missing_answer_can_pass_without_tcp_question_but_never_proves_fallback(self):
        outcome = disposition("missing-tcp-answer", evidence("missing-tcp-answer", tcp=False))
        self.assertTrue(outcome["pass"], outcome)
        self.assertFalse(outcome["tcp_question_observed"])
        self.assertEqual(outcome["verdict"], NOT_PROVEN)

    def test_incomplete_positive_is_not_proof(self):
        case = "truncated-udp"
        result = evidence(case)
        del result["capture"]["events"][6]
        self.assertFalse(disposition(case, result)["pass"])

    def test_transaction_ids_are_checked_separately(self):
        case = "truncated-udp"
        for index in (4, 6):
            result = evidence(case)
            result["capture"]["events"][index]["id"] += 1
            self.assertEqual(disposition(case, result)["reason"], "dns-query-reply-mismatch")

    def test_wrong_rpc_peer_is_inconclusive(self):
        result = evidence("truncated-udp")
        result["fixture"]["calls"][0]["peer_port"] = 41001
        self.assertEqual(disposition("truncated-udp", result)["reason"], "rpc-peer-address-mismatch")

    def test_wrong_resolver_peer_is_inconclusive(self):
        result = evidence("truncated-udp")
        result["capture"]["events"][6]["src"] = "192.0.2.4"
        self.assertEqual(disposition("truncated-udp", result)["reason"], "dns-peer")

    def test_reordered_or_late_evidence_is_inconclusive(self):
        result = evidence("truncated-udp")
        result["capture"]["events"][4], result["capture"]["events"][5] = (
            result["capture"]["events"][5], result["capture"]["events"][4])
        self.assertFalse(disposition("truncated-udp", result)["pass"])
        result = evidence("truncated-udp")
        result["http"]["completed_ns"] = 21
        self.assertFalse(disposition("truncated-udp", result)["pass"])

    def test_negative_rejects_complete_tcp_reply_or_http_success(self):
        result = evidence("missing-tcp-answer")
        modified = copy.deepcopy(result)
        modified["capture"]["events"].append(dns(respond(query(357), "truncated-udp", "tcp"), 11, "tcp", True))
        self.assertFalse(disposition("missing-tcp-answer", modified)["pass"])
        result["http"]["status"] = 200
        self.assertFalse(disposition("missing-tcp-answer", result)["pass"])

    def test_negative_allows_resolver_retries_but_not_an_unpaired_udp_exchange(self):
        case = "missing-tcp-answer"
        result = evidence(case)
        packet = query(401)
        result["capture"]["events"] += [dns(packet, 14), dns(respond(packet, case, "udp"), 15, response=True),
                                        dns(query(402), 17, "tcp")]
        self.assertTrue(disposition(case, result)["pass"])
        del result["capture"]["events"][-2]
        self.assertFalse(disposition(case, result)["pass"])

    def test_no_get_is_not_a_negative_control(self):
        case = "missing-tcp-answer"
        result = evidence(case)
        result["http"]["get_sent"] = False
        self.assertEqual(disposition(case, result)["reason"], "trigger-unverified")

    def test_negative_timeout_requires_consistent_deadline_evidence(self):
        case = "missing-tcp-answer"
        for fields, passes in (
            ({"status": None, "completed_ns": 19, "timed_out": True}, False),
            ({"status": None, "completed_ns": 21, "timed_out": True}, False),
            ({"status": None, "completed_ns": 21, "deadline_timeout_ns": 19}, False),
            ({"status": None, "completed_ns": 21, "deadline_timeout_ns": 22}, False),
            ({"status": None, "completed_ns": 21 + DEADLINE_CLOCK_TOLERANCE_NS, "deadline_timeout_ns": 20}, False),
            ({"status": None, "completed_ns": 21, "deadline_timeout_ns": 20}, True),
            ({"status": 500, "completed_ns": 21, "deadline_timeout_ns": 20}, False),
        ):
            with self.subTest(fields=fields):
                result = evidence(case)
                result["http"].update(fields)
                self.assertEqual(disposition(case, result)["pass"], passes)

    def test_capture_loss_or_unexpected_question_is_inconclusive(self):
        result = evidence("truncated-udp")
        modified = copy.deepcopy(result)
        modified["capture"]["drops"] = 1
        self.assertFalse(disposition("truncated-udp", modified)["pass"])
        result["capture"]["events"][1]["name"] = "different.test."
        self.assertFalse(disposition("truncated-udp", result)["pass"])


if __name__ == "__main__":
    unittest.main()
