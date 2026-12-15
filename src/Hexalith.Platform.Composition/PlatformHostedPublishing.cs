namespace Hexalith.Platform.Composition;

using System.Text.Json;
using System.Text.Json.Nodes;
using Aspire.Hosting;
using CommunityToolkit.Aspire.Hosting.Dapr;
using Hexalith.Builds.Tooling.Manifest;
using Hexalith.Builds.Tooling.Workspace;
using Microsoft.Extensions.Configuration;

/// <summary>Hosted selection and the native Aspire probe, independent of the Development profile.</summary>
public static class PlatformHostedPublishing
{
    /// <summary>Returns canonical chart inputs without binding local credentials, paths or providers.</summary>
    public static JsonElement Describe(PlatformApplicationGraph graph)
    {
        ArgumentNullException.ThrowIfNull(graph);
        foreach (var module in graph.Workloads.Select(workload => workload.Module).Distinct())
        {
            foreach (JsonElement provider in module.Declaration.GetProperty("integration").GetProperty("providers").EnumerateArray())
            {
                if (provider.GetProperty("tenancy").GetProperty("mode").GetString() != "per-environment")
                {
                    string moduleId = PlatformDeclarationSet.Id(module.Declaration);
                    string? providerName = provider.GetProperty("name").GetString();
                    throw new InvalidDataException($"{module.Source}: {moduleId}: integration.providers[{providerName}].tenancy.mode: hosted providers require per-environment tenancy (AD-8).");
                }
            }
        }

        JsonElement description = JsonSerializer.SerializeToElement(new
        {
            schema = "hexalith.platform.application-graph.v1",
            workloads = graph.Workloads.Select(w => new
            {
                identity = w.Identity, resourceId = w.ResourceId, appId = w.AppId, readiness = w.ReadinessEndpoint,
                environment = graph.Dapr.Environment(PlatformDeclarationSet.Id(w.Module.Declaration), w.ServerId),
                inputs = w.Module.Declaration.GetProperty("runtime").GetProperty("extensions").EnumerateArray()
                    .SelectMany(e => e.GetProperty("configurationInputs").EnumerateArray())
                    .Where(i => !graph.Dapr.IsPhaseB || !PlatformPhaseBState.IsStateSetting(i.GetProperty("key").GetString()!))
                    .Select(i => new
                    {
                        key = i.GetProperty("key").GetString(), source = i.GetProperty("source").GetString(), reference = i.GetProperty("reference").GetString(),
                    }).ToArray(),
                publicRoutes = w.Module.Declaration.GetProperty("surfaces").GetProperty("interfaces").EnumerateArray()
                    .Where(i => i.GetProperty("server").GetString() == w.ServerId && i.GetProperty("exposure").GetString() == "public")
                    .Select(i => i.GetProperty("routePrefix").GetString()).Distinct().ToArray(),
                // Namespace and trust are parameters in the chart. ACL operations come only from this helper.
                accessControl = graph.Dapr.AccessControl(w.AppId, "__APPLICATION_NAMESPACE__", "__TRUST_DOMAIN__"),
            }).ToArray(),
            capabilities = graph.Dapr.Capabilities, subscriptions = graph.Dapr.Subscriptions,
        });
        if (!graph.Dapr.IsPhaseB) return description;

        JsonObject candidate = JsonObject.Create(description)!;
        candidate["stateStoreProfile"] = PlatformPhaseBState.Profile;
        candidate["phaseBState"] = JsonNode.Parse(PlatformPhaseBState.Describe().GetRawText());
        return JsonSerializer.SerializeToElement(candidate);
    }

    /// <summary>Validates an explicit Phase B declaration set and projects it without starting Aspire or services.</summary>
    public static JsonElement DescribePhaseB(IEnumerable<string> declarationPaths) => Describe(ResolvePhaseB(declarationPaths));

    private static PlatformApplicationGraph ResolvePhaseB(IEnumerable<string> declarationPaths)
    {
        var result = PlatformManifestValidator.Validate(declarationPaths);
        if (result.Declarations is not { } declarations)
            throw new InvalidDataException("Invalid Phase B owner declaration set: " + string.Join(Environment.NewLine, result.Diagnostics));

        var selected = declarations.Select(declaration => PlatformDeclarationSet.Id(declaration.Declaration)).ToHashSet(StringComparer.Ordinal);
        foreach (var declaration in declarations)
        {
            foreach (var dependency in declaration.Declaration.GetProperty("identity").GetProperty("dependencies").EnumerateArray())
            {
                string owner = dependency.GetString()!;
                if (!selected.Contains(owner))
                    throw new InvalidDataException($"Phase B owner dependency '{owner}' is missing from the selected declarations.");
            }
        }
        return PlatformApplicationGraph.ResolvePhaseB(declarations);
    }

