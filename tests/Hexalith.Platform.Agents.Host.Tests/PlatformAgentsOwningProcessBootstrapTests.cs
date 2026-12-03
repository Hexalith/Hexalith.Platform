namespace Hexalith.Platform.Agents.Host.Tests;

using System.Security.Cryptography;
using System.Text.Json;
using Dapr.Client;
using Hexalith.Agents.Server.Ports;
using Hexalith.EventStore.Contracts.Security;
using Hexalith.Platform.Custody;
using Microsoft.AspNetCore.Builder;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using NSubstitute;
using Shouldly;

public sealed class PlatformAgentsOwningProcessBootstrapTests
{
    [Fact]
    public void NoInstallationSectionSelectsFallback()
    {
        IConfiguration configuration = new ConfigurationBuilder().AddInMemoryCollection(new Dictionary<string, string?>
        {
            ["Agents:Replay:Reference"] = "reference-only",
        }).Build();

        PlatformAgentsOwningProcessBootstrap.Load(configuration).ShouldBeNull();
    }

    [Fact]
    public void ExplicitInstallationLoadsThePrivateGraphWithoutGrantingAvailability()
    {
        using var fixture = new References();
        WebApplicationBuilder builder = WebApplication.CreateBuilder([]);
        builder.Configuration.AddInMemoryCollection(fixture.Settings);
        PlatformAgentsOwningProcessBootstrap bootstrap = PlatformAgentsOwningProcessBootstrap.Load(builder.Configuration).ShouldNotBeNull();
        using DaprClient dapr = Substitute.For<DaprClient>();

        bootstrap.Configure(builder, dapr);
        using ServiceProvider provider = builder.Services.BuildServiceProvider();

        provider.GetRequiredService<IPlatformHmacKeyProvider>().ShouldBeOfType<DaprPlatformHmacKeyProvider>();
        provider.GetRequiredService<IPlatformSigningProfileProvider>().ShouldBeOfType<DaprPlatformSigningProfileProvider>();
        provider.GetRequiredService<IAgentTrustedCommandAdmission>().ShouldBeOfType<PlatformAgentTrustedCommandAdmission>();
        provider.GetServices<IHostedService>().OfType<ReplicatedSecurityObservationSpoolWorker>().ShouldHaveSingleItem();
        provider.GetService<ITrustedEnvelopeReplayRegistrar>().ShouldBeNull();
        provider.GetService<ISecurityObservationRecorder>().ShouldBeNull();
        provider.GetService<ReplicatedSecurityObservationSpool>().ShouldBeNull();
        provider.GetService<IGovernanceScopeGuard>().ShouldBeNull();
        provider.GetRequiredService<IAgentDependencyAvailability>().Check("EXT-HOST-1").ShouldNotBeNull();
        provider.GetRequiredService<IAgentDependencyAvailability>().Check("EXT-SECRETS-1").ShouldNotBeNull();
    }

    [Fact]
    public void ExpiredProfileIsRejectedBeforePrivateServicesAreComposed()
    {
        using var fixture = new References(expired: true);
        WebApplicationBuilder builder = WebApplication.CreateBuilder([]);
        builder.Configuration.AddInMemoryCollection(fixture.Settings);
        PlatformAgentsOwningProcessBootstrap bootstrap = PlatformAgentsOwningProcessBootstrap.Load(builder.Configuration).ShouldNotBeNull();
        using DaprClient dapr = Substitute.For<DaprClient>();

        Should.Throw<InvalidOperationException>(() => bootstrap.Configure(builder, dapr))
            .Message.ShouldBe("DependencyNotAvailable: EXT-HOST-1 owning-process CurrentHmacProfile.");
        builder.Services.ShouldNotContain(service => service.ServiceType == typeof(Fr34ProtectionGate));
        dapr.ReceivedCalls().ShouldBeEmpty();
    }

    [Theory]
    [InlineData("GuardAuthorityCredential")]
    [InlineData("CompromiseSubscriberCredential")]
    public void RequiredMountedCredentialsAreCheckedBeforePrivateServicesAreComposed(string missing)
    {
        using var fixture = new References();
        string credential = missing == "GuardAuthorityCredential"
            ? fixture.Settings["Agents:OwningProcess:GuardAuthority:CredentialFile"]!
            : fixture.SubscriberCredential;
        File.Delete(credential);
        WebApplicationBuilder builder = WebApplication.CreateBuilder([]);
        builder.Configuration.AddInMemoryCollection(fixture.Settings);
        PlatformAgentsOwningProcessBootstrap bootstrap = PlatformAgentsOwningProcessBootstrap.Load(builder.Configuration).ShouldNotBeNull();
        using DaprClient dapr = Substitute.For<DaprClient>();

        Should.Throw<InvalidOperationException>(() => bootstrap.Configure(builder, dapr))
            .Message.ShouldBe("DependencyNotAvailable: EXT-HOST-1 owning-process " + missing + ".");
        builder.Services.ShouldNotContain(service => service.ServiceType == typeof(Fr34ProtectionGate));
        dapr.ReceivedCalls().ShouldBeEmpty();
    }

