namespace Hexalith.Platform.Composition;

using System.IO.Compression;
using System.Security.Cryptography;
using System.Xml.Linq;
using System.Text.Json;
using Hexalith.Builds.Tooling.Runtime;
using Hexalith.Builds.Tooling.Workspace;
using Hexalith.Platform.CatalogArtifacts;

/// <summary>Verifies the Builds parent handoff before substituting candidate package bodies in a private lock.</summary>
internal sealed class PlatformCandidateProof
{
    private readonly CompositionRunPlan _plan;
    private readonly string _mappingHash;
    private readonly OwnerPackageLock _owners;

    private PlatformCandidateProof(CompositionRunPlan plan, OwnerPackageLock owners)
    {
        _plan = plan;
        _mappingHash = plan.SourceMapping!.ContentHash;
        _owners = owners;
    }

    internal static bool IsMemories(CompositionRunPlan plan) =>
        plan is { PlatformActiveModule: "memories", CandidatePolicy: not null, SelectedTests.Count: 1,
            SelectedTest: { ModuleId: "memories", Name: "platform-candidate", Mode: "package", Executor: "mtp",
                Entry: "tests/Hexalith.Memories.Platform.CandidateTests/Hexalith.Memories.Platform.CandidateTests.csproj",
                ExecutionTimeoutSeconds: 300, StopTimeoutSeconds: 90 } }
        && plan.RunId.Length >= 20 && plan.TenantNamespace == plan.RunId[..20] && plan.TenantNamespace.All(char.IsAsciiHexDigitLower);

    internal bool Memories => IsMemories(_plan);

    internal bool Matches(PlatformCompositionOptions options) =>
        ReferenceEquals(options.RunPlan, _plan) && ReferenceEquals(options.Mapping, _plan.SourceMapping)
        && ReferenceEquals(options.DeclarationPaths, _plan.PlatformDeclarationPaths)
        && options.ActiveModule == _plan.PlatformActiveModule && _mappingHash == options.Mapping.ContentHash
        && options.PlatformRoot == options.Mapping.PlatformIdentity?.PlatformPath
        && options.Images == PlatformServerBindings.ReferenceImages && options.Projects == PlatformServerBindings.ReferenceProjects;

    internal OwnerPackageLock Packages(PlatformCompositionOptions options)
    {
        if (!Matches(options) || OwnerPackageLock.Load(_owners.Path).Sha256 != _owners.Sha256) throw Refusal();
        return _owners;
    }

    internal static PlatformCandidateProof Authenticate(PlatformCompositionOptions options, string signingKey, bool developmentRun)
    {
        if (!developmentRun || !OperatingSystem.IsLinux() || options.CompleteRunner || options.QualificationOwners.Count != 0
            || options.RunPlan is not { CandidatePolicy: { } authority, SelectedTest: { Mode: "package" } selected, PreparedNativeBuild: null } plan
            || options.Mapping is not { Mode: WorkspaceMode.Package, HasGit: true, PlatformIdentity: not null }
            || options.ActiveModule is null or "parties" or "projects" or PlatformFixturePackageQualification.Module
            || selected.ModuleId != options.ActiveModule || plan.SelectedTests.Count == 0 || plan.SelectedTests[0] != selected
            || plan.RunId != authority.RunId || plan.AttemptId != authority.AttemptId
            || authority.Candidate.GetProperty("moduleId").GetString() != options.ActiveModule
            || options.Mapping.ActiveModule != PlatformServerBindings.Repository(options.ActiveModule))
            throw Refusal();

        if (options.ActiveModule == "memories" && !IsMemories(plan)) throw Refusal();

        string directory = Path.Combine(plan.Workspace, "candidate");
        _ = SourceMapping.LoadVerified(Path.Combine(plan.Workspace, "source-mapping", "mapping.json"), options.Mapping.ContentHash);
        byte[] body = File.ReadAllBytes(Path.Combine(directory, "handoff.json"));
        byte[] mac = File.ReadAllBytes(Path.Combine(directory, "handoff.mac"));
        JsonElement handoff = Verify(plan, body, mac, signingKey);
        OwnerPackageLock published = OwnerPackageLock.Load(OwnerPackageLock.PathFor(options.PlatformRoot));
        string path = Path.Combine(directory, "owner-packages-" + Guid.NewGuid().ToString("N") + ".json");
        var owners = Overlay(published, options.Mapping.ActiveModule, handoff, path);
        var proof = new PlatformCandidateProof(plan, owners);
        return proof.Matches(options) ? proof : throw Refusal();
    }

    internal static JsonElement Verify(CompositionRunPlan plan, byte[] body, byte[] mac, string signingKey)
    {
        byte[] key = Convert.FromBase64String(signingKey);
        try
        {
            if (key.Length != 48 || !CryptographicOperations.FixedTimeEquals(mac, HMACSHA256.HashData(key, body))) throw Refusal();
        }
        finally
        {
            CryptographicOperations.ZeroMemory(key);
        }

        JsonElement proof = JsonSerializer.Deserialize<JsonElement>(body);
        if (proof.GetProperty("purpose").GetString() != "hexalith.candidate-packages.v1"
            || proof.GetProperty("RunId").GetString() != plan.RunId || proof.GetProperty("AttemptId").GetString() != plan.AttemptId
            || proof.GetProperty("EnvironmentId").GetString() != plan.EnvironmentId
            || proof.GetProperty("PlatformActiveModule").GetString() != plan.PlatformActiveModule
            || proof.GetProperty("SourceMappingHash").GetString() != plan.SourceMappingHash
            || proof.GetProperty("CompositionContentIdentity").GetString() != plan.CompositionContentIdentity
            || proof.GetProperty("PlatformDeclarationHash").GetString() != plan.PlatformDeclarationHash
            || !JsonElement.DeepEquals(proof.GetProperty("candidate"), plan.CandidatePolicy!.Candidate)) throw Refusal();
        return proof;
    }

