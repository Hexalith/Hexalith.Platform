using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Hexalith.EventStore.Contracts.Security;
using Hexalith.Platform.Secrets.Runtime;
using NSubstitute;
using Shouldly;

namespace Hexalith.Platform.Protection.Tests;

/// <summary>Tenant-binding and fail-closed verification for <see cref="DaprErasureRootEvidenceJournal"/>.</summary>
public sealed class DaprErasureRootEvidenceJournalTests
{
    [Fact]
    public async Task VerifyTransitionAsyncAcceptsValidMatchingTenantProof()
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        AnchoredStateTransition transition = CreateTransition("admission-block", "tenant-a", "request");
        string expectedDigest = ErasureRootCustody.Hash(transition);

        using ReceivingAuthorityFixture receiver = CreateReceiver(
            (_, request) => new ErasureRootPermissionEvidence(
                "tenant-a",
                transition.ScopeId,
                "VerifyProtocolEvidence",
                request.GetProperty("requestDigest").GetString()!,
                "erc-current:1:" + expectedDigest,
                Permitted: true));

        var singleTenantJournal = new DaprErasureRootEvidenceJournal(receiver.Authority);
        (await singleTenantJournal.VerifyTransitionAsync(transition, token)).ShouldBeTrue();

        var multiTenantAuthority = new ErasureRootTenantAuthority(new Dictionary<string, IndependentDaprAuthority>(StringComparer.Ordinal)
        {
            ["tenant-a"] = receiver.Authority,
        });
        var multiTenantJournal = new DaprErasureRootEvidenceJournal(multiTenantAuthority);
        (await multiTenantJournal.VerifyTransitionAsync(transition, token)).ShouldBeTrue();
    }

    [Theory]
    [InlineData("tenant-b")]
    [InlineData("Tenant-A")]
    [InlineData("")]
    [InlineData("   ")]
    [InlineData(null)]
    public async Task VerifyTransitionAsyncRefusesPermittedProofWithForeignOrMissingTenantId(string? proofTenantId)
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        AnchoredStateTransition transition = CreateTransition("admission-block", "tenant-a", "request");
        string expectedDigest = ErasureRootCustody.Hash(transition);

        using ReceivingAuthorityFixture receiver = CreateReceiver(
            (_, request) => new ErasureRootPermissionEvidence(
                proofTenantId!,
                transition.ScopeId,
                "VerifyProtocolEvidence",
                request.GetProperty("requestDigest").GetString()!,
                "erc-current:1:" + expectedDigest,
                Permitted: true));

        var singleTenantJournal = new DaprErasureRootEvidenceJournal(receiver.Authority);
        (await singleTenantJournal.VerifyTransitionAsync(transition, token)).ShouldBeFalse();
        receiver.Methods.ShouldContain("erc-current-protocol-evidence");

        var multiTenantAuthority = new ErasureRootTenantAuthority(new Dictionary<string, IndependentDaprAuthority>(StringComparer.Ordinal)
        {
            ["tenant-a"] = receiver.Authority,
        });
        var multiTenantJournal = new DaprErasureRootEvidenceJournal(multiTenantAuthority);
        (await multiTenantJournal.VerifyTransitionAsync(transition, token)).ShouldBeFalse();
    }

    [Theory]
    [InlineData("empty-bytes")]
    [InlineData("null-bytes")]
    [InlineData("invalid-utf8")]
    [InlineData("too-few-parts")]
    [InlineData("too-many-parts")]
    [InlineData("empty-tenant")]
    [InlineData("whitespace-tenant")]
    [InlineData("empty-kind")]
    [InlineData("empty-identity")]
    [InlineData("mismatched-scope-tenant")]
    [InlineData("non-protocol-scope")]
    public async Task VerifyTransitionAsyncFailsClosedWhenTransitionTenantCannotBeExtracted(string mode)
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        AnchoredStateTransition transition = mode switch
        {
            "empty-bytes" => new("published-trust|admission-block|tenant-a|request", 0, 1, new string('B', 64), Convert.ToHexString(SHA256.HashData([])), []),
            "null-bytes" => new("published-trust|admission-block|tenant-a|request", 0, 1, new string('B', 64), new string('C', 64), null!),
            "invalid-utf8" => CreateRawTransition("published-trust|admission-block|tenant-a|request", [0xFF, 0xFE, 0x80]),
            "too-few-parts" => CreateRawTransition("published-trust|admission-block|tenant-a|request", Encoding.UTF8.GetBytes("admission-block\ntenant-a\nrequest\n1")),
            "too-many-parts" => CreateRawTransition("published-trust|admission-block|tenant-a|request", Encoding.UTF8.GetBytes("admission-block\ntenant-a\nrequest\n1\nreceipt\nextra")),
            "empty-tenant" => CreateTransition("admission-block", string.Empty, "request"),
            "whitespace-tenant" => CreateTransition("admission-block", "   ", "request"),
            "empty-kind" => CreateTransition(string.Empty, "tenant-a", "request"),
            "empty-identity" => CreateTransition("admission-block", "tenant-a", string.Empty),
            "mismatched-scope-tenant" => CreateTransition("admission-block", "tenant-a", "request") with { ScopeId = "published-trust|admission-block|tenant-b|request" },
            "non-protocol-scope" => CreateTransition("admission-block", "tenant-a", "request") with { ScopeId = "tenant-a:other-scope" },
            _ => throw new InvalidOperationException("Unknown test mode: " + mode),
        };

        using ReceivingAuthorityFixture receiver = CreateReceiver(
            (_, request) => new ErasureRootPermissionEvidence(
                "tenant-a",
                transition.ScopeId,
                "VerifyProtocolEvidence",
                request.GetProperty("requestDigest").GetString()!,
                "erc-current:1:receipt",
                Permitted: true));

        var journal = new DaprErasureRootEvidenceJournal(receiver.Authority);
        (await journal.VerifyTransitionAsync(transition, token)).ShouldBeFalse();
        receiver.Methods.ShouldBeEmpty();
    }

    private static AnchoredStateTransition CreateTransition(string kind, string tenantId, string identity)
    {
        byte[] bytes = Encoding.UTF8.GetBytes($"{kind}\n{tenantId}\n{identity}\n1\nreceipt");
        return CreateRawTransition($"published-trust|{kind}|{tenantId}|{identity}", bytes);
    }

    private static AnchoredStateTransition CreateRawTransition(string scopeId, byte[] bytes)
        => new(scopeId, 0, 1, new string('B', 64), Convert.ToHexString(SHA256.HashData(bytes)), bytes);

    private static ReceivingAuthorityFixture CreateReceiver(Func<string, JsonElement, ErasureRootPermissionEvidence?> proofFactory)
    {
        IIndependentOwnerOperationHandler handler = Substitute.For<IIndependentOwnerOperationHandler>();
        handler.Methods.Returns(new HashSet<string>(StringComparer.Ordinal) { "erc-current-protocol-evidence" });
        handler.IsReadOnly("erc-current-protocol-evidence").Returns(true);
        handler.RequiresCurrentResultAdmission("erc-current-protocol-evidence").Returns(true);
        handler.HandleAsync(
            "erc-current-protocol-evidence",
            Arg.Any<JsonElement>(),
            Arg.Any<IndependentCallerGrant>(),
            Arg.Any<IndependentAuthorityState>(),
            Arg.Any<CancellationToken>())
            .Returns(call => (object?)proofFactory(call.ArgAt<string>(0), call.ArgAt<JsonElement>(1)));

        var receiver = new ReceivingAuthorityFixture("erc-owner", handlers: [handler]);
        receiver.State = receiver.State with
        {
            Callers = [receiver.State.Callers[0] with { ScopeReference = "tenant-a|erc", Methods = ["erc-current-protocol-evidence"] }],
        };
        return receiver;
    }
}
