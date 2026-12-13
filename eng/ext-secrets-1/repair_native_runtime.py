#!/usr/bin/env python3
"""Repair only this installation's scoped components/ACLs/images; never initialize its enrolled registry."""
import base64
import errno
import json
import os
from pathlib import Path
import stat
import sys
import time
from datetime import datetime, timezone

from deploy_native_registry import eventstore_component_environment
from install_isolated_registry import Installer, NS, canonical, kube, kjson, sha
from native_journal import durable_write, journal_lock
from preload_isolated_image import preload
from registry_redis import components, native_acl, INTERNAL_REPLAY_ACL

WORKLOAD_NAMES = ('eventstore', 'tenants', 'inventory')
WRITER_NAMES = ('eventstore', 'tenants')
JOURNAL_NAME = 'native-runtime-repair.json'
LOCK_NAME = 'native-runtime-repair.lock'
MAX_JOURNAL_BYTES = 1024 * 1024
VALID_PHASES = (
    'Prepared',
    'ScopedComponentsAndAclWritten',
    'ImagesAndAuthenticationUpdated',
    'ReadyForReadOnlyVerification',
)
WRITER_KEYS = frozenset({'name', 'uid', 'replicas'})
ALLOWED_JOURNAL_KEYS = frozenset({
    'writers',
    'phase',
    'nativeInitializationRepeated',
    'contractOperations',
    'aclSha256',
    'componentReferences',
    'nativeAclDryRun',
    'observedAt',
    'eventstoreImage',
    'inventoryImage',
    'independentWorkloadCredentialReference',
})


def _validate_replicas(name, value):
    if type(value) is not int or value < 0:
        raise RuntimeError('native-runtime-repair-invalid-replicas:' + name)
    return value


def _validate_writers(writers, expected_uids):
    if not isinstance(writers, list):
        raise RuntimeError('native-runtime-repair-journal-invalid-writers')
    by_name = {}
    for entry in writers:
        if not isinstance(entry, dict) or set(entry.keys()) != WRITER_KEYS:
            raise RuntimeError('native-runtime-repair-journal-invalid-writer-entry')
        name = entry['name']
        if not isinstance(name, str) or name not in WRITER_NAMES:
            raise RuntimeError('native-runtime-repair-journal-unexpected-writer')
        if name in by_name:
            raise RuntimeError('native-runtime-repair-journal-duplicate-writer:' + name)
        uid = entry['uid']
        if not isinstance(uid, str) or not uid or uid != expected_uids[name]:
            raise RuntimeError('native-runtime-repair-journal-writer-uid-mismatch:' + name)
        replicas = _validate_replicas(name, entry['replicas'])
        by_name[name] = {'name': name, 'uid': uid, 'replicas': replicas}
    missing = [name for name in WRITER_NAMES if name not in by_name]
    if missing:
        raise RuntimeError('native-runtime-repair-journal-missing-writers:' + ','.join(missing))
    return [by_name[name] for name in WRITER_NAMES]


def _read_regular_journal_bytes(path):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    except FileNotFoundError:
        return None
    except OSError as error:
        if error.errno == errno.ELOOP:
            raise RuntimeError('native-runtime-repair-journal-symlink-refused') from None
        raise RuntimeError('native-runtime-repair-journal-unreadable') from None
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise RuntimeError('native-runtime-repair-journal-not-regular-file')
        if info.st_size > MAX_JOURNAL_BYTES:
            raise RuntimeError('native-runtime-repair-journal-too-large')
        chunks = []
        total = 0
        while True:
            chunk = os.read(fd, min(65536, MAX_JOURNAL_BYTES + 1 - total))
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_JOURNAL_BYTES:
                raise RuntimeError('native-runtime-repair-journal-too-large')
            chunks.append(chunk)
        return b''.join(chunks)
    finally:
        os.close(fd)