    internal static OwnerPackageLock Overlay(OwnerPackageLock published, string owner, JsonElement handoff, string path)
    {
        if (owner == "Hexalith.Memories") VerifyMemories(handoff, Path.GetDirectoryName(path)!);
        var entries = published.Entries.ToDictionary(e => e.Id, StringComparer.Ordinal);
        var archives = handoff.GetProperty("archives").EnumerateObject().ToDictionary(p => p.Name, p => p.Value.GetString(), StringComparer.Ordinal);
        foreach (var item in handoff.GetProperty("expected").GetProperty("items").EnumerateArray())
        {
            string id = item.GetProperty("artifactId").GetString()!;
            if ((id != owner && !id.StartsWith(owner + ".", StringComparison.Ordinal))
                || item.GetProperty("kind").GetString() is not ("contracts" or "server" or "extension")) continue;
            string version = item.GetProperty("version").GetString()!;
            string file = Path.Combine(Path.GetDirectoryName(path)!, "feed", id + "." + version + ".nupkg");
            if (!archives.Remove(id, out string? hash) || hash is null || !File.Exists(file)
                || Convert.ToBase64String(SHA512.HashData(File.ReadAllBytes(file))) != hash)
                throw new InvalidDataException($"Missing or changed candidate archive for '{id}'.");
            // The catalog reader only understands qualified owner package names. Bare IDs stay feed-verified.
            if (OwnerPackageLock.IsOwnerPackage(id))
            {
                if (entries.ContainsKey(id)) _ = published.Require(id, version);
                entries[id] = new(id, version, hash);
            }
        }
        if (archives.Count != 0 || path == published.Path) throw Refusal();
        byte[] bytes = JsonSerializer.SerializeToUtf8Bytes(new
        {
            schemaVersion = 1,
            packages = entries.Values.Select(row => new { id = row.Id, version = row.Version, contentHash = row.ContentHash }),
        });
        var result = OwnerPackageLock.Parse(bytes, path);
        using var output = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.None);
        output.Write(bytes);
        return result;
    }

    internal static void VerifyMemories(JsonElement handoff, string directory)
    {
        const string owner = "Hexalith.Memories";
        var rows = handoff.GetProperty("expected").GetProperty("items").EnumerateArray()
            .ToDictionary(row => row.GetProperty("artifactId").GetString()!, StringComparer.Ordinal);
        string revision = handoff.GetProperty("candidate").GetProperty("committedRevision").GetString()!;
        string? family = null;
        foreach (string suffix in new[] { "Contracts", "AccessTelemetry.Contracts", "Telemetry", "ServiceDefaults", "EventStore",
            "EventStoreExtensions", "AccessTelemetry.Clock", "AccessTelemetry", "DomainService", "Server", "Platform.CandidateTests" })
        {
            string id = owner + "." + suffix;
            string kind = suffix switch
            {
                "Contracts" or "AccessTelemetry.Contracts" => "contracts",
                "EventStoreExtensions" => "extension",
                "Telemetry" or "ServiceDefaults" or "EventStore" => "server",
                "Platform.CandidateTests" => "test",
                _ => "service",
            };
            try
            {
                JsonElement item = rows[id];
                string version = item.GetProperty("version").GetString()!;
                family ??= version;
                if (version != family || !Version.TryParse(version, out _) || item.GetProperty("kind").GetString() != kind
                    || item.GetProperty("configuration").GetString() != "Release"
                    || item.GetProperty("repository").GetString() != "Hexalith/Hexalith.Memories"
                    || item.GetProperty("committedRevision").GetString() != revision)
                    throw Refusal();
                string expected = item.GetProperty("contentIdentity").GetString()!;
                if (kind is "service" or "test")
                {
                    using var file = File.OpenRead(Path.Combine(directory, "release", "bin", id, "release", id + ".dll"));
                    Check(file, expected);
                    continue;
                }

                using var package = ZipFile.OpenRead(Path.Combine(directory, "feed", id + "." + version + ".nupkg"));
                using var nuspec = package.Entries.Single(entry => entry.FullName == id + ".nuspec").Open();
                var metadata = XDocument.Load(nuspec).Descendants().Single(element => element.Name.LocalName == "metadata");
                XElement Field(string key) => metadata.Elements().Single(element => element.Name.LocalName == key);
                if (Field("id").Value != id || Field("version").Value != version
                    || (string?)Field("repository").Attribute("commit") != revision
                    || (string?)Field("repository").Attribute("url") != "https://github.com/Hexalith/Hexalith.Memories")
                    throw Refusal();
                using var body = package.Entries.Single(entry => entry.FullName == "lib/net11.0/" + id + ".dll").Open();
                Check(body, expected);
            }
            catch (Exception error) when (error is IOException or InvalidOperationException or InvalidDataException
                or KeyNotFoundException or UnauthorizedAccessException or System.Xml.XmlException)
            {
                throw new InvalidDataException($"Missing or changed candidate artifact '{id}'.");
            }
        }

        static void Check(Stream stream, string expected)
        {
            if ("sha256:" + Convert.ToHexStringLower(SHA256.HashData(stream)) != expected) throw Refusal();
        }
    }

    private static InvalidDataException Refusal() => new("Candidate package handoff does not match the selected runner attempt.");
}
