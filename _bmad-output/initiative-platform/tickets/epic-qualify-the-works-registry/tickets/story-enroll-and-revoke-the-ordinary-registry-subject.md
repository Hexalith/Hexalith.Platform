---
id: 5
type: story
title: "Enroll and revoke the ordinary Registry subject"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-02, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation/story-13-1-readiness.md, docs/implementation/story-13-1-operator-decision.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md, docs/contracts/realm-contract-v1.md]
after: [4]
refined: true
hitl: false
risk: high
---

# Enroll and revoke the ordinary Registry subject

## Description

**Offline engineering only**

**Repository owner** · Platform · operator infrastructure and realm

The operator service uses the verified selection to manage one disposable Keycloak enrollment and supply current observations to the confidential server and cleanup job.

Requires [13.4 · Verify protected Registry decisions in the operator service](story-verify-protected-registry-decisions-in-the-operator-service.md).

## Requirements

- **E13-REQ-01 — Enrollment:** WHEN an authorized start becomes ready, the service shall enroll only the selected ordinary subject in the disposable realm.
- **E13-REQ-01 — Observation:** WHEN ReadRegistryStart runs, the service shall report the current effective grants including inherited permissions.
- **E13-REQ-01 — Session:** WHEN asked for a session, the service shall confirm direct human login for that subject, client and realm.
- **E13-REQ-02 — Recreation:** WHEN the realm changes, the service shall require a new enrollment under the same approved subject.
- **E13-REQ-02 — Revocation:** WHEN access ends, the service shall revoke the original session and grants.
- **E13-REQ-06 — Refusal:** IF the realm, client, subject, session or grants differ, THEN the service shall return no observation.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

Use inert fixtures in isolated copies. No provisioning, listeners, live tests, package publication or activation. Keep Story 13.2 and Step 5b on hold.

## Verification

| Input or condition | Required observation |
| --- | --- |
| Keycloak 26.6.4 protocol fixtures for two starts | Verify discovery and independently pinned RS256 public key, stable subject ID, distinct realm, secret, enrollment and work addresses. Reject repeated selections. |
| Read imported client and effective user profile back | Check exact mapping, read-only prefix, no user edits, group inheritance, extra roles, flows or scopes. Compare all fields of WorksRegistryObservation. |
| Indirect, revoked, missing or foreign session, stale grant, server outage or ambiguous subject | No observation or cached positive. Confirm only a matching direct session ID qualifies. |
| Failure halfway through enrollment, duplicate revoke and lost admin readback | Record partial inventory before changes, retry fenced removal safely and withhold confirmation without independent readback. |

Verify by running the following checks from Platform under the [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). New commands and suites are deliverables of this ticket or its prerequisites.

```bash
python3 -B -m unittest discover -s infrastructure/works-registry -p 'test_enrollment.py' -v
dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -c Release --artifacts-path "$TMPDIR/realm" -- --filter-class Hexalith.Platform.Composition.Tests.PlatformLocalRealmTests --minimum-expected-tests 1
```

## References

- Parent — [Epic 13 requirements](../epic-qualify-the-works-registry.md#requirements), Platform AD-6 and AD-14
- Acceptance — [Story 13.1 verification](story-authorize-a-development-ui-caller-across-works-restarts.md#verification)
- Scope — [Proposal 1](../../../../../docs/implementation/story-13-1-operator-decision.md) and [readiness checks](../../../../../docs/implementation/story-13-1-readiness.md)

## Notes

Implement the concrete Keycloak Admin REST client in the operator service against simulated HTTP responses. Implement run-scoped bootstrap through the protected infrastructure owner. Restrict its administration capability to the disposable realm. Verify the approved subject reference before provisioning and resolve its actual Keycloak identity again after enrollment. Resolve the approved person via protected enrollment and preserve the ID by a supported import or binding across recreation. Never match by display name alone. Arrange ordinary interactive authentication via the protected operator channel. No password grant, shared account, Folders enrollment or workload operator substitution.

Use `PlatformLocalRealm.PrepareWorksPreview`, its secret placeholder, the [realm mapping](../../../../../docs/contracts/realm-contract-v1.md#development-works-registry-ui-template) and `ReadRegistryStart`. Confirm actual user, group, scope and role state, access-only attributes and session origin from authoritative admin data. Journal run/enrollment/realm before mutation. Return separate revocation observations for the original IDs even after deletion. Real provider behavior remains gated.

High risk. Broader inherited grants violate isolation. Also change group membership after login without changing token claims.
