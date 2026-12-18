"""Offline validator for the commissioned Story 4.14 independent archive authority package.

No network, cluster, or credential access. Validates sole-operator technical principal
separation, complete effect-path coverage, retention/timing bounds, carried-forward
qualification controls, and strict operational hold invariants.
"""

from pathlib import Path
import hashlib
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]

REQUIRED_FALSE_HOLDS = (
    "authorizationGranted",
    "provisioningAuthorized",
    "liveQualificationAuthorized",
    "storageChangesAuthorized",
    "signerEnrollmentAuthorized",
    "credentialIssuanceAuthorized",
    "liveAcceptance",
    "stage1Released",
    "timesheetsDeploymentAuthorized",
)

REQUIRED_PRINCIPALS = {
    "policyAdministrator",
    "evidenceSource",
    "archiveIntake",
    "archiveWitnessReader",
    "archiveSealReader",
    "auditCustody",
    "auditVersionReader",
    "independentVerifier",
    "protectedRunRegistry",
    "apply",
    "observer",
    "applySigner",
    "observerSigner",
    "retentionWitness",
    "routineAdministrator",
    "attemptStoreWriter",
    "recoveryPrincipal",
    "temporaryProvisioner",
}

REQUIRED_FAMILIES = {
    "object-requests-and-archive-configuration",
    "iam-host-backend-and-emergency-administration",
    "external-policy-jobs-signers-and-protected-registry",
    "source-publishing-and-independent-custody",
}

REQUIRED_EXCLUDED_STORES = {
    "hexalith-staging-attempt-store",
    "hexalith-recovery-points",
}

REQUIRED_REVIEW_REQUIREMENTS = {
    "independentChangeHistory",
    "completeDeliveryThroughEachCutoff",
    "exactActorBytesAndVersion",
    "independentRetention",
    "soleOperatorSeparation",
    "timingBudget",
    "carriedForwardQualificationControls",
    "stage1HoldBoundary",
}

AUDIT_CUSTODY_PROHIBITED_PRINCIPALS = {
    "policyAdministrator",
    "evidenceSource",
    "archiveIntake",
    "archiveWitnessReader",
    "archiveSealReader",
    "auditVersionReader",
    "independentVerifier",
    "protectedRunRegistry",
    "apply",
    "observer",
    "applySigner",
    "observerSigner",
    "retentionWitness",
    "routineAdministrator",
    "attemptStoreWriter",
    "recoveryPrincipal",
    "temporaryProvisioner",
}

ARCHIVE_NO_DIRECT_ACCESS_PRINCIPALS = {
    "policyAdministrator",
    "protectedRunRegistry",
    "apply",
    "observer",
    "applySigner",
    "observerSigner",
    "retentionWitness",
    "routineAdministrator",
    "attemptStoreWriter",
    "recoveryPrincipal",
}


def require(condition, message="authority package validation failed"):
    if not condition:
        raise ValueError(message)


def read_json(path):
    raw = Path(path).read_bytes()
    data = json.loads(raw.decode("utf-8"))
    require(isinstance(data, dict), f"expected JSON object in {path}")
    return data, hashlib.sha256(raw).hexdigest()


def check_holds(holds, required_keys):
    require(isinstance(holds, dict), "holds must be an object")
    for key in required_keys:
        require(holds.get(key) is False, f"hold flag {key} must remain false")
    require(
        holds.get("applicationDeploymentAuthority") == "withheld",
        "applicationDeploymentAuthority must remain withheld",
    )


