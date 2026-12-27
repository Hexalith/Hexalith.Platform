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

The same person accepted the proposed one-account AD-6 exception and residual phishing risk as Administrator and Identity owner. Story 4.42 still requires evidence of enforceability, private policy limits and a witness arrangement before the separate 4.47 qualification.

**Policy decision accepted in both roles · Operational HOLD.** The [revised sheet](../staging-sequence.md#administrator-mfa-policy-revision) and [Winston’s proposal](../solution-design-s442-administrator-mfa-exception-and-recovery/solution-design-s442-administrator-mfa-exception-and-recovery.md#proposed-exception-text-for-ad-6-authentication) define the scope. The earlier phishing-resistant change approval and the sheet’s offline design approval retain their original limits.

## Decision for the Administrator and Identity owner

**27 December 2026 · The role holder confirmed both responsibilities and accepted the proposal in both capacities.** Only the named human Keycloak `master` Administrator on the approved private HTTPS path would enter a password, then choose exactly one of two available methods. Microsoft Authenticator TOTP would be an ordinary choice alongside a Dashlane WebAuthn passkey with mandatory user verification (UV) for the exact private host.

A deceptive page can collect the password and [manually entered code](https://pages.nist.gov/800-63-4/sp800-63b.html). Offering a passkey alongside TOTP leaves that risk. The [owner review record](../staging-sequence.md#owner-review-record) distinguishes this acceptance from the earlier approvals.

**Next · Verify the proposed controls from existing private records.** Record the evidence or gap for each method and the shared flow. Define the scope, validity and withdrawal conditions before formal adoption. Standing AD-6 still applies. Return unsupported controls to architecture. The role overlap supplies no independent witness, technical verification, qualification authority or change window.

| Owner | Evidence or decision still missing |
| --- | --- |
| Administrator | Address lockout if either method is lost and the risk that device sync or recovery exposes both factors. Confirm the named human, role assignments and witness arrangement. |
| Identity | Confirm both methods, server-side isolation, grant closure, independent factors, actual method evidence and safe preparation on both replicas. Identify each unsupported control. |
| Administrator and Identity | Bind the installation, immutable realm and subject, permitted clients, exact private origin and policy revision. Set effective UTC start, exclusive end, review point, withdrawal owner and enforcement. No dates are set. A policy interval grants no attempt window. |

## Requirements

- **R34 · Evidence.** The maintainer shall preserve the [accepted evidence boundaries](../staging-sequence.md#from-rehearsal-to-inventory-acceptance), including the historical check 3 failure.
- **R15 · Decision.** The Administrator and Identity owner shall record joint acceptance or refusal of the scoped exception and its residual risk privately.
- **R15 · D1.** The Administrator and Identity shall record each method as confirmed, unavailable or unknown with protected references.
- **R15 · D2.** Identity shall substantiate the password-first choice of exactly one of two available second factors for the named human alone.
- **R15 · Withdrawal.** IF validity, either owner’s consent, factor availability, separation, scope, UV, recovery or audit fails, THEN the policy shall end exceptional access on both nodes.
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
| R15 · Deny | Password alone, invalid choice, one method unavailable, wrong subject, stale session or conditional skip | Deny exceptional access. No alternate client, broker, substitute, reset or passwordless route. Direct Grant must already be closed for the realm and every human client including `admin-cli`. Any needed prior closure has separate scope. |
| R3 · Isolation | Copied flow, overrides, account management and preparation path | Require an immutable subject match after password, never a username, role or group alone. Reject recreated accounts and realm-wide choice. Preserve other administrators, deputies, services and every other authority. No password-only or exceptional TOTP bootstrap. Require an actual pre-switch UV path. |
| R15 · Withdrawal | Expiry, withdrawal, compromise or drift | Require prequalified denial of new sessions and invalidation of active sessions, refresh and outstanding privilege without writes after expiry. Revert to standing AD-6. Keep ordinary access closed absent a proven compliant path. Escalate to independent recovery. Require fresh review before renewal. |
| R3 · Witness | Sole contributor, no witness appointed, D3 B unsigned | Prefer a distinct trusted human throughout, including recovery and closeout. Only if unavailable require separate signed per-attempt acceptance of single-human risk, deterministic capture, immutable SHA-256 manifest and referenced independent offline Codex review. Codex cannot witness as a human, sign or accept risk. D3 B waives no custody or role separation. Neither the earlier records review nor the policy decision covers D3 or P9. |
| R34 · Return | [Pending decisions](../staging-sequence.md#owner-review-record) and approved design scope | Separate confirmed facts, pending human decisions and narrow requests for future prerequisite work. Record the human operator, reviewer, recovery custodian, rollback and containment owners, DBA and restore owner, change, Identity, audit and app owners. Confirm independence and any overlap. Flag both live read-audit decisions. Defer final classification, permissions and exact write and rollback digests until 4.45 matches P1 to the 4.44 P3 baseline. No P9 form completion. |
| R3 · Negative | Missing method proof, exception acceptance or D3 disposition | Return the gap privately and stop at the review checkpoint. The sheet can be reviewed while the change stays blocked. No lab, browser, custody, contact, signature or shared operation. |

**Exit to [4.47 targeted qualification](story-qualify-both-administrator-mfa-methods-offline.md).** A second reader checks each approval against its precise scope. Return unresolved items privately. Even an accepted amendment still needs a separate offline commission and new evidence rule. Record the D3 path now. Any D3 B signature must bind the actual future attempt before P9.

Verify: Compare the two methods, a missing choice and withdrawal on paper. Reject any reliance on prior approval, absent owner evidence or an unsigned sole-operator exception for an attempt.

## References

- Draft — [Winston’s AD-6 exception and recovery addendum](../solution-design-s442-administrator-mfa-exception-and-recovery/solution-design-s442-administrator-mfa-exception-and-recovery.md#handoff-to-sofia)
- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Sequence — [From rehearsal to inventory acceptance](../staging-sequence.md#from-rehearsal-to-inventory-acceptance)
- Architecture — [Winston’s execution and recovery plan](../plan-s434-administrator-mfa-execution-and-recovery.md), §§2–3 and 11.
- Evidence — [Accepted offline packet](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#decision-and-owners) and [Record D scope](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#consequences)

## Notes

Decision: 2026-12-27 — The Administrator accepted the proposed one-account exception and residual phishing risk in the planning exchange. Private decision note SHA-256 prefix `d76f693e54e6fbba`. This records the Administrator’s response only. The later confirmation below resolves the outstanding Identity decision.

Decision: 2026-12-27 — The same person confirmed both roles and accepted the same exception and residual phishing risk in both capacities. Private decision note SHA-256 prefix `afec64d70c49f895`. This resolves the policy choice only. Preserve independent review, custody and D3 requirements.

Unknown: Factor proof, enforceability, safe enrollment, policy validity and withdrawal controls, remaining role assignments and D3 are open.

- High risk because a rehearsal choice could be mistaken for live authority. Have the reviewer test the case where both factors are available but the vault recovery path also unlocks the password.
