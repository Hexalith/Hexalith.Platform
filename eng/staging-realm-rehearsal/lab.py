"""Story 4.35. Disposable infrastructure only. No Keycloak HTTP client or import."""

import argparse
import hashlib
import os
from pathlib import Path
import secrets
import signal
import socket
import ssl
import subprocess
import sys
import tempfile
import time


ROOT = Path(__file__).resolve().parent
KEYCLOAK = "quay.io/keycloak/keycloak@sha256:82a77884f3af238beab1e7afd63b5f530e1b5c0590bd7aa60b40a40463e29b2c"
POSTGRES = "postgres@sha256:86d2fe3ed4d43250d2865b551fca46478361c4cd7e359939ad6e8663be274f3a"
TRAEFIK = "traefik@sha256:24841fe2de7304c149343d877d2923b4c8800a38ba015dea9174c23b20e344a0"
PROVIDER = "platform-requester-audience.jar"
PROVIDER_HASH = "85d82d9e26a0bb5ac785e896153ff964c249ebb4e9944556a806419ff849172d"
REQUESTS = {
    "seed.json": "8a994270b1273f492504807cfbb09679f5b5adffebcb085e26ca5a28e333115a",
    "manager.json": "cc863acbd54205e2e29c6cb3a2f1118cd277b72ddf7218b8d231f6f767dac471",
    "enable.json": "26b3426b2593763c96d0890b4a77a0bbf66d13fc512b0c6b138a23c290f30a2a",
}
HOST = "127.0.0.1"
PORTS = (18443, 18444)
DOCKER = ["docker", "--host", "unix:///var/run/docker.sock"]


def checked(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise RuntimeError(f"Empreinte incorrecte pour {path.name}")
    return data


def docker(*args, environment=None):
    # Never inherit a remote context, credentials or Docker proxy configuration.
    result = subprocess.run([*DOCKER, *args], env={"PATH": os.environ["PATH"],
                            "DOCKER_CONFIG": os.environ["TMPDIR"], **(environment or {})},
                            capture_output=True, timeout=90, text=True)
    if result.returncode:
        raise RuntimeError(f"Échec Docker ({args[0]}). Vérifier le moteur local, les images et les ports.")
    return result.stdout.strip()


def preflight():
    for name, digest in REQUESTS.items():
        checked(ROOT / "requests" / name, digest)
    jar = ROOT / PROVIDER
    if not jar.exists():
        jar = ROOT.parent.parent / "infrastructure/keycloak-local-realm" / PROVIDER
    provider = checked(jar, PROVIDER_HASH)
    for image in (KEYCLOAK, POSTGRES, TRAEFIK):
        if docker("image", "inspect", "--format", "{{.Os}}/{{.Architecture}}", image) != "linux/amd64":
            raise RuntimeError("Images linux/amd64 requises")
    for port in PORTS:
        try:
            with socket.socket() as sock:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                sock.bind((HOST, port))
        except OSError:
            raise RuntimeError(f"Port de laboratoire indisponible sur {HOST}:{port}") from None
    print("Paquet, images locales, extension et ports vérifiés.", flush=True)
    return provider


def wait_for(check, reason, seconds=180):
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        if check():
            return
        time.sleep(2)
    raise RuntimeError(reason)


def cleanup(label):
    # Select only objects created for this invocation, even after a lost Docker reply.
    for kind in ("container", "network"):
        ids = docker(kind, "ls", *(["-a"] if kind == "container" else []),
                     "--no-trunc", "-q", "--filter", "label=" + label).splitlines()
        if ids:
            docker(kind, "rm", *(["-f", "-v"] if kind == "container" else []), *ids)
    for kind in ("container", "network"):
        if docker(kind, "ls", *(["-a"] if kind == "container" else []), "-q", "--filter", "label=" + label):
            raise RuntimeError("Nettoyage incomplet")
    print("Conteneurs et réseaux de cette session absents.", flush=True)


def publish(directory, name, label, nodes):
    # Docker Desktop does not publish ports on internal networks. Only a
    # fixed TCP relay joins the second bridge. It has neither keys nor API access.
    bridge = name + "-local"
    docker("network", "create", "--label", label, bridge)
    config = directory / "tcp.toml"
    config.write_text("".join(f"""
[tcp.routers.node{port}]
  entryPoints = ["node{port}"]
  rule = "HostSNI(`*`)"
  service = "node{port}"
[[tcp.services.node{port}.loadBalancer.servers]]
  address = "{node}:8443"
""" for port, node in zip(PORTS, nodes, strict=True)))
    config.chmod(0o444)
    relay = docker("run", "--pull=never", "--detach", "--label", label,
                   "--network", bridge, "--network", name, "--read-only",
                   "--cap-drop=ALL", "--security-opt=no-new-privileges", "--user", "65534:65534",
                   "--volume", f"{config}:/tcp.toml:ro", "--log-driver=local",
                   "--publish", f"{HOST}:18443:18443", "--publish", f"{HOST}:18444:18444",
                   TRAEFIK, "--global.checknewversion=false", "--global.sendanonymoususage=false",
                   "--providers.file.filename=/tcp.toml", "--providers.file.watch=false",
                   "--entrypoints.node18443.address=:18443", "--entrypoints.node18444.address=:18444")
    for port in PORTS:
        if docker("port", relay, f"{port}/tcp") != f"{HOST}:{port}":
            raise RuntimeError("Publication de port inattendue")


def certificate(directory, port):
    cert, key = directory / f"{port}.pem", directory / f"{port}.key"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
                    "-subj", "/CN=localhost", "-addext", "subjectAltName=IP:127.0.0.1",
                    "-keyout", key, "-out", cert], check=True, capture_output=True)
    # Container UID 1000 can read these mounts. The parent stays private (0700).
    for file in (cert, key):
        file.chmod(0o444)
    return cert, key


