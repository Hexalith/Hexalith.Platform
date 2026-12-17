"""Build and bind the offline executable and both value-free settings profiles."""
import argparse
import io
import json
from pathlib import Path
import subprocess
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from common import digest, encode, require
from harness import CADENCE_MS
from source import ACTIONS, MAX_RECORDS, PAGE_SIZE


HERE = Path(__file__).resolve().parent
REPOSITORY = HERE.parents[1]
BASELINE = "8d274cf97b9d87156cfb9a122f0bb70ebe6d90e0"
DECLARATION = "src/Hexalith.Platform.Composition/Declarations/realm-contract.v1.json"
REALM_DECLARATION_SHA256 = "cc2a6aac8c62760e1e12909ecb0e089dc4a5ad80d83624c0fbc42368b42832ea"
RENDERER = "src/Hexalith.Platform.Composition/PlatformLocalRealm.cs"
CONTRACT = "docs/contracts/realm-contract-v1.md"
INVENTORY = ("_bmad-output/implementation-artifacts/evidence/epic-4/4-1/"
             "20261130t1955z-hop2-preparation/live-inventory.json")
FILES = ("__main__.py", "common.py", "exporter.py", "harness.py", "observer.py", "source.py", "storage.py")
IMAGES = {
    "keycloak": "quay.io/keycloak/keycloak@sha256:82a77884f3af238beab1e7afd63b5f530e1b5c0590bd7aa60b40a40463e29b2c",
    "postgres": "docker.io/library/postgres@sha256:86d2fe3ed4d43250d2865b551fca46478361c4cd7e359939ad6e8663be274f3a",
}
EXCLUSIONS = [
    "shared-server and shared PostgreSQL contention, topology, failover and resource capacity",
    "live issuer, tenant lifecycle, admission paths and removal paths beyond direct fixture membership",
    "unmapped secondary, error, async, federated and external identity producers",
    "owner-selected retention, workload, backlog, clock uncertainty, faults and capture-lag envelope",
    "S3 production adapter, account and region, access, KMS custody and primary-loss independence",
    "source hook deployment, managed failover and all staging or live qualification",
]
ARTIFACT = "identity-event-exporter.pyz"


def baseline_file(path):
    return subprocess.run(["git", "show", f"{BASELINE}:{path}"], cwd=REPOSITORY, check=True,
                          capture_output=True).stdout


def pinned_inputs():
    raw = {path: baseline_file(path) for path in (DECLARATION, RENDERER, CONTRACT, INVENTORY)}
    require(digest(raw[DECLARATION]) == REALM_DECLARATION_SHA256, "realm-declaration-pin-mismatch")
    inventory = json.loads(raw[INVENTORY])
    for name, image in IMAGES.items():
        observed = {container["imageID"] for pod in inventory["pods"] if pod["namespace"] == "keycloak"
                    for container in pod["images"] if container["name"] == name}
        require(observed == {image}, "historical-image-pin-mismatch")
    declaration = json.loads(raw[DECLARATION])
    events = declaration["events"]
    require(declaration["schema"] == "hexalith.realm-contract.v1"
            and events == {"user": True, "admin": True, "adminDetails": True}, "realm-event-settings-mismatch")
    renderer = raw[RENDERER]
    for key, value in (("eventsEnabled", "realm.Events.User"), ("adminEventsEnabled", "realm.Events.Admin"),
                       ("adminEventsDetailsEnabled", "realm.Events.AdminDetails"), ("eventsListeners", "new JsonArray()")):
        require(f'["{key}"] = {value},'.encode() in renderer, "realm-event-renderer-mismatch")
    return events, {path: digest(data) for path, data in raw.items()}


