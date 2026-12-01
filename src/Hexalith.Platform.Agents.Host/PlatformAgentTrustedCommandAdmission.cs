namespace Hexalith.Platform.Agents.Host;

using System.Collections.Concurrent;
using System.Security.Claims;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Hexalith.Agents.EventStore;
using Hexalith.Agents.Server.Ports;
using Hexalith.EventStore.Authentication;
using Hexalith.EventStore.Contracts.Commands;
using Hexalith.Platform.Custody;

/// <summary>Safe constant exception thrown when the replicated security-audit spool is unready or fails to persist a denial.</summary>
public sealed class SecurityAuditUnavailableException() : InvalidOperationException("SecurityAuditUnavailable");

/// <summary>Safe constant exception thrown when AD-30 admission denies an envelope after persisting a content-free denial observation.</summary>
public sealed class AgentsTrustedCommandDeniedException(string reasonCode, SecurityObservationRecord denialOriginal)
    : InvalidOperationException("TrustedCommandDenied:" + reasonCode)
{
    /// <summary>Gets the closed safe denial category.</summary>
    public string ReasonCode { get; } = reasonCode;

    /// <summary>Gets the durably accepted content-free spool observation.</summary>
    public SecurityObservationRecord DenialOriginal { get; } = denialOriginal;
}

/// <summary>
/// Per-request AD-30 envelope context bound to an incoming command intent.
/// Carries the signed envelope, independently supplied expected identity, and server-retained receipt identifiers.
/// </summary>
public sealed record PlatformTrustedEnvelopeContext(
    TrustedEnvelope Envelope,
    TrustedEnvelopeIdentity ExpectedIdentity,
    string RetainedServerReceiptId,
    string OriginalDigestKeyVersion,
    IReadOnlyList<string?> UntrustedFields);

/// <summary>Accessor supplying the current AD-30 signed envelope context for command admission.</summary>
public interface IAgentsTrustedEnvelopeContextAccessor
{
    /// <summary>Resolves the signed AD-30 envelope context for the given immutable command intent, or null if absent.</summary>
    PlatformTrustedEnvelopeContext? GetContext(AgentCommandIntent intent);
}

/// <summary>AsyncLocal-backed context accessor for per-request AD-30 envelope admission.</summary>
public sealed class AsyncLocalAgentsTrustedEnvelopeContextAccessor : IAgentsTrustedEnvelopeContextAccessor
{
    private static readonly AsyncLocal<PlatformTrustedEnvelopeContext?> CurrentContext = new();

    /// <summary>Binds a signed AD-30 envelope context for the current asynchronous flow.</summary>
    public static IDisposable Push(PlatformTrustedEnvelopeContext context)
    {
        ArgumentNullException.ThrowIfNull(context);
        PlatformTrustedEnvelopeContext? prior = CurrentContext.Value;
        CurrentContext.Value = context;
        return new Scope(prior);
    }

    /// <inheritdoc />
    public PlatformTrustedEnvelopeContext? GetContext(AgentCommandIntent intent) => CurrentContext.Value;

    private sealed class Scope(PlatformTrustedEnvelopeContext? prior) : IDisposable
    {
        private bool _disposed;

        public void Dispose()
        {
            if (_disposed)
            {
                return;
            }

            _disposed = true;
            CurrentContext.Value = prior;
        }
    }
}

/// <summary>
/// Verifier-owned proof ledger binding an already-admitted AD-30 replay receipt to the exact
/// command identity, payload digest, and approved extensions checked by EventStore Gateway's
/// <see cref="IAgentsTrustedCommandProofReader"/>.
/// </summary>
public sealed class PlatformTrustedCommandProofLedger(TimeProvider clock)
{
    private readonly TimeProvider _clock = clock ?? throw new ArgumentNullException(nameof(clock));
    private readonly ConcurrentDictionary<string, AdmittedProofReceipt> _receipts = new(StringComparer.Ordinal);

