"""Offline cross-check for one shared HTTPS route decision. Never authorizes a live action."""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import ssl
import subprocess
import sys

from keycloak_https import PROJECT, fields, origin, shared_candidate, utc
from prepare import (canonical, digest, identifier, private_path, reject_json_constant, require, sha,
                     unique_json_object, write_new)


ENVIRONMENTS = ('staging', 'production')
EVIDENCE = ('networkIsolation', 'peerFencing', 'certificateCustody', 'renewal', 'rehearsal',
            'recoveryPoint', 'restore', 'audit', 'containment', 'rollback', 'review', 'drift')


def read(path):
    private_path(path.parent, PROJECT)
    source = private_path(path, PROJECT, file=True)
    require(source.stat().st_nlink == 1 and source.stat().st_size <= 65536, 'invalid input')
    return source.read_bytes()


def record(path):
    return json.loads(read(path), object_pairs_hook=unique_json_object, parse_constant=reject_json_constant)


def compare_controls(decision, observed, route, now):
    fields(decision, 'decisionRef', 'operator', 'reviewer', 'evidenceDestinationRef', 'startUtc', 'endExclusiveUtc',
           'maxSeconds', 'scope', 'evidence', 'attempts')
    fields(observed, 'decisionRef', 'capturedUtc', 'validUntilExclusiveUtc', 'scope', 'evidence', 'attempts')
    require(all(identifier(decision[k]) for k in ('decisionRef', 'operator', 'reviewer', 'evidenceDestinationRef'))
            and decision['operator'].casefold() != decision['reviewer'].casefold()
            and observed['decisionRef'] == decision['decisionRef'], 'unbound decision')
    seconds = decision['maxSeconds']
    require(type(seconds) is int and seconds > 0, 'workflow maximum required')
    finish = now + timedelta(seconds=seconds)
    plan = shared_candidate(route, now=now, through=finish)
    require(utc(decision['startUtc']) <= now < finish < utc(decision['endExclusiveUtc'])
            and utc(observed['capturedUtc']) <= now < finish < utc(observed['validUntilExclusiveUtc']),
            'window or evidence validity')
    scope = decision['scope']
    certificate_fields = ['browserLeafSha256', 'backendLeafSha256', 'backendAnchorSha256']
    if isinstance(scope, dict) and 'backendIntermediateSha256' in scope:
        certificate_fields.append('backendIntermediateSha256')
    fields(scope, 'action', 'installationSha256', 'routeSha256', 'workflowSha256', 'artifactsSha256',
           *certificate_fields)
    certificates = [scope[key] for key in certificate_fields] + [route['certificate']['anchorSha256']]
    require(scope['action'] == 'activate-private-tcp-route' and all(sha(v) for k, v in scope.items() if k != 'action')
            and scope['installationSha256'] == route['administrator']['installationSha256']
            and scope['routeSha256'] == digest(canonical(plan))
            and len(set(certificates)) == len(certificates)
            and scope == observed['scope'], 'scope drift')
    fields(decision['evidence'], *EVIDENCE)
    require(all(sha(v) for v in decision['evidence'].values()) and decision['evidence'] == observed['evidence'],
            'missing or changed evidence')
    for group in ('guest', 'vpn'):
        proof = route['network'][group]
        if isinstance(proof, dict):
            require(proof['networkIsolationSha256'] == decision['evidence']['networkIsolation']
                    and utc(proof['observedUtc']) <= utc(observed['capturedUtc']), 'exclusion evidence drift')
    for snapshot in (decision, observed):
        fields(snapshot['attempts'], *ENVIRONMENTS)
        for environment in ENVIRONMENTS:
            lock = snapshot['attempts'][environment]
            fields(lock, 'environment', 'executor', 'attemptKind', 'attemptSha256', 'revision', 'epoch', 'fenceSha256',
                   'fencedEpoch', 'outcome', 'activeStop')
            require(lock['environment'] == environment and identifier(lock['executor'])
                    and lock['attemptKind'] == 'shared-infrastructure'
                    and sha(lock['attemptSha256']) and sha(lock['fenceSha256'])
                    and all(type(lock[k]) is int for k in ('revision', 'epoch', 'fencedEpoch'))
                    and 2**63 > lock['revision'] >= lock['epoch'] == lock['fencedEpoch'] > 0
                    and lock['outcome'] == 'in-progress' and lock['activeStop'] is False,
                    'missing holder, stop or stale fence')
    require(decision['attempts'] == observed['attempts'], 'attempt drift')
    records = {lock[key] for lock in decision['attempts'].values()
               for key in ('attemptSha256', 'fenceSha256')}
    require(len(records) == 2 * len(ENVIRONMENTS), 'reused attempt or fence receipt')
    return finish


