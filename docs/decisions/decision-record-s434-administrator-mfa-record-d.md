---
title: "Story 4.34 · Proving an Administrator read after WebAuthn sign-in"
template: decision-record
version: 1.4.0
category: decisions
status: final
decision_status: accepted
decision_date: "2026-12-27"
decision_authority: Administrator
decision_scope: "Story 4.41 offline rehearsal only"
approved_proposal_sha256: "72acd2b86f40414704c7b5616daa39768a5fe34a3dd09bb266b8accdd42ba0a7"
operational_status: HOLD
live_authority_granted: false
created: "2026-12-27"
updated: "2026-12-27"
implementation_revision: a8d8eb107ede5472d99c1eb2be3da136f6c16d92
sources:
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/plan-s434-administrator-mfa-execution-and-recovery.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/plan-s434-administrator-mfa-execution-and-recovery-result.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-inventory-the-existing-keycloak-server-for-staging.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md
  - _bmad-output/backlog/story-restrict-keycloak-https-administration-to-the-main-lan.md
  - _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
  - eng/admin-exposure/keycloak-mfa.md
  - eng/admin-exposure/keycloak-lab/mfa.cjs
  - eng/admin-exposure/keycloak-lab/loopback.py
  - eng/admin-exposure/mfa_scenario.py
  - eng/admin-exposure/keycloak_mfa_lab.py
  - eng/admin-exposure/test_keycloak_mfa.py
  - eng/admin-exposure/recovery_watcher.py
  - eng/admin-exposure/prepare.py
---

# Story 4.34 · Proving an Administrator read after WebAuthn sign-in

## Status

