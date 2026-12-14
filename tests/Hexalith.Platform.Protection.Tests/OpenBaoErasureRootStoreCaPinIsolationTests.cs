using System.Net;
using System.Net.Security;
using System.Net.Sockets;
using System.Reflection;
using System.Security.Authentication;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using Shouldly;

namespace Hexalith.Platform.Protection.Tests;

/// <summary>Regression tests proving OpenBaoErasureRootStore owns its pinned CA per instance with no AsyncLocal handoff or cross-store leakage.</summary>
public sealed class OpenBaoErasureRootStoreCaPinIsolationTests
{
    private readonly ErasureRootInstallation _installation = new("erc", "enrollment", "transit", "heads", new Dictionary<string, string> { ["tenant"] = "epoch" });
    private static CancellationToken Token => TestContext.Current.CancellationToken;

    [Fact]
    public void OpenBaoErasureRootStoreHasNoAsyncLocalField()
    {
        FieldInfo[] fields = typeof(OpenBaoErasureRootStore).GetFields(
            BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance);

        fields.ShouldNotContain(field =>
            field.FieldType.IsGenericType && field.FieldType.GetGenericTypeDefinition() == typeof(AsyncLocal<>));
        fields.ShouldNotContain(field =>
            field.Name.Contains("PendingPinned", StringComparison.OrdinalIgnoreCase));
    }

    [Fact]
    public async Task DisposingStoreAOnSameAsyncFlowLeavesStoreBPinIntactAndDisposingStoreBDisposesOnlyStoreB()
    {
        var (leafA, caA) = IssueCa("erc-l2189-ca-a");
        var (leafB, caB) = IssueCa("erc-l2189-ca-b");
        using (leafA)
        using (leafB)
        {
            string token = "erc-l2189-token-" + Guid.NewGuid().ToString("N");
            string variable = "ERC_L2189_ISO_" + Guid.NewGuid().ToString("N");
            Environment.SetEnvironmentVariable(variable, token);
            try
            {
                using var serverB = new MultiHandshakeTlsServer(leafB, leafA);
                using var storeA = new OpenBaoErasureRootStore(
                    new Uri("https://127.0.0.1:1/"),
                    _installation with { TrustedCaCertificatePem = caA },
                    "env:" + variable,
                    TimeSpan.FromSeconds(5));
                using var storeB = new OpenBaoErasureRootStore(
                    new Uri($"https://127.0.0.1:{serverB.Port}/"),
                    _installation with { TrustedCaCertificatePem = caB },
                    "env:" + variable,
                    TimeSpan.FromSeconds(5));

                X509Certificate2 certA = GetPinnedCa(storeA).ShouldNotBeNull();
                X509Certificate2 certB = GetPinnedCa(storeB).ShouldNotBeNull();
                ReferenceEquals(certA, certB).ShouldBeFalse();
                certA.Thumbprint.ShouldNotBe(certB.Thumbprint);

                // Disposing store A disposes only A's CA; store B's CA remains live and strictly pinned to CA-B.
                storeA.Dispose();
                AssertDisposed(certA);
                certB.Handle.ShouldNotBe(IntPtr.Zero);

                // First TLS handshake on store B presents leaf signed by CA-B -> accepted, token transmitted.
                await ReadIgnoringTransportAsync(storeB);
                // Second TLS handshake on store B presents leaf signed by CA-A -> rejected, token never transmitted.
                await ReadIgnoringTransportAsync(storeB);

                string[] received = await serverB.WaitForResultsAsync();
                received.Length.ShouldBe(2);
                received[0].ShouldContain(token);
                received[1].ShouldNotContain(token);

                // Disposing store B disposes store B's CA.
                storeB.Dispose();
                AssertDisposed(certB);
            }
            finally
            {
                Environment.SetEnvironmentVariable(variable, null);
            }
        }
    }

