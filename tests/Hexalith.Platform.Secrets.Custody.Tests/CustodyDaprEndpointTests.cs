using System.Net;
using System.Net.Sockets;
using System.Text;
using Dapr;
using Dapr.Client;
using Hexalith.Platform.Secrets.Inventory;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Shouldly;

namespace Hexalith.Platform.Secrets.Custody.Tests;

public sealed class CustodyDaprEndpointTests
{
    private static IConfiguration BuildConfiguration(string? httpEndpoint = "", string? httpPort = "")
    {
        var values = new Dictionary<string, string?>(StringComparer.Ordinal);
        if (httpEndpoint is not null)
        {
            values[DaprDefaults.DaprHttpEndpointEnvironmentVariableName] = httpEndpoint;
        }

        if (httpPort is not null)
        {
            values[DaprDefaults.DaprHttpPortEnvironmentVariableName] = httpPort;
        }

        return new ConfigurationBuilder().AddInMemoryCollection(values).Build();
    }

    [Fact]
    public void ResolveUsesValidatedSdkDefaultWhenUnset()
    {
        IConfiguration configuration = BuildConfiguration(httpEndpoint: "", httpPort: "");

        Uri endpoint = CustodyDaprEndpoint.Resolve(configuration);

        endpoint.AbsoluteUri.ShouldBe(DaprDefaults.GetDefaultHttpEndpoint(configuration));
        endpoint.Scheme.ShouldBe(Uri.UriSchemeHttp);
        endpoint.IsLoopback.ShouldBeTrue();
        endpoint.Port.ShouldBe(DaprDefaults.DefaultHttpPort);
        endpoint.AbsoluteUri.ShouldEndWith("/");
        endpoint.OriginalString.ShouldEndWith("/");
    }

    [Theory]
    [InlineData("3501", 3501)]
    [InlineData("1", 1)]
    [InlineData("65535", 65535)]
    public void ResolveHonorsNondefaultDaprHttpPort(string configuredPort, int expectedPort)
    {
        IConfiguration configuration = BuildConfiguration(httpEndpoint: "", httpPort: configuredPort);

        Uri endpoint = CustodyDaprEndpoint.Resolve(configuration);

        endpoint.AbsoluteUri.ShouldBe($"http://{DaprDefaults.DefaultDaprHost}:{expectedPort}/");
        endpoint.Port.ShouldBe(expectedPort);
        endpoint.IsLoopback.ShouldBeTrue();
        endpoint.AbsoluteUri.ShouldEndWith("/");
    }

    [Theory]
    [InlineData("http://127.0.0.1:3500", "http://127.0.0.1:3500/")]
    [InlineData("http://127.0.0.1:3500/", "http://127.0.0.1:3500/")]
    [InlineData("http://127.0.0.1:3502", "http://127.0.0.1:3502/")]
    [InlineData("http://127.0.0.1:3502/", "http://127.0.0.1:3502/")]
    [InlineData("http://127.0.0.2:3509", "http://127.0.0.2:3509/")]
    [InlineData("http://127.0.0.1", "http://127.0.0.1/")]
    [InlineData("http://localhost:3504", "http://localhost:3504/")]
    [InlineData("http://LOCALHOST:3504/", "http://localhost:3504/")]
    [InlineData("HTTP://127.0.0.1:3507", "http://127.0.0.1:3507/")]
    [InlineData("http://[::1]:3505", "http://[::1]:3505/")]
    [InlineData("http://[::1]:3505/", "http://[::1]:3505/")]
    [InlineData("http://[0:0:0:0:0:0:0:1]:3506", "http://[::1]:3506/")]
    public void ResolveAcceptsAndNormalizesExplicitLoopbackHttpEndpoints(string configuredEndpoint, string expectedAbsoluteUri)
    {
        IConfiguration configuration = BuildConfiguration(httpEndpoint: configuredEndpoint, httpPort: "");

        Uri endpoint = CustodyDaprEndpoint.Resolve(configuration);

        endpoint.AbsoluteUri.ShouldBe(expectedAbsoluteUri);
        endpoint.OriginalString.ShouldBe(expectedAbsoluteUri);
        endpoint.Scheme.ShouldBe(Uri.UriSchemeHttp);
        endpoint.IsLoopback.ShouldBeTrue();
    }

    [Fact]
    public void ResolvePrefersExplicitDaprHttpEndpointOverDaprHttpPort()
    {
        IConfiguration configuration = BuildConfiguration(httpEndpoint: "http://127.0.0.1:3601", httpPort: "3509");

        Uri endpoint = CustodyDaprEndpoint.Resolve(configuration);

        endpoint.AbsoluteUri.ShouldBe("http://127.0.0.1:3601/");
    }

