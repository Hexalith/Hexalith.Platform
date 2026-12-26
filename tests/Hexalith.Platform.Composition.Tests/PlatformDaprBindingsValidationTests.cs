namespace Hexalith.Platform.Composition.Tests;

using System.Text.Json;
using System.Text.Json.Nodes;
using Hexalith.Builds.Tooling.Manifest;
using Shouldly;

public sealed class PlatformDaprBindingsValidationTests
{
    private static string Root => PlatformTestRepository.Root;
    private static string ReferenceComponentsDirectory => Path.Combine(Root, "DaprComponents", "reference");

    private static PlatformModuleDeclaration CreateDeclaration(
        string source = "tests/synthetic/module.json",
        Action<JsonObject>? mutate = null)
    {
        JsonObject root = JsonNode.Parse("""
            {
              "identity": {
                "moduleId": "sample",
                "servers": [
                  { "id": "api", "appId": "sample-api", "resourceId": "sample-api", "enabled": true, "required": true },
                  { "id": "optional", "appId": "sample-optional", "resourceId": "sample-optional", "enabled": false, "required": false }
                ],
                "dependencies": []
              },
              "runtime": {
                "dapr": [
                  { "role": "events", "capability": "pubsub", "recoveryClass": "rebuild-only", "configurationKey": "Dapr:Events", "servers": ["api"] },
                  { "role": "state", "capability": "state", "recoveryClass": "authoritative-restore", "configurationKey": "Dapr:State", "servers": ["api"] }
                ],
                "extensions": [],
                "resources": []
              },
              "surfaces": {
                "interfaces": [
                  {
                    "name": "sample-http",
                    "server": "api",
                    "protocol": "http",
                    "routePrefix": "/api/v1",
                    "exposure": "internal-only",
                    "surfaceClass": "service",
                    "authorization": { "policy": "internal", "permissions": [] },
                    "callers": ["eventstore"],
                    "operations": [],
                    "invocationRules": [
                      { "caller": "eventstore", "path": "/api/v1/items", "verbs": ["POST"] }
                    ]
                  }
                ]
              },
              "integration": {
                "topics": [
                  {
                    "name": "sample-events",
                    "role": "events",
                    "deadLetter": { "strategy": "none" },
                    "subscription": { "server": "api", "route": "/events/sample" }
                  }
                ],
                "secrets": [],
                "dynamicSecretNamespaces": [],
                "identityNeeds": [],
                "egress": [],
                "providers": [],
                "workers": []
              }
            }
            """)!.AsObject();
        mutate?.Invoke(root);
        return new PlatformModuleDeclaration(source, JsonSerializer.SerializeToElement(root));
    }

    private static IReadOnlyList<PlatformModuleDeclaration> LoadManifestModules(string filePath)
    {
        using JsonDocument document = JsonDocument.Parse(File.ReadAllText(filePath));
        if (!document.RootElement.TryGetProperty("modules", out JsonElement modules) || modules.ValueKind != JsonValueKind.Array)
            return [];
        string source = Path.GetRelativePath(Root, filePath).Replace('\\', '/');
        return modules.EnumerateArray().Select(module => new PlatformModuleDeclaration(source, module.Clone())).ToArray();
    }

