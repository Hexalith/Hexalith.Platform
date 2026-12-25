extern alias platformseed;

namespace Hexalith.Platform.Composition.Tests;

using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;
using Aspire.Hosting;
using Aspire.Hosting.ApplicationModel;
using CommunityToolkit.Aspire.Hosting.Dapr;
using Hexalith.Builds.Tooling.Manifest;
using Hexalith.Builds.Tooling.Runtime;
using Hexalith.Builds.Tooling.Workspace;
using Hexalith.EventStore.Contracts.Routing;
using Hexalith.EventStore.Server.DomainServices;
using Hexalith.Platform.CatalogArtifacts;
using Microsoft.AspNetCore.Diagnostics;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Shouldly;
using YamlDotNet.RepresentationModel;

[Collection("Platform file entry")]
public sealed class PlatformCompleteEnvironmentTests
{
    private static readonly string Declarations = Path.Combine(PlatformTestRepository.Root, "src",
        "Hexalith.Platform.Composition", "Declarations");

    [Fact]
    public void SelectorDeclaresOnlyTheSevenMvpOwners()
    {
        var validation = PlatformManifestValidator.Validate([Path.Combine(PlatformTestRepository.Root, PlatformDeclarationSet.CompleteManifest)],
            TestContext.Current.CancellationToken);
        validation.IsValid.ShouldBeTrue(string.Join(Environment.NewLine, validation.Diagnostics.Select(diagnostic => diagnostic.Message)));
        PlatformModuleDeclaration selector = validation.Declarations!.ShouldHaveSingleItem();
        var identity = selector.Declaration.GetProperty("identity");
        PlatformDeclarationSet.Id(selector.Declaration).ShouldBe(PlatformDeclarationSet.CompleteModule);
        identity.GetProperty("servers").GetArrayLength().ShouldBe(0);
        identity.GetProperty("dependencies").EnumerateArray().Select(owner => owner.GetString()).ToArray()
            .ShouldBe(["eventstore", "tenants", "parties", "folders", "projects", "mcpcli", "memories"], ignoreOrder: true);
    }

    [Fact]
    public void SelectedReceiversAndTheHistoryReaderReceiveOnlyTheirLocalGrants()
    {
        PlatformModuleDeclaration gateway = ReadManifest(Path.Combine(Declarations, "eventstore.json"));
        PlatformModuleDeclaration tenants = ReadManifest(Path.Combine(Declarations, "tenants.json"));
        PlatformModuleDeclaration folders = ReadManifest(Path.Combine(Declarations, "folders.json"));
        PlatformModuleDeclaration selector = ReadManifest(Path.Combine(PlatformTestRepository.Root, PlatformDeclarationSet.CompleteManifest));
        var conversations = new PlatformModuleDeclaration("conversations.json", JsonDocument.Parse("""
            {
              "identity": {
                "moduleId": "conversations",
                "servers": [{"id":"domain","appId":"conversation","enabled":true}]
              },
              "surfaces": {
                "interfaces": [{"server":"domain","invocationRules":[{"caller":"eventstore"}]}]
              },
              "integration": {
                "identityNeeds": [{
                  "name":"tenant-access-history-reader","audience":"hexalith-eventstore",
                  "roles":[],"claims":["eventstore:permission"],"applicationPrincipal":true
                }]
              }
            }
            """).RootElement.Clone());

        var queryDomains = new Dictionary<string, string[]> { ["conversation"] = ["conversations"] };
        var prepared = PlatformLocalRealm.PrepareDevelopment([gateway, tenants, folders, selector, conversations],
            PlatformLocalRealmTests.RealmUrl.Port, PlatformLocalRealmTests.SyntheticTenant, queryDomains);
        JsonNode realm = JsonNode.Parse(prepared.Import)!;
        var clients = realm["clients"]!.AsArray();
        JsonNode gatewayClient = clients.Single(client => client!["clientId"]!.GetValue<string>() == "eventstore")!;
        var scopes = gatewayClient["optionalClientScopes"]!.AsArray();
        scopes.Any(scope => scope!.GetValue<string>() == "eventstore-audience.conversation").ShouldBeTrue();
        scopes.Any(scope => scope!.GetValue<string>() == "eventstore-audience.tenants").ShouldBeTrue();
        scopes.Any(scope => scope!.GetValue<string>() == "eventstore-audience.works").ShouldBeFalse();
        JsonNode reader = clients.Single(client => client!["clientId"]!.GetValue<string>() == PlatformRealmContract.ConversationsReader)!;
        reader["fullScopeAllowed"]!.GetValue<bool>().ShouldBeFalse();
        reader["optionalClientScopes"]!.AsArray().ShouldBeEmpty();
        var mappers = reader["protocolMappers"]!.AsArray().Select(mapper => mapper!["config"]!).ToArray();
        mappers.Single(mapper => mapper["claim.name"]?.GetValue<string>() == "eventstore:permission")
            ["claim.value"]!.GetValue<string>().ShouldBe("tenants:read");
        mappers.Any(mapper => mapper["claim.name"]?.GetValue<string>() == "eventstore:tenant").ShouldBeFalse();
        realm["attributes"]!["syntheticTenantId"]!.GetValue<string>().ShouldBe(PlatformLocalRealmTests.SyntheticTenant);
        var grants = prepared.WorkloadBindingEnvironment(DateTimeOffset.UtcNow);
        string boundGrants = JsonSerializer.Deserialize<string>('"' + grants["HEXALITH_LOCAL_REALM_BINDINGS_EVENTSTORE"] + '"')!;
        JsonNode queryGrant = JsonNode.Parse(boundGrants)!.AsArray()
            .Single(grant => grant!["allowQueryAuthorityDigest"]!.GetValue<bool>())!;
        queryGrant["audience"]!.GetValue<string>().ShouldBe("conversation");
        queryGrant["bindings"]!["eventstore:bound-domain"]![0]!.GetValue<string>().ShouldBe("conversations");
        queryGrant["bindings"]!["eventstore:bound-tenant"]![0]!.GetValue<string>().ShouldBe(PlatformLocalRealmTests.SyntheticTenant);
        queryGrant["allowUnbound"]!.GetValue<bool>().ShouldBeFalse();

        foreach (var (workload, environment) in new[]
        {
            ("folders", "HEXALITH_LOCAL_REALM_BINDINGS_FOLDERS"),
            ("folders-workers", "HEXALITH_LOCAL_REALM_BINDINGS_FOLDERS_WORKERS"),
        })
        {
            string json = JsonSerializer.Deserialize<string>('"' + grants[environment] + '"')!;
            var sourceGrants = JsonNode.Parse(json)!.AsArray();
            sourceGrants.Count.ShouldBe(2);
            JsonNode source = sourceGrants.Single(grant => !grant!["allowUnbound"]!.GetValue<bool>())!;
            source["clientId"]!.GetValue<string>().ShouldBe(workload);
            source["workload"]!.GetValue<string>().ShouldBe(workload);
            source["audience"]!.GetValue<string>().ShouldBe("eventstore");
            source["operations"]!.AsArray().Select(value => value!.GetValue<string>())
                .ShouldBe(["eventstore:stream-read", "eventstore:stream-scan-native"]);
            source["bindings"]!["eventstore:bound-tenant"]!.AsArray().Select(value => value!.GetValue<string>())
                .ShouldBe([PlatformLocalRealmTests.SyntheticTenant]);
            source["bindings"]!["eventstore:bound-domain"]!.AsArray().Select(value => value!.GetValue<string>())
                .ShouldBe(["folders"]);
            source["allowQueryAuthorityDigest"]!.GetValue<bool>().ShouldBeFalse();
            JsonNode unbound = sourceGrants.Single(grant => grant!["allowUnbound"]!.GetValue<bool>())!;
            unbound["operations"]!.AsArray().Select(value => value!.GetValue<string>())
                .ShouldBe(["eventstore:trusted-effect"]);
            unbound["bindings"]!.AsObject().ShouldBeEmpty();
        }
    }

    [Fact]
    public void FoldersBindingsKeepTheReceiptSharedAndTheProofsAndBrokerRolesDistinct()
    {
        var gateway = ReadManifest(Path.Combine(Declarations, "eventstore.json"));
        var memories = ReadManifest(Path.Combine(Declarations, "memories.json"));
        using var workerDeclaration = JsonDocument.Parse("""
            {
              "identity": {
                "moduleId": "folders",
                "servers": [{"id":"domain","appId":"folders","enabled":true},
                            {"id":"workers","appId":"folders-workers","enabled":true}]
              },
              "runtime": {"dapr":[
                {"role":"worker-inbound-events","capability":"pubsub","recoveryClass":"rebuild-only",
                 "configurationKey":"Folders:Workers:PubSubName","servers":["workers"]},
                {"role":"events","capability":"pubsub","recoveryClass":"rebuild-only",
                 "configurationKey":"Folders:Workers:MemoriesPubSubName","servers":["workers"]}
              ]},
              "surfaces":{"interfaces":[]},
              "integration":{"topics":[]}
            }
            """);
        var folders = new PlatformModuleDeclaration("folders.json", workerDeclaration.RootElement);
        List<PlatformServerBinding> servers =
        [
            Server(gateway, "gateway", "eventstore"),
            Server(memories, "server", "memories"),
            Server(folders, "domain", "folders"),
            Server(folders, "workers", "folders-workers"),
        ];

        PlatformLocalProfile.BindFolders(PlatformTestRepository.Root, servers);
        var gatewayEnvironment = servers[0].Environment;
        var foldersEnvironment = servers[2].Environment;
        var workersEnvironment = servers[3].Environment;
        gatewayEnvironment["Authentication__HumanAuthorityReceipt__SigningKey"]
            .ShouldBe(foldersEnvironment["Authentication__HumanAuthorityReceipt__SigningKey"]);
        foldersEnvironment["APP_API_TOKEN"].ShouldBe(foldersEnvironment["EventStore__AppChannelToken"]);
        workersEnvironment["APP_API_TOKEN"].ShouldBe(workersEnvironment["EventStore__AppChannelToken"]);
        workersEnvironment["APP_API_TOKEN"].ShouldNotBe(foldersEnvironment["APP_API_TOKEN"]);
        gatewayEnvironment["EventStore__Publisher__TopicOverrides__folders"].ShouldBe("folders.events");
        servers[1].Environment["EventStoreIntegration__Routing__SourceToTenantMap__hexalith-folders"].ShouldBe("folders-index");
        foreach (PlatformServerBinding server in servers.Skip(2))
        {
            var publicKeys = new List<string>();
            foreach (string section in new[] { "BoundStreamRead", "NativeSourceScan" })
            {
                string prefix = "Authentication__" + section + "__";
                using RSA proof = RSA.Create();
                proof.ImportPkcs8PrivateKey(Convert.FromBase64String(server.Environment[prefix + "PrivateKey"]), out _);
                string expected = gatewayEnvironment[prefix + "PublicKeys__" + server.AppId];
                Convert.ToBase64String(proof.ExportSubjectPublicKeyInfo()).ShouldBe(expected);
                publicKeys.Add(expected);
            }
            publicKeys.Distinct().Count().ShouldBe(2);
        }

        PlatformDaprBindings dapr = PlatformDaprBindings.Resolve([gateway, folders, memories]);
        dapr.Environment("folders", "workers")["Folders__Workers__PubSubName"].ShouldBe("folders-workers-pubsub");
        dapr.Environment("folders", "workers")["Folders__Workers__MemoriesPubSubName"].ShouldBe("pubsub");
        dapr.Consumes("folders-workers-pubsub", "eventstore").ShouldBeFalse();
        var rendered = dapr.Render(Path.Combine(PlatformTestRepository.Root, "DaprComponents", "reference"),
            16379, 16380, "/run/secrets.json", null);
        rendered["pubsub.workers.yaml"].ShouldContain("folders-workers=tenants.events,folders.events");
        rendered["pubsub.workers.yaml"].ShouldContain("folders-workers=deadletter.folders.events,deadletter.tenants.events");
        rendered["pubsub.workers.yaml"].ShouldContain("127.0.0.1:16379");
        rendered["pubsub.yaml"].ShouldContain("127.0.0.1:16379");
        rendered["pubsub.yaml"].ShouldContain("folders-workers=memories-events");
        dapr.DeclaredCallers("eventstore").ShouldContain("folders-workers");
    }

    [Fact]
    public void UnrecordedPackageImageIdentifiesTheExactWorkloadAndImage()
    {
        var root = PlatformTestRepository.Root;
        var options = new PlatformCompositionOptions
        {
            PlatformRoot = root,
            Mapping = new SourceMapping(WorkspaceMode.Package, root, "Hexalith.Platform", [], false),
        };
        var error = Should.Throw<InvalidDataException>(() => PlatformReleasedImages.RequireIntakeDigest(options,
            "projects", "projects/domain", "registry.hexalith.com/projects", "0.0.0"));
        error.Message.ShouldContain("projects/domain");
        error.Message.ShouldContain("registry.hexalith.com/projects:0.0.0");
        error.Message.ShouldContain(Path.Combine("eng", "module-intake.json"));
    }