    [Theory]
    [InlineData("http://example.com:3500")]
    [InlineData("http://192.168.1.10:3500")]
    [InlineData("http://10.0.0.1:3500")]
    [InlineData("http://169.254.169.254:3500")]
    [InlineData("http://0.0.0.0:3500")]
    [InlineData("http://[::]:3500")]
    [InlineData("http://[::ffff:127.0.0.1]:3500")]
    [InlineData("http://localhost.example.com:3500")]
    [InlineData("http://loopback:3500")]
    [InlineData("http://[::1%25lo]:3500/")]
    [InlineData("https://127.0.0.1:3500")]
    [InlineData("https://localhost:3500/")]
    [InlineData("ftp://127.0.0.1:3500")]
    [InlineData("file:///etc/passwd")]
    [InlineData("ws://127.0.0.1:3500")]
    [InlineData("http://user:secret-token@127.0.0.1:3500/")]
    [InlineData("http://user@127.0.0.1:3500/")]
    [InlineData("http://@127.0.0.1:3500/")]
    [InlineData("http://127.0.0.1:3500/?k=v")]
    [InlineData("http://127.0.0.1:3500/?")]
    [InlineData("http://127.0.0.1:3500/#frag")]
    [InlineData("http://127.0.0.1:3500/#")]
    [InlineData("http://127.0.0.1:3500/extra")]
    [InlineData("http://127.0.0.1:3500/v1.0/")]
    [InlineData("http://127.0.0.1:3500//")]
    [InlineData("http://127.0.0.1:3500/.")]
    [InlineData("http://127.0.0.1:3500/..")]
    [InlineData("http://127.0.0.1:3500/./")]
    [InlineData("http://127.0.0.1:3500/extra/..")]
    [InlineData("http://127.0.0.1:3500/extra/../")]
    [InlineData("not-a-uri")]
    [InlineData("/relative/path")]
    [InlineData("127.0.0.1:3500")]
    [InlineData("http://127.0.0.1:0")]
    [InlineData("http://127.0.0.1:65536")]
    [InlineData("http://127.0.0.1:abc")]
    [InlineData(" http://127.0.0.1:3500/")]
    [InlineData("http://127.0.0.1:3500/ ")]
    [InlineData("http://127.0.0.1:3500\\")]
    public void ResolveRefusesInvalidOrNonLoopbackDaprHttpEndpoint(string invalidEndpoint)
    {
        IConfiguration configuration = BuildConfiguration(httpEndpoint: invalidEndpoint, httpPort: "");

        InvalidOperationException error = Should.Throw<InvalidOperationException>(
            () => CustodyDaprEndpoint.Resolve(configuration));

        error.Message.ShouldNotContain("secret-token");
        error.Message.ShouldNotContain(invalidEndpoint);
    }

    [Theory]
    [InlineData("abc")]
    [InlineData("0")]
    [InlineData("-1")]
    [InlineData("65536")]
    [InlineData("3500.5")]
    [InlineData("+3500")]
    [InlineData(" 3500 ")]
    [InlineData("999999999999")]
    public void ResolveRefusesInvalidDaprHttpPort(string invalidPort)
    {
        IConfiguration configuration = BuildConfiguration(httpEndpoint: "", httpPort: invalidPort);

        Should.Throw<InvalidOperationException>(() => CustodyDaprEndpoint.Resolve(configuration));
    }

    [Fact]
    public void ValidateRefusesRelativeAndNonLoopbackUrisDirectly()
    {
        Should.Throw<InvalidOperationException>(() => CustodyDaprEndpoint.Validate(new Uri("/relative", UriKind.Relative)));
        Should.Throw<InvalidOperationException>(() => CustodyDaprEndpoint.Validate(new Uri("https://127.0.0.1:3500/")));
        Should.Throw<InvalidOperationException>(() => CustodyDaprEndpoint.Validate(new Uri("http://example.com:3500/")));
        Should.Throw<InvalidOperationException>(() => CustodyDaprEndpoint.Validate(new Uri("http://127.0.0.1:3500/.")));
        Should.Throw<InvalidOperationException>(() => CustodyDaprEndpoint.Validate(new Uri("http://127.0.0.1:3500/..")));
        Should.Throw<InvalidOperationException>(() => CustodyDaprEndpoint.Validate(new Uri("http://127.0.0.1:3500/extra/..")));
    }

    [Theory]
    [InlineData("", "", "http://localhost:3500/")]
    [InlineData("", "3511", "http://localhost:3511/")]
    [InlineData("http://127.0.0.1:3512", "", "http://127.0.0.1:3512/")]
    [InlineData("http://127.0.0.1:3513/", "", "http://127.0.0.1:3513/")]
    [InlineData("http://[::1]:3514", "", "http://[::1]:3514/")]
    public void AddDaprTransportWiresIdenticalEndpointToHttpClientAndDaprClient(
        string configuredEndpoint,
        string configuredPort,
        string expectedBaseUri)
    {
        var services = new ServiceCollection();
        IConfiguration configuration = BuildConfiguration(httpEndpoint: configuredEndpoint, httpPort: configuredPort);

        using HttpClient transport = CustodyDaprEndpoint.AddDaprTransport(services, configuration);
        using ServiceProvider provider = services.BuildServiceProvider();
        using DaprClient daprClient = provider.GetRequiredService<DaprClient>();

        transport.BaseAddress.ShouldNotBeNull();
        transport.BaseAddress!.AbsoluteUri.ShouldBe(expectedBaseUri);
        transport.Timeout.ShouldBe(TimeSpan.FromSeconds(30));

        using HttpRequestMessage daprRequest = daprClient.CreateInvokeMethodRequest(HttpMethod.Post, "authority", "query-profile");
        var invokerUri = new Uri(transport.BaseAddress, "v1.0/invoke/authority/method/query-profile");
        daprRequest.RequestUri.ShouldBe(invokerUri);
    }

