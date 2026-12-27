---
title: "Story 4.42 · Can an archive opening be proved before sign-in?"
template: solution-design
version: 1.0.0
category: decisions
status: final
created: "2026-12-27"
updated: "2026-12-27"
author: "Winston (System Architect)"
decision_33: "A · Offline assessment of opening changes, existing equipment and services first"
operational_status: HOLD
live_authority_granted: false
sources:
  - ../tickets/story-prepare-the-administrator-key-and-witness-decisions-offline.md
  - ../tickets/story-prepare-the-administrator-key-and-witness-decisions-offline-result.md
  - ../staging-sequence.md
  - ../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md
  - ../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
  - ../plan-s434-administrator-mfa-execution-and-recovery.md
  - ../tickets/story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md
  - ../../../../../eng/admin-exposure/keycloak-mfa.md
  - ../tickets/story-apply-publication-and-operations-repository-controls-plan.md
  - ../tickets/story-qualify-independent-recovery-custody-and-alert-delivery.md
  - ../tickets/story-verify-the-keycloak-baseline-and-live-audit-method.md
---

# Story 4.42 · Can an archive opening be proved before sign-in?

**27 December 2026 · Final offline finding for Sofia · HOLD · Unsigned**

## Executive summary

**No guarantee with the reported mechanism. Keep the archive sealed.** The Administrator selected [decision 33, Option A](../tickets/story-prepare-the-administrator-key-and-witness-decisions-offline.md#private-evidence-review). This permits assessing changes to how the archive opens, prioritizing existing equipment and services. It selects no replacement and approves no change.

**First gap — Recovery custodian, with Identity and Audit.** No record establishes that a single protected component controls every actual decryption and that independent evidence survives even immediate loss of the recovery device. The reported external service records key release decisions. Its feed alone cannot close this gap. Additional capabilities of the existing service and device are unknown.

**Recommendation.** Prefer one existing facility that can decrypt the exact archive under exclusive control, keep keys and plaintext confined, and make the decryption outcome inseparable from independent recording. Require bounded independent acknowledgment even if the operator disappears. If the equipment offers only key release to a local reader, reject that design. [Return to Sofia](#handoff-to-sofia) with both reviews withheld.

## Table of Contents

- [Problem and constraints](#problem-and-constraints) — decisions 1–32
- [Options considered](#options-considered) — what each can prove
- [Proposed solution](#proposed-solution) — the required guarantee
- [Integration and data flows](#integration-and-data-flows) — receipts and interruption
- [Operational and security posture](#operational-and-security-posture) — every path
- [Rollout and risks](#rollout-and-risks) and [cost and effort](#cost-and-effort)
- [Next decision](#open-questions) and [handoff to Sofia](#handoff-to-sofia)

## Problem and constraints

Consider two histories. Both have fresh authorization, a granted key release and no service sign-in. In one, the device fails before decryption. In the other, it decrypts the secret and fails before sending its next message. **Every independent observation described so far is identical.** Counting grants as openings invents the first opening. Waiting for sign-in misses the second. Even perfect forwarding cannot distinguish them.

Carry forward [all 32 recovery answers](../tickets/story-prepare-the-administrator-key-and-witness-decisions-offline.md#sole-operator-review) unchanged. These are planning inputs. The separate [dormant exception history](../staging-sequence.md#owner-review-record) supplies no authority here.

| Answers | What continues to bind the design |
| --- | --- |
| 1–7 | One human, no external custodian or takeover. Require fresh phishing-resistant confirmation for each privileged recovery action. An indefinite wait for the operator is tolerable only with proven safe interruption and independent safeguards. Absence, role overlap and deputy obligations remain unresolved. Conditional D3 B concerns witnessing alone. |
| 8–15 | Retain the separate recovery device, encrypted offline archive and separately held native access as candidates. Removal of the ordinary copy was reported. Evidence still lacks a matching seal checksum, current secret version, holder, dedicated protection, separation and prior-copy disposition. |
| 16–18 | Reported native access, direct service reachability and limited rights remain unproven. Preserve separate transport, permission, audit, repair and service withdrawal obligations on both replicas. |
| 19–23 | Automatic recovery alerts remain unconfigured. Require independent recording and timely independent acknowledgment. Block indefinitely if either cannot be assured. Receipt method, deadline and deputy notification remain open. |
| 24–32 | Offline storage depends on the external key service. Retain reported fresh per-opening authorization, independence from shared Keycloak, mandatory phishing-resistant MFA without fallback, protected history and forwarding capability as claims requiring evidence. Forwarding covers granted and refused releases only. |

Preserve [standing AD-6 administration and authentication](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#ad-6--environment-specific-identity-realms-adopted-amended) and [Epic 4 owner, evidence and isolation constraints](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#constraints). No automation may hold master or cross-realm administration. Custody authentication creates no human preparation session.

## Options considered

| Approach | Benefit | Feasibility |
| --- | --- | --- |
| Keep sealed and retain release history | No change or new exposure. Preserves evidence of grants and refusals. | Safe current disposition. No usable recovery path established. |
| Add a local wrapper, manual notice or pre-opening receipt to the existing reader | Low change. Can identify intent, refusal or a reported success. | A notice before decryption can be false. A notice after it can be lost. An optional wrapper cannot govern another reader. Reject. |
| Delay credential use pending a remote receipt after local decryption | Can stop a cooperative client from signing in. | Device loss between decryption and submission still hides opening. A returned key or secret can escape the gate. Reject as the opening guarantee. |
| Require one protected decryptor on existing equipment or at the existing service | The component performing decryption can distinguish actual success, failure and cancellation. The device need never receive reusable material. | **Preferred conditional design.** Requires exclusive control, independent durable capture at decryption and guaranteed acknowledgment under interruption. None is established. |

## Proposed solution

Prefer the existing service **only if** it can perform the archive operation itself within the approved custody boundary. Keep encrypted storage offline. The separate device would request a single operation. No transfer of custody material is authorized. A protected device facility could qualify only with the same guarantees surviving whole-device loss. A local process or a non-exportable key that merely unwraps a file key is insufficient.

The simplest case would be an existing service whose protected decryption operation already produces a durable receipt under independent audit control. That could eliminate a separate device callback. It counts as acknowledgment only if an independently controlled recipient actually accepts the event under the agreed rule. The required private alert still needs its own delivery evidence. A service signing its own activity log cannot acknowledge itself.

```mermaid
flowchart LR
    H["Sole operator on separate device"] -->|Fresh confirmation| O["Exclusive protected decryptor"]
    C["Approved offline ciphertext"] --> O
    O ---|Inseparable decryption and capture| A["Independent audit custody"]
    A -->|Minimal alert| D["Approved private destination"]
    D -->|Delivery evidence| R["Independent receipt authority"]
    R -->|Bound acknowledgment| A
    A -->|Verified timely receipt| G["Use remains separately gated"]
    H -->|Fresh action confirmation| G
```

The diagram shows required responsibilities. No such integration is evidenced. Audit and the receipt authority must have independent control and survive loss of the operator and device. Neither receives the credential or administrative authority.

1. **Before opening**, Recovery must establish the exact seal, credential generation, exhaustive paths, current authority, fresh confirmation, custody isolation and valid coverage. Audit must establish independent capture and bounded delivery under the allowed failures. Unknown coverage, time, independence or availability means refuse before decryption. A healthy endpoint check or acknowledgment of intent cannot establish future delivery.
2. **At actual opening**, count successful decryption of the protected contents even inside the boundary, before display, export or sign-in. Prevent earlier plaintext exposure, including streamed fragments. If any protected plaintext is recovered early, that event already needs coverage. Retain authenticated success for the exact archive separately from partial exposure or failed integrity. Never classify uncertain exposure as sealed.
3. **Require a failure guarantee at the decryptor.** Every actual decryption must leave a durable, independently recoverable outcome even if execution stops at that instant. An aborted operation with no decryption must never produce a success record. Demand evidence that the underlying facility enforces both properties. A transaction around a later log write, loss of a success reply, or withholding output until logging completes cannot undo an earlier decryption.
4. **Before any use**, independently verify the matching timely receipt. Keep the secret confined and unusable without a separate, freshly confirmed, authorized action. No reusable authorization, unattended session or automatic service call follows from a receipt. Failure to enforce this separation blocks opening.

## Integration and data flows

```mermaid
sequenceDiagram
    participant H as Operator and device
    participant O as Protected decryptor
    participant A as Independent audit
    participant D as Private destination
    participant R as Independent acknowledger
    H->>O: Fresh authorization for one exact opening
    alt Refused or cancelled before decryption
        O->>A: Record refusal or cancellation only
    else Proven opening guarantees in force
        Note over O,A: Decryption and independent durable outcome must survive together
        Note over H,A: Device may disappear here without any sign-in
        A->>D: Deliver the opening alert independently
        D->>R: Provide authenticated delivery evidence
        R->>A: Retain independent acknowledgment with trusted time
        Note over O,A: Missing operator or invalid receipt keeps use closed
    end
```

**Receipt evidence.** Audit must privately join one unique opening attempt to the exact ciphertext digest, credential version, path, authorized actor, policy, source outcome and trusted event time. Bind the destination, delivery result and time, independent acknowledging principal, authenticated acknowledgment and time to that same event. Keep grant, refusal, actual opening, successful use (`CLIENT_LOGIN`), failed use (`CLIENT_LOGIN_ERROR`) and administrative action (`ADMIN_EVENT`) distinct. Require separate source-to-receipt pairs for all four required alert classes. A later event cannot fill an earlier gap.

**Timing.** Administrator, Recovery and Audit still owe the permitted acknowledger, finite maximum delay and covered failures. Measure from actual opening to independently retained acknowledgment, including delivery and clock uncertainty. The latest possible acknowledgment minus the earliest possible opening must fit the approved bound. No reset on retry or reconnection. Neither the [plan’s polling interval](../plan-s434-administrator-mfa-execution-and-recovery.md#43-pragmatic-custody-lightweight-alerting-and-mandatory-rehearsal-sequence) nor the [fixture’s 60-second local check](../tickets/story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#recovery-supplement) sets that bound.

**Limit of the guarantee.** Independent delivery and acknowledgment must finish without the device, a later login, operator intervention or restart. If the only acknowledgment route can be unavailable longer than the bound after decryption, no later retry can guarantee timeliness. A separate remote write can also fail between decryption and capture. Require proof of an inseparable independent record and a bounded receipt path across those failures before admitting any opening. With unbounded interruption of the necessary independent services, staying sealed is the only safe outcome.

| Interruption or conflict | Required outcome |
| --- | --- |
| Release granted, device lost before opening | Preserve grant. No opening success without authoritative decryption evidence. Invalidate unused authority. If outcome is uncertain, treat as possible exposure. |
| Decryption succeeds, device fails before sign-in | Independent record survives and alert receives timely acknowledgment. No service event is needed. No credential use, session resumption or automatic restart. |
| Partial decryption, integrity failure, ambiguous completion or lost reply | Preserve failure or uncertainty and alert on possible exposure. Refuse use. Reconcile from independent originals under separate authority. Never retry decryption to discover the outcome. |
| Record missing, delivery unproven, receipt late, mismatched, replayed or self-issued | Block further action and retain the incident. A late acknowledgment cannot cure the violation. Duplicate evidence for one event confers no new use. |
| Receipt valid, human absent or coverage lost | No continuation. Require proof that outstanding access and delayed effects cannot execute unattended. Retain the sealed state where intact. Never infer reseal from disconnect. |

## Operational and security posture

**Every usable path must pass the same control or be demonstrably unusable.** These are classes of paths to cover. The records do not establish which exist. Recovery owns the inventory. Identity verifies effective rights and Audit verifies independent evidence. One unknown path blocks the whole design.

| Path to account for | Required disposition |
| --- | --- |
| Current archive on the separate device, removable media or another host | Bind exact encrypted bytes and credential version to the exclusive decryptor. No direct local opening with a returned passphrase or key. |
| Ordinary copy reported removed, duplicates, older seals, backups, snapshots, restored or relocated copies | Establish each copy’s disposition and all still-usable generations. A matching checksum identifies bytes only. Rotation of a service secret alone does not prevent an older archive opening. |
| Alternate readers, direct service interfaces, other recipients, passphrases, escrow, emergency and offline recovery | Require the identical mandatory control on every route or proven denial. Reconcile the [planned age seal and dedicated passphrase](../plan-s434-administrator-mfa-execution-and-recovery.md#43-pragmatic-custody-lightweight-alerting-and-mandatory-rehearsal-sequence) with the reported external dependency. Neither proves which routes remain usable. |
| Prior grants, cached or exported keys, rewrapped copies, temporary plaintext, dumps, suspended sessions, concurrent or repeated requests | Exclude reusable material and prevent replay across devices, recovery and restart. A retained plaintext credential bypasses opening entirely and independently blocks custody clearance. |
| Owner, support, delegated, reset, restore, policy change and failover powers | Establish who can change the reader, add a recipient, restore old authority, redirect alerts or alter receipts. Require enforced exclusion of bypass and independent history through changes. Separate accounts controlled by the same unrestricted operator cannot prove independence. |
| Separately held native Kubernetes access and direct recovery service access | Account for any route to the same material or equivalent privilege. Apply the opening rule to any additional seal. Prove independent controls on separate access. Neither path proves this archive opened. |

**No circular dependency.** Opening, delivery and receipt verification must still work with the ordinary workstation, password, both ordinary factors, vaults, devices and sessions unavailable together. Include custody MFA, reset and recovery of the key service itself. Exclude reliance on shared Keycloak, ordinary browser or cluster configuration, LAN DNS, private proxy, public OIDC or Rancher. A separately held native path still needs verified cluster trust and backend TLS on each intended replica.

**Notification boundary.** The [existing watcher](../../../../../eng/admin-exposure/keycloak-mfa.md#watch-a-private-export) accepts an explicit unseal notice and has no network client. The 42 rehearsal notices ended locally. Preserve the [private notification repository, issues-only scope, Administrator assignment and deputy mention](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#L264). Require evidence of [Story 4.4 restricted writers](../tickets/story-apply-publication-and-operations-repository-controls-plan.md#v6-story-contract) and compatible delivery authority. Do not add a writer or substitute a channel. Keep only minimal status and opaque references in alerts. Keep all sensitive evidence outside Git.

Issue creation alone proves neither independent acknowledgment nor a human response. Protect evidence, time, routing, retention and receipt authority from suppression, alteration, deletion, rollback and self-acknowledgment by the operator or sender. A machine receipt could evidence technical acknowledgment only under an agreed rule. It cannot provide [deputy coverage](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#L51). If a distinct human must respond within the bound, the sole-operator model cannot guarantee that response during absence.

## Rollout and risks

**No rollout.** Reject a transition that leaves the previous reader, any usable copy or a fallback outside the control. Failure returns to HOLD with evidence preserved. No change, rollback, access, contact, purchase, exercise, signature, exception or risk acceptance is authorized.

The change owner, Recovery and Identity still owe safe interruption from opening through withdrawal, rotation, reseal and cleanup. Treat uncertain dispatch as a possible write on either replica. Require both staging and production fences through the last effect, including pending work. Loss of coverage, authority or either fence prohibits every further write, including rollback. No blind retry or automatic recovery. Eligible repairs must finish **strictly under 300 seconds** from failure detection through final confirmation on both replicas, including human confirmations and clock uncertainty. Absence never pauses that clock. This is separate from the alert deadline.

## Cost and effort

Reuse would minimize changes only if the existing facilities already enforce these guarantees. The main work would be proving exclusive custody across generations, independent failure handling and bounded delivery. The availability cost is indefinite refusal when proof is missing. No estimate, funding decision or provider selection follows.

## Open questions

**Proposed decision 34 · Administrator on Recovery’s evidence, with Identity and Audit.** Can the existing arrangement restrict every opening to a protected decryptor that records actual decryption independently even on immediate device loss, with no usable key released to an alternate reader?

Recovery’s first evidence item is the documented result of an authorized release in the existing design. Does it yield a locally usable decryption capability, or can it authorize only the protected operation on the exact archive? A grant log alone leaves this unknown. Use existing authorized records only. Keep the underlying references private.

- **Supported by existing records** — identify the enforcing facility by protected reference, scope, validity and stop conditions for every path. Then assess bounded independent acknowledgment and absence coverage. This answer alone clears no gate.
- **Unsupported or unknown** — record the first uncovered path or missing guarantee and retain HOLD indefinitely. Any broader replacement assessment needs a separate Administrator decision. Do not repeat decision 33 or request a trial.

## Handoff to Sofia

1. Reconcile the [story](../tickets/story-prepare-the-administrator-key-and-witness-decisions-offline.md#private-evidence-review), [blocked result](../tickets/story-prepare-the-administrator-key-and-witness-decisions-offline-result.md), [epic notes](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#notes) and [staging sequence](../staging-sequence.md#next-story). Replace the pending scope question with **33A selected · independent recording of actual decryption unproven · Recovery owns first gap**. Preserve decisions 1–32. Decision 34 above is proposed and unanswered.
2. Keep **4.42 blocked**. Only after independent recovery clears may Identity establish bounded human preparation before enrollment and actual pre-switch user verification. Preserve password then mandatory WebAuthn with presence and verification on the exact private HTTPS host, no fallback, and Direct Grant closed at realm and all human clients on both replicas throughout. Factor availability, witness safeguards, role overlaps, the provisional operation list, owner evidence map, specialist review and second-reader scope check remain due.
3. Withhold **both** [parallel reviews](../staging-sequence.md#from-rehearsal-to-inventory-acceptance). [4.43 · P6](../tickets/story-qualify-independent-recovery-custody-and-alert-delivery.md) still needs independent custody and receipts, native transport with verified backend TLS, phase-specific minimum rights, safe repairs, service READ audit, effective withdrawal, rotation and reseal. [4.44 · P3/P7](../tickets/story-verify-the-keycloak-baseline-and-live-audit-method.md) still needs the current joint baseline, compliant entry, human READ decision, immutable audit and export evidence, denial callers and completed application sign-ins. Neither substitutes for the other.
4. Preserve [all operational holds](../staging-sequence.md#administrator-mfa-holds), the accepted 4.41 scope and historical failures. No fixture READ rule transfers. Keep the two-method proposal dormant, 4.47 blocked and §11 untouched and unsigned. No progression to 4.45 or 4.46, GO, window, inventory refresh or downstream release.
