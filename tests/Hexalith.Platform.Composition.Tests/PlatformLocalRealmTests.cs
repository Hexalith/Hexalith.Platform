namespace Hexalith.Platform.Composition.Tests;

using System.Diagnostics;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Globalization;
using System.Security.Cryptography;
using Aspire.Hosting;
using Aspire.Hosting.ApplicationModel;
using Hexalith.Builds.Tooling.CandidatePolicy;
using Hexalith.Builds.Tooling.Manifest;
using Hexalith.Builds.Tooling.Runtime;
using Hexalith.EventStore.ServiceDefaults.Authentication;
using Hexalith.Platform.Works.Runtime;
using Shouldly;
using Probe = PlatformLocalRealm.FoldersProbeEnrollment;

public sealed class PlatformLocalRealmTests
{
    internal static readonly Uri RealmUrl = new("http://127.0.0.1:19273/realms/hexalith-local");
    internal const string SyntheticTenant = "realm-test-tenant";
    private const string RegistryTenant = "sdk415-tree-probe";
    private const string Callback = "https://registry.example.test/callback";

    [Fact]
    public async Task RegistryPlaceholderImportMatchesOperatorReadbackPolicy()
    {
        if (!OperatingSystem.IsLinux()) return;

        var prepared = PlatformLocalRealm.PrepareWorksPreview(PreviewDeclarations()[0].Source, 19090,
            "sdk415-tree-q131-01", "https://registry-ui.works.test/oidc/callback");
        prepared.Import.Contains(prepared.Secret(PlatformRealmContract.RegistryUi), StringComparison.Ordinal).ShouldBeFalse();
        var start = new ProcessStartInfo("/usr/bin/python3")
        {
            WorkingDirectory = Path.Combine(PlatformTestRepository.Root, "infrastructure", "works-registry"),
            UseShellExecute = false,
            RedirectStandardInput = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            ArgumentList =
            {
                "-I", "-B", "-c",
                "import sys; sys.path.insert(0, '.'); import enrollment_fixtures; " +
                "enrollment_fixtures.check_import(sys.stdin.buffer.read())",
            },
        };
        var token = TestContext.Current.CancellationToken;
        using var process = Process.Start(start)!;
        var output = process.StandardOutput.ReadToEndAsync(token);
        var errors = process.StandardError.ReadToEndAsync(token);
        try
        {
            await process.StandardInput.WriteAsync(JsonSerializer.Serialize(new
            {
                realm = JsonNode.Parse(prepared.Import),
                prefix = prepared.ReadOnlyAttributes,
            }).AsMemory(), token);
            process.StandardInput.Close();
            await process.WaitForExitAsync(token).WaitAsync(TimeSpan.FromSeconds(30), token);
        }
        finally
        {
            if (!process.HasExited)
            {
                process.Kill(entireProcessTree: true);
                await process.WaitForExitAsync(CancellationToken.None);
            }
        }

        process.ExitCode.ShouldBe(0);
        (await output).Length.ShouldBe(0);
        (await errors).Length.ShouldBe(0);
    }

    [Fact]
    public void StandaloneRegistryRequiresCurrentPrivateSelectionAtEveryRealmEffect()
    {
        if (!OperatingSystem.IsLinux()) return;
        var builder = CreateFoldersProbeBuilder();
        var scope = Guid.NewGuid();
        string digest = new('a', 64);
        var selected = new WorksRegistryPreparation.Selection(scope, Guid.NewGuid(), Guid.NewGuid(),
            $"/var/lib/hexalith/works-registry-fleets/registry-{scope:D}/profile.json", digest,
            "127.0.0.1:16101", "10.1.1.2", Convert.ToHexString(RandomNumberGenerator.GetBytes(32)),
            300, digest, digest, digest, digest, digest, new(15101, 15102, 15103, 15104));
        var realm = PlatformLocalRealm.PrepareWorksPreview(PreviewDeclarations()[0].Source, 19090,
            WorksRegistryPreparation.Tenant, WorksRegistryPreparation.Redirect);
        builder.Configuration["Platform:Works:RegistryAdmission"] = "true";
        builder.Configuration["Platform:Works:RegistryUi:Enabled"] = "true";
        builder.Configuration["Platform:Works:RegistryUi:RedirectUri"] = WorksRegistryPreparation.Redirect;
        builder.Configuration["Platform:Works:SyntheticTenantId"] = WorksRegistryPreparation.Tenant;
        builder.Configuration["Platform:Works:DevelopmentCatalogProfile"] = selected.Profile;
        foreach (var invalid in new[] { selected with { Gateway = "0.0.0.0" }, selected with { Gateway = "127.0.0.1" },
            selected with { Gateway = "8.8.8.8" }, selected with { Redis = "127.0.0.1:6379" },
            selected with { Redis = "10.1.1.2:16102" }, selected with { Lifetime = 301 },
            selected with { ControlPorts = selected.ControlPorts with { Sentry = 19090 } },
            selected with { ControlPorts = selected.ControlPorts with { Placement = 16101 } },
            selected with { ControlPorts = selected.ControlPorts with { Scheduler = 15104 } } })
            Should.Throw<InvalidOperationException>(() => new WorksRegistryPreparation(() => invalid));
        using var workspace = new TestRealmWorkspace();
        int reads = 0;
        var withdrawn = new WorksRegistryPreparation(() => ++reads <= 3 ? selected : null);
        Should.Throw<InvalidOperationException>(() => realm.AddStandalone(builder, workspace.Path, withdrawn));
        builder.Resources.ShouldBeEmpty();
        Directory.GetFileSystemEntries(workspace.Path).ShouldBeEmpty();
        bool live = true;
        var lease = new WorksRegistryPreparation(() => live ? selected : null);
        lease.AuditDirectory.ShouldBe($"/run/hexalith/works-registry-audit-{scope:D}");
        lease.AuditDirectory.ShouldNotStartWith(lease.Root);
        WorksRegistryPreparation.RequireSdkTemp(selected, Path.Combine(lease.Root, "sdk-temp") + "/");
        Should.Throw<InvalidOperationException>(() => WorksRegistryPreparation.RequireSdkTemp(selected, lease.Root));
        Should.Throw<InvalidOperationException>(() => WorksRegistryPreparation.RequireSdkTemp(
            selected with { Scope = Guid.NewGuid() }, Path.Combine(lease.Root, "sdk-temp")));
        var resource = realm.AddStandalone(builder, workspace.Path, lease);
        resource.Authority.ShouldBe(WorksRegistryPreparation.Issuer);
        var file = File.ReadAllText(Directory.GetFiles(workspace.Path, "*.json").Single());
        file.ShouldNotContain(selected.Secret);
        var imported = JsonNode.Parse(file)!;
        imported["id"]!.GetValue<string>().ShouldBe(selected.Realm.ToString());
        imported["clients"]!.AsArray().Single(c => c!["clientId"]!.GetValue<string>() == PlatformRealmContract.RegistryUi)!
            ["id"]!.GetValue<string>().ShouldBe(selected.Client.ToString());
        live = false;
        Should.Throw<InvalidOperationException>(lease.Require);
    }

