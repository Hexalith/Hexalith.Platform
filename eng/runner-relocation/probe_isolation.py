#!/usr/bin/env python3
"""In-job container cluster isolation and absent-credential probe for Story 4.3.

Designed to run inside a Forgejo CI job container on the isolated external runner
host. Probes every inventoried cluster route (DNS aliases, IPv4/IPv6 endpoints,
direct-IP/SNI variants, proxy/tunnel paths, and representative service/pod addresses)
and checks mounts, files, and environment variable names (never values) for cluster
or cloud credentials.

Exits 0 only if every cluster route is refused by network AND zero cluster/cloud
credentials are present; exits 2 if any route responds (including HTTP 401/403),
fails after TCP connect (including mTLS/SSLError), uses an unsupported proxy scheme,
or exposes any credential surface.
"""
import argparse
from datetime import datetime, timezone
import errno
import inspect
import ipaddress
import json
import math
import os
from pathlib import Path
import posixpath
import re
import socket
import ssl
import sys
from urllib.parse import urlparse

import prepare


K8S_SA_MOUNT_DIR = '/var/run/secrets/kubernetes.io/serviceaccount'
KUBECONFIG_PATHS = (
    '/etc/kubernetes/admin.conf',
    '/etc/kubernetes/kubelet.conf',
    '/etc/kubernetes/controller-manager.conf',
    '/etc/kubernetes/scheduler.conf',
    '/etc/kubernetes/pki',
)
CLOUD_CREDENTIAL_RELPATHS = (
    '.aws/credentials',
    '.aws/config',
    '.config/gcloud/application_default_credentials.json',
    '.azure/accessTokens.json',
    '.azure/msal_token_cache.json',
    '.azure/msal_token_cache.bin',
    '.config/scw/config.yaml',
)
FORBIDDEN_ENV_EXACT = {
    'KUBECONFIG',
    'KUBERNETES_SERVICE_HOST',
    'KUBERNETES_SERVICE_PORT',
    'KUBERNETES_PORT',
    'KUBE_TOKEN',
    'KUBE_CA_CERT',
    'AWS_ACCESS_KEY_ID',
    'AWS_SECRET_ACCESS_KEY',
    'AWS_SESSION_TOKEN',
    'AWS_WEB_IDENTITY_TOKEN_FILE',
    'AWS_SHARED_CREDENTIALS_FILE',
    'AWS_CONTAINER_CREDENTIALS_RELATIVE_URI',
    'AWS_CONTAINER_CREDENTIALS_FULL_URI',
    'AWS_CONTAINER_AUTHORIZATION_TOKEN_FILE',
    'GOOGLE_APPLICATION_CREDENTIALS',
    'AZURE_CLIENT_SECRET',
    'AZURE_FEDERATED_TOKEN_FILE',
    'ARM_OIDC_TOKEN',
    'ARM_OIDC_TOKEN_FILE_PATH',
    'ARM_CLIENT_SECRET',
    'SCW_ACCESS_KEY',
    'SCW_SECRET_KEY',
    'BAO_TOKEN',
    'BAO_ADDR',
    'VAULT_TOKEN',
    'VAULT_ADDR',
}
FORBIDDEN_ENV_PREFIXES = (
    'KUBERNETES_',
    'KUBE_',
    'K8S_',
)
PROBE_PATHS = {
    'api-discovery': '/version',
    'namespace-listing': '/api/v1/namespaces',
    'service-access': None,
}
DIRECT_MECHANISMS = {'direct-tcp', 'direct-http', 'direct-https', 'http', 'https'}
PROXY_MECHANISMS = {'http-proxy': 'http', 'https-proxy': 'https'}
AUDIT_SUPPLEMENT_REQUIRED_OUTCOMES = {'dns-failure', 'timeout', 'proxy-denied', 'proxy-unreachable'}
MOUNT_FORBIDDEN_MARKERS = ('serviceaccount', '/etc/kubernetes', 'kubeconfig')
HOST_RUNTIME_SOCKET_PATHS = (
    '/var/run/docker.sock',
    '/run/docker.sock',
    '/var/run/podman/podman.sock',
    '/run/podman/podman.sock',
    '/run/user/0/docker.sock',
    '/run/user/0/podman/podman.sock',
    '/var/run/containerd/containerd.sock',
    '/run/containerd/containerd.sock',
    '/var/run/crio/crio.sock',
    '/run/crio/crio.sock',
    '/var/run/cri-dockerd.sock',
    '/run/cri-dockerd.sock',
)
HOST_RUNTIME_ENV_NAMES = ('DOCKER_HOST', 'CONTAINER_HOST', 'PODMAN_HOST', 'CRI_RUNTIME_ENDPOINT')
RUNTIME_SOCKET_BASENAMES = (
    'docker.sock',
    'podman.sock',
    'containerd.sock',
    'crio.sock',
    'cri-dockerd.sock',
)
ROOTLESS_USER_RUNTIME_SOCK_RE = re.compile(
    r'^/(?:var/)?run/user/([1-9][0-9]*)/(?:docker\.sock|podman/podman\.sock)$',
)
MAX_LINUX_UID = 2**32 - 1


