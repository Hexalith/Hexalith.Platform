"""Offline exercises. No VM, real credentials, OS changes, listeners or live components."""
import base64
import copy
import json
import os
import secrets
import shutil
import socket
import ssl
import sys
import tempfile
import unittest
from contextlib import contextmanager, ExitStack
from dataclasses import asdict
from datetime import datetime, UTC, timedelta
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import yaml
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

import decision_fixtures as signed
import enrollment
import keycloak_admin as kc
import linux_host as host
import operator_service as decisions
import peers
import prepare
import providers
import recovery
from decision_fixtures import RUN, uid, write
from enrollment_fixtures import simulation
from operator_service import _canonical, _digest, _parse, _require
from test_peers import _frame, _request


def _infrastructure(sample, host_digest):
    paths = tuple(sample.base / key for key in ("infra-config", "infra-current", "infra-history"))
    for path in paths:
        path.mkdir(mode=0o700)
    selection = {name: sample.selection[name] for name in (
        "schemaVersion", "runId", "scopeRefs", "cleanupDeadlineUtc", "revocationRef", "observerRef",
        "recoveryAuthorityRef", "cleanupOwnerRef", "inventoryRef", "cancellationRef")}
    selection.update(hostRef=uid(913), hostDigest=host_digest, evidence={"source": sample.selection["evidence"]["source"]},
                     operations=[*decisions._COMPONENTS, "probe", "teardown"],
                     probes=["empty-redis", "isolated-discovery", "isolated-scheduler"])
    purpose = "infrastructure"
    pin = sample.trust["principals"]["execute"] | {"role": "infrastructure-owner"}
    trust = {"namespace": signed.NAMESPACE, "principals": {purpose: pin}}
    write(paths[0] / "trust.json", trust)
    write(paths[0] / "selection.json", selection)
    write(paths[1] / "evidence.json", selection["evidence"])
    card = decisions._component_request(selection, purpose, {}) | {
        "decisionId": uid(933), "decisionRef": uid(934), "approverRef": pin["approverRef"],
        "disposition": "APPROVED", "decidedAtUtc": "2031-01-02T11:50:00Z",
        "validFromUtc": "2031-01-02T11:55:00Z", "expiresAtUtc": "2031-01-02T12:55:00Z",
    }
    raw = _canonical(card)
    signature = signed._ssh("-Y", "sign", "-f", str(sample.keys["execute"]), "-n",
                            signed.NAMESPACE + purpose, "-", data=raw)
    write(paths[1] / "infrastructure.json", raw)
    write(paths[1] / "infrastructure.json.sig", signature)
    common = {"runId": RUN, "generation": 1, "revocationRef": selection["revocationRef"]}
    index = common | {"disposition": "ACTIVE", "decisions": {
        purpose: {"decisionId": card["decisionId"], "digest": _digest(raw)}}}
    revocations = common | {"revoked": []}
    write(paths[1] / "current.json", index)
    write(paths[1] / "revocations.json", revocations)
    write(paths[2] / "1.json", {"index": index, "revocations": revocations})
    return paths


def _certificates(folder):
    import ipaddress
    keys, pins = {}, {}
    now = datetime.now(UTC)
    for name in ("ca", "server", "operator", "gateway", "recovery", "ui", "https", "browser"):
        key = ec.generate_private_key(ec.SECP256R1())
        subject = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, name)])
        builder = (x509.CertificateBuilder().subject_name(subject).public_key(key.public_key())
                   .serial_number(x509.random_serial_number()).not_valid_before(now - timedelta(minutes=5))
                   .not_valid_after(max(now, signed.NOW) + timedelta(days=1))
                   .issuer_name(subject if name == "ca" else ca.subject)
                   .add_extension(x509.BasicConstraints(ca=name == "ca", path_length=None), True))
        if name != "ca":
            san = x509.DNSName(host._NAMES[int(name == "https")]) if name in ("ui", "https") else (
                x509.IPAddress(ipaddress.ip_address("127.0.0.1")))
            builder = (builder.add_extension(x509.SubjectAlternativeName([san]), False)
                       .add_extension(x509.ExtendedKeyUsage([x509.ExtendedKeyUsageOID.SERVER_AUTH,
                                                           x509.ExtendedKeyUsageOID.CLIENT_AUTH]), False))
        leaf = builder.sign(key if name == "ca" else issuer, hashes.SHA256())
        if name == "ca":
            ca, issuer = leaf, key
        write(folder / (name + ".pem"), leaf.public_bytes(serialization.Encoding.PEM))
        pins[name] = peers._spki(leaf)
        keys[name] = base64.b64encode(key.private_bytes(serialization.Encoding.PEM,
                                                        serialization.PrivateFormat.PKCS8,
                                                        serialization.NoEncryption())).decode()
    return keys, pins


