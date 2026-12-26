"""Exercise the fixed example in disposable containers. No operator data or published ports."""
import argparse
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import secrets
import signal
import subprocess
import sys
import tempfile

from keycloak_https import candidate, shared_candidate

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'staging-realm-rehearsal'))
from lab import KEYCLOAK, POSTGRES, TRAEFIK, checked, cleanup, docker, wait_for

CLIENT = 'mcr.microsoft.com/playwright@sha256:9bd26ad900bb5e0f4dee75839e957a89ae89c2b7ab1e76050e559790e946b948'
FIXTURE = '70989090e90a5d3c10ab15b5f72b7df55035a4d6371d83b12967883567d5948c'


def certificates(root):
    def run(*args):
        return subprocess.run(args, cwd=root, check=True, capture_output=True, timeout=20).stdout

    for ca in ('ca', 'backend'):
        run('openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1',
            '-subj', f'/CN=Disposable {ca}', '-addext', 'basicConstraints=critical,CA:TRUE',
            '-keyout', ca + '.key', '-out', ca + '.pem')
        (root / (ca + '.pem')).chmod(0o444)
    keys = set()
    for name, dns in [('admin', 'admin.lan.test'), ('renewed', 'admin.lan.test'),
                      ('public', 'login.example.test'), ('server', 'server.lan.test')]:
        ca = 'backend' if name == 'server' else 'ca'
        (root / 'san').write_text(f'subjectAltName=DNS:{dns}\nextendedKeyUsage=serverAuth\n')
        run('openssl', 'req', '-newkey', 'rsa:2048', '-nodes', '-subj', f'/CN={dns}',
            '-keyout', name + '.key', '-out', 'request')
        run('openssl', 'x509', '-req', '-in', 'request', '-CA', ca + '.pem', '-CAkey', ca + '.key',
            '-days', '1', '-extfile', 'san', '-out', name + '.pem')
        run('openssl', 'verify', '-verify_hostname', dns, '-purpose', 'sslserver',
            '-CAfile', ca + '.pem', name + '.pem')
        keys.add(run('openssl', 'x509', '-in', name + '.pem', '-noout', '-pubkey'))
        # Read-only mounts cross UIDs. Keep the parent 0700 and the CA keys private.
        for suffix in ('.key', '.pem'):
            (root / (name + suffix)).chmod(0o444)
    if len(keys) != 4:
        raise RuntimeError('Unexpected fixture key reuse')
    (root / 'nss').mkdir()
    run('certutil', '-N', '-d', 'sql:nss', '--empty-password')
    run('certutil', '-A', '-d', 'sql:nss', '-n', 'lab', '-t', 'C,,', '-i', 'ca.pem')
    return hashlib.sha256(run('openssl', 'x509', '-in', 'ca.pem', '-outform', 'DER')).hexdigest()


def mount(path, destination):
    return ['--volume', f'{path}:{destination}:ro']


