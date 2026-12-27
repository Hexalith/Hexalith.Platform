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

The Administrator, Identity and the recovery custodian review existing records for independent recovery and compliant human preparation access first. Only then can they settle the WebAuthn and witness choices for the parallel recovery and baseline reviews.

**Offline only · HOLD.** The 27 December 2026 instruction restores the [standing AD-6 scope](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#ad-6--environment-specific-identity-realms-adopted-amended) for planning. No factor option, witness waiver or execution approval follows. The [two-method exercise](story-qualify-both-administrator-mfa-methods-offline.md) is dormant.

## Decision for the Administrator and Identity owner

### Private evidence review

**First return needed.** The custodian and Identity should identify two protected references in order, or state the first gap and its owner. Neither path is established. Use existing authorized records only. For each answer give a private reference, scope, validity and stop condition. No secrets, new observations or proof by assumption.

| Order | Minimum owner answer | Stop if missing |
| --- | --- | --- |
| 1 · Independent recovery | Custodian and Administrator identify who can recover if the usual operator, workstation, vault, keys and sessions are unavailable. Identify sealed offline custody, a separately controlled native management path with verified TLS, limited service rights, independent audit and acknowledged alerts. | The [4.41 supplement](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#recovery-supplement) used synthetic rights, loopback and local notices. Identify the missing capability before considering preparation. Full evidence belongs to [4.43](story-qualify-independent-recovery-custody-and-alert-delivery.md). |
| 2 · Compliant preparation | Identity identifies how the named human could obtain a bounded, already phishing-resistant session **before** enrolling a new key. Bind subject, approved private HTTPS origin, existing factor and policy, permitted actions, audit, expiry and termination. Explain how actual UV can be demonstrated before switching. | The [signed observation](../staging-sequence.md#signed-administrator-reply) found password and TOTP only and zero WebAuthn credentials. Neither an open browser, retained exceptional session, service impersonation nor the key awaiting enrollment supplies entry. If no path exists, return to Identity and Winston for a separately authorized compliant entry solution. Stop before enrollment. |

### Minimum remaining choices

| Decision | Owner evidence for a later review |
| --- | --- |
| D1 A · Physical keys | Administrator and Identity record **two distinct approved non-exportable roaming FIDO2 keys** capable of required user verification (UV) by PIN or biometric. One daily key and one separately sealed offline backup. For each, record available, unavailable or unknown, model approval, browser compatibility, distinct custody and any gap owner and expected availability. Both are currently **unknown**. Prevent duplicate registration. A second registration of one device, a synced copy or two virtual keys cannot establish this pair. Neither key replaces independent recovery. |
| D1 B · Conditional alternative only | Only established hardware unavailability permits separate consideration of a synchronized passkey. Require explicit selection, verified private origin and UV, password separation through autofill, sync, backup and recovery, signed AAL2 residual-risk acceptance and a dated hardware follow-up. Require specialist review and targeted evidence for changed behavior including backup and recovery. No selection, purchase, date or assurance level is inferred from Dashlane availability or prior risk acceptance. |
| D2 A · Policy confirmation | Administrator and Identity confirm the rehearsed direction for the exact target. Password first, then mandatory WebAuthn with user presence and UV required for the exact private hostname as relying party ID. Preserve original flows. No OTP fallback, broker, recovery code, skip or passwordless alternative. Require Direct Grant already closed at realm and all human clients including `admin-cli` on both replicas throughout. A needed prior closure has separate scope. |
| D3 · Safeguards | No independent human witness was reported available. Preserve conditional D3 B unless a distinct trusted human can cover entry through recovery and closeout. Before P9, sole operation requires separate signed Administrator acceptance of the specific attempt, overlaps and single-human risk, deterministic capture including failures, an immutable private SHA-256 manifest with a separate anchor and arranged independent offline Codex review before acceptance. Codex cannot witness as a human, sign or accept risk. Custody and audit independence still apply. |

## Requirements

- **R3 · Entry.** IF either initial reference is missing or circular, THEN the reviewer shall withhold the handoff.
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
| R15 · Factors | Unknown count, one key or proposed synced credential | Withhold D1 A without both keys. Unknown availability cannot trigger D1 B. Require actual pre-switch UV even without a canary. Neither registration alone nor testing after switching qualifies. |
| R3 · Coverage | Role list and conditional D3 B | Confirm operator, reviewer, custodian, rollback, containment, DBA, restore, change, Identity, audit and application owners through closeout. Check overlap, absence coverage and protection of evidence and acknowledgments from operator interference. No standing assignment or signed exception. |
| R15 · Proposed operations | Plan §§4–9 and the 4.41 permission review | For each phase identify the actor, resource, proposed change, evidence, safe target or containment stop. Include recovery service use and withdrawal, preparation, canary restoration, enforcement, test caller lifecycle, session and OTP cleanup, rotation and reseal. Flag any gap in §11. This list grants no permission. |
| R34 · Return | Proposed scope against [4.41 evidence](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#records-and-verification-cases) | Identity, recovery and audit specialists review preparation, closed grants, evidence and safe repairs. Return design gaps to Winston. A second reader checks the limits of each approval. Record the owners’ agreed scope and any separately required proof before handing it to 4.43 and [4.44](story-verify-the-keycloak-baseline-and-live-audit-method.md). Defer final P1 permissions, classification and operation digests until P3. Keep §11 untouched and unsigned. |

Verify: Remove ordinary access from the recovery scenario and future keys from preparation. Withhold the handoff on either gap, missing factor evidence or unresolved role conflicts.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Sequence — [From rehearsal to inventory acceptance](../staging-sequence.md#from-rehearsal-to-inventory-acceptance)
- Architecture — [Winston’s execution and recovery plan](../plan-s434-administrator-mfa-execution-and-recovery.md), §§2–3 and 11.
- Evidence — [Accepted offline packet](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#decision-and-owners) and [Record D scope](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#consequences)

## Notes

Decision: 2026-12-27 — The Administrator and Identity owner authorized this offline replan only. Preserve the [earlier decisions](../staging-sequence.md#owner-review-record) below as history. No resolution of the dormant exception is due.

### First decision on withdrawal

Winston’s final private, unsigned disposition of 27 December (SHA-256 prefix `509ebc5ce5c0c64f`, §§1–5) supersedes the request for a feasibility assessment. Even at known expiry, the records do not establish automatic refusal through the final protected release, commit or deferred effect on both replicas. A trusted indication can arrive too late. Silent compromise or lost separation can leave every observation unchanged despite a required stop at occurrence. The [loss-only timing decision](../staging-sequence.md#withdrawal-timing-for-the-proposed-exception) resolves neither problem. No timing relaxation, exception adoption or further exercise follows.

Decision: 2026-12-27 — Apply [Option B](../staging-sequence.md#withdrawal-timing-for-the-proposed-exception) only to method-loss timing. Carry all other decisions forward. The later disposition above completes the feasibility review.

Decision: 2026-12-27 — The Administrator accepted the proposed one-account exception and residual phishing risk in the planning exchange. Private decision note SHA-256 prefix `d76f693e54e6fbba`. This records the Administrator’s response only. The later confirmation below resolves the outstanding Identity decision.

Decision: 2026-12-27 — The same person confirmed both roles and accepted the same exception and residual phishing risk in both capacities. Private decision note SHA-256 prefix `afec64d70c49f895`. This resolves the policy choice only. Preserve independent review, custody and D3 requirements.

Decision: 2026-12-27 — Preserve the [owner decisions and technical review](../staging-sequence.md#owner-review-record). Withdrawal of existing privilege was the first condition for that proposal. Conditional D3 B and the proposed term grant no authority.

Unknown: Independent recovery and compliant preparation remain unproven. Key availability, operational choices, role safeguards and the evidence needed for changed behavior remain open.

- High risk because access can be circular. Have a second reader remove the proposed new credentials from the preparation scenario and check whether entry still works on paper.
