# Timesheets Story 6.8 staging operator handoff

The `project-staging` profile prepares a Release staging workflow for one
tenant and Project. Deployment, catalog activation, ingress opening, restart
and rebuild await explicit approval for an exact target and artifact set.
Story 6.8 awaits deployed qualification and evidence recording.

## Artifact identities

| Input | Identity or required disposition |
| --- | --- |
| Platform planning baseline | `895c88296e7ae714af674e2c5f3e86bb968d1cfb` |
| Platform's retained Timesheets reference | `979fff962d437f24541db64b3fc0a0072b784526` |
| Inspected Timesheets workflow and runner source | `f100d2fed37af1bd2ab469b05acae2bc57100dac` |
| EventStore SDK source and package | `b100b81c756c257dd3b58fe21a465890323d1680` and 5.8.0 |
| Timesheets Release dependency graph | .NET 11.0.100, EventStore 5.8.0, Projects Contracts 2.1.1, Parties Contracts 4.0.3, Tenants Contracts 8.1.2 |
| Application chart source | `hexalith-platform` 0.2.0, Git tree `7f1fb47546242f5c4a6e47399bc5d814e2e0f975` |
| Environment chart source | `hexalith-platform-timesheets-environment` 0.2.0, Git tree `6f215c2d072b4059c8dea23f5055f1d7448f5b45` |
| Retained staging release | Release owner to supply final Platform and owner source revisions, registry image digests, package provenance, chart archive and values digests, and a compatible rollback package. |

The chart's `sourceRevision` identifies the retained Timesheets image's source.
The Release owner must bind that revision to the `image.digest`, including
the inspected workflow and supported production host bindings. Retain the
EventStore Gateway and dependency images and their provenance with it.
The [historical operations record](platform-managed-operations.json) contains
the Story 3.6 chart digests and dated target proposal.

## Owner inputs pending

| Owner | Required input |
| --- | --- |
| EventStore | Supported production trust and independent host observation for the Gateway and receiver, a dedicated catalog authority component and authorized pre-readiness control path, exact signed catalog and commit/readback, durable event and projection delivery, opening-generation and promotion proofs, and authoritative owner-stream and checkpoint observations. |
| Timesheets | Release host with approved production catalog integration, complete compiled Server and Projections inventory, eligible Activity Type catalog and authoritative owner histories for opening and rebuild, and an approved populated-comment probe that exercises ledger suppression. |
| Platform | Fresh target identity, staging foundation and required Pod priority, qualified GatewayClass controller and HTTPS listener, private TLS runner path, default-deny policies, Redis TLS and recovery, existing Secret references, the Gateway's required Erasure Root protection binding, exact Gateway merge and live rollout/recovery hooks. |
| Identity | Human and separate workload HTTPS authority/issuer and asymmetric algorithms, authorized OAuth authority client and workload client, scoped human principals and audience, and EventStore-authorized per-envelope signing authority for the private runner. |
| Tenant | The sole enrolled tenant and Project, active contributor Party and membership, eligible Activity Type and Project coverage, designated approver Party IDs for approval and additive correction, plus a distinct named second tenant and approved existing-state isolation fixture. |
| Legal | Tenant decisions for legal hold, retention overrides and comment sensitivity, and authorization for the populated-comment probe and its handling. |
| Release | Final digest-pinned artifacts and provenance, target-bound authorization, named runner identity and bounded hooks, retention locations and finished evidence, and explicit approval for ingress opening and withdrawal. |

The inspected Timesheets host calls
`AddEventStoreDevelopmentDomainCatalog`; the SDK's default
`DevelopmentRouteCatalogTrustValidator` refuses outside Development.
The supported Release receiver and Gateway must register the production trust
validator and independent observations of the loaded image, complete owner
inventory, actual receiver policies and topology. The EventStore owner must
qualify their authority state, lifecycle and readback. The chart supplies
the `Production` catalog profile and state coordinates for that integration.
The Release owner verifies native committed readback before setting
`ingress.projectRelease.activationReadbackDigest`. The two opening digests and
controller qualification digest reference retained, target-bound evidence.
Digest shape validation and route annotations support review. The SDK
enforces authenticated, committed receiver admission and Timesheets enforces
workflow scope and projection availability at runtime. The Pod readiness
probe on 8081 includes the SDK's committed catalog readback check.

## Configure and validate with ingress closed

