#if HEXALITH_WORKS_REGISTRY_UI
namespace Hexalith.Platform.Identity.Tests;

using System.Net;
using System.Net.Http.Json;
using System.Security.Claims;
using System.Security.Cryptography;
using System.Text.Json;
using Dapr.Actors;
using Dapr.Actors.Client;
using Dapr.Client;
using Hexalith.EventStore.Authentication;
using Hexalith.EventStore.Authorization;
using Hexalith.EventStore.Configuration;
using Hexalith.EventStore.Contracts.Commands;
using Hexalith.EventStore.Contracts.Streams;
using Hexalith.EventStore.Controllers;
using Hexalith.EventStore.Extensions;
using Hexalith.EventStore.Server.Actors;
using Hexalith.EventStore.Server.Commands;
using Hexalith.EventStore.Server.Configuration;
using Hexalith.EventStore.Server.Events;
using Hexalith.EventStore.Server.Pipeline;
using Hexalith.EventStore.Server.Pipeline.Commands;
using Hexalith.EventStore.Server.Projections;
using Hexalith.EventStore.Server.Routing;
using Hexalith.EventStore.ServiceDefaults.Authentication;
using Hexalith.EventStore.ServiceDefaults.Routing;
using Hexalith.EventStore.Validation;
using Hexalith.Platform.WorksRegistryHost;
using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.Features;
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
    public Task BothIsolatedRegistryStartsUseTheCalibratedGateway() => ExercisePair(false);

    [Fact]
    public Task RegistryStopsWhenTheObserverDisconnectsAfterCalibration() => ExercisePair(true);

    [Fact]
    public async Task CallerRetiresWithoutRetryOnUncertainOrLocalOutcomes()
    {
        foreach (string fault in new[] { "local-tenant", "ownership", "lost", "unexpected", "cancel" })
        {
            int sent = 0;
            using var cancel = CancellationTokenSource.CreateLinkedTokenSource(Token);
            await using (var server = Open(request =>
            {
                if (request.RequestUri!.Host == "127.0.0.1") return RespondAsync(request);
                sent++;
                if (fault == "lost") throw new IOException("inert");
                if (fault == "cancel") cancel.Cancel();
                return Task.FromResult(Reply(new { messageId = "accepted", outcome = "accepted-status-unavailable" },
                    fault == "unexpected" ? HttpStatusCode.Forbidden : HttpStatusCode.Accepted));
            }))
            {
                await LoginAsync(server);
                var command = new SubmitCommandRequest("accepted", fault == "local-tenant" ? "sdk415-tree-other" : Tenant,
                    "work", "q131-s1-task", "CreateWorkItem", JsonSerializer.SerializeToElement(new { }));
                if (fault == "ownership")
                    await Should.ThrowAsync<WorksRegistryServer.OwnershipUnavailable>(() => server.SubmitAsync(command, Token));
                else if (fault == "cancel")
                    await Should.ThrowAsync<OperationCanceledException>(() => server.SubmitAsync(command, cancel.Token));
                else
                    await RefusesAsync(() => server.SubmitAsync(command, Token));
                await RefusesAsync(() => server.StatusAsync("accepted", Token));
                sent.ShouldBe(fault == "local-tenant" ? 0 : 1);
            }
            File.Exists(PathName).ShouldBeFalse();
        }
    }

    [Fact]
    public Task CallerCannotCountAPrivateOutageAsAnEnrollmentDenial() => ExercisePair(false, outage: true);

    private async Task ExercisePair(bool disconnect, bool outage = false)
    {
        OperatingSystem.IsLinux().ShouldBeTrue();
        await using var peers = new Peers(this);
        var run = peers.Selected.Run;
        var principal = new ClaimsPrincipal(new ClaimsIdentity([new Claim("sub", "observer")], "operator"));
        bool connected = true, revocationObserved = false;
        int calls = 0;
        var starts = new List<IReadOnlyList<CallerRow>>();
        var collector = new RestrictedGatewayRun(run.RunId, "observer",
            (user, id) => connected && ReferenceEquals(principal, user) && id == run.RunId);
        Func<HttpRequestMessage, Task<HttpResponseMessage>>? route = null;
        peers.Selected = Select(1);
        WorksRegistryStart Select(int number) => new(run, number, Guid.NewGuid(), Guid.NewGuid(),
            Convert.ToBase64String(_key.ExportSubjectPublicKeyInfo()), $"q131-s{number}-task",
            $"q131-s{number}-parent", $"q131-s{number}-child");
        await using (var host = await peers.BindAsync(request => request.RequestUri!.Host == "127.0.0.1"
            ? WithIntrospectionAsync(request, fields =>
            {
                if (fields["active"] is false) revocationObserved = true;
            }) : route!(request)))
        {
            Action? finishChild = null;
            var observer = new CallerObserver(
                (id, number, count, _) => Task.FromResult(connected && id == run.RunId
                    && number == peers.Selected.Number && count == calls),
                async (id, number, token) =>
                {
                    if (!connected || id != run.RunId || number != peers.Selected.Number || calls != 15) return false;
                    await Task.Yield();
                    token.ThrowIfCancellationRequested();
                    finishChild!();
                    finishChild = null;
                    return true;
                },
                (number, _) => Task.FromResult(collector.ReadStart(principal, number)),
                _ => Task.FromResult(collector.Read(principal)));
            var caller = new RegistryCaller(host, observer, IdentityDenial);
            async Task<IdentityObservation> IdentityDenial(IdentityControl kind, CancellationToken token)
            {
                bool mismatchObserved = false;
                string signed = Signed(claims =>
                {
                    claims["sid"] = _sessionId;
                    claims["jti"] = _lastId!;
                    switch (kind)
                    {
                        case IdentityControl.OtherSubject: claims["sub"] = "other"; break;
                        case IdentityControl.OtherEnrollment:
                            peers.ObserveRead = current =>
                            {
                                mismatchObserved = true;
                                return Observe(current with { EnrollmentId = Guid.NewGuid() });
                            };
                            if (outage) _current = false;
                            break;
                        case IdentityControl.WrongIssuer: claims["iss"] = "https://other.invalid"; break;
                        case IdentityControl.WrongAudience: claims["aud"] = "other"; break;
                        case IdentityControl.Expired:
                            claims["iat"] = claims["nbf"] = DateTimeOffset.UtcNow.AddMinutes(-3).ToUnixTimeSeconds();
                            break;
                        case IdentityControl.Revoked: _revoked = _lastId; break;
                        case IdentityControl.MissingSurface: claims.Remove("eventstore:surface"); break;
                        case IdentityControl.DuplicateSurface: claims["eventstore:surface"] = new[] { "ui", "ui" }; break;
                        case IdentityControl.Agent: claims["eventstore:surface"] = "agent"; break;
                        case IdentityControl.Service: claims["eventstore:surface"] = "service"; break;
                        case IdentityControl.ChainedService:
                            claims["eventstore:surface"] = "service";
                            claims["act"] = new Dictionary<string, object> { ["sub"] = "service" };
                            break;
                        case IdentityControl.Exchange:
                            claims["azp"] = "other-client";
                            claims["act"] = new Dictionary<string, object> { ["sub"] = "exchanging-client" };
                            break;
                        case IdentityControl.AudienceOnly:
                            foreach (string key in claims.Keys.Where(k => k.StartsWith("eventstore:", StringComparison.Ordinal)).ToArray())
                                claims.Remove(key);
                            break;
                        default: throw new InvalidOperationException();
                    }
                }, expires: kind == IdentityControl.Expired ? DateTime.UtcNow.AddSeconds(-1) : null);
                using var request = new HttpRequestMessage(HttpMethod.Post, "https://gateway.invalid/api/v1/streams/read")
                    { Content = JsonContent.Create(new StreamReadRequest(Tenant, "work", peers.Selected.TaskId)) };
                request.Headers.Authorization = new("Bearer", signed);
                try
                {
                    token.ThrowIfCancellationRequested();
                    using var response = await route!(request);
                    bool confirmed = kind switch
                    {
                        IdentityControl.OtherEnrollment => mismatchObserved,
                        IdentityControl.Revoked => revocationObserved,
                        _ => true,
                    };
                    return new(kind, (int)response.StatusCode, confirmed);
                }
                finally
                {
                    _current = true;
                    peers.ObserveRead = null;
                }
            }

            for (int number = 1; number <= 2; number++)
            {
                if (number == 2)
                {
                    _key.Dispose();
                    _key = RSA.Create(2048);
                    _sessionId = "second-session";
                    _expectedSecret = "inert-two";
                    peers.Selected = Select(2);
                    await caller.RestartAsync(Token);
                    peers.Revocations.ShouldBe(1);
                }
                var (gateway, publishChild) = await ObservedGateway(peers);
                finishChild = publishChild;
                await using var app = gateway;
                var pipeline = new ApplicationBuilder(app.Services);
                pipeline.UseRouting();
                pipeline.UseAuthentication();
                pipeline.UseAuthorization();
                pipeline.UseEndpoints(endpoints => endpoints.MapControllers());
                var handle = pipeline.Build();
                var measurement = app.Services.GetRequiredService<WorksRegistryUiGateway>().EnableObservation(
                    collector, number, RegistryCaller.Cases, app.Services.GetRequiredService<IActorProxyFactory>());
                calls = 0;
                revocationObserved = false;
                var requests = new List<int>();
                route = async request =>
                {
                    await using var scope = app.Services.CreateAsyncScope();
                    var http = new DefaultHttpContext { RequestServices = scope.ServiceProvider, RequestAborted = Token };
                    http.Request.Method = request.Method.Method;
                    http.Request.Scheme = "https";
                    http.Request.Host = new HostString(request.RequestUri!.Host);
                    http.Request.Path = request.RequestUri.AbsolutePath;
                    http.Features.Set(Substitute.For<ITlsConnectionFeature>());
                    http.Features.Set(Substitute.For<IHttpMaxRequestBodySizeFeature>());
                    foreach (var header in request.Headers) http.Request.Headers[header.Key] = header.Value.ToArray();
                    if (request.Content is not null)
                    {
                        byte[] bytes = await request.Content.ReadAsByteArrayAsync(Token);
                        http.Request.Body = new MemoryStream(bytes);
                        http.Request.ContentLength = bytes.Length;
                        http.Request.ContentType = "application/json";
                    }
                    using var output = new MemoryStream();
                    http.Response.Body = output;
                    await measurement.MeasureAsync(++calls, http, handle);
                    requests.Add(http.Response.StatusCode);
                    if (disconnect && calls == 3) connected = false;
                    return new HttpResponseMessage((HttpStatusCode)http.Response.StatusCode)
                        { Content = new ByteArrayContent(output.ToArray()) };
                };
                await LoginAsync(host.Server);
                string? old = _lastId;
                if (disconnect || outage)
                {
                    await RefusesAsync(() => caller.ExerciseAsync(number, Token));
                    if (disconnect) requests.ShouldBe([202, 200, 200]);
                    else
                    {
                        requests.Count.ShouldBe(44);
                        requests.Last().ShouldBe(401);
                    }
                    peers.Revocations.ShouldBe(0);
                    File.Exists(PathName).ShouldBeTrue();
                    collector.ReadStart(principal, number).ShouldBeNull();
                    break;
                }
                var rows = await caller.ExerciseAsync(number, Token);
                starts.Add(rows);
                rows.Count.ShouldBe(55);
                rows.Count(r => r.Status == 202).ShouldBe(5);
                rows.Count(r => r.Status == 200).ShouldBe(12);
                rows.Count(r => r.Status == 403).ShouldBe(24);
                rows.Single(r => r.CaseId == "RecordChildConflict").Status.ShouldBe(403);
                rows.Count(r => r.Status == 401).ShouldBe(14);
                rows.Count(r => r.Effects.Dispatches == 1).ShouldBe(5);
                rows.Select(r => r.CaseId).Distinct().Count().ShouldBe(55);
                (_lastId != old).ShouldBeTrue();
                peers.Publications.Count.ShouldBe(number * 6);
            }
        }
        peers.Revocations.ShouldBe(disconnect || outage ? 1 : 2);
        File.Exists(PathName).ShouldBeFalse();
        if (!disconnect && !outage)
        {
            string path = Path.Combine(Environment.GetEnvironmentVariable("WORKS_REGISTRY_REHEARSAL")!, "caller.json");
            await using var file = new FileStream(path, FileMode.CreateNew, FileAccess.Write);
            await JsonSerializer.SerializeAsync(file, new { run = run.RunId, starts }, cancellationToken: Token);
        }
    }

    private static async Task<(WebApplication, Action)> ObservedGateway(Peers peers)
    {
        var builder = Settings();
        builder.Logging.ClearProviders();
        var services = builder.Services;
        await WorksRegistryUiGateway.BootstrapAsync(builder, true, peers.Gateway.GatewayAsync);
        var authority = (IWorksRegistryAuthority)services.Single(s =>
            s.ServiceType == typeof(IWorksRegistryAuthority)).ImplementationInstance!;
        services.AddControllers().AddApplicationPart(typeof(CommandsController).Assembly);
        services.AddEventStoreHttpHostSecurity();
        services.AddAuthentication("Bearer").AddJwtBearer(options =>
        {
            new ConfigureJwtBearerOptions(Options.Create(new EventStoreAuthenticationOptions
            {
                AllowedAlgorithms = [SecurityAlgorithms.RsaSha256], Authority = Issuer,
                Issuer = Issuer, Audience = "hexalith-eventstore", RequireHttpsMetadata = false,
            }), NullLoggerFactory.Instance).Configure(options);
            options.Authority = null;
            options.TokenValidationParameters.IssuerSigningKey = authority.VerificationKey;
        });
        WorksRegistryUiGateway.Register(services, builder.Configuration);
        var proxies = Substitute.For<IActorProxyFactory>();
        var dispatcher = Substitute.For<IRequestDispatcher>();
        services.AddSingleton(proxies);
        services.AddSingleton<Hexalith.EventStore.Authorization.ITenantValidator, ClaimsTenantValidator>();
        services.AddSingleton<IRbacValidator, ClaimsRbacValidator>();
        services.AddSingleton(dispatcher);
        services.AddSingleton(FakeStorage());
        services.AddSingleton<ICommandArchiveStore, DaprCommandArchiveStore>();
        services.AddSingleton<ICommandStatusStore, DaprCommandStatusStore>();
        services.AddSingleton(new ExtensionMetadataSanitizer(Options.Create(new ExtensionMetadataOptions())));
        var app = builder.Build();
        var archive = app.Services.GetRequiredService<ICommandArchiveStore>();
        var status = app.Services.GetRequiredService<ICommandStatusStore>();
        var snapshot = new CommittedRouteCatalogSnapshot(File.ReadAllBytes(
            Environment.GetEnvironmentVariable("WORKS_REGISTRY_CATALOG")!),
            Environment.GetEnvironmentVariable("WORKS_REGISTRY_DIGEST")!, 1);
        var catalog = Substitute.For<IRouteCatalogAuthority>();
        catalog.AcquireAsync(Arg.Any<CancellationToken>()).Returns(_ => new RouteCatalogDispatchLease(snapshot, () => Task.CompletedTask));
        var router = new CommandRouter(catalog, proxies, Options.Create(new EventStoreActorOptions()), NullLogger<CommandRouter>.Instance);
        var handler = new SubmitCommandHandler(catalog, status, archive, router, null, null,
            new NoOpProjectionUpdateOrchestrator(), NullLogger<SubmitCommandHandler>.Instance);
        dispatcher.SendAsync(Arg.Any<SubmitCommand>(), Arg.Any<CancellationToken>())
            .Returns(call => handler.Handle(call.Arg<SubmitCommand>(), call.Arg<CancellationToken>()));
        var events = new Dictionary<string, List<EventEnvelope>>();
        foreach (var (domain, aggregate) in authority.Streams)
        {
            var actor = Substitute.For<IAggregateActor>();
            string address = $"{Tenant}:{domain}:{aggregate}";
            proxies.CreateActorProxy<IAggregateActor>(Arg.Is<ActorId>(id => id.GetId() == address), "AggregateActor",
                Arg.Any<ActorProxyOptions?>()).Returns(actor);
            var history = events[aggregate] = [];
            actor.GetStreamMetadataAsync().Returns(_ => new AggregateStreamMetadata(history.Count > 0, history.Count));
            actor.ReadEventsRangeAsync(Arg.Any<long>(), null, Arg.Any<int>()).Returns(call =>
                history.Skip((int)call.ArgAt<long>(0)).Take(call.ArgAt<int>(2)).ToArray());
            actor.ProcessCommandAsync(Arg.Any<CommandEnvelope>()).Returns(async call =>
            {
                var command = call.Arg<CommandEnvelope>();
                string version = JsonSerializer.SerializeToElement(command).GetProperty("StatusVersion").GetString()!;
                history.Add(new(command.MessageId, aggregate, domain, Tenant, domain, history.Count + 1, 0,
                    DateTimeOffset.UtcNow, command.CorrelationId, command.MessageId, "human", "v1",
                    command.CommandType, 1, "json", "{}"u8.ToArray(), null));
                await status.WriteStatusAsync(Tenant, command.MessageId + ":version:" + version,
                    new CommandStatusRecord(CommandStatus.Completed, DateTimeOffset.UtcNow, aggregate, 1,
                        null, null, null, command.MessageId, command.CorrelationId) { Domain = domain }, Token);
                return JsonSerializer.Deserialize<CommandProcessingResult>(
                    JsonSerializer.Serialize(new { Accepted = true, EventCount = 1, StatusVersion = version }))!;
            });
        }
        // Simulate delayed child creation after the terminal public receipt.
        return (app, () =>
        {
            var requested = events["registry"].Single();
            events[peers.Selected.ChildId].Add(requested with
            {
                AggregateId = peers.Selected.ChildId, Domain = "work", AggregateType = "work", EventTypeName = "WorkItemCreated",
            });
        });
    }

    private static DaprClient FakeStorage()
    {
        var state = new Dictionary<string, byte[]>();
        var client = Substitute.For<DaprClient>();
        client.ExecuteStateTransactionAsync(Arg.Any<string>(), Arg.Any<IReadOnlyList<StateTransactionRequest>>(),
            cancellationToken: Arg.Any<CancellationToken>()).Returns(call =>
        {
            foreach (var op in call.Arg<IReadOnlyList<StateTransactionRequest>>()) state[op.Key] = op.Value!;
            return Task.CompletedTask;
        });
        client.GetStateAsync<CommandStatusOwnership>(Arg.Any<string>(), Arg.Any<string>(), ConsistencyMode.Strong,
            cancellationToken: Arg.Any<CancellationToken>()).Returns(call => state.TryGetValue(call.ArgAt<string>(1), out var value)
                ? JsonSerializer.Deserialize<CommandStatusOwnership>(value)! : null!);
        client.GetStateAsync<ArchivedCommand>(Arg.Any<string>(), Arg.Any<string>(), ConsistencyMode.Strong,
            cancellationToken: Arg.Any<CancellationToken>()).Returns(call => state.TryGetValue(call.ArgAt<string>(1), out var value)
                ? JsonSerializer.Deserialize<ArchivedCommand>(value)! : null!);
        client.GetStateAndETagAsync<CommandStatusRecord>(Arg.Any<string>(), Arg.Any<string>(), ConsistencyMode.Strong,
            cancellationToken: Arg.Any<CancellationToken>()).Returns(call => state.TryGetValue(call.ArgAt<string>(1), out var value)
                ? (JsonSerializer.Deserialize<CommandStatusRecord>(value)!, "etag") : (null!, ""));
        client.SaveStateAsync(Arg.Any<string>(), Arg.Any<string>(), Arg.Any<CommandStatusRecord>(),
            metadata: Arg.Any<IReadOnlyDictionary<string, string>>(), cancellationToken: Arg.Any<CancellationToken>()).Returns(call =>
        {
            state[call.ArgAt<string>(1)] = JsonSerializer.SerializeToUtf8Bytes(call.Arg<CommandStatusRecord>());
            return Task.CompletedTask;
        });
        return client;
    }
}
#endif
