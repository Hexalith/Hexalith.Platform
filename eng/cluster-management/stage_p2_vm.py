#!/usr/bin/env python3
"""Offline fail-closed validator and artifact renderer for Story 4.28 Stage P2 (node1 management VM).

Pure offline tool: performs zero SSH, libvirt, network, or Kubernetes API calls.
Validates the Administrator's private bindings JSON (kept outside Git in mode 0600),
renders libvirt routed network XML (virbr-mgmt), Ubuntu 24.04 LTS autoinstall cloud-init
seed, isolated nftables policy scoped strictly to virbr-mgmt, preallocated virt-install
command, and a sanitized summary JSON safe to bind into the Stage P2 signed decision.
"""

from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import pathlib
import re
from typing import Any

import yaml

EXPECTED_FQDN = "rancher.mgmt.hexalith.com"
EXPECTED_BRIDGE = "virbr-mgmt"
EXPECTED_VCPU = 4
EXPECTED_MEMORY_GIB = 16
EXPECTED_DISK_GIB = 80
MIN_RETENTION_DAYS = 30
ESTIMATED_MIN_KWH_YEAR = 87.6
ESTIMATED_MAX_KWH_YEAR = 262.8

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_SSH_PUBKEY_RE = re.compile(r"^(?:ssh-ed25519|sk-ssh-ed25519@openssh\.com|ecdsa-sha2-nistp\d+|ssh-rsa)\s+[A-Za-z0-9+/=]+(?:\s+\S.*)?$")
_HOSTNAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
_RFC1918_NETS = (
    ipaddress.IPv4Network("10.0.0.0/8"),
    ipaddress.IPv4Network("172.16.0.0/12"),
    ipaddress.IPv4Network("192.168.0.0/16"),
)
_PRIVATE_OR_VPN_NETS = _RFC1918_NETS + (ipaddress.IPv4Network("100.64.0.0/10"),)


def _is_rfc1918(net_or_ip: ipaddress.IPv4Network | ipaddress.IPv4Address) -> bool:
    if isinstance(net_or_ip, ipaddress.IPv4Address):
        return any(net_or_ip in r for r in _RFC1918_NETS)
    return any(net_or_ip.subnet_of(r) for r in _RFC1918_NETS)


def _is_private_or_vpn(net_or_ip: ipaddress.IPv4Network | ipaddress.IPv4Address) -> bool:
    if isinstance(net_or_ip, ipaddress.IPv4Address):
        return any(net_or_ip in r for r in _PRIVATE_OR_VPN_NETS)
    return any(net_or_ip.subnet_of(r) for r in _PRIVATE_OR_VPN_NETS)


class StageP2ValidationError(ValueError):
    """Raised when Stage P2 private bindings violate placement, security, or isolation invariants."""


def _req_dict(obj: Any, name: str) -> dict[str, Any]:
    if not isinstance(obj, dict):
        raise StageP2ValidationError(f"{name} must be a JSON object")
    return obj


def _req_str(obj: dict[str, Any], key: str, path: str) -> str:
    val = obj.get(key)
    if not isinstance(val, str) or not val.strip():
        raise StageP2ValidationError(f"{path}.{key} must be a non-empty string")
    return val.strip()


def _parse_private_network(cidr_str: str, label: str) -> ipaddress.IPv4Network:
    try:
        net = ipaddress.IPv4Network(cidr_str, strict=True)
    except ValueError as exc:
        raise StageP2ValidationError(f"Invalid IPv4 CIDR for {label}: {cidr_str!r}") from exc
    if not _is_rfc1918(net):
        raise StageP2ValidationError(f"{label} must be a private RFC1918 IPv4 CIDR, got {cidr_str!r}")
    return net


def _parse_cidr_list(raw: Any, label: str, *, require_private: bool = True) -> list[ipaddress.IPv4Network]:
    if not isinstance(raw, list) or not raw:
        raise StageP2ValidationError(f"{label} must be a non-empty list of IPv4 CIDRs")
    result: list[ipaddress.IPv4Network] = []
    for item in raw:
        if not isinstance(item, str):
            raise StageP2ValidationError(f"{label} entries must be strings")
        try:
            net = ipaddress.IPv4Network(item.strip(), strict=False)
        except ValueError as exc:
            raise StageP2ValidationError(f"Invalid CIDR in {label}: {item!r}") from exc
        if net.prefixlen == 0:
            raise StageP2ValidationError(f"Wildcard 0.0.0.0/0 is forbidden in {label}")
        if require_private and not _is_private_or_vpn(net):
            raise StageP2ValidationError(f"{label} must use private RFC1918/VPN IPv4 CIDRs only, got {item!r}")
        result.append(net)
    return result


