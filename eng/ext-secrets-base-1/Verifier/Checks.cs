using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace SecretsVerifier;

/// <summary>Strict public inputs and content-free diagnostics.</summary>
internal static class Checks
{
    /// <summary>Rejects a failed check without interpolating supplied data.</summary>
    internal static void Require(bool ok, string code)
    {
        if (!ok) { throw new Refusal(code); }
    }

    /// <summary>Rejects ambiguous documents before looking up any fields.</summary>
    internal static JsonNode Parse(string json)
    {
        Require(json.Length <= 2_000_000, "size");
        return JsonNode.Parse(json, documentOptions: new() { AllowDuplicateProperties = false })!;
    }

    /// <summary>Reads a bounded public reference.</summary>
    internal static string Read(string path)
    {
        var file = new FileInfo(path);
        Require(file.Exists && file.LinkTarget == null && file.Length is > 0 and <= 2_000_000, "input-file");
        return new UTF8Encoding(false, true).GetString(File.ReadAllBytes(path));
    }

    /// <summary>Requires the exact schema.</summary>
    internal static void Fields(this JsonNode node, params string[] fields)
        => Require(node is JsonObject obj && obj.Count == fields.Length && fields.All(k => obj[k] != null), "fields");

    /// <summary>Returns a required string.</summary>
    internal static string Text(this JsonNode node, string key) => node[key]!.GetValue<string>();

    /// <summary>Only canonical UTC timestamps are accepted.</summary>
    internal static DateTimeOffset Utc(this JsonNode node, string field)
    {
        string text = node.Text(field);
        Require(DateTimeOffset.TryParseExact(text, "yyyy-MM-dd'T'HH:mm:ss.FFFFFFF'Z'", CultureInfo.InvariantCulture,
            DateTimeStyles.AssumeUniversal | DateTimeStyles.AdjustToUniversal, out var value)
            && value != default && !text.EndsWith(".Z", StringComparison.Ordinal), "utc");
        return value;
    }

    /// <summary>Hashes exact UTF-8 bytes.</summary>
    internal static string Hash(string value) => Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(value)));

    /// <summary>Hashes an artifact without loading it.</summary>
    internal static string Artifact(string path)
    {
        using var file = File.OpenRead(path);
        return Convert.ToHexStringLower(SHA256.HashData(file));
    }

    /// <summary>Checks an immutable reference.</summary>
    internal static bool Digest(string value, int size = 64)
        => value.Length == size && value.All(char.IsAsciiHexDigitLower) && value.Distinct().Count() > 1;
}
