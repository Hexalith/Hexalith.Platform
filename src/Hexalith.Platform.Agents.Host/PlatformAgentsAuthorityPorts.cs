namespace Hexalith.Platform.Agents.Host;

using Hexalith.Agents.Contracts.Agent;
using Hexalith.Agents.Contracts.AgentInteraction.Queries;
using Hexalith.Agents.Server.Ports;

/// <summary>Backend seam supplying authoritative exact-source Tenants stream evidence to Platform.</summary>
public interface IPlatformTenantAuthorityBackend
{
    /// <summary>Reads current authoritative stream events from Tenants for <paramref name="tenantId"/> or global administrators.</summary>
    Task<TenantAuthorityEvidence?> ReadCurrentAsync(string tenantId, bool globalAdministrators, CancellationToken cancellationToken);
}

/// <summary>Backend seam supplying authoritative current human Party binding evidence from Parties/Identity.</summary>
public interface IPlatformHumanActorBackend
{
    /// <summary>Resolves current subject-to-actor-to-Party correspondence for the exact tenant.</summary>
    Task<CurrentHumanActorEvidence?> ReadCurrentAsync(string tenantId, string subject, CancellationToken cancellationToken);
}

/// <summary>Backend seam supplying current approver candidate observations across Parties, Tenants, and Conversations.</summary>
public interface IPlatformApproverEvidenceBackend
{
    /// <summary>Reads current approver candidates for the requested tenant, policy source, and optional Conversation.</summary>
    Task<IReadOnlyList<CurrentApproverEvidence>> ReadCandidatesAsync(
        string tenantId,
        ApproverPolicySource source,
        string? sourceConversationId,
        CancellationToken cancellationToken);

    /// <summary>Reconfirms every candidate against current source heads and active bindings.</summary>
    Task<bool> ConfirmCurrentAsync(
        string tenantId,
        IReadOnlyList<CurrentApproverEvidence> candidates,
        CancellationToken cancellationToken);
}

/// <summary>Backend seam resolving governed FR-24/33 audit read evidence beyond tenant operations.</summary>
public interface IPlatformAuditAuthorizationBackend
{
    /// <summary>Resolves an exact current audit grant for the target read, or null when unauthorized or unavailable.</summary>
    Task<AgentInteractionAuditGrant?> AuthorizeReadAsync(AgentAuditReadTarget target, CancellationToken cancellationToken);
}

/// <summary>Default fail-closed tenant authority backend used when no live Tenants stream backend is installed.</summary>
public sealed class UnavailablePlatformTenantAuthorityBackend : IPlatformTenantAuthorityBackend
{
    /// <inheritdoc />
    public Task<TenantAuthorityEvidence?> ReadCurrentAsync(string tenantId, bool globalAdministrators, CancellationToken cancellationToken)
        => Task.FromResult<TenantAuthorityEvidence?>(null);
}

/// <summary>Default fail-closed human actor backend used when no live Parties identity backend is installed.</summary>
public sealed class UnavailablePlatformHumanActorBackend : IPlatformHumanActorBackend
{
    /// <inheritdoc />
    public Task<CurrentHumanActorEvidence?> ReadCurrentAsync(string tenantId, string subject, CancellationToken cancellationToken)
        => Task.FromResult<CurrentHumanActorEvidence?>(null);
}

/// <summary>Default fail-closed approver evidence backend used when live Parties/Conversations backends are unavailable.</summary>
public sealed class UnavailablePlatformApproverEvidenceBackend : IPlatformApproverEvidenceBackend
{
    /// <inheritdoc />
    public Task<IReadOnlyList<CurrentApproverEvidence>> ReadCandidatesAsync(
        string tenantId,
        ApproverPolicySource source,
        string? sourceConversationId,
        CancellationToken cancellationToken)
        => Task.FromResult<IReadOnlyList<CurrentApproverEvidence>>([]);

    /// <inheritdoc />
    public Task<bool> ConfirmCurrentAsync(
        string tenantId,
        IReadOnlyList<CurrentApproverEvidence> candidates,
        CancellationToken cancellationToken)
        => Task.FromResult(false);
}

