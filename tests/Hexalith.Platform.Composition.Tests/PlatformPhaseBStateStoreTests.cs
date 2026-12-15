namespace Hexalith.Platform.Composition.Tests;

using System.Text.Json;
using System.Text.Json.Nodes;
using Aspire.Hosting;
using Aspire.Hosting.ApplicationModel;
using Hexalith.Builds.Tooling.Manifest;
using Shouldly;

public sealed class PlatformPhaseBStateStoreTests
{
    private static string Root => PlatformTestRepository.Root;
    private static string Fixture => Path.Combine(Root, "eng", "helm-qualification", "fixtures", "phase-b.synthetic.json");

    [Fact]
    public void HostedGraphUsesOnlyTheDeclaredPhaseBStateBindings()
    {
        JsonElement graph = PlatformHostedPublishing.DescribePhaseB([Fixture]);
        graph.GetProperty("stateStoreProfile").GetString().ShouldBe(PlatformPhaseBState.Profile);
        var state = graph.GetProperty("capabilities").EnumerateArray().Where(capability => capability.GetProperty("kind").GetString() == "state")
            .ToDictionary(capability => capability.GetProperty("name").GetString()!, capability =>
                capability.GetProperty("consumers").EnumerateArray().Select(consumer => consumer.GetString()).ToArray());
        state.Keys.Order(StringComparer.Ordinal).ShouldBe(["operational-statestore", "statestore", "tenants-statestore"]);
        state["statestore"].ShouldBe(["eventstore"]);
        state["operational-statestore"].ShouldBe(["eventstore", "eventstore-admin"]);
        state["tenants-statestore"].ShouldBe(["tenants"]);

        JsonElement gateway = Workload(graph, "eventstore").GetProperty("environment");
        gateway.GetProperty("EventStore__CommandStatus__StateStoreName").GetString().ShouldBe("operational-statestore");
        gateway.GetProperty("EventStore__Projections__CheckpointStateStoreName").GetString().ShouldBe("operational-statestore");
        gateway.GetProperty("EventStore__Projections__ReadModelStateStoreName").GetString().ShouldBe("operational-statestore");
        var admin = Workload(graph, "eventstore-admin");
        admin.GetProperty("environment").EnumerateObject().Select(property => property.Name).ShouldBe(["AdminServer__StateStoreName"]);
        admin.GetProperty("inputs").GetArrayLength().ShouldBe(0);
        Workload(graph, "tenants").GetProperty("environment").GetProperty("EventStore__DataProtection__StateStoreName")
            .GetString().ShouldBe("tenants-statestore");
        Workload(graph, "tenants").GetProperty("environment").GetProperty("EventStore__DataProtection__PersistToStateStore")
            .GetString().ShouldBe("true");
        gateway.TryGetProperty("EventStore__DataProtection__PersistToStateStore", out _).ShouldBeFalse();
        Workload(graph, "tenants-api").GetProperty("environment").EnumerateObject().ShouldBeEmpty();
    }

    [Fact]
    public void LegacyGraphContinuesToUseTheSharedStore()
    {
        JsonElement graph = PlatformHostedPublishing.Describe(PlatformApplicationGraph.Resolve(ReadDeclarations()));
        graph.TryGetProperty("stateStoreProfile", out _).ShouldBeFalse();
        graph.TryGetProperty("phaseBState", out _).ShouldBeFalse();
        Workload(graph, "eventstore").GetProperty("environment").GetProperty("EventStore__CommandStatus__StateStoreName")
            .GetString().ShouldBe("statestore");
        Workload(graph, "tenants").GetProperty("environment").GetProperty("EventStore__DataProtection__StateStoreName")
            .GetString().ShouldBe("statestore");
    }

