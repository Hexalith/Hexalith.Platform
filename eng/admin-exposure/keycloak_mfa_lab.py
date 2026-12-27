"""Run the fixed two-node MFA rehearsal. No endpoint or credential inputs."""
import argparse
from copy import deepcopy
import hashlib
from contextlib import contextmanager
import json
import os
from pathlib import Path
import secrets
import select
import signal
import subprocess
import sys
import tempfile
import time

import keycloak_https_lab as fixture
from lab import DOCKER, KEYCLOAK, POSTGRES, TRAEFIK, cleanup, docker, wait_for
from prepare import canonical, digest, private_path, require, write_new

HERE = fixture.HERE
PROJECT = HERE.parents[1]
ORIGIN = 'https://admin.lan.test'
IMAGES = [KEYCLOAK, POSTGRES, TRAEFIK, fixture.CLIENT]


def invoke(container, command, payload):
    # No secrets in command arguments, process output, host files or Docker logs.
    result = subprocess.run([*DOCKER, 'exec', '-i', container, *command],
                            input=json.dumps(payload), text=True, capture_output=True, timeout=60,
                            env={'PATH': os.environ['PATH'], 'DOCKER_CONFIG': os.environ['TMPDIR']})
    require(result.returncode == 0, 'client failed')
    return json.loads(result.stdout)


def exchange(stdin, stdout, request, timeout=30):
    """Bound the entire pipe exchange, including partial reads and writes."""
    deadline = time.monotonic() + timeout
    pending = memoryview(json.dumps(request).encode() + b'\n')
    os.set_blocking(stdin.fileno(), False)
    while pending:
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not select.select([], [stdin], [], remaining)[1]:
            raise TimeoutError
        pending = pending[os.write(stdin.fileno(), pending):]
    reply = bytearray()
    while not reply.endswith(b'\n'):
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not select.select([stdout], [], [], remaining)[0]:
            raise TimeoutError
        chunk = os.read(stdout.fileno(), 65536)
        require(chunk and len(reply) + len(chunk) <= 16_777_216, 'loopback framing')
        reply.extend(chunk)
    return json.loads(reply)


@contextmanager
def loopback(clients):
    """Dedicated pipes for setup and recovery. Each request opens a fresh TLS connection."""
    children = {}

    def send(node, request, *, isolated=False):
        key = (node, isolated)
        if key not in children:
            children[key] = subprocess.Popen(
                [*DOCKER, 'exec', '-i', clients[node], 'python3', '-IB', '/loopback.py'],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                env={'PATH': os.environ['PATH'], 'DOCKER_CONFIG': os.environ['TMPDIR']})
        child = children[key]
        return exchange(child.stdin, child.stdout, request)

    try:
        yield send
    finally:
        for child in children.values():
            try:
                child.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                child.communicate()


@contextmanager
def profiles(pilot):
    """Keep A open after recovery. All other browser profiles are single-use."""
    command = ['node', '/mfa.cjs']
    active = None

    def browse(data):
        nonlocal active
        if data['mode'] != 'baseline':
            return invoke(pilot, command, data)
        require(active is None, 'duplicate baseline')
        active = subprocess.Popen([*DOCKER, 'exec', '-i', pilot, *command],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  env={'PATH': os.environ['PATH'], 'DOCKER_CONFIG': os.environ['TMPDIR']})
        return exchange(active.stdin, active.stdout, data, timeout=60)

    def close():
        nonlocal active
        require(active is not None and active.poll() is None, 'missing profile A')
        output, _ = active.communicate(b'finish\n', timeout=20)
        require(active.returncode == 0 and json.loads(output) == {'closed': True}, 'profile A closed early')
        active = None

    try:
        yield browse, close
    finally:
        if active is not None:
            if active.poll() is None:
                active.kill()
            active.communicate()


