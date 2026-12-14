"""Render forward-only Dapr Components from the release graph and environment profile."""
import ipaddress
import json
import re
from urllib.parse import urlsplit


PHASE_B = 'eventstore-5.16-phase-b'
PHASE_B_STORES = {
    'statestore': ('eventstore', 'EventStore:StateStoreComponentPath', True, {'eventstore': 'actor-dml'}, ()),
    'operational-statestore': (
        'eventstore', 'EventStore:OperationalStateStoreComponentPath', False,
        {'eventstore': 'operational-dml', 'eventstore-admin': 'read-only'},
        (('eventstore', 'EventStore:CommandStatus:StateStoreName'),
         ('eventstore', 'EventStore:Projections:CheckpointStateStoreName'),
         ('eventstore', 'EventStore:Projections:ReadModelStateStoreName'),
         ('eventstore-admin', 'AdminServer:StateStoreName'))),
    'tenants-statestore': (
        'tenants', 'Tenants:StateStoreComponentPath', False, {'tenants': 'tenant-dml'},
        (('tenants', 'EventStore:Projections:ReadModelStateStoreName'),
         ('tenants', 'EventStore:DataProtection:StateStoreName'))),
}
PHASE_B_IDENTITIES = {'eventstore': 'eventstore/gateway', 'eventstore-admin': 'eventstore/admin', 'tenants': 'tenants/domain'}
PHASE_B_POLICIES = {
    'retries': {'defaultRetry': {'policy': 'exponential', 'maxInterval': '15s', 'maxRetries': 10}},
    'timeouts': {'daprSidecar': '5s'},
    'circuitBreakers': {'defaultBreaker': {'maxRequests': 1, 'interval': '60s', 'timeout': '60s', 'trip': 'consecutiveFailures > 5'}},
}
STATE_SETTING = re.compile(r'(?:StateStore|StateStoreName|StateStoreComponentPath|ResiliencyConfigPath)(?:__|$)', re.I)
SQL_IDENTIFIER = re.compile(r'[a-z_][a-z0-9_]{0,62}')
# PostgreSQL 18 ColId excludes RESERVED_KEYWORD and TYPE_FUNC_NAME_KEYWORD (parser/gram.y and kwlist.h).
SQL_DISALLOWED_RELATIONS = frozenset('''
    all analyse analyze and any array as asc asymmetric authorization binary both case cast check
    collate collation column concurrently constraint create cross current_catalog current_date
    current_role current_schema current_time current_timestamp current_user default deferrable desc
    distinct do else end except false fetch for foreign freeze from full grant group having ilike in
    initially inner intersect into is isnull join lateral leading left like limit localtime
    localtimestamp natural not notnull null offset on only or order outer overlaps placing primary
    references returning right select session_user similar some symmetric system_user table tablesample
    then to trailing true union unique user using variadic verbose when where window with
'''.split())
KAFKA_REFS = ('brokers', 'caCert', 'clientCert', 'clientKey')
KAFKA_TLS = {'authType': 'mtls', 'disableTls': 'false', 'skipVerify': 'false'}

DNS_NAME = re.compile(r'[a-z0-9]([-a-z0-9]*[a-z0-9])?([.][a-z0-9]([-a-z0-9]*[a-z0-9])?)*')
PROVIDERS = {'state': 'state.', 'pubsub': 'pubsub.', 'configuration': 'configuration.',
             'secret': 'secretstores.', 'conversation': 'conversation.'}
CREDENTIAL_KEY = re.compile(
    r'(password|pwd|clientsecret|signingkey|authenticationtokens?|accesstokens?|apikeys?|accesskey|'
    r'accountkey|masterkey|sharedaccesskey|passphrase|credentials?|privatekey|appchanneltoken|'
    r'daprapitoken|apidaprtoken|authorization|secrets?|tokens?)(__|$)|connectionstrings?$', re.I)
CREDENTIAL_VALUE = re.compile(
    r'(?:^|[;,\s])(?:password|pwd|user[ _]*id|uid|user[ _]*name|access[ _]*token|'
    r'authentication[ _]*token|token|api[ _-]*key|client[ _]*secret|secret|authorization|'
    r'access[ _]*key|account[ _]*key|master[ _]*key|shared[ _]*access[ _]*key|passphrase|'
    r'credentials?|private[ _]*key)\s*=', re.I)


