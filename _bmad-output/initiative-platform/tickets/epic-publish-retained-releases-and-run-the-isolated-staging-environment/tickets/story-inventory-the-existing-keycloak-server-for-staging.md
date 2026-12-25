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

**25 December 2026 · [Unconfirmed](../staging-sequence.md#story-434-keycloak-inventory).** The displayed list had no match for `hexalith-staging`. Disabled-realm coverage, the private HTTPS admin path, TLS trust and phishing-resistant MFA remain unverified.

Use the [private Administrator request](#request-for-the-administrator) for a current authenticated record or a separate decision on two read-only checks. The previous window expired. Hold on any gap in [visibility or ownership](../staging-sequence.md#how-to-classify-the-private-reply).

Use existing owner records for the server, providers, public route closure, issuer, tenant, callbacks and event settings below. These remain outside the proposed reads.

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
| R3 | No approval or insufficient visibility | No out-of-scope requests, target stays unconfirmed | Review request log and authorization |
| R15 | Existing realm or missing provider | Named hold or separately scoped handoff, zero changes | Compare realm ID, provider list and before/after change records |
| R15 | Complete Keycloak inventory but only disposable Zot evidence | Inventory delivered, Zot held | Compare each proposed binding with its owner record and list unresolved items without further access |
| R15 | Complete authenticated readiness record | Ready to request test approval only | Check every item against the owner attestations and verify no sign-in, grant or change followed |

Verify: The Administrator can trace the realm lookup and provider findings to current private records and account for every read. Deliver the signed or otherwise authenticated inventory to Stories 4.35 and 4.39.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Decisions — [Staging realm sequence](../staging-sequence.md#story-419-staging-realm)
- Target inputs — [staging-realm.md](../../../../../docs/contracts/staging-realm.md#inputs-and-ownership)
- Architecture, AD-6 and Release tiers — [architecture-platform-2026-09-27.md](../../../../../_bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md)
- Historical access evidence — [story-close-public-admin-exposure-and-anonymous-registry-reads-plan.md](story-close-public-admin-exposure-and-anonymous-registry-reads-plan.md)
- Source version reconciliation — [README.md](../../../../../infrastructure/identity-event-source/README.md)

## Notes

- High risk because a stale origin could direct staging management to the wrong realm.
- Additional check — have another reviewer compare the private TLS origin with the issuer origin and explain any difference.

## Request for the Administrator

**Prepared for private delivery only. No inspection is authorized.**

> **Platform Administrator · Story 4.34 · Tenants Backlog #8**
>
> Please return an existing, current authenticated record for `hexalith-staging` alone on the shared Platform Keycloak installation. Include the exact-name result, proof of visibility across enabled and disabled realms, and the access evidence below.
>
> If that record is unavailable, please reply privately **HOLD** or **APPROVE 4.34 READ ONLY** for one inspection by you as the named human reader. Record your authenticated decision before any request. Include your name, the exact server and existing private HTTPS admin origin by reference, the two checks below, UTC start and end, and an owner-only evidence destination outside Git. The 24 December window expired. No delegation or automatic renewal.
>
> Cite current evidence tying that origin to the server, a valid certificate matching the hostname and chaining to the approved trust anchor, and phishing-resistant MFA for your administrative session. Confirm your effective permissions and the view cover all realms including disabled ones. If any evidence or approval field is missing, return **HOLD** without making a request.
>
> 1. In the existing authorized administrative view, compare the exact name against the complete unfiltered inventory, including every page and disabled realm. Keep unrelated entries inside the view.
> 2. Confirm the result with one authenticated lookup of `hexalith-staging` on the same origin. Limit inspection to the exact match, enabled state and immutable ID if present. Compare privately with the original Platform receipt, owner and protected baseline using existing records only.
>
> Stop on expiry, denial, redirect, drift, incomplete visibility, ambiguity or disagreement. No retries, new sign-in, credential issuance, privilege changes, tunnels, public probes, cluster, registry or provider access, tests, writes, provisioning or deployment. Keep the Tenants publisher disabled.
>
> Return a redacted, authenticated receipt with reader and reviewer, UTC observation time and validity, target and control references, visibility, read ledger, disposition (**absent**, **verified owned**, **conflicting** or **unconfirmed**), ownership comparison if applicable, drift, gaps by owner and confirmation of zero changes. Keep IDs and private origins in protected records. Omit other realm names, user data, credentials, tokens, sessions, screenshots, raw responses and logs.
