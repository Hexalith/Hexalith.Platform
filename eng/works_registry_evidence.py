"""Validate observed Registry evidence separately from the five transport diagnostics."""

import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET


def load_report(path: Path) -> dict:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Missing regular Registry evidence file {path.name}.")
    return parse_report(path.read_bytes())


def parse_report(content: bytes) -> dict:
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("Duplicate Registry evidence key.")
        return result

    data = json.loads(content, object_pairs_hook=unique)
    if type(data) is not dict:
        raise ValueError("Invalid Registry evidence envelope.")
    return data


def require(condition, reason):
    if not condition:
        raise ValueError(f"Invalid Registry proof for {reason}.")


def exact(actual, **expected):
    require(type(actual) is dict, "record")
    for field, value in expected.items():
        require(type(actual.get(field)) is type(value) and actual[field] == value, field)


def digest(value):
    return isinstance(value, str) and bool(re.fullmatch(r"[a-f0-9]{64}", value))


def effect(value):
    return isinstance(value, str) and bool(re.fullmatch(r"[0-9A-HJKMNP-TV-Z]{51}[0G]", value))


def verify_fixture(report, run_id, rules, daprd):
    exact(report, kind="gh88-fixture", runId=run_id, rules=rules, daprdPath=daprd)
    cases = report.get("scenarios")
    require(type(cases) is dict and set(cases) == {f"GH88-0{i}" for i in range(1, 6)}, "fixture inventory")
    routing, retry, denied, isolation, limits = (cases[f"GH88-0{i}"] for i in range(1, 6))
    exact(routing, resolvedWorkTreeAppId="works", resolvedWorkTreeMethod="process", resolvedWorkTreeDomain="work-tree",
          registryStream="tenant-a:work-tree:registry", reserveSequence=1, authorizeSequence=2,
          subscriberDeliveredEvents=["EdgeReserved", "ChildCreateAuthorized"], subscriberRoute="/work-tree/events",
          daprAclWorksToEventStoreDeniedStatus=403, daprAclEventStoreToWorksDeniedStatus=403)
    require(type(routing.get("unlistedPublishStatus")) is int and 400 <= routing["unlistedPublishStatus"] < 600,
            "broker refusal")
    exact(retry, goldenVectorsVerified=True, missingAdapterStatus=503, duplicateAdapterStatus=503,
          unreadableHistoryStatus=503, initialDisposition="Success", replayedAfterAttachAndRestart=True,
          childInvocationCount=1, childHeadAfterReplay=1, sixFieldMismatchDisposition="Denied",
          sixFieldMismatchChildSequence=0)
    require(effect(retry.get("effectId")) and digest(retry.get("receiptSha256"))
            and retry["receiptSha256"] == retry.get("replayedReceiptSha256"), "fixture receipt")
    exact(denied, missingAssertionStatus=401, wrongPurposeStatus=403, crossTenantStatus=403,
          targetChildSequence=0, targetChildInvocations=0)
    for key in ("disallowedWorkloadStatus", "callerConflictStatus"):
        require(denied.get(key) in (401, 403), key)
    for record, key in ((denied, "auditedDenialsRecorded"), (retry, "auditRecordCount")):
        require(type(record.get(key)) is int and record[key] > 0, key)
    exact(isolation, sharedChildId="shared-child-gh88-04", tenantAStream="tenant-iso-a:work:shared-child-gh88-04",
          tenantBStream="tenant-iso-b:work:shared-child-gh88-04", crossTenantReferenceDisposition="Denied",
          crossTenantChildInvocations=0)
    require(effect(isolation.get("tenantAEffectId")) and effect(isolation.get("tenantBEffectId"))
            and isolation["tenantAEffectId"] != isolation["tenantBEffectId"], "tenant isolation")
    exact(limits, defaultMaxDepthExceededAccepted=False, defaultMaxDepthEdgeReservedCount=0,
          customMaxDepthExceededAccepted=False, customMaxDepthEdgeReservedCount=0,
          missingQuotaAccepted=False, missingQuotaEdgeReservedCount=0,
          exhaustedQuotaAccepted=False, exhaustedQuotaEdgeReservedCount=2)


