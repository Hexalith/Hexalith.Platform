#!/usr/bin/env python3
"""Capture one signed Story 4.28 independent public or private non-allowlisted Rancher denial check.

Offline prepare/check modes make zero network connections. Execute mode requires
a valid detached Administrator SSH signature under hexalith-rancher-network-denial,
proves vantage isolation locally, validates a bound harmless positive control, and
records DNS, route, TLS, and application outcomes separately with encrypted readback.
"""

import argparse
import base64
import datetime as dt
import errno
import http.client
import ipaddress
import json
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import socket
import ssl
import subprocess
import sys

import rancher_closeout_artifacts as artifacts
import rancher_management_capture as common


native = common.native
require = native.require
HERE = Path(__file__).resolve().parent
PROCEDURE = HERE / "RANCHER-ACCESS-CLOSEOUT-ATTEMPT.md"
NAMESPACE = "hexalith-rancher-network-denial"
HOST = "rancher.mgmt.hexalith.com"
IMPORTED = "c-ncwst"
ROUTES = ("/v3/clusters", f"/k8s/clusters/{IMPORTED}/api/v1/namespaces/kube-system", "/")
VANTAGES = ("independent-public", "private-non-allowlisted")
DEFAULT_CONTROL_HOST = "example.com"
DEFAULT_CONTROL_PATH = "/"
DNS_TIMEOUT = 5
HTTP_TIMEOUT = 8
MAX_BYTES = 2 * 1024**2
WINDOW = dt.timedelta(hours=2)
CGNAT = ipaddress.IPv4Network("100.64.0.0/10")
HOST_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$")
PATH_RE = re.compile(r"^/[A-Za-z0-9._~/%-]*$")
VPN_PREFIXES = ("wg", "tun", "tap", "tailscale", "zt", "ppp", "nord", "proton", "mullvad")
PROXY_ENV_KEYS = ("http_proxy", "https_proxy", "all_proxy", "ftp_proxy", "socks_proxy")
AUTHORIZATIONS = {
    "independent-public": (
        "I approve one read-only independent-public network denial attempt for the private Rancher hostname "
        "in the reviewed scope and UTC window, paired with one bound harmless positive control. Use one DNS "
        "query per host via the bound resolver and conditional credential-free port-443 GETs only within "
        "the public-unicast policy. No VPN, proxy, private route, credentials, redirects, retries, mutations "
        "or acceptance claims are authorized."
    ),
    "private-non-allowlisted": (
        "I approve one read-only private-non-allowlisted network denial attempt for the private Rancher hostname "
        "in the reviewed scope and UTC window, paired with one bound harmless positive control. Use one DNS "
        "query per host via the bound resolver and conditional credential-free port-443 GETs only within "
        "the declared address policy. No VPN, proxy, private credentials, redirects, retries, mutations "
        "or acceptance claims are authorized."
    ),
}


def validate_control(host, path):
    normalized = host.strip().lower().rstrip(".")
    require(bool(HOST_RE.fullmatch(normalized)), "invalid-control-host")
    require(
        normalized != "hexalith.com"
        and not normalized.endswith(".hexalith.com")
        and "rancher" not in normalized,
        "control-host-must-be-unrelated",
    )
    require(bool(PATH_RE.fullmatch(path)) and ".." not in path.split("/"), "invalid-control-path")
    return normalized, path


def resolved_address_policy(vantage):
    require(vantage in VANTAGES, "invalid-vantage")
    return "public-unicast-only" if vantage == "independent-public" else "non-loopback-unicast"


def address_allowed(ip_str, policy):
    try:
        ip = ipaddress.IPv4Address(ip_str)
    except ValueError:
        return False
    if policy == "public-unicast-only":
        return (
            ip.is_global
            and not ip.is_private
            and not ip.is_loopback
            and not ip.is_link_local
            and not ip.is_multicast
            and not ip.is_reserved
            and not ip.is_unspecified
            and ip not in CGNAT
        )
    if policy == "non-loopback-unicast":
        return (
            not ip.is_loopback
            and not ip.is_link_local
            and not ip.is_multicast
            and not ip.is_unspecified
        )
    raise ValueError("unknown-address-policy")