def check_principals(authority_map, role_review):
    sole = authority_map.get("soleOperatorModel")
    require(isinstance(sole, dict), "soleOperatorModel required")
    require(sole.get("singleAuthoritySuppressionDisallowed") is True,
            "singleAuthoritySuppressionDisallowed must be true")
    require(sole.get("effectiveSeparationVerifiedLive") is False,
            "effectiveSeparationVerifiedLive must remain false offline")

    principals = authority_map.get("principals")
    require(isinstance(principals, list) and principals, "principals list required")

    by_id = {}
    proposed_names = set()
    custody_domains = set()
    execution_envs = set()
    namespaces = set()

    for entry in principals:
        require(isinstance(entry, dict), "principal entry must be an object")
        pid = entry.get("id")
        require(isinstance(pid, str) and pid and pid not in by_id, f"duplicate or invalid principal id: {pid}")
        by_id[pid] = entry

        proposed = entry.get("proposedPrincipal")
        require(isinstance(proposed, str) and proposed and proposed not in proposed_names,
                f"duplicate or invalid proposedPrincipal: {proposed}")
        proposed_names.add(proposed)

        domain = entry.get("keyCustodyDomain")
        require(isinstance(domain, str) and domain and domain not in custody_domains,
                f"duplicate or invalid keyCustodyDomain: {domain}")
        custody_domains.add(domain)

        env = entry.get("executionEnvironment")
        require(isinstance(env, str) and env and env not in execution_envs,
                f"duplicate or invalid executionEnvironment: {env}")
        execution_envs.add(env)

        ns = entry.get("signingNamespace")
        if ns is not None:
            require(isinstance(ns, str) and ns and ns not in namespaces,
                    f"duplicate or invalid signingNamespace: {ns}")
            namespaces.add(ns)

        require(isinstance(entry.get("allowedOperations"), list), f"allowedOperations must be list for {pid}")
        require(isinstance(entry.get("forbiddenDomains"), list) and entry["forbiddenDomains"],
                f"forbiddenDomains must be non-empty list for {pid}")
        require(isinstance(entry.get("recoveryControl"), str) and entry["recoveryControl"].strip(),
                f"recoveryControl required for {pid}")

    require(set(by_id) == REQUIRED_PRINCIPALS,
            f"principal roster mismatch: expected {sorted(REQUIRED_PRINCIPALS)}, got {sorted(by_id)}")

    # Verify v1 evidence-signer namespaces match receipt-role-review-20261214.json
    expected_v1_ns = {
        "apply": ("applySigner", None),
        "observer": ("observerSigner", None),
        "retentionWitness": ("retentionWitness", None),
    }
    reviewed_roles = {row["role"]: row["namespace"] for row in role_review.get("roleAssignments", [])}
    require(set(reviewed_roles) == set(expected_v1_ns), "v1 role review assignments mismatch")
    for role, (principal_id, _) in expected_v1_ns.items():
        require(
            by_id[principal_id]["signingNamespace"] == reviewed_roles[role],
            f"v1 signingNamespace drift for {principal_id}",
        )

    # Verify strict custody separation
    for pid in AUDIT_CUSTODY_PROHIBITED_PRINCIPALS:
        require(
            "audit-custody-admin" in by_id[pid]["forbiddenDomains"],
            f"{pid} must explicitly forbid audit-custody-admin",
        )
    for pid in ARCHIVE_NO_DIRECT_ACCESS_PRINCIPALS:
        require(
            "archive-direct-object-access" in by_id[pid]["forbiddenDomains"],
            f"{pid} must explicitly forbid archive-direct-object-access",
        )
    for pid in ("routineAdministrator", "attemptStoreWriter", "recoveryPrincipal"):
        require(by_id[pid]["allowedOperations"] == [], f"excluded principal {pid} must have no allowedOperations")

    # Evidence source must not be able to alter audit keys, routing, or retention
    require(
        {"audit-custody-admin", "audit-key-release", "audit-routing-change", "audit-retention-change"}
        <= set(by_id["evidenceSource"]["forbiddenDomains"]),
        "evidenceSource must forbid audit key/routing/retention admin",
    )
    # Audit custody must not be able to forge evidence source or write archive objects
    require(
        {"archive-object-write", "evidence-source-signing", "apply-execution", "observer-execution"}
        <= set(by_id["auditCustody"]["forbiddenDomains"]),
        "auditCustody must forbid archive writes, source signing, and apply/observer execution",
    )
    # Independent verifier must be strictly read-only
    require(
        {"archive-object-write", "audit-custody-admin", "apply-execution", "evidence-source-signing", "policy-mutation"}
        <= set(by_id["independentVerifier"]["forbiddenDomains"]),
        "independentVerifier must remain strictly read-only",
    )
    # Bootstrap provisioner must not participate in qualification or Stage 1 runs
    require(
        {"qualification-run-participation", "stage1-run-participation"}
        <= set(by_id["temporaryProvisioner"]["forbiddenDomains"]),
        "temporaryProvisioner must be barred from qualification and Stage 1 runs",
    )
    return len(by_id)


