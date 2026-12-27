namespace Hexalith.Platform.Composition.Tests;

using System.Security.Claims;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Aspire.Hosting;
using Aspire.Hosting.ApplicationModel;
using Dapr.Actors;
using Dapr.Actors.Client;
using Hexalith.Builds.Tooling.Manifest;
using Hexalith.Builds.Tooling.Workspace;
using Hexalith.EventStore.Authorization;
using Hexalith.EventStore.Client.Gateway;
using Hexalith.EventStore.Client.Streams;
using Hexalith.EventStore.Configuration;
using Hexalith.EventStore.Contracts.Commands;
using Hexalith.EventStore.Contracts.Identity;
using Hexalith.EventStore.Contracts.Routing;
using Hexalith.EventStore.Contracts.Streams;
using Hexalith.EventStore.Controllers;
using Hexalith.EventStore.Server.Actors;
using Hexalith.EventStore.Server.Events;
using Hexalith.EventStore.Server.Pipeline;
using Hexalith.EventStore.Server.Pipeline.Commands;
using Hexalith.EventStore.ServiceDefaults.Authentication;
using Hexalith.EventStore.Validation;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;
using Microsoft.Extensions.Options;
using NSubstitute;
using Shouldly;

/// <summary>Verifies Platform-owned bound stream-read enrollment and isolation for Hexalith.Memories.</summary>
public sealed class PlatformMemoriesBoundStreamReadTests
{
    private const string StreamReadPath = "/api/v1/streams/read/workload";
    private const string BoundCommandPath = "/api/v1/commands/bound/workload";
    private const string SampleUlid = "01ARZ3NDEKTSV4RRFFQ69G5FAV";
    private static readonly string[] ApprovedDomains = ["memories-cases", "memories-memory-units", "memories-tenants"];
    private static readonly JsonSerializerOptions WebJson = new(JsonSerializerDefaults.Web);

    [Fact]
    public async Task BindEnrollsMemoriesSharedKeyDomainsAndAclAsync()
    {
        var (options, _, servers, dapr) = await LoadCompleteTopologyAsync(TestContext.Current.CancellationToken);
        dapr.DeclaredInvocations("eventstore")
            .Where(rule => rule.CallerAppId == "memories" && string.Equals(rule.Method, StreamReadPath, StringComparison.OrdinalIgnoreCase))
            .ShouldBeEmpty();

        var participants = PlatformRoutingCatalogBootstrap.ResolveParticipants(options, servers, dapr);
        PlatformRoutingCatalog catalog = CreateCatalog(BuildEnvelope(DefaultRows(includeCompleteOwnerQueries: true)));
        PlatformRoutingCatalogBootstrap bootstrap = PlatformRoutingCatalogBootstrap.Bind(options, participants, servers, catalog, dapr, "/tmp/platform-memories-sr1");

        Dictionary<string, Dictionary<string, string>> environments = await CaptureEnvironmentsAsync(bootstrap, servers);
        Dictionary<string, string> gateway = environments["eventstore"];
        Dictionary<string, string> memories = environments["memories"];
        Dictionary<string, string> tenants = environments["tenants"];
        Dictionary<string, string> projects = environments["projects"];

        string readKey = memories["Authentication__BoundStreamRead__PrivateKey"];
        string commandKey = memories["EventStore__CommandGateway__BoundCommand__PrivateKeyPkcs8Base64"];
        readKey.ShouldBe(commandKey);

        using (RSA rsa = RSA.Create())
        {
            rsa.ImportPkcs8PrivateKey(Convert.FromBase64String(readKey), out _);
            rsa.KeySize.ShouldBe(2048);
            Convert.ToBase64String(rsa.ExportSubjectPublicKeyInfo()).ShouldBe(gateway["Authentication__BoundStreamRead__PublicKeys__memories"]);
        }

        readKey.ShouldNotBe(tenants["Authentication__BoundStreamRead__PrivateKey"]);
        readKey.ShouldNotBe(projects["Authentication__BoundStreamRead__PrivateKey"]);
        gateway["Authentication__BoundStreamRead__PublicKeys__memories"].ShouldNotBe(gateway["Authentication__BoundStreamRead__PublicKeys__tenants"]);
        gateway["Authentication__BoundStreamRead__PublicKeys__memories"].ShouldNotBe(gateway["Authentication__BoundStreamRead__PublicKeys__projects"]);

        gateway["Authentication__BoundStreamRead__AllowedDomains__memories"].ShouldBe("memories-cases,memories-memory-units,memories-tenants");
        gateway["Authentication__BoundStreamRead__RequireProof__memories"].ShouldBe("true");
        gateway.ContainsKey("Authentication__BoundStreamRead__MetadataOnlyCallers__memories").ShouldBeFalse();
        gateway["Authentication__BoundCommand__AllowedDomains__memories"].ShouldBe("memories-cases,memories-memory-units,memories-tenants");
        gateway["Authentication__BoundStreamRead__AllowedDomains__tenants"].ShouldBe("tenants");
        gateway["Authentication__BoundStreamRead__AllowedDomains__projects"].ShouldBe("projects");

        RouteCatalogDeclaredInvocation[] invocations = JsonSerializer.Deserialize<RouteCatalogDeclaredInvocation[]>(
            gateway["EventStore__RouteCatalog__DevelopmentBootstrap__DeclaredInvocations"])!;
        RouteCatalogDeclaredInvocation[] memoriesInvocations = invocations.Where(rule => rule.CallerAppId == "memories").ToArray();
        memoriesInvocations.Select(rule => rule.Method).Order(StringComparer.Ordinal).ShouldBe([BoundCommandPath, StreamReadPath]);
        memoriesInvocations.ShouldAllBe(rule => rule.HttpMethods.SequenceEqual(new[] { "POST" }));

        IReadOnlyDictionary<string, string> rendered = dapr.Render(
            Path.Combine(PlatformTestRepository.Root, "DaprComponents", "reference"),
            16379, 16380, "/tmp/local-secrets.json", null);
        AssertRenderedMemoriesAcl(rendered["accesscontrol.eventstore.yaml"]);

        // Direct "memories" route appId is accepted alongside "memories-*".
        RouteCatalogEnvelope directEnvelope = BuildEnvelope(
        [
            new("r-cases", "command", "memories-cases", "CmdCases", "memories"),
            new("r-units", "command", "memories-memory-units", "CmdUnits", "memories-domain-service"),
            new("r-tenants", "command", "memories-tenants", "CmdTenants", "memories"),
        ]);
        PlatformRoutingCatalogBootstrap.ResolveMemoriesBoundStreamReadDomains(directEnvelope).ShouldBe(ApprovedDomains);
    }

