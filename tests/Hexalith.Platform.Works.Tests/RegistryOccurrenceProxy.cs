#if HEXALITH_WORKS_REGISTRY
namespace Hexalith.Platform.Works.Tests;

using System.Reflection;

using Dapr.Actors;
using Dapr.Actors.Client;
using Hexalith.EventStore.Server.Actors;
using Hexalith.EventStore.Server.Events;

/// <summary>Diagnostic source actor. Only one exact stream read is implemented. No command method exists.</summary>
public class RegistryOccurrenceProxy : DispatchProxy
{
    private int _reads;

    /// <summary>Counts reads across retries.</summary>
    internal int Reads => Volatile.Read(ref _reads);

    /// <summary>Tracks accidental operations other than the scoped read.</summary>
    internal bool UnexpectedCall { get; private set; }

    /// <summary>Provides the read-only actor to the factory double.</summary>
    internal IAggregateActor? Reader { get; set; }

    /// <inheritdoc/>
    protected override object Invoke(MethodInfo? targetMethod, object?[]? args)
    {
        if (targetMethod?.Name == nameof(IActorProxyFactory.CreateActorProxy)
            && args is [ActorId id, "AggregateActor", ..] && id.ToString() == "tenant-alpha:work-tree:registry"
            && Reader is { } reader)
            return reader;
        if (targetMethod?.Name == nameof(IAggregateActor.GetEventsAsync) && args is [0L] && Reader is null)
        {
            Interlocked.Increment(ref _reads);
            return Task.FromResult<EventEnvelope[]>([new("message-1", "registry", "work-tree", "tenant-alpha",
                "work-tree", 1, 1, DateTimeOffset.UnixEpoch, "correlation", "cause", "user", "v1",
                "ChildRequested", 1, "json", WorksRegistryOwnerTests.Bytes("ChildRequested"), null)]);
        }

        UnexpectedCall = true;
        throw new InvalidOperationException("Only a scoped read of the Registry stream is allowed.");
    }
}
#endif