1. Prepare one approved `profile: project-staging` and
   `projectWorkflow.tenantId`/`projectWorkflow.projectId` values fragment
   and pass the same bytes to both retained charts. Supply separate
   chart-specific values and use `ingress.enabled: false` for private
   preparation. Render both archives in `hexalith-staging` and confirm
   `project-staging` in both sets of effective values. Compare
   `timesheets-runtime` with `catalog-requirements.yaml` for the
   `Production` catalog profile and exact tenant/Project scope. Confirm the
   workflow is enabled and the Gateway registration covers the same tenant.
   Verify the distinct named `negativeTenantId`, the designated
   approver Party IDs and three policy decisions, and the absence of an
   HTTPRoute. The workflow excludes projection comments. Bind the EventStore
   authority Gateway HTTPS origin, OAuth authority and token endpoint,
   and production catalog state coordinates in the application values.
2. The environment package exports `timesheets-project-eventstore` with
   `gateway-settings.json` and `catalog-requirements.yaml`. Merge the JSON
   registration and append the `Authentication` caller and query entries
   into the separately retained EventStore Gateway's effective configuration.
   Preserve existing unrelated registrations and query requirements. Remove
   any Timesheets wildcard registration for this profile. Use the exact
   `<tenant>|timesheets|v1` registration key inside JSON. The committed catalog
   governs production dispatch. Bind the Gateway's private Dapr channel and
   workload policy to the rendered `requiredGatewayWorkload` entries. The
   Timesheets client calls `POST /api/v1/commands/workload` and
   `GET /api/v1/commands/status/workload/{tenant}/{messageId}` with the
   `eventstore` audience and the respective command-submit and command-status
   scopes. Verify signed tenant/domain/actor binding and both calls before
   opening ingress, preserving admission for existing Gateway callers.
3. Before starting the chart workload, establish approved private catalog
   lifecycle and readback access for the controller and exact participants.
   The production receiver's `/ready` depends on committed catalog readback,
   so the control path must reach the authorized host endpoints before the
   normal ready-only Services have backends. Bind the controller identity,
   workload and app-channel checks, exact control operations and participant
   scopes to the approved activation. Provision the owner-managed dedicated
   `state.redis` authority component with
   `hexalith.io/component-role: eventstore-routing-authority-v1`,
   `keyPrefix: name` and actor state ownership disabled. Verify the loaded
   component name and state key, TLS, dedicated state namespace and
   credentials, and exact Dapr scopes for Timesheets, EventStore and any
   other approved activation participants. Check that the component's
   credential matches the existing namespace-local
   `projectWorkflow.catalogStateSecretName` in the environment chart.
4. Use the compiled Timesheets owner inventory for the signed catalog and
   check the required Project targets in `catalog-requirements.yaml`.
   Match all four `/process` commands, delegated `QueryApprovedTimeLedger`
   on `/query`, and `approved-time-ledger` and
   `tenant-activity-type-catalog` delivery on `/project/v2` to the exact
   enrolled tenant and workload credential kind. Observe the complete owner
   inventory and the necessary SDK auxiliary/rebuild operations. Require
   EventStore delivery, persisted broker/checkpoint and Timesheets read-model
   continuity. Begin and promote the opening generations from authoritative
   owner histories, with complete Project policy coverage for Activity Types.
   Record the active, healthy generation and source position for each.
5. Qualify Tenants' `tenants-get-user-tenants` and current, complete membership
   evidence, Parties' `PartyDetail` / `party-detail` for domain `party`, and
   delegated Projects `Hexalith.Projects.Queries.GetProject.v1`.
   The authority service identity needs `tenants:read` with the tenant's
   `TenantOwner` assignment and authorized Party detail reads. Projects
   requires `projects.read`, its configured audience, a scoped
   `TenantOperator` or `TenantProjectAdministrator` role, and current Tenant
   authorization. EventStore must see the `eventstore:surface=service` claim
   and verify delegated query context and resource-bound assertions.
6. Resolve the actual Gateway and listener from the rendered HTTPRoute
   parent reference before approval. Verify the listener's protocol is
   `HTTPS`, its hostname and TLS certificate match the intended origin, and
   its GatewayClass's `spec.controllerName` and deployed controller version
   match the controller qualification receipt. Exercise the five POST matches
   on an approved restricted test listener. Verify wrong-method,
   extra-segment, encoded separator and dot-segment denials and the absence
   of public SDK and historical magic-link routes. Confirm the private
   receiver requires a current EventStore workload assertion and Dapr
   app-channel authentication.
