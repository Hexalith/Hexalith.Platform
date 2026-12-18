---
title: "Story 4.14 · Rejection of the four-service AWS and Google Cloud archive"
template: decision-record
version: 1.4.0
category: decisions
story: "4.14"
status: final
created: "2026-12-18"
updated: "2026-12-18"
adopted: "2026-12-18"
adopted_by: Administrator
administratorDecision:
  DEC-01: B
  DEC-02: D
  outcome: negative-feasibility
  archiveImplementation: deferred
  providerSwitch: deferred
operationalStatus: HOLD
verifierSignOff: null
liveTestsRun: 0
authorizationGranted: false
offlinePrototypeAuthorized: false
provisioningAuthorized: false
liveQualificationAuthorized: false
storageChangesAuthorized: false
signerEnrollmentAuthorized: false
credentialIssuanceAuthorized: false
liveAcceptance: false
stage1Released: false
namespaceCreationAuthorized: false
timesheetsDeploymentAuthorized: false
applicationDeploymentAuthority: withheld
sources:
  - staging-sequence.md
  - ../../architecture-platform-2026-09-27/decision-record-story-6-2-monitor-and-admission-check-bounds.md
  - administrator-review-s414-authority-substantiation.md
  - tickets/story-build-staging-namespaces-storage-and-pod-and-network-isolation-plan.md
  - solution-design-s414-independent-archive-authority/solution-design-s414-independent-archive-authority.md
  - solution-design-s414-independent-archive-authority/timing-and-effort-model.draft.md
  - tech-evaluation-s414-replacement-archive.md
  - design-s414-independent-archive-authority.md
  - verifier-review-s414-independent-archive-authority.md
  - ../../walkthrough-s414-stage1-successor/custody/registry/README.md
  - ../../walkthrough-s414-stage1-successor/custody/provisioning/verification.draft.json
  - ../../../../eng/staging-foundation/STAGE-1-RECEIPT-TRUST.md
  - ../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md
---

# Story 4.14 · Rejection of the four-service AWS and Google Cloud archive

## Status

**Administrator decision adopted on 2026-12-18 · Profile rejected · Stage 1 on HOLD.** The Administrator is the sole operator and contributor. This record conveys no operational signature, verifier sign-off or execution authority.

## Decision