/// <summary>Default fail-closed audit authorization backend.</summary>
public sealed class UnavailablePlatformAuditAuthorizationBackend : IPlatformAuditAuthorizationBackend
{
    /// <inheritdoc />
    public Task<AgentInteractionAuditGrant?> AuthorizeReadAsync(AgentAuditReadTarget target, CancellationToken cancellationToken)
        => Task.FromResult<AgentInteractionAuditGrant?>(null);
}

/// <summary>
/// Platform-owned <see cref="ICurrentTenantAuthoritySource"/> enforcing exact <c>system</c> namespace,
/// contiguous sequence positions, and UTC freshness bounds before returning Tenants authority evidence.
/// </summary>
public sealed class PlatformCurrentTenantAuthoritySource(
    IPlatformTenantAuthorityBackend backend,
    IAgentDependencyAvailability availability,
    TimeProvider clock) : ICurrentTenantAuthoritySource
{
    private readonly IPlatformTenantAuthorityBackend _backend = backend ?? throw new ArgumentNullException(nameof(backend));
    private readonly IAgentDependencyAvailability _availability = availability ?? throw new ArgumentNullException(nameof(availability));
    private readonly TimeProvider _clock = clock ?? throw new ArgumentNullException(nameof(clock));

    /// <inheritdoc />
    public async Task<TenantAuthorityEvidence?> ReadAsync(string tenantId, bool globalAdministrators, CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        if (string.IsNullOrWhiteSpace(tenantId) || _availability.Check("EXT-HOST-1") is not null)
        {
            return null;
        }

        DateTimeOffset started = _clock.GetUtcNow();
        TenantAuthorityEvidence? evidence;
        try
        {
            evidence = await _backend.ReadCurrentAsync(tenantId, globalAdministrators, cancellationToken).ConfigureAwait(false);
        }
        catch (Exception ex) when (ex is not OperationCanceledException)
        {
            cancellationToken.ThrowIfCancellationRequested();
            return null;
        }

        DateTimeOffset now = _clock.GetUtcNow();
        if (!IsValidEvidence(evidence, tenantId, globalAdministrators, started, now))
        {
            return null;
        }

        return evidence;
    }

    internal static bool IsValidEvidence(
        TenantAuthorityEvidence? evidence,
        string tenantId,
        bool globalAdministrators,
        DateTimeOffset started,
        DateTimeOffset now)
    {
        string expectedDomain = globalAdministrators ? "global-administrators" : "tenants";
        string expectedAggregate = globalAdministrators ? "global-administrators" : tenantId;
        if (evidence is null
            || !string.Equals(evidence.TenantId, tenantId, StringComparison.Ordinal)
            || !string.Equals(evidence.Domain, expectedDomain, StringComparison.Ordinal)
            || !string.Equals(evidence.SourceTenantId, "system", StringComparison.Ordinal)
            || !string.Equals(evidence.SourceAggregateId, expectedAggregate, StringComparison.Ordinal)
            || evidence.SourceHead <= 0
            || evidence.Events is null
            || evidence.Events.Count != evidence.SourceHead
            || evidence.ObservedAt == default
            || evidence.ObservedAt.Offset != TimeSpan.Zero
            || evidence.ValidUntil.Offset != TimeSpan.Zero
            || now < started
            || evidence.ObservedAt < started
            || evidence.ObservedAt > now
            || evidence.ValidUntil <= now)
        {
            return false;
        }

        long expectedSequence = 0;
        foreach (TenantAuthorityEvent item in evidence.Events)
        {
            if (item is null || item.Sequence != ++expectedSequence)
            {
                return false;
            }
        }

        return expectedSequence == evidence.SourceHead;
    }
}