    [Fact]
    public void CompletePackageIntakeResolvesVerifiedReleasesAndRefusesMissingOrMismatchedInputs()
    {
        string root = PlatformTestRepository.Root;
        string intakeRelativePath = Path.Combine("eng", "module-intake.json");
        JsonNode provenance = JsonNode.Parse(File.ReadAllText(Path.Combine(Declarations, "provenance.json")))!;
        JsonNode intake = JsonNode.Parse(File.ReadAllText(Path.Combine(root, intakeRelativePath)))!;
        string tenantsVersion = provenance["tenants"]!["version"]!.GetValue<string>();
        string tenantsCommit = provenance["tenants"]!["commit"]!.GetValue<string>();
        string partiesVersion = provenance["parties"]!["version"]!.GetValue<string>();
        string memoriesVersion = provenance["memories"]!["version"]!.GetValue<string>();
        string foldersVersion = provenance["folders"]!["version"]!.GetValue<string>();
        string conversationsVersion = provenance["conversations"]!["version"]!.GetValue<string>();
        string projectsVersion = provenance["projects"]!["version"]!.GetValue<string>();

        PlatformCompositionOptions options = new()
        {
            PlatformRoot = root,
            Mapping = new SourceMapping(WorkspaceMode.Package, root, "Hexalith.Platform", [], false),
        };

        // Verified published executable images recorded in eng/module-intake.json resolve to exact OCI index digests.
        (string Module, string Identity, string Repository, string Version)[] recorded =
        [
            ("tenants", "tenants/domain", "registry.hexalith.com/tenants", tenantsVersion),
            ("tenants", "tenants/api", "registry.hexalith.com/tenants-api", tenantsVersion),
            ("parties", "parties/domain", "registry.hexalith.com/parties", partiesVersion),
            ("memories", "memories/server", "registry.hexalith.com/memories", memoriesVersion),
            ("memories", "memories/domain", "registry.hexalith.com/memories-domain-service", memoriesVersion),
            ("memories", "memories/clock", "registry.hexalith.com/memories-access-telemetry-clock", memoriesVersion),
            ("memories", "memories/telemetry", "registry.hexalith.com/memories-access-telemetry", memoriesVersion),
            ("folders", "folders/domain", "registry.hexalith.com/hexalith-folders-server", foldersVersion),
            ("folders", "folders/workers", "registry.hexalith.com/hexalith-folders-workers", foldersVersion),
            ("conversations", "conversations/domain", "registry.hexalith.com/conversations", conversationsVersion),
            ("conversations", "conversations/api", "registry.hexalith.com/conversations-api", conversationsVersion),
            ("projects", "projects/domain", "registry.hexalith.com/projects", projectsVersion),
        ];
        // Report every stale owner together before the first image lookup can mask the others.
        List<string> unmatchedReleases = [];
        foreach ((string module, string version) in recorded.Select(item => (item.Module, item.Version)).Distinct())
        {
            JsonNode owner = provenance[module]!;
            JsonNode?[] matches = intake["modules"]![module]?["releases"]?.AsArray()
                .Where(candidate => candidate?["version"]?.GetValue<string>() == version).ToArray() ?? [];
            if (matches is not [JsonNode release]
                || release["commit"]?.GetValue<string>() != owner["commit"]!.GetValue<string>()
                || release["classification"]?["declarationSha256"]?.GetValue<string>() != owner["sha256"]!.GetValue<string>())
            {
                unmatchedReleases.Add($"{module} {version}");
            }
        }
        unmatchedReleases.ShouldBeEmpty("Each executable owner needs one intake release matching its version, commit and declaration hash.");

        Dictionary<string, string> observedDigests = new(StringComparer.Ordinal);
        foreach ((string module, string identity, string repository, string version) in recorded)
        {
            string digest = PlatformReleasedImages.RequireIntakeDigest(options, module, identity, repository, version);
            string expectedDigest = ReadIntakeDigest(intake, module, version, repository);
            digest.ShouldBe(expectedDigest);
            observedDigests.Add(identity, digest);
        }
        observedDigests.Where(pair => pair.Key.StartsWith("tenants/", StringComparison.Ordinal))
            .Select(pair => pair.Value).Distinct(StringComparer.Ordinal).Count().ShouldBe(2);
        observedDigests.Where(pair => pair.Key.StartsWith("memories/", StringComparison.Ordinal))
            .Select(pair => pair.Value).Distinct(StringComparer.Ordinal).Count().ShouldBe(4);

        // Missing release commit entry in ReleaseCommits refuses naming the workload, image, and intake manifest.
        Dictionary<string, string> missingCommit = options.ReleaseCommits
            .Where(pair => pair.Key != "tenants/" + tenantsVersion)
            .ToDictionary(StringComparer.Ordinal);
        InvalidDataException missingCommitError = Should.Throw<InvalidDataException>(() => PlatformReleasedImages.RequireIntakeDigest(
            options with { ReleaseCommits = missingCommit }, "tenants", "tenants/domain", "registry.hexalith.com/tenants", tenantsVersion));
        missingCommitError.Message.ShouldContain("tenants/domain");
        missingCommitError.Message.ShouldContain("registry.hexalith.com/tenants:" + tenantsVersion);
        missingCommitError.Message.ShouldContain(intakeRelativePath);

        // Mismatched release commit refuses naming the workload, image, and intake manifest.
        Dictionary<string, string> wrongCommit = new(options.ReleaseCommits, StringComparer.Ordinal)
        {
            ["tenants/" + tenantsVersion] = new string(tenantsCommit[0] == '0' ? '1' : '0', 40),
        };
        InvalidDataException commitError = Should.Throw<InvalidDataException>(() => PlatformReleasedImages.RequireIntakeDigest(
            options with { ReleaseCommits = wrongCommit }, "tenants", "tenants/domain", "registry.hexalith.com/tenants", tenantsVersion));
        commitError.Message.ShouldContain("tenants/domain");
        commitError.Message.ShouldContain("registry.hexalith.com/tenants:" + tenantsVersion);
        commitError.Message.ShouldContain(intakeRelativePath);

        // Mismatched image repository for a recorded release refuses.
        InvalidDataException repoError = Should.Throw<InvalidDataException>(() => PlatformReleasedImages.RequireIntakeDigest(
            options, "tenants", "tenants/domain", "registry.hexalith.com/tenants-foreign", tenantsVersion));
        repoError.Message.ShouldContain("tenants/domain");
        repoError.Message.ShouldContain("registry.hexalith.com/tenants-foreign:" + tenantsVersion);
        repoError.Message.ShouldContain(intakeRelativePath);

        // Unrecorded-owner refusals use an isolated temp PlatformRoot with tested owners stripped so later admissions cannot break them.
        string isolatedRoot = Directory.CreateTempSubdirectory("platform-intake-stripped-").FullName;
        try
        {
            Directory.CreateDirectory(Path.Combine(isolatedRoot, "eng"));
            JsonObject strippedIntake = JsonNode.Parse(File.ReadAllText(Path.Combine(root, intakeRelativePath)))!.AsObject();
            JsonObject modules = strippedIntake["modules"]!.AsObject();
            foreach (string omitted in new[] { "folders", "conversations", "projects", "parties" })
                modules.Remove(omitted);
            // A domain-only release cannot supply the API image, even at the correct release commit.
            JsonArray tenantImages = modules["tenants"]!["releases"]!.AsArray()
                .Single(release => release!["version"]!.GetValue<string>() == tenantsVersion)!["images"]!.AsArray();
            tenantImages.Remove(tenantImages.Single(image => image!["name"]!.GetValue<string>() == "registry.hexalith.com/tenants-api"));
            File.WriteAllText(Path.Combine(isolatedRoot, intakeRelativePath), strippedIntake.ToJsonString());

            PlatformCompositionOptions isolatedOptions = options with { PlatformRoot = isolatedRoot };
            PlatformReleasedImages.RequireIntakeDigest(isolatedOptions, "tenants", "tenants/domain", "registry.hexalith.com/tenants", tenantsVersion)
                .ShouldBe(observedDigests["tenants/domain"]);
            InvalidDataException missingApi = Should.Throw<InvalidDataException>(() => PlatformReleasedImages.RequireIntakeDigest(
                isolatedOptions, "tenants", "tenants/api", "registry.hexalith.com/tenants-api", tenantsVersion));
            missingApi.Message.ShouldContain("tenants/api");
            missingApi.Message.ShouldContain("registry.hexalith.com/tenants-api:" + tenantsVersion);
            missingApi.Message.ShouldContain(intakeRelativePath);

            foreach ((string module, string identity, string repository, string version) in new (string, string, string, string)[]
            {
                ("parties", "parties/domain", "registry.hexalith.com/parties", partiesVersion),
                ("folders", "folders/domain", "registry.hexalith.com/hexalith-folders-server", foldersVersion),
                ("folders", "folders/workers", "registry.hexalith.com/hexalith-folders-workers", foldersVersion),
                ("conversations", "conversations/domain", "registry.hexalith.com/conversations", conversationsVersion),
                ("conversations", "conversations/api", "registry.hexalith.com/conversations-api", conversationsVersion),
                ("projects", "projects/domain", "registry.hexalith.com/projects", projectsVersion),
            })
            {
                InvalidDataException missingOwnerError = Should.Throw<InvalidDataException>(() => PlatformReleasedImages.RequireIntakeDigest(
                    isolatedOptions, module, identity, repository, version));
                missingOwnerError.Message.ShouldContain(identity);
                missingOwnerError.Message.ShouldContain(repository + ":" + version);
                missingOwnerError.Message.ShouldContain(intakeRelativePath);
            }
        }
        finally
        {
            Directory.Delete(isolatedRoot, recursive: true);
        }
    }

    [Fact]
    public void CompletePackagePreflightRefusesUnboundImageUnrecordedIntakeAndMismatchedRegistryDigest()
    {
        string sourceRoot = PlatformTestRepository.Root;
        string intakeRelativePath = Path.Combine("eng", "module-intake.json");
        string workspace = Directory.CreateTempSubdirectory("platform-complete-pkg-preflight-").FullName;
        try
        {
            string isolatedRoot = Path.Combine(workspace, "platform");
            string declarationsDirectory = Path.Combine(isolatedRoot, "src", "Hexalith.Platform.Composition", "Declarations");
            Directory.CreateDirectory(declarationsDirectory);
            foreach (string file in Directory.GetFiles(Declarations, "*.json"))
                File.Copy(file, Path.Combine(declarationsDirectory, Path.GetFileName(file)));
            PlatformOwnerFixture.CopySyntheticTenantExecutable(Declarations, isolatedRoot, declarationsDirectory);
            string completeManifest = Path.Combine(isolatedRoot, PlatformDeclarationSet.CompleteManifest);
            Directory.CreateDirectory(Path.GetDirectoryName(completeManifest)!);
            File.Copy(Path.Combine(sourceRoot, PlatformDeclarationSet.CompleteManifest), completeManifest);
            Directory.CreateDirectory(Path.Combine(isolatedRoot, "eng"));
            JsonObject intake = JsonNode.Parse(File.ReadAllText(Path.Combine(sourceRoot, intakeRelativePath)))!.AsObject();
            JsonObject strippedIntake = (JsonObject)intake.DeepClone();
            strippedIntake["modules"]!.AsObject().Remove("folders");
            strippedIntake["modules"]!.AsObject().Remove("conversations");
            strippedIntake["modules"]!.AsObject().Remove("projects");
            string intakePath = Path.Combine(isolatedRoot, intakeRelativePath);
            File.WriteAllText(intakePath, strippedIntake.ToJsonString());

            string seed = Path.Combine(workspace, "seed.csproj");
            File.WriteAllText(seed, "<Project />");
            string composedHost = Path.Combine(isolatedRoot, PlatformEventStoreExtensionBindings.HostProject);
            Directory.CreateDirectory(Path.GetDirectoryName(composedHost)!);
            File.WriteAllText(composedHost, "<Project />");
            JsonNode provenance = JsonNode.Parse(File.ReadAllText(Path.Combine(declarationsDirectory, "provenance.json")))!;
            string tenantsVersion = provenance["tenants"]!["version"]!.GetValue<string>();
            string foldersVersion = provenance["folders"]!["version"]!.GetValue<string>();
            string conversationsVersion = provenance["conversations"]!["version"]!.GetValue<string>();
            string projectsVersion = provenance["projects"]!["version"]!.GetValue<string>();
            SourceMapping mapping = new(WorkspaceMode.Package, isolatedRoot, "Hexalith.Platform", [], false);
            Dictionary<string, string> versions = new(StringComparer.Ordinal)
            {
                ["Hexalith.Tenants.Server"] = tenantsVersion,
                ["Hexalith.Folders.Contracts"] = foldersVersion,
                ["Hexalith.Folders.EventStoreExtensions"] = foldersVersion,
                ["Hexalith.Conversations.Contracts"] = conversationsVersion,
                ["Hexalith.Conversations.EventStoreExtensions"] = conversationsVersion,
                ["Hexalith.Projects.Contracts"] = projectsVersion,
                ["Hexalith.Projects.EventStoreExtensions"] = projectsVersion,
            };
            Dictionary<string, IReadOnlyDictionary<string, string>> views = new(StringComparer.Ordinal)
            {
                ["Hexalith.Platform.EventStoreHost"] = versions,
                [CompositionDeclarationOptions.PlatformCompositionProjectName] = versions,
            };
            string snapshotDirectory = Path.Combine(workspace, "source-mapping");
            Directory.CreateDirectory(snapshotDirectory);
            var snapshot = new CatalogVersionSnapshot(
                mapping.ContentHash,
                "test-pin",
                "test-catalog",
                new Dictionary<string, string>(),
                versions,
                views,
                CatalogVersionSnapshot.ComputeHash(mapping.ContentHash, "test-pin", "test-catalog", new Dictionary<string, string>(), versions, views));
            File.WriteAllText(Path.Combine(snapshotDirectory, "catalog-versions.json"), JsonSerializer.Serialize(snapshot));

            CompositionRunPlan plan = CompositionRunPlanFactory.Create(
                CompositionRunPlanFactory.NewRunId(),
                workspace,
                workspace,
                CompositionPortAllocator.Allocate(1),
                [],
                [],
                mapping,
                [completeManifest],
                PlatformDeclarationSet.CompleteModule);
            PlatformCompositionOptions options = new()
            {
                PlatformRoot = isolatedRoot,
                Mapping = mapping,
                EventStoreSeedProject = seed,
                ComponentsDirectory = Path.Combine(sourceRoot, "DaprComponents", "reference"),
                RunPlan = plan,
                CompleteRunner = true,
            };

            PlatformModuleDeclaration gateway = ReadManifest(Path.Combine(declarationsDirectory, "eventstore.json"));
            PlatformModuleDeclaration tenants = ReadManifest(Path.Combine(declarationsDirectory, "tenants.json"));

            // Explicitly omitting an owner image binding refuses naming the workload and repository without depending on mutable ReferenceImages.
            Dictionary<string, string> imagesWithoutTenants = PlatformServerBindings.ReferenceImages
                .Where(pair => pair.Key != "tenants/domain")
                .ToDictionary(StringComparer.Ordinal);
            InvalidDataException unboundTenants = Should.Throw<InvalidDataException>(() =>
                PlatformServerBindings.Resolve(options with { Images = imagesWithoutTenants }, [gateway, tenants]));
            unboundTenants.Message.ShouldContain("tenants/domain");
            unboundTenants.Message.ShouldContain("Hexalith.Tenants");

            // Folders (in ReferenceImages and _completeOwnerImages) and Conversations (resolved via _completeOwnerImages) fail closed when missing from intake.
            PlatformModuleDeclaration folders = ReadManifest(Path.Combine(declarationsDirectory, "folders.json"));
            InvalidDataException unrecordedFolders = Should.Throw<InvalidDataException>(() =>
                PlatformServerBindings.Resolve(options, [gateway, folders]));
            unrecordedFolders.Message.ShouldContain("folders/domain");
            unrecordedFolders.Message.ShouldContain("registry.hexalith.com/hexalith-folders-server:" + foldersVersion);
            unrecordedFolders.Message.ShouldContain(intakeRelativePath);

            PlatformModuleDeclaration conversations = ReadManifest(Path.Combine(declarationsDirectory, "conversations.json"));
            InvalidDataException unrecordedConversations = Should.Throw<InvalidDataException>(() =>
                PlatformServerBindings.Resolve(options, [gateway, conversations]));
            unrecordedConversations.Message.ShouldContain("conversations/domain");
            unrecordedConversations.Message.ShouldContain("registry.hexalith.com/conversations:" + conversationsVersion);
            unrecordedConversations.Message.ShouldContain(intakeRelativePath);

            const string projectsRepository = "registry.hexalith.com/projects";
            string projectsImage = projectsRepository + ":" + projectsVersion;
            PlatformModuleDeclaration projects = ReadManifest(Path.Combine(declarationsDirectory, "projects.json"));
            InvalidDataException unrecordedProjects = Should.Throw<InvalidDataException>(() =>
                PlatformServerBindings.Resolve(options, [gateway, projects]));
            unrecordedProjects.Message.ShouldContain("projects/domain");
            unrecordedProjects.Message.ShouldContain(projectsImage);
            unrecordedProjects.Message.ShouldContain(intakeRelativePath);

            File.WriteAllText(intakePath, intake.ToJsonString());
            InvalidDataException nonCompleteProjects = Should.Throw<InvalidDataException>(() =>
                PlatformServerBindings.Resolve(options with { CompleteRunner = false }, [gateway, projects]));
            nonCompleteProjects.Message.ShouldContain("projects/domain");
            nonCompleteProjects.Message.ShouldContain("released image is unavailable");

            PlatformServerBinding projectsDomain = PlatformServerBindings.Resolve(options, [gateway, projects])
                .Single(server => server.ResourceId == "projects");
            projectsDomain.Image.ShouldBe(projectsImage);
            projectsDomain.ProjectPath.ShouldBeNull();
            string expectedProjectsDigest = ReadIntakeDigest(intake, "projects", projectsVersion, projectsRepository);
            projectsDomain.ReleasedImageIndexDigest.ShouldBe(expectedProjectsDigest);

            Dictionary<string, string> crossedRelease = new(options.ReleaseCommits, StringComparer.Ordinal)
            {
                ["projects/" + projectsVersion] = options.ReleaseCommits["folders/" + foldersVersion],
            };
            InvalidDataException crossedProjects = Should.Throw<InvalidDataException>(() =>
                PlatformServerBindings.Resolve(options with { ReleaseCommits = crossedRelease }, [gateway, projects]));
            crossedProjects.Message.ShouldContain("projects/domain");
            crossedProjects.Message.ShouldContain(projectsImage);
            crossedProjects.Message.ShouldContain(intakeRelativePath);

            Dictionary<string, string> crossedImage = new(PlatformServerBindings.ReferenceImages, StringComparer.Ordinal)
            {
                ["projects/domain"] = "registry.hexalith.com/hexalith-folders-server",
            };
            InvalidDataException wrongProjectsRepository = Should.Throw<InvalidDataException>(() =>
                PlatformServerBindings.Resolve(options with { Images = crossedImage }, [gateway, projects]));
            wrongProjectsRepository.Message.ShouldContain("projects/domain");
            wrongProjectsRepository.Message.ShouldContain(crossedImage["projects/domain"] + ":" + projectsVersion);
            wrongProjectsRepository.Message.ShouldContain(intakeRelativePath);

            // Tenants resolves exact verified intake digests for both tenants and tenants-api, and registry resolution refuses a mismatched index digest before launch.
            IReadOnlyList<PlatformServerBinding> resolvedTenants = PlatformServerBindings.Resolve(options, [gateway, tenants]);
            PlatformServerBinding tenantsDomain = resolvedTenants.Single(server => server.ResourceId == "tenants");
            PlatformServerBinding tenantsApi = resolvedTenants.Single(server => server.ResourceId == "tenants-api");
            string expectedTenantsDigest = ReadIntakeDigest(strippedIntake, "tenants", tenantsVersion, "registry.hexalith.com/tenants");
            string expectedTenantsApiDigest = ReadIntakeDigest(strippedIntake, "tenants", tenantsVersion, "registry.hexalith.com/tenants-api");
            tenantsDomain.ReleasedImageIndexDigest.ShouldBe(expectedTenantsDigest);
            tenantsApi.ReleasedImageIndexDigest.ShouldBe(expectedTenantsApiDigest);
            tenantsDomain.ReleasedImageIndexDigest.ShouldNotBe(tenantsApi.ReleasedImageIndexDigest);

            string wrongIndexDigest = "sha256:" + new string(expectedProjectsDigest[7] == '0' ? '1' : '0', 64);
            List<string[]> probeCalls = [];
            PlatformCompositionOptions mismatchedProbeOptions = options with
            {
                ImageProbeRunner = (start, _, _) =>
                {
                    probeCalls.Add(start.ArgumentList.ToArray());
                    return Task.FromResult(new CompositionProcessResult(
                        true,
                        0,
                        JsonSerializer.Serialize(new
                        {
                            mediaType = "application/vnd.oci.image.index.v1+json",
                            digest = wrongIndexDigest,
                            manifests = new[]
                            {
                                new
                                {
                                    digest = "sha256:" + new string('a', 64),
                                    platform = new { os = "linux", architecture = "amd64" },
                                },
                            },
                        }),
                        false));
                },
            };
            InvalidDataException digestMismatch = Should.Throw<InvalidDataException>(() =>
                PlatformReleasedImages.Resolve(mismatchedProbeOptions, projectsDomain));
            digestMismatch.Message.ShouldContain("projects");
            digestMismatch.Message.ShouldContain(projectsImage);
            probeCalls.Count.ShouldBe(1);
            probeCalls[0].ShouldBe(["buildx", "imagetools", "inspect", projectsImage, "--format", "{{json .Manifest}}"]);
        }
        finally
        {
            Directory.Delete(workspace, recursive: true);
        }
    }

