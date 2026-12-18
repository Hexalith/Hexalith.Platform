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
review: thorough
review_source: pinned
lenses_ran: [blind-hunter, edge-case-hunter, verification-gap, intent-alignment]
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
- [x] `infrastructure/identity-event-exporter/preflight/verify_preflight.py` -- Build the offline verifier and canonical freezer/rehasher using Python’s standard library and OpenSSH for appointed monitor signatures enforcing duplicate-key refusal, pinned-input digests, monitor independence, 12-binding completeness/withholding, placement-map independence, Story 4.14 holds, canonical freeze digest, and changed-input invalidation -- Enforces R3, R15, and C2 offline.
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

### 2026-12-18 resumed review

- Preserved the approved intent and prior implementation. Reviewed the resumed edits separately from unrelated work since the original baseline. The starting checkout was `dcfba0577785beb965b788b1aa57727d7a18aa40`.
- Anchored the two accepted Story 4.29 revisions and the original receipt and observations in the verifier. Checked the five evidence files against Git. The receipt binds the archive and both rendered profiles. Checked each declared byte count against the archive itself.
- Pinned the exact Story 4.14 checklist digest from `custody/provisioning/review-index.json` and required matching hold values and JSON types. Kept all reviewed source records unchanged.
- Required whole-string digests, finite JSON numbers and at most 128 nested containers. Invalid paths and unreadable files now produce structured refusals. Frozen checks require fresh review on failure. Conflicting modes and unused or repeated value options fail before file access.
- Updated the role summaries in the draft and Administrator brief. Documented the retained evidence, monitor separation, placement and CLI rules in the preflight README. Corrected the task description to include the existing OpenSSH dependency.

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

### 2026-12-18 thorough review

The four reviews covered the resumed verifier and test changes, the full Story 4.30 packet, its acceptance criteria and the offline checks. The table records individual findings, including independently reported duplicates.

| Lens | Verdict | Route | Evidence and resolution |
| --- | --- | --- | --- |
| Blind | Medium | Patch | In-memory tuples could bypass nesting checks and serialize as arrays. Reject non-JSON values and non-string object keys. |
| Blind | Medium | Patch | Empty containers could exceed the documented limit by one. Count containers and test empty and populated leaves at levels 128 and 129. |
| Blind | Medium | Patch | A non-regular Administrator key could block a read before signature verification. Apply the regular-file check to the external key. |
| Blind | Medium | Patch | The read helper lost the missing pin’s path. Restore the relative path in refusal details. |
| Blind | Medium | Patch | Repeated CLI values could replace an earlier file, digest or trust key. Reject repeated value options during parsing. |
| Blind | Medium | Patch | A withheld fixture could mask the frozen nesting guard. Test a canonical frozen payload with a matching digest on both sides of the limit. |
| Blind | Low | Patch | Exit codes alone did not establish rejection before I/O. Assert that conflicting CLI options leave reads and opens untouched. |
| Blind | Medium | Patch | The mocked first failing pin missed the separate offline citation read. Remove a previously valid citation and check freeze and rehash refusals. |
| Edge | Medium | Patch | Confirmed the empty 129th container escaped the first guard. Applied the same container-count correction. |
| Edge | Medium | Patch | Nested tuples reached copying without validation. Reject them before copying. |
| Edge | Medium | Patch | Resolving a missing directory followed by a parent segment could select another file. Refuse parent segments in repository pins. |
| Edge | Medium | Patch | Repeated manifest, frozen path and digest arguments had last-value semantics. Test each repeated option. |
| Edge | Medium | Patch | Missing pin details lost the original relative path. Test the returned path. |
| Edge | Low | Documentation | The earlier task described Python alone. Completed appointments already require OpenSSH under the recorded signature decision. Corrected the task. |
| Edge | High | Patch | The retained request and Story 4.19 fixtures could be cited as owner reports. Include all ten draft pins in the historical exclusion. |
| Edge | High | Patch | The appointment’s operator and cleanup exclusions covered principals only. Enforce owner separation too. |
| Verification | High | Patch | Invalid syntax or scope masked the reviewed digest check. A valid one-byte descriptive edit passes only under its own new digest. |
| Verification | High | Patch | Other draft blockers masked the pending appointment. Confirm it alone withholds a complete synthetic packet. |
| Verification | Medium | Patch | Missing numeric ceilings lacked independent tests. Remove each of eight budgets with an updated binding digest. |
| Verification | High | Patch | No test used a current pin for a historical owner report. Substitute each historical input in turn. |
| Verification | High | Patch | Missing `ratifiedMaximumMs` produced a misleading null report. Require explicit null fields and inspect the canonical payload. |
| Verification | High | Patch | Confirmed the pending request and both Story 4.19 files escaped the historical exclusion. Covered all three through the full pin set. |
| Intent | High | Patch | Report and bytes could diverge on an omitted maximum. Reject omission before freeze and verification. |
| Intent | Medium | Patch | The attempt and placement summaries omitted the recovery observer and evidence custodian respectively. Added both to their rows and checked the reported roles. |
| Intent | False | Reject | Automated authentication of report contents is outside the chosen structured evidence design. The reviewer reads each report before clearing its gap. The verifier checks the reference, digest, claims, owner and scope. |
| Intent | High | Patch | The signed sink key could be absent from the reviewed map. Match the exact key against the sink dependencies and test an otherwise consistently updated map. |
| Intent | Medium | Patch | The mutation loop sampled eight pins. It now visits every pin in the complete synthetic packet. |
| Intent | False | Reject | A missing mandatory pin raises a structured refusal before completeness evaluation. No digest is emitted. The matrix requires refusal on missing pins and a gap report for valid incomplete packets. |
| Intent | False | Reject | Build parity and legacy checks are separate verification commands by design. All were executed after the changes. |

