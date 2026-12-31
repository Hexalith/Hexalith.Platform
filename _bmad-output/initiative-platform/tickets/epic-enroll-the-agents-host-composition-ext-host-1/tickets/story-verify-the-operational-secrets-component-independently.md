---
id: 5
type: story
title: "Verify the operational Secrets component independently"
parent: epic-enroll-the-agents-host-composition-ext-host-1
covers: [R6, R13, R14]
invariants: [C1, C2, INV-1, INV-2, INV-3]
context:
  - _bmad-output/initiative-platform/tickets/epic-enroll-the-agents-host-composition-ext-host-1/operational-control-plane.md
  - _bmad-output/initiative-platform/tickets/epic-enroll-the-agents-host-composition-ext-host-1/EXT-SECRETS-BASE-1-owner-response-2026-12-27.md
  - _bmad-output/initiative-platform/tickets/epic-enroll-the-agents-host-composition-ext-host-1/tickets/story-verify-solooperatorv1-manifests-with-a-dedicated-system-key.md
  - _bmad-output/initiative-platform/tickets/epic-enroll-the-agents-host-composition-ext-host-1/tickets/story-resolve-operational-keys-and-opaque-provider-references-thro.md
  - _bmad-output/initiative-platform/tickets/epic-enroll-the-agents-host-composition-ext-host-1/tickets/story-resolve-operational-keys-and-opaque-provider-references-thro-result.md
  - docs/implementation/story-5-4-coupled-delivery-2026-10-25/owner-decisions.json
after: [4]
refined: false
hitl: false
risk: high
---

# Verify the operational Secrets component independently

## Description

Give the Platform Maintainer one versioned command to check `EXT-SECRETS-BASE-1` through Dapr and OpenBao 2.6.2 without starting Host or the protection cohort. Deliver the executable, an offline preflight, a complete case inventory and a separate nine-field draft for Agents.

Verify this story offline. Only the maintainer can accept the record and later run the installed check. A successful preflight establishes only that the plan is complete for the supplied inputs.

## Requirements

