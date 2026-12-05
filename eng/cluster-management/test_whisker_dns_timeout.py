"""Verify exact timeout, banner and transport boundaries without using DNS."""

import unittest

from whisker_dns_timeout import bound_dig_argv, is_dig_timeout, timeout_banner


ADDRESS = "192.0.2.53"
PORT = 53
QUESTION = "example.invalid."
VERSION = "9.18.39-0ubuntu0.24.04.9-Ubuntu"
BASE = f"-r @{ADDRESS} -p {PORT} -q {QUESTION} -c IN -t A +nosearch +noedns +nocookie +tries=1 +timeout=4"
UDP = (BASE + " +notcp +ignore").split()
TCP = (BASE + " +tcp").split()


def invoke(raw, stderr=b"", rc=9, transport="udp"):
    return is_dig_timeout(raw, stderr, rc, address=ADDRESS, port=PORT, question=QUESTION,
                          transport=transport, version=VERSION, arguments=UDP if transport == "udp" else TCP)


def transcript(args=UDP, diagnostic=None):
    diagnostic = diagnostic or f";; communications error to {ADDRESS}#{PORT}: timed out"
    return (f"{diagnostic}\n\n{timeout_banner(VERSION, args)}\n; (1 server found)\n"
            ";; global options: +cmd\n;; no servers could be reached\n").encode()