def _parse_ipv4(ip_str: str, label: str, *, require_private: bool = True) -> ipaddress.IPv4Address:
    try:
        ip = ipaddress.IPv4Address(ip_str.strip())
    except ValueError as exc:
        raise StageP2ValidationError(f"Invalid IPv4 address for {label}: {ip_str!r}") from exc
    if require_private and not _is_private_or_vpn(ip):
        raise StageP2ValidationError(f"{label} must be a private RFC1918/VPN IPv4 address, got {ip_str!r}")
    return ip


def validate_bindings(raw: dict[str, Any]) -> dict[str, Any]:
    """Validate all Stage P2 private bindings fail-closed and return normalized data."""
    root = _req_dict(raw, "bindings")

    # 1. Guest & storage invariants
    guest = _req_dict(root.get("guest"), "guest")
    vm_name = _req_str(guest, "vmName", "guest")
    if not _HOSTNAME_RE.fullmatch(vm_name):
        raise StageP2ValidationError(f"Invalid guest.vmName: {vm_name!r}")
    if guest.get("vcpu") != EXPECTED_VCPU:
        raise StageP2ValidationError(f"guest.vcpu must be {EXPECTED_VCPU}, got {guest.get('vcpu')!r}")
    if guest.get("memoryGiB") != EXPECTED_MEMORY_GIB:
        raise StageP2ValidationError(f"guest.memoryGiB must be {EXPECTED_MEMORY_GIB}, got {guest.get('memoryGiB')!r}")
    if guest.get("diskGiB") != EXPECTED_DISK_GIB:
        raise StageP2ValidationError(f"guest.diskGiB must be {EXPECTED_DISK_GIB}, got {guest.get('diskGiB')!r}")
    if guest.get("preallocated") is not True:
        raise StageP2ValidationError("guest.preallocated must be true (no thin provisioning on shared root)")
    disk_path = _req_str(guest, "diskPath", "guest")
    if not disk_path.startswith("/") or "openebs" in disk_path.lower():
        raise StageP2ValidationError(
            f"guest.diskPath must be an absolute path on shared root NVMe (never OpenEBS): {disk_path!r}"
        )
    if guest.get("sshPasswordAuth") is not False:
        raise StageP2ValidationError("guest.sshPasswordAuth must be false (SSH key-only authentication required)")
    admin_user = _req_str(guest, "adminUser", "guest")
    if not _HOSTNAME_RE.fullmatch(admin_user) or admin_user == "root":
        raise StageP2ValidationError(f"guest.adminUser must be a non-root username, got {admin_user!r}")
    ssh_keys = guest.get("adminSshAuthorizedKeys")
    if not isinstance(ssh_keys, list) or not ssh_keys:
        raise StageP2ValidationError("guest.adminSshAuthorizedKeys must be a non-empty list")
    for key in ssh_keys:
        if not isinstance(key, str) or not _SSH_PUBKEY_RE.fullmatch(key.strip()):
            raise StageP2ValidationError("Invalid SSH public key in guest.adminSshAuthorizedKeys")

    iso_path = _req_str(guest, "ubuntuIsoPath", "guest")
    if not iso_path.startswith("/") or not iso_path.endswith(".iso"):
        raise StageP2ValidationError(f"guest.ubuntuIsoPath must be an absolute .iso path: {iso_path!r}")
    iso_sha = _req_str(guest, "ubuntuIsoSha256", "guest").lower()
    if not _SHA256_RE.fullmatch(iso_sha):
        raise StageP2ValidationError("guest.ubuntuIsoSha256 must be a 64-character lowercase hex SHA-256 digest")

    # 2. Network invariants (virbr-mgmt isolated routed bridge, zero NAT, zero overlap)
    net_cfg = _req_dict(root.get("network"), "network")
    bridge = _req_str(net_cfg, "bridgeName", "network")
    if bridge != EXPECTED_BRIDGE:
        raise StageP2ValidationError(f"network.bridgeName must be {EXPECTED_BRIDGE!r}, got {bridge!r}")
    if net_cfg.get("natEnabled") is not False:
        raise StageP2ValidationError("network.natEnabled must be false (isolated routed bridge only)")
    if net_cfg.get("publicIpOrRoute") is not False:
        raise StageP2ValidationError("network.publicIpOrRoute must be false")

    mgmt_net = _parse_private_network(_req_str(net_cfg, "subnetCidr", "network"), "network.subnetCidr")
    if mgmt_net.prefixlen < 24 or mgmt_net.prefixlen > 29:
        raise StageP2ValidationError(
            f"network.subnetCidr prefix must be between /24 and /29 for a small management segment, got /{mgmt_net.prefixlen}"
        )
    gw_ip = _parse_ipv4(_req_str(net_cfg, "hostBridgeIp", "network"), "network.hostBridgeIp")
    guest_ip = _parse_ipv4(_req_str(net_cfg, "guestIp", "network"), "network.guestIp")
    if gw_ip not in mgmt_net or gw_ip in (mgmt_net.network_address, mgmt_net.broadcast_address):
        raise StageP2ValidationError("network.hostBridgeIp must be a usable host address inside network.subnetCidr")
    if guest_ip not in mgmt_net or guest_ip in (mgmt_net.network_address, mgmt_net.broadcast_address):
        raise StageP2ValidationError("network.guestIp must be a usable host address inside network.subnetCidr")
    if gw_ip == guest_ip:
        raise StageP2ValidationError("network.guestIp must differ from network.hostBridgeIp")

    reserved_cidrs = _parse_cidr_list(
        net_cfg.get("existingNonOverlappingCidrs"),
        "network.existingNonOverlappingCidrs",
        require_private=True,
    )
    for existing in reserved_cidrs:
        if mgmt_net.overlaps(existing):
            raise StageP2ValidationError(
                f"network.subnetCidr ({mgmt_net}) overlaps existing CIDR ({existing})"
            )

    # 3. Private DNS & CA invariants
    dns_cfg = _req_dict(root.get("dnsAndCa"), "dnsAndCa")
    fqdn = _req_str(dns_cfg, "fqdn", "dnsAndCa")
    if fqdn != EXPECTED_FQDN:
        raise StageP2ValidationError(f"dnsAndCa.fqdn must be {EXPECTED_FQDN!r}, got {fqdn!r}")
    dns_servers_raw = dns_cfg.get("internalDnsServers")
    if not isinstance(dns_servers_raw, list) or not dns_servers_raw:
        raise StageP2ValidationError("dnsAndCa.internalDnsServers must be a non-empty list of private IPv4 addresses")
    dns_servers = [_parse_ipv4(s, "dnsAndCa.internalDnsServers", require_private=True) for s in dns_servers_raw]
    _req_str(dns_cfg, "dnsOwner", "dnsAndCa")
    _req_str(dns_cfg, "caStrategy", "dnsAndCa")
    _req_str(dns_cfg, "tlsCustodyPath", "dnsAndCa")

    # 4. Firewall allowlist invariants (default DENY, no wildcards)
    fw = _req_dict(root.get("firewall"), "firewall")
    admin_cidrs = _parse_cidr_list(fw.get("adminAllowedCidrs"), "firewall.adminAllowedCidrs", require_private=True)
    agent_cidrs = _parse_cidr_list(
        fw.get("downstreamAgentSourceCidrs"),
        "firewall.downstreamAgentSourceCidrs",
        require_private=True,
    )
    keycloak_cidrs = _parse_cidr_list(
        fw.get("keycloakEndpointCidrs"),
        "firewall.keycloakEndpointCidrs",
        require_private=True,
    )
    ntp_servers = _parse_cidr_list(fw.get("ntpCidrs"), "firewall.ntpCidrs", require_private=False)
    backup_egress_cidrs = _parse_cidr_list(
        fw.get("backupEndpointCidrs"),
        "firewall.backupEndpointCidrs",
        require_private=False,
    )

    # 5. Operating cost & off-node immutable backup invariants
    cost = _req_dict(root.get("costAndBackup"), "costAndBackup")
    tariff = cost.get("electricityTariffEurPerKwh")
    if not isinstance(tariff, (int, float)) or isinstance(tariff, bool) or tariff <= 0 or tariff > 2.0:
        raise StageP2ValidationError(
            f"costAndBackup.electricityTariffEurPerKwh must be a positive number <= 2.0, got {tariff!r}"
        )
    _req_str(cost, "backupProvider", "costAndBackup")
    _req_str(cost, "backupBucket", "costAndBackup")
    if cost.get("objectLockImmutable") is not True:
        raise StageP2ValidationError("costAndBackup.objectLockImmutable must be true")
    retention_days = cost.get("retentionDays")
    if not isinstance(retention_days, int) or isinstance(retention_days, bool) or retention_days < MIN_RETENTION_DAYS:
        raise StageP2ValidationError(f"costAndBackup.retentionDays must be an integer >= {MIN_RETENTION_DAYS}")
    monthly_quote = cost.get("estimatedMonthlyBackupCostEur")
    if not isinstance(monthly_quote, (int, float)) or isinstance(monthly_quote, bool) or monthly_quote < 0:
        raise StageP2ValidationError("costAndBackup.estimatedMonthlyBackupCostEur must be a number >= 0")

    return {
        "guest": {
            "vmName": vm_name,
            "vcpu": EXPECTED_VCPU,
            "memoryGiB": EXPECTED_MEMORY_GIB,
            "diskGiB": EXPECTED_DISK_GIB,
            "diskPath": disk_path,
            "adminUser": admin_user,
            "adminSshAuthorizedKeys": [k.strip() for k in ssh_keys],
            "ubuntuIsoPath": iso_path,
            "ubuntuIsoSha256": iso_sha,
        },
        "network": {
            "bridgeName": bridge,
            "subnet": mgmt_net,
            "hostBridgeIp": gw_ip,
            "guestIp": guest_ip,
        },
        "dnsAndCa": {
            "fqdn": fqdn,
            "internalDnsServers": dns_servers,
            "caStrategy": dns_cfg["caStrategy"].strip(),
        },
        "firewall": {
            "adminAllowedCidrs": admin_cidrs,
            "downstreamAgentSourceCidrs": agent_cidrs,
            "keycloakEndpointCidrs": keycloak_cidrs,
            "ntpCidrs": ntp_servers,
            "backupEndpointCidrs": backup_egress_cidrs,
        },
        "costAndBackup": {
            "electricityTariffEurPerKwh": float(tariff),
            "retentionDays": retention_days,
            "estimatedMonthlyBackupCostEur": float(monthly_quote),
        },
    }


