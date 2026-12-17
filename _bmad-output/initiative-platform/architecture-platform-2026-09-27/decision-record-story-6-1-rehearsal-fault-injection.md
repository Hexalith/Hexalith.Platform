---
title: "Architecture decision amendment — Story 6.1 rehearsal fault injection"
template: decision-record
status: adopted
adopted: '2026-12-17'
adopted_by: Administrator
created: '2026-12-17'
sources:
  - ../tickets/epic-deploy-to-production-with-verification-and-one-shot-recovery-g1/tickets/tickets.toml
  - architecture-platform-2026-09-27.md
  - ../prd-platform-2026-09-27/prd-platform-2026-09-27.md
  - ../prd-platform-2026-09-27/addendum.md
  - ../archive-v6/epics.md
  - ../spec-platform/spec-platform.md
  - ../spec-platform/success-measures.md
  - ../tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md
---

# Architecture decision amendment — Story 6.1 rehearsal fault injection

## Status

**Adopted by Administrator on 2026-12-17.** This offline amendment extends the spine’s attempt, verification and reporting rules under AD-2, AD-3, AD-7 and AD-15. Story 4.14 provisioning, live qualification, credential issuance and Stage 1 remain on **HOLD**. Adoption grants no execution authority or runtime qualification. [Current HOLD](../tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md)

## Context

