using System.Globalization;
using System.Net;
using System.Net.Sockets;
using Dapr;
using Dapr.Client;

namespace Hexalith.Platform.Secrets.Custody;

/// <summary>Resolves and validates the loopback HTTP Dapr endpoint shared by standalone custody clients.</summary>
internal static class CustodyDaprEndpoint
{
    private const string InvalidEndpointMessage = "Dapr HTTP endpoint must be a valid loopback HTTP URI without userinfo, path, query, or fragment.";
    private const string InvalidPortMessage = "Dapr HTTP port must be an integer between 1 and 65535.";

    internal static readonly TimeSpan TransportTimeout = TimeSpan.FromSeconds(30);

    /// <summary>Resolves the configured Dapr HTTP endpoint via SDK defaults and validates it as a loopback HTTP base URI ending in '/'.</summary>
    internal static Uri Resolve(IConfiguration configuration)
    {
        ArgumentNullException.ThrowIfNull(configuration);

        string? rawPort = GetSetting(configuration, DaprDefaults.DaprHttpPortEnvironmentVariableName);
        if (!string.IsNullOrWhiteSpace(rawPort)
            && (!int.TryParse(rawPort, NumberStyles.None, CultureInfo.InvariantCulture, out int parsedPort)
                || parsedPort < 1
                || parsedPort > 65535))
        {
            throw new InvalidOperationException(InvalidPortMessage);
        }

        string? rawEndpoint = GetSetting(configuration, DaprDefaults.DaprHttpEndpointEnvironmentVariableName);
        if (!string.IsNullOrWhiteSpace(rawEndpoint))
        {
            _ = Validate(rawEndpoint);
        }

        string resolved;
        try
        {
            resolved = DaprDefaults.GetDefaultHttpEndpoint(configuration);
        }
        catch (Exception ex) when (ex is not InvalidOperationException)
        {
            throw new InvalidOperationException(InvalidEndpointMessage, ex);
        }

        return Validate(resolved);
    }

    /// <summary>Validates that an endpoint string is an absolute loopback HTTP URI without userinfo, path, query, or fragment, normalized to end in '/'.</summary>
    internal static Uri Validate(string? endpoint)
    {
        if (string.IsNullOrWhiteSpace(endpoint)
            || endpoint.Any(ch => char.IsWhiteSpace(ch) || char.IsControl(ch))
            || endpoint.Contains('\\', StringComparison.Ordinal)
            || endpoint.Contains('%', StringComparison.Ordinal)
            || !Uri.TryCreate(endpoint, UriKind.Absolute, out Uri? parsed))
        {
            throw new InvalidOperationException(InvalidEndpointMessage);
        }

        return Validate(parsed);
    }

    /// <summary>Validates that a URI is an absolute loopback HTTP URI without userinfo, path, query, or fragment, normalized to end in '/'.</summary>
    internal static Uri Validate(Uri endpoint)
    {
        if (endpoint is null
            || !endpoint.IsAbsoluteUri
            || endpoint.OriginalString.Any(ch => char.IsWhiteSpace(ch) || char.IsControl(ch))
            || endpoint.OriginalString.Contains('\\', StringComparison.Ordinal)
            || endpoint.OriginalString.Contains('%', StringComparison.Ordinal)
            || !string.Equals(endpoint.Scheme, Uri.UriSchemeHttp, StringComparison.OrdinalIgnoreCase)
            || !IsLoopbackHost(endpoint)
            || endpoint.Port is < 1 or > 65535
            || !string.IsNullOrEmpty(endpoint.UserInfo)
            || !string.IsNullOrEmpty(endpoint.Query)
            || !string.IsNullOrEmpty(endpoint.Fragment)
            || endpoint.GetComponents(UriComponents.UserInfo | UriComponents.Query | UriComponents.Fragment | UriComponents.KeepDelimiter, UriFormat.Unescaped).Length > 0
            || !string.Equals(endpoint.AbsolutePath, "/", StringComparison.Ordinal)
            || !HasNoRawPathSegment(endpoint.OriginalString))
        {
            throw new InvalidOperationException(InvalidEndpointMessage);
        }

        string canonical = endpoint.AbsoluteUri;
        if (!canonical.EndsWith('/'))
        {
            canonical += "/";
        }

        return string.Equals(endpoint.OriginalString, canonical, StringComparison.Ordinal)
            ? endpoint
            : new Uri(canonical, UriKind.Absolute);
    }

