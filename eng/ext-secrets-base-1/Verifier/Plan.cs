using Hexalith.Platform.Custody;
using Hexalith.Platform.Secrets.Runtime;
using static SecretsVerifier.Checks;

namespace SecretsVerifier;

/// <summary>Verified public references, independent of execution authority.</summary>
internal sealed class Plan
{
    /// <summary>Base-specific identity.</summary>
    internal const string Id = "EXT-SECRETS-BASE-1";
    /// <summary>Checkout-relative verifier root.</summary>
    internal const string Root = "eng/ext-secrets-base-1";
    /// <summary>The reviewed case inventory is independent of every submission.</summary>
    internal static readonly JsonArray Cases = Parse(Read(Root + "/synthetic/cases.json")).AsArray();
    /// <summary>Exact packet digest.</summary>
    internal string Inputs { get; }
    /// <summary>Public installation identities.</summary>
    internal JsonNode Installation { get; }
    /// <summary>Authenticated host and caller enrollment references.</summary>
    internal JsonNode Workloads { get; }
    /// <summary>Exact key windows.</summary>
    internal JsonNode Versions { get; }
    /// <summary>Exact expected envelope profile.</summary>
    internal PlatformSigningProfile Profile { get; }
    /// <summary>Input provenance.</summary>
    internal bool Installed { get; }

    /// <summary>Validates an entire directory against a separate reviewed pin set.</summary>
    internal Plan(string directory, JsonNode pins, bool installed, DateTimeOffset now, string graph)
    {
        Installed = installed;
        string manifest = Read(Path.Combine(directory, "manifest.json"));
        Inputs = Hash(manifest);
        var packet = Parse(manifest);
        packet.Fields("id", "schema", "kind", "files", "release", "cases");
        Require(packet.Text("id") == Id && packet.Text("schema") == "v1"
            && packet.Text("kind") == (installed ? "installed" : "synthetic"), "packet");
        Require(packet.Text("cases") == pins.Text("cases") && pins.Text("cases") == OfflinePins.Text("cases")
            && Hash(Read(Path.Combine(directory, "cases.json"))) == pins.Text("cases")
            && Hash(Read(Root + "/synthetic/cases.json")) == pins.Text("cases"), "cases");
        Require(packet.Text("release") == pins.Text("release") && Hash(graph) == pins.Text("release"), "release");
        var files = packet["files"]!;
        files.Fields("profile", "workloads", "versions", "installation");
        JsonNode Input(string key)
        {
            string body = Read(Path.Combine(directory, key + ".json"));
            Require(files.Text(key) == pins["files"]!.Text(key) && Hash(body) == files.Text(key), key);
            return Parse(body);
        }
        Require(!installed || files.AsObject().All(entry => entry.Value!.GetValue<string>() != OfflinePins["files"]!.Text(entry.Key)),
            "synthetic-authority");
        var p = Input("profile");
        p.Fields("version", "issuer", "audience", "notBefore", "validUntil", "timing");
        Profile = PlatformAcceptedEnvelopeTiming.Bind(p.Text("version"), p.Text("issuer"), p.Text("audience"),
            p.Utc("notBefore"), p.Utc("validUntil"));
        Require(Profile.IsValid(now) && JsonNode.DeepEquals(p["timing"], Parse("[300,30,600,86400,604800]")), "profile");
        Workloads = Input("workloads");
        Workloads.Fields("data", "metadata", "metadataRecord", "hosts", "callers", "tenants", "operation", "revision");
        foreach (string key in new[] { "hosts", "callers", "tenants", "data", "metadata", "metadataRecord" })
        {
            var values = Workloads[key]!.AsArray().Select(x => x!.GetValue<string>()).ToArray();
            Require(values.Length == (key is "hosts" or "callers" or "tenants" ? 2 : 3)
                && values.Distinct().Count() == values.Length && values.All(Reference), "workloads");
        }
        Require(!Workloads["metadata"]!.AsArray().Select(x => x!.ToString()).Intersect(
            Workloads["data"]!.AsArray().Select(x => x!.ToString())).Any()
            && Reference(Workloads.Text("operation")) && Reference(Workloads.Text("revision")), "workloads");
        Versions = Input("versions");
        Versions.Fields("A.TrustedEnvelope", "A.ContentDigest", "B.TrustedEnvelope", "B.ContentDigest",
            "system.SecurityObservation", "system.ReleaseManifest", "A.ProviderCredential", "B.ProviderCredential");
        foreach (var pair in Versions.AsObject())
        {
            var item = pair.Value!;
            item.Fields("current", "next", "native", "rotatedNative", "notBefore", "verifyUntil");
            Require(Reference(item!.Text("current")) && Reference(item.Text("next")) && item.Text("current") != item.Text("next")
                && item["native"]!.GetValue<int>() > 0 && item["rotatedNative"]!.GetValue<int>() > item["native"]!.GetValue<int>()
                && item.Utc("notBefore") <= now && now < item.Utc("verifyUntil"), "versions");
        }
        Installation = Input("installation");
        Installation.Fields("environment", "transport", "openbao", "store", "profiles", "inventory", "access", "control",
            "observer", "images", "trust", "vectors", "loaded", "routes", "manifestVectors");
        Require(!installed || Installation.Text("environment") != "offline", "synthetic-authority");
        Require(Installation.Text("transport") == "Dapr" && Installation.Text("openbao") == "2.6.2"
            && Reference(Installation.Text("environment")) && Digest(Installation.Text("vectors")), "transport");
        string[] apps = ["store", "profiles", "inventory", "access", "control", "observer"];
        var names = apps.Select(Installation.Text).ToArray();
        Require(names.Distinct().Count() == apps.Length && names.All(SecretsProvisioning.IsDaprApplicationId), "services");
        var documents = Installation["manifestVectors"]!;
        documents.Fields(Cases.OfType<JsonObject>().Where(s => s.Text("operation") == "manifest").Select(s => s.Text("id")).ToArray());
        Require(documents.AsObject().All(entry => Digest(entry.Value!.GetValue<string>()))
            && new[] { "M1.canonical.A", "M1.reordered.A", "M2.unicode.A" }.Select(documents.Text).Distinct().Count() == 3, "vectors");
        Installation["images"]!.Fields("dapr", "openbao", "inventory", "access", "profiles", "control", "observer");
        Installation["loaded"]!.Fields("inventory", "access", "profiles", "control", "observer", "adapter", "agents", "extensionApi");
        Installation["trust"]!.Fields("dapr", "control", "observer", "access", "inventory");
        foreach (string group in new[] { "images", "loaded", "trust" })
        {
            Require(Installation[group]!.AsObject().All(k => Digest(k.Value!.GetValue<string>())), "identity");
        }
        Require(Installation["trust"]!.Text("observer") != Installation["trust"]!.Text("control"), "trust");
        Require(Installation["loaded"]!.Text("extensionApi") == Parse(graph).Text("extensionApi"), "extension-api");
        Require(pins.Text("manifest") == Inputs && (!installed || Inputs != OfflinePins.Text("manifest")), "manifest");
        _ = Dependencies();
    }