Story 6.1 defines fault injection for SM-5 promotion and recovery rehearsals. FR-7 and AR-37 require the production verifier to reject a non-working deployment. FR-8 defines one-shot recovery for eligible attempts. The spine supports Administrator-approved rehearsals before G2 with user ingress closed. [Story 6.1](../tickets/epic-deploy-to-production-with-verification-and-one-shot-recovery-g1/tickets/tickets.toml) · [FR-7 verification](../prd-platform-2026-09-27/prd-platform-2026-09-27.md#fr-7-verify-production-deployment-and-detect-failure) · [Production verification and recovery architecture](architecture-platform-2026-09-27.md#release-and-recovery-acceptance)

## Decision

For each approved rehearsal the production executor simulates one fault at the candidate verifier’s observation inputs during a locked release deployment. The executor performs the real rollout, reads the real serving identity and runs the immutable smoke suite in its existing sandbox. The verifier retains its normal clock, checks, deadlines and state transitions. [Production rollback policy](../prd-platform-2026-09-27/addendum.md#production-rollback-policy-and-rationale)

This exercises production decisions and recovery under simulated observations. Detection at the real service boundary requires separate qualification.

### Options considered

| Option | What the rehearsal would prove |
| --- | --- |
| Change deployed readiness, traffic or smoke code | Produces a fault in the serving system. It requires changing staged inputs or live environment state. |
| Set a failure verdict after verification | Exercises downstream recovery. It bypasses the verifier’s timing, retries and missing-result logic. |
| Simulate observations at the verifier’s inputs | Exercises the real failure decision and recovery transitions with the exact staged release. Evidence measures verifier and recovery behavior under simulated inputs. |

### Fault injection points

| FR-7 trigger | Executor input and expected classification |
| --- | --- |
| Rollout not ready | At the candidate rollout readiness reader, substitute `not ready` for positive readiness observations for one required workload through `t0 + 10 minutes`. Keep actual readiness, serving identity and catalog activation visible to the rollout and recovery controllers. Measure t0 from the first mutation, catalog preparation for a release. The normal rollout deadline yields **rollout not ready**. |
| 60 continuous seconds of unavailability | After real rollout readiness, at the candidate’s verification availability sampler, replace actual healthy samples for one required service with `unavailable` from the first such sample through a sample at least 60 seconds later within the five-minute window. Require every interval to be at most 10 seconds. Never fill gaps or overwrite real failures. The verifier measures elapsed time and yields **sustained unavailability**. |
| Two consecutive smoke failures | At the sandbox result intake, map a genuine pass to failure, then map only a passing result from its linked retry for the same stable check ID and serving release. The normal verifier starts that retry 30 seconds after the first failure. Preserve normal cadence. An intervening execution of the targeted check breaks the pair. Results for other checks do not break it. The verifier yields **consecutive smoke failures**. |
| Missing result | After the runner records timely completion, withhold from the candidate verifier’s passing-result set every otherwise valid pass for one required check through the five-minute deadline, including any retry pass. Preserve completion, cadence, genuine timeouts and retry accounting. Retain the original results as diagnostics. Supply neither a fabricated failure nor a skipped-check result. The verifier yields **missing passing result** at the deadline. A late pass cannot change that outcome. |

### Release identity and admission

Deploy the same retained OCI Helm package by digest and the same images that staging approved. Preserve the signed release record, staging evidence and every release-invariant value, including module artifacts and image digests, composed-host identity, catalog route-content digest, stable McpCli package hash, profile template digest, qualified environment-layer and shared sets, Dapr sidecar patch, realm-contract version, recovery-hook contract version, module change classifications and check-suite digests. The fault plan is attempt-bound. The injector has no write path to charts, render inputs, workloads, routes, probes, data, environment-current values or release evidence. Real rollout and recovery apply their existing rules for current values and catalog generations. [AD-2 release invariants](architecture-platform-2026-09-27.md#ad-2--retained-release-artifacts-adopted-amended) · [Production preconditions](architecture-platform-2026-09-27.md#production-preconditions)

### One-attempt authority

The Administrator signs one approval binding `rehearsal=true`, Administrator-approved mode, the candidate release deployment operation, attempt ID, production instance, exact release, trigger, target workload/service/check ID, phase, expiry and planned reporting deadline. Only the allowlisted production executor may arm the in-process injector. The injector has no separate principal, standing credential or remote activation path. Rollout and recovery retain their normal per-job authorities. [AD-7 executor authority](architecture-platform-2026-09-27.md#ad-7--isolated-private-network-executors-adopted-amended)

1. Under the production lock, verify the signature and every binding. Refuse absent, mismatched, expired or reused approval, automatic mode, other release-kind operations and recovery before mutation. Verify the target exists and the normal schedule, timeout bounds and approval lifetime allow the full case. For pre-G2 rehearsals require closed user ingress.
2. Enforce all production preconditions including exact staging evidence, scans, currency, baseline and recovery-point requirements. Consume the approval once in the conditional final admission transition. Persist the signed plan under the current job and epoch before arming.
3. Check ownership, epoch, target, phase and expiry at each use. Disarm on the first trigger, phase end, expiry, cancellation, terminal outcome or loss of lock or job. Recovery and takeover use genuine observations. A replacement inherits no injection authority. Resume only after fencing, within the original grace and solely for the remaining permitted recovery. Timers never restart.

### Locked attempt evidence

The executor signs the following additions to the existing attempt record. Preserve them on takeover and in the immutable terminal record alongside the ordinary outcome.

| Record fields | Required evidence |
| --- | --- |
| Release mode, attempt kind, operation, `rehearsal` marker | Administrator-approved, release-kind, candidate deployment, rehearsal true. Include instance, attempt ID, job, epoch, candidate release and working baseline where present. |
| Approval and planned fault | Signed approval reference and digest, approver, selected trigger, target ID, phase, expiry, reporting deadline and bound epoch. |
| Applied fault | Intent and receipt status, activation and end times, observation IDs and timestamps, original and verifier-facing results or withheld delivery, retry linkage and access-controlled evidence references. |
| Observed outcome and attribution | Actual FR-7 classification and time, deadlines, planned or genuine/uncertain cause, and whether the approved trigger fired. Retain recovery allowance and outcome, stop revision and reporting references available at finalization. |

Before the verifier consumes a substitution or omission, durably record its unique observation ID, original value, proposed effect and time under the current epoch. Condition the verifier transition on the same live job, epoch and unexpired plan. Commit its signed consumption receipt with the transition, including for deliberate withholding. Reject duplicate consumption. If persistence fails, do not inject. After a crash reconcile intent and receipt against durable state. Unconfirmed delivery remains uncertain, with no replay, planned attribution or SM-5 credit.

### Classification and recovery

Keep raw observations available for audit. Preserve genuine adverse results, identity errors and observation gaps. Independent monitoring sees only live observations. Only valid observations bound to the exact served candidate may be substituted. Wrong-release results remain missing. A gap invalidates the window. Unknown serving identity, unreadable records or uncertain ownership stop mutation for intervention.

**Confirmed injection.** Attribute only the effect explained by confirmed substitutions matching the approved FR-7 trigger, target, phase and timing. Record a **non-working candidate outcome caused by the rehearsal** in the locked attempt. The original observations must show that the same failure did not independently occur. Route mixed or ambiguous causes as incidents. Preserve any concurrent genuine or uncertain fault separately.

**Missed or partial injection.** Rehearsal approval cannot authorize a working deployment. Refuse an infeasible plan before admission. After admission, if the planned trigger becomes impossible or the phase ends without it, record an incomplete rehearsal and no SM-5 credit. Preserve any genuine failure. Otherwise treat the incomplete exercise as an interrupted release under the existing timing rules. Never fabricate an FR-7 trigger, advance the pointer, complete the decision or clear a stop. Retain an uncertain reservation pending fenced reconciliation. A fresh deployment requires new admission and approval.

**Failure path.** For a confirmed non-working outcome, invalidate `production-promoted`, preserve the working pointer and set the durable promotion stop. Under adopted staging policy v2, terminal non-working releases the reservation and leaves the decision pending. Determine change from actual workload effects and committed catalog generations, even when simulated readiness is negative. A routing-only commit counts as change. For compatible deployment over a working baseline, retain and report only if no workload changed and no generation committed. Empty/degraded and named recovery branches retain their ordinary eligibility and failure rules. The rehearsal grants no stop clearance or ingress change.

For an eligible changed compatible deployment, use the prepared rollback set once with genuine observations. Require readiness within 10 minutes, then five minutes of baseline smoke and availability verification. Require evidence that business data, event history, rotations and revocations were preserved before reporting success. Missing proof makes recovery unverified. Never try an older release automatically. [AD-15 rollback sets](architecture-platform-2026-09-27.md#ad-15--expandcontract-rollback-sets-adopted-amended) · [One-shot recovery](../prd-platform-2026-09-27/prd-platform-2026-09-27.md#fr-8-restore-and-verify-the-previous-working-release)

### GitHub delivery by event

The off-site reporter evaluates signed evidence separately for each deployment, recovery and monitoring event before dispatch. Use the private notification repository and its issues-only credential. Assign each issue to Administrator and include environment, release, attempt, planned and observed trigger, status, recovery disposition and opaque links to access-controlled evidence. Keep raw diagnostics private.

- **Planned report.** Immediately report a proven injected failure, even if recovery never starts. Report its verified successful recovery in a second issue. At creation give each the `rehearsal` label and `[REHEARSAL]` title prefix. Both recipients review the agreed GitHub Issues view filtered by `label:rehearsal` and attempt ID, including closed issues. Both acknowledge each issue by commenting under their own identities by the agreed deadline. The reporter checks these receipts against the named accounts. Record the issue and acknowledgements in linked reporting evidence without reopening the immutable terminal record. This is the sole exception to the AR-45 deputy mention. No incident mention, paging or escalation is sent for the injected effect.
- **Incident.** Create a separate issue without rehearsal suppression, assigned to Administrator and mentioning the deputy, for each genuine or uncertain fault, failed or unverified recovery, or missing evidence requiring intervention. A concurrent or later incident never waits for a planned report or its acknowledgement. Report a missed trigger or overdue receipt as a distinct rehearsal execution or delivery problem. Never route on a label, title or attempt marker alone. Preserve live monitor alerts, stop causes and normal escalation.

[GitHub notification integration](../prd-platform-2026-09-27/addendum.md#github-notification-integration) · [Stories 6.4 and 6.13](../tickets/epic-deploy-to-production-with-verification-and-one-shot-recovery-g1/tickets/tickets.toml)

## Consequences

Before harness use, Builds must version the attempt contract to carry signed rehearsal evidence from lock acquisition. Platform must implement matching validators and observation adapters. Keep one schema throughout the attempt and preserve historical v1/v2 records and release identities. Qualify conditional consumption and crash recovery separately. Story 6.21 owns the shared harness. Story 6.24 owns early pre-G2 rehearsals with user ingress closed. [Story 9.4](../archive-v6/epics.md#story-94-rehearse-deployment-verification-and-one-shot-recovery-sm-5-part-1) repeats the applicable SM-5 cases. Each execution requires separate authorization.

## Confirmation

Future offline fixtures must cover these cases before live qualification.

1. Replay each trigger independently against the normal verifier. Compare the full signed release and staged artifacts. Include a routing-only commit, nine-second sampling, gaps, an unrelated check completing between retries, an intervening execution of the targeted check, actual timeouts, wrong-release results and late passes during grace.
2. Reject wrong mode, operation, attempt, release, target, phase, epoch, expiry and replay. Interrupt before and after each durable observation write. Check fencing, missed and partial injection, pointer and reservation behavior and the remaining recovery allowance.
3. Exercise one eligible recovery with genuine observations and the unchanged budgets. Check stop causes and revisions, retained data and security state, and refusal to claim success without proof.
4. Check both recipients’ planned reports and acknowledgements without incident delivery. Exercise an independent concurrent fault, uncertain attribution, missing receipt and failed or unverified recovery through separate incident issues. Assert one labelled failure report plus one deputy-mentioned incident when recovery fails. Qualify actual delivery separately under Story 6.4.