def load_existing_journal(path, expected_uids):
    raw = _read_regular_journal_bytes(path)
    if raw is None:
        return None
    try:
        journal = json.loads(raw.decode('utf-8'))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise RuntimeError('native-runtime-repair-journal-corrupt') from None
    if not isinstance(journal, dict):
        raise RuntimeError('native-runtime-repair-journal-invalid-schema')
    if set(journal.keys()) - ALLOWED_JOURNAL_KEYS:
        raise RuntimeError('native-runtime-repair-journal-unexpected-fields')
    phase = journal.get('phase')
    if not isinstance(phase, str) or phase not in VALID_PHASES:
        raise RuntimeError('native-runtime-repair-journal-invalid-phase')
    if journal.get('nativeInitializationRepeated') is not False:
        raise RuntimeError('native-runtime-repair-journal-invalid-schema')
    operations = journal.get('contractOperations')
    if type(operations) is not int or operations != 0:
        raise RuntimeError('native-runtime-repair-journal-invalid-schema')
    preserved = dict(journal)
    preserved['writers'] = _validate_writers(journal.get('writers'), expected_uids)
    return preserved


def repair(installer, eventstore_image, inventory_image):
    evidence = Path(installer.evidence)
    lock_path = evidence / LOCK_NAME
    if lock_path.is_symlink():
        raise RuntimeError('native-runtime-repair-lock-symlink-refused')
    with journal_lock(lock_path):
        return _repair_locked(installer, evidence, eventstore_image, inventory_image)


