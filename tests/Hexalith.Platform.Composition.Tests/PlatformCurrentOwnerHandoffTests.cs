namespace Hexalith.Platform.Composition.Tests;

using System.Diagnostics;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;
using Hexalith.Builds.Tooling.Runtime;
using Hexalith.Builds.Tooling.Workspace;
using Hexalith.Platform.CatalogArtifacts;
using Shouldly;

/// <summary>Executes the signed entry/Tooling transport with its bounded test-only security overlay and a fresh reader before application resources start.</summary>
public sealed class PlatformCurrentOwnerHandoffTests
{
    /// <summary>The genuine pinned pair is lock-verified and admitted by its version; crossed, split or out-of-range versions refuse.</summary>
    [Fact]
    public async Task CurrentSignedHostAndToolingPairCannotBeCrossed()
    {
        string tool = typeof(PlatformCurrentOwnerHandoffTests).Assembly.GetCustomAttributes<AssemblyMetadataAttribute>()
            .Single(attribute => attribute.Key == "PlatformTestPublishedToolRoot").Value!;
        string host = Path.Combine(tool, "g4-host", "Hexalith.Builds.Module.AppHost.dll");
        string tooling = Path.Combine(tool, "g4-host", "Hexalith.Builds.Tooling.dll");
        // AR-12 expected identities come from the lock-verified archive, never from literals.
        Hash(host).ShouldBe(PlatformTestPins.LockedArchiveMemberHash(tool, "g4-host/Hexalith.Builds.Module.AppHost.dll"));
        Hash(tooling).ShouldBe(PlatformTestPins.LockedArchiveMemberHash(tool, "g4-host/Hexalith.Builds.Tooling.dll"));
        string? hostVersion = FileVersionInfo.GetVersionInfo(host).ProductVersion;
        string? toolingVersion = FileVersionInfo.GetVersionInfo(tooling).ProductVersion;
        hostVersion.ShouldBe(PlatformTestPins.ToolVersion + "+" + PlatformTestPins.BuildsGitlink);
        toolingVersion.ShouldBe(hostVersion);
        string range = PlatformTestPins.ToolVersionRange;
        PlatformPartiesValidationContext.IsPublishedPair(hostVersion, toolingVersion, range).ShouldBeTrue();
        string foreign = PlatformTestPins.ToolVersion + "+" + new string('0', 40);
        PlatformPartiesValidationContext.IsPublishedPair(hostVersion, foreign, range).ShouldBeFalse();
        PlatformPartiesValidationContext.IsPublishedPair(foreign, toolingVersion, range).ShouldBeFalse();
        PlatformPartiesValidationContext.IsPublishedPair(hostVersion, null, range).ShouldBeFalse();
        // A range whose floor is the next major generation refuses the current pair.
        int major = int.Parse(PlatformTestPins.ToolVersion.Split('.')[0], System.Globalization.CultureInfo.InvariantCulture);
        PlatformPartiesValidationContext.IsPublishedPair(hostVersion, toolingVersion, $"[{major + 1}.0.0, {major + 2}.0.0-0)").ShouldBeFalse();
        await VerifySourceHostAsync(tool, host);
    }