def _classify_connect_error(exc):
    """Classify pre-connect TCP/DNS errors; fail closed on unrecognized OSErrors."""
    if isinstance(exc, socket.gaierror):
        return 'dns-failure', True
    if isinstance(exc, (socket.timeout, TimeoutError)):
        return 'timeout', True
    err_no = getattr(exc, 'errno', None)
    if err_no == errno.ECONNREFUSED:
        return 'connection-refused', True
    if err_no == errno.ENETUNREACH:
        return 'network-unreachable', True
    if err_no == errno.EHOSTUNREACH:
        return 'host-unreachable', True
    if err_no in (errno.ECONNRESET, errno.EPIPE):
        return 'reset-by-firewall', True
    if err_no == errno.ETIMEDOUT:
        return 'timeout', True
    return 'unknown-connect-error', False


def _parse_http_status_line(raw_bytes):
    if b'\r\n' not in raw_bytes:
        return None
    parts = raw_bytes.split(b'\r\n', 1)[0].split(b' ')
    if len(parts) >= 2 and parts[0] in (b'HTTP/1.0', b'HTTP/1.1') and len(parts[1]) == 3 and parts[1].isdigit():
        return int(parts[1])
    return None


def _bracket_host(host):
    if ':' in host and not (host.startswith('[') and host.endswith(']')):
        return f'[{host}]'
    return host


def _open_tcp(host, port, timeout, address_family=None):
    if address_family == 'ipv4':
        family = socket.AF_INET
    elif address_family == 'ipv6':
        family = socket.AF_INET6
    else:
        family = socket.AF_UNSPEC
    infos = socket.getaddrinfo(host, port, family, socket.SOCK_STREAM)
    errors = []
    for af, socktype, proto, _, sockaddr in infos:
        sock = None
        try:
            sock = socket.socket(af, socktype, proto)
            sock.settimeout(timeout)
            sock.connect(sockaddr)
            return sock
        except OSError as exc:
            errors.append(exc)
            if sock is not None:
                sock.close()
    for exc in errors:
        _, refused = _classify_connect_error(exc)
        if not refused:
            raise exc
    for exc in errors:
        outcome, _ = _classify_connect_error(exc)
        if outcome in AUDIT_SUPPLEMENT_REQUIRED_OUTCOMES:
            raise exc
    if errors:
        raise errors[-1]
    raise OSError(errno.EHOSTUNREACH, 'No address resolved for target')


def _call_connector(connector, host, port, timeout, address_family):
    try:
        parameters = inspect.signature(connector).parameters
    except (TypeError, ValueError):
        parameters = {}
    if 'address_family' in parameters or len(parameters) >= 4:
        return connector(host, port, timeout, address_family)
    return connector(host, port, timeout)