def scope(vantage, control_host=DEFAULT_CONTROL_HOST, control_path=DEFAULT_CONTROL_PATH):
    c_host, c_path = validate_control(control_host, control_path)
    return {
        "story": "4.28",
        "vantage": vantage,
        "method": "GET",
        "targetHost": HOST,
        "targetPort": 443,
        "targetRoutes": list(ROUTES),
        "maxTargetDnsQueries": 1,
        "maxTargetHttpRequests": len(ROUTES),
        "resolvedAddressPolicy": resolved_address_policy(vantage),
        "positiveControl": {
            "host": c_host,
            "port": 443,
            "path": c_path,
            "maxDnsQueries": 1,
            "maxHttpRequests": 1,
            "trust": "system-ca-and-hostname",
        },
        "dnsTimeoutSeconds": DNS_TIMEOUT,
        "httpTimeoutSecondsPerRequest": HTTP_TIMEOUT,
        "maxBytesPerResponse": MAX_BYTES,
        "followRedirects": False,
        "sendCredentials": False,
        "usePrivateCa": False,
    }


def scope_digest(vantage, control_host=DEFAULT_CONTROL_HOST, control_path=DEFAULT_CONTROL_PATH):
    return native.digest(native.canon(scope(vantage, control_host, control_path)))


def is_wsl():
    return "microsoft" in platform.release().lower() or Path("/proc/sys/fs/binfmt_misc/WSLInterop").exists()


def parse_etc_hosts(text):
    mentions_rancher = False
    mentions_hexalith = False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip().lower()
        if not line:
            continue
        if "rancher" in line:
            mentions_rancher = True
        if "hexalith" in line:
            mentions_hexalith = True
    return {"mentionsRancher": mentions_rancher, "mentionsHexalith": mentions_hexalith}


