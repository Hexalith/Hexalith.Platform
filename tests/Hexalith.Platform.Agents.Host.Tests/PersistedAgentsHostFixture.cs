namespace Hexalith.Platform.Agents.Host.Tests;

using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Dapr.Client;
using Hexalith.EventStore.Contracts.Security;
using Hexalith.Platform.Custody;
using NSubstitute;

/// <summary>
/// Real file-backed persisted stores for EXT-HOST-1 composed-host ACL, isolation, outage,
/// restart, restore, and lost-acknowledgement verification. Every state transition persists
/// to disk so restarting or restoring a host process observes real durable bytes.
/// </summary>
internal sealed class PersistedAgentsHostFixture : IDisposable
{
    private static readonly JsonSerializerOptions Json = new() { WriteIndented = false };
    private readonly byte[] _trustedEnvelopeKey = Enumerable.Repeat((byte)0x2A, 32).ToArray();
    private readonly byte[] _securityObservationKey = Enumerable.Repeat((byte)0x5C, 32).ToArray();

    public PersistedAgentsHostFixture()
    {
        RootDirectory = Path.Combine(Path.GetTempPath(), "ext-host-1-persisted-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(RootDirectory);
        ReplayFilePath = Path.Combine(RootDirectory, "replay-store.json");
        SpoolFilePath = Path.Combine(RootDirectory, "spool-store.json");
        SpoolAuthorityFilePath = Path.Combine(RootDirectory, "spool-authority.json");
        SecurityLogFilePath = Path.Combine(RootDirectory, "security-event-log.json");
        CanaryDirectory = Path.Combine(RootDirectory, "fr34-canaries");
        Directory.CreateDirectory(CanaryDirectory);

        Clock = new Microsoft.Extensions.Time.Testing.FakeTimeProvider(new DateTimeOffset(2026, 12, 1, 12, 0, 0, TimeSpan.Zero));
    }

    public string RootDirectory { get; }

    public string ReplayFilePath { get; }

    public string SpoolFilePath { get; }

    public string SpoolAuthorityFilePath { get; }

    public string SecurityLogFilePath { get; }

    public string CanaryDirectory { get; }

    public Microsoft.Extensions.Time.Testing.FakeTimeProvider Clock { get; }

    public bool OutageReplay { get; set; }

    public bool OutageSpool { get; set; }

    public bool OutageSecurityLog { get; set; }

    public bool DropNextReplayAck { get; set; }

    public bool DropNextSecurityLogAck { get; set; }

    public PlatformSigningProfile CurrentProfile() => new(
        "profile-v1",
        "issuer-agents",
        "audience-agents",
        Clock.GetUtcNow().AddHours(-1),
        Clock.GetUtcNow().AddHours(12),
        TimeSpan.FromSeconds(300),
        TimeSpan.FromSeconds(30),
        TimeSpan.FromSeconds(600),
        TimeSpan.FromSeconds(86400),
        TimeSpan.FromSeconds(604800));

    public IPlatformSigningProfileProvider CreateProfileProvider()
    {
        IPlatformSigningProfileProvider provider = Substitute.For<IPlatformSigningProfileProvider>();
        provider.GetCurrent().Returns(_ => CurrentProfile());
        return provider;
    }

    public IPlatformHmacKeyProvider CreateKeyProvider()
    {
        IPlatformHmacKeyProvider provider = Substitute.For<IPlatformHmacKeyProvider>();
        provider.ResolveAsync(Arg.Any<PlatformHmacScope>(), Arg.Any<string?>(), Arg.Any<CancellationToken>())
            .Returns(call =>
            {
                PlatformHmacScope scope = call.Arg<PlatformHmacScope>();
                byte[] source = scope.Purpose == PlatformHmacPurpose.SecurityObservation
                    ? _securityObservationKey
                    : _trustedEnvelopeKey;
                byte[] material = source.ToArray();
                try
                {
                    DateTimeOffset now = Clock.GetUtcNow();
                    PlatformHmacKeySnapshot snapshot = new(
                        scope,
                        new PlatformHmacKeyMetadata("key-v1", PlatformHmacKeyState.Active, now.AddDays(-1), now.AddDays(10), null),
                        material);
                    return new PlatformHmacKeyResolution(CustodyStatus.Succeeded, snapshot);
                }
                finally
                {
                    CryptographicOperations.ZeroMemory(material);
                }
            });
        return provider;
    }

    public PersistedFileReplayRegistrar CreateReplayRegistrar() => new(this);

    public (ReplicatedSecurityObservationSpool Spool, PersistedFileSecurityEventRecorder Recorder) CreatePersistedSpool()
    {
        ReplicatedSecuritySpoolTarget target = new(
            "persisted-security-spool",
            "installed-epoch-1",
            "qualified-persisted-binding-1",
            Clock.GetUtcNow().AddDays(2));
        PersistedFileSpoolStateStore stateStore = new(this, target);
        PersistedFileSpoolAuthority authority = new(this, target);
        PersistedFileSecurityEventRecorder recorder = new(this);
        DaprClient dapr = stateStore.CreateDaprClient();
        ReplicatedSecurityObservationSpool spool = new(dapr, Clock, authority, recorder);
        return (spool, recorder);
    }

    public Fr34ProtectionGate CreatePersistedFr34Gate(bool leakPlaintext = false, bool failDestruction = false)
    {
        Fr34ProtectionTarget target = new("ext-protection-persisted-v1", "1.0.0", "custody-target-1", "tenant-a");
        PersistedFileFr34Store store = new(CanaryDirectory, target, Clock, leakPlaintext, failDestruction);
        return new Fr34ProtectionGate(target, store, store, store, Clock);
    }

    public string SnapshotToDirectory()
    {
        string backup = Path.Combine(Path.GetTempPath(), "ext-host-1-backup-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(backup);
        foreach (string file in new[] { ReplayFilePath, SpoolFilePath, SpoolAuthorityFilePath, SecurityLogFilePath })
        {
            if (File.Exists(file))
            {
                File.Copy(file, Path.Combine(backup, Path.GetFileName(file)), overwrite: true);
            }
        }

        return backup;
    }

    public void RestoreReplayAndSpoolFromDirectory(string backup)
    {
        foreach (string file in new[] { ReplayFilePath, SpoolFilePath, SpoolAuthorityFilePath })
        {
            string source = Path.Combine(backup, Path.GetFileName(file));
            if (File.Exists(source))
            {
                File.Copy(source, file, overwrite: true);
            }
            else if (File.Exists(file))
            {
                File.Delete(file);
            }
        }
    }

    public IReadOnlyList<PersistedSecurityLogEntry> ReadSecurityLogEntries()
    {
        if (!File.Exists(SecurityLogFilePath))
        {
            return [];
        }

        return JsonSerializer.Deserialize<List<PersistedSecurityLogEntry>>(File.ReadAllText(SecurityLogFilePath), Json) ?? [];
    }

    public void Dispose()
    {
        CryptographicOperations.ZeroMemory(_trustedEnvelopeKey);
        CryptographicOperations.ZeroMemory(_securityObservationKey);
        if (Directory.Exists(RootDirectory))
        {
            Directory.Delete(RootDirectory, recursive: true);
        }
    }

    internal sealed class PersistedFileReplayRegistrar(PersistedAgentsHostFixture fixture) : ITrustedEnvelopeReplayRegistrar
    {
        private readonly object _gate = new();

        public int RegisterAttempts { get; private set; }

        public int LookupCalls { get; private set; }

        public Task<TrustedEnvelopeReplayReceipt?> RegisterAsync(
            TrustedEnvelopeReplayIntent intent,
            DateTimeOffset firstSeenAt,
            TimeSpan retention,
            CancellationToken cancellationToken = default)
        {
            cancellationToken.ThrowIfCancellationRequested();
            lock (_gate)
            {
                RegisterAttempts++;
                if (fixture.OutageReplay)
                {
                    throw new IOException("Simulated replay store outage.");
                }

                Dictionary<string, StoredReplayRecord> store = Load();
                string key = CompositeKey(intent.Issuer, intent.DeliveryNonce);
                if (store.TryGetValue(key, out StoredReplayRecord? existing))
                {
                    if (existing.Receipt.Intent == intent)
                    {
                        return Task.FromResult<TrustedEnvelopeReplayReceipt?>(existing.Receipt);
                    }

                    return Task.FromResult<TrustedEnvelopeReplayReceipt?>(null);
                }

                TrustedEnvelopeReplayReceipt receipt = new(
                    intent,
                    firstSeenAt,
                    firstSeenAt.Add(retention),
                    1,
                    "replay-receipt-" + Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(key)))[..16]);
                store[key] = new StoredReplayRecord(receipt);
                Save(store);

                if (fixture.DropNextReplayAck)
                {
                    fixture.DropNextReplayAck = false;
                    throw new IOException("Simulated lost acknowledgement after durable replay persist.");
                }

                return Task.FromResult<TrustedEnvelopeReplayReceipt?>(receipt);
            }
        }

        public Task<TrustedEnvelopeReplayReceipt?> LookupAsync(TrustedEnvelopeReplayIntent intent, CancellationToken cancellationToken = default)
        {
            cancellationToken.ThrowIfCancellationRequested();
            lock (_gate)
            {
                LookupCalls++;
                if (fixture.OutageReplay)
                {
                    return Task.FromResult<TrustedEnvelopeReplayReceipt?>(null);
                }

                Dictionary<string, StoredReplayRecord> store = Load();
                string key = CompositeKey(intent.Issuer, intent.DeliveryNonce);
                if (store.TryGetValue(key, out StoredReplayRecord? existing) && existing.Receipt.Intent == intent)
                {
                    return Task.FromResult<TrustedEnvelopeReplayReceipt?>(existing.Receipt);
                }

                return Task.FromResult<TrustedEnvelopeReplayReceipt?>(null);
            }
        }

        public Task<TrustedEnvelopeReplayReceipt?> LookupFirstSeenAsync(TrustedEnvelopeReplayIntent intent, CancellationToken cancellationToken = default)
        {
            cancellationToken.ThrowIfCancellationRequested();
            lock (_gate)
            {
                if (fixture.OutageReplay)
                {
                    return Task.FromResult<TrustedEnvelopeReplayReceipt?>(null);
                }

                Dictionary<string, StoredReplayRecord> store = Load();
                string key = CompositeKey(intent.Issuer, intent.DeliveryNonce);
                return Task.FromResult(store.TryGetValue(key, out StoredReplayRecord? existing) ? existing.Receipt : null);
            }
        }

        public void SeedFirstSeenConflict(string issuer, string deliveryNonce, string otherTenantId, string otherLogicalCommandId, DateTimeOffset firstSeenAt, TimeSpan retention)
        {
            lock (_gate)
            {
                Dictionary<string, StoredReplayRecord> store = Load();
                string key = CompositeKey(issuer, deliveryNonce);
                TrustedEnvelopeReplayIntent priorIntent = new(
                    issuer,
                    deliveryNonce,
                    otherTenantId,
                    otherLogicalCommandId,
                    "key-v1",
                    new string('a', 64));
                TrustedEnvelopeReplayReceipt priorReceipt = new(
                    priorIntent,
                    firstSeenAt,
                    firstSeenAt.Add(retention),
                    1,
                    "prior-replay-receipt");
                store[key] = new StoredReplayRecord(priorReceipt);
                Save(store);
            }
        }

        private static string CompositeKey(string issuer, string nonce) => $"system:TrustedEnvelopeReplay:{issuer}:{nonce}";

        private Dictionary<string, StoredReplayRecord> Load()
            => File.Exists(fixture.ReplayFilePath)
                ? JsonSerializer.Deserialize<Dictionary<string, StoredReplayRecord>>(File.ReadAllText(fixture.ReplayFilePath), Json) ?? new(StringComparer.Ordinal)
                : new(StringComparer.Ordinal);

        private void Save(Dictionary<string, StoredReplayRecord> store)
        {
            string temp = fixture.ReplayFilePath + ".tmp";
            File.WriteAllText(temp, JsonSerializer.Serialize(store, Json));
            File.Move(temp, fixture.ReplayFilePath, overwrite: true);
        }

        private sealed record StoredReplayRecord(TrustedEnvelopeReplayReceipt Receipt);
    }