    [Theory]
    [InlineData("invalid-credential")]
    [InlineData("invalid-store-id")]
    [InlineData("invalid-enrollment-id")]
    [InlineData("non-root-path")]
    [InlineData("non-https-scheme")]
    [InlineData("empty-native-keys")]
    [InlineData("duplicate-native-keys")]
    [InlineData("relative-uri")]
    [InlineData("zero-timeout")]
    [InlineData("excessive-timeout")]
    public async Task FailedStoreAConstructionNeverLeaksCaOntoAsyncFlowOrAffectsStoreBOrSyntheticStore(string failureMode)
    {
        var (leafA, caA) = IssueCa("erc-l2189-fail-a");
        var (leafB, caB) = IssueCa("erc-l2189-fail-b");
        using (leafA)
        using (leafB)
        {
            string token = "erc-l2189-fail-token-" + Guid.NewGuid().ToString("N");
            string variable = "ERC_L2189_FAIL_" + Guid.NewGuid().ToString("N");
            Environment.SetEnvironmentVariable(variable, token);
            try
            {
                using var serverExistingB = new MultiHandshakeTlsServer(leafB, leafA);
                using var existingStoreB = new OpenBaoErasureRootStore(
                    new Uri($"https://127.0.0.1:{serverExistingB.Port}/"),
                    _installation with { TrustedCaCertificatePem = caB },
                    "env:" + variable,
                    TimeSpan.FromSeconds(5));

                // Fail construction of store A on the same async flow.
                Should.Throw<ArgumentException>(() => ConstructFailingStore(failureMode, caA, variable));

                // A subsequent synthetic internal store on the same async flow must not adopt any certificate from store A.
                using var syntheticHttp = new HttpClient(new ErasureRootTransportHandler((_, _) => ErasureRootTransportHandler.Json("{}")))
                {
                    BaseAddress = new Uri("https://erc.invalid/"),
                    Timeout = TimeSpan.FromSeconds(5),
                };
                using var syntheticStore = new OpenBaoErasureRootStore(syntheticHttp, _installation, "env:" + variable);
                GetPinnedCa(syntheticStore).ShouldBeNull();

                // A subsequent production store B on the same async flow keeps CA-B's pin strictly isolated.
                using var serverSubsequentB = new MultiHandshakeTlsServer(leafB, leafA);
                using var subsequentStoreB = new OpenBaoErasureRootStore(
                    new Uri($"https://127.0.0.1:{serverSubsequentB.Port}/"),
                    _installation with { TrustedCaCertificatePem = caB },
                    "env:" + variable,
                    TimeSpan.FromSeconds(5));

                // Disposing the synthetic store cannot affect either store B instance.
                syntheticStore.Dispose();

                await ReadIgnoringTransportAsync(existingStoreB);
                await ReadIgnoringTransportAsync(existingStoreB);
                string[] existingResults = await serverExistingB.WaitForResultsAsync();
                existingResults[0].ShouldContain(token);
                existingResults[1].ShouldNotContain(token);

                await ReadIgnoringTransportAsync(subsequentStoreB);
                await ReadIgnoringTransportAsync(subsequentStoreB);
                string[] subsequentResults = await serverSubsequentB.WaitForResultsAsync();
                subsequentResults[0].ShouldContain(token);
                subsequentResults[1].ShouldNotContain(token);
            }
            finally
            {
                Environment.SetEnvironmentVariable(variable, null);
            }
        }
    }

    [Theory]
    [InlineData("invalid-credential", true)]
    [InlineData("invalid-store-id", true)]
    [InlineData("invalid-enrollment-id", true)]
    [InlineData("non-root-path", true)]
    [InlineData("empty-native-keys", true)]
    [InlineData("duplicate-native-keys", true)]
    [InlineData("invalid-credential", false)]
    public void InternalConstructorValidationFailureDisposesPinnedCaAndOwnedHttpClient(string failureMode, bool ownsHttp)
    {
        var (leaf, caPem) = IssueCa("erc-l2189-dispose-check");
        using (leaf)
        {
            using var handler = new TrackingHandler();
            using var http = new HttpClient(handler, disposeHandler: true)
            {
                BaseAddress = failureMode == "non-root-path" ? new Uri("https://127.0.0.1/not-root/") : new Uri("https://127.0.0.1/"),
                Timeout = TimeSpan.FromSeconds(5),
            };
            using var pinnedCa = X509Certificate2.CreateFromPem(caPem);

            ErasureRootInstallation installation = failureMode switch
            {
                "invalid-store-id" => _installation with { StoreId = "bad/store" },
                "invalid-enrollment-id" => _installation with { EnrollmentId = "bad/enrollment" },
                "empty-native-keys" => _installation with { NativeKeys = new Dictionary<string, string>() },
                "duplicate-native-keys" => _installation with
                {
                    NativeKeys = new Dictionary<string, string> { ["tenant-a"] = "same-key", ["tenant-b"] = "same-key" },
                },
                _ => _installation,
            };
            string credentialReference = failureMode == "invalid-credential" ? "not-env-ref" : "env:ERC_DISPOSE_CHECK";

            Should.Throw<ArgumentException>(() =>
                new OpenBaoErasureRootStore(http, installation, credentialReference, ownsHttp: ownsHttp, pinnedCa: pinnedCa));

            AssertDisposed(pinnedCa);
            handler.Disposed.ShouldBe(ownsHttp);
        }
    }

