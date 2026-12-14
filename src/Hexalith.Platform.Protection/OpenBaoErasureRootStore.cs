using System.Buffers;
using System.Globalization;
using System.Collections.Concurrent;
using System.Net;
using System.Net.Http.Headers;
using System.Net.Security;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace Hexalith.Platform.Protection;

/// <summary>Native OpenBao 2.6.2 transit and KV v2 CAS transport for the dedicated A1 installation. Contains no provisioning, snapshot, export or automatic mutation retry.</summary>
public sealed class OpenBaoErasureRootStore : IErasureRootStore, IDisposable
{
    private const int MaximumResponseBytes = 32 * 1024 * 1024;
    internal const int MaximumHeadBytes = 30 * 1024 * 1024;
    private static readonly ConcurrentDictionary<string, X509Certificate2> PinnedCertificates = new(StringComparer.Ordinal);
    private readonly HttpClient _http;
    private readonly ErasureRootInstallation _installation;
    private readonly string _credentialEnvironmentVariable;
    private readonly bool _ownsHttp;
    private readonly X509Certificate2? _pinnedCa;

    /// <summary>Creates an owned native transport with redirects and proxies disabled before any credential-bearing request.</summary>
    /// <param name="endpoint">Exact dedicated HTTPS installation endpoint.</param>
    /// <param name="installation">Installed reference-only configuration.</param>
    /// <param name="credentialReference">Dedicated native environment reference, never its value.</param>
    /// <param name="operationTimeout">Bounded complete request and body deadline.</param>
    public OpenBaoErasureRootStore(Uri endpoint, ErasureRootInstallation installation, string credentialReference, TimeSpan? operationTimeout = null)
        : this(CreateProductionTransport(endpoint, installation, operationTimeout ?? TimeSpan.FromSeconds(30)), installation, credentialReference)
    { }

    private OpenBaoErasureRootStore((HttpClient Client, X509Certificate2 PinnedCa) transport, ErasureRootInstallation installation, string credentialReference)
        : this(transport.Client, installation, credentialReference, ownsHttp: true, pinnedCa: transport.PinnedCa)
    { }

    private static HttpClient CreateClient(Uri endpoint, TimeSpan timeout)
    {
        if (endpoint is null || !endpoint.IsAbsoluteUri || timeout <= TimeSpan.Zero || timeout > TimeSpan.FromSeconds(30))
        { throw new ArgumentException("Exact bounded native endpoint required."); }
        var handler = new HttpClientHandler { AllowAutoRedirect = false, UseProxy = false };
        HttpClient? client = null;
        try
        {
            client = new HttpClient(handler, disposeHandler: true);
            handler = null;
            client.BaseAddress = endpoint;
            client.Timeout = timeout;
            return client;
        }
        catch
        {
            client?.Dispose();
            handler?.Dispose();
            throw;
        }
    }

    private static (HttpClient Client, X509Certificate2 PinnedCa) CreateProductionTransport(Uri endpoint, ErasureRootInstallation installation, TimeSpan timeout)
    {
        ArgumentNullException.ThrowIfNull(installation);
        X509Certificate2 certificate = LoadPinnedCertificate(installation.TrustedCaCertificatePem);
        HttpClientHandler? handler = null;
        HttpClient? client = null;
        try
        {
            if (endpoint is null || !endpoint.IsAbsoluteUri || timeout <= TimeSpan.Zero || timeout > TimeSpan.FromSeconds(30))
            { throw new ArgumentException("Exact bounded native endpoint required."); }
            handler = new HttpClientHandler { AllowAutoRedirect = false, UseProxy = false };
            handler.ServerCertificateCustomValidationCallback = (_, presented, _, errors) => ValidatePinnedCa(presented, certificate, errors);
            client = new HttpClient(handler, disposeHandler: true);
            handler = null;
            client.BaseAddress = endpoint;
            client.Timeout = timeout;
            return (client, certificate);
        }
        catch
        {
            client?.Dispose();
            handler?.Dispose();
            certificate.Dispose();
            throw;
        }
    }

    private static X509Certificate2 LoadPinnedCertificate(string? pem)
    {
        if (string.IsNullOrWhiteSpace(pem)) { throw new ArgumentException("Dedicated erasure-root TLS CA pin required."); }
        try { return X509Certificate2.CreateFromPem(pem); }
        catch (Exception exception) when (exception is CryptographicException or ArgumentException) { throw new ArgumentException("Dedicated erasure-root TLS CA pin required.", exception); }
    }

