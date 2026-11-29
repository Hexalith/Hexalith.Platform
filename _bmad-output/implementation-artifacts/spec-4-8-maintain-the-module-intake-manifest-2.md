---
title: '4.8 Admit attested Hexalith module release and reconcile intake'
type: 'feature'
created: '2026-11-29'
status: 'done'
baseline_commit: '862391e4d216f8f88493c860798e968da2522952'
route: 'dispatch'
review_loop_iteration: 0
story_key: '4-8-maintain-the-module-intake-manifest'
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-4-context.md'
  - '{project-root}/docs/contracts/module-intake-v1.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Story 4.8 stayed `in-progress` after Slice 1 (`spec-4-8-maintain-the-module-intake-manifest.md`) because no Hexalith module had a Builds-attested OCI image; `eng/module-intake.json` has `attestation: null` on every entry and lags `eng/owner-packages.lock.json`. Builds `domain-release.yml` (`v6.8.2`+) now emits SLSA v1 OCI provenance, and `Hexalith.EventStore` `v5.7.1` already publishes a live attested image index.

**Approach:** Append all four current owner releases (`eventstore 5.7.1` with its Builds attestation identity; `tenants 8.1.1`, `memories 4.1.5`, and `parties 4.0.3` with `attestation: null`) to `eng/module-intake.json` via `eng/module_intake.py add`, prove live positive admission and negative altered-identity refusals on EventStore `5.7.1` plus `attestation-missing` refusals on the 10 unattested images, record admission evidence, and close Story 4.8 while keeping Memories/Tenants/Parties attestation adoption deferred for Story 4.12.

## Boundaries & Constraints

**Always:**
- Preserve append-only history in `eng/module-intake.json`; never edit or delete existing release entries (`eng/module_intake.py --check`).
- Pin exact `.nupkg` SHA-256 digests, multi-arch OCI index digests, owner release commit SHA, v2 declaration SHA-256/changeClass, and exact attestation identity (`workflow`, `ref`, `buildsWorkflow`, `buildsSha`) for `eventstore 5.7.1`.
- Fail closed on live admission: run `admit` with a checksum-verified temporary GitHub CLI (`>= 2.49.0`, since local `/usr/bin/gh` is `2.46.0`); never mutate system binaries or commit temporary tools.
- Keep all edits inside `Hexalith.Platform`; never modify `Hexalith.Builds` or owner module repositories.

**Decisions (User, 2026-11-29):**
- Append all four current releases (`eventstore 5.7.1` attested; `tenants 8.1.1`, `memories 4.1.5`, `parties 4.0.3` with `attestation: null`) and close the Story 3.5 intake/lock drift deferral.
- Mark Story 4.8 `done` in `sprint-status.yaml` once EventStore `5.7.1` passes live admission; resolve the Builds and EventStore deferrals and keep Memories, Tenants, and Parties attestation adoption open in `deferred-work.md` as Story 4.12 prerequisites.
- Leave `eng/module_intake.py`, `eng/test_module_intake.py`, and `docs/contracts/module-intake-v1.md` unchanged (do not add `subject.name` enforcement in this slice).

