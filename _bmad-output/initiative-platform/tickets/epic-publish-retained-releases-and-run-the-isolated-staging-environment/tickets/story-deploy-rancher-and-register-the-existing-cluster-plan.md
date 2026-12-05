---
title: 'Story 4.28 Administrator approval packet'
type: feature
ticket: 28
created: '2026-12-04'
status: in-progress
baseline_revision: '732814dfb4468b0ccd4b9e45fcb9cd14612a301e'
route: full
route_source: auto
risk: high
review: ''
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context:
  - eng/cluster-management/RANCHER.md
  - _bmad-output/initiative-platform/spec-kubesphere-to-rancher/spec-kubesphere-to-rancher.md
---

# Story 4.28 Administrator approval packet

**Disposition — network-policy equivalence and placement held.** The Administrator approved the packet and chose to disable Rancher local sign-in on 2026-12-04. That policy is not yet applied. The [native discovery](../../../../implementation-artifacts/evidence/epic-4/4-28/s428-native-20261205t072931z/summary.md) and later [signed five-GET Calico investigation](../../../../implementation-artifacts/evidence/epic-4/4-28/s428-calico-order-20261205t083342z/summary.md) were read-only. The offline comparison found expected operator behavior that differs from the signed retirement baseline. The Administrator approved the Whisker DNS design for offline planning only. Local baseline acceptance and any operational release remain separate, pending decisions. No historical scope authorizes additional reads or mutations.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** R1 (environment isolation), R3 (no cross-environment authority), R32 (G1 readiness). Story obligations FR-9 (management recovery), FR-10 (environment separation), NFR-3 (access isolation), AR-59 (G1).

Qualify private Rancher management for the existing kubeadm cluster without making Rancher a dependency of native maintenance or recovery. Deliver a reviewable proposal and an evidence checklist. This packet is not the signed exact-attempt input or a Story 4.28 completion record.

## Boundaries & Constraints

**Always** preserve native kubeadm, external etcd, independent native access, workload and namespace state, storage identity and application deployment ownership. The Administrator is the sole human Administrator for both surfaces. No deputy or automatic account mapping is authorized. Keep secrets, live import bytes, full inventories, signed private decisions and custody details encrypted outside Git. Retain sanitized IDs, digests and outcomes here.

**Never** recreate the downstream cluster, expose public Rancher UI/API/proxy, enable unattended workload upgrades or Fleet application reconciliation, add optional stacks, make unrestricted namespace/security exceptions, or use an unverified registration download. Story 4.14 staging and G1 remain gated. Epic 8 owns integrated retention and RPO/RTO evidence, and Epic 9 owns recurring currency.

</frozen-after-approval>

## Evidence baseline

| Credit | What it establishes | What it does not establish |
|---|---|---|
| [4.26 qualification](../../../../implementation-artifacts/evidence/epic-4/4-26/20261004t165344z-qualification-assessment/qualification-assessment.json) and [owner design approval](../../../../implementation-artifacts/evidence/epic-4/4-26/20261004t085020z-owner-authorization/authorization.json) | Private single-node design and dated candidate identities | Allocated VM, authority issuance, accepted execution pins or operational readiness |
| [4.27 signed retirement result](../../../../implementation-artifacts/evidence/epic-4/4-27/s427-accept-20261130t1623z/result.json) | All 19 phases accepted, KubeSphere runtime/admission absent, protected state preserved, four active-authority objects retained | Cleanup authorization. The result’s closed upgrade gate is historical |
| [4.1 signed Hop 2 closeout](../../../../implementation-artifacts/evidence/epic-4/4-1/20261202t1310z-hop2/summary.md) | Same kubeadm workload cluster, **v1.34.9 → v1.35.11 → v1.36.7**, external etcd 3.6.5. All 30 PVCs Bound with unchanged UIDs, PVs and host paths, digest `b7cfe9b7f663fa10d03e51f09313feb1e3015f6bdcaa3079d64eb1f103fe260b`. Use the closeout’s workload and access probes as the comparison baseline | Fresh recovery evidence or a 4.28 change window |
| [Independent native access proof](../../../../implementation-artifacts/evidence/epic-4/4-26/20261004t112212z-independent-native-access/independent-native-access.json) | Existing CA-verified direct native break-glass independent of both managers at time of test | Qualification of the new named cert or a current live access test |