    private sealed class PersistedFileSpoolStateStore(PersistedAgentsHostFixture fixture, ReplicatedSecuritySpoolTarget target)
    {
        private readonly object _gate = new();

        public DaprClient CreateDaprClient()
        {
            DaprClient client = Substitute.For<DaprClient>();

            client.GetStateAndETagAsync<AnchoredStateTransition>(
                    target.ComponentName,
                    Arg.Any<string>(),
                    Arg.Any<ConsistencyMode?>(),
                    Arg.Any<IReadOnlyDictionary<string, string>>(),
                    Arg.Any<CancellationToken>())
                .Returns(_ =>
                {
                    lock (_gate)
                    {
                        if (fixture.OutageSpool)
                        {
                            throw new IOException("Simulated spool store outage.");
                        }

                        DiskSpoolState state = Load();
                        AnchoredStateTransition? pending = state.PendingJson is null
                            ? null
                            : JsonSerializer.Deserialize<AnchoredStateTransition>(state.PendingJson, Json);
                        return (pending!, state.PendingEtag.ToString(CultureInfo.InvariantCulture));
                    }
                });

            client.TrySaveStateAsync(
                    target.ComponentName,
                    Arg.Any<string>(),
                    Arg.Any<AnchoredStateTransition?>(),
                    Arg.Any<string>(),
                    Arg.Any<StateOptions>(),
                    Arg.Any<IReadOnlyDictionary<string, string>>(),
                    Arg.Any<CancellationToken>())
                .Returns(call =>
                {
                    lock (_gate)
                    {
                        if (fixture.OutageSpool)
                        {
                            return Task.FromResult(false);
                        }

                        DiskSpoolState state = Load();
                        if (call.ArgAt<string>(3) != state.PendingEtag.ToString(CultureInfo.InvariantCulture))
                        {
                            return Task.FromResult(false);
                        }

                        AnchoredStateTransition? pending = call.Arg<AnchoredStateTransition?>();
                        state = state with
                        {
                            PendingJson = pending is null ? null : JsonSerializer.Serialize(pending, Json),
                            PendingEtag = state.PendingEtag + 1,
                        };
                        Save(state);
                        return Task.FromResult(true);
                    }
                });

            client.GetStateAndETagAsync<SecuritySpoolSnapshot>(
                    target.ComponentName,
                    Arg.Any<string>(),
                    Arg.Any<ConsistencyMode?>(),
                    Arg.Any<IReadOnlyDictionary<string, string>>(),
                    Arg.Any<CancellationToken>())
                .Returns(_ =>
                {
                    lock (_gate)
                    {
                        if (fixture.OutageSpool)
                        {
                            throw new IOException("Simulated spool store outage.");
                        }

                        DiskSpoolState state = Load();
                        SecuritySpoolSnapshot? snapshot = state.SnapshotJson is null
                            ? null
                            : JsonSerializer.Deserialize<SecuritySpoolSnapshot>(state.SnapshotJson, Json);
                        return (snapshot!, (snapshot?.Revision ?? 0).ToString(CultureInfo.InvariantCulture));
                    }
                });

            client.TrySaveStateAsync(
                    target.ComponentName,
                    Arg.Any<string>(),
                    Arg.Any<SecuritySpoolSnapshot>(),
                    Arg.Any<string>(),
                    Arg.Any<StateOptions>(),
                    Arg.Any<IReadOnlyDictionary<string, string>>(),
                    Arg.Any<CancellationToken>())
                .Returns(call =>
                {
                    lock (_gate)
                    {
                        if (fixture.OutageSpool)
                        {
                            return Task.FromResult(false);
                        }

                        DiskSpoolState state = Load();
                        SecuritySpoolSnapshot? existing = state.SnapshotJson is null
                            ? null
                            : JsonSerializer.Deserialize<SecuritySpoolSnapshot>(state.SnapshotJson, Json);
                        if (call.ArgAt<string>(3) != (existing?.Revision ?? 0).ToString(CultureInfo.InvariantCulture))
                        {
                            return Task.FromResult(false);
                        }

                        state = state with { SnapshotJson = JsonSerializer.Serialize(call.Arg<SecuritySpoolSnapshot>(), Json) };
                        Save(state);
                        return Task.FromResult(true);
                    }
                });

            client.GetStateAndETagAsync<SecuritySpoolArchivePage>(
                    target.ComponentName,
                    Arg.Any<string>(),
                    Arg.Any<ConsistencyMode?>(),
                    Arg.Any<IReadOnlyDictionary<string, string>>(),
                    Arg.Any<CancellationToken>())
                .Returns(call =>
                {
                    lock (_gate)
                    {
                        if (fixture.OutageSpool)
                        {
                            throw new IOException("Simulated spool store outage.");
                        }

                        DiskSpoolState state = Load();
                        string key = call.ArgAt<string>(1);
                        return state.Archives.TryGetValue(key, out string? pageJson)
                            ? (JsonSerializer.Deserialize<SecuritySpoolArchivePage>(pageJson, Json)!, "1")
                            : (null!, "0");
                    }
                });

            client.TrySaveStateAsync(
                    target.ComponentName,
                    Arg.Any<string>(),
                    Arg.Any<SecuritySpoolArchivePage>(),
                    Arg.Any<string>(),
                    Arg.Any<StateOptions>(),
                    Arg.Any<IReadOnlyDictionary<string, string>>(),
                    Arg.Any<CancellationToken>())
                .Returns(Task.FromResult(false));

            return client;
        }