def _endpoint(address, selection):
    if not isinstance(address, str) or not re.fullmatch(
            r'(https|rediss)://[a-zA-Z0-9.-]+(:[0-9]{1,5})?(/[a-zA-Z0-9._~/-]*)?'
            r'|postgresql://[a-zA-Z0-9.-]+(:[0-9]{1,5})?(/[a-zA-Z0-9._~/-]*)?'
            r'\?sslmode=(verify-full|require|verify-ca)', address):
        raise ValueError('Component endpoint requires a non-secret TLS URL')
    url = urlsplit(address)
    host = url.hostname.rstrip('.')
    if not DNS_NAME.fullmatch(host) or host == 'localhost' or host.endswith('.localhost') or len(host) > 253:
        raise ValueError('invalid Component endpoint hostname')
    if re.fullmatch(r'(0x[0-9a-f]+|[0-9]+)([.](0x[0-9a-f]+|[0-9]+))*', host):
        ip = ipaddress.IPv4Address(host)
        if int(ip) >> 24 in (0, 127):
            raise ValueError('invalid Component endpoint address')
    if url.port == 0 or selection not in ('authority', 'url') or selection == 'authority' and url.port is None:
        raise ValueError('invalid Component endpoint format or port')
    return url.netloc if selection == 'authority' else address


def _binding_spec(capability, values):
    name = capability['name']
    binding = values['environment']['components'][name]
    provider = binding['type']
    if binding['name'] != name or not provider.startswith(PROVIDERS[capability['kind']]) or re.search('local|echo', provider, re.I):
        raise ValueError(f'profile binding differs from Component {name}')
    metadata = binding.get('metadata', {})
    if provider.endswith('.redis') and str(metadata.get('enableTLS')).lower() != 'true':
        raise ValueError(f'Component {name} requires native Redis TLS')
    endpoint_key, credential_key = binding['endpointMetadataKey'], binding['credentialMetadataKey']
    if any(not re.fullmatch('[A-Za-z][A-Za-z0-9]*', key) for key in (endpoint_key, credential_key)) or endpoint_key.lower() == credential_key.lower():
        raise ValueError(f'Component {name} requires distinct endpoint and credential metadata keys')
    credential = _secret_ref(binding['credential'])
    endpoint = _endpoint(values['endpoints'][binding['endpoint']], binding.get('endpointFormat', 'url'))
    entries = [{'name': endpoint_key, 'value': endpoint}, {'name': credential_key, 'secretKeyRef': credential}]
    entries.extend(_metadata_entries(name, metadata, {endpoint_key.lower(), credential_key.lower()}))
    return {'type': provider, 'version': 'v1', 'metadata': entries}


def _secret_ref(reference):
    if (not isinstance(reference, dict) or set(reference) != {'name', 'key'}
            or not isinstance(reference['name'], str) or len(reference['name']) > 253 or not DNS_NAME.fullmatch(reference['name'])
            or not isinstance(reference['key'], str) or not re.fullmatch('[-a-zA-Z0-9._]{1,253}', reference['key'])):
        raise ValueError('Component requires a value-free credential reference')
    return dict(reference)


def _metadata_entries(name, metadata, seen):
    for key, value in sorted(metadata.items()):
        if (value is None or isinstance(value, (dict, list)) or not key or key.lower() in seen
                or CREDENTIAL_KEY.search(key) or CREDENTIAL_VALUE.search(str(value))
                or re.search('://|localhost|127[.]', str(value), re.I)
                or key.lower() == 'skipverify' and str(value).lower() != 'false'):
            raise ValueError(f'Component {name} has unsafe or ambiguous provider metadata at {key}')
        seen.add(key.lower())
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        yield {'name': key, 'value': value if isinstance(value, str) else json.dumps(value, allow_nan=False)}


