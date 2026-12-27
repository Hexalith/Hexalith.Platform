#if HEXALITH_WORKS_REGISTRY_UI
namespace Hexalith.Platform.Identity.Tests;

using System.Text.Json;
using System.Reflection;
using Hexalith.EventStore.Extensions;
using Hexalith.EventStore.Client.Routing;
using Hexalith.EventStore.DomainService;
using Hexalith.EventStore.Server.Configuration;
using Hexalith.EventStore.Server.Routing;
using ArchivedCommand = Hexalith.EventStore.Contracts.Commands.ArchivedCommand;
using CommandStatus = Hexalith.EventStore.Contracts.Commands.CommandStatus;
using CommandStatusRecord = Hexalith.EventStore.Contracts.Commands.CommandStatusRecord;
using Hexalith.EventStore.Contracts.Routing;
using Hexalith.EventStore.Server.Pipeline;
using Hexalith.EventStore.Server.Projections;
using Hexalith.EventStore.ServiceDefaults.Routing;
using Hexalith.Works.Server.Aggregates;
using System.Net;
using Hexalith.EventStore.Authentication;
using Microsoft.AspNetCore.Builder;
using Dapr.Actors;
using Dapr.Actors.Client;
using Hexalith.EventStore.Authorization;
using Hexalith.EventStore.Contracts.Streams;
using Hexalith.EventStore.Server.Actors;
using Hexalith.EventStore.Server.Commands;
using Microsoft.Extensions.Configuration;
using Hexalith.EventStore.Configuration;
using Hexalith.EventStore.Controllers;
using Hexalith.EventStore.Models;
using Hexalith.EventStore.Server.Pipeline.Commands;
using Hexalith.EventStore.ServiceDefaults.Authentication;
using Hexalith.EventStore.Validation;
using Hexalith.Works.Contracts.Commands;
using Hexalith.Works.Contracts.ValueObjects;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.Features;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.Controllers;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Logging.Abstractions;
using Microsoft.Extensions.Options;
using Microsoft.IdentityModel.Tokens;
using NSubstitute;
using Shouldly;

public sealed partial class WorksRegistryServerTests
{
    private static object[] Excluded(TenantId tenant, WorkItemId root)
    {
        var child = new WorkItemId("child");
        var childRequest = new ChildRequest(tenant, root, child, new Obligation("Synthetic child"));
        var admission = new ChildAdmission("req", childRequest, null, ChildAdmission.ComputeDigest("req", childRequest, null));
        var authorized = new ChildAuthorization(admission, "reservation", 1);
        var unit = new Hexalith.Works.Contracts.ValueObjects.Unit("point");
        return [
            new SpawnChild(tenant, root, child, "Synthetic child"), new QueueWorkItem(tenant, root),
            new SuspendWorkItem(tenant, root), new ResumeWorkItem(tenant, root), new CompleteWorkItem(tenant, root),
            new ReportProgress(tenant, root, 1, unit), new ReEstimate(tenant, root, 3, unit),
            new RescheduleWorkItem(tenant, root, new WorkItemSchedule(DueDate: new DateOnly(2030, 1, 1))),
            new LinkConversation(tenant, root, new ConversationCorrelationId("conversation")), new CancelWorkItem(tenant, root),
            new RejectWorkItem(tenant, root), new ExpireWorkItem(tenant, root), new AdmitChild("req", childRequest),
            new RecordChildConflict(tenant, root, "req", admission.Digest,
                ChildAdmission.ComputeDigest("req", childRequest with { Unit = unit }, null)),
            new ReserveWorkTreeEdge(admission, 1), new AuthorizeChildCreation(admission, 2), new AttachWorkTreeEdge(authorized, 1),
        ];
    }

    private static bool IsTree(object value) => value is RequestChild or ReserveWorkTreeEdge or AuthorizeChildCreation or AttachWorkTreeEdge;