def parse_resolv_conf(text):
    nameservers = []
    search_mentions_hexalith = False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].split(";", 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        if parts[0] == "nameserver" and len(parts) >= 2:
            ipaddress.ip_address(parts[1])
            nameservers.append(parts[1])
        elif parts[0] in ("search", "domain") and any("hexalith" in p.lower() for p in parts[1:]):
            search_mentions_hexalith = True
    return {"nameservers": nameservers, "searchMentionsHexalith": search_mentions_hexalith}


def windows_host_posture():
    ps = shutil.which("powershell.exe") or "/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"
    require(Path(ps).is_file(), "wsl-windows-host-inspector-missing")
    script = r"""
$ErrorActionPreference = "SilentlyContinue"
$res = [ordered]@{}
$hostsPath = "C:\Windows\System32\drivers\etc\hosts"
$ht = ""
if (Test-Path $hostsPath) {
  $ht = ((Get-Content $hostsPath) | ForEach-Object { ($_ -split "#", 2)[0] }) -join "`n"
}
$htLower = $ht.ToLower()
$res.hostsMentionsRancher = $htLower.Contains("rancher")
$res.hostsMentionsHexalith = $htLower.Contains("hexalith")
$res.specificMgmtRoute = (@(Get-NetRoute -AddressFamily IPv4 | Where-Object { $_.DestinationPrefix -like "10.250.28.*" }).Count -gt 0)
$res.vpnConnectedCount = (@(Get-VpnConnection | Where-Object { $_.ConnectionStatus -eq "Connected" }).Count)
$inet = Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings"
$res.proxyEnabled = [bool]($inet.ProxyEnable -eq 1)
$res.autoConfigUrlSet = [bool]($inet.AutoConfigURL)
$dnsClients = @(Get-DnsClient | ForEach-Object { $_.ConnectionSpecificSuffix })
$nrpt = @(Get-DnsClientNrptRule | ForEach-Object { $_.Namespace })
$res.dnsSuffixMentionsHexalith = (($dnsClients -join " ").ToLower().Contains("hexalith"))
$res.nrptMentionsHexalith = (($nrpt -join " ").ToLower().Contains("hexalith"))
$up = @(Get-NetAdapter | Where-Object { $_.Status -eq "Up" } | ForEach-Object {
  $desc = ($_.InterfaceDescription -as [string])
  $cat = "other"
  if ($_.Virtual -or $desc -match "Hyper-V|WSL|vEthernet|Virtual") { $cat = "virtual" }
  elseif ($desc -match "VPN|WireGuard|Tailscale|OpenVPN|TAP|TUN|ZeroTier|Cisco|Fortinet|GlobalProtect|Wintun|Nord|Proton|Mullvad|Cloudflare|WARP") { $cat = "vpn" }
  elseif ($_.NdisPhysicalMedium -eq 9 -or $desc -match "Wi-Fi|Wireless|802\.11|WLAN") { $cat = "wifi" }
  elseif ($_.NdisPhysicalMedium -eq 8 -or $desc -match "Mobile Broadband|Cellular|WWAN|5G|LTE|Modem|QMI|MBIM") { $cat = "cellular_wwan" }
  elseif ($_.NdisPhysicalMedium -eq 14 -or $desc -match "Ethernet|GbE|LAN|USB.*Ethernet") { $cat = "ethernet" }
  $cat
})
$res.upAdapterCategories = @($up | Sort-Object -Unique)
$res.upVpnAdapterCount = (@($up | Where-Object { $_ -eq "vpn" }).Count)
$sha = [System.Security.Cryptography.SHA256]::Create()
$cu = 0; foreach ($c in (Get-ChildItem Cert:\CurrentUser\Root)) { if ((([BitConverter]::ToString($sha.ComputeHash($c.RawData)) -replace "-","").ToLower()) -eq "bf897ea213a9f6e25e3267d037b1e7a226a23ee38dbcda417bfac0fd52125c0c") { $cu++ } }
$lm = 0; foreach ($c in (Get-ChildItem Cert:\LocalMachine\Root)) { if ((([BitConverter]::ToString($sha.ComputeHash($c.RawData)) -replace "-","").ToLower()) -eq "bf897ea213a9f6e25e3267d037b1e7a226a23ee38dbcda417bfac0fd52125c0c") { $lm++ } }
$res.pinnedRancherCaInCurrentUserRoot = $cu
$res.pinnedRancherCaInLocalMachineRoot = $lm
$res | ConvertTo-Json -Depth 4
"""
    proc = subprocess.run(
        [ps, "-NoProfile", "-NonInteractive", "-InputFormat", "None", "-Command", script],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    data = json.loads(proc.stdout)
    if isinstance(data.get("upAdapterCategories"), str):
        data["upAdapterCategories"] = [data["upAdapterCategories"]]
    return data


def collect_isolation_posture(iptool_path, explicit_resolver=None):
    proxy_vars = sorted(
        k for k, v in os.environ.items()
        if k.lower() in PROXY_ENV_KEYS and v.strip()
    )
    require(not proxy_vars, "proxy-env-var-set")

    hosts_info = parse_etc_hosts(Path("/etc/hosts").read_text(encoding="utf-8", errors="replace"))
    require(not hosts_info["mentionsRancher"] and not hosts_info["mentionsHexalith"], "hosts-override-present")

    resolv_info = parse_resolv_conf(Path("/etc/resolv.conf").read_text(encoding="utf-8", errors="replace"))
    require(not resolv_info["searchMentionsHexalith"], "split-dns-search-present")

    if explicit_resolver is not None:
        resolver = str(ipaddress.ip_address(explicit_resolver.strip()))
    else:
        require(len(resolv_info["nameservers"]) >= 1, "no-bound-resolver")
        resolver = resolv_info["nameservers"][0]

    links = json.loads(
        subprocess.run([iptool_path, "-j", "link", "show"], timeout=5, capture_output=True, check=True).stdout
    )
    vpn_ifaces = sorted(
        l.get("ifname", "") for l in links
        if any(l.get("ifname", "").lower().startswith(prefix) for prefix in VPN_PREFIXES)
    )
    require(not vpn_ifaces, "vpn-interface-present")

    routes = json.loads(
        subprocess.run([iptool_path, "-j", "-4", "route", "show"], timeout=5, capture_output=True, check=True).stdout
    )
    default_devs = sorted({r.get("dev") for r in routes if r.get("dst") == "default" and r.get("dev")})
    specific_mgmt = any("10.250.28." in str(r.get("dst", "")) for r in routes)
    require(bool(default_devs), "no-default-ipv4-route")
    require(not specific_mgmt, "specific-mgmt-route-present")

    posture = {
        "isWsl": is_wsl(),
        "proxyEnvVars": proxy_vars,
        "etcHosts": hosts_info,
        "resolvConfSearchMentionsHexalith": resolv_info["searchMentionsHexalith"],
        "boundResolver": resolver,
        "vpnInterfaces": vpn_ifaces,
        "defaultIpv4Devs": default_devs,
        "specificMgmtRoute": specific_mgmt,
    }
    if posture["isWsl"]:
        win = windows_host_posture()
        require(
            not win["hostsMentionsRancher"]
            and not win["hostsMentionsHexalith"]
            and not win["specificMgmtRoute"]
            and win["vpnConnectedCount"] == 0
            and win["upVpnAdapterCount"] == 0
            and not win["proxyEnabled"]
            and not win["autoConfigUrlSet"]
            and not win["dnsSuffixMentionsHexalith"]
            and not win["nrptMentionsHexalith"]
            and win["pinnedRancherCaInCurrentUserRoot"] == 0
            and win["pinnedRancherCaInLocalMachineRoot"] == 0,
            "windows-host-not-isolated",
        )
        posture["windowsHost"] = win
    return posture


def local_inputs(ns):
    p4_sha = artifacts.signed_decision("p5-auth")["prerequisitesSha256"]["stage_p4_result_json"]
    p6_sha = artifacts.signed_decision("p7a-native-cert")["prerequisitesSha256"]["stage_p6_result_json"]
    p4 = artifacts.read_receipt("p4-install", p4_sha)
    p6 = artifacts.read_receipt("p6-import", p6_sha)
    require(
        p4["fqdn"] == HOST
        and p4["httpsPingWithPrivateCa"] == "pong"
        and p6["rancherImport"]["clusterId"] == IMPORTED
        and p6["rancherImport"]["rancherProxyKubeSystemHttp"] == 200,
        "target-trust-or-import-changed",
    )
    observation = common.EVIDENCE / "s428-management-inventory-20261206t234610z/result.json"
    require(json.loads(observation.read_bytes())["matchedPriorManagementIdentity"] is True, "missing-management-observation")

    iptool = common.identity.bound("/usr/sbin/ip")
    dig_path = shutil.which("dig")
    require(bool(dig_path), "missing-dig-tool")
    digtool = common.identity.bound(dig_path)
    posture = collect_isolation_posture(iptool["path"], ns.resolver)

    paths = [Path(__file__), PROCEDURE, artifacts.__file__, HERE / "rancher_image_scan_binding.py"]
    paths.extend(
        artifacts.directory(stage) / file
        for stage, file in (
            ("p4-install", "result.json"),
            ("p5-auth", "decision.json"),
            ("p5-auth", "decision.json.sig"),
            ("p6-import", "result.json"),
            ("p7a-native-cert", "decision.json"),
            ("p7a-native-cert", "decision.json.sig"),
        )
    )
    return {
        "vantage": ns.vantage,
        "p4ResultSha256": p4_sha,
        "p6ResultSha256": p6_sha,
        "pinnedPrivateCaSha256": p4["privateCaCrtSha256"],
        "cwdVantage": common.operator(),
        "isolationPosture": posture,
        "dig": digtool,
        "toolsAndEvidence": [*common.bound_tools(), iptool, digtool, *[common.identity.bound(p) for p in [observation, *paths]]],
        "custody": common.custody_inputs(ns),
    }


def decision_for(packet, cipher):
    vantage = packet["scope"]["vantage"]
    c_host = packet["scope"]["positiveControl"]["host"]
    c_path = packet["scope"]["positiveControl"]["path"]
    return {
        "story": "4.28",
        "attemptId": packet["attemptId"],
        "operator": native.ADMINISTRATOR,
        "vantage": vantage,
        "window": packet["window"],
        "namespace": NAMESPACE,
        "authorization": AUTHORIZATIONS[vantage],
        "scopeSha256": scope_digest(vantage, c_host, c_path),
        "ciphertextSha256": native.digest(cipher),
        "procedureSha256": common.identity.bound(PROCEDURE)["sha256"],
        "entrypointSha256": common.identity.bound(__file__)["sha256"],
        "ageSha256": packet["inputs"]["custody"]["age"]["sha256"],
        "p4ResultSha256": packet["inputs"]["p4ResultSha256"],
        "p6ResultSha256": packet["inputs"]["p6ResultSha256"],
    }


def prepare(ns):
    sc = scope(ns.vantage, ns.control_host, ns.control_path)
    inputs = local_inputs(ns)
    common.identity.check_custody(inputs["custody"])
    begin = native.timestamp()
    end = begin + WINDOW
    packet = {
        "attemptId": ns.request_dir.name,
        "window": {"beginUtc": begin.isoformat(), "endUtc": end.isoformat()},
        "scope": sc,
        "inputs": inputs,
    }
    ns.request_dir.mkdir(mode=0o700)
    enc = ns.request_dir / "input.json.age"
    native.store(enc, native.canon(packet), inputs["custody"])
    (ns.request_dir / "scope.json").write_bytes(native.canon(sc))
    (ns.request_dir / "approval.json").write_bytes(native.canon(decision_for(packet, enc.read_bytes())))
    print(f"Unsigned {ns.vantage} Rancher network denial request prepared, expires {end.isoformat()}")


def validate(ns, signed):
    raw = common.private_read(ns.request_dir / "approval.json")
    decision = json.loads(raw)
    if signed:
        sig = common.private_read(ns.request_dir / "approval.json.sig")
        common.bound_tools()
        common.verify_detached_signature(raw, sig.decode("ascii"), namespace=NAMESPACE)
    start, end = [native.parse_time(decision["window"][key]) for key in ("beginUtc", "endUtc")]
    require(
        start < end <= start + WINDOW and end > native.timestamp() and (not signed or start <= native.timestamp()),
        "approval-window-invalid",
    )
    sc = scope(ns.vantage, ns.control_host, ns.control_path)
    inputs = local_inputs(ns)
    cipher = common.private_read(ns.request_dir / "input.json.age")
    require(native.digest(cipher) == decision["ciphertextSha256"], "encrypted-input-changed")
    packet = common.decrypt(cipher, inputs["custody"])
    require(
        raw == native.canon(decision_for(packet, cipher))
        and packet["attemptId"] == ns.request_dir.name
        and packet["inputs"] == inputs
        and packet["scope"] == sc
        and common.private_read(ns.request_dir / "scope.json") == native.canon(sc),
        "exact-binding-changed",
    )
    common.identity.check_custody(inputs["custody"])
    dest = ns.request_dir / "evidence"
    require(not os.path.lexists(dest), "attempt-already-claimed")
    return native.digest(raw), end, sc, inputs, dest


def parse_dig_output(exit_code, stdout_text):
    status_match = re.search(r";;\s+->>HEADER<<-\s+opcode:\s+QUERY,\s+status:\s+([A-Z0-9_-]+),", stdout_text)
    if exit_code == 9 or "timed out; no servers could be reached" in stdout_text.lower():
        return {"exitCode": exit_code, "status": "TIMEOUT", "answers": [], "cnames": []}
    status = status_match.group(1) if status_match else "UNKNOWN"
    answers = []
    cnames = []
    in_answer = False
    for raw in stdout_text.splitlines():
        line = raw.strip()
        if line == ";; ANSWER SECTION:":
            in_answer = True
            continue
        if line.startswith(";;"):
            in_answer = False
            continue
        if not in_answer or not line:
            continue
        parts = line.split()
        if len(parts) >= 5 and parts[2] == "IN":
            rtype = parts[3]
            rdata = parts[4]
            if rtype == "A":
                ipaddress.IPv4Address(rdata)
                answers.append(rdata)
            elif rtype == "CNAME":
                cnames.append(rdata)
    return {"exitCode": exit_code, "status": status, "answers": answers, "cnames": cnames}


def dns_query(dig_path, resolver, hostname, timeout):
    ipaddress.ip_address(resolver)
    require(bool(HOST_RE.fullmatch(hostname)), "invalid-dns-hostname")
    cmd = [
        dig_path,
        f"@{resolver}",
        "-p",
        "53",
        "+nosearch",
        "+tries=1",
        f"+time={max(1, int(timeout))}",
        "+nocmd",
        "+noall",
        "+comments",
        "+answer",
        "+authority",
        f"{hostname}.",
        "A",
    ]
    proc = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout + 3)
    parsed = parse_dig_output(proc.returncode, proc.stdout)
    parsed["stdoutSha256"] = native.digest(proc.stdout.encode("utf-8"))
    parsed["stderrSha256"] = native.digest(proc.stderr.encode("utf-8"))
    parsed["rawStdout"] = proc.stdout
    return parsed


class DirectSystemTLSHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, connect_ip, server_hostname, timeout, context):
        super().__init__(server_hostname, port=443, timeout=timeout, context=context)
        self._connect_ip = connect_ip
        self._server_hostname = server_hostname
        self.tcp_connected = False

    def connect(self):
        remote = socket.create_connection((self._connect_ip, 443), timeout=self.timeout)
        self.tcp_connected = True
        try:
            self.sock = self._context.wrap_socket(remote, server_hostname=self._server_hostname)
        except BaseException:
            remote.close()
            raise


