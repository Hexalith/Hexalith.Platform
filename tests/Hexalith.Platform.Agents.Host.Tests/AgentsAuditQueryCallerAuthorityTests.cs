extern alias platformcomposition;
extern alias platformseed;

namespace Hexalith.Platform.Agents.Host.Tests;

using System.Globalization;
using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Aspire.Hosting;
using Aspire.Hosting.ApplicationModel;
using Hexalith.Agents.AgentInteraction;
using Hexalith.Agents.Contracts.AgentInteraction;
using Hexalith.Agents.Contracts.AgentInteraction.Queries;
using Hexalith.Agents.Contracts.Security;
using Hexalith.Agents.Server.Application.Queries;
using Hexalith.Agents.Server.Ports;
using Hexalith.EventStore.Client.Gateway;
using Hexalith.EventStore.Contracts.Authorization;
using Hexalith.EventStore.Contracts.Queries;
using Hexalith.EventStore.Contracts.Routing;
using Hexalith.EventStore.DomainService;
using Hexalith.EventStore.ServiceDefaults.Authentication;
using Hexalith.EventStore.ServiceDefaults.Routing;
using Hexalith.Platform.Agents.Host;
using Hexalith.Platform.Protection;
using Hexalith.Platform.Secrets.Runtime;
using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Options;
using Microsoft.Extensions.Time.Testing;
using Microsoft.IdentityModel.JsonWebTokens;
using Microsoft.IdentityModel.Protocols;
using Microsoft.IdentityModel.Protocols.OpenIdConnect;
using Microsoft.IdentityModel.Tokens;
using NSubstitute;
using Shouldly;
using AgentsDeploymentProfile = platformcomposition::Hexalith.Platform.Composition.AgentsDeploymentProfile;
using AgentsDeploymentProfileModel = platformcomposition::Hexalith.Platform.Composition.AgentsDeploymentProfileModel;
using AgentsHostComposition = platformcomposition::Hexalith.Platform.Composition.AgentsHostComposition;

[CollectionDefinition(nameof(AgentsAuditQueryCallerAuthorityCollection), DisableParallelization = true)]
public sealed class AgentsAuditQueryCallerAuthorityCollection;

/// <summary>
/// End-to-end EXT-HOST-1 qualification tests proving that all nine Agents audit queries in
/// <c>agent-interaction</c> enforce EventStore <c>eventstore:bound-query-authority-v1</c> caller-authority
/// binding across direct human callers, delegated owner-authority callers, unenrolled/unbound gateways,
/// non-human origins, cross-tenant/subject/digest tampering, and binding-refused workload grants.
/// </summary>
[Collection(nameof(AgentsAuditQueryCallerAuthorityCollection))]
public sealed class AgentsAuditQueryCallerAuthorityTests
{
    private const string TenantA = "tenant-a";
    private const string TenantB = "tenant-b";
    private const string InteractionId = "interaction-1";
    private const string ConversationId = "conv-1";
    private const string HumanSubject = "human-sub-1";
    private const string OtherSubject = "human-sub-2";
    private const string OwnerCallerWorkload = "owner-caller";
    private const string UnenrolledOwnerWorkload = "unenrolled-owner-caller";
    private const string RogueCallerWorkload = "rogue-caller";
    private const string GatewayChannelToken = "agents-audit-gateway-channel-token";
    private const string AgentsChannelToken = "agents-audit-host-channel-token";
    private const string DomainQueryHttpClientName = "domain-query-invocation";
    private const string DaprInternalSchemeName = "DaprInternal";

    private static readonly string[] OperationalAuditQueries =
    [
        GetAgentAuditAvailabilityQuery.QueryType,
        GetAgentGenerationEvidenceQuery.QueryType,
        GetAgentInteractionGateEvidenceQuery.QueryType,
        GetAgentInteractionStatusQuery.QueryType,
    ];

    private static readonly string[] NonOperationalAuditQueries =
    [
        GetAgentInteractionContextEvidenceQuery.QueryType,
        GetAgentPostingEvidenceQuery.QueryType,
        GetAgentProposalApprovalEvidenceQuery.QueryType,
        GetAgentProposalEditEvidenceQuery.QueryType,
        GetAgentProposalRegenerationEvidenceQuery.QueryType,
    ];

    [Fact]
    public async Task AclEnrolledAuditQueriesMatchContractsAndRegisteredHostHandlers()
    {
        (string Domain, string QueryType)[] contractQueries =
        [
            (GetAgentAuditAvailabilityQuery.Domain, GetAgentAuditAvailabilityQuery.QueryType),
            (GetAgentGenerationEvidenceQuery.Domain, GetAgentGenerationEvidenceQuery.QueryType),
            (GetAgentInteractionContextEvidenceQuery.Domain, GetAgentInteractionContextEvidenceQuery.QueryType),
            (GetAgentInteractionGateEvidenceQuery.Domain, GetAgentInteractionGateEvidenceQuery.QueryType),
            (GetAgentInteractionStatusQuery.Domain, GetAgentInteractionStatusQuery.QueryType),
            (GetAgentPostingEvidenceQuery.Domain, GetAgentPostingEvidenceQuery.QueryType),
            (GetAgentProposalApprovalEvidenceQuery.Domain, GetAgentProposalApprovalEvidenceQuery.QueryType),
            (GetAgentProposalEditEvidenceQuery.Domain, GetAgentProposalEditEvidenceQuery.QueryType),
            (GetAgentProposalRegenerationEvidenceQuery.Domain, GetAgentProposalRegenerationEvidenceQuery.QueryType),
        ];

        AgentsHostComposition.AuditQueryDomain.ShouldBe(GetAgentInteractionStatusQuery.Domain);
        contractQueries.ShouldAllBe(entry => entry.Domain == AgentsHostComposition.AuditQueryDomain);
        AgentsHostComposition.EnrolledAuditQueryTypes
            .ShouldBe(contractQueries.Select(static entry => entry.QueryType).Order(StringComparer.Ordinal).ToArray());

        WebApplicationBuilder builder = WebApplication.CreateBuilder(new WebApplicationOptions
        {
            EnvironmentName = Environments.Development,
        });
        builder.Logging.ClearProviders();
        builder.AddPlatformAgentsHost();
        await using WebApplication app = builder.Build();

        using IServiceScope scope = app.Services.CreateScope();
        IDomainQueryHandler[] domainHandlers = scope.ServiceProvider
            .GetServices<IDomainQueryHandler>()
            .Where(static handler => string.Equals(handler.Domain, AgentsHostComposition.AuditQueryDomain, StringComparison.Ordinal))
            .ToArray();

        domainHandlers.Length.ShouldBe(9);
        domainHandlers.ShouldAllBe(static handler => handler is AgentInteractionAuditQueryHandlerBase);
        domainHandlers.Select(static handler => handler.QueryType)
            .Order(StringComparer.Ordinal)
            .ShouldBe(AgentsHostComposition.EnrolledAuditQueryTypes);
    }

    [Fact]
    public async Task AclDirectHumanAuditQueriesBindCallerAuthorityAcrossAllNineQueriesAndFallbackTenantReader()
    {
        CancellationToken ct = TestContext.Current.CancellationToken;
        {
            await using EndToEndAuditHarness harness = await EndToEndAuditHarness.StartAsync(
                enrollAuditQueries: true,
                allowQueryAuthorityDigest: true,
                allowUnboundDomainQuery: false,
                removeAuditAuthorityForTenantFallback: false,
                ct);

            string humanToken = harness.MintHumanJwt(HumanSubject, TenantA);

            foreach (string queryType in AgentsHostComposition.EnrolledAuditQueryTypes)
            {
                harness.ResetObservations();
                using HttpResponseMessage response = await harness.PostDirectHumanQueryAsync(humanToken, TenantA, queryType, ct);
                response.StatusCode.ShouldBe(HttpStatusCode.OK, $"Direct human query '{queryType}' should succeed.");

                harness.ForwardedRequests.Count.ShouldBe(1);
                ForwardedQueryObservation forwarded = harness.ForwardedRequests[0];
                forwarded.WorkloadAssertion.ShouldNotBeNullOrWhiteSpace();
                JsonWebToken assertion = new(forwarded.WorkloadAssertion!);
                assertion.Alg.ShouldBe("RS256");
                assertion.GetClaim(EventStoreWorkloadAuthenticationDefaults.CallerClaimType).Value.ShouldBe("eventstore");
                assertion.GetClaim(EventStoreWorkloadAuthenticationDefaults.TenantBindingClaimType).Value.ShouldBe(TenantA);
                assertion.GetClaim(EventStoreWorkloadAuthenticationDefaults.DomainBindingClaimType).Value.ShouldBe(AgentsHostComposition.AuditQueryDomain);
                assertion.GetClaim(QueryCallerAuthorityBinding.DigestClaim).Value.ShouldNotBeNullOrWhiteSpace();

                forwarded.Envelope.CallerAuthority.ShouldNotBeNull();
                forwarded.Envelope.CallerAuthority!.Origin.ShouldBe("authenticated-caller");
                forwarded.Envelope.TenantId.ShouldBe(TenantA);
                forwarded.Envelope.UserId.ShouldBe(HumanSubject);
                forwarded.Envelope.OriginalActorId.ShouldBe(HumanSubject);

                harness.ObservedAuditTargets.ShouldBe([new AgentAuditReadTarget(TenantA, HumanSubject, InteractionId, queryType)]);
                harness.StateReadCalls.ShouldBe(1);
                harness.TenantAccessReadCalls.ShouldBe(0);

                string body = await response.Content.ReadAsStringAsync(ct);
                AssertAuthorizedQueryResponse(body, queryType);
            }

            // When IPlatformAuditAuthorizationBackend denies (returns null), handler returns NotAuthorized before any state read.
            harness.DenyAuditBackend = true;
            try
            {
                foreach (string queryType in new[] { GetAgentInteractionStatusQuery.QueryType, GetAgentPostingEvidenceQuery.QueryType })
                {
                    harness.ResetObservations();
                    using HttpResponseMessage deniedResponse = await harness.PostDirectHumanQueryAsync(humanToken, TenantA, queryType, ct);
                    deniedResponse.StatusCode.ShouldBe(HttpStatusCode.OK);
                    harness.ObservedAuditTargets.ShouldBe([new AgentAuditReadTarget(TenantA, HumanSubject, InteractionId, queryType)]);
                    harness.StateReadCalls.ShouldBe(0);
                    AssertNotAuthorizedPayload(await deniedResponse.Content.ReadAsStringAsync(ct));
                }
            }
            finally
            {
                harness.DenyAuditBackend = false;
            }
        }

        // Sequential non-overlapping scope: prove the fallback ITenantAccessReader path when IAgentInteractionAuditAuthority is absent.
        {
            await using EndToEndAuditHarness fallbackHarness = await EndToEndAuditHarness.StartAsync(
                enrollAuditQueries: true,
                allowQueryAuthorityDigest: true,
                allowUnboundDomainQuery: false,
                removeAuditAuthorityForTenantFallback: true,
                ct);

            string fallbackHumanToken = fallbackHarness.MintHumanJwt(HumanSubject, TenantA);
            foreach (string queryType in OperationalAuditQueries)
            {
                fallbackHarness.ResetObservations();
                using HttpResponseMessage response = await fallbackHarness.PostDirectHumanQueryAsync(fallbackHumanToken, TenantA, queryType, ct);
                response.StatusCode.ShouldBe(HttpStatusCode.OK, $"Fallback ITenantAccessReader query '{queryType}' should succeed.");

                fallbackHarness.ObservedTenantAccessReads.ShouldBe([(TenantA, HumanSubject)]);
                fallbackHarness.StateReadCalls.ShouldBe(1);
                fallbackHarness.AuditBackendCalls.ShouldBe(0);

                string body = await response.Content.ReadAsStringAsync(ct);
                AssertAuthorizedQueryResponse(body, queryType);
            }

            foreach (string queryType in NonOperationalAuditQueries)
            {
                fallbackHarness.ResetObservations();
                using HttpResponseMessage response = await fallbackHarness.PostDirectHumanQueryAsync(fallbackHumanToken, TenantA, queryType, ct);
                response.StatusCode.ShouldBe(HttpStatusCode.OK);

                AssertNotAuthorizedPayload(await response.Content.ReadAsStringAsync(ct));
                fallbackHarness.TenantAccessReadCalls.ShouldBe(0);
                fallbackHarness.StateReadCalls.ShouldBe(0);
                fallbackHarness.AuditBackendCalls.ShouldBe(0);
            }
        }
    }