The Administrator rejects the [four-service AWS and Google Cloud profile](solution-design-s414-independent-archive-authority/solution-design-s414-independent-archive-authority.md#open-administrator-decision-gates) under the unchanged acceptance requirements.

- **DEC-01 B — External controls.** The design cannot demonstrate that every privileged path obeys the fence. The Administrator accepts no exception for provider or owner actions.
- **DEC-02 D — Sole-operator independence.** The design cannot exclude a recovery path that could change evidence and suppress its history. The Administrator retains the full threat model.

**Replanning decision adopted on 2026-12-18.** The Administrator stopped archive implementation, prototyping and provider-switch work. The next offline priority is the existing [Story 6.2 monitor and admission draft](../../architecture-platform-2026-09-27/decision-record-story-6-2-monitor-and-admission-check-bounds.md). Its proposed bounds remain unapproved.

## Context

The archive engine, protected run registry, client recorder and audit custodian can order cooperating operations. The [offline review](administrator-review-s414-authority-substantiation.md#eight-area-assessment) found no proof that an owner must use those services. In the [registry experiment](../../walkthrough-s414-stage1-successor/custody/registry/README.md), a hidden owner change followed by reversal left exactly the same rows as a quiet run. A signature over either journal would leave that ambiguity intact.

## Decision drivers

For each path, prove that the system blocks the effect or independently records and fences it. Include whoever can lift a denial. One person can operate separate technical principals. Distinct accounts, keys or machines alone cannot establish that their reset, restore and emergency paths remain independent.

## Options considered

**No simpler design on file meets the unchanged requirements.** The practical question for one operator is what happens when the same person has to recover a failed system.

Consider a run where the registry commits a decision and the audit store goes offline before acknowledging it. Can recovery restore an older, apparently clean history? Can an administrator change policy while the acknowledgement is outstanding? The [fence contract](administrator-review-s414-authority-substantiation.md#cross-authority-fence-contract) requires the system to block the change or invalidate the run first. A lost disposition acknowledgement leaves the run on HOLD.

### Four services across AWS and Google Cloud — rejected

**How it works.** The registry records intent before each request. The archive engine writes to S3, while a separate recorder captures the client’s view. The verifier matches all three records and checks the exact stored version. A Google Cloud custodian retains the audit proof and acknowledges the decision.

**Pros.** Independent reads can expose a false success report from the engine. A separate audit copy can survive loss of the archive database.

**Cons.** The operator would maintain four services, three database pairs and two cloud organizations. The [draft estimate](solution-design-s414-independent-archive-authority/timing-and-effort-model.draft.md) puts offline work alone at 49–80 person-days. Even a successful prototype could only demonstrate cooperation among the modeled services. It could not prove that provider, key or account recovery actions obey their locks.

### Managed storage and native audit — least custom software

**How it works.** Intake creates each object once with retention enforced at write time. Independent readers check its version, bytes and retention. A separate custody destination receives the provider’s request and administration logs. The verifier must establish that every event through each cutoff arrived, including proof when nothing happened.

**Pros.** The provider operates storage and log collection. The operator can reuse the receipt checks and avoid maintaining a custom object engine.

**Cons.** An empty destination can mean either a quiet interval or delayed delivery. Waiting longer consumes the same deadline. Separate accounts still need proof that one recovery path cannot control both.

The [replacement evaluation](tech-evaluation-s414-replacement-archive.md#evaluation-matrix) found these limits in the designs reviewed.

| Candidate | Useful capability | Why it stayed on HOLD |
| --- | --- | --- |
| Scaleway with Cockpit | Request identifiers and object retention | The proposed Audit Trail path excluded Object Storage. The review found no complete replacement history. |
| S3 with CloudTrail | Conditional writes and per-version retention | The review found no bounded proof that all events arrived through each cutoff. |
| Azure Blob with Azure Monitor | Version protection and an ordered record of successful blob changes | Reads and refusals required other sources. The combined evidence lacked a timely completeness guarantee. |
| Google Cloud Storage with Cloud Audit Logs | Generation-specific reads and locked retention | The review left lifecycle coverage, delivery completeness and independent recovery unresolved. |

### One local database — useful for the existing offline checks

**How it works.** The registry records intent first. One database then commits the object version, journal entry and run state together. A final transaction checks the policy generation and records one decision. On retry the caller looks up the original result.

**Pros.** A crash during a local write has one recovery procedure. The existing [registry rehearsal](../../walkthrough-s414-stage1-successor/custody/registry/README.md) already exercises ordering and replay refusal.

**Cons.** Restoring yesterday’s snapshot could erase both today’s change and the record that would reveal it. A database lock cannot stop a host restore. Keeping independent audit history and recovery elsewhere brings back the coordination this option aimed to remove.

### Constrained appliance with off-host custody — worth revisiting only with new evidence

**How it works.** An appliance would expose only conditional creation and exact-version reads of data and retention. It would record each operation and permitted control change as it takes effect. An off-host custodian would retain full proof under separate keys and recovery controls. The protected registry, independent client capture and verifier would remain separate duties. All participating authorities would hold their fences through verified acknowledgement and the final registry check.

**Pros.** A fixed set of operations could remove administrative paths and reduce the number of systems to patch. Independent custody could preserve the last accepted state through appliance replacement.

**Cons.** The operator still needs a way to replace a failed device. Factory reset, firmware maintenance, clock changes and key recovery all need enforceable controls. If the same reset can replace the device and erase the custodian’s history, separation fails.

**Would a self-hosted object store suffice?** The [MinIO design reviewed](tech-evaluation-s414-replacement-archive.md#evaluation-matrix) paired version locks with a remote audit receiver. That would reuse existing storage software. The review found that a full queue could lose events and that host restores remained outside the audit guarantee.

### Signed hashes in a separate log — supplementary evidence only

**How it works.** The registry publishes a signed digest of each closed evidence set to a separately retained log. After recovery, the verifier compares the restored evidence with the earlier digest.

**Pros.** A surviving digest gives the verifier a compact way to detect later substitution or rollback.

**Cons.** If the source omitted a policy change and its reversal, both histories yield the same digest. The log cannot restore missing bytes, prove complete delivery or block a change during acknowledgement. Both full retention domains remain necessary.

### Defer the decision or hold implementation

Deferring would have kept the proposal open without immediate spending. It would also have left the same two blockers for the next review. The Administrator has resolved that choice. **Holding implementation** preserves the reusable evidence and avoids maintenance costs. The cost is that Stage 1 and dependent staging work remain blocked.

## Consequences

**HOLD and replan.** Keep [Story 4.14](tickets/story-build-staging-namespaces-storage-and-pod-and-network-isolation-plan.md#v6-story-contract) in progress with its built plan, acceptance criteria and dependency order unchanged. Retain the [four pinned inputs](verifier-review-s414-independent-archive-authority.md#pinned-offline-artifacts) and the [evidence contract](design-s414-independent-archive-authority.md#evidence-contract). The advisory v2 drafts remain historical proposals.

Keep the prototype, provisioning, storage changes, signer enrollment, credential issuance, live qualification, cluster changes, Stage 1, namespaces, Timesheets and downstream deployment on HOLD. Signing, apply identity, timing and provider or cost decisions (DEC-03 through DEC-06) remain open. No clock change applies.

## Confirmation

### Conditions for reopening offline review

**HOLD remains in force.** The [reference workload](administrator-review-s414-authority-substantiation.md#measuring-the-decision-clock) contains 47 files and requires 141 logical operations before audit and control work. The proposed 750 seconds of work and 150 seconds of reserve remain unmeasured. Faster storage alone cannot resolve either decision.

Reopen offline review only when new evidence addresses both questions below. Consider the constrained appliance with independent off-host custody first if it meets those conditions. No appliance, purchase or provider has been approved.

1. **Can any authority act outside the fence?** The [effect map](administrator-review-s414-authority-substantiation.md#effective-policy-evidence-by-effect-path) must show where each path is blocked or independently recorded and fenced, including whoever can lift a denial.
2. **What survives a complete restore?** Identify who can reset each side and where the original proofs, run history and refusals survive beyond that authority’s control.

An unknown answer keeps HOLD. If both answers have evidence, reassess the [full proof sequence and access checks](staging-sequence.md#evidence-for-the-administrators-decision) against the original deadline. Any weaker requirement needs a separate Administrator decision. Qualification and [Stage 1 approval](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#prerequisites-for-a-new-packet) remain separate.

## Links

| Reusable contract | Requirement for any successor |
| --- | --- |
| [Stage 1 v1 receipts](../../../../eng/staging-foundation/STAGE-1-RECEIPT-TRUST.md) | Preserve the three signer roles, original audit and inventory hashes and four external `sealedVersions`. Bind additional proof outside those objects. |
| [Access checks](../../walkthrough-s414-stage1-successor/custody/provisioning/verification.draft.json) | All 17 actor-operation pairs remain outstanding in order. Retain the additional conflict, fence failure, emergency and bootstrap checks. |
| [Independent retention](design-s414-independent-archive-authority.md#evidence-contract) | Both archive and audit custody require encrypted COMPLIANCE protection for at least 2,592,000 seconds (30 days) from each actual write. Require independent exact-version readback and separate keys and recovery. |
| [Overlapping fences](administrator-review-s414-authority-substantiation.md#cross-authority-fence-contract) | Hold all fences through the single commit, durable independent acknowledgement, verified readbacks and final registry check. Expiry ends eligibility. Only an authenticated terminal result permits release. |
| [Decision clock](administrator-review-s414-authority-substantiation.md#measuring-the-decision-clock) | Require `finish.upper < min(start.lower + 900 s, all expiry.lower)` from first target observation, including human review and clock uncertainty. No resets. |