/// <summary>
/// Platform-owned <see cref="ICurrentHumanActorSource"/> enforcing exact tenant/subject/actor/Party correspondence
/// and UTC freshness bounds before returning current human actor evidence.
/// </summary>
public sealed class PlatformCurrentHumanActorSource(
    IPlatformHumanActorBackend backend,
    IAgentDependencyAvailability availability,
    TimeProvider clock) : ICurrentHumanActorSource
{
    private readonly IPlatformHumanActorBackend _backend = backend ?? throw new ArgumentNullException(nameof(backend));
    private readonly IAgentDependencyAvailability _availability = availability ?? throw new ArgumentNullException(nameof(availability));
    private readonly TimeProvider _clock = clock ?? throw new ArgumentNullException(nameof(clock));

    /// <inheritdoc />
    public async Task<CurrentHumanActorEvidence?> ReadAsync(string tenantId, string subject, CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        if (string.IsNullOrWhiteSpace(tenantId)
            || string.IsNullOrWhiteSpace(subject)
            || (_availability.Check("EXT-HOST-1") ?? _availability.Check("EXT-PARTIES-1")) is not null)
        {
            return null;
        }

        DateTimeOffset started = _clock.GetUtcNow();
        CurrentHumanActorEvidence? evidence;
        try
        {
            evidence = await _backend.ReadCurrentAsync(tenantId, subject, cancellationToken).ConfigureAwait(false);
        }
        catch (Exception ex) when (ex is not OperationCanceledException)
        {
            cancellationToken.ThrowIfCancellationRequested();
            return null;
        }

        DateTimeOffset now = _clock.GetUtcNow();
        if (evidence is null
            || !string.Equals(evidence.TenantId, tenantId, StringComparison.Ordinal)
            || !string.Equals(evidence.Subject, subject, StringComparison.Ordinal)
            || string.IsNullOrWhiteSpace(evidence.ActorId)
            || string.IsNullOrWhiteSpace(evidence.PartyId)
            || evidence.BindingVersion <= 0
            || evidence.SourcePosition <= 0
            || evidence.ObservedAt == default
            || evidence.ObservedAt.Offset != TimeSpan.Zero
            || evidence.ValidUntil.Offset != TimeSpan.Zero
            || now < started
            || evidence.ObservedAt < started
            || evidence.ObservedAt > now
            || evidence.ValidUntil <= now)
        {
            return null;
        }

        return evidence;
    }
}