Use the [current staging sequence](../staging-sequence.md) over old topology/version and retained-object references in historical handoffs. Bind a fresh downstream identity check to the accepted `kube-system` UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557` and direct API trust.

## Proposed management target and artifact gate

Evaluate the current bare-metal host first. Propose a separate Ubuntu Server 24.04 LTS amd64 guest with 4 vCPU, 16 GiB RAM and 80 GiB SSD. The dated host allowance including overhead is 4.5 CPU, 18 GiB RAM and 100 GiB storage, not a measured reservation. Require fresh contention, disk health/IOPS, reservation and kubelet disk-eviction review, exact OS media/patch identity, and current power/storage/network costs. If it cannot fit without disruption, submit an alternate host and cost decision. Single-node K3s with proposed SQLite and one Rancher replica has no HA. Same-host placement shares failure with workloads. [Approved design and placement limits](../../../../../eng/cluster-management/RANCHER.md#approved-vm-connectivity-and-cost-plan)

Propose `rancher.mgmt.hexalith.com` on internal DNS with a private CA-supplied TLS certificate. Bind the actual guest network, LAN/VPN administration, narrowly scoped guest SSH/native K3s API and downstream agent HTTPS, plus required private DNS/NTP/artifact/backup flows. Verify browser and agent trust, tunnel connectivity, and external and unauthorized refusal from separate vantages. No public DNS, NAT or route for management. [Private connectivity design](../../../../../eng/cluster-management/RANCHER.md#approved-vm-connectivity-and-cost-plan)

| Dated candidate from 4.26 | Retained SHA-256 |
|---|---|
| K3s amd64 `v1.35.9+k3s1` | `897acb21cca57d477a211102251a6591450ce767344a9faaa121a1007ca9fa9a` |
| Rancher community chart/app `2.15.2` | `855cb9be954f65a31b9a8c77f7aebce125c2d7797425257d21d35e3380816ac8` |
| Backup chart `110.0.2+up11.0.3` | `aedaceec644a240eeda3c6a3c6cc211c45161981cc1bbe9631fa50308aebd6c2` |
| Backup CRD chart `110.0.2+up11.0.3` | `523714ef630f9d1675f423bca8f7d7ece13034ac7876c276bb6792b11fd0301b` |
| Management Helm `3.22.0` archive | `1e4ab49e429626cf6c6958d914248b78c9730803c2751b87627e171dc800e7bb` |

The SUSE matrix lists K3s hosting and generic imports separately, both across Kubernetes v1.34–v1.36. This places the proposed minor versions within the published ranges. It does not qualify the exact patches, platform, or rendered configuration. Revalidate exact hosting/import support, advisories and licensing within 24 hours of execution. The retained target review lists 13 image manifests as starting inputs, not an accepted inventory. Before install or import, bind exact K3s and Helm artifacts to publisher-signature evidence and independently trusted signer identities. Require an SBOM and vulnerability result for every rendered/deployed image digest, including agents and add-ons, with scanner and database identity. A missing or failed item blocks its use unless the Administrator records equivalent provenance or accepts residual risk for that exact digest. Changes to artifacts or renders reopen the gate. [SUSE support matrix](https://www.suse.com/suse-rancher/support-matrix/all-supported-versions/rancher-v2-15-2/) · [Dated artifact ledger](../../../../implementation-artifacts/evidence/epic-4/4-26/20261004t095137z-target-review/target-review.json)

## Exact legacy cleanup candidates

The Administrator review date in the accepted retirement result is **2026-12-31**, not the earlier November 3 date. These are historical identities for proposal only. Bind current native API resource versions, full content and owner/dependency readback privately. Explicitly approve only the named finalizers on their matching UIDs, and account for the CRB’s dependency on the GlobalRoleBinding before any deletion. No wildcard deletion, unreviewed cascade or CRD/namespace removal.

| API / object | Accepted UID | Proposed scope |
|---|---|---|
| `rbac.authorization.k8s.io/v1` ClusterRoleBinding `jpiquot-cluster-admin` | `fe4fd46f-c040-4719-931f-b9af54cedcde` | Remove this binding, including its User and dangling ServiceAccount grant to `kubesphere-system/kubesphere.users.jpiquot`. No ServiceAccount creation or deletion |
| `iam.kubesphere.io/v1beta1` GlobalRoleBinding `jpiquot-platform-admin` | `95c50881-600d-42cf-8d66-52956fa34694` | Separate decision for `finalizers.kubesphere.io/globalrolebindings` |
| `iam.kubesphere.io/v1beta1` User `jpiquot` | `0a138b8e-cd87-4d62-ae7e-0f73b194773d` | Separate decision for `finalizers.kubesphere.io/users` |
| `v1` Secret `kubesphere-system/kubeconfig-jpiquot` | `41fb8295-bee3-439c-8f9d-7dec999b87ae` | Exact object only, encrypted custody |

`LoginRecord/jpiquot-dgjhn` (historical UID `501f5739-eacd-4448-b7d6-f1994c0551cf`) was already accepted absent. Verify absence only. Do not recreate it or put it in the removal set. [Accepted absence](../../../../../eng/cluster-management/RETIRE-KUBESPHERE.md#accepted-pre-existing-audit-record-absence-2026-10-31) · [Historical finalizer and owner inventory](../../../../implementation-artifacts/evidence/epic-4/4-26/20261004t085143z-census/inventory.json)

## Administrator decisions and required evidence

All operational releases are **held**. The local sign-in policy is decided but not applied or tested. The first operational proposal should request bounded capacity, network and native baseline collection only. Later decisions must bind the exact target and separately approved scope. Before downstream changes, recheck direct native access and current native recovery readiness. Do not reuse the December 2 hop window or its expired backup gate. Every mutation record must name the operator, approver, attempt and window, procedure and input digests, exact affected resources, evidence freshness, and stop/fencing/recovery disposition. Approval of this packet does not substitute for any of those records.

| Decision to record | Evidence before release and evidence to retain afterward |
|---|---|
| **Placement, private network and install** · AC1–2, 10 | Approve exact capacity, cost, host reservation/eviction decision, VM/OS, TLS/firewall and retained artifact tuple. Record actual deployment versions, final placement, resource use, licenses and owner. Demonstrate private authorized UI/API use and public/unauthorized denial. |
| **Named native credential** · AC4, 8, 11 | Approve a one-year client cert with a unique, never-reused CN and no O field or group grants. Verify its own unowned ClusterRoleBinding is the sole administrative grant. Under a separately scoped test with independent native access preserved, prove removal of that binding revokes the grant. Read back the final binding and demonstrate direct native administration before the cleanup decision. |
| **Exact legacy removal** · AC12 | Approve the four-object scope and each of the two named finalizers only after replacement native access passes. Refuse mismatched UID, version, owners, subjects, finalizers or dependencies. Afterward prove native absence of all four objects and the dangling grant, continued LoginRecord absence and working replacement access. |
| **Local Administrator and identity** · AC4, 13 | **Decision approved: disable local sign-in.** Retain the 2026-10-03 Keycloak MFA decision. No standing MFA-less Rancher fallback is authorized. Apply and qualify the policy only in an approved attempt, as described below. Publish only the choice and results. |
| **Generic import and preservation** · AC3–6 | Inspect exact CA-verified registration bytes before applying. Bind downstream UID, rendered image/RBAC inventory, agent namespaces/accounts/roles, CRDs/admission and narrow system exceptions. Approve only generic import of the existing cluster. Prove healthy agents, representative admin/read operations, identical protected workloads/namespaces/PVCs, matching smoke outcomes and existing deployment workflow ownership. Check native/Rancher sole-Administrator authority and that staging, workload/service and executor identities cannot obtain global/cluster-owner roles, production proxy access or usable production credentials. Inventory new reconcilers, including any required internal Fleet, without app-writing authority. |
| **Backups, isolated restore and reconnection** · AC7–8 | Approve immutable encrypted off-node Rancher app backup and distinct K3s datastore/OS/config/CA/token/disk recovery, separate key/config custody, independent read/decrypt, and isolated target/network. Prove the restored manager cannot reach live manager, downstream APIs or agents. Validate Administrator-signed authority lineage against an independently authenticated off-site head, including post-cut revocations under source loss. Missing, stale, conflicting or gapped authority keeps the target fenced. Prove stale manager, agent and revoked credentials are denied, no deputy appears, and native authorized maintenance works with Rancher unreachable. Reconnection is a separate decision after proof. Manager backups recover neither downstream business data nor external etcd. |
| **Closeout before staging and G1** · AC9 | Require signed outcomes for all prior rows, pinned install/upgrade/backup/restore runbooks and actual profile inventory. Record Administrator ownership for currency, renewal, monitoring and recovery, measured limits and initial recovery timings. Continue native workload backup independently. |

### Qualification of the approved local sign-in policy

1. Verify Keycloak MFA and direct, independent native access to both the workload cluster and management K3s before disabling local Rancher sign-in. Neither native path may depend on Rancher-issued credentials. Do not delete the Rancher user linked to the external Administrator identity. [SUSE authentication guide](https://documentation.suse.com/cloudnative/rancher-manager/latest/en/rancher-admin/users/authn-and-authz/authn-and-authz.html)
2. Qualify Rancher 2.15’s `hide-local-auth-provider` control for the exact release with Keycloak configured and active. Inventory and separately revoke already-issued local Rancher API keys, which the flag does not revoke. Verify rejected use of revoked credentials and no deputy or other unauthorized authority. [SUSE feature flags](https://documentation.suse.com/en-us/cloudnative/rancher-manager/v2.15/en/installation-and-upgrade/references/feature-flags.html)
3. During the approved Keycloak-unavailable drill, verify fresh local UI, API and CLI sign-ins fail and public and unauthorized access stays denied. Demonstrate a representative authorized recovery operation directly on the workload cluster, plus independent native management K3s access. Verify Keycloak MFA sign-in after recovery and confirm the isolated restore does not re-enable local login or revive revoked credentials before reconnection.

On drift, failed denial/isolation, lost native access, unexpected workload/storage changes or unreadable evidence, stop the relevant attempt, preserve evidence and retain fencing. Resume only on a reviewed forward recovery decision. No automatic retry, blanket rollback or restoration into a running workload cluster follows from this packet.

If a deputy is named later, require a separate narrowly scoped recovery decision with negative grant and global-role tests. Restore must not expand that scope or allow the deputy to approve releases or grant admission.

## Code Map

- `eng/cluster-management/RANCHER.md` governs placement, connectivity, import and independent recovery design. Use the signed baseline and the newer decisions above where they supersede its dated values. Keep management outside Aspire and the application release.
- `eng/cluster-management/qualify.py` has direct native endpoint validation, bounded command capture and projections. Reuse those patterns, not the broad Story 4.26 collector. `eng/cluster-management/evidence.py` provides immutable encrypted capture and independent readback.
- `eng/kubernetes-upgrade/verify_prerequisites.py` provides pinned-signature verification. Verify each predecessor under its own namespace. `eng/cluster-management/retire.py` is Story 4.27-specific. Reuse exact-resource and drift-guard patterns only.
- `eng/recovery-preparation/recovery_execution_boundary.py` and `eng/recovery-preparation/test_native_client_certificate.py` provide offline certificate qualification checks, not a live issuance or grant path.

## Tasks & Acceptance

- [x] [`eng/cluster-management/RANCHER-PREFLIGHT.md`](../../../../../eng/cluster-management/RANCHER-PREFLIGHT.md) — prepare the first read-only procedure and Administrator approval request. Specify host capacity/reservations and existing disk telemetry, planned private network/TLS dependencies, and a native GET/list allowlist for version, identity, node, workload/storage health and named authority objects. Bind exact targets, operator, tool and procedure digests, time bounds, and private evidence destination in the attempt input. Do not query live targets until that scope is approved.
- [ ] `eng/cluster-management/RANCHER-PREFLIGHT.md` — after discovery approval, verify native CA and workload-cluster UID before other API reads, then collect the exact scope. Compare protection and read-only health against the signed baseline. Return a placement decision with contention, disk eviction, cost and uncertainty explicit. Encrypt raw results before writing and verify readback. Stop on mismatch or incomplete observations. No VM reservation, network changes, write canaries, server-side dry run, or live import belongs to discovery.
- [ ] `eng/cluster-management/RANCHER.md` — pin a supported Community tuple, reconcile artifact authenticity and realized images, and prepare the pinned install, upgrade and access procedures. Provision only on exact approval. Qualify private TLS, administrator MFA and the approved no-local-sign-in policy.
- [ ] `eng/cluster-management/RANCHER.md` — qualify the named native certificate and revocation without losing independent access. Submit a separate exact legacy cleanup decision only after replacement access passes. Review a CA-verified generic import manifest and its effective authority before seeking separate approval to apply it. Compare protected state and deployment ownership after import.
- [ ] `eng/cluster-management/RANCHER-RECOVERY.md` — pin the separate backup and restore runbooks, qualify them in the approved isolated target, and test revoked authority, fencing and native continuity before requesting any reconnection.
- [ ] `_bmad-output/implementation-artifacts/evidence/epic-4/4-28/` — retain sanitized signed outcomes for each criterion and the actual profile inventory. Keep staging and G1 gated until Administrator acceptance.

**Acceptance criteria**

- **AC1–2.** When the approved placement and install finish, the inventory records the exact Kubernetes-hosted stack, license, owner, measured use and single-node limits. The declared endpoint passes browser/agent CA verification and authorized connectivity. Separate public and unauthorized checks deny access.
- **AC3, AC5–6.** When the approved manifest is applied, the same native cluster UID reports a healthy generic import and passes representative read/admin and workload checks. The recorded agent, RBAC, CRD and admission exceptions affect only the reviewed system resources. Namespace and storage identities, application restrictions, network policy and executor authority remain intact. No optional stacks, automatic workload upgrades or Fleet application reconciliation appear.
- **AC4, AC13.** When access is qualified, only the Administrator holds human native cluster-admin and Rancher admin. Keycloak enforces MFA, and token rotation/revocation is evidenced. Unentitled staging, workload/service and executor identities cannot obtain global/cluster-owner roles, a production proxy or usable production credentials. When Keycloak is unavailable, local UI/API/CLI sign-in and public/unauthorized access fail, while direct native recovery still works.
- **AC7–8.** When the immutable encrypted off-node backups are restored in isolation, management configuration and current authorized state are verified independently of downstream data and etcd. When the live authority source is unavailable, a verified off-site head and complete signed lineage cover post-cut revocations. Stale manager, agent and revoked credentials are denied, no deputy appears, and native authorized maintenance works with Rancher unreachable. The target stays fenced pending separate reconnection approval.
- **AC9.** When closing 4.28, the signed outcomes, pinned deployment/upgrade/backup/restore procedures and observed profile identify currency, renewal, monitoring and recovery owners. Epic 8 still owns integrated retention and RPO/RTO evidence.
- **AC10.** Before installation or import, every candidate input and deployed image has the required exact identity, verified artifact provenance or Administrator disposition, and a matching digest-bound SBOM and vulnerability result for every image or exact authorized exception. Reject unapproved omissions or render drift.
- **AC11.** When the named one-year certificate is qualified, its unique never-reused CN has no organization or privileged group grants. Its own unowned ClusterRoleBinding supplies its sole admin grant. Tested removal revokes access, and final binding readback plus direct administration pass before cleanup.
- **AC12.** When exact cleanup is separately approved and executed, native readback proves the four retained objects and dangling grant are absent, the LoginRecord stays absent, and the named Administrator still has direct access. The two finalizer decisions are explicit.

## Implementation Notes

The approved implementation slice is preparation of the read-only procedure and its approval request. Stop at that operational approval boundary. Later deployment and restore procedures depend on the accepted discovery results. This repository work cannot bind unprovided private operator/target/window inputs or sign on the Administrator's behalf.

The preflight procedure and unsigned formal request were prepared before any live collection. The Administrator-directed preliminary reads did not run the formal discovery attempt. The [unsigned attempt worksheet](../../../../../eng/cluster-management/RANCHER-PREFLIGHT-ATTEMPT.md) retains the original bindings for reference. It is not a pending request, and the Calico hold requires a separate Administrator decision on any forward scope. The discovery comparison accounts for the signed Story 4.3 runner removal in the workload and namespace cohorts as well as storage.

Preliminary observation on 2026-12-04. The retained SSH host key matched, but client authentication did not complete and no remote command ran (encrypted receipt `s428-host-observation-20261204t225007z`). Direct native kubectl then verified the expected cluster and node, Kubernetes v1.36.7, a Ready/schedulable node with no reported DiskPressure or MemoryPressure, and 28 Bound PVCs in five GETs with no writes (encrypted receipts `s428-native-observation-20261204t225216z`). The 30-to-28 difference is accounted for by [Story 4.3 runner removal](../../../../implementation-artifacts/evidence/epic-4/4-3/20261202t1735z-relocation/summary.md). Four Story 4.3 records verified under the pinned Administrator key. Combining the observed 28 PVC/PV/path tuples with the two exact signed removals reproduced the Hop 2 digest. Host reservation, disk health and telemetry, full discovery and deployment remain open.

Preliminary host follow-up at 2026-12-04 23:01 UTC (2026-12-05 local). The first SSH failure was corrected after diagnostics showed the server accepted the public key but the local passphrase-protected identity was not loaded. The Administrator unlocked it in the local agent, and the pinned-host alias completed the read-only batch (encrypted receipt `s428-host-observation-20261204t230110z`). The bare-metal host exposed KVM and reported 32 logical CPUs, 125.7 GiB RAM with 112.8 GiB available, and 780.2 GiB free on the root filesystem backing the observed libvirt, kubelet and containerd paths. OpenEBS was on a separate filesystem with 863.5 GiB free. Libvirt daemons reported inactive at the sample. This snapshot does not establish a reservation, service readiness, sustained contention, disk health, or a placement decision. No remote config changed.

The Administrator approved the subsequent read-only placement checks. The [placement assessment](../../../../../eng/cluster-management/RANCHER-PLACEMENT-ASSESSMENT.md) records seven days of host telemetry, NVMe health, the active libvirt socket, effective kubelet eviction inputs and the native pod resource budget. The current host remains a viable candidate, but allocation is held until the Administrator can review exact reservations, shared-root disk/inode protections, private networking, costs and first boot. No load or remote change was introduced.

On 2026-12-05 at 07:17 UTC, the Administrator approved one preliminary SSH read to hash the existing host tools. The pinned host key and loaded client identity were verified before connection. The single command returned all 25 expected SHA-256 digests, with zero Kubernetes requests and no configuration changes. The encrypted receipt `s428-host-fingerprints-20261205t071754780323z` passed independent readback and supplies the host tool baseline for the unsigned discovery attempt. It does not release formal discovery.

Prepared exact native discovery request `s428-native-20261205t072931z` for the Administrator's detached signature. The input specifies 32 fixed GET rows before bounded pagination and uses the existing host observations offline, with no new SSH. The capture helper passed local TLS configuration and custody checks. Its execute path declined the unsigned input before any connection. The native comparison, placement decision and all later operational scopes remain unexecuted.

The Administrator signed the exact native scope. The [sanitized discovery result](../../../../implementation-artifacts/evidence/epic-4/4-28/s428-native-20261205t072931z/summary.md) records 33 GETs with no writes, matching protected workloads, namespaces and PVCs, and native credential-free denial. Three historical Tigera-owned Kubernetes NetworkPolicies were absent. The signed 4.1 Calico postflight identifies corresponding system-tier policies, but the current replacement objects were outside that attempt's scope. Network-policy equivalence and placement stayed held.

### Calico hold — historical four-GET scope and stop conditions

The scope below is historical. The authorized attempt stopped after the second GET, with no authority to resume from that point. The Administrator must review the reported drift and separately approve any forward investigation or remediation. The two unissued paths are not a remaining execution allowance.

The 4.28 discovery approval, the 4.1 Hop 2 closeout and Calico postflight, and the 4.27 retirement result verified offline under the pinned Administrator key. Reuse 4.28's 18 matching Kubernetes NetworkPolicies and separately accounted-for runner policy absence. The signed Calico postflight binds the three replacement names, not their complete rule bodies. The private legacy policy export and Calico API discovery export match the ciphertext digests in the [signed 4.27 result](../../../../implementation-artifacts/evidence/epic-4/4-27/s427-accept-20261130t1623z/result.json). Use that policy export for the full old selectors and rules, and the [signed Hop 2 closeout](../../../../implementation-artifacts/evidence/epic-4/4-1/20261202t1310z-hop2/summary.md) for the signed Calico postflight binding.

The approved scope was one fresh attempt on the same CA-verified direct native Kubernetes API origin, existing credential and vantage used by the signed discovery. It required binding the exact four paths, origin, TLS server name, CA and credential identity, operator, tools, comparison inputs, UTC window and new encrypted evidence destination in the private approval record. It permitted four authenticated HTTPS GETs at most, sequentially, with JSON responses, no query strings, no retries or redirects, 10 seconds and 256 KiB per response, and at most 40 seconds on the wire. It used the existing direct transport and encrypted receipt/readback primitives without replaying the broader discovery collector.

| Order | Exact GET path | Required check |
|---|---|---|
| 1 | `/api/v1/namespaces/kube-system` | HTTP 200, `v1 Namespace`, exact name and accepted UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557`. Verify identity and encrypted receipt readback before reading policies. |
| 2 | `/apis/projectcalico.org/v3/namespaces/calico-system/networkpolicies/calico-system.apiserver-access` | Replaces `allow-apiserver`. Preserve the API-server pod selection and ingress on TCP 5443 without widening access or changing egress isolation. |
| 3 | `/apis/projectcalico.org/v3/namespaces/calico-system/networkpolicies/calico-system.goldmane` | Replaces `goldmane`. Preserve the Goldmane pod selection and ingress on TCP 7443 without widening access or changing egress isolation. |
| 4 | `/apis/projectcalico.org/v3/namespaces/calico-system/networkpolicies/calico-system.whisker` | Replaces `whisker`. Preserve denied ingress and restrict egress to Goldmane in the same namespace on TCP 7443 and the intended DNS endpoints in `kube-system` on TCP/UDP 53. |

