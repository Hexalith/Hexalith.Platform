namespace Hexalith.Platform.Composition;

using System.Net;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;

using Aspire.Hosting;
using Microsoft.Extensions.Configuration;

/// <summary>One protected host selection. There is deliberately no IConfiguration binding for this capability.</summary>
internal sealed class WorksRegistryPreparation
{
    internal const string Tenant = "sdk415-tree-q131-01";
    internal const string Redirect = "https://registry-ui.works.test/oidc/callback";
    internal const string Issuer = "http://127.0.0.1:19090/realms/hexalith-local";

    internal sealed record Ports(int Placement, int Sentry, int Scheduler, int EventStoreDaprHttp)
    {
        internal void Validate(int redis)
        {
            int[] ports = [Placement, Sentry, Scheduler, EventStoreDaprHttp, redis, 19090];
            if (ports.Any(port => port is < 1024 or 6379 or >= 65535) || ports.Distinct().Count() != ports.Length)
                throw Denied();
        }
    }

    internal sealed record Selection(Guid Scope, Guid Realm, Guid Client, string Profile, string ProfileDigest,
        string Redis, string Gateway, string Secret, int Lifetime, string RuntimeDigest,
        string KeycloakDigest, string SentryDigest, string PlacementDigest, string SchedulerDigest, Ports ControlPorts)
    {
        public override string ToString() => nameof(Selection);
    }

    internal static Selection? ReadProtected()
    {
        if (!OperatingSystem.IsLinux()) return null;
        var start = new System.Diagnostics.ProcessStartInfo("/usr/libexec/hexalith/works-registry-authorize")
        {
            UseShellExecute = false, RedirectStandardOutput = true, RedirectStandardError = true,
        };
        start.Environment.Clear();
        using var process = System.Diagnostics.Process.Start(start) ?? throw Denied();
        try
        {
            var output = process.StandardOutput.ReadToEndAsync();
            var error = process.StandardError.ReadToEndAsync();
            if (!process.WaitForExit(11000) || process.ExitCode != 0
                || error.GetAwaiter().GetResult().Length != 0) return null;
            string json = output.GetAwaiter().GetResult();
            if (json.Length is 0 or > 4096) return null;
            var selection = JsonSerializer.Deserialize<Selection>(json, new JsonSerializerOptions
            {
                AllowDuplicateProperties = false, RespectNullableAnnotations = true, RespectRequiredConstructorParameters = true,
                UnmappedMemberHandling = System.Text.Json.Serialization.JsonUnmappedMemberHandling.Disallow,
            }) ?? throw Denied();
            RequireSdkTemp(selection, Path.GetTempPath());
            return selection;
        }
        catch { throw Denied(); }
        finally
        {
            if (!process.HasExited)
            {
                process.Kill(entireProcessTree: true);
                process.WaitForExit();
            }
        }
    }

    private readonly Func<Selection?> _read;
    internal Selection Selected { get; }
    internal string Root => Path.GetDirectoryName(Selected.Profile)!;
    internal string AuditDirectory => $"/run/hexalith/works-registry-audit-{Selected.Scope:D}";

    internal static void RequireSdkTemp(Selection selection, string directory)
    {
        // The EventStore SDK calls Directory.CreateTempSubdirectory during composition.
        // The protected manager sets TMPDIR before this AppHost process starts.
        string expected = $"/var/lib/hexalith/works-registry-fleets/registry-{selection.Scope:D}/sdk-temp";
        if (Path.TrimEndingDirectorySeparator(directory) != expected) throw Denied();
    }

    internal WorksRegistryPreparation(Func<Selection?> read)
    {
        _read = read;
        Selected = read() ?? throw Denied();
        string[] ids = [Selected.Scope.ToString(), Selected.Realm.ToString(), Selected.Client.ToString()];
        if (!OperatingSystem.IsLinux() || ids.Contains(Guid.Empty.ToString()) || ids.Distinct().Count() != 3
            || Selected.Profile != $"/var/lib/hexalith/works-registry-fleets/registry-{Selected.Scope:D}/profile.json"
            || Selected.Secret.Length is < 32 or > 128 || Selected.Secret.Any(c => !char.IsAsciiLetterOrDigit(c) && c is not '-' and not '_')
            || Selected.Lifetime is < 1 or > 300 || !Private(Selected.Gateway)
            || !IPEndPoint.TryParse(Selected.Redis, out var address) || !IPAddress.Loopback.Equals(address.Address)
            || address.Port is < 1024 or 6379 or 19090 or >= 65535 || address.ToString() != Selected.Redis
            || new[] { Selected.ProfileDigest, Selected.RuntimeDigest, Selected.KeycloakDigest,
                Selected.SentryDigest, Selected.PlacementDigest, Selected.SchedulerDigest }.Any(
                    digest => digest.Length != 64 || !digest.All(char.IsAsciiHexDigitLower)))
            throw Denied();
        Selected.ControlPorts.Validate(address.Port);
    }

