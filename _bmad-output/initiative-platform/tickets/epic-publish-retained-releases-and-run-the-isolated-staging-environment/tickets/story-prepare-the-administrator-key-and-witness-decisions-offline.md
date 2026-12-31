---
id: 42
type: story
title: "Prepare the Administrator key and witness decisions offline"
parent: epic-publish-retained-releases-and-run-the-isolated-staging-environment
covers: [R3, R15, R34]
invariants: [C1, C2, C3]
context:
  - _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/solution-design-s442-archive-opening/solution-design-s442-archive-opening.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/plan-s434-administrator-mfa-execution-and-recovery.md
  - docs/decisions/decision-record-s434-administrator-mfa-record-d.md
  - _bmad-output/initiative-platform/decision-record-s434-administrator-mfa-record-d-result.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-inventory-the-existing-keycloak-server-for-staging.md
  - _bmad-output/backlog/story-restrict-keycloak-https-administration-to-the-main-lan.md
after: [41]
refined: false
hitl: true
risk: high
operational_status: HOLD
live_authority_granted: false
---

# Prepare the Administrator key and witness decisions offline

## Description

The offline assessment found no proven way to record and acknowledge every archive opening independently. The custodian must establish independent recovery before Identity verifies preparation access and the Administrator settles key and witness choices for the 4.43 and 4.44 reviews.

