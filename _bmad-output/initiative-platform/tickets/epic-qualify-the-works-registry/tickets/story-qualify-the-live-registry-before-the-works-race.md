---
id: 2
type: story
title: "Qualify the live Registry before the Works race"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-03, E13-REQ-04, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/works-host-parity.md, _bmad-output/initiative-platform/plan-works-registry-parent-admission.md, docs/contracts/candidate-and-attachment-policy-v1.md]
after: [1, 17, '2.1', '2.8', '2.14', '3.1', '3.2', '3.3']
refined: true
hitl: true
risk: high
---

# Qualify the live Registry before the Works race

## Description

With the approved caller and owner permission, Platform and EventStore demonstrate admission, fenced creation and replay independently. The joint review receives one hosted evidence set.

## Requirements

- **E13-REQ-03 — Admission:** WHEN preparing dispatch, Platform shall verify the selected source, package provenance, loaded binaries, catalogs and effective policy for both services.
- **E13-REQ-03 — Callbacks:** Platform shall verify SDK processing of both subscriptions in one observed Works process for the approved tenant.
- **E13-REQ-04 — Admission:** WHEN the writer processes a committed request, the remote actor shall admit only its addressed parent.
- **E13-REQ-04 — Creation:** WHEN a creation receipt is absent, EventStore shall enforce current authorization immediately before invocation.
- **E13-REQ-04 — Replay:** WHEN an exact successful submission returns after attachment and restart, EventStore shall replay the original receipt without reinvocation.
- **E13-REQ-04 — Proof:** Platform shall bind every observation to one hosted attempt in a dedicated deployment ledger.
- **E13-REQ-06 — Outage:** IF the actor cannot read authoritative evidence, THEN EventStore shall return retryable unavailability without a terminal receipt.
- **E13-REQ-06 — Refusal:** IF any required proof is absent or mismatched, THEN the deployment verifier shall exit unsuccessfully with deployment unqualified.

## Engineering work