    [Fact]
    public void RegistryCopiesOnlyTheSelectedRedisBindingAndPreservesReceiverAcls()
    {
        const string address = "127.0.0.1:16101";
        string components = Path.Combine(PlatformTestRepository.Root, "DaprComponents");
        foreach (string name in new[] { "statestore", "pubsub", "configstore" })
        {
            string original = File.ReadAllText(Path.Combine(components, name + ".yaml"));
            string selected = original.Replace("value: \"localhost:6379\"", $"value: \"{address}\"", StringComparison.Ordinal);
            WorksDevelopmentCatalogProfile.RequireOwnedComponent(original, selected, address);
            Should.Throw<InvalidOperationException>(() =>
                WorksDevelopmentCatalogProfile.RequireOwnedComponent(original, selected, "127.0.0.1:16102"));
            Should.Throw<InvalidOperationException>(() =>
                WorksDevelopmentCatalogProfile.RequireOwnedComponent(original, selected + "# override", address));
        }
        foreach (string name in new[] { "", ".works", ".eventstore-admin", ".eventstore-operations" })
        {
            string acl = File.ReadAllText(Path.Combine(components, "accesscontrol" + name + ".yaml"));
            string copy = WorksRegistryPreparation.Discovery(acl, "/private/one.db", 55002);
            copy.ShouldContain("connectionString: \"/private/one.db\"");
            copy.ShouldContain("127.0.0.1:55002");
            copy[copy.IndexOf("  accessControl:", StringComparison.Ordinal)..]
                .ShouldBe(acl[acl.IndexOf("  accessControl:", StringComparison.Ordinal)..]);
            Should.Throw<InvalidOperationException>(() => WorksRegistryPreparation.Discovery(copy, "/private/two.db", 55002));
        }
    }

    [Fact]
    public void RegistryImportIsIsolatedAndCannotBeActivated()
    {
        var builder = CreateFoldersProbeBuilder();
        WorksPreviewModel.RegistryUiRedirect(builder, true).ShouldBeNull();
        builder.Configuration["Platform:Works:RegistryUi:Enabled"] = "true";
        builder.Configuration["Platform:Works:RegistryUi:RedirectUri"] = Callback;
        var redirect = WorksPreviewModel.RegistryUiRedirect(builder, true);
        redirect.ShouldBe(Callback);
        Should.Throw<InvalidOperationException>(() => WorksPreviewModel.RegistryUiRedirect(builder, false));
        string path = PreviewDeclarations()[0].Source;
        var ordinary = PlatformLocalRealm.PrepareWorksPreview(path, RealmUrl.Port, RegistryTenant);
        ordinary.ReadOnlyAttributes.ShouldBeNull();
        ordinary.Import.ShouldNotContain(PlatformRealmContract.RegistryUi);
        var prepared = PlatformLocalRealm.PrepareWorksPreview(path, RealmUrl.Port, RegistryTenant, redirect);
        prepared.ReadOnlyAttributes.ShouldBe("hexalith-works-registry-*");
        var realm = JsonNode.Parse(prepared.Import)!;
        var clients = realm["clients"]!.AsArray();
        var ui = clients.Single(c => c!["clientId"]!.GetValue<string>() == PlatformRealmContract.RegistryUi)!;
        clients.Remove(ui);
        JsonNode.DeepEquals(realm, JsonNode.Parse(ordinary.Import)).ShouldBeTrue();
        ui["redirectUris"]!.AsArray().ShouldHaveSingleItem()!.GetValue<string>().ShouldBe(Callback);
        ui["standardFlowEnabled"]!.GetValue<bool>().ShouldBeTrue();
        ui["attributes"]!["pkce.code.challenge.method"]!.GetValue<string>().ShouldBe("S256");
        ui["attributes"]!["standard.token.exchange.enabled"]!.GetValue<string>().ShouldBe("false");
        foreach (string flag in new[] { "publicClient", "serviceAccountsEnabled", "directAccessGrantsEnabled",
            "implicitFlowEnabled", "fullScopeAllowed" }) ui[flag]!.GetValue<bool>().ShouldBeFalse();
        ui["optionalClientScopes"]!.AsArray().ShouldBeEmpty();
        ui["secret"]!.GetValue<string>().ShouldBe("${" + PlatformLocalRealm.SecretEnvironmentName(PlatformRealmContract.RegistryUi) + "}");
        string secret = prepared.Secret(PlatformRealmContract.RegistryUi);
        (secret == prepared.Secret("works") || prepared.Import.Contains(secret, StringComparison.Ordinal)).ShouldBeFalse();
        var mappers = ui["protocolMappers"]!.AsArray();
        mappers.Count.ShouldBe(5);
        mappers[0]!["config"]!["claim.name"]!.GetValue<string>().ShouldBe("eventstore:surface");
        mappers[0]!["config"]!["claim.value"]!.GetValue<string>().ShouldBe("ui");
        mappers[1]!["config"]!["included.custom.audience"]!.GetValue<string>().ShouldBe("hexalith-eventstore");
        foreach (string suffix in new[] { "tenant", "domain", "permission" })
        {
            var mapper = mappers.Single(m => m!["config"]!["claim.name"]?.GetValue<string>() == "eventstore:" + suffix)!;
            mapper["protocolMapper"]!.GetValue<string>().ShouldBe("oidc-usermodel-attribute-mapper");
            var config = mapper["config"]!;
            config["user.attribute"]!.GetValue<string>().ShouldBe("hexalith-works-registry-" + suffix);
            config["multivalued"]!.GetValue<string>().ShouldBe(suffix == "tenant" ? "false" : "true");
            config["aggregate.attrs"]!.GetValue<string>().ShouldBe("false");
            config["claim.value"].ShouldBeNull();
        }
        using var workspace = new TestRealmWorkspace();
        Should.Throw<InvalidOperationException>(() => prepared.AddResource(builder, workspace.Path))
            .Message.ShouldBe(PlatformLocalRealm.RegistryBlocked);
        Directory.GetFileSystemEntries(workspace.Path).ShouldBeEmpty();
        builder.Resources.ShouldBeEmpty();
    }

