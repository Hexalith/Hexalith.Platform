---
ticket: 17
status: "in-progress"
type: "chore"
v6_key: "4-17-select-and-qualify-the-durable-production-broker"
v6_source: "_bmad-output/implementation-artifacts/spec-4-17-select-and-qualify-the-durable-production-broker-7.md"
baseline_revision: "66c8b2bed82213ee4038da525eab5e81e78bbc13"
v6_record_status: "done"
title: 'Story 4.17 slice: apply RabbitMQ-first remediation priority'
created: '2026-11-14'
route: 'oneshot'
story_key: '4-17-select-and-qualify-the-durable-production-broker'
baseline_commit: '66c8b2bed82213ee4038da525eab5e81e78bbc13'
review_loop_iteration: 0
context:
  - '{project-root}/references/Hexalith.AI.Tools/hexalith-llm-instructions.md'
  - '{project-root}/references/Hexalith.EventStore/AGENTS.md'
---

<frozen-after-approval reason="human-owned intent — owner directed apply recommended after the detailed tradeoff assessment">

## Intent

Apply the accepted remediation recommendation to the existing Platform and EventStore
handoffs: prioritize RabbitMQ Package A (publish-error propagation, cancellation and
reconnect) first, then Package B (opt-in mandatory publishing and correlated returns).
Retain the existing upstream issues and their acceptance requirements. This selects
engineering priority; it establishes no upstream implementation or supported delivery.

Keep Kafka pressure paused without a concrete supported Produce-rejection mechanism.
Keep rotation instrumentation paused without a supported completion/discrimination
witness or separately accepted correlation design. If Kafka is strategically required,
a pressure-contract discussion precedes further speculative tuning/instrumentation;
no predicate change is accepted here. Kafka re-entry remains independent of RabbitMQ.

Use normal planning checkpoints to inspect the existing issues and official releases;
create no monitoring service or scheduled automation. RabbitMQ execution re-entry needs
an official supported Dapr release embedding the required fixes, EventStore exact input
admission, Builds alignment and a separately accepted Platform full-matrix proposal.
A future focused upstream contribution needs its own concrete implementation scope.

Preserve all 24 vectors, predicates/time bounds, original work packages, packets, custody
obligations and authority labels. Both parents remain in-progress, five guarantees
REJECTED/open, technical FAIL (20/24), selection null and production eligibility FAIL.
This local priority update includes no broker run, runtime/profile/lock adoption,
deployment, storage change, new external message or Git publication. Only this bounded
priority-application slice may finish.

</frozen-after-approval>

## Implementation Notes

**Historical draft investigation, before the owner's priority decision:**

Intent gap: missing new supported input. Current footprint: this draft only; no new
callable interface. Future execution/adoption has separately gated external effects.
Started clean on main at the baseline. Loaded valid Epic 4 context and completed 4.15
continuity. An independent read-only investigator confirmed no overlooked local task;
another reconciliation would duplicate work.