For each policy require HTTP 200, the exact API version, kind, namespace, name and `calico-system` tier, and operator provenance consistent with the replacement. Compare the full ordered ingress and egress actions, policy directions, workload and peer selectors, namespace or service-account scope, protocols, ports, and any deny or pass behavior offline. Check that the selected workload and allowed traffic match the signed baseline after accounting for the translation from Kubernetes to Calico tier semantics. A name match or a syntactic selector match alone is insufficient. Verify encrypted receipt readback. Record presence and configuration equivalence separately. If a replacement relies on a tier default, companion policy or effective ordering that retained evidence cannot establish, report that dependency and keep equivalence held pending a separate exact approval. Stop on missing objects, unexpected responses, scope or rule drift, or unreadable evidence. Do not expand the request list.

This checks declared configuration only. It does not show current packet-level enforcement or requalify application isolation. No Secret reads, lists, watches, SSH, traffic probes, policy changes, VM allocation, Rancher installation or registration. Placement, Story 4.28 acceptance, staging and G1 remain held.

### Calico follow-up — Whisker DNS design approved offline, live qualification held

Carry forward the [Administrator-approved offline Whisker DNS proposal](../../../../implementation-artifacts/evidence/epic-4/4-28/s428-calico-order-20261205t083342z/whisker-dns-proposal.md) unchanged. It proposes a Platform-owned `platform-whisker-dns` tier (order 90, default `Pass`) and the namespaced `platform-whisker-dns.whisker-to-nodelocal` policy in `calico-system`. The proposal allows only egress from `k8s-app=whisker` with service account `whisker` to `169.254.25.10/32` on UDP and TCP 53. Other traffic continues through existing policy. No Tigera-managed object is changed.