/// <summary>
/// Platform-owned <see cref="ICurrentApproverEvidenceSource"/> filtering stale/cross-tenant observations and
/// requiring explicit fresh backend confirmation in <see cref="ConfirmAsync"/>.
/// </summary>
public sealed class PlatformCurrentApproverEvidenceSource(
    IPlatformApproverEvidenceBackend backend,
    IAgentDependencyAvailability availability,
    TimeProvider clock) : ICurrentApproverEvidenceSource
{
    private readonly IPlatformApproverEvidenceBackend _backend = backend ?? throw new ArgumentNullException(nameof(backend));
    private readonly IAgentDependencyAvailability _availability = availability ?? throw new ArgumentNullException(nameof(availability));
    private readonly TimeProvider _clock = clock ?? throw new ArgumentNullException(nameof(clock));

    /// <inheritdoc />
    public async Task<IReadOnlyList<CurrentApproverEvidence>> ReadAsync(
        string tenantId,
        ApproverPolicySource source,
        string? sourceConversationId,
        CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        if (string.IsNullOrWhiteSpace(tenantId)
            || source is null
            || source.Kind is ApproverPolicySourceKind.Unknown or ApproverPolicySourceKind.Caller
            || (_availability.Check("EXT-HOST-1") ?? _availability.Check("EXT-PARTIES-1")) is not null)
        {
            return [];
        }

        if (source.Kind == ApproverPolicySourceKind.ConversationOwner && _availability.Check("EXT-CONV-AI-1") is not null)
        {
            return [];
        }

        DateTimeOffset started = _clock.GetUtcNow();
        IReadOnlyList<CurrentApproverEvidence> raw;
        try
        {
            raw = await _backend.ReadCandidatesAsync(tenantId, source, sourceConversationId, cancellationToken).ConfigureAwait(false);
        }
        catch (Exception ex) when (ex is not OperationCanceledException)
        {
            cancellationToken.ThrowIfCancellationRequested();
            return [];
        }

        DateTimeOffset now = _clock.GetUtcNow();
        if (raw is null || raw.Count == 0 || now < started)
        {
            return [];
        }

        List<CurrentApproverEvidence> verified = new(raw.Count);
        foreach (CurrentApproverEvidence candidate in raw)
        {
            if (!IsValidCandidate(candidate, tenantId, source, sourceConversationId, started, now))
            {
                return [];
            }

            verified.Add(candidate);
        }

        return verified;
    }

    /// <inheritdoc />
    public async Task<bool> ConfirmAsync(
        string tenantId,
        IReadOnlyList<CurrentApproverEvidence> candidates,
        CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        if (string.IsNullOrWhiteSpace(tenantId)
            || candidates is null
            || candidates.Count == 0
            || (_availability.Check("EXT-HOST-1") ?? _availability.Check("EXT-PARTIES-1")) is not null)
        {
            return false;
        }

        DateTimeOffset now = _clock.GetUtcNow();
        foreach (CurrentApproverEvidence candidate in candidates)
        {
            if (candidate is null
                || candidate.Source is null
                || candidate.Source.Kind is ApproverPolicySourceKind.Unknown or ApproverPolicySourceKind.Caller
                || candidate.Actor is null
                || !string.Equals(candidate.Actor.TenantId, tenantId, StringComparison.Ordinal)
                || string.IsNullOrWhiteSpace(candidate.Actor.Subject)
                || string.IsNullOrWhiteSpace(candidate.Actor.ActorId)
                || string.IsNullOrWhiteSpace(candidate.Actor.PartyId)
                || candidate.Actor.BindingVersion <= 0
                || candidate.Actor.SourcePosition <= 0
                || candidate.Actor.ObservedAt == default
                || candidate.Actor.ObservedAt.Offset != TimeSpan.Zero
                || candidate.Actor.ObservedAt > now
                || candidate.Actor.ValidUntil.Offset != TimeSpan.Zero
                || candidate.Actor.ValidUntil <= now)
            {
                return false;
            }

            if (candidate.Source.Kind == ApproverPolicySourceKind.ConversationOwner
                && _availability.Check("EXT-CONV-AI-1") is not null)
            {
                return false;
            }
        }

        try
        {
            return await _backend.ConfirmCurrentAsync(tenantId, candidates, cancellationToken).ConfigureAwait(false);
        }
        catch (Exception ex) when (ex is not OperationCanceledException)
        {
            cancellationToken.ThrowIfCancellationRequested();
            return false;
        }
    }

    private static bool IsValidCandidate(
        CurrentApproverEvidence? candidate,
        string tenantId,
        ApproverPolicySource source,
        string? sourceConversationId,
        DateTimeOffset started,
        DateTimeOffset now)
    {
        if (candidate is null
            || candidate.Source != source
            || candidate.Actor is null
            || !string.Equals(candidate.Actor.TenantId, tenantId, StringComparison.Ordinal)
            || string.IsNullOrWhiteSpace(candidate.Actor.Subject)
            || string.IsNullOrWhiteSpace(candidate.Actor.ActorId)
            || string.IsNullOrWhiteSpace(candidate.Actor.PartyId)
            || candidate.Actor.BindingVersion <= 0
            || candidate.Actor.SourcePosition <= 0
            || candidate.Actor.ObservedAt == default
            || candidate.Actor.ObservedAt.Offset != TimeSpan.Zero
            || candidate.Actor.ValidUntil.Offset != TimeSpan.Zero
            || candidate.Actor.ObservedAt < started
            || candidate.Actor.ObservedAt > now
            || candidate.Actor.ValidUntil <= now)
        {
            return false;
        }

        return string.IsNullOrWhiteSpace(sourceConversationId)
            || string.Equals(candidate.SourceConversationId, sourceConversationId, StringComparison.Ordinal);
    }
}

