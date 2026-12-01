---
story: '4.1'
attempt_id: '20261130t2106z-addon-approval'
approval_intent: acknowledged-in-conversation
formal_approval: unsigned
hop_2_gate: closed
mutation_authorized: false
---

# Story 4.1 add-on approval record

The Administrator confirmed ownership and approval in this conversation and delegated selection of the proposed window. The drafts name the Administrator as incident commander and recovery decision owner, this conversation as the proposed incident channel, and Codex as proposed operator under Administrator supervision. The records remain unsigned until the exact approval inputs are complete. [Signing preparation](../20261130t2050z-production-signing-preparation/summary.md)

| Change | Proposed UTC window on 2026-12-02 |
| --- | --- |
| [Calico](calico-approval-draft.json) | 19:00–20:15 |
| [Velero](velero-approval-draft.json) | 20:15–21:30, after passing Calico postflight |

The evening window is 20:00–22:30 Europe/Paris. If the required readiness and approval inputs are incomplete or Calico postflight fails, the affected change does not start in this window. [Earlier incident record](../20261001t114842z-maintenance-continuation/summary.md)

## Read-only Velero backup history

Scaleway listed 169 retained backup directories on the live backup location. All 169 had both backup metadata and a pod-volume index. The 177 recorded pod-volume uploads all use Kopia. The provider listed zero retained versions under the Restic repository prefix and zero noncurrent backup metadata versions. No observed retained backup needs a separate Restic restore lane. Recheck the retained history during the signed Velero change preflight. The scan read only the metadata index. [Provider metadata receipt](production-velero-metadata.json) · [Velero 1.19 Restic handling](https://velero.io/docs/v1.19/upgrade-to-1.19/)

## Production authority

The current session's SSH agent did not have the pinned signing key available. The final add-on records bind the exact effective manifests, UTC window, incident channel, operator, confirmed recovery owners and tested recovery decisions. Story 4.1 remains in progress. After the separately authorized add-on changes, fresh proofs are required before the approved V3 procedure and open Hop 2 gate can be signed. [Proof plan](../20261130t1955z-hop2-preparation/fresh-proof-plan.md) · [Maintenance V3](../../../../../../eng/kubernetes-upgrade/MAINTENANCE-V3.md)