def _phase_b_graph(graph):
    candidate = graph.get('phaseBState')
    if not isinstance(candidate, dict) or set(candidate) != {'stores', 'resiliency'}:
        raise ValueError('Phase B state graph is missing or incomplete')
    stores = candidate['stores']
    if not isinstance(stores, list) or len(stores) != len(PHASE_B_STORES):
        raise ValueError('Phase B requires exactly three state stores')
    workloads = {w['appId']: w for w in graph['workloads']}
    if len(workloads) != len(graph['workloads']) or any(
            workloads.get(app, {}).get('identity') != identity for app, identity in PHASE_B_IDENTITIES.items()):
        raise ValueError('Phase B state requires the selected EventStore, Admin and Tenants app identities')
    expected_environment = {app: {} for app in workloads}
    expected_capabilities = {}
    seen = set()
    for store in stores:
        name = store.get('name')
        if name in seen or name not in PHASE_B_STORES:
            raise ValueError('Phase B contains an unknown or duplicate state store')
        seen.add(name)
        path_app, path_key, actor, grants, bindings = PHASE_B_STORES[name]
        if (store != {'name': name, 'type': 'state.postgresql', 'version': 'v1', 'actorStateStore': actor, 'keyPrefix': 'none',
                      'componentPathAppId': path_app, 'componentPathKey': path_key, 'scopes': list(grants),
                      'bindings': [{'appId': app, 'configurationKey': key} for app, key in bindings]}
                or type(store['actorStateStore']) is not bool):
            raise ValueError('Phase B store shape, scope or binding differs from the selected contract')
        expected_capabilities[name] = ('authoritative-restore', list(grants))
        expected_environment[path_app][path_key.replace(':', '__')] = '/etc/hexalith/environment/' + name + '.yaml'
        for app, key in bindings:
            expected_environment[app][key.replace(':', '__')] = name
    expected_environment['eventstore']['EventStore__ResiliencyConfigPath'] = '/etc/hexalith/environment/resiliency.yaml'
    expected_environment['tenants']['EventStore__DataProtection__PersistToStateStore'] = 'true'
    state = [c for c in graph['capabilities'] if c['kind'] == 'state']
    if len(state) != len(expected_capabilities) or {
            c['name']: (c['recovery'], c['consumers']) for c in state} != expected_capabilities:
        raise ValueError('Phase B state capability inventory differs from the selected contract')
    for app, workload in workloads.items():
        actual = {key: value for key, value in workload['environment'].items() if STATE_SETTING.search(key)}
        if actual != expected_environment[app] or any(
                STATE_SETTING.search(declaration['key'].replace(':', '__')) for declaration in workload['inputs']):
            raise ValueError('Phase B workload has a missing or unexpected state setting')
    resiliency = candidate['resiliency']
    targets = [{'store': store['name'], 'retry': 'defaultRetry', 'timeout': 'daprSidecar',
                'circuitBreaker': 'defaultBreaker'} for store in stores]
    if (not isinstance(resiliency, dict) or set(resiliency) != {'appId', 'configurationKey', 'policies', 'targets'}
            or resiliency['appId'] != 'eventstore' or resiliency['configurationKey'] != 'EventStore:ResiliencyConfigPath'
            or resiliency['targets'] != targets):
        raise ValueError('Phase B resiliency targets differ from the selected contract')
    if json.dumps(resiliency['policies'], sort_keys=True) != json.dumps(PHASE_B_POLICIES, sort_keys=True):
        raise ValueError('Phase B resiliency policy values differ from the selected contract')
    return {store['name']: store for store in stores}