GitHub connector checks completed by 2026-11-14T08:31:54Z found
[4764](https://github.com/dapr/components-contrib/issues/4764) and
[4765](https://github.com/dapr/components-contrib/issues/4765) open, unchanged since
submission, with zero comments; separate comment reads were empty. Latest-release
endpoints returned [Dapr 1.19.1](https://github.com/dapr/dapr/releases/tag/v1.19.1)
(ID 429942238) and [components 1.19.0](https://github.com/dapr/components-contrib/releases/tag/v1.19.0)
(ID 420524535). These bounded observations provide no new supported-delivery/admission
evidence; they do not prove universal impossibility.

**Accepted priority application:**

- The owner's subsequent “apply recommended” resolves the previous Open Question by
  selecting the detailed recommendation. The previous prospective successor tasks
  are replaced by this bounded priority application; no missing technical input is invented.
  No intent gaps or irreversible effects remain in this document-only slice.
- Footprint: this spec, Platform's existing next-candidate intake, EventStore's existing
  evidence contract, its parent current pointer and one field in its existing deferred
  entry. Reuse existing work packages/issues; preserve their exact historical bytes.
  EventStore starts clean on main at cf803659c8bdb965d26b479fc6547a6be08801c7.
- Verify append-only history apart from explicit current pointers, unchanged frozen
  parent requirements, exact changed-file allowlists, immutable work packages/receipts,
  original 94-input/24-vector audit, statuses and changed-line whitespace. Use one blind
  reviewer; behavioral tests are unnecessary for this prose-only decision.
- User-supplied AGENTS instructions require run-with-temp for disposable verification
  jobs. Store scratch only below its TMPDIR and wait for child work before exit.
- Initial sprint sync is a no-op because the parent is already in-progress. Preserve
  that status through finalization under the accepted intent above. Keep this result
  local: the workflow disallows unrequested push, while owning Git instructions require
  publishing submodule changes before a superproject commit; do not trigger that
  publication prerequisite to satisfy the generic automatic-commit step.
- Applied the priority table and current pointers in both handoffs, updated the EventStore
  parent current summary, and appended one remediation_priority field to its existing
  deferred item. Original work packages and all earlier historical lines are retained.
- Initial verification passed under run-with-temp: the exact retained parent Bash audit
  verifies 94 locked inputs, protected/candidate bytes, frozen requirements, all 24 vectors,
  20 PASS/4 FAIL/five historical dispositions, original identities/authority/statuses and
  immutable links. The separate scope/history check passed: exactly four existing documents
  plus this accepted spec, valid local links, original work-package hash, unchanged heads,
  indexes and gitlink, and changed-line whitespace in both repositories. No behavior changed.
- Only the one-shot blind document-review layer is active; separate behavioral edge-case
  and verification-gap review layers are unnecessary for this document-only decision.
- Clarification of the historical GitHub observation: “unchanged since submission” refers
  to issue state and updated_at equalling the recorded creation timestamps, plus empty
  comment reads. It does not claim a fresh byte-for-byte title/body comparison. The source
  readbacks are in this build conversation; this slice performs no fresh remote-state check.
- Independent blind review returned four findings; all receive simple prose corrections.
  Labelled earlier draft notes as history, clarified the bounded issue observation,
  documented repeatable verification below, and assigned material release observations
  to the EventStore 3.21 maintainer in existing sprint planning and the reopened broker item.

- Final post-correction checks passed, including execution of the exact commands retained
  below. All 94 locked inputs, original vector/authority/status identities, protected
  historical bytes, new links/anchors and changed-file limits are preserved. All four
  review findings are corrected; none deferred. Only this local priority slice is done;
  both parent stories and all unsupported-delivery dependencies remain open. Heads,
  indexes and gitlink are unchanged; no commit, push, source adoption or broker run occurred.

Repeat the retained audit from the Platform root with the wrapper required by the user:

```bash
run-with-temp python3 -B - <<'PY'
from pathlib import Path
import re, subprocess
path = Path('references/Hexalith.EventStore/_bmad-output/implementation-artifacts/spec-3-21-production-dapr-runtime-pin-and-durable-broker-qualification.md')
blocks = re.findall(r'```bash\n(.*?)\n```', path.read_text(), re.S)
audit, = [block for block in blocks if 'PASS: 94 inputs;' in block]
subprocess.run(['bash', '-eu'], input=audit, text=True, check=True)
PY
git -c core.commitGraph=false diff --check
git -C references/Hexalith.EventStore -c core.commitGraph=false diff --check
git -c core.commitGraph=false diff --name-only --ignore-submodules=all
git -C references/Hexalith.EventStore -c core.commitGraph=false diff --name-only
```

The audit block is retained in the parent's “Reproduce the offline checks” paragraph;
expected output is its PASS line for 94 inputs and the original 24-vector outcomes.
The diff checks expect no whitespace errors and only the four existing documents named
above. The accepted spec is additionally untracked. The supplementary scope/history
assertions were one-off checks in the build conversation, not a maintained test fixture.
Inspect `git diff` in each owning repository to repeat the additions/current-pointer
history review. No qualification result is regenerated by these offline checks.

## Review Triage Log

| Finding | Verdict / route | Checked evidence and correction |
| --- | --- | --- |
| B1 draft-only notes look current | low / patch | The original investigation notes were retained verbatim but lacked chronology labels. Added explicit historical/current labels; the accepted intent and later footprint govern. |
| B2 verification lacks reproduction references | low / patch | The source audit exists in the EventStore parent, while supplementary assertions lived in this conversation. Added exact wrapper extraction and Git commands, expected coverage/output, audit location and limits of the one-off scope check. |
| B3 issue “unchanged” is ambiguous | medium / patch | The recorded reads establish issue state/timestamps and empty comments, not new full-body equality. Added that explicit limit and identified conversation readbacks; no new verification is claimed. |
| B4 manual follow-up lacks an accountable role/record | low / patch | Assigned checks to the EventStore 3.21 maintainer when the existing item is discussed in normal sprint planning; linked its existing reopened broker item and defined dated records for material changes, without new scheduling or repetitive no-change documents. |

## v6 story contract

As a Platform maintainer,
I want a durable broker selected and qualified for hosted environments,
So that event delivery survives failures, with retention, dead-lettering and backlog recovery.

**Repo:** Hexalith.Platform with EventStore · **Covers:** AR-56 (broker)

**Acceptance Criteria:**

**Given** the broker candidates
**When** one is selected
**Then** the broker follows EventStore's adopted Kafka target and Story 4.9 records the final selection in the accepted `ProductionProfileV2` inventory. EventStore AD-26 excludes Redis pub/sub

**Given** a Kafka-only successor is proposed on the supported Dapr tuple before Story 4.9 ratifies the hosted inventory (Phase A — disposable hosted 12-vector qualification)
**When** it enters qualification intake
**Then** it consumes exact pre-ratification candidate inputs from named suppliers:
- **EventStore Story 3.21:** the versioned Kafka-only execution profile and runtime lock (`deploy/dapr/qualification/<kafka-profile>.json`), source provenance for claimed Kafka pressure/rotation remedies, and the independent verifier;
- **Platform Story 4.17:** the hash-bound candidate configuration JSON, frozen dispatch revision/gitlink, and one-attempt execution authorization;
- **Hexalith.Builds (adopted in EventStore and Platform):** reconciled Builds tool/catalog and .NET SDK package readback;
- **Platform Story 4.5:** exact Dapr runtime and embedded `components-contrib` parity with `eng/helm-qualification/dapr-<ver>.json`
**And** intake verifies the outstanding Kafka pressure and rotation predicates against those supported inputs before an attempt is allocated, and an authorized successor must run and pass all 12 Kafka vectors through the independent verifier. RabbitMQ is deferred under DW-28 until separately qualified.

**Given** a verified Phase A 12/12 Kafka technical pass, Story 4.16's staging Dapr envelope evidence (bound to the same Story 4.5 Dapr candidate lock), Stories 4.14–4.15's staging foundation, and Platform Composition's declaration-derived Subscription renderer (Phase B — staging broker qualification)
**When** the Kafka candidate is qualified in staging before Story 4.9 ratifies the inventory
**Then** at-least-once unordered delivery, message identity, deduplication, dead-letter capture, delivery retention and backlog recovery are each demonstrated on those exact bound runtime and broker identities
**And** for every declared topic composed in a hosted environment, Platform renders its Subscription with the bound component and dead-letter policy

**Given** passing Phase A and Phase B qualification results
**When** Story 4.17 hands off the qualification results
**Then** Story 4.9 receives the verified 12/12 Kafka pass and matching staging proof bound to the exact Story 4.5 and 4.16 Dapr identities. Selection stays `null` until Story 4.9 accepts the matching inventory and EventStore Story 3.19 publishes the canonical profile via PR/release review. Production eligibility stays `FAIL` until the separate EventStore promotion prerequisites pass. [Approved Dapr adoption](../../../sprint-change-proposal-2026-11-23/sprint-change-proposal-2026-11-23.md) · [Approved Kafka-only scope](../../../sprint-change-proposal-2026-11-26-kafka-only/sprint-change-proposal-2026-11-26-kafka-only.md) · [AD-26 course correction](../../../sprint-change-proposal-2026-11-29-ad26-staging-and-promotion/sprint-change-proposal-2026-11-29-ad26-staging-and-promotion.md)

**Owner-accepted bounded local/CI work (2026-11-11):** The owner selected the
recommended manual hosted workflow for the first Platform configuration candidate.
Platform accepts implementation ownership of the original candidate input, one
manual `ubuntu-24.04` job, observed exclusive worker allocation, separate capture /
integrity / technical / production-authority outcomes and sanitized retained evidence.
EventStore retains ownership of the pinned producer, verifier, locks and complete
both-broker/24-vector matrix. This accepts the bounded EventStore 3.21 local/CI
handoff planning scope; it establishes no general Platform runner/tool acceptance.

The [candidate CI](../../../../../docs/implementation/story-4-17-broker-candidate-01-ci.md)
implements that scope with offline workflow controls. On 2026-11-11 the owner
approved publication of the current main history, including Story 2.8, and exactly
one hosted attempt. [PR #40](https://github.com/Hexalith/Hexalith.Platform/pull/40)
was observed merged externally at `94001fad925fdf7fa03a90b507b8f8e19074f9e3`;
no review or external bypass evidence is inferred from its empty reviews API.
After a later main advance changed the fixed EventStore gitlink, assessed binding
of a dedicated source branch preserved the already-published exact-input source.
The single [hosted attempt 43097161643](https://github.com/Hexalith/Hexalith.Platform/actions/runs/43097161643)
ended in `startup_failure` before job allocation, with GitHub's unexpected-error
annotation. The [hosted report and retained evidence](../../../../../docs/implementation/story-4-17-broker-candidate-01-hosted.md)
record actual run SHA/ref, zero jobs/artifacts, null capture/verifier exits and 0/24
observed vectors. The approved attempt is consumed; no retry occurred. Packet,
cleanup and delivery assessment remain incomplete. A further attempt requires a
separate decision after diagnosis; no automatic retry is authorized.
All five historical guarantees remain **REJECTED**. Broader Kafka causality and
broker diagnosis remain open; this experiment supplies no broker selection,
exception, staging or production qualification. The selection/profile-inventory,
staging demonstration and hosted Subscription acceptance criteria above are
unchanged. Platform 4.17 and EventStore 3.21 remain **in-progress**.

On 2026-11-13 a read-only [startup investigation](../../../../../docs/implementation/story-4-17-broker-candidate-01-startup-investigation.md)
classified that attempt as a provider failure (strongly indicated, unconfirmed). It found
no workflow defect and recorded that the dispatch branch was deleted while the run was
queued. One further attempt from an immutable tag at the same source is proposed,
not authorized. These acceptance criteria and statuses are unchanged.

The owner then authorized that attempt. [Attempt 2](../../../../../docs/implementation/story-4-17-broker-candidate-01-hosted-attempt-2.md) was
allocated and captured all 24 vectors. The pinned EventStore verifier rejected its packet
because of a demonstrated false positive, so no vector, cleanup or authority result is
credited. These acceptance criteria and statuses are unchanged.

The owner subsequently approved [candidate-02 attempt 1](../../../../../docs/implementation/story-4-17-broker-candidate-02-hosted-attempt-1.md).
Run 43386723091 produced the first independently verified Platform configuration packet:
20/24 vectors PASS, four FAIL, with cleanup credited. Kafka pressure now has zero acknowledged
loss but no attributable rejection; RabbitMQ rotation, pressure and missing bindings still fail.
Kafka rotation has one verified PASS, without adjudication of its historical failure. All five
historical guarantees remain REJECTED/open; selection stays null and production eligibility FAIL.

On 2026-11-13 the owner selected the recommended offline continuation: preserve the Kafka
pressure guarantee and investigate a valid rejecting fault, analyze Kafka rotation causality
without another run, and prepare the RabbitMQ supported-delivery dependency intake without
exceptions. The [next-candidate intake](../../../../../docs/implementation/story-4-17-next-candidate-intake.md)
records the findings, owning work and closure controls. It accepts no successor candidate,
dispatch, private runtime or contract change. Platform 4.17 and EventStore 3.21 remain
in-progress; the selection, staging and hosted Subscription criteria above are unchanged.

On 2026-11-26 Platform accepted preparation of the EventStore 3.21 Dapr 1.19.2
comparison profile. The owner subsequently narrowed the next hosted attempt to
Kafka. The [November 26 intake](../../../../../docs/implementation/story-4-17-next-candidate-intake.md#kafka-only-successor--2026-11-26)
records that scope decision. Candidate-02 remains technical FAIL at 20/24.

On 2026-12-01 the single authorized Kafka Phase A attempt was consumed. The
[retained attempt](../../../../../docs/implementation/story-4-17-next-candidate-intake.md#hosted-attempt-1-observed-result--2026-12-01-run-46678385439)
records 10/12 technical PASS with failures in `kafka/cancellation-backpressure`
and `kafka/secret-rotation`. The [successor plan](../../../../../docs/implementation/story-4-17-next-candidate-intake.md#kafka-phase-a-successor-plan--2026-12-01)
requires EventStore 3.21 to establish the supported A1 durability rejection
through Dapr and correct the B1-lean Kafka DENY audit matcher. Platform 4.17 binds
the versioned inputs and verifies offline admission before requesting a fresh
one-attempt decision. All 12 vectors must pass together before Phase B. Broker
selection remains `null`, production eligibility remains `FAIL`, and both stories
remain in progress. RabbitMQ remains deferred under DW-28.

## Prior builds

### [spec-4-17-select-and-qualify-the-durable-production-broker-6.md](../../../archive-v6/spec-4-17-select-and-qualify-the-durable-production-broker-6.md)

- Original build status: done.
- Recorded baseline: bad341e575ffc936ab8d36705e9bbd142f74604d.

<frozen-after-approval reason="human-owned intent — continuation of Story 4.17 under its existing offline boundaries">

## Intent

Reconcile Platform's completed packet preservation, actual RabbitMQ issue submissions and Kafka
source stop decisions into EventStore 3.21's current dependency tracking. Its latest handoff still
reports custody and filing as pending, risking duplicate work and an incorrect next-candidate intake.
Use existing immutable Platform receipts and decisions; preserve the dated preparation history and
the exact previously published work packages. Record the local reconciliation in Platform's intake.

This is factual documentation maintenance within the accepted offline continuation. Keep both
parents in-progress, all 24 vectors and predicates unchanged, five guarantees REJECTED/open,
technical FAIL (20/24), selection null and production eligibility FAIL. No broker execution,
reproduction recipe, new upstream message, storage operation, source/profile/lock change,
runtime adoption, Git revision/index/gitlink change or publication is part of this slice.

</frozen-after-approval>

## Implementation Notes

- Intent gaps: none; missing remedies remain documented dependencies. Irreversibles: none;
  read-only remote checks and local prose. Footprint: this spec, Platform's existing intake,
  EventStore's existing parent spec, remediation evidence contract and existing deferred entry.
  No new callable interface or runtime tests are needed. Use the one-shot route.
- Loaded valid Epic 4 context and completed Story 4.15 continuity: preserve evidence and explicit
  operational unknowns; offline preparation cannot supply live acceptance. Existing Subscription
  rendering already implements the declaration contract and needs no duplicate implementation.
- Platform starts clean on main at the baseline above. EventStore starts clean on main at
  `51dd68b86a690ffe9e11c565dccec49b2d401a94`; remote main is
  `325c3ddcf122d7b6dfc9f2a5190fa88ac4fa1394`. Its intervening commits leave the parent/contract
  unchanged and alter only unrelated deferred-ledger content. Do not update the checkout/gitlink
  or the separate sibling checkout. Snapshot all 38,496 tracked files plus both heads/indexes.
- Source map: immutable Platform baseline above contains `docs/implementation/story-4-17-custody/`
  receipt and post-review checks, `story-4-17-upstream/` plan/receipts, rotation-feasibility and
  controlled-association decisions. EventStore parent current pointer and appended reconciliation
  lead to `docs/implementation/story-3-21-broker-remediation-evidence-contract.md`; append the
  latest disposition to the existing reopened 3.21 item in `../../../deferred-work.md`.
- Preserve the RabbitMQ published work package byte for byte at SHA-256
  `8f34e21a085fb7d63d8c63b7a8a3fe88a6897b6127224523d2d728229e563bbd`. It is a historical
  submission input; update current tracking through the parent/contract rather than rewriting it.
  The Kafka work package is also retained unchanged; the newer Platform stop decisions govern re-entry.
- Fresh connected GitHub reads show #4764/#4765 open with zero comments and unchanged submission
  timestamps. Official latest-release pages still resolve to Dapr v1.19.1/components v1.19.0.
  These are bounded current observations, not acceptance or delivery. Do not reopen Kafka source
  investigation without its concrete dependency.
- Verify the parent's retained stdlib-only offline Bash audit, original receipts/hashes/counts,
  immutable-link targets, new local links, append-only history, frozen parent blocks, both sprint
  files, allowlisted changes, whitespace and snapshot preservation. Use one independent blind
  document reviewer. No behavioral tests are justified for prose reconciliation.
- Parent status is already in-progress, so initial sprint synchronization is a no-op. The existing
  offline boundaries preserve parent statuses and Git state through finalization; only this slice
  may finish. They override the helper's generic final sprint-review transition and local commit.
- Implemented the current pointer and dated EventStore parent/contract reconciliation, appended
  `completed_handoff` to the existing deferred item and recorded the local-only update in Platform.
  The contract uses seven immutable Platform file links and the actual two public issue identities.
  Both original work packages, custody/publication receipts and dated preparation bytes are retained.
- Initial verification: the exact retained parent Bash audit exits 0 (94 locked inputs, original
  24-vector 20/4/five-historical outcomes, execution/configuration identities, authority and statuses).
  `python3 -B /tmp/bmad417-handoff-27yd_1b9/verify_handoff.py` also exits 0: 38,492 protected tracked
  files unchanged, exactly four existing documents changed plus this spec, unchanged heads/indexes/
  gitlinks, preserved history/frozen requirements, seven immutable and six new local links, exact
  custody/publication commitments. Both owning repositories pass `git diff --check`.
- The temporary audit initially expected eight new immutable links; enumeration showed seven and
  its counting assertion was corrected. No document, source or evidence change was needed for that
  test expectation. The independent blind reviewer is evaluating the actual documentation diff.
- Independent blind review completed with five findings, all checked and patched below; no work
  was deferred. Added the existing manual Administrator checkpoint and its eighth immutable
  evidence link, kept Kafka admission independent of RabbitMQ delivery, and added a current intake
  pointer. The historical intake text remains byte-identical after removing that explicit pointer;
  it is no longer a contiguous prefix. This is the same documented reconciliation goal and footprint.
  Removed fresh issue/release-state assertions from the deliverable instead of creating a new
  observation artifact; only the retained actual submissions are asserted there.
- Final post-correction verification passes: the retained audit again verifies all 94 locked
  inputs, original 24-vector 20/4/five-historical results, frozen requirements and execution/
  authority/status identities. The snapshot audit again verifies 38,492 unchanged tracked files,
  exactly four existing document changes plus this spec, unchanged heads/indexes/gitlinks and
  sprint files, original work-package/body/custody commitments, preserved history, eight immutable
  file links and six new local links. Both repositories pass changed-line whitespace checks.
  All five review findings are corrected; none deferred. Only this reconciliation slice is done.
  Both parent stories remain in-progress; no broker run, remote mutation, staging, commit or push.
- Subsequent publication authorization: the user's “push akk changes” means push all changes and
  explicitly authorizes the Git mutations excluded from the completed local build slice above.
  Inspected/fetched all 17 root-declared submodules without recursive updates; only EventStore
  had content changes, and every other recorded HEAD was already reachable on its fetched remote.
- Publication preflight: both exact message files passed each owning repository's commitlint
  21.2.4 with zero problems/warnings. The initial Platform preflight was blocked by a full disk
  before its message file existed; the owned temporary verification baseline was preserved on
  the memory filesystem, freeing space, then both real nonempty messages were validated again.
  No user data or unrelated checkout was removed or changed.
- EventStore's documentation-only commit rebased cleanly onto remote main
  `889d42845e048567663ba6b373bff881cdd3021b`; reviewed parent/contract bytes and the new ledger
  disposition were checked after rebase. The retained 94-input/24-vector audit passed again.
  Published EventStore `cf803659c8bdb965d26b479fc6547a6be08801c7` and verified that exact remote
  main revision before staging its Platform gitlink. GitHub reported “Bypassed rule violations
  for refs/heads/main”: pull-request requirement and seven expected required status checks.
  Preparation-time local-only/Git-preservation statements above remain the original build record.

## Review Triage Log

| Finding | Verdict / route | Checked evidence and correction |
| --- | --- | --- |
| B1 historical acceptance criteria | medium / patch | The new banner grouped accepted criteria with historical preparation statuses. The November 13 approval keeps those criteria binding; the banner now says so explicitly. |
| B2 fresh upstream observations lack retained provenance | low / patch | Existing immutable submission receipts establish creation/content, not this session's later open/comment/latest-release observations. Removed those additional claims from the deliverable. Prior source/release observations remain explicitly dated history. |
| B3 continuing custody checkpoint omitted | medium / patch | The published custody post-review record requires manual read-only review by December 13, 2026 Europe/Paris before the first minimum ends. Added the immutable checkpoint link/date, ongoing hold and validation limits to the contract, carried the date into the parent, and appended the obligation to the existing ledger disposition. No automation or cloud operation is created. |
| B4 combined admission gate | medium / patch | The new paragraph placed EventStore admission after upstream delivery without scoping that to RabbitMQ. The existing contract permits independent workstreams. Added a separate Kafka concrete-input/admission path and limited the upstream-release gate to RabbitMQ. |
| B5 opening intake status lacks current pointer | low / patch | The opening prepared status predated the completed custody/submission sections. Added a nearby pointer to the local EventStore reconciliation and explicitly retained binding criteria and outstanding successor dependencies. Original dated text is preserved. |

### [spec-4-17-select-and-qualify-the-durable-production-broker-5.md](../../../archive-v6/spec-4-17-select-and-qualify-the-durable-production-broker-5.md)

- Original build status: done.
- Recorded baseline: 3ebb3ac3ff9da06afa4ceb43ec85a5388d6326bc.

<frozen-after-approval reason="human-owned intent — exact public submission approved by the user">

## Intent

Story 4.17 has no qualified broker. Kafka pressure and controlled rotation association have
reached their recorded source stop rules. RabbitMQ still needs supported error propagation and
mandatory/return delivery; complete local maintainer work packages already exist.

Submit the two prepared RabbitMQ dependency issues to
`dapr/components-contrib`, then retain their actual public identities and handoff status.
The user answered **“yes”** to the exact two public submissions on 2026-11-14. This approves
the prepared bodies, titles and destinations bound by `docs/implementation/story-4-17-upstream/plan.json`,
and continuation through verification and review. These two issue writes are authorized despite
the generic implementation step's remote-operation prohibition; no other remote mutation is admitted.

## Boundaries & Constraints

**Always:** Preserve both brokers/all 24 vectors, existing predicates/timeouts, historical evidence
and custody. Keep Platform 4.17/EventStore 3.21 in-progress, five guarantees REJECTED/open,
technical FAIL (20/24), selection null and production FAIL. EventStore owns assertions/admission;
Builds owns tool alignment. Distinguish source findings, historical observations and unexecuted
recipes. Retain each partial external result before attempting the next action.

**Never:** Run recipes/brokers/diagnostics, alter source/profile/predicate/locks/gitlinks, commit,
push, attach packets or credentials, or infer delivery/qualification from an issue. Do not reopen
Kafka investigation without its concrete dependency. Approved publication permits exactly two
new issues, without comments, labels, assignments, closing or reopening existing issues. An exact
duplicate found before submission stops that issue for a new destination/content decision.

</frozen-after-approval>

## Code Map

- `docs/implementation/story-4-17-kafka-controlled-association.md`: binding stop rule; no supported
  nonclosing witness was established. Preserve the distinct principal/applied-ACL/cold-generation gaps.
- `references/Hexalith.EventStore/docs/implementation/story-3-21-rabbitmq-upstream-work-packages.md`:
  reuse Packages A/B, acceptance and exact recipe links at EventStore
  `51dd68b86a690ffe9e11c565dccec49b2d401a94`; no EventStore edit.
- `docs/implementation/story-4-17-upstream/{rabbitmq-publish-errors.md,rabbitmq-mandatory-returns.md}`:
  prepared exact outgoing bodies following upstream issue templates. `plan.json` binds titles,
  destination and hashes; `preflight.json` retains bounded duplicate/release checks. All operations
  require the recorded user approval and a fresh preflight before submission.
- `docs/implementation/story-4-17-next-candidate-intake.md`: append any actual handoff outcome;
  preserve historical prefix, status and later runtime/admission/execution dependencies.
- `references/Hexalith.EventStore/tools/{qualify-dapr-brokers.py,dapr_broker_qualification.py}`:
  unchanged future producer/verifier; existing Subscription renderer needs no duplicate implementation.

## Tasks & Acceptance

**Execution:**
- [x] `docs/implementation/story-4-17-upstream/plan.json` — after explicit authorization, re-read
  bodies, verify hashes/source facts and repeat bounded duplicate checks. Drift, duplicate or
  uncertain previous submission blocks that operation; record the actual reason. Do not silently retarget.
- [x] `docs/implementation/story-4-17-upstream/receipts.json` — submit only admitted operations
  through the connected GitHub tool, or the existing authenticated `gh` CLI if that integration
  lacks repository access. Preserve all refusal/reconciliation receipts; the fallback changes
  no approved title, body, destination or operation count. Record each actual URL/number, timestamp, repository and
  content commitment immediately. On ambiguous failure, inspect remote state before any retry;
  never duplicate an issue merely because a request timed out. Record partial completion truthfully.
- [x] `docs/implementation/story-4-17-next-candidate-intake.md` — append actual submission/hold
  outcome and receipt links. Preserve supported-release, EventStore/Builds, exact execution and
  staging/AD-26 dependencies; no broker selection or technical acceptance.
- [x] This spec — record decisions, verification and independent workflow review. Finish only
  the accepted slice after its authorized actions succeed; preserve both parent statuses.

**Acceptance Criteria:**
- Given explicit publication approval and unchanged admitted bodies, when submitted, then exactly
  the admitted issues have retrievable matching titles/bodies and retained receipts.
- Given duplicate, drift or ambiguous failure, when encountered, then the affected operation
  stops without guessing a destination or duplicating a possible prior submission; partial results survive.
- Given the handoff result, when inspected, then unchanged qualification and authority outcomes
  remain explicit, and no source stop rule or run boundary has been bypassed.

## Implementation Notes

- Planning facts: one unresolved public-submission decision; two externally visible issue writes
  if accepted; two prepared bodies, plan/preflight, this spec, future receipts and intake append.
  No callable interface.
- Independent read-only investigation found no implementation-ready step within current offline
  authorization. Reuse prepared upstream requests rather than produce another stopped source assessment.
- Latest release APIs still report Dapr v1.19.1/components v1.19.0. Components main/release-1.19
  remain the inspected revisions; #4697 remains closed/completed. Bounded issue queries found no
  exact publisher cancellation/ACCESS_REFUSED duplicate; this does not prove global absence.
- Only local planning material is prepared now. No message, recipe, runtime change or Git mutation occurred.
- Independent planning check restored the paused-broker synthetic-599 outcome and the supported-component
  prerequisite in the outgoing recipes. JSON, content hashes and preservation checks pass.
- User approval: “yes” on 2026-11-14, acknowledged at 03:15:55 UTC; re-read the unchanged spec,
  plan and exact bodies from disk before recording the decision. This supplies the bounded
  publication/spec approval; no repeated checkpoint is needed. Parent sprint rows already have
  in-progress status, so synchronization makes no change.
- The connector returned a definitive 403 “Resource not accessible by integration”; both
  post-refusal exact-title queries were empty. Existing local `gh` authentication is active
  as `jpiquot`, without environment overrides or credential changes. The approved public writes
  may use that existing authentication; only the non-frozen transport instruction is amended.
- Publication completed through that fallback: [#4764](https://github.com/dapr/components-contrib/issues/4764)
  at 03:22:27 UTC and [#4765](https://github.com/dapr/components-contrib/issues/4765) at 03:22:57 UTC,
  November 14. Each result was retained before the next action. Connected GitHub readback matched
  each exact approved title/body/hash. No additional remote mutation or recipe execution occurred.
- A separate parent-agent API readback also matched both issue identities, titles, UTF-8 body
  hashes and `jpiquot` authorship, with no labels, assignees or milestone. Independent workflow
  review remains the parent workflow's next step.
- All three independent workflow review layers completed. The edge-case and verification-gap
  layers returned no findings; each of the nine blind findings and one parent finding is triaged
  below. Local provenance/handoff corrections were applied and verified; no new work was deferred.
  Approved issue text, both successful submissions and all original submission receipts are preserved.
- Final checks pass: three JSON files, exact approved/published body commitments, runtime-tag/source
  binding, stable issue identity/metadata readbacks and the immutable public candidate-02 summary.
  All 3,155 protected files, the 37,292-byte historical intake prefix, both Git heads/indexes,
  both in-progress parent statuses and the clean EventStore tree are unchanged. New local links,
  final newlines, tracked/untracked whitespace and the frozen-intent SHA-256 also pass.
- Only this publication slice is complete. Its explicit frozen scope keeps parent stories
  in-progress and prohibits commit/push; those instructions override generic final sprint-review
  synchronization and local-commit steps. No Git mutation, runtime test, reproduction or diagnostic ran.

## Spec Change Log

- 2026-11-14: Recorded approval, fresh preflight, definitive connector refusal/reconciliation,
  permitted existing-authentication transport fallback and the two actual verified submissions.
  Frozen intent, prepared titles/body commitments, destination and mutation count are unchanged.

## Review Triage Log

| Finding | Verdict / route | Checked evidence and disposition |
| --- | --- | --- |
| B1 present-tense planning notes | low / reject | The append-only notes retain the planning state and later dated approval/publication events. The requested fix edits this build spec, which the review workflow excludes; final state is unambiguous in frontmatter, tasks, plan and receipts. |
| B2 missing paused-broker request recipe | low / reject, intent | The publication contains a requirement for the separate synthetic-599 control, but adds no executable fixture. Its exact approved bodies link the pre-existing maintainer request recipes, whose limitations are explicit. Expanding them with new setup/pause instructions is outside the approved exact-submission intent. |
| B3 recipes need prerequisite fixture infrastructure | low / patch | The linked public recipe explicitly assumes a fresh owned TLS fixture, controlled restarts, generations and readback. Clarify those prerequisites in the local handoff so it cannot be consumed as a self-contained or execution-admitted fixture. Preserve the approved and published bodies. |
| B4 indirect historical measurement provenance | low / patch | The bodies distinguish historical measurements from source findings and link the public EventStore work package, which links the evidence contract. Add the governing candidate/run and immutable public summary directly to the local handoff for easier traceability. No unsupported causal claim is present. |
| B5 negative mandatory/confirm metadata cases | false / reject | No mandatory-mode implementation is introduced here. The approved request already requires confirms or rejection of incompatible configuration and existing metadata tests; a speculative future implementation accepting invalid metadata is not a demonstrated outcome of this publication. |
| B6 additional direct/topic routing tests | low / reject, intent | The approved request requires attempt/channel correlation generally and preserves the existing fanout qualification vector. Additional topology test cases expand the exact maintainer request accepted by the user; this publication adds no routing implementation whose proposed defect can be reproduced. |
| B7 missing runtime tag-to-commit receipt | low / patch | The packet retains the components tag mapping and a commit-addressed Dapr go.mod, but lacks the corresponding runtime tag resolution. Add a separately timestamped read-only supplement binding v1.19.1 to its actual commit; do not backdate the original preflight. |
| B8 parent identity/scope readback not durable | low / patch | Parent API readback verified jpiquot and empty labels/assignees/milestone, but those fields were only retained temporarily. Add a separately timed selected-field readback to receipts, including stable issue node identity and exact content commitments. |
| B9 follow-up role and re-entry trigger absent | low / patch | Existing accepted work assigns supported delivery/runtime admission to EventStore 3.21, then Builds alignment. Name that existing owning work and a concrete supported-release re-entry trigger locally, without inventing a named maintainer, recurring automation or upstream acceptance. |
| P1 unnecessary copied predecessor body | low / patch | Preflight embeds the complete existing third-party issue body even though identity, observed state, source references and its content hash suffice for this handoff. Replace that copy with its UTF-8 SHA-256; preserve the original observation metadata and document the compacting change separately. |

The edge-case and verification-gap layers reported no findings. The blind layer returned nine;
each is classified separately above. B3/B4/B9 share a local handoff-clarity correction; B7 and B8
are separate provenance corrections. No new runtime, reproduction, remote edit or deferred work
is authorized by this triage.

## Verification

- Parse plan JSON, match body/source SHA-256, inspect public immutable references and compare
  exact outgoing text with the approved files. Verify actual remote issue text after any submission.
- Check refusal and partial-result branches by inspection; no behavioral test harness is justified
  for documentation and manual issue submission. Do not execute reproduction recipes.
- `git diff --check`; verify only scoped paths changed and historical intake bytes, both parent
  statuses, qualification inputs and EventStore tree remain unchanged.
- Execution checks: both outgoing body SHA-256 values and the local/published EventStore work
  package SHA-256 match the plan. Public main/release-1.19 revisions and latest runtime/component
  releases remain the inspected identities. Five fresh bounded issue queries and one 20-result
  PR page found no new exact duplicate; exact-title searches were repeated before both writes.
- Remote verification: each actual issue's URL, number, full title, full body and body SHA-256
  match its approved operation. The receipts retain the first 403, empty post-refusal searches,
  sequential authenticated-CLI request/results and separate connected-tool readbacks. Inspection
  confirms a pending/ambiguous attempt is recorded before any retry decision; no timed-out write
  was retried and no partial result was discarded.
- Local preservation checks pass: all three JSON files parse; both approved body commitments
  and the local/published source commitment match; the first verified readback precedes the second
  write; historical intake bytes remain an exact prefix; both sprint files, Platform HEAD and
  clean EventStore HEAD/tree are unchanged. Tracked and untracked whitespace checks pass.

### [spec-4-17-select-and-qualify-the-durable-production-broker-4.md](../../../archive-v6/spec-4-17-select-and-qualify-the-durable-production-broker-4.md)

- Original build status: done.
- Recorded baseline: 57f059f916eb2c5c76bc8efe7a11ad2bb9842fac.

<frozen-after-approval reason="human-owned intent — continuation of the existing bounded offline broker investigation">

## Intent

Assess the next source-only task identified by the completed rotation feasibility decision: whether controlled association can identify the stale HTTP operation's Kafka Produce request set while preserving the same live old publisher and the existing qualification predicate. Account for earlier component invocations surviving HTTP or resiliency timeouts, Sarama batching/retries and outstanding broker work. A missing supported invariant is an explicit valid outcome, not authority to infer isolation.

Record the source-backed invariant, the evidence that can and cannot establish it, and the stop decision in `docs/implementation/story-4-17-kafka-controlled-association.md`; append the result to the existing candidate intake. Preserve original evidence and the separate forwarding/principal, applied-ACL/audit and cold-old-generation dependencies. This authorizes bounded offline assessment only. No implementation, diagnostic execution, upstream message, runtime/profile/predicate change, broker selection, commit or push.

</frozen-after-approval>

## Implementation Notes

- Intent gaps: none for this assessment; unresolved instrumentation is its output. Irreversibles: none; primary-source reads and local documentation. Footprint: this slice spec, one new decision document, append-only `docs/implementation/story-4-17-next-candidate-intake.md`. Both owning repositories start clean on main. No EventStore edits or Git mutations are needed.
- Loaded valid Epic 4 context and previous completed Story 4.15 preparation continuity: unknown operational inputs remain explicit blockers, offline evidence supplies no live acceptance, and existing status/evidence/gitlinks are preserved. The current continuation is governed by the completed `../../../archive-v6/spec-4-17-select-and-qualify-the-durable-production-broker-3.md` and its feasibility report.
- Reuse EventStore `tools/qualify-dapr-brokers.py`: `request`, `components`, `run_broker`, `recover`, rotation in `scenario`; `tools/dapr_broker_qualification.py`: exact scenario order and predicates; `deploy/dapr/qualification/kafka.yaml`: scope/client metadata. Preserve all inputs. Candidate-02 configuration keeps Kafka's 3s outbound timeout, two retries and 200ms retry interval; pressure follows rotation and is not its prior workload.
- Read-only delegated investigation checked the pinned component/Sarama send/retry/completion paths. Dapr `cfb5ee090dda7cfc26145c7703605d831350aa2a` selects components `1d331c389f11baaa1d664022b6b6c2f59811ce11` and Sarama `8f58ebdcefa5381716d29605b4415fe9f1d59cc1`; source declarations are not new executable attestation. Parent additionally inspected Dapr's publish wrapper and timeout/retry runner.
- Verification: inspect immutable primary-source links and source claims; check new local links, whitespace/newlines and historical intake prefix; compare 264 snapshotted protected files except the authorized intake append, unchanged Git heads/indexes and EventStore tree. Documentation checks supply no broker qualification. Use one independent blind document reviewer under the one-shot workflow.
- Preserve Platform 4.17/EventStore 3.21 in-progress, five historical guarantees REJECTED/open, technical FAIL (20/24), selection null and production FAIL. Packet custody stays complete. Only this bounded assessment can finish; repository guidance reserves commit/staging/push for explicit requirements and the existing offline scope preserves parent statuses.
- Implemented the source-only decision and appended the intake outcome. The required invariant accounts for all earlier invocations, retries and outstanding broker work before attributing the stale request set. No supported nonclosing witness was established, so the proposed construction meets its stop rule. Message-local completion is useful but cannot certify whole-publisher quiescence; this source inference establishes no historical cause.
- Direct read-only `git ls-remote` confirmed all three upstream tag revisions. Primary-source reads checked Dapr's effective module declarations and retry wrapper, the selected ordinary nontransactional publication branch, Sarama message/retry completion and the component's actual client ownership/teardown wrapper. No new binary attestation is claimed.
- Initial verification passed 19 local link targets, whitespace/newlines, exact preservation of the historical intake prefix, 263 unchanged protected files, original 24/20/4 verified assessment and both parent in-progress statuses. Both canonical Git heads and empty indexes were unchanged; EventStore remained clean. No runtime tests apply to this documentation-only slice.
- Independent blind review returned four findings. Checked each against the actual source and workflow state: clarified effective producer defaults and absent transaction flags/token; corrected the Sarama no-op closer versus component real-client closer; added the missing five-second publish citation; reserved slice completion for final checks. All findings are resolved locally; nothing newly deferred.
- Final verification after corrections passed all 19 local targets, whitespace/newlines, append-only intake, all 263 protected-file comparisons, unchanged frozen-intent hash, both canonical heads/empty indexes, clean EventStore tree and original verified 24/20/4 assessment. Exactly the three planned files changed. Only this assessment slice is done. The existing bounded offline scope preserves parent statuses and precludes commit/push, overriding generic one-shot parent-review/commit instructions; no Git mutation or diagnostic occurred.

## Review Triage Log

| Finding | Verdict / route | Evidence and disposition |
| --- | --- | --- |
| B1 effective publication branch unspecified | medium / patch | Qualification Kafka metadata and its bounded renderer enable neither producer nor consumer transactions; HTTP metadata supplies no `__txnToken`. Pinned metadata defaults select WaitForAll, five producer retries and false transaction flags. Added the configuration basis and distinguished Sarama retries from Dapr retries. |
| B2 client shutdown ownership omitted | medium / patch | `NewAsyncProducerFromClient` installs `nopCloserClient`; the component's `clientOwningSyncProducer.Close` closes the real client after SyncProducer. Corrected the teardown description and linked both paths without claiming a nonclosing drain or certain broker outcome. |
| B3 five-second timeout citation absent | low / patch | Original source link showed `request`, whose own default is 3s. Added the separate immutable `publish` lines 590–595 declaring/forwarding 5s and retained the stale-call reference. |
| B4 slice still in-progress during review | low / finalize | This was the expected review-time state. Finalize only this slice after actual final checks, recording verification here; preserve both parent statuses and original assessments. |

### [spec-4-17-select-and-qualify-the-durable-production-broker-3.md](../../../archive-v6/spec-4-17-select-and-qualify-the-durable-production-broker-3.md)

- Original build status: done.
- Recorded baseline: 8bd5e7330003c04895b0b86b0f5bb04fb4cf8957.

<frozen-after-approval reason="human-owned intent — existing owner-approved offline investigation scope">

## Intent

Complete the next bounded offline step of Story 4.17: determine whether supported stock Kafka and existing worker observations can join the actual stale publisher/process and credential generation to its authenticated Produce request and applied authorization state. The existing logging proposal leaves three joins unresolved; implementation must not silently infer them from timing, app IDs or payload length.

Write a source-backed feasibility decision in `docs/implementation/story-4-17-kafka-rotation-observation-feasibility.md` and append its outcome to `docs/implementation/story-4-17-next-candidate-intake.md`. Identify supported observation methods, exact producer/verifier/admission changes and meaningful refusal controls if feasible; otherwise record the precise remaining blocker and useful next decision. Preserve historical evidence and the outstanding cold-generation control. This continues the recorded owner-approved offline work; it authorizes no instrumentation execution or qualification attempt.

</frozen-after-approval>

## Implementation Notes

- Intent gaps: none for this bounded feasibility assessment. An unsupported or unresolved join is a valid explicit result, never an assumed correlation.
- Irreversibles: none. Read-only primary-source inspection and local documentation only; no upstream messages, remote writes, broker/cluster runs, runtime-pin changes, candidate dispatch, commit or push.
- Footprint: this spec, one new Platform decision document and an append-only intake update. EventStore owns any later producer/verifier implementation; existing tools, locks, configuration, custody receipts, status files and gitlinks remain unchanged.
- Reuse EventStore `docs/implementation/story-3-21-kafka-bounded-investigation.md` and `story-3-21-broker-remediation-evidence-contract.md`; inspect `tools/qualify-dapr-brokers.py` (`Run.kafka`, `sidecar`, `diagnostics`, rotation in `scenario`, `finish`) and `tools/dapr_broker_qualification.py` admission. Kafka source is pinned to `26b251a451ce941d3d7a55e6487bcb7f16b5ad48`; current runtime/components releases rechecked read-only as 1.19.1/1.19.0.
- Verify immutable source links and claims, local links/whitespace and unchanged protected inputs. No new test harness is needed for documentation. Independently review the feasibility reasoning before closure.
- Parent Platform 4.17 and EventStore 3.21 remain in-progress, five historical guarantees REJECTED/open, technical FAIL (20/24), selection null, production FAIL. Only this offline assessment slice can finish; existing offline boundaries override generic parent-status/commit instructions.
- Completed the new feasibility decision and appended the intake outcome. Additional source findings: the existing forwarder emits no paired-socket receipt; the stock Log4j pattern omits thread identity; a handler TRACE entry offers a prospective audit join; the reused publisher and context-ignoring component prevent assuming quiescence after HTTP timeout. No complete HTTP/Produce discriminator or connection/applied-state join is claimed.
- Local checks passed: 18 local link targets, final newlines/whitespace, exact preservation of the historical intake prefix, only the intended tracked intake append, unchanged EventStore tree and unchanged protected inputs. Primary immutable source paths and published EventStore source were checked read-only. Documentation-only scope requires no broker or behavioral test execution.
- A filesystem-capacity failure partially wrote the new report on its first creation. The task-owned report was replaced completely through a flushed atomic write; the intake was also updated atomically. Subsequent checks covered the complete final bytes; no historical file was truncated.
- Independent blind review returned four findings; all were checked against source and patched. The report now distinguishes snapshot construction from serving-cache publication, names the additional handler logger and Root retention path, separates YAML references from resolved credential evidence, and proposes one bounded controlled-association investigation with an explicit stop criterion. Nothing newly deferred.
- Final verification passed all 18 local link targets, whitespace/newlines, the append-only historical intake check and unchanged protected-input/parent-status checks; `git diff --check` passed. Frozen intent remained SHA-256 `0907b4e68c32b737cd4ba747f6824fce5f0994c25851bed7a57e60a04365e551`. Only this assessment is done. Recorded owner-approved offline constraints preserve both parent statuses and forbid commit/push, so generic finish synchronization/commit actions do not apply.

## Review Triage Log

| Finding | Verdict / route | Evidence and disposition |
| --- | --- | --- |
| B1 snapshot trace can precede serving-cache publication | medium / patch | Confirmed `StandardAuthorizer.loadSnapshot` calls `newData.addAcl` before publishing the cache. Added explicit snapshot-trace refusal; an addition line alone is not an applied-state witness. |
| B2 handler logger and output path absent from change map | medium / patch | Confirmed `kafka.server.KafkaApis` is an additional TRACE logger, with its RequestAppender stanza commented out and Root routing to server.log/stdout. Added required logger/output and exact-image verification limit. |
| B3 loaded YAML does not establish resolved credential generation | medium / patch | Confirmed components retain unchanged OpenBao references while rotation changes the secret. Added explicit resolved-generation/authenticated-credential blocker and YAML-only attribution refusal. |
| B4 useful bounded next decision missing | low / patch | Original outcome only restated three dependencies. Added one source-only controlled-association task with an in-flight accounting invariant and stop if unsupported or incompatible with the live-session predicate. |

### [spec-4-17-select-and-qualify-the-durable-production-broker-2.md](../../../archive-v6/spec-4-17-select-and-qualify-the-durable-production-broker-2.md)

- Original build status: done.
- Recorded baseline: a7f901ae79ed5fd7ad2f04f0779b21108a4cdee9.

<frozen-after-approval reason="human-owned intent — continue Story 4.17 on main within its existing qualification constraints">

## Intent

**Problem:** Platform's completed remediation intake records candidate-02's independently verified 20/24 result, while EventStore's current parent assessment still names candidate-01's pre-allocation startup failure and locked-input drift as the latest blockers. The owner handoff must reflect the evidence before further broker work can be specified.

**Approach:** Reconcile EventStore's current assessment, deferred remediation entry and parent tracking with the existing immutable Platform assessment and next-candidate intake. Preserve historical evaluations and record the three engineering dependencies: a feasible Kafka pressure fault, Kafka rotation causality/evidence, and supported RabbitMQ publish-path fixes. This is an offline documentation correction within the continuing broker qualification work.

Keep both parent stories in-progress, all 24 vectors and five historical guarantees REJECTED/open. Distinguish the four current failures from the unadjudicated historical Kafka rotation failure. Record integrity, technical qualification, cleanup and production authority separately. Recording verified evidence facts grants no acceptance of a diagnostic plan, selected broker, inventory row, new execution or exception. Preserve owner frozen intent, acceptance criteria, completed slices, historical packets and failed assessments.

Work on main as instructed. Do not run services, Docker, Aspire, workflows or cluster operations; change a runtime, harness, profile, gitlink or guarantee; or publish remote changes. The exact candidate identities govern the historical run; the current checkout is only the documentation review baseline. Complete only this bounded reconciliation, with full broker selection and staging prerequisites still outstanding.

</frozen-after-approval>

## Implementation Notes

- Route facts: no unresolved intent choice is needed to correct evidence records; no external effects; three existing EventStore documentation/tracking files plus this Platform spec. No callable interface or behavior changes. User requests continuation on main; no remote publication is authorized.
- Owner baseline: EventStore `fd07d0ab33858818d836e43bf8c112c5d4827534`. Its producer, verifier, configuration helper and platform-config lock remain byte-identical to candidate-02 EventStore `495dd24943031ec75e2822c6168ada3c8b9fdb82`; independent offline profile admission validates 94 inputs. Source identity does not imply owner acceptance.
- Reuse Platform `docs/implementation/story-4-17-broker-candidate-02-hosted-attempt-1.md`, its `attempt-assessment.json` / `vector-assessment.json` under implementation-artifacts `../../../../implementation-artifacts/evidence/4-17/candidate-02-hosted-attempt-1/`, and `docs/implementation/story-4-17-next-candidate-intake.md`. Candidate run 43386723091 binds Platform `4d66ff5584e4f62239551bb02311649334171a84`, EventStore `495dd24943031ec75e2822c6168ada3c8b9fdb82` and configuration SHA-256 `b8601e3a6d4e8460d039573ca2f7e1728e52aa67e61fc0710d74cab5d072580b`.
- Edit EventStore `_bmad-output/implementation-artifacts/spec-3-21-production-dapr-runtime-pin-and-durable-broker-qualification.md`: append a dated assessment and change-log entry; identify the November 12 assessment as historical; update the current follow-up and Verification lead. Link immutable Platform source/evidence URLs so ordinary checkouts need no nested Platform submodule. Preserve all frozen text, tasks and criteria.
- Append a dated update to the existing EventStore `_bmad-output/initiative-platform/deferred-work.md` runtime-refresh owner-closure entry. Keep historical 19/24 facts; record current verified 20/24, four FAILs, all five open historical guarantees and unresolved remediation owners. Do not imply supported fixes or an executable successor exist.
- Add one continuation comment by EventStore `_bmad-output/initiative-platform/archive-v6/sprint-status.yaml` Story 3.21; keep its status value unchanged. Platform tracking already has the accurate assessment and needs no duplicate report.
- Verification: parse both original assessments, match counts and identities, validate all 94 current locked inputs without subprocesses/network, compare protected file hashes and frozen intent, check local links/immutable external URL paths and changed-line whitespace. Recheck both parent status values. No behavioral tests are justified by documentation-only changes.
- Full Story 4.17 remains unable to qualify a broker: another configuration-only retry cannot produce the accepted Kafka pressure error, principal/authorizer causality remains unmeasured, supported RabbitMQ fixes and AD-26/profile decisions are absent, and staging prerequisites 4.14–4.16 are unaccepted. Keep these dependencies explicit at completion.
- Implemented the three owner-record corrections. Added immutable Platform evidence links at `a71fee52cf03417e439e0b1141ccc64ae5cf3ad9`, confirmed that commit through GitHub's read-only API, and verified linked file bytes against their exact Git objects. Marked November 12 startup/drift statements historical rather than deleting them; no acceptance, new packet or instrumentation is claimed.
- Offline audit passed with inherited `PYTHONOPTIMIZE=2`: all 94 profile inputs, nine protected hashes, four candidate-source comparisons, frozen intent/tasks/ACs, 24 vector identities/counts, original configuration/run/verifier/cleanup/authority, both parent status values and main branches, and four immutable evidence file links. Exact command and limits are recorded in the owner parent spec. Both repositories pass changed-line whitespace checks.
- The explicit bounded scope preserves parent 4.17 in-progress, overriding the generic one-shot final parent transition to review. Only this reconciliation spec can finish. Local completion commits must exclude the parent EventStore gitlink: remote publication is unauthorized, and the workspace policy forbids recording an unpublished submodule commit. The owner documentation commit can remain local for later publication/adoption.
- Scope clarification: preserve the full 24-vector denominator; exactly the five historical guarantees remain REJECTED/open. The frozen paragraph's abbreviated wording must be read with its explicit verified 20/24 result, never as rejection of every vector. No frozen text was rewritten.
- Review corrections add reproducible offline audit logic directly to the owner assessment, the missing Platform 4.9 profile-inventory prerequisite, and current proposed downstream rows (Kafka 11/12; RabbitMQ 9/12). A pre-existing full-packet custody decision is deferred to Platform before the recorded December 13 expiry; one entry was appended to the Platform deferred ledger, adding that file to the original footprint. This correction supplies no storage destination, transfer or operational authorization.
- Final verification extracted and ran the exact documented audit block with `bash -eu`, including Python optimization: exit 0 and all recorded comparisons pass. Parsed sprint data is unchanged in both repositories, current proposal counts match the original assessment, and changed-line whitespace passes. Review resolved four findings by documentation corrections/clarification and deferred one pre-existing custody decision. No additional review layer or behavioral test was required.
- Commit preflight: pinned commitlint 21.2.4 accepted the exact messages in `/tmp/platform417-owner-reconciliation-elxsnl8b/{eventstore-commit.txt,platform-commit.txt}`, each exit 0 with zero problems/warnings. Only the reviewed owner documentation/tracking files and root reconciliation spec/deferred entry enter local commits; the parent gitlink and all other paths remain excluded.
- EventStore local completion commit: `5f4db84502c7c54b316dd9429dccd12ae881e759`, on main, three reviewed files; staged-file policy passed (3 checked) and the owner tree is clean. No push occurred. Platform's recorded gitlink remains `fd07d0ab33858818d836e43bf8c112c5d4827534`; publication and later gitlink adoption remain outstanding, so the owner commit is available only in this workspace until published.

## Review Triage Log

| Finding | Verdict / route | Evidence and resolution |
| --- | --- | --- |
| B1 ambiguous full-denominator wording | low / patch | The frozen approach explicitly states verified 20/24; clarify in Implementation Notes that the denominator is preserved and only the five historical guarantees remain REJECTED/open. Preserve frozen text. |
| B2 temporary audit cannot be reproduced | medium / patch | The initial command depends on a temporary script and before.json. Retain self-contained audit logic in the changed owner assessment, deriving baselines from exact Git objects and existing tracked assessments instead. |
| B3 full-packet custody before expiry has no decision | medium / defer | Original attempt-assessment artifact custody already expires 2026-12-13T07:40:43Z and contains bytesCommitted=false. Append one Platform-owned follow-up with deadline, exact artifact/digest and required custody/operator decision; no accepted storage or transfer can be invented by this correction. |
| B4 missing Platform 4.9 dependency | medium / patch | The governing intake explicitly requires the Story 4.9 profile inventory. Add it beside AD-26 and staging prerequisites in the current owner assessment. |
| B5 only historical downstream proposals retained | medium / patch | The November 12 table correctly describes its old subject but cannot serve current proposals. Add separate current, non-accepting Story 3.17 Kafka/RabbitMQ and Story 5.9 rows with verified per-broker counts and current admission limits. |

### [spec-4-17-verify-the-prepared-broker-toolchain.md](../../../archive-v6/spec-4-17-verify-the-prepared-broker-toolchain.md)

- Original build status: done.
- Recorded baseline: 332de5fd4fa84224dba5ffd830d38c8d38875747.

<frozen-after-approval reason="existing approval for Dapr 1.19.2 preparation and the user request to fix hosted admission">

## Intent

Resolve the verifiable toolchain dependencies from the blocked hosted broker admission. Bind EventStore's committed Builds pin to the published package, embedded catalog, resolved SDK packages, prepared profile and measured Dapr executables. Evaluate RabbitMQ delivery, Kafka evidence and capture admission against Story 4.17's existing acceptance criteria. Preserve Candidate-02's historical 20/24 outcome and keep Story 4.17 in progress until a successor earns qualification.

</frozen-after-approval>

## Implementation Notes

- Record the current evidence in the [Platform intake](../../../../../docs/implementation/story-4-17-next-candidate-intake.md#1192-hosted-admission-recheck--2026-11-26) and update the sprint tracker comment. The exact EventStore and Builds source revisions identify this preparation check.
- Both upstream RabbitMQ fixes are open. The prepared EventStore profile validates the exact inputs but refuses capture. The existing Kafka pressure rejection and rotation attribution requirements still apply. No hosted attempt was dispatched.
- Restored the committed EventStore tools and solution against NuGet.org in disposable storage. Matched the Builds archive and tooling assembly to the release publication record, read the exact embedded catalog with the pinned Builds `Tools/ToolingProbe.cs`, and matched all six resolved Dapr SDK package hashes. The official profile installer validated both Dapr archives and extracted binaries.
- In the EventStore archive, `python3 -B -m unittest discover -s tools/tests -p <suite>` passed `test_dapr_broker_execution_profile.py` (6), `test_dapr_broker_qualification.py` (25), `test_dapr_platform_broker_configuration.py` (32) and `test_dapr_runtime_qualification.py` (102). In Platform, `run-with-temp node --test tests/source-release/broker-candidate-workflow.test.mjs` passed 53 fixtures.
- Replayed Candidate-02 from the provider ZIP with its original verifier and configuration. All three exits and stdout commitments matched the retained run and stderr was empty. Validated the new local links, unchanged sprint status values and changed-file whitespace.

## Review Triage Log

| Finding | Verdict and resolution |
| --- | --- |
| Tracker could read the initial Builds blocker as current | Medium. Labeled the initial intake and linked the recheck next to it. |
| Final dispatch pin and SDK obligations needed explicit scope | Medium. Added EventStore gitlink, Platform catalog reconciliation and exact SDK content verification. |
| Profile refusal needed a reproducible check | Medium. Added the tested validation and refusal commands, expected diagnostic and absent-packet assertion. |
| Kafka rotation lacked the earlier-work condition | Medium. Restored completion of prior work or supported per-request discrimination on the same live publisher. |
| RabbitMQ rotation could still receive the client's generic 403 | Medium. Documented the Dapr denial evidence required on the actual deleted-user path. |
| Test counts lacked commands | Low. Added the four EventStore suites and Platform workflow fixture invocation. |
| Publication record hash was ambiguous | Low. Named the asset and linked its release API digest. |

### [spec-4-17-intake-dapr-1-19-2-broker-candidate.md](../../../archive-v6/spec-4-17-intake-dapr-1-19-2-broker-candidate.md)

- Original build status: done.
- Recorded baseline: 4d5bbd13fea875467a1c4964e07639fec6fc8543.

<frozen-after-approval reason="human-owned intent — existing approval for offline 1.19.2 intake preparation">

## Intent

Advance the next external prerequisite for EventStore 8.7 and Parties DW-97 by preparing Platform 4.17's intake of the EventStore 3.21 Dapr 1.19.2 candidate. Verify the runtime/control plane and embedded components-contrib at 1.19.2 and CLI and .NET SDK at 1.19.1. Bind the proposed hosted attempt to exact source, runtime lock, bounded component inputs, worker and evidence. Preserve the 24 existing vectors, predicates, historical packets and candidate-02 result of 20/24. Record supported fixes and the owner, required proof and resume condition for each acceptance blocker. Seek separate execution approval only once the subject is ready. Limit this slice to preparation and focused offline verification. Broker selection, production eligibility, target custody and G5 remain pending, with G5 requiring EventStore 8.11 approval at the exact provider package or source revision.

</frozen-after-approval>

## Implementation Notes

- The requested intake decision is reversible documentation. The missing execution inputs are findings for the owner handoff. The approved preparation scope has no unresolved intent choices or external side effects.
- Update `docs/implementation/story-4-17-next-candidate-intake.md` and link it from Story 4.17 and the sprint tracker. Use the EventStore runtime lock and broker acceptance contract, candidate-02 workflow, configuration and retained assessments. Keep the executable workflow and cross-repository pins intact while the owning profile refuses the candidate. Distinguish the committed intake revision from the independently edited EventStore 8.7 prerequisite review.
- Verify in a disposable local Git archive of EventStore. Check the runtime lock, exact binaries and retained identities, full matrix and historical assessments, admission refusal, existing broker controls and Platform workflow fixture tests. Verify the story statuses and changed-file scope.
- Recorded the blocked attempt in the [4.17 intake](../../../../../docs/implementation/story-4-17-next-candidate-intake.md#dapr-1192-candidate-intake--2026-11-26). Reused the exact candidate-02 configuration as the comparison baseline. The admitted successor must freeze its final emitted input bytes and both execution revisions before seeking approval.
- Offline verification passed the documented lock/configuration/refusal reproduction, three EventStore suites (25 broker, 32 configuration and 102 runtime tests) and 53 Platform workflow fixtures. Confirmed the exact release tuple, the 24-vector inventory, the retained 20/4 result, five historical open guarantees and the original acceptance criteria. The parsed Platform tracker is identical to the baseline. Platform 4.17 stays in progress under the existing acceptance criteria.

## Review Triage Log

| Finding | Verdict and resolution |
| --- | --- |
| Kafka rotation request attribution | Medium. Restored the existing stop rule for prior invocations and detached retries on the same live publisher. |
| RabbitMQ pressure fix provenance | Medium. Distinguished the released NACK helper behavior from the still-required public publish, retry, reconnect and cancellation path. |
| Independent packet replay | Medium. Bound the provider ZIP digest and verifier output commitments. Replay takes configuration from the dispatch revision. |
| Protected writes | Medium. Recorded the exact 1.19.2 tuple's current ineligibility under the EventStore capability screen. |
| Same-inventory handoff | Medium. Bound the accepted Story 4.5 record and named the remaining 4.9/4.16/4.22 prerequisites. |
| Repeatability | Low. Added the rendered Kafka hash and executed the documented offline reproduction. |

### [spec-4-17-prepare-rabbitmq-package-b-submission.md](../../../archive-v6/spec-4-17-prepare-rabbitmq-package-b-submission.md)

- Original build status: done.
- Recorded baseline: 50fb0462924a765e38d830e42af242ccfaf5982f.

<frozen-after-approval reason="human-owned intent — bounded local continuation of Story 4.17; publication requires separate approval">

## Intent

Prepare the reviewed Package B contribution for an explicit publication decision. The source
implementation and local checks are complete; the retained commit message is only a test
vehicle, and there is no exact upstream PR proposal. Package A remains open and unchanged.

Create a local packet with the proposed upstream destination, branch, exact PR title/body,
exact signed-off commit message and source identities. Reconstruct the reviewed source in a
disposable workspace, verify its tree and retain both the B-only patch and the complete diff
against current upstream main. Explain that an upstream PR targeting main includes A and B
while A is unmerged; a PR targeting A's branch in the fork would not be an upstream submission.
Offer waiting for A as the alternative, requiring a fresh base/diff approval after it changes.

This slice prepares a concrete proposal only. No fork, push, PR, comment, issue edit, persistent
Git mutation, broker, Dapr runtime or qualification execution. Preserve the reviewed source,
historical receipts, packet custody, Kafka stop rules, both parent in-progress statuses,
technical FAIL (20/24), five REJECTED/open guarantees, null selection and production FAIL.

</frozen-after-approval>

## Implementation Notes

- Intent gaps: none for local preparation; publication timing remains an explicit final owner
  choice. Irreversibles: none. Footprint: this spec, a new local submission-packet directory
  and one append-only intake section. No EventStore or sprint-status edits are needed.
- Loaded valid Epic 4 context and previous completed Story 4.15 continuity: preparation conveys
  no live acceptance and unknown operational inputs remain blockers.
- Reuse `docs/implementation/story-4-17-upstream/package-b-local-2026-11-14/` final patch,
  source/commit identities, coverage and check receipts. Its patch SHA-256 is
  `7d55faea09b30fe31228566601e72e04b2158bc64a65d9d45fb086c16a31e392`, base
  `96c3259b7c12a476edd208848153d3cf72a8c4f0`, expected tree
  `50f8ef2d3d3a240595d6088917f9d51afe04ec3c`. Reuse Package A's retained bundle.
- Read-only investigation verified upstream main `440b15349565bb15f7a88636477864e5a9f8cc72`,
  PR #4767 open at the recorded head, no discussion comments and six action_required workflows.
  Issue #4765 remains open. Deep investigation subagent independently confirmed the next step
  and prior-story continuity. Do not treat GitHub synthetic merge_commit_sha as a merge.
- Verify patch application/tree equality and exact diffs under `run-with-temp`; revalidate
  existing receipts in a disposable copy without overwriting them. No new behavior is added,
  so do not rerun Go tests. Check local links, manifest hashes, append-only history, frozen
  intent, protected inputs, parent statuses and `git diff --check`. Use one independent blind
  document reviewer. Publication requires approval of the completed packet; this local
  preparation spec may finish without completing Story 4.17 or committing repositories.
- Prepared the exact proposed title/body and signed-off B commit message. Preserve the
  original source coauthor; the public commit object is not created or confused with
  the old test subject. The upstream-main diff includes eight A+B files, 2786 insertions
  and 72 deletions; the B-only diff remains byte-identical to the reviewed patch.
- A `run-with-temp` job rebuilt the reviewed tree independently from each diff, checked
  whitespace and revalidated historical receipts in a disposable copy. All 15 required
  receipts, 18 negative controls and coverage checks passed; the recomputed historical
  summary was byte-identical. The job exited 0 and both scratch directories were removed.
- New packet artifacts and hashes are bound by `proposal.json`; `source-verification.json`
  and `upstream-observation.json` distinguish source verification from new test execution.
  A later approved submission must create/capture the public commit, recheck exact inputs
  and branch/PR absence, then retain partial results and verify exact readbacks.
- Independent blind review returned ten findings; checked the actual packet and source
  claims, then patched all ten within local preparation. Retained `verify.py` repeats
  source/receipt verification with command output hashes, actual tree outputs and named
  assertions. A read-only GitHub API fallback supplies workflow head fields omitted by
  the connector; all six runs match A. Public immutable receipt readback matches the
  local Git blob and the repository is public. No upstream write or new behavioral test.
- Final verification passed 11 reconstruction/receipt assertions, all 17 manifest bindings,
  44 local link targets, 399 historical input/prefix comparisons, unchanged frozen intent,
  unchanged canonical heads/indexes and clean EventStore. Both scratch jobs finished and
  their directories were removed; `git diff --check` passed. All ten review findings were
  patched, with nothing deferred. The receipt summary uses `.txt` so it survives normal
  staging; no new packet artifact is ignored.
- Only this local preparation slice is done. Its bounded intent preserves both parent
  in-progress statuses and forbids persistent Git mutations, so generic one-shot parent
  review/commit instructions do not apply. No commit, push or public write was performed.
  The explicit next owner decision is whether to publish the exact proposed A+B upstream
  PR or wait for A and prepare a fresh base-bound packet.
- The owner subsequently answered **yes**, authorizing the exact proposed A+B remote
  publication. The original proposal and all 17 approval-bound artifacts remain unchanged.
  Published branch `jpiquot:fix/rabbitmq-mandatory-returns-4765` with create-only absence
  lease and opened upstream PR https://github.com/dapr/components-contrib/pull/4768.
  Public B commit `c6ba13793f181461afb3c74c9300f5876879861f` has sole parent A and
  the reviewed tree. Remote raw commit/message, identities, incremental diff and exact
  PR title/body/base/head/scope all match. Connector PR creation returned integration
  403; after confirming absence, the authenticated GitHub CLI completed the same request.
  `publication/submission-receipt.json` records approval, partial outcomes and readbacks;
  `SUBMISSION.md` is the current publication status. Both scratch jobs finished and were
  removed. No Platform/EventStore commit/push, existing upstream edits or runtime run.

## Review Triage Log

| Finding | Verdict | Evidence and resolution |
|---|---|---|
| BH1 verification reproducibility | low | Original commands omitted stdout/assertions and receipt command. Retain and execute `verify.py`; its new report records each command, tree and assertion. |
| BH2 workflow head binding | low | Connector results omit head fields despite exact commit query. Retain query parameters and direct API readback with all six exact head SHAs. |
| BH3 author/committer identities | low | Signoff specified the signer but the manifest omitted author/committer. Bind both to the existing local identity and require remote readback. |
| BH4 intake prefix rule | low | The baseline required undocumented prefix handling. Move the intake to an explicit append-only record with byte length and prefix digest. |
| BH5 integration wording | low | The added test executes against a broker when selected; only its local validation was compile-only. Correct PR and commit wording. |
| BH6 delivery guarantee | medium | PR wording asserted at-least-once delivery without broker/runtime evidence. State duplicate-publication risk and no proven end-to-end guarantee. |
| BH7 pinned SDK references | low | Ordering assertion lacked its immutable source. Link the verified v1.14.0 commit's content assembly, return dispatch and notification timeout. |
| BH8 accessible evidence | medium | Upstream reviewers could not find detailed results from the PR text. Link the already-public immutable packet, exact argv and negative-control harness; verify published summary blob. |
| BH9 atomic branch creation | low | Preflight absence alone allowed a concurrent ref collision. Specify atomic create-ref or an explicit absence lease, with no update on collision. |
| BH10 squash-merge scope | low | A merge alone need not narrow GitHub's comparison after squash. Require dependency resolution, checked rebase and fresh approval before branch updates. |

### [spec-4-17-rabbitmq-package-b-local-contribution.md](../../../archive-v6/spec-4-17-rabbitmq-package-b-local-contribution.md)

- Original build status: done.
- Recorded baseline: f5f30e150f1c5ec72acac97054d69cd1e42f5da5.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** RabbitMQ publishes with `mandatory=false` and has no return handler. A publisher confirm therefore acknowledges an unroutable message, and Dapr returned 204 for the physically unbound `qualification.missing-binding` topic (dapr/components-contrib #4765, following #4697). Package A (PR #4767) is OPEN; all six upstream workflows await maintainer approval (`action_required`), with no reviews or comments as of 2026-11-14T11:54Z, so nothing on it is actionable.

**Approach:** Prepare a reviewed, local-only Package B contribution: opt-in mandatory publishing whose `basic.return` is bound to the exact attempt and channel generation, resolved before success, and carried through public `Publish` as a conclusive error. Save the patch, source identities, check receipts and an unexecuted broker/Dapr proposal under Platform, as Package A's local slice did.

**Owner decisions (2026-11-14, "Adopt all"):**
- Base: Package A head `96c3259b7c12a476edd208848153d3cf72a8c4f0` (sole parent `440b15349565bb15f7a88636477864e5a9f8cc72`). The patch stacks on #4767; submission waits for A or ships as a stacked PR, in a later separately approved slice.
- Unroutable return: terminal `pubsub.NewTerminalError` (FailedPrecondition), no retry, so the existing loop stops at once.
- `publishMandatory=true` with `publisherConfirm=false`: `Init` fails with a clear metadata error naming both fields.
- The full spec is kept above the token guideline.

## Boundaries & Constraints

**Always:** Work in disposable `run-with-temp` checkouts. Keep the default (`mandatory=false`, no return listener) byte-for-byte compatible when the option is off. Correlate returns without application `MessageId`, so duplicate IDs are harmless. Keep correlation bounded (no maps, no unbounded buffers, no background goroutines). Preserve Package A's retry count and delay, error retention, NACK text, authorization handling, abort ordering and restored logs. Keep both parents in-progress, technical FAIL (20/24), five REJECTED/open guarantees, selection null, production FAIL, Kafka stop rules, packet custody and the December 13 review.

**Never:** Push, fork, open or edit a PR, or comment on/label any issue or PR (#4764–#4767). Push Platform or EventStore. Run a broker, Dapr runtime, conformance/certification suite or qualification. Add an alternate exchange, routing service or app-side provider access. Claim Dapr HTTP mapping, upstream acceptance or a delivery gate. Change Package A behavior beyond what mandatory mode requires.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected | Handling |
|---|---|---|---|
| Opt-out | `publishMandatory` absent/false | Existing publish args, no listener, unchanged tests | — |
| Incompatible config | mandatory true, confirms off | `Init` error naming both fields | No component created |
| Routed | mandatory, ACK, no return | Success | — |
| Unroutable | return (312 NO_ROUTE) then ACK | That call fails at once with the terminal unroutable error, carrying the reply code and text; never replaced by retry exhaustion, cancellation or timeout | No retry |
| Stale return | earlier attempt unresolved on a live channel | No later publication on that generation; never attributed to a later call | Forced reconnect |
| Replacement channel | reconnect between attempts | Fresh per-generation listener; old returns unreachable | — |
| Canceled before ACK | return possibly pending | Non-success, uncertain outcome; transport abort as in Package A | No inferred rejection |
| Mismatched return | exchange/routing key differ from attempt | Fail closed, non-conclusive; channel reset | No success |

</frozen-after-approval>

## Code Map

Upstream paths are under `pubsub/rabbitmq/` at `96c3259b7c12a476edd208848153d3cf72a8c4f0` (pinned amqp091-go v1.14.0).

- `rabbitmq.go:135-166` `rabbitMQAMQPChannel` -- add a per-generation `returns <-chan amqp.Return`. Drain it with the existing confirmation-drain loop before each publish.
- `rabbitmq.go:409-414` `dialWithConfig` -- register `NotifyReturn(make(chan amqp.Return, 1))` only in mandatory mode, beside `NotifyPublish`.
- `rabbitmq.go:240-277` `rabbitMQAMQPConfirmation.outcome`/`WaitContext` -- after its own ACK, receive from `returns` without blocking; a return makes the outcome a new sentinel (e.g. `errPublishUnroutable`) carrying ReplyCode/ReplyText. Rationale: amqp091 assembles and delivers a return before it handles the next frame, so a return always precedes its ACK in the listener (`channel.go:558-645`; `confirms.go:86-89`). A full listener drops the return after 5 s and stalls the reader (`channel.go:28,36-56`), so the drain-plus-single-outstanding rule must keep it empty.
- `rabbitmq.go:505-592` `publishSync` (holds `channelMutex` through confirmation; line 569 passes `false, false`) -- pass `r.metadata.PublishMandatory`. Never `immediate`; RabbitMQ answers 540 and closes the connection.
- `rabbitmq.go:629-706` `Publish`, `remember`/`result`, `mustReconnect` 1340-1360 -- wrap the sentinel with `pubsub.NewTerminalError`, so the existing FailedPrecondition check at 698 stops the loop; `remember` still writes the attempt warning. In mandatory mode, force a reconnect when an attempt ended without an observed confirmation.
- `metadata.go:54,85,134,149,200-202` -- add the `PublishMandatory` field and the `publishMandatory` key, default false, with cross-field validation. `metadata.yaml:92-98` holds the entry format. `make check-component-metadata` (Makefile 214-226) requires the yaml entry.
- Tests: `metadata_test.go:57-92,400-418`. In `rabbitmq_publish_test.go`, extend `publishTestBroker` (43-98; it currently discards mandatory/immediate) and reuse `newPublicPublisher`, `startPublicPublish`, `awaitPublish*` and `TestPublishPublicFailureLogging`. In `rabbitmq_publish_transport_test.go`, `publishProtocolPeer.send` writes method frames only; add a basic.return (60.50) method, content-header and body writer before the ACK (255-263); `method(60,40)` (211) exposes the mandatory bit, and `TestPublishPublicNativeConfirmationOutcomes` (354-410) is the template. `rabbitmq_integration_test.go` (tag `integration_test`) gets a compile-only unroutable test.
- Platform tooling to copy and adapt: `docs/implementation/story-4-17-upstream/package-a-pr-2026-11-14/{workspace.py,checks.py,summarize-checks.py,required-checks.jsonl}`. Output goes to `docs/implementation/story-4-17-upstream/package-b-local-2026-11-14/`.

## Tasks & Acceptance

**Execution:**
- [x] `metadata.go`, `metadata.yaml`, `metadata_test.go` -- add the option and its cross-field rule -- opt-in API.
- [x] `rabbitmq.go` -- listener, drain, post-ACK return check, sentinel, classification and forced reconnect -- exact correlation within existing machinery.
- [x] `rabbitmq_publish_test.go`, `rabbitmq_publish_transport_test.go`, `rabbitmq_integration_test.go` -- cover every matrix row at public `Publish`, including the native return-then-ACK peer, a concurrent routed caller beside an unroutable one, duplicate MessageIds, cancellation and channel replacement -- deterministic, race-clean proof.
- [x] Platform `package-b-local-2026-11-14/` -- `contribution.patch` relative to `96c3259b`, source/toolchain identities, receipts, `coverage-map.json`, `integration-proposal.md` (the work-package recipe, unexecuted) and `README.md` -- reviewable record.
- [x] Records (parent) -- a dated section in `docs/implementation/story-4-17-next-candidate-intake.md`; a dated 4.17 comment in `../../../archive-v6/sprint-status.yaml`; a dated section in the EventStore `story-3-21-broker-remediation-evidence-contract.md` as a local commit only.

**Acceptance Criteria:**
- Given `96c3259b` plus `contribution.patch`, when the Package A check set runs (14 receipts, with `--new-from-rev` and `diff --stat` set to `96c3259b`) plus `make check-component-metadata`, then all pass with no skips. Unit and focused-race counts are at least Package A's 62/196 and 230/720, and there are 0 new lint issues.
- Given the completed slice, when the records are read, then the gates remain: an official supported Dapr release, EventStore admission, Builds alignment and a separate Platform full-matrix proposal. No remote write occurred.

## Implementation Notes

- Contribution: [contribution.patch](../../../../../docs/implementation/story-4-17-upstream/package-b-local-2026-11-14/contribution.patch), SHA-256 `422dda73031e0bcbcf7a5e39329581f00a70486c2f7d23e9314041c4aaf3a29f`, seven `pubsub/rabbitmq` files relative to `96c3259b`. Its tree is `a7bc605f9388bbb0308f7a08d2cff9b2fa6123b3`. All 15 receipts PASS: unit 73/230, focused race 330/980, legacy 10/10, 0 new lint issues, component metadata. 15/15 negative controls are detected.
- Two departures from the Code Map:
  - The return listener is registered lazily by `rabbitMQAMQPChannel` before its first mandatory publish, not in `dialWithConfig`. This keeps existing dial call sites and tests unchanged.
  - The forced reconnect returns a nil channel through the new `unresolvedChannel()`, so `mustReconnect` itself is unchanged. A later caller that meets a marked generation spends one attempt and `ReconnectWait` before reconnecting.
- Parent matrix audit: every mapped test has pass events in `focused-race.log.gz`/`full-unit.log.gz`, with no skip or fail events, across all nine coverage rows.
- Concurrent sessions:
  - During this slice another session committed and pushed the draft spec with submodule gitlinks (`70a016a98c97c19656a4c279a93b88e255d41b07`). It also rewrote the baseline `f5f30e150f1c5ec72acac97054d69cd1e42f5da5` as content-equivalent `e58f4fc67c428494c6903f3d87c537c06aeb4ab5` on `origin/main`.
  - The EventStore record is local commit `d869fb858c0c639824595dc61db382ec8b5ed79c`, which is not pushed.

## Spec Change Log

## Review Triage Log

Round 1 (diff: Platform records, package directory including ignored logs, `contribution.patch` and the EventStore commit `d869fb858c0c639824595dc61db382ec8b5ed79c`; Blind Hunter BH, Edge Case Hunter ECH, Verification Gap VG). All three layers reported before triage. Each finding was graded before grouping.

| ID | Verdict | Evidence and route |
|---|---|---|
| VG1/BH2 | medium | Pre-verified. Removing `returned.Exchange != c.exchange` passes the full suite. The only native mismatch changes just the routing key, and the negative control removes the whole condition. Most publishes have key `""`, so the exchange is the real discriminator → **patch**: add a native mismatched-exchange stage and an exchange-only negative control. |
| VG2 | medium | Pre-verified. Dropping `key: key` from the confirmation literal passes the full suite, because no mandatory test publishes with `routingKey` → **patch**: add a native unroutable-with-routing-key stage and a negative control. |
| BH1/ECH3/VG-o1 | low | `stale := nativeReturns(t, r)` runs before the lazy registration, so it is always nil and `NotEqual(stale, fresh)` is vacuous. Reuse would still be caught indirectly → **patch**: capture after the first publish starts, require it non-nil, then compare. |
| BH3 | low | The concurrent test uses different exchanges, so a misattribution would be caught by the mismatch guard. Ordering alone, which protects same-exchange and same-key callers, has no concurrent test → **patch**: share the exchange and key and let the peer return by body. |
| ECH4/ECH10a | low | The 20 ms `WithTimeout` starts at subtest start under `t.Parallel()`. Under load it can expire before the publish, and Publish then returns DeadlineExceeded, not the unroutable error → **patch**: a deadline long enough that only the confirmation wait reaches it. |
| BH5 | low | `withCode` returns an error with a status unchanged, so the second `NewTerminalError` is a no-op. The extra assignment still enlarges the upstream diff → **patch**: fold `errors.Is(err, errPublishUnroutable)` into the existing terminal condition. |
| BH7 | low | The `metadata.yaml` wording "non-retriable" overstates it: the upstream `NewRetriableError` comment says the runtime retries every error without a resiliency `matching`. The text also omits that publishing before any subscriber binds a queue now fails → **patch**: reword. |
| BH4 | low | A mismatched return fails that attempt as non-conclusive, then retries on a fresh channel, which matches the frozen "non-conclusive" row (the unroutable row alone is terminal). The broker had ACKed the first attempt, so a retry can duplicate it; that is at-least-once, as in Package A, but undisclosed → **patch**: one README sentence. |
| BH8 | low | A new metadata field normally needs a dapr/docs reference update, and none is recorded → **patch**: add it to the README's not-included list. |
| BH10a | low | `publishMandatory_value=true/TRUE` are compatible cases listed under "Incompatible config" → **patch**: move them to the opt-in row. |
| BH11 | low | The scripts write into their own directory, so a rerun overwrites the retained receipts → **patch**: README note to copy them first. |
| BH12/BH14a | low | `remoteWrites: []` and `remoteReads` are declared literals. `make check-component-metadata` also resolves `github.com/dapr/components-contrib@main`, which is unlisted → **patch**: label them as declared and add that read. |
| BH18 | low | The README cites the SDK ordering but not RabbitMQ's return-before-ACK guarantee, and the proposal does not record wire order → **patch**: cite rabbitmq.com/docs/confirms and add a proposal step. |
| ECH11 | low | The records say Platform was not pushed, but another session's `70a016a98c97c19656a4c279a93b88e255d41b07` published the draft spec → **patch**: one sentence in the README and intake. |
| BH15 | low | The EventStore record omits the forced-reconnect consequence and will need the review outcome → **patch**: update it with the final records. |
| BH16/ECH6 | medium | The EventStore checkout `d869fb858c0c` is ahead of every remote, and a concurrent `/pushall` already published `70a016a9` with unpushed gitlink `3c3a8c70f`. The hazard predates this slice, and the fix is shared submodule state outside the diff → **defer**, surfaced at presentation. |
| BH6 | low | A return buffered alongside a NACK is discarded silently by the next drain. RabbitMQ does not return a routed, NACKed message, and logging needs logger plumbing in the adapter → rejected. |
| BH9 | low | A later caller pays one attempt plus `ReconnectWait` after a mark. The common cause, a cancellation, already aborted the transport under Package A, so that cost exists. Inline reconnect adds branches → rejected (already disclosed). |
| ECH1 | low | A caller can see repeated `errPublishUnresolved` only if other callers' cancellations keep marking each new generation inside its window. It is bounded by 3 attempts and returns a retriable error → rejected (the fix adds guards). |
| BH10b | low | `TestCreateMetadata` and `TestMandatoryReturnListenerClosed` run only in the non-race suite. They have no concurrency → rejected. |
| BH13 | false | `analyzerRan` is a weak heuristic, but exit 0 plus the negative control (yaml entry removed → exit 2) prove the analyzer checks the entry. |
| BH14b | low | git, make and python3 versions are unrecorded. They do not affect Go test outcomes → rejected. |
| BH17 | low | `baseline_commit` was rewritten by another session's rebase; the fix edits this spec, and the Implementation Notes record the equivalent → rejected. |
| ECH2 | false | A nil confirmation in mandatory mode is unreachable: `createMetadata` rejects mandatory without confirms before any connection, metadata is immutable afterward, and `reconnect` calls `Confirm` whenever `PublisherConfirm` is set. |
| ECH5 | low | A fixed three-generation slice would panic if `publishMaxRetries` grew. The failure is loud and hypothetical → rejected. |
| ECH7 | low | `urlopen` has no timeout, so a hang would be visible (Package A ECH11 precedent) → rejected. |
| ECH8 | low | A crashed `checks.py` makes `run-checks.py` raise loudly; `run-with-temp` cleanup still applies → rejected. |
| ECH9 | low | GO* variables are not scrubbed. The host has none (Package A ECH12 precedent) → rejected. |
| ECH10b | low | Other windows wait inside the 2 s retry delay and fail only if the test stalls about 2 s (disclosed) → rejected. |

## Design Notes

Correlation relies on Package A's invariant. `channelMutex` keeps at most one publication outstanding per channel. A stale buffered return is drained at publish start. A per-generation listener isolates replaced channels. Forcing a reconnect after any unresolved attempt closes the one remaining gap: a live channel whose earlier message may still produce a return. Option name `publishMandatory` follows #4765; per-request overrides and `immediate` are out of scope.

## Verification

**Commands:**
- Held-job checks from the adapted `required-checks.jsonl` -- expected: all exit 0, the floors above, an empty `gofmt -s -l`, no tidy diff.
- `git diff --stat <base> HEAD` -- expected: only `pubsub/rabbitmq` files.

### [spec-4-17-submit-rabbitmq-package-a-upstream-pr.md](../../../archive-v6/spec-4-17-submit-rabbitmq-package-a-upstream-pr.md)

- Original build status: done.
- Recorded baseline: a215204225396ee695756f934c2e8a172ba7f311.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The reviewed Package A patch for dapr/components-contrib #4764 (`contribution.patch`, hash in its `test-results.json`) exists only locally, so it cannot progress toward a supported Dapr release. Third-party PR #4766 (head `14bf2f783dff41ef2c927fe1aeb6999c113ffff3`) partially overlaps it, covering only the retry-wait `nil` return.

**Approach:** The owner selected "Submit Package A PR". Fork `dapr/components-contrib` to `jpiquot`. Apply the patch to official main with the decided changes below, re-run the recorded checks plus the upstream lint gate, and open one DCO-signed PR. The PR credits #4766 and offers to rebase or split. Record the result in Platform and EventStore.

**Owner decisions, review round 1 ("Fix both, then submit"):**
- Restore `Publish`'s warn/error logging that the patch deleted. Log a warning for each failed attempt and each reconnect wait, and an error at retry exhaustion, using the official base's messages. Returned errors are unchanged.
- Keep the transport abort during the confirmation phase. Investigation found it is required: amqp091 v1.14.0 `NotifyPublish` deadlocks the connection when listener capacity is below the outstanding publishings, and the adapter's capacity-1 listener relies on the abort to bound them. Per the owner's fallback, the PR body discloses that cancellation during exchange declaration, write or confirmation closes the connection's transport, so its subscriptions reconnect and unacknowledged deliveries are redelivered. The body offers a dedicated publisher connection or a drained listener as a follow-up.

## Boundaries & Constraints

**Always:** Do the work in a disposable `run-with-temp` checkout of official main. Proceed only while main is `440b15349565bb15f7a88636477864e5a9f8cc72` or contains no `pubsub/rabbitmq` change since then. Before any fork, push or PR, show the owner the exact PR title, PR body, commit message and source delta, then HALT for an explicit yes. Use one commit, signed off with the local git identity (`git commit -s`) and ending with the Co-Authored-By attribution. The PR body ends with the Claude Code attribution line. Reference the issue as "Partially addresses #4764" and list what the PR does not include: integration/certification tests, Dapr runtime mapping, Package B. Reference #4766 by number only, with no @mention. Keep both parent stories in-progress. Keep technical FAIL (20/24), five REJECTED/open guarantees, selection null and production FAIL.

**Never:** Change patch behavior beyond the decided logging restoration and behavior-neutral lint fixes. Use a closing keyword for #4764. Comment on, label or edit #4764, #4765 or #4766. Push Platform or EventStore. Run a broker, Dapr runtime or qualification. Adopt a runtime. Claim upstream acceptance or a delivery gate. Retry a failed submission with altered content without approval.

## I/O & Edge-Case Matrix

| Scenario | State | Expected | Handling |
|---|---|---|---|
| Clean base | main unchanged for `pubsub/rabbitmq` | Patch applies; the tree matches it | Main moved in rabbitmq, or apply fails → HALT |
| Lint finding | golangci-lint v2.10.1 flags a new issue in changed files | A mechanical, behavior-neutral fix, then a full re-check; the delta is shown at approval | A behavioral fix is needed → HALT |
| Restored logs | An attempt fails, a reconnect wait starts, or retries are exhausted | Warn on each failed attempt and reconnect wait, error at exhaustion; the same returned errors | — |
| #4766 merges first | Its change lands on main | — | HALT; a rebase would change the reviewed patch |
| Owner declines | No yes on the exact text | No fork or push; recorded as "prepared, not submitted" | — |
| Partial failure | Fork or push succeeds, then PR creation fails | Retain the partial state and error; no altered retry | Report |
| Readback | PR created | Title, body and head SHA match the approved bytes | Record any mismatch; no edit without approval |

</frozen-after-approval>

## Code Map

- `docs/implementation/story-4-17-upstream/package-a-local-2026-11-14/` -- read-only source: `contribution.patch`, `README.md` (behavior, gaps), `review.md`, `test-results.json` (check argv and counts: 61/192 full unit, 220/680 focused race, 10/10 legacy race).
- Prior round, moved out of the tree: `/tmp/claude-1000/-home-administrator-projects-hexalith-platform/d00d5e14-440e-4b09-8b93-d61871423c09/scratchpad/prior-round/package-a-pr-2026-11-14-round2/`. Reuse its `workspace.py`, `checks.py`, `verify-subject.py`, `summarize-checks.py`, `lint-fix.patch` (verified behavior-neutral), PR texts and README as the starting point. Copy its evidence into the new directory under `history/round-2-unchanged-patch/`, labeled superseded.
- `docs/implementation/story-4-17-upstream/package-a-pr-2026-11-14/` -- recreate: scripts, identities, receipts/logs, `pr-delta.patch` (lint plus logging, relative to base plus `contribution.patch`), PR texts, bundle, `submission-receipt.json`, `README.md`.
- Upstream `pubsub/rabbitmq/rabbitmq.go`. The base `Publish` loop at `440b1534…` holds the three messages to restore: `publishing failed`, `publisher is reconnecting in %s ...` and `publishing attempt (%d/%d) failed`. In the patched `Publish`, failures flow through the `remember`/`result` closures and the `reconnect` branch, so log there without changing control flow. `publishSync`'s `abortOnCancel` stays as is.
- Upstream CI: golangci-lint `v2.10.1` with `only-new-issues`; its `.golangci.yml` build-tags are `certtests`, `conftests` and `metadata`, and no formatters are enabled. There is a mod-tidy diff; `make test` runs without `-race`.
- Records: `docs/implementation/story-4-17-next-candidate-intake.md` (a dated section plus one "Current handoff" sentence); EventStore `docs/implementation/story-3-21-broker-remediation-evidence-contract.md` (a dated section) and `_bmad-output/initiative-platform/deferred-work.md` (an `update:` line on the broker item with source_spec `spec-3-21-latest-stable-dapr-runtime-refresh.md`), local commit only; `_bmad-output/initiative-platform/archive-v6/sprint-status.yaml` (a dated 4.17 comment). gh is `jpiquot` with `repo` scope; no fork exists.

## Tasks & Acceptance

**Execution:**
- [x] Source delta -- Restore the three log calls, and add a focused unit test that captures logger output (dapr/kit `logger.SetOutput`) to assert them. Keep `lint-fix.patch`. Write `pr-delta.patch`.
- [x] Checks -- In held run-with-temp jobs: clone official main and record its identity, apply `contribution.patch` plus `pr-delta.patch`, and commit on `fix/rabbitmq-publish-errors-4764`. Run the recorded checks plus `go mod tidy -diff`, golangci-lint `--new-from-rev=<base>` and `gofmt -s -l`. `summarize-checks.py` must FAIL on a missing required receipt or on counts below the local baseline. Save a thin bundle with the head SHA and tree.
- [x] Submission procedure -- `README.md` steps and a preflight script. The preflight HALTs unless main is the base, or no change since the base touches `pubsub/rabbitmq`, `common/component/rabbitmq`, `go.mod`, `go.sum` or `.golangci.yml`, and unless #4766 is OPEN at head `14bf2f783dff41ef2c927fe1aeb6999c113ffff3`. It fetches the base by SHA before using the bundle. Readback parses the `gh` JSON and compares the UTF-8 bytes exactly.
- [x] PR texts -- Add the abort disclosure and follow-up offer. Name the conformance suite as not run. Keep the existing rules and limits.
- [x] Approval gate (parent) -- Present the texts, delta and check results, then HALT.
- [x] Submit (parent, after the yes) -- Run the preflight, fork, push the bundled commit, `gh pr create`, read back, write `submission-receipt.json`.
- [x] Records (parent) -- PR identity, remaining gates and unchanged dispositions.

**Acceptance Criteria:**
- Given the submitted PR, when it is read back, then its head tree equals base plus `contribution.patch` plus `pr-delta.patch`. Its title and body bytes equal the approved files, and the commit carries a Signed-off-by line.
- Given the completed slice, when the records are inspected, then the delivery gate remains an official supported Dapr release followed by EventStore admission, Builds alignment and a separate Platform full-matrix proposal. All qualification dispositions are unchanged.

## Implementation Notes

Implementation agent scope: the first four Execution tasks only, all local. Step-03 forbids remote writes; read-only clones and downloads are fine. The parent session runs the approval gate, submission and records after review.

## Spec Change Log

- Review round 1 (ECH1/BH11, ECH2, ECH14 → intent_gap). The owner chose "Fix both, then submit". Investigation of amqp091 v1.14.0 `NotifyPublish` showed the confirmation-phase abort is required, so the owner's fallback (keep and disclose) applies; only the logging is restored. The frozen decisions, matrix row, Code Map, Tasks, AC and Verification were amended, and the process patches (BH2/ECH6, BH3/ECH5, BH4/ECH7, BH10, BH6, BH12) were folded into the tasks. Known-bad state avoided: a public PR silently deleting retry/reconnect logs and not disclosing that one caller's cancellation disrupts the connection's consumers. KEEP: the verified lint delta; the text rules ("Partially addresses", no @mention, attribution last, no private markers); the fresh-clone bundle verification; the 14-receipt check set and its counts; the round-1 and round-2 evidence as labeled history.

## Review Triage Log

Round 1 (diff: Platform artifacts plus upstream subject `a8c884bc298d076a08dac03cf56805971c239cb8`; Blind Hunter BH, Edge Case Hunter ECH, Verification Gap VG). All layers reported before triage.

| ID | Verdict | Evidence and route |
|---|---|---|
| ECH1/BH11 | high | `publishSync` arms `abortOnCancel(ctx, r.connection)` until its deferred stop, which covers the confirmation wait. Subscriptions consume on the same `r.channel`/connection (`ensureSubscription`). One caller's timeout during confirmation therefore aborts the transport for all consumers, although `WaitContext` already honors ctx. The transport test's "confirmation" stage asserts this abort deliberately, and the PR body does not state the shared-connection consequence. Fixing it changes reviewed patch behavior, which the frozen Never forbids → **intent_gap**. |
| ECH2 | medium | Same root cause as ECH1. In the confirm branch, a cancellation between ACK and the deferred `stopAbort` aborts the healthy connection after Publish returns nil. The no-confirm branch already stops first. Grouped with ECH1 → **intent_gap**. |
| ECH14 | medium | The patch deletes Publish's `Errorf "publishing failed"`, `Warnf "publisher is reconnecting"` and `Warnf "publishing attempt (%d/%d) failed"`, with no replacement. `reconnect` logs only Info lines, so retry and reconnect failures lose warn/error visibility. Restoring them changes the patch → **intent_gap**. |
| ECH3 | medium | `authorizationError` matches any `amqp.Error` with Code 403. The SDK's generic `ErrCredentials` (Server=false), which a transient SASL-stage drop can produce, becomes terminal; before, it was retried. This Package A design choice is already disclosed in the PR body's known limits. It is not caused by this slice → **defer**. |
| BH2/ECH6 | medium | The `workspace.py` preflight halts only on MERGED, and README step 2 rechecks only "unmerged". The body's #4766 relation text is stale if that PR's head moves or it closes → **patch** (the submission preflight requires OPEN and head `14bf2f783dff41ef2c927fe1aeb6999c113ffff3`). |
| BH3/ECH5 | medium | The base guard diffs only `pubsub/rabbitmq`. A main move in `go.mod`, `go.sum`, `common/component/rabbitmq` or `.golangci.yml` would pass unchecked → **patch** (widen the submission guard paths). |
| BH4/ECH7 | medium | If main moved, the depth-1 clone in README step 3 lacks the bundle prerequisite `440b1534…`, so bundle verify/fetch fails at submission → **patch** (fetch the base by SHA before using the bundle). |
| BH10 | low | Readback extraction is unspecified. `gh --jq` appends a newline, which would produce a false mismatch under the no-edit rule → **patch** (document a JSON-parse, UTF-8 exact-compare readback). |
| BH6 | low | The body's not-run list names integration and certification tests but not the conformance suite, which also was not run. The compile-risk part is false: no exported symbol changes, and only `NewRabbitMQ` is used outside the package (VG confirmed) → **patch** (body text). |
| BH12 | low | `test-results.json`'s round1 note says "the same checks", but round 1 lacked the two certification tidy checks. The README table places the supplementary compat check with the required tidy row → **patch** (README wording). |
| BH1/ECH16 | low | The AC says "base plus the patch", while the tree also contains the lint delta. That delta is authorized by the frozen Lint-finding row and verified byte-identical. The fix is a spec edit → rejected. |
| BH5 | false | The upstream `.golangci.yml` build-tags are `certtests`, `conftests` and `metadata`, not `integration_test`, so the local lint equals CI's. The integration-tag compile also ran go test's vet subset. |
| BH7/VG1/ECH10 | low | `summarize-checks.py` skips missing receipts and has no count floors (VG reproduced this). The committed run has all 14 receipts, and VG verified the counts against the local package. Unlikely in use, and the fix adds guards → rejected (VG's filed disposition was defer). |
| BH8/ECH9 | low | The marker check is case-sensitive. A case-insensitive grep of the title, body and commit for hexalith/administrator/platform/eventstore/qualification/candidate and `/tmp/`/`/home/` finds nothing → rejected. |
| BH9 | low | Local paths in receipts already appear in published Package A artifacts (for example `checks-environment.json`, `*-command.txt`). They are not secrets and match existing practice → rejected. |
| BH13 | low | Round-1 scripts were not preserved. The `lint-fix-dev*` receipts record `cleanTreeBefore: false` and sit in `round-1-reviewed-patch/` → rejected (an intermediate record, honestly labeled). |
| BH14 | maybe-false | `.golangci.yml` enables no formatters, so `gofmt -s` was not checked on the final tree; no local Go toolchain exists to settle it. If true it would be low → rejected; run `gofmt -s -l` in the next check run. |
| ECH4 | false | Production `dial` never returns (nil, nil); only a hypothetical injected test dialer could, and it would fail loudly. |
| ECH8 | low | A `verify-subject.py` crash on a moved main fails loudly; the earlier PASS truthfully records the earlier check → rejected. |
| ECH11 | low | No urlopen/subprocess timeouts; a hang is visible and the run completed → rejected. |
| ECH12 | false | The host has no GOFLAGS/GOPROXY/GOSUMDB/GOPRIVATE environment and no user go env file, so the receipts are unaffected. |
| ECH13 | low | 1 s cancellation budgets; upstream `make test` runs without `-race`. Low flake likelihood, and the fix changes patch tests → rejected. |
| ECH15 | low | The unexported `rabbitMQ` is built only via `NewRabbitMQ` and test helpers, which initialize `channelMutex` → rejected. |
| VG2 | low | `verify-subject.py` requires #4765 in the body; this matters only if the owner drops that reference at approval, and then the rule must change → rejected (handle at the gate). |

### Preparation review round 2

All three layers reported before triage. Subject: `96c3259b7c12a476edd208848153d3cf72a8c4f0`; diff includes the restored logging and preserved historical evidence. Individual verdicts precede grouping.

| ID | Verdict | Evidence and route |
|---|---|---|
| B2-1 | medium | The summarizer records argv without comparing it to the required command manifest. A mislabeled successful command can satisfy a required gate; the reviewer reproduced vet replaced by true. **patch**, grouped with E2-1: require exact command arrays. |
| B2-2 | low | Removing the new logging test events while recomputing log hashes still clears the deliberately retained baseline floors. Actual full-unit and focused-race logs contain the new test and all three subtests, and bind the immutable subject containing them. Reject: a further test-name guard addresses manipulated evidence outside ordinary use and adds guard complexity. |
| B2-3 | medium | Submission preflight trusts saved summary PASS values, so deleting a required receipt afterward is not detected there. **patch**: recompute the offline receipt gates in disposable storage before accepting them, without overwriting original evidence. |
| B2-4 | false | The helper compares current file bytes, but its documented caller must first confirm the approved text/delta hashes (README submission step 3); altered local text would halt before creation. The pending receipt intentionally has approvedTexts null until the explicit yes. No approval is inferred now; preserve the caller check. |
| B2-5 | low | A deliberately supplied different PR with the same head/text could pass the helper. The documented caller uses the just-created PR identity, fixes the target repository, and saves its returned identity. Reject additional identity guards for this unlikely caller misuse. |
| B2-6 | low | The GitHub login observation is from preparation and may become stale before fork. **patch**: directly document a fresh jpiquot identity check immediately before writes. |
| B2-7 | low | The overlapping PR may change between the first preflight and PR creation. **patch**: rerun the same upstream guard immediately before creation and retain the result; reduce this unavoidable external-state race without claiming atomicity. |
| B2-8 | medium | Readback records nothing when the gh command or JSON parsing fails. Those failures can occur after successful creation and must leave durable evidence. **patch**: retain attempted identity, raw output/error and failure status; exercise the failure paths with disposable mocked responses. |
| B2-9 | low | The PR checklist rationale says no documented behavior change although the body describes changed cancellation and subscription effects. **patch**: replace that rationale with the concrete lack of metadata/configuration changes and reference the disclosed effects. |
| B2-10 | low | The logger test uses repeated failures; mixed conclusive/transport error selection already has passing component tests, and the error log formats the exact same local err returned at exhaustion. Reject an additional low-value fixture: it adds setup for unchanged selection behavior. |
| E2-1 | medium | Same demonstrated command-label gap as B2-1: required receipt names do not establish that the required command ran. **patch**, grouped with B2-1; no separate fix. |
| VG2-1 | medium | Pre-verified broken verification: removing go.mod from GUARD_PATHS also removes its generated fixture case, leaving verification green. **patch**: independently specify all five paths and exercise check_upstream against disposable Git changes, including moved shallow-main base retrieval. |

All surviving fixes concern local preparation guards, tests or wording. No change to the approved upstream source behavior, commit, bundle, qualification dispositions or remote-write boundary is required.

## Design Notes

"Partially addresses" keeps #4764 open for the work this PR omits. The #4766 number reference already cross-links, so the PR needs no @mention.

## Verification

**Commands:**
- Held-job checks -- expected: all exit 0; full unit at least 61/192 and focused race at least 680 pass events, with no skips; 0 new lint issues; empty `gofmt -s -l`; no tidy diff.
- `git diff --stat <base> HEAD` -- expected: only `pubsub/rabbitmq` files.
- The preflight, then `gh pr view <n> --json title,body,headRefOid` parsed as JSON -- expected: the approved bytes and the pushed SHA.

## Preparation verification before owner approval

The first four tasks are complete on signed-off upstream subject `96c3259b7c12a476edd208848153d3cf72a8c4f0`. All 14 receipts pass (unit 62/196, focused race 230/720, legacy race 10/10); fresh-clone tree/message verification and disposable preflight/readback/receipt-failure fixtures pass. All implementation jobs exited and cleaned up. See [prepared package](../../../../../docs/implementation/story-4-17-upstream/package-a-pr-2026-11-14/README.md).

The clean-base, lint, restored-logging, overlapping-PR and readback matrix paths have passing checks. Owner decline and partial remote failure remain parent procedures at the explicit approval boundary: the receipt says prepared, not submitted with no remote writes; submission has not occurred. The submission acceptance criterion and final cross-repository records remain pending. The preparation review precedes that required checkpoint.

### Preparation review outcome

All seven surviving review corrections (grouping B2-1/E2-1) are complete: exact command matching; fresh disposable receipt recomputation; durable command/parse failure receipts; fresh identity and pre-create upstream observations in the submission procedure; accurate PR checklist wording; and independent five-path shallow-Git tests. Parent verification passed all 14 receipt checks, 89 procedure assertions and fresh official-clone source/message/text verification. No new finding was deferred. Existing round-1 deferrals and unchanged delivery gates remain.

Approval checkpoint passed: after presentation and explanation, the owner replied “do”. The exact tested commit and texts were submitted without alteration; fork, push and PR creation succeeded, and independent remote readback matched. The bounded submission slice is complete. Both parent stories remain in-progress under the frozen instructions.

## Submitted result

[Upstream PR #4767](https://github.com/dapr/components-contrib/pull/4767) is OPEN at the exact approved head `96c3259b7c12a476edd208848153d3cf72a8c4f0`, tree `055ab8a8a908eacb09828847232c94ed1c74b07f` and sole parent `440b15349565bb15f7a88636477864e5a9f8cc72`. Exact UTF-8 title/body and the signed-off commit message match the approved files. The [submission receipt](../../../../../docs/implementation/story-4-17-upstream/package-a-pr-2026-11-14/submission-receipt.json) retains each successful remote write, fresh jpiquot checks, upstream guards before the first write and PR creation, and actual readback results. The disposable submission job exited 0 and its directory is removed.

Platform intake and sprint comments record the PR and unchanged delivery gates. EventStore contract and existing broker ledger were updated in local commit `dcd373bf382cc5cd88308364a323f29d8194af22`; it is not pushed, and Platform's EventStore gitlink is preserved. A retained exact patch accompanies the receipt so those unpublished record changes remain recoverable. Platform is not pushed. Both parent stories remain in-progress; technical FAIL (20/24), five REJECTED/open guarantees, selection null, production FAIL, Kafka stop rules, custody and the December 13 review remain unchanged. Submission does not establish upstream acceptance, a supported Dapr release, EventStore admission, Builds alignment or Platform qualification.

### [spec-4-17-rabbitmq-package-a-local-contribution.md](../../../archive-v6/spec-4-17-rabbitmq-package-a-local-contribution.md)

- Original build status: done.
- Recorded baseline: 66c8b2bed82213ee4038da525eab5e81e78bbc13.

<frozen-after-approval reason="user explicitly authorized this exact local contribution and work alongside existing edits">

## Intent

Prepare a reviewed local contribution for dapr/components-contrib issue #4764. Preserve RabbitMQ publish errors through the public Publish path and bound cancellation across confirmation, retries, reconnect, locking and network waits, with focused public-boundary tests including concurrent callers. Save a reviewable patch, exact official source identity and useful test evidence outside the disposable checkout.

## Boundaries & Constraints

**Always:** Use official main commit `440b15349565bb15f7a88636477864e5a9f8cc72`. Work in the checkout supplied by the held `run-with-temp` job. Preserve intentional uncommitted documentation and both in-progress parents. Preserve all qualification predicates, existing time bounds, all 24 vectors and uncertain in-flight outcomes. Prepare broker integration work as an unexecuted concrete proposal, distinguishing component tests from Dapr qualification.

**Never:** Package B mandatory/correlated returns, Kafka changes, external comments, PR creation, push, runtime adoption or Platform qualification. Do not turn a timeout into a broker denial or claim bounded absence means permanent absence.

## I/O & Edge-Case Matrix

| Given | When | Then |
|---|---|---|
| ACK or successful retry | Public Publish completes | Success reflects the real outcome |
| NACK and final failure, including retry cancellation | Public Publish returns | Exact `did not receive confirmation of publishing` error survives |
| Broker 403 ACCESS_REFUSED | Publish or reconnect fails | Original error is retained; permanent authorization stops futile retries |
| Cancellation before work or during any wait | Publish terminates | Non-success within budget; no subsequent retry or delayed publication |
| Stalled concurrent holder | Waiting callers expire | Each terminates without killing the holder's unrelated connection |
| Publication already sent | Confirmation is interrupted | Non-success leaves effect uncertain; no inferred rejection or zero effect |

</frozen-after-approval>

## Code Map

- Checkout: `/tmp/hexalith-job.ZK82D9vZ/components-contrib`, held by workspace session until final cleanup. All upstream code edits belong here.
- `pubsub/rabbitmq/rabbitmq.go`: Publish, publishSync, reconnect, dial, confirmationError, reset. Existing retry ceiling 3 and retry delay 2 seconds remain. Reuse the connection-generation guard and existing terminal/retriable errors.
- `pubsub/rabbitmq/rabbitmq_test.go`: in-memory broker and dial seam; existing reconnect/helper tests. `rabbitmq_integration_test.go` has two RLock snapshots requiring mechanical adaptation if lock API changes; do not run broker integration.
- Pinned `github.com/dapr/kit/concurrency/lock.Context` supplies cancellation-aware locking; prefer it over polling or detached worker wrappers. Initialize constructors and test literals consistently.
- Pinned AMQP v1.14.0 `DeferredConfirmation.WaitContext` exists. Its publish context does not interrupt in-flight network I/O; declaration, channel-open, Confirm and graceful Close have no context. Retain raw net.Conn from Config.Dial; cancel by closing that exact transport, not by graceful channel Close or a shared-generation lookup. DialContext plus a cancellation hook must cover TLS/AMQP handshake and channel setup.
- Artifacts: `docs/implementation/story-4-17-upstream/package-a-local-2026-11-14/` under Platform. `checks.py` holds verified Go1.26.10 plus scratch caches in a separate run-with-temp job. Parent runs serialized checks over stdin. Its `checks-environment.json` records toolchain path if an implementation-side check is needed; use run-with-temp for any additional jobs.
- Governing Platform intake and EventStore evidence contract were read; qualification tooling/profiles/configurations remain untouched. `preservation-before.json` binds preexisting documentation and qualification sources.

## Tasks & Acceptance

- [x] `pubsub/rabbitmq/rabbitmq.go` and any narrowly needed internal adapter: implement context-aware acquisition, confirmation and exact-generation transport abort; check context before each broker operation/retry and before installing new state. Stop/join cancellation callbacks before releasing ownership; no detached publishers or background retry jobs.
- [x] Preserve conclusive publish/reconnect failure text on cancellation/exhaustion, successful retry results and native authorization errors. Return cancellation if no conclusive broker failure exists. In-flight network interruption remains uncertain. A canceled handshake can be mapped by AMQP to generic ErrCredentials: prioritize actual cancellation, never relabel it ACCESS_REFUSED.
- [x] `pubsub/rabbitmq/rabbitmq_test.go` and focused new tests: exercise every matrix row at public Publish, including active/passive declaration, confirmation ACK/NACK, write, dial/handshake, confirm setup, retry/reconnect delay, lock contention, canceled-before-start, stale generation and concurrent error isolation. Use synchronization gates and join workers; no broker execution or unsafe private-field tricks. Adapt native channel confirmation through a small internal interface if needed for deterministic tests.
- [x] Platform artifact directory: retain final unified patch including new files, official source/toolchain identities, commands/exit codes/logs, review findings, test coverage mapping and unexecuted integration proposal. Verify patch applicability and original-byte preservation, then finish both held jobs and confirm cleanup.

Acceptance: Given the pinned source plus patch, when focused and full component unit tests and focused race tests run, then they pass with no skips in the new coverage. Given unexecuted broker/Dapr work, when reporting results, then list it as a gap with its concrete later experiment and supported-release gate. Given existing Platform/EventStore qualification state, when preparation ends, then both parents remain in-progress and 20/24 FAIL, five REJECTED/open guarantees, null selection and production FAIL remain.

## Implementation Notes

The detailed user request settles scope and authorization; no additional approval or irreversible action is needed. Existing documentation bytes remain intact. The source checkout started clean on detached HEAD. Parent owns final test evidence and artifact assembly; implementation agent may report tests ready for parent execution.

## Spec Change Log

## Review Triage Log

Round 1 reviewed snapshot: SHA-256 `b207d5780597e5ee806410adfd1786480d215ff6bd74f3e9cca00a4c2356ea27` (canonical hash in retained review-round-1-subject.json). All three independent reports were collected before triage. Findings are graded individually before grouping.

| ID | Verdict | Evidence and route |
|---|---|---|
| BH1 | high | Native reset reproduction failed on 99/100 healthy connections: Abort causes io.ErrClosedPipe from graceful Close, which reset propagates. Patch cleanup error handling and add native recovery/Close regression. |
| BH2 | high | Preserved live-context deadline reproduction returns nil after three failed Publish operations. remember discards context errors even while caller context is live; result receives nil. Patch error retention and exhaustion regression. |
| BH3 | high | Preserved NACK → io.ErrClosedPipe → canceled confirmation repro loses NACK. A generic transport error is incorrectly considered conclusive. Patch definitive-error classification and test. |
| BH4 | medium | Preserved queued shutdown reproduction returns Unavailable after publishSync supplied a terminal error. Publish retries and reconnect overwrites the error. Patch immediate terminal/stopped handling. |
| BH5 | high | Three native AMQP peer reproductions lose server channel.close(403). NotifyClose is not retained; deferred shutdown becomes generic ErrClosed. Patch native outcome preservation and channel/connection-denial tests. |
| BH6 | high | Source maps a genuine false confirmation to ErrClosed whenever channel.IsClosed is later true. A NACK followed immediately by disconnect is a reachable negative-confirmation/close race. Patch with definitive native confirmation evidence; test NACK then close. |
| BH7 | medium | Native tests always enable confirms; default no-confirm success and in-flight write cancellation only use a mock. Add native no-confirm coverage and post-completion cancellation isolation. |
| BH8 | maybe-false | Actual shared-subscription recovery/unacknowledged redelivery remains empirically unknown. It requires the proposed real-broker experiment. Execution is explicitly excluded by the user's intent; record concrete recovery/readback checks in the integration proposal, without claiming them passed. |
| EH1 | high | Independent native 403 repro agrees with BH5; same native outcome-loss root cause. Patch with BH5, retaining original broker text and terminal classification. |
| EH2 | high | On uncanceled exhaustion result chooses failure rather than earlier conclusive NACK; source confirms a later generic failure can replace it. Patch with BH3 and add exhaustion case. |
| VG1 | medium | Preverified coverage gap: all native cancellation tests bypass Init. Add synchronized Init cancellation and cleanup regression. |
| VG2 | medium | Preverified coverage gap: no test contains connection_timeout; deleting SetDeadline would leave caller-cancellation tests green. Add native stalled handshake with URI timeout and live caller. |
| VG3 | high | Independent native denial repro confirms BH5 and missing terminal 403 path. Patch with BH5, preserving its red reproduction. |
| OWN1 | false | Declaration caching records a successfully completed broker declaration. The immediate post-operation context check prevents delayed publication, and aborted-generation reconnect clears the cache. No incorrect broker state or late publication was demonstrated; do not add another declaration helper. |

Surviving changes are direct corrections within the existing Publish/cancellation requirements and internal adapters, plus focused missing coverage. No public API or scope decision changes. Shared-broker execution is excluded by the user and remains a concrete proposal. No source finding requires a new owner decision.


## Verification

Use the held checks.py runner (all build/cache outputs under its TMPDIR): `go test -count=1 -timeout=120s ./pubsub/rabbitmq`; focused `go test -race -count=10` for new Publish tests; `go vet ./pubsub/rabbitmq`; `gofmt -l` on changed Go files; upstream `git diff --check`. Parent verifies final patch reverse/forward applicability and preserved-file hashes offline, without qualification execution.

Implementation checkpoint: public-boundary seam and native net.Pipe protocol-peer tests pass in focused-unit-2. Full suite, repeated race, vet and integration-tag compile-only checks are queued serially. The native peer is a unit fixture, with no RabbitMQ broker or Dapr runtime execution. Patch snapshot is in the held checkout’s `.git/review-package-a.diff`.


Completion — November 14, 2026: final local artifact slice is done; both parent sprint statuses remain in-progress by explicit user instruction. Three independent reviewers verified source/test corrections. The final patch is `ad71546ef66169c02b6b61f926b313c48d5f251e1a52e99c4129a44059dfa3b7`, official source `440b15349565bb15f7a88636477864e5a9f8cc72`. Full component suite passes (61 top-level / 192 with subtests), 68 focused Publish/Init cases pass ten race repetitions, and the corrected legacy fixture passes ten race repetitions. Vet, formatting, integration-tag compilation without execution, forward/reverse apply and preservation checks pass. The last patch correction only initializes the existing reconnect test as open and adds closed-state assertions; production and focused-test source match the reviewed/race-tested candidate. All historical failure logs remain labeled in the artifact report.

Review follow-up: all five preserved blind reproductions pass. Native close notifications preserve observable server causes; real NACKs survive subsequent disconnects. If the SDK has not exposed a cause before cancellation, that outcome stays uncertain; the blocked close-ok notification limit and generic authentication-marker mapping are retained in the unexecuted broker proposal. No source defect remained in targeted follow-up. Shared-subscription recovery, actual RabbitMQ faults, Dapr mapping and persisted readback remain unexecuted integration gaps. Supported delivery, EventStore admission, Builds alignment and separately accepted Platform all-24-vector execution remain gates; this local slice grants no qualification.

Both held run-with-temp jobs exited zero; checkout, toolchain and caches were removed after all workers finished. All 114 recorded preexisting documentation/qualification inputs match, including intentional uncommitted edits. No upstream comment, PR, push, runtime adoption or Platform qualification occurred. The new artifact directory and this spec are the only preparation outputs selected for the workflow's local commit; other working changes and gitlinks are preserved.

### [spec-4-17-preserve-broker-qualification-packets-off-site.md](../../../archive-v6/spec-4-17-preserve-broker-qualification-packets-off-site.md)

- Original build status: done.
- Recorded baseline: 2a1a343c35d58e6368cd4c34288dc3f9c567f8b9.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Four broker packets have only local hard links and expiring GitHub copies. Complete packets are needed while guarantees remain open; the earliest recorded expiry is 2026-12-08T23:05:01Z.

**Approach:** Preserve four untouched ZIPs and their inventory manifest in an accepted existing archive, independently retrieve exact versions, and record per-archive custody outcomes. Resolve destination/protection/roles before execution.

## Boundaries & Constraints

**Always:** Preserve bytes, identities, authority labels and originals. Retain packets while guarantees remain open, then review deletion against policy. Keep Platform 4.17/EventStore 3.21 in-progress, five guarantees REJECTED/open, technical FAIL (20/24), selection null and production FAIL.

**Never:** Repack/overwrite; expose credentials/private contents; change bucket/IAM/lifecycle controls, qualification inputs or assessments; provision storage; dispatch qualification; commit/push. Preservation grants no broker acceptance.

## I/O & Edge-Case Matrix

| State | Behavior | Failure handling |
| --- | --- | --- |
| Five admitted exact files | Conditional writes; independent exact-version retrieval | Per-file outcome |
| Source/private-material/scope failure | No affected upload | Stop, preserve originals |
| Collision/uncertain PUT | No overwrite or automatic retry | Reconcile read-only |
| Incomplete/wrong readback or protection | Custody incomplete | No credit from other files |

**Owner decision (2026-11-14, “apply recommended”):** Admit these four sanitized ZIPs and unchanged manifest to Scaleway `hexalith-recovery-points`, `fr-par`, under fresh `evidence/4-17/<transfer-id>/`. Keep existing 30-day COMPLIANCE/no-expiry evidence settings and Administrator-owned no-deletion hold until guarantees close. Codex acts for the Administrator through the writer reference; a separate read-only agent retrieves through the validator reference. This is separately executed automated verification on a shared host, not independent human accountability or a security boundary. No object legal hold or policy change.

</frozen-after-approval>

## Code Map

- `docs/implementation/story-4-17-packet-custody-preparation-2026-11-14.md`: four identities/hashes/deadlines, acceptance and reproducible inventory procedure. Preserve its historical preparation record.
- `artifacts/story-4-17-custody-staging-2026-11-14/manifest.json`: SHA-256 `ea4b7666ae5b77b3f00b24b6ee32c35c98da6bbe5004ebc24fb5f9c1bfdd183f`; four ZIPs total 7,777,857 bytes, 2,215 entries, 2,059 packet artifacts. Keep local-only/null fields unchanged; create separate receipts.
- `_bmad-output/implementation-artifacts/evidence/epic-4/recovery-destination-setup.md`: historical endpoint, versioning/AES256/retention, lifecycle and access evidence; current recheck required.
- `eng/cluster-management/NEXT-OPERATOR-ACTION.md`: `~/.config/hexalith-recovery/{writer,validator}.env` references. Parse privately as data, never shell-source/print.
- `eng/kubernetes-upgrade/native-node-recovery/publication.py`: conditional PUT/version-bound retrieval pattern. Its encrypted Story 4.0 guards exclude broker ZIPs: never invoke or relax them. Use the existing S3 SDK for this one-off operation.

## Tasks & Acceptance

**Execution:**
- [x] `docs/implementation/story-4-17-custody/plan.md` — bind accepted destination/protection/actual roles, fresh prefix, five source commitments, operations and stop rules. Independently inspect the exact one-off operation before mutation; retain its digest.
- [x] `docs/implementation/story-4-17-custody/preflight.json` — record sanitized current archive/access/protection checks and original inventory/schema/private-material admission. Missing scope, drift or unsafe material blocks PUT; control changes require a separate proposal.
- [x] `artifacts/story-4-17-custody-staging-2026-11-14/` — read five unchanged files through descriptors, verify hashes/stability, upload once each with conditional creation, explicit endpoint/region, verified TLS and no SDK retry. Retain intents and returned versions; uncertainty stops execution.
- [x] `docs/implementation/story-4-17-custody/receipt.json` — accepted independent verifier uses validator-only credentials to download exact versions, checks every digest/entry/packet artifact, safety/private-material exclusions, encryption/retention and manifest. Per archive record identity, original authority, object/version, actual operator/verifier, checks/outcome and completion time. All five must pass before overall acceptance.
- [x] `docs/implementation/story-4-17-packet-custody-preparation-2026-11-14.md`, `docs/implementation/story-4-17-next-candidate-intake.md`, `_bmad-output/initiative-platform/deferred-work.md` — append actual custody results/links; close only demonstrated preservation work. Keep engineering dependencies and parent statuses unchanged.

**Acceptance Criteria:**
- Given accepted scope, when independently retrieved, then all four packets and manifest match full commitments before their respective expiries.
- Given a failed/uncertain operation, when reporting custody, then its archive remains unaccepted with original evidence authority.
- Given preservation, when evaluating Story 4.17, then broker dispositions and staging/Subscription prerequisites remain unchanged.

## Implementation Notes

- The owner approved the recommended plan and execution. This explicitly authorizes the bounded archive writes/readback despite the generic build step's no-remote-operations rule. No other remote mutation is authorized. Parent status is already in-progress; preserve its file unchanged.
- Before any PUT, prepare the one-off script, plan and meaningful offline matrix checks. Send their exact paths/digests to the parent agent and await its independent technical inspection. This is a code-review gate, not another user approval. Retain the inspected script with the sanitized evidence. Do not relax existing recovery helper guards.
- Dispatch a separate read-only verifier only after upload; it must retrieve exact returned versions with validator credentials, preserve download evidence and report checks independently. Never expose credential values, signed URLs, raw SDK errors or private archive contents in tool output. Record sanitized errors; uncertain PUTs receive read-only reconciliation only.

## Spec Change Log

## Review Triage Log

| Finding | Verdict / route | Evidence and disposition |
| --- | --- | --- |
| B1 missing directory fsync | medium / patch | File contents are flushed, but new marker directory entries are not. Preserve executed bytes, then flush the containing directory in the retained tooling. Conditional creation and verified stored versions remain intact. |
| B2 verifier controls cannot rerun safely | medium / patch | The standalone matrix exclusively writes its historical report and exits 1 on rerun. Add a local-only rerun route with a fresh report, preserving the original script/report hashes. |
| B3 failed-receipt retry framework | low / reject | This is an explicitly one-off verifier; refusing an existing receipt preserves evidence. The successful accepted transfer needs no retry framework or accepted-attempt selector. Document fresh read-only reassessment without replacing historical receipts. |
| B4 pre-PUT failure lacks terminal record | medium / patch | A credential/source/protection exception after the start marker occurs outside the PUT incident handler. Retain a sanitized pre-PUT failure record; no new transfer attempt is authorized. |
| B5 manifest exclusion scan omitted | low / patch | The fifth object's metadata/digest are verified, but its raw bytes are not passed through the bounded private-material scan. Inspect those exact bytes separately and retain the result without modifying the uploaded manifest. |
| B6 exact object ACL not observed | medium / patch | Bucket ACL/policy were checked, but object-version ACLs were not requested. Perform validator-only exact-version ACL GETs and retain a supplemental admission result; change no grant. |
| B7 upload-result uncertainty could be accepted | false / reject | The sole producer writes upload-results.json only after all five returned-version records succeed; any uncertain PUT raises first and writes no aggregate. Fixed keys/hashes and independent bytes/protection checks also bind actual custody. The claimed failed aggregate is not emitted by the caller. |
| B8 artifact-hash negative stops at count | medium / patch | The synthetic packet-artifact case has an empty map with expected count one, so it reaches count refusal rather than digest refusal. Add a correct-sized wrong-digest case in supplemental checks. |
| B9 exhaustive nested-archive negative matrix | low / reject | Current inputs are five immutable commitments; real nested public charts were fully inspected, and byte drift is refused. A broad generic archive-validator matrix adds disproportionate work to this one packet set; retain the bounded-scan limitation. |
| B10 hold follow-up guidance | low / patch | Owner and indefinite operational hold are recorded, but a concise read-only follow-up before initial lock expiry is useful. Document the owner/checkpoint and fresh-record procedure; schedule no automation and change no policy. |
| E1 S3 redirect bypasses normal retry limit | medium / patch | Independent offline transport returned 301 then 200 and observed two sends despite total_max_attempts=1. Add a guard before a second PUT send and a regression control. Retain exact executed source and qualify historical request-count claims; never replay the completed transfer. |
| E2 missing directory fsync | medium / patch | Same demonstrated journal durability gap as B1; retain this finding separately and apply the same directory-flush correction. |
| V1 failed protection not tested through receipt | medium / patch | Pre-verified mutation probe removed the readback-success gate while all 25 controls still passed; a bad-protection download then received an accepted receipt. Original code is correct. Add an offline retrieval-to-receipt failure test that requires exit 1 and keeps that archive and overall custody unaccepted. |

## Verification

- Run the preparation document's inventory procedure on local and independently downloaded files: four ZIPs, 2,215 entries, 2,059 artifact hashes; verify manifest digest separately.
- Compare version-bound HEAD/GET/retention and receipts with accepted policy. ETags/local readback cannot substitute.
- Check local links, `git diff --check`, unchanged parent statuses/qualification inputs. No behavioral broker tests apply.


## Implementation Record

- Completed bounded preservation at **2026-11-14T01:14:47.503827Z**, before all four original expiries. All four untouched ZIPs plus unchanged manifest are accepted in the [per-file receipt](../../../../../docs/implementation/story-4-17-custody/receipt.json).
- Retained the exact [plan](../../../../../docs/implementation/story-4-17-custody/plan.md), [one-off operation](../../../../../docs/implementation/story-4-17-custody/transfer_once.py), [independent pre-write inspection](../../../../../docs/implementation/story-4-17-custody/inspection.json), [current preflight](../../../../../docs/implementation/story-4-17-custody/preflight.json), per-file intents/returned versions and [upload results](../../../../../docs/implementation/story-4-17-custody/upload-results.json). Exactly five conditional PUTs returned versions; no collision, uncertainty, retry or additional remote mutation occurred.
- Writer executor `/root/preserve_packets_impl` acted for the Administrator through the accepted writer reference. Separate `/root/custody_verifier` used only the validator reference for exact-version HEAD/GET/retention and full independent downloads. Shared-host execution provides no independent human accountability or security boundary; effective IAM/API-key identity bindings remain historical/reference bindings, with current bucket-policy controls observed.
- Verification: [17 offline transfer checks](../../../../../docs/implementation/story-4-17-custody/offline-checks.json) and [25 verifier controls](../../../../../docs/implementation/story-4-17-custody/verifier-negative-checks.json) PASS; literal preparation inventory procedure PASS both locally and on independent downloads; four ZIP commitments, 2,215 entries, 2,059 packet artifact hashes and separate unchanged manifest digest PASS. Bounded safety/private-material checks and version-bound AES256/30-day COMPLIANCE/no-expiry evidence protection PASS.
- Administrator retains the no-deletion hold while guarantees are open, then reviews deletion against policy; no object legal hold or controls changed. Original bytes, hard links, identities, authority labels and original manifest local-only/null fields remain intact. Historical preparation/intake/deferred records were updated append-only, closing only demonstrated preservation.
- [Protected-input verification](../../../../../docs/implementation/story-4-17-custody/unchanged-inputs.json) confirms parent status/qualification inputs and guarded Story 4.0 helper unchanged. Platform 4.17/EventStore 3.21 remain in-progress; five guarantees REJECTED/open, technical FAIL (20/24), selection null, production FAIL. Engineering, staging and Subscription prerequisites remain open. No qualification, commit or push occurred.

- Post-review preservation: exact executed upload source is retained as [transfer_once.executed.py](../../../../../docs/implementation/story-4-17-custody/transfer_once.executed.py), SHA-256 `19cb51fdf00db95a1d25080c7d88cc0997a1640e6ca693e2b9b6697f22be0c11`. Local hardening does not authorize or replay any upload; original inspection, preflight, test reports and custody receipt remain historical evidence.

## Review completion

- All three workflow review layers returned; all 13 findings were triaged individually. Ten finding rows were corrected (B1/E2 share the journal root cause), two low-value expansions rejected and one caller-unreachable claim refuted. No work was newly deferred.
- Parent independently confirmed the pinned SDK redirect behavior offline, inspected the local hardening diff and reran 17 transfer controls, 25 original verifier controls through fresh reports and seven supplemental controls: **49/49 PASS**. The literal inventory procedure also passed against independent downloads after corrections. [Final checks](../../../../../docs/implementation/story-4-17-custody/post-review-checks.json) preserve evidence hashes and actual results.
- B5's manifest scan passed. B6's version-specific ACL API was denied; unchanged five-version inventories bracketed five owner-only current-object ACL observations. [Supplement](../../../../../docs/implementation/story-4-17-custody/acl-current-version-checks.json) records current privacy by inference, not a successful version-bound ACL response or continuous guarantee. No grant changed.
- Exact executed upload source, original inspection/plan/reports and accepted custody receipt remain unchanged. New transfer hardening is unexecuted and has no new execution approval. [Review notes](../../../../../docs/implementation/story-4-17-custody/post-review-verification.md) correct historical HTTP-send/durability claims and document the Administrator checkpoint.
- Only this preservation spec is done. The approved frozen constraints override generic finish instructions to move the parent story to review or create a local commit: both parents/status files remain unchanged and no Git mutation is performed.

### [spec-4-17-apply-broker-remediation-recommendations.md](../../../archive-v6/spec-4-17-apply-broker-remediation-recommendations.md)

- Original build status: done.
- Recorded baseline: 44756d1db8a38ac305cbb5247ae9cd52985b1d76.

<frozen-after-approval reason="human-owned intent — apply recommended offline work, preserving original qualification constraints">

## Intent

**Problem:** The owner approved the offline evidence criteria and then requested application of the pragmatic recommendations. The original packets remain in temporary storage, Kafka has unresolved feasibility/correlation dependencies, and RabbitMQ needs two concrete upstream work packages rather than another configuration-only attempt.

**Approach:** Prepare the exact original packets for preservation in a local staging folder with one complete checksum/inventory record, search existing handoffs for an accepted off-site archive, and make the remaining transfer requirement explicit if none is identified. Complete a bounded Kafka source investigation and prepare the smallest supported rotation-observation candidate with clear stop conditions. Prepare two issue-ready local RabbitMQ work packages, deduplicated against upstream work: publish-error propagation for pressure/rotation, and mandatory publishing with correlated returns. Update both owning handoffs with actual results, dependencies and the next useful execution question.

Keep both parent stories in-progress, all five historical guarantees REJECTED/open, technical qualification FAIL (20/24), null broker selection and FAIL production eligibility. Preserve all 24 vectors and existing predicates, source locks, runtime/tool pins and historical evidence. Work on main and preserve concurrent work. Do not run infrastructure or qualification, post issues/messages, provision storage, change credentials, stage/commit/push or select a broker. Local staging is not accepted off-site custody. Actual fault/instrumentation implementation remains conditional on the supported mechanism and demonstrable joins; do not invent them.

</frozen-after-approval>

## Implementation Notes

- Route: a bounded, reversible preparation/staging slice with no new runtime interface and no intent choice needed to make the authorized package reviewable. The existing story changes are this conversation's work; the explicit continuation/preservation instruction permits proceeding with that dirty tree. The missing custody destination is an external dependency, not a value to invent or a reason to stop independent offline work. The explicit parent-status constraint overrides the generic final transition to review; repository guidance reserves Git mutations for explicit requirements.
- Both local/remote main heads remain Platform `44756d1db8a38ac305cbb5247ae9cd52985b1d76` and EventStore `5f4db84502c7c54b316dd9429dccd12ae881e759`. Use the root-declared EventStore checkout. The separate sibling remains on divergent main `486fd9f1a22f78a22b052375009866a8e6239a99` with concurrent tenant-boundary/FrontComposer work; do not touch it.
- Reuse the existing producer/verifier/profile, immutable assessments, evidence contract, intake and four digest-bound original ZIPs. Source investigation is delegated read-only under the build workflow. A complete source/logging candidate can be documented even if implementation remains blocked by request correlation.
- Footprint: this slice spec; Platform custody preparation document and local inventory summary; EventStore Kafka work package and two RabbitMQ upstream drafts; additive updates to existing owning intake/parent/evidence contract and deferred entries. The ZIPs and full per-entry inventory stay in the already ignored `artifacts/` staging folder, without changing ignore rules. No EventStore evidence directory or qualification input is modified.
- Archive search: Story 4.13 remains backlog; referenced D2 resource-resolution and PG2 feasibility records identify no accepted independent archive in their inspected scope. Their findings do not prove global nonexistence. Prefer a real existing off-site archive when its actual location/access is supplied; do not adopt unrelated proposed custody services or provision a new platform for four ZIPs.
- Verification: compare every staged ZIP with its retained digest and original inventory, validate each packet manifest with its own schema/authority label, and obtain independent read-only verification of the local staging. Run the retained 94-input offline audit, check protected bytes/frozen requirements/parent statuses/main heads/indexes, new links and whitespace, and review only this slice's changes. Do not rerun behavioral tests for documentation/staging or claim a remedy/custody transfer from these checks.
- Prepared `docs/implementation/story-4-17-packet-custody-preparation-2026-11-14.md`, ignored staging directory `artifacts/story-4-17-custody-staging-2026-11-14/` and one full manifest (SHA-256 `ea4b7666ae5b77b3f00b24b6ee32c35c98da6bbe5004ebc24fb5f9c1bfdd183f`). Four archive commitments and each original packet schema/hash map match. An independent reviewer verified 2,215 entry paths/sizes/hashes and 2,059 packet artifact hashes with no failures; original authority labels and null off-site fields remain.
- The filesystem filled during a later documentation patch (`df -h . /tmp`: zero available). The newly created custody-preparation document was emptied by the failed write. Recovered only this task's duplicate ZIP allocations by replacing the staged copies with hard links to the already verified original cache files; both original and staged paths/bytes remain. Restored the new document from its intended content. Subsequent full content/link/whitespace/inventory checks pass. Staging now explicitly describes shared inodes and a single failure domain; it is not an independent copy or accepted off-site custody. No concurrent files or caches were removed.
- Prepared EventStore `docs/implementation/story-3-21-kafka-bounded-investigation.md`: completed pressure source review applies its stop condition; exact upstream question is ready but unsent. Dynamic broker loggers are a supported minimal observation candidate, with exact source proof and prospective producer/verifier/capture changes. Actual publisher/socket, HTTP-ID/Produce and audit/request joins remain unresolved; no correlation implementation or replacement fault is invented.
- Prepared EventStore `docs/implementation/story-3-21-rabbitmq-upstream-work-packages.md`: two local drafts with reproduction recipes, implementation targets and unchanged acceptance criteria. Fresh upstream check shows no complete supported release. Existing closed #4697 includes the unresolved mandatory/return half; package B is a follow-up rather than a new discovery. Neither draft was posted and no upstream delivery receipt is inferred.
- Added dated application sections to both owning handoffs and the EventStore parent, plus additive ledger fields. Retention holds while guarantees remain open, followed by policy review. Actual off-site archive/allocation/access and operator/verifier bindings remain external inputs. No infrastructure, source/profile/runtime-pin changes or qualification execution occurred.
- Initial post-implementation checks pass: the exact retained Bash audit verifies all 94 locked inputs, frozen requirements, original assessments/outcomes/authority and both parent statuses. Twenty-one local links across the new/current handoffs resolve; all are nonempty with clean whitespace. Both published main HEADs, empty indexes and sprint-status bytes remain unchanged. Final staged hard links retain all four digests, 2,215 entries and 2,059 packet artifact hashes; byte-level checks do not grant custody or qualification acceptance. Blind document review is running; no behavioral tests are applicable to this preparation slice.
- Blind review returned seven findings. All were checked against the governing contract and current source, then corrected within the existing preparation footprint. The custody inventory/packet-map procedure is now reproducible in the preparation document and passes when executed from the staging directory. Three RabbitMQ recipe blocks pass `bash -n` only; no broker, sidecar, HTTP, policy or user command was executed. A post-recovery independent staging reread is requested to verify the final hard-linked files.

- Final verification after all seven corrections: the exact retained offline Bash audit passes all 94 inputs, protected/candidate bytes, frozen requirements, original 24-vector/20/4/five-historical outcomes, identities, authority and parent statuses. The preparation document's exact byte-check procedure passes four ZIP commitments, 2,215 entries and 2,059 packet artifacts. All 21 local links resolve and final documents are nonempty/whitespace-clean. The three RabbitMQ recipe blocks pass syntax-only `bash -n`; no contained command was executed. Both local/remote main heads, empty indexes and byte-identical sprint-status files remain unchanged. One sibling file evolved independently during the work; no operation wrote to that checkout. No behavioral tests, infrastructure, qualification, external issue posting, source/profile/pin changes, broker choice, commit or push occurred.
- Post-recovery independent reviewer reread all staged files: PASS with zero failures, original archive commitments and schema 2/2/3/3 maps intact, 2,215 entries and 2,059 artifact hashes matched. Every staged ZIP shares device/inode with its corresponding original cache file and has two hard links, matching the documented limitation. Original labels and false/null off-site custody fields remain. This preparation slice is complete; actual off-site transfer still requires the real archive location/allocation/access and operator/verifier bindings, and all engineering/qualification dependencies remain explicit.

## Review Triage Log

| Finding | Verdict / route | Evidence and correction |
| --- | --- | --- |
| R1 retry timers omit lock/exchange/connection waits | medium / patch | The pinned `publishSync` takes blocking `channelMutex` before exchange declaration. Added bounded lock/declaration/connection requirements and concurrent-waiter deadline cases to package A. |
| R2 correlated return can still time out during retries | medium / patch | Mandatory/return handling alone does not bound the public Publish retry path. Package B now requires the returned failure to reach the unchanged HTTP status/budget, with error classification proven through Dapr. |
| R3 reproductions depend on reconstructing fixture details | medium / patch | Added immutable component/subscription inputs, exact relevant metadata/queue/policy and copyable policy/HTTP/binding recipes with fresh-owned-fixture preconditions. These commands remain unexecuted. |
| R4 cold-generation question omitted from prospective work | low / patch | Added the retained cold-old-generation control to Kafka's scenario/test map and RabbitMQ rotation criteria; its separately admitted observation cannot replace the live-old-session HTTP predicate. |
| R5 transfer omits explicit private-material exclusion | medium / patch | Custody acceptance now repeats original safety/private-material checks per archive and requires destination permission; hash equality does not grant transfer acceptance. |
| R6 combined receipt could hide a missing archive | medium / patch | A single receipt is allowed only with each archive's identity/digest/authority/object/version, verification/private-material/acceptance outcomes and completion time. |
| R7 independent verification procedure/result not reproducible | medium / patch | Named the local reviewer and retained result in the preparation document; added a stdlib-only executable byte/inventory/packet-map check with explicit scope limits and ran it successfully after recovery. |

### [spec-4-17-offline-broker-remediation-successor.md](../../../archive-v6/spec-4-17-offline-broker-remediation-successor.md)

- Original build status: done.
- Recorded baseline: 44756d1db8a38ac305cbb5247ae9cd52985b1d76.

<frozen-after-approval reason="human-owned intent — offline remediation assessment requested on main">

## Intent

**Problem:** The published reconciliation and intake identify unresolved Kafka pressure feasibility, historical Kafka rotation causality and supported RabbitMQ delivery. They do not yet specify the minimum adjudication evidence, implementation dependencies and acceptance criteria for an owner to decide the successor. Candidate-02's full packet also lacks an accepted durable custody destination before expiry.

**Approach:** Extend the Platform intake and EventStore's owning handoff with a concrete offline successor proposal, using exact primary upstream revisions. Separate demonstrated source behavior and verified packet results from proposed remedies and future evidence. Define the custody decision and the specific owner decisions needed before implementation or execution.

Work on main in both owning repositories and preserve concurrent work. Preserve parent Platform 4.17 and EventStore 3.21 as in-progress, all five historical guarantees REJECTED/open, technical qualification FAIL (20/24), selected broker null and production eligibility FAIL. Preserve all 24 vectors and existing predicates. Do not dispatch qualification, run infrastructure, change runtime pins, implement faults or select a broker.

</frozen-after-approval>

## Implementation Notes

- Scope facts: the authorized deliverable is documentation, with no unresolved choice needed to produce the assessment and no irreversible action. Owner decisions are the assessment's output, not assumptions to implement. Use the one-shot route; the explicit parent-status constraint overrides the generic final transition to review. Do not commit, stage or publish; repository guidance reserves those mutations for explicit task requirements.
- Initial read-only Git checks: Platform local/remote main both `44756d1db8a38ac305cbb5247ae9cd52985b1d76`; its root-declared EventStore checkout local/remote main both `5f4db84502c7c54b316dd9429dccd12ae881e759`, both clean. The separate `/home/administrator/projects/hexalith/eventstore` main is `486fd9f1a22f78a22b052375009866a8e6239a99`, divergent from remote and with concurrent tenant-boundary changes. Leave that checkout untouched; edit the baseline-matching owning EventStore checkout under Platform. No branch, fetch, merge or gitlink change is needed.
- Read the published parent reconciliation, original attempt/vector JSON, Platform next-candidate intake, deferred custody entry, unchanged verifier and producer, bounded Platform configuration schema, relevant repository guidance and Epic 4 planning context. Execution identities remain Platform `4d66ff5584e4f62239551bb02311649334171a84`, EventStore `495dd24943031ec75e2822c6168ada3c8b9fdb82`, configuration SHA-256 `b8601e3a6d4e8460d039573ca2f7e1728e52aa67e61fc0710d74cab5d072580b`.
- Planned footprint: extend `docs/implementation/story-4-17-next-candidate-intake.md`; add EventStore `docs/implementation/story-3-21-broker-remediation-evidence-contract.md`; update EventStore parent `spec-3-21-production-dapr-runtime-pin-and-durable-broker-qualification.md` and its existing deferred remediation entry; append a decision clarification to Platform's existing custody entry. This slice spec records implementation and review; no sprint-status value needs editing.
- EventStore owns the successor fault/evidence contract and result evaluation; upstream owns component fixes, Builds owns accepted runtime/tool alignment, and Platform owns custody/configuration/execution. The current verifier additionally demands the exact byte-rate-quota command, so replacing a fault needs producer and evidence-contract changes even while rejection semantics remain unchanged. No replacement is implemented.
- Primary-source investigation is delegated read-only under the build workflow: Kafka quota feasibility and RabbitMQ supported release/publish-path status. No reviewer or researcher may run infrastructure or change files. Stock Kafka audit logging is a possible supported observation input, but its current message lacks publication and connection identifiers; adequate correlation is a dependency to establish, not a delivered instrument.
- Validation plan: run the documented stdlib-only offline reconciliation audit after making its immutable-link comparison independent of the evolving intake; check all 94 locked inputs, original assessments, frozen parent requirements, full denominator, unchanged source/profile/workflow bytes and parent statuses. Check local links, exact artifact metadata, changed-file whitespace, unchanged Git heads/index and sibling preservation. Review the document diff with a separate blind reviewer. Record actual results here; documentation checks provide no new qualification credit.
- Implemented the planned handoff footprint. The supported Kafka rejecting mechanism remains unresolved, including the separate `validate_observations` quota-receipt dependency. Rotation instrumentation additionally needs explicit admission of any changed logging/configuration/capture inputs; the existing stock audit line cannot establish the required join by itself. Supported RabbitMQ release delivery remains absent. Independent diagnostic workstreams may predict FAIL without waiting for every remedy; no execution is accepted.
- The custody decision now records each archive's expiry, supported by read-only run-artifact APIs: historical packets `13638347236` / `13638293057` expire `2026-12-08T23:05:01Z` / `2026-12-08T23:08:16Z`; diagnostic-only candidate-01 `13995674927` expires `2026-12-13T00:11:32Z`; candidate-02 `14018214306` expires `2026-12-13T07:40:43Z`. All were unexpired with the retained digests. Candidate-02's temporary original ZIP digest, 544 safe entries and 520 internal manifest artifact hashes matched; no download, transfer or durable custody receipt was created by these checks.
- First verification passed the exact Bash audit block retained in the EventStore parent (extracted and executed with `bash -eu`, including `PYTHONOPTIMIZE=2`): all 94 locked inputs, protected/candidate bytes, frozen intent/tasks/acceptance, 24 vectors/20 PASS/4 FAIL/five historical guarantees, execution/configuration identities, authority, parent statuses and immutable published evidence links. The initial all-links scan encountered seven unchanged historical missing-evidence targets; comparison with published Git objects confirms no newly broken local links. Both empty indexes, both published local/remote main heads and sprint-status bytes remain unchanged. The sibling's six concurrent dirty files matched their observed hashes, and no commands mutated that checkout.
- Blind document review returned seven findings; each was checked against source or artifact metadata and corrected below. No further review layer or behavioral tests apply to this documentation-only assessment. Final verification is recorded after the corrections; neither document review nor offline admission is broker qualification.
- Final verification after all review corrections: exact retained parent Bash audit exit 0 with all 94 inputs, protected source/pins, frozen requirements, original 24-vector/20/4/five-historical assessments, execution identities, authority and statuses passing. Local-link comparison: 22 valid links, zero newly missing targets, seven unchanged historical missing-evidence targets. Documentation allowlists, new-document whitespace, both repositories' `git diff --check`, unchanged main HEADs/empty indexes and byte-identical sprint-status files pass. Read-only remote checks still return the two published baselines. The sibling now has one independently evolving file relative to the initial snapshot; no writes, checkout, staging, merge or tests occurred there. No assessment transfer, infrastructure, qualification, pin change, broker selection, commit or push was performed. This documentation slice is done; both parent stories remain in-progress and every required outcome remains unchanged.

- Owner follow-through: the subsequent user message “approve” accepts the offline work/evidence scope and RabbitMQ/per-archive preservation requirements. Recorded approval in both owning handoffs and the EventStore parent; exact supported mechanism/instrumentation inputs, custody destination/terms/operator/verifier and execution subject are still absent. The separately inspected EventStore sibling continues independently and remains untouched. A bounded recheck of the two historical failure ZIPs and candidate-02 matched their retained digests but found no stock principal/request audit markers in the scanned non-source packet text; causality remains unadjudicable on the available evidence, with no guarantee closure. Asked only for the missing custody information, not for approval already given. No runtime/source/predicate or execution change was made.

- Approval follow-through validation: the exact retained offline Bash audit again exits 0 with all 94 inputs, original assessments, frozen requirements, identities, authority and parent statuses unchanged. Both main HEADs, empty indexes and sprint-status bytes are unchanged; both repositories pass changed-line whitespace and the owning handoff links resolve. Approval recording changes documents only. The custody information request remains pending and no dependent transfer/execution action occurred.

## Review Triage Log

| Finding | Verdict / route | Evidence and correction |
| --- | --- | --- |
| R1 wrong quota-check function name | low / patch | Source defines the check in `validate_observations`, not `validate_diagnostics`; corrected both handoffs. |
| R2 successor note creates an orphan ledger item | low / patch | Removed the new list marker and attached the new field to the existing EventStore remediation entry. |
| R3 historical expiry precedes candidate-02 | medium / patch | Independently queried all three run-artifact listings; recorded December 8 historical deadlines and candidate-01's earlier December 13 deadline in handoffs/ledgers. |
| R4 custody counts incorrectly generalize across packets | medium / patch | Each preserved archive now uses its own digest/inventory/manifest/schema/authority label. Candidate-02 alone has the verified 544/520 counts; invalid-integrity labels are preserved. |
| R5 rotation observation admission omitted | medium / patch | The parser and verifier reconstruct bounded exact inputs. Added the producer/profile/configuration/capture admission dependency for any new logging or request-correlation observations; no ad hoc configuration is proposed. |
| R6 cancellation/readback conditions underspecified | medium / patch | Restated the distinct paused-broker synthetic-599 cancellation request, measured bound at most ten seconds, pressure request timeouts and ten-second readback window; rotation retains its five-second HTTP timeout, three-second stale window and zero stale effects. No predicate changed. |
| R7 completed checks/review not recorded | low / patch | Added actual verification/review results to this slice spec; final checks below cover the corrected successor documents rather than relying on the prior reconciliation receipt. |

### [spec-4-17-select-and-qualify-the-durable-production-broker.md](../../../archive-v6/spec-4-17-select-and-qualify-the-durable-production-broker.md)

- Original build status: done.
- Recorded baseline: e5460573be3a16e50d0728bb42942514fc07ff1f.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Story 4.17 requires a qualified durable hosted broker. Candidate-02 supplies an independently verified 20/24 baseline, but four vectors fail and the historical Kafka rotation failure remains unadjudicated. No eligible broker is selected.

**Approach:** Resolve owner decisions before specifying a successor candidate. Reuse the existing qualification/composition model and exact evidence identities; retain selection and staging prerequisites.

## Boundaries & Constraints

**Always:** Preserve all 24 vectors, predicates, historical packets and five REJECTED/open dispositions until adjudication. EventStore 3.21 owns assertions/evaluation; Platform owns configuration/execution; Builds owns runtime/tool alignment. Separate integrity, technical results and authority. Authenticated Architecture/Platform AD-26 records and the profile inventory govern selection.

**Never:** Infer authority from passing subsets, count timeouts as rejection, copy the harness/renderer, select Redis pub/sub, or claim staging from Docker. No new dispatch, private runtime, exception or cluster mutation decision is supplied. The previous attempt is consumed.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Behavior | Error Handling |
| --- | --- | --- | --- |
| Existing candidate | Verified candidate-02 packet | 20 PASS / 4 FAIL; five historical guarantees remain open | Technical FAIL; null selection |
| Configuration-only retry | Same admitted tuning surface | Identify unreachable failure mechanisms | Do not dispatch another unchanged experiment |
| New candidate | Accepted owner delivery and exact identities | Validate explicit lock/configuration and independent verification | Drift or missing evidence blocks admission |
| Missing hosted prerequisites | Unaccepted 4.14–4.16 or AD-26/profile inputs | Retain parent in-progress | No staging or production claim |

## Decisions — 2026-11-13

The user selected all three recommended routes:

- Preserve the Kafka pressure guarantee; investigate a genuinely rejecting pressure fault for EventStore 3.21. Report infeasibility or missing evidence rather than weakening the rule.
- Perform offline causal analysis of historical Kafka rotation failure versus candidate-02's verified PASS. No repeat or closure is authorized by that choice.
- Preserve RabbitMQ requirements; prepare an exact dependency intake and await supported component/runtime fixes. No exception is requested.

This accepted continuation produces an offline analysis and cross-owner intake. Full Story 4.17 selection, staging and production acceptance remain separate and in-progress.

</frozen-after-approval>

## Implementation Notes

- Route facts: all three intent choices resolved by the user's “recommended”; no irreversible effects; four documentation/tracking files plus the refreshed epic context, with no new callable interface. Follow the one-shot path for this bounded slice.
- Write `docs/implementation/story-4-17-next-candidate-intake.md`: compare retained rotation observations and exact source behavior, assess pressure-fault feasibility against primary Kafka sources, identify RabbitMQ supported-delivery requirements and explicit closure controls, and record exact evidence/source references and residual uncertainty. Do not turn unknown facts into new policy decisions.
- Reuse candidate-02's hosted report and linked assessment, the prior packet diagnosis and November 10 dispositions. EventStore tools `qualify-dapr-brokers.py`, `dapr_broker_qualification.py` and retained public identities define the accepted faults/predicates. Read them; do not edit the harness, locks or gitlinks.
- Reconcile the intake and verified candidate-02 outcome into `_bmad-output/initiative-platform/archive-v6/epics.md` Story 4.17; append a continuation comment in `_bmad-output/initiative-platform/archive-v6/sprint-status.yaml`, preserving parent in-progress, five open REJECTED guarantees, null selection and production FAIL. Preserve concurrent changes.
- Existing Subscription rendering in `PlatformDaprBindings`, `PlatformHostedPublishing` and the retained chart needs no duplicate implementation. Live foundation/secrets acceptance and 4.16 remain missing; Story 4.9 owns the profile inventory.
- Validate retained assessment identities and source references; check local links, exact canonical revisions, changed-line whitespace and unchanged acceptance criteria/status values. No new behavioral tests for this documentation-only change. Complete the one-shot review and close only this bounded slice.
- Implemented the intake and parent planning/tracking reconciliation. Kafka source inspection found no demonstrated replacement fault satisfying the unchanged Produce rejection predicate. RabbitMQ's unreleased lower-level NACK fix leaves retry/cancellation and reconnect propagation requiring qualification.
- Recovered four existing artifact ZIPs into temporary storage, verified their identities and inspected entries before extraction. Equal rotation blocks/predicates and receipt/readback comparisons rule out a simple longer-wait explanation: historical failures waited about 18 s after the events deny, later passes about 12.5 s. Principal/authorizer causality remains unproved; candidate-01 stays diagnostic-only.
- Focused offline checks passed: assessment counts/statuses, original candidate JSON hash, four ZIP hashes, receipt indexes/timing/readback, equal archived rotation blocks and attribution predicates, local links and changed-file whitespace. No broker, lock, workflow, dependency, accepted predicate or historical assessment changed.
- The explicit accepted slice preserves parent 4.17 in-progress. This overrides the one-shot helper's generic final transition to review; only this slice spec can finish. Concurrent staged work and submodule edits belong to other sessions and are excluded from this change.
- Blind review completed with seven findings; all were checked and corrected, none deferred. Restored binding epic constraints from the current epics; clarified diagnostic admission versus qualification; retained sanitized source timestamps and an unambiguous `Run.scenario` hash recipe in the report.
- Final method-scoped verification corrected the initially ambiguous hash, which selected `Run.reconcile`. AST selection of `Run.scenario` confirms the 4,238-byte rotation branch is identical across all four archives at SHA-256 `4e021674fcc83ce239cc0974abd1bf4f085b1f736e58f717214a4029b3de6613`.
- Commit preflight: authoritative local commitlint 21.2.4 passed `./node_modules/.bin/commitlint --edit /tmp/platform417-rotation-research-ffwiny5v/commit-message.txt` with exit 0 for `docs(broker): prepare the next qualification intake`. Only the five owned files are eligible for this local commit; no push.

## Review Triage Log

| Finding | Verdict / route | Checked evidence and correction |
| --- | --- | --- |
| B1 external CAS and mutation fencing omitted | medium / patch | Current epics AR-20 and attempt-lock contract retain external storage and epoch checks. Restored both in the refreshed context; generic serialization was insufficient guidance for later implementation. |
| B2 environment-layer ordering/authority omitted | medium / patch | AR-23/32 require baseline/candidate union, separate forward-only attempt and no environment writes by application deploy identity. Restored those boundaries and explicit object tiers. |
| B3 executor allowlists/OIDC omitted | medium / patch | AR-28 and Story 4.20 retain job admission, credential issuance and host isolation. Restored controls rather than allowing future executor implementation to infer them. |
| B4 capture-lag dependency omitted | medium / patch | Story 4.9 fixes the bound consumed by staging identity export. Restored its dependency on Story 4.19 in the context. |
| B5 interface restriction/readiness deadline omitted | medium / patch | Hosted-interface rules and Story 4.22 retain declared public surfaces and ten-minute readiness. Restored both, including unsigned/failed-evidence refusal. |
| B6 diagnostic readiness contradicted | medium / patch | The report allowed expected failures but then made unresolved guarantees stop readiness generally. Distinguished supported-input diagnostic admission from remedy availability and qualification claims; no future run is authorized. |
| B7 comparison retention/hash recipe incomplete | medium / patch | Temporary artifacts can expire; the original hash selected `Run.reconcile`. Added durable sanitized source timestamps/ACL comparison commitment; AST-selected and rehashed `Run.scenario` with exact branch bounds and original bytes. Archive hashes remain separate from qualification authority. |

### [spec-4-17-reconcile-candidate-01-startup-evidence.md](../../../archive-v6/spec-4-17-reconcile-candidate-01-startup-evidence.md)

- Original build status: done.
- Recorded baseline: d5928c8b106e1da4179e55dbe8390912b02a7e44.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

Reconcile run 43097161643 attempt 1 against its original execution/verifier receipts and the later retained investigations. Establish only what evidence supports about the zero-job startup failure; correct a demonstrated Platform defect if one exists. Record exact commands, results and canonical revisions. Prepare one concrete further non-promoting candidate-01 execution without dispatching or borrowing consumed acceptance.

Preserve all existing receipts, candidate-01 configuration, EventStore source pin, qualification profile, runtime and dependency pins, all 24 vectors and the five historical REJECTED guarantees. Keep current-checkout drift and later packet/verifier defects separate from startup failure. Story 4.17 and EventStore 3.21 remain in-progress, selected broker null, production eligibility FAIL. No push, tag, dispatch, rerun, cancellation or lock refresh is authorized.

</frozen-after-approval>

## Implementation Notes

- Small evidence/documentation continuation; no intent gap or irreversible operation. Original worktree has unrelated Story 2.10 changes and a newer EventStore checkout; use a clean detached worktree at the canonical baseline and integrate only new files. Do not touch sprint status or gitlinks.
- Reuse retained evidence under `evidence/4-17/candidate-01-{hosted,startup-investigation,hosted-attempt-2,packet-diagnosis}` and the original workflow/tests. Add `candidate-01-startup-reconciliation/` for read-only observations, exact local command receipts, manifest and one fresh proposal; add a linked implementation report. Existing evidence stays byte-identical.
- Evidence supports provider disruption with queued-ref deletion unresolved; exact root cause remains unknown and no Platform code defect is demonstrated. The later attempt allocated with identical workflow bytes, so a deterministic workflow rejection is unsupported. Current EventStore checkout and the separately proposed candidate-02 changes cannot repair or explain a pre-allocation failure.
- Later candidate-01 execution 2 already consumed acceptance. Fresh workflow inventory also shows candidate-02 executing independently: record its source separately and require idle status at any future acceptance. Proposed execution 3 reuses the existing immutable source tag; no input/pin changes. Worker identity can only be observed after dispatch: require a new exclusive VM bound to NEW_RUN_ID/candidate-01/1 and its local socket/daemon; no allocation is claimed now.
- Verify original manifests and source hashes, run existing 53 workflow controls and actionlint, validate all 91 pinned inputs in an isolated EventStore archive, and enumerate current-checkout hash drift read-only. Do not claim that another unchanged capture fixes the known pinned-verifier refusal.

- Implemented only additive records and the continuation report. The independently compiled Epic 4 context was loaded for planning, then its generated change was discarded to keep unrelated files intact. No product code correction was demonstrated. The first local audit stopped when shared EventStore HEAD moved; its receipt and script are retained. A collector path error was likewise retained before the successful isolated audit.
- Verification: 155 historical manifest commitments match; all original execution identities match; original owner admission passes 91 inputs; archived session-start source has four exact original-profile drifts. Existing controls pass 53/53; actionlint 1.7.12 has no findings. Reviewed collector audit records 27 subprocesses and enforces identities/refusal shape; an existing-output probe fails without altering output bytes. The earlier 16-check audit remains retained.
- The single configured review layer, Blind Hunter, returned ten findings, all patched and checked. No additional review layer was configured and no finding was deferred. Explicit user constraints override moving the parent story to review: Platform 4.17, EventStore 3.21 and all selection/eligibility states remain unchanged.

## Review Triage Log

| Finding | Verdict / route | Evidence and correction |
| --- | --- | --- |
| R1 collector overwrites retained output | medium / patch | Existing destination was accepted. Require an explicit fresh output directory; negative probe returns FileExistsError with all prior hashes unchanged. |
| R2 configuration not bound before admission | medium / patch | Earlier audit recorded the working-tree hash only. Reviewed audit reads original JSON from the exact Git source, asserts its known SHA-256 and baseline byte equality, then admits those extracted bytes. |
| R3 workflow equality not enforced | medium / patch | Boolean was only recorded. Assert equality before applying baseline-control results to execution workflow bytes. |
| R4 arbitrary exit 1 accepted for drift | medium / patch | Earlier collector accepted any nonzero refusal. Assert all four expected paths, actual mismatches, 91 inputs, 24 vectors and exact refusal text. |
| R5 unrecorded Git subprocesses | medium / patch | Earlier ledger omitted identity/extraction reads. Every subprocess in the reviewed collector uses timestamped command receipts; report distinguishes earlier selected-check ledger. |
| R6 projected ruleset omits target | medium / patch | Fresh reviewed API observation retains target=tag, and proposal explicitly requires it with all-tag scope and no bypass. |
| R7 insufficient request timing | low / patch | Earlier snapshot has document time only. Retain it as such; add fresh per-call start/end UTC observations and per-subprocess timing without inventing old call times. |
| R8 new-run discovery ambiguous | medium / patch | Add pre-dispatch inventory, unique new run matching all identities/time, retained run URL, 30-minute discovery bound and ambiguity stop without retry. |
| R9 queued run could be orphaned | medium / patch | Accepted operator retains read-only tracking and retrieval through terminal, including late allocation; require accepted monitoring handoff if session ends. |
| R10 archive inspection lacks refusal rule | medium / patch | Explicitly refuse before extraction for unsafe/duplicate/colliding/link/special/encrypted/CRC-invalid/private members; retain unextracted bytes and rejection receipt; no credit. |

### [spec-4-17-investigate-broker-candidate-01-startup-failure.md](../../../archive-v6/spec-4-17-investigate-broker-candidate-01-startup-failure.md)

- Original build status: done.
- Recorded baseline: 0c97b496f3d9a4fc9a82c656ff1c159fba54325c.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The single authorized hosted attempt for broker candidate 01, GitHub run `43097161643` attempt 1 at `94001fad925fdf7fa03a90b507b8f8e19074f9e3`, ended `startup_failure` with zero jobs, zero artifacts and 0/24 observed vectors. Its root cause is unrecorded, and no further hosted attempt can be decided on without a diagnosis.

**Approach:** Use the retained receipts and read-only GitHub diagnostics to classify the failure as a workflow defect, a provider failure or an unresolved cause. Fix only demonstrated repository defects, verified by focused offline checks. Retain the new diagnostics as committed evidence. Prepare, without executing it, a concrete proposal for one further hosted attempt covering exact source, inputs, worker requirements and expected verification.

Do not dispatch, rerun or cancel any workflow run; the previous single-attempt authorization is consumed. Preserve the original attempt's records and the exact candidate, configuration and source identities. Platform 4.17 and EventStore 3.21 stay in-progress, all five rejected guarantees stay REJECTED, broker selection stays null and production eligibility stays FAIL. Record commands, results, full source revisions, remaining uncertainty and the next owner decision.

</frozen-after-approval>

## Implementation Notes

- Investigation findings (all GitHub calls were `GET`, user `gh` login; scratch copies under the session scratchpad):
  - Run `43097161643` is unchanged: attempt 1 only, `previous_attempt_url` null, `startup_failure`, `run_duration_ms` 266000, `billable` empty. It has 0 jobs (`filter=all`), 0 artifacts and logs return HTTP 404. It is the only run of workflow `415133929` (state `active`) and the repository's only `startup_failure`.
  - Provider window: six repository push runs (tuple-ci and catalog-builder, heads `94001fad`, `488723fd`, `fce6fd57`) created 20:32:49Z–20:44:07Z are still `queued` with zero jobs. The retained queued-run observation lists 6 of 6; an earlier ad-hoc query's `total_count` of 7 was not reproduced and is not retained. Runs created from 20:54:28Z were allocated (first job 20:58:05Z) using the same action pins. Catalog-builder's `cancel-in-progress` concurrency group did not cancel its orphaned queued runs. githubstatus incident `dvy0t3mvh1lg` (critical: Actions degraded availability) was posted at 20:48:12Z, mitigated at 21:07:24Z, and its backlog fully processed by 21:21:32Z. A minor Webhooks incident `1h2wbly1y72t` ran 20:22–20:26Z.
  - Newly observed confounder: the repository activity API shows `branch_creation` of `refs/heads/chore/broker-candidate-01-hosted-94001fad` at 20:37:25Z and its `branch_deletion` at **20:39:42Z** by the repository owner account. That was while the run was queued, 2m12s before its terminal update. The prior receipts do not record this deletion. Platform is a submodule of 15 local superprojects, and concurrent agent sessions were syncing them at 20:39Z. The committed `/pushall` skill prunes any remote branch whose tip is an ancestor of main, and `94001fad` is one. A bounded search of local Codex/Claude logs did not identify the deleting process.
  - No workflow defect demonstrated. The workflow blob is `9130ed4243e3961326e984e8fd22e49b70695aa4` at both `94001fad` and baseline. Actions policy is `allowed_actions: all` with `sha_pinning_required: false`. The same checkout/upload-artifact SHAs ran in catalog-builder at 20:54Z. `ubuntu-24.04` is a standard hosted label. The annotation is the generic service error, not a validation message. Validation failures terminate immediately rather than after 4m26s queued.
  - Classification: provider failure, with an unresolved exact mechanism. The ref deletion during a provider-delayed queue is a possible contributor. It is neither excluded nor proven.
- Proposal basis: tag ruleset `24657570` makes every tag non-updatable and non-deletable with no bypass. Ruleset `24657217` restricts non-`v*` tag creation to owner bypass. No workflow triggers on tags. Main's EventStore gitlink is now `bb9e2b51fc8a609181077eba2ae900bcbe40745a`, so main cannot be the source.
- Decisions: no repository code changes (no demonstrated defect). Do not modify `/pushall` (its causality is unproven and it is outside this scope). Retain the new diagnostics in a separate evidence directory with its own manifest, and leave the original attempt's evidence bytes unchanged. Add forward pointers to the existing reports without rewriting the dated content.
- Sprint sync to `in-progress`: no-op; 4.17 was already `in-progress`.
- Files added:
  - `docs/implementation/story-4-17-broker-candidate-01-startup-investigation.md`: the report.
  - `_bmad-output/implementation-artifacts/evidence/4-17/candidate-01-startup-investigation/`: 20 files, 131,956 bytes, plus `file-manifest.json`. It holds the 47 read-only receipts in `commands.json` (request IDs and raw-body digests), the run, workflow-inventory, runs-window, cross-repository, ref-lifecycle, policy, trigger-survey and provider-status snapshots, the offline outputs, `source-identities.json`, `local-log-search.json`, `classification.json`, `next-attempt-proposal.json`, the collector and `verify-manifest.py`.
  - The collector is retained in the evidence directory as `collect_startup_evidence.py`. It issues GET requests only and replaces logins and user ids with role labels.
- Files appended without rewriting dated content: the hosted report (later-investigation section), the CI handoff (pointer), `../../../archive-v6/sprint-status.yaml` (comment and `last_updated`), `epics.md` (4.17 note) and `../../../deferred-work.md` (update on the open diagnosis entry, which stays open). `../../../archive-v6/epic-4-context.md` was regenerated by step 1 because `epics.md` was newer.
- Checks:
  - `node --test tests/source-release/broker-candidate-workflow.test.mjs`: 53/53, exit 0. This used the baseline test file against the identical workflow bytes.
  - actionlint 1.7.12 on the baseline and the `94001fad` workflow bytes: exit 0, no findings. shellcheck and pyflakes integrations were not installed.
  - Candidate SHA-256 unchanged.
  - Original hosted manifest: 79/79 commitments, 151,443 bytes.
  - `git diff --check` clean; 38/38 local links resolve.
  - EventStore sprint-status `3-21` is still `in-progress` (read only).
- Surprise: the dispatch branch deletion. Because it is a confounder rather than a demonstrated defect, it is recorded rather than fixed. Changing `/pushall` stays a separate owner decision.
- Review patches:
  - The collector was re-run with pagination; the earlier single page had silently missed the 20:32:47Z main push.
  - Added the cross-repository and trigger-survey records, the ref-deletion leads, `verify-manifest.py`, and real timestamps and argv.
  - The confounder is reworded as one of four differences.
  - Added the queue-timeout, ruleset-recheck and governs rules to the proposal; the report is aligned to the JSON.
  - The login and scratch path are removed from this spec.
  - Restored the dropped AR-32 tiers, skipped-check, broker-disposition, Rancher and intake/export ordering rules in `../../../archive-v6/epic-4-context.md`.
  - Added three deferred-work entries.
- Final checks:
  - New manifest: 20/20 commitments, 131,956 bytes.
  - Original manifest: 79/79, 151,443 bytes.
  - All JSON parses; 44/44 local links resolve; `git diff --check` is clean.
- Sprint sync to `review` was skipped: the frozen intent keeps Platform 4.17 `in-progress`, as in the previous 4.17 slice.

## Review Triage Log

Blind Hunter (one layer; no layers skipped) returned 17 findings. Each was checked against the files and against GitHub GET results.

| # | Finding | Verdict | Evidence and route |
| --- | --- | --- | --- |
| 1 | Confounder called the "only observed difference" | medium | It also differs in event type, the `ubuntu-24.04` label, and being a first run of a new workflow. Patched: listed as one of four differences. |
| 2 | Activity timeline incomplete | medium | Confirmed: the unpaginated 100-event page stopped at 20:32:49Z and missed the 20:32:47Z main push to 94001fad. Patched: paginated query, 251 events, completeness flag. |
| 3 | Deleting-process leads skipped | medium | `delete_branch_on_merge` true explains only the PR-head deletion. Pull requests with the dispatch branch as head: 0. Audit log: 404. Security log: no API. Patched into the lifecycle and log-search records. |
| 4 | Provider window lacks start and cross-repo check | medium | Confirmed gap. Added 43 stuck runs across six repositories (20:29:41Z–20:52:47Z) and the earlier completed bounds. Patched. |
| 5 | Validation-timing claim unsourced; CLI hint unaddressed | medium | Real. Patched: the claim moved to uncertainty and the hint is assessed explicitly. |
| 6 | No rule for a run that stays queued | medium | Real, given that 43 runs never left queued. Patched: 30-minute queue timeout, cancellation needs authorization, the run consumes the attempt. |
| 7 | No ruleset/tag re-check; no trigger receipt | medium | Real. Patched: go/no-go checks the rulesets before and after and tag non-existence; `workflow-trigger-survey.json` retained. |
| 8 | Report and JSON disagree | low | Real. Patched: JSON governs, report aligned, SCRATCH path matched. |
| 9 | Login and local path in spec | medium | Real: the public repo uses role labels. Patched. |
| 10 | Collector not retained; no request IDs or digests | medium | Real. Patched: collector retained; receipts carry `X-GitHub-Request-Id` and raw-body SHA-256. |
| 11 | Placeholder argv; rounded timestamps | low | Real. Patched: real verifier argv, actual timestamps, manifest and proposal timestamped. |
| 12 | 53/53 unqualified | low | Real: the baseline test file was used. Patched wording in offline-checks, report, ledger and spec. |
| 13 | Follow-ups untracked | medium | Real. Deferred: three new `../../../deferred-work.md` entries (/pushall prune hazard, orphaned queued runs, GitHub Support and RCA). |
| 14 | "Do not block" unsupported | low | The broker workflow has no concurrency group or `workflow_run` dependency. Patched wording; missing sibling CI results folded into the orphaned-runs entry. |
| 15 | Epic context drops AR-32 tier content | medium | Confirmed against `epics.md:448-449`. Caused by this run's regeneration. Patched. |
| 16 | Epic context drops dependency rules | medium | Confirmed: intake (4.8), Rancher non-blocking and export-before-publication. Patched. |
| 17 | Epic context drops skipped-check and broker-disposition rules | medium | Confirmed against `epics.md:99` and the prior cache. Patched. |

### [spec-4-17-run-and-assess-the-first-hosted-broker-candidate.md](../../../archive-v6/spec-4-17-run-and-assess-the-first-hosted-broker-candidate.md)

- Original build status: done.
- Recorded baseline: 13aa784958dd634196c540713b3513e67af458ed.

<frozen-after-approval reason="human-owned intent — user chose main publication and one hosted execution">

## Intent

**Problem:** Candidate 01 and its manual workflow are implemented, but unpublished. No hosted result exists; all five historical guarantees remain REJECTED.

**Approach:** Publish the existing candidate through the owner's chosen route, execute the fixed hosted workflow once, retain its evidence and independently assess the resulting packet. Produce a truthful first-stage result even when execution fails.

**Decision (2026-11-11):** The user answered "main" to the explicit publication/execution choices: publish the current main history, including the existing Story 2.8 commit, then execute the hosted candidate once. Preserve any independently published remote history through ordinary forward integration; do not force-push or bypass repository rules. This grants the specific remote publication and live dispatch authorization withheld by the prior implementation-only slice.

## Boundaries & Constraints

**Always:** Preserve candidate SHA-256 `472bae6b4fc77448c96aa066c41469e689d50d0b98dcbea103333d06524208dc`, EventStore `02a4d3b2c9fedd18ea2da4d754ab4b68f7e29213`, explicit `runtime-lock-1.19.1-platform-config-v1.json`, both brokers and all 24 vectors. Record the full actual execution revision separately from the JSON's declared, unauthenticated provenance. Recheck remote divergence and publication rules before mutation. Publication must place the workflow on the default branch and may trigger existing tuple/catalog CI and automatic source tag/GitHub release after their gates pass. Keep capture, integrity, technical qualification, production authority, cleanup and artifact delivery separate. Preserve both parent stories in-progress.

**Never:** Publish or dispatch before explicit approval; force-push or bypass repository rules; run infrastructure locally; change candidate, harness, locks or nested submodules; silently include unrelated changes; retry automatically; select a broker, grant an exception, or claim staging/production/Subscription acceptance. Unexpected publication divergence or required implementation changes return for assessment.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Behavior |
| --- | --- | --- |
| Publication ready | Approved scope and unchanged remote | Publish reviewed source through permitted controls; record exact revision |
| Publication blocked | Changed remote, unavailable gitlink, permission or rule refusal | Stop before dispatch; retain sanitized reason |
| Completed experiment | One run at published revision | Retain run/job identities, artifacts and separate actual exits |
| Technical rejection | Capture or technical failure | Retain all observed vectors; do not promote integrity to technical success |
| Interrupted or missing evidence | Cancellation, timeout, absent artifact or cleanup proof | Record incomplete; do not retry or invent results |
| Unexpected authority | Verifier success or unexpected failure | Preserve actual output; grant no production authority |

</frozen-after-approval>

## Code Map

- `.github/workflows/broker-candidate-qualification.yml`: reuse unchanged; manual Ubuntu 24.04 job, 40-minute bound, exact allocation/input guards and independent evaluations.
- `docs/implementation/story-4-17-broker-candidate-01{.json,.md,-ci.md}`: original input, admission provenance, dispatch/download commands and evidence limitations.
- Candidate commits `15926cac7ffe7bb91926617a586f34262beb0665` and `13aa784958dd634196c540713b3513e67af458ed`: existing reviewable implementation; intervening Story 2.8 is outside focused publication.
- `.github/workflows/{tuple-ci,catalog-builder,source-release}.yml`: existing publication side effects and independent source-release gates; do not weaken them to publish.
- EventStore `tools/validate-dapr-broker-qualification.py`: run three modes on retained packet, each with the separate original `--platform-config`; use pinned source unchanged.
- `tests/source-release/broker-candidate-workflow.test.mjs`: existing executable matrix controls; no new runner or test framework.

## Tasks & Acceptance

**Execution:**
- [x] Existing candidate files above — publish only approved history, validate authored Git/PR messages with pinned commitlint and verify remote gitlink availability. Record actual source/run binding; never infer publication from local refs.
- [x] `.github/workflows/broker-candidate-qualification.yml` — dispatch once at the approved published source; monitor terminal outcome and download its named artifact into a fresh destination before expiry. Record failure without unauthorized reruns.
- [x] `_bmad-output/implementation-artifacts/evidence/4-17/candidate-01-hosted/` — retain sanitized run/artifact metadata, exact downloaded bytes/digests, verifier argv/exits and per-vector assessment. Keep downloaded artifacts outside existing source inventory; inspect archive paths before extraction and use the independently supplied original for verification. No raw credential/private-transcript publication.
- [x] `docs/implementation/story-4-17-broker-candidate-01-hosted.md` — report actual results, full source identities, evidence links and remaining failures. Update current CI handoff and narrowly scoped tracking notes without rewriting dated dispositions.
- [x] `_bmad-output/implementation-artifacts/{sprint-status.yaml,deferred-work.md}` and planning `epics.md` — record bounded outcome and unresolved next work; preserve parent statuses and original acceptance criteria.

**Acceptance Criteria:**
- Given an approved route, when publication and dispatch complete, then evidence identifies the actual source and exactly one hosted attempt.
- Given any matrix outcome, when assessed, then actual independent exits, vector coverage and cleanup limitations determine the report; missing evidence stays incomplete.
- Given this slice completes, when tracking is inspected, then broker selection remains null and broader diagnosis, staging and production acceptance remain open.

## Implementation Notes

- The explicit user choice supplies both publication-route approval and approval to continue this scoped spec; no duplicate confirmation is required. This specific authorization overrides the generic Step 3 no-remote-operations default for the named publication and single dispatch only.
- Remote main advanced independently to `09946e760b56a7a6ab9675503f2b018d33d45f2c` (Keycloak workload binding, 12 additive paths) after the initial observation at `b4b4eda9120e89a52afe6576f46bb7706860f3d1`. Inspect integration and rules before publication. Preserve its existing content; it is already published, outside this implementation's ownership. The original baseline remains unchanged. Current uncommitted files are this spec and the workflow-generated epic context only.
- Parent sprint story and epic already remain in-progress; synchronization is a no-op. Preserve their eventual parent statuses after this bounded slice.
- Published the approved three-commit history through required review PR [#40](https://github.com/Hexalith/Hexalith.Platform/pull/40), at review head `9a829a40718311da3eeb20a9f4e9ba9bc2eea41b`. Root main remains unchanged. Main ruleset 24657106 requires one approving review and code-owner review; no review is present, so default-branch integration and the single authorized dispatch remain pending. No bypass was used.
- A second independent remote advance to `3ad2f29ae50858ba665499568623b557725b9d93` conflicted only in additive `.gitattributes` blocks. Assessment authorized preserving both verbatim through ordinary forward integration; all independent source/test bytes and protected experiment bytes are unchanged. PR is now mergeable, with review required. Automatic tuple CI also reports historical-lane failures in the retained snapshot; no CI code was changed.
- Parent verification checked all 52 evidence-file size/hash commitments (100,154 bytes), the original candidate digest, the final 82/82 source-release test receipt, null run/verifier identities and unchanged parent sprint values. Local status report, tracking and evidence remain uncommitted and outside the published review branch. No hosted packet exists; execution and artifact-assessment tasks remain incomplete. Keep this spec in-progress and resume after the external review/integration gate; do not advance to final review/completion or consume another execution approval.
- Resume after the user's "approve": GitHub now reports PR #40 merged externally at `2026-11-11T20:32:48Z`, merge commit and current default main `94001fad925fdf7fa03a90b507b8f8e19074f9e3`. The review API still returns an empty list; record the observed external merge without inventing review or bypass evidence and do not repeat the merge. The latest 50 repository runs contain no candidate workflow. Proceed with the already approved single dispatch after exact published-source checks. Root checkout now has unrelated modified submodules (Builds, EventStore, Folders, FrontComposer, McpCli, Memories, Parties); preserve them and use an isolated pinned source for verifier work. Do not stage, commit or repin those changes.
- During preflight, independently published main `488723fd7efbccbab3bccdae3be4ad79b05a4994` repinned EventStore. Assessment authorized the reversible source branch `chore/broker-candidate-01-hosted-94001fad` at the already reviewed/published merge, preserving newer main. The one accepted attempt is [43097161643](https://github.com/Hexalith/Hexalith.Platform/actions/runs/43097161643), attempt 1, actual head `94001fad925fdf7fa03a90b507b8f8e19074f9e3`.
- The bounded attempt finished as `startup_failure` before any job allocation. GitHub's diagnostic reports an unexpected error and request `4ed78a69-de10-11f1-8d56-5705d8f2f5ff`; root cause is unconfirmed. Zero jobs/check runs/artifacts and 0/24 observed vectors are retained. No capture or verifier ran, all actual argv/exits remain null, and no cleanup or delivery proof exists. Completed task checkboxes denote recording this expected failure branch, not obtaining a packet or completed qualification assessment. Packet download/verification is unavailable, so none was fabricated or attempted against missing evidence. No retry occurred.
- Parent independently verified all 78 manifest commitments (148,241 bytes), source-tree equality to the 82/82 tested reviewed source, unchanged candidate bytes and all missing-evidence distinctions. Parent stories stay in-progress, selection null and production eligibility FAIL. The consumed single-attempt slice can now undergo review; any later execution requires a new owner decision.

- Review scope follows this slice's owned report, tracking, context and evidence paths. Independently committed Keycloak/current-owner code and newer submodule gitlinks arrived after the preserved baseline; they are excluded from this slice's review/commit and remain untouched. The complete baseline diff is retained separately at `/tmp/platform-4-17-hosted-review-143nz1qk.diff`; the scoped review diff contains every owned tracked and untracked change.

## Spec Change Log

## Review Triage Log

All three independent layers completed before triage. Verification-gap returned no findings. Every finding below was checked against the retained bytes and source diff; no result authorizes another run or changes the observed startup failure.

| Finding | Verdict | Evidence and route |
| --- | --- | --- |
| BH1 archived manifest lost its base | medium | 47 original paths are absent under the relocated directory; archive-first/parent fallback verifies the original commitments. Patch: document and provide repeatable verification of that preserved base without changing original evidence bytes. |
| BH2 archived report links broken | medium | The copied report retains eight links relative to docs/implementation. Patch navigation to the correct historical snapshots and shared immutable receipts. |
| BH3 empty inventories lack query identity | medium | Jobs, check-runs and pending-deployment JSON contain no repository/run/suite endpoint or successful-query receipt. Patch: bind each negative observation to its actual successful query. |
| BH4 current-named PR snapshot is stale | medium | Top-level pull-request.json still says OPEN/REVIEW_REQUIRED while external publication is observed merged. Patch: label historical snapshot and superseding receipt or retain a fresh current observation, preserving the prior bytes in the archive. |
| BH5 cached suite acceptance constraints omitted | medium | Generated cache omits explicit empty-suite/unmapped-flow refusal and missing-recovery-hook unqualification. Defer with the other generated agent-context omissions; no experiment code or current result depends on the omitted staging gates. |
| BH6 cached Kubernetes prerequisites omitted | medium | Current cache compresses named signed off-node restore proofs and fresh etcd prerequisite into unnamed per-hop gates. Defer generated agent-context correction. |
| BH7 cached exposure proof/OIDC constraints omitted | medium | Current cache omits external closure probes and preserving public OIDC. Defer generated agent-context correction. |
| BH8 cached ownership enforcement omitted | medium | Tier descriptions omit exactly-one-tier, denial of higher-tier application writes and environment union-of-records application. Defer generated agent-context correction. |
| BH9 cached executor boundaries omitted | medium | Cache omits takeover fencing and synthetic-token/verification-endpoint-only sandbox access. Defer generated agent-context correction. |
| BH10 cached staging identity boundaries omitted | medium | Cache omits surface-class clients, synthetic admin/cross-tenant exclusions and staging denial of Keycloak backup/restore. Defer generated agent-context correction. |
| EC1 archived report links broken | medium | Same verified relocation defect as BH2. Patch together while retaining all historical versus current distinctions. |

The cache findings share a lossy context-compilation cause and follow the workflow's explicit deferral route for agent-context edits. The generated cache was independently committed during this run and remains outside the current report-only corrections. Existing broker inputs, guards and full denominator remain unchanged.

Review completion: patched all five evidence/navigation findings (BH1–BH4 and EC1) with the implementation agent. Preserved the original historical manifest, documented its archive-first base, repaired all eight historical links, bound empty inventories to successful HTTP 200 GETs, and labeled the superseded PR snapshot. Parent verification also made the documented archive verifier independent of inherited Python optimization. Final verification passed all 79 current commitments (151,443 bytes), all 52 original archived commitments, 26 local links, query identities/statuses, the single-attempt/null-result invariants and whitespace. The new archival verifier passed with inherited PYTHONOPTIMIZE=2. Existing 82/82 controls apply to the byte-identical execution source; no source code changed or broad tests were repeated. Six cache findings were grouped into one explicit deferred agent-context correction.

Completion is scoped to the single attempt and its truthful infrastructure-failure report. Parent sprint synchronization to review is intentionally skipped because the approved frozen constraints preserve Platform 4.17 and EventStore 3.21 in-progress. Packet/verifier, cleanup and artifact-delivery assessment remain incomplete, all five historical rejections remain, and no additional attempt is authorized. No report push is performed by completion.

Controller commit-message preflight: pinned @commitlint/cli 21.2.4 accepted the exact full message in `/tmp/platform-4-17-hosted-commit-1eomegs3.txt`, exit 0, zero problems/warnings. Commit scope includes only reviewed report, evidence, spec and tracking paths; independently committed code and gitlinks are excluded.

## Verification

- `npm run test:source-release`: 82/82 passed during planning, including 53 executable broker controls; no live services.
- Recheck exact candidate digest, clean pinned EventStore source and reviewed publication diff before remote operations.
- Execute all three independent verifier modes after artifact retrieval; preserve nonzero outcomes. Production authority remains FAIL.
- `git diff --check`; inspect links, retained hashes and unchanged parent statuses.

### [spec-4-17-execute-the-first-platform-broker-candidate.md](../../../archive-v6/spec-4-17-execute-the-first-platform-broker-candidate.md)

- Original build status: done.
- Recorded baseline: 15926cac7ffe7bb91926617a586f34262beb0665.

<frozen-after-approval reason="human-owned intent — user selected recommended manual CI implementation; dispatch pending">

## Intent

**Problem:** Candidate 01 passed offline admission but Platform has no hosted workflow accepting it. Five historical guarantees remain REJECTED; no exclusive local worker is allocated.

**Decision:** On 2026-11-11 the user said "apply recommended" after comparison of local execution and a small manual hosted workflow. Implement the recommended workflow and verify it offline. This approves implementation only; publication and live dispatch remain pending.

**Approach:** Add one manual Platform workflow/job invoking the pinned EventStore producer/verifier on a fresh standard Ubuntu VM. Bind the worker to real job/daemon identity and retain separate outcomes and sanitized evidence.

## Boundaries & Constraints

**Always:** Original candidate SHA-256 `472bae6b4fc77448c96aa066c41469e689d50d0b98dcbea103333d06524208dc`, clean EventStore revision `02a4d3b2c9fedd18ea2da4d754ab4b68f7e29213`, explicit `runtime-lock-1.19.1-platform-config-v1.json`, both brokers/all 24 vectors. Use `ubuntu-24.04`, read-only repository permissions, existing SHA-pinned actions and verified isolated tools. Record actual Platform revision, runner image, allocation and command identities. Supply original configuration independently to every verifier. Preserve both parent statuses.

**Never:** Dispatch, push, commit, publish, run Docker/infrastructure locally, modify candidate/harness/locks/gitlinks, initialize nested submodules, add automatic triggers/schedules or a runner framework, select a broker, grant exceptions or claim live/staging/production qualification. Allocation creation is permitted only within the future verified hosted VM job. Missing evidence stays incomplete.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Behavior |
| --- | --- | --- |
| Intended run | Hosted Linux x64 VM, exact inputs, fresh paths | Bind real allocation; invoke both brokers with explicit profile/configuration |
| Unready | Wrong runner/revision/hash, dirty EventStore, reused destination | Fail before installation/producer; retain diagnostics |
| Technical rejection | Nonzero producer/technical exit | Still evaluate independently; retain statuses; final job fails |
| Broken evidence | Missing/invalid packet or verifier failure | Diagnostics retained; no integrity/qualification credit |
| Bounded success | Capture/integrity/technical succeed; authority rejects production | Technical success separately; production FAIL; null selection |
| Setup/cancellation | Earlier step fails or execution interrupted | Summary/upload attempted independently; absent statuses/cleanup incomplete |

</frozen-after-approval>

## Code Map

- `docs/implementation/story-4-17-broker-candidate-01.{md,json}`: preserve original input/handoff.
- `references/Hexalith.EventStore/.github/workflows/dapr-broker-qualification.yml`: allocation/tools/capture/verifier/upload pattern; lacks Platform input.
- EventStore `deploy/dapr/qualification/README.md:77,217` and `tools/{qualify-dapr-brokers.py,validate-dapr-broker-qualification.py}`: allocation, schema-3 evidence, producer/cleanup/verifier; consume unchanged.
- `.github/workflows/tuple-ci.yml`: existing action SHA pins and runtime-path patterns. Initialize only root EventStore without recursion.
- `tests/source-release/fixture-workflow.test.mjs`: js-yaml parsing and real shell tests. New `*.test.mjs` here is automatically included by `npm run test:source-release` and existing CI.
- `_bmad-output/initiative-platform/archive-v6/epics.md:2412` and implementation-artifacts `deferred-work.md:1926`: outstanding parent criteria and missing execution acceptance.

## Tasks & Acceptance

**Execution:**
- [x] `.github/workflows/broker-candidate-qualification.yml` — add one manual job without arbitrary input/command support. Bootstrap evidence before fallible setup; validate sources/hash/clean tree, supported runner/runtime and fresh paths. Bind actual local socket/daemon/run allocation inside the hosted job; install pinned tools. Invoke existing producer and all three verifier modes, preserving raw exit codes/transcripts outside packet inventory. Summarize and upload sanitized artifacts independently on failure. Expected authority rejection cannot mask other failures; skipped steps stay incomplete. Original JSON remains outside packet. Preserve cleanup receipts; cancellation/upload cannot guarantee complete evidence.
- [x] `tests/source-release/broker-candidate-workflow.test.mjs` — parse real YAML and execute its blocks using disposable fixtures/fake commands. Cover every matrix row, guards before installer/producer, status aggregation, independent evaluations, artifact conditions and complete invocation pairing. Reuse js-yaml; stub external boundaries, not workflow logic. No live services/new dependency.
- [x] `docs/implementation/story-4-17-broker-candidate-01-ci.md` — document manual invocation after publication/authorization, fixed inputs, expected failures, separate verdicts, artifact download/retention and cleanup/cancellation limitations. State no live run occurred and no general Platform runner/tool acceptance is established.
- [x] `_bmad-output/initiative-platform/archive-v6/epics.md` — add owner-accepted bounded candidate CI implementation/ownership note under 4.17, preserving selection/staging/Subscription criteria. Separate planning scope, unexecuted workflow and future results.
- [x] `_bmad-output/implementation-artifacts/{sprint-status.yaml,deferred-work.md}` — reference prepared CI and outstanding publication/dispatch/results. Preserve parent `in-progress`; keep broader diagnosis, staging and broker selection open.

**Acceptance Criteria:**
- Given the definition, when executed in future, then only manual dispatch starts its single hosted job with read-only repository permissions and exact inputs.
- Given offline controls, when run, then every matrix row passes without live services and nonzero capture cannot skip independent evaluations.
- Given failures/skips, when reporting, then separate actual statuses and incomplete evidence grant no success, with summary/upload independently attempted.
- Given completed implementation, when tracking updates, then no execution, broker selection, staging or production acceptance is claimed.

## Implementation Notes

Controller completion follows the explicitly invoked bmad-build Step 5 local-commit instruction; the implementation handoff's no-commit restriction kept Git recording with the controller. Publication and live dispatch remain unauthorized. Parent status synchronization to review is intentionally skipped: this completed slice preserves Platform 4.17 in-progress because selection, staging and Subscription acceptance remain outstanding.

Implemented the six deliverable files. Diff audit includes new files and preserves baseline, original candidate/handoff, EventStore source/gitlink and both parent statuses. Offline verification: 41 workflow controls, 70 source-release controls, actionlint, Bash syntax, whitespace, links and real pinned parser/profile admission (91 inputs) passed. No live execution or remote operation occurred. Each matrix row has executable offline coverage; cancellation checks model incomplete status reporting and do not claim real hosted cancellation proof.

The user's explicit selection resolves the planning choice and approves implementation; proceed without another approval request. This replaces the prior local-execution draft. Preserve baseline and main branch; no remote operation is authorized.

## Spec Change Log

## Review Triage Log

| Finding | Verdict | Evidence and route |
| --- | --- | --- |
| BH1 Git status error admits cleanliness | medium | Reproduced with an empty-output failed command inside test -z under errexit. Both workflow cleanliness checks discard Git status. Patch: checked assignments and failure cases. |
| BH2 guard failures have no actionable reason | medium | Bare test failures emit no reason and raw logs are withheld. Patch: fixed safe source/setup phase codes alongside actual exits. |
| BH3 rejected inputs lose observed identities | medium | Bootstrap records expected dispatch context; actual source/configuration observations are written only after admission. Patch: retain safe observed revision/hash metadata before corresponding comparisons, without retaining rejected configuration bytes. |
| BH4 evidence read/copy errors abort reporting | medium | Report performs unguarded status/transcript reads, authority decoding and packet traversal/copy before outcomes/summary. Patch: isolate evidence-processing errors and keep the result incomplete while attempting remaining reporting. |
| BH5 invalid packet could contain arbitrary credentials | false | The only writer is the exact pinned producer: retained source files, rendered configuration and redacted application/command receipts; its private trees are outside packet. No path by which an arbitrary credential file reaches this owned packet was demonstrated. Semantic integrity failure is not a sanitization decision; adding an untrusted-writer policy would not fix a reachable defect here. |
| BH6 technical result precedes upload result | false | The JSON and summary explicitly call their result boundedTechnicalSuccess / bounded technical success. The final always gate independently requires successful reporting and upload; Actions retains those step/job outcomes. No overall success is granted before delivery. |
| BH7 upload glob implementation untested | low | The tests assert the exact include/exclude configuration and the SHA-pinned external action supplies glob semantics. No incorrect pattern or leaked file was demonstrated. Reject: testing the external action would add a new dependency solely for its implementation; literal pattern changes already fail existing controls. |
| BH8 actual report exceptions untested | medium | Tests currently change report/upload outcome variables after a successful report. Patch: execute a real summary/projection failure and assert confined evidence paths, incomplete reporting and final failure; keep remote upload inspected as an always attempt. |
| BH9 manual-dispatch prerequisites missing | medium | Handoff mentions a published ref but omits default-branch presence and maintainer write access required by GitHub workflow_dispatch. Patch the invocation instructions directly. |
| VG1 selected installed runtime unobserved | medium | Pre-verified mutation changed runtime/daprd to runtime/missing-daprd while all 41 controls passed. Patch: installer creates executable stubs; fixture capture consumes selected runtime/CLI and exposes asserted receipts. |

Edge-case review returned no findings. All three layers completed before triage. Seven findings route to local patches; no intent change, re-derivation or deferred issue is required.

Review patch completion: all seven patch findings were fixed in the existing workflow/tests/handoff. Checked Git assignments, safe phases and observed identities, isolated reporting failures, actual runtime/CLI execution fixtures and manual-dispatch prerequisites are covered. Focused controls passed 53/53; parent final full source-release run passed 82/82 (zero skipped/cancelled). Final actionlint, shell syntax, tracked/new-file whitespace, local links and real pinned profile/parser checks passed. The 91 inputs, 24-vector denominator, original configuration/handoff bytes, source baseline and EventStore clean revision/gitlink remain unchanged. No findings were deferred.

Commit-message preflight: pinned @commitlint/cli@21.2.4, exact message file /tmp/platform-broker-ci-commit-fjfr2iwx.txt, exit 0 with zero problems/warnings. Only controller-owned reviewed changes enter the local commit; no remote operation occurs.

## Verification

- Run focused Node tests, `npm run test:source-release`, YAML/shell syntax checks and `git diff --check`. Use existing dependencies and fake commands; never execute real qualification.
- Check protected hashes/gitlinks, vector/profile pairing, local links, bounded tracking and the actual complete diff.

### [spec-4-17-first-platform-broker-configuration-candidate.md](../../../archive-v6/spec-4-17-first-platform-broker-configuration-candidate.md)

- Original build status: done.
- Recorded baseline: 6d422033b959c249c149a4cb3785704e9eebe03c.

<frozen-after-approval reason="human-owned intent — owner explicitly scoped this offline 4.17 candidate slice">

## Intent

**Problem:** Platform's 2026-11-10 dispositions left five durable-broker guarantees REJECTED. EventStore now provides a bounded schema-1 configuration input, but Platform has no concrete candidate or validated execution handoff.

**Approach:** Repin the EventStore gitlink to the pushed `02a4d3b2c9fedd18ea2da4d754ab4b68f7e29213` implementation. Add one Platform-owned JSON containing only admitted settings, explain which rejected guarantee each value probes, validate it with EventStore's parser and producer admission without Docker, and record the exact command, result, SHA-256 and future invocation with `runtime-lock-1.19.1-platform-config-v1.json`.

These values are experiments, never proven remedies. Retain the dated dispositions without re-deriving them. Run no infrastructure, CI or live qualification; stop and ask before any live run. Do not change EventStore's harness, locks, bounds or nested submodules. Do not select a broker, grant exceptions, or close Platform 4.17 or EventStore 3.21. RabbitMQ pressure and missing binding remain REJECTED pending the separate upstream fixes (#4748 unreleased in the retained dispositions; mandatory/return handling).

</frozen-after-approval>

## Implementation Notes

- Planning facts: no unresolved intent gaps, no irreversible operations; five-file footprint including this spec. All checks use Python's standard library and temporary admission output. No new executable entry point or Platform runner capability.
- Add `docs/implementation/story-4-17-broker-candidate-01.json`: schema 1, declared Platform baseline `6d422033b959c249c149a4cb3785704e9eebe03c`, exact repository-relative path, RabbitMQ reconnect 2 seconds/outbound timeout 500 ms, Kafka consume retry 200 ms/initial rebalance delay 100 ms. Both Kafka settings probe consumer timing for pressure and, secondarily, rotation diagnostics; neither changes publisher identity or ACL enforcement.
- Add `docs/implementation/story-4-17-broker-candidate-01.md`: hypotheses, provenance limitations (the JSON is newly added after its declared baseline), exact offline validation and results, pushed-revision evidence, and future producer/verifier commands requiring separate live authorization, supported allocated worker and verified tools. Capture integrity, technical guarantees and production authority remain separate.
- Reuse `load_configuration`, `provenance`, `validate_profile` and the producer's `Run` constructor from the pinned EventStore implementation for offline admission only; never call its infrastructure preparation, main or finish. Remove temporary admission/private files. Record schema-3 admission as a check, never a qualification packet.
- Update `.gitattributes` to preserve the candidate JSON bytes across checkouts, following existing hash-bound input conventions. Repin only `references/Hexalith.EventStore`; keep its working tree clean and do not initialize nested references.
- Context: valid cached `../../../archive-v6/epic-4-context.md`; Story 4.15's completed offline slice preserves the prepared-versus-live boundary. Existing 4.17 disposition spec is complete only for its dated slice; parent sprint key remains `in-progress`. EventStore README, schema-1 parser and completed input-enabling spec define the exact input and execution handoff. The full 24-vector denominator, five rejected guarantees, null broker selection and FAIL production eligibility remain.
- Implemented the five-file footprint. EventStore's gitlink is the exact pushed input-enabling commit; no EventStore source, lock or nested gitlink was edited. The candidate's SHA-256 is `472bae6b4fc77448c96aa066c41469e689d50d0b98dcbea103333d06524208dc`.
- Offline validation (exact command and stdout in the handoff): exit 0; real schema-1 parser and producer admission passed against 91 pinned inputs; schema-3 metadata and exact configuration/provenance checked; missing-configuration and historical-profile pairings rejected before output. No subprocess/socket calls; all temporary files removed. No live method invoked.
- Documentation checks: four Bash blocks pass `bash -n`; all local links resolve; new-file whitespace is clean. Candidate JSON has `text: unset`, preserving its measured bytes. `git diff --check` passes.
- Commit-message preflight: pinned `@commitlint/cli@21.2.4`, `node_modules/.bin/commitlint --edit /tmp/platform-4-17-commit-e4h41nzu.txt --verbose`, exit 0, zero problems/warnings for the exact local commit message. No push is authorized or performed.
- Parent status handling: the user's explicit instruction not to close 4.17 overrides the workflow's final parent advancement to review. The parent stays `in-progress`; only this bounded candidate spec may become `done`. EventStore 3.21 remains `in-progress` in its untouched source.
- Review corrections: assert the expected candidate hash before admission and future execution; force Python assertions on; guard setup and verify the future EventStore revision/clean tree; capture producer and verifier statuses independently. All five review findings were patched with no deferred work.
- Final validation: extracted and executed the exact documented offline command under inherited `PYTHONOPTIMIZE=2`; exit 0, stdout byte-for-byte equal to the recorded result. The final three Bash blocks pass syntax checks, all local links resolve, and whitespace checks pass. The live block was parsed only, never executed. The configuration SHA-256 is unchanged.

## Review Triage Log

| Finding | Verdict | Evidence and resolution |
| --- | --- | --- |
| Setup failures could fall through to execution | medium | The original commands lacked fail-fast setup. The final live handoff is a `set -eu` subshell; failed directory/revision/clean-tree/hash/fresh-path checks or installation stop it before producer execution. Patched. |
| Inherited errexit could skip later evaluations | medium | A nonzero producer/technical verifier could end the original command sequence. Each evaluation now captures its own status through `||`, all four codes are printed, and the final status preserves failure. Patched. |
| Another schema-valid file could pass without matching candidate 01 | medium | The original check printed the supplied digest without comparing it to the recorded candidate. The final offline command raises on an expected-hash mismatch; the future handoff runs `sha256sum --check` before setup. Patched. |
| Future execution could use a different trusted checkout | medium | Profile validation trusts its owning checkout rather than the historical documentation. The future handoff now requires exact EventStore revision `02a4d3b2c9fedd18ea2da4d754ab4b68f7e29213` and a clean working tree. Patched. |
| PYTHONOPTIMIZE could disable validation assertions | medium | The original `python3 -B` honored inherited optimization. The final command sets `PYTHONOPTIMIZE=0` and checks `__debug__`; it passed with inherited optimization set to 2. Patched. |

### [spec-4-17-local-ci-broker-guarantee-dispositions.md](../../../archive-v6/spec-4-17-local-ci-broker-guarantee-dispositions.md)

- Original build status: done.
- Recorded baseline: 34921e9710696bebf26c95bc81a68eab5ea6cdc8.

<frozen-after-approval reason="human-owned intent — owner scoped this 4.17 slice and chose recorded dispositions on 2026-11-10">

## Intent

**Problem:** On Dapr 1.19.1 (components-contrib 1.19.0), with RabbitMQ 4.3.6-management and Kafka 4.3.1, EventStore hosted runs `42532773702` and `42532776864` on `0a6725d51bb17a9eae28a24a53f3636bab9d48d7` fail five of the 24 durable-broker vectors: Kafka passes 10/12 and RabbitMQ 9/12. The failures are RabbitMQ rotation, pressure and missing binding, and Kafka rotation and pressure. Under EventStore's 2026-11-09 course correction (P2.F–H, P5.H), Platform owns concrete broker/component configuration and runs local/CI qualification. EventStore 3.21 only evaluates Platform's results.

**Approach:** Owner decision, 2026-11-10: record dispositions and run nothing. No config candidate can run without editing EventStore: for 1.19.1, `validate_profile` requires the profile `inputs` to match EventStore's checked-in lock, and that lock pins the bytes of the component YAMLs and of the harness that holds the broker settings. Platform records one disposition per guarantee, REJECTED with evidence: hosted observations, pinned upstream source, scenario predicates and upstream status. RabbitMQ pressure and missing binding are code-level, out of reach of configuration. The Kafka rotation candidate does not apply to mTLS. RabbitMQ rotation and Kafka pressure stay observed failures, because no config candidate can run under the pinned harness.

Scope is the LOCAL/CI slice only. The full 24-vector denominator stays. Out of scope: staging acceptance criteria (they wait for Platform 4.14–4.16), broker selection (only the owner's AD-26 ratification selects), `production-profile.yaml`, Builds catalog/CLI/runner pins, any EventStore edit, Redis pub/sub, private Dapr builds and provider exceptions. No new evidence or proof model, and one review pass.

</frozen-after-approval>

## Implementation Notes

- Deliverable: `docs/implementation/story-4-17-local-broker-dispositions-2026-11-10.md`, a single Markdown record. It holds a per-guarantee table (vector, observation, basis, disposition, remedy route and owner), an evidence index, and a statement of what this slice does not claim. It follows the dated-record convention of `docs/implementation/`. There is no code, test, packet or schema.
- Evidence comes only from existing sources, cited by path, line or URL:
  - EventStore refresh spec: `_bmad-output/implementation-artifacts/spec-3-21-latest-stable-dapr-runtime-refresh.md:844-889`.
  - Retained source: `deploy/dapr/qualification/public-identities/1.19.1/components-pubsub-rabbitmq-rabbitmq.go`, sha256 `0ca12e7d…`, which equals upstream tag v1.19.0. Lines 282 and 290-299.
  - Scenario predicates: `tools/dapr_broker_qualification.py:228-233`.
  - Profile pin: `tools/dapr_broker_qualification.py:163-166`.
  - Kafka server properties hardcoded in `tools/qualify-dapr-brokers.py:444`; rotation scenario at `tools/qualify-dapr-brokers.py:711-764`.
  - Kafka KIP-368 scope.
  - Upstream components-contrib: NACK fix `78808be217cc4aea768acbedd0161ab9db04a0b4` (#4698, 2026-10-30) is on `main` and `release-1.19` but in no release. The latest release is v1.19.0; Dapr v1.19.1 embeds it. `mandatory=false` is unchanged on `main`.
- The sprint row `4-17-select-and-qualify-the-durable-production-broker` moves backlog → in-progress and stays there. This slice cannot satisfy the staging/selection/Subscription ACs.
- No push, no CI dispatch, no Docker or broker execution, no cross-repo edit.
- Implemented 2026-11-10. Files: the new record `docs/implementation/story-4-17-local-broker-dispositions-2026-11-10.md`, and `../../../archive-v6/sprint-status.yaml`, where 4.17 moves backlog → in-progress (`epic-4` was already in-progress and `last_updated` already 2026-11-10). The owner committed the refreshed `../../../archive-v6/epic-4-context.md` separately as `34921e97`.
- Surprise: the upstream NACK fix exists but is unreleased. components-contrib `release-1.19` holds `rabbitmq.go` byte-identical to `main` (sha256 `911f596b…`), and so contains #4698. Released v1.19.0 (`0ca12e7d…`) does not. The pressure disposition therefore records requalification after a patch release as its remedy route, owned by EventStore and Builds.
- Every cited harness line was checked at run commit `0a6725d51`. The only cited-input change between it and EventStore HEAD `b2cab541` is two release-metadata digests in the runtime lock (`aa16227bd`), which leaves every cited line unaffected.
- Review correction, superseding the upstream notes above: #4698 (`78808be2…`) is on `main` only. `release-1.19` carries its backport #4748 (`ac89e0966ca5d9ff4dce4ae2ef0045c33e2660ee`, 2026-11-06), so the two files are byte-identical without sharing a commit. The pressure route now names #4748. The profile-pin cite is `163-167`, and the observations are cited by section heading because line numbers drift.
- Sprint deviation: the finalize sync would set 4.17 to `review`. The row stays `in-progress`, with a comment, because the staging, selection and Subscription ACs remain unbuilt and this slice satisfies none of them.

## Review Triage Log

One Blind Hunter pass (floor N = 4; 12 findings). All 12 were verified against the files, GitHub's compare API or the KIP text, and none was false.

| # | Finding | Verdict | Route / evidence |
| --- | --- | --- | --- |
| 1 | Tool-call markup leaked into both new file tails; the spec lacked a final newline | high | patch: tails stripped; `grep` for the markup returns 0 |
| 2 | #4698 is not on `release-1.19`; backport #4748 is | medium | patch: the compare API returns `diverged`; `ac89e0966` reaches `release-1.19` with `behind_by` 0 |
| 3 | Kafka rotation had no route, and per-request ACL evaluation was ignored | medium | patch: basis marks it undiagnosed; route row added |
| 4 | The SASL_SSL claim was outdated (KIP-684, Kafka 2.8) | medium | patch: restated as the principal coming from SASL; source swapped |
| 5 | The "quoted" pass rules were partial paraphrases | medium | patch: full summarized rules, including the attributable `ErrorInfo` |
| 6 | Lock inventory and policy cites were incomplete or wrong | low | patch: 75 inputs; policy at harness 406-408 plus `dapr_broker_qualification.py:21-24`; cite ends at 167 |
| 7 | Disposition vocabulary undefined; negative claims unbounded | medium | patch: vocabulary section; untested candidates listed |
| 8 | EventStore caveats dropped | medium | patch: cold restart, non-universal loss, and the bound-only meaning of `acknowledgedLoss` restored |
| 9 | Follow-ups untracked; no link to EventStore's deferred entry | medium | patch: cross-reference added. Defer: Platform execution of candidates |
| 10 | Platform planning has no acceptance clause for this handoff | medium | defer: needs an `epics.md` planning edit. The record states the owner-directed scope |
| 11 | The `in-progress` row hid what 4.17 waits on | low | patch: sprint comment line |
| 12 | No repeatable verification commands | low | patch: Verification section |

## Verification

**Commands** (run 2026-11-10):
- `git -C ../eventstore show 0a6725d51:tools/dapr_broker_qualification.py | sed -n '21,24p;52,71p;163,167p;228,233p'` -- expected: the cited policy, denial rule, input pin and pass rules.
- `git -C ../eventstore show 0a6725d51:tools/qualify-dapr-brokers.py | sed -n '406,408p;444p;737p;742p;755p;758p;779p;797p'` -- expected: the cited harness lines.
- `git -C ../eventstore show 0a6725d51:deploy/dapr/qualification/public-identities/1.19.1/components-pubsub-rabbitmq-rabbitmq.go | sha256sum` -- expected: `0ca12e7d30f2f37ff87e1b64ee89c11a6d3b5953ce5e60e57e9176d06ac7632e`, equal to upstream `v1.19.0`.
- `git -C ../eventstore diff --stat 0a6725d51 HEAD -- tools/qualify-dapr-brokers.py tools/dapr_broker_qualification.py deploy/dapr/qualification` -- expected: only the runtime lock and two release-metadata JSON files.
- `curl -fsSL https://api.github.com/repos/dapr/components-contrib/compare/release-1.19...78808be217cc4aea768acbedd0161ab9db04a0b4` -- expected: `diverged`. The same compare from `ac89e0966ca5d9ff4dce4ae2ef0045c33e2660ee` gives `behind_by` 0.
- `curl -fsSL 'https://api.github.com/repos/dapr/components-contrib/releases?per_page=1'` -- expected: the latest release is `v1.19.0`.
- `git diff --check`, and `grep -cE '</?(content|invoke|parameter)'` on both new files -- expected: clean, and 0.

