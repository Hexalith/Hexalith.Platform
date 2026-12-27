namespace Hexalith.Platform.Composition;

using System.Text.Json;
using Hexalith.Builds.Tooling.Manifest;
using Hexalith.Builds.Tooling.Workspace;

/// <summary>Resolves every executable and configuration binding before resources are added.</summary>
public static class PlatformServerBindings
{
    /// <summary>Gets the owner project paths; these are executable identities, not another source mapping.</summary>
    public static IReadOnlyDictionary<string, string> ReferenceProjects { get; } = new Dictionary<string, string>
    {
        ["parties/domain"] = "src/Hexalith.Parties/Hexalith.Parties.csproj",
        ["conversations/api"] = "src/Hexalith.Conversations.Api/Hexalith.Conversations.Api.csproj",
        ["conversations/domain"] = "src/Hexalith.Conversations.Server/Hexalith.Conversations.Server.csproj",
        ["eventstore/gateway"] = "src/Hexalith.EventStore/Hexalith.EventStore.csproj",
        ["folders/domain"] = "src/Hexalith.Folders.Server/Hexalith.Folders.Server.csproj",
        ["folders/workers"] = "src/Hexalith.Folders.Workers/Hexalith.Folders.Workers.csproj",
        ["projects/domain"] = "src/Hexalith.Projects.Server/Hexalith.Projects.Server.csproj",
        ["tenants/domain"] = "src/Hexalith.Tenants/Hexalith.Tenants.csproj",
        ["tenants/api"] = "src/Hexalith.Tenants.Api/Hexalith.Tenants.Api.csproj",
        ["memories/server"] = "src/Hexalith.Memories.Server/Hexalith.Memories.Server.csproj",
        ["memories/domain"] = "src/Hexalith.Memories.DomainService/Hexalith.Memories.DomainService.csproj",
        ["memories/clock"] = "src/Hexalith.Memories.AccessTelemetry.Clock/Hexalith.Memories.AccessTelemetry.Clock.csproj",
        ["memories/telemetry"] = "src/Hexalith.Memories.AccessTelemetry/Hexalith.Memories.AccessTelemetry.csproj",
    };
    /// <summary>Gets the released owner image identities, with versions resolved solely from Builds.</summary>
    public static IReadOnlyDictionary<string, string> ReferenceImages { get; } = new Dictionary<string, string>
    {
        ["parties/domain"] = "registry.hexalith.com/parties",
        ["folders/domain"] = "registry.hexalith.com/hexalith-folders-server",
        ["folders/workers"] = "registry.hexalith.com/hexalith-folders-workers",
        ["tenants/domain"] = "registry.hexalith.com/tenants",
        ["tenants/api"] = "registry.hexalith.com/tenants-api",
        ["memories/server"] = "registry.hexalith.com/memories",
        ["memories/domain"] = "registry.hexalith.com/memories-domain-service",
        ["memories/clock"] = "registry.hexalith.com/memories-access-telemetry-clock",
        ["memories/telemetry"] = "registry.hexalith.com/memories-access-telemetry",
    };

    // These are also dependencies of the bounded Projects topology. Projects itself is
    // an executable in that topology, and never uses the complete runner's Projects image.
    private static readonly IReadOnlyDictionary<string, string> _completeOwnerImages = new Dictionary<string, string>
    {
        ["conversations/api"] = "registry.hexalith.com/conversations-api",
        ["conversations/domain"] = "registry.hexalith.com/conversations",
        ["folders/domain"] = "registry.hexalith.com/hexalith-folders-server",
        ["folders/workers"] = "registry.hexalith.com/hexalith-folders-workers",
        ["projects/domain"] = "registry.hexalith.com/projects",
    };

    /// <summary>Gets the repository identity owning a declaration.</summary>
    public static string Repository(string module) => module switch
    {
        "eventstore" => "Hexalith.EventStore", "tenants" => "Hexalith.Tenants", "memories" => "Hexalith.Memories",
        "mcpcli" => "Hexalith.McpCli",
        _ => "Hexalith." + char.ToUpperInvariant(module[0]) + module[1..],
    };

    internal static (string Project, string Entry) CandidateService(SourceMapping mapping, string workspace, string identity, string? services)
    {
        string relative = ReferenceProjects.GetValueOrDefault(identity)
            ?? throw new InvalidDataException($"Candidate service '{identity}' has no owner project.");
        string id = Path.GetFileNameWithoutExtension(relative);
        string project = Path.Combine(mapping.Root, relative);
        string entry = Path.Combine(workspace, "candidate", "release", "bin", id, "release", id + ".dll");
        if (mapping.Mode != WorkspaceMode.Package || !mapping.HasGit || !mapping.ContainsProject(project)
            || services?.Split(';').Contains(relative, StringComparer.Ordinal) != true || !File.Exists(entry))
            throw new InvalidDataException($"Candidate service '{id}' requires its mapped Release entry.");
        return (project, entry);
    }