class Vm:
    """The adapter boundary is the Linux commands and the external, protected service replies."""
    def __init__(self, base, first, second):
        self.base = base
        self.first, self.second, self.active = first, second, first
        self.administration = {}
        self.views = {}
        self.receivers = {}
        self.schedulers = {}
        self.receiver_uids = {}
        self.bootstrapped = []
        for realm in (first, second):
            del realm.records["/clients?clientId=works-registry-operator"]
        self.commands, self.effects, self.volumes, self.containers, self.mounts = [], [], {}, {}, {}
        self.browser_ca = None
        self.held = False
        self.fences = set()
        self.outstanding = set()
        self.submitted = set()
        self.private_keys = {}
        self.server_actions = []
        self.allocated = {}
        self.foreign_mount = False
        self.handover = []
        self.probes = []
        self.original = b"127.0.0.1 localhost\n"
        self.observed = host.observations()
        self.owner = os.geteuid()
        (base / "host").mkdir(mode=0o700)
        self.keys, pins = _certificates(base / "host")
        self.config = {
            "machine": _digest(Path("/etc/machine-id").read_bytes()),
            "source": {k: "5" * 40 for k in ("platform", "Works", "EventStore", "Builds")},
            "images": {name: image + "@sha256:" + _digest(image.encode()) for name, image in {
                "keycloak": "quay.io/keycloak/keycloak:26.6.4", "redis": "redis:7.4",
                "sentry": "daprio/sentry:" + host._catalog()["daprRuntime"],
                "placement": "daprio/dapr:" + host._catalog()["daprRuntime"],
                "scheduler": "daprio/dapr:" + host._catalog()["daprRuntime"]}.items()},
            "inventory": self.observed, "addresses": self.observed["dns"], "ca": pins.pop("ca"), "peers": pins,
            "operatorPort": 19101, "serverPort": 19102, "serverUid": self.owner, "gatewayUid": self.owner + 1,
            "adminUid": self.owner + 3, "operationsUid": self.owner + 4,
            "controlPorts": [dict(zip(host._PORTS, range(start, start + 4))) for start in (19200, 19300)],
            "browserUid": self.owner + 2, "roots": [str(host._ROOT), str(base / "src"), str(base / "build")],
            "evidence": str(base / "evidence"),
        }
        for directory in ("src", "build", "evidence", "vm", "store", "fleets", "pins"):
            (base / directory).mkdir(mode=0o700)
        (base / "vm").chmod(0o711)
        self.supervisor = {"run": RUN, "inventory": first.sample.selection["inventoryRef"],
                           "endpoint": ["127.0.0.1", self.config["operatorPort"]], "held": True, "public": False,
                           "pins": {role: pins[role] for role in ("operator", "recovery")}}
        for role in self.supervisor["pins"]:
            folder = base / "vm" / ("works-registry-" + role)
            folder.mkdir(mode=0o700)
            write(folder / "ca.pem", (base / "host" / "ca.pem").read_bytes())
            write(folder / "peer.pem", (base / "host" / (role + ".pem")).read_bytes())
            write(folder / "peer.key", base64.b64decode(self.keys.pop(role)))
            if role == "recovery":
                write(folder / "trust.json", host._peer_trust({"runId": RUN}, self.config))
        write(base / "host" / "host.json", self.config)
        write(base / "hosts", self.original)
        for role, name in (("observer", "observerRef"), ("recovery", "recoveryAuthorityRef")):
            write(base / "host" / (role + ".json"), {"run": RUN, "inventory": first.sample.selection["inventoryRef"],
                                            "authority": first.sample.selection[name]})
        self.runtime = base / "daprd"
        self.runtime.write_bytes(b"fixture")
        self.runtime.chmod(0o700)
        self.lost = None
        self.drift = None
        self.uid_map = {}

    def docker(self, command):
        if command[0] in ("stop", "rm") or command[:2] == ("volume", "rm"):
            _require(not self.outstanding)
        if command[0] == "image":
            tag = command[-1]
            return (tag.rsplit(":", 1)[0] + "@sha256:" + _digest(tag.encode())).encode()
        if command[:2] == ("volume", "ls") or command[0] == "ps" and not command[-1].startswith("volume="):
            entries = self.containers if command[0] == "ps" else self.volumes
            matches = []
            for key, entry in entries.items():
                owner = entry.get("Config", entry)["Labels"]["registry-owner"]
                if command[-1] in ("label=registry-owner=" + owner, "name=^" + entry["Name"] + "$", "id=" + key):
                    matches.append(key)
            return "\n".join(matches).encode()
        if command[:2] == ("volume", "create"):
            name = command[-1]
            _require(name not in self.volumes)
            folder = self.base / name
            folder.mkdir(mode=0o700)
            self.volumes[name] = {"Name": name, "Driver": "local", "Options": None, "Mountpoint": str(folder),
                                  "Labels": {"registry-owner": command[-2].split("=")[1]}}
            return b""
        if command[:2] == ("volume", "inspect"):
            return _canonical(self.volumes[command[-1]])
        if command[0] == "create":
            name = command[command.index("--name") + 1]
            token = _digest(name.encode())
            port = command[command.index("--publish") + 1].split(":")[1]
            self.containers[token] = {
                "Id": token, "Name": "/" + name,
                "Config": {"Image": command[-1], "Labels": self.volumes[name]["Labels"]},
                "HostConfig": {"PortBindings": {"6379/tcp": [{"HostIp": "127.0.0.1", "HostPort": port}]}},
                "Mounts": [{"Type": "volume", "Name": name, "Source": self.volumes[name]["Mountpoint"],
                            "Destination": "/data", "RW": True}],
                "State": {"Running": False},
            }
            return token.encode()
        if command[0] == "inspect":
            return _canonical(self.containers[command[-1]])
        if command[0] == "ps" and command[-1].startswith("volume="):
            members = [key for key, value in self.containers.items()
                       if "volume=" + value["Mounts"][0]["Name"] == command[-1]]
            if self.foreign_mount:
                members.append("foreign")
            return "\n".join(members).encode()
        if command[0] == "exec":
            return b"0" if command[-1] == "DBSIZE" else b"# Keyspace"
        if command[0] == "stop":
            self.containers[command[-1]]["State"]["Running"] = False
        elif command[0] == "rm":
            del self.containers[command[-1]]
        elif command[:2] == ("volume", "rm"):
            del self.volumes[command[-1]]
        else:
            _require(command[0] == "ps")
        return b""

    def command(self, *args, data=None, timeout=None):
        self.commands.append(args[0])
        if args[0] == "git":
            return b"" if "status" in args else b"5" * 40
        if args[0] == "getent":
            return self.observed["dns"][args[-1]].encode()
        if args[0] == "docker":
            return self.docker(args[1:])
        if args[0] == "ps":
            _require(int(args[-1]) in self.active.host.processes)
            return str(self.receiver_uids[int(args[-1])]).encode()
        if args[0] == "mount":
            self.mounts[args[-1]] = args[-2]
        elif args[0] == "umount":
            del self.mounts[args[-1]]
        elif args[0] == "findmnt":
            return ((args[3] + " " + self.mounts[args[3]] + " tmpfs nodev,nosuid,noexec").encode()
                    if args[3] in self.mounts else b"/ root ext4 rw")
        elif args[0] == "certutil":
            folder = Path(args[args.index("-d") + 1].removeprefix("sql:"))
            if args[1] == "-N":
                for name in ("cert9.db", "key4.db", "pkcs11.txt"):
                    write(folder / name, b"inert")
            elif args[1] == "-A":
                self.nickname = args[args.index("-n") + 1]
                self.browser_ca = data
            elif args[1] == "-D":
                self.browser_ca = None
            elif args[1] == "-L":
                if "-a" not in args and self.browser_ca:
                    return (self.nickname + "    C,,").encode()
                return self.browser_ca or b""
        else:
            catalog = host._catalog()
            return {"dotnet": b"11.0.100", "aspire": ("Aspire CLI version: " + host._toolchain().catalog_version(
                        Path(catalog["catalog"]), "HexalithAspireAppHostSdkVersion") + "+fixture.8").encode(),
                    str(self.runtime): catalog["daprRuntime"].encode(),
                    "dapr": ("CLI version: " + catalog["daprCli"]).encode(),
                    "timedatectl": b"yes"}[args[0]]
        return b""

    def prepare_owner(self, temp, extra):
        project = host._ROOT / "references/Hexalith.Works/src/Hexalith.Works/Hexalith.Works.csproj"
        project.parent.mkdir(parents=True, exist_ok=True)
        write(project, b"<Project/>")
        target = self.base / "build" / "Hexalith.Works.dll"
        write(target, b"compiled works")
        directory = temp / "hexalith-selected-owner-fixture"
        directory.mkdir(mode=0o700)
        self.metadata = directory / "metadata"
        self.metadata.mkdir(mode=0o700)
        self.assembly = self.metadata / target.name
        files = {target.name: target.read_bytes(), "Hexalith.Works.Server.dll": b"server",
                 "Hexalith.Works.Contracts.dll": b"contracts", "Hexalith.Works.deps.json": b"deps",
                 "Hexalith.Works.runtimeconfig.json": b"runtime", **extra}
        self.dependencies = set(files)
        probe = "Hexalith.EventStore.RuntimeIdentityProbe.dll"
        for name, value in (files | {probe: b"probe"}).items():
            path = self.metadata / name
            write(path, value)
            path.chmod(0o400)
        self.preparation = directory / "preparation.json"
        write(self.preparation, {
            "project": "works", "projectPath": str(project), "projectSha256": _digest(project.read_bytes()),
            "targetPath": str(target), "targetSha256": _digest(target.read_bytes()), "metadataPath": str(self.assembly),
            "assembly": "Hexalith.Works, Version=1.0.0.0",
            "dependencies": [{"name": name, "sha256": _digest(raw)} for name, raw in files.items()],
            "managedRuntime": {"protocol": "EventStoreSelectedOwnerManagedRuntimeV1",
                               "depsSha256": _digest(b"deps"), "runtimeConfigSha256": _digest(b"runtime"),
                               "probeSha256": _digest(b"probe")}})
        write(directory / "build.stdout.log", b"private diagnostics")

    def compose_sdk(self, selection):
        root = Path(selection["profile"]).parent
        temp = root / "sdk-temp"
        _require(selection["appHostEnvironment"] == {key: str(temp) for key in ("TMPDIR", "TMP", "TEMP")})
        _require(not list(temp.iterdir()))
        self.prepare_owner(temp, getattr(self, "extra_assemblies", {}))
        sdk = temp / "hexalith-route-catalog-fixture"
        sdk.mkdir(mode=0o700)
        name = "routing-works-owner"
        authority = temp / "aspire-dapr.fixture" / name
        authority.mkdir(mode=0o700, parents=True)
        component = authority / (name + ".yaml")
        rendered = {"kind": "Component", "metadata": {"name": name, "labels": {
            "hexalith.io/component-role": "eventstore-routing-authority-v1"}}, "scopes": sorted(host._RECEIVERS),
            "spec": {"type": "state.redis", "metadata": [{"name": "redisHost", "value": selection["redis"]},
                      {"name": "redisPassword", "value": ""}, {"name": "keyPrefix", "value": "name"}]}}
        write(component, rendered)
        write(sdk / "authority.component.json", rendered)
        for item in ("authority.backend.json", "authority.dependencies.json"):
            write(sdk / item, {})
        catalog = _canonical({"profile": "Development", "generation": 1, "content": "a" * 32768})
        receipt = {"instanceId": uuid4().hex, "rootDigest": _digest(catalog), "bindingVersion": 2}
        write(sdk / "catalog.json", catalog)
        write(sdk / "receipt.json", receipt)
        self.catalog = sdk / "catalog.json"
        owners = sdk / "eventstore-admin.actor-state-owners.json"
        profile = _parse(Path(selection["profile"]).read_bytes())["Catalog"]
        self.route_catalog = {"StateStore": profile["AuthorityComponentName"], "StateKey": profile["AuthorityStateKey"]}
        self.outputs = {}
        for receiver in ("eventstore", "works", "eventstore-admin", "eventstore-operations"):
            acl = sdk / (receiver + ".configuration.json")
            suffix = "" if receiver == "eventstore" else "." + receiver
            config = yaml.safe_load((host._ROOT / "DaprComponents" / f"accesscontrol{suffix}.yaml").read_bytes())
            config["spec"]["mtls"]["sentryAddress"] = "127.0.0.1:" + str(self.composition["ControlPorts"]["Sentry"])
            # YamlDotNet infers unquoted enabled as bool and retains quoted disableWAL as a string.
            config["spec"]["nameResolution"] = {"component": "sqlite", "version": "v1", "configuration": {
                "connectionString": str(root / "discovery/name-resolution.db"), "disableWAL": "true",
                "busyTimeout": "5s", "timeout": "2s"}}
            write(acl, config)
            grants = [{"CallerAppId": policy["appId"], "Method": grant["name"], "HttpMethods": grant["httpVerb"]}
                      for policy in config["spec"]["accessControl"]["policies"] for grant in policy["operations"]]
            paths = [sdk / "catalog.json", sdk / "receipt.json", acl, component]
            bootstrap = {"Directory": str(sdk), "HostId": receiver, "CatalogPath": str(self.catalog),
                         "ComponentPath": str(component), "AccessControlPath": str(acl),
                         "AppId": receiver, "AttemptId": receipt["instanceId"], "CoordinatorHostId": "eventstore",
                         "RequiredHostIds": sorted(host._RECEIVERS), "SelectedAppIds": sorted(host._RECEIVERS),
                         "BindingVersion": "2",
                         "DeclaredInvocations": json.dumps(grants, separators=(",", ":")),
                         "AuthorityRole": "eventstore-routing-authority-v1",
                         "RootDigest": receipt["rootDigest"], "InstanceId": receipt["instanceId"]}
            if receiver in ("eventstore", "eventstore-admin"):
                bootstrap["ReceiverProfile"] = "eventstore-sdk-technical-http-composite-v1"
            if receiver == "eventstore-operations":
                bootstrap["Role"] = "operations-receiver"
            if receiver == "eventstore":
                bootstrap.update(OwnerAssemblies=[str(self.assembly)], AdapterAssemblies=[str(self.assembly)])
            if receiver == "eventstore-admin":
                paths.append(owners)
                bootstrap["ActorStateOwnersPath"] = str(owners)
                bootstrap["Role"] = "admin-receiver"
            self.outputs[receiver] = (paths, bootstrap)

    def initialize_scheduler(self, selection):
        root = Path(selection["profile"]).parent
        data = root / "scheduler-data"
        _require(not list(data.iterdir()))
        entries = {}
        # The gateway waits for Scheduler health, and Admin also waits for
        # Operations and its owner's Dapr CLI before publishing the receipt.
        for name in ("dapr", "dapr/scheduler", "dapr/scheduler/member", "dapr/scheduler/member/snap",
                     "dapr/scheduler/member/wal", "dapr/scheduler/member/snap/db",
                     "dapr/scheduler/member/wal/0000000000000000-0000000000000000.wal"):
            path = data / name
            if name.endswith(("/db", ".wal")):
                write(path, b"fresh etcd initialization")
            else:
                path.mkdir(mode=0o700)
            entries[name] = recovery._file_id(path.stat())
        self.schedulers[self.container] = {
            "identity": self.container, "label": self.container_label, "container": _digest(self.container.encode()),
            "instance": str(uuid4()), "image": selection["images"]["scheduler"], "healthy": True,
            "endpoint": ["127.0.0.1", self.composition["ControlPorts"]["Scheduler"]],
            "data": "/var/lock/dapr/scheduler", "initializedFromEmpty": True, "initializationOnly": True,
            "mount": {"directory": recovery._file_id(data.stat()), "target": "/var/lock",
                      "source": str(data), "exclusive": True}, "inventory": _digest(_canonical(entries)),
            "discovery": {"path": str(root / "discovery" / "name-resolution.db"),
                          "directory": recovery._file_id((root / "discovery").stat()), "isolated": True},
            "allNamespaces": True, "jobs": 0, "reminders": 0}

    def prepare_dependents(self):
        _require(set(self.receivers) == {"works", "eventstore"})
        _require(self.schedulers[self.container]["healthy"])
        for receiver in ("eventstore-operations", "eventstore-admin"):
            if receiver == "eventstore-admin":
                port = self.composition["ControlPorts"]["EventStoreDaprHttp"]
                owners = self.catalog.parent / "eventstore-admin.actor-state-owners.json"
                write(owners, [{"AppId": "eventstore", "HttpEndpoint": f"http://localhost:{port}/",
                                "ApiTokenConfigured": True}])
            pid = 930 + len(self.receivers)
            self.active.host.processes[pid] = self.receivers[receiver] = self.active.host.process(pid)
            self.receiver_uids[pid] = self.config[host._RECEIVERS[receiver]]

    def map_catalog(self, label, writer, container, identity, views):
        _require(label["kind"] == "writer" and label["allocation"] not in self.fences
                 and container["kind"] == "container" and container["allocation"] in self.fences
                 and label["resource"] == container["resource"] == asdict(self.active.resource)
                 and writer == self.allocated[label["allocation"]] == self.receivers["works"]
                 and identity == self.allocated[container["allocation"]] and not self.views)
        projected = {}
        for receiver, (paths, bootstrap) in self.outputs.items():
            # The manager cannot expose another receiver's inputs or the private parent.
            files = {str(p): recovery._file_id(p.lstat()) | {"digest": _digest(p.read_bytes())} for p in paths}
            entry = {"bootstrap": bootstrap, "routeCatalog": self.route_catalog, "uid": self.config[host._RECEIVERS[receiver]],
                     "private": True, "readOnly": files, "coordination": recovery._file_id(self.catalog.parent.stat())}
            if receiver == "eventstore":
                dlls = {}
                for name in self.dependencies:
                    if name.endswith(".dll"):
                        path = self.metadata / name
                        dlls[name] = recovery._file_id(path.stat()) | {
                            "digest": _digest(path.read_bytes()), "size": path.stat().st_size}
                entry["assemblies"] = {"path": str(self.metadata), "directory": recovery._file_id(self.metadata.stat()),
                                       "count": len(dlls), "digest": _digest(_canonical(dlls)), "readOnly": True}
            _require(views[receiver] == entry)
            projected[receiver] = entry | {"namespace": str(uuid4()), "coordinationWritable": True, "otherInputs": []}
        self.views[identity] = projected
        return {name: {"process": self.receivers[name], "namespace": view["namespace"]}
                for name, view in projected.items()}

    def bootstrap(self, label, policy):
        realm = self.active
        _require(label["kind"] == "realm" and label["resource"] == asdict(realm.resource)
                 and label["allocation"] not in self.fences and not self.administration)
        _require(policy["realm"] == realm.resource.RealmInstance and policy["issuer"] == host._ISSUER
                 and policy["audience"] == "realm-management" and not policy["serviceAccountsEnabled"]
                 and not policy["directAccessGrantsEnabled"] and policy["grant"] == "authorization-code-s256")
        for key in ("adminEventsEnabled", "adminEventsDetailsEnabled", "eventsEnabled"):
            _require(policy[key] is realm.records[""][key] is True)
        accounts = {}
        management = uid(980 + realm.number)
        records = realm.records
        records["/clients?clientId=realm-management"] = [{"id": management, "clientId": "realm-management"}]
        for i, role in enumerate(("operator", "observer", "recovery")):
            name = "works-registry-" + role
            query = "/clients?clientId=" + name
            _require(query not in records and policy["accounts"][role]["clientId"] == name)
            client = uid(600 + 10 * i + realm.number)
            principal = realm.handoff["principal"] if role == "operator" else uid(960 + i + 10 * realm.number)
            accounts[role] = {"client": client, "principal": principal}
            records[query] = [{"id": client, "clientId": name}]
            records["/clients/" + client] = {
                "id": client, "clientId": name, "enabled": True, "protocol": "openid-connect",
                "publicClient": False, "serviceAccountsEnabled": False, "directAccessGrantsEnabled": False,
                "standardFlowEnabled": True, "implicitFlowEnabled": False, "fullScopeAllowed": False,
                "optionalClientScopes": [], "attributes": records[realm.ui]["attributes"].copy(),
            }
            records["/users/" + principal] = {"id": principal, "username": name, "enabled": True}
            records["/users/" + principal + "/groups"] = []
            roles = [{"containerId": management, "name": item, "clientRole": True}
                     for item in policy["accounts"][role]["roles"]]
            for path in ("/users/" + principal + "/role-mappings", "/clients/" + client + "/scope-mappings"):
                records[path] = {"clientMappings": {"realm-management": {
                    "id": management, "client": "realm-management", "mappings": roles}}}
                records[path + "/clients/" + management + "/composite"] = roles
        self.administration[label["allocation"]] = {"policy": copy.deepcopy(policy), "accounts": accounts}
        self.bootstrapped.append(realm.number)
        return copy.deepcopy(accounts)

    def admit(self, label, kind, reference):
        data = providers._journal()
        index = data["current"] - 1
        nonce = label["allocation"]
        _require(data["phase"] == "open" and label["kind"] == kind and recovery._in_flight(data, index, kind)
                 and providers._index(data, label) == index and self.active.now < label["deadline"]
                 and reference["allocation"] in self.fences and not self.outstanding
                 and nonce not in self.submitted and nonce not in self.fences)
        self.outstanding.add(nonce)
        self.submitted.add(nonce)

    def handover_server(self, label, resource, start, server, serverAction, lease):
        self.admit(label, "handover", server)
        caller = providers._journal().get("caller") is True
        _require(self.held and sum(c["State"]["Running"] for c in self.containers.values()) == 1
                 and resource == label["resource"] == asdict(self.active.resource)
                 and lease in self.fences and server["kind"] == "server"
                 and server["resource"] == asdict(self.first.resource)
                 and start == self.active.number == len(self.server_actions) + 1
                 and serverAction == ("PrepareAsync" if start == 1 else "RestartAsync" if caller else "PrepareNextAsync"))
        expected = ["access"] if caller and start == 2 else []
        process = self.allocated[server["allocation"]]
        _require(providers._journal()["shared"]["server"]["identity"] == process
                 and recovery._process(process["pid"]) == process and os.listdir(recovery._CUSTODY) == expected)

        # Match the protected server's bootstrap, old-realm readback and
        # tokenless current-authority callback. No login or publication.
        context = _peer_client("server")
        def call(operation, key=None):
            reply = _peer_exchange(context, _request(operation, key))
            _require(reply != peers._DENIED)
            return _parse(reply.split(b"\r\n\r\n")[1])["Result"]
        selected = call("select")
        _require(selected["Number"] == start and selected["EnrollmentId"] == resource["EnrollmentId"]
                 and selected["RealmInstance"] == resource["RealmInstance"])
        _require(call("secret", self.active.resource) == {
            "Selection": selected, "Secret": self.active.handoff["secret"]})
        if start == 2:
            original = call("observe", self.first.resource)
            _require(original["Resource"] == asdict(self.first.resource) and original["SessionsRevoked"]
                     and original["GrantsRemoved"] and original["SubjectRemoved"])
        result = call("read", self.active.resource)
        _require(result["Selection"] == selected and result["ActiveDirectSession"] is None
                 and os.listdir(recovery._CUSTODY) == expected)
        self.server_actions.append(serverAction)
        self.handover.append(start)
        return True

    def facility(self, role, action, **kwargs):
        if action in ("release", "revoke", "retire"):
            _require(not self.outstanding)
        if action == "probe":
            return True
        if action == "inspect-supervisor":
            _require(role == "observer" and kwargs == {k: self.supervisor[k] for k in ("run", "inventory")})
            return self.supervisor
        if action == "drain-allocation":
            _require(role == "recovery")
            self.outstanding.discard(kwargs["label"]["allocation"])
            self.fences.add(kwargs["label"]["allocation"])
            return True
        if action == "inspect-fence":
            _require(role == "observer")
            allocation = kwargs["label"]["allocation"]
            return {"allocation": allocation, "drained": allocation in self.fences}
        if role == "inventory":
            if action == "component-probe":
                self.admit(kwargs["label"], kwargs["probe"], kwargs["scope"])
                _require(kwargs["scope"]["kind"] == "scope"
                         and kwargs["scope"]["resource"] == kwargs["label"]["resource"])
                self.probes.append(kwargs["probe"])
                return True
            return self.observed
        if role == "leases":
            if action == "start-redis":
                _require(self.held)
                token = kwargs["container"]
                self.containers[token]["State"]["Running"] = True
                return token
            if action == "reserve":
                _require(not self.held and self.supervisor["endpoint"] not in kwargs["endpoints"])
                self.reserved = kwargs["endpoints"]
                self.allocated[kwargs["label"]["allocation"]] = kwargs["label"]["allocation"]
                self.held = True
            if action == "release":
                self.held = False
            return {"endpoints": kwargs["endpoints"], "allocation": kwargs["label"]["allocation"],
                    "held": self.held, "public": False}
        if role == "pki":
            label, purpose = kwargs["label"], kwargs["purpose"]
            data = providers._journal()
            nonce = label["allocation"]
            _require(action == "deliver-private" and kwargs["run"] == RUN and label["kind"] == "private"
                     and providers._index(data, label) == 0 and recovery._in_flight(data, 0, "private")
                     and data["phase"] == "open" and self.active.now < label["deadline"] and nonce not in self.fences
                     and purpose not in self.private_keys and kwargs["pin"] == self.config["peers"][purpose])
            self.private_keys[purpose] = nonce
            self.outstanding.add(nonce)
            self.submitted.add(nonce)
            return self.keys[purpose]
        if role == "aspire":
            if action == "map-catalog":
                return self.map_catalog(**kwargs)
            if action == "read-apphost":
                return kwargs | {"composition": self.composition}
            if action == "handover":
                return self.handover_server(**kwargs)
            label = kwargs["label"]
            self.active = self.first if label["resource"] == asdict(self.first.resource) else self.second
            selection = kwargs["selection"]
            _require(selection["depth"] == 32 and selection["quota"] == selection["writers"] == 1)
            _require(selection["gatewayUid"] == self.config["gatewayUid"] and
                     Path(selection["delegationDirectory"]) == host._audit_path(label))
            _require(selection["tenant"] == "sdk415-tree-q131-01" and selection["issuer"] == host._ISSUER)
            _require(not selection["capture"] and not selection["proxy"])
            if label["kind"] == "container":
                _require(self.active.handoff["secret"] == selection["composition"]["Secret"])
                _require(self.active.client == selection["composition"]["Client"])
                self.composition = selection["composition"]
                ports = self.composition["ControlPorts"]
                _require(ports == self.config["controlPorts"][self.active.number - 1])
                _require(all(["127.0.0.1", port] in self.reserved for port in ports.values()))
                _require(_parse(providers.authorize_apphost()) == self.composition)
                profile = Path(selection["profile"])
                custody = profile.parent / "catalog-custody"
                write(custody / "owner.lock", b"")
                write(custody / "owner.json", _parse(profile.read_bytes())["Catalog"])
                (profile.parent / "composition" / "work").mkdir(mode=0o700)
                self.compose_sdk(selection)
                _require(host._audit(label, self.config["gatewayUid"], empty=True))
                operator = peers.protected_operator(providers._journal()["binding"], self.config)
                _require(operator.run == RUN and operator._roles[self.config["peers"]["recovery"]] == "recovery")
            else:
                _require("composition" not in selection and "secret" not in selection)
            if label["kind"] in recovery._PROCESSES:
                pid = 801 + len(self.effects)
                process = self.active.host.process(pid)
                self.active.host.processes[pid] = process
                result = process
                if label["kind"] in ("writer", "gateway"):
                    receiver = "works" if label["kind"] == "writer" else "eventstore"
                    self.receivers[receiver] = process
                    self.receiver_uids[pid] = self.config["gatewayUid"]
            else:
                result = {"container": _digest(label["scope"].encode()), "realm": self.active.resource.RealmInstance,
                          "client": self.active.client}[label["kind"]]
            self.allocated[label["allocation"]] = result
            if label["kind"] == "container":
                self.container, self.container_label = result, label
            if label["kind"] == "gateway":
                self.initialize_scheduler(selection)
                return {"process": result,
                        "scheduler": {k: self.schedulers[self.container][k] for k in ("instance", "container")}}
            if label["kind"] == "writer":
                self.prepare_dependents()
            return result
        if role == "realm":
            if action == "bootstrap-administration":
                return self.bootstrap(**kwargs)
            if action == "deliver-interactive":
                self.admit(kwargs["label"], action, kwargs["interactive"])
                _require(kwargs["interactive"]["kind"] == "interactive"
                         and kwargs["interactive"]["resource"] == kwargs["label"]["resource"]
                         == kwargs["resource"] == asdict(self.active.resource))
                return kwargs["password"] == self.active.password
            label, realm = kwargs["label"], kwargs["realm"]
            _require(action == "operator" and label["kind"] == "admin" and label["allocation"] not in self.fences
                     and realm["kind"] == "realm" and realm["allocation"] in self.fences
                     and realm["resource"] == label["resource"] == asdict(self.active.resource)
                     and realm["allocation"] in self.administration)
            with patch("enrollment_fixtures.write"):
                self.active.authorize()
            return {"scope": "disposable-realm-only", "realm": self.active.resource.RealmInstance,
                    "version": "26.6.4", "client": self.active.client, "issuer": host._ISSUER,
                    "readOnly": host._PREFIX, "placeholder": kc.PLACEHOLDER, "token": self.active.token,
                    "principal": self.active.handoff["principal"], "signingKey": self.active.handoff["signingKey"]}
        label = kwargs["label"]
        if action == "inspect-scheduler":
            _require(role == "observer" and label["kind"] == "container"
                     and kwargs["identity"] == self.allocated[label["allocation"]])
            return copy.deepcopy(self.schedulers.get(kwargs["identity"], {}))
        if action == "inspect-catalog":
            _require(role == "observer" and label["kind"] == "container"
                     and kwargs["identity"] == self.allocated[label["allocation"]])
            return {name: copy.deepcopy(view) | {"process": self.receivers[name]}
                    for name, view in self.views.get(kwargs["identity"], {}).items()}
        if action == "inspect-allocation":
            nonce = label["allocation"]
            _require(role == "observer" and nonce in self.fences)
            identity = self.allocated.get(nonce)
            return {"label": label, "identity": identity, "state": "owned" if identity else "unused"}
        if action == "inspect-administration":
            _require(role == "observer")
            return copy.deepcopy(self.administration.get(label["allocation"], {}))
        if action == "realm-only":
            admin = self.administration[label["allocation"]]
            roles = admin["policy"]["accounts"][role]["roles"]
            principal = admin["accounts"][role]["principal"]
            with patch("enrollment_fixtures.write"):
                self.active.authorize(azp="works-registry-" + role, sub=principal,
                                      resource_access={"realm-management": {"roles": sorted(roles)}})
            return {"scope": role, "realm": self.active.resource.RealmInstance,
                    "token": self.active.token, "principal": principal}
        if action == "retire":
            _require(kwargs["identity"] == self.allocated[label["allocation"]])
            if label["kind"] == "container":
                self.views.pop(kwargs["identity"], None)
                self.schedulers.pop(kwargs["identity"], None)
                for receiver in ("eventstore-admin", "eventstore-operations"):
                    if receiver in self.receivers:
                        self.stop(self.receivers[receiver])
                self.receivers.clear()
            if label["kind"] == "realm":
                self.administration.pop(label["allocation"], None)
            self.effects.append(("removed", label["allocation"]))
            return True
        _require(role == "observer" and action == "inspect")
        return kwargs | {"state": "removed" if ("removed", label["allocation"]) in self.effects else "owned"}

    def call(self, binding, action, label, identity=None):
        observer = action in providers._READ
        request = {"action": action, "request": str(uuid4()), "label": label, "identity": identity,
                   "authority": binding["observerRef" if observer else "recoveryAuthorityRef"]}
        result = providers.handle(observer, request)
        if action == "fence":
            kind = label["kind"]
            self.effects.append(("created" if kind in (*recovery._SHARED, *recovery._LOCAL) else "command", kind))
            if self.lost == label["kind"]:
                self.lost = None
                raise TimeoutError()
            if self.drift == label["kind"]:
                self.first.sample.advance("WITHDRAWN")
        return result

    def stop(self, identity):
        _require(not self.outstanding)
        _require(self.active.host.processes.pop(identity["pid"]) == identity)
        self.receiver_uids.pop(identity["pid"], None)