    [Fact]
    public void BindDeduplicatesExistingMemoriesStreamReadInvocationGrant()
    {
        var (options, _, servers, dapr) = LoadTopology(active: "memories");
        dapr.DeclaredInvocations("eventstore")
            .Where(rule => rule.CallerAppId == "memories" && rule.Method == StreamReadPath).ShouldBeEmpty();
        var participants = PlatformRoutingCatalogBootstrap.ResolveParticipants(options, servers, dapr);
        PlatformRoutingCatalog catalog = CreateCatalog(BuildEnvelope(DefaultRows()));
        var substituted = participants.Select(server => server.AppId == "memories"
            ? server with { ResourceId = "memories-telemetry" } : server).ToArray();
        Should.Throw<InvalidDataException>(() => PlatformRoutingCatalogBootstrap.Bind(
            options, substituted, servers, catalog, dapr, "/tmp/platform-memories-dedup"));
        dapr.DeclaredInvocations("eventstore")
            .Where(rule => rule.CallerAppId == "memories" && rule.Method == StreamReadPath).ShouldBeEmpty();
        dapr.AllowInvocation("eventstore", "memories", "/API/V1/STREAMS/READ/WORKLOAD", "POST", "POST");

        _ = PlatformRoutingCatalogBootstrap.Bind(options, participants, servers, catalog, dapr, "/tmp/platform-memories-dedup");

        RouteCatalogDeclaredInvocation[] grants = dapr.DeclaredInvocations("eventstore")
            .Where(rule => rule.CallerAppId == "memories" && rule.Method == StreamReadPath).ToArray();
        grants.ShouldHaveSingleItem().HttpMethods.ShouldBe(["POST"]);

        IReadOnlyDictionary<string, string> rendered = dapr.Render(
            Path.Combine(PlatformTestRepository.Root, "DaprComponents", "reference"),
            16379, 16380, "/tmp/local-secrets.json", null);
        AssertRenderedMemoriesAcl(rendered["accesscontrol.eventstore.yaml"]);
    }

    [Fact]
    public async Task BindExcludesExtraMemoriesDomainFromStreamReadWhileKeepingBoundCommandAsync()
    {
        var (options, _, servers, dapr) = LoadTopology(active: "memories");
        var participants = PlatformRoutingCatalogBootstrap.ResolveParticipants(options, servers, dapr);
        RouteRow[] rows =
        [
            .. DefaultRows(),
            new("r-extra", "command", "memories-extra", "CmdExtra", "memories-domain-service"),
        ];
        RouteCatalogEnvelope envelope = BuildEnvelope(rows);

        PlatformRoutingCatalogBootstrap.ResolveMemoriesBoundStreamReadDomains(envelope).ShouldBe(ApprovedDomains);

        PlatformRoutingCatalogBootstrap bootstrap = PlatformRoutingCatalogBootstrap.Bind(options, participants, servers, CreateCatalog(envelope), dapr, "/tmp/platform-memories-sr2");
        Dictionary<string, Dictionary<string, string>> environments = await CaptureEnvironmentsAsync(bootstrap, servers);
        Dictionary<string, string> gateway = environments["eventstore"];

        gateway["Authentication__BoundStreamRead__AllowedDomains__memories"].ShouldBe("memories-cases,memories-memory-units,memories-tenants");
        gateway["Authentication__BoundStreamRead__RequireProof__memories"].ShouldBe("true");
        gateway.ContainsKey("Authentication__BoundStreamRead__MetadataOnlyCallers__memories").ShouldBeFalse();
        gateway["Authentication__BoundCommand__AllowedDomains__memories"].ShouldBe("memories-cases,memories-extra,memories-memory-units,memories-tenants");
    }

    [Theory]
    [InlineData("memories-cases", null)]
    [InlineData("memories-memory-units", null)]
    [InlineData("memories-tenants", null)]
    [InlineData("memories-cases", "tenants")]
    [InlineData("memories-memory-units", "memories2")]
    [InlineData("memories-tenants", "other")]
    public void ResolveAndBindRefuseMissingOrMisroutedDomainWithoutMutatingDapr(string targetDomain, string? reroutedAppId)
    {
        RouteRow[] mutated = reroutedAppId is null
            ? DefaultRows().Where(row => row.Domain != targetDomain).ToArray()
            : DefaultRows().Select(row => row.Domain == targetDomain ? row with { AppId = reroutedAppId } : row).ToArray();
        RouteCatalogEnvelope envelope = BuildEnvelope(mutated);

        InvalidDataException resolveFailure = Should.Throw<InvalidDataException>(() =>
            PlatformRoutingCatalogBootstrap.ResolveMemoriesBoundStreamReadDomains(envelope));
        resolveFailure.Message.ShouldContain("memories");
        resolveFailure.Message.ShouldContain(targetDomain);

        var (options, _, servers, dapr) = LoadTopology(active: "memories");
        var participants = PlatformRoutingCatalogBootstrap.ResolveParticipants(options, servers, dapr);
        string[] componentsBefore = dapr.ComponentNames.Order(StringComparer.Ordinal).ToArray();
        string aclBefore = dapr.AccessControl("eventstore", "default", "public").GetRawText();

        InvalidDataException bindFailure = Should.Throw<InvalidDataException>(() =>
            PlatformRoutingCatalogBootstrap.Bind(options, participants, servers, CreateCatalog(envelope), dapr, "/tmp/platform-memories-sr3"));
        bindFailure.Message.ShouldContain("memories");
        bindFailure.Message.ShouldContain(targetDomain);

        dapr.ComponentNames.Order(StringComparer.Ordinal).ToArray().ShouldBe(componentsBefore);
        dapr.AccessControl("eventstore", "default", "public").GetRawText().ShouldBe(aclBefore);
    }

