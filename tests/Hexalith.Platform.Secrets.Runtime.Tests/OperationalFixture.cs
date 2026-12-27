using System.Collections.Concurrent;
using System.Diagnostics;
using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json.Nodes;

using Dapr.Client;

using Hexalith.Platform.Custody;
using Hexalith.Platform.Secrets.Runtime;

using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;

using NSubstitute;

using Shouldly;

namespace Hexalith.Platform.Secrets.Runtime.Tests;

// Script only the three independent Dapr authorities, authenticated scope, clock and secret store.
internal sealed class OperationalFixture : TimeProvider, IOperationalCallerSource, ISecretsDaprInvoker, IDisposable
{
    internal static readonly DateTimeOffset Start = new(2026, 12, 27, 12, 0, 0, TimeSpan.Zero);
    internal const string Handle = "opaque-canary-214";
    internal const string Credential = "credential-canary-729";
    internal const string Location = "location-canary-581";
    internal const string Diagnostic = "raw-canary-483";
    internal const string Personal = "actor-canary-832";
    internal const string Content = "content-canary-653";
    internal const string KeyLabel = "fixture-1";
    internal readonly string Tenant;
    internal readonly DaprClient Client = Substitute.For<DaprClient>();
    internal readonly ConcurrentQueue<(string Store, string Reference, string NativeVersion)> Reads = new();
    internal readonly ConcurrentQueue<(string App, JsonObject Request)> Calls = new();
    internal readonly ConcurrentQueue<Dictionary<string, string>> Responses = new();
    internal OperationalSecretsOptions Options { get; }
    internal DateTimeOffset Now = Start;
    internal DateTimeOffset? Retired { get; set; }
    internal DateTimeOffset TechnicalEnd = Start.AddDays(2);
    internal string? Revoked { get; set; }
    internal string Revision = "inventory-1";
    internal string Decision = "authorized";
    internal bool Missing { get; set; }
    internal string Native = "17";
    internal string? Failure { get; set; }
    internal Action<string, JsonObject>? Alter { get; set; }
    internal Func<string, string, Task<Dictionary<string, string>>>? Reply { get; set; }
    internal OperationalCaller Authorized { get; }
    public OperationalCaller? Current { get; set; }
    private readonly ILoggerFactory _logger = Substitute.For<ILoggerFactory>();
    private readonly ServiceProvider _root;
    private readonly IServiceScope _scope;

    internal OperationalFixture(string tenant = "A", Action<IServiceCollection, OperationalSecretsOptions>? compose = null)
    {
        Tenant = tenant;
        Current = Authorized = new("host-" + tenant, "subject-" + tenant, tenant, "inspect", "1");
        Options = new(new("store", "reader", "inventory", "profiles",
            PlatformAcceptedEnvelopeTiming.Bind("p1", "issuer", "audience", Start.AddDays(-1), Start.AddDays(3)),
            TimeSpan.FromSeconds(3)), Authorized.Host, "access",
            new("reader", "read-policy", "read-lease"), new("auditor", "audit-policy", "audit-lease"));
        Client.GetSecretAsync(Arg.Any<string>(), Arg.Any<string>(), Arg.Any<IReadOnlyDictionary<string, string>>(), Arg.Any<CancellationToken>())
            .Returns(call => ReadAsync(call.ArgAt<string>(0), call.ArgAt<string>(1), call.ArgAt<IReadOnlyDictionary<string, string>>(2)));
        var services = new ServiceCollection();
        services.AddSingleton<TimeProvider>(this);
        services.AddSingleton<IOperationalCallerSource>(this);
        services.AddSingleton<ISecretsDaprInvoker>(this);
        services.AddSingleton(Client);
        services.AddSingleton(_logger);
        if (compose is null) { services.AddOperationalSecrets(Options); }
        else { compose(services, Options); }
        _root = services.BuildServiceProvider(validateScopes: true);
        _scope = _root.CreateScope();
    }

