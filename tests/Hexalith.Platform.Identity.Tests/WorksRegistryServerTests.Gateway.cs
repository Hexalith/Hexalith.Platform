#if HEXALITH_WORKS_REGISTRY_UI
namespace Hexalith.Platform.Identity.Tests;

using System.Text.Json;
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
using MediatR;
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
    [Fact]
    public async Task ConfidentialRequestsReachAuthenticatedMvcRoutesWithoutAListener()
    {
        if (!OperatingSystem.IsLinux()) return;
        await using var peers = new Peers(this);
        RequestDelegate? handle = null;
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
        var mediator = Substitute.For<IMediator>();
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
        services.AddSingleton(mediator);
        services.AddSingleton(archive);
        services.AddSingleton(status);
        services.AddSingleton(new ExtensionMetadataSanitizer(Options.Create(new ExtensionMetadataOptions())));
        mediator.Send(Arg.Any<SubmitCommand>(), Arg.Any<CancellationToken>()).Returns(call =>
        {
            var c = call.Arg<SubmitCommand>();
            var receipt = new CommandStatusOwnership(authority.EnrollmentId, Tenant, c.MessageId, c.Domain, c.AggregateId,
                c.CommandType, c.CorrelationId, DateTimeOffset.UtcNow.AddMinutes(1), Guid.NewGuid());
            archive.ReadStatusOwnershipAsync(Tenant, c.MessageId, Arg.Any<CancellationToken>()).Returns(receipt);
            archive.ReadOwnedCommandAsync(receipt, Arg.Any<CancellationToken>()).Returns(c.ToArchivedCommand());
            status.ReadStatusAsync(Tenant, c.MessageId, Arg.Any<CancellationToken>()).Returns(
                new Hexalith.EventStore.Contracts.Commands.CommandStatusRecord(Hexalith.EventStore.Contracts.Commands.CommandStatus.Completed,
                    DateTimeOffset.UtcNow, c.AggregateId, 1, null, null, null, c.MessageId, c.CorrelationId) { Domain = c.Domain });
            return new SubmitCommandResult(c.CorrelationId, MessageId: c.MessageId);
        });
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
        await server.ReadAsync("work", "root", 1, Token);
        await server.RenewAsync(Token);
        await server.ReadAsync("work-tree", "registry", 1, Token);
        await actor.Received(2).ReadEventsRangeAsync(1, null, 101);
        _current = false;
        await RefusesAsync(() => server.StatusAsync("CreateWorkItem", Token));
        await mediator.Received(4).Send(Arg.Any<SubmitCommand>(), Arg.Any<CancellationToken>());
        await status.Received(4).ReadStatusAsync(Tenant, Arg.Any<string>(), Arg.Any<CancellationToken>());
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
        var mediator = Substitute.For<IMediator>();
        mediator.Send(Arg.Any<SubmitCommand>(), Token).Returns(call =>
        {
            var c = call.Arg<SubmitCommand>();
            var receipt = new CommandStatusOwnership(enrollmentId, Tenant, c.MessageId, c.Domain, c.AggregateId,
                c.CommandType, c.CorrelationId, DateTimeOffset.UtcNow.AddMinutes(1), Guid.NewGuid());
            archive.ReadStatusOwnershipAsync(Tenant, c.MessageId, Token).Returns(receipt);
            archive.ReadOwnedCommandAsync(receipt, Token).Returns(c.ToArchivedCommand());
            return new SubmitCommandResult("trace");
        });
        var controller = new CommandsController(mediator, new ExtensionMetadataSanitizer(Options.Create(new ExtensionMetadataOptions())),
            NullLogger<CommandsController>.Instance) { ControllerContext = new ControllerContext { HttpContext = context } };
        var tenant = new TenantId(Tenant);
        var root = new WorkItemId("root");
        var create = new CreateWorkItem(tenant, root, "Synthetic root");
        var request = new SubmitCommandRequest("id", Tenant, "work", "root", nameof(CreateWorkItem),
            JsonSerializer.SerializeToElement(create));
        var child = new WorkItemId("child");
        var childRequest = new ChildRequest(tenant, root, child, new Obligation("Synthetic child"));
        var admission = new ChildAdmission("req", childRequest, null, ChildAdmission.ComputeDigest("req", childRequest, null));
        var authorized = new ChildAuthorization(admission, "reservation", 1);
        var unit = new Hexalith.Works.Contracts.ValueObjects.Unit("point");
        SubmitCommandRequest Envelope(object payload) => request with
        {
            CommandType = payload.GetType().Name,
            Domain = IsTree(payload) ? "work-tree" : "work",
            AggregateId = IsTree(payload) ? "registry" : "root",
            Payload = JsonSerializer.SerializeToElement(payload),
        };
        static bool IsTree(object value) => value is RequestChild or ReserveWorkTreeEdge or AuthorizeChildCreation or AttachWorkTreeEdge;
        object[] excluded = [
            new SpawnChild(tenant, root, child, "Synthetic child"), new QueueWorkItem(tenant, root),
            new SuspendWorkItem(tenant, root), new ResumeWorkItem(tenant, root), new CompleteWorkItem(tenant, root),
            new ReportProgress(tenant, root, 1, unit), new ReEstimate(tenant, root, 3, unit),
            new RescheduleWorkItem(tenant, root, new WorkItemSchedule(DueDate: new DateOnly(2030, 1, 1))),
            new LinkConversation(tenant, root, new ConversationCorrelationId("conversation")), new CancelWorkItem(tenant, root),
            new RejectWorkItem(tenant, root), new ExpireWorkItem(tenant, root), new AdmitChild("req", childRequest),
            new ReserveWorkTreeEdge(admission, 1), new AuthorizeChildCreation(admission, 2), new AttachWorkTreeEdge(authorized, 1),
        ];
        foreach (object command in excluded)
            (await controller.Submit(Envelope(command), Token)).ShouldBeOfType<ForbidResult>();
        var parented = create with { Parent = new ParentWorkItemReference(tenant, new WorkItemId("other")) };
        (await controller.Submit(request with { Payload = JsonSerializer.SerializeToElement(parented) }, Token)).ShouldBeOfType<ForbidResult>();
        mediator.ReceivedCalls().ShouldBeEmpty();
        (await controller.Submit(request, Token)).ShouldBeOfType<AcceptedResult>();
        await mediator.Received(1).Send(Arg.Is<SubmitCommand>(c => c.StatusEnrollment == enrollmentId
            && c.AuthenticatedSubject == "human"), Token);
        var binding = new ExecutorBinding(new PartyId("operator"), Channel.Cli, AuthorityLevel.Contribute);
        object[] permitted = [create, new AssignWorkItem(tenant, root, binding), new ClaimWorkItem(tenant, root, binding),
            new RequestChild("req", childRequest)];
        foreach (object command in permitted.Skip(1))
            (await controller.Submit(Envelope(command), Token)).ShouldBeOfType<AcceptedResult>();
        await mediator.Received(4).Send(Arg.Is<SubmitCommand>(c => c.StatusEnrollment == enrollmentId), Token);

        var submitted = mediator.ReceivedCalls().Select(call => call.GetArguments()[0]).OfType<SubmitCommand>().First();
        var status = Substitute.For<ICommandStatusStore>();
        var statusHttp = await AuthenticateAsync(Signed(), true, typeof(CommandStatusController), nameof(CommandStatusController.GetStatus));
        statusHttp.Request.Headers["X-Hexalith-Tenant"] = Tenant;
        var poll = new CommandStatusController(status, NullLogger<CommandStatusController>.Instance)
            { ControllerContext = new ControllerContext { HttpContext = statusHttp } };
        (await poll.GetStatus("unrelated", Token)).ShouldBeOfType<ForbidResult>();
        status.ReceivedCalls().ShouldBeEmpty();
        await archive.DidNotReceiveWithAnyArgs().ReadCommandAsync(default!, default!, Token);
        var owner = new CommandStatusOwnership(
            enrollmentId, Tenant, "id", "work", "root", nameof(CreateWorkItem), submitted.CorrelationId,
            DateTimeOffset.UtcNow.AddMinutes(1), Guid.NewGuid());
        archive.ReadStatusOwnershipAsync(Tenant, "id", Token).Returns(owner);
        archive.ReadOwnedCommandAsync(owner, Token).Returns(submitted.ToArchivedCommand() with
        {
            Payload = JsonSerializer.SerializeToUtf8Bytes(parented),
        });
        (await poll.GetStatus("id", Token)).ShouldBeOfType<ForbidResult>();
        status.ReceivedCalls().ShouldBeEmpty();
        archive.ReadOwnedCommandAsync(owner, Token).Returns(submitted.ToArchivedCommand());
        status.ReadStatusAsync(Tenant, "id", Token).Returns(new Hexalith.EventStore.Contracts.Commands.CommandStatusRecord(
            Hexalith.EventStore.Contracts.Commands.CommandStatus.Completed, DateTimeOffset.UtcNow, "root", 1, null, null, null,
            "id", submitted.CorrelationId) { Domain = "work" });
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
