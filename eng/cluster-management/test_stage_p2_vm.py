"""Unit tests for Story 4.28 Stage P2 offline VM/network validator and renderer."""

from __future__ import annotations

import copy
import json
import pathlib
import tempfile
import unittest

import yaml

from stage_p2_vm import StageP2ValidationError, _main, render_all, validate_bindings

VALID_BINDINGS = {
    "guest": {
        "vmName": "rancher-mgmt",
        "vcpu": 4,
        "memoryGiB": 16,
        "diskGiB": 80,
        "preallocated": True,
        "diskPath": "/var/lib/libvirt/images/rancher-mgmt.qcow2",
        "adminUser": "rancheradmin",
        "sshPasswordAuth": False,
        "adminSshAuthorizedKeys": [
            "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl admin@example"
        ],
        "ubuntuIsoPath": "/var/lib/libvirt/images/ubuntu-24.04.2-live-server-amd64.iso",
        "ubuntuIsoSha256": "a" * 64,
    },
    "network": {
        "bridgeName": "virbr-mgmt",
        "natEnabled": False,
        "publicIpOrRoute": False,
        "subnetCidr": "10.250.28.0/29",
        "hostBridgeIp": "10.250.28.1",
        "guestIp": "10.250.28.2",
        "existingNonOverlappingCidrs": ["192.168.1.0/24", "10.233.64.0/18", "10.233.0.0/18"],
    },
    "dnsAndCa": {
        "fqdn": "rancher.mgmt.hexalith.com",
        "internalDnsServers": ["192.168.1.1"],
        "dnsOwner": "Administrator",
        "caStrategy": "dedicated-offline-root-ca",
        "tlsCustodyPath": "/srv/private-custody/rancher-tls.age",
    },
    "firewall": {
        "adminAllowedCidrs": ["192.168.1.0/24"],
        "downstreamAgentSourceCidrs": ["192.168.1.30/32", "10.233.64.0/18"],
        "keycloakEndpointCidrs": ["192.168.1.30/32"],
        "ntpCidrs": ["192.168.1.1/32"],
        "backupEndpointCidrs": ["198.51.100.10/32"],
    },
    "costAndBackup": {
        "electricityTariffEurPerKwh": 0.20,
        "backupProvider": "s3-object-lock-provider",
        "backupBucket": "private-rancher-mgmt-backups",
        "objectLockImmutable": True,
        "retentionDays": 30,
        "estimatedMonthlyBackupCostEur": 2.50,
    },
}