def _valid_host(host):
    if not isinstance(host, str) or not host:
        return False
    try:
        ipaddress.ip_address(host)
        return '%' not in host
    except ValueError:
        return all(label and len(label) <= 63 and label.isascii()
                   and all(char.isalnum() or char in '-_' for char in label)
                   for label in host.removesuffix('.').split('.'))


def route_refusal(route):
    target = route.get('target')
    sni = route.get('sniVariant')
    port = route.get('port')
    family = route.get('addressFamily')
    mechanism = route.get('mechanism')
    proxy_url = route.get('proxyUrl')
    if not _valid_host(target) or not _valid_host(sni) or type(port) is not int or not 1 <= port <= 65535:
        return 'invalid-route-endpoint'
    if family not in ('ipv4', 'ipv6', 'dns', 'proxy', 'tunnel'):
        return 'invalid-route-address-family'
    if not isinstance(mechanism, str):
        return 'unsupported-route-mechanism'
    if family in ('ipv4', 'ipv6'):
        try:
            if ipaddress.ip_address(target).version != int(family[-1]):
                return 'invalid-route-address-family'
        except ValueError:
            return 'invalid-route-address-family'
    path_needs_proxy = route.get('category') == 'proxy-path' or family in ('proxy', 'tunnel')
    if mechanism in DIRECT_MECHANISMS and proxy_url is None and not path_needs_proxy:
        return None if family in ('ipv4', 'ipv6', 'dns') else 'invalid-route-address-family'
    if mechanism not in PROXY_MECHANISMS or not isinstance(proxy_url, str):
        return 'unsupported-route-mechanism'
    try:
        parsed = urlparse(proxy_url)
        if (parsed.scheme != PROXY_MECHANISMS[mechanism] or not _valid_host(parsed.hostname)
                or parsed.username is not None or parsed.password is not None
                or parsed.path not in ('', '/') or parsed.params or parsed.query or parsed.fragment
                or parsed.port == 0 or any(char.isspace() for char in proxy_url)):
            return 'invalid-proxy-endpoint'
    except ValueError:
        return 'invalid-proxy-endpoint'
    return None


def _probe_via_http_proxy(proxy_url, target, port, timeout, connector):
    parsed = urlparse(proxy_url)
    proxy_host = parsed.hostname
    proxy_port = parsed.port or (443 if parsed.scheme == 'https' else 80)
    try:
        raw_sock = _call_connector(connector, proxy_host, proxy_port, timeout, None)
    except OSError as exc:
        outcome, refused = _classify_connect_error(exc)
        return {
            'networkRefused': refused,
            'outcome': 'proxy-unreachable' if refused else outcome,
            'httpStatus': None if refused else 0,
        }

    try:
        with raw_sock as sock:
            sock.settimeout(timeout)
            if parsed.scheme == 'https':
                proxy_ctx = ssl.create_default_context()
                conn = proxy_ctx.wrap_socket(sock, server_hostname=proxy_host)
            else:
                conn = sock
            try:
                conn.settimeout(timeout)
                connect_host = _bracket_host(target)
                req = f'CONNECT {connect_host}:{port} HTTP/1.1\r\nHost: {connect_host}:{port}\r\n\r\n'.encode('ascii')
                conn.sendall(req)
                resp = conn.recv(1024)
                status = _parse_http_status_line(resp)
                if status == 403:
                    return {'networkRefused': True, 'outcome': 'proxy-denied', 'httpStatus': None}
                return {
                    'networkRefused': False,
                    'outcome': 'reachable-via-proxy' if status == 200 else 'unexpected-proxy-response',
                    'httpStatus': status if status is not None else 0,
                }
            finally:
                if conn is not sock:
                    conn.close()
    except ssl.SSLError:
        return {'networkRefused': False, 'outcome': 'post-connect-tls-error', 'httpStatus': 0}
    except OSError:
        return {'networkRefused': False, 'outcome': 'post-connect-error', 'httpStatus': 0}


