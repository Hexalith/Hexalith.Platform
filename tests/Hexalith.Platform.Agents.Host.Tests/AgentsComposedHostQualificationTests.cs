namespace Hexalith.Platform.Agents.Host.Tests;

using System.Security.Claims;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Hexalith.Agents.Contracts.Agent;
using Hexalith.Agents.Contracts.Agent.Commands;
using Hexalith.Agents.Contracts.AgentInteraction.Queries;
using Hexalith.Agents.EventStore;
using Hexalith.Agents.Server.Composition;
using Hexalith.Agents.Server.Ports;
using Hexalith.Agents.UI.Composition;
using Hexalith.Agents.UI.Services.Gateways;
using Hexalith.EventStore.Authentication;
using Hexalith.EventStore.Authorization;
using Hexalith.EventStore.Contracts.Commands;
using Hexalith.EventStore.Contracts.Security;
using Hexalith.FrontComposer.Contracts.Registration;
using Hexalith.Platform.Agents.Host;
using Hexalith.Platform.Agents.UiHost;
using Hexalith.Platform.Composition;
using Hexalith.Platform.Custody;
using Microsoft.AspNetCore.Authorization;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using NSubstitute;
using Shouldly;

/// <summary>
/// Persisted composed-host qualification tests for EXT-HOST-1 covering ACL, tenant isolation,
/// outage, restart, restore, lost-ack, AD-30 replay/proof-reader, denial-spool/worker, FR-34,
/// immutable bundle verification, and FrontComposer UI host registration.
/// </summary>
public sealed class AgentsComposedHostQualificationTests
{
    [Fact]
    public async Task AclEnforcesExactTenantAndRoleAuthorityBeforeCommandAdmission()
    {
        using PersistedAgentsHostFixture fixture = new();
        IAgentDependencyAvailability availability = AvailableAll(fixture.Clock);
        DateTimeOffset now = fixture.Clock.GetUtcNow();

        IPlatformTenantAuthorityBackend tenantBackend = Substitute.For<IPlatformTenantAuthorityBackend>();
        tenantBackend.ReadCurrentAsync("tenant-a", false, Arg.Any<CancellationToken>())
            .Returns(_ => new TenantAuthorityEvidence(
                "tenant-a",
                "tenants",
                2,
                fixture.Clock.GetUtcNow(),
                fixture.Clock.GetUtcNow().AddMinutes(5),
                [
                    new TenantAuthorityEvent(1, "system", null, "TenantActive", true),
                    new TenantAuthorityEvent(2, "actor-admin", "party-admin", "Agents.Administrator", true),
                ],
                "system",
                "tenant-a"));

        IPlatformHumanActorBackend actorBackend = Substitute.For<IPlatformHumanActorBackend>();
        actorBackend.ReadCurrentAsync("tenant-a", "sub-admin", Arg.Any<CancellationToken>())
            .Returns(_ => new CurrentHumanActorEvidence("tenant-a", "sub-admin", "actor-admin", "party-admin", 1, 10, fixture.Clock.GetUtcNow(), fixture.Clock.GetUtcNow().AddMinutes(5)));

        IPlatformApproverEvidenceBackend approverBackend = Substitute.For<IPlatformApproverEvidenceBackend>();
        ApproverPolicySource roleSource = new(ApproverPolicySourceKind.TenantRole, null, "Agents.Approver");
        approverBackend.ReadCandidatesAsync("tenant-a", roleSource, "conv-1", Arg.Any<CancellationToken>())
            .Returns(_ =>
            [
                new CurrentApproverEvidence(
                    roleSource,
                    new CurrentHumanActorEvidence("tenant-a", "sub-approver", "actor-approver", "party-approver", 2, 12, fixture.Clock.GetUtcNow(), fixture.Clock.GetUtcNow().AddMinutes(5)),
                    "conv-1",
                    true),
            ]);
        approverBackend.ConfirmCurrentAsync("tenant-a", Arg.Any<IReadOnlyList<CurrentApproverEvidence>>(), Arg.Any<CancellationToken>())
            .Returns(true);

        PlatformCurrentTenantAuthoritySource tenantSource = new(tenantBackend, availability, fixture.Clock);
        PlatformCurrentHumanActorSource actorSource = new(actorBackend, availability, fixture.Clock);
        PlatformCurrentApproverEvidenceSource approverSource = new(approverBackend, availability, fixture.Clock);
        PlatformAgentInteractionAuditAuthority auditAuthority = new(
            tenantSource,
            actorSource,
            new UnavailablePlatformAuditAuthorizationBackend(),
            availability,
            fixture.Clock);

        // Authorized tenant admin passes and receives a time-bounded grant.
        TenantAuthorityEvidence? tenantEvidence = await tenantSource.ReadAsync("tenant-a", false, TestContext.Current.CancellationToken);
        tenantEvidence.ShouldNotBeNull();
        CurrentHumanActorEvidence? actorEvidence = await actorSource.ReadAsync("tenant-a", "sub-admin", TestContext.Current.CancellationToken);
        actorEvidence.ShouldNotBeNull();
        IReadOnlyList<CurrentApproverEvidence> candidates = await approverSource.ReadAsync("tenant-a", roleSource, "conv-1", TestContext.Current.CancellationToken);
        candidates.Count.ShouldBe(1);
        (await approverSource.ConfirmAsync("tenant-a", candidates, TestContext.Current.CancellationToken)).ShouldBeTrue();

        AgentInteractionAuditGrant? grant = await auditAuthority.AuthorizeAsync(
            new AgentAuditReadTarget("tenant-a", "sub-admin", "int-1", GetAgentInteractionStatusQuery.QueryType),
            TestContext.Current.CancellationToken);
        grant.ShouldNotBeNull();
        grant.Audience.ShouldBe(AgentAuditAudience.TenantOperations);
        grant.Validity.IsCurrent.ShouldBeTrue();

        // Cross-tenant or unknown subject fails closed with null.
        (await actorSource.ReadAsync("tenant-b", "sub-admin", TestContext.Current.CancellationToken)).ShouldBeNull();
        (await auditAuthority.AuthorizeAsync(
            new AgentAuditReadTarget("tenant-b", "sub-admin", "int-1", GetAgentInteractionStatusQuery.QueryType),
            TestContext.Current.CancellationToken)).ShouldBeNull();

        // After exclusive expiry, grant is no longer current and approver confirmation fails closed.
        fixture.Clock.Advance(TimeSpan.FromMinutes(6));
        grant.Validity.IsCurrent.ShouldBeFalse();
        (await approverSource.ConfirmAsync("tenant-a", candidates, TestContext.Current.CancellationToken)).ShouldBeFalse();
    }

