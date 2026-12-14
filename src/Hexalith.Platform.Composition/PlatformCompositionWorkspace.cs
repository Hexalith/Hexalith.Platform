namespace Hexalith.Platform.Composition;

using System.Collections.Concurrent;
using System.Text.RegularExpressions;
using Hexalith.Builds.Tooling.Runtime;
using Microsoft.Extensions.Hosting;

/// <summary>Removes only the file entry's temporary workspace after the host and sidecars dispose.</summary>
internal sealed partial class PlatformCompositionWorkspace(string path) : IHostedService, IDisposable
{
    /// <summary>The marker whose presence retains only sanitized failure diagnostics for inspection.</summary>
    internal const string FailureMarker = "composition-failure.txt";

    /// <summary>The maximum retained diagnostic length before truncation.</summary>
    internal const int MaxFailureMessageLength = 4096;

    private const int FailedWorkspacePruneThreshold = 256;

    private static readonly ConcurrentDictionary<string, byte> FailedWorkspaces = new(
        OperatingSystem.IsWindows() || OperatingSystem.IsMacOS()
            ? StringComparer.OrdinalIgnoreCase
            : StringComparer.Ordinal);

    internal string Path => path;
    public Task StartAsync(CancellationToken cancellationToken) => Task.CompletedTask;
    public Task StopAsync(CancellationToken cancellationToken) => Task.CompletedTask;

    public void Dispose()
    {
        string? normalized = TryNormalizeWorkspacePath(path);
        string markerPath = System.IO.Path.Combine(path, FailureMarker);
        bool hasMarker = IsRegularFile(markerPath);
        if (hasMarker || (normalized is not null && FailedWorkspaces.ContainsKey(normalized)))
        {
            // Retain only the sanitized failure diagnostic; purge all generated credentials and run artifacts.
            if (hasMarker)
                SanitizeExistingMarker(markerPath);
            PurgeNonDiagnosticEntries(normalized ?? path);
            if (normalized is not null && !Directory.Exists(normalized))
                FailedWorkspaces.TryRemove(normalized, out _);
            return;
        }

        CompositionWorkspace.TryDeleteAsync(path, CancellationToken.None).GetAwaiter().GetResult();
    }

    /// <summary>Retains only sanitized failure diagnostics and purges generated credentials without replacing the failure that caused it.</summary>
    internal static void MarkFailed(string workspace, string? message, IEnumerable<string>? secrets = null)
    {
        string? normalized = TryNormalizeWorkspacePath(workspace);
        if (normalized is null || !Directory.Exists(normalized))
            return;
        if (IsSymbolicLinkDirectory(normalized))
            return;

        if (FailedWorkspaces.Count >= FailedWorkspacePruneThreshold)
            PruneMissingFailedWorkspaces();
        FailedWorkspaces[normalized] = 0;

        string markerPath = System.IO.Path.Combine(normalized, FailureMarker);
        try
        {
            string sanitized = SanitizeFailureMessage(message, secrets);
            if (new FileInfo(markerPath).LinkTarget is not null)
                File.Delete(markerPath);
            File.WriteAllText(markerPath, sanitized);
            if (!OperatingSystem.IsWindows())
                File.SetUnixFileMode(markerPath, UnixFileMode.UserRead | UnixFileMode.UserWrite);
        }
        catch (Exception failure) when (failure is IOException or UnauthorizedAccessException) { }
        finally
        {
            PurgeNonDiagnosticEntries(normalized);
        }
    }