    [Fact]
    public void ResolveAndBindRequireOwnedCommandRoutesAndAllowGatewayQueries()
    {
        RouteCatalogEnvelope queryOnly = BuildEnvelope(DefaultRows()
            .Select(row => row.Domain == "memories-cases" ? row with { Kind = "query", MessageType = "QueryCases" } : row));
        RouteCatalogEnvelope projectionOnly = BuildEnvelope(DefaultRows()
            .Select(row => row.Domain == "memories-memory-units" ? row with { Kind = "projection", MessageType = "ProjUnits" } : row));
        RouteCatalogEnvelope splitCommand = BuildEnvelope(
        [
            .. DefaultRows(),
            new("r-cases-split", "command", "memories-cases", "CmdCasesSplit", "tenants"),
        ]);
        RouteCatalogEnvelope baseEnvelope = BuildEnvelope(DefaultRows());
        RouteCatalogEnvelope unroutedCommand = baseEnvelope with
        {
            Declarations =
            [
                .. baseEnvelope.Declarations,
                new RouteContractDeclaration("r-cases-unrouted", "command", "memories-cases", "CmdCasesUnrouted", null, "v1", null, "workload", "domain-service:process", null, []),
            ],
        };

        (string Name, RouteCatalogEnvelope Envelope, string Domain, string? ExpectedDetail)[] rejected =
        [
            ("query-only", queryOnly, "memories-cases", null),
            ("projection-only", projectionOnly, "memories-memory-units", null),
            ("split-command", splitCommand, "memories-cases", "tenants"),
            ("unrouted-command", unroutedCommand, "memories-cases", "AppId"),
        ];

        var (options, _, servers, dapr) = LoadTopology(active: "memories");
        var participants = PlatformRoutingCatalogBootstrap.ResolveParticipants(options, servers, dapr);
        string[] componentsBefore = dapr.ComponentNames.Order(StringComparer.Ordinal).ToArray();
        string aclBefore = dapr.AccessControl("eventstore", "default", "public").GetRawText();

        foreach (var (name, envelope, domain, expectedDetail) in rejected)
        {
            InvalidDataException resolveFailure = Should.Throw<InvalidDataException>(
                () => PlatformRoutingCatalogBootstrap.ResolveMemoriesBoundStreamReadDomains(envelope), name);
            resolveFailure.Message.ShouldContain("memories", customMessage: name);
            resolveFailure.Message.ShouldContain(domain, customMessage: name);
            if (expectedDetail is not null)
            {
                resolveFailure.Message.ShouldContain(expectedDetail, customMessage: name);
            }

            InvalidDataException bindFailure = Should.Throw<InvalidDataException>(
                () => PlatformRoutingCatalogBootstrap.Bind(options, participants, servers, CreateCatalog(envelope), dapr, "/tmp/platform-memories-cmd-check"), name);
            bindFailure.Message.ShouldContain("memories", customMessage: name);
            bindFailure.Message.ShouldContain(domain, customMessage: name);
            if (expectedDetail is not null)
            {
                bindFailure.Message.ShouldContain(expectedDetail, customMessage: name);
            }

            dapr.ComponentNames.Order(StringComparer.Ordinal).ToArray().ShouldBe(componentsBefore, name);
            dapr.AccessControl("eventstore", "default", "public").GetRawText().ShouldBe(aclBefore, name);
        }

        RouteCatalogEnvelope withGatewayQuery = BuildEnvelope(
        [
            .. DefaultRows(),
            new("r-cases-query", "query", "memories-cases", "QueryCases", "eventstore"),
        ]);
        PlatformRoutingCatalogBootstrap.ResolveMemoriesBoundStreamReadDomains(withGatewayQuery).ShouldBe(ApprovedDomains);
        _ = PlatformRoutingCatalogBootstrap.Bind(options, participants, servers, CreateCatalog(withGatewayQuery), dapr, "/tmp/platform-memories-cmd-ok");
        dapr.DeclaredInvocations("eventstore")
            .Where(rule => rule.CallerAppId == "memories" && rule.Method == StreamReadPath)
            .ShouldHaveSingleItem().HttpMethods.ShouldBe(["POST"]);
    }

    [Fact]
    public async Task BindIsolatesAuxiliaryMemoriesHostsTenantsAndAbsentMemoriesTopologyAsync()
    {
        var (options, _, servers, dapr) = LoadTopology(active: null);
        var participants = PlatformRoutingCatalogBootstrap.ResolveParticipants(options, servers, dapr);
        PlatformRoutingCatalogBootstrap bootstrap = PlatformRoutingCatalogBootstrap.Bind(options, participants, servers, CreateCatalog(BuildEnvelope(DefaultRows())), dapr, "/tmp/platform-memories-sr4-full");
        Dictionary<string, Dictionary<string, string>> environments = await CaptureEnvironmentsAsync(bootstrap, servers);

        foreach (string auxiliary in new[] { "memories-domain-service", "memories-access-telemetry", "memories-access-telemetry-clock" })
        {
            environments.ShouldContainKey(auxiliary);
            environments[auxiliary].ContainsKey("Authentication__BoundStreamRead__PrivateKey").ShouldBeFalse(auxiliary);
            environments[auxiliary].ContainsKey("EventStore__CommandGateway__BoundCommand__PrivateKeyPkcs8Base64").ShouldBeFalse(auxiliary);
        }

        foreach (var (resource, environment) in environments)
        {
            if (resource != "eventstore")
            {
                environment.Keys.Where(key => key.EndsWith("__memories", StringComparison.OrdinalIgnoreCase)
                    && key.StartsWith("Authentication__Bound", StringComparison.OrdinalIgnoreCase)).ShouldBeEmpty();
            }
        }
        environments["eventstore"]["Authentication__BoundStreamRead__RequireProof__memories"].ShouldBe("true");

        Dictionary<string, string> tenants = environments["tenants"];
        tenants.ContainsKey("Authentication__BoundStreamRead__PrivateKey").ShouldBeTrue();
        tenants.ContainsKey("EventStore__CommandGateway__BoundCommand__PrivateKeyPkcs8Base64").ShouldBeFalse();
        tenants["Authentication__BoundStreamRead__PrivateKey"].ShouldNotBe(environments["memories"]["Authentication__BoundStreamRead__PrivateKey"]);

        var (tenantsOptions, _, tenantsServers, tenantsDapr) = LoadTopology(active: "tenants", domainModule: false);
        tenantsServers.Select(server => server.ResourceId).ShouldNotContain("memories");
        string aclBefore = tenantsDapr.AccessControl("eventstore", "default", "public").GetRawText();
        var tenantsParticipants = PlatformRoutingCatalogBootstrap.ResolveParticipants(tenantsOptions, tenantsServers, tenantsDapr);
        RouteCatalogEnvelope tenantsOnlyEnvelope = BuildEnvelope([new("r-tenants", "command", "tenants", "CmdTenant", "tenants")]);
        PlatformRoutingCatalogBootstrap tenantsBootstrap = PlatformRoutingCatalogBootstrap.Bind(
            tenantsOptions, tenantsParticipants, tenantsServers, CreateCatalog(tenantsOnlyEnvelope), tenantsDapr, "/tmp/platform-memories-sr4-tenants");

        Dictionary<string, Dictionary<string, string>> tenantsEnvironments = await CaptureEnvironmentsAsync(tenantsBootstrap, tenantsServers);
        Dictionary<string, string> gateway = tenantsEnvironments["eventstore"];
        gateway.Keys.Where(key => key.Contains("memories", StringComparison.OrdinalIgnoreCase)).ShouldBeEmpty();
        tenantsDapr.AccessControl("eventstore", "default", "public").GetRawText().ShouldBe(aclBefore);
        tenantsDapr.DeclaredInvocations("eventstore")
            .Where(rule => rule.CallerAppId == "memories" && rule.Method == StreamReadPath)
            .ShouldBeEmpty();
    }

