---
ticket: 8
status: "done"
type: "feature"
v6_key: "4-8-maintain-the-module-intake-manifest"
v6_source: "_bmad-output/implementation-artifacts/spec-4-8-maintain-the-module-intake-manifest-2.md"
baseline_revision: "862391e4d216f8f88493c860798e968da2522952"
v6_record_status: "done"
title: '4.8 Admit attested Hexalith module release and reconcile intake'
created: '2026-11-29'
baseline_commit: '862391e4d216f8f88493c860798e968da2522952'
route: 'dispatch'
review_loop_iteration: 0
story_key: '4-8-maintain-the-module-intake-manifest'
context:
  - '{project-root}/_bmad-output/initiative-platform/archive-v6/epic-4-context.md'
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
- `_bmad-output/initiative-platform/deferred-work.md:2615-2645,2765-2767` -- Story 4.8 Builds/owner adoption entries and Story 3.5 intake-drift entry.
- `_bmad-output/initiative-platform/archive-v6/sprint-status.yaml:198` -- `4-8-maintain-the-module-intake-manifest` status (`in-progress` -> `done` at completion).

## Tasks & Acceptance

**Execution:**
- [x] `eng/module-intake.json` -- append `eventstore 5.7.1` (with `--attestation` naming `.github/workflows/release.yml`, `refs/heads/main`, `Hexalith/Hexalith.Builds/.github/workflows/domain-release.yml`, `29923b011061347e7f61ece16d59095889bde91a`) and `tenants 8.1.1`, `memories 4.1.5`, `parties 4.0.3` (without `--attestation`, keeping `attestation: null`) using `python3 -B eng/module_intake.py add` -- pins all four current releases and the first live Hexalith attestation identity append-only.
- [x] `_bmad-output/implementation-artifacts/evidence/story-4-8/admission.md` -- run live `admit` with a checksum-verified temporary GitHub CLI (`>= 2.49.0`) for `eventstore 5.7.1` (positive receipt + 4 single-field altered-identity negative refusals), run `admit` on `/usr/bin/gh` `2.46.0` (`attestation-unverified`), and run `admit` plus public-endpoint 404 checks on all 10 new unattested image indexes (`attestation-missing`); record sanitized results -- proves real Hexalith module admission and fail-closed controls end-to-end.
- [x] `_bmad-output/initiative-platform/deferred-work.md` -- mark the Story 4.8 `Hexalith.Builds` and `Hexalith.EventStore` attestation entries and the Story 3.5 intake-reconciliation entry resolved with exact evidence; keep `Hexalith.Memories`, `Hexalith.Parties`, `Hexalith.Tenants` adoption entries open as Story 4.12 prerequisites -- keeps the deferral ledger accurate.
- [x] `_bmad-output/initiative-platform/archive-v6/sprint-status.yaml` -- update `4-8-maintain-the-module-intake-manifest` to `done` (after verification & review) with a concise completion note citing EventStore `5.7.1` live admission and remaining 4.12 owner-attestation prerequisites -- records story completion.

**Acceptance Criteria:**
- Given `eng/module-intake.json` with all four current releases appended, when `python3 -B eng/module_intake.py admit eventstore 5.7.1 registry.hexalith.com/eventstore` runs live with a checksum-verified supported `gh`, then it exits 0 and emits a verified JSON receipt for `sha256:53640586700a83a667faac4c43b6fd52f52fe30cdd38f91defc9e43bc6642088` and all 8 expected certificate fields, while mutating each of `workflow`, `ref`, `buildsWorkflow`, and `buildsSha` in temporary manifest copies each exits non-zero with `attestation-mismatch`.
- Given the 10 newly appended unattested image indexes (`tenants 8.1.1`, `memories 4.1.5`, `parties 4.0.3`), when `admit` runs live, then each exits non-zero with empty stdout and `attestation-missing`.
- Given the updated `eng/module-intake.json`, when `python3 -B eng/module_intake.py --check`, `python3 -B eng/module_intake.py validate`, and `run-with-temp python3 -B eng/test_module_intake.py` run, then all exit 0 with zero edits to prior release entries.

## Implementation Notes

- Appended four releases covering 40 NuGet packages and 11 OCI indexes using the intake CLI. The classification chain remains `additive`.
- Recorded the live receipt and refusal results in [admission evidence](../../../../implementation-artifacts/evidence/story-4-8/admission.md). Reconciled all 17 corresponding entries in the current owner package lock.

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

## v6 story contract

As a Platform maintainer,
I want a versioned intake manifest that pins each module release and computes its effective change classification,
So that every release knows exactly which module artifacts it contains and how breaking they are.

