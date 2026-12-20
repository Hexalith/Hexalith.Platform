# Platform realm contract v1

The [schema](schemas/hexalith.realm-contract.v1.json) describes the
[value-free declaration](../../src/Hexalith.Platform.Composition/Declarations/realm-contract.v1.json)
for `hexalith-local`. Platform owns the client-to-surface mapping, audiences,
role grants, admission groups, exchange policy, audit events and refresh
settings. Keycloak runs on `quay.io/keycloak/keycloak:26.6.4` and signs access
tokens with RS256.

## EventStore claims

EventStore 5.4.0 defines the wire names and their meaning. The signed
`eventstore:surface` claim identifies the calling surface. EventStore
interprets `eventstore:tenant`, `eventstore:domain` and
`eventstore:permission` for authorization. Its workload validator uses
`azp` and `eventstore:operation` to verify an assertion and builds its own
`eventstore:workload` and `eventstore:channel` principal claims. Works uses
EventStore's `eventstore:bound-tenant` and `eventstore:bound-domain` for
resource binding. The binding provider emits the existing `eventstore:grant-id`
and `eventstore:grant-revision` workload claims. [Surface policy](https://github.com/Hexalith/Hexalith.EventStore/blob/v5.4.0/src/Hexalith.EventStore.ServiceDefaults/Authentication/RouteCatalogSurfacePolicy.cs),
[claim transformation](https://github.com/Hexalith/Hexalith.EventStore/blob/v5.4.0/src/Hexalith.EventStore/Authentication/EventStoreClaimsTransformation.cs),
[workload authentication](https://github.com/Hexalith/Hexalith.EventStore/blob/v5.4.0/src/Hexalith.EventStore.ServiceDefaults/Authentication/EventStoreWorkloadAuthenticationDefaults.cs),
[workload binding](https://github.com/Hexalith/Hexalith.EventStore/blob/v5.4.0/src/Hexalith.EventStore.ServiceDefaults/Authentication/WorkloadBindingAuthority.cs).

| Class | Access and mapping |
| --- | --- |
| `ui` | Confidential. The Works Registry template is excluded from normal selection. Activation remains blocked. |
| `agent` | Public. `mcpcli` uses authorization code with PKCE S256 and `http://127.0.0.1/*`. Its only audience is `hexalith-eventstore`, with no roles. |
| `service` | Confidential. Each selected application principal has its own service account and explicit audiences, roles and operation scopes. |

Every client has one class, one surface mapper and full scope disabled.
V1 accepts no contract-declared optional scope. The generator derives each
service client's audience and operation scopes, and Keycloak would silently
drop a declared one, so the generator refuses any declared scope, including
`offline_access` on a confidential client.
McpCli has no offline scope, password grant, device grant, implicit flow
or service account.

The generator selects service clients from declared `applicationPrincipal`
identity needs and checks their audience, roles and claims. The Works preview
validates the selected EventStore manifest against the Builds v2 declaration schema,
then selects the EventStore owner's gateway principal and the two Platform preview
principals for Works and EventStore Admin. The gateway's `domain-services`
alias authorizes `eventstore` and `works` when selected. Each other service
uses its declared principal audience directly.
Works replicas share the Works principal because they serve the same
calling surface.

Works can request bound stream reads, command submission and command status
for the configured synthetic tenant and the `work` and `work-tree` domains. Trusted-effect
submission uses an unbound workload assertion and separate delegation.
The Works credential refuses an unbound request for any of its three
resource-bound operations, and has token exchange disabled.

## Exchange and session settings

The contract requires the requester in the subject token's audience, and
allows only target audiences granted by role-scoped client scopes.
The v1 declaration enables standard exchange only for the `eventstore` gateway
client, and the downscope policy restricts selection to scopes already in the
subject token.
A separately mounted Platform client-policy executor enforces the requester
audience even when the requester originally obtained the subject token.
Refresh-token exchange is disabled. [Keycloak token exchange](https://www.keycloak.org/securing-apps/token-exchange).

By default the local realm starts with empty `hexalith-admission` and
`hexalith-synthetic-admission` groups. Keycloak stores user and admin
events locally, including admin event details. Refresh tokens are revoked
on use, with zero reuse, a 30-minute idle timeout and a 10-hour session limit.

## Development Works Registry UI template

The value-free v1 declaration adds only `works-registry-ui`. It supplies no
subject, redirect, tenant, password or client secret. Ordinary preview and
other profiles omit this client entirely. For offline import inspection the
Works selector requires `Platform:Works:RegistryUi:Enabled=true` with
`Platform:Works:RegistryUi:RedirectUri`, Development run mode and Registry
admission. The callback must be one canonical HTTPS URL with a DNS host
and explicit path, without loopback, wildcard, user information, query,
fragment or escape sequences. Identity must approve the exact endpoint and
its resolution. A syntactically valid URL confers no approval. Composition
refuses activation before adding resources.

The prepared client has a distinct random run secret bound through a Keycloak
environment placeholder, authorization code with S256, one signed
`eventstore:surface=ui` mapper and the sole `hexalith-eventstore` audience.
Full scope, optional scopes, service accounts, roles, password grants, device
grants, implicit flow and exchange are disabled. The import creates no human.
The proposed operator enrollment uses these read-only user attributes with
group aggregation off and access-token-only mapping.

| Protected attribute | Exact value or set |
| --- | --- |
| `hexalith-works-registry-tenant` | One approved canonical `sdk415-tree-*` tenant |
| `hexalith-works-registry-domain` | `work`, `work-tree` |
| `hexalith-works-registry-permission` | `CreateWorkItem`, `AssignWorkItem`, `ClaimWorkItem`, `RequestChild`, `StreamRead` |

These are candidate claim values only. Create must be parentless, RequestChild
must use the public Registry entry, polling must correspond to this subject's
permitted submissions and every stream must be independently authorized.
There is no general status grant. Bind the read-only attribute prefix
`hexalith-works-registry-*` in Keycloak and verify end users cannot edit it
before any future enrollment. Do not copy these attributes to a client, group,
McpCli, the Folders probe or a workload. See the [operator handoff and
outstanding owner requirements](../works-host-parity.md#registry-access-handoff-for-story-132).

## Run-scoped Folders probe caller

Set `Platform:FoldersProbe:Enabled` to `true` for an interactive complete
Development run of the Builds runner. Direct AppHost, individual-module,
hosted, Works, native-test, candidate and qualification profiles do not support
the probe. The opt-in requires the caller-supplied Aspire secret parameter
`folders-probe-password` (`Parameters:folders-probe-password` in configuration).
There is no default password. Without the opt-in, no probe identity or
credential resource is created.

The Builds runner sanitizes the environment it passes to its AppHost. Use
the dedicated .NET User Secrets store `hexalith-platform-folders-probe` to
configure the runner without putting the password in arguments, checkout
configuration or shell history. This example prompts without echo and passes
the two settings on standard input. The store is local, outside the checkout
and not encrypted, so use a disposable password for this run. From the
repository root, restore its pinned tool with `dotnet tool restore`.

```bash
(
  umask 077
  set -o pipefail
  python3 -c 'import getpass, json; print(json.dumps({"Platform:FoldersProbe:Enabled": True, "Parameters:folders-probe-password": getpass.getpass("Folders probe password: ")}))' |
    dotnet user-secrets set --id hexalith-platform-folders-probe
) && dotnet tool run hexalith-module -- run --manifest module/hexalith.module-manifest.v2.json
```

The runner records the issuer and run ID in
`platform-components/realm-instance.json` within the run workspace.
In that realm, sign in as `folders-probe` using the existing public
`mcpcli` authorization-code flow with PKCE S256 and a loopback redirect.
The signed access token has this run's issuer and tenant, the
`hexalith-eventstore` audience, the `agent` surface, the `folders` domain and
only the `Hexalith.Folders.Commands.CreateFolder` permission. The three
authorization grants come from protected attributes of that subject, not
from the client or an inherited group grant. The password is bound only to
Keycloak. The probe has no workload credentials or operator authority.

Stop the same run with
`dotnet tool run hexalith-module -- down --run-id <run-id>`
to remove its realm, subject and sessions. Clear the dedicated local inputs
with `dotnet user-secrets clear --id hexalith-platform-folders-probe` so later
runs do not opt in. Keep any token material out of logs and generated
artifacts.

This enrollment proves the EventStore gateway admission boundary only.
Membership in `hexalith-synthetic-admission` is not a gateway authorization
check and does not create owner-side state. To exercise a real Folders write,
owners must separately complete the following steps.

1. Use an authorized Tenants principal to submit `AddUserToTenant` for the
   run's synthetic tenant and the probe's signed `sub`, not its username.
   Give the probe a non-owner membership role.
2. Wait for Folders to project `UserAddedToTenant` for that subject into its
   tenant membership state. A successful Tenants submission is not proof of
   projection delivery.
3. Use a separate, already projected `TenantOwner` to run Folders'
   `InitializeOrganizationAclBaseline` for the target organization, never
   the probe caller. Provide the Folders ACL grant for that subject and
   organization to perform `create_folder`.

The probe does not run these owner operations, implement the McpCli login
or credential store, or establish whole-environment acceptance.

## Generation

Pass the run's realm URL, synthetic tenant identifier and confidential
client secrets to the generator. Builds exposes the identifier as
`CompositionRunPlan.TenantNamespace` and records it in the environment
descriptor as `isolation.syntheticTenantId`. The standalone Works preview
uses a non-empty `Platform:Works:SyntheticTenantId`. Otherwise it allocates
a new identifier for the run and writes it, with the setting that reuses it,
to the AppHost's standard output. `aspire run` keeps that line in its log
under `~/.aspire/logs`.

The JSON uses stable ordering and a secret environment placeholder per client.
Aspire binds the same per-run secret to Keycloak and the calling workload.
The import records the synthetic tenant identifier as a realm attribute.
Tenant creation and synthetic client provisioning belong to Story 3.5.

When Folders is selected in Development, the domain and worker workloads
each get a separate binding for native stream metadata reads and scans
against EventStore. The grants are limited to the run's synthetic tenant and
the `folders` domain. Their existing trusted-effect operation retains its
separate unbound grant. These bindings do not add any permission to the human
probe.

The .NET assembly ships the Keycloak 26.6.4 requester-audience policy and the
existing workload-binding provider, and mounts both JARs read-only with the
import. The import uses environment placeholders for the configured grants
and signer deadline. Aspire binds the 24-hour grants at startup. Start a new
preview after the grant deadline. The build script compiles both providers
for Java 21. [Requester-audience provider](../../infrastructure/keycloak-local-realm/src/main/java/com/hexalith/security/RequesterAudiencePolicyFactory.java),
[workload-binding provider](../../infrastructure/keycloak-workload-binding/src/main/java/com/hexalith/security/WorkloadBindingGrantPolicy.java),
[build script](../../infrastructure/keycloak-local-realm/build-policy.sh).
