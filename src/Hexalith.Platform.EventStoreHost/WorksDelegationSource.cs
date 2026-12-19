#if HEXALITH_WORKS_REGISTRY
using Dapr.Actors;
using Dapr.Actors.Client;

using Hexalith.EventStore.Client.Reminders;
using Hexalith.EventStore.Contracts.Effects;
using Hexalith.EventStore.Contracts.Identity;
using Hexalith.EventStore.Contracts.Security;
using Hexalith.EventStore.Contracts.Streams;
using Hexalith.EventStore.Server.Actors;
using Hexalith.EventStore.Server.Configuration;
using Hexalith.EventStore.Server.Events;
using Hexalith.Works.Server.Aggregates;

using Microsoft.Extensions.Options;

/// <summary>Reads the actor's complete committed stream, including the addressed occurrence, at every issuance.</summary>
internal sealed class WorksDelegationSource(IActorProxyFactory proxies, IOptions<EventStoreActorOptions> options)
{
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
                || fact.Payload is null || !string.Equals(fact.SerializationFormat, "json", StringComparison.OrdinalIgnoreCase)
                || EventStorePayloadProtectionMetadataCarrier.Read(fact.Extensions).State != PayloadProtectionState.Unprotected)
                return false;
        }

        var source = events[id.SourceEnvelopeSequence - 1];
        return source.MessageId == request.CausationId && Match(new StreamReadEvent(source.SequenceNumber,
            source.EventTypeName, source.Payload, source.SerializationFormat, source.MetadataVersion,
            source.MessageId, source.CorrelationId, source.CausationId, source.Timestamp, source.UserId)
            { PayloadVersion = source.PayloadVersion, GlobalPosition = source.GlobalPosition },
            request.Submission, request.CausationId);
    }
}
#endif
