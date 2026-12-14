using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Dapr.Client;
using Hexalith.EventStore.Contracts.Identity;
using Hexalith.EventStore.Contracts.Security;
using Hexalith.EventStore.PayloadProtection;
using Hexalith.Platform.Custody;
using Hexalith.Platform.Secrets.Runtime;
using NSubstitute;
using Shouldly;

namespace Hexalith.Platform.Protection.Tests;

/// <summary>Identity, tenant, and enrollment verification on erased source reads across client, bindings, and authority handler.</summary>
public sealed class DaprErasureRootOccurrenceSourceTests
{
    private const string AlternateKeyReference = "01ARZ3NDEKTSV4RRFFQ69G5FAW";
    private static readonly string ValidPolicySha256 = new('A', 64);
    private static readonly byte[] ValidSealedPayload = "{\"ProtectedContent\":{\"Value\":{\"$pdenc\":\"sealed\"}}}"u8.ToArray();
    private static readonly string ValidSealedSha256 = Convert.ToHexString(SHA256.HashData(ValidSealedPayload));

    [Fact]
    public async Task ResolveErasedStoredAsyncAcceptsValidMatchingEnrollment()
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        using var fixture = new ErasureRootEngineFixture();
        ErasureRootOccurrenceEnrollment original = CreateValidEventEnrollment(fixture);
        PayloadProtectionOccurrenceContext occurrence = ErasureRootOccurrenceBindings.Occurrence(original.Binding.Identity);
        ErasureRootPermanentLossReceipt loss = CreateValidLoss();

        using ReceivingAuthorityFixture receiver = CreateReceiver("erc-read-erased-original", (_, _) => original);

        var singleTenant = new DaprErasureRootOccurrenceSource(receiver.Authority);
        ErasureRootOccurrenceEnrollment? singleResult = await singleTenant.ResolveErasedStoredAsync(original.Binding.Identity.Owner, occurrence, ValidSealedSha256, original.Binding.KeyReference, loss, token);
        singleResult.ShouldNotBeNull();
        ErasureRootCustody.Hash(singleResult).ShouldBe(ErasureRootCustody.Hash(original));

