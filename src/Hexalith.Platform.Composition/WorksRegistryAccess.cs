namespace Hexalith.Platform.Composition;

using Hexalith.Platform.Identity;
using Hexalith.EventStore.Contracts.Identity;
using Hexalith.Platform.Works.Runtime;

/// <summary>
/// Offline, single-writer rehearsal only. The file contains a random inert marker.
/// Neither a token parser nor a source of authenticated claims or gateway decisions.
/// </summary>
internal sealed class WorksRegistryAccess : IDisposable
{
    internal sealed record Enrollment(string Issuer, Guid RealmInstance, string Subject, string Tenant,
        long Revision, bool Approved, bool Ready, bool Revoked = false);

    internal sealed record Grant(Enrollment Enrollment, string Audience, string Client, string[] Surfaces,
        string[] Domains, string[] Permissions, DateTimeOffset NotBefore, DateTimeOffset Expires,
        Guid Login, int Rotation);

    internal sealed record Request(string Tenant, string Domain, string Action, bool Parentless = false,
        bool CorrespondingStatus = false, bool AuthorizedStream = false, string Origin = "ui", string? AggregateId = null);

    internal const string Refusal = "Registry access unavailable.";
    internal const string CleanupFailure = WorksRegistryCredentialFile.CleanupFailure;
    private const string Timeout = "Registry readiness or renewal timed out.";
    private static readonly string[] Domains = ["work", "work-tree"];
    private static readonly string[] Permissions = ["CreateWorkItem", "AssignWorkItem", "ClaimWorkItem", "RequestChild", "StreamRead"];
    private readonly HashSet<Guid> _logins = [];
    private readonly string _tenant;
    private readonly string _subject;
    private readonly WorksRegistryCredentialFile _file;
    private readonly Func<CancellationToken, Task<Enrollment>> _current;
    private readonly TimeSpan _timeout;
    private Grant? _active;

    internal static bool IsRegistryTenant(string? value) =>
        TenantCanonicalizer.TryCanonicalize(value, out string canonical) && canonical == value
        && canonical.StartsWith("sdk415-tree-", StringComparison.Ordinal);

    internal WorksRegistryAccess(string tenant, string subject, string path, string source, string evidence,
        Func<CancellationToken, Task<Enrollment>> current, TimeSpan? timeout = null)
    {
        _timeout = timeout ?? TimeSpan.FromSeconds(30);
        try
        {
            if (!OperatingSystem.IsLinux() || !IsRegistryTenant(tenant) || string.IsNullOrWhiteSpace(subject)
                || _timeout <= TimeSpan.Zero || _timeout > TimeSpan.FromSeconds(30))
                throw Denied();
            _file = new(path, [source], evidence);
            _tenant = tenant;
            _subject = subject;
            _current = current;
        }
        catch (Exception) { throw Denied(); }
    }

    /// <summary>Wait for this start's readiness, then perform a fresh login or one rotating renewal.</summary>
    internal Task RenewAsync(Func<Enrollment, CancellationToken, Task<Grant>> obtain, CancellationToken cancellation,
        Action? beforeReplace = null) =>
        GuardAsync(async token =>
        {
            Grant? previous = _active;
            _active = null;
            Enrollment current = await CurrentAsync(token).ConfigureAwait(false);
            Grant next = await obtain(current, token).WaitAsync(token).ConfigureAwait(false);
            Validate(next, current);
            if (next.Login == Guid.Empty || (next.Rotation == 0 ? !_logins.Add(next.Login)
                : previous is null || previous.Enrollment != current || previous.Login != next.Login
                    || next.Rotation != checked(previous.Rotation + 1)))
                throw Denied();

            byte[] marker = System.Text.Encoding.ASCII.GetBytes(Guid.NewGuid().ToString("N"));
            await _file.PublishAsync(marker, async ct => Validate(next, await CurrentAsync(ct).ConfigureAwait(false)),
                token, beforeReplace).ConfigureAwait(false);
            _active = next;
        }, cancellation);

    /// <summary>Check each submission, poll and individual page against a fresh observation.</summary>
    internal Task CheckAsync(Request request, CancellationToken cancellation) =>
        GuardAsync(async token =>
        {
            Grant grant = _active ?? throw Denied();
            Validate(grant, await CurrentAsync(token).ConfigureAwait(false));
            if (!ReferenceEquals(grant, _active)) throw Denied();
            _file.Verify();
            if (request.Tenant != _tenant || request.Origin != "ui" || !Domains.Contains(request.Domain)
                || !(request.Action switch
                {
                    "CreateWorkItem" => request.Domain == "work" && request.Parentless,
                    "AssignWorkItem" or "ClaimWorkItem" => request.Domain == "work",
                    "RequestChild" => request.Domain == WorksTrustedEffectPolicy.WorkTreeDomain
                        && request.AggregateId == WorksTrustedEffectPolicy.RegistryAggregateId,
                    "CommandStatus" => request.CorrespondingStatus,
                    "StreamRead" => request.AuthorizedStream,
                    _ => false,
                })) throw Denied();
        }, cancellation);

    private async Task<Enrollment> CurrentAsync(CancellationToken token)
    {
        Enrollment current = await _current(token).WaitAsync(token).ConfigureAwait(false);
        if (!current.Ready || !current.Approved || current.Revoked || current.Tenant != _tenant || current.Subject != _subject
            || current.RealmInstance == Guid.Empty || current.Revision <= 0
            || !Uri.TryCreate(current.Issuer, UriKind.Absolute, out Uri? issuer)
            || issuer.Scheme is not ("http" or "https") || !issuer.IsLoopback
            || current.Issuer != issuer.GetLeftPart(UriPartial.Authority) + "/realms/hexalith-local"
            || issuer.UserInfo.Length != 0) throw Denied();
        return current;
    }

    private static void Validate(Grant grant, Enrollment current)
    {
        DateTimeOffset now = DateTimeOffset.UtcNow;
        if (grant.Enrollment != current || grant.NotBefore > now || grant.Expires <= now
            || grant.Audience != PlatformRealmContract.GatewayUserAudience || grant.Client != PlatformRealmContract.RegistryUi
            || grant.Surfaces is not ["ui"] || !Exact(grant.Domains, Domains) || !Exact(grant.Permissions, Permissions))
            throw Denied();

        static bool Exact(string[] actual, string[] expected) => actual.Length == expected.Length
            && expected.All(item => actual.Contains(item, StringComparer.Ordinal));
    }

    private async Task GuardAsync(Func<CancellationToken, Task> action, CancellationToken cancellation)
    {
        using var deadline = CancellationTokenSource.CreateLinkedTokenSource(cancellation);
        deadline.CancelAfter(_timeout);
        try
        {
            deadline.Token.ThrowIfCancellationRequested();
            await action(deadline.Token).ConfigureAwait(false);
            deadline.Token.ThrowIfCancellationRequested();
        }
        catch (Exception)
        {
            _active = null;
            if (_file.CleanupFailed) throw new InvalidOperationException(CleanupFailure);
            cancellation.ThrowIfCancellationRequested();
            throw deadline.IsCancellationRequested ? new TimeoutException(Timeout) : Denied();
        }
    }

    private static InvalidOperationException Denied() => new(Refusal);

    public void Dispose()
    {
        _active = null;
        _logins.Clear();
        _file.Dispose();
    }
}
