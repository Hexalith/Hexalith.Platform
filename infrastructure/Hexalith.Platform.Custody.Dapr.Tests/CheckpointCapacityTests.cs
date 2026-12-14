using Hexalith.EventStore.Contracts.Security;
using Hexalith.Platform.Custody;
using Hexalith.Platform.Custody.Dapr;
using Hexalith.Platform.Secrets.Runtime;

internal static class CheckpointCapacityTests
{
    internal static async Task Run()
    {
        using var fixture = new Fixture();
        var registrations = Enumerable.Range(0, 1000).Select(i => new CustodyKeyRegistration(
            new("tenant", i.ToString("D4") + new string('<', 2040), PlatformKeyPurpose.InteractionRootDek,
                new string('>', 2048), "v1", "lifecycle", "store", "contract"),
            "wrap-" + i, 0, "kek", "opaque-" + i, "receipt-" + i)).ToArray();
        var manifest = fixture.Manifest(registrations);
        if (!CustodyBindingContract.Validate(manifest) || CustodyBindingContract.Encode(manifest).Length < 23 * 1024 * 1024)
            throw new Exception("Maximum legal manifest fixture lost the original public bounds.");
        var checkpoint = fixture.Store.State.Checkpoint with {
            Cycle = new("destroy", manifest, "e1", null, CyclePhase.Reserved, ["e2"], [], null, null),
            Originals = new() { ["destroy"] = new(manifest.Envelope.RequestDigest, "destroy-manifest", null, manifest) },
            Registrations = registrations.ToDictionary(r => r.OpaqueWrappedKeyReference, r => new StoredRegistration(r,
                new(r.Identity, r.KekVersion, r.OpaqueWrappedKeyReference, "generation", new byte[12], [1], new byte[16]), [1], "e1")),
        };
        if (CustodyJson.Bytes(checkpoint).Length <= 32 * 1024 * 1024)
            throw new Exception("Manifest fixture does not reproduce the duplicate-payload capacity defect.");
        int before = fixture.Store.Objects.Count;
        byte[] index = await CheckpointArchive.EncodeAsync(checkpoint, fixture.Store.PutImmutableAsync, default).ConfigureAwait(false);
        if (index.Length >= 32 * 1024 * 1024 - fixture.Profile.CompletionReserveBytes || fixture.Store.Objects.Count != before + 1001)
            throw new Exception("Complete manifest was duplicated or did not fit the unchanged current-index cap.");
        var restored = await CheckpointArchive.DecodeAsync(index, fixture.Store.ReadImmutableAsync, default).ConfigureAwait(false);
        if (restored.Cycle!.Manifest.Manifest!.Original.Targets.Count != 1000
            || !CustodyJson.Bytes(restored.Cycle.Manifest).AsSpan().SequenceEqual(CustodyJson.Bytes(manifest)))
            throw new Exception("Complete original manifest changed across archive recovery.");
        byte[] target = new byte[RecoverableAnchoredState.MaximumPendingBytes];
        target[0] = 1; target[^1] = 2;
        var transition = new AnchoredStateTransition(fixture.OwnerScope, 0, 1, Fixture.Digest, CustodyJson.Hash(target), target);
        var transitionRequest = fixture.Request("admit-transition", transition: transition);
        if (!CustodyBindingContract.Validate(transitionRequest)) throw new Exception("Maximum legal transition rejected.");
        checkpoint = fixture.Store.State.Checkpoint with { Anchors = new() { [fixture.OwnerScope] = new(0, Fixture.Digest, transition, "admit") } };
        index = await CheckpointArchive.EncodeAsync(checkpoint, fixture.Store.PutImmutableAsync, default).ConfigureAwait(false);
        if (index.Length >= 32 * 1024 * 1024 - fixture.Profile.CompletionReserveBytes)
            throw new Exception("Maximum transition cannot fit the unchanged current-index cap.");
        restored = await CheckpointArchive.DecodeAsync(index, fixture.Store.ReadImmutableAsync, default).ConfigureAwait(false);
        if (!restored.Anchors[fixture.OwnerScope].Admitted!.TargetBytes.AsSpan().SequenceEqual(target))
            throw new Exception("Exact admitted transition bytes changed across archive recovery.");
        var archived = CustodyJson.Read<CheckpointArchiveV1>(index);
        var original = archived.Payloads.Single().Object;
        fixture.Store.Objects[original.Key][0] ^= 1;
        bool tamperedRejected = false;
        try { await CheckpointArchive.DecodeAsync(index, fixture.Store.ReadImmutableAsync, default).ConfigureAwait(false); }
        catch (AuthorityUnavailableException) { tamperedRejected = true; }
        if (!tamperedRejected) throw new Exception("Changed immutable payload revived a checkpoint.");

        await AssertAggregatePayloadBudgetAsync(fixture, archived).ConfigureAwait(false);
    }

