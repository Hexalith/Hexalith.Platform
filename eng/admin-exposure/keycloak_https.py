"""Render one private, offline review packet. No DNS, network, signing or apply operation."""
import argparse
from datetime import datetime, timezone
from ipaddress import IPv4Address, IPv4Network
import json
from pathlib import Path
import re
import sys

from prepare import (canonical, digest, hostname, identifier, private_path, reject_json_constant,
                     require, sha, timestamp, unique_json_object, write_new)


PROJECT = Path(__file__).resolve().parents[2]
PRIVATE = tuple(map(IPv4Network, ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16')))


def fields(record, *expected):
    require(isinstance(record, dict) and record.keys() == set(expected), 'unexpected fields')


def origin(value):
    # URL splitters also accept empty delimiters, userinfo, control characters and paths.
    match = isinstance(value, str) and re.fullmatch(r'https://([a-z0-9.-]+)(?::([1-9][0-9]{0,4}))?', value)
    require(match and hostname(match[1]) and '.' in match[1] and not match[1].endswith('.localhost'),
            'expected a canonical HTTPS origin')
    port = int(match[2] or 443)
    require(port <= 65535, 'invalid port')
    return match[1], port


def address(value):
    require(isinstance(value, str), 'expected an IPv4 address')
    ip = IPv4Address(value)
    require(any(ip in block for block in PRIVATE), 'expected a private address')
    return ip


def networks(values, *, main=False):
    require(isinstance(values, list) and values, 'missing source inventory')
    result = set()
    for value in values:
        require(isinstance(value, str), 'expected CIDR')
        net = IPv4Network(value)
        require(str(net) == value, 'noncanonical CIDR')
        if main:
            require(net.prefixlen <= 30 and any(net.subnet_of(block) for block in PRIVATE),
                    'expected a private LAN segment')
        result.add(net)
    return result


def utc(value):
    require(isinstance(value, str) and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?Z', value),
            'UTC required')
    return timestamp(value)


def excluded_sources(route, now, through):
    """Keep CIDRs mandatory unless a dated review establishes no routed sources."""
    excluded = set()
    for group, mode in [('guest', 'internet-only'), ('vpn', 'no-inbound')]:
        proof = route[group]
        if not isinstance(proof, dict):
            excluded.update(networks(proof))
            continue
        fields(proof, 'mode', 'installationSha256', 'origin', 'listener', 'gateway',
               'networkIsolationSha256', 'observedUtc', 'validUntilExclusiveUtc')
        require(proof['mode'] == mode and sha(proof['networkIsolationSha256'])
                and all(proof[k] == route[k] for k in ('installationSha256', 'origin', 'listener')),
                'unbound exclusion evidence')
        require(isinstance(route['forwarders'], list) and proof['gateway'] in route['forwarders']
                and address(proof['gateway']) != address(route['listener']), 'unexcluded gateway')
        require(utc(proof['observedUtc']) <= now <= through < utc(proof['validUntilExclusiveUtc']),
                'expired or future exclusion evidence')
    return excluded


def sources(route, excluded=None, extra_forwarders=()):
    require(route['sourceMode'] == 'direct-preserved', 'ambiguous source identity')
    main = networks(route['wired'], main=True) | networks(route['wifi'], main=True)
    if excluded is None:
        excluded = networks(route['guest']) | networks(route['vpn'])
    require(not any(a.overlaps(b) for a in main for b in excluded), 'overlapping sources')
    # A gateway or NAT exit can itself be on a permitted LAN. Never trust its peer address.
    forwarders = route['forwarders']
    require(isinstance(forwarders, list) and forwarders, 'missing forwarding inventory')
    blocked = sorted({address(value) for value in forwarders}.union(extra_forwarders))
    result = set()
    for segment in main:
        allowed = [segment]
        for peer in blocked:
            if peer in segment:
                net = next(net for net in allowed if peer in net)
                allowed.remove(net)
                allowed.extend(net.address_exclude(IPv4Network(peer)))
        reserved = {segment.network_address, segment.broadcast_address}
        require(any(net.num_addresses > 1 or net.network_address not in reserved for net in allowed),
                'no permitted sources')
        result.update(allowed)
    return [str(net) for net in sorted(result)]


def candidate(record):
    fields(record, 'administrator', 'network', 'certificate')
    return _candidate(record)


def _candidate(record, excluded=None, extra_forwarders=()):
    admin, route, cert = record['administrator'], record['network'], record['certificate']
    common = ('origin', 'installationSha256', 'backend')
    fields(admin, *common, 'publicOrigin')
    fields(route, *common, 'listener', 'sourceMode', 'wired', 'wifi', 'guest', 'vpn', 'forwarders')
    fields(cert, 'hostname', 'anchorSha256', 'renewalOwner')
    require(sha(admin['installationSha256']) and all(admin[k] == route[k] for k in common),
            'installation or route mismatch')
    url = admin['origin']
    host, port = origin(url)
    backend, _ = origin(admin['backend'])
    public, _ = origin(admin['publicOrigin'])
    require(len({host, backend, public}) == 3, 'expected dedicated names')
    require(cert['hostname'] == host and sha(cert['anchorSha256']) and identifier(cert['renewalOwner']),
            'certificate ownership missing')
    listener = str(address(route['listener']))
    # Dedicated file provider only. Never merge this router into a public/default entrypoint.
    static = {
        'global': {'checkNewVersion': False, 'sendAnonymousUsage': False},
        'entryPoints': {'admin': {'address': f'{listener}:{port}'}},
        'providers': {'file': {'filename': '/private/routes.yml', 'watch': False}},
    }
    paths = ['Path(`/`)', 'Path(`/admin`)', 'PathPrefix(`/admin/`)', 'Path(`/realms/master`)',
             'PathPrefix(`/realms/master/`)', 'PathPrefix(`/resources/`)']
    dynamic = {
        'tls': {
            'options': {'default': {'sniStrict': True, 'minVersion': 'VersionTLS12'}},
            'certificates': [{'certFile': '/private/chain.pem', 'keyFile': '/private/key.pem'}],
        },
        'http': {
            'routers': {'admin': {
                'entryPoints': ['admin'], 'tls': {}, 'service': 'keycloak',
                'rule': f'Host(`{host}`) && ({" || ".join(paths)})',
                'middlewares': ['main-lan', 'origin', 'console'],
            }},
            'middlewares': {
                'main-lan': {'ipAllowList': {'sourceRange': sources(route, excluded, extra_forwarders)}},
                'origin': {'headers': {'customRequestHeaders': {
                    'Forwarded': '', 'X-Forwarded-Prefix': '', 'X-Forwarded-Proto': 'https',
                    'X-Forwarded-Host': url.removeprefix('https://'), 'X-Forwarded-Port': str(port),
                }}},
                'console': {'redirectRegex': {'regex': r'^https://[^/]+/$', 'replacement': url + '/admin/'}},
            },
            'services': {'keycloak': {'loadBalancer': {
                'serversTransport': 'keycloak', 'servers': [{'url': admin['backend']}],
            }}},
            'serversTransports': {'keycloak': {'serverName': backend, 'rootCAs': ['/private/backend-ca.pem']}},
        },
    }
    return {
        'disposition': 'HOLD', 'inputSha256': digest(canonical(record)),
        'traefik.yml': static, 'routes.yml': dynamic,
        'keycloak': {'KC_HOSTNAME_ADMIN': url, 'master.attributes.frontendUrl': url,
                     'preservePublicOrigin': admin['publicOrigin']},
        'dnsReview': {'name': host, 'A': [listener], 'AAAA': [], 'HTTPS': []},
        'certificateReview': cert,
    }


def shared_candidate(record, *, now=None, through=None):
    """Review TLS passthrough on the existing HTTPS address. Never emit a public HTTP admin router."""
    fields(record, 'administrator', 'network', 'certificate', 'edge')
    edge = record['edge']
    fields(edge, 'peer', 'privateListener')
    route = record['network']
    fields(route, 'origin', 'installationSha256', 'backend', 'listener', 'sourceMode',
           'wired', 'wifi', 'guest', 'vpn', 'forwarders')
    now = now or datetime.now(timezone.utc)
    excluded = excluded_sources(route, now, through or now)
    peer, private, shared = (address(value) for value in (edge['peer'], edge['privateListener'], route['listener']))
    require(len({peer, private, shared}) == 3, 'expected distinct listener and peer addresses')
    plan = _candidate(record, excluded, (shared, peer, private))
    host, port = origin(route['origin'])
    require(port == 443 and origin(record['administrator']['publicOrigin'])[1] == 443,
            'shared HTTPS requires port 443')
    require(origin(route['backend'])[1] == 8443, 'expected a TLS backend on 8443')
    # A reassigned client or gateway address must never become a trusted PROXY sender.
    client_ranges = networks(route['wired']) | networks(route['wifi']) | excluded
    for endpoint in (peer, private):
        require(str(endpoint) not in route['forwarders'] and all(endpoint not in net for net in client_ranges),
                'ambiguous internal endpoint')
    require(all(shared not in net for net in excluded), 'listener in excluded network')
    allowed = plan['routes.yml']['http']['middlewares']['main-lan']['ipAllowList']['sourceRange']
    plan['traefik.yml']['entryPoints']['admin'] = {
        'address': f'{private}:9443',
        'proxyProtocol': {'trustedIPs': [f'{peer}/32']},
    }
    plan['sharedEdgeReview'] = {
        'address': f'{shared}:443',
        'entryPoint': 'websecure',
        'rule': f'HostSNI(`{host}`)',
        'tls': {'passthrough': True},
        'middlewareTCP': {'ipAllowList': {'sourceRange': allowed}},
        'privateEndpoint': f'{private}:9443',
        'proxyProtocol': {'version': 2},
    }
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--shared-edge', action='store_true',
                        help='Review an exact-SNI TCP route through the existing HTTPS entry point')
    parser.add_argument('records', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    try:
        private_path(args.records.parent, PROJECT)
        source = private_path(args.records, PROJECT, file=True)
        private_path(args.output.parent, PROJECT)
        target = private_path(args.output, PROJECT)
        require(source.stat().st_nlink == 1 and source.stat().st_size <= 65536, 'invalid input file')
        record = json.loads(source.read_bytes(), object_pairs_hook=unique_json_object,
                            parse_constant=reject_json_constant)
        render = shared_candidate if args.shared_edge else candidate
        write_new(target, canonical(render(record)))
    except (OSError, ValueError, RecursionError):
        sys.exit('HOLD: private route preparation refused')
    print('HOLD: offline candidate written for review only')


if __name__ == '__main__':
    main()
