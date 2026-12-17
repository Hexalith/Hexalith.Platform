namespace Hexalith.Platform.Works.Runtime;

using System.Globalization;
using Microsoft.Extensions.Configuration;

/// <summary>Reasons why a Work-Tree Registry edge reservation is refused before appending <c>EdgeReserved</c>.</summary>
public enum WorksWorkTreeAdmissionFailure
{
    /// <summary>The edge reservation is admitted.</summary>
    None = 0,

    /// <summary>The tenant identifier is empty, malformed, or contains configuration delimiters.</summary>
    InvalidTenant = 1,

    /// <summary>The proposed work-tree depth is not a positive integer.</summary>
    InvalidDepth = 2,

    /// <summary>The current or requested edge count is invalid.</summary>
    InvalidEdgeCount = 3,

    /// <summary>The tenant has no configured topology quota policy (fail-closed).</summary>
    MissingTenantQuota = 4,

    /// <summary>The proposed depth exceeds the tenant's effective maximum depth.</summary>
    MaxDepthExceeded = 5,

    /// <summary>Admitting the reservation would exceed the tenant's topology quota.</summary>
    TopologyQuotaExceeded = 6,
}

/// <summary>Per-tenant Work-Tree Registry depth and topology quota limits.</summary>
/// <param name="TenantId">The tenant identifier; must not contain <c>__</c>, <c>:</c>, or whitespace.</param>
/// <param name="TopologyQuota">The required positive maximum number of reserved/attached topology edges for the tenant.</param>
/// <param name="MaxDepth">Optional per-tenant maximum tree depth override; falls back to <see cref="WorksWorkTreePolicy.DefaultMaxDepthLimit"/> when omitted.</param>
public sealed record WorksWorkTreeTenantPolicy(string TenantId, int TopologyQuota, int? MaxDepth = null);

/// <summary>Result of evaluating a Work-Tree Registry edge reservation against Platform tenant policy.</summary>
/// <param name="Allowed">Whether the edge reservation may proceed to <c>EdgeReserved</c>.</param>
/// <param name="Failure">The refusal classification when <paramref name="Allowed"/> is <see langword="false"/>.</param>
/// <param name="EffectiveMaxDepth">The effective maximum depth applied for this evaluation.</param>
/// <param name="TenantQuota">The configured tenant topology quota when present.</param>
/// <param name="Reason">A human-readable refusal explanation when denied.</param>
public sealed record WorksWorkTreeAdmissionDecision(
    bool Allowed,
    WorksWorkTreeAdmissionFailure Failure,
    int EffectiveMaxDepth,
    int? TenantQuota,
    string? Reason);

/// <summary>Platform-owned per-tenant depth and topology quota policy for the Work-Tree Registry.</summary>
public sealed class WorksWorkTreePolicy
{
    /// <summary>The default maximum tree depth when a tenant does not specify an override.</summary>
    public const int DefaultMaxDepth = 32;

    /// <summary>The Platform configuration section binding this policy.</summary>
    public const string ConfigurationSection = "Platform:Works:WorkTree";

    /// <summary>The projected Works runtime configuration section.</summary>
    public const string RuntimeConfigurationSection = "Works:WorkTree";

    /// <summary>The environment variable prefix projected onto Works hosts.</summary>
    public const string EnvironmentPrefix = "Works__WorkTree__";

    private readonly Dictionary<string, WorksWorkTreeTenantPolicy> _tenants;