def archive(files):
    result = io.BytesIO()
    result.write(b"#!/usr/bin/env python3\n")
    with ZipFile(result, "w", compression=ZIP_STORED) as output:
        for name, content in sorted(files.items()):
            entry = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            output.writestr(entry, content)
    return result.getvalue()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def build(output):
    events, inputs = pinned_inputs()
    files = {path: (HERE / path).read_bytes() for path in FILES}
    source_manifest = {path: digest(content) for path, content in files.items()}
    source_sha = digest(encode(source_manifest))
    build_recipe = {"format": "shebang-zip-stored-fixed-timestamp-v1", "python": "CPython >= 3.11",
                    "builderSha256": digest(Path(__file__).read_bytes()), "inputs": inputs,
                    "baselineRevision": BASELINE, "sourceSha256": source_sha}
    build_sha = digest(encode(build_recipe))
    identity = {"baselineRevision": BASELINE, "sourceSha256": source_sha, "buildSha256": build_sha}
    binary = archive({**files, "candidate-identity.json": encode(identity)})
    artifact = {"file": ARTIFACT, "sha256": digest(binary), "size": len(binary)}
    output.mkdir()
    target = output / ARTIFACT
    target.write_bytes(binary)
    target.chmod(0o755)
    common = {
        "schema": "hexalith.story-429.offline-settings.v1",
        "candidate": {**identity, "artifact": artifact},
        "release": {"candidateRevision": source_sha, "stagingReleaseDigest": None},
        "runReady": False, "stagingQualified": False, "ratifiedMaximumMs": None,
        "independentMonitorOwner": None, "excludedStagingRegimes": EXCLUSIONS,
        "keycloakImage": IMAGES["keycloak"], "postgresImage": IMAGES["postgres"],
        "realmContract": {"schema": "hexalith.realm-contract.v1", "declarationSha256": REALM_DECLARATION_SHA256},
        "realmEventSettings": {"eventsEnabled": events["user"], "adminEventsEnabled": events["admin"],
                               "adminEventsDetailsEnabled": events["adminDetails"], "eventsListeners": []},
        "retainedSource": {
            "adapter": "realm-generation-barrier-v1", "projectedActions": ACTIONS,
            "projection": "synthetic-identity-event-v1", "cursor": ["timestamp", "nativeId"],
            "streams": ["admin", "user"], "pageSize": PAGE_SIZE,
            "recordBudget": MAX_RECORDS, "requestedGenerationsBudget": MAX_RECORDS,
            "retentionPolicy": "retain operation, effect and event rows through exact checkpoint replay and evidence closeout",
        },
        "export": {"namespace": "hx419/<run>/<attempt>/", "batchSize": 1, "buffer": "one bounded cumulative cut",
                   "sdkWriteRetries": 0, "retry": "exact-readback-or-stop",
                   "replay": "retained-source-and-authoritative-versioned-head"},
        "sinkProtocol": {"service": "Amazon S3 general-purpose bucket", "storageClass": "STANDARD",
                         "versioning": "Enabled", "eventAndGenerationCreate": "If-None-Match: *",
                         "headCreate": "If-None-Match: * (initial provisioning)",
                         "headTakeoverAndPublication": "If-Match: current ETag",
                         "encryption": "SSE-KMS owner and key pending"},
        "observer": {"reads": ["source", "effects", "version-inventory", "exact-versions", "head"],
                     "syntheticCadenceMs": CADENCE_MS, "stagingCadenceMs": None},
    }
    profiles = {
        "isolated-offline": {
            "realm": "synthetic-realm", "instance": "synthetic-keycloak",
            "sourceRuntime": "SQLite retained producer/effect model",
            "sourceDatabase": {"engine": "SQLite", "writer": "BEGIN IMMEDIATE", "reader": "read-only snapshot"},
            "sinkRuntime": "SQLite versioned S3 operation model", "retention": "whole disposable run",
            "placement": "separate local databases in one disposable workspace",
        },
        "staging-intended": {
            "realm": "<staging-realm>", "instance": None,
            "sourceRuntime": "Keycloak 26.6.4 with a realm-scoped retained JPA reader and producer barrier",
            "loadedProviderDigest": None,
            "sourceDatabase": {
                "engine": "PostgreSQL 15.15",
                "writer": "serialize registration and generation rotation on the realm fence row",
                "reader": "read-only repeatable-read snapshot and stable keyset pages",
                "contention": "shared pool, CPU, I/O and write load across realms",
                "verifiedServerSettings": None,
            },
            "sinkRuntime": "versioned S3 adapter and independent custody pending", "retention": None,
            "placement": "shared Keycloak/PostgreSQL intent and independent S3/monitor placement pending",
        },
    }
    settings = {}
    for name, binding in profiles.items():
        path = output / f"{name}.json"
        write_json(path, {**common, "profile": name, "binding": binding})
        settings[path.name] = digest(path.read_bytes())
    write_json(output / "build-receipt.json", {
        "schema": "hexalith.story-429.offline-build.v1", **identity, "artifact": artifact,
        "sourceFiles": source_manifest, "buildRecipe": build_recipe, "renderedSettingsSha256": settings,
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="fresh output directory")
    build(parser.parse_args().output)