        private DiskSpoolState Load()
            => File.Exists(fixture.SpoolFilePath)
                ? JsonSerializer.Deserialize<DiskSpoolState>(File.ReadAllText(fixture.SpoolFilePath), Json) ?? new DiskSpoolState(null, null, 0, [])
                : new DiskSpoolState(null, null, 0, []);

        private void Save(DiskSpoolState state)
        {
            string temp = fixture.SpoolFilePath + ".tmp";
            File.WriteAllText(temp, JsonSerializer.Serialize(state, Json));
            File.Move(temp, fixture.SpoolFilePath, overwrite: true);
        }

        private sealed record DiskSpoolState(string? SnapshotJson, string? PendingJson, long PendingEtag, Dictionary<string, string> Archives);
    }

    private sealed class PersistedFileSpoolAuthority(PersistedAgentsHostFixture fixture, ReplicatedSecuritySpoolTarget target)
        : IReplicatedSecuritySpoolAuthority
    {
        private readonly object _gate = new();
        private readonly string _scope = target.ComponentName + "|system/security-observations/" + target.InstallationEpoch;
        private readonly string _initialDigest = Convert.ToHexString(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(new SecuritySpoolSnapshot(target.InstallationEpoch, 0, []))));

        public Task<ReplicatedSecuritySpoolTarget?> GetCurrentAsync(CancellationToken cancellationToken = default)
        {
            cancellationToken.ThrowIfCancellationRequested();
            if (fixture.OutageSpool || fixture.Clock.GetUtcNow() >= target.ValidUntil)
            {
                return Task.FromResult<ReplicatedSecuritySpoolTarget?>(null);
            }

            return Task.FromResult<ReplicatedSecuritySpoolTarget?>(target);
        }