    [Fact]
    public async Task CreatePinnedHandlerKeepsDistinctCaPinsIsolatedAcrossHandlers()
    {
        var (leafA, caA) = IssueCa("erc-l2189-handler-a");
        var (leafB, caB) = IssueCa("erc-l2189-handler-b");
        using (leafA)
        using (leafB)
        {
            using var serverA = new MultiHandshakeTlsServer(leafA, leafB);
            using var serverB = new MultiHandshakeTlsServer(leafB, leafA);

            using var handlerA = OpenBaoErasureRootStore.CreatePinnedHandler(caA);
            using var handlerB = OpenBaoErasureRootStore.CreatePinnedHandler(caB);

            using (var clientA = new HttpClient(handlerA, disposeHandler: false) { Timeout = TimeSpan.FromSeconds(5) })
            {
                await GetIgnoringTransportAsync(clientA, $"https://127.0.0.1:{serverA.Port}/");
                await GetIgnoringTransportAsync(clientA, $"https://127.0.0.1:{serverA.Port}/");
            }

            // Disposing handler A must not affect handler B's CA validation.
            handlerA.Dispose();

            using (var clientB = new HttpClient(handlerB, disposeHandler: false) { Timeout = TimeSpan.FromSeconds(5) })
            {
                await GetIgnoringTransportAsync(clientB, $"https://127.0.0.1:{serverB.Port}/");
                await GetIgnoringTransportAsync(clientB, $"https://127.0.0.1:{serverB.Port}/");
            }

            string[] resultsA = await serverA.WaitForResultsAsync();
            resultsA[0].ShouldContain("GET / HTTP/");
            resultsA[1].ShouldBeEmpty();

            string[] resultsB = await serverB.WaitForResultsAsync();
            resultsB[0].ShouldContain("GET / HTTP/");
            resultsB[1].ShouldBeEmpty();
        }
    }

    private OpenBaoErasureRootStore ConstructFailingStore(string failureMode, string caPem, string envVariable)
    {
        ErasureRootInstallation baseInstall = _installation with { TrustedCaCertificatePem = caPem };
        return failureMode switch
        {
            "invalid-credential" => new OpenBaoErasureRootStore(new Uri("https://127.0.0.1/"), baseInstall, "not-an-env-var", TimeSpan.FromSeconds(5)),
            "invalid-store-id" => new OpenBaoErasureRootStore(new Uri("https://127.0.0.1/"), baseInstall with { StoreId = "invalid/store" }, "env:" + envVariable, TimeSpan.FromSeconds(5)),
            "invalid-enrollment-id" => new OpenBaoErasureRootStore(new Uri("https://127.0.0.1/"), baseInstall with { EnrollmentId = "invalid/enrollment" }, "env:" + envVariable, TimeSpan.FromSeconds(5)),
            "non-root-path" => new OpenBaoErasureRootStore(new Uri("https://127.0.0.1/not-root/"), baseInstall, "env:" + envVariable, TimeSpan.FromSeconds(5)),
            "non-https-scheme" => new OpenBaoErasureRootStore(new Uri("http://127.0.0.1/"), baseInstall, "env:" + envVariable, TimeSpan.FromSeconds(5)),
            "empty-native-keys" => new OpenBaoErasureRootStore(new Uri("https://127.0.0.1/"), baseInstall with { NativeKeys = new Dictionary<string, string>() }, "env:" + envVariable, TimeSpan.FromSeconds(5)),
            "duplicate-native-keys" => new OpenBaoErasureRootStore(
                new Uri("https://127.0.0.1/"),
                baseInstall with { NativeKeys = new Dictionary<string, string> { ["tenant-a"] = "shared", ["tenant-b"] = "shared" } },
                "env:" + envVariable,
                TimeSpan.FromSeconds(5)),
            "relative-uri" => new OpenBaoErasureRootStore(new Uri("/relative", UriKind.Relative), baseInstall, "env:" + envVariable, TimeSpan.FromSeconds(5)),
            "zero-timeout" => new OpenBaoErasureRootStore(new Uri("https://127.0.0.1/"), baseInstall, "env:" + envVariable, TimeSpan.Zero),
            "excessive-timeout" => new OpenBaoErasureRootStore(new Uri("https://127.0.0.1/"), baseInstall, "env:" + envVariable, TimeSpan.FromSeconds(31)),
            _ => throw new ArgumentOutOfRangeException(nameof(failureMode), failureMode, null),
        };
    }

