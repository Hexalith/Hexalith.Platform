namespace Hexalith.Platform.Works.Tests;

using System.Runtime.InteropServices;
using Hexalith.Platform.Composition;
using Shouldly;
using static Hexalith.Platform.Composition.WorksRegistryAccess;

public sealed class WorksRegistryAccessTests : IDisposable
{
    private const string Tenant = "sdk415-tree-probe";
    private const string Subject = "inert-subject";
    private readonly string _root = Directory.CreateTempSubdirectory("registry-offline-").FullName;
    private readonly Request _page = new(Tenant, "work", "StreamRead", AuthorizedStream: true);
    private Enrollment _current = new("http://127.0.0.1:19090/realms/hexalith-local", Guid.NewGuid(), Subject, Tenant, 1, true, true);
    private string Marker => Path.Combine(_root, "access");
    private string Source => Directory.CreateDirectory(Path.Combine(_root, "source")).FullName;
    private string Evidence => Directory.CreateDirectory(Path.Combine(_root, "evidence")).FullName;
    private static CancellationToken Token => TestContext.Current.CancellationToken;

    private WorksRegistryAccess Open(string? path = null, string tenant = Tenant) =>
        new(tenant, Subject, path ?? Marker, Source, Evidence, _ => Task.FromResult(_current));

    private Grant Login() => new(_current, "hexalith-eventstore", "works-registry-ui", ["ui"], ["work", "work-tree"],
        ["CreateWorkItem", "AssignWorkItem", "ClaimWorkItem", "RequestChild", "StreamRead"],
        DateTimeOffset.UtcNow.AddSeconds(-1), DateTimeOffset.UtcNow.AddMinutes(2), Guid.NewGuid(), 0);

    private static Task PublishAsync(WorksRegistryAccess access, Grant grant) =>
        access.RenewAsync((_, _) => Task.FromResult(grant), Token);

    private static async Task DeniedAsync(Func<Task> action)
    {
        var failure = await Should.ThrowAsync<InvalidOperationException>(action);
        failure.Message.ShouldBe(Refusal);
        failure.InnerException.ShouldBeNull();
    }

    [Fact]
    public async Task EachStartNeedsFreshLoginAndEachPageRereadsTheRotatedFile()
    {
        if (!OperatingSystem.IsLinux()) return;
        using (var access = Open())
        {
            foreach (int start in new[] { 1, 2 })
            {
                var login = Login();
                await PublishAsync(access, login);
                File.GetUnixFileMode(Marker).ShouldBe(UnixFileMode.UserRead | UnixFileMode.UserWrite);
                var first = File.ReadAllBytes(Marker);
                foreach ((string domain, string action) in new[] { ("work", "CreateWorkItem"), ("work", "AssignWorkItem"),
                    ("work", "ClaimWorkItem"), ("work-tree", "RequestChild") })
                {
                    await access.CheckAsync(new(Tenant, domain, action, Parentless: true,
                        AggregateId: action == "RequestChild" ? "registry" : "item"), Token);
                    await access.CheckAsync(new(Tenant, domain, "CommandStatus", CorrespondingStatus: true), Token);
                    await access.CheckAsync(_page with { Domain = domain }, Token);
                }

                await PublishAsync(access, login with { Rotation = 1 });
                var rotated = File.ReadAllBytes(Marker);
                rotated.SequenceEqual(first).ShouldBeFalse();
                await access.CheckAsync(_page, Token);
                if (start == 1)
                {
                    _current = _current with { RealmInstance = Guid.NewGuid() };
                    await DeniedAsync(() => access.CheckAsync(_page, Token));
                    await DeniedAsync(() => PublishAsync(access, login with { Enrollment = _current, Rotation = 2 }));
                    await DeniedAsync(() => PublishAsync(access, login with { Enrollment = _current }));
                    File.ReadAllBytes(Marker).ShouldBe(rotated);
                }
                else
                {
                    File.WriteAllBytes(Marker, first);
                    await DeniedAsync(() => access.CheckAsync(_page, Token));
                }
            }
        }
        Directory.GetFiles(_root).ShouldBeEmpty();
    }

    [Fact]
    public async Task RevocationStopsRequestsAndCleanupPreservesAForeignReplacement()
    {
        if (!OperatingSystem.IsLinux()) return;
        using (var access = Open())
        {
            await PublishAsync(access, Login());
            _current = _current with { Revoked = true };
            await DeniedAsync(() => access.CheckAsync(_page, Token));
            await DeniedAsync(() => PublishAsync(access, Login()));
            string other = Path.Combine(_root, "other");
            File.WriteAllText(other, "unrelated");
            File.Move(other, Marker, overwrite: true);
            Should.Throw<InvalidOperationException>(access.Dispose).Message.ShouldBe(CleanupFailure);
        }
        File.ReadAllText(Marker).ShouldBe("unrelated");
    }