    [Theory]
    [InlineData("memories-cases")]
    [InlineData("memories-memory-units")]
    [InlineData("memories-tenants")]
    public async Task AuthorizedStreamReadAndBoundCommandSucceedWithSharedBootstrapKeyAsync(string domain)
    {
        CancellationToken cancellationToken = TestContext.Current.CancellationToken;
        DateTimeOffset now = DateTimeOffset.UtcNow;
        var (gatewayConfig, memoriesReadKey, memoriesCommandKey, _) = await BindControllerFixtureAsync(includeExtraDomain: false);
        gatewayConfig["Authentication__BoundStreamRead__RequireProof__memories"].ShouldBe("true");
        IConfiguration configuration = BuildConfiguration(gatewayConfig);

        var identity = new AggregateIdentity("tenant-a", domain, "agg-1");
        byte[] payload = Encoding.UTF8.GetBytes("""{"kind":"probe"}""");
        var envelope = new EventEnvelope(
            SampleUlid,
            identity.AggregateId,
            "ProbeAggregate",
            identity.TenantId,
            identity.Domain,
            SequenceNumber: 1,
            GlobalPosition: 1,
            Timestamp: now,
            CorrelationId: "corr-1",
            CausationId: "cause-1",
            UserId: "user-1",
            DomainServiceVersion: "v1",
            EventTypeName: "ProbeEvent",
            MetadataVersion: 1,
            SerializationFormat: "json",
            Payload: payload,
            Extensions: null);
        NativeSourceProof nativeProof = NativeSourceProofCodec.ExtendDigest(
            NativeSourceProofCodec.CreateSeed(identity, SampleUlid),
            identity,
            1,
            SampleUlid,
            new string('a', 64));
        var sourceProof = new SourceProof(
            nativeProof.CodecVersion,
            nativeProof.TenantId,
            nativeProof.Domain,
            nativeProof.AggregateId,
            nativeProof.SourceIncarnation,
            nativeProof.HeadSequence,
            nativeProof.HeadMessageId,
            nativeProof.CumulativeDigest,
            nativeProof.RetainedFloor,
            nativeProof.Erased);
        var inspection = new SourceProofInspection(SourceProofInspectionStatus.Available, Exists: true, CurrentSequence: 1, Erased: false, sourceProof);
        var batch = new SourceNativeReadBatch(inspection, After: null, new SourceEventRange([envelope], payload.Length));

        var actor = Substitute.For<IAggregateActor>();
        actor.ReadNativeSourceBatchAsync(0, null, 11, 2_097_152, false).Returns(batch);
        actor.InspectSourceProofAsync().Returns(inspection);
        var actorProxyFactory = Substitute.For<IActorProxyFactory>();
        actorProxyFactory.CreateActorProxy<IAggregateActor>(Arg.Is<ActorId>(id => id.GetId() == identity.ActorId), "AggregateActor").Returns(actor);

        var readRequest = new StreamReadRequest("tenant-a", domain, "agg-1", FromSequence: 0, PageSize: 10) { RequireNativeProof = true };
        var readContext = CreateWorkloadContext("memories");
        readContext.Request.Headers[BoundStreamReadProof.HeaderName] = BoundStreamReadProof.Issue(readRequest, "memories", memoriesReadKey, now);

        var streamsController = CreateStreamsController(actorProxyFactory, configuration, readContext);
        IActionResult readResult = await streamsController.ReadWorkloadStreamAsync(readRequest, cancellationToken);
        StreamReadPage page = readResult.ShouldBeOfType<OkObjectResult>().Value.ShouldBeOfType<StreamReadPage>();
        page.Tenant.ShouldBe("tenant-a");
        page.Domain.ShouldBe(domain);
        page.AggregateId.ShouldBe("agg-1");
        StreamReadEvent returned = page.Events.ShouldHaveSingleItem();
        Encoding.UTF8.GetString(returned.Payload).ShouldBe("""{"kind":"probe"}""");
        page.Metadata.NativeProof.ShouldNotBeNull();

        var dispatcher = Substitute.For<IRequestDispatcher>();
        dispatcher.SendAsync(Arg.Any<SubmitCommand>(), Arg.Any<CancellationToken>())
            .Returns(new SubmitCommandResult("corr-cmd-1", MessageId: SampleUlid));
        var commandRequest = new SubmitCommandRequest(
            SampleUlid, "tenant-a", domain, "agg-1", "ProbeCommand",
            JsonSerializer.SerializeToElement(new { ok = true }), CorrelationId: "corr-cmd-1");
        var boundCommand = new BoundWorkloadCommandRequest(commandRequest, "user-1");
        var commandContext = CreateWorkloadContext("memories");
        commandContext.Request.Headers[BoundWorkloadCommandProof.HeaderName] = BoundWorkloadCommandProof.Issue(boundCommand, "memories", memoriesCommandKey, now);

        var commandsController = CreateCommandsController(dispatcher, configuration, commandContext);
        IActionResult commandResult = await commandsController.SubmitBoundWorkload(boundCommand, cancellationToken);
        commandResult.ShouldBeOfType<AcceptedResult>();
        await dispatcher.Received(1).SendAsync(
            Arg.Is<SubmitCommand>(cmd => cmd.Tenant == "tenant-a" && cmd.Domain == domain && cmd.UserId == "user-1" && cmd.MessageId == SampleUlid),
            cancellationToken);
    }