    /// <summary>Sanitizes a composition failure diagnostic so no credential or secret material is persisted.</summary>
    internal static string SanitizeFailureMessage(string? message, IEnumerable<string>? secrets = null)
    {
        if (string.IsNullOrWhiteSpace(message))
            return "Composition failed.";

        string text = message;
        if (secrets is not null)
        {
            foreach (string secret in secrets
                .Where(static value => !string.IsNullOrEmpty(value))
                .Distinct(StringComparer.Ordinal)
                .OrderByDescending(static value => value.Length))
            {
                text = text.Replace(secret, "[redacted]", StringComparison.Ordinal);
            }
        }

        text = PemBlock().Replace(text, "[redacted pem]");
        text = PemFooter().Replace(text, "[redacted pem]");
        text = UrlUserInfo().Replace(text, "$1[redacted]@");
        text = QueryCredential().Replace(text, "$1[redacted]");
        text = CliFlagCredential().Replace(text, "$1[redacted]");
        text = KeyValueCredential().Replace(text, "$1[redacted]");
        text = SqlPassword().Replace(text, "$1[redacted]");
        text = AuthSchemeCredential().Replace(text, "$1 [redacted]");
        text = JwtToken().Replace(text, "[redacted jwt]");
        text = PaddedBase64Credential().Replace(text, "[redacted opaque value]");
        text = OpaqueCredential().Replace(text, "[redacted opaque value]");
        text = text.Replace('\r', ' ').Replace('\n', ' ');
        if (string.IsNullOrWhiteSpace(text))
            return "Composition failed.";

        return text.Length <= MaxFailureMessageLength ? text : text[..MaxFailureMessageLength] + "[truncated message]";
    }

    /// <summary>Extracts non-trivial values for sensitive configuration keys so they are scrubbed verbatim.</summary>
    internal static string[] ExtractSensitiveValues(IEnumerable<KeyValuePair<string, string>> entries) =>
        entries
            .Where(static pair => IsSensitiveSettingName(pair.Key) && pair.Value.Length >= 8)
            .Select(static pair => pair.Value)
            .Distinct(StringComparer.Ordinal)
            .ToArray();

    /// <summary>Identifies configuration or environment keys that carry credentials or key material.</summary>
    internal static bool IsSensitiveSettingName(string key)
    {
        if (string.IsNullOrWhiteSpace(key)) return false;
        if (key.EndsWith("Endpoint", StringComparison.OrdinalIgnoreCase)
            || key.EndsWith("Path", StringComparison.OrdinalIgnoreCase)
            || key.EndsWith("Directory", StringComparison.OrdinalIgnoreCase)
            || key.EndsWith("Enabled", StringComparison.OrdinalIgnoreCase)
            || key.EndsWith("Header", StringComparison.OrdinalIgnoreCase)
            || key.EndsWith("Name", StringComparison.OrdinalIgnoreCase))
            return false;

        return key.Contains("TOKEN", StringComparison.OrdinalIgnoreCase)
            || key.Contains("SECRET", StringComparison.OrdinalIgnoreCase)
            || key.Contains("PASSWORD", StringComparison.OrdinalIgnoreCase)
            || key.Contains("PASSWD", StringComparison.OrdinalIgnoreCase)
            || key.Contains("SIGNINGKEY", StringComparison.OrdinalIgnoreCase)
            || key.Contains("PRIVATEKEY", StringComparison.OrdinalIgnoreCase)
            || key.Contains("CREDENTIAL", StringComparison.OrdinalIgnoreCase);
    }

    /// <summary>Deletes a run-owned sibling directory (such as external mTLS credentials) without touching a protected workspace.</summary>
    internal static void TryDeleteOwnedDirectory(string? directory, string? protectedWorkspace = null)
    {
        if (string.IsNullOrWhiteSpace(directory) || !Directory.Exists(directory))
            return;

        string fullDirectory = System.IO.Path.GetFullPath(directory);
        if (!string.IsNullOrWhiteSpace(protectedWorkspace))
        {
            StringComparison comparison = OperatingSystem.IsWindows() || OperatingSystem.IsMacOS()
                ? StringComparison.OrdinalIgnoreCase
                : StringComparison.Ordinal;
            string fullProtected = System.IO.Path.GetFullPath(protectedWorkspace);
            string relative = System.IO.Path.GetRelativePath(fullDirectory, fullProtected);
            if (string.Equals(fullDirectory, fullProtected, comparison)
                || (!relative.StartsWith(".." + System.IO.Path.DirectorySeparatorChar, comparison)
                    && !string.Equals(relative, "..", comparison)))
                return;
        }

        TryDeleteEntry(fullDirectory);
    }

