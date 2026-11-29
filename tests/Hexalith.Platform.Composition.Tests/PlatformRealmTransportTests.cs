namespace Hexalith.Platform.Composition.Tests;

using System.Collections.ObjectModel;
using System.Text.Json;
using System.Text.Json.Nodes;
using Aspire.Hosting;
using Aspire.Hosting.ApplicationModel;
using Hexalith.Builds.Tooling.Manifest;
using Shouldly;

public sealed class PlatformRealmTransportTests
{
    private const int _testPort = 41829;
    private static readonly Uri Issuer = new($"http://localhost.:{_testPort}/realms/hexalith-local");

    [Fact]
    public async Task PackageRealmUsesOneAuthorityForTheGatewayAndOwnerContainer()
    {
        string workspace = Directory.CreateTempSubdirectory("platform-realm-transport-").FullName;
        try
        {
            var builder = DistributedApplication.CreateBuilder();
            var prepared = Prepare(_testPort, new string('a', 32));
            var realm = prepared.AddResource(builder, workspace);
            string gatewayProject = Path.Combine(PlatformTestRepository.Root, "src", "Hexalith.Platform.EventStoreHost", "Hexalith.Platform.EventStoreHost.csproj");
            var gateway = builder.AddResource(new ProjectResource("eventstore"));
            var owner = builder.AddContainer("owner", "owner-image");
            var declaration = EventStoreDeclaration();
            realm.ConfigureDevelopment(gateway, new PlatformServerBinding(declaration, "gateway", "eventstore", "eventstore",
                gatewayProject, null, "/ready", ReadOnlyDictionary<string, string>.Empty, []), builder.Configuration);
            realm.ConfigureDevelopment(owner, new PlatformServerBinding(declaration, "gateway", "owner", "owner",
                null, "owner-image", "/ready", ReadOnlyDictionary<string, string>.Empty, []), builder.Configuration);

            var keycloak = realm.Keycloak.Resource;
            var endpoint = keycloak.Annotations.OfType<EndpointAnnotation>().ShouldHaveSingleItem();
            endpoint.TargetHost.ShouldBe("127.0.0.1");
            endpoint.Port.ShouldBe(_testPort);
            endpoint.TargetPort.ShouldBe(_testPort);
            endpoint.IsProxied.ShouldBeFalse();
            keycloak.Annotations.OfType<ContainerNetworkAliasAnnotation>().ShouldContain(alias => alias.Alias == "localhost");
            JsonNode.Parse(prepared.Import)!["attributes"]!["frontendUrl"]!.GetValue<string>().ShouldBe(Issuer.GetLeftPart(UriPartial.Authority));
            realm.Authority.ShouldBe(Issuer.AbsoluteUri);

            CancellationToken cancellationToken = TestContext.Current.CancellationToken;
            foreach (IResourceWithEnvironment resource in new IResourceWithEnvironment[] { gateway.Resource, owner.Resource })
            {
                var environment = await EnvironmentForAsync(builder, resource, cancellationToken);
                environment["Authentication__JwtBearer__Authority"].ShouldBe(Issuer.AbsoluteUri);
                environment["Authentication__JwtBearer__Issuer"].ShouldBe(Issuer.AbsoluteUri);
                environment["Authentication__WorkloadJwtBearer__Authority"].ShouldBe(Issuer.AbsoluteUri);
                environment["Authentication__WorkloadJwtBearer__Issuer"].ShouldBe(Issuer.AbsoluteUri);
                environment["Authentication__WorkloadIssuer__TokenEndpoint"].ShouldBe(Issuer.AbsoluteUri + "/protocol/openid-connect/token");
                environment["NO_PROXY"].ToString()!.Split(',').ShouldContain("localhost.");
                environment["no_proxy"].ShouldBe(environment["NO_PROXY"]);
            }
        }
        finally
        {
            Directory.Delete(workspace, recursive: true);
        }
    }

    [Theory]
    [InlineData("issuer", "http://127.0.0.1:41829/realms/hexalith-local")]
    [InlineData("issuer", "http://localhost:41829/realms/hexalith-local")]
    [InlineData("jwks_uri", "http://platform-local-realm:41829/realms/hexalith-local/protocol/openid-connect/certs")]
    [InlineData("token_endpoint", "http://localhost.:41830/realms/hexalith-local/protocol/openid-connect/token")]
    public void DiscoveryRefusesIssuerOrEndpointChanges(string field, string substituted)
    {
        var discovery = new JsonObject
        {
            ["issuer"] = Issuer.AbsoluteUri,
            ["jwks_uri"] = Issuer.AbsoluteUri + "/protocol/openid-connect/certs",
            ["token_endpoint"] = Issuer.AbsoluteUri + "/protocol/openid-connect/token",
        };
        PlatformRealmTransport.MatchesDiscovery(Issuer, discovery.ToJsonString()).ShouldBeTrue();
        discovery[field] = substituted;
        PlatformRealmTransport.MatchesDiscovery(Issuer, discovery.ToJsonString()).ShouldBeFalse();
        discovery.Remove(field);
        PlatformRealmTransport.MatchesDiscovery(Issuer, discovery.ToJsonString()).ShouldBeFalse();
    }

    [Fact]
    public async Task PackageOperatorSendsNoCredentialsBeforeTransportVerification()
    {
        var prepared = Prepare(_testPort, new string('a', 32));
        var endpoint = new Uri(Issuer.AbsoluteUri + "/protocol/openid-connect/token");
        bool requested = false;
        var issuer = new PlatformRealmOperator(endpoint, prepared.Secret(PlatformRealmOperator.ClientId), () =>
        {
            requested = true;
            throw new InvalidOperationException("The transport was used before verification.");
        });
        using var cancellation = new CancellationTokenSource();
        var waiting = new PlatformRealmOperatorTokenSource(issuer, prepared.Transport).CreateGlobalAdministratorTokenAsync(cancellation.Token);
        waiting.IsCompleted.ShouldBeFalse();
        await cancellation.CancelAsync();
        await Should.ThrowAsync<OperationCanceledException>(() => waiting);
        requested.ShouldBeFalse();
    }

    internal static PlatformLocalRealm.PreparedRealm Prepare(int port, string runId) => PlatformLocalRealm.PrepareDevelopment(
        [EventStoreDeclaration()], port, PlatformLocalRealmTests.SyntheticTenant, operatorGrants: [PlatformOperatorGrant.GlobalAdministrator], containerRunId: runId);

    private static PlatformModuleDeclaration EventStoreDeclaration()
    {
        string path = Path.Combine(PlatformTestRepository.Root, "src", "Hexalith.Platform.Composition", "Declarations", "eventstore.json");
        using var file = JsonDocument.Parse(File.ReadAllBytes(path));
        return new PlatformModuleDeclaration(path, file.RootElement.GetProperty("modules")[0].Clone());
    }

    private static async Task<Dictionary<string, object>> EnvironmentForAsync(IDistributedApplicationBuilder builder,
        IResourceWithEnvironment resource, CancellationToken cancellationToken)
    {
        var context = new EnvironmentCallbackContext(builder.ExecutionContext, cancellationToken: cancellationToken);
        foreach (var annotation in resource.Annotations.OfType<EnvironmentCallbackAnnotation>())
            await annotation.Callback(context);
        return context.EnvironmentVariables;
    }
}
