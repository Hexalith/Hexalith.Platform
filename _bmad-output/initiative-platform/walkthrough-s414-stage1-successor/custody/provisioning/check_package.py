"""Offline Story 4.14 archive design checks. No credentials or provider operations."""

from pathlib import Path
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT / "eng/staging-foundation"))
import staging_stage1_prep as prep
import staging_stage1_receipt_trust as trust


def require(condition):
    if not condition:
        raise ValueError("archive design mismatch")


def read(name):
    return prep.object_json((HERE / name).read_bytes())


def check_plan(plan, confirmed):
    design = plan["confirmedDesign"]
    settings = plan["proposedResources"]
    archive = confirmed["archive"]
    require(confirmed["policyAuthority"] == {
        "ownerRole": "Administrator", "separateOffClusterIdentityRequired": True,
        "protectedRunRegistryRequired": True, "independentOfApplyRequired": True,
    })
    require(design == {
        "policyOwner": "Administrator", "offClusterPolicyIdentity": True,
        "protectedRunRegistry": True, "independentOfApply": True,
        "provider": archive["provider"], "region": archive["region"],
        "dedicatedProject": archive["dedicatedProjectRequired"], "dedicatedBucket": archive["dedicatedBucketRequired"],
        "independentAudit": archive["independentAuditRequired"],
        "independentVersionReadback": archive["independentVersionReadbackRequired"],
        "mode": archive["mode"], "minimumRetentionSeconds": archive["minimumRetentionSeconds"],
        "retentionStartEvent": archive["retentionStartEvent"],
    })
    require(design["region"] == "fr-par" and design["minimumRetentionSeconds"] == 30 * 86400
            and design["retentionStartEvent"] == "writtenAtUtc" and design["mode"] == "COMPLIANCE")
    require(design["provider"] == "Scaleway Object Storage")
    require(all(design[k] is True for k in ("dedicatedProject", "dedicatedBucket",
                                            "independentAudit", "independentVersionReadback")))
    require(plan["excludedStores"] == ["hexalith-staging-attempt-store", "hexalith-recovery-points"])
    layout = plan["keyLayout"]
    suffix = "{runId}/{class}/{pathSha256}/{sha256}"
    require(layout["root"] == "s414/stage1/" and layout["run"] == "runs/" + suffix
            and layout["qualification"] == "qualification/" + suffix)
    require(settings["defaultRetention"] == {"mode": "COMPLIANCE", "days": 30}
            and settings["bucketLabel"] not in plan["excludedStores"] and settings["versioning"] == "Enabled"
            and settings["defaultEncryption"] == "AES256" and settings["transport"] == "TLS")
    require(all(settings[k] is True for k in ("objectLockAtCreation", "isolateAuditDestination",
                                               "qualifiedBeforeEvidenceWrites")))
    require(all(settings[k] is False for k in ("publicAccess", "automaticDeletion", "replication")))
    require(plan["status"] == "unsigned-held" and all(v is None for v in plan["unresolved"].values()))
    require(all(plan[k] is False for k in ("authorizationGranted", "storageChangesAuthorized",
                                           "signerEnrollmentAuthorized", "issuanceAuthorized",
                                           "liveAcceptance", "stage1Released")))
    require(plan["applicationDeploymentAuthority"] == "withheld")


def check_access(plan, policy):
    require(policy["status"] == "review-only" and policy["scope"] == "dedicated-project-and-bucket-only")
    require(policy["default"] == "deny" and policy["bootstrapAccessEndsBeforeQualification"] is True
            and policy["qualificationAndRealRunsDisjoint"] is True)
    grants = policy["archive"]
    require(set(grants) == {"intake", "witnessReader", "sealReader"})
    excluded = set(policy["archiveNoDirectAccess"])
    require(set(policy["workflow"]) == {"apply", "observer", "applySigner", "observerSigner", "retentionWitness"})
    require(set(policy["workflow"]) <= excluded and not excluded.intersection(grants))
    require({"routineAdministrator", "policyAdministrator", "runRegistry", "auditAuthority",
             "node", "controller", "deployment", "workload",
             "recoveryPrincipal", "attemptStoreWriter"} <= excluded)
    require({"replace-existing-key", "change-retention", "bypass-retention", "change-audit",
             "create-delete-marker", "disable-versioning", "change-encryption", "change-lifecycle",
             "change-registry-authority", "public-access", "cross-project-access",
             "delete-object-or-version", "change-policy", "change-signer-trust"} <= set(policy["runtimeProhibitions"]))
    classes = plan["keyLayout"]["classes"]
    require(classes == ["inputs", "apply", "observer", "validation", "inventory", "audit", "witness"])
    require(grants["intake"] == {"actions": ["s3:PutObject"], "classes": classes,
                                  "conditions": {"registeredRun": True, "exactObjectKey": True,
                                                 "ifNoneMatch": "*", "retentionOverride": False}})
    for actor, subset in (("witnessReader", classes[:4]), ("sealReader", classes[4:])):
        require(grants[actor] == {"actions": ["s3:GetObjectVersion", "s3:GetObjectRetention"], "classes": subset,
                                  "conditions": {"registeredRun": True, "exactObjectKey": True, "exactVersionId": True}})