    [Theory]
    [InlineData("missing-binding", "missing declared state bindings")]
    [InlineData("duplicate-binding", "declared more than once")]
    [InlineData("admin-in-actor-app-binding", "no disposition")]
    [InlineData("tenants-api-access", "no disposition")]
    [InlineData("extra-state-role", "no disposition")]
    [InlineData("extra-state-input", "no disposition")]
    [InlineData("tenants-persistence-wrong-owner", "no disposition")]
    [InlineData("wrong-recovery-class", "no disposition")]
    [InlineData("missing-admin", "requires selected workload")]
    public void RefusesStateAccessWithoutAnExactDisposition(string scenario, string refusal)
    {
        var declarations = ReadDeclarations(modules =>
        {
            JsonNode eventStore = modules[0]!;
            JsonArray eventStoreBindings = eventStore["runtime"]!["dapr"]!.AsArray();
            JsonArray tenantsBindings = modules[1]!["runtime"]!["dapr"]!.AsArray();
            switch (scenario)
            {
                case "missing-binding":
                    eventStoreBindings.RemoveAt(3);
                    break;
                case "duplicate-binding":
                    eventStoreBindings.Add(eventStoreBindings[0]!.DeepClone());
                    break;
                case "admin-in-actor-app-binding":
                    eventStoreBindings[0]!["servers"]!.AsArray().Add("admin");
                    break;
                case "tenants-api-access":
                    tenantsBindings[0]!["servers"]!.AsArray().Add("api");
                    break;
                case "extra-state-role":
                    tenantsBindings[0]!["role"] = "telemetry-state";
                    break;
                case "extra-state-input":
                    eventStore["runtime"]!["extensions"]![0]!["configurationInputs"]!.AsArray().Add(JsonNode.Parse("""
                        {"key":"Unrelated:StateStoreName","source":"configuration","reference":"extra"}
                        """));
                    break;
                case "tenants-persistence-wrong-owner":
                    eventStore["runtime"]!["extensions"]![0]!["configurationInputs"]!.AsArray()
                        .Add(modules[1]!["runtime"]!["extensions"]![0]!["configurationInputs"]![0]!.DeepClone());
                    break;
                case "wrong-recovery-class":
                    tenantsBindings[0]!["recoveryClass"] = "rebuild-only";
                    break;
                case "missing-admin":
                    eventStore["identity"]!["servers"]![1]!["enabled"] = false;
                    break;
                default:
                    throw new ArgumentOutOfRangeException(nameof(scenario));
            }
        });
        Should.Throw<InvalidDataException>(() => PlatformApplicationGraph.ResolvePhaseB(declarations)).Message.ShouldContain(refusal);
    }

    [Fact]
    public void HostedPublishEntrySelectsTheSamePhaseBGraph()
    {
        DirectoryInfo directory = Directory.CreateTempSubdirectory("platform-phase-b-");
        try
        {
            string path = Path.Combine(directory.FullName, "graph.json");
            IDistributedApplicationBuilder builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions
            {
                Args = ["--operation", "publish", "--step", "publish"],
                ProjectDirectory = Root, AssemblyName = typeof(PlatformAppModel).Assembly.GetName().Name, DisableDashboard = true,
            });
            builder.Configuration["Platform:Hosted:Enabled"] = "true";
            builder.Configuration["Platform:Hosted:StateStoreProfile"] = PlatformPhaseBState.Profile;
            builder.Configuration["Platform:Hosted:DeclarationPaths:0"] = Fixture;
            builder.Configuration["Platform:Hosted:GraphPath"] = path;
            PlatformAppModel.ComposeEntry(builder);
            using JsonDocument exported = JsonDocument.Parse(File.ReadAllText(path));
            JsonElement.DeepEquals(exported.RootElement, PlatformHostedPublishing.DescribePhaseB([Fixture])).ShouldBeTrue();
            builder.Resources.OfType<ContainerResource>().Select(resource => resource.Name).Order(StringComparer.Ordinal)
                .ShouldBe(["eventstore", "eventstore-admin", "tenants", "tenants-api"]);
        }
        finally
        {
            directory.Delete(recursive: true);
        }
    }

    private static JsonElement Workload(JsonElement graph, string appId) => graph.GetProperty("workloads").EnumerateArray()
        .Single(workload => workload.GetProperty("appId").GetString() == appId);

    private static PlatformModuleDeclaration[] ReadDeclarations(Action<JsonArray>? change = null)
    {
        JsonArray modules = JsonNode.Parse(File.ReadAllText(Fixture))!["modules"]!.AsArray();
        change?.Invoke(modules);
        return modules.Select(module => new PlatformModuleDeclaration(Fixture, JsonSerializer.SerializeToElement(module))).ToArray();
    }
}