7. Verify each receipt against the exact release and target. Match
   `controllerQualificationDigest` to the controller, listener and rendered
   matcher qualification. Match `activationReadbackDigest` to the current
   signed catalog root and epoch, exact loaded host images and configuration,
   and independent participant readback. Match
   `approvedTimeLedgerOpeningDigest` and
   `activityTypeCatalogOpeningDigest` to their respective committed generation
   and source position for this tenant and Project. Verify the recorded
   receipt bytes against their digests, and bind the receipts to the retained
   chart archives, approved values, image digests and current target identity.
8. Before opening, verify that named principals can withdraw the exact
   HTTPRoute and perform the approved workload recovery. The foundation
   application deploy role grants create/update/patch and lacks delete.
   Obtain an approved withdrawal path with verified rights, including
   deletion where Helm recovery needs to remove the route or Deployment.
   Rehearse withdrawal on the restricted listener and require proof of
   route detachment before using the public listener.

### Endpoints

| Surface | Endpoint |
| --- | --- |
| Human Gateway | Proposed `https://timesheets.hexalith.com`, with only `POST /api/timesheets/time-entries`, the `/{id}/submit`, `/{id}/approve` and `/{id}/corrections` suffixes on that path, and `POST /api/timesheets/approved-ledger` routed to `timesheets-public:8080`. The owner HTTP host enforces its human authentication policy. |
| Sibling authorization | Exact approved HTTPS EventStore Gateway origin, supplied in `projectWorkflow.authorityGatewayEndpoint`. |
| Private SDK | Use the approved private HTTPS proxy origin for the runner's `/query`, `/process` and optional `/project/rebuild/shared/v1` URLs. The proxy uses cluster-internal HTTP to `timesheets-internal.hexalith-staging.svc.cluster.local:8081`. Dapr sends EventStore delivery to `/project/v2` on the same backend port. |

Set the environment `projectWorkflow.runner` namespace and Pod labels to
the backend proxy workload that actually connects to 8081. Authorize the
runner's access at the private HTTPS origin and scope the proxy to the
needed paths. Verify that only the qualified Gateway Pods get the public
8080 peer and that no public path reaches 8081. Keep the receiver's
EventStore workload allow-list, sidecar's mTLS trust and qualified
app-ID/namespace ACL, and the Dapr app and sidecar API tokens.

Provide explicit `network.egress` destinations and ports for the qualified
DNS resolvers, Dapr control plane and EventStore sidecar, required
Kubernetes API access for Dapr, read-model and catalog Redis TLS backends,
the human and workload OIDC metadata/signing-key endpoints and issuers,
the SDK OAuth token endpoint, and the EventStore authority Gateway. Verify
the exact selectors or destination addresses against the effective routes and
keep default-deny coverage for all other destinations.

### Secret reference inventory

| Layer | Binding |
| --- | --- |
| Application | `image.pullSecretName` for the registry pull, `identity.secretName` and its client ID and client secret keys for the workload issuer, and `projectWorkflow.authorityClient.secretName` and keys for the SDK OAuth authority client with a distinct client secret reference. |
| Application and Dapr | `dapr.appTokenSecretName` and `dapr.apiTokenSecretName`, each with the `token` key, referenced by the application and sidecar injector. |
| Environment | `redis.passwordSecretName` and `redis.passwordKey` for the scoped TLS `timesheets-readmodels` component. `projectWorkflow.catalogStateSecretName` references the separate existing state credential for the owner-managed authority component. The Kubernetes Role and Dapr secret-store scope admit only the two exact names. The Gateway certificate, broker and issuer custody follow their owning environment bindings. |
| Runner | Short-lived contributor, approver, and second-tenant bearer tokens, the Dapr app-channel token, SDK signer authority and optional HTTP rebuild assertion, supplied through the approved runner's existing credential mechanism. |

## Authorized qualification and evidence

1. Run Timesheets' `scripts/qualify_project_workflow.py` from the exact
   retained runner revision. Set `--timesheets-url` to the HTTPS origin,
   `--sdk-query-url` and `--sdk-process-url` to the private HTTPS receiver
   URLs, and supply `--tenant-id`, `--project-id`, `--activity-type-id`,
   `--contributor-id`, `--approver-id` and `--second-tenant-id`.
   Set a fresh explicit `--entry-id` for receipt correlation. Use 1–256 ASCII
   characters with an alphanumeric first and last character and only
   alphanumerics, `.`, `_` or `-` in between. Choose an ID outside the owner's
   reserved receipt form and confirm it has no existing primary stream. Set
   `TIMESHEETS_QUALIFY_CONTRIBUTOR_TOKEN`,
   `TIMESHEETS_QUALIFY_APPROVER_TOKEN`,
   `TIMESHEETS_QUALIFY_SECOND_TENANT_TOKEN` and
   `TIMESHEETS_QUALIFY_DAPR_APP_TOKEN` through the approved credential
   channel. Supply the actual committed
   `TIMESHEETS_QUALIFY_CATALOG_ROOT` and `TIMESHEETS_QUALIFY_CATALOG_EPOCH`.