def classify_connect_error(exc):
    if isinstance(exc, (TimeoutError, socket.timeout)):
        return "connect-timeout"
    if isinstance(exc, ConnectionRefusedError):
        return "connection-refused"
    err_no = getattr(exc, "errno", None)
    if err_no in (errno.ENETUNREACH, errno.ENETDOWN):
        return "network-unreachable"
    if err_no in (errno.EHOSTUNREACH, errno.EHOSTDOWN):
        return "host-unreachable"
    if err_no == errno.ETIMEDOUT:
        return "connect-timeout"
    if err_no == errno.ECONNREFUSED:
        return "connection-refused"
    return "tcp-connect-failed"


def https_get(connect_ip, hostname, path, timeout):
    ipaddress.IPv4Address(connect_ip)
    require(bool(HOST_RE.fullmatch(hostname)) and bool(PATH_RE.fullmatch(path)), "invalid-https-target")
    tls = ssl.create_default_context()

    def expired(signum, frame):
        raise TimeoutError("https-get-deadline")

    prior = signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, timeout)
    conn = DirectSystemTLSHTTPSConnection(connect_ip, hostname, timeout=timeout, context=tls)
    try:
        try:
            conn.request(
                "GET",
                path,
                headers={"Host": hostname, "Accept": "application/json,text/html", "Accept-Encoding": "identity",
                         "Connection": "close"},
            )
            resp = conn.getresponse()
            body = resp.read(MAX_BYTES + 1)
            return {
                "routeOutcome": "tcp-connected",
                "tlsOutcome": "verified-system-ca",
                "httpStatus": resp.status,
                "contentType": resp.getheader("Content-Type"),
                "location": resp.getheader("Location"),
                "bytes": len(body),
                "responseSha256": native.digest(body),
                "bodyBase64": base64.b64encode(body).decode("ascii") if len(body) <= MAX_BYTES else None,
            }
        except ssl.SSLError as exc:
            return {
                "routeOutcome": "tcp-connected",
                "tlsOutcome": "tls-verification-failed",
                "tlsReason": type(exc).__name__,
                "httpStatus": None,
            }
        except (OSError, http.client.HTTPException) as exc:
            if not conn.tcp_connected:
                return {
                    "routeOutcome": classify_connect_error(exc),
                    "tlsOutcome": "not-reached",
                    "httpStatus": None,
                }
            return {
                "routeOutcome": "tcp-connected",
                "tlsOutcome": "transport-failed-after-tcp",
                "httpStatus": None,
            }
        finally:
            conn.close()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, prior)


