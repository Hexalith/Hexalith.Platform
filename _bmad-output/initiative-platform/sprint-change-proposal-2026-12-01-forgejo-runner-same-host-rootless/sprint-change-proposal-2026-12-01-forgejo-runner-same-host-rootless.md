---
type: "sprint-change-proposal"
created: "2026-12-01"
title: 'Sprint Change Proposal — Bounded same-host rootless Forgejo runner option on node1 (Story 4.3 / AR-59)'
date: '2026-12-01'
project: 'platform'
status: 'approved'
approved_date: '2026-12-01'
approved_by: 'Administrator'
review_mode: 'Batch'
scope_classification: 'Moderate'
trigger_story: '4-3-relocate-the-privileged-forgejo-runner'
---

# Sprint Change Proposal — Bounded same-host rootless Forgejo runner option on `node1` (Story 4.3 / AR-59)

## 1. Issue summary

**Triggering story:** Story 4.3 (`4-3-relocate-the-privileged-forgejo-runner`, Epic 4; covers `AR-59` and `AR-28`).

**Core problem (new operational placement constraint):** Administrator requested hosting the replacement Forgejo CI runner on `192.168.1.30`, which is the designated single-node Kubernetes application cluster host `node1`. Under the current `AR-59` / G1 rule and Story 4.3 Stop Conditions, the runner must move to a *separate machine or VM* that is not `node1`. Consequently, provisioning on `192.168.1.30` triggers an unconditional Stop Condition (`target-shares-designated-cluster-host` in `eng/runner-relocation/verify_evidence.py`), leaving Story 4.3 blocked while the far riskier privileged in-cluster `dind` runner remains active inside `node1`'s Kubernetes cluster.

**Supporting evidence:**

1. **Observed live exposure ([2026-12-01 read-only observation](../../implementation-artifacts/evidence/epic-4/4-3/20261201t1309z-read-only-observation/source-observation.json)):** `192.168.1.30` is confirmed to be `node1`. Namespace `forgejo-runner` still enforces Pod Security `privileged`; `Deployment/forgejo-runner` (`uid: 7721f550-9873-487f-a617-e827b5c9f0c9`, `resourceVersion: 53619130`) still runs a privileged `dind` container on `node1`, mounts persistent local OpenEBS PV caches (`Delete` reclaim policy), and inherits Calico policy permissions via shared `ClusterRoleBinding/calico-tiered-policy-passthrough` (`system:authenticated`).
2. **Static 19-repository workflow evaluation ([2026-12-01 same-host job evaluation](../../implementation-artifacts/evidence/epic-4/4-3/20261201t1726z-same-host-job-evaluation/same-host-job-evaluation.json)):** Across `Hexalith.Platform` and all 18 direct `references/*` submodules, there are **0** `.forgejo/workflows/` files, **0** `.gitea/workflows/` files, and **121** `.github/workflows/` files:
   - **20 workflows statically blocked for unprivileged same-host execution** (23 blocker hits across 20 unique workflows): 2 require host runtime sockets (`/var/run/docker.sock`), 7 require `docker/setup-qemu-action` / `binfmt` kernel registration, 2 require a disposable `kind` cluster, 11 invoke host `sudo`, bare `apt-get install`, or Playwright `--with-deps`, and 1 targets a dedicated `self-hosted` runner group.
   - **14 workflows require a dedicated rootless container-engine trial** (including `Hexalith.Folders/.github/workflows/ci.yml` using `dapr init` and `nightly-drift.yml` creating a disposable Docker network and test containers).
   - **85 workflows declare no container engine**, and **2 workflows require non-Linux runners**.
