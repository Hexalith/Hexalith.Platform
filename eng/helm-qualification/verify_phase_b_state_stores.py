#!/usr/bin/env python3
"""Verify and optionally retain the synthetic Phase B state-store render offline."""
import argparse
from collections.abc import Hashable
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import yaml

from environment_components import PHASE_B, render_components
from test_chart import fixture_values


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CHART = HERE / 'chart'
MODEL = ROOT / 'src/Hexalith.Platform.Composition'
DECLARATIONS = HERE / 'fixtures/phase-b.synthetic.json'
ATTEMPT = ROOT / 'docs/implementation/story-4-17-phase-b-attempt-manifest.draft.json'
EVENTSTORE_COMMIT = 'd66002db98ba5147decff3c10739f293bd16a240'
CONTRACT_PATH = 'docs/architecture/candidates/eventstore-postgresql-state-stores.yaml'
CONTRACT_SHA = '167ac5257825661b00423738f2e3bc4f2fd3ffc36e4f5932cc412b7fe348c079'
POLICIES_PATH = 'deploy/dapr/resiliency.yaml'
POLICIES_SHA = '19949aeb4ca6e9974718da4bd941f0aa96117e870f804a93459907d5ce33d3fc'
ATTEMPT_SHA = 'bc6994fe8a2a2936d730a4e2ec79f724a9debedc2347405ff58a2a09e1bb83e5'
REFERENCE_GRAPH_SHA = '4a1441cd251cc7bc40beb5a5e44a11ce6fe190bb26590e68b9e70b41f61b5922'
REFERENCE_COMPONENTS_SHA = '83e35a4fc43eb2aea63ad356728f842c66aeaeb224a14f171e2d3351c068afae'
HELM_BINARY_SHA = 'bf1e2f933afaaab981b4dce6f0caea951635539336f463780ad479de5408f869'
NAMESPACE = 'fixture-phase-b'
MOUNT = '/etc/hexalith/environment/'
STATE_ENV = re.compile(r'(?:StateStore|StateStoreName|StateStoreComponentPath|ResiliencyConfigPath)(?:__|$)', re.I)


class UniqueMappingLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        self.flatten_mapping(node)
        mapping = {}
        for key, value in self.construct_pairs(node, deep=deep):
            if not isinstance(key, Hashable):
                raise ValueError('invalid YAML mapping key')
            if key in mapping:
                raise ValueError('duplicate YAML mapping key')
            mapping[key] = value
        return mapping


def _require(condition, label):
    if not condition:
        raise ValueError(f'Phase B proof mismatch: {label}')


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def _git_bytes(repository, path, digest):
    data = subprocess.run(['git', '-C', repository, 'show', f'{EVENTSTORE_COMMIT}:{path}'],
                          capture_output=True, check=True, timeout=15).stdout
    _require(_sha(data) == digest, path + ' bytes at the pinned EventStore revision')
    return data


def synthetic_values(graph):
    values = fixture_values(graph)
    values['stateStoreProfile'] = PHASE_B
    phase = values['environment']['phaseB'] = {'environmentId': 'fixture-phase-b', 'namespace': NAMESPACE,
                                              'isolated': True, 'stores': {}}
    components = values['environment']['components']
    targets = {
        'statestore': ('actor_state', {'eventstore': 'actor-dml'}),
        'operational-statestore': ('operational_state', {'eventstore': 'operational-dml', 'eventstore-admin': 'read-only'}),
        'tenants-statestore': ('tenant_state', {'tenants': 'tenant-dml'}),
    }
    for store, (table, access_by_app) in targets.items():
        del components[store]
        grants = {}
        for app, access in access_by_app.items():
            ref = f'fixture-{store}-{app}'
            grants[app] = {'access': access, 'policyRef': ref + '-policy', 'principalRef': ref + '-principal',
                           'credentialRef': ref + '-credential'}
        phase['stores'][store] = {
            'host': 'fixture-postgresql.fixture-phase-b-data.svc.cluster.local',
            'port': 5432, 'database': 'fixture_phase_b', 'tableName': table, 'metadataTableName': table + '_metadata',
            'connectionStringRef': {'name': 'fixture-' + store, 'key': 'connectionString'}, 'grants': grants,
        }
    components['pubsub'] = {
        'name': 'pubsub', 'type': 'pubsub.kafka',
        'secretRefs': {key: {'name': 'fixture-kafka', 'key': key} for key in ('brokers', 'caCert', 'clientCert', 'clientKey')},
        'metadata': {'consumerGroup': 'fixture-phase-b'},
    }
    del values['endpoints']['data']
    return values


def _index(items, key, label):
    indexed = {key(item): item for item in items}
    _require(len(indexed) == len(items), 'duplicate ' + label)
    return indexed