    /// <summary>Initializes a validated Work-Tree Registry policy.</summary>
    /// <param name="defaultMaxDepthLimit">The default maximum tree depth (must be at least 1).</param>
    /// <param name="tenants">Optional per-tenant quota and depth policies.</param>
    public WorksWorkTreePolicy(int defaultMaxDepthLimit = DefaultMaxDepth, IEnumerable<WorksWorkTreeTenantPolicy>? tenants = null)
    {
        if (defaultMaxDepthLimit < 1)
        {
            throw new InvalidDataException("Platform:Works:WorkTree:DefaultMaxDepth must be a positive integer.");
        }

        DefaultMaxDepthLimit = defaultMaxDepthLimit;
        _tenants = new Dictionary<string, WorksWorkTreeTenantPolicy>(StringComparer.Ordinal);
        HashSet<string> seenCaseInsensitive = new(StringComparer.OrdinalIgnoreCase);

        if (tenants is not null)
        {
            foreach (WorksWorkTreeTenantPolicy tenant in tenants)
            {
                ArgumentNullException.ThrowIfNull(tenant);
                ValidateTenantId(tenant.TenantId);
                if (tenant.TopologyQuota < 1)
                {
                    throw new InvalidDataException($"Work-tree topology quota for tenant '{tenant.TenantId}' must be a positive integer.");
                }

                if (tenant.MaxDepth is int maxDepth && maxDepth < 1)
                {
                    throw new InvalidDataException($"Work-tree max depth for tenant '{tenant.TenantId}' must be a positive integer.");
                }

                if (!seenCaseInsensitive.Add(tenant.TenantId) || !_tenants.TryAdd(tenant.TenantId, tenant))
                {
                    throw new InvalidDataException($"Duplicate work-tree policy for tenant '{tenant.TenantId}' (case-insensitive tenant IDs must be unique).");
                }
            }
        }
    }

    /// <summary>Gets the default maximum tree depth applied when a tenant does not override <see cref="WorksWorkTreeTenantPolicy.MaxDepth"/>.</summary>
    public int DefaultMaxDepthLimit { get; }

    /// <summary>Gets the validated per-tenant policies keyed by tenant identifier.</summary>
    public IReadOnlyDictionary<string, WorksWorkTreeTenantPolicy> Tenants => _tenants;

    /// <summary>Checks whether a tenant identifier can round-trip losslessly through configuration and environment keys.</summary>
    /// <param name="tenantId">The candidate tenant identifier.</param>
    /// <returns><see langword="true"/> when valid; otherwise <see langword="false"/>.</returns>
    public static bool IsValidTenantId(string? tenantId)
    {
        if (string.IsNullOrWhiteSpace(tenantId))
        {
            return false;
        }

        if (!string.Equals(tenantId, tenantId.Trim(), StringComparison.Ordinal))
        {
            return false;
        }

        if (tenantId.Contains("__", StringComparison.Ordinal) || tenantId.Contains(':', StringComparison.Ordinal))
        {
            return false;
        }

        foreach (char ch in tenantId)
        {
            if (char.IsWhiteSpace(ch) || char.IsControl(ch))
            {
                return false;
            }
        }

        return true;
    }