@contextmanager
def laboratory(root, core):
    fixture.check_networks(True)
    record = json.loads(fixture.checked(HERE / 'keycloak-https.example.json', fixture.FIXTURE))
    record['certificate']['anchorSha256'] = fixture.certificates(root)
    for section in ('administrator', 'network'):
        record[section]['origin'] = ORIGIN
    record['edge'] = {'peer': '10.218.78.10', 'privateListener': '10.218.78.11'}
    plan = fixture.shared_candidate(record)
    fixture.edge_files(root, plan['sharedEdgeReview'])
    # Pin only explicit pilot readbacks, retaining both private allowlists and backend TLS.
    http = plan['routes.yml']['http']
    for i in range(2):
        name = f'node{i}'
        router = deepcopy(http['routers']['admin'])
        router['rule'] += f' && Header(`X-Fixture-Node`, `{i}`)'
        router['service'] = name
        http['middlewares'][name] = {'headers': {'customResponseHeaders': {'X-Fixture-Served': str(i)}}}
        router['middlewares'].append(name)
        http['routers'][name] = router
        pool = deepcopy(http['services']['keycloak'])
        pool['loadBalancer']['servers'] = [{'url': f'https://{name}:8443'}]
        http['services'][name] = pool
    for name in ('traefik.yml', 'routes.yml'):
        (root / name).write_bytes(canonical(plan[name]))
        (root / name).chmod(0o444)

    name = 'hx-mfa-' + secrets.token_hex(10)
    label = 'hexalith.rehearsal=' + name
    front, back, transit = [name + suffix for suffix in ('-front', '-back', '-transit')]
    run = ['run', '--detach', '--pull=never', '--label', label, '--log-driver=none']
    limited = [*run, '--cap-drop=ALL', '--security-opt=no-new-privileges']
    proxy = [*limited, '--read-only', '--user', '65534:65534']
    mount = fixture.mount
    print('Disposable lab · ' + label, flush=True)
    try:
        for i, network in enumerate((front, back, transit), 76):
            docker('network', 'create', '--internal', '--subnet', f'10.218.{i}.0/24', '--label', label, network)
        password = secrets.token_hex(32)
        bootstrap = secrets.token_hex(32)
        db = docker(*run, '--network', back, '--network-alias', 'database', '--tmpfs', '/var/lib/postgresql/data',
                    '--health-cmd', 'pg_isready -h 127.0.0.1 -U postgres', '--health-interval', '2s',
                    '--env', 'POSTGRES_PASSWORD', POSTGRES, environment={'POSTGRES_PASSWORD': password})
        wait_for(lambda: docker('inspect', '--format', '{{.State.Health.Status}}', db) == 'healthy', 'database')
        require(docker('exec', db, 'psql', '-XAt', '-U', 'postgres', '-c', 'SHOW server_version_num') == '150015',
                'database version')
        nodes, clients = [], []
        for i in range(2):
            env = {'KC_DB_PASSWORD': password}
            if i == 0:
                env.update(KC_BOOTSTRAP_ADMIN_CLIENT_ID='lab-setup', KC_BOOTSTRAP_ADMIN_CLIENT_SECRET=bootstrap)
            node = docker(*run[:-1], '--log-driver=local', '--network', back, '--network-alias', 'server.lan.test',
                          '--network-alias', f'node{i}',
                          *mount(root / 'server.pem', '/opt/keycloak/conf/server.pem'),
                          *mount(root / 'server.key', '/opt/keycloak/conf/server.key'),
                          *[arg for key in env for arg in ('--env', key)],
                          '--env', 'KC_DB=postgres', '--env', 'KC_DB_USERNAME=postgres',
                          '--env', 'KC_DB_URL=jdbc:postgresql://database:5432/postgres',
                          '--env', 'KC_HOSTNAME=' + plan['keycloak']['preservePublicOrigin'],
                          '--env', 'KC_HOSTNAME_ADMIN=' + ORIGIN,
                          '--env', 'KC_PROXY_HEADERS=xforwarded', '--env', 'KC_PROXY_TRUSTED_ADDRESSES=10.218.77.10',
                          '--env', 'KC_HTTP_ENABLED=false', '--env', 'KC_HTTPS_CERTIFICATE_FILE=/opt/keycloak/conf/server.pem',
                          '--env', 'KC_HTTPS_CERTIFICATE_KEY_FILE=/opt/keycloak/conf/server.key',
                          KEYCLOAK, 'start', environment=env)
            nodes.append(node)
            wait_for(lambda: 'Keycloak 26.7.4 on JVM' in docker('logs', node), 'Keycloak startup')
            clients.append(docker(*limited, '--network', 'container:' + node, '--read-only', '--user', '65534:65534',
                                  *mount(root / 'backend.pem', '/backend.pem'),
                                  *mount(HERE / 'keycloak-lab/loopback.py', '/loopback.py'),
                                  fixture.CLIENT, 'sleep', 'infinity'))
        for node in nodes:
            wait_for(lambda: any('ISPN000094' in line and '(2) [' in line for line in docker('logs', node).splitlines()),
                     'missing two-node view')
        docker(*proxy, '--network', f'name={transit},ip=10.218.78.11', '--network', f'name={back},ip=10.218.77.10',
               *mount(root / 'traefik.yml', '/private/traefik.yml'), *mount(root / 'routes.yml', '/private/routes.yml'),
               *mount(root / 'admin.pem', '/private/chain.pem'), *mount(root / 'admin.key', '/private/key.pem'),
               *mount(root / 'backend.pem', '/private/backend-ca.pem'), TRAEFIK, '--configFile=/private/traefik.yml')
        docker(*proxy, '--network', f'name={front},ip=10.218.76.10,alias=admin.lan.test,alias=login.example.test',
               '--network', f'name={transit},ip=10.218.78.10',
               *mount(root / 'edge.yml', '/lab/edge.yml'), *mount(root / 'dynamic', '/lab/dynamic'),
               *mount(root / 'public.pem', '/lab/public.pem'), *mount(root / 'public.key', '/lab/public.key'),
               TRAEFIK, '--configFile=/lab/edge.yml')
        pilot = docker(*limited, '--network', front, '--ip', '10.218.76.40',
                       '--user', f'{os.getuid()}:{os.getgid()}', '--env', 'HOME=/var/tmp', '--tmpfs', '/var/tmp',
                       *mount(root / 'ca.pem', '/ca.pem'), *mount(HERE / 'keycloak-lab/shared.py', '/checks/shared.py'),
                       *mount(root / 'nss', '/nss'), *mount(core, '/playwright-core'),
                       *mount(HERE / 'keycloak-lab/mfa.cjs', '/mfa.cjs'), fixture.CLIENT, 'sleep', 'infinity')
        hashes = [hashlib.sha256(subprocess.check_output(
            ['openssl', 'x509', '-in', root / (leaf + '.pem'), '-outform', 'DER'], timeout=10)).hexdigest()
                  for leaf in ('public', 'admin')]
        docker('exec', pilot, 'python3', '-B', '/checks/shared.py', *hashes)
        routes = [digest(canonical([http['routers'][name], http['services'][name], http['middlewares'][name]]))
                  for name in ('node0', 'node1')]
        def public():
            docker('exec', pilot, 'python3', '-B', '/checks/shared.py', *hashes)

        yield clients, pilot, bootstrap, routes, public
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        cleanup(label)


