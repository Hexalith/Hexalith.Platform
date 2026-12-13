#!/usr/bin/env python3
"""Create local Story 4.1 preparation evidence; never authorize or run mutation."""

import argparse
from datetime import datetime, timezone
import errno
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile
import zipfile
import zlib

from verify_prerequisites import verify_hop1_closeout


STORY_40 = "4-0-prove-off-node-backups-and-isolated-restores"
STORY_41 = "4-1-upgrade-the-cluster-off-kubernetes-1-34-after-verified-backu"
STORY_427 = "4-27-retire-kubesphere-without-changing-workload-data"
ARTIFACTS = Path("_bmad-output/implementation-artifacts")
BASELINE = ARTIFACTS / "evidence/epic-4/initial-cluster-inventory.md"
TARGET_REVIEW = ARTIFACTS / "evidence/epic-4/4-26/20261004t095137z-target-review/target-review.json"
MAINTENANCE = Path("eng/kubernetes-upgrade/MAINTENANCE.md")
HOP_2_PROCEDURE = Path("eng/kubernetes-upgrade/MAINTENANCE-V3.md")
HOP_1_CLOSEOUT_VERIFIER = Path("eng/kubernetes-upgrade/verify_prerequisites.py")
RETIREMENT_PROCEDURE = Path("eng/cluster-management/RETIRE-KUBESPHERE.md")
SOURCE_ARCHIVE = "preparation-sources.zip"
ARCHIVE_EPOCH = (1980, 1, 1, 0, 0, 0)
ARCHIVE_MEMBER_EXTERNAL_ATTR = (stat.S_IFREG | 0o600) << 16
SOURCE_FILES = (
    ARTIFACTS / f"{STORY_41}.md",
    ARTIFACTS / "epic-4-context.md",
    BASELINE,
    ARTIFACTS / "sprint-status.yaml",
    ARTIFACTS / f"{STORY_40}.md",
    ARTIFACTS / f"{STORY_427}.md",
    TARGET_REVIEW,
    MAINTENANCE,
    RETIREMENT_PROCEDURE,
    Path("eng/cluster-management/README.md"),
    Path("eng/cluster-management/retire.py"),
    Path("eng/kubernetes-upgrade/prepare.py"),
    Path("eng/kubernetes-upgrade/README.md"),
)
PROOF_FILES = (
    "gate/backup-gate.json",
    "keycloak/keycloak-restore-proof.json",
    "openbao/openbao-restore-proof.json",
    "memories/memories-restore-proof.json",
)
VALIDATION_FILE = "validation/validation.json"
OPERATIONAL_FILES = (
    "preflight.json",
    "external-etcd-recovery-point.json",
    "external-etcd-isolated-restore.json",
    "node-recovery-bundle.json",
    "api-addon-compatibility.json",
)
STORAGE_PHASES = ("before-hop", "after-hop-before-uncordon")
SHARED_LEGACY_EVIDENCE_FILES = (
    "pre-upgrade-health.json",
    "post-upgrade-health.json",
    "dynamic-storage-proof.json",
)
COMPATIBILITY_COMPONENTS = (
    "Calico/CNI", "CoreDNS", "kube-proxy", "OpenEBS/CSI/storage",
    "CloudNativePG", "Dapr", "Traefik", "cert-manager",
)
PROTECTED_WORKLOAD_CHECKS = {
    "keycloak": {
        "resources": ["keycloak/Cluster/keycloak-postgres", "keycloak/Keycloak pods"],
        "checks": ["database readiness and native replication health", "approved login/OIDC smoke"],
    },
    "openbao": {
        "resources": ["openbao/StatefulSet/hexalith-keys"],
        "checks": ["custodian-authenticated raft peers and unsealed status", "approved read/write canary without values"],
    },
    "memories": {
        "resources": ["hexalith-memories/StatefulSet/redis-stack", "hexalith-memories/StatefulSet/falkordb",
                      "hexalith-memories/Memories deployments", "hexalith-memories/StatefulSet/access-telemetry-postgresql"],
        "checks": ["Redis/FalkorDB persistence and telemetry database health", "API/MCP health",
                   "approved representative authenticated search expectation"],
    },
    "forgejo": {
        "resources": ["Forgejo namespace/kind/UID from fresh census"],
        "checks": ["repository/UI and native database health", "accountable disposition of source consistency findings"],
    },
    "forgejo-runner": {
        "resources": ["forgejo-runner/Deployment/forgejo-runner"],
        "checks": ["runner placement and status match fresh baseline", "all tracked jobs/workflows terminal before outage"],
    },
}


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256(path):
    return sha256_bytes(path.read_bytes())


def archive_member_name(path):
    return "project/" + Path(path).as_posix()


def hop_evidence_paths(hop):
    suffix = f"{hop['from']}-to-{hop['to']}"
    return {
        "gate": f"hop-gate-{suffix}.json",
        "outcome": f"minor-hop-{suffix}.json",
        "preUpgradeHealth": f"pre-upgrade-health-{suffix}.json",
        "postUpgradeHealth": f"post-upgrade-health-{suffix}.json",
        "preHopStorage": f"dynamic-storage-proof-{suffix}-before-hop.json",
        "postHopStorage": f"dynamic-storage-proof-{suffix}-after-hop-before-uncordon.json",
    }


def read_source_bytes(path, *, owner_only=False):
    path = Path(path)
    if any(ancestor.is_symlink() for ancestor in (path, *path.parents)):
        raise ValueError(f"Source path must not be or traverse a symlink: {path}")
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError as error:
        if error.errno == errno.ELOOP:
            raise ValueError(f"Source path must not be a symlink: {path}") from error
        if error.errno in (errno.ENXIO, errno.ENOTDIR, errno.EISDIR):
            raise ValueError(f"Source path must be a regular file: {path}") from error
        raise
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode):
            raise ValueError(f"Source path must be a regular file: {path}")
        if owner_only and (before.st_uid != os.getuid() or stat.S_IMODE(before.st_mode) != 0o600):
            raise ValueError(f"Private file must be owner-only (0600): {path}")
        source = os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise
    with source:
        data = source.read()
        after = os.fstat(source.fileno())
    if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
        after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns
    ):
        raise ValueError(f"Source changed during read: {path}")
    if len(data) != after.st_size:
        raise ValueError(f"Source size changed during read: {path}")
    try:
        current = os.lstat(path)
    except OSError as error:
        raise ValueError(f"Source disappeared or changed during read: {path}") from error
    if not stat.S_ISREG(current.st_mode) or (current.st_dev, current.st_ino) != (after.st_dev, after.st_ino):
        raise ValueError(f"Source replaced during read: {path}")
    return data


def story_status(path, content=None):
    # Only accept the single exact mapping, at the story mapping indentation.
    matches = re.findall(
        rf"^  {re.escape(STORY_40)}: ([a-z-]+)\s*(?:#.*)?$",
        path.read_text(encoding="utf-8") if content is None else content,
        re.MULTILINE,
    )
    return matches[0] if len(matches) == 1 else "unresolved"