    internal static HttpMessageHandler CreatePinnedHandler(string? pem)
    {
        X509Certificate2 certificate = PinnedCertificates.GetOrAdd(pem ?? "", value => LoadPinnedCertificate(value));
        var handler = new HttpClientHandler { AllowAutoRedirect = false, UseProxy = false };
        handler.ServerCertificateCustomValidationCallback = (_, presented, _, errors) => ValidatePinnedCa(presented, certificate, errors);
        return handler;
    }

    private static bool ValidatePinnedCa(X509Certificate? presented, X509Certificate2 pinnedCa, SslPolicyErrors errors)
    {
        if (presented is null || errors.HasFlag(SslPolicyErrors.RemoteCertificateNameMismatch) || errors.HasFlag(SslPolicyErrors.RemoteCertificateNotAvailable)) { return false; }
        using var certificate = new X509Certificate2(presented);
        using var chain = new X509Chain();
        chain.ChainPolicy.TrustMode = X509ChainTrustMode.CustomRootTrust;
        chain.ChainPolicy.CustomTrustStore.Add(pinnedCa);
        chain.ChainPolicy.RevocationMode = X509RevocationMode.NoCheck;
        return chain.Build(certificate);
    }

    internal static OpenBaoErasureRootStore CreateDisposableLoopback(Uri endpoint, ErasureRootInstallation installation, string credentialReference, TimeSpan? timeout = null)
        => new(CreateClient(endpoint, timeout ?? TimeSpan.FromSeconds(30)), installation, credentialReference, allowDisposableLoopback: true, ownsHttp: true);

    /// <summary>Explicit internal transport seam for synthetic or owned disposable native handlers.</summary>
    /// <param name="http">Dedicated client with a bounded timeout and fixed base address.</param>
    /// <param name="installation">Installed reference-only configuration.</param>
    /// <param name="credentialReference">Environment reference of the dedicated native credential, never its value.</param>
    /// <param name="allowDisposableLoopback">Allows HTTP only at a loopback address for disposable component integration.</param>
    /// <param name="ownsHttp">Disposes a controlled owned client, including validation failure.</param>
    /// <param name="pinnedCa">Dedicated erasure-root TLS CA owned by this store. Production construction supplies it; synthetic handlers omit it.</param>
    internal OpenBaoErasureRootStore(HttpClient http, ErasureRootInstallation installation, string credentialReference,
        bool allowDisposableLoopback = false, bool ownsHttp = false, X509Certificate2? pinnedCa = null)
    {
        try
        {
            ArgumentNullException.ThrowIfNull(http);
            ArgumentNullException.ThrowIfNull(installation);
            if (!Regex.IsMatch(installation.StoreId ?? "", "\\A[A-Za-z0-9][A-Za-z0-9._-]{0,255}\\z", RegexOptions.CultureInvariant)
                || !Regex.IsMatch(installation.EnrollmentId ?? "", "\\A[A-Za-z0-9][A-Za-z0-9._-]{0,255}\\z", RegexOptions.CultureInvariant))
            { throw new ArgumentException("Canonical bounded store and enrollment identities required."); }
            if (http.BaseAddress is not { } address || !string.IsNullOrEmpty(address.UserInfo)
                || !string.IsNullOrEmpty(address.Query) || !string.IsNullOrEmpty(address.Fragment)
                || address.AbsolutePath != "/" || address.Scheme != "https" && !(allowDisposableLoopback && address.Scheme == "http" && address.IsLoopback)
                || http.Timeout <= TimeSpan.Zero || http.Timeout > TimeSpan.FromSeconds(30)
                || !Regex.IsMatch(credentialReference, "^env:[A-Za-z_][A-Za-z0-9_]*$", RegexOptions.CultureInvariant)
                || installation.DurabilityPolicy != ErasureRootDurabilityPolicy.None || installation.NativeKeys.Count == 0)
            {
                throw new ArgumentException("Complete dedicated ERC transport enrollment required.");
            }
            Segment(installation.HeadMount);
            Segment(installation.TransitMount);
            foreach (var entry in installation.NativeKeys)
            {
                ErasureRootTenantIdentity.Validate(entry.Key);
                Segment(entry.Value);
            }
            if (installation.NativeKeys.Values.Distinct(StringComparer.Ordinal).Count() != installation.NativeKeys.Count)
            {
                throw new ArgumentException("Each tenant requires a distinct native epoch key.");
            }
            _http = http;
            _installation = installation;
            _credentialEnvironmentVariable = credentialReference[4..];
            _ownsHttp = ownsHttp;
            _pinnedCa = pinnedCa;
        }
        catch { if (ownsHttp) { http?.Dispose(); } pinnedCa?.Dispose(); throw; }
    }