    [Fact]
    public void CommittedRealDeclarationsResolveAndRenderCleanly()
    {
        List<string> candidatePaths = [];
        candidatePaths.AddRange(Directory.GetFiles(Path.Combine(Root, "src", "Hexalith.Platform.Composition", "Declarations"), "*.json").Order(StringComparer.Ordinal));
        foreach (string ownerDirectory in Directory.GetDirectories(Path.Combine(Root, "references")).Order(StringComparer.Ordinal))
        {
            string manifest = Path.Combine(ownerDirectory, "module", "hexalith.module-manifest.v2.json");
            if (File.Exists(manifest)) candidatePaths.Add(manifest);
        }
        candidatePaths.Add(Path.Combine(Root, "eng", "timesheets-deployment", "hexalith.module-manifest.v2.json"));
        candidatePaths.AddRange(Directory.GetFiles(Path.Combine(Root, "tests", "Hexalith.Platform.Composition.Tests", "Fixtures"), "*.json").Order(StringComparer.Ordinal));

        int checkedManifests = 0;
        foreach (string path in candidatePaths)
        {
            IReadOnlyList<PlatformModuleDeclaration> modules = LoadManifestModules(path);
            if (modules.Count == 0) continue;
            checkedManifests++;
            PlatformDaprBindings bindings = PlatformDaprBindings.Resolve(modules);
            IReadOnlyDictionary<string, string> rendered = bindings.Render(ReferenceComponentsDirectory, 16379, 16380, "/unused", null);
            rendered.ShouldNotBeNull();
        }
        checkedManifests.ShouldBeGreaterThan(10);

        PlatformModuleDeclaration[] snapshotCohort = Directory
            .GetFiles(Path.Combine(Root, "src", "Hexalith.Platform.Composition", "Declarations"), "*.json")
            .Order(StringComparer.Ordinal)
            .SelectMany(LoadManifestModules)
            .ToArray();
        PlatformDaprBindings cohortBindings = PlatformDaprBindings.Resolve(snapshotCohort);
        IReadOnlyDictionary<string, string> cohortFiles = cohortBindings.Render(ReferenceComponentsDirectory, 16379, 16380, "/unused", null);
        cohortFiles.Keys.ShouldContain("pubsub.yaml");
        cohortFiles.Keys.ShouldContain("accesscontrol.eventstore.yaml");
        JsonElement[] subscriptions = cohortFiles
            .Where(file => file.Key.StartsWith("subscription.", StringComparison.Ordinal))
            .Select(file => JsonSerializer.Deserialize<JsonElement>(file.Value))
            .ToArray();
        subscriptions.ShouldContain(sub =>
            sub.GetProperty("scopes")[0].GetString() == "conversation"
            && sub.GetProperty("spec").GetProperty("topic").GetString() == "tenants.events"
            && sub.GetProperty("spec").GetProperty("deadLetterTopic").GetString() == "tenants-dead-letter");
        // EventStore still publishes domain events. Projection notifications use direct delivery.
        var gateway = cohortBindings.Environment("eventstore", "gateway");
        gateway["EventStore__Publisher__PubSubName"].ShouldBe(PlatformDaprBindings.Name("pubsub", "events"));
        gateway.ShouldNotContainKey("EventStore__ProjectionChanges__PubSubName");
        subscriptions.ShouldNotContain(sub => sub.GetProperty("spec").GetProperty("topic").GetString() == "*.*.projection-changed");
        subscriptions.ShouldNotContain(sub =>
            sub.GetProperty("scopes").EnumerateArray().Any(scope => scope.GetString() == "eventstore")
            && sub.GetProperty("spec").GetProperty("routes").GetProperty("default").GetString() == "/projections/changed");
    }

    [Fact]
    public void AllAllowListedHttpInvocationVerbsResolveCleanly()
    {
        string[] allAllowed = ["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"];
        PlatformModuleDeclaration module = CreateDeclaration(mutate: root =>
        {
            root["surfaces"]!["interfaces"]![0]!["invocationRules"]![0]!["verbs"] = JsonSerializer.SerializeToNode(allAllowed);
        });

        PlatformDaprBindings bindings = PlatformDaprBindings.Resolve([module]);
        JsonElement acl = bindings.AccessControl("sample-api", "default", "public");
        string[] renderedVerbs = acl.GetProperty("policies")[0].GetProperty("operations")[0].GetProperty("httpVerb")
            .EnumerateArray().Select(v => v.GetString()!).ToArray();
        renderedVerbs.ShouldBe(allAllowed.Order(StringComparer.Ordinal).ToArray());
    }

    [Theory]
    [InlineData("missing", null)]
    [InlineData("non-array-string", "\"POST\"")]
    [InlineData("non-array-null", "null")]
    [InlineData("empty-array", "[]")]
    [InlineData("empty-string", "[\"\"]")]
    [InlineData("whitespace-string", "[\"   \"]")]
    [InlineData("wildcard", "[\"*\"]")]
    [InlineData("lowercase", "[\"get\"]")]
    [InlineData("non-allowlisted", "[\"TRACE\"]")]
    [InlineData("duplicate", "[\"POST\", \"POST\"]")]
    [InlineData("non-string-item", "[123]")]
    public void InvalidInvocationVerbsFailClosed(string caseName, string? verbsJson)
    {
        PlatformModuleDeclaration module = CreateDeclaration(
            source: $"tests/verbs/{caseName}.json",
            mutate: root =>
            {
                JsonObject rule = root["surfaces"]!["interfaces"]![0]!["invocationRules"]![0]!.AsObject();
                if (verbsJson is null) rule.Remove("verbs");
                else rule["verbs"] = JsonNode.Parse(verbsJson);
            });

        InvalidDataException failure = Should.Throw<InvalidDataException>(() => PlatformDaprBindings.Resolve([module]));
        failure.Message.ShouldContain(module.Source);
        failure.Message.ShouldContain("surfaces.interfaces.invocationRules.verbs");
    }