    private static X509Certificate2? GetPinnedCa(OpenBaoErasureRootStore store)
    {
        FieldInfo field = typeof(OpenBaoErasureRootStore).GetField("_pinnedCa", BindingFlags.NonPublic | BindingFlags.Instance)
            .ShouldNotBeNull();
        return (X509Certificate2?)field.GetValue(store);
    }

    private static void AssertDisposed(X509Certificate2 certificate)
    {
        certificate.Handle.ShouldBe(IntPtr.Zero);
        Should.Throw<CryptographicException>(() => _ = certificate.RawData);
    }

    private static async Task ReadIgnoringTransportAsync(OpenBaoErasureRootStore store)
    {
        try { await store.ReadHeadAsync("tenant", Token); }
        catch (HttpRequestException) { }
    }

    private static async Task GetIgnoringTransportAsync(HttpClient client, string url)
    {
        try { using var _ = await client.GetAsync(new Uri(url), Token); }
        catch (HttpRequestException) { }
    }

    private static (X509Certificate2 Leaf, string CaPem) IssueCa(string name)
    {
        using var caKey = ECDsa.Create(ECCurve.NamedCurves.nistP256);
        var caRequest = new CertificateRequest("CN=" + name, caKey, HashAlgorithmName.SHA256);
        caRequest.CertificateExtensions.Add(new X509BasicConstraintsExtension(true, false, 0, true));
        caRequest.CertificateExtensions.Add(new X509KeyUsageExtension(X509KeyUsageFlags.KeyCertSign | X509KeyUsageFlags.CrlSign, true));
        caRequest.CertificateExtensions.Add(new X509SubjectKeyIdentifierExtension(caRequest.PublicKey, false));
        using var ca = caRequest.CreateSelfSigned(DateTimeOffset.UtcNow.AddDays(-1), DateTimeOffset.UtcNow.AddDays(2));
        using var leafKey = ECDsa.Create(ECCurve.NamedCurves.nistP256);
        var leafRequest = new CertificateRequest("CN=127.0.0.1", leafKey, HashAlgorithmName.SHA256);
        var san = new SubjectAlternativeNameBuilder();
        san.AddIpAddress(IPAddress.Loopback);
        leafRequest.CertificateExtensions.Add(san.Build());
        leafRequest.CertificateExtensions.Add(new X509BasicConstraintsExtension(false, false, 0, false));
        using var issued = leafRequest.Create(ca, DateTimeOffset.UtcNow.AddDays(-1), DateTimeOffset.UtcNow.AddDays(1), [1, 2, 3, 4, 5, 6, 7, 8]);
        return (issued.CopyWithPrivateKey(leafKey), ca.ExportCertificatePem());
    }

    private sealed class TrackingHandler : HttpMessageHandler
    {
        public bool Disposed { get; private set; }

        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
            => throw new InvalidOperationException("Transport should not be invoked during construction failure.");

        protected override void Dispose(bool disposing)
        {
            Disposed = true;
            base.Dispose(disposing);
        }
    }

    private sealed class MultiHandshakeTlsServer : IDisposable
    {
        private readonly TcpListener _listener;
        private readonly Task<string[]> _results;

        public MultiHandshakeTlsServer(params X509Certificate2[] leaves)
        {
            _listener = new TcpListener(IPAddress.Loopback, 0);
            _listener.Start();
            Port = ((IPEndPoint)_listener.LocalEndpoint).Port;
            _results = RunAsync(leaves);
        }

        public int Port { get; }

        public Task<string[]> WaitForResultsAsync() => _results.WaitAsync(TimeSpan.FromSeconds(10), Token);

        private async Task<string[]> RunAsync(X509Certificate2[] leaves)
        {
            var received = new string[leaves.Length];
            try
            {
                for (int index = 0; index < leaves.Length; index++)
                {
                    using var tcp = await _listener.AcceptTcpClientAsync(Token);
                    await using var ssl = new SslStream(tcp.GetStream(), false);
                    try
                    {
                        await ssl.AuthenticateAsServerAsync(new SslServerAuthenticationOptions
                        {
                            ServerCertificate = leaves[index],
                            ClientCertificateRequired = false,
                            EnabledSslProtocols = SslProtocols.Tls12 | SslProtocols.Tls13,
                        }, Token);
                        var buffer = new byte[8192];
                        int count = await ssl.ReadAsync(buffer, Token);
                        await ssl.WriteAsync("HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"u8.ToArray(), Token);
                        received[index] = Encoding.ASCII.GetString(buffer, 0, count);
                    }
                    catch (Exception)
                    {
                        received[index] = string.Empty;
                    }
                }

                return received;
            }
            finally
            {
                _listener.Stop();
            }
        }

        public void Dispose() => _listener.Stop();
    }
}
