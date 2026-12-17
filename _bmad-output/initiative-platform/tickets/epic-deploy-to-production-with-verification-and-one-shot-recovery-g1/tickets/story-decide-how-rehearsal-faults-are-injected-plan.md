---
title: "Decide how rehearsal faults are injected"
ticket: 1
status: done
---

# Story 6.1 — Decide how rehearsal faults are injected

**Accepted 2026-12-17 for the architecture decision only.** Administrator adopted the [amendment][ad] to AD-2, AD-3, AD-7 and AD-15. All four acceptance scenarios in [Story 6.1](tickets.toml) pass against the [architecture spine][spine] and the three reviews. This closes the verification design under Epic 6 requirements R1 and R18. [SM-5 rehearsal evidence](../../../spec-platform/success-measures.md) remains outstanding.

## Acceptance evidence

### 1. Four injection points and unchanged release — pass

The [injection points][points] change only the candidate verifier’s observations. The [spine’s rollout and verification rules][rules] still determine the outcome.

| Trigger | Input and expected result |
| --- | --- |
| Rollout not ready | The readiness reader substitutes negative observations for one required workload through 10 minutes from the first mutation. Controllers still see real readiness and catalog activation. |
| Sustained unavailability | After readiness, the sampler replaces healthy samples for one service across at least 60 continuous seconds in the five-minute window. Intervals are at most 10 seconds. Gaps invalidate the window. |
| Two consecutive smoke failures | At sandbox result intake, change a pass and its passing linked retry to failures for the same check and served release. The retry starts 30 seconds after the first failure. Only an intervening execution of that check breaks the pair. |
| Missing passing result | After timely completion, withhold every valid pass for one check, including retries, through the five-minute deadline. Preserve raw results and real timeouts. A late pass cannot reverse the verdict. |

[Release identity][identity] matches AD-2. The signed release, staging evidence, retained package, images, catalog, profiles, contracts, suite digests and all other release invariants stay unchanged. The fault plan belongs to the attempt. The injector cannot write to rollout inputs or live resources.

### 2. Locked classification and record — pass

The [signed attempt record][record] marks `rehearsal=true`, Administrator-approved mode and a release-kind candidate deployment. It binds the instance, attempt, job, epoch, release and baseline to the approval, trigger, target, phase and deadlines. It preserves observation IDs, times, original and substituted or withheld results, retry linkage, receipts, attribution, actual verdict, stop revision and recovery disposition.

Under [classification and recovery][outcome], only confirmed use explaining the failure earns planned attribution. A non-working candidate invalidates `production-promoted`, preserves the working pointer, sets the stop and releases the terminal reservation with the decision pending. A missed or partial injection cannot promote or earn rehearsal credit. Preserve real failures and reconcile uncertainty under fencing without replay or invented failure.

Actual workload changes or committed catalog generations, including routing alone, determine recovery. For a compatible deployment over a working baseline, retain and report if neither changed. An eligible changed compatible deployment gets one prepared rollback with genuine observations, 10 minutes to readiness, five minutes of verification and proof of data, history, rotation and revocation preservation. The ordinary empty, degraded and named recovery rules still apply.

### 3. Rehearsal notifications — pass

[Event-specific GitHub delivery][delivery] and the [spine’s diagnostics rule][diagnostics] require an immediate private `[REHEARSAL]` issue labelled `rehearsal` for the proven failure, even if recovery never starts. Verified successful recovery gets its own labelled issue. Assign Administrator and require both responders’ acknowledgements by the deadline without an incident mention or page. Genuine or uncertain faults and failed or unverified recovery get separate incident issues mentioning the deputy without waiting for acknowledgements.

### 4. Injection authority and audit — pass

[One-attempt authority][authority] implements AD-7. The allowlisted production executor consumes the exact signed Administrator approval once under lock at final admission. The in-process injector has no standing credential or remote activation path. Each use requires a live job and epoch, matching target and phase, and unexpired approval. Record durable intent first and commit the signed receipt with the verifier transition. Disarm on trigger, phase end, expiry, cancellation, terminal outcome or lost ownership. Recovery and takeover inherit no injection authority.

## Review disposition and remaining work

- The [rubric][rubric] and [adversarial review][adversary] raised the retry ambiguity. The latter also identified a risk of losing a failure report when recovery fails. The adopted rules above and [confirmation cases 1 and 4][cases] resolve both findings.
- The [repository review][reality] confirms the design. Before Story 6.21 harness use, Builds must version the attempt contract from acquisition and Platform must support it, preserving historical records. Conditional consumption, crash recovery, real service detection and Story 6.4 GitHub delivery still need qualification. No fixtures or rehearsals ran for this acceptance.
- [Story 4.14 staging foundation][hold] remains in progress. **Provisioning, live qualification, credential issuance and Stage 1 remain on HOLD.** No execution authority or production gate was granted.

- Reviewed amendment SHA-256 `3c26fee83691d64378c2e944b8883f9660f132b0fbc487d02807b722fe078ee7`
- Reviewed spine SHA-256 `76245c7c676eb1d9adb4075d261291fd03ddad6b0aa7ec5b67d2181d1318c182`

[ad]: ../../../architecture-platform-2026-09-27/decision-record-story-6-1-rehearsal-fault-injection.md
[points]: ../../../architecture-platform-2026-09-27/decision-record-story-6-1-rehearsal-fault-injection.md#fault-injection-points
[identity]: ../../../architecture-platform-2026-09-27/decision-record-story-6-1-rehearsal-fault-injection.md#release-identity-and-admission
[record]: ../../../architecture-platform-2026-09-27/decision-record-story-6-1-rehearsal-fault-injection.md#locked-attempt-evidence
[outcome]: ../../../architecture-platform-2026-09-27/decision-record-story-6-1-rehearsal-fault-injection.md#classification-and-recovery
[delivery]: ../../../architecture-platform-2026-09-27/decision-record-story-6-1-rehearsal-fault-injection.md#github-delivery-by-event
[authority]: ../../../architecture-platform-2026-09-27/decision-record-story-6-1-rehearsal-fault-injection.md#one-attempt-authority
[cases]: ../../../architecture-platform-2026-09-27/decision-record-story-6-1-rehearsal-fault-injection.md#confirmation
[spine]: ../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
[rules]: ../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#release-and-recovery-acceptance
[diagnostics]: ../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#consistency-conventions
[rubric]: ../../../architecture-platform-2026-09-27/reviews/review-story-6-1-rubric.md
[adversary]: ../../../architecture-platform-2026-09-27/reviews/review-story-6-1-adversary.md
[reality]: ../../../architecture-platform-2026-09-27/reviews/review-story-6-1-reality.md
[hold]: ../../epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#story-414-archive-qualification