def server(run, root, plan):
    password = secrets.token_hex(32)
    database = docker(*run, '--network-alias', 'database', '--tmpfs', '/var/lib/postgresql/data',
                      '--health-cmd', 'pg_isready -h 127.0.0.1 -U postgres', '--health-interval', '2s',
                      '--env', 'POSTGRES_PASSWORD', POSTGRES, environment={'POSTGRES_PASSWORD': password})
    wait_for(lambda: docker('inspect', '--format', '{{.State.Health.Status}}', database) == 'healthy',
             'Disposable database unavailable')
    config = plan['keycloak']
    node = docker(*run, '--network-alias', 'server.lan.test',
                  *mount(root / 'server.pem', '/opt/keycloak/conf/server.pem'),
                  *mount(root / 'server.key', '/opt/keycloak/conf/server.key'),
                  '--env', 'KC_DB=postgres', '--env', 'KC_DB_USERNAME=postgres', '--env', 'KC_DB_PASSWORD',
                  '--env', 'KC_DB_URL=jdbc:postgresql://database:5432/postgres',
                  '--env', 'KC_HOSTNAME=' + config['preservePublicOrigin'],
                  '--env', 'KC_HOSTNAME_ADMIN=' + config['KC_HOSTNAME_ADMIN'],
                  '--env', 'KC_PROXY_HEADERS=xforwarded', '--env', 'KC_PROXY_TRUSTED_ADDRESSES=10.218.77.10',
                  '--env', 'KC_HTTP_ENABLED=false', '--env', 'KC_HTTP_ACCESS_LOG_ENABLED=true',
                  '--env', 'KC_HTTP_ACCESS_LOG_PATTERN=fixture-request %s',
                  '--env', 'KC_HTTPS_CERTIFICATE_FILE=/opt/keycloak/conf/server.pem',
                  '--env', 'KC_HTTPS_CERTIFICATE_KEY_FILE=/opt/keycloak/conf/server.key',
                  KEYCLOAK, 'start', environment={'KC_DB_PASSWORD': password})

    def ready(count):
        if docker('inspect', '--format', '{{.State.Running}}', node) != 'true':
            raise RuntimeError('Disposable Keycloak stopped')
        return docker('logs', node).count('Keycloak 26.7.4 on JVM') == count

    wait_for(lambda: ready(1), 'First start failed')
    # Model the saved master attribute only in the blank tmpfs fixture, while stopped.
    # No Administrator, bootstrap credential, realm import, or management request.
    docker('stop', node)
    origin = config['master.attributes.frontendUrl']
    if origin not in ('https://admin.lan.test:9443', 'https://admin.lan.test'):
        raise RuntimeError('Unexpected master origin')
    seeded = docker('exec', database, 'psql', '-XAt', '-U', 'postgres', '-c',
                    "INSERT INTO realm_attribute (realm_id, name, value) "
                    f"SELECT id, 'frontendUrl', '{origin}' FROM realm WHERE name='master'")
    if seeded != 'INSERT 0 1':
        raise RuntimeError('Fixture initialization failed')
    docker('start', node)
    wait_for(lambda: ready(2), 'Second start failed')
    return node


def check_networks(shared):
    subnets = [ipaddress.ip_network(f'10.218.{i}.0/24') for i in range(76, 79 if shared else 78)]
    routes = json.loads(subprocess.check_output(['ip', '-j', '-4', 'route', 'show', 'table', 'all'], timeout=10))
    existing = [r['dst'] for r in routes if r.get('dst', 'default') != 'default']
    ids = docker('network', 'ls', '--quiet').splitlines()
    if ids:
        for line in docker('network', 'inspect', '--format', '{{json .IPAM.Config}}', *ids).splitlines():
            existing.extend(item['Subnet'] for item in json.loads(line) or [] if item.get('Subnet'))
    if any(net.overlaps(ipaddress.ip_network(dst, strict=False)) for dst in existing for net in subnets):
        raise RuntimeError('Fixture subnet overlap')


def edge_files(root, edge):
    # The public positive control never points at Keycloak.
    entry = edge['entryPoint']
    static = {
        'global': {'checkNewVersion': False, 'sendAnonymousUsage': False},
        'entryPoints': {entry: {'address': edge['address']}},
        'providers': {'file': {'directory': '/lab/dynamic', 'watch': True}},
        'ping': {'manualRouting': True, 'entryPoint': entry},
    }
    dynamic = {
        'tcp': {
            'routers': {'exact': {'entryPoints': [entry], 'rule': edge['rule'], 'tls': edge['tls'],
                                  'middlewares': ['lan'], 'service': 'private'}},
            'middlewares': {'lan': edge['middlewareTCP']},
            'services': {'private': {'loadBalancer': {
                'servers': [{'address': edge['privateEndpoint']}], 'proxyProtocol': edge['proxyProtocol']}}},
        },
        'tls': {'certificates': [{'certFile': '/lab/public.pem', 'keyFile': '/lab/public.key'}],
                'options': {'default': {'sniStrict': True}}},
        'http': {'routers': {'public': {
            'entryPoints': [entry], 'rule': 'Host(`login.example.test`) && Path(`/ping`)',
            'tls': {}, 'service': 'ping@internal'}}},
    }
    (root / 'dynamic').mkdir()
    (root / 'dynamic').chmod(0o755)
    for name, body in [('edge.yml', static), ('dynamic/edge.yml', dynamic),
                       ('contained.yml', {k: v for k, v in dynamic.items() if k != 'tcp'})]:
        (root / name).write_text(json.dumps(body))
        (root / name).chmod(0o444)


