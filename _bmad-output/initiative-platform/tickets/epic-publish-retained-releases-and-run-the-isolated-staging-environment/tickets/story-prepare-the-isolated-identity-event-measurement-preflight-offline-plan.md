---
title: "Story 4.30 · Prepare the isolated identity-event measurement preflight offline"
type: feature
ticket: 30
created: '2026-12-17'
status: built
baseline_revision: 'a94857b37ccad292e7431a18a104dd5ac0501fab'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/specs/spec-identity-event-capture-lag-measurement/attempt-manifest.template.json
  - _bmad-output/specs/spec-identity-event-capture-lag-measurement/execution-plan.md
  - _bmad-output/specs/spec-identity-event-capture-lag-measurement/measurement-evidence.md
  - infrastructure/identity-event-exporter/README.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** R3, R15, C1, C2, C3

**Problem:** Story 4.19's isolated capture-lag measurement lacks an offline preflight packet reconciling all twelve technical bindings against the accepted Story 4.29 candidate, tracking missing owner/provider evidence and the pending independent monitor appointment, and mechanically withholding incomplete or altered packets from freeze.

**Approach:** Create a value-free Story 4.30 offline preflight packet and Administrator review brief anchored to the accepted Story 4.29 candidate (`40e35a7a196b9178d38d519f34d9391cd03f052d`, landed at `622e08f957717e986a6c0f5659419ab8ef4e84bb`), explicitly withholding freeze while owner evidence and the monitor appointment are incomplete, plus an offline verifier and unit suite proving all five Story 4.30 review checks.

## Boundaries & Constraints

**Always:** Enforce C1 (preflight tooling stays under `infrastructure/`, composition stays declarative), C2 (distinguish available Story 4.29 offline evidence, missing offline owner/provider evidence with responsible roles, and proof due during the separately authorized isolated attempt), and C3 (isolation guarantees). Keep `runReady=false`, `ratifiedMaximumMs=null`, detached row `separate-authorization-absent` unset (`owner`/`binding`/`evidence` all `null`), and Story 4.14 holds verbatim (`in-progress`, `provisioning`/`liveQualification`/`credentialIssuance`/`stage1`/`scalewayFrPar` on `HOLD`, 17 outstanding access checks, `replacementApproved=false`, `downstreamGatesOpen=false`). Reconcile the draft evidence destination against the placement map for any dependency on the disposable primary.

**Never:** Modify `attempt-manifest.template.json`, `synthetic-evidence.json`, `verify_synthetic_evidence.py`, any Story 4.29 file under `infrastructure/identity-event-exporter/` (`__main__.py`, `build.py`, `common.py`, `exporter.py`, `harness.py`, `observer.py`, `source.py`, `storage.py`, `test_candidate.py`, `evidence/*`), or `_bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/provisioning/*`. Never use live infrastructure, hosted/shared services, real identities, credentials, or Story 4.14 resources. Never reach into Story 4.19 isolated execution, Story 4.9 bound ratification, Story 3.4 realm generation, or Story 4.14 provisioning/Stage 1.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| R3 | Monitor appointment | Named monitor owner, scoped principal, permissions matrix | Accepts read-only observation only, distinct from exporter and checkpoint publisher | Refuse on owner/principal overlap or any write/publish/delete authority |
| R3 | Incomplete binding | Repo draft or synthetic manifest missing any one required owner, binding, digest, or limit | Withholds freeze (`WITHHELD_INCOMPLETE_EVIDENCE`, `frozenManifestSha256=null`) naming every unresolved refusal and owner role | Refuse freeze while any gap remains |
| R15 | Provider & placement trace | Complete synthetic 12-binding manifest with limits, deferred checks, placement map | Resolves source, exporter, sink, and observer identities to pinned digests; proves evidence destination has no primary dependency | Refuse on missing limit/deferred trace or shared disposable-primary dependency |
| R3 | Complete freeze | Complete synthetic 12-binding manifest with detached row #13 unset | Emits canonical bytes and SHA-256 digest with `runReady=false`, `ratifiedMaximumMs=null`, detached row unset, and holds intact | Refuse if detached row set, `runReady=true`, `ratifiedMaximumMs!=null`, or holds drift |
| R3 | Changed input | Frozen synthetic manifest or any pinned input mutated by 1 byte | Independent rehash flags mismatch and invalidates prior review | Refuse with fresh-review-required error |
| C2 | Repo draft check | Checked-in draft, monitor request, Story 4.29 `evidence/*`, template, Story 4.14 `verification.draft.json` | Confirms all pinned digests match, 12 bindings accounted for, monitor pending, freeze withheld, and holds intact | Fail closed on hash drift, missing binding, or altered authority flag |

</frozen-after-approval>

## Code Map