def compare_holders(holders, observed, finish):
    """Compare the pre-mutation AttemptStore projection, never a write permit."""
    fields(holders, *ENVIRONMENTS)
    keys = ('environment', 'executor', 'attemptSha256', 'revision', 'epoch')
    captured = utc(observed['capturedUtc'])
    epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
    for env in ENVIRONMENTS:
        holder = holders[env]
        fields(holder, *keys, 'notBeforeUnixSeconds', 'expiresExclusiveUnixSeconds')
        lock = observed['attempts'][env]
        require(all(type(holder[k]) is type(lock[k]) and holder[k] == lock[k] for k in keys),
                'holder drift')
        start, end = holder['notBeforeUnixSeconds'], holder['expiresExclusiveUnixSeconds']
        require(type(start) is int and type(end) is int
                and epoch + timedelta(seconds=start) <= captured <= finish < epoch + timedelta(seconds=end),
                'holder validity')


def pem(path, expected=None):
    data = read(path)
    blocks = re.findall(rb'-----BEGIN CERTIFICATE-----[ \r\n]+[A-Za-z0-9+/][A-Za-z0-9+/=\s]*-----END CERTIFICATE-----', data)
    require(blocks and b''.join(data.split()) == b''.join(b''.join(blocks).split()), 'certificates only')
    if expected is not None:
        require(len(blocks) == 1 and digest(ssl.PEM_cert_to_DER_cert(blocks[0].decode('ascii'))) == expected,
                'certificate mismatch')


def verify_leaf(directory, role, host, leaf_digest, anchor_digest, now, finish, *, intermediate_digest=None):
    leaf = directory / (role + '.pem')
    anchor = directory / (role + '-root.pem')
    intermediates = directory / (role + '-intermediates.pem')
    pem(leaf, leaf_digest)
    pem(anchor, anchor_digest)

    def openssl(*args):
        return subprocess.run(['openssl', *args], check=True, timeout=10, capture_output=True).stdout

    require(b'CA:TRUE' in openssl('x509', '-in', anchor, '-noout', '-ext', 'basicConstraints'),
            'expected a CA')
    for extension, expected in [('subjectAltName', 'DNS:' + host),
                                ('extendedKeyUsage', 'TLS Web Server Authentication')]:
        lines = openssl('x509', '-in', leaf, '-noout', '-ext', extension).decode('ascii').splitlines()
        require(len(lines) == 2 and lines[1].strip() == expected, 'unexpected certificate profile')
    require(b'CA:TRUE' not in openssl('x509', '-in', leaf, '-noout', '-ext', 'basicConstraints'),
            'CA supplied as server')
    args = ['verify', '-trusted', anchor, '-purpose', 'sslserver', '-verify_hostname', host]
    supplied = intermediates.exists() or intermediates.is_symlink()
    keys = [leaf, anchor]
    if role == 'backend':
        require(supplied == (intermediate_digest is not None), 'backend issuer evidence mismatch')
        if supplied:
            pem(intermediates, intermediate_digest)
            require(b'CA:TRUE' in openssl('x509', '-in', intermediates, '-noout', '-ext', 'basicConstraints'),
                    'expected an intermediate CA')
            keys.append(intermediates)
    elif supplied:
        pem(intermediates)
    if supplied:
        args.extend(['-untrusted', intermediates])
    for instant in (now, finish):
        at = str(int(instant.timestamp()))
        openssl(*args, '-attime', at, leaf)
        if intermediate_digest is not None:
            # The full path check can ignore an unused intermediate for a root-signed leaf.
            openssl('verify', '-partial_chain', '-trusted', intermediates, '-purpose', 'sslserver',
                    '-verify_hostname', host, '-attime', at, leaf)
    return tuple(openssl('x509', '-in', cert, '-noout', '-pubkey') for cert in keys)


def review(directory, now):
    route = record(directory / 'records.json')
    decision = record(directory / 'decision.json')
    observed = record(directory / 'observed.json')
    finish = compare_controls(decision, observed, route, now)
    holders = record(directory / 'holders.json')
    compare_holders(holders, observed, finish)
    scope = decision['scope']
    browser = verify_leaf(directory, 'browser', route['certificate']['hostname'], scope['browserLeafSha256'],
                          route['certificate']['anchorSha256'], now, finish)
    backend = verify_leaf(directory, 'backend', origin(route['administrator']['backend'])[0],
                          scope['backendLeafSha256'], scope['backendAnchorSha256'], now, finish,
                          intermediate_digest=scope.get('backendIntermediateSha256'))
    require(len(set(browser + backend)) == len(browser + backend), 'shared key')
    return {'disposition': 'HOLD', 'deploymentAuthorized': False, 'offlineComparison': 'matched',
            'comparedUtc': now.isoformat(), 'decisionSha256': digest(canonical(decision)),
            'observationSha256': digest(canonical(observed)), 'holdersSha256': digest(canonical(holders)),
            'routeSha256': scope['routeSha256']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    try:
        private_path(args.output.parent, PROJECT)
        target = private_path(args.output, PROJECT)
        write_new(target, canonical(review(args.directory, datetime.now(timezone.utc))))
    except (OSError, ValueError, KeyError, TypeError, RecursionError, OverflowError, subprocess.SubprocessError):
        sys.exit('HOLD: release comparison refused')
    print('HOLD: offline comparison only')


if __name__ == '__main__':
    main()