3. **Administrator placement and scope decisions (2026-12-01):**
   - **Isolation posture on `node1` (`192.168.1.30`):** Dedicated unprivileged host OS user + dedicated rootless container engine on `node1` (outside Kubernetes), with no privileged DinD, no host container-runtime socket, no Kubernetes credentials/access, host-side firewall/egress denies to every cluster/workload/data network path, and strict systemd/cgroup CPU, memory, PID, and disk quotas.
   - **Workflow scope:** Scoped Forgejo allowlist only — restrict the same-host Forgejo runner to explicitly allowlisted, trusted-repository, unprivileged/rootless-compatible workflows (starting with `Hexalith.Folders` CI and nightly smoke plus any explicitly enrolled repos) and keep the 20 statically blocked GitHub workflows off this runner.

## 2. Impact analysis

### Change Navigation Checklist Summary

| Section | Status | Summary |
| --- | --- | --- |
| 1. Trigger & Context (1.1–1.3) | `[x]` Done | Story 4.3 blocked on `192.168.1.30` == `node1` stop condition; grounded in live read-only cluster observation and 19-repo workflow evaluation. |
| 2. Epic Impact (2.1–2.5) | `[x]` Done | Epic 4 Story 4.3 updated in place; no epics or stories added, removed, or resequenced; Story 4.14 and G1 still gate on accepted Story 4.3; AD-7 executor stories unchanged. |
| 3. Artifact Conflict Analysis (3.1–3.4) | `[x]` Done | Conflicts localized to PRD addendum (row + Accepted risks), Architecture spine (G1 row + Accepted risks), Epics (AR-59, early-track table, Story 4.3), `sequencing.md`, `epic-4-context.md`, Story 4.3 spec, and `eng/runner-relocation/` verifier. UI/UX: `[N/A]`. |
| 4. Path Forward Evaluation (4.1–4.4) | `[x]` Done | Option 1 (Direct Adjustment) selected; Rollback and MVP Review not viable. |

### Epic & Story Impact

- **Epic 4 — Story 4.3 (`Relocate the privileged Forgejo runner`):** Remains in Epic 4's urgent independent track, retaining its story ID and gate before Story 4.14 and G1. Story 4.3 keeps `separate-host` as the default/preferred posture and adds an explicitly governed `same-host-rootless` placement mode on `node1` (`192.168.1.30`) requiring unprivileged host OS isolation, a dedicated rootless container engine, strict resource quotas, host-side cluster egress denies, an explicit Forgejo workflow allowlist (excluding all 20 statically blocked workflows and untrusted PRs), and measured live job + isolation evidence before removing `namespace/forgejo-runner`.
- **Epic 4 — Story 4.14 (`Staging foundation`):** Unchanged dependency — still requires accepted Story 4.3 evidence before staging namespaces are first created.
- **Epic 6 (G1 checklist) & Epics 4/6/8 (AD-7 executors):** **AD-7 executor non-co-residency is strictly preserved.** Staging, production, and recovery executors still run on dedicated separate machines/VMs outside `node1` and never share a host with any CI runner.
- **Epics 1–3, 5, 7, 9–12:** No impact. GitHub-hosted CI and publication workflows remain on disposable GitHub-hosted runners.

### Artifact Conflicts

- **PRD (`addendum.md`):** Line 397 mandates moving the privileged CI runner off the cluster node unconditionally, and `Accepted risks` (lines 402–418) does not yet record the same-host rootless runner's shared-kernel/shared-host residual risk or its separate-host migration triggers. Core PRD goals, FR-1–FR-12, NFR-1–NFR-3, and MVP scope are **unaffected** (`NFR-3`: CI still receives zero hosted-environment credentials or cluster access).
- **Architecture (`ARCHITECTURE-SPINE.md`):** Owned-work row G1 (`line 582`) mandates a separate machine or VM unconditionally; `Accepted risks` (`line 596`) needs the bounded same-host rootless runner risk entry and triggers. `AD-7` (`line 146`) requires no change because deployment/recovery executors remain off `node1`.
- **Platform spec (`sequencing.md`):** Lines 24 and 127 summarize the spine G1 row as strictly off the cluster node and must be re-derived from the amended spine row.
- **Epics & Context (`../archive-v6/epics.md`, `epic-4-context.md`):** `AR-59` (`line 589`), Early-track table (`line 727`), Story 4.3 (`lines 2170–2187`), and `epic-4-context.md` (`line 46`) require aligned wording.
- **UI/UX specifications:** No impact (`N/A`).