    [Fact]
    public async Task ANewServerRequiresOperatorCleanupOfAnUnknownStaleFile()
    {
        if (!OperatingSystem.IsLinux()) return;
        File.WriteAllText(Marker, "stale");
        File.SetUnixFileMode(Marker, UnixFileMode.UserRead | UnixFileMode.UserWrite);
        using (var blocked = Open())
            await DeniedAsync(() => PublishAsync(blocked, Login()));
        File.ReadAllText(Marker).ShouldBe("stale");
        Directory.GetFiles(_root).ShouldBe([Marker]);
        File.Delete(Marker);
        using var fresh = Open();
        await PublishAsync(fresh, Login());
        await fresh.CheckAsync(_page, Token);
    }

    [Fact]
    public async Task ParentMustStayPrivateForPublicationAndEveryReread()
    {
        if (!OperatingSystem.IsLinux()) return;
        using var access = Open();
        UnixFileMode mode = File.GetUnixFileMode(_root);
        try
        {
            File.SetUnixFileMode(_root, mode | UnixFileMode.GroupExecute);
            await DeniedAsync(() => PublishAsync(access, Login()));
            File.Exists(Marker).ShouldBeFalse();
            File.SetUnixFileMode(_root, mode);
            await PublishAsync(access, Login());
            File.SetUnixFileMode(_root, mode | UnixFileMode.OtherRead);
            await DeniedAsync(() => access.CheckAsync(_page, Token));
        }
        finally { File.SetUnixFileMode(_root, mode); }
    }

    [Fact]
    public async Task RotationCannotBeReusedOrCrossChangesInIssuerOrEnrollment()
    {
        if (!OperatingSystem.IsLinux()) return;
        using var access = Open();
        var login = Login();
        await PublishAsync(access, login);
        await PublishAsync(access, login with { Rotation = 1 });
        await DeniedAsync(() => PublishAsync(access, login with { Rotation = 1 }));
        await DeniedAsync(() => access.CheckAsync(_page, Token));
        foreach (var next in new[] { _current with { Issuer = "http://127.0.0.1:19091/realms/hexalith-local" },
            _current with { Revision = 2 }, _current with { Approved = false } })
        {
            login = Login();
            await PublishAsync(access, login);
            _current = next;
            await DeniedAsync(() => PublishAsync(access, login with { Enrollment = next, Rotation = 1 }));
            await DeniedAsync(() => access.CheckAsync(_page, Token));
        }
        await DeniedAsync(() => PublishAsync(access, Login()));
    }

    [Fact]
    public async Task UnapprovedOrInexactGrantsNeverPublish()
    {
        if (!OperatingSystem.IsLinux()) return;
        using var access = Open();
        var valid = Login();
        foreach (var bad in new[]
        {
            valid with { Enrollment = _current with { Subject = "other" } },
            valid with { Enrollment = _current with { Tenant = "sdk415-tree-other" } },
            valid with { Enrollment = _current with { Issuer = "https://other.invalid" } },
            valid with { Client = "mcpcli" }, valid with { Client = "works" },
            valid with { Audience = "eventstore" }, valid with { Surfaces = [] },
            valid with { Surfaces = ["ui", "ui"] }, valid with { Surfaces = ["agent"] },
            valid with { Surfaces = ["service"] }, valid with { Domains = ["work", "*"] },
            valid with { Permissions = ["*"] }, valid with { Permissions = [.. valid.Permissions, "AdmitChild"] },
            valid with { Permissions = ["CreateWorkItem", "AssignWorkItem", "ClaimWorkItem", "RequestChild"] },
            valid with { NotBefore = DateTimeOffset.UtcNow.AddMinutes(1) },
            valid with { Expires = DateTimeOffset.UtcNow },
        }) await DeniedAsync(() => PublishAsync(access, bad));
        _current = _current with { Ready = false };
        await DeniedAsync(() => PublishAsync(access, Login()));
        File.Exists(Marker).ShouldBeFalse();
    }

