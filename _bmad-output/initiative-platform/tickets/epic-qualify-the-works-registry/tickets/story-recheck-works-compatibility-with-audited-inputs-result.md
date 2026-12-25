---
title: "Recheck Works compatibility with audited inputs"
type: bugfix
ticket: 22
created: '2026-12-25'
status: built
baseline_revision: 'f52027da10aa4ae0c4f3f605bd77339b50854c4d'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: [_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-prove-works-compatibility-and-supply-caller-cases-plan.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-rehearse-the-released-registry-binding-offline-result.md, docs/package-catalog-qualification.md, docs/works-host-parity.md, docs/contracts/candidate-and-attachment-policy-v1.md, docs/contracts/realm-contract-v1.md, _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md]
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E13-REQ-01, E13-REQ-02, E13-REQ-06, INV-1, INV-2, INV-3, INV-4

The reviewed IntegrationTests restore refuses YamlDotNet 18.1.1. Reproduce that result and check both readers on a separate clean owner catalog fixture with real cached audits. A version label alone cannot identify the loaded client.

## Boundaries & Constraints

**Always:** Preserve INV-1 authority, INV-2 single-writer and deployment holds, INV-3 sanitized evidence and INV-4 Works ownership. Keep existing worktrees and shipping pins unchanged. Limit Git fixture objects to disposable copies.

**Never:** Suppress audit, override versions at runtime, change frozen vectors, publish, commit work, push, dispatch, invoke parity or the race, start services or grant clearance. Leave readiness to 13.13 and release rechecks to 13.14 and 13.15. Stop after 13.22.

## I/O & Edge-Case Matrix

| ID | Input | Required observation |
| --- | --- | --- |
| E13-REQ-01, INV-4 | Reviewed source and historical Builds substitution | Exact trees, tools and loaded assemblies. Refuse a same-label client replacement. |
| E13-REQ-02, INV-1 | Four shapes, eleven additions, two starts | Both reads, catalogs, validators, six fences, six occurrences and protected ingress pass. |
| E13-REQ-06, INV-3 | Pinned advisory, missing audit data, altered source, vector, direction or suite | Sanitized nonzero refusal without partial success. |
| E13-REQ-06, INV-2 | Successful local rehearsal | Old readers incompatible, exclusion required and writer clearance withheld. |

</frozen-after-approval>

## Code Map

