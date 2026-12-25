---
id: 24
type: story
title: "Enforce create-only Works releases with artifact reuse"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation/story-13-18-release-decision.md, docs/implementation/story-13-18-release-approval-request.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, docs/contracts/candidate-and-attachment-policy-v1.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-gate-both-works-release-paths-in-builds-result.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-stage-the-immutable-works-product-for-package-checks-result.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-verify-the-proposed-works-delivery-without-dispatch-result.md]
after: [21]
refined: true
hitl: false
risk: high
---

# Enforce create-only Works releases with artifact reuse

## Description

Builds enforces one immutable Works package set from staging through publication in an isolated rehearsal. Works receives the enforcing source and the artifact contract for dependency checks.

Use the [13.19 comparison](story-gate-both-works-release-paths-in-builds-result.md), [13.20 staging](story-stage-the-immutable-works-product-for-package-checks-result.md) and [13.21 refusals](story-verify-the-proposed-works-delivery-without-dispatch-result.md). The comparison always withholds today. Exercise the real path up to a recording publisher with inert trust and transport. A second pack changed every archive in the rehearsal.

## Requirements

- **E13-REQ-01 — Product** WHEN the package job starts, Builds shall stage the approved Works product and direct dependencies independently of the coordinator.
- **E13-REQ-01 — Build** WHEN the version and reachable stable predecessor are fixed, Builds shall produce a single immutable set of five packages and five symbol archives for that attempt.
- **E13-REQ-01 — Custody** WHEN Works and Builds verify that set, Builds shall bind its original bytes to the issued attempt, artifact identity, report and ledger before scratch cleanup.
- **E13-REQ-01 — Create** WHEN evaluating `works-package-create-only/v1`, Builds shall require explicit create authority on the exact current main selection under the [release policy](../epic-qualify-the-works-registry.md#release-dependency).
- **E13-REQ-06 — Freshness** IF any required binding changes during a wait, download or handoff, THEN Builds shall refuse further action.
- **E13-REQ-06 — Bytes** IF the publisher cannot consume the original verified bytes, THEN Builds shall stop without rebuilding, repacking or substituting content.
- **E13-REQ-06 — Resume** IF a Works release would resume or complete a marked draft, THEN Builds shall refuse it before any write.
- **E13-REQ-06 — Outcome** IF repository identity or an enabled Works outcome is missing, malformed or inconsistent, THEN Builds shall fail closed.
- **E13-REQ-06 — Staging** IF an attempt loses ownership, THEN Builds shall prevent further consumption of its receipt.
- **E13-REQ-06 — Cleanup** WHEN the job terminates, Builds shall retire only its own processes and scratch resources.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

[Offline limits](../epic-qualify-the-works-registry.md#implementation-inputs) apply. Implement in an isolated Builds successor only. Preserve disabled behavior, unrelated repositories, ordinary CI, immutable source checks, protected environments and production gates. No live reader, release switch, external write or actionable output from fixtures. Keep the existing diagnostic path nonqualifying.

## Verification

| Input through the real entry points | Observable result |
| --- | --- |
| Empty product environment, inert pending request, direct repositories, two coordinators | Preparation supplies the reviewed product commit/tree and fresh private directory. No prefilled exports. Refuse missing authority, mutable inputs, stale audit, path replacement and dirty or mixed sources. |
| Eligible exact main push or manual `ci.yml` plus separately issued manual `qualification.yml` | Require one successful `custom-package-inputs` check on the latest issued attempt, exact issuer/job/report, accepted delivery, workflow/action hashes, computed version, predecessor tag/target and three current role decisions. Check specific action permission separately. Workflow success, PR, skipped/duplicate job, older success, diagnostic report or caller-supplied trust cannot qualify. |
| Inert authorized create through staging, collection, transfer, draft creation, outcome and publisher | Observe one pack per package, one immutable artifact, five package-only consumers and ten matching archive hashes at every handoff. Preserve the producing run/attempt separately from the consuming release run. Compare the exact bytes at a recording sink. Zero repacks, external writes or real permissions. A blanket refusal alone fails this control. |
| CI wait or download followed by expiry, deletion, withdrawal, newer pending/failed/cancelled attempt, changed delivery, predecessor, archive, symbol, ZIP or report | Fetch current artifact metadata again after the wait and at handoff. Verify producer, digest and actual download through the production API shape. Require a specific refusal for missing download capability. Reject replay even with a matching version or DLL. |
| Current or older marked draft, direct completion, retry, nightly dispatch, replayed outcome, missing/empty/non-string repository or enabled no-op | Resolver, direct draft/completion, outcome and publisher independently reject ineligible transfers. No success through a no-op. Retain normal disabled and non-Works control results. |
| Concurrent begin/complete/consume, second consumer, cancellation, timeout, PID reuse | Prove single ownership or serialize shared transitions. Only the current receipt is consumed once. Terminate owned process groups before reaping, wait for children and leave unrelated processes untouched. No residual export or usable partial artifact. |

Run in a private Builds copy with the frozen inputs under [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). Set `WORKS_ROOT`, `WORKS_RELEASE_DELIVERY` and `HexalithBuildsRoot` to the isolated Works, CiCd and Builds fixture repositories as in the 13.21 joined checks. Verify that the frozen product comparison actually ran. Retain the 53 resolver and nine staging cases plus new regressions. Run affected listener-free release adapter, build, draft, completion, outcome and publisher tests. Record exact discovery, zero skips, patch and evidence digests, pack count and byte comparisons for [Works alignment](story-align-the-five-works-packages-with-verified-dependencies.md).

```bash
python3 -B -m unittest discover -s Github/lib/tests -p 'test_release_state.py' -k ReleaseStateTests -v
python3 -B -m unittest discover -s Github/lib/tests -p 'test_works_staging.py' -v
python3 -B -m unittest discover -s Github/lib/tests -p 'test_release_outcome.py' -k OutcomeReductionTests -v
```

## References

- Parent — [Epic 13 decisions and holds](../epic-qualify-the-works-registry.md#release-dependency)
- Evidence — [13.20 code review](story-stage-the-immutable-works-product-for-package-checks-result.md#code-review), [13.21 release paths](story-verify-the-proposed-works-delivery-without-dispatch-result.md#release-paths-and-rollback)
- Contract — [shared record](../../../../../docs/implementation/story-13-18-release-approval-request.md#shared-decision-record), [candidate policy](../../../../../docs/contracts/candidate-and-attachment-policy-v1.md)

## Notes

Reuse `Github/prepare/prepare_linux.py` and `Github/lib/works_staging.py`, including the independent collector. Connect the actual job path and protected decision, issuance and artifact reads with inert dependencies for tests. Keep the pending request distinct from observed outputs. Extend `works_release.py` and the existing `release_state`, `release_build`, `release_draft`, `release_complete`, `release_outcome` and `release_publish` flow. Reuse the bounded download in `DraftApi`. Resolve the stale `upload.metadata` read, absent `release_state.Api.artifact_bytes` masked by `AttributeError`, repository and no-op guards, `Attempts` ownership and `package_archive.bounded_process` cleanup. No parallel resolver or artifact service.

High risk. A valid earlier approval could survive a changed payload. Also revoke one decision during the last owner read and check that the recording publisher receives nothing.