    internal string RecordAdmitted(
        AgentCommandIntent intent,
        TrustedEnvelope verifiedEnvelope,
        string payloadSha256,
        IReadOnlyDictionary<string, string> approvedExtensions)
    {
        string proofId = Convert.ToHexStringLower(RandomNumberGenerator.GetBytes(32));
        DateTimeOffset expiresAt = verifiedEnvelope.ExpiresAt;
        AdmittedProofReceipt receipt = new(
            proofId,
            intent.TenantId,
            intent.Domain,
            intent.AggregateId,
            intent.CommandType,
            intent.MessageId,
            intent.CorrelationId,
            verifiedEnvelope.DeliveryNonce,
            verifiedEnvelope.Identity.Issuer,
            verifiedEnvelope.SigningKeyVersion,
            payloadSha256,
            expiresAt,
            new Dictionary<string, string>(approvedExtensions, StringComparer.Ordinal));
        _receipts[proofId] = receipt;
        PruneExpired(_clock.GetUtcNow());
        return proofId;
    }

    internal bool Verify(SubmitCommandRequest command, string key, string value)
    {
        if (command.Extensions is null
            || command.Payload.ValueKind == JsonValueKind.Undefined
            || !command.Extensions.TryGetValue(PlatformAgentTrustedCommandAdmission.ProofIdExtensionKey, out string? proofId)
            || string.IsNullOrWhiteSpace(proofId)
            || !command.Extensions.TryGetValue(PlatformAgentTrustedCommandAdmission.DeliveryNonceExtensionKey, out string? deliveryNonce)
            || string.IsNullOrWhiteSpace(deliveryNonce)
            || !_receipts.TryGetValue(proofId, out AdmittedProofReceipt? receipt))
        {
            return false;
        }

        DateTimeOffset now = _clock.GetUtcNow();
        if (receipt.ExpiresAt <= now)
        {
            _receipts.TryRemove(proofId, out _);
            return false;
        }

        string commandPayloadSha256 = Convert.ToHexStringLower(
            SHA256.HashData(Encoding.UTF8.GetBytes(command.Payload.GetRawText())));

        if (!string.Equals(receipt.TenantId, command.Tenant, StringComparison.Ordinal)
            || !string.Equals(receipt.Domain, command.Domain, StringComparison.Ordinal)
            || !string.Equals(receipt.AggregateId, command.AggregateId, StringComparison.Ordinal)
            || !string.Equals(receipt.CommandType, command.CommandType, StringComparison.Ordinal)
            || !string.Equals(receipt.MessageId, command.MessageId, StringComparison.Ordinal)
            || !string.Equals(receipt.CorrelationId, command.CorrelationId, StringComparison.Ordinal)
            || !string.Equals(receipt.MessageId, command.IdempotencyKey, StringComparison.Ordinal)
            || !string.Equals(receipt.DeliveryNonce, deliveryNonce, StringComparison.Ordinal)
            || !string.Equals(receipt.PayloadSha256, commandPayloadSha256, StringComparison.Ordinal))
        {
            return false;
        }

        return receipt.ApprovedExtensions.TryGetValue(key, out string? approvedValue)
            && string.Equals(approvedValue, value, StringComparison.Ordinal);
    }

    private void PruneExpired(DateTimeOffset now)
    {
        foreach (KeyValuePair<string, AdmittedProofReceipt> entry in _receipts)
        {
            if (entry.Value.ExpiresAt <= now)
            {
                _receipts.TryRemove(entry.Key, out _);
            }
        }
    }

    private sealed record AdmittedProofReceipt(
        string ProofId,
        string TenantId,
        string Domain,
        string AggregateId,
        string CommandType,
        string MessageId,
        string CorrelationId,
        string DeliveryNonce,
        string Issuer,
        string SigningKeyVersion,
        string PayloadSha256,
        DateTimeOffset ExpiresAt,
        Dictionary<string, string> ApprovedExtensions);
}