def _phase_b_specs(graph, values, namespace):
    stores = _phase_b_graph(graph)
    if any(_has_state_setting(binding.get(field, {})) for binding in values.get('bindings', {}).values()
           for field in ('configuration', 'credentials')):
        raise ValueError('Phase B state settings must come from the selected graph')
    environment = values.get('environment', {})
    phase = environment.get('phaseB')
    if (not isinstance(phase, dict) or set(phase) != {'environmentId', 'namespace', 'isolated', 'stores'}
            or phase['isolated'] is not True or phase['namespace'] != namespace or not _is_identifier(phase['environmentId'])):
        raise ValueError('Phase B requires the explicitly isolated environment and exact namespace')
    targets = phase['stores']
    if not isinstance(targets, dict) or set(targets) != set(stores):
        raise ValueError('Phase B physical target inventory differs from the selected stores')

    specs, relations, connection_refs = {}, set(), set()
    grant_refs = {field: set() for field in ('policyRef', 'principalRef', 'credentialRef')}
    for name, target in targets.items():
        if not isinstance(target, dict) or set(target) != {
                'host', 'port', 'database', 'tableName', 'metadataTableName', 'connectionStringRef', 'grants'}:
            raise ValueError('Phase B PostgreSQL target must describe host, port, database, tables and grant references')
        host, port, db = (target[field] for field in ('host', 'port', 'database'))
        if (not _is_identifier(host) or '.' not in host or type(port) is not int or not 1 <= port <= 65535
                or not isinstance(db, str) or not SQL_IDENTIFIER.fullmatch(db)):
            raise ValueError('Phase B PostgreSQL target has an invalid authority or database')
        _endpoint(f'postgresql://{host}:{port}/{db}?sslmode=verify-full', 'url')
        metadata = [{'name': field, 'value': str(target[field])} for field in ('host', 'port', 'database')]
        for field in ('tableName', 'metadataTableName'):
            table = target[field]
            if (not isinstance(table, str) or not SQL_IDENTIFIER.fullmatch(table)
                    or table.startswith('pg_') or table in SQL_DISALLOWED_RELATIONS):
                raise ValueError('Phase B PostgreSQL target requires explicit canonical table identifiers')
            # A DNS alias must not make a same-named relation in the same database appear independent.
            if (db, table) in relations:
                raise ValueError('Phase B PostgreSQL targets share a data or metadata relation')
            relations.add((db, table))
            metadata.append({'name': field, 'value': table})
        connection_ref = _secret_ref(target['connectionStringRef'])
        _add_distinct_ref(connection_refs, (connection_ref['name'], connection_ref['key']))
        metadata.append({'name': 'connectionString', 'secretKeyRef': connection_ref})
        actor = stores[name]['actorStateStore']
        metadata.extend([{'name': 'actorStateStore', 'value': 'true' if actor else 'false'}, {'name': 'keyPrefix', 'value': 'none'}])
        expected_grants = PHASE_B_STORES[name][3]
        if 'read-only' in expected_grants.values():
            metadata.append({'name': 'cleanupInterval', 'value': '0'})
        specs[name] = {'type': stores[name]['type'], 'version': stores[name]['version'], 'metadata': metadata}
        grants = target['grants']
        if not isinstance(grants, dict) or set(grants) != set(expected_grants):
            raise ValueError('Phase B grants must match the store app scopes')
        for app, grant in grants.items():
            if (not isinstance(grant, dict) or set(grant) != {'access', *grant_refs}
                    or grant['access'] != expected_grants[app]):
                raise ValueError('Phase B app grant has an invalid access class')
            for field, refs in grant_refs.items():
                if not _is_identifier(grant[field]):
                    raise ValueError('Phase B app grant requires value-free references')
                _add_distinct_ref(refs, grant[field])

    bindings = environment.get('components')
    if not isinstance(bindings, dict) or set(bindings) != {c['name'] for c in graph['capabilities'] if c['kind'] != 'state'}:
        raise ValueError('Phase B non-state environment binding inventory differs from the graph')
    for capability in graph['capabilities']:
        if capability['kind'] == 'pubsub':
            name = capability['name']
            binding = bindings[name]
            if (not isinstance(binding, dict) or set(binding) != {'name', 'type', 'secretRefs', 'metadata'}
                    or binding['name'] != name or binding['type'] != 'pubsub.kafka'
                    or not isinstance(binding['secretRefs'], dict) or set(binding['secretRefs']) != set(KAFKA_REFS)
                    or not isinstance(binding['metadata'], dict)):
                raise ValueError('Phase B pubsub requires Kafka mTLS metadata references')
            entries = []
            for key in KAFKA_REFS:
                reference = _secret_ref(binding['secretRefs'][key])
                _add_distinct_ref(connection_refs, (reference['name'], reference['key']))
                entries.append({'name': key, 'secretKeyRef': reference})
            entries.extend({'name': key, 'value': value} for key, value in KAFKA_TLS.items())
            for key, value in binding['metadata'].items():
                if key != 'consumerGroup' or not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9._-]{1,255}', value):
                    raise ValueError('Phase B Kafka literal metadata accepts only a valid consumerGroup')
                entries.append({'name': key, 'value': value})
            specs[name] = {'type': 'pubsub.kafka', 'version': 'v1', 'metadata': entries}
    return specs


