"""Install or withdraw the single, dedicated node1 unit. No DHCP or resolver writes."""
import argparse
import fcntl
import hashlib
import ipaddress
import json
import os
import secrets
import socket
import subprocess
import tempfile
import time
from pathlib import Path

from lan_dns import BINARY, BOX, HERE, HOST, check_free, clients, inventory, render

ROOT = Path("/opt/hexalith-lan-dns")
UNIT = Path("/etc/systemd/system/hexalith-lan-dns.service")
SERVICE = UNIT.name
BACKUPS = Path("/var/backups")
CONFIG = ROOT / "smartdns.conf"


def output(*argv):
    return subprocess.check_output(argv, text=True, timeout=30)


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def connected_network():
    require(socket.gethostname().split(".")[0] == "node1", "wrong host")
    route, = json.loads(output("ip", "-j", "-4", "route", "get", BOX))
    require(route.get("prefsrc") == HOST and "gateway" not in route, "not on directly connected LAN")
    link, = json.loads(output("ip", "-j", "-4", "addr", "show", "dev", route["dev"]))
    addr, = [a for a in link["addr_info"] if a["local"] == HOST]
    lan = ipaddress.IPv4Interface(f'{HOST}/{addr["prefixlen"]}').network
    require(ipaddress.IPv4Address(BOX) in lan and lan.is_private, "unexpected upstream network")
    return lan, route["dev"]


def check_upstream(interface):
    # Read only packet headers. Reject a query sent back to this host by the router.
    rule = f"src host {BOX} and dst host {HOST} and (udp or tcp) and dst port 53"
    with subprocess.Popen(["tcpdump", "-vnlp", "-Q", "in", "-i", interface, "-c", "1", rule],
                          stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
                          env={**os.environ, "LC_ALL": "C"}) as monitor:
        try:
            require("listening on" in monitor.stderr.readline(), "cannot observe upstream")
            for transport in ("+notcp", "+tcp"):
                query = f"lan-check-{secrets.token_hex(8)}.example.org."
                result = output("dig", "@" + BOX, query, "A", "+time=3", "+tries=1",
                                "+noall", "+comments", "+authority", transport)
                require(("status: NOERROR," in result or "status: NXDOMAIN," in result)
                        and "SOA" in result, "unexpected Freebox response")
            time.sleep(1.2)
            require(monitor.poll() is None, "possible upstream loop or packet monitor failed")
        finally:
            monitor.terminate()
            monitor.wait(timeout=5)


def snapshot():
    return {
        "resolv.conf": Path("/etc/resolv.conf").read_bytes(),
        "resolv-target": str(Path("/etc/resolv.conf").resolve()).encode(),
        "resolved-dns": output("resolvectl", "dns").encode(),
        "sockets": output("ss", "-Hlnutp", "sport = :53").encode(),
        "iptables": output("iptables-save").encode(),
        "nft": output("nft", "list", "ruleset").encode(),
    }


def backup(state):
    directory = Path(tempfile.mkdtemp(prefix="lan-dns-", dir=BACKUPS))
    for name, data in state.items():
        (directory / name).write_bytes(data)
    print("Private baseline:", directory, flush=True)
    return directory


def listeners(rows):
    # Queue depths, PIDs and file descriptors can change during normal operation.
    return {(r[0], r[4], r[6].partition(",pid=")[0]) for r in
            (line.split() for line in rows.splitlines())}


def check_baseline(directory):
    state = snapshot()
    for key in ("resolv.conf", "resolv-target", "resolved-dns"):
        require((directory / key).read_bytes() == state[key], "host DNS drift: " + key)
    before = listeners((directory / "sockets").read_text())
    after = listeners(state["sockets"].decode())
    require(before <= after, "pre-existing DNS listener changed")


def verify(directory):
    require(output("systemctl", "is-enabled", SERVICE).strip() == "enabled", "not enabled")
    pid = int(output("systemctl", "show", "-p", "MainPID", "--value", SERVICE))
    require(pid > 0 and Path(f"/proc/{pid}/exe").resolve() == ROOT / "smartdns", "wrong service PID")
    sockets = output("ss", "-Hlnutp").splitlines()
    owned = [line.split() for line in sockets if f"pid={pid}," in line]
    require(sorted((row[0], row[4]) for row in owned) ==
            [("tcp", HOST + ":53"), ("udp", HOST + ":53")], "unexpected listeners")
    check_baseline(directory)
    print("Unit enabled, exact UDP/TCP sockets, previous listeners and host resolver preserved")


