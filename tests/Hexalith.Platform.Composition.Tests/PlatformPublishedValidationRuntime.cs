namespace Hexalith.Platform.Composition.Tests;

using System.Diagnostics;
using System.IO.Compression;
using System.Reflection;
using System.Runtime.Loader;
using System.Security.Cryptography;
using System.Text.Json;
using System.Xml.Linq;
using Hexalith.Builds.Tooling.Runtime;

/// <summary>Prepares an effect-free test transport with one authenticated security dependency patch; grants no deployed runtime authority.</summary>
internal static class PlatformPublishedValidationRuntime
{
    /// <summary>Resolved Builds AppHost and CLI assembly pair with scoped CLI resolution for in-process live runner proofs.</summary>
    internal sealed class LiveRunnerTooling : IDisposable
    {
        private readonly AssemblyLoadContext _loadContext;
        private readonly Func<AssemblyLoadContext, AssemblyName, Assembly?> _resolver;
        private int _disposed;

        internal LiveRunnerTooling(string appHostPath, string cliPath, AssemblyLoadContext? loadContext = null)
        {
            AppHostPath = appHostPath;
            CliPath = cliPath;
            _loadContext = loadContext ?? AssemblyLoadContext.Default;
            _resolver = (context, name) => string.Equals(name.Name, "Hexalith.Builds.Module.Cli", StringComparison.Ordinal)
                ? context.LoadFromAssemblyPath(cliPath)
                : null;
            _loadContext.Resolving += _resolver;
        }

        internal string AppHostPath { get; }

        internal string CliPath { get; }

        public void Dispose()
        {
            if (Interlocked.Exchange(ref _disposed, 1) == 0)
            {
                _loadContext.Resolving -= _resolver;
            }
        }
    }

    /// <summary>Inputs for resolving a compatible Builds AppHost and CLI binary pair.</summary>
    internal sealed record LiveRunnerResolutionOptions(
        string BuildsRoot,
        string Framework,
        bool SourceMode,
        string? PublishedToolRoot,
        string? ToolingDirectory,
        string? PackageRoot,
        string ToolVersion,
        string ToolVersionRange,
        string? LoadedToolingVersion,
        string? ConfiguredAppHost,
        Func<string, string?>? ReadProductVersion = null);

    /// <summary>Resolves the matching Builds AppHost and CLI binary for live runner proofs across Release/published and Debug/source builds.</summary>
    internal static LiveRunnerTooling ResolveLiveRunner(string platformRoot)
    {
        Assembly testAssembly = typeof(PlatformPublishedValidationRuntime).Assembly;
        LiveRunnerResolutionOptions options = new(
            BuildsRoot: PlatformTestRepository.ReferenceRoot(platformRoot, "Hexalith.Builds"),
            Framework: TargetFramework(),
            SourceMode: string.Equals(Metadata(testAssembly, "PlatformTestSdkSourceMode"), "true", StringComparison.OrdinalIgnoreCase),
            PublishedToolRoot: Metadata(testAssembly, "PlatformTestPublishedToolRoot"),
            ToolingDirectory: Path.GetDirectoryName(typeof(CompositionEngine).Assembly.Location),
            PackageRoot: Metadata(testAssembly, "PlatformHistoricalPackageRoot"),
            ToolVersion: PlatformTestPins.ToolVersion,
            ToolVersionRange: PlatformTestPins.ToolVersionRange,
            LoadedToolingVersion: PlatformPartiesValidationContext.InformationalVersion(typeof(CompositionEngine).Assembly),
            ConfiguredAppHost: Environment.GetEnvironmentVariable("HEXALITH_G4_APPHOST"));
        (string appHostPath, string cliPath) = ResolveLiveRunnerPaths(options);
        return new LiveRunnerTooling(appHostPath, cliPath);
    }

