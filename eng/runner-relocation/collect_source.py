#!/usr/bin/env python3
"""Read-only, Secret-free cluster source, storage, RBAC, and route observer for Story 4.3.

This script performs strictly read-only kubectl queries, restricts `config` to
`current-context` and `view --minify` without `--raw`, NEVER queries Kubernetes
Secret objects (in any slash/comma/dot-qualified form), fails closed on required
query errors, and NEVER mutates any cluster resource. Its output is an unsigned
sanitized observation; it does not verify Forgejo runner registration, active
Forgejo jobs, host-side DNS/proxy/tunnel paths, or story acceptance.
"""
import argparse
from datetime import datetime, timezone
import ipaddress
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlparse

import prepare


OCI_DIGEST_RE = re.compile(r'sha256:[0-9a-f]{64}')
ALLOWED_KUBECTL_VERBS = {'get', 'auth', 'api-resources', 'config', 'version'}
GET_RESOURCES = {
    'namespace', 'nodes', 'deployment', 'pods', 'serviceaccount', 'rolebinding',
    'role', 'clusterrolebinding', 'pvc', 'pv', 'service', 'configmap',
}
SERVER_PROJECTION = ('config', 'view', '--minify', '-o', 'jsonpath={.clusters[0].cluster.server}')
SECRET_TOKEN_SPLIT_RE = re.compile(r'[,/.=:]')


def _arg_references_secret(arg):
    parts = [seg.lower() for seg in SECRET_TOKEN_SPLIT_RE.split(str(arg)) if seg]
    return any(seg in ('secret', 'secrets') for seg in parts)


def _arg_is_raw_flag(arg):
    lowered = str(arg).lower()
    return lowered == '--raw' or lowered.startswith('--raw=')


def _validate_kubectl_args(args):
    prepare.require(isinstance(args, (list, tuple)) and bool(args), 'non-readonly-kubectl-verb-refused')
    verb = args[0]
    prepare.require(verb in ALLOWED_KUBECTL_VERBS, 'non-readonly-kubectl-verb-refused')
    prepare.require(not any(_arg_is_raw_flag(a) for a in args), 'raw-kubectl-query-refused')
    prepare.require(not any(_arg_references_secret(a) for a in args), 'secret-query-refused')
    if verb == 'get':
        prepare.require(len(args) >= 4 and args[1] in GET_RESOURCES and tuple(args[-2:]) == ('-o', 'json'),
                        'unapproved-kubectl-resource-query')
        selector = args[2:-2]
        if selector and not selector[0].startswith('-'):
            prepare.require(prepare.identifier(selector[0]), 'unapproved-kubectl-resource-query')
            selector = selector[1:]
        prepare.require(
            not selector or tuple(selector) == ('-A',)
            or (len(selector) == 2 and selector[0] == '-n' and prepare.identifier(selector[1])),
            'unapproved-kubectl-resource-query',
        )
    if verb == 'config':
        prepare.require(tuple(args) in (('config', 'current-context'), SERVER_PROJECTION),
                        'non-readonly-kubectl-config-refused')
    if verb == 'auth':
        prepare.require(len(args) >= 2 and args[1] == 'can-i', 'non-readonly-kubectl-verb-refused')


def _run_kubectl(args, *, context=None, kubectl='kubectl', timeout=30):
    _validate_kubectl_args(args)
    cmd = [kubectl]
    if context:
        cmd.extend(['--context', context])
    cmd.extend(args)
    completed = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return completed.returncode, completed.stdout, completed.stderr


def _extract_image_digest(image):
    if not isinstance(image, str):
        return None
    match = OCI_DIGEST_RE.search(image)
    return match.group(0) if match else None


