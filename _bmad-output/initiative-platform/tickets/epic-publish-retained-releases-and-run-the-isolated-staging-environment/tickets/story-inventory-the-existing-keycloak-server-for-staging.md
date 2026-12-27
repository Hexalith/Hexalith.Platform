---
id: 34
type: story
title: "Inventory the existing Keycloak server for staging"
parent: epic-publish-retained-releases-and-run-the-isolated-staging-environment
covers: [R3, R15, R34]
invariants: [C1, C2, C3]
context:
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md
  - docs/contracts/staging-realm.md
  - _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-close-public-admin-exposure-and-anonymous-registry-reads-plan.md
  - infrastructure/identity-event-source/README.md
after: [2]
refined: true
hitl: true
risk: high
---

# Inventory the existing Keycloak server for staging

## Description

The Administrator supplies a current read-only assessment of the shared Keycloak target and private management path. Identity uses it for the realm handoff, exporter comparison and a separate readiness decision for Tenants Backlog 8.

### Records review

**27 December 2026 · HOLD at checks 3 and 4.** The Administrator accepted the private route finding. Codex verified the certificate against the approved root for the [saved observations](../staging-sequence.md#access-checks-after-closeout). Reuse both results. Only existing records are requested for [Administrator MFA and the exact realm lookup](#request-for-the-administrator). No redeployment is needed.

The Administrator attested on 25 December that `hexalith-staging` was absent with disabled realms visible. Retain the 24 December console observation. Authenticated verification remains pending. Keep [other owners’ records](../staging-sequence.md#remaining-owner-evidence) separate. No shared creation is authorized.

For [Tenants Backlog 8](../staging-sequence.md#tenants-backlog-8-zot-identity), seek separate attestations of exact publisher-name exclusion, isolated Zot, clients and provider applications. Keep the publisher disabled. Return the Keycloak findings even if Zot stays on hold.

## Requirements

- **R3 — Authority.** IF the Administrator has not approved the reader, private path, target, read set, time window and evidence destination, THEN the operator shall make no live request.
- **R34 — Inventory.** WHEN the approved reader inspects the existing installation, the operator shall record dated evidence of the server image and digest, database version, replicas, provider versions and effective event storage, export and retention settings.
- **R3 — Access.** The Administrator shall attest the private HTTPS origin, trust chain, MFA path and current public admin and master-route closure using approved records.
- **R15 — Names.** The identity owner shall compare the proposed realm name, canonical issuer, synthetic tenant and exact owned HTTPS callback with the current name and ownership records.
- **R15 — Handoff.** The operator shall classify the realm as absent, present with verified ownership, conflicting, or unconfirmed.
- **R15 — Zot readiness.** The identity owner shall issue a separate dated decision for Administrator review using only the supplied [readiness evidence](../staging-sequence.md#provisioning-decisions-in-order).
- **R15 — Incomplete evidence.** IF any required item is missing or disputed, THEN the identity owner shall record **hold** with each gap assigned to its owner.
- **R34 — Compatibility.** The maintainer shall report whether the loaded requester-audience provider, exchange policies, bootstrap route and private registrar path support the intended contract.
- **R3 — Stop.** IF any required server change, disputed name or unknown permission remains, THEN the maintainer shall identify its owner as a blocker to provisioning.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. C3 — isolation.
- Use existing authorized views or Administrator-supplied exports. No new credential, realm, user, client, provider, restart, cluster access grant or public probe campaign. Keep infrastructure details private and retain sanitized references.
- Compare the issuer with the canonical HTTPS `/realms/staging` or `/realms/<name>-staging` form. Check the private HTTPS origin separately from the issuer. Treat the local image, historical hostnames and disposable realm as comparison inputs only. Missing evidence permits a documented hold, never inferred absence.

## Verification

| Case | Input | Expected result | Check |
| --- | --- | --- | --- |
| R34 | Approved current inventory | Timestamp, source, versions, drift and issuer ownership documented | Compare owner readback with the 4.2 private access record and source fixture pins |
| R3 | Missing authority or access evidence | HOLD with zero new requests | Check the decision, private route, trust, MFA and read ledger |
| R15 | Attested absence with no authenticated lookup | Retain the attestation and keep the lookup open | Require [matching evidence](../staging-sequence.md#how-to-classify-the-private-reply) before recording verified absence |
| R15 | Existing realm or missing provider | Named hold or separately scoped handoff, zero changes | Compare realm ID, provider list and before/after change records |
| R15 | Complete Keycloak inventory but only disposable Zot evidence | Inventory delivered, Zot held | Compare each proposed binding with its owner record and list unresolved items without further access |
| R15 | Complete authenticated readiness record | Ready to request test approval only | Check every item against the owner attestations and verify no sign-in, grant or change followed |

Verify: The Administrator can trace the realm lookup and provider findings to current private records and account for every read. Deliver the signed or otherwise authenticated inventory to Stories 4.35 and 4.39.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Decisions — [Staging realm sequence](../staging-sequence.md#story-419-staging-realm)
- Target inputs — [staging-realm.md](../../../../../docs/contracts/staging-realm.md#inputs-and-ownership)
- Exact-name read only — [Human Administrator, step 1](../../../../../docs/contracts/staging-realm-bootstrap.md#human-administrator-only)
- Architecture, AD-6 and Release tiers — [architecture-platform-2026-09-27.md](../../../../../_bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md)
- Historical access evidence — [story-close-public-admin-exposure-and-anonymous-registry-reads-plan.md](story-close-public-admin-exposure-and-anonymous-registry-reads-plan.md)
- Source version reconciliation — [README.md](../../../../../infrastructure/identity-event-source/README.md)

## Notes

- Decision: 2026-12-26. Continue the 24 December hold with the narrower [check 1 request](#request-for-the-administrator). Reuse [Backlog 2](../../../../backlog/story-restrict-keycloak-https-administration-to-the-main-lan.md) evidence for checks 1–3. This inventory alone owns the exact-name check. No inspection or change is authorized.
- High risk because a stale origin could direct staging management to the wrong realm.
- Decision: 2026-12-27. Apply the [sole-contributor review procedure](../staging-sequence.md#sole-contributor-review) to saved evidence. The Administrator retains final acceptance.
- Decision: 2026-12-27. The Administrator accepted the [check 1 finding and residual risk](../staging-sequence.md#sole-contributor-review) for the private route only. Keep the 25 December absence attestation. No live authorization follows.
- 2026-12-27. The [offline comparison](../staging-sequence.md#comparison-of-the-saved-records) identifies the configured image before activation. Running images remain unverified. Codex still needs owner records to determine whether the private TLS origin and the proposed staging issuer reach the same installation. Keep this comparison separate from the accepted private route.
- 2026-12-27. The [release audit and provider comparison](../staging-sequence.md#recovery-and-provider-evidence) leaves the human sign-in audit, effective exchange policies and loaded extensions open. Use the existing owner request for these gaps.

## Request for the Administrator

> **Administrator** — Please cite only the existing records for checks 3 and 4 in [one authenticated, redacted reply](#private-reply). Match the installation and observation period. Where evidence is missing or inconsistent, name the gap and owner. No new sign-in, request, lookup or change is authorized.

The private draft `Story-4.34-retour-prerempli-2026-12-27.pdf` (SHA-256 prefix `220e4fc10f7b5900`) carries forward checks 1 and 2, records missing evidence for checks 3 and 4 and separates the [completed change](../../../../backlog/story-restrict-keycloak-https-administration-to-the-main-lan.md#change-closeout-and-acceptance) from acceptance. It proposes HOLD for Administrator review. Correct only discrepancies or cite additional existing evidence. The Administrator’s authenticated decision remains outstanding.

The blank worksheet `Story-4.34-fiche-administrateur-2026-12-27.pdf` (SHA-256 prefix `c8af26723c2831eb`) remains optional. Keep both versions outside Git. Neither grants authority.

### After a route match

- [x] **Check 1 · Private HTTPS.** The Administrator accepted the [26 December closeout at 20:33:32 UTC](../staging-sequence.md#sole-contributor-review) and route continuity attestation despite the unknown timing and cause of the earlier master issuer change.
- [x] **Check 2 · TLS trust.** [Offline verification passed](../staging-sequence.md#access-checks-after-closeout) for the observed leaf, exact hostname, validity and chain to the approved root. This finding is limited to the recorded observations. Reject warnings or bypasses.
- [ ] **Check 3 · Phishing-resistant MFA.** The Administrator uses [one of two methods per sign-in](../staging-sequence.md#access-checks-after-closeout). Identify which method succeeded for the session under review. Cite one redacted audit reference linking the named human’s Keycloak admin sign-in to the same installation, observation time in UTC and the method’s classification under the approved policy. Enrollment, OTP alone or a Rancher login is insufficient. Never include a verification code.
- [ ] **Check 4 · Exact name.** Find the authorized, authenticated Admin REST receipt for `GET /admin/realms/hexalith-staging` on that origin. Compare the reader, effective visibility, UTC time, target and [outcome](../staging-sequence.md#how-to-classify-the-private-reply) with the attestation. A console search, public 404 or discovery result cannot substitute.

If all four checks pass, [return the existing evidence](#private-reply) without a new request. If any access proof is missing or invalid, return **HOLD** even when the lookup exists.

### Proposed audit review for check 3

**Decision: 2026-12-27.** The Administrator agreed to prepare a read-only scope for review. The private brief `perimetre-434.pdf` (SHA-256 prefix `74a3b0ba6965c52d`) proposes one consultation of one successful sign-in event for the human Administrator’s own Keycloak admin session. Reuse an existing qualifying receipt first. No live access was granted or scheduled.

- **Before any consultation**, the Administrator must bind the named reader, existing authorized audit view, installation, private origin, decision UTC, exact UTC start and exclusive end, and owner-only evidence destination outside Git in a separate authenticated decision. The proposed 15 minutes are subject to that decision. Keep HOLD if any binding is missing.
- **Reader and output.** Only the human Administrator may use the already open, scoped view. Retain the redacted reference, event UTC, successful method, policy classification and confirmation of the session match. Record the count and disposition or stop reason. Codex reviews the redacted result offline for check 3 and Backlog 2 REQ-10.
- **Stop** on expiry, ambiguity, mismatch, missing permission or any need to sign in again. No retry, wider search, session data, raw logs, new grant, change or realm lookup. Check 4 retains its own prerequisites and decision below.

### Only if the lookup record is missing

The 24 December window expired. **No live read is approved.** Require the first three proofs and an existing authorized session. If the records cannot tie full visibility and the unchanged inventory to this target and window, return **HOLD**. Any new access check, sign-in or inventory refresh needs its own decision.

If the lookup is the only gap in these four checks, record **HOLD** or an authenticated **APPROVE 4.34 READ ONLY** privately before any request. Bind the named human Administrator, exact target and private origin, access references, single GET above, permitted fields, decision time, UTC start and end, and owner-only evidence destination outside Git. No delegation or renewal.

Only within that new approval, use the already authenticated interactive Admin REST client on the verified private origin with redirects and retries off. Send the GET once and stop. Record only the outcome and, on a match, compare the exact name, enabled state and immutable ID privately against existing records. Stop on expiry, denial, redirect, drift, mismatch or ambiguity. No token copying, new access, tunnels, public probes, cluster, registry, provider or master inspection, tests or writes.

### Private reply

For either path, the Administrator returns one authenticated, redacted receipt. Identify Codex as the offline technical reviewer and record the Administrator’s decision on the finding and residual risk separately. Include decision reference, reader, target, observation UTC and validity, drift, read ledger (zero new reads for existing records), disposition, any ownership comparison and zero-change confirmation. For each box cite the evidence or name the gap and owner. Keep private origins, IDs, other realms, user data, credentials, tokens, session details, screenshots, raw responses and logs out of the reply and Git. Stop here. Story 4.35 shared creation stays on hold.