def test_versions(plan, procedure):
    seconds = plan["confirmedDesign"]["minimumRetentionSeconds"]
    now = datetime(2026, 12, 14, tzinfo=timezone.utc)
    marker = b"offline marker"
    item = {"version": "example-1", "readbackVersion": "example-1", "sha256": prep.sha(marker),
            "readbackSha256": prep.sha(marker), "bytes": len(marker), "writtenAtUtc": prep.utc(now),
            "retainUntilUtc": prep.utc(now + timedelta(seconds=seconds)), "mode": "COMPLIANCE", "encrypted": True}
    require(set(item) == set(procedure["versionFields"]))
    bad = [{"retainUntilUtc": prep.utc(now + timedelta(seconds=seconds - 1))}, {"encrypted": False},
           {"mode": "GOVERNANCE"}, {"readbackVersion": "other"}, {"readbackSha256": "0" * 64},
           {"bytes": len(marker) + 1}, {"version": "latest", "readbackVersion": "latest"}]
    for changes in [{}, *bad]:
        try:
            trust.check_versions({"marker": {**item, **changes}}, {"marker": marker}, seconds, now, now, now)
        except prep.Refusal:
            require(bool(changes))
        else:
            require(not changes)
    return 1 + len(bad)


def check_index(index):
    require(index["story"] == "4.14" and index["stageId"] == "access-bootstrap"
            and index["status"] == "unsigned-held" and index["authorizationGranted"] is False
            and index["storageChangesAuthorized"] is False and index["stage1Released"] is False)
    required = {HERE / n for n in ("README.md", "store-plan.draft.json", "access-policy.draft.json",
                                   "verification.draft.json", "check_package.py", "test_package.py")}
    required.update(HERE.parent / n for n in ("receipt-configuration-review-20261214.json",
                                             "receipt-role-review-20261214.json", "receipt-trust.draft.json",
                                             "RECEIPT-TRUST.draft.md", "SEPARATE-JOBS.draft.md"))
    required.update(ROOT / "eng/staging-foundation" / n for n in (
        "STAGE-1-RECEIPT-TRUST.md", "staging_stage1_receipt_trust.py", "staging_stage1_prep.py",
        "staging_stage1_successor.py", "candidate.py", "CONTINUATION-PACKAGE.md", "POST-428-ADMINISTRATOR-HANDOFF.md"))
    required.add(ROOT / "docs/contracts/attempt-store-v1.md")
    required.add(ROOT / "_bmad-output/implementation-artifacts/evidence/story-4-7/scaleway-staging-store.md")
    require({ref["path"] for ref in index["inputs"]} == {str(p.relative_to(ROOT)) for p in required})
    paths = set()
    for ref in index["inputs"]:
        path, _ = prep.verified_ref(ref, ROOT)
        require(path not in paths)
        paths.add(path)
    require(paths == required and Path(trust.__file__).resolve() in paths)
    return len(paths)


def check():
    checked = check_index(read("review-index.json"))
    confirmation = HERE.parent / "receipt-configuration-review-20261214.json"
    plan = read("store-plan.draft.json")
    policy = read("access-policy.draft.json")
    procedure = read("verification.draft.json")
    check_plan(plan, prep.object_json(confirmation.read_bytes()))
    check_access(plan, policy)
    require(procedure["status"] == "uncollected" and procedure["liveTestsAuthorized"] is False
            and procedure["result"] is None and all(v is None for v in procedure["requiredPublicReferences"].values()))
    require(len(procedure["negativeCases"]) == len(set(map(tuple, procedure["negativeCases"]))) == 17)
    cases = test_versions(plan, procedure)
    return {"packageSha256": hashlib.sha256((HERE / "review-index.json").read_bytes()).hexdigest(),
            "checkedInputs": checked, "syntheticVersionCasesPassed": cases,
            "plannedDenialChecks": len(procedure["negativeCases"]), "liveTestsRun": 0,
            "providerConfigurationVerified": False, "authorizationGranted": False, "stage1Released": False}


if __name__ == "__main__":
    try:
        print(json.dumps(check(), indent=2))
    except (OSError, KeyError, TypeError, ValueError, prep.Refusal):
        sys.exit("refused: incomplete or changed archive review package")