    [Fact]
    public async Task AclRejectsUnadmittedOrTamperedProofAtEventStoreGateway()
    {
        using PersistedAgentsHostFixture fixture = new();
        (ServiceProvider provider, PersistedAgentsHostFixture.PersistedFileReplayRegistrar registrar, _) = BuildPrivateHostServices(fixture);
        await using (provider)
        {
            IAgentTrustedCommandAdmission admission = provider.GetRequiredService<IAgentTrustedCommandAdmission>();
            IAgentsTrustedCommandProofReader proofReader = provider.GetRequiredService<IAgentsTrustedCommandProofReader>();

            ServiceCollection gatewayServices = new();
            gatewayServices.AddPlatformAgentsEventStoreGateway("agents", proofReader);
            await using ServiceProvider gatewayProvider = gatewayServices.BuildServiceProvider();
            ITrustedCommandExtensionPolicy policy = gatewayProvider.GetServices<ITrustedCommandExtensionPolicy>().Single();

            (AgentCommandIntent intent, PlatformTrustedEnvelopeContext context) = await CreateSignedIntentAsync(fixture, "tenant-a", "agent-1", "msg-1");
            AgentCommandIntent admitted;
            using (AsyncLocalAgentsTrustedEnvelopeContextAccessor.Push(context))
            {
                admitted = await admission.AdmitAsync(intent, TestContext.Current.CancellationToken);
            }

            // Replay registration completed BEFORE SubmitCommandRequest was even constructed!
            registrar.RegisterAttempts.ShouldBe(1);
            admitted.Extensions.ShouldNotBeNull();
            admitted.Extensions.ContainsKey(PlatformAgentTrustedCommandAdmission.DeliveryNonceExtensionKey).ShouldBeTrue();
            admitted.Extensions.ContainsKey(PlatformAgentTrustedCommandAdmission.ProofIdExtensionKey).ShouldBeTrue();

            using JsonDocument payloadDoc = JsonDocument.Parse(admitted.Payload);
            SubmitCommandRequest command = new(
                admitted.MessageId,
                admitted.TenantId,
                admitted.Domain,
                admitted.AggregateId,
                admitted.CommandType,
                payloadDoc.RootElement.Clone(),
                admitted.CorrelationId,
                admitted.Extensions,
                admitted.MessageId);

            ClaimsPrincipal agentsPrincipal = DaprInternalPrincipal("agents");
            policy.Accepts(agentsPrincipal, command, AgentSetupTrustedExtensions.AgentAdministrator, "true").ShouldBeTrue();
            policy.Accepts(agentsPrincipal, command, PlatformAgentTrustedCommandAdmission.DeliveryNonceExtensionKey, admitted.Extensions[PlatformAgentTrustedCommandAdmission.DeliveryNonceExtensionKey]).ShouldBeTrue();

            // Gateway proof check NEVER registers replay again.
            registrar.RegisterAttempts.ShouldBe(1);

            // Wrong Dapr caller appId is rejected.
            policy.Accepts(DaprInternalPrincipal("tenants"), command, AgentSetupTrustedExtensions.AgentAdministrator, "true").ShouldBeFalse();

            // Mutated target tenant or forged proof-id is rejected.
            SubmitCommandRequest tamperedTenant = command with { Tenant = "tenant-b" };
            policy.Accepts(agentsPrincipal, tamperedTenant, AgentSetupTrustedExtensions.AgentAdministrator, "true").ShouldBeFalse();

            Dictionary<string, string> forgedExtensions = new(admitted.Extensions, StringComparer.Ordinal)
            {
                [PlatformAgentTrustedCommandAdmission.ProofIdExtensionKey] = new string('0', 64),
            };
            SubmitCommandRequest forgedCommand = command with { Extensions = forgedExtensions };
            policy.Accepts(agentsPrincipal, forgedCommand, AgentSetupTrustedExtensions.AgentAdministrator, "true").ShouldBeFalse();
        }
    }