## Design Notes

Keeping the preflight packet and verifier in `infrastructure/identity-event-exporter/preflight/` avoids touching Story 4.29's `FILES` list in `build.py`, preserving exact `sourceSha256` and `.pyz` reproducibility. The checked-in `attempt-manifest.draft.json` remains withheld (`frozenManifestSha256: null`) because real Keycloak/PostgreSQL integration, S3 adapter/custody bindings, monitor appointment, failure-domain map, access scope, workload envelope, and disposal proof are unprovided owner inputs; complete-freeze, rehash, and tamper tests operate solely on synthetic fixtures in `test_preflight.py`.

## Verification

**Commands:**
- `run-with-temp python3 -B infrastructure/identity-event-exporter/preflight/verify_preflight.py` -- expected: exits 0, reports `WITHHELD_INCOMPLETE_EVIDENCE`, 12 unresolved bindings, pending monitor appointment, valid pinned digests, holds intact.
- `run-with-temp python3 -B -m unittest discover -s infrastructure/identity-event-exporter -p 'test_*.py' -v` -- expected: 27 Story 4.29 tests + all Story 4.30 preflight tests pass, 0 skips.
- `run-with-temp bash -eu -c 'c=infrastructure/identity-event-exporter; python3 -B "$c/build.py" --output "$TMPDIR/c"; for f in build-receipt.json isolated-offline.json staging-intended.json identity-event-exporter.pyz; do cmp "$TMPDIR/c/$f" "$c/evidence/$f"; done; "$TMPDIR/c/identity-event-exporter.pyz" demo --workspace "$TMPDIR/s" --evidence "$TMPDIR/o.json"; cmp "$TMPDIR/o.json" "$c/evidence/observations.json"; "$TMPDIR/c/identity-event-exporter.pyz" replay "$c/evidence/observations.json" --state "$TMPDIR/m.sqlite"'` -- expected: exits 0, byte-for-byte match.
- `run-with-temp python3 -B _bmad-output/specs/spec-identity-event-capture-lag-measurement/verify_synthetic_evidence.py` -- expected: exits 0, 30 fixture verdicts match, 13 template bindings unresolved, Story 4.14 holds unchanged.
- `run-with-temp python3 -B _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/provisioning/check_package.py` -- expected: exits 0, 17 planned denials, 0 live checks, Stage 1 held.

