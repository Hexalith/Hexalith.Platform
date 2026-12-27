namespace Hexalith.Platform.Composition;

using Hexalith.Builds.Tooling.Workspace;

/// <summary>The complete inputs selected before composing an environment.</summary>
public sealed record PlatformCompositionOptions
{
    /// <summary>Gets the pinned Platform checkout.</summary>
    public required string PlatformRoot { get; init; }
    /// <summary>Gets the single command-selected mapping.</summary>
    public required SourceMapping Mapping { get; init; }
    /// <summary>Gets an explicit local environment identity; runner plans always own their descriptor identity.</summary>
    public string? EnvironmentId { get; init; }
    /// <summary>Gets the positive generated routing-catalog generation.</summary>
    public long CatalogGeneration { get; init; } = 1;
    /// <summary>Gets optional canonical committed routing history, independently verified by EventStore before generation.</summary>
    public string? CommittedRoutingCatalogPath { get; init; }
    /// <summary>Gets the independently retained root digest of the supplied committed predecessor.</summary>
    public string? CommittedRoutingCatalogRootDigest { get; init; }
    /// <summary>Gets additional owner declarations, validated with the reference owners.</summary>
    public IReadOnlyList<string> DeclarationPaths { get; init; } = [];
    /// <summary>Gets the active v2 module, or null for the reference composition.</summary>
    public string? ActiveModule { get; init; }
    /// <summary>Gets the explicit additive reference owners requested for a fresh qualification run.</summary>
    public IReadOnlyList<string> QualificationOwners { get; init; } = [];
    /// <summary>Gets the nonserialized entry-point proof; ordinary Compose callers cannot supply one.</summary>
    [System.Text.Json.Serialization.JsonIgnore]
    internal PlatformCandidateProof? CandidateProof { get; init; }
    [System.Text.Json.Serialization.JsonIgnore]
    internal PlatformQualificationOwnerProof? QualificationOwnerProof { get; init; }
    /// <summary>Gets the separate nonserialized ordinary-Parties proof from the trusted key-bearing runner handoff.</summary>
    [System.Text.Json.Serialization.JsonIgnore]
    internal PlatformPartiesRunProof? PartiesRunProof { get; init; }

    [System.Text.Json.Serialization.JsonIgnore]
    internal PlatformCurrentOwnerProof? CurrentOwnerProof { get; init; }
    /// <summary>Gets the explicitly selected module class. Known reference technical owners need no override.</summary>
    public bool? DomainModule { get; init; }
    /// <summary>Gets the explicit Development/source-mode Timesheets host opt-in.</summary>
    public bool TimesheetsEnabled { get; init; }
    /// <summary>Gets whether a Development/source verification launch uses already built owner outputs.</summary>
    public bool UsePrebuiltProjects { get; init; }
    /// <summary>Gets project paths relative to their mapped repository, indexed by module/server.</summary>
    public IReadOnlyDictionary<string, string> Projects { get; init; } = PlatformServerBindings.ReferenceProjects;
    /// <summary>Gets released image repositories, indexed by module/server.</summary>
    public IReadOnlyDictionary<string, string> Images { get; init; } = PlatformServerBindings.ReferenceImages;
    /// <summary>Gets the full-key, server-scoped configuration binding overrides.</summary>
    public IReadOnlyDictionary<string, string> Configuration { get; init; } = new Dictionary<string, string>();
    /// <summary>Gets the runner-selected EventStoreHost seed project for package or declared source-suite composition.</summary>
    public string? EventStoreSeedProject { get; init; }
    /// <summary>Gets the shared local component directory.</summary>
    public string? ComponentsDirectory { get; init; }
    /// <summary>Gets a runner-owned run plan, when launched through Builds.</summary>
    public Hexalith.Builds.Tooling.Runtime.CompositionRunPlan? RunPlan { get; init; }
    internal PlatformFixturePackageQualification? FixturePackageProof { get; init; }
    /// <summary>Gets the nonserialized runner signing key used to derive selected-server JWT bindings in memory.</summary>
    [System.Text.Json.Serialization.JsonIgnore]
    internal string? RunnerSigningKey { get; init; }
    internal bool UseGeneratedRealm { get; init; }
    internal bool CompleteRunner { get; init; }
    /// <summary>Gets the selected local PostgreSQL retention profile; null preserves the default Redis composition.</summary>
    public PlatformRetentionProfile? RetentionProfile { get; init; }
    /// <summary>Gets the image-preflight process boundary, replaceable only by the composition tests.</summary>
    internal Func<System.Diagnostics.ProcessStartInfo, TimeSpan, CancellationToken, Task<Hexalith.Builds.Tooling.Runtime.CompositionProcessResult>> ImageProbeRunner { get; init; } = Hexalith.Builds.Tooling.Runtime.CompositionProcess.RunAsync;
    /// <summary>Gets whether direct local runs (without a runner plan) must preflight Dapr tools against the Builds catalog (selected native daprd when HEXALITH_DAPR_HOME is set, or ambient global Dapr CLI and daprd otherwise).</summary>
    [System.Text.Json.Serialization.JsonIgnore]
    internal bool ValidateAmbientDaprTools { get; init; }
    /// <summary>Gets an optional ambient Dapr home override, replaceable only by composition tests.</summary>
    [System.Text.Json.Serialization.JsonIgnore]
    internal string? AmbientDaprHome { get; init; }
    /// <summary>Gets the ambient Dapr preflight process boundary, replaceable only by composition tests.</summary>
    [System.Text.Json.Serialization.JsonIgnore]
    internal Func<System.Diagnostics.ProcessStartInfo, TimeSpan, CancellationToken, Task<Hexalith.Builds.Tooling.Runtime.CompositionProcessResult>> AmbientDaprProbeRunner { get; init; } = Hexalith.Builds.Tooling.Runtime.CompositionProcess.RunAsync;
    /// <summary>Gets the ambient Dapr file existence boundary, replaceable only by composition tests.</summary>
    [System.Text.Json.Serialization.JsonIgnore]
    internal Func<string, bool> AmbientDaprFileExists { get; init; } = File.Exists;
    /// <summary>Release tag commits for the catalog's owner versions, replaceable by isolated graph tests.</summary>
    internal IReadOnlyDictionary<string, string> ReleaseCommits { get; init; } = Hexalith.Builds.Tooling.Runtime.CompositionDeclarationOptions.DefaultReleaseCommits;
    /// <summary>Manifest hashes observed at the owner release tags; absent entries have no released v2 declaration.</summary>
    internal IReadOnlyDictionary<string, string> ReleaseSnapshotHashes { get; init; } = Hexalith.Builds.Tooling.Runtime.CompositionDeclarationOptions.DefaultReleaseSnapshotHashes;
}