    [Fact]
    public void CompletePackageQualificationRefusesTamperedClosureAndMissingOrMismatchedLockEntries()
    {
        string sourceRoot = PlatformTestRepository.Root;
        string workspace = Directory.CreateTempSubdirectory("platform-complete-pkg-qual-").FullName;
        try
        {
            string fakeRoot = Path.Combine(workspace, "platform");
            string declarationsDirectory = Path.Combine(fakeRoot, "src", "Hexalith.Platform.Composition", "Declarations");
            Directory.CreateDirectory(declarationsDirectory);
            foreach (string file in Directory.GetFiles(Declarations, "*.json"))
                File.Copy(file, Path.Combine(declarationsDirectory, Path.GetFileName(file)));
            PlatformOwnerFixture.CopySyntheticTenantExecutable(Declarations, fakeRoot, declarationsDirectory);
            string manifestPath = Path.Combine(fakeRoot, PlatformDeclarationSet.CompleteManifest);
            Directory.CreateDirectory(Path.GetDirectoryName(manifestPath)!);
            File.Copy(Path.Combine(sourceRoot, PlatformDeclarationSet.CompleteManifest), manifestPath);
            Directory.CreateDirectory(Path.Combine(fakeRoot, "eng"));
            string lockPath = Path.Combine(fakeRoot, "eng", "owner-packages.lock.json");
            byte[] originalLock = File.ReadAllBytes(Path.Combine(sourceRoot, "eng", "owner-packages.lock.json"));
            File.WriteAllBytes(lockPath, originalLock);

            // Prefer the repo's direct pinned Builds catalog over a potentially drifted sibling checkout.
            string directCatalog = Path.Combine(sourceRoot, "references", "Hexalith.Builds", "Props", "Directory.Packages.props");
            string catalogSource = File.Exists(directCatalog)
                ? directCatalog
                : Path.Combine(PlatformTestRepository.ReferenceRoot(sourceRoot, "Hexalith.Builds"), "Props", "Directory.Packages.props");
            byte[] catalogBytes = File.ReadAllBytes(catalogSource);
            string catalogDirectory = Path.Combine(fakeRoot, "references", "Hexalith.Builds", "Props");
            Directory.CreateDirectory(catalogDirectory);
            File.WriteAllBytes(Path.Combine(catalogDirectory, "Directory.Packages.props"), catalogBytes);

            string toolVersionRange = JsonNode.Parse(File.ReadAllText(Path.Combine(sourceRoot, "hexalith-platform.json")))!["toolVersionRange"]!.GetValue<string>();
            JsonNode provenance = JsonNode.Parse(File.ReadAllText(Path.Combine(declarationsDirectory, "provenance.json")))!;
            string commit = new('a', 40);
            string catalogCommit = new('b', 40);
            SourceMapping mapping = new(WorkspaceMode.Package, fakeRoot, "Hexalith.Platform", [], true)
            {
                PlatformIdentity = new PlatformIdentity(commit, commit, commit, fakeRoot, "synthetic-complete-package", catalogCommit, toolVersionRange, "identity.json", true),
            };
            IReadOnlyList<PlatformModuleDeclaration> declarations =
            [
                ReadManifest(manifestPath),
                .. new[] { "conversations", "eventstore", "folders", "mcpcli", "memories", "parties", "projects", "tenants" }
                    .Select(owner => ReadManifest(Path.Combine(declarationsDirectory, owner + ".json"))),
            ];
            string runWorkspace = Path.Combine(workspace, "run");
            Directory.CreateDirectory(runWorkspace);
            WriteVerifiedCatalogSnapshot(runWorkspace, mapping, catalogCommit, catalogBytes, provenance);

            IReadOnlyList<string> declarationPaths = [manifestPath];
            string compositionIdentity = ComputeCompositionIdentity(declarations);
            CompositionRunPlan plan = CompositionRunPlanFactory.Create(
                CompositionRunPlanFactory.NewRunId(),
                runWorkspace,
                runWorkspace,
                CompositionPortAllocator.Allocate(1),
                [],
                [],
                mapping,
                declarationPaths,
                PlatformDeclarationSet.CompleteModule) with
            {
                ExecutingTool = new Hexalith.Builds.Tooling.TestEnvironment.ExecutingToolIdentity("6.12.2", "sha256:" + new string('c', 64), "synthetic-tool"),
                CompositionContentIdentity = compositionIdentity,
            };
            PlatformCompositionOptions options = new()
            {
                PlatformRoot = fakeRoot,
                Mapping = mapping,
                ActiveModule = PlatformDeclarationSet.CompleteModule,
                DeclarationPaths = declarationPaths,
                RunPlan = plan,
                CompleteRunner = true,
            };

            // Non-Development run refuses before consulting the lock.
            Should.Throw<InvalidDataException>(() => PlatformPackageCatalogQualification.RequireCompletePackages(options, declarations, developmentRun: false))
                .Message.ShouldContain("complete Platform package environment");

            // CompleteRunner: false refuses before consulting the lock.
            Should.Throw<InvalidDataException>(() => PlatformPackageCatalogQualification.RequireCompletePackages(
                options with { CompleteRunner = false }, declarations, developmentRun: true))
                .Message.ShouldContain("complete Platform package environment");

            // Tampered declaration closure refuses before consulting the lock.
            Should.Throw<InvalidDataException>(() => PlatformPackageCatalogQualification.RequireCompletePackages(
                options with { RunPlan = plan with { CompositionContentIdentity = "sha256:" + new string('0', 64) } },
                declarations,
                developmentRun: true))
                .Message.ShouldContain("complete Platform package environment");

            // Complete package qualification requires Linux x64; on other hosts assert refusal and return cleanly.
            if (!OperatingSystem.IsLinux() || RuntimeInformation.ProcessArchitecture != Architecture.X64)
            {
                Should.Throw<InvalidDataException>(() => PlatformPackageCatalogQualification.RequireCompletePackages(options, declarations, developmentRun: true))
                    .Message.ShouldContain("complete Platform package environment");
                return;
            }

            // Positive baseline admission and tampered contentHash (VerifyPackageBytes) when loaded owner bodies match the lock.
            if (LoadedOwnerBodiesMatchLock(lockPath))
            {
                OwnerPackageLock admitted = PlatformPackageCatalogQualification.RequireCompletePackages(options, declarations, developmentRun: true);
                admitted.Path.ShouldBe(lockPath);

                JsonNode tamperedHash = JsonNode.Parse(originalLock)!;
                tamperedHash["packages"]!.AsArray()
                    .Single(entry => entry!["id"]!.GetValue<string>() == "Hexalith.Tenants.Contracts")!["contentHash"] = Convert.ToBase64String(new byte[64]);
                File.WriteAllText(lockPath, tamperedHash.ToJsonString());
                Should.Throw<InvalidDataException>(() => PlatformPackageCatalogQualification.RequireCompletePackages(options, declarations, developmentRun: true))
                    .Message.ShouldContain("Hexalith.Tenants.Contracts");
            }

            // Missing Hexalith.Projects.EventStoreExtensions entry in eng/owner-packages.lock.json refuses naming the package.
            JsonNode missingProjectsExt = JsonNode.Parse(originalLock)!;
            JsonArray packages = missingProjectsExt["packages"]!.AsArray();
            JsonNode projectsExtNode = packages.Single(entry => entry!["id"]!.GetValue<string>() == "Hexalith.Projects.EventStoreExtensions")!;
            packages.Remove(projectsExtNode);
            File.WriteAllText(lockPath, missingProjectsExt.ToJsonString());
            Should.Throw<InvalidDataException>(() => PlatformPackageCatalogQualification.RequireCompletePackages(options, declarations, developmentRun: true))
                .Message.ShouldContain("Hexalith.Projects.EventStoreExtensions");

            // Mismatched Hexalith.McpCli.Abstractions version in eng/owner-packages.lock.json refuses naming the package.
            JsonNode mismatchedMcp = JsonNode.Parse(originalLock)!;
            mismatchedMcp["packages"]!.AsArray()
                .Single(entry => entry!["id"]!.GetValue<string>() == "Hexalith.McpCli.Abstractions")!["version"] = "0.0.1";
            File.WriteAllText(lockPath, mismatchedMcp.ToJsonString());
            Should.Throw<InvalidDataException>(() => PlatformPackageCatalogQualification.RequireCompletePackages(options, declarations, developmentRun: true))
                .Message.ShouldContain("Hexalith.McpCli.Abstractions");

            // Mismatched Folders extension sibling while Hexalith.Folders.Contracts matches refuses naming the mismatched sibling.
            JsonNode mismatchedFoldersSibling = JsonNode.Parse(originalLock)!;
            mismatchedFoldersSibling["packages"]!.AsArray()
                .Single(entry => entry!["id"]!.GetValue<string>() == "Hexalith.Folders.EventStoreExtensions")!["version"] = "0.0.1";
            File.WriteAllText(lockPath, mismatchedFoldersSibling.ToJsonString());
            Should.Throw<InvalidDataException>(() => PlatformPackageCatalogQualification.RequireCompletePackages(options, declarations, developmentRun: true))
                .Message.ShouldContain("Hexalith.Folders.EventStoreExtensions");

            // Mismatched Tenants family sibling (not in LoadedPackages) exercises RequireFamily directly.
            JsonNode mismatchedTenantsFamily = JsonNode.Parse(originalLock)!;
            mismatchedTenantsFamily["packages"]!.AsArray()
                .Single(entry => entry!["id"]!.GetValue<string>() == "Hexalith.Tenants.Client")!["version"] = "0.0.1";
            File.WriteAllText(lockPath, mismatchedTenantsFamily.ToJsonString());
            Should.Throw<InvalidDataException>(() => PlatformPackageCatalogQualification.RequireCompletePackages(options, declarations, developmentRun: true))
                .Message.ShouldContain("Hexalith.Tenants.Client");

            // PlatformAppModel.Compose refuses tampered closure and tampered lock before adding resources or probing images.
            string seed = Path.Combine(workspace, "seed.csproj");
            File.WriteAllText(seed, "<Project />");
            string composedHost = Path.Combine(fakeRoot, PlatformEventStoreExtensionBindings.HostProject);
            Directory.CreateDirectory(Path.GetDirectoryName(composedHost)!);
            File.WriteAllText(composedHost, "<Project />");
            string syntheticIntakePath = Path.Combine(fakeRoot, "eng", "module-intake.json");
            WriteCompleteSyntheticIntake(Path.Combine(sourceRoot, "eng", "module-intake.json"), syntheticIntakePath, provenance);

            // Disable projects' unbound server in this temp copy so Compose reaches RequireCompletePackages without depending on Projects image publication.
            string projectsDeclPath = Path.Combine(declarationsDirectory, "projects.json");
            JsonObject projectsDoc = JsonNode.Parse(File.ReadAllText(projectsDeclPath))!.AsObject();
            foreach (JsonNode? server in projectsDoc["modules"]![0]!["identity"]!["servers"]!.AsArray())
            {
                server!["enabled"] = false;
                server!["required"] = false;
            }
            if (projectsDoc["modules"]![0]!["surfaces"] is JsonObject projectsSurfaces)
            {
                projectsSurfaces["interfaces"] = new JsonArray();
            }
            File.WriteAllText(projectsDeclPath, projectsDoc.ToJsonString());
            string projectsSnapshotHash = Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(projectsDeclPath)));
            JsonObject provenanceDoc = JsonNode.Parse(File.ReadAllText(Path.Combine(declarationsDirectory, "provenance.json")))!.AsObject();
            provenanceDoc["projects"]!["sha256"] = projectsSnapshotHash;
            File.WriteAllText(Path.Combine(declarationsDirectory, "provenance.json"), provenanceDoc.ToJsonString());

            Dictionary<string, string> composeSnapshotHashes = new(options.ReleaseSnapshotHashes, StringComparer.Ordinal)
            {
                ["projects/" + provenance["projects"]!["version"]!.GetValue<string>()] = projectsSnapshotHash,
            };
            string tenantsTaskExecutable = Path.GetFullPath(Path.Combine(declarationsDirectory, "module", "tasks", "create-synthetic-tenant.py"));
            CompositionStartupTask tenantsTask = new("tenants", "create-synthetic-tenant", tenantsTaskExecutable, [])
            {
                Scope = CompositionStartupTasks.EnvironmentCreationScope,
                InvocationPath = CompositionStartupTasks.InvocationPathFor(runWorkspace, "tenants", "create-synthetic-tenant"),
            };
            int probes = 0;
            PlatformCompositionOptions composeBaseOptions = options with
            {
                EventStoreSeedProject = seed,
                ComponentsDirectory = Path.Combine(sourceRoot, "DaprComponents", "reference"),
                ReleaseSnapshotHashes = composeSnapshotHashes,
                UseGeneratedRealm = true,
                ImageProbeRunner = (_, _, _) =>
                {
                    probes++;
                    throw new InvalidOperationException("No image probe is permitted before complete package qualification.");
                },
            };
            IReadOnlyList<PlatformModuleDeclaration> loadedComposeDeclarations = PlatformDeclarationSet.Load(composeBaseOptions);
            CompositionRunPlan composePlan = plan with
            {
                StartupTasks = [tenantsTask],
                CompositionContentIdentity = ComputeCompositionIdentity(loadedComposeDeclarations),
            };
            PlatformCompositionOptions composeOptions = composeBaseOptions with { RunPlan = composePlan };

            File.WriteAllBytes(lockPath, originalLock);
            IDistributedApplicationBuilder tamperedClosureBuilder = CreateFileEntryBuilder(fakeRoot);
            Should.Throw<InvalidDataException>(() => PlatformAppModel.Compose(
                tamperedClosureBuilder,
                composeOptions with { RunPlan = composePlan with { CompositionContentIdentity = "sha256:" + new string('0', 64) } }))
                .Message.ShouldContain("complete Platform package environment");
            tamperedClosureBuilder.Resources.ShouldBeEmpty();
            probes.ShouldBe(0);