## Code Review

### 2026-12-17

**Code review complete.** 5 `decision-needed`, 19 `patch`, 0 `defer`, 1 rejected.

The review covered all eight Story 4.30 files in two chunks. It found 12 high-severity, 11 medium-severity, and one low-severity issue. The checked-in draft withheld freeze with twelve unresolved bindings and ten verified pins. All 43 offline tests passed. The Story 4.29 rebuild and replay matched the retained artifacts, the Story 4.19 replay matched 30 fixture verdicts, and the Story 4.14 package check reported 17 planned denials and zero live checks.

- [x] [Review][Patch] Freeze accepts incomplete technical evidence. A generic binding and an unrelated pinned file can clear the missing-evidence gate. Validate each row against its required fields and owner-backed proof, including per-producer Keycloak/PostgreSQL evidence and both S3 delivery and fenced-publication obligations. Add one-proof-at-a-time refusal cases. [infrastructure/identity-event-exporter/preflight/verify_preflight.py:869] [infrastructure/identity-event-exporter/preflight/test_preflight.py:199] [infrastructure/identity-event-exporter/preflight/test_preflight.py:42]
  1. Require a structured, attempt-scoped proof record that names the accountable owner, exact artifacts, required claims, and immutable reviewed evidence for each binding.
  2. Keep owner proof in an independently reviewed dossier and freeze only with a separate digest-bound reviewer record attesting every required binding.
  Use structured proof records. They let the verifier report the exact missing binding and owner while the referenced evidence stays available for human review.

- [x] [Review][Patch] The Administrator appointment lacks attributable evidence. A pinned file of any kind can stand in for the appointment, and the authority is a caller-provided string. Require reviewable Administrator evidence that names the exact owner and principal, with a value-free credential reference. [infrastructure/identity-event-exporter/preflight/verify_preflight.py:548]
  1. Bind an Administrator-approved appointment record from an existing immutable decision channel, with the exact attempt, owner, principal, and permissions scope.
  2. Require a separate signed appointment artifact with an explicitly enrolled Administrator verification key.
  Use an existing immutable decision channel. The story requires Administrator attribution, and the packet can bind the decision without introducing a signing system.

- [x] [Review][Patch] The reviewed dependency map is unbound to the actual proof paths. Disjoint labels can certify an unrelated destination or leave the read/decrypt route and primary-loss claim unchecked. Tie the map to the exact evidence destination, sink, checkpoint and observer bindings, and keep the proof limit explicit. [infrastructure/identity-event-exporter/preflight/verify_preflight.py:683] [infrastructure/identity-event-exporter/preflight/verify_preflight.py:712]
  1. Put exact destination, sink, checkpoint, and observer identifiers and dependency-map proof in the structured binding records, and cross-check them when freezing.
  2. Preserve the current manifest shape and require a separately reviewed placement record bound to the packet identities and proof limits.
  Require exact identifiers and the reviewed map in the structured bindings. This lets the freeze check confirm the map covers the actual evidence destination and read/decrypt route.

- [x] [Review][Patch] Provider identities are unbound to their technical rows. The verifier will accept an arbitrary pinned path for each provider role. Check its ID and artifact digest against the corresponding reviewed binding and role-specific integration evidence. [infrastructure/identity-event-exporter/preflight/verify_preflight.py:903]
  1. Require a structured, attempt-scoped proof record that names the accountable owner, exact artifacts, required claims, and immutable reviewed evidence for each binding.
  2. Keep owner proof in an independently reviewed dossier and freeze only with a separate digest-bound reviewer record attesting every required binding.
  Use structured binding records so provider identity can be checked against the exact artifact and evidence for each role.