Works paths refer to `../works-registry-13-22`. Reproduce the [reviewed six files](story-rehearse-the-released-registry-binding-offline-result.md#scope-and-input-reconciliation) without sparse checkout. Reuse the byte exchanges, exact xUnit argument inventory and offline cache configuration. Platform's test adapters use the direct Builds catalog and locked published tool. The joined feed is separate.

## Tasks & Acceptance

- [x] `scripts/registry-g5/` — reproduce the reviewed input and a separately identified fixture using only the upstream YamlDotNet catalog fix. Retain the source comparison.
- [x] `scripts/verify-registry-g5.py` — enforce independent sources, SDK, published tool, dependency and audit expectations, including the actual IntegrationTests assets. Retain the original refusal.
- [x] `scripts/registry-g5/Probe.cs` — bind both probe executions to exact loaded SDK identities, including the discovery client. Exercise a real same-label substitution.
- [x] `scripts/tests/test_verify_registry_g5.py` — add negative controls. Check the reviewed caller and protected ingress tests unchanged.
- [x] `docs/work-tree-shape-guard.md` and this result — document reproduction, evidence, remaining owner action and holds.

**Acceptance criteria**

- E13-REQ-01 WHEN either reader runs, G5 shall identify the exact clean inputs and measured binaries.
- E13-REQ-02 WHEN the audit passes, G5 shall verify both directions against frozen bytes and both start sequences against the selected catalog and validators.
- E13-REQ-06 IF any required input, cache hit, read, protected leg or test row is absent or changed, G5 shall refuse without exporting raw diagnostics.
- E13-REQ-06 WHEN reporting results, G5 shall withhold writer clearance.

## Implementation Notes

The [isolated Works checkout](../../../../../../works-registry-13-22/) started clean on `fix/registry-13-22` at the recorded base. It holds the reviewed files and G5 changes unstaged. The recipe reconstructs fixture objects inside the disposable job only. It never writes to the original review checkout, shared indexes, shipping gitlinks or Platform locks.

Use the [rehearsal script](../../../../../../works-registry-13-22/scripts/registry-g5/rehearse.sh) from the isolated Works root with the local sibling repositories and [cached inputs](../../../../../../works-registry-13-22/docs/work-tree-shape-guard.md#reproduce-the-offline-check). It selects .NET 11.0.100 privately and runs the two ticket commands with the network isolated.

```bash
export EVIDENCE="$(mktemp -d "$HOME/.local/state/registry-13-22.XXXXXXXX")"
TMPDIR=/dev/shm run-with-temp unshare -Urn bash -eu scripts/registry-g5/rehearse.sh
```

## Plan Change Log

Review tightened input checks within the approved verification scope. Neither the Works product nor the audited dependency fixture changed.

## Review Triage Log

Quick review identified three medium corrections and one reporting item. No high, low, false or uncertain findings.

| Finding | Verdict | Evidence and action |
| --- | --- | --- |
| Verifier test inventory | Medium, patch | The preparation manifest protected all four files, but the standalone driver checked only the probe contents. Pinned the other verifier inputs so a same-name change or deletion cannot stand in for the test inventory. |
| Restore graphs | Medium, patch | IntegrationTests and Composition checked all package hashes. Probe and UnitTests checked SDK versions only before an early return. Bound each restore to the reviewed package graph and require clean audit logs. |
| Reviewed directory name | Medium, patch | The basename influenced both SDK selection and a launch-failure diagnostic. Selected explicit roles and fixed labels. |
| Result completeness | Report only | The in-progress report ended at the reviewed refusal. Added the verified successor, results and holds below. |


## Design Notes

The upstream Builds change `7117d5bbd2b2185d5de97758f8c0111bb3d60c74` fixes one catalog line. Taking its whole repository would also change EventStore, Folders and Tenants. The recipe replays just that change on Builds `27a6f6b1123fdc961388b149a0145ffa406a9f97` to produce the 18.1.2 catalog fixture `5a888971f967dbef6f4983caa9fa0e3f9450bdbf`, tree `0805ea06aa6425dd4c8a43cb7d31f287efbb30b3`. Its full-index patch SHA-256 is `90f2f84cc7bd74da081958a0428ef4eecae2bdce0155a0adf23c759b1b3d26f2`. The independent comparison below also records the same change using eight-character diff indices. Only this direct gitlink differs between the reviewed Works product and the audited Works fixture `061468e35672bfd84f14358c722adbad31f42907`, tree `eb2709c7dbd8c6256cc8d64ec028fd47de329ca9`.

Historical Works `7e7d622e746625ea7df54068b8acf1de0dd7a47a` records Builds `3dd0b2970434a6a6735e341c42f008a3eb5db688` for EventStore 7.1.0. Its scratch copy used the documented Builds substitution `bfa7787108f7abf82c518681b70740e893147e99` for 7.0.1. The successor kept EventStore 7.4.0 and the Platform test adapter's CLI 6.22.0. Neither reader used the disposable 13.11 joined feed.

## Verification

Run the [story commands](story-recheck-works-compatibility-with-audited-inputs.md#verification) from a full clean successor inside `run-with-temp bash -eu` with direct inputs and cached advisories. Require all 19 existing Python tests and added controls, 15 policy, 22 golden and four harness-refusal rows with zero skips. Retain only sanitized reports outside scratch.

## Reviewed input and original refusal

In a network-isolated `run-with-temp` job, the [source comparison](/home/administrator/.local/state/registry-13-22.ARZUziBH/review-inputs.json) matched the 13.11 base tree `b037631a07285e673344f9fba36027774b764fd8`. The six-file patch SHA-256 `ba029f33c3fe4a26d5bcb665ae77450bc1642056087fe27e1d11e3d7f50c62f0` reconstructed `dd9e418155152473615bfa30c990529276ba56f0`, tree `5b26cffe51ce5cbe212add033bb6662989817dec`. Full clean Works, Builds, Platform and Parties copies used only local objects. The 19 reviewed Python tests passed with zero skips.

The installed SDK initially rolled to 11.0.101 and G5 refused it. With 11.0.100 selected privately, the [original driver](/home/administrator/.local/state/registry-13-22.ARZUziBH/pinned-driver.json) exited 1 at IntegrationTests. Repeating the [Release build](/home/administrator/.local/state/registry-13-22.ARZUziBH/pinned-audit.json) with the same restore settings confirmed NU1903 on YamlDotNet 18.1.1 in the restored assets, with index, base and update cache hits. An [empty HTTP cache](/home/administrator/.local/state/registry-13-22.ARZUziBH/missing-driver.json) gave `offline.audit` and exit 1. The earlier local version override remains diagnostic only.

For each EventStore version, the Contracts, DomainService, ServiceDefaults and Client archives matched the separate NuGet HTTP cache. Their DLL bytes matched the extracted package assets and the informational revisions matched local tags. The 7.4.0 package hashes also matched the owner lock at Platform `5943841526f68eb754888c7069035d765b874da7`. The direct test adapter remains Platform `5c9e5cabe0d923a0bc2187c0567e0effe203d9d7` with its own locked CLI. The comparison records the independent hashes, including the cached audit pages.

## Final result for readiness

**Offline pass only. Writer clearance withheld.** After the three review corrections, the full clean successor was `8beefbd5774f46fc0d15fe65ef27a61c1db05aa7`, tree `bd5595e94345368cdd53c9c4fb48640626721107`. The only changes over the audited Works fixture were the driver, probe, Python tests and guide. Their full-index patch SHA-256 was `155162483017e30e670c65b712e1ccecbd0846c25673a3d0562a5e83ada26be1`. The [source comparison](/home/administrator/.local/state/registry-13-22.z6sjY5q3/sources.json) records the exact direct inputs, catalog changes and verifier manifest. The [sanitized G5 report](/home/administrator/.local/state/registry-13-22.z6sjY5q3/report.json) has SHA-256 `0fce9397d215aa027ec79498b4ea6c3dd90d773c7f8e38752250b40882b70c7d`.

| Check | Observation |
| --- | --- |
| E13-REQ-01, INV-4 · Dependency selection | The [reviewed restore](/home/administrator/.local/state/registry-13-22.z6sjY5q3/reviewed.json) exited 1 with NU1903. The successor selected YamlDotNet 18.1.2 through the catalog, with no local override or suppression. Both probes, UnitTests, IntegrationTests and Platform.Composition matched independently captured package graphs. The other 174 IntegrationTests packages and 136 Composition packages retained their identities and hashes. |
| E13-REQ-01, INV-3 · Binary identity | Both write/read pairs agreed on all seven loaded assemblies per reader. All eight EventStore hashes matched the independent package measurements. The two same-label Client substitutions each failed at the digest check after loading. |
| E13-REQ-02 · Historical to successor | CreateWorkItem, SpawnChild, WorkItemCreated and ChildSpawned kept their historical bytes. No authorization or Registry edge was inferred. The shared catalog and validator comparisons passed. |
| E13-REQ-02, INV-2 · Successor to historical | The historical reader retained prior fields, dropped authorization and lacked five new commands and six new events. The expected incompatibility was observed. Old readers must be excluded before any new writer. |
| E13-REQ-02, INV-1 · Caller sequences | The two distinct starts exercised all 20 successor adapters. Each task reached InProgress. Each separate parent stayed Created with exactly one attached child after replay. Six incomplete fences, six occurrence vectors, all six protected legs and both parented create forms were checked. |
| E13-REQ-06 · Completeness | 31 Python tests passed, including all 19 original controls and 12 added controls. Release passed 15 policy, 22 golden and four harness-refusal rows. Zero skips. Both directions and exact argument inventories were required. Ruff, shell syntax and whitespace checks passed. |
| E13-REQ-06, INV-3 · Negative cases | [Independent mutations](/home/administrator/.local/state/registry-13-22.z6sjY5q3/negative-checks.json) each exited 1 for an absent audit cache, a changed frozen CreateWorkItem vector, an altered protected test and a changed Builds catalog. No partial success or raw child output was exported. |

The checks used the 24 December 2026 advisory snapshot. G5 verifies the SDK summary and three NuGet file hashes and requires the original current SDK refresh marker. A refreshed snapshot needs review before repeating this fixture. Two pre-review runs on the same input agreed on the source, external SDK hashes and outcomes but differed in the locally compiled Works DLL hashes. Bind evidence to a single run. The checks establish identity within each run. They do not establish reproducible Works binaries across builds.

### Adoption decision · 2026-12-25

The requester adopted the Story 13.22 proposal to update YamlDotNet from 18.1.1 to 18.1.2 in the Builds catalog while retaining EventStore 7.4.0. The [source comparison](/home/administrator/.local/state/registry-13-22.z6sjY5q3/sources.json) identifies the tested one-line change. This records the dependency choice only. Shipping pins remain unchanged and writer clearance remains withheld.

### Remaining gates

Builds and Works still need to incorporate the fix into the shipping selection through their release process. This fixture required no Platform source or tool-lock change. Reconcile the final Platform selection and repeat G5 against the actual releases under 13.14 and 13.15. Exact-source CI and fleet exclusion remain unverified. No review corrections were deferred.

13.18 stays blocked and 13.13 waits for the remaining owner decisions and evidence. Keep 13.1 open, 13.2 on HOLD, Works 6.1 in progress, 6.2 on hold and Step 5b NO-GO. No release, live execution, parity, race or recovery XML. The work stops at 13.22.
