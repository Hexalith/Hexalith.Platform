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

**27 December 2026 · HOLD at check 3.** The [verified Administrator response](../staging-sequence.md#signed-administrator-reply) confirms the dated route, TLS and exact-name results. Administrator MFA failed the required policy. No further browser inspection or lookup is requested. No route redeployment is needed.

[Story 4.41](story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak.md) owns offline MFA remediation and recovery rehearsal. Its result cannot pass check 3. Keep this inventory read-only and on HOLD until separately authorized remediation and fresh aligned evidence are available.

Retain the 25 December absence attestation for `hexalith-staging`, including disabled realms, and the 24 December console observation. The signed result applies to its observation period only. Keep [other owners’ records](../staging-sequence.md#remaining-owner-evidence) separate. No shared creation is authorized.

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
- 2026-12-27. The [offline comparison](../staging-sequence.md#comparison-of-the-saved-records) identifies the configured image before activation. The later signed reply confirms the reported image for both replicas. Codex still needs owner records to determine whether the private TLS origin and the proposed staging issuer reach the same installation. Keep this comparison separate from the accepted private route.
- Decision: 2026-12-27. The signed reply supersedes the earlier missing-evidence assessment for checks 3 and 4. Keep [effective policies and loaded extensions](../staging-sequence.md#recovery-and-provider-evidence) open.

## Request for the Administrator

> **Administrator and Identity owner** — Keep execution on HOLD. The signed reply replaces the draft and blank worksheet. No new browser action is required. Review the recovery and verification evidence before considering any separate, time-bound shared change.

### After a route match

- [x] **Check 1 · Private HTTPS.** The Administrator accepted the [26 December closeout at 20:33:32 UTC](../staging-sequence.md#sole-contributor-review) and route continuity attestation despite the unknown timing and cause of the earlier master issuer change.
- [x] **Check 2 · TLS trust.** [Offline verification passed](../staging-sequence.md#access-checks-after-closeout) for the observed leaf, exact hostname, validity and chain to the approved root. This finding is limited to the recorded observations. Reject warnings or bypasses.
- [ ] **Check 3 · Phishing-resistant MFA.** Failed for the signed observation. The general report of two alternative methods cannot establish the method accepted for this account. Require tested independent recovery before enforcement and subsequent evidence of a successful policy-qualified sign-in. Enrollment alone cannot pass.
- [x] **Check 4 · Exact name.** The [signed response](../staging-sequence.md#signed-administrator-reply) records an authenticated absence finding for `hexalith-staging`. Retain the same-session control and the prior disabled-realm attestation. This dated pass grants no authority to create or reserve the realm.

### Proposed audit review for check 3

**Withdrawn before execution on 27 December.** The signed finding supersedes the proposed 15-minute consultation. No window opened. The prior worksheet, prefilled reply and inspection brief are historical. The scope decision reported by Tenants covers preparation of an MFA change only. It grants no enrollment, configuration change or sign-in. Keep the [private reply](#private-reply) and other owner evidence separate.

### Only if the lookup record is missing

**Dormant.** The signed lookup is on file. The 24 December window expired. **No live read is approved.** Require the first three proofs and an existing authorized session. If the records cannot tie full visibility and the unchanged inventory to this target and window, return **HOLD**. Any new access check, sign-in or inventory refresh needs its own decision.

If the lookup is the only gap in these four checks, record **HOLD** or an authenticated **APPROVE 4.34 READ ONLY** privately before any request. Bind the named human Administrator, exact target and private origin, access references, single GET above, permitted fields, decision time, UTC start and end, and owner-only evidence destination outside Git. No delegation or renewal.

Only within that new approval, use the already authenticated interactive Admin REST client on the verified private origin with redirects and retries off. Send the GET once and stop. Record only the outcome and, on a match, compare the exact name, enabled state and immutable ID privately against existing records. Stop on expiry, denial, redirect, drift, mismatch or ambiguity. No token copying, new access, tunnels, public probes, cluster, registry, provider or master inspection, tests or writes.

### Private reply

For either path, the Administrator returns one authenticated, redacted receipt. Identify Codex as the offline technical reviewer and record the Administrator’s decision on the finding and residual risk separately. Include decision reference, reader, target, observation UTC and validity, drift, read ledger (zero new reads for existing records), disposition, any ownership comparison and zero-change confirmation. For each box cite the evidence or name the gap and owner. Keep private origins, IDs, other realms, user data, credentials, tokens, session details, screenshots, raw responses and logs out of the reply and Git. Stop here. Story 4.35 shared creation stays on hold.
