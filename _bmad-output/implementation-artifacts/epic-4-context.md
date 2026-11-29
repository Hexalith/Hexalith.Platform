# Epic 4 Context: Publish retained releases and run the isolated staging environment

<!-- Compiled from planning artifacts. Edit freely. Regenerate with compile-epic-context if planning docs change. -->

## Goal

Publish attested, immutable releases (application Helm package, composed `platform/eventstore` image, McpCli candidate, signed release record) and deploy them by digest into an isolated staging environment on `hexalith.com`. Team members use Parties, EventStore, Tenants, Memories, and McpCli with staging permissions only; staging never claims production names, data, or authority. Urgent cluster prerequisites—off-node backups with isolated restores, closing public admin and anonymous registry exposure, relocating the Forgejo runner, repository controls, KubeSphere retirement, the Kubernetes upgrade, and private Rancher—run first so staging can open safely. The resulting publication pipeline, store, contracts, and staging foundation underpin Epics 5 and 6 (Folders and Projects join in Epic 10).

## Stories

- Story 4.0: Prove off-node backups and isolated restores
- Story 4.1: Upgrade the cluster off Kubernetes 1.34 after verified backups
- Story 4.2: Close public admin exposure and anonymous registry reads
- Story 4.3: Relocate the privileged Forgejo runner
- Story 4.4: Apply publication and operations repository controls
- Story 4.5: Qualify the Aspire-to-Helm export with the reference composition
- Story 4.6: Encode release, attempt, qualification and Administrator records
- Story 4.7: Provide the staging attempt, lock and promotion-stop store
- Story 4.8: Maintain the module intake manifest
- Story 4.9: Ratify the hosted runtime and identity-event contracts
- Story 4.10: Define the recovery hook contract
- Story 4.11: Define the check-suite contract and own the reference suites
- Story 4.12: Publish retained releases with provenance
- Story 4.13: Retain artifacts off the primary failure domain
- Story 4.14: Build staging namespaces, storage and pod and network isolation
- Story 4.15: Provide staging secrets through a per-environment OpenBao and tenant-key store
- Story 4.16: Apply the staging Dapr trust domain and runtime policy
- Story 4.17: Select and qualify the durable production broker
- Story 4.18: Serve staging through its own Gateway, hostnames and certificates
- Story 4.19: Generate the staging realm and register staging clients
- Story 4.20: Run the staging executor and the module-code sandbox
- Story 4.21: Send staging telemetry to a per-environment sink
- Story 4.22: Deploy the reference release to staging
- Story 4.23: Restore staging data in place
- Story 4.24: Use McpCli against staging
- Story 4.25: Prove staging-side isolation controls
- Story 4.26: Qualify Rancher and the management migration
- Story 4.27: Retire KubeSphere without changing workload data
- Story 4.28: Deploy Rancher and register the existing cluster

## Requirements & Constraints

- **Isolation & capacity:** Staging owns separate app/data namespaces, data services, volumes, StorageClass, Gateway, certificates, OpenBao, tenant-key store, Keycloak realm, telemetry sink, and Dapr trust domain. Quotas and lower PriorityClass protect production; the single shared node gives no node or site resilience.
- **Interfaces & readiness:** Route/advertise only declared public interfaces. Required workloads reach the intended release and readiness within 10 minutes of deployment start.
- **Fail-closed evidence & credentials:** Missing, stale, unsigned, failed, mismatched, skipped, or incomplete evidence never passes; timeouts fail. Backups require verified isolated restores; preparation/qualification never authorizes live mutation. CI holds only a read-only registry pull credential; no deployment credential is a repository secret.
- **Isolation proofs:** Prove staging boundaries through recorded denials (cross-namespace writes, foreign StorageClasses, reserved/out-of-pattern hostnames, forbidden Ingress/Traefik objects, cross-realm Keycloak admin, CI credentials), forming the staging half of the isolation matrix Epic 7 completes.
- **Cluster & broker gates:** Record actual supported Kubernetes minor/patch and post-upgrade workload health/restore evidence (Keycloak, OpenBao, Memories, Forgejo); remove the privileged in-cluster Forgejo namespace and prove the relocated runner works without cluster API/namespace access on an unshared host. The durable broker excludes Redis pub/sub and must pass 12 Kafka vectors independently (RabbitMQ deferred), proving at-least-once unordered delivery, message identity, deduplication, dead-letter capture, retention, and backlog recovery.
- **Suites & restore:** Every required critical-flow and smoke suite for the reference composition and McpCli needs an owner, non-empty checks, and flow mappings, or publication blocks. Prove in-place staging data restore on the first synthetic-data deployment before Epic 5; modules without hooks report unqualified.

