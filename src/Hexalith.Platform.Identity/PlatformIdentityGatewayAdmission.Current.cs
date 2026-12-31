using System.Security.Claims;
using System.Text;
using System.Text.Json;

using Hexalith.EventStore.Client.Security;
using Hexalith.EventStore.Client.Streams;
using Hexalith.EventStore.Contracts.Identity;
using Hexalith.EventStore.Contracts.Security;
using Hexalith.EventStore.Contracts.Streams;

namespace Hexalith.Platform.Identity;

public sealed partial class PlatformIdentityGatewayAdmission
{
    private const string Prefix = "Hexalith.Parties.Contracts.Commands.";

    /// <summary>Prepare a purpose-bound conditional delivery. Intentionally absent from the installed
    /// gateway until conditional storage and independent authority ordering are qualified.</summary>
    public async Task<(string Proof, string Conditions)?> AdmitCurrentAsync(ClaimsPrincipal workload,
        ClaimsPrincipal human, IdentityAdmissionScope scope, byte[] payload, ICurrentBindingAuthority authority,
        CancellationToken cancellationToken)
    {
        try
        {
            DateTimeOffset started = timeProvider.GetUtcNow();
            var trust = options.Value;
            long revision = trust.AuthorityRevision;
            string? writer = VerifiedWorkload(workload);
            if (scope.Domain != "party" || scope.Operation is not (Prefix + "EstablishHumanActorBinding"
                    or Prefix + "RebindHumanActorBinding" or Prefix + "RevokeHumanActorBinding")
                || scope.PayloadDigest != IdentityAdmissionProof.Digest(payload)
                || new AggregateIdentity(scope.TenantId, scope.Domain, scope.AggregateId).TenantId != scope.TenantId
                || revision <= 0 || string.IsNullOrWhiteSpace(writer) || workload.Identities.Count() != 1
                || workload.FindAll("dapr_caller_app_id").Count() != 1 || human.Identity?.IsAuthenticated != true
                || human.Identities.Count() != 1 || human.FindAll("sub").Count() != 1
                || human.FindFirst("sub")!.Value == writer || !trust.IdentityWriterSources.Contains(writer, StringComparer.Ordinal)
                || trust.ProvisioningSources.Contains(writer, StringComparer.Ordinal) || trust.ReaderSources.Contains(writer, StringComparer.Ordinal)
                || !(await tenantValidator.ValidateAsync(workload, scope.TenantId, cancellationToken, scope.AggregateId).ConfigureAwait(false)).IsAuthorized
                || !(await rbacValidator.ValidateAsync(workload, scope.TenantId, scope.Domain, scope.Operation,
                    "command", cancellationToken, scope.AggregateId).ConfigureAwait(false)).IsAuthorized) return null;

            using var document = JsonDocument.Parse(payload, new JsonDocumentOptions { AllowDuplicateProperties = false });
            JsonElement root = document.RootElement;
            string? purpose = root.GetProperty("bindingPurpose").GetString();
            bool lookup = purpose is "receipt-v1" or "cleanup-receipt-v1";
            bool cleanup = purpose is "cleanup-v1" or "cleanup-receipt-v1";
            bool revoke = scope.Operation == Prefix + "RevokeHumanActorBinding";
            string? actor = root.GetProperty("actorId").GetString();
            long expected = root.GetProperty("actorRevision").GetInt64();
            var at = root.GetProperty("effectiveAt").GetDateTimeOffset();
            if (root.EnumerateObject().Count() != 11 || purpose is not ("write-v1" or "receipt-v1" or "cleanup-v1" or "cleanup-receipt-v1")
                || cleanup && !revoke || root.GetProperty("policyId").GetString() != "party-actor-current-v1"
                || root.GetProperty("tenantId").GetString() != scope.TenantId || root.GetProperty("partyId").GetString() != scope.AggregateId
                || root.GetProperty("logicalId").GetString() != scope.LogicalId || !Canonical(scope.LogicalId)
                || !Canonical(actor) || expected <= 0 || at.Offset != TimeSpan.Zero
                || root.GetProperty("expectedPartyRevision").GetInt64() <= 0
                || root.GetProperty("expectedBindingVersion").GetInt64() < 0) return null;

            var provenance = provenanceVerifier.Verify(scope, payload, root.GetProperty("operatorProof").GetString());
            if (provenance?.OperatorActorId is not { } op || !Canonical(op) || op == writer
                || !Canonical(scope.MessageId) || scope.MessageId == scope.LogicalId
                || scope.MessageId == actor || scope.MessageId == op || scope.MessageId == writer
                || scope.LogicalId == actor || scope.LogicalId == op || scope.LogicalId == writer
                || provenance.SourceId == writer || provenance.IssuedAt > started
                || !lookup && (at < provenance.IssuedAt || at > started)) return null;
            var observed = await authority.ObserveAsync(human, writer, op, scope, cleanup, started, cancellationToken).ConfigureAwait(false);
            if (observed is not { } sources) return null;
            var target = await registry.ReadAsync(actor!, false, writer, cancellationToken).ConfigureAwait(false);
            var activeOperator = await registry.ReadAsync(op, false, writer, cancellationToken).ConfigureAwait(false);
            cancellationToken.ThrowIfCancellationRequested();
            DateTimeOffset now = timeProvider.GetUtcNow();
            DateTimeOffset expiry = new[] { started.AddMinutes(1), provenance.ExpiresAt, sources.ExpiresAt }.Min();
            if (now < started || now >= expiry || revision != options.Value.AuthorityRevision
                || !Fresh(sources.Tenant, new("system", "tenants", scope.TenantId))
                || !Fresh(sources.Administrators, new("system", "global-administrators", "global-administrators"))
                || activeOperator is not { Active: true, Revision: > 0 } || activeOperator.ActorId != op
                || activeOperator.Revision != provenance.ActorRevision
                || target is not { Revision: > 0 } || target.ActorId != actor || target.Revision < expected
                || !lookup && (target.Revision != expected || target.Active == cleanup)) return null;

            string conditions = JsonSerializer.Serialize(new
            {
                started, operatorRevision = activeOperator.Revision, tenant = sources.Tenant, administrators = sources.Administrators,
            });
            var bound = scope with { PayloadDigest = scope.PayloadDigest + "." + IdentityAdmissionProof.Digest(Encoding.UTF8.GetBytes(conditions)) };
            return (signer.Sign(new(bound, writer, op, actor, target.Revision, target.Active, now, expiry, revision)), conditions);

            bool Fresh(NativeSourceObservation observation, AggregateIdentity identity)
                => observation.ObservedAt >= started && observation.ObservedAt <= now && observation.ObservedAt.Offset == TimeSpan.Zero
                    && observation.Proof is { Erased: false, HeadSequence: > 0 } proof
                    && NativeSourceProofCodec.IsValid(proof, identity, proof.HeadSequence, 1);
        }
        catch (OperationCanceledException) when (cancellationToken.IsCancellationRequested) { throw; }
        catch { return null; }
    }

    private static bool Canonical(string? value) => value is { Length: 26 } && value[0] <= '7'
        && value.All(character => "0123456789ABCDEFGHJKMNPQRSTVWXYZ".Contains(character, StringComparison.Ordinal));
}
