namespace Hexalith.Platform.Composition.Tests;

using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;
using Aspire.Hosting;
using Hexalith.Builds.Tooling.Manifest;
using Hexalith.Builds.Tooling.Runtime;
using Hexalith.Builds.Tooling.Workspace;
using Shouldly;

/// <summary>Verifies dynamic selected-server derivation, precedence, and proof binding of runner signing-key configuration.</summary>
public sealed class PlatformRunnerConfigurationTests
{
    private static string Root => PlatformTestRepository.Root;

    private static string ExpectedValidAudiences => JsonSerializer.Serialize(new[] { CompositionEnvironment.TokenAudience });

    [Fact]
    public void RunnerConfigurationEmitsJwtBearerForEverySelectedServerAndTenantsBindingsOnlyForSelectedTenants()
    {
        const string signingKey = "runner-test-signing-key-256-bit-material";
        string[] servers =
        [
            "eventstore/gateway",
            "tenants/domain",
            "tenants/api",
            "memories/server",
            "memories/domain",
            "memories/clock",
            "memories/telemetry",
            "parties/domain",
            "conversations/domain",
            "conversations/api",
        ];

        Dictionary<string, string> configuration = PlatformAppModel.RunnerConfiguration(signingKey, useGeneratedRealm: false, servers);

        // 4 JwtBearer keys per server + 4 Tenants-specific keys for each of the 2 Tenants servers.
        configuration.Count.ShouldBe((servers.Length * 4) + 8);
        foreach (string server in servers)
        {
            configuration[server + "/Authentication:JwtBearer:SigningKey"].ShouldBe(signingKey);
            configuration[server + "/Authentication:JwtBearer:Issuer"].ShouldBe(CompositionEnvironment.TokenIssuer);
            configuration[server + "/Authentication:JwtBearer:Audience"].ShouldBe(CompositionEnvironment.TokenAudience);
            configuration[server + "/Authentication:JwtBearer:ValidAudiences"].ShouldBe(ExpectedValidAudiences);
        }

        foreach (string tenantsServer in new[] { "tenants/domain", "tenants/api" })
        {
            configuration[tenantsServer + "/EventStore:Authentication:SigningKey"].ShouldBe(signingKey);
            configuration[tenantsServer + "/EventStore:Authentication:Issuer"].ShouldBe(CompositionEnvironment.TokenIssuer);
            configuration[tenantsServer + "/EventStore:Authentication:Audience"].ShouldBe(CompositionEnvironment.TokenAudience);
            configuration[tenantsServer + "/Jwt:SigningKey"].ShouldBe(signingKey);
        }

        configuration.Keys.ShouldNotContain(key => key.StartsWith("eventstore/gateway/EventStore:Authentication:", StringComparison.Ordinal));
        configuration.Keys.ShouldNotContain(key => key.StartsWith("eventstore/gateway/Jwt:", StringComparison.Ordinal));
    }

    [Fact]
    public void RunnerConfigurationDerivesExtraSelectedServersAndOmitsUnselectedServers()
    {
        const string signingKey = "runner-extra-server-signing-key-256-bit";
        string[] servers = ["timesheets/host", "folders/domain", "projects/domain", "custom/api"];

        Dictionary<string, string> configuration = PlatformAppModel.RunnerConfiguration(signingKey, useGeneratedRealm: false, servers);

        configuration.Count.ShouldBe(servers.Length * 4);
        foreach (string server in servers)
        {
            configuration[server + "/Authentication:JwtBearer:SigningKey"].ShouldBe(signingKey);
            configuration[server + "/Authentication:JwtBearer:Issuer"].ShouldBe(CompositionEnvironment.TokenIssuer);
            configuration[server + "/Authentication:JwtBearer:Audience"].ShouldBe(CompositionEnvironment.TokenAudience);
            configuration[server + "/Authentication:JwtBearer:ValidAudiences"].ShouldBe(ExpectedValidAudiences);
        }

        configuration.Keys.ShouldNotContain(key => key.StartsWith("tenants/", StringComparison.Ordinal));
        configuration.Keys.ShouldNotContain(key => key.StartsWith("eventstore/", StringComparison.Ordinal));
        configuration.Keys.ShouldNotContain(key => key.StartsWith("memories/", StringComparison.Ordinal));
        configuration.Keys.ShouldNotContain(key => key.StartsWith("parties/", StringComparison.Ordinal));
        configuration.Keys.ShouldNotContain(key => key.StartsWith("conversations/", StringComparison.Ordinal));
    }