    /// <summary>Resolves all enabled servers, including their declared readiness and tasks.</summary>
    public static IReadOnlyList<PlatformServerBinding> Resolve(PlatformCompositionOptions options, IReadOnlyList<PlatformModuleDeclaration> declarations, PlatformDaprBindings? dapr = null)
    {
        ArgumentNullException.ThrowIfNull(options);
        ArgumentNullException.ThrowIfNull(declarations);
        foreach (PlatformModuleDeclaration module in declarations)
            if (PlatformDeclarationSet.Id(module.Declaration) == "timesheets" && !options.TimesheetsEnabled)
                throw Failure(module, "timesheets/host", "Platform:Timesheets:Enabled", "explicit Development/source opt-in is required");
        dapr ??= PlatformDaprBindings.Resolve(declarations);
        // Declared extension majors and duplicates are refused here, before any resource is added.
        IReadOnlyList<PlatformEventStoreExtensionBinding> extensions = PlatformEventStoreExtensionBindings.Resolve(options, declarations);
        List<PlatformServerBinding> result = [];
        Dictionary<string, string> secretValues = new(StringComparer.Ordinal);
        PlatformApplicationGraph graph = PlatformApplicationGraph.Resolve(declarations, dapr);
        IReadOnlyDictionary<string, string>? runnerConfiguration = options.RunnerSigningKey is { } signingKey
            ? PlatformAppModel.RunnerConfiguration(signingKey, options.UseGeneratedRealm, graph.Workloads.Select(workload => workload.Identity))
            : null;
        foreach (PlatformWorkload workload in graph.Workloads)
        {
            PlatformModuleDeclaration module = workload.Module;
            string id = PlatformDeclarationSet.Id(module.Declaration);
            string serverId = workload.ServerId;
            string identity = workload.Identity;
            string? project = null;
            string? image = null;
            string? releasedDigest = null;
            string? candidateEntry = null;
            SourceMappingEntry? source = options.Mapping.Entries.SingleOrDefault(e => e.Identity.Equals(Repository(id), StringComparison.OrdinalIgnoreCase));
            if (options.Mapping.Mode == WorkspaceMode.Source)
            {
                string? relative = options.Projects.GetValueOrDefault(identity);
                if (identity == "timesheets/host" && relative is null) relative = PlatformTimesheetsBinding.Project;
                if (source?.Origin != "source" || source.Path is null || relative is null)
                {
                    string expectedProject = relative is null ? string.Empty : $" at '{relative}'";
                    throw Failure(module, identity, "project", $"mapped source project is unavailable for '{Repository(id)}'{expectedProject}");
                }
                project = Path.GetFullPath(Path.Combine(source.Path, relative));
                bool privateRunnerGateway = identity == "eventstore/gateway" && options.RunPlan?.SelectedTest?.ModuleId == "parties";
                if (privateRunnerGateway)
                {
                    SourceMappingEntry builds = options.Mapping.Entries.SingleOrDefault(entry => entry.Identity == "Hexalith.Builds" && entry.Origin == "source")
                        ?? throw Failure(module, identity, "project", "the tool-selected Builds source identity is unavailable");
                    string expected = Path.Combine(builds.Path!, "src", "hosts", "Hexalith.Builds.Module.EventStoreHost", "Hexalith.Builds.Module.EventStoreHost.csproj");
                    project = options.EventStoreSeedProject ?? throw Failure(module, identity, "project", "the runner-owned source gateway seed is unavailable");
                    if (Path.GetFullPath(project) != Path.GetFullPath(expected)
                        || !(options.Mapping with { Entries = [builds], PlatformIdentity = null }).ContainsProject(project))
                        throw Failure(module, identity, project, "the source gateway seed differs from the tool-selected Builds host");
                }
                if (identity == "timesheets/host" && project != Path.GetFullPath(Path.Combine(source.Path, PlatformTimesheetsBinding.Project)))
                    throw Failure(module, identity, project, "only the actual mapped Timesheets host project is supported");
                // ContainsProject uses Builds' RepositoryPathResolver. Limit this validation view to
                // the selected owner so a link into another mapped repository cannot pass containment.
                if (!privateRunnerGateway && !(options.Mapping with { Entries = [source], PlatformIdentity = null }).ContainsProject(project))
                    throw Failure(module, identity, project, "mapped project is missing or physically outside its owner root");
            }
            else if (options.RunPlan is { CandidatePolicy: { } candidate } plan && plan.PlatformActiveModule == id
                && (identity != "eventstore/gateway" || extensions.Count == 0))
            {
                if (options.CandidateProof?.Matches(options) != true || id is "parties" or "projects" || candidate.Candidate.GetProperty("moduleId").GetString() != id
                    || options.Mapping.ActiveModule != Repository(id) || plan.SourceMapping?.ContentHash != options.Mapping.ContentHash
                    || candidate.RunId != plan.RunId || candidate.AttemptId != plan.AttemptId)
                    throw Failure(module, identity, "candidate", "candidate service selection is unavailable for this profile");
                var mapped = SourceMappingMaterializer.Environment(options.Mapping, plan.Workspace);
                (project, candidateEntry) = CandidateService(options.Mapping, plan.Workspace, identity, mapped.GetValueOrDefault("HEXALITH_CANDIDATE_SERVICES"));
            }
            else if (identity == "parties/domain" && options.PartiesRunProof is not null && PlatformCurrentOwnerProof.SelectsIntegration(options))
            {
                project = PlatformCurrentOwnerProof.OwnerProject(options);
            }
            else if (identity == "projects/domain" && PlatformPreparedNativeBuild.SelectsProjects(options.RunPlan))
            {
                project = PlatformPreparedNativeBuild.ProjectsProject(options);
            }
            else if (identity == "eventstore/gateway")
            {
                project = options.EventStoreSeedProject;
                if (project is null || !File.Exists(project)) throw Failure(module, identity, project ?? "EventStoreHost", "package-mode EventStoreHost seed is unavailable");
            }
            else
            {
                string? repository = options.Images.GetValueOrDefault(identity)
                    ?? (options.CompleteRunner || PlatformPreparedNativeBuild.SelectsProjects(options.RunPlan) ? _completeOwnerImages.GetValueOrDefault(identity) : null);
                if (string.IsNullOrWhiteSpace(repository))
                    throw Failure(module, identity, "image", $"released image is unavailable for '{Repository(id)}'");
                string version = Version(options, id, module.Source);
                image = repository + ":" + version;
                if (options.CompleteRunner || options.CandidateProof?.Matches(options) == true || PlatformPreparedNativeBuild.SelectsProjects(options.RunPlan))
                    releasedDigest = PlatformReleasedImages.RequireIntakeDigest(options, id, identity, repository, version);
            }
            PlatformEventStoreHostBinding? host = null;
            if (identity == "eventstore/gateway" && extensions.Count > 0)
            {
                // AD-13: one Platform-composed host, assembled from the selected EventStore server plus the declared packages.
                string composed = PlatformEventStoreExtensionBindings.HostProjectPath(options);
                if (project is null || !File.Exists(composed)) throw Failure(module, identity, composed, $"eventstore-extension-host-unavailable: the Platform-composed EventStore host is unavailable for extensions declared by module '{extensions[0].Module}'");
                host = new PlatformEventStoreHostBinding(project, extensions);
                project = composed;
            }
            Dictionary<string, string> environment = PlatformLocalProfile.Bind(options, module, serverId, secretValues, runnerConfiguration, dapr.HasMemoriesReadDeclaration);
            foreach (var pair in dapr.Environment(id, serverId)) environment[pair.Key] = pair.Value;
            // The Folders worker advertises its two inbound routes and dead letters in /dapr/subscribe.
            if (identity != "folders/workers") environment["Dapr__DeclarativeSubscriptions"] = "true";
            if (host is not null) PlatformEventStoreExtensionBindings.Bind(environment, options, host.Extensions, secretValues);
            IReadOnlyList<JsonElement> tasks = workload.Tasks;
            foreach (JsonElement task in tasks)
            {
                string executable = task.GetProperty("executable").GetString()!;
                string ownerRoot = Hexalith.Builds.Tooling.Runtime.CompositionDeclarationClosure.TaskRepositoryRoot(options.Mapping, module);
                if (!File.Exists(Path.Combine(ownerRoot, executable))) throw Failure(module, identity, "lifecycle.tasks.executable", $"task '{task.GetProperty("name").GetString()}' executable '{executable}' is unavailable");
            }
            result.Add(new PlatformServerBinding(module, serverId, workload.ResourceId, workload.AppId, project, image, workload.ReadinessEndpoint, environment, tasks) { EventStoreHost = host, ReleasedImageIndexDigest = releasedDigest, CandidateEntry = candidateEntry });
        }
        if (result.Count(s => s.ResourceId == "eventstore") > 1) throw new InvalidDataException("eventstore: identity.servers: exactly one gateway is permitted.");
        if (extensions.Count > 0 && !result.Any(s => s.EventStoreHost is not null))
            throw new InvalidDataException($"{extensions[0].Source}: {extensions[0].Module}: runtime.eventStoreExtensions: eventstore-extension-gateway-unavailable: the selected composition has no eventstore gateway to host the declared extensions.");
        PlatformLocalProfile.BindFolders(options.PlatformRoot, result);
        PlatformLocalProfile.BindProjects(result);
        if (options.TimesheetsEnabled) PlatformTimesheetsBinding.BindLocalAuthentication(result);
        return result;
    }

    private static InvalidDataException Failure(PlatformModuleDeclaration module, string identity, string field, string reason) => new($"{module.Source}: {identity}: {field}: {reason}.");
    internal static string Version(PlatformCompositionOptions options, string module, string source) =>
        PlatformDeclarationSet.DeclarationOptions(options).CatalogVersion(module, source);
}