- `_bmad-output/specs/spec-identity-event-capture-lag-measurement/attempt-manifest.template.json` -- Authoritative 13-row checklist and `story414` hold block; reuse exact keys, never edit (`verify_synthetic_evidence.py:246-260`).
- `_bmad-output/specs/spec-identity-event-capture-lag-measurement/verify_synthetic_evidence.py` -- Reuse `unique_fields` (L231–235) and canonical sorted-key `sha256:` JSON digest pattern (L35–37); never edit.
- `infrastructure/identity-event-exporter/build.py` -- Hashes only `FILES` (L23) and itself against `8d274cf97b9d87156cfb9a122f0bb70ebe6d90e0`; adding `preflight/` preserves Story 4.29 `.pyz` byte-for-byte.
- `infrastructure/identity-event-exporter/evidence/` -- Accepted Story 4.29 artifacts (`build-receipt.json`, `identity-event-exporter.pyz`, profiles, `observations.json`); pin exact SHA-256s.
- `_bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/provisioning/verification.draft.json` -- Authoritative Story 4.14 hold state (`uncollected`, `liveTestsAuthorized: false`, 17 `negativeCases`); read-only cross-check.
- `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/administrator-review-s414-offline-feasibility.md` -- Epic 4 Administrator review brief style reference.

## Tasks & Acceptance

**Execution:**
- [x] `infrastructure/identity-event-exporter/preflight/monitor-appointment-request.draft.json` -- Define the pending Administrator monitor appointment record and read-only permissions matrix -- Establishes R3 role separation and appointment request.
- [x] `infrastructure/identity-event-exporter/preflight/attempt-manifest.draft.json` -- Author the withheld 12-binding + detached row #13 preflight draft pinning Story 4.29 digests, template, Story 4.14 holds, available offline evidence, missing owner/provider evidence with roles, deferred isolated checks, excluded regimes, and placement-reconciliation status -- Satisfies R15 binding trace and R3 gap/withholding record.
- [x] `infrastructure/identity-event-exporter/preflight/verify_preflight.py` -- Build stdlib-only offline verifier and canonical freezer/rehasher enforcing duplicate-key refusal, pinned-input digests, monitor independence, 12-binding completeness/withholding, placement-map independence, Story 4.14 holds, canonical freeze digest, and changed-input invalidation -- Enforces R3, R15, and C2 offline.
- [x] `infrastructure/identity-event-exporter/preflight/test_preflight.py` -- Add `unittest` suite covering all six I/O matrix rows on synthetic fixtures plus the checked-in repo draft -- Proves all five Story 4.30 verification checks deterministically.
- [x] `infrastructure/identity-event-exporter/preflight/README.md` -- Document packet structure, withheld status, freeze/rehash usage, and verification commands -- Provides reproducible maintainer entry point.
- [x] `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/administrator-review-s430-measurement-preflight.md` -- Write the Administrator review brief summarizing the Story 4.29 candidate, all 12 bindings (offline evidence vs missing owner evidence vs isolated-attempt proof), monitor appointment request, evidence-destination placement check, and held gates -- Delivers human-readable Administrator review artifact.

**Acceptance Criteria:**
- R3: WHEN `verify_preflight.py` checks the repo preflight packet, it shall report `WITHHELD_INCOMPLETE_EVIDENCE`, list all 12 unresolved bindings with responsible owners, confirm monitor appointment pending, and verify `runReady=false`, `ratifiedMaximumMs=null`, detached row #13 unset, and Story 4.14 holds intact.
- R15: WHEN a reviewer inspects `attempt-manifest.draft.json` and `administrator-review-s430-measurement-preflight.md`, each of the 12 technical bindings shall cite exact Story 4.29 digests, missing offline owner/provider evidence with responsible roles, offline limits, and deferred isolated-attempt proof.
- R3: WHEN `test_preflight.py` runs under `run-with-temp`, it shall verify monitor appointment separation, single-item withholding, evidence-destination placement independence, canonical freeze/rehash with detached row unset, and fresh-review invalidation on any input mutation.
- C1, C2, C3: WHEN Story 4.29 build/replay, `verify_synthetic_evidence.py`, and Story 4.14 `check_package.py` run after the change, all Story 4.29 artifacts shall match byte for byte and all 17 Story 4.14 checks and downstream gates shall stay held.

## Implementation Notes