**Repo:** Hexalith.Platform · **Covers:** AR-19, AR-22 (attestation before publication) · **Prerequisites:** EventStore and Memories image attestation through Builds `domain-release` or an equivalent attested path

**Acceptance Criteria:**

**Given** a module release entering Platform
**When** it is added to the intake manifest
**Then** the manifest pins its package and image digests, its image-attestation identity and its release-evidence references

**Given** a module image pinned in the intake manifest
**When** it is admitted for publication
**Then** its attestation is verified and names the module repository, workflow, protected ref and pinned Builds workflow ref recorded in the manifest
**And** a missing or mismatched attestation refuses the module release before publication writes a release record, even if a vulnerability scan passed

**Given** a chain of module releases between production's working baseline and a candidate
**When** the classification is computed
**Then** the effective classification is the maximum over the chain (breaking, additive or none) under the single definition of breaking
**And** the manifest records the chain and the working baseline it was computed against

## Prior builds

### [spec-4-8-maintain-the-module-intake-manifest.md](../../../archive-v6/spec-4-8-maintain-the-module-intake-manifest.md)

- Original build status: done.
- Recorded baseline: c6a573f95589a9c07d1838e2692e493696c470db.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Platform has no record of which module releases a candidate contains, nothing verifies an owner image's attestation before publication, and no code computes a candidate's change classification. Story 4.12 cannot write a release record without all three.

**Approach:** Add a versioned intake manifest and a stdlib Python tool. The manifest pins each module release's package and image digests, expected attestation identity, release-evidence references and declared change class. The tool validates the manifest, admits images only through verified attestations, and computes the effective classification over the chain from a named working baseline.

## Boundaries & Constraints

**Always:**
- Fail closed. A missing `gh`, an unreachable API or registry, a timeout, no attestation, or any identity field that differs from the manifest refuses admission. A passing vulnerability scan never substitutes.
- Admission checks the attestation subject digest, the issuer `https://token.actions.githubusercontent.com`, a GitHub-hosted runner, and these certificate fields: source repository, Build Config URI (module workflow), source ref (protected ref) and Build Signer URI and digest (pinned Builds workflow). It re-checks the `gh --format json` certificate summary itself rather than trusting flags alone.
- Breaking has one definition (spine Module intake). A release's class is its owner's v2 declaration `lifecycle.classification.changeClass`, recorded with the declaration digest. Effective class is `breaking > additive > none` over every release after the baseline through the candidate. The manifest records the chain and names the baseline. With no working baseline, the chain starts at each module's first entry and the baseline reads `none`.
- Entries per module are append-only and version-ordered. `--check` refuses a manifest whose computed chain or effective class differs from the stored one.

**Decisions (Administrator, 2026-11-24):** Platform slice only. Seed EventStore 5.4.0, Tenants 8.0.4, Memories 4.1.0 and Parties 4.0.1 with real package and image digests and `attestation: null`, so live admission refuses them. Prove the verifier on a real public attestation. Builds image attestation and owner adoption are deferred, and 4.8 stays in progress until a real attested module image is admitted. Map classifications for the release record in the contract (`none→unchanged`, `additive→compatible`, `breaking→breaking`). Builds is not changed. Keep the spec whole.

**Never:** Build the publication workflow or write release records (4.12). Scan images (5.5). Read the attempt store. Change Builds or owner repositories. Hardcode identities outside the manifest.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected behavior | Error handling |
| --- | --- | --- | --- |
| Admit attested image | Attestation names the recorded repository, workflow, ref and Builds ref | Admitted; JSON receipt with subject digest and certificate fields | — |
| Missing attestation | No bundle for the digest | Refused before any record | `attestation-missing` |
| Mismatched identity | Other repository, workflow, ref, Builds SHA, or self-hosted runner | Refused | `attestation-mismatch` naming the field |
| Tool failure | `gh` absent, too old, timeout, non-JSON | Refused | `attestation-unverified` |
| Chain | Baseline EventStore 5.4.0; entries 5.5.0 additive, 5.6.0 breaking | Effective `breaking`; chain lists both | — |
| Out-of-order or edited entry | Version lower than its predecessor, or chain drift | Validation fails | `--check` names the entry |

</frozen-after-approval>

## Code Map

