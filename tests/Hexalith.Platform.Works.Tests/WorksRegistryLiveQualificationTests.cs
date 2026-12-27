namespace Hexalith.Platform.Works.Tests;

using System.Collections.Concurrent;
using System.Diagnostics;
using System.Globalization;
using System.IdentityModel.Tokens.Jwt;
using System.Net;
using System.Net.Http.Json;
using System.Net.Sockets;
using System.Reflection;
using System.Security.Claims;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Dapr.Actors;
using Dapr.Actors.Client;
using Dapr.Client;
using Hexalith.Builds.Tooling.Runtime;
using Hexalith.EventStore.Authentication;
using Hexalith.EventStore.Contracts.Commands;
using Hexalith.EventStore.Contracts.Effects;
using Hexalith.EventStore.Contracts.Events;
using Hexalith.EventStore.Contracts.Identity;
using Hexalith.EventStore.Contracts.Projections;
using Hexalith.EventStore.Contracts.Results;
using Hexalith.EventStore.Controllers;
using Hexalith.EventStore.DomainService;
using Hexalith.EventStore.Server.Actors;
using Hexalith.EventStore.Server.Commands;
using Hexalith.EventStore.Server.Configuration;
using Hexalith.EventStore.Server.DomainServices;
using Hexalith.EventStore.Server.Events;
using Hexalith.EventStore.ServiceDefaults.Authentication;
using Hexalith.Platform.Works.Runtime;
using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Server.Kestrel.Core;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Options;
using Microsoft.IdentityModel.Protocols;
using Microsoft.IdentityModel.Protocols.OpenIdConnect;
using Microsoft.IdentityModel.Tokens;
using Shouldly;
using StackExchange.Redis;
using YamlDotNet.RepresentationModel;
using ServerEventEnvelope = Hexalith.EventStore.Server.Events.EventEnvelope;

/// <summary>Collection definition sharing the disposable live Dapr 1.19.3 + Redis + EventStore 7.2.0+ Registry topology.</summary>
[CollectionDefinition("WorksRegistryLive")]
public sealed class WorksRegistryLiveCollection : ICollectionFixture<WorksRegistryLiveFixture>;

/// <summary>Live end-to-end qualification of Works Story 6.1 Registry routing, policy, and trusted-effect evidence.</summary>
[Collection("WorksRegistryLive")]
public sealed class WorksRegistryLiveQualificationTests(WorksRegistryLiveFixture fixture)
{
    private static readonly JsonSerializerOptions WebJson = new(JsonSerializerDefaults.Web);

    /// <summary>
    /// GH88-01: Resolves work-tree via EventStore's real IDomainServiceResolver, persists work-tree/registry,
    /// publishes work-tree.events, delivers to /work-tree/events, and enforces broker scopes and Dapr ACLs.
    /// </summary>
    [Fact]
    public async Task GH88_01_RegistryCommandPersistsPublishesAndDeliversToDeclarativeWorkTreeSubscriberAsync()
    {
        CancellationToken ct = TestContext.Current.CancellationToken;
        IDomainServiceResolver resolver = fixture.EventStoreServices.GetRequiredService<IDomainServiceResolver>();
        DomainServiceRegistration? workTreeReg = await resolver.ResolveAsync("tenant-a", "work-tree", "v1", ct);
        workTreeReg.ShouldNotBeNull();
        workTreeReg.AppId.ShouldBe("works");
        workTreeReg.MethodName.ShouldBe("process");
        workTreeReg.Domain.ShouldBe("work-tree");
        workTreeReg.TenantId.ShouldBe("tenant-a");
        workTreeReg.Version.ShouldBe("v1");

        DomainServiceRegistration? workReg = await resolver.ResolveAsync("tenant-a", "work", "v1", ct);
        workReg.ShouldNotBeNull();
        workReg.AppId.ShouldBe("works");
        workReg.MethodName.ShouldBe("process");

        var coordinates = new RegistryChildCreation(
            Tenant: "tenant-a",
            Parent: "parent-gh88-01",
            Child: "child-gh88-01",
            ReservationId: "res-gh88-01",
            FencingToken: 1,
            ReservedPayloadDigest: LiveWorksRegistryEvidenceAdapter.Digest("payload-gh88-01"));

        (long reserveSeq, string reserveMsgId) = await fixture.ReserveEdgeAsync(coordinates, proposedDepth: 1, ct);
        reserveSeq.ShouldBeGreaterThan(0);

        (long authSeq, string authMsgId) = await fixture.AuthorizeChildAsync(coordinates, ct);
        authSeq.ShouldBe(reserveSeq + 1);

        var registry = new AggregateIdentity("tenant-a", "work-tree", "registry");
        ServerEventEnvelope[] committed = await fixture.Actor(registry).GetEventsAsync(0);
        committed.Length.ShouldBeGreaterThanOrEqualTo(2);
        committed.Any(e => e.SequenceNumber == reserveSeq && e.EventTypeName == "EdgeReserved").ShouldBeTrue();
        committed.Any(e => e.SequenceNumber == authSeq && e.EventTypeName == "ChildCreateAuthorized").ShouldBeTrue();

        // Wait for real Dapr pub/sub declarative delivery to /work-tree/events on works.
        DeliveredWorkTreeEvent deliveredReserve = await fixture.WaitForWorkTreeDeliveryAsync(
            e => e.Tenant == "tenant-a" && e.EventTypeName == "EdgeReserved" && e.MessageId == reserveMsgId, ct);
        DeliveredWorkTreeEvent deliveredAuth = await fixture.WaitForWorkTreeDeliveryAsync(
            e => e.Tenant == "tenant-a" && e.EventTypeName == "ChildCreateAuthorized" && e.MessageId == authMsgId, ct);

        deliveredReserve.Topic.ShouldBe("work-tree.events");
        deliveredReserve.Route.ShouldBe("/work-tree/events");
        deliveredAuth.Topic.ShouldBe("work-tree.events");
        deliveredAuth.Route.ShouldBe("/work-tree/events");

        // Broker scope enforcement: unlisted topic publish from eventstore sidecar is denied.
        HttpResponseMessage unlistedPublish = await fixture.PublishViaEventStoreSidecarAsync(
            "unlisted.work-tree.events", new { test = "denied" }, ct);
        unlistedPublish.IsSuccessStatusCode.ShouldBeFalse();

        // Live Dapr ACL enforcement: accesscontrol.yaml denies works calling disallowed routes on eventstore,
        // and accesscontrol.works.yaml denies eventstore calling operator-only /work/processes/revalidate on works.
        HttpResponseMessage worksToEventStoreDenied = await fixture.InvokeViaWorksSidecarAsync(
            HttpMethod.Get, "eventstore", "api/v1/admin/disallowed", content: null, headers: null, ct);
        worksToEventStoreDenied.StatusCode.ShouldBe(HttpStatusCode.Forbidden);

        HttpResponseMessage eventStoreToWorksDenied = await fixture.InvokeViaEventStoreSidecarAsync(
            HttpMethod.Post, "works", "work/processes/revalidate", content: JsonContent.Create(new { }), ct);
        eventStoreToWorksDenied.StatusCode.ShouldBe(HttpStatusCode.Forbidden);

        fixture.RecordEvidence("GH88-01", new JsonObject
        {
            ["resolvedWorkTreeAppId"] = workTreeReg.AppId,
            ["resolvedWorkTreeMethod"] = workTreeReg.MethodName,
            ["resolvedWorkTreeDomain"] = workTreeReg.Domain,
            ["registryStream"] = registry.ActorId,
            ["reserveSequence"] = reserveSeq,
            ["authorizeSequence"] = authSeq,
            ["subscriberDeliveredEvents"] = new JsonArray(deliveredReserve.EventTypeName, deliveredAuth.EventTypeName),
            ["subscriberRoute"] = deliveredAuth.Route,
            ["unlistedPublishStatus"] = (int)unlistedPublish.StatusCode,
            ["daprAclWorksToEventStoreDeniedStatus"] = (int)worksToEventStoreDenied.StatusCode,
            ["daprAclEventStoreToWorksDeniedStatus"] = (int)eventStoreToWorksDenied.StatusCode,
        });
    }

