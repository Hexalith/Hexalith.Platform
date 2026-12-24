---
id: 35
type: story
title: "Create a closed staging realm on shared Keycloak"
parent: epic-publish-retained-releases-and-run-the-isolated-staging-environment
covers: [R3, R15]
invariants: [C1, C2, C3]
context:
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md
  - docs/contracts/staging-realm.md
  - _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
  - docs/contracts/attempt-store-v1.md
  - references/Hexalith.Builds/ReleaseRecords.md
after: [0, 7, 34, '3.4']
refined: true
hitl: true
risk: high
---

# Create a closed staging realm on shared Keycloak

## Description

The Administrator establishes one inaccessible staging realm and a handoff to the staging-only manager under an approved bootstrap procedure. Platform receives a verified realm identity for later contract application.

## Requirements

- **R15 — Creation path.** Before reserving a name, Platform shall deliver an executable, owner-reviewed handoff for a staging-only manager to configure the empty realm forward without a second import.
- **R3 — Decision.** IF the authority for an empty realm, current recovery evidence, private access, audit destination, authorized change window or fencing is missing, THEN the operator shall stop before mutation.
- **R3 — Serialization.** The operator shall verify the required lock holder and current epoch before each covered write under the approved change classification.
- **R15 — Bootstrap.** WHEN fresh readback confirms absence under the approved procedure, the named human Administrator shall create only the approved closed realm and its minimum management handoff.
- **R15 — Closed state.** The Administrator shall verify that self-registration, application login, token issuance to applications and both admission paths are closed from creation.
- **R3 — Management.** The Administrator shall confine any bootstrap enrollment to a dedicated management identity with no application, cross-realm, server or database authority.
- **R3 — Collision.** IF the name exists unexpectedly or a write result is uncertain, THEN the operator shall halt for authenticated readback before any further write.
- **R15 — Receipt.** The observer shall bind the immutable realm ID, settings digest, gate state, effective rights and comparison of unaffected realms to the approved change.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. C3 — isolation.
- The one-time Administrator action establishes the trust boundary only. The staging-only client owns contract application. No automated realm creation with master authority, credential release to apps, real subjects, activation, admission grants or deployment.
- Require an explicit classification under the [Administrator decisions](../staging-sequence.md#administrator-decisions). If the empty reservation already constitutes hosted enrollment, require 4.36 first. If it counts as a realm-contract change, require the 4.12 retained release, signed staging attempt and independently qualified 4.20 executor controls even here. A server change needs its own shared procedure. No exception follows from the empty state.
- A disabled realm may prevent its manager from signing in. Prove a restricted management path with application issuance still closed before creating it. Never replay a fresh import into a reserved realm. If reservation cannot work, defer creation to the authorized locked attempt, with these same checks before 4.38.

## Verification

| Case | Input | Expected result | Check |
| --- | --- | --- | --- |
| R15 | Authorized absent name | Exactly one closed realm with stable ID and an executable handoff | Compare Administrator readback with the signed scope and verify the scoped manager can read that ID privately without opening application access |
| R3 | Known existing seed | No creation, verified original receipt and unchanged closed state required | Match ID and full protected baseline, refuse foreign state |
| R3 | Changed scope, stale lock or ambiguous response | No further writes or implicit retries | Inspect operation ledger and containment decision |

Verify: From the private control plane the Administrator can show the bound realm is inaccessible to application callers and no admission or cross-realm grant was added. Record the private readback reference for 4.38.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- Decisions — [Staging realm sequence](../staging-sequence.md#story-419-staging-realm)
- Fresh import limitation — [staging-realm.md](../../../../../docs/contracts/staging-realm.md#initial-generation-and-registration)
- Architecture, AD-6 and Release tiers — [architecture-platform-2026-09-27.md](../../../../../_bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md)
- Staging lock — [attempt-store-v1.md](../../../../../docs/contracts/attempt-store-v1.md#transitions)
- Writer roles — [ReleaseRecords.md](../../../../../references/Hexalith.Builds/ReleaseRecords.md#independent-trust-and-custody)

## Notes

- High risk because initial trust on the shared server could grant unintended access.
- Additional check — independently reconcile the before/after realm list and production access-policy digest. On failure keep access closed and escalate for a separately approved forward correction. Never restore the shared database.
