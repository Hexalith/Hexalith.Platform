namespace Hexalith.Platform.Composition;

using System.Net;
using System.Net.Sockets;
using System.Text.Json;
using Hexalith.Builds.Tooling.Runtime;
using Microsoft.Extensions.Diagnostics.HealthChecks;

/// <summary>Checks the generated Development issuer from both sides of a run-owned Docker network.</summary>
internal sealed class PlatformRealmTransport(string runId, Uri issuer) : IHealthCheck
{
    // The absolute DNS form bypasses the ordinary localhost entry in a container's hosts file.
    // Docker DNS resolves it through the network alias; the Development host must resolve it to loopback.
    internal const string Host = "localhost.";
    internal const string NetworkAlias = "localhost";

    private readonly TaskCompletionSource _verified = new(TaskCreationOptions.RunContinuationsAsynchronously);

    internal string ContainerName => "platform-local-realm-" + runId;

    internal string RunLabel => CompositionEnvironment.ContainerRunLabel + "=" + runId;

    internal Task WaitForVerificationAsync(CancellationToken cancellationToken) => _verified.Task.WaitAsync(cancellationToken);

    internal static void RequireHostResolution()
    {
        using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(3));
        try
        {
            IPAddress[] addresses = Dns.GetHostAddressesAsync(Host, timeout.Token).GetAwaiter().GetResult();
            if (addresses.Contains(IPAddress.Loopback) && addresses.All(address => IPAddress.IsLoopback(address))) return;
        }
        catch (Exception error) when (error is SocketException or OperationCanceledException)
        {
            throw Refusal(error);
        }

        throw Refusal();