    /// <summary>
    /// GH88-02: Verifies version-one golden vectors, 503 for missing adapter and unreadable Registry history,
    /// single execution + durable receipt + attach/restart replay, and 6-field mismatch Denied receipt.
    /// </summary>
    [Fact]
    public async Task GH88_02_AuthorizedChildCreateCommitsOnceReplaysAfterAttachAndEnforcesGuardsAsync()
    {
        CancellationToken ct = TestContext.Current.CancellationToken;

        // 1. Lock version-one SDK golden vectors from EventStore docs/guides/trusted-effects.md.
        VerifyVersionOneGoldenVectors();

        // 2. Prepare authorized Registry coordinates on a clean tenant.
        const string tenant = "tenant-gh88-02";
        const string childPayload = "prepare child";
        var coordinates = new RegistryChildCreation(
            Tenant: tenant,
            Parent: "parent-02",
            Child: "child-02",
            ReservationId: "reservation-02",
            FencingToken: 7,
            ReservedPayloadDigest: LiveWorksRegistryEvidenceAdapter.Digest(childPayload));

        _ = await fixture.ReserveEdgeAsync(coordinates, proposedDepth: 1, ct);
        (long authSeq, string authMsgId) = await fixture.AuthorizeChildAsync(coordinates, ct);

        var identity = new EffectIdentity(
            tenant,
            WorksTrustedEffectPolicy.WorkTreeDomain,
            WorksTrustedEffectPolicy.RegistryAggregateId,
            authSeq,
            EffectKindCatalog.Registry,
            WorksTrustedEffectPolicy.WorkDomain,
            coordinates.Child,
            EffectKindCatalog.PrimaryTargetOrdinal);
        TrustedEffectSubmission submission = CreateChildSubmission(identity, coordinates, childPayload);

        // 3. Missing adapter -> HTTP 503, zero terminal receipt, zero child append.
        await fixture.RestartEventStoreAsync(registryAdapterCount: 0, ct);
        HttpResponseMessage missingAdapterResp = await fixture.SubmitTrustedEffectViaWorksSidecarAsync(
            submission, authMsgId, WorksTrustedEffectPolicy.WorksWorkload, WorksTrustedEffectPolicy.RegistryChildCreatePurpose, ct);
        missingAdapterResp.StatusCode.ShouldBe(HttpStatusCode.ServiceUnavailable);
        var childAggregate = new AggregateIdentity(tenant, "work", coordinates.Child);
        (await fixture.ReadActorStateJsonAsync(childAggregate.ActorId, "effect_receipt_" + EffectIdentityCodec.ComputeEffectId(identity)))
            .ShouldBeNull();
        fixture.ChildInvocationCount(tenant, coordinates.Child).ShouldBe(0);

        (await fixture.Actor(childAggregate).GetCurrentSequenceAsync()).ShouldBe(0);
        await fixture.RestartEventStoreAsync(registryAdapterCount: 2, ct);
        using HttpResponseMessage duplicateAdapterResp = await fixture.SubmitTrustedEffectViaWorksSidecarAsync(
            submission, authMsgId, WorksTrustedEffectPolicy.WorksWorkload, WorksTrustedEffectPolicy.RegistryChildCreatePurpose, ct);
        duplicateAdapterResp.StatusCode.ShouldBe(HttpStatusCode.ServiceUnavailable);
        (await fixture.ReadActorStateJsonAsync(childAggregate.ActorId, "effect_receipt_" + EffectIdentityCodec.ComputeEffectId(identity)))
            .ShouldBeNull();
        (await fixture.Actor(childAggregate).GetCurrentSequenceAsync()).ShouldBe(0);
        fixture.ChildInvocationCount(tenant, coordinates.Child).ShouldBe(0);

        // Restore adapter so subsequent retry can proceed.
        await fixture.RestartEventStoreAsync(registryAdapterCount: 1, ct);

        // 4. Unreadable Registry history (corrupt event payload on separate tenant) -> HTTP 503, zero receipt, zero child append.
        const string unreadableTenant = "tenant-gh88-02-unreadable";
        var unreadableCoords = new RegistryChildCreation(
            unreadableTenant, "parent-u", "child-u", "res-u", 1,
            LiveWorksRegistryEvidenceAdapter.Digest("unreadable"));
        _ = await fixture.ReserveEdgeAsync(unreadableCoords, proposedDepth: 1, ct);
        (long unreadableSeq, string unreadableMsgId) = await fixture.AuthorizeChildAsync(unreadableCoords, ct);
        var unreadableRegistry = new AggregateIdentity(unreadableTenant, "work-tree", "registry");
        // Corrupt sequence 1 in Redis so the complete-stream Registry read cannot decode it.
        await fixture.WriteActorStateRawAsync(unreadableRegistry.ActorId, unreadableRegistry.EventStreamKeyPrefix + "1", "{not-valid-event-json");
        var unreadableIdentity = new EffectIdentity(
            unreadableTenant, "work-tree", "registry", unreadableSeq, EffectKindCatalog.Registry, "work", "child-u", 0);
        TrustedEffectSubmission unreadableSub = CreateChildSubmission(unreadableIdentity, unreadableCoords, "unreadable");
        HttpResponseMessage unreadableResp = await fixture.SubmitTrustedEffectViaWorksSidecarAsync(
            unreadableSub, unreadableMsgId, WorksTrustedEffectPolicy.WorksWorkload, WorksTrustedEffectPolicy.RegistryChildCreatePurpose, ct);
        unreadableResp.StatusCode.ShouldBe(HttpStatusCode.ServiceUnavailable);
        var unreadableChild = new AggregateIdentity(unreadableTenant, "work", "child-u");
        (await fixture.ReadActorStateJsonAsync(unreadableChild.ActorId, "effect_receipt_" + EffectIdentityCodec.ComputeEffectId(unreadableIdentity)))
            .ShouldBeNull();
        fixture.ChildInvocationCount(unreadableTenant, "child-u").ShouldBe(0);

        // 5. Happy-path authorized child Create via works Dapr sidecar -> executes once with durable receipt.
        HttpResponseMessage createResp = await fixture.SubmitTrustedEffectViaWorksSidecarAsync(
            submission, authMsgId, WorksTrustedEffectPolicy.WorksWorkload, WorksTrustedEffectPolicy.RegistryChildCreatePurpose, ct);
        createResp.StatusCode.ShouldBe(HttpStatusCode.OK, await createResp.Content.ReadAsStringAsync(ct));
        TrustedEffectResult created = (await createResp.Content.ReadFromJsonAsync<TrustedEffectResult>(WebJson, ct)).ShouldNotBeNull();
        created.Disposition.ShouldBe(TrustedEffectDisposition.Success);
        created.Replayed.ShouldBeFalse();
        created.EffectId.ShouldBe(EffectIdentityCodec.ComputeEffectId(identity));
        fixture.ChildInvocationCount(tenant, coordinates.Child).ShouldBe(1);

        string? receiptJson = await fixture.ReadActorStateJsonAsync(childAggregate.ActorId, "effect_receipt_" + created.EffectId);
        receiptJson.ShouldNotBeNullOrWhiteSpace();
        (await fixture.Actor(childAggregate).GetCurrentSequenceAsync()).ShouldBe(1);
        fixture.AuditRecords.Any(r => r.Tenant == tenant && r.EffectId == created.EffectId).ShouldBeTrue();

        // 6. Attach edge in Registry AND restart eventstore host + sidecar -> replay returns exact outcome without re-invoking child!
        _ = await fixture.AttachEdgeAsync(coordinates, ct);
        await fixture.RestartEventStoreAsync(registryAdapterCount: 1, ct);

        HttpResponseMessage replayResp = await fixture.SubmitTrustedEffectViaWorksSidecarAsync(
            submission, authMsgId, WorksTrustedEffectPolicy.WorksWorkload, WorksTrustedEffectPolicy.RegistryChildCreatePurpose, ct);
        replayResp.StatusCode.ShouldBe(HttpStatusCode.OK, await replayResp.Content.ReadAsStringAsync(ct));
        TrustedEffectResult replayed = (await replayResp.Content.ReadFromJsonAsync<TrustedEffectResult>(WebJson, ct)).ShouldNotBeNull();
        replayed.Disposition.ShouldBe(TrustedEffectDisposition.Success);
        replayed.Replayed.ShouldBeTrue();
        replayed.ShouldBe(created with { Replayed = true });
        string? replayReceipt = await fixture.ReadActorStateJsonAsync(childAggregate.ActorId, "effect_receipt_" + created.EffectId);
        replayReceipt.ShouldBe(receiptJson);
        long replayHead = await fixture.Actor(childAggregate).GetCurrentSequenceAsync();
        replayHead.ShouldBe(1);
        (await fixture.CountEventTypeAsync(childAggregate, "WorkItemCreated")).ShouldBe(1);
        fixture.ChildInvocationCount(tenant, coordinates.Child).ShouldBe(1);

        // 7. 6-field mismatch (wrong fencing token) -> Denied durable receipt, zero child append.
        var mismatchCoords = new RegistryChildCreation(
            tenant, "parent-mismatch", "child-mismatch", "res-mismatch", FencingToken: 11,
            LiveWorksRegistryEvidenceAdapter.Digest("payload-mismatch"));
        _ = await fixture.ReserveEdgeAsync(mismatchCoords, proposedDepth: 1, ct);
        (long mismatchSeq, string mismatchMsgId) = await fixture.AuthorizeChildAsync(mismatchCoords, ct);
        var mismatchIdentity = new EffectIdentity(
            tenant, "work-tree", "registry", mismatchSeq, EffectKindCatalog.Registry, "work", "child-mismatch", 0);
        RegistryChildCreation tamperedCoords = mismatchCoords with { FencingToken = 999 };
        TrustedEffectSubmission mismatchSubmission = CreateChildSubmission(mismatchIdentity, tamperedCoords, "payload-mismatch");

        HttpResponseMessage mismatchResp = await fixture.SubmitTrustedEffectViaWorksSidecarAsync(
            mismatchSubmission, mismatchMsgId, WorksTrustedEffectPolicy.WorksWorkload, WorksTrustedEffectPolicy.RegistryChildCreatePurpose, ct);
        mismatchResp.StatusCode.ShouldBe(HttpStatusCode.OK, await mismatchResp.Content.ReadAsStringAsync(ct));
        TrustedEffectResult denied = (await mismatchResp.Content.ReadFromJsonAsync<TrustedEffectResult>(WebJson, ct)).ShouldNotBeNull();
        denied.Disposition.ShouldBe(TrustedEffectDisposition.Denied);
        denied.Replayed.ShouldBeFalse();
        var mismatchChild = new AggregateIdentity(tenant, "work", "child-mismatch");
        (await fixture.ReadActorStateJsonAsync(mismatchChild.ActorId, "effect_receipt_" + denied.EffectId)).ShouldNotBeNullOrWhiteSpace();
        (await fixture.Actor(mismatchChild).GetCurrentSequenceAsync()).ShouldBe(0);
        fixture.ChildInvocationCount(tenant, "child-mismatch").ShouldBe(0);

        fixture.RecordEvidence("GH88-02", new JsonObject
        {
            ["goldenVectorsVerified"] = true,
            ["duplicateAdapterStatus"] = (int)duplicateAdapterResp.StatusCode,
            ["childHeadAfterReplay"] = replayHead,
            ["receiptSha256"] = Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(receiptJson!))),
            ["replayedReceiptSha256"] = Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(replayReceipt!))),
            ["missingAdapterStatus"] = (int)missingAdapterResp.StatusCode,
            ["unreadableHistoryStatus"] = (int)unreadableResp.StatusCode,
            ["effectId"] = created.EffectId,
            ["initialDisposition"] = created.Disposition.ToString(),
            ["replayedAfterAttachAndRestart"] = replayed.Replayed,
            ["childInvocationCount"] = fixture.ChildInvocationCount(tenant, coordinates.Child),
            ["sixFieldMismatchDisposition"] = denied.Disposition.ToString(),
            ["sixFieldMismatchChildSequence"] = await fixture.Actor(mismatchChild).GetCurrentSequenceAsync(),
            ["auditRecordCount"] = fixture.AuditRecords.Count(r => r.Tenant == tenant),
        });
    }

    /// <summary>
    /// GH88-03: Wrong workload, wrong purpose, or cross-tenant delegation is denied (401/403) before dispatch
    /// with audited denials and zero target mutation.
    /// </summary>
    [Fact]
    public async Task GH88_03_WrongWorkloadPurposeOrTenantIsDeniedWithZeroMutationAsync()
    {
        CancellationToken ct = TestContext.Current.CancellationToken;
        const string tenant = "tenant-gh88-03";
        var coordinates = new RegistryChildCreation(
            tenant, "parent-03", "child-03", "res-03", 1,
            LiveWorksRegistryEvidenceAdapter.Digest("payload-03"));

        _ = await fixture.ReserveEdgeAsync(coordinates, proposedDepth: 1, ct);
        (long authSeq, string authMsgId) = await fixture.AuthorizeChildAsync(coordinates, ct);

        var identity = new EffectIdentity(
            tenant, "work-tree", "registry", authSeq, EffectKindCatalog.Registry, "work", coordinates.Child, 0);
        TrustedEffectSubmission submission = CreateChildSubmission(identity, coordinates, "payload-03");
        string effectId = EffectIdentityCodec.ComputeEffectId(identity);

        // 1. Missing workload assertion -> 401 Unauthorized.
        HttpResponseMessage noAssertion = await fixture.SubmitTrustedEffectDirectAsync(
            submission, authMsgId, workloadAssertion: null, WorksTrustedEffectPolicy.WorksWorkload,
            WorksTrustedEffectPolicy.RegistryChildCreatePurpose, ct: ct);
        noAssertion.StatusCode.ShouldBe(HttpStatusCode.Unauthorized);

        // 2. Disallowed workload ("rogue-workload") -> 401/403.
        string rogueAssertion = fixture.SignWorkloadAssertion("rogue-workload", EventStoreWorkloadOperations.TrustedEffect);
        HttpResponseMessage disallowedWorkload = await fixture.SubmitTrustedEffectDirectAsync(
            submission, authMsgId, rogueAssertion, "rogue-workload",
            WorksTrustedEffectPolicy.RegistryChildCreatePurpose, ct: ct);
        ((int)disallowedWorkload.StatusCode).ShouldBeOneOf(401, 403);

        // 3. Disallowed workload via works sidecar (caller conflict: sidecar says works, assertion says eventstore-admin) -> 401.
        string adminAssertion = fixture.SignWorkloadAssertion("eventstore-admin", EventStoreWorkloadOperations.TrustedEffect);
        HttpResponseMessage callerConflict = await fixture.SubmitTrustedEffectViaWorksSidecarWithAssertionAsync(
            submission, authMsgId, adminAssertion, "eventstore-admin",
            WorksTrustedEffectPolicy.RegistryChildCreatePurpose, ct);
        ((int)callerConflict.StatusCode).ShouldBeOneOf(401, 403);

        // 4. Wrong purpose ("works.date-resume" on CreateWorkItem) -> 403 Forbidden + audited denial.
        int auditBeforeWrongPurpose = fixture.AuditRecords.Count;
        HttpResponseMessage wrongPurpose = await fixture.SubmitTrustedEffectViaWorksSidecarAsync(
            submission, authMsgId, WorksTrustedEffectPolicy.WorksWorkload, WorksTrustedEffectPolicy.DateResumePurpose, ct);
        wrongPurpose.StatusCode.ShouldBe(HttpStatusCode.Forbidden);
        fixture.AuditRecords.Skip(auditBeforeWrongPurpose)
            .Any(r => string.Equals(r.Disposition, "denied", StringComparison.OrdinalIgnoreCase)).ShouldBeTrue();

        // 5. Cross-tenant delegation claim (delegation binds tenant-other, submission targets tenant-gh88-03) -> 403 Forbidden + audited denial.
        int auditBeforeCrossTenant = fixture.AuditRecords.Count;
        string crossTenantToken = fixture.SignRegistryDelegation(
            submission, authMsgId, WorksTrustedEffectPolicy.WorksWorkload,
            WorksTrustedEffectPolicy.RegistryChildCreatePurpose, tenantClaimOverride: "tenant-other");
        HttpResponseMessage crossTenant = await fixture.SubmitTrustedEffectViaWorksSidecarAsync(
            submission, authMsgId, WorksTrustedEffectPolicy.WorksWorkload,
            WorksTrustedEffectPolicy.RegistryChildCreatePurpose, ct, delegationTokenOverride: crossTenantToken);
        crossTenant.StatusCode.ShouldBe(HttpStatusCode.Forbidden);
        fixture.AuditRecords.Skip(auditBeforeCrossTenant)
            .Any(r => string.Equals(r.Disposition, "denied", StringComparison.OrdinalIgnoreCase)).ShouldBeTrue();

        // Target child stream must remain completely untouched.
        var child = new AggregateIdentity(tenant, "work", coordinates.Child);
        (await fixture.Actor(child).GetCurrentSequenceAsync()).ShouldBe(0);
        (await fixture.ReadActorStateJsonAsync(child.ActorId, "effect_receipt_" + effectId)).ShouldBeNull();
        fixture.ChildInvocationCount(tenant, coordinates.Child).ShouldBe(0);

        fixture.RecordEvidence("GH88-03", new JsonObject
        {
            ["missingAssertionStatus"] = (int)noAssertion.StatusCode,
            ["disallowedWorkloadStatus"] = (int)disallowedWorkload.StatusCode,
            ["callerConflictStatus"] = (int)callerConflict.StatusCode,
            ["wrongPurposeStatus"] = (int)wrongPurpose.StatusCode,
            ["crossTenantStatus"] = (int)crossTenant.StatusCode,
            ["auditedDenialsRecorded"] = fixture.AuditRecords.Count(r => string.Equals(r.Disposition, "denied", StringComparison.OrdinalIgnoreCase)),
            ["targetChildSequence"] = await fixture.Actor(child).GetCurrentSequenceAsync(),
            ["targetChildInvocations"] = fixture.ChildInvocationCount(tenant, coordinates.Child),
        });
    }

    /// <summary>
    /// GH88-04: Two tenants targeting the exact same child ID keep isolated work-tree/registry and work/&lt;child&gt; streams,
    /// and cross-tenant references fail closed.
    /// </summary>
    [Fact]
    public async Task GH88_04_EqualChildIdsAcrossTenantsStayIsolatedAsync()
    {
        CancellationToken ct = TestContext.Current.CancellationToken;
        const string sharedChildId = "shared-child-gh88-04";
        const string tenantA = "tenant-iso-a";
        const string tenantB = "tenant-iso-b";

        var coordsA = new RegistryChildCreation(
            tenantA, "parent-iso-a", sharedChildId, "res-iso-a", 1,
            LiveWorksRegistryEvidenceAdapter.Digest("payload-iso-a"));
        var coordsB = new RegistryChildCreation(
            tenantB, "parent-iso-b", sharedChildId, "res-iso-b", 1,
            LiveWorksRegistryEvidenceAdapter.Digest("payload-iso-b"));

        _ = await fixture.ReserveEdgeAsync(coordsA, proposedDepth: 1, ct);
        (long authSeqA, string authMsgA) = await fixture.AuthorizeChildAsync(coordsA, ct);

        _ = await fixture.ReserveEdgeAsync(coordsB, proposedDepth: 1, ct);
        (long authSeqB, string authMsgB) = await fixture.AuthorizeChildAsync(coordsB, ct);

        var idA = new EffectIdentity(tenantA, "work-tree", "registry", authSeqA, EffectKindCatalog.Registry, "work", sharedChildId, 0);
        var idB = new EffectIdentity(tenantB, "work-tree", "registry", authSeqB, EffectKindCatalog.Registry, "work", sharedChildId, 0);

        HttpResponseMessage respA = await fixture.SubmitTrustedEffectViaWorksSidecarAsync(
            CreateChildSubmission(idA, coordsA, "payload-iso-a"), authMsgA,
            WorksTrustedEffectPolicy.WorksWorkload, WorksTrustedEffectPolicy.RegistryChildCreatePurpose, ct);
        respA.StatusCode.ShouldBe(HttpStatusCode.OK, await respA.Content.ReadAsStringAsync(ct));
        TrustedEffectResult resA = (await respA.Content.ReadFromJsonAsync<TrustedEffectResult>(WebJson, ct)).ShouldNotBeNull();
        resA.Disposition.ShouldBe(TrustedEffectDisposition.Success);

        // Cross-tenant attempt: submit under tenantB identity carrying tenantA coordinates -> fails closed (Denied), zero mutation to tenantB child!
        var crossCoordsId = new EffectIdentity(tenantB, "work-tree", "registry", authSeqB, EffectKindCatalog.Registry, "work", "cross-child-ref", 0);
        var crossAuthCoords = new RegistryChildCreation(
            tenantB, "parent-cross", "cross-child-ref", "res-cross", 1,
            LiveWorksRegistryEvidenceAdapter.Digest("payload-cross"));
        _ = await fixture.ReserveEdgeAsync(crossAuthCoords, proposedDepth: 1, ct);
        (long crossSeq, string crossMsg) = await fixture.AuthorizeChildAsync(crossAuthCoords, ct);
        crossCoordsId = crossCoordsId with { SourceEnvelopeSequence = crossSeq };
        TrustedEffectSubmission crossRefSubmission = CreateChildSubmission(
            crossCoordsId, crossAuthCoords with { Tenant = tenantA }, "payload-cross");
        HttpResponseMessage crossRefResp = await fixture.SubmitTrustedEffectViaWorksSidecarAsync(
            crossRefSubmission, crossMsg, WorksTrustedEffectPolicy.WorksWorkload, WorksTrustedEffectPolicy.RegistryChildCreatePurpose, ct);
        crossRefResp.StatusCode.ShouldBe(HttpStatusCode.OK, await crossRefResp.Content.ReadAsStringAsync(ct));
        TrustedEffectResult crossRefResult = (await crossRefResp.Content.ReadFromJsonAsync<TrustedEffectResult>(WebJson, ct)).ShouldNotBeNull();
        crossRefResult.Disposition.ShouldBe(TrustedEffectDisposition.Denied);
        fixture.ChildInvocationCount(tenantB, "cross-child-ref").ShouldBe(0);

        // Now legitimately create tenantB's shared-child-gh88-04 -> succeeds independently.
        HttpResponseMessage respB = await fixture.SubmitTrustedEffectViaWorksSidecarAsync(
            CreateChildSubmission(idB, coordsB, "payload-iso-b"), authMsgB,
            WorksTrustedEffectPolicy.WorksWorkload, WorksTrustedEffectPolicy.RegistryChildCreatePurpose, ct);
        respB.StatusCode.ShouldBe(HttpStatusCode.OK, await respB.Content.ReadAsStringAsync(ct));
        TrustedEffectResult resB = (await respB.Content.ReadFromJsonAsync<TrustedEffectResult>(WebJson, ct)).ShouldNotBeNull();
        resB.Disposition.ShouldBe(TrustedEffectDisposition.Success);

        resA.EffectId.ShouldNotBe(resB.EffectId);
        fixture.ChildInvocationCount(tenantA, sharedChildId).ShouldBe(1);
        fixture.ChildInvocationCount(tenantB, sharedChildId).ShouldBe(1);

        var childA = new AggregateIdentity(tenantA, "work", sharedChildId);
        var childB = new AggregateIdentity(tenantB, "work", sharedChildId);
        (await fixture.Actor(childA).GetCurrentSequenceAsync()).ShouldBe(1);
        (await fixture.Actor(childB).GetCurrentSequenceAsync()).ShouldBe(1);

        fixture.RecordEvidence("GH88-04", new JsonObject
        {
            ["sharedChildId"] = sharedChildId,
            ["tenantAStream"] = childA.ActorId,
            ["tenantBStream"] = childB.ActorId,
            ["tenantAEffectId"] = resA.EffectId,
            ["tenantBEffectId"] = resB.EffectId,
            ["crossTenantReferenceDisposition"] = crossRefResult.Disposition.ToString(),
            ["crossTenantChildInvocations"] = fixture.ChildInvocationCount(tenantB, "cross-child-ref"),
        });
    }

    /// <summary>
    /// GH88-05: Depth > tenant MaxDepth (default 32 or override), missing tenant quota, or exhausted topology quota
    /// refuses before Registry append with zero EdgeReserved events persisted.
    /// </summary>
    [Fact]
    public async Task GH88_05_DepthAndQuotaGuardsRefuseBeforeEdgeReservedAsync()
    {
        CancellationToken ct = TestContext.Current.CancellationToken;

        // 1. Default max depth (32): depth 33 refused, zero EdgeReserved persisted.
        const string depthTenant = "tenant-depth-default";
        var depthCoords = new RegistryChildCreation(
            depthTenant, "parent-d", "child-d33", "res-d33", 1,
            LiveWorksRegistryEvidenceAdapter.Digest("d33"));
        CommandProcessingResult depthRefusal = await fixture.TryReserveEdgeAsync(depthCoords, proposedDepth: 33, ct);
        depthRefusal.Accepted.ShouldBeFalse();
        (await fixture.CountEventTypeAsync(new AggregateIdentity(depthTenant, "work-tree", "registry"), "EdgeReserved")).ShouldBe(0);

        // 2. Custom tenant max depth (3): depth 4 refused, zero EdgeReserved persisted.
        const string customDepthTenant = "tenant-depth-3";
        var customDepthCoords = new RegistryChildCreation(
            customDepthTenant, "parent-cd", "child-cd4", "res-cd4", 1,
            LiveWorksRegistryEvidenceAdapter.Digest("cd4"));
        CommandProcessingResult customDepthRefusal = await fixture.TryReserveEdgeAsync(customDepthCoords, proposedDepth: 4, ct);
        customDepthRefusal.Accepted.ShouldBeFalse();
        (await fixture.CountEventTypeAsync(new AggregateIdentity(customDepthTenant, "work-tree", "registry"), "EdgeReserved")).ShouldBe(0);

        // 3. Missing tenant quota (unconfigured tenant): depth 1 refused, zero EdgeReserved persisted.
        const string missingQuotaTenant = "tenant-missing-quota";
        var missingQuotaCoords = new RegistryChildCreation(
            missingQuotaTenant, "parent-mq", "child-mq1", "res-mq1", 1,
            LiveWorksRegistryEvidenceAdapter.Digest("mq1"));
        CommandProcessingResult missingQuotaRefusal = await fixture.TryReserveEdgeAsync(missingQuotaCoords, proposedDepth: 1, ct);
        missingQuotaRefusal.Accepted.ShouldBeFalse();
        (await fixture.CountEventTypeAsync(new AggregateIdentity(missingQuotaTenant, "work-tree", "registry"), "EdgeReserved")).ShouldBe(0);

        // 4. Exhausted topology quota (quota = 2): first 2 reserve, 3rd refused with zero extra EdgeReserved.
        const string quotaTenant = "tenant-quota-2";
        var quotaRegistry = new AggregateIdentity(quotaTenant, "work-tree", "registry");
        for (int i = 1; i <= 2; i++)
        {
            var okCoords = new RegistryChildCreation(
                quotaTenant, "parent-q", $"child-q{i}", $"res-q{i}", i,
                LiveWorksRegistryEvidenceAdapter.Digest($"q{i}"));
            CommandProcessingResult ok = await fixture.TryReserveEdgeAsync(okCoords, proposedDepth: 1, ct);
            ok.Accepted.ShouldBeTrue(ok.ErrorMessage);
        }

        (await fixture.CountEventTypeAsync(quotaRegistry, "EdgeReserved")).ShouldBe(2);

        var thirdCoords = new RegistryChildCreation(
            quotaTenant, "parent-q", "child-q3", "res-q3", 3,
            LiveWorksRegistryEvidenceAdapter.Digest("q3"));
        CommandProcessingResult exhaustedRefusal = await fixture.TryReserveEdgeAsync(thirdCoords, proposedDepth: 1, ct);
        exhaustedRefusal.Accepted.ShouldBeFalse();
        (await fixture.CountEventTypeAsync(quotaRegistry, "EdgeReserved")).ShouldBe(2);

        fixture.RecordEvidence("GH88-05", new JsonObject
        {
            ["defaultMaxDepthExceededAccepted"] = depthRefusal.Accepted,
            ["defaultMaxDepthEdgeReservedCount"] = await fixture.CountEventTypeAsync(new AggregateIdentity(depthTenant, "work-tree", "registry"), "EdgeReserved"),
            ["customMaxDepthExceededAccepted"] = customDepthRefusal.Accepted,
            ["customMaxDepthEdgeReservedCount"] = await fixture.CountEventTypeAsync(new AggregateIdentity(customDepthTenant, "work-tree", "registry"), "EdgeReserved"),
            ["missingQuotaAccepted"] = missingQuotaRefusal.Accepted,
            ["missingQuotaEdgeReservedCount"] = await fixture.CountEventTypeAsync(new AggregateIdentity(missingQuotaTenant, "work-tree", "registry"), "EdgeReserved"),
            ["exhaustedQuotaAccepted"] = exhaustedRefusal.Accepted,
            ["exhaustedQuotaEdgeReservedCount"] = await fixture.CountEventTypeAsync(quotaRegistry, "EdgeReserved"),
        });
    }

    private static void VerifyVersionOneGoldenVectors()
    {
        (EffectIdentity Identity, string ExpectedEffectId)[] legs =
        [
            (new("tenant-a", "work", "parent-1", 17, EffectKindCatalog.Registry, "work-tree", "registry", 0), "V373BVH3BYN1V5KNV8JFD27KXWA2RTDRPPYCN1HXS5V42NQN0CSG"),
            (new("tenant-a", "work-tree", "registry", 41, EffectKindCatalog.Registry, "work-tree", "registry", 0), "VJPN6CX0CWBW87R0CFG02MCM3NY6TRCPGRQ2ZKZQBPH9Q6PXS51G"),
            (new("tenant-a", "work-tree", "registry", 42, EffectKindCatalog.Registry, "work", "child-1", 0), "ZKR60YKPZEHS0V85HQ50GDD2Y2C9Y9TD0JFR2VNHE0JGBY8QYKYG"),
            (new("tenant-a", "work", "child-1", 1, EffectKindCatalog.Registry, "work-tree", "registry", 0), "BR3FEBB8BHM15K5BM2SEJ7T50TWEA3TQZW7QV0J7ZHRJ9C44NARG"),
            (new("tenant-a", "work-tree", "registry", 43, EffectKindCatalog.Registry, "work", "parent-1", 0), "XJPEE2XV6VME0HBBDHJY88S7FPSKFTNWFXQGJVPANZPAM6EPTQ50"),
        ];

        foreach ((EffectIdentity legIdentity, string expectedEffectId) in legs)
        {
            EffectIdentityCodec.ComputeEffectId(legIdentity).ShouldBe(expectedEffectId);
        }

        const string rawCommand =
            """{"coordinates":{"Tenant":"tenant-a","Parent":"parent-1","Child":"child-1","ReservationId":"reservation-1","FencingToken":7,"ReservedPayloadDigest":"4H661RF4H52B43QJ43BFBPSY5AJG6728Q6T79F53H4GD1DAHRJSG"},"childPayload":"prepare child"}""";
        byte[] rawBytes = Encoding.UTF8.GetBytes(rawCommand);
        LiveWorksRegistryEvidenceAdapter.Digest("prepare child")
            .ShouldBe("4H661RF4H52B43QJ43BFBPSY5AJG6728Q6T79F53H4GD1DAHRJSG");
        EffectIdentityCodec.RenderDigest(SHA256.HashData(rawBytes))
            .ShouldBe("6KNXY8J49JSXCTTN4FFJ5KN19NZBWK4VGR54JQRGW2N1W9H8ZM50");

        EffectIdentity childLeg = legs[2].Identity;
        string msgId = EffectIdentityCodec.ComputeMessageId(childLeg);
        var goldenSubmission = new TrustedEffectSubmission(childLeg, "CreateWorkItem", rawBytes, msgId, msgId);
        LiveWorksRegistryIntentAdapter.ComputeDigest(goldenSubmission)
            .ShouldBe("ZPXWA6SYDX1K9A4R007STZADBAC4Z2FE0MNPCY1PAN4WZBFC0BZ0");
    }

    private static TrustedEffectSubmission CreateChildSubmission(
        EffectIdentity identity,
        RegistryChildCreation coordinates,
        string childPayload)
    {
        string address = EffectIdentityCodec.ComputeMessageId(identity);
        byte[] payload = JsonSerializer.SerializeToUtf8Bytes(new { coordinates, childPayload });
        return new TrustedEffectSubmission(identity, "CreateWorkItem", payload, address, address);
    }
}

