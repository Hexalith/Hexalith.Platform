---
title: "Select a candidate consumer and design its package suite"
ticket: 13
status: built
interactive: true
review: "medium"
baseline_revision: "5d083df0625d6172adf8352393ad470e8b55b80b"
---

## Decision on 2026-12-27

**Select Hexalith.Memories for implementation only.** [Story 3.9 stays blocked](story-prove-candidate-artifact-identity-in-ci-evidence-result.md#consumer-decision). No candidate can submit qualifying evidence today. Exclude Parties and Projects. Keep EventStore hosted diagnostics baseline-only. No owner, enrollment, settings, policy, workflow, lock or pin changed. No push, publication or CI dispatch.

[Eligibility matrix and design](../../../../../eng/candidate-consumer/README.md) · [Ordered inventory v1](../../../../../eng/candidate-consumer/inventory.v1.json) · [Artifact-to-process matrix](../../../../../eng/candidate-consumer/README.md#artifact-to-process-matrix) · [Handoff tests by owner](../../../../../eng/candidate-consumer/README.md#implementation-dependencies-and-refusal-tests)

Memories main `2a1431bc` selects Platform `v2.33.0` at `504e7ebf` and Builds 6.25.0 at `4abb3245`. The original `a3e72d37` and pickup `9793896c` selected a 6.24.3 Platform tuple. The new gitlinks resolve that mismatch. Memories still has no committed local tool manifest. Platform's Memories gitlink `a198050c` matches the 4.3.0 declaration from `9a7ce6e7`. Current source adds twelve server inputs, three secret declarations and two egress entries. Builds main `29b3dcba` (6.25.1) has the same source tree as the pin. The earlier 544-test CI result belongs only to Platform `f3112902`. Full SHAs are in the inventory and replay.

**Handoff for 3.14.** Preserve `functional-retention` (Python, source). Add one tracked `platform-candidate` MTP package profile in Memories. Measure the Release DLL, inspect native TRX and require both IDs below. Allow 600 seconds for startup, 300 for execution and 90 for stop and reporting.

| Required test ID | Required observation on fresh services |
| --- | --- |
| `Hexalith.Memories.Platform.CandidateTests.IngestSearch.FindsAcceptedItem` | Accept one synthetic ingest with 202. Find its exact ID, URI, case and marker via syntactic search with 200 within 120 seconds. |
| `Hexalith.Memories.Platform.CandidateTests.IngestSearch.RejectsAnonymousSearch` | Keep the private Dapr invocation binding and omit the bearer. Require 401 with the Bearer challenge and no data. |

Ruling: Use a suite-only released Tenants fixture and both private Contracts packages in McpCli and the tests - the tenant needs real provisioning and each Contracts artifact needs all three consumer roles - missing preparation or a missing load must block execution or qualification.

**Delivery blockers.** Builds must authenticate the active declaration through selection and replay, admit the private AccessTelemetry.Contracts package and support the scoped bearer. Memories must deliver the package edges, projected case fixture and real tests. Platform must wire the workload inputs, tenant preparation and private mapping, and obtain generated lock coverage for Commons.UniqueIds. McpCli needs the run-specific discovery projection. The protected caller, independent approval and producer records, suite verification, all three tool qualifications and the live decision remain outstanding in 3.15–3.18.

## Verification & AC Proof

Run from the Platform root with the [offline prerequisites](../../../../../eng/candidate-consumer/README.md#reproduce-offline). The final command must return 1. Paths below are relative to [eng/candidate-consumer](../../../../../eng/candidate-consumer/).

```sh
run-with-temp python3 -B eng/candidate-consumer/replay.py --json
run-with-temp python3 -B -m unittest discover -s eng/candidate-consumer -p 'test_*.py' -v
run-with-temp python3 -B eng/candidate-consumer/probe.py
run-with-temp python3 -B eng/candidate-consumer/replay.py --exclude memories
```

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| R3 · Selection | README.md:20, replay.py:82 | replay.py --json | Evaluated all 18 direct gitlinks and refreshed Memories first. Only Memories has a checked design. |
| R11 · Exclusions | replay.py:384 | test_exclude_before_ranking | All three excluded before inventory evaluation. |
| R5 · Inputs | replay.py:97,126 | replay.py --json, test_tool_is_not_builds_main | CLI reported 6.25.0+4abb3245… and matched the locked archive. Confirmed release and active declaration differ. |
| R3 · Suite | README.md:44, probe.py:93 | probe.py | Selected both distinct profiles and built a tracked package entry in an isolated copy. |
| R10 · Test identity | inventory.v1.json:216,249, probe.py:17 | probe.py, test_native_report_must_join_each_result_to_its_entry_and_execution | Both IDs joined the measured entry. Deliberate failures produced native exit 2. Mismatched and missing results refused. |
| R5 · Inventory | README.md:66, replay.py:263,338 | probe.py, test_release_and_image_substitution, test_operator_task_must_match_the_released_owner | Built six private packages, four services and one test. Checked 14 released archives, two image pins and the Tenants task bytes. |
| R16 · Generic client | probe.py:218, test_replay.py:165 | modules --strict, test_no_frozen_or_dummy_client | Loaded both candidate Contracts by hash. No Memories operations exposed. Frozen and fabricated client paths refused. |
| R9 · Feasibility | README.md:93, root_probe.py:56 | prepare-build, probe.py | Package root, release tag and catalog agreed. Private reader and independent gateway registration each loaded Contracts, EventStore and EventStoreExtensions. Assigned remaining changes and refusal checks. |
| R11 · Stop | replay.py:384 | replay.py --exclude memories | Blocked with no permitted demonstrated design. Exit 1. |
| C1 | README.md:37, root_probe.py:19 | probe.py, git status | Changes confined to Platform engineering and this result. Only scratch copies received owner changes. |
| C2 | README.md:109 | tickets.py find 3.9, contract and pin checks | 3.9 blocked. Four contract tests and the Platform pin check passed. No authority or acceptance record. |
| R3, R10 · Owner comparison | Select.cs.txt:8, test_replay.py:71 | probe.py, test_nonempty_distinct_ids, test_source_alias_and_budgets | Current entry source-only. Checked the package selector, finite budgets, empty IDs and aliases. |
| R5 · Selection | replay.py:234, test_replay.py:41 | probe.py, test_selection_and_replay_bind_raw_active_bytes, test_private_feed_and_order | Actual resolver refused changed Platform (HXW008) and ordinary declaration drift. Only the exact modeled active bytes differed. Dependency and snapshot mutations refused. |
| R5, R16 · Coverage | probe.py:198, test_replay.py:120 | test_missing_projects, test_every_consumer_cell, test_service_cannot_replace_the_final_measured_test | Removing any of 11 entries or 32 candidate load pairs failed by ID. Service could not replace the test. |
| R9, R11 · Decision | test_replay.py:24 | cmp of two JSON replays, test_repeat_and_stop | Identical ordered output, SHA-256 `d31b8f3c8d2535dc64eeef07af22622810680ae4851492d521171e672809466c`. Exclusion blocked selection. |

All 16 offline tests passed. **NOT VERIFIED** on live services or hosted CI. The registration probe never started a gateway. The synthetic Git root, untrusted load logs and intentionally failing native facts give no acceptance credit.

## Review

Medium independent two-pass review covered all nine engineering files, shared callers, owner sources, ticket and contracts. Fixed the last-built DLL hazard, Dapr transport and refusal distinction, separate Memories provisioning and case projection, and protected request and receipt arguments. The reviewer withdrew a telemetry concern after checking the unconditional call to `InMemoryTelemetryEnvironment.IsEnabled` during service registration. No outstanding review gaps within the offline scope.
