namespace Hexalith.Platform.Composition.Tests;

using System.IO.Compression;
using System.Security.Cryptography;
using System.Text.Json;
using Hexalith.Builds.Tooling.Manifest;
using Hexalith.Platform.CatalogArtifacts;
using Shouldly;

public sealed class MemoriesCandidateTests
{
    [Fact]
    public void CandidateAloneBindsMemoriesToTheSyntheticTenant()
    {
        PlatformModuleDeclaration[] declarations = new[] { "eventstore", "tenants", "memories" }.Select(owner =>
        {
            string path = Path.Combine(PlatformTestRepository.Root, "src", "Hexalith.Platform.Composition", "Declarations", owner + ".json");
            using var document = JsonDocument.Parse(File.ReadAllBytes(path));
            return new PlatformModuleDeclaration(path, document.RootElement.GetProperty("modules")[0].Clone());
        }).ToArray();
        const string tenant = "a1234567890123456789";
        const string key = "HEXALITH_LOCAL_REALM_BINDINGS_MEMORIES";
        var normal = PlatformLocalRealm.PrepareDevelopment(declarations, 19090, tenant);
        normal.WorkloadBindingEnvironment(DateTimeOffset.UtcNow).ContainsKey(key).ShouldBeFalse();
        var prepared = PlatformLocalRealm.PrepareDevelopment(declarations, 19090, tenant, memoriesCandidate: true);
        string bindings = prepared.WorkloadBindingEnvironment(DateTimeOffset.UtcNow)[key];
        foreach (string value in new[] { tenant, "memories-memory-units", "memories-cases", "memories-tenants", "command-submit", "command-status", "stream-read" })
            bindings.ShouldContain(value);
        prepared.Import.Contains(prepared.Secret("memories"), StringComparison.Ordinal).ShouldBeFalse();
        const string run = "12345678901234567890123456789012";
        var domains = new Dictionary<string, string[]> { ["tenants"] = ["tenants"] };
        var scoped = PlatformLocalRealm.PrepareDevelopment(declarations, 19090, tenant, domains, memoriesCandidate: true);
        const string gateway = "HEXALITH_LOCAL_REALM_BINDINGS_EVENTSTORE";
        scoped.WorkloadBindingEnvironment(DateTimeOffset.UtcNow)[gateway].ShouldNotContain("eventstore-memories-preparation");
        string encoded = scoped.WorkloadBindingEnvironment(DateTimeOffset.UtcNow, run)[gateway];
        using var grants = JsonDocument.Parse(JsonSerializer.Deserialize<string>("\"" + encoded + "\"")!);
        var grant = grants.RootElement.EnumerateArray().Single(item => item.GetProperty("grantId").GetString() == "eventstore-memories-preparation");
        grant.GetProperty("allowUnbound").GetBoolean().ShouldBeFalse();
        grant.GetProperty("audience").GetString().ShouldBe("tenants");
        var claims = grant.GetProperty("bindings");
        claims.GetProperty("eventstore:bound-actor").EnumerateArray().Single().GetString().ShouldBe("g4-operator-" + run);
        claims.GetProperty("eventstore:bound-tenant").EnumerateArray().Single().GetString().ShouldBe("system");
        Should.Throw<InvalidDataException>(() => scoped.WorkloadBindingEnvironment(DateTimeOffset.UtcNow, new string('b', 32)));
    }

    [Fact]
    public void PrivatePackageLockRefusesChangedBodiesAtEveryBoundary()
    {
        var root = Directory.CreateTempSubdirectory();
        try
        {
            var published = OwnerPackageLock.Load(OwnerPackageLock.PathFor(PlatformTestRepository.Root));
            const string owner = "Hexalith.Memories";
            const string commit = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
            string version = published.Entries.Single(entry => entry.Id == owner + ".Contracts").Version;
            string feed = root.CreateSubdirectory("feed").FullName;
            var archives = new Dictionary<string, string>();
            var files = new Dictionary<string, string>();
            var rows = new List<object>();
            string[] kinds = ["contracts", "contracts", "server", "server", "server", "extension", "service", "service", "service", "service", "test"];
            string[] suffixes = ["Contracts", "AccessTelemetry.Contracts", "Telemetry", "ServiceDefaults", "EventStore",
                "EventStoreExtensions", "AccessTelemetry.Clock", "AccessTelemetry", "DomainService", "Server", "Platform.CandidateTests"];
            foreach ((string kind, string suffix) in kinds.Zip(suffixes))
            {
                string id = owner + "." + suffix;
                byte[] bytes = SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(id));
                string contentIdentity = "sha256:" + Convert.ToHexStringLower(SHA256.HashData(bytes));
                rows.Add(new { artifactId = id, kind, version, configuration = "Release", repository = "Hexalith/" + owner, committedRevision = commit, contentIdentity });
                if (kind is "test" or "service")
                {
                    string directory = root.CreateSubdirectory(Path.Combine("release", "bin", id, "release")).FullName;
                    files[id] = Path.Combine(directory, id + ".dll");
                    File.WriteAllBytes(files[id], bytes);
                    continue;
                }

                files[id] = Path.Combine(feed, id + "." + version + ".nupkg");
                using (var zip = ZipFile.Open(files[id], ZipArchiveMode.Create))
                {
                    using (var entry = zip.CreateEntry("lib/net11.0/" + id + ".dll").Open()) entry.Write(bytes);
                    using var writer = new StreamWriter(zip.CreateEntry(id + ".nuspec").Open());
                    writer.Write($"<package><metadata><id>{id}</id><version>{version}</version><repository url='https://github.com/Hexalith/{owner}' commit='{commit}' /></metadata></package>");
                }
                archives[id] = Convert.ToBase64String(SHA512.HashData(File.ReadAllBytes(files[id])));
            }

            var body = JsonSerializer.SerializeToElement(new { archives, candidate = new { committedRevision = commit }, expected = new { items = rows } });
            OwnerPackageLock Overlay() => PlatformCandidateProof.Overlay(published, owner, body, Path.Combine(root.FullName, Guid.NewGuid().ToString("N")));
            var overlay = Overlay();
            foreach ((string id, string hash) in archives) overlay.Require(id, version).ContentHash.ShouldBe(hash);
            overlay.Entries.Where(row => !archives.ContainsKey(row.Id)).ShouldBe(published.Entries.Where(row => !archives.ContainsKey(row.Id)));
            foreach ((string id, string path) in files)
            {
                byte[] original = File.ReadAllBytes(path);
                File.AppendAllText(path, "changed");
                Should.Throw<InvalidDataException>(() => Overlay()).Message.ShouldContain(id);
                File.WriteAllBytes(path, original);
            }

            OwnerPackageLock.Load(published.Path).Sha256.ShouldBe(published.Sha256);
        }
        finally
        {
            root.Delete(true);
        }
    }
}