| Question | What the retained evidence establishes | What still requires live proof |
| --- | --- | --- |
| Which resolver does Whisker use? | The captured Whisker Pod on `node1` uses `ClusterFirst` with no DNS override. The retained kubelet and DNS configuration point to `169.254.25.10`, and the host-networked `nodelocaldns` DaemonSet declares that address on UDP and TCP 53. This is the configured first hop, not a CoreDNS Pod destination. | The running Whisker container's effective resolver configuration and the destination its DNS traffic actually uses. |
| Does Whisker get UDP and TCP 53? | The generated Whisker policy permits UDP 53 to selected DNS Pods, not an explicit Allow to the node-local address, and lacks TCP 53. The pinned operator looks for `node-local-dns`, not the captured `nodelocaldns`. NodeLocal DNS `force_tcp` controls upstream forwarding, not Whisker's own behavior. | From the Whisker workload, a normal UDP answer, a direct TCP answer, and a Whisker lookup that gets a truncated UDP reply and then completes over TCP to the same resolver. TCP success alone does not prove fallback. |
| Would the proposed tier enforce only that exception? | In the captured configuration `calico-system` is at order 100 with default `Deny`. Calico supports an earlier custom tier with `Pass` for unmatched traffic. This is a rule-order assessment, not an enforcement result on the workload-to-host path. | Current name availability and applicable order, then dataplane evidence under a separately authorized rollout. Verify Whisker to Goldmane TCP 7443 still works and that another workload, address, or port gains no access. API admission alone is not proof. |