    internal T Get<T>() where T : notnull => _scope.ServiceProvider.GetRequiredService<T>();
    public override DateTimeOffset GetUtcNow() => Now;
    internal static string Z(DateTimeOffset t) => t.UtcDateTime.ToString("O", CultureInfo.InvariantCulture);
    internal static string Path(string tenant, string purpose) => $"{Location}/{tenant}/{purpose}";
    internal static byte[] Key(string path, string version)
        => path == Path("system", "ReleaseManifest") && version == "17" ? Enumerable.Range(0, 32).Select(n => (byte)n).ToArray()
            : SHA256.HashData(Encoding.UTF8.GetBytes("key-canary-932" + path + version));

    private async Task<Dictionary<string, string>> ReadAsync(string store, string path, IReadOnlyDictionary<string, string> metadata)
    {
        string native = metadata.Count == 1 && metadata.TryGetValue("version_id", out string? id) ? id : "wrong";
        Reads.Enqueue((store, path, native));
        if (Failure == "store") { throw new IOException(Diagnostic); }
        Dictionary<string, string> response = Reply is not null ? await Reply(path, native)
            : new() { ["value"] = path.EndsWith("/ProviderCredential", StringComparison.Ordinal) ? Credential : Convert.ToBase64String(Key(path, native)) };
        Responses.Enqueue(response);
        return response;
    }

    public Task<string?> InvokeAsync(string appId, string method, string jsonBody, CancellationToken cancellationToken)
    {
        JsonObject request = JsonNode.Parse(jsonBody)!.AsObject();
        Calls.Enqueue((appId, request));
        if (appId == Failure) { throw new IOException(Diagnostic); }
        JsonObject proof = (appId, method) switch
        {
            ("profiles", "query-profile") => new()
            {
                ["issuer"] = "issuer", ["audience"] = "audience", ["version"] = "p1",
                ["notBefore"] = Z(Start.AddDays(-1)), ["validUntil"] = Z(Start.AddDays(3)),
                ["maximumLifetimeSeconds"] = 300, ["clockSkewSeconds"] = 30, ["rotationOverlapSeconds"] = 600,
                ["recoveryHorizonSeconds"] = 86400, ["replayRetentionSeconds"] = 604800,
            },
            ("access", "authorize-secret-read") => Grant(request),
            ("inventory", "query-inventory") => new()
            {
                ["observedAt"] = Z(Now), ["validUntil"] = Z(Now.AddSeconds(20)), ["binding"] = Binding(request),
            },
            _ => throw new InvalidOperationException(Diagnostic),
        };
        var reply = new JsonObject { ["request"] = request.DeepClone(), ["proof"] = proof };
        Alter?.Invoke(appId, reply);
        return Task.FromResult<string?>(reply.ToJsonString());
    }

    private JsonObject Grant(JsonObject request)
    {
        static bool Workload(JsonNode? w, string identity, string policy, string lease, string permission)
            => w is JsonObject { Count: 4 } && w["identity"]?.ToString() == identity && w["policy"]?.ToString() == policy
                && w["lease"]?.ToString() == lease && w["permission"]?.ToString() == permission;
        bool authorized = request["callerRevision"]?.ToString() == "1" && request["profileVersion"]?.ToString() == "p1"
            && request["authorityReference"]?.ToString() == "inventory" && request["storeName"]?.ToString() == "store"
            && Workload(request["data"], "reader", "read-policy", "read-lease", "read")
            && Workload(request["metadata"], "auditor", "audit-policy", "audit-lease", "metadata-only")
            && request["caller"]?.ToString() == Authorized.Subject && request["callerTenant"]?.ToString() == Tenant
            && request["operation"]?.ToString() == Authorized.Operation && request["host"]?.ToString() == Authorized.Host
            && (request["purpose"]?.ToString() != "ProviderCredential" || request["provider"]?.ToString() == "provider"
                && request["model"]?.ToString() == "model" && request["handle"]?.ToString() == Handle && request["tenantId"]?.ToString() == Tenant);
        var grant = new JsonObject
        {
            ["status"] = authorized ? Decision : "denied", ["observedAt"] = Z(Now), ["validUntil"] = Z(Now.AddSeconds(20)),
        };
        if (authorized && Decision == "authorized")
        {
            grant["dataLeaseUntil"] = Z(Now.AddMinutes(2));
            grant["metadataLeaseUntil"] = Z(Now.AddMinutes(1));
            grant["authorityRevision"] = "grant-1";
            grant["binding"] = Binding(request);
        }
        return grant;
    }