    [Fact]
    public async Task AclDelegatedOwnerAuditQueriesBindOriginatingCallerAcrossAllNineQueriesAndRejectUntrusted()
    {
        CancellationToken ct = TestContext.Current.CancellationToken;
        await using EndToEndAuditHarness harness = await EndToEndAuditHarness.StartAsync(
            enrollAuditQueries: true,
            allowQueryAuthorityDigest: true,
            allowUnboundDomainQuery: false,
            removeAuditAuthorityForTenantFallback: false,
            ct);

        foreach (string queryType in AgentsHostComposition.EnrolledAuditQueryTypes)
        {
            harness.ResetObservations();
            using HttpResponseMessage response = await harness.PostDelegatedOwnerQueryAsync(
                callerWorkload: OwnerCallerWorkload,
                principalId: HumanSubject,
                originatingTenant: TenantA,
                originatingUserId: HumanSubject,
                queryTenant: TenantA,
                queryType: queryType,
                corruptProof: false,
                ct);
            response.StatusCode.ShouldBe(HttpStatusCode.OK, $"Delegated owner query '{queryType}' should succeed.");

            harness.ForwardedRequests.Count.ShouldBe(1);
            ForwardedQueryObservation forwarded = harness.ForwardedRequests[0];
            forwarded.WorkloadAssertion.ShouldNotBeNullOrWhiteSpace();
            JsonWebToken assertion = new(forwarded.WorkloadAssertion!);
            assertion.Alg.ShouldBe("RS256");
            assertion.GetClaim(QueryCallerAuthorityBinding.DigestClaim).Value.ShouldNotBeNullOrWhiteSpace();

            forwarded.Envelope.CallerAuthority.ShouldNotBeNull();
            forwarded.Envelope.CallerAuthority!.Origin.ShouldBe("delegated-owner-query");
            forwarded.Envelope.CallerAuthority.OriginatingContext.ShouldNotBeNull();
            forwarded.Envelope.CallerAuthority.OriginatingContext!.OriginalActorId.ShouldBe(HumanSubject);
            forwarded.Envelope.IsDelegated.ShouldBeTrue();
            forwarded.Envelope.AuthenticatedWorkloadId.ShouldBe(OwnerCallerWorkload);

            harness.ObservedAuditTargets.ShouldBe([new AgentAuditReadTarget(TenantA, HumanSubject, InteractionId, queryType)]);
            harness.StateReadCalls.ShouldBe(1);

            string body = await response.Content.ReadAsStringAsync(ct);
            AssertAuthorizedQueryResponse(body, queryType);
        }

        // Untrusted caller workload not in DaprInternal AllowedCallers -> 401, zero Agents calls.
        harness.ResetObservations();
        using (HttpResponseMessage unauthenticatedWorkload = await harness.PostDelegatedOwnerQueryAsync(
            callerWorkload: RogueCallerWorkload,
            principalId: HumanSubject,
            originatingTenant: TenantA,
            originatingUserId: HumanSubject,
            queryTenant: TenantA,
            queryType: GetAgentInteractionStatusQuery.QueryType,
            corruptProof: false,
            ct))
        {
            unauthenticatedWorkload.StatusCode.ShouldBe(HttpStatusCode.Unauthorized);
        }

        harness.ForwardedRequests.ShouldBeEmpty();
        harness.AuditBackendCalls.ShouldBe(0);
        harness.TenantAccessReadCalls.ShouldBe(0);
        harness.StateReadCalls.ShouldBe(0);

        // Authenticated DaprInternal workload not enrolled in BoundOwnerQuery AllowedQueries -> 403, zero Agents calls.
        harness.ResetObservations();
        using (HttpResponseMessage unenrolledOwner = await harness.PostDelegatedOwnerQueryAsync(
            callerWorkload: UnenrolledOwnerWorkload,
            principalId: HumanSubject,
            originatingTenant: TenantA,
            originatingUserId: HumanSubject,
            queryTenant: TenantA,
            queryType: GetAgentInteractionStatusQuery.QueryType,
            corruptProof: false,
            ct))
        {
            unenrolledOwner.StatusCode.ShouldBe(HttpStatusCode.Forbidden);
        }

        harness.ForwardedRequests.ShouldBeEmpty();
        harness.AuditBackendCalls.ShouldBe(0);
        harness.TenantAccessReadCalls.ShouldBe(0);
        harness.StateReadCalls.ShouldBe(0);

        // Corrupted BoundOwnerQueryProof -> 403, zero Agents calls.
        harness.ResetObservations();
        using (HttpResponseMessage badProof = await harness.PostDelegatedOwnerQueryAsync(
            callerWorkload: OwnerCallerWorkload,
            principalId: HumanSubject,
            originatingTenant: TenantA,
            originatingUserId: HumanSubject,
            queryTenant: TenantA,
            queryType: GetAgentInteractionStatusQuery.QueryType,
            corruptProof: true,
            ct))
        {
            badProof.StatusCode.ShouldBe(HttpStatusCode.Forbidden);
        }

        harness.ForwardedRequests.ShouldBeEmpty();
        harness.AuditBackendCalls.ShouldBe(0);
        harness.TenantAccessReadCalls.ShouldBe(0);
        harness.StateReadCalls.ShouldBe(0);

        // Tampered OriginatingAssertion signature -> 403, zero Agents calls.
        harness.ResetObservations();
        using (HttpResponseMessage tamperedOriginAssertion = await harness.PostDelegatedOwnerQueryAsync(
            callerWorkload: OwnerCallerWorkload,
            principalId: HumanSubject,
            originatingTenant: TenantA,
            originatingUserId: HumanSubject,
            queryTenant: TenantA,
            queryType: GetAgentInteractionStatusQuery.QueryType,
            corruptProof: false,
            ct,
            tamperOriginatingAssertion: true))
        {
            tamperedOriginAssertion.StatusCode.ShouldBe(HttpStatusCode.Forbidden);
        }

        harness.ForwardedRequests.ShouldBeEmpty();
        harness.AuditBackendCalls.ShouldBe(0);
        harness.TenantAccessReadCalls.ShouldBe(0);
        harness.StateReadCalls.ShouldBe(0);

        // Legacy BoundOwnerQueryRequest without OriginatingQuery/OriginatingAssertion -> refused without bound caller authority and zero reads.
        harness.ResetObservations();
        using (HttpResponseMessage legacyBoundOwner = await harness.PostDelegatedOwnerQueryAsync(
            callerWorkload: OwnerCallerWorkload,
            principalId: HumanSubject,
            originatingTenant: TenantA,
            originatingUserId: HumanSubject,
            queryTenant: TenantA,
            queryType: GetAgentInteractionStatusQuery.QueryType,
            corruptProof: false,
            ct,
            omitOriginatingContext: true))
        {
            legacyBoundOwner.StatusCode.ShouldBe(HttpStatusCode.InternalServerError);
            harness.ForwardedRequests.Count.ShouldBe(1);
            harness.ForwardedRequests[0].Envelope.CallerAuthority.ShouldBeNull();
            harness.ForwardedRequests[0].WorkloadAssertion.ShouldBeNull();
            harness.ForwardedRequests[0].AgentsResponseStatusCode.ShouldBe(HttpStatusCode.Unauthorized);
        }

        harness.AuditBackendCalls.ShouldBe(0);
        harness.TenantAccessReadCalls.ShouldBe(0);
        harness.StateReadCalls.ShouldBe(0);
    }

    [Fact]
    public async Task AclUnenrolledGatewayAndNonHumanOriginsDenyAuditQueriesBeforeReads()
    {
        CancellationToken ct = TestContext.Current.CancellationToken;

        // 1 & 2. Sequential non-overlapping scope for unenrolled gateway + direct workload-only assertion across all 9 queries.
        {
            await using EndToEndAuditHarness unenrolledHarness = await EndToEndAuditHarness.StartAsync(
                enrollAuditQueries: false,
                allowQueryAuthorityDigest: false,
                allowUnboundDomainQuery: true,
                removeAuditAuthorityForTenantFallback: false,
                ct);

            string humanToken = unenrolledHarness.MintHumanJwt(HumanSubject, TenantA);
            foreach (string queryType in new[] { GetAgentInteractionStatusQuery.QueryType, GetAgentPostingEvidenceQuery.QueryType })
            {
                unenrolledHarness.ResetObservations();
                using HttpResponseMessage response = await unenrolledHarness.PostDirectHumanQueryAsync(humanToken, TenantA, queryType, ct);
                response.StatusCode.ShouldBe(HttpStatusCode.OK);

                unenrolledHarness.ForwardedRequests.Count.ShouldBe(1);
                ForwardedQueryObservation forwarded = unenrolledHarness.ForwardedRequests[0];
                forwarded.Envelope.CallerAuthority.ShouldBeNull();
                forwarded.WorkloadAssertion.ShouldNotBeNullOrWhiteSpace();
                new JsonWebToken(forwarded.WorkloadAssertion!).TryGetClaim(QueryCallerAuthorityBinding.DigestClaim, out _).ShouldBeFalse();

                string body = await response.Content.ReadAsStringAsync(ct);
                AssertNotAuthorizedPayload(body);
                unenrolledHarness.AuditBackendCalls.ShouldBe(0);
                unenrolledHarness.TenantAccessReadCalls.ShouldBe(0);
                unenrolledHarness.StateReadCalls.ShouldBe(0);
            }

            // Direct /query with workload-only assertion (no CallerAuthority / no digest binding) across all 9 queries -> NotAuthorized, zero reads.
            string unboundToken = unenrolledHarness.IssueUnboundAgentsDomainQueryToken();
            foreach (string queryType in AgentsHostComposition.EnrolledAuditQueryTypes)
            {
                unenrolledHarness.ResetObservations();
                QueryEnvelope workloadOnlyEnvelope = CreateDirectQueryEnvelope(queryType, callerAuthority: null);
                QueryResult workloadOnlyResult = await unenrolledHarness.PostDirectToAgentsQueryAsync(workloadOnlyEnvelope, unboundToken, ct);
                workloadOnlyResult.Success.ShouldBeTrue();
                AssertNotAuthorizedPayload(workloadOnlyResult.GetPayload().GetRawText());
                unenrolledHarness.AuditBackendCalls.ShouldBe(0);
                unenrolledHarness.TenantAccessReadCalls.ShouldBe(0);
                unenrolledHarness.StateReadCalls.ShouldBe(0);
            }
        }

        // 3 & 4. Sequential non-overlapping scope: direct /query with bound-owner-query or delegated-owner-query (null OriginatingContext) across all 9 queries.
        {
            await using EndToEndAuditHarness boundHarness = await EndToEndAuditHarness.StartAsync(
                enrollAuditQueries: true,
                allowQueryAuthorityDigest: true,
                allowUnboundDomainQuery: false,
                removeAuditAuthorityForTenantFallback: false,
                ct);

            foreach (string queryType in AgentsHostComposition.EnrolledAuditQueryTypes)
            {
                QueryEnvelope[] nonHumanOriginEnvelopes =
                [
                    CreateDirectQueryEnvelope(
                        queryType,
                        callerAuthority: new QueryCallerAuthority("bound-owner-query", [], [])),
                    CreateDirectQueryEnvelope(
                        queryType,
                        callerAuthority: new QueryCallerAuthority("delegated-owner-query", [], ["query:read"]) { OriginatingContext = null },
                        isDelegated: true,
                        authenticatedWorkloadId: OwnerCallerWorkload),
                ];

                foreach (QueryEnvelope envelope in nonHumanOriginEnvelopes)
                {
                    boundHarness.ResetObservations();
                    string boundToken = boundHarness.IssueBoundAgentsDomainQueryToken(envelope);
                    QueryResult result = await boundHarness.PostDirectToAgentsQueryAsync(envelope, boundToken, ct);
                    result.Success.ShouldBeTrue();
                    AssertNotAuthorizedPayload(result.GetPayload().GetRawText());
                    boundHarness.AuditBackendCalls.ShouldBe(0);
                    boundHarness.TenantAccessReadCalls.ShouldBe(0);
                    boundHarness.StateReadCalls.ShouldBe(0);
                }
            }
        }
    }