        public Task<bool> AuthorizeAsync(ReplicatedSecuritySpoolTarget requested, string method, SecurityObservationIntent? intent, CancellationToken cancellationToken = default)
        {
            cancellationToken.ThrowIfCancellationRequested();
            return Task.FromResult(!fixture.OutageSpool && requested == target);
        }

        public Task<bool> AuthorizeOriginalLookupAsync(ReplicatedSecuritySpoolTarget requested, SecurityObservationOriginalLookup lookup, CancellationToken cancellationToken = default)
        {
            cancellationToken.ThrowIfCancellationRequested();
            return Task.FromResult(!fixture.OutageSpool && requested == target && lookup is not null);
        }

        public Task<bool> ValidateStateAsync(ReplicatedSecuritySpoolTarget requested, long revision, string digest, CancellationToken cancellationToken = default)
        {
            cancellationToken.ThrowIfCancellationRequested();
            lock (_gate)
            {
                if (fixture.OutageSpool || requested != target)
                {
                    return Task.FromResult(false);
                }

                DiskAuthorityState state = Load();
                return Task.FromResult(state.AnchorRevision == revision && string.Equals(state.AnchorDigest, digest, StringComparison.Ordinal));
            }
        }

        public Task<bool> RecordRevisionAsync(ReplicatedSecuritySpoolTarget requested, long expectedRevision, long nextRevision, string nextDigest, CancellationToken cancellationToken = default)
        {
            cancellationToken.ThrowIfCancellationRequested();
            lock (_gate)
            {
                if (fixture.OutageSpool || requested != target)
                {
                    return Task.FromResult(false);
                }

                DiskAuthorityState state = Load();
                if (state.AnchorRevision != expectedRevision || nextRevision != expectedRevision + 1)
                {
                    return Task.FromResult(false);
                }

                Save(state with { AnchorRevision = nextRevision, AnchorDigest = nextDigest });
                return Task.FromResult(true);
            }
        }