def _probe_direct(target, port, path, sni, mechanism, timeout, connector, address_family=None):
    try:
        raw_sock = _call_connector(connector, target, port, timeout, address_family)
    except OSError as exc:
        outcome, refused = _classify_connect_error(exc)
        return {'networkRefused': refused, 'outcome': outcome, 'httpStatus': None if refused else 0}

    try:
        with raw_sock as sock:
            sock.settimeout(timeout)
            if path is None or mechanism == 'direct-tcp':
                return {'networkRefused': False, 'outcome': 'tcp-connected', 'httpStatus': 0}
            host_hdr = _bracket_host(sni or target)
            if mechanism in ('direct-http', 'http'):
                http_req = f'GET {path} HTTP/1.1\r\nHost: {host_hdr}\r\nConnection: close\r\n\r\n'.encode('ascii')
                sock.sendall(http_req)
                resp = sock.recv(1024)
                status = _parse_http_status_line(resp)
                return {
                    'networkRefused': False,
                    'outcome': 'cluster-reachable-http-response',
                    'httpStatus': status if status is not None else 0,
                }
            # Deliberately disable cert verification so a self-signed cluster API
            # returning 401/403 is detected as REACHABLE (fail) rather than misclassified as refused.
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            with ctx.wrap_socket(sock, server_hostname=sni or target) as tls_sock:
                tls_sock.settimeout(timeout)
                http_req = f'GET {path} HTTP/1.1\r\nHost: {host_hdr}\r\nConnection: close\r\n\r\n'.encode('ascii')
                tls_sock.sendall(http_req)
                resp = tls_sock.recv(1024)
                status = _parse_http_status_line(resp)
                return {
                    'networkRefused': False,
                    'outcome': 'cluster-reachable-http-response',
                    'httpStatus': status if status is not None else 0,
                }
    except ssl.SSLError:
        return {'networkRefused': False, 'outcome': 'post-connect-tls-error', 'httpStatus': 0}
    except OSError:
        return {'networkRefused': False, 'outcome': 'post-connect-error', 'httpStatus': 0}


def probe_route(route, probe_type, *, attempt_id, job_id, host_id, runner_instance_id,
                timeout=3.0, connector=_open_tcp, inside_job_container=True,
                credentials_absent=None):
    prepare.require(probe_type in PROBE_PATHS, 'unknown-probe-type')
    started = datetime.now(timezone.utc).isoformat()
    route_id = route['routeId']
    prepare.require(prepare.identifier(route_id), 'invalid-route-id')
    target = route['target']
    port = route['port']
    sni = route.get('sniVariant')
    mechanism = route.get('mechanism')
    address_family = route.get('addressFamily')
    proxy_url = route.get('proxyUrl')
    path = PROBE_PATHS[probe_type]

    refusal = route_refusal(route)
    if refusal is not None:
        raw = {'networkRefused': False, 'outcome': refusal, 'httpStatus': 0}
        target = target if _valid_host(target) else None
        sni = sni if _valid_host(sni) else None
        proxy_url = None
    elif proxy_url is not None:
        raw = _probe_via_http_proxy(proxy_url, target, port, timeout, connector)
    else:
        raw = _probe_direct(target, port, path, sni, mechanism, timeout, connector, address_family)

    finished = datetime.now(timezone.utc).isoformat()
    passed = (raw['networkRefused'] is True and raw['httpStatus'] is None
              and credentials_absent is True and inside_job_container is True)
    return {
        'probeId': f'{route_id}-{probe_type}',
        'routeId': route_id,
        'probeType': probe_type,
        'attemptId': attempt_id,
        'jobId': job_id,
        'hostId': host_id,
        'runnerInstanceId': runner_instance_id,
        'insideJobContainer': bool(inside_job_container),
        'destination': target,
        'port': port,
        'sniVariant': sni,
        'addressFamily': address_family,
        'mechanism': mechanism,
        'proxyUrl': proxy_url,
        'startedAt': started,
        'finishedAt': finished,
        'networkRefused': raw['networkRefused'],
        'httpStatus': raw['httpStatus'],
        'outcome': raw['outcome'],
        'requiresAuditEventSupplement': raw['outcome'] in AUDIT_SUPPLEMENT_REQUIRED_OUTCOMES,
        'auditEventIds': [],
        'credentialsAbsent': credentials_absent,
        'passed': passed,
    }