    [Theory]
    [InlineData("missing", null)]
    [InlineData("null", "null")]
    [InlineData("empty", "\"\"")]
    [InlineData("whitespace", "\"   \"")]
    [InlineData("non-string", "42")]
    public void InvalidInvocationRuleCallerFailsClosed(string caseName, string? callerJson)
    {
        PlatformModuleDeclaration module = CreateDeclaration(
            source: $"tests/caller/{caseName}.json",
            mutate: root =>
            {
                JsonObject rule = root["surfaces"]!["interfaces"]![0]!["invocationRules"]![0]!.AsObject();
                if (callerJson is null) rule.Remove("caller");
                else rule["caller"] = JsonNode.Parse(callerJson);
            });

        InvalidDataException failure = Should.Throw<InvalidDataException>(() => PlatformDaprBindings.Resolve([module]));
        failure.Message.ShouldContain(module.Source);
        failure.Message.ShouldContain("surfaces.interfaces.invocationRules.caller");
    }

    [Theory]
    [InlineData("missing", null)]
    [InlineData("null", "null")]
    [InlineData("empty", "\"\"")]
    [InlineData("whitespace", "\"   \"")]
    [InlineData("unrooted", "\"api/v1/items\"")]
    [InlineData("wildcard", "\"/api/v1/*\"")]
    [InlineData("open-brace", "\"/api/v1/{id}\"")]
    [InlineData("close-brace", "\"/api/v1/id}\"")]
    [InlineData("embedded-space", "\"/api/v1/my items\"")]
    public void InvalidInvocationRulePathFailsClosed(string caseName, string? pathJson)
    {
        PlatformModuleDeclaration module = CreateDeclaration(
            source: $"tests/path/{caseName}.json",
            mutate: root =>
            {
                JsonObject rule = root["surfaces"]!["interfaces"]![0]!["invocationRules"]![0]!.AsObject();
                if (pathJson is null) rule.Remove("path");
                else rule["path"] = JsonNode.Parse(pathJson);
            });

        InvalidDataException failure = Should.Throw<InvalidDataException>(() => PlatformDaprBindings.Resolve([module]));
        failure.Message.ShouldContain(module.Source);
        failure.Message.ShouldContain("surfaces.interfaces.invocationRules.path");
    }

