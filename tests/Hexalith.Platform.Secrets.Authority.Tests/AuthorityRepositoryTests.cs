using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;
using Shouldly;

namespace Hexalith.Platform.Secrets.Authority.Tests;

public sealed class AuthorityRepositoryTests
{
    [Fact]
    public async Task RestartPreservesStateAndLostResponseRetriesReturnTheOriginalReceipt()
    {
        using var fixture = new AuthorityTestState();
        AuthorityState initial = await fixture.Repository.ReadAsync(TestContext.Current.CancellationToken);
        var operation = new AuthorityAdministration("original-operation", initial.Revision, "PublishProfile", Profile: fixture.Profile);
        AuthorityReceipt original = await fixture.Repository.AdministerAsync(AuthorityTestState.Administrator, operation, fixture.Clock.Now, TestContext.Current.CancellationToken);
        using var restarted = new AuthorityRepository(fixture.DirectoryPath);
        AuthorityReceipt retried = await restarted.AdministerAsync(AuthorityTestState.Administrator, operation, fixture.Clock.Now.AddMinutes(1), TestContext.Current.CancellationToken);
        retried.ShouldBe(original);
        var state = await restarted.ReadAsync(TestContext.Current.CancellationToken);
        state.Profile.ShouldBe(fixture.Profile);
        state.Audit.Length.ShouldBe(1);
        state.Revision.ShouldBe(original.Revision);
    }

    [Fact]
    public async Task OperationIdentityRejectsChangedPayloadAndAnotherAdministrator()
    {
        using var fixture = new AuthorityTestState();
        AuthorityState initial = await fixture.Repository.ReadAsync(TestContext.Current.CancellationToken);
        var operation = new AuthorityAdministration("original-operation", initial.Revision, "PublishProfile", Profile: fixture.Profile);
        await fixture.Repository.AdministerAsync(AuthorityTestState.Administrator, operation, fixture.Clock.Now, TestContext.Current.CancellationToken);
        await Should.ThrowAsync<AuthorityConflictException>(() => fixture.Repository.AdministerAsync(AuthorityTestState.Administrator,
            operation with { Profile = fixture.Profile with { Version = "changed" } }, fixture.Clock.Now, TestContext.Current.CancellationToken));
        await Should.ThrowAsync<AuthorityConflictException>(() => fixture.Repository.AdministerAsync("another-owner", operation, fixture.Clock.Now, TestContext.Current.CancellationToken));
        (await fixture.Repository.ReadAsync(TestContext.Current.CancellationToken)).Audit.Length.ShouldBe(1);
    }

    [Fact]
    public async Task ConcurrentIndependentWritersFenceTheSameExpectedRevisionAndRetainBothOutcomes()
    {
        using var fixture = new AuthorityTestState();
        using var other = new AuthorityRepository(fixture.DirectoryPath);
        string revision = (await fixture.Repository.ReadAsync(TestContext.Current.CancellationToken)).Revision;
        var first = new AuthorityAdministration("first", revision, "PublishProfile", Profile: fixture.Profile);
        var second = new AuthorityAdministration("second", revision, "SetCaller", Caller: fixture.Enrollment);
        AuthorityReceipt[] outcomes = await Task.WhenAll(Task.Run(() => fixture.Repository.AdministerAsync(AuthorityTestState.Administrator, first, fixture.Clock.Now, TestContext.Current.CancellationToken)),
            Task.Run(() => other.AdministerAsync(AuthorityTestState.Administrator, second, fixture.Clock.Now, TestContext.Current.CancellationToken)));
        outcomes.Count(item => item.Outcome == "Applied").ShouldBe(1);
        outcomes.Count(item => item.Outcome == "RevisionConflict").ShouldBe(1);
        AuthorityState state = await fixture.Repository.ReadAsync(TestContext.Current.CancellationToken);
        state.Generation.ShouldBe(1);
        state.Audit.Length.ShouldBe(2);
        AuthorityAdministration rejected = outcomes[0].Outcome == "RevisionConflict" ? first : second;
        (await other.AdministerAsync(AuthorityTestState.Administrator, rejected, fixture.Clock.Now.AddSeconds(1), TestContext.Current.CancellationToken)).ShouldBe(outcomes.Single(item => item.Outcome == "RevisionConflict"));
    }

    [Theory]
    [InlineData("corrupt")]
    [InlineData("missing")]
    [InlineData("oversized")]
    public async Task CorruptMissingOrOversizedStorageNeverReturnsCachedOrEmptyAuthority(string mode)
    {
        using var fixture = new AuthorityTestState();
        await fixture.Seed();
        string path = Path.Combine(fixture.DirectoryPath, "authority.json");
        if (mode == "missing") { File.Delete(path); }
        else if (mode == "corrupt") { await File.WriteAllTextAsync(path, "{}", TestContext.Current.CancellationToken); }
        else { using var file = File.OpenWrite(path); file.SetLength(17 * 1024 * 1024); }
        await Should.ThrowAsync<IOException>(() => fixture.Repository.ReadAsync(TestContext.Current.CancellationToken));
        using var restarted = new AuthorityRepository(fixture.DirectoryPath);
        await Should.ThrowAsync<IOException>(() => restarted.ReadAsync(TestContext.Current.CancellationToken));
    }