def _extract_deployment_references(pod_spec):
    configmaps = set()
    secret_names = set()
    image_pull_secrets = set()
    for ips in pod_spec.get('imagePullSecrets') or []:
        if isinstance(ips, dict) and ips.get('name'):
            image_pull_secrets.add(ips['name'])
    for vol in pod_spec.get('volumes') or []:
        if isinstance(vol.get('configMap'), dict) and vol['configMap'].get('name'):
            configmaps.add(vol['configMap']['name'])
        if isinstance(vol.get('secret'), dict) and vol['secret'].get('secretName'):
            secret_names.add(vol['secret']['secretName'])
        projected = vol.get('projected') or {}
        for src in projected.get('sources') or []:
            if isinstance(src.get('configMap'), dict) and src['configMap'].get('name'):
                configmaps.add(src['configMap']['name'])
            if isinstance(src.get('secret'), dict) and src['secret'].get('name'):
                secret_names.add(src['secret']['name'])
    for container in (*(pod_spec.get('initContainers') or []), *(pod_spec.get('containers') or [])):
        for ef in container.get('envFrom') or []:
            if isinstance(ef.get('configMapRef'), dict) and ef['configMapRef'].get('name'):
                configmaps.add(ef['configMapRef']['name'])
            if isinstance(ef.get('secretRef'), dict) and ef['secretRef'].get('name'):
                secret_names.add(ef['secretRef']['name'])
        for env in container.get('env') or []:
            vf = env.get('valueFrom') or {}
            if isinstance(vf.get('configMapKeyRef'), dict) and vf['configMapKeyRef'].get('name'):
                configmaps.add(vf['configMapKeyRef']['name'])
            if isinstance(vf.get('secretKeyRef'), dict) and vf['secretKeyRef'].get('name'):
                secret_names.add(vf['secretKeyRef']['name'])
    return sorted(configmaps), sorted(secret_names | image_pull_secrets), sorted(image_pull_secrets)


def _has_projected_sa_token(pod_spec):
    for vol in pod_spec.get('volumes') or []:
        for src in (vol.get('projected') or {}).get('sources') or []:
            if 'serviceAccountToken' in src:
                return True
    return False


def _parse_can_i_list(stdout):
    lines = [line.rstrip() for line in stdout.splitlines() if line.strip()]
    if not lines:
        return []
    entries = []
    for line in lines[1:]:
        leading_space = line[:1].isspace()
        parts = re.split(r'\s{2,}', line.strip())
        if leading_space and len(parts) >= 3:
            entries.append({
                'resource': '',
                'nonResourceUrls': parts[0],
                'resourceNames': parts[1],
                'verbs': parts[2],
            })
        elif len(parts) >= 4:
            entries.append({
                'resource': parts[0],
                'nonResourceUrls': parts[1],
                'resourceNames': parts[2],
                'verbs': parts[3],
            })
        elif len(parts) >= 2:
            entries.append({
                'resource': '' if leading_space else parts[0],
                'nonResourceUrls': parts[0] if leading_space else parts[1],
                'resourceNames': '',
                'verbs': parts[-1],
            })
    return entries


def _parse_kubeadm_subnets(cluster_config_yaml):
    service_subnet = None
    pod_subnet = None
    cp_endpoint = None
    for raw_line in (cluster_config_yaml or '').splitlines():
        line = raw_line.strip()
        if line.startswith('serviceSubnet:'):
            service_subnet = line.split(':', 1)[1].strip().strip('"\'')
        elif line.startswith('podSubnet:'):
            pod_subnet = line.split(':', 1)[1].strip().strip('"\'')
        elif line.startswith('controlPlaneEndpoint:'):
            cp_endpoint = line.split(':', 1)[1].strip().strip('"\'')
    return cp_endpoint, service_subnet, pod_subnet


def _pv_backend_types(pv_spec):
    types = []
    for key in ('local', 'hostPath', 'csi', 'nfs', 'iscsi', 'rbd', 'awsElasticBlockStore',
                'gcePersistentDisk', 'azureDisk'):
        if key in pv_spec:
            types.append(key)
    return types or ['unknown']


def _pv_node_affinity(pv_spec):
    nodes = []
    terms = ((pv_spec.get('nodeAffinity') or {}).get('required') or {}).get('nodeSelectorTerms') or []
    for term in terms:
        for expr in term.get('matchExpressions') or []:
            if expr.get('key') in ('kubernetes.io/hostname', 'topology.kubernetes.io/hostname'):
                nodes.extend(expr.get('values') or [])
    return sorted(set(nodes))


def _classify_host_family(host):
    try:
        addr = ipaddress.ip_address(host)
        return 'ipv6' if addr.version == 6 else 'ipv4'
    except ValueError:
        return 'dns'


def _default_port_for_scheme(scheme):
    return 80 if (scheme or '').lower() == 'http' else 443