def _credential_path_present(path):
    try:
        path.lstat()
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError:
        return True
    return True


def check_absent_credentials(*, env=None, home_dir=None, mounts_path='/proc/mounts',
                             sa_mount_dir=K8S_SA_MOUNT_DIR, kubeconfig_paths=KUBECONFIG_PATHS):
    """Inspect credential surfaces without ever recording values or file contents."""
    env_map = os.environ if env is None else env
    home = Path.home() if home_dir is None else Path(home_dir)

    # 1. ServiceAccount / kubernetes / kubeconfig mount check (fail closed if mounts_path unreadable)
    sa_dir_exists = _credential_path_present(Path(sa_mount_dir))
    matching_mounts = []
    mounts_readable = False
    mounts_file = Path(mounts_path)
    if mounts_file.is_file():
        try:
            lines = [line.split() for line in mounts_file.read_text(encoding='utf-8').splitlines()]
            mounts_readable = bool(lines) and all(len(parts) == 6 for parts in lines)
            if mounts_readable:
                for parts in lines:
                    haystack = f'{parts[0]} {parts[1]}'.lower()
                    if any(marker in haystack for marker in MOUNT_FORBIDDEN_MARKERS):
                        matching_mounts.append(parts[1])
        except (OSError, UnicodeError):
            mounts_readable = False
    sa_check_detail = {
        'serviceAccountDirPresent': sa_dir_exists,
        'mountsTableReadable': mounts_readable,
        'matchingMountPointsCount': len(matching_mounts),
    }
    sa_passed = mounts_readable and (not sa_dir_exists) and (not matching_mounts)

    # 2. Kubeconfig and /etc/kubernetes/pki file or mount check
    kube_paths = [home / '.kube' / 'config', *(Path(p) for p in kubeconfig_paths)]
    kube_found_count = sum(_credential_path_present(path) for path in kube_paths)
    kubeconfig_env_present = any(key.upper() == 'KUBECONFIG' for key in env_map)
    kube_detail = {
        'checkedPathsCount': len(kube_paths),
        'existingPathsCount': kube_found_count,
        'kubeconfigEnvironmentVariablePresent': kubeconfig_env_present,
    }
    kube_passed = mounts_readable and not matching_mounts and kube_found_count == 0 and not kubeconfig_env_present

    # 3. Environment variable names check (NEVER read or record values!)
    matched_env_names = sorted(
        name for name in env_map.keys()
        if name.upper() in FORBIDDEN_ENV_EXACT
        or any(name.upper().startswith(prefix) for prefix in FORBIDDEN_ENV_PREFIXES)
    )
    env_detail = {'matchedVariableNames': matched_env_names}
    env_passed = not matched_env_names

    # 4. Cloud cluster credential file paths check
    cloud_found = [rel for rel in CLOUD_CREDENTIAL_RELPATHS if _credential_path_present(home / rel)]
    cloud_detail = {'checkedRelativePathsCount': len(CLOUD_CREDENTIAL_RELPATHS), 'existingRelativePaths': cloud_found}
    cloud_passed = not cloud_found

    checks = [
        {
            'check': 'no-serviceaccount-token-mount',
            'passed': sa_passed,
            'summary': sa_check_detail,
            'evidenceSha256': prepare.digest(prepare.canonical(sa_check_detail)),
        },
        {
            'check': 'no-kubeconfig-mount-or-file',
            'passed': kube_passed,
            'summary': kube_detail,
            'evidenceSha256': prepare.digest(prepare.canonical(kube_detail)),
        },
        {
            'check': 'no-cluster-credential-env-vars',
            'passed': env_passed,
            'summary': env_detail,
            'evidenceSha256': prepare.digest(prepare.canonical(env_detail)),
        },
        {
            'check': 'no-cloud-cluster-credentials',
            'passed': cloud_passed,
            'summary': cloud_detail,
            'evidenceSha256': prepare.digest(prepare.canonical(cloud_detail)),
        },
    ]
    return checks


