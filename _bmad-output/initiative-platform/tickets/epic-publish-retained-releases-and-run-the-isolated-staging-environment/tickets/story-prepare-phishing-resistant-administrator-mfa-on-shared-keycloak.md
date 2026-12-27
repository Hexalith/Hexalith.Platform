---
id: 41
type: story
title: "Prepare phishing-resistant Administrator MFA on shared Keycloak"
parent: epic-publish-retained-releases-and-run-the-isolated-staging-environment
covers: [R3, R15, R34]
invariants: [C1, C2, C3]
context:
  - docs/decisions/decision-record-s434-administrator-mfa-record-d.md
  - _bmad-output/initiative-platform/decision-record-s434-administrator-mfa-record-d-result.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-inventory-the-existing-keycloak-server-for-staging.md
  - _bmad-output/backlog/story-restrict-keycloak-https-administration-to-the-main-lan.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/plan-s434-administrator-mfa-execution-and-recovery-result.md
  - eng/admin-exposure/keycloak-mfa.md
  - _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
after: [2]
refined: true
hitl: true
risk: high
operational_status: HOLD
live_authority_granted: false
---

# Prepare phishing-resistant Administrator MFA on shared Keycloak

## Description

Prepare the shared Keycloak `master` change **offline only**. Test whether the sole operator can recover after removing old sessions and one-time passwords (OTP). Show what evidence links the privileged read to the same fresh, phishing-resistant sign-in. The Administrator reviews the evidence and decides any exceptions. All live activity stays on **HOLD**.

**Done for this story** means the existing isolated lab covers the missing failure cases below, the runbook describes the measured recovery boundary, and a redacted decision packet distinguishes proven results from owner gaps. A demonstrated safe stop is a valid test result. It cannot count as successful restoration or release a failed prerequisite.

## Starting evidence