def render_libvirt_network_xml(norm: dict[str, Any]) -> str:
    net = norm["network"]
    subnet: ipaddress.IPv4Network = net["subnet"]
    return (
        "<network>\n"
        f"  <name>{net['bridgeName']}</name>\n"
        "  <forward mode='route'/>\n"
        f"  <bridge name='{net['bridgeName']}' stp='off' delay='0'/>\n"
        f"  <ip address='{net['hostBridgeIp']}' netmask='{subnet.netmask}'/>\n"
        "</network>\n"
    )


def render_cloud_init_user_data(norm: dict[str, Any]) -> str:
    guest = norm["guest"]
    net = norm["network"]
    dns = norm["dnsAndCa"]
    fw = norm["firewall"]
    prefixlen = net["subnet"].prefixlen

    ufw_cmds = [
        ["curtin", "in-target", "--target=/target", "--", "ufw", "--force", "reset"],
        ["curtin", "in-target", "--target=/target", "--", "ufw", "default", "deny", "incoming"],
        ["curtin", "in-target", "--target=/target", "--", "ufw", "default", "deny", "outgoing"],
    ]
    for cidr in fw["adminAllowedCidrs"]:
        for port in ("22", "443", "6443"):
            ufw_cmds.append(
                ["curtin", "in-target", "--target=/target", "--", "ufw", "allow", "in", "from", str(cidr), "to", "any", "port", port, "proto", "tcp"]
            )
    for cidr in fw["downstreamAgentSourceCidrs"]:
        ufw_cmds.append(
            ["curtin", "in-target", "--target=/target", "--", "ufw", "allow", "in", "from", str(cidr), "to", "any", "port", "443", "proto", "tcp"]
        )
    for dns_ip in dns["internalDnsServers"]:
        for proto in ("udp", "tcp"):
            ufw_cmds.append(
                ["curtin", "in-target", "--target=/target", "--", "ufw", "allow", "out", "to", str(dns_ip), "port", "53", "proto", proto]
            )
    for cidr in fw["ntpCidrs"]:
        ufw_cmds.append(
            ["curtin", "in-target", "--target=/target", "--", "ufw", "allow", "out", "to", str(cidr), "port", "123", "proto", "udp"]
        )
    for cidr in fw["keycloakEndpointCidrs"] + fw["backupEndpointCidrs"]:
        ufw_cmds.append(
            ["curtin", "in-target", "--target=/target", "--", "ufw", "allow", "out", "to", str(cidr), "port", "443", "proto", "tcp"]
        )
    ufw_cmds.append(["curtin", "in-target", "--target=/target", "--", "ufw", "--force", "enable"])

    autoinstall = {
        "autoinstall": {
            "version": 1,
            "refresh-installer": {"update": False},
            "apt": {"fallback": "offline-install"},
            "locale": "en_US.UTF-8",
            "keyboard": {"layout": "us"},
            "identity": {
                "hostname": guest["vmName"],
                "username": guest["adminUser"],
                "password": "!",
            },
            "ssh": {
                "install-server": True,
                "allow-pw": False,
                "authorized-keys": guest["adminSshAuthorizedKeys"],
            },
            "network": {
                "version": 2,
                "ethernets": {
                    "ens3": {
                        "match": {"driver": "virtio_net"},
                        "dhcp4": False,
                        "dhcp6": False,
                        "addresses": [f"{net['guestIp']}/{prefixlen}"],
                        "routes": [{"to": "default", "via": str(net["hostBridgeIp"])}],
                        "nameservers": {
                            "addresses": [str(ip) for ip in dns["internalDnsServers"]],
                        },
                    }
                },
            },
            "storage": {
                "layout": {"name": "lvm", "sizing-policy": "all"},
            },
            "late-commands": ufw_cmds,
            "shutdown": "reboot",
        }
    }
    return "#cloud-config\n" + yaml.safe_dump(autoinstall, sort_keys=False)


