---
title: 'Story 4.28 Administrator approval packet'
type: feature
ticket: 28
created: '2026-12-04'
status: draft
baseline_revision: '40b423bef9c73ed2eb1c0d40653d3ebda61f6868'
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

**Disposition — Administrator approved the packet and chose to disable Rancher local sign-in. All execution approvals remain pending.** The Administrator replied “I approve” to the packet and “apply recommended” to the local-admin recommendation on 2026-12-04. These are document and policy decisions. They are not signed exact-attempt authorizations. The execution plan remains in draft. No live target was inspected or changed.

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

## Verification

Offline checks matched the four retained UIDs to the accepted result and verified both committed predecessor signatures against the pinned Administrator fingerprint. Local references and anchors resolved, and the decision table covers AC1–13. These are document and evidence checks only. No live 4.28 checks were run.