    /// <summary>Resolves verified AppHost and CLI paths according to mode, explicit override, and version/commit compatibility.</summary>
    internal static (string AppHostPath, string CliPath) ResolveLiveRunnerPaths(LiveRunnerResolutionOptions options)
    {
        Func<string, string?> readVersion = options.ReadProductVersion
            ?? (path => FileVersionInfo.GetVersionInfo(path).ProductVersion);

        if (!string.IsNullOrWhiteSpace(options.ConfiguredAppHost))
        {
            string fullAppHost = Path.GetFullPath(options.ConfiguredAppHost);
            if (!File.Exists(fullAppHost))
            {
                throw new InvalidOperationException($"HEXALITH_G4_APPHOST points to a missing AppHost binary: '{fullAppHost}'.");
            }

            List<(string Cli, bool IsSource)> pairedClis = PairedCliCandidates(fullAppHost);
            List<string> rejections = [];
            bool foundAnyPairedCli = false;
            foreach ((string pairedCli, bool isSource) in pairedClis)
            {
                if (!File.Exists(pairedCli))
                {
                    continue;
                }

                foundAnyPairedCli = true;
                if (IsCompatiblePair(fullAppHost, pairedCli, isSource, options, readVersion, out string? mismatch))
                {
                    return (fullAppHost, Path.GetFullPath(pairedCli));
                }

                rejections.Add($"'{Path.GetFullPath(pairedCli)}' ({mismatch})");
            }

            if (!foundAnyPairedCli)
            {
                throw new InvalidOperationException(
                    $"HEXALITH_G4_APPHOST ('{fullAppHost}') has no paired Hexalith.Builds.Module.Cli.dll.");
            }

            throw new InvalidOperationException(
                $"HEXALITH_G4_APPHOST ('{fullAppHost}') is incompatible with loaded Hexalith.Builds.Tooling ('{options.LoadedToolingVersion ?? "unavailable"}'): {string.Join("; ", rejections)}.");
        }

        List<(string AppHost, string Cli, bool IsSource)> candidates = [];
        if (!string.IsNullOrWhiteSpace(options.PublishedToolRoot))
        {
            candidates.Add((
                Path.Combine(options.PublishedToolRoot, "g4-host", "Hexalith.Builds.Module.AppHost.dll"),
                Path.Combine(options.PublishedToolRoot, "Hexalith.Builds.Module.Cli.dll"),
                false));
        }

        if (options.SourceMode)
        {
            candidates.Add((
                SourceAppHostPathForRoot(options.BuildsRoot, options.Framework),
                SourceCliPathForRoot(options.BuildsRoot, options.Framework),
                true));
        }

        if (!string.IsNullOrWhiteSpace(options.ToolingDirectory))
        {
            candidates.Add((
                Path.Combine(options.ToolingDirectory, "g4-host", "Hexalith.Builds.Module.AppHost.dll"),
                Path.Combine(options.ToolingDirectory, "Hexalith.Builds.Module.Cli.dll"),
                false));
        }

        if (!string.IsNullOrWhiteSpace(options.PackageRoot))
        {
            string nugetToolRoot = Path.Combine(options.PackageRoot, "hexalith.builds.module.cli", options.ToolVersion, "tools", options.Framework, "any");
            candidates.Add((
                Path.Combine(nugetToolRoot, "g4-host", "Hexalith.Builds.Module.AppHost.dll"),
                Path.Combine(nugetToolRoot, "Hexalith.Builds.Module.Cli.dll"),
                false));
        }

        List<string> candidateRejections = [];
        foreach ((string candidateAppHost, string candidateCli, bool isSource) in candidates)
        {
            if (!File.Exists(candidateAppHost) || !File.Exists(candidateCli))
            {
                continue;
            }

            if (IsCompatiblePair(candidateAppHost, candidateCli, isSource, options, readVersion, out string? mismatch))
            {
                return (Path.GetFullPath(candidateAppHost), Path.GetFullPath(candidateCli));
            }

            candidateRejections.Add($"'{Path.GetFullPath(candidateAppHost)}' ({mismatch})");
        }

        string rejectionDetail = candidateRejections.Count > 0
            ? " Rejected candidates: " + string.Join("; ", candidateRejections) + "."
            : string.Empty;
        throw new InvalidOperationException(
            $"Live Builds runner binaries compatible with loaded Hexalith.Builds.Tooling ('{options.LoadedToolingVersion ?? "unavailable"}') are unavailable for framework '{options.Framework}'. Supply a prepared published tool root (-p:HexalithBuildsPublishedToolRoot), restore Hexalith.Builds.Module.Cli/{options.ToolVersion}, or (in Debug source mode) build matching Hexalith.Builds.Module.AppHost and Hexalith.Builds.Module.Cli binaries.{rejectionDetail}");
    }