        public Task<bool> AdmitTransitionAsync(AnchoredStateTransition transition, CancellationToken cancellationToken = default)
        {
            cancellationToken.ThrowIfCancellationRequested();
            lock (_gate)
            {
                if (fixture.OutageSpool)
                {
                    return Task.FromResult(false);
                }

                DiskAuthorityState state = Load();
                string exact = JsonSerializer.Serialize(transition, Json);
                if (state.Admissions.TryGetValue(transition.TargetDigest, out string? existing))
                {
                    return Task.FromResult(string.Equals(existing, exact, StringComparison.Ordinal));
                }

                if (!string.Equals(transition.ScopeId, _scope, StringComparison.Ordinal)
                    || transition.ExpectedRevision != state.AnchorRevision
                    || transition.TargetRevision != state.AnchorRevision + 1
                    || !string.Equals(transition.PredecessorDigest, state.AnchorDigest, StringComparison.Ordinal))
                {
                    return Task.FromResult(false);
                }

                state.Admissions[transition.TargetDigest] = exact;
                Save(state);
                return Task.FromResult(true);
            }
        }

        public Task<bool> RecordTransitionAsync(AnchoredStateTransition transition, CancellationToken cancellationToken = default)
        {
            cancellationToken.ThrowIfCancellationRequested();
            lock (_gate)
            {
                if (fixture.OutageSpool)
                {
                    return Task.FromResult(false);
                }

                DiskAuthorityState state = Load();
                string exact = JsonSerializer.Serialize(transition, Json);
                if (!state.Admissions.TryGetValue(transition.TargetDigest, out string? admitted)
                    || !string.Equals(admitted, exact, StringComparison.Ordinal))
                {
                    return Task.FromResult(false);
                }

                if (state.AnchorRevision == transition.TargetRevision
                    && string.Equals(state.AnchorDigest, transition.TargetDigest, StringComparison.Ordinal))
                {
                    return Task.FromResult(true);
                }

                if (state.AnchorRevision != transition.ExpectedRevision
                    || !string.Equals(state.AnchorDigest, transition.PredecessorDigest, StringComparison.Ordinal))
                {
                    return Task.FromResult(false);
                }

                state.Retained[transition.TargetDigest] = exact;
                Save(state with { AnchorRevision = transition.TargetRevision, AnchorDigest = transition.TargetDigest });
                return Task.FromResult(true);
            }
        }