    [Fact]
    public void RunnerConfigurationReturnsEmptyDictionaryWhenUseGeneratedRealmIsTrue()
    {
        Dictionary<string, string> configuration = PlatformAppModel.RunnerConfiguration(
            "runner-ignored-in-generated-realm",
            useGeneratedRealm: true,
            ["eventstore/gateway", "tenants/domain", "tenants/api", "timesheets/host"]);

        configuration.ShouldBeEmpty();
    }

    [Fact]
    public void RunnerConfigurationRejectsNullOrInvalidServersAndSigningKey()
    {
        Should.Throw<ArgumentNullException>(() => PlatformAppModel.RunnerConfiguration("valid-key", useGeneratedRealm: false, null!));
        Should.Throw<ArgumentNullException>(() => PlatformAppModel.RunnerConfiguration("valid-key", useGeneratedRealm: true, null!));

        foreach (string? invalidServer in new string?[] { null, "", "   " })
        {
            Should.Throw<ArgumentException>(() => PlatformAppModel.RunnerConfiguration("valid-key", useGeneratedRealm: false, [invalidServer!]));
            Should.Throw<ArgumentException>(() => PlatformAppModel.RunnerConfiguration("valid-key", useGeneratedRealm: true, [invalidServer!]));
        }

        foreach (string? invalidKey in new string?[] { null, "", "   " })
        {
            Should.Throw<ArgumentException>(() => PlatformAppModel.RunnerConfiguration(invalidKey!, useGeneratedRealm: false, ["eventstore/gateway"]));
        }
    }

    [Fact]
    public void PrepareAndComposeRunBindRunnerSigningKeyForSyntheticDomainModuleDeclaringJwtBearer()
    {
        string workspace = Path.Combine(Path.GetTempPath(), "platform-runner-custom-domain-" + Guid.NewGuid().ToString("N"));
        string customRoot = Path.Combine(workspace, "custom");
        string manifestPath = Path.Combine(customRoot, "module", "hexalith.module-manifest.v2.json");
        string projectRelative = "src/Hexalith.Custom.Api/Hexalith.Custom.Api.csproj";
        string projectPath = Path.Combine(customRoot, projectRelative);
        Directory.CreateDirectory(Path.GetDirectoryName(manifestPath)!);
        Directory.CreateDirectory(Path.GetDirectoryName(projectPath)!);
        try
        {
            File.WriteAllText(projectPath, "<Project />");
            File.WriteAllText(manifestPath, CreateSyntheticJwtBearerManifest("custom", "api", "Hexalith.Custom.Api"));

            SourceMapping mapping = CreateSourceMappingWithIsolatedEventStore(workspace, new SourceMappingEntry("Hexalith.Custom", "source", customRoot));
            Dictionary<string, string> projects = new(PlatformServerBindings.ReferenceProjects, StringComparer.Ordinal)
            {
                ["custom/api"] = projectRelative,
            };
            const string signingKey = "runner-synthetic-domain-signing-key-256-bit";

            PlatformCompositionOptions prepareOptions = new()
            {
                PlatformRoot = Root,
                Mapping = mapping,
                ActiveModule = "custom",
                DeclarationPaths = [manifestPath],
                Projects = projects,
                RunnerSigningKey = signingKey,
            };

            IReadOnlyList<PlatformServerBinding> prepared = PlatformAppModel.Prepare(prepareOptions);
            PlatformServerBinding gateway = prepared.Single(server => server.ResourceId == "eventstore");
            PlatformServerBinding customServer = prepared.Single(server => server.ResourceId == "custom");
            PlatformServerBinding tenantsDomain = prepared.Single(server => server.ResourceId == "tenants");
            PlatformServerBinding tenantsApi = prepared.Single(server => server.ResourceId == "tenants-api");

            AssertJwtBearerBindings(gateway.Environment, signingKey);
            AssertJwtBearerBindings(customServer.Environment, signingKey);
            AssertTenantsBindings(tenantsDomain.Environment, signingKey);
            AssertTenantsBindings(tenantsApi.Environment, signingKey);

            // Direct PlatformLocalProfile.Bind fallback also resolves RunnerSigningKey without precomputed dictionary.
            PlatformModuleDeclaration customDeclaration = PlatformDeclarationSet.Load(prepareOptions)
                .Single(module => PlatformDeclarationSet.Id(module.Declaration) == "custom");
            Dictionary<string, string> directBound = PlatformLocalProfile.Bind(prepareOptions, customDeclaration, "api");
            AssertJwtBearerBindings(directBound, signingKey);

            // End-to-end ComposeRun binds RunnerSigningKey onto options without pre-populating options.Configuration.
            string runWorkspace = Path.Combine(workspace, "run");
            Directory.CreateDirectory(runWorkspace);
            CompositionRunPlan plan = CompositionRunPlanFactory.Create(
                CompositionRunPlanFactory.NewRunId(),
                runWorkspace,
                runWorkspace,
                CompositionPortAllocator.Allocate(1),
                [],
                [],
                mapping with { Entries = [.. mapping.Entries, new SourceMappingEntry("Hexalith.Platform", "source", Root)] },
                [manifestPath],
                "custom",
                typeof(PlatformAppModel).Assembly.Location) with
            {
                PlatformDeclarationHash = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(manifestPath))),
            };