def verify_render(contract, hosted_policies, graph, values, objects, components):
    """Compare rendered resources directly to the pinned contract and synthetic inputs."""
    _require(contract['schema'] == 'hexalith.eventstore.postgresql-state-stores.v1', 'contract schema')
    _require(graph['stateStoreProfile'] == PHASE_B, 'selected graph profile')
    _require(not any(obj['kind'] == 'Component' for obj in objects), 'separate environment Component ownership')
    actual_stores = _index([c for c in components if c['spec']['type'].startswith('state.')],
                           lambda c: c['metadata']['name'], 'Component')
    _require(set(actual_stores) == {s['name'] for s in contract['stores']}, 'state Component inventory')
    graph_stores = _index(graph['phaseBState']['stores'], lambda s: s['name'], 'graph state store')
    _require(set(graph_stores) == set(actual_stores), 'graph state store inventory')
    expected_env, expected_targets = {}, {}
    contract_targets = _index(contract['resiliency']['targets'], lambda t: t['store'], 'contract target')
    _require(set(contract_targets) == set(actual_stores), 'contract resiliency coverage')
    definitions = {
        category: {name: hosted_policies[category][name] for name in {target[key] for target in contract_targets.values()}}
        for key, category in (('retry', 'retries'), ('timeout', 'timeouts'), ('circuitBreaker', 'circuitBreakers'))
    }
    graph_resiliency = graph['phaseBState']['resiliency']
    _require(graph_resiliency['configurationKey'] == contract['resiliency']['configurationKey']
             and graph_resiliency['appId'] == 'eventstore' and graph_resiliency['policies'] == definitions
             and _index(graph_resiliency['targets'], lambda t: t['store'], 'graph target') == contract_targets,
             'graph resiliency definitions and targets')
    for store in contract['stores']:
        name = store['name']
        resolved = graph_stores[name]
        _require({field: resolved[field] for field in store} == store, name + ' graph fields')
        path_app = store['componentPathKey'].split(':', 1)[0].lower()
        _require(resolved['componentPathAppId'] == path_app, name + ' component path owner')
        expected_env.setdefault(path_app, {})[store['componentPathKey'].replace(':', '__')] = MOUNT + name + '.yaml'
        for binding in store['bindings']:
            expected_env.setdefault(binding['appId'], {})[binding['configurationKey'].replace(':', '__')] = name
        for app in store['scopes']:
            expected_targets.setdefault(app, {})[name] = {
                'outbound': {field: value for field, value in contract_targets[name].items() if field != 'store'}}
        target = values['environment']['phaseB']['stores'][name]
        component = actual_stores[name]
        _require(component['kind'] == 'Component' and component['apiVersion'] == 'dapr.io/v1alpha1'
                 and component['metadata'] == {'name': name, 'namespace': NAMESPACE}
                 and component['scopes'] == sorted(store['scopes'])
                 and component['auth'] == {'secretStore': 'openbao'}
                 and component['spec']['type'] == store['type'] and component['spec']['version'] == store['version'],
                 name + ' type, version, namespace, scopes or secret store')
        expected_metadata = {
            'actorStateStore': {'value': str(store['actorStateStore']).lower()}, 'keyPrefix': {'value': store['keyPrefix']},
            'tableName': {'value': target['tableName']}, 'metadataTableName': {'value': target['metadataTableName']},
            'connectionString': {'secretKeyRef': target['connectionStringRef']},
            'host': {'value': target['host']}, 'port': {'value': str(target['port'])}, 'database': {'value': target['database']},
        }
        if 'eventstore-admin' in store['scopes']:
            expected_metadata['cleanupInterval'] = {'value': '0'}
        entries = _index(component['spec']['metadata'], lambda entry: entry['name'], name + ' metadata')
        _require({key: {k: v for k, v in entry.items() if k != 'name'} for key, entry in entries.items()} == expected_metadata,
                 name + ' PostgreSQL metadata')

    expected_env['eventstore'][contract['resiliency']['configurationKey'].replace(':', '__')] = MOUNT + 'resiliency.yaml'
    expected_env['tenants']['EventStore__DataProtection__PersistToStateStore'] = 'true'
    deployments = _index([obj for obj in objects if obj['kind'] == 'Deployment'],
                         lambda obj: obj['spec']['template']['metadata']['annotations']['dapr.io/app-id'], 'Deployment')
    workloads = _index(graph['workloads'], lambda w: w['appId'], 'workload')
    _require(set(deployments) == set(workloads) and set(expected_env) < set(workloads), 'deployed and invocation-only app inventory')
    for app, workload in workloads.items():
        pod = deployments[app]['spec']['template']
        env = _index(pod['spec']['containers'][0]['env'], lambda entry: entry['name'].lower(), app + ' variable')
        actual = {entry['name']: entry.get('value') for entry in env.values() if STATE_ENV.search(entry['name'])}
        _require(actual == expected_env.get(app, {}) == {key: value for key, value in workload['environment'].items() if STATE_ENV.search(key)},
                 app + ' exact graph and Helm state environment settings')
        _require(pod['metadata']['annotations']['dapr.io/config'] == 'platform-' + app, app + ' Configuration selection')

    resilient = _index([obj for obj in objects if obj['kind'] == 'Resiliency'], lambda obj: obj['metadata']['name'], 'Resiliency')
    _require(set(resilient) == {'platform-state-' + app for app in expected_targets}, 'Resiliency inventory')
    for app, targets in expected_targets.items():
        policy = resilient['platform-state-' + app]
        _require(policy['apiVersion'] == 'dapr.io/v1alpha1' and policy['metadata']['namespace'] == NAMESPACE and policy['scopes'] == [app]
                 and policy['spec'] == {'policies': definitions, 'targets': {'components': targets}},
                 app + ' scoped outbound resiliency')

    kafka = _index([c for c in components if c['spec']['type'].startswith('pubsub.')],
                   lambda c: c['metadata']['name'], 'broker')
    _require(set(kafka) == {'pubsub'}, 'Kafka-only fixture broker')
    broker = kafka['pubsub']
    entries = _index(broker['spec']['metadata'], lambda entry: entry['name'], 'Kafka metadata')
    _require(broker['spec']['type'] == 'pubsub.kafka' and broker['spec']['version'] == 'v1'
             and broker['scopes'] == ['eventstore', 'tenants'] and broker['auth'] == {'secretStore': 'openbao'},
             'Kafka broker identity, scopes and OpenBao')
    for name, reference in values['environment']['components']['pubsub']['secretRefs'].items():
        _require(entries[name] == {'name': name, 'secretKeyRef': reference}, name + ' OpenBao reference')
    for name, value in {'authType': 'mtls', 'disableTls': 'false', 'skipVerify': 'false'}.items():
        _require(entries[name] == {'name': name, 'value': value}, name + ' Kafka TLS metadata')