**Never:** Modify `eng/module_intake.py`, `eng/test_module_intake.py`, or `docs/contracts/module-intake-v1.md`. Build Story 4.12 publication or write release records. Scan images (5.5). Fake or substitute attestations for unattested releases (`Tenants 8.1.1`, `Memories 4.1.5`, `Parties 4.0.3` return HTTP 404 on GitHub's attestations API).

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
| --- | --- | --- | --- |
| Admit attested EventStore `5.7.1` | `admit eventstore 5.7.1 registry.hexalith.com/eventstore` against canonical manifest | Exit 0; JSON receipt with `sha256:53640586…2088` and all 8 certificate fields | — |
| Altered EventStore identity | Temp manifest mutating `workflow`, `ref`, `buildsWorkflow`, or `buildsSha` one at a time | Refused; empty stdout | Non-zero; `attestation-mismatch` naming differing field(s) |
| Unattested current releases | `admit` on all 10 image indexes of `tenants 8.1.1`, `memories 4.1.5`, `parties 4.0.3` (plus public API 404 check) | Refused; empty stdout | Non-zero; `attestation-missing` |
| Unsupported local `gh` | `admit eventstore 5.7.1 registry.hexalith.com/eventstore` with `/usr/bin/gh` `2.46.0` | Refused; empty stdout | Non-zero; `attestation-unverified` |
| Append-only & chain check | `module_intake.py --check` against `HEAD` | Exit 0; prior entries unchanged, SemVer order & `additive` chain valid | Non-zero on edit/drift |

</frozen-after-approval>

## Code Map

- `eng/module-intake.json` -- append-only manifest (`eventstore 5.4.0`, `tenants 8.0.4/8.1.0`, `memories 4.1.0`, `parties 4.0.1`; all `attestation: null`).
- `eng/module_intake.py` -- stdlib CLI (`add` `:318-353`, `expected_certificate` `:375-386`, `verify_image` `:413-466`, `admit` `:469-479`, `--check` `:198-225`). Reuse directly; do not modify.
- `eng/owner-packages.lock.json` & `src/Hexalith.Platform.Composition/Declarations/provenance.json` -- current pins (do not modify): EventStore `5.7.1` (`cc768bd17988dad90b8b2382fb65f1bf5bf26989`), Tenants `8.1.1` (`5b97ef94de2d94f79da177817cfb8b9d371a6faa`), Memories `4.1.5` (`3662d5be96c8960ea09c83a93a7ea1df33762c7d`), Parties `4.0.3` (`11f8a6cba608ef79a5c8fe96c789c3fe6ab66b05`).
- `references/Hexalith.EventStore/.github/workflows/release.yml:277-285` -- `v5.7.1` calls `Hexalith/Hexalith.Builds/.github/workflows/domain-release.yml@29923b011061347e7f61ece16d59095889bde91a` on `refs/heads/main`; 14 `.nupkg` assets; OCI index `registry.hexalith.com/eventstore@sha256:53640586700a83a667faac4c43b6fd52f52fe30cdd38f91defc9e43bc6642088`; live SLSA v1 bundle matches all 8 fields.
- Unattested current releases (all `additive`, HTTP 404 on GitHub attestations): Tenants `8.1.1` (5 `.nupkg`, `tenants` + `tenants-api`), Memories `4.1.5` (10 `.nupkg`, 5 images), Parties `4.0.3` (11 `.nupkg`, `parties`, `parties-mcp`, `parties-ui`).
- `_bmad-output/implementation-artifacts/evidence/story-4-8/admission.md` -- Slice 1 live evidence; append the 2026-11-29 EventStore `5.7.1` admission, negative-control, and unattested-refusal receipts.
- `_bmad-output/implementation-artifacts/deferred-work.md:2615-2645,2765-2767` -- Story 4.8 Builds/owner adoption entries and Story 3.5 intake-drift entry.
- `_bmad-output/implementation-artifacts/sprint-status.yaml:198` -- `4-8-maintain-the-module-intake-manifest` status (`in-progress` -> `done` at completion).

## Tasks & Acceptance

**Execution:**
- [x] `eng/module-intake.json` -- append `eventstore 5.7.1` (with `--attestation` naming `.github/workflows/release.yml`, `refs/heads/main`, `Hexalith/Hexalith.Builds/.github/workflows/domain-release.yml`, `29923b011061347e7f61ece16d59095889bde91a`) and `tenants 8.1.1`, `memories 4.1.5`, `parties 4.0.3` (without `--attestation`, keeping `attestation: null`) using `python3 -B eng/module_intake.py add` -- pins all four current releases and the first live Hexalith attestation identity append-only.
- [x] `_bmad-output/implementation-artifacts/evidence/story-4-8/admission.md` -- run live `admit` with a checksum-verified temporary GitHub CLI (`>= 2.49.0`) for `eventstore 5.7.1` (positive receipt + 4 single-field altered-identity negative refusals), run `admit` on `/usr/bin/gh` `2.46.0` (`attestation-unverified`), and run `admit` plus public-endpoint 404 checks on all 10 new unattested image indexes (`attestation-missing`); record sanitized results -- proves real Hexalith module admission and fail-closed controls end-to-end.
- [x] `_bmad-output/implementation-artifacts/deferred-work.md` -- mark the Story 4.8 `Hexalith.Builds` and `Hexalith.EventStore` attestation entries and the Story 3.5 intake-reconciliation entry resolved with exact evidence; keep `Hexalith.Memories`, `Hexalith.Parties`, `Hexalith.Tenants` adoption entries open as Story 4.12 prerequisites -- keeps the deferral ledger accurate.
- [x] `_bmad-output/implementation-artifacts/sprint-status.yaml` -- update `4-8-maintain-the-module-intake-manifest` to `done` (after verification & review) with a concise completion note citing EventStore `5.7.1` live admission and remaining 4.12 owner-attestation prerequisites -- records story completion.

**Acceptance Criteria:**
- Given `eng/module-intake.json` with all four current releases appended, when `python3 -B eng/module_intake.py admit eventstore 5.7.1 registry.hexalith.com/eventstore` runs live with a checksum-verified supported `gh`, then it exits 0 and emits a verified JSON receipt for `sha256:53640586700a83a667faac4c43b6fd52f52fe30cdd38f91defc9e43bc6642088` and all 8 expected certificate fields, while mutating each of `workflow`, `ref`, `buildsWorkflow`, and `buildsSha` in temporary manifest copies each exits non-zero with `attestation-mismatch`.
- Given the 10 newly appended unattested image indexes (`tenants 8.1.1`, `memories 4.1.5`, `parties 4.0.3`), when `admit` runs live, then each exits non-zero with empty stdout and `attestation-missing`.
- Given the updated `eng/module-intake.json`, when `python3 -B eng/module_intake.py --check`, `python3 -B eng/module_intake.py validate`, and `run-with-temp python3 -B eng/test_module_intake.py` run, then all exit 0 with zero edits to prior release entries.

## Implementation Notes

- Appended four releases covering 40 NuGet packages and 11 OCI indexes using the intake CLI. The classification chain remains `additive`.
- Recorded the live receipt and refusal results in [admission evidence](evidence/story-4-8/admission.md). Reconciled all 17 corresponding entries in the current owner package lock.

## Spec Change Log

## Review Triage Log

| Finding | Verdict | Route | Evidence |
| --- | --- | --- | --- |
| Blind review, deferred-work status parsing | medium | patch | Legacy bullets ignored the new status fields. Canonical DW-29 through DW-34 parse as three closed and three open entries. |
| Blind review, skipped upstream releases | medium | defer | The approved intake appends the four selected releases. There is no working Platform baseline. The omitted upstream tags reviewed for this slice were additive, and SemVer append order precludes inserting them after these entries land. Resolve how publication establishes a complete chain before accepting its working baseline. |
| Blind review, sprint closure | false | reject | The spec schedules the sprint update after review. The review snapshot was taken before that update. |
| Blind review, later adoption on immutable entries | medium | patch | A release with a null identity will always be refused by this manifest. The three open owner entries require a newer attested release to append and admit for Story 4.12. |
| Blind review, historical admission notes | low | patch | Dated the previous pending result and linked the first-slice notes to the current receipt and continuation. |
| Blind review, Tenants and Parties evidence | medium | patch | Added the exact successful publication run for each release after matching the commits and package and image hashes. |
| Blind review, unsupported CLI diagnosis | low | patch | The result code is shared by several failures. The read-only probe proves that system GitHub CLI 2.46.0 lacks the attestation command. |
| Blind review, digest-qualified platform check | low | patch | Recorded and ran the Buildx check against all 11 pinned OCI indexes, each containing Linux amd64 and arm64. |
| Verification gap, candidate admission in tuple CI | medium | defer | Removing the new identity passes schema and history checks and fails live admission. Story 4.12 must verify admission from the exact retained intake. |
| Verification gap, lock reconciliation in tuple CI | medium | defer | Omitting a locked package passes the independent schema and lock checks. The 17 selected packages were checked against the same bytes for this slice. Carry the cross-check into Story 4.12 before signing. |
| Verification gap, Tenants API binding in complete package tests | medium | defer | A valid-format wrong digest passes schema and history checks. The live pinned index passed this slice, and the end-to-end package binding belongs to Story 3.6 qualification. |

The edge-case reviewer reported no findings.

## Verification

**Commands:**
- `run-with-temp python3 -B eng/test_module_intake.py` -- passed all 25 current tests.
- `python3 -B eng/module_intake.py --check` & `python3 -B eng/module_intake.py validate` -- expected: exit 0 against `HEAD`.
- Checksum-verified temp `gh` (`>= 2.49.0`) live `admit`: exit 0 for `eventstore 5.7.1`; exit 1 `attestation-mismatch` for 4 altered-identity temp copies; exit 1 `attestation-missing` for all 10 new unattested image indexes; exit 1 `attestation-unverified` under `/usr/bin/gh` `2.46.0`.
- `git diff --check` -- expected: clean.

Post-review verification reproduced the exact EventStore receipt, all four identity refusals, the system CLI refusal, and the ten missing-attestation refusals with public API HTTP 404. Manifest history checks passed against both the recorded baseline and current HEAD.