    [Fact]
    public async Task CrossTenantIsolationAndTamperedDigestDenyAuditQueriesBeforeReads()
    {
        CancellationToken ct = TestContext.Current.CancellationToken;
        await using EndToEndAuditHarness harness = await EndToEndAuditHarness.StartAsync(
            enrollAuditQueries: true,
            allowQueryAuthorityDigest: true,
            allowUnboundDomainQuery: false,
            removeAuditAuthorityForTenantFallback: false,
            ct);

        // 1. Foreign-tenant gateway caller (JWT grants tenant-b, requests tenant-a) -> 403, zero Agents calls.
        harness.ResetObservations();
        string foreignTenantToken = harness.MintHumanJwt(HumanSubject, TenantB);
        using (HttpResponseMessage foreignResponse = await harness.PostDirectHumanQueryAsync(
            foreignTenantToken, TenantA, GetAgentInteractionStatusQuery.QueryType, ct))
        {
            foreignResponse.StatusCode.ShouldBe(HttpStatusCode.Forbidden);
        }

        harness.ForwardedRequests.ShouldBeEmpty();
        harness.AuditBackendCalls.ShouldBe(0);
        harness.TenantAccessReadCalls.ShouldBe(0);
        harness.StateReadCalls.ShouldBe(0);

        // 2. Foreign-tenant and foreign-PrincipalId delegated callers -> 403, zero Agents calls.
        harness.ResetObservations();
        using (HttpResponseMessage foreignDelegatedTenant = await harness.PostDelegatedOwnerQueryAsync(
            callerWorkload: OwnerCallerWorkload,
            principalId: HumanSubject,
            originatingTenant: TenantA,
            originatingUserId: HumanSubject,
            queryTenant: TenantB,
            queryType: GetAgentInteractionStatusQuery.QueryType,
            corruptProof: false,
            ct))
        {
            foreignDelegatedTenant.StatusCode.ShouldBe(HttpStatusCode.Forbidden);
        }

        harness.ForwardedRequests.ShouldBeEmpty();
        harness.AuditBackendCalls.ShouldBe(0);
        harness.TenantAccessReadCalls.ShouldBe(0);
        harness.StateReadCalls.ShouldBe(0);

        harness.ResetObservations();
        using (HttpResponseMessage foreignDelegatedPrincipal = await harness.PostDelegatedOwnerQueryAsync(
            callerWorkload: OwnerCallerWorkload,
            principalId: OtherSubject,
            originatingTenant: TenantA,
            originatingUserId: HumanSubject,
            queryTenant: TenantA,
            queryType: GetAgentInteractionStatusQuery.QueryType,
            corruptProof: false,
            ct))
        {
            foreignDelegatedPrincipal.StatusCode.ShouldBe(HttpStatusCode.Forbidden);
        }

        harness.ForwardedRequests.ShouldBeEmpty();
        harness.AuditBackendCalls.ShouldBe(0);
        harness.TenantAccessReadCalls.ShouldBe(0);
        harness.StateReadCalls.ShouldBe(0);

        // 3. Tampered wire fields (including stripping or mutating CallerAuthority) after direct gateway signing ->
        // DomainQueryDispatcher returns safe-denial (gateway maps to 404 NotFound) before Agents handler, with zero reads.
        string validHumanToken = harness.MintHumanJwt(HumanSubject, TenantA);
        (string Field, Func<QueryEnvelope, QueryEnvelope> Mutate)[] wireMutations =
        [
            ("TenantId", static q => q with { TenantId = TenantB }),
            ("UserId", static q => q with { UserId = OtherSubject }),
            ("OriginalActorId", static q => q with { OriginalActorId = OtherSubject }),
            ("QueryType", static q => q with { QueryType = GetAgentAuditAvailabilityQuery.QueryType }),
            ("AggregateId", static q => q with { AggregateId = "interaction-tampered" }),
            ("CallerAuthorityNull", static q => q with { CallerAuthority = null }),
            ("CallerAuthorityMutated", static q => q with { CallerAuthority = new QueryCallerAuthority("authenticated-caller", ["TamperedRole"], ["query:read"]) }),
        ];

        foreach ((string field, Func<QueryEnvelope, QueryEnvelope> mutate) in wireMutations)
        {
            harness.ResetObservations();
            harness.WireTamper = mutate;
            try
            {
                using HttpResponseMessage tamperedResponse = await harness.PostDirectHumanQueryAsync(
                    validHumanToken, TenantA, GetAgentInteractionStatusQuery.QueryType, ct);
                tamperedResponse.StatusCode.ShouldBe(HttpStatusCode.NotFound, $"Tampered '{field}' must map safe-denial to 404 NotFound.");
                harness.ForwardedRequests.Count.ShouldBe(1);
                harness.ForwardedRequests[0].AgentsResponseStatusCode.ShouldBe(HttpStatusCode.OK);
                harness.ForwardedRequests[0].AgentsQueryResult.ShouldNotBeNull();
                harness.ForwardedRequests[0].AgentsQueryResult!.Success.ShouldBeFalse();
                harness.ForwardedRequests[0].AgentsQueryResult!.ErrorMessage.ShouldBe("safe-denial");
                harness.AuditBackendCalls.ShouldBe(0);
                harness.TenantAccessReadCalls.ShouldBe(0);
                harness.StateReadCalls.ShouldBe(0);
            }
            finally
            {
                harness.WireTamper = null;
            }
        }

        // 4. Tampered wire OriginatingContext after delegated owner-authority gateway signing -> safe-denial (404), zero reads.
        harness.ResetObservations();
        harness.WireTamper = static q => q with
        {
            CallerAuthority = q.CallerAuthority! with
            {
                OriginatingContext = q.CallerAuthority!.OriginatingContext! with { OriginalActorId = OtherSubject },
            },
        };
        try
        {
            using HttpResponseMessage tamperedDelegated = await harness.PostDelegatedOwnerQueryAsync(
                callerWorkload: OwnerCallerWorkload,
                principalId: HumanSubject,
                originatingTenant: TenantA,
                originatingUserId: HumanSubject,
                queryTenant: TenantA,
                queryType: GetAgentInteractionStatusQuery.QueryType,
                corruptProof: false,
                ct);
            tamperedDelegated.StatusCode.ShouldBe(HttpStatusCode.NotFound);
            harness.ForwardedRequests.Count.ShouldBe(1);
            harness.ForwardedRequests[0].AgentsResponseStatusCode.ShouldBe(HttpStatusCode.OK);
            harness.ForwardedRequests[0].AgentsQueryResult.ShouldNotBeNull();
            harness.ForwardedRequests[0].AgentsQueryResult!.Success.ShouldBeFalse();
            harness.ForwardedRequests[0].AgentsQueryResult!.ErrorMessage.ShouldBe("safe-denial");
            harness.AuditBackendCalls.ShouldBe(0);
            harness.TenantAccessReadCalls.ShouldBe(0);
            harness.StateReadCalls.ShouldBe(0);
        }
        finally
        {
            harness.WireTamper = null;
        }
    }

    [Fact]
    public async Task AclBindingRefusedWorkloadGrantBlocksAuditQueriesBeforeAgentsHandler()
    {
        CancellationToken ct = TestContext.Current.CancellationToken;
        (string Scenario, bool AllowDigest, string GrantDomain, string GrantTenant)[] refusedGrantCases =
        [
            ("missing-allowQueryAuthorityDigest", false, AgentsHostComposition.AuditQueryDomain, TenantA),
            ("mismatched-domain", true, "other-domain", TenantA),
            ("mismatched-tenant", true, AgentsHostComposition.AuditQueryDomain, TenantB),
        ];

        foreach ((string scenario, bool allowDigest, string grantDomain, string grantTenant) in refusedGrantCases)
        {
            await using EndToEndAuditHarness harness = await EndToEndAuditHarness.StartAsync(
                enrollAuditQueries: true,
                allowQueryAuthorityDigest: allowDigest,
                allowUnboundDomainQuery: false,
                removeAuditAuthorityForTenantFallback: false,
                ct,
                grantDomainOverride: grantDomain,
                grantTenantOverride: grantTenant);

            string humanToken = harness.MintHumanJwt(HumanSubject, TenantA);
            using HttpResponseMessage response = await harness.PostDirectHumanQueryAsync(
                humanToken, TenantA, GetAgentInteractionStatusQuery.QueryType, ct);

            response.StatusCode.ShouldBe(HttpStatusCode.InternalServerError, $"Binding-refused scenario '{scenario}' must fail with 500.");
            harness.ForwardedRequests.Count.ShouldBe(1);
            harness.ForwardedRequests[0].WorkloadAssertion.ShouldBeNull($"Gateway must not attach an assertion when grant refuses ({scenario}).");
            harness.ForwardedRequests[0].AgentsResponseStatusCode.ShouldBe(HttpStatusCode.Unauthorized);
            harness.AuditBackendCalls.ShouldBe(0);
            harness.TenantAccessReadCalls.ShouldBe(0);
            harness.StateReadCalls.ShouldBe(0);
        }
    }

