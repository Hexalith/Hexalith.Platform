# /// script
# requires-python = ">=3.11"
# dependencies = ["dnspython==2.8.0"]
# ///
"""Direct DNS checks for Windows and Linux. Do not log inventory or client names."""
import argparse
import json
import os
import socket
import subprocess
from pathlib import Path

import dns.flags
import dns.message
import dns.query
import dns.rcode
import dns.resolver

from lan_dns import BOX, HOST, inventory, windows_nameservers

TYPES = ("A", "AAAA", "HTTPS")


def require(ok, label):
    if not ok:
        raise RuntimeError(label)


def ask(name, kind, tcp=False, server=HOST, port=53, source=None, timeout=4):
    query = dns.message.make_query(name, kind, use_edns=0)
    response = (dns.query.tcp if tcp else dns.query.udp)(
        query, server, port=port, source=source, timeout=timeout)
    require(not response.flags & dns.flags.TC, "truncated response")
    return response


def answers(response):
    return response.rcode(), sorted((rr.name.canonicalize(), rr.rdclass, rr.rdtype, rdata)
                                    for rr in response.answer for rdata in rr)


def check_private(response, name, kind):
    require(response.rcode() == dns.rcode.NOERROR, f"{kind} response code")
    if kind == "A":
        require(answers(response)[1] == [(dns.name.from_text(name), 1, 1,
                                          dns.rdata.from_text(1, 1, HOST))], "private A")
    else:
        require(not response.answer, f"nonempty {kind}")


def private_pass(names, lookup):
    for name in names:
        for tcp in (False, True):
            for kind in TYPES:
                qname = name.upper() + "." if tcp else name
                check_private(lookup(qname, kind, tcp), name, kind)
    print(f"UDP+TCP: {2 * len(names)} private A, {4 * len(names)} empty NOERROR")


def excluded(lookup):
    for tcp in (False, True):
        for name in ("excluded.test.", "second-excluded.test."):
            try:
                reply = lookup(name, "A", tcp)
            except (dns.exception.Timeout, ConnectionRefusedError, ConnectionResetError, EOFError):
                continue
            require(reply.rcode() == dns.rcode.REFUSED and not reply.answer, "ACL failure")
    print("UDP+TCP excluded source refused or silent")


def system_resolver():
    if os.name != "nt":
        return dns.resolver.Resolver()
    # dnspython's registry reader also sees disconnected Windows interfaces.
    command = r"""
    $ErrorActionPreference = 'Stop'
    $defaults = @(Get-NetRoute | Where-Object DestinationPrefix -in '0.0.0.0/0','::/0')
    $dns = Get-DnsClientServerAddress
    $adapters = @(Get-NetAdapter -IncludeHidden | Where-Object Status -eq Up | ForEach-Object {
        $i = $_.ifIndex
        [pscustomobject]@{
            virtual = $_.Virtual
            defaultRoute = $defaults.InterfaceIndex -contains $i
            servers = @(($dns | Where-Object InterfaceIndex -eq $i).ServerAddresses |
                Where-Object { $_ } | ForEach-Object { ($_ -split '%')[0] })
        }
    })
    ConvertTo-Json -InputObject $adapters -Compress
    """
    result = subprocess.check_output(["powershell.exe", "-NoProfile", "-NonInteractive",
                                      "-Command", command], timeout=30)
    resolver = dns.resolver.Resolver(configure=False)
    resolver.nameservers = windows_nameservers(json.loads(result))
    return resolver


def normal_lookup(names):
    hosts = (Path(os.environ["SystemRoot"]) / "System32/drivers/etc/hosts"
             if os.name == "nt" else Path("/etc/hosts"))
    for row in hosts.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        aliases = row.partition("#")[0].lower().split()[1:]
        require(not any(a.rstrip(".") in names for a in aliases), "local hosts override")
    resolver = system_resolver()
    require(resolver.nameservers == [HOST] or
            (os.name != "nt" and resolver.nameservers == ["127.0.0.53"]),
            "unexpected resolver, check IPv6 and manual DNS")
    print("System DNS endpoints:", *resolver.nameservers)
    if resolver.nameservers == ["127.0.0.53"]:
        print("Local stub. Confirm uplink with resolvectl and packet observation.")
    for name in names:
        ips = {row[4][0] for row in socket.getaddrinfo(name, None)}
        require(ips == {HOST}, "OS address lookup")
        if os.name == "nt":
            # Native Windows DNS Client applies NRPT. DNS_INFO_NO_RECORDS is NODATA.
            import ctypes
            result = ctypes.c_void_p()
            status = ctypes.windll.dnsapi.DnsQuery_W(
                name + ".", 65, 0, None, ctypes.byref(result), None)
            if result.value:
                ctypes.windll.dnsapi.DnsRecordListFree(result, 1)
            require(status == 9501, "native Windows HTTPS lookup must return NODATA")

    def lookup(name, kind, tcp=False):
        try:
            return resolver.resolve(name, kind, tcp=tcp, search=False, raise_on_no_answer=False).response
        except dns.resolver.NXDOMAIN as error:
            return error.response(dns.name.from_text(name))

    return lookup


def pilot(names, normal):
    lookup = normal_lookup(names) if normal else ask
    private_pass(names, lookup)
    apex = next(n for n in names if n.count(".") == 1)
    sibling = "lan-dns-check." + apex
    require(sibling not in names, "control in inventory")
    for name, kind in [(sibling, "A"), ("example.org", "A"), (apex, "MX"), (apex, "TXT")]:
        expected = lookup(name, kind) if normal else ask(name, kind, server=BOX)
        require(expected.rcode() in (dns.rcode.NOERROR, dns.rcode.NXDOMAIN), "control failure")
        if name == "example.org":
            require(expected.answer, "missing public records")
            if normal:
                require(socket.getaddrinfo(name, None), "OS public lookup")
        for tcp in (False, True):
            require(answers(lookup(name, kind, tcp)) == answers(expected), f"control mismatch {kind}")
    print("System path checks OK, verify packet evidence" if normal else
          "Freebox comparison OK: sibling, Internet, MX, TXT")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("inventory")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--normal", action="store_true", help="after approved lease renewal only")
    mode.add_argument("--excluded-source", help="assigned source IP outside the allowed LAN")
    args = parser.parse_args()
    names = inventory(args.inventory)
    if args.excluded_source:
        excluded(lambda name, kind, tcp: ask(name, kind, tcp, source=args.excluded_source, timeout=1))
    else:
        pilot(names, args.normal)