    [Fact]
    public async Task OfflineMatrixRefusesEveryOtherCatalogCommandAndUnboundPollOrRead()
    {
        if (!OperatingSystem.IsLinux()) return;
        using var access = Open();
        foreach (var request in new Request[]
        {
            new(Tenant, "work", "CreateWorkItem"), new(Tenant, "work", "RequestChild"),
            new(Tenant, "work-tree", "RequestChild"), new(Tenant, "work-tree", "RequestChild", AggregateId: "other"),
            new(Tenant, "work-tree", "AssignWorkItem"), new(Tenant, "work", "CommandStatus"),
            new(Tenant, "work", "StreamRead"), _page with { Tenant = "other" }, _page with { Domain = "other" },
            _page with { Origin = "agent" }, _page with { Origin = "service" }, _page with { Origin = "agent/ui" },
            _page with { Origin = "service/ui" }, _page with { Origin = "header" },
        }.Concat(new[] { "SpawnChild", "QueueWorkItem", "SuspendWorkItem", "ResumeWorkItem", "CompleteWorkItem",
            "ReportProgress", "ReEstimate", "RescheduleWorkItem", "LinkConversation", "CancelWorkItem", "RejectWorkItem",
            "ExpireWorkItem", "AdmitChild", "RecordChildConflict", "ReserveWorkTreeEdge", "AuthorizeChildCreation", "AttachWorkTreeEdge" }
            .Select(action => new Request(Tenant, action is "ReserveWorkTreeEdge" or "AuthorizeChildCreation" or "AttachWorkTreeEdge"
                ? "work-tree" : "work", action))))
        {
            await PublishAsync(access, Login());
            await DeniedAsync(() => access.CheckAsync(request, Token));
        }
    }

    [Fact]
    public async Task InterruptedReplacementLeavesNoPartialFileOrUsableFallback()
    {
        if (!OperatingSystem.IsLinux()) return;
        using (var access = Open())
        {
            await PublishAsync(access, Login());
            byte[] original = File.ReadAllBytes(Marker);
            await DeniedAsync(() => access.RenewAsync((_, _) => Task.FromResult(Login()), Token,
                () => throw new IOException("inert-private-value")));
            File.ReadAllBytes(Marker).ShouldBe(original);
            Directory.GetFiles(_root).ShouldBe([Marker]);
            await DeniedAsync(() => access.CheckAsync(_page, Token));
            using var cancel = CancellationTokenSource.CreateLinkedTokenSource(Token);
            await Should.ThrowAsync<OperationCanceledException>(() =>
                access.RenewAsync((_, _) => Task.FromResult(Login()), cancel.Token, cancel.Cancel));
            Directory.GetFiles(_root).ShouldBe([Marker]);
            File.ReadAllBytes(Marker).ShouldBe(original);
            Directory.GetFiles(Evidence).ShouldBeEmpty();
        }
        Directory.GetFiles(_root).ShouldBeEmpty();
    }

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public async Task ReadinessAndRenewalHaveOneBoundedDeadline(bool readiness)
    {
        if (!OperatingSystem.IsLinux()) return;
        using var access = new WorksRegistryAccess(Tenant, Subject, Marker, Source, Evidence,
            _ => readiness ? new TaskCompletionSource<Enrollment>().Task : Task.FromResult(_current), TimeSpan.FromMilliseconds(100));
        var error = await Should.ThrowAsync<TimeoutException>(() =>
            access.RenewAsync((_, _) => new TaskCompletionSource<Grant>().Task, Token));
        error.Message.ShouldBe("Registry readiness or renewal timed out.");
        File.Exists(Marker).ShouldBeFalse();
    }

    [Fact]
    public void UnsafeLocationOrTenantIsRejectedWithoutValues()
    {
        if (!OperatingSystem.IsLinux()) return;
        Directory.CreateSymbolicLink(Path.Combine(_root, "linked"), _root);
        foreach (string path in new[] { "relative", Path.Combine(Source, "file"), Path.Combine(Evidence, "file"),
            Path.Combine(_root, "linked/access"), Path.Combine(Source, "../access") })
            Should.Throw<InvalidOperationException>(() => Open(path)).Message.ShouldBe(Refusal);
        foreach (string tenant in new[] { "", "other", "sdk415-tree-", "sdk415-tree-UPPER", "sdk415-tree-a-" })
            Should.Throw<InvalidOperationException>(() => Open(tenant: tenant)).Message.ShouldBe(Refusal);
    }