            IDistributedApplicationBuilder builder = CreateBuilder();
            PlatformServerBinding? observedCustom = null;
            PlatformServerBinding? observedGateway = null;
            Should.Throw<InvalidOperationException>(() =>
                PlatformAppModel.ComposeRun(builder, plan, signingKey, seedProject: null, options =>
                {
                    options.RunnerSigningKey.ShouldBe(signingKey);
                    options.UseGeneratedRealm.ShouldBeFalse();
                    options.Configuration.ShouldBeEmpty();
                    IReadOnlyList<PlatformServerBinding> servers = PlatformAppModel.Prepare(options with { Projects = projects });
                    observedGateway = servers.Single(server => server.ResourceId == "eventstore");
                    observedCustom = servers.Single(server => server.ResourceId == "custom");
                    throw new InvalidOperationException("Stop after ComposeRun options verification.");
                })).Message.ShouldBe("Stop after ComposeRun options verification.");

            observedGateway.ShouldNotBeNull();
            observedCustom.ShouldNotBeNull();
            AssertJwtBearerBindings(observedGateway.Environment, signingKey);
            AssertJwtBearerBindings(observedCustom.Environment, signingKey);
            builder.Resources.ShouldBeEmpty();
        }
        finally
        {
            Directory.Delete(workspace, recursive: true);
        }
    }

    [Fact]
    public void TimesheetsComposeRunBindsRunnerSigningKeyAcrossSelectedServers()
    {
        string workspace = Path.Combine(Path.GetTempPath(), "platform-runner-timesheets-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(workspace);
        try
        {
            string candidate = Path.Combine(Root, "eng", "timesheets-deployment", "hexalith.module-manifest.v2.json");
            SourceMapping mapping = CreateSourceMappingWithIsolatedEventStore(workspace);
            CompositionRunPlan plan = CompositionRunPlanFactory.Create(
                CompositionRunPlanFactory.NewRunId(),
                workspace,
                workspace,
                CompositionPortAllocator.Allocate(1),
                [],
                [],
                mapping with { Entries = [.. mapping.Entries, new SourceMappingEntry("Hexalith.Platform", "source", Root)] },
                [candidate],
                "timesheets",
                typeof(PlatformAppModel).Assembly.Location) with
            {
                PlatformDeclarationHash = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(candidate))),
            };

            const string signingKey = "runner-timesheets-signing-key-256-bit-material";
            IDistributedApplicationBuilder builder = CreateBuilder();
            PlatformServerBinding? timesheetsHost = null;
            PlatformServerBinding? gateway = null;
            Should.Throw<InvalidOperationException>(() =>
                PlatformAppModel.ComposeRun(builder, plan, signingKey, seedProject: null, options =>
                {
                    options.TimesheetsEnabled.ShouldBeTrue();
                    options.RunnerSigningKey.ShouldBe(signingKey);
                    options.Configuration.ShouldBeEmpty();
                    IReadOnlyList<PlatformServerBinding> servers = PlatformAppModel.Prepare(options);
                    gateway = servers.Single(server => server.ResourceId == "eventstore");
                    timesheetsHost = servers.Single(server => server.ResourceId == "timesheets");
                    throw new InvalidOperationException("Stop after Timesheets binding verification.");
                })).Message.ShouldBe("Stop after Timesheets binding verification.");

            gateway.ShouldNotBeNull();
            timesheetsHost.ShouldNotBeNull();
            AssertJwtBearerBindings(gateway.Environment, signingKey);
            AssertJwtBearerBindings(timesheetsHost.Environment, signingKey);
            timesheetsHost.Environment["EventStore__Authentication__SigningKey"].ShouldBe(signingKey);
            builder.Resources.ShouldBeEmpty();
        }
        finally
        {
            Directory.Delete(workspace, recursive: true);
        }
    }

    [Fact]
    public void ExplicitConfigurationOverridesRunnerSigningKeyAndRunnerDefaultsBeatLocalProfile()
    {
        string workspace = Path.Combine(Path.GetTempPath(), "platform-runner-precedence-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(workspace);
        try
        {
            const string runnerSigningKey = "runner-default-signing-key-256-bit-value";
            const string explicitSigningKey = "explicit-override-signing-key-256-bit-value";
            const string explicitAudience = "explicit-override-audience";
            const string explicitIssuer = "explicit-override-issuer";
            SourceMapping mapping = CreateSourceMappingWithIsolatedEventStore(workspace);

            // 1. Runner defaults beat local-profile.json (where SigningKey is empty and would generate a random secret),
            //    while explicit options.Configuration beats RunnerConfiguration for overridden keys.
            PlatformCompositionOptions partialOverride = new()
            {
                PlatformRoot = Root,
                Mapping = mapping,
                ActiveModule = "eventstore",
                RunnerSigningKey = runnerSigningKey,
                Configuration = new Dictionary<string, string>(StringComparer.Ordinal)
                {
                    ["eventstore/gateway/Authentication:JwtBearer:Audience"] = explicitAudience,
                    ["eventstore/gateway/Authentication:JwtBearer:Issuer"] = explicitIssuer,
                },
            };

            PlatformServerBinding partiallyOverriddenGateway = PlatformAppModel.Prepare(partialOverride).Single();
            partiallyOverriddenGateway.Environment["Authentication__JwtBearer__SigningKey"].ShouldBe(runnerSigningKey);
            partiallyOverriddenGateway.Environment["Authentication__JwtBearer__Audience"].ShouldBe(explicitAudience);
            partiallyOverriddenGateway.Environment["Authentication__JwtBearer__Issuer"].ShouldBe(explicitIssuer);
            partiallyOverriddenGateway.Environment["Authentication__JwtBearer__ValidAudiences__0"].ShouldBe(CompositionEnvironment.TokenAudience);

            // 2. Explicit options.Configuration also wins when overriding SigningKey itself.
            PlatformCompositionOptions keyOverride = partialOverride with
            {
                Configuration = new Dictionary<string, string>(StringComparer.Ordinal)
                {
                    ["eventstore/gateway/Authentication:JwtBearer:SigningKey"] = explicitSigningKey,
                },
            };

            PlatformServerBinding keyOverriddenGateway = PlatformAppModel.Prepare(keyOverride).Single();
            keyOverriddenGateway.Environment["Authentication__JwtBearer__SigningKey"].ShouldBe(explicitSigningKey);
            keyOverriddenGateway.Environment["Authentication__JwtBearer__Issuer"].ShouldBe(CompositionEnvironment.TokenIssuer);
            keyOverriddenGateway.Environment["Authentication__JwtBearer__Audience"].ShouldBe(CompositionEnvironment.TokenAudience);
            keyOverriddenGateway.Environment["Authentication__JwtBearer__ValidAudiences__0"].ShouldBe(CompositionEnvironment.TokenAudience);

            // Sanity check that local-profile.json has empty SigningKey so RunnerConfiguration precedence over defaults is proven.
            string profilePath = Path.Combine(Root, "src", "Hexalith.Platform.Composition", "Declarations", "local-profile.json");
            Dictionary<string, string> localDefaults = JsonSerializer.Deserialize<Dictionary<string, string>>(File.ReadAllText(profilePath))!;
            localDefaults["eventstore/gateway/Authentication:JwtBearer:SigningKey"].ShouldBeEmpty();
        }
        finally
        {
            Directory.Delete(workspace, recursive: true);
        }
    }

    [Fact]
    public void ComposeRunSetsRunnerSigningKeyToNullWhenUseGeneratedRealmIsTrue()
    {
        string workspace = Path.Combine(Path.GetTempPath(), "platform-runner-complete-realm-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(workspace);
        try
        {
            SourceMapping mapping = CreateSourceMappingWithIsolatedEventStore(workspace);
            string completeManifest = Path.Combine(Root, PlatformDeclarationSet.CompleteManifest);
            CompositionRunPlan plan = CompositionRunPlanFactory.Create(
                CompositionRunPlanFactory.NewRunId(),
                workspace,
                workspace,
                CompositionPortAllocator.Allocate(1),
                [],
                [],
                mapping with { Entries = [.. mapping.Entries, new SourceMappingEntry("Hexalith.Platform", "source", Root)] },
                [completeManifest],
                PlatformDeclarationSet.CompleteModule,
                typeof(PlatformAppModel).Assembly.Location);

            IDistributedApplicationBuilder builder = CreateBuilder();
            bool observed = false;
            Should.Throw<InvalidOperationException>(() =>
                PlatformAppModel.ComposeRun(builder, plan, "must-not-be-carried-in-complete-mode", seedProject: null, options =>
                {
                    observed = true;
                    options.UseGeneratedRealm.ShouldBeTrue();
                    options.CompleteRunner.ShouldBeTrue();
                    options.RunnerSigningKey.ShouldBeNull();
                    options.Configuration.ShouldBeEmpty();
                    throw new InvalidOperationException("Stop after generated-realm options verification.");
                })).Message.ShouldBe("Stop after generated-realm options verification.");

            observed.ShouldBeTrue();
            builder.Resources.ShouldBeEmpty();
        }
        finally
        {
            Directory.Delete(workspace, recursive: true);
        }
    }

    [Fact]
    public void ComposeRunRefusesNullOrWhitespaceSigningKeyWhenUseGeneratedRealmIsFalse()
    {
        string workspace = Path.Combine(Path.GetTempPath(), "platform-runner-invalid-key-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(workspace);
        try
        {
            SourceMapping mapping = CreateSourceMappingWithIsolatedEventStore(workspace);
            string eventStoreManifest = Path.Combine(mapping.Entries.Single(entry => entry.Identity == "Hexalith.EventStore").Path!, "module", "hexalith.module-manifest.v2.json");
            CompositionRunPlan plan = CompositionRunPlanFactory.Create(
                CompositionRunPlanFactory.NewRunId(),
                workspace,
                workspace,
                CompositionPortAllocator.Allocate(1),
                [],
                [],
                mapping with { Entries = [.. mapping.Entries, new SourceMappingEntry("Hexalith.Platform", "source", Root)] },
                [eventStoreManifest],
                "eventstore",
                typeof(PlatformAppModel).Assembly.Location);

            IDistributedApplicationBuilder builder = CreateBuilder();
            Should.Throw<ArgumentNullException>(() => PlatformAppModel.ComposeRun(builder, plan, null!, seedProject: null));
            Should.Throw<ArgumentException>(() => PlatformAppModel.ComposeRun(builder, plan, string.Empty, seedProject: null));
            Should.Throw<ArgumentException>(() => PlatformAppModel.ComposeRun(builder, plan, "   ", seedProject: null));
            builder.Resources.ShouldBeEmpty();
        }
        finally
        {
            Directory.Delete(workspace, recursive: true);
        }
    }

    [Fact]
    public void RunnerSigningKeyIsBoundIntoProofDigestsAndExcludedFromJsonSerialization()
    {
        using PlatformPartiesProofFixture fixture = new();
        string signingKey = fixture.Key;
        PlatformCompositionOptions withKey = fixture.Options with { RunnerSigningKey = signingKey };
        PlatformPartiesRunProof proof = PlatformPartiesRunProof.Create(withKey, signingKey);

        proof.Matches(withKey).ShouldBeTrue();
        proof.Matches(withKey with { RunnerSigningKey = CompositionSigningKey.Create() }).ShouldBeFalse();
        proof.Matches(withKey with { RunnerSigningKey = string.Empty }).ShouldBeFalse();
        proof.Matches(withKey with { RunnerSigningKey = null }).ShouldBeFalse();
        proof.Matches(withKey with { UseGeneratedRealm = !withKey.UseGeneratedRealm }).ShouldBeFalse();

        // JSON serialization of PlatformCompositionOptions must never contain RunnerSigningKey or its value.
        string serialized = JsonSerializer.Serialize(withKey);
        serialized.ShouldNotContain(signingKey);
        serialized.ShouldNotContain("RunnerSigningKey");

        // PlatformFixturePackageQualification.ConfigurationHash also binds RunnerSigningKey and UseGeneratedRealm.
        string hashNull = PlatformFixturePackageQualification.ConfigurationHash(withKey with { RunnerSigningKey = null });
        string hashEmpty = PlatformFixturePackageQualification.ConfigurationHash(withKey with { RunnerSigningKey = string.Empty });
        string hashKey = PlatformFixturePackageQualification.ConfigurationHash(withKey);
        string hashOther = PlatformFixturePackageQualification.ConfigurationHash(withKey with { RunnerSigningKey = CompositionSigningKey.Create() });
        string hashGeneratedRealm = PlatformFixturePackageQualification.ConfigurationHash(withKey with { UseGeneratedRealm = !withKey.UseGeneratedRealm });

        new[] { hashNull, hashEmpty, hashKey, hashOther, hashGeneratedRealm }.Distinct(StringComparer.Ordinal).Count().ShouldBe(5);
    }

    private static void AssertJwtBearerBindings(IReadOnlyDictionary<string, string> environment, string signingKey)
    {
        environment["Authentication__JwtBearer__SigningKey"].ShouldBe(signingKey);
        environment["Authentication__JwtBearer__Issuer"].ShouldBe(CompositionEnvironment.TokenIssuer);
        environment["Authentication__JwtBearer__Audience"].ShouldBe(CompositionEnvironment.TokenAudience);
        environment["Authentication__JwtBearer__ValidAudiences__0"].ShouldBe(CompositionEnvironment.TokenAudience);
    }

    private static void AssertTenantsBindings(IReadOnlyDictionary<string, string> environment, string signingKey)
    {
        AssertJwtBearerBindings(environment, signingKey);
        environment["EventStore__Authentication__SigningKey"].ShouldBe(signingKey);
        environment["EventStore__Authentication__Issuer"].ShouldBe(CompositionEnvironment.TokenIssuer);
        environment["EventStore__Authentication__Audience"].ShouldBe(CompositionEnvironment.TokenAudience);
        environment["Jwt__SigningKey"].ShouldBe(signingKey);
    }

    private static SourceMapping CreateSourceMappingWithIsolatedEventStore(string workspace, params SourceMappingEntry[] additionalEntries)
    {
        string eventStoreRoot = CreateIsolatedEventStoreRoot(workspace);
        SourceMappingEntry[] entries = Directory.GetDirectories(Path.Combine(Root, "references"), "Hexalith.*")
            .Where(path => Path.GetFileName(path) != "Hexalith.Parties")
            .Select(path =>
            {
                string identity = Path.GetFileName(path);
                return identity == "Hexalith.EventStore"
                    ? new SourceMappingEntry(identity, "source", eventStoreRoot)
                    : new SourceMappingEntry(identity, "source", PlatformTestRepository.ReferenceRoot(Root, identity));
            })
            .Concat(additionalEntries)
            .ToArray();
        return new SourceMapping(WorkspaceMode.Source, Root, "Hexalith.Platform", entries, true);
    }

    private static string CreateIsolatedEventStoreRoot(string workspace)
    {
        string eventStoreRoot = Path.Combine(workspace, "eventstore-owner");
        string manifestPath = Path.Combine(eventStoreRoot, "module", "hexalith.module-manifest.v2.json");
        string projectPath = Path.Combine(eventStoreRoot, PlatformServerBindings.ReferenceProjects["eventstore/gateway"]);
        Directory.CreateDirectory(Path.GetDirectoryName(manifestPath)!);
        Directory.CreateDirectory(Path.GetDirectoryName(projectPath)!);

        string snapshotPath = Path.Combine(Root, "src", "Hexalith.Platform.Composition", "Declarations", "eventstore.json");
        JsonNode document = JsonNode.Parse(File.ReadAllText(snapshotPath))!;
        document["modules"]![0]!.AsObject().Remove("tests");
        File.WriteAllText(manifestPath, document.ToJsonString());
        File.WriteAllText(projectPath, "<Project />");
        return eventStoreRoot;
    }

    private static IDistributedApplicationBuilder CreateBuilder()
    {
        IDistributedApplicationBuilder builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions
        {
            Args = [],
            AssemblyName = typeof(PlatformAppModel).Assembly.GetName().Name,
            ProjectDirectory = Root,
            DisableDashboard = true,
            AllowUnsecuredTransport = true,
        });
        builder.Environment.EnvironmentName = "Development";
        return builder;
    }

    private static string CreateSyntheticJwtBearerManifest(string moduleId, string serverId, string packageId)
    {
        JsonNode root = JsonNode.Parse(File.ReadAllText(Path.Combine(Root, "templates", "domain-module-enrollment", "hexalith.module-manifest.v2.json")))!;
        JsonObject module = root["modules"]![0]!.AsObject();
        module["identity"]!["moduleId"] = moduleId;
        JsonObject server = module["identity"]!["servers"]![0]!.AsObject();
        server["id"] = serverId;
        server["appId"] = moduleId;
        server["resourceId"] = moduleId;
        module["runtime"]!["dapr"] = new JsonArray();
        module["runtime"]!["extensions"] = new JsonArray(
            new JsonObject
            {
                ["packageId"] = packageId,
                ["configurationInputs"] = new JsonArray(
                    new JsonObject { ["key"] = "Authentication:JwtBearer:SigningKey", ["source"] = "secret", ["reference"] = "custom-jwt-signing-key" },
                    new JsonObject { ["key"] = "Authentication:JwtBearer:Issuer", ["source"] = "configuration", ["reference"] = "custom-jwt-issuer" },
                    new JsonObject { ["key"] = "Authentication:JwtBearer:Audience", ["source"] = "configuration", ["reference"] = "custom-jwt-audience" },
                    new JsonObject { ["key"] = "Authentication:JwtBearer:ValidAudiences", ["source"] = "configuration", ["reference"] = "custom-jwt-valid-audiences" }),
            });
        module["integration"]!["topics"] = new JsonArray();
        module["integration"]!["secrets"] = new JsonArray(
            new JsonObject { ["name"] = "custom-jwt-signing-key", ["configurationKey"] = "Authentication:JwtBearer:SigningKey" });
        module["lifecycle"]!["readiness"]![0]!["server"] = serverId;
        return root.ToJsonString();
    }
}