    private static QueryEnvelope CreateDirectQueryEnvelope(
        string queryType,
        QueryCallerAuthority? callerAuthority,
        bool isDelegated = false,
        string? authenticatedWorkloadId = null) =>
        new(
            tenantId: TenantA,
            domain: AgentsHostComposition.AuditQueryDomain,
            aggregateId: InteractionId,
            queryType: queryType,
            payload: "{}"u8.ToArray(),
            correlationId: "corr-direct-" + Guid.NewGuid().ToString("N"),
            userId: HumanSubject,
            entityId: InteractionId,
            isGlobalAdmin: false,
            paging: null,
            originalActorId: HumanSubject,
            authenticatedWorkloadId: authenticatedWorkloadId,
            isDelegated: isDelegated,
            scopes: null,
            audience: null,
            delegationId: null)
        {
            CallerAuthority = callerAuthority,
        };

    private static void AssertAuthorizedQueryResponse(string rawJson, string queryType)
    {
        using JsonDocument doc = JsonDocument.Parse(rawJson);
        JsonElement data = doc.RootElement.TryGetProperty("data", out JsonElement dataElement)
            ? dataElement
            : doc.RootElement;
        string payloadText = data.GetRawText();
        payloadText.ShouldNotContain("NotAuthorized", Case.Insensitive, $"Authorized query '{queryType}' returned NotAuthorized: {payloadText}");
    }

    private static void AssertNotAuthorizedPayload(string rawJson)
    {
        using JsonDocument doc = JsonDocument.Parse(rawJson);
        JsonElement data = doc.RootElement.TryGetProperty("data", out JsonElement dataElement)
            ? dataElement
            : doc.RootElement;
        data.GetRawText().ShouldContain("NotAuthorized");
    }

    private sealed record ForwardedQueryObservation(
        QueryEnvelope Envelope,
        string? WorkloadAssertion,
        HttpStatusCode AgentsResponseStatusCode,
        QueryResult? AgentsQueryResult);

    private sealed class EndToEndAuditHarness : IAsyncDisposable
    {
        private readonly string _tempDir;
        private readonly RSA _humanSigningKey;
        private readonly RSA _ownerProofKey;
        private readonly string _ownerProofPrivateKeyBase64;
        private readonly string _gatewayClientSecret;
        private readonly string _ownerClientSecret;
        private readonly string _unenrolledOwnerClientSecret;
        private readonly string _rogueClientSecret;
        private readonly string _humanIssuer = "https://human-identity.example.test";
        private readonly WorkloadBindingAuthority _authority;
        private readonly ProtectionInstallationScope _protection;
        private readonly WebApplication _agentsHost;
        private readonly WebApplicationFactory<platformseed::Program> _gatewayFactory;
        private readonly HttpClient _gatewayClient;
        private readonly HttpClient _agentsClient;
        private readonly List<ForwardedQueryObservation> _forwarded = [];
        private readonly List<AgentAuditReadTarget> _observedAuditTargets = [];
        private readonly List<(string TenantId, string Subject)> _observedTenantAccessReads = [];
        private int _auditBackendCalls;
        private int _tenantAccessReadCalls;
        private int _stateReadCalls;

        private EndToEndAuditHarness(
            string tempDir,
            RSA humanSigningKey,
            RSA ownerProofKey,
            string gatewayClientSecret,
            string ownerClientSecret,
            string unenrolledOwnerClientSecret,
            string rogueClientSecret,
            WorkloadBindingAuthority authority,
            ProtectionInstallationScope protection,
            WebApplication agentsHost,
            WebApplicationFactory<platformseed::Program> gatewayFactory,
            HttpClient gatewayClient,
            HttpClient agentsClient)
        {
            _tempDir = tempDir;
            _humanSigningKey = humanSigningKey;
            _ownerProofKey = ownerProofKey;
            _ownerProofPrivateKeyBase64 = Convert.ToBase64String(ownerProofKey.ExportPkcs8PrivateKey());
            _gatewayClientSecret = gatewayClientSecret;
            _ownerClientSecret = ownerClientSecret;
            _unenrolledOwnerClientSecret = unenrolledOwnerClientSecret;
            _rogueClientSecret = rogueClientSecret;
            _authority = authority;
            _protection = protection;
            _agentsHost = agentsHost;
            _gatewayFactory = gatewayFactory;
            _gatewayClient = gatewayClient;
            _agentsClient = agentsClient;
        }

        public IReadOnlyList<ForwardedQueryObservation> ForwardedRequests => _forwarded;

        public IReadOnlyList<AgentAuditReadTarget> ObservedAuditTargets => _observedAuditTargets;

        public IReadOnlyList<(string TenantId, string Subject)> ObservedTenantAccessReads => _observedTenantAccessReads;

        public int AuditBackendCalls => Volatile.Read(ref _auditBackendCalls);

        public int TenantAccessReadCalls => Volatile.Read(ref _tenantAccessReadCalls);

        public int StateReadCalls => Volatile.Read(ref _stateReadCalls);

        public bool DenyAuditBackend { get; set; }

        public Func<QueryEnvelope, QueryEnvelope>? WireTamper { get; set; }

        public void ResetObservations()
        {
            _forwarded.Clear();
            _observedAuditTargets.Clear();
            _observedTenantAccessReads.Clear();
            Volatile.Write(ref _auditBackendCalls, 0);
            Volatile.Write(ref _tenantAccessReadCalls, 0);
            Volatile.Write(ref _stateReadCalls, 0);
        }

