"""Run once per minute on overlapping private master event exports. No network access."""
import argparse
import json
import os
from pathlib import Path
import secrets
import sys
import tempfile
import time

from prepare import canonical, digest, private_path, reject_json_constant, require, unique_json_object

PROJECT = Path(__file__).resolve().parents[2]
CLIENT = 'hexalith-recovery'


def alerts(export):
    realm, client = export['realmId'], export['recoveryClientUuid']
    require(export['realm'] == 'master' and all(isinstance(s, str) and s for s in (realm, client)), 'binding')
    for stream in ('events', 'adminEvents'):
        require(isinstance(export[stream], list), 'event list')
        for event in export[stream]:
            require(event['realmId'] == realm, 'foreign realm')
            if stream == 'events':
                kind = event['type']
                if kind not in ('CLIENT_LOGIN', 'CLIENT_LOGIN_ERROR') or event['clientId'] != CLIENT:
                    continue
            else:
                actor = event['authDetails']
                if actor['realmId'] != realm or actor['clientId'] not in (client, CLIENT):
                    continue
                kind = 'ADMIN_EVENT'
            require(type(event['time']) is int and event['time'] > 0 and
                    isinstance(event['id'], str) and event['id'], 'invalid event')
            yield kind, event['time'], digest(canonical([realm, stream, event['id']]))


def poll(source, outbox):
    outbox = private_path(outbox, PROJECT)
    require(outbox.is_dir(), 'private outbox')
    if source is None:
        pending = [('CUSTODY_UNSEAL', time.time_ns() // 1000000, secrets.token_hex(32))]
    else:
        private_path(source.parent, PROJECT)
        path = private_path(source, PROJECT, file=True)
        require(path.stat().st_nlink == 1, 'linked export')
        export = json.loads(path.read_bytes(), object_pairs_hook=unique_json_object, parse_constant=reject_json_constant)
        pending = alerts(export)

    for kind, occurred, ref in pending:
        notice = dict(clientId=CLIENT, type=kind, eventTimeMs=occurred, reference=ref)
        target = outbox / (ref + '.json')
        with tempfile.NamedTemporaryFile(dir=outbox) as tmp:
            tmp.write(canonical(dict(notice, receivedTimeMs=time.time_ns() // 1000000)))
            tmp.flush()
            os.fsync(tmp.fileno())
            try:
                os.link(tmp.name, target)
            except FileExistsError:
                saved = json.loads(private_path(target, PROJECT, file=True).read_bytes())
                require(all(saved[k] == v for k, v in notice.items()), 'outbox mismatch')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--export', type=Path)
    source.add_argument('--unseal', action='store_true', help='Notify only. Never opens custody material.')
    parser.add_argument('outbox', type=Path)
    args = parser.parse_args()
    try:
        poll(args.export, args.outbox)
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        sys.exit('HOLD · check private event export and alert outbox')


if __name__ == '__main__':
    main()
