"""Phase B refusals and retained offline evidence checks."""
import copy
import hashlib
import json
import unittest

import yaml

from environment_components import render_components
from test_chart import HELM, fixture_values, graph
from verify_phase_b_state_stores import NAMESPACE, ROOT, UniqueMappingLoader, render_chart, synthetic_values


EVIDENCE = ROOT / '_bmad-output/implementation-artifacts/evidence/4-17/phase-b-state-store-split'


class PhaseBStateStoreTests(unittest.TestCase):
    def setUp(self):
        self.graph_bytes = (EVIDENCE / 'graph.json').read_bytes()
        self.graph = json.loads(self.graph_bytes)
        self.values = synthetic_values(self.graph)

    def test_retained_fixture_outputs_match_recorded_digests(self):
        proof = json.loads((EVIDENCE / 'proof.json').read_bytes())
        with self.subTest('scope'):
            self.assertTrue(proof['synthetic'])
            self.assertFalse(proof['executionAuthorized'])
            self.assertEqual('BLOCKED_NOT_FOR_EXECUTION', proof['status'])
        for name, digest in proof['outputs'].items():
            with self.subTest(name):
                self.assertEqual(digest, hashlib.sha256((EVIDENCE / name).read_bytes()).hexdigest())
        self.assertEqual(set(proof['producer']), {f'Hexalith.Platform.Composition.{suffix}'
                                                for suffix in ('dll', 'deps.json', 'runtimeconfig.json')})
        self.assertEqual(json.loads((EVIDENCE / 'components.json').read_bytes()),
                         render_components(self.graph, self.values, NAMESPACE))

    def test_refuses_a_baseline_in_both_directions(self):
        reference = graph()
        for current, values, baseline, baseline_values in [
                (self.graph, self.values, reference, fixture_values(reference)),
                (reference, fixture_values(reference), self.graph, self.values),
                (self.graph, self.values, self.graph, self.values)]:
            with self.subTest(current=current.get('stateStoreProfile'), baseline=baseline.get('stateStoreProfile')):
                with self.assertRaisesRegex(ValueError, 'baseline union'):
                    render_components(current, values, NAMESPACE, baseline_graph=baseline, baseline_values=baseline_values)

    def test_refuses_unsafe_state_targets_and_grants(self):
        stores = ('environment', 'phaseB', 'stores')
        cases = [
            (('environment', 'phaseB', 'isolated'), False, 'explicitly isolated'),
            (('environment', 'phaseB', 'namespace'), 'reference', 'exact namespace'),
            (stores + ('statestore', 'host'), '127.0.0.1', 'invalid Component endpoint'),
            (stores + ('statestore', 'host'), 'postgresql://test:test@fixture.invalid', 'invalid authority'),
            (stores + ('statestore', 'port'), True, 'invalid authority'),
            (stores + ('statestore', 'port'), 65536, 'invalid authority'),
            (stores + ('statestore', 'database'), 'Fixture_Phase_B', 'invalid authority'),
            (stores + ('statestore', 'tableName'), 'public.actor_state', 'canonical table identifiers'),
            (stores + ('statestore', 'tableName'), 'x' * 64, 'canonical table identifiers'),
            (stores + ('statestore', 'tableName'), 'pg_authid', 'canonical table identifiers'),
            (stores + ('statestore', 'tableName'), 'select', 'canonical table identifiers'),
            (stores + ('statestore', 'metadataTableName'), 'authorization', 'canonical table identifiers'),
            (stores + ('statestore', 'metadataTableName'), 'actor_state', 'share a data or metadata relation'),
            (stores + ('operational-statestore', 'metadataTableName'), 'actor_state', 'share a data or metadata relation'),
            (stores + ('tenants-statestore', 'tableName'), 'actor_state', 'share a data or metadata relation'),
            (stores + ('statestore', 'connectionStringRef'), 'postgresql://fixture.invalid', 'value-free credential reference'),
            (stores + ('statestore', 'connectionStringRef'), self.values['environment']['phaseB']['stores']['tenants-statestore']['connectionStringRef'],
             'conflicting grant or credential references'),
            (stores + ('statestore', 'grants', 'eventstore', 'policyRef'), 'fixture-operational-statestore-eventstore-admin-policy',
             'conflicting grant or credential references'),
            (stores + ('statestore', 'grants', 'eventstore', 'principalRef'), 'fixture-operational-statestore-eventstore-admin-principal',
             'conflicting grant or credential references'),
            (stores + ('statestore', 'grants', 'eventstore', 'credentialRef'), 'fixture-operational-statestore-eventstore-admin-credential',
             'conflicting grant or credential references'),
            (stores + ('operational-statestore', 'grants', 'eventstore-admin', 'access'), 'operational-dml', 'invalid access class'),
            (stores + ('operational-statestore', 'grants', 'tenants-api'), {}, 'match the store app scopes'),
            (('environment', 'components', 'pubsub', 'type'), 'pubsub.redis', 'Kafka mTLS'),
            (('environment', 'components', 'pubsub', 'metadata', 'disableTls'), 'true', 'valid consumerGroup'),
            (('environment', 'components', 'pubsub', 'metadata', 'oidcClientAssertionKey'), 'literal-test', 'valid consumerGroup'),
            (('environment', 'components', 'pubsub', 'metadata', 'consumerGroup'), 'invalid group', 'valid consumerGroup'),
            (('environment', 'components', 'pubsub', 'secretRefs'), {'brokers': {'name': 'fixture-kafka', 'key': 'brokers'}}, 'Kafka mTLS'),
        ]
        for path, value, refusal in cases:
            with self.subTest(path=path, refusal=refusal):
                values = copy.deepcopy(self.values)
                self.set_at(values, path, value)
                with self.assertRaisesRegex(ValueError, refusal):
                    render_components(self.graph, values, NAMESPACE)

    def test_accepts_a_keyword_allowed_as_an_unquoted_relation(self):
        self.values['environment']['phaseB']['stores']['statestore']['tableName'] = 'between'
        components = render_components(self.graph, self.values, NAMESPACE)
        store = next(c for c in components if c['metadata']['name'] == 'statestore')
        self.assertIn({'name': 'tableName', 'value': 'between'}, store['spec']['metadata'])

    def test_refuses_graph_scope_and_binding_drift(self):
        cases = [
            (('phaseBState', 'stores', 0, 'scopes'), ['eventstore', 'eventstore-admin']),
            (('phaseBState', 'stores', 0, 'actorStateStore'), False),
            (('phaseBState', 'stores', 2, 'keyPrefix'), 'appid'),
            (('phaseBState', 'stores', 1, 'bindings'), []),
            (('phaseBState', 'stores', 0, 'bindings'), [{'appId': 'eventstore', 'configurationKey': 'Unexpected:StateStoreName'}]),
            (('phaseBState', 'resiliency', 'targets', 0, 'store'), 'pubsub'),
            (('phaseBState', 'resiliency', 'policies', 'retries'), {}),
            (('phaseBState', 'resiliency', 'policies', 'retries', 'defaultRetry', 'maxRetries'), 3),
            (('phaseBState', 'resiliency', 'policies', 'circuitBreakers', 'defaultBreaker', 'maxRequests'), True),
            (('workloads', 0, 'environment', 'EventStore__CommandStatus__StateStoreName'), 'statestore'),
            (('workloads', 2, 'environment', 'EventStore__DataProtection__PersistToStateStore'), 'false'),
            (('workloads', 3, 'environment', 'EventStore__DataProtection__PersistToStateStore'), 'true'),
            (('workloads', 3, 'environment', 'Unexpected__StateStoreName'), 'operational-statestore'),
            (('capabilities', 2, 'consumers'), ['eventstore', 'eventstore']),
            (('capabilities', 2, 'consumers'), ['eventstore', 'tenants-api']),
        ]
        for path, value in cases:
            with self.subTest(path=path, value=value):
                graph = copy.deepcopy(self.graph)
                self.set_at(graph, path, value)
                with self.assertRaisesRegex(ValueError, 'Phase B'):
                    render_components(graph, self.values, NAMESPACE)

    def test_components_refuse_chart_state_overrides(self):
        binding = self.values['bindings']['tenants/api']
        binding['configuration']['EventStore'] = '{"DataProtection":{"PersistToStateStore":true}}'
        with self.assertRaisesRegex(ValueError, 'state settings must come from the selected graph'):
            render_components(self.graph, self.values, NAMESPACE)

    def test_real_helm_refuses_profile_mixing_and_an_invocation_only_state_override(self):
        self.assertTrue(HELM, 'Helm 4.2.0 is required')
        values = copy.deepcopy(self.values)
        values['capacityProfile'] = 'PG-FINITE-CAMPAIGN-1'
        result = render_chart(HELM, self.graph_bytes, json.dumps(values).encode())
        self.assertNotEqual(0, result.returncode)
        self.assertIn(b'Phase B requires a separate environment profile', result.stderr)

        graph = copy.deepcopy(self.graph)
        graph['workloads'][3]['inputs'].append({'key': 'EventStore:DataProtection:PersistToStateStore',
                                               'source': 'configuration', 'reference': 'persisttostatestore'})
        values = copy.deepcopy(self.values)
        values['bindings']['tenants/api']['configuration']['EventStore:DataProtection:PersistToStateStore'] = 'true'
        result = render_chart(HELM, json.dumps(graph).encode(), json.dumps(values).encode())
        self.assertNotEqual(0, result.returncode)
        self.assertIn(b'Phase B state settings must come from the selected graph', result.stderr)

    def test_real_helm_refuses_unbound_resiliency_targets(self):
        self.assertTrue(HELM, 'Helm 4.2.0 is required')
        cases = [
            (('phaseBState', 'resiliency', 'targets', 0, 'store'), 'pubsub', b'unknown or duplicate Phase B resiliency target'),
            (('phaseBState', 'resiliency', 'targets', 0, 'timeout'), 'other', b'resiliency target policies differ'),
            (('phaseBState', 'resiliency', 'policies', 'timeouts', 'daprSidecar'), '15s', b'resiliency policies differ'),
            (('phaseBState', 'stores', 0, 'scopes'), ['eventstore-admin'], b'state store scopes differ'),
            (('phaseBState', 'stores', 0, 'scopes'), [], b'state store scopes differ'),
            (('capabilities', 2, 'consumers'), ['tenants'], b'state capability scopes differ'),
            (('workloads', 1, 'appId'), 'unexpected-admin', b'state scope requires its selected workload'),
            (('workloads', 2, 'environment', 'EventStore__DataProtection__PersistToStateStore'), 'false', b'data protection persistence'),
            (('workloads', 3, 'environment', 'EventStore__DataProtection__PersistToStateStore'), 'true', b'data protection persistence'),
        ]
        for path, value, refusal in cases:
            with self.subTest(path=path, value=value):
                graph = copy.deepcopy(self.graph)
                self.set_at(graph, path, value)
                result = render_chart(HELM, json.dumps(graph).encode(), json.dumps(self.values).encode())
                self.assertNotEqual(0, result.returncode)
                self.assertIn(refusal, result.stderr)

    def test_yaml_verifier_refuses_duplicate_mapping_keys(self):
        duplicate = b'scopes: [eventstore]\n---\nspec:\n  scope: [eventstore-admin]\n  scope: [eventstore]\n'
        with self.assertRaisesRegex(ValueError, 'duplicate YAML mapping key'):
            list(yaml.load_all(duplicate, Loader=UniqueMappingLoader))

    @staticmethod
    def set_at(obj, path, value):
        for key in path[:-1]:
            obj = obj[key]
        obj[path[-1]] = value