Assembled the withheld Story 4.30 offline preflight packet (`WITHHELD_INCOMPLETE_EVIDENCE`, `frozenManifestSha256: null`, `runReady: false`, `ratifiedMaximumMs: null`, detached row #13 unset) under [preflight](../../../../../infrastructure/identity-event-exporter/preflight/README.md) with the [Administrator review brief](../administrator-review-s430-measurement-preflight.md). All 10 pinned Story 4.29, spec-template, monitor-request, and Story 4.14 input digests verified; `unittest discover` passed 43 tests (27 Story 4.29 + 16 Story 4.30) with 0 skips; Story 4.29 build/demo/replay matched byte for byte; Story 4.19 synthetic replay matched 30 verdicts with 13 unresolved template bindings; and Story 4.14 `check_package.py` confirmed 17 planned denials, 0 live checks, and Stage 1 held.

## Plan Change Log

## Review Triage Log

Quick review (pass 1) classified 6 high, 2 medium, 0 low, 0 false, and 0 maybe-false findings.

| Verdict | Route | Evidence and action |
| --- | --- | --- |
| High | Patch | `verify_preflight.py` never required `manifest["principals"]` to be populated for freeze and skipped separation checks when entries were `null` or missing. Require all five named principal entries (`operator`, `exporter`, `checkpointPublisher`, `independentMonitor`, `cleanupOwner`) before freeze and always enforce monitor owner/principal distinctness and registry match. |
| High | Patch | `_validate_evidence_entries`, `verify_monitor_appointment`, and `evaluate_bindings_and_providers` allowed unpinned `evidence` references/paths, unpinned `appointmentEvidence`, and omitted `providerIdentities.*.artifactPath`, weakening R15 trace and R3 tamper detection. Require every owner evidence path/reference, monitor `appointmentEvidence`, and all four `providerIdentities.*.artifactPath` values to be pinned in `pinnedInputs` with matching digests. |
| High | Patch | `verify_manifest` ignored `frozenManifestSha256` on `FROZEN_FOR_REVIEW`, and `freeze_manifest` did not validate incoming `freezeStatus`/`frozenManifestSha256`. Require `frozenManifestSha256 is None` on `FROZEN_FOR_REVIEW` in `verify_manifest` and validate incoming freeze header fields in `freeze_manifest`. |
| High | Patch | `_is_readonly_operation` used a prefix check plus partial token blocklist that accepted unlisted mutating verbs/inflections (e.g., `read-and-overwrite-head`). Replace it with a closed domain-keyed allowlist of exact permitted read-only operations. |
| Medium | Patch | `row["binding"]` completeness only rejected `None`, empty strings/dicts, and top-level `None` dict values, letting empty lists, empty nested strings, or nested `null` placeholders pass. Validate `row["binding"]` recursively to reject `None`, blank strings, and empty lists/dicts at any depth. |
| High | Patch | `verify_story429_and_template` and `verify_monitor_appointment` omitted `build-receipt.json` `renderedSettingsSha256` checks, profile `candidate`/`stagingQualified` checks, monitor `verdictBoundary.offlineCandidateSha256`, and `manifest["downstreamGates"]` hold checks. Enforce all four cross-checks fail-closed. |
| Medium | Patch | Unchecked dict/list indexing, string concatenation, and `set()`/`tuple()` conversions on malformed JSON inputs could raise raw `KeyError`/`TypeError`/`AttributeError` instead of `PreflightRefusal`. Validate types before indexing/iterating so malformed or tampered inputs always return structured refusals. |
| High | Patch | Placement reconciliation omitted TLS/trust-root dependencies (`tlsTrustRoots`), silently dropped malformed items in `_extract_placement_sets`, and skipped sink/observer schema and overlap checks when `UNRESOLVED_PLACEMENT_PENDING`. Add `tlsTrustRoots` across draft, verifier, tests, and review brief; refuse malformed list items; and validate all four placement blocks in both states. |

## Design Notes

Keeping the preflight packet and verifier in `infrastructure/identity-event-exporter/preflight/` avoids touching Story 4.29's `FILES` list in `build.py`, preserving exact `sourceSha256` and `.pyz` reproducibility. The checked-in `attempt-manifest.draft.json` remains withheld (`frozenManifestSha256: null`) because real Keycloak/PostgreSQL integration, S3 adapter/custody bindings, monitor appointment, failure-domain map, access scope, workload envelope, and disposal proof are unprovided owner inputs; complete-freeze, rehash, and tamper tests operate solely on synthetic fixtures in `test_preflight.py`.

## Verification

**Commands:**
- `run-with-temp python3 -B infrastructure/identity-event-exporter/preflight/verify_preflight.py` -- expected: exits 0, reports `WITHHELD_INCOMPLETE_EVIDENCE`, 12 unresolved bindings, pending monitor appointment, valid pinned digests, holds intact.
- `run-with-temp python3 -B -m unittest discover -s infrastructure/identity-event-exporter -p 'test_*.py' -v` -- expected: 27 Story 4.29 tests + all Story 4.30 preflight tests pass, 0 skips.
- `run-with-temp bash -eu -c 'c=infrastructure/identity-event-exporter; python3 -B "$c/build.py" --output "$TMPDIR/c"; for f in build-receipt.json isolated-offline.json staging-intended.json identity-event-exporter.pyz; do cmp "$TMPDIR/c/$f" "$c/evidence/$f"; done; "$TMPDIR/c/identity-event-exporter.pyz" demo --workspace "$TMPDIR/s" --evidence "$TMPDIR/o.json"; cmp "$TMPDIR/o.json" "$c/evidence/observations.json"; "$TMPDIR/c/identity-event-exporter.pyz" replay "$c/evidence/observations.json" --state "$TMPDIR/m.sqlite"'` -- expected: exits 0, byte-for-byte match.
- `run-with-temp python3 -B _bmad-output/specs/spec-identity-event-capture-lag-measurement/verify_synthetic_evidence.py` -- expected: exits 0, 30 fixture verdicts match, 13 template bindings unresolved, Story 4.14 holds unchanged.
- `run-with-temp python3 -B _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/provisioning/check_package.py` -- expected: exits 0, 17 planned denials, 0 live checks, Stage 1 held.