**Offline rule and P2 result accepted · 27 December 2026 · Story 4.34 on HOLD.** The Administrator approved the trusted browser capture rule for the pinned disposable fixture. [Story 4.41](../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak.md#verification) owns the offline work. This replaces the native READ criterion for Record D in that fixture only. The Administrator separately [accepted the reviewed P2 result](../../_bmad-output/initiative-platform/decision-record-s434-administrator-mfa-record-d-result.md#administrator-acceptance), closing the offline Record D blocker. No live window or GO was granted.

## Context

The [pinned rehearsal at `a8d8eb10`](../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/plan-s434-administrator-mfa-execution-and-recovery-result.md) exited 1 after cleanup. On Keycloak 26.7.4 the console read succeeded on both replicas. Keycloak emitted no native READ. A separate no-change PUT returned 204 and produced a REALM UPDATE with an internal client ID and no session ID. That event describes a different operation.

The rehearsal corrects a premise in [the plan, §7.3](../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/plan-s434-administrator-mfa-execution-and-recovery.md). LOGIN included WebAuthn credential and user verification (UV) details. The built-in authentication method reference (AMR) mapper supplied `pwd` and `webauthn` in both tokens. The copied flow retains a cookie alternative, so its structure alone cannot prove a fresh challenge.

## Decision drivers

[AD-6, identity administration](../../_bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#ad-6--environment-specific-identity-realms-adopted-amended) requires phishing-resistant MFA, a declared Administrator path, separate authority, bounded off-cluster user and admin event export and alerts on break-glass use. [Backlog 2, REQ-10 and REQ-11](../../_bmad-output/backlog/story-restrict-keycloak-https-administration-to-the-main-lan.md#requirements) require a policy-qualified human session on the intended installation and denial through console and API. The original plan and ticket specified a native READ. The upstream controls require attributable outcomes.

## Options considered

| Evidence for the privileged read | What the reviewer can establish | Disposition |
| --- | --- | --- |
| Keep native READ mandatory | Independent server evidence if available | Remain on HOLD for this build |
| Count a PUT, a nearby 200 or AMR labels | A write, a response or configured labels, with no reliable link between sign-in and read | Reject |
| Correlate native sign-in and exchange with two witnessed GETs | The same fresh session exercised the privilege on each replica, subject to trust in capture | **Accepted for P2** |
| Add a custom SPI or logging service | Could supply independent observations after separate design and qualification | Defer unless independent server evidence is mandatory |

## Decision

The verifier will accept **one pair of session-bound, read-only receipts per qualifying sign-in** as Record D for the pinned rehearsal. Require Records A–E and the [acceptance criteria](#revised-acceptance-criteria). Permit the absence of a native READ only for this exact GET. Preserve native mutation evidence. Remove the diagnostic PUT.

**The chain is sufficient only with proof of token continuity.** Keycloak attests the authentication and exchange. The trusted capture must show that the exact access token from that exchange authorized both requests. Matching timestamps, a user ID, or even a session ID shared by several tokens cannot establish that last link.

## Consequences

The design uses the existing browser, fixture routes, native events and private archive. It adds no SPI, service, proxy change or evidence-only write. The reviewer must trust the capture process and its replica mapping. A digest detects subsequent changes against a trusted reference. It cannot certify truthful capture or create a server audit event. If the Administrator requires independent server attestation of the GET, retain HOLD.

Approval covers the offline rule only. A future human run needs separate approval of capture, witness and replica identification on the actual private path. Never export human tokens to scripts or add fixture headers to shared routes. Missing capability means HOLD. Automation gains no shared master access. Plan §4.3 still requires native events for recovery actions. The same GET limitation needs separate owner resolution there before live use. This rule excludes mutations, other resources and other versions.

## Confirmation

The independently reviewed rerun satisfied [the handoff](#implementation-handoff-for-amelia). The Administrator accepted the synthetic result identified by receipt SHA-256 prefix `43b7095906adcca3`. The acceptance covers this evidence only. Preserve the original failure and the current [inventory finding](../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-inventory-the-existing-keycloak-server-for-staging.md#after-a-route-match).

## Revised acceptance criteria

**Approved offline R15 verification row for Story 4.41 and plan §7.3**

| Case | Input | Required observation |
| --- | --- | --- |
| R15 · Record D | Fresh console sign-in under the frozen policy, with no native READ. Compare the native events, token checks and the two read receipts. | Accept D only when the verifier uniquely attributes both successful reads to the exact access token from that sign-in. Reject missing or ambiguous links. Keep D and P2 on HOLD if any check fails. |

Apply the following checks within the same run, installation and policy revision. Missing, ambiguous, contradictory or stale evidence fails closed.

| Record | Required evidence |
| --- | --- |
| **A · Effective policy** | Verify event settings and retention before the switch. Retain successful native realm and client mutation records, including actor, target, time and change digest. Use the latest applicable switch or rebind. Before the login, verify convergence on both nodes and freeze the exact flow, policy, client overrides, mapper and execution settings. Require the exact trusted HTTPS origin and RP, UV required, password and WebAuthn required, no conditional skip, broker or OTP alternative, Direct Grant denied at realm and all human-usable clients including `admin-cli`. Reject intervening changes. |
| **B · Enrolled key** | Match the named subject’s successful `UPDATE_CREDENTIAL` and credential inventory to the actual WebAuthn credential used. Require two distinct registrations and distinct primary and backup assertions. After cleanup require evidence of old session revocation and zero OTP credentials. |
| **C · Fresh authentication** | Require a clean profile with no previous SSO, a rendered admin console and an assertion with user presence and UV for the exact RP. Match exactly one successful native `LOGIN` and one successful `CODE_TO_TOKEN` to the verified master realm ID, named subject (synthetic in P2), `security-admin-console`, fresh session and nonempty matching `details.code_id`. Check OIDC code flow, exact private console redirect, `credential_type=webauthn`, enrolled `public_key_credential_id` and `web_authn_authenticator_user_verification_checked="true"`. Exclude canary, bootstrap, recovery and service identities. |
| **D · Privileged use** | In that same clean browser, bind the original successful token response to C and both actual outgoing requests as specified below. Require one explicit `GET /admin/realms/master` per distinct verified replica, HTTPS on the approved origin, no query, redirects, retries or cached responses. Each must return 200 and a JSON realm representation matching the expected master ID and name. Confirm the effective bindings against A. No other request can substitute. |
| **E · Reviewable evidence** | Bind A–D, denials, UTC bounds, installation and image digests, policy classification, rule and capture revisions, replica mapping and review references in one immutable private SHA-256 manifest. Retain the native exports and their coverage through review. A reviewer must be able to recompute event joins and digests, identify capture-dependent claims and reject a changed receipt. Label the fixture virtual, assurance unclassified, native READ absent when absent. |

### How to prove Record D

1. **Bind issuance.** Observe a single successful console authorization-code exchange in the clean profile. Match the ID and access tokens to the trusted issuer, intended client, subject and session from C. Check validity and expected audiences according to token type. Require exactly `pwd` and `webauthn` in both AMR arrays for this approved flow. Use validated tokens from the trusted exchange. Payload decoding alone is insufficient. If the exchange exposes a corresponding token identifier, match it to the access token’s `jti`. Otherwise require the unique native pair plus a single observed code response with the same issuer, client, subject and `sid`. Refuse ambiguous or missing bindings.
2. **Bind use.** In the disposable pilot, compare each actual outgoing Authorization value in memory with the original access token. Associate that request with its own network response and verified backend. Exclude alternate credentials, service workers, refresh, token replacement and unrelated console traffic. Persist only the comparison outcome and per-ceremony evidence references. Do not persist bearer material or token fingerprints. An independent reviewer checks the capture code, its digest, the event joins and both receipts. A self-reported success flag alone fails.
3. **Bound the observation.** Record UTC milliseconds for each request and response. Require `enrollment ≤ applicable binding < LOGIN ≤ CODE_TO_TOKEN ≤ request ≤ response < expiry` within the approved observation interval. Use the earliest relevant expiry, including the fixture’s 120-second AMR reference lifetime from authentication. Require the new login to follow both-node convergence and, for the repeat, completed cleanup. Reject uncertain ordering, reused sessions, incomplete event coverage or conflicting evidence. A native READ, if present, must agree with the chain. Never synthesize one.
4. **Preserve both denial cases.** Before cleanup, require V1 primary and V2 backup in separate sessions, each with a full pair. V3 cancellation must yield LOGIN_ERROR. Reject any OTP path, new session, authenticated cookie, token or admin access. V4 must deny valid password plus TOTP with 400 and no token, and anonymous API access with 401 on both nodes. V5 requires console denial and API 403 on each node for a WebAuthn-authenticated zero-role master caller. Retain cross-realm denial (401/403), role evidence and temporary-user deletion proof (404). Anonymous or cross-realm denial cannot replace the master caller.
5. **Gate cleanup and repeat.** Keep profile A available until V1–V5 and the pre-cleanup chain pass. Withhold revocation and OTP removal on any gap. After cleanup repeat V1 with a new session and full A–E chain. A failed repeat blocks acceptance. After any change, follow the approved phase-specific Tier 1 rollback or Tier 2 containment rules and return HOLD. Preserve Story 4.41’s recovery-first, post-cleanup restoration, containment and V6–V7 obligations. The measured 9.411-second recovery retained TOTP. It proves no post-cleanup recovery bound.

## Implementation handoff for Amelia

**Approved scope · offline Record D only.** Keep the [existing offline runbook](../../eng/admin-exposure/keycloak-mfa.md) and original result as the baseline. Scope code changes to the disposable fixture. Reuse unchanged results by reference. Run the new and affected cases on the pinned two-node Keycloak 26.7.4 and PostgreSQL 15.15 fixture.

| File | Exact change |
| --- | --- |
| [Browser pilot](../../eng/admin-exposure/keycloak-lab/mfa.cjs) · `exercise` | Delete the login `witness` PUT and `update` output. Replace `tokens[0]` selection for qualifying logins with the unique code response. Validate the token pair using the pinned fixture’s trusted issuer keys in memory. Observe the actual two targeted network requests and responses outside page-returned data. Require the existing `X-Fixture-Served` marker to equal the selected node. Use `cache: "no-store"`, `credentials: "omit"` and `redirect: "error"` for the pair. Drop the redundant untargeted login GET. Keep the rendered UI and negative checks. Return the pair for primary, backup and post-removal sign-ins. |
| [Scenario](../../eng/admin-exposure/mfa_scenario.py) · `events`, `audit_login` | Prove complete event coverage by paging or fail on truncation at the current 500 limit. Separate C validation from a pure D verifier. Remove the diagnostic UPDATE dependency and its derived fields. Replace the old correlation digest with one over the verified LOGIN and exchange projections. Preserve strict native READ checks as diagnostics. Resolve public client name versus internal UUID from the same realm. Reject ambiguous candidates across subjects, clients, realms, sessions or code IDs. Digest the actual verified inputs using [canonical and digest](../../eng/admin-exposure/prepare.py). |
| [Scenario](../../eng/admin-exposure/mfa_scenario.py) · `rehearse` | Remove **both** `update == 204` assertions. Replace the `readEvent` gap with validation of both receipts for every required sign-in, including `postRemoval`. Check policy on both replicas before each phase. After the rollback trial, collect fresh realm and client events for the second switch. Never reuse the first `bound['time']`. Re-establish pre-cleanup proof under that binding before permitting cleanup, or isolate rollback in a separate trial. Stop on any gap before destructive steps. Preserve the real binding, rollback, recovery and rotation audit checks. |
| [Launcher](../../eng/admin-exposure/keycloak_mfa_lab.py) | Keep the fixed pins, internal networks, per-node service mapping, no pulls, cleanup and fresh private output. Bind the capture and route mapping digests to the report. Keep `scope=disposable-only`, `disposition=HOLD` and nonzero exit on gaps or incomplete execution. Exit 0 means the offline checks completed without gaps. |
| [Tests](../../eng/admin-exposure/test_keycloak_mfa.py) | Retain exact-flow, watcher and synthetic native READ controls. Split the UPDATE-dependent test into independent event, read and sequence tests below. |
| [Runbook](../../eng/admin-exposure/keycloak-mfa.md) and planning records | Document evidence provenance, limits, stop rules and exit semantics. Record the approved amendment alongside plan §§2, 7.3, 8, 9 and 11, Story 4.41 verification and its audit decision, and [staging sequence](../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#next-story). Preserve the historical failure. Append a separately dated redacted rerun result. |

**Private receipt contract.** Under each `signIns[]` entry and `postRemoval`, retain the A–C references and add `recordD` with `method`, `nativeReadObserved`, `exchangeRef`, `reads` and `readsSha256`. Use `method=session-bound-get-v1`. Each read records a replica alias, verified route reference, request and response UTC milliseconds, verb, resource, status, token-match outcome and digest of the checked realm projection. Bind the ordered pair to the run, C and policy in the digest. Retain only allowlisted event and claim projections for review outside Git (0700 directories, 0600 files). Bind identifiers with private run-scoped references. Anchor the manifest digest separately in the authenticated review record. Never log or retain tokens, codes, cookies or assertion secrets. Publish only redacted findings and references.

### Tests and return conditions

- **Positive** — Require the complete pair with no native READ and no witness PUT. Verify both registered keys and a fresh post-cleanup sign-in. Preserve actual observed native event absence in the report. A synthetic pass cannot change the prior result.
- **Negative** — Vary each join field independently. Test missing or duplicate events, an incorrect client UUID, wrong realm, stale binding, missing UV, SSO reuse, mismatched AMR, invalid token, token substitution within the same session, expired or reversed times, duplicate node, wrong marker, redirect, cached response, wrong realm body, UPDATE alone, missing post-removal proof and altered digest. Each must fail. Verify no cleanup on a pre-cleanup gap, no evidence-only PUT, and no secret marker in output.
- **Verification** — Run `TMPDIR="$HOME" run-with-temp python3 -B -m unittest discover -s eng/admin-exposure`, then the [pinned offline procedure](../../eng/admin-exposure/keycloak-mfa.md#run-offline) with cached inputs and a fresh private destination. Check teardown, permissions, manifest recomputation and independent review. Return the redacted P1–P9, A–E and V1–V7 matrix with gaps and owners. Keep simulated watcher delivery separate from real alert acknowledgment.

### Remaining decisions

- **Administrator and Identity owner** — D1 Option A remains the rehearsal design. Availability of two physical, non-exportable UV-capable FIDO2 keys for daily and sealed backup use is **unconfirmed**. Virtual keys establish no hardware assurance. Prefer a distinct human witness. A sole-operator exception requires a separate signature. Any missing mapper or event configuration needs explicit write and rollback approval before a future shared change.
- **Operational owners** — P3–P7 require separate authorization for current baseline, backup and restore, dual fences, custody and alerts, and audit destination and application continuity. Credit [P8, the archived reply](../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#signed-administrator-reply). REQ-10 failed for that observation. REQ-11 remains open. Only the Administrator can sign P9 GO after all prerequisites and exclusions are satisfied.
- **Inventory owner** — Even an accepted P2 cannot clear Story 4.34. Require separately authorized remediation and fresh aligned checks 1–4, including a named human’s post-cleanup sign-in and both denial cases. Keep realm lookup outside the MFA window. Preserve all downstream holds, public closures and the disabled publisher. No shared access, credential handling, registry work or deployment is authorized here.