/// <summary>Live Dapr 1.19.3 + Redis + EventStore 7.2.0+ fixture wired strictly with Platform routing, ACLs, scopes, and policies.</summary>
public sealed class WorksRegistryLiveFixture : IAsyncLifetime
{
    private static readonly JsonSerializerOptions WebJson = new(JsonSerializerDefaults.Web);
    private const string Issuer = "https://works-registry-qualification.local";
    private const string EventStoreAppId = "eventstore";
    private const string WorksAppId = "works";
    private const string AggregateActorType = "AggregateActor";

    internal IRegistryChildCreationEvidenceAdapter? OwnerAdapter { get; init; }
    internal Func<LiveDomainInvokeRequest, LiveDomainInvokeResponse>? OwnerDispatch { get; init; }

    private readonly string _workspace = Path.Combine(Path.GetTempPath(), "works-registry-live-" + Guid.NewGuid().ToString("N"));
    private readonly RsaSecurityKey _signingKey = CreateRsaKey();
    private readonly string _eventStoreApiToken = "es-token-" + Guid.NewGuid().ToString("N");
    private readonly string _worksApiToken = "works-token-" + Guid.NewGuid().ToString("N");
    private readonly ConcurrentQueue<DeliveredWorkTreeEvent> _deliveredWorkTreeEvents = new();
    private readonly ConcurrentQueue<TrustedEffectAuditRecord> _auditRecords = new();
    private readonly ConcurrentDictionary<string, int> _childInvocations = new(StringComparer.Ordinal);
    private readonly ConcurrentDictionary<string, int> _tenantEdgeCounts = new(StringComparer.Ordinal);
    private readonly JsonObject _evidence = new();
    private readonly HttpClient _httpClient = new() { Timeout = TimeSpan.FromSeconds(30) };

