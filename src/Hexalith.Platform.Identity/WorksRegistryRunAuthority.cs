namespace Hexalith.Platform.Identity;

using System.Security.Cryptography;
using Microsoft.IdentityModel.Tokens;
using static WorksRegistryEnrollment;

/// <summary>
/// Effective intersection of the protected Identity, operator and execution decisions.
/// The operator verifies the roles, signatures, source, grant matrix and run scope before returning it.
/// </summary>
public sealed record WorksRegistryRun(
    Guid RunId, Guid IdentityDecision, Guid OperatorDecision, Guid ExecutionRelease,
    DateTimeOffset ValidFrom, DateTimeOffset ExpiresAt, TimeSpan MaximumAccessLifetime,
    string Subject, string Tenant, string Issuer, string RedirectUri, string GatewayOrigin)
{
    /// <inheritdoc/>
    public override string ToString() => nameof(WorksRegistryRun);
}

/// <summary>Protected start-specific selections. SigningKey is the base64 public SubjectPublicKeyInfo.</summary>
public sealed record WorksRegistryStart(
    WorksRegistryRun Run, int Number, Guid EnrollmentId, Guid RealmInstance, string SigningKey,
    string TaskId, string ParentId, string ChildId)
{
    /// <inheritdoc/>
    public override string ToString() => nameof(WorksRegistryStart);
}

/// <summary>Fresh protected observations. Grant collections include inherited and indirect grants.</summary>
public sealed record WorksRegistryObservation(WorksRegistryStart Selection,
    bool IdentityApproved, bool OperatorApproved, bool ExecutionReleased, bool RealmReady,
    bool OrdinarySubject, bool EnrollmentActive, string ClientId, string[] Surfaces, string[] Audiences,
    string[] Tenants, string[] Domains, string[] Permissions, string? ActiveDirectSession)
{
    internal bool Confirms(WorksRegistryStart expected, string? session) =>
        Selection == expected && IdentityApproved && OperatorApproved && ExecutionReleased
        && RealmReady && OrdinarySubject && EnrollmentActive && ClientId == WorksRegistryEnrollment.Client
        && Surfaces is ["ui"] && Audiences is ["hexalith-eventstore"]
        && Tenants is [var tenant] && tenant == expected.Run.Tenant
        && Domains is { Length: 2 } && Domains.ToHashSet(StringComparer.Ordinal).SetEquals(["work", "work-tree"])
        && Permissions is { Length: 5 } && Permissions.ToHashSet(StringComparer.Ordinal).SetEquals(
            ["CreateWorkItem", "AssignWorkItem", "ClaimWorkItem", "RequestChild", "StreamRead"])
        && (session is null || ActiveDirectSession == session);

    /// <inheritdoc/>
    public override string ToString() => nameof(WorksRegistryObservation);
}

/// <summary>
/// Recheck the protected decisions and realm on each read. Return null if any observation is missing.
/// Only report an active direct session verified for this realm, ordinary subject and client.
/// </summary>
public delegate Task<WorksRegistryObservation?> ReadRegistryStart(
    Guid enrollment, Guid realm, string? sessionId, CancellationToken cancellation);

/// <summary>One immutable run selection. Only the confidential instance may publish a session.</summary>
public sealed class WorksRegistryRunAuthority : IWorksRegistryAuthority
{
    private readonly ReadRegistryStart? _inspect;
    private readonly Func<Guid, Guid, string?, CancellationToken, Task<WorksRegistryStart?>>? _query;
    /// <summary>True only for a read-only gateway connection.</summary>
    public bool IsGateway => _query is not null;
    internal sealed class Publication(string id, string session, Func<CancellationToken, Task<bool>> check)
    {
        internal CancellationTokenSource Withdrawn { get; } = new();
        internal string Id => id;
        internal string Session => session;
        internal Task<bool> CheckAsync(CancellationToken cancellation) => check(cancellation);
    }

    private Publication? _published;
    private int _claimed;
    private readonly CancellationTokenSource _retired = new();
    internal WorksRegistryStart Selection { get; }