- **[Signed finding](../staging-sequence.md#signed-administrator-reply) · `e7deffa7`, 27 December 2026.** The verified, privately archived reply satisfies Winston’s P8. It supersedes the missing-copy request and unresolved lookup in §§1, 3 and 10. Checks 1 (private HTTPS), 2 (TLS) and 4 (authenticated absence of `hexalith-staging` with same-session control) passed for that observation. Check 3 failed. The recorded policy and account had password and time-based OTP (TOTP) only, with no WebAuthn credential. Retire the browser review. Do not repeat the signature check, route or trust verification, or realm lookup.
- **[Rehearsal receipt](../plan-s434-administrator-mfa-execution-and-recovery-result.md) · `a8d8eb10`.** Retain 239 passing tests and the completed two-node Keycloak 26.7.4 / PostgreSQL 15.15 run. It exited 1 after cleanup. **That run failed Record D.** Records A–C cover bindings, credentials and fresh login. E is a private lab digest only. V1–V5 cover virtual keys, user verification (UV), console and API outcomes. V6 covers synthetic continuity only. V7 used verified backend TLS on 8443 with 8080 refused. P6 captured simulated unseal and recovery events in a local outbox only.
- **Rollback limit.** Recovery alone restored access in 9.411 seconds **with TOTP intact**. A separate trial proved fresh WebAuthn login after revocation and OTP removal. Neither proves recovery after that removal. Reuse unchanged results by reference. Run only new cases and checks affected by changes.

## Requirements

- **R3 — Isolation.** The maintainer shall restrict rehearsal to the pinned, disposable two-node fixture with synthetic identities, local images, internal networks and no published ports.
- **R34 — Recovery first.** Before the first simulated policy write, the operator shall prove independent recovery under the first verification row.
- **R3 — Stop.** IF a recovery prerequisite, authority, fence or validity check fails before mutation, THEN the rehearsal shall report Tier 0 HOLD with zero change to the baseline.
- **R15 — Lockout prevention.** The operator shall keep the original browser and grant flows untouched as rollback targets.
- **R15 — Switch.** IF independent recovery or the pre-switch UV assertion is unproven, THEN the operator shall withhold enforcement.
- **R15 — Session overlap.** The operator shall retain authenticated profile A until fresh profile B and the denial checks pass (V1–V5).
- **R15 — Enforcement.** The candidate policy shall require WebAuthn with UV at the exact HTTPS relying party (RP) for every fresh human administrator login.
- **R15 — API.** The candidate policy shall close Direct Grant for every human-usable master client including `admin-cli`.
- **R15 — Cleanup.** IF V1–V5 or the required audit proof is incomplete, THEN the operator shall withhold session revocation and OTP removal from the proposed change.
- **R34 — Late failure.** WHEN ordinary sign-in fails after simulated cleanup, the operator shall measure independent restoration against the Tier 1 criteria below.
- **R3 — Rollback.** IF sign-in, audit or replica checks fail after a change, THEN the rehearsal shall end on HOLD after verified rollback or containment.
- **R3 — Containment.** IF recovery fails, privileges expand unexpectedly or unrelated state drifts, THEN the operator shall demonstrate Tier 2 containment.
- **R15 — Audit.** IF the evidence cannot attribute the authenticated read to the verified administrator session under the approved rule, THEN the verifier shall keep Record D and P2 on HOLD.
- **R34 — Handoff.** The maintainer shall deliver one redacted offline decision packet mapping P1–P9, Records A–E and V1–V7 to their results, evidence references, limitations and accountable owners.

## Verification

| Case | Input | Required observation |
| --- | --- | --- |
| R34 · Independent recovery, V7 | Isolate the recovery client from human factors, sessions, ordinary workstation access, browser and Direct Grant flows, LAN DNS, private proxy, public OIDC and Rancher. Model native Kubernetes access with the existing loopback fixture. | Use only synthetic `hexalith-recovery` client credentials for restoration. Record the fixture admin role separately from any real permission assessment. Other clients remain available. Match simulated unseal, use, failed use and administrative action to local audit and alert receipts within one minute. After use verify withdrawal, rotation, retired secret 401 and replacement 200 on **both** nodes, simulated reseal and cleanup. Distinguish token withdrawal from secret rotation. |
| R3 · Tier 0 | Omit a recovery proof or alert, expire the window, or lose one fence independently. | No enforcement. Compare unchanged state and name the missing gate. Record a partial preparation write as a change requiring recovery. |
| R15 · V1–V5 | Reuse the canary and clean-profile results. Check the switch order with synthetic inputs including a missing pre-switch assertion. | Missing proof stops the switch. Otherwise preserve A until B proves fresh access. Distinct primary and backup UV sign-ins, console access and same-session master reads 200 on both nodes. No OTP alternative or new session after cancellation. Password plus TOTP grant denied 400, anonymous API 401. Authenticated zero-role master caller denied console and API 403, cross-realm caller 401/403, temporary user absent 404. Any mismatch blocks cleanup. |
| R3 · Tier 1 before cleanup | Model a partial switch or missing audit proof while OTP remains. Reuse the timed rollback result. | Under valid authority and both fences, use A or independent recovery to restore the captured baseline in under five minutes. Compare both nodes, original flows, policy and client flags. Confirm fresh access and unchanged unrelated state. A failed check escalates to Tier 2. |
| R34 · Tier 1 after cleanup, V6–V7 | In a separate synthetic case freeze the working WebAuthn state after session and OTP removal. Break the fixture RP as in the earlier trial. Exclude profile A, bootstrap authority and deleted factors from recovery. | Test restoration to that frozen state using recovery alone. Measure **under five minutes** from failure detection through confirmation on both nodes. Match RP, flows and client flags. Require fresh UV sign-in and privileged reads. Deny password-only console access and Direct Grant on each node. Compare unrelated realm, issuer, public closures and application controls. A rebind alone fails. Record elapsed time and rotation. Escalate any failure to Tier 2. |
| R3 · Tier 2 | Simulate unavailable recovery, timeout, unresolved replica disagreement, unexpected access or loss of authority or fences after mutation. | Freeze writes immediately, preserve evidence and public closures, and escalate to the named containment owner. If exposure is suspected, identify only the private route for separately authorized withdrawal. No blind retry, database rewind, automatic restore, realm deletion or reimport. |
| R15 · Record D | Apply the [approved offline rule](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#revised-acceptance-criteria) to fresh primary, backup and post-cleanup console sign-ins. Retain the original failed receipt and synthetic READ controls. | Match the frozen flow, enrolled WebAuthn credential, UV, unique LOGIN and CODE_TO_TOKEN, and both AMR claims. Verify the original access token on each actual GET to `/admin/realms/master` and a matching 200 realm response on each distinct replica. A native READ may be absent. Reject conflicting events, ambiguous attribution, substituted tokens, stale bindings and incomplete pairs. No witness PUT. Require a new independently reviewed receipt. |
| R34 · Review | As a negative test, present the packet with P8 complete, D missing and one unconfirmed operational prerequisite. | Show P2 blocked, the specific owner actions and **HOLD**. Separate local proof from physical keys, assurance classification, live transport, custody, alert delivery and completed public application sign-ins. |

Verify: From the redacted receipt, the Administrator can identify exactly which access path remained after cleanup, how long recovery took, what changed on each node and why enforcement is withheld. Require a separate result for containment if safe restoration is unproven.

## Administrator decisions

**Decision: 2026-12-27.** The requester approved Story 4.41 for offline preparation. Use D1 A (two hardware keys) and D2 A (password plus mandatory WebAuthn with Direct Grant closed) as the rehearsal design, using virtual keys only. For D3, prefer a distinct human witness. The sole-operator alternative requires a separate signed exception.

**Record D decision · 27 December 2026.** The Administrator approved [session-bound GET receipts](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md) for the pinned offline rehearsal only. Use [Amelia’s handoff](../../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#implementation-handoff-for-amelia). Retain the native audit trail for mutations. The Administrator [accepted the reviewed P2 rehearsal](../../../decision-record-s434-administrator-mfa-record-d-result.md#administrator-acceptance) on 27 December 2026. Record D is closed for that run. Keep post-cleanup recovery and containment open. Story 4.34 remains on HOLD.

The options below follow §§2, 4–8 and 11 of Winston’s [execution and recovery plan](../plan-s434-administrator-mfa-execution-and-recovery.md). Witness appointment, recovery arrangements, live audit evidence and execution remain pending. **HOLD** applies to all shared access, enrollment, changes and deployment.

| Decision | Recommended option | Alternative or stop |
| --- | --- | --- |
| D1 · Factors | **A** — two distinct non-exportable hardware FIDO2 keys with UV required, one daily and one sealed backup. Confirm count, approved models, exact private RP and policy privately. | **B** — synced passkey only if hardware is unavailable, the password is in separate custody, and the Administrator signs the AAL2 residual risk and a hardware follow-up date. Treat AAL3 as a target subject to [assurance requirements](https://pages.nist.gov/800-63-4/sp800-63b.html), never a lab result. |
| D2 · Browser and API | **A** — password plus mandatory WebAuthn in a copied flow. Disable OTP fallback and conditional skips. Deny Direct Grant at realm and client level. Preserve independent service recovery. | **B** — passwordless only by explicit selection after proving resident credentials and required UV on the intended browser and key. Keep API closure in either case. |
| D3 · Witness | **A** if a distinct trusted human is available. For a sole operator, Winston recommends **B** only by a separately signed exception with deterministic capture, immutable SHA-256 manifests, offline technical review and explicit residual-risk acceptance. | Codex can review records offline but cannot sign as a human. The earlier records-only exception grants no execution waiver. Without an approved witness model, HOLD. |
| Recovery and switch | Name the custodian and rollback owner. Require sealed offline recovery, independently acknowledged unseal and use alerts, verified privileges and a proven post-cleanup path. Approve a distinct rollback target for each phase before any future change. Prefer an account-console canary only if already enabled. Restore its original override. | Decide explicitly on profile A/B overlap if the canary is unavailable. Require pre-switch proof or HOLD. No enabling a disabled client or adding a test client. |
| Audit and negative caller | Use the approved Record D rule for P2 only. Prefer an existing verified zero-role master caller for V5. | Require separate approval of any live capture method and replica attribution. A temporary caller requires explicit scope, deletion proof and separate cross-realm denial. Freeze the application list and private audit destination with their owners. |

### Separate execution decision

Keep **HOLD** even when the offline work is complete. A later private decision must cover all of the following.

- **P1–P3 · Administrator and Identity owner.** Bind approved decisions, policy and exact operation digests, accepted P2 evidence and current per-replica images, health, administrators, clients, effective flows, audit settings and unrelated-state baselines.
- **P4–P5 · DBA and change owner.** Require a fresh encrypted off-node recovery point with isolated restore through the required WAL boundary. Require active shared-infrastructure attempts, holders, epochs and distinct fences for staging and production with no active stops. The expired restore and closed locks cannot qualify.
- **P6–P7 · Custodian and application owners.** Require actual native transport, encrypted offline custody independent of the human vault, acknowledged unseal and use alerts, and private evidence retention. Freeze the completed sign-in baseline before any change. Compare completed sign-ins and issuers afterward. Discovery alone cannot pass.
- **P8–P9 · Administrator.** Credit the archived response. Retain both the §11 exclusions and the §3 signed GO requirement. Bind the named operator, witness, recovery and containment owners, reviewed writes, rollback limits and exact UTC window to a new decision with a detached Administrator signature. Winston proposes 90 minutes, maximum 120, ending strictly before all expiries with no extension. No window is granted.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. C3 — PRD non-functional guarantees.
- No live reads, sign-in, enrollment, custody access, external notifications, configuration, deployment or publication. Preserve `tache`, public closures, DNS, routes, certificates and images. Keep 4.35 realm creation, 4.38 registration, 4.39 exporter integration, 4.14 Stage 1 and deployment on HOLD. No staging lookup, Zot tests or Tenants operations. Keep `hexalith-tenants-api-backfill` disabled and the Tenants 8.2.0 API build request withheld. [Registry Operations 2B](../staging-sequence.md#tenants-backlog-8-zot-identity) remains independent.
- [Inventory 4.34](story-inventory-the-existing-keycloak-server-for-staging.md#after-a-route-match) and [Backlog 2](../../../../backlog/story-restrict-keycloak-https-administration-to-the-main-lan.md#requirements) stay blocked. REQ-10 failed. REQ-11–15 retain their own denial, continuity, recovery, containment and receipt obligations. LAN pilots and exclusions stay with Backlog 2.
- Reuse of the signed observation ends at 2027-01-03 00:00 UTC or earlier on route, certificate, flow, mapper or image change. After remediation require separately authorized, fresh aligned evidence for checks 1–4, including a policy-qualified sign-in by the named human after cleanup and both denial cases. Keep any name lookup outside the MFA window. Return one authenticated private receipt to both owners. Enrollment alone cannot pass check 3.
- Keep raw records, origins, identifiers, session material and secrets outside Git in owner-only custody (0700 directories, 0600 files). Share only redacted findings and references.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Architecture — [AD-6, identity realms](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#ad-6--environment-specific-identity-realms-adopted-amended)
- Planning input — Winston’s local `plan-s434-administrator-mfa-execution-and-recovery.md` beside the [recorded result](../plan-s434-administrator-mfa-execution-and-recovery-result.md). This ticket carries the implementation criteria independently of that local file.
- Offline procedure — [Administrator MFA rehearsal and recovery alerts](../../../../../eng/admin-exposure/keycloak-mfa.md)

## Notes

- Reuse the existing `eng/admin-exposure/` files — `keycloak_mfa_lab.py`, `mfa_scenario.py`, `keycloak-lab/mfa.cjs`, `keycloak-lab/loopback.py`, `recovery_watcher.py` and `test_keycloak_mfa.py`. Preserve the original receipt. Use `run-with-temp` for disposable work and a fresh private output outside the checkout.
- High risk because a failed switch can lock out the sole Administrator across environments. Additional review — have the reviewer compare the proposed write list with the rollback permissions for every intermediate state.