### Technical Impact

- **Offline verifier & runbook (`eng/runner-relocation/`):** `verify_evidence.py` (`validate_decisions`, `validate_target_host_attestation`, `validate_job_matrix`, `validate_cluster_isolation_proof`), `prepare.py`, `probe_isolation.py`, `README.md`, and unit tests currently reject `node1` / `192.168.1.30` unconditionally (`target-shares-designated-cluster-host`). They must be updated to accept an explicit signed `placementMode` (`separate-host` default vs. `same-host-rootless` referencing this approved Sprint Change Proposal), while failing closed on every mandatory same-host isolation control:
  1. Dedicated non-root OS user (`uid > 0`, no `sudo`/`wheel`/`docker`/`containerd`/`kube` group membership, no privilege escalation).
  2. Dedicated rootless container engine (e.g., rootless Podman or rootless Dockerd), zero privileged containers, `no-new-privileges`, and zero host container-runtime sockets (`/var/run/docker.sock`, `/run/containerd/containerd.sock`, `/run/crio/crio.sock`).
  3. Zero Kubernetes credentials, kubeconfig, ServiceAccount token, cluster PKI, or host-path cluster mounts.
  4. Hard host-side systemd/cgroup resource quotas (CPU, memory, PIDs/tasks, storage/tmpfs) protecting Kubernetes control-plane and workload capacity on `node1`.
  5. Host-side outbound firewall/egress denies blocking every direct, loopback, node-IP, VIP, DNS-alias, proxy/tunnel, service-CIDR (`10.233.0.0/18`), pod-CIDR (`10.233.64.0/18`), and data-service port path to the designated cluster — verified from inside a live rootless job container via `probe_isolation.py` plus firewall/proxy audit correlation.
  6. Scoped Forgejo workflow allowlist naming exact trusted repositories, workflow files/refs, and labels, explicitly excluding all 20 statically blocked GitHub workflows (`requires-host-docker-socket`, `requires-qemu-binfmt`, `requires-kind-cluster`, `requires-host-sudo-or-apt`, `requires-dedicated-self-hosted-group`) and untrusted external pull requests.
  7. Live measured rootless trial of the allowlisted jobs (starting with `Hexalith.Folders` CI Dapr integration and nightly smoke) before production label cutover, followed by complete revocation, secure storage erasure with independent residual checks, and removal of `namespace/forgejo-runner` and privileged `dind`.

## 3. Recommended approach

**Selected path: Option 1 — Direct Adjustment** (modify existing planning artifacts, Story 4.3 spec, and `eng/runner-relocation/` verifier within the current Epic 4 structure).

**Why not Option 2 (Rollback) or Option 3 (PRD MVP Review):**
- *Rollback* is not viable: no live mutation has occurred, and all 50 existing tests and offline verification/evaluation modules in `eng/runner-relocation/` are directly reusable and extend cleanly to support `placementMode`.
- *MVP Review* is not viable: the seven-module MVP, NFR-3 isolation guarantees, and AD-7 executor boundaries remain fully intact.

**Rationale, effort, risk, and timeline:**
- **Eliminates active high-severity exposure faster:** Keeping privileged `dind` inside `node1`'s Kubernetes cluster (with `PodSecurity: privileged` and inherited Calico RBAC) is strictly worse than removing it from Kubernetes and running a non-root, rootless, cgroup-capped, egress-firewalled host service restricted to an explicit trusted-repo allowlist.
- **Explicit residual risk & guardrails:** Sharing `node1`'s physical host and Linux kernel introduces a residual kernel-exploit and noisy-neighbor blast radius compared to a separate host/VM. This proposal mitigates it via unprivileged user namespaces, rootless container engine, capability drop/`no-new-privileges`/seccomp, strict systemd/cgroup quotas, host egress firewalling, trusted-repo allowlist (no untrusted PRs, no blocked workflows), and a clear **separate-host migration trigger** (move to a separate host/VM before running untrusted code, privileged/socket/QEMU/`kind` jobs, or if CI load impacts staging/production SLOs).
- **Effort & timeline:** **Medium** — 1 working session to apply the approved planning edits and extend `eng/runner-relocation/` verifier + tests, followed by Administrator's live host setup, rootless trial of `Hexalith.Folders`, and Story 4.3 cutover/removal. Keeps Epic 4 urgent track moving without waiting on new hardware/VM procurement.

