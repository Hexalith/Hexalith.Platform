---
id: 42
type: story
title: "Prepare the Administrator key and witness decisions offline"
parent: epic-publish-retained-releases-and-run-the-isolated-staging-environment
covers: [R3, R15, R34]
invariants: [C1, C2, C3]
context:
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/solution-design-s442-administrator-mfa-exception-and-recovery/solution-design-s442-administrator-mfa-exception-and-recovery.md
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

Winston assesses whether existing controls enforce the agreed withdrawal timing on both replicas. Before 4.47, the Administrator and Identity owner must resolve the evidence gaps and formally accept the exact amendment.

**Policy decision accepted in both roles · Operational HOLD.** The [revised sheet](../staging-sequence.md#administrator-mfa-policy-revision) and [Winston’s proposal](../solution-design-s442-administrator-mfa-exception-and-recovery/solution-design-s442-administrator-mfa-exception-and-recovery.md#proposed-exception-text-for-ad-6-authentication) define the scope. The earlier phishing-resistant change approval and the sheet’s offline design approval retain their original limits.

## Decision for the Administrator and Identity owner

**27 December 2026 · The role holder confirmed both responsibilities and accepted the proposal in both capacities.** Only the named human Keycloak `master` Administrator on the approved private HTTPS path would enter a password, then choose exactly one of two available methods. Microsoft Authenticator TOTP would be an ordinary choice alongside a Dashlane WebAuthn passkey with mandatory user verification (UV) for the exact private host.

A deceptive page can collect the password and [manually entered code](https://pages.nist.gov/800-63-4/sp800-63b.html). Offering a passkey alongside TOTP leaves that risk. The [owner review record](../staging-sequence.md#owner-review-record) distinguishes this acceptance from the earlier approvals.

### First decision on withdrawal

**Timing settled for planning · enforcement on HOLD.** Use the [Option B owner decision](../staging-sequence.md#withdrawal-timing-for-the-proposed-exception) for the proposed exception. Winston assesses existing capabilities from authorized records only. No new infrastructure, automated master authority or exercise is assumed.

| Condition | When exceptional authority ends on both replicas |
| --- | --- |
| Loss of either method, selected or unused | At the first trusted detection or authenticated declaration by either owner role, whichever is earlier. Require a trusted time and a reporting path usable after either loss. No wait for confirmation, receipt by the other node or cleanup. |
| Either role withdraws consent, either factor is compromised, separation fails, account or scope drifts, UV enforcement fails, recovery fails or audit is lost | Immediately at the underlying event. The accepted risk of silent unavailability covers none of these. Each role can veto alone. |
| Validity ends | At exclusive expiry even without a signal or later write. The earliest applicable stop wins. |

**Zero seconds of grace.** From the cutoff neither branch may confer privilege. Both nodes must automatically refuse new and resumed sessions, issuance, outstanding code exchange, renewal and use of prior authority. Include SSO cookies, access and refresh tokens, any offline grants and descendants. No protected read may release data and no write or deferred action may take effect at or after the cutoff, even if admitted earlier.

Start with known expiry. For each trigger require a trusted source, effective time, enforcement through the final effect and independent evidence on each replica. Show previously working, still-valid authority becoming ineffective. Refuse when time, ordering or current agreement is uncertain, including during disconnection. Rejoin, restart or stale restoration cannot revive old authority. Require fresh evidence and owner review before reinstatement.

Return unsupported controls and missing evidence privately to their owners. Keep the exception inactive on any gap. Continue the remaining review only if the cutoff is supportable.

### Private evidence review

The [owner review](../staging-sequence.md#owner-review-record) preserves decisions 1–32. Identity’s acceptance depends on technical verification. The owners proposed a policy interval and mandatory review in private. Either role may withdraw. The Administrator owns enforcement, verification and escalation. Incomplete prerequisites leave the exception inactive. No automatic activation, backdating, postponement, extension or attempt window follows.

| Item | What the records establish | Missing evidence or decision |
| --- | --- | --- |
| D1 · Microsoft Authenticator | Reported configured. The [signed observation](../staging-sequence.md#signed-administrator-reply) found password and TOTP only. **Current app association and custody are unknown.** | Identity must link the approved registration and policy to the app, seed copies, devices and recovery. Identify a trusted result proving validation of that registration in the actual transaction. |
| D1 · Dashlane | Available. A synchronized passkey is intended. Decision 6 corrects decision 5. **Registration for this account and host is unknown.** The observation found no WebAuthn credential. | Substantiate origin, credential type and provenance, browser and device compatibility, sync, backup and recovery. Require user presence and actual UV for the exact private host. |
| D1 · Independence | Password separation is declared. The owner accepts loss of ordinary access at the [agreed cutoff](#first-decision-on-withdrawal) for either method and accepts sync risk subject to separation and UV. | Trace shared devices, vault, autofill, reset, backup and recovery paths. If one path yields the password and either factor, suspend both branches. No single-method fallback. |
| D2 · Enforcement | The previous rehearsal required WebAuthn and removed OTP. It cannot establish the proposed choice. | Identity must substantiate the immutable account selector after password, both methods available, exactly one selected, unchanged unrelated access and closed Direct Grants on both nodes throughout. Bind installation, realm, subject, clients, private origin, revision and limits privately. |
| D2 · Preparation and repair | No compliant starting session or proven early two-method repair target appears in the records. | Identity and the custodian must identify independent recovery first, bounded access under standing rules and a path to actual pre-switch UV even without a canary. Resolve the [entry condition](story-apply-and-verify-the-authorized-administrator-mfa-change.md#description) before approval. No enrollment here. |
| Recovery and audit | The [accepted supplement](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#recovery-supplement) used synthetic service rights and local notices. | Identify independent sealed custody and transport, minimum rights, acknowledged alerts, withdrawal, rotation, reseal and safe repair targets before and after cleanup. Keep [service reads](story-qualify-independent-recovery-custody-and-alert-delivery.md#verification) and [human reads by method](story-verify-the-keycloak-baseline-and-live-audit-method.md#verification) separate. |
| D3 · Witness | No independent human is available according to the owner. D3 B is the conditional sole-operator plan. Proposed duties overlap. | Verify coverage, independence of custody and audit, and protection of evidence and acknowledgments from operator interference. Confirm availability through closeout, including coverage if the sole operator is unavailable. Keep the reviewer separate. No signed attempt exception exists. |

## Requirements

- **R34 · Evidence.** The maintainer shall preserve the [accepted evidence boundaries](../staging-sequence.md#from-rehearsal-to-inventory-acceptance), including the historical check 3 failure.
- **R15 · Decision.** The reviewer shall carry the settled policy, risk and timing decisions into the protected amendment for formal joint disposition.
- **R15 · D1.** The Administrator and Identity shall record each method as confirmed, unavailable or unknown with protected references.
- **R15 · D2.** Identity shall substantiate the password-first choice of exactly one of two available second factors for the named human alone.
- **R15 · Withdrawal.** WHEN the [earliest cutoff](#first-decision-on-withdrawal) occurs, both replicas shall stop every exceptional privileged effect immediately.
- **R3 · Bootstrap.** IF Identity cannot identify a compliant bounded preparation session before enrollment, THEN the Administrator shall withhold the change.
- **R3 · D3.** IF no independent human can witness the full attempt, THEN the Administrator shall keep sole operation on HOLD pending a separate signed exception for that attempt.
- **R3 · Responsibilities.** The Administrator shall identify each accountable role from plan §3.2 by private reference, disclosing overlaps, availability and validity.
- **R34 · Handoff.** The maintainer shall map every outstanding P1 and P3–P7 input to its owner, existing reference or gap, required authority, validity and stop condition.
- **R3 · Stop.** IF a decision or private confirmation is unavailable, THEN the maintainer shall flag the affected work as HOLD without assuming consent.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. C3 — shared isolation.
- Apply the [authority and evidence limits](../staging-sequence.md#administrator-mfa-holds) throughout. A board transition grants no live authority.

## Verification

| Case | Input | Required result |
| --- | --- | --- |
| R15 · D1 | Microsoft Authenticator TOTP and Dashlane WebAuthn both unconfirmed | Check TOTP registration, association, policy, seed copies, device overlap and recovery. Verify passkey provenance, type, devices, browser, sync, backup and actual user verification (UV). Keep the password outside the passkey vault including autofill, sync, backup and recovery. Reject shared control of both factors. A label proves no provenance. |
| R15 · Prior choices | One physical key, or two virtual keys | Neither proves D1 A. Hardware count remains unknown. The proposal requires no hardware purchase or follow-up date. It does not select D1 B. Neither mandatory WebAuthn alone nor passwordless D2 B implements it. |
| R15 · D2 | Fresh password then valid chosen method | TOTP fails current AD-6 and would qualify only by exception. Assess WebAuthn separately with exact private hostname as RP ID, verified origin, user presence and UV. No policy-wide phishing resistance or AAL2/AAL3 claim. |
| R15 · Deny | Password alone, invalid choice, missing entry proof, known loss of either method, wrong subject, stale session or conditional skip | Deny exceptional access. No alternate client, broker, substitute, reset or passwordless route. Direct Grant must already be closed for the realm and every human client including `admin-cli`. Any needed prior closure has separate scope. |
| R3 · Isolation | Copied flow, overrides, account management and preparation path | Require an immutable subject match after password, never a username, role or group alone. Reject recreated accounts and realm-wide choice. Preserve other administrators, deputies, services and every other authority. No password-only or exceptional TOTP bootstrap. Require an actual pre-switch UV path. |
| R15 · Loss | TOTP login then unused passkey loss, and the reverse | Distinguish the undetected interval from the cutoff. Compare detection first, declaration first and an earlier independent stop. Require both branches to lose authority on both nodes at the earliest applicable instant. |
| R15 · Withdrawal | Valid bearer and in-flight work at expiry or earlier withdrawal | Require independent proof through release or commit on both replicas. Reject eventual logout or natural token expiry as proof. Keep ordinary access closed absent a separately proven AD-6 path. Escalate to independent recovery. |
| R3 · Witness | Sole contributor, no witness appointed, D3 B unsigned | A distinct trusted human would need to cover the full attempt. For D3 B require separate signed Administrator acceptance of the precise attempt, overlaps and single-human risk before P9. Require deterministic capture through recovery and closeout, a private immutable SHA-256 manifest with a separately protected anchor and referenced independent offline Codex review before acceptance. Codex cannot witness as a human, sign or accept risk. D3 B waives no custody or role separation. Neither the earlier records review nor the policy decision covers D3 or P9. |
| R34 · Return | [Pending decisions](../staging-sequence.md#owner-review-record) and approved design scope | Separate confirmed facts, pending human decisions and narrow requests for future prerequisite work. Use the [prerequisite map](../solution-design-s442-administrator-mfa-exception-and-recovery/solution-design-s442-administrator-mfa-exception-and-recovery.md#plan-3--prerequisites-and-authority) to check owners, scope, validity and stops. Record the human operator, reviewer, recovery custodian, rollback and containment owners, DBA and restore owner, change, Identity, audit and app owners. Confirm independence and any overlap. Flag both live read-audit decisions. Defer final classification, permissions and exact write and rollback digests until 4.45 matches P1 to the 4.44 P3 baseline. No P9 form completion. |
| R3 · Negative | Missing method proof, exception acceptance or D3 disposition | Return the gap privately and stop at the review checkpoint. The sheet can be reviewed while the change stays blocked. No lab, browser, custody, contact, signature or shared operation. |

**Exit to [4.47 targeted qualification](story-qualify-both-administrator-mfa-methods-offline.md).** Resolve the gaps, obtain specialist review and a second reader’s check of each approval’s scope, then record formal joint acceptance of the exact protected amendment. Return unresolved items privately. A separate bounded commission, pinned cases, capture rules, a fresh private destination and a new fixture-only evidence rule remain mandatory. The D3 B signature belongs to a specific future attempt before P9.

Verify: Compare expiry and both orders of detection and declaration on paper. Require independent proof of zero grace through the last privileged effect on each replica or retain HOLD.

## References

- Draft — [Winston’s AD-6 exception and recovery addendum](../solution-design-s442-administrator-mfa-exception-and-recovery/solution-design-s442-administrator-mfa-exception-and-recovery.md#handoff-to-sofia)
- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Sequence — [From rehearsal to inventory acceptance](../staging-sequence.md#from-rehearsal-to-inventory-acceptance)
- Architecture — [Winston’s execution and recovery plan](../plan-s434-administrator-mfa-execution-and-recovery.md), §§2–3 and 11.
- Evidence — [Accepted offline packet](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#decision-and-owners) and [Record D scope](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#consequences)

## Notes

Decision: 2026-12-27 — Apply [Option B](../staging-sequence.md#withdrawal-timing-for-the-proposed-exception) only to method-loss timing. Carry all other decisions forward. Assess feasibility before any commission.

Decision: 2026-12-27 — The Administrator accepted the proposed one-account exception and residual phishing risk in the planning exchange. Private decision note SHA-256 prefix `d76f693e54e6fbba`. This records the Administrator’s response only. The later confirmation below resolves the outstanding Identity decision.

Decision: 2026-12-27 — The same person confirmed both roles and accepted the same exception and residual phishing risk in both capacities. Private decision note SHA-256 prefix `afec64d70c49f895`. This resolves the policy choice only. Preserve independent review, custody and D3 requirements.

Decision: 2026-12-27 — Preserve the [owner decisions and technical review](../staging-sequence.md#owner-review-record). Resolve withdrawal of existing privilege first. Conditional D3 B and the proposed term grant no authority.

Unknown: The records do not establish withdrawal on both replicas, factor independence and availability, account isolation, grant closure, safe preparation, recovery or role safeguards. The amendment needs review and formal acceptance.

- High risk because a rehearsal choice could be mistaken for live authority. Have the reviewer test the case where both factors are available but the vault recovery path also unlocks the password.
