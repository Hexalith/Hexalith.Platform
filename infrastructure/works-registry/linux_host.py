"""Protected Linux host operations. Never accept a command, address or path from a peer.

The VM's independent facilities provide endpoint leases, identity issuance and
the process boundary for the existing Aspire host. Commands exchange protected
values on stdin/stdout only. This module owns the local changes and their checks.
"""
import base64
import fcntl
import hashlib
import ipaddress
import json
import os
import re
import secrets
import stat
import subprocess
import sys
import time
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import enrollment
import keycloak_admin
import operator_service as decisions
import recovery
from operator_service import (_canonical, _digest, _directory, _file, _hash, _parse, _remaining,
                              _require, _time, _uuid)

_ROOT = (Path("/opt/hexalith/platform") if Path(__file__).parent == Path("/usr/lib/hexalith/works-registry")
         else Path(__file__).resolve().parents[2])
_HOST = Path("/etc/hexalith/works-registry-host")
_LINUX = Path("/run/hexalith")
_STORAGE = Path("/var/lib/hexalith/works-registry-fleets")
_HOSTS = Path("/etc/hosts")
_DAPRD = Path("/opt/hexalith/dapr/.dapr/bin/daprd")
_NAMES = ("registry-ui.works.test", "registry-gateway.works.test")
_NETWORKS = tuple(map(ipaddress.ip_network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")))
_COMPONENTS = ("statestore", "pubsub", "configstore")
_AUTHORITY = "routing-works-owner"
_STATE_KEY = "works-development-authority"
_FOLDERS = ("catalog-custody", "scheduler-data", "discovery", "composition", "sdk-temp")
_RECEIVERS = {"eventstore": "gatewayUid", "works": "gatewayUid",
              "eventstore-admin": "adminUid", "eventstore-operations": "operationsUid"}
_PORTS = ("Sentry", "Placement", "Scheduler", "EventStoreDaprHttp")
_ISSUER = decisions._PROPOSAL["issuer"]
_SPI = "KC_SPI_USER_PROFILE__DECLARATIVE_USER_PROFILE__READ_ONLY_ATTRIBUTES"
_PREFIX = "hexalith-works-registry-*"
_SAFE_ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "NO_PROXY": "*", "no_proxy": "*",
             "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "ASPIRE_CLI_TELEMETRY_OPTOUT": "1",
             "OTEL_SDK_DISABLED": "true", "DOTNET_EnableDiagnostics": "0"}


def _toolchain():
    # Recovery is installed independently. It must remain importable when
    # the forward checkout (including eng/) is gone.
    sys.path.insert(0, str(_ROOT / "eng"))
    try:
        import works_toolchain
        return works_toolchain
    finally:
        sys.path.pop(0)


def _command(*command, data=None, timeout=5):
    result = subprocess.run(command, env=_SAFE_ENV, input=data or b"", check=True,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=_remaining(timeout))
    _require(len(result.stdout) <= 262144)
    return result.stdout


def facility(role, action, **payload):
    # Independent host identities are installed by the respective owners.
    # No caller-selected binary, connection string, argument or environment.
    _require(role in ("inventory", "pki", "leases", "aspire", "realm", "observer", "recovery"))
    nonce = str(uuid4())
    timeout = 20
    if role == "aspire" and action in recovery._CALLER_SECONDS:
        timeout = min(recovery._CALLER_SECONDS[action], payload["label"]["deadline"] - recovery._now())
        _require(timeout > 0)
    raw = _command("/usr/libexec/hexalith/registry-" + role,
                   data=_canonical({"request": nonce, "operation": action, **payload}), timeout=timeout)
    reply = _parse(raw)
    _require(set(reply) == {"request", "result"} and reply["request"] == nonce)
    return reply["result"]


def _catalog():
    return _toolchain().load(_ROOT, {"HexalithBuildsRoot": str(_ROOT / "references/Hexalith.Builds")})


def observations():
    """Repository-only inert input. A protected host supplies its own offline snapshot."""
    if _HOST.exists():
        return _parse(_private("observations.json"))
    catalog = _catalog()
    return {
        "dns": dict(zip(_NAMES, ("10.1.1.2", "10.1.1.3"))),
        "private": True, "trusted": True, "synchronized": True, "tenantUnused": True,
        "portsFree": True, "noExistingProfile": True, "isolatedVolumes": True,
        "redis": ["127.0.0.1:16101", "127.0.0.1:16102"], "issuer": _ISSUER,
        "proxy": False, "capture": False, "writers": 0, "keycloak": "26.6.4",
        "catalog": catalog["catalogSha256"], "runtime": catalog["linuxAmd64DaprdSha256"],
    }


def validate(observed):
    dns, redis = observed["dns"], observed["redis"]
    _require(type(dns) is dict and set(dns) == set(_NAMES) and len(set(dns.values())) == 2)
    for value in dns.values():
        address = ipaddress.IPv4Address(value)
        _require(any(address in network for network in _NETWORKS))
    _require(type(redis) is list and len(set(redis)) == len(redis) == 2)
    for address in redis:
        _require(re.fullmatch(r"127\.0\.0\.1:[1-9][0-9]{3,4}", address)
                 and 1024 <= int(address.split(":")[1]) < 65535
                 and address not in ("127.0.0.1:6379", "127.0.0.1:19090"))
    pins = _catalog()
    _require(_canonical(observed) == _canonical({
        "dns": dns, "private": True, "trusted": True, "synchronized": True,
        "tenantUnused": True, "portsFree": True, "noExistingProfile": True,
        "isolatedVolumes": True, "redis": redis, "issuer": _ISSUER,
        "proxy": False, "capture": False, "writers": 0, "keycloak": "26.6.4",
        "catalog": pins["catalogSha256"], "runtime": pins["linuxAmd64DaprdSha256"],
    }))


def _private(name):
    with _directory(_HOST, recovery._OWNER) as directory:
        return _file(directory, name, recovery._OWNER)[1]


def _write(path, raw, owner=None, *, before_link=None):
    """Create-only on the selected private filesystem, with no staging name."""
    _require(0 < len(raw) <= 32768)
    fd = os.open(path.parent, os.O_TMPFILE | os.O_RDWR, 0o600)
    try:
        _require(os.write(fd, raw) == len(raw))
        if owner is not None:
            os.fchown(fd, owner, -1)
        os.fsync(fd)
        directory = os.open(path.parent, os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            if before_link:
                before_link(recovery._file_id(os.fstat(fd)))
            os.link(f"/proc/self/fd/{fd}", path.name, dst_dir_fd=directory, follow_symlinks=True)
            _require(os.fstat(fd).st_nlink == 1)
            os.fsync(directory)
            return recovery._file_id(os.fstat(fd))
        finally:
            os.close(directory)
    finally:
        os.close(fd)


def _component(name, address):
    template = (_ROOT / "DaprComponents" / (name + ".yaml")).read_bytes()
    marker = b'value: "localhost:6379"'
    _require(template.count(marker) == 1 and template.count(b"- name: redisHost") == 1)
    return template.replace(marker, b'value: "' + address.encode("ascii") + b'"')


def _profile(directory, ring):
    return {"StateStoreComponentPath": str(directory / "statestore.yaml"),
            "PubSubComponentPath": str(directory / "pubsub.yaml"),
            "ConfigStoreComponentPath": str(directory / "configstore.yaml"), "Replicas": 1,
            "Catalog": {"CustodyDirectory": str(directory / "catalog-custody"),
                        "AuthorityComponentName": _AUTHORITY,
                        "AuthorityStateKey": _STATE_KEY,
                        "ActiveDigestKeyGeneration": "owner-v1", "DigestKeys": {"owner-v1": ring},
                        "SecretMapGeneration": "owner-v1", "SecretStore": "secretstore",
                        "LogicalSecretName": "eventstore-idempotency-ring"}}


def _sdk_owner(directory, catalog):
    # DevelopmentRouteCatalogCustody opens the exclusive lock and serializes
    # the composition options before any stopped-composition generation exists.
    _require(set(os.listdir(directory)) == {"owner.lock", "owner.json"})
    lock = os.stat("owner.lock", dir_fd=directory, follow_symlinks=False)
    _require(stat.S_ISREG(lock.st_mode) and lock.st_size == 0 and lock.st_nlink == 1
             and stat.S_IMODE(lock.st_mode) == 0o600 and lock.st_uid == recovery._OWNER)
    _require(_canonical(_parse(_file(directory, "owner.json", recovery._OWNER)[1])) == _canonical(catalog))


def _scheduler_tree(root):
    """Bind the observer's initialization inventory to the actual private tree."""
    inventory = {}
    pending = [root]
    has_data = False
    with _directory(root, recovery._OWNER) as directory:
        device = os.fstat(directory).st_dev
    _require(not root.is_mount())
    while pending:
        folder = pending.pop()
        names = os.listdir(folder)
        if folder == root:
            _require(names == ["dapr"])
        elif folder == root / "dapr":
            _require(names == ["scheduler"])
        for name in names:
            path = folder / name
            info = path.lstat()
            _require(len(inventory) < 1024 and info.st_uid == recovery._OWNER
                     and info.st_dev == device and not path.is_mount() and not info.st_mode & 0o022)
            if stat.S_ISDIR(info.st_mode):
                pending.append(path)
            else:
                _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                         and folder.is_relative_to(root / "dapr" / "scheduler"))
                has_data |= info.st_size > 0
            inventory[str(path.relative_to(root))] = recovery._file_id(info)
    _require(has_data)
    return _digest(_canonical(inventory))


def profile(directory, address, *, create=False, empty=True, composed=False, gate=None,
            expected=None, progress=None, scheduler=None):
    """Generate only under a newly owned empty scope. Never repair retained inputs."""
    if create:
        _require(not composed and expected is None)
        ring = base64.b64encode(secrets.token_bytes(32)).decode("ascii")
        files = {name + ".yaml": _component(name, address) for name in _COMPONENTS}
        files["profile.json"] = _canonical(_profile(directory, ring))
        if progress:
            progress("inputs", {k: _digest(v) for k, v in files.items()})
        gate()
        directory.mkdir(mode=0o700)
        with _directory(directory, recovery._OWNER) as root:
            if progress:
                progress("folder", recovery._file_id(os.fstat(root)))
            for name, value in files.items():
                gate()
                identity = _write(directory / name, value)
                if progress:
                    progress(name, identity)
            for folder in _FOLDERS:
                gate()
                (directory / folder).mkdir(mode=0o700)
                if progress:
                    progress(folder, recovery._file_id((directory / folder).lstat()))
    with _directory(directory, recovery._OWNER) as fd:
        files = [name + ".yaml" for name in _COMPONENTS]
        _require(set(os.listdir(fd)) == {*files, "profile.json", *_FOLDERS})
        raw = _file(fd, "profile.json", recovery._OWNER)[1]
        ring = _parse(raw)["Catalog"]["DigestKeys"]["owner-v1"]
        _require(len(base64.b64decode(ring, validate=True)) == 32 and raw == _canonical(_profile(directory, ring)))
        components = {}
        for name in _COMPONENTS:
            content = _file(fd, name + ".yaml", recovery._OWNER)[1]
            components[name] = _digest(content)
            if expected is None:
                _require(content == _component(name, address))
            else:
                _require(expected["components"][name] == components[name])
        ids = []
        for folder in _FOLDERS:
            with _directory(directory / folder, recovery._OWNER) as child:
                _require(not (directory / folder).is_mount())
                if empty:
                    if composed and folder == "catalog-custody":
                        _sdk_owner(child, _profile(directory, ring)["Catalog"])
                    elif composed and folder == "scheduler-data" and scheduler is not None:
                        _require(_scheduler_tree(directory / folder) == scheduler)
                    elif not composed or folder not in ("composition", "sdk-temp"):
                        _require(not os.listdir(child))
                ids.append(recovery._file_id(os.fstat(child)))
        _require(len({(item["device"], item["inode"]) for item in ids}) == len(_FOLDERS))
        return {"ring": _digest(ring.encode()), "profile": _digest(raw), "components": components, "directories": ids,
                "files": {name: recovery._inspect_file(fd, name, recovery._OWNER) for name in [*files, "profile.json"]}}


def _sdk_input(path):
    """Bounded read of an SDK-emitted private file. Catalogs can exceed the journal limit."""
    _require(path.resolve(strict=True) == path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == recovery._OWNER
                 and stat.S_IMODE(info.st_mode) == 0o600 and 0 < info.st_size <= 16 * 1024 * 1024)
        raw = stream.read(info.st_size + 1)
        _require(len(raw) == info.st_size and decisions._stamp(info) == decisions._stamp(os.fstat(fd))
                 == decisions._stamp(path.lstat()))
        return raw, recovery._file_id(info) | {"digest": _digest(raw)}


def _stream_digest(path, *, snapshot=False):
    """Hash a bounded regular file without materializing an assembly in memory."""
    _require(path.is_file() and path.resolve(strict=True) == path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        _require(stat.S_ISREG(info.st_mode) and 0 < info.st_size <= 256 * 1024 * 1024)
        if snapshot:
            _require(info.st_nlink == 1 and info.st_uid == recovery._OWNER
                     and stat.S_IMODE(info.st_mode) == 0o400)
        digest, left = hashlib.sha256(), info.st_size
        while left:
            _remaining()
            block = stream.read(min(left, 1024 * 1024))
            _require(block)
            digest.update(block)
            left -= len(block)
        _require(not stream.read(1) and decisions._stamp(info) == decisions._stamp(os.fstat(fd))
                 == decisions._stamp(path.lstat()))
        return recovery._file_id(info) | {"digest": digest.hexdigest(), "size": info.st_size}


def _prepared_owner(temp, config):
    """Verify the SDK's single executable owner and its private frozen runtime."""
    owner, = temp.glob("hexalith-selected-owner-*")
    metadata = owner / "metadata"
    with _directory(owner, recovery._OWNER):
        raw, receipt_id = _sdk_input(owner / "preparation.json")
    receipt = _parse(raw)
    project = _ROOT / "references/Hexalith.Works/src/Hexalith.Works/Hexalith.Works.csproj"
    root = "Hexalith.Works.dll"
    target = Path(receipt["targetPath"])
    # WorksPreviewModel uses the executable overload. Its declaration and
    # adapter paths must be the same frozen DLL, never the build output.
    _require(receipt["project"] == "works" and receipt["projectPath"] == str(project)
             and receipt["projectSha256"] == _stream_digest(project)["digest"]
             and receipt["metadataPath"] == str(metadata / root) and "ownerArtifacts" not in receipt
             and receipt["assembly"].split(",")[0] == "Hexalith.Works"
             and target.name == root and any(target.is_relative_to(path) for path in config["roots"])
             and receipt["targetSha256"] == _stream_digest(target)["digest"])
    runtime = receipt["managedRuntime"]
    probe = "Hexalith.EventStore.RuntimeIdentityProbe.dll"
    deps = "Hexalith.Works.deps.json"
    options = "Hexalith.Works.runtimeconfig.json"
    _require(runtime["protocol"] == "EventStoreSelectedOwnerManagedRuntimeV1"
             and 1 <= len(receipt["dependencies"]) <= 4096)
    expected = {}
    for item in receipt["dependencies"]:
        name = item["name"]
        _require(set(item) == {"name", "sha256"} and name not in expected and name != probe
                 and (re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.+-]*\.dll", name)
                      or name in (deps, options, "Hexalith.Works.runtimeconfig.dev.json")))
        expected[name] = _hash(item["sha256"])
    _require(expected.get(root) == receipt["targetSha256"] and expected.get(deps) == runtime["depsSha256"]
             and expected.get(options) == runtime["runtimeConfigSha256"]
             and {"Hexalith.Works.Server.dll", "Hexalith.Works.Contracts.dll"} <= expected.keys())
    expected[probe] = _hash(runtime["probeSha256"])
    with _directory(metadata, recovery._OWNER) as directory:
        before = os.fstat(directory)
        _require(not owner.is_mount() and not metadata.is_mount() and set(os.listdir(directory)) == expected.keys())
        total, frozen = 0, {}
        for name, digest in expected.items():
            item = _stream_digest(metadata / name, snapshot=True)
            total += item["size"]
            _require(total <= 2 * 1024**3 and item["digest"] == digest)
            frozen[name] = item
        _require(decisions._stamp(before) == decisions._stamp(os.fstat(directory))
                 == decisions._stamp(metadata.lstat()))
    # The runtime probe, configs, logs and receipt stay with the AppHost.
    # The gateway resolver loads the executable and sibling DLLs by basename.
    dlls = {name: item for name, item in frozen.items() if name.endswith(".dll") and name != probe}
    view = {"path": str(metadata), "directory": recovery._file_id(before), "count": len(dlls),
            "digest": _digest(_canonical(dlls)), "readOnly": True}
    private = {"receipt": receipt_id, "snapshot": _digest(_canonical(frozen))}
    return str(metadata / root), view, private


def _receiver_settings(name, raw, root, sentry):
    """Reconstruct the SDK's serialized declarations from the effective Dapr ACL."""
    import yaml

    source = "accesscontrol" + ("" if name == "eventstore" else "." + name) + ".yaml"
    selected = yaml.safe_load((_ROOT / "DaprComponents" / source).read_bytes())
    # WorksRegistryPreparation.Discovery changes only the Sentry address
    # and adds a resolver bound to the current scope's SQLite file.
    expected = selected["spec"]
    expected["mtls"]["sentryAddress"] = f"127.0.0.1:{sentry}"
    expected["nameResolution"] = {"component": "sqlite", "version": "v1", "configuration": {
        "connectionString": str(root / "discovery" / "name-resolution.db"),
        "busyTimeout": "5s", "timeout": "2s", "disableWAL": "true"}}
    spec = _parse(raw)["spec"]
    _require(_canonical(spec) == _canonical(expected))
    acl = spec["accessControl"]
    _require(acl["defaultAction"] == "deny")
    grants = []
    for policy in acl["policies"]:
        caller = policy["appId"]
        _require(caller in _RECEIVERS and policy["defaultAction"] == "deny")
        for operation in policy["operations"]:
            _require(operation["action"] == "allow")
            grants.append({"CallerAppId": caller, "Method": operation["name"], "HttpMethods": operation["httpVerb"]})
    # System.Text.Json emits this property order, including [] on the Admin
    # receiver. Keep the actual setting in the protected manager exchange.
    settings = {"AuthorityRole": "eventstore-routing-authority-v1",
                "DeclaredInvocations": json.dumps(grants, separators=(",", ":"))}
    if name in ("eventstore", "eventstore-admin"):
        settings["ReceiverProfile"] = "eventstore-sdk-technical-http-composite-v1"
    if name in ("eventstore-admin", "eventstore-operations"):
        settings["Role"] = name.removeprefix("eventstore-") + "-receiver"
    return settings


def _sdk_views(root, config, number, *, composed=None):
    """Select the SDK's own files. Never export the workspace or catalog custody."""
    temp = root / "sdk-temp"
    with _directory(temp, recovery._OWNER) as directory:
        run, = [name for name in os.listdir(directory) if name.startswith("hexalith-route-catalog-")]
    sdk = temp / run
    with _directory(sdk, recovery._OWNER) as directory:
        coordination = recovery._file_id(os.fstat(directory))
        shared = {"catalog.json", "receipt.json"}
        owners = "eventstore-admin.actor-state-owners.json"
        acls = {name: name + ".configuration.json" for name in _RECEIVERS}
        required = shared | set(acls.values())
        if composed is not None:
            required.add(owners)
        # SDK custody inputs and backend dependencies must never enter a receiver view.
        _require(set(os.listdir(directory)) == required | {
            "authority.backend.json", "authority.component.json", "authority.dependencies.json"})
    inputs = {name: _sdk_input(sdk / name) for name in required}
    receipt = _parse(inputs["receipt.json"][0])
    _require(re.fullmatch("[0-9a-f]{32}", receipt["instanceId"])
             and receipt == {"instanceId": receipt["instanceId"], "bindingVersion": 2,
                             "rootDigest": inputs["catalog.json"][1]["digest"]})
    authority = _AUTHORITY
    component, = temp.glob(f"aspire-dapr.*/{authority}/{authority}.yaml")
    raw, component_id = _sdk_input(component)
    rendered = _parse(raw)
    _require(rendered["kind"] == "Component" and rendered["spec"]["type"] == "state.redis"
             and rendered["metadata"]["name"] == authority and rendered["scopes"] == sorted(_RECEIVERS)
             and rendered["metadata"]["labels"]["hexalith.io/component-role"] == "eventstore-routing-authority-v1")
    metadata = rendered["spec"]["metadata"]
    _require(len(metadata) == 3 and {item["name"]: item["value"] for item in metadata} == {
        "redisHost": config["inventory"]["redis"][number - 1], "redisPassword": "", "keyPrefix": "name"})
    result = {}
    assembly, dlls, private = _prepared_owner(temp, config)
    for name, uid in _RECEIVERS.items():
        selected = shared | {acls[name]}
        paths = {"Directory": str(sdk), "CatalogPath": str(sdk / "catalog.json"),
                 "AccessControlPath": str(sdk / acls[name]), "ComponentPath": str(component),
                 "InstanceId": receipt["instanceId"], "RootDigest": receipt["rootDigest"], "HostId": name,
                 "AttemptId": receipt["instanceId"], "CoordinatorHostId": "eventstore", "BindingVersion": "2",
                 "AppId": name, "RequiredHostIds": sorted(_RECEIVERS), "SelectedAppIds": sorted(_RECEIVERS)}
        paths.update(_receiver_settings(name, inputs[acls[name]][0], root, config["controlPorts"][number - 1]["Sentry"]))
        files = {str(sdk / key): inputs[key][1] for key in selected}
        files[str(component)] = component_id
        result[name] = {"uid": config[uid], "bootstrap": paths, "readOnly": files,
                        "routeCatalog": {"StateStore": authority, "StateKey": _STATE_KEY},
                        "coordination": coordination, "private": True}
        if name == "eventstore":
            paths.update(OwnerAssemblies=[assembly], AdapterAssemblies=[assembly])
            result[name]["assemblies"] = dlls
    if composed is not None:
        # BeforeResourceStarted publishes the Admin receipt only after
        # Works and Operations have started their suspended processes.
        _require(composed == {"views": result, "owner": private})
        _require(_parse(b'{"owners":' + inputs[owners][0] + b'}')["owners"] == [{
            "AppId": "eventstore", "HttpEndpoint": "http://localhost:" +
            str(config["controlPorts"][number - 1]["EventStoreDaprHttp"]) + "/", "ApiTokenConfigured": True}])
        admin = result["eventstore-admin"]
        admin["bootstrap"]["ActorStateOwnersPath"] = str(sdk / owners)
        admin["readOnly"][str(sdk / owners)] = inputs[owners][1]
        return result
    return {"views": result, "owner": private}


def _ports(config):
    starts = config["controlPorts"]
    _require(type(starts) is list and len(starts) == 2
             and all(type(start) is dict and set(start) == set(_PORTS) for start in starts))
    ports = [config["operatorPort"], config["serverPort"], 19090,
             *(int(endpoint.split(":")[1]) for endpoint in config["inventory"]["redis"]),
             *(start[name] for start in starts for name in _PORTS)]
    _require(all(type(p) is int and 1024 <= p < 65535 and p != 6379 for p in ports)
             and len(set(ports)) == len(ports))
    return ports


def _host_config(binding):
    raw = _private("host.json")
    _require(_digest(raw) == binding["hostDigest"])
    config = _parse(raw)
    _require(set(config) == {"source", "machine", "images", "inventory", "ca", "peers",
                             "addresses", "operatorPort", "serverPort", "controlPorts", "serverUid", "gatewayUid",
                             "browserUid", "adminUid", "operationsUid", "roots", "evidence"})
    validate(config["inventory"])
    _require(config["addresses"] == config["inventory"]["dns"])
    _ports(config)
    users = [config[k] for k in ("serverUid", "gatewayUid", "browserUid", "adminUid", "operationsUid")]
    _require(len(set(users)) == len(users) and all(type(u) is int and u > 0 for u in users))
    _require(_hash(config["machine"]) == _digest(Path("/etc/machine-id").read_bytes()))
    roots = [Path(p) for p in config["roots"]]
    _require(_ROOT in roots and len(roots) >= 3)
    for path in [*roots, Path(config["evidence"])]:
        _require(path.is_absolute() and path.resolve(strict=True) == path and path.is_dir()
                 and not any(root.is_relative_to(path) or path.is_relative_to(root)
                             for root in (_STORAGE, _LINUX, _HOST)))
    return config


def _trust(config, expiry):
    from cryptography import x509
    from cryptography.x509.oid import ExtendedKeyUsageOID
    import peers

    ca = x509.load_pem_x509_certificate(_private("ca.pem"))
    _require(peers._spki(ca) == _hash(config["ca"]) and ca.extensions.get_extension_for_class(
        x509.BasicConstraints).value.ca)
    now = datetime.now(UTC)
    _require(ca.not_valid_before_utc <= now < expiry <= ca.not_valid_after_utc)
    roles = {"server", "operator", "gateway", "recovery", "browser", "ui", "https"}
    _require(set(config["peers"]) == roles and len(set(config["peers"].values())) == len(roles))
    for role, pin in config["peers"].items():
        leaf = x509.load_pem_x509_certificate(_private(role + ".pem"))
        leaf.verify_directly_issued_by(ca)
        usage = ExtendedKeyUsageOID.SERVER_AUTH if role in ("ui", "https", "operator") else ExtendedKeyUsageOID.CLIENT_AUTH
        _require(peers._leaf_pin(leaf, usage) == _hash(pin)
                 and leaf.not_valid_before_utc <= now < expiry <= leaf.not_valid_after_utc)
        if role in ("ui", "https", "operator", "server"):
            expected = (x509.DNSName(_NAMES[role == "https"]) if role in ("ui", "https")
                        else x509.IPAddress(ipaddress.IPv4Address("127.0.0.1")))
            _require(list(leaf.extensions.get_extension_for_class(x509.SubjectAlternativeName).value) == [expected])
        if role == "server":
            peers._leaf_pin(leaf, ExtendedKeyUsageOID.SERVER_AUTH)


def _inspect_machine(config, binding):
    versions = {"dotnet": _command("dotnet", "--version").decode().strip(),
                "aspire": _command("aspire", "--version").decode().strip()}
    versions["dapr"], = re.findall(r"^CLI version: ([0-9.]+)$",
                                    _command("dapr", "--version").decode(), re.MULTILINE)
    # Never execute even a version probe from unqualified bytes.
    versions["daprd"] = _catalog()["daprRuntime"]
    _toolchain().registry_pins(_ROOT, _DAPRD, versions=versions)
    runtime, = re.findall(r"^(?:Runtime version: )?([0-9.]+)$",
                          _command(str(_DAPRD), "--version").decode(), re.MULTILINE)
    _require(runtime == versions["daprd"])
    _require(_command("timedatectl", "show", "-p", "NTPSynchronized", "--value").strip() == b"yes")
    source = config["source"]
    _require(set(source) == {"platform", "Works", "EventStore", "Builds"})
    for name, revision in source.items():
        path = _ROOT if name == "platform" else _ROOT / "references" / ("Hexalith." + name)
        _require(re.fullmatch("[0-9a-f]{40}", revision)
                 and _command("git", "-C", str(path), "rev-parse", "HEAD").decode().strip() == revision
                 and not _command("git", "--no-optional-locks", "-C", str(path), "status", "--porcelain",
                                  "--untracked-files=all"))
        if path != _ROOT:
            _require(_command("git", "-C", str(_ROOT), "rev-parse", "HEAD:references/Hexalith." + name
                              ).decode().strip() == revision)
    images = config["images"]
    _require(set(images) == {"keycloak", "redis", "sentry", "placement", "scheduler"})
    # DaprSelfHostedMtls uses the Builds runtime and the same daprio/dapr
    # image for both control-plane processes in the ordinary runtime branch.
    tags = {"keycloak": "quay.io/keycloak/keycloak:26.6.4", "sentry": "daprio/sentry:" + runtime,
            "placement": "daprio/dapr:" + runtime, "scheduler": "daprio/dapr:" + runtime}
    _require(images["placement"] == images["scheduler"])
    for name, image in images.items():
        tag, digest = image.split("@")
        _require(re.fullmatch(r"sha256:[0-9a-f]{64}", digest)
                 and (re.fullmatch(r"redis:[a-z0-9._-]+", tag) if name == "redis" else tag == tags[name]))
        actual = _command("docker", "image", "inspect", "--format", "{{range .RepoDigests}}{{println .}}{{end}}",
                          tag).decode().splitlines()
        _require(tag.rsplit(":", 1)[0] + "@" + digest in actual)
    observation = facility("inventory", "inspect", inventory=binding["inventoryRef"],
                           tenant=decisions._PROPOSAL["tenant"], machine=config["machine"])
    validate(observation)
    _require(observation == config["inventory"])
    return observation


def _dns_lines(config, nonce):
    return [f"{config['addresses'][name]} {name} # registry-{_uuid(nonce)}\n".encode() for name in _NAMES]


def _dns(config, nonce, action):
    lines = _dns_lines(config, nonce)
    fd = os.open(_HOSTS, (os.O_RDONLY if action == "inspect" else os.O_RDWR) | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        info = os.fstat(fd)
        _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == recovery._OWNER
                 and not info.st_mode & 0o022 and info.st_size < 262144)
        data = os.read(fd, 262144)
        _require(len(data) == info.st_size and data.endswith(b"\n"))
        matches = [line for line in data.splitlines(keepends=True)
                   if set(line.lower().split(b"#")[0].split()[1:]) & {n.encode() for n in _NAMES}]
        _require(matches in ([], lines))
        if action == "inspect":
            return bool(matches)
        if action == "create":
            _require(not matches)
            _require(os.write(fd, b"".join(lines)) == sum(map(len, lines)))
        else:
            # Refuse even a suffix change. Never rewrite another owner's bytes.
            _require(action == "retire" and matches == lines and data.endswith(b"".join(lines)))
            os.ftruncate(fd, len(data) - sum(map(len, lines)))
        os.fsync(fd)
    finally:
        os.close(fd)


def _verify_names(config):
    for name in _NAMES:
        records = _command("getent", "ahosts", name).decode().splitlines()
        _require({line.split()[0] for line in records} == {config["addresses"][name]})


def _lease(config, binding, operation, label, *, released=False):
    endpoints = [[address, 443] for address in config["addresses"].values()]
    endpoints += [["127.0.0.1", port] for port in _ports(config) if port != config["operatorPort"]]
    result = facility("leases", operation, label=label, endpoints=endpoints,
                      expires=binding["expires"], owner=binding["cleanupOwnerRef"])
    held = result["held"]
    _require(type(held) is bool and (released is None or held is (operation != "release" and not released)))
    _require(_canonical(result) == _canonical({"endpoints": endpoints, "allocation": label["allocation"],
                                              "held": held, "public": False}))
    return held


def _mount(path, uid, nonce, target, *, empty=False):
    # -T also identifies the containing filesystem between mkdir and mount.
    # A failed command never means an absent mount.
    point, source, kind, options = _command(
        "findmnt", "-rn", "-T", str(path), "-o", "TARGET,SOURCE,FSTYPE,OPTIONS").decode().split()
    mounted = point == str(path)
    if mounted:
        _require(source == "registry-" + _uuid(nonce) and kind == "tmpfs"
                 and {"nodev", "nosuid", "noexec"} <= set(options.split(",")))
    else:
        _require(Path(point) in path.parents and not path.is_mount())
        uid = recovery._OWNER
    with _directory(path, uid) as directory:
        identity = recovery._file_id(os.fstat(directory))
        _require(mounted or identity == target)
        if empty or not mounted:
            _require(not os.listdir(directory))
        return {"target": target, "mounted": mounted, "root": identity | {"uid": uid}}


def _tmpfs(path, uid, nonce, gate, progress):
    gate()
    path.mkdir(mode=0o700)
    target = recovery._file_id(path.lstat())
    progress("target", target)
    gate()
    _command("mount", "-t", "tmpfs", "-o", f"mode=0700,uid={uid},nodev,nosuid,noexec,size=16M",
             "registry-" + _uuid(nonce), str(path))
    mount = _mount(path, uid, nonce, target, empty=True)
    _require(mount["mounted"])
    progress("mount", mount)
    return mount


def _check_mount(path, nonce, proof, *, remove=False):
    uid = proof["root"]["uid"]
    _require(_mount(path, uid, nonce, proof["target"], empty=remove) == proof)
    if not remove:
        return
    if proof["mounted"]:
        _command("umount", str(path))
        _require(not _mount(path, uid, nonce, proof["target"], empty=True)["mounted"])
    path.rmdir()
    _require(not os.path.lexists(path))


def _peer_trust(binding, config):
    return {"RunId": binding["runId"], "OperatorOrigin": "https://127.0.0.1:" + str(config["operatorPort"]),
            "ServerOrigin": "https://127.0.0.1:" + str(config["serverPort"]),
            **{k.title() + "Pin": config["peers"][k] for k in ("operator", "gateway", "server", "recovery")}}


def _role(uid, role, binding, config, label, gate, progress):
    from cryptography.hazmat.primitives import serialization
    from cryptography import x509
    import peers

    folder = _LINUX / ("works-registry-" + role)
    trust = _peer_trust(binding, config)
    if role == "server":
        trust["OperatorClientPin"] = config["peers"]["browser"]
    values = {"trust.json": _canonical(trust), "ca.pem": _private("ca.pem")}
    for purpose, prefix in [(role, "peer"), ("ui" if role == "server" else "https", "https")]:
        values[prefix + ".pem"] = _private(purpose + ".pem")
        cert = x509.load_pem_x509_certificate(values[prefix + ".pem"])
        _require(peers._spki(cert) == config["peers"][purpose])
        gate()
        key = base64.b64decode(facility("pki", "deliver-private", label=label, run=binding["runId"],
                                        purpose=purpose, pin=config["peers"][purpose]), validate=True)
        _require(serialization.load_pem_private_key(key, password=None).public_key() == cert.public_key())
        values[prefix + ".key"] = key
    gate()
    folder.mkdir(mode=0o700)
    directory = recovery._file_id(folder.lstat())
    progress(role, directory)
    ids = {}
    for name, raw in values.items():
        gate()
        # Record the anonymous inode and exact bytes before it becomes visible.
        def reserve(inode):
            ids[name] = inode | {"digest": _digest(raw)}
            progress(role + "-" + name, ids[name])
            gate()
        _write(folder / name, raw, uid, before_link=reserve)
    gate()
    os.chown(folder, uid, -1)
    return {"uid": uid, "owner": uid, "directory": directory, "files": ids}


def _roles(config, binding, label, gate, progress):
    result = {}
    if not binding.get("components"):
        for role, uid in (("server", config["serverUid"]), ("gateway", config["gatewayUid"])):
            result[role] = _role(uid, role, binding, config, label, gate, progress)
    return result


def _check_roles(roles, *, remove=False):
    for role, identity in roles.items():
        path = _LINUX / ("works-registry-" + role)
        with _directory(path, identity["owner"]) as directory:
            _require(not path.is_mount() and recovery._file_id(os.fstat(directory)) == identity["directory"]
                     and set(os.listdir(directory)) == set(identity["files"]))
            for name, expected in identity["files"].items():
                stamp, content = _file(directory, name, identity["uid"])
                actual = recovery._inspect_file(directory, name, identity["uid"])
                _require(stamp[1] == actual["inode"] and actual | {"digest": _digest(content)} == expected)
            if remove:
                for name in identity["files"]:
                    os.unlink(name, dir_fd=directory)
                path.rmdir()


def _partial_mount(config, label, progress):
    """Reconcile the exact mount and visible application roles only after fencing."""
    private = label["kind"] == "private"
    path = enrollment._BOOT if private else recovery._CUSTODY
    uid = recovery._OWNER if private else config["serverUid"]
    roles = {}
    if private:
        for role in ("server", "gateway"):
            folder = _LINUX / ("works-registry-" + role)
            _require(os.path.lexists(folder) == (role in progress))
            if role in progress:
                owner = folder.lstat().st_uid
                user = config[role + "Uid"]
                _require("mount" in progress and owner in (recovery._OWNER, user))
                with _directory(folder, owner) as directory:
                    files = {name: progress[role + "-" + name] for name in os.listdir(directory)}
                roles[role] = {"owner": owner, "uid": user, "directory": progress[role], "files": files}
        _check_roles(roles)
    if "target" not in progress:
        _require(not progress and not os.path.lexists(path))
        return None
    mount = _mount(path, uid, label["allocation"], progress["target"], empty=True)
    _require("mount" not in progress or progress["mount"] == mount)
    return {"mount": mount, "roles": roles}


def _redis_label(label):
    return "registry-" + _uuid(label["scope"])


def _audit_path(label):
    return _LINUX / ("works-registry-audit-" + _uuid(label["scope"]))


def _audit(label, uid, *, empty=False):
    path = _audit_path(label)
    with _directory(path, uid) as directory:
        info = os.fstat(directory)
        _require(not path.is_mount() and _LINUX.lstat().st_mode & stat.S_IXOTH)
        names = set(os.listdir(directory))
        _require(not names if empty else names <= {"registry-eventstore.json", "registry-works.json",
                                                   "trusted-effects.jsonl"})
        for name in names:
            item = os.stat(name, dir_fd=directory, follow_symlinks=False)
            _require(stat.S_ISREG(item.st_mode) and item.st_uid == uid and item.st_nlink == 1)
        return recovery._file_id(info) | {"uid": uid}


def _volume(label):
    name = _redis_label(label)
    volume = _parse(_command("docker", "volume", "inspect", "--format", "{{json .}}", name))
    _require(volume["Name"] == name and volume["Driver"] == "local" and not volume["Options"]
             and volume["Labels"]["registry-owner"] == label["allocation"])
    return volume


def _volume_id(volume):
    root = Path(volume["Mountpoint"])
    _require(root.is_absolute() and root.resolve(strict=True) == root and root.is_dir())
    return recovery._file_id(root.lstat()) | {"name": volume["Name"]}


def _occupants(label):
    return _command("docker", "ps", "-aq", "--no-trunc", "--filter",
                    "volume=" + _redis_label(label)).decode().splitlines()


def _resources(label):
    # Look up by name AND allocation. Renames, duplicate labels, foreign
    # occupants and an unrelated replacement must never be treated as absence.
    name = _redis_label(label)
    owner = "label=registry-owner=" + label["allocation"]
    def find(command, by_name):
        names = _command("docker", *command, "--filter", by_name).decode().splitlines()
        labelled = _command("docker", *command, "--filter", owner).decode().splitlines()
        _require(names == labelled and len(names) <= 1)
        return names
    volumes = find(("volume", "ls", "-q"), "name=^" + name + "$")
    containers = find(("ps", "-aq", "--no-trunc"), "name=^/" + name + "$")
    _require(volumes in ([], [name]) and (volumes or not containers))
    if volumes:
        _volume(label)
        _require(_occupants(label) == containers)
    return bool(volumes), containers[0] if containers else None


def _absent(path):
    # A failed inspection or a dangling link is not evidence of removal.
    try:
        path.lstat()
    except FileNotFoundError:
        return True
    return False


def _scope_absent(label):
    _require(_absent(_STORAGE / _redis_label(label)) and _absent(_audit_path(label))
             and _resources(label) == (False, None))


def _redis(label, config, number, container, *, inactive=False, empty=False):
    _require(re.fullmatch("[0-9a-f]{64}", container))
    raw = _parse(_command("docker", "inspect", "--format", "{{json .}}", container))
    address = config["inventory"]["redis"][number - 1]
    port = address.split(":")[1]
    _require(raw["Id"] == container and raw["Name"] == "/" + _redis_label(label)
             and raw["Config"]["Image"] == config["images"]["redis"]
             and raw["Config"]["Labels"]["registry-owner"] == label["allocation"]
             and type(raw["State"]["Running"]) is bool
             and (inactive is None or raw["State"]["Running"] is (not inactive))
             and raw["HostConfig"]["PortBindings"] == {"6379/tcp": [{"HostIp": "127.0.0.1", "HostPort": port}]})
    mount, = raw["Mounts"]
    _require(mount["Type"] == "volume" and mount["Name"] == _redis_label(label)
             and mount["Destination"] == "/data" and mount["RW"] is True)
    _require(mount["Source"] == _volume(label)["Mountpoint"])
    _require(_occupants(label) == [container])
    if empty:
        _require(_command("docker", "exec", container, "redis-cli", "--raw", "DBSIZE").strip() == b"0")
        keys = _command("docker", "exec", container, "redis-cli", "--raw", "INFO", "keyspace")
        _require(keys.strip() == b"# Keyspace")
    return raw["State"]["Running"]


def _scope(label, config, number, gate, progress, *, components):
    name = _redis_label(label)
    address = config["inventory"]["redis"][number - 1]
    folder = _STORAGE / name
    # docker volume create is otherwise idempotent and can silently return
    # somebody else's existing volume. Verify emptiness AND ownership.
    _scope_absent(label)
    gate()
    _command("docker", "volume", "create", "--label", "registry-owner=" + label["allocation"], name)
    volume = _volume(label)
    _require(not os.listdir(volume["Mountpoint"]) and not _occupants(label))
    volume_id = _volume_id(volume)
    progress("volume", volume_id)
    gate()
    container = _command("docker", "create", "--pull=never", "--name", name,
                         "--label", "registry-owner=" + label["allocation"],
                         "--mount", "type=volume,source=" + name + ",destination=/data",
                         "--publish", address + ":6379", config["images"]["redis"]).decode().strip()
    _redis(label, config, number, container, inactive=True)
    progress("container", {"id": container})
    gate()
    # The independent lease broker admits this exact stopped container only.
    _require(facility("leases", "start-redis", label=label, container=container, endpoint=address) == container)
    _redis(label, config, number, container, empty=True)
    proof = profile(folder, address, create=True, gate=gate, progress=progress)
    audit = None
    if not components:
        path = _audit_path(label)
        gate()
        path.mkdir(mode=0o700)
        progress("audit", recovery._file_id(path.lstat()))
        gate()
        os.chown(path, config["gatewayUid"], -1)
        audit = _audit(label, config["gatewayUid"], empty=True)
    return {"redis": container, "volume": volume_id, "profile": proof,
            "folder": recovery._file_id(folder.stat()), "audit": audit}


def _scope_check(label, config, number, proof, *, inactive=False, empty=False, composed=False, scheduler=None):
    if "interrupted" in proof:
        _require(not empty and _resources(label) == (bool(proof["volume"]), proof["redis"]))
        if proof["volume"]:
            _require(_volume_id(_volume(label)) == proof["volume"])
        _scope_files(label, config, number, proof)
        if not proof["redis"]:
            return False
        # A stopped, never-started partial container must stay stopped.
        return _redis(label, config, number, proof["redis"], inactive=inactive if proof["running"] else True)
    _require(_resources(label) == (True, proof["redis"]) and _volume_id(_volume(label)) == proof["volume"])
    running = _redis(label, config, number, proof["redis"], inactive=inactive, empty=empty)
    _scope_files(label, config, number, proof, empty=empty, composed=composed, scheduler=scheduler)
    return running


def _scope_files(label, config, number, proof, *, empty=False, composed=False, scheduler=None, stage=None):
    """Validate all remaining inputs. Only the final intent can prove both paths gone."""
    root = _STORAGE / _redis_label(label)
    audit_gone = stage in ("audit", "folder") and _absent(_audit_path(label))
    if stage == "folder":
        _require(audit_gone)
        if _absent(root):
            return True
    if "interrupted" in proof:
        progress = dict(proof["interrupted"])
        if audit_gone:
            progress.pop("audit", None)
        expected = proof["files"] | {"audit": None} if audit_gone else proof["files"]
        _require(not empty and _partial_files(label, config, progress) == expected)
        return False
    _require(root.resolve(strict=True) == root and recovery._file_id(root.stat()) == proof["folder"])
    _require(profile(root, config["inventory"]["redis"][number - 1], empty=empty, composed=composed,
                     expected=proof["profile"], scheduler=scheduler) == proof["profile"])
    if proof["audit"] and not audit_gone:
        _require(_audit(label, config["gatewayUid"], empty=empty) == proof["audit"])
    return False


def _interrupted(label, config, number, progress):
    """Reconstruct only independently confirmed effects, after a durable drain."""
    volume, container = _resources(label)
    volume_id = _volume_id(_volume(label)) if volume else None
    if "volume" in progress:
        _require(volume and progress["volume"] == volume_id)
    if "container" in progress:
        _require(container and progress["container"] == {"id": container})
    running = False
    if container:
        _require("volume" in progress)
        running = _redis(label, config, number, container, inactive=None)
    if "inputs" in progress:
        # Profile preparation starts only after the running Redis passed
        # its emptiness checks. No stop was authorized during creation.
        _require(running and "container" in progress)
    files = _partial_files(label, config, progress)
    return {"interrupted": progress, "volume": volume_id, "redis": container, "running": running,
            "folder": progress.get("folder"), "audit": files["audit"], "files": files}


def _partial_files(label, config, progress):
    # File evidence outlives Docker resources. Pin even files created just
    # before an interrupted progress write, after checking the planned bytes.
    folder = _STORAGE / _redis_label(label)
    identities = {}
    _require(os.path.lexists(folder) == ("folder" in progress))
    if "folder" in progress:
        with _directory(folder, recovery._OWNER) as directory:
            _require(not folder.is_mount()
                     and recovery._file_id(os.fstat(directory)) == progress["folder"])
            inputs = progress["inputs"]
            names = set(os.listdir(directory))
            _require(names <= set(inputs) | set(_FOLDERS) and
                     set(progress).intersection(set(inputs) | set(_FOLDERS)) <= names)
            for name in names:
                info = os.stat(name, dir_fd=directory, follow_symlinks=False)
                identities[name] = recovery._file_id(info)
                if name in progress:
                    _require(recovery._file_id(info) == progress[name])
                if name in inputs:
                    _require(_digest(_file(directory, name, recovery._OWNER)[1]) == inputs[name])
                else:
                    with _directory(folder / name, recovery._OWNER) as child:
                        _require(not (folder / name).is_mount() and not os.listdir(child))
    audit = None
    path = _audit_path(label)
    _require(os.path.lexists(path) == ("audit" in progress))
    if "audit" in progress:
        uid = path.lstat().st_uid
        _require(uid in (recovery._OWNER, config["gatewayUid"]) and "folder" in progress)
        audit = _audit(label, uid, empty=True)
        _require(audit == progress["audit"] | {"uid": uid})
    return {"entries": identities, "audit": audit}


def _docker_change(*args):
    # Every call is followed by exact readback. A timeout may mean the
    # daemon has already performed the change.
    try:
        _command("docker", *args)
    except (TimeoutError, subprocess.SubprocessError):
        pass


def _removing(label, config, number, proof, stage):
    volume, container = _resources(label)
    if stage in ("audit", "folder"):
        _require(not volume and not container)
    if container:
        _require(stage == "container" and container == proof["redis"])
        _redis(label, config, number, container, inactive=True)
    elif proof["redis"]:
        _require(not _command("docker", "ps", "-aq", "--filter", "id=" + proof["redis"]).strip())
    if volume:
        _require(_volume_id(_volume(label)) == proof["volume"])
    else:
        _require(stage in ("volume", "audit", "folder") or not proof["volume"])
    return volume, container


def _scope_retire(label, config, number, proof, *, inactive, retain, record, stage):
    _require(not retain or "interrupted" not in proof and stage is None)
    if stage is None:
        running = _scope_check(label, config, number, proof, inactive=inactive)
        if running:
            record("stopping")
            _docker_change("stop", "--time", "1", proof["redis"])
            _require(_resources(label) == (True, proof["redis"]) and _volume_id(_volume(label)) == proof["volume"])
            _redis(label, config, number, proof["redis"], inactive=True)
    elif _scope_files(label, config, number, proof, stage=stage):
        _require(_removing(label, config, number, proof, stage) == (False, None))
        return
    if not retain:
        name = _redis_label(label)
        if stage in (None, "container"):
            volume, container = _removing(label, config, number, proof, "container")
            if container:
                record("remove-container")
                _docker_change("rm", container)
                _require(_removing(label, config, number, proof, "container") == (True, None))
            if volume:
                record("remove-volume")
        volume_stage = stage if stage in ("audit", "folder") else "volume"
        if _removing(label, config, number, proof, volume_stage)[0]:
            _docker_change("volume", "rm", name)
        _require(_removing(label, config, number, proof, "volume") == (False, None))
        if _scope_files(label, config, number, proof, stage=stage):
            return
        audit = _audit_path(label)
        if proof["audit"] and _absent(audit):
            _require(stage in ("audit", "folder"))
        elif proof["audit"]:
            record("remove-audit")
            _require(_audit(label, proof["audit"]["uid"]) == proof["audit"])
            with _directory(audit, proof["audit"]["uid"]) as directory:
                for entry in os.listdir(directory):
                    os.unlink(entry, dir_fd=directory)
            audit.rmdir()
        _require(_absent(audit))
        if not proof["folder"]:
            return
        folder = _STORAGE / name
        _require(recovery._file_id(folder.lstat()) == proof["folder"])
        # Only the owned, private root can be retired. Refuse nested mounts
        # and hard links even inside an owned directory.
        for path in folder.rglob("*"):
            info = path.lstat()
            _require(not path.is_mount() and (stat.S_ISDIR(info.st_mode)
                     or stat.S_ISREG(info.st_mode) and info.st_nlink == 1))
        import shutil
        _require(shutil.rmtree.avoids_symlink_attacks)
        record("remove-folder")
        _require(recovery._file_id(folder.lstat()) == proof["folder"])
        shutil.rmtree(folder)
        _scope_absent(label)


class Machine:
    def __init__(self, binding, selection):
        self.binding, self.selection = binding, selection
        self.config = _host_config(binding)
        self.number = 1
        self.scopes = {}
        self.schedulers = {}
        self.shared = None
        self.caller = None

    def preflight(self):
        with _directory(_STORAGE, recovery._OWNER) as directory:
            _require(not os.listdir(directory))
        for path in [recovery._CUSTODY, enrollment._BOOT, _LINUX / "works-registry-browser", *(
                _LINUX / ("works-registry-" + role) for role in ("server", "gateway"))]:
            _require(not os.path.lexists(path))
        _require(not _dns(self.config, self.binding["runId"], "inspect"))
        _trust(self.config, _time(self.binding["expires"]))
        if not self.binding.get("components"):
            import peers
            peers.verify_supervisor(self.binding, self.config)
        return _inspect_machine(self.config, self.binding)

    def verify(self):
        with recovery.locked() as journal:
            _require(journal.data["binding"] == self.binding)
            journal.verify(self.number)

    def select(self, number, resource):
        self.number = number
        self.resource = resource
        self.verify()
        _trust(self.config, _time(self.binding["expires"]))
        _verify_names(self.config)
        self.secret = secrets.token_urlsafe(48)
        self.interactive = secrets.token_urlsafe(32)
        self.client = str(uuid4())

    def allocate(self, label):
        import providers
        kind = label["kind"]
        with providers.creating(label, self.binding) as (commit, gate, progress):
            gate()
            nonce = label["allocation"]
            identity, proof = nonce, {}
            if kind == "shared":
                _lease(self.config, self.binding, "reserve", label)
                self.shared = label
            elif kind == "dns":
                _dns(self.config, nonce, "create")
            elif kind == "trust":
                _trust(self.config, _time(self.binding["expires"]))
                _verify_names(self.config)
                gate()
                proof["browser"] = _browser(self.config, label, "create", gate=gate, progress=progress)
            elif kind == "private":
                proof["mount"] = _tmpfs(enrollment._BOOT, recovery._OWNER, nonce, gate, progress)
                proof["roles"] = _roles(self.config, self.binding, label, gate, progress)
            elif kind == "custody":
                proof["mount"] = _tmpfs(recovery._CUSTODY, self.config["serverUid"], nonce, gate, progress)
                identity = proof["mount"]["root"]
                with _directory(recovery._CUSTODY, identity["uid"]) as directory:
                    gate()
                    fd = os.open(".", os.O_TMPFILE | os.O_RDWR, 0o600, dir_fd=directory)
                    os.close(fd)
            elif kind == "scope":
                identity = label["scope"]
                proof = _scope(label, self.config, self.number, gate, progress,
                               components=self.binding.get("components", False))
                self.scopes[self.number] = (label, proof)
            elif kind in recovery._SECRETS:
                value = self.bootstrap(label, gate)
                gate()
                path = enrollment._BOOT / recovery._secret_names(self.number - 1)[kind]
                progress("secret", {"digest": _digest(value)})
                _write(path, value)
                identity = recovery._secret(self.number - 1, kind)
            else:
                _require(not self.binding.get("components") and kind in ("container", "realm", "client", *recovery._PROCESSES))
                arguments = self._aspire(kind)
                if kind == "container":
                    _scope_check(*self._scope_args(self.number), empty=True)
                gate()
                identity = facility("aspire", "prepare-" + kind, label=label, selection=arguments)
                if kind == "container":
                    root = _STORAGE / _redis_label(label)
                    self.composed = _sdk_views(root, self.config, self.number)
                    self.container = label, identity
                    proof["catalog"] = _digest(_canonical(self.composed))
                if kind == "gateway":
                    # The gateway waits for the healthy control plane. Pin it
                    # before Works, Operations and the late Admin callback.
                    _require(set(identity) == {"process", "scheduler"})
                    self.schedulers[self.number] = identity["scheduler"]
                    identity = identity["process"]
                    self._scheduler(self.number)
                    proof["scheduler"] = self.schedulers[self.number]
                if kind == "writer":
                    container, token = self.container
                    _require(container["resource"] == label["resource"] and container["scope"] == label["scope"])
                    root = _STORAGE / _redis_label(label)
                    views = _sdk_views(root, self.config, self.number, composed=self.composed)
                    progress("catalog", {"container": token, "writer": identity, "views": _digest(_canonical(views))})
                    gate()
                    peers = facility("aspire", "map-catalog", label=label, writer=identity, container=container,
                                     identity=token, views=views)
                    _require(set(peers) == set(views)
                             and all(set(peer) == {"process", "namespace"} for peer in peers.values())
                             and peers["works"]["process"] == identity)
                    proof["receivers"] = peers
                    self.catalog = container, token, views, peers
                if kind == "client":
                    _require(identity == self.client)
                if kind == "realm":
                    _require(identity == self.resource.RealmInstance)
                    progress("realm", {"identity": identity})
                    proof["administration"] = self._administration(label, gate)
            commit(identity, proof)
            if kind == "interactive":
                self.credential_label = label
            if kind == "server":
                self.server_label = label

    def _aspire(self, kind):
        label, proof = self.scopes[self.number]
        # Only the protected AppHost materializes the placeholder. No UI
        # credential crosses the gateway, server or Works process boundary.
        private = {}
        if self.caller is not None:
            private["standalone"] = self.caller.launch
        if kind == "container":
            temp = str(_STORAGE / _redis_label(label) / "sdk-temp")
            private["appHostEnvironment"] = {name: temp for name in ("TMPDIR", "TMP", "TEMP")}
            private["composition"] = composition_selection(
                self.config, self.selection, label, proof, self.number, self.client, self.secret)
        return private | {"issuer": _ISSUER, "environment": "Development", "tenant": decisions._PROPOSAL["tenant"],
                "redirect": decisions._PROPOSAL["redirectUri"], "images": self.config["images"],
                "depth": 32, "quota": 1, "writers": 1, "profile": str(_STORAGE / _redis_label(label) / "profile.json"),
                "profileDigest": proof["profile"]["profile"], "redis": self.config["inventory"]["redis"][self.number - 1],
                "gatewayUid": proof["audit"]["uid"], "delegationDirectory": str(_audit_path(label)),
                "gateway": self.config["addresses"][_NAMES[1]], "ui": self.config["addresses"][_NAMES[0]],
                "lease": self.shared["allocation"], "capture": False, "proxy": False, "client": self.client,
                "resource": asdict(self.resource), _SPI: _PREFIX}

    def _administration(self, label, gate):
        run = decisions.read_run(self.resource.RunId)
        _require(run and _digest(run.serialize()) == self.binding["run"])
        refs = {"operator": self.selection["operatorRef"], "observer": self.binding["observerRef"],
                "recovery": self.binding["recoveryAuthorityRef"]}
        _require(len(set(refs.values())) == 3 and self.selection["ordinarySubjectRef"] not in refs.values())
        policy = {
            "issuer": _ISSUER, "realm": self.resource.RealmInstance, "version": "26.6.4",
            "adminEventsEnabled": True, "adminEventsDetailsEnabled": True, "eventsEnabled": True,
            "grant": "authorization-code-s256", "serviceAccountsEnabled": False, "directAccessGrantsEnabled": False,
            "audience": "realm-management", "scope": "disposable-realm-only",
            "accounts": {role: {"reference": refs[role], "clientId": "works-registry-" + role,
                                "roles": sorted(roles)} for role, roles in keycloak_admin.ADMIN_ROLES.items()},
        }
        # The independent facility can only create these clients and human
        # bindings inside the labelled realm. It supplies no master credential.
        gate()
        accounts = facility("realm", "bootstrap-administration", label=label, policy=policy)
        _require(set(accounts) == set(refs) and all(set(pair) == {"principal", "client"} for pair in accounts.values()))
        ids = {_uuid(value) for pair in accounts.values() for value in pair.values()}
        _require(len(ids) == 6 and ids.isdisjoint({self.client, run.Subject, self.selection["ordinarySubjectRef"],
                                                 *asdict(self.resource).values()}))
        proof = {"policy": policy, "accounts": accounts}
        _require(_canonical(facility("observer", "inspect-administration", label=label)) == _canonical(proof))
        self.realm_label, self.administration = label, proof
        return proof

    def bootstrap(self, label, gate):
        kind = label["kind"]
        if kind == "admin":
            gate()
            grant = facility("realm", "operator", label=label, realm=self.realm_label, client=self.client,
                             operator=self.selection["operatorRef"], issuer=_ISSUER)
            _require(grant["issuer"] == _ISSUER and grant["realm"] == self.resource.RealmInstance
                     and grant["client"] == self.client and grant["scope"] == "disposable-realm-only"
                     and grant["principal"] == self.administration["accounts"]["operator"]["principal"])
            self.grant = grant
            return grant["token"].encode("ascii")
        if kind == "interactive":
            return self.interactive.encode("ascii")
        return enrollment.handoff(self.binding, self.selection, self.resource, self.number,
                                  self.secret, self.interactive, self.grant)

    def discovery(self, number):
        _trust(self.config, _time(self.binding["expires"]))
        run, entry, secret, maximum = enrollment._current(self.binding["runId"], number)
        _require(run.Issuer == _ISSUER and secret == self.secret)
        # KeycloakAdmin checks all discovery endpoints, the active key and
        # admin capability against the independent handoff before use.
        with recovery.locked() as journal:
            journal.verify(number)
            admin = enrollment._admin(journal, entry)
            admin.administration(self.administration["accounts"])
            admin.policy(secret, maximum, preparing=True)
            journal.current()

    def _scope_args(self, number):
        label, proof = self.scopes[number]
        return label, self.config, number, proof

    def _scheduler(self, number):
        label, identity = self.container
        scope, config, _, proof = self._scope_args(number)
        _require(label["scope"] == scope["scope"] and label["resource"] == scope["resource"])
        root = _STORAGE / _redis_label(scope)
        observed = facility("observer", "inspect-scheduler", label=label, identity=identity)
        instance = {"container": _hash(observed["container"]), "instance": _uuid(observed["instance"])}
        inventory = _hash(observed["inventory"])
        directories = proof["profile"]["directories"]
        _require(_canonical(observed) == _canonical(instance | {
            "label": label, "identity": identity, "image": config["images"]["scheduler"], "healthy": True,
            "endpoint": ["127.0.0.1", config["controlPorts"][number - 1]["Scheduler"]],
            "mount": {"source": str(root / "scheduler-data"), "target": "/var/lock",
                      "directory": directories[_FOLDERS.index("scheduler-data")], "exclusive": True},
            "data": "/var/lock/dapr/scheduler", "inventory": inventory, "initializedFromEmpty": True,
            "initializationOnly": True, "jobs": 0, "reminders": 0, "allNamespaces": True,
            "discovery": {"path": str(root / "discovery" / "name-resolution.db"),
                          "directory": directories[_FOLDERS.index("discovery")], "isolated": True},
        }))
        _require(instance["container"] not in (identity, proof["redis"])
                 and all(instance[key] != prior[key] for n, prior in self.schedulers.items()
                         if n != number for key in instance)
                 and self.schedulers[number] == instance)
        _require(_scheduler_tree(root / "scheduler-data") == inventory)
        return inventory

    def prove_empty(self, number, *, composed=False):
        self.verify()
        label, proof = self.scopes[number]
        scheduler = self._scheduler(number) if composed else None
        _scope_check(label, self.config, number, proof, empty=True, composed=composed, scheduler=scheduler)
        if number == 2:
            first, old = self.scopes[1]
            _scope_check(first, self.config, 1, old, inactive=True)
            _require(old["redis"] != proof["redis"] and first["scope"] != label["scope"]
                     and old["folder"] != proof["folder"] and old["profile"]["ring"] != proof["profile"]["ring"]
                     and all(i not in old["profile"]["directories"] for i in proof["profile"]["directories"]))
        self.verify()

    def probe(self, probes):
        _require(self.binding.get("components") and probes == self.selection["probes"])
        self.prove_empty(1)
        scope, _ = self.scopes[1]
        resource = enrollment.WorksRegistryResource(**scope["resource"])
        for probe in probes:
            with recovery.command(resource, probe, self.binding) as label:
                _require(facility("inventory", "component-probe", label=label, probe=probe, scope=scope) is True)

    def _verify_catalog(self, journal, number):
        label, identity, views, peers = self.catalog
        data = journal.data
        container = recovery._item(data, number - 1, "container")
        _require(recovery._label(data, number - 1, "container", container) == label
                 and container["identity"] == identity)
        # Do not supply expected paths, hashes or credentials to the observer.
        # It opens the actual projected inputs and probes coordination using
        # each suspended process's effective credentials and mount namespace.
        observed = facility("observer", "inspect-catalog", label=label, identity=identity)
        _require(set(observed) == set(views))
        processes = set()
        namespaces = set()
        for name, view in views.items():
            peer = observed[name]
            process = peers[name]["process"]
            recovery._validate_id(data, number - 1, "gateway", process)
            pid = process["pid"]
            _require(_canonical(peer) == _canonical(view | {
                "process": process, "namespace": _uuid(peers[name]["namespace"]), "coordinationWritable": True,
                "otherInputs": []}))
            _require(pid not in processes and peer["namespace"] not in namespaces
                     and recovery._process(pid) == process
                     and _command("ps", "-o", "euid=", "-p", str(pid)).strip() == str(view["uid"]).encode()
                     and recovery._process(pid) == process)
            processes.add(pid)
            namespaces.add(peer["namespace"])
            if name in ("eventstore", "works"):
                kind = "gateway" if name == "eventstore" else "writer"
                _require(recovery._item(data, number - 1, kind)["identity"] == process)
        _require(_sdk_views(_STORAGE / _redis_label(label), self.config, number, composed=self.composed) == views)

    def _active_deadline(self, number):
        with recovery.locked() as journal, enrollment._inventory() as (_, entries):
            state = enrollment._active(entries, self.resource)
            entry = state["intent"]
            _require(entry["number"] == number and journal.data["binding"] == self.binding)
            journal.check_receipt(state)
            return time.monotonic() + (entry["since"] + 30 - enrollment._clock())

    def handover(self, number, first_read):
        self.prove_empty(number, composed=True)
        _verify_names(self.config)
        _trust(self.config, _time(self.binding["expires"]))
        deadline = self._active_deadline(number)
        with decisions._budget(deadline):
            with recovery.command(self.resource, "deliver-interactive", self.binding,
                                  check_catalog=self._verify_catalog) as label:
                _require(facility("realm", "deliver-interactive", label=label, interactive=self.credential_label,
                                  resource=asdict(self.resource), subjectRef=self.selection["ordinarySubjectRef"],
                                  password=self.interactive) is True)
            self.prove_empty(number, composed=True)
            with recovery.command(self.resource, "handover", self.binding, check_catalog=self._verify_catalog) as label:
                _require(facility("aspire", "handover", label=label, resource=asdict(self.resource), start=number,
                                  server=self.server_label, serverAction="PrepareAsync" if number == 1 else (
                                      "RestartAsync" if self.caller is not None else "PrepareNextAsync"),
                                  lease=self.shared["allocation"]) is True)
                first_read(self.resource, number, deadline)


def composition_selection(config, selection, label, proof, number, client, secret):
    images = config["images"]
    return {
        "Scope": label["scope"], "Realm": label["resource"]["RealmInstance"], "Client": _uuid(client),
        "Profile": str(_STORAGE / _redis_label(label) / "profile.json"),
        "ProfileDigest": proof["profile"]["profile"], "Redis": config["inventory"]["redis"][number - 1],
        "Gateway": config["addresses"][_NAMES[1]], "Secret": secret, "Lifetime": selection["maximumAccessSeconds"],
        "RuntimeDigest": config["inventory"]["runtime"],
        "ControlPorts": config["controlPorts"][number - 1],
        **{name.title() + "Digest": images[name].split("@sha256:")[1]
           for name in ("keycloak", "sentry", "placement", "scheduler")},
    }


_NSS_FILES = ("cert9.db", "key4.db", "pkcs11.txt")


def _browser_files(config, folder):
    uid = os.stat(folder, follow_symlinks=False).st_uid
    _require(uid in (recovery._OWNER, config["browserUid"]) and not folder.is_mount())
    with _directory(folder, uid) as directory:
        names = set(os.listdir(directory))
        _require(not names or names == set(_NSS_FILES))
        result = {"directory": recovery._file_id(os.fstat(directory)), "uid": uid, "files": {}}
        for name in names:
            info = os.stat(name, dir_fd=directory, follow_symlinks=False)
            _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size > 0
                     and info.st_uid in (recovery._OWNER, config["browserUid"])
                     and stat.S_IMODE(info.st_mode) == 0o600)
            result["files"][name] = recovery._file_id(info) | {"uid": info.st_uid}
        return result