def render_nftables_policy(norm: dict[str, Any]) -> str:
    net = norm["network"]
    dns = norm["dnsAndCa"]
    fw = norm["firewall"]
    br = net["bridgeName"]
    guest_ip = str(net["guestIp"])

    def _set(cidrs: list[ipaddress.IPv4Network]) -> str:
        return "{ " + ", ".join(str(c) for c in cidrs) + " }"

    dns_set = "{ " + ", ".join(str(ip) for ip in dns["internalDnsServers"]) + " }"
    admin_set = _set(fw["adminAllowedCidrs"])
    agent_set = _set(fw["downstreamAgentSourceCidrs"])
    egress_443_set = _set(fw["keycloakEndpointCidrs"] + fw["backupEndpointCidrs"])
    ntp_set = _set(fw["ntpCidrs"])

    return (
        "# Story 4.28 Stage P2 host nftables policy scoped strictly to virbr-mgmt.\n"
        "# Does not touch Calico, kube-proxy, or host physical NIC chains.\n"
        "table inet hexalith_stage_p2_mgmt\n"
        "delete table inet hexalith_stage_p2_mgmt\n"
        "table inet hexalith_stage_p2_mgmt {\n"
        "  chain forward {\n"
        "    type filter hook forward priority -5; policy accept;\n"
        f"    iifname != \"{br}\" oifname != \"{br}\" accept\n"
        "    ct state established,related accept\n"
        "    ct state invalid drop\n"
        f"    oifname \"{br}\" ip daddr {guest_ip} ip saddr {admin_set} tcp dport {{ 22, 443, 6443 }} accept\n"
        f"    oifname \"{br}\" ip daddr {guest_ip} ip saddr {agent_set} tcp dport 443 accept\n"
        f"    iifname \"{br}\" ip saddr {guest_ip} ip daddr {dns_set} udp dport 53 accept\n"
        f"    iifname \"{br}\" ip saddr {guest_ip} ip daddr {dns_set} tcp dport 53 accept\n"
        f"    iifname \"{br}\" ip saddr {guest_ip} ip daddr {ntp_set} udp dport 123 accept\n"
        f"    iifname \"{br}\" ip saddr {guest_ip} ip daddr {egress_443_set} tcp dport 443 accept\n"
        f"    oifname \"{br}\" counter drop\n"
        f"    iifname \"{br}\" counter drop\n"
        "  }\n"
        "}\n"
    )


