---
title: 'Enroll and revoke the ordinary Registry subject'
type: feature
ticket: 5
created: '2026-12-20'
status: built
baseline_revision: 'd7e06a172732a86dd041eed880641795c1aebcde'
route: full
route_source: pinned
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: [docs/implementation/story-13-1-readiness.md, docs/implementation/story-13-1-operator-decision.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md, docs/contracts/realm-contract-v1.md, _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md]
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E13-REQ-01, E13-REQ-02, E13-REQ-06, INV-1, INV-2, INV-3, INV-4

The confidential server needs current proof of one ordinary human's disposable enrollment. Implement the operator's Keycloak 26.6.4 Admin REST lifecycle and verify it with simulated HTTP for both starts.

## Boundaries & Constraints

**Always** preserve INV-1 exact direct authority, INV-2 Development isolation and activation guards, INV-3 private inputs and constant refusals, INV-4 owner boundaries. Preserve the existing checkout and the 13.1 and 13.4 work.

**Never** use master authority, shared accounts, password grants, Folders or workload identities. No real credentials, provisioning, listeners, workloads, releases, deployment, writer, race, commit or push. Leave transport to 13.6, independent recovery to 13.7 and resource allocation to 13.8. Keep 13.1 open, 13.2 and Step 5b held, and 13.11 blocked pending dependencies and corrected Works exact-commit G5.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected behavior | Failure handling |
|---|---|---|---|---|
| E13-REQ-01, INV-1 | Authorized start | Protected subject and imported realm | Enroll only the approved stable ID for interactive login | Refuse ambiguous or foreign identity |
| E13-REQ-01, INV-4 | Current grants | Client, effective profile, roles, scopes and groups | Return every observation field with exact access-only grants | Reject inherited or editable grants |
| E13-REQ-06, INV-1 | Requested session | Fresh user sessions and direct login evidence | Confirm only the matched subject, realm, client and session | No stale, indirect or unavailable result |
| E13-REQ-02, INV-2 | Recreation | Same verified run after confirmed retirement | Require fresh realm, enrollment, key, secret and work addresses | Refuse repeats and stale reads |
| E13-REQ-02, INV-3 | Partial enrollment or teardown | Original resource triple, duplicate removal or lost response | Retry only owned removal and retain independently confirmed results | Withhold unverified flags |

</frozen-after-approval>

## Code Map

- `infrastructure/works-registry/operator_service.py` and `decision_fixtures.py` supply read_run, WorksRegistryRun, protected file checks, proposal and signed fixtures. Reuse unchanged.
- `src/Hexalith.Platform.Composition/PlatformLocalRealm.cs` and `PlatformOwnerServices.cs` define PrepareWorksPreview, the secret placeholder, read-only prefix, five UI mappers and basic scope. Leave AddResource blocked.
- `src/Hexalith.Platform.Identity/WorksRegistryRunAuthority.cs` defines WorksRegistryStart, WorksRegistryObservation and ReadRegistryStart. `WorksRegistryCleanup.cs` requires separate removal and observation by run, enrollment and realm.

## Tasks & Acceptance

- [x] `infrastructure/works-registry/keycloak_admin.py` — bound HTTP to the approved loopback issuer and disposable realm. Verify discovery, independently pinned RS256 public key, client, profile, effective grants and direct login evidence.
- [x] `infrastructure/works-registry/enrollment.py` — bind protected bootstrap to current decisions. Journal before import, verify actual subject, serve fresh observations, enforce start order, fence revocation and retain independent readback.
- [x] `infrastructure/works-registry/{enrollment_fixtures,test_enrollment}.py` — simulate REST responses, both starts, grant changes after login, failures, retries, stale decisions and redaction.
- [x] `tests/Hexalith.Platform.{Identity.Tests/WorksRegistryServerTests.Enrollment,Composition.Tests/PlatformLocalRealmTests}.cs` — compare the private observation with Identity and verify the actual placeholder import against the operator checks.

**Acceptance criteria**

- E13-REQ-01 WHEN enrollment begins, the operator shall verify the protected subject reference before any mutation.
- E13-REQ-01 WHEN a session is requested, the operator shall corroborate its direct origin independently of token claims.
- E13-REQ-02 WHEN access ends, revocation shall remain possible after decision expiry.
- E13-REQ-06 IF any current binding or readback fails, the operator shall withhold positive confirmation.