def check_effect_paths(authority_map):
    rows = authority_map.get("effectPathCoverageMap")
    require(isinstance(rows, list) and len(rows) >= 6, "effectPathCoverageMap must contain all required rows")
    seen_ids = set()
    seen_families = set()
    required_str_fields = (
        "id",
        "family",
        "resource",
        "operation",
        "principalOrAuthority",
        "delegationOrRecoveryChain",
        "authoritySourceOrRule",
        "enforcementPoint",
        "independentReader",
        "dispositionFence",
        "emergencyInvalidationPath",
        "preProvisioningProofRequired",
    )
    for row in rows:
        require(isinstance(row, dict), "effect-path row must be an object")
        for field in required_str_fields:
            value = row.get(field)
            require(isinstance(value, str) and value.strip(), f"effect-path field {field} missing or empty")
        require(row["id"] not in seen_ids, f"duplicate effect-path id: {row['id']}")
        seen_ids.add(row["id"])
        require(row["family"] in REQUIRED_FAMILIES, f"unknown effect-path family: {row['family']}")
        seen_families.add(row["family"])
        require(
            row.get("controlMode") in ("enforced-denial", "effect-time-source-and-fence"),
            f"invalid controlMode in {row['id']}",
        )
        require(row.get("verifiedLive") is False, f"verifiedLive must remain false in {row['id']}")

    require(seen_families == REQUIRED_FAMILIES,
            f"missing effect-path families: {sorted(REQUIRED_FAMILIES - seen_families)}")
    return len(rows)


def check_retention_and_timing(authority_map):
    domains = authority_map.get("retentionDomains")
    require(isinstance(domains, dict) and set(domains) == {"archive", "auditCustody"},
            "retentionDomains must define archive and auditCustody")
    for name, domain in domains.items():
        require(domain.get("mode") == "COMPLIANCE", f"{name} retention mode must be COMPLIANCE")
        require(domain.get("minimumRetentionSeconds") == 30 * 86400,
                f"{name} minimumRetentionSeconds must equal 2592000")
        require(domain.get("retentionStartEvent") == "writtenAtUtc",
                f"{name} retentionStartEvent must be writtenAtUtc")
        require(domain.get("encryptedRequired") is True, f"{name} must require encryption")
        require(domain.get("exactVersionReadbackRequired") is True,
                f"{name} must require exact-version readback")
        require(isinstance(domain.get("coveredObjects"), list) and len(domain["coveredObjects"]) >= 4,
                f"{name} must list all covered objects")
    require(domains["auditCustody"].get("separateKeyAndRecoveryBoundary") is True,
            "auditCustody must require separateKeyAndRecoveryBoundary")
    require(domains["archive"]["independentReader"] != domains["auditCustody"]["independentReader"],
            "archive and auditCustody readers must be distinct")

    timing = authority_map.get("timingBudget")
    require(isinstance(timing, dict), "timingBudget required")
    require(timing.get("maxDecisionSeconds") == 900, "maxDecisionSeconds must be 900")
    require(timing.get("clockStartEvent") == "first-target-observation-start",
            "clockStartEvent must be first-target-observation-start")
    require(timing.get("strictlyBeforeEarliestExpiry") is True,
            "strictlyBeforeEarliestExpiry must be true")
    require(timing.get("illustrativeNotMeasured") is True,
            "illustrativeNotMeasured must remain true until live timing measurement")
    segments = timing.get("segments")
    require(isinstance(segments, list) and len(segments) == 5, "timingBudget must list 5 segments")
    total_allocated = sum(seg["allocatedSeconds"] for seg in segments)
    reserve = timing.get("uncertaintyReserveSeconds")
    require(isinstance(reserve, int) and reserve > 0, "uncertaintyReserveSeconds must be positive")
    require(all(isinstance(seg.get("allocatedSeconds"), int) and seg["allocatedSeconds"] > 0 for seg in segments),
            "every segment allocation must be a positive integer")
    require(total_allocated + reserve <= timing["maxDecisionSeconds"],
            "allocated segments plus uncertainty reserve exceed 900 s ceiling")
    return total_allocated


def check_qualification_controls(authority_map, provisioning_verification):
    excluded = authority_map.get("excludedScope")
    require(isinstance(excluded, dict), "excludedScope required")
    require(REQUIRED_EXCLUDED_STORES <= set(excluded.get("stores", [])),
            "existing staging attempt and recovery stores must stay excluded")
    require({"production-workloads", "timesheets-data"} <= set(excluded.get("workloads", [])),
            "production workloads and Timesheets data must stay excluded")

    controls = authority_map.get("carriedForwardQualificationControls")
    require(isinstance(controls, dict), "carriedForwardQualificationControls required")
    expected_cases = provisioning_verification.get("negativeCases")
    actual_cases = controls.get("negativeCases")
    require(expected_cases == actual_cases,
            "17 prohibited access checks must exactly match custody/provisioning/verification.draft.json")
    require(len(actual_cases) == len(set(map(tuple, actual_cases))) == 17,
            "must carry forward exactly 17 unique negative access checks")
    require(controls.get("plannedDenialChecksCount") == 17, "plannedDenialChecksCount must be 17")

    extra = controls.get("additionalRequiredControls")
    require(isinstance(extra, list), "additionalRequiredControls must be list")
    extra_ids = {item.get("id") for item in extra if isinstance(item, dict)}
    require(
        {"CTRL-CONFLICT-01", "CTRL-FENCE-01", "CTRL-EMERGENCY-01", "CTRL-BOOTSTRAP-01"} <= extra_ids,
        "missing required conflict, fence, emergency, or bootstrap controls",
    )
    return len(actual_cases)


