namespace Hexalith.Platform.Composition.Tests;

using System.Security.Cryptography;
using System.Text.Json;
using Hexalith.Builds.Tooling.Runtime;
using Hexalith.Builds.Tooling.Workspace;
using Shouldly;

/// <summary>Exercises the private companion before sealing. No release tag, runner or descriptor is issued.</summary>
public sealed class PlatformProjectsCompanionTests
{
    private const string Profile = "durable-story-7-1-package";
    private const string Entry = "tests/Hexalith.Projects.Platform.IntegrationTests/Hexalith.Projects.Platform.IntegrationTests.csproj";

    [Fact]
    public void RefusesOtherSelectionsBeforeResolvingTheClosure()
    {
        using PlatformPartiesProofFixture fixture = new();
        var selected = fixture.Options.RunPlan!.SelectedTest! with
        {
            ModuleId = "projects", Name = Profile, Mode = "package", Executor = "mtp", Entry = Entry,
        };
        var plan = fixture.Options.RunPlan with
        {
            PlatformActiveModule = "projects", SourceMapping = fixture.Options.Mapping with { ActiveModule = "Hexalith.Projects" },
            SelectedTest = selected, SelectedTests = [selected],
        };
        PlatformPreparedNativeBuild.SelectsProjects(plan).ShouldBeTrue();
        foreach (var other in new[]
        {
            selected with { ModuleId = "conversations" }, selected with { Mode = "source" },
            selected with { Name = "durable-story-7-1" }, selected with { Entry = "another.csproj" },
            selected with { Executor = "dotnet" },
        })
            Refuses(plan with { SelectedTest = other, SelectedTests = [other] });
        Refuses(plan with { PlatformActiveModule = "parties" });
        Refuses(plan with { SourceMapping = plan.SourceMapping with { Mode = WorkspaceMode.Source } });
        Refuses(plan with { SelectedTests = [] });
        Refuses(plan with { SelectedTests = [selected, selected] });
        Refuses(plan with { SelectedTests = [selected with { EntryHash = "mismatch" }] });

        static void Refuses(CompositionRunPlan other) =>
            Should.Throw<InvalidDataException>(() => PlatformNativeBuildProducer.Resolve(other)).Message.ShouldContain("prepared Platform package run");
    }

    [Fact]
    public async Task PartiesKeepsItsPrivateSigningKeyAndOwnerProofAsync()
    {
        using var fixture = await PlatformPartiesPackageFixture.CreateFromCandidateAsync("platform-package");
        var (options, _, _) = PlatformNativeBuildProducer.Resolve(fixture.Plan);
        options.UseGeneratedRealm.ShouldBeFalse();
        string.IsNullOrEmpty(options.RunnerSigningKey).ShouldBeFalse();
        var proof = options.PartiesRunProof.ShouldNotBeNull();
        proof.Matches(options).ShouldBeTrue();
        proof.Matches(options with { UseGeneratedRealm = true }).ShouldBeFalse();
    }