    /// <summary>Follow the actual loaded Builds generation for current and retained source-host checks.</summary>
    internal static string SourceAppHostPath(string platformRoot)
        => SourceAppHostPathForRoot(PlatformTestRepository.ReferenceRoot(platformRoot, "Hexalith.Builds"), TargetFramework());

    private static string SourceAppHostPathForRoot(string buildsRoot, string framework) =>
        Path.Combine(buildsRoot, "src", "hosts", "Hexalith.Builds.Module.AppHost", "bin", "Debug", framework, "Hexalith.Builds.Module.AppHost.dll");

    private static string SourceCliPathForRoot(string buildsRoot, string framework) =>
        Path.Combine(buildsRoot, "src", "libraries", "Hexalith.Builds.Module.Cli", "bin", "Debug", framework, "Hexalith.Builds.Module.Cli.dll");

    private static List<(string Cli, bool IsSource)> PairedCliCandidates(string fullAppHost)
    {
        List<(string Cli, bool IsSource)> paired = [];
        string? appHostDir = Path.GetDirectoryName(fullAppHost);
        if (!string.IsNullOrWhiteSpace(appHostDir))
        {
            if (string.Equals(Path.GetFileName(appHostDir), "g4-host", StringComparison.OrdinalIgnoreCase)
                && Path.GetDirectoryName(appHostDir) is { Length: > 0 } parentDir)
            {
                paired.Add((Path.Combine(parentDir, "Hexalith.Builds.Module.Cli.dll"), false));
            }

            paired.Add((Path.Combine(appHostDir, "Hexalith.Builds.Module.Cli.dll"), false));
        }

        if (TryPairedSourceCliPath(fullAppHost) is string sourceCli)
        {
            paired.Add((sourceCli, true));
        }

        return paired;
    }

    private static string? TryPairedSourceCliPath(string fullAppHost)
    {
        DirectoryInfo? tfmDir = Directory.GetParent(fullAppHost);
        DirectoryInfo? configDir = tfmDir?.Parent;
        DirectoryInfo? binDir = configDir?.Parent;
        DirectoryInfo? hostProjectDir = binDir?.Parent;
        DirectoryInfo? hostsDir = hostProjectDir?.Parent;
        DirectoryInfo? srcDir = hostsDir?.Parent;
        if (tfmDir is null || configDir is null || binDir is null || hostProjectDir is null || hostsDir is null || srcDir is null)
        {
            return null;
        }

        if (!string.Equals(binDir.Name, "bin", StringComparison.OrdinalIgnoreCase)
            || !string.Equals(hostProjectDir.Name, "Hexalith.Builds.Module.AppHost", StringComparison.OrdinalIgnoreCase)
            || !string.Equals(hostsDir.Name, "hosts", StringComparison.OrdinalIgnoreCase)
            || !string.Equals(srcDir.Name, "src", StringComparison.OrdinalIgnoreCase))
        {
            return null;
        }

        return Path.Combine(srcDir.FullName, "libraries", "Hexalith.Builds.Module.Cli", "bin", configDir.Name, tfmDir.Name, "Hexalith.Builds.Module.Cli.dll");
    }