def _has_state_setting(value):
    if isinstance(value, str) and value.lstrip().startswith(('{', '[')):
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            return False
    if isinstance(value, dict):
        return any(STATE_SETTING.search(key.replace(':', '__')) or _has_state_setting(child) for key, child in value.items())
    return isinstance(value, list) and any(_has_state_setting(child) for child in value)


def _is_identifier(value):
    return isinstance(value, str) and len(value) <= 253 and DNS_NAME.fullmatch(value) and all(
        len(label) <= 63 for label in value.split('.'))


def _add_distinct_ref(seen, reference):
    if reference in seen:
        raise ValueError('Phase B contains conflicting grant or credential references')
    seen.add(reference)


def _components(graph, values, namespace, phase_specs=None):
    """Consume the same checked graph and profile used by the application Helm render."""
    workloads = {workload['appId'] for workload in graph['workloads']}
    components = {}
    for capability in graph['capabilities']:
        name = capability['name']
        scopes = capability['consumers']
        if not isinstance(name, str) or len(name) > 253 or not DNS_NAME.fullmatch(name):
            raise ValueError('invalid Dapr Component name')
        if name in components:
            raise ValueError(f'duplicate Dapr Component in release graph: {name}')
        if not isinstance(scopes, list) or not scopes or len(scopes) != len(set(scopes)) or not set(scopes) <= workloads:
            raise ValueError(f'Component {name} requires unique, declared workload scopes')
        secret_store = phase_specs is not None and name in phase_specs
        spec = phase_specs[name] if secret_store else _binding_spec(capability, values)
        document = {'apiVersion': 'dapr.io/v1alpha1', 'kind': 'Component',
                    'metadata': {'name': name, 'namespace': namespace},
                    'spec': spec, 'scopes': sorted(scopes)}
        if secret_store:
            document['auth'] = {'secretStore': 'openbao'}
        components[name] = (capability['kind'], capability['recovery'], document)
    return components


def render_components(graph, values, namespace, *, baseline_graph=None, baseline_values=None):
    """Combine separately validated baseline and candidate release inputs for one environment.

    A same-name Component must serve both generations with the same provider contract and
    recovery class. The writer can expand its scopes. A binding replacement requires a
    separately named Component until the previous release stops depending on it.
    """
    if not isinstance(namespace, str) or len(namespace) > 63 or not re.fullmatch(r'[a-z0-9]([-a-z0-9]*[a-z0-9])?', namespace):
        raise ValueError('Component namespace must be a Kubernetes DNS label')
    if (baseline_graph is None) != (baseline_values is None):
        raise ValueError('baseline graph and profile must be supplied together')
    profile = graph.get('stateStoreProfile')
    if (profile != values.get('stateStoreProfile') or profile not in (None, PHASE_B)
            or ('phaseBState' in graph) != (profile == PHASE_B)
            or ('phaseB' in values.get('environment', {})) != (profile == PHASE_B)):
        raise ValueError('Component graph and environment state store profiles differ')
    if baseline_graph is not None and (profile is not None or any(
            key in baseline_graph or key in baseline_values for key in ('stateStoreProfile', 'phaseBState'))
            or 'phaseB' in baseline_values.get('environment', {})):
        raise ValueError('Phase B requires isolation and refuses a baseline union')
    phase_specs = _phase_b_specs(graph, values, namespace) if profile == PHASE_B else None
    union = _components(graph, values, namespace, phase_specs)
    if baseline_graph is not None:
        for name, baseline in _components(baseline_graph, baseline_values, namespace).items():
            if name not in union:
                union[name] = baseline
                continue
            current = union[name]
            if current[:2] != baseline[:2] or current[2]['spec'] != baseline[2]['spec']:
                raise ValueError(f'incompatible baseline and candidate Dapr Component: {name}')
            current[2]['scopes'] = sorted(set(current[2]['scopes']) | set(baseline[2]['scopes']))
    return [union[name][2] for name in sorted(union)]