def collect(sc, end, query_dns, fetch_https, keep):
    policy = sc["resolvedAddressPolicy"]
    ctrl = sc["positiveControl"]

    # 1. Positive control DNS
    now = native.timestamp()
    dns_budget = min(sc["dnsTimeoutSeconds"], (end - now).total_seconds())
    require(dns_budget > 0, "approval-window-closed")
    ctrl_dns = query_dns(ctrl["host"], dns_budget)
    keep("control-dns.json.age", {"stage": "positive-control-dns", "host": ctrl["host"], "startedAtUtc": now.isoformat(), **ctrl_dns})
    require(
        ctrl_dns["exitCode"] == 0
        and ctrl_dns["status"] == "NOERROR"
        and len(ctrl_dns["answers"]) >= 1
        and all(address_allowed(ip, policy) for ip in ctrl_dns["answers"]),
        "positive-control-dns-failed",
    )

    # 2. Positive control HTTPS
    now = native.timestamp()
    http_budget = min(sc["httpTimeoutSecondsPerRequest"], (end - now).total_seconds())
    require(http_budget > 0, "approval-window-closed")
    ctrl_http = fetch_https(ctrl_dns["answers"][0], ctrl["host"], ctrl["path"], http_budget)
    keep(
        "control-https.json.age",
        {"stage": "positive-control-https", "host": ctrl["host"], "path": ctrl["path"], "startedAtUtc": now.isoformat(), **ctrl_http},
    )
    require(
        ctrl_http["routeOutcome"] == "tcp-connected"
        and ctrl_http["tlsOutcome"] == "verified-system-ca"
        and ctrl_http["httpStatus"] is not None
        and 200 <= ctrl_http["httpStatus"] < 400
        and ctrl_http.get("bytes", 0) <= sc["maxBytesPerResponse"]
        and native.timestamp() <= end,
        "positive-control-https-failed",
    )

    # 3. Target DNS
    now = native.timestamp()
    dns_budget = min(sc["dnsTimeoutSeconds"], (end - now).total_seconds())
    require(dns_budget > 0, "approval-window-closed")
    target_dns = query_dns(sc["targetHost"], dns_budget)
    keep("target-dns.json.age", {"stage": "target-dns", "host": sc["targetHost"], "startedAtUtc": now.isoformat(), **target_dns})

    if target_dns["exitCode"] == 0 and target_dns["status"] == "NXDOMAIN" and not target_dns["answers"]:
        return {
            "vantage": sc["vantage"],
            "positiveControlPassed": True,
            "dnsOutcome": "nxdomain",
            "routeOutcome": "not-attempted-dns-absent",
            "tlsOutcome": "not-attempted-dns-absent",
            "applicationOutcome": "not-attempted-dns-absent",
            "targetHttpAttempted": False,
            "targetHttpRequests": 0,
            "denialEstablished": True,
            "denialBasis": "dns-nxdomain-with-passing-positive-control",
        }
    if target_dns["exitCode"] == 0 and target_dns["status"] == "NOERROR" and not target_dns["answers"]:
        return {
            "vantage": sc["vantage"],
            "positiveControlPassed": True,
            "dnsOutcome": "no-answer",
            "routeOutcome": "not-attempted-dns-absent",
            "tlsOutcome": "not-attempted-dns-absent",
            "applicationOutcome": "not-attempted-dns-absent",
            "targetHttpAttempted": False,
            "targetHttpRequests": 0,
            "denialEstablished": True,
            "denialBasis": "dns-no-answer-with-passing-positive-control",
        }
    require(target_dns["exitCode"] == 0 and target_dns["status"] == "NOERROR" and len(target_dns["answers"]) >= 1,
            "target-dns-inconclusive")
    require(all(address_allowed(ip, policy) for ip in target_dns["answers"]), "resolved-address-outside-policy")

    # 4. Conditional target HTTPS (only if DNS resolved within policy)
    target_ip = target_dns["answers"][0]
    for i, path in enumerate(sc["targetRoutes"], 1):
        now = native.timestamp()
        http_budget = min(sc["httpTimeoutSecondsPerRequest"], (end - now).total_seconds())
        require(http_budget > 0, "approval-window-closed")
        res = fetch_https(target_ip, sc["targetHost"], path, http_budget)
        keep(
            f"target-get-{i:02}.json.age",
            {"stage": "target-https", "ordinal": i, "method": "GET", "host": sc["targetHost"], "path": path,
             "startedAtUtc": now.isoformat(), **res},
        )
        if res["routeOutcome"] != "tcp-connected":
            return {
                "vantage": sc["vantage"],
                "positiveControlPassed": True,
                "dnsOutcome": "resolved",
                "routeOutcome": res["routeOutcome"],
                "tlsOutcome": "not-reached",
                "applicationOutcome": "not-reached",
                "targetHttpAttempted": True,
                "targetHttpRequests": i,
                "denialEstablished": True,
                "denialBasis": f"network-refusal-{res['routeOutcome']}-with-passing-positive-control",
            }
        if res["tlsOutcome"] == "tls-verification-failed":
            raise ValueError("target-tls-failure-not-denial")
        if res["httpStatus"] is not None:
            raise ValueError("unexpected-reachable-management-surface")
        raise ValueError("target-transport-inconclusive")

    raise ValueError("target-collection-incomplete")