@contextmanager
def machine():
    with simulation(prepared=False) as (first, second, _), ExitStack() as stack:
        sample = first.sample
        base = sample.base
        # Select a disposable catalog record for inert executable bytes. The
        # actual hashing and direct Builds lookup must run unmodified.
        source = base / "platform"
        record = host._catalog()
        catalog = source / "references/Hexalith.Builds/Props/Directory.Packages.props"
        catalog.parent.mkdir(mode=0o700, parents=True)
        catalog.write_bytes(Path(record["catalog"]).read_bytes())
        pin = source / "config/works-proof-toolchains" / (record["daprRuntime"] + ".json")
        pin.parent.mkdir(mode=0o700, parents=True)
        write(pin, {"qualifiedDaprRuntime": record["daprRuntime"], "linuxAmd64DaprdSha256": _digest(b"fixture")})
        (source / "DaprComponents").mkdir(mode=0o700)
        for file in (host._ROOT / "DaprComponents").glob("accesscontrol*.yaml"):
            (source / "DaprComponents" / file.name).write_bytes(file.read_bytes())
        for name in host._COMPONENTS:
            file = Path("DaprComponents") / (name + ".yaml")
            (source / file).write_bytes((host._ROOT / file).read_bytes())
        stack.enter_context(patch.object(host, "_ROOT", source))
        vm = Vm(base, first, second)
        enrollment._BOOT.rmdir()
        sample.selection["hostDigest"] = _digest((base / "host" / "host.json").read_bytes())
        sample.write_inputs()
        sample.approve()
        sample_clock = type("Clock", (datetime,), {"now": staticmethod(lambda zone: signed.NOW)})
        original_fstat, original_stat, original_lstat = os.fstat, os.stat, os.lstat
        for parent in (base / "vm", base, *base.parents):
            vm.uid_map[parent.stat().st_ino] = 0

        def owned(info):
            if info.st_ino not in vm.uid_map:
                return info
            attrs = list(info)
            attrs[4] = vm.uid_map[info.st_ino]
            return os.stat_result(attrs)
        def chown(path, user, group, **kwargs):
            stack.callback(os.close, os.open(path, os.O_PATH))
            vm.uid_map[original_stat(path).st_ino] = user
        def fchown(fd, user, group):
            stack.callback(os.close, os.dup(fd))
            vm.uid_map[original_fstat(fd).st_ino] = user
        first.host.processes[os.getpid()] = first.host.process(os.getpid())
        first.host.processes[os.getppid()] = first.host.process(os.getppid())
        def result(*args, **kwargs):
            return vm.active.connect(*args, **kwargs)
        for target, name, value in (
            (host, "_HOST", base / "host"), (host, "_HOSTS", base / "hosts"), (host, "_STORAGE", base / "fleets"),
            (host, "_LINUX", base / "vm"), (host, "_DAPRD", vm.runtime),
            (providers, "_STORE", base / "store"), (providers, "_PINS", base / "pins"),
            (providers.time, "time", lambda: vm.active.now),
            (enrollment, "_clock", lambda: vm.active.now),
            (recovery, "_now", lambda: vm.active.now),
            (decisions, "_NAMESPACE", signed.NAMESPACE), (decisions, "datetime", sample_clock),
            (decisions, "_INFRA_ROOTS", _infrastructure(sample, sample.selection["hostDigest"])),
            (host, "_command", vm.command), (host, "facility", vm.facility),
            (os, "chown", chown), (os, "fchown", fchown), (os, "fstat", lambda fd: owned(original_fstat(fd))),
            (os, "stat", lambda *a, **k: owned(original_stat(*a, **k))),
            (os, "lstat", lambda *a, **k: owned(original_lstat(*a, **k))),
            (recovery, "_call", vm.call), (recovery, "_stop", vm.stop), (kc, "HTTPConnection", result),
            (prepare, "uuid4", lambda ids=iter((uid(501), uid(511), uid(502), uid(512))): next(ids)),
            (host, "uuid4", lambda ids=iter((first.client, second.client)): next(ids)),
            (secrets, "token_urlsafe", lambda count, values=iter(
                (first.handoff["secret"], first.password, second.handoff["secret"], second.password)): next(values)),
        ):
            stack.enter_context(patch.object(target, name, value))
        yield vm


