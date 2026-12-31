using System.Security.Claims;

using Hexalith.EventStore.Authentication;
using Hexalith.EventStore.Authorization;
using Hexalith.EventStore.Client.Security;
using Hexalith.EventStore.Contracts.Security;
using Hexalith.EventStore.Server.Identity;

using Microsoft.Extensions.Options;

using NSubstitute;
using Shouldly;

namespace Hexalith.Platform.Identity.Tests;

public sealed class PlatformIdentityGatewayReadTests
{
    [Fact]
    public async Task LegacyReaderCanOnlyGetTheOrdinaryProof()
    {
        var signer = Substitute.For<IIdentityAdmissionSigner>();
        signer.Sign(Arg.Any<IdentityAdmissionEvidence>()).Returns("ordinary");
        var trust = Options.Create(new PlatformIdentityOptions { AuthorityRevision = 1, ReaderSources = ["reader"] });
        var gateway = new PlatformIdentityGatewayAdmission(trust, signer, new(Substitute.For<Dapr.Actors.Client.IActorProxyFactory>(),
            signer, trust, TimeProvider.System), new ClaimsTenantValidator(), new ClaimsRbacValidator(),
            TimeProvider.System, new(Substitute.For<IIdentityAdmissionProof>(), trust));
        var principal = new ClaimsPrincipal(new ClaimsIdentity([
            new Claim("dapr_caller_app_id", "reader"), new Claim("eventstore:tenant", "tenant-a"),
            new Claim("eventstore:domain", "party"), new Claim("eventstore:permission", "query:read")],
            DaprInternalAuthenticationOptions.SchemeName));
        byte[] body = """{"tenantId":"tenant-a","partyId":"party-1"}"""u8.ToArray();
        foreach (string name in new[] { "ResolvePartyIdentity", "ResolvePredefinedApprover", "VerifyPartyCaller" })
        {
            var scope = new IdentityAdmissionScope("tenant-a", "party", "party-1", "Hexalith.Parties.Contracts.Queries." + name,
                "request", "request", IdentityAdmissionProof.Digest(body));
            gateway.RequiresAdmission("party", scope.Operation).ShouldBeTrue();
            string? proof = await gateway.AdmitAsync(principal, scope, body, TestContext.Current.CancellationToken);
            proof.ShouldBe(name == "ResolvePartyIdentity" ? "ordinary" : null);
        }
        signer.Received(1).Sign(Arg.Any<IdentityAdmissionEvidence>());
    }
}
