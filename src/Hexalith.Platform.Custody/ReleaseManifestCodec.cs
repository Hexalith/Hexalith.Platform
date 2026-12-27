using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Hexalith.Platform.Custody;

/// <summary>Validates the required AD-17 shape and preserves all signed fields, including extensions.</summary>
internal static class ReleaseManifestCodec
{
    internal static bool TryRead(ReadOnlySpan<byte> utf8, out string version, out byte[] body, out byte[] tag)
    {
        version = string.Empty;
        body = tag = [];
        try
        {
            JsonElement root = JsonElement.Parse(utf8, new() { AllowDuplicateProperties = false });
            if (!ValidManifest(root)
                || Text(root, "DigestKeyVersion") is not { } exactVersion || exactVersion.Any(char.IsControl)
                || Text(root, "HmacTag") is not { Length: HMACSHA256.HashSizeInBytes * 2 } hex)
            {
                return false;
            }

            tag = Convert.FromHexString(hex);
            version = exactVersion;
            var text = new StringBuilder(utf8.Length);
            Append(text, root, rootObject: true);
            body = Encoding.UTF8.GetBytes(text.ToString());
            return true;
        }
        catch (Exception ex) when (ex is JsonException or InvalidOperationException or FormatException)
        {
            return false;
        }
    }

    private static string? Text(JsonElement obj, string name)
        => obj.TryGetProperty(name, out JsonElement value) && value.ValueKind == JsonValueKind.String
            && value.GetString() is { } text && !string.IsNullOrWhiteSpace(text) ? text : null;

    private static bool NonEmptyArray(JsonElement value)
        => value.ValueKind == JsonValueKind.Array && value.GetArrayLength() > 0;

    private static bool ValidManifest(JsonElement root)
        => root.ValueKind == JsonValueKind.Object
            && Text(root, "AssuranceProfile") == "SoloOperatorV1"
            && Text(root, "ReleaseProfile") is "RQ-R0" or "RQ-R1a" or "RQ-R1b"
            && Text(root, "TopologyPosture") is "SingleNodePilot" or "OffNodeResilient"
            && Text(root, "ManifestVersion") is not null
            && root.TryGetProperty("OperationGateMatrixVersion", out JsonElement matrix)
            && matrix.ValueKind == JsonValueKind.Number && matrix.TryGetInt32(out int number) && number == 9
            && root.TryGetProperty("IssuedAt", out JsonElement issued)
            && issued.ValueKind == JsonValueKind.String && issued.GetString() is { Length: >= 20 } timestamp
            && timestamp.EndsWith('Z') && issued.TryGetDateTimeOffset(out _)
            && root.TryGetProperty("DecisionPins", out JsonElement pins) && NonEmptyArray(pins)
            && pins.EnumerateArray().All(ValidPin);

    private static bool ValidPin(JsonElement pin)
        => pin.ValueKind == JsonValueKind.Object && Text(pin, "DecisionId") is not null
            && Text(pin, "DecisionVersion") is not null && Text(pin, "Outcome") is not null
            && pin.TryGetProperty("AffectedEvaluations", out JsonElement values) && NonEmptyArray(values)
            && values.EnumerateArray().All(v => v.ValueKind == JsonValueKind.String && !string.IsNullOrWhiteSpace(v.GetString()));

    // RFC 8785 sorts decoded member names by UTF-16 code unit. Array order and Unicode remain unchanged.
    private static void Append(StringBuilder text, JsonElement value, bool rootObject = false)
    {
        switch (value.ValueKind)
        {
            case JsonValueKind.Object:
                text.Append('{');
                bool first = true;
                foreach (JsonProperty property in value.EnumerateObject().OrderBy(p => p.Name, StringComparer.Ordinal))
                {
                    if (rootObject && property.NameEquals("HmacTag")) { continue; }
                    if (!first) { text.Append(','); }
                    first = false;
                    AppendString(text, property.Name);
                    text.Append(':');
                    Append(text, property.Value);
                }
                text.Append('}');
                break;
            case JsonValueKind.Array:
                text.Append('[');
                int index = 0;
                foreach (JsonElement element in value.EnumerateArray())
                {
                    if (index++ != 0) { text.Append(','); }
                    Append(text, element);
                }
                text.Append(']');
                break;
            case JsonValueKind.String:
                AppendString(text, value.GetString()!);
                break;
            case JsonValueKind.Number:
                AppendNumber(text, value.GetDouble());
                break;
            default: // true, false, null
                text.Append(value.GetRawText());
                break;
        }
    }

    private static void AppendString(StringBuilder text, string value)
    {
        text.Append('"');
        foreach (char c in value)
        {
            switch (c)
            {
                case '"': text.Append("\\\""); break;
                case '\\': text.Append("\\\\"); break;
                case '\b': text.Append("\\b"); break;
                case '\t': text.Append("\\t"); break;
                case '\n': text.Append("\\n"); break;
                case '\f': text.Append("\\f"); break;
                case '\r': text.Append("\\r"); break;
                case < ' ': text.Append("\\u").Append(((int)c).ToString("x4", CultureInfo.InvariantCulture)); break;
                default: text.Append(c); break;
            }
        }
        text.Append('"');
    }

    // Use the shortest round-trip binary64 digits with ECMAScript's fixed/exponential cutoffs.
    private static void AppendNumber(StringBuilder text, double number)
    {
        if (!double.IsFinite(number)) { throw new FormatException(); }
        if (number == 0) { text.Append('0'); return; }
        if (number < 0) { text.Append('-'); }
        string shortest = Math.Abs(number).ToString("R", CultureInfo.InvariantCulture);
        int e = shortest.IndexOf('E');
        if (e < 0) { text.Append(shortest); return; }

        int exponent = int.Parse(shortest.AsSpan(e + 1), CultureInfo.InvariantCulture);
        if (exponent is < -6 or >= 21)
        {
            text.Append(shortest, 0, e).Append(exponent < 0 ? "e" : "e+").Append(exponent.ToString(CultureInfo.InvariantCulture));
            return;
        }

        string digits = shortest[..e].Replace(".", string.Empty);
        if (exponent < 0) { text.Append("0.").Append('0', -1 - exponent).Append(digits); }
        else { text.Append(digits).Append('0', exponent + 1 - digits.Length); }
    }
}