    private WorksRegistryRunAuthority(WorksRegistryStart start, ReadRegistryStart? inspect,
        Func<Guid, Guid, string?, CancellationToken, Task<WorksRegistryStart?>>? query)
    {
        Selection = start;
        _inspect = inspect;
        _query = query;
        var run = start.Run;
        Guid[] ids = [run.RunId, run.IdentityDecision, run.OperatorDecision, run.ExecutionRelease,
            start.EnrollmentId, start.RealmInstance];
        string[] work = [start.TaskId, start.ParentId, start.ChildId];
        if (start.Number is not (1 or 2) || ids.Contains(Guid.Empty) || ids.Distinct().Count() != ids.Length
            || !InWindow || run.ExpiresAt - run.ValidFrom > TimeSpan.FromHours(1)
            || run.MaximumAccessLifetime > TimeSpan.FromMinutes(5)
            || work.Distinct(StringComparer.Ordinal).Count() != work.Length
            || work.Any(id => string.IsNullOrWhiteSpace(id) || id.Any(c => !char.IsAsciiLetterOrDigit(c) && c != '-'))
            || !Uri.TryCreate(run.GatewayOrigin, UriKind.Absolute, out var gateway)
            || gateway.Scheme != Uri.UriSchemeHttps || gateway.HostNameType != UriHostNameType.Dns
            || gateway.IsLoopback || gateway.UserInfo.Length != 0
            || gateway.Port == 0 || run.GatewayOrigin != gateway.GetLeftPart(UriPartial.Authority) + "/"
            || gateway.Host == new Uri(WorksRegistryRedirect.Require(run.RedirectUri)).Host)
            throw Denied();
        GatewayOrigin = gateway;
        Streams = Array.AsReadOnly(new[] { ("work", start.TaskId), ("work", start.ParentId),
            ("work", start.ChildId), ("work-tree", "registry") });
        _ = FromAuthority(this);
    }

    /// <summary>Install only in the confidential process, with a protected operator reader.</summary>
    public static WorksRegistryRunAuthority ForServer(WorksRegistryStart start, ReadRegistryStart inspect) =>
        Create(start, inspect ?? throw Denied(), null);

    /// <summary>Install on the gateway with an authenticated, read-only call to the confidential instance.</summary>
    public static WorksRegistryRunAuthority ForGateway(WorksRegistryStart start,
        Func<Guid, Guid, string?, CancellationToken, Task<WorksRegistryStart?>> query) =>
        Create(start, null, query ?? throw Denied());

    private static WorksRegistryRunAuthority Create(WorksRegistryStart start, ReadRegistryStart? inspect,
        Func<Guid, Guid, string?, CancellationToken, Task<WorksRegistryStart?>>? query)
    {
        try { return new(start, inspect, query); }
        catch (Exception) { throw Denied(); }
    }

    /// <inheritdoc/>
    public Guid EnrollmentId => Selection.EnrollmentId;
    /// <inheritdoc/>
    public Guid RealmInstance => Selection.RealmInstance;
    /// <inheritdoc/>
    public string Subject => Selection.Run.Subject;
    /// <inheritdoc/>
    public string Tenant => Selection.Run.Tenant;
    /// <inheritdoc/>
    public string Issuer => Selection.Run.Issuer;
    /// <inheritdoc/>
    public string RedirectUri => Selection.Run.RedirectUri;
    /// <inheritdoc/>
    public Uri GatewayOrigin { get; }
    /// <inheritdoc/>
    public DateTimeOffset ExpiresAt => Selection.Run.ExpiresAt;
    /// <inheritdoc/>
    public TimeSpan MaximumAccessLifetime => Selection.Run.MaximumAccessLifetime;
    /// <inheritdoc/>
    public IReadOnlyCollection<(string Domain, string Aggregate)> Streams { get; }
    /// <inheritdoc/>
    public SecurityKey VerificationKey
    {
        get
        {
            using var rsa = RSA.Create();
            byte[] key = Convert.FromBase64String(Selection.SigningKey);
            rsa.ImportSubjectPublicKeyInfo(key, out int read);
            if (read != key.Length || rsa.KeySize < 2048
                || Convert.ToBase64String(rsa.ExportSubjectPublicKeyInfo()) != Selection.SigningKey) throw Denied();
            return new RsaSecurityKey(rsa.ExportParameters(false));
        }
    }

    private bool InWindow => !_retired.IsCancellationRequested
        && Selection.Run.ValidFrom <= DateTimeOffset.UtcNow && DateTimeOffset.UtcNow < ExpiresAt;