## 4. Detailed change proposals (Batch)

### A. PRD Addendum (`_bmad-output/initiative-platform/prd-platform-2026-09-27/addendum.md`)

#### Proposal A1 — Remaining qualification and ownership table (`line 397`)

**OLD:**
```markdown
| Exposure/DNS/certificates, monitor and infrastructure currency | Administrator with dependency owners | Before G1; name access paths and owners and verify supported, patched infrastructure, including ingress controller, CNI, registry, backup tooling and Kubernetes patch level. Move the privileged CI runner off the cluster node and off any executor host; do so earlier if staging holds real data. Set the organization base repository permission to read or none before first publication. |
```

**NEW:**
```markdown
| Exposure/DNS/certificates, monitor and infrastructure currency | Administrator with dependency owners | Before G1; name access paths and owners and verify supported, patched infrastructure, including ingress controller, CNI, registry, backup tooling and Kubernetes patch level. Remove the privileged in-cluster CI runner and `forgejo-runner` namespace before staging; run the replacement Forgejo runner either on a separate non-cluster host/VM or, under the [2026-12-01 same-host rootless exception](../../sprint-change-proposal-2026-12-01-forgejo-runner-same-host-rootless.md), as a dedicated unprivileged host OS service with a rootless container engine on `node1` (no privileged containers, no host container-runtime sockets, no Kubernetes access/credentials, host-side cluster egress denies, strict CPU/memory/PID/disk quotas, and an explicit trusted-repository allowlist excluding blocked workflows), never shared with any executor host. Move to a separate host/VM before running untrusted PRs, privileged/socket/QEMU/`kind` jobs, or if staging/production capacity is impacted. Set the organization base repository permission to read or none before first publication. |
```

**Rationale:** Aligns the PRD qualification table with the bounded same-host rootless option while preserving zero cluster/credential access (`NFR-3`), executor non-co-residency (`AD-7`), and mandatory removal of the privileged in-cluster runner before staging.

#### Proposal A2 — Accepted risks (`after line 417`)

**OLD:**
```markdown
Later architecture decisions add:

- manual secret-store unseal leaving both environments sealed after an unplanned restart outside coverage;
- in-place Kubernetes minor upgrades taking both environments down;
- plaintext Redis and FalkorDB connections inside the data namespace;
- shared Keycloak, Dapr control plane and ingress.
```

**NEW:**
```markdown
Later architecture decisions add:

- manual secret-store unseal leaving both environments sealed after an unplanned restart outside coverage;
- in-place Kubernetes minor upgrades taking both environments down;
- plaintext Redis and FalkorDB connections inside the data namespace;
- shared Keycloak, Dapr control plane and ingress;
- under the [2026-12-01 same-host rootless Forgejo runner exception](../../sprint-change-proposal-2026-12-01-forgejo-runner-same-host-rootless.md), a non-privileged, rootless Forgejo runner sharing `node1`'s physical host and Linux kernel, bounded by a dedicated non-root OS user, rootless container engine, strict systemd/cgroup quotas, host-side cluster egress denies, zero host-socket/Kubernetes access, and an allowlist of trusted-repository workflows only (move to a separate host/VM before running untrusted PRs, blocked/privileged jobs, or if CI load affects cluster workloads).
```

**Rationale:** Explicitly records the shared-host/shared-kernel residual risk and concrete separate-host migration trigger alongside existing single-node accepted risks.

---

### B. Architecture Spine (`_bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md`)

#### Proposal B1 — Owned work G1 row (`line 582`)