            File.WriteAllText(lockPath, missingProjectsExt.ToJsonString());
            IDistributedApplicationBuilder tamperedLockBuilder = CreateFileEntryBuilder(fakeRoot);
            Should.Throw<InvalidDataException>(() => PlatformAppModel.Compose(tamperedLockBuilder, composeOptions))
                .Message.ShouldContain("Hexalith.Projects.EventStoreExtensions");
            tamperedLockBuilder.Resources.ShouldBeEmpty();
            probes.ShouldBe(0);
        }
        finally
        {
            Directory.Delete(workspace, recursive: true);
        }
    }

    private static string ReadIntakeDigest(JsonNode intake, string module, string version, string repository) =>
        intake["modules"]![module]!["releases"]!.AsArray()
            .Single(release => release!["version"]!.GetValue<string>() == version)!["images"]!.AsArray()
            .Single(image => image!["name"]!.GetValue<string>() == repository)!["digest"]!.GetValue<string>();

    private static string ComputeCompositionIdentity(IReadOnlyList<PlatformModuleDeclaration> declarations)
    {
        PlatformModuleDeclaration[] ordered = declarations
            .OrderBy(module => PlatformDeclarationSet.Id(module.Declaration), StringComparer.Ordinal)
            .ToArray();
        return "sha256:" + Convert.ToHexStringLower(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(new
        {
            modules = ordered.Select(declaration => new
            {
                declaration.Declaration,
                SourceHash = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(declaration.Source))),
            }),
            Mode = (string?)null,
            DaprRuntimeVersion = (string?)null,
            retention = false,
        })));
    }

    private static void WriteVerifiedCatalogSnapshot(string runWorkspace, SourceMapping mapping, string catalogCommit, byte[] catalogBytes, JsonNode provenance)
    {
        string snapshotDirectory = Path.Combine(runWorkspace, "source-mapping");
        string pinnedCatalog = Path.Combine(snapshotDirectory, "pinned-tree", "Props", "Directory.Packages.props");
        Directory.CreateDirectory(Path.GetDirectoryName(pinnedCatalog)!);
        File.WriteAllBytes(pinnedCatalog, catalogBytes);
        string catalogFileHash = Convert.ToHexStringLower(SHA256.HashData(catalogBytes));
        Dictionary<string, string> pinnedFiles = new(StringComparer.Ordinal)
        {
            ["Props/Directory.Packages.props"] = catalogFileHash,
        };
        Dictionary<string, string> versions = new(StringComparer.Ordinal)
        {
            ["Hexalith.EventStore.Aspire"] = provenance["eventstore"]!["version"]!.GetValue<string>(),
            ["Hexalith.Tenants.Server"] = provenance["tenants"]!["version"]!.GetValue<string>(),
            ["Hexalith.Memories.Aspire"] = provenance["memories"]!["version"]!.GetValue<string>(),
            ["Hexalith.Parties.Contracts"] = provenance["parties"]!["version"]!.GetValue<string>(),
            ["Hexalith.Folders.Contracts"] = provenance["folders"]!["version"]!.GetValue<string>(),
            ["Hexalith.Folders.EventStoreExtensions"] = provenance["folders"]!["version"]!.GetValue<string>(),
            ["Hexalith.Projects.Contracts"] = provenance["projects"]!["version"]!.GetValue<string>(),
            ["Hexalith.Projects.EventStoreExtensions"] = provenance["projects"]!["version"]!.GetValue<string>(),
            ["Hexalith.Conversations.Contracts"] = provenance["conversations"]!["version"]!.GetValue<string>(),
            ["Hexalith.Conversations.EventStoreExtensions"] = provenance["conversations"]!["version"]!.GetValue<string>(),
            ["Hexalith.McpCli.Abstractions"] = provenance["mcpcli"]!["version"]!.GetValue<string>(),
        };
        Dictionary<string, IReadOnlyDictionary<string, string>> views = new(StringComparer.Ordinal)
        {
            [CompositionDeclarationOptions.PlatformCompositionProjectName] = versions,
            ["Hexalith.Platform.EventStoreHost"] = versions,
        };
        CatalogVersionSnapshot snapshot = new(
            mapping.ContentHash,
            catalogCommit,
            catalogFileHash,
            pinnedFiles,
            versions,
            views,
            CatalogVersionSnapshot.ComputeHash(mapping.ContentHash, catalogCommit, catalogFileHash, pinnedFiles, versions, views));
        File.WriteAllText(Path.Combine(snapshotDirectory, "catalog-versions.json"), JsonSerializer.Serialize(snapshot));
    }

    private static bool LoadedOwnerBodiesMatchLock(string lockPath)
    {
        try
        {
            OwnerPackageLock owners = OwnerPackageLock.Load(lockPath);
            IReadOnlyList<string> folders = OwnerPackageLock.PackageFolders(typeof(PlatformPackageCatalogQualification).Assembly);
            _ = owners.VerifyLoaded([.. PlatformPackageCatalogQualification.LoadedPackages("eventstore"), "Hexalith.Tenants.Contracts", "Hexalith.Tenants.Server"], folders);
            return true;
        }
        catch (InvalidDataException)
        {
            return false;
        }
    }

    private static void WriteCompleteSyntheticIntake(string sourceIntakePath, string destinationPath, JsonNode provenance)
    {
        JsonObject doc = JsonNode.Parse(File.ReadAllText(sourceIntakePath))!.AsObject();
        JsonObject modules = doc["modules"]!.AsObject();
        void EnsureModule(string module, string repository, (string Name, char Fill)[] images)
        {
            if (modules[module] is not null) return;
            modules[module] = new JsonObject
            {
                ["repository"] = repository,
                ["releases"] = new JsonArray(new JsonObject
                {
                    ["version"] = provenance[module]!["version"]!.GetValue<string>(),
                    ["commit"] = provenance[module]!["commit"]!.GetValue<string>(),
                    ["images"] = new JsonArray(images.Select(item => (JsonNode)new JsonObject
                    {
                        ["name"] = item.Name,
                        ["digest"] = "sha256:" + new string(item.Fill, 64),
                    }).ToArray()),
                }),
            };
        }

        EnsureModule("folders", "Hexalith/Hexalith.Folders", [("registry.hexalith.com/hexalith-folders-server", '1'), ("registry.hexalith.com/hexalith-folders-workers", '2')]);
        EnsureModule("conversations", "Hexalith/Hexalith.Conversations", [("registry.hexalith.com/conversations", '3'), ("registry.hexalith.com/conversations-api", '4')]);
        File.WriteAllText(destinationPath, doc.ToJsonString());
    }

    [Theory]
    [InlineData("domain", "folders")]
    [InlineData("workers", "folders-workers")]
    [InlineData("domain", "projects")]
    public void ReservedAppIdsAloneDoNotGrantOwnerInvocation(string serverId, string appId)
    {
        var gateway = ReadManifest(Path.Combine(Declarations, "eventstore.json"));
        var memories = ReadManifest(Path.Combine(Declarations, "memories.json"));
        var other = new PlatformModuleDeclaration("other.json", JsonSerializer.SerializeToElement(new
        {
            identity = new { moduleId = "other", servers = new[] { new { id = serverId, appId, enabled = true } } },
            runtime = new { dapr = Array.Empty<object>() },
            surfaces = new { interfaces = Array.Empty<object>() },
            integration = new { topics = Array.Empty<object>() },
        }));

        PlatformDaprBindings dapr = PlatformDaprBindings.Resolve([gateway, memories, other]);
        dapr.DeclaredCallers("eventstore").ShouldNotContain(appId);
        dapr.DeclaredCallers("memories").ShouldNotContain(appId);
    }

    [Fact]
    public void ProjectsAndFoldersShareReceiptKeepDistinctChannelsAndBindGatewayAccess()
    {
        var gateway = ReadManifest(Path.Combine(Declarations, "eventstore.json"));
        var memories = ReadManifest(Path.Combine(Declarations, "memories.json"));
        var folders = ReadManifest(Path.Combine(PlatformTestRepository.ReferenceRoot(PlatformTestRepository.Root, "Hexalith.Folders"), "module", "hexalith.module-manifest.v2.json"));
        var projects = ReadManifest(Path.Combine(PlatformTestRepository.ReferenceRoot(PlatformTestRepository.Root, "Hexalith.Projects"), "module", "hexalith.module-manifest.v2.json"));
        List<PlatformServerBinding> servers =
        [
            Server(gateway, "gateway", "eventstore"),
            Server(memories, "server", "memories"),
            Server(folders, "domain", "folders"),
            Server(folders, "workers", "folders-workers"),
            Server(projects, "domain", "projects"),
        ];

        PlatformLocalProfile.BindFolders(PlatformTestRepository.Root, servers);
        PlatformLocalProfile.BindProjects(servers);

        string receipt = servers[0].Environment["Authentication__HumanAuthorityReceipt__SigningKey"];
        receipt.ShouldNotBeNullOrWhiteSpace();
        servers[2].Environment["Authentication__HumanAuthorityReceipt__SigningKey"].ShouldBe(receipt);
        servers[3].Environment.ContainsKey("Authentication__HumanAuthorityReceipt__SigningKey").ShouldBeFalse();
        servers[4].Environment["Authentication__HumanAuthorityReceipt__SigningKey"].ShouldBe(receipt);

        servers[4].Environment["APP_API_TOKEN"].ShouldNotBeNullOrWhiteSpace();
        servers[4].Environment["APP_API_TOKEN"].ShouldBe(servers[4].Environment["EventStore__AppChannelToken"]);
        servers[4].Environment["APP_API_TOKEN"].ShouldNotBe(servers[2].Environment["APP_API_TOKEN"]);
        servers[4].Environment["APP_API_TOKEN"].ShouldNotBe(servers[3].Environment["APP_API_TOKEN"]);

        PlatformDaprBindings dapr = PlatformDaprBindings.Resolve([gateway, memories, folders, projects]);
        var gatewayInvocations = dapr.DeclaredInvocations("eventstore");
        gatewayInvocations.ShouldContain(grant => grant.CallerAppId == "projects" && grant.Method == "/api/v1/commands" && grant.HttpMethods.SequenceEqual(new[] { "POST" }));
        gatewayInvocations.ShouldContain(grant => grant.CallerAppId == "projects" && grant.Method == "/api/v1/queries/owner-authority/workload" && grant.HttpMethods.SequenceEqual(new[] { "POST" }));
        gatewayInvocations.ShouldContain(grant => grant.CallerAppId == "projects" && grant.Method == "/api/v1/streams/read/workload" && grant.HttpMethods.SequenceEqual(new[] { "POST" }));
        // Memories declares no inbound Dapr service-invocation rules; injecting an undeclared grant fails RouteCatalogTopologyValidator.
        dapr.DeclaredInvocations("memories").ShouldBeEmpty();
        dapr.DeclaredCallers("memories").ShouldBeEmpty();
        // Projects uses restrictAuxiliaryToInvocations: true and requires exact route paths rather than /* wildcards.
        var projectsInvocations = dapr.DeclaredInvocations("projects");
        projectsInvocations.ShouldAllBe(grant => grant.CallerAppId == "eventstore" && grant.HttpMethods.SequenceEqual(new[] { "POST" }));
        projectsInvocations.Select(grant => grant.Method).Order(StringComparer.Ordinal).ShouldBe(
        [
            "/admin/operational-index-metadata",
            "/process",
            "/project",
            "/project/rebuild/part/v1",
            "/project/rebuild/v1",
            "/project/v2",
            "/project/v2/reconcile",
            "/query",
            "/replay-state",
        ]);

        // Projects standalone also binds its shared receipt, anonymous-bypass refusal, and channel token without Folders.
        List<PlatformServerBinding> projectsOnly =
        [
            Server(gateway, "gateway", "eventstore"),
            Server(projects, "domain", "projects"),
        ];
        PlatformLocalProfile.BindProjects(projectsOnly);
        projectsOnly[1].Environment["Authentication__HumanAuthorityReceipt__SigningKey"]
            .ShouldBe(projectsOnly[0].Environment["Authentication__HumanAuthorityReceipt__SigningKey"]);
        projectsOnly[1].Environment["Authentication__JwtBearer__AllowAnonymousDevelopment"].ShouldBe("false");
        projectsOnly[1].Environment["APP_API_TOKEN"].ShouldBe(projectsOnly[1].Environment["EventStore__AppChannelToken"]);

        // Calling BindProjects before BindFolders still produces one shared receipt across gateway, Projects, and Folders,
        // and replaces any whitespace-only pre-populated receipt value.
        List<PlatformServerBinding> projectsFirst =
        [
            new(gateway, "gateway", "eventstore", "eventstore", null, null, "/ready",
                new Dictionary<string, string>(StringComparer.Ordinal) { ["Authentication__HumanAuthorityReceipt__SigningKey"] = "   " }, []),
            Server(memories, "server", "memories"),
            Server(folders, "domain", "folders"),
            Server(folders, "workers", "folders-workers"),
            Server(projects, "domain", "projects"),
        ];
        PlatformLocalProfile.BindProjects(projectsFirst);
        PlatformLocalProfile.BindFolders(PlatformTestRepository.Root, projectsFirst);
        string reversedReceipt = projectsFirst[0].Environment["Authentication__HumanAuthorityReceipt__SigningKey"];
        string.IsNullOrWhiteSpace(reversedReceipt).ShouldBeFalse();
        projectsFirst[4].Environment["Authentication__HumanAuthorityReceipt__SigningKey"].ShouldBe(reversedReceipt);
        projectsFirst[2].Environment["Authentication__HumanAuthorityReceipt__SigningKey"].ShouldBe(reversedReceipt);

        // Missing gateway fails closed naming Projects and eventstore.
        List<PlatformServerBinding> missingGateway = [Server(projects, "domain", "projects")];
        InvalidDataException noGateway = Should.Throw<InvalidDataException>(() => PlatformLocalProfile.BindProjects(missingGateway));
        noGateway.Message.ShouldContain("projects");
        noGateway.Message.ShouldContain("eventstore");
    }

    [Fact]
    public async Task CompleteSourceCompositionBindsAllSevenMvpModulesConversationsRealmCatalogAndExtensions()
    {
        string root = PlatformTestRepository.Root;
        string manifest = Path.Combine(root, PlatformDeclarationSet.CompleteManifest);
        string? renderedDirectory = null;
        try
        {
            SourceMapping resolved = await WorkspaceRootResolver.ResolveAsync(manifest, WorkspaceMode.Source, TestContext.Current.CancellationToken);
            resolved.IdentityFindings.ShouldAllBe(finding => finding.RuleId == "HXW010");
            SourceMapping mapping = resolved with { IdentityFindings = [] };
            IDistributedApplicationBuilder builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions
            {
                Args = ["--environment", "Development"],
                DisableDashboard = true,
            });
            builder.Configuration["DcpPublisher:CliPath"] = Path.Combine(root, "test-dcp-not-started");
            builder.Configuration["DcpPublisher:DashboardPath"] = Path.Combine(root, "test-dashboard-not-started");
            PlatformCompositionOptions options = new()
            {
                PlatformRoot = root,
                Mapping = mapping,
                ActiveModule = PlatformDeclarationSet.CompleteModule,
                DeclarationPaths = [manifest],
                UseGeneratedRealm = true,
                EnvironmentId = "complete-source-test",
            };

            PlatformAppModel.Compose(builder, options);

            // Capture rendered workspace immediately so finally cleans it up even if any assertion fails.
            ContainerResource keycloak = builder.Resources.OfType<ContainerResource>().Single(resource => resource.Name == "platform-local-realm");
            string realmMount = keycloak.Annotations.OfType<ContainerMountAnnotation>()
                .Single(mount => mount.Target == PlatformLocalRealm.ImportContainerDirectory + "hexalith-local-realm.json").Source!;
            renderedDirectory = Path.GetDirectoryName(realmMount)!;

            PlatformServerBinding[] bindings = builder.Resources
                .Select(resource => resource.Annotations.OfType<PlatformServerAnnotation>().SingleOrDefault()?.Binding)
                .OfType<PlatformServerBinding>()
                .ToArray();
            bindings.Select(binding => PlatformDeclarationSet.Id(binding.Module.Declaration)).Distinct(StringComparer.Ordinal).Order(StringComparer.Ordinal)
                .ShouldBe(["conversations", "eventstore", "folders", "memories", "parties", "projects", "tenants"]);
            bindings.Select(binding => binding.ResourceId).Order(StringComparer.Ordinal).ShouldBe(
            [
                "conversations", "conversations-api", "eventstore", "folders", "folders-workers",
                "memories", "memories-access-telemetry", "memories-access-telemetry-clock", "memories-domain-service",
                "parties", "projects", "tenants", "tenants-api",
            ]);

            PlatformServerBinding gateway = bindings.Single(binding => binding.ResourceId == "eventstore");
            gateway.EventStoreHost.ShouldNotBeNull();
            gateway.EventStoreHost!.Extensions.Select(extension => extension.PackageId).Order(StringComparer.Ordinal)
                .ShouldBe(["Hexalith.Folders.EventStoreExtensions", "Hexalith.Projects.EventStoreExtensions"]);
            gateway.ProjectPath.ShouldBe(PlatformEventStoreExtensionBindings.HostProjectPath(options));

            // Projects fixed Conversation-start state component is rendered with matching Redis port/scope, owned by projects, and attached only to Projects.
            IDaprComponentResource setupComponent = builder.Resources.OfType<IDaprComponentResource>()
                .Single(component => component.Name == "projects-conversation-start-setup");
            setupComponent.Annotations.OfType<PlatformResourceOwnerAnnotation>().Single().ModuleId.ShouldBe("projects");
            ContainerResource redis = builder.Resources.OfType<ContainerResource>().Single(resource => resource.Name == "redis");
            int redisPort = redis.Annotations.OfType<EndpointAnnotation>().Single(endpoint => endpoint.Name == "tcp").Port!.Value;
            string setupYamlPath = Path.Combine(renderedDirectory, "projects-conversation-start-setup.yaml");
            File.Exists(setupYamlPath).ShouldBeTrue();
            YamlStream setupYaml = new();
            setupYaml.Load(new StringReader(await File.ReadAllTextAsync(setupYamlPath, TestContext.Current.CancellationToken)));
            YamlMappingNode setupRoot = (YamlMappingNode)setupYaml.Documents[0].RootNode;
            ((YamlScalarNode)((YamlMappingNode)setupRoot["metadata"])["name"]).Value.ShouldBe("projects-conversation-start-setup");
            YamlMappingNode setupSpec = (YamlMappingNode)setupRoot["spec"];
            ((YamlScalarNode)setupSpec["type"]).Value.ShouldBe("state.redis");
            Dictionary<string, string?> setupMetadata = ((YamlSequenceNode)setupSpec["metadata"]).Children
                .Cast<YamlMappingNode>()
                .ToDictionary(item => ((YamlScalarNode)item["name"]).Value!, item => ((YamlScalarNode)item["value"]).Value, StringComparer.Ordinal);
            setupMetadata["redisHost"].ShouldBe("127.0.0.1:" + redisPort);
            setupMetadata["keyPrefix"].ShouldBe("name");
            ((YamlSequenceNode)setupRoot["scopes"]).Children.Cast<YamlScalarNode>().Select(node => node.Value).ToArray()
                .ShouldBe([bindings.Single(binding => binding.ResourceId == "projects").AppId]);

            IResource projectsResource = builder.Resources.Single(resource => resource.Name == "projects");
            IDaprSidecarResource projectsSidecar = projectsResource.Annotations.OfType<DaprSidecarAnnotation>().Single().Sidecar;
            projectsSidecar.Annotations.OfType<DaprComponentReferenceAnnotation>()
                .Select(reference => reference.Component.Name).ShouldContain("projects-conversation-start-setup");
            foreach (string otherResource in new[] { "eventstore", "folders", "conversations" })
            {
                IDaprSidecarResource otherSidecar = builder.Resources.Single(resource => resource.Name == otherResource)
                    .Annotations.OfType<DaprSidecarAnnotation>().Single().Sidecar;
                otherSidecar.Annotations.OfType<DaprComponentReferenceAnnotation>()
                    .Select(reference => reference.Component.Name).ShouldNotContain("projects-conversation-start-setup");
            }

            // Local realm container renders all expected workload clients, audiences, and bound query grants.
            JsonNode realm = JsonNode.Parse(await File.ReadAllTextAsync(realmMount, TestContext.Current.CancellationToken))!;
            JsonArray clients = realm["clients"]!.AsArray();
            clients.Select(client => client!["clientId"]!.GetValue<string>()).Order(StringComparer.Ordinal)
                .ShouldBe(["conversations-tenant-access", "eventstore", "folders", "folders-workers", "mcpcli", "memories", PlatformRealmOperator.ClientId, "projects", "tenants"]);
            // Without a scheduled Tenants task the instance-only operator can request only the cutover role.
            clients.Single(client => client!["clientId"]!.GetValue<string>() == PlatformRealmOperator.ClientId)!["optionalClientScopes"]!.AsArray()
                .Select(scope => scope!.GetValue<string>()).ShouldBe(["platform-operator.global-administrator"]);
            JsonNode projectsClient = clients.Single(client => client!["clientId"]!.GetValue<string>() == "projects")!;
            string[] projectsScopes = projectsClient["optionalClientScopes"]!.AsArray().Select(scope => scope!.GetValue<string>()).ToArray();
            projectsScopes.ShouldContain("eventstore-audience.eventstore");
            projectsScopes.ShouldContain("eventstore-operation.eventstore.owner-authority-query");
            projectsScopes.ShouldContain("eventstore-operation.eventstore.stream-read");

            JsonNode realmInstance = JsonNode.Parse(await File.ReadAllTextAsync(Path.Combine(renderedDirectory, "realm-instance.json"), TestContext.Current.CancellationToken))!;
            string syntheticTenantId = realmInstance["syntheticTenantId"]!.GetValue<string>();
            syntheticTenantId.ShouldNotBeNullOrWhiteSpace();
            string issuer = realmInstance["issuer"]!.GetValue<string>();
            issuer.ShouldEndWith("/realms/hexalith-local");

            Dictionary<string, object> keycloakEnv = await EvaluateEnvironmentAsync(keycloak);
            string encodedGrants = keycloakEnv["HEXALITH_LOCAL_REALM_BINDINGS_EVENTSTORE"].ToString()!;
            string decodedGrants = JsonSerializer.Deserialize<string>('"' + encodedGrants + '"')!;
            JsonNode[] boundQueryGrants = JsonNode.Parse(decodedGrants)!.AsArray()
                .Where(grant => grant!["allowQueryAuthorityDigest"]!.GetValue<bool>())
                .Select(grant => grant!)
                .ToArray();
            boundQueryGrants.Select(grant => grant["audience"]!.GetValue<string>()).Order(StringComparer.Ordinal)
                .ShouldBe(["conversation", "folders", "parties", "projects", "tenants"]);
            foreach ((string audience, string expectedDomain, string[] expectedTenants) in new (string, string, string[])[]
            {
                ("projects", "projects", [syntheticTenantId]),
                ("conversation", "conversations", [syntheticTenantId]),
                ("folders", "folders", [syntheticTenantId]),
                ("tenants", "tenants", [syntheticTenantId, "system"]),
                ("parties", "party", [syntheticTenantId]),
            })
            {
                JsonNode grant = boundQueryGrants.Single(item => item["audience"]!.GetValue<string>() == audience);
                grant["allowUnbound"]!.GetValue<bool>().ShouldBeFalse();
                grant["bindings"]!["eventstore:bound-domain"]!.AsArray().Select(node => node!.GetValue<string>()).ShouldContain(expectedDomain);
                grant["bindings"]!["eventstore:bound-tenant"]!.AsArray().Select(node => node!.GetValue<string>())
                    .Order(StringComparer.Ordinal).ShouldBe(expectedTenants.Order(StringComparer.Ordinal));
            }

            // Generated catalog and Projects/Folders/Conversations runtime environment bindings.
            Dictionary<string, object> gatewayEnv = await EvaluateEnvironmentAsync(builder.Resources.Single(resource => resource.Name == "eventstore"));
            gatewayEnv["Authentication__BoundStreamRead__AllowedDomains__projects"].ShouldBe("projects");
            string allowedProjectsQueries = gatewayEnv["Authentication__BoundOwnerQuery__AllowedQueries__projects"].ToString()!;
            allowedProjectsQueries.Split(',').ShouldBe(
            [
                "conversation-detail",
                "Hexalith.Conversations.Queries.GetConversationAdvisoryMetadata.v1",
                "Hexalith.Folders.Queries.AuthorizeFolderRead.v1",
                "Hexalith.Tenants.Contracts.Queries.ResolveTenantOwnerAuthority",
                "Hexalith.Parties.Contracts.Queries.ResolveChatBotPartyAuthority",
            ]);
            gatewayEnv["EventStore__Publisher__TopicOverrides__folders"].ShouldBe("folders.events");
            gatewayEnv["Authentication__DaprInternal__Audience"].ShouldBe("eventstore");
            string[] allowedCallers = gatewayEnv.Where(pair => pair.Key.StartsWith("Authentication__DaprInternal__AllowedCallers__", StringComparison.Ordinal))
                .Select(pair => pair.Value.ToString()!).Order(StringComparer.Ordinal).ToArray();
            allowedCallers.ShouldBe(["folders", "folders-workers", "memories", "projects", "tenants"]);

            Dictionary<string, object> projectsEnv = await EvaluateEnvironmentAsync(projectsResource);
            projectsEnv["Authentication__JwtBearer__AllowAnonymousDevelopment"].ShouldBe("false");
            projectsEnv["Projects__DevelopmentRouteCatalog__Enabled"].ShouldBe("true");
            projectsEnv["APP_API_TOKEN"].ShouldBe(projectsEnv["EventStore__AppChannelToken"]);
            projectsEnv["Authentication__HumanAuthorityReceipt__SigningKey"].ShouldBe(gatewayEnv["Authentication__HumanAuthorityReceipt__SigningKey"]);
            projectsEnv["Authentication__WorkloadIssuer__ClientId"].ShouldBe("projects");
            using (RSA projectsProof = RSA.Create())
            {
                projectsProof.ImportPkcs8PrivateKey(Convert.FromBase64String(projectsEnv["Authentication__BoundStreamRead__PrivateKey"].ToString()!), out _);
                Convert.ToBase64String(projectsProof.ExportSubjectPublicKeyInfo())
                    .ShouldBe(gatewayEnv["Authentication__BoundStreamRead__PublicKeys__projects"].ToString());
            }

            // Verify rendered ACL files for Memories (deny-by-default empty policies) and Projects (exact POST paths without /* wildcards)
            // and confirm Folders does not bypass Memories' Dapr sidecar via Memories__BaseAddress.
            JsonNode memoriesAcl = JsonNode.Parse(await File.ReadAllTextAsync(Path.Combine(renderedDirectory, "accesscontrol.memories.yaml"), TestContext.Current.CancellationToken))!;
            memoriesAcl["spec"]!["accessControl"]!["defaultAction"]!.GetValue<string>().ShouldBe("deny");
            memoriesAcl["spec"]!["accessControl"]!["policies"]!.AsArray().ShouldBeEmpty();
            JsonNode projectsAcl = JsonNode.Parse(await File.ReadAllTextAsync(Path.Combine(renderedDirectory, "accesscontrol.projects.yaml"), TestContext.Current.CancellationToken))!;
            projectsAcl["spec"]!["accessControl"]!["defaultAction"]!.GetValue<string>().ShouldBe("deny");
            JsonNode projectsPolicy = projectsAcl["spec"]!["accessControl"]!["policies"]!.AsArray().ShouldHaveSingleItem()!;
            projectsPolicy["appId"]!.GetValue<string>().ShouldBe("eventstore");
            projectsPolicy["defaultAction"]!.GetValue<string>().ShouldBe("deny");
            JsonArray projectsOperations = projectsPolicy["operations"]!.AsArray();
            projectsOperations.ShouldAllBe(op => op!["action"]!.GetValue<string>() == "allow"
                && op["httpVerb"]!.AsArray().Select(verb => verb!.GetValue<string>()).SequenceEqual(new[] { "POST" }));
            projectsOperations.Select(op => op!["name"]!.GetValue<string>()).Order(StringComparer.Ordinal).ShouldBe(
            [
                "/admin/operational-index-metadata",
                "/process",
                "/project",
                "/project/rebuild/part/v1",
                "/project/rebuild/v1",
                "/project/v2",
                "/project/v2/reconcile",
                "/query",
                "/replay-state",
            ]);
            Dictionary<string, object> foldersEnv = await EvaluateEnvironmentAsync(builder.Resources.Single(resource => resource.Name == "folders"));
            foldersEnv.ContainsKey("Memories__BaseAddress").ShouldBeFalse();
            foldersEnv["Authentication__WorkloadIssuer__EnableResourceBindingRequests"].ShouldBe("true");
            Dictionary<string, object> foldersWorkersEnv = await EvaluateEnvironmentAsync(builder.Resources.Single(resource => resource.Name == "folders-workers"));
            foldersWorkersEnv["Authentication__WorkloadIssuer__EnableResourceBindingRequests"].ShouldBe("true");

            Dictionary<string, object> conversationsEnv = await EvaluateEnvironmentAsync(builder.Resources.Single(resource => resource.Name == "conversations"));
            conversationsEnv["Authentication__WorkloadJwtBearer__Authority"].ShouldBe(issuer);
            conversationsEnv["Authentication__WorkloadJwtBearer__Issuer"].ShouldBe(issuer);
            conversationsEnv["Authentication__WorkloadJwtBearer__RequireHttpsMetadata"].ShouldBe("false");
            conversationsEnv["EventStore__Authentication__Authority"].ShouldBe(issuer);
            conversationsEnv["EventStore__Authentication__TokenEndpoint"].ShouldBe(issuer + "/protocol/openid-connect/token");
            conversationsEnv["EventStore__Authentication__GrantType"].ShouldBe("client_credentials");
            conversationsEnv["EventStore__Authentication__ClientId"].ShouldBe(PlatformRealmContract.ConversationsReader);
            conversationsEnv.ContainsKey("EventStore__Authentication__ClientSecret").ShouldBeTrue();

            string catalogPath = gatewayEnv["EventStore__RouteCatalog__DevelopmentBootstrap__CatalogPath"].ToString()!;
            File.Exists(catalogPath).ShouldBeTrue();
            string receiptPath = Path.Combine(Path.GetDirectoryName(catalogPath)!, "receipt.json");
            JsonNode receipt = JsonNode.Parse(await File.ReadAllTextAsync(receiptPath, TestContext.Current.CancellationToken))!;
            receipt["ownerAssemblies"]!.AsArray().Count.ShouldBe(6);
            receipt["adapterAssemblies"]!.AsArray().Count.ShouldBe(6);

            // Actor hosts (/dapr/config) and Folders workers (programmatic /dapr/subscribe) gate daprd discovery on /alive; all other complete-mode servers keep app health checks disabled.
            AssertCompleteSidecarAppHealthDiscovery(builder);

            // Direct Development host with generated realm schedules gateway startup at index 0 with the realm operator token source (no symmetric signing key).
            builder.Services[0].ServiceType.ShouldBe(typeof(IHostedService));
            await using ServiceProvider provider = builder.Services.BuildServiceProvider();
            PlatformGatewayStartup startup = provider.GetServices<IHostedService>().OfType<PlatformGatewayStartup>().ShouldHaveSingleItem();
            provider.GetServices<IHostedService>().First().ShouldBeSameAs(startup);
            startup.UsesSigningKey.ShouldBeFalse();
            startup.TokenSource.ShouldBeOfType<PlatformRealmOperatorTokenSource>().OperatorName.ShouldBe(PlatformRealmOperator.ClientId);
            startup.ActivationTimeout.ShouldBe(TimeSpan.FromMinutes(10));
            // The realm-signed operator token source replaces the runner key for the Builds cutover; without a run plan no task relay exists.
            provider.GetServices<ICompositionOperatorTokenSource>().ShouldHaveSingleItem().OperatorName.ShouldBe(PlatformRealmOperator.ClientId);
            provider.GetServices<ICompositionRunPreparation>().ShouldBeEmpty();
        }
        finally
        {
            if (renderedDirectory is not null && Directory.Exists(renderedDirectory)) Directory.Delete(renderedDirectory, recursive: true);
        }
    }

    [Fact]
    public async Task DefaultDevelopmentAppHostAdoptsGeneratedLocalRealmWithSelectedPrincipalsAndRealmCutover()
    {
        string[] variables = ["HEXALITH_SOURCE_MAPPING_PATH", "HEXALITH_SOURCE_MAPPING_HASH"];
        string?[] original = variables.Select(Environment.GetEnvironmentVariable).ToArray();
        string? renderedDirectory = null;
        try
        {
            foreach (string variable in variables) Environment.SetEnvironmentVariable(variable, null);
            IDistributedApplicationBuilder builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions
            {
                Args = [],
                AssemblyName = typeof(PlatformAppModel).Assembly.GetName().Name,
                ProjectDirectory = PlatformTestRepository.Root,
                DisableDashboard = true,
                AllowUnsecuredTransport = true,
            });
            builder.Environment.EnvironmentName = Environments.Development;
            builder.Configuration["DcpPublisher:CliPath"] = Path.Combine(PlatformTestRepository.Root, "test-dcp-not-started");
            builder.Configuration["DcpPublisher:DashboardPath"] = Path.Combine(PlatformTestRepository.Root, "test-dashboard-not-started");
            foreach (string key in new[]
            {
                "Platform:ActiveModule", "Platform:DeclarationPath", "Platform:SourceMapping:Path",
                "Platform:SourceMapping:Hash", "Platform:Hosted:Enabled", "Platform:Works:Enabled",
                "Platform:Agents:Enabled", "Platform:Timesheets:Enabled",
            })
            {
                builder.Configuration[key] = null;
            }

            PlatformAppModel.ComposeEntry(builder);

            ContainerResource keycloak = builder.Resources.OfType<ContainerResource>().Single(resource => resource.Name == "platform-local-realm");
            string realmMount = keycloak.Annotations.OfType<ContainerMountAnnotation>()
                .Single(mount => mount.Target == PlatformLocalRealm.ImportContainerDirectory + "hexalith-local-realm.json").Source!;
            renderedDirectory = Path.GetDirectoryName(realmMount)!;

            // Default Development AppHost composes the 7 reference servers plus the generated local realm.
            builder.Resources.Where(resource => resource.Annotations.OfType<PlatformServerAnnotation>().Any())
                .Select(resource => resource.Name).Order(StringComparer.Ordinal)
                .ShouldBe(
                [
                    "eventstore", "memories", "memories-access-telemetry", "memories-access-telemetry-clock",
                    "memories-domain-service", "tenants", "tenants-api",
                ]);

            JsonNode realm = JsonNode.Parse(await File.ReadAllTextAsync(realmMount, TestContext.Current.CancellationToken))!;
            realm["clients"]!.AsArray().Select(client => client!["clientId"]!.GetValue<string>()).Order(StringComparer.Ordinal)
                .ShouldBe(["eventstore", "mcpcli", "memories", PlatformRealmOperator.ClientId, "tenants"]);
            realm["clients"]!.AsArray().Single(client => client!["clientId"]!.GetValue<string>() == PlatformRealmOperator.ClientId)!
                ["optionalClientScopes"]!.AsArray().Select(scope => scope!.GetValue<string>())
                .ShouldBe([PlatformOperatorGrant.GlobalAdministrator.Scope]);

            JsonNode realmInstance = JsonNode.Parse(await File.ReadAllTextAsync(Path.Combine(renderedDirectory, "realm-instance.json"), TestContext.Current.CancellationToken))!;
            string issuer = realmInstance["issuer"]!.GetValue<string>();
            string syntheticTenantId = realmInstance["syntheticTenantId"]!.GetValue<string>();
            issuer.ShouldEndWith("/realms/hexalith-local");
            syntheticTenantId.ShouldStartWith("platform-local-");

            Dictionary<string, object> gatewayEnv = await EvaluateEnvironmentAsync(builder.Resources.Single(resource => resource.Name == "eventstore"));
            gatewayEnv["Authentication__JwtBearer__Authority"].ShouldBe(issuer);
            gatewayEnv["Authentication__JwtBearer__Issuer"].ShouldBe(issuer);
            gatewayEnv["Authentication__JwtBearer__SigningKey"].ShouldBe(string.Empty);
            gatewayEnv["Authentication__JwtBearer__AllowInsecureSymmetricKey"].ShouldBe("false");
            gatewayEnv["Authentication__WorkloadIssuer__ClientId"].ShouldBe("eventstore");
            gatewayEnv.Where(pair => pair.Key.StartsWith("Authentication__DaprInternal__AllowedCallers__", StringComparison.Ordinal))
                .Select(pair => pair.Value.ToString()!).Order(StringComparer.Ordinal)
                .ShouldBe(["memories", "tenants"]);

            Dictionary<string, object> tenantsEnv = await EvaluateEnvironmentAsync(builder.Resources.Single(resource => resource.Name == "tenants"));
            tenantsEnv["Oidc__Authority"].ShouldBe(issuer);
            tenantsEnv["Jwt__SigningKey"].ShouldBe(string.Empty);
            tenantsEnv["EventStore__Authentication__SigningKey"].ShouldBe(string.Empty);
            tenantsEnv["Authentication__WorkloadIssuer__ClientId"].ShouldBe("tenants");

            Dictionary<string, object> memoriesEnv = await EvaluateEnvironmentAsync(builder.Resources.Single(resource => resource.Name == "memories"));
            memoriesEnv["Authentication__JwtBearer__Authority"].ShouldBe(issuer);
            memoriesEnv["Authentication__WorkloadIssuer__ClientId"].ShouldBe("memories");

            Dictionary<string, object> keycloakEnv = await EvaluateEnvironmentAsync(keycloak);
            string encodedGrants = keycloakEnv["HEXALITH_LOCAL_REALM_BINDINGS_EVENTSTORE"].ToString()!;
            string decodedGrants = JsonSerializer.Deserialize<string>('"' + encodedGrants + '"')!;
            JsonNode[] boundQueryGrants = JsonNode.Parse(decodedGrants)!.AsArray()
                .Where(grant => grant!["allowQueryAuthorityDigest"]!.GetValue<bool>())
                .Select(grant => grant!)
                .ToArray();
            JsonNode tenantsGrant = boundQueryGrants.ShouldHaveSingleItem();
            tenantsGrant["audience"]!.GetValue<string>().ShouldBe("tenants");
            tenantsGrant["bindings"]!["eventstore:bound-tenant"]!.AsArray().Select(node => node!.GetValue<string>()).Order(StringComparer.Ordinal)
                .ShouldBe(new[] { syntheticTenantId, "system" }.Order(StringComparer.Ordinal));

            builder.Services[0].ServiceType.ShouldBe(typeof(IHostedService));
            await using ServiceProvider provider = builder.Services.BuildServiceProvider();
            PlatformGatewayStartup startup = provider.GetServices<IHostedService>().OfType<PlatformGatewayStartup>().ShouldHaveSingleItem();
            provider.GetServices<IHostedService>().First().ShouldBeSameAs(startup);
            startup.UsesSigningKey.ShouldBeFalse();
            startup.TokenSource.ShouldBeOfType<PlatformRealmOperatorTokenSource>().OperatorName.ShouldBe(PlatformRealmOperator.ClientId);
            provider.GetServices<ICompositionOperatorTokenSource>().ShouldHaveSingleItem().OperatorName.ShouldBe(PlatformRealmOperator.ClientId);
        }
        finally
        {
            for (int index = 0; index < variables.Length; index++) Environment.SetEnvironmentVariable(variables[index], original[index]);
            if (renderedDirectory is not null && Directory.Exists(renderedDirectory)) Directory.Delete(renderedDirectory, recursive: true);
        }
    }

    [Fact]
    public async Task EventStoreOnlyGeneratedRealmSelectsNoUnenrolledDaprInternalCallers()
    {
        string root = PlatformTestRepository.Root;
        string manifest = Path.Combine(PlatformTestRepository.ReferenceRoot(root, "Hexalith.EventStore"), "module", "hexalith.module-manifest.v2.json");
        SourceMapping resolved = await WorkspaceRootResolver.ResolveAsync(manifest, WorkspaceMode.Source, TestContext.Current.CancellationToken);
        SourceMapping mapping = resolved with { IdentityFindings = [] };
        string? renderedDirectory = null;
        try
        {
            IDistributedApplicationBuilder builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions
            {
                Args = ["--environment", "Development"],
                DisableDashboard = true,
            });
            PlatformAppModel.Compose(builder, new PlatformCompositionOptions
            {
                PlatformRoot = root,
                Mapping = mapping,
                ActiveModule = "eventstore",
                DeclarationPaths = [manifest],
                UseGeneratedRealm = true,
            });
            ContainerResource keycloak = builder.Resources.OfType<ContainerResource>().Single(resource => resource.Name == "platform-local-realm");
            string realmMount = keycloak.Annotations.OfType<ContainerMountAnnotation>()
                .Single(mount => mount.Target == PlatformLocalRealm.ImportContainerDirectory + "hexalith-local-realm.json").Source!;
            renderedDirectory = Path.GetDirectoryName(realmMount)!;

            JsonNode realm = JsonNode.Parse(await File.ReadAllTextAsync(realmMount, TestContext.Current.CancellationToken))!;
            realm["clients"]!.AsArray().Select(client => client!["clientId"]!.GetValue<string>()).Order(StringComparer.Ordinal)
                .ShouldBe(["eventstore", "mcpcli", PlatformRealmOperator.ClientId]);
            Dictionary<string, object> gatewayEnv = await EvaluateEnvironmentAsync(builder.Resources.Single(resource => resource.Name == "eventstore"));
            gatewayEnv.Keys.Where(key => key.StartsWith("Authentication__DaprInternal__AllowedCallers__", StringComparison.Ordinal))
                .ShouldBeEmpty();
        }
        finally
        {
            if (renderedDirectory is not null && Directory.Exists(renderedDirectory)) Directory.Delete(renderedDirectory, recursive: true);
        }
    }

    [Fact]
    public void DevelopmentRealmFallbackSelectsEnabledFoldersAndProjectsPrincipalsAndExcludesDisabledServers()
    {
        PlatformModuleDeclaration gateway = ReadManifest(Path.Combine(Declarations, "eventstore.json"));
        PlatformModuleDeclaration foldersDisabledWorkers = new("folders.json", JsonDocument.Parse("""
            {
              "identity": {
                "moduleId": "folders",
                "servers": [
                  { "id": "domain", "appId": "folders", "enabled": true },
                  { "id": "workers", "appId": "folders-workers", "enabled": false }
                ]
              }
            }
            """).RootElement.Clone());
        PlatformModuleDeclaration projects = new("projects.json", JsonDocument.Parse("""
            {
              "identity": {
                "moduleId": "projects",
                "servers": [
                  { "id": "domain", "appId": "projects", "enabled": true }
                ]
              }
            }
            """).RootElement.Clone());

        // Without CompleteManifest, only enabled Folders/Projects servers receive Platform workload principals.
        var disabledWorkersRealm = PlatformLocalRealm.PrepareDevelopment([gateway, foldersDisabledWorkers, projects],
            PlatformLocalRealmTests.RealmUrl.Port, PlatformLocalRealmTests.SyntheticTenant);
        JsonNode.Parse(disabledWorkersRealm.Import)!["clients"]!.AsArray()
            .Select(client => client!["clientId"]!.GetValue<string>()).Order(StringComparer.Ordinal)
            .ShouldBe(["eventstore", "folders", "mcpcli", "projects"]);

        // Enabling folders-workers adds its client; a non-applicationPrincipal platform entry does not suppress synthesis.
        PlatformModuleDeclaration foldersAllEnabled = new("folders.json", JsonDocument.Parse("""
            {
              "identity": {
                "moduleId": "folders",
                "servers": [
                  { "id": "domain", "appId": "folders", "enabled": true },
                  { "id": "workers", "appId": "folders-workers", "enabled": true }
                ]
              }
            }
            """).RootElement.Clone());
        PlatformModuleDeclaration nonAppPrincipalPlatform = new("platform.json", JsonDocument.Parse("""
            {
              "identity": { "moduleId": "platform", "servers": [] },
              "integration": {
                "identityNeeds": [
                  { "name": "folders-source", "audience": "eventstore", "roles": ["invoker"], "claims": ["eventstore:operation"], "applicationPrincipal": false }
                ]
              }
            }
            """).RootElement.Clone());
        var allEnabledRealm = PlatformLocalRealm.PrepareDevelopment([gateway, foldersAllEnabled, projects, nonAppPrincipalPlatform],
            PlatformLocalRealmTests.RealmUrl.Port, PlatformLocalRealmTests.SyntheticTenant);
        JsonNode.Parse(allEnabledRealm.Import)!["clients"]!.AsArray()
            .Select(client => client!["clientId"]!.GetValue<string>()).Order(StringComparer.Ordinal)
            .ShouldBe(["eventstore", "folders", "folders-workers", "mcpcli", "projects"]);
    }

    [Fact]
    public async Task FileEntryDeclarationPathHandlesWhitespaceNonCompleteCompleteAndContainerLoopbackRefusal()
    {
        string root = PlatformTestRepository.Root;
        string[] variables = ["HEXALITH_SOURCE_MAPPING_PATH", "HEXALITH_SOURCE_MAPPING_HASH"];
        string?[] original = variables.Select(Environment.GetEnvironmentVariable).ToArray();
        string? completeRenderedDirectory = null;
        string? mappingFile = null;
        try
        {
            foreach (string variable in variables) Environment.SetEnvironmentVariable(variable, null);

            // Whitespace Platform:DeclarationPath refuses before adding resources.
            IDistributedApplicationBuilder whitespaceBuilder = CreateFileEntryBuilder(root);
            whitespaceBuilder.Configuration["Platform:DeclarationPath"] = "   ";
            Should.Throw<InvalidDataException>(() => PlatformAppModel.Compose(whitespaceBuilder))
                .Message.ShouldContain("Platform:DeclarationPath");
            whitespaceBuilder.Resources.ShouldBeEmpty();

            // Explicit non-complete Platform:DeclarationPath keeps UseGeneratedRealm == false.
            string eventStoreManifest = Path.Combine(PlatformTestRepository.ReferenceRoot(root, "Hexalith.EventStore"), "module", "hexalith.module-manifest.v2.json");
            SourceMapping resolvedEventStore = await WorkspaceRootResolver.ResolveAsync(eventStoreManifest, WorkspaceMode.Source, TestContext.Current.CancellationToken);
            SourceMapping cleanEventStoreMapping = resolvedEventStore with { IdentityFindings = [] };
            mappingFile = Path.Combine(Path.GetTempPath(), "platform-noncomplete-mapping-" + Guid.NewGuid().ToString("N") + ".json");
            await File.WriteAllTextAsync(mappingFile, JsonSerializer.Serialize(cleanEventStoreMapping), TestContext.Current.CancellationToken);

            IDistributedApplicationBuilder nonCompleteBuilder = CreateFileEntryBuilder(root);
            nonCompleteBuilder.Configuration["Platform:DeclarationPath"] = eventStoreManifest;
            nonCompleteBuilder.Configuration["Platform:SourceMapping:Path"] = mappingFile;
            nonCompleteBuilder.Configuration["Platform:SourceMapping:Hash"] = cleanEventStoreMapping.ContentHash;
            PlatformAppModel.Compose(nonCompleteBuilder);
            nonCompleteBuilder.Resources.ShouldNotContain(resource => resource.Name == "platform-local-realm");
            nonCompleteBuilder.Services[0].ServiceType.ShouldBe(typeof(IHostedService));
            await using (ServiceProvider nonCompleteProvider = nonCompleteBuilder.Services.BuildServiceProvider())
            {
                using PlatformGatewayStartup nonCompleteStartup = nonCompleteBuilder.Services[0].ImplementationFactory!(nonCompleteProvider).ShouldBeOfType<PlatformGatewayStartup>();
                nonCompleteStartup.UsesSigningKey.ShouldBeTrue();
                _ = nonCompleteProvider.GetRequiredService<PlatformCompositionWorkspace>();
            }

            // Explicit Platform:DeclarationPath pointing to CompleteManifest without Platform:ActiveModule enables UseGeneratedRealm.
            string completeManifestPath = Path.Combine(root, PlatformDeclarationSet.CompleteManifest);
            SourceMapping resolvedComplete = await WorkspaceRootResolver.ResolveAsync(completeManifestPath, WorkspaceMode.Source, TestContext.Current.CancellationToken);
            SourceMapping cleanCompleteMapping = resolvedComplete with { IdentityFindings = [] };
            await File.WriteAllTextAsync(mappingFile, JsonSerializer.Serialize(cleanCompleteMapping), TestContext.Current.CancellationToken);

            IDistributedApplicationBuilder completePathBuilder = CreateFileEntryBuilder(root);
            completePathBuilder.Configuration["Platform:DeclarationPath"] = completeManifestPath;
            completePathBuilder.Configuration["Platform:SourceMapping:Path"] = mappingFile;
            completePathBuilder.Configuration["Platform:SourceMapping:Hash"] = cleanCompleteMapping.ContentHash;
            PlatformAppModel.Compose(completePathBuilder);
            ContainerResource keycloak = completePathBuilder.Resources.OfType<ContainerResource>().Single(resource => resource.Name == "platform-local-realm");
            completeRenderedDirectory = Path.GetDirectoryName(keycloak.Annotations.OfType<ContainerMountAnnotation>()
                .Single(mount => mount.Target == PlatformLocalRealm.ImportContainerDirectory + "hexalith-local-realm.json").Source!)!;
            completePathBuilder.Services[0].ServiceType.ShouldBe(typeof(IHostedService));
            await using (ServiceProvider completeProvider = completePathBuilder.Services.BuildServiceProvider())
            {
                PlatformGatewayStartup completeStartup = completeProvider.GetServices<IHostedService>().OfType<PlatformGatewayStartup>().ShouldHaveSingleItem();
                completeProvider.GetServices<IHostedService>().First().ShouldBeSameAs(completeStartup);
                completeStartup.UsesSigningKey.ShouldBeFalse();
                _ = completeProvider.GetRequiredService<PlatformCompositionWorkspace>();
            }

            // Non-complete package composition with UseGeneratedRealm refuses container owners on host loopback.
            using PlatformPackageFixture packageFixture = new(root);
            IDistributedApplicationBuilder containerLoopbackBuilder = CreateFileEntryBuilder(root);
            InvalidDataException loopbackRefusal = Should.Throw<InvalidDataException>(() => PlatformAppModel.Compose(
                containerLoopbackBuilder,
                packageFixture.SourceCatalogOptions with { UseGeneratedRealm = true, CompleteRunner = false }));
            loopbackRefusal.Message.ShouldContain("host loopback");
            containerLoopbackBuilder.Resources.ShouldBeEmpty();
        }
        finally
        {
            for (int index = 0; index < variables.Length; index++) Environment.SetEnvironmentVariable(variables[index], original[index]);
            if (mappingFile is not null && File.Exists(mappingFile)) File.Delete(mappingFile);
            if (completeRenderedDirectory is not null && Directory.Exists(completeRenderedDirectory)) Directory.Delete(completeRenderedDirectory, recursive: true);
        }
    }

    [Fact]
    public async Task GatewayStartupActivationTimeoutUsesDeclaredStartupOverride()
    {
        string root = PlatformTestRepository.Root;
        using PlatformOwnerFixture eventStoreFixture = PlatformOwnerFixture.Copy(root, "eventstore");
        string manifestPath = Path.Combine(eventStoreFixture.Root, "module", "hexalith.module-manifest.v2.json");
        JsonObject document = JsonNode.Parse(await File.ReadAllTextAsync(manifestPath, TestContext.Current.CancellationToken))!.AsObject();
        document["modules"]![0]!["lifecycle"]!["startup"] = new JsonObject
        {
            ["override"] = new JsonObject
            {
                ["timeoutSeconds"] = 900,
                ["justification"] = "Cold local gateway startup test",
            },
        };
        await File.WriteAllTextAsync(manifestPath, document.ToJsonString(), TestContext.Current.CancellationToken);

        SourceMapping resolved = await WorkspaceRootResolver.ResolveAsync(
            Path.Combine(PlatformTestRepository.ReferenceRoot(root, "Hexalith.EventStore"), "module", "hexalith.module-manifest.v2.json"),
            WorkspaceMode.Source,
            TestContext.Current.CancellationToken);
        SourceMapping mapping = resolved with
        {
            IdentityFindings = [],
            Entries = resolved.Entries.Select(entry => entry.Identity.Equals("Hexalith.EventStore", StringComparison.OrdinalIgnoreCase)
                ? entry with { Path = eventStoreFixture.Root }
                : entry).ToArray(),
        };

        string? renderedDirectory = null;
        try
        {
            IDistributedApplicationBuilder builder = CreateFileEntryBuilder(root);
            PlatformAppModel.Compose(builder, new PlatformCompositionOptions
            {
                PlatformRoot = root,
                Mapping = mapping,
                ActiveModule = "eventstore",
                DeclarationPaths = [manifestPath],
                UseGeneratedRealm = true,
            });
            ContainerResource keycloak = builder.Resources.OfType<ContainerResource>().Single(resource => resource.Name == "platform-local-realm");
            renderedDirectory = Path.GetDirectoryName(keycloak.Annotations.OfType<ContainerMountAnnotation>()
                .Single(mount => mount.Target == PlatformLocalRealm.ImportContainerDirectory + "hexalith-local-realm.json").Source!)!;

            builder.Services[0].ServiceType.ShouldBe(typeof(IHostedService));
            await using ServiceProvider provider = builder.Services.BuildServiceProvider();
            PlatformGatewayStartup startup = provider.GetServices<IHostedService>().OfType<PlatformGatewayStartup>().ShouldHaveSingleItem();
            provider.GetServices<IHostedService>().First().ShouldBeSameAs(startup);
            startup.UsesSigningKey.ShouldBeFalse();
            startup.ActivationTimeout.ShouldBe(TimeSpan.FromSeconds(900));
        }
        finally
        {
            if (renderedDirectory is not null && Directory.Exists(renderedDirectory)) Directory.Delete(renderedDirectory, recursive: true);
        }
    }

    private static IDistributedApplicationBuilder CreateFileEntryBuilder(string root)
    {
        IDistributedApplicationBuilder builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions
        {
            Args = [],
            AssemblyName = typeof(PlatformAppModel).Assembly.GetName().Name,
            ProjectDirectory = root,
            DisableDashboard = true,
            AllowUnsecuredTransport = true,
        });
        builder.Environment.EnvironmentName = Environments.Development;
        builder.Configuration["DcpPublisher:CliPath"] = Path.Combine(root, "test-dcp-not-started");
        builder.Configuration["DcpPublisher:DashboardPath"] = Path.Combine(root, "test-dashboard-not-started");
        foreach (string key in new[]
        {
            "Platform:ActiveModule", "Platform:DeclarationPath", "Platform:SourceMapping:Path",
            "Platform:SourceMapping:Hash", "Platform:Hosted:Enabled", "Platform:Works:Enabled",
            "Platform:Agents:Enabled", "Platform:Timesheets:Enabled",
        })
        {
            builder.Configuration[key] = null;
        }

        return builder;
    }

    [Theory]
    [InlineData("conversations", "conversation", "conversation-detail", false)]
    [InlineData("conversations", "conversation", "Hexalith.Conversations.Queries.GetConversationAdvisoryMetadata.v1", false)]
    [InlineData("folders", "folders", "Hexalith.Folders.Queries.AuthorizeFolderRead.v1", false)]
    [InlineData("tenants", "tenants", "Hexalith.Tenants.Contracts.Queries.ResolveTenantOwnerAuthority", false)]
    [InlineData("parties", "parties", "Hexalith.Parties.Contracts.Queries.ResolveChatBotPartyAuthority", false)]
    [InlineData("conversations", "conversation", "conversation-detail", true)]
    [InlineData("folders", "folders", "Hexalith.Folders.Queries.AuthorizeFolderRead.v1", true)]
    [InlineData("tenants", "tenants", "Hexalith.Tenants.Contracts.Queries.ResolveTenantOwnerAuthority", true)]
    [InlineData("parties", "parties", "Hexalith.Parties.Contracts.Queries.ResolveChatBotPartyAuthority", true)]
    public void ProjectsOwnerQueryResolutionRefusesMissingOrMismatchedRouteAppId(string owner, string expectedAppId, string query, bool wrongAppId)
    {
        (string RouteId, string Domain, string MessageType, string AppId)[] entries =
        [
            ("r-conv-detail", "conversations", "conversation-detail", "conversation"),
            ("r-conv-advisory", "conversations", "Hexalith.Conversations.Queries.GetConversationAdvisoryMetadata.v1", "conversation"),
            ("r-folders-read", "folders", "Hexalith.Folders.Queries.AuthorizeFolderRead.v1", "folders"),
            ("r-tenants-auth", "tenants", "Hexalith.Tenants.Contracts.Queries.ResolveTenantOwnerAuthority", "tenants"),
            ("r-parties-auth", "party", "Hexalith.Parties.Contracts.Queries.ResolveChatBotPartyAuthority", "parties"),
        ];
        HashSet<string> enrolled = new(["conversations", "folders", "tenants", "parties"], StringComparer.Ordinal);
        RouteCatalogEnvelope BuildEnvelope(IEnumerable<(string RouteId, string Domain, string MessageType, string AppId)> selected)
        {
            var rows = selected.ToArray();
            return new RouteCatalogEnvelope(
                3, 1, "Development", false,
                rows.Select(row => new RouteContractDeclaration(row.RouteId, "query", row.Domain, row.MessageType, null, "v1", null, "workload", "domain-service:query", null, [])).ToArray(),
                rows.Select(row => new RouteCatalogEntry(row.RouteId, 1, "digest-" + row.RouteId, row.AppId, "query", "v1", "workload", "domain-service:query", false)).ToArray(),
                [], "route-digest", "idempotency-digest");
        }

        PlatformRoutingCatalogBootstrap.ResolveProjectsAllowedOwnerQueries(BuildEnvelope(entries), enrolled)
            .ShouldBe(entries.Select(row => row.MessageType).ToArray());

        IEnumerable<(string RouteId, string Domain, string MessageType, string AppId)> mutated = wrongAppId
            ? entries.Select(row => row.MessageType == query ? row with { AppId = "wrong-app" } : row)
            : entries.Where(row => row.MessageType != query);
        InvalidDataException refusal = Should.Throw<InvalidDataException>(() =>
            PlatformRoutingCatalogBootstrap.ResolveProjectsAllowedOwnerQueries(BuildEnvelope(mutated), enrolled));
        refusal.Message.ShouldContain(owner);
        refusal.Message.ShouldContain(query);
        refusal.Message.ShouldContain(expectedAppId);
    }

    [Fact]
    public async Task CompleteCompositionRefusesMissingMappedOwnerOrExtensionBeforeAddingResources()
    {
        string root = PlatformTestRepository.Root;
        string manifest = Path.Combine(root, PlatformDeclarationSet.CompleteManifest);
        SourceMapping resolved = await WorkspaceRootResolver.ResolveAsync(manifest, WorkspaceMode.Source, TestContext.Current.CancellationToken);
        resolved.IdentityFindings.ShouldAllBe(finding => finding.RuleId == "HXW010");
        SourceMapping full = resolved with { IdentityFindings = [] };

        SourceMapping missingFolders = full with
        {
            Entries = full.Entries.Where(entry => !entry.Identity.Equals("Hexalith.Folders", StringComparison.OrdinalIgnoreCase)).ToArray(),
        };
        IDistributedApplicationBuilder missingOwnerBuilder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions { DisableDashboard = true });
        InvalidDataException ownerError = Should.Throw<InvalidDataException>(() => PlatformAppModel.Compose(missingOwnerBuilder, new PlatformCompositionOptions
        {
            PlatformRoot = root,
            Mapping = missingFolders,
            ActiveModule = PlatformDeclarationSet.CompleteModule,
            DeclarationPaths = [manifest],
        }));
        ownerError.Message.ShouldContain("Hexalith.Folders");
        missingOwnerBuilder.Resources.ShouldBeEmpty();

        IDistributedApplicationBuilder missingProjectBuilder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions { DisableDashboard = true });
        InvalidDataException projectError = Should.Throw<InvalidDataException>(() => PlatformAppModel.Compose(missingProjectBuilder, new PlatformCompositionOptions
        {
            PlatformRoot = root,
            Mapping = full,
            ActiveModule = PlatformDeclarationSet.CompleteModule,
            DeclarationPaths = [manifest],
            Projects = PlatformServerBindings.ReferenceProjects.Where(pair => pair.Key != "projects/domain").ToDictionary(StringComparer.Ordinal),
        }));
        projectError.Message.ShouldContain("projects/domain");
        projectError.Message.ShouldContain("Hexalith.Projects");
        missingProjectBuilder.Resources.ShouldBeEmpty();

        // Missing declared EventStore extension project refuses before adding any resource.
        using PlatformOwnerFixture foldersFixture = PlatformOwnerFixture.Copy(root, "folders");
        SourceMapping missingExtension = full with
        {
            Entries = full.Entries.Select(entry => entry.Identity.Equals("Hexalith.Folders", StringComparison.OrdinalIgnoreCase)
                ? entry with { Path = foldersFixture.Root }
                : entry).ToArray(),
        };
        IDistributedApplicationBuilder missingExtensionBuilder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions { DisableDashboard = true });
        InvalidDataException extensionError = Should.Throw<InvalidDataException>(() => PlatformAppModel.Compose(missingExtensionBuilder, new PlatformCompositionOptions
        {
            PlatformRoot = root,
            Mapping = missingExtension,
            ActiveModule = "folders",
            DeclarationPaths = [Path.Combine(foldersFixture.Root, "module", "hexalith.module-manifest.v2.json")],
        }));
        extensionError.Message.ShouldContain("Hexalith.Folders.EventStoreExtensions");
        extensionError.Message.ShouldContain("eventstore-extension-unavailable");
        missingExtensionBuilder.Resources.ShouldBeEmpty();

        // Generated local realm without an eventstore gateway refuses before creating directories or adding resources.
        string gatewaylessManifest = Path.Combine(foldersFixture.Root, "gatewayless.v2.json");
        await File.WriteAllTextAsync(gatewaylessManifest, """
            {
              "schema": "hexalith.module-manifest.v2",
              "modules": [{
                "identity": { "moduleId": "gatewayless", "servers": [], "dependencies": [] },
                "runtime": { "dapr": [], "extensions": [], "resources": [] },
                "surfaces": { "interfaces": [] },
                "integration": { "topics": [], "secrets": [], "dynamicSecretNamespaces": [], "identityNeeds": [], "egress": [], "providers": [], "workers": [] },
                "lifecycle": { "readiness": [], "tasks": [], "recoveryHooks": [], "fenceHooks": [], "replay": { "reopenBeforeReplay": false }, "startup": {}, "criticalFlows": [], "smokeSurfaces": [], "classification": { "changeClass": "additive", "reason": "test" }, "recoveryInventory": [] }
              }]
            }
            """, TestContext.Current.CancellationToken);
        IDistributedApplicationBuilder noGatewayBuilder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions { DisableDashboard = true });
        InvalidDataException realmError = Should.Throw<InvalidDataException>(() => PlatformAppModel.Compose(noGatewayBuilder, new PlatformCompositionOptions
        {
            PlatformRoot = root,
            Mapping = full,
            ActiveModule = "gatewayless",
            DomainModule = false,
            DeclarationPaths = [gatewaylessManifest],
            UseGeneratedRealm = true,
        }));
        realmError.Message.ShouldContain("eventstore");
        realmError.Message.ShouldContain("generated local realm");
        noGatewayBuilder.Resources.ShouldBeEmpty();
    }

    [Fact]
    public async Task FoldersOnlyCompositionGatesWorkerDiscoveryWithoutGatingEventStore()
    {
        string root = PlatformTestRepository.Root;
        string completeManifest = Path.Combine(root, PlatformDeclarationSet.CompleteManifest);
        SourceMapping resolved = await WorkspaceRootResolver.ResolveAsync(completeManifest, WorkspaceMode.Source, TestContext.Current.CancellationToken);
        resolved.IdentityFindings.ShouldAllBe(finding => finding.RuleId == "HXW010");
        string foldersRoot = resolved.Entries.Single(entry => entry.Identity == "Hexalith.Folders").Path!;
        IDistributedApplicationBuilder builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions
        {
            Args = ["--environment", "Development"],
            DisableDashboard = true,
        });

        PlatformAppModel.Compose(builder, new PlatformCompositionOptions
        {
            PlatformRoot = root,
            Mapping = resolved with { IdentityFindings = [] },
            ActiveModule = "folders",
            DeclarationPaths = [Path.Combine(foldersRoot, "module", "hexalith.module-manifest.v2.json")],
        });
        using ServiceProvider cleanup = builder.Services.BuildServiceProvider();
        _ = cleanup.GetRequiredService<PlatformCompositionWorkspace>();

        DaprSidecarOptions worker = SidecarOptions(builder.Resources.Single(resource => resource.Name == "folders-workers"));
        worker.EnableAppHealthCheck.ShouldBe(true);
        worker.AppHealthCheckPath.ShouldBe("/alive");
        DaprSidecarOptions gateway = SidecarOptions(builder.Resources.Single(resource => resource.Name == "eventstore"));
        gateway.EnableAppHealthCheck.ShouldBe(false);
        gateway.AppHealthCheckPath.ShouldBeNull();
    }

    [Fact]
    public void MultipleDeclaredDeadlinesSelectLargestFiniteOverrideWithOwnerAndReason()
    {
        PlatformModuleDeclaration[] declarations =
        [
            new("a.json", JsonSerializer.SerializeToElement(new
            {
                identity = new { moduleId = "folders" },
                lifecycle = new { startup = new { @override = new { timeoutSeconds = 720, justification = "Folders index warmup" } } },
            })),
            new("b.json", JsonSerializer.SerializeToElement(new
            {
                identity = new { moduleId = "projects" },
                lifecycle = new { startup = new { @override = new { timeoutSeconds = 900, justification = "Projects cold catalog and projections" } } },
            })),
            new("c.json", JsonSerializer.SerializeToElement(new
            {
                identity = new { moduleId = "memories" },
                lifecycle = new { startup = new { } },
            })),
        ];

        CompositionEffectiveDeadline largest = CompositionStartupDeadlineResolver.Resolve(declarations, TimeSpan.FromMinutes(10));
        largest.IsOverride.ShouldBeTrue();
        largest.TimeoutSeconds.ShouldBe(900);
        largest.ModuleId.ShouldBe("projects");
        largest.Justification.ShouldBe("Projects cold catalog and projections");
        string described = CompositionStartupDeadlineResolver.Describe(largest);
        described.ShouldContain("900s");
        described.ShouldContain("projects");
        described.ShouldContain("Projects cold catalog and projections");

        CompositionEffectiveDeadline defaultDeadline = CompositionStartupDeadlineResolver.Resolve([declarations[2]], TimeSpan.FromMinutes(10));
        defaultDeadline.IsOverride.ShouldBeFalse();
        defaultDeadline.TimeoutSeconds.ShouldBe(600);
        defaultDeadline.ModuleId.ShouldBeNull();
    }

    [Fact]
    public async Task StartupExpiryOrFailureRetainsDiagnosticsAndCleansUpByExactRunIdentityAsync()
    {
        string stateDirectory = Path.Combine(Path.GetTempPath(), "platform-complete-expiry-" + Guid.NewGuid().ToString("N"));
        string workspaceRoot = Path.Combine(stateDirectory, "runs");
        string failedWorkspace = Path.Combine(stateDirectory, "failed-direct-workspace");
        string cleanWorkspace = Path.Combine(stateDirectory, "clean-direct-workspace");
        try
        {
            CompositionWorkspace.CreatePrivateDirectory(stateDirectory);
            CompositionWorkspace.CreatePrivateDirectory(workspaceRoot);
            Directory.CreateDirectory(failedWorkspace);
            Directory.CreateDirectory(cleanWorkspace);

            // Failed direct workspace keeps its failure marker on disposal; clean workspace is removed.
            PlatformCompositionWorkspace.MarkFailed(failedWorkspace, "projects: /ready timed out");
            using (new PlatformCompositionWorkspace(failedWorkspace)) { }
            File.ReadAllText(Path.Combine(failedWorkspace, PlatformCompositionWorkspace.FailureMarker)).ShouldContain("projects: /ready timed out");
            using (new PlatformCompositionWorkspace(cleanWorkspace)) { }
            Directory.Exists(cleanWorkspace).ShouldBeFalse();

            // Exact-run teardown removes only the targeted run identity while preserving diagnostics and sibling runs.
            string fakeDocker = Path.Combine(stateDirectory, OperatingSystem.IsWindows() ? "fake-docker.cmd" : "fake-docker.sh");
            await File.WriteAllTextAsync(fakeDocker, OperatingSystem.IsWindows() ? "@echo off\r\nexit /b 0\r\n" : "#!/bin/sh\nexit 0\n", TestContext.Current.CancellationToken);
            if (!OperatingSystem.IsWindows())
                File.SetUnixFileMode(fakeDocker, UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute);
            CompositionEngine engine = new(new CompositionEngineOptions(typeof(PlatformAppModel).Assembly.Location, typeof(PlatformAppModel).Assembly.Location)
            {
                StateDirectory = stateDirectory,
                WorkspaceRoot = workspaceRoot,
                DockerCommand = fakeDocker,
            });
            string targetRunId = CompositionRunPlanFactory.NewRunId();
            string siblingRunId = CompositionRunPlanFactory.NewRunId();
            string targetWorkspace = Path.Combine(workspaceRoot, targetRunId);
            string siblingWorkspace = Path.Combine(workspaceRoot, siblingRunId);
            string diagnosticsDirectory = Path.Combine(stateDirectory, "diagnostics", targetRunId);
            CompositionWorkspace.CreatePrivateDirectory(targetWorkspace);
            CompositionWorkspace.CreatePrivateDirectory(siblingWorkspace);
            CompositionWorkspace.CreatePrivateDirectory(diagnosticsDirectory);

            CompositionResourceReadiness unready = new("projects", "project", "Unhealthy") { Detail = "timed out", ModuleId = "projects" };
            string summaryPath = Path.Combine(diagnosticsDirectory, "summary.json");
            await CompositionDocumentStore.WriteAsync(
                summaryPath,
                new CompositionStartupReport(CompositionStartupReport.SupportedSchema, targetRunId, "HXR021", 612.4, 600, false, null, null, null, [unready]),
                TestContext.Current.CancellationToken);
            await engine.StateStore.WriteAsync(new CompositionRunState(CompositionRunState.SupportedSchema, targetRunId, CompositionRunStatus.Failed, "hash-a", targetWorkspace, null, null, "HXR021", DateTimeOffset.UtcNow)
            {
                StartupDurationSeconds = 612.4,
                EffectiveDeadlineSeconds = 600,
                ReadinessResults = [unready],
            }, TestContext.Current.CancellationToken);
            await engine.StateStore.WriteAsync(new CompositionRunState(CompositionRunState.SupportedSchema, siblingRunId, CompositionRunStatus.Ready, "hash-b", siblingWorkspace, null, null, null, DateTimeOffset.UtcNow), TestContext.Current.CancellationToken);

            CompositionDownResult badId = await engine.DownAsync("not-a-run-id", TestContext.Current.CancellationToken);
            badId.Result.Diagnostics.ShouldContain(diagnostic => diagnostic.RuleId == "HXR024");

            CompositionDownResult down = await engine.DownAsync(targetRunId, TestContext.Current.CancellationToken);
            down.Result.Status.ShouldNotBe("failed");
            Directory.Exists(targetWorkspace).ShouldBeFalse();
            (await engine.StateStore.TryReadAsync(targetRunId, TestContext.Current.CancellationToken)).ShouldBeNull();
            Directory.Exists(siblingWorkspace).ShouldBeTrue();
            (await engine.StateStore.TryReadAsync(siblingRunId, TestContext.Current.CancellationToken)).ShouldNotBeNull();

            // Preserved failure diagnostics survive exact-run teardown with actual duration and unready resource names.
            CompositionStartupReport? preserved = await CompositionDocumentStore.TryReadAsync<CompositionStartupReport>(summaryPath, TestContext.Current.CancellationToken);
            preserved.ShouldNotBeNull();
            preserved!.RuleId.ShouldBe("HXR021");
            preserved.DurationSeconds.ShouldBe(612.4);
            preserved.Resources.ShouldContain(resource => resource.Name == "projects" && resource.State == "Unhealthy");
        }
        finally
        {
            if (Directory.Exists(stateDirectory)) Directory.Delete(stateDirectory, recursive: true);
        }
    }

    private static void AssertCompleteSidecarAppHealthDiscovery(IDistributedApplicationBuilder builder)
    {
        HashSet<string> enabled = new(["eventstore", "folders-workers", "memories-access-telemetry", "parties"], StringComparer.Ordinal);
        IResource[] servers = builder.Resources.Where(resource => resource.Annotations.OfType<PlatformServerAnnotation>().Any()).ToArray();
        servers.Length.ShouldBe(13);
        servers.Count(resource => enabled.Contains(resource.Name)).ShouldBe(4);
        servers.Count(resource => !enabled.Contains(resource.Name)).ShouldBe(9);
        foreach (IResource server in servers)
        {
            DaprSidecarOptions sidecarOptions = SidecarOptions(server);
            if (enabled.Contains(server.Name))
            {
                sidecarOptions.EnableAppHealthCheck.ShouldBe(true);
                sidecarOptions.AppHealthCheckPath.ShouldBe("/alive");
                sidecarOptions.AppHealthProbeInterval.ShouldBe(5);
                sidecarOptions.AppHealthProbeTimeout.ShouldBe(2000);
            }
            else
            {
                sidecarOptions.EnableAppHealthCheck.ShouldBe(false);
                sidecarOptions.AppHealthCheckPath.ShouldBeNull();
                sidecarOptions.AppHealthProbeInterval.ShouldBeNull();
                sidecarOptions.AppHealthProbeTimeout.ShouldBeNull();
            }
        }
    }

    private static DaprSidecarOptions SidecarOptions(IResource server) =>
        server.Annotations.OfType<DaprSidecarAnnotation>().Single().Sidecar
            .Annotations.OfType<DaprSidecarOptionsAnnotation>().Single().Options;

    private static async Task<Dictionary<string, object>> EvaluateEnvironmentAsync(IResource resource)
    {
        Dictionary<string, object> values = new(StringComparer.Ordinal);
        EnvironmentCallbackContext context = new(new DistributedApplicationExecutionContext(DistributedApplicationOperation.Run), resource, values);
        foreach (EnvironmentCallbackAnnotation annotation in resource.Annotations.OfType<EnvironmentCallbackAnnotation>())
            await annotation.Callback(context).ConfigureAwait(false);
        return values;
    }