    internal void RequireStart(WorksRegistryRunAuthority? previous)
    {
        if (_inspect is null || !InWindow || (previous is null ? Selection.Number != 1
            : previous.Selection.Number != 1 || Selection.Number != 2 || previous.Selection.Run != Selection.Run
            || previous.RealmInstance == RealmInstance || previous.EnrollmentId == EnrollmentId
            || previous.Selection.SigningKey == Selection.SigningKey
            || previous.Streams.Intersect(Streams).Any(address => address.Domain == "work"))
            || Volatile.Read(ref _claimed) != 0) throw Denied();
    }

    internal void Claim(WorksRegistryRunAuthority? previous)
    {
        RequireStart(previous);
        if (Interlocked.Exchange(ref _claimed, 1) != 0) throw Denied();
    }

    internal Publication? Detach()
    {
        var active = Interlocked.Exchange(ref _published, null);
        active?.Withdrawn.Cancel();
        return active;
    }

    // Only the exact publication may outlive validation until the last byte is written.
    internal CancellationToken DecisionLifetime(string? tokenId)
    {
        if (!InWindow) throw Denied();
        if (tokenId is null) return _retired.Token;
        var active = Volatile.Read(ref _published);
        return active?.Id == tokenId ? active.Withdrawn.Token : throw Denied();
    }

    internal async Task<bool> ValidatePublicationAsync(Publication active, CancellationToken token, bool detached)
    {
        bool Current() => InWindow && !token.IsCancellationRequested
            && ReferenceEquals(detached ? null : active, Volatile.Read(ref _published));
        return Current() && await InspectAsync(active.Session, token).ConfigureAwait(false)
            && Current() && await active.CheckAsync(token).WaitAsync(token).ConfigureAwait(false)
            && Current() && await InspectAsync(active.Session, token).ConfigureAwait(false) && Current();
    }

    internal void Retire()
    {
        _retired.Cancel();
        Detach();
    }

    internal void Publish(string id, string session, Func<CancellationToken, Task<bool>> check)
    {
        if (!InWindow || _inspect is null || Volatile.Read(ref _claimed) == 0
            || Interlocked.CompareExchange(ref _published, new Publication(id, session, check), null) is not null)
            throw Denied();
    }

    internal async Task<bool> InspectAsync(string? session, CancellationToken cancellation)
    {
        if (!InWindow || _inspect is null || cancellation.IsCancellationRequested) return false;
        var observed = await _inspect(EnrollmentId, RealmInstance, session, cancellation)
            .WaitAsync(cancellation).ConfigureAwait(false);
        return observed?.Confirms(Selection, session) == true && InWindow && !cancellation.IsCancellationRequested;
    }

    /// <summary>Only expose over an authenticated private channel to the selected gateway.</summary>
    public async Task<WorksRegistryStart?> ReadForGatewayAsync(Guid enrollment, Guid realm, string? tokenId,
        CancellationToken cancellation) =>
        _inspect is not null && await IsCurrentAsync(enrollment, realm, tokenId, cancellation).ConfigureAwait(false)
            && InWindow && !cancellation.IsCancellationRequested
            && (tokenId is null || Volatile.Read(ref _published)?.Id == tokenId) ? Selection : null;

    /// <inheritdoc/>
    public async Task<bool> IsCurrentAsync(Guid enrollmentId, Guid realmInstance, string? tokenId, CancellationToken cancellation)
    {
        if (enrollmentId != EnrollmentId || realmInstance != RealmInstance || !InWindow
            || tokenId is not null && string.IsNullOrWhiteSpace(tokenId)) return false;
        using var limit = CancellationTokenSource.CreateLinkedTokenSource(cancellation);
        limit.CancelAfter(TimeSpan.FromSeconds(30));
        var token = limit.Token;
        try
        {
            token.ThrowIfCancellationRequested();
            if (_query is not null)
                return await _query(enrollmentId, realmInstance, tokenId, token).WaitAsync(token).ConfigureAwait(false) == Selection
                    && InWindow && !token.IsCancellationRequested;
            if (tokenId is null) return await InspectAsync(null, token).ConfigureAwait(false);
            var active = Volatile.Read(ref _published);
            return active is not null && tokenId == active.Id
                && await ValidatePublicationAsync(active, token, detached: false).ConfigureAwait(false);
        }
        catch (Exception)
        {
            cancellation.ThrowIfCancellationRequested();
            return false;
        }
    }
}
