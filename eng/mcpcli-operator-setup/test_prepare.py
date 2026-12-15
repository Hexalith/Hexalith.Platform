"""Refusal and chart parity checks; no cluster or domain calls."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import prepare
import seed


class PreparationTests(unittest.TestCase):
    def test_unfilled_template_refuses_before_any_external_tool_or_output(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(prepare, 'run') as run:
            output = Path(directory) / 'packet'
            with self.assertRaisesRegex(ValueError, 'source-revision-required'):
                prepare.prepare(prepare.HERE / 'profile.template.json', prepare.HERE / 'chart/reference-graph.json', output, 'helm', 'skopeo')
            self.assertFalse(output.exists()); run.assert_not_called()

    def test_task_chart_keeps_generic_templates_and_complete_closure(self):
        chart = prepare.ROOT / 'eng/helm-qualification/chart'
        for original in chart.rglob('*'):
            if original.is_file() and original.name != 'reference-graph.json':
                self.assertEqual(original.read_bytes(), (prepare.HERE / 'chart' / original.relative_to(chart)).read_bytes())
        graph = prepare.read(prepare.HERE / 'chart/reference-graph.json')
        self.assertEqual(8, len(graph['workloads']))
        self.assertEqual(prepare.IDENTITIES, {w['identity'] for w in graph['workloads']})

    def test_mutating_subprocesses_refused_before_execution(self):
        for command in (['kubectl', 'apply', '-f', 'anything'], ['skopeo', 'copy', 'a', 'b'], ['helm', 'upgrade', 'anything']):
            with self.subTest(command=command), patch.object(prepare.subprocess, 'run') as run:
                with self.assertRaisesRegex(ValueError, 'external-command-not-read-only'):
                    prepare.run(command)
                run.assert_not_called()

    def test_missing_and_conflicting_source_bindings_refused(self):
        profile = prepare.read(prepare.HERE / 'profile.template.json')
        profile['sourceRevision'] = 'a' * 40
        with patch.object(prepare, 'subprocess_git_revision', return_value='a' * 40):
            with self.assertRaisesRegex(ValueError, 'source-inputs-drift-or-unbound'):
                prepare.validate_profile(profile, prepare.ROOT, prepare.HERE / 'chart/reference-graph.json')

    def test_environment_rejects_external_and_cluster_resources(self):
        for resource in ({'kind': 'ClusterRole', 'metadata': {'name': 'admin'}},
                         {'kind': 'Service', 'metadata': {'name': 'wrong', 'namespace': 'another-app'}}):
            profile = {'environmentManifests': [resource], 'target': {'namespace': 'mcpcli-417-test'}}
            with self.subTest(resource=resource), self.assertRaisesRegex(ValueError, 'external-or-cluster-resource-refused'):
                prepare.environment_documents(profile)

    def test_seed_external_write_refused_before_network(self):
        plan = {'namespace': 'mcpcli-417-test', 'tenant': 'mcpcli-417-test', 'operatorRole': 'TenantContributor',
                'operatorSubject': 'operator', 'forwardedPorts': [18170, 18171],
                'steps': [{'name': name, 'url': 'https://192.168.1.30/api/v1/commands'} for name in seed.STEPS]}
        with patch.object(seed, 'build_opener') as network:
            with self.assertRaisesRegex(ValueError, 'external-seed-write-refused'):
                seed.validate(plan, 'mcpcli-417-test', 'mcpcli-417-test')
            network.assert_not_called()

    def test_uncertain_seed_journal_refuses_reexecution_before_network(self):
        with tempfile.TemporaryDirectory() as journal, patch.object(seed, 'build_opener') as network:
            with self.assertRaisesRegex(ValueError, 'seed-journal-exists-do-not-retry'):
                seed.execute({}, {}, journal)
            network.assert_not_called()


    def imported_build_input_change_refuses(self, fault):
        from guard_fixtures import Control
        for name in ('eng/SourceRestore.props', 'Directory.Build.targets'):
            with self.subTest(input=name), Control() as control, patch.object(
                    prepare, 'subprocess_git_revision', return_value='a' * 40), patch.object(prepare, 'run') as run:
                path = control.root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                if fault != 'added':
                    path.write_bytes((prepare.ROOT / name).read_bytes())
                    control.rebind_source()
                prepare.validate_profile(control.profile, control.root, control.graph)
                if fault == 'deleted':
                    path.unlink()
                elif fault == 'modified':
                    path.write_bytes(path.read_bytes() + b'\n<!-- changed imported build context -->\n')
                else:
                    path.write_bytes((prepare.ROOT / name).read_bytes())
                with self.assertRaisesRegex(ValueError, 'source-inputs-drift-or-unbound'):
                    prepare.validate_profile(control.profile, control.root, control.graph)
                run.assert_not_called()

    def test_modified_imported_source_restore_and_targets_refuse(self):
        self.imported_build_input_change_refuses('modified')

    def test_added_imported_source_restore_and_targets_refuse(self):
        self.imported_build_input_change_refuses('added')

    def test_deleted_imported_source_restore_and_targets_refuse(self):
        self.imported_build_input_change_refuses('deleted')

    def test_profile_and_seed_operator_subject_mismatch_refused_before_tools_or_output(self):
        from guard_fixtures import Control
        from test_seed import plan as build_seed_plan
        with Control() as control, patch.object(
                prepare, 'subprocess_git_revision', return_value='a' * 40), patch.object(
                prepare, 'run') as run, patch.object(seed, 'build_opener') as network:
            prepare.validate_profile(control.profile, control.root, control.graph)
            control.profile['operatorSubject'] = 'reviewed-only-subject'
            with self.assertRaises(ValueError) as caught:
                prepare.validate_profile(control.profile, control.root, control.graph)
            self.assertEqual('operator-subject-mismatch', str(caught.exception))
            self.assertNotIn('reviewed-only-subject', str(caught.exception))
            self.assertNotIn('operator-user', str(caught.exception))
            run.assert_not_called(); network.assert_not_called()

        with Control() as control, patch.object(
                prepare, 'subprocess_git_revision', return_value='a' * 40), patch.object(
                prepare, 'run') as run, patch.object(seed, 'build_opener') as network:
            mismatched_plan = build_seed_plan()
            mismatched_plan['operatorSubject'] = 'seed-only-subject'
            mismatched_plan['steps'][4]['body']['payload']['UserId'] = 'seed-only-subject'
            control.seed.write_text(json.dumps(mismatched_plan))
            control.save_profile()
            with self.assertRaises(ValueError) as caught:
                prepare.prepare(control.profile_path, control.graph, control.output, 'helm', 'skopeo', root=control.root)
            self.assertEqual('operator-subject-mismatch', str(caught.exception))
            self.assertNotIn('seed-only-subject', str(caught.exception))
            self.assertNotIn('operator-user', str(caught.exception))
            self.assertFalse(control.output.exists())
            run.assert_not_called(); network.assert_not_called()

    def test_environment_undeclared_secret_references_refused_across_all_shapes(self):
        from guard_fixtures import Control
        cases = [
            ('secretKeyRef-undeclared-name', lambda pod: pod['containers'][0]['env'].append(
                {'name': 'DB_PASS', 'valueFrom': {'secretKeyRef': {'name': 'secret-leaked-name', 'key': 'password'}}})),
            ('secretKeyRef-missing-key', lambda pod: pod['containers'][0]['env'].append(
                {'name': 'DB_PASS', 'valueFrom': {'secretKeyRef': {'name': 'task-channel', 'key': 'missing-key'}}})),
            ('secretKeyRef-invalid-shape', lambda pod: pod['containers'][0]['env'].append(
                {'name': 'DB_PASS', 'valueFrom': {'secretKeyRef': {'name': 'task-channel'}}})),
            ('volume-secret-undeclared-name', lambda pod: pod['volumes'].append(
                {'name': 'tls', 'secret': {'secretName': 'secret-leaked-volume'}})),
            ('volume-secret-missing-key', lambda pod: pod['volumes'].append(
                {'name': 'tls', 'secret': {'secretName': 'task-channel', 'items': [{'key': 'missing-item-key', 'path': 't'}]}})),
            ('volume-secret-missing-secretName', lambda pod: pod['volumes'].append(
                {'name': 'tls', 'secret': {'items': [{'key': 'token', 'path': 't'}]}})),
            ('volume-secret-missing-item-key', lambda pod: pod['volumes'].append(
                {'name': 'tls', 'secret': {'secretName': 'task-channel', 'items': [{'path': 't'}]}})),
            ('projected-secret-undeclared-name', lambda pod: pod['volumes'].append(
                {'name': 'proj', 'projected': {'sources': [{'secret': {'name': 'secret-leaked-projected'}}]}})),
            ('projected-secret-missing-key', lambda pod: pod['volumes'].append(
                {'name': 'proj', 'projected': {'sources': [
                    {'secret': {'name': 'task-channel', 'items': [{'key': 'missing-proj-key', 'path': 't'}]}}
                ]}})),
            ('projected-secret-missing-name', lambda pod: pod['volumes'].append(
                {'name': 'proj', 'projected': {'sources': [{'secret': {'secretName': 'task-channel'}}]}})),
            ('envFrom-secretRef-undeclared-name', lambda pod: pod['containers'][0].setdefault('envFrom', []).append(
                {'secretRef': {'name': 'secret-leaked-envfrom'}})),
            ('envFrom-secretRef-missing-name', lambda pod: pod['containers'][0].setdefault('envFrom', []).append(
                {'secretRef': {}})),
            ('imagePullSecrets-undeclared-name', lambda pod: pod.setdefault('imagePullSecrets', []).append(
                {'name': 'secret-leaked-pull'})),
            ('imagePullSecrets-empty-name', lambda pod: pod.setdefault('imagePullSecrets', []).append(
                {'name': '   '})),
        ]
        for label, mutate in cases:
            with self.subTest(case=label), Control() as control, patch.object(
                    prepare, 'subprocess_git_revision', return_value='a' * 40), patch.object(
                    prepare, 'run') as run, patch.object(seed, 'build_opener') as network:
                pod = control.profile['environmentManifests'][3]['spec']['template']['spec']
                mutate(pod)
                control.save_profile()
                with self.assertRaises(ValueError) as caught:
                    prepare.prepare(control.profile_path, control.graph, control.output, 'helm', 'skopeo', root=control.root)
                self.assertEqual('undeclared-secret-reference', str(caught.exception))
                self.assertNotIn('secret-leaked', str(caught.exception))
                self.assertNotIn('missing-', str(caught.exception))
                self.assertFalse(control.output.exists())
                run.assert_not_called(); network.assert_not_called()

    def test_service_account_undeclared_image_pull_secret_refused(self):
        from guard_fixtures import Control
        with Control() as control, patch.object(
                prepare, 'subprocess_git_revision', return_value='a' * 40), patch.object(
                prepare, 'run') as run, patch.object(seed, 'build_opener') as network:
            control.profile['environmentManifests'].append(
                control.document('ServiceAccount', 'task-sa', imagePullSecrets=[{'name': 'undeclared-sa-pull'}]))
            control.save_profile()
            with self.assertRaises(ValueError) as caught:
                prepare.prepare(control.profile_path, control.graph, control.output, 'helm', 'skopeo', root=control.root)
            self.assertEqual('undeclared-secret-reference', str(caught.exception))
            self.assertNotIn('undeclared-sa-pull', str(caught.exception))
            self.assertFalse(control.output.exists())
            run.assert_not_called(); network.assert_not_called()

    def test_declared_environment_secret_references_succeed_for_private_and_external_secrets(self):
        from guard_fixtures import Control
        with Control() as control, patch.object(
                prepare, 'subprocess_git_revision', return_value='a' * 40), patch.object(
                prepare, 'run', side_effect=control.fake_run), patch.object(
                prepare.subprocess, 'run') as external, patch.object(seed, 'build_opener') as network:
            control.profile['privateSecretFiles']['task-data-tls'] = {
                'tls.crt': str(control.secret),
                'tls.key': str(control.secret),
            }
            control.profile['environmentManifests'].extend([
                control.document('ExternalSecret', 'ext-target-obj', spec={'target': {'name': 'ext-rendered-secret'}}),
                control.document('ExternalSecret', 'ext-default-secret', spec={}),
                control.document('ServiceAccount', 'task-sa', imagePullSecrets=[{'name': 'task-registry'}]),
            ])
            # ConfigMap data with keys resembling K8s spec fields must not trigger false refusals.
            control.profile['environmentManifests'][0]['data']['volumes'] = 'non-secret-text'
            control.profile['environmentManifests'][0]['data']['envFrom'] = 'non-secret-text'
            pod = control.profile['environmentManifests'][3]['spec']['template']['spec']
            pod['imagePullSecrets'] = [{'name': 'task-registry'}, {'name': 'ext-default-secret'}]
            pod['containers'][0]['env'].extend([
                {'name': 'CHANNEL_TOKEN', 'valueFrom': {'secretKeyRef': {'name': 'task-channel', 'key': 'token'}}},
                {'name': 'EXT_VALUE', 'valueFrom': {'secretKeyRef': {'name': 'ext-rendered-secret', 'key': 'any-key'}}},
            ])
            pod['containers'][0]['envFrom'] = [
                {'secretRef': {'name': 'task-channel'}},
                {'secretRef': {'name': 'ext-rendered-secret'}},
                {'configMapRef': {'name': 'task-components'}},
            ]
            pod['volumes'].extend([
                {'name': 'whole-private', 'secret': {'secretName': 'task-data-tls'}},
                {'name': 'keyed-private', 'secret': {'secretName': 'task-data-tls', 'items': [{'key': 'tls.crt', 'path': 'tls.crt'}]}},
                {'name': 'whole-external', 'secret': {'secretName': 'ext-default-secret'}},
                {'name': 'projected-refs', 'projected': {'sources': [
                    {'secret': {'name': 'task-data-tls', 'items': [{'key': 'tls.key', 'path': 'tls.key'}]}},
                    {'secret': {'name': 'ext-rendered-secret'}},
                    {'configMap': {'name': 'task-components'}},
                ]}},
            ])
            control.save_profile()
            packet = prepare.prepare(control.profile_path, control.graph, control.output, 'helm', 'skopeo', root=control.root)
            self.assertEqual('review-required', packet['status'])
            self.assertFalse(packet['applyAuthorized'])
            self.assertTrue((control.output / 'review.json').is_file())
            external.assert_not_called(); network.assert_not_called()

    def test_validate_secret_references_checks_docs_components_and_malformed_shapes(self):
        profile = {'values': {'imagePullSecret': 'pull'}, 'privateSecretFiles': {'pull': {'.dockerconfigjson': '/x'}, 'app': {'token': '/x'}}}
        prepare.validate_secret_references(
            [{'kind': 'Deployment', 'spec': {'template': {'spec': {
                'imagePullSecrets': [{'name': 'pull'}],
                'volumes': [{'name': 'v', 'secret': {'secretName': 'app', 'items': [{'key': 'token', 'path': 't'}]}}],
                'containers': [{'envFrom': [{'secretRef': {'name': 'app'}}]}],
            }}}}],
            [{'kind': 'Component', 'spec': {'metadata': [{'name': 'auth', 'secretKeyRef': {'name': 'app', 'key': 'token'}}]}}],
            [{'kind': 'ExternalSecret', 'metadata': {'name': 'ext-obj'}, 'spec': {'target': {'name': 'ext-target'}}},
             {'kind': 'StatefulSet', 'spec': {'template': {'spec': {
                 'volumes': [{'name': 'p', 'projected': {'sources': [{'secret': {'name': 'ext-target', 'items': [{'key': 'k', 'path': 'k'}]}}]}}]
             }}}}],
            profile,
        )
        malformed_cases = [
            ('doc-undeclared-volume', [{'volumes': [{'secret': {'secretName': 'undeclared'}}]}], [], []),
            ('doc-undeclared-projected', [{'volumes': [{'projected': {'sources': [{'secret': {'name': 'undeclared'}}]}}]}], [], []),
            ('doc-undeclared-envfrom', [{'envFrom': [{'secretRef': {'name': 'undeclared'}}]}], [], []),
            ('doc-undeclared-pull', [{'imagePullSecrets': [{'name': 'undeclared'}]}], [], []),
            ('component-missing-key', [], [{'spec': {'metadata': [{'secretKeyRef': {'name': 'app', 'key': 'wrong'}}]}}], []),
            ('external-secret-target-overrides-metadata', [], [], [
                {'kind': 'ExternalSecret', 'metadata': {'name': 'ext-obj'}, 'spec': {'target': {'name': 'ext-target'}}},
                {'envFrom': [{'secretRef': {'name': 'ext-obj'}}]},
            ]),
            ('non-dict-secretKeyRef', [{'secretKeyRef': 'bad'}], [], []),
            ('non-list-volumes', [{'volumes': 'bad'}], [], []),
            ('non-dict-volume-secret', [{'volumes': [{'secret': None}]}], [], []),
            ('non-list-volume-items', [{'volumes': [{'secret': {'secretName': 'app', 'items': 'bad'}}]}], [], []),
            ('non-list-projected-sources', [{'volumes': [{'projected': {'sources': 'bad'}}]}], [], []),
            ('non-list-envFrom', [{'envFrom': 'bad'}], [], []),
            ('non-list-imagePullSecrets', [{'imagePullSecrets': 'bad'}], [], []),
        ]
        for label, docs, components, environment in malformed_cases:
            with self.subTest(case=label):
                with self.assertRaises(ValueError) as caught:
                    prepare.validate_secret_references(docs, components, environment, profile)
                self.assertEqual('undeclared-secret-reference', str(caught.exception))

    def test_nested_kind_configmap_cannot_bypass_secret_validation(self):
        from guard_fixtures import Control
        cases = [
            ('volume-secret', lambda pod: (
                pod.__setitem__('kind', 'ConfigMap'),
                pod['volumes'].append({'name': 's', 'secret': {'secretName': 'bypass-secret'}}),
            )),
            ('projected-secret', lambda pod: (
                pod.__setitem__('kind', 'ConfigMap'),
                pod['volumes'].append({'name': 'p', 'projected': {'sources': [{'secret': {'name': 'bypass-projected'}}]}}),
            )),
            ('envFrom-secretRef', lambda pod: (
                pod.__setitem__('kind', 'ConfigMap'),
                pod['containers'][0].__setitem__('kind', 'ConfigMap'),
                pod['containers'][0].setdefault('envFrom', []).append({'secretRef': {'name': 'bypass-envfrom'}}),
            )),
            ('imagePullSecrets', lambda pod: (
                pod.__setitem__('kind', 'ConfigMap'),
                pod.setdefault('imagePullSecrets', []).append({'name': 'bypass-pull'}),
            )),
        ]
        for label, mutate in cases:
            with self.subTest(case=label), Control() as control, patch.object(
                    prepare, 'subprocess_git_revision', return_value='a' * 40), patch.object(
                    prepare, 'run') as run, patch.object(seed, 'build_opener') as network:
                pod = control.profile['environmentManifests'][3]['spec']['template']['spec']
                mutate(pod)
                control.save_profile()
                with self.assertRaises(ValueError) as caught:
                    prepare.prepare(control.profile_path, control.graph, control.output, 'helm', 'skopeo', root=control.root)
                self.assertEqual('undeclared-secret-reference', str(caught.exception))
                self.assertNotIn('bypass-', str(caught.exception))
                self.assertFalse(control.output.exists())
                run.assert_not_called(); network.assert_not_called()

        # Real top-level ConfigMap data/binaryData with keys named volumes/envFrom/imagePullSecrets still pass.
        profile = {'values': {'imagePullSecret': 'pull'}, 'privateSecretFiles': {'pull': {'.dockerconfigjson': '/x'}}}
        prepare.validate_secret_references(
            [],
            [],
            [{'kind': 'ConfigMap', 'metadata': {'name': 'cm'},
              'data': {'volumes': 'text', 'envFrom': 'text', 'imagePullSecrets': 'text'},
              'binaryData': {'volumes': 'dGV4dA==', 'envFrom': 'dGV4dA=='}}],
            profile,
        )


if __name__ == '__main__':
    unittest.main()