def check_verifier_checklist(checklist):
    require(checklist.get("kind") == "s414-independent-archive-verifier-review-v1", "unexpected checklist kind")
    require(checklist.get("story") == "4.14" and checklist.get("stageId") == "access-bootstrap",
            "unexpected checklist story or stageId")
    require(checklist.get("status") == "ready-for-offline-verifier-review", "unexpected checklist status")
    require(checklist.get("liveTestsRun") == 0, "liveTestsRun must be 0")
    require(checklist.get("verifierSignOff") is None, "verifierSignOff must remain null until verifier review")
    check_holds(
        checklist.get("holds"),
        (
            "authorizationGranted",
            "provisioningAuthorized",
            "liveQualificationAuthorized",
            "credentialIssuanceAuthorized",
            "stage1Released",
        ),
    )

    areas = checklist.get("reviewAreas")
    require(isinstance(areas, list), "reviewAreas must be list")
    reqs = set()
    for area in areas:
        require(isinstance(area, dict), "reviewArea must be object")
        req = area.get("requirement")
        require(isinstance(req, str) and req not in reqs, f"duplicate or invalid review requirement: {req}")
        reqs.add(req)
        require(area.get("verifierOutcome") is None, f"verifierOutcome must remain null for {req}")
        require(isinstance(area.get("liveSubstantiationRequired"), str) and area["liveSubstantiationRequired"].strip(),
                f"liveSubstantiationRequired missing for {req}")
    require(reqs == REQUIRED_REVIEW_REQUIREMENTS,
            f"reviewAreas mismatch: expected {sorted(REQUIRED_REVIEW_REQUIREMENTS)}, got {sorted(reqs)}")

    live_refs = checklist.get("requiredLiveEvidenceReferences")
    require(isinstance(live_refs, dict) and live_refs and all(v is None for v in live_refs.values()),
            "requiredLiveEvidenceReferences must all remain null offline")
    return len(areas)


def check():
    authority_map, map_sha = read_json(HERE / "principal-and-coverage-map.draft.json")
    checklist, checklist_sha = read_json(HERE / "verifier-review-checklist.draft.json")
    provisioning_verification, verification_sha = read_json(
        HERE.parent / "provisioning" / "verification.draft.json"
    )
    role_review, role_review_sha = read_json(
        HERE.parent / "receipt-role-review-20261214.json"
    )

    require(authority_map.get("kind") == "s414-independent-archive-authority-map-v1", "unexpected authority map kind")
    require(authority_map.get("story") == "4.14" and authority_map.get("stageId") == "access-bootstrap",
            "unexpected authority map story or stageId")
    require(authority_map.get("status") == "design-commissioned-operationally-held", "unexpected authority map status")
    check_holds(authority_map.get("holds"), REQUIRED_FALSE_HOLDS)

    principal_count = check_principals(authority_map, role_review)
    effect_path_count = check_effect_paths(authority_map)
    allocated_seconds = check_retention_and_timing(authority_map)
    denial_count = check_qualification_controls(authority_map, provisioning_verification)
    review_area_count = check_verifier_checklist(checklist)

    return {
        "kind": "s414-independent-archive-authority-validation-v1",
        "status": "offline-consistent-operationally-held",
        "authorityMapSha256": map_sha,
        "verifierChecklistSha256": checklist_sha,
        "pinnedVerificationDraftSha256": verification_sha,
        "pinnedRoleReviewSha256": role_review_sha,
        "principalsChecked": principal_count,
        "effectPathRowsChecked": effect_path_count,
        "timingBudgetAllocatedSeconds": allocated_seconds,
        "timingBudgetMaxSeconds": 900,
        "plannedDenialChecks": denial_count,
        "verifierReviewAreas": review_area_count,
        "liveTestsRun": 0,
        "authorizationGranted": False,
        "provisioningAuthorized": False,
        "liveQualificationAuthorized": False,
        "credentialIssuanceAuthorized": False,
        "stage1Released": False,
        "applicationDeploymentAuthority": "withheld",
    }


if __name__ == "__main__":
    try:
        print(json.dumps(check(), indent=2))
    except (OSError, KeyError, TypeError, ValueError) as exc:
        sys.exit(f"refused: {exc}")
