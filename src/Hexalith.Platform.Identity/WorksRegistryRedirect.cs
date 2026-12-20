namespace Hexalith.Platform.Identity;

/// <summary>One canonical confidential authorization callback shared with the realm import.</summary>
internal static class WorksRegistryRedirect
{
    internal static string Require(string? value)
    {
        // Accept an exact canonical DNS callback. Identity must separately approve its destination.
        if (!Uri.TryCreate(value, UriKind.Absolute, out Uri? uri) || uri.Scheme != Uri.UriSchemeHttps
            || uri.HostNameType != UriHostNameType.Dns || uri.IsLoopback || !uri.Host.Contains('.')
            || uri.Host.EndsWith(".localhost", StringComparison.Ordinal) || uri.Host.EndsWith('.')
            || uri.Port == 0 || uri.AbsoluteUri != value || uri.AbsolutePath == "/"
            || uri.AbsolutePath.Contains("//", StringComparison.Ordinal)
            || uri.UserInfo.Length != 0 || uri.Query.Length != 0 || uri.Fragment.Length != 0
            || value.Any(c => !char.IsAsciiLetterOrDigit(c) && c is not (':' or '/' or '-' or '_' or '.')))
            throw new InvalidDataException("Registry UI requires one exact non-loopback HTTPS callback.");
        return value;
    }
}