## Implementation Notes

The protected owner supplies the exact read-only SPI configuration, independent key pin, prepared UI secret, a short-lived disposable-realm administration token and private interactive input. The operator validates their bindings, uses collision-refusing partial import, and keeps independent session, grant and subject removal receipts. Other removal flags remain false. Activation stays disabled.

Verification before review passed 23 enrollment and 24 decision tests, 120 Release Identity cases and 91 Release realm cases. The new tests cross-check the actual realm import and deserialize both observations through Identity. The two sets of eight guards, historical bundle and prerequisite, 18 direct pins, cached Builds 6.22.2 and inert pre-launch refusal passed. SDK 11.0.100 emitted 11 existing Composition deprecation warnings. Original changes and both prior plans matched their initial hashes.

Additional simulated checks exposed a missing user revocation timestamp, grant drift during login evidence reads, incorrect key usage and interchangeable withdrawal and retirement records. Tests now exercise all four corrections and quarantine a conflicting import.

After review, all six patches passed 30 enrollment tests, 24 decision tests, 120 Release Identity cases and 91 Release realm cases. All 265 passed with zero skips. The fixture, guards, pins, standalone refusal and original file checks passed again. The same 11 CS0618 warnings remain. The cached Keycloak 26.6.4 Java classes also round-tripped the standard and extended user profiles and confirmed the expected import, mapping and key metadata formats.

The private operator reads root-owned input files. Its administration token is limited to the disposable realm and renewed independently for cleanup. Only the exact default user profile may be extended. The service validates the built-in browser flow and requires a unique login event for the requested session within at most 32 events. An ambiguous or larger history denies access. Independent creation evidence protects the subject on uncertain import. Partial removal evidence cannot start the next realm.

These are simulated provider results. Confirm actual profile, browser and admin event representations, protected delivery, revocation and recreation on the authorized infrastructure before any live qualification. The order remains 13.6 private transport, 13.7 independent recovery, then 13.8 isolated starts. The 13.11 rehearsal still requires 13.6, 13.9, 13.10 and corrected Works exact-commit G5 verification. Story 13.1 remains open. Story 13.2 and Step 5b remain on hold. No commit or push.

## Plan Change Log

## Review Triage Log

Quick review found four high and two medium issues. All six reproduced with simulated responses. Each went to a local patch. No low, false, uncertain or deferred findings.

| Finding | Verdict | Route and evidence |
|---|---|---|
| Derived web origin | High | Patch. Keycloak derives an origin when the import omits it. Preflight rejected even the approved HTTPS origin. Check that exact value and reject additional origins. |
| Initial profile | High | Patch. The cached 26.6.4 default has four standard attributes. The read-only prefix alone cannot add the three managed attributes. Journal, extend only the default profile and read it back before importing the user. |
| Direct authentication | High | Patch. The code flow passed under a different browser flow without credential evidence. Corroborate local password authentication using effective executions and bind the login event to the session. |
| Login history | Medium | Patch. Keeping the previous event prevented the next direct login. Match the requested session uniquely within bounded history. |
| Lost import conflict | High | Patch. A lost conflict response left an intent that could authorize removal by ID and username alone. Corroborate original creation before mutation. |
| Partial removal | Medium | Patch. Losing the session response discarded the independently observed user absence. Preserve partial results without declaring retirement. |

## Design Notes

Use a protected infrastructure handoff for each start. Keycloak partial import supports an explicit user ID with collision refusal. Session membership alone cannot establish direct login. Correlate it with successful realm login events. Separate durable verification of retired IDs from current access reads.

## Verification

Run the [13.5 enrollment and Release realm checks](story-enroll-and-revoke-the-ordinary-registry-subject.md#verification) and [13.4 fixture, decision and Release Identity checks](story-verify-protected-registry-decisions-in-the-operator-service.md#verification) under run-with-temp with direct copies, SDK 11.0.100 and cached packages. Require actual discovery and zero skips. Recheck guard hashes, Builds pins, inert standalone refusal and original file hashes. Offline evidence confers no qualification.
