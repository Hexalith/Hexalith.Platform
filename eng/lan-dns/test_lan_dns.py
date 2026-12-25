"""Filesystem tests with a simulated service manager. No root or external network."""
import hashlib
import ipaddress
import os
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

import lan_dns
import manage


class InstallTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        base = Path(work.name)
        self.root = base / "install"
        self.unit = base / manage.SERVICE
        self.backups = base / "backups"
        self.backups.mkdir()
        self.data = "".join(f"{lan_dns.HOST} n{i}.test\n" for i in range(46)).encode()
        self.source = base / "hosts"
        self.source.write_bytes(self.data)
        (base / "copyright").write_text("licence")
        (base / "smartdns").write_bytes(b"fixture")
        self.network = ipaddress.IPv4Network(lan_dns.HOST + "/32")
        self.args = Namespace(inventory=self.source, package=base, lan=[str(self.network)], action="install")
        self.commands = []

        def system(*args):
            self.commands.append(args)
            return {"LoadState": "not-found", "FragmentPath": str(self.unit)}.get(args[3], "") if len(args) > 3 else ""

        self.enterContext(patch.multiple(manage, ROOT=self.root, CONFIG=self.root / "smartdns.conf",
                                         UNIT=self.unit, BACKUPS=self.backups, output=system,
                                         BINARY=hashlib.sha256(b"fixture").hexdigest()))
        self.enterContext(patch.object(lan_dns, "DIGEST", hashlib.sha256(self.data).hexdigest()))
        self.enterContext(patch.object(manage, "connected_network", return_value=(self.network, "test")))
        self.enterContext(patch.object(manage, "snapshot", return_value={
            "resolv.conf": b"baseline", "resolv-target": b"stub", "resolved-dns": b"dns",
            "sockets": b'udp UNCONN 0 0 127.0.0.53:53 0.0.0.0:* users:(("resolved",pid=123,fd=5))'
        }))
        self.enterContext(patch.object(manage.time, "sleep"))
        self.free = self.enterContext(patch.object(manage, "check_free"))
        self.loop = self.enterContext(patch.object(manage, "check_upstream"))
        self.verify = self.enterContext(patch.object(manage, "verify"))
        self.addCleanup(os.umask, os.umask(0o077))

    def test_digest_before_existing_install_or_network(self):
        self.root.mkdir()
        original = self.root / "smartdns.conf"
        original.write_bytes(b"unchanged")
        for bad in (self.data.split(b"\n", 1)[1], self.data + b"192.168.1.30 extra.test\n",
                    self.data.replace(b".30 ", b".31 ", 1), self.data.replace(b"n0.", b"other."),
                    self.data.replace(b"\n", b"\r\n"), self.data.replace(b"n0.", b"N0.")):
            self.source.write_bytes(bad)
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                manage.install(self.args)
            self.assertEqual(original.read_bytes(), b"unchanged")
        self.assertEqual(self.commands, [])
        self.free.assert_not_called()

    def test_only_confirmed_sources_except_router(self):
        lan = ipaddress.IPv4Network(lan_dns.HOST + "/16", strict=False)
        acl = lan_dns.clients([str(lan)], lan)
        self.assertTrue(any(ipaddress.ip_address(lan_dns.HOST) in r for r in acl))
        self.assertFalse(any(ipaddress.ip_address(lan_dns.BOX) in r for r in acl))
        for bad in ["0.0.0.0/0", "127.0.0.1/32", "::/0", lan_dns.HOST + "/16",
                    lan_dns.HOST, lan_dns.HOST + "/255.255.255.255", lan_dns.BOX + "/32"]:
            with self.assertRaises(ValueError):
                lan_dns.clients([bad], lan)

    def test_conflict_or_loop_does_not_activate(self):
        for check in self.free, self.loop:
            check.side_effect = RuntimeError("stop")
            with self.assertRaisesRegex(RuntimeError, "stop"):
                manage.install(self.args)
            check.side_effect = None
            self.assertFalse(self.unit.exists() or self.root.exists() or list(self.backups.iterdir()))

    def test_check_is_read_only(self):
        self.args.action = "check"
        manage.install(self.args)
        self.loop.assert_called_once()
        self.assertFalse(self.unit.exists() or self.root.exists() or list(self.backups.iterdir()))

    def test_install_repeat_and_withdraw(self):
        manage.install(self.args)
        config = self.root / "smartdns.conf"
        self.assertEqual(config.stat().st_mode & 0o777, 0o600)
        self.assertEqual(config.read_text().count("address /-."), 46)
        self.assertEqual(config.read_text().count("https-record /-."), 46)
        self.assertEqual([x for x in config.read_text().splitlines() if x.startswith("server ")],
                         ["server 192.168.1.254:53 -group lan"])
        self.assertEqual(self.unit.read_bytes(), (manage.HERE / manage.SERVICE).read_bytes())
        manage.install(self.args)
        self.assertEqual(len([c for c in self.commands if c[1] == "enable"]), 1)
        directory, = self.backups.iterdir()
        self.assertEqual((directory / "resolv.conf").read_bytes(), b"baseline")
        manage.uninstall()
        manage.uninstall()
        self.assertFalse(self.root.exists() or self.unit.exists())
        self.assertTrue(directory.is_dir())

    def test_unmanaged_unit_preserved(self):
        self.unit.write_text("unowned")
        with self.assertRaises(RuntimeError):
            manage.install(self.args)
        with self.assertRaises(RuntimeError):
            manage.uninstall()
        self.assertEqual(self.unit.read_text(), "unowned")
        self.assertEqual(self.commands, [])

    def test_config_drift_prevents_verify_and_removal(self):
        manage.install(self.args)
        manage.CONFIG.write_text("changed")
        for action in (manage.validate_owned, manage.uninstall):
            with self.assertRaisesRegex(RuntimeError, "configuration drift"):
                action()
        self.assertEqual(manage.CONFIG.read_text(), "changed")

    def test_baseline_ignores_pid_and_queue_not_address(self):
        manage.install(self.args)
        directory, = self.backups.iterdir()
        state = manage.snapshot()
        state["sockets"] = state["sockets"].replace(b"123", b"777").replace(b" 0 0 ", b" 4 0 ")
        manage.check_baseline(directory)
        state["sockets"] = state["sockets"].replace(b".53:", b".54:")
        with self.assertRaises(RuntimeError):
            manage.check_baseline(directory)

    def test_override_refusal_never_stops_existing_service(self):
        with patch.object(manage, "validate_owned", side_effect=RuntimeError("override")):
            with self.assertRaisesRegex(RuntimeError, "override"):
                manage.install(self.args)
        self.assertFalse(any(c[1] == "disable" for c in self.commands))

    def test_failed_activation_removes_only_created_files(self):
        self.verify.side_effect = RuntimeError("listeners")
        with self.assertRaisesRegex(RuntimeError, "listeners"):
            manage.install(self.args)
        self.assertFalse(self.unit.exists() or self.root.exists())
        self.assertIn(("systemctl", "disable", "--now", manage.SERVICE), self.commands)
        self.assertEqual(len(list(self.backups.iterdir())), 1)


class PilotTests(unittest.TestCase):
    def test_windows_only_ignores_virtual_placeholders_without_a_default_route(self):
        lan = dict(servers=[lan_dns.HOST], virtual=False, defaultRoute=True)
        legacy = dict(servers=[f"fec0:0:0:ffff::{n}" for n in (1, 2, 3)],
                      virtual=True, defaultRoute=False)
        self.assertEqual(lan_dns.windows_nameservers([lan, legacy, legacy]), [lan_dns.HOST])
        self.assertEqual(lan_dns.windows_nameservers([legacy]), [])
        for change in (dict(virtual=False), dict(defaultRoute=True), dict(servers=["192.0.2.1"]),
                       dict(servers=["2001:db8::1"]), dict(servers=legacy["servers"] + ["2001:db8::1"])):
            with self.subTest(change=change):
                self.assertNotEqual(lan_dns.windows_nameservers([lan, legacy | change]), [lan_dns.HOST])


if __name__ == "__main__":
    unittest.main()
