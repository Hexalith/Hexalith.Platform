using System.Text;
using System.Text.Json;
using Hexalith.EventStore.Contracts.Security;
using Microsoft.Extensions.Time.Testing;
using NSubstitute;
using Shouldly;

namespace Hexalith.Platform.Custody.Tests;

/// <summary>Actual component/CAS/recovery source and serialized persisted end-state under synthetic authorities/backends; no replica, backup or production proof.</summary>
public sealed class ReplicatedSecurityObservationSpoolTests
{
    /// <summary>Bytes produced by the exact pre-reservation source retain their layout, digest and source facts through restart and drain.</summary>
    [Fact]
    public async Task HistoricalSnapshotBytesSurviveRestartDrainAndRecordCopies()
    {
        byte[] empty = HistoricalBytes("empty");
        Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(empty)).ShouldBe("C63A578DF54A5C6F8918B9093660EE01CB6F0648341F8EFD4F4F158AF21F4137");
        var legacy = JsonSerializer.Deserialize<SecuritySpoolSnapshot>(empty)!;
        JsonSerializer.SerializeToUtf8Bytes(legacy with { Records = legacy.Records.ToArray() }).ShouldBe(empty);
        JsonSerializer.Serialize(new SecuritySpoolSnapshot("installed-epoch-1", 0, [])).ShouldContain("ArchiveReservationCount");
        JsonSerializer.Serialize(legacy with { ReservedArchiveDigest = new string('A', 64) } with { ReservedArchiveDigest = null })
            .ShouldContain("ArchiveReservationCount");
        byte[] bytes = HistoricalBytes("pending-head");
        var f = new SecuritySpoolFixture(now: new DateTimeOffset(2026, 9, 1, 0, 1, 0, TimeSpan.Zero))
        { Persisted = bytes, Anchor = 1, AnchorDigest = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(bytes)) };
        var original = f.Read()!.Records.Single();
        var restarted = new ReplicatedSecurityObservationSpool(f.Client, f.Clock, f.Authority, f.Recorder);
        (await restarted.LookupAsync(original.Intent, TestContext.Current.CancellationToken)).ShouldBe(original);
        f.Persisted.ShouldBe(bytes);
        (await restarted.DrainAsync(1, TestContext.Current.CancellationToken)).ShouldBe(1);
        f.Read()!.Records.Single().Receipt.ShouldNotBeNull();
        Encoding.UTF8.GetString(f.Persisted!).ShouldNotContain("ArchiveReservationCount");
        (await new ReplicatedSecurityObservationSpool(f.Client, f.Clock, f.Authority, f.Recorder).IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeTrue();
    }

    /// <summary>Generic pending-transition recovery validates historical target bytes against their original independent digest.</summary>
    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public async Task HistoricalPendingTransitionRecoversWithoutReencodingItsAuthenticatedTarget(bool tamper)
    {
        var previous = JsonSerializer.Deserialize<SecuritySpoolSnapshot>(HistoricalBytes("empty"))!;
        var next = JsonSerializer.Deserialize<SecuritySpoolSnapshot>(HistoricalBytes("pending-head"))!;
        var f = new SecuritySpoolFixture { Persisted = HistoricalBytes("empty"), AnchorDigest = ReplicatedSecurityObservationSpool.StateDigest(previous) };
        string scope = f.Target.ComponentName + "|system/security-observations/" + f.Target.InstallationEpoch;
        var transition = RecoverableAnchoredState.Prepare(scope, 0, 1, previous, next);
        transition.TargetBytes.ShouldBe(HistoricalBytes("pending-head"));
        (await f.Authority.AdmitTransitionAsync(transition, TestContext.Current.CancellationToken)).ShouldBeTrue();
        (await f.Authority.RecordTransitionAsync(transition, TestContext.Current.CancellationToken)).ShouldBeTrue();
        if (tamper) { transition.TargetBytes[20] ^= 1; }
        f.PendingBytes = JsonSerializer.SerializeToUtf8Bytes(transition);
        byte[] before = f.Persisted!.ToArray(); byte[] stage = f.PendingBytes.ToArray();
        var restarted = new ReplicatedSecurityObservationSpool(f.Client, f.Clock, f.Authority, f.Recorder);
        (await restarted.LookupAsync(next.Records.Single().Intent, TestContext.Current.CancellationToken)).ShouldBe(tamper ? null : next.Records.Single());
        if (tamper) { f.Persisted.ShouldBe(before); f.PendingBytes.ShouldBe(stage); }
        else { f.Persisted.ShouldBe(HistoricalBytes("pending-head")); f.PendingBytes.ShouldBeNull(); }
    }

    /// <summary>Legacy archives remain linked through a new current reservation, including both interrupted rollover boundaries.</summary>
    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public async Task HistoricalArchiveChainPromotesOnlyAtReservationAndRecoversRollover(bool pageSaved)
    {
        byte[] archive = HistoricalBytes("archive-page");
        var page = JsonSerializer.Deserialize<SecuritySpoolArchivePage>(archive)!;
        JsonSerializer.SerializeToUtf8Bytes(page).ShouldBe(archive);
        var f = new SecuritySpoolFixture(); f.SetArchive(0, archive);
        string digest = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(archive));
        var records = Enumerable.Range(2, 10000).Select(sequence =>
        {
            var pending = page.Snapshot.Records.Single() with
            {
                Intent = SecuritySpoolFixture.Intent("historical-full-" + sequence), Sequence = sequence, Receipt = null,
            };
            return pending with { Receipt = SecuritySpoolFixture.Receipt(pending) };
        }).ToArray();
        var head = page.Snapshot with { Revision = 20003, Records = records, PageIndex = 1,
            ArchivedObservedCount = 1, ArchivedAcknowledgedCount = 1, ArchiveHeadDigest = digest };
        f.Persisted = JsonSerializer.SerializeToUtf8Bytes(head); f.Anchor = head.Revision;
        f.AnchorDigest = ReplicatedSecurityObservationSpool.StateDigest(head);
        Encoding.UTF8.GetString(f.Persisted).ShouldNotContain("ArchiveReservationCount");
        if (pageSaved) { f.FaultSnapshotSave = 2; } else { f.FailNextArchiveSave = true; }
        var intent = SecuritySpoolFixture.Intent("post-historical-rollover");
        (await f.Spool.ObserveAsync(intent, TestContext.Current.CancellationToken)).ShouldBeNull();
        f.Read()!.ReservedArchiveDigest.ShouldNotBeNull();
        Encoding.UTF8.GetString(f.Persisted!).ShouldNotContain("ArchiveReservationCount");
        f.Archives.Count.ShouldBe(pageSaved ? 2 : 1);
        var restarted = new ReplicatedSecurityObservationSpool(f.Client, f.Clock, f.Authority, f.Recorder);
        (await restarted.ObserveAsync(intent, TestContext.Current.CancellationToken)).ShouldNotBeNull();
        f.Read()!.PageIndex.ShouldBe(2); f.Read()!.ArchiveReservationCount.ShouldBe(1);
        f.ArchiveAt(0).ShouldBe(archive);
        (await restarted.LookupAsync(page.Snapshot.Records.Single().Intent, TestContext.Current.CancellationToken)).ShouldBe(page.Snapshot.Records.Single());
        (await restarted.DrainAsync(1, TestContext.Current.CancellationToken)).ShouldBe(1);
        (await restarted.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeTrue();
        byte[] retained = f.Persisted!.ToArray();
        f.Archives[f.ArchiveKey(0, archive)] = Encoding.UTF8.GetBytes(Encoding.UTF8.GetString(archive).Replace("historical-event", "tampered-event", StringComparison.Ordinal));
        (await restarted.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
        f.Persisted.ShouldBe(retained);
    }

    /// <summary>A retained near-bound legacy carrier reserves without extra wire members, survives interrupted rollover, and refuses tampering.</summary>
    [Theory]
    [InlineData(false, false)]
    [InlineData(true, false)]
    [InlineData(false, true)]
    public async Task NearBoundLegacyReservationRemainsCompactAcrossRecovery(bool pageSaved, bool tamper)
    {
        const int retainedBytes = 33554381;
        const int paddingLength = 2040;
        var f = new SecuritySpoolFixture();
        var spool = CreateCapacityTestSpool(f);
        SecurityObservationRecord Seed(int sequence)
        {
            var pending = new SecurityObservationRecord(SecuritySpoolFixture.Intent("near-bound-" + sequence), f.Clock.Now,
                f.Clock.Now.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture), sequence, null);
            return pending with { Receipt = SecuritySpoolFixture.Receipt(pending) with { EventId = new string('\0', paddingLength) } };
        }
        var legacy = JsonSerializer.Deserialize<SecuritySpoolSnapshot>(HistoricalBytes("empty"))!;
        int perRecord = JsonSerializer.SerializeToUtf8Bytes(Seed(1)).Length + 1;
        var records = Enumerable.Range(1, retainedBytes / perRecord + 1).Select(Seed).ToArray();
        SecuritySpoolSnapshot Head() => legacy with { Revision = records.Length * 2L, Records = records };
        int excess = JsonSerializer.SerializeToUtf8Bytes(Head()).Length - retainedBytes;
        excess.ShouldBeGreaterThan(0);
        for (int index = records.Length - 1; excess > 0; index--)
        {
            int reduction = Math.Min(excess, paddingLength * 6 - 1);
            int removed = (reduction + 5) / 6;
            string padding = new string('\0', paddingLength - removed) + new string('e', removed * 6 - reduction);
            records[index] = records[index] with { Receipt = records[index].Receipt! with { EventId = padding } };
            excess -= reduction;
        }
        var head = Head();
        byte[] original = JsonSerializer.SerializeToUtf8Bytes(head);
        original.Length.ShouldBe(retainedBytes);
        f.Persisted = original; f.Anchor = head.Revision; f.AnchorDigest = ReplicatedSecurityObservationSpool.StateDigest(head);
        if (pageSaved) { f.FaultSnapshotSave = 2; } else { f.FailNextArchiveSave = true; }
        (await spool.ObserveAsync(SecuritySpoolFixture.Intent("after-near-bound"), TestContext.Current.CancellationToken)).ShouldBeNull();
        var reserved = f.Read()!;
        reserved.ReservedArchiveDigest.ShouldNotBeNull(); reserved.UsesReservationLayout.ShouldBeFalse();
        f.Persisted!.Length.ShouldBeLessThanOrEqualTo(RecoverableAnchoredState.MaximumPendingBytes);
        JsonSerializer.SerializeToUtf8Bytes(reserved with { Revision = head.Revision, ReservedArchiveDigest = null }).ShouldBe(original);
        if (tamper)
        {
            string json = Encoding.UTF8.GetString(f.Persisted);
            int position = json.IndexOf("\\u0000", StringComparison.Ordinal);
            f.Persisted = Encoding.UTF8.GetBytes(json.Remove(position, 6).Insert(position, "\\u0001"));
            byte[] changed = f.Persisted.ToArray();
            (await CreateCapacityTestSpool(f).IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
            f.Persisted.ShouldBe(changed); f.Archives.ShouldBeEmpty();
            return;
        }
        var restarted = CreateCapacityTestSpool(f);
        (await restarted.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeTrue();
        var successor = f.Read()!;
        successor.Records.ShouldBeEmpty(); successor.UsesReservationLayout.ShouldBeTrue();
        successor.ArchiveReservationCount.ShouldBe(1); f.PendingBytes.ShouldBeNull();
        var archived = JsonSerializer.Deserialize<SecuritySpoolArchivePage>(f.ArchiveAt(0))!;
        JsonSerializer.SerializeToUtf8Bytes(archived.Snapshot).ShouldBe(original);
    }

    [Theory]
    [InlineData(0)]
    [InlineData(10001)]
    public async Task InvalidDrainCountRefusesBeforeAnyRead(int count)
    {
        var fixture = new SecuritySpoolFixture();
        fixture.Authority.ClearReceivedCalls();
        fixture.Client.ClearReceivedCalls();

        var error = await Should.ThrowAsync<ArgumentOutOfRangeException>(() => fixture.Spool.DrainAsync(count, TestContext.Current.CancellationToken));
        error.ParamName.ShouldBe("maximumCount");
        fixture.Authority.ReceivedCalls().ShouldBeEmpty();
        fixture.Client.ReceivedCalls().ShouldBeEmpty();
    }

    [Theory]
    [InlineData("foreign-scope")]
    [InlineData("invalid-revision")]
    [InlineData("changed-digest")]
    public async Task MalformedPendingTransitionFailsDrainWithoutMutation(string defect)
    {
        var fixture = new SecuritySpoolFixture();
        var before = new SecuritySpoolSnapshot(fixture.Target.InstallationEpoch, 0, []);
        var target = before with { Revision = 1, Records = [new(SecuritySpoolFixture.Intent(), fixture.Clock.Now,
            fixture.Clock.Now.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture), 1, null)] };
        var pending = RecoverableAnchoredState.Prepare(
            fixture.Target.ComponentName + "|system/security-observations/" + fixture.Target.InstallationEpoch, 0, 1, before, target);
        pending = defect switch
        {
            "foreign-scope" => pending with { ScopeId = "foreign" },
            "invalid-revision" => pending with { ExpectedRevision = long.MaxValue, TargetRevision = long.MinValue },
            _ => pending with { TargetDigest = new string('0', 64) },
        };
        byte[] bytes = JsonSerializer.SerializeToUtf8Bytes(pending);
        fixture.PendingBytes = bytes;

        await Should.ThrowAsync<MalformedSecuritySpoolException>(() => fixture.Spool.DrainAsync(1, TestContext.Current.CancellationToken));
        fixture.PendingBytes.ShouldBe(bytes);
        fixture.Persisted.ShouldBeNull();
        fixture.Recorder.ReceivedCalls().ShouldBeEmpty();
    }

    [Fact]
    public async Task ForeignInstallationHeadFailsDrainWithoutMutation()
    {
        var fixture = new SecuritySpoolFixture();
        byte[] persisted = JsonSerializer.SerializeToUtf8Bytes(new SecuritySpoolSnapshot("foreign-installation", 0, []));
        fixture.Persisted = persisted;

        await Should.ThrowAsync<MalformedSecuritySpoolException>(() => fixture.Spool.DrainAsync(1, TestContext.Current.CancellationToken));
        fixture.Persisted.ShouldBe(persisted);
        fixture.Recorder.ReceivedCalls().ShouldBeEmpty();
    }

    /// <summary>Current default encoding remains current; malformed reservation layouts cannot mutate primary or pending bytes.</summary>
    [Theory]
    [InlineData("partial-digest")]
    [InlineData("partial-count")]
    [InlineData("duplicate")]
    [InlineData("wrong-type")]
    [InlineData("negative")]
    public async Task MalformedReservationLayoutsRefuseWithoutMutation(string defect)
    {
        string current = JsonSerializer.Serialize(new SecuritySpoolSnapshot("installed-epoch-1", 0, []));
        JsonSerializer.Serialize(JsonSerializer.Deserialize<SecuritySpoolSnapshot>(current)).ShouldBe(current);
        string malformed = defect switch
        {
            "partial-digest" => current.Replace(",\"ArchiveReservationCount\":0", "", StringComparison.Ordinal),
            "partial-count" => current.Replace(",\"ReservedArchiveDigest\":null", "", StringComparison.Ordinal),
            "duplicate" => current.Replace("\"ArchiveReservationCount\":0", "\"ArchiveReservationCount\":0,\"ArchiveReservationCount\":0", StringComparison.Ordinal),
            "wrong-type" => current.Replace("\"ArchiveReservationCount\":0", "\"ArchiveReservationCount\":\"0\"", StringComparison.Ordinal),
            _ => current.Replace("\"ArchiveReservationCount\":0", "\"ArchiveReservationCount\":-1", StringComparison.Ordinal),
        };
        var f = new SecuritySpoolFixture { Persisted = Encoding.UTF8.GetBytes(malformed) };
        (await f.Spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
        (await f.Spool.ObserveAsync(SecuritySpoolFixture.Intent(), TestContext.Current.CancellationToken)).ShouldBeNull();
        await Should.ThrowAsync<MalformedSecuritySpoolException>(() => f.Spool.DrainAsync(1, TestContext.Current.CancellationToken));
        f.Recorder.ReceivedCalls().ShouldBeEmpty();
        Encoding.UTF8.GetString(f.Persisted).ShouldBe(malformed); f.PendingBytes.ShouldBeNull();
    }

    private static byte[] HistoricalBytes(string name)
    {
        var assembly = typeof(ReplicatedSecurityObservationSpoolTests).Assembly;
        string resource = assembly.GetManifestResourceNames().Single(value => value.EndsWith("." + name + ".json", StringComparison.Ordinal));
        using Stream stream = assembly.GetManifestResourceStream(resource)!;
        using var buffer = new MemoryStream(); stream.CopyTo(buffer); return buffer.ToArray();
    }

    [Fact]
    public async Task LegacySerializedAcknowledgementsAndPendingLocatorsRemainExactAcrossRestart()
    {
        var f=new SecuritySpoolFixture();string day=f.Clock.Now.ToString("yyyy-MM-dd",System.Globalization.CultureInfo.InvariantCulture);
        var first=new SecurityObservationRecord(SecuritySpoolFixture.Intent("legacy-acknowledged"),f.Clock.Now,day,1,null);
        string locator=new Hexalith.EventStore.Contracts.Identity.AggregateIdentity(first.Intent.RoutingTenantId,"agents","SecurityEventLog-"+day).ActorId;
        first=first with { Receipt=new(first.Intent.ObservationId,first.Intent.RoutingTenantId,day,ReplicatedSecurityObservationSpool.IntentDigest(first.Intent),locator,1,"legacy-event") };
        var pending=new SecurityObservationRecord(SecuritySpoolFixture.Intent("legacy-pending"),f.Clock.Now,day,2,null);
        // These are the original five serialized fields; adding source-version support must not rewrite or rehash them.
        byte[] original=JsonSerializer.SerializeToUtf8Bytes(new { first.Intent,first.ObservedAt,first.UtcDay,first.Sequence,first.Receipt });
        JsonSerializer.SerializeToUtf8Bytes(first).ShouldBe(original);
        var state=new SecuritySpoolSnapshot(f.Target.InstallationEpoch,3,[first,pending]);f.Persisted=JsonSerializer.SerializeToUtf8Bytes(state);f.Anchor=3;
        f.AnchorDigest=Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(f.Persisted));
        var restarted=new ReplicatedSecurityObservationSpool(f.Client,f.Clock,f.Authority,f.Recorder);
        (await restarted.LookupAsync(first.Intent,TestContext.Current.CancellationToken)).ShouldBe(first);
        (await restarted.LookupAsync(pending.Intent,TestContext.Current.CancellationToken)).ShouldBe(pending);
        ReplicatedSecurityObservationSpool.SourceStream(pending).ShouldBe(locator);
        (await restarted.DrainAsync(1,TestContext.Current.CancellationToken)).ShouldBe(1);f.Recorded[pending.Intent.ObservationId].SourceStreamId.ShouldBe(locator);
        JsonSerializer.SerializeToUtf8Bytes(f.Read()!.Records[0]).ShouldBe(original);
    }

    /// <summary>Readiness needs the existing recorder on both an empty and fully acknowledged namespace.</summary>
    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public async Task RecorderBindingIsRequiredForReadiness(bool acknowledged)
    {
        var f = new SecuritySpoolFixture();
        if (acknowledged)
        {
            await f.Spool.ObserveAsync(SecuritySpoolFixture.Intent(), TestContext.Current.CancellationToken);
            (await f.Spool.DrainAsync(1, TestContext.Current.CancellationToken)).ShouldBe(1);
        }
        (await f.Spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeTrue();
        (await new ReplicatedSecurityObservationSpool(f.Client, f.Clock, f.Authority).IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
    }

    /// <summary>A full acknowledged carrier archives before new admission; old originals and routing survive restart.</summary>
    [Fact]
    public async Task FullAcknowledgedSpoolContinuesAndKeepsOriginals()
    {
        var f = new SecuritySpoolFixture();
        var records = Enumerable.Range(1, 10000).Select(sequence =>
        {
            var original = new SecurityObservationRecord(SecuritySpoolFixture.Intent("observation-" + sequence), f.Clock.Now,
                f.Clock.Now.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture), sequence, null);
            return original with { Receipt = SecuritySpoolFixture.Receipt(original) };
        }).ToArray();
        var state = new SecuritySpoolSnapshot(f.Target.InstallationEpoch, 20000, records);
        f.Persisted = JsonSerializer.SerializeToUtf8Bytes(state); f.Anchor = state.Revision; f.AnchorDigest = ReplicatedSecurityObservationSpool.StateDigest(state);
        (await f.Spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeTrue();
        (await f.Spool.LookupAsync(records[0].Intent, TestContext.Current.CancellationToken)).ShouldBe(records[0]);
        (await f.Spool.ObserveAsync(records[0].Intent, TestContext.Current.CancellationToken)).ShouldBe(records[0]);
        var next = await f.Spool.ObserveAsync(SecuritySpoolFixture.Intent("new-original"), TestContext.Current.CancellationToken);
        next.ShouldNotBeNull(); next.Sequence.ShouldBe(10001);
        f.Read()!.PageIndex.ShouldBe(1); f.Read()!.Records.Single().ShouldBe(next); f.Archives.Count.ShouldBe(1);
        var restarted = new ReplicatedSecurityObservationSpool(f.Client, f.Clock, f.Authority, f.Recorder);
        (await restarted.LookupAsync(records[0].Intent, TestContext.Current.CancellationToken)).ShouldBe(records[0]);
        (await restarted.ObserveAsync(records[0].Intent, TestContext.Current.CancellationToken)).ShouldBe(records[0]);
        (await restarted.DrainAsync(1, TestContext.Current.CancellationToken)).ShouldBe(1);
        (await restarted.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeTrue();
        byte[] archived = f.ArchiveAt(0); f.RemoveArchive(0);
        (await restarted.LookupAsync(records[0].Intent, TestContext.Current.CancellationToken)).ShouldBeNull();
        (await restarted.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
        f.SetArchive(0, archived);
        f.PendingBytes.ShouldBeNull(); f.PhysicalAppends.ShouldBe(1);
    }

    /// <summary>Two variable-size linked pages preserve the oldest original and a missing middle page blocks every archived proof.</summary>
    [Fact]
    public async Task TwoArchivedPagesRequireCompleteChainForOldestOriginal()
    {
        var f = new SecuritySpoolFixture();
        var oldestIntent = SecuritySpoolFixture.Intent("oldest") with { RetainedServerReceiptKey = "server-oldest" };
        var middleIntent = SecuritySpoolFixture.Intent("middle") with { RetainedServerReceiptKey = "server-middle" };
        SecurityObservationRecord Original(SecurityObservationIntent intent, long sequence)
        {
            var pending = new SecurityObservationRecord(intent, f.Clock.Now, f.Clock.Now.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture), sequence, null);
            return pending with { Receipt = SecuritySpoolFixture.Receipt(pending) };
        }
        var oldest = Original(oldestIntent, 1); var middle = Original(middleIntent, 2);
        var first = new SecuritySpoolSnapshot(f.Target.InstallationEpoch, 2, [oldest]);
        var page0 = new SecuritySpoolArchivePage(0, first, null);
        string digest0 = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(page0)));
        var second = new SecuritySpoolSnapshot(f.Target.InstallationEpoch, 5, [middle])
            { PageIndex = 1, ArchivedObservedCount = 1, ArchivedAcknowledgedCount = 1, ArchiveHeadDigest = digest0 };
        var page1 = new SecuritySpoolArchivePage(1, second, digest0);
        string digest1 = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(page1)));
        var head = new SecuritySpoolSnapshot(f.Target.InstallationEpoch, 6, [])
            { PageIndex = 2, ArchivedObservedCount = 2, ArchivedAcknowledgedCount = 2, ArchiveHeadDigest = digest1 };
        f.SetArchive(0, JsonSerializer.SerializeToUtf8Bytes(page0)); f.SetArchive(1, JsonSerializer.SerializeToUtf8Bytes(page1));
        f.Persisted = JsonSerializer.SerializeToUtf8Bytes(head); f.Anchor = head.Revision; f.AnchorDigest = ReplicatedSecurityObservationSpool.StateDigest(head);
        var restarted = new ReplicatedSecurityObservationSpool(f.Client, f.Clock, f.Authority, f.Recorder);
        (await restarted.LookupAsync(oldestIntent, TestContext.Current.CancellationToken)).ShouldBe(oldest);
        byte[] middlePage = f.ArchiveAt(1);
        string middleKey = f.ArchiveKey(1, middlePage);
        var tampered = JsonSerializer.Deserialize<SecuritySpoolArchivePage>(middlePage)!;
        var changed = tampered.Snapshot.Records.Single() with
        { Receipt = tampered.Snapshot.Records.Single().Receipt! with { EventId = "valid-but-foreign-page-content" } };
        f.Archives[middleKey] = JsonSerializer.SerializeToUtf8Bytes(tampered with { Snapshot = tampered.Snapshot with { Records = [changed] } });
        (await restarted.LookupAsync(oldestIntent, TestContext.Current.CancellationToken)).ShouldBeNull();
        (await restarted.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
        f.Archives[middleKey] = middlePage;
        var overstated = head with { Revision = head.Revision + 2, ArchivedObservedCount = 3, ArchivedAcknowledgedCount = 3 };
        f.Persisted = JsonSerializer.SerializeToUtf8Bytes(overstated); f.Anchor = overstated.Revision;
        f.AnchorDigest = ReplicatedSecurityObservationSpool.StateDigest(overstated);
        (await restarted.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
        f.Persisted = JsonSerializer.SerializeToUtf8Bytes(head); f.Anchor = head.Revision;
        f.AnchorDigest = ReplicatedSecurityObservationSpool.StateDigest(head);
        var duplicatePending = new SecurityObservationRecord(oldestIntent, f.Clock.Now,
            f.Clock.Now.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture), 2, null);
        var duplicatePage = page1 with { Snapshot = second with { Records = [duplicatePending with { Receipt = SecuritySpoolFixture.Receipt(duplicatePending) }] } };
        byte[] duplicateBytes = JsonSerializer.SerializeToUtf8Bytes(duplicatePage);
        f.RemoveArchive(1); f.SetArchive(1, duplicateBytes);
        var duplicateHead = head with { ArchiveHeadDigest = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(duplicateBytes)) };
        f.Persisted = JsonSerializer.SerializeToUtf8Bytes(duplicateHead); f.AnchorDigest = ReplicatedSecurityObservationSpool.StateDigest(duplicateHead);
        (await restarted.LookupAsync(oldestIntent, TestContext.Current.CancellationToken)).ShouldBeNull();
        f.RemoveArchive(1); f.SetArchive(1, middlePage);
        f.Persisted = JsonSerializer.SerializeToUtf8Bytes(head); f.AnchorDigest = ReplicatedSecurityObservationSpool.StateDigest(head);
        var exact = await restarted.LookupOriginalAsync(new("server-oldest", oldestIntent.ReasonCode, oldestIntent.UntrustedFieldsHmac, oldestIntent.DigestKeyVersion), TestContext.Current.CancellationToken);
        exact.IsAvailable.ShouldBeTrue(); exact.Record.ShouldBe(oldest);
        (await restarted.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeTrue();
        f.RemoveArchive(1);
        (await restarted.LookupAsync(oldestIntent, TestContext.Current.CancellationToken)).ShouldBeNull();
        (await restarted.LookupOriginalAsync(new("server-oldest", oldestIntent.ReasonCode, oldestIntent.UntrustedFieldsHmac, oldestIntent.DigestKeyVersion), TestContext.Current.CancellationToken)).IsAvailable.ShouldBeFalse();
        (await restarted.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
        (await restarted.ObserveAsync(SecuritySpoolFixture.Intent("new-after-gap"), TestContext.Current.CancellationToken)).ShouldBeNull();
        f.SetArchive(1, middlePage);
        (await restarted.LookupAsync(oldestIntent, TestContext.Current.CancellationToken)).ShouldBe(oldest);
    }

    /// <summary>Sixteen authenticated pages are the finite local envelope; a seventeenth rollover refuses without discarding the acknowledged head.</summary>
    [Fact]
    public async Task ArchivePageCeilingRefusesSeventeenthRolloverWithoutChangingHead()
    {
        var f = new SecuritySpoolFixture(); string prior = SeedSixteenPages(f);
        var records = Enumerable.Range(17, 10000).Select(sequence =>
        {
            var pending = new SecurityObservationRecord(SecuritySpoolFixture.Intent("head-" + sequence), f.Clock.Now,
                f.Clock.Now.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture), sequence, null);
            return pending with { Receipt = SecuritySpoolFixture.Receipt(pending) };
        }).ToArray();
        var head = new SecuritySpoolSnapshot(f.Target.InstallationEpoch, 20048, records)
        { PageIndex = 16, ArchivedObservedCount = 16, ArchivedAcknowledgedCount = 16, ArchiveHeadDigest = prior };
        f.Persisted = JsonSerializer.SerializeToUtf8Bytes(head); f.Anchor = head.Revision; f.AnchorDigest = ReplicatedSecurityObservationSpool.StateDigest(head);
        byte[] before = f.Persisted.ToArray();
        (await f.Spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
        (await f.Spool.ObserveAsync(SecuritySpoolFixture.Intent("seventeenth-page"), TestContext.Current.CancellationToken)).ShouldBeNull();
        f.Persisted.ShouldBe(before); f.Archives.Count.ShouldBe(16); f.PendingBytes.ShouldBeNull();
        (await f.Spool.LookupAsync(records[0].Intent, TestContext.Current.CancellationToken)).ShouldBe(records[0]);
    }

    /// <summary>At the finite page ceiling, a byte-full acknowledged head cannot claim no-argument readiness for one worst-case valid original and receipt.</summary>
    [Fact]
    public async Task FinalPageReadinessReservesWorstCaseNextObservation()
    {
        var f = new SecuritySpoolFixture(); string prior = SeedSixteenPages(f);
        SecurityObservationRecord Seed(int sequence)
        {
            var intent = SecuritySpoolFixture.Intent("ceiling-" + sequence + new string('o', 1600)) with
            { RetainedServerReceiptKey = "server-" + sequence + new string('r', 1600), DigestKeyVersion = new string('k', 1600) };
            var pending = new SecurityObservationRecord(intent, f.Clock.Now, f.Clock.Now.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture), sequence, null);
            return pending with { Receipt = SecuritySpoolFixture.Receipt(pending) };
        }
        int perRecord = JsonSerializer.SerializeToUtf8Bytes(Seed(17)).Length + 1;
        var records = Enumerable.Range(17, (RecoverableAnchoredState.MaximumPendingBytes - 180000) / perRecord).Select(Seed).ToList();
        SecuritySpoolSnapshot Head() => new(f.Target.InstallationEpoch, 48 + records.Count * 2L, records.ToArray())
        { PageIndex = 16, ArchivedObservedCount = 16, ArchivedAcknowledgedCount = 16, ArchiveHeadDigest = prior };
        while (JsonSerializer.SerializeToUtf8Bytes(Head()).Length > RecoverableAnchoredState.MaximumPendingBytes - 130000) { records.RemoveAt(records.Count - 1); }
        while (JsonSerializer.SerializeToUtf8Bytes(Head()).Length < RecoverableAnchoredState.MaximumPendingBytes - 240000) { records.Add(Seed(records.Count + 17)); }
        records.Count.ShouldBeLessThan(10000);
        var head = Head();
        int currentBytes = JsonSerializer.SerializeToUtf8Bytes(head).Length;
        currentBytes.ShouldBeLessThan(RecoverableAnchoredState.MaximumPendingBytes);
        currentBytes.ShouldBeGreaterThan(RecoverableAnchoredState.MaximumPendingBytes - 262144);
        f.Persisted = JsonSerializer.SerializeToUtf8Bytes(head); f.Anchor = head.Revision;
        f.AnchorDigest = ReplicatedSecurityObservationSpool.StateDigest(head);
        (await CreateCapacityTestSpool(f).IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
        f.Read()!.Revision.ShouldBe(head.Revision); f.Archives.Count.ShouldBe(16); f.PendingBytes.ShouldBeNull();
    }

    /// <summary>At the page ceiling, readiness holds when the acknowledged head still fits one worst-case observation and its reserved receipt.</summary>
    [Fact]
    public async Task FinalPageReadinessHoldsWhenWorstCaseObservationFits()
    {
        var f = new SecuritySpoolFixture(); string prior = SeedSixteenPages(f);
        const int worstCase = 262144;
        SecurityObservationRecord Seed(int sequence)
        {
            var intent = SecuritySpoolFixture.Intent("room-" + sequence + new string('o', 1600)) with
            { RetainedServerReceiptKey = "server-" + sequence + new string('r', 1600), DigestKeyVersion = new string('k', 1600) };
            var pending = new SecurityObservationRecord(intent, f.Clock.Now, f.Clock.Now.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture), sequence, null);
            return pending with { Receipt = SecuritySpoolFixture.Receipt(pending) };
        }
        int perRecord = JsonSerializer.SerializeToUtf8Bytes(Seed(17)).Length + 1;
        var records = Enumerable.Range(17, Math.Max(1, (RecoverableAnchoredState.MaximumPendingBytes - worstCase - 180000) / perRecord)).Select(Seed).ToList();
        SecuritySpoolSnapshot Head() => new(f.Target.InstallationEpoch, 48 + records.Count * 2L, records.ToArray())
        { PageIndex = 16, ArchivedObservedCount = 16, ArchivedAcknowledgedCount = 16, ArchiveHeadDigest = prior };
        int Upper(SecuritySpoolSnapshot snapshot) => JsonSerializer.SerializeToUtf8Bytes(snapshot with
        { Revision = long.MaxValue, DrainRevision = long.MaxValue, DrainAfterSequence = long.MaxValue }).Length;
        while (records.Count > 1 && Upper(Head()) + worstCase > RecoverableAnchoredState.MaximumPendingBytes) { records.RemoveAt(records.Count - 1); }
        while (records.Count < 9998 && Upper(Head()) + worstCase <= RecoverableAnchoredState.MaximumPendingBytes)
        {
            records.Add(Seed(records.Count + 17));
            if (Upper(Head()) + worstCase > RecoverableAnchoredState.MaximumPendingBytes) { records.RemoveAt(records.Count - 1); break; }
        }
        records.Count.ShouldBeGreaterThan(0); records.Count.ShouldBeLessThan(10000);
        var head = Head();
        (Upper(head) + worstCase).ShouldBeLessThanOrEqualTo(RecoverableAnchoredState.MaximumPendingBytes);
        records.Add(Seed(records.Count + 17));
        (Upper(Head()) + worstCase).ShouldBeGreaterThan(RecoverableAnchoredState.MaximumPendingBytes);
        records.RemoveAt(records.Count - 1);
        head = Head();
        f.Persisted = JsonSerializer.SerializeToUtf8Bytes(head); f.Anchor = head.Revision;
        f.AnchorDigest = ReplicatedSecurityObservationSpool.StateDigest(head);
        (await CreateCapacityTestSpool(f).IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeTrue();
        f.Archives.Count.ShouldBe(16); f.Read()!.PageIndex.ShouldBe(16); f.Read()!.ReservedArchiveDigest.ShouldBeNull();
        f.PendingBytes.ShouldBeNull();
    }

    /// <summary>A reserved head whose archive page save fails creates no carrier; restart writes that one page and finalizes the same rollover.</summary>
    [Fact]
    public async Task ReservationBeforeMissingPageRecoversOneArchiveOnRestart()
    {
        var f = new SecuritySpoolFixture(); var originals = SeedFullAcknowledgedHead(f);
        f.FailNextArchiveSave = true;
        var next = SecuritySpoolFixture.Intent("before-page");
        (await f.Spool.ObserveAsync(next, TestContext.Current.CancellationToken)).ShouldBeNull();
        f.Archives.ShouldBeEmpty(); f.Read()!.PageIndex.ShouldBe(0); f.Read()!.Records.Count.ShouldBe(10000);
        f.Read()!.ReservedArchiveDigest.ShouldNotBeNullOrWhiteSpace(); f.PendingBytes.ShouldBeNull();
        var restarted = new ReplicatedSecurityObservationSpool(f.Client, f.Clock, f.Authority, f.Recorder);
        (await restarted.ObserveAsync(next, TestContext.Current.CancellationToken)).ShouldNotBeNull();
        f.Archives.Count.ShouldBe(1); f.Read()!.PageIndex.ShouldBe(1); f.Read()!.ReservedArchiveDigest.ShouldBeNull();
        (await restarted.LookupAsync(originals[0].Intent, TestContext.Current.CancellationToken)).ShouldBe(originals[0]);
    }

    /// <summary>A durable immutable archive written after head reservation and before finalization survives the failed conditional stage and exact restart retry.</summary>
    [Fact]
    public async Task ArchivePersistedBeforeHeadTransitionRecoversOriginalOnRestart()
    {
        var f = new SecuritySpoolFixture(); var originals = SeedFullAcknowledgedHead(f);
        f.FaultSnapshotSave = 2;
        var next = SecuritySpoolFixture.Intent("after-fault");
        (await f.Spool.ObserveAsync(next, TestContext.Current.CancellationToken)).ShouldBeNull();
        f.Archives.Count.ShouldBe(1); f.Read()!.PageIndex.ShouldBe(0); f.Read()!.Records.Count.ShouldBe(10000);
        f.Read()!.ReservedArchiveDigest.ShouldNotBeNullOrWhiteSpace();
        f.FaultSnapshotSave = 0;
        var restarted = new ReplicatedSecurityObservationSpool(f.Client, f.Clock, f.Authority, f.Recorder);
        (await restarted.ObserveAsync(next, TestContext.Current.CancellationToken)).ShouldNotBeNull();
        f.Archives.Count.ShouldBe(1); f.Read()!.PageIndex.ShouldBe(1); f.Read()!.ReservedArchiveDigest.ShouldBeNull();
        (await restarted.LookupAsync(originals[0].Intent, TestContext.Current.CancellationToken)).ShouldBe(originals[0]);
    }

    /// <summary>A failed reservation completion still returns an exact original on the reserved head or its archive, and does not admit a new intent.</summary>
    [Fact]
    public async Task FailedReservationCompletionReturnsRetainedOriginalAndDoesNotAdmit()
    {
        var f = new SecuritySpoolFixture();
        var records = InstallReservedAcknowledgedHead(f, savePage: false);
        f.FailNextArchiveSave = true;
        (await f.Spool.ObserveAsync(records[0].Intent, TestContext.Current.CancellationToken)).ShouldBe(records[0]);
        f.FailNextArchiveSave = true;
        (await f.Spool.ObserveAsync(SecuritySpoolFixture.Intent("new-while-reserved"), TestContext.Current.CancellationToken)).ShouldBeNull();
        f.Archives.ShouldBeEmpty(); f.Read()!.ReservedArchiveDigest.ShouldNotBeNullOrWhiteSpace(); f.Read()!.Records.Count.ShouldBe(records.Length);

        var archived = new SecuritySpoolFixture();
        string prior = SeedArchivePages(archived, 1);
        var retained = JsonSerializer.Deserialize<SecuritySpoolArchivePage>(archived.ArchiveAt(0))!.Snapshot.Records.Single();
        var pending = new SecurityObservationRecord(SecuritySpoolFixture.Intent("reserved-head"), archived.Clock.Now,
            archived.Clock.Now.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture), 2, null);
        var head = pending with { Receipt = SecuritySpoolFixture.Receipt(pending) };
        var carrier = new SecuritySpoolSnapshot(archived.Target.InstallationEpoch, 5, [head])
        { PageIndex = 1, ArchivedObservedCount = 1, ArchivedAcknowledgedCount = 1, ArchiveHeadDigest = prior };
        byte[] page = JsonSerializer.SerializeToUtf8Bytes(new SecuritySpoolArchivePage(1, carrier, prior));
        var reserved = carrier with { Revision = 6, ReservedArchiveDigest = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(page)) };
        archived.Persisted = JsonSerializer.SerializeToUtf8Bytes(reserved); archived.Anchor = reserved.Revision;
        archived.AnchorDigest = ReplicatedSecurityObservationSpool.StateDigest(reserved); archived.FailNextArchiveSave = true;
        (await archived.Spool.ObserveAsync(retained.Intent, TestContext.Current.CancellationToken)).ShouldBe(retained);
        archived.Archives.Count.ShouldBe(1); archived.Read()!.ReservedArchiveDigest.ShouldNotBeNullOrWhiteSpace(); archived.Read()!.Records.Single().ShouldBe(head);
    }

    /// <summary>Drain and readiness finish one interrupted reservation on a short acknowledged head, whether or not its page was already saved.</summary>
    [Theory]
    [InlineData("drain", false)]
    [InlineData("drain", true)]
    [InlineData("ready", false)]
    [InlineData("ready", true)]
    public async Task InterruptedShortReservationFinalizesFromDrainOrReadiness(string operation, bool pageSaved)
    {
        var f = new SecuritySpoolFixture();
        InstallReservedAcknowledgedHead(f, pageSaved);
        if (operation == "ready" && !pageSaved)
        {
            f.FailNextArchiveSave = true;
            (await f.Spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
            f.Archives.ShouldBeEmpty(); f.Read()!.ReservedArchiveDigest.ShouldNotBeNullOrWhiteSpace(); f.PendingBytes.ShouldBeNull();
        }
        if (operation == "drain") { (await f.Spool.DrainAsync(1, TestContext.Current.CancellationToken)).ShouldBe(0); }
        else { (await f.Spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeTrue(); }
        f.Archives.Count.ShouldBe(1); f.Read()!.PageIndex.ShouldBe(1); f.Read()!.ReservedArchiveDigest.ShouldBeNull(); f.Read()!.Records.ShouldBeEmpty();
    }

    [Fact]
    public async Task StructurallyReadableDivergentReservedArchiveFailsDrain()
    {
        var fixture = new SecuritySpoolFixture();
        InstallReservedAcknowledgedHead(fixture, savePage: true);
        string key = fixture.Archives.Keys.Single();
        var page = JsonSerializer.Deserialize<SecuritySpoolArchivePage>(fixture.Archives[key])!;
        byte[] divergent = JsonSerializer.SerializeToUtf8Bytes(page with { PageIndex = 1 });
        fixture.Archives[key] = divergent;
        byte[] reserved = fixture.Persisted!;

        await Should.ThrowAsync<MalformedSecuritySpoolException>(() => fixture.Spool.DrainAsync(1, TestContext.Current.CancellationToken));
        fixture.Persisted.ShouldBe(reserved);
        fixture.Archives[key].ShouldBe(divergent);
        fixture.Recorder.ReceivedCalls().ShouldBeEmpty();
    }

    /// <summary>A persisted reservation digest that does not match its carrier fails closed before lookup can return that head.</summary>
    [Fact]
    public async Task MismatchedReservationDigestDeniesLookup()
    {
        var f = new SecuritySpoolFixture();
        var head = InstallReservedAcknowledgedHead(f, savePage: false)[0];
        var reserved = f.Read()! with { ReservedArchiveDigest = new string('A', 64) };
        byte[] persisted = JsonSerializer.SerializeToUtf8Bytes(reserved);
        f.Persisted = persisted; f.Anchor = reserved.Revision; f.AnchorDigest = ReplicatedSecurityObservationSpool.StateDigest(reserved);
        (await f.Spool.LookupAsync(head.Intent, TestContext.Current.CancellationToken)).ShouldBeNull();
        f.Persisted.ShouldBe(persisted); f.Archives.ShouldBeEmpty();
    }

    /// <summary>An orphan from a smaller acknowledged predecessor cannot reserve the anchored head's content-addressed rollover slot.</summary>
    [Fact]
    public async Task StalePartialPageAtSameIndexCannotBlockCurrentRollover()
    {
        var f = new SecuritySpoolFixture(); var originals = SeedFullAcknowledgedHead(f);
        var partial = new SecuritySpoolSnapshot(f.Target.InstallationEpoch, 19998, originals.Take(9999).ToArray());
        byte[] orphan = JsonSerializer.SerializeToUtf8Bytes(new SecuritySpoolArchivePage(0, partial, null));
        f.SetArchive(0, orphan);
        (await f.Spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeTrue();
        var next = await f.Spool.ObserveAsync(SecuritySpoolFixture.Intent("after-stale-page"), TestContext.Current.CancellationToken);
        next.ShouldNotBeNull(); next.Sequence.ShouldBe(10001);
        f.Archives.Count.ShouldBe(2); f.Read()!.PageIndex.ShouldBe(1);
        (await f.Spool.LookupAsync(originals[0].Intent, TestContext.Current.CancellationToken)).ShouldBe(originals[0]);
        f.Archives[f.ArchiveKey(0, orphan)].ShouldBe(orphan);
    }

    /// <summary>One caller pauses after immutable page persistence while a competing rollover advances the head; restart retains both exact new intents.</summary>
    [Fact]
    public async Task ConcurrentRolloverRetainsOnePageAndBothNewIntents()
    {
        var f = new SecuritySpoolFixture(); var originals = SeedFullAcknowledgedHead(f);
        var a = SecuritySpoolFixture.Intent("concurrent-a"); var b = SecuritySpoolFixture.Intent("concurrent-b");
        var entered = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var release = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        int gated = 0;
        f.Client.GetStateAndETagAsync<SecuritySpoolArchivePage>(f.Target.ComponentName, Arg.Any<string>(), Arg.Any<Dapr.Client.ConsistencyMode?>(),
            Arg.Any<IReadOnlyDictionary<string, string>>(), Arg.Any<CancellationToken>()).Returns(async call =>
        {
            string key = call.ArgAt<string>(1);
            long index = long.Parse(key.Split('/')[^2], System.Globalization.CultureInfo.InvariantCulture);
            if (!f.Archives.TryGetValue(key, out var bytes)) { return (null!, "0"); }
            if (index == 0 && Interlocked.Exchange(ref gated, 1) == 0) { entered.TrySetResult(); await release.Task; }
            return (JsonSerializer.Deserialize<SecuritySpoolArchivePage>(bytes)!, "1");
        });
        var first = f.Spool.ObserveAsync(a, TestContext.Current.CancellationToken);
        await entered.Task.WaitAsync(TimeSpan.FromSeconds(30), TestContext.Current.CancellationToken);
        SecurityObservationRecord? observedB;
        try { observedB = await f.Spool.ObserveAsync(b, TestContext.Current.CancellationToken); }
        finally { release.TrySetResult(); }
        observedB.ShouldNotBeNull();
        (await first).ShouldBeNull();
        var restarted = new ReplicatedSecurityObservationSpool(f.Client, f.Clock, f.Authority, f.Recorder);
        var observedA = await restarted.ObserveAsync(a, TestContext.Current.CancellationToken);
        observedA.ShouldNotBeNull(); observedA.Sequence.ShouldBe(10002);
        (await restarted.ObserveAsync(b, TestContext.Current.CancellationToken)).ShouldBe(observedB);
        f.Archives.Count.ShouldBe(1); f.Read()!.Records.Count.ShouldBe(2);
        (await restarted.LookupAsync(originals[0].Intent, TestContext.Current.CancellationToken)).ShouldBe(originals[0]);
    }

    /// <summary>Repeated overlapping rollovers keep one physical page per finalized reservation and never pass the sixteen-page envelope.</summary>
    [Fact]
    public async Task RepeatedRolloverRaceRetainsOnePagePerSuccessfulArchive()
    {
        var f = new SecuritySpoolFixture();
        var spool = CreateCapacityTestSpool(f);
        string prior = SeedArchivePages(f, 15);
        var originals = Enumerable.Range(1, 10000).Select(sequence =>
        {
            var pending = new SecurityObservationRecord(SecuritySpoolFixture.Intent("race-seed-" + sequence), f.Clock.Now,
                f.Clock.Now.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture), sequence + 15L, null);
            return pending with { Receipt = SecuritySpoolFixture.Receipt(pending) };
        }).ToArray();
        var head = new SecuritySpoolSnapshot(f.Target.InstallationEpoch, 20045, originals)
        { PageIndex = 15, ArchivedObservedCount = 15, ArchivedAcknowledgedCount = 15, ArchiveHeadDigest = prior };
        f.Persisted = JsonSerializer.SerializeToUtf8Bytes(head); f.Anchor = head.Revision;
        f.AnchorDigest = ReplicatedSecurityObservationSpool.StateDigest(head);
        var entered = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var release = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        int gated = 0;
        f.Client.GetStateAndETagAsync<SecuritySpoolArchivePage>(f.Target.ComponentName, Arg.Any<string>(), Arg.Any<Dapr.Client.ConsistencyMode?>(),
            Arg.Any<IReadOnlyDictionary<string, string>>(), Arg.Any<CancellationToken>()).Returns(async call =>
        {
            string key = call.ArgAt<string>(1);
            long index = long.Parse(key.Split('/')[^2], System.Globalization.CultureInfo.InvariantCulture);
            if (!f.Archives.TryGetValue(key, out var bytes)) { return (null!, "0"); }
            if (index == 15 && Interlocked.Exchange(ref gated, 1) == 0) { entered.TrySetResult(); await release.Task; }
            return (JsonSerializer.Deserialize<SecuritySpoolArchivePage>(bytes)!, "1");
        });
        var firstIntent = SecuritySpoolFixture.Intent("repeat-race-a");
        var first = spool.ObserveAsync(firstIntent, TestContext.Current.CancellationToken);
        SecurityObservationRecord? second; SecurityObservationRecord? third;
        try
        {
            Task gate = await Task.WhenAny(entered.Task, first).WaitAsync(TimeSpan.FromSeconds(30), TestContext.Current.CancellationToken);
            gate.ShouldBeSameAs(entered.Task, "The first observation must persist the final archive page before either contender proceeds.");
            second = await spool.ObserveAsync(SecuritySpoolFixture.Intent("repeat-race-b"), TestContext.Current.CancellationToken);
            third = await spool.ObserveAsync(SecuritySpoolFixture.Intent("repeat-race-c"), TestContext.Current.CancellationToken);
        }
        finally { release.TrySetResult(); }
        second.ShouldNotBeNull(); third.ShouldNotBeNull();
        (await first).ShouldBeNull();
        f.Archives.Count.ShouldBe(16); f.Read()!.PageIndex.ShouldBe(16); f.Read()!.ReservedArchiveDigest.ShouldBeNull();
        var restarted = CreateCapacityTestSpool(f);
        (await restarted.ObserveAsync(firstIntent, TestContext.Current.CancellationToken)).ShouldNotBeNull();
        (await restarted.ObserveAsync(SecuritySpoolFixture.Intent("repeat-race-d"), TestContext.Current.CancellationToken)).ShouldNotBeNull();
        f.Archives.Count.ShouldBe(16); f.Read()!.PageIndex.ShouldBe(16);
        (await restarted.LookupAsync(originals[0].Intent, TestContext.Current.CancellationToken)).ShouldBe(originals[0]);
        f.Archives.Count.ShouldBe(16); f.Read()!.PageIndex.ShouldBe(16);
    }

    /// <summary>Pending admission reserves enough bytes for a later maximal exact recorder receipt, so drain can acknowledge and archive the original.</summary>
    [Fact]
    public async Task NearByteLimitAdmissionReservesFutureReceiptBeforeAcknowledgment()
    {
        var f = new SecuritySpoolFixture();
        var spool = CreateCapacityTestSpool(f);
        SecurityObservationRecord Seed(int sequence)
        {
            var intent = SecuritySpoolFixture.Intent("seed-" + sequence + new string('o', 1600)) with
            { RetainedServerReceiptKey = "server-" + sequence + new string('r', 1600), DigestKeyVersion = new string('k', 1600) };
            var pending = new SecurityObservationRecord(intent, f.Clock.Now, f.Clock.Now.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture), sequence, null);
            return pending with { Receipt = SecuritySpoolFixture.Receipt(pending) with { EventId = "e" } };
        }
        var nextIntent = SecuritySpoolFixture.Intent("pending-after-near-full-head");
        int bound = RecoverableAnchoredState.MaximumPendingBytes;
        int perRecord = JsonSerializer.SerializeToUtf8Bytes(Seed(1)).Length + 1;
        int count = (bound - 20000) / perRecord;
        var records = Enumerable.Range(1, count).Select(Seed).ToList();
        int CandidateBytes()
        {
            var pending = new SecurityObservationRecord(nextIntent, f.Clock.Now, f.Clock.Now.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture), records.Count + 1L, null);
            return JsonSerializer.SerializeToUtf8Bytes(new SecuritySpoolSnapshot(f.Target.InstallationEpoch, records.Count * 2L + 1, records.Append(pending).ToArray())).Length;
        }
        while (CandidateBytes() > bound - 500) { records.RemoveAt(records.Count - 1); }
        int remaining = bound - 500 - CandidateBytes();
        for (int index = records.Count - 1; remaining > 0 && index >= 0; index--)
        {
            int fill = Math.Min(remaining, 2047);
            var record = records[index];
            records[index] = record with { Receipt = record.Receipt! with { EventId = "e" + new string('e', fill) } };
            remaining -= fill;
        }
        remaining.ShouldBe(0); records.Count.ShouldBeLessThan(10000); CandidateBytes().ShouldBe(bound - 500);
        var wouldBePending = new SecurityObservationRecord(nextIntent, f.Clock.Now, f.Clock.Now.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture), records.Count + 1L, null);
        var maximalReceipt = SecuritySpoolFixture.Receipt(wouldBePending) with { EventId = new string('\0', 2048) };
        var stranded = new SecuritySpoolSnapshot(f.Target.InstallationEpoch, records.Count * 2L + 2,
            records.Append(wouldBePending with { Receipt = maximalReceipt }).ToArray());
        JsonSerializer.SerializeToUtf8Bytes(stranded).Length.ShouldBeGreaterThan(bound);
        var head = new SecuritySpoolSnapshot(f.Target.InstallationEpoch, records.Count * 2L, records.ToArray());
        f.Persisted = JsonSerializer.SerializeToUtf8Bytes(head); f.Anchor = head.Revision;
        f.AnchorDigest = ReplicatedSecurityObservationSpool.StateDigest(head);
        var observed = await spool.ObserveAsync(nextIntent, TestContext.Current.CancellationToken);
        observed.ShouldNotBeNull(); observed.Sequence.ShouldBe(records.Count + 1L);
        f.Archives.Count.ShouldBe(1); f.Read()!.PageIndex.ShouldBe(1); f.Read()!.Records.Single().ShouldBe(observed);
        f.Recorded[nextIntent.ObservationId] = SecuritySpoolFixture.Receipt(observed) with { EventId = maximalReceipt.EventId };
        (await spool.DrainAsync(1, TestContext.Current.CancellationToken)).ShouldBe(1);
        f.Read()!.Records.Single().Receipt.ShouldBe(f.Recorded[nextIntent.ObservationId]);
        f.PendingBytes.ShouldBeNull();
        (await spool.LookupAsync(records[0].Intent, TestContext.Current.CancellationToken)).ShouldBe(records[0]);
    }

    /// <summary>Admission reserves the future maximal receipt of every older pending original, not only the newly proposed observation.</summary>
    [Fact]
    public async Task NearLimitSeveralPendingOriginalsCannotBeStrandedByOneMoreAdmission()
    {
        var f = new SecuritySpoolFixture(); int bound = RecoverableAnchoredState.MaximumPendingBytes;
        SecurityObservationRecord Seed(int sequence)
        {
            var intent = SecuritySpoolFixture.Intent("seed-" + sequence + new string('o', 1600)) with
            { RetainedServerReceiptKey = "server-" + sequence + new string('r', 1600), DigestKeyVersion = new string('k', 1600) };
            var pending = new SecurityObservationRecord(intent, f.Clock.Now, f.Clock.Now.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture), sequence, null);
            return pending with { Receipt = SecuritySpoolFixture.Receipt(pending) with { EventId = "e" } };
        }
        var nextIntent = SecuritySpoolFixture.Intent("proposed-after-two-pending");
        int perRecord = JsonSerializer.SerializeToUtf8Bytes(Seed(1)).Length + 1;
        var records = Enumerable.Range(1, (bound - 30000) / perRecord).Select(Seed).ToList();
        int ProposedBytes()
        {
            var proposed = new SecurityObservationRecord(nextIntent, f.Clock.Now, f.Clock.Now.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture), records.Count + 1L, null);
            return JsonSerializer.SerializeToUtf8Bytes(new SecuritySpoolSnapshot(f.Target.InstallationEpoch, records.Count * 2L + 1, records.Append(proposed).ToArray())).Length;
        }
        while (ProposedBytes() > bound - 30000) { records.RemoveAt(records.Count - 1); }
        int fillRemaining = bound - 30000 - ProposedBytes();
        for (int index = records.Count - 3; fillRemaining > 0 && index >= 0; index--)
        {
            int fill = Math.Min(fillRemaining, 2047);
            records[index] = records[index] with { Receipt = records[index].Receipt! with { EventId = "e" + new string('e', fill) } };
            fillRemaining -= fill;
        }
        fillRemaining.ShouldBe(0);
        records[^1] = records[^1] with { Receipt = null };
        records[^2] = records[^2] with { Receipt = null };
        var pendingNext = new SecurityObservationRecord(nextIntent, f.Clock.Now, f.Clock.Now.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture), records.Count + 1L, null);
        var candidate = records.Append(pendingNext).ToArray();
        SecurityObservationRecord Reserved(SecurityObservationRecord record) => record.Receipt is not null ? record : record with
        { Receipt = SecuritySpoolFixture.Receipt(record) with { SourceRevision = long.MaxValue, EventId = new string('\0', 2048) } };
        int projectedRevision = records.Count * 2 - 2 + 1;
        var onlyNew = new SecuritySpoolSnapshot(f.Target.InstallationEpoch, projectedRevision, records.Append(Reserved(pendingNext)).ToArray());
        var allPending = onlyNew with { Records = candidate.Select(Reserved).ToArray() };
        JsonSerializer.SerializeToUtf8Bytes(new SecuritySpoolSnapshot(f.Target.InstallationEpoch, projectedRevision - 1, records.Select(Reserved).ToArray())).Length.ShouldBeLessThanOrEqualTo(bound);
        JsonSerializer.SerializeToUtf8Bytes(onlyNew).Length.ShouldBeLessThanOrEqualTo(bound);
        JsonSerializer.SerializeToUtf8Bytes(allPending).Length.ShouldBeGreaterThan(bound);
        var head = new SecuritySpoolSnapshot(f.Target.InstallationEpoch, projectedRevision - 1, records.ToArray());
        f.Persisted = JsonSerializer.SerializeToUtf8Bytes(head); f.Anchor = head.Revision; f.AnchorDigest = ReplicatedSecurityObservationSpool.StateDigest(head);
        byte[] before = f.Persisted.ToArray();
        (await CreateCapacityTestSpool(f).ObserveAsync(nextIntent, TestContext.Current.CancellationToken)).ShouldBeNull();
        f.Persisted.ShouldBe(before); f.PendingBytes.ShouldBeNull(); f.Archives.Count.ShouldBe(0);
    }

    /// <summary>An out-of-contract recorder event identity cannot be acknowledged or used to mutate the pending original.</summary>
    [Theory]
    [InlineData("ascii")][InlineData("multibyte")][InlineData("invalid-utf16")]
    public async Task OversizedRecorderEventIdFailsClosedWithoutChangingPendingOriginal(string vector)
    {
        var f = new SecuritySpoolFixture();
        var original = await f.Spool.ObserveAsync(SecuritySpoolFixture.Intent(), TestContext.Current.CancellationToken);
        original.ShouldNotBeNull();
        string eventId = vector switch
        {
            "multibyte" => new string('é', 1025),
            "invalid-utf16" => new string('\uD800', 1),
            _ => new string('e', 2049),
        };
        f.Recorded[original.Intent.ObservationId] = SecuritySpoolFixture.Receipt(original) with { EventId = eventId };
        (await f.Spool.DrainAsync(1, TestContext.Current.CancellationToken)).ShouldBe(0);
        f.Read()!.Records.Single().Receipt.ShouldBeNull();
        f.PendingBytes.ShouldBeNull();
    }

    /// <summary>An acknowledged carrier rolls over when the exact next pending bytes exceed 32 MiB before its record count is full.</summary>
    [Fact]
    public async Task ByteCapacityRolloverArchivesVariableCountWithoutDroppingOriginals()
    {
        var f = new SecuritySpoolFixture();
        var spool = CreateCapacityTestSpool(f);
        SecurityObservationRecord Seed(int sequence)
        {
            var intent = SecuritySpoolFixture.Intent("seed-" + sequence + new string('x', 1000)) with
            { RetainedServerReceiptKey = "receipt-" + sequence + new string('r', 1000), DigestKeyVersion = new string('k', 1000) };
            var pending = new SecurityObservationRecord(intent, f.Clock.Now, f.Clock.Now.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture), sequence, null);
            return pending with { Receipt = SecuritySpoolFixture.Receipt(pending) };
        }
        var seed = Seed(1); int perRecord = JsonSerializer.SerializeToUtf8Bytes(seed).Length + 1;
        int count = Math.Min(9000, (RecoverableAnchoredState.MaximumPendingBytes - 4096) / perRecord);
        var records = Enumerable.Range(1, count).Select(Seed).ToList();
        var nextIntent = SecuritySpoolFixture.Intent("next-" + new string('n', 1900)) with
        { RetainedServerReceiptKey = new string('r', 1900), DigestKeyVersion = new string('k', 1900) };
        int CurrentBytes() => JsonSerializer.SerializeToUtf8Bytes(new SecuritySpoolSnapshot(f.Target.InstallationEpoch, records.Count * 2L, records)).Length;
        int CandidateBytes()
        {
            var pending = new SecurityObservationRecord(nextIntent, f.Clock.Now, f.Clock.Now.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture), records.Count + 1L, null);
            return JsonSerializer.SerializeToUtf8Bytes(new SecuritySpoolSnapshot(f.Target.InstallationEpoch, records.Count * 2L + 1, records.Append(pending).ToArray())).Length;
        }
        while (CurrentBytes() > RecoverableAnchoredState.MaximumPendingBytes) { records.RemoveAt(records.Count - 1); }
        while (CandidateBytes() <= RecoverableAnchoredState.MaximumPendingBytes && records.Count < 9999) { records.Add(Seed(records.Count + 1)); }
        records.Count.ShouldBeLessThan(10000); CurrentBytes().ShouldBeLessThanOrEqualTo(RecoverableAnchoredState.MaximumPendingBytes);
        CandidateBytes().ShouldBeGreaterThan(RecoverableAnchoredState.MaximumPendingBytes);
        var head = new SecuritySpoolSnapshot(f.Target.InstallationEpoch, records.Count * 2L, records.ToArray());
        f.Persisted = JsonSerializer.SerializeToUtf8Bytes(head); f.Anchor = head.Revision; f.AnchorDigest = ReplicatedSecurityObservationSpool.StateDigest(head);
        (await spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeTrue();
        var observed = await spool.ObserveAsync(nextIntent, TestContext.Current.CancellationToken);
        observed.ShouldNotBeNull(); observed.Sequence.ShouldBe(records.Count + 1L);
        f.Archives.Count.ShouldBe(1); f.Read()!.PageIndex.ShouldBe(1); f.Read()!.ArchivedObservedCount.ShouldBe(records.Count);
        (await spool.LookupAsync(records[0].Intent, TestContext.Current.CancellationToken)).ShouldBe(records[0]);
    }

    private static SecurityObservationRecord[] InstallReservedAcknowledgedHead(SecuritySpoolFixture fixture, bool savePage)
    {
        var records = Enumerable.Range(1, 2).Select(sequence =>
        {
            var pending = new SecurityObservationRecord(SecuritySpoolFixture.Intent("reserved-" + sequence), fixture.Clock.Now,
                fixture.Clock.Now.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture), sequence, null);
            return pending with { Receipt = SecuritySpoolFixture.Receipt(pending) };
        }).ToArray();
        var carrier = new SecuritySpoolSnapshot(fixture.Target.InstallationEpoch, records.Length * 2L, records);
        byte[] page = JsonSerializer.SerializeToUtf8Bytes(new SecuritySpoolArchivePage(0, carrier, null));
        var reserved = carrier with { Revision = carrier.Revision + 1, ReservedArchiveDigest = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(page)) };
        fixture.Persisted = JsonSerializer.SerializeToUtf8Bytes(reserved); fixture.Anchor = reserved.Revision;
        fixture.AnchorDigest = ReplicatedSecurityObservationSpool.StateDigest(reserved);
        if (savePage) { fixture.SetArchive(0, page); }
        return records;
    }

    private static string SeedSixteenPages(SecuritySpoolFixture fixture) => SeedArchivePages(fixture, 16);

    private static string SeedArchivePages(SecuritySpoolFixture fixture, int count)
    {
        string? prior = null;
        for (int index = 0; index < count; index++)
        {
            var pending = new SecurityObservationRecord(SecuritySpoolFixture.Intent("page-" + index), fixture.Clock.Now,
                fixture.Clock.Now.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture), index + 1, null);
            var record = pending with { Receipt = SecuritySpoolFixture.Receipt(pending) };
            var snapshot = new SecuritySpoolSnapshot(fixture.Target.InstallationEpoch, 3L * index + 2, [record])
            { PageIndex = index, ArchivedObservedCount = index, ArchivedAcknowledgedCount = index, ArchiveHeadDigest = prior };
            byte[] bytes = JsonSerializer.SerializeToUtf8Bytes(new SecuritySpoolArchivePage(index, snapshot, prior));
            fixture.SetArchive(index, bytes);
            prior = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(bytes));
        }
        return prior!;
    }

    private static SecurityObservationRecord[] SeedFullAcknowledgedHead(SecuritySpoolFixture fixture)
    {
        var records = Enumerable.Range(1, 10000).Select(sequence =>
        {
            var pending = new SecurityObservationRecord(SecuritySpoolFixture.Intent("seed-" + sequence), fixture.Clock.Now,
                fixture.Clock.Now.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture), sequence, null);
            return pending with { Receipt = SecuritySpoolFixture.Receipt(pending) };
        }).ToArray();
        var head = new SecuritySpoolSnapshot(fixture.Target.InstallationEpoch, 20000, records);
        fixture.Persisted = JsonSerializer.SerializeToUtf8Bytes(head); fixture.Anchor = head.Revision;
        fixture.AnchorDigest = ReplicatedSecurityObservationSpool.StateDigest(head);
        return records;
    }

    /// <summary>A separately authorized mutation recovers the independently admitted exact stage after restart without the original caller; read-only evidence cannot advance it and physical effects are not duplicated.</summary>
    [Fact]
    public async Task LaterMutationRecoversPreJournalOriginalWithoutItsCaller()
    {
        var f = new SecuritySpoolFixture(); var original = SecuritySpoolFixture.Intent(); AnchoredFixtureJournal.SetAvailable(f.Authority, false);
        (await f.Spool.ObserveAsync(original, TestContext.Current.CancellationToken)).ShouldBeNull();
        var pending = f.PendingBytes!.ToArray(); var staged = JsonSerializer.Deserialize<SecuritySpoolSnapshot>(JsonSerializer.Deserialize<AnchoredStateTransition>(pending)!.TargetBytes)!;
        f.Authority.ClearReceivedCalls(); var restarted = new ReplicatedSecurityObservationSpool(f.Client, f.Clock, f.Authority, f.Recorder);
        (await restarted.LookupAsync(original, TestContext.Current.CancellationToken)).ShouldBeNull(); (await restarted.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
        await f.Authority.DidNotReceive().RecordTransitionAsync(Arg.Any<AnchoredStateTransition>(), Arg.Any<CancellationToken>());
        f.PendingBytes.ShouldBe(pending); f.Anchor.ShouldBe(0); f.PhysicalAppends.ShouldBe(0);
        f.Clock.Now = f.Clock.Now.AddHours(3); AnchoredFixtureJournal.SetAvailable(f.Authority, true);
        (await restarted.DrainAsync(1, TestContext.Current.CancellationToken)).ShouldBe(1);
        var saved = f.Read()!; saved.Records.Single().Intent.ShouldBe(original);
        saved.Records.Single().ObservedAt.ShouldBe(staged.Records.Single().ObservedAt); saved.Records.Single().UtcDay.ShouldBe(staged.Records.Single().UtcDay);
        saved.Records.Single().Sequence.ShouldBe(staged.Records.Single().Sequence); saved.Records.Single().Receipt.ShouldNotBeNull();
        f.PhysicalAppends.ShouldBe(1); (await restarted.DrainAsync(1, TestContext.Current.CancellationToken)).ShouldBe(0);
    }

    /// <summary>Original UTC first-seen/day/sequence survive retries, clock rollover and serialized restart; only HMAC safe fields are stored.</summary>
    [Fact]
    public async Task OriginalObservationIsDurableAndStableAcrossRetryAndRestart()
    {
        var f = new SecuritySpoolFixture(); var intent = SecuritySpoolFixture.Intent(); var original = await f.Spool.ObserveAsync(intent, TestContext.Current.CancellationToken);
        original.ShouldNotBeNull(); (await f.Spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
        string persisted = Encoding.UTF8.GetString(f.Persisted!); persisted.ShouldNotContain("synthetic-untrusted-secret");
        f.Clock.Now = f.Clock.Now.AddHours(2); var restarted = new ReplicatedSecurityObservationSpool(f.Client, f.Clock, f.Authority, f.Recorder);
        (await restarted.ObserveAsync(intent, TestContext.Current.CancellationToken)).ShouldBe(original); f.Read()!.Records.Count.ShouldBe(1); f.Read()!.Revision.ShouldBe(1);
        (await restarted.ObserveAsync(intent with { RoutingTenantId = "tenant-b" }, TestContext.Current.CancellationToken)).ShouldBeNull(); f.Read()!.Records.Single().Intent.ShouldBe(intent);
    }
    /// <summary>Readback resolves committed lost acknowledgements; precommit loss closes readiness and never certifies a staged/nonexistent observation.</summary>
    [Theory]
    [InlineData(1, false)][InlineData(1, true)][InlineData(2, false)][InlineData(2, true)]
    public async Task ComponentSaveFaultDistinguishesPersistedEndState(int failSave, bool committed)
    {
        var f = new SecuritySpoolFixture { FailSave = true, CommitBeforeSaveFault = committed, FailSaveStage = failSave };
        var result = await f.Spool.ObserveAsync(SecuritySpoolFixture.Intent(), TestContext.Current.CancellationToken);
        result.ShouldBeNull(); f.Anchor.ShouldBe(failSave == 1 ? 0 : 1);
        (f.Persisted is not null).ShouldBe(failSave == 2 && committed); f.PhysicalAppends.ShouldBe(0);
        f.FailSave = false;
        var recovered = await new ReplicatedSecurityObservationSpool(f.Client, f.Clock, f.Authority, f.Recorder).ObserveAsync(SecuritySpoolFixture.Intent(), TestContext.Current.CancellationToken);
        recovered.ShouldNotBeNull(); f.Read()!.Records.Single().Receipt.ShouldBeNull(); f.Anchor.ShouldBe(1);
        (await f.Spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
    }
    /// <summary>Exact independent source proof resolves recorder loss; spool acknowledges once and restart cannot append it again.</summary>
    [Fact]
    public async Task LostRecorderAcknowledgementRecoversExactSourceBeforeSpoolAck()
    {
        var f = new SecuritySpoolFixture { LoseAppendAcknowledgement = true }; await f.Spool.ObserveAsync(SecuritySpoolFixture.Intent(), TestContext.Current.CancellationToken);
        (await f.Spool.DrainAsync(10, TestContext.Current.CancellationToken)).ShouldBe(1); f.Read()!.Records.Single().Receipt.ShouldBe(f.Recorded.Single().Value);
        (await f.Spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeTrue();
        (await new ReplicatedSecurityObservationSpool(f.Client, f.Clock, f.Authority, f.Recorder).DrainAsync(10, TestContext.Current.CancellationToken)).ShouldBe(0); f.PhysicalAppends.ShouldBe(1);
    }
    /// <summary>Accepted but unpersisted recording, unknown lookup, or malformed/cross-tenant receipt cannot acknowledge or skip pending evidence.</summary>
    [Theory]
    [InlineData("unpersisted")][InlineData("unknown")][InlineData("wrong-receipt")]
    public async Task UnknownOrMalformedRecorderEvidenceRetainsPending(string vector)
    {
        var f = new SecuritySpoolFixture { AcceptWithoutPersistence = true }; await f.Spool.ObserveAsync(SecuritySpoolFixture.Intent(), TestContext.Current.CancellationToken);
        if (vector == "unknown") { f.Recorder.LookupAsync(Arg.Any<SecurityObservationRecord>(), Arg.Any<CancellationToken>()).Returns(new SecurityEventRecorderLookup(SecurityEventRecorderLookupState.Unknown)); }
        if (vector == "wrong-receipt") { var record = f.Read()!.Records.Single(); f.Recorded[record.Intent.ObservationId] = SecuritySpoolFixture.Receipt(record) with { RoutingTenantId = "tenant-b" }; }
        (await f.Spool.DrainAsync(10, TestContext.Current.CancellationToken)).ShouldBe(0); f.Read()!.Records.Single().Receipt.ShouldBeNull();
        (await f.Spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse(); if (vector != "unpersisted") { f.PhysicalAppends.ShouldBe(0); }
    }
    /// <summary>Missing qualification/private credentials or restored older state cannot certify an empty namespace or release a recorder request.</summary>
    [Fact]
    public async Task MissingPrivateAuthorityOrRollbackAlwaysBlocks()
    {
        var f = new SecuritySpoolFixture(); (await new ReplicatedSecurityObservationSpool(f.Client, f.Clock).IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
        (await new ReplicatedSecurityObservationSpool(f.Client, f.Clock).ObserveAsync(SecuritySpoolFixture.Intent(), TestContext.Current.CancellationToken)).ShouldBeNull();
        await f.Spool.ObserveAsync(SecuritySpoolFixture.Intent(), TestContext.Current.CancellationToken); f.Persisted = null;
        (await f.Spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse(); (await f.Spool.DrainAsync(10, TestContext.Current.CancellationToken)).ShouldBe(0); f.PhysicalAppends.ShouldBe(0);
    }
    /// <summary>Crossing the accepted automatic recovery horizon leaves original pending evidence for separately authorized recovery.</summary>
    [Fact]
    public async Task AutomaticRecoveryHorizonDoesNotDiscardOldPendingObservation()
    {
        var f = new SecuritySpoolFixture(); await f.Spool.ObserveAsync(SecuritySpoolFixture.Intent(), TestContext.Current.CancellationToken);
        f.Clock.Now += PlatformAcceptedEnvelopeTiming.RecoveryHorizon;
        (await f.Spool.DrainAsync(10, TestContext.Current.CancellationToken)).ShouldBe(0); f.Read()!.Records.Single().Receipt.ShouldBeNull(); f.PhysicalAppends.ShouldBe(0);
        (await f.Spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
    }
    /// <summary>Independent anchor rejects a divergent restored vector even when its epoch and monotonic revision match.</summary>
    [Fact]
    public async Task SameRevisionDifferentStateCannotPassRestoreProof()
    {
        var f = new SecuritySpoolFixture(); var intent = SecuritySpoolFixture.Intent();
        await f.Spool.ObserveAsync(intent, TestContext.Current.CancellationToken); var state = f.Read()!;
        f.Persisted = System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(state with { Records = [state.Records.Single() with { Intent = intent with { ReasonCode = "scope-mismatch" } }] });
        (await f.Spool.LookupAsync(intent, TestContext.Current.CancellationToken)).ShouldBeNull();
        (await f.Spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
        (await f.Spool.DrainAsync(10, TestContext.Current.CancellationToken)).ShouldBe(0); f.PhysicalAppends.ShouldBe(0); f.Anchor.ShouldBe(1);
    }
    /// <summary>Old original source evidence remains reconcilable without granting a new automatic append after H.</summary>
    [Fact]
    public async Task ExactRecordedOutcomeBeyondHorizonAcknowledgesWithoutAppend()
    {
        var f = new SecuritySpoolFixture(); var intent = SecuritySpoolFixture.Intent();
        var original = (await f.Spool.ObserveAsync(intent, TestContext.Current.CancellationToken))!;
        f.Recorded[intent.ObservationId] = SecuritySpoolFixture.Receipt(original);
        f.Clock.Now += PlatformAcceptedEnvelopeTiming.RecoveryHorizon;
        (await f.Spool.DrainAsync(10, TestContext.Current.CancellationToken)).ShouldBe(1);
        f.PhysicalAppends.ShouldBe(0); f.Read()!.Records.Single().Receipt.ShouldBe(f.Recorded[intent.ObservationId]);
        (await f.Spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeTrue();
    }
    /// <summary>A persisted near-max observation time cannot overflow the horizon check and abort the drain before later source streams; as a future time it is neither appended nor recovered.</summary>
    [Fact]
    public async Task NearMaxObservationTimeDoesNotAbortRemainingDrain()
    {
        var f = new SecuritySpoolFixture { RecoveryPermission = true };
        var state = PersistPending(f, ("near-max", DateTimeOffset.MaxValue.AddHours(-1)), ("ordinary", f.Clock.Now));
        (await f.Spool.RecoverOriginalAsync(state.Records[0].Intent, TestContext.Current.CancellationToken)).ShouldBeNull(); f.RecoveryRequests.ShouldBe(0);
        (await f.Spool.DrainAsync(10, TestContext.Current.CancellationToken)).ShouldBe(1); f.PhysicalAppends.ShouldBe(1);
        f.Read()!.Records.Select(record => record.Receipt).ShouldBe([null, SecuritySpoolFixture.Receipt(state.Records[1])]);
    }
    /// <summary>A persisted observation dated after the spool clock gets neither automatic append nor aged recovery; it stays pending until the clock reaches it.</summary>
    [Fact]
    public async Task FutureObservationTimeIsNotAutomaticallyAppended()
    {
        var f = new SecuritySpoolFixture { RecoveryPermission = true };
        var future = PersistPending(f, ("future", f.Clock.Now.AddMinutes(1))).Records.Single();
        (await f.Spool.DrainAsync(10, TestContext.Current.CancellationToken)).ShouldBe(0); f.PhysicalAppends.ShouldBe(0);
        await f.Recorder.DidNotReceive().AppendAsync(Arg.Any<SecurityObservationRecord>(), Arg.Any<CancellationToken>());
        f.Read()!.Records.Single().ShouldBe(future);
        (await f.Spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
        (await f.Spool.RecoverOriginalAsync(future.Intent, TestContext.Current.CancellationToken)).ShouldBeNull(); f.RecoveryRequests.ShouldBe(0);
        f.Clock.Now = future.ObservedAt;
        (await f.Spool.DrainAsync(10, TestContext.Current.CancellationToken)).ShouldBe(1); f.PhysicalAppends.ShouldBe(1);
        f.Read()!.Records.Single().Receipt.ShouldBe(SecuritySpoolFixture.Receipt(future));
    }
    /// <summary>A routing tenant that cannot form an EventStore aggregate identity is refused at intake, and a persisted one fails the drain as malformed state before any source-stream grouping or recorder call.</summary>
    [Theory]
    [InlineData("tenant_a")][InlineData("-tenant")][InlineData("tenant-")][InlineData("t\u00e9nant")][InlineData("tenant:a")][InlineData("oversized")]
    public async Task IllegalRoutingTenantIsRejectedBeforeDrain(string vector)
    {
        string tenant = vector == "oversized" ? new string('a', 65) : vector;
        var intent = SecuritySpoolFixture.Intent() with { RoutingTenantId = tenant };
        var error = Should.Throw<ArgumentException>(() => ReplicatedSecurityObservationSpool.IntentDigest(intent));
        error.Message.ShouldNotContain(tenant);
        var empty = new SecuritySpoolFixture(); empty.Authority.ClearReceivedCalls(); empty.Client.ClearReceivedCalls();
        (await empty.Spool.ObserveAsync(intent, TestContext.Current.CancellationToken)).ShouldBeNull();
        empty.Authority.ReceivedCalls().ShouldBeEmpty(); empty.Client.ReceivedCalls().ShouldBeEmpty();
        empty.Persisted.ShouldBeNull(); empty.PendingBytes.ShouldBeNull(); empty.Anchor.ShouldBe(0);
        var f = new SecuritySpoolFixture();
        var state = PersistPending(f, ("illegal", f.Clock.Now), ("ordinary", f.Clock.Now));
        state = state with { Records = [state.Records[0] with { Intent = state.Records[0].Intent with { RoutingTenantId = tenant } }, state.Records[1]] };
        byte[] persisted = JsonSerializer.SerializeToUtf8Bytes(state); f.Persisted = persisted; f.AnchorDigest = ReplicatedSecurityObservationSpool.StateDigest(state);
        await Should.ThrowAsync<MalformedSecuritySpoolException>(() => f.Spool.DrainAsync(10, TestContext.Current.CancellationToken));
        f.Recorder.ReceivedCalls().ShouldBeEmpty(); f.Persisted.ShouldBe(persisted); f.PendingBytes.ShouldBeNull(); f.PhysicalAppends.ShouldBe(0);
        (await f.Spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
    }
    /// <summary>An identity holding invalid UTF-16 (an unpaired surrogate) is refused with the constant argument error, never the strict encoder's exception, and intake persists nothing.</summary>
    [Theory]
    [InlineData("observation", "high")][InlineData("observation", "low")][InlineData("observation", "reversed")]
    [InlineData("tenant", "high")][InlineData("tenant", "low")][InlineData("tenant", "reversed")]
    [InlineData("key-version", "high")][InlineData("key-version", "low")][InlineData("key-version", "reversed")]
    [InlineData("receipt-key", "high")][InlineData("receipt-key", "low")][InlineData("receipt-key", "reversed")]
    public async Task UnpairedSurrogateIdentityIsRejectedAsArgumentError(string field, string kind)
    {
        string surrogate = kind switch { "high" => "\uD800", "low" => "\uDC00", _ => "\uDC00\uD800" };
        string value = "identity-" + surrogate + "-suffix";
        var intent = SecuritySpoolFixture.Intent();
        intent = field switch
        {
            "observation" => intent with { ObservationId = value },
            "tenant" => intent with { RoutingTenantId = value },
            "key-version" => intent with { DigestKeyVersion = value },
            _ => intent with { RetainedServerReceiptKey = value },
        };
        var error = Should.Throw<ArgumentException>(() => ReplicatedSecurityObservationSpool.IntentDigest(intent));
        error.GetType().ShouldBe(typeof(ArgumentException));
        error.Message.ShouldBe("Malformed private spool identity.");
        var f = new SecuritySpoolFixture(); f.Authority.ClearReceivedCalls(); f.Client.ClearReceivedCalls();
        (await f.Spool.ObserveAsync(intent, TestContext.Current.CancellationToken)).ShouldBeNull();
        f.Authority.ReceivedCalls().ShouldBeEmpty(); f.Client.ReceivedCalls().ShouldBeEmpty();
        f.Persisted.ShouldBeNull(); f.PendingBytes.ShouldBeNull(); f.Anchor.ShouldBe(0);
    }
    /// <summary>Spool qualification ValidUntil is exclusive: one tick before observes, while at or after ValidUntil refuses empty, new, duplicate, lookup, drain, recovery, and readiness operations without contacting authorization or state storage.</summary>
    [Theory]
    [InlineData("at-expiry")]
    [InlineData("one-tick-after")]
    [InlineData("after-expiry")]
    public async Task ObservationStopsAtAndAfterQualificationValidUntil(string vector)
    {
        DateTimeOffset ExpiredAt(ReplicatedSecuritySpoolTarget target) => vector switch
        {
            "at-expiry" => target.ValidUntil,
            "one-tick-after" => target.ValidUntil.AddTicks(1),
            _ => target.ValidUntil.AddMinutes(5),
        };

        var empty = new SecuritySpoolFixture();
        empty.Clock.Now = ExpiredAt(empty.Target);
        empty.Authority.ClearReceivedCalls();
        empty.Client.ClearReceivedCalls();
        (await empty.Spool.ObserveAsync(SecuritySpoolFixture.Intent("expired-empty"), TestContext.Current.CancellationToken)).ShouldBeNull();
        await empty.Authority.Received(1).GetCurrentAsync(Arg.Any<CancellationToken>());
        await empty.Authority.DidNotReceive().AuthorizeAsync(Arg.Any<ReplicatedSecuritySpoolTarget>(), Arg.Any<string>(), Arg.Any<SecurityObservationIntent?>(), Arg.Any<CancellationToken>());
        empty.Client.ReceivedCalls().ShouldBeEmpty();
        empty.Persisted.ShouldBeNull();
        empty.PendingBytes.ShouldBeNull();
        empty.Anchor.ShouldBe(0);

        var f = new SecuritySpoolFixture { RecoveryPermission = true };
        f.Clock.Now = f.Target.ValidUntil.AddTicks(-1);
        var existingIntent = SecuritySpoolFixture.Intent("before-expiry") with { RetainedServerReceiptKey = "receipt-before-expiry" };
        var observed = await f.Spool.ObserveAsync(existingIntent, TestContext.Current.CancellationToken);
        observed.ShouldNotBeNull();
        observed.ObservedAt.ShouldBe(f.Target.ValidUntil.AddTicks(-1));
        f.Anchor.ShouldBe(1);
        byte[] before = f.Persisted!.ToArray();

        f.Clock.Now = ExpiredAt(f.Target);
        f.Authority.ClearReceivedCalls();
        f.Client.ClearReceivedCalls();
        f.Recorder.ClearReceivedCalls();

        (await f.Spool.ObserveAsync(SecuritySpoolFixture.Intent("new-after-expiry"), TestContext.Current.CancellationToken)).ShouldBeNull();
        (await f.Spool.ObserveAsync(existingIntent, TestContext.Current.CancellationToken)).ShouldBeNull();
        (await f.Spool.LookupAsync(existingIntent, TestContext.Current.CancellationToken)).ShouldBeNull();
        (await f.Spool.LookupOriginalAsync(new("receipt-before-expiry", existingIntent.ReasonCode, existingIntent.UntrustedFieldsHmac, existingIntent.DigestKeyVersion), TestContext.Current.CancellationToken)).IsAvailable.ShouldBeFalse();
        (await f.Spool.DrainAsync(10, TestContext.Current.CancellationToken)).ShouldBe(0);
        (await f.Spool.RecoverOriginalAsync(existingIntent, TestContext.Current.CancellationToken)).ShouldBeNull();
        (await f.Spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();

        await f.Authority.Received(7).GetCurrentAsync(Arg.Any<CancellationToken>());
        await f.Authority.DidNotReceive().AuthorizeAsync(Arg.Any<ReplicatedSecuritySpoolTarget>(), Arg.Any<string>(), Arg.Any<SecurityObservationIntent?>(), Arg.Any<CancellationToken>());
        await f.Authority.DidNotReceive().AuthorizeOriginalLookupAsync(Arg.Any<ReplicatedSecuritySpoolTarget>(), Arg.Any<SecurityObservationOriginalLookup>(), Arg.Any<CancellationToken>());
        await f.Authority.DidNotReceive().AuthorizeAgedOriginalRecoveryAsync(Arg.Any<ReplicatedSecuritySpoolTarget>(), Arg.Any<SecurityObservationRecord>(), Arg.Any<SecurityEventRecorderLookup>(), Arg.Any<CancellationToken>());
        f.Client.ReceivedCalls().ShouldBeEmpty();
        f.Recorder.ReceivedCalls().ShouldBeEmpty();
        f.Persisted.ShouldBe(before);
        f.PendingBytes.ShouldBeNull();
        f.Anchor.ShouldBe(1);
        f.PhysicalAppends.ShouldBe(0);
        f.RecoveryRequests.ShouldBe(0);
    }
    /// <summary>When qualification ValidUntil expires mid-operation during ObserveAsync, the spool refuses without staging, persisting, or advancing the anchor.</summary>
    [Theory]
    [InlineData("during-authorize")]
    [InlineData("during-read")]
    [InlineData("before-write")]
    public async Task QualificationExpiringMidObservationRefusesWithoutPersisting(string stage)
    {
        var f = new SecuritySpoolFixture();
        f.Clock.Now = f.Target.ValidUntil.AddTicks(-1);
        var intent = SecuritySpoolFixture.Intent("mid-flight-" + stage);
        if (stage == "during-authorize")
        {
            f.Authority.AuthorizeAsync(f.Target, "Observe", intent, Arg.Any<CancellationToken>()).Returns(_ =>
            {
                f.Clock.Now = f.Target.ValidUntil;
                return true;
            });
        }
        else if (stage == "during-read")
        {
            f.Authority.ValidateStateAsync(f.Target, Arg.Any<long>(), Arg.Any<string>(), Arg.Any<CancellationToken>()).Returns(call =>
            {
                f.Clock.Now = f.Target.ValidUntil;
                return call.Arg<long>() == f.Anchor && call.Arg<string>() == f.AnchorDigest;
            });
        }
        else
        {
            int pendingReads = 0;
            f.Client.GetStateAndETagAsync<AnchoredStateTransition>(f.Target.ComponentName, Arg.Any<string>(), Arg.Any<Dapr.Client.ConsistencyMode?>(),
                Arg.Any<IReadOnlyDictionary<string, string>>(), Arg.Any<CancellationToken>()).Returns(_ =>
            {
                if (++pendingReads == 2) { f.Clock.Now = f.Target.ValidUntil; }
                return (f.PendingBytes is null ? null! : JsonSerializer.Deserialize<AnchoredStateTransition>(f.PendingBytes)!,
                    f.PendingEtag.ToString(System.Globalization.CultureInfo.InvariantCulture));
            });
        }

        (await f.Spool.ObserveAsync(intent, TestContext.Current.CancellationToken)).ShouldBeNull();
        f.Clock.Now.ShouldBe(f.Target.ValidUntil);
        if (stage == "during-authorize")
        {
            f.Client.ReceivedCalls().ShouldBeEmpty();
        }
        else if (stage == "during-read")
        {
            await f.Client.Received(1).GetStateAndETagAsync<AnchoredStateTransition>(f.Target.ComponentName, Arg.Any<string>(), Arg.Any<Dapr.Client.ConsistencyMode?>(),
                Arg.Any<IReadOnlyDictionary<string, string>>(), Arg.Any<CancellationToken>());
            await f.Authority.Received(1).ValidateStateAsync(f.Target, Arg.Any<long>(), Arg.Any<string>(), Arg.Any<CancellationToken>());
        }
        await f.Authority.DidNotReceive().AdmitTransitionAsync(Arg.Any<AnchoredStateTransition>(), Arg.Any<CancellationToken>());
        await f.Authority.DidNotReceive().RecordTransitionAsync(Arg.Any<AnchoredStateTransition>(), Arg.Any<CancellationToken>());
        f.Persisted.ShouldBeNull();
        f.PendingBytes.ShouldBeNull();
        f.Anchor.ShouldBe(0);
    }
    /// <summary>When the anti-rollback anchor refuses the next revision at admission or journal record across any write path, primary spool state remains byte-identical, deprecated RecordRevisionAsync is never invoked, and subsequent reads observe unchanged state.</summary>
    [Theory]
    [InlineData("observe-empty", "admit-refused")][InlineData("observe-empty", "record-refused")]
    [InlineData("observe-populated", "admit-refused")][InlineData("observe-populated", "record-refused")]
    [InlineData("drain-schedule", "admit-refused")][InlineData("drain-schedule", "record-refused")]
    [InlineData("drain-ack", "admit-refused")][InlineData("drain-ack", "record-refused")]
    [InlineData("recover-original", "admit-refused")][InlineData("recover-original", "record-refused")]
    [InlineData("archive-reserve", "admit-refused")][InlineData("archive-reserve", "record-refused")]
    [InlineData("archive-complete", "admit-refused")][InlineData("archive-complete", "record-refused")]
    public async Task AnchorRefusalLeavesSpoolStateUnchangedAcrossWritePaths(string path, string gate)
    {
        CancellationToken ct = TestContext.Current.CancellationToken;
        var f = new SecuritySpoolFixture();
        var newIntent = SecuritySpoolFixture.Intent("refused-" + path + "-" + gate);
        SecurityObservationRecord? existing = null;
        if (path is "observe-populated" or "drain-schedule" or "drain-ack" or "recover-original")
        {
            existing = (await f.Spool.ObserveAsync(SecuritySpoolFixture.Intent("existing-" + path), ct))!;
        }
        if (path == "drain-ack") { f.Recorded[existing!.Intent.ObservationId] = SecuritySpoolFixture.Receipt(existing); }
        if (path == "recover-original")
        {
            f.Clock.Now += PlatformAcceptedEnvelopeTiming.RecoveryHorizon;
            f.RecoveryPermission = true;
            f.Recorded[existing!.Intent.ObservationId] = SecuritySpoolFixture.Receipt(existing);
        }
        if (path == "archive-reserve") { existing = SeedFullAcknowledgedHead(f)[0]; }
        if (path == "archive-complete") { existing = InstallReservedAcknowledgedHead(f, savePage: true)[0]; }

        long refusedExpected = path == "drain-ack" ? f.Anchor + 1 : f.Anchor;
        long refusedTarget = refusedExpected + 1;
        byte[]? before = f.Persisted?.ToArray();
        long beforeAnchor = f.Anchor;
        string beforeDigest = f.AnchorDigest;
        int beforeArchives = f.Archives.Count;
        int beforeSnapshotSaves = f.SnapshotSaves;
        int beforeValidateCalls = 0;
        bool refusedInvoked = false;

        f.Authority.RecordRevisionAsync(f.Target, Arg.Any<long>(), Arg.Any<long>(), Arg.Any<string>(), Arg.Any<CancellationToken>()).Returns(true);
        if (gate == "admit-refused")
        {
            f.Authority.AdmitTransitionAsync(Arg.Is<AnchoredStateTransition>(t => t.ExpectedRevision == refusedExpected && t.TargetRevision == refusedTarget), Arg.Any<CancellationToken>()).Returns(_ =>
            {
                if (!refusedInvoked)
                {
                    if (path == "drain-ack") { before = f.Persisted?.ToArray(); beforeAnchor = f.Anchor; beforeDigest = f.AnchorDigest; beforeArchives = f.Archives.Count; beforeSnapshotSaves = f.SnapshotSaves; }
                    beforeValidateCalls = f.Authority.ReceivedCalls().Count(c => c.GetMethodInfo().Name == nameof(IReplicatedSecuritySpoolAuthority.ValidateStateAsync));
                    refusedInvoked = true;
                }
                return false;
            });
        }
        else
        {
            f.Authority.RecordTransitionAsync(Arg.Is<AnchoredStateTransition>(t => t.ExpectedRevision == refusedExpected && t.TargetRevision == refusedTarget), Arg.Any<CancellationToken>()).Returns(_ =>
            {
                if (!refusedInvoked)
                {
                    if (path == "drain-ack") { before = f.Persisted?.ToArray(); beforeAnchor = f.Anchor; beforeDigest = f.AnchorDigest; beforeArchives = f.Archives.Count; beforeSnapshotSaves = f.SnapshotSaves; }
                    beforeValidateCalls = f.Authority.ReceivedCalls().Count(c => c.GetMethodInfo().Name == nameof(IReplicatedSecuritySpoolAuthority.ValidateStateAsync));
                    refusedInvoked = true;
                }
                return false;
            });
        }
        f.Authority.ClearReceivedCalls(); f.Client.ClearReceivedCalls(); f.Recorder.ClearReceivedCalls();

        if (path is "observe-empty" or "observe-populated" or "archive-reserve") { (await f.Spool.ObserveAsync(newIntent, ct)).ShouldBeNull(); }
        else if (path is "drain-schedule" or "drain-ack") { (await f.Spool.DrainAsync(1, ct)).ShouldBe(0); }
        else if (path == "recover-original") { (await f.Spool.RecoverOriginalAsync(existing!.Intent, ct)).ShouldBeNull(); }
        else { (await f.Spool.IsReadyAsync(ct)).ShouldBeFalse(); }

        refusedInvoked.ShouldBeTrue();
        f.Persisted.ShouldBe(before);
        f.SnapshotSaves.ShouldBe(beforeSnapshotSaves);
        await f.Client.Received(path == "drain-ack" ? 1 : 0).TrySaveStateAsync(f.Target.ComponentName, Arg.Any<string>(), Arg.Any<SecuritySpoolSnapshot>(),
            Arg.Any<string>(), Arg.Any<Dapr.Client.StateOptions>(), Arg.Any<IReadOnlyDictionary<string, string>>(), Arg.Any<CancellationToken>());
        f.Anchor.ShouldBe(beforeAnchor);
        f.AnchorDigest.ShouldBe(beforeDigest);
        f.Archives.Count.ShouldBe(beforeArchives);
        f.Authority.ReceivedCalls().Count(c => c.GetMethodInfo().Name == nameof(IReplicatedSecuritySpoolAuthority.ValidateStateAsync)).ShouldBe(beforeValidateCalls);
        await f.Authority.DidNotReceive().RecordRevisionAsync(Arg.Any<ReplicatedSecuritySpoolTarget>(), Arg.Any<long>(), Arg.Any<long>(), Arg.Any<string>(), Arg.Any<CancellationToken>());
        await f.Authority.DidNotReceive().VerifyTransitionAsync(Arg.Is<AnchoredStateTransition>(t => t.TargetRevision == refusedTarget), Arg.Any<CancellationToken>());
        await f.Authority.DidNotReceive().RecoverTransitionAsync(Arg.Any<AnchoredStateTransition>(), Arg.Any<CancellationToken>());
        if (gate == "admit-refused")
        {
            f.PendingBytes.ShouldBeNull();
            await f.Authority.Received(1).AdmitTransitionAsync(Arg.Is<AnchoredStateTransition>(t => t.ExpectedRevision == refusedExpected && t.TargetRevision == refusedTarget && t.PredecessorDigest == beforeDigest), Arg.Any<CancellationToken>());
            await f.Authority.DidNotReceive().RecordTransitionAsync(Arg.Is<AnchoredStateTransition>(t => t.TargetRevision == refusedTarget), Arg.Any<CancellationToken>());
        }
        else
        {
            f.PendingBytes.ShouldNotBeNull();
            await f.Authority.Received(1).RecordTransitionAsync(Arg.Is<AnchoredStateTransition>(t => t.ExpectedRevision == refusedExpected && t.TargetRevision == refusedTarget && t.PredecessorDigest == beforeDigest), Arg.Any<CancellationToken>());
        }
        if (path == "drain-schedule") { f.Recorder.ReceivedCalls().ShouldBeEmpty(); }
        if (path is "drain-ack" or "recover-original") { f.Read()!.Records.Single().Receipt.ShouldBeNull(); }

        if (existing is not null) { (await f.Spool.LookupAsync(existing.Intent, ct)).ShouldBe(existing); }
        if (path is "observe-empty" or "observe-populated" or "archive-reserve") { (await f.Spool.LookupAsync(newIntent, ct)).ShouldBeNull(); }
        (await f.Spool.IsReadyAsync(ct)).ShouldBe(gate == "admit-refused" && path is "observe-empty" or "archive-reserve");
        f.Persisted.ShouldBe(before);
        f.Anchor.ShouldBe(beforeAnchor);
        await f.Client.Received(path == "drain-ack" ? 1 : 0).TrySaveStateAsync(f.Target.ComponentName, Arg.Any<string>(), Arg.Any<SecuritySpoolSnapshot>(),
            Arg.Any<string>(), Arg.Any<Dapr.Client.StateOptions>(), Arg.Any<IReadOnlyDictionary<string, string>>(), Arg.Any<CancellationToken>());
    }
    /// <summary>A single RecordTransitionAsync refusal during archive reservation or completion fails closed in that call instead of invoking RecoverTransitionAsync and advancing primary state.</summary>
    [Theory]
    [InlineData("archive-reserve")]
    [InlineData("archive-complete")]
    public async Task TransientRecordRefusalDoesNotAdvanceArchiveRolloverViaImmediateRecovery(string path)
    {
        CancellationToken ct = TestContext.Current.CancellationToken;
        var f = new SecuritySpoolFixture();
        if (path == "archive-reserve") { _ = SeedFullAcknowledgedHead(f); }
        else { _ = InstallReservedAcknowledgedHead(f, savePage: true); }
        byte[] before = f.Persisted!.ToArray();
        long beforeAnchor = f.Anchor;
        string beforeDigest = f.AnchorDigest;
        int attempts = 0;
        f.Authority.RecordTransitionAsync(Arg.Any<AnchoredStateTransition>(), Arg.Any<CancellationToken>()).Returns(call =>
        {
            if (++attempts == 1) { return false; }
            var t = call.Arg<AnchoredStateTransition>();
            f.Journal[t.TargetDigest] = JsonSerializer.SerializeToUtf8Bytes(t);
            f.Anchor = t.TargetRevision; f.AnchorDigest = t.TargetDigest;
            return true;
        });
        f.Authority.ClearReceivedCalls(); f.Client.ClearReceivedCalls();

        if (path == "archive-reserve") { (await f.Spool.ObserveAsync(SecuritySpoolFixture.Intent("transient-refusal"), ct)).ShouldBeNull(); }
        else { (await f.Spool.IsReadyAsync(ct)).ShouldBeFalse(); }

        f.Persisted.ShouldBe(before);
        f.Anchor.ShouldBe(beforeAnchor);
        f.AnchorDigest.ShouldBe(beforeDigest);
        f.SnapshotSaves.ShouldBe(0);
        await f.Client.DidNotReceive().TrySaveStateAsync(f.Target.ComponentName, Arg.Any<string>(), Arg.Any<SecuritySpoolSnapshot>(),
            Arg.Any<string>(), Arg.Any<Dapr.Client.StateOptions>(), Arg.Any<IReadOnlyDictionary<string, string>>(), Arg.Any<CancellationToken>());
        if (path == "archive-reserve") { f.Archives.ShouldBeEmpty(); }
        await f.Authority.Received(1).RecordTransitionAsync(Arg.Any<AnchoredStateTransition>(), Arg.Any<CancellationToken>());
        await f.Authority.DidNotReceive().RecoverTransitionAsync(Arg.Any<AnchoredStateTransition>(), Arg.Any<CancellationToken>());
        await f.Authority.DidNotReceive().VerifyTransitionAsync(Arg.Any<AnchoredStateTransition>(), Arg.Any<CancellationToken>());
    }
    private static SecuritySpoolSnapshot PersistPending(SecuritySpoolFixture f, params (string Id, DateTimeOffset ObservedAt)[] records)
    {
        var state = new SecuritySpoolSnapshot(f.Target.InstallationEpoch, records.Length, records.Select((record, index) => new SecurityObservationRecord(
            SecuritySpoolFixture.Intent(record.Id), record.ObservedAt, record.ObservedAt.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture), index + 1L, null)).ToArray());
        f.Persisted = JsonSerializer.SerializeToUtf8Bytes(state); f.Anchor = state.Revision; f.AnchorDigest = ReplicatedSecurityObservationSpool.StateDigest(state);
        return state;
    }
    /// <summary>Exact current lookup is read-only, rejects changed intent, and releases nothing after private authority withdrawal.</summary>
    [Fact]
    public async Task ExactLookupDoesNotMutateAndRequiresCurrentPrivateAuthority()
    {
        var f = new SecuritySpoolFixture(); var intent = SecuritySpoolFixture.Intent();
        var original = await f.Spool.ObserveAsync(intent, TestContext.Current.CancellationToken); byte[] before = f.Persisted!.ToArray();
        (await f.Spool.LookupAsync(intent, TestContext.Current.CancellationToken)).ShouldBe(original);
        (await f.Spool.LookupAsync(intent with { ReasonCode = "scope-mismatch" }, TestContext.Current.CancellationToken)).ShouldBeNull();
        f.Authority.AuthorizeAsync(f.Target, "Lookup", intent, Arg.Any<CancellationToken>()).Returns(false);
        (await f.Spool.LookupAsync(intent, TestContext.Current.CancellationToken)).ShouldBeNull(); f.Persisted.ShouldBe(before); f.PhysicalAppends.ShouldBe(0);
    }


    /// <summary>Definitive pre-anchor failure retains the first caller's exact journal stage; a concurrent different caller cannot replace it and the admitted original recovers after restart/clock advance.</summary>
    [Fact]
    public async Task StagedOriginalSurvivesJournalFailureClockChangeAndConcurrentOtherIntent()
    {
        var f = new SecuritySpoolFixture(); var intent = SecuritySpoolFixture.Intent();
        var entered = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously); var release = new TaskCompletionSource<bool>(TaskCreationOptions.RunContinuationsAsynchronously);
        f.Authority.RecordTransitionAsync(Arg.Any<AnchoredStateTransition>(), Arg.Any<CancellationToken>()).Returns(_ => { entered.TrySetResult(); return release.Task; });
        var first = f.Spool.ObserveAsync(intent, TestContext.Current.CancellationToken);
        await entered.Task.WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken); byte[] originalStage = f.PendingBytes!.ToArray();
        var staged = JsonSerializer.Deserialize<SecuritySpoolSnapshot>(JsonSerializer.Deserialize<AnchoredStateTransition>(originalStage)!.TargetBytes)!;
        (await new ReplicatedSecurityObservationSpool(f.Client, f.Clock, f.Authority, f.Recorder).ObserveAsync(SecuritySpoolFixture.Intent("other-in-flight"), TestContext.Current.CancellationToken)).ShouldBeNull();
        f.PendingBytes.ShouldBe(originalStage); f.Persisted.ShouldBeNull(); f.Anchor.ShouldBe(0);
        release.SetResult(false); (await first).ShouldBeNull(); f.InstallJournal(); f.Clock.Now = f.Clock.Now.AddHours(3);
        var restarted = new ReplicatedSecurityObservationSpool(f.Client, f.Clock, f.Authority, f.Recorder);
        (await restarted.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse(); f.PendingBytes.ShouldBe(originalStage); f.Anchor.ShouldBe(0);
        (await restarted.ObserveAsync(intent with { ReasonCode = "scope-mismatch" }, TestContext.Current.CancellationToken)).ShouldBeNull(); f.PendingBytes.ShouldBeNull(); f.Read()!.Records.Single().ShouldBe(staged.Records.Single()); f.Anchor.ShouldBe(1); f.PhysicalAppends.ShouldBe(0);
        var recovered = (await restarted.ObserveAsync(intent, TestContext.Current.CancellationToken))!;
        recovered.ShouldBe(staged.Records.Single()); f.Read()!.Records.Single().ShouldBe(recovered); f.Anchor.ShouldBe(1); f.PendingBytes.ShouldBeNull(); f.PhysicalAppends.ShouldBe(0);
    }
    /// <summary>Actually suspended noncooperative journal record/verification is bounded by caller cancellation and the original thirty-second operation deadline; no observation or readiness success is certified.</summary>
    [Theory]
    [InlineData(false, false)][InlineData(false, true)][InlineData(true, false)][InlineData(true, true)]
    public async Task SuspendedIndependentJournalCannotRetainCallerOrCertifySuccess(bool verification, bool callerCancellation)
    {
        var (clock, advance) = PrivateOwnerDeadlineTestClock.Create();
        var f = new SecuritySpoolFixture(now: clock.GetUtcNow()); var intent = SecuritySpoolFixture.Intent();
        var spool = new ReplicatedSecurityObservationSpool(f.Client, clock, f.Authority, f.Recorder);
        if (verification) { (await spool.ObserveAsync(intent, TestContext.Current.CancellationToken)).ShouldNotBeNull(); f.PendingBytes = f.Journal.Values.Single().ToArray(); f.Persisted = null; }
        var entered = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously); var release = new TaskCompletionSource<bool>(TaskCreationOptions.RunContinuationsAsynchronously);
        if (verification) { f.Authority.VerifyTransitionAsync(Arg.Any<AnchoredStateTransition>(), Arg.Any<CancellationToken>()).Returns(_ => { entered.TrySetResult(); return release.Task; }); }
        else { f.Authority.RecordTransitionAsync(Arg.Any<AnchoredStateTransition>(), Arg.Any<CancellationToken>()).Returns(_ => { entered.TrySetResult(); return release.Task; }); }
        using var caller = CancellationTokenSource.CreateLinkedTokenSource(TestContext.Current.CancellationToken);
        var result = verification ? spool.LookupAsync(intent, caller.Token) : spool.ObserveAsync(intent, caller.Token);
        await entered.Task.WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken);
        try
        {
            if (callerCancellation) { caller.Cancel(); await Should.ThrowAsync<OperationCanceledException>(() => result.WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken)); }
            else { advance(TimeSpan.FromSeconds(30)); (await result.WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken)).ShouldBeNull(); }
            f.Persisted.ShouldBeNull(); f.PendingBytes.ShouldNotBeNull(); f.Anchor.ShouldBe(verification ? 1 : 0); f.PhysicalAppends.ShouldBe(0);
        }
        finally { release.TrySetResult(false); }
    }
    /// <summary>An Unknown first source cannot starve another tenant with bound one; conditional scheduling survives restart without skipping same-source originals or changing first-seen facts.</summary>
    [Fact]
    public async Task DurableFairDrainRetainsUnknownAndAdvancesOtherTenantAfterRestart()
    {
        var f = new SecuritySpoolFixture(); var a = SecuritySpoolFixture.Intent("a-unknown"); var a2 = SecuritySpoolFixture.Intent("a-later");
        var b = SecuritySpoolFixture.Intent("b-recorded") with { RoutingTenantId = "tenant-b" };
        var first = await f.Spool.ObserveAsync(a, TestContext.Current.CancellationToken);
        var later = await f.Spool.ObserveAsync(a2, TestContext.Current.CancellationToken);
        var other = await f.Spool.ObserveAsync(b, TestContext.Current.CancellationToken);
        var visited = new List<string>();
        f.Recorder.LookupAsync(Arg.Any<SecurityObservationRecord>(), Arg.Any<CancellationToken>()).Returns(call =>
        {
            var record = call.Arg<SecurityObservationRecord>(); visited.Add(record.Intent.ObservationId);
            return record.Intent.RoutingTenantId == "tenant-a" ? new SecurityEventRecorderLookup(SecurityEventRecorderLookupState.Unknown)
                : new SecurityEventRecorderLookup(SecurityEventRecorderLookupState.Recorded, SecuritySpoolFixture.Receipt(record));
        });
        (await f.Spool.DrainAsync(1, TestContext.Current.CancellationToken)).ShouldBe(0);
        var scheduled = f.Read()!; scheduled.DrainAfterSequence.ShouldBe(first!.Sequence); scheduled.DrainRevision.ShouldBe(1);
        (await f.Spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
        f.Persisted = JsonSerializer.SerializeToUtf8Bytes(scheduled); f.Clock.Now = f.Clock.Now.AddHours(2);
        var restarted = new ReplicatedSecurityObservationSpool(f.Client, f.Clock, f.Authority, f.Recorder);
        (await restarted.DrainAsync(1, TestContext.Current.CancellationToken)).ShouldBe(1);
        var saved = f.Read()!; saved.Records[0].ShouldBe(first); saved.Records[1].ShouldBe(later);
        (saved.Records[2] with { Receipt = null }).ShouldBe(other); saved.Records[2].Receipt.ShouldNotBeNull();
        visited.ShouldBe(["a-unknown", "b-recorded"]); f.PhysicalAppends.ShouldBe(0);
        (await restarted.DrainAsync(1, TestContext.Current.CancellationToken)).ShouldBe(0);
        visited.ShouldBe(["a-unknown", "b-recorded", "a-unknown"]);
        (await restarted.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
    }

    /// <summary>Automatic H remains fixed while separate exact-original recovery records an aged authoritative absence after restart/lost response, preserving original routing/day/first-seen/sequence.</summary>
    [Theory]
    [InlineData(false)][InlineData(true)]
    public async Task AgedOriginalUsesOnlySeparateCurrentRecoveryAfterRestart(bool loseResponse)
    {
        var f = new SecuritySpoolFixture(); var intent = SecuritySpoolFixture.Intent(); var original = await f.Spool.ObserveAsync(intent, TestContext.Current.CancellationToken);
        original.ShouldNotBeNull(); f.Clock.Now += PlatformAcceptedEnvelopeTiming.RecoveryHorizon;
        (await f.Spool.DrainAsync(1, TestContext.Current.CancellationToken)).ShouldBe(0); f.PhysicalAppends.ShouldBe(0);
        (await f.Spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
        var restarted = new ReplicatedSecurityObservationSpool(f.Client, f.Clock, f.Authority, f.Recorder);
        (await restarted.RecoverOriginalAsync(intent, TestContext.Current.CancellationToken)).ShouldBeNull(); f.RecoveryRequests.ShouldBe(0);
        f.RecoveryPermission = true; f.LoseAppendAcknowledgement = loseResponse;
        var recovered = await restarted.RecoverOriginalAsync(intent, TestContext.Current.CancellationToken);
        recovered.ShouldNotBeNull(); (recovered with { Receipt = null }).ShouldBe(original); recovered.Receipt.ShouldBe(SecuritySpoolFixture.Receipt(original));
        f.PhysicalAppends.ShouldBe(1); f.RecoveryRequests.ShouldBe(1);
        await f.Recorder.DidNotReceive().AppendAsync(Arg.Any<SecurityObservationRecord>(), Arg.Any<CancellationToken>());
        var saved = f.Read()!.Records.Single(); saved.ShouldBe(recovered); saved.ObservedAt.ShouldBe(original.ObservedAt); saved.UtcDay.ShouldBe(original.UtcDay); saved.Sequence.ShouldBe(original.Sequence);
        (await restarted.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeTrue();
        (await new ReplicatedSecurityObservationSpool(f.Client, f.Clock, f.Authority, f.Recorder).RecoverOriginalAsync(intent, TestContext.Current.CancellationToken)).ShouldBe(recovered);
        f.PhysicalAppends.ShouldBe(1); f.RecoveryRequests.ShouldBe(1);
    }

    /// <summary>Foreign/stale/malformed recovery carriers and unknown/changed source proof retain the exact aged original and cannot borrow automatic append authority.</summary>
    [Theory]
    [InlineData("missing")][InlineData("intent")][InlineData("routing")][InlineData("first-seen")][InlineData("day")][InlineData("sequence")]
    [InlineData("installation")][InlineData("authority")][InlineData("expired")][InlineData("future")][InlineData("unknown")][InlineData("proof")]
    public async Task AgedRecoveryRequiresExactIndependentOriginalAndFreshGrant(string vector)
    {
        ArgumentNullException.ThrowIfNull(vector);
        var f = new SecuritySpoolFixture(); var intent = SecuritySpoolFixture.Intent(); var original = await f.Spool.ObserveAsync(intent, TestContext.Current.CancellationToken);
        original.ShouldNotBeNull(); f.Clock.Now += PlatformAcceptedEnvelopeTiming.RecoveryHorizon; f.RecoveryPermission = vector != "missing";
        f.AlterRecoveryGrant = grant => vector switch
        {
            "intent" => grant with { Original = grant.Original with { Intent = grant.Original.Intent with { ObservationId = "foreign" } } },
            "routing" => grant with { Original = grant.Original with { Intent = grant.Original.Intent with { RoutingTenantId = "foreign" } } },
            "first-seen" => grant with { Original = grant.Original with { ObservedAt = f.Clock.Now } },
            "day" => grant with { Original = grant.Original with { UtcDay = "2026-10-07" } },
            "sequence" => grant with { Original = grant.Original with { Sequence = 2 } },
            "installation" => grant with { Target = grant.Target with { InstallationEpoch = "foreign" } },
            "authority" => grant with { RecoveryAuthorityRevision = "foreign" },
            "expired" => grant with { ValidUntil = f.Clock.Now },
            "future" => grant with { ObservedAt = f.Clock.Now.AddMinutes(1) },
            "proof" => grant with { OriginalProof = new(SecurityEventRecorderLookupState.Recorded, SecuritySpoolFixture.Receipt(original)) },
            _ => grant,
        };
        if (vector == "unknown") { f.Recorder.LookupAsync(Arg.Any<SecurityObservationRecord>(), Arg.Any<CancellationToken>()).Returns(new SecurityEventRecorderLookup(SecurityEventRecorderLookupState.Unknown)); }
        string before = System.Text.Json.JsonSerializer.Serialize(f.Read());
        (await f.Spool.RecoverOriginalAsync(intent, TestContext.Current.CancellationToken)).ShouldBeNull();
        f.PhysicalAppends.ShouldBe(0); f.RecoveryRequests.ShouldBe(0); System.Text.Json.JsonSerializer.Serialize(f.Read()).ShouldBe(before);
        (await f.Spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
    }

    /// <summary>Fresh permission withdrawal during an actual source lookup denies a new effect; uncertain recovery acknowledgement retains pending and later exact Recorded proof reconciles without another append.</summary>
    [Theory]
    [InlineData("withdraw")][InlineData("unknown-after-recovery")][InlineData("lost-spool-save")]
    public async Task AgedRecoveryWithdrawalOrUnknownOutcomePreservesOriginal(string vector)
    {
        ArgumentNullException.ThrowIfNull(vector);
        var f = new SecuritySpoolFixture(); var intent = SecuritySpoolFixture.Intent(); var original = await f.Spool.ObserveAsync(intent, TestContext.Current.CancellationToken);
        original.ShouldNotBeNull(); f.Clock.Now += PlatformAcceptedEnvelopeTiming.RecoveryHorizon; f.RecoveryPermission = true;
        var entered = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously); var release = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        int lookups = 0;
        if (vector == "withdraw")
        {
            f.Recorder.LookupAsync(Arg.Any<SecurityObservationRecord>(), Arg.Any<CancellationToken>()).Returns(async _ =>
            { if (++lookups == 2) { entered.TrySetResult(); await release.Task; } return new SecurityEventRecorderLookup(SecurityEventRecorderLookupState.NotRecorded); });
        }
        if (vector == "unknown-after-recovery")
        {
            f.Recorder.LookupAsync(Arg.Any<SecurityObservationRecord>(), Arg.Any<CancellationToken>()).Returns(_ =>
                ++lookups > 2 ? new SecurityEventRecorderLookup(SecurityEventRecorderLookupState.Unknown) : new(SecurityEventRecorderLookupState.NotRecorded));
        }
        if (vector == "lost-spool-save") { f.FailSave = true; f.FailSaveStage = 2; f.CommitBeforeSaveFault = true; }
        var pending = f.Spool.RecoverOriginalAsync(intent, TestContext.Current.CancellationToken);
        if (vector == "withdraw") { await entered.Task.WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken); f.RecoveryPermission = false; release.TrySetResult(); }
        (await pending.WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken)).ShouldBeNull();
        if (vector == "withdraw") { f.PhysicalAppends.ShouldBe(0); f.RecoveryRequests.ShouldBe(0); f.Read()!.Records.Single().ShouldBe(original); return; }
        f.PhysicalAppends.ShouldBe(1); f.RecoveryRequests.ShouldBe(1); f.FailSave = false;
        if (vector == "unknown-after-recovery") { (await f.Spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeFalse(); }
        f.Recorder.LookupAsync(Arg.Any<SecurityObservationRecord>(), Arg.Any<CancellationToken>()).Returns(call => new SecurityEventRecorderLookup(SecurityEventRecorderLookupState.Recorded, f.Recorded[call.Arg<SecurityObservationRecord>().Intent.ObservationId]));
        var recovered = await new ReplicatedSecurityObservationSpool(f.Client, f.Clock, f.Authority, f.Recorder).RecoverOriginalAsync(intent, TestContext.Current.CancellationToken);
        recovered.ShouldNotBeNull(); (recovered with { Receipt = null }).ShouldBe(original); recovered.Receipt.ShouldBe(SecuritySpoolFixture.Receipt(original));
        f.PhysicalAppends.ShouldBe(1); f.RecoveryRequests.ShouldBe(1); (await f.Spool.IsReadyAsync(TestContext.Current.CancellationToken)).ShouldBeTrue();
    }

    // These cases verify the byte limit. Elapsed time advances only when the test advances it.
    private static ReplicatedSecurityObservationSpool CreateCapacityTestSpool(SecuritySpoolFixture fixture)
        => new(fixture.Client, new FakeTimeProvider(fixture.Clock.Now), fixture.Authority, fixture.Recorder);
}
