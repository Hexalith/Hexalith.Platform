namespace Hexalith.Platform.Works.Tests;

using System.Net;
using System.Net.Http.Json;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

using Hexalith.EventStore.Contracts.Commands;
using Hexalith.EventStore.Contracts.Effects;
using Hexalith.EventStore.Contracts.Identity;
using Hexalith.EventStore.Contracts.Serialization;
using Hexalith.Platform.Works.Runtime;
using Hexalith.Works.Contracts.Commands;
using Hexalith.Works.Contracts.Events;
using Hexalith.Works.Contracts.ValueObjects;
using Hexalith.Works.Server.Aggregates;

using Shouldly;

using static WorksRegistryOwnerTests;

/// <summary>Disposable actor diagnostic. The transport fixture supplies synthetic delegation and seeds owner facts.</summary>
public sealed class WorksRegistryOwnerLiveTests
{
    [Fact]
    public async Task OwnerAdmissionAndFencedCreationPersistAcrossActorRestart()
    {
        CancellationToken ct = TestContext.Current.CancellationToken;
        const string tenant = "tenant-alpha";
        var registry = new AggregateIdentity(tenant, "work-tree", "registry");
        var parent = new AggregateIdentity(tenant, "work", "work-001");
        var other = new AggregateIdentity(tenant, "work", "work-other");
        var child = new AggregateIdentity(tenant, "work", "child-001");
        int admissions = 0;
        int creations = 0;
        int conflicts = 0;
        var priorAdmission = Read<ChildAdmitted>() with { Sequence = 5 };
        LiveDomainInvokeResponse Dispatch(LiveDomainInvokeRequest request)
        {
            byte[] bytes = Convert.FromBase64String(request.PayloadBase64);
            object fact;
            if (request.CommandType == nameof(AdmitChild))
            {
                Interlocked.Increment(ref admissions);
                var command = JsonSerializer.Deserialize<AdmitChild>(bytes, EventStorePayloadSerialization.Options)!;
                fact = WorkItemAggregate.Admit(command, Parent(new TenantId(request.TenantId), new WorkItemId(request.AggregateId)))
                    .Events.Single();
            }
            else if (request.CommandType == nameof(RecordChildConflict))
            {
                Interlocked.Increment(ref conflicts);
                var command = JsonSerializer.Deserialize<RecordChildConflict>(bytes, EventStorePayloadSerialization.Options)!;
                var state = Parent(new TenantId(request.TenantId), new WorkItemId(request.AggregateId));
                state.Apply(priorAdmission);
                fact = WorkItemAggregate.RecordConflict(command, state).Events.Single();
            }
            else if (request.CommandType == nameof(CreateWorkItem))
            {
                Interlocked.Increment(ref creations);
                var command = JsonSerializer.Deserialize<CreateWorkItem>(bytes, EventStorePayloadSerialization.Options)!;
                fact = WorkItemAggregate.CreateAuthorized(command, null).Events.Single();
            }
            else
            {
                request.CommandType.ShouldStartWith("Seed");
                return new(true, false, null, [new(request.CommandType[4..], request.PayloadBase64)]);
            }

            return new(true, false, null, [new(fact.GetType().Name, Convert.ToBase64String(JsonSerializer.SerializeToUtf8Bytes(fact)))]);
        }

        WorksRegistryLiveFixture NewFixture() => new()
        {
            OwnerAdapter = new RegistryChildCreationEvidenceAdapter(),
            OwnerDispatch = Dispatch,
        };

        static string Hash(string value) => Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(value)));

        static async Task SeedInto(WorksRegistryLiveFixture fixture, AggregateIdentity target, object fact)
        {
            string id = Guid.NewGuid().ToString("N");
            var result = await fixture.Actor(target).ProcessCommandAsync(new CommandEnvelope(id, target.TenantId,
                target.Domain, target.AggregateId, "Seed" + fact.GetType().Name, JsonSerializer.SerializeToUtf8Bytes(fact),
                id, id, "works", null));
            result.Accepted.ShouldBeTrue(result.ErrorMessage);
        }

        static TrustedEffectSubmission Submit(long sequence, string target, string type, byte[] payload)
        {
            var identity = new EffectIdentity(tenant, "work-tree", "registry", sequence, EffectKindCatalog.Registry, "work", target, 0);
            string key = EffectIdentityCodec.ComputeMessageId(identity);
            return new(identity, type, payload, key, key);
        }

        const string createPurpose = WorksTrustedEffectPolicy.RegistryChildCreatePurpose;
        var create = Submit(3, child.AggregateId, nameof(CreateWorkItem), Bytes("CreateWorkItem", "WorkTreeGolden"));
        string key = "effect_receipt_" + EffectIdentityCodec.ComputeEffectId(create.Identity);

        // Independent Redis state: sign the actual authorization while Creating, withhold
        // delivery until Attached. Never clear or change a receipt to manufacture a miss.
        object stale;
        object conflictProof;
        await using (var cold = NewFixture())
        {
            await cold.InitializeAsync();
            await SeedInto(cold, registry, Read<ChildRequested>());
            await SeedInto(cold, registry, Read<EdgeReserved>());
            await SeedInto(cold, registry, Read<ChildCreateAuthorized>());
            var current = (await cold.Actor(registry).GetEventsAsync(0)).Last();
            current.SequenceNumber.ShouldBe(create.Identity.SourceEnvelopeSequence);
            current.EventTypeName.ShouldBe(nameof(ChildCreateAuthorized));
            string signed = cold.SignRegistryDelegation(create, current.MessageId, "works", createPurpose);
            await SeedInto(cold, registry, Read<EdgeAttached>());
            (await cold.ReadActorStateJsonAsync(child.ActorId, key)).ShouldBeNull();
            (await cold.Actor(child).GetCurrentSequenceAsync()).ShouldBe(0);
            using var response = await cold.SubmitTrustedEffectViaWorksSidecarAsync(
                create, current.MessageId, "works", createPurpose, ct, signed);
            response.StatusCode.ShouldBe(HttpStatusCode.OK);
            var denied = (await response.Content.ReadFromJsonAsync<TrustedEffectResult>(ct)).ShouldNotBeNull();
            denied.Disposition.ShouldBe(TrustedEffectDisposition.Denied);
            denied.Replayed.ShouldBeFalse();
            denied.EffectId.ShouldBe(EffectIdentityCodec.ComputeEffectId(create.Identity));
            string denial = (await cold.ReadActorStateJsonAsync(child.ActorId, key)).ShouldNotBeNull();
            var history = await cold.Actor(registry).GetEventsAsync(0);
            history.Select(e => e.EventTypeName).ShouldBe(["ChildRequested", "EdgeReserved", "ChildCreateAuthorized", "EdgeAttached"]);
            (await cold.Actor(child).GetEventsAsync(0)).ShouldBeEmpty();
            creations.ShouldBe(0);
            stale = new
            {
                effectId = denied.EffectId, authorizationSequence = current.SequenceNumber,
                registryHead = history.Last().SequenceNumber, disposition = denied.Disposition.ToString(),
                replayed = denied.Replayed, childHead = await cold.Actor(child).GetCurrentSequenceAsync(),
                creations, receiptSha256 = Hash(denial),
            };

            // Exercise the new grant through the signed gateway on this separate stream.
            await SeedInto(cold, parent, Read<WorkItemCreated>());
            await SeedInto(cold, parent, Read<WorkItemAssigned>());
            await SeedInto(cold, parent, Read<WorkItemQueued>());
            await SeedInto(cold, parent, Read<WorkItemClaimed>());
            await SeedInto(cold, parent, priorAdmission);
            var conflict = Read<ChildRequestConflicted>();
            await SeedInto(cold, registry, Read<EdgeRefused>() with
            {
                RequestId = conflict.RequestId, OriginalDigest = conflict.OriginalDigest, RequestDigest = conflict.ConflictingDigest,
            });
            var refusal = (await cold.Actor(registry).GetEventsAsync(0)).Last();
            refusal.SequenceNumber.ShouldBe(5);
            var record = Submit(refusal.SequenceNumber, parent.AggregateId, nameof(RecordChildConflict),
                JsonSerializer.SerializeToUtf8Bytes(new RecordChildConflict(conflict.TenantId, conflict.WorkItemId,
                    conflict.RequestId, conflict.OriginalDigest, conflict.ConflictingDigest)));
            foreach (bool retry in new[] { false, true })
            {
                using var delivery = await cold.SubmitTrustedEffectViaWorksSidecarAsync(
                    record, refusal.MessageId, "works", WorksTrustedEffectPolicy.RegistryConflictPurpose, ct);
                delivery.StatusCode.ShouldBe(HttpStatusCode.OK);
                var result = (await delivery.Content.ReadFromJsonAsync<TrustedEffectResult>(ct)).ShouldNotBeNull();
                result.Disposition.ShouldBe(TrustedEffectDisposition.Success);
                result.Replayed.ShouldBe(retry);
            }
            var recorded = (await cold.Actor(parent).GetEventsAsync(0)).Single(e => e.EventTypeName == nameof(ChildRequestConflicted));
            recorded.SequenceNumber.ShouldBe(6);
            JsonSerializer.Deserialize<ChildRequestConflicted>(recorded.Payload).ShouldBe(conflict with { Sequence = 6 });
            conflicts.ShouldBe(1);
            (await cold.Actor(child).GetCurrentSequenceAsync()).ShouldBe(0);
            long conflictHead = await cold.Actor(parent).GetCurrentSequenceAsync();
            conflictHead.ShouldBe(6);
            (await cold.Actor(registry).GetCurrentSequenceAsync()).ShouldBe(5);
            conflictProof = new { source = refusal.SequenceNumber, parentHead = conflictHead, conflicts, replayed = true };
        }

        await using var fixture = NewFixture();
        await fixture.InitializeAsync();
        Task Seed(AggregateIdentity target, object fact) => SeedInto(fixture, target, fact);
        foreach (var target in new[] { parent, other })
        {
            var id = new WorkItemId(target.AggregateId);
            await Seed(target, Read<WorkItemCreated>() with { AggregateId = id.Value, WorkItemId = id });
            await Seed(target, Read<WorkItemAssigned>() with { AggregateId = id.Value, WorkItemId = id });
            await Seed(target, Read<WorkItemQueued>() with { AggregateId = id.Value, WorkItemId = id });
            await Seed(target, Read<WorkItemClaimed>() with { AggregateId = id.Value, WorkItemId = id });
        }

        await Seed(registry, Read<ChildRequested>());
        var source = (await fixture.Actor(registry).GetEventsAsync(0)).Single();
        var requested = JsonSerializer.Deserialize<ChildRequested>(source.Payload)!;
        var admit = Submit(source.SequenceNumber, requested.Request.Parent.Value, nameof(AdmitChild),
            JsonSerializer.SerializeToUtf8Bytes(new AdmitChild(requested.RequestId, requested.Request)));
        const string purpose = WorksTrustedEffectPolicy.RegistryAdmitPurpose;
        string original = fixture.SignRegistryDelegation(admit, source.MessageId, "works", purpose);
        Dictionary<string, int> refusals = [];
        foreach (var (reason, attempt) in new Dictionary<string, TrustedEffectSubmission>
        {
            ["otherParent"] = Submit(1, other.AggregateId, nameof(AdmitChild), admit.CommandPayload),
            ["command"] = admit with { CommandType = nameof(CreateWorkItem) },
            ["domain"] = admit with { Identity = admit.Identity with { TargetDomain = "work-tree" } },
            ["tenant"] = admit with { Identity = admit.Identity with { Tenant = "tenant-other" } },
            ["ordinal"] = admit with { Identity = admit.Identity with { Ordinal = 1 } },
            ["source"] = admit with { Identity = admit.Identity with { SourceAggregate = "other" } },
            ["bytes"] = admit with { CommandPayload = [.. admit.CommandPayload, 32] },
            ["occurrence"] = Submit(2, parent.AggregateId, nameof(AdmitChild), admit.CommandPayload),
        })
        {
            using var refused = await fixture.SubmitTrustedEffectViaWorksSidecarAsync(
                attempt, source.MessageId, "works", purpose, ct, original);
            ((int)refused.StatusCode).ShouldBeOneOf(401, 403);
            refusals[reason] = (int)refused.StatusCode;
        }
        foreach ((string workload, string grant) in new[] { ("works-ha", purpose), ("works", "works.registry-reserve") })
        {
            using var refused = await fixture.SubmitTrustedEffectViaWorksSidecarAsync(admit, source.MessageId, workload, grant, ct);
            ((int)refused.StatusCode).ShouldBeOneOf(401, 403);
            refusals[workload == "works" ? "purpose" : "workload"] = (int)refused.StatusCode;
        }

        using var badToken = await fixture.SubmitTrustedEffectViaWorksSidecarAsync(admit, source.MessageId, "works", purpose, ct, "invalid");
        badToken.StatusCode.ShouldBe(HttpStatusCode.Forbidden);
        refusals["token"] = (int)badToken.StatusCode;
        admissions.ShouldBe(0);
        long parentBefore = await fixture.Actor(parent).GetCurrentSequenceAsync();
        parentBefore.ShouldBe(4);
        (await fixture.Actor(other).GetCurrentSequenceAsync()).ShouldBe(4);
        using var admission = await fixture.SubmitTrustedEffectViaWorksSidecarAsync(admit, source.MessageId, "works", purpose, ct, original);
        admission.StatusCode.ShouldBe(HttpStatusCode.OK);
        var admitted = (await fixture.Actor(parent).GetEventsAsync(0)).Single(e => e.EventTypeName == nameof(ChildAdmitted));
        admitted.SequenceNumber.ShouldBe(5);
        var decision = JsonSerializer.Deserialize<ChildAdmitted>(admitted.Payload)!;
        decision.Admission.Request.ShouldBe(requested.Request);
        decision.Admission.RequestId.ShouldBe(requested.RequestId);
        admissions.ShouldBe(1);
        (await fixture.Actor(other).GetCurrentSequenceAsync()).ShouldBe(4);

        await Seed(registry, Read<EdgeReserved>() with { Admission = decision.Admission, ParentAdmissionSequence = admitted.SequenceNumber });
        await Seed(registry, Read<ChildCreateAuthorized>());
        var authorization = (await fixture.Actor(registry).GetEventsAsync(0)).Last();
        authorization.SequenceNumber.ShouldBe(create.Identity.SourceEnvelopeSequence);
        authorization.EventTypeName.ShouldBe(nameof(ChildCreateAuthorized));
        Dictionary<int, int> adapterStatuses = [];
        foreach (int count in new[] { 0, 2 })
        {
            await fixture.RestartEventStoreAsync(count, ct);
            using var unavailable = await fixture.SubmitTrustedEffectViaWorksSidecarAsync(create, authorization.MessageId, "works", createPurpose, ct);
            unavailable.StatusCode.ShouldBe(HttpStatusCode.ServiceUnavailable);
            adapterStatuses[count] = (int)unavailable.StatusCode;
            (await fixture.ReadActorStateJsonAsync(child.ActorId, key)).ShouldBeNull();
            (await fixture.Actor(child).GetCurrentSequenceAsync()).ShouldBe(0);
            creations.ShouldBe(0);
        }

        await fixture.RestartEventStoreAsync(1, ct);
        string firstKey = registry.EventStreamKeyPrefix + "1";
        string saved = (await fixture.ReadActorStateJsonAsync(registry.ActorId, firstKey)).ShouldNotBeNull();
        await fixture.WriteActorStateRawAsync(registry.ActorId, firstKey, "{unreadable");
        using var unreadable = await fixture.SubmitTrustedEffectViaWorksSidecarAsync(create, authorization.MessageId, "works", createPurpose, ct);
        unreadable.StatusCode.ShouldBe(HttpStatusCode.ServiceUnavailable);
        (await fixture.ReadActorStateJsonAsync(child.ActorId, key)).ShouldBeNull();
        (await fixture.Actor(child).GetCurrentSequenceAsync()).ShouldBe(0);
        creations.ShouldBe(0);
        await fixture.WriteActorStateRawAsync(registry.ActorId, firstKey, saved);

        async Task RequireDenied(TrustedEffectSubmission submission, string causation)
        {
            using var refused = await fixture.SubmitTrustedEffectViaWorksSidecarAsync(submission, causation, "works", createPurpose, ct);
            refused.StatusCode.ShouldBe(HttpStatusCode.OK);
            (await refused.Content.ReadFromJsonAsync<TrustedEffectResult>(ct)).ShouldNotBeNull().Disposition
                .ShouldBe(TrustedEffectDisposition.Denied);
        }
        // A different effect key prevents this refusal from masking the canonical receipt miss.
        await RequireDenied(Submit(authorization.SequenceNumber, "child-other", nameof(CreateWorkItem), create.CommandPayload),
            authorization.MessageId);
        (await fixture.Actor(new AggregateIdentity(tenant, "work", "child-other")).GetCurrentSequenceAsync()).ShouldBe(0);
        creations.ShouldBe(0);

        async Task<TrustedEffectResult> Create()
        {
            using var response = await fixture.SubmitTrustedEffectViaWorksSidecarAsync(create, authorization.MessageId, "works", createPurpose, ct);
            response.StatusCode.ShouldBe(HttpStatusCode.OK);
            return (await response.Content.ReadFromJsonAsync<TrustedEffectResult>(ct)).ShouldNotBeNull();
        }

        TrustedEffectResult first = await Create();
        first.Disposition.ShouldBe(TrustedEffectDisposition.Success);
        first.Replayed.ShouldBeFalse();
        string receipt = (await fixture.ReadActorStateJsonAsync(child.ActorId, key)).ShouldNotBeNull();
        var created = (await fixture.Actor(child).GetEventsAsync(0)).Single();
        created.EventTypeName.ShouldBe(nameof(WorkItemCreated));
        created.SequenceNumber.ShouldBe(1);
        created.Payload.ShouldBe(Bytes("WorkItemCreated", "WorkTreeGolden"));
        string childKey = child.EventStreamKeyPrefix + "1";
        string stored = (await fixture.ReadActorStateJsonAsync(child.ActorId, childKey)).ShouldNotBeNull();
        await Seed(registry, Read<EdgeAttached>());
        await fixture.RestartEventStoreAsync(1, ct);
        var attached = (await fixture.Actor(registry).GetEventsAsync(0)).Last();
        attached.EventTypeName.ShouldBe(nameof(EdgeAttached));
        await RequireDenied(Submit(attached.SequenceNumber, child.AggregateId, nameof(CreateWorkItem), create.CommandPayload),
            attached.MessageId);
        var replay = await Create();
        replay.ShouldBe(first with { Replayed = true });
        string repeated = (await fixture.ReadActorStateJsonAsync(child.ActorId, key)).ShouldNotBeNull();
        repeated.ShouldBe(receipt);
        string reloaded = (await fixture.ReadActorStateJsonAsync(child.ActorId, childKey)).ShouldNotBeNull();
        reloaded.ShouldBe(stored);
        (await fixture.Actor(child).GetEventsAsync(0)).Single().Payload.ShouldBe(created.Payload);
        (await fixture.Actor(parent).GetCurrentSequenceAsync()).ShouldBe(5);
        (await fixture.Actor(registry).GetCurrentSequenceAsync()).ShouldBe(4);
        long head = await fixture.Actor(child).GetCurrentSequenceAsync();
        head.ShouldBe(1);
        creations.ShouldBe(1);
        if (Environment.GetEnvironmentVariable("WORKS_REGISTRY_DIAGNOSTIC_PATH") is { } output)
        {
            var report = new
            {
                kind = "synthetic-owner-diagnostic", candidateAcceptance = false, registryDeploymentQualified = false,
                runId = Environment.GetEnvironmentVariable("HEXALITH_WORKS_REGISTRY_RUN_ID"),
                platformRevision = Environment.GetEnvironmentVariable("WORKS_REGISTRY_PLATFORM_REVISION"),
                worksRevision = Environment.GetEnvironmentVariable("WorksRegistryOwnerRevision"),
                tenant, source = source.EventTypeName, sourceSequence = source.SequenceNumber,
                parent = parent.AggregateId, parentBefore, parentAfter = admitted.SequenceNumber,
                admission = admitted.EventTypeName, admissions, refusals,
                otherParentHead = await fixture.Actor(other).GetCurrentSequenceAsync(),
                adapterStatuses, unreadableStatus = (int)unreadable.StatusCode,
                child = child.AggregateId, authorizationSequence = authorization.SequenceNumber,
                created = created.EventTypeName, childHead = created.SequenceNumber, creations,
                attached = attached.EventTypeName, replayHead = head, replayed = replay.Replayed,
                stale, conflictProof, childSha256 = Hash(stored), replayedChildSha256 = Hash(reloaded),
                registryHead = attached.SequenceNumber, parentHead = await fixture.Actor(parent).GetCurrentSequenceAsync(),
                effectId = first.EffectId, receiptSha256 = Hash(receipt), replayedReceiptSha256 = Hash(repeated),
            };
            await File.WriteAllBytesAsync(output, JsonSerializer.SerializeToUtf8Bytes(report), ct);
        }
    }
}