    [Theory]
    [InlineData("unlisted-domain-tenants")]
    [InlineData("unlisted-domain-memories-extra")]
    [InlineData("missing-proof")]
    [InlineData("wrong-proof")]
    [InlineData("foreign-proof-tenants-key")]
    [InlineData("foreign-proof-tenants-caller")]
    [InlineData("command-proof-replayed")]
    [InlineData("tenant-mismatch-proof")]
    [InlineData("mismatched-tenant-header")]
    [InlineData("mismatched-scope-header")]
    [InlineData("platform-tenants-on-tenants")]
    [InlineData("platform-tenants-on-memories")]
    [InlineData("platform-tenants-scope-header")]
    [InlineData("metadata-only-false")]
    [InlineData("metadata-only-empty")]
    public async Task UnauthorizedStreamReadReturnsForbidWithoutExecutingActorAsync(string scenario)
    {
        CancellationToken cancellationToken = TestContext.Current.CancellationToken;
        DateTimeOffset now = DateTimeOffset.UtcNow;
        var (gatewayConfig, memoriesReadKey, memoriesCommandKey, tenantsReadKey) = await BindControllerFixtureAsync(includeExtraDomain: true);
        gatewayConfig["Authentication__BoundCommand__AllowedDomains__memories"].ShouldContain("memories-extra");

        var overrides = new Dictionary<string, string?>(StringComparer.Ordinal);
        if (scenario == "metadata-only-false")
        {
            overrides["Authentication:BoundStreamRead:MetadataOnlyCallers:memories"] = "false";
        }
        else if (scenario == "metadata-only-empty")
        {
            overrides["Authentication:BoundStreamRead:MetadataOnlyCallers:memories"] = string.Empty;
        }

        IConfiguration configuration = BuildConfiguration(gatewayConfig, overrides);
        var context = CreateWorkloadContext("memories");
        StreamReadRequest request = new("tenant-a", "memories-cases", "agg-1", FromSequence: 0, PageSize: 10) { RequireNativeProof = true };

        switch (scenario)
        {
            case "unlisted-domain-tenants":
                request = request with { Domain = "tenants" };
                context.Request.Headers[BoundStreamReadProof.HeaderName] = BoundStreamReadProof.Issue(request, "memories", memoriesReadKey, now);
                break;
            case "unlisted-domain-memories-extra":
                request = request with { Domain = "memories-extra" };
                context.Request.Headers[BoundStreamReadProof.HeaderName] = BoundStreamReadProof.Issue(request, "memories", memoriesReadKey, now);
                break;
            case "missing-proof":
                break;
            case "wrong-proof":
                context.Request.Headers[BoundStreamReadProof.HeaderName] = "not-a-valid-proof.signature";
                break;
            case "foreign-proof-tenants-key":
                context.Request.Headers[BoundStreamReadProof.HeaderName] = BoundStreamReadProof.Issue(request, "memories", tenantsReadKey, now);
                break;
            case "foreign-proof-tenants-caller":
                context.Request.Headers[BoundStreamReadProof.HeaderName] = BoundStreamReadProof.Issue(request, "tenants", tenantsReadKey, now);
                break;
            case "command-proof-replayed":
            {
                var command = new SubmitCommandRequest(
                    SampleUlid, "tenant-a", "memories-cases", "agg-1", "ProbeCommand",
                    JsonSerializer.SerializeToElement(new { ok = true }), CorrelationId: "corr-replay");
                var bound = new BoundWorkloadCommandRequest(command, "user-1");
                string scopeDigest = Convert.ToHexString(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(bound, WebJson)));
                request = request with { AggregateId = scopeDigest };
                context.Request.Headers[BoundStreamReadProof.HeaderName] = BoundWorkloadCommandProof.Issue(bound, "memories", memoriesCommandKey, now);
                break;
            }
            case "tenant-mismatch-proof":
            {
                StreamReadRequest signedForTenantA = request with { Tenant = "tenant-a" };
                request = request with { Tenant = "tenant-b" };
                context.Request.Headers[BoundStreamReadProof.HeaderName] = BoundStreamReadProof.Issue(signedForTenantA, "memories", memoriesReadKey, now);
                break;
            }
            case "mismatched-tenant-header":
                context.Request.Headers[BoundStreamReadProof.HeaderName] = BoundStreamReadProof.Issue(request, "memories", memoriesReadKey, now);
                context.Request.Headers["X-Hexalith-Tenant"] = "tenant-b";
                break;
            case "mismatched-scope-header":
                context.Request.Headers[BoundStreamReadProof.HeaderName] = BoundStreamReadProof.Issue(request, "memories", memoriesReadKey, now);
                context.Request.Headers["X-Hexalith-Scope"] = "tenant-b";
                break;
            case "platform-tenants-on-tenants":
                request = request with { Tenant = "platform:tenants", Domain = "tenants" };
                context.Request.Headers["X-Hexalith-Scope"] = "platform:tenants";
                context.Request.Headers[BoundStreamReadProof.HeaderName] = BoundStreamReadProof.Issue(request, "memories", memoriesReadKey, now);
                break;
            case "platform-tenants-on-memories":
                request = request with { Tenant = "platform:tenants", Domain = "memories-cases" };
                context.Request.Headers["X-Hexalith-Scope"] = "platform:tenants";
                context.Request.Headers[BoundStreamReadProof.HeaderName] = BoundStreamReadProof.Issue(request, "memories", memoriesReadKey, now);
                break;
            case "platform-tenants-scope-header":
                context.Request.Headers["X-Hexalith-Scope"] = "platform:tenants";
                context.Request.Headers[BoundStreamReadProof.HeaderName] = BoundStreamReadProof.Issue(request, "memories", memoriesReadKey, now);
                break;
            case "metadata-only-false":
            case "metadata-only-empty":
                context.Request.Headers[BoundStreamReadProof.HeaderName] = BoundStreamReadProof.Issue(request, "memories", memoriesReadKey, now);
                break;
            default:
                throw new ArgumentOutOfRangeException(nameof(scenario), scenario, "Unknown scenario.");
        }

