# Measurement proof and Story 4.9 decision criteria

**No observations or approved maximum exist in this plan.** Use these criteria to review the [future attempt](execution-plan.md). A successful negative test demonstrates that uncertainty was detected. It supplies no lag sample for the missing interval.

## What counts as one event

1. **Declare the expected work independently.** Before submission, record run, attempt, case, operation ID, synthetic actor and subject aliases, client, resource, action, expected event class, types and multiplicity. Map group changes to admin records and session actions to user records using the pinned provider’s documented fields. Include secondary events and any observer-generated traffic. Explain every exclusion before the run.
2. **Resolve actual source identities.** Bracket each request and acknowledgement. Join by a documented propagated identifier or a unique synthetic subject/resource and action with no overlapping ambiguous operations. Require a stable source key scoped by instance, realm, stream and native event ID or documented equivalent. Record applicable partition and cursor. A client operation ID alone proves no emission. Time proximity, list position and an assumed global Keycloak sequence are invalid joins.
3. **Account for all outcomes.** For a timeout or failed request, use independent source evidence to resolve commit or absence, including expected error events. Preserve the original attempt on retry. An unexplained missing, extra or ambiguous event prevents a complete cut. A reversal has two effects even if final membership is unchanged.
4. **Compare contents.** Freeze a versioned canonical projection of the required fields for each class. Include source key, original time and precision, action/type, synthetic actor, target, client or resource, result and relevant change details. Compare independent source and sink projections field by field in private scratch. Retain safe aliases, digests of sanitized projections and comparison outcomes. A matching count or exporter-supplied digest alone cannot prove equality.

## When capture is proven

For each source stream or partition, start at the verified baseline. Use a documented closed snapshot or equivalent source completeness proof through a declared cut. Bind its identity, cursor range, paging continuity, retention and any late-arrival guarantees. For unordered streams, reconcile the entire finite expected set through that cut. If source completeness cannot be proved, repeated identical polls cannot close the cut.

| Proof | Independent check |
| --- | --- |
| Durable commit | Match the producer receipt to the documented persistence condition for the exact off-primary record version. Retain the condition, version, commit evidence and observation time. Send time, queue acceptance and HTTP success alone are insufficient. |
| Readback | After durable commit, use the separate observer to fetch the exact version directly, bypassing exporter state and caches. Confirm identity, content and scope. Record request and completion times. |
| Checkpoint | Read the persisted export checkpoint independently. Bind its generation, predecessor, source cut, covered keys or documented cursor semantics and corresponding sink versions. Compare against source and readback sets. A checkpoint assertion alone cannot establish coverage. |

For a closed cut let `E` be the independently enumerated relevant source keys reconciled to requests, `D` the keys with proven commit and matching readback, and `C` the keys proven covered by the durable checkpoint. Require **`E = D = C` within the cut**, with no unresolved requests, conflicts or unexplained records. Preserve duplicate attempts separately. Collapse only identical replays of the same key. Reject a checkpoint that skips a hole, regresses without explained replay or loses history across restart. Combine streams only through a cut proven complete for each.

**Example for review.** An older removal A is pending when login B is read back. B’s delivery can be logged. The combined frontier still stops before A. Silence, retry and an exporter restart leave A’s original age intact. Only independent proof for A and B and a covering persisted checkpoint can close that cut. If A never appears, report the gap and withhold the maximum.

## How to time the proof

