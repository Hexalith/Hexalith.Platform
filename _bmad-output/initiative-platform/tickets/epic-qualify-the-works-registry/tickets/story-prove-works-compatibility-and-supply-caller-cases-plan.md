---
title: 'Prove Works compatibility and supply caller cases'
type: feature
ticket: 10
created: '2026-12-20'
status: built
baseline_revision: '56ec483194a6efc7481c750fb8d1a88c7e24e5c7'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: [docs/implementation/story-13-1-readiness.md, docs/implementation/story-13-1-operator-decision.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md, docs/contracts/candidate-and-attachment-policy-v1.md, docs/contracts/realm-contract-v1.md, _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md, ../works/docs/work-tree-shape-guard.md]
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E13-REQ-01, E13-REQ-02, E13-REQ-06, INV-1, INV-2, INV-3, INV-4

Malformed commands can masquerade as policy denials. Supply reusable typed caller cases and independently test compatibility of the selected Works writer against the historical reader.

## Boundaries & Constraints

**Always:** Preserve INV-1 authority, INV-2 deployment guards, INV-3 value-free evidence and INV-4 Works topology ownership. Use inert isolated copies and exact source identities.

**Never:** Change domain semantics, frozen fixtures, CI or dependencies. No credentials, listeners, provisioning, live dispatch, publication, activation or race. Leave 13.11 package rehearsal and 13.12 caller execution separate. Keep 6.1 in progress, 6.2 and 13.2 on hold, Step 5b NO-GO.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected behavior | Failure handling |
|---|---|---|---|---|
| E13-REQ-01, INV-4 | Each isolated start | Proposal 1 tenant, q131-s1 or q131-s2, subject and message identities | Create, assign and claim task, create separate parent, request one child at work-tree/registry | Reject identity or state mismatch |
| E13-REQ-01, INV-1 | Public policy | 20 concrete types, parented Create, wrong targets | Four allowed intents, sixteen excluded, six protected legs denied | Reject address before payload access and private shapes before dispatch |
| E13-REQ-02, INV-2 | Two binaries | Four additive shapes and eleven additions | Old bytes survive, old reader drops authorization and lacks additions | Exclude old readers |
| E13-REQ-06, INV-3 | Drift | Bad source, missing vector, incomplete fence or unexpected result | Withhold clearance | Nonzero exit with sanitized source and check IDs |

</frozen-after-approval>

## Code Map

