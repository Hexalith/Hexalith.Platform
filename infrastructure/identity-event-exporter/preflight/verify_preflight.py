#!/usr/bin/env python3
"""Offline Story 4.30 measurement preflight verifier, canonical freezer, and rehasher."""

from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import sys


HERE = Path(__file__).resolve().parent
DEFAULT_MANIFEST = HERE / "attempt-manifest.draft.json"
DEFAULT_REPO_ROOT = HERE.parents[2]

TEMPLATE_PATH = "_bmad-output/specs/spec-identity-event-capture-lag-measurement/attempt-manifest.template.json"
VERIFICATION_S414_PATH = (
    "_bmad-output/initiative-platform/walkthrough-s414-stage1-successor/"
    "custody/provisioning/verification.draft.json"
)
BUILD_RECEIPT_PATH = "infrastructure/identity-event-exporter/evidence/build-receipt.json"
EXPORTER_ARTIFACT_PATH = "infrastructure/identity-event-exporter/evidence/identity-event-exporter.pyz"
ISOLATED_PROFILE_PATH = "infrastructure/identity-event-exporter/evidence/isolated-offline.json"
STAGING_PROFILE_PATH = "infrastructure/identity-event-exporter/evidence/staging-intended.json"
OBSERVATIONS_PATH = "infrastructure/identity-event-exporter/evidence/observations.json"

REQUIRED_PINNED_PATHS = (
    BUILD_RECEIPT_PATH,
    EXPORTER_ARTIFACT_PATH,
    ISOLATED_PROFILE_PATH,
    STAGING_PROFILE_PATH,
    OBSERVATIONS_PATH,
    TEMPLATE_PATH,
    VERIFICATION_S414_PATH,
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
    "networkZones",
    "dnsZones",
    "tlsTrustRoots",
    "identityDomains",
    "kmsKeyArnsOrRefs",
    "adminDomains",
)

SHA256_RE = re.compile(r"^sha256:[0-9a-f]{64}$")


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
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return raw.encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def is_sha256_digest(value: object) -> bool:
    return isinstance(value, str) and bool(SHA256_RE.match(value))


def is_nonempty_str(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _prefixed_sha(value: object, code: str, label: str) -> str:
    require(isinstance(value, str), code, f"{label} must be a hex digest string.")
    prefixed = "sha256:" + value
    require(is_sha256_digest(prefixed), code, f"{label} must be a 64-char lowercase hex SHA-256.")
    return prefixed


def load_json_bytes(raw: bytes, label: str) -> dict:
    try:
        parsed = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields)
    except PreflightRefusal:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise PreflightRefusal("malformed-json", f"Invalid JSON in {label}: {exc}") from exc
    require(isinstance(parsed, dict), "malformed-json", f"Top-level JSON object expected in {label}.")
    return parsed


def load_json_file(path: Path) -> dict:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise PreflightRefusal("missing-file", f"Cannot read {path}: {exc}") from exc
    return load_json_bytes(raw, str(path))


def resolve_under_root(repo_root: Path, rel_path: str) -> Path:
    require(is_nonempty_str(rel_path), "invalid-path", "Pinned path must be a non-empty string.")
    candidate_rel = Path(rel_path)
    require(not candidate_rel.is_absolute(), "path-out-of-scope", f"Absolute path refused: {rel_path}")
    root_resolved = repo_root.resolve()
    target = (root_resolved / candidate_rel).resolve()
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
        if not target.is_file():
            raise PreflightRefusal(mismatch_code, f"Pinned input file missing: {rel_path}", {"path": rel_path})
        data = target.read_bytes()
        actual = sha256_bytes(data)
        if actual != expected:
            raise PreflightRefusal(
                mismatch_code,
                f"Pinned input digest mismatch for {rel_path}.",
                {"path": rel_path, "expected": expected, "actual": actual},
            )
        raw_by_path[rel_path] = data
    return raw_by_path