class StageP2VmTests(unittest.TestCase):
    def test_valid_bindings_render_clean_artifacts_and_scrubbed_summary(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            bpath = root / "bindings.json"
            out = root / "rendered"
            bpath.write_text(json.dumps(VALID_BINDINGS), encoding="utf-8")

            summary = render_all(bpath, out)
            env = summary["sanitizedEnvelope"]
            self.assertEqual(env["estimatedAnnualElectricityEurMin"], 17.52)
            self.assertEqual(env["estimatedAnnualElectricityEurMax"], 52.56)
            self.assertEqual(env["estimatedAnnualBackupCostEur"], 30.0)
            self.assertFalse(env["natEnabled"])

            # Sanitized summary MUST NOT leak private IPs, bucket names, or custody paths
            summary_text = (out / "sanitized-summary.json").read_text(encoding="utf-8")
            for secret in ("10.250.28", "192.168.1", "private-rancher-mgmt-backups", "rancher-tls.age", "198.51.100.10"):
                self.assertNotIn(secret, summary_text)

            # Libvirt XML has routed mode, zero NAT, zero DHCP
            xml = (out / "virbr-mgmt.xml").read_text(encoding="utf-8")
            self.assertIn("<forward mode='route'/>", xml)
            self.assertNotIn("<nat", xml)
            self.assertNotIn("<dhcp", xml)
            self.assertIn("10.250.28.1", xml)

            # Cloud-init YAML parses cleanly, runs 100% offline, and disables password SSH
            user_data = (out / "user-data").read_text(encoding="utf-8")
            self.assertTrue(user_data.startswith("#cloud-config\n"))
            ci = yaml.safe_load(user_data)
            self.assertFalse(ci["autoinstall"]["ssh"]["allow-pw"])
            self.assertEqual(ci["autoinstall"]["apt"]["fallback"], "offline-install")
            self.assertFalse(ci["autoinstall"]["refresh-installer"]["update"])
            self.assertEqual(ci["autoinstall"]["network"]["ethernets"]["ens3"]["addresses"], ["10.250.28.2/29"])

            # nftables scoped strictly to virbr-mgmt with default drop on virbr-mgmt
            nft = (out / "host-firewall-virbr-mgmt.nft").read_text(encoding="utf-8")
            self.assertIn('iifname != "virbr-mgmt" oifname != "virbr-mgmt" accept', nft)
            self.assertIn('oifname "virbr-mgmt" counter drop', nft)
            self.assertIn('iifname "virbr-mgmt" counter drop', nft)

            # virt-install uses full preallocation and ISO SHA-256 verification
            vi = (out / "virt-install-cmd.sh").read_text(encoding="utf-8")
            self.assertIn("preallocation=full", vi)
            self.assertIn("sha256sum -c -", vi)

    def test_rejects_public_subnet_or_nat_or_overlap(self) -> None:
        bad_pub = copy.deepcopy(VALID_BINDINGS)
        bad_pub["network"]["subnetCidr"] = "203.0.113.0/29"
        bad_pub["network"]["hostBridgeIp"] = "203.0.113.1"
        bad_pub["network"]["guestIp"] = "203.0.113.2"
        with self.assertRaises(StageP2ValidationError):
            validate_bindings(bad_pub)

        bad_nat = copy.deepcopy(VALID_BINDINGS)
        bad_nat["network"]["natEnabled"] = True
        with self.assertRaises(StageP2ValidationError):
            validate_bindings(bad_nat)

        bad_overlap = copy.deepcopy(VALID_BINDINGS)
        bad_overlap["network"]["subnetCidr"] = "192.168.1.248/29"
        bad_overlap["network"]["hostBridgeIp"] = "192.168.1.249"
        bad_overlap["network"]["guestIp"] = "192.168.1.250"
        with self.assertRaises(StageP2ValidationError):
            validate_bindings(bad_overlap)

    def test_rejects_openebs_disk_thin_disk_or_password_ssh(self) -> None:
        bad_disk = copy.deepcopy(VALID_BINDINGS)
        bad_disk["guest"]["diskPath"] = "/var/openebs/local/rancher-mgmt.qcow2"
        with self.assertRaises(StageP2ValidationError):
            validate_bindings(bad_disk)

        bad_thin = copy.deepcopy(VALID_BINDINGS)
        bad_thin["guest"]["preallocated"] = False
        with self.assertRaises(StageP2ValidationError):
            validate_bindings(bad_thin)

        bad_pw = copy.deepcopy(VALID_BINDINGS)
        bad_pw["guest"]["sshPasswordAuth"] = True
        with self.assertRaises(StageP2ValidationError):
            validate_bindings(bad_pw)

    def test_rejects_wildcard_firewall_and_invalid_backup_or_tariff(self) -> None:
        bad_fw = copy.deepcopy(VALID_BINDINGS)
        bad_fw["firewall"]["adminAllowedCidrs"] = ["0.0.0.0/0"]
        with self.assertRaises(StageP2ValidationError):
            validate_bindings(bad_fw)

        bad_tariff = copy.deepcopy(VALID_BINDINGS)
        bad_tariff["costAndBackup"]["electricityTariffEurPerKwh"] = 0
        with self.assertRaises(StageP2ValidationError):
            validate_bindings(bad_tariff)

        bad_ret = copy.deepcopy(VALID_BINDINGS)
        bad_ret["costAndBackup"]["retentionDays"] = 7
        with self.assertRaises(StageP2ValidationError):
            validate_bindings(bad_ret)

    def test_cli_render(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            bpath = root / "bindings.json"
            out = root / "rendered"
            bpath.write_text(json.dumps(VALID_BINDINGS), encoding="utf-8")
            rc = _main(["render", "--bindings", str(bpath), "--out-dir", str(out)])
            self.assertEqual(rc, 0)
            self.assertTrue((out / "sanitized-summary.json").exists())


if __name__ == "__main__":
    unittest.main()
