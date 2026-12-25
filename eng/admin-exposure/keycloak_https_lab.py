"""Exercise the fixed example in disposable containers. No operator data or published ports."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import signal
import subprocess
import sys
import tempfile

from keycloak_https import candidate

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'staging-realm-rehearsal'))
from lab import KEYCLOAK, POSTGRES, TRAEFIK, checked, cleanup, docker, wait_for

CLIENT = 'mcr.microsoft.com/playwright@sha256:9bd26ad900bb5e0f4dee75839e957a89ae89c2b7ab1e76050e559790e946b948'
FIXTURE = '70989090e90a5d3c10ab15b5f72b7df55035a4d6371d83b12967883567d5948c'


def certificates(root):
    def run(*args):
        return subprocess.run(args, cwd=root, check=True, capture_output=True, timeout=20).stdout

    run('openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1',
        '-subj', '/CN=Disposable lab', '-addext', 'basicConstraints=critical,CA:TRUE',
        '-keyout', 'ca.key', '-out', 'ca.pem')
    for name in ('admin', 'server'):
        (root / 'san').write_text(f'subjectAltName=DNS:{name}.lan.test\nextendedKeyUsage=serverAuth\n')
        run('openssl', 'req', '-newkey', 'rsa:2048', '-nodes', '-subj', f'/CN={name}.lan.test',
            '-keyout', name + '.key', '-out', 'request')
        run('openssl', 'x509', '-req', '-in', 'request', '-CA', 'ca.pem', '-CAkey', 'ca.key',
            '-days', '1', '-extfile', 'san', '-out', name + '.pem')
    # Mounts cross UIDs. Keep the parent 0700 and the CA key private, even with umask 077.
    for name in ('admin.key', 'admin.pem', 'server.key', 'server.pem', 'ca.pem'):
        (root / name).chmod(0o444)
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
    if config['master.attributes.frontendUrl'] != 'https://admin.lan.test:9443':
        raise RuntimeError('Unexpected master origin')
    seeded = docker('exec', database, 'psql', '-XAt', '-U', 'postgres', '-c',
                    "INSERT INTO realm_attribute (realm_id, name, value) "
                    "SELECT id, 'frontendUrl', 'https://admin.lan.test:9443' FROM realm WHERE name='master'")
    if seeded != 'INSERT 0 1':
        raise RuntimeError('Fixture initialization failed')
    docker('start', node)
    wait_for(lambda: ready(2), 'Second start failed')
    return node


def rehearse(root, playwright):
    record = json.loads(checked(HERE / 'keycloak-https.example.json', FIXTURE))
    record['certificate']['anchorSha256'] = certificates(root)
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
        node = server([*run, '--network', backend], root, plan)
        docker(*run, '--network', f'name={network},ip=10.218.76.10,alias=admin.lan.test',
               '--network', f'name={backend},ip=10.218.77.10', '--user', '65534:65534',
               '--read-only', '--cap-drop=ALL', '--security-opt=no-new-privileges',
               *mount(root / 'traefik.yml', '/private/traefik.yml'),
               *mount(root / 'routes.yml', '/private/routes.yml'),
               *mount(root / 'admin.pem', '/private/chain.pem'), *mount(root / 'admin.key', '/private/key.pem'),
               *mount(root / 'ca.pem', '/private/backend-ca.pem'), TRAEFIK, '--configFile=/private/traefik.yml')
        print('Keycloak and private listener started', flush=True)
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
            docker('exec', client, 'python3', '-B', '/checks/check.py', 'pilot' if pilot else 'excluded')
            if pilot:
                print(group, docker('exec', client, 'node', '/checks/pilot.cjs'), flush=True)
                if docker('logs', node).count('fixture-request') <= before:
                    raise RuntimeError('Missing backend positive control')
            elif docker('logs', node).count('fixture-request') != before:
                raise RuntimeError('Excluded request reached the backend')
            else:
                print(group, 'denied before backend', flush=True)
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        cleanup(label)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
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
        rehearse(Path(directory), core)
    print('Offline example passed. Shared access remains on HOLD.')


if __name__ == '__main__':
    main()