    private static bool IsCompatiblePair(
        string appHostPath,
        string cliPath,
        bool isSourceCandidate,
        LiveRunnerResolutionOptions options,
        Func<string, string?> readVersion,
        out string? mismatchReason)
    {
        string? appHostVersion = readVersion(appHostPath);
        string? cliVersion = readVersion(cliPath);
        if (string.IsNullOrWhiteSpace(appHostVersion) || string.IsNullOrWhiteSpace(cliVersion))
        {
            mismatchReason = $"missing version metadata (AppHost '{appHostVersion}', Cli '{cliVersion}')";
            return false;
        }

        bool loadedToolingIsPublished = PlatformPartiesValidationContext.IsPublishedPair(
            options.LoadedToolingVersion,
            options.LoadedToolingVersion,
            options.ToolVersionRange);

        if (loadedToolingIsPublished)
        {
            if (isSourceCandidate)
            {
                mismatchReason = $"source candidate cannot be paired with published Tooling '{options.LoadedToolingVersion}'";
                return false;
            }

            string? appHostRefusal = PlatformPartiesValidationContext.PairRefusal(appHostVersion, options.LoadedToolingVersion, options.ToolVersionRange);
            if (appHostRefusal is not null)
            {
                mismatchReason = appHostRefusal;
                return false;
            }

            string? cliRefusal = PlatformPartiesValidationContext.PairRefusal(cliVersion, options.LoadedToolingVersion, options.ToolVersionRange);
            if (cliRefusal is not null)
            {
                mismatchReason = cliRefusal.Replace("AppHost", "Cli", StringComparison.Ordinal);
                return false;
            }

            mismatchReason = null;
            return true;
        }

        if (!TryExtractCommit(options.LoadedToolingVersion, out string? toolingCommit))
        {
            mismatchReason = $"loaded Tooling version '{options.LoadedToolingVersion}' has no Git commit identity";
            return false;
        }

        if (isSourceCandidate)
        {
            if (!options.SourceMode)
            {
                mismatchReason = "source runner binaries are not permitted outside source mode";
                return false;
            }

            if (!TryExtractCommit(appHostVersion, out string? appHostCommit)
                || !TryExtractCommit(cliVersion, out string? cliCommit)
                || !string.Equals(appHostCommit, toolingCommit, StringComparison.OrdinalIgnoreCase)
                || !string.Equals(cliCommit, toolingCommit, StringComparison.OrdinalIgnoreCase))
            {
                mismatchReason = $"source pair commit mismatch (AppHost '{appHostVersion}', Cli '{cliVersion}', Tooling '{options.LoadedToolingVersion}')";
                return false;
            }

            mismatchReason = null;
            return true;
        }

        string? publishedPairRefusal = PlatformPartiesValidationContext.PairRefusal(appHostVersion, cliVersion, options.ToolVersionRange);
        if (publishedPairRefusal is not null)
        {
            mismatchReason = publishedPairRefusal.Replace("Tooling", "Cli", StringComparison.Ordinal);
            return false;
        }

        if (!TryExtractCommit(appHostVersion, out string? publishedCommit)
            || !string.Equals(publishedCommit, toolingCommit, StringComparison.OrdinalIgnoreCase))
        {
            mismatchReason = $"published pair '{appHostVersion}' does not match loaded Tooling commit '{toolingCommit}'";
            return false;
        }

        mismatchReason = null;
        return true;
    }

    private static bool TryExtractCommit(string? informationalVersion, [System.Diagnostics.CodeAnalysis.NotNullWhen(true)] out string? commit)
    {
        commit = null;
        if (string.IsNullOrWhiteSpace(informationalVersion))
        {
            return false;
        }

        int separator = informationalVersion.IndexOf('+', StringComparison.Ordinal);
        if (separator < 0)
        {
            return false;
        }

        string candidate = informationalVersion[(separator + 1)..].Trim();
        if (candidate.Length is not (40 or 64) || !candidate.All(Uri.IsHexDigit))
        {
            return false;
        }

        commit = candidate;
        return true;
    }

    private static string TargetFramework() => typeof(CompositionEngine).Assembly
        .GetCustomAttribute<System.Runtime.Versioning.TargetFrameworkAttribute>()?.FrameworkName switch
    {
        ".NETCoreApp,Version=v10.0" => "net10.0",
        ".NETCoreApp,Version=v11.0" => "net11.0",
        _ => throw Refusal(),
    };

    private static string? Metadata(Assembly assembly, string key) => assembly
        .GetCustomAttributes<AssemblyMetadataAttribute>()
        .SingleOrDefault(attribute => string.Equals(attribute.Key, key, StringComparison.Ordinal))?.Value;