**Offline only · HOLD.** The 27 December 2026 instruction restores the [standing AD-6 scope](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#ad-6--environment-specific-identity-realms-adopted-amended) for planning. No factor option, witness waiver or execution approval follows. The [two-method exercise](story-qualify-both-administrator-mfa-methods-offline.md) is dormant.

## Decision for the Administrator and Identity owner

### Private evidence review

**Independent recovery blocked · Keep the archive sealed.** The Administrator completed the offline discussion on 27 December 2026. Preserve [recovery decisions 1–32](#sole-operator-review). The [architecture assessment](../solution-design-s442-archive-opening/solution-design-s442-archive-opening.md#open-questions) proposed decision 34. **41A answered it.** No further choice is pending on that finding.

| Recovery discussion | Settled outcome for planning |
| --- | --- |
| 33A, 34–35, 36B and 37A · Opening | Existing equipment and services took priority. The reported key release path allows use outside the proposed reader. Fresh authorization on every subsequent opening remains unverified. The offline assessment and comparison found no proven way to enforce exclusive opening. |
| 38A, 39B and 40A · Acknowledgment | An independently verified automated receipt is eligible for technical acknowledgment only. No independent acknowledger is established. Any external verifier considered offline must be independent, preserve confidentiality and receive only opaque event references and timestamps. Preserve the approved private route and separate human response and deputy duties. |
| 41A · Administrator finding | **Exclusive control not demonstrated.** A cancelled opening and actual decryption followed by immediate device loss before sign-in can leave identical release records. |
| 42A and 43A · Managed decryption | Eligible for offline comparison only under exclusive human control. Neither provider staff nor automation may independently access the credential or exercise administrative authority. The comparison of five commercial and open-source approaches established no qualifying solution. No provider selected. |
| 44A and 45A · Custom solution | Feasibility review complete. An interruption can separate decryption from a later audit write. A subsequent outage can defeat a finite acknowledgment deadline even after an availability check. The Administrator accepted the finding and parked the design. |

### Reopening evidence

**First owner · Recovery custodian, with Identity and Audit.** Keep feasibility parked unless new evidence addresses **both** failures. No repeat assessment, replacement search, implementation, prototype, purchase, policy change or exercise is authorized.

> Using only newly available, already authorized records, show that every usable path leaves an independent, durable record of actual decryption even if the device fails at that instant. Show that the same event receives timely independent acknowledgment despite a delivery outage, without sign-in or operator intervention. Return only sanitized findings and opaque references with scope, validity and stop conditions. If either guarantee is missing, record the first gap and retain HOLD. Keep the archive sealed.

| Owner | Evidence required to revisit feasibility |
| --- | --- |
| Recovery and Identity | Identify the protected component that alone can decrypt the exact archive without releasing a reusable key or plaintext to another reader. Account for [every copy and opening path](../solution-design-s442-archive-opening/solution-design-s442-archive-opening.md#operational-and-security-posture), including recovery, restore and privileged overrides. Show enforced coverage or denial for each. |
| Audit and Recovery | Show that actual decryption and an independent durable record survive together, even on immediate device loss. Prove [delivery and independent acknowledgment](../solution-design-s442-archive-opening/solution-design-s442-archive-opening.md#integration-and-data-flows) without sign-in, restart or operator intervention. Bind each receipt to the exact event and approved deadline, including clock uncertainty. |
| Administrator | Reassess exclusive control only on new evidence. Eligibility of automated technical receipts is settled. The specific receipt rule and deadline still require agreement with Recovery and Audit. Missing or conflicting evidence keeps recovery on HOLD. |

**Evidence order.** Use protected references with scope, validity and stop condition. Keep all identifying details outside Git. Neither path is established. Defer the second until the first clears.

| Order | Minimum owner answer | Stop if missing |
| --- | --- | --- |
| 1 · Independent recovery | Custodian and Administrator identify who can recover if the usual operator, workstation, vault, keys and sessions are unavailable. Identify sealed offline custody, a separately controlled native management path with verified TLS, limited service rights, independent audit and acknowledged alerts. | The [4.41 supplement](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#recovery-supplement) used synthetic rights, loopback and local notices. Identify the missing capability before considering preparation. Full evidence belongs to [4.43](story-qualify-independent-recovery-custody-and-alert-delivery.md). |
| 2 · Compliant preparation | Identity identifies how the named human could obtain a bounded, already phishing-resistant session **before** enrolling a new key. Bind subject, approved private HTTPS origin, existing factor and policy, permitted actions, audit, expiry and termination. Explain how actual UV can be demonstrated before switching. | The [signed observation](../staging-sequence.md#signed-administrator-reply) found password and TOTP only and zero WebAuthn credentials. Neither an open browser, retained exceptional session, service impersonation nor the key awaiting enrollment supplies entry. If no path exists, return to Identity and Winston for a separately authorized compliant entry solution. Stop before enrollment. |

### Sole-operator review

**27 December 2026 · Planning only.** These answers belong to the recovery discussion, separate from the [dormant TOTP proposal](../staging-sequence.md#owner-review-record). The private planning note, custody addendum and architecture reviews are unsigned. Owner reports guide the evidence search. They supply no qualification.

| Discussion | Settled for planning | Evidence or decision still required |
| --- | --- | --- |
| 1–7 · Coverage and interruption | Retain one human operator without an external custodian. Nobody can take over during absence. An indefinite wait for human recovery is tolerable only if safe interruption and independent safeguards are proven. Require fresh phishing-resistant confirmation for each privileged recovery action. | The one-attempt absence exception remains a draft. The Administrator must resolve role overlap, deputy duties and residual risk separately. D3 B covers witnessing only. The change owner, Identity and Recovery must show safe interruption from opening through reseal, including unattended authority, lost replies and pending effects on both replicas. |
| 8–15 · Custody | Reuse the reported separate recovery device, encrypted offline archive and separately held native access as candidates. Removal of the ordinary copy was reported. | Recovery must bind the current credential version, exact encrypted archive checksum, holder, independent protection, separation and prior copy disposition to valid evidence. No matching checksum was found in the records reviewed. |
| 16–18 · Access | Prior native cluster and direct service access and limited permissions were reported without retained proof. | Recovery and Identity must substantiate independent transport, cluster trust and backend TLS on both replicas, minimum effective rights by phase, service READ audit, safe repairs, withdrawal, rotation and reseal. |
| 19–23 · Alerts | Automatic recovery alerts are unconfigured. A requested notice or local outbox entry cannot establish opening or delivery. Keep recovery blocked indefinitely if independent recording or timely independent acknowledgment cannot be assured. | Audit and Recovery need protected receipts for opening, successful use, refused use and administrative action. Verify the private destination and restricted writers under 4.4. Owners must agree the acknowledgment method and deadline and resolve deputy notification. A machine receipt supplies no human response. |
| 24–32 · Unlocking | Offline storage still requires an external key service to open. Fresh authorization per opening, independence from shared Keycloak, mandatory phishing-resistant MFA without fallback, protected history and automatic forwarding capability were reported. Forwarding covers granted and refused release requests only. | Audit and Identity must verify independence, enforcement and protection against suppression, alteration or self-acknowledgment. Actual decryption remains unobserved by that feed. Custody authentication supplies no human preparation session. |

**Stop conditions.** Leave the archive sealed unless independent recording and timely acknowledgment are assured. A missing or late receipt stops further action. Treat uncertain dispatch as a possible write. Require both fences through the final effect. Loss of coverage, authority or either fence prohibits further writes including rollback. No unattended continuation or automatic restart. Eligible repairs must still finish in strictly under 300 seconds including human confirmations and clock uncertainty. Absence never pauses that limit.

### Minimum remaining choices

| Decision | Owner evidence for a later review |
| --- | --- |
| D1 A · Physical keys | Administrator and Identity record **two distinct approved non-exportable roaming FIDO2 keys** capable of required user verification (UV) by PIN or biometric. One daily key and one separately sealed offline backup. For each, record available, unavailable or unknown, model approval, browser compatibility, distinct custody and any gap owner and expected availability. Both are currently **unknown**. Prevent duplicate registration. A second registration of one device, a synced copy or two virtual keys cannot establish this pair. Neither key replaces independent recovery. |
| D1 B · Conditional alternative only | Only established hardware unavailability permits separate consideration of a synchronized passkey. Require explicit selection, verified private origin and UV, password separation through autofill, sync, backup and recovery, signed AAL2 residual-risk acceptance and a dated hardware follow-up. Require specialist review and targeted evidence for changed behavior including backup and recovery. No selection, purchase, date or assurance level is inferred from Dashlane availability or prior risk acceptance. |
| D2 A · Policy confirmation | Administrator and Identity confirm the rehearsed direction for the exact target. Password first, then mandatory WebAuthn with user presence and UV required for the exact private hostname as relying party ID. Preserve original flows. No OTP fallback, broker, recovery code, skip or passwordless alternative. Require Direct Grant already closed at realm and all human clients including `admin-cli` on both replicas throughout. A needed prior closure has separate scope. |
| D3 · Safeguards | No independent human witness was reported available. Preserve conditional D3 B unless a distinct trusted human can cover entry through recovery and closeout. Before P9, sole operation requires separate signed Administrator acceptance of the specific attempt, overlaps and single-human risk, deterministic capture including failures, an immutable private SHA-256 manifest with a separate anchor and arranged independent offline Codex review before acceptance. Codex cannot witness as a human, sign or accept risk. Custody and audit independence still apply. |

## Requirements

- **R3 · Entry.** IF either initial reference is missing or circular, THEN the reviewer shall withhold the handoff.
- **R34 · Opening.** IF any usable path lacks assured independent recording of actual decryption or timely independent acknowledgment, THEN the custodian shall keep the archive sealed.
- **R15 · D1.** The Administrator shall record the availability of each physical key independently.
- **R15 · D2.** Identity shall compare the proposed operational policy with the rehearsed WebAuthn flow.
- **R3 · D3.** The Administrator shall record the witness disposition separately from the policy choice.
- **R3 · Roles.** The Administrator shall identify each accountable role from plan §3.2 by protected reference.
- **R34 · Evidence.** The reviewer shall preserve the [accepted evidence boundaries](../staging-sequence.md#from-rehearsal-to-inventory-acceptance).
- **R15 · Operations.** The maintainer shall supply both reviews with a provisional list of forward, verification, cleanup and repair operations by phase.
- **R34 · Handoff.** The maintainer shall map each outstanding P1 and P3–P7 input to its owner, existing reference or gap, required authority, validity and stop condition.
- **R15 · Review.** IF any changed behavior lacks an agreed verification scope, THEN the reviewer shall return it for separate disposition on HOLD.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. C3 — shared isolation.
- Apply the [authority and evidence limits](../staging-sequence.md#administrator-mfa-holds) throughout. A board transition grants no live authority.

## Verification

| Case | Records compared | Required result |
| --- | --- | --- |
| R3 · Independence | Recovery and preparation references | Reject recovery dependent on ordinary sign-in or preparation dependent on a later enrollment. Separate service and human READ decisions. Keep actual recovery proof ahead of preparation in any future attempt. |
| R34 · Interrupted opening | Existing records for each path, with identical grants and no sign-in | Require a distinct independent opening record and timely acknowledgment only for actual decryption. Treat an uncertain outcome as possible exposure. Reject intent, release history, local notices and operator self-acknowledgment as proof. A missing or late receipt stops further action. |
| R15 · Factors | Unknown count, one key or proposed synced credential | Withhold D1 A without both keys. Unknown availability cannot trigger D1 B. Require actual pre-switch UV even without a canary. Neither registration alone nor testing after switching qualifies. |
| R3 · Coverage | Role list and conditional D3 B | Confirm operator, reviewer, custodian, rollback, containment, DBA, restore, change, Identity, audit and application owners through closeout. Check overlap, absence coverage and protection of evidence and acknowledgments from operator interference. No standing assignment or signed exception. |
| R15 · Proposed operations | Plan §§4–9 and the 4.41 permission review | For each phase identify the actor, resource, proposed change, evidence, safe target or containment stop. Include recovery service use and withdrawal, preparation, canary restoration, enforcement, test caller lifecycle, session and OTP cleanup, rotation and reseal. Flag any gap in §11. This list grants no permission. |
| R34 · Return | Proposed scope against [4.41 evidence](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#records-and-verification-cases) | Identity, recovery and audit specialists review preparation, closed grants, evidence and safe repairs. Return design gaps to Winston. A second reader checks the limits of each approval. Record the owners’ agreed scope and any separately required proof before handing it to 4.43 and [4.44](story-verify-the-keycloak-baseline-and-live-audit-method.md). Defer final P1 permissions, classification and operation digests until P3. Keep §11 untouched and unsigned. |

Verify: Distinguish release without opening from decryption followed by device loss before sign-in. Require independent recording and timely independent acknowledgment on every usable path. Remove ordinary access from recovery and future keys from preparation. Withhold both reviews on either gap, missing factor evidence or unresolved role conflicts.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Sequence — [From rehearsal to inventory acceptance](../staging-sequence.md#from-rehearsal-to-inventory-acceptance)
- Architecture — [Winston’s execution and recovery plan](../plan-s434-administrator-mfa-execution-and-recovery.md), §§2–3 and 11.
- Evidence — [Accepted offline packet](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#decision-and-owners) and [Record D scope](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#consequences)

## Notes

Review: 2026-12-31 — The [one-page recovery evidence review](../review-s442-recovery-evidence.md) found neither guarantee established. The product and architecture reviews found that advance notice cannot establish a later opening. All requirements and holds remain in force.

Decision: 2026-12-31 — Reconcile the Administrator’s [completed recovery discussion](#private-evidence-review) through 45A with the [blocked result](story-prepare-the-administrator-key-and-witness-decisions-offline-result.md). The finding closes the discussion only. Keep both reviews withheld under standing AD-6 and preserve all [operational holds](../staging-sequence.md#administrator-mfa-holds).

Decision: 2026-12-27 — The Administrator selected 33A and directed application of the [offline architecture finding](../solution-design-s442-archive-opening/solution-design-s442-archive-opening.md#handoff-to-sofia). Retain answers 1–32, the sole operator, absence requirements and standing AD-6. No exception, risk acceptance, appointment or custody change follows. Withhold both reviews pending [independent recovery](#private-evidence-review) and the remaining entry checks.

Decision: 2026-12-27 — The Administrator and Identity owner authorized this offline replan only. Preserve the [earlier decisions](../staging-sequence.md#owner-review-record) below as history. No resolution of the dormant exception is due.

### First decision on withdrawal

Winston’s final private, unsigned disposition of 27 December (SHA-256 prefix `509ebc5ce5c0c64f`, §§1–5) supersedes the request for a feasibility assessment. Even at known expiry, the records do not establish automatic refusal through the final protected release, commit or deferred effect on both replicas. A trusted indication can arrive too late. Silent compromise or lost separation can leave every observation unchanged despite a required stop at occurrence. The [loss-only timing decision](../staging-sequence.md#withdrawal-timing-for-the-proposed-exception) resolves neither problem. No timing relaxation, exception adoption or further exercise follows.

Decision: 2026-12-27 — Apply [Option B](../staging-sequence.md#withdrawal-timing-for-the-proposed-exception) only to method-loss timing. Carry all other decisions forward. The later disposition above completes the feasibility review.

Decision: 2026-12-27 — The Administrator accepted the proposed one-account exception and residual phishing risk in the planning exchange. Private decision note SHA-256 prefix `d76f693e54e6fbba`. This records the Administrator’s response only. The later confirmation below resolves the outstanding Identity decision.

Decision: 2026-12-27 — The same person confirmed both roles and accepted the same exception and residual phishing risk in both capacities. Private decision note SHA-256 prefix `afec64d70c49f895`. This resolves the policy choice only. Preserve independent review, custody and D3 requirements.

Decision: 2026-12-27 — Preserve the [owner decisions and technical review](../staging-sequence.md#owner-review-record). Withdrawal of existing privilege was the first condition for that proposal. Conditional D3 B and the proposed term grant no authority.

Unknown: The Recovery custodian lacks proof of exclusive, independently recorded decryption on every usable path. Audit and Recovery lack proof of timely independent acknowledgment through interruption. Absence coverage, safe interruption and compliant human preparation remain unresolved.

- High risk because access can be circular. Have a second reader remove the proposed new credentials from the preparation scenario and check whether entry still works on paper.