def _browser_trust(config, label, database):
    from cryptography import x509
    import peers

    nickname = "registry-" + _uuid(label["allocation"])
    lines = _command("certutil", "-L", "-d", database).decode().splitlines()
    entries = [line.split() for line in lines if line.strip() and line.split() not in (
        ["Certificate", "Nickname", "Trust", "Attributes"], ["SSL,S/MIME,JAR/XPI"])]
    if not entries:
        return None
    _require(entries == [[nickname, "C,,"]])
    raw = _command("certutil", "-L", "-d", database, "-n", nickname, "-a")
    cert = x509.load_pem_x509_certificate(raw)
    ca = _private("ca.pem")
    _require(cert == x509.load_pem_x509_certificate(ca) and peers._spki(cert) == _hash(config["ca"]))
    return _digest(ca)


def _partial_browser(config, label, progress):
    folder = _LINUX / "works-registry-browser"
    if not os.path.lexists(folder):
        _require(not progress)
        return None
    actual = _browser_files(config, folder)
    _require(progress.get("directory") == actual["directory"])
    if not actual["files"]:
        _require(set(progress) <= {"directory", "initialize"} and actual["uid"] == recovery._OWNER)
        return actual | {"trust": None}
    # The database identities precede import and all transfers. Never open
    # an unconfirmed database with certutil, even after the label is drained.
    original = progress["database"]
    _require(progress.get("initialize") == actual["directory"] and set(original) == set(_NSS_FILES))
    for name in _NSS_FILES:
        uid = actual["files"][name]["uid"]
        _require(original[name]["uid"] == recovery._OWNER and original[name] | {"uid": uid} == actual["files"][name])
        if uid != recovery._OWNER:
            _require(progress.get("transfer-" + name) == original[name] and "installed" in progress)
    if actual["uid"] != recovery._OWNER:
        _require(progress.get("transfer-directory") == actual["directory"] and
                 all(item["uid"] == actual["uid"] for item in actual["files"].values()))
    trust = _browser_trust(config, label, "sql:" + str(folder))
    if trust:
        _require(progress.get("import") == {"digest": trust})
    if "installed" in progress:
        _require(trust and progress["installed"] == {"digest": trust})
    return actual | {"trust": trust}