    /// <summary>Selects verified direct-revision roots supplied explicitly through the hosted environment.</summary>
    public static PlatformCompositionOptions ReferenceOptions(string root)
    {
        Dictionary<string, string> sourceRoots = new(StringComparer.Ordinal);
        foreach (string name in new[] { "EventStore", "Tenants", "Memories", "Parties" })
        {
            string? selected = Environment.GetEnvironmentVariable("HEXALITH_PLATFORM_HOSTED_" + name.ToUpperInvariant() + "_ROOT");
            if (string.IsNullOrWhiteSpace(selected))
            {
                throw new InvalidDataException($"HEXALITH_PLATFORM_HOSTED_{name.ToUpperInvariant()}_ROOT is required for the approved direct-revision graph.");
            }

            sourceRoots.Add(name, selected);
        }

        return ReferenceOptions(root, sourceRoots);
    }

    /// <summary>Selects the approved four-owner reference composition from verified direct-revision source roots.</summary>
    public static PlatformCompositionOptions ReferenceOptions(string root, IReadOnlyDictionary<string, string> sourceRoots)
    {
        IReadOnlyList<(string Name, string Root)> owners = PlatformHostedReferenceMapping.Verify(root, sourceRoots);
        string partiesRoot = owners.Single(owner => owner.Name == "Parties").Root;
        return new PlatformCompositionOptions
        {
            PlatformRoot = root,
            Mapping = new SourceMapping(WorkspaceMode.Source, root, "Hexalith.Platform", owners
                .Select(owner => new SourceMappingEntry("Hexalith." + owner.Name, "source", owner.Root)).ToArray(), false),
            ActiveModule = "parties",
            DeclarationPaths = [Path.Combine(partiesRoot, "module", "hexalith.module-manifest.v2.json")],
        };
    }

    /// <summary>Probes the pinned native integration. No publish/deploy operation is triggered here.</summary>
    public static void ComposeNativeProbe(IDistributedApplicationBuilder builder)
    {
        ArgumentNullException.ThrowIfNull(builder);
        // Aspire also uses publish mode for inspection and other pipeline commands.
        if (builder.ExecutionContext.IsRunMode || string.Equals(builder.Configuration["AppHost:Operation"], "inspect", StringComparison.OrdinalIgnoreCase))
            throw new InvalidOperationException("Hosted qualification is publish-only. Select an explicit publish operation.");
        if (builder.Configuration["Pipeline:Step"] is string step && step != "publish")
            throw new InvalidOperationException("Hosted qualification is publish-only. Only the publish pipeline step is allowed.");
        // An omitted step would otherwise execute the entire pipeline.
        builder.Configuration["Pipeline:Step"] = "publish";
        if (builder.Configuration.GetValue<bool>("Platform:Timesheets:Enabled") || builder.Configuration.GetValue<bool>("Platform:Works:Enabled") || builder.Configuration.GetValue<bool>("Platform:Agents:Enabled"))
            throw new InvalidDataException("Hosted reference publishing cannot combine local composition selections.");
        PlatformApplicationGraph graph = builder.Configuration["Platform:Hosted:StateStoreProfile"] switch
        {
            null or "" => ResolveReferenceProbe(builder),
            PlatformPhaseBState.Profile => ResolvePhaseB(builder.Configuration.GetSection("Platform:Hosted:DeclarationPaths").GetChildren()
                .Select(path => Path.GetFullPath(path.Value ?? string.Empty, builder.AppHostDirectory))),
            _ => throw new InvalidDataException("Unknown hosted state store profile."),
        };
        string graphPath = builder.Configuration["Platform:Hosted:GraphPath"] ?? throw new InvalidDataException("Platform:Hosted:GraphPath is required for the native probe.");
        File.WriteAllText(Path.GetFullPath(graphPath), Describe(graph).GetRawText() + Environment.NewLine);
        builder.AddKubernetesEnvironment("qualification").WithDashboard(false);
        foreach (PlatformWorkload workload in graph.Workloads)
        {
            // Deliberately use the native Dapr annotation rather than a second Kubernetes Dapr model.
            builder.AddContainer(workload.ResourceId, "qualification.invalid/" + workload.ResourceId + "@sha256:" + new string('a', 64))
                .WithHttpEndpoint(targetPort: 8080, name: "http")
                .WithDaprSidecar(new DaprSidecarOptions { AppId = workload.AppId, AppPort = 8080 });
        }
    }

    private static PlatformApplicationGraph ResolveReferenceProbe(IDistributedApplicationBuilder builder)
    {
        Dictionary<string, string> sourceRoots = new(StringComparer.Ordinal);
        foreach (string name in new[] { "EventStore", "Tenants", "Memories", "Parties" })
        {
            string? selected = builder.Configuration["Platform:Hosted:SourceRoots:" + name];
            if (string.IsNullOrWhiteSpace(selected))
            {
                throw new InvalidDataException($"Platform:Hosted:SourceRoots:{name} is required for the approved direct-revision graph.");
            }

            sourceRoots.Add(name, selected);
        }

        return PlatformApplicationGraph.Resolve(ReferenceOptions(builder.AppHostDirectory, sourceRoots));
    }
}
