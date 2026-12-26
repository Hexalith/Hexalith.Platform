using Hexalith.Builds.Tooling.ReleaseRecords;

namespace Hexalith.Platform.AttemptStore;

/// <summary>Minimal pre-mutation holder information for an offline comparison.</summary>
public sealed record SharedInfrastructureHolder(
    string Environment,
    string Executor,
    string AttemptSha256,
    long Revision,
    long Epoch,
    long NotBeforeUnixSeconds,
    long ExpiresExclusiveUnixSeconds);

/// <summary>Overlapping observations only. Neither a lock acquisition nor a write fence.</summary>
public sealed record SharedInfrastructureHolders(SharedInfrastructureHolder Staging, SharedInfrastructureHolder Production);

public sealed partial class AttemptStore
{
    /// <summary>
    /// Reads both verified shared-infrastructure holders before the first mutation.
    /// The caller checks the returned time bounds and enforces both fences at each effect.
    /// </summary>
    public static async Task<SharedInfrastructureHolders> ReadPendingSharedInfrastructureAsync(
        AttemptStore staging, AttemptStore production, CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(staging);
        ArgumentNullException.ThrowIfNull(production);
        CurrentHead stage = await staging.ReadRequiredHeadAsync(Staging, cancellationToken).ConfigureAwait(false);
        CurrentHead prod = await production.ReadRequiredHeadAsync(Production, cancellationToken).ConfigureAwait(false);
        SharedInfrastructureHolder first = await staging.ReadPendingHolderAsync(stage.Head, cancellationToken).ConfigureAwait(false);
        SharedInfrastructureHolder second = await production.ReadPendingHolderAsync(prod.Head, cancellationToken).ConfigureAwait(false);

        // Bracket both record reads. A later write can still invalidate this observation.
        await staging.CheckUnchangedAsync(stage, cancellationToken).ConfigureAwait(false);
        await production.CheckUnchangedAsync(prod, cancellationToken).ConfigureAwait(false);
        Require(Math.Max(first.NotBeforeUnixSeconds, second.NotBeforeUnixSeconds) <
            Math.Min(first.ExpiresExclusiveUnixSeconds, second.ExpiresExclusiveUnixSeconds), "attempt-window-mismatch");
        return new(first, second);
    }

    private async Task CheckUnchangedAsync(CurrentHead previous, CancellationToken cancellationToken)
    {
        CurrentHead current = await ReadRequiredHeadAsync(previous.Head.Environment, cancellationToken).ConfigureAwait(false);
        Require(current.ETag == previous.ETag && current.Digest == previous.Digest, "contention");
    }

    private async Task<SharedInfrastructureHolder> ReadPendingHolderAsync(AttemptStoreHead head, CancellationToken cancellationToken)
    {
        VerifiedRecord<AttemptRecord>? holder = await ReadHolderAsync(head, cancellationToken).ConfigureAwait(false);
        Require(holder is not null, "lock-not-held");
        AttemptRecord attempt = holder.Record.Payload;
        Require(attempt is { AttemptKind: "shared-infrastructure", FirstMutationUtc: null }, "invalid-transition");
        Require(ActiveStop(head, await ReadLastStopAsync(head, cancellationToken).ConfigureAwait(false)) is null, "active-stop");

        // Round inward so serialization cannot lengthen the signed interval.
        DateTimeOffset recorded = holder.Record.RecordedUtc;
        long start = recorded.ToUnixTimeSeconds();
        if (recorded.Ticks % TimeSpan.TicksPerSecond != 0)
        {
            start++;
        }

        long end = Math.Min(attempt.PreMutationDeadlineUtc.ToUnixTimeSeconds(), attempt.MaximumLifetimeUtc.ToUnixTimeSeconds());
        return new(head.Environment, holder.Record.WriterId, holder.Reference.Digest["sha256:".Length..],
            head.Revision, head.Epoch, start, end);
    }
}