- [x] [Review][Patch] Technical evidence can belong to a different attempt. Run and attempt IDs are checked only for presence. Require the bindings and applicable evidence to declare and match their reviewed run and attempt scope. [infrastructure/identity-event-exporter/preflight/verify_preflight.py:820]
  1. Require a structured, attempt-scoped proof record that names the accountable owner, exact artifacts, required claims, and immutable reviewed evidence for each binding.
  2. Keep owner proof in an independently reviewed dossier and freeze only with a separate digest-bound reviewer record attesting every required binding.
  Use structured binding records that declare scope so the verifier can bind evidence to the selected run and attempt.

- [x] [Review][Patch] Detached authorization depends on the supplied template [infrastructure/identity-event-exporter/preflight/verify_preflight.py:289]
  A matched replacement template can remove the guard for row 13. Anchor the reviewed checklist and explicitly require row 13 to carry the detached authorization identity and null fields. Verify this guard with a repinned template test.
- [x] [Review][Patch] Story 4.29 acceptance is not independently anchored [infrastructure/identity-event-exporter/preflight/verify_preflight.py:312]
  Receipt, profiles, observations, and executable are checked against caller-supplied pins. Anchor the accepted revision and evidence independently, and test that a consistently repinned substitute is refused.
- [x] [Review][Patch] The exact Story 4.14 checklist is unverified [infrastructure/identity-event-exporter/preflight/verify_preflight.py:261]
  The hold check accepts any 17 unique actor-operation pairs and any all-null reference map. Compare with the exact reviewed hold record or its existing review-index digest and test a well-formed substituted case.
- [x] [Review][Patch] Monitor access is not scoped to the isolated attempt [infrastructure/identity-event-exporter/preflight/verify_preflight.py:479]
  Read-only operation tokens pass even if the declared realm or prefix falls outside the attempt. Bind the permissions scope and exclusions to the selected run resources and add a scope-refusal test.
- [x] [Review][Patch] Required monitor verdict capabilities are unchecked [infrastructure/identity-event-exporter/preflight/verify_preflight.py:457]
  The verifier accepts a partial operations map and does not check the verdict read set or invariant. Require the capabilities and declaration needed for independent E = D = C replay.
- [x] [Review][Patch] Placement checks omit shared site or power [infrastructure/identity-event-exporter/preflight/attempt-manifest.draft.json:89]
  The execution plan requires mapping power and site dependencies. Include both in the reviewed map and reject overlap with the disposable primary.
- [x] [Review][Patch] Writing frozen bytes can overwrite bound inputs [infrastructure/identity-event-exporter/preflight/verify_preflight.py:1133]
  An unconditional write can clobber the manifest or any pinned input after its digest was verified, even through an alias. Write to a new file without overwriting existing bytes.
- [x] [Review][Patch] Documented freeze output expands TMPDIR too early [infrastructure/identity-event-exporter/preflight/README.md:60]
  The caller expands the path before run-with-temp exports its job directory, and the two calls cannot share a disposable directory.
- [x] [Review][Patch] Missing evidence checklist omits pre-freeze requirements [infrastructure/identity-event-exporter/preflight/attempt-manifest.draft.json:250]
  The draft and brief omit expected per-replica identities, exact common-cut epoch and cursors, workload ceilings, and independent monitor continuity and replay proofs from their owner requests.
- [x] [Review][Patch] Handoff edits historical pending appointment evidence [_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/administrator-review-s430-measurement-preflight.md:49]
  The brief directs the Administrator to edit the same record retained as pending evidence.
- [x] [Review][Patch] Access scope omits sink service owner accountability [infrastructure/identity-event-exporter/preflight/attempt-manifest.draft.json:589]
  The access-policy checklist names the storage/key custodian without naming the sink service owner.
- [x] [Review][Patch] Artifact size compares declarations and omits actual size [infrastructure/identity-event-exporter/preflight/verify_preflight.py:336]
  All three declarations can agree on the wrong length.
- [x] [Review][Patch] Hold field type substitutions compare equal [infrastructure/identity-event-exporter/preflight/verify_preflight.py:248]
  Numeric values can be accepted in place of boolean flags or the integer count.
