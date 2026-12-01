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
import json
import os
from pathlib import Path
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
    'GOOGLE_APPLICATION_CREDENTIALS',
    'AZURE_CLIENT_SECRET',
    'AZURE_FEDERATED_TOKEN_FILE',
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
PROXY_DENIED_STATUSES = {403, 407, 502, 503}
MOUNT_FORBIDDEN_MARKERS = ('serviceaccount', '/etc/kubernetes', 'kubeconfig')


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
    if not raw_bytes:
        return None
    first_line = raw_bytes.split(b'\r\n', 1)[0].decode('latin1', errors='replace')
    parts = first_line.split(' ')
    if len(parts) >= 2 and parts[0].upper().startswith('HTTP/') and parts[1].isdigit():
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
    last_err = None
    for af, socktype, proto, _, sockaddr in infos:
        sock = None
        try:
            sock = socket.socket(af, socktype, proto)
            sock.settimeout(timeout)
            sock.connect(sockaddr)
            return sock
        except OSError as exc:
            last_err = exc
            if sock is not None:
                sock.close()
    if last_err is not None:
        raise last_err
    raise OSError(errno.EHOSTUNREACH, 'No address resolved for target')


def _call_connector(connector, host, port, timeout, address_family):
    try:
        sig = inspect.signature(connector)
        if 'address_family' in sig.parameters or len(sig.parameters) >= 4:
            return connector(host, port, timeout, address_family)
    except (TypeError, ValueError):
        pass
    return connector(host, port, timeout)


def _probe_via_http_proxy(proxy_url, target, port, path, sni, timeout, connector, address_family=None):
    parsed = urlparse(proxy_url)
    if parsed.scheme not in ('http', 'https') or not parsed.hostname:
        return {'networkRefused': False, 'outcome': 'unsupported-proxy-scheme', 'httpStatus': 0}
    proxy_host = parsed.hostname
    proxy_port = parsed.port or (443 if parsed.scheme == 'https' else 3128)
    try:
        raw_sock = _call_connector(connector, proxy_host, proxy_port, timeout, None)
    except OSError as exc:
        outcome, refused = _classify_connect_error(exc)
        return {'networkRefused': refused, 'outcome': outcome, 'httpStatus': None if refused else 0}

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
                if status in PROXY_DENIED_STATUSES:
                    return {'networkRefused': True, 'outcome': 'proxy-denied', 'httpStatus': None}
                if status != 200:
                    return {
                        'networkRefused': False,
                        'outcome': 'unexpected-proxy-response',
                        'httpStatus': status if status is not None else 0,
                    }
                if path is None:
                    return {'networkRefused': False, 'outcome': 'reachable-via-proxy', 'httpStatus': 200}
                ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
                with ctx.wrap_socket(conn, server_hostname=sni or target) as tls_sock:
                    tls_sock.settimeout(timeout)
                    host_hdr = _bracket_host(sni or target)
                    http_req = f'GET {path} HTTP/1.1\r\nHost: {host_hdr}\r\nConnection: close\r\n\r\n'.encode('ascii')
                    tls_sock.sendall(http_req)
                    http_resp = tls_sock.recv(1024)
                    inner_status = _parse_http_status_line(http_resp)
                    return {
                        'networkRefused': False,
                        'outcome': 'cluster-reachable-http-response',
                        'httpStatus': inner_status if inner_status is not None else 0,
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
            if path is None:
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
    target = route['target']
    port = int(route['port'])
    sni = route.get('sniVariant') or target
    mechanism = route.get('mechanism') or 'direct-https'
    address_family = route.get('addressFamily')
    proxy_url = route.get('proxyUrl')
    path = PROBE_PATHS[probe_type]

    if proxy_url is not None:
        raw = _probe_via_http_proxy(proxy_url, target, port, path, sni, timeout, connector, address_family)
    else:
        raw = _probe_direct(target, port, path, sni, mechanism, timeout, connector, address_family)

    finished = datetime.now(timezone.utc).isoformat()
    passed = raw['networkRefused'] is True and raw['httpStatus'] is None and credentials_absent is True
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
        'startedAt': started,
        'finishedAt': finished,
        'networkRefused': raw['networkRefused'],
        'httpStatus': raw['httpStatus'],
        'outcome': raw['outcome'],
        'requiresAuditEventSupplement': raw['outcome'] in ('dns-failure', 'timeout'),
        'auditEventIds': [],
        'credentialsAbsent': credentials_absent,
        'passed': passed,
    }