        public static async Task<EndToEndAuditHarness> StartAsync(
            bool enrollAuditQueries,
            bool allowQueryAuthorityDigest,
            bool allowUnboundDomainQuery,
            bool removeAuditAuthorityForTenantFallback,
            CancellationToken cancellationToken,
            string? grantDomainOverride = null,
            string? grantTenantOverride = null)
        {
            string tempDir = Path.Combine(Path.GetTempPath(), "ext-host-1-audit-auth-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(tempDir);

            RSA? humanSigningKey = null;
            RSA? ownerProofKey = null;
            ProtectionInstallationScope? protection = null;
            WebApplication? agentsHost = null;
            WebApplicationFactory<platformseed::Program>? gatewayFactory = null;
            HttpClient? agentsClient = null;
            HttpClient? gatewayClient = null;

            try
            {
                (Dictionary<string, string?> composedEventStoreConfig, Dictionary<string, string?> composedAgentsConfig) =
                    await EvaluateCompositionConfigAsync(tempDir, cancellationToken);

                humanSigningKey = RSA.Create(2048);
                ownerProofKey = RSA.Create(2048);
                string gatewayClientSecret = Convert.ToHexString(RandomNumberGenerator.GetBytes(32));
                string ownerClientSecret = Convert.ToHexString(RandomNumberGenerator.GetBytes(32));
                string unenrolledOwnerClientSecret = Convert.ToHexString(RandomNumberGenerator.GetBytes(32));
                string rogueClientSecret = Convert.ToHexString(RandomNumberGenerator.GetBytes(32));
                FakeTimeProvider clock = new(DateTimeOffset.UtcNow);

                string pfxPath = Path.Combine(tempDir, "workload-authority.pfx");
                using (RSA authorityKey = RSA.Create(2048))
                {
                    CertificateRequest certRequest = new("CN=agents-audit-workload-authority", authorityKey, HashAlgorithmName.SHA256, RSASignaturePadding.Pkcs1);
                    certRequest.CertificateExtensions.Add(new X509KeyUsageExtension(X509KeyUsageFlags.DigitalSignature, true));
                    using X509Certificate2 cert = certRequest.CreateSelfSigned(DateTimeOffset.UtcNow.AddHours(-1), DateTimeOffset.UtcNow.AddDays(1));
                    await File.WriteAllBytesAsync(pfxPath, cert.Export(X509ContentType.Pkcs12), cancellationToken);
                }

                string workloadIssuer = "https://workload-authority.example.test/workload-authority";
                string effectiveGrantDomain = grantDomainOverride ?? AgentsHostComposition.AuditQueryDomain;
                string effectiveGrantTenant = grantTenantOverride ?? TenantA;

                WorkloadAuthorityOptions authorityOptions = new()
                {
                    Enabled = true,
                    NonconformingDevelopmentFixture = true,
                    Issuer = workloadIssuer,
                    KeyId = "agents-audit-key-1",
                    SigningCertificatePath = pfxPath,
                    Grants =
                    [
                        new WorkloadAuthorityGrant
                        {
                            GrantId = "grant-eventstore-to-agents",
                            Revision = 1,
                            ClientId = "eventstore",
                            Workload = "eventstore",
                            Audience = "agents",
                            Surface = "service",
                            ClientSecretSha256 = Sha256Hex(gatewayClientSecret),
                            NotBefore = DateTimeOffset.UtcNow.AddMinutes(-5),
                            ExpiresAt = DateTimeOffset.UtcNow.AddHours(1),
                            Operations = [EventStoreWorkloadOperations.DomainServiceQuery],
                            AllowQueryAuthorityDigest = allowQueryAuthorityDigest,
                            AllowUnbound = allowUnboundDomainQuery,
                            Bindings = new Dictionary<string, string[]>(StringComparer.Ordinal)
                            {
                                [EventStoreWorkloadAuthenticationDefaults.TenantBindingClaimType] = [effectiveGrantTenant],
                                [EventStoreWorkloadAuthenticationDefaults.DomainBindingClaimType] = [effectiveGrantDomain],
                            },
                        },
                        new WorkloadAuthorityGrant
                        {
                            GrantId = "grant-eventstore-to-owner-caller",
                            Revision = 1,
                            ClientId = "eventstore",
                            Workload = "eventstore",
                            Audience = OwnerCallerWorkload,
                            Surface = "service",
                            ClientSecretSha256 = Sha256Hex(gatewayClientSecret),
                            NotBefore = DateTimeOffset.UtcNow.AddMinutes(-5),
                            ExpiresAt = DateTimeOffset.UtcNow.AddHours(1),
                            Operations = [EventStoreWorkloadOperations.DomainServiceQuery],
                            AllowQueryAuthorityDigest = true,
                            Bindings = new Dictionary<string, string[]>(StringComparer.Ordinal)
                            {
                                [EventStoreWorkloadAuthenticationDefaults.TenantBindingClaimType] = [TenantA],
                                [EventStoreWorkloadAuthenticationDefaults.DomainBindingClaimType] = ["owner-origin"],
                            },
                        },
                        new WorkloadAuthorityGrant
                        {
                            GrantId = "grant-owner-caller-to-eventstore",
                            Revision = 1,
                            ClientId = OwnerCallerWorkload,
                            Workload = OwnerCallerWorkload,
                            Audience = "eventstore",
                            Surface = "service",
                            ClientSecretSha256 = Sha256Hex(ownerClientSecret),
                            NotBefore = DateTimeOffset.UtcNow.AddMinutes(-5),
                            ExpiresAt = DateTimeOffset.UtcNow.AddHours(1),
                            Operations = [EventStoreWorkloadOperations.GatewayOwnerAuthorityQuery],
                            AllowUnbound = true,
                            Bindings = new Dictionary<string, string[]>(StringComparer.Ordinal),
                        },
                        new WorkloadAuthorityGrant
                        {
                            GrantId = "grant-unenrolled-owner-caller-to-eventstore",
                            Revision = 1,
                            ClientId = UnenrolledOwnerWorkload,
                            Workload = UnenrolledOwnerWorkload,
                            Audience = "eventstore",
                            Surface = "service",
                            ClientSecretSha256 = Sha256Hex(unenrolledOwnerClientSecret),
                            NotBefore = DateTimeOffset.UtcNow.AddMinutes(-5),
                            ExpiresAt = DateTimeOffset.UtcNow.AddHours(1),
                            Operations = [EventStoreWorkloadOperations.GatewayOwnerAuthorityQuery],
                            AllowUnbound = true,
                            Bindings = new Dictionary<string, string[]>(StringComparer.Ordinal),
                        },
                        new WorkloadAuthorityGrant
                        {
                            GrantId = "grant-rogue-caller-to-eventstore",
                            Revision = 1,
                            ClientId = RogueCallerWorkload,
                            Workload = RogueCallerWorkload,
                            Audience = "eventstore",
                            Surface = "service",
                            ClientSecretSha256 = Sha256Hex(rogueClientSecret),
                            NotBefore = DateTimeOffset.UtcNow.AddMinutes(-5),
                            ExpiresAt = DateTimeOffset.UtcNow.AddHours(1),
                            Operations = [EventStoreWorkloadOperations.GatewayOwnerAuthorityQuery],
                            AllowUnbound = true,
                            Bindings = new Dictionary<string, string[]>(StringComparer.Ordinal),
                        },
                    ],
                };

                IOptionsMonitor<WorkloadAuthorityOptions> optionsMonitor = Substitute.For<IOptionsMonitor<WorkloadAuthorityOptions>>();
                optionsMonitor.CurrentValue.Returns(authorityOptions);
                IHostEnvironment devEnv = Substitute.For<IHostEnvironment>();
                devEnv.EnvironmentName.Returns(Environments.Development);
                WorkloadBindingAuthority authority = new(optionsMonitor, devEnv, TimeProvider.System);

                OpenIdConnectConfiguration workloadOidc = BuildOidcConfig(workloadIssuer, authority.GetPublicKeys()!);
                OpenIdConnectConfiguration humanOidc = BuildHumanOidcConfig("https://human-identity.example.test", humanSigningKey);
                AgentsAuditRouteCatalogAuthority routeCatalog = new();

                EndToEndAuditHarness? self = null;

                // 1. Start real Hexalith.Platform.Agents.Host on TestServer using AgentsHostComposition-emitted config.
                WebApplicationBuilder agentsBuilder = WebApplication.CreateBuilder(new WebApplicationOptions
                {
                    EnvironmentName = Environments.Development,
                });
                agentsBuilder.WebHost.UseTestServer();
                agentsBuilder.Logging.ClearProviders();
                agentsBuilder.Configuration.AddInMemoryCollection(composedAgentsConfig);
                agentsBuilder.Configuration.AddInMemoryCollection(new Dictionary<string, string?>
                {
                    ["APP_API_TOKEN"] = AgentsChannelToken,
                    ["Authentication:WorkloadJwtBearer:Authority"] = workloadIssuer,
                    ["Authentication:WorkloadJwtBearer:Issuer"] = workloadIssuer,
                    ["Authentication:WorkloadJwtBearer:Audience"] = composedAgentsConfig["Authentication:Workload:Audience"],
                    ["Authentication:WorkloadJwtBearer:AllowedAlgorithms:0"] = "RS256",
                    ["Authentication:WorkloadJwtBearer:ValidAudiences:0"] = composedAgentsConfig["Authentication:Workload:Audience"],
                });

                IAgentDependencyAvailability availability = Substitute.For<IAgentDependencyAvailability>();
                availability.Check(Arg.Any<string>()).Returns((DependencyNotAvailable?)null);
                agentsBuilder.AddPlatformAgentsHost(availability: availability);
                agentsBuilder.Services.Replace(ServiceDescriptor.Singleton<TimeProvider>(clock));
                agentsBuilder.Services.Replace(ServiceDescriptor.Singleton<IRouteCatalogAuthority>(routeCatalog));
                agentsBuilder.Services.Configure<RouteCatalogHostOptions>(options =>
                    options.Identity = new RouteCatalogHostIdentity("agents", "agents", "agents-audit-inventory", "agents-audit-topology", "agents-audit-auth"));

                IPlatformAuditAuthorizationBackend auditBackend = Substitute.For<IPlatformAuditAuthorizationBackend>();
                auditBackend.AuthorizeReadAsync(Arg.Any<AgentAuditReadTarget>(), Arg.Any<CancellationToken>())
                    .Returns(call =>
                    {
                        AgentAuditReadTarget target = call.Arg<AgentAuditReadTarget>();
                        Interlocked.Increment(ref self!._auditBackendCalls);
                        self._observedAuditTargets.Add(target);
                        return self.DenyAuditBackend
                            ? Task.FromResult<AgentInteractionAuditGrant?>(null)
                            : Task.FromResult<AgentInteractionAuditGrant?>(CreateGrantForTarget(target, clock));
                    });
                agentsBuilder.Services.Replace(ServiceDescriptor.Singleton(auditBackend));

                ITenantAccessReader tenantAccessReader = Substitute.For<ITenantAccessReader>();
                tenantAccessReader.ReadAsync(Arg.Any<string>(), Arg.Any<string>(), Arg.Any<string>(), Arg.Any<CancellationToken>())
                    .Returns(call =>
                    {
                        string tenantId = call.ArgAt<string>(0);
                        string subject = call.ArgAt<string>(1);
                        Interlocked.Increment(ref self!._tenantAccessReadCalls);
                        self._observedTenantAccessReads.Add((tenantId, subject));
                        DateTimeOffset now = clock.GetUtcNow();
                        CurrentHumanActorEvidence actor = new(tenantId, subject, "actor-" + subject, "party-" + subject, 1, 1, now, now.AddMinutes(5));
                        return Task.FromResult(new TenantAccessReadResult(AgentInteractionGateOutcome.Satisfied, true)
                        {
                            Authority = new AgentAuthorityValidity(clock, now, now.AddMinutes(5)),
                            CurrentActor = actor,
                        });
                    });
                agentsBuilder.Services.Replace(ServiceDescriptor.Singleton(tenantAccessReader));

                IAgentInteractionAuditStateReader stateReader = Substitute.For<IAgentInteractionAuditStateReader>();
                stateReader.ReadAsync(Arg.Any<string>(), Arg.Any<string>(), Arg.Any<CancellationToken>())
                    .Returns(call =>
                    {
                        string tenantId = call.ArgAt<string>(0);
                        string aggregateId = call.ArgAt<string>(1);
                        Interlocked.Increment(ref self!._stateReadCalls);
                        AgentInteractionState state = new()
                        {
                            IsRequested = true,
                            AgentInteractionId = aggregateId,
                            Status = AgentInteractionStatus.Authorized,
                            CallerPartyId = "party-caller",
                            SourceConversationId = ConversationId,
                        };
                        return Task.FromResult(AgentInteractionAuditStateReadResult.Available(tenantId, aggregateId, state, isFresh: true));
                    });
                agentsBuilder.Services.Replace(ServiceDescriptor.Singleton(stateReader));

                if (removeAuditAuthorityForTenantFallback)
                {
                    agentsBuilder.Services.RemoveAll<IAgentInteractionAuditAuthority>();
                }

                agentsBuilder.Services.PostConfigure<JwtBearerOptions>(EventStoreWorkloadAuthenticationDefaults.WorkloadScheme, options =>
                {
                    options.ConfigurationManager = new StaticConfigurationManager<OpenIdConnectConfiguration>(workloadOidc);
                    options.TokenValidationParameters.ClockSkew = TimeSpan.Zero;
                });

                agentsHost = agentsBuilder.Build();
                agentsHost.UsePlatformAgentsHost();
                await agentsHost.StartAsync(cancellationToken);
                agentsClient = agentsHost.GetTestClient();

                // 2. Start real EventStore gateway (platformseed::Program) using AgentsHostComposition-emitted config.
                protection = new ProtectionInstallationScope(tempDir);
                string ownerPublicKeyBase64 = Convert.ToBase64String(ownerProofKey.ExportSubjectPublicKeyInfo());
                Dictionary<string, string?> gatewayConfig = new(composedEventStoreConfig, StringComparer.Ordinal);
                if (!enrollAuditQueries)
                {
                    foreach (string key in gatewayConfig.Keys
                        .Where(static k => k.StartsWith("Authentication:QueryAuthority:RequiredQueries:", StringComparison.Ordinal))
                        .ToArray())
                    {
                        gatewayConfig.Remove(key);
                    }
                }

                Dictionary<string, string?> testAuthOverlay = new(StringComparer.Ordinal)
                {
                    ["APP_API_TOKEN"] = GatewayChannelToken,
                    ["Dapr:DeclarativeSubscriptions"] = "true",
                    ["EventStore:OpenApi:Enabled"] = "false",
                    ["Authentication:JwtBearer:Authority"] = "https://human-identity.example.test",
                    ["Authentication:JwtBearer:Issuer"] = "https://human-identity.example.test",
                    ["Authentication:JwtBearer:Audience"] = "hexalith-eventstore",
                    ["Authentication:JwtBearer:AllowedAlgorithms:0"] = "RS256",
                    ["Authentication:JwtBearer:ValidAudiences:0"] = "hexalith-eventstore",
                    ["Authentication:JwtBearer:RequireHttpsMetadata"] = "false",
                    ["Authentication:WorkloadJwtBearer:Authority"] = workloadIssuer,
                    ["Authentication:WorkloadJwtBearer:Issuer"] = workloadIssuer,
                    ["Authentication:WorkloadJwtBearer:Audience"] = gatewayConfig["Authentication:DaprInternal:Audience"],
                    ["Authentication:WorkloadJwtBearer:AllowedAlgorithms:0"] = "RS256",
                    ["Authentication:WorkloadJwtBearer:ValidAudiences:0"] = gatewayConfig["Authentication:DaprInternal:Audience"],
                    ["Authentication:WorkloadJwtBearer:RequireHttpsMetadata"] = "false",
                    ["Authentication:DaprInternal:AllowedCallers:0"] = OwnerCallerWorkload,
                    ["Authentication:DaprInternal:AllowedCallers:1"] = UnenrolledOwnerWorkload,
                    ["Authentication:WorkloadIssuer:ClientSecret"] = gatewayClientSecret,
                    ["Authentication:WorkloadIssuer:TokenEndpoint"] = workloadIssuer + "/token",
                    [$"Authentication:BoundOwnerQuery:AllowedQueries:{OwnerCallerWorkload}"] = string.Join(',', AgentsHostComposition.EnrolledAuditQueryTypes),
                    [$"Authentication:BoundStreamRead:PublicKeys:{OwnerCallerWorkload}"] = ownerPublicKeyBase64,
                };
                foreach ((string key, string? value) in testAuthOverlay)
                {
                    gatewayConfig[key] = value;
                }

                WebApplication capturedAgentsHost = agentsHost;
                gatewayFactory = new WebApplicationFactory<platformseed::Program>()
                    .WithWebHostBuilder(builder =>
                    {
                        builder.UseEnvironment(Environments.Development);
                        builder.ConfigureLogging(logging => logging.ClearProviders());
                        builder.ConfigureAppConfiguration((_, cfg) =>
                        {
                            cfg.AddInMemoryCollection(protection.Configuration);
                            cfg.AddInMemoryCollection(gatewayConfig);
                        });
                        builder.ConfigureServices(services =>
                        {
                            // Neutralize only AdminOperationalIndexHostedService (requires a live Dapr sidecar) without fragile positional indexing.
                            for (int i = 0; i < services.Count; i++)
                            {
                                ServiceDescriptor descriptor = services[i];
                                if (descriptor.ServiceType == typeof(IHostedService))
                                {
                                    if (descriptor.ImplementationType?.Name == "AdminOperationalIndexHostedService")
                                    {
                                        services[i] = ServiceDescriptor.Singleton<IHostedService>(NoOpHostedService.Instance);
                                    }
                                    else if (descriptor.ImplementationFactory is { } factory)
                                    {
                                        services[i] = ServiceDescriptor.Singleton<IHostedService>(sp =>
                                        {
                                            object instance = factory(sp);
                                            return instance.GetType().Name == "AdminOperationalIndexHostedService"
                                                ? NoOpHostedService.Instance
                                                : (IHostedService)instance;
                                        });
                                    }
                                }
                            }

                            services.Replace(ServiceDescriptor.Singleton<IRouteCatalogAuthority>(routeCatalog));
                            services.Configure<RouteCatalogHostOptions>(options =>
                            {
                                options.InvocationTransportFactory = transport => transport is DaprToAgentsForwardingHandler
                                    ? new DaprToAgentsForwardingHandler(capturedAgentsHost.GetTestServer().CreateHandler(), () => self!)
                                    : new SocketsHttpHandler { AllowAutoRedirect = false };
                            });

                            services.PostConfigure<JwtBearerOptions>(JwtBearerDefaults.AuthenticationScheme, options =>
                            {
                                options.ConfigurationManager = new StaticConfigurationManager<OpenIdConnectConfiguration>(humanOidc);
                                options.TokenValidationParameters.ClockSkew = TimeSpan.Zero;
                            });
                            services.PostConfigure<JwtBearerOptions>(DaprInternalSchemeName, options =>
                            {
                                options.ConfigurationManager = new StaticConfigurationManager<OpenIdConnectConfiguration>(workloadOidc);
                                options.TokenValidationParameters.ClockSkew = TimeSpan.Zero;
                            });

                            services.AddHttpClient(JwtWorkloadAssertionIssuer.HttpClientName)
                                .ConfigurePrimaryHttpMessageHandler(() => new WorkloadBindingAuthorityHttpHandler(authority));

                            services.AddHttpClient(DomainQueryHttpClientName)
                                .ConfigurePrimaryHttpMessageHandler(() => new DaprToAgentsForwardingHandler(
                                    capturedAgentsHost.GetTestServer().CreateHandler(),
                                    () => self!));
                        });
                    });

                gatewayClient = gatewayFactory.CreateClient();
                self = new EndToEndAuditHarness(
                    tempDir,
                    humanSigningKey,
                    ownerProofKey,
                    gatewayClientSecret,
                    ownerClientSecret,
                    unenrolledOwnerClientSecret,
                    rogueClientSecret,
                    authority,
                    protection,
                    agentsHost,
                    gatewayFactory,
                    gatewayClient,
                    agentsClient);
                return self;
            }
            catch
            {
                gatewayClient?.Dispose();
                agentsClient?.Dispose();
                if (gatewayFactory is not null)
                {
                    await gatewayFactory.DisposeAsync();
                }

                if (agentsHost is not null)
                {
                    await agentsHost.DisposeAsync();
                }

                protection?.Dispose();
                humanSigningKey?.Dispose();
                ownerProofKey?.Dispose();
                if (Directory.Exists(tempDir))
                {
                    Directory.Delete(tempDir, recursive: true);
                }

                throw;
            }
        }

        public string MintHumanJwt(string subject, string tenant)
        {
            DateTime now = DateTime.UtcNow;
            RsaSecurityKey key = new(_humanSigningKey) { KeyId = "human-test-key" };
            SigningCredentials credentials = new(key, SecurityAlgorithms.RsaSha256)
            {
                CryptoProviderFactory = new CryptoProviderFactory { CacheSignatureProviders = false },
            };
            SecurityTokenDescriptor descriptor = new()
            {
                Issuer = _humanIssuer,
                Audience = "hexalith-eventstore",
                IssuedAt = now,
                NotBefore = now.AddSeconds(-5),
                Expires = now.AddMinutes(5),
                SigningCredentials = credentials,
                Claims = new Dictionary<string, object>(StringComparer.Ordinal)
                {
                    ["sub"] = subject,
                    ["eventstore:tenant"] = tenant,
                    ["eventstore:domain"] = AgentsHostComposition.AuditQueryDomain,
                    ["eventstore:permission"] = "query:read",
                    [RouteCatalogSurfacePolicy.ClaimType] = "ui",
                },
            };
            return new JsonWebTokenHandler().CreateToken(descriptor);
        }

        public async Task<HttpResponseMessage> PostDirectHumanQueryAsync(string humanJwt, string tenant, string queryType, CancellationToken ct)
        {
            using HttpRequestMessage request = new(HttpMethod.Post, "/api/v1/queries");
            request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", humanJwt);
            SubmitQueryRequest body = new(
                Tenant: tenant,
                Domain: AgentsHostComposition.AuditQueryDomain,
                AggregateId: InteractionId,
                QueryType: queryType,
                Payload: JsonSerializer.SerializeToElement(new { }));
            request.Content = JsonContent.Create(body, options: JsonSerializerOptions.Web);
            return await _gatewayClient.SendAsync(request, ct);
        }

        public async Task<HttpResponseMessage> PostDelegatedOwnerQueryAsync(
            string callerWorkload,
            string principalId,
            string originatingTenant,
            string originatingUserId,
            string queryTenant,
            string queryType,
            bool corruptProof,
            CancellationToken ct,
            bool tamperOriginatingAssertion = false,
            bool omitOriginatingContext = false)
        {
            QueryEnvelope? originatingQuery = null;
            string? originatingAssertion = null;
            if (!omitOriginatingContext)
            {
                originatingQuery = new(
                    tenantId: originatingTenant,
                    domain: "owner-origin",
                    aggregateId: "origin-1",
                    queryType: "owner-origin-query",
                    payload: "{}"u8.ToArray(),
                    correlationId: "corr-origin-" + Guid.NewGuid().ToString("N"),
                    userId: originatingUserId,
                    entityId: "origin-1",
                    isGlobalAdmin: false,
                    paging: null,
                    originalActorId: originatingUserId,
                    authenticatedWorkloadId: null,
                    isDelegated: false,
                    scopes: ["query:read"],
                    audience: ["hexalith-eventstore"],
                    delegationId: null)
                {
                    CallerAuthority = new QueryCallerAuthority("authenticated-caller", [], ["query:read"]),
                };

                WorkloadAuthorizationDetails originDetails = new()
                {
                    Audience = OwnerCallerWorkload,
                    Operation = EventStoreWorkloadOperations.DomainServiceQuery,
                    Bindings = new Dictionary<string, string>(QueryCallerAuthorityBinding.Bind(originatingQuery), StringComparer.Ordinal),
                };
                originatingAssertion = _authority.Issue(
                    "eventstore",
                    _gatewayClientSecret,
                    new WorkloadAssertionIssuerOptions().BuildScope(originDetails.Audience, originDetails.Operation),
                    originDetails).ShouldNotBeNull();
                if (tamperOriginatingAssertion)
                {
                    string[] parts = originatingAssertion.Split('.');
                    parts[2] = (parts[2][0] == 'A' ? "B" : "A") + parts[2][1..];
                    originatingAssertion = string.Join('.', parts);
                }
            }

            string callerSecret = callerWorkload switch
            {
                OwnerCallerWorkload => _ownerClientSecret,
                UnenrolledOwnerWorkload => _unenrolledOwnerClientSecret,
                _ => _rogueClientSecret,
            };
            WorkloadAuthorizationDetails callerDetails = new()
            {
                Audience = "eventstore",
                Operation = EventStoreWorkloadOperations.GatewayOwnerAuthorityQuery,
                Bindings = new Dictionary<string, string>(StringComparer.Ordinal),
            };
            string callerAssertion = _authority.Issue(
                callerWorkload,
                callerSecret,
                new WorkloadAssertionIssuerOptions().BuildScope(callerDetails.Audience, callerDetails.Operation),
                callerDetails).ShouldNotBeNull();

            BoundOwnerQueryRequest boundRequest = new(
                Query: new SubmitQueryRequest(
                    Tenant: queryTenant,
                    Domain: AgentsHostComposition.AuditQueryDomain,
                    AggregateId: InteractionId,
                    QueryType: queryType,
                    Payload: JsonSerializer.SerializeToElement(new { })),
                PrincipalId: principalId)
            {
                OriginatingQuery = originatingQuery,
                OriginatingAssertion = originatingAssertion,
            };

            string proof = BoundOwnerQueryProof.Issue(boundRequest, callerWorkload, _ownerProofPrivateKeyBase64, DateTimeOffset.UtcNow);
            if (corruptProof)
            {
                proof = "invalid-proof." + proof;
            }

            using HttpRequestMessage request = new(HttpMethod.Post, "/api/v1/queries/owner-authority/workload");
            request.Headers.Add("dapr-api-token", GatewayChannelToken);
            request.Headers.TryAddWithoutValidation(EventStoreWorkloadAuthenticationDefaults.AssertionHeaderName, callerAssertion);
            request.Headers.TryAddWithoutValidation(BoundOwnerQueryProof.HeaderName, proof);
            request.Content = JsonContent.Create(boundRequest, options: JsonSerializerOptions.Web);
            return await _gatewayClient.SendAsync(request, ct);
        }

        public string IssueUnboundAgentsDomainQueryToken()
        {
            WorkloadAuthorizationDetails details = new()
            {
                Audience = "agents",
                Operation = EventStoreWorkloadOperations.DomainServiceQuery,
                Bindings = new Dictionary<string, string>(StringComparer.Ordinal),
            };
            return _authority.Issue(
                "eventstore",
                _gatewayClientSecret,
                new WorkloadAssertionIssuerOptions().BuildScope(details.Audience, details.Operation),
                details).ShouldNotBeNull();
        }

        public string IssueBoundAgentsDomainQueryToken(QueryEnvelope envelope)
        {
            WorkloadAuthorizationDetails details = new()
            {
                Audience = "agents",
                Operation = EventStoreWorkloadOperations.DomainServiceQuery,
                Bindings = new Dictionary<string, string>(QueryCallerAuthorityBinding.Bind(envelope), StringComparer.Ordinal),
            };
            return _authority.Issue(
                "eventstore",
                _gatewayClientSecret,
                new WorkloadAssertionIssuerOptions().BuildScope(details.Audience, details.Operation),
                details).ShouldNotBeNull();
        }

        public async Task<QueryResult> PostDirectToAgentsQueryAsync(QueryEnvelope envelope, string workloadAssertion, CancellationToken ct)
        {
            using HttpRequestMessage request = new(HttpMethod.Post, "/query");
            request.Headers.Add("dapr-api-token", AgentsChannelToken);
            request.Headers.TryAddWithoutValidation(EventStoreWorkloadAuthenticationDefaults.AssertionHeaderName, workloadAssertion);
            RouteCatalogGenerationReadback readback = await _agentsHost.Services.GetRequiredService<IRouteCatalogAuthority>().ReadbackAsync(ct);
            request.Headers.TryAddWithoutValidation(RouteCatalogInvocationHandler.RootHeader, readback.RootDigest);
            request.Headers.TryAddWithoutValidation(RouteCatalogInvocationHandler.EpochHeader, readback.Epoch.ToString(CultureInfo.InvariantCulture));
            request.Content = JsonContent.Create(envelope, options: JsonSerializerOptions.Web);
            using HttpResponseMessage response = await _agentsClient.SendAsync(request, ct);
            response.StatusCode.ShouldBe(HttpStatusCode.OK);
            return (await response.Content.ReadFromJsonAsync<QueryResult>(JsonSerializerOptions.Web, ct)).ShouldNotBeNull();
        }

        internal void RecordForwarded(ForwardedQueryObservation observation) => _forwarded.Add(observation);

        public async ValueTask DisposeAsync()
        {
            try
            {
                _gatewayClient.Dispose();
                _agentsClient.Dispose();
                await _gatewayFactory.DisposeAsync();
                await _agentsHost.DisposeAsync();
            }
            finally
            {
                _protection.Dispose();
                _humanSigningKey.Dispose();
                _ownerProofKey.Dispose();
                if (Directory.Exists(_tempDir))
                {
                    Directory.Delete(_tempDir, recursive: true);
                }
            }
        }

        private static async Task<(Dictionary<string, string?> EventStore, Dictionary<string, string?> Agents)> EvaluateCompositionConfigAsync(
            string tempDir,
            CancellationToken ct)
        {
            string siblingRoot = Path.Combine(tempDir, "siblings");
            foreach ((string dir, string name) in new (string, string)[]
            {
                ("src/Hexalith.EventStore", "Hexalith.EventStore.csproj"),
                ("src/Hexalith.Tenants", "Hexalith.Tenants.csproj"),
                ("src/Hexalith.Tenants.Api", "Hexalith.Tenants.Api.csproj"),
                ("src/Hexalith.Parties", "Hexalith.Parties.csproj"),
                ("src/Hexalith.Conversations.Server", "Hexalith.Conversations.Server.csproj"),
                ("src/Hexalith.Agents.Server", "Hexalith.Agents.Server.csproj"),
                ("src/Hexalith.Agents.UI", "Hexalith.Agents.UI.csproj"),
            })
            {
                string folder = Path.Combine(siblingRoot, dir);
                Directory.CreateDirectory(folder);
                await File.WriteAllTextAsync(Path.Combine(folder, name), "<Project Sdk=\"Microsoft.NET.Sdk.Web\" />", ct);
            }

            JsonObject profileJson = new()
            {
                ["host"] = "192.168.1.30",
                ["integrationDate"] = "2026-10-08",
                ["partiesBranch"] = "B",
                ["timing"] = new JsonObject { ["L"] = 300, ["S"] = 30, ["O"] = 600, ["H"] = 86400, ["R"] = 604800 },
                ["services"] = new JsonObject
                {
                    ["eventStore"] = siblingRoot,
                    ["tenants"] = siblingRoot,
                    ["parties"] = siblingRoot,
                    ["conversations"] = siblingRoot,
                    ["agents"] = siblingRoot,
                },
                ["currentTenant"] = "ref:current-tenant",
                ["globalAdministrator"] = "ref:global-administrator",
                ["humanIdentity"] = "ref:human-identity",
                ["approverEvidence"] = "ref:approver-evidence",
                ["replay"] = "ref:replay",
                ["recorder"] = "ref:recorder",
                ["worker"] = "ref:worker",
                ["spoolBackend"] = "ref:spool-backend",
                ["replicaCount"] = 3,
                ["failureModel"] = "ref:failure-model",
                ["protectionEngine"] = "ref:protection-engine",
                ["protectionObserver"] = "ref:protection-observer",
                ["partiesBinding"] = "ref:parties-binding",
                ["conversationsBinding"] = "ref:conversations-binding",
            };
            AgentsDeploymentProfileModel profile = AgentsDeploymentProfile.Validate(profileJson.ToJsonString());

            string appDir = Path.Combine(tempDir, "composition-app");
            Directory.CreateDirectory(appDir);
            IDistributedApplicationBuilder builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions
            {
                Args = [],
                AssemblyName = typeof(AgentsAuditQueryCallerAuthorityTests).Assembly.GetName().Name,
                ProjectDirectory = appDir,
                DisableDashboard = true,
                AllowUnsecuredTransport = true,
            });
            builder.Environment.EnvironmentName = Environments.Development;
            AgentsHostComposition.Compose(builder, profile, capabilities: null);

            IResource eventStore = builder.Resources.Single(static r => r.Name == "eventstore");
            IResource agents = builder.Resources.Single(static r => r.Name == "agents");
            return (
                await EvaluateToConfigurationAsync(builder, eventStore, ct),
                await EvaluateToConfigurationAsync(builder, agents, ct));
        }