def render_virt_install_script(norm: dict[str, Any]) -> str:
    guest = norm["guest"]
    net = norm["network"]
    return (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        f"ISO_PATH='{guest['ubuntuIsoPath']}'\n"
        f"ISO_SHA256='{guest['ubuntuIsoSha256']}'\n"
        f"DISK_PATH='{guest['diskPath']}'\n"
        "SEED_ISO=\"${1:?Usage: $0 /path/to/cidata-seed.iso}\"\n"
        "\n"
        "echo \"${ISO_SHA256}  ${ISO_PATH}\" | sha256sum -c -\n"
        f"if [[ ! -e \"$DISK_PATH\" ]]; then\n"
        f"  qemu-img create -f qcow2 -o preallocation=full \"$DISK_PATH\" {guest['diskGiB']}G\n"
        "fi\n"
        "virt-install \\\n"
        f"  --name '{guest['vmName']}' \\\n"
        f"  --vcpus {guest['vcpu']} \\\n"
        f"  --memory {guest['memoryGiB'] * 1024} \\\n"
        "  --cpu host-passthrough \\\n"
        "  --os-variant ubuntu24.04 \\\n"
        f"  --disk path=\"$DISK_PATH\",format=qcow2,bus=virtio,cache=none,io=native \\\n"
        "  --disk path=\"$SEED_ISO\",device=cdrom \\\n"
        "  --cdrom \"$ISO_PATH\" \\\n"
        f"  --network network='{net['bridgeName']}',model=virtio \\\n"
        "  --graphics none \\\n"
        "  --console pty,target_type=serial \\\n"
        "  --noautoconsole\n"
    )


