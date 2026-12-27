---
title: "Epic 4 · Proposed AD-6 exception and Administrator MFA execution and recovery addendum"
template: solution-design
version: 1.0.0
category: decisions
status: draft
created: "2026-12-27"
updated: "2026-12-27"
author: "Winston (System Architect)"
decision_status: proposed
operational_status: HOLD
live_authority_granted: false
sources:
  - ../staging-sequence.md
  - ../tickets/story-prepare-the-administrator-key-and-witness-decisions-offline.md
  - "Private revised Story-4.42-Administrator-decision-sheet-2026-12-27.md · source 8f7736ba · SHA-256 053eef047a418a2a031befdaf6c360237837d7b2b9e360b1432ee568fce04804"
  - ../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md
  - ../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
  - ../plan-s434-administrator-mfa-execution-and-recovery.md
  - ../plan-s434-administrator-mfa-execution-and-recovery-result.md
  - ../tickets/story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md
  - ../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md
  - ../../../decision-record-s434-administrator-mfa-record-d-result.md
  - ../../../../backlog/story-restrict-keycloak-https-administration-to-the-main-lan.md
  - ../tickets/story-inventory-the-existing-keycloak-server-for-staging.md
  - ../tickets/story-inventory-the-existing-keycloak-server-for-staging-result.md
  - ../tickets/story-create-a-closed-staging-realm-on-shared-keycloak.md
  - ../tickets/story-create-a-closed-staging-realm-on-shared-keycloak-result.md
  - ../../../../../docs/contracts/staging-realm-bootstrap.md
  - ../../../../../docs/implementation/story-4-35-keycloak-26-7-4.md
  - ../tickets/story-qualify-independent-recovery-custody-and-alert-delivery.md
  - ../tickets/story-verify-the-keycloak-baseline-and-live-audit-method.md
  - ../tickets/story-decide-whether-to-authorize-one-administrator-mfa-change.md
  - ../tickets/story-apply-and-verify-the-authorized-administrator-mfa-change.md
  - ../../../../../docs/contracts/attempt-store-v1.md
  - ../../../../../eng/admin-exposure/keycloak-https.md
  - ../../../../../eng/admin-exposure/keycloak-mfa.md
  - ../../../../../eng/admin-exposure/keycloak_mfa_lab.py
  - ../../../../../eng/admin-exposure/keycloak_https_lab.py
  - ../../../../../eng/staging-realm-rehearsal/lab.py
  - ../../../../../eng/admin-exposure/mfa_scenario.py
  - ../../../../../eng/admin-exposure/mfa_recovery.py
---

# Epic 4 · Proposed AD-6 exception and Administrator MFA execution and recovery addendum

**27 December 2026 · Offline draft for the Administrator, Identity and Sofia · HOLD**