        private static async Task<Dictionary<string, string?>> EvaluateToConfigurationAsync(
            IDistributedApplicationBuilder builder,
            IResource resource,
            CancellationToken ct)
        {
            Dictionary<string, object> raw = new(StringComparer.Ordinal);
            foreach (EnvironmentCallbackAnnotation callback in resource.Annotations.OfType<EnvironmentCallbackAnnotation>())
            {
                await callback.Callback(new EnvironmentCallbackContext(builder.ExecutionContext, resource, raw, ct)).ConfigureAwait(false);
            }

            Dictionary<string, string?> config = new(StringComparer.Ordinal);
            foreach ((string key, object value) in raw)
            {
                if (value is string text)
                {
                    config[key.Replace("__", ":", StringComparison.Ordinal)] = text;
                }
            }

            return config;
        }

        private static AgentInteractionAuditGrant CreateGrantForTarget(AgentAuditReadTarget target, TimeProvider clock)
        {
            DateTimeOffset now = clock.GetUtcNow();
            AgentAuthorityValidity validity = new(clock, now, now.AddMinutes(5));
            if (target.QueryType == GetAgentPostingEvidenceQuery.QueryType)
            {
                return new AgentInteractionAuditGrant(target, AgentAuditAudience.Participant, validity, ConversationId: ConversationId);
            }

            if (target.QueryType is GetAgentInteractionContextEvidenceQuery.QueryType
                or GetAgentProposalEditEvidenceQuery.QueryType
                or GetAgentProposalRegenerationEvidenceQuery.QueryType
                or GetAgentProposalApprovalEvidenceQuery.QueryType)
            {
                return new AgentInteractionAuditGrant(
                    target,
                    AgentAuditAudience.ComplianceInspector,
                    validity,
                    ConversationId: ConversationId,
                    InspectionCaseId: "case-1");
            }

            return new AgentInteractionAuditGrant(target, AgentAuditAudience.TenantOperations, validity, PartyId: "party-ops");
        }

