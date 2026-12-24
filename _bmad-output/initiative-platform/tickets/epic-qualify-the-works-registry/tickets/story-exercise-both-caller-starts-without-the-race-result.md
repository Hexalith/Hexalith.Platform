---
title: "Exercise both caller starts without the race"
ticket: 12
status: built
interactive: false
review: high
review_model: "session model"
baseline_revision: "ef7af29a773bfea8a7b92587bfe6e1b436e52c22"
---

## Scope

[Story 13.12](story-exercise-both-caller-starts-without-the-race.md) covers offline engineering. The [standalone entry](../../../../../eng/verify_works_host.py#L2016) accepts only the caller tenant and file location. It removes both inputs before calling helpers. The [manager contract](../../../../../infrastructure/works-registry/README.md) retains the confidential server and replaces the first fleet once. The existing metadata check, ordinary host refusals and race guards remain in place.

Each successful start has 54 ordered gateway observations. The five submissions have five matching terminal polls and seven page reads. The other 37 rows include all 16 excluded commands, two parented creates, five scope or correspondence denials and 14 authentication denials. The caller requires the independently measured counts for each row and checks all four heads. It waits for the selected child before reading the tree and child. The simulated actor and storage boundary supplies deterministic state and delayed child creation. These results establish neither trusted business effects nor production durability.

The report records the issuer, policy, catalog, renewal, individual outcomes and verified cleanup. It marks local controls incomplete on both starts. A wrong-tenant submission, invalid file, abandoned callback, failed renewal or interrupted publication needs a separate release, fresh login, independent before and after observations and cleanup. An offline local refusal gives no gateway credit.

## Verification & AC Proof

Use the [ticket commands](story-exercise-both-caller-starts-without-the-race.md#verification) under `run-with-temp` on Linux. Use SDK 11.0.100 and cached packages. For the joined run use the [13.11 input helper](../../../../../eng/prepare_registry_rehearsal.sh) with the [reviewed owner selection](story-rehearse-the-released-registry-binding-offline-result.md). The original detached inputs lack the necessary caller and observer. Works `dd9e4181`, EventStore `25f11e44` and Builds `bdd9c38a` remain disposable inputs. The local feed versions 99.0.0 and 99.0.1 cannot authorize launch. No shipping pins changed.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| E13-REQ-01 — Admission | eng/verify_works_host.py:2016, eng/works_host_access.py:75 | `python3 -B -m unittest discover -s eng -p 'test_*works_host*.py'` | 149 passed. The signed branch used two scopes and one server. Inert, absent, mixed-option and metadata-only CLI probes each exited 1. |
| E13-REQ-01 — Exercise | src/Hexalith.Platform.WorksRegistryHost/RegistryCaller.cs:82 | `BothIsolatedRegistryStartsUseTheCalibratedGateway` | Both modes verified five returned IDs, five completed receipts, exact aggregate pages, contiguous exclusive cursors and one public RequestChild per start. |
| E13-REQ-01 — Observation | eng/works_host_access.py:48, RegistryCaller.cs:184 | `RegistryStopsWhenTheObserverDisconnectsAfterCalibration`, `CallerCannotCountAPrivateOutageAsAnEnrollmentDenial` | Both modes stopped before Assign on observer loss. A real 401 without a confirmed enrollment decision earned no denial credit. |
| E13-REQ-02 — Transition | infrastructure/works-registry/prepare.py:98, linux_host.py:1359, src/Hexalith.Platform.Identity/WorksRegistryServer.cs:132 | `test_signed_starts_one_server_and_no_harness`, `test_two_fresh_starts_with_the_same_server_and_positive_revocation` | One preparation, one restart and fresh sessions. The first-read deadline still covers delivery and handover. |
| E13-REQ-02 — Renewal | WorksRegistryServer.cs:329,483, WorksRegistryServer.Controls.cs:27 | `WorksRegistryAccessTests`, `WorksRegistryServerTests` | 24 Works and 153 Identity tests passed with zero skips. Same-path replacement, per-page reads, stale rejection, zero reuse and independent revocation passed. |
| E13-REQ-06 — Uncertainty | WorksRegistryServer.cs:497, WorksRegistryServer.Controls.cs:17, eng/works_host_access.py:166 | `test_no_retry_or_handoff_after_ambiguity_or_unconfirmed_cleanup`, `CallerRetiresWithoutRetryOnUncertainOrLocalOutcomes` | Lost replies, cancellation, unavailable ownership, missing observations and failed cleanup withheld the report. The HTTP test rejected an ambiguous 202 even with a matching ID and sent no poll or retry. |
| E13-REQ-06 — Separation | eng/verify_works_host.py:2042, eng/test_works_host_access.py:51 | `python3 -B -m unittest discover -s eng -p 'test_verify_works_registry.py'` and standalone spies | 15 passed. No race, parity lane, explicit harness or recovery XML. |
| INV-1 — Authority | eng/works_host_access.py:92, infrastructure/works-registry/providers.py:563 | `test_standalone_checks_card_signatures_before_parsing` and signed starts | Unverified decision bytes stayed opaque. AppHost re-entry failed during login and exercise. |
| INV-2 — Deployment | eng/works_host_access.py:114,153, infrastructure/works-registry/linux_host.py:1196 | `test_rehearsal_release_or_missing_adapter_cannot_admit_a_child`, `python3 -B eng/verify-platform-pins.py` | Rehearsal packages and incomplete release metadata failed closed. AppHost pins matched Builds and AD-9. |
| INV-3 — Evidence | eng/works_host_access.py:48,209, infrastructure/works-registry/recovery.py:645 | `test_observer_must_cover_every_row_without_coercion_or_payload` and recovery fixtures | Missing counters, boolean substitutions, extra payloads, duplicate rows and crossed starts failed. Three preparation and five recovery checks passed, including quarantine on an empty publication. |
| INV-4 — Ownership | eng/rehearse_works_registry_packages.py:302 | `python3 -B eng/rehearse_works_registry_packages.py --works-root "$WORKS_ROOT" --eventstore-root "$EVENTSTORE_ROOT" --output "$TMPDIR/joined"` | 5 startup, 1 binding, 9 source, 1 prebuild and 9 package tests passed with zero skips. Writer and actor bytes, catalog and 20 intents matched. Both transcripts passed the Python validator. |

The final rehearsal read Platform `1f56a1b8a4fb3954b883f8de0e8ec175ac460379` plus the uncommitted changes. Unrelated staging documentation advanced after the recorded baseline. The catalog root was `2c11761e46d07895e25413535b6c25a1664b008b75c1dc7a4bfae2dfe223e9b9`. The report says `qualifying=false` and `writerClearance=withheld`. Local logs and the sanitized report remain in `~/.local/state/registry-13-12.cq3mIml3/` under `pythonfinal.log`, `accessreview.log`, `reviewed.log`, `reviewed.json`, `identity2.log`, `realm3.log`, `supplement2.log` and `refuse.log`.

The related Release class `PlatformLocalRealmTests` passed 93 tests with zero skips. The toolchain, verifier-input and package rehearsal Python suites passed 13, 27 and 10 tests. The pin check needed the tracked AD-9 document in the sparse copy. The realm build needed the pinned direct EventStore plan resource. Both passed after restoring those inputs in the disposable copies.

## Review

High depth, four independent session-model reviewers and one fresh gap sweep. Reviewed control flow, cross-file behavior, test gaps and the owner contracts. The session model served as the fallback. Confirmed findings were fixed and the affected checks passed. No findings rejected. The separate exploratory infrastructure discovery stopped after 56 successes on an earlier copy. The final targeted preparation and recovery runs covered the changed paths.

* Fixed clean-process imports and the observer argument collision. Checked signed card digests before delegating parsing to the authenticated reader. Excluded overlapping evidence roots, late AppHost reads and stale or partial release selections.
* Bound stale rejection to the server's restart gate. Kept the first-read deadline, gave login its approved window and kept individual operation deadlines inside release expiry. Checkpointed the observer after calibration with the gateway still reachable. Added the independent child completion wait.
* Required confirmation of the intended enrollment or revocation decision even on HTTP 401. Added an outage control and checked the serialized HTTP observations in Python. Classified the special 202 before decoding an accepted receipt.
* Separated immediate session retirement from disposal. Drain and reconcile ambiguous commands before teardown. Cleanup removes only the owned name for a pinned inode and refuses success for surviving aliases. The timer accepts a populated rename and refuses an empty published leaf.

## Remaining gates

Stop here. Keep 13.1 open, 13.2 and Step 5b on hold. [13.18 remains blocked](story-qualify-works-package-inputs-independently-of-the-race-result.md#delivery-delta-and-order). Before 13.13, Works, Builds and CiCd must approve the exact product, tree, versions, predecessors, eligible workflow, delivery revision, operator, rollback owner and scope. Builds still needs the gated release resolver. Hosted preparation needs immutable product staging. The present CI path requires the held race.

Live execution remains unverified. It requires the adopted stable owner graph, exact-source CI, G1, AD-26, the G5 audit resolution, protected manager and observer integration, infrastructure qualification, Identity and realm operator approvals, an execution release and real human logins. No provisioning, listeners, live operations, publication, pushes or race occurred.