#if HEXALITH_PLATFORM_CANONICAL_SCOPES
    [Fact]
    public async Task CompleteRunWithTheScheduledTenantsTaskRelaysWithRealmCredentialsAsync()
    {
        string root = PlatformTestRepository.Root;
        string manifest = Path.Combine(root, PlatformDeclarationSet.CompleteManifest);
        string workspace = Path.Combine(Path.GetTempPath(), "complete-operator-relay-" + Guid.NewGuid().ToString("N"));
        string? renderedDirectory = null;
        try
        {
            SourceMapping resolved = await WorkspaceRootResolver.ResolveAsync(manifest, WorkspaceMode.Source, TestContext.Current.CancellationToken);
            SourceMapping mapping = resolved with { IdentityFindings = [] };
            string tenantsRoot = mapping.Entries.Single(entry => entry.Identity.Equals("Hexalith.Tenants", StringComparison.OrdinalIgnoreCase)).Path!;
            var plan = CompositionRunPlanFactory.Create(CompositionRunPlanFactory.NewRunId(), workspace, workspace,
                CompositionPortAllocator.Allocate(1), [], [], mapping, [manifest], PlatformDeclarationSet.CompleteModule);
            plan = plan with
            {
                StartupTasks = [new CompositionStartupTask("tenants", "create-synthetic-tenant",
                    Path.GetFullPath(Path.Combine(tenantsRoot, "module", "tasks", "create-synthetic-tenant.py")), [])
                {
                    Scope = CompositionStartupTasks.EnvironmentCreationScope,
                    InvocationPath = CompositionStartupTasks.InvocationPathFor(workspace, "tenants", "create-synthetic-tenant"),
                }],
            };
            await CompositionDaprComponentRenderer.WriteAsync(plan, TestContext.Current.CancellationToken);
            IDistributedApplicationBuilder builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions
            {
                Args = ["--environment", "Development"],
                DisableDashboard = true,
            });
            builder.Configuration["DcpPublisher:CliPath"] = Path.Combine(root, "test-dcp-not-started");
            builder.Configuration["DcpPublisher:DashboardPath"] = Path.Combine(root, "test-dashboard-not-started");

            string password = Convert.ToHexString(RandomNumberGenerator.GetBytes(32));
            const string passwordParameter = "folders-probe-password";
            builder.Configuration[PlatformAppModel.FoldersProbeSetting] = "true";
            builder.Configuration["Parameters:" + passwordParameter] = password;
            PlatformAppModel.ComposeRun(builder, plan, "not-used-with-the-generated-realm", seedProject: null);

            ContainerResource keycloak = builder.Resources.OfType<ContainerResource>().Single(resource => resource.Name == "platform-local-realm");
            string realmMount = keycloak.Annotations.OfType<ContainerMountAnnotation>()
                .Single(mount => mount.Target == PlatformLocalRealm.ImportContainerDirectory + "hexalith-local-realm.json").Source!;
            renderedDirectory = Path.GetDirectoryName(realmMount)!;
            // The scheduled task adds the relay's four permissions to the cutover role, one per scope.
            string import = await File.ReadAllTextAsync(realmMount, TestContext.Current.CancellationToken);
            import.Contains(password, StringComparison.Ordinal).ShouldBeFalse();
            JsonNode realm = JsonNode.Parse(import)!;
            JsonNode probe = realm["users"]!.AsArray().Single(user => user!["username"]!.GetValue<string>() == "folders-probe")!;
            probe["attributes"]!["hexalith-folders-probe-tenant"]![0]!.GetValue<string>().ShouldBe(plan.TenantNamespace);
            JsonNode mcp = realm["clients"]!.AsArray().Single(client => client!["clientId"]!.GetValue<string>() == "mcpcli")!;
            foreach (string claim in new[] { "surface", "tenant", "domain", "permission" })
            {
                JsonNode mapper = mcp["protocolMappers"]!.AsArray()
                    .Single(item => item!["config"]!["claim.name"]?.GetValue<string>() == "eventstore:" + claim)!["config"]!;
                mapper["access.token.claim"]!.GetValue<string>().ShouldBe("true");
                mapper["id.token.claim"]!.GetValue<string>().ShouldBe("false");
                mapper["userinfo.token.claim"]!.GetValue<string>().ShouldBe("false");
            }
            string instance = await File.ReadAllTextAsync(Path.Combine(renderedDirectory, "realm-instance.json"), TestContext.Current.CancellationToken);
            instance.Contains(password, StringComparison.Ordinal).ShouldBeFalse();
            instance.ShouldNotContain(passwordParameter);
            JsonNode.Parse(instance)!["syntheticTenantId"]!.GetValue<string>().ShouldBe(plan.TenantNamespace);
            var parameter = builder.Resources.OfType<ParameterResource>().Single(resource => resource.Name == passwordParameter);
            parameter.Secret.ShouldBeTrue();
            foreach (var other in builder.Resources.OfType<ProjectResource>().Where(resource => resource.Name is "eventstore" or "folders"))
            {
                var environment = await PlatformLocalRealmTests.RealmEnvironmentAsync(builder, other, TestContext.Current.CancellationToken);
                environment.Values.ShouldNotContain(parameter);
                environment.Keys.ShouldNotContain(PlatformLocalRealm.FoldersProbeEnrollment.PasswordEnvironment);
                if (other.Name == "eventstore")
                {
                    string catalogPath = (string)environment["EventStore__RouteCatalog__DevelopmentBootstrap__CatalogPath"];
                    string catalogDigest = (string)environment["EventStore__RouteCatalog__DevelopmentBootstrap__RootDigest"];
                    var catalog = RouteCatalogCodec.Decode(await File.ReadAllBytesAsync(catalogPath, TestContext.Current.CancellationToken), catalogDigest);
                    RouteOperationContract operation = catalog.Operations!.Single(operation => operation.RouteId == "folders-create-folder");
                    operation.Ingress.ShouldBe("public");
                    operation.Eligibility.ShouldBe("agent-eligible");
                    operation.Kind.ShouldBe("command");
                    operation.Domain.ShouldBe("folders");
                    operation.MessageType.ShouldBe("Hexalith.Folders.Commands.CreateFolder");
                }
            }
            realm["clients"]!.AsArray().Single(client => client!["clientId"]!.GetValue<string>() == PlatformRealmOperator.ClientId)!["optionalClientScopes"]!.AsArray()
                .Select(scope => scope!.GetValue<string>()).ShouldBe(
                [
                    "platform-operator.global-administrator", "platform-operator.global-administrators.bootstrap", "platform-operator.global-administrators.read",
                    "platform-operator.tenants.create", "platform-operator.tenants.read",
                ]);

            AssertCompleteSidecarAppHealthDiscovery(builder);

            await using ServiceProvider provider = builder.Services.BuildServiceProvider();
            provider.GetServices<ICompositionOperatorTokenSource>().ShouldHaveSingleItem().ShouldBeOfType<PlatformRealmOperatorTokenSource>();
            // The complete run relays the task with realm-issued credentials, never the runner key.
            provider.GetServices<ICompositionRunPreparation>().OfType<PlatformOperatorTaskRelay>().ShouldHaveSingleItem()
                .Credentials.ShouldBeOfType<PlatformRealmOperatorCredentials>();
        }
        finally
        {
            if (renderedDirectory is not null && Directory.Exists(renderedDirectory)) Directory.Delete(renderedDirectory, recursive: true);
            if (Directory.Exists(workspace)) Directory.Delete(workspace, recursive: true);
        }
    }