        private static string Sha256Hex(string value) =>
            Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(value)));

        private static OpenIdConnectConfiguration BuildOidcConfig(string issuer, object publicKeys)
        {
            OpenIdConnectConfiguration config = new() { Issuer = issuer };
            foreach (SecurityKey key in new JsonWebKeySet(JsonSerializer.Serialize(publicKeys)).GetSigningKeys())
            {
                config.SigningKeys.Add(key);
            }

            return config;
        }

        private static OpenIdConnectConfiguration BuildHumanOidcConfig(string issuer, RSA rsa)
        {
            RSAParameters parameters = rsa.ExportParameters(false);
            string jwks = JsonSerializer.Serialize(new
            {
                keys = new[]
                {
                    new
                    {
                        kty = "RSA",
                        use = "sig",
                        alg = "RS256",
                        kid = "human-test-key",
                        n = Base64UrlEncoder.Encode(parameters.Modulus!),
                        e = Base64UrlEncoder.Encode(parameters.Exponent!),
                    },
                },
            });
            OpenIdConnectConfiguration config = new() { Issuer = issuer };
            foreach (SecurityKey key in new JsonWebKeySet(jwks).GetSigningKeys())
            {
                config.SigningKeys.Add(key);
            }

            return config;
        }
    }

    private sealed class NoOpHostedService : IHostedService
    {
        public static readonly NoOpHostedService Instance = new();

        public Task StartAsync(CancellationToken cancellationToken) => Task.CompletedTask;

        public Task StopAsync(CancellationToken cancellationToken) => Task.CompletedTask;
    }

    private sealed class DaprToAgentsForwardingHandler(
        HttpMessageHandler agentsHandler,
        Func<EndToEndAuditHarness> harnessAccessor) : HttpMessageHandler
    {
        protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
        {
            request.RequestUri.ShouldNotBeNull();
            request.RequestUri!.AbsolutePath.ShouldBe("/v1.0/invoke/agents/method/query");

            string rawBody = await request.Content!.ReadAsStringAsync(cancellationToken);
            QueryEnvelope envelope = JsonSerializer.Deserialize<QueryEnvelope>(rawBody, JsonSerializerOptions.Web).ShouldNotBeNull();

            EndToEndAuditHarness harness = harnessAccessor();
            QueryEnvelope wireEnvelope = harness.WireTamper is { } tamper ? tamper(envelope) : envelope;
            string wireJson = harness.WireTamper is not null
                ? JsonSerializer.Serialize(wireEnvelope, JsonSerializerOptions.Web)
                : rawBody;

            string? assertion = request.Headers.TryGetValues(EventStoreWorkloadAuthenticationDefaults.AssertionHeaderName, out IEnumerable<string>? values)
                ? values.SingleOrDefault()
                : null;

            using HttpRequestMessage forwarded = new(HttpMethod.Post, "http://localhost/query")
            {
                Content = new StringContent(wireJson, Encoding.UTF8, "application/json"),
            };
            forwarded.Headers.Add("dapr-api-token", AgentsChannelToken);
            if (!string.IsNullOrEmpty(assertion))
            {
                forwarded.Headers.TryAddWithoutValidation(EventStoreWorkloadAuthenticationDefaults.AssertionHeaderName, assertion);
            }

            foreach (string headerName in new[]
            {
                RouteCatalogInvocationHandler.RootHeader,
                RouteCatalogInvocationHandler.EpochHeader,
                RouteCatalogInvocationHandler.BindingHeader,
            })
            {
                if (request.Headers.TryGetValues(headerName, out IEnumerable<string>? headerValues))
                {
                    forwarded.Headers.TryAddWithoutValidation(headerName, headerValues);
                }
            }

            using HttpClient agentsClient = new(agentsHandler, disposeHandler: false);
            using HttpResponseMessage agentsResponse = await agentsClient.SendAsync(forwarded, cancellationToken);
            byte[] responseBytes = await agentsResponse.Content.ReadAsByteArrayAsync(cancellationToken);
            QueryResult? parsedResult = null;
            if (agentsResponse.StatusCode == HttpStatusCode.OK && responseBytes.Length > 0)
            {
                parsedResult = JsonSerializer.Deserialize<QueryResult>(responseBytes, JsonSerializerOptions.Web);
            }

            harness.RecordForwarded(new ForwardedQueryObservation(wireEnvelope, assertion, agentsResponse.StatusCode, parsedResult));

            HttpResponseMessage copy = new(agentsResponse.StatusCode)
            {
                Content = new ByteArrayContent(responseBytes),
            };
            if (agentsResponse.Content.Headers.ContentType is { } contentType)
            {
                copy.Content.Headers.ContentType = contentType;
            }

            return copy;
        }
    }

    private sealed class WorkloadBindingAuthorityHttpHandler(WorkloadBindingAuthority authority) : HttpMessageHandler
    {
        protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
        {
            string path = request.RequestUri!.AbsolutePath;
            if (request.Method == HttpMethod.Get && path.EndsWith("/.well-known/openid-configuration", StringComparison.Ordinal))
            {
                return JsonResponse(HttpStatusCode.OK, authority.GetMetadata()!);
            }

            if (request.Method == HttpMethod.Get && path.EndsWith("/jwks", StringComparison.Ordinal))
            {
                return JsonResponse(HttpStatusCode.OK, authority.GetPublicKeys()!);
            }

            if (request.Method == HttpMethod.Post && path.EndsWith("/token", StringComparison.Ordinal))
            {
                string formText = await request.Content!.ReadAsStringAsync(cancellationToken);
                Dictionary<string, string> form = ParseForm(formText);
                form.TryGetValue("client_id", out string? clientId);
                form.TryGetValue("client_secret", out string? clientSecret);
                form.TryGetValue("scope", out string? scope);
                form.TryGetValue("authorization_details", out string? authDetailsRaw);

                WorkloadAuthorizationDetails? details = !string.IsNullOrEmpty(authDetailsRaw)
                    ? WorkloadAuthorizationDetails.Decode(authDetailsRaw)
                    : ParseUnboundDetailsFromScope(scope);
                if (details is null || string.IsNullOrEmpty(clientId) || string.IsNullOrEmpty(clientSecret) || string.IsNullOrEmpty(scope))
                {
                    return JsonResponse(HttpStatusCode.BadRequest, new { error = "invalid_request" });
                }

                string? token = authority.Issue(clientId, clientSecret, scope, details);
                return token is null
                    ? JsonResponse(HttpStatusCode.BadRequest, new { error = "invalid_grant" })
                    : JsonResponse(HttpStatusCode.OK, new { token_type = "Bearer", access_token = token });
            }

            return new HttpResponseMessage(HttpStatusCode.NotFound);
        }

        private static Dictionary<string, string> ParseForm(string body)
        {
            Dictionary<string, string> values = new(StringComparer.Ordinal);
            foreach (string pair in body.Split('&', StringSplitOptions.RemoveEmptyEntries))
            {
                string[] parts = pair.Split('=', 2);
                string key = Uri.UnescapeDataString(parts[0].Replace('+', ' '));
                string value = parts.Length == 2 ? Uri.UnescapeDataString(parts[1].Replace('+', ' ')) : string.Empty;
                values[key] = value;
            }

            return values;
        }

        private static WorkloadAuthorizationDetails? ParseUnboundDetailsFromScope(string? scope)
        {
            if (string.IsNullOrWhiteSpace(scope))
            {
                return null;
            }

            string? audience = null;
            string? operation = null;
            foreach (string token in scope.Split(' ', StringSplitOptions.RemoveEmptyEntries))
            {
                if (token.StartsWith(WorkloadAssertionIssuerOptions.DefaultAudienceScopePrefix, StringComparison.Ordinal))
                {
                    audience = token[WorkloadAssertionIssuerOptions.DefaultAudienceScopePrefix.Length..];
                }
                else if (token.StartsWith(WorkloadAssertionIssuerOptions.DefaultOperationScopePrefix, StringComparison.Ordinal))
                {
                    string rawOperation = token[WorkloadAssertionIssuerOptions.DefaultOperationScopePrefix.Length..];
                    operation = rawOperation.Replace('.', ':');
                }
            }

            return string.IsNullOrEmpty(audience) || string.IsNullOrEmpty(operation)
                ? null
                : new WorkloadAuthorizationDetails
                {
                    Audience = audience,
                    Operation = operation,
                    Bindings = new Dictionary<string, string>(StringComparer.Ordinal),
                };
        }

        private static HttpResponseMessage JsonResponse(HttpStatusCode status, object payload) =>
            new(status)
            {
                Content = new StringContent(JsonSerializer.Serialize(payload), Encoding.UTF8, "application/json"),
            };
    }

    private sealed class AgentsAuditRouteCatalogAuthority : IRouteCatalogAuthority
    {
        private readonly CommittedRouteCatalogSnapshot _snapshot = BuildSnapshot();

        public Task<RouteCatalogDispatchLease> AcquireAsync(CancellationToken cancellationToken = default)
        {
            cancellationToken.ThrowIfCancellationRequested();
            return Task.FromResult(new RouteCatalogDispatchLease(_snapshot, static () => Task.CompletedTask));
        }

        public Task<RouteCatalogGenerationReadback> ReadbackAsync(CancellationToken cancellationToken = default)
        {
            cancellationToken.ThrowIfCancellationRequested();
            RouteCatalogEnvelope env = _snapshot.Envelope;
            return Task.FromResult(new RouteCatalogGenerationReadback(
                _snapshot.Epoch,
                env.Generation,
                _snapshot.RootDigest,
                env.RouteFacetDigest,
                env.IdempotencyFacetDigest,
                env.Profile,
                [],
                true));
        }

        public Task PrepareAsync(RouteCatalogActivation candidate, CancellationToken cancellationToken = default) =>
            Task.FromException(new RouteCatalogUnavailableException("Immutable test catalog."));

        public Task<RouteCatalogHostAttestation> ReadyAsync(string attemptId, CancellationToken cancellationToken = default) =>
            Task.FromException<RouteCatalogHostAttestation>(new RouteCatalogUnavailableException("Immutable test catalog."));

        public Task CommitAsync(string attemptId, CancellationToken cancellationToken = default) =>
            Task.FromException(new RouteCatalogUnavailableException("Immutable test catalog."));

        public Task RollbackAsync(RouteCatalogRollbackRequest request, CancellationToken cancellationToken = default) =>
            Task.FromException(new RouteCatalogUnavailableException("Immutable test catalog."));

        public Task ReconcileAsync(RouteCatalogQuiescenceRequest request, CancellationToken cancellationToken = default) =>
            Task.FromException(new RouteCatalogUnavailableException("Immutable test catalog."));

        private static CommittedRouteCatalogSnapshot BuildSnapshot()
        {
            List<RouteContractDeclaration> declarations = [];
            List<RouteCatalogEntry> bindings = [];
            List<RouteOperationContract> operations = [];

            foreach (string queryType in AgentsHostComposition.EnrolledAuditQueryTypes)
            {
                RouteContractDeclaration declaration = new(
                    $"agents-audit-{queryType}",
                    "query",
                    AgentsHostComposition.AuditQueryDomain,
                    queryType,
                    null,
                    "v1",
                    null,
                    "workload",
                    EventStoreOperationIdentifiers.DomainServiceQuery,
                    null,
                    [],
                    new RouteExecutionDeclaration(
                        typeof(AgentInteractionAuditQueryHandlerBase).FullName!,
                        "exact",
                        [queryType],
                        "domain-service",
                        "computed",
                        []));
                RouteOperationContract operation = RouteOperationSchema.Create(
                    declaration,
                    typeof(SubmitQueryRequest),
                    typeof(SubmitQueryResponse),
                    "public",
                    "agent-eligible",
                    JsonSerializerOptions.Web);
                RouteCatalogEntry binding = new(
                    declaration.RouteId,
                    1,
                    RouteCatalogCodec.ComputeDeclarationDigest(declaration),
                    "agents",
                    "query",
                    "v1",
                    declaration.CredentialKind,
                    declaration.Operation,
                    false,
                    "*",
                    operation.Digest);
                declarations.Add(declaration);
                operations.Add(operation);
                bindings.Add(binding);
            }

            RouteCatalogEnvelope envelope = RouteCatalogCodec.Seal(new RouteCatalogEnvelope(
                3,
                1,
                "Development",
                false,
                declarations,
                bindings,
                [],
                string.Empty,
                string.Empty,
                operations,
                []));
            return new CommittedRouteCatalogSnapshot(
                RouteCatalogCodec.Encode(envelope),
                RouteCatalogCodec.ComputeRootDigest(envelope),
                1);
        }
    }

    private sealed class ProtectionInstallationScope : IDisposable
    {
        private readonly string _variable = "HEXALITH_AGENTS_AUDIT_NATIVE_" + Guid.NewGuid().ToString("N").ToUpperInvariant();
        private readonly Dictionary<string, string?> _previous = new(StringComparer.Ordinal);

        public IReadOnlyDictionary<string, string?> Configuration { get; }

        public ProtectionInstallationScope(string directory)
        {
            using ECDsa signing = ECDsa.Create(ECCurve.NamedCurves.nistP256);
            using RSA caKey = RSA.Create(2048);
            CertificateRequest caRequest = new("CN=Agents Audit Component CA", caKey, HashAlgorithmName.SHA256, RSASignaturePadding.Pkcs1);
            caRequest.CertificateExtensions.Add(new X509BasicConstraintsExtension(true, false, 0, true));
            using X509Certificate2 ca = caRequest.CreateSelfSigned(DateTimeOffset.UtcNow.AddDays(-1), DateTimeOffset.UtcNow.AddDays(1));
            (string Path, string Hash) inventory = Write(directory, "inventory.json", "{\"runtime\":{\"currentInventoryAuthorityReference\":\"inventory-authority\"}}"u8.ToArray());
            (string Path, string Hash) copy = Write(directory, "copy.json", "{}"u8.ToArray());
            string credential = Path.Combine(directory, "authority-bearer");
            File.WriteAllText(credential, "component-private-bearer");
            IndependentDaprAuthorityBinding authority = new("private-authority", "file:" + credential, signing.ExportSubjectPublicKeyInfoPem(), "component", TenantA, "1");
            ErasureRootHostInstallation installation = new(
                new ErasureRootInstallation("seed-component", "enrollment", "transit", "heads", new Dictionary<string, string> { [TenantA] = "epoch" })
                {
                    TrustedCaCertificatePem = ca.ExportCertificatePem(),
                },
                "https://seed-native.invalid/",
                "env:" + _variable,
                new Dictionary<string, string> { [TenantA] = "registry-1" },
                authority,
                authority,
                authority,
                authority,
                authority,
                [new(TenantA, "DeletionBatchCapabilitySigningKey", "key-1", "issuer", "audience", "anchor", "1", signing.ExportSubjectPublicKeyInfo(), 1, false)],
                inventory.Path,
                inventory.Hash,
                copy.Path,
                copy.Hash);
            (string Path, string Hash) pinned = Write(directory, "installation.json", JsonSerializer.SerializeToUtf8Bytes(installation));
            Environment.SetEnvironmentVariable(_variable, "component-native-bearer");
            Configuration = new Dictionary<string, string?>
            {
                ["EventStore:PayloadProtection:Enabled"] = "true",
                ["EventStore:PayloadProtection:InstallationFile"] = pinned.Path,
                ["EventStore:PayloadProtection:InstallationSha256"] = pinned.Hash,
                ["EventStore:PayloadProtection:QualificationObserver"] = "true",
            };
            foreach ((string name, string? value) in Configuration)
            {
                string variable = name.Replace(":", "__", StringComparison.Ordinal);
                _previous[variable] = Environment.GetEnvironmentVariable(variable);
                Environment.SetEnvironmentVariable(variable, value);
            }
        }

        private static (string Path, string Hash) Write(string directory, string name, byte[] bytes)
        {
            string path = Path.Combine(directory, name);
            File.WriteAllBytes(path, bytes);
            return (path, Convert.ToHexString(SHA256.HashData(bytes)));
        }

        public void Dispose()
        {
            foreach ((string name, string? value) in _previous)
            {
                Environment.SetEnvironmentVariable(name, value);
            }

            Environment.SetEnvironmentVariable(_variable, null);
        }
    }
}