    private static async Task VerifySourceHostAsync(string tool, string host)
    {
        string root = PlatformTestRepository.Root;
        string manifest = Path.Combine(root, "references", "Hexalith.EventStore", "module", "hexalith.module-manifest.v2.json");
        CancellationToken token = TestContext.Current.CancellationToken;
        SourceMapping mapping = await WorkspaceRootResolver.ResolveAsync(manifest, WorkspaceMode.Source, token);
        mapping.PlatformIdentity.ShouldNotBeNull().CatalogCommit.ShouldBe(PlatformTestPins.BuildsGitlink);
        string source = PlatformTestPins.Git(root, "rev-parse", "HEAD:references/Hexalith.EventStore");
        string checkout = mapping.Entries.Single(entry => entry.Identity == "Hexalith.EventStore").Path.ShouldNotBeNull();
        PlatformTestPins.Git(checkout, "rev-parse", "HEAD").ShouldBe(source);
        string workspace = Path.Combine(Path.GetTempPath(), "source-apphost-" + Guid.NewGuid().ToString("N"));
        CompositionWorkspace.CreatePrivateDirectory(workspace);
        try
        {
            DateTimeOffset deadline = DateTimeOffset.UtcNow.AddSeconds(600);
            await SourceMappingMaterializer.WriteAsync(mapping, workspace, token);
            string model = await PlatformManifestCommand.BuildModelAsync(mapping, workspace, deadline, token);
            var plan = CompositionRunPlanFactory.Create(CompositionRunPlanFactory.NewRunId(), workspace,
                Path.Combine(workspace, "dapr-home"), CompositionPortAllocator.Allocate(1), [], [],
                mapping, [manifest], "eventstore", model) with
            {
                PlatformDeclarationHash = Hash(manifest), StartupDeadlineUtc = deadline,
            };
            string planPath = Path.Combine(workspace, "plan.json");
            string receipt = Path.Combine(workspace, "contracts.json");
            await CompositionDocumentStore.WriteAsync(planPath, plan, token);
            await CompositionDaprComponentRenderer.WriteAsync(plan, token);
            string key = CompositionSigningKey.Create();
            var start = CompositionProcess.CreateStartInfo("dotnet", ["exec", host, "--validate-platform"], workspace,
                new Dictionary<string, string>
                {
                    [CompositionEnvironment.PlanPath] = planPath,
                    [CompositionEnvironment.SigningKey] = key,
                    [CompositionEnvironment.RunId] = plan.RunId,
                    [CompositionEnvironment.DaprRuntimePath] = Path.Combine(plan.DaprHome, ".dapr", "bin"),
                    ["DOTNET_ENVIRONMENT"] = "Development",
                    ["DOTNET_STARTUP_HOOKS"] = typeof(StartupHook).Assembly.Location,
                    ["PLATFORM_TEST_CONTRACTS_RECEIPT"] = receipt,
                });
            var result = await CompositionProcess.RunAsync(start, CompositionStartupClock.Remaining(deadline, DateTimeOffset.UtcNow), token);
            result.TimedOut.ShouldBeFalse();
            result.ExitCode.ShouldBe(0, result.ErrorOutput.Replace(key, "[redacted]", StringComparison.Ordinal));
            using JsonDocument observed = JsonDocument.Parse(File.ReadAllBytes(receipt));
            JsonElement body = observed.RootElement.EnumerateArray().Single();
            const string member = "g4-host/Hexalith.EventStore.Contracts.dll";
            string expected = PlatformTestPins.LockedArchiveMemberHash(tool, member);
            string location = body.GetProperty("Location").GetString().ShouldNotBeNull();
            location.ShouldBe(Path.GetFullPath(Path.Combine(tool, member)));
            using var graph = JsonDocument.Parse(File.ReadAllBytes(Path.ChangeExtension(host, ".deps.json")));
            var asset = OwnerPackageLock.ReadAssets(graph.RootElement)["Hexalith.EventStore.Contracts"];
            var sdk = PlatformPartiesPackageFixture.Lock.Verify(asset, PlatformPartiesPackageFixture.PackageFolders, location);
            sdk.Version.ShouldBe(PlatformTestPins.CatalogVersion("EventStore"));
            sdk.ExpectedSha256.ShouldBe(expected);
            TestContext.Current.TestOutputHelper!.WriteLine(JsonSerializer.Serialize(new
            {
                phase = "source-apphost", source, mapping.ContentHash, sdk.Version, expected, loaded = body,
            }));
            body.GetProperty("context").GetString().ShouldBe("Default");
            body.GetProperty("sha256").GetString().ShouldBe(expected);
        }
        finally { Directory.Delete(workspace, true); }
    }

    /// <summary>Preflight can enrich only derived consumer cache; a fresh ordinary proof and reader preserve the same signed command inputs.</summary>
    [Fact]
    public async Task PublishedCurrentValidationThenFreshOrdinaryGeneratePreservesMeasuredAuthorityAsync()
    {
        await AssertPublishedCurrentValidationThenFreshOrdinaryGenerateAsync();
    }