[AD-6 Authentication](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#L140) remains in force. This draft changes no rule, ticket, evidence or authority. The [existing plan](../plan-s434-administrator-mfa-execution-and-recovery.md) stands. Its [§11 form](../plan-s434-administrator-mfa-execution-and-recovery.md#L357) stays untouched and cannot authorize this variant. No window, signature, qualification run or GO exists for it.

## Table of Contents

- [Executive summary](#executive-summary) · decision requested
- [Problem and constraints](#problem-and-constraints) · evidence preserved under plan §§1 and 10
- [Options considered](#options-considered) · old and proposed D1 and D2
- [Proposed solution](#proposed-solution) · exception text, scope, withdrawal and D3
- [Integration and data flows](#integration-and-data-flows) · separate READ decisions and A–E
- [Operational and security posture](#operational-and-security-posture) · separate offline qualification and V1–V7
- [Rollout and risks](#rollout-and-risks) · prerequisites, phases, recovery and §11 conflicts
- [Cost and effort](#cost-and-effort) · evidence burden
- [Open questions](#open-questions) · [Sofia’s handoff](#handoff-to-sofia), [downstream acceptance](#downstream-acceptance-and-inventory) and [preserved holds](#preserved-holds)

## Executive summary

Review a single exception for the named human Keycloak `master` Administrator. On the approved private HTTPS path require **password first, then one user-selected method**. Microsoft Authenticator TOTP and Dashlane WebAuthn with required user verification (UV) must both be available. A valid TOTP is an ordinary choice under the proposed exception. It exposes the account to phishing. Report the actual method on each login. Claim neither policy-wide phishing resistance nor AAL2/AAL3.

The [revised decision sheet](../staging-sequence.md#administrator-mfa-policy-revision) approves design work only. The Administrator and Identity must decide whether to accept the risk and whether both replicas can enforce the account boundary. A shared flow that offers TOTP to a second person fails. A single supported method also fails. Either result keeps the change on HOLD.

**Proposed sequence for Sofia.** Owner review and 4.42 reconciliation precede a separately commissioned offline qualification. Both 4.43 (recovery) and 4.44 (baseline and audit) require the reviewed amendment and accepted qualification. Those reviews can then run in parallel. Their findings meet in 4.45 for a separate decision on one attempt. Only verified authority could release 4.46. The [handoff](#handoff-to-sofia) preserves the separate policy, witness and execution decisions.

## Problem and constraints

[Story 4.42](../tickets/story-prepare-the-administrator-key-and-witness-decisions-offline.md) inherits [Epic 4 shared isolation, identity and evidence requirements R3, R15 and R34](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements) and [C1–C3](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#constraints). A change in `master` affects a shared authority even if only one human is eligible. Keep the [shared infrastructure controls](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#release-tiers) and all [staging holds](../staging-sequence.md#administrator-mfa-holds).

### Evidence preserved under plan §§1 and 10

| Existing record | Limits on reuse |
| --- | --- |
| [Signed observation P8](../staging-sequence.md#signed-administrator-reply) · `fb0661dd6d3e875c` | Verified and archived. Checks 1, 2 and 4 passed for that observation. The Administrator accepted the route finding alone. **Check 3 failed** with password and TOTP only and zero enrolled WebAuthn credentials. A general report of two alternatives cannot reverse it. Reuse ends at 2027-01-03 00:00 UTC or earlier on route, certificate, flow, mapper or image change. A flow change ends reuse. No replacement copy, browser inspection, lookup or extension. |
| [Original failure](../plan-s434-administrator-mfa-execution-and-recovery-result.md) and [Record D decision](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#consequences) | Retain the failure. A successful GET produced no native READ. A different UPDATE lacked session attribution. The accepted browser evidence rule applies only to the pinned disposable rehearsal. |
| [Accepted P2](../../../decision-record-s434-administrator-mfa-record-d-result.md#administrator-acceptance) · `43b7095906adcca3` | Closed for that run. Three synthetic sign-ins, six session-bound reads, no native READ or witness PUT. Recovery in 13.980 s with TOTP intact. No Identity approval, human assurance or live audit exception. |
| [Accepted 4.41 recovery supplement](../tickets/story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#recovery-supplement) · `7bbf81b9e5e51caa` | Story complete. Restoration in 12.858 s followed revocation and OTP removal. Tier 0 and Tier 2 were simulated. All 42 notices ended in a local outbox. No shared transport, custody, delivery, application or new policy proof. |

The [accepted packet](../tickets/story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md#decision-and-owners) supersedes the older requests for P8 and additional 4.41 recovery proof. Preserve all receipts and findings without rerun, recertification or enlargement.

## Options considered

| Plan §2 option | Benefit | Decision boundary |
| --- | --- | --- |
| Retain current rule and HOLD | Preserves phishing-resistant MFA for every authority without a policy exception | The observed TOTP-only second factor still fails. Inventory and LAN acceptance remain blocked. |
| Rehearsed D1 A and D2 A | Two distinct hardware keys with UV and duplicate-registration prevention give redundancy. The flow always requires WebAuthn. | Virtual keys prove no physical availability. Count and custody are unknown. Mandatory WebAuthn and OTP deletion exclude ordinary TOTP. |
| Existing D1 B or D2 B | A synced key could reduce dependence on hardware. Passwordless sign-in removes a password prompt. | D1 B requires proven hardware unavailability, explicit selection, required UV, password separation, signed AAL2 residual-risk acceptance and a hardware follow-up date. D2 B removes the first factor. Neither matches the sheet. |
| **New D1 and D2 below** | Allows either ordinary second factor without a hardware purchase, purchase deadline or hardware follow-up date | Requires explicit risk acceptance, enforceable isolation and new evidence for both methods. No automatic selection of an old option. |

## Proposed solution

### Proposed exception text for AD-6 Authentication

> This exception applies only to the named human Administrator account in the specified Keycloak `master` realm, on the approved private HTTPS path and during the period jointly approved by the Administrator and Identity. Every fresh login requires a password followed by exactly one second factor selected by the Administrator. Offer both Microsoft Authenticator TOTP and the approved Dashlane WebAuthn passkey. Require the exact private administration hostname as RP ID and user verification on every WebAuthn ceremony. Refuse access without a valid password and a valid selected method. Permit no passwordless route, substitute, conditional exemption or Direct Grant. Keep the realm and every human-usable client, including `admin-cli`, closed to password grants throughout change and recovery.
>
> All other AD-6 obligations continue. Every other Administrator account, deputy, service and authority remains outside this exception, including GitHub, OpenBao, registry, DNS, backup and custody. No privilege, admission, delegation, automation or recovery authority follows from authentication.

### Paper decisions for 4.42

Assume a fresh login for the named subject on the approved path. Success also requires existing rights. These are expected results only.

| Input | Current rule | Proposed rule when effective |
| --- | --- | --- |
| Password + valid Microsoft Authenticator TOTP | Fails the phishing-resistance criterion even if a session opens | Accept as TOTP by exception only when both choices are available |
| Password + verified Dashlane WebAuthn with exact RP and UV | Eligible for a method-specific assessment under AD-6 | Accept as verified WebAuthn when both choices are available |
| Password alone, second factor alone, neither validated or a conditional skip | Deny | Deny |
| Valid chosen method but the other is unavailable | The proposed exception has no standing | Withhold the exception. No degraded single-choice mode. |
| Password grant, even with valid TOTP | Forbidden by the remediation plan | Deny at realm and client, including CLI and rollback |

### D1 · Factors and separation

Identity and the Administrator must record **confirmed, unavailable or unknown** privately for each method. Both are currently unconfirmed. Availability alone proves no enrollment. Identify the approved TOTP registration and Microsoft Authenticator association, policy, availability and recovery dependencies. Confirm Dashlane supplies a WebAuthn credential, its type, sync and backup behavior, device and browser support, enrollment controls and actual UV. Distinguish product association from protocol evidence. A label, an OTP success or a UV flag alone cannot establish the supplying application or exclusive custody.

Keep the Keycloak password outside the passkey vault, including saved copies, autofill, sync, backup and account recovery paths. Identity must show that control of that vault cannot yield both factors. Review TOTP seed copies, device overlap and recovery dependencies separately. Record the private evidence and limits of enforceability. Unknown provenance, common access that collapses factors or unavailable methods block use. No purchase condition and no assurance classification follow from the product names.

### D2 · One account in shared flows

```mermaid
flowchart TD
    P["Declared main LAN path · exact HTTPS origin"] --> W["Password required"]
    W --> I{"Verified subject and approved scope"}
    I -->|Other principal| N["Existing independent policy and rights"]
    I -->|Named Administrator| G{"Active exception and both methods available"}
    I -->|Ambiguous or wrong path| X["Deny"]
    G -->|No| X
    G -->|Yes| M{"Required choice"}
    M --> T["Microsoft Authenticator TOTP"]
    M --> K["Dashlane WebAuthn · exact RP and UV"]
    T -->|Valid| S["Fresh session · existing rights only"]
    K -->|Valid| S
    S --> A["Console and privileged read on each replica"]
    R["Sealed recovery under named human control"] --> B["Independent native TLS management path"]
    B --> F["Approved phase repairs only"]
    A --> E["Protected audit and private review"]
    F --> E
```

- **Identify after password.** Bind the exact installation, immutable realm and subject IDs, authorized interactive clients, path, policy revision and validity by protected reference. A username, display name, mutable attribute, client override, role or group alone cannot select this exception. A recreated account cannot inherit it. Check effective roles separately at console and API.
- **Isolate the choice.** Preserve original flows and compare their execution digests. In a reviewed copy, require the password and a mandatory second-factor step with two explicit alternatives only for that subject. No silent fallback, automatic enrollment on absence, remembered device, cookie-only SSO, broker, recovery code, reset, alternate client or other route may satisfy or skip either step. A selection change still requires a valid chosen method. Invalid or cancelled authentication grants nothing.
- **Fail closed.** Require a server-enforced single-subject match before the choice can appear. Check the same controls through every effective binding and override on both nodes, including account management and credential changes. Unrelated identities keep their independent policies and rights. Unresolved subject or scope never routes to a weaker default. Restrict changes to the selector and audit them. Identity must substantiate the actual selector, grant closures, availability checks, expiry and session enforcement on the pinned build. A realm-wide choice, even with one known administrator today, fails. If existing capabilities cannot enforce this, hold for separate design. No new provider, client or route is assumed.
- **Constrain transport and tokens.** Match protected brief v9 (`812df74b0f578ba6`), main wired or Wi-Fi LAN, private trust anchor, SAN, validity, exact scheme, host, port and private redirects. Use the host alone as RP ID, never a parent domain, wildcard, public name or loopback. Keep the console, API and `master` private. Keep explicit audiences and roles, separate application identities, no public `offline_access`, bounded refresh idle and maximum lifetimes and OS-only hosted refresh storage. Preserve both off-cluster event streams within the declared bound and sealed recovery alerts.

### Validity and withdrawal

Administrator and Identity must privately bind the subject and target above, method evidence, accepted residual risks, reviewers, effective UTC start, exclusive end, review point, withdrawal owner and enforcement mechanism. **No dates are set.** A policy interval grants no change window. Require review before renewal or material change. Never extend by silence.

TOTP permits a deceptive page to collect both password and code. Sync or device recovery can concentrate access. Loss of either method can strand the sole operator. Record these risks explicitly. Only a verified WebAuthn ceremony supports a method-specific phishing-resistance finding.

On expiry, withdrawal by either owner, a missing or compromised factor, lost separation, scope drift, loss of UV enforcement, audit or recovery loss, suspend reliance immediately. Require a prequalified control to deny new exceptional sessions and invalidate affected sessions, refresh and outstanding privilege on both replicas. Prove cessation without relying on discretionary writes after authority expires. The standing AD-6 rule governs. Without a separately proven compliant path, keep ordinary administration closed and escalate under independent recovery controls. Restoring eligibility needs fresh owner review and proof. Never fall back to TOTP-only availability.

### D3 · Witness and review

**D3 A.** Prefer a trusted human independent of the operator who observes from initial comparison through recovery, cleanup and closeout, including states, events, denials, withdrawal, rotation and seals. An external trusted human may qualify. None is appointed.

**D3 B.** The sole contributor approved the possibility of operating alone if no independent human can cover the entire attempt. In that case, **before each attempt** require a separate Administrator-signed D3 B exception binding that attempt, scope, overlap, single-human risk, capture rule, reviewer and review conditions. No exception is signed. Sole contribution, the [earlier saved-record comparison](../staging-sequence.md#sole-contributor-review), policy approval and P9 cannot substitute for D3.

D3 B covers the missing human witness only. It waives no custody, separation, audit or change control. The Administrator must document permitted role overlaps and demonstrate each required independence property. Any unresolved conflict blocks sole operation.

Require deterministic capture from the first check through final disposition, including any failure, recovery, containment and closeout. Seal the evidence in an immutable private SHA-256 manifest. Under D3 B, require a referenced independent offline Codex technical review against the sealed evidence before acceptance. Recompute digests and joins, compare expected and observed operations including refusals and cleanup, and disclose capture dependencies and gaps. Codex cannot witness as a human, sign, authorize or accept risk. The Administrator decides separately. A gap at any checkpoint keeps HOLD. Later review cannot supply a missing in-window control.

## Integration and data flows

### Two independent READ decisions under §§4.3 and 7.3

| Evidence owner | Current requirement and unresolved decision |
| --- | --- |
| **Human READ · P7, 4.44** · Administrator, Identity and audit | Retain native administrative READ attributable to the same installation, realm, console client, human, fresh UV session and UTC interval. Explicitly decide the proposed TOTP branch separately from the UV branch. Approve capture trust, token continuity, witness model, distinct backend attribution and independent review for the actual private path. If native evidence is absent, any replacement needs its own explicit bounded decision for the exact method, read and environment. Until then HOLD. |
| **Recovery READ · P6, 4.43** · Administrator, custodian, Identity and audit | Establish native service evidence for each management action, including reads of the realm list, `master`, flows and exact user. Attribute operation, service identity, target, node, UTC and result. Require native successful and refused use and native mutation events. Every read gap needs its own explicit disposition before use. An alert proves no read. |

Neither decision covers the other. The [historical Record D rule](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#revised-acceptance-criteria) transfers to neither the new qualification nor either live decision. Before a new offline task, approve a **new fixture-only evidence rule** specifying human and service reads separately, any permitted observation in place of a missing native READ, trusted sources, exact coverage, conflicts and review. Report native absence honestly. Preserve native mutation evidence. No diagnostic PUT, nearby response, login, method label or successful change can stand in for a read.

### A–E per method and per fresh session

For each method, require a clean session before cleanup and a distinct new session afterward. Every session must reach the console and make both privileged reads. Two reads from one node fail.

**Proposed offline coverage.** For each method in each phase, demonstrate one fresh login on each replica. Identify the actual login and exchange backends independently of the read pair. Require both replicas to handle the exchange across that method’s trials in that phase. That gives eight fresh sessions and sixteen reads for the positive matrix. Keep recovery trials separate. The later private evidence decision must address both-node coverage independently. No extra sign-ins or requests are authorized by this count.

```mermaid
sequenceDiagram
    participant H as Clean human profile
    participant K as Private Keycloak console
    participant L as Replica 1
    participant R as Replica 2
    participant E as Protected evidence
    K->>E: A and B · both nodes converged, factors identified
    H->>K: Fresh password, then chosen method
    K->>E: C · actual method, native LOGIN and CODE_TO_TOKEN
    K-->>H: Original exchange and rendered console
    H->>L: Same-session master read
    L-->>H: 200 and expected master
    H->>R: Same-session master read
    R-->>H: 200 and expected master
    H->>E: D · approved correlation evidence for each read
    E->>E: E · seal references, ordering and classification
```

| Record | Shared proof | Method-specific acceptance |
| --- | --- | --- |
| **A · Effective policy** | Bind latest successful native realm and client mutations, actor, exact submitted digests, execution order, affected settings and per-node readbacks. Verify overrides, selector, event coverage, retention, mapper, realm denial and every human-client flag. | Prove password first and both choices on the same revision, TOTP policy and exact WebAuthn RP, origin and required UV. Record masked values as such. Any rebind requires fresh convergence and a new chain. |
| **B · Credential** | Bind the immutable subject to dated protected inventory and genuine credential events. Show both approved credentials before and after cleanup, with revocation evidence after cleanup. | For retained TOTP match the approved existing registration, provenance and unchanged reference. Do not invent a fresh enrollment event. For WebAuthn match `UPDATE_CREDENTIAL`, enrolled credential and actual assertion. |
| **C · Authentication** | Prove a clean profile with no prior SSO, actual password step, rendered console and exactly one successful native `LOGIN` and `CODE_TO_TOKEN` joined on realm, subject, `security-admin-console`, fresh session, nonempty code ID, exact redirect and UTC. Verify the signed ID and access tokens and their authentication method references (AMR) under the approved mapping. | TOTP requires attributable successful validation of the approved time-based credential in this transaction. Identity must define and prove the signal if native detail is insufficient. Never infer WebAuthn or UV from TOTP. WebAuthn requires the matched credential, exact origin and RP, user presence and UV on the assertion plus native credential and UV confirmation. Reject configuration-only AMR, ambiguity or contradictory claims. |
| **D · Privileged use** | From that original exchange prove one explicit `GET /admin/realms/master` per distinct verified backend. Each returns 200 with the expected realm ID, name and current bindings. Correlate each request, response, actual backend and UTC to C under the approved READ rule. | The original access token must authorize both reads for this method. No refresh, replacement even within the same session, cookie substitution, cache, redirect, retry, unrelated request or service identity. Exclude canary and bootstrap sessions. |
| **E · Classification** | Bind A–D, denials, phase, installation and image digests, policy, evidence rule, review references, times and node mapping into the immutable manifest. | Record either **password + TOTP under exception** or **password + verified WebAuthn with UV**. Label synthetic results as such. No AAL inference. |

Validate issuer and signatures, subject, client, audience and session according to token type. Require trusted linkage for any omitted lightweight claim and match exchange token ID to the issued identifier when provided. Prove original-token equality within the approved observation boundary. No human token export, shared fixture headers, token fingerprints or retained tokens. If token continuity or backend identity cannot be established safely, hold.

Record UTC milliseconds. Require enrollment and policy convergence before login, then login ≤ exchange ≤ each request ≤ its response, all before the earliest applicable expiry including the method evidence lifetime. For repeats require completed cleanup before login. Reject missing pages, duplicate events, uncertain clock order, reused sessions, stale bindings and unexplained drift. The old fixture’s 120-second observation cap establishes no live lifetime.

### Evidence custody

For every trial or attempt fix the expected cases, ordered operations, capture revision, route-to-node mapping, policy and comparison rules before observation. Record actual dispatches, refusals, effects, native user and admin coverage, custody and alert references, restoration times, cleanup and gaps, including partial failures. Use canonical ordered bytes and individual SHA-256 digests in a write-once manifest. Anchor its digest separately in the protected review record. Verify completeness and integrity independently. A hash cannot establish truthful capture.

Retain protected off-cluster exports through review for shared work. Keep synthetic evidence local. Keep private records outside Git in owner-only directories `0700` and files `0600`. Use allowlisted projections and opaque references. Exclude raw origins, identities, role-holder details, addresses, identifiers, session material, screenshots and logs from the handoff. Never capture secrets, codes, seeds, cookies or assertion material in receipts.

## Operational and security posture

### Separate targeted offline qualification

**Proposed future task for Sofia to scope after specialist and owner review. No task is commissioned here.** Require explicit offline authority, reviewed design and pinned cases, the new evidence rule and a fresh private destination before any implementation or exercise. Reuse unchanged findings by reference. Do not reopen P2, Record D or 4.41.

Use only the [pinned disposable topology](../../../../../eng/admin-exposure/keycloak-mfa.md#run-offline) with [cached image digests](../../../../../eng/staging-realm-rehearsal/lab.py#L18), two Keycloak **26.7.4** replicas, PostgreSQL **15.15**, synthetic private HTTPS, synthetic subjects, virtual WebAuthn and synthetic TOTP. Internal networks only, no published ports, pulls or real accounts. Simulate authority, time, both fences, custody and alerts locally. Separate setup and fault injection from recovery. Verify teardown. No real product compatibility, human assurance, native Kubernetes, shared custody, delivered alerts or hosted acceptance can follow.

The [old scenario](../../../../../eng/admin-exposure/mfa_scenario.py#L95) checks a cookie alternative and mandatory WebAuthn, [removes OTP](../../../../../eng/admin-exposure/mfa_scenario.py#L437) and [restores the CLI flag](../../../../../eng/admin-exposure/mfa_scenario.py#L622). The [recovery comparator](../../../../../eng/admin-exposure/mfa_recovery.py#L349) expects that earlier flag. None of those behaviors qualifies this design.

### Acceptance matrix on both replicas

The cases below use synthetic identities and simulated controls only. No shared fault injection. Apply the same outcome criteria to any future authorized human verification, subject to the separate shared evidence decisions.

| Case | Offline qualification |
| --- | --- |
| **Eligibility and switch** | Confirm cluster membership, pins, original flow digests, unchanged unrelated accounts and private TLS. Show the eligible account can select either method after password. Deny missing password, single-method availability, unknown or recreated subject, wrong path, stale SSO, conditional skips and unapproved bindings. Show a deputy, other administrator, zero-role user, service and other realm cannot inherit the exception. Prove actual pre-switch UV and restoration of any temporary override. A missing canary never waives UV. |
| **V1 · WebAuthn** | Fresh password then approved passkey. Require exact RP, validated origin, UV and user presence, console access and A–E with both 200s. Refuse wrong RP, absent UV and mismatched credential. |
| **V2 · TOTP** | In a different fresh session require password then valid TOTP, console access and its own A–E with both 200s. This replaces the old backup-key test prospectively. No WebAuthn challenge required on this branch. |
| **V3 · Neither validates** | Cancel without completing either method. Test password alone, invalid or expired TOTP and failed WebAuthn. Require `LOGIN_ERROR`, no new authenticated cookie, session or token and no console or API privilege. A valid chosen TOTP after password is a proposed success, never this denial case. |
| **V4 · Password grant and anonymous API** | Verify the realm deny binding and every human-usable client including CLI. Even a valid password and TOTP must yield 400 with no token on a password grant. Anonymous or rejected access to Admin REST yields 401. Prove denial after any repair. |
| **V5 · Authenticated without rights** | Independently prove a WebAuthn-authenticated zero-role `master` caller outside the exception has no effective administrative grants. Require console access denied, zero administrative operations and Admin REST 403. Separately require console denial and API 401/403 for an authenticated non-admin from a synthetic second realm. Anonymous denial cannot substitute. For a temporary caller, bind the last permitted check and immediate removal with 404 proof on both nodes. Account for the full lifecycle below. |
| **Cleanup and repeat** | Withhold Administrator session cleanup if any V1–V5 observation or either A–E chain is incomplete under the current binding. Retain the same profile A until then. Prove revocation, both factors retained and no old access. Repeat V1 and V2 with new sessions and full A–E, and reconfirm V3–V5. If a temporary caller must span both V5 checks, its approved lifetime must explicitly cover both. Verify deletion and 404 immediately after its last check, before closeout. No implicit reuse or recreation. |
| **V6 · Continuity** | Compare all approved synthetic completed journeys and exact issuers to baseline. Require unchanged realm set, unrelated realm and production-policy control digests, health and public admin and master closures. Include checks during recovery. Discovery or ping alone fails. |
| **V7 · Independent recovery** | Demonstrate the [full independent cycle](#independent-recovery-cycle) before preparation and after enforcement with both ordinary methods unavailable to the isolated client. Verify phase-specific repairs and containment separately using the [recovery criteria](#recovery-by-last-proven-state). |

**Reject false positives.** Independently vary method evidence, account, code, session, token continuity, node, binding, time, native coverage and manifest integrity. Withhold an audit link, a denial or a factor before cleanup and prove no cleanup occurs. Test expiry, withdrawal, lost fences, a missing alert, uncertain dispatch, partial cleanup and failed restoration. Simulate access loss without disrupting other clients. Keep fault cases separate from the successful sequence.

| Case | Additional evidence for shared acceptance |
| --- | --- |
| V5 | In addition to the verified zero-role `master` caller, require separate console and API denials for an approved authenticated non-admin `tache` caller. No change to `tache`. |
| V6 | Require 100% of actual owner-approved sign-ins to complete with their original issuers. A synthetic journey establishes no live continuity. |
| V7 | Require the native transport, sealed custody, service audit and acknowledged delivery findings from P6 and the authorized in-window proof. |

**Return gate.** Require a new private receipt with case-by-case expected and observed results, each node, both methods, A–E, V1–V7, recovery by phase, negative controls, timings, evidence limits and teardown. No partial credit for missing or ambiguous observations. Require independent technical review and explicit Administrator and Identity owner acceptance within the new offline scope before either 4.43 or 4.44 can rely on it. Even a complete offline result leaves operational HOLD intact.

## Rollout and risks

### Plan §3 · Prerequisites and authority

All prospective steps below describe acceptance conditions only. Use existing authorized records first. For any gap require separate private Administrator authority naming the person, purpose, exact target and path, permitted acts, UTC limits, destination and stops **before** collecting evidence or taking action. Date every reference, specify expiry and invalidating changes, and reject missing, stale, conflicting or unverified inputs for current use.

Under §3.2 the Administrator owns the decision and risk. The human operator executes only the approved list. Identity owns policy and classification. The witness or reviewer compares evidence. Record the recovery custodian, rollback owner and containment owner separately. Name the DBA and restore owner, change owner, audit owner and each application owner. Record availability, validity, independence and any overlap privately, including any Administrator/operator overlap. The earlier Network role carries no new mandate. Apart from the Administrator’s recorded role, assignments remain to be confirmed. Registry Operations stays separate.

| Gate and accountable owner | Evidence gap and stop condition |
| --- | --- |
| **P1 · Administrator and Identity** | The Administrator approved design work only. P1 remains open. Resolve D1–D3, private RP, validity, classification and qualification first. Finalize only against P3 in 4.45. Freeze exact flow, policy, clients, rights per state, change and recovery bytes with SHA-256 digests, stop triggers and targets. Uncovered operation or drift blocks P1. |
| **P2 · Maintainer** | Credit only the [accepted rehearsal and supplement](#evidence-preserved-under-plan-1-and-10). Require the separate qualification as an additional input. |
| **P3 · Administrator, Identity and DBA** | Historical comparison `370aef56f5fff214` and P8 cannot establish current state. Require one dated read-only baseline. Compare both healthy Keycloak 26.7.4 replicas against the qualified image digest and loaded provider inventory by digest. Verify both PostgreSQL 15.15 instances, topology, health and zero lag. Unqualified differences block reliance. Include effective direct, group, inherited, composite and service rights, clients and grants, sessions, flows, overrides, mapper, audit filters, exports and retention. Freeze realm set, `tache`, production authorization and public closures. No staging lookup. Refuse drift. |
| **P6 · Custodian and Administrator** | Local simulations only. Require independent encrypted custody, verified native TLS, Identity’s minimum permissions for each intermediate state, separate service audit decision and acknowledged alerts. No inherited fixture role. Missing authority, coverage or delivery blocks change. Reserve the full attempt rehearsal for Phase 1. |
| **P7 · Administrator, Identity, audit and application owners** | Require approved human READ evidence per method, immutable archive, complete bounded exports and both node identities. Prefer an existing verified zero-role caller. A temporary caller needs bounded creation, authentication, deletion and absence proof. Freeze every approved application journey and issuer. Obtain owner records for excluded systems or hold the gap. |
| **P4 · DBA and recovery owner** | Only after both reviews agree. Prior points expired and `6c5e865e676deaee` lacks the WAL boundary. Require a fresh encrypted immutable off-node backup, distinct writer and read-only recovery access, verified isolated replay through the source boundary, configuration and denylist parity, readiness, discovery and cleanup. Counts or post-promotion position alone fail. |
| **P5 · Change owner** | Only after P4 and as late as practical. `d07c21e6742befdd` records closed attempts. Require two active [AttemptStore](../../../../../docs/contracts/attempt-store-v1.md#transitions) shared-infrastructure attempts, staging and production, matching current heads, revisions, holders and epochs, distinct attempts and fences, no stops and valid deadlines. Neither historical receipts nor an alternate lock qualify. |
| **P8 · Administrator** | Complete as historical reconciliation. At P9 verify the archived reference and failed check 3 only. The cutoff ends evidentiary reuse, without undoing archival completion. Require current authority and P3/P7 proof independently. Missing current proof means HOLD. |
| **P9 · Administrator alone** | Absent. After P1–P8, accepted new evidence, separate READ and D3 decisions, reconciled write list and exclusions, require a separate detached signature on the exact private decision for one attempt. Verify against the pinned Administrator identity before handoff and again at entry. No blanket, inferred or self-renewing approval. |

### Plan §§4–6 and 9 · Order of a future authorized attempt

**Time and fencing.** Bind exact UTC start and exclusive end. The plan recommends 90 minutes and caps the attempt at 120 minutes. End strictly before the earliest applicable expiry including policy, roles, TLS, recovery point and both attempt deadlines. Preserve any shorter shared workflow limits. Reserve time for detection, restoration, verification, withdrawal, reseal and closeout before starting or continuing. No renewal or reset. Recheck authority, phase, remaining time, current holders, revisions, epochs, both effective fences and zero stops before and throughout every covered write, including recovery. A preflight snapshot alone is insufficient. Lost authority or either fence forbids even rollback.

| Phase | Required exit and failure boundary |
| --- | --- |
| **0 · Entry** | Verify exact decision, D3 arrangement, baseline, health, evidence capture, pre-change completed journeys, exclusions and safe phase targets. Identity must resolve how a compliant, bounded preparation session can exist before enrollment. P8 supplies no such authority. No password-only or exceptional TOTP-only bootstrap. Require the realm and every human client already closed to Direct Grant on both nodes. An open or uncertain path blocks entry. Any needed prior closure requires separate owner scope and qualification. |
| **1 · Recovery first** | Complete the independent cycle below before policy preparation or enrollment. Reconcile any custody or service changes even if the flow is untouched. |
| **2 · Prepare** | Preserve the exact authorized profile A under its original limits, isolated from verification. Keep original flows intact. Require effective realm denial and every human client’s `directAccessGrantsEnabled=false` before relying on the candidate. Never enable a grant for testing. Prepare only reviewed copies and settings. Confirm retained TOTP. Limit non-default WebAuthn registration to the named human on private HTTPS. Verify registration, inventory, native event and actual fresh assertion with UV **before switching**. |
| **2 · Canary decision** | Only an already enabled and separately covered `account-console` override may be used. Prove subject isolation, then restore and verify the exact prior override on both nodes. Without it, require a separately qualified existing private path to the same actual pre-switch assertion. Otherwise stop. No switch-first overlap, new client, re-enable, registration-only proof or fixture substitution. |
| **3 · Enforce** | Require both options and a proven independent fallback for repair. Verify copied browser policy, realm Direct Grant deny binding, CLI and all other human-client flags, affected overrides, native mutations and convergence on both nodes. Maintain grant closure at every intermediate state. No unrelated policy change. |
| **4 · Verify and clean up** | Apply the [matrix](#acceptance-matrix-on-both-replicas) under this binding. Keep profile A open until V1–V5 and all method-specific A–E chains pass. Never use profile A as fresh evidence or to bypass verification. Then close profile A and revoke old Administrator sessions, including pre-cleanup test sessions. Prove stale cookies, refresh, old bearer and offline access cannot authorize use on either node. Keep the approved TOTP and passkey intact. Repeat both methods and denials. Verify removal of any temporary caller immediately after its final authorized V5 check with 404 on both nodes. Freeze the verified working two-choice policy on both nodes before V6–V7. Recheck final digests at closeout. |
| **5 · Close** | Confirm final health, access, unrelated controls, audit, withdrawal, temporary resource cleanup and both attempt releases. Reconcile failures, stops and any acquired attempts under their own authority. Preserve the manifest and require D3 review as applicable before acceptance. Deliver one protected change record for separate subsequent decisions. |

### Independent recovery cycle

The custodian must prove that sealed recovery works when the isolated client has **no access to either TOTP or the WebAuthn passkey**. Exclude ordinary passwords, devices, vaults, workstation, browser sessions, routine Kubernetes configuration, Direct Grant, LAN DNS, private proxy, public OIDC and Rancher dependencies. Preserve other clients. Account separately for the existing `hexalith-recovery` service and native Kubernetes recovery access, protected offline with dedicated unseal protection and an age-encrypted seal outside normal home, vaults, shells, CI and Git.

Require the named human’s control of any exceptional use, verified native Kubernetes transport and backend TLS trust to the intended nodes. A service-only `client_credentials` exchange must never issue human authority. Identity must prove the minimum effective reads and repairs by phase, including realm, client, flow, required action, withdrawal and rotation. No broad fixture administrator role, automated master authority or new privilege. Inability to reconcile the service with AD-6 Administration blocks P6.

1. Verify seal integrity and a distinct unseal acknowledgment. Require independently timestamped receipts for successful and refused use (`CLIENT_LOGIN`, `CLIENT_LOGIN_ERROR`) and administrative action (`ADMIN_EVENT`). Bind source, destination, delivery and acknowledgment within an owner-approved latency limit. A local notice is insufficient for live delivery.
2. Prove the scoped service reads and effective repair rights under the recovery READ decision. Require expected valid and refused outcomes. No live fault or evidence-only write.
3. Prove withdrawal of all issued service sessions and tokens independently of rotation. Prove issued service tokens worked before the cutoff and return 401 on both replicas afterward. Rotate under separate covered authority. Prove retired secret 401 and replacement 200 with a permitted read per replica. Withdraw rotation and probe tokens too, verify their rejection, reseal, reconcile seal references and verify transport and temporary material cleanup.
4. Require the same controls after enforcement and after any recovery use. An uncertain cutoff, lost rotation response, missing receipt or failed reseal blocks progress. Never retry an uncertain operation.

### Recovery by last proven state

These proposed limits replace the **assumptions** behind §§7–9 only if adopted. A possible write counts as a change. Compare actual state to the last independently verified snapshot and approved fault scope. Freeze on uncertainty. The old browser binding, open grant flags and revoked sessions are never general rollback targets.

| Last proven state or trigger | Only permissible disposition under current, separately verified authority |
| --- | --- |
| **Tier 0 · Before any effect** | Missing gate or drift stops dispatch. Require equal before/after digests and zero mutations. Reconcile separately any custody effects. |
| **Service use or partial preparation** | Preserve actual service, registration, flow, mapper, override and required-action state. Only a specifically qualified forward repair of a known delta is eligible. No automatic deletion or reversal. Unknown outcome, missing safe target or incomplete evidence goes to Tier 2. |
| **Tier 1 · Switch before cleanup** | For a known covered fault, restore only the prequalified prepared target for that phase with both approved methods, scoped enforcement and closed grants. Require prior proof that the target can serve both methods. A password-plus-TOTP-only baseline, a CLI flag restored to true or a mere change of flow name fails. No such safe target is established yet. |
| **Cleanup begun but unverified** | Closing profile A or revoking a session is irreversible. Partial cleanup, uncertain revocation or a failed repeat before the working state is proven requires Tier 2. Never recreate sessions, remove TOTP or reconstruct credentials. |
| **Tier 1 · Verified after cleanup** | Repair only the qualified fault against the frozen working two-choice policy using independent recovery. Preserve approved credentials, revocations, original flows and closed grants. Profile A is closed. This target becomes eligible only after fresh repeats, denials, caller cleanup and the two-node policy freeze. |
| **Tier 2 · Containment** | Freeze writes immediately on lost authority or fence, stop, expiry, unresolved disagreement, lockout without proven recovery, unauthorized access, exposure, unrelated drift, missing evidence, uncertain effect, timeout or failed repair. Preserve evidence and public closures. Escalate to Administrator and containment owner. Even private-route withdrawal requires separate authority. |

**Tier 1 acceptance is strictly under 300 seconds** from first failure detection through the last confirmation on both nodes. Include detection evidence, service-only restoration, effective policy and grant comparisons, fresh access by both methods with A–E, denials and continuity. Count clock uncertainty. A successful write or a single node cannot stop the clock. Track withdrawal, rotation, reseal and cleanup through separate completion within authority. No blind retry, database rewind, automatic restore, realm deletion or reimport. Containment never proves restoration. Even successful repair leaves the failed attempt on HOLD.

### §11 incompatibilities for a future decision owner

**Do not populate, edit or sign the form.** This comparison grants no writes. A later owner-reviewed decision instrument must reconcile every field and the closed list before P9 can be considered.

| Existing fields | Conflict or missing coverage |
| --- | --- |
| Heading, A and B | The blanket phishing-resistance label, hardware count, AAL choices, follow-up date, mandatory-WebAuthn or passwordless choices, fixed flow name and switch-first fallback cannot express this proposal. Bind the private exception, scoped selector, both factors, pre-switch method, withdrawal, D3 reference, V5 caller and two READ decisions. |
| C and G | Keep P2 and P8 within scope. Add the separate qualification and full P6/P7 evidence. C’s “P9” checkbox means exclusions only. §3’s P9 requires a distinct signed attempt. G’s recovery-before-switch and blanket rollback wording misses recovery before preparation and mandatory freezes. Separate policy risk from D3 risk. |
| D items 1–3 | Enumerate exact required-action enablement, assignment and clearance, enrollment, policy, flow copies and executions, selector, realm bindings, all human client flags, overrides including canary restoration, mapper and event changes. Bind expected before/after state and recovery rights for every partial step. |
| D items 4–7 | Cover service withdrawal, each rotation and reseal, replacement probes and their withdrawal, stale-session revocation **without OTP deletion**, temporary caller lifecycle, exact phase repairs and containment limits. Reject any restoration of password grants. No blanket authority for a route change. |
| D timing, E and F | Bind both attempt deadlines, the UTC interval, recovery reserve, accountability, overlapping roles, change, audit and application owners and separate containment responsibility. Retain every exclusion. Missing scope, permission, digest or field means HOLD. |

For every proposed operation require the actor, resource, exact allowed change, precondition, effective permission, evidence, readback, failure boundary and phase-specific recovery digest. Finalize against P3 only. Any missing capability requiring an infrastructure, provider, alerting or route change returns to its owner for a separate decision.

## Cost and effort

No hardware purchase, new service or procurement date is proposed. The proposed offline count covers only the successful path. Denials, restoration and independent evidence review add work. The main work is proving isolation and actual TOTP use, two independent audit decisions, trustworthy node attribution, delivery and timed repairs. Identity and audit must establish feasibility before the change owner can budget a window.

## Open questions

- **Administrator and Identity, at 4.42.** Can the actual flow isolate this account, enforce expiry and withdrawal and safely reach the first enrollment without using the failed sign-in path?
- **Identity and audit, before qualification.** What will distinguish a TOTP validation from a configured label, and what evidence will prove each human and recovery read in the fixture?
- **Recovery and change owners, before 4.45.** Which exact phase targets and permissions can restore both methods within the limit while preserving all denials?

### Handoff to Sofia

All entries remain **HOLD**. Apply these criteria prospectively after specialist, Administrator and Identity review. Preserve existing ticket states, dependencies and historical outcomes. Resolve conflicts in a separate REPLAN. This draft assigns no ticket number, changes no board edge and completes no story.

| Review | Acceptance criteria or gap to return |
| --- | --- |
| [4.42 · Decisions](../tickets/story-prepare-the-administrator-key-and-witness-decisions-offline.md) | Administrator and Identity formalize or refuse the exception, including enforceable scope, D1 evidence, D2 paths, risk, policy interval, withdrawal and bootstrap. Account for all roles, D3 status and missing P inputs. A second reader checks the limits of each claimed approval. Record unresolved items privately. |
| [Separate qualification](#separate-targeted-offline-qualification) | Define separately after owner review and before implementation. Require approved evidence rules, the complete matrix, phase-specific timed evidence, a new immutable receipt, independent review and owner acceptance. Make both reviewed amendment and accepted qualification explicit prerequisites for **each** of 4.43 and 4.44. |
| [4.43 · Recovery](../tickets/story-qualify-independent-recovery-custody-and-alert-delivery.md) and [4.44 · Baseline and audit](../tickets/story-verify-the-keycloak-baseline-and-live-audit-method.md) | Separate scopes in parallel. Custodian supplies P6, including service READ and acknowledged delivery. Identity, DBA, audit and application owners supply P3/P7, including human READ by method, negative caller and completed journeys. Neither track supplies the other. |
| [4.45 · One decision](../tickets/story-decide-whether-to-authorize-one-administrator-mfa-change.md) | Match P6 rights to P3 for every state. Freeze P1, reconcile §11, P2, P8, D3 and both reviews. Only then consider separately authorized P4 followed by P5. Preserve predecessors 4.0 and 4.7. Reject each missing gate independently. Administrator alone may later decide P9. |
| [4.46 · Change and closeout](../tickets/story-apply-and-verify-the-authorized-administrator-mfa-change.md) | Require active verified authority and named humans throughout. Apply Phases 0–5, including both fresh post-cleanup chains and V6–V7. Reject partial outcomes. Supply one protected change section with UTC, approvals, effects, denials, recovery, cleanup, gaps and review. Require successful closeout before later acceptance. |

### Downstream acceptance and inventory

| Review | Acceptance criteria or gap to return |
| --- | --- |
| [Backlog 2 · REQ-10](../../../../backlog/story-restrict-keycloak-https-administration-to-the-main-lan.md#requirements) | **Failed historically.** Only after formal adoption align the requirement, joint verification and [LAN evidence guide](../../../../../eng/admin-exposure/keycloak-https.md#evidence-for-story-434). For this account require proof that each fresh password-plus-selected-method session opens administration on the intended installation. Distinguish TOTP by exception from verified WebAuthn. Keep the existing default elsewhere. |
| [Backlog 2 · REQ-11–15](../../../../backlog/story-restrict-keycloak-https-administration-to-the-main-lan.md#verification) | **Open.** Preserve two independent console and API denials for missing valid MFA (V3/V4) and authenticated lack of rights (V5). Require completed sign-ins, actual independent recovery, containment if triggered and a single authenticated redacted receipt. Network still owns normal wired and Wi-Fi DNS, trust, redirects and guest, VPN and Internet exclusions. Keep route-change evidence distinct. No backdating. |
| [4.34 · Check 3](../tickets/story-inventory-the-existing-keycloak-server-for-staging.md#after-a-route-match) | Preserve failure, original 4.2 prerequisite and explicit block. Reconcile the criterion and any [future read mandate](../tickets/story-inventory-the-existing-keycloak-server-for-staging-result.md#administrator-decision-request) before relying on the exception. Require [fresh aligned checks 1–4](../staging-sequence.md#post-remediation-acceptance) on the same target, policy and valid interval without drift. After a separate Administrator decision, reuse aligned 4.46 post-cleanup proof once for checks 1–3 with TLS, both methods and denials. Missing observations need separate authority. Verify remaining owner evidence. Administrator decides inventory and LAN acceptance separately. |
| [4.35 · Handoff](../tickets/story-create-a-closed-staging-realm-on-shared-keycloak-result.md) | The [bootstrap contract](../../../../../docs/contracts/staging-realm-bootstrap.md#before-the-first-write) and [26.7.4 decision packet](../../../../../docs/implementation/story-4-35-keycloak-26-7-4.md) still require phishing-resistant MFA. Require a distinct owner determination on that condition and the human read and bootstrap mandate. No automatic TOTP or D3 carryover. Preserve the 201-test disposable sign-off, separate human rehearsal and witness, shared classification, effective rights, generated master delta limits, both locks, recovery and independent authority. Only the staging-only manager may apply the later contract forward. |

**Inventory boundary.** Keep [remaining owner evidence](../staging-sequence.md#remaining-owner-evidence) open for issuer mapping, tenant and callback ownership, providers, exchange, registrar, export and retention. Keep the change ledger separate from the later read ledger, including zero reads when using records. Check 4 belongs only to 4.34, outside the MFA window. If subsequently needed, require checks 1–3, existing authorized session, same-session control and current complete visibility including disabled realms. Only if the lookup alone is missing may a [separate bounded decision](../tickets/story-inventory-the-existing-keycloak-server-for-staging.md#only-if-the-lookup-record-is-missing) cover one exact-name GET. No inventory refresh, master inspection, retry or inferred absence. Stop on conflict or uncertainty. The Administrator must record a decision against each original 4.34 criterion. Supply the authenticated inventory to 4.35 and 4.39 only after acceptance. Include a separate dated Zot verdict even when held. Neither recipient gains execution authority.

### Preserved holds

No implementation, rerun, lab, live access, contact, credentials, custody, signature, notification, lock, registry operation, publication, deployment or GO. Preserve `tache`, unrelated applications, public closures, routes, certificates, images and DNS. Keep 4.35 shared creation, 4.38 registration, 4.39 integration, 4.19 hosted acceptance, 4.14 Stage 1 and dependent work held. No staging lookup in the MFA window, Zot tests or Tenants operations. Keep `hexalith-tenants-api-backfill` disabled and the Tenants 8.2.0 API build request withheld. Preserve [Tenants #8 → #5 → #6 → #7 and the independent Registry Operations 2B records review](../staging-sequence.md#tenants-backlog-8-zot-identity).