    private static string? TryNormalizeWorkspacePath(string? workspace)
    {
        if (string.IsNullOrWhiteSpace(workspace))
            return null;
        try
        {
            string full = System.IO.Path.GetFullPath(workspace);
            while (System.IO.Path.EndsInDirectorySeparator(full))
            {
                string trimmed = System.IO.Path.TrimEndingDirectorySeparator(full);
                if (trimmed.Length == full.Length)
                    break;
                full = trimmed;
            }

            return full;
        }
        catch (Exception failure) when (failure is ArgumentException or NotSupportedException or PathTooLongException)
        {
            return null;
        }
    }

    private static bool IsSymbolicLinkDirectory(string directory)
    {
        try
        {
            return new DirectoryInfo(directory).LinkTarget is not null;
        }
        catch (Exception failure) when (failure is IOException or UnauthorizedAccessException)
        {
            return true;
        }
    }

    private static void PruneMissingFailedWorkspaces()
    {
        foreach (string tracked in FailedWorkspaces.Keys)
        {
            if (!Directory.Exists(tracked))
                FailedWorkspaces.TryRemove(tracked, out _);
        }
    }

    private static bool IsRegularFile(string filePath)
    {
        try
        {
            if (!File.Exists(filePath)) return false;
            FileAttributes attributes = File.GetAttributes(filePath);
            return (attributes & (FileAttributes.Directory | FileAttributes.ReparsePoint)) == 0;
        }
        catch (Exception failure) when (failure is IOException or UnauthorizedAccessException)
        {
            return false;
        }
    }

    private static void SanitizeExistingMarker(string markerPath)
    {
        try
        {
            string existing = File.ReadAllText(markerPath);
            string sanitized = SanitizeFailureMessage(existing);
            if (!string.Equals(existing, sanitized, StringComparison.Ordinal))
                File.WriteAllText(markerPath, sanitized);
            if (!OperatingSystem.IsWindows())
                File.SetUnixFileMode(markerPath, UnixFileMode.UserRead | UnixFileMode.UserWrite);
        }
        catch (Exception failure) when (failure is IOException or UnauthorizedAccessException) { }
    }

    private static void PurgeNonDiagnosticEntries(string workspace)
    {
        if (!Directory.Exists(workspace))
            return;
        if (IsSymbolicLinkDirectory(workspace))
            return;

        StringComparison nameComparison = OperatingSystem.IsWindows()
            ? StringComparison.OrdinalIgnoreCase
            : StringComparison.Ordinal;
        string[] entries;
        try { entries = Directory.GetFileSystemEntries(workspace); }
        catch (Exception failure) when (failure is IOException or UnauthorizedAccessException) { return; }

        foreach (string entry in entries)
        {
            if (string.Equals(System.IO.Path.GetFileName(entry), FailureMarker, nameComparison) && IsRegularFile(entry))
                continue;
            TryDeleteEntry(entry);
        }
    }

    private static void TryDeleteEntry(string entry)
    {
        try
        {
            FileAttributes attributes = File.GetAttributes(entry);
            if ((attributes & FileAttributes.ReparsePoint) != 0)
            {
                if ((attributes & FileAttributes.Directory) != 0) Directory.Delete(entry, recursive: false);
                else File.Delete(entry);
                return;
            }

            if ((attributes & FileAttributes.Directory) != 0)
            {
                string[] children;
                try { children = Directory.GetFileSystemEntries(entry); }
                catch (Exception failure) when (failure is IOException or UnauthorizedAccessException) { return; }

                foreach (string child in children)
                    TryDeleteEntry(child);

                if ((attributes & FileAttributes.ReadOnly) != 0)
                    File.SetAttributes(entry, attributes & ~FileAttributes.ReadOnly);
                Directory.Delete(entry, recursive: false);
                return;
            }

            if ((attributes & FileAttributes.ReadOnly) != 0)
                File.SetAttributes(entry, attributes & ~FileAttributes.ReadOnly);
            File.Delete(entry);
        }
        catch (Exception failure) when (failure is FileNotFoundException or DirectoryNotFoundException) { }
        catch (Exception failure) when (failure is IOException or UnauthorizedAccessException) { }
    }