    [Fact]
    public void RegistrySyntheticEnrollmentActivatesOnlyForIsolatedDevelopmentRegistry()
    {
        var builder = CreateFoldersProbeBuilder();
        builder.Configuration["Platform:Works:RegistryAdmission"] = "true";
        builder.Configuration["Platform:Works:RegistrySyntheticCaller"] = "true";
        WorksPreviewModel.RegistrySyntheticCaller(builder, true, null).ShouldBeTrue();
        Should.Throw<InvalidOperationException>(() => WorksPreviewModel.RegistrySyntheticCaller(builder, false, null));
        Should.Throw<InvalidOperationException>(() => WorksPreviewModel.RegistrySyntheticCaller(builder, true, Callback));

        string path = PreviewDeclarations()[0].Source;
        var enrollment = new PlatformLocalRealm.RegistrySyntheticEnrollment("synthetic-secret-password-value");
        var prepared = PlatformLocalRealm.PrepareWorksPreview(path, RealmUrl.Port, RegistryTenant, registrySynthetic: enrollment);
        prepared.ReadOnlyAttributes.ShouldBe("hexalith-works-registry-*");
        prepared.Import.ShouldNotContain(enrollment.Password);
        var realm = JsonNode.Parse(prepared.Import)!;
        var ui = realm["clients"]!.AsArray().Single(c => c!["clientId"]!.GetValue<string>() == PlatformRealmContract.RegistryUi)!;
        ui["redirectUris"]!.AsArray().ShouldHaveSingleItem()!.GetValue<string>().ShouldBe(PlatformLocalRealm.RegistrySyntheticEnrollment.RedirectUri);
        var user = realm["users"]!.AsArray().Single(u => u!["username"]!.GetValue<string>() == PlatformLocalRealm.RegistrySyntheticEnrollment.Username)!;
        user["attributes"]!["hexalith-works-registry-tenant"]!.AsArray().ShouldHaveSingleItem()!.GetValue<string>().ShouldBe(RegistryTenant);
        user["credentials"]!.AsArray().ShouldHaveSingleItem()!["value"]!.GetValue<string>()
            .ShouldBe("${" + PlatformLocalRealm.RegistrySyntheticEnrollment.PasswordEnvironment + "}");
        using var workspace = new TestRealmWorkspace();
        var resource = prepared.AddResource(builder, workspace.Path);
        resource.Authority.ShouldBe(RealmUrl.AbsoluteUri);
    }

    [Theory]
    [InlineData("http://registry.example.test/callback")]
    [InlineData("https://127.1/callback")]
    [InlineData("https://sub.localhost/callback")]
    [InlineData("https://[::1]/callback")]
    [InlineData("https://user@registry.example.test/callback")]
    [InlineData("https://registry.example.test/*")]
    [InlineData("https://registry.example.test/%2A")]
    [InlineData("https://registry.example.test/callback?other=1")]
    [InlineData("https://registry.example.test/callback#fragment")]
    public void RegistryRedirectMustBeExact(string redirect) =>
        Should.Throw<InvalidDataException>(() => PlatformRealmContract.RequireRegistryRedirect(redirect));

    [Fact]
    public void RegistryRequiresIsolatedDevelopmentAndOneWriterWithExactQuota()
    {
        foreach (string conflict in new[] { "Production", "Platform:Identity:Enabled", "Platform:Works:SyntheticIdentity",
            PlatformAppModel.FoldersProbeSetting })
        {
            var builder = CreateFoldersProbeBuilder(conflict == "Production" ? "Production" : "Development");
            builder.Configuration["Platform:Works:RegistryAdmission"] = "true";
            builder.Configuration["Platform:Works:RegistryUi:Enabled"] = "true";
            builder.Configuration["Platform:Works:RegistryUi:RedirectUri"] = Callback;
            builder.Configuration[conflict] = "true";
            Should.Throw<InvalidOperationException>(() => WorksPreviewModel.Compose(builder)).Message.ShouldContain("isolated Development");
            builder.Resources.ShouldBeEmpty();
        }
        var valid = new WorksWorkTreePolicy(32, [new(RegistryTenant, 1)]);
        WorksPreviewModel.RequireRegistryUiPolicy(valid, RegistryTenant, 1);
        Should.Throw<InvalidOperationException>(() => WorksPreviewModel.RequireRegistryUiPolicy(valid, RegistryTenant, 2));
        foreach (var invalid in new[] { new WorksWorkTreePolicy(32, [new(RegistryTenant, 2)]),
            new WorksWorkTreePolicy(32, [new(RegistryTenant, 1, 33)]),
            new WorksWorkTreePolicy(32, [new(RegistryTenant, 1), new(SyntheticTenant, 1)]) })
            Should.Throw<InvalidOperationException>(() => WorksPreviewModel.RequireRegistryUiPolicy(invalid, RegistryTenant, 1));
    }

    [Theory]
    [InlineData("classes", "[\"agent\"]")]
    [InlineData("id", "\"other-ui\"")]
    [InlineData("claims", "[\"eventstore:surface\"]")]
    [InlineData("audiences", "[\"eventstore-admin\"]")]
    [InlineData("roles", "[\"admin\"]")]
    [InlineData("scopes", "[\"offline_access\"]")]
    [InlineData("operations", "[\"eventstore:trusted-effect\"]")]
    [InlineData("tokenExchange", "true")]
    [InlineData("standardFlow", "false")]
    [InlineData("pkce", "\"plain\"")]
    [InlineData("redirectUri", "\"http://127.0.0.1/*\"")]
    [InlineData("secret", "\"forbidden\"")]
    public void RegistryDeclarationRejectsConflictingConfiguration(string property, string value)
    {
        var contract = ReadContract();
        var ui = contract["clients"]!.AsArray().Single(c => c!["id"]!.GetValue<string>() == PlatformRealmContract.RegistryUi)!;
        ui[property] = JsonNode.Parse(value);
        Should.Throw<InvalidDataException>(() => PlatformRealmContract.Parse(contract.ToJsonString()));
    }