def verify_story429_and_template(manifest: dict, raw_by_path: dict[str, bytes]) -> tuple[dict, dict]:
    require(manifest.get("schema") == "hexalith.story-430.attempt-manifest-preflight.v1",
            "schema-invalid", "Unexpected preflight manifest schema.")
    require(manifest.get("templateSchema") == "hexalith.story-419.attempt-manifest-template.v1",
            "template-schema-invalid", "Unexpected templateSchema.")
    require(manifest.get("runReady") is False, "run-ready-must-be-false", "runReady must remain false.")
    require(manifest.get("ratifiedMaximumMs") is None, "ratified-maximum-must-be-null",
            "ratifiedMaximumMs must remain null.")
    require(manifest.get("story414") == EXPECTED_STORY_414, "story-414-hold-changed",
            "Story 4.14 hold block drifted from required hold state.")
    require(manifest.get("downstreamGates") == EXPECTED_DOWNSTREAM_GATES, "downstream-gates-changed",
            "downstreamGates drifted from required held gate values.")

    template = load_json_bytes(raw_by_path[TEMPLATE_PATH], TEMPLATE_PATH)
    require(template.get("schema") == "hexalith.story-419.attempt-manifest-template.v1",
            "template-schema-invalid", "Template schema mismatch.")
    require(template.get("runReady") is False and template.get("ratifiedMaximumMs") is None,
            "template-authority-changed", "Template authority defaults drifted.")
    require(template.get("story414") == EXPECTED_STORY_414, "story-414-hold-changed",
            "Template Story 4.14 hold block drifted.")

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

    for index, (row, tpl_row) in enumerate(zip(bindings, template_bindings)):
        require(isinstance(row, dict) and isinstance(tpl_row, dict), "binding-malformed",
                f"Binding index {index} must be an object.")
        for key in ("refusal", "ownerRole", "requires"):
            require(row.get(key) == tpl_row.get(key), "binding-template-mismatch",
                    f"Binding index {index} field {key} differs from attempt-manifest.template.json.")
        if tpl_row.get("detached") is True:
            require(row.get("detached") is True, "detached-authorization-must-be-unset",
                    "Detached row must keep detached=true.")
            require(
                row.get("owner") is None and row.get("binding") is None and row.get("evidence") is None,
                "detached-authorization-must-be-unset",
                "Detached row separate-authorization-absent must remain unset (owner, binding, evidence all null).",
            )
        else:
            require(row.get("detached") is not True, "binding-template-mismatch",
                    f"Technical binding {row.get('refusal')} must not be marked detached.")

    # Cross-check Story 4.29 candidate provenance against build-receipt.json and both profiles.
    candidate = manifest.get("story429Candidate")
    require(isinstance(candidate, dict), "candidate-block-missing", "story429Candidate block is required.")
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
    require(isinstance(receipt_artifact.get("size"), int) and artifact.get("size") == receipt_artifact.get("size"),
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
            and p_art.get("size") == artifact.get("size"),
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


def verify_monitor_appointment(
    manifest: dict,
    raw_by_path: dict[str, bytes],
    principals: dict[str, dict[str, str | None]],
) -> dict:
    monitor_ref = manifest["monitorAppointment"]
    req_path = monitor_ref["requestPath"]
    record = load_json_bytes(raw_by_path[req_path], req_path)
    pinned_inputs = manifest["pinnedInputs"]

    require(record.get("schema") == "hexalith.story-430.monitor-appointment-request.v1",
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

    boundaries = record.get("authorityBoundaries")
    require(
        isinstance(boundaries, dict)
        and boundaries.get("canExportEvents") is False
        and boundaries.get("canPublishCheckpoint") is False
        and boundaries.get("canMutateSourceOrSink") is False
        and boundaries.get("canDeleteCopies") is False
        and boundaries.get("runReady") is False
        and boundaries.get("ratifiedMaximumMs") is None,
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

    status = record.get("status")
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
            and record.get("appointmentEvidence") is None,
            "monitor-pending-fields-nonnull",
            "Pending monitor appointment must keep owner, principal, credentialReference, and evidence null.",
        )
        return {"status": status, "appointed": False, "owner": None, "principal": None}

    if status == "APPOINTED":
        owner = record.get("appointedOwner")
        principal = record.get("scopedPrincipal")
        cred_ref = record.get("credentialReference")
        evidence = record.get("appointmentEvidence")
        require(is_nonempty_str(owner), "monitor-owner-missing", "Appointed monitor requires appointedOwner.")
        require(is_nonempty_str(principal), "monitor-principal-missing", "Appointed monitor requires scopedPrincipal.")
        require(is_nonempty_str(cred_ref), "monitor-credential-ref-missing",
                "Appointed monitor requires value-free credentialReference.")
        require(isinstance(evidence, dict), "monitor-evidence-invalid",
                "Appointed monitor requires appointmentEvidence object.")
        ev_ref = evidence.get("reference") if evidence.get("reference") is not None else evidence.get("path")
        if evidence.get("reference") is not None and evidence.get("path") is not None:
            require(evidence["reference"] == evidence["path"], "monitor-evidence-invalid",
                    "appointmentEvidence reference and path must match when both are provided.")
        require(is_nonempty_str(ev_ref) and is_sha256_digest(evidence.get("sha256")),
                "monitor-evidence-invalid",
                "Appointed monitor requires appointmentEvidence with pinned path/reference and sha256 digest.")
        require(ev_ref in pinned_inputs, "monitor-evidence-unpinned",
                f"appointmentEvidence reference '{ev_ref}' must be pinned in pinnedInputs.")
        require(pinned_inputs[ev_ref] == evidence["sha256"], "monitor-evidence-digest-mismatch",
                f"appointmentEvidence digest does not match pinnedInputs['{ev_ref}'].")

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

        for role_key in ("exporter", "checkpointPublisher"):
            entry = principals[role_key]
            if is_nonempty_str(entry["owner"]):
                disallowed_owners.add(_norm(entry["owner"]))
            if is_nonempty_str(entry["principal"]):
                disallowed_principals.add(_norm(entry["principal"]))
        for role_key in ("operator", "cleanupOwner"):
            entry = principals[role_key]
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
            f"Appointed monitor owner '{owner}' overlaps with exporter or checkpoint publisher.",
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

        return {"status": status, "appointed": True, "owner": owner, "principal": principal}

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


def _validate_binding_value(binding_val: object) -> list[str]:
    if binding_val is None:
        return ["binding-missing"]
    if isinstance(binding_val, str):
        return [] if binding_val.strip() else ["binding-missing"]
    if isinstance(binding_val, dict):
        if not binding_val:
            return ["binding-missing"]
        nested_reasons: set[str] = set()
        _find_incomplete_nested(binding_val, nested_reasons)
        return sorted(nested_reasons)
    return ["binding-invalid-type"]


def _validate_evidence_entries(evidence: object, pinned_inputs: dict[str, str], refusal: str) -> list[str]:
    reasons: list[str] = []
    if evidence is None:
        return ["evidence-missing"]
    entries = [evidence] if isinstance(evidence, dict) else evidence
    if not isinstance(entries, list) or not entries:
        return ["evidence-empty-or-invalid"]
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
    return reasons


def evaluate_bindings_and_providers(
    manifest: dict,
    repo_root: Path,
    raw_by_path: dict[str, bytes],
) -> tuple[list[dict], list[str]]:
    pinned_inputs = manifest["pinnedInputs"]
    unresolved: list[dict] = []
    extra_blockers: list[str] = []

    if not is_nonempty_str(manifest.get("runId")):
        extra_blockers.append("run-id-missing")
    if not is_nonempty_str(manifest.get("attemptId")):
        extra_blockers.append("attempt-id-missing")

    for row in manifest["bindings"][:12]:
        refusal = row["refusal"]
        reasons: list[str] = []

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
                require(target.is_file() and sha256_bytes(target.read_bytes()) == item["sha256"],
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

        reasons.extend(_validate_binding_value(row.get("binding")))
        reasons.extend(_validate_evidence_entries(row.get("evidence"), pinned_inputs, refusal))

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

        if reasons:
            unresolved.append({
                "refusal": refusal,
                "ownerRole": row["ownerRole"],
                "responsibleRoles": resp_roles,
                "reasons": sorted(set(reasons)),
            })

    # Verify provider identities block (source, exporter, sink, observer).
    providers = manifest.get("providerIdentities")
    require(isinstance(providers, dict), "provider-identities-missing", "providerIdentities block is required.")
    for key in ("source", "exporter", "sink", "observer"):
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

    return unresolved, sorted(set(extra_blockers))


def verify_manifest(
    manifest: dict,
    *,
    repo_root: Path = DEFAULT_REPO_ROOT,
    mismatch_code: str = "pinned-input-digest-mismatch",
) -> dict:
    raw_by_path = verify_pinned_inputs(manifest, repo_root, mismatch_code=mismatch_code)
    verify_story429_and_template(manifest, raw_by_path)
    principals, principal_blockers = validate_principals_structure(manifest)
    monitor_state = verify_monitor_appointment(manifest, raw_by_path, principals)
    placement_state = verify_placement(manifest)
    unresolved, extra_blockers = evaluate_bindings_and_providers(manifest, repo_root, raw_by_path)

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
        require(manifest.get("frozenManifestSha256") is None, "withheld-manifest-has-digest",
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
        require(manifest.get("frozenManifestSha256") is None, "frozen-manifest-sha-must-be-null",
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


def freeze_manifest(manifest: dict, *, repo_root: Path = DEFAULT_REPO_ROOT) -> dict:
    """Validate completeness and emit canonical frozen manifest bytes and SHA-256 digest."""
    require(isinstance(manifest, dict), "malformed-json", "Manifest must be a JSON object.")
    require(
        manifest.get("freezeStatus") in ("WITHHELD_INCOMPLETE_EVIDENCE", "FROZEN_FOR_REVIEW"),
        "freeze-status-invalid",
        f"Unexpected freezeStatus: {manifest.get('freezeStatus')}",
    )
    require(
        manifest.get("frozenManifestSha256") is None,
        "frozen-manifest-sha-must-be-null",
        "Manifest must keep frozenManifestSha256 null before freeze.",
    )

    raw_by_path = verify_pinned_inputs(manifest, repo_root)
    verify_story429_and_template(manifest, raw_by_path)
    principals, principal_blockers = validate_principals_structure(manifest)
    monitor_state = verify_monitor_appointment(manifest, raw_by_path, principals)
    placement_state = verify_placement(manifest)
    unresolved, extra_blockers = evaluate_bindings_and_providers(manifest, repo_root, raw_by_path)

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
    except PreflightRefusal as exc:
        raise PreflightRefusal("fresh-review-required", exc.message, exc.details) from exc

    if canonical_json_bytes(manifest) != frozen_bytes:
        raise PreflightRefusal(
            "fresh-review-required",
            "Frozen manifest bytes are not canonical sorted-key JSON; fresh review required.",
        )

    require(manifest.get("freezeStatus") == "FROZEN_FOR_REVIEW" and manifest.get("frozenManifestSha256") is None,
            "fresh-review-required", "Frozen manifest header invalid.")

    try:
        report = verify_manifest(manifest, repo_root=repo_root, mismatch_code="fresh-review-required")
    except PreflightRefusal as exc:
        if exc.code == "fresh-review-required":
            raise
        raise PreflightRefusal("fresh-review-required", f"Frozen packet failed re-verification: {exc.code}: {exc.message}",
                               {"underlyingCode": exc.code, **exc.details}) from exc

    require(report["frozenManifestSha256"] == expected_digest, "fresh-review-required",
            "Recomputed canonical digest did not match expected digest.")
    return {**report, "status": "VERIFIED_FROZEN"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST, help="Path to preflight manifest JSON")
    parser.add_argument("--repo-root", type=Path, default=DEFAULT_REPO_ROOT, help="Repository root for pinned paths")
    parser.add_argument("--freeze", action="store_true", help="Require complete packet and emit frozen canonical digest")
    parser.add_argument("--write-frozen", type=Path, help="Optional output path for canonical frozen manifest bytes")
    parser.add_argument("--verify-frozen", type=Path, help="Independently rehash and verify a frozen manifest file")
    parser.add_argument("--expected-digest", help="Expected sha256:<hex> digest for --verify-frozen")
    args = parser.parse_args(argv)

    try:
        if args.verify_frozen is not None:
            require(bool(args.expected_digest), "fresh-review-required",
                    "--expected-digest is required with --verify-frozen.")
            raw = args.verify_frozen.read_bytes()
            result = verify_frozen_bytes(raw, args.expected_digest, repo_root=args.repo_root)
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0

        manifest = load_json_file(args.manifest)
        if args.freeze:
            frozen = freeze_manifest(manifest, repo_root=args.repo_root)
            canonical_bytes = frozen.pop("canonicalBytes")
            if args.write_frozen is not None:
                args.write_frozen.write_bytes(canonical_bytes)
            print(json.dumps(frozen, indent=2, sort_keys=True))
            return 0

        report = verify_manifest(manifest, repo_root=args.repo_root)
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0
    except PreflightRefusal as refusal:
        payload = {"status": "REFUSED", "code": refusal.code, "message": refusal.message, "details": refusal.details}
        print(json.dumps(payload, indent=2, sort_keys=True), file=sys.stderr)
        return 1
    except OSError as exc:
        print(json.dumps({"status": "REFUSED", "code": "io-error", "message": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