    [Fact]
    public async Task ProjectsDefersOnlyRealmInputsAndBuildsTheThreeReleaseComponentsAsync()
    {
        CancellationToken token = TestContext.Current.CancellationToken;
        string scratch = Directory.CreateTempSubdirectory("projects-companion-").FullName;
        string root = Path.Combine(scratch, "Projects");
        try
        {
            CompositionRunPlan plan = await CreatePlanAsync(root, Path.Combine(scratch, "companion"), token);
            var (options, _, servers) = PlatformNativeBuildProducer.Resolve(plan);
            var domain = servers.Single(s => PlatformDeclarationSet.Id(s.Module.Declaration) == "conversations" && s.ServerId == "domain");
            options.UseGeneratedRealm.ShouldBeTrue();
            (options.RunnerSigningKey is null).ShouldBeTrue();
            options.PartiesRunProof.ShouldBeNull();
            var keys = domain.Module.Declaration.GetProperty("runtime").GetProperty("extensions").EnumerateArray()
                .Single(x => x.GetProperty("packageId").GetString() == "Hexalith.Conversations.Server")
                .GetProperty("configurationInputs").EnumerateArray().Select(x => x.GetProperty("key").GetString()).ToArray();
            foreach (string key in new[]
            {
                "Authentication:WorkloadJwtBearer:Authority", "Authentication:WorkloadJwtBearer:Issuer",
                "EventStore:Authentication:Authority", "EventStore:Authentication:TokenEndpoint",
                "EventStore:Authentication:ClientId", "EventStore:Authentication:ClientSecret",
            })
            {
                keys.ShouldContain(key);
                domain.Environment.ContainsKey(key.Replace(":", "__", StringComparison.Ordinal)).ShouldBeFalse(key);
            }
            domain.Environment["Authentication__WorkloadJwtBearer__Audience"].ShouldBe("conversation");
            servers.Any(s => PlatformDeclarationSet.Id(s.Module.Declaration) == "mcpcli").ShouldBeFalse();
            var projects = servers.Single(s => PlatformDeclarationSet.Id(s.Module.Declaration) == "projects");
            projects.Image.ShouldBeNull();
            projects.ProjectPath.ShouldBe(Path.Combine(root, "src", "Hexalith.Projects.Server", "Hexalith.Projects.Server.csproj"));
            var gateway = servers.Single(s => s.ResourceId == "eventstore");
            gateway.EventStoreHost.ShouldNotBeNull().Extensions.ShouldContain(e => e.Module == "projects");
            gateway.ProjectPath.ShouldBe(Path.Combine(options.PlatformRoot, "src", "Hexalith.Platform.EventStoreHost", "Hexalith.Platform.EventStoreHost.csproj"));

            string profile = Path.Combine(options.PlatformRoot, "src", "Hexalith.Platform.Composition", "Declarations", "local-profile.json");
            byte[] original = File.ReadAllBytes(profile);
            var defaults = JsonSerializer.Deserialize<Dictionary<string, string>>(original)!;
            const string Required = "conversations/domain/Authentication:WorkloadJwtBearer:Audience";
            defaults.Remove(Required).ShouldBeTrue();
            File.WriteAllBytes(profile, JsonSerializer.SerializeToUtf8Bytes(defaults));
            Should.Throw<InvalidDataException>(() => PlatformNativeBuildProducer.Resolve(plan)).Message.ShouldContain(Required);
            File.WriteAllBytes(profile, original);

            string path = Path.Combine(plan.Workspace, "plan.json");
            await CompositionDocumentStore.WriteAsync(path, plan, token);
            var result = await CompositionProcess.RunAsync(CompositionProcess.CreateStartInfo("dotnet",
                [typeof(PlatformAppModel).Assembly.Location, "--prepare-native-companion", path], root, null),
                TimeSpan.FromMinutes(20), token);
            result.ExitCode.ShouldBe(0);
            result.ErrorOutput.Length.ShouldBe(0);
            SourceMapping.LoadVerified(Path.Combine(plan.Workspace, "source-mapping", "mapping.json"), options.Mapping.ContentHash);
            using JsonDocument document = JsonDocument.Parse(result.Output);
            JsonElement[] inputs = document.RootElement.EnumerateArray().ToArray();
            inputs.Length.ShouldBe(3);
            Check("catalog-reader", Path.Combine(plan.Workspace, "catalog-reader", "Hexalith.Platform.CatalogBuilder.csproj"));
            Check("owner.projects", projects.ProjectPath!);
            Check("owner.eventstore", gateway.ProjectPath!);

            void Check(string dependency, string project)
            {
                var item = inputs.Single(x => x.GetProperty("role").GetString() == "composition." + Profile + "." + dependency);
                item.EnumerateObject().Select(p => p.Name).Order().ShouldBe(["assets", "entry", "project", "role"]);
                string directory = Path.Combine(plan.Workspace, dependency);
                string name = Path.GetFileNameWithoutExtension(project);
                string entry = Path.Combine(directory, "output", name + ".dll");
                string assets = Path.Combine(dependency == "catalog-reader" ? Path.Combine(directory, "obj")
                    : Path.Combine(directory, "artifacts", "obj", name), "project.assets.json");
                item.GetProperty("project").GetString().ShouldBe(project);
                item.GetProperty("entry").GetString().ShouldBe(entry);
                item.GetProperty("assets").GetString().ShouldBe(assets);
                File.Exists(entry).ShouldBeTrue();
                using var graph = JsonDocument.Parse(File.ReadAllBytes(assets));
                var restore = graph.RootElement.GetProperty("project").GetProperty("restore");
                restore.GetProperty("projectPath").GetString().ShouldBe(project);
                var audit = restore.GetProperty("restoreAuditProperties");
                audit.GetProperty("enableAudit").GetString().ShouldBe("true");
                audit.GetProperty("auditLevel").GetString().ShouldBe("low");
                audit.GetProperty("auditMode").GetString().ShouldBe("all");
                if (dependency == "owner.eventstore")
                {
                    var libraries = graph.RootElement.GetProperty("libraries");
                    foreach (var extension in gateway.EventStoreHost!.Extensions)
                        libraries.GetProperty(extension.PackageId + "/" + extension.PackageVersion).GetProperty("type").GetString().ShouldBe("package");
                    string[] references = libraries.EnumerateObject().Where(lib => lib.Value.GetProperty("type").GetString() == "project")
                        .Select(lib => lib.Name.Split('/')[0]).ToArray();
                    references.ShouldContain("Hexalith.Platform.Identity");
                    references.ShouldContain("Hexalith.Platform.Protection");
                    references.All(name => name.StartsWith("Hexalith.Platform.", StringComparison.Ordinal)).ShouldBeTrue();
                }
            }
        }
        finally { Directory.Delete(scratch, true); }
    }