**OLD:**
```markdown
| G1 | Forgejo runner relocation | Administrator | Move the privileged Forgejo runner to a separate machine or VM not shared with any executor; earlier if staging holds real data. |
```

**NEW:**
```markdown
| G1 | Forgejo runner relocation | Administrator | Remove the privileged in-cluster Forgejo runner and `forgejo-runner` namespace before staging; run the replacement runner either on a separate non-cluster machine/VM or, under the [2026-12-01 same-host rootless exception](../../sprint-change-proposal-2026-12-01-forgejo-runner-same-host-rootless.md), as a dedicated unprivileged host service with a rootless container engine on `node1` (no privileged DinD, no host runtime sockets, no Kubernetes access/credentials, host-side cluster egress denies, strict systemd/cgroup CPU/memory/PID/disk quotas, and an explicit trusted-repository allowlist excluding statically blocked workflows), verified by live rootless job and in-job isolation proofs before cutover, and never shared with any staging/production/recovery executor. |
```

**Rationale:** Updates the authoritative G1 architecture gate to authorize the bounded same-host rootless posture while keeping every security and verification boundary fail-closed.

#### Proposal B2 — Accepted risks (`line 596`)

**OLD:**
```markdown
A single node and shared kernel with no node or site HA, including the shared Keycloak server, Dapr control plane and Traefik; ... non-Memories erasures and module-owned revocations inside the lost RPO window, and realm access removals other than admission inside the event-export lag.
```

**NEW (append to the paragraph at `line 596`):**
```markdown
... non-Memories erasures and module-owned revocations inside the lost RPO window, and realm access removals other than admission inside the event-export lag; and, when the [2026-12-01 same-host rootless Forgejo runner exception](../../sprint-change-proposal-2026-12-01-forgejo-runner-same-host-rootless.md) is used on `node1`, the unprivileged rootless CI runner sharing `node1`'s physical host and Linux kernel, bounded by a dedicated non-root user, rootless container engine, strict cgroup quotas, host-side cluster egress denies, zero host-socket/Kubernetes access, and a trusted-repository workflow allowlist (triggering separate-host migration before untrusted PR execution, privileged/socket/QEMU/`kind` jobs, or host resource contention).
```

**Rationale:** Ensures the architecture spine explicitly owns the shared-kernel risk and migration trigger; `AD-7` remains untouched because no executor runs on `node1`.

---

### C. Platform Spec (`_bmad-output/initiative-platform/spec-platform/sequencing.md`)

#### Proposal C1 — G1 required-first list (`line 24`)

**OLD:**
```markdown
  - *Forgejo runner relocation* off the cluster node, never shared with an executor.
```

**NEW:**
```markdown
  - *Forgejo runner relocation:* remove the privileged in-cluster runner and `forgejo-runner` namespace; run the replacement on a separate non-cluster host/VM or as a qualified unprivileged rootless host service on `node1` (no privileged containers, host runtime sockets, or Kubernetes access; host egress denies, resource quotas, and scoped workflow allowlist), never shared with an executor.
```

**Rationale:** Re-derives `sequencing.md` from the amended Architecture Spine G1 row.

---

### D. Epics & Epic 4 Context (`_bmad-output/initiative-platform/archive-v6/epics.md`, `_bmad-output/initiative-platform/archive-v6/epic-4-context.md`)

#### Proposal D1 — `AR-59` (`../archive-v6/epics.md`, `line 589`)

**OLD:**
```markdown
  - Forgejo runner relocation: move the privileged runner off the node and off any executor host.
```

**NEW:**
```markdown
  - Forgejo runner relocation: remove the privileged in-cluster runner and `forgejo-runner` namespace; run the replacement either on a separate non-cluster host/VM or as a qualified unprivileged rootless host service on `node1` (no privileged containers, host runtime sockets, or Kubernetes access; host egress denies, strict quotas, and explicit trusted-repository allowlist), never shared with any executor host.
```

#### Proposal D2 — Early independent track table (`../archive-v6/epics.md`, `line 727`)