        var multiTenantAuthority = new ErasureRootTenantAuthority(new Dictionary<string, IndependentDaprAuthority>(StringComparer.Ordinal)
        {
            ["tenant-a"] = receiver.Authority,
        });
        var multiTenant = new DaprErasureRootOccurrenceSource(multiTenantAuthority);
        ErasureRootOccurrenceEnrollment? multiResult = await multiTenant.ResolveErasedStoredAsync(original.Binding.Identity.Owner, occurrence, ValidSealedSha256, original.Binding.KeyReference, loss, token);
        multiResult.ShouldNotBeNull();
        ErasureRootCustody.Hash(multiResult).ShouldBe(ErasureRootCustody.Hash(original));
    }

    [Fact]
    public async Task ResolveErasedStoredAsyncThrowsOnNullRequiredParameters()
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        using var fixture = new ErasureRootEngineFixture();
        ErasureRootOccurrenceEnrollment original = CreateValidEventEnrollment(fixture);
        PayloadProtectionOccurrenceContext occurrence = ErasureRootOccurrenceBindings.Occurrence(original.Binding.Identity);
        ErasureRootPermanentLossReceipt loss = CreateValidLoss();
        using ReceivingAuthorityFixture receiver = CreateReceiver("erc-read-erased-original", (_, _) => original);
        var client = new DaprErasureRootOccurrenceSource(receiver.Authority);

        await Should.ThrowAsync<ArgumentNullException>(() => client.ResolveErasedStoredAsync(null!, occurrence, ValidSealedSha256, original.Binding.KeyReference, loss, token));
        await Should.ThrowAsync<ArgumentNullException>(() => client.ResolveErasedStoredAsync(original.Binding.Identity.Owner, null!, ValidSealedSha256, original.Binding.KeyReference, loss, token));
        await Should.ThrowAsync<ArgumentNullException>(() => client.ResolveErasedStoredAsync(original.Binding.Identity.Owner, occurrence, ValidSealedSha256, original.Binding.KeyReference, null!, token));
        receiver.Methods.ShouldBeEmpty();
    }

    [Theory]
    [InlineData("null-sha256")]
    [InlineData("short-sha256")]
    [InlineData("non-hex-sha256")]
    [InlineData("null-key-reference")]
    [InlineData("empty-key-reference")]
    [InlineData("non-canonical-key-reference")]
    [InlineData("cross-tenant-loss")]
    [InlineData("blank-loss-store-id")]
    [InlineData("blank-loss-enrollment-id")]
    [InlineData("blank-loss-volume")]
    [InlineData("blank-loss-receipt")]
    [InlineData("invalid-loss-policy-sha256")]
    public async Task ResolveErasedStoredAsyncFailsClosedOnInvalidInputsWithoutCallingAuthority(string mode)
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        using var fixture = new ErasureRootEngineFixture();
        ErasureRootOccurrenceEnrollment original = CreateValidEventEnrollment(fixture);
        PayloadProtectionOccurrenceContext occurrence = ErasureRootOccurrenceBindings.Occurrence(original.Binding.Identity);
        ErasureRootPermanentLossReceipt loss = CreateValidLoss();
        string? sha256 = ValidSealedSha256;
        string? keyReference = original.Binding.KeyReference;

        switch (mode)
        {
            case "null-sha256": sha256 = null; break;
            case "short-sha256": sha256 = new string('A', 63); break;
            case "non-hex-sha256": sha256 = new string('Z', 64); break;
            case "null-key-reference": keyReference = null; break;
            case "empty-key-reference": keyReference = "   "; break;
            case "non-canonical-key-reference": keyReference = "not-a-canonical-ulid"; break;
            case "cross-tenant-loss": loss = loss with { TenantId = "tenant-b" }; break;
            case "blank-loss-store-id": loss = loss with { StoreId = "   " }; break;
            case "blank-loss-enrollment-id": loss = loss with { EnrollmentId = "" }; break;
            case "blank-loss-volume": loss = loss with { RetiredVolumeIdentity = "" }; break;
            case "blank-loss-receipt": loss = loss with { ReceiptId = "" }; break;
            case "invalid-loss-policy-sha256": loss = loss with { CopyPolicySha256 = "short" }; break;
            default: throw new InvalidOperationException("Unknown test mode: " + mode);
        }

        using ReceivingAuthorityFixture receiver = CreateReceiver("erc-read-erased-original", (_, _) => original);
        var client = new DaprErasureRootOccurrenceSource(receiver.Authority);

        (await client.ResolveErasedStoredAsync(original.Binding.Identity.Owner, occurrence, sha256!, keyReference!, loss, token)).ShouldBeNull();
        receiver.Methods.ShouldBeEmpty();
    }

    [Theory]
    [InlineData("different-owner-aggregate")]
    [InlineData("different-owner-tenant")]
    [InlineData("different-sequence")]
    [InlineData("different-payload-kind")]
    [InlineData("different-payload-type")]
    [InlineData("different-key-reference")]
    [InlineData("cross-tenant-target")]
    [InlineData("cross-tenant-root-identity")]
    [InlineData("mismatched-root-store-target")]
    [InlineData("mismatched-root-object-id")]
    [InlineData("mismatched-root-purpose")]
    [InlineData("cross-tenant-digest-key")]
    [InlineData("non-canonical-operation-id")]
    [InlineData("zero-lifecycle-epoch")]
    [InlineData("blank-registry-epoch")]
    [InlineData("null-response")]
    public async Task ResolveErasedStoredAsyncRefusesMismatchedOrInvalidReturnedEnrollment(string mode)
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        using var fixture = new ErasureRootEngineFixture();
        ErasureRootOccurrenceEnrollment original = CreateValidEventEnrollment(fixture);
        PayloadProtectionOccurrenceContext occurrence = ErasureRootOccurrenceBindings.Occurrence(original.Binding.Identity);
        ErasureRootPermanentLossReceipt loss = CreateValidLoss();
        ErasureRootOccurrenceEnrollment? returned = MutateEnrollment(original, mode);

        using ReceivingAuthorityFixture receiver = CreateReceiver("erc-read-erased-original", (_, _) => returned);
        var client = new DaprErasureRootOccurrenceSource(receiver.Authority);

        (await client.ResolveErasedStoredAsync(original.Binding.Identity.Owner, occurrence, ValidSealedSha256, original.Binding.KeyReference, loss, token))
            .ShouldBeNull();
        receiver.Methods.ShouldContain("erc-read-erased-original");
    }

    [Fact]
    public async Task ResolveAsyncValidatesInputsAndRefusesCrossTenantOrInvalidEnrollment()
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        using var fixture = new ErasureRootEngineFixture();
        ErasureRootOccurrenceEnrollment original = CreateValidEventEnrollment(fixture);
        PayloadProtectionOccurrenceContext occurrence = ErasureRootOccurrenceBindings.Occurrence(original.Binding.Identity);
        ErasureRootOccurrenceEnrollment? returned = original;

        using ReceivingAuthorityFixture receiver = CreateReceiver("erc-occurrence-original", (_, _) => returned);
        var client = new DaprErasureRootOccurrenceSource(receiver.Authority);

        await Should.ThrowAsync<ArgumentNullException>(() => client.ResolveAsync(null!, occurrence, token));
        await Should.ThrowAsync<ArgumentNullException>(() => client.ResolveAsync(original.Binding.Identity.Owner, null!, token));

        ErasureRootOccurrenceEnrollment? resolved = await client.ResolveAsync(original.Binding.Identity.Owner, occurrence, token);
        resolved.ShouldNotBeNull();
        ErasureRootCustody.Hash(resolved).ShouldBe(ErasureRootCustody.Hash(original));

        returned = MutateEnrollment(original, "cross-tenant-target");
        (await client.ResolveAsync(original.Binding.Identity.Owner, occurrence, token)).ShouldBeNull();

        returned = MutateEnrollment(original, "zero-lifecycle-epoch");
        (await client.ResolveAsync(original.Binding.Identity.Owner, occurrence, token)).ShouldBeNull();
    }

    [Theory]
    [InlineData("protected-content")]
    [InlineData("opaque")]
    public async Task ReadErasedSnapshotSkeletonAsyncAcceptsValidSkeletonForBothLayouts(string layout)
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        using var fixture = new ErasureRootEngineFixture();
        ErasureRootOccurrenceEnrollment original = CreateValidSnapshotEnrollment(fixture);
        ErasureRootPermanentLossReceipt loss = CreateValidLoss();
        byte[] validSkeleton = CreateSkeletonBytes("hexalith-whole-snapshot-replay-v1", layout, original.Binding.Identity.Target);

        using ReceivingAuthorityFixture receiver = CreateReceiver("erc-read-erased-snapshot", (_, _) => validSkeleton);
        var client = new DaprErasureRootOccurrenceSource(receiver.Authority);

        byte[]? result = await client.ReadErasedSnapshotSkeletonAsync(original.Binding, ValidSealedSha256, loss, token);
        result.ShouldNotBeNull();
        result.ShouldBe(validSkeleton);
    }

    [Fact]
    public async Task ReadErasedSnapshotSkeletonAsyncThrowsOnNullRequiredParameters()
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        using var fixture = new ErasureRootEngineFixture();
        ErasureRootOccurrenceEnrollment original = CreateValidSnapshotEnrollment(fixture);
        ErasureRootPermanentLossReceipt loss = CreateValidLoss();
        using ReceivingAuthorityFixture receiver = CreateReceiver("erc-read-erased-snapshot", (_, _) => CreateSkeletonBytes("hexalith-whole-snapshot-replay-v1", "opaque", original.Binding.Identity.Target));
        var client = new DaprErasureRootOccurrenceSource(receiver.Authority);

        await Should.ThrowAsync<ArgumentNullException>(() => client.ReadErasedSnapshotSkeletonAsync(null!, ValidSealedSha256, loss, token));
        await Should.ThrowAsync<ArgumentNullException>(() => client.ReadErasedSnapshotSkeletonAsync(original.Binding, ValidSealedSha256, null!, token));
        receiver.Methods.ShouldBeEmpty();
    }

    [Theory]
    [InlineData("non-snapshot-kind")]
    [InlineData("cross-tenant-binding-target")]
    [InlineData("cross-tenant-loss")]
    [InlineData("non-canonical-key-reference")]
    [InlineData("non-canonical-operation-id")]
    [InlineData("zero-lifecycle-epoch")]
    [InlineData("invalid-sha256")]
    [InlineData("null-sha256")]
    [InlineData("blank-loss-store-id")]
    public async Task ReadErasedSnapshotSkeletonAsyncFailsClosedOnInvalidInputsWithoutCallingAuthority(string mode)
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        using var fixture = new ErasureRootEngineFixture();
        ErasureRootOccurrenceEnrollment original = CreateValidSnapshotEnrollment(fixture);
        InteractionProtectionBinding binding = original.Binding;
        ErasureRootPermanentLossReceipt loss = CreateValidLoss();
        string? sha256 = ValidSealedSha256;

        switch (mode)
        {
            case "non-snapshot-kind":
                binding = binding with { Identity = binding.Identity with { Kind = PayloadProtectionPayloadKind.Event } };
                break;
            case "cross-tenant-binding-target":
                binding = binding with { Identity = binding.Identity with { Target = binding.Identity.Target with { TenantId = "tenant-b" } } };
                break;
            case "cross-tenant-loss":
                loss = loss with { TenantId = "tenant-b" };
                break;
            case "non-canonical-key-reference":
                binding = binding with { KeyReference = "invalid-ref" };
                break;
            case "non-canonical-operation-id":
                binding = binding with { OperationId = "invalid-op" };
                break;
            case "zero-lifecycle-epoch":
                binding = binding with { LifecycleEpoch = 0 };
                break;
            case "invalid-sha256":
                sha256 = "not-a-sha256";
                break;
            case "null-sha256":
                sha256 = null;
                break;
            case "blank-loss-store-id":
                loss = loss with { StoreId = "" };
                break;
            default:
                throw new InvalidOperationException("Unknown test mode: " + mode);
        }

        byte[] validSkeleton = CreateSkeletonBytes("hexalith-whole-snapshot-replay-v1", "opaque", original.Binding.Identity.Target);
        using ReceivingAuthorityFixture receiver = CreateReceiver("erc-read-erased-snapshot", (_, _) => validSkeleton);
        var client = new DaprErasureRootOccurrenceSource(receiver.Authority);

        (await client.ReadErasedSnapshotSkeletonAsync(binding, sha256!, loss, token)).ShouldBeNull();
        receiver.Methods.ShouldBeEmpty();
    }

    [Theory]
    [InlineData("null-bytes")]
    [InlineData("empty-bytes")]
    [InlineData("invalid-json")]
    [InlineData("wrong-format")]
    [InlineData("wrong-layout")]
    [InlineData("camel-case-skeleton")]
    [InlineData("unmapped-extra-field")]
    [InlineData("cross-tenant-target")]
    [InlineData("different-interaction-target")]
    [InlineData("different-alias-target")]
    public async Task ReadErasedSnapshotSkeletonAsyncRefusesMismatchedOrMalformedReturnedSkeleton(string mode)
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        using var fixture = new ErasureRootEngineFixture();
        ErasureRootOccurrenceEnrollment original = CreateValidSnapshotEnrollment(fixture);
        ErasureRootPermanentLossReceipt loss = CreateValidLoss();
        byte[]? returned = MutateSkeleton(original.Binding.Identity.Target, mode);

        using ReceivingAuthorityFixture receiver = CreateReceiver("erc-read-erased-snapshot", (_, _) => returned);
        var client = new DaprErasureRootOccurrenceSource(receiver.Authority);

        (await client.ReadErasedSnapshotSkeletonAsync(original.Binding, ValidSealedSha256, loss, token)).ShouldBeNull();
        receiver.Methods.ShouldContain("erc-read-erased-snapshot");
    }

    [Theory]
    [InlineData("cross-tenant-target")]
    [InlineData("cross-tenant-root-identity")]
    [InlineData("cross-tenant-digest-key")]
    [InlineData("mismatched-root-object-id")]
    [InlineData("mismatched-root-purpose")]
    [InlineData("non-canonical-operation-id")]
    [InlineData("zero-lifecycle-epoch")]
    [InlineData("blank-registry-epoch")]
    [InlineData("different-owner-aggregate")]
    [InlineData("different-key-reference")]
    [InlineData("mismatched-root-store-target")]
    public async Task BindingsResolveErasedStoredAsyncEnforcesValidEnrollmentAndInputChecks(string mode)
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        using var fixture = new ErasureRootEngineFixture();
        ErasureRootOccurrenceEnrollment original = CreateValidEventEnrollment(fixture);
        PayloadProtectionOccurrenceContext occurrence = ErasureRootOccurrenceBindings.Occurrence(original.Binding.Identity);
        ErasureRootPermanentLossReceipt loss = CreateValidLoss();
        var installation = new ErasureRootInstallation("erc-test", "enrollment", "transit", "heads", new Dictionary<string, string> { ["tenant-a"] = "epoch" });
        IErasureRootAuthorization authorization = Substitute.For<IErasureRootAuthorization>();
        authorization.ReadPermanentLossAsync("tenant-a", "erc-test", "enrollment", Arg.Any<CancellationToken>()).Returns(loss);
        var custody = new ErasureRootCustody(fixture.Store, installation, authorization);
        IErasureRootOccurrenceSource source = Substitute.For<IErasureRootOccurrenceSource>();
        ErasureRootOccurrenceEnrollment? returned = original;
        source.ResolveErasedStoredAsync(
            Arg.Any<AggregateIdentity>(),
            Arg.Any<PayloadProtectionOccurrenceContext>(),
            Arg.Any<string>(),
            Arg.Any<string>(),
            Arg.Any<ErasureRootPermanentLossReceipt>(),
            Arg.Any<CancellationToken>())
            .Returns(_ => returned);
        var bindings = new ErasureRootOccurrenceBindings(custody, authorization, source);

        (await bindings.ResolveErasedStoredAsync(original.Binding.Identity.Owner, occurrence, ValidSealedPayload, original.Binding.KeyReference, token))
            .ShouldBe(original.Binding);

        returned = MutateEnrollment(original, mode);
        (await bindings.ResolveErasedStoredAsync(original.Binding.Identity.Owner, occurrence, ValidSealedPayload, original.Binding.KeyReference, token))
            .ShouldBeNull();

        source.ClearReceivedCalls();
        (await bindings.ResolveErasedStoredAsync(original.Binding.Identity.Owner, occurrence, [], original.Binding.KeyReference, token)).ShouldBeNull();
        (await bindings.ResolveErasedStoredAsync(original.Binding.Identity.Owner, occurrence, ValidSealedPayload, "not-canonical", token)).ShouldBeNull();
        await source.DidNotReceive().ResolveErasedStoredAsync(
            Arg.Any<AggregateIdentity>(),
            Arg.Any<PayloadProtectionOccurrenceContext>(),
            Arg.Any<string>(),
            Arg.Any<string>(),
            Arg.Any<ErasureRootPermanentLossReceipt>(),
            Arg.Any<CancellationToken>());
    }

    [Fact]
    public async Task BindingsReadErasedSnapshotSkeletonAsyncValidatesInputsAndReturnedSkeleton()
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        using var fixture = new ErasureRootEngineFixture();
        ErasureRootOccurrenceEnrollment original = CreateValidSnapshotEnrollment(fixture);
        ErasureRootPermanentLossReceipt loss = CreateValidLoss();
        byte[] validSkeleton = CreateSkeletonBytes("hexalith-whole-snapshot-replay-v1", "protected-content", original.Binding.Identity.Target);
        var installation = new ErasureRootInstallation("erc-test", "enrollment", "transit", "heads", new Dictionary<string, string> { ["tenant-a"] = "epoch" });
        IErasureRootAuthorization authorization = Substitute.For<IErasureRootAuthorization>();
        authorization.ReadPermanentLossAsync("tenant-a", "erc-test", "enrollment", Arg.Any<CancellationToken>()).Returns(loss);
        var custody = new ErasureRootCustody(fixture.Store, installation, authorization);
        IErasureRootOccurrenceSource source = Substitute.For<IErasureRootOccurrenceSource>();
        byte[]? returned = validSkeleton;
        source.ReadErasedSnapshotSkeletonAsync(
            Arg.Any<InteractionProtectionBinding>(),
            Arg.Any<string>(),
            Arg.Any<ErasureRootPermanentLossReceipt>(),
            Arg.Any<CancellationToken>())
            .Returns(_ => returned);
        var bindings = new ErasureRootOccurrenceBindings(custody, authorization, source);

        (await bindings.ReadErasedSnapshotSkeletonAsync(original.Binding, ValidSealedPayload, token)).ShouldBe(validSkeleton);

        // Forged or cross-tenant skeleton returned from source is rejected.
        returned = MutateSkeleton(original.Binding.Identity.Target, "cross-tenant-target");
        (await bindings.ReadErasedSnapshotSkeletonAsync(original.Binding, ValidSealedPayload, token)).ShouldBeNull();
        returned = MutateSkeleton(original.Binding.Identity.Target, "unmapped-extra-field");
        (await bindings.ReadErasedSnapshotSkeletonAsync(original.Binding, ValidSealedPayload, token)).ShouldBeNull();

        // Invalid inputs fail closed before calling source.
        returned = validSkeleton;
        source.ClearReceivedCalls();
        (await bindings.ReadErasedSnapshotSkeletonAsync(original.Binding, [], token)).ShouldBeNull();
        (await bindings.ReadErasedSnapshotSkeletonAsync(
            original.Binding with { Identity = original.Binding.Identity with { Kind = PayloadProtectionPayloadKind.Event } },
            ValidSealedPayload,
            token)).ShouldBeNull();
        (await bindings.ReadErasedSnapshotSkeletonAsync(
            original.Binding with { Identity = original.Binding.Identity with { Target = original.Binding.Identity.Target with { TenantId = "tenant-b" } } },
            ValidSealedPayload,
            token)).ShouldBeNull();
        await source.DidNotReceive().ReadErasedSnapshotSkeletonAsync(
            Arg.Any<InteractionProtectionBinding>(),
            Arg.Any<string>(),
            Arg.Any<ErasureRootPermanentLossReceipt>(),
            Arg.Any<CancellationToken>());
    }

    [Fact]
    public async Task BindingsFallbackLossAndReadErasureEnforceValidEnrollmentAndTenantMatch()
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        using var fixture = new ErasureRootEngineFixture();
        ErasureRootOccurrenceEnrollment original = CreateValidEventEnrollment(fixture);
        PayloadProtectionOccurrenceContext occurrence = ErasureRootOccurrenceBindings.Occurrence(original.Binding.Identity);
        ErasureRootPermanentLossReceipt loss = CreateValidLoss();
        var installation = new ErasureRootInstallation("erc-test", "enrollment", "transit", "heads", new Dictionary<string, string> { ["tenant-a"] = "epoch" });
        IErasureRootAuthorization authorization = Substitute.For<IErasureRootAuthorization>();
        int lossReadCount = 0;
        // Return null on the first ReadPermanentLossAsync and loss on the fallback check to exercise the fallback branch directly.
        authorization.ReadPermanentLossAsync("tenant-a", "erc-test", "enrollment", Arg.Any<CancellationToken>())
            .Returns(_ => Interlocked.Increment(ref lossReadCount) == 1 ? null : loss);
        authorization.AuthorizeAsync(Arg.Any<string>(), Arg.Any<string>(), Arg.Any<string>(), Arg.Any<string>(), Arg.Any<CancellationToken>())
            .Returns(false);
        var custody = new ErasureRootCustody(fixture.Store, installation, authorization);
        IErasureRootOccurrenceSource source = Substitute.For<IErasureRootOccurrenceSource>();
        ErasureRootOccurrenceEnrollment? returned = MutateEnrollment(original, "cross-tenant-target");
        source.ResolveAsync(Arg.Any<AggregateIdentity>(), Arg.Any<PayloadProtectionOccurrenceContext>(), Arg.Any<CancellationToken>())
            .Returns(_ => returned);
        var bindings = new ErasureRootOccurrenceBindings(custody, authorization, source);

        (await bindings.ResolveAsync(original.Binding.Identity.Owner, occurrence, null, writing: false, token)).ShouldBeNull();

        lossReadCount = 0;
        returned = original;
        (await bindings.ResolveAsync(original.Binding.Identity.Owner, occurrence, null, writing: false, token)).ShouldBe(original.Binding);

        // ReadErasureAsync refuses cross-tenant binding and invalid enrollment under permanent loss.
        authorization.ReadPermanentLossAsync("tenant-a", "erc-test", "enrollment", Arg.Any<CancellationToken>()).Returns(loss);
        InteractionProtectionBinding crossTenantBinding = original.Binding with
        {
            Identity = original.Binding.Identity with { Owner = new AggregateIdentity("tenant-b", "conversations", "directory") },
        };
        (await bindings.ReadErasureAsync(crossTenantBinding, token)).ShouldBeNull();

        ErasureRootOccurrenceEnrollment invalidEnrollment = MutateEnrollment(original, "zero-lifecycle-epoch")!;
        returned = invalidEnrollment;
        (await bindings.ReadErasureAsync(invalidEnrollment.Binding, token)).ShouldBeNull();
    }

    [Fact]
    public async Task AuthorityOperationHandlerErasedOriginalAcceptsValidAndRefusesTamperedOrInvalidInputs()
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        using var fixture = new ErasureRootEngineFixture();
        using DaprClient native = Substitute.For<DaprClient>();
        ErasureRootOccurrenceEnrollment original = CreateValidEventEnrollment(fixture);
        PayloadProtectionOccurrenceContext occurrence = ErasureRootOccurrenceBindings.Occurrence(original.Binding.Identity);
        ErasureRootPermanentLossReceipt loss = CreateValidLoss();

        ErasureRootHead head = await fixture.Store.RetainedHeadAsync("tenant-a");
        string occurrenceId = ErasureRootOccurrenceBindings.Id(original.Binding.Identity.Owner, occurrence);
        head.SourceOriginals[occurrenceId] = original;
        fixture.Store.ReplaceHead("tenant-a", head);

        var writerProof = new ErasureRootWriterProof(original.Binding, ValidSealedSha256, true, true, "native-writer-proof");
        native.GetStateAsync<ErasureRootWriterProof>("source-proof", "exact-writer", Arg.Any<ConsistencyMode?>(), Arg.Any<IReadOnlyDictionary<string, string>>(), Arg.Any<CancellationToken>())
            .Returns(_ => writerProof);

        var nativeSource = new ErasureRootNativeOccurrenceSource(fixture.Custody, fixture.Permissions, native, fixture.Digests);
        var handler = new ErasureRootAuthorityOperationHandler(
            fixture.Custody,
            nativeSource,
            Substitute.For<IGovernanceScopeGuard>(),
            Substitute.For<IDeletionCapabilityRevocationAuthenticator>(),
            ValidPolicySha256,
            TimeProvider.System);
        using var receiver = new ReceivingAuthorityFixture("erc-owner", handlers: [handler]);
        IndependentAuthorityState state = receiver.State with
        {
            QualificationCases = new() { ["erc.permanent-loss:erc-test:enrollment"] = JsonSerializer.SerializeToElement(loss, CustodyBindingContract.Json) },
            QualificationBindings = new() { ["erc.copyPolicySha256"] = ValidPolicySha256, ["erc.volume.erc-test"] = loss.RetiredVolumeIdentity },
        };
        var grant = new IndependentCallerGrant(new string('0', 64), "erc-owner-identity", "tenant-a|erc", "erc-owner", [.. handler.Methods], DateTimeOffset.UtcNow.AddHours(1), false);

        JsonElement validPayload = JsonSerializer.SerializeToElement(new
        {
            owner = original.Binding.Identity.Owner,
            occurrence,
            sealedPayloadSha256 = ValidSealedSha256,
            keyReference = original.Binding.KeyReference,
            loss,
        }, CustodyBindingContract.Json);

        object? validResult = await handler.HandleAsync("erc-read-erased-original", validPayload, grant, state, token);
        ErasureRootOccurrenceEnrollment resolvedEnrollment = validResult.ShouldBeOfType<ErasureRootOccurrenceEnrollment>();
        ErasureRootCustody.Hash(resolvedEnrollment).ShouldBe(ErasureRootCustody.Hash(original));

        // Tampered or cross-tenant stored source originals are refused even if writer proof matches the tampered binding.
        foreach (string mode in new[] { "cross-tenant-target", "cross-tenant-root-identity", "different-owner-aggregate", "zero-lifecycle-epoch", "mismatched-root-store-target" })
        {
            ErasureRootOccurrenceEnrollment tampered = MutateEnrollment(original, mode)!;
            ErasureRootHead tamperedHead = await fixture.Store.RetainedHeadAsync("tenant-a");
            tamperedHead.SourceOriginals[occurrenceId] = tampered;
            fixture.Store.ReplaceHead("tenant-a", tamperedHead);
            writerProof = new ErasureRootWriterProof(tampered.Binding, ValidSealedSha256, true, true, "native-writer-proof");

            (await handler.HandleAsync("erc-read-erased-original", validPayload, grant, state, token)).ShouldBeNull();
        }

        // Restore valid head & proof and test invalid/malformed request payloads fail closed without throwing.
        ErasureRootHead restoredHead = await fixture.Store.RetainedHeadAsync("tenant-a");
        restoredHead.SourceOriginals[occurrenceId] = original;
        fixture.Store.ReplaceHead("tenant-a", restoredHead);
        writerProof = new ErasureRootWriterProof(original.Binding, ValidSealedSha256, true, true, "native-writer-proof");

        JsonElement[] invalidPayloads =
        [
            JsonSerializer.SerializeToElement(new { owner = original.Binding.Identity.Owner, occurrence, sealedPayloadSha256 = ValidSealedSha256, keyReference = original.Binding.KeyReference, loss = (ErasureRootPermanentLossReceipt?)null }, CustodyBindingContract.Json),
            JsonSerializer.SerializeToElement(new { owner = (AggregateIdentity?)null, occurrence, sealedPayloadSha256 = ValidSealedSha256, keyReference = original.Binding.KeyReference, loss }, CustodyBindingContract.Json),
            JsonSerializer.SerializeToElement(new { owner = original.Binding.Identity.Owner, occurrence = (PayloadProtectionOccurrenceContext?)null, sealedPayloadSha256 = ValidSealedSha256, keyReference = original.Binding.KeyReference, loss }, CustodyBindingContract.Json),
            JsonSerializer.SerializeToElement(new { owner = original.Binding.Identity.Owner, occurrence, sealedPayloadSha256 = "bad-sha", keyReference = original.Binding.KeyReference, loss }, CustodyBindingContract.Json),
            JsonSerializer.SerializeToElement(new { owner = original.Binding.Identity.Owner, occurrence, sealedPayloadSha256 = ValidSealedSha256, keyReference = "bad-ref", loss }, CustodyBindingContract.Json),
            JsonSerializer.SerializeToElement(new { owner = new AggregateIdentity("tenant-b", "conversations", "directory"), occurrence, sealedPayloadSha256 = ValidSealedSha256, keyReference = original.Binding.KeyReference, loss }, CustodyBindingContract.Json),
        ];

        foreach (JsonElement badPayload in invalidPayloads)
        {
            (await handler.HandleAsync("erc-read-erased-original", badPayload, grant, state, token)).ShouldBeNull();
        }
    }

    [Fact]
    public async Task AuthorityOperationHandlerErasedSnapshotAcceptsValidAndRefusesTamperedOrInvalidInputs()
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        using var fixture = new ErasureRootEngineFixture();
        using DaprClient native = Substitute.For<DaprClient>();
        ErasureRootOccurrenceEnrollment original = CreateValidSnapshotEnrollment(fixture);
        PayloadProtectionOccurrenceContext occurrence = ErasureRootOccurrenceBindings.Occurrence(original.Binding.Identity);
        ErasureRootPermanentLossReceipt loss = CreateValidLoss();
        byte[] validSkeleton = CreateSkeletonBytes("hexalith-whole-snapshot-replay-v1", "protected-content", original.Binding.Identity.Target);
        byte[]? storedSkeleton = validSkeleton;

        var sealedSnapshot = new InteractionOccurrenceSealedResult(original.Binding.KeyReference, ValidSealedPayload, "json+pdenc-v2", 1)
        {
            SnapshotReplaySkeleton = storedSkeleton,
        };
        var independent = new ErasureRootSourceOriginals(
            "tenant-a",
            "erc-test",
            new() { [ErasureRootOccurrenceBindings.Id(original.Binding.Identity.Owner, occurrence)] = original })
        {
            SnapshotOriginals = new() { [original.Binding.KeyReference] = sealedSnapshot },
        };
        native.GetStateAsync<ErasureRootSourceOriginals>("source-originals", "source-index", Arg.Any<ConsistencyMode?>(), Arg.Any<IReadOnlyDictionary<string, string>>(), Arg.Any<CancellationToken>())
            .Returns(_ => independent with
            {
                SnapshotOriginals = new()
                {
                    [original.Binding.KeyReference] = sealedSnapshot with { SnapshotReplaySkeleton = storedSkeleton },
                },
            });
        native.GetStateAsync<ErasureRootWriterProof>("source-proof", "exact-writer", Arg.Any<ConsistencyMode?>(), Arg.Any<IReadOnlyDictionary<string, string>>(), Arg.Any<CancellationToken>())
            .Returns(new ErasureRootWriterProof(original.Binding, ValidSealedSha256, true, true, "native-writer-proof"));

        var nativeSource = new ErasureRootNativeOccurrenceSource(
            fixture.Custody,
            fixture.Permissions,
            native,
            fixture.Digests,
            new Dictionary<string, ProtectionQualificationNativeCell> { ["tenant-a"] = new("source-originals", "source-index", new()) });
        var handler = new ErasureRootAuthorityOperationHandler(
            fixture.Custody,
            nativeSource,
            Substitute.For<IGovernanceScopeGuard>(),
            Substitute.For<IDeletionCapabilityRevocationAuthenticator>(),
            ValidPolicySha256,
            TimeProvider.System);
        using var receiver = new ReceivingAuthorityFixture("erc-owner", handlers: [handler]);
        IndependentAuthorityState state = receiver.State with
        {
            QualificationCases = new() { ["erc.permanent-loss:erc-test:enrollment"] = JsonSerializer.SerializeToElement(loss, CustodyBindingContract.Json) },
            QualificationBindings = new() { ["erc.copyPolicySha256"] = ValidPolicySha256, ["erc.volume.erc-test"] = loss.RetiredVolumeIdentity },
        };
        var grant = new IndependentCallerGrant(new string('0', 64), "erc-owner-identity", "tenant-a|erc", "erc-owner", [.. handler.Methods], DateTimeOffset.UtcNow.AddHours(1), false);

        JsonElement validPayload = JsonSerializer.SerializeToElement(new
        {
            binding = original.Binding,
            sealedPayloadSha256 = ValidSealedSha256,
            loss,
        }, CustodyBindingContract.Json);

        object? validResult = await handler.HandleAsync("erc-read-erased-snapshot", validPayload, grant, state, token);
        validResult.ShouldBeOfType<byte[]>().ShouldBe(validSkeleton);

        // Tampered or cross-tenant snapshot skeletons are refused.
        foreach (string mode in new[] { "cross-tenant-target", "different-interaction-target", "wrong-format", "unmapped-extra-field", "empty-bytes" })
        {
            storedSkeleton = MutateSkeleton(original.Binding.Identity.Target, mode);
            (await handler.HandleAsync("erc-read-erased-snapshot", validPayload, grant, state, token)).ShouldBeNull();
        }

        // Restore valid skeleton and verify forged/invalid request inputs fail closed without throwing.
        storedSkeleton = validSkeleton;
        JsonElement[] invalidPayloads =
        [
            JsonSerializer.SerializeToElement(new { binding = (InteractionProtectionBinding?)null, sealedPayloadSha256 = ValidSealedSha256, loss }, CustodyBindingContract.Json),
            JsonSerializer.SerializeToElement(new { binding = original.Binding, sealedPayloadSha256 = ValidSealedSha256, loss = (ErasureRootPermanentLossReceipt?)null }, CustodyBindingContract.Json),
            JsonSerializer.SerializeToElement(new { binding = original.Binding, sealedPayloadSha256 = "invalid", loss }, CustodyBindingContract.Json),
            JsonSerializer.SerializeToElement(new { binding = original.Binding with { Identity = original.Binding.Identity with { Kind = PayloadProtectionPayloadKind.Event } }, sealedPayloadSha256 = ValidSealedSha256, loss }, CustodyBindingContract.Json),
            JsonSerializer.SerializeToElement(new { binding = original.Binding with { Identity = original.Binding.Identity with { Target = original.Binding.Identity.Target with { TenantId = "tenant-b" } } }, sealedPayloadSha256 = ValidSealedSha256, loss }, CustodyBindingContract.Json),
            JsonSerializer.SerializeToElement(new { binding = original.Binding, sealedPayloadSha256 = ValidSealedSha256, loss = loss with { TenantId = "tenant-b" } }, CustodyBindingContract.Json),
        ];

        foreach (JsonElement badPayload in invalidPayloads)
        {
            (await handler.HandleAsync("erc-read-erased-snapshot", badPayload, grant, state, token)).ShouldBeNull();
        }
    }

    private static ErasureRootOccurrenceEnrollment CreateValidEventEnrollment(ErasureRootEngineFixture fixture)
        => fixture.Enroll() with { Writer = new("source-proof", "exact-writer", new Dictionary<string, string>()) };

    private static ErasureRootOccurrenceEnrollment CreateValidSnapshotEnrollment(ErasureRootEngineFixture fixture)
    {
        ErasureRootOccurrenceEnrollment seed = fixture.Enroll();
        InteractionOccurrenceIdentity identity = seed.Binding.Identity with
        {
            Kind = PayloadProtectionPayloadKind.Snapshot,
            Sequence = 77,
            PayloadTypeId = "hx-snapshot-v1:directory-state",
        };
        return seed with
        {
            Binding = seed.Binding with { Identity = identity },
            Writer = new("source-proof", "exact-writer", new Dictionary<string, string>()),
        };
    }

    private static ErasureRootPermanentLossReceipt CreateValidLoss()
        => new("erc-test", "enrollment", "tenant-a", "retired-volume-uid", "final-independent-retirement", ValidPolicySha256);

    private static ErasureRootOccurrenceEnrollment? MutateEnrollment(ErasureRootOccurrenceEnrollment original, string mode)
    {
        InteractionOccurrenceIdentity identity = original.Binding.Identity;
        return mode switch
        {
            "different-owner-aggregate" => original with { Binding = original.Binding with { Identity = identity with { Owner = new AggregateIdentity("tenant-a", "conversations", "other-directory") } } },
            "different-owner-tenant" => original with { Binding = original.Binding with { Identity = identity with { Owner = new AggregateIdentity("tenant-b", "conversations", "directory") } } },
            "different-sequence" => original with { Binding = original.Binding with { Identity = identity with { Sequence = identity.Sequence + 1 } } },
            "different-payload-kind" => original with { Binding = original.Binding with { Identity = identity with { Kind = PayloadProtectionPayloadKind.Snapshot } } },
            "different-payload-type" => original with { Binding = original.Binding with { Identity = identity with { PayloadTypeId = "Other.Type" } } },
            "different-key-reference" => original with { Binding = original.Binding with { KeyReference = AlternateKeyReference } },
            "cross-tenant-target" => original with { Binding = original.Binding with { Identity = identity with { Target = identity.Target with { TenantId = "tenant-b" } } } },
            "cross-tenant-root-identity" => original with { RootIdentity = original.RootIdentity with { TenantId = "tenant-b" } },
            "mismatched-root-store-target" => original with { RootIdentity = original.RootIdentity with { StoreTarget = "other-store" } },
            "mismatched-root-object-id" => original with { RootIdentity = original.RootIdentity with { ObjectId = "other-interaction" } },
            "mismatched-root-purpose" => original with { RootIdentity = original.RootIdentity with { Purpose = PlatformKeyPurpose.DigestKey } },
            "cross-tenant-digest-key" => original with { Digest = original.Digest with { InventoryKey = original.Digest.InventoryKey with { TenantId = "tenant-b" } } },
            "non-canonical-operation-id" => original with { Binding = original.Binding with { OperationId = "not-a-ulid" } },
            "zero-lifecycle-epoch" => original with { Binding = original.Binding with { LifecycleEpoch = 0 } },
            "blank-registry-epoch" => original with { RegistryEpoch = "   " },
            "null-response" => null,
            _ => throw new InvalidOperationException("Unknown enrollment mutation mode: " + mode),
        };
    }

    private static byte[] CreateSkeletonBytes(string format, string layout, ProtectionTarget target)
        => JsonSerializer.SerializeToUtf8Bytes(new { Format = format, Layout = layout, Target = target });

    private static byte[]? MutateSkeleton(ProtectionTarget target, string mode)
        => mode switch
        {
            "null-bytes" => null,
            "empty-bytes" => [],
            "invalid-json" => Encoding.UTF8.GetBytes("{not-json"),
            "wrong-format" => CreateSkeletonBytes("hexalith-legacy-v0", "opaque", target),
            "wrong-layout" => CreateSkeletonBytes("hexalith-whole-snapshot-replay-v1", "plaintext", target),
            "camel-case-skeleton" => JsonSerializer.SerializeToUtf8Bytes(new { format = "hexalith-whole-snapshot-replay-v1", layout = "opaque", target }),
            "unmapped-extra-field" => JsonSerializer.SerializeToUtf8Bytes(new { Format = "hexalith-whole-snapshot-replay-v1", Layout = "opaque", Target = target, Leaked = "secret" }),
            "cross-tenant-target" => CreateSkeletonBytes("hexalith-whole-snapshot-replay-v1", "opaque", target with { TenantId = "tenant-b" }),
            "different-interaction-target" => CreateSkeletonBytes("hexalith-whole-snapshot-replay-v1", "opaque", target with { AgentInteractionId = "interaction-b" }),
            "different-alias-target" => CreateSkeletonBytes("hexalith-whole-snapshot-replay-v1", "opaque", target with { TargetProtectionKeyAlias = "alias-b" }),
            _ => throw new InvalidOperationException("Unknown skeleton mutation mode: " + mode),
        };

    private static ReceivingAuthorityFixture CreateReceiver(string method, Func<string, JsonElement, object?> responseFactory)
    {
        IIndependentOwnerOperationHandler handler = Substitute.For<IIndependentOwnerOperationHandler>();
        handler.Methods.Returns(new HashSet<string>(StringComparer.Ordinal) { method });
        handler.IsReadOnly(method).Returns(true);
        handler.RequiresCurrentResultAdmission(method).Returns(true);
        handler.HandleAsync(
            method,
            Arg.Any<JsonElement>(),
            Arg.Any<IndependentCallerGrant>(),
            Arg.Any<IndependentAuthorityState>(),
            Arg.Any<CancellationToken>())
            .Returns(call => responseFactory(call.ArgAt<string>(0), call.ArgAt<JsonElement>(1)));

        var receiver = new ReceivingAuthorityFixture("erc-owner", handlers: [handler]);
        receiver.State = receiver.State with
        {
            Callers = [receiver.State.Callers[0] with { ScopeReference = "tenant-a|erc", Methods = [method] }],
        };
        return receiver;
    }
}