- `eng/owner_packages_lock.py`, `eng/test_owner_packages_lock.py` -- closest analogue: docstring argparse, `--check`, exact key-set validation, `sys.exit(str(failure))`; reuse the style, not the module.
- `eng/owner-packages.lock.json` -- versions Platform consumes now: EventStore 5.4.0, Tenants 8.0.4, Memories 4.1.0, Parties 4.0.1.
- `src/Hexalith.Platform.Composition/Declarations/{eventstore,tenants,memories}.json` and `provenance.json` -- v2 declarations with `lifecycle.classification` and their source sha256. Parties' declaration is `references/Hexalith.Parties/module/hexalith.module-manifest.v2.json`.
- `references/Hexalith.Builds/schemas/hexalith.module-manifest.v2.json:1242-1262` -- `changeClass` enum.
- `references/Hexalith.Builds/schemas/hexalith.release-records.v1.json:258-270,344-359`, `ReleaseRecord.cs:31,42` -- `moduleArtifactDigests` (sha256 values) and `moduleChangeClassifications`, the 4.12 consumer; do not modify.
- `references/Hexalith.Builds/Github/split-publication/attestation.py:212-236` -- certificate OIDs Builds already checks; mirror the field set.
- `.github/workflows/tuple-ci.yml:125-131` -- add the tests and `--check` beside the owner-lock step.
- Images per release come from each owner's container list (EventStore `eventstore`; Memories `tools/release-containers.json`; Parties and Tenants `release.yml`). `docker buildx imagetools inspect` resolves index digests.

## Tasks & Acceptance

**Execution:**
- [x] `eng/module_intake.py` -- validate, `add` (resolve digests, read the declaration class), `classify --baseline`, `admit` (via `gh attestation verify oci://…`), `--check`.
- [x] `eng/module-intake.json` -- schema `hexalith.platform.module-intake.v1`, seeded with the four current releases and their declared classes.
- [x] `eng/test_module_intake.py` -- every matrix row with a stubbed `gh`, plus schema and ordering refusals.
- [x] `docs/contracts/module-intake-v1.md` -- fields, identity rule, classification rule, refusal codes, the 4.12 handoff and the vocabulary decision.
- [x] `.github/workflows/tuple-ci.yml` -- run the tests and `--check`.
- [x] `_bmad-output/implementation-artifacts/evidence/story-4-8/` -- a short summary of the live admission runs.
- [x] `_bmad-output/initiative-platform/deferred-work.md` -- resolve the 4.6 vocabulary deferral with the mapping. Add owner entries: Builds image attestation, then adoption by EventStore, Memories, Parties and Tenants.

**Acceptance Criteria:**
- Given the seeded manifest, when `admit` runs live, then each unattested module image is refused `attestation-missing`, and a real attestation passes only with its exact identity.

## Implementation Notes

