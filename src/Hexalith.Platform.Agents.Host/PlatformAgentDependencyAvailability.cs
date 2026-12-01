namespace Hexalith.Platform.Agents.Host;

using Hexalith.Agents.Contracts.Security;
using Hexalith.Agents.Server.Ports;

/// <summary>
/// Verified exact-target installation attestation for one external dependency record.
/// A record is treated as available only when status is <c>Available</c>, target commit/version matches
/// the exact installed target, and passing exact-target Level 4/5 evidence is present and current.
/// </summary>
public sealed record PlatformInstalledAvailabilityRecord(
    string RecordId,
    string AcceptedStatus,
    string InstalledTarget,
    string AcceptedTarget,
    bool EvidencePassed,
    DateTimeOffset? EvidenceObservedAt = null,
    DateTimeOffset? EvidenceValidUntil = null);

/// <summary>Source of exact installed-target dependency availability records.</summary>
public interface IPlatformInstalledAvailabilityStore
{
    /// <summary>Returns the verified installed-target record if one exists; null fails closed.</summary>
    PlatformInstalledAvailabilityRecord? Get(string recordId);
}

/// <summary>
/// Default fail-closed availability store: no external dependency is assumed Available without installed
/// exact-target register acceptance and passing qualification evidence.
/// </summary>
public sealed class FailClosedInstalledAvailabilityStore : IPlatformInstalledAvailabilityStore
{
    /// <inheritdoc />
    public PlatformInstalledAvailabilityRecord? Get(string recordId) => null;
}

/// <summary>
/// In-memory store for explicitly supplied exact-target attestations (used by composed hosts and verification fixtures).
/// Never fabricates Available status for records that are absent, Committed, mismatched, failed, or expired.
/// </summary>
public sealed class ConfiguredInstalledAvailabilityStore : IPlatformInstalledAvailabilityStore
{
    private readonly Dictionary<string, PlatformInstalledAvailabilityRecord> _records;

    /// <summary>Initializes a new instance with the supplied verified records.</summary>
    public ConfiguredInstalledAvailabilityStore(IEnumerable<PlatformInstalledAvailabilityRecord> records)
    {
        ArgumentNullException.ThrowIfNull(records);
        _records = new Dictionary<string, PlatformInstalledAvailabilityRecord>(StringComparer.Ordinal);
        foreach (PlatformInstalledAvailabilityRecord record in records)
        {
            ArgumentNullException.ThrowIfNull(record);
            ArgumentException.ThrowIfNullOrWhiteSpace(record.RecordId);
            if (!_records.TryAdd(record.RecordId, record))
            {
                throw new ArgumentException($"Duplicate availability record id '{record.RecordId}'.", nameof(records));
            }
        }
    }

    /// <inheritdoc />
    public PlatformInstalledAvailabilityRecord? Get(string recordId)
        => string.IsNullOrWhiteSpace(recordId) ? null : _records.GetValueOrDefault(recordId);
}

/// <summary>
/// Platform-owned <see cref="IAgentDependencyAvailability"/> implementation enforcing exact installed-target
/// availability. Fails closed with <see cref="DependencyNotAvailable"/> unless the record is explicitly
/// <c>Available</c> with matching target identity and current passing evidence.
/// </summary>
public sealed class PlatformAgentDependencyAvailability(
    IPlatformInstalledAvailabilityStore store,
    TimeProvider clock) : IAgentDependencyAvailability
{
    private readonly IPlatformInstalledAvailabilityStore _store = store ?? throw new ArgumentNullException(nameof(store));
    private readonly TimeProvider _clock = clock ?? throw new ArgumentNullException(nameof(clock));

    /// <inheritdoc />
    public DependencyNotAvailable? Check(string recordId)
    {
        if (string.IsNullOrWhiteSpace(recordId))
        {
            return new DependencyNotAvailable("EXT-HOST-1");
        }

        PlatformInstalledAvailabilityRecord? record = _store.Get(recordId);
        if (record is null
            || !string.Equals(record.RecordId, recordId, StringComparison.Ordinal)
            || !string.Equals(record.AcceptedStatus, "Available", StringComparison.Ordinal)
            || string.IsNullOrWhiteSpace(record.InstalledTarget)
            || string.IsNullOrWhiteSpace(record.AcceptedTarget)
            || !string.Equals(record.InstalledTarget, record.AcceptedTarget, StringComparison.Ordinal)
            || !record.EvidencePassed)
        {
            return new DependencyNotAvailable(recordId);
        }

        DateTimeOffset now = _clock.GetUtcNow();
        if (record.EvidenceObservedAt is not { } observed
            || observed == default
            || observed.Offset != TimeSpan.Zero
            || observed > now)
        {
            return new DependencyNotAvailable(recordId);
        }

        if (record.EvidenceValidUntil is not { } validUntil
            || validUntil == default
            || validUntil.Offset != TimeSpan.Zero
            || validUntil <= now)
        {
            return new DependencyNotAvailable(recordId);
        }

        return null;
    }
}
