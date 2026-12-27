namespace Hexalith.Platform.Composition;

using System.Security.Cryptography;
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

    private static InvalidDataException Refusal() => new("Candidate package handoff does not match the selected runner attempt.");
}
