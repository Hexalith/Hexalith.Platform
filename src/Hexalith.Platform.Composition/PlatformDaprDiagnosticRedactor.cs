namespace Hexalith.Platform.Composition;

using System.Text.RegularExpressions;

/// <summary>Filters native console text before it enters the private diagnostic tail.</summary>
internal sealed partial class PlatformDaprDiagnosticRedactor(IEnumerable<string> secrets)
{
    private const string RedactedSensitiveLog = "[redacted sensitive native log]";
    private readonly string[] _secrets = secrets.Where(value => !string.IsNullOrEmpty(value)).Distinct(StringComparer.Ordinal).OrderByDescending(value => value.Length).ToArray();

    /// <summary>Retains bounded native messages without process configuration or credentials.</summary>
    internal string Redact(string text)
    {
        string? openPemLabel = null;
        return Redact(text, ref openPemLabel);
    }

    /// <summary>Retains bounded native messages while suppressing multiline PEM blocks across successive lines.</summary>
    internal string Redact(string text, ref string? openPemLabel)
    {
        bool suppress = openPemLabel is not null;
        foreach (ValueMatch match in PemMarker().EnumerateMatches(text))
        {
            suppress = true;
            bool isBegin = text[match.Index + 5] is 'B' or 'b';
            string label = NormalizePemLabel(text.AsSpan(match.Index + (isBegin ? 10 : 8), match.Length - (isBegin ? 15 : 13)));
            if (isBegin)
            {
                openPemLabel ??= label;
            }
            else if (string.Equals(openPemLabel, label, StringComparison.Ordinal))
            {
                openPemLabel = null;
            }
        }

        // Reject PEM blocks and configuration-bearing lines before truncation, including multiline key material.
        if (suppress || SensitiveConfiguration().IsMatch(text)) return RedactedSensitiveLog;
        foreach (string secret in _secrets) text = text.Replace(secret, "[redacted]", StringComparison.Ordinal);
        text = Endpoint().Replace(text, "[redacted endpoint]");
        text = OpaqueCredential().Replace(text, "[redacted opaque value]");
        text = text.Replace('\r', ' ').Replace('\n', ' ');
        return text.Length <= 4096 ? text : text[..4096] + "[truncated message]";
    }

    private static string NormalizePemLabel(ReadOnlySpan<char> raw)
    {
        raw = raw.Trim();
        Span<char> buffer = raw.Length <= 128 ? stackalloc char[raw.Length] : new char[raw.Length];
        int length = 0;
        bool previousWhitespace = false;
        foreach (char character in raw)
        {
            if (character is ' ' or '\t')
            {
                if (previousWhitespace) continue;
                buffer[length++] = ' ';
                previousWhitespace = true;
            }
            else
            {
                buffer[length++] = char.ToUpperInvariant(character);
                previousWhitespace = false;
            }
        }

        return new string(buffer[..length]);
    }

    [GeneratedRegex(@"-----(?:BEGIN|END)[ \t]+[A-Za-z0-9._/]+(?:(?:[ \t]+|-)[A-Za-z0-9._/]+)*[ \t]*-----", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant | RegexOptions.NonBacktracking)]
    private static partial Regex PemMarker();

    [GeneratedRegex(@"(?i)(?:\b(?:token|password|passwd|secret|authorization|credential|connectionstring|signingkey)\b|-----|(?:^|\s)--[a-z]|\b(?-i:[A-Z][A-Z0-9_]*=)|\b(?:host|username|user\s+id|pwd)\s*=)")]
    private static partial Regex SensitiveConfiguration();

    [GeneratedRegex(@"(?i)\b[a-z][a-z0-9+.-]*://[^\s\""<>]+")]
    private static partial Regex Endpoint();

    [GeneratedRegex(@"[A-Za-z0-9_+/=-]{40,}(?:\.[A-Za-z0-9_+/=-]+)*")]
    private static partial Regex OpaqueCredential();
}