    /// <inheritdoc />
    public void Dispose() { if (_ownsHttp) { _http.Dispose(); } _pinnedCa?.Dispose(); }

    /// <summary>Test-only observation point for the native response buffers owned by <see cref="TrimAsync"/> and key-metadata reads.
    /// Null by default; it receives the actual buffer while it is in use and never changes behavior, wire format or configuration.</summary>
    internal Action<string, byte[]>? ResponseBufferObserver { get; set; }

    private void ObserveResponse(string name, byte[]? buffer)
    {
        if (buffer is not null) { ResponseBufferObserver?.Invoke(name, buffer); }
    }

    /// <inheritdoc />
    public async Task<ErasureRootHeadSnapshot?> ReadHeadAsync(string tenantId, CancellationToken cancellationToken)
    {
        Key(tenantId);
        byte[]? bytes = await SendAsync(HttpMethod.Get, HeadPath(tenantId), null, true, cancellationToken).ConfigureAwait(false);
        if (bytes is null) { return null; }
        try
        {
            using var document = JsonDocument.Parse(bytes);
            var data = document.RootElement.GetProperty("data");
            long version = data.GetProperty("metadata").GetProperty("version").GetInt64();
            if (version <= 0) { throw new InvalidOperationException("Invalid native head version."); }
            return new(version, JsonSerializer.SerializeToUtf8Bytes(data.GetProperty("data")));
        }
        finally { CryptographicOperations.ZeroMemory(bytes); }
    }

    /// <inheritdoc />
    public async Task<bool> CompareExchangeHeadAsync(string tenantId, long version, byte[] head, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(head);
        Key(tenantId);
        if (version <= 0 || head.Length is <= 0 or > MaximumHeadBytes) { throw new ArgumentException("Existing bounded head required."); }
        using var document = JsonDocument.Parse(head);
        byte[] body = JsonSerializer.SerializeToUtf8Bytes(new { options = new { cas = version }, data = document.RootElement });
        try
        {
            byte[]? response = await SendAsync(HttpMethod.Post, HeadPath(tenantId), body, false, cancellationToken, true).ConfigureAwait(false);
            if (response is null) { return false; }
            CryptographicOperations.ZeroMemory(response);
            return true;
        }
        finally { CryptographicOperations.ZeroMemory(body); }
    }