def timestamp(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.astimezone(timezone.utc) if parsed.tzinfo else None
    except (ValueError, OverflowError):
        return None


def selected_hops(review_bytes, captured_at):
    """Read the dated selection without accepting its currency or execution pins."""
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Dated target review contains duplicate JSON keys")
            result[key] = value
        return result

    review = json.loads(review_bytes, object_pairs_hook=unique_object)
    reviewed_at = timestamp(review.get("checkedAt")) if isinstance(review, dict) else None
    if reviewed_at is None or reviewed_at > captured_at:
        raise ValueError("Dated target review requires a valid timezone-qualified checkedAt no later than preparation")
    hops = []
    for field, source_minor, target_minor in (("workloadHop", "1.34", "1.35"),
                                               ("workloadTarget", "1.35", "1.36")):
        selection = review.get(field)
        tag = selection.get("tag") if isinstance(selection, dict) else None
        if not isinstance(tag, str) or not re.fullmatch(rf"v{re.escape(target_minor)}\.(?:0|[1-9][0-9]*)", tag):
            raise ValueError(f"Dated target review must select an exact {target_minor} patch in {field}.tag")
        hops.append({"from": source_minor, "to": target_minor, "targetPatch": tag,
                     "selectionField": f"{field}.tag"})
    return hops, review["checkedAt"]


def inspect_record(bundle, name, now):
    result = {"relativePath": name, "present": False, "signaturePresent": False,
              "signatureValidation": "not-performed", "authorization": False}
    if bundle is None:
        result["state"] = "no-final-bundle-selected"
        return result
    path = bundle / name
    try:
        raw = read_source_bytes(path)
    except (FileNotFoundError, ValueError, OSError):
        result["state"] = "missing-or-not-regular"
        return result
    result.update(present=True, sha256=sha256_bytes(raw))
    signature = Path(str(path) + ".sig")
    try:
        signature_bytes = read_source_bytes(signature)
    except (FileNotFoundError, ValueError, OSError):
        signature_bytes = None
    if signature_bytes is not None:
        result.update(signaturePresent=True, signatureSha256=sha256_bytes(signature_bytes))
    try:
        record = json.loads(raw.decode("utf-8"))
        if not isinstance(record, dict):
            raise ValueError("not an object")
    except (ValueError, UnicodeError):
        result["state"] = "malformed"
        return result
    if name == VALIDATION_FILE:
        validated_at = timestamp(record.get("validatedAt"))
        result["validationTimestampPresent"] = validated_at is not None
        result["validationTimestampNotFuture"] = validated_at is not None and validated_at <= now
    else:
        expiry = timestamp(record.get("expiresAt"))
        result["unexpiredTimestamp"] = expiry is not None and expiry > now
    # Retain only enums/booleans, never arbitrary strings from private records.
    result["declaresPass"] = record.get("verificationResult") == "pass"
    result["state"] = "local-metadata-only"
    return result


def write_record(directory, name, record):
    path = directory / name
    payload = (json.dumps(record, indent=2, sort_keys=True) + "\n").encode("utf-8")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(payload)
    os.chmod(path, 0o600)


def _strict_json_object(raw):
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Duplicate JSON key: {key}")
            result[key] = value
        return result

    def reject_constant(value):
        raise ValueError(f"Non-finite JSON constant: {value}")

    try:
        parsed = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=unique_object,
            parse_constant=reject_constant,
        )
    except (ValueError, UnicodeError) as error:
        raise ValueError(f"Malformed JSON record: {error}") from error
    if not isinstance(parsed, dict):
        raise ValueError("JSON record must be an object")
    return parsed