/// <summary>
/// Platform-owned <see cref="IAgentInteractionAuditAuthority"/> enforcing FR-24/33 current operation-specific
/// authority bound to the earliest exclusive deadline of verified actor and tenant/audit checks.
/// </summary>
public sealed class PlatformAgentInteractionAuditAuthority(
    ICurrentTenantAuthoritySource tenantSource,
    ICurrentHumanActorSource actorSource,
    IPlatformAuditAuthorizationBackend auditBackend,
    IAgentDependencyAvailability availability,
    TimeProvider clock) : IAgentInteractionAuditAuthority
{
    private readonly ICurrentTenantAuthoritySource _tenantSource = tenantSource ?? throw new ArgumentNullException(nameof(tenantSource));
    private readonly ICurrentHumanActorSource _actorSource = actorSource ?? throw new ArgumentNullException(nameof(actorSource));
    private readonly IPlatformAuditAuthorizationBackend _auditBackend = auditBackend ?? throw new ArgumentNullException(nameof(auditBackend));
    private readonly IAgentDependencyAvailability _availability = availability ?? throw new ArgumentNullException(nameof(availability));
    private readonly TimeProvider _clock = clock ?? throw new ArgumentNullException(nameof(clock));

    /// <inheritdoc />
    public async Task<AgentInteractionAuditGrant?> AuthorizeAsync(AgentAuditReadTarget target, CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        if (target is null
            || string.IsNullOrWhiteSpace(target.TenantId)
            || string.IsNullOrWhiteSpace(target.Subject)
            || string.IsNullOrWhiteSpace(target.InteractionId)
            || string.IsNullOrWhiteSpace(target.QueryType)
            || (_availability.Check("EXT-HOST-1") ?? _availability.Check("EXT-PARTIES-1")) is not null)
        {
            return null;
        }

        // First consult explicit backend authorization (handles Caller, Participant, EligibleApprover, ComplianceInspector).
        AgentInteractionAuditGrant? backendGrant;
        try
        {
            backendGrant = await _auditBackend.AuthorizeReadAsync(target, cancellationToken).ConfigureAwait(false);
        }
        catch (Exception ex) when (ex is not OperationCanceledException)
        {
            cancellationToken.ThrowIfCancellationRequested();
            return null;
        }

        if (backendGrant is not null)
        {
            return backendGrant.Target == target
                && backendGrant.Audience != AgentAuditAudience.Unknown
                && backendGrant.Validity?.IsCurrent == true
                ? backendGrant
                : null;
        }

        // Operational queries can also be authorized directly via current TenantOperations roles.
        if (target.QueryType is not (GetAgentInteractionStatusQuery.QueryType
            or GetAgentInteractionGateEvidenceQuery.QueryType
            or GetAgentGenerationEvidenceQuery.QueryType
            or GetAgentAuditAvailabilityQuery.QueryType))
        {
            return null;
        }

        CurrentHumanActorEvidence? actor = await _actorSource.ReadAsync(target.TenantId, target.Subject, cancellationToken).ConfigureAwait(false);
        if (actor is null)
        {
            return null;
        }

        TenantAuthorityEvidence? tenant = await _tenantSource.ReadAsync(target.TenantId, globalAdministrators: false, cancellationToken).ConfigureAwait(false);
        if (tenant is null)
        {
            return null;
        }

        bool active = false;
        HashSet<string> activeOpsRoles = new(StringComparer.Ordinal);
        foreach (TenantAuthorityEvent item in tenant.Events)
        {
            if (item.Role is not ("TenantActive"
                or "TenantAdmin"
                or "GlobalAdmin"
                or "Agents.Administrator"
                or "Agents.PlatformOperator"
                or "Agents.Approver"
                or "Agents.Operator"
                or "Agents.AuditOperator"))
            {
                return null;
            }

            if (item.Role == "TenantActive")
            {
                active = item.Granted;
            }
            else if (string.Equals(item.ActorId, actor.ActorId, StringComparison.Ordinal)
                && item.Role is "Agents.Administrator" or "Agents.Operator" or "Agents.AuditOperator" or "Agents.PlatformOperator")
            {
                if (item.Granted)
                {
                    if (item.PartyId is null || string.Equals(item.PartyId, actor.PartyId, StringComparison.Ordinal))
                    {
                        activeOpsRoles.Add(item.Role);
                    }
                    else
                    {
                        activeOpsRoles.Remove(item.Role);
                    }
                }
                else if (item.PartyId is null || string.Equals(item.PartyId, actor.PartyId, StringComparison.Ordinal))
                {
                    activeOpsRoles.Remove(item.Role);
                }
            }
        }

        if (!active || activeOpsRoles.Count == 0)
        {
            return null;
        }

        DateTimeOffset now = _clock.GetUtcNow();
        if (now < actor.ObservedAt || now < tenant.ObservedAt)
        {
            return null;
        }

        DateTimeOffset earliest = actor.ValidUntil < tenant.ValidUntil ? actor.ValidUntil : tenant.ValidUntil;
        if (earliest <= now || earliest.Offset != TimeSpan.Zero)
        {
            return null;
        }

        return new AgentInteractionAuditGrant(
            target,
            AgentAuditAudience.TenantOperations,
            new AgentAuthorityValidity(_clock, now, earliest),
            PartyId: actor.PartyId);
    }
}