    [Fact]
    public async Task AclFrontComposerUiHostRegistersDomainAndFiveFailClosedPolicies()
    {
        ConfigurationManager config = new();
        config["Agents:Ui:AgentId"] = "hexa-default";

        ServiceCollection services = new();
        services.AddLogging();
        services.AddPlatformAgentsUiServices(config);
        await using ServiceProvider provider = services.BuildServiceProvider();

        // FrontComposer registry discovers AgentsFrontComposerRegistration domain and all nav entries.
        IFrontComposerRegistry registry = provider.GetRequiredService<IFrontComposerRegistry>();
        registry.GetManifests().ShouldContain(domain => domain.Name == "Agents" && domain.BoundedContext == "agents");
        IReadOnlyList<FrontComposerNavEntry> navEntries = registry.GetNavEntries();
        navEntries.Where(entry => entry.BoundedContext == "agents").Count().ShouldBe(10);

        // Live setup & catalog gateways replace deferred placeholders when configured.
        using IServiceScope scope = provider.CreateScope();
        scope.ServiceProvider.GetRequiredService<IAgentSetupGateway>().ShouldBeOfType<AgentsClientSetupGateway>();
        scope.ServiceProvider.GetRequiredService<IProviderCatalogGateway>().ShouldBeOfType<AgentsClientProviderCatalogGateway>();

        // Every one of the 5 Agents.* authorization policies enforces authenticated exact role fail-closed.
        IAuthorizationService auth = provider.GetRequiredService<IAuthorizationService>();
        ClaimsPrincipal anonymous = new(new ClaimsIdentity());
        foreach (string policyName in PlatformAgentsUiHostComposition.RequiredPolicies)
        {
            (await auth.AuthorizeAsync(anonymous, null, policyName)).Succeeded.ShouldBeFalse();

            ClaimsPrincipal wrongRole = new(new ClaimsIdentity([new Claim("role", "Other.Role")], "TestAuth"));
            (await auth.AuthorizeAsync(wrongRole, null, policyName)).Succeeded.ShouldBeFalse();

            ClaimsPrincipal exactRole = new(new ClaimsIdentity([new Claim("role", policyName)], "TestAuth"));
            (await auth.AuthorizeAsync(exactRole, null, policyName)).Succeeded.ShouldBeTrue();
        }
    }

    [Fact]
    public async Task CrossTenantIsolationDeniesMismatchedTenantAndRoutesDenialToAuthenticatedOrigin()
    {
        using PersistedAgentsHostFixture fixture = new();
        (ServiceProvider provider, _, _) = BuildPrivateHostServices(fixture);
        await using (provider)
        {
            IAgentTrustedCommandAdmission admission = provider.GetRequiredService<IAgentTrustedCommandAdmission>();

            // Envelope is signed for tenant-a, but intent targets tenant-b (cross-tenant attempt with sensitive untrusted field).
            (AgentCommandIntent intentA, PlatformTrustedEnvelopeContext contextA) = await CreateSignedIntentAsync(
                fixture,
                "tenant-a",
                "agent-1",
                "msg-cross-1",
                untrustedFields: ["secret-prompt-do-not-log"]);
            AgentCommandIntent crossTenantIntent = new(
                intentA.MessageId,
                "tenant-b",
                intentA.Domain,
                intentA.AggregateId,
                intentA.CommandType,
                intentA.Payload,
                intentA.CorrelationId,
                intentA.CausationId,
                intentA.UserId,
                intentA.Extensions);

            AgentsTrustedCommandDeniedException denied;
            using (AsyncLocalAgentsTrustedEnvelopeContextAccessor.Push(contextA))
            {
                denied = await Should.ThrowAsync<AgentsTrustedCommandDeniedException>(() =>
                    admission.AdmitAsync(crossTenantIntent, TestContext.Current.CancellationToken));
            }

            denied.ReasonCode.ShouldBe("scope-mismatch");
            denied.DenialOriginal.Intent.RoutingTenantId.ShouldBe("tenant-a");

            // Persisted spool bytes must be content-free (never contain untrusted payload or secrets).
            string rawSpool = await File.ReadAllTextAsync(fixture.SpoolFilePath, TestContext.Current.CancellationToken);
            rawSpool.ShouldNotContain("secret-prompt-do-not-log");

            // Drain worker writes strictly to SecurityEventLog(tenant-a, UtcDay).
            IHostedService worker = provider.GetServices<IHostedService>().OfType<ReplicatedSecurityObservationSpoolWorker>().Single();
            await worker.StartAsync(TestContext.Current.CancellationToken);
            try
            {
                await WaitUntilAsync(() => fixture.ReadSecurityLogEntries().Count == 1);
            }
            finally
            {
                await worker.StopAsync(TestContext.Current.CancellationToken);
            }

            PersistedSecurityLogEntry entry = fixture.ReadSecurityLogEntries().Single();
            entry.RoutingTenantId.ShouldBe("tenant-a");
            entry.StreamId.ShouldStartWith("tenant-a:");
            entry.UtcDay.ShouldBe("2026-12-01");
            entry.ObservationId.ShouldBe(denied.DenialOriginal.Intent.ObservationId);
        }
    }