- **R6 — Invocation.** Platform shall document literal offline and installed invocations from a clean Hexalith.Platform root at the verifier revision, including tool versions, sanitized inputs, outputs and exit meanings.
- **R6 — Inputs.** Platform shall supply a versioned manifest of sanitized immutable input references with expected digests from an independent source.
- **R6 — Preflight.** When given a complete offline plan, the verifier shall list each versioned [Secrets case](../operational-control-plane.md#secrets-cases) with its transport, exercised dependencies, expected outcome and required evidence.
- **R6 — Isolation.** During preflight the verifier shall perform zero live operations, including credential acquisition.
- **R6 — Refusal.** If the plan or a required input is incomplete, ambiguous, stale, substituted, self-certified or bundled, then the verifier shall exit nonzero before live effects with a safe reason identifying the failed check.
- **R6 — Execution.** When authorized for installed verification, the verifier shall exercise the operational adapter and scoped Agents observer out of process through the pinned real services independently of bundled qualification.
- **R6 — Authority.** If current inventory and independent effective workload grants disagree or cannot be confirmed through completion, then the verifier shall reject any successful read classification.
- **R6 — Observation.** If the authenticated scope or UTC observation is invalid or stale, then the verifier shall reject a positive Provider result.
- **R13 — Provenance.** Platform shall supply a reproducible comparison of the selected source roots, toolchain, resolved Release graph and expected artifacts for the Secrets installation.
- **R13 — Drift.** If an actual loaded identity is missing or differs from its accepted pin, then the verifier shall reject the run.
- **R14 — Submission.** Platform shall prepare all [nine fields](../EXT-SECRETS-BASE-1-owner-response-2026-12-27.md#nine-field-return) for this ID with supporting sources or an explicit gap and accountable contributor for each missing item.
- **R14 — Status.** Until the named maintainer explicitly accepts all nine complete fields in the Agents register with a date and source link, Platform shall report `Uncommitted`.
- **R14 — Reacceptance.** If the owner, artifact, target, behavior, command or evidence level changes, then Platform shall treat the record as `Uncommitted` pending renewed acceptance.
- **R14 — Authority.** Unless the authenticated named owner invokes the registered command for the accepted ID, exact installation and pinned inputs, the verifier shall refuse live execution.
- **R14 — Dependencies.** If any additional dependency exercised by a case fails the [execution rules](../operational-control-plane.md#commitment-and-execution), then the verifier shall stop before live effects.
- **R6 — Receipt.** When an installed run finishes, the verifier shall issue a sanitized receipt binding the run to its harness and environment identities, target and input digests, UTC interval, individual outcomes, persisted end state and evidence links.
- **R6 — Completeness.** Unless each required case has exactly one passing result with independently verifiable evidence from the same installed run, the verifier shall withhold a passing receipt.

## Invariants & Boundaries

- C1 — owner contracts through Dapr. C2 — separate evidence levels. INV-1 — MVP, pins and continuity. INV-2 — readiness and legacy refusals. INV-3 — safe diagnostics.
- No direct backend access, Provider inference, content execution, persisted Host replay, decision issuance or advanced custody. Preserve default refusals, the old qualifier, dropped 12.2, the preservation gap and all [consumer gates](../operational-control-plane.md#consumer-boundary).
- No live access, deployment, grants, operational recovery, owner-form or register edits in this story. No candidate, availability or Level 5 claim. Story 12.9 compares owners’ receipts on one installation.

## Verification

### Offline acceptance

From a clean checkout, run the delivered preflight exactly as documented with the supplied synthetic plan, network disabled and no credentials. Use `run-with-temp` for disposable inputs and outputs. Capture exit status, sanitized output, case IDs and call counts. For each negative, change one item from a passing control. Test execution eligibility separately from plan completeness. No offline result authorizes a live call.

| Case | Exercise | Required result |
| --- | --- | --- |
| A · R6, C2 | Compare the printed inventory to the case groups below. Remove, duplicate, disable or replace one required case. | Complete plan exits 0 as offline only. Each mutation exits nonzero. No credentials, service calls, installed receipt or status change. |
| B · R6, R13 | Compare public references against independently supplied expected digests. Change the Dapr transport, image, inventory, authority, trust anchor, profile byte, version window, workload policy, observer contract or case plan. Recompute the packet’s own digests. | Each substitution fails preflight. Reject retained October inventory, the reversed operator grant and old cohort packets. Preserve historical timestamp bytes. |
| C · R13 | Reproduce the [installation comparison](../operational-control-plane.md#one-installation) for participating processes. Change the Agents root, Builds catalog, transitive package hash, extension API, loaded assembly, image or installed profile. | Record explicit roots and revisions, SDK, resolved packages and hashes. Refuse silent sibling fallback or unexplained differences at preflight. Reject later drift at receipt review even after a previous pass. |
| D · R14 | Model a complete, dated, registered `Committed` record. Keep owner and command valid but decline acceptance or leave the record `Uncommitted`. Omit a field, date or source, change each reacceptance field, substitute the caller or supply a self-approved command. | Only the exact registered model passes the eligibility check. Declined and uncommitted records block all live effects. An invalid caller cannot run an otherwise valid plan. No decision writes. |
| E · R14 | Model no extra calls, then an exact-target passing `Available` peer. Try missing, `Uncommitted`, failed, wrong-target and merely `Committed` peers. | The first two pass the dependency check. All negative cases stop before live calls. Derive dependencies from actual case operations, including any gateway calls. A package reference alone adds no runtime dependency. |
| F · R14 | Model mutually dependent `Committed` peers with a separately approved and registered joint procedure. Change the participants, owners, targets, inputs, commands, order or pass criteria. | Only the complete matching model clears offline eligibility. No joint procedure is currently approved. |
| G · R6, R13 | Validate a complete synthetic receipt against an independent case list. Mix runs, alter an evidence link or digest, omit a persisted observation, duplicate a result or supply failed, skipped, stale, simulated or refusal-only evidence. | The complete control passes offline receipt validation, including positive controls and expected refusals. Reject each mutation. No synthetic receipt qualifies as installed proof. |
| H · R13, R14 | Compare the draft with the [owner response](../EXT-SECRETS-BASE-1-owner-response-2026-12-27.md#work-before-approval). Resolve each supplied public reference. | A complete submission requires an immutable delivery and verifier, a date supported by overlapping owner windows through evidence delivery, and the executable contract with independent pins. Mark unsupported values `TBD`. Keep the draft `Uncommitted`. |

### Offline tests of the installed command

Exercise the command’s case handlers in an isolated test harness. Substitute only external services and owner inputs. The installed invocation must reject synthetic authority before any live effect. Check the calls and independent readbacks against the linked expectations. Demonstrate that each positive control reaches the adapter and that an incorrect reply fails the case. Trace the same handlers to the real transport. A stub, unconditional refusal, replayed fixture or wrapper around the bundled qualifier fails acceptance.

| Group | Required observations |
| --- | --- |
| R6 · [D1–D3](story-resolve-operational-keys-and-opaque-provider-references-thro.md#verification) | Exact profile, canonical HMAC-SHA-256 and fixed-time comparison. Check 300/301 s lifetime, 30/31 s skew and exclusive expiry. Test retained key eligibility at 599/600 s separately from delivery expiry. Enforce technical expiry, immediate revocation, 86400 s recovery and exactly 604800 s retention. Redispatch with a fresh nonce, times, active key and tag preserves logical identity, ordered tuple, fingerprint and digest version. |
| R6 · K1–K3 and [M1–M6](story-verify-solooperatorv1-manifests-with-a-dedicated-system-key.md#verification) | Two tenants × envelope and digest, plus distinct system observation and manifest keys. Check exact versions, retained digests after rotation, RFC 8785 excluding only root `HmacTag`, malformed input, tampering, unknown versions and foreign or export keys. Require owner-confirmed wire vectors for installed reliance. |
| R6 · K4, C1 | Two hosts and two callers. Verify fresh challenged profile, inventory and access replies. Compare separate data and metadata-only identities, policies, leases, revocation and revisions through completion. Reject flat legacy replies, reused challenges or mismatched bindings. Failed preauthorization makes zero data reads. Revoke access or change revision during a read and require no successful result. Independently read back persisted versions, grant state and rotation or revocation effects. |
| R6 · P1–P5, S1 | Resolve the scoped `IProviderSecretReferenceObserver` without launching Host. Check caller, tenant, operation, Provider, model and opaque handle through rotation, revocation, outage and cancellation. Only UTC completion time and `Resolvable`, `Missing`, `Denied`, `Unresolved` or `Unavailable` leave the observer. Only a fresh positive supports `Configured`. Missing or absent handle means `NotConfigured` for selection and activation. Other failures mean `Unavailable`. No late positive after cancellation. |
| R6 · S2, INV-1–3 | Scan responses, exceptions, logs, traces, events, projections, Workflow state and retained evidence for synthetic key, credential, handle, vault location, content, personal data and raw error markers. Require zero leaks, inference or unintended writes. Compare pins, legacy contracts and readiness with the baseline. |

Record the exact offline command, revisions, tool versions, case outcomes, negative call assertions and sanitized scans. Label installed Level 4 **unverified**. Only a later authorized owner run can establish live results.

## References

- Parent — [Epic 12 requirements](../epic-enroll-the-agents-host-composition-ext-host-1.md#requirements), R6, R13 and R14
- Contract — [Owner prerequisites](../operational-control-plane.md#owner-prerequisites) and [input pins versus installed observations](../EXT-SECRETS-BASE-1-owner-response-2026-12-27.md#inputs-to-pin-and-evidence-to-collect-later)
- Inputs — [Platform owner form](../../../../../docs/implementation/story-5-4-coupled-delivery-2026-10-25/owner-decisions.json), `mvpOperationalInputs.currentOperationalProfile`
- Prerequisite — [12.4 offline result](story-resolve-operational-keys-and-opaque-provider-references-thro-result.md#operational-boundary), operational boundary and remaining blockers

## Notes

- **Installation gap.** The existing inventory endpoints return flat proofs. Compatible authenticated authorities and Agents wire agreement remain outstanding. All six current operational references are open. Separate intended profile and metadata workload pins from later UTC `Z`, effective grant, readiness and rotation evidence.
- **High risk of false availability.** Replay an otherwise valid receipt against a different harness digest while keeping the target and case list unchanged. Require rejection.