    private string? _dockerNetwork;
    private string? _redisContainerId;
    private string? _sentryContainerId;
    private string? _placementContainerId;
    private string _certsDir = string.Empty;
    private string _trustAnchorsPem = string.Empty;
    private string _certChainPem = string.Empty;
    private string _certKeyPem = string.Empty;
    private int _redisPort;
    private int _sentryPort;
    private int _placementPort;
    private int _eventStoreAppPort;
    private int _eventStoreDaprHttpPort;
    private int _eventStoreDaprGrpcPort;
    private int _eventStoreDaprInternalGrpcPort;
    private int _eventStoreDaprMetricsPort;
    private int _worksAppPort;
    private int _worksDaprHttpPort;
    private int _worksDaprGrpcPort;
    private int _worksDaprInternalGrpcPort;
    private int _worksDaprMetricsPort;

    private string _eventStoreComponentsDir = string.Empty;
    private string _worksComponentsDir = string.Empty;
    private string _eventStoreConfigPath = string.Empty;
    private string _worksConfigPath = string.Empty;
    private string _daprdPath = string.Empty;

    private WebApplication? _worksHost;
    private Process? _worksDapr;
    private WebApplication? _eventStoreHost;
    private Process? _eventStoreDapr;
    private ConnectionMultiplexer? _redis;
    private WorksWorkTreePolicy _workTreePolicy = new();

    private readonly StringBuilder _eventStoreDaprLog = new();
    private readonly StringBuilder _worksDaprLog = new();

    /// <summary>Gets the active EventStore host service provider.</summary>
    internal IServiceProvider EventStoreServices => _eventStoreHost?.Services
        ?? throw new InvalidOperationException("EventStore live host is not running.");

    /// <summary>Gets all privileged trusted-effect audit records recorded by the EventStore host.</summary>
    internal IReadOnlyCollection<TrustedEffectAuditRecord> AuditRecords => _auditRecords;

    /// <summary>Gets the recorded child CreateWorkItem invocation count for a tenant/child pair.</summary>
    internal int ChildInvocationCount(string tenant, string child)
        => _childInvocations.GetValueOrDefault($"{tenant}/{child}", 0);

    /// <summary>Records scenario evidence to be flushed to HEXALITH_WORKS_REGISTRY_EVIDENCE_PATH on teardown.</summary>
    internal void RecordEvidence(string id, JsonObject data)
    {
        lock (_evidence)
        {
            _evidence[id] = data;
        }
    }

    /// <inheritdoc/>
    public async ValueTask InitializeAsync()
    {
        Directory.CreateDirectory(_workspace);
        _daprdPath = ResolveDaprdPath();
        _workTreePolicy = new WorksWorkTreePolicy(
            defaultMaxDepthLimit: WorksWorkTreePolicy.DefaultMaxDepth,
            tenants:
            [
                new WorksWorkTreeTenantPolicy("tenant-a", TopologyQuota: 20),
                new WorksWorkTreeTenantPolicy("tenant-gh88-02", TopologyQuota: 20),
                new WorksWorkTreeTenantPolicy("tenant-gh88-02-unreadable", TopologyQuota: 20),
                new WorksWorkTreeTenantPolicy("tenant-gh88-03", TopologyQuota: 20),
                new WorksWorkTreeTenantPolicy("tenant-iso-a", TopologyQuota: 20),
                new WorksWorkTreeTenantPolicy("tenant-iso-b", TopologyQuota: 20),
                new WorksWorkTreeTenantPolicy("tenant-depth-default", TopologyQuota: 20),
                new WorksWorkTreeTenantPolicy("tenant-depth-3", TopologyQuota: 20, MaxDepth: 3),
                new WorksWorkTreeTenantPolicy("tenant-quota-2", TopologyQuota: 2),
            ]);

        int[] ports = AllocatePorts(13);
        _redisPort = ports[0];
        _sentryPort = ports[1];
        _placementPort = ports[2];
        _eventStoreAppPort = ports[3];
        _eventStoreDaprHttpPort = ports[4];
        _eventStoreDaprGrpcPort = ports[5];
        _eventStoreDaprInternalGrpcPort = ports[6];
        _eventStoreDaprMetricsPort = ports[7];
        _worksAppPort = ports[8];
        _worksDaprHttpPort = ports[9];
        _worksDaprGrpcPort = ports[10];
        _worksDaprInternalGrpcPort = ports[11];
        _worksDaprMetricsPort = ports[12];

        try
        {
            string repoRoot = ResolvePlatformRoot();
            string sentryConfigPath = Path.Combine(repoRoot, "DaprComponents", "sentry.yaml");
            _certsDir = Path.Combine(_workspace, "certs");
            Directory.CreateDirectory(_certsDir);
            if (!OperatingSystem.IsWindows())
            {
                File.SetUnixFileMode(_certsDir,
                    UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute
                    | UnixFileMode.GroupRead | UnixFileMode.GroupWrite | UnixFileMode.GroupExecute
                    | UnixFileMode.OtherRead | UnixFileMode.OtherWrite | UnixFileMode.OtherExecute);
            }

            _dockerNetwork = "works-reg-net-" + Guid.NewGuid().ToString("N")[..12];
            _ = await RunDockerCommandAsync(["network", "create", _dockerNetwork]);

            string daprRuntimeVersion = CompositionToolchainPins.DaprRuntimeVersion;
            string redisImage = CompositionToolchainPins.RedisImageReference;

            _redisContainerId = await StartDockerContainerAsync(
                ["run", "-d", "--rm", "--network", _dockerNetwork, "-p", $"127.0.0.1:{_redisPort}:6379", redisImage, "redis-server", "--save", "", "--appendonly", "no"]);
            await WaitForTcpPortAsync("127.0.0.1", _redisPort, TimeSpan.FromSeconds(30));

            string sentryName = "sentry-" + Guid.NewGuid().ToString("N")[..8];
            string? hostUser = await TryGetHostUidGidAsync();
            List<string> sentryArgs =
            [
                "run", "-d", "--rm",
                "--name", sentryName,
                "--network", _dockerNetwork,
                "-v", $"{_certsDir}:/var/run/dapr/credentials",
                "-v", $"{sentryConfigPath}:/var/run/dapr/config/sentry.yaml:ro",
                "-p", $"127.0.0.1:{_sentryPort}:50001",
            ];
            if (!string.IsNullOrWhiteSpace(hostUser))
            {
                sentryArgs.Add("--user");
                sentryArgs.Add(hostUser);
            }

            sentryArgs.AddRange(
            [
                "--entrypoint", "/sentry",
                $"daprio/sentry:{daprRuntimeVersion}",
                "--issuer-credentials=/var/run/dapr/credentials",
                "--trust-domain=localhost",
                "--config=/var/run/dapr/config/sentry.yaml",
                "--listen-address=0.0.0.0",
                "--healthz-listen-address=0.0.0.0",
            ]);
            _sentryContainerId = await StartDockerContainerAsync([.. sentryArgs]);
            await WaitForTcpPortAsync("127.0.0.1", _sentryPort, TimeSpan.FromSeconds(30));
            _trustAnchorsPem = await WaitForCredentialFileAsync(Path.Combine(_certsDir, "ca.crt"));
            _certChainPem = await WaitForCredentialFileAsync(Path.Combine(_certsDir, "issuer.crt"));
            _certKeyPem = await WaitForCredentialFileAsync(Path.Combine(_certsDir, "issuer.key"));

            List<string> placementArgs =
            [
                "run", "-d", "--rm",
                "--network", _dockerNetwork,
                "-v", $"{_certsDir}:/var/run/dapr/credentials:ro",
                "-p", $"127.0.0.1:{_placementPort}:50005",
            ];
            if (!string.IsNullOrWhiteSpace(hostUser))
            {
                placementArgs.Add("--user");
                placementArgs.Add(hostUser);
            }

            placementArgs.AddRange(
            [
                "--entrypoint", "./placement",
                $"daprio/dapr:{daprRuntimeVersion}",
                "--tls-enabled",
                $"--sentry-address={sentryName}:50001",
                "--trust-domain=localhost",
                "--trust-anchors-file=/var/run/dapr/credentials/ca.crt",
                "--healthz-listen-address=0.0.0.0",
                "--metadata-enabled",
            ]);
            _placementContainerId = await StartDockerContainerAsync([.. placementArgs]);
            await WaitForTcpPortAsync("127.0.0.1", _placementPort, TimeSpan.FromSeconds(30));

            _redis = await ConnectionMultiplexer.ConnectAsync($"127.0.0.1:{_redisPort},allowAdmin=true");

            PreparePlatformComponentsAndConfigs();

            await StartWorksHostAndSidecarAsync(CancellationToken.None);
            await StartEventStoreHostAndSidecarAsync(registryAdapterCount: 1, CancellationToken.None);
        }
        catch
        {
            await DisposeAsync();
            throw;
        }
    }

    /// <inheritdoc/>
    public async ValueTask DisposeAsync()
    {
        try
        {
            string? evidencePath = Environment.GetEnvironmentVariable("HEXALITH_WORKS_REGISTRY_EVIDENCE_PATH");
            if (OwnerDispatch is null && !string.IsNullOrWhiteSpace(evidencePath))
            {
                string? dir = Path.GetDirectoryName(evidencePath);
                if (!string.IsNullOrEmpty(dir))
                {
                    Directory.CreateDirectory(dir);
                }

                JsonObject report = new()
                {
                    ["kind"] = "gh88-fixture",
                    ["runId"] = Environment.GetEnvironmentVariable("HEXALITH_WORKS_REGISTRY_RUN_ID"),
                    ["rules"] = JsonSerializer.SerializeToNode(EventStoreServices.GetRequiredService<IOptions<TrustedEffectAuthorityOptions>>().Value.Rules,
                        new JsonSerializerOptions(JsonSerializerDefaults.Web)),
                    ["generatedAtUtc"] = DateTimeOffset.UtcNow.ToString("O", CultureInfo.InvariantCulture),
                    ["daprdPath"] = _daprdPath,
                    ["redisPort"] = _redisPort,
                    ["placementPort"] = _placementPort,
                    ["scenarios"] = JsonNode.Parse(_evidence.ToJsonString()),
                };
                await File.WriteAllTextAsync(evidencePath, report.ToJsonString(new JsonSerializerOptions { WriteIndented = true }) + "\n");
            }
        }
        catch
        {
            // Best-effort evidence flush during teardown.
        }

        await StopEventStoreHostAndSidecarAsync();
        await StopWorksHostAndSidecarAsync();

        if (_redis is not null)
        {
            await _redis.DisposeAsync();
            _redis = null;
        }

        await StopDockerContainerAsync(_placementContainerId);
        await StopDockerContainerAsync(_sentryContainerId);
        await StopDockerContainerAsync(_redisContainerId);
        if (!string.IsNullOrWhiteSpace(_dockerNetwork))
        {
            try
            {
                _ = await RunDockerCommandAsync(["network", "rm", _dockerNetwork]);
            }
            catch
            {
                // Best-effort cleanup.
            }
        }
        _httpClient.Dispose();

        try
        {
            if (Directory.Exists(_workspace))
            {
                Directory.Delete(_workspace, recursive: true);
            }
        }
        catch
        {
            // Best-effort workspace cleanup.
        }
    }

    /// <summary>Restarts the EventStore host and sidecar while preserving Redis state and Works subscriber.</summary>
    internal async Task RestartEventStoreAsync(int registryAdapterCount, CancellationToken ct)
    {
        await StopEventStoreHostAndSidecarAsync();
        await StartEventStoreHostAndSidecarAsync(registryAdapterCount, ct);
    }

    /// <summary>Gets a live Dapr actor proxy for an aggregate hosted by EventStore.</summary>
    internal IAggregateActor Actor(AggregateIdentity identity)
        => new ActorProxyFactory(new ActorProxyOptions
        {
            HttpEndpoint = $"http://127.0.0.1:{_eventStoreDaprHttpPort}",
            RequestTimeout = TimeSpan.FromSeconds(30),
        })
            .CreateActorProxy<IAggregateActor>(new ActorId(identity.ActorId), AggregateActorType);

    /// <summary>Reserves an edge on work-tree/registry and asserts acceptance.</summary>
    internal async Task<(long Sequence, string MessageId)> ReserveEdgeAsync(
        RegistryChildCreation coordinates, int proposedDepth, CancellationToken ct)
    {
        CommandProcessingResult result = await TryReserveEdgeAsync(coordinates, proposedDepth, ct);
        result.Accepted.ShouldBeTrue(result.ErrorMessage);
        return await ReadLatestEventAsync(new AggregateIdentity(coordinates.Tenant, "work-tree", "registry"), ct);
    }

    /// <summary>Attempts an edge reservation on work-tree/registry, returning the command result without asserting acceptance.</summary>
    internal async Task<CommandProcessingResult> TryReserveEdgeAsync(
        RegistryChildCreation coordinates, int proposedDepth, CancellationToken ct)
    {
        byte[] payload = JsonSerializer.SerializeToUtf8Bytes(new ReserveEdgeRequest(coordinates, proposedDepth));
        return await SubmitRegistryCommandAsync(coordinates.Tenant, "ReserveWorkTreeEdge", payload, ct);
    }