def _peer_client(role):
    folder = host._LINUX / ("works-registry-" + role)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_verify_locations(cafile=folder / "ca.pem")
    context.load_cert_chain(folder / "peer.pem", folder / "peer.key")
    return context


def _peer_exchange(context, request, *, lose=False):
    """Run the actual inherited-descriptor handler over memory BIOs, without a socket."""
    incoming, outgoing = ssl.MemoryBIO(), ssl.MemoryBIO()
    peer = context.wrap_bio(incoming, outgoing, server_hostname="127.0.0.1")

    class Channel:
        family, type = socket.AF_INET, socket.SOCK_STREAM
        sent = False

        def getsockname(self):
            return "127.0.0.1", 19101

        def getpeername(self):
            return "127.0.0.1", 55011

        def settimeout(self, timeout):
            _require(0 < timeout <= 3)

        def recv(self, maximum):
            try:
                peer.do_handshake()
                _require(not self.sent)
                peer.write(_frame(request))
                self.sent = True
            except ssl.SSLWantReadError:
                pass
            return outgoing.read(maximum)

        def sendall(self, data):
            if self.sent and lose:
                raise BrokenPipeError()
            incoming.write(data)

    with patch.object(socket, "socket") as descriptor, patch.object(sys, "argv", ["works-registry-peer"]):
        descriptor.return_value.__enter__.return_value = Channel()
        _require(peers.serve_inherited() == int(lose))
        descriptor.assert_called_once_with(fileno=0)
    if not lose:
        return peer.read(32768)


