#!/usr/bin/env python3
"""Offline Story 4.30 measurement preflight verifier, canonical freezer, and rehasher."""

from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
DEFAULT_MANIFEST = HERE / "attempt-manifest.draft.json"
DEFAULT_REPO_ROOT = HERE.parents[2]

TEMPLATE_PATH = "_bmad-output/specs/spec-identity-event-capture-lag-measurement/attempt-manifest.template.json"
REVIEWED_TEMPLATE_SHA256 = "sha256:e8df0abe16512ec393b6f71188c9d2629e278565cd6157b262f61f6413a668e3"
VERIFICATION_S414_PATH = (
    "_bmad-output/initiative-platform/walkthrough-s414-stage1-successor/"
    "custody/provisioning/verification.draft.json"
)
BUILD_RECEIPT_PATH = "infrastructure/identity-event-exporter/evidence/build-receipt.json"
EXPORTER_ARTIFACT_PATH = "infrastructure/identity-event-exporter/evidence/identity-event-exporter.pyz"
ISOLATED_PROFILE_PATH = "infrastructure/identity-event-exporter/evidence/isolated-offline.json"
STAGING_PROFILE_PATH = "infrastructure/identity-event-exporter/evidence/staging-intended.json"
OBSERVATIONS_PATH = "infrastructure/identity-event-exporter/evidence/observations.json"

# Independent review anchors. The accepted receipt binds the executable and
# both rendered profiles. The replay ledger is outside that receipt.
ACCEPTED_CANDIDATE_REVISION = "40e35a7a196b9178d38d519f34d9391cd03f052d"
ACCEPTED_LANDED_COMMIT = "622e08f957717e986a6c0f5659419ab8ef4e84bb"
ACCEPTED_RECEIPT_SHA256 = "sha256:7be31b9da2fa87fb84849ba42e336ac7986632b17255e551f27425c5e08a1946"
ACCEPTED_OBSERVATIONS_SHA256 = "sha256:755d0c9a6a14639924b3abe59e86b1f819cf1468207e0b12b696fa6f4a72517c"
# Story 4.14 custody/provisioning/review-index.json, verification.draft.json entry.
REVIEWED_S414_SHA256 = "sha256:9cac451954b76a8a53f685c97297d106c7aa707911b8d4be74cc28ea070c684b"

REQUIRED_PINNED_PATHS = (
    BUILD_RECEIPT_PATH,
    EXPORTER_ARTIFACT_PATH,
    ISOLATED_PROFILE_PATH,
    STAGING_PROFILE_PATH,
    OBSERVATIONS_PATH,
    TEMPLATE_PATH,
    VERIFICATION_S414_PATH,
    "_bmad-output/specs/spec-identity-event-capture-lag-measurement/synthetic-evidence.json",
    "_bmad-output/specs/spec-identity-event-capture-lag-measurement/verify_synthetic_evidence.py",
    "infrastructure/identity-event-exporter/preflight/monitor-appointment-request.draft.json",
)

EXPECTED_STORY_414 = {
    "status": "in-progress",
    "provisioning": "HOLD",
    "liveQualification": "HOLD",
    "credentialIssuance": "HOLD",
    "stage1": "HOLD",
    "outstandingAccessChecks": 17,
    "scalewayFrPar": "HOLD",
    "replacementApproved": False,
    "downstreamGatesOpen": False,
}

EXPECTED_DOWNSTREAM_GATES = {
    "story49Ratification": "HELD_PENDING_ISOLATED_EVIDENCE_AND_DECISION",
    "story419FinalStagingQualification": "HELD_BY_STORY_3_4_STORY_4_9_AND_EVENTSTORE_ADMISSION",
    "story34RealmGeneration": "OUT_OF_SCOPE_FOR_STORY_4_30",
    "eventStoreAdmissionPredicate": "REQUIRED_FOR_FINAL_STAGING_QUALIFICATION_WITH_TENANT_LIFECYCLE_CLAUSE",
}

REQUIRED_PRINCIPAL_ROLES = (
    "operator",
    "exporter",
    "checkpointPublisher",
    "independentMonitor",
    "cleanupOwner",
)

REQUIRED_MONITOR_PROHIBITIONS = frozenset({
    "write-source-events",
    "mutate-realm-or-fixtures",
    "put-sink-object",
    "publish-checkpoint-generation",
    "update-authoritative-head",
    "takeover-exporter-fence",
    "delete-object-or-version",
    "create-delete-marker",
    "modify-bucket-or-key-policy",
    "grant-or-revoke-access",
    "authorize-isolated-run",
})

MONITOR_APPOINTMENT_SCHEMA = "hexalith.story-430.monitor-appointment.v1"
MONITOR_SIGNATURE_NAMESPACE = "hexalith-s430-monitor-appointment"
MONITOR_SIGNER = "administrator"
MONITOR_EXCLUDED_SCOPES = frozenset({
    "production", "staging", "shared-keycloak", "existing-local-realms", "story-414-archive-and-stage1",
})
MONITOR_VERDICT_READS = frozenset({"source", "effects", "version-inventory", "exact-versions", "head"})
PRIMARY_LOSS_CLAIM_SCOPE = "healthy-path-only-until-isolated-read-decrypt-proof"
ATTEMPT_ID_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,62}")
CREDENTIAL_REF_RE = re.compile(r"ref:[A-Za-z0-9][A-Za-z0-9_.:/-]*")

ALLOWED_MONITOR_OPERATIONS: dict[str, frozenset[str]] = {
    "source": frozenset({
        "read-retained-events",
        "read-sealed-cuts",
        "read-effect-witness",
    }),
    "sink": frozenset({
        "list-object-versions-in-prefix",
        "get-exact-object-version-in-prefix",
    }),
    "checkpoint": frozenset({
        "read-authoritative-head",
        "read-head-version-history",
        "read-generation-objects",
    }),
    "kms": frozenset({
        "decrypt-scoped-prefix-objects",
    }),
    "verdict": frozenset({
        "emit-read-only-observation-verdict",
        "replay-sanitized-evidence",
    }),
}

PLACEMENT_DIMENSIONS = (
    "clusterId",
    "hosts",
    "storageDomains",
    "sites",
    "powerDomains",
    "networkZones",
    "dnsZones",
    "tlsTrustRoots",
    "identityDomains",
    "kmsKeyArnsOrRefs",
    "adminDomains",
)

SHA256_RE = re.compile(r"sha256:[0-9a-f]{64}")

# Claims use the names of the exact bound fields. Additional claims name
# integration outcomes that the owner must cover in the referenced reports.
BINDING_FIELDS = {
    "attempt-unbound": {
        "command": dict, "tool": dict, "evidenceDestinationId": str, "evidenceDestinationPath": str,
    },
    "isolated-source-unbound": {
        "provider": dict, "issuer": str, "realm": str, "images": dict, "effectiveSettings": dict,
        "replicas": dict, "retention": str, "sourceInventory": dict, "contentionAndFailover": str,
    },
    "exporter-or-staging-equivalence-unproven": {
        "provider": dict, "revision": str, "stagingBaseline": dict, "settings": dict, "equivalence": str,
    },
    "effect-coverage-unproven": {"producerPaths": list, "effectWitness": str, "outcomeMapping": dict},
    "common-cut-unproven": {
        "producerPaths": list, "generationEnrollment": str, "retainedReader": str, "effectReadPath": str,
        "baseline": str, "epoch": str, "streams": dict, "cursors": dict,
    },
    "checkpoint-lineage-unproven": {
        "checkpointStoreId": str, "headProtocol": str, "generationLineage": str,
    },
    "durable-inventory-unproven": {
        "provider": dict, "sinkStoreId": str, "checkpointStoreId": str, "account": str, "region": str,
        "endpoint": str, "bucket": str, "prefix": str, "kmsKeyRef": str, "retention": str, "durableCommit": str,
    },
    "failure-domain-independence-unproven": {
        "evidenceDestinationId": str, "evidenceDestinationPath": str, "sinkStoreId": str,
        "checkpointStoreId": str, "observerRuntimeId": str, "dependencyMapSha256": str,
        "readDecryptRoute": str, "isolatedPrimaryLossProcedure": str,
    },
    "access-scope-unproven": {
        "principalScopes": dict, "accessExpiry": str, "cleanupRights": str, "negativeChecks": list,
    },
    "workload-or-fault-envelope-unbound": {
        "stagingLoad": dict, "faultCases": list, "executionWindow": dict, "budgets": dict, "rerunRules": str,
    },
    "monitor-or-clock-unproven": {
        "provider": dict, "observerRuntimeId": str, "cadenceMs": int, "timingMethods": dict,
        "clockUncertaintyMs": int, "originalAgeContinuity": str, "verdictReplay": str,
    },
    "disposal-or-evidence-unbound": {
        "evidenceDestinationId": str, "evidenceDestinationPath": str, "syntheticFields": list,
        "copyInventory": list, "retention": str, "accessExpiry": str, "independentCloseout": str,
    },
}
REQUIRED_PRODUCER_PATHS = frozenset({"removal", "witnessed-re-add", "login", "logout"})
INTEGRATION_CLAIMS = {
    "common-cut-unproven": frozenset({
        "request-continuation", "tied-pages", "pending-and-late-writers", "async-and-error-transactions",
        "concurrent-commits", "quiet-and-empty-cuts", "reset-and-retention-loss",
    }),
    "checkpoint-lineage-unproven": frozenset({
        "lost-event-and-head-acks", "empty-local-state-restart", "stale-writers", "wrong-versions", "fenced-takeover",
    }),
    "durable-inventory-unproven": frozenset({
        "checksum-bound-conditional-create", "exact-version-readback", "version-and-delete-marker-pagination",
        "fenced-head-publication", "conditional-conflicts", "uncertain-writes",
    }),
    "monitor-or-clock-unproven": frozenset({"clock-discontinuity", "unavailable-verdict", "exact-source-version-checkpoint-replay"}),
}
PROVIDER_BINDINGS = {
    "source": "isolated-source-unbound",
    "exporter": "exporter-or-staging-equivalence-unproven",
    "sink": "durable-inventory-unproven",
    "observer": "monitor-or-clock-unproven",
}


