---
title: "Record SM-3 evidence across every MVP module"
ticket: 12
status: blocked
interactive: true
review: "medium"
baseline_revision: "39bd15134c42c078ceacfea55f05c0286c969fee"
blocked_at: "2026-12-31"
blocked_reason: "All seven modules remain open. No minimum reached readiness, candidate receipts are absent and Parties lifecycle preparation failed with HXW009."
---

# Story 3.12 · SM-3 remains open

[Evidence and owner actions](../../../../../evidence/story-3-12-platform/2026-12-31/README.md) · [Redacted observations](../../../../../evidence/story-3-12-platform/2026-12-31/observations.json) · [Offline check](../../../../../evidence/story-3-12-platform/2026-12-31/verify.py)

## Verification & AC Proof

Line numbers refer to the evidence README. Local diagnostic attempts do not qualify candidates. [3.9](story-prove-candidate-artifact-identity-in-ci-evidence-result.md), [3.10](story-record-sm-1-evidence-for-the-complete-local-environment-result.md) and [3.11](story-record-sm-2-evidence-across-every-workspace-result.md) remain separate blocked records.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| SM-3 | README.md:3 | `verify.py` and per-owner checks | Seven open. No passing minimum or candidate receipt. |
| R3 | README.md:5 | Reconstructed five workspace closures from Git, validated all seven manifests | Four adoption checks failed. Three technical manifests validated. |
| FR-4 | README.md:11 | `hexalith-module test` in declared modes, plus refusal and minimum probes | Ten declared profiles attempted across four owners. None passed. Three owners have no suite. Real-service integration NOT VERIFIED. |
| FR-5 | README.md:31 | Seven direct Release test projects before runner attempts | Six projects passed on final attempts. EventStore passed 1,907, failed 31 and skipped two in Platform. CI order and failures recorded separately. |
| candidate revision and the expected and loaded artifacts | README.md:49 | Exact owner SHA Actions queries and ten archive digest checks | Six ordinary CI runs, one success. No authenticated decision, required suite or measured load matrix. NOT VERIFIED. |
| substituted or uncommitted inputs are refused | README.md:105 | Builds candidate and lifecycle groups, Platform comparison tests | 853 Builds tests and four comparison tests passed locally. Current design replay refused drift. Live enforcement NOT VERIFIED. |
| a baseline-only run is labelled | README.md:25 | Inspected three local test results after cleanup | All three recorded failed startup, explicit baseline-only and unpopulated expected and loaded artifacts. |
| lifecycle scenarios from Story 2.10 | README.md:75 | `scenarios.py` twice on Parties, offline lifecycle suite | Both attempts stopped before all nine rows with HXW009. 66 offline tests passed. Current live matrix NOT VERIFIED. |
| SM-C4 | README.md:25 | Runner list, exact-ID down, list and CI finalizer inspection | Six verified empty local cleanups. Foreign-resource safety, hold ordering and current CI cleanup NOT VERIFIED. |
| any module that has not adopted | README.md:67 | Checked declaration, workflow and eligibility gaps | Open per owner. McpCli test AppHost migration outstanding. |

## Review

Independent medium two-pass review covered all four files, seven declarations, CI configurations and logs, both v1 contracts, lifecycle driver and candidate boundaries. One confirmed issue allowed misplaced cleanup receipts and inconsistent retention records. After reproducing it, I bound the six receipts to their probes and checked release, preserved failure IDs and empty leftovers. The offline verifier passed the recorded evidence and refused all 16 mutations. Links passed. No findings rejected. Current service, hosted candidate and lifecycle proof remains open.