    private JsonObject? Binding(JsonObject request)
    {
        string purpose = request["purpose"]!.ToString();
        bool provider = purpose == "ProviderCredential";
        if (provider && Missing) { return new() { ["revision"] = Revision, ["status"] = "absent" }; }
        string active = Retired is null ? KeyLabel : "fixture-2";
        string version = request["requestedVersion"]?.ToString() ?? active;
        if (version != active && version != KeyLabel) { return null; }
        string path = Path(request["tenantId"]!.ToString(), purpose);
        string native = provider ? Native : version == KeyLabel ? "17" : "24";
        var binding = new JsonObject
        {
            ["revision"] = Revision, ["secretReference"] = path, ["secretVersion"] = native, ["secretField"] = "value",
        };
        if (provider) { binding["status"] = "present"; return binding; }
        binding["version"] = version;
        binding["keyState"] = Revoked == version ? "Revoked" : version == active ? "Active" : "Retained";
        binding["notBefore"] = Z(Start.AddDays(-1));
        binding["verifyUntil"] = Z(TechnicalEnd);
        binding["retiredAt"] = version == active ? null : Z(Retired!.Value);
        binding["materialSha256"] = Convert.ToHexStringLower(SHA256.HashData(Key(path, native)));
        return binding;
    }

    internal static void Safe(string output)
    {
        foreach (var (tenant, purpose) in new[] { ("A", "TrustedEnvelope"), ("A", "ContentDigest"), ("B", "TrustedEnvelope"),
            ("B", "ContentDigest"), ("system", "SecurityObservation"), ("system", "ReleaseManifest") })
        {
            foreach (string version in new[] { "17", "24" })
            {
                byte[] key = Key(Path(tenant, purpose), version);
                output.Contains(Convert.ToBase64String(key), StringComparison.Ordinal).ShouldBeFalse();
                output.Contains(Convert.ToHexString(key), StringComparison.OrdinalIgnoreCase).ShouldBeFalse();
            }
        }
        foreach (string marker in new[] { Handle, Credential, Location, Diagnostic, Personal, Content, "key-canary-932" })
        {
            output.Contains(marker, StringComparison.Ordinal).ShouldBeFalse();
        }
    }

    internal async Task AssertIsolatedAsync(Func<Task> exercise)
    {
        using var root = new Activity("isolated-operation").Start();
        int children = 0;
        using var listener = new ActivityListener
        {
            ShouldListenTo = _ => true,
            Sample = (ref ActivityCreationOptions<ActivityContext> _) => ActivitySamplingResult.AllData,
            ActivityStarted = a => { if (a.TraceId == root.TraceId) { Interlocked.Increment(ref children); } },
        };
        ActivitySource.AddActivityListener(listener);
        await exercise();
        children.ShouldBe(0);
        root.Events.ShouldBeEmpty();
        root.Tags.ShouldBeEmpty();
        root.Baggage.ShouldBeEmpty();
        _logger.ReceivedCalls().ShouldBeEmpty();
        _scope.ServiceProvider.GetService<ITrustedEnvelopeReplayRegistrar>().ShouldBeNull();
        _scope.ServiceProvider.GetService<ISecurityObservationRecorder>().ShouldBeNull();
        Client.ReceivedCalls().All(c => c.GetMethodInfo().Name == nameof(DaprClient.GetSecretAsync)).ShouldBeTrue();
        Calls.All(c => c.App is "access" or "profiles" or "inventory").ShouldBeTrue();
    }

    public void Dispose()
    {
        _scope.Dispose();
        _root.Dispose();
    }
}