    /// <summary>Creates the bounded non-redirecting <see cref="HttpClient"/> used by <c>AuthenticatedSecretsInvoker</c>.</summary>
    internal static HttpClient CreateTransportClient(Uri endpoint)
    {
        Uri validated = Validate(endpoint);
        return new HttpClient(new HttpClientHandler { AllowAutoRedirect = false })
        {
            BaseAddress = validated,
            Timeout = TransportTimeout,
        };
    }

    /// <summary>Creates a <see cref="DaprClient"/> configured with the exact validated HTTP endpoint.</summary>
    internal static DaprClient CreateDaprClient(Uri endpoint)
    {
        Uri validated = Validate(endpoint);
        return new DaprClientBuilder().UseHttpEndpoint(validated.AbsoluteUri).Build();
    }

    /// <summary>Resolves the validated Dapr HTTP endpoint once, registers the matching <see cref="DaprClient"/> singleton, and returns the matching transport <see cref="HttpClient"/>.</summary>
    internal static HttpClient AddDaprTransport(IServiceCollection services, IConfiguration configuration)
    {
        ArgumentNullException.ThrowIfNull(services);
        Uri endpoint = Resolve(configuration);
        services.AddSingleton(CreateDaprClient(endpoint));
        return CreateTransportClient(endpoint);
    }

    private static string? GetSetting(IConfiguration configuration, string name) =>
        configuration[name] ?? Environment.GetEnvironmentVariable(name);

    private static bool IsLoopbackHost(Uri uri) => uri.HostNameType switch
    {
        UriHostNameType.IPv4 =>
            IPAddress.TryParse(uri.DnsSafeHost, out IPAddress? ip)
            && ip.AddressFamily == AddressFamily.InterNetwork
            && IPAddress.IsLoopback(ip),
        UriHostNameType.IPv6 =>
            IPAddress.TryParse(uri.DnsSafeHost, out IPAddress? ip)
            && ip.AddressFamily == AddressFamily.InterNetworkV6
            && ip.ScopeId == 0
            && !ip.IsIPv4MappedToIPv6
            && ip.Equals(IPAddress.IPv6Loopback),
        UriHostNameType.Dns =>
            string.Equals(uri.Host, "localhost", StringComparison.OrdinalIgnoreCase)
            && HasExplicitLocalhostAuthority(uri.OriginalString),
        _ => false,
    };

    private static bool HasExplicitLocalhostAuthority(string originalString)
    {
        int schemeSeparator = originalString.IndexOf("://", StringComparison.Ordinal);
        if (schemeSeparator < 0)
        {
            return false;
        }

        ReadOnlySpan<char> afterScheme = originalString.AsSpan(schemeSeparator + 3);
        const string localhost = "localhost";
        if (!afterScheme.StartsWith(localhost, StringComparison.OrdinalIgnoreCase))
        {
            return false;
        }

        return afterScheme.Length == localhost.Length
            || afterScheme[localhost.Length] is ':' or '/';
    }

    private static bool HasNoRawPathSegment(string originalString)
    {
        int schemeSeparator = originalString.IndexOf("://", StringComparison.Ordinal);
        if (schemeSeparator < 0)
        {
            return false;
        }

        int pathStart = originalString.IndexOf('/', schemeSeparator + 3);
        return pathStart < 0 || pathStart == originalString.Length - 1;
    }
}