def _repair_locked(installer, evidence, eventstore_image, inventory_image):
    before = json.loads((evidence / 'installation-references.json').read_text())['installedResources']
    expected_uids = {}
    for name in WORKLOAD_NAMES:
        uid = before['Deployment/' + NS + '/' + name]['uid']
        if not isinstance(uid, str) or not uid:
            raise RuntimeError('native-runtime-repair-invalid-reference-uid:' + name)
        if name in WRITER_NAMES:
            expected_uids[name] = uid
    path = evidence / JOURNAL_NAME
    journal = load_existing_journal(path, expected_uids)
    deployments = {}
    for name in WORKLOAD_NAMES:
        value = kjson('get', 'deployment', name, '-n', NS)
        if value['metadata']['uid'] != before['Deployment/' + NS + '/' + name]['uid']:
            raise RuntimeError('new-workload-uid-changed:' + name)
        deployments[name] = value
    fresh_writers = None
    if journal is None:
        fresh_writers = []
        for name in WRITER_NAMES:
            spec = deployments[name].get('spec')
            replicas = spec.get('replicas') if isinstance(spec, dict) else None
            fresh_writers.append({
                'name': name,
                'uid': deployments[name]['metadata']['uid'],
                'replicas': _validate_replicas(name, replicas),
            })
    preload(installer, eventstore_image)
    preload(installer, inventory_image)
    if journal is None:
        writers = [dict(item) for item in fresh_writers]
        journal = {
            'writers': [dict(item) for item in fresh_writers],
            'phase': 'Prepared',
            'nativeInitializationRepeated': False,
            'contractOperations': 0,
        }
        durable_write(path, journal, create_only=True)
    else:
        writers = [dict(item) for item in journal['writers']]
    try:
        for item in writers:
            kube('scale', 'deployment', item['name'], '-n', NS, '--replicas=0')
        for _ in range(45):
            if not any(pod['metadata']['labels'].get('app') in ['eventstore', 'tenants'] for pod in kjson('get', 'pods', '-n', NS)['items']):
                break
            time.sleep(1)
        else:
            raise RuntimeError('new-native-writers-not-stopped')
        for app in ['eventstore', 'tenants']:
            for component in components(app):
                name = component['metadata']['name']
                if name.startswith('eventstore-'):
                    installer.create(component)
                else:
                    existing = kjson('get', 'component', name, '-n', NS)
                    if existing['metadata']['uid'] != before['Component/' + NS + '/' + name]['uid']:
                        raise RuntimeError('new-component-uid-changed:' + name)
                    kube('patch', 'component', name, '-n', NS, '--type=merge', '--patch-file=/dev/stdin',
                         data=canonical({'spec': component['spec'], 'scopes': component['scopes']}))
        passwords = {name: installer.secret_field('ext-secrets-1-registry-state-credentials', name) for name in ['eventstore', 'tenants', 'inventory']}
        maintenance = installer.secret_field('ext-secrets-1-registry-maintenance', 'password')
        acl = INTERNAL_REPLAY_ACL + '\n' + '\n'.join(native_acl(name, password) for name, password in passwords.items()) + '\n'
        acl += 'user registry-maintenance on >' + maintenance + ' resetkeys resetchannels ~* -@all +ping +info +bgsave +lastsave +dbsize +scan +shutdown +acl|dryrun +acl|load\n'
        kube('patch', 'secret', 'ext-secrets-1-registry-redis-acl', '-n', NS, '--type=merge', '--patch-file=/dev/stdin',
             data=canonical({'data': {'users.acl': base64.b64encode(acl.encode()).decode()}}))
        journal.update(phase='ScopedComponentsAndAclWritten', aclSha256=sha(acl.encode()),
                       componentReferences=[NS + '/Component/' + item['metadata']['name'] for app in ['eventstore', 'tenants'] for item in components(app)])
        durable_write(path, journal)
        old_pod_uid = kjson('get', 'pod', 'registry-state-0', '-n', NS)['metadata']['uid']
        kube('delete', 'pod', 'registry-state-0', '-n', NS, '--wait=false')
        for _ in range(60):
            pods = kjson('get', 'pods', '-n', NS)['items']
            current = next((pod for pod in pods if pod['metadata']['name'] == 'registry-state-0' and pod['metadata']['uid'] != old_pod_uid), None)
            if current and any(condition['type'] == 'Ready' and condition['status'] == 'True' for condition in current.get('status', {}).get('conditions', [])):
                break
            time.sleep(1)
        else:
            raise RuntimeError('isolated-redis-acl-startup-not-ready')
        script = 'IFS= read -r REDISCLI_AUTH || exit 65; export REDISCLI_AUTH; exec redis-cli --no-auth-warning --user registry-maintenance "$@"'
        observations = []
        for app in ['eventstore', 'tenants']:
            for key, should_allow in [(app + '||metadata-only-permission-probe', True),
                                     (('tenants' if app == 'eventstore' else 'eventstore') + '||metadata-only-permission-probe', False)]:
                result = kube('exec', '-i', '-n', NS, 'registry-state-0', '--', 'sh', '-c', script, 'sh', 'ACL', 'DRYRUN', app, 'HGET', key, 'value', data=maintenance.encode() + b'\n').stdout.decode().strip()
                allowed = result == 'OK'
                if allowed != should_allow:
                    raise RuntimeError('native-redis-workload-scope-check-failed')
                observations.append({'workload': app, 'keyNamespace': key.split('||')[0], 'allowed': allowed, 'commandExecuted': False})
        journal['nativeAclDryRun'] = observations
        for name, image in [('eventstore', eventstore_image), ('inventory', inventory_image)]:
            deployment = kjson('get', 'deployment', name, '-n', NS)
            containers = deployment['spec']['template']['spec']['containers']
            application = next(container for container in containers if container['name'] == name)
            application['image'] = image
            application['env'] = [item for item in application['env'] if item['name'] != 'Inventory__CallerAuthority']
            if name == 'eventstore':
                changes = eventstore_component_environment()
                application['env'] = [item for item in application['env'] if item['name'] not in changes] + [{'name': key, 'value': value} for key, value in changes.items()]
            kube('patch', 'deployment', name, '-n', NS, '--type=merge', '--patch-file=/dev/stdin', data=canonical({'spec': {'template': {'spec': {'containers': containers}}}}))
        journal['phase'] = 'ImagesAndAuthenticationUpdated'
        durable_write(path, journal)
    finally:
        restore_error = None
        for item in writers:
            try:
                current = kjson('get', 'deployment', item['name'], '-n', NS)
                if current['metadata']['uid'] == item['uid']:
                    kube('scale', 'deployment', item['name'], '-n', NS, '--replicas=' + str(item['replicas']))
            except Exception as error:
                if restore_error is None:
                    restore_error = error
        if restore_error is not None:
            raise restore_error
    for app in ['eventstore', 'tenants', 'inventory']:
        kube('rollout', 'status', 'deployment/' + app, '-n', NS, '--timeout=120s', timeout=125)
    journal.update(phase='ReadyForReadOnlyVerification', observedAt=datetime.now(timezone.utc).isoformat(),
                   eventstoreImage=eventstore_image, inventoryImage=inventory_image, independentWorkloadCredentialReference=None)
    durable_write(path, journal)


if __name__ == '__main__':
    instance = Installer(sys.argv[1])
    instance.created = json.loads((instance.evidence / 'created-resource-references.json').read_text())
    try:
        repair(instance, sys.argv[2], sys.argv[3])
        print('new native runtime scoped and restarted; independent workload trust inputs remain absent')
    finally:
        instance.close()
