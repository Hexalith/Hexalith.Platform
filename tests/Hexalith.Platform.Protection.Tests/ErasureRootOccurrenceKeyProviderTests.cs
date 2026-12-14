using Hexalith.EventStore.Contracts.Security;
using Hexalith.EventStore.PayloadProtection;
using Hexalith.Platform.Custody;
using Shouldly;

namespace Hexalith.Platform.Protection.Tests;

public sealed class ErasureRootOccurrenceKeyProviderTests
{
    private static CancellationToken Token => TestContext.Current.CancellationToken;

    private static async Task<ErasureRootOccurrenceEnrollment> PrepareLeasedOccurrenceAsync(ErasureRootEngineFixture fixture, CancellationToken token)
    {
        var enrollment = fixture.Enroll();
        var identity = enrollment.Binding.Identity;
        var resolved = await fixture.Bindings.ResolveAsync(identity.Owner, ErasureRootOccurrenceBindings.Occurrence(identity), identity.Target, true, token);
        resolved.ShouldBe(enrollment.Binding);
        var request = new InteractionOccurrenceRequest(identity, enrollment.Binding.DigestKeyVersion, new string('a', 64), enrollment.Binding.ReservationAttemptOrdinal, enrollment.Binding.KeyReference);
        var reserved = await fixture.Registry.ReserveAsync(request, token);
        reserved.Status.ShouldBe(InteractionOccurrenceReservationStatus.Reserved);
        (await fixture.Keys.AcquireEncryptionLeaseAsync(reserved.Record!, token)).ShouldBeTrue();
        return enrollment;
    }

    private static DeletionBatchConsumptionRequest EraseRequest(ProtectionTarget target, string batchId)
    {
        var targets = new[] { target };
        return new DeletionBatchConsumptionRequest(
            new("issuer", "audience", target.TenantId, "deletion", "seal", "accepted", 0, batchId, DeletionBatchCapabilityIdentity.TargetManifestDigest(targets), "guard", 1, 1, 1, "key-1"),
            "fixture-signature", 1, "dispatch", 2, targets);
    }

