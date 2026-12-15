using System.Globalization;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace Hexalith.Platform.Secrets.Authority;

/// <summary>The authority never returns cached state after a storage failure.</summary>
public interface IAuthorityRepository
{
    /// <summary>Reads one coherent durable generation.</summary>
    Task<AuthorityState> ReadAsync(CancellationToken cancellationToken);

    /// <summary>Atomically checks the original operation and commits state and audit.</summary>
    Task<AuthorityReceipt> AdministerAsync(string administratorId, AuthorityAdministration operation, DateTimeOffset now, CancellationToken cancellationToken);
}

/// <summary>Linux durable single-writer file storage, with atomic rename, file/directory fsync, and process fencing.</summary>
public partial class AuthorityRepository : IAuthorityRepository, IDisposable
{
    internal const int MaximumStateBytes = 16 * 1024 * 1024;
    internal const int DefaultRolloverThresholdBytes = 12 * 1024 * 1024;

    private readonly SemaphoreSlim _gate = new(1, 1);
    private bool _uncertain;
    private readonly string _directory;
    private readonly int _rolloverThresholdBytes;
    private readonly int _maximumSegmentBytes;

    private sealed record AuditArchiveDescriptor(long Sequence, string FileName, string Sha256, int ReceiptCount);
    private sealed record AuditArchiveSegment(
        string InstanceId,
        long Sequence,
        AuthorityReceipt[] Receipts,
        [property: JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
        AuditArchiveDescriptor? Previous = null);
    private sealed record EnvelopeHashPayload(AuthorityState State, AuditArchiveDescriptor LatestArchive);
    private sealed record Envelope(
        string Sha256,
        AuthorityState State,
        [property: JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
        AuditArchiveDescriptor? LatestArchive = null);
    private sealed record LoadedStore(AuthorityState ActiveState, AuditArchiveDescriptor? LatestArchive, AuthorityReceipt[] ArchivedReceipts);

    /// <summary>Creates a durable authority repository rooted in <paramref name="directory"/>.</summary>
    public AuthorityRepository(string directory)
        : this(directory, DefaultRolloverThresholdBytes, MaximumStateBytes)
    {
    }

    internal AuthorityRepository(string directory, int rolloverThresholdBytes, int maximumSegmentBytes = MaximumStateBytes)
    {
        ArgumentOutOfRangeException.ThrowIfLessThanOrEqual(rolloverThresholdBytes, 0);
        ArgumentOutOfRangeException.ThrowIfGreaterThan(rolloverThresholdBytes, MaximumStateBytes);
        ArgumentOutOfRangeException.ThrowIfLessThanOrEqual(maximumSegmentBytes, 0);
        ArgumentOutOfRangeException.ThrowIfGreaterThan(maximumSegmentBytes, MaximumStateBytes);
        _directory = Path.TrimEndingDirectorySeparator(Path.GetFullPath(directory));
        _rolloverThresholdBytes = rolloverThresholdBytes;
        _maximumSegmentBytes = maximumSegmentBytes;
    }

    /// <inheritdoc/>
    public Task<AuthorityState> ReadAsync(CancellationToken cancellationToken)
        => LockedAsync(loaded =>
        {
            AuthorityState complete = loaded.ArchivedReceipts.Length == 0
                ? loaded.ActiveState
                : loaded.ActiveState with { Audit = [.. loaded.ArchivedReceipts, .. loaded.ActiveState.Audit] };
            return (loaded.ActiveState, complete, false);
        }, cancellationToken);

    /// <inheritdoc/>
    public Task<AuthorityReceipt> AdministerAsync(string administratorId, AuthorityAdministration operation, DateTimeOffset now, CancellationToken cancellationToken)
        => LockedAsync(loaded =>
        {
            ArgumentNullException.ThrowIfNull(operation);
            string hash = Convert.ToHexString(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(operation, AuthorityJson.Options)));
            AuthorityReceipt? original = FindReceipt(loaded.ArchivedReceipts, loaded.ActiveState.Audit, operation.OperationId);
            if (original is not null)
            {
                if (original.AdministratorId != administratorId || original.PayloadSha256 != hash) { throw new AuthorityConflictException(); }
                return (loaded.ActiveState, original, false);
            }

            if (string.IsNullOrWhiteSpace(administratorId) || !AuthorityEvaluator.Valid(operation))
            {
                throw new ArgumentException("Invalid authority administration.");
            }

            bool matched = operation.ExpectedRevision == loaded.ActiveState.Revision;
            AuthorityState next = matched ? Apply(loaded.ActiveState, operation) : loaded.ActiveState;
            var receipt = new AuthorityReceipt(operation.OperationId, administratorId, hash, operation.Kind, loaded.ActiveState.Revision,
                next.Revision, matched ? "Applied" : "RevisionConflict", now);
            next = next with { Audit = [.. next.Audit, receipt] };
            return (next, receipt, true);
        }, cancellationToken);

    private async Task<T> LockedAsync<T>(Func<LoadedStore, (AuthorityState Next, T Result, bool Write)> operation, CancellationToken cancellationToken)
    {
        await _gate.WaitAsync(cancellationToken).ConfigureAwait(false);
        try
        {
            if (_uncertain || !OperatingSystem.IsLinux()) { throw new IOException("Authority storage is unavailable."); }
            Directory.CreateDirectory(_directory);
            // The lock inode is permanent. Never unlink it: another process could otherwise lock a different inode.
            using FileStream lease = await LeaseAsync(cancellationToken).ConfigureAwait(false);
            string path = Path.Combine(_directory, "authority.json");
            string markerPath = Path.Combine(_directory, "initialized");
            LoadedStore loaded;
            if (File.Exists(path))
            {
                loaded = LoadStore(path);
                if (!File.Exists(markerPath))
                {
                    WriteAtomicFile(markerPath, [], overwrite: false);
                }
            }
            else
            {
                // A lost/deleted snapshot must never silently reset a formerly initialized store.
                if (File.Exists(markerPath)) { throw new IOException("Authority state is missing."); }
                AuthorityState state = AuthorityState.Empty();
                // Commit genesis state before the initialized marker so an interruption prior to Save leaves the directory re-initializable.
                Save(path, state, latestArchive: null);
                WriteAtomicFile(markerPath, [], overwrite: false);
                loaded = new LoadedStore(state, null, []);
            }

            (AuthorityState next, T result, bool write) = operation(loaded);
            if (write)
            {
                cancellationToken.ThrowIfCancellationRequested();
                Save(path, next, loaded.LatestArchive);
            }

            return result;
        }
        catch (JsonException) { throw new IOException("Authority state is unreadable."); }
        finally { _gate.Release(); }
    }

    private LoadedStore LoadStore(string path)
    {
        byte[] envelopeBytes = ReadBoundedBytes(path, MaximumStateBytes, "Authority state exceeds its bound.");
        Envelope envelope = JsonSerializer.Deserialize<Envelope>(envelopeBytes, AuthorityJson.Options)
            ?? throw new IOException("Missing authority state.");
        if (envelope.State is null || !ValidState(envelope.State)) { throw new IOException("Invalid authority state."); }

        AuditArchiveDescriptor? latestArchive = envelope.LatestArchive;
        if (latestArchive is null)
        {
            string expectedHash = ComputeSha256(envelope.State);
            if (!string.Equals(expectedHash, envelope.Sha256, StringComparison.Ordinal)) { throw new IOException("Invalid authority state."); }
        }
        else
        {
            string expectedHash = ComputeSha256(new EnvelopeHashPayload(envelope.State, latestArchive));
            if (!string.Equals(expectedHash, envelope.Sha256, StringComparison.Ordinal)) { throw new IOException("Invalid authority state."); }
        }

        var segmentReceiptsReverse = new List<AuthorityReceipt[]>();
        var seenFileNames = new HashSet<string>(StringComparer.Ordinal);
        if (latestArchive is not null)
        {
            long expectedSequence = latestArchive.Sequence;
            if (expectedSequence < 1) { throw new IOException("Invalid authority audit archive descriptor."); }

            AuditArchiveDescriptor? cursor = latestArchive;
            while (cursor is not null)
            {
                if (!ValidDescriptor(cursor, expectedSequence) || !seenFileNames.Add(cursor.FileName))
                {
                    throw new IOException("Invalid authority audit archive descriptor.");
                }

                string archivePath = Path.Combine(_directory, cursor.FileName);
                if (!File.Exists(archivePath)) { throw new IOException("Authority audit archive is missing."); }

                byte[] archiveBytes = ReadBoundedBytes(archivePath, MaximumStateBytes, "Authority audit archive exceeds its bound.");
                string actualHash = Convert.ToHexString(SHA256.HashData(archiveBytes));
                if (!string.Equals(actualHash, cursor.Sha256, StringComparison.Ordinal))
                {
                    throw new IOException("Authority audit archive integrity check failed.");
                }

                AuditArchiveSegment segment = JsonSerializer.Deserialize<AuditArchiveSegment>(archiveBytes, AuthorityJson.Options)
                    ?? throw new IOException("Authority audit archive is unreadable.");
                if (!string.Equals(segment.InstanceId, envelope.State.InstanceId, StringComparison.Ordinal)
                    || segment.Sequence != cursor.Sequence
                    || segment.Receipts is null
                    || segment.Receipts.Length != cursor.ReceiptCount
                    || segment.Receipts.Length == 0)
                {
                    throw new IOException("Invalid authority audit archive segment.");
                }

                if (expectedSequence == 1)
                {
                    if (segment.Previous is not null) { throw new IOException("Invalid authority audit archive chain."); }
                }
                else if (segment.Previous is null)
                {
                    throw new IOException("Incomplete authority audit archive chain.");
                }

                segmentReceiptsReverse.Add(segment.Receipts);
                cursor = segment.Previous;
                expectedSequence--;
            }
        }

        var seenOperationIds = new HashSet<string>(StringComparer.Ordinal);
        var archivedReceipts = new List<AuthorityReceipt>();
        for (int index = segmentReceiptsReverse.Count - 1; index >= 0; index--)
        {
            foreach (AuthorityReceipt receipt in segmentReceiptsReverse[index])
            {
                if (!ValidReceipt(receipt, envelope.State.InstanceId)) { throw new IOException("Invalid authority audit receipt."); }
                if (!seenOperationIds.Add(receipt.OperationId)) { throw new IOException("Duplicate authority audit operation ID."); }
                archivedReceipts.Add(receipt);
            }
        }

        foreach (AuthorityReceipt receipt in envelope.State.Audit)
        {
            if (!ValidReceipt(receipt, envelope.State.InstanceId)) { throw new IOException("Invalid authority audit receipt."); }
            if (!seenOperationIds.Add(receipt.OperationId)) { throw new IOException("Duplicate authority audit operation ID."); }
        }

        return new LoadedStore(envelope.State, latestArchive, archivedReceipts.ToArray());
    }

    private async Task<FileStream> LeaseAsync(CancellationToken cancellationToken)
    {
        for (int attempt = 0; ; attempt++)
        {
            cancellationToken.ThrowIfCancellationRequested();
            try { return new FileStream(Path.Combine(_directory, "writer.lock"), FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None); }
            catch (IOException) when (attempt < 200) { await Task.Delay(10, cancellationToken).ConfigureAwait(false); }
        }
    }

    private void Save(string path, AuthorityState activeState, AuditArchiveDescriptor? latestArchive)
    {
        byte[] envelopeBytes = SerializeEnvelope(activeState, latestArchive);
        if (envelopeBytes.Length <= _rolloverThresholdBytes)
        {
            WriteAtomicFile(path, envelopeBytes, overwrite: true);
            return;
        }

        if (activeState.Audit.Length == 0)
        {
            if (envelopeBytes.Length > MaximumStateBytes) { throw new IOException("Authority state exceeds its bound."); }
            WriteAtomicFile(path, envelopeBytes, overwrite: true);
            return;
        }

        List<(AuditArchiveDescriptor Descriptor, byte[] Bytes)>? newSegments = null;
        byte[]? rolledEnvelopeBytes = null;

        if (activeState.Audit.Length > 1)
        {
            List<(AuditArchiveDescriptor Descriptor, byte[] Bytes)> olderSegments =
                BuildArchiveSegments(activeState.InstanceId, activeState.Audit.AsSpan(0, activeState.Audit.Length - 1), latestArchive);
            AuthorityState candidateState = activeState with { Audit = [activeState.Audit[^1]] };
            byte[] candidateBytes = SerializeEnvelope(candidateState, olderSegments[^1].Descriptor);
            if (candidateBytes.Length <= _rolloverThresholdBytes)
            {
                newSegments = olderSegments;
                rolledEnvelopeBytes = candidateBytes;
            }
        }

        if (rolledEnvelopeBytes is null)
        {
            newSegments = BuildArchiveSegments(activeState.InstanceId, activeState.Audit.AsSpan(), latestArchive);
            AuthorityState candidateState = activeState with { Audit = [] };
            rolledEnvelopeBytes = SerializeEnvelope(candidateState, newSegments[^1].Descriptor);
        }

        if (rolledEnvelopeBytes.Length > MaximumStateBytes)
        {
            throw new IOException("Authority state exceeds its bound.");
        }

        foreach ((AuditArchiveDescriptor descriptor, byte[] segmentBytes) in newSegments!)
        {
            string archivePath = Path.Combine(_directory, descriptor.FileName);
            WriteAtomicFile(archivePath, segmentBytes, overwrite: false);
        }

        WriteAtomicFile(path, rolledEnvelopeBytes, overwrite: true);
    }

    private List<(AuditArchiveDescriptor Descriptor, byte[] Bytes)> BuildArchiveSegments(
        string instanceId,
        ReadOnlySpan<AuthorityReceipt> receipts,
        AuditArchiveDescriptor? previousArchive)
    {
        var segments = new List<(AuditArchiveDescriptor Descriptor, byte[] Bytes)>();
        int offset = 0;
        AuditArchiveDescriptor? previous = previousArchive;
        long sequence = previous is null ? 1 : checked(previous.Sequence + 1);

        while (offset < receipts.Length)
        {
            ReadOnlySpan<AuthorityReceipt> remaining = receipts[offset..];
            byte[] fullBytes = SerializeSegment(instanceId, sequence, remaining.ToArray(), previous);
            int count;
            byte[] segmentBytes;

            if (fullBytes.Length <= _maximumSegmentBytes)
            {
                count = remaining.Length;
                segmentBytes = fullBytes;
            }
            else
            {
                byte[] singleBytes = SerializeSegment(instanceId, sequence, [remaining[0]], previous);
                if (singleBytes.Length > _maximumSegmentBytes)
                {
                    throw new IOException("Authority audit archive exceeds its bound.");
                }

                int low = 1;
                int high = remaining.Length - 1;
                count = 1;
                segmentBytes = singleBytes;
                while (low <= high)
                {
                    int mid = low + ((high - low) / 2);
                    byte[] probeBytes = SerializeSegment(instanceId, sequence, remaining[..mid].ToArray(), previous);
                    if (probeBytes.Length <= _maximumSegmentBytes)
                    {
                        count = mid;
                        segmentBytes = probeBytes;
                        low = mid + 1;
                    }
                    else
                    {
                        high = mid - 1;
                    }
                }
            }

            string sha256 = Convert.ToHexString(SHA256.HashData(segmentBytes));
            string fileName = $"audit-archive-{sequence.ToString("D8", CultureInfo.InvariantCulture)}-{Guid.NewGuid():N}.json";
            var descriptor = new AuditArchiveDescriptor(sequence, fileName, sha256, count);
            segments.Add((descriptor, segmentBytes));
            previous = descriptor;
            offset += count;
            sequence = checked(sequence + 1);
        }

        return segments;
    }

    internal virtual void WriteAtomicFile(string destinationPath, byte[] bytes, bool overwrite)
    {
        string temporary = Path.Combine(_directory, "transaction-" + Guid.NewGuid().ToString("N") + ".tmp");
        bool renamed = false;
        try
        {
            using (var file = new FileStream(temporary, FileMode.CreateNew, FileAccess.Write, FileShare.None, 4096, FileOptions.WriteThrough))
            {
                file.Write(bytes);
                file.Flush(flushToDisk: true);
            }

            File.Move(temporary, destinationPath, overwrite);
            renamed = true;
            FlushDirectory();
        }
        catch
        {
            // The original operation may have committed. No query or new operation is allowed until restart/reconciliation.
            if (renamed) { _uncertain = true; }
            throw;
        }
        finally { if (!renamed && File.Exists(temporary)) { File.Delete(temporary); } }
    }

    /// <summary>Flushes the rename's containing directory. A failure leaves this process unavailable.</summary>
    protected virtual void FlushDirectory()
    {
        int descriptor = OpenDirectory(_directory, 0x10000 | 0x80000);
        if (descriptor < 0) { throw new IOException("Authority directory cannot be opened."); }
        try { if (Fsync(descriptor) != 0) { throw new IOException("Authority directory flush failed."); } }
        finally { Close(descriptor); }
    }

    private static byte[] SerializeEnvelope(AuthorityState state, AuditArchiveDescriptor? latestArchive)
    {
        Envelope envelope = latestArchive is null
            ? new Envelope(ComputeSha256(state), state)
            : new Envelope(ComputeSha256(new EnvelopeHashPayload(state, latestArchive)), state, latestArchive);
        return JsonSerializer.SerializeToUtf8Bytes(envelope, AuthorityJson.Options);
    }

    private static byte[] SerializeSegment(string instanceId, long sequence, AuthorityReceipt[] receipts, AuditArchiveDescriptor? previous)
        => JsonSerializer.SerializeToUtf8Bytes(new AuditArchiveSegment(instanceId, sequence, receipts, previous), AuthorityJson.Options);

    private static string ComputeSha256<T>(T value)
        => Convert.ToHexString(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(value, AuthorityJson.Options)));

