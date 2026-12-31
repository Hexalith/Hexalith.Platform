using System.Globalization;
using System.Security.Claims;
using System.Text;
using System.Text.Json;

using Hexalith.EventStore.Authentication;
using Hexalith.EventStore.Authorization;
using Hexalith.EventStore.ServiceDefaults.Authentication;
using static Hexalith.EventStore.ServiceDefaults.Authentication.EventStoreWorkloadAuthenticationDefaults;
using Hexalith.EventStore.Client.Security;
using Hexalith.EventStore.Client.Streams;
using Hexalith.EventStore.Contracts.Identity;
using Hexalith.EventStore.Contracts.Security;
using Hexalith.EventStore.Server.Identity;

namespace Hexalith.Platform.Identity;

public sealed partial class PlatformIdentityGatewayAdmission
{
    private const string Caller = "Hexalith.Parties.Contracts.Queries.VerifyPartyCaller";
    private const string Candidate = "Hexalith.Parties.Contracts.Queries.ResolvePredefinedApprover";

    private static bool IsCurrentRead(string operation)
        => operation.Split(',', 2)[0].Trim().Trim('"', '\'').Split('.').Last()
            is "VerifyPartyCaller" or "ResolvePredefinedApprover";

    /// <summary>Prepare a request-local protected read. Only the conditional dispatcher can complete
    /// the exchange. No ordinary reader, command writer or provisioning principal can substitute.</summary>
    public async Task<(IdentityAdmissionScope Scope, string Proof, Func<string, bool> Current,
        Func<byte[], CancellationToken, Task<string?>> Confirm)?> AdmitReadAsync(ClaimsPrincipal principal,
        IdentityAdmissionScope scope, byte[] payload, ICurrentReaderAuthority authority, CancellationToken token)
    {
        try
        {
            DateTimeOffset started = timeProvider.GetUtcNow();
            var trust = options.Value;
            long revision = trust.AuthorityRevision;
            var identity = principal.Identities.Single();
            bool caller = scope.Operation == Caller;
            if (scope.Operation is not (Caller or Candidate) || revision <= 0 || !identity.IsAuthenticated
                || scope.Domain != "party" || scope.TenantId == "system" || !Canonical(scope.MessageId)
                || scope.MessageId != scope.LogicalId || scope.PayloadDigest != IdentityAdmissionProof.Digest(payload)
                || new AggregateIdentity(scope.TenantId, scope.Domain, scope.AggregateId).TenantId != scope.TenantId
                || ExactClaim(identity, caller ? "eventstore:tenant" : TenantBindingClaimType) != scope.TenantId) return null;
            using var doc = JsonDocument.Parse(payload, new JsonDocumentOptions { AllowDuplicateProperties = false });
            var body = doc.RootElement;
            if (body.GetProperty("partyId").GetString() != scope.AggregateId
                || body.EnumerateObject().Count() != (caller ? 3 : 1)) return null;

            string? issuer = null;
            string? subject;
            DateTimeOffset expires = started.AddSeconds(30);
            if (caller)
            {
                subject = ExactClaim(identity, "sub");
                issuer = ExactClaim(identity, "iss");
                if (string.IsNullOrWhiteSpace(issuer) || !trust.TrustedIssuers.Contains(issuer, StringComparer.Ordinal)
                    || string.IsNullOrWhiteSpace(trust.CallerScheme) || identity.AuthenticationType != trust.CallerScheme
                    || identity.AuthenticationType == DaprInternalAuthenticationOptions.SchemeName
                    || identity.HasClaim(c => c.Type is LegacyCallerClaimType or WorkloadClaimType)
                    || string.IsNullOrWhiteSpace(subject) || DualPrincipalClaimsHelper.Extract(principal, subject).IsDelegated
                    || identity.HasClaim(c => c.Type == "nbf") && (!long.TryParse(ExactClaim(identity, "nbf"),
                        NumberStyles.None, CultureInfo.InvariantCulture, out long earliest) || earliest > started.ToUnixTimeSeconds())
                    || !long.TryParse(ExactClaim(identity, "exp"), NumberStyles.None, CultureInfo.InvariantCulture, out long expiry)
                    || !Canonical(body.GetProperty("authenticatedHumanActorId").GetString())
                    || body.GetProperty("humanActorBindingVersion").GetInt64() <= 0
                    || !(await tenantValidator.ValidateAsync(principal, scope.TenantId, token, scope.AggregateId).ConfigureAwait(false)).IsAuthorized
                    || !(await rbacValidator.ValidateAsync(principal, scope.TenantId, scope.Domain, scope.Operation,
                        "query", token, scope.AggregateId).ConfigureAwait(false)).IsAuthorized) return null;
                expires = new[] { expires, DateTimeOffset.FromUnixTimeSeconds(expiry) }.Min();
            }
            else
            {
                // Rebuilt assertions carry signed operations and resource bindings, never human RBAC claims.
                subject = ExactClaim(identity, WorkloadClaimType);
                if (identity.AuthenticationType != DaprInternalAuthenticationOptions.SchemeName
                    || subject != trust.ApproverResolver || ExactClaim(identity, ClaimTypes.NameIdentifier) != "workload:" + subject
                    || ExactClaim(identity, OperationClaimType) != Candidate || RouteCatalogSurfacePolicy.Surface(principal) != "service"
                    || ExactClaim(identity, DomainBindingClaimType) != scope.Domain
                    || ExactClaim(identity, BindingClaimPrefix + "party") != scope.AggregateId
                    || !long.TryParse(ExactClaim(identity, VerifiedExpirationClaimType), NumberStyles.None,
                        CultureInfo.InvariantCulture, out long expiry)
                    || identity.Claims.Any(c => c.Type is not (ClaimTypes.NameIdentifier or WorkloadClaimType
                        or VerifiedExpirationClaimType or OperationClaimType or TenantBindingClaimType or DomainBindingClaimType
                        or RouteCatalogSurfacePolicy.ClaimType) && c.Type != BindingClaimPrefix + "party")) return null;
                expires = new[] { expires, DateTimeOffset.FromUnixTimeSeconds(expiry) }.Min();
            }
            if (string.IsNullOrWhiteSpace(subject) || expires <= started) return null;

            // JWT service subjects can differ from their configured reader source IDs.
            bool Dedicated(PlatformIdentityOptions policy) => policy.AuthorityRevision == revision
                && !policy.IdentityWriterSources.Contains(subject) && !policy.ProvisioningSources.Contains(subject)
                && !policy.ReaderSources.Contains(subject)
                && (caller ? policy.ApproverResolver != subject && policy.CallerScheme == identity.AuthenticationType
                    && policy.TrustedIssuers.Contains(issuer!) && !policy.JwtReaders.Any(r => r.Issuer == issuer && r.Subject == subject)
                    : policy.ApproverResolver == subject);
            if (!Dedicated(trust)) return null;

            var grant = await authority.ObserveAsync(subject, issuer, scope, started, expires, token).ConfigureAwait(false);
            token.ThrowIfCancellationRequested();
            DateTimeOffset issued = timeProvider.GetUtcNow();
            if (grant is null || grant.Scope != scope || grant.Principal != subject || grant.Issuer != issuer
                || grant.Revision <= 0 || grant.ExpiresAt.Offset != TimeSpan.Zero || grant.ExpiresAt > expires
                || grant.ExpiresAt <= issued || grant.Membership.ObservedAt < started || grant.Membership.ObservedAt > issued
                || grant.Membership.ObservedAt.Offset != TimeSpan.Zero
                || grant.Membership.Proof is not { Erased: false, HeadSequence: > 0 } proof
                || !NativeSourceProofCodec.IsValid(proof, new("system", "tenants", scope.TenantId), proof.HeadSequence, 1)
                || (caller ? grant.Actor != body.GetProperty("authenticatedHumanActorId").GetString()
                    || grant.BindingVersion != body.GetProperty("humanActorBindingVersion").GetInt64()
                    : grant.Actor is not null || grant.BindingVersion != 0)) return null;

            var bound = scope with { LogicalId = "current-read-v1." + IdentityAdmissionProof.Digest(JsonSerializer.SerializeToUtf8Bytes(grant)) };
            string source = caller ? "authenticated-caller" : subject;
            string signed = signer.Sign(new(bound, source, null, grant.Actor, 0, false, issued, grant.ExpiresAt, revision));
            int used = 0;
            ActorRegistryEntry? selected = null;
            bool Current(string presented) => presented == signed && Dedicated(options.Value) && authority.Current(grant, selected);

            async Task<string?> Confirm(byte[] observation, CancellationToken ct)
            {
                if (Interlocked.Exchange(ref used, 1) != 0) return null;
                using var result = JsonDocument.Parse(observation, new JsonDocumentOptions { AllowDuplicateProperties = false });
                var evidence = result.RootElement;
                var observed = evidence.GetProperty("observedAt").GetDateTimeOffset();
                if (evidence.GetProperty("tenantId").GetString() != scope.TenantId
                    || evidence.GetProperty("partyId").GetString() != scope.AggregateId
                    || evidence.GetProperty("observationId").GetString() != scope.MessageId
                    || observed < issued || observed > timeProvider.GetUtcNow() || observed.Offset != TimeSpan.Zero
                    || !Current(signed)) return null;
                DateTimeOffset until = grant.ExpiresAt;
                if (evidence.TryGetProperty("humanBinding", out var binding))
                {
                    string? actor = binding.GetProperty("authenticatedHumanActorId").GetString();
                    long version = binding.GetProperty("humanActorBindingVersion").GetInt64();
                    long expected = binding.GetProperty("actorRevision").GetInt64();
                    if (!Canonical(actor) || version <= 0 || expected <= 0
                        || caller && (actor != grant.Actor || version != grant.BindingVersion)) return null;
                    var end = binding.GetProperty("validUntil").GetDateTimeOffset();
                    if (end < until) until = end;
                    selected = await registry.ReadAsync(actor!, false, source, ct).ConfigureAwait(false);
                    if (selected is not { Active: true } || selected.ActorId != actor || selected.Revision != expected
                        || string.IsNullOrWhiteSpace(selected.ProvenanceId)) return null;
                }
                else if (caller || evidence.GetProperty("classification").GetString() != "Organization") return null;
                ct.ThrowIfCancellationRequested();
                var now = timeProvider.GetUtcNow();
                if (now < observed || now >= until || !Current(signed)) return null;
                var challenge = bound with { LogicalId = IdentityAdmissionProof.Digest(Encoding.UTF8.GetBytes(signed)),
                    PayloadDigest = IdentityAdmissionProof.Digest(observation) };
                return signer.Sign(new(challenge, source, null, selected?.ActorId, selected?.Revision ?? 0,
                    selected is not null, now, until, revision));
            }
            return (bound, signed, Current, Confirm);
        }
        catch (Exception)
        {
            token.ThrowIfCancellationRequested();
            return null;
        }
    }
}