    /// <summary>Wrong key encoding and mixed/stale command, entry-body or source bindings refuse through the actual public host.</summary>
    /// <param name="fault">The single persisted command or transport mutation.</param>
    [Theory]
    [InlineData("wrong-key-encoding")]
    [InlineData("mixed-plan")]
    [InlineData("stale-run")]
    [InlineData("entry-body")]
    [InlineData("source-binding")]
    public async Task PublishedCurrentValidationRefusesChangedAuthorityBeforeEffectsAsync(string fault)
    {
        using var fixture = await PlatformPartiesPackageFixture.CreateAsync(PlatformCurrentOwnerProof.Profile);
        await fixture.PersistClaimStateAsync();
        CompositionRunPlan changed = fixture.Plan;
        if (fault == "mixed-plan") changed = changed with { SelectedTests = [changed.SelectedTest!, changed.SelectedTest! with { Name = "platform-package" }] };
        if (fault == "stale-run") changed = changed with { RunId = CompositionRunPlanFactory.NewRunId() };
        if (fault == "entry-body") changed = changed with { SelectedTest = changed.SelectedTest! with { EntryHash = new string('a', 64) } };
        if (fault == "entry-body") changed = changed with { SelectedTests = [changed.SelectedTest!] };
        if (fault == "source-binding") changed = changed with { SourceMapping = changed.SourceMapping! with
        { PlatformIdentity = changed.SourceMapping!.PlatformIdentity! with { CheckoutCommit = new string('a', 40) } } };
        await CompositionDocumentStore.WriteAsync(Path.Combine(fixture.Workspace, "plan.json"), changed, TestContext.Current.CancellationToken);
        var result = await fixture.RunPublishedValidationAsync(completeCatalog: true, signingKey: fault == "wrong-key-encoding" ? "not-a-key" : null);
        result.ExitCode.ShouldNotBe(0);
        Directory.Exists(Path.Combine(fixture.Workspace, "current-owner")).ShouldBeFalse();
        Directory.Exists(Path.Combine(fixture.Workspace, "platform-components")).ShouldBeFalse();
        Directory.Exists(fixture.Plan.ResourceClaimStateDirectory!).ShouldBeFalse();
        File.Exists(Path.Combine(fixture.Workspace, "validation-probes", "docker-invocations.txt")).ShouldBeFalse();
        File.Exists(Path.Combine(fixture.Workspace, NativeTestHandoff.EndpointCredentialsFileName)).ShouldBeFalse();
    }

    /// <summary>An ordinary plan has no prior key anchor; a fresh well-formed initial key retains the complete measured handoff.</summary>
    [Fact]
    public async Task PublishedCurrentValidationAcceptsFreshWellFormedInitialKeyWithoutPriorAnchorAsync()
    {
        string initialSigningKey = CompositionSigningKey.Create();
        Convert.FromBase64String(initialSigningKey).Length.ShouldBe(48);
        await AssertPublishedCurrentValidationThenFreshOrdinaryGenerateAsync(initialSigningKey);
    }