    [Theory]
    [InlineData("missing")]
    [InlineData("empty")]
    [InlineData("blank")]
    [InlineData("malformed")]
    [InlineData("oversized")]
    [InlineData("shared")]
    [InlineData("symlink")]
    [InlineData("hardlink")]
    [InlineData("moved")]
    [InlineData("copied")]
    public async Task EveryPageRefusesUnsafeFiles(string change)
    {
        if (!OperatingSystem.IsLinux()) return;
        using var access = Open();
        await PublishAsync(access, Login());
        await access.CheckAsync(_page, Token);
        string alias = Path.Combine(_root, "alias");
        switch (change)
        {
            case "missing": File.Delete(Marker); break;
            case "empty": File.WriteAllBytes(Marker, []); break;
            case "blank": File.WriteAllText(Marker, new string(' ', 32)); break;
            case "malformed": File.WriteAllBytes(Marker, new byte[32]); break;
            case "oversized": File.WriteAllBytes(Marker, new byte[32769]); break;
            case "shared": File.SetUnixFileMode(Marker, UnixFileMode.GroupRead | UnixFileMode.UserRead); break;
            case "symlink": File.Move(Marker, alias); File.CreateSymbolicLink(Marker, alias); break;
            case "hardlink": Link(Marker, alias).ShouldBe(0); break;
            case "moved": File.Move(Marker, alias); break;
            case "copied": File.Move(Marker, alias); File.Copy(alias, Marker); break;
        }
        await DeniedAsync(() => access.CheckAsync(_page, Token));
        if (change is "symlink" or "hardlink" or "moved" or "copied")
        {
            Should.Throw<InvalidOperationException>(access.Dispose).Message.ShouldBe(CleanupFailure);
            File.Exists(alias).ShouldBeTrue();
            // Cleanup unlinks the owned name, preserving the surviving alias for recovery.
            new FileInfo(alias).LinkTarget.ShouldBeNull();
            File.Exists(Marker).ShouldBe(change is "symlink" or "copied");
        }
    }

    [Fact]
    public void SourceLaunchUsesTheSameBindingAsThePrebuild()
    {
        if (!OperatingSystem.IsLinux()) return;
        string host = Directory.CreateDirectory(Path.Combine(Source, "src", "Hexalith.Platform.EventStoreHost")).FullName;
        string binding = Path.Combine(host, "WorksRegistry.props");
        foreach (string project in new[] { "Hexalith.Works.Server", "Hexalith.Platform.Works.Runtime" })
        {
            string dir = Directory.CreateDirectory(Path.Combine(Source, "src", project)).FullName;
            File.WriteAllText(Path.Combine(dir, project + ".csproj"), "<Project />");
        }
        string revision = new('a', 40);
        Should.Throw<InvalidOperationException>(() =>
            PlatformEventStoreExtensionBindings.WriteWorksRegistry(Evidence, Source, Source, revision));
        File.WriteAllText(binding, "<Project />");
        var props = System.Xml.Linq.XDocument.Load(
            PlatformEventStoreExtensionBindings.WriteWorksRegistry(Evidence, Source, Source, revision));
        props.Descendants("Import").Single().Attribute("Project")!.Value.ShouldBe(binding);
        props.Descendants("RegistryBindingRoot").Single().Value.ShouldBe(Source);
        props.Descendants("RegistryBindingRevision").Single().Value.ShouldBe(revision);
    }

    [Fact]
    public async Task CleanupUsesHeldDirectoryAfterParentMoves()
    {
        if (!OperatingSystem.IsLinux()) return;
        string folder = Directory.CreateDirectory(Path.Combine(_root, "private"), UnixFileMode.UserRead
            | UnixFileMode.UserWrite | UnixFileMode.UserExecute).FullName;
        string moved = Path.Combine(_root, "moved");
        using (var access = Open(Path.Combine(folder, "access")))
        {
            await PublishAsync(access, Login());
            Directory.Move(folder, moved);
            await DeniedAsync(() => access.CheckAsync(_page, Token));
        }
        Directory.GetFiles(moved).ShouldBeEmpty();
    }

    [Fact]
    public async Task InterruptedPublicationReportsMovedStagingAndPreservesForeignReplacement()
    {
        if (!OperatingSystem.IsLinux()) return;
        using var access = Open();
        string? staged = null;
        var error = await Should.ThrowAsync<InvalidOperationException>(() => access.RenewAsync(
            (_, _) => Task.FromResult(Login()), Token, () =>
            {
                staged = Directory.GetFiles(_root).Single();
                File.Move(staged, Path.Combine(_root, "moved"));
                File.WriteAllText(staged, "unrelated");
                throw new IOException("inert-private-value");
            }));
        error.Message.ShouldBe(CleanupFailure);
        error.InnerException.ShouldBeNull();
        File.ReadAllText(staged!).ShouldBe("unrelated");
        Should.Throw<InvalidOperationException>(access.Dispose).Message.ShouldBe(CleanupFailure);
    }

    [DllImport("libc", EntryPoint = "link")]
    private static extern int Link(string path, string destination);

    public void Dispose() => Directory.Delete(_root, recursive: true);
}