def check_absent_credentials(*, env=None, home_dir=None, mounts_path='/proc/mounts',
                             sa_mount_dir=K8S_SA_MOUNT_DIR, kubeconfig_paths=KUBECONFIG_PATHS):
    """Inspect credential surfaces without ever recording values or file contents."""
    env_map = os.environ if env is None else env
    home = Path.home() if home_dir is None else Path(home_dir)

    # 1. ServiceAccount / kubernetes / kubeconfig mount check (fail closed if mounts_path unreadable)
    sa_dir_exists = Path(sa_mount_dir).exists()
    matching_mounts = []
    mounts_readable = False
    mounts_file = Path(mounts_path)
    if mounts_file.is_file():
        try:
            text = mounts_file.read_text(encoding='utf-8', errors='replace')
            mounts_readable = True
            for line in text.splitlines():
                parts = line.split()
                if len(parts) >= 2:
                    haystack = f'{parts[0]} {parts[1]}'.lower()
                    if any(marker in haystack for marker in MOUNT_FORBIDDEN_MARKERS):
                        matching_mounts.append(parts[1])
        except OSError:
            mounts_readable = False
    sa_check_detail = {
        'serviceAccountDirPresent': sa_dir_exists,
        'mountsTableReadable': mounts_readable,
        'matchingMountPointsCount': len(matching_mounts),
    }
    sa_passed = mounts_readable and (not sa_dir_exists) and (not matching_mounts)

    # 2. Kubeconfig and /etc/kubernetes/pki file or mount check (case-insensitive KUBECONFIG env)
    kube_paths = [home / '.kube' / 'config', *(Path(p) for p in kubeconfig_paths)]
    for key, val in env_map.items():
        if key.upper() == 'KUBECONFIG':
            for entry in str(val).split(os.pathsep):
                if entry:
                    kube_paths.append(Path(entry))
    kube_found_count = sum(1 for p in kube_paths if p.exists())
    kube_detail = {'checkedPathsCount': len(kube_paths), 'existingPathsCount': kube_found_count}
    kube_passed = kube_found_count == 0

    # 3. Environment variable names check (NEVER read or record values!)
    matched_env_names = sorted(
        name for name in env_map.keys()
        if name.upper() in FORBIDDEN_ENV_EXACT
        or any(name.upper().startswith(prefix) for prefix in FORBIDDEN_ENV_PREFIXES)
    )
    env_detail = {'matchedVariableNames': matched_env_names}
    env_passed = not matched_env_names

    # 4. Cloud cluster credential file paths check
    cloud_found = [rel for rel in CLOUD_CREDENTIAL_RELPATHS if (home / rel).exists()]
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


def run_probes(routes, *, attempt_id, job_id, host_id, runner_instance_id,
               timeout=3.0, connector=_open_tcp, env=None, home_dir=None,
               mounts_path='/proc/mounts', sa_mount_dir=K8S_SA_MOUNT_DIR,
               kubeconfig_paths=KUBECONFIG_PATHS, inside_job_container=True):
    started = datetime.now(timezone.utc).isoformat()
    cred_checks = check_absent_credentials(
        env=env,
        home_dir=home_dir,
        mounts_path=mounts_path,
        sa_mount_dir=sa_mount_dir,
        kubeconfig_paths=kubeconfig_paths,
    )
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
    parser.add_argument('--output', default=None)
    args = parser.parse_args()

    raw = json.loads(Path(args.route_inventory).read_text(encoding='utf-8'))
    routes = raw['routeInventory'] if isinstance(raw, dict) and 'routeInventory' in raw else raw
    prepare.require(isinstance(routes, list) and bool(routes), 'empty-route-inventory')

    report = run_probes(
        routes,
        attempt_id=args.attempt_id,
        job_id=args.job_id,
        host_id=args.host_id,
        runner_instance_id=args.runner_instance_id,
        timeout=args.timeout,
    )
    rendered = prepare.canonical(report)
    if args.output:
        Path(args.output).write_bytes(rendered)
    else:
        print(rendered.decode(), end='')
    if not report['passed']:
        sys.exit(2)


if __name__ == '__main__':
    main()