    [Theory]
    [InlineData(true, "missing-object", null, "integration.topics.deadLetter.strategy")]
    [InlineData(false, "missing-object", null, "integration.topics.deadLetter.strategy")]
    [InlineData(true, "non-object", "\"none\"", "integration.topics.deadLetter.strategy")]
    [InlineData(false, "non-object", "\"none\"", "integration.topics.deadLetter.strategy")]
    [InlineData(true, "missing-strategy", "{}", "integration.topics.deadLetter.strategy")]
    [InlineData(false, "missing-strategy", "{}", "integration.topics.deadLetter.strategy")]
    [InlineData(true, "empty-strategy", "{\"strategy\":\"\"}", "integration.topics.deadLetter.strategy")]
    [InlineData(false, "empty-strategy", "{\"strategy\":\"\"}", "integration.topics.deadLetter.strategy")]
    [InlineData(true, "drop-strategy", "{\"strategy\":\"drop\"}", "integration.topics.deadLetter.strategy")]
    [InlineData(false, "drop-strategy", "{\"strategy\":\"drop\"}", "integration.topics.deadLetter.strategy")]
    [InlineData(true, "retry-strategy", "{\"strategy\":\"retry\"}", "integration.topics.deadLetter.strategy")]
    [InlineData(false, "retry-strategy", "{\"strategy\":\"retry\"}", "integration.topics.deadLetter.strategy")]
    [InlineData(true, "uppercase-strategy", "{\"strategy\":\"TOPIC\",\"topic\":\"dlq\"}", "integration.topics.deadLetter.strategy")]
    [InlineData(false, "uppercase-strategy", "{\"strategy\":\"TOPIC\",\"topic\":\"dlq\"}", "integration.topics.deadLetter.strategy")]
    [InlineData(true, "none-with-topic", "{\"strategy\":\"none\",\"topic\":\"dlq\"}", "integration.topics.deadLetter.topic")]
    [InlineData(false, "none-with-topic", "{\"strategy\":\"none\",\"topic\":\"dlq\"}", "integration.topics.deadLetter.topic")]
    [InlineData(true, "none-with-null-topic", "{\"strategy\":\"none\",\"topic\":null}", "integration.topics.deadLetter.topic")]
    [InlineData(false, "none-with-null-topic", "{\"strategy\":\"none\",\"topic\":null}", "integration.topics.deadLetter.topic")]
    [InlineData(true, "topic-missing-target", "{\"strategy\":\"topic\"}", "integration.topics.deadLetter.topic")]
    [InlineData(false, "topic-missing-target", "{\"strategy\":\"topic\"}", "integration.topics.deadLetter.topic")]
    [InlineData(true, "topic-empty-target", "{\"strategy\":\"topic\",\"topic\":\"\"}", "integration.topics.deadLetter.topic")]
    [InlineData(false, "topic-empty-target", "{\"strategy\":\"topic\",\"topic\":\"\"}", "integration.topics.deadLetter.topic")]
    [InlineData(true, "topic-whitespace-target", "{\"strategy\":\"topic\",\"topic\":\"   \"}", "integration.topics.deadLetter.topic")]
    [InlineData(false, "topic-whitespace-target", "{\"strategy\":\"topic\",\"topic\":\"   \"}", "integration.topics.deadLetter.topic")]
    public void UnsupportedOrMalformedDeadLetterStrategyFailsClosed(bool subscribed, string caseName, string? deadLetterJson, string expectedField)
    {
        PlatformModuleDeclaration module = CreateDeclaration(
            source: $"tests/deadletter/{(subscribed ? "sub" : "pub")}-{caseName}.json",
            mutate: root =>
            {
                JsonObject topic = root["integration"]!["topics"]![0]!.AsObject();
                if (!subscribed) topic.Remove("subscription");
                if (deadLetterJson is null) topic.Remove("deadLetter");
                else topic["deadLetter"] = JsonNode.Parse(deadLetterJson);
            });

        InvalidDataException failure = Should.Throw<InvalidDataException>(() => PlatformDaprBindings.Resolve([module]));
        failure.Message.ShouldContain(module.Source);
        failure.Message.ShouldContain(expectedField);
    }

    [Theory]
    [InlineData("missing-target")]
    [InlineData("different-role")]
    [InlineData("ambiguous-distinct-physical")]
    [InlineData("ambiguous-duplicate-publisher")]
    [InlineData("wildcard-target")]
    [InlineData("self-reference-direct")]
    [InlineData("self-reference-physical-alias")]
    public void InvalidDeadLetterTargetResolutionFailsClosedWithInvalidDataException(string scenario)
    {
        PlatformModuleDeclaration module = CreateDeclaration(
            source: $"tests/deadletter-target/{scenario}.json",
            mutate: root =>
            {
                JsonArray topics = root["integration"]!["topics"]!.AsArray();
                JsonObject sourceTopic = topics[0]!.AsObject();
                sourceTopic["deadLetter"] = JsonNode.Parse("{\"strategy\":\"topic\",\"topic\":\"failed-events\"}");

                switch (scenario)
                {
                    case "missing-target":
                        break;
                    case "different-role":
                        topics.Add(JsonNode.Parse("{\"name\":\"failed-events\",\"role\":\"other-events\",\"deadLetter\":{\"strategy\":\"none\"}}"));
                        break;
                    case "ambiguous-distinct-physical":
                        topics.Add(JsonNode.Parse("{\"name\":\"failed-events\",\"role\":\"events\",\"deadLetter\":{\"strategy\":\"none\"},\"subscription\":{\"server\":\"api\",\"route\":\"/dlq/1\",\"topic\":\"failed.one\"}}"));
                        topics.Add(JsonNode.Parse("{\"name\":\"failed-events\",\"role\":\"events\",\"deadLetter\":{\"strategy\":\"none\"},\"subscription\":{\"server\":\"api\",\"route\":\"/dlq/2\",\"topic\":\"failed.two\"}}"));
                        break;
                    case "ambiguous-duplicate-publisher":
                        topics.Add(JsonNode.Parse("{\"name\":\"failed-events\",\"role\":\"events\",\"deadLetter\":{\"strategy\":\"none\"}}"));
                        topics.Add(JsonNode.Parse("{\"name\":\"failed-events\",\"role\":\"events\",\"deadLetter\":{\"strategy\":\"none\"}}"));
                        break;
                    case "wildcard-target":
                        topics.Add(JsonNode.Parse("{\"name\":\"failed-events\",\"role\":\"events\",\"deadLetter\":{\"strategy\":\"none\"},\"subscription\":{\"server\":\"api\",\"route\":\"/dlq\",\"topic\":\"*.failed\"}}"));
                        break;
                    case "self-reference-direct":
                        sourceTopic["deadLetter"] = JsonNode.Parse("{\"strategy\":\"topic\",\"topic\":\"sample-events\"}");
                        break;
                    case "self-reference-physical-alias":
                        sourceTopic["subscription"]!["topic"] = "source.events";
                        topics.Add(JsonNode.Parse("{\"name\":\"failed-events\",\"role\":\"events\",\"deadLetter\":{\"strategy\":\"none\"},\"subscription\":{\"server\":\"api\",\"route\":\"/dlq\",\"topic\":\"source.events\"}}"));
                        break;
                    default:
                        throw new ArgumentOutOfRangeException(nameof(scenario), scenario, null);
                }
            });

        InvalidDataException failure = Should.Throw<InvalidDataException>(() => PlatformDaprBindings.Resolve([module]));
        failure.Message.ShouldContain(module.Source);
        failure.Message.ShouldContain("integration.topics.deadLetter.topic");
    }

