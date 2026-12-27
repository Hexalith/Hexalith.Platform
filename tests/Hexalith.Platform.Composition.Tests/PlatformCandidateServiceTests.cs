namespace Hexalith.Platform.Composition.Tests;

using System.Security.Cryptography;
using System.Text.Json;
using Hexalith.Builds.Tooling.Runtime;
using Hexalith.Builds.Tooling.Workspace;
using Hexalith.Platform.CatalogArtifacts;
using Shouldly;

/// <summary>Checks candidate service selection independently of released fixture profiles.</summary>
public sealed class PlatformCandidateServiceTests
{
    [Fact]
    public void CandidateServiceRequiresTheMappedReleaseEntry()
    {
        using var workspace = new ServiceWorkspace();
        const string relative = "src/Hexalith.Folders.Server/Hexalith.Folders.Server.csproj";
        string project = Path.Combine(workspace.Root, relative);
        Directory.CreateDirectory(Path.GetDirectoryName(project)!);
        File.WriteAllText(project, "<Project />");
        SourceMapping mapping = new(WorkspaceMode.Package, workspace.Root, "Hexalith.Folders",
            [new("Hexalith.Folders", "source", workspace.Root)], true);
        string entry = Path.Combine(workspace.Root, "candidate", "release", "bin", "Hexalith.Folders.Server", "release", "Hexalith.Folders.Server.dll");
        Should.Throw<InvalidDataException>(() => PlatformServerBindings.CandidateService(mapping, workspace.Root, "folders/domain", relative))
            .Message.ShouldContain("Hexalith.Folders.Server");
        Directory.CreateDirectory(Path.GetDirectoryName(entry)!);
        File.WriteAllText(entry, "fixture");
        Should.Throw<InvalidDataException>(() => PlatformServerBindings.CandidateService(mapping, workspace.Root, "folders/domain", null));
        PlatformServerBindings.CandidateService(mapping, workspace.Root, "folders/domain", relative).ShouldBe((project, entry));
        PlatformServerBinding server = new(null!, "domain", "folders", "folders", project, null, "/ready", new Dictionary<string, string>(), []) { CandidateEntry = entry };
        var description = JsonSerializer.SerializeToElement(PlatformRoutingCatalogBootstrap.DescribeHost(server, new() { Mapping = mapping, PlatformRoot = workspace.Root }));
        description.GetProperty("artifactKind").GetString().ShouldBe("candidate-release");
        description.GetProperty("artifact").GetString().ShouldBe(entry);
        description.GetProperty("artifactSha256").GetString().ShouldBe(Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(entry))));
    }

    [Fact]
    public void AuthenticatedOverlayChangesOnlyCandidateBodiesAndRejectsOtherAttempts()
    {
        using var workspace = new ServiceWorkspace();
        const string owner = "Hexalith.Folders";
        const string package = owner + ".Contracts";
        string run = CompositionRunPlanFactory.NewRunId();
        var mapping = new SourceMapping(WorkspaceMode.Package, workspace.Root, owner, [new(owner, "source", workspace.Root)], true)
        {
            PlatformIdentity = new("commit", "commit", "commit", workspace.Root, null, null, null, "identity", false),
        };
        var selection = new ModuleTestSelection("folders", "integration", "mtp", "Tests.csproj", "manifest", "project", 30, 30, default, default, default, "package");
        var plan = CompositionRunPlanFactory.Create(run, workspace.Root, Path.Combine(workspace.Root, "dapr"),
            new CompositionRunPorts(20001, 20002, 20003, 20004, 20005, 20006, 20007, 20008, 20009, 20010, 20011, 20012, 20013,
                [20014], 20015, 20016, 20017, [new(20018, 20019, 20020, 20021)]),
            [new("folders", "folders", "folders", "Folders.csproj")], []) with
        {
            PlatformActiveModule = "folders", SelectedTest = selection, SelectedTests = [selection], SourceMapping = mapping,
            PlatformDeclarationPaths = ["manifest.json"], PlatformDeclarationHash = "manifest", CompositionContentIdentity = "composition",
        };
        var candidate = JsonSerializer.SerializeToElement(new { moduleId = "folders" });
        plan = plan with { CandidatePolicy = new(run, plan.AttemptId, 1, candidate, default, default) };
        var options = new PlatformCompositionOptions
        {
            PlatformRoot = workspace.Root, Mapping = mapping, ActiveModule = "folders", RunPlan = plan, DeclarationPaths = plan.PlatformDeclarationPaths,
        };
        string directory = Directory.CreateDirectory(Path.Combine(workspace.Root, "candidate")).FullName;
        Directory.CreateDirectory(Path.Combine(workspace.Root, "eng"));
        Directory.CreateDirectory(Path.Combine(workspace.Root, "source-mapping"));
        File.WriteAllBytes(Path.Combine(workspace.Root, "source-mapping", "mapping.json"), JsonSerializer.SerializeToUtf8Bytes(mapping));
        File.Copy(OwnerPackageLock.PathFor(PlatformTestRepository.Root), OwnerPackageLock.PathFor(workspace.Root));
        var published = OwnerPackageLock.Load(OwnerPackageLock.PathFor(workspace.Root));
        var original = published.Entries.Single(e => e.Id == package);
        string digest = Convert.ToBase64String(SHA512.HashData("candidate"u8));
        string feed = Directory.CreateDirectory(Path.Combine(directory, "feed")).FullName;
        foreach (string id in new[] { package, owner })
            File.WriteAllBytes(Path.Combine(feed, id + "." + original.Version + ".nupkg"), "candidate"u8.ToArray());
        byte[] body = JsonSerializer.SerializeToUtf8Bytes(new
        {
            purpose = "hexalith.candidate-packages.v1", plan.RunId, plan.AttemptId, plan.EnvironmentId, plan.PlatformActiveModule,
            plan.SourceMappingHash, plan.CompositionContentIdentity, plan.PlatformDeclarationHash, candidate,
            archives = new Dictionary<string, string> { [package] = digest, [owner] = digest },
            expected = new { items = new[] { new { artifactId = package, kind = "contracts", version = original.Version }, new { artifactId = owner, kind = "server", version = original.Version } } },
        });
        string key = CompositionSigningKey.Create();
        byte[] mac = HMACSHA256.HashData(Convert.FromBase64String(key), body);
        File.WriteAllBytes(Path.Combine(directory, "handoff.json"), body);
        File.WriteAllBytes(Path.Combine(directory, "handoff.mac"), mac);
        Should.Throw<InvalidDataException>(() => PlatformCandidateProof.Authenticate(options, CompositionSigningKey.Create(), true));
        Should.Throw<InvalidDataException>(() => PlatformCandidateProof.Verify(plan with { AttemptId = "other" }, body, mac, key));
        var proof = PlatformCandidateProof.Authenticate(options, key, true);
        var packages = proof.Packages(options);
        packages.Require(package, original.Version).ContentHash.ShouldBe(digest);
        packages.Entries.Where(row => row.Id != package).ShouldBe(published.Entries.Where(row => row.Id != package));
        OwnerPackageLock.Load(published.Path).Sha256.ShouldBe(published.Sha256);
        File.AppendAllText(Path.Combine(feed, owner + "." + original.Version + ".nupkg"), "changed");
        Should.Throw<InvalidDataException>(() => PlatformCandidateProof.Authenticate(options, key, true)).Message.ShouldContain(owner);
        File.AppendAllText(packages.Path, " ");
        Should.Throw<InvalidDataException>(() => proof.Packages(options));
    }

    private sealed class ServiceWorkspace : IDisposable
    {
        internal string Root { get; } = Directory.CreateTempSubdirectory().FullName;
        public void Dispose() => Directory.Delete(Root, recursive: true);
    }
}