    /// <summary>Appends ChildCreateAuthorized on work-tree/registry.</summary>
    internal async Task<(long Sequence, string MessageId)> AuthorizeChildAsync(
        RegistryChildCreation coordinates, CancellationToken ct)
    {
        byte[] payload = JsonSerializer.SerializeToUtf8Bytes(coordinates);
        CommandProcessingResult result = await SubmitRegistryCommandAsync(coordinates.Tenant, "AuthorizeChildCreation", payload, ct);
        result.Accepted.ShouldBeTrue(result.ErrorMessage);
        return await ReadLatestEventAsync(new AggregateIdentity(coordinates.Tenant, "work-tree", "registry"), ct);
    }

    /// <summary>Appends EdgeAttached on work-tree/registry.</summary>
    internal async Task<(long Sequence, string MessageId)> AttachEdgeAsync(
        RegistryChildCreation coordinates, CancellationToken ct)
    {
        byte[] payload = JsonSerializer.SerializeToUtf8Bytes(coordinates);
        CommandProcessingResult result = await SubmitRegistryCommandAsync(coordinates.Tenant, "AttachWorkTreeEdge", payload, ct);
        result.Accepted.ShouldBeTrue(result.ErrorMessage);
        return await ReadLatestEventAsync(new AggregateIdentity(coordinates.Tenant, "work-tree", "registry"), ct);
    }

    /// <summary>Counts committed events of a given type on an aggregate stream.</summary>
    internal async Task<int> CountEventTypeAsync(AggregateIdentity aggregate, string eventTypeName)
    {
        ServerEventEnvelope[] events = await Actor(aggregate).GetEventsAsync(0);
        return events.Count(e => string.Equals(e.EventTypeName, eventTypeName, StringComparison.Ordinal));
    }

    /// <summary>Waits until a matching declarative pub/sub event arrives on /work-tree/events.</summary>
    internal async Task<DeliveredWorkTreeEvent> WaitForWorkTreeDeliveryAsync(
        Func<DeliveredWorkTreeEvent, bool> predicate,
        CancellationToken ct)
    {
        DateTimeOffset deadline = DateTimeOffset.UtcNow.AddSeconds(20);
        while (DateTimeOffset.UtcNow < deadline)
        {
            foreach (DeliveredWorkTreeEvent item in _deliveredWorkTreeEvents)
            {
                if (predicate(item))
                {
                    return item;
                }
            }

            await Task.Delay(100, ct);
        }

        throw new TimeoutException(
            $"Timed out waiting for declarative /work-tree/events delivery. Observed {_deliveredWorkTreeEvents.Count} deliveries.");
    }

    /// <summary>Publishes a test payload via the EventStore Dapr sidecar to verify broker scope enforcement.</summary>
    internal Task<HttpResponseMessage> PublishViaEventStoreSidecarAsync(string topic, object body, CancellationToken ct)
        => _httpClient.PostAsJsonAsync($"http://127.0.0.1:{_eventStoreDaprHttpPort}/v1.0/publish/pubsub/{topic}", body, ct);

    /// <summary>Invokes a target app method via the EventStore Dapr sidecar.</summary>
    internal async Task<HttpResponseMessage> InvokeViaEventStoreSidecarAsync(
        HttpMethod method,
        string targetAppId,
        string methodPath,
        HttpContent? content,
        CancellationToken ct)
    {
        using var request = new HttpRequestMessage(method, $"http://127.0.0.1:{_eventStoreDaprHttpPort}/v1.0/invoke/{targetAppId}/method/{methodPath}")
        {
            Content = content,
        };
        return await _httpClient.SendAsync(request, ct);
    }

    /// <summary>Invokes a target app method via the Works Dapr sidecar.</summary>
    internal async Task<HttpResponseMessage> InvokeViaWorksSidecarAsync(
        HttpMethod method,
        string targetAppId,
        string methodPath,
        HttpContent? content,
        IReadOnlyDictionary<string, string>? headers,
        CancellationToken ct)
    {
        using var request = new HttpRequestMessage(method, $"http://127.0.0.1:{_worksDaprHttpPort}/v1.0/invoke/{targetAppId}/method/{methodPath}")
        {
            Content = content,
        };
        if (headers is not null)
        {
            foreach ((string key, string value) in headers)
            {
                request.Headers.TryAddWithoutValidation(key, value);
            }
        }

        return await _httpClient.SendAsync(request, ct);
    }

    /// <summary>Routes a trusted-effect HTTP submission through the Works Dapr sidecar -> EventStore Dapr sidecar.</summary>
    internal Task<HttpResponseMessage> SubmitTrustedEffectViaWorksSidecarAsync(
        TrustedEffectSubmission submission,
        string causation,
        string workload,
        string purpose,
        CancellationToken ct,
        string? delegationTokenOverride = null)
    {
        string assertion = SignWorkloadAssertion(workload, EventStoreWorkloadOperations.TrustedEffect);
        return SubmitTrustedEffectViaWorksSidecarWithAssertionAsync(
            submission, causation, assertion, workload, purpose, ct, delegationTokenOverride);
    }