    private static byte[] ReadBoundedBytes(string path, int maximumBytes, string oversizedMessage)
    {
        using var input = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read);
        if (input.Length > maximumBytes) { throw new IOException(oversizedMessage); }
        using var buffer = new MemoryStream((int)Math.Min(input.Length, maximumBytes));
        byte[] chunk = new byte[8192];
        int read;
        while ((read = input.Read(chunk, 0, chunk.Length)) > 0)
        {
            if (buffer.Length + read > maximumBytes) { throw new IOException(oversizedMessage); }
            buffer.Write(chunk, 0, read);
        }

        return buffer.ToArray();
    }

    private static AuthorityReceipt? FindReceipt(AuthorityReceipt[] archived, AuthorityReceipt[] active, string operationId)
    {
        foreach (AuthorityReceipt item in archived)
        {
            if (item.OperationId == operationId) { return item; }
        }

        foreach (AuthorityReceipt item in active)
        {
            if (item.OperationId == operationId) { return item; }
        }

        return null;
    }

    private static AuthorityState Apply(AuthorityState state, AuthorityAdministration operation)
    {
        state = state with { Generation = checked(state.Generation + 1) };
        return operation.Kind switch
        {
            "PublishProfile" => state with { Profile = operation.Profile },
            "SetCaller" => state with { Callers = [.. state.Callers.Where(item => item.CallerId != operation.Caller!.CallerId), operation.Caller!] },
            "SetInventoryHost" => state with { Hosts = [.. state.Hosts.Where(item => item.InventoryAuthorityReference != operation.Host!.InventoryAuthorityReference), operation.Host!] },
            "SetKeyStatus" => state with { KeyStatuses = [.. state.KeyStatuses.Where(item => item.TenantId != operation.KeyStatus!.TenantId
                || item.Purpose != operation.KeyStatus.Purpose || item.Version != operation.KeyStatus.Version), operation.KeyStatus!] },
            _ => throw new ArgumentException("Unknown authority administration."),
        };
    }

    private bool ValidDescriptor(AuditArchiveDescriptor? descriptor, long expectedSequence)
        => descriptor is not null
            && descriptor.Sequence == expectedSequence
            && descriptor.ReceiptCount > 0
            && IsSha256Hex(descriptor.Sha256)
            && ValidArchiveFileName(descriptor.FileName);

    private bool ValidArchiveFileName(string? fileName)
    {
        if (string.IsNullOrWhiteSpace(fileName)
            || fileName.Length > 128
            || !fileName.StartsWith("audit-archive-", StringComparison.Ordinal)
            || !fileName.EndsWith(".json", StringComparison.Ordinal)
            || fileName.Contains("..", StringComparison.Ordinal)
            || Path.IsPathRooted(fileName)
            || !string.Equals(Path.GetFileName(fileName), fileName, StringComparison.Ordinal))
        {
            return false;
        }

        foreach (char character in fileName)
        {
            bool allowed = (character >= 'a' && character <= 'z')
                || (character >= 'A' && character <= 'Z')
                || (character >= '0' && character <= '9')
                || character is '-' or '.';
            if (!allowed) { return false; }
        }

        string resolved = Path.GetFullPath(Path.Combine(_directory, fileName));
        return string.Equals(Path.GetDirectoryName(resolved), _directory, StringComparison.Ordinal);
    }

    private static bool ValidState(AuthorityState state) => Guid.TryParseExact(state.InstanceId, "N", out _) && state.Generation >= 0
        && state.Callers is not null && state.Hosts is not null && state.KeyStatuses is not null && state.Audit is not null
        && !state.Callers.Any(item => item is null)
        && !state.Hosts.Any(item => item is null)
        && !state.KeyStatuses.Any(item => item is null)
        && !state.Audit.Any(item => item is null)
        && state.Callers.Select(item => item.CallerId).Distinct(StringComparer.Ordinal).Count() == state.Callers.Length
        && state.Hosts.Select(item => item.InventoryAuthorityReference).Distinct(StringComparer.Ordinal).Count() == state.Hosts.Length
        && state.KeyStatuses.Select(item => (item.TenantId, item.Purpose, item.Version)).Distinct().Count() == state.KeyStatuses.Length
        && state.Audit.Select(item => item.OperationId).Distinct(StringComparer.Ordinal).Count() == state.Audit.Length;

    private static bool ValidReceipt(AuthorityReceipt? receipt, string instanceId)
        => receipt is not null
            && !string.IsNullOrWhiteSpace(receipt.OperationId)
            && !string.IsNullOrWhiteSpace(receipt.AdministratorId)
            && IsSha256Hex(receipt.PayloadSha256)
            && receipt.Kind is "PublishProfile" or "SetCaller" or "SetInventoryHost" or "SetKeyStatus"
            && ValidRevision(receipt.PreviousRevision, instanceId)
            && ValidRevision(receipt.Revision, instanceId)
            && receipt.Outcome is "Applied" or "RevisionConflict";

    private static bool ValidRevision(string? revision, string instanceId)
    {
        if (string.IsNullOrEmpty(revision)) { return false; }
        int separator = revision.IndexOf(':');
        if (separator != instanceId.Length || !revision.AsSpan(0, separator).SequenceEqual(instanceId.AsSpan())) { return false; }
        return long.TryParse(revision.AsSpan(separator + 1), NumberStyles.None, CultureInfo.InvariantCulture, out long generation) && generation >= 0;
    }

    private static bool IsSha256Hex(string? value)
    {
        if (value is null || value.Length != 64) { return false; }
        foreach (char character in value)
        {
            bool hex = (character >= '0' && character <= '9') || (character >= 'A' && character <= 'F');
            if (!hex) { return false; }
        }

        return true;
    }

    [LibraryImport("libc", EntryPoint = "open", StringMarshalling = StringMarshalling.Utf8)]
    private static partial int OpenDirectory(string path, int flags);
    [LibraryImport("libc", EntryPoint = "fsync")]
    private static partial int Fsync(int descriptor);
    [LibraryImport("libc", EntryPoint = "close")]
    private static partial int Close(int descriptor);

    /// <inheritdoc/>
    public void Dispose() => _gate.Dispose();
}

/// <summary>An original operation ID cannot be used by another administrator or with a different payload.</summary>
public sealed class AuthorityConflictException : Exception;