    private static async Task<CompositionRunPlan> CreatePlanAsync(string root, string workspace, CancellationToken token)
    {
        // Model the companion's input directly from recorded Git trees, independent of consumer release admission.
        string source = PlatformTestRepository.Root;
        string platform = Path.Combine(root, "references", "Hexalith.Platform");
        string builds = Path.Combine(root, "references", "Hexalith.Builds");
        string revision = PlatformTestPins.Git(source, "rev-parse", "HEAD");
        Checkout(Path.Combine(source, "references", "Hexalith.Projects"), root, PlatformTestPins.Git(source, "rev-parse", "HEAD:references/Hexalith.Projects"));
        Checkout(source, platform, revision);
        Checkout(PlatformTestRepository.ReferenceRoot(source, "Hexalith.Builds"), builds, PlatformTestPins.BuildsGitlink);
        // Platform.Protection embeds the owner plan from the consumer's direct EventStore checkout.
        Checkout(PlatformTestRepository.ReferenceRoot(source, "Hexalith.EventStore"), Path.Combine(root, "references", "Hexalith.EventStore"),
            PlatformTestPins.Git(root, "rev-parse", "HEAD:references/Hexalith.EventStore"));
        string manifest = Path.Combine(root, "module", "hexalith.module-manifest.v2.json");
        using var module = JsonDocument.Parse(File.ReadAllBytes(manifest));
        var test = module.RootElement.GetProperty("modules")[0].GetProperty("tests").EnumerateArray().Single(t => t.GetProperty("name").GetString() == Profile);
        test.GetProperty("entry").GetString().ShouldBe(Entry);
        test.GetProperty("mode").GetString().ShouldBe("package");
        test.GetProperty("executor").GetString().ShouldBe("mtp");
        var packages = Directory.EnumerateDirectories(Path.Combine(root, "references"), "Hexalith.*")
            .Select(path => new SourceMappingEntry(Path.GetFileName(path), "package", null));
        SourceMapping mapping = new(WorkspaceMode.Package, root, "Hexalith.Projects",
            [.. packages.Append(new("Hexalith.Projects", "source", root)).OrderBy(entry => entry.Identity, StringComparer.Ordinal)], true)
        {
            PlatformIdentity = new(revision, revision, revision, platform, null, PlatformTestPins.BuildsGitlink,
                PlatformTestPins.ToolVersionRange, Path.Combine(platform, "hexalith-platform.json"), false),
        };
        CompositionWorkspace.CreatePrivateDirectory(workspace);
        await SourceMappingMaterializer.WriteAsync(mapping, workspace, token);
        var now = DateTimeOffset.UtcNow;
        ModuleTestSelection selection = new("projects", Profile, "mtp", Entry, Hash(manifest), Hash(Path.Combine(root, Entry)),
            300, 90, now, now.AddMinutes(5), now.AddMinutes(5), "package");
        return CompositionRunPlanFactory.Create(CompositionRunPlanFactory.NewRunId(), workspace, workspace,
            new CompositionRunPorts(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, [], 14, 15, 16, []), [], [],
            mapping, [manifest], "projects", typeof(PlatformAppModel).Assembly.Location) with
        {
            PlatformDeclarationHash = selection.ManifestHash, SelectedTest = selection, SelectedTests = [selection],
            StartupDeadlineUtc = now.AddMinutes(20),
        };

        static string Hash(string file) => Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(file)));

        static void Checkout(string repository, string destination, string commit)
        {
            PlatformTestPins.Git(repository, "-c", "submodule.recurse=false", "clone", "--shared", "--quiet", "--no-checkout", "--no-recurse-submodules", repository, destination);
            PlatformTestPins.Git(destination, "-c", "submodule.recurse=false", "checkout", "--quiet", "--detach", commit);
        }
    }
}
