namespace Hexalith.Platform.Identity;

/// <summary>Protected operator inventory key. Never derive this from a browser or request.</summary>
public readonly record struct WorksRegistryResource(Guid RunId, Guid EnrollmentId, Guid RealmInstance);

/// <summary>Independent operator observations for an exact inventory entry. Unknown results must be false.</summary>
public sealed record WorksRegistryRemoval(WorksRegistryResource Resource,
    bool SessionsRevoked, bool GrantsRemoved, bool ClientRemoved, bool SubjectRemoved, bool RealmRemoved,
    bool CredentialsRemoved, bool FilesRemoved, bool ProcessesStopped, bool IsolatedResourcesRemoved);

/// <summary>
/// Bounded cleanup for a single registered start. Operator commands must be idempotent and fenced by
/// all three IDs. Keep this capability outside the gateway and independent of the access expiry.
/// </summary>
public sealed class WorksRegistryCleanup
{
    private readonly WorksRegistryResource _resource;
    private readonly Func<WorksRegistryResource, bool, CancellationToken, Task> _remove;
    private readonly Func<WorksRegistryResource, CancellationToken, Task<WorksRegistryRemoval?>> _observe;
    internal bool RevocationOnly { get; init; }
    private readonly SemaphoreSlim _gate = new(1, 1);
    // Flow the same absolute budget to private transports, including nested callbacks.
    private static readonly AsyncLocal<long?> Deadline = new();
    internal static long WireDeadline => Deadline.Value ?? long.MaxValue;
    private static long Now => DateTimeOffset.UtcNow.ToUnixTimeMilliseconds();

    /// <summary>
    /// Supply an authenticated operator command (true for full removal) and an independent read of
    /// verified inventory state. The latter must remain available after the realm has been removed.
    /// </summary>
    public WorksRegistryCleanup(WorksRegistryResource resource,
        Func<WorksRegistryResource, bool, CancellationToken, Task> remove,
        Func<WorksRegistryResource, CancellationToken, Task<WorksRegistryRemoval?>> observe)
    {
        if (resource.RunId == Guid.Empty || resource.EnrollmentId == Guid.Empty || resource.RealmInstance == Guid.Empty)
            throw WorksRegistryEnrollment.Denied();
        _resource = resource;
        _remove = remove ?? throw WorksRegistryEnrollment.Denied();
        _observe = observe ?? throw WorksRegistryEnrollment.Denied();
    }

    /// <summary>Callback for the confidential server. Verify revocation before retiring the old realm.</summary>
    public Task<bool> RevokeAndVerifyAsync(Guid enrollment, Guid realm, CancellationToken cancellation) =>
        enrollment == _resource.EnrollmentId && realm == _resource.RealmInstance
            ? VerifyAsync(false, cancellation) : Task.FromResult(false);

    /// <summary>For the independent operator on exit, interruption or expiry, after quiescing the writer.</summary>
    public Task<bool> RemoveAndVerifyAsync(CancellationToken cancellation) =>
        RevocationOnly ? Task.FromResult(false) : VerifyAsync(true, cancellation);

    private async Task<bool> VerifyAsync(bool full, CancellationToken cancellation)
    {
        bool Complete(WorksRegistryRemoval? result) =>
            result is { SessionsRevoked: true, GrantsRemoved: true } && result.Resource == _resource
            && (!full || result is { ClientRemoved: true, SubjectRemoved: true, RealmRemoved: true,
                CredentialsRemoved: true, FilesRemoved: true, ProcessesStopped: true, IsolatedResourcesRemoved: true });

        long end = Math.Min(Now + 30000, WireDeadline);
        Deadline.Value = end;
        using var limit = CancellationTokenSource.CreateLinkedTokenSource(cancellation);
        limit.CancelAfter(TimeSpan.FromMilliseconds(Math.Max(0, end - Now)));
        var token = limit.Token;

        async Task<WorksRegistryRemoval?> ObserveAsync()
        {
            for (int attempt = 0; ; attempt++)
            {
                token.ThrowIfCancellationRequested();
                if (Now >= end) return null;
                try { return await _observe(_resource, token).WaitAsync(token).ConfigureAwait(false); }
                catch (Exception) when (attempt < 6 && !token.IsCancellationRequested)
                {
                    // A lost command reply can leave the journal busy. Only retry
                    // a failed read, never a command or a mismatched receipt.
                    await Task.Delay(TimeSpan.FromMilliseconds(200 << attempt), token).ConfigureAwait(false);
                }
            }
        }

        try
        {
            await _gate.WaitAsync(token).ConfigureAwait(false);
            try
            {
                var state = await ObserveAsync().ConfigureAwait(false);
                if (state is null || state.Resource != _resource) return false;
                if (Complete(state)) return Now < end && !token.IsCancellationRequested;
                token.ThrowIfCancellationRequested();
                // Reserve part of the one deadline for readback. The command can
                // have completed even if its acknowledgement never arrived.
                using var command = CancellationTokenSource.CreateLinkedTokenSource(token);
                long remaining = end - Now;
                if (remaining < 2) return false;
                Deadline.Value = Now + remaining / 2;
                command.CancelAfter(TimeSpan.FromMilliseconds(remaining / 2));
                try { await _remove(_resource, full, command.Token).WaitAsync(command.Token).ConfigureAwait(false); }
                catch (Exception) { token.ThrowIfCancellationRequested(); }
                finally { Deadline.Value = end; }
                return Complete(await ObserveAsync().ConfigureAwait(false))
                    && Now < end && !token.IsCancellationRequested;
            }
            finally { _gate.Release(); }
        }
        catch (Exception)
        {
            cancellation.ThrowIfCancellationRequested();
            return false;
        }
    }
}