def validate_owned():
    require(not ROOT.is_symlink() and ROOT.is_dir() and not UNIT.is_symlink(), "unmanaged paths")
    require(UNIT.read_bytes() == (HERE / SERVICE).read_bytes(), "unmanaged unit")
    require(output("systemctl", "show", "-p", "FragmentPath", "--value", SERVICE).strip() == str(UNIT)
            and not output("systemctl", "show", "-p", "DropInPaths", "--value", SERVICE).strip(),
            "foreign unit or override")
    require({p.name for p in ROOT.iterdir()} == {"smartdns", "copyright", "smartdns.conf", "baseline"}
            and all(p.is_file() and not p.is_symlink() for p in ROOT.iterdir()), "unexpected files")
    require(hashlib.sha256((ROOT / "smartdns").read_bytes()).hexdigest() == BINARY, "binary drift")
    directory = Path((ROOT / "baseline").read_text())
    require(directory.parent == BACKUPS and directory.name.startswith("lan-dns-")
            and directory.is_dir() and not directory.is_symlink(), "unknown baseline")
    require((directory / "config.sha256").read_text() == hashlib.sha256(CONFIG.read_bytes()).hexdigest(),
            "configuration drift")
    return directory


def remove_files(paths):
    for path in reversed(paths):
        path.unlink()
    ROOT.rmdir()
    output("systemctl", "daemon-reload")


def uninstall():
    if not os.path.lexists(ROOT) and not os.path.lexists(UNIT):
        return
    directory = validate_owned()
    output("systemctl", "disable", "--now", SERVICE)
    check_free()
    remove_files([*ROOT.iterdir(), UNIT])
    check_baseline(directory)
    print("Removed LAN unit, previous DNS state matches baseline")


def install(args):
    names = inventory(args.inventory)
    connected, interface = connected_network()
    config = render(names, clients(args.lan, connected)).encode()
    binary = (args.package / "smartdns").read_bytes()
    require(hashlib.sha256(binary).hexdigest() == BINARY, "unapproved binary")
    files = {ROOT / "smartdns": binary, ROOT / "copyright": (args.package / "copyright").read_bytes(),
             CONFIG: config, UNIT: (HERE / SERVICE).read_bytes()}
    if os.path.lexists(ROOT) or os.path.lexists(UNIT):
        directory = validate_owned()
        require(all(p.read_bytes() == content for p, content in files.items()), "installation drift")
        verify(directory)
        return
    require(output("systemctl", "show", "-p", "LoadState", "--value", SERVICE).strip() == "not-found",
            "existing systemd unit")
    check_free()
    check_upstream(interface)
    state = snapshot()
    if args.action == "check":
        print("Preflight passed. Inspect iptables-save and nft list ruleset before installation.")
        return
    state["config.sha256"] = hashlib.sha256(config).hexdigest().encode()
    directory = backup(state)
    files[ROOT / "baseline"] = str(directory).encode()
    created = []
    attempted = False
    ROOT.mkdir()
    try:
        ROOT.chmod(0o755)
        for path, data in files.items():
            with path.open("xb") as stream:
                created.append(path)
                stream.write(data)
            if path.name == "smartdns":
                path.chmod(0o755)
            elif path == UNIT:
                path.chmod(0o644)
        check_free()
        output("systemctl", "daemon-reload")
        validate_owned()
        attempted = True
        output("systemctl", "enable", "--now", SERVICE)
        time.sleep(1)
        verify(directory)
    except BaseException:
        if attempted:
            output("systemctl", "disable", "--now", SERVICE)
        remove_files(created)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("install", "check"):
        cmd = sub.add_parser(action)
        cmd.add_argument("inventory", type=Path)
        cmd.add_argument("package", type=Path)
        cmd.add_argument("--lan", action="append", required=True, help="confirmed main LAN IPv4 CIDR")
    sub.add_parser("verify")
    sub.add_parser("uninstall").add_argument("--leases-clear", action="store_true", required=True)
    args = parser.parse_args()
    require(os.geteuid() == 0, "run via sudo")
    os.umask(0o077)
    lock = os.open(ROOT.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.action == "uninstall":
            uninstall()
        elif args.action == "verify":
            verify(validate_owned())
        else:
            install(args)
    finally:
        os.close(lock)


if __name__ == "__main__":
    main()