**OLD:**
```markdown
| Move the privileged Forgejo runner off the cluster node and off any executor host | 4 | Must happen before staging holds real data. |
```

**NEW:**
```markdown
| Replace and remove the privileged in-cluster Forgejo runner (separate host/VM or qualified unprivileged rootless host service on `node1`, never shared with an executor) | 4 | Must happen before staging opens; removes active privileged DinD and Calico RBAC exposure. |
```

#### Proposal D3 — Story 4.3 (`../archive-v6/epics.md`, `lines 2170–2187`)

**OLD:**
```markdown
### Story 4.3: Relocate the privileged Forgejo runner

As Administrator,
I want the privileged Forgejo runner moved off the cluster node,
So that no privileged CI workload shares a host with staging, production or any executor.

**Repo:** Administrator operations · **Covers:** AR-59 (Forgejo relocation), AR-28 · *Independent, pull forward*

**Acceptance Criteria:**

**Given** the `forgejo-runner` namespace at Pod Security `privileged`
**When** this story completes
**Then** the runner runs on a separate machine or VM that is shared with no executor, and the namespace is removed from the cluster

**Given** the relocated runner
**When** Forgejo jobs run
**Then** they succeed with no access to the designated cluster's API or namespaces
```

**NEW:**
```markdown
### Story 4.3: Relocate the privileged Forgejo runner

As Administrator,
I want the privileged in-cluster Forgejo runner replaced outside Kubernetes and removed from the cluster,
So that no privileged CI workload, host runtime socket, or cluster authority shares Kubernetes or an executor host with staging or production.

**Repo:** Administrator operations · **Covers:** AR-59 (Forgejo relocation), AR-28 · *Independent, pull forward*

**Acceptance Criteria:**

**Given** the `forgejo-runner` namespace at Pod Security `privileged`
**When** this story completes
**Then** the replacement runner runs either on a separate non-cluster machine/VM or, under the approved [2026-12-01 same-host rootless exception](sprint-change-proposal-2026-12-01-forgejo-runner-same-host-rootless.md), as a dedicated unprivileged host OS service with a rootless container engine on `node1` enforcing zero privileged containers, zero host container-runtime sockets, strict systemd/cgroup CPU/memory/PID/disk quotas, host-side cluster egress denies, and an explicit trusted-repository workflow allowlist
**And** the runner is shared with no staging, production, or recovery executor or module-code sandbox, and namespace `forgejo-runner` plus its runner resources are removed from the cluster

**Given** the replacement runner and its approved Forgejo job allowlist
**When** Forgejo jobs run after cutover
**Then** allowlisted jobs pass (including measured rootless trials for container-using jobs such as `Hexalith.Folders` CI and nightly smoke) with no credentials or network access to the designated cluster's API, nodes, services, or namespaces, and statically blocked workflows remain excluded from the same-host runner
```

#### Proposal D4 — Epic 4 Context (`_bmad-output/initiative-platform/archive-v6/epic-4-context.md`, `line 46`)

**OLD:**
```markdown
- **Urgent cluster gates:** Close public Keycloak admin/master-realm routes and cluster consoles immediately (proven by external negative probes), disable anonymous registry reads after consumers hold credentials, and move the privileged Forgejo runner to an unshared host with no cluster API access. Record actual supported Kubernetes versions and post-upgrade health or restore proofs (Keycloak, OpenBao, Memories, Forgejo).
```

**NEW:**
```markdown
- **Urgent cluster gates:** Close public Keycloak admin/master-realm routes and cluster consoles immediately (proven by external negative probes), disable anonymous registry reads after consumers hold credentials, and replace/remove the privileged in-cluster Forgejo runner (on a separate non-cluster host/VM or as a qualified unprivileged rootless host service on `node1` with host egress denies, strict resource quotas, scoped trusted-repository allowlist, and zero Kubernetes/host-socket/executor access). Record actual supported Kubernetes versions and post-upgrade health or restore proofs (Keycloak, OpenBao, Memories, Forgejo).
```