    /// <summary>Routes a trusted-effect HTTP submission through the Works Dapr sidecar with an explicit workload assertion.</summary>
    internal async Task<HttpResponseMessage> SubmitTrustedEffectViaWorksSidecarWithAssertionAsync(
        TrustedEffectSubmission submission,
        string causation,
        string workloadAssertion,
        string delegationWorkload,
        string purpose,
        CancellationToken ct,
        string? delegationTokenOverride = null)
    {
        string delegation = delegationTokenOverride
            ?? SignRegistryDelegation(submission, causation, delegationWorkload, purpose);
        var body = new TrustedEffectSubmitRequest(submission, purpose, causation, delegation);
        var headers = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            [EventStoreWorkloadAuthenticationDefaults.AssertionHeaderName] = workloadAssertion,
        };
        return await InvokeViaWorksSidecarAsync(
            HttpMethod.Post,
            EventStoreAppId,
            "api/v1/trusted-effects",
            JsonContent.Create(body),
            headers,
            ct);
    }

    /// <summary>Sends a trusted-effect HTTP submission directly to EventStore's app endpoint (for unauthenticated/rogue-caller negative probes).</summary>
    internal async Task<HttpResponseMessage> SubmitTrustedEffectDirectAsync(
        TrustedEffectSubmission submission,
        string causation,
        string? workloadAssertion,
        string delegationWorkload,
        string purpose,
        CancellationToken ct,
        string? delegationTokenOverride = null)
    {
        string delegation = delegationTokenOverride
            ?? SignRegistryDelegation(submission, causation, delegationWorkload, purpose);
        var body = new TrustedEffectSubmitRequest(submission, purpose, causation, delegation);
        using var request = new HttpRequestMessage(HttpMethod.Post, $"http://127.0.0.1:{_eventStoreAppPort}/api/v1/trusted-effects")
        {
            Content = JsonContent.Create(body),
        };
        request.Headers.TryAddWithoutValidation(DaprAppChannelToken.HeaderName, _eventStoreApiToken);
        if (workloadAssertion is not null)
        {
            request.Headers.TryAddWithoutValidation(EventStoreWorkloadAuthenticationDefaults.AssertionHeaderName, workloadAssertion);
        }

        return await _httpClient.SendAsync(request, ct);
    }

    /// <summary>Signs a short-lived asymmetric workload assertion JWT for EventStore's DaprInternal scheme.</summary>
    internal string SignWorkloadAssertion(string callerWorkload, string operation)
    {
        DateTime now = DateTime.UtcNow;
        var claims = new List<Claim>
        {
            new(EventStoreWorkloadAuthenticationDefaults.CallerClaimType, callerWorkload),
            new(EventStoreWorkloadAuthenticationDefaults.OperationClaimType, operation),
            new("iat", new DateTimeOffset(now).ToUnixTimeSeconds().ToString(CultureInfo.InvariantCulture), ClaimValueTypes.Integer64),
        };
        return new JwtSecurityTokenHandler().WriteToken(new JwtSecurityToken(
            issuer: Issuer,
            audience: DaprInternalAuthenticationOptions.DefaultAudience,
            claims: claims,
            notBefore: now.AddSeconds(-5),
            expires: now.AddMinutes(2),
            signingCredentials: new SigningCredentials(_signingKey, SecurityAlgorithms.RsaSha256)));
    }

    /// <summary>Signs an asymmetric trusted-effect delegation JWT satisfying JwtTrustedEffectDelegationVerifier.</summary>
    internal string SignRegistryDelegation(
        TrustedEffectSubmission submission,
        string causation,
        string workload,
        string purpose,
        string? tenantClaimOverride = null)
    {
        EffectIdentity identity = submission.Identity;
        DateTime now = DateTime.UtcNow;
        IIdempotencyIntentAdapter adapter = RegistryIntents().Single(a => a.CommandType == submission.CommandType);
        var claims = new List<Claim>
        {
            new("effect_id", EffectIdentityCodec.ComputeEffectId(identity)),
            new("tenant", tenantClaimOverride ?? identity.Tenant),
            new("source_domain", identity.SourceDomain),
            new("source_aggregate", identity.SourceAggregate),
            new("source_envelope_sequence", identity.SourceEnvelopeSequence.ToString(CultureInfo.InvariantCulture)),
            new("effect_kind", identity.EffectKind),
            new("target_domain", identity.TargetDomain),
            new("target_aggregate", identity.TargetAggregate),
            new("effect_ordinal", identity.Ordinal.ToString(CultureInfo.InvariantCulture)),
            new("command_type", submission.CommandType),
            new("command_digest", LiveWorksRegistryIntentAdapter.ComputeDigest(submission, adapter)),
            new("command_payload_digest", EffectIdentityCodec.RenderDigest(SHA256.HashData(submission.CommandPayload))),
            new("workload", workload),
            new("purpose", purpose),
            new("causation", causation),
            new("iat", new DateTimeOffset(now).ToUnixTimeSeconds().ToString(CultureInfo.InvariantCulture), ClaimValueTypes.Integer64),
        };

        var token = new JwtSecurityToken(
            issuer: Issuer,
            audience: JwtTrustedEffectDelegationVerifier.Audience,
            claims: claims,
            notBefore: now.AddSeconds(-5),
            expires: now.AddMinutes(5),
            signingCredentials: new SigningCredentials(_signingKey, SecurityAlgorithms.RsaSha256));
        token.Header["typ"] = "WorkloadDelegation";
        return new JwtSecurityTokenHandler().WriteToken(token);
    }

    /// <summary>Reads a persisted actor state entry directly from Redis.</summary>
    internal async Task<string?> ReadActorStateJsonAsync(string actorId, string stateKey)
    {
        IDatabase db = _redis!.GetDatabase();
        RedisValue value = await db.HashGetAsync($"{EventStoreAppId}||{AggregateActorType}||{actorId}||{stateKey}", "data");
        return value.IsNullOrEmpty ? null : value.ToString();
    }

    /// <summary>Writes raw state into Redis for corrupt-history 503 testing.</summary>
    internal async Task WriteActorStateRawAsync(string actorId, string stateKey, string raw)
    {
        IDatabase db = _redis!.GetDatabase();
        _ = await db.HashSetAsync($"{EventStoreAppId}||{AggregateActorType}||{actorId}||{stateKey}", "data", raw);
    }

    private async Task<CommandProcessingResult> SubmitRegistryCommandAsync(
        string tenant,
        string commandType,
        byte[] payload,
        CancellationToken ct)
    {
        var registry = new AggregateIdentity(tenant, "work-tree", "registry");
        string id = Guid.NewGuid().ToString("N");
        return await Actor(registry).ProcessCommandAsync(new CommandEnvelope(
            id, tenant, "work-tree", "registry", commandType, payload, id, id, WorksTrustedEffectPolicy.WorksWorkload, null));
    }

    private async Task<(long Sequence, string MessageId)> ReadLatestEventAsync(AggregateIdentity identity, CancellationToken ct)
    {
        IAggregateActor actor = Actor(identity);
        long head = await actor.GetCurrentSequenceAsync();
        ServerEventEnvelope envelope = (await actor.ReadEventsRangeAsync(head - 1, head, 1)).ShouldHaveSingleItem();
        return (head, envelope.MessageId);
    }

    private void PreparePlatformComponentsAndConfigs()
    {
        string repoRoot = ResolvePlatformRoot();
        string daprComponents = Path.Combine(repoRoot, "DaprComponents");

        _eventStoreComponentsDir = Path.Combine(_workspace, "eventstore-components");
        _worksComponentsDir = Path.Combine(_workspace, "works-components");
        Directory.CreateDirectory(_eventStoreComponentsDir);
        Directory.CreateDirectory(_worksComponentsDir);

        string RebindRedis(string relativePath)
            => File.ReadAllText(Path.Combine(daprComponents, relativePath))
                .Replace("localhost:6379", $"127.0.0.1:{_redisPort}", StringComparison.Ordinal);

        string stateStoreYaml = RebindRedis("statestore.yaml");
        string pubSubYaml = RebindRedis("pubsub.yaml");
        File.WriteAllText(Path.Combine(_eventStoreComponentsDir, "statestore.yaml"), stateStoreYaml);
        File.WriteAllText(Path.Combine(_eventStoreComponentsDir, "pubsub.yaml"), pubSubYaml);

        File.WriteAllText(Path.Combine(_worksComponentsDir, "statestore.yaml"), stateStoreYaml);
        File.WriteAllText(Path.Combine(_worksComponentsDir, "pubsub.yaml"), pubSubYaml);
        File.Copy(
            Path.Combine(daprComponents, "works", "subscription.work-tree.events.yaml"),
            Path.Combine(_worksComponentsDir, "subscription.work-tree.events.yaml"));

        string sqliteDbPath = Path.Combine(_workspace, "name-resolution.db").Replace('\\', '/');
        _eventStoreConfigPath = Path.Combine(_workspace, "accesscontrol.eventstore.yaml");
        _worksConfigPath = Path.Combine(_workspace, "accesscontrol.works.yaml");

        WriteSidecarConfigWithPlatformAcl(
            Path.Combine(daprComponents, "accesscontrol.yaml"),
            _eventStoreConfigPath,
            sqliteDbPath,
            _sentryPort);
        WriteSidecarConfigWithPlatformAcl(
            Path.Combine(daprComponents, "accesscontrol.works.yaml"),
            _worksConfigPath,
            sqliteDbPath,
            _sentryPort);
    }

    private static void WriteSidecarConfigWithPlatformAcl(string sourceYamlPath, string targetYamlPath, string sqliteDbPath, int sentryPort)
    {
        YamlStream stream = new();
        stream.Load(new StringReader(File.ReadAllText(sourceYamlPath)));
        var root = (YamlMappingNode)stream.Documents.Single().RootNode;
        var spec = (YamlMappingNode)root["spec"];

        // Preserve Platform's exact mTLS + accessControl policies verbatim while binding the disposable Sentry port & SQLite name resolution.
        var mtls = (YamlMappingNode)spec["mtls"];
        mtls.Children[new YamlScalarNode("enabled")] = new YamlScalarNode("true");
        mtls.Children[new YamlScalarNode("sentryAddress")] = new YamlScalarNode($"127.0.0.1:{sentryPort}");

        var nameResolution = new YamlMappingNode
        {
            { "component", "sqlite" },
            { "version", "v1" },
            {
                "configuration",
                new YamlMappingNode
                {
                    { "connectionString", sqliteDbPath },
                    { "cleanupInterval", "0s" },
                }
            },
        };
        spec.Children[new YamlScalarNode("nameResolution")] = nameResolution;

        using var writer = new StringWriter(CultureInfo.InvariantCulture);
        stream.Save(writer, assignAnchors: false);
        File.WriteAllText(targetYamlPath, writer.ToString());
    }

    private async Task StartWorksHostAndSidecarAsync(CancellationToken ct)
    {
        WebApplicationBuilder builder = WebApplication.CreateBuilder(new WebApplicationOptions { EnvironmentName = "Testing" });
        builder.Logging.SetMinimumLevel(LogLevel.Warning);
        builder.WebHost.ConfigureKestrel(k => k.ListenLocalhost(_worksAppPort, o => o.Protocols = HttpProtocols.Http1));

        // Project Platform's WorksWorkTreePolicy through Works__WorkTree__* configuration to prove round-trip fidelity.
        Dictionary<string, string?> projected = _workTreePolicy.ToWorksEnvironmentVariables()
            .ToDictionary(
                static p => p.Key.Replace("__", ":", StringComparison.Ordinal),
                static p => (string?)p.Value,
                StringComparer.Ordinal);
        builder.Configuration.AddInMemoryCollection(projected);
        WorksWorkTreePolicy runtimePolicy = WorksWorkTreePolicy.FromConfiguration(
            builder.Configuration, WorksWorkTreePolicy.RuntimeConfigurationSection);

        _worksHost = builder.Build();
        _worksHost.MapGet("/healthz", () => Results.Ok("healthy"));

        // Contract-faithful synthetic /process endpoint handling work-tree/registry and work/<child>.
        _worksHost.MapPost("/process", async (HttpContext httpContext) =>
        {
            if (!string.Equals(httpContext.Request.Headers[DaprAppChannelToken.HeaderName].ToString(), _worksApiToken, StringComparison.Ordinal))
            {
                return Results.Unauthorized();
            }

            LiveDomainInvokeRequest? req = await httpContext.Request.ReadFromJsonAsync<LiveDomainInvokeRequest>(WebJson, httpContext.RequestAborted);
            if (req is null)
            {
                return Results.BadRequest();
            }

            if (OwnerDispatch is not null) return Results.Ok(OwnerDispatch(req));
            byte[] payloadBytes = Convert.FromBase64String(req.PayloadBase64);
            if (string.Equals(req.Domain, "work-tree", StringComparison.Ordinal)
                && string.Equals(req.AggregateId, "registry", StringComparison.Ordinal))
            {
                if (string.Equals(req.CommandType, "ReserveWorkTreeEdge", StringComparison.Ordinal))
                {
                    ReserveEdgeRequest reserve = JsonSerializer.Deserialize<ReserveEdgeRequest>(payloadBytes, WebJson)
                        ?? throw new InvalidDataException("Invalid ReserveWorkTreeEdge payload.");
                    int currentEdges = _tenantEdgeCounts.GetValueOrDefault(req.TenantId, 0);
                    WorksWorkTreeAdmissionDecision decision = runtimePolicy.EvaluateEdgeReservation(
                        req.TenantId, reserve.ProposedDepth, currentEdges);
                    if (!decision.Allowed)
                    {
                        return Results.Ok(new LiveDomainInvokeResponse(
                            Accepted: false,
                            IsRejection: true,
                            RejectionReason: decision.Reason,
                            Events: []));
                    }

                    _ = _tenantEdgeCounts.AddOrUpdate(req.TenantId, 1, static (_, count) => count + 1);
                    byte[] eventBytes = JsonSerializer.SerializeToUtf8Bytes(reserve.Coordinates);
                    return Results.Ok(new LiveDomainInvokeResponse(
                        Accepted: true,
                        IsRejection: false,
                        RejectionReason: null,
                        Events: [new LiveDomainWireEvent("EdgeReserved", Convert.ToBase64String(eventBytes))]));
                }

                string eventType = req.CommandType switch
                {
                    "AuthorizeChildCreation" => "ChildCreateAuthorized",
                    "AttachWorkTreeEdge" => "EdgeAttached",
                    "ReleaseWorkTreeEdge" => "EdgeReleased",
                    _ => throw new InvalidOperationException($"Unsupported Registry command type '{req.CommandType}'."),
                };
                return Results.Ok(new LiveDomainInvokeResponse(
                    Accepted: true,
                    IsRejection: false,
                    RejectionReason: null,
                    Events: [new LiveDomainWireEvent(eventType, Convert.ToBase64String(payloadBytes))]));
            }

            if (string.Equals(req.Domain, "work", StringComparison.Ordinal)
                && string.Equals(req.CommandType, "CreateWorkItem", StringComparison.Ordinal))
            {
                _ = _childInvocations.AddOrUpdate($"{req.TenantId}/{req.AggregateId}", 1, static (_, c) => c + 1);
                return Results.Ok(new LiveDomainInvokeResponse(
                    Accepted: true,
                    IsRejection: false,
                    RejectionReason: null,
                    Events: [new LiveDomainWireEvent("WorkItemCreated", Convert.ToBase64String(payloadBytes))]));
            }

            return Results.Ok(new LiveDomainInvokeResponse(
                Accepted: false,
                IsRejection: true,
                RejectionReason: $"Unsupported domain/command '{req.Domain}/{req.CommandType}'.",
                Events: []));
        });

        // Declarative Dapr subscriber endpoint bound by DaprComponents/works/subscription.work-tree.events.yaml.
        _worksHost.MapPost("/work-tree/events", async (HttpContext httpContext) =>
        {
            using JsonDocument doc = await JsonDocument.ParseAsync(httpContext.Request.Body, cancellationToken: httpContext.RequestAborted);
            JsonElement root = doc.RootElement;
            JsonElement data = root.TryGetProperty("data", out JsonElement d) ? d : root;
            string tenant = ReadString(data, "tenantId") ?? ReadString(data, "TenantId") ?? ReadString(root, "tenantId") ?? string.Empty;
            string eventType = ReadString(data, "eventTypeName") ?? ReadString(data, "EventTypeName") ?? ReadString(root, "type") ?? string.Empty;
            string messageId = ReadString(data, "messageId") ?? ReadString(data, "MessageId") ?? ReadString(root, "id") ?? string.Empty;
            string topic = ReadString(root, "topic") ?? "work-tree.events";

            _deliveredWorkTreeEvents.Enqueue(new DeliveredWorkTreeEvent(tenant, topic, "/work-tree/events", eventType, messageId));
            return Results.Ok(new { status = "SUCCESS" });
        });

        await _worksHost.StartAsync(ct);
        await WaitForHttpOkAsync($"http://127.0.0.1:{_worksAppPort}/healthz", ct);

        _worksDapr = StartDaprSidecar(
            appId: WorksAppId,
            appPort: _worksAppPort,
            daprHttpPort: _worksDaprHttpPort,
            daprGrpcPort: _worksDaprGrpcPort,
            internalGrpcPort: _worksDaprInternalGrpcPort,
            metricsPort: _worksDaprMetricsPort,
            componentsDir: _worksComponentsDir,
            configPath: _worksConfigPath,
            appApiToken: _worksApiToken,
            logBuffer: _worksDaprLog);

        await WaitForDaprReadyAsync(_worksDapr, _worksDaprHttpPort, "works", _worksDaprLog, ct);
    }

    private async Task StartEventStoreHostAndSidecarAsync(int registryAdapterCount, CancellationToken ct)
    {
        WebApplicationBuilder builder = WebApplication.CreateBuilder(new WebApplicationOptions { EnvironmentName = "Testing" });
        builder.Logging.SetMinimumLevel(LogLevel.Warning);
        builder.WebHost.ConfigureKestrel(k => k.ListenLocalhost(_eventStoreAppPort, o => o.Protocols = HttpProtocols.Http1));

        var configValues = new Dictionary<string, string?>(StringComparer.Ordinal)
        {
            ["DAPR_HTTP_PORT"] = _eventStoreDaprHttpPort.ToString(CultureInfo.InvariantCulture),
            ["DAPR_GRPC_PORT"] = _eventStoreDaprGrpcPort.ToString(CultureInfo.InvariantCulture),
            ["Dapr:HttpPort"] = _eventStoreDaprHttpPort.ToString(CultureInfo.InvariantCulture),
            ["Dapr:GrpcPort"] = _eventStoreDaprGrpcPort.ToString(CultureInfo.InvariantCulture),
            ["APP_API_TOKEN"] = _eventStoreApiToken,
            ["EventStore:Actors:AggregateActorTypeName"] = AggregateActorType,
            ["EventStore:Projections:WorkersEnabled"] = "false",
            ["EventStore:ProjectionChanges:Transport"] = "Direct",
            ["EventStore:Publisher:PubSubName"] = "pubsub",
            ["EventStore:Publisher:TopicOverrides:work"] = "work.events",
            ["EventStore:Publisher:TopicOverrides:work-tree"] = "work-tree.events",
            ["EventStore:Publisher:DeadLetterTopicPrefix"] = "commanddeadletter",
            ["EventStore:DomainServices:Registrations:wildcard_work_v1:AppId"] = "works",
            ["EventStore:DomainServices:Registrations:wildcard_work_v1:MethodName"] = "process",
            ["EventStore:DomainServices:Registrations:wildcard_work_v1:TenantId"] = "*",
            ["EventStore:DomainServices:Registrations:wildcard_work_v1:Domain"] = "work",
            ["EventStore:DomainServices:Registrations:wildcard_work_v1:Version"] = "v1",
            ["EventStore:DomainServices:Registrations:wildcard_work-tree_v1:AppId"] = "works",
            ["EventStore:DomainServices:Registrations:wildcard_work-tree_v1:MethodName"] = "process",
            ["EventStore:DomainServices:Registrations:wildcard_work-tree_v1:TenantId"] = "*",
            ["EventStore:DomainServices:Registrations:wildcard_work-tree_v1:Domain"] = "work-tree",
            ["EventStore:DomainServices:Registrations:wildcard_work-tree_v1:Version"] = "v1",
            ["EventStore:IdempotencyAdmission:Enabled"] = "true",
            ["EventStore:IdempotencyAdmission:ActiveDigestKeyVersion"] = "live-v1",
            ["EventStore:IdempotencyAdmission:DigestKeySource"] = "Configuration",
            ["EventStore:IdempotencyAdmission:DigestKeys:live-v1"] = "MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY=",
            ["Authentication:DaprInternal:AllowedCallers:0"] = "works",
            ["Authentication:DaprInternal:Audience"] = DaprInternalAuthenticationOptions.DefaultAudience,
            ["Authentication:JwtBearer:Authority"] = Issuer,
            ["Authentication:JwtBearer:Issuer"] = Issuer,
            ["Authentication:JwtBearer:Audience"] = "hexalith-eventstore",
            ["Authentication:JwtBearer:AllowedAlgorithms:0"] = "RS256",
            ["Authentication:WorkloadJwtBearer:Authority"] = Issuer,
            ["Authentication:WorkloadJwtBearer:Issuer"] = Issuer,
            ["Authentication:WorkloadJwtBearer:Audience"] = DaprInternalAuthenticationOptions.DefaultAudience,
            ["Authentication:WorkloadJwtBearer:AllowedAlgorithms:0"] = "RS256",
            ["Authentication:WorkloadIssuer:Workload"] = EventStoreAppId,
            ["Authentication:WorkloadIssuer:ClientId"] = EventStoreAppId,
            ["Authentication:WorkloadIssuer:ClientSecret"] = "ephemeral-live-test-secret-" + Guid.NewGuid().ToString("N"),
            ["Authentication:WorkloadIssuer:TokenEndpoint"] = Issuer + "/protocol/openid-connect/token",
        };

        foreach ((string key, string value) in WorksTrustedEffectPolicy.ToEventStoreEnvironmentVariables())
        {
            configValues[key.Replace("__", ":", StringComparison.Ordinal)] = value;
        }

        builder.Configuration.AddInMemoryCollection(configValues);

        builder.Services.AddSingleton(
            new DaprClientBuilder()
                .UseHttpEndpoint($"http://127.0.0.1:{_eventStoreDaprHttpPort}")
                .UseGrpcEndpoint($"http://127.0.0.1:{_eventStoreDaprGrpcPort}")
                .Build());

        // Real EventStore Server + Actors + Trusted-effect retention/floor/proof/delegation/audit + DaprInternal auth.
        builder.Services.AddEventStoreServer(builder.Configuration);
        builder.Services.AddEventStoreTrustedEffectRetention();
        builder.Services.AddSingleton<ITrustedEffectSourceFloorProvider, ActorTrustedEffectSourceFloorProvider>();
        builder.Services.AddSingleton<ITrustedEffectJointRetentionPolicy, ActorTrustedEffectJointRetentionPolicy>();
        builder.Services.AddSingleton<ITrustedEffectAuditSink>(new RecordingTrustedEffectAuditSink(_auditRecords));
#if HEXALITH_WORKS_REGISTRY
        if (OwnerDispatch is not null)
        {
            // Use the Platform byte-binding verifier for every owner request. Only the
            // diagnostic issuer can sign intentionally misaddressed actor controls.
            builder.Services.AddSingleton<ITrustedEffectDelegationVerifier>(sp =>
                new WorksDelegationVerifier(sp.GetRequiredService<IOptionsMonitor<JwtBearerOptions>>(), "tenant-alpha"));
        }
        else
#endif
        {
            builder.Services.AddSingleton<ITrustedEffectDelegationVerifier, JwtTrustedEffectDelegationVerifier>();
        }
        builder.Services.AddSingleton<ICommandStatusStore, InMemoryLiveCommandStatusStore>();
        builder.Services.RemoveAll<IIdempotencyIntentAdapterRegistry>();
        builder.Services.AddSingleton<IIdempotencyIntentAdapterRegistry>(sp => CreateProtocolIntentAdapterRegistry(
            RegistryIntents(),
            sp.GetRequiredService<CanonicalIdempotencyIntentEncoder>()));
        builder.Services.RemoveAll<IDomainServiceResolver>();
        builder.Services.AddSingleton<IDomainServiceResolver>(sp => CreateProtocolDomainServiceResolver(
            sp.GetRequiredService<DaprClient>(),
            sp.GetRequiredService<IOptions<DomainServiceOptions>>(),
            sp.GetRequiredService<ILogger<DomainServiceResolver>>()));
        for (int i = 0; i < registryAdapterCount; i++)
        {
            builder.Services.AddSingleton<IRegistryChildCreationEvidenceAdapter>(OwnerAdapter ?? new LiveWorksRegistryEvidenceAdapter());
        }

        // Replace only IDomainServiceInvoker with a thin sidecar-routed invoker that ALWAYS resolves via EventStore's real IDomainServiceResolver.
        builder.Services.RemoveAll<IDomainServiceInvoker>();
        builder.Services.AddSingleton<IDomainServiceInvoker>(sp => new LivePlatformDaprDomainServiceInvoker(
            sp.GetRequiredService<IDomainServiceResolver>(),
            _httpClient,
            _eventStoreDaprHttpPort));

        // Configure OIDC signing key metadata for BOTH JwtBearer (used by JwtTrustedEffectDelegationVerifier)
        // and EventStore's DaprInternal workload authentication scheme.
        var publicKey = new RsaSecurityKey(_signingKey.Rsa.ExportParameters(includePrivateParameters: false))
        {
            KeyId = _signingKey.KeyId,
        };
        var oidcMetadata = new OpenIdConnectConfiguration { Issuer = Issuer };
        oidcMetadata.SigningKeys.Add(publicKey);
        var staticConfigManager = new StaticConfigurationManager<OpenIdConnectConfiguration>(oidcMetadata);

        builder.Services.AddAuthentication(DaprInternalAuthenticationOptions.SchemeName)
            .AddJwtBearer(JwtBearerDefaults.AuthenticationScheme, options =>
            {
                options.ConfigurationManager = staticConfigManager;
                JwtBearerAuthenticationContract.Configure(options, new JwtBearerAuthenticationOptions
                {
                    Authority = Issuer, Issuer = Issuer, Audience = JwtTrustedEffectDelegationVerifier.Audience,
                    AllowedAlgorithms = [SecurityAlgorithms.RsaSha256],
                });
            })
            .AddEventStoreWorkloadScheme(
                DaprInternalAuthenticationOptions.SchemeName,
                "Authentication:DaprInternal",
                (options, _) => options.Audience = DaprInternalAuthenticationOptions.DefaultAudience);

        builder.Services.PostConfigure<JwtBearerOptions>(EventStoreWorkloadAuthenticationDefaults.JwtContractSection, options =>
        {
            options.ConfigurationManager = staticConfigManager;
            options.TokenValidationParameters.ValidIssuer = Issuer;
            options.TokenValidationParameters.ValidAudience = DaprInternalAuthenticationOptions.DefaultAudience;
            options.TokenValidationParameters.IssuerSigningKey = publicKey;
        });
        builder.Services.PostConfigure<JwtBearerOptions>(DaprInternalAuthenticationOptions.SchemeName, options =>
        {
            options.ConfigurationManager = staticConfigManager;
            options.TokenValidationParameters.ValidIssuer = Issuer;
            options.TokenValidationParameters.ValidAudience = DaprInternalAuthenticationOptions.DefaultAudience;
            options.TokenValidationParameters.IssuerSigningKey = publicKey;
        });
        builder.Services.PostConfigureAll<JwtBearerOptions>(options =>
        {
            options.ConfigurationManager = staticConfigManager;
        });

        builder.Services.AddEventStoreWorkloadPolicies(
            DaprInternalAuthenticationOptions.SchemeName,
            [EventStoreWorkloadOperations.TrustedEffect]);

        builder.Services.AddControllers()
            .AddApplicationPart(typeof(TrustedEffectsController).Assembly);

        _eventStoreHost = builder.Build();
        _eventStoreHost.UseAuthentication();
        _eventStoreHost.UseAuthorization();
        _eventStoreHost.MapGet("/healthz", () => Results.Ok("healthy"));
        _eventStoreHost.MapActorsHandlers();
        _eventStoreHost.MapControllers();

        await _eventStoreHost.StartAsync(ct);
        await WaitForHttpOkAsync($"http://127.0.0.1:{_eventStoreAppPort}/healthz", ct);

        _eventStoreDapr = StartDaprSidecar(
            appId: EventStoreAppId,
            appPort: _eventStoreAppPort,
            daprHttpPort: _eventStoreDaprHttpPort,
            daprGrpcPort: _eventStoreDaprGrpcPort,
            internalGrpcPort: _eventStoreDaprInternalGrpcPort,
            metricsPort: _eventStoreDaprMetricsPort,
            componentsDir: _eventStoreComponentsDir,
            configPath: _eventStoreConfigPath,
            appApiToken: _eventStoreApiToken,
            logBuffer: _eventStoreDaprLog);

        await WaitForDaprReadyAsync(_eventStoreDapr, _eventStoreDaprHttpPort, "eventstore", _eventStoreDaprLog, ct);

        // Allow placement table dissemination for AggregateActor before running tests.
        await Task.Delay(1500, ct);
    }

    private async Task StopEventStoreHostAndSidecarAsync()
    {
        await StopProcessAsync(_eventStoreDapr);
        _eventStoreDapr = null;
        if (_eventStoreHost is not null)
        {
            await _eventStoreHost.StopAsync();
            await _eventStoreHost.DisposeAsync();
            _eventStoreHost = null;
        }
    }

    private async Task StopWorksHostAndSidecarAsync()
    {
        await StopProcessAsync(_worksDapr);
        _worksDapr = null;
        if (_worksHost is not null)
        {
            await _worksHost.StopAsync();
            await _worksHost.DisposeAsync();
            _worksHost = null;
        }
    }

    private Process StartDaprSidecar(
        string appId,
        int appPort,
        int daprHttpPort,
        int daprGrpcPort,
        int internalGrpcPort,
        int metricsPort,
        string componentsDir,
        string configPath,
        string appApiToken,
        StringBuilder logBuffer)
    {
        var psi = new ProcessStartInfo(_daprdPath)
        {
            UseShellExecute = false,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            CreateNoWindow = true,
        };
        psi.Environment["NAMESPACE"] = "default";
        psi.Environment["DAPR_CONTROLPLANE_TRUST_DOMAIN"] = "localhost";
        psi.Environment["DAPR_CONTROLPLANE_NAMESPACE"] = "default";
        psi.Environment["DAPR_TRUST_ANCHORS"] = _trustAnchorsPem;
        psi.Environment["DAPR_CERT_CHAIN"] = _certChainPem;
        psi.Environment["DAPR_CERT_KEY"] = _certKeyPem;
        psi.Environment["APP_API_TOKEN"] = appApiToken;

        string[] args =
        [
            "--app-id", appId,
            "--app-port", appPort.ToString(CultureInfo.InvariantCulture),
            "--app-protocol", "http",
            "--dapr-http-port", daprHttpPort.ToString(CultureInfo.InvariantCulture),
            "--dapr-grpc-port", daprGrpcPort.ToString(CultureInfo.InvariantCulture),
            "--dapr-internal-grpc-port", internalGrpcPort.ToString(CultureInfo.InvariantCulture),
            "--metrics-port", metricsPort.ToString(CultureInfo.InvariantCulture),
            "--resources-path", componentsDir,
            "--config", configPath,
            "--placement-host-address", $"127.0.0.1:{_placementPort}",
            "--enable-mtls",
            "--sentry-address", $"127.0.0.1:{_sentryPort}",
            "--log-level", "warn",
        ];
        foreach (string arg in args)
        {
            psi.ArgumentList.Add(arg);
        }

        var process = new Process { StartInfo = psi };
        process.OutputDataReceived += (_, e) =>
        {
            if (e.Data is not null)
            {
                lock (logBuffer)
                {
                    logBuffer.AppendLine(e.Data);
                }
            }
        };
        process.ErrorDataReceived += (_, e) =>
        {
            if (e.Data is not null)
            {
                lock (logBuffer)
                {
                    logBuffer.AppendLine(e.Data);
                }
            }
        };
        process.Start();
        process.BeginOutputReadLine();
        process.BeginErrorReadLine();
        return process;
    }

    private async Task WaitForDaprReadyAsync(
        Process process,
        int daprHttpPort,
        string name,
        StringBuilder logBuffer,
        CancellationToken ct)
    {
        DateTimeOffset deadline = DateTimeOffset.UtcNow.AddSeconds(30);
        string healthUrl = $"http://127.0.0.1:{daprHttpPort}/v1.0/healthz/outbound";
        while (DateTimeOffset.UtcNow < deadline)
        {
            if (process.HasExited)
            {
                throw new InvalidOperationException($"daprd ({name}) exited early with code {process.ExitCode}:\n{logBuffer}");
            }

            try
            {
                using HttpResponseMessage resp = await _httpClient.GetAsync(healthUrl, ct);
                if (resp.IsSuccessStatusCode)
                {
                    return;
                }
            }
            catch (HttpRequestException)
            {
                // Keep waiting.
            }

            await Task.Delay(250, ct);
        }

        throw new TimeoutException($"daprd ({name}) failed to become healthy on {healthUrl}:\n{logBuffer}");
    }

    private async Task WaitForHttpOkAsync(string url, CancellationToken ct)
    {
        DateTimeOffset deadline = DateTimeOffset.UtcNow.AddSeconds(20);
        while (DateTimeOffset.UtcNow < deadline)
        {
            try
            {
                using HttpResponseMessage resp = await _httpClient.GetAsync(url, ct);
                if (resp.IsSuccessStatusCode)
                {
                    return;
                }
            }
            catch (HttpRequestException)
            {
                // Keep waiting.
            }

            await Task.Delay(150, ct);
        }

        throw new TimeoutException($"HTTP endpoint {url} did not become ready.");
    }

    private static async Task WaitForTcpPortAsync(string host, int port, TimeSpan timeout)
    {
        DateTimeOffset deadline = DateTimeOffset.UtcNow.Add(timeout);
        while (DateTimeOffset.UtcNow < deadline)
        {
            try
            {
                using var client = new TcpClient();
                await client.ConnectAsync(host, port);
                return;
            }
            catch (SocketException)
            {
                await Task.Delay(150);
            }
        }

        throw new TimeoutException($"TCP endpoint {host}:{port} did not become reachable within {timeout}.");
    }

    private static async Task<string?> TryGetHostUidGidAsync()
    {
        if (OperatingSystem.IsWindows())
        {
            return null;
        }

        try
        {
            using Process? u = Process.Start(new ProcessStartInfo("id", "-u") { RedirectStandardOutput = true, UseShellExecute = false });
            using Process? g = Process.Start(new ProcessStartInfo("id", "-g") { RedirectStandardOutput = true, UseShellExecute = false });
            if (u is null || g is null)
            {
                return null;
            }

            string uid = (await u.StandardOutput.ReadToEndAsync()).Trim();
            string gid = (await g.StandardOutput.ReadToEndAsync()).Trim();
            await u.WaitForExitAsync();
            await g.WaitForExitAsync();
            return u.ExitCode == 0 && g.ExitCode == 0 && !string.IsNullOrEmpty(uid) && !string.IsNullOrEmpty(gid)
                ? $"{uid}:{gid}"
                : null;
        }
        catch
        {
            return null;
        }
    }

    private static async Task<string> WaitForCredentialFileAsync(string path)
    {
        DateTimeOffset deadline = DateTimeOffset.UtcNow.AddSeconds(20);
        while (DateTimeOffset.UtcNow < deadline)
        {
            if (File.Exists(path))
            {
                string content = await File.ReadAllTextAsync(path);
                if (!string.IsNullOrWhiteSpace(content))
                {
                    return content;
                }
            }

            await Task.Delay(150);
        }

        throw new TimeoutException($"Timed out waiting for Sentry credential file '{path}'.");
    }

    private static Task<string> RunDockerCommandAsync(string[] arguments) => StartDockerContainerAsync(arguments);

    private static async Task<string> StartDockerContainerAsync(string[] arguments)
    {
        var psi = new ProcessStartInfo("docker")
        {
            UseShellExecute = false,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
        };
        foreach (string arg in arguments)
        {
            psi.ArgumentList.Add(arg);
        }

        using Process process = Process.Start(psi) ?? throw new InvalidOperationException("Failed to start docker CLI.");
        string stdout = await process.StandardOutput.ReadToEndAsync();
        string stderr = await process.StandardError.ReadToEndAsync();
        await process.WaitForExitAsync();
        if (process.ExitCode != 0)
        {
            throw new InvalidOperationException($"docker {string.Join(' ', arguments)} failed ({process.ExitCode}): {stderr}");
        }

        return stdout.Trim();
    }

    private static async Task StopDockerContainerAsync(string? containerId)
    {
        if (string.IsNullOrWhiteSpace(containerId))
        {
            return;
        }

        try
        {
            var psi = new ProcessStartInfo("docker")
            {
                UseShellExecute = false,
                RedirectStandardOutput = true,
                RedirectStandardError = true,
            };
            psi.ArgumentList.Add("rm");
            psi.ArgumentList.Add("-f");
            psi.ArgumentList.Add(containerId);
            using Process? process = Process.Start(psi);
            if (process is not null)
            {
                await process.WaitForExitAsync();
            }
        }
        catch
        {
            // Best-effort cleanup.
        }
    }

    private static async Task StopProcessAsync(Process? process)
    {
        if (process is null)
        {
            return;
        }

        try
        {
            if (!process.HasExited)
            {
                process.Kill(entireProcessTree: true);
                await process.WaitForExitAsync();
            }
        }
        catch
        {
            // Best-effort cleanup.
        }
        finally
        {
            process.Dispose();
        }
    }

    private static IDomainServiceResolver CreateProtocolDomainServiceResolver(
        DaprClient daprClient,
        IOptions<DomainServiceOptions> options,
        ILogger<DomainServiceResolver> logger)
    {
        ConstructorInfo ctor = typeof(DomainServiceResolver).GetConstructor(
            BindingFlags.Instance | BindingFlags.NonPublic,
            binder: null,
            [
                typeof(DaprClient),
                typeof(IOptions<DomainServiceOptions>),
                typeof(ILogger<DomainServiceResolver>),
                typeof(Hexalith.EventStore.ServiceDefaults.Routing.IRouteCatalogAuthority),
            ],
            modifiers: null)
            ?? throw new InvalidOperationException("DomainServiceResolver protocol constructor not found.");
        return (IDomainServiceResolver)ctor.Invoke([daprClient, options, logger, null]);
    }

    private IEnumerable<IIdempotencyIntentAdapter> RegistryIntents()
    {
#if HEXALITH_WORKS_REGISTRY
        if (OwnerDispatch is not null) return Hexalith.Works.Routing.WorksCatalogAdapters.Create();
#endif
        return [new LiveWorksRegistryIntentAdapter()];
    }

    private static IIdempotencyIntentAdapterRegistry CreateProtocolIntentAdapterRegistry(
        IEnumerable<IIdempotencyIntentAdapter> adapters,
        CanonicalIdempotencyIntentEncoder encoder)
    {
        ConstructorInfo ctor = typeof(IdempotencyIntentAdapterRegistry).GetConstructor(
            BindingFlags.Instance | BindingFlags.NonPublic,
            binder: null,
            [
                typeof(IEnumerable<IIdempotencyIntentAdapter>),
                typeof(CanonicalIdempotencyIntentEncoder),
                typeof(Hexalith.EventStore.ServiceDefaults.Routing.IRouteCatalogAuthority),
            ],
            modifiers: null)
            ?? throw new InvalidOperationException("IdempotencyIntentAdapterRegistry protocol constructor not found.");
        return (IIdempotencyIntentAdapterRegistry)ctor.Invoke([adapters, encoder, null]);
    }

    private static string ResolvePlatformRoot()
    {
        string? configured = Environment.GetEnvironmentVariable("HEXALITH_PLATFORM_ROOT");
        if (!string.IsNullOrWhiteSpace(configured) && File.Exists(Path.Combine(configured, "apphost.cs")))
        {
            return Path.GetFullPath(configured);
        }

        foreach (string seed in new[] { Environment.CurrentDirectory, AppContext.BaseDirectory })
        {
            DirectoryInfo? directory = new(seed);
            while (directory is not null && !File.Exists(Path.Combine(directory.FullName, "apphost.cs")))
            {
                directory = directory.Parent;
            }

            if (directory is not null)
            {
                return directory.FullName;
            }
        }

        throw new InvalidOperationException("The Platform checkout root could not be located.");
    }

    private static string ResolveDaprdPath()
    {
        string? explicitDaprd = Environment.GetEnvironmentVariable("WORKS_REGISTRY_DAPRD_PATH");
        if (!string.IsNullOrWhiteSpace(explicitDaprd))
        {
            string resolved = Path.GetFullPath(explicitDaprd);
            return File.Exists(resolved)
                ? resolved
                : throw new FileNotFoundException("Qualified WORKS_REGISTRY_DAPRD_PATH binary was not found.", resolved);
        }

        string? configuredHome = Environment.GetEnvironmentVariable("HEXALITH_DAPR_HOME");
        string home = !string.IsNullOrWhiteSpace(configuredHome)
            ? configuredHome
            : Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
        string candidate = Path.Combine(home, ".dapr", "bin", OperatingSystem.IsWindows() ? "daprd.exe" : "daprd");
        return File.Exists(candidate)
            ? candidate
            : throw new FileNotFoundException("Qualified daprd binary was not found.", candidate);
    }

    private static int[] AllocatePorts(int count)
    {
        TcpListener[] listeners = new TcpListener[count];
        int[] ports = new int[count];
        try
        {
            for (int i = 0; i < count; i++)
            {
                listeners[i] = new TcpListener(IPAddress.Loopback, 0);
                listeners[i].Start();
                ports[i] = ((IPEndPoint)listeners[i].LocalEndpoint).Port;
            }
        }
        finally
        {
            foreach (TcpListener? listener in listeners)
            {
                listener?.Stop();
            }
        }

        return ports;
    }

    private static RsaSecurityKey CreateRsaKey()
    {
        RSA rsa = RSA.Create(2048);
        return new RsaSecurityKey(rsa) { KeyId = "works-registry-live-key" };
    }

    private static string? ReadString(JsonElement element, string property)
        => element.ValueKind == JsonValueKind.Object && element.TryGetProperty(property, out JsonElement val) && val.ValueKind == JsonValueKind.String
            ? val.GetString()
            : null;
}

