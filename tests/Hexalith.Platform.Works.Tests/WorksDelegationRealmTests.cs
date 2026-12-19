#if HEXALITH_WORKS_REGISTRY
namespace Hexalith.Platform.Works.Tests;

using System.Net;
using System.Net.Http.Json;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json;

using Dapr.Actors.Client;
using Hexalith.Builds.Tooling.Runtime;
using Hexalith.EventStore.Client.Reminders;
using Hexalith.EventStore.Controllers;
using Hexalith.EventStore.Contracts.Effects;
using Hexalith.EventStore.Server.Actors;
using Hexalith.EventStore.Server.Commands;
using Hexalith.EventStore.Server.Pipeline.Commands;
using Hexalith.Platform.Works.Runtime;
using Hexalith.Works.Contracts.Commands;
using Hexalith.Works.Contracts.Events;
using Hexalith.EventStore.Authentication;
using Hexalith.EventStore.ServiceDefaults.Authentication;
using Hexalith.Platform.Composition;

using Microsoft.AspNetCore.Builder;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;
using Shouldly;

/// <summary>Exercises the prepared Development realm against the actual delegation workload verifier.</summary>
public sealed class WorksDelegationRealmTests
{
    [Fact]
    public async Task KeycloakRecognizesOnlyTheWorksTrustedEffectGrant()
    {
        const string tenant = "tenant-alpha";
        var token = TestContext.Current.CancellationToken;
        string directory = Directory.CreateTempSubdirectory("works-issuer-").FullName;
        string container = "works-issuer-" + Guid.NewGuid().ToString("N");
        int port = CompositionPortAllocator.Allocate(1).UiHttp;
        string host = $"http://127.0.0.1:{port}";
        string url = host + "/realms/hexalith-local";
        string root = Environment.GetEnvironmentVariable("HEXALITH_PLATFORM_ROOT") ?? WorksProductionProfileTests.Root;
        var realm = PlatformLocalRealm.PrepareWorksPreview(Path.Combine(root, "references", "Hexalith.EventStore",
            "module", "hexalith.module-manifest.v2.json"), port, tenant);
        bool started = false;
        try
        {
            string import = Path.Combine(directory, "hexalith-local-realm.json");
            File.WriteAllText(import, realm.Import);
            PlatformLocalRealm.AllowContainerRead(import);
            string policy = Path.Combine(directory, "platform-requester-audience.jar");
            string binding = Path.Combine(directory, "platform-workload-binding.jar");
            PlatformLocalRealm.WriteAudiencePolicy(policy);
            PlatformLocalRealm.WriteWorkloadBindingPolicy(binding);
            var env = realm.WorkloadBindingEnvironment(DateTimeOffset.UtcNow)
                .ToDictionary(pair => pair.Key, pair => pair.Value);
            foreach (string client in new[] { "works", "eventstore", "eventstore-admin" })
                env.Add(PlatformLocalRealm.SecretEnvironmentName(client), realm.Secret(client));
            env.Add("KC_HOSTNAME", host);
            string[] args =
            [
                "run", "--detach", "--name", container, "--publish", $"127.0.0.1:{port}:8080",
                "--volume", $"{import}:{PlatformLocalRealm.ImportContainerDirectory}{Path.GetFileName(import)}:ro",
                "--volume", $"{policy}:{PlatformLocalRealm.PolicyContainerPath}:ro",
                "--volume", $"{binding}:{PlatformLocalRealm.BindingContainerPath}:ro",
                .. env.Keys.SelectMany(key => new[] { "--env", key }),
                PlatformLocalRealm.Image, .. PlatformLocalRealm.StartupArguments,
            ];
            var start = await CompositionProcess.RunAsync(CompositionProcess.CreateStartInfo("docker", args, null, env),
                TimeSpan.FromMinutes(2), token);
            start.ExitCode.ShouldBe(0);
            started = true;
            using var clientHttp = new HttpClient { Timeout = TimeSpan.FromSeconds(5) };
            using var budget = CancellationTokenSource.CreateLinkedTokenSource(token);
            budget.CancelAfter(TimeSpan.FromMinutes(2));
            while (true)
            {
                try
                {
                    using var response = await clientHttp.GetAsync(url + "/.well-known/openid-configuration", budget.Token);
                    if (response.IsSuccessStatusCode) break;
                }
                catch (HttpRequestException) { }
                await Task.Delay(500, budget.Token);
            }

            var builder = WebApplication.CreateBuilder(new WebApplicationOptions { EnvironmentName = "Development" });
            string channel = Convert.ToHexString(RandomNumberGenerator.GetBytes(32));
            builder.Logging.ClearProviders();
            builder.Configuration.AddInMemoryCollection(new Dictionary<string, string?>
            {
                [DaprAppChannelToken.ConfigurationKey] = channel,
                ["Platform:Works:SyntheticTenantId"] = tenant,
                ["Platform:Works:RegistryAuditDirectory"] = directory,
                ["Platform:Works:RegistryOwnerRevision"] = Environment.GetEnvironmentVariable("WorksRegistryOwnerRevision"),
                ["Platform:Works:DelegationDirectory"] = directory,
                ["EventStore:RouteCatalog:DevelopmentBootstrap:CatalogPath"] = Path.Combine(directory, "catalog"),
                ["Authentication:WorkloadJwtBearer:Authority"] = url,
                ["Authentication:WorkloadJwtBearer:Issuer"] = url,
                ["Authentication:WorkloadJwtBearer:Audience"] = "eventstore",
                ["Authentication:WorkloadJwtBearer:AllowedAlgorithms:0"] = "RS256",
                ["Authentication:WorkloadJwtBearer:RequireHttpsMetadata"] = "false",
                ["Authentication:WorkloadIssuer:ClientId"] = "works",
                ["Authentication:WorkloadIssuer:Workload"] = "works",
                ["Authentication:WorkloadIssuer:ClientSecret"] = realm.Secret("works"),
                ["Authentication:WorkloadIssuer:EnableResourceBindingRequests"] = "true",
                ["Authentication:DaprInternal:Audience"] = "eventstore",
                ["Authentication:DaprInternal:AllowedCallers:0"] = "works",
            });
            builder.Services.AddEventStoreWorkloadAssertionIssuer();
            builder.Services.AddAuthentication(DaprInternalAuthenticationOptions.SchemeName).AddEventStoreWorkloadScheme(
                DaprInternalAuthenticationOptions.SchemeName, "Authentication:DaprInternal");
            var factory = DispatchProxy.Create<IActorProxyFactory, RegistryOccurrenceProxy>();
            var actor = DispatchProxy.Create<IAggregateActor, RegistryOccurrenceProxy>();
            var registry = (RegistryOccurrenceProxy)actor;
            ((RegistryOccurrenceProxy)factory).Reader = actor;
            var intents = new WorksDelegationTests();
            builder.Services.AddSingleton(factory);
            builder.Services.AddSingleton<IIdempotencyIntentAdapterRegistry>(intents);
            var boundary = new WorksDelegationDenialBoundary();
            builder.Services.AddEventStoreWorkloadPolicies(DaprInternalAuthenticationOptions.SchemeName,
                [EventStoreWorkloadOperations.TrustedEffect]);
            builder.Services.AddControllers().AddApplicationPart(typeof(TrustedEffectsController).Assembly);
            builder.Services.AddSingleton<ITrustedEffectRetentionGate>(boundary);
            builder.Services.AddSingleton<ITrustedEffectRouter>(boundary);
            builder.Services.AddSingleton<ITrustedEffectGatewayProof>(boundary);
            builder.Services.AddSingleton<ITrustedEffectDelegationVerifier, JwtTrustedEffectDelegationVerifier>();
            WorksRegistryActorServices.Register(builder, true);
            builder.Services.AddSingleton<ITrustedEffectAdmissionPolicy, TrustedEffectAdmissionPolicy>();
            builder.Services.AddSingleton<ITrustedEffectCommandAuthority, ConfiguredTrustedEffectCommandAuthority>();
            builder.Services.Configure<TrustedEffectAuthorityOptions>(options => options.Rules =
                [.. WorksTrustedEffectPolicy.Rules.Select(r => new TrustedEffectAuthorityRule(r.Workload, r.Purpose, r.TargetDomain, r.CommandType))]);
            await using var runtime = builder.Build();
            runtime.Urls.Clear();
            runtime.Urls.Add("http://127.0.0.1:0");
            runtime.UseAuthentication();
            runtime.UseAuthorization();
            runtime.MapControllers();
            await runtime.StartAsync(token);
            var provider = runtime.Services;
            string pipe = WorksDelegationChannel.Name(directory);
            var service = provider.GetServices<IHostedService>().OfType<WorksDelegationService>().Single();
            var verifier = provider.GetServices<ITrustedEffectDelegationVerifier>().Single().ShouldBeOfType<WorksDelegationVerifier>();
            var issuer = provider.GetRequiredService<IWorkloadAssertionIssuer>();
            string? grant = await issuer.IssueAsync(new("eventstore", EventStoreWorkloadOperations.TrustedEffect), token);
            (grant is not null).ShouldBeTrue();
            (await service.AuthenticateAsync(grant!, token)).ShouldBe("works");
            string? read = await issuer.IssueAsync(new("eventstore", EventStoreWorkloadOperations.GatewayStreamRead,
                new Dictionary<string, string>
                {
                    [EventStoreWorkloadAuthenticationDefaults.TenantBindingClaimType] = tenant,
                    [EventStoreWorkloadAuthenticationDefaults.DomainBindingClaimType] = "work-tree",
                }), token);
            (read is not null).ShouldBeTrue();
            (await service.AuthenticateAsync(read!, token)).ShouldBeNull();

            // Only the source and catalog storage are isolated. The production client, private pipe,
            // Keycloak grant, server, Works owner reconstruction, signer and SDK verifier all execute.
            var fact = WorksRegistryOwnerTests.Read<ChildRequested>();
            var id = new EffectIdentity(tenant, "work-tree", "registry", 1, EffectKindCatalog.Registry, "work", "work-001", 0);
            string key = EffectIdentityCodec.ComputeMessageId(id);
            byte[] payload = JsonSerializer.SerializeToUtf8Bytes(new AdmitChild(fact.RequestId, fact.Request));
            var submission = new TrustedEffectSubmission(id, "AdmitChild", payload, key, key);
            var request = new ReminderDelegationRequest(submission, "works", "works.registry-admit", "message-1");
            var descriptor = intents.Resolve(new SubmitCommand(key, tenant, "work", "work-001", "AdmitChild", payload, key, "works"));
            string digest = EffectIdentityCodec.RenderDigest(SHA256.HashData(descriptor.CanonicalIntent));
            IReminderDelegationTokenProvider delegationProvider = new WorksDelegationProvider(issuer, pipe, tenant);
            try
            {
                string? previous = null;
                for (int attempt = 0; attempt < 2; attempt++)
                {
                    string? signed = await delegationProvider.GetDelegationTokenAsync(request, token);
                    (signed is not null && signed != previous).ShouldBeTrue();
                    var context = new TrustedEffectContext("works", request.Purpose, request.CausationId, signed!);
                    await verifier.VerifyAsync(submission, context, digest, token);
                    // Positive control for the same policy that will reject the altered HTTP requests.
                    // Preparation authenticates the effect without completing retention or dispatch.
                    var prepared = await provider.GetRequiredService<ITrustedEffectAdmissionPolicy>()
                        .PrepareAsync(submission, context, token);
                    prepared.SemanticDigest.ShouldBe(digest);
                    prepared.Submission.MessageId.ShouldBe(key);
                    previous = signed;
                }
                // Exercise the SDK HTTP boundary with Keycloak workload identity and a real delegation.
                // This diagnostic never routes to an actor. A denial must precede even retention enrollment.
                var original = new TrustedEffectSubmitRequest(submission, request.Purpose, request.CausationId, previous!);
                var otherParent = id with { TargetAggregate = "work-other" };
                string otherKey = EffectIdentityCodec.ComputeMessageId(otherParent);
                var attempts = new[]
                {
                    original with { Purpose = WorksTrustedEffectPolicy.RegistryReservePurpose },
                    original with { CausationId = "other" },
                    original with { DelegationToken = "invalid" },
                    original with { Submission = submission with { Identity = id with { Tenant = "tenant-other" } } },
                    original with { Submission = submission with { Identity = id with { SourceEnvelopeSequence = 2 } } },
                    original with { Submission = submission with { Identity = id with { Ordinal = 1 } } },
                    original with { Submission = submission with { CommandPayload =
                        JsonSerializer.SerializeToUtf8Bytes(new AdmitChild("changed-request", fact.Request)) } },
                    original with { Submission = submission with { CommandPayload = [.. payload, 32] } },
                    original with { Submission = submission with { Identity = otherParent, MessageId = otherKey, IdempotencyKey = otherKey } },
                    original with { Submission = submission with { IdempotencyKey = "other" } },
                };
                foreach (var attempt in attempts)
                {
                    using var post = new HttpRequestMessage(HttpMethod.Post, runtime.Urls.Single() + "/api/v1/trusted-effects")
                    {
                        Content = JsonContent.Create(attempt),
                    };
                    post.Headers.Add(DaprAppChannelToken.HeaderName, channel);
                    post.Headers.Add(EventStoreWorkloadAuthenticationDefaults.AssertionHeaderName, grant);
                    post.Headers.Add(DaprInternalAuthenticationOptions.CallerHeaderName, "works");
                    using var denied = await clientHttp.SendAsync(post, token);
                    denied.StatusCode.ShouldBe(HttpStatusCode.Forbidden);
                    (await denied.Content.ReadAsByteArrayAsync(token)).Length.ShouldBe(0);
                }
                string[] audit = await File.ReadAllLinesAsync(Path.Combine(directory, "trusted-effects.jsonl"), token);
                audit.Length.ShouldBe(attempts.Length);
                foreach (string line in audit)
                    JsonSerializer.Deserialize<TrustedEffectAuditRecord>(line).ShouldBe(
                        new TrustedEffectAuditRecord("submission", null, null, null, null, "denied"));
                boundary.Unexpected.ShouldBe(0);
                (await delegationProvider.GetDelegationTokenAsync(request with { CausationId = "other" }, token) is null).ShouldBeTrue();
                registry.Reads.ShouldBe(3);
                registry.UnexpectedCall.ShouldBeFalse();
                ((RegistryOccurrenceProxy)factory).UnexpectedCall.ShouldBeFalse();
            }
            finally
            {
                await service.StopAsync(CancellationToken.None);
            }
            // Even a valid Works grant cannot authorize a request after issuer shutdown.
            (await delegationProvider.GetDelegationTokenAsync(request, token) is null).ShouldBeTrue();
            registry.Reads.ShouldBe(3);
        }
        finally
        {
            if (started)
            {
                var remove = await CompositionProcess.RunAsync(CompositionProcess.CreateStartInfo("docker",
                    ["rm", "--force", container], null, null), TimeSpan.FromSeconds(30), CancellationToken.None);
                remove.ExitCode.ShouldBe(0);
            }
            Directory.Delete(directory, recursive: true);
        }
    }
}
#endif