        public Task<bool> RecoverTransitionAsync(AnchoredStateTransition transition, CancellationToken cancellationToken = default)
            => RecordTransitionAsync(transition, cancellationToken);

        public Task<SecurityObservationRecoveryGrant?> AuthorizeAgedOriginalRecoveryAsync(
            ReplicatedSecuritySpoolTarget requested,
            SecurityObservationRecord original,
            SecurityEventRecorderLookup proof,
            CancellationToken cancellationToken = default)
            => Task.FromResult<SecurityObservationRecoveryGrant?>(null);

        public Task<bool> VerifyAgedOriginalRecoveryAsync(
            SecurityObservationRecoveryGrant grant,
            SecurityEventRecorderLookup currentProof,
            CancellationToken cancellationToken = default)
            => Task.FromResult(false);

        public Task<bool> VerifyTransitionAsync(AnchoredStateTransition transition, CancellationToken cancellationToken = default)
        {
            cancellationToken.ThrowIfCancellationRequested();
            lock (_gate)
            {
                if (fixture.OutageSpool || !string.Equals(transition.ScopeId, _scope, StringComparison.Ordinal))
                {
                    return Task.FromResult(false);
                }

                DiskAuthorityState state = Load();
                return Task.FromResult(state.Retained.TryGetValue(transition.TargetDigest, out string? proof)
                    && string.Equals(proof, JsonSerializer.Serialize(transition, Json), StringComparison.Ordinal));
            }
        }

        public Task<bool> VerifyProofAsync(string scopeId, string digest, byte[] proof, CancellationToken cancellationToken = default)
            => Task.FromResult(false);

        private DiskAuthorityState Load()
            => File.Exists(fixture.SpoolAuthorityFilePath)
                ? JsonSerializer.Deserialize<DiskAuthorityState>(File.ReadAllText(fixture.SpoolAuthorityFilePath), Json) ?? new DiskAuthorityState(0, _initialDigest, [], [])
                : new DiskAuthorityState(0, _initialDigest, [], []);

        private void Save(DiskAuthorityState state)
        {
            string temp = fixture.SpoolAuthorityFilePath + ".tmp";
            File.WriteAllText(temp, JsonSerializer.Serialize(state, Json));
            File.Move(temp, fixture.SpoolAuthorityFilePath, overwrite: true);
        }