        static InvalidDataException Refusal(Exception? inner = null) => new(
            $"platform-local-realm: the complete package issuer '{Host}' must resolve on the Development host to IPv4 loopback and no non-loopback addresses.", inner);
    }

    internal static string BypassProxy(string? lower, string? upper)
    {
        string configured = string.IsNullOrEmpty(lower) ? upper ?? string.Empty : lower;
        return string.Join(',', configured.Split(',', StringSplitOptions.TrimEntries | StringSplitOptions.RemoveEmptyEntries)
            .Append(Host).Distinct(StringComparer.OrdinalIgnoreCase));
    }

    internal SocketsHttpHandler CreateHostHandler() => new()
    {
        UseProxy = false,
        AllowAutoRedirect = false,
        ConnectCallback = async (connection, cancellationToken) =>
        {
            if (connection.DnsEndPoint.Host != Host || connection.DnsEndPoint.Port != issuer.Port)
                throw new HttpRequestException("platform-local-realm: unexpected Development issuer destination.");

            var socket = new Socket(AddressFamily.InterNetwork, SocketType.Stream, ProtocolType.Tcp);
            try
            {
                await socket.ConnectAsync(IPAddress.Loopback, issuer.Port, cancellationToken).ConfigureAwait(false);
                return new NetworkStream(socket, ownsSocket: true);
            }
            catch
            {
                socket.Dispose();
                throw;
            }
        },
    };

    /// <summary>Uses the canonical issuer in both probes and accepts only exact advertised OIDC endpoints.</summary>
    public async Task<HealthCheckResult> CheckHealthAsync(HealthCheckContext context, CancellationToken cancellationToken = default)
    {
        string discoveryPath = issuer.AbsolutePath + "/.well-known/openid-configuration";
        string port = issuer.Port.ToString(System.Globalization.CultureInfo.InvariantCulture);
        using var bound = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        bound.CancelAfter(TimeSpan.FromSeconds(5));
        try
        {
            using var client = new HttpClient(CreateHostHandler()) { MaxResponseContentBufferSize = 64 * 1024 };
            string discovery = await client.GetStringAsync(new Uri(issuer, discoveryPath), bound.Token).ConfigureAwait(false);
            if (!MatchesDiscovery(issuer, discovery))
                return HealthCheckResult.Unhealthy("Generated realm discovery from the Development host changed the issuer, JWKS URI or token endpoint.");

            // Validate the actual Docker mapping and inspect only the fields needed to identify this run's realm.
            string inspect = "{{.Id}} {{.State.Running}} {{index .Config.Labels \"" + CompositionEnvironment.ContainerRunLabel
                + "\"}} {{range .NetworkSettings.Networks}}{{.IPAddress}} {{end}}{{range index .NetworkSettings.Ports \"" + port + "/tcp\"}}{{.HostIp}} {{.HostPort}} {{end}}";
            var owned = await DockerAsync(["container", "inspect", "--format", inspect, ContainerName], bound.Token).ConfigureAwait(false);
            string[] fields = owned.Output.Split((char[]?)null, StringSplitOptions.RemoveEmptyEntries);
            if (!Succeeded(owned) || fields is not [string id, "true", string owner, string address, "127.0.0.1", string hostPort]
                || id.Length != 64 || !id.All(Uri.IsHexDigit) || owner != runId || hostPort != port
                || !IPAddress.TryParse(address, out IPAddress? networkAddress) || IPAddress.IsLoopback(networkAddress))
            {
                return HealthCheckResult.Unhealthy("Generated realm does not have the expected run-owned Docker network and loopback port.");
            }

            // Query the alias from inside the run network. Checking its address prevents an in-container fallback to loopback.
            const string probe = """
                set -euo pipefail
                lookup=$(getent ahostsv4 "$1")
                while read -r address _; do [[ "$address" == "$2" ]]; done <<< "$lookup"
                exec 3<>"/dev/tcp/$1/$3"
                printf 'GET %s HTTP/1.0\r\nHost: %s:%s\r\nConnection: close\r\n\r\n' "$4" "$1" "$3" >&3
                IFS= read -r status <&3
                [[ "$status" == HTTP/*\ 200\ * ]]
                while IFS= read -r header <&3; do [[ "$header" != $'\r' ]] || break; done
                cat <&3
                """;
            var network = await DockerAsync(["exec", id, "/usr/bin/timeout", "3", "/bin/bash", "-c", probe, "realm-discovery", Host, address, hostPort, discoveryPath], bound.Token).ConfigureAwait(false);
            if (!Succeeded(network)) return HealthCheckResult.Unhealthy("Generated realm discovery is unavailable on the run-owned Docker network.");
            if (!MatchesDiscovery(issuer, network.Output))
                return HealthCheckResult.Unhealthy("Generated realm discovery on the run-owned Docker network changed the issuer, JWKS URI or token endpoint.");

            _verified.TrySetResult();
            return HealthCheckResult.Healthy();
        }
        catch (Exception error) when (error is HttpRequestException or IOException or InvalidOperationException)
        {
            return HealthCheckResult.Unhealthy("Generated realm discovery is unavailable on the Development host.");
        }
        catch (OperationCanceledException) when (!cancellationToken.IsCancellationRequested)
        {
            return HealthCheckResult.Unhealthy("Generated realm discovery exceeded the local transport probe deadline.");
        }
    }

    internal static bool MatchesDiscovery(Uri issuer, string discovery)
    {
        try
        {
            using var data = JsonDocument.Parse(discovery, new JsonDocumentOptions { AllowDuplicateProperties = false });
            JsonElement root = data.RootElement;
            return root.ValueKind == JsonValueKind.Object
                && Matches("issuer", issuer.AbsoluteUri)
                && Matches("jwks_uri", issuer.AbsoluteUri + "/protocol/openid-connect/certs")
                && Matches("token_endpoint", issuer.AbsoluteUri + "/protocol/openid-connect/token");

            bool Matches(string key, string expected) => root.TryGetProperty(key, out JsonElement value)
                && value.ValueKind == JsonValueKind.String && value.GetString() == expected;
        }
        catch (JsonException)
        {
            return false;
        }
    }

    private static Task<CompositionProcessResult> DockerAsync(string[] arguments, CancellationToken cancellationToken) =>
        CompositionProcess.RunAsync(CompositionProcess.CreateStartInfo("docker", arguments, null, null), TimeSpan.FromSeconds(4), cancellationToken);

    private static bool Succeeded(CompositionProcessResult result) =>
        result.Started && result.ExitCode == 0 && !result.TimedOut && !result.OutputTruncated;
}