- The last release per module selects the candidate. A named working baseline stores its exact module versions in `baselineVersions`. Modules first introduced after that baseline contribute their full chains.
- Tuple CI checks append-only history during source resolution. Pull requests use the target base SHA, pushes use the previous SHA, and manual runs use the candidate's first parent.
- On 2026-11-24, live verification admitted the public SHA-pinned reusable-workflow fixture, refused four altered expectations, and returned `attestation-missing` for all 11 seeded module indexes. The first Hexalith module admission was pending at the end of this slice. On 2026-11-29, the continuation admitted EventStore 5.7.1. [First-slice evidence](../../../../implementation-artifacts/evidence/story-4-8/admission.md#public-attestation), [EventStore live receipt](../../../../implementation-artifacts/evidence/story-4-8/admission.md#eventstore-live-verification), [continuation spec](story-maintain-the-module-intake-manifest-plan.md).

## Spec Change Log

## Review Triage Log

| Layer and finding | Verdict | Route | Evidence |
| --- | --- | --- | --- |
| Blind review, dispatch history comparison | high | patch | Dispatch checked the selected candidate against its own HEAD. Compare with its first parent. |
| Blind review, Builds prerequisite | medium | patch | The documented Builds tag mismatch blocks the tuple job before the intake step. Intake uses the Platform checkout alone and can run in source resolution before the Builds check. |
| Blind review, baseline version binding | high | patch | The same baseline ID with different versions could remove breaking entries after reclassification. Apply the current-baseline binding during history checks. |
| Blind review, release input binding during add | medium | defer | Selection of the owner release commit, published package IDs and image tag is a reviewed input. The tool resolves identities at those coordinates. Automation for authenticating their joint owner publication belongs to owner release evidence and the publication workflow. |
| Blind review, declaration authenticity during check | false | reject | The reported acceptance is for an append-only schema and chain check. The frozen scope assigns owner declaration retrieval to `add` and image provenance verification to `admit`. An appended entry passing schema validation gains no admission or publication authority. |
| Blind review, live issuer, repository and subject diagnostics | medium | patch | GitHub CLI can report verified issuer and repository policy failures before producing JSON. Map its explicit policy diagnostics and retain unverified when a subject failure prevents cryptographic verification. |
| Blind review, attestation endpoint access | medium | patch | Public metadata alone could not confirm what the authenticated attestation lookup did. Confirm absence with the public attestation endpoint too. |
| Blind review, default bundle search limit | low | reject | GitHub CLI fetches up to 30 by default. An older exact match could be omitted after 30 same-digest attestations. Raising a finite cap shifts the limit and a separate paginated verification path adds complexity for uncommon repeated attestations. |
| Blind review, protected ref and workflow authority | false | reject | The frozen identity rule compares against the approved canonical manifest. The system verifies the certificate, while Platform review establishes which protected ref and pinned workflow the manifest authorizes. The contract now makes that responsibility explicit. |
| Blind review, intake handoff keys and snapshot | medium | patch | The release-record schema leaves digest-map keys to the producer and supplies an evidence digest map. Specify stable keys and the retained intake snapshot digest in the contract. |
| Edge-case review, reused baseline ID | high | patch | The stored chain could drop a breaking entry after rebinding the same ID. The history check needs the same guard as `classify`. |
| Edge-case review, dispatch history comparison | high | patch | The fallback passed the checked-out candidate as both sides of the comparison. Use its first parent for dispatch. |
| Edge-case review, canonical symlink | medium | patch | Resolving the manifest before testing the default path can turn a symlinked canonical file into a standalone path. Determine the canonical argument before resolving symlinks. |
| Edge-case review, default bundle search limit | low | reject | The lookup cap can omit an older match after repeated attestations for one digest. Full pagination would need a separate verification path and any finite cap has the same boundary. |
| Edge-case review, issuer and repository prefilter | medium | patch | GitHub CLI emits explicit certificate policy diagnostics for these failures without a JSON result. Preserve the corresponding mismatch field. |
| Edge-case review, malformed later record | medium | patch | An early receipt could bypass malformed trailing records. Validate the full result list before returning a receipt. |
| Edge-case review, protected tag containing an at sign | low | reject | The accepted owner refs use simple branch and version-tag syntax. Supporting the rest of Git's ref grammar would require more validation than widening the regex. |
| Verification-gap review, explicit history revision | medium | patch | A mutation ignoring `--against` passed the original suite. Exercise the CLI against an earlier commit when HEAD already contains the edit. |
| Verification-gap review, exact release and image selection | high | patch | Two mutations that selected the first release or image both passed. Test selection among distinct releases and images. |
| Verification-gap review, candidate-only module classification | high | patch | Dropping modules absent from a named baseline passed. Exercise a breaking release from a new module. |
| Verification-gap review, package version and image tag | medium | patch | Using the image tag for the NuGet request passed. Check distinct coordinates in the artifact test. |
| Verification-gap review, OCI index constraint | medium | patch | Accepting single-platform manifests passed. Test index media-type refusal and an unchanged manifest. |
| Verification-gap review, candidate-only CI test regression | high | patch | The existing source-release suite rejects general Git fetch commands. Allow only the guarded exact-SHA comparison fetch and preserve the shallow candidate-only checkouts. |

## Design Notes

```json
{"schema":"hexalith.platform.module-intake.v1",
 "modules":{"eventstore":{"repository":"Hexalith/Hexalith.EventStore","releases":[{"version":"5.4.0","commit":"…",
   "packages":[{"id":"Hexalith.EventStore.Server","sha256":"…"}],"images":[{"name":"registry.hexalith.com/eventstore","digest":"sha256:…"}],
   "attestation":{"workflow":".github/workflows/release.yml","ref":"refs/heads/main","buildsWorkflow":"Hexalith/Hexalith.Builds/.github/workflows/domain-release.yml","buildsSha":"…"},
   "evidence":["https://github.com/…/releases/tag/v5.4.0"],"classification":{"changeClass":"additive","declarationSha256":"…"}}]}},
 "classification":{"workingBaseline":"none","chain":[{"module":"eventstore","version":"5.4.0","changeClass":"additive"}],"effective":"additive"}}
```

## Verification

**Commands:**
- `run-with-temp python3 -B eng/test_module_intake.py` -- 25 passed.
- `python3 -B eng/module_intake.py --check` and `validate` -- both passed.
- `run-with-temp npm run test:source-release` -- 85 passed.
- `actionlint .github/workflows/tuple-ci.yml` and `git diff --check` -- both passed.