#endif

    [Fact]
    public void CompleteRunnerRequiresTheDeclaredOperatorTaskExactlyOnce()
    {
        string root = PlatformTestRepository.Root;
        var mapping = new SourceMapping(WorkspaceMode.Source, root, "Hexalith.Platform",
            [new SourceMappingEntry("Hexalith.Tenants", "source", Declarations)], false);
        string manifest = Path.Combine(root, PlatformDeclarationSet.CompleteManifest);
        var plan = CompositionRunPlanFactory.Create(CompositionRunPlanFactory.NewRunId(), root, root,
            CompositionPortAllocator.Allocate(1), [], [], mapping, [manifest], PlatformDeclarationSet.CompleteModule);
        var options = new PlatformCompositionOptions { PlatformRoot = root, Mapping = mapping, RunPlan = plan };
        var selector = ReadManifest(manifest);
        var owners = selector.Declaration.GetProperty("identity").GetProperty("dependencies").EnumerateArray()
            .Select(owner => owner.GetString()!).Append("conversations").Where(owner => owner != "tenants");
        PlatformModuleDeclaration[] closure =
        [
            selector, ReadManifest(Path.Combine(Declarations, "tenants.json")),
            .. owners.Select(owner => new PlatformModuleDeclaration(owner + ".json",
                JsonSerializer.SerializeToElement(new { identity = new { moduleId = owner } }))),
        ];

        var refusal = Should.Throw<InvalidDataException>(() => PlatformDeclarationSet.ValidateCompleteRunner(options, closure));
        refusal.Message.ShouldContain("create-synthetic-tenant");
        string executable = Path.Combine(Declarations, "module", "tasks", "create-synthetic-tenant.py");
        refusal.Message.ShouldContain(executable);
        var task = new CompositionStartupTask("tenants", "create-synthetic-tenant", executable, []);
        PlatformDeclarationSet.ValidateCompleteRunner(options with { RunPlan = plan with { StartupTasks = [task] } }, closure);
        Should.Throw<InvalidDataException>(() => PlatformDeclarationSet.ValidateCompleteRunner(options with
        {
            RunPlan = plan with { StartupTasks = [task, task with { ExecutablePath = executable + ".other" }] },
        }, closure));
    }

