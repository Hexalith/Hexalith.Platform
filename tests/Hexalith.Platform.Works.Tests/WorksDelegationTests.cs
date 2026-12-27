#if HEXALITH_WORKS_REGISTRY
namespace Hexalith.Platform.Works.Tests;

using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json;

using Hexalith.EventStore.Client.Reminders;
using Hexalith.EventStore.Contracts.Effects;
using Hexalith.EventStore.DomainService;
using Hexalith.EventStore.Server.Commands;
using Hexalith.EventStore.Server.Events;
using Hexalith.EventStore.Server.Pipeline.Commands;
using Hexalith.Platform.Works.Runtime;
using Hexalith.Works.Contracts.Commands;
using Hexalith.Works.Contracts.Events;
using Hexalith.Works.Contracts.ValueObjects;
using Hexalith.Works.Routing;

using Microsoft.IdentityModel.Tokens;
using Shouldly;

using static WorksRegistryOwnerTests;

/// <summary>Owner vectors exercise real signing and SDK verification independently of transport or actor acceptance.</summary>
public sealed class WorksDelegationTests : IIdempotencyIntentAdapterRegistry
{
    private const string Tenant = "tenant-alpha";

    /// <inheritdoc/>
    public TrustedIdempotencyDescriptor Resolve(SubmitCommand command)
    {
        var adapter = WorksCatalogAdapters.Create().Single(a => a.CommandType == command.CommandType);
        var intent = adapter.CreateIntent(new IdempotencyIntentCommand(command.CommandType, command.Tenant,
            command.Domain, command.AggregateId, command.Payload, null));
        return new(adapter.AdapterId, adapter.OperationId, adapter.DescriptorVersion,
            new CanonicalIdempotencyIntentEncoder().Encode(adapter.AdapterId, adapter.OperationId,
                adapter.DescriptorVersion, adapter.RetentionTier, intent), adapter.RetentionTier);
    }