    [GeneratedRegex(@"-----BEGIN [A-Z0-9 ]+-----[\s\S]*?(?:-----END [A-Z0-9 ]+-----|$)", RegexOptions.CultureInvariant, 1000)]
    private static partial Regex PemBlock();

    [GeneratedRegex(@"-----END [A-Z0-9 ]+-----", RegexOptions.CultureInvariant, 1000)]
    private static partial Regex PemFooter();

    [GeneratedRegex(@"\b([a-z][a-z0-9+.-]*://)(?!\[redacted\]@)([^\s/@""'<>]+)@", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant, 1000)]
    private static partial Regex UrlUserInfo();

    [GeneratedRegex(@"([?&][a-z0-9_.-]*(?:token|secret|password|passwd|pwd|apikey|api_key|api-key|access_key|access-key|client_secret|auth|sig|signature|credential)[a-z0-9_.-]*=)(?!\[redacted\])([^&\s""'<>]+)", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant, 1000)]
    private static partial Regex QueryCredential();

    [GeneratedRegex(@"(--[a-z0-9_-]*(?:password|passwd|pwd|secret|token|signing-key|private-key|api-key|credential|auth)[a-z0-9_-]*(?:=|\s+))(?!\[redacted\])(""[^""]*""|'[^']*'|[^\s,;\r\n""']+)", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant, 1000)]
    private static partial Regex CliFlagCredential();

    [GeneratedRegex(@"([""']?[a-z0-9_.-]*(?:password|passwd|pwd|secret|signing[_-]?key|private[_-]?key|api[_-]?key|access[_-]?key|clock[_-]?key|marker[_-]?key|master[_-]?key|shared[_-]?access[_-]?key|token|authorization|credential|connection[_-]?string)[a-z0-9_.-]*[""']?\s*[:=]\s*)(?!\[redacted(?: [a-z ]+)?\])(?:""[^""]*""|'[^']*'|(?:Bearer|Basic|Digest)\s+[A-Za-z0-9._~+/=-]+|[^\s,;\r\n""'}\]]+)", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant, 1000)]
    private static partial Regex KeyValueCredential();

    [GeneratedRegex(@"(\bPASSWORD\s+)(?!\[redacted\])(?:'[^']*'|""[^""]*"")", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant, 1000)]
    private static partial Regex SqlPassword();

    [GeneratedRegex(@"\b(Bearer|Basic|Digest)\s+[A-Za-z0-9._~+/=-]+", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant, 1000)]
    private static partial Regex AuthSchemeCredential();

    [GeneratedRegex(@"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b", RegexOptions.CultureInvariant, 1000)]
    private static partial Regex JwtToken();

    [GeneratedRegex(@"(?<![A-Za-z0-9_+/=-])[A-Za-z0-9_+/]{32,}={1,2}(?![A-Za-z0-9_+/=-])", RegexOptions.CultureInvariant, 1000)]
    private static partial Regex PaddedBase64Credential();

    [GeneratedRegex(@"(?<![/\\A-Za-z0-9._-])(?:[0-9a-fA-F]{40,}|(?=[A-Za-z0-9+/]*[A-Z])(?=[A-Za-z0-9+/]*[a-z])(?=[A-Za-z0-9+/]*[0-9])(?=[A-Za-z0-9+/]*[+/])[A-Za-z0-9+/]{40,}|(?=[A-Za-z0-9_+-]*[A-Z])(?=[A-Za-z0-9_+-]*[a-z])(?=[A-Za-z0-9_+-]*[0-9])[A-Za-z0-9_+-]{40,})(?![/\\A-Za-z0-9._-])", RegexOptions.CultureInvariant, 1000)]
    private static partial Regex OpaqueCredential();
}