    [Fact]
    public void UniqueConcreteNonSelfDeadLetterTargetResolvesAndRenders()
    {
        PlatformModuleDeclaration module = CreateDeclaration(mutate: root =>
        {
            JsonArray topics = root["integration"]!["topics"]!.AsArray();
            topics[0]!["deadLetter"] = JsonNode.Parse("{\"strategy\":\"topic\",\"topic\":\"failed-events\"}");
            topics.Add(JsonNode.Parse("{\"name\":\"failed-events\",\"role\":\"events\",\"deadLetter\":{\"strategy\":\"none\"}}"));
        });

        IReadOnlyDictionary<string, string> files = PlatformDaprBindings.Resolve([module])
            .Render(ReferenceComponentsDirectory, 16379, 16380, "/unused", null);
        JsonElement subscription = JsonSerializer.Deserialize<JsonElement>(
            files.Single(f => f.Key.StartsWith("subscription.", StringComparison.Ordinal)).Value);
        subscription.GetProperty("spec").GetProperty("topic").GetString().ShouldBe("sample-events");
        subscription.GetProperty("spec").GetProperty("deadLetterTopic").GetString().ShouldBe("failed-events");
    }

    [Fact]
    public void PublisherOnlyTopicWithValidTopicDeadLetterStrategyDoesNotRequireLocalTargetOrEmitSubscription()
    {
        PlatformModuleDeclaration module = CreateDeclaration(mutate: root =>
        {
            JsonObject topic = root["integration"]!["topics"]![0]!.AsObject();
            topic.Remove("subscription");
            topic["deadLetter"] = JsonNode.Parse("{\"strategy\":\"topic\",\"topic\":\"subscriber-owned-dead-letter\"}");
        });

        IReadOnlyDictionary<string, string> files = PlatformDaprBindings.Resolve([module])
            .Render(ReferenceComponentsDirectory, 16379, 16380, "/unused", null);
        files.Keys.ShouldNotContain(key => key.StartsWith("subscription.", StringComparison.Ordinal));
    }

    [Fact]
    public void DuplicateSubscriptionForSameReceiverComponentAndPhysicalTopicFailsClosed()
    {
        PlatformModuleDeclaration module = CreateDeclaration(
            source: "tests/subscriptions/duplicate.json",
            mutate: root =>
            {
                JsonArray topics = root["integration"]!["topics"]!.AsArray();
                topics[0]!["subscription"]!["topic"] = "shared.events";
                topics.Add(JsonNode.Parse("{\"name\":\"sample-events-alias\",\"role\":\"events\",\"deadLetter\":{\"strategy\":\"none\"},\"subscription\":{\"server\":\"api\",\"route\":\"/events/other\",\"topic\":\"shared.events\"}}"));
            });

        InvalidDataException failure = Should.Throw<InvalidDataException>(() => PlatformDaprBindings.Resolve([module]));
        failure.Message.ShouldContain(module.Source);
        failure.Message.ShouldContain("integration.topics.subscription");
    }

