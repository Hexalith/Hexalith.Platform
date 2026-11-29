namespace Hexalith.Platform.Composition.Tests;

using System.Reflection;
using System.Text.Json;
using Aspire.Hosting;
using Aspire.Hosting.ApplicationModel;
using Hexalith.Builds.Tooling.Runtime;
using Microsoft.IdentityModel.JsonWebTokens;
using Microsoft.IdentityModel.Tokens;
using Shouldly;

public sealed class PlatformRealmTransportLiveTests
{
    [Fact]
    public async Task LivePackageRealmHasTheSameIssuerFromTheHostAndAnotherContainerAsync()
    {
        if (Environment.GetEnvironmentVariable("HEXALITH_PLATFORM_LIVE_SMOKE") != "1" || !OperatingSystem.IsLinux())
            Assert.Skip("Set HEXALITH_PLATFORM_LIVE_SMOKE=1 on Linux to start the package realm on Docker.");

        string aspireVersion = typeof(DistributedApplication).Assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>()!
            .InformationalVersion.Split('+')[0];
        var unavailable = CompositionAspireHostPaths.TryResolve(CompositionAspireHostPaths.DefaultPackagesRoot(), aspireVersion,
            CompositionAspireHostPaths.CurrentRuntimeIdentifier(), out var aspire);
        unavailable.ShouldBeNull(unavailable?.Message);
        PlatformRealmTransport.RequireHostResolution();
        string workspace = Directory.CreateTempSubdirectory("platform-package-realm-live-").FullName;
        string runId = Guid.NewGuid().ToString("N");
        int port = CompositionPortAllocator.Allocate(1).UiHttp;
        var prepared = PlatformRealmTransportTests.Prepare(port, runId);
        var transport = prepared.Transport.ShouldNotBeNull();
        using var startup = CancellationTokenSource.CreateLinkedTokenSource(TestContext.Current.CancellationToken);
        startup.CancelAfter(TimeSpan.FromMinutes(2));
        string? network = null;
        try
        {
            var builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions
            {
                Args = ["--environment=Development"],
                ProjectDirectory = workspace,
                DisableDashboard = true,
                AllowUnsecuredTransport = true,
            });
            builder.Configuration["Aspire:Store:Path"] = Path.Combine(workspace, "aspire");
            builder.Configuration["DcpPublisher:CliPath"] = aspire!.DcpCliPath;
            builder.Configuration["DcpPublisher:DashboardPath"] = aspire.DashboardPath;
            builder.Configuration["DcpPublisher:RandomizePorts"] = "false";
            var realm = prepared.AddResource(builder, workspace);
            DistributedApplication app = builder.Build();
            try
            {
                await app.StartAsync(startup.Token);
                await app.ResourceNotifications.WaitForResourceHealthyAsync(realm.Keycloak.Resource.Name, WaitBehavior.StopOnResourceUnavailable, startup.Token);

                var networks = await DockerAsync(["container", "inspect", "--format", "{{json .NetworkSettings.Networks}}", transport.ContainerName], startup.Token);
                networks.ExitCode.ShouldBe(0, networks.ErrorOutput);
                using JsonDocument attached = JsonDocument.Parse(networks.Output);
                network = attached.RootElement.EnumerateObject().ShouldHaveSingleItem().Name;

                var issuer = new Uri(realm.Authority);
                var discoveryUri = new Uri(realm.Authority + "/.well-known/openid-configuration");
                using var client = new HttpClient(new SocketsHttpHandler { UseProxy = false, AllowAutoRedirect = false });
                string hostDiscovery = await client.GetStringAsync(discoveryUri, startup.Token);
                PlatformRealmTransport.MatchesDiscovery(issuer, hostDiscovery).ShouldBeTrue();
                var otherContainer = await DockerAsync(["run", "--rm", "--name", transport.ContainerName + "-test", "--pull", "never", "--label", transport.RunLabel,
                    "--network", network, "redis:7.4-alpine", "wget", "-qO-", discoveryUri.AbsoluteUri], startup.Token);
                otherContainer.ExitCode.ShouldBe(0, otherContainer.ErrorOutput);
                otherContainer.Output.ShouldBe(hostDiscovery);

                var tokenEndpoint = new Uri(realm.Authority + "/protocol/openid-connect/token");
                var realmOperator = new PlatformRealmOperator(tokenEndpoint, prepared.Secret(PlatformRealmOperator.ClientId), transport.CreateHostHandler);
                string token = await new PlatformRealmOperatorTokenSource(realmOperator, transport).CreateGlobalAdministratorTokenAsync(startup.Token);
                var keys = new JsonWebKeySet(await client.GetStringAsync(realm.Authority + "/protocol/openid-connect/certs", startup.Token));
                TokenValidationResult result = await new JsonWebTokenHandler().ValidateTokenAsync(token, new TokenValidationParameters
                {
                    ValidIssuer = realm.Authority,
                    ValidAudience = PlatformRealmContract.GatewayUserAudience,
                    IssuerSigningKeys = keys.GetSigningKeys(),
                    ValidAlgorithms = ["RS256"],
                });
                result.IsValid.ShouldBeTrue(result.Exception?.Message);
            }
            finally
            {
                // Docker --rm normally removes the peer. Also remove it if the bounded client was canceled.
                await DockerAsync(["rm", "--force", transport.ContainerName + "-test"], CancellationToken.None);
                using var teardown = new CancellationTokenSource(TimeSpan.FromSeconds(30));
                try
                {
                    await app.StopAsync(teardown.Token);
                }
                finally
                {
                    await app.DisposeAsync();
                }
            }

            using var cleanup = new CancellationTokenSource(TimeSpan.FromSeconds(30));
            await RequireNoDockerResourcesAsync(transport.RunLabel, network!, cleanup.Token);
        }
        finally
        {
            Directory.Delete(workspace, recursive: true);
        }
    }

    private static async Task RequireNoDockerResourcesAsync(string label, string network, CancellationToken cancellationToken)
    {
        while (!cancellationToken.IsCancellationRequested)
        {
            var containers = await DockerAsync(["ps", "--all", "--quiet", "--filter", "label=" + label], cancellationToken);
            containers.ExitCode.ShouldBe(0, containers.ErrorOutput);
            var networks = await DockerAsync(["network", "ls", "--quiet", "--filter", "name=^" + network + "$"], cancellationToken);
            networks.ExitCode.ShouldBe(0, networks.ErrorOutput);
            if (string.IsNullOrWhiteSpace(containers.Output) && string.IsNullOrWhiteSpace(networks.Output)) return;

            await Task.Delay(150, cancellationToken);
        }

        cancellationToken.ThrowIfCancellationRequested();
    }

    private static Task<CompositionProcessResult> DockerAsync(string[] arguments, CancellationToken cancellationToken) =>
        CompositionProcess.RunAsync(CompositionProcess.CreateStartInfo("docker", arguments, null, null), TimeSpan.FromSeconds(20), cancellationToken);
}