/// <summary>
/// Platform-owned <see cref="IAgentTrustedCommandAdmission"/> enforcing AD-30 HMAC/timing verification,
/// reserved-<c>system</c> replay registration, spool readiness, content-free denial capture, and proof-receipt
/// minting BEFORE any EventStore target command is constructed.
/// </summary>
public sealed class PlatformAgentTrustedCommandAdmission(
    TrustedEnvelopeReplayVerifier verifier,
    PlatformSecurityDenialRecorder denialRecorder,
    Func<CancellationToken, Task<bool>> spoolReadinessProbe,
    IAgentsTrustedEnvelopeContextAccessor contextAccessor,
    IAgentDependencyAvailability availability,
    PlatformTrustedCommandProofLedger proofLedger) : IAgentTrustedCommandAdmission
{
    /// <summary>Host trust metadata key carrying the separate AD-30 delivery nonce.</summary>
    public const string DeliveryNonceExtensionKey = "trust:delivery-nonce";

    /// <summary>Host trust metadata key carrying the verified AD-30 issuer.</summary>
    public const string IssuerExtensionKey = "trust:issuer";

    /// <summary>Host trust metadata key carrying the verified AD-30 signing profile version.</summary>
    public const string ProfileVersionExtensionKey = "trust:profile-version";

    /// <summary>Host trust metadata key carrying the verified AD-30 signing key version.</summary>
    public const string SigningKeyVersionExtensionKey = "trust:signing-key-version";

    /// <summary>Host trust metadata key carrying the verifier-owned gateway proof receipt identifier.</summary>
    public const string ProofIdExtensionKey = "trust:proof-id";

    private readonly TrustedEnvelopeReplayVerifier _verifier = verifier ?? throw new ArgumentNullException(nameof(verifier));
    private readonly PlatformSecurityDenialRecorder _denialRecorder = denialRecorder ?? throw new ArgumentNullException(nameof(denialRecorder));
    private readonly Func<CancellationToken, Task<bool>> _spoolReadinessProbe = spoolReadinessProbe ?? throw new ArgumentNullException(nameof(spoolReadinessProbe));
    private readonly IAgentsTrustedEnvelopeContextAccessor _contextAccessor = contextAccessor ?? throw new ArgumentNullException(nameof(contextAccessor));
    private readonly IAgentDependencyAvailability _availability = availability ?? throw new ArgumentNullException(nameof(availability));
    private readonly PlatformTrustedCommandProofLedger _proofLedger = proofLedger ?? throw new ArgumentNullException(nameof(proofLedger));

    /// <inheritdoc />
    public async Task<AgentCommandIntent> AdmitAsync(AgentCommandIntent intent, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(intent);
        cancellationToken.ThrowIfCancellationRequested();

        foreach (string record in new[] { "EXT-SECRETS-1", "EXT-HOST-1" })
        {
            if (_availability.Check(record) is not null)
            {
                throw new AgentDependencyNotAvailableException(record);
            }
        }

        intent.Authority?.ThrowIfNotCurrent();

        PlatformTrustedEnvelopeContext? context = _contextAccessor.GetContext(intent);
        if (context is null
            || context.Envelope is null
            || context.ExpectedIdentity is null
            || context.UntrustedFields is null)
        {
            throw new AgentDependencyNotAvailableException("EXT-HOST-1");
        }

        byte[] payload = intent.Payload;
        byte[] normalizedPayload = payload.Length == 0 ? "{}"u8.ToArray() : payload;
        string payloadSha256 = Convert.ToHexStringLower(SHA256.HashData(normalizedPayload));

        // Ensure the independently supplied expected identity matches the exact immutable command intent.
        if (!MatchesIntent(intent, context.ExpectedIdentity, payloadSha256))
        {
            SecurityObservationRecord? mismatchDenial = await _denialRecorder.ObserveAsync(
                context.RetainedServerReceiptId,
                "scope-mismatch",
                context.UntrustedFields,
                context.OriginalDigestKeyVersion,
                context.Envelope,
                context.ExpectedIdentity,
                cancellationToken).ConfigureAwait(false);
            if (mismatchDenial is null)
            {
                throw new SecurityAuditUnavailableException();
            }

            throw new AgentsTrustedCommandDeniedException("scope-mismatch", mismatchDenial);
        }

        bool spoolReady = false;
        bool spoolProbeFailed = false;
        TrustedEnvelopeResult verified = await _verifier.VerifyForAdmissionAsync(
            context.Envelope,
            context.ExpectedIdentity,
            async token =>
            {
                try
                {
                    spoolReady = await _spoolReadinessProbe(token).ConfigureAwait(false);
                }
                catch (Exception ex) when (ex is not OperationCanceledException)
                {
                    token.ThrowIfCancellationRequested();
                    spoolReady = false;
                }

                spoolProbeFailed = !spoolReady;
                return spoolReady;
            },
            cancellationToken).ConfigureAwait(false);

        if (spoolProbeFailed || (verified.Status == CustodyStatus.Succeeded && !spoolReady))
        {
            throw new SecurityAuditUnavailableException();
        }

        if (verified.Status != CustodyStatus.Succeeded
            || verified.Envelope is null
            || !verified.Envelope.Identity.Principal.IsValid(context.ExpectedIdentity.TargetTenantId))
        {
            string reason = verified.DenialCause == TrustedEnvelopeDenialCause.ReplayConflictV1
                ? "replay-conflict"
                : verified.Status switch
                {
                    CustodyStatus.InvalidTag or CustodyStatus.UnknownKey => "invalid-tag",
                    CustodyStatus.ScopeMismatch => "scope-mismatch",
                    CustodyStatus.StaleProfile
                        or CustodyStatus.Expired
                        or CustodyStatus.FutureIssued
                        or CustodyStatus.RevokedKey
                        or CustodyStatus.OutsideKeyWindow => "stale-authority",
                    CustodyStatus.Denied => "unavailable-owner",
                    _ => "unavailable-owner",
                };

            SecurityObservationRecord? denial = await _denialRecorder.ObserveAsync(
                context.RetainedServerReceiptId,
                reason,
                context.UntrustedFields,
                context.OriginalDigestKeyVersion,
                context.Envelope,
                context.ExpectedIdentity,
                cancellationToken).ConfigureAwait(false);
            if (denial is null)
            {
                throw new SecurityAuditUnavailableException();
            }

            throw new AgentsTrustedCommandDeniedException(reason, denial);
        }

        intent.Authority?.ThrowIfNotCurrent();
        cancellationToken.ThrowIfCancellationRequested();

        Dictionary<string, string> extensions = intent.Extensions is null
            ? new Dictionary<string, string>(StringComparer.Ordinal)
            : new Dictionary<string, string>(intent.Extensions, StringComparer.Ordinal);
        extensions[DeliveryNonceExtensionKey] = verified.Envelope.DeliveryNonce;
        extensions[IssuerExtensionKey] = verified.Envelope.Identity.Issuer;
        extensions[ProfileVersionExtensionKey] = verified.Envelope.Identity.ProfileVersion;
        extensions[SigningKeyVersionExtensionKey] = verified.Envelope.SigningKeyVersion;

        string proofId = _proofLedger.RecordAdmitted(intent, verified.Envelope, payloadSha256, extensions);
        extensions[ProofIdExtensionKey] = proofId;

        return new AgentCommandIntent(
            intent.MessageId,
            intent.TenantId,
            intent.Domain,
            intent.AggregateId,
            intent.CommandType,
            payload,
            intent.CorrelationId,
            intent.CausationId,
            intent.UserId,
            extensions)
        {
            Authority = intent.Authority,
        };
    }

    private static bool MatchesIntent(AgentCommandIntent intent, TrustedEnvelopeIdentity expected, string payloadSha256)
    {
        if (intent.Extensions is not null
            && intent.Extensions.Keys.Any(static key => key.StartsWith("trust:", StringComparison.OrdinalIgnoreCase)))
        {
            return false;
        }

        if (string.IsNullOrWhiteSpace(intent.Domain)
            || expected.IdempotencyTuple is not { Count: 4 }
            || !string.Equals(expected.IdempotencyTuple[0], intent.TenantId, StringComparison.Ordinal)
            || !string.Equals(expected.IdempotencyTuple[1], intent.Domain, StringComparison.Ordinal)
            || !string.Equals(expected.IdempotencyTuple[2], intent.AggregateId, StringComparison.Ordinal)
            || !string.Equals(expected.IdempotencyTuple[3], intent.MessageId, StringComparison.Ordinal))
        {
            return false;
        }

        TrustedPrincipal? principal = expected.Principal;
        if (principal is null || string.IsNullOrWhiteSpace(intent.UserId))
        {
            return false;
        }

        bool userMatches = principal.Kind switch
        {
            TrustedPrincipalKind.User or TrustedPrincipalKind.Administrator or TrustedPrincipalKind.Platform =>
                string.Equals(principal.HumanActorId, intent.UserId, StringComparison.Ordinal),
            TrustedPrincipalKind.Workflow =>
                string.Equals(principal.WorkflowInstanceId, intent.UserId, StringComparison.Ordinal)
                || (!string.IsNullOrWhiteSpace(principal.OnBehalfOfPartyId)
                    && string.Equals(principal.OnBehalfOfPartyId, intent.UserId, StringComparison.Ordinal)),
            _ => false,
        };

        return userMatches
            && string.Equals(expected.TargetTenantId, intent.TenantId, StringComparison.Ordinal)
            && string.Equals(expected.TargetResource, intent.AggregateId, StringComparison.Ordinal)
            && string.Equals(expected.OperationFamily, intent.CommandType, StringComparison.Ordinal)
            && string.Equals(expected.LogicalCommandId, intent.MessageId, StringComparison.Ordinal)
            && string.Equals(expected.CorrelationId, intent.CorrelationId, StringComparison.Ordinal)
            && string.Equals(expected.CausationId, intent.CausationId ?? string.Empty, StringComparison.Ordinal)
            && !string.IsNullOrWhiteSpace(expected.PayloadFingerprint)
            && string.Equals(expected.PayloadFingerprint, payloadSha256, StringComparison.Ordinal);
    }
}