2. Set `--sdk-sign-hook` to an approved bounded command that accepts
   `{operation,envelope}` on stdin and returns the signed assertion on
   stdout. Identity and EventStore must bind the signing operation to the
   permitted receiver audience, authenticated workload, tenant/domain/actor
   and exact request. For queries use the SDK's
   `QueryCallerAuthorityBinding.Bind(QueryEnvelope)` digest for the verified
   delegated context. Correlate trace or command IDs with `/process`, named
   `/project/v2` delivery and `/query` receiver outcomes and committed
   catalog identity. Verify four positive commands committed one owner event
   each and the named ledger projection caught up to their source positions.
3. Use `--restart-hook` to restart only the approved Timesheets workload
   and its selected EventStore actor incarnation, within the authorized
   timeout. Verify new process/actor identity and recovery against the same
   durable stores and active catalog. Choose `--rebuild-hook` for a bounded
   owner-controlled rebuild, or `--shared-rebuild-url`,
   `--owner-events-file`, `--catalog-fingerprint`, and
   `TIMESHEETS_QUALIFY_REBUILD_ASSERTION` for the authorized HTTPS shared
   rebuild. In HTTP mode, have the restart hook refresh the secured
   `--owner-events-file` from complete authoritative owner histories after
   the run's mutations commit and before the hook returns. Include the new
   entry, all required owner inventory and the authoritative source positions.
   Verify the exact old and new named generation, retained commit/promotion receipt
   and authoritative source position and correlate them to the snapshot the
   runner reads. A changing snapshot ID alone gives insufficient evidence.
4. At baseline, after restart and after rebuild, compare human and SDK ledger
   row IDs, effective values and complete current/superseded approval and
   correction lineage. Run the separate approved populated-comment probe
   because the CLI's happy-path requests omit comment fields. Confirm the
   event carries the approved comment, and verify suppression in ledger rows
   and every current or historical nested correction value. Retain a
   sanitized observation of presence at source and suppression at both
   surfaces.
5. Repeat the CLI's second-tenant probes at all three stages. Expect an
   empty human `404`. Expect private `/process` NoOp with zero events and
   no disclosure, or an opaque `403`/`404`; the SDK query accepts an opaque
   response without payload or projection metadata. EventStore and Identity
   must qualify the named private negative path before the run. A catalog
   miss can return `503`, which fails qualification. Keep the Project
   registration and positive dispatch tenant-scoped. Correlate each probe to
   real receiver authorization and compare authoritative EventStore stream
   version, event count, terminal position and stable digest before and after
   each negative phase. Include previously absent streams and separately approved probes
   against existing owner state in the named second tenant, with a matching
   primary tenant entry/Project identifier where allowed. Verify zero new
   events, unchanged existing streams, and zero ledger disclosure. The CLI
   sends `currentState: null` for direct SDK process probes and cannot prove
   the existing-state cases or persisted isolation alone.
   Use EventStore's approved private trace and stream read interfaces for
   these observations, with bounded access for the exact probe correlations
   and affected owner streams.
6. Save sanitized JSON and Markdown via `--json-out` and `--markdown-out`.
   Retain package and evidence digests, correlation IDs in approved redacted
   form, aggregate version comparisons, and promotion receipts. Keep raw
   histories, policy data, comments, personal identifiers, credentials,
   assertions and payloads in the approved custody location.

For a failed window, use the authorized withdrawal to close human ingress and
preserve diagnostics. The application chart supports `mode: recovery` to
scale the workload to zero and `mode: remove-workloads` to omit the
Deployment. Verify actual route detachment and workload state. Leave
environment state, Redis, EventStore history and authority state in place.
Follow the existing once-only compatible rollback or separately approved data
recovery procedure.
[Hosted package preparation](hosted-package-preparation.md)

Production readiness, deployed receiver admission, and the authoritative
second-tenant negative proof remain pending. Advance Timesheets Story 6.8
only after the authorized run, confirmed persistence and isolation,
suppression, restart and committed promotion evidence are recorded in the
Timesheets launch register. Keep its independent gates tracked. The
[Platform Story 3.6 history](README.md) retains its own disposition.