    [Fact]
    public async Task DirectoryFlushFailureWithholdsUncertainOutcomeUntilRestartRecoversOriginalOperation()
    {
        using var fixture = new AuthorityTestState();
        string revision = (await fixture.Repository.ReadAsync(TestContext.Current.CancellationToken)).Revision;
        using var failing = new FailingFlushRepository(fixture.DirectoryPath);
        var operation = new AuthorityAdministration("lost-commit-response", revision, "PublishProfile", Profile: fixture.Profile);
        await Should.ThrowAsync<IOException>(() => failing.AdministerAsync(AuthorityTestState.Administrator, operation, fixture.Clock.Now, TestContext.Current.CancellationToken));
        await Should.ThrowAsync<IOException>(() => failing.ReadAsync(TestContext.Current.CancellationToken));
        using var restarted = new AuthorityRepository(fixture.DirectoryPath);
        AuthorityReceipt recovered = await restarted.AdministerAsync(AuthorityTestState.Administrator, operation, fixture.Clock.Now.AddMinutes(1), TestContext.Current.CancellationToken);
        recovered.Outcome.ShouldBe("Applied");
        (await restarted.ReadAsync(TestContext.Current.CancellationToken)).Audit.ShouldHaveSingleItem();
    }

    [Fact]
    public async Task IncompleteUnrenamedTransactionCannotBecomeCurrent()
    {
        using var fixture = new AuthorityTestState();
        await fixture.Seed();
        string original = (await fixture.Repository.ReadAsync(TestContext.Current.CancellationToken)).Revision;
        await File.WriteAllTextAsync(Path.Combine(fixture.DirectoryPath, "transaction-uncommitted.tmp"), "partial", TestContext.Current.CancellationToken);
        using var restarted = new AuthorityRepository(fixture.DirectoryPath);
        (await restarted.ReadAsync(TestContext.Current.CancellationToken)).Revision.ShouldBe(original);
    }

    [Fact]
    public async Task AuditRolloverAcrossMultipleSegmentsKeepsAuthorityBoundedAndAllowsKeyRevocation()
    {
        const int rolloverThreshold = 3200;
        using var fixture = new AuthorityTestState();
        using var repository = new AuthorityRepository(fixture.DirectoryPath, rolloverThreshold);
        var evaluator = new AuthorityEvaluator(AuthorityTestState.AppId, repository, fixture.Clock);
        var expectedReceipts = new List<AuthorityReceipt>();
        var observedArchiveHashes = new Dictionary<string, string>(StringComparer.Ordinal);
        string authorityPath = Path.Combine(fixture.DirectoryPath, "authority.json");

        expectedReceipts.Add(await ApplyAsync(repository, fixture.Clock, "seed-profile", "PublishProfile", profile: fixture.Profile));
        expectedReceipts.Add(await ApplyAsync(repository, fixture.Clock, "seed-caller", "SetCaller", caller: fixture.Enrollment));
        expectedReceipts.Add(await ApplyAsync(repository, fixture.Clock, "seed-host", "SetInventoryHost", host: fixture.Host));
        expectedReceipts.Add(await ApplyAsync(repository, fixture.Clock, "seed-key", "SetKeyStatus", key: fixture.Key));

        (await evaluator.RevocationAsync(AuthorityTestState.Caller, fixture.Query, TestContext.Current.CancellationToken)).ShouldNotBeNull();

        for (int index = 0; index < 18; index++)
        {
            fixture.Clock.Now = fixture.Clock.Now.AddSeconds(1);
            AuthorityState current = await repository.ReadAsync(TestContext.Current.CancellationToken);
            // Alternate applied key updates and revision conflicts so both outcomes roll across segments.
            string expectedRevision = index % 5 == 0 ? current.InstanceId + ":0" : current.Revision;
            AuthorityAdministration update = new(
                $"audit-op-{index:D3}",
                expectedRevision,
                "SetKeyStatus",
                KeyStatus: fixture.Key with { ValidUntil = fixture.Key.ValidUntil.AddSeconds(index + 1) });
            AuthorityReceipt receipt = await repository.AdministerAsync(AuthorityTestState.Administrator, update, fixture.Clock.Now, TestContext.Current.CancellationToken);
            expectedReceipts.Add(receipt);

            new FileInfo(authorityPath).Length.ShouldBeLessThanOrEqualTo(rolloverThreshold);

            foreach (string archiveFile in Directory.GetFiles(fixture.DirectoryPath, "audit-archive-*.json"))
            {
                byte[] archiveBytes = await File.ReadAllBytesAsync(archiveFile, TestContext.Current.CancellationToken);
                archiveBytes.Length.ShouldBeLessThanOrEqualTo(AuthorityRepository.MaximumStateBytes);
                string archiveHash = Convert.ToHexString(SHA256.HashData(archiveBytes));
                if (observedArchiveHashes.TryGetValue(archiveFile, out string? existingHash))
                {
                    archiveHash.ShouldBe(existingHash);
                }
                else
                {
                    observedArchiveHashes[archiveFile] = archiveHash;
                }
            }
        }

        string[] archiveFiles = Directory.GetFiles(fixture.DirectoryPath, "audit-archive-*.json");
        archiveFiles.Length.ShouldBeGreaterThanOrEqualTo(3);

        fixture.Clock.Now = fixture.Clock.Now.AddSeconds(1);
        AuthorityReceipt revocationReceipt = await ApplyAsync(
            repository,
            fixture.Clock,
            "revoke-key-after-rollover",
            "SetKeyStatus",
            key: fixture.Key with { Revoked = true });
        revocationReceipt.Outcome.ShouldBe("Applied");
        expectedReceipts.Add(revocationReceipt);

        new FileInfo(authorityPath).Length.ShouldBeLessThanOrEqualTo(rolloverThreshold);
        (await evaluator.RevocationAsync(AuthorityTestState.Caller, fixture.Query, TestContext.Current.CancellationToken)).ShouldBeNull();

        AuthorityState liveState = await repository.ReadAsync(TestContext.Current.CancellationToken);
        liveState.Audit.ShouldBe(expectedReceipts.ToArray());

        using var restarted = new AuthorityRepository(fixture.DirectoryPath);
        AuthorityState restartedState = await restarted.ReadAsync(TestContext.Current.CancellationToken);
        restartedState.Audit.ShouldBe(expectedReceipts.ToArray());
        restartedState.KeyStatuses.Single(item => item.Version == fixture.Key.Version).Revoked.ShouldBeTrue();
    }