Before launching, enforce the [shared prerequisites](../epic-qualify-the-works-registry.md#checks-before-live-work). Obtain the trusted gate's authenticated pending decision request **before** hosted qualification. Bind the exact policy, repository, module, decision kind, committed target and applicable head/base pair to the runner descriptor and result. Use disposable GitHub-hosted package-mode CI with unique run, job and attempt identities. Never relabel a diagnostic after the fact.

1. Extend the Registry qualification workflow and deployment verifier with an independently invocable live proof before Step 6. Document the exact command, inputs, outputs and negative tests. Keep the five GH88 diagnostics, published SDK preparation and owner checks separate. Preserve transport-only semantics and the existing deployment refusal until all live checks pass. Never invoke the host verifier's race path. Isolate historical fixture XML in its own artifact root.
2. Reuse the standalone two-start access check and approved flow from 13.1 in a fresh runner-owned Development deployment. Validate the [synchronized selection](../epic-qualify-the-works-registry.md#independent-review-and-hold-sequence), delivery, official stable tag and archive hashes, pinned Builds tool, Dapr toolchain and private profile. Run retained preflight with both starts healthy within 180 seconds each. Keep immutable archives and both receiver policies intact.
3. Observe two healthy Release starts with distinct managed PIDs over retained state. On each, record one Works writer, remote Platform EventStoreHost, Operations and Admin. Verify matching loaded Works.Server bytes, all executable hashes, schema 3 catalog digests, all 21 intents and adapters, seven Registry grants, exactly one revision-matched RegistryChildCreationEvidenceAdapter and one delegation verifier. Check mTLS, ACLs, broker scopes, dead letters, routes, audit before mutation, source floor, joint retention, tenant, depth and quota.
4. Drive real single-parent requests and controlled retries through deployed services. Use owner-supported controls for delayed delivery, lost acknowledgement and unavailable evidence. Require observable invocation counts, contiguous tenant-scoped actor histories, before/after heads, sequence, effect and receipt digests. If an observation needs unsupported owner instrumentation, report the exact missing capability and keep the gate closed.
5. Produce separate deployment XML, redacted observations, effective policy and SHA-256 ledger bound to the workflow run, attempt, source, builds, loaded files, commands, exits, timing and cleanup. Validate evidence independently at final closure. Reject substitutions, duplicate records, missing checks, skipped tests and mixed runs. Supply immutable hosted links and hashes to 13.3. Keep failures inspectable.

## Human approvals and actions

**Pending.** Platform and EventStore owners approve the live proof method, safe fault controls and actual hosted execution on the selected inputs. Works confirms the real producer and supported driver. Obtain authorized workflow dispatch and operator participation for fresh disposable access. No standing CI credentials. Record the approvals separately from results. If the hosted environment cannot honor 13.1 custody, stop before dispatch.

## Invariants & Boundaries

- INV-1 — Authority. No injected signing key, synthetic delegation, seeded authority or alternate issuer.
- INV-2 — Deployment. Require a physical clean direct Works checkout at the committed gitlink. Keep owner and declaration guards. Reject links, dirt, wrong revisions, extra writers, older Registry readers, incomplete catalogs, startup hooks, proof runtimes, injected assemblies and fixture callbacks.
- INV-3 — Evidence. No credit for local or development-feed runs, SDK marker tests, seeded diagnostics, preparation, preflight or a transport pass alone.
- INV-4 — Ownership. No two-parent race, canonical recovery output or joint acceptance in this story.

## Verification

Run the following matrix on the exact candidate. Compare persisted outcomes with observed dispatches. Distinguish failures before startup, refusals before issuance and denials at the remote actor.

| Case | Stimulus | Required observation |
| --- | --- | --- |
| E13-REQ-03 · Delivery | Deliver `work.events` to `/work/events` and `work-tree.events` to `/work-tree/events` | Only Works subscribes. On each start, both successful `EventStoreSubscriptionProcessed` callbacks bind to that start’s writer PID and tenant. Split PIDs, stale markers, skipped delivery, duplicate acknowledgements and replay alone fail. |
| E13-REQ-03 · Caller | Repeat the [December 27 caller matrix](../../../../../../works/_bmad-output/initiative-works/tickets/epic-authoritative-work-trees-and-child-recovery/tickets/story-one-parent-wins-the-child-result.md#p--platform-policy-caller-and-actor) on both starts | Require 55 rows per start, 24 inputs, first parented index 22 and 19 denied inputs. Direct UI submission of RecordChildConflict must produce zero dispatches or appends. |
| E13-REQ-04 · A1 | Attested `works` processes the original committed `work-tree/registry` ChildRequested at ordinal zero | Fresh `works.registry-admit` delegation to `work/AdmitChild`. Exactly one persisted ChildAdmitted on the requested same-tenant parent. Verify the original request and occurrence. |
| E13-REQ-04 · Retry | Repeat all seven purpose mappings including retained plans | Reread gap-free committed history. Verify fresh 60-second signed delegation for `eventstore-gateway` remotely. Preserve effect identity, SDK message and idempotency keys, source, causation, ordinal, target, canonical bytes, semantic and payload digests. |
| E13-REQ-06 · A2 | Missing authority, wrong workload, purpose, tenant, domain, command, target including another valid parent, altered request, message, sequence, ordinal, key or digest, missing or gapped source | Refuse false issuance. Independently reject invalid signature, expiry, audience and altered bindings at ingress. Check 401 for missing authentication and empty 403 where applicable. Zero unauthorized invocations or head advances on either parent or other targets. |
| E13-REQ-04 · C1 | Receipt miss with committed authorization at its precise sequence and current Creating | Match tenant, parent, child, reservation ID, fencing token and reserved payload digest. Observe one invocation, one WorkItemCreated, atomic metadata and durable receipt. Attach only on matching committed creation. |
| E13-REQ-06 · C1 stale miss | Delay a genuinely signed first delivery until after attachment with no receipt for that effect. Also test Reserved-only, released, superseded and each field changed independently | Prove absence before lookup and valid authentication. Deny before invocation or append. A different occurrence, expired token, ordinary refusal or receipt hit cannot satisfy this case. |
| E13-REQ-06 · C2 | Start with zero or duplicate adapters. Separately interrupt authoritative evidence access on a valid running actor | Invalid compositions refuse startup. Actor-level unavailable evidence returns retryable 503 with zero invocations, appends or terminal receipts. Verify recovery on retry. Startup failure alone cannot prove this. |
| E13-REQ-04 · C3 | Lose acknowledgement, attach, restart, renew authority and redeliver the exact successful submission | Receipt lookup precedes current-state evaluation. Compare original and replay hashes, replay flag, unchanged child head and one total creation. Quarantine same-key conflicts with original receipt and target intact. |
| E13-REQ-04 · Conflict | Reissue the signed `works.registry-conflict` effect for a committed refusal with the original and changed caller digests | Only the original parent receives `RecordChildConflict`. Replay returns the retained result with one conflict and unchanged head. An old refusal without the original digest grants no effect. Prove this independently of the race. |
| E13-REQ-04 · Policy | Equal child IDs in isolated tenants, foreign reference, default depth 32, owner-approved override, missing or invalid quota, then exhaust quota one | Separate streams and effects. Cross-tenant and excess-depth attempts reserve nothing. Missing positive quota fails closed. One authorized reservation survives exhaustion unchanged. Run controls in isolated contexts within this attempt without broadening the primary user's grants. |
| E13-REQ-06 · Closure | Remove a callback, replace a binary or ledger digest, or supply only fixture results | Nonzero deployment exit and explicit gap. No race execution or acceptance artifact. |

## References

- Parent — [Works Registry qualification](../epic-qualify-the-works-registry.md)
- Matrix — [Platform admission and creation plan](../../../plan-works-registry-parent-admission.md)
- Contracts — [Registry qualification](../../../../../docs/works-host-parity.md#registry-qualification-in-development), [candidate policy](../../../../../docs/contracts/candidate-and-attachment-policy-v1.md)

## Notes

High risk because synthetic evidence could mask an unauthorized append. Additionally cancel a run mid-restart and verify that cleanup leaves no active writer or reusable pass.
- Story 13.1 handoff in docs/works-host-parity.md, Registry access handoff for Story 13.2 — preserve the inert refusal on `--registry-access`. Require the separately approved `--registry-access-only` path, verified server custody, exact gateway enforcement and fresh two-start evidence. Obtain new access for any later hosted run.

- Hold · 2026-12-20. Do not start until 13.17 supplies verified closure, 13.1 receives a separate completion decision and the owner explicitly lifts the hold. Step 5b remains NO-GO.
