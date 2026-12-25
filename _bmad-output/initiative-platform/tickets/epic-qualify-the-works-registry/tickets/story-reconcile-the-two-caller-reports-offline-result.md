---
title: "Reconcile the two caller reports offline"
ticket: 23
status: built
interactive: true
review: high
review_model: "session model"
baseline_revision: "49dbdcd43310c7311783c4979f53d2affeea32da"
---

## Offline finding

**Incomplete on both starts.** The [unchanged standalone report](../../../../../eng/fixtures/registry-access.json) matches 108 ordered gateway observations. Each start has five accepted submissions, five completed polls, seven reads and 37 confirmed denials. Each start matched all 20 intent digests. Each row matched seven measured counters and four stream head comparisons. No local refusal contributes to these counts.

Each start still lacks separate repetitions for wrong-tenant submission, invalid file, abandoned callback, failed renewal and interrupted publication. Each repetition needs its own linked release, fresh login, independent before and after observations and complete removal evidence.

## Handoff for 13.13

Use [compare_caller_evidence](../../../../../eng/works_registry_caller_evidence.py) with the serialized caller report, inert observer, independently selected inputs and latest complete attempt register. The [fixture and redaction checks](../../../../../eng/test_works_registry_caller_evidence.py) exercise the four UTF-8 JSON inputs. The register orders attempts by issuance, pins both attachments and identifies the original resources for each scope. A newer cancellation or failure supersedes earlier results even without a new report. A digest alone cannot authenticate a register or establish its freshness. That responsibility stays with the future protected reader.

The comparator limits each JSON input to 256 KiB to bound parsing. Larger evidence needs a separate review of this limit. Only a complete simulated evidence set yields `complete-simulation`. All results withhold qualification, readiness, release and live credit. A malformed or inconsistent input yields `rejected` without payloads or diagnostics. No readiness CLI, workflow or runtime path changed.

## Reproduction

