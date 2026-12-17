---
title: "Story 4.29 · Prepare the two-stream identity-event exporter candidate offline"
type: feature
ticket: 29
created: '2026-12-17'
status: done
baseline_revision: '8d274cf97b9d87156cfb9a122f0bb70ebe6d90e0'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/specs/spec-identity-event-capture-lag-measurement/solution-design-story-4-19.md
  - _bmad-output/specs/spec-identity-event-capture-lag-measurement/attempt-manifest.template.json
  - docs/contracts/realm-contract-v1.md
  - src/Hexalith.Platform.Composition/Declarations/realm-contract.v1.json
---

<frozen-after-approval reason="human-owned intent">

## Intent

**Traces:** R3 (isolation), R15 (identity events).

**Problem:** Story 4.19 needs a staging-intended exporter that can prove complete two-stream capture before Story 4.9 considers a lag bound.

**Approach:** Bind one retained Keycloak/PostgreSQL route, versioned S3 checkpoint protocol and read-only rolling observer to a reproducible offline candidate. Exercise their component boundaries with synthetic identities, disposable storage and deterministic faults.

## Boundaries & Constraints

**Always:** Keep attempt readiness false, the maximum null, the independent monitor owner pending, Story 4.14 in progress and its four holds and 17 outstanding access checks in effect. Keep the Scaleway fr-par hold, replacement approval absent and every downstream gate closed.

**Never:** Use live infrastructure, Story 4.14 resources or incident/recovery credentials. Leave Story 4.19 final qualification gated by Story 3.4, Story 4.9 ratification and EventStore’s admission predicate including the tenant-lifecycle clause. An isolated attempt requires separate Administrator authorization over a frozen manifest with every exact binding.

## I/O & Edge-Case Matrix

| ID | Input / State | Expected behavior |
| --- | --- | --- |
| R15 | Synthetic removal, observed reversal, login and logout | Join separate effect and source records by stable scope and operation identity. |
| R15 | Unwitnessed reversal, unresolved timeout, missing mandatory event or ambiguous key | Refuse progress and preserve the preceding proven cut. |
| R15 | Concurrent and quiet cuts, timestamp ties across pages | Close admin and user streams together with exact keyset pagination. |
| R15 | Delayed producer, older pending removal, retention loss or reset | Hold the frontier, including when a newer login is visible. |
| R15 | Lost event or head acknowledgements and restart before event commit, before checkpoint, after checkpoint | Resolve exact versions and accepted lineage from persisted state with fresh components. |
| R15 | Stale writer, wrong version or unexplained objects | Refuse publication or monitor advancement. |
| R15 | Restart and observation gap | Retain historical frontier and original age, report unavailable during the gap and record it as inconclusive after catch-up. |

</frozen-after-approval>

## Code Map

- `infrastructure/identity-event-exporter/` holds the new candidate, provider boundaries and component harness. Keep composition declarative. Existing Keycloak policy SPIs serve different paths.
- `PlatformLocalRealm.cs` renders v1 event booleans. Historical Story 4.1 inventory provides confirmed image digests. Render an event-specific offline configuration from the pinned input.
- `docs/contracts/attempt-store-v1.md` describes the existing conditional head pattern. Story 4.19 targets an independently administered versioned S3 general-purpose bucket.
- `_bmad-output/specs/spec-identity-event-capture-lag-measurement/verify_synthetic_evidence.py` and its fixtures preserve the measurement refusals and monitor boundary.

## Tasks & Acceptance

**Execution:**

- [x] `infrastructure/identity-event-exporter/` — implement a retained, realm-scoped generation barrier and reader with stable IDs, bounded keyset pages, independently witnessed effect joins and fail-closed closure. Model the covered producer/transaction integration offline and document the exact owner hook and deployment proof still needed.
- [x] `infrastructure/identity-event-exporter/` — build create-only versioned object and fenced head components using the same API boundary intended for S3, with separate read-only observer clients. Store exact generation references and compare active epoch and predecessor through a single head CAS. Reconcile uncertain acknowledgements with exact readback.
- [x] `infrastructure/identity-event-exporter/` — add component tests for the matrix and generate replayable synthetic evidence, using separate observations of source, versions and head. Run the existing fixture verifier.
- [x] `infrastructure/identity-event-exporter/` — build a reproducible executable candidate and retain its full baseline HEAD, source/build/artifact digests, rendered settings, parity review, selected service persistence contract and later independent read/decrypt plan.

**Acceptance Criteria:**

- R15: When building offline, the package shall render the confirmed pins, bind its revision and digest to both settings profiles and identify excluded staging regimes.
- R15: When all effects and both retained streams prove closure at one horizon, the observer shall independently reconcile source, version inventory and authoritative checkpoint membership.
- R15: When the writer restarts or loses a response after commit, the replacement shall reconcile from durable state with the original age.
- R3: When the component harness finishes, it shall retain sanitized replayable evidence and leave every authorization and ratification gate held.