/// <summary>
/// Private EventStore Gateway proof-reader bridge implementing <see cref="IAgentsTrustedCommandProofReader"/>.
/// Checks the verifier-owned <see cref="PlatformTrustedCommandProofLedger"/> without ever registering replay.
/// </summary>
public sealed class PlatformAgentsTrustedCommandProofReader(
    PlatformTrustedCommandProofLedger proofLedger,
    string expectedAgentsAppId = "agents") : IAgentsTrustedCommandProofReader
{
    private const string DaprCallerAppIdClaim = "dapr_caller_app_id";
    private readonly PlatformTrustedCommandProofLedger _proofLedger = proofLedger ?? throw new ArgumentNullException(nameof(proofLedger));
    private readonly string _expectedAgentsAppId = string.IsNullOrWhiteSpace(expectedAgentsAppId)
        ? throw new ArgumentException("Expected Agents Dapr app id is required.", nameof(expectedAgentsAppId))
        : expectedAgentsAppId.Trim();

    /// <inheritdoc />
    public bool HasAdmittedProof(ClaimsPrincipal principal, SubmitCommandRequest command, string key, string value)
    {
        ArgumentNullException.ThrowIfNull(principal);
        ArgumentNullException.ThrowIfNull(command);
        if (string.IsNullOrWhiteSpace(key) || string.IsNullOrWhiteSpace(value))
        {
            return false;
        }

        ClaimsIdentity[] authenticated = principal.Identities.Where(static identity => identity.IsAuthenticated).ToArray();
        if (authenticated.Length != 1
            || !string.Equals(authenticated[0].AuthenticationType, DaprInternalAuthenticationOptions.SchemeName, StringComparison.Ordinal)
            || authenticated[0].FindAll(DaprCallerAppIdClaim).Select(static c => c.Value).Count(v => string.Equals(v, _expectedAgentsAppId, StringComparison.Ordinal)) != 1
            || principal.FindAll(DaprCallerAppIdClaim).Count() != 1)
        {
            return false;
        }

        // Proof-id itself is verified against both the command extension and the ledger without circularly requiring proof-id inside pre-proof extensions.
        if (string.Equals(key, PlatformAgentTrustedCommandAdmission.ProofIdExtensionKey, StringComparison.Ordinal))
        {
            return command.Extensions is not null
                && command.Extensions.TryGetValue(PlatformAgentTrustedCommandAdmission.ProofIdExtensionKey, out string? actualProofId)
                && string.Equals(actualProofId, value, StringComparison.Ordinal)
                && command.Extensions.TryGetValue(PlatformAgentTrustedCommandAdmission.DeliveryNonceExtensionKey, out string? nonce)
                && !string.IsNullOrWhiteSpace(nonce)
                && _proofLedger.Verify(command, PlatformAgentTrustedCommandAdmission.DeliveryNonceExtensionKey, nonce);
        }

        return _proofLedger.Verify(command, key, value);
    }
}