    [Fact]
    public async Task ArchivedOperationIdReplayReturnsOriginalReceiptWithoutWritingAndRejectsConflicts()
    {
        const int rolloverThreshold = 2600;
        using var fixture = new AuthorityTestState();
        using var repository = new AuthorityRepository(fixture.DirectoryPath, rolloverThreshold);
        string authorityPath = Path.Combine(fixture.DirectoryPath, "authority.json");

        AuthorityState initial = await repository.ReadAsync(TestContext.Current.CancellationToken);
        var archivedOperation = new AuthorityAdministration("archived-profile-op", initial.Revision, "PublishProfile", Profile: fixture.Profile);
        AuthorityReceipt originalReceipt = await repository.AdministerAsync(
            AuthorityTestState.Administrator,
            archivedOperation,
            fixture.Clock.Now,
            TestContext.Current.CancellationToken);

        await ApplyAsync(repository, fixture.Clock, "op-caller", "SetCaller", caller: fixture.Enrollment);
        await ApplyAsync(repository, fixture.Clock, "op-host", "SetInventoryHost", host: fixture.Host);
        for (int index = 0; index < 10; index++)
        {
            fixture.Clock.Now = fixture.Clock.Now.AddSeconds(1);
            await ApplyAsync(repository, fixture.Clock, $"op-key-{index:D2}", "SetKeyStatus", key: fixture.Key with { ValidUntil = fixture.Key.ValidUntil.AddSeconds(index + 1) });
        }

        string activeJsonBefore = await File.ReadAllTextAsync(authorityPath, TestContext.Current.CancellationToken);
        activeJsonBefore.ShouldNotContain("archived-profile-op");
        string[] archivesBefore = Directory.GetFiles(fixture.DirectoryPath, "audit-archive-*.json").OrderBy(path => path, StringComparer.Ordinal).ToArray();
        archivesBefore.Length.ShouldBeGreaterThanOrEqualTo(2);

        using var restarted = new AuthorityRepository(fixture.DirectoryPath, rolloverThreshold);
        AuthorityReceipt replayed = await restarted.AdministerAsync(
            AuthorityTestState.Administrator,
            archivedOperation,
            fixture.Clock.Now.AddMinutes(5),
            TestContext.Current.CancellationToken);
        replayed.ShouldBe(originalReceipt);

        string activeJsonAfterReplay = await File.ReadAllTextAsync(authorityPath, TestContext.Current.CancellationToken);
        activeJsonAfterReplay.ShouldBe(activeJsonBefore);
        Directory.GetFiles(fixture.DirectoryPath, "audit-archive-*.json").OrderBy(path => path, StringComparer.Ordinal).ToArray().ShouldBe(archivesBefore);

        await Should.ThrowAsync<AuthorityConflictException>(() => restarted.AdministerAsync(
            AuthorityTestState.Administrator,
            archivedOperation with { Profile = fixture.Profile with { Version = "mutated-version" } },
            fixture.Clock.Now.AddMinutes(6),
            TestContext.Current.CancellationToken));

        await Should.ThrowAsync<AuthorityConflictException>(() => restarted.AdministerAsync(
            "another-owner",
            archivedOperation,
            fixture.Clock.Now.AddMinutes(7),
            TestContext.Current.CancellationToken));

        (await restarted.ReadAsync(TestContext.Current.CancellationToken)).Audit.Length.ShouldBe(13);
    }