## Implementation Notes

The retained executable, settings and build receipt rebuild byte for byte against the confirmed repository inputs. The offline provider components use disposable SQLite and the same retained-source, versioned-object and publication contracts proposed for later provider integration. The independent monitor replays seven sanitized observations from observed source, inventory and exact versions. Component tests include a real conditional-head race in the fixture and refusal before a publisher can bind an unreadable event version.

For the I/O matrix, the test suite covers effect joins and stable keys, witnessed reversals and refusal paths, active and quiet cuts, delay and retention/reset, restart and uncertain-write recovery, and unavailable and historical verdicts. The retained demo covers the lost event acknowledgement and restart before checkpoint. The original 29 fixture verdicts still match. A thirtieth fixture exercises refusal when effect proof predates its claimed effect. The replay still reports 13 unresolved bindings.

| Offline acceptance check | Verified result |
| --- | --- |
| 1. Baseline and parity | Exact image and realm inputs, candidate source and build identities, and retained executable and settings reproduced byte for byte. The parity matrix records excluded regimes and the package marks staging qualification false. |
| 2. Effects and stable joins | Synthetic group removal, witnessed reversal, login and logout reconcile. Unwitnessed reversal, unresolved timeout, missing mandatory event and ambiguous identity each refuse. |
| 3. Shared horizon | Active and quiet common cuts, timestamp ties, concurrent source writes, delayed producers, retention loss and reset are exercised. An older pending removal withholds the rolling frontier across registration generations. |
| 4. Exact versions and recovery | Independent inventory and readback validate create-only versions and checkpoint lineage. Lost responses, three restart boundaries, stale writers, wrong versions and unexplained objects are exercised. The runbook retains the S3 persistence contract and later independent read/decrypt plan. |
| 5. Evidence and holds | Seven rolling observations replay, preserving first verified ages, prior frontier and pending age through gaps. Twenty-seven component tests and thirty legacy-fixture verdicts matched. The Story 4.14 verifier reported 17 outstanding access checks and zero live checks. |

## Plan Change Log

- The Administrator accepted the offline evidence in `40e35a7a196b9178d38d519f34d9391cd03f052d` after exact-commit replay reproduced the artifact, settings, build receipt and observation ledger. The replay matched seven observations and 30 fixture verdicts, and all 27 component tests passed.
- [Story 4.30, offline measurement preflight](story-prepare-the-isolated-identity-event-measurement-preflight-offline.md) takes the accepted candidate forward. The monitor appointment, provider integration evidence and separate authorization over the frozen manifest remain pending.

## Review Triage Log

Quick review classified four high, five medium, zero low, zero false and zero unverified findings.

| Verdict | Route | Evidence and correction |
| --- | --- | --- |
| High | Patch | Effect time can invert registration order across generations. Preserve unproven operation starts at the monitor and hold a cut over earlier unproven work. |
| High | Patch | A same-generation takeover can disappear when its exact head version is lost. Bind the last independently observed head to the next accepted ancestry. |
| High | Patch | A membership witness can postdate a claimed verdict. Check the effect and required witness at the independent verdict endpoint. |
| High | Patch | The publisher needs unique exact versions and a complete head inventory. Carry version uniqueness and off-lineage checks through publication and recovery. |
| Medium | Patch | The fixture could reuse a reversal link after a later removal. Enforce one committed reversal per witnessed removal. |
| Medium | Patch | The monitor's persisted state had only completed ages. Retain the oldest known pending start through restart and observation gaps. |
| Medium | Patch | Empty packets and absent injected fault records could pass replay. Require the evidence records before replay. |
| Medium | Patch | A resealed legacy fixture could place its claimed effect after its proof. Add a conservative endpoint check and one refusal case. |
| Medium | Patch | The initial source tests serialized all cut and write calls. Exercise the boundary with overlapping transactions against independently opened disposable connections. |

## Design Notes

Only the narrow publisher may update the head. Takeover and checkpoint publication use the same head compare-and-swap. Quiet intervals require the same producer and effect closure as active intervals. Unproved real producer coverage, custody, capacity and failure-domain independence remain excluded.

## Verification

- `run-with-temp python3 -B -m unittest discover -s infrastructure/identity-event-exporter -p 'test_*.py' -v` — component checks and sanitized evidence replay.
- `run-with-temp python3 -B _bmad-output/specs/spec-identity-event-capture-lag-measurement/verify_synthetic_evidence.py` — every existing case matches and all thirteen bindings remain unresolved.
- `run-with-temp python3 -B _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/provisioning/check_package.py` — 17 planned denials, zero live checks and Stage 1 held.
- [Build and replay](../../../../../infrastructure/identity-event-exporter/README.md#build-and-replay) — reproducible executable, receipt, profiles and evidence.