    [Theory]
    [InlineData(null)]
    [InlineData(false)]
    [InlineData(true)]
    public async Task FoldersProbeAddsOnlyAnOptedInHumanAndKeycloakSecretAsync(bool? enabled)
    {
        using var workspace = new TestRealmWorkspace();
        var plan = FoldersProbePlan(workspace.Path, RealmUrl.Port);
        var builder = CreateFoldersProbeBuilder();
        string password = Convert.ToHexString(RandomNumberGenerator.GetBytes(32)) + """${example}"\é""";
        string settings = System.IO.Path.Combine(workspace.Path, "secrets.json");
        if (enabled is not null)
            File.WriteAllText(settings, new JsonObject
            {
                [PlatformAppModel.FoldersProbeSetting] = true,
                ["Parameters:" + Probe.PasswordParameter] = password,
            }.ToJsonString());
        if (enabled == false) builder.Configuration[PlatformAppModel.FoldersProbeSetting] = "false";
        var selection = PlatformAppModel.SelectFoldersProbe(builder, plan, settings);
        var realm = PlatformLocalRealm.PrepareDevelopment([PreviewDeclarations()[0]], plan.Ports.EventStoreHttp, plan.TenantNamespace,
            operatorGrants: [PlatformOperatorGrant.GlobalAdministrator], foldersProbe: selection);
        var resource = realm.AddResource(builder, workspace.Path);
        var gateway = builder.AddResource(new ProjectResource("eventstore"));
        resource.ConfigureValidator(gateway, builder.Configuration, "hexalith-eventstore", "eventstore");

        string import = File.ReadAllText(System.IO.Path.Combine(workspace.Path, "hexalith-local-realm.json"));
        import.ShouldBe(realm.Import);
        import.Contains(password, StringComparison.Ordinal).ShouldBeFalse();
        var document = JsonNode.Parse(import)!;
        var human = document["users"]!.AsArray().Where(user => user!["serviceAccountClientId"] is null).ToArray();
        var mcp = document["clients"]!.AsArray().Single(client => client!["clientId"]!.GetValue<string>() == "mcpcli")!;
        var parameters = builder.Resources.OfType<ParameterResource>().Where(parameter => parameter.Name == Probe.PasswordParameter).ToArray();
        var keycloakEnvironment = await RealmEnvironmentAsync(builder, resource.Keycloak.Resource, TestContext.Current.CancellationToken);
        var gatewayEnvironment = await RealmEnvironmentAsync(builder, gateway.Resource, TestContext.Current.CancellationToken);
        gatewayEnvironment.Keys.ShouldNotContain(Probe.PasswordEnvironment);
        resource.Credentials.Keys.ShouldNotContain(Probe.Username);
        resource.Credentials.Keys.ShouldNotContain(Probe.PasswordParameter);
        if (enabled != true)
        {
            selection.ShouldBeNull();
            human.ShouldBeEmpty();
            parameters.ShouldBeEmpty();
            keycloakEnvironment.Keys.ShouldNotContain(Probe.PasswordEnvironment);
            keycloakEnvironment.Keys.ShouldNotContain(Probe.ReadOnlyAttributesEnvironment);
            mcp["protocolMappers"]!.AsArray().Count.ShouldBe(2);
            return;
        }

        JsonNode user = human.ShouldHaveSingleItem()!;
        user["username"]!.GetValue<string>().ShouldBe("folders-probe");
        user["groups"]!.AsArray().Select(group => group!.GetValue<string>()).ShouldBe(["/hexalith-synthetic-admission"]);
        user["clientRoles"].ShouldBeNull();
        user["realmRoles"].ShouldBeNull();
        user["credentials"]!.AsArray().ShouldHaveSingleItem()!["value"]!.GetValue<string>().ShouldBe("${" + Probe.PasswordEnvironment + "}");
        var claims = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            ["tenant"] = plan.TenantNamespace, ["domain"] = "folders", ["permission"] = "Hexalith.Folders.Commands.CreateFolder",
        };
        user["attributes"]!.AsObject().Count.ShouldBe(claims.Count);
        foreach (var (suffix, value) in claims)
        {
            string attribute = Probe.AttributePrefix + suffix;
            user["attributes"]![attribute]!.AsArray().ShouldHaveSingleItem()!.GetValue<string>().ShouldBe(value);
            JsonNode mapper = mcp["protocolMappers"]!.AsArray()
                .Single(entry => entry!["config"]!["claim.name"]?.GetValue<string>() == "eventstore:" + suffix)!;
            mapper["protocolMapper"]!.GetValue<string>().ShouldBe("oidc-usermodel-attribute-mapper");
            mapper["config"]!["user.attribute"]!.GetValue<string>().ShouldBe(attribute);
            mapper["config"]!["claim.value"].ShouldBeNull();
        }

