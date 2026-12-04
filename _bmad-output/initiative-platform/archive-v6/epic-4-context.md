# Epic 4 Context: Publish retained releases and run the isolated staging environment

<!-- Compiled from planning artifacts. Edit freely. Regenerate with compile-epic-context if planning docs change. -->

## Goal

Publish attested, immutable releases (application Helm package, composed `platform/eventstore` image, McpCli candidate, and signed release record) and deploy them by digest into an isolated staging environment on `hexalith.com`. Team members use Parties, EventStore, Tenants, Memories, and McpCli with staging permissions only; staging never claims production names, data, or authority. Urgent cluster prerequisites—off-node backups with isolated restores, closing public admin and anonymous registry exposure, relocating the Forgejo runner, repository controls, native KubeSphere retirement, upgrading off Kubernetes 1.34, and private Rancher management—run first so staging opens safely. This publication pipeline, store, contract set, and staging foundation underpin Epics 5 and 6 (Folders and Projects join in Epic 10).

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

- **Isolation and capacity:** Staging owns separate app/data namespaces, data services, encrypted node-level volumes, StorageClass (quotas deny production's), Gateway, certificates, OpenBao, tenant-key store, Keycloak realm, telemetry sink, and Dapr trust domain. Quotas and lower PriorityClass protect production; the single shared node gives no node or site resilience.
- **Interfaces and readiness:** Route/advertise only declared public interfaces without embedding environment FQDNs in module artifacts. Required workloads must converge and become ready within 10 minutes of deployment start.
- **Fail-closed evidence and credentials:** Missing, stale, unsigned, failed, mismatched, skipped, or incomplete evidence never passes; timeouts fail. Backups require verified isolated restores without replacing live PVCs; qualification never authorizes live mutation. CI holds only a read-only registry pull credential; no deployment credential may be a repository secret.
- **Urgent cluster gates:** Close public Keycloak admin/master-realm routes and cluster consoles immediately (proven by external negative probes), disable anonymous registry reads after consumers hold credentials, and replace/remove the privileged in-cluster Forgejo runner (on a separate non-cluster host/VM or as a qualified unprivileged rootless host service on `node1` with host egress denies, strict resource quotas, scoped trusted-repository allowlist, and zero Kubernetes/host-socket/executor access). Record actual supported Kubernetes versions and post-upgrade health or restore proofs (Keycloak, OpenBao, Memories, Forgejo).
- **Broker, suites, restore, and isolation proofs:** Durable messaging excludes Redis pub/sub and uses Kafka (RabbitMQ deferred), requiring 12/12 disposable Kafka vectors plus staging delivery retention, deduplication, dead-lettering, and backlog recovery. Every required reference-composition and McpCli critical-flow/smoke suite needs an owner, non-empty checks, and flow mappings before publication. Prove in-place staging data restore on the first synthetic-data deployment before Epic 5 (unhooked modules report unqualified), and record staging-side isolation denials (namespaces, StorageClasses, hostnames, Ingress/Traefik, cross-realm admin, CI credentials) for Epic 7.

## Technical Decisions

- **Maintained chart and release tiers:** Platform's Aspire model feeds a maintained application Helm chart (native export omitted Dapr annotations); the retained OCI package is the sole hosted workload definition. One helper adds Dapr annotations and Pod Security `restricted` contexts; HTTPRoutes bind same-namespace backends to the data-namespace Gateway. The chart omits Gateways, Secrets, and secret values, pins digest images, renders deterministically (`normal`/`recovery`/`remove-workloads`), and emits zero Dapr Components. Hosted definitions live in the private operations repo under single-writer tiers (unlisted namespaced objects follow their highest owning capability):
  - *Application package:* workloads, services, HTTPRoutes, Dapr Configurations, WorkflowAccessPolicies, Subscriptions, Resiliency.
  - *Environment layer:* data services, broker, OpenBao, tenant-key store, volumes, Gateway/Certificates, all eight reference Dapr Components (baseline/candidate union), HTTPEndpoints, MCPServers, NetworkPolicies, quotas, bootstrap Secrets—applied forward-only before release attempts; app deploy identities cannot write this tier or the data namespace.
  - *Shared infrastructure:* Kubernetes, Rancher/agents/management cluster, namespaces, environment-identity RBAC, StorageClasses, PriorityClasses, CNI, Traefik/Gateway API CRDs, cert-manager, Dapr control plane, Keycloak.
- **Publication, retention, and CAS store:** Public hosted-runner publication uses SHA-pinned reusable workflows, verifies intake-manifest module image attestations before writing a release record (scans never replace provenance), computes change classification as the chain maximum since production's baseline, attests all artifacts, and signs the release record. Executors `helm upgrade` by OCI digest (never `aspire publish`/`deploy`); Helm history is never the record. `registry.hexalith.com` enforces per-environment pulls, create-only writers, GC protection, and off-site replication with attestations for the longer of backup or rollback-target lifetime (`registry.tache.ai` is never retained). Records are versioned and writer-signed; terminal attempts are immutable; Administrator identities stay isolated. An off-cluster, off-executor CAS store holds one monotonic-epoch lock per environment; staging's stop never touches production. Prospective v2 conditional decision-reservation/supersession rules activate only after explicit adoption.
- **Acyclic qualification and canonical profile:** Non-authorizing candidate locks (`eng/helm-qualification/dapr-1.19.2.json` and EventStore's Kafka-only lock) break the runtime qualification cycle before profile ratification. Canonical `deploy/dapr/production-profile.yaml` (`ProductionProfileV2`) is published by EventStore via passing exact-subject qualification CI and explicit maintainer PR/release approval (custom seals, role-registry comments, and 24-hour windows are retired). The v2 codec binds an invariant `infrastructureDigest`, a staging `resolvedDigest`, and one shared Kubernetes-qualified Helm pin, refusing drift from qualified Dapr/Kafka constituent digests. Staging deployment requires this approved profile and an evidence-validated EventStore server package, granting staging authority only. The hosted routing catalog is deterministic, the value-free OpenBao contract declares environments and single-writer dynamic namespaces, and every expiring asset has a named renewal owner.
- **Staging runtime, ingress, realm, and telemetry:** Staging runs its own Dapr trust domain, deny-by-default Configurations (trust domain/namespace/app ID), HotReload off, scoped WorkflowAccessPolicies, and drop-all-capabilities sidecars; Dapr-resource or referenced-secret changes restart consuming sidecars before readiness. Apps read secrets via Dapr Vault with pod-mounted per-app OpenBao tokens (rotation restarts pods; missing generations fail readiness; split the shared bootstrap token before 2027-07-19). Enforce Pod Security `restricted`, CNI-verified default-deny NetworkPolicies, and native TLS where supported (including CloudNativePG). Staging's data-namespace Traefik Gateway and Certificates allow only exact `hexalith.com` FQDNs (no wildcards, `nginx-public`, ClusterIssuer, or DNS-01); HTTPS admits staging app HTTPRoutes only, port 80 also admits ACME HTTP-01 solvers, app identities cannot create Ingress/Traefik objects, and user-ingress changes only within attempts. A staging-only client generates the staging realm forward-only (per-surface clients, explicit token exchange, flagged non-admin synthetic clients, staging-only tenant-lifecycle clause, no server/backup access) and exports admin/user events within a finite measured capture-lag bound. Staging telemetry routes to a dedicated Platform-rendered sink with redacted attempt diagnostics retained post-cleanup.
- **Executor and management:** A dedicated unshared Linux executor enforces allowlists, issues revocable epoch-bound staging OIDC credentials (plus short authority-enforced leases for recovery-hook, backup-read, and custodian-mediated decryption on recovery attempts, revoked at job end), sandboxes module code with only the verification endpoint and short-lived synthetic tokens, and fences authorities on takeover. Private Rancher on a dedicated K3s VM registers the kubeadm cluster generically with verified artifact signatures/SBOMs, sole Administrator authority, a unique-CN one-year native cert without `system:masters`, an explicit local-admin policy tested without Keycloak, and tested off-node management backups; native admin and external-etcd recovery remain independent, and Fleet never owns app releases.

## UX & Interaction Patterns

- A McpCli staging profile binds one gateway, issuer, and audience without fallback; short-lived OIDC tokens go only to the staging gateway, refresh material stays in the OS credential store, and `offline_access` is forbidden.
- Connected CLI and stdio MCP enforce served surface eligibility and contract-schema digests, refusing ineligible, disabled, mismatched, and unauthorized calls as locally; the gateway derives actor/surface from tokens, re-authorizes every call, and never logs bearer tokens.

## Cross-Story Dependencies

- **Urgent track:** 4.0, 4.2, 4.3, 4.4, and read-only 4.26 start independently. Before 4.27: accepted 4.26, 4.2 console closure, signed 4.0 proofs, and a fresh external-etcd point with fenced isolated restore under 4.1's contract. After 4.27: refresh post-retirement etcd/node recovery inputs and clear 4.1 per-hop gates before upgrading Kubernetes. 4.28 follows 4.1; Rancher VM procurement never blocks retirement or upgrade.
- **Staging and restore:** 4.14 requires accepted 4.1, 4.2, 4.3, 4.27, and 4.28 (shared-infrastructure identity creates namespaces/StorageClass/PriorityClass, Administrator establishes grants, then environment-layer identity applies resources). 4.22 needs 4.14–4.21, a published release with an evidence-validated EventStore server package, and ratified 4.9. 4.23 needs 4.22 and 4.10 before Epic 5.
- **Publication:** 4.12 needs 4.4–4.8, 4.10, and 4.11, plus EventStore/Memories image attestations and EventStore composed-host issuer registration. 4.13 retrieves 4.12's digest off site (4.5 runs earlier).
- **Acyclic runtime qualification:** 4.5 supplies `eng/helm-qualification/dapr-1.19.2.json` to 4.16 (with Builds pins and 4.14–4.15) and 4.17 Phase A (with EventStore's Kafka-only lock/verifier, Platform's candidate config, and Builds readback). 4.17 Phase B needs Phase A's 12/12 pass and 4.16's envelope. 4.9 reconciles exact constituent digests with 4.14, 4.15, 4.18, 4.19's isolated export measurement slice, 4.26, and 4.28, accepting EventStore's PR/release-reviewed canonical profile before 4.22. 4.19's final export uses 4.9's bound and EventStore's staging admission predicate.
- **Other epics:** Epic 3 supplies the composed host, catalog generator, and local realm (4.24 also needs connected McpCli). Epic 5 consumes Epic 4's releases, check-suite contract, owned reference suites, and restore; Epic 6 builds production on the accepted staging foundation and checks production promotion prerequisites separately; Epic 7 extends 4.25 into the full isolation matrix.