class DigTimeoutTests(unittest.TestCase):
    def test_exact_banner_and_no_banner_timeout(self):
        self.assertTrue(invoke(transcript()))
        self.assertTrue(invoke(f";; communications error to {ADDRESS}#{PORT}: timed out\n"
                               ";; no servers could be reached\n".encode()))

    def test_tcp_diagnostic_is_not_a_udp_result(self):
        for target in (f"{ADDRESS}#{PORT}", f"{ADDRESS}#{PORT}({ADDRESS})"):
            with self.subTest(target=target):
                diag = f";; Connection to {target} for {QUESTION} failed: timed out."
                with_banner = transcript(TCP, diag)
                no_banner = f"{diag}\n;; no servers could be reached\n".encode()
                for raw in (with_banner, no_banner):
                    self.assertTrue(invoke(raw, transport="tcp"))
                    self.assertFalse(invoke(raw))
        self.assertFalse(invoke(transcript(), transport="tcp"))
        # Bare communications error without a banner is UDP-only; TCP requires the exact TCP banner.
        bare_comm = f";; communications error to {ADDRESS}#{PORT}: timed out\n;; no servers could be reached\n".encode()
        self.assertTrue(invoke(bare_comm, transport="udp"))
        self.assertFalse(invoke(bare_comm, transport="tcp"))
        self.assertTrue(invoke(transcript(TCP), transport="tcp"))

    def test_tcp_parenthesized_address_rejects_mismatch_malformed_or_extra_output(self):
        good = (f";; Connection to {ADDRESS}#{PORT}({ADDRESS}) for {QUESTION} failed: timed out.\n"
                ";; no servers could be reached\n").encode()
        self.assertTrue(invoke(good, transport="tcp"))
        for raw in (
            good.replace(f"({ADDRESS})".encode(), b"(192.0.2.54)"),
            good.replace(f"{ADDRESS}#{PORT}(".encode(), b"192.0.2.54#53("),
            good.replace(f"({ADDRESS})".encode(), b"()"),
            good.replace(f"({ADDRESS})".encode(), f"({ADDRESS}".encode()),
            good.replace(f"({ADDRESS})".encode(), f" ({ADDRESS})".encode()),
            good.replace(f"({ADDRESS})".encode(), f"({ADDRESS}))".encode()),
            good.replace(f"({ADDRESS})".encode(), f"({QUESTION})".encode()),
            good.replace(b"#53(", b"#54("),
            good.replace(QUESTION.encode(), b"other.invalid."),
            good.replace(b"timed out.", b"connection refused."),
            good + b";; extra line\n",
            good + good,
            good[:-1],
            good + b"__S428_TCP_DONE__ 9\n",
        ):
            with self.subTest(raw=raw):
                self.assertFalse(invoke(raw, transport="tcp"))
        self.assertFalse(invoke(good, transport="udp"))
        self.assertFalse(invoke(good, stderr=b"unexpected diagnostic\n", transport="tcp"))
        self.assertFalse(invoke(good, rc=0, transport="tcp"))
        self.assertFalse(invoke(good, rc=1, transport="tcp"))

    def test_blank_line_layout_is_strict(self):
        udp_banner = transcript()
        udp_bare = f";; communications error to {ADDRESS}#{PORT}: timed out\n;; no servers could be reached\n".encode()
        tcp_bare = (f";; Connection to {ADDRESS}#{PORT}({ADDRESS}) for {QUESTION} failed: timed out.\n"
                    ";; no servers could be reached\n").encode()
        for transport, raw in (
            ("udp", b"\n" + udp_banner),
            ("udp", udp_banner + b"\n"),
            ("udp", udp_banner.replace(b"\n\n", b"\n", 1)),
            ("udp", udp_banner.replace(b"\n\n", b"\n\n\n", 1)),
            ("udp", udp_banner.replace(b"; (1 server found)\n", b"; (1 server found)\n\n")),
            ("udp", b"\n" + udp_bare),
            ("udp", udp_bare + b"\n"),
            ("udp", udp_bare.replace(b"\n;; no", b"\n\n;; no")),
            ("tcp", b"\n" + tcp_bare),
            ("tcp", tcp_bare + b"\n"),
            ("tcp", tcp_bare.replace(b"\n;; no", b"\n\n;; no")),
            ("tcp", transcript(TCP).replace(b"\n\n", b"\n", 1)),
        ):
            with self.subTest(transport=transport, raw=raw):
                self.assertFalse(invoke(raw, transport=transport))

    def test_parameter_types_ranges_and_argv_coherence_are_enforced(self):
        good_udp = transcript()
        good_tcp = (f";; Connection to {ADDRESS}#{PORT}({ADDRESS}) for {QUESTION} failed: timed out.\n"
                    ";; no servers could be reached\n").encode()
        base = dict(address=ADDRESS, port=PORT, question=QUESTION, transport="udp", version=VERSION, arguments=UDP)
        # Wrong types and out-of-range ports
        for overrides in (
            {"stdout": good_udp.decode()},
            {"stderr": ""},
            {"port": 0},
            {"port": 65536},
            {"port": True},
            {"port": "53"},
            {"address": ""},
            {"question": ""},
            {"arguments": tuple(UDP)},
            {"arguments": [123]},
        ):
            kwargs = {**base, "stdout": good_udp, "stderr": b"", "rc": 9, **overrides}
            with self.subTest(overrides=overrides):
                self.assertFalse(is_dig_timeout(**kwargs))
        # Mismatched transport, address, port, or question in arguments
        self.assertFalse(is_dig_timeout(good_udp, b"", 9, **{**base, "arguments": TCP}))
        self.assertFalse(is_dig_timeout(good_tcp, b"", 9, **{**base, "transport": "tcp", "arguments": UDP}))
        self.assertFalse(is_dig_timeout(good_udp, b"", 9, **{**base, "arguments": [a for a in UDP if a != "+ignore"]}))
        self.assertFalse(is_dig_timeout(good_udp, b"", 9, **{**base, "arguments": [a.replace(ADDRESS, "192.0.2.54") for a in UDP]}))
        self.assertFalse(is_dig_timeout(good_udp, b"", 9, **{**base, "arguments": [a if a != "53" else "54" for a in UDP]}))
        self.assertFalse(is_dig_timeout(good_udp, b"", 9, **{**base, "arguments": [a.replace(QUESTION, "other.invalid.") for a in UDP]}))

    def test_mismatch_and_unexpected_output_are_not_timeout(self):
        src = transcript()
        for raw in (
            src.replace(b"192.0.2.53", b"192.0.2.54", 1),
            src.replace(b"#53", b"#54", 1),
            src.replace(b"9.18.39", b"9.18.40"),
            src.replace(b" +notcp +ignore", b" +tcp"),
            src.replace(b" +tries=1", b" +tries=2"),
            src.replace(b"example.invalid.", b"other.invalid."),
            src.replace(b"; (1 server found)", b"; (2 servers found)"),
            src.replace(b"timed out", b"connection refused"),
            src.replace(b";; no servers could be reached\n", b";; unrelated\n"),
            src.replace(b";; global options: +cmd\n", b";; global options: +cmd\n"
                        b";; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 1\n"),
            src[:src.index(b"\n")+1] + src,
            src[:-1],
            src + b"__S428_UDP_DONE__ 9\n",
        ):
            with self.subTest(raw=raw):
                self.assertFalse(invoke(raw))
        self.assertFalse(invoke(src, stderr=b"unexpected diagnostic\n"))
        self.assertFalse(invoke(src, rc=0))
        self.assertFalse(invoke(src, rc=255))

    def test_arguments_come_from_only_the_exact_probe_stage(self):
        probe_line = f"/usr/bin/nsenter --net=/proc/self/fd/8 -- /usr/bin/dig {' '.join(UDP)} || rc=$?"
        stage = f"guard\nrc=0\n{probe_line}\nguard\n"
        self.assertEqual(UDP, bound_dig_argv(stage))
        for changed in (
            stage.replace("fd/8", "fd/9"),
            stage.replace("rc=$?", "exit 0"),
            stage + f"{probe_line}\n",
            stage + "/usr/bin/dig +short example.invalid.\n",
            stage + "nsenter --net=/proc/1/ns/net -- true\n",
            "guard\nrc=0\n/usr/bin/nsenter --net=/proc/self/fd/8 -- /usr/bin/dig || rc=$?\nguard\n",
            f"guard\nrc=0\n/usr/bin/nsenter --net=/proc/self/fd/8 -- /usr/bin/dig {' '.join(UDP)}; /bin/id || rc=$?\nguard\n",
            f"guard\nrc=0\n/usr/bin/nsenter --net=/proc/self/fd/8 -- /usr/bin/dig {' '.join(UDP)} || rc=$?; /bin/id\nguard\n",
            f"guard\nrc=0\n/usr/bin/nsenter --net=/proc/self/fd/8 -- /usr/bin/dig {' '.join(UDP)} && true || rc=$?\nguard\n",
        ):
            with self.subTest(changed=changed):
                with self.assertRaises(ValueError):
                    bound_dig_argv(changed)