**Rationale (D1–D4):** Keeps `AR-59`, Epic 4 summary, Story 4.3 acceptance criteria, and cached `epic-4-context.md` completely synchronized while preserving Story 4.3's ID and gating position before Story 4.14.

---

### E. Story 4.3 Implementation Spec & Offline Verifier (`4-3-relocate-the-privileged-forgejo-runner.md` and `eng/runner-relocation/`)

#### Proposal E1 — Story 4.3 Implementation Spec (`_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-relocate-the-privileged-forgejo-runner-plan.md`)

Update the spec to formalize two explicit signed placement modes (`separate-host` default vs. `same-host-rootless` referencing this approved Sprint Change Proposal):

1. **Administrator decisions:** Add explicit `placementMode` (`same-host-rootless` on `192.168.1.30` / `node1` with approved proposal reference), dedicated non-root OS user identity, pinned rootless container engine & Forgejo runner digests, systemd/cgroup CPU/memory/PID/disk quota values, host firewall egress-deny policy (covering `192.168.1.30`, loopback/host-bound API ports, `10.233.0.0/18`, `10.233.64.0/18`, DNS aliases, and proxies), and the **explicit Forgejo workflow allowlist** (starting with `Hexalith.Folders` CI & nightly smoke + any enrolled trusted repos, plus explicit signed exclusion of the 20 statically blocked GitHub workflows and untrusted PRs).
2. **Ordered tasks:**
   - Replace task 4.1 ("Prove it is neither `node1` nor a node in the designated cluster...") with placement-mode-aware hardening & isolation proof: under `same-host-rootless`, prove dedicated non-root OS user (`uid > 0`, no privileged/runtime group membership), dedicated rootless container engine (`privileged: false`, `no-new-privileges`, zero host runtime socket access), active systemd/cgroup quotas, zero executor/sandbox co-residency, and host-side outbound firewall denies blocking all direct/loopback/node-IP/CIDR/proxy paths to Kubernetes API and cluster workloads.
   - Add an explicit pre-cutover **Forgejo workflow enablement & live rootless trial gate**: confirm live Forgejo workflow definitions/allowlist for the enrolled repositories (beginning with `Hexalith.Folders` CI Dapr integration and nightly smoke), prove they execute cleanly on the dedicated rootless engine under the validation label, and prove in-job `probe_isolation.py` refuses every cluster API/node/service/pod/loopback/proxy route with zero credentials present.
   - Keep tasks 2, 3, 5–12 (private evidence root, signed source-drift checkpoints, non-overlapping validation/production labels, quiescence, credential revocation & denial proof, secure storage erasure + independent provider residual check, exact-UID deletion of `namespace/forgejo-runner` preserving shared `ClusterRoleBinding/calico-tiered-policy-passthrough`, post-removal verification, and independently reviewed signed `runner-relocation-result.json`) **100% intact**.
3. **Stop conditions:** Replace unconditional `node1` refusal with:
   - Stop provisioning if `placementMode == separate-host` and the target shares a host with `node1`, OR if in *either* mode the target shares a host with any staging/production/recovery executor or module-code sandbox.
   - Under `same-host-rootless`, stop provisioning/cutover if the runner runs as `root` or holds privileged/host-socket/Docker-group/Kubernetes access, if systemd/cgroup quotas are unconfigured/unverified, if any required allowlisted workflow fails on the rootless engine, if any of the 20 statically blocked workflow patterns or untrusted PR triggers are admitted, or if any in-job cluster/loopback/node-IP/CIDR/proxy probe succeeds.
4. **Acceptance criteria:** Mirror Proposal D3, preserving all three Given/When/Then criteria with the bounded `same-host-rootless` controls.

#### Proposal E2 — Offline Verifier & Tests (`eng/runner-relocation/`)