class PreflightRefusal(Exception):
    """Fail-closed refusal for an invalid, incomplete, or mutated preflight packet."""

    def __init__(self, code: str, message: str, details: dict | None = None):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.details = details or {}


def require(condition: bool, code: str, message: str, details: dict | None = None) -> None:
    if not condition:
        raise PreflightRefusal(code, message, details)


def unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Reject duplicate JSON object keys (reused from verify_synthetic_evidence.py)."""
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise PreflightRefusal("duplicate-json-field", "JSON input contains duplicate object keys.")
    return fields


def canonical_json_bytes(value: object) -> bytes:
    """Return canonical sorted-key UTF-8 JSON bytes matching verify_synthetic_evidence.py."""
    try:
        raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError, RecursionError) as exc:
        raise PreflightRefusal("malformed-json", "Cannot encode canonical JSON.") from exc
    return raw.encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def is_sha256_digest(value: object) -> bool:
    return isinstance(value, str) and SHA256_RE.fullmatch(value) is not None


def is_nonempty_str(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _prefixed_sha(value: object, code: str, label: str) -> str:
    require(isinstance(value, str), code, f"{label} must be a hex digest string.")
    prefixed = "sha256:" + value
    require(is_sha256_digest(prefixed), code, f"{label} must be a 64-char lowercase hex SHA-256.")
    return prefixed


def _validate_json_values(value: object, depth: int = 0) -> None:
    # Leave headroom for recursive binding validation, copying and encoding.
    if isinstance(value, (dict, list)):
        require(depth < 128, "malformed-json", "JSON nesting exceeds the preflight limit.")
        if isinstance(value, dict):
            require(all(isinstance(key, str) for key in value), "malformed-json", "JSON keys must be strings.")
        children = value.values() if isinstance(value, dict) else value
        for item in children:
            _validate_json_values(item, depth + 1)
    elif isinstance(value, float):
        require(math.isfinite(value), "malformed-json", "JSON numbers must be finite.")
    else:
        require(value is None or isinstance(value, (str, int, bool)), "malformed-json", "Unsupported JSON value.")


def load_json_bytes(raw: bytes, label: str) -> dict:
    try:
        parsed = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields)
        _validate_json_values(parsed)
    except (ValueError, RecursionError) as exc:
        raise PreflightRefusal("malformed-json", f"Invalid JSON in {label}: {exc}") from exc
    require(isinstance(parsed, dict), "malformed-json", f"Top-level JSON object expected in {label}.")
    return parsed


def _read_file(path: Path, code: str, *, relative_path: str | None = None) -> bytes:
    details = {"path": relative_path} if relative_path is not None else {}
    try:
        require(path.is_file(), code, "Expected a regular input file.", details)
        return path.read_bytes()
    except (OSError, ValueError) as exc:
        raise PreflightRefusal(code, "Cannot read input file.", details) from exc


def load_json_file(path: Path) -> dict:
    return load_json_bytes(_read_file(path, "missing-file"), str(path))


def resolve_under_root(repo_root: Path, rel_path: str) -> Path:
    require(is_nonempty_str(rel_path), "invalid-path", "Pinned path must be a non-empty string.")
    candidate_rel = Path(rel_path)
    require(not candidate_rel.is_absolute() and ".." not in candidate_rel.parts,
            "path-out-of-scope", "Expected a repository-relative path without parent traversal.", {"path": rel_path})
    try:
        root_resolved = repo_root.resolve()
        target = (root_resolved / candidate_rel).resolve()
    except (OSError, ValueError, RuntimeError) as exc:
        raise PreflightRefusal("invalid-path", "Cannot resolve input path.", {"path": rel_path}) from exc
    try:
        target.relative_to(root_resolved)
    except ValueError as exc:
        raise PreflightRefusal("path-out-of-scope", f"Path escapes repository root: {rel_path}") from exc
    return target


def verify_pinned_inputs(
    manifest: dict,
    repo_root: Path,
    *,
    mismatch_code: str = "pinned-input-digest-mismatch",
) -> dict[str, bytes]:
    require(isinstance(manifest, dict), "malformed-json", "Manifest must be a JSON object.")
    pinned = manifest.get("pinnedInputs")
    require(isinstance(pinned, dict) and bool(pinned), "pinned-inputs-missing", "pinnedInputs must be a non-empty map.")

    monitor_block = manifest.get("monitorAppointment")
    require(isinstance(monitor_block, dict), "monitor-block-missing", "monitorAppointment block is required.")
    monitor_path = monitor_block.get("requestPath")
    require(is_nonempty_str(monitor_path), "monitor-request-path-missing", "monitorAppointment.requestPath is required.")

    required_paths = set(REQUIRED_PINNED_PATHS) | {monitor_path}
    missing_pins = sorted(required_paths - set(pinned))
    require(not missing_pins, "required-pin-missing", f"Missing required pinned inputs: {missing_pins}",
            {"missingPins": missing_pins})

    raw_by_path: dict[str, bytes] = {}
    for rel_path, expected in pinned.items():
        require(is_nonempty_str(rel_path), "invalid-path", "Pinned input keys must be non-empty strings.")
        require(is_sha256_digest(expected), "invalid-digest-format",
                f"Pinned digest for {rel_path} must use sha256:<64-hex> format.")
        target = resolve_under_root(repo_root, rel_path)
        data = _read_file(target, mismatch_code, relative_path=rel_path)
        actual = sha256_bytes(data)
        if actual != expected:
            raise PreflightRefusal(
                mismatch_code,
                f"Pinned input digest mismatch for {rel_path}.",
                {"path": rel_path, "expected": expected, "actual": actual},
            )
        raw_by_path[rel_path] = data
    return raw_by_path


def _holds_intact(holds: object) -> bool:
    return isinstance(holds, dict) and holds == EXPECTED_STORY_414 and all(
        type(holds[key]) is type(expected) for key, expected in EXPECTED_STORY_414.items()
    )


def verify_story429_and_template(manifest: dict, raw_by_path: dict[str, bytes]) -> tuple[dict, dict]:
    require(manifest.get("schema") == "hexalith.story-430.attempt-manifest-preflight.v1",
            "schema-invalid", "Unexpected preflight manifest schema.")
    require(manifest.get("templateSchema") == "hexalith.story-419.attempt-manifest-template.v1",
            "template-schema-invalid", "Unexpected templateSchema.")
    require(manifest.get("runReady") is False, "run-ready-must-be-false", "runReady must remain false.")
    require("ratifiedMaximumMs" in manifest and manifest["ratifiedMaximumMs"] is None, "ratified-maximum-must-be-null",
            "ratifiedMaximumMs must remain null.")
    require(_holds_intact(manifest.get("story414")), "story-414-hold-changed",
            "Story 4.14 hold block drifted from required hold state.")
    require(manifest.get("downstreamGates") == EXPECTED_DOWNSTREAM_GATES, "downstream-gates-changed",
            "downstreamGates drifted from required held gate values.")

    require(sha256_bytes(raw_by_path[TEMPLATE_PATH]) == REVIEWED_TEMPLATE_SHA256, "binding-template-mismatch",
            "The attempt manifest template differs from the reviewed checklist.")
    template = load_json_bytes(raw_by_path[TEMPLATE_PATH], TEMPLATE_PATH)
    require(template.get("schema") == "hexalith.story-419.attempt-manifest-template.v1",
            "template-schema-invalid", "Template schema mismatch.")
    require(template.get("runReady") is False and template.get("ratifiedMaximumMs") is None,
            "template-authority-changed", "Template authority defaults drifted.")
    require(_holds_intact(template.get("story414")), "story-414-hold-changed",
            "Template Story 4.14 hold block drifted.")

    require(sha256_bytes(raw_by_path[VERIFICATION_S414_PATH]) == REVIEWED_S414_SHA256,
            "story-414-hold-changed", "Story 4.14 checklist differs from the reviewed hold record.")
    verification_s414 = load_json_bytes(raw_by_path[VERIFICATION_S414_PATH], VERIFICATION_S414_PATH)
    req_public_refs = verification_s414.get("requiredPublicReferences")
    require(
        verification_s414.get("status") == "uncollected"
        and verification_s414.get("liveTestsAuthorized") is False
        and verification_s414.get("result") is None
        and isinstance(req_public_refs, dict)
        and all(v is None for v in req_public_refs.values()),
        "story-414-hold-changed",
        "Story 4.14 verification.draft.json is no longer held/uncollected.",
    )
    negative_cases = verification_s414.get("negativeCases")
    require(
        isinstance(negative_cases, list)
        and len(negative_cases) == 17
        and all(
            isinstance(case, list) and len(case) == 2 and all(is_nonempty_str(part) for part in case)
            for case in negative_cases
        ),
        "story-414-hold-changed",
        "Story 4.14 negativeCases must contain 17 valid [actor, operation] pairs.",
    )
    require(
        len({tuple(case) for case in negative_cases}) == 17,
        "story-414-hold-changed",
        "Story 4.14 outstanding access checks count drifted from 17 unique pairs.",
    )

    bindings = manifest.get("bindings")
    template_bindings = template.get("bindings")
    require(isinstance(bindings, list) and isinstance(template_bindings, list) and len(bindings) == len(template_bindings) == 13,
            "bindings-count-mismatch", "Manifest must contain all 13 template bindings (12 technical + 1 detached).")

    expected_refusals = (*BINDING_FIELDS, "separate-authorization-absent")
    for index, (row, tpl_row, expected_refusal) in enumerate(zip(bindings, template_bindings, expected_refusals)):
        require(isinstance(row, dict) and isinstance(tpl_row, dict), "binding-malformed",
                f"Binding index {index} must be an object.")
        require(tpl_row.get("refusal") == expected_refusal, "binding-template-mismatch",
                f"Template binding index {index} differs from the preflight checklist.")
        for key in ("refusal", "ownerRole", "requires"):
            require(row.get(key) == tpl_row.get(key), "binding-template-mismatch",
                    f"Binding index {index} field {key} differs from attempt-manifest.template.json.")
        if expected_refusal == "separate-authorization-absent":
            require(tpl_row.get("detached") is True and row.get("detached") is True, "detached-authorization-must-be-unset",
                    "Detached row must keep detached=true.")
            require(
                all(key in row and row[key] is None for key in ("owner", "binding", "evidence")),
                "detached-authorization-must-be-unset",
                "Detached row separate-authorization-absent must remain unset (owner, binding, evidence all null).",
            )
        else:
            require(tpl_row.get("detached") is not True and row.get("detached") is not True, "binding-template-mismatch",
                    f"Technical binding {row.get('refusal')} must not be marked detached.")

    # Cross-check Story 4.29 candidate provenance against build-receipt.json and both profiles.
    candidate = manifest.get("story429Candidate")
    require(isinstance(candidate, dict), "candidate-block-missing", "story429Candidate block is required.")
    require(candidate.get("acceptedCandidateRevision") == ACCEPTED_CANDIDATE_REVISION
            and candidate.get("landedCommit") == ACCEPTED_LANDED_COMMIT,
            "candidate-provenance-mismatch", "Story 4.29 accepted revision or landed commit changed.")
    receipt = load_json_bytes(raw_by_path[BUILD_RECEIPT_PATH], BUILD_RECEIPT_PATH)
    isolated = load_json_bytes(raw_by_path[ISOLATED_PROFILE_PATH], ISOLATED_PROFILE_PATH)
    staging = load_json_bytes(raw_by_path[STAGING_PROFILE_PATH], STAGING_PROFILE_PATH)

    require(is_nonempty_str(receipt.get("baselineRevision"))
            and candidate.get("baselineRevision") == receipt.get("baselineRevision"),
            "candidate-provenance-mismatch", "Story 4.29 baselineRevision mismatch.")
    receipt_source_sha = _prefixed_sha(receipt.get("sourceSha256"), "candidate-provenance-mismatch", "receipt.sourceSha256")
    receipt_build_sha = _prefixed_sha(receipt.get("buildSha256"), "candidate-provenance-mismatch", "receipt.buildSha256")
    require(candidate.get("sourceSha256") == receipt_source_sha,
            "candidate-provenance-mismatch", "Story 4.29 sourceSha256 mismatch.")
    require(candidate.get("buildSha256") == receipt_build_sha,
            "candidate-provenance-mismatch", "Story 4.29 buildSha256 mismatch.")

    artifact = candidate.get("artifact")
    receipt_artifact = receipt.get("artifact")
    require(isinstance(artifact, dict) and isinstance(receipt_artifact, dict),
            "candidate-provenance-mismatch", "story429Candidate.artifact and receipt.artifact are required.")
    receipt_artifact_sha = _prefixed_sha(
        receipt_artifact.get("sha256"), "candidate-provenance-mismatch", "receipt.artifact.sha256"
    )
    require(artifact.get("path") == EXPORTER_ARTIFACT_PATH, "candidate-provenance-mismatch",
            "Story 4.29 artifact path mismatch.")
    require(artifact.get("sha256") == receipt_artifact_sha == manifest["pinnedInputs"][EXPORTER_ARTIFACT_PATH],
            "candidate-provenance-mismatch", "Story 4.29 artifact digest mismatch.")
    archive_size = len(raw_by_path[EXPORTER_ARTIFACT_PATH])
    require(all(type(item.get("size")) is int and item["size"] == archive_size for item in (artifact, receipt_artifact)),
            "candidate-provenance-mismatch", "Story 4.29 artifact size mismatch.")

    rendered_settings = receipt.get("renderedSettingsSha256")
    require(isinstance(rendered_settings, dict), "candidate-provenance-mismatch",
            "build-receipt.json renderedSettingsSha256 must be an object.")
    for filename, pinned_path in (
        ("isolated-offline.json", ISOLATED_PROFILE_PATH),
        ("staging-intended.json", STAGING_PROFILE_PATH),
    ):
        rendered_sha = _prefixed_sha(
            rendered_settings.get(filename),
            "candidate-provenance-mismatch",
            f"receipt.renderedSettingsSha256['{filename}']",
        )
        require(
            rendered_sha == manifest["pinnedInputs"][pinned_path],
            "candidate-provenance-mismatch",
            f"build-receipt.json renderedSettingsSha256['{filename}'] does not match pinned {pinned_path}.",
        )

    for profile_name, profile in (("isolated-offline", isolated), ("staging-intended", staging)):
        require(
            profile.get("runReady") is False
            and profile.get("stagingQualified") is False
            and profile.get("ratifiedMaximumMs") is None,
            "candidate-profile-authority-drift",
            f"{profile_name} profile authority flags drifted.",
        )
        p_candidate = profile.get("candidate")
        require(isinstance(p_candidate, dict), "candidate-provenance-mismatch",
                f"{profile_name} profile candidate block must be an object.")
        p_art = p_candidate.get("artifact")
        require(isinstance(p_art, dict), "candidate-provenance-mismatch",
                f"{profile_name} profile candidate.artifact must be an object.")
        require(
            p_candidate.get("baselineRevision") == candidate.get("baselineRevision")
            and _prefixed_sha(p_candidate.get("sourceSha256"), "candidate-provenance-mismatch",
                              f"{profile_name}.candidate.sourceSha256") == candidate.get("sourceSha256")
            and _prefixed_sha(p_candidate.get("buildSha256"), "candidate-provenance-mismatch",
                              f"{profile_name}.candidate.buildSha256") == candidate.get("buildSha256")
            and p_art.get("file") == Path(EXPORTER_ARTIFACT_PATH).name
            and _prefixed_sha(p_art.get("sha256"), "candidate-provenance-mismatch",
                              f"{profile_name}.candidate.artifact.sha256") == artifact.get("sha256")
            and type(p_art.get("size")) is int and p_art["size"] == archive_size,
            "candidate-provenance-mismatch",
            f"{profile_name} profile candidate block drifted from story429Candidate.",
        )
        require(profile.get("keycloakImage") == candidate.get("keycloakImage"),
                "candidate-provenance-mismatch", f"keycloakImage mismatch with {profile_name}.")
        require(profile.get("postgresImage") == candidate.get("postgresImage"),
                "candidate-provenance-mismatch", f"postgresImage mismatch with {profile_name}.")
        realm_contract = profile.get("realmContract")
        require(isinstance(realm_contract, dict), "candidate-provenance-mismatch",
                f"{profile_name}.realmContract must be an object.")
        decl_sha = _prefixed_sha(
            realm_contract.get("declarationSha256"),
            "candidate-provenance-mismatch",
            f"{profile_name}.realmContract.declarationSha256",
        )
        require(decl_sha == candidate.get("realmContractDeclarationSha256"),
                "candidate-provenance-mismatch", f"realmContract declarationSha256 mismatch with {profile_name}.")
        require(profile.get("excludedStagingRegimes") == manifest.get("excludedStagingRegimes"),
                "excluded-regimes-mismatch", f"excludedStagingRegimes mismatch with {profile_name}.")

    require(sha256_bytes(raw_by_path[BUILD_RECEIPT_PATH]) == ACCEPTED_RECEIPT_SHA256
            and sha256_bytes(raw_by_path[OBSERVATIONS_PATH]) == ACCEPTED_OBSERVATIONS_SHA256,
            "candidate-provenance-mismatch", "Story 4.29 receipt or observations differ from accepted evidence.")
    return template, verification_s414


def _norm(value: str) -> str:
    return value.strip().casefold()


def validate_principals_structure(manifest: dict) -> tuple[dict[str, dict[str, str | None]], list[str]]:
    principals = manifest.get("principals")
    require(isinstance(principals, dict), "principals-invalid", "manifest.principals must be an object.")
    missing_roles = [role for role in REQUIRED_PRINCIPAL_ROLES if role not in principals]
    require(not missing_roles, "principals-invalid", f"manifest.principals missing required roles: {missing_roles}",
            {"missingRoles": missing_roles})

    validated: dict[str, dict[str, str | None]] = {}
    blockers: list[str] = []
    for role in REQUIRED_PRINCIPAL_ROLES:
        entry = principals[role]
        require(isinstance(entry, dict), "principals-invalid", f"manifest.principals['{role}'] must be an object.")
        require("owner" in entry and "principal" in entry, "principals-invalid",
                f"manifest.principals['{role}'] must declare both 'owner' and 'principal'.")
        owner_val = entry["owner"]
        principal_val = entry["principal"]
        require(owner_val is None or isinstance(owner_val, str), "principals-invalid",
                f"manifest.principals['{role}'].owner must be string or null.")
        require(principal_val is None or isinstance(principal_val, str), "principals-invalid",
                f"manifest.principals['{role}'].principal must be string or null.")
        if not is_nonempty_str(owner_val):
            blockers.append(f"principal-owner-missing:{role}")
        if not is_nonempty_str(principal_val):
            blockers.append(f"principal-id-missing:{role}")
        validated[role] = {"owner": owner_val, "principal": principal_val}
    return validated, blockers


def _attempt_scope(manifest: dict) -> dict:
    return {"runId": manifest.get("runId"), "attemptId": manifest.get("attemptId")}


def _valid_attempt_id(value: object) -> bool:
    return isinstance(value, str) and ATTEMPT_ID_RE.fullmatch(value) is not None


def _verify_appointment_signature(
    appointment: dict,
    raw_by_path: dict[str, bytes],
    repo_root: Path,
    administrator_public_key: Path | None,
) -> None:
    signature = appointment.get("signature")
    require(isinstance(signature, dict), "monitor-signature-missing",
            "The completed appointment needs a pinned detached OpenSSH signature.")
    signature_path = signature.get("path")
    require(is_nonempty_str(signature_path) and signature_path in raw_by_path
            and signature_path != appointment["requestPath"], "monitor-signature-unpinned",
            "The detached appointment signature must be a separate pinned file.")
    signature_bytes = raw_by_path[signature_path]
    require(signature.get("sha256") == sha256_bytes(signature_bytes), "monitor-signature-digest-mismatch",
            "The detached signature digest differs from its pinned digest.")
    require(administrator_public_key is not None, "monitor-administrator-key-required",
            "Supply the independently approved Administrator public key for monitor appointments.")
    try:
        key_path = administrator_public_key.resolve(strict=True)
        require(not key_path.is_relative_to(repo_root.resolve()), "monitor-administrator-key-in-packet",
                "The approved Administrator public key must come from outside the packet repository.")
        key_line = _read_file(key_path, "monitor-administrator-key-invalid").strip()
    except (OSError, ValueError, RuntimeError) as exc:
        raise PreflightRefusal("monitor-administrator-key-invalid",
                               "Cannot read the approved Administrator public key.") from exc
    key_fields = key_line.split(maxsplit=2)
    require(b"\n" not in key_line and len(key_fields) >= 2 and key_fields[0] == b"ssh-ed25519"
            and re.fullmatch(rb"[A-Za-z0-9+/]+={0,2}", key_fields[1]) is not None,
            "monitor-administrator-key-invalid", "Expected an OpenSSH Ed25519 public key.")

    try:
        with tempfile.TemporaryDirectory() as directory:
            allowed_signers = Path(directory) / "allowed_signers"
            detached = Path(directory) / "appointment.sig"
            allowed_signers.write_bytes(
                f'{MONITOR_SIGNER} namespaces="{MONITOR_SIGNATURE_NAMESPACE}" '.encode()
                + b" ".join(key_fields[:2]) + b"\n"
            )
            detached.write_bytes(signature_bytes)
            result = subprocess.run(
                ["/usr/bin/ssh-keygen", "-Y", "verify", "-f", str(allowed_signers), "-I", MONITOR_SIGNER,
                 "-n", MONITOR_SIGNATURE_NAMESPACE, "-s", str(detached)],
                input=raw_by_path[appointment["requestPath"]], stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, timeout=10, check=False,
            )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise PreflightRefusal("monitor-signature-verifier-unavailable",
                               "OpenSSH appointment signature verification could not complete.") from exc
    require(result.returncode == 0, "monitor-signature-invalid",
            "The detached signature does not verify against the approved Administrator key and appointment namespace.")


def verify_monitor_appointment(
    manifest: dict,
    raw_by_path: dict[str, bytes],
    principals: dict[str, dict[str, str | None]],
    repo_root: Path,
    administrator_public_key: Path | None,
) -> dict:
    monitor_ref = manifest["monitorAppointment"]
    req_path = monitor_ref["requestPath"]
    record = load_json_bytes(raw_by_path[req_path], req_path)
    status = record.get("status")
    schema = MONITOR_APPOINTMENT_SCHEMA if status == "APPOINTED" else "hexalith.story-430.monitor-appointment-request.v1"
    require(record.get("schema") == schema and record.get("story") == "4.30",
            "monitor-schema-invalid", "Unexpected monitor appointment schema.")
    require(record.get("appointingAuthority") == "Administrator",
            "monitor-authority-invalid", "appointingAuthority must be Administrator.")
    require(record.get("role") == "Independent monitor owner",
            "monitor-role-invalid", "Monitor role must be Independent monitor owner.")

    verdict_boundary = record.get("verdictBoundary")
    require(isinstance(verdict_boundary, dict), "monitor-verdict-boundary-mismatch",
            "Monitor record verdictBoundary must be an object.")
    require(
        verdict_boundary.get("offlineCandidateArtifact") == EXPORTER_ARTIFACT_PATH
        and verdict_boundary.get("offlineCandidateSha256") == manifest["story429Candidate"]["artifact"]["sha256"],
        "monitor-verdict-boundary-mismatch",
        "Monitor verdictBoundary.offlineCandidateSha256 must match story429Candidate.artifact.sha256.",
    )
    reads = verdict_boundary.get("reads")
    require(isinstance(reads, list) and all(is_nonempty_str(read) for read in reads)
            and set(reads) == MONITOR_VERDICT_READS and verdict_boundary.get("invariant") == "E = D = C",
            "monitor-verdict-boundary-mismatch", "The monitor must read all inputs for E = D = C replay.")

    boundaries = record.get("authorityBoundaries")
    require(
        isinstance(boundaries, dict)
        and boundaries.get("canExportEvents") is False
        and boundaries.get("canPublishCheckpoint") is False
        and boundaries.get("canMutateSourceOrSink") is False
        and boundaries.get("canDeleteCopies") is False
        and boundaries.get("runReady") is False
        and "ratifiedMaximumMs" in boundaries and boundaries["ratifiedMaximumMs"] is None,
        "monitor-authority-boundary-invalid",
        "Monitor authorityBoundaries must forbid export, publication, mutation, deletion, and run readiness.",
    )

    matrix = record.get("permissionsMatrix")
    require(isinstance(matrix, dict), "monitor-permissions-missing", "permissionsMatrix is required.")
    require(matrix.get("mode") == "read-only", "monitor-authority-not-read-only",
            "Monitor permissionsMatrix.mode must be read-only.")

    allowed = matrix.get("allowedOperations")
    require(isinstance(allowed, dict) and bool(allowed), "monitor-permissions-missing",
            "permissionsMatrix.allowedOperations must be a non-empty object.")
    for domain, ops in allowed.items():
        require(isinstance(domain, str) and domain in ALLOWED_MONITOR_OPERATIONS,
                "monitor-unknown-permission-domain",
                f"Unknown monitor permission domain '{domain}'.",
                {"domain": domain})
        require(isinstance(ops, list) and bool(ops), "monitor-permissions-missing",
                f"allowedOperations.{domain} must be a non-empty list.")
        allowed_for_domain = ALLOWED_MONITOR_OPERATIONS[domain]
        for op in ops:
            require(
                isinstance(op, str) and op in allowed_for_domain,
                "monitor-write-or-publish-authority-forbidden",
                f"Monitor allowed operation '{op}' in '{domain}' is not in the closed read-only allowlist.",
                {"domain": domain, "operation": op},
            )
    require(all(set(allowed.get(domain, [])) == operations for domain, operations in ALLOWED_MONITOR_OPERATIONS.items()),
            "monitor-permissions-incomplete", "The monitor needs all read-only observation and replay operations.")

    prohibited = matrix.get("prohibitedOperations")
    require(isinstance(prohibited, list) and all(isinstance(p, str) for p in prohibited),
            "monitor-prohibitions-missing",
            "permissionsMatrix.prohibitedOperations must be a list of strings.")
    missing_prohibitions = sorted(REQUIRED_MONITOR_PROHIBITIONS - set(prohibited))
    require(not missing_prohibitions, "monitor-prohibitions-incomplete",
            f"Monitor prohibitedOperations missing required prohibitions: {missing_prohibitions}",
            {"missingProhibitions": missing_prohibitions})

    distinct_from = record.get("distinctFrom")
    require(isinstance(distinct_from, dict), "monitor-distinct-from-invalid",
            "Monitor distinctFrom must be an object.")
    raw_disallowed_owners = distinct_from.get("disallowedOwners")
    raw_disallowed_principals = distinct_from.get("disallowedPrincipals")
    require(
        isinstance(raw_disallowed_owners, list) and all(isinstance(v, str) for v in raw_disallowed_owners),
        "monitor-distinct-from-invalid",
        "Monitor distinctFrom.disallowedOwners must be a list of strings.",
    )
    require(
        isinstance(raw_disallowed_principals, list) and all(isinstance(v, str) for v in raw_disallowed_principals),
        "monitor-distinct-from-invalid",
        "Monitor distinctFrom.disallowedPrincipals must be a list of strings.",
    )

    require(monitor_ref.get("status") == status, "monitor-manifest-mismatch",
            "Manifest monitorAppointment.status does not match monitor appointment record.")
    require(monitor_ref.get("appointedOwner") == record.get("appointedOwner"), "monitor-manifest-mismatch",
            "Manifest monitorAppointment.appointedOwner does not match monitor appointment record.")
    require(monitor_ref.get("scopedPrincipal") == record.get("scopedPrincipal"), "monitor-manifest-mismatch",
            "Manifest monitorAppointment.scopedPrincipal does not match monitor appointment record.")

    if status == "PENDING_ADMINISTRATOR_APPOINTMENT":
        require(
            record.get("appointedOwner") is None
            and record.get("scopedPrincipal") is None
            and record.get("credentialReference") is None
            and record.get("appointmentEvidence") is None
            and monitor_ref.get("signature") is None,
            "monitor-pending-fields-nonnull",
            "Pending monitor appointment must keep owner, principal, credentialReference, and evidence null.",
        )
        return {"status": status, "appointed": False, "owner": None, "principal": None}

    if status == "APPOINTED":
        owner = record.get("appointedOwner")
        principal = record.get("scopedPrincipal")
        cred_ref = record.get("credentialReference")
        require(is_nonempty_str(owner), "monitor-owner-missing", "Appointed monitor requires appointedOwner.")
        require(is_nonempty_str(principal), "monitor-principal-missing", "Appointed monitor requires scopedPrincipal.")
        require(isinstance(cred_ref, str) and CREDENTIAL_REF_RE.fullmatch(cred_ref) is not None,
                "monitor-credential-ref-missing",
                "Appointed monitor requires value-free credentialReference.")
        scope = _attempt_scope(manifest)
        require(all(_valid_attempt_id(value) for value in scope.values()) and _attempt_scope(record) == scope,
                "monitor-attempt-scope-mismatch", "The appointment must name the exact run and attempt.")
        run_id, attempt_id = scope["runId"], scope["attemptId"]
        resource_scope = record.get("resourceScope")
        require(isinstance(resource_scope, dict), "monitor-resource-scope-invalid", "The appointment needs a resource scope.")
        exclusions = resource_scope.get("excludedScopes")
        require(resource_scope.get("realm") == f"hx419-{run_id}-{attempt_id}"
                and resource_scope.get("sinkPrefix") == f"hx419/{run_id}/{attempt_id}/"
                and isinstance(exclusions, list) and all(is_nonempty_str(value) for value in exclusions)
                and MONITOR_EXCLUDED_SCOPES <= set(exclusions)
                and all(is_nonempty_str(resource_scope.get(key)) for key in (
                    "sourceId", "issuer", "sinkStoreId", "checkpointStoreId", "endpoint", "bucket", "kmsKeyRef",
                )),
                "monitor-resource-scope-invalid", "The appointment must scope access to the exact isolated resources.")

        # Always verify principals.independentMonitor matches the appointed monitor.
        monitor_principal_entry = principals["independentMonitor"]
        require(
            monitor_principal_entry["owner"] == owner and monitor_principal_entry["principal"] == principal,
            "monitor-principal-registry-mismatch",
            "principals.independentMonitor must match appointed monitor owner and principal.",
        )

        # Enforce strict owner and principal separation from exporter, checkpoint publisher, and other principals.
        disallowed_owners: set[str] = {_norm(v) for v in raw_disallowed_owners if is_nonempty_str(v)}
        disallowed_principals: set[str] = {_norm(v) for v in raw_disallowed_principals if is_nonempty_str(v)}

        for role_key in ("exporter", "checkpointPublisher", "operator", "cleanupOwner"):
            entry = principals[role_key]
            if is_nonempty_str(entry["owner"]):
                disallowed_owners.add(_norm(entry["owner"]))
            if is_nonempty_str(entry["principal"]):
                disallowed_principals.add(_norm(entry["principal"]))

        # Also pull owners/principals from exporter and checkpoint-lineage bindings.
        for binding_row in manifest["bindings"]:
            if binding_row.get("refusal") in {
                "exporter-or-staging-equivalence-unproven",
                "checkpoint-lineage-unproven",
            }:
                if is_nonempty_str(binding_row.get("owner")):
                    disallowed_owners.add(_norm(binding_row["owner"]))
                b_obj = binding_row.get("binding")
                if isinstance(b_obj, dict):
                    for key in ("principal", "exporterPrincipal", "checkpointPublisherPrincipal"):
                        if is_nonempty_str(b_obj.get(key)):
                            disallowed_principals.add(_norm(b_obj[key]))

        owner_norm = _norm(owner)
        principal_norm = _norm(principal)
        require(
            owner_norm not in disallowed_owners and owner_norm not in disallowed_principals,
            "monitor-owner-overlap",
            "Appointed monitor owner overlaps with another operational role.",
            {"appointedOwner": owner},
        )
        require(
            principal_norm not in disallowed_principals and principal_norm not in disallowed_owners,
            "monitor-principal-overlap",
            f"Appointed monitor principal '{principal}' overlaps with exporter, publisher, operator, or cleanup principal.",
            {"scopedPrincipal": principal},
        )

        for binding_row in manifest["bindings"]:
            if binding_row.get("refusal") == "monitor-or-clock-unproven" and is_nonempty_str(binding_row.get("owner")):
                require(
                    _norm(binding_row["owner"]) == owner_norm,
                    "monitor-binding-owner-mismatch",
                    "monitor-or-clock-unproven binding owner must match appointed monitor owner.",
                )

        _verify_appointment_signature(monitor_ref, raw_by_path, repo_root, administrator_public_key)
        return {"status": status, "appointed": True, "owner": owner, "principal": principal,
                "resourceScope": resource_scope}

    raise PreflightRefusal("monitor-status-invalid", f"Unknown monitor appointment status: {status}")


def _extract_placement_sets(block: object, label: str) -> dict[str, set[str]]:
    require(isinstance(block, dict), "placement-block-missing", f"Placement block '{label}' must be an object.")
    extracted: dict[str, set[str]] = {}
    for dim in PLACEMENT_DIMENSIONS:
        require(dim in block, "placement-field-invalid", f"{label} is missing required placement dimension '{dim}'.")
        raw = block[dim]
        if dim == "clusterId":
            require(
                raw is None or is_nonempty_str(raw),
                "placement-field-invalid",
                f"{label}.clusterId must be null or a non-empty string.",
            )
            extracted[dim] = {_norm(raw)} if is_nonempty_str(raw) else set()
        else:
            require(isinstance(raw, list), "placement-field-invalid", f"{label}.{dim} must be a list.")
            tokens: set[str] = set()
            for idx, item in enumerate(raw):
                require(
                    is_nonempty_str(item),
                    "placement-field-invalid",
                    f"{label}.{dim}[{idx}] must be a non-empty string.",
                )
                tokens.add(_norm(item))
            extracted[dim] = tokens
    return extracted


def _check_disjoint(
    primary: dict[str, set[str]],
    other: dict[str, set[str]],
    *,
    code: str,
    label: str,
) -> None:
    overlaps: dict[str, list[str]] = {}
    for dim in PLACEMENT_DIMENSIONS:
        shared = sorted(primary[dim] & other[dim])
        if shared:
            overlaps[dim] = shared
    require(
        not overlaps,
        code,
        f"{label} shares dependency with disposablePrimaryDomain: {overlaps}",
        {"label": label, "sharedDependencies": overlaps},
    )


def verify_placement(manifest: dict) -> dict:
    placement = manifest.get("evidenceDestinationAndPlacement")
    require(isinstance(placement, dict), "placement-block-missing",
            "evidenceDestinationAndPlacement block is required.")
    status = placement.get("reconciliationStatus")
    require(
        status in ("UNRESOLVED_PLACEMENT_PENDING", "INDEPENDENT_VERIFIED"),
        "placement-status-invalid",
        f"Unknown placement reconciliationStatus: {status}",
    )
    require(placement.get("primaryLossClaimScope") == PRIMARY_LOSS_CLAIM_SCOPE,
            "placement-claim-scope-invalid", "Primary-loss proof remains due during an authorized isolated attempt.")

    primary_block = placement.get("disposablePrimaryDomain")
    dest_block = placement.get("evidenceDestination")
    sink_block = placement.get("sinkAndCheckpointPlacement")
    obs_block = placement.get("independentObserverPlacement")

    primary = _extract_placement_sets(primary_block, "disposablePrimaryDomain")
    dest = _extract_placement_sets(dest_block, "evidenceDestination")
    sink = _extract_placement_sets(sink_block, "sinkAndCheckpointPlacement")
    obs = _extract_placement_sets(obs_block, "independentObserverPlacement")

    # Always check all three independent placement domains against disposablePrimaryDomain.
    _check_disjoint(primary, dest, code="evidence-destination-primary-dependency", label="evidenceDestination")
    _check_disjoint(primary, sink, code="sink-placement-primary-dependency", label="sinkAndCheckpointPlacement")
    _check_disjoint(primary, obs, code="observer-placement-primary-dependency", label="independentObserverPlacement")

    if status == "UNRESOLVED_PLACEMENT_PENDING":
        return {"status": status, "verified": False}

    require(is_nonempty_str(dest_block.get("destinationId")), "placement-incomplete",
            "evidenceDestination.destinationId is required when placement is verified.")
    require(is_nonempty_str(sink_block.get("sinkStoreId")) and is_nonempty_str(sink_block.get("checkpointStoreId")),
            "placement-incomplete", "sinkStoreId and checkpointStoreId are required when placement is verified.")
    require(is_nonempty_str(obs_block.get("observerRuntimeId")), "placement-incomplete",
            "independentObserverPlacement.observerRuntimeId is required when placement is verified.")

    for name, sets in (
        ("disposablePrimaryDomain", primary),
        ("evidenceDestination", dest),
        ("sinkAndCheckpointPlacement", sink),
        ("independentObserverPlacement", obs),
    ):
        missing_dims = [dim for dim in PLACEMENT_DIMENSIONS if not sets[dim]]
        require(
            not missing_dims,
            "placement-incomplete",
            f"{name} is missing placement dimensions: {missing_dims}",
            {"block": name, "missingDimensions": missing_dims},
        )

    return {"status": status, "verified": True}


def _find_incomplete_nested(value: object, reasons: set[str]) -> None:
    if value is None:
        reasons.add("binding-contains-null")
    elif isinstance(value, str):
        if not value.strip():
            reasons.add("binding-contains-blank-string")
    elif isinstance(value, list):
        if not value:
            reasons.add("binding-contains-empty-list")
        else:
            for item in value:
                _find_incomplete_nested(item, reasons)
    elif isinstance(value, dict):
        if not value:
            reasons.add("binding-contains-empty-dict")
        else:
            for k, v in value.items():
                if not is_nonempty_str(k):
                    reasons.add("binding-contains-blank-key")
                _find_incomplete_nested(v, reasons)


def _validate_binding_value(binding_val: object, refusal: str, scope: dict) -> list[str]:
    if binding_val is None:
        return ["binding-missing"]
    if not isinstance(binding_val, dict):
        return ["binding-invalid-type"]
    if not binding_val:
        return ["binding-missing"]
    reasons: set[str] = set()
    _find_incomplete_nested(binding_val, reasons)
    if binding_val.get("scope") != scope:
        reasons.add("binding-attempt-scope-mismatch")
    for field, value_type in BINDING_FIELDS[refusal].items():
        if type(binding_val.get(field)) is not value_type:
            reasons.add(f"binding-field-missing-or-invalid:{field}")
    return sorted(reasons)


def _validate_evidence_entries(
    row: dict, pinned_inputs: dict[str, str], scope: dict, historical_digests: set[str], binding_reasons: list[str]
) -> list[str]:
    evidence = row.get("evidence")
    reasons: list[str] = []
    if evidence is None:
        return ["evidence-missing"]
    entries = [evidence] if isinstance(evidence, dict) else evidence
    if not isinstance(entries, list) or not entries:
        return ["evidence-empty-or-invalid"]
    refusal = row["refusal"]
    binding = row.get("binding")
    binding_digest = sha256_bytes(canonical_json_bytes(binding)) if not binding_reasons else None
    expected_claims = set(BINDING_FIELDS[refusal]) | INTEGRATION_CLAIMS.get(refusal, frozenset())
    paths = binding.get("producerPaths") if isinstance(binding, dict) else None
    if isinstance(paths, list):
        expected_claims.update(f"producer:{path}" for path in paths if is_nonempty_str(path))
    covered_claims = set()
    for idx, item in enumerate(entries):
        if not isinstance(item, dict):
            reasons.append(f"evidence[{idx}]-not-object")
            continue
        path_val = item.get("path")
        ref_val = item.get("reference")
        if path_val is not None and ref_val is not None:
            require(path_val == ref_val, "evidence-reference-mismatch",
                    f"Binding {refusal} evidence[{idx}] path and reference differ.")
        ref = path_val if path_val is not None else ref_val
        if not is_nonempty_str(ref):
            reasons.append(f"evidence[{idx}]-reference-missing")
            continue
        digest = item.get("sha256")
        if not is_sha256_digest(digest):
            reasons.append(f"evidence[{idx}]-digest-missing-or-invalid")
            continue
        require(
            ref in pinned_inputs,
            "evidence-unpinned",
            f"Binding {refusal} evidence[{idx}] path '{ref}' must be pinned in pinnedInputs.",
            {"refusal": refusal, "path": ref},
        )
        require(
            pinned_inputs[ref] == digest,
            "evidence-digest-mismatch",
            f"Binding {refusal} evidence[{idx}] digest does not match pinnedInputs['{ref}'].",
            {"refusal": refusal, "path": ref},
        )
        if digest in historical_digests:
            reasons.append(f"evidence[{idx}]-historical-input")
            continue
        if is_nonempty_str(row.get("owner")) and item.get("owner") != row["owner"]:
            reasons.append(f"evidence[{idx}]-owner-mismatch")
        if item.get("scope") != scope:
            reasons.append(f"evidence[{idx}]-attempt-scope-mismatch")
        if binding_digest is not None and item.get("bindingSha256") != binding_digest:
            reasons.append(f"evidence[{idx}]-binding-digest-mismatch")
        claims = item.get("covers")
        if isinstance(claims, list) and claims and all(is_nonempty_str(claim) for claim in claims):
            covered_claims.update(claims)
        else:
            reasons.append(f"evidence[{idx}]-claims-missing-or-invalid")
    reasons.extend(f"owner-proof-missing:{claim}" for claim in sorted(expected_claims - covered_claims))
    return reasons


def _binding_links(manifest: dict, monitor_state: dict) -> dict[str, dict]:
    scope = _attempt_scope(manifest)
    run_id, attempt_id = scope["runId"], scope["attemptId"]
    placement = manifest["evidenceDestinationAndPlacement"]
    destination = placement["evidenceDestination"]
    sink = placement["sinkAndCheckpointPlacement"]
    observer = placement["independentObserverPlacement"]
    monitor_scope = monitor_state.get("resourceScope", {})
    destination_links = {
        "evidenceDestinationId": destination.get("destinationId"),
        "evidenceDestinationPath": destination.get("proposedFuturePath"),
    }
    return {
        "attempt-unbound": destination_links,
        "isolated-source-unbound": {"realm": f"hx419-{run_id}-{attempt_id}", "issuer": monitor_scope.get("issuer")},
        "checkpoint-lineage-unproven": {"checkpointStoreId": sink.get("checkpointStoreId")},
        "durable-inventory-unproven": {
            "sinkStoreId": sink.get("sinkStoreId"), "checkpointStoreId": sink.get("checkpointStoreId"),
            "prefix": f"hx419/{run_id}/{attempt_id}/",
            **{field: monitor_scope.get(field) for field in ("endpoint", "bucket", "kmsKeyRef")},
        },
        "failure-domain-independence-unproven": {
            **destination_links, "sinkStoreId": sink.get("sinkStoreId"), "checkpointStoreId": sink.get("checkpointStoreId"),
            "observerRuntimeId": observer.get("observerRuntimeId"),
            "dependencyMapSha256": sha256_bytes(canonical_json_bytes(placement)),
        },
        "monitor-or-clock-unproven": {"observerRuntimeId": observer.get("observerRuntimeId")},
        "disposal-or-evidence-unbound": destination_links,
    }


def _validate_bound_details(refusal: str, binding: dict, reasons: list[str], pinned_inputs: dict[str, str]) -> None:
    for field in ("command", "tool", "stagingBaseline"):
        if field in BINDING_FIELDS[refusal]:
            ref = binding[field]
            if not is_nonempty_str(ref.get("path")) or not is_sha256_digest(ref.get("sha256")):
                reasons.append(f"binding-reference-invalid:{field}")
            elif pinned_inputs.get(ref["path"]) != ref["sha256"]:
                reasons.append(f"binding-reference-unpinned:{field}")
    for field in ("producerPaths", "faultCases", "negativeChecks", "syntheticFields"):
        if field in BINDING_FIELDS[refusal] and not all(is_nonempty_str(value) for value in binding[field]):
            reasons.append(f"binding-list-invalid:{field}")
    if refusal == "common-cut-unproven":
        if not REQUIRED_PRODUCER_PATHS <= {path for path in binding["producerPaths"] if is_nonempty_str(path)}:
            reasons.append("binding-producer-paths-incomplete")
        for field in ("streams", "cursors"):
            if set(binding[field]) != {"admin", "user"}:
                reasons.append(f"binding-streams-incomplete:{field}")
    if refusal == "workload-or-fault-envelope-unbound":
        for name in ("records", "queue", "bytes", "cost", "setupMs", "caseMs", "catchUpMs", "teardownMs"):
            value = binding["budgets"].get(name)
            if type(value) not in (int, float) or (type(value) is float and not math.isfinite(value)) or value <= 0:
                reasons.append(f"binding-budget-missing-or-invalid:{name}")
        if not all(is_nonempty_str(binding["executionWindow"].get(key)) for key in ("startUtc", "hardStopUtc")):
            reasons.append("binding-execution-window-incomplete")
    if refusal == "monitor-or-clock-unproven":
        if binding["cadenceMs"] <= 0 or binding["clockUncertaintyMs"] < 0:
            reasons.append("binding-monitor-time-limits-invalid")
        if not all(is_nonempty_str(binding["timingMethods"].get(key)) for key in ("authoritativeEffect", "preSubmit")):
            reasons.append("binding-monitor-timing-methods-incomplete")


def evaluate_bindings_and_providers(
    manifest: dict,
    repo_root: Path,
    monitor_state: dict,
) -> tuple[list[dict], list[str]]:
    pinned_inputs = manifest["pinnedInputs"]
    unresolved: list[dict] = []
    extra_blockers: list[str] = []
    scope = _attempt_scope(manifest)
    links_by_refusal = _binding_links(manifest, monitor_state)
    bindings_by_refusal = {}
    reasons_by_refusal = {}
    historical_digests = {
        pinned_inputs[path] for path in REQUIRED_PINNED_PATHS
    } | {pinned_inputs[manifest["monitorAppointment"]["requestPath"]]}
    signature = manifest["monitorAppointment"].get("signature")
    if isinstance(signature, dict) and is_sha256_digest(signature.get("sha256")):
        historical_digests.add(signature["sha256"])

    for field, label in (("runId", "run-id"), ("attemptId", "attempt-id")):
        if not is_nonempty_str(scope[field]):
            extra_blockers.append(f"{label}-missing")
        elif not _valid_attempt_id(scope[field]):
            extra_blockers.append(f"{label}-invalid")

    for row in manifest["bindings"][:12]:
        refusal = row["refusal"]
        reasons: list[str] = []
        bindings_by_refusal[refusal] = row.get("binding")
        reasons_by_refusal[refusal] = reasons

        resp_roles = row.get("responsibleRoles")
        require(
            isinstance(resp_roles, list) and bool(resp_roles) and all(is_nonempty_str(r) for r in resp_roles),
            "responsible-roles-missing",
            f"Binding {refusal} must declare non-empty responsibleRoles.",
        )

        avail = row.get("availableOfflineEvidence")
        require(isinstance(avail, list) and bool(avail), "available-offline-evidence-missing",
                f"Binding {refusal} must cite availableOfflineEvidence with exact digests.")
        for idx, item in enumerate(avail):
            require(
                isinstance(item, dict)
                and is_nonempty_str(item.get("path"))
                and is_sha256_digest(item.get("sha256"))
                and is_nonempty_str(item.get("proves")),
                "available-offline-evidence-invalid",
                f"Binding {refusal} availableOfflineEvidence[{idx}] must include path, sha256, and proves.",
            )
            rel_path = item["path"]
            if rel_path in pinned_inputs:
                require(
                    pinned_inputs[rel_path] == item["sha256"],
                    "available-offline-evidence-digest-mismatch",
                    f"Binding {refusal} cites stale digest for {rel_path}.",
                )
            else:
                target = resolve_under_root(repo_root, rel_path)
                data = _read_file(target, "available-offline-evidence-digest-mismatch", relative_path=rel_path)
                require(sha256_bytes(data) == item["sha256"],
                        "available-offline-evidence-digest-mismatch",
                        f"Binding {refusal} offline evidence digest mismatch for {rel_path}.")

        limits = row.get("offlineLimits")
        if not (isinstance(limits, list) and bool(limits) and all(is_nonempty_str(x) for x in limits)):
            reasons.append("offline-limits-missing")

        deferred = row.get("deferredIsolatedAttemptProof")
        if not (isinstance(deferred, list) and bool(deferred) and all(is_nonempty_str(x) for x in deferred)):
            reasons.append("deferred-isolated-attempt-proof-missing")

        if not is_nonempty_str(row.get("owner")):
            reasons.append("owner-missing")

        binding = row.get("binding")
        binding_reasons = _validate_binding_value(binding, refusal, scope)
        reasons.extend(binding_reasons)
        if not binding_reasons:
            _validate_bound_details(refusal, binding, reasons, pinned_inputs)
            for field, expected in links_by_refusal.get(refusal, {}).items():
                if expected is not None and binding.get(field) != expected:
                    reasons.append(f"binding-placement-or-resource-mismatch:{field}")
        reasons.extend(_validate_evidence_entries(row, pinned_inputs, scope, historical_digests, binding_reasons))

        missing_owner_evidence = row.get("missingOfflineOwnerEvidence")
        if not isinstance(missing_owner_evidence, list):
            reasons.append("missing-owner-evidence-list-invalid")
        elif missing_owner_evidence:
            for item in missing_owner_evidence:
                require(
                    isinstance(item, dict)
                    and is_nonempty_str(item.get("item"))
                    and is_nonempty_str(item.get("responsibleRole")),
                    "missing-owner-evidence-malformed",
                    f"Binding {refusal} missingOfflineOwnerEvidence entries must include item and responsibleRole.",
                )
            reasons.append("missing-offline-owner-evidence")

        if refusal == "attempt-unbound":
            if not is_nonempty_str(manifest.get("runId")):
                reasons.append("run-id-missing")
            if not is_nonempty_str(manifest.get("attemptId")):
                reasons.append("attempt-id-missing")

    # Verify provider identities block (source, exporter, sink, observer).
    providers = manifest.get("providerIdentities")
    require(isinstance(providers, dict), "provider-identities-missing", "providerIdentities block is required.")
    for key, refusal in PROVIDER_BINDINGS.items():
        entry = providers.get(key)
        if entry is None:
            extra_blockers.append(f"provider-identity-unbound:{key}")
            continue
        require(isinstance(entry, dict), "provider-identity-invalid", f"providerIdentities.{key} must be an object.")
        if not is_nonempty_str(entry.get("id")) or not is_sha256_digest(entry.get("sha256")):
            extra_blockers.append(f"provider-identity-digest-missing:{key}")
            continue
        artifact_path = entry.get("artifactPath")
        require(
            is_nonempty_str(artifact_path) and artifact_path in pinned_inputs,
            "provider-identity-unpinned",
            f"providerIdentities.{key}.artifactPath '{artifact_path}' must be a non-empty path pinned in pinnedInputs.",
        )
        require(
            pinned_inputs[artifact_path] == entry["sha256"],
            "provider-identity-digest-mismatch",
            f"providerIdentities.{key} digest does not match pinnedInputs['{artifact_path}'].",
        )
        bound = bindings_by_refusal[refusal]
        if isinstance(bound, dict) and bound.get("provider") != entry:
            reasons_by_refusal[refusal].append(f"provider-identity-binding-mismatch:{key}")

    effect = bindings_by_refusal["effect-coverage-unproven"]
    cut = bindings_by_refusal["common-cut-unproven"]
    if isinstance(effect, dict) and isinstance(cut, dict):
        effect_paths, cut_paths = effect.get("producerPaths"), cut.get("producerPaths")
        if all(isinstance(paths, list) and all(is_nonempty_str(path) for path in paths)
               for paths in (effect_paths, cut_paths)):
            if set(effect_paths) != set(cut_paths):
                reasons_by_refusal["common-cut-unproven"].append("binding-producer-paths-mismatch")
    if monitor_state["appointed"]:
        resource_scope = monitor_state["resourceScope"]
        source = providers.get("source")
        if isinstance(source, dict) and source.get("id") != resource_scope["sourceId"]:
            reasons_by_refusal["isolated-source-unbound"].append("binding-monitor-source-mismatch")
        placement = manifest["evidenceDestinationAndPlacement"]
        sink = placement["sinkAndCheckpointPlacement"]
        if (placement["reconciliationStatus"] == "INDEPENDENT_VERIFIED"
                and resource_scope["kmsKeyRef"] not in sink["kmsKeyArnsOrRefs"]):
            reasons_by_refusal["durable-inventory-unproven"].append("binding-placement-or-resource-mismatch:kmsKeyRef")
        for field in ("sinkStoreId", "checkpointStoreId"):
            declared = sink.get(field)
            if declared is not None and declared != resource_scope[field]:
                reasons_by_refusal["durable-inventory-unproven"].append(f"binding-monitor-resource-mismatch:{field}")
    access = bindings_by_refusal["access-scope-unproven"]
    if isinstance(access, dict) and isinstance(access.get("principalScopes"), dict):
        bound_scopes = access["principalScopes"]
        for role in REQUIRED_PRINCIPAL_ROLES:
            entry = bound_scopes.get(role)
            principal = manifest["principals"][role]["principal"]
            if principal is not None and (
                not isinstance(entry, dict) or entry.get("principal") != principal or not is_nonempty_str(entry.get("scope"))
            ):
                reasons_by_refusal["access-scope-unproven"].append(f"binding-principal-scope-mismatch:{role}")

    for row in manifest["bindings"][:12]:
        reasons = reasons_by_refusal[row["refusal"]]
        if reasons:
            unresolved.append({
                "refusal": row["refusal"],
                "ownerRole": row["ownerRole"],
                "responsibleRoles": row["responsibleRoles"],
                "reasons": sorted(set(reasons)),
            })

    return unresolved, sorted(set(extra_blockers))


def verify_manifest(
    manifest: dict,
    *,
    repo_root: Path = DEFAULT_REPO_ROOT,
    mismatch_code: str = "pinned-input-digest-mismatch",
    administrator_public_key: Path | None = None,
) -> dict:
    _validate_json_values(manifest)
    raw_by_path = verify_pinned_inputs(manifest, repo_root, mismatch_code=mismatch_code)
    verify_story429_and_template(manifest, raw_by_path)
    principals, principal_blockers = validate_principals_structure(manifest)
    monitor_state = verify_monitor_appointment(manifest, raw_by_path, principals, repo_root, administrator_public_key)
    placement_state = verify_placement(manifest)
    unresolved, extra_blockers = evaluate_bindings_and_providers(manifest, repo_root, monitor_state)

    blockers = list(extra_blockers) + list(principal_blockers)
    if not monitor_state["appointed"]:
        blockers.append("monitor-appointment-pending")
    if not placement_state["verified"]:
        blockers.append("evidence-destination-placement-unresolved")
    for item in unresolved:
        blockers.append(item["refusal"])
    blockers = sorted(set(blockers))

    freeze_status = manifest.get("freezeStatus")
    if freeze_status == "WITHHELD_INCOMPLETE_EVIDENCE":
        require("frozenManifestSha256" in manifest and manifest["frozenManifestSha256"] is None,
                "withheld-manifest-has-digest",
                "Withheld manifest must keep frozenManifestSha256 null.")
        require(bool(blockers), "withheld-without-blockers",
                "Manifest marked WITHHELD_INCOMPLETE_EVIDENCE has no recorded blockers.")
        return {
            "status": "WITHHELD_INCOMPLETE_EVIDENCE",
            "frozenManifestSha256": None,
            "runReady": False,
            "ratifiedMaximumMs": None,
            "detachedAuthorizationUnset": True,
            "story414HoldsIntact": True,
            "monitorAppointment": monitor_state,
            "placementReconciliation": placement_state,
            "pinnedInputsVerified": len(manifest["pinnedInputs"]),
            "unresolvedCount": len(unresolved),
            "unresolvedBindings": unresolved,
            "blockers": blockers,
        }

    if freeze_status == "FROZEN_FOR_REVIEW":
        require("frozenManifestSha256" in manifest and manifest["frozenManifestSha256"] is None,
                "frozen-manifest-sha-must-be-null",
                "Canonical FROZEN_FOR_REVIEW manifest payload must keep frozenManifestSha256 null.")
        if blockers:
            raise PreflightRefusal(
                "WITHHELD_INCOMPLETE_EVIDENCE",
                "Cannot accept FROZEN_FOR_REVIEW while gaps remain.",
                {
                    "frozenManifestSha256": None,
                    "unresolvedBindings": unresolved,
                    "blockers": blockers,
                },
            )
        canonical = canonical_json_bytes(manifest)
        return {
            "status": "FROZEN_FOR_REVIEW",
            "frozenManifestSha256": sha256_bytes(canonical),
            "runReady": False,
            "ratifiedMaximumMs": None,
            "detachedAuthorizationUnset": True,
            "story414HoldsIntact": True,
            "monitorAppointment": monitor_state,
            "placementReconciliation": placement_state,
            "pinnedInputsVerified": len(manifest["pinnedInputs"]),
            "unresolvedCount": 0,
            "unresolvedBindings": [],
            "blockers": [],
            "providerIdentities": manifest["providerIdentities"],
        }

    raise PreflightRefusal("freeze-status-invalid", f"Unknown freezeStatus: {freeze_status}")


def freeze_manifest(
    manifest: dict, *, repo_root: Path = DEFAULT_REPO_ROOT, administrator_public_key: Path | None = None
) -> dict:
    """Validate completeness and emit canonical frozen manifest bytes and SHA-256 digest."""
    require(isinstance(manifest, dict), "malformed-json", "Manifest must be a JSON object.")
    _validate_json_values(manifest)
    require(
        manifest.get("freezeStatus") in ("WITHHELD_INCOMPLETE_EVIDENCE", "FROZEN_FOR_REVIEW"),
        "freeze-status-invalid",
        f"Unexpected freezeStatus: {manifest.get('freezeStatus')}",
    )
    require(
        "frozenManifestSha256" in manifest and manifest["frozenManifestSha256"] is None,
        "frozen-manifest-sha-must-be-null",
        "Manifest must keep frozenManifestSha256 null before freeze.",
    )

    raw_by_path = verify_pinned_inputs(manifest, repo_root)
    verify_story429_and_template(manifest, raw_by_path)
    principals, principal_blockers = validate_principals_structure(manifest)
    monitor_state = verify_monitor_appointment(manifest, raw_by_path, principals, repo_root, administrator_public_key)
    placement_state = verify_placement(manifest)
    unresolved, extra_blockers = evaluate_bindings_and_providers(manifest, repo_root, monitor_state)

    blockers = list(extra_blockers) + list(principal_blockers)
    if not monitor_state["appointed"]:
        blockers.append("monitor-appointment-pending")
    if not placement_state["verified"]:
        blockers.append("evidence-destination-placement-unresolved")
    for item in unresolved:
        blockers.append(item["refusal"])
    blockers = sorted(set(blockers))

    if blockers:
        raise PreflightRefusal(
            "WITHHELD_INCOMPLETE_EVIDENCE",
            f"Freeze withheld: {len(unresolved)} unresolved technical binding(s) and {len(blockers)} total blocker(s).",
            {
                "frozenManifestSha256": None,
                "unresolvedBindings": unresolved,
                "blockers": blockers,
            },
        )

    frozen_copy = deepcopy(manifest)
    frozen_copy["freezeStatus"] = "FROZEN_FOR_REVIEW"
    frozen_copy["frozenManifestSha256"] = None
    canonical = canonical_json_bytes(frozen_copy)
    digest = sha256_bytes(canonical)
    return {
        "status": "FROZEN_FOR_REVIEW",
        "frozenManifestSha256": digest,
        "canonicalBytes": canonical,
        "runReady": False,
        "ratifiedMaximumMs": None,
        "detachedAuthorizationUnset": True,
        "story414HoldsIntact": True,
        "monitorAppointment": monitor_state,
        "placementReconciliation": placement_state,
        "pinnedInputsVerified": len(frozen_copy["pinnedInputs"]),
        "providerIdentities": frozen_copy["providerIdentities"],
    }


def verify_frozen_bytes(
    frozen_bytes: bytes,
    expected_digest: str,
    *,
    repo_root: Path = DEFAULT_REPO_ROOT,
    administrator_public_key: Path | None = None,
) -> dict:
    """Independently rehash frozen bytes and re-verify every pinned input; fail closed on any 1-byte mutation."""
    require(is_sha256_digest(expected_digest), "fresh-review-required",
            "Expected frozen manifest digest must be sha256:<64-hex>.")
    actual_digest = sha256_bytes(frozen_bytes)
    if actual_digest != expected_digest:
        raise PreflightRefusal(
            "fresh-review-required",
            "Frozen manifest digest mismatch; prior review no longer applies.",
            {"expected": expected_digest, "actual": actual_digest},
        )
    try:
        manifest = load_json_bytes(frozen_bytes, "frozen-manifest")
        canonical = canonical_json_bytes(manifest)
    except PreflightRefusal as exc:
        raise PreflightRefusal("fresh-review-required", exc.message, exc.details) from exc

    if canonical != frozen_bytes:
        raise PreflightRefusal(
            "fresh-review-required",
            "Frozen manifest bytes are not canonical sorted-key JSON; fresh review required.",
        )

    require(manifest.get("freezeStatus") == "FROZEN_FOR_REVIEW" and manifest.get("frozenManifestSha256") is None,
            "fresh-review-required", "Frozen manifest header invalid.")

    try:
        report = verify_manifest(
            manifest, repo_root=repo_root, mismatch_code="fresh-review-required",
            administrator_public_key=administrator_public_key,
        )
    except PreflightRefusal as exc:
        if exc.code == "fresh-review-required":
            raise
        raise PreflightRefusal("fresh-review-required", f"Frozen packet failed re-verification: {exc.code}: {exc.message}",
                               {"underlyingCode": exc.code, **exc.details}) from exc

    require(report["frozenManifestSha256"] == expected_digest, "fresh-review-required",
            "Recomputed canonical digest did not match expected digest.")
    return {**report, "status": "VERIFIED_FROZEN"}


class _SingleValue(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        require(getattr(namespace, self.dest) is None, "invalid-arguments", f"Repeated option {option_string}.")
        setattr(namespace, self.dest, values)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--manifest", type=Path, action=_SingleValue, help="Path to preflight manifest JSON")
    parser.add_argument("--repo-root", type=Path, action=_SingleValue, help="Repository root for pinned paths")
    parser.add_argument("--administrator-public-key", type=Path, action=_SingleValue,
                        help="Independently approved Ed25519 public key file outside the repository")
    parser.add_argument("--freeze", action="store_true", help="Require complete packet and emit frozen canonical digest")
    parser.add_argument("--write-frozen", type=Path, action=_SingleValue, help="Output path for canonical frozen bytes")
    parser.add_argument("--verify-frozen", type=Path, action=_SingleValue, help="Rehash and verify a frozen manifest")
    parser.add_argument("--expected-digest", action=_SingleValue, help="Expected sha256:<hex> digest for --verify-frozen")

    try:
        args = parser.parse_args(argv)
        verification_inputs = {
            "repo_root": args.repo_root or DEFAULT_REPO_ROOT,
            "administrator_public_key": args.administrator_public_key,
        }
        require(args.write_frozen is None or args.freeze, "invalid-arguments", "--write-frozen requires --freeze.")
        require(args.expected_digest is None or args.verify_frozen is not None, "invalid-arguments",
                "--expected-digest requires --verify-frozen.")
        if args.verify_frozen is not None:
            require(not args.freeze and args.manifest is None, "invalid-arguments",
                    "--verify-frozen cannot be combined with --freeze or --manifest.")
            require(bool(args.expected_digest), "fresh-review-required",
                    "--expected-digest is required with --verify-frozen.")
            raw = _read_file(args.verify_frozen, "fresh-review-required")
            result = verify_frozen_bytes(raw, args.expected_digest, **verification_inputs)
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0

        manifest = load_json_file(args.manifest or DEFAULT_MANIFEST)
        if args.freeze:
            frozen = freeze_manifest(manifest, **verification_inputs)
            canonical_bytes = frozen.pop("canonicalBytes")
            if args.write_frozen is not None:
                with args.write_frozen.open("xb") as output:
                    output.write(canonical_bytes)
            print(json.dumps(frozen, indent=2, sort_keys=True))
            return 0

        report = verify_manifest(manifest, **verification_inputs)
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0
    except PreflightRefusal as refusal:
        payload = {"status": "REFUSED", "code": refusal.code, "message": refusal.message, "details": refusal.details}
        print(json.dumps(payload, indent=2, sort_keys=True), file=sys.stderr)
        return 1
    except (OSError, ValueError) as exc:
        print(json.dumps({"status": "REFUSED", "code": "io-error", "message": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