    [Fact]
    public async Task AddDaprTransportDoesNotFollowRedirectsAndTargetsNondefaultLoopbackPort()
    {
        using var listener = new TcpListener(IPAddress.Loopback, 0);
        listener.Start();
        int port = ((IPEndPoint)listener.LocalEndpoint).Port;

        Task<string> serverTask = Task.Run(async () =>
        {
            using TcpClient redirectClient = await listener.AcceptTcpClientAsync(TestContext.Current.CancellationToken);
            using NetworkStream redirectStream = redirectClient.GetStream();
            _ = await ReadHttpRequestLineAsync(redirectStream, TestContext.Current.CancellationToken);
            byte[] redirectResponse = Encoding.ASCII.GetBytes(
                $"HTTP/1.1 302 Found\r\nLocation: http://127.0.0.1:{port}/redirected\r\nContent-Length: 0\r\nConnection: close\r\n\r\n");
            await redirectStream.WriteAsync(redirectResponse, TestContext.Current.CancellationToken);

            using TcpClient invokeClient = await listener.AcceptTcpClientAsync(TestContext.Current.CancellationToken);
            using NetworkStream invokeStream = invokeClient.GetStream();
            string invokeRequestLine = await ReadHttpRequestLineAsync(invokeStream, TestContext.Current.CancellationToken);
            const string body = "{\"ok\":true}";
            byte[] invokeResponse = Encoding.ASCII.GetBytes(
                $"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {body.Length}\r\nConnection: close\r\n\r\n{body}");
            await invokeStream.WriteAsync(invokeResponse, TestContext.Current.CancellationToken);
            return invokeRequestLine;
        }, TestContext.Current.CancellationToken);

        var services = new ServiceCollection();
        IConfiguration configuration = BuildConfiguration(httpEndpoint: $"http://127.0.0.1:{port}", httpPort: "");
        using HttpClient transport = CustodyDaprEndpoint.AddDaprTransport(services, configuration);
        using ServiceProvider provider = services.BuildServiceProvider();
        using DaprClient daprClient = provider.GetRequiredService<DaprClient>();

        using HttpResponseMessage redirectResult = await transport.GetAsync(
            "v1.0/invoke/authority/method/redirect-check",
            TestContext.Current.CancellationToken);
        redirectResult.StatusCode.ShouldBe(HttpStatusCode.Found);

        var invoker = new AuthenticatedSecretsInvoker(
            transport,
            new StaticWorkloadToken("test-bearer"),
            () => "test-dapr-channel");
        string? invokeResult = await invoker.InvokeAsync(
            "authority",
            "query-profile",
            "{}",
            TestContext.Current.CancellationToken);

        string capturedRequestLine = await serverTask;
        invokeResult.ShouldBe("{\"ok\":true}");
        capturedRequestLine.ShouldBe("POST /v1.0/invoke/authority/method/query-profile HTTP/1.1");

        using HttpRequestMessage daprRequest = daprClient.CreateInvokeMethodRequest(HttpMethod.Post, "authority", "query-profile");
        daprRequest.RequestUri.ShouldBe(new Uri($"http://127.0.0.1:{port}/v1.0/invoke/authority/method/query-profile"));
    }

    private static async Task<string> ReadHttpRequestLineAsync(NetworkStream stream, CancellationToken cancellationToken)
    {
        var builder = new StringBuilder();
        byte[] buffer = new byte[1024];
        while (!builder.ToString().Contains("\r\n\r\n", StringComparison.Ordinal))
        {
            int read = await stream.ReadAsync(buffer, cancellationToken);
            if (read == 0)
            {
                break;
            }

            builder.Append(Encoding.ASCII.GetString(buffer, 0, read));
        }

        string raw = builder.ToString();
        int lineEnd = raw.IndexOf("\r\n", StringComparison.Ordinal);
        return lineEnd >= 0 ? raw[..lineEnd] : raw;
    }

    private sealed class StaticWorkloadToken(string? token) : IInventoryWorkloadToken
    {
        public bool Configured => !string.IsNullOrWhiteSpace(token);

        public Task<string?> GetAsync(CancellationToken cancellationToken) => Task.FromResult(token);
    }
}