Preserve the Calico API aggregation path (Service TCP 443 to backend TCP 5443). The all-source Pod ingress on TCP 443, 8080 and 10443 remains unaccepted. Goldmane's retained mount points to a ConfigMap captured with `emitFlows: false`. That is not live flow-emission proof and does not justify a Guardian allowance. Do not repair the expected missing owner reference on the DNS companion or change Dapr mTLS, invocation ACLs, or network policy.

#### Unsigned Administrator review request — Whisker DNS pre-rollout validation only

**2026-12-05 — TCP fallback not proven.** The [retained investigation](../../../../implementation-artifacts/evidence/epic-4/4-28/s428-calico-order-20261205t083342z/summary.md) did not observe Whisker's own client retrying a truncated UDP reply over TCP. Neither a direct TCP answer nor NodeLocal DNS's upstream `force_tcp` would prove that behavior.

**Binding gate — unsigned and unexecuted.** The owner must supply both an existing, approved observation method for the Whisker backend and an existing cluster-internal DNS record that deterministically produces a truncated UDP reply for Whisker's own lookup. The method must correlate the `TC=1` reply with Whisker's TCP query and answer at the same resolver. Neither input has been supplied for binding. If both are supplied, finish binding the exact scope below offline and leave it unsigned for separate Administrator review. Do not bind a reduced request or substitute a test client's fallback.