- [x] [Review][Patch] Malformed JSON can escape structured refusal [infrastructure/identity-event-exporter/preflight/verify_preflight.py:168]
  Reject nonfinite values, and handle parser or validator recursion limits consistently. Both normal verification and frozen rehash should report a refusal.
- [x] [Review][Patch] Invalid paths and failed pinned reads bypass the rehash refusal [infrastructure/identity-event-exporter/preflight/verify_preflight.py:187]
  Convert invalid path and input read failures to the expected structured error, retaining fresh-review-required semantics for frozen checks.
- [x] [Review][Patch] CLI mode arguments can be silently ignored [infrastructure/identity-event-exporter/preflight/verify_preflight.py:1114]
  Freeze and verification can be requested together and mode-specific arguments can be passed in other modes.
- [x] [Review][Patch] Canonical-byte tests share the production implementation [infrastructure/identity-event-exporter/preflight/test_preflight.py:508]
  The test hashes bytes with the same digest helper and rehashes them using the same serializer without testing valid noncanonical bytes.
- [x] [Review][Patch] Monitor separation tests mask the principal registry check [infrastructure/identity-event-exporter/preflight/test_preflight.py:295]
  Explicit exclusions repeat the registry identities used to test overlap.
- [x] [Review][Patch] Digest format accepts a final newline [infrastructure/identity-event-exporter/preflight/verify_preflight.py:153]
  The digest check uses a regular expression whose end anchor also accepts the position before a final newline.

#### Rejected

- Concurrent file replacement can race containment validation [infrastructure/identity-event-exporter/preflight/verify_preflight.py:225]. Rare during this offline workflow; descriptor-based traversal would add substantial complexity to address a concurrently modified checkout.

### 2026-12-18 decision implementation

Selected structured owner evidence in the twelve existing rows and verification of a detached Administrator appointment in the `hexalith-s430-monitor-appointment` OpenSSH namespace. Each owner report records which claims it covers and binds the exact attempt and reviewed binding digest. Provider identity and placement checks compare the exact resources, dependency map and read/decrypt route. The verifier takes the independently approved Ed25519 public key from outside the packet repository. The pending request remains pinned as historical evidence.

All 45 exporter and preflight tests passed. The checked-in draft withheld freeze with twelve unresolved bindings, ten verified pins, and the monitor appointment pending. The Story 4.29 rebuild and replay matched the retained artifacts byte for byte. The Story 4.19 synthetic replay matched all 30 verdicts, and Story 4.14 reported all 17 access checks outstanding with Stage 1 held. At this checkpoint, eight review items remained open.


### 2026-12-18 final offline verification

All eight remaining review patches are complete. The new regression cases reproduced failures before the fixes. All five commands in Verification passed after the thorough review.

| Check | Result |
| --- | --- |
| Draft | `WITHHELD_INCOMPLETE_EVIDENCE`, 10 verified pins, 12 unresolved technical bindings with responsible roles, appointment pending, placement unresolved |
| Unit suite | 61 passed, 0 skipped. The 27 exporter tests and 34 preflight tests include 16 new preflight tests. |
| Story 4.29 | Receipt, executable, both profiles and observations matched byte for byte. All seven synthetic observations reconciled. |
| Story 4.19 | All 30 expected synthetic verdicts matched. All 13 attempt prerequisites remain unresolved. |
| Story 4.14 | 20 inputs checked, 8 synthetic version cases passed, 17 planned denials outstanding, 0 live tests, no authorization and no Stage 1 release |

The real packet remains unfrozen. `frozenManifestSha256=null`, `runReady=false`, `ratifiedMaximumMs=null` and detached authorization remains unset. Story 4.14 stays in progress. Provisioning, live qualification, credential issuance, Stage 1 and Scaleway `fr-par` remain on HOLD. Replacement approval remains absent and all downstream gates remain closed. Only disposable synthetic fixtures exercised successful freeze and rehash. Owner evidence review, isolated execution and runtime qualification remain outstanding.