def rehearse(root, playwright, shared):
    check_networks(shared)
    record = json.loads(checked(HERE / 'keycloak-https.example.json', FIXTURE))
    record['certificate']['anchorSha256'] = certificates(root)
    if shared:
        for section in ('administrator', 'network'):
            record[section]['origin'] = 'https://admin.lan.test'
        record['edge'] = {'peer': '10.218.78.10', 'privateListener': '10.218.78.11'}
        plan = shared_candidate(record)
        edge_files(root, plan['sharedEdgeReview'])
    else:
        plan = candidate(record)
    for name in ('traefik.yml', 'routes.yml'):
        (root / name).write_text(json.dumps(plan[name]))
        (root / name).chmod(0o444)
    network = 'hx-admin-' + secrets.token_hex(10)
    backend = network + '-backend'
    label = 'hexalith.rehearsal=' + network
    run = ['run', '--detach', '--pull=never', '--label', label, '--log-driver=local']
    print('Disposable lab · ' + label, flush=True)
    try:
        docker('network', 'create', '--internal', '--subnet', '10.218.76.0/24', '--label', label, network)
        docker('network', 'create', '--internal', '--subnet', '10.218.77.0/24', '--label', label, backend)
        link = network + '-transit'
        if shared:
            docker('network', 'create', '--internal', '--subnet', '10.218.78.0/24', '--label', label, link)
        node = server([*run, '--network', backend], root, plan)
        restricted = [*run, '--user', '65534:65534', '--read-only', '--cap-drop=ALL',
                      '--security-opt=no-new-privileges']
        front = f'name={network},ip=10.218.76.10,alias=admin.lan.test'

        def start_proxy(leaf, trust='backend.pem'):
            proxy = docker(*restricted, '--network', f'name={link},ip=10.218.78.11' if shared else front,
                           '--network', f'name={backend},ip=10.218.77.10',
                           *mount(root / 'traefik.yml', '/private/traefik.yml'),
                           *mount(root / 'routes.yml', '/private/routes.yml'),
                           *mount(root / (leaf + '.pem'), '/private/chain.pem'),
                           *mount(root / (leaf + '.key'), '/private/key.pem'),
                           *mount(root / trust, '/private/backend-ca.pem'), TRAEFIK, '--configFile=/private/traefik.yml')
            if docker('port', proxy):
                raise RuntimeError('Unexpected publication')
            return proxy

        def fingerprint(leaf):
            der = subprocess.check_output(['openssl', 'x509', '-in', root / (leaf + '.pem'),
                                           '-outform', 'DER'], timeout=10)
            return hashlib.sha256(der).hexdigest()

        def verify_edge(client, expected):
            docker('exec', client, 'python3', '-B', '/checks/shared.py', fingerprint('public'), expected)

        proxy = start_proxy('admin')
        if shared:
            gateway = docker(*restricted, '--network', front + ',alias=login.example.test',
                             '--network', f'name={link},ip=10.218.78.10',
                             *mount(root / 'edge.yml', '/lab/edge.yml'),
                             *mount(root / 'dynamic', '/lab/dynamic'),
                             *mount(root / 'public.pem', '/lab/public.pem'),
                             *mount(root / 'public.key', '/lab/public.key'), TRAEFIK, '--configFile=/lab/edge.yml')
            if docker('port', gateway):
                raise RuntimeError('Unexpected publication')
            print('Shared TCP 443, exact SNI, PROXY v2, independent backend CA', flush=True)
        mode = ['--shared-edge'] if shared else []
        for group, ip in [('wired', 40), ('wifi', 80), ('guest', 100), ('vpn', 140),
                          ('external', 180), ('forwarder', 33)]:
            pilot = group in ('wired', 'wifi')
            # Read the temporary NSS database and npm tree as their owner.
            client = docker(*run, '--network', network, '--ip', f'10.218.76.{ip}',
                            '--user', f'{os.getuid()}:{os.getgid()}', '--env', 'HOME=/var/tmp',
                            '--cap-drop=ALL', '--security-opt=no-new-privileges',
                            *mount(root / 'ca.pem', '/ca.pem'), *mount(root / 'nss', '/nss'),
                            *mount(playwright, '/playwright-core'), *mount(HERE / 'keycloak-lab', '/checks'),
                            CLIENT, 'sleep', 'infinity')
            before = docker('logs', node).count('fixture-request')
            if group == 'wired':
                wired = client
            if shared:
                verify_edge(client, fingerprint('admin') if pilot else 'excluded')
            if pilot or not shared:
                docker('exec', client, 'python3', '-B', '/checks/check.py', 'pilot' if pilot else 'excluded', *mode)
            if pilot:
                print(group, docker('exec', client, 'node', '/checks/pilot.cjs', *mode), flush=True)
                if docker('logs', node).count('fixture-request') <= before:
                    raise RuntimeError('Missing backend positive control')
            elif docker('logs', node).count('fixture-request') != before:
                raise RuntimeError('Excluded request reached the backend')
            else:
                print(group, 'denied before backend', flush=True)
        if shared:
            for leaf in ('renewed', 'admin'):
                docker('rm', '-f', '-v', proxy)
                proxy = start_proxy(leaf)
                docker('exec', wired, 'python3', '-B', '/checks/check.py', 'pilot', *mode)
                verify_edge(wired, fingerprint(leaf))
                print(leaf, docker('exec', wired, 'node', '/checks/pilot.cjs', *mode), flush=True)
            docker('rm', '-f', '-v', proxy)
            before = docker('logs', node).count('fixture-request')
            proxy = start_proxy('admin', 'ca.pem')
            docker('exec', wired, 'python3', '-B', '/checks/check.py', 'wrong-ca', *mode)
            verify_edge(wired, fingerprint('admin'))
            # Withdraw just the TCP router while the private service is still listening.
            (root / 'contained.yml').replace(root / 'dynamic/edge.yml')
            verify_edge(wired, 'contained')
            docker('rm', '-f', '-v', proxy)
            verify_edge(wired, 'contained')
            if docker('logs', node).count('fixture-request') != before:
                raise RuntimeError('Unexpected backend request')
            print('Wrong backend CA refused. Private route and proxy removed. Public leaf and ping preserved.', flush=True)
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        cleanup(label)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--shared-edge', action='store_true')
    parser.add_argument('playwright_core', type=Path)
    args = parser.parse_args()
    core = args.playwright_core.resolve()
    package = json.loads((core / 'package.json').read_text())
    if not os.environ.get('TMPDIR') or package['name'] != 'playwright-core' or package['version'] != '1.64.1':
        parser.error('Use run-with-temp and a local playwright-core 1.64.1 directory')
    for image in (KEYCLOAK, POSTGRES, TRAEFIK, CLIENT):
        if docker('image', 'inspect', '--format', '{{.Os}}/{{.Architecture}}', image) != 'linux/amd64':
            raise RuntimeError('Local linux/amd64 images required')
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as directory:
        rehearse(Path(directory), core, args.shared_edge)
    print('Offline example passed. Shared access remains on HOLD.')


if __name__ == '__main__':
    main()