    /// <summary>Trust for the synthetic plan is compiled into the harness.</summary>
    internal static JsonNode OfflinePins
    {
        get
        {
            using var stream = typeof(Plan).Assembly.GetManifestResourceStream("offline-pins")!;
            using var reader = new StreamReader(stream);
            return Parse(reader.ReadToEnd());
        }
    }

    /// <summary>Routes actually reached, including control and independent readback on every step.</summary>
    internal static string[] Services(JsonNode step)
    {
        string id = step.Text("id");
        var services = new List<string> { "control", "observer" };
        if (id.StartsWith("M3.", StringComparison.Ordinal) || id is "P2.absent.A" || step.Text("scenario") == "nonSystem")
        { return services.ToArray(); }
        services.Add("profiles");
        if (step.Text("operation") == "delivery" && step["reads"]!.GetValue<int>() == 0
            || step.Text("operation") == "isolation" && step.Text("scenario") is "private" or "foreign"
            || step.Text("scenario") is "profile" or "profileOutage"
            || step.Text("operation") == "profile" && step.Text("scenario") != "current") { return services.ToArray(); }
        services.Add("access");
        if (step["reads"]!.GetValue<int>() > 0 || step.Text("scenario") is "missing" or "inventoryOutage" or "mismatch"
            or "technical" or "overlap600" or "revoked" or "expiry" or "expired" or "before") { services.Add("inventory"); }
        if (step["reads"]!.GetValue<int>() > 0) { services.Add("store"); }
        return services.ToArray();
    }

    /// <summary>Extracts exercised peers from the enrolled service routes, including transit through a gateway.</summary>
    internal string[] Dependencies(JsonNode? step = null)
    {
        var routes = Installation["routes"]!;
        routes.Fields("profiles", "inventory", "access", "store", "control", "observer");
        var services = step == null ? Cases.OfType<JsonObject>().SelectMany(Services).Distinct() : Services(step);
        var peers = services.SelectMany(r => routes[r]!.AsArray()).Select(p => p!.GetValue<string>()).Distinct().Order().ToArray();
        Require(peers.All(x => Reference(x) && x != Id && x.StartsWith("EXT-", StringComparison.Ordinal)), "routes");
        return peers;
    }

    /// <summary>Resolves one of two explicit enrollment slots.</summary>
    internal string Slot(string key, string tenant) => Workloads[key]![tenant == "A" ? 0 : 1]!.GetValue<string>();

    /// <summary>Uses only independently verified enrollment fields.</summary>
    internal OperationalSecretsOptions Options(string tenant)
    {
        OperationalWorkload Workload(string key) => new(Workloads[key]![0]!.ToString(), Workloads[key]![1]!.ToString(), Workloads[key]![2]!.ToString());
        var data = Workload("data");
        return new(new(Installation.Text("store"), data.Identity, Installation.Text("inventory"), Installation.Text("profiles"),
            Profile, TimeSpan.FromSeconds(5)), Slot("hosts", tenant), Installation.Text("access"), data, Workload("metadata"));
    }

    private static bool Reference(string value) => value.Length is > 0 and < 128
        && value.All(c => char.IsAsciiLetterOrDigit(c) || c is '-' or '_' or '.')
        && value is not ("TBD" or "latest" or "current" or "operator");
}
