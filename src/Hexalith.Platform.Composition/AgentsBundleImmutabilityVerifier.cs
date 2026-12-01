#if AGENTS_BUNDLE_VERIFIER_UIHOST_INTERNAL
namespace Hexalith.Platform.Agents.UiHost.BundleVerification;
#else
namespace Hexalith.Platform.Composition;
#endif

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;

/// <summary>
/// Digest-pinned immutable .NET bundle verifier for composed Agents hosts.
/// Preserves Production <c>SelfContainedStaticElfV1</c> in <c>AcceptedLaunchArtifactLease</c> untouched
/// while verifying exact published .NET host file inventories, SHA-256 digests, and rejecting extra or tampered files.
/// </summary>
public static partial class AgentsBundleImmutabilityVerifier
{
    /// <summary>Protocol identifier for digest-pinned .NET host bundle manifests.</summary>
    public const string Protocol = "AgentsDotNetBundleSha256V1";

    private const int MaxFiles = 10_000;
    private const int MaxDepth = 64;
    private const long MaxFileBytes = 512L * 1024 * 1024;
    private const int MaxManifestBytes = 2 * 1024 * 1024;

    /// <summary>Creates a deterministic SHA-256 manifest from a published .NET host bundle directory.</summary>
    public static AgentsBundleManifest CreateManifest(
        string bundleRoot,
        string entryPointRelativePath,
        string bundleName,
        CancellationToken cancellationToken = default)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(bundleRoot);
        ArgumentException.ThrowIfNullOrWhiteSpace(entryPointRelativePath);
        ArgumentException.ThrowIfNullOrWhiteSpace(bundleName);

        string fullRoot = ValidateBundleDirectory(bundleRoot);
        string normalizedEntry = NormalizeRelativePath(entryPointRelativePath);

        Dictionary<string, AgentsBundleFileDigest> files = new(StringComparer.Ordinal);
        WalkDirectory(fullRoot, fullRoot, 0, files, cancellationToken);
        if (files.Count == 0)
        {
            throw new InvalidDataException("Published .NET host bundle directory is empty.");
        }

        if (!files.ContainsKey(normalizedEntry))
        {
            throw new FileNotFoundException("Published .NET host bundle entry point is missing.", Path.Combine(fullRoot, normalizedEntry));
        }