def render_all(bindings_path: pathlib.Path, out_dir: pathlib.Path) -> dict[str, Any]:
    raw_bytes = bindings_path.read_bytes()
    bindings_sha = hashlib.sha256(raw_bytes).hexdigest()
    raw = json.loads(raw_bytes.decode("utf-8"))
    norm = validate_bindings(raw)

    out_dir.mkdir(parents=True, exist_ok=True)
    artifacts = {
        "virbr-mgmt.xml": render_libvirt_network_xml(norm),
        "user-data": render_cloud_init_user_data(norm),
        "meta-data": f"instance-id: {norm['guest']['vmName']}-s428-p2\nlocal-hostname: {norm['guest']['vmName']}\n",
        "host-firewall-virbr-mgmt.nft": render_nftables_policy(norm),
        "virt-install-cmd.sh": render_virt_install_script(norm),
    }

    artifact_digests: dict[str, str] = {}
    for filename, content in artifacts.items():
        path = out_dir / filename
        path.write_text(content, encoding="utf-8")
        artifact_digests[filename] = hashlib.sha256(content.encode("utf-8")).hexdigest()

    tariff = norm["costAndBackup"]["electricityTariffEurPerKwh"]
    monthly_backup = norm["costAndBackup"]["estimatedMonthlyBackupCostEur"]
    sanitized = {
        "schemaVersion": 1,
        "story": "4.28",
        "stage": "P2",
        "privateBindingsSha256": bindings_sha,
        "renderedArtifactsSha256": artifact_digests,
        "sanitizedEnvelope": {
            "vmName": norm["guest"]["vmName"],
            "vcpu": norm["guest"]["vcpu"],
            "memoryGiB": norm["guest"]["memoryGiB"],
            "diskGiB": norm["guest"]["diskGiB"],
            "preallocated": True,
            "openEbsExcluded": True,
            "sshPasswordAuth": False,
            "ubuntuIsoSha256": norm["guest"]["ubuntuIsoSha256"],
            "bridgeName": norm["network"]["bridgeName"],
            "natEnabled": False,
            "publicIpOrRoute": False,
            "fqdn": norm["dnsAndCa"]["fqdn"],
            "caStrategy": norm["dnsAndCa"]["caStrategy"],
            "firewallDefaultPolicy": "deny",
            "firewallWildcardAllowed": False,
            "objectLockImmutable": True,
            "retentionDays": norm["costAndBackup"]["retentionDays"],
            "electricityTariffEurPerKwh": tariff,
            "estimatedAnnualElectricityEurMin": round(ESTIMATED_MIN_KWH_YEAR * tariff, 2),
            "estimatedAnnualElectricityEurMax": round(ESTIMATED_MAX_KWH_YEAR * tariff, 2),
            "estimatedMonthlyBackupCostEur": monthly_backup,
            "estimatedAnnualBackupCostEur": round(monthly_backup * 12.0, 2),
        },
    }
    (out_dir / "sanitized-summary.json").write_text(json.dumps(sanitized, indent=2) + "\n", encoding="utf-8")
    return sanitized


def _main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Story 4.28 Stage P2 offline private-binding validator & renderer")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_render = sub.add_parser("render", help="Validate private bindings JSON and render Stage P2 files outside Git")
    p_render.add_argument("--bindings", required=True, type=pathlib.Path)
    p_render.add_argument("--out-dir", required=True, type=pathlib.Path)

    args = parser.parse_args(argv)
    if args.cmd == "render":
        summary = render_all(args.bindings, args.out_dir)
        print(json.dumps(summary, indent=2))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(_main())