    private const string _oldHosting = "7ede5667cdfe3ae9fa91cc71ccd8ba1cbd4a96236c73706ba1562eab6549b06d";
    private const string _patchedHosting = "4833f3e80792a88d5b1ebd55366a3362776e8ca1513b8e7e8bb24834f38d5c98";
    private const string _patchedArchive = "57a52672d4ec2793d2cf1fe05c313cbb373c926ad133cad31c75ea0189dbc8cd";
    private const string _patchedSource = "b33d222049f1ecc3bc7257ec07b622fe550b2580";

    /// <summary>Keeps the signed AppHost/Tooling pair and every original file unchanged while a private copy loads the measured Aspire security patch.</summary>
    internal static (string Host, Action Verify) Prepare(string originalHost, string workspace, string packageRoot)
    {
        string originalRoot = Path.GetDirectoryName(originalHost)!;
        string tooling = Path.Combine(originalRoot, "Hexalith.Builds.Tooling.dll");
        if (!IsPinnedPair(originalHost, tooling)) throw Refusal();
        string originalHosting = Path.Combine(originalRoot, "Aspire.Hosting.dll");
        string originalHostingHash = Hash(originalHosting);
        const string HostingMember = "g4-host/Aspire.Hosting.dll";
        string toolRoot = Path.GetDirectoryName(originalRoot)!;
        string modelHosting = typeof(Aspire.Hosting.IDistributedApplicationBuilder).Assembly.Location;
        string lockedHosting = PlatformTestPins.LockedArchiveMemberHash(toolRoot, HostingMember);
        if (originalHostingHash == lockedHosting && originalHostingHash == Hash(modelHosting))
        {
            void VerifyOriginal()
            {
                if (!IsPinnedPair(originalHost, tooling) || Hash(originalHosting) != lockedHosting
                    || Hash(modelHosting) != lockedHosting
                    || Hash(originalHost) != PlatformTestPins.LockedArchiveMemberHash(toolRoot, "g4-host/Hexalith.Builds.Module.AppHost.dll")
                    || Hash(tooling) != PlatformTestPins.LockedArchiveMemberHash(toolRoot, "g4-host/Hexalith.Builds.Tooling.dll")) throw Refusal();
            }
            VerifyOriginal();
            return (originalHost, VerifyOriginal);
        }
        if (originalHostingHash != _oldHosting || AssemblyName.GetAssemblyName(originalHosting).Version != new Version(13, 6, 4, 0)) throw Refusal();
        string archive = Path.Combine(packageRoot, "aspire.hosting", "13.6.5", "aspire.hosting.13.6.5.nupkg");
        if (Hash(archive) != _patchedArchive) throw Refusal();
        var signature = CompositionProcess.RunAsync(CompositionProcess.CreateStartInfo("dotnet", ["nuget", "verify", archive, "--all"], workspace, null),
            TimeSpan.FromSeconds(30), TestContext.Current.CancellationToken).GetAwaiter().GetResult();
        File.WriteAllText(Path.Combine(workspace, "validation-runtime-signature.log"), signature.Output + signature.ErrorOutput);
        if (signature.ExitCode != 0 || signature.TimedOut || signature.OutputTruncated) throw Refusal();
        byte[] patched;
        using (ZipArchive package = ZipFile.OpenRead(archive))
        {
            using Stream specification = package.GetEntry("Aspire.Hosting.nuspec")?.Open() ?? throw Refusal();
            XElement metadata = XDocument.Load(specification).Descendants().Single(element => element.Name.LocalName == "metadata");
            XElement repository = metadata.Elements().Single(element => element.Name.LocalName == "repository");
            if (metadata.Elements().Single(element => element.Name.LocalName == "id").Value != "Aspire.Hosting"
                || metadata.Elements().Single(element => element.Name.LocalName == "version").Value != "13.6.5"
                || (string?)repository.Attribute("url") != "https://github.com/microsoft/aspire"
                || (string?)repository.Attribute("commit") != _patchedSource) throw Refusal();
            using Stream body = package.GetEntry("lib/net8.0/Aspire.Hosting.dll")?.Open() ?? throw Refusal();
            using MemoryStream bytes = new();
            body.CopyTo(bytes);
            patched = bytes.ToArray();
            if (Convert.ToHexStringLower(SHA256.HashData(patched)) != _patchedHosting) throw Refusal();
        }
        if (Hash(modelHosting) != _patchedHosting) throw Refusal();
        Dictionary<string, string> original = Files(originalRoot);
        string archiveDirectory = Path.GetFullPath(Path.Combine(originalRoot, "..", "..", "..", "..", ".."));
        string[] publishedArchives = Directory.GetFiles(archiveDirectory, "hexalith.builds.module.cli.*.nupkg");
        if (publishedArchives.Length != 1) throw Refusal();
        string publishedArchive = publishedArchives[0];
        string publishedArchiveHash = Hash(publishedArchive);
        var publishedSignature = CompositionProcess.RunAsync(CompositionProcess.CreateStartInfo("dotnet", ["nuget", "verify", publishedArchive, "--all"], workspace, null),
            TimeSpan.FromSeconds(30), TestContext.Current.CancellationToken).GetAwaiter().GetResult();
        File.WriteAllText(Path.Combine(workspace, "validation-original-host-signature.log"), publishedSignature.Output + publishedSignature.ErrorOutput);
        if (publishedSignature.ExitCode != 0 || publishedSignature.TimedOut || publishedSignature.OutputTruncated) throw Refusal();
        Dictionary<string, string> signedOriginal = new(StringComparer.Ordinal);
        using (ZipArchive package = ZipFile.OpenRead(publishedArchive))
        {
            using Stream specification = package.GetEntry("Hexalith.Builds.Module.Cli.nuspec")?.Open() ?? throw Refusal();
            XElement metadata = XDocument.Load(specification).Descendants().Single(element => element.Name.LocalName == "metadata");
            XElement repository = metadata.Elements().Single(element => element.Name.LocalName == "repository");
            if (metadata.Elements().Single(element => element.Name.LocalName == "id").Value != "Hexalith.Builds.Module.Cli"
                || (string?)repository.Attribute("url") != "https://github.com/Hexalith/Hexalith.Builds") throw Refusal();
            // The archive is the pinned version; its member prefix is the extracted host's own location.
            if (metadata.Elements().Single(element => element.Name.LocalName == "version").Value != PlatformTestPins.ToolVersion) throw Refusal();
            string prefix = Path.GetRelativePath(Path.Combine(archiveDirectory, "published"), originalRoot).Replace(Path.DirectorySeparatorChar, '/') + "/";
            if (!prefix.StartsWith("tools/", StringComparison.Ordinal) || !prefix.EndsWith("/any/g4-host/", StringComparison.Ordinal)) throw Refusal();
            foreach (ZipArchiveEntry entry in package.Entries.Where(entry => entry.FullName.StartsWith(prefix, StringComparison.Ordinal) && !entry.FullName.EndsWith('/')))
            {
                string relative = entry.FullName[prefix.Length..].Replace('/', Path.DirectorySeparatorChar);
                using Stream body = entry.Open();
                signedOriginal.Add(relative, Convert.ToHexStringLower(SHA256.HashData(body)));
            }
        }
        if (!Equal(original, signedOriginal)) throw Refusal();
        string copy = Path.Combine(workspace, "validation-runtime-host");
        if (Directory.Exists(copy) || File.Exists(copy)) throw Refusal();
        CompositionWorkspace.CreatePrivateDirectory(copy);
        foreach (string relative in original.Keys)
        {
            string target = Path.Combine(copy, relative);
            Directory.CreateDirectory(Path.GetDirectoryName(target)!);
            File.Copy(Path.Combine(originalRoot, relative), target, overwrite: false);
        }
        string hosting = Path.Combine(copy, "Aspire.Hosting.dll");
        File.WriteAllBytes(hosting, patched);
        if (AssemblyName.GetAssemblyName(hosting).Version != new Version(13, 6, 5, 0)) throw Refusal();
        Dictionary<string, string> expected = new(original, StringComparer.Ordinal) { ["Aspire.Hosting.dll"] = _patchedHosting };
        string copiedHost = Path.Combine(copy, Path.GetFileName(originalHost));
        string receipt = Path.Combine(workspace, "validation-runtime-overlay.json");
        byte[] evidence = JsonSerializer.SerializeToUtf8Bytes(new
        {
            scope = "test-only signed validation entry with an authenticated security dependency overlay; exits before application Build/Run",
            candidateAcceptance = false, runtimeAcceptance = false, imageAcceptance = false,
            originalHost = new { path = originalHost, sha256 = original[Path.GetFileName(originalHost)] },
            originalTooling = new { path = tooling, sha256 = original["Hexalith.Builds.Tooling.dll"] },
            originalSignedArchiveSha256 = publishedArchiveHash,
            originalClosureSha256 = ClosureHash(original), validationClosureSha256 = ClosureHash(expected),
            changedFiles = new[] { "Aspire.Hosting.dll" }, fileCount = expected.Count,
            dependency = new { id = "Aspire.Hosting", version = "13.6.5", repository = "https://github.com/microsoft/aspire", sourceRevision = _patchedSource,
                url = "https://api.nuget.org/v3-flatcontainer/aspire.hosting/13.6.5/aspire.hosting.13.6.5.nupkg", archiveSha256 = _patchedArchive,
                originalSha256 = _oldHosting, patchedSha256 = _patchedHosting },
        });
        File.WriteAllBytes(receipt, evidence);
        void Verify()
        {
            if (!Equal(Files(originalRoot), original) || !Equal(Files(copy), expected)
                || !File.ReadAllBytes(receipt).AsSpan().SequenceEqual(evidence)
                || Hash(archive) != _patchedArchive || Hash(publishedArchive) != publishedArchiveHash || Hash(modelHosting) != _patchedHosting
                || !IsPinnedPair(copiedHost, Path.Combine(copy, "Hexalith.Builds.Tooling.dll"))) throw Refusal();
        }
        Verify();
        TestContext.Current.TestOutputHelper!.WriteLine(System.Text.Encoding.UTF8.GetString(evidence));
        return (copiedHost, Verify);
    }