    internal static bool Private(string value) =>
        IPAddress.TryParse(value, out var address) && address.ToString() == value
        && address.GetAddressBytes() is [10, _, _, _] or [172, >= 16 and <= 31, _, _] or [192, 168, _, _];

    internal void Require()
    {
        if (_read() != Selected) throw Denied();
    }

    internal void Validate(IDistributedApplicationBuilder builder)
    {
        Require();
        IConfiguration configuration = builder.Configuration;
        if (!configuration.GetValue<bool>("Platform:Works:RegistryAdmission")
            || WorksPreviewModel.RegistryUiRedirect(builder, true) != Redirect
            || configuration["Platform:Works:SyntheticTenantId"] != Tenant
            || configuration["Platform:Works:DevelopmentCatalogProfile"] != Selected.Profile
            || new[] { "Platform:Works:RegistryCallbacks", "Platform:Works:ProofRuntimeManifest",
                    "Platform:Works:SourceRoot", "Platform:Works:EventStoreSourceRoot", "Dapr:Mtls:CertificateDirectory",
                    "Platform:Works:ProductionProfile" }.Any(key => configuration.GetSection(key).Exists()))
            throw Denied();
    }

    internal void RequireRuntime(string home)
    {
        Require();
        string file = Path.Combine(home, ".dapr", "bin", "daprd");
        if (file != "/opt/hexalith/dapr/.dapr/bin/daprd" || new FileInfo(file).LinkTarget is not null) throw Denied();
        using var stream = File.OpenRead(file);
        if (Convert.ToHexStringLower(SHA256.HashData(stream)) != Selected.RuntimeDigest) throw Denied();
    }

    internal string Isolate(string source, string workspace, int sentryPort)
    {
        Require();
        string target = Path.Combine(workspace, Path.GetFileName(source));
        string registry = Path.Combine(Root, "discovery", "name-resolution.db");
        string result = Discovery(File.ReadAllText(source), registry, sentryPort);
        Require();
        using var output = new FileStream(target, FileMode.CreateNew);
        output.Write(Encoding.UTF8.GetBytes(result));
        return target;
    }

    internal static string Discovery(string input, string database, int sentryPort)
    {
        if (!Path.IsPathFullyQualified(database) || database.IndexOfAny(['"', '\\', '\n', '\r']) >= 0
            || sentryPort is < 1024 or >= 65535) throw Denied();
        string newline = input.Contains("\nspec:\r\n", StringComparison.Ordinal) ? "\r\n" : "\n";
        string[] lines = input.Split(newline);
        if (lines.Count(line => line == "spec:") != 1
            || lines.Count(line => line.StartsWith("    sentryAddress:", StringComparison.Ordinal)) != 1
            || lines.Any(line => line.TrimStart().StartsWith("nameResolution:", StringComparison.Ordinal))
            || !lines.Contains("  mtls:") || !lines.Contains("    enabled: true") || !lines.Contains("  accessControl:"))
            throw Denied();
        int spec = Array.IndexOf(lines, "spec:");
        lines[Array.FindIndex(lines, line => line.StartsWith("    sentryAddress:", StringComparison.Ordinal))] =
            $"    sentryAddress: \"127.0.0.1:{sentryPort}\"";
        return string.Join(newline, [.. lines.Take(spec + 1), "  nameResolution:", "    component: sqlite",
            "    version: v1", "    configuration:", $"      connectionString: \"{database}\"",
            "      busyTimeout: \"5s\"", "      timeout: \"2s\"", "      disableWAL: \"true\"", .. lines.Skip(spec + 1)]);
    }

    internal string InstanceImport(string import)
    {
        Require();
        JsonObject realm = JsonNode.Parse(import)!.AsObject();
        realm["id"] = Selected.Realm.ToString("D");
        realm["accessTokenLifespan"] = Selected.Lifetime;
        var ui = realm["clients"]!.AsArray().Single(c => c!["clientId"]!.GetValue<string>() == PlatformRealmContract.RegistryUi)!;
        ui["id"] = Selected.Client.ToString("D");
        return realm.ToJsonString();
    }

    internal static InvalidOperationException Denied() => new(PlatformLocalRealm.RegistryBlocked);
}