    private static async Task AssertAggregatePayloadBudgetAsync(Fixture fixture, CheckpointArchiveV1 validArchive)
    {
        int maxSingle = CustodyBindingContract.MaximumOriginalBytes;
        long maxAggregate = CheckpointArchive.MaximumAggregatePayloadBytes;
        if (maxAggregate != 256L * 1024 * 1024 || maxAggregate % maxSingle != 0)
            throw new Exception("Unexpected aggregate checkpoint payload budget constant.");
        int fullSlots = checked((int)(maxAggregate / maxSingle));

        static ObjectVersion Version(string id, int bytes)
            => new($"journal/{id}", $"v-{id}", Fixture.Digest, bytes, DateTimeOffset.MaxValue);

        static async Task AssertDecodeRefusedWithoutReadsAsync(CheckpointArchiveV1 archive, string label)
        {
            byte[] encoded = CustodyJson.Bytes(archive);
            int reads = 0;
            try
            {
                await CheckpointArchive.DecodeAsync(encoded, (_, _) => {
                    Interlocked.Increment(ref reads);
                    return Task.FromResult(Array.Empty<byte>());
                }, default).ConfigureAwait(false);
            }
            catch (AuthorityUnavailableException)
            {
                if (reads != 0) throw new Exception($"{label}: payload reader was invoked {reads} time(s) before refusal.");
                return;
            }
            throw new Exception($"{label}: oversized checkpoint archive was not refused.");
        }

        // 1. Distinct payload bytes exceed MaximumAggregatePayloadBytes by 1 byte -> fail before any read().
        var distinctOverBudget = Enumerable.Range(0, fullSlots)
            .Select(i => new CheckpointPayload("registration", $"d-{i}", Version($"d-{i}", maxSingle)))
            .Append(new CheckpointPayload("registration", "d-extra", Version("d-extra", 1)))
            .ToArray();
        await AssertDecodeRefusedWithoutReadsAsync(validArchive with { Payloads = distinctOverBudget }, "distinct-over-budget").ConfigureAwait(false);

        // 2. Distinct payload bytes fit (64 MiB), but expanded payload bytes exceed 256 MiB (5 * 64 MiB = 320 MiB) -> fail before any read().
        var sharedObject = Version("shared", maxSingle);
        var expandedOverBudget = Enumerable.Range(0, fullSlots + 1)
            .Select(i => new CheckpointPayload("registration", $"e-{i}", sharedObject))
            .ToArray();
        await AssertDecodeRefusedWithoutReadsAsync(validArchive with { Payloads = expandedOverBudget }, "expanded-over-budget").ConfigureAwait(false);

        // 3. Invalid per-payload size on a later payload fails preflight before any read().
        var invalidSecondPayload = new[] {
            new CheckpointPayload("registration", "ok-0", Version("ok-0", 16)),
            new CheckpointPayload("registration", "bad-1", Version("bad-1", maxSingle + 1)),
        };
        await AssertDecodeRefusedWithoutReadsAsync(validArchive with { Payloads = invalidSecondPayload }, "invalid-second-payload").ConfigureAwait(false);

        // 4. Exact aggregate budget (256 MiB) passes preflight and reaches read().
        var exactBudget = Enumerable.Range(0, fullSlots)
            .Select(i => new CheckpointPayload("registration", $"b-{i}", Version($"b-{i}", maxSingle)))
            .ToArray();
        int exactReads = 0;
        bool reachedReader = false;
        try
        {
            await CheckpointArchive.DecodeAsync(CustodyJson.Bytes(validArchive with { Payloads = exactBudget }), (_, _) => {
                Interlocked.Increment(ref exactReads);
                throw new InvalidOperationException("preflight-passed");
            }, default).ConfigureAwait(false);
        }
        catch (InvalidOperationException ex) when (ex.Message == "preflight-passed")
        {
            reachedReader = true;
        }
        if (!reachedReader || exactReads == 0)
            throw new Exception("Exact aggregate payload budget boundary did not pass preflight.");

        // 5. Prepare / EncodeAsync refuses checkpoints exceeding the aggregate budget before any immutable writes
        //    (both aliased expanded-over-budget and distinct-over-budget).
        byte[] largeTarget = new byte[RecoverableAnchoredState.MaximumPendingBytes];
        largeTarget[0] = 3;
        largeTarget[^1] = 4;
        string largeDigest = CustodyJson.Hash(largeTarget);
        var baseTransition = new AnchoredStateTransition("owner-0", 0, 1, Fixture.Digest, largeDigest, largeTarget);
        int singleTransitionBytes = CustodyJson.Bytes(baseTransition).Length;
        int overBudgetCount = checked((int)(maxAggregate / singleTransitionBytes)) + 1;

        var aliasedCheckpoint = fixture.Store.State.Checkpoint with {
            Anchors = Enumerable.Range(0, overBudgetCount)
                .ToDictionary(i => $"owner-{i}", _ => new Anchor(0, Fixture.Digest, baseTransition, "admit"), StringComparer.Ordinal),
        };
        await AssertEncodeRefusedWithoutWritesAsync(aliasedCheckpoint, "prepare-expanded-over-budget").ConfigureAwait(false);

        var distinctCheckpoint = fixture.Store.State.Checkpoint with {
            Anchors = Enumerable.Range(0, overBudgetCount)
                .ToDictionary(
                    i => $"owner-{i}",
                    i => new Anchor(0, Fixture.Digest, new AnchoredStateTransition($"owner-{i}", 0, 1, Fixture.Digest, largeDigest, largeTarget), "admit"),
                    StringComparer.Ordinal),
        };
        await AssertEncodeRefusedWithoutWritesAsync(distinctCheckpoint, "prepare-distinct-over-budget").ConfigureAwait(false);
    }

    private static async Task AssertEncodeRefusedWithoutWritesAsync(Checkpoint checkpoint, string label)
    {
        int writes = 0;
        try
        {
            await CheckpointArchive.EncodeAsync(checkpoint, (_, _, _) => {
                Interlocked.Increment(ref writes);
                throw new Exception($"{label}: immutable write was invoked after budget exhaustion.");
            }, default).ConfigureAwait(false);
        }
        catch (AuthorityUnavailableException)
        {
            if (writes != 0) throw new Exception($"{label}: immutable write ran {writes} time(s) before refusal.");
            return;
        }
        throw new Exception($"{label}: oversized checkpoint was prepared without refusal.");
    }
}