**Administrator decision — 2026-12-05.** The Administrator commissioned the [separate offline test-design proposal](../../../../../eng/cluster-management/RANCHER-WHISKER-DNS-TEST-DESIGN.md). The current validation request remains unsigned and unexecuted. This decision covers the proposal only, not implementation or execution. Neither the proposal nor offline scope binding authorizes cluster work, accepts a baseline, or releases any hold.

Fresh evidence is indispensable to assess the running resolver and packet path before any rollout decision. The offline design does not need it. Request one bounded observation of the existing Whisker workload on the same downstream cluster, with no writes to cluster resources and no rollout. **This draft is not executable and grants no authority.**

1. Make at most five sequential authenticated GETs on the direct CA-verified native API. Allow 10 seconds and 256 KiB per response, no query strings, retries, redirects, pagination or additional inventory. Stop before probing on incomplete results, changed matching rules or order, an occupied name, or any identity mismatch.

   | Exact GET path in order | Required result |
   | --- | --- |
   | `/api/v1/namespaces/kube-system` | `200`, UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557`. Verify before the other reads. |
   | `/api/v1/namespaces/calico-system/pods/<bound-whisker-pod>` | `200`, exact bound UID and backend container identity, `node1`, `k8s-app=whisker`, service account `whisker`, `ClusterFirst` and no DNS override. |
   | `/apis/projectcalico.org/v3/tiers` | `200`, complete tier order, `platform-whisker-dns` absent, and the proposed order 90 still ahead of the applicable `calico-system` tier at order 100 with default `Deny`. |
   | `/apis/projectcalico.org/v3/namespaces/calico-system/networkpolicies/calico-system.whisker` | `200`, current Whisker rules match the retained rules. |
   | `/apis/projectcalico.org/v3/namespaces/calico-system/networkpolicies/platform-whisker-dns.whisker-to-nodelocal` | `404 NotFound` for the exact proposed policy name. |

2. Use at most one observation session in the existing Whisker backend container with an already available, approved method. Cap it at 30 seconds and 16 KiB of output, with 5 seconds per lookup. Read `/etc/resolv.conf` first and stop if the configured resolver does not match `169.254.25.10`. Permit one UDP-only lookup and one direct TCP lookup to `169.254.25.10:53` for a bound cluster-internal name, record type and expected answer. Permit one additional lookup through Whisker's own client only if an existing, bound cluster-internal test record can produce a deterministic truncated UDP response and the observation can correlate that response (`TC=1`) with the corresponding TCP query and answer at the same endpoint. Allow no other DNS target, query name, or retries besides that fallback. If the client, tooling or truncation stimulus is unavailable, record the affected check as not proven. Do not inject a container, copy tools, grant access, change DNS or policy, or substitute a test client's fallback for Whisker's. Record response, timeout, or inconclusive separately for each check. A timeout does not identify the blocking rule.

Before seeking a detached signature, bind the exact Pod name, UID, container and image identity, API origin/TLS/CA and principal, ordered request paths, operator, exact observation command, tools and probe inputs by digest, UTC window, and new encrypted owner-only receipt destination with independent readback. Stop on mismatch or unreadable receipts. No broad discovery or replay of historical scopes. A result would describe only the current path. It would not establish enforcement of the unapplied proposal, authorize a change, accept a baseline, or lift equivalence, remediation, placement, VM allocation, Rancher installation or registration, staging, or G1 holds.

## Plan Change Log

- **2026-12-05 repository verification.** The operator handoffs now reflect the Calico stop, actual Kubernetes hops, retained authority objects and approved local sign-in decision. Both predecessor signatures and checksum ledgers verified, local links resolved, and all 325 cluster-management tests passed. No live requests were made during this verification. Story acceptance still requires the Administrator's forward decision and live qualification.
- **2026-12-05 Calico follow-up — held.** The Administrator approved the four-GET scope. The [attempt result](../../../../implementation-artifacts/evidence/epic-4/4-28/s428-calico-20261205t074752985310z/summary.md) records two GETs, verified cluster identity and API-server replacement presence, and a stop on additional declared ingress ports. Goldmane and Whisker were not read. No policy change, placement release or Rancher work followed.
- **2026-12-05 signed five-GET investigation and offline assessment — held.** The separate [evidence and decision brief](../../../../implementation-artifacts/evidence/epic-4/4-28/s428-calico-order-20261205t083342z/summary.md) covers the API-server, Goldmane and Whisker policy differences. The absence of a controller owner reference on the DNS companion is expected, not a defect to fix. The rule differences match the pinned operator but are not an accepted local baseline, and live enforcement was not tested. That assessment requested no new live work.
- **2026-12-05 offline follow-up — held.** The [port and peer review](../../../../implementation-artifacts/evidence/epic-4/4-28/s428-calico-order-20261205t083342z/port-and-peer-review.md) distinguishes the required Calico aggregation path from the broader policy Allow, flags Goldmane's Guardian push setting for retained evidence review, and keeps Whisker DNS fallback separate from Dapr network access. The Administrator approved the Whisker DNS design offline. The pre-rollout validation request above is unsigned and unexecuted. No local baseline acceptance or live change followed.

## Review Triage Log

## Design Notes

**2026-12-04 artifact currency update.** Do not carry Rancher Community 2.15.2 forward as an execution pin. SUSE lists Rancher and Fleet security fixes in 2.15.3, which upstream confirms as a Community release. The release table lists 2.15.4 as Prime-only. Start Community requalification at 2.15.3 or a newer supported Community build verified at execution. Do not infer the approved edition or artifact provenance from a Git tag, published checksum or support matrix. [SUSE security advisories](https://documentation.suse.com/cloudnative/rancher-manager/latest/en/security/cves.html) · [Community 2.15.3 notes](https://github.com/rancher/rancher/releases/tag/v2.15.3) · [SUSE release table](https://documentation.suse.com/cloudnative/rancher-manager/latest/en/release-notes.html)

Use the signed Hop 2 storage comparison format or compare canonical tuples against the owner-retained baseline. Do not compare a digest of a different projection. Read-only preflight credits only its declared health checks. Admission dry runs and write canaries from the prior hop are not authorized by discovery.

## Verification

- Verify both committed predecessor signatures against the pinned Administrator key and check their committed checksum ledgers. Compare retained UID and PVC baseline references. Run `git diff --check` and verify local links.
- If collection code changes, run `run-with-temp python3 -B -m unittest discover -s eng/cluster-management -p 'test_*.py'` plus synthetic wrong-CA/UID, scope-escape and encrypt/readback-failure tests. Verify zero mutation requests in discovery. Document and fixture checks grant no operational authority.
- Before completion, verify the live receipts for every criterion above, including the post-cut revocation/isolated restore and native continuity checks. The historical packet checks matched four retained UIDs and both predecessor signatures, but ran no live Story 4.28 checks.