    /// <summary>Loads and validates a <see cref="WorksWorkTreePolicy"/> from configuration, failing closed on invalid settings.</summary>
    /// <param name="configuration">The application configuration root.</param>
    /// <param name="sectionPath">The configuration section path (defaults to <see cref="ConfigurationSection"/>).</param>
    /// <returns>The validated <see cref="WorksWorkTreePolicy"/>.</returns>
    public static WorksWorkTreePolicy FromConfiguration(IConfiguration configuration, string sectionPath = ConfigurationSection)
    {
        ArgumentNullException.ThrowIfNull(configuration);
        ArgumentException.ThrowIfNullOrWhiteSpace(sectionPath);

        IConfigurationSection section = configuration.GetSection(sectionPath);
        foreach (IConfigurationSection topChild in section.GetChildren())
        {
            if (!string.Equals(topChild.Key, "DefaultMaxDepth", StringComparison.OrdinalIgnoreCase)
                && !string.Equals(topChild.Key, "Tenants", StringComparison.OrdinalIgnoreCase))
            {
                throw new InvalidDataException($"Unknown work-tree setting '{topChild.Key}' under '{sectionPath}'.");
            }
        }

        int defaultMaxDepth = DefaultMaxDepth;
        IConfigurationSection defaultMaxDepthSection = section.GetSection("DefaultMaxDepth");
        if (defaultMaxDepthSection.GetChildren().Any())
        {
            throw new InvalidDataException($"{sectionPath}:DefaultMaxDepth must be a scalar positive integer, not a nested section.");
        }

        string? rawDefaultMaxDepth = defaultMaxDepthSection.Value;
        if (rawDefaultMaxDepth is not null)
        {
            if (!TryParsePositiveInt(rawDefaultMaxDepth, out defaultMaxDepth))
            {
                throw new InvalidDataException($"{sectionPath}:DefaultMaxDepth must be a positive integer.");
            }
        }

        List<WorksWorkTreeTenantPolicy> tenants = [];
        IConfigurationSection tenantsSection = section.GetSection("Tenants");
        if (tenantsSection.Value is not null)
        {
            throw new InvalidDataException($"{sectionPath}:Tenants must be a section mapping tenant IDs, not a scalar value.");
        }

        foreach (IConfigurationSection tenantSection in tenantsSection.GetChildren())
        {
            string tenantId = tenantSection.Key;
            ValidateTenantId(tenantId);

            // Reject nested sub-sections caused by split delimiters (e.g. ':' or '__') or unexpected structures.
            foreach (IConfigurationSection child in tenantSection.GetChildren())
            {
                if (!string.Equals(child.Key, "TopologyQuota", StringComparison.OrdinalIgnoreCase)
                    && !string.Equals(child.Key, "MaxDepth", StringComparison.OrdinalIgnoreCase))
                {
                    throw new InvalidDataException($"Unknown work-tree setting '{child.Key}' for tenant '{tenantId}'.");
                }

                if (child.GetChildren().Any())
                {
                    throw new InvalidDataException($"{sectionPath}:Tenants:{tenantId}:{child.Key} must be a scalar positive integer, not a nested section.");
                }
            }

            string? rawQuota = tenantSection["TopologyQuota"];
            if (string.IsNullOrWhiteSpace(rawQuota) || !TryParsePositiveInt(rawQuota, out int topologyQuota))
            {
                throw new InvalidDataException($"{sectionPath}:Tenants:{tenantId}:TopologyQuota must be a positive integer.");
            }

            int? tenantMaxDepth = null;
            string? rawMaxDepth = tenantSection["MaxDepth"];
            if (rawMaxDepth is not null)
            {
                if (!TryParsePositiveInt(rawMaxDepth, out int parsedMaxDepth))
                {
                    throw new InvalidDataException($"{sectionPath}:Tenants:{tenantId}:MaxDepth must be a positive integer.");
                }

                tenantMaxDepth = parsedMaxDepth;
            }

            tenants.Add(new WorksWorkTreeTenantPolicy(tenantId, topologyQuota, tenantMaxDepth));
        }

        return new WorksWorkTreePolicy(defaultMaxDepth, tenants);
    }