    [Theory]
    [InlineData("deleted")]
    [InlineData("tampered")]
    [InlineData("oversized")]
    [InlineData("stripped-index")]
    public async Task MissingTamperedOversizedOrStrippedArchiveFailsClosed(string mode)
    {
        const int rolloverThreshold = 2600;
        using var fixture = new AuthorityTestState();
        using var repository = new AuthorityRepository(fixture.DirectoryPath, rolloverThreshold);

        await ApplyAsync(repository, fixture.Clock, "op-profile", "PublishProfile", profile: fixture.Profile);
        await ApplyAsync(repository, fixture.Clock, "op-caller", "SetCaller", caller: fixture.Enrollment);
        await ApplyAsync(repository, fixture.Clock, "op-host", "SetInventoryHost", host: fixture.Host);
        for (int index = 0; index < 8; index++)
        {
            fixture.Clock.Now = fixture.Clock.Now.AddSeconds(1);
            await ApplyAsync(repository, fixture.Clock, $"op-key-{index:D2}", "SetKeyStatus", key: fixture.Key with { ValidUntil = fixture.Key.ValidUntil.AddSeconds(index + 1) });
        }

        string archivePath = Directory.GetFiles(fixture.DirectoryPath, "audit-archive-*.json").OrderBy(path => path, StringComparer.Ordinal).First();
        if (mode == "deleted")
        {
            File.Delete(archivePath);
        }
        else if (mode == "tampered")
        {
            byte[] bytes = await File.ReadAllBytesAsync(archivePath, TestContext.Current.CancellationToken);
            bytes[^1] = bytes[^1] == (byte)' ' ? (byte)'\n' : (byte)' ';
            await File.WriteAllBytesAsync(archivePath, bytes, TestContext.Current.CancellationToken);
        }
        else if (mode == "oversized")
        {
            using var file = File.OpenWrite(archivePath);
            file.SetLength(17 * 1024 * 1024);
        }
        else
        {
            string authorityPath = Path.Combine(fixture.DirectoryPath, "authority.json");
            JsonObject root = JsonNode.Parse(await File.ReadAllTextAsync(authorityPath, TestContext.Current.CancellationToken))!.AsObject();
            root.Remove("latestArchive").ShouldBeTrue();
            await File.WriteAllTextAsync(authorityPath, root.ToJsonString(), TestContext.Current.CancellationToken);
        }

        await Should.ThrowAsync<IOException>(() => repository.ReadAsync(TestContext.Current.CancellationToken));
        await Should.ThrowAsync<IOException>(() => repository.AdministerAsync(
            AuthorityTestState.Administrator,
            new AuthorityAdministration("post-tamper-op", "invalid", "SetKeyStatus", KeyStatus: fixture.Key with { Revoked = true }),
            fixture.Clock.Now,
            TestContext.Current.CancellationToken));

        using var restarted = new AuthorityRepository(fixture.DirectoryPath);
        await Should.ThrowAsync<IOException>(() => restarted.ReadAsync(TestContext.Current.CancellationToken));
    }

    [Fact]
    public async Task LegacyEnvelopeWithoutArchiveIndexLoadsAndRollsOverCleanly()
    {
        using var fixture = new AuthorityTestState();
        Directory.CreateDirectory(fixture.DirectoryPath);
        string instanceId = Guid.NewGuid().ToString("N");

        var legacyOperations = new List<AuthorityAdministration>();
        var legacyReceipts = new List<AuthorityReceipt>();
        AuthorityProfile profile = fixture.Profile;
        AuthorityKeyStatus activeKey = fixture.Key;

        AuthorityAdministration op1 = new("legacy-op-1", instanceId + ":0", "PublishProfile", Profile: profile);
        legacyOperations.Add(op1);
        legacyReceipts.Add(new AuthorityReceipt(
            op1.OperationId,
            AuthorityTestState.Administrator,
            Convert.ToHexString(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(op1, AuthorityJson.Options))),
            op1.Kind,
            instanceId + ":0",
            instanceId + ":1",
            "Applied",
            fixture.Clock.Now.AddMinutes(-10)));

