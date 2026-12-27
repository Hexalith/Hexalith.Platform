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
                 "src/Hexalith.Works.Contracts/Commands/RecordChildConflict.cs",
                 "src/Hexalith.Works.Contracts/Events/ChildRequestConflicted.cs",
                 "src/Hexalith.Works.Server/Aggregates/RegistryChildCreationEvidenceAdapter.cs"):
        if not (owner / path).is_file():
            missing.append(Path(path).stem)
    # Absence diagnostics only. Source text can never establish live authority.
    source = owner / "src/Hexalith.Works"
    for relative, marker, label in (
        ("Routing/WorksCatalogDeclarations.cs", "AdmitChild", "live Registry intents"),
        ("Routing/WorksCatalogDeclarations.cs", "RecordChildConflict", "live Registry conflict intent"),
        ("Routing/WorksCatalogAdapters.cs", "RecordChildConflict", "Registry conflict adapter"),
        ("Recovery/WorksEffectPurposes.cs", "works.registry-conflict", "works.registry-conflict delegation"),
        ("Recovery/WorksEffectPurposes.cs", "works.registry-admit", "works.registry-admit delegation"),
    ):
        path = source / relative
        if not path.is_file() or marker not in path.read_text():
            missing.append(label)
    provider = source / "Recovery/WorksProcessDelegationProvider.cs"
    # A conditional refusal for an invalid occurrence is expected. Look for the
    # committed occurrence check before the provider requests delegation.
    code = provider.read_text() if provider.is_file() else ""
    before, request, _ = code.partition("authority.GetDelegationTokenAsync(")
    if not request or "streams.MatchesEffectAsync(" not in before:
        missing.append("occurrence-bound Registry producer")
    return missing


# Only the previous Works pin used the missing-intent diagnostic.
OFFLINE_WORKS_REVISION = "4b6fd48e5a1b866329f4afc7e584fa9e0a0bcd94"


def verify_actor_catalog(actor, works_revision):
    require(isinstance(actor.get("instance"), str) and re.fullmatch(r"[a-f0-9]{32}", actor["instance"]),
            "catalog instance")
    if works_revision == OFFLINE_WORKS_REVISION:
        exact(actor, intentCount=15)
        require(str(actor.get("missing")).startswith("DependencyNotAvailable: Works live intent "), "offline Works catalog")
        return

    require("missing" not in actor, "unexpected missing live intent")
    exact(actor, intentCount=21, incompleteIntentCount=20,
          registryIntents=["work/CreateWorkItem", "work-tree/ReserveWorkTreeEdge",
                           "work-tree/AuthorizeChildCreation", "work-tree/AttachWorkTreeEdge",
                           "work/SpawnChild", "work/AdmitChild", "work/RecordChildConflict", "work-tree/RequestChild"],
          refusals={
              "incompleteCatalog": "DependencyNotAvailable: Works Registry declared adapters differ from catalog.",
              "changedGrant": "Works Registry actor host policy differs from the composed policy.",
              "missingConflict": "DependencyNotAvailable: Works Registry declared adapters differ from catalog.",
              "changedConflict": "Works Registry actor host policy differs from the composed policy.",
              "corruptedRoot": "The catalog instance differs from this environment descriptor binding.",
          })
    registration = actor.get("registration")
    exact(registration, startup="")
    require(type(registration.get("pid")) is int and registration["pid"] > 0
            and registration.get("catalogSha256") == actor["catalogRoot"], "actor registration")
    assemblies = registration.get("assemblies")
    require(type(assemblies) is dict and set(assemblies) == {"Hexalith.Works", "Hexalith.Works.Server",
            "Hexalith.Works.Contracts", "Hexalith.EventStore.Server"} and all(map(digest, assemblies.values()))
            and assemblies["Hexalith.Works"] == actor["worksSha256"]
            and assemblies["Hexalith.Works.Server"] == actor["worksServerSha256"], "registered owner assemblies")
    require(digest(actor.get("incompleteRoot")) and actor["incompleteRoot"] != actor["catalogRoot"],
            "incomplete catalog root")


def verify_owner_diagnostics(actor, owner, run_id, platform_revision, works_revision):
    """Check synthetic owner outcomes and actor startup refusals without granting deployment credit."""
    bindings = dict(candidateAcceptance=False, registryDeploymentQualified=False, runId=run_id,
                    platformRevision=platform_revision, worksRevision=works_revision)
    exact(actor, kind="actor-startup-diagnostic", **bindings)
    for field in ("actorSha256", "worksSha256", "worksServerSha256", "catalogRoot"):
        require(digest(actor.get(field)), field)
    verify_actor_catalog(actor, works_revision)
    exact(owner, kind="synthetic-owner-diagnostic", tenant="tenant-alpha", source="ChildRequested",
          sourceSequence=1, parent="work-001", parentBefore=4, parentAfter=5, admission="ChildAdmitted",
          admissions=1, otherParentHead=4, adapterStatuses={"0": 503, "2": 503}, unreadableStatus=503,
          child="child-001", authorizationSequence=3, created="WorkItemCreated", childHead=1, creations=1,
          attached="EdgeAttached", registryHead=4, parentHead=5, replayHead=1, replayed=True, **bindings)
    require(effect(owner.get("effectId")) and digest(owner.get("receiptSha256"))
            and owner["receiptSha256"] == owner.get("replayedReceiptSha256"), "owner receipt")
    require(digest(owner.get("childSha256")) and owner["childSha256"] == owner.get("replayedChildSha256"),
            "owner child")
    exact(owner.get("conflictProof"), source=5, parentHead=6, conflicts=1, replayed=True)
    stale = owner.get("stale")
    exact(stale, effectId=owner["effectId"], authorizationSequence=3, registryHead=4,
          disposition="Denied", replayed=False, childHead=0, creations=0)
    require(digest(stale.get("receiptSha256")) and stale["receiptSha256"] != owner["receiptSha256"],
            "stale first delivery")
    refused = owner.get("refusals")
    require(type(refused) is dict and set(refused) == {
        "otherParent", "command", "domain", "tenant", "occurrence", "workload", "purpose", "source", "ordinal", "bytes", "token"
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