    [Fact]
    public async Task CrossTenantIsolationKeepsPrivateCapabilitiesOutOfGeneralDiAndWorkflow()
    {
        using PersistedAgentsHostFixture fixture = new();
        (ServiceProvider provider, _, _) = BuildPrivateHostServices(fixture);
        await using (provider)
        {
            // Raw private handles MUST NOT be resolvable from general DI.
            provider.GetService<ITrustedEnvelopeReplayRegistrar>().ShouldBeNull();
            provider.GetService<ReplicatedSecurityObservationSpool>().ShouldBeNull();
            provider.GetService<IDeletionCapabilityCompromiseRegistrar>().ShouldBeNull();
        }

        // Default availability fails closed for every record, and Workflow opt-in refuses when OD-DAPR-SECURITY-1 is unavailable.
        PlatformAgentDependencyAvailability defaultAvailability = new(new FailClosedInstalledAvailabilityStore(), fixture.Clock);
        defaultAvailability.Check("EXT-HOST-1").ShouldNotBeNull();
        defaultAvailability.Check("OD-DAPR-SECURITY-1").ShouldNotBeNull();
        ServiceCollection workflowServices = new();
        Should.Throw<NotSupportedException>(() => workflowServices.AddAgentsInteractionWorkflow(defaultAvailability))
            .Message.ShouldContain("OD-DAPR-SECURITY-1");
    }

    [Fact]
    public async Task OutageOfSpoolBlocksCommandWithSecurityAuditUnavailable()
    {
        using PersistedAgentsHostFixture fixture = new();
        (ServiceProvider provider, PersistedAgentsHostFixture.PersistedFileReplayRegistrar registrar, _) = BuildPrivateHostServices(fixture);
        await using (provider)
        {
            IAgentTrustedCommandAdmission admission = provider.GetRequiredService<IAgentTrustedCommandAdmission>();
            (AgentCommandIntent intent, PlatformTrustedEnvelopeContext context) = await CreateSignedIntentAsync(fixture, "tenant-a", "agent-1", "msg-outage-1");

            fixture.OutageSpool = true;
            using (AsyncLocalAgentsTrustedEnvelopeContextAccessor.Push(context))
            {
                await Should.ThrowAsync<SecurityAuditUnavailableException>(() =>
                    admission.AdmitAsync(intent, TestContext.Current.CancellationToken));
            }

            // No replay registration or target command when spool is unavailable.
            registrar.RegisterAttempts.ShouldBe(0);
        }
    }

    [Fact]
    public async Task OutageDuringDrainRetainsPendingDenialsInPersistedSpool()
    {
        using PersistedAgentsHostFixture fixture = new();
        (ServiceProvider provider, _, _) = BuildPrivateHostServices(fixture);
        await using (provider)
        {
            IAgentTrustedCommandAdmission admission = provider.GetRequiredService<IAgentTrustedCommandAdmission>();
            (AgentCommandIntent intent, PlatformTrustedEnvelopeContext badTagContext) = await CreateSignedIntentAsync(
                fixture,
                "tenant-a",
                "agent-1",
                "msg-badtag-1",
                corruptTag: true);

            fixture.OutageSecurityLog = true;

            using (AsyncLocalAgentsTrustedEnvelopeContextAccessor.Push(badTagContext))
            {
                AgentsTrustedCommandDeniedException denied = await Should.ThrowAsync<AgentsTrustedCommandDeniedException>(() =>
                    admission.AdmitAsync(intent, TestContext.Current.CancellationToken));
                denied.ReasonCode.ShouldBe("invalid-tag");
            }

            // Worker runs during SecurityEventLog outage: zero events appended, record stays durably pending on disk.
            IHostedService worker = provider.GetServices<IHostedService>().OfType<ReplicatedSecurityObservationSpoolWorker>().Single();
            await worker.StartAsync(TestContext.Current.CancellationToken);
            await Task.Delay(120, TestContext.Current.CancellationToken);
            fixture.ReadSecurityLogEntries().ShouldBeEmpty();

            // Clear outage and advance the fake clock so the worker's PeriodicTimer triggers its recovery pass.
            fixture.OutageSecurityLog = false;
            try
            {
                await WaitUntilAsync(() =>
                {
                    fixture.Clock.Advance(TimeSpan.FromMilliseconds(30));
                    return fixture.ReadSecurityLogEntries().Count == 1;
                });
            }
            finally
            {
                await worker.StopAsync(TestContext.Current.CancellationToken);
            }

            PersistedSecurityLogEntry drained = fixture.ReadSecurityLogEntries().Single();
            drained.RoutingTenantId.ShouldBe("system");
            drained.StreamId.ShouldStartWith("system:");
            drained.UtcDay.ShouldBe("2026-12-01");
        }
    }