        for (int index = 2; index <= 6; index++)
        {
            AuthorityKeyStatus updated = activeKey with { ValidUntil = activeKey.ValidUntil.AddSeconds(index) };
            AuthorityAdministration op = new($"legacy-op-{index}", $"{instanceId}:{index - 1}", "SetKeyStatus", KeyStatus: updated);
            legacyOperations.Add(op);
            legacyReceipts.Add(new AuthorityReceipt(
                op.OperationId,
                AuthorityTestState.Administrator,
                Convert.ToHexString(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(op, AuthorityJson.Options))),
                op.Kind,
                $"{instanceId}:{index - 1}",
                $"{instanceId}:{index}",
                "Applied",
                fixture.Clock.Now.AddMinutes(-10 + index)));
            activeKey = updated;
        }

        var legacyState = new AuthorityState(instanceId, 6, profile, [fixture.Enrollment], [fixture.Host], [activeKey], legacyReceipts.ToArray());
        string legacyStateHash = Convert.ToHexString(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(legacyState, AuthorityJson.Options)));
        byte[] legacyEnvelopeBytes = JsonSerializer.SerializeToUtf8Bytes(new LegacyEnvelope(legacyStateHash, legacyState), AuthorityJson.Options);
        System.Text.Encoding.UTF8.GetString(legacyEnvelopeBytes).ShouldNotContain("latestArchive");

        await File.WriteAllBytesAsync(Path.Combine(fixture.DirectoryPath, "initialized"), [], TestContext.Current.CancellationToken);
        await File.WriteAllBytesAsync(Path.Combine(fixture.DirectoryPath, "authority.json"), legacyEnvelopeBytes, TestContext.Current.CancellationToken);

        using var defaultReader = new AuthorityRepository(fixture.DirectoryPath);
        AuthorityState loaded = await defaultReader.ReadAsync(TestContext.Current.CancellationToken);
        loaded.Revision.ShouldBe(instanceId + ":6");
        loaded.Profile.ShouldBe(profile);
        loaded.Audit.ShouldBe(legacyReceipts.ToArray());

        AuthorityReceipt replayedLegacy = await defaultReader.AdministerAsync(
            AuthorityTestState.Administrator,
            legacyOperations[0],
            fixture.Clock.Now,
            TestContext.Current.CancellationToken);
        replayedLegacy.ShouldBe(legacyReceipts[0]);

        // Roll over the legacy receipts into multiple bounded segments under a tight segment cap,
        // while keeping active authority.json bounded and revoking the key.
        using var rolloverRepo = new AuthorityRepository(fixture.DirectoryPath, rolloverThresholdBytes: 2200, maximumSegmentBytes: 1200);
        AuthorityReceipt revocationReceipt = await ApplyAsync(
            rolloverRepo,
            fixture.Clock,
            "revoke-after-legacy",
            "SetKeyStatus",
            key: activeKey with { Revoked = true });
        revocationReceipt.Outcome.ShouldBe("Applied");

        Directory.GetFiles(fixture.DirectoryPath, "audit-archive-*.json").Length.ShouldBeGreaterThanOrEqualTo(2);
        new FileInfo(Path.Combine(fixture.DirectoryPath, "authority.json")).Length.ShouldBeLessThanOrEqualTo(2200);

        using var restarted = new AuthorityRepository(fixture.DirectoryPath);
        AuthorityState afterRollover = await restarted.ReadAsync(TestContext.Current.CancellationToken);
        afterRollover.Audit.ShouldBe([.. legacyReceipts, revocationReceipt]);
        afterRollover.KeyStatuses.Single().Revoked.ShouldBeTrue();

        (await restarted.AdministerAsync(AuthorityTestState.Administrator, legacyOperations[0], fixture.Clock.Now.AddMinutes(1), TestContext.Current.CancellationToken))
            .ShouldBe(legacyReceipts[0]);
        await Should.ThrowAsync<AuthorityConflictException>(() => restarted.AdministerAsync(
            "another-owner",
            legacyOperations[0],
            fixture.Clock.Now.AddMinutes(1),
            TestContext.Current.CancellationToken));
    }

    [Fact]
    public async Task RolloverDirectoryFlushFailureLeavesPreviousStateRecoverableOnRestart()
    {
        const int rolloverThreshold = 1800;
        using var fixture = new AuthorityTestState();
        using var setup = new AuthorityRepository(fixture.DirectoryPath, rolloverThreshold);

        await ApplyAsync(setup, fixture.Clock, "op-profile", "PublishProfile", profile: fixture.Profile);
        await ApplyAsync(setup, fixture.Clock, "op-caller", "SetCaller", caller: fixture.Enrollment);
        await ApplyAsync(setup, fixture.Clock, "op-host", "SetInventoryHost", host: fixture.Host);

        int archivesBeforeFailure = Directory.GetFiles(fixture.DirectoryPath, "audit-archive-*.json").Length;
        AuthorityState beforeRollover = await setup.ReadAsync(TestContext.Current.CancellationToken);
        var triggeringOperation = new AuthorityAdministration("trigger-rollover", beforeRollover.Revision, "SetKeyStatus", KeyStatus: fixture.Key);

        using var failing = new FailingRolloverFlushRepository(fixture.DirectoryPath, rolloverThreshold);
        await Should.ThrowAsync<IOException>(() => failing.AdministerAsync(
            AuthorityTestState.Administrator,
            triggeringOperation,
            fixture.Clock.Now,
            TestContext.Current.CancellationToken));
        await Should.ThrowAsync<IOException>(() => failing.ReadAsync(TestContext.Current.CancellationToken));

        // Archive segment was moved before authority.json update, so an unreferenced archive exists on disk.
        Directory.GetFiles(fixture.DirectoryPath, "audit-archive-*.json").Length.ShouldBeGreaterThan(archivesBeforeFailure);

        using var restarted = new AuthorityRepository(fixture.DirectoryPath, rolloverThreshold);
        AuthorityState stateAfterCrash = await restarted.ReadAsync(TestContext.Current.CancellationToken);
        stateAfterCrash.Revision.ShouldBe(beforeRollover.Revision);
        stateAfterCrash.Audit.ShouldBe(beforeRollover.Audit);

        AuthorityReceipt retried = await restarted.AdministerAsync(
            AuthorityTestState.Administrator,
            triggeringOperation,
            fixture.Clock.Now.AddSeconds(5),
            TestContext.Current.CancellationToken);
        retried.Outcome.ShouldBe("Applied");
        (await restarted.ReadAsync(TestContext.Current.CancellationToken)).Audit.Length.ShouldBe(beforeRollover.Audit.Length + 1);
    }

    [Fact]
    public async Task CrossSegmentDuplicateOperationIdFailsClosedEvenWithValidHashes()
    {
        using var fixture = new AuthorityTestState();
        Directory.CreateDirectory(fixture.DirectoryPath);
        string instanceId = Guid.NewGuid().ToString("N");
        var op = new AuthorityAdministration("duplicated-op", instanceId + ":0", "PublishProfile", Profile: fixture.Profile);
        string opHash = Convert.ToHexString(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(op, AuthorityJson.Options)));
        var receipt = new AuthorityReceipt(
            op.OperationId,
            AuthorityTestState.Administrator,
            opHash,
            op.Kind,
            instanceId + ":0",
            instanceId + ":1",
            "Applied",
            fixture.Clock.Now);

        string archiveName = "audit-archive-00000001-dupcheck.json";
        byte[] archiveBytes = JsonSerializer.SerializeToUtf8Bytes(new TestArchiveSegment(instanceId, 1, [receipt], Previous: null), AuthorityJson.Options);
        string archiveSha = Convert.ToHexString(SHA256.HashData(archiveBytes));
        await File.WriteAllBytesAsync(Path.Combine(fixture.DirectoryPath, archiveName), archiveBytes, TestContext.Current.CancellationToken);

        // Put the same OperationId in both the archive segment and active state.Audit with consistent SHA-256s.
        var activeState = new AuthorityState(instanceId, 1, fixture.Profile, [], [], [], [receipt]);
        var latestArchive = new TestArchiveDescriptor(1, archiveName, archiveSha, 1);
        string envelopeSha = Convert.ToHexString(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(
            new TestEnvelopeHashPayload(activeState, latestArchive), AuthorityJson.Options)));
        byte[] envelopeBytes = JsonSerializer.SerializeToUtf8Bytes(
            new TestArchiveEnvelope(envelopeSha, activeState, latestArchive), AuthorityJson.Options);

        await File.WriteAllBytesAsync(Path.Combine(fixture.DirectoryPath, "initialized"), [], TestContext.Current.CancellationToken);
        await File.WriteAllBytesAsync(Path.Combine(fixture.DirectoryPath, "authority.json"), envelopeBytes, TestContext.Current.CancellationToken);

        using var repository = new AuthorityRepository(fixture.DirectoryPath);
        await Should.ThrowAsync<IOException>(() => repository.ReadAsync(TestContext.Current.CancellationToken));
    }

    [Fact]
    public async Task ManyRolloversKeepAuthorityEnvelopeConstantSizeAndAllowRevocation()
    {
        // Tight threshold: an inline array of 20+ descriptors (~3 KiB) would overflow this bound by itself,
        // whereas an O(1) hash-chained head pointer keeps authority.json flat across arbitrary rollovers.
        const int rolloverThreshold = 2400;
        using var fixture = new AuthorityTestState();
        using var repository = new AuthorityRepository(fixture.DirectoryPath, rolloverThreshold);
        var evaluator = new AuthorityEvaluator(AuthorityTestState.AppId, repository, fixture.Clock);
        var expectedReceipts = new List<AuthorityReceipt>();
        string authorityPath = Path.Combine(fixture.DirectoryPath, "authority.json");

        expectedReceipts.Add(await ApplyAsync(repository, fixture.Clock, "seed-profile", "PublishProfile", profile: fixture.Profile));
        expectedReceipts.Add(await ApplyAsync(repository, fixture.Clock, "seed-caller", "SetCaller", caller: fixture.Enrollment));
        expectedReceipts.Add(await ApplyAsync(repository, fixture.Clock, "seed-host", "SetInventoryHost", host: fixture.Host));
        expectedReceipts.Add(await ApplyAsync(repository, fixture.Clock, "seed-key", "SetKeyStatus", key: fixture.Key));

        int previousArchiveCount = Directory.GetFiles(fixture.DirectoryPath, "audit-archive-*.json").Length;
        long? sizeAfterSecondRollover = null;
        long? sizeAfterLastRollover = null;

        for (int index = 0; index < 65; index++)
        {
            fixture.Clock.Now = fixture.Clock.Now.AddSeconds(1);
            AuthorityReceipt receipt = await ApplyAsync(
                repository,
                fixture.Clock,
                $"bulk-op-{index:D3}",
                "SetKeyStatus",
                key: fixture.Key with { ValidUntil = fixture.Key.ValidUntil.AddSeconds(index + 1) });
            expectedReceipts.Add(receipt);

            long authoritySize = new FileInfo(authorityPath).Length;
            authoritySize.ShouldBeLessThanOrEqualTo(rolloverThreshold);

            int archiveCount = Directory.GetFiles(fixture.DirectoryPath, "audit-archive-*.json").Length;
            if (archiveCount > previousArchiveCount)
            {
                if (archiveCount == 2) { sizeAfterSecondRollover = authoritySize; }
                sizeAfterLastRollover = authoritySize;
                previousArchiveCount = archiveCount;
            }
        }

        string[] archiveFiles = Directory.GetFiles(fixture.DirectoryPath, "audit-archive-*.json");
        archiveFiles.Length.ShouldBeGreaterThanOrEqualTo(20);
        sizeAfterSecondRollover.ShouldNotBeNull();
        sizeAfterLastRollover.ShouldNotBeNull();
        // O(1) head pointer: authority.json size right after rollover #20+ matches rollover #2 within small digit-width variance.
        Math.Abs(sizeAfterLastRollover.Value - sizeAfterSecondRollover.Value).ShouldBeLessThan(64);
        sizeAfterLastRollover.Value.ShouldBeLessThan(rolloverThreshold - 400);

        fixture.Clock.Now = fixture.Clock.Now.AddSeconds(1);
        AuthorityReceipt revocationReceipt = await ApplyAsync(
            repository,
            fixture.Clock,
            "revoke-after-many-rollovers",
            "SetKeyStatus",
            key: fixture.Key with { Revoked = true });
        revocationReceipt.Outcome.ShouldBe("Applied");
        expectedReceipts.Add(revocationReceipt);

        new FileInfo(authorityPath).Length.ShouldBeLessThanOrEqualTo(rolloverThreshold);
        (await evaluator.RevocationAsync(AuthorityTestState.Caller, fixture.Query, TestContext.Current.CancellationToken)).ShouldBeNull();

        using var restarted = new AuthorityRepository(fixture.DirectoryPath);
        AuthorityState restartedState = await restarted.ReadAsync(TestContext.Current.CancellationToken);
        restartedState.Audit.ShouldBe(expectedReceipts.ToArray());
        restartedState.KeyStatuses.Single(item => item.Version == fixture.Key.Version).Revoked.ShouldBeTrue();
    }

    [Fact]
    public async Task GenesisInterruptionBeforeSaveLeavesNoInitializedMarkerAndReinitializesCleanly()
    {
        using var fixture = new AuthorityTestState();
        string authorityPath = Path.Combine(fixture.DirectoryPath, "authority.json");
        string markerPath = Path.Combine(fixture.DirectoryPath, "initialized");

        using var interrupted = new FaultingWriteRepository(fixture.DirectoryPath, failFileName: "authority.json");
        await Should.ThrowAsync<IOException>(() => interrupted.ReadAsync(TestContext.Current.CancellationToken));

        File.Exists(authorityPath).ShouldBeFalse();
        File.Exists(markerPath).ShouldBeFalse();

        using var reopened = new AuthorityRepository(fixture.DirectoryPath);
        AuthorityState genesis = await reopened.ReadAsync(TestContext.Current.CancellationToken);
        genesis.Generation.ShouldBe(0);
        genesis.Audit.ShouldBeEmpty();
        File.Exists(authorityPath).ShouldBeTrue();
        File.Exists(markerPath).ShouldBeTrue();

        AuthorityReceipt receipt = await ApplyAsync(reopened, fixture.Clock, "post-recovery-profile", "PublishProfile", profile: fixture.Profile);
        receipt.Outcome.ShouldBe("Applied");
        (await reopened.ReadAsync(TestContext.Current.CancellationToken)).Generation.ShouldBe(1);
    }

    [Fact]
    public async Task GenesisInterruptionAfterSaveBeforeInitializedMarkerSelfHealsOnNextRead()
    {
        using var fixture = new AuthorityTestState();
        string authorityPath = Path.Combine(fixture.DirectoryPath, "authority.json");
        string markerPath = Path.Combine(fixture.DirectoryPath, "initialized");

        using var interrupted = new FaultingWriteRepository(fixture.DirectoryPath, failFileName: "initialized");
        await Should.ThrowAsync<IOException>(() => interrupted.ReadAsync(TestContext.Current.CancellationToken));

        File.Exists(authorityPath).ShouldBeTrue();
        File.Exists(markerPath).ShouldBeFalse();

        string persistedInstanceId = JsonNode.Parse(await File.ReadAllTextAsync(authorityPath, TestContext.Current.CancellationToken))!
            ["state"]!["instanceId"]!.GetValue<string>();

        using var reopened = new AuthorityRepository(fixture.DirectoryPath);
        AuthorityState recovered = await reopened.ReadAsync(TestContext.Current.CancellationToken);
        recovered.InstanceId.ShouldBe(persistedInstanceId);
        recovered.Generation.ShouldBe(0);
        File.Exists(markerPath).ShouldBeTrue();
    }

    [Fact]
    public async Task GenesisDirectoryFlushFailureDoesNotWedgeDirectoryAndSelfHealsOnRestart()
    {
        using var fixture = new AuthorityTestState();
        string authorityPath = Path.Combine(fixture.DirectoryPath, "authority.json");
        string markerPath = Path.Combine(fixture.DirectoryPath, "initialized");

        using var failing = new FailingFlushRepository(fixture.DirectoryPath);
        await Should.ThrowAsync<IOException>(() => failing.ReadAsync(TestContext.Current.CancellationToken));
        await Should.ThrowAsync<IOException>(() => failing.ReadAsync(TestContext.Current.CancellationToken));

        File.Exists(authorityPath).ShouldBeTrue();
        File.Exists(markerPath).ShouldBeFalse();

        string persistedInstanceId = JsonNode.Parse(await File.ReadAllTextAsync(authorityPath, TestContext.Current.CancellationToken))!
            ["state"]!["instanceId"]!.GetValue<string>();

        using var restarted = new AuthorityRepository(fixture.DirectoryPath);
        AuthorityState recovered = await restarted.ReadAsync(TestContext.Current.CancellationToken);
        recovered.InstanceId.ShouldBe(persistedInstanceId);
        File.Exists(markerPath).ShouldBeTrue();

        AuthorityReceipt receipt = await ApplyAsync(restarted, fixture.Clock, "after-genesis-flush-recovery", "PublishProfile", profile: fixture.Profile);
        receipt.Outcome.ShouldBe("Applied");
    }

    [Fact]
    public async Task GenesisInterruptionAfterSaveSelfHealsInitializedMarkerBeforeAdministerMutation()
    {
        using var fixture = new AuthorityTestState();
        string authorityPath = Path.Combine(fixture.DirectoryPath, "authority.json");
        string markerPath = Path.Combine(fixture.DirectoryPath, "initialized");

        using var interrupted = new FaultingWriteRepository(fixture.DirectoryPath, failFileName: "initialized");
        await Should.ThrowAsync<IOException>(() => interrupted.ReadAsync(TestContext.Current.CancellationToken));

        File.Exists(authorityPath).ShouldBeTrue();
        File.Exists(markerPath).ShouldBeFalse();

        using var reopened = new AuthorityRepository(fixture.DirectoryPath);
        await Should.ThrowAsync<ArgumentException>(() => reopened.AdministerAsync(
            AuthorityTestState.Administrator,
            new AuthorityAdministration("invalid-op", "invalid-revision", "UnknownKind"),
            fixture.Clock.Now,
            TestContext.Current.CancellationToken));

        File.Exists(markerPath).ShouldBeTrue();

        AuthorityReceipt receipt = await ApplyAsync(reopened, fixture.Clock, "valid-op-after-heal", "PublishProfile", profile: fixture.Profile);
        receipt.Outcome.ShouldBe("Applied");
    }

    [Fact]
    public async Task InitializedMarkerFlushFailureWithholdsUncertainInstanceUntilRestart()
    {
        using var fixture = new AuthorityTestState();
        string authorityPath = Path.Combine(fixture.DirectoryPath, "authority.json");
        string markerPath = Path.Combine(fixture.DirectoryPath, "initialized");

        using var interrupted = new FaultingWriteRepository(fixture.DirectoryPath, failFileName: "initialized");
        await Should.ThrowAsync<IOException>(() => interrupted.ReadAsync(TestContext.Current.CancellationToken));
        File.Exists(authorityPath).ShouldBeTrue();
        File.Exists(markerPath).ShouldBeFalse();

        using var failingHeal = new FailingFlushRepository(fixture.DirectoryPath);
        await Should.ThrowAsync<IOException>(() => failingHeal.ReadAsync(TestContext.Current.CancellationToken));
        await Should.ThrowAsync<IOException>(() => failingHeal.ReadAsync(TestContext.Current.CancellationToken));

        // Simulate power loss dropping the unflushed initialized dentry before restart.
        if (File.Exists(markerPath)) { File.Delete(markerPath); }

        using var restarted = new AuthorityRepository(fixture.DirectoryPath);
        AuthorityState recovered = await restarted.ReadAsync(TestContext.Current.CancellationToken);
        recovered.Generation.ShouldBe(0);
        File.Exists(markerPath).ShouldBeTrue();
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public async Task DeletingAuthorityAfterInitializedMarkerCommittedFailsClosed(bool selfHealed)
    {
        using var fixture = new AuthorityTestState();
        string authorityPath = Path.Combine(fixture.DirectoryPath, "authority.json");
        string markerPath = Path.Combine(fixture.DirectoryPath, "initialized");

        if (selfHealed)
        {
            using var interrupted = new FaultingWriteRepository(fixture.DirectoryPath, failFileName: "initialized");
            await Should.ThrowAsync<IOException>(() => interrupted.ReadAsync(TestContext.Current.CancellationToken));
            File.Exists(authorityPath).ShouldBeTrue();
            File.Exists(markerPath).ShouldBeFalse();
        }

        AuthorityState initial = await fixture.Repository.ReadAsync(TestContext.Current.CancellationToken);
        File.Exists(authorityPath).ShouldBeTrue();
        File.Exists(markerPath).ShouldBeTrue();

        File.Delete(authorityPath);

        var op = new AuthorityAdministration("after-delete", initial.Revision, "PublishProfile", Profile: fixture.Profile);
        await Should.ThrowAsync<IOException>(() => fixture.Repository.ReadAsync(TestContext.Current.CancellationToken));
        await Should.ThrowAsync<IOException>(() => fixture.Repository.AdministerAsync(
            AuthorityTestState.Administrator, op, fixture.Clock.Now, TestContext.Current.CancellationToken));

        using var restarted = new AuthorityRepository(fixture.DirectoryPath);
        await Should.ThrowAsync<IOException>(() => restarted.ReadAsync(TestContext.Current.CancellationToken));
        await Should.ThrowAsync<IOException>(() => restarted.AdministerAsync(
            AuthorityTestState.Administrator, op, fixture.Clock.Now, TestContext.Current.CancellationToken));
        File.Exists(authorityPath).ShouldBeFalse();
    }

    [Fact]
    public async Task CorruptAuthorityWithoutInitializedMarkerFailsClosedWithoutWritingMarker()
    {
        using var fixture = new AuthorityTestState();
        Directory.CreateDirectory(fixture.DirectoryPath);
        string authorityPath = Path.Combine(fixture.DirectoryPath, "authority.json");
        string markerPath = Path.Combine(fixture.DirectoryPath, "initialized");
        await File.WriteAllTextAsync(authorityPath, "{}", TestContext.Current.CancellationToken);

        await Should.ThrowAsync<IOException>(() => fixture.Repository.ReadAsync(TestContext.Current.CancellationToken));
        File.Exists(markerPath).ShouldBeFalse();
    }

    private static async Task<AuthorityReceipt> ApplyAsync(
        AuthorityRepository repository,
        TestClock clock,
        string operationId,
        string kind,
        AuthorityProfile? profile = null,
        AuthorityCaller? caller = null,
        AuthorityInventoryHost? host = null,
        AuthorityKeyStatus? key = null)
    {
        AuthorityState state = await repository.ReadAsync(TestContext.Current.CancellationToken);
        return await repository.AdministerAsync(
            AuthorityTestState.Administrator,
            new AuthorityAdministration(operationId, state.Revision, kind, profile, caller, host, key),
            clock.Now,
            TestContext.Current.CancellationToken);
    }

    private sealed record LegacyEnvelope(string Sha256, AuthorityState State);
    private sealed record TestArchiveDescriptor(long Sequence, string FileName, string Sha256, int ReceiptCount);
    private sealed record TestArchiveSegment(string InstanceId, long Sequence, AuthorityReceipt[] Receipts, TestArchiveDescriptor? Previous = null);
    private sealed record TestEnvelopeHashPayload(AuthorityState State, TestArchiveDescriptor LatestArchive);
    private sealed record TestArchiveEnvelope(string Sha256, AuthorityState State, TestArchiveDescriptor LatestArchive);

    private sealed class FailingFlushRepository(string directory) : AuthorityRepository(directory)
    { protected override void FlushDirectory() => throw new IOException("Offline injected directory flush failure."); }

    private sealed class FailingRolloverFlushRepository(string directory, int rolloverThresholdBytes)
        : AuthorityRepository(directory, rolloverThresholdBytes)
    { protected override void FlushDirectory() => throw new IOException("Offline injected rollover flush failure."); }

    private sealed class FaultingWriteRepository(string directory, string failFileName) : AuthorityRepository(directory)
    {
        internal override void WriteAtomicFile(string destinationPath, byte[] bytes, bool overwrite)
        {
            if (string.Equals(Path.GetFileName(destinationPath), failFileName, StringComparison.Ordinal))
            {
                throw new IOException($"Offline injected write failure before committing {failFileName}.");
            }

            base.WriteAtomicFile(destinationPath, bytes, overwrite);
        }
    }
}