def _is_sha256_hex(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _build_archive_bytes(source_bytes):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        for source_key in sorted(source_bytes):
            content = source_bytes[source_key]
            info = zipfile.ZipInfo(archive_member_name(source_key), date_time=ARCHIVE_EPOCH)
            info.compress_type = zipfile.ZIP_STORED
            info.create_system = 3
            info.external_attr = ARCHIVE_MEMBER_EXTERNAL_ATTR
            archive.writestr(info, content, compress_type=zipfile.ZIP_STORED)
    return buffer.getvalue()


def _validate_archive_bytes(archive_bytes, expected_members):
    try:
        with zipfile.ZipFile(io.BytesIO(archive_bytes), "r") as archive:
            if archive.comment != b"":
                raise ValueError("Source archive must not carry a zip comment")
            infolist = archive.infolist()
            observed_names = [info.filename for info in infolist]
            if len(observed_names) != len(set(observed_names)):
                raise ValueError("Source archive contains duplicate members")
            sorted_keys = sorted(expected_members)
            expected_order = [expected_members[key]["archiveMember"] for key in sorted_keys]
            if observed_names != expected_order:
                raise ValueError("Source archive member set mismatch")
            by_member = {
                entry["archiveMember"]: (source_key, entry)
                for source_key, entry in expected_members.items()
            }
            extracted = {}
            for info in infolist:
                if info.compress_type != zipfile.ZIP_STORED:
                    raise ValueError(f"Source archive member must use ZIP_STORED: {info.filename}")
                if info.date_time != ARCHIVE_EPOCH:
                    raise ValueError(f"Source archive member has non-deterministic timestamp: {info.filename}")
                if info.create_system != 3 or info.external_attr != ARCHIVE_MEMBER_EXTERNAL_ATTR:
                    raise ValueError(f"Source archive member must have owner-only mode 0600: {info.filename}")
                if info.extra != b"" or info.comment != b"":
                    raise ValueError(f"Source archive member carries unexpected metadata: {info.filename}")
                data = archive.read(info)
                source_key, entry = by_member[info.filename]
                if info.file_size != len(data) or info.compress_size != len(data) or len(data) != entry["bytes"]:
                    raise ValueError(f"Source archive member byte length mismatch: {info.filename}")
                if sha256_bytes(data) != entry["sha256"]:
                    raise ValueError(f"Source archive member SHA-256 mismatch: {info.filename}")
                extracted[source_key] = data
    except (zipfile.BadZipFile, zlib.error, RuntimeError, OSError) as error:
        raise ValueError(f"Invalid source archive: {error}") from error
    if _build_archive_bytes(extracted) != archive_bytes:
        raise ValueError("Source archive bytes are not canonical deterministic ZIP_STORED output")


def write_source_archive(directory, source_bytes):
    archive_path = Path(directory) / SOURCE_ARCHIVE
    members = {
        source_key: {
            "archiveMember": archive_member_name(source_key),
            "sha256": sha256_bytes(source_bytes[source_key]),
            "bytes": len(source_bytes[source_key]),
        }
        for source_key in sorted(source_bytes)
    }
    payload = _build_archive_bytes(source_bytes)
    fd = os.open(archive_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(payload)
    os.chmod(archive_path, 0o600)
    archive_bytes = read_source_bytes(archive_path, owner_only=True)
    _validate_archive_bytes(archive_bytes, members)
    return sha256_bytes(archive_bytes), members


def _verify_lineage_archive_bindings(target_lineage, procedure_lineage, members):
    if not isinstance(target_lineage, dict):
        raise ValueError("targetLineage must be an object")
    target_review_key = str(TARGET_REVIEW)
    if target_review_key in members:
        if target_lineage.get("source") != target_review_key:
            raise ValueError("targetLineage source must bind TARGET_REVIEW")
        if target_lineage.get("sha256") != members[target_review_key]["sha256"]:
            raise ValueError("targetLineage sha256 disagrees with sourceArchiveMembers")
        if target_lineage.get("archiveMember") != members[target_review_key]["archiveMember"]:
            raise ValueError("targetLineage archiveMember disagrees with sourceArchiveMembers")
    elif "sha256" in target_lineage or "archiveMember" in target_lineage:
        raise ValueError("targetLineage must not carry sha256 or archiveMember without TARGET_REVIEW")
    if not isinstance(procedure_lineage, dict):
        raise ValueError("procedureLineage must be an object")
    for role, expected_source in (
        ("historicalMaintenance", str(MAINTENANCE)),
        ("retirementProcedure", str(RETIREMENT_PROCEDURE)),
    ):
        entry = procedure_lineage.get(role)
        if not isinstance(entry, dict):
            raise ValueError(f"procedureLineage.{role} must be an object")
        if expected_source not in members:
            raise ValueError(f"Required source missing from sourceArchiveMembers: {expected_source}")
        if entry.get("source") != expected_source:
            raise ValueError(f"procedureLineage.{role} source must bind {expected_source}")
        if entry.get("sha256") != members[expected_source]["sha256"]:
            raise ValueError(f"procedureLineage.{role} sha256 disagrees with sourceArchiveMembers")
        if entry.get("archiveMember") != members[expected_source]["archiveMember"]:
            raise ValueError(f"procedureLineage.{role} archiveMember disagrees with sourceArchiveMembers")
    successor = procedure_lineage.get("successorMaintenance")
    if not isinstance(successor, dict):
        raise ValueError("procedureLineage.successorMaintenance must be an object")
    hop2_key = str(HOP_2_PROCEDURE)
    if hop2_key in members:
        if successor.get("source") != hop2_key:
            raise ValueError(f"procedureLineage.successorMaintenance source must bind {hop2_key}")
        if successor.get("sha256") != members[hop2_key]["sha256"]:
            raise ValueError("procedureLineage.successorMaintenance sha256 disagrees with sourceArchiveMembers")
        if successor.get("archiveMember") != members[hop2_key]["archiveMember"]:
            raise ValueError("procedureLineage.successorMaintenance archiveMember disagrees with sourceArchiveMembers")
    elif successor.get("sha256") is not None or successor.get("archiveMember") is not None:
        raise ValueError(
            "procedureLineage.successorMaintenance sha256 and archiveMember must be null without HOP_2_PROCEDURE"
        )


def _verify_per_hop_evidence_bindings(attempt_id, intended_hops, file_bytes, gates):
    """Audit that every hop binds distinct per-hop health and per-phase storage files."""
    for legacy in SHARED_LEGACY_EVIDENCE_FILES:
        if legacy in file_bytes:
            raise ValueError(f"Legacy shared evidence filename is forbidden: {legacy}")

    expected_outcomes = {}
    expected_pre_health = {}
    expected_post_health = {}
    expected_storage = {}
    seen_paths = set()
    hop_paths_map = {}

    for hop in intended_hops:
        from_minor = hop.get("from")
        to_minor = hop.get("to")
        if (
            not isinstance(from_minor, str)
            or not isinstance(to_minor, str)
            or re.fullmatch(r"[0-9]+\.[0-9]+", from_minor) is None
            or re.fullmatch(r"[0-9]+\.[0-9]+", to_minor) is None
            or from_minor == to_minor
        ):
            raise ValueError("Invalid hop minor pair in attempt.json intendedMinorHops")
        if "candidateTargetPatch" in hop:
            if not isinstance(hop["candidateTargetPatch"], str) or not hop["candidateTargetPatch"]:
                raise ValueError("Invalid candidateTargetPatch in attempt.json intendedMinorHops")
        elif not isinstance(hop.get("targetPatch"), str) or not hop["targetPatch"]:
            raise ValueError("Invalid targetPatch in attempt.json intendedMinorHops")

        paths = hop_evidence_paths(hop)
        suffix = f"{from_minor}-to-{to_minor}"
        hop_paths_map[suffix] = paths
        for key, filename in paths.items():
            if filename in SHARED_LEGACY_EVIDENCE_FILES:
                raise ValueError(f"Per-hop path {key} must not use legacy shared filename: {filename}")
            if filename in seen_paths:
                raise ValueError(f"Duplicate per-hop evidence path across hops or phases: {filename}")
            seen_paths.add(filename)

        expected_outcomes[paths["outcome"]] = (hop, paths)
        expected_pre_health[paths["preUpgradeHealth"]] = (hop, paths)
        expected_post_health[paths["postUpgradeHealth"]] = (hop, paths)
        expected_storage[paths["preHopStorage"]] = (hop, "before-hop")
        expected_storage[paths["postHopStorage"]] = (hop, "after-hop-before-uncordon")

    for prefix, label, expected_set in (
        ("minor-hop", "minor-hop", set(expected_outcomes)),
        ("pre-upgrade-health", "pre-upgrade-health", set(expected_pre_health)),
        ("post-upgrade-health", "post-upgrade-health", set(expected_post_health)),
        ("dynamic-storage-proof", "dynamic-storage-proof", set(expected_storage)),
    ):
        observed = {name for name in file_bytes if name.startswith(prefix) and name.endswith(".json")}
        if observed != expected_set:
            raise ValueError(f"{label} file set disagrees with attempt.json intendedMinorHops")

    for hop in intended_hops:
        paths = hop_evidence_paths(hop)
        from_minor = hop["from"]
        to_minor = hop["to"]
        expected_target_fields = unapproved_target_fields(hop)

        gate_name = paths["gate"]
        gate = gates[gate_name]
        if gate.get("fromMinor") != from_minor or gate.get("toMinor") != to_minor:
            raise ValueError(f"{gate_name} fromMinor/toMinor disagrees with attempt.json")
        pre_health_binding = gate.get("preUpgradeHealth")
        if not isinstance(pre_health_binding, dict) or pre_health_binding.get("record") != paths["preUpgradeHealth"]:
            raise ValueError(f"{gate_name} preUpgradeHealth must bind {paths['preUpgradeHealth']}")
        pre_storage_binding = gate.get("preHopStorage")
        if (
            not isinstance(pre_storage_binding, dict)
            or pre_storage_binding.get("record") != paths["preHopStorage"]
            or pre_storage_binding.get("fromMinor") != from_minor
            or pre_storage_binding.get("toMinor") != to_minor
            or pre_storage_binding.get("phase") != "before-hop"
        ):
            raise ValueError(f"{gate_name} preHopStorage must bind {paths['preHopStorage']} (before-hop)")

        outcome_name = paths["outcome"]
        outcome = _strict_json_object(file_bytes[outcome_name])
        if outcome.get("attemptId") != attempt_id:
            raise ValueError(f"{outcome_name} attemptId disagrees with attempt.json")
        if outcome.get("fromMinor") != from_minor or outcome.get("toMinor") != to_minor:
            raise ValueError(f"{outcome_name} fromMinor/toMinor disagrees with attempt.json")
        if outcome.get("approvedGateRecord") != gate_name:
            raise ValueError(f"{outcome_name} approvedGateRecord must bind {gate_name}")
        postflight = outcome.get("postflightEvidenceHashes")
        expected_postflight_keys = {paths["postUpgradeHealth"], paths["postHopStorage"]}
        if not isinstance(postflight, dict) or set(postflight) != expected_postflight_keys:
            raise ValueError(
                f"{outcome_name} postflightEvidenceHashes must bind {sorted(expected_postflight_keys)}"
            )
        post_storage_binding = outcome.get("postHopStorage")
        if (
            not isinstance(post_storage_binding, dict)
            or post_storage_binding.get("record") != paths["postHopStorage"]
            or post_storage_binding.get("fromMinor") != from_minor
            or post_storage_binding.get("toMinor") != to_minor
            or post_storage_binding.get("phase") != "after-hop-before-uncordon"
        ):
            raise ValueError(
                f"{outcome_name} postHopStorage must bind {paths['postHopStorage']} (after-hop-before-uncordon)"
            )

        for record_key, expected_phase in (
            ("preUpgradeHealth", "pre-upgrade"),
            ("postUpgradeHealth", "post-upgrade"),
        ):
            record_name = paths[record_key]
            record = _strict_json_object(file_bytes[record_name])
            if record.get("attemptId") != attempt_id:
                raise ValueError(f"{record_name} attemptId disagrees with attempt.json")
            if record.get("fromMinor") != from_minor or record.get("toMinor") != to_minor:
                raise ValueError(f"{record_name} fromMinor/toMinor disagrees with filename")
            if record.get("phase") != expected_phase:
                raise ValueError(f"{record_name} phase must be {expected_phase}")
            req = record.get("collectionRequirements")
            if not isinstance(req, dict) or req.get("phase") != expected_phase:
                raise ValueError(f"{record_name} collectionRequirements phase disagrees with filename")
            per_hop = req.get("perHopEvidence")
            if not isinstance(per_hop, list) or len(per_hop) != 1 or not isinstance(per_hop[0], dict):
                raise ValueError(f"{record_name} collectionRequirements perHopEvidence must scope only this hop")
            entry = per_hop[0]
            if entry.get("fromMinor") != from_minor or entry.get("toMinor") != to_minor:
                raise ValueError(f"{record_name} collectionRequirements hop disagrees with filename")
            for field, expected_value in expected_target_fields.items():
                if field not in entry or entry[field] != expected_value:
                    raise ValueError(f"{record_name} collectionRequirements {field} disagrees with attempt.json")

        for record_key, expected_phase in (
            ("preHopStorage", "before-hop"),
            ("postHopStorage", "after-hop-before-uncordon"),
        ):
            record_name = paths[record_key]
            record = _strict_json_object(file_bytes[record_name])
            if record.get("attemptId") != attempt_id:
                raise ValueError(f"{record_name} attemptId disagrees with attempt.json")
            if record.get("fromMinor") != from_minor or record.get("toMinor") != to_minor:
                raise ValueError(f"{record_name} fromMinor/toMinor disagrees with filename")
            if record.get("phase") != expected_phase:
                raise ValueError(f"{record_name} phase must be {expected_phase}")
            req = record.get("collectionRequirements")
            if not isinstance(req, dict) or req.get("phase") != expected_phase:
                raise ValueError(f"{record_name} collectionRequirements phase disagrees with filename")
            per_hop = req.get("perHopEvidence")
            if not isinstance(per_hop, list) or len(per_hop) != 1 or not isinstance(per_hop[0], dict):
                raise ValueError(f"{record_name} collectionRequirements perHopEvidence must scope only this hop")
            entry = per_hop[0]
            if entry.get("fromMinor") != from_minor or entry.get("toMinor") != to_minor:
                raise ValueError(f"{record_name} collectionRequirements hop disagrees with filename")
            for field, expected_value in expected_target_fields.items():
                if field not in entry or entry[field] != expected_value:
                    raise ValueError(f"{record_name} collectionRequirements {field} disagrees with attempt.json")
            phases = entry.get("phases")
            if (
                not isinstance(phases, dict)
                or set(phases) != {expected_phase}
                or not isinstance(phases[expected_phase], dict)
            ):
                raise ValueError(
                    f"{record_name} collectionRequirements phases must scope only {expected_phase}"
                )

    return hop_paths_map


def verify_source_archive(directory):
    """Read-only audit check for an immutable preparation source archive and its bindings."""
    directory = Path(directory)
    if any(ancestor.is_symlink() for ancestor in (directory, *directory.parents)):
        raise ValueError("Attempt directory must not be or traverse a symlink")
    try:
        dir_stat = directory.stat()
    except OSError as error:
        raise ValueError(f"Attempt directory is unreadable: {error}") from error
    if not stat.S_ISDIR(dir_stat.st_mode):
        raise ValueError("Attempt path must be a directory")
    if dir_stat.st_uid != os.getuid() or stat.S_IMODE(dir_stat.st_mode) != 0o700:
        raise ValueError("Attempt directory must be owner-only (0700)")
    try:
        entries = sorted(directory.iterdir(), key=lambda item: item.name)
    except OSError as error:
        raise ValueError(f"Attempt directory cannot be listed: {error}") from error
    file_bytes = {}
    for entry in entries:
        try:
            file_bytes[entry.name] = read_source_bytes(entry, owner_only=True)
        except OSError as error:
            raise ValueError(f"Attempt file unreadable: {entry.name}: {error}") from error
    for required in ("attempt.json", "SHA256SUMS", SOURCE_ARCHIVE):
        if required not in file_bytes:
            raise ValueError(f"Missing required attempt artifact: {required}")

    attempt = _strict_json_object(file_bytes["attempt.json"])
    attempt_id = attempt.get("attemptId")
    if not isinstance(attempt_id, str) or re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", attempt_id) is None:
        raise ValueError("attempt.json attemptId must be a valid attempt ID")
    if attempt.get("sourceArchive") != SOURCE_ARCHIVE:
        raise ValueError("attempt.json sourceArchive mismatch")
    archive_sha256 = attempt.get("sourceArchiveSha256")
    if not _is_sha256_hex(archive_sha256):
        raise ValueError("attempt.json sourceArchiveSha256 must be a valid SHA-256 digest")
    evidence_hashes = attempt.get("evidenceHashes")
    if not isinstance(evidence_hashes, dict) or not evidence_hashes:
        raise ValueError("attempt.json evidenceHashes must be a non-empty object")
    members = attempt.get("sourceArchiveMembers")
    if not isinstance(members, dict) or not members:
        raise ValueError("attempt.json sourceArchiveMembers must be a non-empty object")
    if set(members) != set(evidence_hashes):
        raise ValueError("sourceArchiveMembers keys must exactly match evidenceHashes")
    for source_key, entry in members.items():
        if (
            not isinstance(source_key, str)
            or not source_key
            or source_key == "."
            or "\\" in source_key
            or source_key.startswith("/")
            or ".." in Path(source_key).parts
            or Path(source_key).as_posix() != source_key
        ):
            raise ValueError(f"Invalid source key in sourceArchiveMembers: {source_key!r}")
        if not _is_sha256_hex(evidence_hashes[source_key]):
            raise ValueError(f"Invalid evidenceHashes digest for {source_key}")
        if not isinstance(entry, dict) or set(entry) != {"archiveMember", "sha256", "bytes"}:
            raise ValueError(f"Invalid sourceArchiveMembers entry for {source_key}")
        if entry["archiveMember"] != archive_member_name(source_key):
            raise ValueError(f"Invalid archiveMember path for {source_key}")
        if entry["sha256"] != evidence_hashes[source_key]:
            raise ValueError(f"sourceArchiveMembers sha256 disagrees with evidenceHashes for {source_key}")
        if type(entry["bytes"]) is not int or entry["bytes"] < 0:
            raise ValueError(f"Invalid byte length in sourceArchiveMembers for {source_key}")

    _verify_lineage_archive_bindings(attempt.get("targetLineage"), attempt.get("procedureLineage"), members)

    archive_bytes = file_bytes[SOURCE_ARCHIVE]
    if sha256_bytes(archive_bytes) != archive_sha256:
        raise ValueError("preparation-sources.zip SHA-256 disagrees with attempt.json sourceArchiveSha256")
    _validate_archive_bytes(archive_bytes, members)

    intended_hops = attempt.get("intendedMinorHops")
    if not isinstance(intended_hops, list) or not intended_hops:
        raise ValueError("attempt.json intendedMinorHops must be a non-empty list")
    expected_gates = {}
    hop2_mode = str(TARGET_REVIEW) not in members
    for hop in intended_hops:
        if not isinstance(hop, dict) or not isinstance(hop.get("from"), str) or not isinstance(hop.get("to"), str):
            raise ValueError("Invalid hop entry in attempt.json intendedMinorHops")
        gate_name = f"hop-gate-{hop['from']}-to-{hop['to']}.json"
        if gate_name in expected_gates:
            raise ValueError(f"Duplicate hop entry in attempt.json intendedMinorHops: {gate_name}")
        expected_target_lineage = dict(attempt["targetLineage"])
        if not hop2_mode and "selectionField" in hop:
            if not isinstance(hop["selectionField"], str) or not hop["selectionField"]:
                raise ValueError(f"Invalid selectionField in attempt.json intendedMinorHops for {gate_name}")
            expected_target_lineage["selectionField"] = hop["selectionField"]
        expected_gates[gate_name] = expected_target_lineage
    observed_gates = {name for name in file_bytes if name.startswith("hop-gate") and name.endswith(".json")}
    if observed_gates != set(expected_gates):
        raise ValueError("hop-gate file set disagrees with attempt.json intendedMinorHops")
    parsed_gates = {}
    for gate_name, expected_target_lineage in sorted(expected_gates.items()):
        gate = _strict_json_object(file_bytes[gate_name])
        if gate.get("attemptId") != attempt_id:
            raise ValueError(f"{gate_name} attemptId disagrees with attempt.json")
        if gate.get("sourceArchive") != SOURCE_ARCHIVE:
            raise ValueError(f"{gate_name} sourceArchive mismatch")
        if gate.get("sourceArchiveSha256") != archive_sha256:
            raise ValueError(f"{gate_name} sourceArchiveSha256 disagrees with attempt.json")
        if gate.get("sourceArchiveMembers") != members:
            raise ValueError(f"{gate_name} sourceArchiveMembers disagrees with attempt.json")
        if gate.get("evidenceHashes") != evidence_hashes:
            raise ValueError(f"{gate_name} evidenceHashes disagrees with attempt.json")
        _verify_lineage_archive_bindings(gate.get("targetLineage"), gate.get("procedureLineage"), members)
        if gate.get("targetLineage") != expected_target_lineage:
            raise ValueError(f"{gate_name} targetLineage disagrees with attempt.json")
        if gate.get("procedureLineage") != attempt.get("procedureLineage"):
            raise ValueError(f"{gate_name} procedureLineage disagrees with attempt.json")
        parsed_gates[gate_name] = gate

    per_hop_evidence_paths = _verify_per_hop_evidence_bindings(
        attempt_id, intended_hops, file_bytes, parsed_gates,
    )

    try:
        sums_lines = file_bytes["SHA256SUMS"].decode("utf-8").splitlines()
    except UnicodeError as error:
        raise ValueError(f"SHA256SUMS is not valid UTF-8: {error}") from error
    if not sums_lines:
        raise ValueError("SHA256SUMS is empty")
    sums = {}
    for line in sums_lines:
        if re.fullmatch(r"[0-9a-f]{64}  [A-Za-z0-9][A-Za-z0-9._-]*", line) is None:
            raise ValueError(f"Malformed SHA256SUMS line: {line!r}")
        digest, name = line.split("  ", 1)
        if name == "SHA256SUMS" or name in sums:
            raise ValueError(f"Invalid or duplicate SHA256SUMS entry: {name}")
        sums[name] = digest
    expected_checksummed = set(file_bytes) - {"SHA256SUMS"}
    if set(sums) != expected_checksummed:
        raise ValueError("SHA256SUMS file set disagrees with attempt directory contents")
    if sums.get(SOURCE_ARCHIVE) != archive_sha256:
        raise ValueError("SHA256SUMS source archive digest disagrees with sourceArchiveSha256")
    for name, expected_digest in sums.items():
        if sha256_bytes(file_bytes[name]) != expected_digest:
            raise ValueError(f"SHA256SUMS digest mismatch for {name}")

    return {
        "sourceArchive": SOURCE_ARCHIVE,
        "sourceArchiveSha256": archive_sha256,
        "memberCount": len(members),
        "verifiedFiles": sorted(sums),
        "perHopEvidencePaths": per_hop_evidence_paths,
    }


def unapproved_target_fields(hop):
    if "candidateTargetPatch" in hop:
        return {"candidateTargetPatch": hop["candidateTargetPatch"], "exactTargetPatch": None}
    return {"datedSelectedTargetPatch": hop["targetPatch"]}


def collection_requirements(name, hops, *, phase=None):
    """Make missing collection scope reviewable without inventing observations."""
    per_hop = [{"fromMinor": hop["from"], "toMinor": hop["to"],
                **unapproved_target_fields(hop), "acceptedTargetPatch": None,
                "evidenceSha256": None, "verificationResult": "not-run"} for hop in hops]
    common = {"instructionsOnly": True, "freshEvidenceRequiredForEveryHop": True,
              "perHopEvidence": per_hop}
    if name == "preflight.json":
        return {**common, "liveComponentVersions": None, "acceptedExecutionIdentitiesSha256": None,
                "versionSkewResult": "not-run", "kubeadmPlanResult": "not-run",
                "requiredChecks": [
                    "fresh API/control-plane, kubelet, kubeadm, kubectl, runtime, CNI and kube-proxy versions",
                    "current supported exact sequential target patch and target-minor release/upgrade instructions",
                    "exact binary/package version and SHA-256, repository/source verification and image digests",
                    "live kubeadm plan/preflight command versions, exits, warnings and accountable blocker dispositions",
                    "never skip preflight errors; installed package, repository or binary changes remain gated mutations",
                    "explicit component version-skew compliance before and after the hop",
                ]}
    if name == "external-etcd-recovery-point.json":
        return {**common, "sourceEndpoint": "192.168.1.30:2379", "sourceMemberCensusSha256": None,
                "snapshotIntegrityEvidenceSha256": None, "immutableValidatorReadbackSha256": None,
                "signedSourceComparisonSha256": None,
                "requiredChecks": [
                    "fresh post-retirement external-etcd endpoint/member health and alarm checks",
                    "fresh snapshot integrity/status using the matching etcd tools; never copy the live data directory",
                    "encrypted access-controlled immutable off-node object and independent exact-version checksum readback",
                    "signed snapshot/source revision, key count, native hash and approved non-secret canary digests",
                    "bind matching node/configuration inventory and isolated restore to this recovery point",
                ]}
    if name == "external-etcd-isolated-restore.json":
        return {**common, "sourceRecoveryPointSha256": None, "isolationEvidenceSha256": None,
                "comparisonEvidenceSha256": None, "signedCleanupEvidenceSha256": None,
                "requiredChecks": [
                    "distinct isolated target/member with no network path to the production source",
                    "restore the independently read-back snapshot; require target member health and integrity",
                    "match the signed source revision, key count, native hash and approved non-secret canaries",
                    "preserve revision for rehearsal comparison; production revision bump/watch-cache decisions belong to the approved recovery procedure",
                    "signed target cleanup and absence evidence; incomplete or unknown cleanup closes acceptance",
                ]}
    if name == "node-recovery-bundle.json":
        return {**common, "sourceRecoveryPointSha256": None, "matchingConfigurationCensusSha256": None,
                "immutableValidatorReadbackSha256": None, "testedRecoveryProcedureSha256": None,
                "requiredCoverage": ["kubeadm configuration", "static-pod manifests", "PKI/certificates/key material",
                                     "kubelet configuration", "installed binary/package and repository state"],
                "requiredChecks": [
                    "fresh post-retirement matching node/configuration census with owner/mode-preserving per-file checksums",
                    "encrypted access-controlled off-node archive and independent immutable readback with matching checksums",
                    "tested file/key recovery preserving numeric owner/group, modes and all inventoried content",
                    "record accountable recovery procedure, custody and scoped limitations; full OS reconstruction is not an added immediate gate",
                    "keep archive contents, private keys, certificates, kubeconfig and credentials outside Git",
                ]}
    if name == "api-addon-compatibility.json":
        return {**common, "minimumComponents": list(COMPATIBILITY_COMPONENTS),
                "additionalInstalledOperatorsAddonsAndWebhooks": None,
                "completeLiveAndDesiredInventoryEstablished": False,
                "requiredChecks": [
                    "fresh post-retirement census of live and all desired sources, including non-Helm resources and hooks",
                    "deprecated/removed API scans for all served-version clients and exact target schemas",
                    "field/schema/semantic checks, CRD stored/storage versions and conversion/admission dependencies",
                    "primary-source support and exact target-runtime clearance for every installed component",
                    "KubeSphere runtime, blocking admission dependencies and public route absent; qualified owner for retained/replaced dependencies",
                    "complete finding dispositions; version presence or a partial fixture cannot clear compatibility",
                ], "componentResults": {component: {"installedVersion": None, "qualifiedOwner": None,
                    "primarySourceEvidenceSha256": None, "targetRuntimeEvidenceSha256": None,
                    "verificationResult": "not-run"} for component in COMPATIBILITY_COMPONENTS}}
    if name in ("pre-upgrade-health", "post-upgrade-health"):
        health_phase = name.removesuffix("-health")
        return {**common, "phase": health_phase, "workloads": {workload: {**requirements,
                    "ownerApprovedExpectationSha256": None, "resourceUidAndPvcBindingCensusSha256": None,
                    "versionsAndImageDigestsSha256": None, "nativeHealthEvidenceSha256": None,
                    "authenticatedSmokeEvidenceSha256": None, "verificationResult": "not-run"}
                    for workload, requirements in PROTECTED_WORKLOAD_CHECKS.items()},
                "additionalWorkloadsFromFreshOutageCensus": None,
                "preOutageBaselineSha256": None,
                "requiredChecks": ["compare concrete resource/PVC identities, readiness and data health before/after",
                    "record every workload outcome and approved recovery outcome if needed; retain no credentials or payloads"]}
    if name == "dynamic-storage-proof":
        if phase not in STORAGE_PHASES:
            raise ValueError(f"Unsupported storage proof phase: {phase!r}")
        return {**common, "phase": phase, "perHopEvidence": [
                    {**entry, "requiredDynamicStorageClassesFromFreshCensus": None,
                     "phases": {phase: {"evidenceSha256": None, "capturedAt": None,
                                         "verificationResult": "not-run", "providerCleanupEstablished": False}}}
                    for entry in per_hop],
                "requiredDynamicStorageClassesFromFreshCensus": None,
                "requiredChecks": ["scheduler-managed disposable PVC/pod for every required dynamic StorageClass",
                    "provision, non-secret write, independent read, deletion and direct provider-volume absence",
                    "record PVC/PV UIDs, provider handle, timestamps and command exits",
                    "before hop and after hop while cordoned; approved tolerations and WaitForFirstConsumer scheduling",
                    "explicit Retain-class provider cleanup; preserve all workload PVCs"]}
    return {}


def transition_requirements(hop):
    """Reserve independent transition evidence after each hop's signed gate."""
    paths = hop_evidence_paths(hop)
    return {
        "fromMinor": hop["from"], "toMinor": hop["to"],
        **unapproved_target_fields(hop), "acceptedTargetPatch": None,
        "approvedGateRecord": paths["gate"], "approvedGateSha256": None,
        "approvedSuccessorProcedureSha256": None, "accountableStopRecoveryDecisionSha256": None,
        "verificationResult": "not-run", "terminalSuccessEstablished": False,
        "quiesce": {"state": "not-started", "startedAt": None, "finishedAt": None,
                    "allTrackedWorkflowsTerminal": None, "freshOutageCensusSha256": None,
                    "ownerApprovedPausedStateExpectationsSha256": None, "evidenceSha256": None},
        "cordon": {"state": "not-started", "startedAt": None, "finishedAt": None,
                   "observedUnschedulable": None, "nodeUid": None, "evidenceSha256": None},
        "drain": {"state": "not-started", "startedAt": None, "finishedAt": None,
                  "exitCode": None, "approvedExceptions": None, "evidenceSha256": None},
        "requiredOrder": ["verify this hop's signed-open gate", "terminal approved quiesce and workflows",
                          "observe node1 spec.unschedulable=true", "terminal drain exit 0",
                          "begin this hop's control-plane upgrade"],
        "alreadyPausedWorkloads": "Require fresh approved paused-state evidence; a prior hop's transition is insufficient",
    }


def prepare(
    project_root,
    evidence_root,
    attempt_id,
    operator,
    backup_bundle=None,
    *,
    hop1_closeout=None,
    procedure_trust=None,
    candidate_target=None,
):
    project_root = project_root.resolve()
    evidence_root = evidence_root.resolve()
    if evidence_root == project_root or project_root in evidence_root.parents:
        raise ValueError("Full attempt evidence must be outside the repository")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", attempt_id):
        raise ValueError("Attempt ID must use lowercase letters, digits and hyphens")
    hop2_only = any(value is not None for value in (hop1_closeout, procedure_trust, candidate_target))
    if hop2_only and not (
        hop1_closeout is not None and procedure_trust is not None
        and isinstance(candidate_target, str) and re.fullmatch(r"v1\.36\.(?:0|[1-9][0-9]*)", candidate_target)
    ):
        raise ValueError("Hop 2 preparation requires the signed Hop 1 closeout, trust file and candidate v1.36 patch")
    backup_bundle = backup_bundle.resolve() if backup_bundle is not None else None
    hop1_closeout = hop1_closeout.resolve() if hop1_closeout is not None else None
    directory = evidence_root / "evidence/epic-4/4-1" / attempt_id
    resolved_directory = directory.resolve()
    if not resolved_directory.is_relative_to(evidence_root):
        raise ValueError("Attempt directory must stay inside the evidence root")
    for protected in (backup_bundle, hop1_closeout):
        if protected is not None and any(
            target == protected or protected in target.parents
            for target in (evidence_root, resolved_directory)
        ):
            raise ValueError("Preparation must not write into a source evidence directory")
    now = datetime.now(timezone.utc)
    captured_at = now.isoformat(timespec="seconds").replace("+00:00", "Z")
    # Resolve every required input before allocating an immutable attempt.
    source_files = SOURCE_FILES
    if hop2_only:
        source_files = tuple(path for path in SOURCE_FILES if path != TARGET_REVIEW) + (
            HOP_2_PROCEDURE, HOP_1_CLOSEOUT_VERIFIER,
        )
    source_bytes = {str(path): read_source_bytes(project_root / path) for path in source_files}
    evidence_hashes = {name: sha256_bytes(content) for name, content in source_bytes.items()}
    previous_hop = None
    target_lineage = {"currencyValidation": "not-validated",
                      "compatibilityValidation": "not-validated", "executionPinsAccepted": False}
    if hop2_only:
        closeout = verify_hop1_closeout(hop1_closeout, procedure_trust, now)
        if not closeout["passed"]:
            raise ValueError("Signed Hop 1 closeout refused: " + ", ".join(closeout["blockingReasons"]))
        outcome_record = "minor-hop-1.34-to-1.35.json"
        health_record = "post-upgrade-health.json"
        outcome = closeout["acceptedOutcome"]
        previous_hop = {
            "outcomeRecord": outcome_record,
            "acceptedOutcomeSha256": closeout["records"][outcome_record]["sha256"],
            "healthRecord": health_record,
            "acceptedHealthSha256": closeout["records"][health_record]["sha256"],
            "acceptance": "verified-historical-closeout",
            "actualResultingComponentVersions": outcome["versions"],
        }
        baseline = {"version": outcome["targetVersion"], "capturedAt": outcome["recordedAt"],
                    "source": outcome_record, "sha256": previous_hop["acceptedOutcomeSha256"], "fresh": False}
        hops = [{"from": "1.35", "to": "1.36", "candidateTargetPatch": candidate_target}]
        target_lineage.update(source="operator-supplied candidate", candidateTargetPatch=candidate_target)
    else:
        hops, reviewed_at = selected_hops(source_bytes[str(TARGET_REVIEW)], now)
        target_lineage.update(source=str(TARGET_REVIEW), sha256=evidence_hashes[str(TARGET_REVIEW)],
                              archiveMember=archive_member_name(TARGET_REVIEW),
                              checkedAt=reviewed_at)
        baseline = {"version": "v1.34.9", "capturedAt": "2026-09-28T12:51:19Z",
                    "source": str(BASELINE), "fresh": False}
    procedure_lineage = {
        "historicalMaintenance": {"source": str(MAINTENANCE), "sha256": evidence_hashes[str(MAINTENANCE)],
                                  "archiveMember": archive_member_name(MAINTENANCE),
                                  "approval": "not-validated", "supersededForExecution": True},
        "retirementProcedure": {"source": str(RETIREMENT_PROCEDURE),
                                "sha256": evidence_hashes[str(RETIREMENT_PROCEDURE)],
                                "archiveMember": archive_member_name(RETIREMENT_PROCEDURE),
                                "acceptance": "not-validated"},
        "successorMaintenance": {"state": "blocked-until-accepted-retirement-and-fresh-census",
                                 "sha256": None, "archiveMember": None, "approval": "not-approved"},
    }
    if hop2_only:
        procedure_lineage["successorMaintenance"] = {
            "state": "candidate-bytes-recorded", "source": str(HOP_2_PROCEDURE),
            "sha256": evidence_hashes[str(HOP_2_PROCEDURE)],
            "archiveMember": archive_member_name(HOP_2_PROCEDURE), "approval": "not-validated",
        }
    status_path = ARTIFACTS / "sprint-status.yaml"
    status = story_status(project_root / status_path, source_bytes[str(status_path)].decode("utf-8"))
    inputs = [inspect_record(backup_bundle, name, now) for name in PROOF_FILES]
    validation = inspect_record(backup_bundle, VALIDATION_FILE, now)
    checks = [
        {"condition": "story-4.0-done", "result": "pass" if status == "done" else "fail",
         "observedStatus": status},
        {"condition": "administrator-signed-backup-gate-and-three-proofs",
         "result": "not-validated", "localInputInventory": inputs,
         "missingInputs": [item["relativePath"] for item in inputs if not item["present"]],
         "unsignedInputs": [item["relativePath"] for item in inputs
                            if item["present"] and not item["signaturePresent"]],
         "unexpiredTimestampNotEstablished": [item["relativePath"] for item in inputs
                                              if not item.get("unexpiredTimestamp")],
         "offNodeReadback": "not-run", "immutableObjectProperties": "not-validated",
         "checksumMatch": "not-validated"},
        {"condition": "administrator-signed-passing-final-validation-with-exact-gate-manifest-bindings",
         "result": "not-validated", "localInputInventory": validation,
         "finalValidationGateManifestBinding": "not-validated",
         "requiredValidationBindings": ["backup-gate SHA-256", "evidence-manifest SHA-256",
                                        "recovery ID", "policy SHA-256"],
         "validationFreshness": "not-validated against signed policy and proof/gate expiry"},
        {"condition": "window-outage-and-owner-approval", "result": "not-approved"},
        {"condition": "fresh-external-etcd-snapshot-and-isolated-restore", "result": "not-run"},
        {"condition": "encrypted-off-node-node-recovery-bundle-and-tested-recovery",
         "result": "not-run"},
        {"condition": "sequential-live-preflight-supported-patch-api-addon-compatibility",
         "result": "not-run"},
        {"condition": "functional-storage-probe-for-every-required-class", "result": "not-run"},
        {"condition": "accepted-4.27-signed-retirement-preservation-and-private-native-access",
         "result": "not-validated", "statusIsAcceptance": False,
         "required": ["signed exact retirement and workload/PVC preservation outcome accepted",
                      "current independent private native-access proof",
                      "KubeSphere runtime, blocking admission dependencies and public route absent",
                      "every retained or replaced dependency has a qualified named owner"]},
        {"condition": "fresh-post-retirement-recovery-and-configuration-census",
         "result": "not-run", "required": ["fresh external-etcd point and matching isolated restore",
             "matching encrypted off-node node/configuration inventory and tested recovery",
             "fresh signed 4.0 proof/final validation and independent immutable-object readback"],
         "historicalBackupsSuffice": False},
        {"condition": "exact-successor-maintenance-procedure-and-outage-approval",
         "result": "not-approved", "required": ["accepted 4.27 and fresh remaining controller/admission/outage census",
             "derive successor while preserving historical MAINTENANCE.md bytes and hash",
             "clear remaining API/add-on/admission blockers, Forgejo consistency and authenticated smoke expectations",
             "bind exact successor SHA-256 and accountable stop/recovery/outage approval to each signed hop gate"]},
        {"condition": "fresh-per-hop-target-currency-and-compatibility",
         "result": "not-validated", "required": ["current supported exact patch and Rancher import compatibility",
             "fresh release/security review, binary/package checksums and image digests",
             "fresh live source versions, version skew and sequential kubeadm plan/preflight"]},
        {"condition": "fresh-authenticated-protected-workload-health", "result": "not-run",
         "requiredWorkloads": ["keycloak", "openbao", "memories", "forgejo", "forgejo-runner"],
         "required": "fresh authenticated native health and approved smoke expectations before each hop"},
    ]
    if hop2_only:
        checks.extend((
            {"condition": "qualified-production-calico-and-velero-postflight", "result": "not-run",
             "required": ["passing production Calico postflight", "separate Velero approval and passing postflight",
                          "approved OpenEBS LocalPV disposition for the exact target"]},
            {"condition": "new-recovery-preflight-and-approval-after-first-hop", "result": "not-run",
             "required": ["fresh Story 4.0 validation and independent readback after production add-on changes",
                          "fresh etcd and node recovery, current live source identity and private native access",
                          "exact target plan, complete compatibility, separate V3 and Hop 2 approval"]},
        ))
    if directory.exists() or directory.is_symlink():
        raise ValueError("An attempt already exists; create a new attempt ID")
    for ancestor in [directory, *directory.parents]:
        if ancestor == evidence_root.parent:
            break
        if ancestor.is_symlink():
            raise ValueError("Evidence directories must not be symlinks")
        if ancestor.exists() and (ancestor.stat().st_uid != os.getuid()
                                 or stat.S_IMODE(ancestor.stat().st_mode) & 0o077):
            raise ValueError("Evidence directories must be owner-only and owned by the operator")
    # Every new directory is private even with a permissive caller umask.
    created_parents = []
    staging = None
    published = False
    old_umask = os.umask(0o077)
    try:
        to_create = []
        cursor = directory.parent
        while not cursor.exists():
            to_create.append(cursor)
            cursor = cursor.parent
        for parent in reversed(to_create):
            parent.mkdir(mode=0o700)
            os.chmod(parent, 0o700)
            created_parents.append(parent)
        staging = Path(tempfile.mkdtemp(prefix=f".{attempt_id}.staging-", dir=directory.parent))
        os.chmod(staging, 0o700)
        source_archive_sha256, source_archive_members = write_source_archive(staging, source_bytes)
        base = {"schemaVersion": 1, "storyId": STORY_41, "attemptId": attempt_id,
                "recordedAt": captured_at, "classification": "sanitized preparation",
                "signed": False, "mutationAuthorized": False, "liveEvidenceCollected": False}
        approval = {"state": "not-approved", "approver": None, "windowStart": None,
                    "windowEnd": None, "incidentChannel": None, "incidentCommander": None,
                    "rollbackOwner": None, "workloadOwners": {}, "outageAcknowledgements": []}
        write_record(staging, "attempt.json", {
            **base, "operator": operator, "approval": approval, "evidenceHashes": evidence_hashes,
            "sourceArchive": SOURCE_ARCHIVE, "sourceArchiveSha256": source_archive_sha256,
            "sourceArchiveMembers": source_archive_members,
            "context": "jpiquot@local", "node": "node1", "liveSourceVersion": None,
            "baseline": baseline,
            "intendedMinorHops": hops, "targetLineage": target_lineage,
            "procedureLineage": procedure_lineage,
            "hopChoice": ("remaining minor hop after verified closeout; candidate target needs current verification"
                          if hop2_only else
                          "dated retained two-hop selection; subject to fresh currency, compatibility and approval"),
            "additionalHops": "No automatic chain; accept first-hop outcome and refresh every gate before second hop",
            "selectedBackupBundle": str(backup_bundle) if backup_bundle else None,
            "fullLogsAndRecoveryMaterial": "not-created",
        })
        write_record(staging, "gate-validation.json", {
            **base, "gateState": "closed", "verificationResult": "blocked",
            "preparationOnly": True, "checks": checks,
            "signature": "pending Administrator; no signing performed",
            "reason": "Local preparation cannot establish live, provider, signature or approval gates",
        })
        for name in OPERATIONAL_FILES:
            write_record(staging, name, {
                **base, "verificationResult": "not-run", "status": "pending-live-execution",
                "reason": "Operational evidence is unavailable during local-only preparation",
                "collectionRequirements": collection_requirements(name, hops),
            })
        for index, hop in enumerate(hops):
            hop_paths = hop_evidence_paths(hop)
            previous = hops[index - 1] if index else None
            prerequisites = {check["condition"]: check["result"] for check in checks}
            target_fields = {"exactTargetPatch": hop.get("targetPatch")}
            hop_target_lineage = target_lineage.copy()
            hop_previous = previous_hop
            if hop2_only:
                target_fields["candidateTargetPatch"] = candidate_target
                prerequisites["accepted-first-hop-outcome"] = "verified-historical-closeout"
            else:
                hop_target_lineage["selectionField"] = hop["selectionField"]
            if previous:
                prerequisites["accepted-first-hop-outcome"] = "not-accepted"
                prerequisites["new-recovery-preflight-and-approval-after-first-hop"] = "not-run"
                hop_previous = {
                    "outcomeRecord": hop_evidence_paths(previous)["outcome"],
                    "acceptedOutcomeSha256": None, "acceptance": "not-validated",
                    "actualResultingComponentVersions": None,
                }
            for record_key, req_name, health_phase in (
                ("preUpgradeHealth", "pre-upgrade-health", "pre-upgrade"),
                ("postUpgradeHealth", "post-upgrade-health", "post-upgrade"),
            ):
                write_record(staging, hop_paths[record_key], {
                    **base, "fromMinor": hop["from"], "toMinor": hop["to"], "phase": health_phase,
                    "verificationResult": "not-run", "status": "pending-live-execution",
                    "reason": "Operational evidence is unavailable during local-only preparation",
                    "collectionRequirements": collection_requirements(req_name, [hop]),
                })
            for record_key, storage_phase in (
                ("preHopStorage", "before-hop"),
                ("postHopStorage", "after-hop-before-uncordon"),
            ):
                write_record(staging, hop_paths[record_key], {
                    **base, "fromMinor": hop["from"], "toMinor": hop["to"], "phase": storage_phase,
                    "verificationResult": "not-run", "status": "pending-live-execution",
                    "reason": "Operational evidence is unavailable during local-only preparation",
                    "collectionRequirements": collection_requirements(
                        "dynamic-storage-proof", [hop], phase=storage_phase,
                    ),
                })
            write_record(staging, hop_paths["gate"], {
                **base, "gateState": "closed", "verificationResult": "blocked",
                "fromMinor": hop["from"], "toMinor": hop["to"], **target_fields,
                "liveSourceVersion": None, "targetLineage": hop_target_lineage,
                "procedureLineage": procedure_lineage, "evidenceHashes": evidence_hashes,
                "sourceArchive": SOURCE_ARCHIVE, "sourceArchiveSha256": source_archive_sha256,
                "sourceArchiveMembers": source_archive_members,
                "prerequisites": prerequisites,
                "refreshRequirements": list(prerequisites), "freshPrerequisiteRecordHashes": None,
                "preUpgradeHealth": {"record": hop_paths["preUpgradeHealth"], "sha256": None,
                                     "verificationResult": "not-run"},
                "preHopStorage": {"record": hop_paths["preHopStorage"], "fromMinor": hop["from"],
                                  "toMinor": hop["to"], "phase": "before-hop", "evidenceSha256": None,
                                  "verificationResult": "not-run"},
                "previousHop": hop_previous,
                "approval": approval, "signature": "not-created",
            })
            write_record(staging, hop_paths["outcome"], {
                **base, "verificationResult": "not-run", "fromMinor": hop["from"], "toMinor": hop["to"],
                **target_fields, "commands": [], "resultingComponentVersions": None,
                "approvedGateRecord": hop_paths["gate"], "approvedGateSha256": None,
                "approvedSuccessorMaintenanceSha256": None,
                "maintenanceTransition": {"record": "maintenance-transition.json", "fromMinor": hop["from"],
                                          "toMinor": hop["to"], "recordSha256": None, "entrySha256": None,
                                          "verificationResult": "not-run", "terminalSuccessEstablished": False},
                "postflightEvidenceHashes": {
                    hop_paths["postUpgradeHealth"]: None,
                    hop_paths["postHopStorage"]: None,
                },
                "postHopStorage": {"record": hop_paths["postHopStorage"], "fromMinor": hop["from"],
                                   "toMinor": hop["to"], "phase": "after-hop-before-uncordon",
                                   "evidenceSha256": None, "verificationResult": "not-run"},
                "preUncordonRequirements": {
                    "instructionsOnly": True, "verificationResult": "not-run", "acceptedEvidenceSha256": None,
                    "uncordonAuthorized": False,
                    "requiredChecks": ["API ready and node1 Ready", "healthy CNI, DNS, add-ons and operators",
                        "cleared target API/deprecation scan", "healthy external etcd", "component version-skew compliance",
                        "fresh cordoned-node dynamic-storage provision/write/read/delete and provider cleanup",
                        "protected workload health or approved paused-state expectations; any unhealthy workload stops the next hop"],
                },
            })
        write_record(staging, "maintenance-transition.json", {
            **base, "verificationResult": "not-run",
            "perHopTransitions": [transition_requirements(hop) for hop in hops],
            "collectionRequirements": {
                "instructionsOnly": True, "freshEvidenceRequiredForEveryHop": True,
                "approvedSuccessorProcedureSha256": None,
                "requiredTerminalStates": ["approved application quiesce and every tracked workflow terminal",
                    "independently observed node1 spec.unschedulable=true",
                    "drain terminal exit 0 with exact approved exceptions"],
                "requiredChecks": ["bind each transition entry to its own signed-open hop gate and exact approved procedure",
                    "record command/tool versions, exits, independent observations and terminal timestamps in encrypted evidence",
                    "establish ordered terminal success after that hop gate and before that hop's kubeadm command",
                    "do not reuse first-hop transitions or storage probes to clear a later hop"],
                "accountableStopRecoveryDecisionSha256": None,
                "stopOn": ["pending, failed or ambiguous transition", "any failed or stale hop prerequisite",
                    "unhealthy API, node, CNI, DNS, storage, etcd or protected workload after a hop"],
                "recovery": "Stop, preserve diagnostics and follow the exact approved control-plane/etcd/workload procedure; no kubeadm downgrade or PVC replacement",
            },
        })
        write_record(staging, "upgrade-result.json", {
            **base, "verificationResult": "blocked", "state": "blocked-before-mutation",
            "complete": False, "supportedVersionEstablished": False,
            "actualFinalComponentVersions": None, "executedMinorHops": [],
            **({"previousHop": previous_hop} if hop2_only else {}),
            "workloadOutcomes": {name: "not-run" for name in PROTECTED_WORKLOAD_CHECKS},
            "additionalWorkloadOutcomesFromFreshCensus": None,
            "collectionRequirements": {
                "instructionsOnly": True, "signedSanitizedSummarySha256": None,
                "requiredChecks": ["actual final server/node, kubeadm, kubelet, kubectl, runtime and workload versions",
                    "accepted sequential hop records and complete pre-uncordon results",
                    "every protected and additionally discovered workload outcome, approved restore outcome and remaining incident",
                    "Administrator-signed result and sanitized summary; only supported actual versions and successful workload outcomes permit completion"],
            },
        })
        checksum_targets = sorted(
            (path for path in staging.iterdir() if path.name != "SHA256SUMS"),
            key=lambda item: item.name,
        )
        checksum_payload = "".join(
            f"{sha256_bytes(read_source_bytes(path, owner_only=True))}  {path.name}\n"
            for path in checksum_targets
        ).encode("utf-8")
        sums_path = staging / "SHA256SUMS"
        fd = os.open(sums_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(checksum_payload)
        os.chmod(sums_path, 0o600)
        verify_source_archive(staging)
        if directory.exists() or directory.is_symlink():
            raise ValueError("An attempt already exists; create a new attempt ID")
        os.rename(staging, directory)
        published = True
    except BaseException:
        if not published:
            if staging is not None and staging.exists():
                shutil.rmtree(staging, ignore_errors=True)
            for parent in reversed(created_parents):
                try:
                    parent.rmdir()
                except OSError:
                    break
        raise
    finally:
        os.umask(old_umask)
    return directory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--evidence-root", type=Path, default=Path.home() / "hexalith-upgrade-evidence")
    parser.add_argument("--attempt-id", default=datetime.now(timezone.utc).strftime("%Y%m%dt%H%M%Sz-preparation"))
    parser.add_argument("--operator", required=True, help="Preparation operator; this assigns no approval role")
    parser.add_argument("--backup-bundle", type=Path, help="Selected local bundle to inventory; not proof validation")
    parser.add_argument("--hop1-closeout", type=Path, help="Signed local Hop 1 outcome and workload closeout")
    parser.add_argument("--procedure-trust", type=Path, help="Administrator trust file for hexalith-upgrade")
    parser.add_argument("--candidate-target", help="Candidate v1.36 patch for a dedicated Hop 2 preparation")
    args = parser.parse_args()
    try:
        result = prepare(
            args.project_root, args.evidence_root, args.attempt_id, args.operator, args.backup_bundle,
            hop1_closeout=args.hop1_closeout, procedure_trust=args.procedure_trust,
            candidate_target=args.candidate_target,
        )
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        parser.exit(2, f"Preparation refused: {error}\n")
    print(f"Preparation evidence: {result}\nMutation gate: closed; no operational command was run")


if __name__ == "__main__":
    main()