    /// <summary>Applies Composition's own version rule to the pair on disk, with the range read from the pin files.</summary>
    private static bool IsPinnedPair(string host, string tooling)
    {
        // Hash refuses links and missing files before the version is read.
        _ = Hash(host);
        _ = Hash(tooling);
        return PlatformPartiesValidationContext.IsPublishedPair(FileVersionInfo.GetVersionInfo(host).ProductVersion,
            FileVersionInfo.GetVersionInfo(tooling).ProductVersion, PlatformTestPins.ToolVersionRange);
    }

    private static Dictionary<string, string> Files(string root)
    {
        Dictionary<string, string> result = new(StringComparer.Ordinal);
        Queue<string> directories = new();
        directories.Enqueue(root);
        while (directories.Count > 0)
        {
            string directory = directories.Dequeue();
            if (new DirectoryInfo(directory).LinkTarget is not null) throw Refusal();
            foreach (string path in Directory.EnumerateFileSystemEntries(directory))
            {
                if (Directory.Exists(path)) directories.Enqueue(path);
                else result.Add(Path.GetRelativePath(root, path), Hash(path));
            }
        }
        return result;
    }

    private static bool Equal(IReadOnlyDictionary<string, string> actual, IReadOnlyDictionary<string, string> expected)
        => actual.Count == expected.Count && expected.All(pair => actual.TryGetValue(pair.Key, out string? hash) && hash == pair.Value);
    private static string ClosureHash(IReadOnlyDictionary<string, string> files)
        => Convert.ToHexStringLower(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(files.OrderBy(pair => pair.Key, StringComparer.Ordinal).ToArray())));
    private static string Hash(string path)
    {
        FileInfo file = new(path);
        if (!file.Exists || file.LinkTarget is not null) throw Refusal();
        for (DirectoryInfo? directory = file.Directory; directory is not null; directory = directory.Parent)
            if (directory.LinkTarget is not null) throw Refusal();
        using FileStream stream = File.OpenRead(path);
        return Convert.ToHexStringLower(SHA256.HashData(stream));
    }
    private static InvalidDataException Refusal() => new("The test-only published validation runtime requires its signed, pinned-version entry/tooling pair and authenticated security dependency; unknown changes refuse.");
}