    /// <summary>Evaluates whether an edge reservation may proceed before appending <c>EdgeReserved</c>.</summary>
    /// <param name="tenantId">The tenant owning the Registry partition.</param>
    /// <param name="proposedDepth">The proposed 1-based depth of the child edge.</param>
    /// <param name="currentEdgeCount">The tenant's current active/reserved edge count.</param>
    /// <param name="requestedEdges">The number of edges being reserved (defaults to 1).</param>
    /// <returns>An admission decision; fails closed whenever depth exceeds max or quota is missing or exhausted.</returns>
    public WorksWorkTreeAdmissionDecision EvaluateEdgeReservation(
        string? tenantId,
        int proposedDepth,
        int currentEdgeCount,
        int requestedEdges = 1)
    {
        if (!IsValidTenantId(tenantId))
        {
            return new WorksWorkTreeAdmissionDecision(
                Allowed: false,
                Failure: WorksWorkTreeAdmissionFailure.InvalidTenant,
                EffectiveMaxDepth: DefaultMaxDepthLimit,
                TenantQuota: null,
                Reason: "Tenant identifier is missing or contains forbidden configuration delimiters ('__' or ':').");
        }

        if (proposedDepth < 1)
        {
            return new WorksWorkTreeAdmissionDecision(
                Allowed: false,
                Failure: WorksWorkTreeAdmissionFailure.InvalidDepth,
                EffectiveMaxDepth: DefaultMaxDepthLimit,
                TenantQuota: _tenants.TryGetValue(tenantId!, out WorksWorkTreeTenantPolicy? existingForDepth)
                    ? existingForDepth.TopologyQuota
                    : null,
                Reason: "Proposed work-tree depth must be at least 1.");
        }

        if (currentEdgeCount < 0 || requestedEdges < 1)
        {
            return new WorksWorkTreeAdmissionDecision(
                Allowed: false,
                Failure: WorksWorkTreeAdmissionFailure.InvalidEdgeCount,
                EffectiveMaxDepth: DefaultMaxDepthLimit,
                TenantQuota: _tenants.TryGetValue(tenantId!, out WorksWorkTreeTenantPolicy? existingForCount)
                    ? existingForCount.TopologyQuota
                    : null,
                Reason: "Current edge count must be non-negative and requested edges must be positive.");
        }

        if (!_tenants.TryGetValue(tenantId!, out WorksWorkTreeTenantPolicy? tenantPolicy))
        {
            return new WorksWorkTreeAdmissionDecision(
                Allowed: false,
                Failure: WorksWorkTreeAdmissionFailure.MissingTenantQuota,
                EffectiveMaxDepth: DefaultMaxDepthLimit,
                TenantQuota: null,
                Reason: $"Tenant '{tenantId}' has no configured work-tree topology quota; refusing before EdgeReserved.");
        }

        int effectiveMaxDepth = tenantPolicy.MaxDepth ?? DefaultMaxDepthLimit;
        if (proposedDepth > effectiveMaxDepth)
        {
            return new WorksWorkTreeAdmissionDecision(
                Allowed: false,
                Failure: WorksWorkTreeAdmissionFailure.MaxDepthExceeded,
                EffectiveMaxDepth: effectiveMaxDepth,
                TenantQuota: tenantPolicy.TopologyQuota,
                Reason: $"Proposed depth {proposedDepth} exceeds tenant '{tenantId}' max depth {effectiveMaxDepth}; refusing before EdgeReserved.");
        }

        long projectedEdges = (long)currentEdgeCount + requestedEdges;
        if (projectedEdges > tenantPolicy.TopologyQuota)
        {
            return new WorksWorkTreeAdmissionDecision(
                Allowed: false,
                Failure: WorksWorkTreeAdmissionFailure.TopologyQuotaExceeded,
                EffectiveMaxDepth: effectiveMaxDepth,
                TenantQuota: tenantPolicy.TopologyQuota,
                Reason: $"Projected edges {projectedEdges} exceed tenant '{tenantId}' topology quota {tenantPolicy.TopologyQuota}; refusing before EdgeReserved.");
        }

        return new WorksWorkTreeAdmissionDecision(
            Allowed: true,
            Failure: WorksWorkTreeAdmissionFailure.None,
            EffectiveMaxDepth: effectiveMaxDepth,
            TenantQuota: tenantPolicy.TopologyQuota,
            Reason: null);
    }

    /// <summary>Projects this policy to <c>Works__WorkTree__*</c> environment variables for Works hosts.</summary>
    /// <returns>Ordered environment variable key/value pairs.</returns>
    public IReadOnlyList<(string Key, string Value)> ToWorksEnvironmentVariables()
    {
        var pairs = new List<(string Key, string Value)>
        {
            (EnvironmentPrefix + "DefaultMaxDepth", DefaultMaxDepthLimit.ToString(CultureInfo.InvariantCulture)),
        };

        foreach (WorksWorkTreeTenantPolicy tenant in _tenants.Values.OrderBy(static item => item.TenantId, StringComparer.Ordinal))
        {
            string tenantPrefix = EnvironmentPrefix + "Tenants__" + tenant.TenantId + "__";
            pairs.Add((tenantPrefix + "TopologyQuota", tenant.TopologyQuota.ToString(CultureInfo.InvariantCulture)));
            if (tenant.MaxDepth is int maxDepth)
            {
                pairs.Add((tenantPrefix + "MaxDepth", maxDepth.ToString(CultureInfo.InvariantCulture)));
            }
        }

        return pairs;
    }

    private static void ValidateTenantId(string? tenantId)
    {
        if (!IsValidTenantId(tenantId))
        {
            throw new InvalidDataException(
                "Work-tree tenant identifier must be a non-empty trimmed value without whitespace, control characters, '__', or ':'.");
        }
    }

    private static bool TryParsePositiveInt(string value, out int parsed)
    {
        if (string.Equals(value, value.Trim(), StringComparison.Ordinal)
            && int.TryParse(value, NumberStyles.None, CultureInfo.InvariantCulture, out parsed)
            && parsed >= 1)
        {
            return true;
        }

        parsed = 0;
        return false;
    }
}