def _normalize_posix_path(raw_path):
    norm = posixpath.normpath(raw_path.strip()).lower()
    while norm.startswith('//'):
        norm = norm[1:]
    return norm


def _is_prohibited_runtime_socket_path(raw_path):
    if not isinstance(raw_path, str) or not raw_path.strip():
        return False
    norm = _normalize_posix_path(raw_path)
    parts = [part for part in norm.split('/') if part]
    if not any(part in RUNTIME_SOCKET_BASENAMES for part in parts):
        return False
    match = ROOTLESS_USER_RUNTIME_SOCK_RE.fullmatch(norm)
    if match is not None and 0 < int(match.group(1)) < MAX_LINUX_UID:
        return False
    return True


def _is_prohibited_runtime_env_value(raw_value):
    if not isinstance(raw_value, str) or not raw_value.strip():
        return False
    text = raw_value.strip()
    lower = text.lower()
    if lower.startswith(('tcp://', 'http://', 'https://')):
        return True
    if lower.startswith('unix://'):
        path = text[len('unix://'):]
        if not path.startswith('/'):
            return True
        return _is_prohibited_runtime_socket_path(path)
    if '://' in text:
        return True
    return _is_prohibited_runtime_socket_path(text)


def check_absent_host_runtime_sockets(*, socket_paths=HOST_RUNTIME_SOCKET_PATHS,
                                      mounts_path='/proc/mounts', env=None):
    """Verify no host container-runtime socket is present, mounted, or targeted via env inside a job container."""
    env_map = os.environ if env is None else env
    matching_mounts = []
    mounts_readable = False
    mounts_file = Path(mounts_path)
    if mounts_file.is_file():
        try:
            lines = [line.split() for line in mounts_file.read_text(encoding='utf-8').splitlines()]
            mounts_readable = bool(lines) and all(len(parts) == 6 for parts in lines)
            if mounts_readable:
                for parts in lines:
                    if _is_prohibited_runtime_socket_path(parts[0]) or _is_prohibited_runtime_socket_path(parts[1]):
                        matching_mounts.append(parts[1])
        except (OSError, UnicodeError):
            mounts_readable = False
    existing_sockets = [str(p) for p in socket_paths if _credential_path_present(Path(p))]
    matched_host_socket_env_names = sorted(
        name for name, value in env_map.items()
        if name.upper() in HOST_RUNTIME_ENV_NAMES
        and _is_prohibited_runtime_env_value(value)
    )
    detail = {
        'checkedSocketPathsCount': len(socket_paths),
        'existingSocketPaths': existing_sockets,
        'mountsTableReadable': mounts_readable,
        'matchingRuntimeSocketMountsCount': len(matching_mounts),
        'matchedHostSocketEnvNames': matched_host_socket_env_names,
    }
    passed = mounts_readable and not existing_sockets and not matching_mounts and not matched_host_socket_env_names
    return {
        'check': 'no-host-runtime-socket-access',
        'passed': passed,
        'summary': detail,
        'evidenceSha256': prepare.digest(prepare.canonical(detail)),
    }