## Technical Decisions

- **Maintained chart & release tiers:** Platform's Aspire model feeds the maintained Helm chart (chosen after native export omitted Dapr annotations); the retained OCI package is the sole hosted deployment definition. One shared helper adds Dapr annotations and Pod Security `restricted` contexts; HTTPRoutes target the namespaced Gateway with same-namespace backends. The chart omits Gateways, Secrets, and secret values, pins images by digest, renders deterministically, exposes `normal`/`recovery`/`remove-workloads` values, and emits zero Dapr Components. Hosted definitions live in the private operations repo; each tier has one writer (unlisted namespaced objects follow their highest owning capability):
  - *Application package:* workloads, services, HTTPRoutes, Dapr Configurations, WorkflowAccessPolicies, Subscriptions, Resiliency.
  - *Environment layer:* data services, broker, OpenBao, tenant-key store, volumes, Gateway/Certificates, all eight Dapr Components, HTTPEndpoints, MCPServers, NetworkPolicies, quotas, bootstrap Secrets—rendered from the baseline/candidate union and applied forward-only before release attempts; app deploy identities cannot write this tier or the data namespace.
  - *Shared infrastructure:* Kubernetes, Rancher/agents, namespaces, environment-identity/cluster RBAC, StorageClasses, PriorityClasses, CNI, Traefik/Gateway API CRDs, cert-manager, Dapr control plane, Keycloak.
- **Publication, retention & store:** A public workflow on hosted runners uses SHA-pinned Builds workflows, verifies intake-manifest module image attestations before writing a release record (scans never replace provenance), classifies changes by chain maximum since production's working baseline, attests all artifacts, and signs the release record binding every release-invariant value. Executors `helm upgrade` by OCI digest (never `aspire publish`/`deploy`); Helm history is never the record. `registry.hexalith.com` disables anonymous reads, issues per-environment pull credentials, enforces create-only writers, protects retained digests during GC, and replicates artifacts/attestations off site via a separate writer for the backup or rollback-target lifetime, whichever is longer (`registry.tache.ai` is never a retained store). Versioned records are accepted only on their writer's signature; terminal attempts are immutable. An off-cluster, off-executor CAS store holds one lock per environment with a monotonic epoch checked on every mutation; staging's stop never touches production. Prospective staging-evidence v2 reservations activate only after explicit adoption.
- **Runtime qualification and hosted profile review.** Staging uses the adopted EventStore AD-26 target and the `ProductionProfileV2` template with an invariant `infrastructureDigest`, a separate staging `resolvedDigest`, and a qualified shared Helm pin. `eng/helm-qualification/dapr-1.19.2.json` feeds staging Dapr envelope checks and aligns with EventStore's Kafka-only lock, Platform's candidate config and Builds readback for the disposable 12-vector Kafka qualification (Phase A) and the staging broker proof and Subscription rendering (Phase B). Story 4.9 reconciles the exact Dapr and Kafka identities. EventStore 3.19 publishes the canonical profile through passing exact-subject CI and explicit maintainer PR/release approval. Story 4.22 requires the approved profile and evidence-validated server package. Story 6.14 verifies promotion prerequisites separately under the production lock. The hosted catalog is deterministic, the value-free OpenBao contract declares environments, and every expiring asset has a renewal owner. [AD-26 course correction](../planning-artifacts/sprint-change-proposal-2026-11-29-ad26-staging-and-promotion.md)
- **Dapr, secrets, ingress & realm:** Staging has its own Dapr trust domain, deny-by-default Configurations (trust domain/namespace/app ID), HotReload off, scoped WorkflowAccessPolicies, and drop-all-capabilities sidecars; any Dapr resource or referenced secret change restarts consuming sidecars before readiness. Apps read secrets via Dapr Vault with per-app pod-mounted OpenBao tokens; rotation restarts pods and missing secret generations fail readiness. Pod Security is `restricted`, CNI default-deny NetworkPolicies are proven, volumes use node-level encryption, and data services use native TLS where supported (including CloudNativePG). Staging's Traefik Gateway and Certificates live in the data namespace with exact `hexalith.com` FQDNs (no wildcards, `nginx-public`, ClusterIssuer, or DNS-01 credential); HTTPS admits only staging app-namespace HTTPRoutes, port 80 also admits ACME HTTP-01 solvers, app identities cannot create Ingress/Traefik objects, and user-ingress changes only within attempts. A staging-only client generates the staging realm forward-only (per-surface clients, explicit token exchange, flagged non-admin synthetic clients, staging-only tenant-lifecycle clause, no server/backup access) and exports admin/user events within a finite measured capture-lag bound.
- **Executor & management:** A dedicated Linux host shared with no runner or other executor enforces allowlists, obtains revocable epoch-bound OIDC credentials (including authority-leased recovery-hook, backup-read, and custodian-mediated decryption access for recovery attempts, revoked at job end), sandboxes module code with only the verification endpoint and short-lived synthetic tokens, and fences affected authorities on takeover. Private Rancher on a dedicated K3s VM imports the kubeadm cluster generically; native admin and external-etcd recovery stay independent, and Fleet never owns application releases.