        AgentsBundleFileDigest[] sorted = files.Values
            .OrderBy(static item => item.RelativePath, StringComparer.Ordinal)
            .ToArray();
        string manifestSha256 = ComputeManifestDigest(bundleName.Trim(), normalizedEntry, sorted);
        return new AgentsBundleManifest(Protocol, bundleName.Trim(), normalizedEntry, sorted, manifestSha256);
    }

    /// <summary>Serializes a manifest to canonical deterministic UTF-8 JSON.</summary>
    public static string SerializeManifest(AgentsBundleManifest manifest)
    {
        ArgumentNullException.ThrowIfNull(manifest);
        using MemoryStream buffer = new();
        using (Utf8JsonWriter writer = new(buffer, new JsonWriterOptions { Indented = false }))
        {
            writer.WriteStartObject();
            writer.WriteString("bundleName", manifest.BundleName);
            writer.WriteString("entryPoint", manifest.EntryPoint);
            writer.WritePropertyName("files");
            writer.WriteStartArray();
            foreach (AgentsBundleFileDigest file in manifest.Files.OrderBy(static item => item.RelativePath, StringComparer.Ordinal))
            {
                writer.WriteStartObject();
                writer.WriteNumber("bytes", file.Bytes);
                writer.WriteString("path", file.RelativePath);
                writer.WriteString("sha256", file.Sha256);
                writer.WriteEndObject();
            }

            writer.WriteEndArray();
            writer.WriteString("manifestSha256", manifest.ManifestSha256);
            writer.WriteString("protocol", manifest.Protocol);
            writer.WriteEndObject();
        }

        return Encoding.UTF8.GetString(buffer.ToArray());
    }

    /// <summary>Reads a bundle manifest file with symlink rejection and strict size bounds (&lt;= 2 MiB).</summary>
    public static string ReadManifestFile(string manifestPath)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(manifestPath);
        string fullPath = Path.GetFullPath(manifestPath);
        if (!File.Exists(fullPath))
        {
            throw new FileNotFoundException("Agents bundle manifest file does not exist.", fullPath);
        }

        FileAttributes attributes = File.GetAttributes(fullPath);
        if ((attributes & (FileAttributes.ReparsePoint | FileAttributes.Directory)) != 0)
        {
            throw new InvalidDataException("Agents bundle manifest path must be a regular non-symlink file.");
        }

        using FileStream stream = new(fullPath, FileMode.Open, FileAccess.Read, FileShare.Read);
        using MemoryStream buffer = new();
        byte[] chunk = new byte[16384];
        int total = 0;
        int read;
        while ((read = stream.Read(chunk, 0, chunk.Length)) > 0)
        {
            total += read;
            if (total > MaxManifestBytes)
            {
                throw new InvalidDataException("Agents bundle manifest exceeds the maximum allowed size.");
            }

            buffer.Write(chunk, 0, read);
        }

        if (total == 0)
        {
            throw new InvalidDataException("Agents bundle manifest file is empty.");
        }

        UTF8Encoding utf8 = new(encoderShouldEmitUTF8Identifier: false, throwOnInvalidBytes: true);
        return utf8.GetString(buffer.GetBuffer(), 0, (int)buffer.Length);
    }

    /// <summary>Parses a bundle manifest strictly, rejecting duplicate keys, unknown properties, or invalid digests.</summary>
    public static AgentsBundleManifest ParseManifest(string manifestJson)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(manifestJson);
        if (Encoding.UTF8.GetByteCount(manifestJson) > MaxManifestBytes)
        {
            throw new InvalidDataException("Agents bundle manifest exceeds the maximum allowed size.");
        }

        using JsonDocument document = ParseStrictJson(manifestJson);
        JsonElement root = document.RootElement;
        if (root.ValueKind != JsonValueKind.Object)
        {
            throw new InvalidDataException("Agents bundle manifest must be a JSON object.");
        }

        string[] expectedRoot = ["bundleName", "entryPoint", "files", "manifestSha256", "protocol"];
        if (!root.EnumerateObject().Select(static p => p.Name).Order(StringComparer.Ordinal).SequenceEqual(expectedRoot))
        {
            throw new InvalidDataException("Agents bundle manifest has missing or unknown root properties.");
        }

        string protocol = RequireString(root, "protocol");
        if (!string.Equals(protocol, Protocol, StringComparison.Ordinal))
        {
            throw new InvalidDataException("Agents bundle manifest protocol is unsupported.");
        }

        string bundleName = RequireString(root, "bundleName");
        ValidateBundleName(bundleName);

        string entryPoint = NormalizeRelativePath(RequireString(root, "entryPoint"));
        string manifestSha256 = RequireString(root, "manifestSha256");
        if (!Sha256Pattern().IsMatch(manifestSha256))
        {
            throw new InvalidDataException("Agents bundle manifest digest is invalid.");
        }

        JsonElement filesElement = root.GetProperty("files");
        if (filesElement.ValueKind != JsonValueKind.Array)
        {
            throw new InvalidDataException("Agents bundle manifest files must be an array.");
        }

        List<AgentsBundleFileDigest> files = [];
        HashSet<string> seen = new(StringComparer.Ordinal);
        string[] expectedFile = ["bytes", "path", "sha256"];
        foreach (JsonElement item in filesElement.EnumerateArray())
        {
            if (files.Count >= MaxFiles)
            {
                throw new InvalidDataException("Agents bundle manifest exceeds the maximum file inventory.");
            }

            if (item.ValueKind != JsonValueKind.Object
                || !item.EnumerateObject().Select(static p => p.Name).Order(StringComparer.Ordinal).SequenceEqual(expectedFile))
            {
                throw new InvalidDataException("Agents bundle manifest contains an invalid file entry.");
            }

            string path = NormalizeRelativePath(RequireString(item, "path"));
            if (!seen.Add(path))
            {
                throw new InvalidDataException("Agents bundle manifest contains duplicate file entries.");
            }

            JsonElement bytesElement = item.GetProperty("bytes");
            if (bytesElement.ValueKind != JsonValueKind.Number
                || !bytesElement.TryGetInt64(out long bytes)
                || bytes is < 0 or > MaxFileBytes)
            {
                throw new InvalidDataException("Agents bundle manifest contains an out-of-range file size.");
            }

            string sha256 = RequireString(item, "sha256");
            if (!Sha256Pattern().IsMatch(sha256))
            {
                throw new InvalidDataException("Agents bundle manifest contains an invalid file SHA-256 digest.");
            }

            files.Add(new AgentsBundleFileDigest(path, bytes, sha256));
        }

        if (files.Count == 0 || !seen.Contains(entryPoint))
        {
            throw new InvalidDataException("Agents bundle manifest must include its entry point.");
        }

        AgentsBundleFileDigest[] sorted = files.OrderBy(static item => item.RelativePath, StringComparer.Ordinal).ToArray();
        string recomputed = ComputeManifestDigest(bundleName, entryPoint, sorted);
        if (!string.Equals(recomputed, manifestSha256, StringComparison.Ordinal))
        {
            throw new InvalidDataException("Agents bundle manifest overall SHA-256 digest mismatch.");
        }

        return new AgentsBundleManifest(protocol, bundleName, entryPoint, sorted, manifestSha256);
    }

    /// <summary>Verifies a published .NET host bundle directory against a JSON manifest, failing closed on any mismatch.</summary>
    public static AgentsBundleVerificationResult Verify(
        string bundleRoot,
        string manifestJson,
        CancellationToken cancellationToken = default)
        => Verify(bundleRoot, ParseManifest(manifestJson), cancellationToken);

    /// <summary>Verifies a published .NET host bundle directory against a manifest, failing closed on extra, missing, or tampered files.</summary>
    public static AgentsBundleVerificationResult Verify(
        string bundleRoot,
        AgentsBundleManifest manifest,
        CancellationToken cancellationToken = default)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(bundleRoot);
        ArgumentNullException.ThrowIfNull(manifest);

        if (!string.Equals(manifest.Protocol, Protocol, StringComparison.Ordinal))
        {
            throw new InvalidDataException("Agents bundle verification requires protocol " + Protocol + ".");
        }

        ValidateBundleName(manifest.BundleName);
        if (manifest.Files is null)
        {
            throw new InvalidDataException("Agents bundle manifest files list is required.");
        }

        if (manifest.ManifestSha256 is null || !Sha256Pattern().IsMatch(manifest.ManifestSha256))
        {
            throw new InvalidDataException("Agents bundle manifest digest is invalid.");
        }

        string fullRoot = ValidateBundleDirectory(bundleRoot);
        string normalizedEntry = NormalizeRelativePath(manifest.EntryPoint);
        Dictionary<string, AgentsBundleFileDigest> expected = new(StringComparer.Ordinal);
        foreach (AgentsBundleFileDigest item in manifest.Files)
        {
            if (expected.Count >= MaxFiles)
            {
                throw new InvalidDataException("Agents bundle manifest exceeds the maximum file inventory.");
            }

            if (item is null || item.Sha256 is null)
            {
                throw new InvalidDataException("Agents bundle manifest contains an invalid file entry.");
            }

            string normalized = NormalizeRelativePath(item.RelativePath);
            if (!Sha256Pattern().IsMatch(item.Sha256) || item.Bytes is < 0 or > MaxFileBytes || !expected.TryAdd(normalized, item with { RelativePath = normalized }))
            {
                throw new InvalidDataException("Agents bundle manifest contains an invalid or duplicate entry.");
            }
        }

        if (expected.Count == 0 || !expected.ContainsKey(normalizedEntry))
        {
            throw new InvalidDataException("Agents bundle manifest must include its entry point.");
        }

        string expectedManifestDigest = ComputeManifestDigest(
            manifest.BundleName,
            normalizedEntry,
            expected.Values.OrderBy(static item => item.RelativePath, StringComparer.Ordinal).ToArray());
        if (!string.Equals(expectedManifestDigest, manifest.ManifestSha256, StringComparison.Ordinal))
        {
            throw new InvalidDataException("Agents bundle manifest digest does not match its file inventory.");
        }

        Dictionary<string, AgentsBundleFileDigest> observed = new(StringComparer.Ordinal);
        WalkDirectory(fullRoot, fullRoot, 0, observed, cancellationToken);

        foreach (KeyValuePair<string, AgentsBundleFileDigest> actual in observed)
        {
            if (!expected.TryGetValue(actual.Key, out AgentsBundleFileDigest? pinned))
            {
                throw new InvalidDataException($"Agents bundle contains an unlisted file: '{actual.Key}'.");
            }

            if (actual.Value.Bytes != pinned.Bytes
                || !string.Equals(actual.Value.Sha256, pinned.Sha256, StringComparison.Ordinal))
            {
                throw new InvalidDataException($"Agents bundle file digest mismatch for '{actual.Key}'.");
            }
        }

        if (observed.Count != expected.Count)
        {
            string missing = expected.Keys.First(path => !observed.ContainsKey(path));
            throw new InvalidDataException($"Agents bundle is missing pinned file: '{missing}'.");
        }

        return new AgentsBundleVerificationResult(
            true,
            manifest.BundleName,
            Path.Combine(fullRoot, normalizedEntry),
            observed.Count,
            manifest.ManifestSha256);
    }

    private static string ValidateBundleDirectory(string bundleRoot)
    {
        string fullRoot = Path.GetFullPath(bundleRoot);
        if (!Directory.Exists(fullRoot))
        {
            throw new DirectoryNotFoundException($"Agents bundle directory does not exist: '{fullRoot}'.");
        }

        FileAttributes attributes = File.GetAttributes(fullRoot);
        if ((attributes & FileAttributes.ReparsePoint) != 0)
        {
            throw new InvalidDataException("Agents bundle root must not be a symbolic link.");
        }

        return fullRoot;
    }

    private static void WalkDirectory(
        string bundleRoot,
        string currentDirectory,
        int depth,
        Dictionary<string, AgentsBundleFileDigest> results,
        CancellationToken cancellationToken)
    {
        if (depth > MaxDepth)
        {
            throw new InvalidDataException("Agents bundle directory depth exceeds the maximum allowed bound.");
        }

        cancellationToken.ThrowIfCancellationRequested();
        foreach (string entry in Directory.EnumerateFileSystemEntries(currentDirectory).Order(StringComparer.Ordinal))
        {
            cancellationToken.ThrowIfCancellationRequested();
            FileAttributes attributes = File.GetAttributes(entry);
            if ((attributes & FileAttributes.ReparsePoint) != 0)
            {
                throw new InvalidDataException("Agents bundle must not contain symbolic links.");
            }

            if ((attributes & FileAttributes.Directory) != 0)
            {
                WalkDirectory(bundleRoot, entry, depth + 1, results, cancellationToken);
                continue;
            }

            if (results.Count >= MaxFiles)
            {
                throw new InvalidDataException("Agents bundle file count exceeds the maximum allowed bound.");
            }

            string relative = NormalizeRelativePath(Path.GetRelativePath(bundleRoot, entry));
            using FileStream stream = new(entry, FileMode.Open, FileAccess.Read, FileShare.Read);
            using IncrementalHash hash = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
            byte[] buffer = new byte[65536];
            long totalBytes = 0;
            int read;
            while ((read = stream.Read(buffer)) > 0)
            {
                cancellationToken.ThrowIfCancellationRequested();
                totalBytes += read;
                if (totalBytes > MaxFileBytes)
                {
                    throw new InvalidDataException($"Agents bundle file exceeds the maximum allowed size: '{relative}'.");
                }

                hash.AppendData(buffer, 0, read);
            }

            string digest = Convert.ToHexStringLower(hash.GetHashAndReset());
            results.Add(relative, new AgentsBundleFileDigest(relative, totalBytes, digest));
        }
    }

    private static string RequireString(JsonElement parent, string propertyName)
    {
        JsonElement value = parent.GetProperty(propertyName);
        if (value.ValueKind != JsonValueKind.String)
        {
            throw new InvalidDataException($"Agents bundle manifest property '{propertyName}' must be a string.");
        }

        return value.GetString() ?? string.Empty;
    }

    private static void ValidateBundleName(string? bundleName)
    {
        if (string.IsNullOrWhiteSpace(bundleName)
            || bundleName != bundleName.Trim()
            || bundleName.Length > 256
            || bundleName.Contains('\0', StringComparison.Ordinal))
        {
            throw new InvalidDataException("Agents bundle manifest bundleName is invalid.");
        }
    }

    private static string NormalizeRelativePath(string path)
    {
        if (string.IsNullOrWhiteSpace(path) || path.Length > 512 || path.Contains('\0', StringComparison.Ordinal))
        {
            throw new InvalidDataException("Agents bundle file path is empty or invalid.");
        }

        string normalized = path.Replace('\\', '/');
        if (Path.IsPathFullyQualified(normalized) || normalized.StartsWith('/'))
        {
            throw new InvalidDataException("Agents bundle file paths must be relative.");
        }

        string[] segments = normalized.Split('/');
        if (segments.Any(static segment => segment is "" or "." or ".."))
        {
            throw new InvalidDataException("Agents bundle file paths must not contain traversal segments.");
        }

        return normalized;
    }

    private static string ComputeManifestDigest(string bundleName, string entryPoint, IReadOnlyList<AgentsBundleFileDigest> sortedFiles)
    {
        using IncrementalHash hash = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
        void Append(string value)
        {
            hash.AppendData(Encoding.UTF8.GetBytes(value));
            hash.AppendData([0]);
        }

        Append(Protocol);
        Append(bundleName);
        Append(entryPoint);
        foreach (AgentsBundleFileDigest file in sortedFiles)
        {
            Append(file.RelativePath);
            Append(file.Bytes.ToString(System.Globalization.CultureInfo.InvariantCulture));
            Append(file.Sha256);
        }

        return Convert.ToHexStringLower(hash.GetHashAndReset());
    }

    private static JsonDocument ParseStrictJson(string text)
    {
        JsonDocument document = JsonDocument.Parse(text, new JsonDocumentOptions
        {
            AllowTrailingCommas = false,
            CommentHandling = JsonCommentHandling.Disallow,
            MaxDepth = 16,
        });
        try
        {
            ValidateUniquePropertyNames(document.RootElement);
            return document;
        }
        catch
        {
            document.Dispose();
            throw;
        }
    }

    private static void ValidateUniquePropertyNames(JsonElement element)
    {
        if (element.ValueKind == JsonValueKind.Object)
        {
            HashSet<string> seen = new(StringComparer.Ordinal);
            foreach (JsonProperty property in element.EnumerateObject())
            {
                if (!seen.Add(property.Name))
                {
                    throw new InvalidDataException("Repeated JSON property in Agents bundle manifest: " + property.Name);
                }

                ValidateUniquePropertyNames(property.Value);
            }
        }
        else if (element.ValueKind == JsonValueKind.Array)
        {
            foreach (JsonElement item in element.EnumerateArray())
            {
                ValidateUniquePropertyNames(item);
            }
        }
    }

    [GeneratedRegex("^[0-9a-f]{64}$", RegexOptions.CultureInvariant)]
    private static partial Regex Sha256Pattern();
}

/// <summary>Pinned file entry inside a verified .NET host bundle manifest.</summary>
public sealed record AgentsBundleFileDigest(string RelativePath, long Bytes, string Sha256);

/// <summary>Digest-pinned manifest for a published .NET Agents host bundle.</summary>
public sealed record AgentsBundleManifest(
    string Protocol,
    string BundleName,
    string EntryPoint,
    IReadOnlyList<AgentsBundleFileDigest> Files,
    string ManifestSha256);

/// <summary>Outcome of verifying a published .NET host bundle directory against its manifest.</summary>
public sealed record AgentsBundleVerificationResult(
    bool Verified,
    string BundleName,
    string EntryPointFullPath,
    int FileCount,
    string ManifestSha256);