    [Fact]
    public void DistinctPhysicalTopicAliasesUnderSameLogicalNameStillSucceed()
    {
        PlatformModuleDeclaration module = CreateDeclaration(mutate: root =>
        {
            JsonArray topics = root["integration"]!["topics"]!.AsArray();
            topics[0]!["subscription"]!["topic"] = "first.events";
            topics.Add(JsonNode.Parse("{\"name\":\"sample-events\",\"role\":\"events\",\"deadLetter\":{\"strategy\":\"none\"},\"subscription\":{\"server\":\"api\",\"route\":\"/events/second\",\"topic\":\"second.events\"}}"));
        });

        IReadOnlyDictionary<string, string> files = PlatformDaprBindings.Resolve([module])
            .Render(ReferenceComponentsDirectory, 16379, 16380, "/unused", null);
        files.Keys.Count(key => key.StartsWith("subscription.", StringComparison.Ordinal)).ShouldBe(2);
    }

    [Theory]
    [InlineData("empty-topic-name", "integration.topics.name")]
    [InlineData("whitespace-topic-role", "integration.topics.role")]
    [InlineData("empty-subscription-topic", "integration.topics.subscription.topic")]
    [InlineData("whitespace-subscription-topic", "integration.topics.subscription.topic")]
    [InlineData("nonstring-subscription-topic", "integration.topics.subscription.topic")]
    [InlineData("missing-subscription-route", "integration.topics.subscription.route")]
    [InlineData("empty-subscription-route", "integration.topics.subscription.route")]
    [InlineData("unrooted-subscription-route", "integration.topics.subscription.route")]
    [InlineData("whitespace-subscription-route", "integration.topics.subscription.route")]
    public void InvalidTopicAndSubscriptionFieldsFailClosed(string scenario, string expectedField)
    {
        PlatformModuleDeclaration module = CreateDeclaration(
            source: $"tests/topics/{scenario}.json",
            mutate: root =>
            {
                JsonObject topic = root["integration"]!["topics"]![0]!.AsObject();
                JsonObject subscription = topic["subscription"]!.AsObject();
                switch (scenario)
                {
                    case "empty-topic-name":
                        topic["name"] = "";
                        break;
                    case "whitespace-topic-role":
                        topic["role"] = "   ";
                        break;
                    case "empty-subscription-topic":
                        subscription["topic"] = "";
                        break;
                    case "whitespace-subscription-topic":
                        subscription["topic"] = "   ";
                        break;
                    case "nonstring-subscription-topic":
                        subscription["topic"] = 123;
                        break;
                    case "missing-subscription-route":
                        subscription.Remove("route");
                        break;
                    case "empty-subscription-route":
                        subscription["route"] = "";
                        break;
                    case "unrooted-subscription-route":
                        subscription["route"] = "events/sample";
                        break;
                    case "whitespace-subscription-route":
                        subscription["route"] = "/events sample";
                        break;
                    default:
                        throw new ArgumentOutOfRangeException(nameof(scenario), scenario, null);
                }
            });

        InvalidDataException failure = Should.Throw<InvalidDataException>(() => PlatformDaprBindings.Resolve([module]));
        failure.Message.ShouldContain(module.Source);
        failure.Message.ShouldContain(expectedField);
    }