Paths are relative to Works. After approval, branch from `../works` at `baseline_revision` in a durable worktree (tree `c62691883b626344174f9bec94fe8536ea1ff193`). Compared with [Epic 13's detached Works](../epic-qualify-the-works-registry.md#source-inventory), product and golden sources match. Record changes to CI, documentation, test runtime pins and ten gitlinks, including Builds 6.22.2 → 6.22.4. Preserve detached checkouts and shared indexes.

- `src/Hexalith.Works.Server/Aggregates/` owns RegistryUiCommandPolicy, pure handlers and RegistryEffectEvidence.Translate. Reuse replay from WorkTreeAggregateTests. Replace its preclaimed parent with a Created parent and set `SuspendParentUntilChildCompletes=false`.
- `src/Hexalith.Works/` owns Routing/WorksCatalogDeclarations.CommandTypes, WorksCatalogAdapters.Create, Recovery/WorksRecoveryEventDecoder and both EventStore aggregate wrappers. Keep host references out of Server.

## Tasks & Acceptance

- [x] `src/Hexalith.Works.Server/Aggregates/RegistryUiCaller{Case,Cases}.cs` — expose typed in-memory factories and independent expected outcomes. Bind the same subject and sdk415-tree-q131-01, fresh messages, matching domains, start-specific task/parent/child IDs and valid ExecutorBinding.
- [x] `tests/Hexalith.Works.UnitTests/RegistryUiCommandPolicyTests.cs` — round-trip all types with concrete options-free writers and EventStorePayloadSerialization.Options. Count reads and dispatches around AllowsAddress and Allows. Cover malformed addresses, valid mismatched targets and parented Create with and without authorization.
- [x] `tests/Hexalith.Works.IntegrationTests/SchemaEvolution/WorkTreeGoldenTests.cs` — match cases to declarations and adapters. Exercise WorkItemEventStoreAggregate and WorkTreeEventStoreAggregate with ordinary envelopes, Development depth 32 and quota one. Require all six trusted commands to throw UnauthorizedAccessException without mutation. Replay translated effects separately through pure handlers at actual envelope positions. Check WorkTreeGolden membership with GoldenCorpusFiles.AssertMatches.
- [x] `scripts/verify-registry-g5.py` and `scripts/registry-g5/` — verify clean explicit revisions, trees, Builds and loaded assemblies. Run separate Release processes against each compiled host without starting it. Compare validators and catalogs both ways. Generate historical CreateWorkItem and SpawnChild from WorkItemV1Catalog. Check these and WorkItemCreated and ChildSpawned against frozen command and event bytes. Reverse with fenced samples. Check Web and discriminator corpora. Require six missing-field refusals, six occurrence vectors and protected ingress.
- [x] `scripts/tests/test_verify_registry_g5.py` and `docs/work-tree-shape-guard.md` — test source, vector, inventory and redaction failures. Document reproduction and mandatory rerun on final released inputs.

**Acceptance criteria**

- E13-REQ-01 WHEN either sequence completes, the independent task shall be InProgress.
- E13-REQ-01 WHEN replay finishes, the Registry shall contain exactly one Attached edge from the separate parent to its child.
- E13-REQ-01 IF any excluded type fails its serializer round-trip, the denial shall receive no credit.
- E13-REQ-02 WHEN reading historical bytes, the successor shall reproduce them exactly without inferring authorization or a Registry edge.
- E13-REQ-02 WHEN reading fenced bytes, the historical reader shall retain prior fields alone and lack five new commands and six new events.
- E13-REQ-06 IF any required result differs, G5 shall exit nonzero with sanitized source and check IDs and withhold writer clearance.

## Implementation Notes

The approved successor branch already exists in `../works-registry-13-10` with concurrent changes to the caller factory and tests. Preserve it as read-only. Integrate its existing work into the requesting Works checkout `../works` at the identical baseline for this implementation, leaving changes unstaged. Use disposable, isolated copies for verification including any local Git snapshots needed to test an explicit candidate. Do not edit the plan while implementing.

### Isolated successor result

The approved branch `feat/registry-13-10` in `../works-registry-13-10` has its own verified implementation. The review fixes are in Works `f52027da10aa4ae0c4f3f605bd77339b50854c4d`, tree `b037631a07285e673344f9fba36027774b764fd8`. This evidence applies only to that commit. The separate work in `../works` requires its own verification. Select one source before package rehearsal.

On .NET SDK 11.0.100 the isolated Release run passed 15 policy cases, 22 golden cases, four harness refusal cases and 11 Python checks with zero skips. G5 passed both directions with EventStore 7.0.1 and 7.4.0. The independent task reached InProgress and each isolated Registry replay attached exactly one child. Mismatched source, an untracked input and a missing frozen CreateWorkItem fixture each produced a sanitized refusal. Keep old readers excluded and repeat G5 against the final released inputs. Writer clearance remains withheld. Story 13.2 and Step 5b remain on hold.

### Requesting Works checkout result

The unstaged implementation in `../works` was verified independently using an isolated Git snapshot `3fd6a33d10225e70d314634628fe216fc174cb36`, tree `7240150df0c51ea92c7c5fc58882dddfa89cc755`. The snapshot commit was disposable. The source patch reproduces this tree from the plan baseline. All five review corrections passed. The driver also validates full occurrence arguments, compares canonical intents across versions, identifies missing fixtures before or after a local commit and waits for child processes.

Release on SDK 11.0.100 passed 919 unit tests including the 15 policy rows, 65 offline integration tests including 22 golden and four harness refusal rows, and 13 Python controls. Zero skips. Both G5 directions, Ruff and patch checks passed. The wrong source and missing fixture controls exited 1. This evidence grants no clearance. Select one source and repeat G5 with the final released inputs.

## Plan Change Log

## Review Triage Log

Quick inspection of the requesting Works checkout identified five corrections, all scoped to the offline cases and probes. Two high and three medium, with no deferred findings.

| Finding | Verdict | Evidence and correction |
| --- | --- | --- |
| Runtime discovery | high | Patch. Direct factory calls did not check the assembly adapter registration. The combined handler list could mask a missing work-tree inventory entry. Check both registrations and domain coverage. |
| Cross-version operations | high | Patch. A valid local digest alone cannot detect an unexpected peer schema change. Compare stable operations and exercise payload and target binding with the typed adapters. |
| Historical parent replay | medium | Patch. Translation refusal leaves the parent fold untested. Apply ChildSpawned to matching historical parent state and check bookkeeping. |
| Replaced test arguments | medium | Patch. Counts could conceal a lost normalization, address or ambiguous-member case. Bind the discovered arguments to the expected inventory. |
| Invalid subject | medium | Patch. PartyId forwards an aggregate validation exception containing input. Replace it with a fixed refusal and test for disclosure. |

### Isolated Works successor review

The quick review of `feat/registry-13-10` covers the separate committed successor `906d6d5173d25fd69b00ec2053ed3b265e93b093`. The two offline reports for that revision matched. Review identified two high and three medium findings. All five are local corrections to the verification code.

| Finding | Verdict | Evidence and correction |
| --- | --- | --- |
| Operation and adapter comparison | high | Patch. ValidateOperationContract checks for JSON objects. Compare stable peer operations and canonical intent results, including the actual host registrations. |
| Historical Web parent | medium | Patch. The writer sample has no parent. The Web sample has a parent whose preservation and lack of Registry authority need explicit checks. |
| Theory identity | high | Patch. Counts and distinct display names still allow substitute arguments. Match the exact starts, refusals and occurrence vectors. |
| Failure identifiers | medium | Patch. Directory and count errors can hide the affected fixture or method. Return only known failing identifiers. |
| Job cleanup | medium | Patch. The direct process timeout could leave compiler children alive during scratch cleanup. Wait synchronously under the job wrapper. |

All five corrections passed verification with no deferrals. The successor also checks subject error redaction and excluded work addresses. The factory now returns a fixed error because AggregateIdentity can include a malformed party ID in its exception.

## Design Notes

Pin historical Works `7e7d622e746625ea7df54068b8acf1de0dd7a47a`, tree `c41b46eacf559ff591ef993316c224c1c6badb29`. Export rehearsal Builds `bfa7787108f7abf82c518681b70740e893147e99` into its isolated direct Builds path for EventStore 7.0.1. Record the gitlink's 7.1.0 separately. Use the successor’s own Builds gitlink and EventStore 7.4.0. Expect 15 → 20 intents, RequestChild public, SpawnChild now internal alongside four new internal commands. Fenced Create shares a public type.

## Verification

Run [ticket commands](story-prove-works-compatibility-and-supply-caller-cases.md#verification) and `python3 -B -m unittest discover -s scripts/tests -p test_verify_registry_g5.py` under [Epic conventions](../epic-qualify-the-works-registry.md#verification-conventions) in a clean successor copy under `run-with-temp bash -eu`. Include direct Platform and Parties, lock-verified HexalithBuildsPublishedToolRoot and WORKS_GOLDEN_SOURCE_ROOT. G5 must select WorksAppHostSmokeHarnessTests methods RegistryPrerequisiteRefusesBeforePreparingResources, RegistryCallsNeverFallBackToFixtureSigning and RegistryCallerCannotUseTheFixtureIssuer. Require exact discovery (12 policy, 17 golden, 4 refusal rows plus additions), zero skips. Keep raw output in scratch. Save only sanitized reports in fresh external `$EVIDENCE`. No CI or live acceptance.

## Code Review

### 2026-12-20

**Code review complete.** 0 decision-needed, 15 patch recommendations, 0 deferred, 8 rejected reports. Four independent reviewers identified one high, thirteen medium and one low finding after consolidation. All patches remain open. No implementation was changed.

**Recommendation for [13.11 · Package rehearsal](story-rehearse-the-released-registry-binding-offline.md).** Use `feat/registry-13-10` at `f52027da10aa4ae0c4f3f605bd77339b50854c4d` as the single Works base. It preserves all fifteen shared command samples byte for byte, checks exact Web parent and child identities and provides a reproducible checkout. Carry the useful additional controls from the unstaged implementation into a single reviewed successor. Resolve the catalog mismatch risk before relying on G5. Pin the resulting commit and rerun offline against that commit. Repeat G5 on final released inputs.

Both variants start at `56ec483194a6efc7481c750fb8d1a88c7e24e5c7`. The branch tree is `b037631a07285e673344f9fba36027774b764fd8`. The three modified and six untracked Works files over the base gitlinks reproduce `7240150df0c51ea92c7c5fc58882dddfa89cc755`. The fourteen local submodule differences are outside the story. The two retained reports match their own tree identities. This review used offline inspection only. Earlier runs grant no release, deployment or writer authority.

Locations below refer to Works at the branch unless marked unstaged. The same issue applies to both versions unless a difference is specified.

- [x] [Review][Patch] High · Check the complete operation and route identity [scripts/registry-g5/Probe.cs:183] — G5 joins on route ID alone. A new RequestChild operation with a changed domain and recomputed digest can pass while the SDK rejects the join. Require the SDK's version, kind, domain and discriminator agreement. Exercise a mismatched operation with a valid digest.
- [x] [Review][Patch] Medium · Compare fenced command intents [scripts/registry-g5/Probe.cs:57] — Shared samples are unfenced. Check both adapters on the same fenced CreateWorkItem and SpawnChild bytes. Vary only authorization and require a semantic change. Retain the unstaged ordering, added-member, target and retention checks on all twenty successor intents.
- [x] [Review][Patch] Medium · Anchor the five added policies independently [scripts/registry-g5/Probe.cs:54] — Each local adapter agrees with its own declaration by construction. Check reviewed policy, descriptor and operation identities. A change to RequestChild policy version alone must fail.
- [x] [Review][Patch] Medium · Verify the loaded discovery client [scripts/registry-g5/Probe.cs:42] — The three checked SDK assemblies omit EventStore.Client. Require the expected discovery assembly version and location in both processes. Check refusal of a mismatched client.
- [x] [Review][Patch] Medium · Extract the verified Builds archive [scripts/verify-registry-g5.py:221] — The branch opens the cache path again after hashing. Use the same verified bytes for extraction. Keep the unstaged lock mismatch control and cover replacement of the path between operations.
- [x] [Review][Patch] Medium · Recheck the inputs actually built [scripts/verify-registry-g5.py:310] — The last check inspects only the initiating checkout. Detect changed tracked inputs in the prepared copies, allowing only the specified historical Builds substitution. Exercise a scratch-only change.
- [x] [Review][Patch] Medium · Bound the effective offline restore configuration [scripts/verify-registry-g5.py:231] — The inherited home can supply independent audit sources. Require local inputs for restore and audits and refuse unavailable data. Check with an inert configuration naming a nonlocal source, without making requests.
- [x] [Review][Patch] Medium · Keep independent Web expectations [unstaged scripts/registry-g5/Probe.cs:251] — A round-trip can reproduce an already incorrect first decode. Retain the branch's exact Web parent, child, no-authorization and bookkeeping assertions alongside the unstaged Web round-trip and historical writer replay.
- [x] [Review][Patch] Medium · Check assignment before claim [tests/Hexalith.Works.IntegrationTests/SchemaEvolution/WorkTreeGoldenTests.cs:346] — Claim overwrites the assignment binding. Verify both steps with a second valid subject on each start and require a wrong assignee to fail.
- [x] [Review][Patch] Medium · Establish valid excluded inputs independently [tests/Hexalith.Works.UnitTests/RegistryUiCommandPolicyTests.cs:112] — A zero progress delta would round-trip and earn denial credit despite domain rejection. Check generated excluded commands against appropriate isolated state, including a positive progress control.
- [x] [Review][Patch] Medium · Cover ordinary parented creation without proof [tests/Hexalith.Works.IntegrationTests/SchemaEvolution/WorkTreeGoldenTests.cs:406] — The wrapper test selects only the authorized shape. Check both parented forms for ordinary refusal and unchanged state before trusted replay on both starts.
- [x] [Review][Patch] Medium · Require both cross-reads for a successful report [scripts/verify-registry-g5.py:250] — Both calls exist, but the report is fixed. Exercise each reader failing or missing after successful writes. Require a directional refusal without success claims.
- [x] [Review][Patch] Medium · Keep known vector identifiers in failures [scripts/verify-registry-g5.py:260] — A missing exchange file can report only `vectors`. A catalog or corpus failure can report only a stage. Return the source, phase and known failing check while keeping unexpected names and raw output private.
- [x] [Review][Patch] Medium · Distinguish reader policy from deployment evidence [scripts/verify-registry-g5.py:325] — Mark old readers incompatible and exclusion required. The offline result cannot attest fleet composition. Keep writer clearance withheld.
- [x] [Review][Patch] Low · Retain exact sample comparisons [unstaged scripts/registry-g5/Probe.cs:194] — The unstaged summary drops raw bytes for twelve commands without standalone exact fixtures. Keep the branch's scratch-only byte comparison so a property reorder remains observable.

#### Rejected

- False · The policy test's counters exercise the owner predicates as planned. Gateway access ordering belongs to Platform.
- False · Successful replay through pure handlers follows the plan. Positive authenticated delivery has a separate boundary.
- Low · A process timeout requires reliable group supervision and cleanup. Synchronous waiting preserves the approved cleanup behavior.
- False · The unstaged reproduction guide explicitly requires a clean successor. The branch supplies a more complete preparation example.
- False · A second observation about archive reads describes the same deliberate separation between the Works checks and gateway observation.
- False · Realm renewal and live restart evidence are excluded from this offline story.
- False · Only the successor has Registry fences and occurrence vectors. The historical comparison covers shared contracts and expected incompatibilities.
- False · Refusing to use a dirty checkout as a committed candidate enforces the source requirement.

### 2026-12-24 · Review resolution

All fifteen corrections are present in the separate Works review checkout at base `f52027da10aa4ae0c4f3f605bd77339b50854c4d`. The uncommitted six-file patch has SHA-256 `ba029f33c3fe4a26d5bcb665ae77450bc1642056087fe27e1d11e3d7f50c62f0`. Preserve the other Works variants separately.

In isolated offline copies the 19 verifier tests and both cross-reads passed. The pinned Platform dependency failed the cached NuGet audit on YamlDotNet 18.1.1 (NU1903). A second disposable build selected only YamlDotNet 18.1.2 from the current Builds catalog. The exact inventories passed with 15 policy, 22 golden and four refusal cases. Both source copies, the historical tree and the direct dependencies were rechecked. This run changed no shipping dependency.

The G5 entry point still refuses the uncommitted candidate with `source.dirty`. Obtain clean reviewed sources, reconcile the audit finding and rerun G5 on those exact inputs. The offline checks grant no fleet, writer or release clearance.