def capture_hashes():
    return {name: digest((HERE / name).read_bytes()) for name in
            ('keycloak-lab/mfa.cjs', 'mfa_scenario.py', 'keycloak_mfa_lab.py',
             'mfa_recovery.py', 'recovery_watcher.py', 'keycloak-lab/loopback.py', 'keycloak-lab/shared.py')}


def main():
    capture = capture_hashes()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('playwright_core', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    core = args.playwright_core.resolve()
    package = json.loads((core / 'package.json').read_text())
    require(package['name'] == 'playwright-core' and package['version'] == '1.64.1', 'core')
    scratch = private_path(Path(os.environ['TMPDIR']), PROJECT)
    output = private_path(args.output, PROJECT)
    private_path(output.parent, PROJECT)
    require(not output.exists() and scratch not in output.parents, 'fresh persistent output required')
    for image in IMAGES:
        require(docker('image', 'inspect', '--format', '{{.Os}}/{{.Architecture}}', image) == 'linux/amd64', 'image')
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    with tempfile.TemporaryDirectory(dir=scratch) as directory:
        root = Path(directory)
        with laboratory(root, core) as (clients, pilot, bootstrap, routes, public), profiles(pilot) as (browse, close):
            from mfa_scenario import rehearse
            with loopback(clients) as send:
                report = rehearse(send, browse, bootstrap, root, routes, close, public)
            require(capture == capture_hashes(), 'capture changed')
            report['captureSha256'] = capture
    report.update(images=IMAGES, disposition='HOLD', scope='disposable-only', cleanup=True)
    data = canonical(report)
    write_new(output, data)
    print('Offline receipt SHA-256', digest(data))
    return int(bool(report['gaps']))


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as error:
        import traceback
        for frame in traceback.extract_tb(error.__traceback__):
            print(Path(frame.filename).name, frame.lineno, file=sys.stderr)
        sys.exit('HOLD · offline MFA rehearsal incomplete')