def render_chart(helm, graph_bytes, values_bytes):
    with tempfile.TemporaryDirectory(prefix='phase-b-render-') as scratch:
        scratch = Path(scratch)
        chart = scratch / 'chart'
        shutil.copytree(CHART, chart)
        (chart / 'phase-b-graph.json').write_bytes(graph_bytes)
        values_path = scratch / 'values.json'
        values_path.write_bytes(values_bytes)
        return subprocess.run([helm, 'template', 'phase-b-fixture', chart, '--namespace', NAMESPACE, '-f', values_path],
                              capture_output=True, timeout=30)


def producer_digests(composition):
    return {path.name: _sha(path.read_bytes()) for path in
            (composition, composition.with_suffix('.deps.json'), composition.with_suffix('.runtimeconfig.json'))}


def proof(composition, eventstore_repository, helm):
    contract_bytes = _git_bytes(eventstore_repository, CONTRACT_PATH, CONTRACT_SHA)
    policies_bytes = _git_bytes(eventstore_repository, POLICIES_PATH, POLICIES_SHA)
    helm_lock = json.loads((HERE / 'dapr-1.19.2.json').read_bytes())['helm']
    helm_sha = _sha(Path(helm).read_bytes())
    _require(helm_sha == HELM_BINARY_SHA, 'Helm binary from the pinned linux/amd64 archive')
    version = subprocess.run([helm, 'version', '--template', '{{.Version}}'], capture_output=True, check=True, timeout=10).stdout.decode()
    _require(version == 'v' + helm_lock['version'], 'pinned Helm version')
    reference_bytes = (CHART / 'reference-graph.json').read_bytes()
    _require(_sha(reference_bytes) == REFERENCE_GRAPH_SHA, 'retained 4.5 graph bytes')
    reference = json.loads(reference_bytes)
    legacy = render_components(reference, fixture_values(reference), 'reference')
    _require(_sha(json.dumps(legacy, sort_keys=True, separators=(',', ':')).encode()) == REFERENCE_COMPONENTS_SHA,
             'historical synthetic 4.5 Component render')
    attempt_bytes = ATTEMPT.read_bytes()
    _require(_sha(attempt_bytes) == ATTEMPT_SHA, 'retained attempt draft bytes')
    attempt = json.loads(attempt_bytes)
    _require(attempt['status'] == 'BLOCKED_NOT_FOR_EXECUTION' and attempt['executionAuthorized'] is False
             and attempt['executionBundle']['renderedChartAndManifestIndex'] is None
             and attempt['exactAttemptApproval']['signedPayloadRef'] is None
             and attempt['exactAttemptApproval']['signedInputSha256'] is None, 'unchanged attempt boundary')

    producer = producer_digests(composition)
    graph_bytes = subprocess.run(['dotnet', composition, '--describe-phase-b', DECLARATIONS], cwd=ROOT,
                                 capture_output=True, check=True, timeout=30).stdout
    _require(producer_digests(composition) == producer, 'producer bytes stayed fixed during export')
    graph = json.loads(graph_bytes)
    values = synthetic_values(graph)
    values_bytes = _json_bytes(values)
    application_render = render_chart(helm, graph_bytes, values_bytes)
    application_render.check_returncode()
    helm_bytes = application_render.stdout
    components = render_components(graph, values, NAMESPACE)
    objects = [obj for obj in yaml.load_all(helm_bytes, Loader=UniqueMappingLoader) if obj]
    verify_render(yaml.load(contract_bytes, Loader=UniqueMappingLoader), yaml.load(policies_bytes, Loader=UniqueMappingLoader)['spec']['policies'],
                  graph, values, objects, components)
    files = {'graph.json': graph_bytes, 'values.json': values_bytes, 'applications.yaml': helm_bytes,
             'components.json': _json_bytes(components)}
    manifest = {
        'schema': 'hexalith.platform.phase-b-state-store-offline-proof.v1',
        'status': attempt['status'], 'synthetic': True, 'executionAuthorized': False,
        'eventStoreContract': {'commit': EVENTSTORE_COMMIT, 'path': CONTRACT_PATH, 'sha256': _sha(contract_bytes)},
        'eventStoreHostedPolicyDefaults': {'commit': EVENTSTORE_COMMIT, 'path': POLICIES_PATH, 'sha256': _sha(policies_bytes)},
        'helm': {'version': version, 'sha256': helm_sha, 'distributionSha256': helm_lock['sha256']},
        'producer': producer,
        'legacyReferenceComponentsCanonicalSha256': REFERENCE_COMPONENTS_SHA,
        'inputs': {
            str(path.relative_to(ROOT)): _sha(path.read_bytes())
            for path in [
                DECLARATIONS, ATTEMPT, HERE / 'dapr-1.19.2.json', HERE / 'environment_components.py',
                HERE / 'test_chart.py', Path(__file__).resolve(),
                *(ROOT / name for name in ('global.json', 'nuget.config', 'Directory.Build.props', 'Directory.Build.targets',
                                            'Directory.Packages.props', 'eng/builds-tool.lock.json')),
                *(MODEL / name for name in ('PlatformApplicationGraph.cs', 'PlatformDaprBindings.cs',
                                            'PlatformHostedPublishing.cs', 'PlatformPhaseBState.cs', 'PlatformSourceStateWorker.cs',
                                            'Hexalith.Platform.Composition.csproj')),
                *sorted(p for p in CHART.rglob('*') if p.is_file()),
            ]
        },
        'outputs': {name: _sha(data) for name, data in files.items()},
    }
    return {**files, 'proof.json': _json_bytes(manifest)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--composition', type=Path, required=True, help='Built Platform Composition DLL')
    parser.add_argument('--eventstore-repo', type=Path, required=True, help='Local Git repository containing the pinned contract')
    parser.add_argument('--helm', type=Path, required=True, help='Helm binary from the pinned distribution')
    evidence = parser.add_mutually_exclusive_group()
    evidence.add_argument('--output', type=Path, help='Fresh directory for raw synthetic evidence')
    evidence.add_argument('--compare', type=Path, help='Compare render bytes and input identities with retained evidence')
    args = parser.parse_args()
    try:
        files = proof(args.composition.resolve(), args.eventstore_repo.resolve(), args.helm.resolve())
        if args.output:
            args.output.mkdir()
            for name, data in files.items():
                (args.output / name).write_bytes(data)
        if args.compare:
            _require(set(files) == {p.name for p in args.compare.iterdir()}, 'retained evidence inventory')
            for name, data in files.items():
                retained = (args.compare / name).read_bytes()
                if name == 'proof.json':
                    # Check the reproducible inputs and outputs separately from locally built binaries.
                    current, previous = json.loads(data), json.loads(retained)
                    del current['producer'], previous['producer']
                    _require(current == previous, 'retained input and output digest index')
                else:
                    _require(retained == data, name + ' retained evidence bytes')
    except subprocess.CalledProcessError as error:
        parser.exit(1, (error.stderr or b'').decode() + str(error) + '\n')
    except (OSError, ValueError, KeyError, yaml.YAMLError, subprocess.TimeoutExpired) as error:
        parser.exit(1, str(error) + '\n')
    print(files['proof.json'].decode(), end='')


if __name__ == '__main__':
    main()