internal sealed record ReserveEdgeRequest(RegistryChildCreation Coordinates, int ProposedDepth);

internal sealed record LiveDomainInvokeRequest(
    string TenantId,
    string Domain,
    string AggregateId,
    string CommandType,
    string PayloadBase64,
    string CorrelationId,
    string MessageId,
    string UserId);

internal sealed record LiveDomainWireEvent(string EventTypeName, string PayloadBase64);

internal sealed record LiveDomainInvokeResponse(
    bool Accepted,
    bool IsRejection,
    string? RejectionReason,
    LiveDomainWireEvent[] Events);

internal sealed record LiveSerializedEvent(string EventTypeName, byte[] PayloadBytes) : ISerializedEventPayload
{
    public string SerializationFormat => "json";
}

internal sealed record DeliveredWorkTreeEvent(
    string Tenant,
    string Topic,
    string Route,
    string EventTypeName,
    string MessageId);

internal sealed class LivePlatformDaprDomainServiceInvoker(
    IDomainServiceResolver resolver,
    HttpClient httpClient,
    int eventStoreDaprHttpPort) : IDomainServiceInvoker
{
    private static readonly JsonSerializerOptions WebJson = new(JsonSerializerDefaults.Web);

    public Task<DomainResult> InvokeTrustedEffectAsync(
        CommandEnvelope command,
        object? currentState,
        bool includePostCommandState,
        string? snapshotCaptureProfileId,
        TrustedEffectOrigin origin,
        CancellationToken cancellationToken = default)
        => InvokeAsync(command, currentState, cancellationToken);

    public async Task<DomainResult> InvokeAsync(
        CommandEnvelope command,
        object? currentState,
        CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(command);

        // ALWAYS resolve through EventStore's real IDomainServiceResolver.ResolveAsync (never scanning .Values).
        DomainServiceRegistration registration = await resolver
            .ResolveAsync(command.TenantId, command.Domain, "v1", cancellationToken)
            .ConfigureAwait(false)
            ?? throw new DomainServiceNotFoundException(command.TenantId, command.Domain, "v1");

        var request = new LiveDomainInvokeRequest(
            command.TenantId,
            command.Domain,
            command.AggregateId,
            command.CommandType,
            Convert.ToBase64String(command.Payload),
            command.CorrelationId,
            command.MessageId,
            command.UserId);

        string url = $"http://127.0.0.1:{eventStoreDaprHttpPort}/v1.0/invoke/{registration.AppId}/method/{registration.MethodName}";
        using HttpResponseMessage response = await httpClient.PostAsJsonAsync(url, request, cancellationToken).ConfigureAwait(false);
        if (!response.IsSuccessStatusCode)
        {
            string body = await response.Content.ReadAsStringAsync(cancellationToken).ConfigureAwait(false);
            Console.Error.WriteLine($"[LivePlatformDaprDomainServiceInvoker] {url} returned {(int)response.StatusCode}: {body}");
            throw new HttpRequestException($"Dapr invoke {url} failed with {(int)response.StatusCode}: {body}", null, response.StatusCode);
        }
        LiveDomainInvokeResponse wire = await response.Content.ReadFromJsonAsync<LiveDomainInvokeResponse>(WebJson, cancellationToken).ConfigureAwait(false)
            ?? throw new InvalidOperationException("Domain service returned empty response.");

        if (wire.IsRejection || !wire.Accepted)
        {
            return DomainResult.Rejection([new LiveRejectionEvent(wire.RejectionReason ?? "rejected")]);
        }

        IEventPayload[] events = wire.Events
            .Select(static e => (IEventPayload)new LiveSerializedEvent(e.EventTypeName, Convert.FromBase64String(e.PayloadBase64)))
            .ToArray();
        return events.Length == 0 ? DomainResult.NoOp() : DomainResult.Success(events);
    }
}