class PreparationTests(unittest.TestCase):
    def test_cli_rollback_records_cancellation_under_contention(self):
        with machine() as vm:
            binding, _ = prepare._selection(True)
            recovery.arm(vm.first.resource, vm.second.resource, 700, components=True, expected=binding)
            with recovery.locked() as journal, patch("os.geteuid", return_value=0), patch("builtins.print"):
                self.assertEqual(prepare._main(["--rollback"]), 1)
                self.assertIn("cancelled", os.listdir(journal.directory))
                with self.assertRaises(ValueError):
                    journal.current()
            self.assertEqual(recovery.service(), 0)
            self.assert_closed(vm)

    def test_unused_external_requires_exact_drained_label_and_no_contrary_record(self):
        for fault in ("none", "label", "contrary", "identity"):
            with self.subTest(fault=fault), machine() as vm:
                put = providers._put
                def withdraw(directory, nonce, name, value):
                    put(directory, nonce, name, value)
                    if name == "intent" and value["kind"] == "shared":
                        if fault == "contrary":
                            put(directory, nonce, "step-conflict", {"identity": nonce})
                        vm.first.sample.advance("WITHDRAWN")
                def inspect(role, action, **kwargs):
                    result = vm.facility(role, action, **kwargs)
                    if action == "inspect-allocation":
                        if fault == "label":
                            result["label"] = kwargs["label"] | {"allocation": str(uuid4())}
                        if fault == "identity":
                            result["identity"] = kwargs["label"]["allocation"]
                    return result
                with patch.object(providers, "_put", withdraw), patch.object(host, "facility", inspect), (
                        self.assertRaises(ValueError)):
                    prepare.apply()
                self.assertFalse(vm.held or vm.allocated)
                self.assertTrue(vm.fences)
                if fault == "none":
                    self.assert_closed(vm)
                else:
                    self.assertEqual(providers._journal()["phase"], "quarantine")

    def test_interrupted_nss_uses_original_private_database_and_trust(self):
        for step in ("intent", "directory", "-N", "-A", "transfer-key4.db", "transfer-directory", "owned"):
            with self.subTest(step=step), machine() as vm:
                put = providers._put
                def interrupt(directory, nonce, name, value):
                    if step == name == "owned" and "browser" in value["proof"] and nonce not in vm.fences:
                        raise KeyboardInterrupt()
                    put(directory, nonce, name, value)
                    if step == name == "intent" and value["kind"] == "trust":
                        raise KeyboardInterrupt()
                    if name == "step-" + step:
                        raise KeyboardInterrupt()
                def command(*args, **kwargs):
                    result = vm.command(*args, **kwargs)
                    if args[:2] == ("certutil", step):
                        raise KeyboardInterrupt()
                    return result
                with patch.object(providers, "_put", interrupt), patch.object(host, "_command", command), (
                        self.assertRaises(KeyboardInterrupt)):
                    prepare.apply(components=True)
                self.assert_closed(vm)

    def test_interrupted_nss_quarantines_foreign_files_or_trust(self):
        for fault in ("mode", "replaced", "foreign", "trust"):
            with self.subTest(fault=fault), machine() as vm:
                folder = host._LINUX / "works-registry-browser"
                def command(*args, **kwargs):
                    result = vm.command(*args, **kwargs)
                    if args[:2] == ("certutil", "-A"):
                        if fault == "mode":
                            (folder / "key4.db").chmod(0o644)
                        if fault == "replaced":
                            write(vm.base / "other", b"unrelated")
                            (vm.base / "other").replace(folder / "key4.db")
                        if fault == "foreign":
                            write(folder / "other", b"unrelated")
                        if fault == "trust":
                            vm.browser_ca = (host._HOST / "browser.pem").read_bytes()
                        raise TimeoutError()
                    return result
                with patch.object(host, "_command", command), self.assertRaises(ValueError):
                    prepare.apply(components=True)
                self.assertEqual(providers._journal()["phase"], "quarantine")
                self.assertTrue(vm.browser_ca and (folder / "key4.db").exists())

    def test_lost_redis_stop_and_removal_replies_reinspect_exact_owned_resources(self):
        with machine() as vm:
            lost = []
            def command(*args, **kwargs):
                result = vm.command(*args, **kwargs)
                if args[:2] in (("docker", "stop"), ("docker", "rm")) or args[:3] == ("docker", "volume", "rm"):
                    lost.append(args[1])
                    if lost == ["stop"]:
                        # The retiring provider exits before writing the inactive
                        # receipt. Only the next independent observer can confirm.
                        raise OSError()
                    raise TimeoutError()
                return result
            with patch.object(host, "_command", command):
                prepare.apply()
            self.assertEqual(vm.handover, [1, 2])
            self.assertEqual(lost, ["stop", "rm", "volume", "stop", "rm", "volume"])
            self.assert_closed(vm)

    def test_redis_stopped_without_intent_or_replaced_after_stop_is_quarantined(self):
        for fault in ("unrequested", "volume"):
            with self.subTest(fault=fault), machine() as vm:
                def command(*args, **kwargs):
                    result = vm.command(*args, **kwargs)
                    if fault == "volume" and args[:2] == ("docker", "stop"):
                        volume, = vm.volumes.values()
                        volume["Labels"]["registry-owner"] = str(uuid4())
                        raise TimeoutError()
                    return result
                def control(role, action, **kwargs):
                    result = vm.facility(role, action, **kwargs)
                    if fault == "unrequested" and action == "component-probe":
                        container, = vm.containers.values()
                        container["State"]["Running"] = False
                    return result
                with patch.object(host, "_command", command), patch.object(host, "facility", control), (
                        self.assertRaises(ValueError)):
                    prepare.apply(components=True)
                self.assertEqual(providers._journal()["phase"], "quarantine")
                self.assertTrue(vm.volumes and vm.containers)

    def test_large_owner_snapshot_is_verified_and_only_gateway_sees_dlls(self):
        with machine() as vm:
            vm.extra_assemblies = {f"Assembly.{n}.dll": str(n).encode() for n in range(400)}
            vm.extra_assemblies["Large.dll"] = bytes(17 * 1024 * 1024)
            checked = []
            def inspect(role, action, **kwargs):
                if action == "map-catalog":
                    views = kwargs["views"]
                    self.assertGreater(vm.preparation.stat().st_size, 32768)
                    self.assertLess(len(_canonical(kwargs)), 32768)
                    self.assertEqual(views["eventstore"]["assemblies"]["count"], 404)
                    for name, view in views.items():
                        self.assertEqual("assemblies" in view, name == "eventstore")
                        self.assertNotIn(b"preparation.json", _canonical(view))
                        self.assertNotIn(b".log", _canonical(view))
                        self.assertNotIn(b"RuntimeIdentityProbe", _canonical(view))
                        self.assertEqual(view["bootstrap"].get("OwnerAssemblies"),
                                         [str(vm.assembly)] if name == "eventstore" else None)
                    checked.append(vm.active.number)
                return vm.facility(role, action, **kwargs)
            with patch.object(host, "facility", inspect):
                prepare.apply()
            self.assertEqual(checked, [1, 2])
            self.assert_closed(vm)

    def test_owner_receipt_cannot_select_another_source_or_writable_dependency(self):
        with machine() as vm:
            temp = vm.base / "build"
            vm.prepare_owner(temp, {})
            receipt = _parse(vm.preparation.read_bytes())
            for change in ({"project": "other"}, {"metadataPath": receipt["targetPath"]},
                           {"dependencies": receipt["dependencies"] + receipt["dependencies"][:1]},
                           {"dependencies": [{"name": "../sibling.dll", "sha256": _digest(b"wrong")}]},
                           {"ownerArtifacts": {}}, {"targetSha256": _digest(b"unexpected")}):
                write(vm.preparation, receipt | change)
                with self.assertRaises(ValueError):
                    host._prepared_owner(temp, vm.config)
            write(vm.preparation, receipt)
            dependency = vm.metadata / "Hexalith.Works.Server.dll"
            dependency.chmod(0o600)
            with self.assertRaises(ValueError):
                host._prepared_owner(temp, vm.config)
            write(dependency, b"wrong")
            dependency.chmod(0o400)
            with self.assertRaises(ValueError):
                host._prepared_owner(temp, vm.config)

    def test_gateway_requires_exact_readable_assembly_directory_at_handover(self):
        for fault in ("access", "adapter", "sibling"):
            with self.subTest(fault=fault), machine() as vm:
                def corrupt(role, action, **kwargs):
                    result = vm.facility(role, action, **kwargs)
                    if action == "inspect-catalog" and result:
                        if fault == "access":
                            del result["eventstore"]["assemblies"]
                        if fault == "adapter":
                            result["eventstore"]["bootstrap"]["AdapterAssemblies"] = []
                    if fault == "sibling" and action == "deliver-interactive":
                        (vm.metadata / "Hexalith.Works.Contracts.dll").unlink()
                    return result
                with patch.object(host, "facility", corrupt), self.assertRaises(ValueError):
                    prepare.apply()
                self.assertFalse(vm.handover)
                self.assert_closed(vm)

    def test_scheduler_requires_exact_new_instance_empty_in_all_namespaces(self):
        for fault in ("jobs", "reminders", "mount", "retained", "unknown", "changed", "different"):
            with self.subTest(fault=fault), machine() as vm:
                def corrupt(role, action, **kwargs):
                    result = vm.facility(role, action, **kwargs)
                    if fault == "different" and action == "prepare-gateway":
                        result["scheduler"]["instance"] = str(uuid4())
                    if action == "prepare-writer":
                        scheduler = vm.schedulers[vm.container]
                        if fault in ("jobs", "reminders"):
                            scheduler[fault] = 1
                        elif fault == "mount":
                            scheduler["mount"]["directory"]["inode"] += 1
                        elif fault == "retained":
                            scheduler["initializedFromEmpty"] = False
                        elif fault == "unknown":
                            write(Path(scheduler["mount"]["source"]) / "dapr/scheduler/other", b"unknown")
                        else:
                            scheduler["instance"] = str(uuid4())
                    return result
                with patch.object(host, "facility", corrupt), self.assertRaises(ValueError):
                    prepare.apply()
                self.assertFalse(vm.first.mutations or vm.handover)
                self.assert_closed(vm)

    def test_supervisor_credentials_and_reservation_are_required_before_allocation(self):
        for fault in ("endpoint", "key", "trust"):
            with self.subTest(fault=fault), machine() as vm:
                folder = host._LINUX / "works-registry-recovery"
                if fault == "endpoint":
                    vm.supervisor["held"] = False
                elif fault == "key":
                    write(folder / "peer.key", base64.b64decode(vm.keys["server"]))
                else:
                    write(folder / "trust.json", {})
                with self.assertRaises(ValueError):
                    prepare.apply()
                self.assertFalse(vm.effects or list(recovery._JOURNAL.iterdir()))

    def test_fresh_mtls_readback_after_lost_removal_reply_and_application_teardown(self):
        with machine() as vm:
            binding, selection = prepare._selection(False)
            manager = host.Machine(binding, selection)
            manager.preflight()
            first = vm.first.resource
            recovery.arm(first, vm.second.resource, 700, expected=binding)
            for kind in ("shared", "dns", "trust", "private", "custody"):
                with recovery.allocation(first, kind) as label:
                    manager.allocate(label)

            stale = _peer_client("server")
            vm.first.sample.advance("WITHDRAWN")
            _peer_exchange(_peer_client("recovery"), _request("remove-all", first), lose=True)
            self.assert_closed(vm)
            (host._HOST / "host.json").unlink()
            for resource in (first, vm.second.resource):
                response = _peer_exchange(_peer_client("recovery"), _request("observe-all", resource))
                result = _parse(response.split(b"\r\n\r\n")[1])["Result"]
                self.assertEqual(result.pop("Resource"), asdict(resource))
                self.assertEqual(len(result), 9)
                self.assertTrue(all(value is True for value in result.values()))
            self.assertEqual(_peer_exchange(stale, _request("select")), peers._DENIED)
            self.assertEqual(_peer_exchange(_peer_client("recovery"), _request("select")), peers._DENIED)

    def test_lost_retire_reply_requires_independent_matching_removal_including_admin(self):
        for fault in ("lost", "identity", "residual"):
            with self.subTest(fault=fault), machine() as vm:
                def interrupted(role, action, **kwargs):
                    label = kwargs.get("label", {})
                    result = vm.facility(role, action, **kwargs)
                    if label.get("kind") == "realm":
                        if action == "retire":
                            raise TimeoutError()
                        if ("removed", label["allocation"]) in vm.effects:
                            if fault == "identity" and action == "inspect":
                                result["identity"] = uid(11)
                            if fault == "residual" and action == "inspect-administration":
                                result = {"unexpected": True}
                    return result
                with patch.object(host, "facility", interrupted):
                    if fault == "lost":
                        prepare.apply()
                        self.assertEqual(vm.handover, [1, 2])
                        self.assert_closed(vm)
                    else:
                        with self.assertRaises(ValueError):
                            prepare.apply()
                        self.assertEqual(vm.handover, [1])
                        self.assertEqual(providers._journal()["phase"], "quarantine")

    def test_first_read_polling_never_takes_callback_lock_before_success(self):
        with machine() as vm:
            markers = []
            def defer(role, action, **kwargs):
                if action == "handover":
                    return True
                return vm.facility(role, action, **kwargs)
            def callback(delay):
                self.assertTrue(0 < delay <= 0.1)
                self.assertFalse(providers._journal()["starts"][vm.active.number - 1].get("serverRead"))
                self.assertTrue(vm.active.read(False))
                markers.append(vm.active.number)
            with patch.object(host, "facility", defer), patch.object(prepare, "time") as clock:
                clock.sleep.side_effect = callback
                prepare.apply()
            self.assertEqual(markers, [1, 2])
            self.assert_closed(vm)

    def test_interrupted_mount_and_role_installation_reconciles_after_fence(self):
        for step in ("private-target", "private-mounted", "custody-target", "custody-mounted",
                     "server", "server-trust.json", "gateway-peer.key", "gateway-https.pem"):
            with self.subTest(step=step), machine() as vm:
                original_put, original_write = providers._put, host._write
                def after_step(directory, nonce, name, value):
                    original_put(directory, nonce, name, value)
                    if name.startswith("step-"):
                        kind = providers._journal()["flight"]["kind"]
                        if step == kind + "-" + name[5:] or step == name[5:] == "server":
                            vm.first.sample.advance("WITHDRAWN")
                def after_link(path, *args, **kwargs):
                    result = original_write(path, *args, **kwargs)
                    if path.parent.name.removeprefix("works-registry-") + "-" + path.name == step:
                        raise KeyboardInterrupt()
                    return result
                def after_mount(*args, **kwargs):
                    result = vm.command(*args, **kwargs)
                    if args[0] == "mount" and step == ("private" if args[-1] == str(enrollment._BOOT)
                                                        else "custody") + "-mounted":
                        raise KeyboardInterrupt()
                    return result
                with patch.object(providers, "_put", after_step), patch.object(host, "_write", after_link), (
                     patch.object(host, "_command", after_mount)), self.assertRaises((ValueError, KeyboardInterrupt)):
                    prepare.apply()
                self.assertFalse(vm.handover)
                self.assert_closed(vm)

    def test_in_place_installed_key_change_is_quarantined_without_deleting_it(self):
        with machine() as vm:
            path = host._LINUX / "works-registry-gateway" / "https.key"
            def change(role, action, **kwargs):
                result = vm.facility(role, action, **kwargs)
                if action == "handover" and vm.active is vm.first:
                    inode = path.stat().st_ino
                    write(path, base64.b64decode(vm.keys["ui"]))
                    self.assertEqual(path.stat().st_ino, inode)
                return result
            with patch.object(host, "facility", change), self.assertRaises(ValueError):
                prepare.apply()
            self.assertEqual(vm.handover, [1])
            self.assertEqual(providers._journal()["phase"], "quarantine")
            self.assertTrue(path.is_file())

    def test_receiver_projection_requires_private_unchanged_files_and_effective_access(self):
        for fault in ("missing", "content", "input", "coordination", "exposure", "interrupted", "late", "namespace"):
            with self.subTest(fault=fault), machine() as vm:
                def corrupt(role, action, **kwargs):
                    result = vm.facility(role, action, **kwargs)
                    if fault == "interrupted" and action == "map-catalog":
                        raise KeyboardInterrupt()
                    if fault == "input" and action == "deliver-interactive":
                        write(vm.catalog, b"changed")
                    if fault == "late" and action == "prepare-writer":
                        (vm.catalog.parent / "eventstore-admin.actor-state-owners.json").unlink()
                    if action == "inspect-catalog" and result:
                        if fault == "missing":
                            del result["eventstore-admin"]
                        if fault == "content":
                            result["eventstore"]["readOnly"][str(vm.catalog)]["digest"] = "0" * 64
                        if fault == "coordination":
                            result["works"]["coordinationWritable"] = False
                        if fault == "exposure":
                            result["eventstore-operations"]["otherInputs"].append("profile.json")
                        if fault == "namespace":
                            result["eventstore-admin"]["namespace"] = str(uuid4())
                    return result
                with patch.object(host, "facility", corrupt), self.assertRaises(
                        KeyboardInterrupt if fault == "interrupted" else ValueError):
                    prepare.apply()
                self.assertFalse(vm.handover)
                self.assert_closed(vm)

    def test_receiver_rejects_drift_in_generated_mtls_and_sqlite(self):
        for receiver, setting, value in (("works", "sentryAddress", "127.0.0.1:50001"),
                                         ("eventstore", "enabled", "true"),
                                         ("eventstore-admin", "connectionString", "other.db"),
                                         ("eventstore-operations", "disableWAL", True)):
            with self.subTest(setting=setting), machine() as vm:
                def corrupt(role, action, **kwargs):
                    result = vm.facility(role, action, **kwargs)
                    if action == "prepare-container":
                        path = vm.catalog.parent / (receiver + ".configuration.json")
                        document = _parse(path.read_bytes())
                        spec = document["spec"]
                        target = spec["mtls"] if setting in spec["mtls"] else spec["nameResolution"]["configuration"]
                        target[setting] = value
                        write(path, document)
                    return result
                with patch.object(host, "facility", corrupt), self.assertRaises(ValueError):
                    prepare.apply()
                self.assertFalse(vm.first.mutations or vm.handover)
                self.assert_closed(vm)

    def test_receiver_route_catalog_coordinates_checked_before_delivery_and_handover(self):
        for field in ("StateStore", "StateKey"):
            for after in (False, True):
                with self.subTest(field=field, after=after), machine() as vm:
                    delivered = []
                    def corrupt(role, action, **kwargs):
                        result = vm.facility(role, action, **kwargs)
                        if action == "deliver-interactive":
                            delivered.append(True)
                        if action == "inspect-catalog" and result and bool(delivered) == after:
                            result["works"]["routeCatalog"][field] = "other"
                        return result
                    with patch.object(host, "facility", corrupt), self.assertRaises(ValueError):
                        prepare.apply()
                    self.assertEqual(bool(delivered), after)
                    self.assertFalse(vm.handover)
                    self.assert_closed(vm)

    def test_effective_receiver_bootstrap_checked_before_delivery_and_handover(self):
        for name, field, changed in (
                ("works", "DeclaredInvocations", "[]"), ("eventstore-admin", "DeclaredInvocations", None),
                ("eventstore", "AuthorityRole", None), ("eventstore-operations", "AuthorityRole", "other"),
                ("eventstore", "ReceiverProfile", "other"), ("eventstore-admin", "ReceiverProfile", None),
                ("eventstore-admin", "Role", "operations-receiver"), ("eventstore-operations", "Role", None),
                ("works", "Role", "admin-receiver")):
            with self.subTest(name=name, field=field), machine() as vm:
                delivered = []
                def corrupt(role, action, **kwargs):
                    result = vm.facility(role, action, **kwargs)
                    if action == "deliver-interactive":
                        delivered.append(True)
                    if action == "inspect-catalog" and result:
                        settings = result[name]["bootstrap"]
                        if changed is None:
                            del settings[field]
                        elif delivered:
                            settings[field] = changed
                    return result
                with patch.object(host, "facility", corrupt), self.assertRaises(ValueError):
                    prepare.apply()
                self.assertEqual(bool(delivered), changed is not None)
                self.assertFalse(vm.handover)
                self.assert_closed(vm)

    def test_plan_is_repeatable_value_free_and_has_no_host_effects(self):
        observations = host.observations()
        with patch("socket.socket", side_effect=AssertionError), patch("subprocess.run", side_effect=AssertionError), (
             patch("os.open", side_effect=AssertionError)), patch("secrets.token_bytes", side_effect=AssertionError):
            first = prepare.plan(observations)
            self.assertEqual(prepare.plan(copy.deepcopy(observations)), first)
        self.assertNotIn(b"/", first)
        for value in [*observations["dns"].values(), *observations["redis"], host._ISSUER, RUN,
                      decisions._PROPOSAL["tenant"], decisions._PROPOSAL["redirectUri"]]:
            self.assertNotIn(value.encode(), first)

    def test_conflicts_refused_before_any_host_change(self):
        observed = host.observations()
        for key in ("trusted", "synchronized", "tenantUnused", "portsFree", "noExistingProfile",
                    "isolatedVolumes", "private", "capture", "proxy"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                prepare.plan(observed | {key: not observed[key]})
        for conflict in ({"dns": dict(zip(host._NAMES, ["8.8.8.8", "10.1.1.2"]))},
                         {"dns": dict(zip(host._NAMES, ["127.0.0.1", "10.1.1.2"]))},
                         {"redis": ["127.0.0.1:6379", "127.0.0.1:16101"]}, {"writers": 1},
                         {"redis": ["127.0.0.1:16101"] * 2}, {"keycloak": "26.6.3"},
                         {"issuer": "http://localhost:19090"}, {"runtime": "0" * 64}):
            with self.subTest(keys=list(conflict)), self.assertRaises(ValueError):
                prepare.plan(observed | conflict)

    def test_component_record_never_reads_or_authorizes_caller(self):
        with machine() as vm:
            vm.first.sample.advance("WITHDRAWN")
            with patch.object(decisions, "read_run", side_effect=AssertionError):
                binding = decisions.component_binding(RUN, recovery._OWNER)
                recovery.arm(vm.first.resource, vm.second.resource, 700, components=True, expected=binding)
                for kind in ("realm", "container", "client", "server", "writer", "gateway", "custody", "admin"):
                    with self.subTest(kind=kind), self.assertRaises(ValueError), recovery.allocation(vm.first.resource, kind):
                        self.fail()
                with self.assertRaises(ValueError):
                    recovery.transition(vm.first.resource)
                current = decisions._INFRA_ROOTS[1] / "infrastructure.json"
                write(current, current.read_bytes() + b" ")
                with self.assertRaises(ValueError):
                    decisions.component_binding(RUN, recovery._OWNER)
                with self.assertRaises(ValueError), recovery.allocation(vm.first.resource, "dns"):
                    self.fail()
                prepare.rollback(vm.first.resource)

    def test_control_ports_must_be_exclusive_across_both_starts_and_shared_services(self):
        with machine() as vm:
            config = vm.config
            for other in (19090, 6379, 16101, config["operatorPort"], config["serverPort"], 19201, 19301, True):
                with self.subTest(port=other), self.assertRaises(ValueError):
                    config["controlPorts"][1]["Sentry"] = other
                    host._ports(config)

    def test_components_only_runs_only_explicit_probes_and_closes(self):
        with machine() as vm:
            vm.first.sample.advance("WITHDRAWN")
            prepare.apply(components=True)
            self.assertEqual(vm.probes, ["empty-redis", "isolated-discovery", "isolated-scheduler"])
            self.assertEqual([kind for action, kind in vm.effects if action == "command"], vm.probes)
            self.assertEqual([kind for action, kind in vm.effects if action == "created"],
                             ["shared", "dns", "trust", "private", "scope"])
            self.assertFalse(vm.active.requests)
            self.assert_closed(vm)

    def test_owner_loss_drains_each_outstanding_command_before_removal(self):
        for operation in ("component-probe", "deliver-interactive", "handover"):
            with self.subTest(operation=operation), machine() as vm:
                lost = []
                def interrupt(role, action, **kwargs):
                    if action != operation:
                        return vm.facility(role, action, **kwargs)
                    label = kwargs["label"]
                    reference = next(kwargs[key] for key in ("scope", "interactive", "server") if key in kwargs)
                    vm.admit(label, kwargs.get("probe", action), reference)
                    nonce = label["allocation"]
                    lost.append(nonce)
                    self.assertEqual(recovery.service(), 0)
                    self.assertEqual(providers._journal()["phase"], "open")
                    self.assertNotIn(nonce, vm.fences)
                    # The independent timer may observe the outstanding
                    # command. No unrelated forward work may enter.
                    with self.assertRaises(ValueError):
                        prepare.verify(vm.active.resource, 1)
                    with self.assertRaises(ValueError):
                        providers.authorize_apphost()
                    if action != "component-probe":
                        with self.assertRaises(ValueError):
                            enrollment.selection(RUN)
                        self.assertIsNone(vm.active.read(True))
                        if action == "deliver-interactive":
                            self.assertIsNone(vm.active.read(False))
                    del vm.active.host.processes[os.getpid()]
                    self.assertEqual(recovery.service(), 0)
                    self.assertIn(nonce, vm.fences)
                    self.assert_closed(vm)
                    raise KeyboardInterrupt()
                with patch.object(host, "facility", interrupt), self.assertRaises(KeyboardInterrupt):
                    prepare.apply(components=operation == "component-probe")
                self.assertEqual(len(lost), 1)
                self.assert_closed(vm)

    def test_command_reply_loss_or_withdrawal_blocks_further_forward_work(self):
        for operation in ("component-probe", "deliver-interactive", "handover"):
            for mode in ("cancelled", "lost", "withdrawn"):
                if mode == "withdrawn" and operation == "component-probe":
                    continue
                with self.subTest(operation=operation, mode=mode), machine() as vm:
                    lost = mode == "lost"
                    put = recovery._record
                    attempts = []
                    def withdraw(directory, data):
                        put(directory, data)
                        kind = (data.get("flight") or {}).get("kind")
                        if kind == ("empty-redis" if operation == "component-probe" else operation) and not attempts:
                            attempts.append(kind)
                            if mode == "withdrawn":
                                vm.first.sample.advance("WITHDRAWN")
                            if mode == "cancelled":
                                (recovery._JOURNAL / "cancelled").touch(mode=0o600)
                    def reply(role, action, **kwargs):
                        result = vm.facility(role, action, **kwargs)
                        if action == operation:
                            attempts.append("submitted")
                            raise TimeoutError()
                        return result
                    with patch.object(recovery, "_record", withdraw), patch.object(host, "facility", reply), (
                            self.assertRaises(TimeoutError if lost else ValueError)):
                        prepare.apply(components=operation == "component-probe")
                    self.assertEqual(len(attempts), 2 if lost else 1)
                    self.assertEqual(vm.handover, [1] if lost and operation == "handover" else [])
                    self.assert_closed(vm)

    def test_two_fresh_starts_with_the_same_server_and_positive_revocation(self):
        with machine() as vm:
            prepare.apply()
            self.assertEqual(vm.handover, [1, 2])
            self.assertEqual(vm.bootstrapped, [1, 2])
            self.assertEqual(set(vm.private_keys), {"server", "ui", "gateway", "https"})
            self.assertEqual(set(vm.private_keys.values()), {providers._journal()["shared"]["private"]["id"]})
            self.assertEqual(vm.server_actions, ["PrepareAsync", "PrepareNextAsync"])
            self.assertEqual([kind for action, kind in vm.effects if action == "command"],
                             ["deliver-interactive", "handover"] * 2)
            self.assertEqual(vm.effects.count(("created", "server")), 1)
            for realm in (vm.first, vm.second):
                self.assertIn(("POST", "/partialImport"), realm.mutations)
                self.assertIn(("DELETE", "/users/" + signed.SUBJECT), realm.mutations)
            self.assert_closed(vm)
            prepare.apply()
            self.assertEqual(vm.handover, [1, 2])

    def test_lost_fence_reply_uses_the_retained_acknowledgment(self):
        with machine() as vm:
            vm.lost = "dns"
            prepare.apply(components=True)
            self.assert_closed(vm)
            effects = vm.effects.copy()
            prepare.apply(components=True)
            with patch("os.geteuid", return_value=0), patch("builtins.print"):
                self.assertEqual(prepare._main(["--verify"]), 0)
                self.assertEqual(prepare._main(["--rollback"]), 0)
            self.assertEqual(vm.effects, effects)

    def test_removed_receipt_cannot_mask_reappearing_lease(self):
        with machine() as vm:
            prepare.apply(components=True)
            self.assert_closed(vm)
            vm.held = True
            with self.assertRaises(ValueError):
                prepare.apply(components=True)
            self.assertTrue(vm.held)

    def test_lost_lease_release_requires_independent_matching_readback(self):
        for fault in ("lost", "other", "held"):
            with self.subTest(fault=fault), machine() as vm:
                releases = []
                def broker(role, action, **kwargs):
                    result = vm.facility(role, action, **kwargs)
                    if action == "release":
                        nonce = kwargs["label"]["allocation"]
                        self.assertTrue((providers._STORE / (nonce + ".retiring")).is_file())
                        releases.append(nonce)
                        if fault == "held":
                            vm.held = True
                        raise TimeoutError()
                    if action == "inspect" and role == "leases" and releases and fault == "other":
                        result["allocation"] = str(uuid4())
                    return result
                with patch.object(host, "facility", broker):
                    if fault == "lost":
                        prepare.apply(components=True)
                        self.assert_closed(vm)
                    else:
                        with self.assertRaises(ValueError):
                            prepare.apply(components=True)
                        self.assertEqual(providers._journal()["phase"], "quarantine")
                self.assertEqual(len(releases), 1)

    def test_withdrawal_between_owned_effects_stops_before_next_effect(self):
        with machine() as vm:
            vm.drift = "dns"
            with self.assertRaises(ValueError):
                prepare.apply()
            self.assertNotIn(("created", "trust"), vm.effects)
            self.assert_closed(vm)

    def test_withdrawal_during_key_delivery_prevents_installation(self):
        with machine() as vm:
            issued = []
            def withdraw(role, action, **kwargs):
                result = vm.facility(role, action, **kwargs)
                if role == "pki":
                    issued.append(kwargs["purpose"])
                    vm.first.sample.advance("WITHDRAWN")
                return result
            with patch.object(host, "facility", withdraw), self.assertRaises(ValueError):
                prepare.apply()
            self.assertEqual(issued, ["server"])
            self.assertEqual(set(vm.private_keys.values()), {providers._journal()["shared"]["private"]["id"]})
            self.assert_closed(vm)

    def test_interruption_after_dns_write_recovers_only_exact_entries(self):
        with machine() as vm:
            dns = host._dns
            def interrupt(config, nonce, action):
                result = dns(config, nonce, action)
                if action == "create":
                    raise KeyboardInterrupt()
                return result
            with patch.object(host, "_dns", interrupt), self.assertRaises(KeyboardInterrupt):
                prepare.apply(components=True)
            self.assert_closed(vm)
            with patch("os.geteuid", return_value=0), patch("builtins.print"):
                self.assertEqual(prepare._main(["--verify"]), 1)

    def test_conflicting_private_profile_never_retargets_redis(self):
        with tempfile.TemporaryDirectory() as path, patch.object(recovery, "_OWNER", os.geteuid()):
            root = Path(path) / "one"
            first = host.profile(root, "127.0.0.1:16101", create=True, gate=lambda: None)
            second = host.profile(Path(path) / "two", "127.0.0.1:16102", create=True, gate=lambda: None)
            self.assertNotEqual(first["ring"], second["ring"])
            for name in host._COMPONENTS:
                file = root / (name + ".yaml")
                original = file.read_bytes()
                write(file, original.replace(b":16101", b":16102"))
                with self.assertRaises(ValueError):
                    host.profile(root, "127.0.0.1:16101")
                write(file, original)
            with self.assertRaises(FileExistsError):
                host.profile(root, "127.0.0.1:16102", create=True, gate=lambda: None)
            self.assertEqual(host.profile(root, "127.0.0.1:16101"), first)

    def test_missing_authority_and_unknown_flags_are_inert(self):
        with machine() as vm:
            vm.first.sample.advance("WITHDRAWN")
            with self.assertRaises(ValueError):
                prepare.apply()
            self.assertFalse(vm.effects)
            with patch("builtins.print"):
                self.assertEqual(prepare._main(["--apply", "--components-only"]), 1)

    def test_verify_refuses_open_and_unprepared_closed_journals(self):
        with machine() as vm, patch("os.geteuid", return_value=0), patch("builtins.print"):
            binding, _ = prepare._selection(True)
            recovery.arm(vm.first.resource, vm.second.resource, 700, components=True, expected=binding)
            self.assertEqual(prepare._main(["--verify"]), 1)
            prepare.rollback(vm.first.resource)
            self.assertEqual(prepare._main(["--verify"]), 1)

    def test_unacknowledged_pin_never_counts_as_unused(self):
        with machine() as vm:
            binding, _ = prepare._selection(False)
            recovery.arm(vm.first.resource, vm.second.resource, 700, expected=binding)
            nonce = str(uuid4())
            with recovery.locked() as journal:
                journal.data["files"].append({"id": nonce, "identity": None, "index": 0, "pending": True,
                                              "published": False, "retired": False, "deadline": vm.active.now + 30})
                journal.sync()
            orphan = providers._PINS / nonce
            orphan.touch(mode=0o600)
            with self.assertRaises(ValueError):
                prepare.rollback(vm.first.resource)
            self.assertEqual(providers._journal()["phase"], "quarantine")
            self.assertTrue(orphan.exists())

    def test_sdk_ownership_only_after_composition_and_no_other_state(self):
        with machine() as vm:
            root = host._STORAGE / "scope"
            address = vm.observed["redis"][0]
            proof = host.profile(root, address, create=True, gate=lambda: None)
            custody = root / "catalog-custody"
            catalog = _parse((root / "profile.json").read_bytes())["Catalog"]
            def check():
                return host.profile(root, address, composed=True)
            with self.assertRaises(ValueError):
                check()
            write(custody / "owner.lock", b"")
            write(custody / "owner.json", catalog)
            self.assertEqual(check(), proof)
            with self.assertRaises(ValueError):
                host.profile(root, address)
            for name in ("catalog-custody/current.json", "catalog-custody/generation-test",
                         "discovery/name-resolution.db", "scheduler-data/snapshot"):
                with self.subTest(name=name):
                    write(root / name, b"state")
                    with self.assertRaises(ValueError):
                        check()
                    (root / name).unlink()
            write(custody / "owner.json", catalog | {"AuthorityStateKey": "other"})
            with self.assertRaises(ValueError):
                check()
            write(custody / "owner.json", catalog)
            write(custody / "owner.lock", b"data")
            with self.assertRaises(ValueError):
                check()
            write(custody / "owner.lock", b"")
            (custody / "owner.lock").chmod(0o644)
            with self.assertRaises(ValueError):
                check()

    def test_wrong_dapr_tag_or_repository_refused_even_for_matching_digest(self):
        for key, tag in (("sentry", "other/sentry:1.19.3"), ("placement", "daprio/dapr:1.18.1"),
                         ("scheduler", "ghcr.io/dapr/scheduler:1.19.3")):
            with self.subTest(key=key), machine() as vm:
                images = vm.config["images"]
                images[key] = tag + "@" + images[key].split("@")[1]
                if key == "placement":
                    images["scheduler"] = images[key]
                write(host._HOST / "host.json", vm.config)
                sample = vm.first.sample
                sample.selection["hostDigest"] = _digest((host._HOST / "host.json").read_bytes())
                sample.write_inputs()
                sample.approve()
                with self.assertRaises(ValueError):
                    prepare.apply()
                self.assertFalse(vm.effects or list(recovery._JOURNAL.iterdir()))

    def test_interruption_inside_scope_reconciles_exact_partial_creation(self):
        for step in ("before-volume", "volume", "container", "start", "statestore.yaml", "profile.json", "scope"):
            with self.subTest(step=step), machine() as vm:
                original_write, original_put = host._write, providers._put
                def command(*args, **kwargs):
                    if args[:3] == ("docker", "volume", "create") and step == "before-volume":
                        raise KeyboardInterrupt()
                    value = vm.command(*args, **kwargs)
                    if ((args[:3] == ("docker", "volume", "create") and step == "volume")
                            or (args[:2] == ("docker", "create") and step == "container")):
                        raise KeyboardInterrupt()
                    return value
                def facility(role, action, **kwargs):
                    value = vm.facility(role, action, **kwargs)
                    if action == "start-redis" and step == "start":
                        raise KeyboardInterrupt()
                    return value
                def after_write(path, *args, **kwargs):
                    result = original_write(path, *args, **kwargs)
                    if step == path.name:
                        raise KeyboardInterrupt()
                    return result
                def before_receipt(directory, nonce, name, value):
                    if step == "scope" and name == "owned" and "profile" in value["proof"] and "interrupted" not in value["proof"]:
                        raise KeyboardInterrupt()
                    original_put(directory, nonce, name, value)
                with patch.object(host, "_command", command), patch.object(host, "facility", facility), (
                     patch.object(host, "_write", after_write)), patch.object(providers, "_put", before_receipt):
                    with self.assertRaises(KeyboardInterrupt):
                        prepare.apply(components=True)
                self.assertFalse(vm.probes)
                self.assert_closed(vm)

    def test_partial_scope_removal_resumes_after_provider_loss(self):
        for partial, lost in (("volume", "volume"), ("container", "rm"), ("files", "stop"),
                              ("files", "rm"), ("files", "volume")):
            with self.subTest(partial=partial, lost=lost), machine() as vm:
                put = providers._put
                changes = []
                def interrupt(directory, nonce, name, value):
                    put(directory, nonce, name, value)
                    if name == "step-" + ("profile.json" if partial == "files" else partial):
                        raise KeyboardInterrupt()
                def command(*args, **kwargs):
                    result = vm.command(*args, **kwargs)
                    if args[:2] in (("docker", "stop"), ("docker", "rm")) or args[:3] == ("docker", "volume", "rm"):
                        changes.append(args[1])
                        if args[1] == lost:
                            raise OSError()
                    return result
                with patch.object(providers, "_put", interrupt), patch.object(host, "_command", command):
                    with self.assertRaises(ValueError):
                        prepare.apply(components=True)
                    self.assertEqual(providers._journal()["phase"], "quarantine")
                    self.assertEqual(recovery.service(), 0)
                    self.assert_closed(vm)
                self.assertEqual(changes, {"volume": ["volume"], "container": ["rm", "volume"],
                                           "files": ["stop", "rm", "volume"]}[partial])

    def test_partial_scope_recovery_rechecks_progress_inodes_and_volume(self):
        for fault in ("record", "file", "volume", "restart", "missing-stop", "unrequested"):
            with self.subTest(fault=fault), machine() as vm:
                put = providers._put
                def interrupt(directory, nonce, name, value):
                    put(directory, nonce, name, value)
                    if name == "step-profile.json":
                        if fault == "unrequested":
                            container, = vm.containers.values()
                            container["State"]["Running"] = False
                        raise KeyboardInterrupt()
                def command(*args, **kwargs):
                    result = vm.command(*args, **kwargs)
                    if args[:2] == ("docker", "stop"):
                        raise OSError()
                    return result
                with patch.object(providers, "_put", interrupt), patch.object(host, "_command", command), (
                        self.assertRaises(ValueError)):
                    prepare.apply(components=True)
                root, = host._STORAGE.iterdir()
                if fault == "record":
                    next(providers._STORE.glob("*.step-profile.json")).unlink()
                if fault == "missing-stop":
                    next(providers._STORE.glob("*.stopping")).unlink()
                if fault == "file":
                    write(vm.base / "copy", (root / "profile.json").read_bytes())
                    (vm.base / "copy").replace(root / "profile.json")
                if fault == "volume":
                    volume, = vm.volumes.values()
                    volume["Labels"]["registry-owner"] = str(uuid4())
                if fault == "restart":
                    container, = vm.containers.values()
                    container["State"]["Running"] = True
                self.assertEqual(recovery.service(), 1)
                self.assertEqual(providers._journal()["phase"], "quarantine")
                self.assertTrue(vm.volumes and vm.containers and root.is_dir())

    def test_scope_directory_removal_reconciles_only_recorded_absence(self):
        for stage in ("audit", "folder"):
            for fault in ("lost", "partial", "replacement", "no-intent", "changed-profile"):
                if fault == "changed-profile" and stage == "folder":
                    continue
                with self.subTest(stage=stage, fault=fault), machine() as vm:
                    binding, selection = prepare._selection(False)
                    manager = host.Machine(binding, selection)
                    resource = vm.first.resource
                    recovery.arm(resource, vm.second.resource, 700, expected=binding)
                    with recovery.allocation(resource, "shared") as shared:
                        manager.allocate(shared)
                    put = providers._put
                    def interrupt(directory, nonce, name, value):
                        if name == "owned":
                            raise KeyboardInterrupt()
                        put(directory, nonce, name, value)
                    if fault in ("partial", "changed-profile"):
                        with patch.object(providers, "_put", interrupt), self.assertRaises(KeyboardInterrupt):
                            with recovery.allocation(resource, "scope") as label:
                                manager.allocate(label)
                    else:
                        with recovery.allocation(resource, "scope") as label:
                            manager.allocate(label)
                    folder = host._STORAGE / host._redis_label(label)
                    target = host._audit_path(label) if stage == "audit" else folder
                    intent = providers._STORE / (label["allocation"] + ".remove-" + stage)
                    remove = Path.rmdir if stage == "audit" else shutil.rmtree
                    def lose_reply(path, *args, **kwargs):
                        remove(path, *args, **kwargs)
                        if path == target:
                            self.assertTrue(intent.is_file())
                            raise KeyboardInterrupt()
                    lose_reply.avoids_symlink_attacks = shutil.rmtree.avoids_symlink_attacks
                    provider = patch.object(Path, "rmdir", lose_reply) if stage == "audit" else (
                        patch.object(shutil, "rmtree", lose_reply))
                    with provider, self.assertRaises(KeyboardInterrupt):
                        recovery.remove_all(resource)
                    self.assertFalse(target.exists())
                    if fault == "replacement":
                        target.mkdir(mode=0o700)
                        write(target / "foreign", b"unrelated")
                    if fault == "no-intent":
                        intent.unlink()
                    if fault == "changed-profile":
                        write(folder / "profile.json", b"changed")
                    if fault in ("lost", "partial"):
                        self.assertEqual(recovery.service(), 0)
                        self.assert_closed(vm)
                    else:
                        self.assertEqual(recovery.service(), 1)
                        self.assertEqual(providers._journal()["phase"], "quarantine")
                        if fault == "replacement":
                            self.assertTrue((target / "foreign").exists())

    def test_lost_timer_or_lease_after_volume_creation_stops_before_docker_create(self):
        for fault in ("timer", "lease", "expiry"):
            with self.subTest(fault=fault), machine() as vm:
                def command(*args, **kwargs):
                    self.assertNotEqual(args[:2], ("docker", "create"))
                    result = vm.command(*args, **kwargs)
                    if args[:3] == ("docker", "volume", "create"):
                        if fault == "timer":
                            vm.first.host.enabled = False
                        elif fault == "lease":
                            vm.held = False
                        else:
                            vm.active.now += 30
                    return result
                with patch.object(host, "_command", command), self.assertRaises(ValueError):
                    prepare.apply(components=True)
                self.assertFalse(vm.volumes or vm.containers or vm.probes)
                if fault == "lease":
                    self.assertEqual(providers._journal()["phase"], "quarantine")
                else:
                    self.assert_closed(vm)

    def test_cleanup_of_recorded_writer_does_not_depend_on_build_roots_or_catalog(self):
        with machine() as vm:
            def remove_inputs(role, action, **kwargs):
                result = vm.facility(role, action, **kwargs)
                if action == "prepare-writer":
                    for target in (vm.base / "build", vm.base / "src", vm.base / "evidence", host._ROOT):
                        target.rename(target.with_name(target.name + "-gone"))
                    (host._HOST / "host.json").unlink()
                    vm.first.sample.advance("WITHDRAWN")
                return result
            with patch.object(host, "facility", remove_inputs), self.assertRaises(ValueError):
                prepare.apply()
            self.assertIn(("created", "writer"), vm.effects)
            self.assertFalse(vm.handover)
            self.assert_closed(vm)

    def test_lost_process_manager_reply_needs_independent_label_after_drain(self):
        for fault in ("prepare-container", "bootstrap-administration", "prepare-writer"):
            with self.subTest(fault=fault), machine() as vm:
                def lost(role, action, **kwargs):
                    result = vm.facility(role, action, **kwargs)
                    if action == fault:
                        raise TimeoutError()
                    return result
                with patch.object(host, "facility", lost), self.assertRaises(TimeoutError):
                    prepare.apply()
                self.assertFalse(vm.handover)
                self.assert_closed(vm)

    def test_recorded_process_needs_independent_label_before_any_signal(self):
        for fault in ("identity", "label"):
            with self.subTest(fault=fault), machine() as vm:
                foreign = vm.first.host.process(741)
                vm.first.host.processes[741] = foreign
                def mismatch(role, action, **kwargs):
                    result = vm.facility(role, action, **kwargs)
                    if fault == "identity" and action == "prepare-server":
                        return foreign
                    if fault == "label" and action == "inspect-allocation" and kwargs["label"]["kind"] == "server":
                        result["label"] = kwargs["label"] | {"allocation": str(uuid4())}
                    return result
                with patch.object(host, "facility", mismatch), patch.object(recovery, "_stop", wraps=vm.stop) as stop:
                    with self.assertRaises(ValueError):
                        prepare.apply()
                    stop.assert_not_called()
                self.assertEqual(recovery._process(741), foreign)
                self.assertEqual(providers._journal()["phase"], "quarantine")

    def test_admin_role_or_client_drift_prevents_subject_enrollment(self):
        for fault in ("grant", "service", "events", "principal"):
            with self.subTest(fault=fault), machine() as vm:
                def change(role, action, **kwargs):
                    result = vm.facility(role, action, **kwargs)
                    if action == "bootstrap-administration":
                        client = "/clients/" + result["recovery"]["client"]
                        if fault == "grant":
                            vm.active.records[client + "/scope-mappings/clients/" + uid(981) + "/composite"].pop()
                        elif fault == "service":
                            vm.active.records[client]["serviceAccountsEnabled"] = True
                        elif fault == "events":
                            vm.active.records[""]["adminEventsDetailsEnabled"] = False
                        else:
                            result["observer"]["principal"] = result["operator"]["principal"]
                    return result
                with patch.object(host, "facility", change), self.assertRaises(ValueError):
                    prepare.apply()
                self.assertFalse(vm.first.mutations or vm.handover)
                self.assert_closed(vm)

    def test_deadline_and_active_enrollment_checked_before_delivery_and_handover(self):
        for fault in ("before", "during", "withdraw", "uid"):
            with self.subTest(fault=fault), machine() as vm:
                delivered = []
                def command(*args, **kwargs):
                    result = vm.command(*args, **kwargs)
                    if args[0] == "ps":
                        if fault == "before":
                            vm.active.now += 30
                        elif fault == "uid":
                            return b"0"
                    return result
                def delivery(role, action, **kwargs):
                    result = vm.facility(role, action, **kwargs)
                    if action == "deliver-interactive":
                        delivered.append(True)
                        if fault == "during":
                            vm.active.now += 30
                        if fault == "withdraw":
                            self.assertTrue(enrollment.remove(vm.active.resource))
                    return result
                with patch.object(host, "facility", delivery), patch.object(host, "_command", command), (
                     self.assertRaises(ValueError)):
                    prepare.apply()
                self.assertEqual(bool(delivered), fault in ("during", "withdraw"))
                self.assertFalse(vm.handover)
                self.assert_closed(vm)

    def test_shared_volume_cannot_be_handed_over_or_deleted(self):
        with machine() as vm:
            vm.foreign_mount = True
            with self.assertRaises(ValueError):
                prepare.apply(components=True)
            self.assertFalse(vm.probes or vm.handover)
            self.assertTrue(vm.volumes)
            self.assertEqual(providers._journal()["phase"], "quarantine")

    def test_bad_chain_or_host_digest_fails_before_arming(self):
        for fault in ("trust", "machine"):
            with self.subTest(fault=fault), machine() as vm:
                if fault == "trust":
                    write(host._HOST / "https.pem", (host._HOST / "ui.pem").read_bytes())
                else:
                    write(host._HOST / "host.json", vm.config | {"machine": _digest(b"different")})
                with self.assertRaises(ValueError):
                    prepare.apply()
                self.assertFalse(vm.effects)
                self.assertFalse(list(recovery._JOURNAL.iterdir()))

    def test_interrupted_allocation_reconciles_exact_label_and_prevents_reuse(self):
        for created in (False, True):
            with self.subTest(created=created), machine() as vm:
                binding, selection = prepare._selection(True)
                manager = host.Machine(binding, selection)
                recovery.arm(vm.first.resource, vm.second.resource, 700, components=True, expected=binding)
                with self.assertRaises(KeyboardInterrupt):
                    with recovery.allocation(vm.first.resource, "shared") as label:
                        if created:
                            manager.allocate(label)
                        raise KeyboardInterrupt()
                self.assertEqual(recovery.service(), 0)
                self.assert_closed(vm)
                for resource in (vm.first.resource, vm.second.resource):
                    report = asdict(recovery.observe_all(resource))
                    self.assertEqual(report.pop("Resource"), asdict(resource))
                    self.assertEqual(len(report), 9)
                    self.assertTrue(all(value is True for value in report.values()))
                with self.assertRaises(ValueError):
                    manager.allocate(label)
                self.assertFalse(vm.held)

    def test_unknown_dns_replacement_quarantines_and_never_rewrites_foreign_bytes(self):
        with machine() as vm:
            binding, selection = prepare._selection(True)
            manager = host.Machine(binding, selection)
            recovery.arm(vm.first.resource, vm.second.resource, 700, components=True, expected=binding)
            for kind in ("shared", "dns"):
                with recovery.allocation(vm.first.resource, kind) as label:
                    manager.allocate(label)
            unknown = b"10.2.3.4 registry-ui.works.test\n"
            write(host._HOSTS, unknown)
            with self.assertRaises(ValueError):
                prepare.rollback(vm.first.resource)
            self.assertEqual(providers._journal()["phase"], "quarantine")
            self.assertEqual(host._HOSTS.read_bytes(), unknown)

    def test_selected_discovery_change_prevents_subject_creation(self):
        with machine() as vm:
            vm.first.records["/.well-known/openid-configuration"]["issuer"] = "http://localhost:19090"
            with self.assertRaises(ValueError):
                prepare.apply()
            self.assertFalse(vm.first.mutations or vm.handover)
            self.assert_closed(vm)

    def assert_closed(self, vm):
        self.assertFalse(vm.outstanding or vm.submitted - vm.fences)
        self.assertFalse(vm.held or vm.containers or vm.volumes or vm.mounts or vm.browser_ca)
        self.assertFalse(vm.administration or vm.views or vm.receivers or vm.receiver_uids or vm.schedulers)
        self.assertEqual({p.name for p in host._LINUX.iterdir()}, {"works-registry-operator", "works-registry-recovery"})
        self.assertEqual((vm.base / "hosts").read_bytes(), vm.original)
        self.assertFalse(list(host._STORAGE.iterdir()))
        self.assertEqual(providers._journal()["phase"], "closed")