    /// <inheritdoc />
    public async Task<byte[]?> ReadArchiveAsync(string tenantId, string archiveId, CancellationToken cancellationToken)
    {
        byte[]? bytes = await SendAsync(HttpMethod.Get, ArchivePath(tenantId, archiveId), null, true, cancellationToken).ConfigureAwait(false);
        if (bytes is null) { return null; }
        try
        {
            using var document = JsonDocument.Parse(bytes);
            var data = document.RootElement.GetProperty("data");
            if (data.GetProperty("metadata").GetProperty("version").GetInt64() != 1) { throw new InvalidOperationException("Immutable ERC archive version required."); }
            return data.GetProperty("data").GetProperty("bytes").GetBytesFromBase64();
        }
        finally { CryptographicOperations.ZeroMemory(bytes); }
    }
    /// <inheritdoc />
    public async Task<bool> CreateArchiveAsync(string tenantId, string archiveId, byte[] bytes, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(bytes);
        if (bytes.Length is <= 0 or > 12 * 1024 * 1024) { throw new ArgumentException("Bounded immutable archive required."); }
        byte[]? original = await ReadArchiveAsync(tenantId, archiveId, cancellationToken).ConfigureAwait(false);
        if (original is not null) { return original.AsSpan().SequenceEqual(bytes); }
        byte[] body = JsonSerializer.SerializeToUtf8Bytes(new { options = new { cas = 0 }, data = new { bytes = Convert.ToBase64String(bytes) } });
        byte[]? response = await SendAsync(HttpMethod.Post, ArchivePath(tenantId, archiveId), body, false, cancellationToken, true).ConfigureAwait(false);
        if (response is not null) { return true; }
        original = await ReadArchiveAsync(tenantId, archiveId, cancellationToken).ConfigureAwait(false);
        return original is not null && original.AsSpan().SequenceEqual(bytes);
    }
    private string ArchivePath(string tenant, string archiveId)
    {
        Key(tenant);
        if (archiveId is not { Length: 64 } || archiveId.Any(value => !char.IsAsciiHexDigit(value))) { throw new ArgumentException("Exact archive identity required."); }
        return "v1/" + _installation.HeadMount + "/data/archives/" + Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(tenant))) + "/" + archiveId;
    }

    /// <inheritdoc />
    public async Task<ErasureRootNativePolicy> ReadPolicyAsync(string tenantId, CancellationToken cancellationToken)
    {
        byte[] bytes = (await SendAsync(HttpMethod.Get, "v1/" + _installation.TransitMount + "/keys/" + Key(tenantId), null, false, cancellationToken).ConfigureAwait(false))!;
        try
        {
            using var document = JsonDocument.Parse(bytes); var data = document.RootElement.GetProperty("data");
            return new(data.GetProperty("latest_version").GetInt32(), data.GetProperty("min_encryption_version").GetInt32(),
                data.GetProperty("min_decryption_version").GetInt32(), data.GetProperty("min_available_version").GetInt32(),
                data.GetProperty("derived").GetBoolean(), data.GetProperty("exportable").GetBoolean(),
                data.GetProperty("allow_plaintext_backup").GetBoolean(), data.GetProperty("deletion_allowed").GetBoolean());
        }
        finally { CryptographicOperations.ZeroMemory(bytes); }
    }
    /// <inheritdoc />
    public async Task<string> EncryptAsync(string tenantId, int epoch, byte[] root, string context, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(root);
        if (root.Length != 32 || epoch <= 0) { throw new ArgumentException("Exact AES-256 root and epoch required."); }
        using var buffer = new MemoryStream();
        using (var writer = new Utf8JsonWriter(buffer))
        {
            writer.WriteStartObject();
            writer.WriteNumber("key_version", epoch);
            writer.WriteString("context", context);
            writer.WriteBase64String("plaintext", root);
            writer.WriteEndObject();
        }
        byte[] body = buffer.ToArray();
        try
        {
            byte[] response = (await SendAsync(HttpMethod.Post, TransitPath(tenantId, "encrypt"), body, false, cancellationToken).ConfigureAwait(false))!;
            try
            {
                using var document = JsonDocument.Parse(response);
                string ciphertext = document.RootElement.GetProperty("data").GetProperty("ciphertext").GetString()!;
                if (!ciphertext.StartsWith("vault:v" + epoch.ToString(CultureInfo.InvariantCulture) + ":", StringComparison.Ordinal))
                { throw new InvalidOperationException("Native encryption epoch mismatch."); }
                return ciphertext;
            }
            finally { CryptographicOperations.ZeroMemory(response); }
        }
        finally
        {
            CryptographicOperations.ZeroMemory(body);
            CryptographicOperations.ZeroMemory(buffer.GetBuffer());
        }
    }

    /// <inheritdoc />
    public async Task<byte[]> DecryptAsync(string tenantId, ErasureRootCiphertext value, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(value);
        byte[] body = JsonSerializer.SerializeToUtf8Bytes(new { ciphertext = value.Ciphertext, context = value.Context });
        try
        {
            byte[] response = (await SendAsync(HttpMethod.Post, TransitPath(tenantId, "decrypt"), body, false, cancellationToken).ConfigureAwait(false))!;
            try
            {
                using var document = JsonDocument.Parse(response);
                byte[] root = document.RootElement.GetProperty("data").GetProperty("plaintext").GetBytesFromBase64();
                if (root.Length == 32) { return root; }
                CryptographicOperations.ZeroMemory(root);
                throw new InvalidOperationException("Native root length mismatch.");
            }
            finally { CryptographicOperations.ZeroMemory(response); }
        }
        finally { CryptographicOperations.ZeroMemory(body); }
    }

    /// <inheritdoc />
    public Task<int> ReadEpochAsync(string tenantId, CancellationToken cancellationToken)
        => ReadKeyAsync(tenantId, data => data.GetProperty("latest_version").GetInt32(), cancellationToken);

    /// <inheritdoc />
    public async Task RotateAsync(string tenantId, CancellationToken cancellationToken)
    {
        byte[] response = (await SendAsync(HttpMethod.Post, KeyPath(tenantId) + "/rotate", "{}"u8.ToArray(), false, cancellationToken).ConfigureAwait(false))!;
        CryptographicOperations.ZeroMemory(response);
    }

    /// <inheritdoc />
    public async Task<IReadOnlyList<string>> RewrapAsync(string tenantId, int epoch, IReadOnlyList<ErasureRootCiphertext> values, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(values);
        if (epoch <= 0 || values.Count > 1000) { throw new ArgumentException("Bounded native rewrap required."); }
        if (values.Count == 0) { return Array.Empty<string>(); }
        byte[]? body = null;
        byte[]? response = null;
        try
        {
            body = JsonSerializer.SerializeToUtf8Bytes(new { key_version = epoch,
                batch_input = values.Select(value => new { ciphertext = value.Ciphertext, context = value.Context, key_version = epoch }).ToArray() });
            response = (await SendAsync(HttpMethod.Post, TransitPath(tenantId, "rewrap"), body, false, cancellationToken).ConfigureAwait(false))!;
            using var document = JsonDocument.Parse(response);
            var results = document.RootElement.GetProperty("data").GetProperty("batch_results");
            if (results.GetArrayLength() != values.Count) { throw new InvalidOperationException("Incomplete native rewrap."); }
            string prefix = "vault:v" + epoch.ToString(CultureInfo.InvariantCulture) + ":";
            return results.EnumerateArray().Select(result =>
            {
                if (result.TryGetProperty("error", out var error) && !string.IsNullOrEmpty(error.GetString()))
                { throw new InvalidOperationException("Native survivor rewrap refused."); }
                string? value = result.GetProperty("ciphertext").GetString();
                if (value is null || !value.StartsWith(prefix, StringComparison.Ordinal)) { throw new InvalidOperationException("Survivor epoch mismatch."); }
                return value;
            }).ToArray();
        }
        finally
        {
            if (body is not null) { CryptographicOperations.ZeroMemory(body); }
            if (response is not null) { CryptographicOperations.ZeroMemory(response); }
        }
    }

    /// <inheritdoc />
    public async Task TrimAsync(string tenantId, int epoch, CancellationToken cancellationToken)
    {
        if (epoch <= 1) { throw new ArgumentException("Successor epoch required."); }
        // Match the shipped ACL's bounded string values. Native ACL parameter
        // matching rejects numeric JSON even though transit accepts that type.
        string version = epoch.ToString(CultureInfo.InvariantCulture);
        byte[] config = JsonSerializer.SerializeToUtf8Bytes(new { min_decryption_version = version, min_encryption_version = version });
        byte[]? configured = null;
        byte[]? trim = null;
        byte[]? trimmed = null;
        try
        {
            configured = await SendAsync(HttpMethod.Post, KeyPath(tenantId) + "/config", config, false, cancellationToken).ConfigureAwait(false);
            ObserveResponse("trim:config", configured);
            trim = JsonSerializer.SerializeToUtf8Bytes(new { min_available_version = epoch });
            trimmed = await SendAsync(HttpMethod.Post, KeyPath(tenantId) + "/trim", trim, false, cancellationToken).ConfigureAwait(false);
            ObserveResponse("trim:trim", trimmed);
        }
        finally
        {
            CryptographicOperations.ZeroMemory(config);
            if (configured is not null) { CryptographicOperations.ZeroMemory(configured); }
            if (trim is not null) { CryptographicOperations.ZeroMemory(trim); }
            if (trimmed is not null) { CryptographicOperations.ZeroMemory(trimmed); }
        }
    }

    /// <inheritdoc />
    public Task<bool> VerifyTrimAsync(string tenantId, int epoch, CancellationToken cancellationToken)
        => ReadKeyAsync(tenantId, data => data.GetProperty("min_available_version").GetInt32() == epoch
            && data.GetProperty("min_decryption_version").GetInt32() == epoch
            && data.GetProperty("min_encryption_version").GetInt32() == epoch
            && data.GetProperty("latest_version").GetInt32() >= epoch
            && data.GetProperty("keys").EnumerateObject().All(entry => int.TryParse(entry.Name, NumberStyles.None, CultureInfo.InvariantCulture, out int version) && version >= epoch),
            cancellationToken);

    /// <summary>Projects verified key metadata while the parsed document still borrows the native response, so no copy outlives the read and every buffer is zeroed.</summary>
    private async Task<T> ReadKeyAsync<T>(string tenantId, Func<JsonElement, T> project, CancellationToken token)
    {
        byte[]? health = null;
        byte[]? response = null;
        try
        {
            health = await SendAsync(HttpMethod.Get, "v1/sys/health", null, false, token).ConfigureAwait(false);
            ObserveResponse("read-key:health", health);
            using (var status = JsonDocument.Parse(health!))
            {
                if (status.RootElement.GetProperty("version").GetString() != "2.6.2"
                    || !status.RootElement.GetProperty("initialized").GetBoolean() || status.RootElement.GetProperty("sealed").GetBoolean())
                { throw new InvalidOperationException("Exact unsealed OpenBao 2.6.2 ERC required."); }
            }
            response = await SendAsync(HttpMethod.Get, KeyPath(tenantId), null, false, token).ConfigureAwait(false);
            ObserveResponse("read-key:metadata", response);
            using var document = JsonDocument.Parse(response!);
            var data = document.RootElement.GetProperty("data");
            if (data.GetProperty("type").GetString() != "aes256-gcm96" || !data.GetProperty("derived").GetBoolean()
                || data.GetProperty("exportable").GetBoolean() || data.GetProperty("allow_plaintext_backup").GetBoolean()
                || data.GetProperty("deletion_allowed").GetBoolean())
            { throw new InvalidOperationException("Native key does not match the dedicated ERC enrollment."); }
            return project(data);
        }
        finally
        {
            if (health is not null) { CryptographicOperations.ZeroMemory(health); }
            if (response is not null) { CryptographicOperations.ZeroMemory(response); }
        }
    }

    private string Key(string tenant)
        => _installation.NativeKeys.TryGetValue(tenant, out var key) ? key : throw new ArgumentException("Unenrolled tenant.");
    private string HeadPath(string tenant) => "v1/" + _installation.HeadMount + "/data/tenants/" + Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(tenant)));
    private string KeyPath(string tenant) => "v1/" + _installation.TransitMount + "/keys/" + Key(tenant);
    private string TransitPath(string tenant, string operation) => "v1/" + _installation.TransitMount + "/" + operation + "/" + Key(tenant);
    private static void Segment(string value)
    {
        if (!Regex.IsMatch(value, "^[a-zA-Z0-9_-]{1,128}$", RegexOptions.CultureInvariant))
        { throw new ArgumentException("Exact native mount/key segment required."); }
    }

    private async Task<byte[]?> SendAsync(HttpMethod method, string path, byte[]? body, bool allowMissing, CancellationToken token, bool allowCasConflict = false)
    {
        using var deadline = CancellationTokenSource.CreateLinkedTokenSource(token);
        deadline.CancelAfter(_http.Timeout);
        token = deadline.Token;
        string? credential = Environment.GetEnvironmentVariable(_credentialEnvironmentVariable);
        if (string.IsNullOrWhiteSpace(credential)) { throw new InvalidOperationException("DependencyNotAvailable: ERC credential reference."); }
        using var request = new HttpRequestMessage(method, path);
        request.Headers.Add("X-Vault-Token", credential);
        request.Headers.Add("X-Vault-Request", "true");
        if (body is not null)
        {
            request.Content = new ByteArrayContent(body);
            request.Content.Headers.ContentType = new MediaTypeHeaderValue("application/json");
        }
        using var response = await _http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, token).ConfigureAwait(false);
        if (allowMissing && response.StatusCode == HttpStatusCode.NotFound) { return null; }
        if (response.Content.Headers.ContentLength > MaximumResponseBytes) { throw new InvalidOperationException("Oversized native ERC response."); }
        byte[] rented = ArrayPool<byte>.Shared.Rent(8192);
        using var output = new MemoryStream();
        try
        {
            using var stream = await response.Content.ReadAsStreamAsync(token).ConfigureAwait(false);
            int count;
            while ((count = await stream.ReadAsync(rented.AsMemory(0, 8192), token).ConfigureAwait(false)) > 0)
            {
                if (output.Length + count > MaximumResponseBytes) { throw new InvalidOperationException("Oversized native ERC response."); }
                output.Write(rented, 0, count);
            }
            if (allowCasConflict && response.StatusCode == HttpStatusCode.BadRequest)
            {
                using var error = JsonDocument.Parse(output.GetBuffer().AsMemory(0, checked((int)output.Length)));
                if (error.RootElement.TryGetProperty("errors", out var errors)
                    && errors.EnumerateArray().Any(value => value.GetString() == "check-and-set parameter did not match the current version"))
                { return null; }
            }
            if (!response.IsSuccessStatusCode) { throw new InvalidOperationException("Native ERC request refused or unavailable."); }
            return output.ToArray();
        }
        finally
        {
            CryptographicOperations.ZeroMemory(rented);
            ArrayPool<byte>.Shared.Return(rented);
            CryptographicOperations.ZeroMemory(output.GetBuffer());
        }
    }
}