    // The real handler, admission catalog and gateway share an isolated actor transport.
    // Carry the execution version through the SDK wire format just as the actor does.
    private static void Join(IRequestDispatcher dispatcher, ICommandArchiveStore archive, ICommandStatusStore status)
    {
        var path = Environment.GetEnvironmentVariable("WORKS_REGISTRY_CATALOG").ShouldNotBeNull();
        var root = Environment.GetEnvironmentVariable("WORKS_REGISTRY_DIGEST").ShouldNotBeNull();
        var snapshot = new CommittedRouteCatalogSnapshot(File.ReadAllBytes(path), root, 1);
        var authority = Substitute.For<IRouteCatalogAuthority>();
        authority.AcquireAsync(Arg.Any<CancellationToken>()).Returns(_ => new RouteCatalogDispatchLease(snapshot, () => Task.CompletedTask));
        var router = Substitute.For<ICommandRouter>();
        router.RouteCommandAsync(Arg.Any<SubmitCommand>(), Arg.Any<CancellationToken>()).Returns(call =>
        {
            var envelope = JsonSerializer.SerializeToElement(call.Arg<SubmitCommand>().ToCommandEnvelope());
            string version = envelope.GetProperty("StatusVersion").GetString().ShouldNotBeNull();
            return JsonSerializer.Deserialize<CommandProcessingResult>(
                JsonSerializer.Serialize(new { Accepted = true, EventCount = 1, StatusVersion = version }))!;
        });
        var receipts = new Dictionary<string, CommandStatusOwnership>();
        var payloads = new Dictionary<CommandStatusOwnership, ArchivedCommand>();
        archive.ReadStatusOwnershipAsync(Tenant, Arg.Any<string>(), Arg.Any<CancellationToken>())
            .Returns(call => receipts.GetValueOrDefault(call.ArgAt<string>(1)));
        archive.WriteOwnedCommandAsync(Arg.Any<ArchivedCommand>(), Arg.Any<Guid>(), Arg.Any<CancellationToken>()).Returns(call =>
        {
            var c = call.Arg<ArchivedCommand>();
            var receipt = new CommandStatusOwnership(c.StatusEnrollment!.Value, Tenant, c.MessageId!, c.Domain, c.AggregateId,
                c.CommandType, c.CorrelationId!, DateTimeOffset.UtcNow.AddMinutes(1), call.Arg<Guid>()) { SchemaVersion = 1 };
            receipts.Add(c.MessageId!, receipt);
            payloads.Add(receipt, c);
            return receipt;
        });
        archive.ReadOwnedCommandAsync(Arg.Any<CommandStatusOwnership>(), Arg.Any<CancellationToken>())
            .Returns(call => payloads.GetValueOrDefault(call.Arg<CommandStatusOwnership>()));
        status.ObserveOwnedStatusAsync(Arg.Any<CommandStatusOwnership>(), Arg.Any<CancellationToken>()).Returns(call =>
        {
            var receipt = call.Arg<CommandStatusOwnership>();
            return payloads.ContainsKey(receipt) && receipts[receipt.MessageId] == receipt
                ? CommandStatusObservation.Found(new CommandStatusRecord(CommandStatus.Completed, DateTimeOffset.UtcNow,
                    receipt.AggregateId, 1, null, null, null, receipt.MessageId, receipt.CorrelationId) { Domain = receipt.Domain })
                : CommandStatusObservation.NotFound();
        });
        var handler = new SubmitCommandHandler(authority, status, archive, router, null, null,
            new NoOpProjectionUpdateOrchestrator(), NullLogger<SubmitCommandHandler>.Instance);
        dispatcher.SendAsync(Arg.Any<SubmitCommand>(), Arg.Any<CancellationToken>())
            .Returns(call => handler.Handle(call.Arg<SubmitCommand>(), call.Arg<CancellationToken>()));
    }