    [Fact]
    public async Task RestartPreservesPersistedReplayAndDrainsPendingDenialsAcrossNewHostProcess()
    {
        using PersistedAgentsHostFixture fixture = new();
        (AgentCommandIntent intent1, PlatformTrustedEnvelopeContext context1) = await CreateSignedIntentAsync(fixture, "tenant-a", "agent-1", "msg-restart-1");
        (AgentCommandIntent intent2, PlatformTrustedEnvelopeContext badContext) = await CreateSignedIntentAsync(fixture, "tenant-a", "agent-2", "msg-restart-2", corruptTag: true);

        // First host process: admit intent1 (persists replay), deny intent2 (persists spool denial while log is down).
        fixture.OutageSecurityLog = true;
        (ServiceProvider host1, _, _) = BuildPrivateHostServices(fixture);
        await using (host1)
        {
            IAgentTrustedCommandAdmission admission1 = host1.GetRequiredService<IAgentTrustedCommandAdmission>();
            using (AsyncLocalAgentsTrustedEnvelopeContextAccessor.Push(context1))
            {
                _ = await admission1.AdmitAsync(intent1, TestContext.Current.CancellationToken);
            }

            using (AsyncLocalAgentsTrustedEnvelopeContextAccessor.Push(badContext))
            {
                _ = await Should.ThrowAsync<AgentsTrustedCommandDeniedException>(() =>
                    admission1.AdmitAsync(intent2, TestContext.Current.CancellationToken));
            }
        }

        // Second host process (simulating full restart): clear log outage and construct fresh DI/verifier/spool/worker.
        fixture.OutageSecurityLog = false;
        (ServiceProvider host2, PersistedAgentsHostFixture.PersistedFileReplayRegistrar registrar2, _) = BuildPrivateHostServices(fixture);
        await using (host2)
        {
            IHostedService restartedWorker = host2.GetServices<IHostedService>().OfType<ReplicatedSecurityObservationSpoolWorker>().Single();
            await restartedWorker.StartAsync(TestContext.Current.CancellationToken);
            try
            {
                // First, the restarted worker drains the pre-restart pending denial so spool readiness recovers.
                await WaitUntilAsync(() =>
                {
                    fixture.Clock.Advance(TimeSpan.FromMilliseconds(30));
                    return fixture.ReadSecurityLogEntries().Count == 1;
                });

                IAgentTrustedCommandAdmission admission2 = host2.GetRequiredService<IAgentTrustedCommandAdmission>();

                // Reusing the exact same (Issuer, DeliveryNonce) for a different command MUST conflict after restart!
                (AgentCommandIntent differentIntent, PlatformTrustedEnvelopeContext conflictingContext) = await CreateSignedIntentAsync(
                    fixture,
                    "tenant-a",
                    "agent-99",
                    "msg-restart-conflict");
                registrar2.SeedFirstSeenConflict(
                    conflictingContext.Envelope.Identity.Issuer,
                    conflictingContext.Envelope.DeliveryNonce,
                    "tenant-a",
                    "prior-logical-command-before-restart",
                    fixture.Clock.GetUtcNow().AddSeconds(-10),
                    fixture.CurrentProfile().ReplayRetention);
                using (AsyncLocalAgentsTrustedEnvelopeContextAccessor.Push(conflictingContext))
                {
                    AgentsTrustedCommandDeniedException conflict = await Should.ThrowAsync<AgentsTrustedCommandDeniedException>(() =>
                        admission2.AdmitAsync(differentIntent, TestContext.Current.CancellationToken));
                    conflict.ReasonCode.ShouldBe("replay-conflict");
                }

                await WaitUntilAsync(() =>
                {
                    fixture.Clock.Advance(TimeSpan.FromMilliseconds(30));
                    return fixture.ReadSecurityLogEntries().Count == 2;
                });
            }
            finally
            {
                await restartedWorker.StopAsync(TestContext.Current.CancellationToken);
            }

            IReadOnlyList<PersistedSecurityLogEntry> entries = fixture.ReadSecurityLogEntries();
            entries.Select(e => e.ReasonCode).Order(StringComparer.Ordinal).ShouldBe(["invalid-tag", "replay-conflict"]);
        }
    }