    [Theory]
    [InlineData("registry", 1, "work-001", "AdmitChild", "works.registry-admit")]
    [InlineData("work-001", 2, "registry", "ReserveWorkTreeEdge", "works.registry-reserve")]
    [InlineData("registry", 2, "registry", "AuthorizeChildCreation", "works.registry-authorize")]
    [InlineData("registry", 3, "child-001", "CreateWorkItem", "works.registry-child-create")]
    [InlineData("child-001", 1, "registry", "AttachWorkTreeEdge", "works.registry-attach")]
    [InlineData("registry", 4, "work-001", "SpawnChild", "works.registry-bookkeeping")]
    [InlineData("registry", 5, "work-001", "RecordChildConflict", "works.registry-conflict")]
    public async Task DelegationBindsTheOriginalOccurrenceAndRequiresNewEvidenceOnRetry(
        string source, int position, string target, string command, string purpose)
    {
        var token = TestContext.Current.CancellationToken;
        static string Domain(string name) => name == "registry" ? "work-tree" : "work";
        var id = new EffectIdentity(Tenant, Domain(source), source, position, EffectKindCatalog.Registry, Domain(target), target, 0);
        // Exercise the selected Works executable's internal mapping without exposing it as a new public API.
        var mapping = typeof(WorksCatalogDeclarations).Assembly.GetType("Hexalith.Works.Recovery.WorksEffectPurposes", true)!
            .GetMethod("ForCommand", BindingFlags.Static | BindingFlags.NonPublic, [typeof(EffectIdentity), typeof(string)])!
            .CreateDelegate<Func<EffectIdentity, string, string>>();
        mapping(id, command).ShouldBe(purpose);
        WorksTrustedEffectPolicy.IsAllowed("works", purpose, id.TargetDomain, command).ShouldBeTrue();

        EventEnvelope Fact(int sequence, string type, string folder = "EventPersisterGolden") =>
            new("message-" + sequence, source, Domain(source), Tenant, Domain(source), sequence, sequence,
                DateTimeOffset.UnixEpoch, "correlation", "cause", "user", "v1", type, 1, "json", Bytes(type, folder), null);
        EventEnvelope[] stream = source switch
        {
            "registry" => [Fact(1, "ChildRequested"), Fact(2, "EdgeReserved"), Fact(3, "ChildCreateAuthorized"), Fact(4, "EdgeAttached")],
            "work-001" => [Fact(1, "WorkItemCreated"), Fact(2, "ChildAdmitted")],
            _ => [Fact(1, "WorkItemCreated", "WorkTreeGolden")],
        };
        var requested = Read<ChildRequested>();
        string originalDigest = ChildAdmission.ComputeDigest(requested.RequestId, requested.Request, null);
        string conflictDigest = ChildAdmission.ComputeDigest(requested.RequestId, requested.Request with { Unit = new("day") }, null);
        if (command == "RecordChildConflict")
        {
            var refusal = Read<EdgeRefused>() with
            {
                RequestId = requested.RequestId, OriginalDigest = originalDigest, RequestDigest = conflictDigest,
            };
            stream = [.. stream, Fact(5, "EdgeRefused") with { Payload = JsonSerializer.SerializeToUtf8Bytes(refusal) }];
        }
        byte[] payload = command switch
        {
            "RecordChildConflict" => JsonSerializer.SerializeToUtf8Bytes(new RecordChildConflict(requested.TenantId,
                requested.Request.Parent, requested.RequestId, originalDigest, conflictDigest)),
            "AdmitChild" => JsonSerializer.SerializeToUtf8Bytes(new AdmitChild(requested.RequestId, requested.Request)),
            "ReserveWorkTreeEdge" => JsonSerializer.SerializeToUtf8Bytes(new ReserveWorkTreeEdge(Read<ChildAdmitted>().Admission, position)),
            "AuthorizeChildCreation" => JsonSerializer.SerializeToUtf8Bytes(new AuthorizeChildCreation(Read<EdgeReserved>().Admission, position)),
            "AttachWorkTreeEdge" => JsonSerializer.SerializeToUtf8Bytes(new AttachWorkTreeEdge(Read<EdgeAttached>().Authorization, position)),
            _ => Bytes(command, "WorkTreeGolden"),
        };
        TrustedEffectSubmission Submit(EffectIdentity identity)
        {
            string key = EffectIdentityCodec.ComputeMessageId(identity);
            return new(identity, command, payload, key, key);
        }

        using var authority = new WorksDelegationAuthority();
        ITrustedEffectDelegationVerifier verifier = new WorksDelegationVerifier(authority, Tenant);
        var submission = Submit(id);
        var request = new ReminderDelegationRequest(submission, "works", purpose, stream[position - 1].MessageId);
        int reads = 0;
        Task<string?> Issue(ReminderDelegationRequest candidate, string? caller = "works") =>
            authority.IssueAsync(caller, Tenant, candidate, (actual, _) =>
            {
                reads++;
                return Task.FromResult(stream);
            }, this, token);
        var descriptor = Resolve(new SubmitCommand(submission.MessageId, Tenant, id.TargetDomain, target,
            command, payload, submission.MessageId, "works"));
        string digest = EffectIdentityCodec.RenderDigest(SHA256.HashData(descriptor.CanonicalIntent));
        string first = (await Issue(request)).ShouldNotBeNull();
        string second = (await Issue(request)).ShouldNotBeNull();
        (first != second).ShouldBeTrue();
        reads.ShouldBe(2);
        var context = new TrustedEffectContext("works", purpose, request.CausationId, first);
        await verifier.VerifyAsync(submission, context, digest, token);
        await verifier.VerifyAsync(submission, context with { DelegationToken = second }, digest, token);
        await Should.ThrowAsync<InvalidOperationException>(() => verifier.VerifyAsync(submission, context, "wrong", token));
        await Should.ThrowAsync<InvalidOperationException>(() => verifier.VerifyAsync(submission,
            context with { Purpose = "other" }, digest, token));
        // Keep the verified semantic digest unchanged. Each leg must still bind the exact payload.
        await Should.ThrowAsync<InvalidOperationException>(() => verifier.VerifyAsync(
            submission with { CommandPayload = [.. payload, 32] }, context, digest, token));
        await Should.ThrowAsync<InvalidOperationException>(() => new WorksDelegationVerifier(authority, "other")
            .VerifyAsync(submission, context, digest, token));
        await Should.ThrowAsync<InvalidOperationException>(() => verifier.VerifyAlternateReceiptKeyAsync(
            submission, context, digest, token));
        foreach (var changed in new[]
        {
            context with { Workload = "eventstore-admin" }, context with { CausationId = "other" },
        })
            await Should.ThrowAsync<InvalidOperationException>(() => verifier.VerifyAsync(submission, changed, digest, token));
        using var other = new WorksDelegationAuthority();
        await Should.ThrowAsync<SecurityTokenException>(() => new WorksDelegationVerifier(other, Tenant)
            .VerifyAsync(submission, context, digest, token));

        (await Issue(request, null) is null).ShouldBeTrue();
        (await Issue(request, "eventstore-admin") is null).ShouldBeTrue();
        (await Issue(request with { Purpose = "other" }) is null).ShouldBeTrue();
        (await Issue(request with { CausationId = "other" }) is null).ShouldBeTrue();
        foreach (var changed in new[]
        {
            id with { Tenant = "other" }, id with { Ordinal = 1 }, id with { SourceAggregate = "other" },
            id with { SourceEnvelopeSequence = position + 1 }, id with { TargetAggregate = "work-other" },
            id with { TargetDomain = "foreign" }, id with { EffectKind = EffectKindCatalog.Expiry },
        })
            (await Issue(request with { Submission = Submit(changed) }) is null).ShouldBeTrue();
        foreach (var changed in new[]
        {
            submission with { MessageId = "other" }, submission with { IdempotencyKey = "other" },
            submission with { CommandPayload = [.. payload, 32] }, submission with { CommandType = "RequestChild" },
        })
            (await Issue(request with { Submission = changed }) is null).ShouldBeTrue();
        var original = stream[0];
        if (command == "RecordChildConflict")
        {
            stream[0] = original with { Payload = JsonSerializer.SerializeToUtf8Bytes(requested with { RequestId = "other" }) };
            (await Issue(request) is null).ShouldBeTrue();
            stream[0] = original;
        }
        if (command == "ReserveWorkTreeEdge")
        {
            var created = Read<WorkItemCreated>();
            stream[0] = original with { Payload = JsonSerializer.SerializeToUtf8Bytes(created with { InitialEffort = new(13, new("day")) }) };
            (await Issue(request) is null).ShouldBeTrue();
            stream[0] = original;
        }
        foreach (var changed in new[]
        {
            original with { TenantId = "other" }, original with { Domain = "foreign" },
            original with { AggregateId = "other" }, original with { MetadataVersion = 2 },
            original with { SerializationFormat = "unsupported" },
        })
        {
            stream[0] = changed;
            (await Issue(request) is null).ShouldBeTrue();
        }
        stream[0] = original with { SequenceNumber = 2 };
        (await Issue(request) is null).ShouldBeTrue();
        stream = [];
        (await Issue(request) is null).ShouldBeTrue();
    }
}
#endif