    [Theory]
    [InlineData("GuardAuthority:AppId", "different-owner", "GuardAuthority")]
    [InlineData("DrainMaximumCount", "0", "DrainMaximumCount")]
    [InlineData("DrainIntervalSeconds", "4294968", "DrainIntervalSeconds")]
    [InlineData("Recorder:CredentialFile", "relative-secret-reference", "CredentialFile")]
    [InlineData("RuntimeReferenceFile", "", "RuntimeReferenceFile")]
    public void SelectedInstallationRejectsIncompleteOrMismatchedReferences(string field, string value, string error)
    {
        using var fixture = new References();
        fixture.Settings["Agents:OwningProcess:" + field] = value;
        IConfiguration configuration = new ConfigurationBuilder().AddInMemoryCollection(fixture.Settings).Build();

        Should.Throw<InvalidOperationException>(() => PlatformAgentsOwningProcessBootstrap.Load(configuration))
            .Message.ShouldBe("DependencyNotAvailable: EXT-HOST-1 owning-process " + error + ".");
    }

    private sealed class References : IDisposable
    {
        private readonly DirectoryInfo _root = Directory.CreateTempSubdirectory("agents-owner-test-");
        internal Dictionary<string, string?> Settings { get; } = new(StringComparer.Ordinal);
        internal string SubscriberCredential => Path.Combine(_root.FullName, "subscriber.credential");

        internal References(bool expired = false)
        {
            string runtimePath = Path.Combine(_root.FullName, "runtime.json");
            File.WriteAllText(SubscriberCredential, "test-bearer-subscriber");
            DateTimeOffset now = DateTimeOffset.UtcNow;
            File.WriteAllText(runtimePath, JsonSerializer.Serialize(new
            {
                runtime = new
                {
                    providerBinding = "test-hmac-store",
                    hmacCredentialReference = "test-hmac-credential",
                    currentInventoryAuthorityReference = "test-inventory",
                    profileReference = "test-profile",
                    issuer = "test-issuer",
                    audience = "test-audience",
                    profileVersion = "test-version",
                    profileNotBefore = now.AddHours(-2),
                    profileValidUntil = now.AddHours(expired ? -1 : 1),
                    callTimeout = 5,
                    compromiseSubscriptionReference = "test-revocation-subscriber",
                    compromiseSubscriberCredentialReference = "file:" + SubscriberCredential,
                    compromiseGuardMirrorReference = "guard",
                    currentRevocationReference = "test-revocations",
                },
            }));
            Add("RuntimeReferenceFile", runtimePath);
            Add("DrainIntervalSeconds", "60");
            Add("DrainMaximumCount", "1");
            Add("ProtectionTarget:EngineId", "test-engine");
            Add("ProtectionTarget:EngineVersion", new string('a', 40));
            Add("ProtectionTarget:CustodyTargetId", "test-custody");
            Add("ProtectionTarget:TenantId", "test-tenant");
            foreach ((string role, string appId) in new (string, string)[]
            {
                ("GuardAuthority", "guard"), ("SpoolAuthority", "spool"), ("Recorder", "recorder"),
                ("ReplayAuthority", "replay"), ("ProtectionEngine", "engine"), ("ProtectionObserver", "observer"),
            })
            {
                using ECDsa key = ECDsa.Create(ECCurve.NamedCurves.nistP256);
                string anchor = Path.Combine(_root.FullName, appId + ".pem");
                string credential = Path.Combine(_root.FullName, appId + ".credential");
                File.WriteAllText(anchor, key.ExportSubjectPublicKeyInfoPem());
                File.WriteAllText(credential, "test-bearer-" + appId);
                Add(role + ":AppId", appId);
                Add(role + ":PublicAnchorFile", anchor);
                Add(role + ":CredentialFile", credential);
                Add(role + ":EnrollmentId", "test-enrollment-" + appId);
                Add(role + ":Scope", "test-scope-" + appId);
                Add(role + ":TrustRevision", "test-revision");
            }
        }

        private void Add(string name, string value) => Settings.Add("Agents:OwningProcess:" + name, value);

        public void Dispose() => _root.Delete(recursive: true);
    }
}