def collect_observation(*, runner=_run_kubectl, context=None, namespace='forgejo-runner', deployment='forgejo-runner'):
    prepare.require(prepare.identifier(namespace) and prepare.identifier(deployment), 'invalid-source-name')
    started = datetime.now(timezone.utc).isoformat()
    queries = []
    failed_queries = []

    def query(args, *, required=True):
        _validate_kubectl_args(args)
        rc, out, err = runner(args)
        entry = {'resourceQuery': list(args), 'exitCode': rc}
        queries.append(entry)
        if rc != 0:
            failed_queries.append(entry)
            if required:
                raise RuntimeError(f'required-kubectl-query-failed:{args[0]}')
        return rc, out, err

    def query_json(args, *, required=True):
        rc, out, err = query(args, required=required)
        if rc != 0:
            return rc, None
        parsed = json.loads(out, object_pairs_hook=prepare.unique_object, parse_constant=prepare.reject_constant)
        prepare.require(isinstance(parsed, dict), 'invalid-kubectl-result')
        return rc, parsed

    # Cluster identity & API endpoint
    current_context = context
    if current_context is None:
        _, ctx_out, _ = query(['config', 'current-context'])
        current_context = ctx_out.strip() or None

    _, srv_out, _ = query(SERVER_PROJECTION)
    api_endpoint = srv_out.strip() or None

    _, ks_ns = query_json(['get', 'namespace', 'kube-system', '-o', 'json'])
    cluster_uid = (ks_ns or {}).get('metadata', {}).get('uid')

    # Nodes
    _, nodes_obj = query_json(['get', 'nodes', '-o', 'json'])
    nodes = []
    for item in (nodes_obj or {}).get('items') or []:
        meta = item.get('metadata') or {}
        spec = item.get('spec') or {}
        status = item.get('status') or {}
        nodes.append({
            'name': meta.get('name'),
            'uid': meta.get('uid'),
            'resourceVersion': meta.get('resourceVersion'),
            'addresses': status.get('addresses') or [],
            'podCIDR': spec.get('podCIDR'),
            'podCIDRs': spec.get('podCIDRs') or [],
            'kubeletVersion': (status.get('nodeInfo') or {}).get('kubeletVersion'),
        })

    # Namespace forgejo-runner
    _, ns_obj = query_json(['get', 'namespace', namespace, '-o', 'json'])
    ns_meta = (ns_obj or {}).get('metadata') or {}
    ns_labels = ns_meta.get('labels') or {}
    ns_config_payload = {
        'name': ns_meta.get('name'),
        'labels': ns_labels,
        'finalizers': ((ns_obj or {}).get('spec') or {}).get('finalizers') or [],
    }
    ns_info = {
        'name': ns_meta.get('name'),
        'uid': ns_meta.get('uid'),
        'resourceVersion': ns_meta.get('resourceVersion'),
        'podSecurityEnforce': ns_labels.get('pod-security.kubernetes.io/enforce'),
        'configSha256': prepare.digest(prepare.canonical(ns_config_payload)),
    }

    # Deployment forgejo-runner (including initContainers, imagePullSecrets, configSha256)
    _, dep_obj = query_json(['get', 'deployment', deployment, '-n', namespace, '-o', 'json'])
    dep_meta = (dep_obj or {}).get('metadata') or {}
    dep_spec = (dep_obj or {}).get('spec') or {}
    dep_status = (dep_obj or {}).get('status') or {}
    pod_template = dep_spec.get('template') or {}
    pod_spec = pod_template.get('spec') or {}
    sa_name = pod_spec.get('serviceAccountName') or 'default'
    ref_cms, ref_secrets, image_pull_secrets = _extract_deployment_references(pod_spec)

    source_image_digests = []

    def _summarize_containers(raw_containers):
        result = []
        for c in raw_containers or []:
            img = c.get('image')
            img_digest = _extract_image_digest(img)
            if img_digest and img_digest not in source_image_digests:
                source_image_digests.append(img_digest)
            result.append({
                'name': c.get('name'),
                'image': img,
                'imageDigest': img_digest,
                'privileged': bool((c.get('securityContext') or {}).get('privileged')),
            })
        return result

    init_containers = _summarize_containers(pod_spec.get('initContainers'))
    containers = _summarize_containers(pod_spec.get('containers'))

    dep_config_payload = {
        'name': dep_meta.get('name'),
        'labels': dep_meta.get('labels') or {},
        'replicas': dep_spec.get('replicas'),
        'selector': dep_spec.get('selector') or {},
        'strategy': dep_spec.get('strategy') or {},
        'podTemplate': pod_template,
        'referencedConfigMaps': ref_cms,
        'referencedSecretNames': ref_secrets,
        'imagePullSecrets': image_pull_secrets,
    }
    dep_info = {
        'name': dep_meta.get('name'),
        'uid': dep_meta.get('uid'),
        'resourceVersion': dep_meta.get('resourceVersion'),
        'replicas': dep_spec.get('replicas'),
        'readyReplicas': dep_status.get('readyReplicas', 0),
        'podTemplateSha256': prepare.digest(prepare.canonical(pod_template)),
        'configSha256': prepare.digest(prepare.canonical(dep_config_payload)),
        'serviceAccountName': sa_name,
        'automountServiceAccountToken': pod_spec.get('automountServiceAccountToken'),
        'projectedServiceAccountTokenVolumePresent': _has_projected_sa_token(pod_spec),
        'initContainers': init_containers,
        'containers': containers,
        'imageDigests': sorted(source_image_digests),
        'referencedConfigMaps': ref_cms,
        'referencedSecretNames': ref_secrets,
        'imagePullSecrets': image_pull_secrets,
    }

    # Pods in forgejo-runner + cluster-wide image digest check (spec + ephemeral + status.imageID)
    _, pods_obj = query_json(['get', 'pods', '-n', namespace, '-o', 'json'])
    pods = []
    for item in (pods_obj or {}).get('items') or []:
        meta = item.get('metadata') or {}
        spec = item.get('spec') or {}
        status = item.get('status') or {}
        pods.append({
            'name': meta.get('name'),
            'uid': meta.get('uid'),
            'resourceVersion': meta.get('resourceVersion'),
            'node': spec.get('nodeName'),
            'phase': status.get('phase'),
        })

    _, all_pods_obj = query_json(['get', 'pods', '-A', '-o', 'json'])
    pods_running_source_images = []
    if source_image_digests:
        digest_set = set(source_image_digests)
        for item in (all_pods_obj or {}).get('items') or []:
            meta = item.get('metadata') or {}
            spec = item.get('spec') or {}
            status = item.get('status') or {}
            matched = []
            seen_matches = set()
            for c in (
                *(spec.get('initContainers') or []),
                *(spec.get('containers') or []),
                *(spec.get('ephemeralContainers') or []),
            ):
                d = _extract_image_digest(c.get('image'))
                if d in digest_set and (c.get('name'), d) not in seen_matches:
                    seen_matches.add((c.get('name'), d))
                    matched.append({'container': c.get('name'), 'imageDigest': d, 'source': 'spec'})
            for st in (
                *(status.get('initContainerStatuses') or []),
                *(status.get('containerStatuses') or []),
                *(status.get('ephemeralContainerStatuses') or []),
            ):
                for field in ('imageID', 'image'):
                    d = _extract_image_digest(st.get(field))
                    if d in digest_set and (st.get('name'), d) not in seen_matches:
                        seen_matches.add((st.get('name'), d))
                        matched.append({'container': st.get('name'), 'imageDigest': d, 'source': f'status.{field}'})
            if matched:
                pods_running_source_images.append({
                    'namespace': meta.get('namespace'),
                    'name': meta.get('name'),
                    'uid': meta.get('uid'),
                    'node': spec.get('nodeName'),
                    'matchedContainers': matched,
                })

    # RBAC & ServiceAccount permissions
    sa_subject = f'system:serviceaccount:{namespace}:{sa_name}'
    sa_ns_group = f'system:serviceaccounts:{namespace}'
    _, sa_obj = query_json(['get', 'serviceaccount', sa_name, '-n', namespace, '-o', 'json'])
    sa_meta = (sa_obj or {}).get('metadata') or {}
    sa_info = {
        'name': sa_meta.get('name'),
        'uid': sa_meta.get('uid'),
        'resourceVersion': sa_meta.get('resourceVersion'),
    }

    runner_owned_rbac = []
    shared_group_rbac = []
    _, rb_obj = query_json(['get', 'rolebinding', '-n', namespace, '-o', 'json'])
    for item in (rb_obj or {}).get('items') or []:
        meta = item.get('metadata') or {}
        runner_owned_rbac.append({
            'kind': 'RoleBinding',
            'namespace': namespace,
            'name': meta.get('name'),
            'uid': meta.get('uid'),
            'roleRef': (item.get('roleRef') or {}).get('name'),
        })
    _, roles_obj = query_json(['get', 'role', '-n', namespace, '-o', 'json'])
    for item in (roles_obj or {}).get('items') or []:
        meta = item.get('metadata') or {}
        runner_owned_rbac.append({
            'kind': 'Role',
            'namespace': namespace,
            'name': meta.get('name'),
            'uid': meta.get('uid'),
        })

    _, crb_obj = query_json(['get', 'clusterrolebinding', '-o', 'json'])
    def binds_runner_subject(subject):
        kind, name = subject.get('kind'), subject.get('name')
        return (
            (kind == 'ServiceAccount' and name == sa_name and subject.get('namespace') == namespace)
            or (kind == 'User' and name == sa_subject)
            or (kind == 'Group' and name == sa_ns_group)
        )

    for item in (crb_obj or {}).get('items') or []:
        meta = item.get('metadata') or {}
        role_ref = (item.get('roleRef') or {}).get('name')
        subjects = item.get('subjects') or []
        matching = [subject for subject in subjects if binds_runner_subject(subject)]
        inherited_groups = sorted({
            subject['name'] for subject in subjects
            if subject.get('kind') == 'Group'
            and subject.get('name') in ('system:authenticated', 'system:serviceaccounts')
        })
        binding = {
            'kind': 'ClusterRoleBinding',
            'name': meta.get('name'),
            'uid': meta.get('uid'),
            'resourceVersion': meta.get('resourceVersion'),
            'roleRef': role_ref,
        }
        if matching and len(matching) == len(subjects):
            runner_owned_rbac.append(binding)
        elif matching or inherited_groups:
            shared_group_rbac.append({
                **binding,
                'subjectGroups': inherited_groups,
                'doNotDeleteSharedClusterRbac': True,
            })

    _, cani_out, _ = query(['auth', 'can-i', '--list', '-n', namespace, f'--as={sa_subject}',
                           '--as-group=system:authenticated', '--as-group=system:serviceaccounts',
                           f'--as-group={sa_ns_group}'])
    effective_permissions = _parse_can_i_list(cani_out)

    # Storage & VolumeSnapshot inventory
    _, pvc_obj = query_json(['get', 'pvc', '-n', namespace, '-o', 'json'])
    storage_inventory = []
    for pvc in (pvc_obj or {}).get('items') or []:
        pvc_meta = pvc.get('metadata') or {}
        pvc_spec = pvc.get('spec') or {}
        pvc_status = pvc.get('status') or {}
        vol_name = pvc_spec.get('volumeName')
        entry = {
            'claim': {
                'name': pvc_meta.get('name'),
                'uid': pvc_meta.get('uid'),
                'resourceVersion': pvc_meta.get('resourceVersion'),
            },
            'claimPhase': pvc_status.get('phase'),
            'capacity': pvc_status.get('capacity') or {},
            'storageClassName': pvc_spec.get('storageClassName'),
            'volume': None,
            'reclaimPolicy': None,
            'volumePhase': None,
            'storageBackendTypes': [],
            'nodeAffinityNodes': [],
            'storageErasureVerified': False,
            'providerResidualCheckPerformed': False,
        }
        if vol_name:
            _, pv_obj = query_json(['get', 'pv', vol_name, '-o', 'json'])
            pv_meta = (pv_obj or {}).get('metadata') or {}
            pv_spec = (pv_obj or {}).get('spec') or {}
            pv_status = (pv_obj or {}).get('status') or {}
            entry['volume'] = {
                'name': pv_meta.get('name'),
                'uid': pv_meta.get('uid'),
                'resourceVersion': pv_meta.get('resourceVersion'),
            }
            entry['reclaimPolicy'] = pv_spec.get('persistentVolumeReclaimPolicy')
            entry['volumePhase'] = pv_status.get('phase')
            entry['storageBackendTypes'] = _pv_backend_types(pv_spec)
            entry['nodeAffinityNodes'] = _pv_node_affinity(pv_spec)
        storage_inventory.append(entry)

    _, snap_out, _ = query(['api-resources', '--api-group=snapshot.storage.k8s.io', '-o', 'name'])
    snap_apis = [line.strip() for line in snap_out.splitlines() if line.strip()]

    # Kubernetes-observable cluster route inventory
    observed_routes = []
    if api_endpoint:
        parsed_api = urlparse(api_endpoint)
        if parsed_api.hostname:
            family = _classify_host_family(parsed_api.hostname)
            port = parsed_api.port or _default_port_for_scheme(parsed_api.scheme)
            observed_routes.append({
                'routeId': 'k8s-control-plane-endpoint',
                'category': 'control-plane-endpoint',
                'addressFamily': family,
                'target': parsed_api.hostname,
                'port': port,
                'sniVariant': parsed_api.hostname,
                'mechanism': 'direct-http' if (parsed_api.scheme or '').lower() == 'http' else 'direct-https',
            })

    for node in nodes:
        for addr in node['addresses']:
            if addr.get('type') in ('InternalIP', 'ExternalIP') and addr.get('address'):
                ip = addr['address']
                family = _classify_host_family(ip)
                observed_routes.append({
                    'routeId': f"node-{node['name']}-{addr['type'].lower()}-{family}",
                    'category': 'node-address',
                    'addressFamily': family,
                    'target': ip,
                    'port': 10250,
                    'sniVariant': node['name'],
                    'mechanism': 'direct-tcp',
                })

    _, k8s_svc = query_json(['get', 'service', 'kubernetes', '-n', 'default', '-o', 'json'])
    for ip in ((k8s_svc or {}).get('spec') or {}).get('clusterIPs') or []:
        if ip and ip != 'None':
            family = _classify_host_family(ip)
            observed_routes.append({
                'routeId': f'svc-kubernetes-{family}',
                'category': 'service-cidr',
                'addressFamily': family,
                'target': ip,
                'port': 443,
                'sniVariant': 'kubernetes.default.svc',
                'mechanism': 'direct-https',
            })

    rc_ka, ka_cm = query_json(['get', 'configmap', 'kubeadm-config', '-n', 'kube-system', '-o', 'json'], required=False)
    kubeadm_cp = service_subnet = pod_subnet = None
    if rc_ka == 0 and ka_cm:
        cluster_cfg = (ka_cm.get('data') or {}).get('ClusterConfiguration')
        kubeadm_cp, service_subnet, pod_subnet = _parse_kubeadm_subnets(cluster_cfg)

    finished = datetime.now(timezone.utc).isoformat()
    observation = {
        'schemaVersion': 1,
        'story': '4.3',
        'observationStartedAt': started,
        'observationCompletedAt': finished,
        'scope': 'Read-only sanitized Kubernetes observation of forgejo-runner source and cluster routes',
        'localSanitizedSummary': True,
        'signed': False,
        'remoteMutationPerformed': False,
        'context': current_context,
        'clusterUid': cluster_uid,
        'clusterApiEndpoint': api_endpoint,
        'kubeadmControlPlaneEndpoint': kubeadm_cp,
        'serviceSubnet': service_subnet,
        'podSubnet': pod_subnet,
        'nodes': nodes,
        'namespace': ns_info,
        'deployment': dep_info,
        'pods': pods,
        'podsRunningSourceImagesClusterWide': pods_running_source_images,
        'serviceAccount': sa_info,
        'runnerOwnedRbac': runner_owned_rbac,
        'sharedGroupInheritedRbac': shared_group_rbac,
        'effectivePermissionsCount': len(effective_permissions),
        'effectivePermissionsSummary': effective_permissions,
        'storageInventory': storage_inventory,
        'volumeSnapshotApiResources': snap_apis,
        'observedClusterRoutes': observed_routes,
        'incompleteHostSideRouteCategories': [
            'dns-alias-and-answers',
            'api-ipv4-or-ipv6',
            'load-balancer-or-vip',
            'pod-cidr',
            'management-bastion-or-tunnel',
            'proxy-path',
        ],
        'failedOptionalQueries': failed_queries,
        'externalTargetIdentified': False,
        'registeredRunnerIdentityVerified': False,
        'activeForgejoJobSetVerified': False,
        'completeClusterPathInventoryVerified': False,
        'hostHardeningVerified': False,
        'externalRunnerJobMatrixPassed': False,
        'sourceRemoved': False,
        'storyAcceptanceSatisfied': False,
        'queries': queries,
    }
    prepare.no_sensitive_fields(observation)
    return observation


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--context', default=None, help='Optional kubectl context name')
    parser.add_argument('--kubectl', default='kubectl', help='kubectl binary path')
    parser.add_argument('--namespace', default='forgejo-runner')
    parser.add_argument('--deployment', default='forgejo-runner')
    parser.add_argument('--output', default=None, help='Optional output JSON file path')
    args = parser.parse_args()

    def runner(kargs):
        return _run_kubectl(kargs, context=args.context, kubectl=args.kubectl)

    try:
        observation = collect_observation(
            runner=runner,
            context=args.context,
            namespace=args.namespace,
            deployment=args.deployment,
        )
    except (ValueError, KeyError, TypeError, AttributeError, RuntimeError, OSError, subprocess.SubprocessError):
        sys.stderr.write('Source observation failed closed.\n')
        sys.exit(2)

    rendered = prepare.canonical(observation)
    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(rendered)
    else:
        print(rendered.decode(), end='')


if __name__ == '__main__':
    main()