- **Start.** Use the documented authoritative source occurrence or commit point for each class. Keep source time, semantics, precision, client pre-submit and acknowledgement brackets. If commit is unobservable, label a controlled interval **pre-submit to verified capture** and start before the first request. It includes request and processing delay and applies only to correlated controlled events. Keep it separate from source-commit lag. Require an explicit decision on its applicability to the eventual monitored path.
- **End.** Use the first independent observation at which all three proofs hold for the event and all older required events. Include cut closure and reconciliation time. Do not backdate the end to an earlier write or checkpoint timestamp.
- **Clocks.** Retain UTC source, synchronization evidence, offset and uncertainty including resolution and drift at each endpoint. Use existing instrumentation. Capture monotonic readings in the same observer process with process and boot IDs. Compare monotonic deltas only within one continuous clock domain. Preserve exporter restart IDs separately.
- **Upper endpoint.** With comparable UTC observations `s` and `f` and conservative error limits `us` and `uf` in milliseconds, report `ceil((f + uf) - (s - us))` ms. Retain the inputs and raw elapsed time. Cross-check like-for-like monotonic brackets, allowing for their precision. For a continuous pre-submit observer, also retain its monotonic elapsed upper estimate including clock error. Use the more conservative compatible estimate for the same interval.
- **Pending age.** Track the oldest unproven start across both streams at each sample and transition, including queueing, retries, quiet periods, restart and drain. Preserve the original start and last proven frontier across process changes. Report an observed pending age separately from completed intervals. Missing observations are unavailable, never zero.
- **Verdict.** Classify proven loss, changed contents, false advancement or negative/inconsistent elapsed time as failure. Unknown comparability, missed coverage, uncertain timing or an unverified endpoint is inconclusive. Neither permits a numeric pass. Preserve evidence of recovery separately. A clean rerun must identify what changed and why earlier failures no longer apply.

## Story 4.9 review packet

Proposed future location is `_bmad-output/implementation-artifacts/evidence/epic-4/4-19/<run>/<attempt>/`. Keep a separate indexed directory per attempt, including aborts and failed or inconclusive trials. Preserve sanitized raw observations alongside derived summaries. Retain only public identities, synthetic aliases and credential references. Exclude secrets, tokens, private keys, raw admin representations and personal data from logs, arguments and errors.

| Record | What a reviewer must be able to reproduce |
| --- | --- |
| Manifest and inventory | Exact source, configuration, commands with value-free arguments, tools, exporter, sink, placement, independent access proof, approved budgets and actual deviations. Include evidence digests and references to the run authorization. |
| Event ledger | Request and source maps, original times, clock evidence, queue and retry history, exact-version receipts, independent comparisons, checkpoint generations, cut membership and set differences. |
| Case timeline | Planned and achieved load and faults, interruptions, restarts, oldest pending history, recovery, counts expected/observed/unique/duplicate/missing/conflicting, each interval calculation and verdict. |
| Closeout | Child exit results, disposal inventory, access revocation, independent cleanup proof, deadlines, residue and evidence retention owner. Link all earlier attempts and unresolved gaps. |
| Decision brief | Worst conservative upper endpoint and its event for each comparable case, class and timing method, then the worst across the supported envelope. List excluded or unproven regimes and reasons. Averages and percentiles are diagnostic only. |

### Ratification remains a separate decision

1. Platform checks representativeness, coverage, clocks, fault recovery and cleanup. Resolve failures and obtain complete replacement evidence for affected claims. Missing evidence cannot be offset by a larger number. Finite trials describe the exercised conditions and cannot guarantee an absolute maximum.
2. Platform proposes a finite monitored maximum only after reviewing the worst supported intervals, justified operational headroom and tolerable loss exposure. Administrator records the joint Story 4.9 decision in `docs/contracts/identity-event-capture-lag-v1.md` **only after ratification**. Record units, start and end semantics, target and covered load/fault envelope, evidence references, monitoring method, accountable owner and revisit conditions. Platform Maintainer `@jpiquot` is proposed only.
3. Revisit after source, exporter, sink, durability, placement, load or clock-uncertainty changes, a missed event or a breach. A breach notifies Administrator and the deputy. This decision adds no promotion-stop setter or clearance rule.
4. Apply the accepted loss window only to **non-admission identity-provider removals**. Signed production-admission records and recovery revocation reconciliation retain independent authority. Neither the 30-day currency window nor any monitor or admission-check cadence supplies the maximum.
5. Final 4.19 staging qualification and Stories 6.2 and 6.12 consume the ratified value. The [recovery-point contract](../../../docs/contracts/recovery-point-v1.md) separately requires target, policy, complete cut, durable frontier and conservative lag in milliseconds. Equality to the future maximum passes that comparison. Missing, inconclusive, negative or over-bound evidence refuses. This isolated packet supplies no production frontier or recovery acceptance.
