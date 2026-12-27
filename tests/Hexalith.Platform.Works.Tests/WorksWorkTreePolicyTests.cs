namespace Hexalith.Platform.Works.Tests;

using Hexalith.Platform.Works.Runtime;
using Microsoft.Extensions.Configuration;
using Shouldly;

/// <summary>Unit tests for Work-Tree per-tenant depth/quota policy and the 12 closed trusted-effect rules.</summary>
public sealed class WorksWorkTreePolicyTests
{
    /// <summary>Default max depth is 32 and configured tenants admit reservations within depth and quota bounds.</summary>
    [Fact]
    public void DefaultMaxDepthIs32AndAdmitsWithinConfiguredBounds()
    {
        WorksWorkTreePolicy policy = new(
            tenants:
            [
                new WorksWorkTreeTenantPolicy("tenant-a", TopologyQuota: 5),
                new WorksWorkTreeTenantPolicy("tenant-b", TopologyQuota: 3, MaxDepth: 8),
            ]);

        policy.DefaultMaxDepthLimit.ShouldBe(32);

        WorksWorkTreeAdmissionDecision okA = policy.EvaluateEdgeReservation("tenant-a", proposedDepth: 32, currentEdgeCount: 4);
        okA.Allowed.ShouldBeTrue();
        okA.Failure.ShouldBe(WorksWorkTreeAdmissionFailure.None);
        okA.EffectiveMaxDepth.ShouldBe(32);
        okA.TenantQuota.ShouldBe(5);

        WorksWorkTreeAdmissionDecision okB = policy.EvaluateEdgeReservation("tenant-b", proposedDepth: 8, currentEdgeCount: 2);
        okB.Allowed.ShouldBeTrue();
        okB.EffectiveMaxDepth.ShouldBe(8);
        okB.TenantQuota.ShouldBe(3);
    }

    /// <summary>Exceeding tenant max depth, missing tenant quota, or exhausting quota fails closed before EdgeReserved.</summary>
    [Fact]
    public void DepthAndQuotaViolationsFailClosedBeforeEdgeReserved()
    {
        WorksWorkTreePolicy policy = new(
            tenants:
            [
                new WorksWorkTreeTenantPolicy("tenant-a", TopologyQuota: 2),
                new WorksWorkTreeTenantPolicy("tenant-b", TopologyQuota: 10, MaxDepth: 4),
            ]);

        WorksWorkTreeAdmissionDecision depthDefaultExceeded = policy.EvaluateEdgeReservation("tenant-a", proposedDepth: 33, currentEdgeCount: 0);
        depthDefaultExceeded.Allowed.ShouldBeFalse();
        depthDefaultExceeded.Failure.ShouldBe(WorksWorkTreeAdmissionFailure.MaxDepthExceeded);
        depthDefaultExceeded.EffectiveMaxDepth.ShouldBe(32);

        WorksWorkTreeAdmissionDecision depthOverrideExceeded = policy.EvaluateEdgeReservation("tenant-b", proposedDepth: 5, currentEdgeCount: 0);
        depthOverrideExceeded.Allowed.ShouldBeFalse();
        depthOverrideExceeded.Failure.ShouldBe(WorksWorkTreeAdmissionFailure.MaxDepthExceeded);
        depthOverrideExceeded.EffectiveMaxDepth.ShouldBe(4);

        WorksWorkTreeAdmissionDecision missingQuota = policy.EvaluateEdgeReservation("tenant-unconfigured", proposedDepth: 1, currentEdgeCount: 0);
        missingQuota.Allowed.ShouldBeFalse();
        missingQuota.Failure.ShouldBe(WorksWorkTreeAdmissionFailure.MissingTenantQuota);
        missingQuota.TenantQuota.ShouldBeNull();

        WorksWorkTreeAdmissionDecision exhaustedQuota = policy.EvaluateEdgeReservation("tenant-a", proposedDepth: 1, currentEdgeCount: 2);
        exhaustedQuota.Allowed.ShouldBeFalse();
        exhaustedQuota.Failure.ShouldBe(WorksWorkTreeAdmissionFailure.TopologyQuotaExceeded);

        WorksWorkTreeAdmissionDecision overflowQuota = policy.EvaluateEdgeReservation("tenant-a", proposedDepth: 1, currentEdgeCount: int.MaxValue, requestedEdges: 1);
        overflowQuota.Allowed.ShouldBeFalse();
        overflowQuota.Failure.ShouldBe(WorksWorkTreeAdmissionFailure.TopologyQuotaExceeded);
    }

