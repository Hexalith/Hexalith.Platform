---
title: "Align Platform with released Builds and EventStore packages"
ticket: 20
status: blocked
interactive: true
review: medium
baseline_revision: "f82b0a1c53e9224183223114d0c526cfff5d5687"
blocked_at: "2027-01-01"
blocked_reason: "Local alignment prepared. Exact-source hosted checks, matching Platform release and handoff await separate delivery approvals."
---

# Story 3.20 · Ordinary baseline

The maintainer approved the exact selection, local branch, input commit, binding commit and local verification commit. Remote delivery is pending. No candidate, live readiness, operational or release credit.

## Selection

At pickup, `047088d0` had adopted the tool, range, owner locks, declaration snapshots and Tenants lifecycle assertions. `afa3e99b` moved all 18 references. [Source resolution](https://github.com/Hexalith/Hexalith.Platform/actions/runs/53115507867) failed at EventStore, as in [3.18](https://github.com/Hexalith/Hexalith.Platform/actions/runs/52296111861). The clean local audit independently rejected the v6.27.1 tag against the v6.27.2 gitlink. Two five-root 3.19 replays on the baseline matched byte for byte.

- `c2718d0e` selects Builds v6.27.1 at `2d3665a65ca6647b57537dffa4351f0e4e8e659d` and EventStore source `23bcf15b2730e408a3cf2667663bda2960015d31`. The latter shares its src tree with the v8.2.0 package release `73f7c664e8323be142acf45e5019de3c5e33e31b`. Both Builds 6.27.1 and 6.27.2 ship 8.2.0 Contracts. This selection excludes the 8.2.1 identity changes at `7790b360`.
- Regenerated the tool lock first and the owner lock second. All 24 archives, eight snapshots and provenance matched. Staged these inputs and generated the binding from `git write-tree`. Only Parties, Tenants and Memories revisions changed in `9eda4293`. All 16 other gitlinks remain at the pickup revision.
- [The previous tuple attempt](https://github.com/Hexalith/Hexalith.Platform/actions/runs/52991789183) passed resolution and host checks. Digest-verified artifact 18345332910 recorded a missing public readiness field in the signed fixture. The local probe reproduced the same exception before the fix.

## Verification & AC Proof

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| R19 | eng/builds-tuple.json:3 | Signed package, official tag, release marker, executable, range and catalog checks | 6.27.1+2d3665a65ca6647b57537dffa4351f0e4e8e659d, catalog blob 960020a7672ceb053a34822870e12ba2f045bad4. |
| R5 · generation | eng/current-tuple-source.json:3 | Pin check, owner lock check, binding comparison, verify_checkout, current audit | Clean 9eda4293 verified the sources and graph. |
| R7 | PlatformCurrentOwnerHandoffTests.cs:42 | Published AppHost --validate-platform with a source-built EventStore model | One default-context Contracts 8.2.0.0 from g4-host. The tool member and owner package both match SHA-256 52eeec47c2e9ed00507660987951e27b595288efde9a96d4375d339ca4848610. |
| R8 | PlatformEventStorePackageCatalogReaderTests.cs:37 | Real reader, owner lock and Memories bound-read classes | 60 passed with no skips. Reader output had the same Contracts digest. 355 SDK evaluations, catalog consumer and 22 reader cases passed. |
| R5 · refusal | PlatformOwnerPackageLockTests.cs:189 | TamperedArchiveRefusesNamingThePackage | Appended bytes in isolated Contracts, Tenants Server and Parties Contracts archives refused by package name. |
| R9 | eng/test-extension-release/qualify-signed-component.py:264 | Signed fixture with disposable Dapr | Extension healthy, reason ok, host PID and loaded fixture digest matched. Overall HTTP 503. Exact-source hosted jobs and released Platform identity NOT VERIFIED. No runner handoff. |
| C1 | references | Git tree comparison | Only the two approved source selections changed. No owner edits. |
| C2 | eng/run_tuple_ci.py:269 | Local graph audit | candidateAcceptance=false. Keep all holds and prior evidence. |

## Review

Independent medium review found stale readiness documentation and a missing owner name in the provenance refusal. Both were corrected. The clean source reader passed after rejecting a disposable checkout with test edits. The lock and collector suites passed 110 checks. Extension controls passed 37 Python and 14 Node tests.

## Reproduction and limits

Run the [story checks](story-align-platform-with-released-builds-and-eventstore-packages.md#verification) from the committed revision with the published tool prepared by eng/prepare_builds_artifacts.py. Run `run-with-temp python3 -B evidence/story-3-20-platform/2027-01-01/verify.py` from Platform with the four owner siblings and the maintainer GitHub profile. It reuses the 3.19 readers and tests mismatched CLI and snapshot identities. Two aligned observations on 9eda4293 agreed. Tenants, Parties, Folders and Projects still select earlier Platform commits. No owner adoption is inferred.

The unfiltered Release suite and repeat checks on the final verification commit require a clean checkout after commit. This record covers local preparation only. Do not hand off to runners until exact-source hosted resolution, host, tuple and catalog checks succeed and the matching Platform release is verified. Preserve candidate, retention, binding and operational holds.