The isolated successor `../platform-registry-13-23` uses branch `feat/registry-13-23` and baseline tree `f3c8b860d21cf40cfe7f06781b900068dc657fde`. No shared checkout changed. Run the [ticket commands](story-reconcile-the-two-caller-reports-offline.md#verification) under `run-with-temp bash -eu` on a fresh Platform export with the source overlay. Export the pinned Builds `7077a301e6156e21f0f5fdf74d9cc3c6e8a2ac73` Props into the direct Builds directory. The first bare export lacked that catalog. Both suites passed with it restored.

Captured `registry-access.json` from the existing non-listening `test_signed_starts_one_server_and_no_harness` and reproduced its exact bytes independently. The [13.12 standalone simulator](../../../../../eng/test_works_host_access.py) uses catalog `652f55016243bf1b9f1bbea46d5749ef892dbe394e46de9d66ab1aacf0b4af57` and SHA-256 of each command name. The 13.12 joined package summary uses a different catalog, `2c11761e46d07895e25413535b6c25a1664b008b75c1dc7a4bfae2dfe223e9b9`. Mixing these inputs fails. The simulated observer supplements the recorded starts with inert continuity and denial confirmations. These records supply no live proof.

- The source overlay manifest `source.sha256` hashes to `7785df42a9c9d82f09fbff85c41b13dc6717b12c3153f16ec725e0e12e5b06d1`. Reproduce with `sha256sum eng/fixtures/registry-access.json eng/test_works_registry_caller_evidence.py eng/works_registry_caller_evidence.py | sha256sum`.
- The original report SHA-256 is `ee5727fc988d01778fde67498d27b549d92e0211f4d12d811147e925f8720412`. The external `comparison.json` records the report, observer, selection and register digests. The later cancellation produced only the withheld flags and the constant `cancelled` code.
- Logs and sanitized outputs are in `~/.local/state/registry-13-23.OttkkOGL/`. Use `post-review-access.log`, `post-review-evidence.log`, `comparison.json` and `cancellation.json`.

## Verification & AC Proof

Both ticket commands exited 0 with 7 access and 24 evidence tests discovered, 31 passed and zero skips. The file references below use `eng/works_registry_caller_evidence.py` unless specified.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| E13-REQ-01 — Inventory | works_registry_caller_evidence.py:139, works_host_access.py:48 | `test_unmodified_starts_remain_incomplete`, `test_every_intent_is_bound_to_the_selected_catalog` | Matched 54 ordered rows and all 20 intents per start. Changed digests and names refused. |
| E13-REQ-02 — Continuity | works_registry_caller_evidence.py:100,157 | `test_transition_requires_quiescence_prior_revocation_and_stale_refusal`, `test_automatic_rotation_and_stale_refusal_use_the_latest_publication` | Required old session and grant revocation, stale refusal before login, fresh scopes, atomic renewal, zero reuse and independent cleanup. |
| E13-REQ-06 — Local controls | works_registry_caller_evidence.py:176 | `test_only_a_linked_repetition_counts_for_one_start_and_one_control` | Missing evidence stayed incomplete. Separate repetitions affected only their selected control and start. |
| E13-REQ-06 — Integrity | works_registry_caller_evidence.py:62,107 | `test_duplicate_attachments_across_attempts_do_not_count`, `test_later_cancellation_or_uncertainty_supersedes_even_complete_simulation` | Rejected reuse, duplicate or reordered observations and stale success. Preserved failures and uncertainty. |
| E13-REQ-06 — Redaction | works_registry_caller_evidence.py:18,212 | `test_redaction_at_all_serialized_boundaries` | Malformed UTF-8, nested canaries, duplicate and unrecognized fields yielded constant refusals. Stdout, stderr and logs stayed empty. An additional offline check rejected unknown fields at all 467 object positions with zero logged bytes, recorded in `redaction.log`. |
| E13-REQ-06 — Authority | works_registry_caller_evidence.py:15,212 | `test_even_all_synthetic_repetitions_withhold_authority` | All four authority flags remained false even with ten inert repetitions. |
| INV-1 — Authority | works_registry_caller_evidence.py:107,139 | `test_permit_and_denial_require_an_independent_decision` | Outages, unconfirmed denials, uncertain submissions and nonterminal polls earned no credit. |
| INV-2 — Deployment | works_registry_caller_evidence.py:157,212 | `test_success_output_is_closed_and_comparison_is_in_memory_only`, `test_signed_starts_one_server_and_no_harness` | Checked offline only. No listener, dispatch or harness. |
| INV-3 — Evidence | works_registry_caller_evidence.py:94,202 | `test_both_resources_need_all_independent_removal_observations`, `test_coordinated_resource_swap_cannot_reassign_scopes` | Rejected incomplete removal and crossed enrollments even with matched cleanup flags. |
| INV-4 — Ownership | works_host_access.py:48, works_registry_caller_evidence.py:139 | `test_matching_corrupt_counters_and_head_flags_never_count` | Reused the original case inventory and validator. Jointly altered counts and heads failed. No owner changes. |

## Review

High depth with four independent session-model reviewers for control flow, cross-file behavior, test gaps and contract compliance. Used the session model as fallback. Regression tests reproduced duplicate attachment hashes, copied identity confirmations, crossed cleanup resources and incorrect rejection of automatic rotation before ordinary requests. All four passed after repair. Bound local cleanup to its own release inventory. Strengthened stale-publication and repeated-scope tests so unrelated mismatches cannot mask a failure.

The fresh fifth reviewer checked the complete change and found no further issues. No rejected findings, unresolved review risks or review coverage gaps. The external `story-13-23.patch` includes the source overlay and this result.

## Remaining gates

Stop after 13.23. Reconcile the 13.21 handoff and require an explicit 13.18 decision on the release route and owner evidence before 13.13. Works, Builds and CiCd decisions remain outstanding. Keep 13.18 blocked, 13.13 waiting, 13.1 open, 13.2 on HOLD and Step 5b NO-GO. Exact-source CI, protected observer and register authentication, human login and live operation remain NOT VERIFIED. No commits, pushes, remote access, publication, parity or race.