    /// <summary>Tenant IDs containing configuration delimiters ('__' or ':') or whitespace are rejected everywhere.</summary>
    [Theory]
    [InlineData("")]
    [InlineData(" ")]
    [InlineData(" tenant-a")]
    [InlineData("tenant-a ")]
    [InlineData("tenant__a")]
    [InlineData("tenant:a")]
    [InlineData("tenant\ta")]
    [InlineData("tenant\na")]
    public void TenantIdWithDelimitersOrWhitespaceIsRejected(string badTenantId)
    {
        WorksWorkTreePolicy.IsValidTenantId(badTenantId).ShouldBeFalse();
        Should.Throw<InvalidDataException>(() => new WorksWorkTreePolicy(tenants: [new WorksWorkTreeTenantPolicy(badTenantId, 10)]));

        WorksWorkTreePolicy policy = new(tenants: [new WorksWorkTreeTenantPolicy("tenant-a", 10)]);
        WorksWorkTreeAdmissionDecision decision = policy.EvaluateEdgeReservation(badTenantId, proposedDepth: 1, currentEdgeCount: 0);
        decision.Allowed.ShouldBeFalse();
        decision.Failure.ShouldBe(WorksWorkTreeAdmissionFailure.InvalidTenant);
    }

    /// <summary>Case-colliding tenant IDs are refused so case-insensitive config binding stays lossless.</summary>
    [Fact]
    public void CaseCollidingTenantIdsAreRejected()
    {
        Should.Throw<InvalidDataException>(() => new WorksWorkTreePolicy(
            tenants:
            [
                new WorksWorkTreeTenantPolicy("tenant-a", TopologyQuota: 10),
                new WorksWorkTreeTenantPolicy("Tenant-A", TopologyQuota: 20),
            ]));
    }

    /// <summary>Configuration binding rejects tenant keys containing '__' or ':' so env projection round-trips losslessly.</summary>
    [Theory]
    [InlineData("Platform:Works:WorkTree:Tenants:bad__tenant:TopologyQuota", "5")]
    [InlineData("Platform:Works:WorkTree:Tenants:bad:tenant:TopologyQuota", "5")]
    [InlineData("Platform:Works:WorkTree:Tenants:tenant-a:TopologyQuota", "0")]
    [InlineData("Platform:Works:WorkTree:Tenants:tenant-a:TopologyQuota", "-3")]
    [InlineData("Platform:Works:WorkTree:Tenants:tenant-a:MaxDepth", "0")]
    [InlineData("Platform:Works:WorkTree:DefaultMaxDepth", "0")]
    [InlineData("Platform:Works:WorkTree:DefaultMaxDepth", "not-an-int")]
    [InlineData("Platform:Works:WorkTree:UnknownTopLevel", "10")]
    [InlineData("Platform:Works:WorkTree:DefaultMaxDepth:Nested", "32")]
    [InlineData("Platform:Works:WorkTree:Tenants:tenant-a:TopologyQuota:Nested", "5")]
    [InlineData("Platform:Works:WorkTree:Tenants:tenant-a:MaxDepth:Nested", "8")]
    public void ConfigurationBindingFailsClosedOnInvalidPolicyInputs(string key, string value)
    {
        var values = new Dictionary<string, string?> { [key] = value };
        if (key == "Platform:Works:WorkTree:Tenants:tenant-a:MaxDepth:Nested")
        {
            values["Platform:Works:WorkTree:Tenants:tenant-a:TopologyQuota"] = "5";
        }

        IConfiguration configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(values)
            .Build();

        Should.Throw<InvalidDataException>(() => WorksWorkTreePolicy.FromConfiguration(configuration));
    }