        var parameter = parameters.ShouldHaveSingleItem();
        parameter.Secret.ShouldBeTrue();
        parameter.Default.ShouldBeNull();
        keycloakEnvironment[Probe.PasswordEnvironment].ShouldBeSameAs(parameter);
        keycloakEnvironment[Probe.ReadOnlyAttributesEnvironment].ShouldBe(Probe.AttributePrefix + "*");
        string? valueInEnvironment = await parameter.GetValueAsync(TestContext.Current.CancellationToken);
        string.Equals(JsonSerializer.Deserialize<string>("\"" + valueInEnvironment + "\""), password, StringComparison.Ordinal).ShouldBeTrue();
    }

    [Theory]
    [InlineData("file")]
    [InlineData("hosted")]
    [InlineData("works")]
    [InlineData("hosted-run")]
    [InlineData("works-run")]
    [InlineData("individual")]
    [InlineData("production")]
    [InlineData("publish")]
    [InlineData("test")]
    [InlineData("test-batch")]
    [InlineData("candidate")]
    [InlineData("qualification")]
    [InlineData("qualification-binding")]
    [InlineData("fixture")]
    [InlineData("prepared")]
    [InlineData("missing-password")]
    [InlineData("blank-password")]
    public void FoldersProbeRefusesIncompatibleProfileOrMissingPasswordBeforeResources(string scenario)
    {
        var builder = CreateFoldersProbeBuilder(scenario == "production" ? "Production" : "Development", scenario == "publish");
        builder.Configuration[PlatformAppModel.FoldersProbeSetting] = "true";
        builder.Configuration["Parameters:" + Probe.PasswordParameter] = scenario switch
        {
            "missing-password" => string.Empty, "blank-password" => "  ", _ => "fixture-password-not-for-diagnostics",
        };
        var plan = FoldersProbePlan(PlatformTestRepository.Root, RealmUrl.Port);
        var test = new ModuleTestSelection("folders", "probe", "mtp", "test.csproj", "manifest-hash", "entry-hash",
            1, 1, default, default, default, "source");
        plan = scenario switch
        {
            "individual" => plan with { PlatformActiveModule = "folders" },
            "test" => plan with { SelectedTest = test },
            "test-batch" => plan with { SelectedTests = [test] },
            "candidate" => plan with { CandidatePolicy = new CandidatePolicyBinding(plan.RunId, plan.AttemptId, 1, default, default, default) },
            "qualification" => plan with { QualificationOwners = ["folders"] },
            "qualification-binding" => plan with { QualificationOwnersBinding = "qualification-binding" },
            "fixture" => plan with { FixtureProducerBinding = "fixture-binding" },
            "prepared" => plan with { PreparedNativeBuildBinding = "prepared-binding" },
            _ => plan,
        };
        if (scenario is "hosted" or "works")
            builder.Configuration[scenario == "hosted" ? "Platform:Hosted:Enabled" : "Platform:Works:Enabled"] = "true";
        if (scenario is "hosted-run" or "works-run")
            builder.Configuration[scenario == "hosted-run" ? "Platform:Hosted:Enabled" : "Platform:Works:Enabled"] = " true ";

        var failure = Should.Throw<InvalidDataException>(() =>
        {
            if (scenario is "file" or "hosted" or "works") PlatformAppModel.ComposeEntry(builder);
            else PlatformAppModel.ComposeRun(builder, plan, "not-a-real-signing-key", seedProject: null);
        });
        failure.Message.ShouldBe(scenario is "missing-password" or "blank-password"
            ? PlatformAppModel.FoldersProbeCredentialRefusal : PlatformAppModel.FoldersProbeProfileRefusal);
        builder.Resources.ShouldBeEmpty();
    }

    [Fact]
    public void FoldersProbeOptionalLocalSettingsRefuseOnlyWhenTheirInputsAreNeeded()
    {
        using var workspace = new TestRealmWorkspace();
        string settings = System.IO.Path.Combine(workspace.Path, "secrets.json");
        var builder = CreateFoldersProbeBuilder();
        var plan = FoldersProbePlan(workspace.Path, RealmUrl.Port);
        File.WriteAllText(settings, new JsonObject { [PlatformAppModel.FoldersProbeSetting] = true }.ToJsonString());
        Should.Throw<InvalidDataException>(() => PlatformAppModel.SelectFoldersProbe(builder, plan, settings))
            .Message.ShouldBe(PlatformAppModel.FoldersProbeCredentialRefusal);
        Should.Throw<InvalidDataException>(() => PlatformAppModel.SelectFoldersProbe(builder, plan: null, settings))
            .Message.ShouldBe(PlatformAppModel.FoldersProbeProfileRefusal);

        File.WriteAllText(settings, "{\"Parameters:folders-probe-password\": \"not-for-diagnostics\"");
        PlatformAppModel.SelectFoldersProbe(builder, plan: null, settings).ShouldBeNull();
        const string unreadable = "Platform:FoldersProbe:Enabled could not read the local probe settings.";
        Should.Throw<InvalidDataException>(() => PlatformAppModel.SelectFoldersProbe(builder, plan, settings)).Message.ShouldBe(unreadable);

        builder.Configuration[PlatformAppModel.FoldersProbeSetting] = "true";
        Should.Throw<InvalidDataException>(() => PlatformAppModel.SelectFoldersProbe(builder, plan, settings)).Message.ShouldBe(unreadable);
        Should.Throw<InvalidDataException>(() => PlatformAppModel.SelectFoldersProbe(builder, plan: null, settings))
            .Message.ShouldBe(PlatformAppModel.FoldersProbeProfileRefusal);
        builder.Resources.ShouldBeEmpty();
    }

    internal static CompositionRunPlan FoldersProbePlan(string workspace, int port)
    {
        var ports = CompositionPortAllocator.Allocate(1, includeSecondEventStore: false, excludedPorts: new HashSet<int> { port }) with { EventStoreHttp = port };
        return CompositionRunPlanFactory.Create(CompositionRunPlanFactory.NewRunId(), workspace, workspace, ports, [], [],
            platformDeclarationPaths: [System.IO.Path.Combine(PlatformTestRepository.Root, PlatformDeclarationSet.CompleteManifest)],
            platformActiveModule: PlatformDeclarationSet.CompleteModule);
    }

    internal static IDistributedApplicationBuilder CreateFoldersProbeBuilder(string environment = "Development", bool publish = false) =>
        DistributedApplication.CreateBuilder(new DistributedApplicationOptions
        {
            Args = publish ? ["--environment", environment, "--publisher", "manifest"] : ["--environment", environment],
            DisableDashboard = true,
        });

    internal static async Task<Dictionary<string, object>> RealmEnvironmentAsync(IDistributedApplicationBuilder builder,
        IResourceWithEnvironment resource, CancellationToken cancellationToken)
    {
        var context = new EnvironmentCallbackContext(builder.ExecutionContext, resource, cancellationToken: cancellationToken);
        foreach (var annotation in resource.Annotations.OfType<EnvironmentCallbackAnnotation>())
            await annotation.Callback(context);
        return context.EnvironmentVariables;
    }

    internal sealed class TestRealmWorkspace : IDisposable
    {
        internal string Path { get; } = Directory.CreateTempSubdirectory("platform-folders-probe-").FullName;

        public void Dispose() => Directory.Delete(Path, recursive: true);
    }

    [Fact]
    public void GeneratesTheSameImportFromTheSameInputsAndUsesOnlySecretPlaceholders()
    {
        var contract = PlatformRealmContract.Load();
        PlatformModuleDeclaration[] declarations = PreviewDeclarations();
        Dictionary<string, string> secrets = ClientSecrets();
        string first = PlatformLocalRealm.Render(contract, declarations, RealmUrl, SyntheticTenant, secrets);
        string second = PlatformLocalRealm.Render(contract, declarations.Reverse(), RealmUrl, SyntheticTenant,
            secrets.Reverse().ToDictionary(StringComparer.Ordinal));

        second.ShouldBe(first);
        foreach ((string client, string secret) in secrets)
        {
            first.ShouldNotContain(secret);
            first.ShouldContain("${" + PlatformLocalRealm.SecretEnvironmentName(client) + "}");
        }
        first.ShouldNotContain(PlatformTestRepository.Root);
        first.ShouldNotContain("timestamp");

        JsonObject realm = JsonNode.Parse(first)!.AsObject();
        realm["realm"]!.GetValue<string>().ShouldBe("hexalith-local");
        JsonObject attributes = realm["attributes"]!.AsObject();
        attributes["frontendUrl"]!.GetValue<string>().ShouldBe(RealmUrl.GetLeftPart(UriPartial.Authority));
        attributes["syntheticTenantId"]!.GetValue<string>().ShouldBe(SyntheticTenant);
        attributes["platform.surfaceClasses"]!.GetValue<string>().Split(',').ShouldBe(["agent", "service", "ui"]);
        realm["groups"]!.AsArray().Select(group => group!["name"]!.GetValue<string>())
            .ShouldBe(["hexalith-admission", "hexalith-synthetic-admission"]);
        realm["users"]!.AsArray().ShouldAllBe(user => user!["serviceAccountClientId"] != null && user["groups"] == null);
        realm["revokeRefreshToken"]!.GetValue<bool>().ShouldBeTrue();
        realm["refreshTokenMaxReuse"]!.GetValue<int>().ShouldBe(0);
        realm["ssoSessionIdleTimeout"]!.GetValue<int>().ShouldBe(1800);
        realm["ssoSessionMaxLifespan"]!.GetValue<int>().ShouldBe(36000);
        realm["eventsEnabled"]!.GetValue<bool>().ShouldBeTrue();
        realm["adminEventsEnabled"]!.GetValue<bool>().ShouldBeTrue();
        realm["adminEventsDetailsEnabled"]!.GetValue<bool>().ShouldBeTrue();
        realm["clientProfiles"]!["profiles"]![0]!["executors"]!.AsArray()
            .Select(executor => executor!["executor"]!.GetValue<string>())
            .ShouldBe(["platform-require-requester-audience", "downscope-assertion-grant-enforcer", "hexalith-workload-binding-v1"]);
        realm["clientPolicies"]!["policies"]![0]!["enabled"]!.GetValue<bool>().ShouldBeTrue();
        realm["clientScopeMappings"]!["works"]![0]!["roles"]![0]!.GetValue<string>().ShouldBe("invoker");

        JsonArray clients = realm["clients"]!.AsArray();
        clients.Select(client => client!["clientId"]!.GetValue<string>())
            .ShouldBe(["eventstore", "eventstore-admin", "mcpcli", "works"]);
        foreach (JsonNode client in clients.OfType<JsonNode>())
        {
            client["fullScopeAllowed"]!.GetValue<bool>().ShouldBeFalse();
            client["directAccessGrantsEnabled"]!.GetValue<bool>().ShouldBeFalse();
            client["implicitFlowEnabled"]!.GetValue<bool>().ShouldBeFalse();
            client["attributes"]!["oauth2.device.authorization.grant.enabled"]!.GetValue<string>().ShouldBe("false");
            client["attributes"]!["standard.token.exchange.enableRefreshRequestedTokenType"]!.GetValue<string>().ShouldBe("NO");
            JsonNode mapper = client["protocolMappers"]!.AsArray().OfType<JsonNode>()
                .Single(value => value["config"]!["claim.name"]?.GetValue<string>() == RouteCatalogSurfacePolicy.ClaimType);
            mapper["config"]!["claim.value"]!.GetValue<string>()
                .ShouldBe(client["clientId"]!.GetValue<string>() == "mcpcli" ? "agent" : "service");
        }

        JsonNode mcp = clients.Single(client => client!["clientId"]!.GetValue<string>() == "mcpcli")!;
        mcp["publicClient"]!.GetValue<bool>().ShouldBeTrue();
        mcp["standardFlowEnabled"]!.GetValue<bool>().ShouldBeTrue();
        mcp["serviceAccountsEnabled"]!.GetValue<bool>().ShouldBeFalse();
        mcp["optionalClientScopes"]!.AsArray().ShouldBeEmpty();
        mcp["secret"].ShouldBeNull();
        mcp["attributes"]!["pkce.code.challenge.method"]!.GetValue<string>().ShouldBe("S256");
        mcp["redirectUris"]![0]!.GetValue<string>().ShouldBe("http://127.0.0.1/*");
        mcp["protocolMappers"]!.AsArray().Count.ShouldBe(2);
        mcp["protocolMappers"]![1]!["config"]!["included.custom.audience"]!.GetValue<string>().ShouldBe("hexalith-eventstore");
        JsonNode works = clients.Single(client => client!["clientId"]!.GetValue<string>() == "works")!;
        works["attributes"]!["standard.token.exchange.enabled"]!.GetValue<string>().ShouldBe("false");
        works["attributes"]!["hexalith.workload-binding.grants"]!.GetValue<string>().ShouldBe("${HEXALITH_LOCAL_REALM_BINDINGS_WORKS}");
        JsonNode gateway = clients.Single(client => client!["clientId"]!.GetValue<string>() == "eventstore")!;
        gateway["attributes"]!["standard.token.exchange.enabled"]!.GetValue<string>().ShouldBe("true");
        gateway["attributes"]!["hexalith.workload-binding.grants"].ShouldBeNull();
        JsonNode admin = clients.Single(client => client!["clientId"]!.GetValue<string>() == "eventstore-admin")!;
        admin["attributes"]!["standard.token.exchange.enabled"]!.GetValue<string>().ShouldBe("false");
    }

    [Theory]
    [InlineData("scopes", "[\"offline_access\"]", "offline_access")]
    [InlineData("fullScopeAllowed", "true", "fullScopeAllowed=false")]
    [InlineData("classes", "[]", "exactly one class")]
    [InlineData("classes", "[\"agent\",\"ui\"]", "exactly one class")]
    [InlineData("classes", "[\"unknown\"]", "unknown class")]
    [InlineData("classes", "[\"Invalid Class\"]", "unknown class")]
    [InlineData("claims", "[\"eventstore:surface\",\"eventstore:unknown\"]", "unknown claim")]
    [InlineData("claims", "[\"Invalid Claim\"]", "unknown claim")]
    [InlineData("audiences", "[\"realm-management\"]", "admin audience")]
    [InlineData("audiences", "[\"eventstore-admin\"]", "admin audience")]
    [InlineData("audiences", "[\"eventstore/admin\"]", "admin audience")]
    public void RejectsInvalidClientContractsByClientAndRule(string property, string replacement, string rule)
    {
        string path = Path.Combine(PlatformTestRepository.Root, "src", "Hexalith.Platform.Composition", "Declarations", "realm-contract.v1.json");
        var json = JsonNode.Parse(File.ReadAllText(path))!.AsObject();
        JsonNode mcp = json["clients"]!.AsArray().Single(node => node!["id"]!.GetValue<string>() == "mcpcli")!;
        mcp[property] = JsonNode.Parse(replacement);
        InvalidDataException error = Should.Throw<InvalidDataException>(() => PlatformRealmContract.Parse(json.ToJsonString()));
        error.Message.ShouldContain("mcpcli");
        error.Message.ShouldContain(rule);
    }

    [Theory]
    [InlineData("eventstore", "[\"offline_access\"]")]
    [InlineData("works", "[\"offline_access\"]")]
    [InlineData("mcpcli", "[\"profile\"]")]
    public void RejectsOptionalScopesThatV1DoesNotDefine(string client, string scopes)
    {
        JsonNode contract = ReadContract();
        contract["clients"]!.AsArray().Single(node => node!["id"]!.GetValue<string>() == client)!["scopes"] = JsonNode.Parse(scopes);
        InvalidDataException error = Should.Throw<InvalidDataException>(() => PlatformRealmContract.Parse(contract.ToJsonString()));
        error.Message.ShouldContain("'" + client + "'");
        error.Message.ShouldContain("optional scope");
    }

    [Theory]
    [InlineData("tokenExchange", "true")]
    [InlineData("audiences", "[\"eventstore\",\"works\"]")]
    [InlineData("boundOperations", "[\"eventstore:command-status\",\"eventstore:command-submit\"]")]
    [InlineData("boundOperations", "[\"eventstore:command-status\",\"eventstore:command-submit\",\"eventstore:stream-read\",\"eventstore:trusted-effect\"]")]
    [InlineData("boundOperations", null)]
    [InlineData("operations", "[\"eventstore:command-status\",\"eventstore:command-submit\",\"eventstore:stream-read\"]")]
    [InlineData("operations", "[\"eventstore:command-status\",\"eventstore:command-submit\",\"eventstore:stream-read\",\"eventstore:trusted-effect\",\"domain-service:process\"]")]
    public void RejectsWorksClientBeyondItsBoundGatewayGrant(string property, string? replacement)
    {
        JsonNode contract = ReadContract();
        JsonObject works = contract["clients"]!.AsArray().Single(node => node!["id"]!.GetValue<string>() == "works")!.AsObject();
        if (replacement is null)
        {
            works.Remove(property).ShouldBeTrue();
        }
        else
        {
            works[property] = JsonNode.Parse(replacement);
        }

        InvalidDataException error = Should.Throw<InvalidDataException>(() => PlatformRealmContract.Parse(contract.ToJsonString()));
        error.Message.ShouldContain("'works'");
        error.Message.ShouldContain("only the three bound gateway operations and unbound trusted-effect, with token exchange disabled");
    }

    [Theory]
    [InlineData("Retained-Tenant")]
    [InlineData("system")]
    [InlineData("SYSTEM")]
    [InlineData("-leading-hyphen")]
    [InlineData("tenant_underscore")]
    [InlineData("")]
    public void RejectsNonCanonicalOrReservedSyntheticTenant(string tenant)
    {
        Should.Throw<ArgumentException>(() => PlatformLocalRealm.Render(PlatformRealmContract.Load(), PreviewDeclarations(),
            RealmUrl, tenant, ClientSecrets())).ParamName.ShouldBe("syntheticTenantId");
        Should.Throw<ArgumentException>(() => PlatformLocalRealm.PrepareWorksPreview(PreviewDeclarations()[0].Source, RealmUrl.Port, tenant))
            .ParamName.ShouldBe("syntheticTenantId");
    }

    [Theory]
    [InlineData("account")]
    [InlineData("account-console")]
    [InlineData("admin-cli")]
    [InlineData("broker")]
    [InlineData("realm-management")]
    [InlineData("security-admin-console")]
    public void RejectsBuiltInKeycloakClientIds(string reserved)
    {
        JsonNode contract = ReadContract();
        contract["clients"]![0]!["id"] = reserved;
        InvalidDataException error = Should.Throw<InvalidDataException>(() => PlatformRealmContract.Parse(contract.ToJsonString()));
        error.Message.ShouldContain(reserved);
        error.Message.ShouldContain("reserved Keycloak client id");
    }

    [Fact]
    public void RejectsRefreshTokenReuseThroughTheSchema()
    {
        JsonNode contract = ReadContract();
        contract["refresh"]!["maxReuse"] = 1;

        Should.Throw<InvalidDataException>(() => PlatformRealmContract.Parse(contract.ToJsonString()))
            .Message.ShouldContain("does not satisfy the v1 schema");
    }

    [Theory]
    [InlineData("unknown", "unknown service audience")]
    [InlineData("eventstore", "declared audience")]
    public void RejectsUndeclaredServiceAudience(string audience, string rule)
    {
        JsonNode contract = ReadContract();
        JsonNode admin = contract["clients"]!.AsArray().Single(node => node!["id"]!.GetValue<string>() == "eventstore-admin")!;
        admin["audiences"]!.AsArray().Add(audience);
        InvalidDataException error = Should.Throw<InvalidDataException>(() => PlatformLocalRealm.Render(
            PlatformRealmContract.Parse(contract.ToJsonString()), PreviewDeclarations(), RealmUrl, SyntheticTenant, ClientSecrets()));
        error.Message.ShouldContain("eventstore-admin");
        error.Message.ShouldContain(rule);
    }

    [Fact]
    public void OnlySelectsServiceClientsWithDeclaredApplicationPrincipals()
    {
        PlatformModuleDeclaration[] declarations = PreviewDeclarations();
        string rendered = PlatformLocalRealm.Render(PlatformRealmContract.Load(), [declarations[0]], RealmUrl, SyntheticTenant,
            new Dictionary<string, string> { ["eventstore"] = ClientSecrets()["eventstore"] });
        JsonArray clients = JsonNode.Parse(rendered)!["clients"]!.AsArray();
        clients.Select(client => client!["clientId"]!.GetValue<string>()).ShouldBe(["eventstore", "mcpcli"]);
    }

    [Theory]
    [InlineData("audience", "\"different-audience\"")]
    [InlineData("roles", "[\"different-role\"]")]
    [InlineData("claims", "[\"eventstore:domain\"]")]
    public void RejectsIncompatibleSelectedPrincipal(string property, string value)
    {
        PlatformModuleDeclaration[] declarations = PreviewDeclarations();
        var changed = JsonNode.Parse(declarations[0].Declaration.GetRawText())!;
        changed["integration"]!["identityNeeds"]![0]![property] = JsonNode.Parse(value);
        var incompatible = new PlatformModuleDeclaration(declarations[0].Source, JsonSerializer.SerializeToElement(changed));
        Should.Throw<InvalidDataException>(() => PlatformLocalRealm.Render(PlatformRealmContract.Load(), [incompatible], RealmUrl, SyntheticTenant,
            new Dictionary<string, string> { ["eventstore"] = ClientSecrets()["eventstore"] }))
            .Message.ShouldContain("eventstore/gateway-workload");
    }

    [Theory]
    [InlineData(true, "schema")]
    [InlineData(false, "/modules/0/integration/identityNeeds/0/roles")]
    public void PreviewRefusesInvalidOwnerManifest(bool omitSchema, string field)
    {
        JsonObject manifest = JsonNode.Parse(File.ReadAllText(PreviewDeclarations()[0].Source))!.AsObject();
        if (omitSchema)
            manifest.Remove("schema");
        else
            manifest["modules"]![0]!["integration"]!["identityNeeds"]![0]!["roles"] = "invoker";

        DirectoryInfo directory = Directory.CreateTempSubdirectory("platform-realm-owner-");
        try
        {
            string path = Path.Combine(directory.FullName, "hexalith.module-manifest.v2.json");
            File.WriteAllText(path, manifest.ToJsonString());
            var failure = Should.Throw<InvalidDataException>(() => PlatformLocalRealm.PrepareWorksPreview(path, RealmUrl.Port, SyntheticTenant));
            failure.Message.ShouldContain(path);
            failure.Message.ShouldContain("violates the v2 schema");
            failure.Message.ShouldContain(field);
        }
        finally
        {
            directory.Delete(recursive: true);
        }
    }

    [Fact]
    public void RejectsDirectPrincipalWhoseReceiverIsOutsideTheSelection()
    {
        PlatformModuleDeclaration[] declarations = PreviewDeclarations();
        JsonNode preview = JsonNode.Parse(declarations[1].Declaration.GetRawText())!;
        JsonArray principals = preview["integration"]!["identityNeeds"]!.AsArray();
        principals.Remove(principals.Single(principal => principal!["name"]!.GetValue<string>() == "works-workload"));
        var adminOnly = new PlatformModuleDeclaration(declarations[1].Source, JsonSerializer.SerializeToElement(preview));
        var secrets = ClientSecrets();
        secrets.Remove("works");

        Should.Throw<InvalidDataException>(() => PlatformLocalRealm.Render(PlatformRealmContract.Load(),
            [declarations[0], adminOnly], RealmUrl, SyntheticTenant, secrets))
            .Message.ShouldContain("Realm client 'eventstore-admin' requires selected audience 'works'");
    }

    [Fact]
    public void BothWorkloadGrantsAndTheSignerHaveBoundedDeadlines()
    {
        var now = new DateTimeOffset(2026, 11, 24, 12, 30, 0, TimeSpan.Zero);
        var prepared = PlatformLocalRealm.PrepareWorksPreview(PreviewDeclarations()[0].Source, RealmUrl.Port, SyntheticTenant);
        IReadOnlyDictionary<string, string> environment = prepared.WorkloadBindingEnvironment(now);
        string encodedGrants = environment["HEXALITH_LOCAL_REALM_BINDINGS_WORKS"];
        using JsonDocument grants = JsonDocument.Parse(JsonSerializer.Deserialize<string>('"' + encodedGrants + '"').ShouldNotBeNull());

        grants.RootElement.EnumerateArray().Select(grant => grant.GetProperty("grantId").GetString())
            .ShouldBe(["works-bound-gateway", "works-trusted-effect"]);
        foreach (JsonElement grant in grants.RootElement.EnumerateArray())
        {
            grant.GetProperty("notBefore").GetInt64().ShouldBe(now.AddMinutes(-1).ToUnixTimeSeconds());
            grant.GetProperty("expiresAt").GetInt64().ShouldBe(now.AddDays(1).ToUnixTimeSeconds());
            grant.GetProperty("clientId").GetString().ShouldBe("works");
            grant.GetProperty("workload").GetString().ShouldBe("works");
            grant.GetProperty("audience").GetString().ShouldBe("eventstore");
            grant.GetProperty("revision").GetInt32().ShouldBe(1);
            grant.GetProperty("allowQueryAuthorityDigest").GetBoolean().ShouldBeFalse();
            grant.GetProperty("revoked").GetBoolean().ShouldBeFalse();
        }

        // The tenant-bound grant carries exactly the three gateway operations; trusted-effect stays unbound and separate.
        JsonElement bound = grants.RootElement[0];
        bound.GetProperty("operations").EnumerateArray().Select(operation => operation.GetString())
            .ShouldBe(["eventstore:command-status", "eventstore:command-submit", "eventstore:stream-read"]);
        bound.GetProperty("allowUnbound").GetBoolean().ShouldBeFalse();
        bound.GetProperty("bindings").EnumerateObject().Select(binding => binding.Name)
            .ShouldBe(["eventstore:bound-tenant", "eventstore:bound-domain"]);
        bound.GetProperty("bindings").GetProperty("eventstore:bound-tenant").EnumerateArray().Select(value => value.GetString())
            .ShouldBe([SyntheticTenant]);
        bound.GetProperty("bindings").GetProperty("eventstore:bound-domain").EnumerateArray().Select(value => value.GetString())
            .ShouldBe(["work", "work-tree"]);
        JsonElement trustedEffect = grants.RootElement[1];
        trustedEffect.GetProperty("operations").EnumerateArray().Select(operation => operation.GetString())
            .ShouldBe(["eventstore:trusted-effect"]);
        trustedEffect.GetProperty("allowUnbound").GetBoolean().ShouldBeTrue();
        trustedEffect.GetProperty("bindings").EnumerateObject().ShouldBeEmpty();
        long.Parse(environment["HEXALITH_LOCAL_REALM_BINDING_SIGNER_END"], CultureInfo.InvariantCulture)
            .ShouldBe(now.AddDays(1).ToUnixTimeSeconds());
    }

    [Fact]
    public void RejectsMissingOrExtraSecretBindings()
    {
        var contract = PlatformRealmContract.Load();
        PlatformModuleDeclaration[] declarations = PreviewDeclarations();
        Dictionary<string, string> secrets = ClientSecrets();
        secrets.Remove("works").ShouldBeTrue();
        Should.Throw<ArgumentException>(() => PlatformLocalRealm.Render(contract, declarations, RealmUrl, SyntheticTenant, secrets))
            .Message.ShouldContain("works");
        secrets = ClientSecrets();
        secrets.Add("mcpcli", new string('D', 32));
        Should.Throw<ArgumentException>(() => PlatformLocalRealm.Render(contract, declarations, RealmUrl, SyntheticTenant, secrets));
    }

    internal static PlatformModuleDeclaration[] PreviewDeclarations()
    {
        string path = Path.Combine(PlatformTestRepository.Root, "src", "Hexalith.Platform.Composition", "Declarations", "eventstore.json");
        using JsonDocument document = JsonDocument.Parse(File.ReadAllText(path));
        return [
            new(path, document.RootElement.GetProperty("modules")[0].Clone()),
            new("works-preview-principals.json", PlatformRealmContract.ReadWorksPreviewPrincipals()),
        ];
    }

    internal static Dictionary<string, string> ClientSecrets() => new(StringComparer.Ordinal)
    {
        ["eventstore"] = new string('A', 48),
        ["eventstore-admin"] = new string('B', 48),
        ["works"] = new string('C', 48),
    };

    private static JsonNode ReadContract() => JsonNode.Parse(File.ReadAllText(Path.Combine(PlatformTestRepository.Root,
        "src", "Hexalith.Platform.Composition", "Declarations", "realm-contract.v1.json")))!;
}
