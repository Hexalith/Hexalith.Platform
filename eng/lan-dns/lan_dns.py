"""Private, byte-pinned inventory and native SmartDNS configuration."""
import hashlib
import ipaddress
import socket
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOST = "192.168.1.30"
BOX = "192.168.1.254"
DIGEST = "db29e541d7e288094c64d9e43050506b67501d34be172c9b22df5f8d7ffe3045"
BINARY = "0c05e4f7d1edef85073d18c3cadb8ab0025e65ecfbf207525798d3c60a877a4e"


def inventory(path):
    data = Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("unapproved inventory SHA-256")
    names = set()
    for line in data.decode("ascii").splitlines():
        address, name = line.split()
        name = name.removesuffix(".").lower()
        if address != HOST or "*" in name or name in names:
            raise ValueError("invalid inventory entry")
        names.add(name)
    if len(names) != 46:
        raise ValueError("expected 46 unique names")
    return sorted(names)


def clients(cidrs, connected):
    """Only explicit subnets of the connected LAN. Never accept queries from upstream."""
    allowed = []
    router = ipaddress.IPv4Network(BOX)
    for cidr in cidrs:
        net = ipaddress.IPv4Network(cidr)
        if str(net) != cidr or not net.subnet_of(connected) or net == router:
            raise ValueError("expected canonical LAN client CIDR")
        allowed.extend(net.address_exclude(router) if router.subnet_of(net) else [net])
    if not any(ipaddress.IPv4Address(HOST) in net for net in allowed):
        raise ValueError("include node1 for local health checks")
    return list(ipaddress.collapse_addresses(allowed))


def render(names, networks, listener=HOST + ":53", upstream=BOX + ":53"):
    records = []
    for name in names:
        records.append(f"address /-.{name}/{HOST},#6")
        records.append(f"https-record /-.{name}/#")
    acl = "\n".join(f"client-rules {net} -group lan" for net in networks)
    template = (HERE / "smartdns.conf.in").read_text()
    return (template.replace("@LISTENER@", listener).replace("@UPSTREAM@", upstream)
            .replace("@CLIENTS@", acl).replace("@RECORDS@", "\n".join(records)))


def check_free(address=HOST, port=53):
    # No SO_REUSEADDR or SO_REUSEPORT. Do not stop a conflicting process.
    with socket.socket(type=socket.SOCK_DGRAM) as udp, socket.socket() as tcp:
        udp.bind((address, port))
        tcp.bind((address, port))
        tcp.listen(1)


def windows_nameservers(adapters):
    placeholders = {f"fec0:0:0:ffff::{n}" for n in (1, 2, 3)}
    servers = set()
    for adapter in adapters:
        addresses = set(adapter["servers"])
        if adapter["virtual"] and not adapter["defaultRoute"] and addresses == placeholders:
            continue
        servers.update(addresses)
    return sorted(servers)