    /// <summary>Environment variable projection round-trips losslessly back into WorksWorkTreePolicy.</summary>
    [Fact]
    public void EnvironmentProjectionRoundTripsLosslessly()
    {
        WorksWorkTreePolicy original = new(
            defaultMaxDepthLimit: 28,
            tenants:
            [
                new WorksWorkTreeTenantPolicy("tenant-a", TopologyQuota: 100, MaxDepth: 12),
                new WorksWorkTreeTenantPolicy("tenant-b", TopologyQuota: 25),
            ]);

        IReadOnlyList<(string Key, string Value)> envVars = original.ToWorksEnvironmentVariables();
        Dictionary<string, string?> configMap = envVars.ToDictionary(
            static pair => pair.Key.Replace("__", ":", StringComparison.Ordinal),
            static pair => (string?)pair.Value,
            StringComparer.Ordinal);

        IConfiguration runtimeConfiguration = new ConfigurationBuilder()
            .AddInMemoryCollection(configMap)
            .Build();

        WorksWorkTreePolicy roundTripped = WorksWorkTreePolicy.FromConfiguration(
            runtimeConfiguration,
            WorksWorkTreePolicy.RuntimeConfigurationSection);

        roundTripped.DefaultMaxDepthLimit.ShouldBe(28);
        roundTripped.Tenants.Count.ShouldBe(2);
        roundTripped.Tenants["tenant-a"].ShouldBe(new WorksWorkTreeTenantPolicy("tenant-a", 100, 12));
        roundTripped.Tenants["tenant-b"].ShouldBe(new WorksWorkTreeTenantPolicy("tenant-b", 25, null));
    }

    /// <summary>The trusted-effect authority policy contains exactly the 12 closed Works and Registry rules.</summary>
    [Fact]
    public void TrustedEffectPolicyDeclaresExactlyTwelveClosedRulesAndDeniesAllOthers()
    {
        WorksTrustedEffectPolicy.Rules.Count.ShouldBe(12);

        WorksTrustedEffectRule[] expected =
        [
            new("works", "works.date-resume", "work", "ResumeWorkItem"),
            new("works", "works.expiry", "work", "ExpireWorkItem"),
            new("works", "works.cascade-cancel", "work", "CancelWorkItem"),
            new("works", "works.cascade-expire", "work", "ExpireWorkItem"),
            new("works", "works.child-completion-resume", "work", "ResumeWorkItem"),
            new("works", "works.registry-child-create", "work", "CreateWorkItem"),
            new("works", "works.registry-reserve", "work-tree", "ReserveWorkTreeEdge"),
            new("works", "works.registry-authorize", "work-tree", "AuthorizeChildCreation"),
            new("works", "works.registry-attach", "work-tree", "AttachWorkTreeEdge"),
            new("works", "works.registry-bookkeeping", "work", "SpawnChild"),
            new("works", "works.registry-admit", "work", "AdmitChild"),
            new("works", "works.registry-conflict", "work", "RecordChildConflict"),
        ];

        WorksTrustedEffectPolicy.Rules.ShouldBe(expected);

        foreach (WorksTrustedEffectRule rule in expected)
            WorksTrustedEffectPolicy.IsAllowed(rule.Workload, rule.Purpose, rule.TargetDomain, rule.CommandType).ShouldBeTrue();

        WorksTrustedEffectPolicy.IsAllowed("works-ha", "works.registry-admit", "work", "AdmitChild").ShouldBeFalse();
        WorksTrustedEffectPolicy.IsAllowed("works", "works.registry-reserve", "work", "AdmitChild").ShouldBeFalse();
        WorksTrustedEffectPolicy.IsAllowed("works", "works.registry-admit", "work-tree", "AdmitChild").ShouldBeFalse();
        WorksTrustedEffectPolicy.IsAllowed("works", "works.registry-admit", "work", "CreateWorkItem").ShouldBeFalse();
        WorksTrustedEffectPolicy.IsAllowed("works", "works.registry-admit", "work", "admitchild").ShouldBeFalse();

        // Wrong workload, wrong purpose, wrong target domain, wrong command type all fail closed.
        WorksTrustedEffectPolicy.IsAllowed("eventstore-admin", "works.registry-child-create", "work", "CreateWorkItem").ShouldBeFalse();
        WorksTrustedEffectPolicy.IsAllowed("rogue-workload", "works.registry-child-create", "work", "CreateWorkItem").ShouldBeFalse();
        WorksTrustedEffectPolicy.IsAllowed("works", "works.wrong-purpose", "work", "CreateWorkItem").ShouldBeFalse();
        WorksTrustedEffectPolicy.IsAllowed("works", "works.registry-child-create", "work-tree", "CreateWorkItem").ShouldBeFalse();
        WorksTrustedEffectPolicy.IsAllowed("works", "works.registry-child-create", "work", "DeleteWorkItem").ShouldBeFalse();
        WorksTrustedEffectPolicy.IsAllowed("works", "works.registry-reserve", "work", "ReserveWorkTreeEdge").ShouldBeFalse();
        WorksTrustedEffectPolicy.IsAllowed("works", "works.date-resume", "work", "CreateWorkItem").ShouldBeFalse();
    }
}