#if HEXALITH_PLATFORM_EXTENSION_SDK
    [Theory]
    [InlineData(401, "authentication_failure", false)]
    [InlineData(403, "authorization_denied", false)]
    [InlineData(404, "not_found_to_caller", false)]
    [InlineData(503, "read_model_unavailable", true)]
    public async Task GatewayPreservesTheFoldersDenialShape(int status, string code, bool retryable)
    {
        Type handlerType = typeof(platformseed::Program).Assembly.GetType("FoldersSafeDenialHandler", throwOnError: true)!;
        var handler = (IExceptionHandler)Activator.CreateInstance(handlerType, nonPublic: true)!;
        await using var services = new ServiceCollection().AddLogging().AddProblemDetails().BuildServiceProvider();
        using var response = new MemoryStream();
        var context = new DefaultHttpContext { RequestServices = services };
        context.Response.Body = response;
        bool handled = await handler.TryHandleAsync(context, new DomainServiceSafeDenialException(status), TestContext.Current.CancellationToken);
        handled.ShouldBeTrue();
        context.Response.StatusCode.ShouldBe(status);
        context.Response.ContentType.ShouldStartWith("application/problem+json");
        using var problem = JsonDocument.Parse(response.ToArray());
        var body = problem.RootElement;
        body.GetProperty("code").GetString().ShouldBe(code);
        body.GetProperty("category").GetString().ShouldBe(code);
        body.GetProperty("retryable").GetBoolean().ShouldBe(retryable);
        body.GetProperty("details").EnumerateObject().ShouldHaveSingleItem().Value.GetString().ShouldBe("metadata_only");
        body.TryGetProperty("detail", out _).ShouldBeFalse();
    }
#endif

    private static PlatformModuleDeclaration ReadManifest(string path)
    {
        using var document = JsonDocument.Parse(File.ReadAllBytes(path));
        return new(path, document.RootElement.GetProperty("modules")[0].Clone());
    }

    private static PlatformServerBinding Server(PlatformModuleDeclaration module, string server, string appId) =>
        new(module, server, appId, appId, null, null, "/ready", new Dictionary<string, string>(), []);
}