        var actorProxyFactory = Substitute.For<IActorProxyFactory>();
        var controller = CreateStreamsController(actorProxyFactory, configuration, context);
        IActionResult result = await controller.ReadWorkloadStreamAsync(request, cancellationToken);

        result.ShouldBeOfType<ForbidResult>(scenario);
        actorProxyFactory.DidNotReceiveWithAnyArgs().CreateActorProxy<IAggregateActor>(default!, default!);
    }

    [Fact]
    public async Task StreamReadProofReplayedOnBoundCommandReturnsForbidWithoutDispatchingAsync()
    {
        CancellationToken cancellationToken = TestContext.Current.CancellationToken;
        DateTimeOffset now = DateTimeOffset.UtcNow;
        var (gatewayConfig, memoriesReadKey, _, _) = await BindControllerFixtureAsync(includeExtraDomain: false);
        gatewayConfig["Authentication__BoundStreamRead__RequireProof__memories"].ShouldBe("true");
        IConfiguration configuration = BuildConfiguration(gatewayConfig);

        var command = new SubmitCommandRequest(
            SampleUlid, "tenant-a", "memories-cases", "agg-1", "ProbeCommand",
            JsonSerializer.SerializeToElement(new { ok = true }), CorrelationId: "corr-cmd-replay");
        var bound = new BoundWorkloadCommandRequest(command, "user-1");
        string scopeDigest = Convert.ToHexString(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(bound, WebJson)));
        string streamReadProof = BoundStreamReadProof.Issue(
            new StreamReadRequest("tenant-a", "memories-cases", scopeDigest), "memories", memoriesReadKey, now);

        var dispatcher = Substitute.For<IRequestDispatcher>();
        var context = CreateWorkloadContext("memories");
        context.Request.Headers[BoundWorkloadCommandProof.HeaderName] = streamReadProof;

        var controller = CreateCommandsController(dispatcher, configuration, context);
        (await controller.SubmitBoundWorkload(bound, cancellationToken)).ShouldBeOfType<ForbidResult>();

        var wrongHeaderContext = CreateWorkloadContext("memories");
        wrongHeaderContext.Request.Headers[BoundStreamReadProof.HeaderName] = streamReadProof;
        var wrongHeaderController = CreateCommandsController(dispatcher, configuration, wrongHeaderContext);
        (await wrongHeaderController.SubmitBoundWorkload(bound, cancellationToken)).ShouldBeOfType<ForbidResult>();

        await dispatcher.DidNotReceiveWithAnyArgs().SendAsync(Arg.Any<SubmitCommand>(), Arg.Any<CancellationToken>());
    }

    [Fact]
    public void DevelopmentRealmGrantsMemoriesStreamReadWithoutBoundOperations()
    {
        PlatformRealmContract contract = PlatformRealmContract.Load();
        PlatformRealmContract.Client declared = contract.Model.Clients.Single(client => client.Id == "memories");
        declared.BoundOperations.ShouldBeNull();
        declared.Operations.ShouldContain("eventstore:stream-read");

        var declarations = PlatformDeclarationSet.Load(CreateOptions(active: "memories"));
        var realm = PlatformLocalRealm.PrepareDevelopment(declarations, PlatformLocalRealmTests.RealmUrl.Port, PlatformLocalRealmTests.SyntheticTenant);
        using JsonDocument import = JsonDocument.Parse(realm.Import);
        JsonElement client = import.RootElement.GetProperty("clients").EnumerateArray()
            .Single(item => item.GetProperty("clientId").GetString() == "memories");

        string[] optionalScopes = client.GetProperty("optionalClientScopes").EnumerateArray()
            .Select(scope => scope.GetString()!).ToArray();
        optionalScopes.ShouldContain("eventstore-audience.eventstore");
        optionalScopes.ShouldContain("eventstore-operation.eventstore.stream-read");
        optionalScopes.ShouldContain("eventstore-operation.eventstore.command-submit");
        optionalScopes.ShouldContain("eventstore-operation.eventstore.command-status");
        optionalScopes.ShouldContain("eventstore-operation.eventstore.trusted-effect");

        if (client.TryGetProperty("attributes", out JsonElement attributes))
        {
            attributes.TryGetProperty("hexalith.workload-binding.workload", out _).ShouldBeFalse();
            attributes.TryGetProperty("hexalith.workload-binding.grants", out _).ShouldBeFalse();
        }

        if (client.TryGetProperty("protocolMappers", out JsonElement mappers))
        {
            mappers.EnumerateArray()
                .Select(mapper => mapper.GetProperty("protocolMapper").GetString())
                .ShouldNotContain("hexalith-workload-binding-v1");
        }

        realm.WorkloadBindingEnvironment(DateTimeOffset.UtcNow).Keys
            .Where(key => key.Contains("MEMORIES", StringComparison.OrdinalIgnoreCase))
            .ShouldBeEmpty();
    }

    [Fact]
    public void AllowInvocationRejectsInvalidInputsAndUnknownReceiver()
    {
        var (_, _, _, dapr) = LoadTopology(active: "memories");
        string aclBefore = dapr.AccessControl("eventstore", "default", "public").GetRawText();

        Should.Throw<ArgumentException>(() => dapr.AllowInvocation(" ", "memories", StreamReadPath, "POST"));
        Should.Throw<ArgumentException>(() => dapr.AllowInvocation("eventstore", "", StreamReadPath, "POST"));
        Should.Throw<ArgumentException>(() => dapr.AllowInvocation("eventstore", "memories", " ", "POST"));
        Should.Throw<ArgumentException>(() => dapr.AllowInvocation("eventstore", "memories", "api/v1/no-slash", "POST"));
        Should.Throw<ArgumentException>(() => dapr.AllowInvocation("eventstore", "memories", "/api/v1/*", "POST"));
        Should.Throw<ArgumentException>(() => dapr.AllowInvocation("eventstore", "memories", "/api/v1/{id}", "POST"));
        Should.Throw<ArgumentException>(() => dapr.AllowInvocation("eventstore", "memories", "/api/v1/with space", "POST"));
        Should.Throw<ArgumentNullException>(() => dapr.AllowInvocation("eventstore", "memories", StreamReadPath, null!));
        Should.Throw<ArgumentException>(() => dapr.AllowInvocation("eventstore", "memories", StreamReadPath));
        Should.Throw<ArgumentException>(() => dapr.AllowInvocation("eventstore", "memories", StreamReadPath, ""));
        Should.Throw<ArgumentException>(() => dapr.AllowInvocation("eventstore", "memories", StreamReadPath, "post"));
        Should.Throw<ArgumentException>(() => dapr.AllowInvocation("eventstore", "memories", StreamReadPath, "TRACE"));
        Should.Throw<InvalidDataException>(() => dapr.AllowInvocation("unknown-receiver", "memories", StreamReadPath, "POST"))
            .Message.ShouldContain("unknown-receiver");

        dapr.AccessControl("eventstore", "default", "public").GetRawText().ShouldBe(aclBefore);
    }

    private static PlatformCompositionOptions CreateOptions(string? active = null, bool? domainModule = null)
    {
        string root = PlatformTestRepository.Root;
        SourceMappingEntry[] entries = Directory.GetDirectories(Path.Combine(root, "references"), "Hexalith.*")
            .Select(path => Path.GetFileName(path)!)
            .Where(name => name != "Hexalith.Parties")
            .Select(name => new SourceMappingEntry(name, "source", PlatformTestRepository.ReferenceRoot(root, name)))
            .ToArray();
        string seed = Path.Combine(
            PlatformTestRepository.ReferenceRoot(root, "Hexalith.Builds"),
            "src", "hosts", "Hexalith.Builds.Module.EventStoreHost", "Hexalith.Builds.Module.EventStoreHost.csproj");
        return new PlatformCompositionOptions
        {
            PlatformRoot = root,
            Mapping = new SourceMapping(WorkspaceMode.Source, root, "Hexalith.Platform", entries, true),
            ActiveModule = active,
            DomainModule = domainModule,
            EventStoreSeedProject = seed,
        };
    }

    private static async Task<(PlatformCompositionOptions Options, IReadOnlyList<PlatformModuleDeclaration> Declarations, IReadOnlyList<PlatformServerBinding> Servers, PlatformDaprBindings Dapr)>
        LoadCompleteTopologyAsync(CancellationToken cancellationToken)
    {
        string root = PlatformTestRepository.Root;
        string manifest = Path.Combine(root, PlatformDeclarationSet.CompleteManifest);
        SourceMapping resolved = await WorkspaceRootResolver.ResolveAsync(manifest, WorkspaceMode.Source, cancellationToken);
        resolved.IdentityFindings.ShouldAllBe(finding => finding.RuleId == "HXW010");
        PlatformCompositionOptions options = new()
        {
            PlatformRoot = root,
            Mapping = resolved with { IdentityFindings = [] },
            ActiveModule = PlatformDeclarationSet.CompleteModule,
            DeclarationPaths = [manifest],
            UseGeneratedRealm = true,
            EnvironmentId = "memories-bound-stream-read-test",
        };
        IReadOnlyList<PlatformModuleDeclaration> declarations = PlatformDeclarationSet.Load(options);
        IReadOnlyList<PlatformServerBinding> servers = PlatformAppModel.Prepare(options);
        PlatformDaprBindings dapr = PlatformDaprBindings.Resolve(declarations);
        return (options, declarations, servers, dapr);
    }

    private static (PlatformCompositionOptions Options, IReadOnlyList<PlatformModuleDeclaration> Declarations, IReadOnlyList<PlatformServerBinding> Servers, PlatformDaprBindings Dapr)
        LoadTopology(string? active = null, bool? domainModule = null)
    {
        PlatformCompositionOptions options = CreateOptions(active, domainModule);
        IReadOnlyList<PlatformModuleDeclaration> declarations = PlatformDeclarationSet.Load(options);
        IReadOnlyList<PlatformServerBinding> servers = PlatformAppModel.Prepare(options);
        PlatformDaprBindings dapr = PlatformDaprBindings.Resolve(declarations);
        return (options, declarations, servers, dapr);
    }

    private static async Task<(Dictionary<string, string> Gateway, string MemoriesReadKey, string MemoriesCommandKey, string TenantsReadKey)>
        BindControllerFixtureAsync(bool includeExtraDomain)
    {
        var (options, _, servers, dapr) = LoadTopology(active: null);
        var participants = PlatformRoutingCatalogBootstrap.ResolveParticipants(options, servers, dapr);
        List<RouteRow> rows = [.. DefaultRows()];
        if (includeExtraDomain)
        {
            rows.Add(new("r-extra", "command", "memories-extra", "CmdExtra", "memories-domain-service"));
        }

        PlatformRoutingCatalogBootstrap bootstrap = PlatformRoutingCatalogBootstrap.Bind(
            options, participants, servers, CreateCatalog(BuildEnvelope(rows)), dapr, "/tmp/platform-memories-ctrl");
        Dictionary<string, Dictionary<string, string>> environments = await CaptureEnvironmentsAsync(bootstrap, servers);
        return (
            environments["eventstore"],
            environments["memories"]["Authentication__BoundStreamRead__PrivateKey"],
            environments["memories"]["EventStore__CommandGateway__BoundCommand__PrivateKeyPkcs8Base64"],
            environments["tenants"]["Authentication__BoundStreamRead__PrivateKey"]);
    }

    private static IConfiguration BuildConfiguration(
        IReadOnlyDictionary<string, string> gatewayEnvironment,
        IReadOnlyDictionary<string, string?>? overrides = null)
    {
        var values = new Dictionary<string, string?>(StringComparer.OrdinalIgnoreCase);
        foreach (var (key, value) in gatewayEnvironment)
        {
            values[key.Replace("__", ":", StringComparison.Ordinal)] = value;
        }

        if (overrides is not null)
        {
            foreach (var (key, value) in overrides)
            {
                values[key] = value;
            }
        }

        return new ConfigurationBuilder().AddInMemoryCollection(values).Build();
    }

    private static DefaultHttpContext CreateWorkloadContext(string caller)
    {
        var context = new DefaultHttpContext
        {
            User = new ClaimsPrincipal(new ClaimsIdentity(
            [
                new Claim(EventStoreWorkloadAuthenticationDefaults.WorkloadClaimType, caller),
                new Claim(ClaimTypes.NameIdentifier, "workload:" + caller),
            ], "DaprInternal")),
        };
        context.Request.Scheme = "http";
        context.Request.Host = new HostString("localhost");
        return context;
    }

    private static StreamsController CreateStreamsController(
        IActorProxyFactory actorProxyFactory,
        IConfiguration configuration,
        HttpContext context)
        => new StreamsController(
            actorProxyFactory,
            Substitute.For<Hexalith.EventStore.Authorization.ITenantValidator>(),
            Substitute.For<IRbacValidator>(),
            NullLogger<StreamsController>.Instance,
            null,
            configuration)
        {
            ControllerContext = new ControllerContext { HttpContext = context },
        };

    private static CommandsController CreateCommandsController(
        IRequestDispatcher dispatcher,
        IConfiguration configuration,
        HttpContext context)
        => new CommandsController(
            dispatcher,
            new ExtensionMetadataSanitizer(Options.Create(new ExtensionMetadataOptions())),
            NullLogger<CommandsController>.Instance,
            configuration: configuration)
        {
            ControllerContext = new ControllerContext { HttpContext = context },
        };

    private static async Task<Dictionary<string, Dictionary<string, string>>> CaptureEnvironmentsAsync(
        PlatformRoutingCatalogBootstrap bootstrap,
        IReadOnlyList<PlatformServerBinding> servers)
    {
        IDistributedApplicationBuilder builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions { DisableDashboard = true });
        var result = new Dictionary<string, Dictionary<string, string>>(StringComparer.Ordinal);
        foreach (PlatformServerBinding server in servers)
        {
            IResourceBuilder<ProjectResource> resource = builder.AddResource(new ProjectResource(server.ResourceId));
            bootstrap.Configure(resource, server);
            var raw = new Dictionary<string, object>(StringComparer.Ordinal);
            foreach (EnvironmentCallbackAnnotation callback in resource.Resource.Annotations.OfType<EnvironmentCallbackAnnotation>())
            {
                await callback.Callback(new EnvironmentCallbackContext(builder.ExecutionContext, resource.Resource, raw, TestContext.Current.CancellationToken));
            }

            result[server.ResourceId] = raw.ToDictionary(pair => pair.Key, pair => (string)pair.Value, StringComparer.Ordinal);
        }

        return result;
    }

    private static void AssertRenderedMemoriesAcl(string json)
    {
        using JsonDocument document = JsonDocument.Parse(json);
        JsonElement policy = document.RootElement.GetProperty("spec").GetProperty("accessControl").GetProperty("policies")
            .EnumerateArray().Single(entry => entry.GetProperty("appId").GetString() == "memories");
        policy.GetProperty("defaultAction").GetString().ShouldBe("deny");
        JsonElement[] operations = policy.GetProperty("operations").EnumerateArray().ToArray();
        operations.Select(operation => operation.GetProperty("name").GetString()).Order(StringComparer.Ordinal)
            .ShouldBe([BoundCommandPath, StreamReadPath]);
        operations.ShouldAllBe(operation => operation.GetProperty("action").GetString() == "allow"
            && operation.GetProperty("httpVerb").EnumerateArray().Select(verb => verb.GetString()).SequenceEqual(new[] { "POST" }));
    }

    private static PlatformRoutingCatalog CreateCatalog(RouteCatalogEnvelope envelope)
        => new("test-env-catalog", "/tmp/test-env-catalog", "/tmp/test-env-catalog/catalog.json", new string('b', 64), envelope, [], []);

    private static RouteRow[] DefaultRows(bool includeCompleteOwnerQueries = false)
    {
        List<RouteRow> rows =
        [
            new("r-cases", "command", "memories-cases", "CmdCases", "memories-domain-service"),
            new("r-units", "command", "memories-memory-units", "CmdUnits", "memories-domain-service"),
            new("r-tenants", "command", "memories-tenants", "CmdTenants", "memories-domain-service"),
            new("r-tenant-domain", "command", "tenants", "CmdTenant", "tenants"),
        ];
        if (includeCompleteOwnerQueries)
        {
            rows.Add(new("r-conv-detail", "query", "conversations", "conversation-detail", "conversation"));
            rows.Add(new("r-conv-advisory", "query", "conversations", "Hexalith.Conversations.Queries.GetConversationAdvisoryMetadata.v1", "conversation"));
            rows.Add(new("r-folders-auth", "query", "folders", "Hexalith.Folders.Queries.AuthorizeFolderRead.v1", "folders"));
            rows.Add(new("r-tenants-auth", "query", "tenants", "Hexalith.Tenants.Contracts.Queries.ResolveTenantOwnerAuthority", "tenants"));
            rows.Add(new("r-parties-auth", "query", "party", "Hexalith.Parties.Contracts.Queries.ResolveChatBotPartyAuthority", "parties"));
        }

        return [.. rows];
    }

    private static RouteCatalogEnvelope BuildEnvelope(IEnumerable<RouteRow> rows)
    {
        RouteRow[] items = [.. rows];
        return new RouteCatalogEnvelope(
            3, 1, "Development", false,
            items.Select(row => new RouteContractDeclaration(
                row.RouteId, row.Kind, row.Domain, row.MessageType, null, "v1", null, "workload",
                row.Kind == "query" ? "domain-service:query" : "domain-service:process", null, [])).ToArray(),
            items.Select(row => new RouteCatalogEntry(
                row.RouteId, 1, "digest-" + row.RouteId, row.AppId,
                row.Kind == "query" ? "query" : "process", "v1", "workload",
                row.Kind == "query" ? "domain-service:query" : "domain-service:process", false)).ToArray(),
            [], "route-digest", "idempotency-digest");
    }

    private sealed record RouteRow(string RouteId, string Kind, string Domain, string MessageType, string AppId);
}