    [Fact]
    public async Task InFlightOverlappingWriteUnwrapDoesNotCollideInCustodyOrStrandHolder()
    {
        using var fixture = new ErasureRootEngineFixture();
        var enrollment = await PrepareLeasedOccurrenceAsync(fixture, Token);
        var identity = enrollment.Binding.Identity;
        string keyReference = enrollment.Binding.KeyReference;
        string expectedHolderId = "erc-write:" + ErasureRootCustody.Hash(new { identity, keyReference });

        var unwrapEntered = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var allowUnwrapFinish = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var gatedStore = new GatedDecryptStore(fixture.Store, unwrapEntered, allowUnwrapFinish);
        var countingAuth = new CountingAuthorization(fixture.Permissions);
        var custody = new ErasureRootCustody(gatedStore, fixture.Custody.Installation, countingAuth);
        var bindings = new ErasureRootOccurrenceBindings(custody, countingAuth, fixture.Source, fixture.Digests);
        var keys = new ErasureRootOccurrenceKeyProvider(custody, bindings, fixture.Registry, fixture.Digests, countingAuth);
        var manifests = new ErasureRootManifestProvider(custody, keys);

        var firstTask = Task.Run(() => keys.ResolveRootAsync(identity, keyReference, true, Token), Token);
        await unwrapEntered.Task.WaitAsync(TimeSpan.FromSeconds(5), Token);

        // Overlapping write unwrap while the first is in flight must be rejected before custody UnwrapAsync.
        var second = await keys.ResolveRootAsync(identity, keyReference, true, Token);
        second.ShouldBeNull();
        gatedStore.DecryptCalls.ShouldBe(1);
        countingAuth.UnwrapCalls.ShouldBe(1);

        allowUnwrapFinish.TrySetResult();
        var first = await firstTask;
        first.ShouldNotBeNull();
        keys.HasPendingUses.ShouldBeTrue();
        (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Holders.ShouldBe([expectedHolderId]);

        // Another overlapping write unwrap while the first use is live must also refuse without entering custody.
        int unwrapsAfterFirst = countingAuth.UnwrapCalls;
        (await keys.ResolveRootAsync(identity, keyReference, true, Token)).ShouldBeNull();
        countingAuth.UnwrapCalls.ShouldBe(unwrapsAfterFirst);
        gatedStore.DecryptCalls.ShouldBe(1);

        first.Dispose();
        (await keys.CompleteDisposedUsesAsync(Token)).ShouldBe(1);
        keys.HasPendingUses.ShouldBeFalse();
        keys.CompletionDiagnostics.Read().OutstandingCount.ShouldBe(0);
        (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Holders.ShouldBeEmpty();

        // A post-completion retry is durably refused by custody and leaves zero active holders.
        (await keys.ResolveRootAsync(identity, keyReference, true, Token)).ShouldBeNull();
        (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Holders.ShouldBeEmpty();
        (await manifests.ConsumeAsync(EraseRequest(identity.Target, "batch-in-flight"), "reservation", Token)).State.ShouldBe(DeletionManifestProviderState.Consumed);
    }

    [Fact]
    public async Task ConcurrentWriteUnwrapsAcrossParallelTasksCommitOneHolderAndAllowErasureAfterCompletion()
    {
        using var fixture = new ErasureRootEngineFixture();
        var enrollment = await PrepareLeasedOccurrenceAsync(fixture, Token);
        var identity = enrollment.Binding.Identity;
        string keyReference = enrollment.Binding.KeyReference;
        string expectedHolderId = "erc-write:" + ErasureRootCustody.Hash(new { identity, keyReference });

        var startGate = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var tasks = Enumerable.Range(0, 8)
            .Select(_ => Task.Run(async () =>
            {
                await startGate.Task.ConfigureAwait(false);
                return await fixture.Keys.ResolveRootAsync(identity, keyReference, true, Token).ConfigureAwait(false);
            }, Token))
            .ToArray();
        startGate.TrySetResult();

        var results = await Task.WhenAll(tasks);
        var winners = results.Where(result => result is not null).ToArray();
        winners.Length.ShouldBe(1);
        fixture.Keys.HasPendingUses.ShouldBeTrue();
        (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Holders.ShouldBe([expectedHolderId]);

        winners[0]!.Dispose();
        (await fixture.Keys.CompleteDisposedUsesAsync(Token)).ShouldBe(1);
        fixture.Keys.HasPendingUses.ShouldBeFalse();
        fixture.Keys.CompletionDiagnostics.Read().OutstandingCount.ShouldBe(0);
        (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Holders.ShouldBeEmpty();
        (await fixture.Manifests.ConsumeAsync(EraseRequest(identity.Target, "batch-parallel"), "reservation", Token)).State.ShouldBe(DeletionManifestProviderState.Consumed);
    }

    [Fact]
    public async Task ConcurrentWriteUnwrapsAcrossTwoProvidersNeverStrandLoserAndAllowErasure()
    {
        using var fixture = new ErasureRootEngineFixture();
        var enrollment = await PrepareLeasedOccurrenceAsync(fixture, Token);
        var identity = enrollment.Binding.Identity;
        string keyReference = enrollment.Binding.KeyReference;

        var secondCustody = new ErasureRootCustody(fixture.Store, fixture.Custody.Installation, fixture.Permissions);
        var secondBindings = new ErasureRootOccurrenceBindings(secondCustody, fixture.Permissions, fixture.Source, fixture.Digests);
        var secondKeys = new ErasureRootOccurrenceKeyProvider(secondCustody, secondBindings, fixture.Registry, fixture.Digests, fixture.Permissions);

        var startGate = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var firstTask = Task.Run(async () => { await startGate.Task.ConfigureAwait(false); return await fixture.Keys.ResolveRootAsync(identity, keyReference, true, Token).ConfigureAwait(false); }, Token);
        var secondTask = Task.Run(async () => { await startGate.Task.ConfigureAwait(false); return await secondKeys.ResolveRootAsync(identity, keyReference, true, Token).ConfigureAwait(false); }, Token);
        startGate.TrySetResult();

        var first = await firstTask;
        var second = await secondTask;
        (first is not null ^ second is not null).ShouldBeTrue();

        var winner = first ?? second!;
        var winnerKeys = first is not null ? fixture.Keys : secondKeys;
        var loserKeys = first is not null ? secondKeys : fixture.Keys;

        loserKeys.HasPendingUses.ShouldBeFalse();
        winner.Dispose();
        (await winnerKeys.CompleteDisposedUsesAsync(Token)).ShouldBe(1);
        (await loserKeys.CompleteDisposedUsesAsync(Token)).ShouldBe(0);
        winnerKeys.HasPendingUses.ShouldBeFalse();
        loserKeys.HasPendingUses.ShouldBeFalse();
        (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Holders.ShouldBeEmpty();
        (await fixture.Manifests.ConsumeAsync(EraseRequest(identity.Target, "batch-two-providers"), "reservation", Token)).State.ShouldBe(DeletionManifestProviderState.Consumed);
    }

    [Fact]
    public async Task FailedWriteUnwrapReleasesInFlightReservationSoSubsequentRetrySucceeds()
    {
        using var fixture = new ErasureRootEngineFixture();
        var enrollment = await PrepareLeasedOccurrenceAsync(fixture, Token);
        var identity = enrollment.Binding.Identity;
        string keyReference = enrollment.Binding.KeyReference;

        fixture.Store.Failure = "decrypt";
        (await fixture.Keys.ResolveRootAsync(identity, keyReference, true, Token)).ShouldBeNull();
        fixture.Keys.HasPendingUses.ShouldBeFalse();
        (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Holders.ShouldBeEmpty();

        using var retried = await fixture.Keys.ResolveRootAsync(identity, keyReference, true, Token);
        retried.ShouldNotBeNull();
        retried.Dispose();
        (await fixture.Keys.CompleteDisposedUsesAsync(Token)).ShouldBe(1);
        fixture.Keys.HasPendingUses.ShouldBeFalse();
        (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Holders.ShouldBeEmpty();
    }

    [Fact]
    public async Task TryAddCollisionRetiresDuplicateUnwrappedHolderImmediatelyAndZeroesBuffer()
    {
        using var fixture = new ErasureRootEngineFixture();
        var enrollment = await PrepareLeasedOccurrenceAsync(fixture, Token);
        var identity = enrollment.Binding.Identity;
        string keyReference = enrollment.Binding.KeyReference;
        string writeHolderId = "erc-write:" + ErasureRootCustody.Hash(new { identity, keyReference });

        var winner = await fixture.Keys.ResolveRootAsync(identity, keyReference, true, Token);
        winner.ShouldNotBeNull();

        var registration = (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Registration;
        var duplicate = await fixture.Custody.UnwrapAsync(registration, "erc-write:collision-probe", Token);
        duplicate.ShouldNotBeNull();
        (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Holders.Length.ShouldBe(2);

        (await fixture.Keys.TrackOrRetireAsync(identity, registration, writeHolderId, duplicate)).ShouldBeNull();
        duplicate.IsDisposed.ShouldBeTrue();
        duplicate.Bytes.ShouldAllBe(value => value == 0);
        fixture.Keys.CompletionDiagnostics.Read().OutstandingCount.ShouldBe(0);
        (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Holders.ShouldBe([writeHolderId]);

        winner.Dispose();
        (await fixture.Keys.CompleteDisposedUsesAsync(Token)).ShouldBe(1);
        fixture.Keys.HasPendingUses.ShouldBeFalse();
        (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Holders.ShouldBeEmpty();
        (await fixture.Manifests.ConsumeAsync(EraseRequest(identity.Target, "batch-collision-immediate"), "reservation", Token)).State.ShouldBe(DeletionManifestProviderState.Consumed);
    }

    [Fact]
    public async Task TryAddCollisionUnderTransientCompletionDenialRetainsHolderUntilCompleteDisposedUsesRecovers()
    {
        using var fixture = new ErasureRootEngineFixture();
        var enrollment = await PrepareLeasedOccurrenceAsync(fixture, Token);
        var identity = enrollment.Binding.Identity;
        string keyReference = enrollment.Binding.KeyReference;
        string writeHolderId = "erc-write:" + ErasureRootCustody.Hash(new { identity, keyReference });

        var winner = await fixture.Keys.ResolveRootAsync(identity, keyReference, true, Token);
        winner.ShouldNotBeNull();

        var registration = (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Registration;
        var duplicate = await fixture.Custody.UnwrapAsync(registration, "erc-write:collision-retry", Token);
        duplicate.ShouldNotBeNull();

        fixture.Permissions.DeniedOperations.Add("CompleteRootHolder");
        (await fixture.Keys.TrackOrRetireAsync(identity, registration, writeHolderId, duplicate)).ShouldBeNull();
        duplicate.IsDisposed.ShouldBeTrue();
        duplicate.Bytes.ShouldAllBe(value => value == 0);
        fixture.Keys.HasPendingUses.ShouldBeTrue();
        fixture.Keys.CompletionDiagnostics.Read().OutstandingCount.ShouldBe(1);
        fixture.Keys.CompletionDiagnostics.Read().FailureClass.ShouldBe("RefusedOrUnavailable");
        (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Holders.Length.ShouldBe(2);

        // Once completion authorization recovers, CompleteDisposedUsesAsync retires the duplicate even while the winner is still live.
        fixture.Permissions.DeniedOperations.Remove("CompleteRootHolder");
        (await fixture.Keys.CompleteDisposedUsesAsync(Token)).ShouldBe(1);
        fixture.Keys.CompletionDiagnostics.Read().OutstandingCount.ShouldBe(0);
        fixture.Keys.HasPendingUses.ShouldBeTrue();
        (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Holders.ShouldBe([writeHolderId]);

        winner.Dispose();
        (await fixture.Keys.CompleteDisposedUsesAsync(Token)).ShouldBe(1);
        fixture.Keys.HasPendingUses.ShouldBeFalse();
        fixture.Keys.CompletionDiagnostics.Read().OutstandingCount.ShouldBe(0);
        (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Holders.ShouldBeEmpty();
        (await fixture.Manifests.ConsumeAsync(EraseRequest(identity.Target, "batch-collision-retry"), "reservation", Token)).State.ShouldBe(DeletionManifestProviderState.Consumed);
    }

    [Fact]
    public async Task ConcurrentCompleteDisposedUsesAsyncDoesNotDoubleCountOrLeakDiagnostics()
    {
        using var fixture = new ErasureRootEngineFixture();
        var enrollment = await PrepareLeasedOccurrenceAsync(fixture, Token);
        var identity = enrollment.Binding.Identity;

        var use = await fixture.Keys.ResolveRootAsync(identity, enrollment.Binding.KeyReference, true, Token);
        use.ShouldNotBeNull();
        use.Dispose();

        var startGate = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var tasks = Enumerable.Range(0, 4)
            .Select(_ => Task.Run(async () =>
            {
                await startGate.Task.ConfigureAwait(false);
                return await fixture.Keys.CompleteDisposedUsesAsync(Token).ConfigureAwait(false);
            }, Token))
            .ToArray();
        startGate.TrySetResult();

        var counts = await Task.WhenAll(tasks);
        counts.Sum().ShouldBe(1);
        fixture.Keys.HasPendingUses.ShouldBeFalse();
        fixture.Keys.CompletionDiagnostics.Read().OutstandingCount.ShouldBe(0);
        fixture.Keys.CompletionDiagnostics.Read().FailureClass.ShouldBe("None");
        (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Holders.ShouldBeEmpty();
    }

    [Fact]
    public async Task ConcurrentReadUnwrapsUseDistinctHoldersAndRetireCleanly()
    {
        using var fixture = new ErasureRootEngineFixture();
        var enrollment = await PrepareLeasedOccurrenceAsync(fixture, Token);
        var identity = enrollment.Binding.Identity;
        string keyReference = enrollment.Binding.KeyReference;

        var startGate = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var tasks = Enumerable.Range(0, 4)
            .Select(_ => Task.Run(async () =>
            {
                await startGate.Task.ConfigureAwait(false);
                return await fixture.Keys.ResolveRootAsync(identity, keyReference, false, Token).ConfigureAwait(false);
            }, Token))
            .ToArray();
        startGate.TrySetResult();

        var reads = await Task.WhenAll(tasks);
        reads.ShouldAllBe(read => read != null);
        fixture.Keys.HasPendingUses.ShouldBeTrue();
        (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Holders.Length.ShouldBe(4);

        foreach (var read in reads) { read!.Dispose(); }
        (await fixture.Keys.CompleteDisposedUsesAsync(Token)).ShouldBe(4);
        fixture.Keys.HasPendingUses.ShouldBeFalse();
        fixture.Keys.CompletionDiagnostics.Read().OutstandingCount.ShouldBe(0);
        (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Holders.ShouldBeEmpty();
        (await fixture.Manifests.ConsumeAsync(EraseRequest(identity.Target, "batch-concurrent-reads"), "reservation", Token)).State.ShouldBe(DeletionManifestProviderState.Consumed);
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public async Task CanceledCompleteDisposedUsesAsyncCleansDiagnosticsWhenConcurrentDrainerCompletesHolder(bool untracked)
    {
        using var fixture = new ErasureRootEngineFixture();
        var enrollment = await PrepareLeasedOccurrenceAsync(fixture, Token);
        var identity = enrollment.Binding.Identity;
        string keyReference = enrollment.Binding.KeyReference;
        string writeHolderId = "erc-write:" + ErasureRootCustody.Hash(new { identity, keyReference });

        var entered = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var proceed = new TaskCompletionSource<bool>(TaskCreationOptions.RunContinuationsAsynchronously);
        var gatedAuth = new GatedCompleteAuthorization(fixture.Permissions, entered, proceed);
        var custody = new ErasureRootCustody(fixture.Store, fixture.Custody.Installation, gatedAuth);
        var bindings = new ErasureRootOccurrenceBindings(custody, gatedAuth, fixture.Source, fixture.Digests);
        var keys = new ErasureRootOccurrenceKeyProvider(custody, bindings, fixture.Registry, fixture.Digests, gatedAuth);

        var winner = await keys.ResolveRootAsync(identity, keyReference, true, Token);
        winner.ShouldNotBeNull();

        if (untracked)
        {
            var registration = (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Registration;
            var duplicate = await custody.UnwrapAsync(registration, "erc-write:cancel-race", Token);
            duplicate.ShouldNotBeNull();
            fixture.Permissions.DeniedOperations.Add("CompleteRootHolder");
            (await keys.TrackOrRetireAsync(identity, registration, writeHolderId, duplicate)).ShouldBeNull();
            fixture.Permissions.DeniedOperations.Remove("CompleteRootHolder");
        }
        else
        {
            winner.Dispose();
        }

        // First: cancellation while the holder is still pending keeps diagnostics tracking it.
        using (var preCanceled = new CancellationTokenSource())
        {
            await preCanceled.CancelAsync();
            await Should.ThrowAsync<OperationCanceledException>(() => keys.CompleteDisposedUsesAsync(preCanceled.Token));
        }
        keys.CompletionDiagnostics.Read().OutstandingCount.ShouldBe(1);

        // Second: a drainer pauses inside CompleteHolderAsync while a second drainer completes and removes the holder,
        // then the paused drainer cancels and throws OperationCanceledException.
        gatedAuth.Arm();
        using var drainerCts = CancellationTokenSource.CreateLinkedTokenSource(Token);
        var canceledDrainer = Task.Run(() => keys.CompleteDisposedUsesAsync(drainerCts.Token), Token);
        await entered.Task.WaitAsync(TimeSpan.FromSeconds(5), Token);

        (await keys.CompleteDisposedUsesAsync(Token)).ShouldBe(1);
        await drainerCts.CancelAsync();
        await Should.ThrowAsync<OperationCanceledException>(() => canceledDrainer);

        keys.CompletionDiagnostics.Read().OutstandingCount.ShouldBe(0);
        keys.CompletionDiagnostics.Read().FailureClass.ShouldBe("None");

        if (untracked)
        {
            winner.Dispose();
            (await keys.CompleteDisposedUsesAsync(Token)).ShouldBe(1);
        }

        keys.HasPendingUses.ShouldBeFalse();
        keys.CompletionDiagnostics.Read().OutstandingCount.ShouldBe(0);
        (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Holders.ShouldBeEmpty();
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public async Task TryCompleteUntrackedHolderCleansDiagnosticsWhenConcurrentDrainerCompletesBeforeRefusalOrFailure(bool throwException)
    {
        using var fixture = new ErasureRootEngineFixture();
        var enrollment = await PrepareLeasedOccurrenceAsync(fixture, Token);
        var identity = enrollment.Binding.Identity;
        string keyReference = enrollment.Binding.KeyReference;
        string writeHolderId = "erc-write:" + ErasureRootCustody.Hash(new { identity, keyReference });

        var entered = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var proceed = new TaskCompletionSource<bool>(TaskCreationOptions.RunContinuationsAsynchronously);
        var gatedAuth = new GatedCompleteAuthorization(fixture.Permissions, entered, proceed);
        var custody = new ErasureRootCustody(fixture.Store, fixture.Custody.Installation, gatedAuth);
        var bindings = new ErasureRootOccurrenceBindings(custody, gatedAuth, fixture.Source, fixture.Digests);
        var keys = new ErasureRootOccurrenceKeyProvider(custody, bindings, fixture.Registry, fixture.Digests, gatedAuth);

        var winner = await keys.ResolveRootAsync(identity, keyReference, true, Token);
        winner.ShouldNotBeNull();
        var registration = (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Registration;
        var duplicate = await custody.UnwrapAsync(registration, "erc-write:untracked-race", Token);
        duplicate.ShouldNotBeNull();

        gatedAuth.Arm();
        var trackTask = Task.Run(() => keys.TrackOrRetireAsync(identity, registration, writeHolderId, duplicate), Token);
        await entered.Task.WaitAsync(TimeSpan.FromSeconds(5), Token);

        // Concurrent drainer completes and removes the untracked holder before TryCompleteUntrackedHolderAsync resumes.
        (await keys.CompleteDisposedUsesAsync(Token)).ShouldBe(1);
        if (throwException) { proceed.TrySetException(new IOException("injected late failure")); }
        else { proceed.TrySetResult(false); }

        (await trackTask).ShouldBeNull();
        keys.CompletionDiagnostics.Read().OutstandingCount.ShouldBe(0);
        keys.CompletionDiagnostics.Read().FailureClass.ShouldBe("None");
        (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Holders.ShouldBe([writeHolderId]);

        winner.Dispose();
        (await keys.CompleteDisposedUsesAsync(Token)).ShouldBe(1);
        keys.HasPendingUses.ShouldBeFalse();
        keys.CompletionDiagnostics.Read().OutstandingCount.ShouldBe(0);
        (await fixture.Store.RetainedHeadAsync("tenant-a")).Targets.Values.Single().Holders.ShouldBeEmpty();
    }

    private sealed class GatedCompleteAuthorization(
        IErasureRootAuthorization inner,
        TaskCompletionSource entered,
        TaskCompletionSource<bool> proceed) : IErasureRootAuthorization
    {
        private int _armed;
        internal void Arm() => Volatile.Write(ref _armed, 1);
        public async Task<bool> AuthorizeAsync(string tenantId, string identity, string operation, string requestDigest, CancellationToken cancellationToken)
        {
            cancellationToken.ThrowIfCancellationRequested();
            if (operation == "CompleteRootHolder" && Interlocked.Exchange(ref _armed, 0) == 1)
            {
                entered.TrySetResult();
                return await proceed.Task.WaitAsync(cancellationToken).ConfigureAwait(false);
            }
            return await inner.AuthorizeAsync(tenantId, identity, operation, requestDigest, cancellationToken).ConfigureAwait(false);
        }
        public Task<bool> VerifyLifecycleAsync(CustodyKeyLifecycleRequest request, CancellationToken cancellationToken) => inner.VerifyLifecycleAsync(request, cancellationToken);
        public Task<bool> VerifyManifestAsync(DeletionBatchConsumptionRequest request, string reservationReceiptId, CancellationToken cancellationToken) => inner.VerifyManifestAsync(request, reservationReceiptId, cancellationToken);
        public Task<bool> VerifyTransitionPermissionAsync(AnchoredStateTransition transition, string operation, CancellationToken cancellationToken) => inner.VerifyTransitionPermissionAsync(transition, operation, cancellationToken);
        public Task<ErasureRootPermanentLossReceipt?> ReadPermanentLossAsync(string tenantId, string storeId, string enrollmentId, CancellationToken cancellationToken) => inner.ReadPermanentLossAsync(tenantId, storeId, enrollmentId, cancellationToken);
        public Task<ErasureRootPermissionEvidence?> ReadLifecycleEvidenceAsync(CustodyKeyLifecycleRequest request, CancellationToken cancellationToken) => inner.ReadLifecycleEvidenceAsync(request, cancellationToken);
        public Task<ErasureRootEffectBoundaryEvidence?> ReadEffectBoundaryAsync(string tenantId, string callDigest, string boundary, CancellationToken cancellationToken) => inner.ReadEffectBoundaryAsync(tenantId, callDigest, boundary, cancellationToken);
    }

    private sealed class GatedDecryptStore(IErasureRootStore inner, TaskCompletionSource entered, TaskCompletionSource proceed) : IErasureRootStore
    {
        private int _decryptCalls;
        internal int DecryptCalls => Volatile.Read(ref _decryptCalls);
        public Task<ErasureRootHeadSnapshot?> ReadHeadAsync(string tenantId, CancellationToken cancellationToken) => inner.ReadHeadAsync(tenantId, cancellationToken);
        public Task<bool> CompareExchangeHeadAsync(string tenantId, long version, byte[] head, CancellationToken cancellationToken) => inner.CompareExchangeHeadAsync(tenantId, version, head, cancellationToken);
        public Task<byte[]?> ReadArchiveAsync(string tenantId, string archiveId, CancellationToken cancellationToken) => inner.ReadArchiveAsync(tenantId, archiveId, cancellationToken);
        public Task<bool> CreateArchiveAsync(string tenantId, string archiveId, byte[] bytes, CancellationToken cancellationToken) => inner.CreateArchiveAsync(tenantId, archiveId, bytes, cancellationToken);
        public Task<string> EncryptAsync(string tenantId, int epoch, byte[] root, string context, CancellationToken cancellationToken) => inner.EncryptAsync(tenantId, epoch, root, context, cancellationToken);
        public async Task<byte[]> DecryptAsync(string tenantId, ErasureRootCiphertext value, CancellationToken cancellationToken)
        {
            if (Interlocked.Increment(ref _decryptCalls) == 1)
            {
                entered.TrySetResult();
                await proceed.Task.WaitAsync(cancellationToken).ConfigureAwait(false);
            }
            return await inner.DecryptAsync(tenantId, value, cancellationToken).ConfigureAwait(false);
        }
        public Task<ErasureRootNativePolicy> ReadPolicyAsync(string tenantId, CancellationToken cancellationToken) => inner.ReadPolicyAsync(tenantId, cancellationToken);
        public Task<int> ReadEpochAsync(string tenantId, CancellationToken cancellationToken) => inner.ReadEpochAsync(tenantId, cancellationToken);
        public Task RotateAsync(string tenantId, CancellationToken cancellationToken) => inner.RotateAsync(tenantId, cancellationToken);
        public Task<IReadOnlyList<string>> RewrapAsync(string tenantId, int epoch, IReadOnlyList<ErasureRootCiphertext> values, CancellationToken cancellationToken) => inner.RewrapAsync(tenantId, epoch, values, cancellationToken);
        public Task TrimAsync(string tenantId, int epoch, CancellationToken cancellationToken) => inner.TrimAsync(tenantId, epoch, cancellationToken);
        public Task<bool> VerifyTrimAsync(string tenantId, int epoch, CancellationToken cancellationToken) => inner.VerifyTrimAsync(tenantId, epoch, cancellationToken);
    }

    private sealed class CountingAuthorization(IErasureRootAuthorization inner) : IErasureRootAuthorization
    {
        private int _unwrapCalls;
        internal int UnwrapCalls => Volatile.Read(ref _unwrapCalls);
        public Task<bool> AuthorizeAsync(string tenantId, string identity, string operation, string requestDigest, CancellationToken cancellationToken)
        {
            if (operation == "UnwrapDek") { Interlocked.Increment(ref _unwrapCalls); }
            return inner.AuthorizeAsync(tenantId, identity, operation, requestDigest, cancellationToken);
        }
        public Task<bool> VerifyLifecycleAsync(CustodyKeyLifecycleRequest request, CancellationToken cancellationToken) => inner.VerifyLifecycleAsync(request, cancellationToken);
        public Task<bool> VerifyManifestAsync(DeletionBatchConsumptionRequest request, string reservationReceiptId, CancellationToken cancellationToken) => inner.VerifyManifestAsync(request, reservationReceiptId, cancellationToken);
        public Task<bool> VerifyTransitionPermissionAsync(AnchoredStateTransition transition, string operation, CancellationToken cancellationToken) => inner.VerifyTransitionPermissionAsync(transition, operation, cancellationToken);
        public Task<ErasureRootPermanentLossReceipt?> ReadPermanentLossAsync(string tenantId, string storeId, string enrollmentId, CancellationToken cancellationToken) => inner.ReadPermanentLossAsync(tenantId, storeId, enrollmentId, cancellationToken);
        public Task<ErasureRootPermissionEvidence?> ReadLifecycleEvidenceAsync(CustodyKeyLifecycleRequest request, CancellationToken cancellationToken) => inner.ReadLifecycleEvidenceAsync(request, cancellationToken);
        public Task<ErasureRootEffectBoundaryEvidence?> ReadEffectBoundaryAsync(string tenantId, string callDigest, string boundary, CancellationToken cancellationToken) => inner.ReadEffectBoundaryAsync(tenantId, callDigest, boundary, cancellationToken);
    }
}
