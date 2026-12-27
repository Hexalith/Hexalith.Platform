namespace Hexalith.Platform.Works.Runtime;

using System.Globalization;

/// <summary>One closed workload, purpose, target-domain, and command-type authorization rule.</summary>
/// <param name="Workload">The attested calling workload app ID.</param>
/// <param name="Purpose">The signed delegated trusted-effect purpose.</param>
/// <param name="TargetDomain">The target domain name.</param>
/// <param name="CommandType">The approved command type discriminator.</param>
public sealed record WorksTrustedEffectRule(
    string Workload,
    string Purpose,
    string TargetDomain,
    string CommandType);

/// <summary>Closed trusted-effect authority policy composed by Platform for the Works and Work-Tree Registry topology.</summary>
public static class WorksTrustedEffectPolicy
{
    /// <summary>The attested Works/Reactor workload identifier.</summary>
    public const string WorksWorkload = "works";

    /// <summary>The Work item domain identifier.</summary>
    public const string WorkDomain = "work";

    /// <summary>The Work-Tree Registry domain identifier.</summary>
    public const string WorkTreeDomain = "work-tree";

    /// <summary>The tenant-scoped Work-Tree Registry aggregate identifier.</summary>
    public const string RegistryAggregateId = "registry";

    /// <summary>The version-one Work-Tree Registry trusted-effect family.</summary>
    public const string RegistryEffectKind = "works.registry.v1";

    /// <summary>The delegated purpose for date-based work item resume.</summary>
    public const string DateResumePurpose = "works.date-resume";

    /// <summary>The delegated purpose for work item expiry.</summary>
    public const string ExpiryPurpose = "works.expiry";

    /// <summary>The delegated purpose for cascade cancel.</summary>
    public const string CascadeCancelPurpose = "works.cascade-cancel";

    /// <summary>The delegated purpose for cascade expire.</summary>
    public const string CascadeExpirePurpose = "works.cascade-expire";

    /// <summary>The delegated purpose for child completion resume.</summary>
    public const string ChildCompletionResumePurpose = "works.child-completion-resume";

    /// <summary>The delegated purpose for Registry-authorized child creation.</summary>
    public const string RegistryChildCreatePurpose = "works.registry-child-create";

    /// <summary>The delegated purpose for AD-21 parent-to-registry edge reservation.</summary>
    public const string RegistryReservePurpose = "works.registry-reserve";

    /// <summary>The delegated purpose for AD-21 edge-reserved-to-authorize transition.</summary>
    public const string RegistryAuthorizePurpose = "works.registry-authorize";

    /// <summary>The delegated purpose for AD-21 child-created-to-attach transition.</summary>
    public const string RegistryAttachPurpose = "works.registry-attach";

    /// <summary>The delegated purpose for AD-21 edge-attached-to-parent bookkeeping.</summary>
    public const string RegistryBookkeepingPurpose = "works.registry-bookkeeping";

    /// <summary>The delegated purpose for admitting a committed child request at its parent.</summary>
    public const string RegistryAdmitPurpose = "works.registry-admit";

    /// <summary>Reports a committed request conflict to the original parent.</summary>
    public const string RegistryConflictPurpose = "works.registry-conflict";

    /// <summary>The EventStore environment variable prefix for trusted-effect authority rules.</summary>
    public const string EventStoreRulesEnvironmentPrefix = "EventStore__TrustedEffects__Authority__Rules__";

    /// <summary>The twelve closed Works and Work-Tree Registry trusted-effect rules.</summary>
    public static IReadOnlyList<WorksTrustedEffectRule> Rules { get; } =
    [
        new(WorksWorkload, DateResumePurpose, WorkDomain, "ResumeWorkItem"),
        new(WorksWorkload, ExpiryPurpose, WorkDomain, "ExpireWorkItem"),
        new(WorksWorkload, CascadeCancelPurpose, WorkDomain, "CancelWorkItem"),
        new(WorksWorkload, CascadeExpirePurpose, WorkDomain, "ExpireWorkItem"),
        new(WorksWorkload, ChildCompletionResumePurpose, WorkDomain, "ResumeWorkItem"),
        new(WorksWorkload, RegistryChildCreatePurpose, WorkDomain, "CreateWorkItem"),
        new(WorksWorkload, RegistryReservePurpose, WorkTreeDomain, "ReserveWorkTreeEdge"),
        new(WorksWorkload, RegistryAuthorizePurpose, WorkTreeDomain, "AuthorizeChildCreation"),
        new(WorksWorkload, RegistryAttachPurpose, WorkTreeDomain, "AttachWorkTreeEdge"),
        new(WorksWorkload, RegistryBookkeepingPurpose, WorkDomain, "SpawnChild"),
        new(WorksWorkload, RegistryAdmitPurpose, WorkDomain, "AdmitChild"),
        new(WorksWorkload, RegistryConflictPurpose, WorkDomain, "RecordChildConflict"),
    ];

    /// <summary>Required live owner intents for Registry admission through attachment.</summary>
    public static IEnumerable<(string Domain, string Command)> RegistryIntents =>
        Rules.Where(rule => rule.Purpose.StartsWith("works.registry-", StringComparison.Ordinal))
            .Select(rule => (rule.TargetDomain, rule.CommandType)).Append((WorkTreeDomain, "RequestChild"));

    /// <summary>Evaluates whether the exact workload, purpose, target domain, and command type tuple is allowed.</summary>
    /// <param name="workload">The attested calling workload.</param>
    /// <param name="purpose">The delegated purpose.</param>
    /// <param name="targetDomain">The target domain.</param>
    /// <param name="commandType">The submitted command type.</param>
    /// <returns><see langword="true"/> when the exact tuple matches one closed rule; otherwise <see langword="false"/>.</returns>
    public static bool IsAllowed(string? workload, string? purpose, string? targetDomain, string? commandType)
    {
        if (string.IsNullOrEmpty(workload)
            || string.IsNullOrEmpty(purpose)
            || string.IsNullOrEmpty(targetDomain)
            || string.IsNullOrEmpty(commandType))
        {
            return false;
        }

        foreach (WorksTrustedEffectRule rule in Rules)
        {
            if (string.Equals(rule.Workload, workload, StringComparison.Ordinal)
                && string.Equals(rule.Purpose, purpose, StringComparison.Ordinal)
                && string.Equals(rule.TargetDomain, targetDomain, StringComparison.Ordinal)
                && string.Equals(rule.CommandType, commandType, StringComparison.Ordinal))
            {
                return true;
            }
        }

        return false;
    }

    /// <summary>Projects the closed rules to EventStore configuration environment variables.</summary>
    /// <returns>Ordered environment variable key/value pairs for <c>EventStore:TrustedEffects:Authority:Rules</c>.</returns>
    public static IReadOnlyList<(string Key, string Value)> ToEventStoreEnvironmentVariables()
    {
        var pairs = new List<(string Key, string Value)>(Rules.Count * 4);
        for (int i = 0; i < Rules.Count; i++)
        {
            WorksTrustedEffectRule rule = Rules[i];
            string prefix = EventStoreRulesEnvironmentPrefix + i.ToString(CultureInfo.InvariantCulture) + "__";
            pairs.Add((prefix + "Workload", rule.Workload));
            pairs.Add((prefix + "Purpose", rule.Purpose));
            pairs.Add((prefix + "TargetDomain", rule.TargetDomain));
            pairs.Add((prefix + "CommandType", rule.CommandType));
        }

        return pairs;
    }
}