    private static async Task AssertPublishedCurrentValidationThenFreshOrdinaryGenerateAsync(string? initialSigningKey = null)
    {
        using var fixture = await PlatformPartiesPackageFixture.CreateAsync(PlatformCurrentOwnerProof.Profile);
        DateTimeOffset? declaredStartupDeadline = fixture.Plan.StartupDeadlineUtc;
        declaredStartupDeadline.ShouldNotBeNull();
        if (initialSigningKey is not null) fixture.UsesSigningKey(initialSigningKey).ShouldBeFalse();
        await fixture.PersistClaimStateAsync();
        await CompositionDaprComponentRenderer.WriteAsync(fixture.Plan, TestContext.Current.CancellationToken);
        string mapping = Path.Combine(fixture.Workspace, "source-mapping");
        string snapshot = Path.Combine(mapping, "catalog-versions.json");
        string[] authority = [Path.Combine(fixture.Workspace, "plan.json"), .. Directory.GetFiles(mapping, "*", SearchOption.AllDirectories)];
        var original = authority.ToDictionary(path => path, Hash, StringComparer.Ordinal);
        byte[] originalSnapshot = File.ReadAllBytes(snapshot);
        var validation = await fixture.RunPublishedValidationAsync(completeCatalog: true, signingKey: initialSigningKey);
        validation.ExitCode.ShouldBe(0, validation.ErrorOutput);
        validation.ErrorOutput.ShouldNotContain("requires its exact qualified full owner/public/image cohort");
        validation.ErrorOutput.ShouldNotContain("trusted parent plan/key handoff");
        byte[] validationSnapshot = File.ReadAllBytes(snapshot);
        await PlatformPartiesCatalogHandoffTests.AssertDerivedConsumerEnrichmentAsync(originalSnapshot, validationSnapshot, snapshot, fixture.Seed);
        fixture.AssertValidationRuntimeIntegrity();
        Directory.Exists(Path.Combine(fixture.Workspace, "current-owner")).ShouldBeTrue(
            "The genuine current host and Tooling consumed the authenticated parent plan/key and prepared the measured owner.");
        File.ReadAllLines(Path.Combine(fixture.Workspace, "validation-probes", "images.txt"))
            .ToHashSet(StringComparer.Ordinal).SetEquals(PlatformPartiesPackageFixture.DependencyTags(new()
            {
                PlatformRoot = fixture.Plan.SourceMapping!.PlatformIdentity!.PlatformPath,
                Mapping = fixture.Plan.SourceMapping,
                ActiveModule = fixture.Plan.PlatformActiveModule,
                DeclarationPaths = fixture.Plan.PlatformDeclarationPaths,
                RunPlan = fixture.Plan,
            })).ShouldBeTrue();
        Directory.Exists(fixture.Plan.ResourceClaimStateDirectory!).ShouldBeFalse();
        foreach (var input in original.Where(input => input.Key != snapshot)) Hash(input.Key).ShouldBe(input.Value);
        fixture.Plan.StartupDeadlineUtc.ShouldBe(declaredStartupDeadline);
        var builder = PlatformPartiesPackageFixture.Builder();
        Should.Throw<InvalidOperationException>(() => fixture.Compose(builder, options =>
        {
            PlatformCurrentOwnerProof proof = options.CurrentOwnerProof!;
            proof.Matches(options).ShouldBeTrue();
            options.PartiesRunProof!.Matches(options).ShouldBeTrue();
            options.RunPlan!.ResourceClaimStateDirectory.ShouldBe(fixture.Plan.ResourceClaimStateDirectory);
            PlatformAppModel.MaterializeSourceMapping(options, fixture.Workspace);
            var catalog = PlatformRoutingCatalog.Generate(options, PlatformAppModel.Prepare(options), Path.Combine(fixture.Workspace, "platform-components"));
            using JsonDocument receipt = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(catalog.Directory, "current-reader-receipt.json")));
            proof.VerifyReader(receipt.RootElement);
            TestContext.Current.TestOutputHelper!.WriteLine(JsonSerializer.Serialize(new
            {
                phase = "signed-entry-current-validation-and-fresh-ordinary-reader", proof.SourceRevision,
                initialKeySource = initialSigningKey is null ? "original-fixture-key" : "fresh-independent-key",
                priorPlanKeyAnchor = false,
                qualificationCredit = false, runtimeBodies = proof.Bodies, packageArchives = proof.PackageArchives,
                loadedArtifacts = receipt.RootElement.GetProperty("loadedArtifacts"),
            }));
            proof.Matches(options).ShouldBeTrue();
            foreach (var input in original.Where(input => input.Key != snapshot)) Hash(input.Key).ShouldBe(input.Value);
            throw new InvalidOperationException("Expected real signed current validation and ordinary catalog; stop before resources.");
        }, signingKey: initialSigningKey)).Message.ShouldBe("Expected real signed current validation and ordinary catalog; stop before resources.");
        await PlatformPartiesCatalogHandoffTests.AssertDerivedConsumerEnrichmentAsync(validationSnapshot, File.ReadAllBytes(snapshot), snapshot, fixture.Seed);
        fixture.Plan.StartupDeadlineUtc.ShouldBe(declaredStartupDeadline);
        builder.Resources.ShouldBeEmpty();
        Directory.Exists(fixture.Plan.ResourceClaimStateDirectory!).ShouldBeFalse();
        File.Exists(Path.Combine(fixture.Workspace, NativeTestHandoff.EndpointCredentialsFileName)).ShouldBeFalse();
    }

    private static string Hash(string path) => Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(path)));
}