internal sealed record LiveRejectionEvent(string Reason) : IRejectionEvent;

internal sealed class LiveWorksRegistryEvidenceAdapter : IRegistryChildCreationEvidenceAdapter
{
    public RegistryChildCreation? ReadCommand(ReadOnlyMemory<byte> commandPayload)
    {
        using JsonDocument document = JsonDocument.Parse(commandPayload);
        JsonElement element = document.RootElement;
        RegistryChildCreation? coordinates = element.GetProperty("coordinates").Deserialize<RegistryChildCreation>();
        string computed = Digest(element.GetProperty("childPayload").GetString()!);
        return coordinates?.ReservedPayloadDigest == computed ? coordinates : null;
    }

    public RegistryChildCreation? ReadAuthorization(ProjectionEventDto authorization)
        => JsonSerializer.Deserialize<RegistryChildCreation>(authorization.Payload);

    public (RegistryChildCreation Creation, long AuthorizationSequence)? FoldCreating(
        IReadOnlyList<ProjectionEventDto> history,
        string child)
    {
        (RegistryChildCreation Creation, long AuthorizationSequence)? creating = null;
        foreach (ProjectionEventDto item in history)
        {
            RegistryChildCreation fields = ReadAuthorization(item)
                ?? throw new JsonException("Missing Registry coordinates.");
            if (!string.Equals(fields.Child, child, StringComparison.Ordinal))
            {
                continue;
            }

            creating = item.EventTypeName switch
            {
                "ChildCreateAuthorized" => (fields, item.SequenceNumber),
                "EdgeReserved" or "EdgeReleased" or "EdgeAttached" => null,
                _ => throw new JsonException("Unsupported Registry fixture event."),
            };
        }

        return creating;
    }

    internal static string Digest(string childPayload)
        => EffectIdentityCodec.RenderDigest(SHA256.HashData(Encoding.UTF8.GetBytes(childPayload)));
}

internal sealed class LiveWorksRegistryIntentAdapter(string commandType = "CreateWorkItem") : IIdempotencyIntentAdapter
{
    public string CommandType => commandType;

    public string AdapterId => "works-registry-fixture";

    public string OperationId => "create-work-item";

    public int DescriptorVersion => 1;

    public IdempotencyReplayRetentionTier RetentionTier => IdempotencyReplayRetentionTier.Mutation;

    public IdempotencyCanonicalIntent CreateIntent(IdempotencyIntentCommand command)
        => new(
            $"{command.Tenant}/{command.Domain}/{command.AggregateId}",
            command.Payload,
            SemanticOptions: null,
            PolicyVersion: "registry-proof-v1",
            DelegatedTaskScope: null,
            CredentialScope: null);

    internal static string ComputeDigest(TrustedEffectSubmission submission, IIdempotencyIntentAdapter? adapter = null)
    {
        adapter ??= new LiveWorksRegistryIntentAdapter();
        EffectIdentity identity = submission.Identity;
        IdempotencyCanonicalIntent intent = adapter.CreateIntent(new IdempotencyIntentCommand(
            submission.CommandType,
            identity.Tenant,
            identity.TargetDomain,
            identity.TargetAggregate,
            submission.CommandPayload,
            null));
        return EffectIdentityCodec.RenderDigest(SHA256.HashData(new CanonicalIdempotencyIntentEncoder().Encode(
            adapter.AdapterId,
            adapter.OperationId,
            adapter.DescriptorVersion,
            adapter.RetentionTier,
            intent)));
    }
}

internal sealed class RecordingTrustedEffectAuditSink(ConcurrentQueue<TrustedEffectAuditRecord> sink) : ITrustedEffectAuditSink
{
    public Task AppendAsync(TrustedEffectAuditRecord record, CancellationToken cancellationToken = default)
    {
        sink.Enqueue(record);
        return Task.CompletedTask;
    }
}

internal sealed class InMemoryLiveCommandStatusStore : ICommandStatusStore
{
    private readonly ConcurrentDictionary<string, CommandStatusRecord> _records = new(StringComparer.Ordinal);

    public Task WriteStatusAsync(string tenantId, string messageId, CommandStatusRecord status, CancellationToken cancellationToken = default)
    {
        _records[$"{tenantId}:{messageId}"] = status;
        return Task.CompletedTask;
    }

    public Task<CommandStatusRecord?> ReadStatusAsync(string tenantId, string messageId, CancellationToken cancellationToken = default)
        => Task.FromResult(_records.GetValueOrDefault($"{tenantId}:{messageId}"));
}