    [Theory]
    [InlineData("unknown-dapr-server", "runtime.dapr.servers")]
    [InlineData("empty-dapr-servers", "runtime.dapr.servers")]
    [InlineData("nonarray-dapr-servers", "runtime.dapr.servers")]
    [InlineData("blank-dapr-server", "runtime.dapr.servers")]
    [InlineData("duplicate-dapr-servers", "runtime.dapr.servers")]
    [InlineData("unknown-surface-server-with-rules", "surfaces.interfaces.server")]
    [InlineData("unknown-surface-server-without-rules", "surfaces.interfaces.server")]
    [InlineData("disabled-surface-server-with-rules", "surfaces.interfaces.server")]
    [InlineData("unknown-subscription-server", "integration.topics.subscription.server")]
    [InlineData("disabled-subscription-server", "integration.topics.subscription.server")]
    public void UnknownOrDisallowedDisabledServersFailClosed(string scenario, string expectedField)
    {
        PlatformModuleDeclaration module = CreateDeclaration(
            source: $"tests/servers/{scenario}.json",
            mutate: root =>
            {
                switch (scenario)
                {
                    case "unknown-dapr-server":
                        root["runtime"]!["dapr"]![0]!["servers"] = JsonNode.Parse("[\"ghost\"]");
                        break;
                    case "empty-dapr-servers":
                        root["runtime"]!["dapr"]![0]!["servers"] = JsonNode.Parse("[]");
                        break;
                    case "nonarray-dapr-servers":
                        root["runtime"]!["dapr"]![0]!["servers"] = "api";
                        break;
                    case "blank-dapr-server":
                        root["runtime"]!["dapr"]![0]!["servers"] = JsonNode.Parse("[\"   \"]");
                        break;
                    case "duplicate-dapr-servers":
                        root["runtime"]!["dapr"]![0]!["servers"] = JsonNode.Parse("[\"api\", \"api\"]");
                        break;
                    case "unknown-surface-server-with-rules":
                        root["surfaces"]!["interfaces"]![0]!["server"] = "ghost";
                        break;
                    case "unknown-surface-server-without-rules":
                        root["surfaces"]!["interfaces"]![0]!.AsObject().Remove("invocationRules");
                        root["surfaces"]!["interfaces"]![0]!["server"] = "ghost";
                        break;
                    case "disabled-surface-server-with-rules":
                        root["surfaces"]!["interfaces"]![0]!["server"] = "optional";
                        break;
                    case "unknown-subscription-server":
                        root["integration"]!["topics"]![0]!["subscription"]!["server"] = "ghost";
                        break;
                    case "disabled-subscription-server":
                        root["integration"]!["topics"]![0]!["subscription"]!["server"] = "optional";
                        break;
                    default:
                        throw new ArgumentOutOfRangeException(nameof(scenario), scenario, null);
                }
            });

        InvalidDataException failure = Should.Throw<InvalidDataException>(() => PlatformDaprBindings.Resolve([module]));
        failure.Message.ShouldContain(module.Source);
        failure.Message.ShouldContain(expectedField);
    }

    [Fact]
    public void KnownDisabledServersInCapabilityScopeAndRulelessSurfacesSkipCleanly()
    {
        PlatformModuleDeclaration module = CreateDeclaration(mutate: root =>
        {
            // Shared capability includes both enabled and known disabled server.
            root["runtime"]!["dapr"]![0]!["servers"] = JsonNode.Parse("[\"api\", \"optional\"]");
            // Capability scoped exclusively to a known disabled server skips cleanly with no consumers.
            root["runtime"]!["dapr"]!.AsArray().Add(JsonNode.Parse(
                "{\"role\":\"secrets\",\"capability\":\"secret\",\"recoveryClass\":\"live-authority-only\",\"configurationKey\":\"Dapr:Secrets\",\"servers\":[\"optional\"]}"));
            // Disabled surfaces without invocationRules or with empty invocationRules skip cleanly.
            root["surfaces"]!["interfaces"]!.AsArray().Add(JsonNode.Parse("""
                {
                  "name": "optional-absent-rules",
                  "server": "optional",
                  "protocol": "http",
                  "routePrefix": "/optional/a",
                  "exposure": "disabled",
                  "surfaceClass": "service",
                  "authorization": { "policy": "internal", "permissions": [] },
                  "callers": [],
                  "operations": []
                }
                """));
            root["surfaces"]!["interfaces"]!.AsArray().Add(JsonNode.Parse("""
                {
                  "name": "optional-empty-rules",
                  "server": "optional",
                  "protocol": "http",
                  "routePrefix": "/optional/b",
                  "exposure": "disabled",
                  "surfaceClass": "service",
                  "authorization": { "policy": "internal", "permissions": [] },
                  "callers": [],
                  "operations": [],
                  "invocationRules": []
                }
                """));
        });

        PlatformDaprBindings bindings = PlatformDaprBindings.Resolve([module]);
        bindings.Consumes("pubsub", "sample-api").ShouldBeTrue();
        bindings.Consumes("pubsub", "sample-optional").ShouldBeFalse();
        bindings.ComponentNames.ShouldNotContain("secretstore");

        IReadOnlyDictionary<string, string> files = bindings.Render(ReferenceComponentsDirectory, 16379, 16380, "/unused", null);
        files.Keys.ShouldContain("accesscontrol.sample-api.yaml");
        files.Keys.ShouldNotContain("accesscontrol.sample-optional.yaml");
        files.Keys.ShouldNotContain("secretstore.yaml");
    }
}