def check_tls(port, cert):
    context = ssl.create_default_context(cafile=str(cert))
    der = ssl.PEM_cert_to_DER_cert(cert.read_text())

    def handshake():
        try:
            with socket.create_connection((HOST, port), timeout=5) as conn:
                with context.wrap_socket(conn, server_hostname=HOST) as tls:
                    if tls.getpeercert(binary_form=True) != der:
                        raise RuntimeError("Certificat inattendu")
                    return True
        except (ConnectionRefusedError, ConnectionResetError, ssl.SSLEOFError):
            # The loopback listener may be published before the relay is ready.
            return False

    wait_for(handshake, f"Relais TLS indisponible sur {port}", seconds=20)
    return hashlib.sha256(der).hexdigest()


def launch(directory, provider, interactive):
    name = "hx435-" + secrets.token_hex(10)
    label = "hexalith.rehearsal=" + name
    certificates = {port: certificate(directory, port) for port in PORTS}
    (directory / PROVIDER).write_bytes(provider)
    (directory / PROVIDER).chmod(0o444)
    password = secrets.token_hex(32)
    run = ["run", "--pull=never", "--detach", "--network", name, "--label", label, "--log-driver=local"]
    database = name + "-db"
    db_env = {"KC_DB_PASSWORD": password}
    db_options = ["--env", "KC_DB=postgres", "--env", "KC_DB_USERNAME=postgres",
                  "--env", f"KC_DB_URL=jdbc:postgresql://{database}:5432/postgres", "--env", "KC_DB_PASSWORD"]

    def start_node(port):
        node = name + "-" + str(port)
        cert, key = certificates[port]
        docker(*run, "--name", node, *db_options,
               "--volume", f"{directory / PROVIDER}:/opt/keycloak/providers/{PROVIDER}:ro",
               "--volume", f"{cert}:/opt/keycloak/conf/cert.pem:ro",
               "--volume", f"{key}:/opt/keycloak/conf/key.pem:ro",
               "--env", "KC_HTTPS_CERTIFICATE_FILE=/opt/keycloak/conf/cert.pem",
               "--env", "KC_HTTPS_CERTIFICATE_KEY_FILE=/opt/keycloak/conf/key.pem",
               "--env", f"KC_HOSTNAME=https://{HOST}:{PORTS[0]}", "--env", "KC_HTTP_ENABLED=false",
               "--env", "KC_HTTP_ACCESS_LOG_ENABLED=false", KEYCLOAK, "start", environment=db_env)

        def ready():
            if docker("inspect", "--format", "{{.State.Running}}", node) != "true":
                raise RuntimeError("Arrêt inattendu de Keycloak")
            return "Keycloak 26.7.4 on JVM" in docker("logs", node)

        wait_for(ready, "Démarrage Keycloak incomplet")
        print(f"Nœud {port} démarré.", flush=True)
        return node

    print(f"Session locale · {label}", flush=True)
    try:
        docker("network", "create", "--internal", "--label", label, name)
        docker(*run, "--name", database, "--tmpfs", "/var/lib/postgresql/data",
               "--health-cmd", "pg_isready -h 127.0.0.1 -U postgres", "--health-interval", "2s",
               "--env", "POSTGRES_PASSWORD", POSTGRES, environment={"POSTGRES_PASSWORD": password})
        wait_for(lambda: docker("inspect", "--format", "{{.State.Health.Status}}", database) == "healthy",
                 "Initialisation PostgreSQL incomplète")
        if docker("exec", database, "psql", "-XAt", "-U", "postgres", "-c", "SHOW server_version_num") != "150015":
            raise RuntimeError("Version PostgreSQL inattendue")
        if interactive:
            # Only a human at a separate local TTY may initialize the lab account.
            setup = docker(*run, *db_options, "--entrypoint", "/usr/bin/sleep", KEYCLOAK, "infinity",
                           environment=db_env)
            print("Préparation humaine séparée uniquement si autorisée. Identifiant du conteneur ci-dessous.")
            print(setup, flush=True)
            if input("Après préparation et sortie du second terminal, saisir PRÊT pour lancer A et B > ") != "PRÊT":
                raise RuntimeError("Préparation interrompue avant le démarrage des nœuds")
            docker("container", "rm", "-f", "-v", setup)
        nodes = [start_node(port) for port in PORTS]
        for node in nodes:
            wait_for(lambda: any("ISPN000094" in line and "(2) [" in line
                                 for line in docker("logs", node).splitlines()), "Vue à deux nœuds absente")
        publish(directory, name, label, nodes)
        for port, (cert, _) in certificates.items():
            fingerprint = check_tls(port, cert)
            if interactive:
                print(f"Certificat {port} · {cert}\nSHA-256 DER · {fingerprint}")
        print("PostgreSQL 15.15 · Keycloak 26.7.4 × 2 · TLS vérifié · aucun appel HTTP.", flush=True)
        if interactive:
            print(f"A https://{HOST}:{PORTS[0]} · B https://{HOST}:{PORTS[1]}")
            input("Laisser ce terminal ouvert. Entrée détruit le laboratoire > ")
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        cleanup(label)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "smoke", "session"), default="check", nargs="?")
    mode = parser.parse_args().mode
    if not os.environ.get("TMPDIR") or (mode == "session" and not sys.stdin.isatty()):
        parser.error("Utiliser run-with-temp et un terminal interactif pour session")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    provider = preflight()
    if mode != "check":
        with tempfile.TemporaryDirectory(dir=os.environ["TMPDIR"]) as directory:
            launch(Path(directory), provider, mode == "session")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as error:
        sys.exit(f"STOP · {error}")
    except (OSError, EOFError, subprocess.SubprocessError, KeyboardInterrupt) as error:
        sys.exit(f"STOP · {type(error).__name__}. Vérifier le nettoyage avec le label de session.")
