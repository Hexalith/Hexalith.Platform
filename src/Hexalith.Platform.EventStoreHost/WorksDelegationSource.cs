#if HEXALITH_WORKS_REGISTRY
using System.Text.Json;

using Dapr.Actors;
using Dapr.Actors.Client;

using Hexalith.EventStore.Client.Reminders;
using Hexalith.EventStore.Contracts.Effects;
using Hexalith.EventStore.Contracts.Events;
using Hexalith.EventStore.Contracts.Identity;
using Hexalith.EventStore.Contracts.Serialization;
using Hexalith.EventStore.Contracts.Security;
using Hexalith.EventStore.Contracts.Streams;
using Hexalith.EventStore.Server.Actors;
using Hexalith.EventStore.Server.Configuration;
using EventEnvelope = Hexalith.EventStore.Server.Events.EventEnvelope;
using Hexalith.Works.Contracts.Events;
using Hexalith.Works.Contracts.State;
using Hexalith.Works.Contracts.ValueObjects;
using Hexalith.Works.Server.Aggregates;

using Microsoft.Extensions.Options;

/// <summary>Reads the actor's complete committed stream, including the addressed occurrence, at every issuance.</summary>
internal sealed class WorksDelegationSource(IActorProxyFactory proxies, IOptions<EventStoreActorOptions> options)
{
    // Resolve only concrete event types from the selected owner, never caller-supplied CLR names.
    private static readonly IReadOnlyDictionary<string, Type> EventTypes = typeof(WorkItemCreated).Assembly
        .GetTypes().Where(type => !type.IsAbstract && typeof(IEventPayload).IsAssignableFrom(type))
        .SelectMany(type => new[] { type.Name, type.FullName! }.Select(name => (name, type)))
        .ToDictionary(pair => pair.name, pair => pair.type, StringComparer.Ordinal);

    // Older pinned Works.Server versions lack this API. Bind solely from the already revision-checked assembly.
    private static readonly Func<StreamReadEvent, TrustedEffectSubmission, string, bool>? Match =
        typeof(RegistryChildCreationEvidenceAdapter).Assembly
            .GetType("Hexalith.Works.Server.Aggregates.RegistryEffectEvidence")?
            .GetMethod("Matches", [typeof(StreamReadEvent), typeof(TrustedEffectSubmission), typeof(string)])?
            .CreateDelegate<Func<StreamReadEvent, TrustedEffectSubmission, string, bool>>();

    /// <summary>Refuses to serve delegations without a revision-matched owner verifier.</summary>
    internal static void RequireOwner()
    {
        if (Match is null) throw new InvalidOperationException("DependencyNotAvailable: Works Registry occurrence verifier.");
    }

    /// <summary>Gets the full stream in one serialized actor read, without any command or receipt write.</summary>
    internal async Task<EventEnvelope[]> ReadAsync(EffectIdentity id, CancellationToken token)
    {
        var source = new AggregateIdentity(id.Tenant, id.SourceDomain, id.SourceAggregate);
        var actor = proxies.CreateActorProxy<IAggregateActor>(new ActorId(source.ActorId), options.Value.AggregateActorTypeName);
        return await actor.GetEventsAsync(0).WaitAsync(token).ConfigureAwait(false);
    }

    /// <summary>Checks contiguity and scope before asking Works to reconstruct the exact command bytes.</summary>
    internal static bool Matches(EventEnvelope[] events, ReminderDelegationRequest request)
    {
        var id = request.Submission.Identity;
        if (Match is null || id.SourceEnvelopeSequence <= 0 || id.SourceEnvelopeSequence > events.Length) return false;
        long expected = 0;
        foreach (var fact in events)
        {
            if (fact is null || fact.TenantId != id.Tenant || fact.Domain != id.SourceDomain
                || fact.AggregateId != id.SourceAggregate || fact.SequenceNumber != ++expected
                || fact.MetadataVersion != 1 || fact.PayloadVersion is not (null or 1)
                || string.IsNullOrWhiteSpace(fact.MessageId) || fact.Payload is null
                || !string.Equals(fact.SerializationFormat, "json", StringComparison.OrdinalIgnoreCase)
                || EventStorePayloadProtectionMetadataCarrier.Read(fact.Extensions).State != PayloadProtectionState.Unprotected)
                return false;
        }

        var source = events[id.SourceEnvelopeSequence - 1];
        if (source.MessageId != request.CausationId) return false;
        try
        {
            return ValidPrefix(events.AsSpan(0, (int)id.SourceEnvelopeSequence), id)
                && Match(new StreamReadEvent(source.SequenceNumber,
                    source.EventTypeName, source.Payload, source.SerializationFormat, source.MetadataVersion,
                    source.MessageId, source.CorrelationId, source.CausationId, source.Timestamp, source.UserId)
                    { PayloadVersion = source.PayloadVersion, GlobalPosition = source.GlobalPosition },
                    request.Submission, request.CausationId);
        }
        catch (Exception ex) when (ex is JsonException or ArgumentException or InvalidOperationException or OverflowException)
        {
            return false;
        }
    }

    // Keep replay in the owner reducers. A digest over an isolated occurrence cannot establish
    // either the caller's first request or the parent's Unit when it admitted the child.
    private static bool ValidPrefix(ReadOnlySpan<EventEnvelope> prefix, EffectIdentity id)
    {
        var registry = new WorkTreeState();
        var parent = new WorkItemState();
        foreach (var envelope in prefix)
        {
            if (string.IsNullOrEmpty(envelope.EventTypeName) || !EventTypes.TryGetValue(envelope.EventTypeName, out Type? type)
                || JsonSerializer.Deserialize(envelope.Payload, type, EventStorePayloadSerialization.Options) is not IEventPayload fact
                || type.GetProperty(nameof(TenantId))?.GetValue(fact) is not TenantId tenant || tenant.Value != id.Tenant
                || type.GetProperty(nameof(WorkItemId))?.GetValue(fact) is not WorkItemId item || item.Value != id.SourceAggregate)
                return false;

            if (fact is IWorkTreeEvent tree)
            {
                if (id.SourceDomain != "work-tree") return false;
                registry.Replay(tree);
                continue;
            }

            if (id.SourceDomain != "work") return false;
            if (fact is IRejectionEvent) continue;
            if (type.GetProperty("AggregateId")?.GetValue(fact) as string != id.SourceAggregate
                || type.GetProperty("Sequence")?.GetValue(fact) is not long sequence || sequence <= 0
                || (fact is WorkItemCreated) != (parent.WorkItemId is null))
                return false;

            switch (fact)
            {
                case WorkItemCreated created when created.Obligation is not null: parent.Apply(created); break;
                case WorkItemCreated: return false;
                case ReEstimated estimate:
                    // Missing Estimated deserializes as zero. Never establish an inherited
                    // Unit from an incomplete re-estimation, even if its digest agrees.
                    using (var raw = JsonDocument.Parse(envelope.Payload))
                    {
                        if (estimate.Unit is null || !raw.RootElement.EnumerateObject().Any(property =>
                            property.Name.Equals(nameof(ReEstimated.Estimated), StringComparison.OrdinalIgnoreCase)))
                            return false;
                    }
                    parent.Apply(estimate);
                    break;
                case ChildAdmitted admitted: parent.Apply(admitted); break;
                case ChildRequestConflicted conflict: parent.Apply(conflict); break;
            }
        }
        return true;
    }
}
#endif