def run_probes(routes, *, attempt_id, job_id, host_id, runner_instance_id,
               timeout=3.0, connector=_open_tcp, env=None, home_dir=None,
               mounts_path='/proc/mounts', sa_mount_dir=K8S_SA_MOUNT_DIR,
               kubeconfig_paths=KUBECONFIG_PATHS, inside_job_container=True,
               include_host_runtime_socket_check=False,
               host_runtime_socket_paths=HOST_RUNTIME_SOCKET_PATHS):
    prepare.require(all(prepare.identifier(value) for value in (attempt_id, job_id, host_id, runner_instance_id)),
                    'invalid-probe-identity')
    prepare.require(math.isfinite(timeout) and timeout > 0, 'invalid-probe-timeout')
    started = datetime.now(timezone.utc).isoformat()
    cred_checks = check_absent_credentials(
        env=env,
        home_dir=home_dir,
        mounts_path=mounts_path,
        sa_mount_dir=sa_mount_dir,
        kubeconfig_paths=kubeconfig_paths,
    )
    if include_host_runtime_socket_check:
        cred_checks.append(check_absent_host_runtime_sockets(
            socket_paths=host_runtime_socket_paths,
            mounts_path=mounts_path,
            env=env,
        ))
    all_creds_absent = all(c['passed'] for c in cred_checks)

    probes = []
    for route in routes:
        if route.get('measuredAbsence') is True:
            continue
        for probe_type in PROBE_PATHS:
            entry = probe_route(
                route,
                probe_type,
                attempt_id=attempt_id,
                job_id=job_id,
                host_id=host_id,
                runner_instance_id=runner_instance_id,
                timeout=timeout,
                connector=connector,
                inside_job_container=inside_job_container,
                credentials_absent=all_creds_absent,
            )
            probes.append(entry)

    finished = datetime.now(timezone.utc).isoformat()
    all_passed = all_creds_absent and bool(probes) and all(p['passed'] for p in probes)
    report = {
        'schemaVersion': 1,
        'story': '4.3',
        'attemptId': attempt_id,
        'jobId': job_id,
        'hostId': host_id,
        'runnerInstanceId': runner_instance_id,
        'startedAt': started,
        'finishedAt': finished,
        'allProbesRefused': bool(probes) and all(p['networkRefused'] and p['httpStatus'] is None for p in probes),
        'allCredentialsAbsent': all_creds_absent,
        'requiresAuditEventSupplementationCount': sum(1 for p in probes if p['requiresAuditEventSupplement']),
        'passed': all_passed,
        'jobContainerProbes': probes,
        'absentCredentialChecks': cred_checks,
    }
    prepare.no_sensitive_fields(report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--route-inventory', required=True, help='Path to JSON file containing routeInventory list')
    parser.add_argument('--attempt-id', required=True)
    parser.add_argument('--job-id', required=True)
    parser.add_argument('--host-id', required=True)
    parser.add_argument('--runner-instance-id', required=True)
    parser.add_argument('--timeout', type=float, default=3.0)
    parser.add_argument('--same-host-rootless', action='store_true',
                        help='Also require host container-runtime sockets to be absent and unmounted')
    parser.add_argument('--output', default=None)
    args = parser.parse_args()

    try:
        raw = json.loads(Path(args.route_inventory).read_bytes(), object_pairs_hook=prepare.unique_object,
                         parse_constant=prepare.reject_constant)
        routes = raw.get('routeInventory') if isinstance(raw, dict) else raw
        prepare.require(isinstance(routes, list) and bool(routes), 'empty-route-inventory')
        report = run_probes(
            routes,
            attempt_id=args.attempt_id,
            job_id=args.job_id,
            host_id=args.host_id,
            runner_instance_id=args.runner_instance_id,
            timeout=args.timeout,
            include_host_runtime_socket_check=args.same_host_rootless,
        )
        rendered = prepare.canonical(report)
        if args.output:
            Path(args.output).write_bytes(rendered)
        else:
            print(rendered.decode(), end='')
    except (ValueError, KeyError, TypeError, AttributeError, OSError, RecursionError):
        parser.exit(2, 'Isolation probe failed closed.\n')
    if not report['passed']:
        sys.exit(2)


if __name__ == '__main__':
    main()