## UX & Interaction Patterns

- A McpCli staging profile binds one gateway, issuer, and audience without fallback; short-lived OIDC tokens go only to that gateway, refresh material stays in the OS credential store, and `offline_access` is forbidden.
- Connected CLI and stdio MCP enforce served eligibility and schema digests, refusing ineligible, disabled, mismatched, and unauthorized calls as locally; the gateway derives actor/surface from tokens, re-authorizes every call, and never logs tokens.

## Cross-Story Dependencies

- **Urgent track:** 4.0, 4.2, 4.3, 4.4, and read-only 4.26 start independently. Before 4.27: accepted 4.26 qualification, accepted 4.2 public-console closure, validated signed 4.0 proofs, and a fresh external-etcd point with fenced isolated restore under 4.1's contract. After 4.27: refresh post-retirement etcd/node recovery inputs and clear every 4.1 per-hop gate before upgrading Kubernetes. 4.28 follows 4.1. Rancher procurement never blocks retirement or upgrade.
- **Staging & restore:** 4.14 needs accepted 4.1, 4.2, 4.3, 4.27, and 4.28. 4.22 needs 4.14–4.21 and ratified 4.9. 4.23 needs 4.22 and 4.10, before Epic 5 candidate evidence.
- **Publication:** 4.12 needs 4.4–4.8, 4.10, and 4.11, plus EventStore/Memories image attestation and EventStore AD-13 ratification/issuer registration. 4.13 retrieves 4.12's digest off site (4.5 runs earlier).
- **Runtime dependencies.** 4.5 supplies `eng/helm-qualification/dapr-1.19.2.json` to 4.16 with Builds pins and 4.14–4.15, and to 4.17 Phase A with EventStore 3.21's Kafka-only lock, Platform's candidate config and Builds readback. Phase B requires Phase A's 12/12 pass and 4.16's envelope. 4.9 matches those constituent digests and incorporates staging and pairing inputs from 4.14, 4.15, 4.18, 4.19's isolated export slice, 4.26 and 4.28. Story 4.22 consumes the resulting owner-reviewed profile and staging binding. 4.19's export slice informs 4.9's capture-lag bound before final staging export acceptance. 4.19 also requires EventStore's staging admission predicate.
- **Cross-repository handoff.** CiCd and EventStore own the publication workflow delivery and exact-source qualification. Platform advances the EventStore gitlink and regenerates its tuple locks after that handoff passes. [Approved sequence](../planning-artifacts/sprint-change-proposal-2026-11-29-ad26-staging-and-promotion.md#5-implementation-handoff)
- **Other epics:** Epic 3 supplies the composed host, catalog generator, and local realm foundations (4.24 also needs connected McpCli). Epic 5 consumes Epic 4's releases, check-suite contract, owned reference suites, and restore; Epic 6 (6.7) needs the accepted staging foundation; Epic 7 extends 4.25 into the full isolation matrix.