    [Fact]
    public async Task RestoreFromPersistedSnapshotReconcilesDenialsAndReplayWithZeroDuplicates()
    {
        using PersistedAgentsHostFixture fixture = new();
        (AgentCommandIntent intent, PlatformTrustedEnvelopeContext badContext) = await CreateSignedIntentAsync(fixture, "tenant-a", "agent-1", "msg-restore-1", corruptTag: true);

        fixture.OutageSecurityLog = true;
        string? backupDir = null;
        try
        {
            (ServiceProvider host1, _, _) = BuildPrivateHostServices(fixture);
            await using (host1)
            {
                IAgentTrustedCommandAdmission admission = host1.GetRequiredService<IAgentTrustedCommandAdmission>();
                using (AsyncLocalAgentsTrustedEnvelopeContextAccessor.Push(badContext))
                {
                    _ = await Should.ThrowAsync<AgentsTrustedCommandDeniedException>(() =>
                        admission.AdmitAsync(intent, TestContext.Current.CancellationToken));
                }
            }

            // Snapshot persisted spool BEFORE drain.
            backupDir = fixture.SnapshotToDirectory();

            // Drain once to SecurityEventLog.
            fixture.OutageSecurityLog = false;
            (ServiceProvider host2, _, _) = BuildPrivateHostServices(fixture);
            await using (host2)
            {
                IHostedService worker = host2.GetServices<IHostedService>().OfType<ReplicatedSecurityObservationSpoolWorker>().Single();
                await worker.StartAsync(TestContext.Current.CancellationToken);
                try
                {
                    await WaitUntilAsync(() => fixture.ReadSecurityLogEntries().Count == 1);
                }
                finally
                {
                    await worker.StopAsync(TestContext.Current.CancellationToken);
                }
            }

            // Restore spool snapshot (leaving SecurityEventLog intact so spool thinks record is still pending).
            fixture.RestoreSpoolFromDirectory(backupDir);

            // Restart host on restored spool: reconciles by deterministic SecurityObservationId with ZERO duplicate appends!
            (ServiceProvider host3, _, PersistedAgentsHostFixture.PersistedFileSecurityEventRecorder recorder3) = BuildPrivateHostServices(fixture);
            await using (host3)
            {
                IHostedService worker3 = host3.GetServices<IHostedService>().OfType<ReplicatedSecurityObservationSpoolWorker>().Single();
                await worker3.StartAsync(TestContext.Current.CancellationToken);
                try
                {
                    await WaitUntilAsync(() => recorder3.LookupCalls >= 1);
                    await Task.Delay(100, TestContext.Current.CancellationToken);
                }
                finally
                {
                    await worker3.StopAsync(TestContext.Current.CancellationToken);
                }

                recorder3.AppendAttempts.ShouldBe(0);
                fixture.ReadSecurityLogEntries().Count.ShouldBe(1);
            }
        }
        finally
        {
            if (backupDir is not null && Directory.Exists(backupDir))
            {
                Directory.Delete(backupDir, recursive: true);
            }
        }
    }

    [Fact]
    public async Task LostAckOnReplayAndSpoolDrainReconcilesByDeterministicIdWithZeroDuplicates()
    {
        using PersistedAgentsHostFixture fixture = new();
        (AgentCommandIntent validIntent, PlatformTrustedEnvelopeContext validContext) = await CreateSignedIntentAsync(fixture, "tenant-a", "agent-1", "msg-lostack-1");
        (AgentCommandIntent badIntent, PlatformTrustedEnvelopeContext badContext) = await CreateSignedIntentAsync(fixture, "tenant-a", "agent-2", "msg-lostack-2", corruptTag: true);

        (ServiceProvider provider, PersistedAgentsHostFixture.PersistedFileReplayRegistrar registrar, PersistedAgentsHostFixture.PersistedFileSecurityEventRecorder recorder) = BuildPrivateHostServices(fixture);
        await using (provider)
        {
            IAgentTrustedCommandAdmission admission = provider.GetRequiredService<IAgentTrustedCommandAdmission>();

            // 1. Drop acknowledgement on replay registration: verifier recovers exact first-seen receipt via LookupAsync without renewal!
            fixture.DropNextReplayAck = true;
            using (AsyncLocalAgentsTrustedEnvelopeContextAccessor.Push(validContext))
            {
                AgentCommandIntent admitted = await admission.AdmitAsync(validIntent, TestContext.Current.CancellationToken);
                admitted.MessageId.ShouldBe("msg-lostack-1");
            }

            registrar.RegisterAttempts.ShouldBe(1);
            registrar.LookupCalls.ShouldBeGreaterThanOrEqualTo(2);

            // 2. Drop acknowledgement on SecurityEventLog append: drain worker reconciles by deterministic ID on retry with zero duplicates!
            fixture.DropNextSecurityLogAck = true;
            using (AsyncLocalAgentsTrustedEnvelopeContextAccessor.Push(badContext))
            {
                _ = await Should.ThrowAsync<AgentsTrustedCommandDeniedException>(() =>
                    admission.AdmitAsync(badIntent, TestContext.Current.CancellationToken));
            }

            IHostedService worker = provider.GetServices<IHostedService>().OfType<ReplicatedSecurityObservationSpoolWorker>().Single();
            await worker.StartAsync(TestContext.Current.CancellationToken);
            try
            {
                await WaitUntilAsync(() =>
                {
                    fixture.Clock.Advance(TimeSpan.FromMilliseconds(30));
                    return fixture.ReadSecurityLogEntries().Count == 1 && recorder.LookupCalls >= 2;
                });
            }
            finally
            {
                await worker.StopAsync(TestContext.Current.CancellationToken);
            }

            recorder.AppendAttempts.ShouldBe(1);
            fixture.ReadSecurityLogEntries().Count.ShouldBe(1);
        }
    }