Update `verify_evidence.py`, `prepare.py`, `probe_isolation.py`, `README.md`, and `test_*.py`:
- Support signed `placementMode` in `decisions.json`:
  - Default `separate-host` keeps exact existing behavior (unconditionally refuses `node1`/`192.168.1.30`).
  - `same-host-rootless` requires a signed `sameHostExceptionApprovalReference` pointing to this approved Sprint Change Proposal, plus new mandatory fail-closed checks on `target-host-attestation.json` (dedicated non-root user + `uid > 0`, rootless container engine mode, zero host runtime sockets, zero `sudo`/docker/containerd group membership, active systemd/cgroup CPU/memory/PID/disk limits, zero executor/sandbox co-residency, and scoped workflow allowlist digest cross-checked against `same-host-job-evaluation.json` so zero statically blocked workflows are admitted).
- Extend `probe_isolation.py` / `verify_evidence.py` checks for `same-host-rootless` to verify host container-runtime sockets (`/var/run/docker.sock`, `/run/containerd/containerd.sock`, `/run/crio/crio.sock`) are absent/inaccessible inside the job container and loopback/node-IP Kubernetes API endpoints are refused.
- Add full positive and negative unit tests covering `same-host-rootless` acceptance and every new refusal condition while keeping all 50 existing tests passing.

## 5. Implementation handoff

**Scope classification:** **Moderate** — requires coordinated planning-artifact updates across PRD addendum, Architecture spine, Epics, Platform spec, and Story 4.3, plus verifier/test updates in `eng/runner-relocation/` before live operational execution.

| Role | Responsibilities | Completion criteria |
| --- | --- | --- |
| **Platform Product Owner / Developer** | Apply approved Proposals A–E1 across `addendum.md`, `ARCHITECTURE-SPINE.md`, `sequencing.md`, `../archive-v6/epics.md`, `epic-4-context.md`, and Story 4.3 spec; keep `sprint-status.yaml` tracker IDs and Story 4.3 `in-progress` status intact. | All planning docs consistent, links valid, no conflicting separate-host-only wording left in G1/AR-59/Story 4.3, and `AD-7` executor separation intact. |
| **Platform Developer** | Implement Proposal E2 in `eng/runner-relocation/` (`verify_evidence.py`, `prepare.py`, `probe_isolation.py`, `README.md`, `test_*.py`). | All existing 50 tests + new `same-host-rootless` positive/negative tests pass; `separate-host` mode remains strictly fail-closed on `node1`. |
| **Administrator (Live Operations)** | Supply the signed 5 Administrator decision groups (with `placementMode: same-host-rootless`, non-root user, pinned rootless engine & runner digests, systemd/cgroup quotas, host egress-deny rules, scoped Forgejo allowlist starting with `Hexalith.Folders`, secret-store enrollment/rotation, and storage erasure + residual check procedure), provision/harden the rootless host service on `192.168.1.30`, run the live validation matrix + `probe_isolation.py`, cut over, revoke old credentials, securely erase OpenEBS runner volumes, remove `namespace/forgejo-runner`, and sign `runner-relocation-result.json`. | `prepare.py check-bundle --stage final` passes on the signed private evidence attempt; sanitized summary committed to Story 4.3; `namespace/forgejo-runner` and privileged `dind` absent from `node1`. |

### Checklist and handoff record

- [x] Reproduced the `192.168.1.30` == `node1` Stop Condition from live read-only cluster observation and 19-repo workflow evaluation.
- [x] Completed full Change Navigation Checklist across Epic 4, downstream epics, PRD, Architecture Spine, `sequencing.md`, UI/UX (`N/A`), and `eng/runner-relocation/`.
- [x] Evaluated Direct Adjustment, Rollback, and MVP Review; selected Direct Adjustment (Moderate scope).
- [x] Drafted complete Batch edit proposals (Proposals A–E2) with before/after diffs and rationales.
- [x] Administrator approves this Sprint Change Proposal (approved 2026-12-01).
- [x] Apply approved planning edits (Proposals A–E1) and `eng/runner-relocation/` verifier updates (Proposal E2).
- [ ] Execute Story 4.3 live `same-host-rootless` qualification, cutover, secure erasure, and source removal.