        private sealed record DiskAuthorityState(long AnchorRevision, string AnchorDigest, Dictionary<string, string> Admissions, Dictionary<string, string> Retained);
    }

    internal sealed class PersistedFileSecurityEventRecorder(PersistedAgentsHostFixture fixture) : ISecurityObservationRecorder
    {
        private readonly object _gate = new();

        public int AppendAttempts { get; private set; }

        public int LookupCalls { get; private set; }

        public Task<SecurityEventRecorderLookup> LookupAsync(SecurityObservationRecord record, CancellationToken cancellationToken = default)
        {
            cancellationToken.ThrowIfCancellationRequested();
            lock (_gate)
            {
                LookupCalls++;
                if (fixture.OutageSecurityLog)
                {
                    return Task.FromResult(new SecurityEventRecorderLookup(SecurityEventRecorderLookupState.Unknown));
                }

                List<PersistedSecurityLogEntry> entries = Load();
                PersistedSecurityLogEntry? found = entries.FirstOrDefault(e =>
                    string.Equals(e.ObservationId, record.Intent.ObservationId, StringComparison.Ordinal));
                if (found is null)
                {
                    return Task.FromResult(new SecurityEventRecorderLookup(SecurityEventRecorderLookupState.NotRecorded));
                }

                return Task.FromResult(new SecurityEventRecorderLookup(
                    SecurityEventRecorderLookupState.Recorded,
                    new SecurityEventRecordReceipt(
                        found.ObservationId,
                        found.RoutingTenantId,
                        found.UtcDay,
                        found.OriginalIntentDigest,
                        found.StreamId,
                        found.Revision,
                        found.EventId)));
            }
        }

        public Task AppendAsync(SecurityObservationRecord record, CancellationToken cancellationToken = default)
        {
            cancellationToken.ThrowIfCancellationRequested();
            lock (_gate)
            {
                AppendAttempts++;
                if (fixture.OutageSecurityLog)
                {
                    throw new IOException("Simulated SecurityEventLog outage.");
                }

                string expectedStream = ReplicatedSecurityObservationSpool.SourceStream(record);
                if (!expectedStream.StartsWith(record.Intent.RoutingTenantId + ":", StringComparison.Ordinal))
                {
                    throw new UnauthorizedAccessException("ACL violation: drain worker may write only to SecurityEventLog(RoutingTenantId, UtcDay).");
                }

                List<PersistedSecurityLogEntry> entries = Load();
                if (!entries.Any(e => string.Equals(e.ObservationId, record.Intent.ObservationId, StringComparison.Ordinal)))
                {
                    long nextRevision = entries.Count(e => string.Equals(e.StreamId, expectedStream, StringComparison.Ordinal)) + 1;
                    string eventId = "evt-" + Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(record.Intent.ObservationId)))[..16];
                    entries.Add(new PersistedSecurityLogEntry(
                        record.Intent.ObservationId,
                        expectedStream,
                        record.Intent.RoutingTenantId,
                        record.UtcDay,
                        ReplicatedSecurityObservationSpool.IntentDigest(record.Intent),
                        record.Intent.ReasonCode,
                        record.Intent.UntrustedFieldsHmac,
                        record.Intent.DigestKeyVersion,
                        nextRevision,
                        eventId,
                        fixture.Clock.GetUtcNow()));
                    Save(entries);
                }

                if (fixture.DropNextSecurityLogAck)
                {
                    fixture.DropNextSecurityLogAck = false;
                    throw new IOException("Simulated lost acknowledgement after SecurityEventLog append.");
                }

                return Task.CompletedTask;
            }
        }

        private List<PersistedSecurityLogEntry> Load()
            => File.Exists(fixture.SecurityLogFilePath)
                ? JsonSerializer.Deserialize<List<PersistedSecurityLogEntry>>(File.ReadAllText(fixture.SecurityLogFilePath), Json) ?? []
                : [];

        private void Save(List<PersistedSecurityLogEntry> entries)
        {
            string temp = fixture.SecurityLogFilePath + ".tmp";
            File.WriteAllText(temp, JsonSerializer.Serialize(entries, Json));
            File.Move(temp, fixture.SecurityLogFilePath, overwrite: true);
        }
    }

    private sealed class PersistedFileFr34Store(
        string directory,
        Fr34ProtectionTarget target,
        TimeProvider clock,
        bool leakPlaintext,
        bool failDestruction) : IFr34ProtectionCanaryEngine, IFr34PersistedCanaryReader, IFr34CanaryAuthority
    {
        private readonly Dictionary<string, byte[]> _deks = new(StringComparer.Ordinal);
        private readonly HashSet<string> _destroyed = new(StringComparer.Ordinal);
        private readonly Dictionary<string, string> _owners = new(StringComparer.Ordinal);

        public Task<Fr34CanaryAuthorization?> ObserveAsync(Fr34ProtectionTarget requested, CancellationToken cancellationToken = default)
        {
            DateTimeOffset now = clock.GetUtcNow();
            return Task.FromResult<Fr34CanaryAuthorization?>(
                requested == target ? new Fr34CanaryAuthorization(target, "auth-rev-1", now, now.AddMinutes(5)) : null);
        }

        public Task<Fr34CanaryReference?> SealAndPersistAsync(Fr34ProtectionTarget requested, string canaryId, byte[] plaintext, CancellationToken cancellationToken = default)
        {
            string recordId = "canary-" + canaryId[..16];
            string keyRef = "dek-" + canaryId[..16];
            byte[] dek = RandomNumberGenerator.GetBytes(32);
            _deks[keyRef] = dek;
            _owners[recordId] = canaryId;

            byte[] persistedBytes;
            if (leakPlaintext)
            {
                persistedBytes = plaintext.ToArray();
            }
            else
            {
                byte[] nonce = RandomNumberGenerator.GetBytes(12);
                byte[] cipher = new byte[plaintext.Length];
                byte[] tag = new byte[16];
                using AesGcm aes = new(dek, 16);
                aes.Encrypt(nonce, plaintext, cipher, tag);
                persistedBytes = [.. nonce, .. tag, .. cipher];
            }

            File.WriteAllBytes(Path.Combine(directory, recordId + ".bin"), persistedBytes);
            return Task.FromResult<Fr34CanaryReference?>(new Fr34CanaryReference(requested, canaryId, recordId, keyRef));
        }

        public Task<Fr34PersistedCanary?> ReadAsync(Fr34CanaryReference reference, CancellationToken cancellationToken = default)
        {
            string path = Path.Combine(directory, reference.RecordId + ".bin");
            if (!File.Exists(path))
            {
                return Task.FromResult<Fr34PersistedCanary?>(null);
            }

            byte[] bytes = File.ReadAllBytes(path);
            EventStorePayloadProtectionMetadata metadata = new(
                PayloadProtectionState.Protected,
                EventStorePayloadProtectionMetadata.CurrentMetadataVersion,
                "aes-256-gcm-v1",
                reference.KeyReference,
                "fr34-canary",
                null);
            return Task.FromResult<Fr34PersistedCanary?>(new Fr34PersistedCanary(reference, bytes, metadata));
        }

        public Task<bool> VerifyCarrierAsync(
            Fr34ProtectionTarget requested,
            string canaryId,
            Fr34CanaryReference reference,
            Fr34PersistedCanary persisted,
            Fr34CanaryAuthorization authorization,
            CancellationToken cancellationToken = default)
            => Task.FromResult(requested == target && _owners.TryGetValue(reference.RecordId, out string? owner) && owner == canaryId && persisted.Bytes.Length > 0);

        public Task<bool> VerifyOwnershipAsync(
            Fr34ProtectionTarget requested,
            string canaryId,
            Fr34CanaryReference reference,
            Fr34CanaryAuthorization authorization,
            CancellationToken cancellationToken = default)
            => Task.FromResult(requested == target && _owners.TryGetValue(reference.RecordId, out string? owner) && owner == canaryId);

        public Task<byte[]?> UnsealAsync(Fr34CanaryReference reference, CancellationToken cancellationToken = default)
        {
            if (!_deks.TryGetValue(reference.KeyReference, out byte[]? dek))
            {
                return Task.FromResult<byte[]?>(null);
            }

            byte[] persisted = File.ReadAllBytes(Path.Combine(directory, reference.RecordId + ".bin"));
            if (leakPlaintext)
            {
                return Task.FromResult<byte[]?>(persisted);
            }

            byte[] nonce = persisted[..12];
            byte[] tag = persisted[12..28];
            byte[] cipher = persisted[28..];
            byte[] plain = new byte[cipher.Length];
            using AesGcm aes = new(dek, 16);
            aes.Decrypt(nonce, cipher, tag, plain);
            return Task.FromResult<byte[]?>(plain);
        }

        public Task<bool> DestroyAsync(Fr34CanaryReference reference, CancellationToken cancellationToken = default)
        {
            if (failDestruction)
            {
                return Task.FromResult(false);
            }

            if (_deks.Remove(reference.KeyReference, out byte[]? dek))
            {
                CryptographicOperations.ZeroMemory(dek);
            }

            _destroyed.Add(reference.KeyReference);
            return Task.FromResult(true);
        }

        public Task<bool> ConfirmDestroyedAsync(Fr34CanaryReference reference, CancellationToken cancellationToken = default)
            => Task.FromResult(_destroyed.Contains(reference.KeyReference) && !_deks.ContainsKey(reference.KeyReference));

        public Task<PayloadUnprotectionOutcome?> ReplayAsync(Fr34CanaryReference reference, CancellationToken cancellationToken = default)
        {
            if (_destroyed.Contains(reference.KeyReference))
            {
                return Task.FromResult<PayloadUnprotectionOutcome?>(
                    PayloadUnprotectionOutcome.Unreadable(UnreadableProtectedDataReason.KeyInvalidatedOrDeleted));
            }

            return Task.FromResult<PayloadUnprotectionOutcome?>(null);
        }
    }
}

internal sealed record PersistedSecurityLogEntry(
    string ObservationId,
    string StreamId,
    string RoutingTenantId,
    string UtcDay,
    string OriginalIntentDigest,
    string ReasonCode,
    string UntrustedFieldsHmac,
    string DigestKeyVersion,
    long Revision,
    string EventId,
    DateTimeOffset RecordedAt);