def owner_gaps(owner: Path):
    missing = []
    for path in ("src/Hexalith.Works.Contracts/Commands/AdmitChild.cs",
                 "src/Hexalith.Works.Server/Aggregates/RegistryChildCreationEvidenceAdapter.cs"):
        if not (owner / path).is_file():
            missing.append(Path(path).stem)
    # Absence diagnostics only. Source text can never establish live authority.
    source = owner / "src/Hexalith.Works"
    for relative, marker, label in (
        ("Routing/WorksCatalogDeclarations.cs", "AdmitChild", "live Registry intents"),
        ("Recovery/WorksEffectPurposes.cs", "works.registry-admit", "works.registry-admit delegation"),
    ):
        path = source / relative
        if not path.is_file() or marker not in path.read_text():
            missing.append(label)
    provider = source / "Recovery/WorksProcessDelegationProvider.cs"
    if not provider.is_file() or "Registry delegation is unavailable" in provider.read_text():
        missing.append("occurrence-bound Registry producer")
    return missing


def verify_owner_diagnostics(actor, owner, run_id, platform_revision, works_revision):
    """These checks establish only owner conformance and an actual startup refusal."""
    bindings = dict(candidateAcceptance=False, registryDeploymentQualified=False, runId=run_id,
                    platformRevision=platform_revision, worksRevision=works_revision)
    exact(actor, kind="actor-startup-diagnostic", **bindings)
    for field in ("actorSha256", "worksSha256", "worksServerSha256", "catalogRoot"):
        require(digest(actor.get(field)), field)
    require(type(actor.get("intentCount")) is int and actor["intentCount"] > 0
            and re.fullmatch(r"[a-f0-9]{32}", str(actor.get("instance")))
            and str(actor.get("missing")).startswith("DependencyNotAvailable: Works live intent "), "actor startup")
    exact(owner, kind="synthetic-owner-diagnostic", tenant="tenant-alpha", source="ChildRequested",
          sourceSequence=1, parent="work-001", parentBefore=4, parentAfter=5, admission="ChildAdmitted",
          admissions=1, otherParentHead=4, adapterStatuses={"0": 503, "2": 503}, unreadableStatus=503,
          child="child-001", authorizationSequence=3, created="WorkItemCreated", childHead=1, creations=1,
          attached="EdgeAttached", replayHead=1, replayed=True, **bindings)
    require(effect(owner.get("effectId")) and digest(owner.get("receiptSha256"))
            and owner["receiptSha256"] == owner.get("replayedReceiptSha256"), "owner receipt")
    refused = owner.get("refusals")
    require(type(refused) is dict and set(refused) == {
        "otherParent", "command", "domain", "tenant", "occurrence", "workload", "purpose"
    } and all(type(value) is int and value in (401, 403) for value in refused.values()), "admission refusals")


def verify_owner(directory, run_id, revision, platform_revision):
    startup = load_report(directory / "actor-startup.json")
    exact(startup, kind="actor-startup-diagnostic", runId=run_id, platformRevision=platform_revision,
          worksRevision=revision, candidateAcceptance=False, registryDeploymentQualified=False)
    require(all(digest(startup.get(name)) for name in
                ("actorSha256", "worksServerSha256", "eventStoreServerSha256", "worksSha256")), "actor assemblies")
    require(str(startup.get("missing")).startswith("DependencyNotAvailable: Works live intent ")
            and type(startup.get("intentCount")) is int and startup["intentCount"] > 0, "offline Works catalog")

    tests = ET.parse(directory / "owner.xml").findall(".//test")
    expected = ["ActorHostValidatesRunScopedOwnerIntentsBeforeServing",
                "OnlyTheRequestedParentInTheOriginalTenantCanAdmit",
                "ActorRegistrationReadsOwnerBytesAndRequiresCurrentCreating",
                "OwnerAdmissionAndFencedCreationPersistAcrossActorRestart",
                "OwnerAdmissionAndFencedCreationPersistAcrossActorRestart"]
    require(sorted(t.get("method", "") for t in tests) == sorted(expected)
            and all(t.get("result") == "Pass" for t in tests), "owner diagnostic tests")
    for outcome, count in (("stale", 0), ("replayed", 1)):
        report = load_report(directory / (outcome + ".json"))
        exact(report, kind="seeded-owner-diagnostic", runId=run_id, owner=revision, outcome=outcome,
              requestSequence=1, admissionSequence=5, authorizationSequence=3, registryHead=4,
              requestedParentHead=5, otherParentHead=4, childHead=count, admissions=1, creations=count)
        require(digest(report.get("receiptSha256")) if count else report.get("receiptSha256") is None,
                "owner replay receipt")