    [Fact]
    public async Task JoinedActorRequiresPrivateAuthorityAndMatchingWriter()
    {
        string work = Environment.GetEnvironmentVariable("WORKS_REGISTRY_REHEARSAL").ShouldNotBeNull();
        var binding = JsonSerializer.Deserialize<Dictionary<string, string>>(
            File.ReadAllBytes(Path.Combine(work, "bootstrap.json"))).ShouldNotBeNull();
        var builder = Settings();
        foreach (var pair in binding)
            builder.Configuration[pair.Key.Replace("__", ":", StringComparison.Ordinal)] = pair.Value;
        builder.Configuration["Platform:Works:RegistryAuditDirectory"] = _root;
        builder.Configuration["Platform:Works:DelegationDirectory"] = _root;
        builder.Logging.ClearProviders();
        builder.Services.AddDaprClient();
        builder.Services.AddEventStore();
        builder.Services.AddEventStoreServer(builder.Configuration);
        builder.Services.AddEventStoreRunScopedCatalogGateway(builder.Configuration);
#if HEXALITH_REGISTRY_PACKAGE_CHECK
        // Load the compiled host without invoking its entry point. Run once per import in a fresh process.
        var assembly = Assembly.LoadFrom(Environment.GetEnvironmentVariable("WORKS_REGISTRY_ACTOR").ShouldNotBeNull());
        var actor = assembly.GetType("WorksRegistryActorServices", throwOnError: true)!;
        var gateway = assembly.GetType("WorksRegistryUiGateway", throwOnError: true)!;
        const BindingFlags Methods = BindingFlags.Static | BindingFlags.NonPublic;
        var register = actor.GetMethod("Register", Methods)!.CreateDelegate<Action<WebApplicationBuilder, bool>>();
        var verify = actor.GetMethod("Verify", Methods)!.CreateDelegate<Action<IServiceProvider>>();
        foreach (string? disabled in new string?[] { null, "false" })
        {
            builder.Configuration["Platform:Works:RegistryUi:Enabled"] = disabled;
            Should.Throw<InvalidOperationException>(() => register(builder, true))
                .Message.ShouldBe("DependencyNotAvailable: Registry UI package authority.");
        }
        builder.Configuration["Platform:Works:RegistryUi:Enabled"] = "true";
#else
        var gateway = typeof(WorksRegistryUiGateway);
        Action<WebApplicationBuilder, bool> register = WorksRegistryActorServices.Register;
        Action<IServiceProvider> verify = WorksRegistryActorServices.Verify;
#endif
        Should.Throw<InvalidOperationException>(() => register(builder, true));
        var selected = SelectedStart();
        await WorksRegistryUiGateway.BootstrapAsync(builder, true, _ => Task.FromResult(
            WorksRegistryRunAuthority.ForGateway(selected, (_, _, _, _) => Task.FromResult<WorksRegistryStart?>(selected))));
        const string Owner = "EventStore:RouteCatalog:DevelopmentBootstrap:OwnerAssemblies:0";
        string writer = builder.Configuration[Owner].ShouldNotBeNull();
        builder.Configuration[Owner] = Path.Combine(_root, "Hexalith.Works.dll");
        File.WriteAllBytes(builder.Configuration[Owner]!, []);
        File.WriteAllBytes(Path.Combine(_root, "Hexalith.Works.Server.dll"), [1]);
        Should.Throw<InvalidOperationException>(() => register(builder, true))
            .Message.ShouldBe("DependencyNotAvailable: Registry writer binding.");
        builder.Configuration[Owner] = writer;
        register(builder, true);
        builder.Services.Count(d => d.ServiceType == gateway).ShouldBe(1);
        await using var app = builder.Build();
        const string Bootstrap = "EventStore:RouteCatalog:DevelopmentBootstrap:";
        string path = builder.Configuration[Bootstrap + "CatalogPath"].ShouldNotBeNull();
        string root = builder.Configuration[Bootstrap + "RootDigest"].ShouldNotBeNull();
        var catalog = RouteCatalogCodec.Decode(File.ReadAllBytes(path), root);
        // A valid catalog with fresh digests can still disagree with the installed policy.
        var entries = catalog.Idempotency.ToArray();
        var altered = entries[0] with { RetentionTier = entries[0].RetentionTier == "mutation" ? "commit" : "mutation" };
        entries[0] = altered with { ContentDigest = RouteCatalogCodec.ComputeIdempotencyEntryDigest(altered) };
        var changed = RouteCatalogCodec.Seal(catalog with { Idempotency = entries });
        string drift = Path.Combine(_root, "drift.json");
        File.WriteAllBytes(drift, RouteCatalogCodec.Encode(changed));
        app.Configuration[Bootstrap + "CatalogPath"] = drift;
        app.Configuration[Bootstrap + "RootDigest"] = RouteCatalogCodec.ComputeRootDigest(changed);
        Should.Throw<InvalidOperationException>(() => verify(app.Services))
            .Message.ShouldBe("DependencyNotAvailable: Works Registry declared adapters differ from catalog.");
        app.Configuration[Bootstrap + "CatalogPath"] = path;
        app.Configuration[Bootstrap + "RootDigest"] = root;
        verify(app.Services);
        using var scope = app.Services.CreateScope();
        var intents = scope.ServiceProvider.GetServices<IIdempotencyIntentAdapter>()
            .Cast<IDeclaredIdempotencyIntentAdapter>()
            .Select(a => DevelopmentIdempotencyBindings.Bind(a.Declaration, catalog.Generation))
            .ToDictionary(i => i.CommandType, i => i.ContentDigest);
        intents.Count.ShouldBe(21);
        File.WriteAllText(Environment.GetEnvironmentVariable("WORKS_REGISTRY_SELECTION").ShouldNotBeNull(),
            JsonSerializer.Serialize(new { root, intents }));
        using var observation = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(_root, "registry-eventstore.json")));
        observation.RootElement.GetProperty("catalogSha256").GetString().ShouldBe(
            Convert.ToHexStringLower(System.Security.Cryptography.SHA256.HashData(File.ReadAllBytes(Path.Combine(work, "catalog.json")))));
    }

    [Fact]
    public void RegistryCatalogAndLoadedOwnersMatchTheSelection()
    {
        string path = Environment.GetEnvironmentVariable("WORKS_REGISTRY_CATALOG").ShouldNotBeNull();
        string root = Environment.GetEnvironmentVariable("WORKS_REGISTRY_DIGEST").ShouldNotBeNull();
        var catalog = RouteCatalogCodec.Decode(File.ReadAllBytes(path), root);
        catalog.Idempotency.Count.ShouldBe(21);
        var snapshot = new CommittedRouteCatalogSnapshot(File.ReadAllBytes(path), root, 1);
        foreach (var intent in catalog.Idempotency)
        {
            var route = snapshot.Resolve("command", Tenant, intent.Domain, intent.CommandType);
            snapshot.Admission(route.Declaration).ContentDigest.ShouldBe(intent.ContentDigest);
        }
#if HEXALITH_REGISTRY_PACKAGE_CHECK
        var ownerLock = Hexalith.Platform.CatalogArtifacts.OwnerPackageLock.Load(
            Environment.GetEnvironmentVariable("WORKS_REGISTRY_LOCK").ShouldNotBeNull());
        var identities = ownerLock.VerifyAssemblies([typeof(RegistryUiCommandPolicy).Assembly, typeof(CreateWorkItem).Assembly,
            typeof(CommandsController).Assembly, typeof(SubmitCommandHandler).Assembly],
            [Environment.GetEnvironmentVariable("NUGET_PACKAGES").ShouldNotBeNull()]);
        identities.Count.ShouldBe(4);
#endif
    }

    [Fact]
    public async Task ConfidentialRequestsReachAuthenticatedMvcRoutesWithoutAListener()
    {
        if (!OperatingSystem.IsLinux()) return;
        await using var peers = new Peers(this);
        RequestDelegate? handle = null;
        System.Net.Http.Headers.AuthenticationHeaderValue? approvedBearer = null;
        IServiceProvider? provider = null;
        await using var confidential = await peers.BindAsync(Send);
        var builder = Settings();
        builder.Logging.ClearProviders();
        var services = builder.Services;
        await WorksRegistryUiGateway.BootstrapAsync(builder, true, peers.Gateway.GatewayAsync);
        var authority = (IWorksRegistryAuthority)services.Single(s =>
            s.ServiceType == typeof(IWorksRegistryAuthority)).ImplementationInstance!;
        await RefusesAsync(() => WorksRegistryUiGateway.BootstrapAsync(builder, true, peers.Gateway.GatewayAsync));
        services.AddControllers().AddApplicationPart(typeof(CommandsController).Assembly);
        services.AddEventStoreHttpHostSecurity();
        services.AddAuthentication("Bearer").AddJwtBearer(options =>
        {
            new ConfigureJwtBearerOptions(Options.Create(new EventStoreAuthenticationOptions
            {
                AllowedAlgorithms = [SecurityAlgorithms.RsaSha256],
                Authority = Issuer, Issuer = Issuer, Audience = "hexalith-eventstore", RequireHttpsMetadata = false,
            }), NullLoggerFactory.Instance).Configure(options);
            // Pin discovery locally so no listener or external service is needed.
            options.Authority = null;
            options.TokenValidationParameters.IssuerSigningKey = authority.VerificationKey;
        });
        WorksRegistryUiGateway.Register(services, builder.Configuration);
        var dispatcher = Substitute.For<IRequestDispatcher>();
        var archive = Substitute.For<ICommandArchiveStore>();
        var status = Substitute.For<ICommandStatusStore>();
        var proxies = Substitute.For<IActorProxyFactory>();
        var actor = Substitute.For<IAggregateActor>();
        proxies.CreateActorProxy<IAggregateActor>(Arg.Any<ActorId>(), "AggregateActor", Arg.Any<ActorProxyOptions?>()).Returns(actor);
        actor.GetStreamMetadataAsync().Returns(new AggregateStreamMetadata(true, 1));
        actor.ReadEventsRangeAsync(1, null, 101).Returns([]);
        services.AddSingleton(proxies);
        services.AddSingleton<Hexalith.EventStore.Authorization.ITenantValidator, ClaimsTenantValidator>();
        services.AddSingleton<IRbacValidator, ClaimsRbacValidator>();
        services.AddSingleton(dispatcher);
        services.AddSingleton(archive);
        services.AddSingleton(status);
        services.AddSingleton(new ExtensionMetadataSanitizer(Options.Create(new ExtensionMetadataOptions())));
        Join(dispatcher, archive, status);
        services.Count(d => d.ServiceType == typeof(WorksRegistryUiGateway)).ShouldBe(1);
        Should.Throw<InvalidOperationException>(() => WorksRegistryUiGateway.Register(services, builder.Configuration));
        await using var app = builder.Build();
        var pipeline = new ApplicationBuilder(app.Services);
        pipeline.UseRouting();
        pipeline.UseAuthentication();
        pipeline.UseAuthorization();
        pipeline.UseEndpoints(endpoints => endpoints.MapControllers());
        handle = pipeline.Build();
        provider = app.Services;
        async Task<HttpResponseMessage> Send(HttpRequestMessage request)
        {
            if (request.RequestUri!.Host == "127.0.0.1") return await WithIntrospectionAsync(request);
            approvedBearer ??= request.Headers.Authorization;
            await using var scope = provider!.CreateAsyncScope();
            var http = new DefaultHttpContext { RequestServices = scope.ServiceProvider, RequestAborted = Token };
            http.Request.Method = request.Method.Method;
            http.Request.Scheme = "https";
            http.Features.Set(Substitute.For<ITlsConnectionFeature>());
            http.Request.Host = new HostString(request.RequestUri.Host);
            http.Request.Path = request.RequestUri.AbsolutePath;
            foreach (var header in request.Headers) http.Request.Headers[header.Key] = header.Value.ToArray();
            if (request.Content is not null)
            {
                var bytes = await request.Content.ReadAsByteArrayAsync(Token);
                http.Request.Body = new MemoryStream(bytes);
                http.Request.ContentLength = bytes.Length;
                http.Request.ContentType = "application/json";
            }
            using var response = new MemoryStream();
            http.Response.Body = response;
            http.Features.Set(Substitute.For<Microsoft.AspNetCore.Http.Features.IHttpMaxRequestBodySizeFeature>());
            await handle!(http);
            return new HttpResponseMessage((HttpStatusCode)http.Response.StatusCode) { Content = new ByteArrayContent(response.ToArray()) };
        }
        var server = confidential.Server;
        await LoginAsync(server);
        var tenant = new TenantId(Tenant);
        var root = new WorkItemId("root");
        var binding = new ExecutorBinding(new PartyId("operator"), Channel.Cli, AuthorityLevel.Contribute);
        object[] commands = [new CreateWorkItem(tenant, root, "Synthetic root"), new AssignWorkItem(tenant, root, binding),
            new ClaimWorkItem(tenant, root, binding), new RequestChild("req", new ChildRequest(tenant, root,
                new WorkItemId("child"), new Obligation("Synthetic child")))];
        foreach (object command in commands)
        {
            string type = command.GetType().Name;
            bool tree = command is RequestChild;
            string id = await server.SubmitAsync(new SubmitCommandRequest(type, Tenant, tree ? "work-tree" : "work",
                tree ? "registry" : "root", type, JsonSerializer.SerializeToElement(command)), Token);
            (await server.StatusAsync(id, Token)).ShouldBe("Completed");
        }
        foreach (object command in Excluded(tenant, root))
        {
            string type = command.GetType().Name;
            bool tree = IsTree(command);
            var body = new SubmitCommandRequest(type, Tenant, tree ? "work-tree" : "work",
                tree ? "registry" : "root", type, JsonSerializer.SerializeToElement(command));
            using var request = new HttpRequestMessage(HttpMethod.Post, "https://gateway.invalid/api/v1/commands")
            {
                Content = System.Net.Http.Json.JsonContent.Create(body),
            };
            request.Headers.Authorization = approvedBearer.ShouldNotBeNull();
            using var denied = await Send(request);
            denied.StatusCode.ShouldBe(HttpStatusCode.Forbidden);
        }
        await server.ReadAsync("work", "root", 1, Token);
        await server.RenewAsync(Token);
        await server.ReadAsync("work-tree", "registry", 1, Token);
        await actor.Received(2).ReadEventsRangeAsync(1, null, 101);
        _current = false;
        await RefusesAsync(() => server.StatusAsync("CreateWorkItem", Token));
        await dispatcher.Received(4).SendAsync(Arg.Any<SubmitCommand>(), Arg.Any<CancellationToken>());
        await status.Received(8).ObserveOwnedStatusAsync(Arg.Any<CommandStatusOwnership>(), Arg.Any<CancellationToken>());
        await status.DidNotReceiveWithAnyArgs().ReadStatusAsync(default!, default!, Token);
    }

    [Fact]
    public async Task JoinedGatewayChecksSignedIdentityAndOwnerShapeBeforeMediator()
    {
        var selected = SelectedStart();
        IWorksRegistryAuthority approval = WorksRegistryRunAuthority.ForGateway(selected,
            (_, _, _, _) => Task.FromResult(_current ? selected : null));
        Guid enrollmentId = approval.EnrollmentId;
        var services = new ServiceCollection();
        services.AddLogging();
        services.AddAuthentication("Bearer").AddJwtBearer(options =>
        {
            options.MapInboundClaims = false;
            options.Events.OnTokenValidated = HumanClaimsNormalization.OnHumanTokenValidatedAsync;
            options.TokenValidationParameters = new TokenValidationParameters
            {
                ValidIssuer = Issuer, ValidAudience = "hexalith-eventstore",
                IssuerSigningKey = new RsaSecurityKey(_key.ExportParameters(false)),
            };
        });
        var settings = new ConfigurationManager();
        settings["Platform:Works:RegistryUi:Enabled"] = "true";
        settings["Platform:Works:RegistryUi:RedirectUri"] = Redirect;
        settings["Platform:Works:RegistryAdmission"] = "true";
        settings["Platform:Works:SyntheticTenantId"] = Tenant;
        var archive = Substitute.For<ICommandArchiveStore>();
        services.AddSingleton(archive);
        Should.Throw<InvalidOperationException>(() => WorksRegistryUiGateway.Register(services, settings));
        services.AddSingleton<IWorksRegistryAuthority>(Confidential(selected));
        Should.Throw<InvalidOperationException>(() => WorksRegistryUiGateway.Register(services, settings));
        services.RemoveAt(services.Count - 1);
        services.AddSingleton(approval);
        var workload = new JwtBearerEvents();
        var unchanged = workload.OnTokenValidated;
        services.Configure<JwtBearerOptions>(EventStoreWorkloadAuthenticationDefaults.WorkloadScheme,
            options => options.Events = workload);
        settings["Platform:Works:SyntheticTenantId"] = "other";
        Should.Throw<InvalidOperationException>(() => WorksRegistryUiGateway.Register(services, settings));
        settings["Platform:Works:SyntheticTenantId"] = Tenant;
        settings["Platform:Works:SyntheticIdentity"] = "true";
        Should.Throw<InvalidOperationException>(() => WorksRegistryUiGateway.Register(services, settings));
        settings["Platform:Works:SyntheticIdentity"] = "false";
        WorksRegistryUiGateway.Register(services, settings);
        await using var provider = services.BuildServiceProvider();
        provider.GetRequiredService<IOptionsMonitor<JwtBearerOptions>>()
            .Get(EventStoreWorkloadAuthenticationDefaults.WorkloadScheme)
            .Events.OnTokenValidated.ShouldBeSameAs(unchanged);

        async Task<DefaultHttpContext> AuthenticateAsync(string signed, bool expected, Type? controllerType = null,
            string method = nameof(CommandsController.Submit), string scheme = "https", string host = "gateway.invalid",
            bool tls = true, string? forwarded = null)
        {
            var scope = provider.CreateAsyncScope();
            var http = new DefaultHttpContext { RequestServices = scope.ServiceProvider };
            http.Request.Scheme = scheme;
            http.Request.Host = new HostString(host);
            if (forwarded is not null) http.Request.Headers[forwarded] = "inert";
            if (tls) http.Features.Set(Substitute.For<ITlsConnectionFeature>());
            http.SetEndpoint(new Endpoint(null, new EndpointMetadataCollection(new ControllerActionDescriptor
            {
                MethodInfo = (controllerType ?? typeof(CommandsController)).GetMethod(method)!,
            }), "submit"));
            http.Request.Headers.Authorization = "Bearer " + signed;
            var result = await http.AuthenticateAsync(JwtBearerDefaults.AuthenticationScheme);
            result.Succeeded.ShouldBe(expected);
            if (expected) http.User = result.Principal!;
            await scope.DisposeAsync();
            http.RequestServices = provider;
            return http;
        }

        foreach (var header in new[] { "Forwarded", "X-Forwarded-Proto", "X-Client-Cert", "X-Original-Host", "Via" })
            await AuthenticateAsync(Signed(), false, forwarded: header);
        await AuthenticateAsync(Signed(), false, scheme: "http");
        await AuthenticateAsync(Signed(), false, host: "other.invalid");
        await AuthenticateAsync(Signed(), false, tls: false);
        await AuthenticateAsync(Signed(c => c["eventstore:surface"] = new[] { "ui", "ui" }), false);
        await AuthenticateAsync(Signed(c => c["act"] = "workload"), false);
        await AuthenticateAsync(Signed(c => c["azp"] = "other"), false);
        var context = await AuthenticateAsync(Signed(), true);
        var dispatcher = Substitute.For<IRequestDispatcher>();
        var status = Substitute.For<ICommandStatusStore>();
        Join(dispatcher, archive, status);
        var controller = new CommandsController(dispatcher, new ExtensionMetadataSanitizer(Options.Create(new ExtensionMetadataOptions())),
            NullLogger<CommandsController>.Instance) { ControllerContext = new ControllerContext { HttpContext = context } };
        var tenant = new TenantId(Tenant);
        var root = new WorkItemId("root");
        var create = new CreateWorkItem(tenant, root, "Synthetic root");
        var request = new SubmitCommandRequest("id", Tenant, "work", "root", nameof(CreateWorkItem),
            JsonSerializer.SerializeToElement(create));
        var childRequest = new ChildRequest(tenant, root, new WorkItemId("child"), new Obligation("Synthetic child"));
        SubmitCommandRequest Envelope(object payload) => request with
        {
            CommandType = payload.GetType().Name,
            Domain = IsTree(payload) ? "work-tree" : "work",
            AggregateId = IsTree(payload) ? "registry" : "root",
            Payload = JsonSerializer.SerializeToElement(payload),
        };
        foreach (object command in Excluded(tenant, root))
            (await controller.Submit(Envelope(command), Token)).ShouldBeOfType<ForbidResult>();
        var parented = create with { Parent = new ParentWorkItemReference(tenant, new WorkItemId("other")) };
        (await controller.Submit(request with { Payload = JsonSerializer.SerializeToElement(parented) }, Token)).ShouldBeOfType<ForbidResult>();
        dispatcher.ReceivedCalls().ShouldBeEmpty();
        (await controller.Submit(request, Token)).ShouldBeOfType<AcceptedResult>();
        await dispatcher.Received(1).SendAsync(Arg.Is<SubmitCommand>(c => c.StatusEnrollment == enrollmentId
            && c.AuthenticatedSubject == "human"), Token);
        var binding = new ExecutorBinding(new PartyId("operator"), Channel.Cli, AuthorityLevel.Contribute);
        object[] permitted = [create, new AssignWorkItem(tenant, root, binding), new ClaimWorkItem(tenant, root, binding),
            new RequestChild("req", childRequest)];
        foreach (object command in permitted.Skip(1))
            (await controller.Submit(Envelope(command) with { MessageId = command.GetType().Name }, Token)).ShouldBeOfType<AcceptedResult>();
        await dispatcher.Received(4).SendAsync(Arg.Is<SubmitCommand>(c => c.StatusEnrollment == enrollmentId), Token);

        var submitted = dispatcher.ReceivedCalls().Select(call => call.GetArguments()[0]).OfType<SubmitCommand>().First();
        status.ClearReceivedCalls();
        var statusHttp = await AuthenticateAsync(Signed(), true, typeof(CommandStatusController), nameof(CommandStatusController.GetStatus));
        statusHttp.Request.Headers["X-Hexalith-Tenant"] = Tenant;
        var poll = new CommandStatusController(status, NullLogger<CommandStatusController>.Instance)
            { ControllerContext = new ControllerContext { HttpContext = statusHttp } };
        (await poll.GetStatus("unrelated", Token)).ShouldBeOfType<ForbidResult>();
        status.ReceivedCalls().ShouldBeEmpty();
        await archive.DidNotReceiveWithAnyArgs().ReadCommandAsync(default!, default!, Token);
        var owner = (await archive.ReadStatusOwnershipAsync(Tenant, "id", Token)).ShouldNotBeNull();
        owner.SchemaVersion.ShouldBe(1);
        archive.ReadOwnedCommandAsync(owner, Token).Returns(submitted.ToArchivedCommand() with
        {
            Payload = JsonSerializer.SerializeToUtf8Bytes(parented),
        });
        (await poll.GetStatus("id", Token)).ShouldBeOfType<ForbidResult>();
        status.ReceivedCalls().ShouldBeEmpty();
        archive.ReadOwnedCommandAsync(owner, Token).Returns(submitted.ToArchivedCommand());
        (await poll.GetStatus("id", Token)).ShouldBeOfType<OkObjectResult>();

        var proxies = Substitute.For<IActorProxyFactory>();
        var actor = Substitute.For<IAggregateActor>();
        proxies.CreateActorProxy<IAggregateActor>(Arg.Any<ActorId>(), "AggregateActor", Arg.Any<ActorProxyOptions?>()).Returns(actor);
        actor.GetStreamMetadataAsync().Returns(new AggregateStreamMetadata(true, 1));
        actor.ReadEventsRangeAsync(1, null, 101).Returns([]);
        var streams = new StreamsController(proxies, new ClaimsTenantValidator(), new ClaimsRbacValidator(),
            NullLogger<StreamsController>.Instance)
        {
            ControllerContext = new ControllerContext { HttpContext = await AuthenticateAsync(Signed(), true,
                typeof(StreamsController), nameof(StreamsController.ReadStreamAsync)) },
        };
        var page = new StreamReadRequest(Tenant, "work", "root", 1);
        (await streams.ReadStreamAsync(page with { AggregateId = "other" }, Token)).ShouldBeOfType<ForbidResult>();
        proxies.ReceivedCalls().ShouldBeEmpty();
        var allowed = (await streams.ReadStreamAsync(page, Token)).ShouldBeOfType<OkObjectResult>();
        allowed.Value.ShouldBeOfType<StreamReadPage>().AggregateId.ShouldBe("root");
        await actor.Received(1).ReadEventsRangeAsync(1, null, 101);
        _current = false;
        await AuthenticateAsync(Signed(), false, typeof(StreamsController), nameof(StreamsController.ReadStreamAsync));
        await AuthenticateAsync(Signed(), false);
    }

    [Fact]
    public async Task GatewayRefusesAmbiguousOrUnreadyBootstrapBeforeRegistering()
    {
        int calls = 0;
        var start = SelectedStart();
        Task<WorksRegistryRunAuthority> Connect(CancellationToken token)
        {
            calls++;
            return Task.FromResult(WorksRegistryRunAuthority.ForGateway(start,
                (_, _, _, _) => Task.FromResult<WorksRegistryStart?>(start with { TaskId = "different" })));
        }

        foreach (bool disabled in new[] { false, true })
        {
            var empty = WebApplication.CreateSlimBuilder();
            if (disabled) empty.Configuration["Platform:Works:RegistryUi:Enabled"] = "false";
            await WorksRegistryUiGateway.BootstrapAsync(empty, false, Connect);
        }
        var production = Settings();
        production.Environment.EnvironmentName = "Production";
        await RefusesAsync(() => WorksRegistryUiGateway.BootstrapAsync(production, true, Connect));
        await RefusesAsync(() => WorksRegistryUiGateway.BootstrapAsync(Settings(), false, Connect));
        calls.ShouldBe(0);
        var mismatch = Settings();
        await RefusesAsync(() => WorksRegistryUiGateway.BootstrapAsync(mismatch, true, Connect));
        mismatch.Services.Any(d => d.ServiceType == typeof(IWorksRegistryAuthority)).ShouldBeFalse();
    }
}
#endif