    [Fact]
    public async Task Fr34PersistedCanaryGateSealsVerifiesDestroysAndReplaysErased()
    {
        using PersistedAgentsHostFixture fixture = new();
        Fr34ProtectionGate validGate = fixture.CreatePersistedFr34Gate();
        (await validGate.EvaluateAsync(TestContext.Current.CancellationToken)).ShouldBeTrue();
        await validGate.RequireForContentAsync(TestContext.Current.CancellationToken);

        // Plaintext leak (no-op protection engine) MUST fail closed!
        Fr34ProtectionGate leakyGate = fixture.CreatePersistedFr34Gate(leakPlaintext: true);
        (await leakyGate.EvaluateAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
        await Should.ThrowAsync<InvalidOperationException>(() => leakyGate.RequireForContentAsync(TestContext.Current.CancellationToken));

        // Failed DEK destruction MUST fail closed!
        Fr34ProtectionGate undestroyedGate = fixture.CreatePersistedFr34Gate(failDestruction: true);
        (await undestroyedGate.EvaluateAsync(TestContext.Current.CancellationToken)).ShouldBeFalse();
    }

    [Fact]
    public void RestoreAndImmutableBundleVerifierRejectsTamperedOrExtraHostFiles()
    {
        string bundleDir = Path.Combine(Path.GetTempPath(), "agents-bundle-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(bundleDir);
        try
        {
            File.WriteAllText(Path.Combine(bundleDir, "Hexalith.Platform.Agents.Host.dll"), "published-host-assembly-v1");
            Directory.CreateDirectory(Path.Combine(bundleDir, "runtimes"));
            File.WriteAllText(Path.Combine(bundleDir, "runtimes", "config.json"), "{\"mode\":\"immutable\"}");

            AgentsBundleManifest manifest = AgentsBundleImmutabilityVerifier.CreateManifest(
                bundleDir,
                "Hexalith.Platform.Agents.Host.dll",
                "Hexalith.Platform.Agents.Host",
                TestContext.Current.CancellationToken);
            string manifestJson = AgentsBundleImmutabilityVerifier.SerializeManifest(manifest);

            AgentsBundleVerificationResult verified = AgentsBundleImmutabilityVerifier.Verify(bundleDir, manifestJson, TestContext.Current.CancellationToken);
            verified.Verified.ShouldBeTrue();
            verified.FileCount.ShouldBe(2);

            // Adding an unlisted file fails closed.
            string extraFile = Path.Combine(bundleDir, "injected.dll");
            File.WriteAllText(extraFile, "unlisted");
            Should.Throw<InvalidDataException>(() => AgentsBundleImmutabilityVerifier.Verify(bundleDir, manifestJson, TestContext.Current.CancellationToken));
            File.Delete(extraFile);

            // Tampering a single byte fails closed.
            File.WriteAllText(Path.Combine(bundleDir, "Hexalith.Platform.Agents.Host.dll"), "published-host-assembly-v2");
            Should.Throw<InvalidDataException>(() => AgentsBundleImmutabilityVerifier.Verify(bundleDir, manifestJson, TestContext.Current.CancellationToken));
        }
        finally
        {
            Directory.Delete(bundleDir, recursive: true);
        }
    }

    private static (ServiceProvider Provider, PersistedAgentsHostFixture.PersistedFileReplayRegistrar Registrar, PersistedAgentsHostFixture.PersistedFileSecurityEventRecorder Recorder)
        BuildPrivateHostServices(PersistedAgentsHostFixture fixture)
    {
        PersistedAgentsHostFixture.PersistedFileReplayRegistrar registrar = fixture.CreateReplayRegistrar();
        (ReplicatedSecurityObservationSpool spool, PersistedAgentsHostFixture.PersistedFileSecurityEventRecorder recorder) = fixture.CreatePersistedSpool();
        Fr34ProtectionGate fr34 = fixture.CreatePersistedFr34Gate();

        ServiceCollection services = new();
        services.AddLogging();
        services.AddSingleton<TimeProvider>(fixture.Clock);
        services.AddSingleton<IAgentDependencyAvailability>(AvailableAll(fixture.Clock));
        services.AddPlatformAgentsPrivateCapabilities(new PlatformAgentsPrivateHostHandles(
            registrar,
            spool,
            TimeSpan.FromMilliseconds(25),
            10,
            fr34));
        // Replace unavailable custody key/profile defaults with fixture's deterministic key/profile authorities.
        services.AddSingleton(fixture.CreateKeyProvider());
        services.AddSingleton(fixture.CreateProfileProvider());
        return (services.BuildServiceProvider(), registrar, recorder);
    }

    private static IAgentDependencyAvailability AvailableAll(TimeProvider clock)
    {
        DateTimeOffset now = clock.GetUtcNow();
        ConfiguredInstalledAvailabilityStore store = new(
        [
            new PlatformInstalledAvailabilityRecord("EXT-HOST-1", "Available", "exact-commit", "exact-commit", true, now.AddMinutes(-1), now.AddHours(1)),
            new PlatformInstalledAvailabilityRecord("EXT-SECRETS-1", "Available", "exact-commit", "exact-commit", true, now.AddMinutes(-1), now.AddHours(1)),
            new PlatformInstalledAvailabilityRecord("EXT-PARTIES-1", "Available", "exact-commit", "exact-commit", true, now.AddMinutes(-1), now.AddHours(1)),
            new PlatformInstalledAvailabilityRecord("EXT-CONV-AI-1", "Available", "exact-commit", "exact-commit", true, now.AddMinutes(-1), now.AddHours(1)),
            new PlatformInstalledAvailabilityRecord("EXT-PROTECTION-1", "Available", "exact-commit", "exact-commit", true, now.AddMinutes(-1), now.AddHours(1)),
        ]);
        return new PlatformAgentDependencyAvailability(store, clock);
    }

    private static async Task<(AgentCommandIntent Intent, PlatformTrustedEnvelopeContext Context)> CreateSignedIntentAsync(
        PersistedAgentsHostFixture fixture,
        string tenantId,
        string aggregateId,
        string messageId,
        bool corruptTag = false,
        IReadOnlyList<string?>? untrustedFields = null)
    {
        byte[] payload = Encoding.UTF8.GetBytes("{\"agentName\":\"hexa\"}");
        string payloadSha256 = Convert.ToHexStringLower(SHA256.HashData(payload));
        Dictionary<string, string> extensions = new(StringComparer.Ordinal)
        {
            [AgentSetupTrustedExtensions.AgentAdministrator] = "true",
        };
        AgentCommandIntent intent = new(
            messageId,
            tenantId,
            "agent",
            aggregateId,
            nameof(CreateAgent),
            payload,
            "corr-" + messageId,
            "cause-" + messageId,
            "actor-admin",
            extensions);

        TrustedEnvelopeAuthenticator authenticator = new(fixture.CreateKeyProvider(), fixture.CreateProfileProvider(), fixture.Clock);
        TrustedEnvelopeIdentity identity = new(
            1,
            "profile-v1",
            "issuer-agents",
            new TrustedPrincipal(TrustedPrincipalKind.Administrator, tenantId, "actor-admin", null, null, "Agents.Administrator", null, null, null, null),
            "Hexalith.Agents.Contracts.Agent.Commands.CreateAgent",
            nameof(CreateAgent),
            tenantId,
            aggregateId,
            intent.CorrelationId,
            intent.CausationId!,
            [tenantId, aggregateId, messageId],
            payloadSha256,
            "key-v1",
            "audience-agents",
            messageId);

        TrustedEnvelopeResult issued = await authenticator.IssueAsync(identity, TimeSpan.FromMinutes(2), TestContext.Current.CancellationToken);
        issued.Status.ShouldBe(CustodyStatus.Succeeded);
        TrustedEnvelope envelope = issued.Envelope!;
        if (corruptTag)
        {
            envelope = envelope with { Tag = new string('f', 64) };
        }

        PlatformTrustedEnvelopeContext context = new(
            envelope,
            identity,
            "receipt-" + messageId,
            "key-v1",
            untrustedFields ?? ["untrusted-field"]);
        return (intent, context);
    }

    private static ClaimsPrincipal DaprInternalPrincipal(string callerAppId)
        => new(new ClaimsIdentity(
            [new Claim("dapr_caller_app_id", callerAppId)],
            DaprInternalAuthenticationOptions.SchemeName));

    private static async Task WaitUntilAsync(Func<bool> predicate)
    {
        DateTime deadline = DateTime.UtcNow.AddSeconds(5);
        while (!predicate() && DateTime.UtcNow < deadline)
        {
            await Task.Delay(25, TestContext.Current.CancellationToken).ConfigureAwait(true);
        }

        predicate().ShouldBeTrue();
    }
}