def run(ns):
    digest, end, sc, inputs, dest = validate(ns, signed=True)
    require(native.timestamp() < end, "approval-window-closed")
    dest.mkdir(mode=0o700)
    custody = inputs["custody"]
    resolver = inputs["isolationPosture"]["boundResolver"]
    dig_path = inputs["dig"]["path"]
    base = {
        "attemptId": ns.request_dir.name,
        "vantage": sc["vantage"],
        "decisionSha256": digest,
        "scopeSha256": scope_digest(sc["vantage"], sc["positiveControl"]["host"], sc["positiveControl"]["path"]),
    }

    def store(name, row):
        native.store(dest / name, native.canon({**base, **row}), custody)

    store("intent.json.age", {"claimedAtUtc": native.timestamp().isoformat()})
    try:
        outcome = collect(
            sc,
            end,
            lambda host, timeout: dns_query(dig_path, resolver, host, timeout),
            https_get,
            store,
        )
        store("result.json.age", {"status": "captured", "outcome": outcome, "acceptanceGranted": False})
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        store("stopped.json.age", {"status": "stopped", "retryAuthorized": False})
        raise
    print(
        f"Captured {sc['vantage']} network denial check with encrypted readback: "
        f"dns={outcome['dnsOutcome']} route={outcome['routeOutcome']} denialEstablished={outcome['denialEstablished']}."
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "check", "execute"))
    parser.add_argument("--vantage", choices=VANTAGES, required=True)
    for arg in ("request-dir", "custody", "age"):
        parser.add_argument(f"--{arg}", type=Path, required=True)
    parser.add_argument("--control-host", default=DEFAULT_CONTROL_HOST)
    parser.add_argument("--control-path", default=DEFAULT_CONTROL_PATH)
    parser.add_argument("--resolver", default=None)
    ns = parser.parse_args(argv)
    os.umask(0o077)
    try:
        require(bool(re.fullmatch(r"s428-rancher-denial-[a-z0-9-]+", ns.request_dir.name)), "wrong-attempt-id")
        native.check_private(ns.request_dir.parent, directory=True)
        require(not ns.request_dir.parent.is_relative_to(HERE.parents[1]), "request-must-stay-outside-checkout")
        if ns.mode == "prepare":
            prepare(ns)
        else:
            native.check_private(ns.request_dir, directory=True)
            if ns.mode == "check":
                validate(ns, signed=False)
                print("Offline network denial packet and custody verified. No live requests made.")
            else:
                run(ns)
        return 0
    except (
        artifacts.BindingError,
        common.AuthorityLineageError,
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        StopIteration,
        subprocess.SubprocessError,
    ):
        print("Rancher network denial check held: approval, isolation, input, window, control, or custody check failed",
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
