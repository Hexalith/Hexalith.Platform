"""Offline contracts for selecting a campaign Dapr release without mixing pins."""

import copy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

import campaign_capacity as capacity
import campaign_environment as environment
import campaign_lifecycle as lifecycle


class CampaignDaprTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.scratch = Path(scratch.name)
        root = Path(__file__).resolve().parent
        lock_path = root / 'dapr-1.19.2.json'
        lock = json.loads(lock_path.read_bytes())['dapr']
        self.toolchain = json.loads((root / 'toolchain.json').read_bytes())
        self.legacy_chart = self.toolchain['dapr']['sha256']
        self.toolchain['dapr'] = {name: lock[name] for name in ('version', 'url', 'sha256')}
        self.images = {name: pin['releaseTag'] + '@' + pin['indexDigest'] for name, pin in lock['images'].items()}
        self.runtime = {'version': '1.19.2', 'image': self.images['daprd'],
                        'linuxAmd64Manifest': lock['images']['daprd']['linuxAmd64'].split('@', 1)[1]}
        self.profile = {'inputs': {'toolchain': [self.write('toolchain', self.toolchain)],
                                   'runtimeImages': [self.write('runtime', self.runtime)],
                                   'source': [{'path': str(lock_path), 'sha256': sha256(lock_path.read_bytes()).hexdigest()}]}}
        self.plan = {'assets': {'dapr': {'sha256': lock['sha256']}}, 'environment': {'daprImages': self.images.copy()}}

    def write(self, name, value):
        path = self.scratch / name
        raw = capacity.canonical(value)
        path.write_bytes(raw)
        return {'path': str(path), 'sha256': sha256(raw).hexdigest()}

    def test_selects_both_exact_runtime_paths_without_changing_their_topology(self):
        expected = copy.deepcopy(self.profile)
        values, images = lifecycle.campaign_dapr(self.profile, self.plan)
        self.assertEqual(self.images, images)
        self.assertEqual('1.19.2', values['global']['tag'])
        self.assertEqual(self.images['daprd'], values['dapr_sidecar_injector']['image']['name'])
        self.assertEqual(3, values['global']['ha']['replicaCount'])
        self.assertEqual('1Gi', values['dapr_scheduler']['cluster']['storageSize'])
        self.assertEqual(expected, self.profile)

        legacy = {key: value.replace(':1.19.2@', ':1.18.7@') for key, value in self.images.items()}
        old_toolchain = json.loads(Path(capacity.__file__).with_name('toolchain.json').read_bytes())
        self.profile['inputs'].update(source=[], toolchain=[self.write('toolchain', old_toolchain)],
                                      runtimeImages=[self.write('runtime', {**self.runtime, 'version': '1.18.7', 'image': legacy['daprd']})])
        old_values, old_images = lifecycle.campaign_dapr(self.profile, {
            'assets': {'dapr': {'sha256': self.legacy_chart}}, 'environment': {'daprImages': legacy}})
        self.assertIsNone(old_images)
        self.assertEqual(environment.dapr_values(legacy), old_values)

    def test_refuses_unbound_or_tampered_release_lock(self):
        locks = self.profile['inputs']['source']
        self.profile['inputs']['source'] = []
        with self.assertRaisesRegex(capacity.CapacityError, 'runtime-lock-unbound'):
            capacity.dapr_selection(self.profile)
        self.profile['inputs']['source'] = [{**locks[0], 'sha256': '0' * 64}]
        with self.assertRaisesRegex(capacity.CapacityError, 'input-drifted'):
            capacity.dapr_selection(self.profile)

    def test_refuses_wrong_index_manifest_chart_and_control_plane_image(self):
        for field, drift in (('image', self.runtime['image'].split('@')[0] + '@sha256:' + '0' * 64),
                             ('linuxAmd64Manifest', 'sha256:' + '0' * 64)):
            with self.subTest(field=field):
                self.profile['inputs']['runtimeImages'] = [self.write('runtime', {**self.runtime, field: drift})]
                with self.assertRaisesRegex(capacity.CapacityError, 'runtime-lock-drifted'):
                    lifecycle.campaign_dapr(self.profile, self.plan)
        self.profile['inputs']['runtimeImages'] = [self.write('runtime', self.runtime)]
        wrong_chart = {**self.plan, 'assets': {'dapr': {'sha256': self.legacy_chart}}}
        with self.assertRaisesRegex(ValueError, 'asset-pin-drift'):
            lifecycle.campaign_dapr(self.profile, wrong_chart)
        self.plan['environment']['daprImages']['scheduler'] = self.images['scheduler'].replace(':1.19.2@', ':1.18.7@')
        with self.assertRaisesRegex(ValueError, 'dapr-images-drift'):
            lifecycle.campaign_dapr(self.profile, self.plan)

    def test_refuses_reporter_override_and_accepts_the_injector_default(self):
        annotations = {}
        reporter = {'kind': 'Job', 'spec': {'template': {'metadata': {'annotations': annotations}}}}
        environment.validate_dapr_overrides([reporter], self.images['daprd'])
        annotations['dapr.io/sidecar-image'] = self.images['daprd'].replace(':1.19.2@', ':1.18.1@')
        with self.assertRaisesRegex(ValueError, 'dapr-sidecar-override-drift'):
            environment.validate_dapr_overrides([reporter], self.images['daprd'])
        annotations['dapr.io/sidecar-image'] = self.images['daprd']
        environment.validate_dapr_overrides([reporter], self.images['daprd'])

    def test_refuses_swapped_controller_images_and_changed_injector_default(self):
        def controller(kind, name, component, size=None):
            container = {'image': self.images[component]}
            spec = {'replicas': 3, 'template': {'spec': {'containers': [container]}}}
            if size:
                spec['volumeClaimTemplates'] = [{'spec': {'storageClassName': 'standard',
                                                          'resources': {'requests': {'storage': size}}}}]
            return {'kind': kind, 'metadata': {'name': name}, 'spec': spec}, container

        operator, operator_container = controller('Deployment', 'dapr-operator', 'operator')
        sentry, sentry_container = controller('Deployment', 'dapr-sentry', 'sentry')
        injector, injector_container = controller('Deployment', 'dapr-sidecar-injector', 'injector')
        placement, _ = controller('StatefulSet', 'dapr-placement-server', 'placement', '256Mi')
        scheduler, _ = controller('StatefulSet', 'dapr-scheduler-server', 'scheduler', '1Gi')
        rendered = [operator, sentry, injector, placement, scheduler]
        injector_container['env'] = [{'name': 'SIDECAR_IMAGE', 'value': self.images['daprd']}]
        environment.validate_dapr_render(rendered, self.images)

        operator_container['image'], sentry_container['image'] = self.images['sentry'], self.images['operator']
        with self.assertRaisesRegex(ValueError, 'dapr-rendered-image-drift'):
            environment.validate_dapr_render(rendered, self.images)
        operator_container['image'], sentry_container['image'] = self.images['operator'], self.images['sentry']
        injector_container['env'][0]['value'] = self.images['daprd'].replace(':1.19.2@', ':1.18.7@')
        with self.assertRaisesRegex(ValueError, 'dapr-rendered-image-drift'):
            environment.validate_dapr_render(rendered, self.images)