def _browser(config, label, action, expected=None, *, gate=None, progress=None):
    # A disposable NSS database in the browser's own profile. Never modify
    # machine roots, an existing certificate or an unrelated user's profile.
    folder = _LINUX / "works-registry-browser"
    nickname = "registry-" + _uuid(label["allocation"])
    database = "sql:" + str(folder)
    if action == "create":
        gate()
        folder.mkdir(mode=0o700)
        root = _browser_files(config, folder)
        _require(not root["files"] and root["uid"] == recovery._OWNER)
        progress("directory", root["directory"])
        gate()
        progress("initialize", root["directory"])
        try:
            _command("certutil", "-N", "-d", database, "--empty-password")
        finally:
            # Preserve the created identities even on a lost command reply.
            created = _browser_files(config, folder)
            _require(created["directory"] == root["directory"] and created["uid"] == recovery._OWNER)
            if created["files"]:
                _require(all(item["uid"] == recovery._OWNER for item in created["files"].values()))
                progress("database", created["files"])
        _require(created["files"] and _browser_trust(config, label, database) is None)
        ca = _private("ca.pem")
        gate()
        progress("import", {"digest": _digest(ca)})
        _command("certutil", "-A", "-d", database, "-n", nickname, "-t", "C,,", data=ca)
        _require(_browser_files(config, folder) == created and _browser_trust(config, label, database) == _digest(ca))
        progress("installed", {"digest": _digest(ca)})
        for name in _NSS_FILES:
            gate()
            _require(_browser_files(config, folder) == created)
            progress("transfer-" + name, created["files"][name])
            os.chown(folder / name, config["browserUid"], -1, follow_symlinks=False)
            created["files"][name]["uid"] = config["browserUid"]
        gate()
        _require(_browser_files(config, folder) == created)
        progress("transfer-directory", root["directory"])
        os.chown(folder, config["browserUid"], -1, follow_symlinks=False)
        expected = created | {"uid": config["browserUid"], "trust": _digest(ca)}
    actual = _browser_files(config, folder)
    _require(actual == {key: expected[key] for key in actual})
    trust = _browser_trust(config, label, database) if actual["files"] else None
    _require(expected == actual | {"trust": trust} and _browser_files(config, folder) == actual)
    if action == "retire":
        if trust:
            _command("certutil", "-D", "-d", database, "-n", nickname)
            _require(_browser_trust(config, label, database) is None)
        _require(_browser_files(config, folder) == actual)
        with _directory(folder, actual["uid"]) as directory:
            for name in actual["files"]:
                os.unlink(name, dir_fd=directory)
        folder.rmdir()
    return expected
