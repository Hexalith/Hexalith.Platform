---
title: 'Record usable recovery points at one declared cut'
type: feature
ticket: 7
created: '2026-12-05'
status: built
baseline_revision: '66149a49c20195a6a951c26a78ece0437b2838bc'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - docs/contracts/recovery-hook-v1.md
  - docs/contracts/attempt-store-v1.md
  - docs/contracts/staging-evidence-policy-v2.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** R2 (restore from usable points), R10 (recovery point and freshness), R13 (cut identity).

**Problem:** A successful backup job does not show that production can be restored. An operator needs one independently verified set across modules and shared dependencies at a declared cut.

**Approach:** Record immutable off-site metadata for the exact verified set. Bind a retained-data attempt to its own newly cut point, and preserve the point and its chain while recovery or reset can still need it.

**Decision:** Build and verify the recorder and guards now through trusted adapter interfaces and synthetic tests. Leave production use unavailable until 8.4–8.6 supply the inventory, chains and independent custody, the Keycloak lag policy and durable export evidence are available, and executor and reference authorities are connected and qualified.

## Boundaries & Constraints

**Always:** Owner protocols establish what each position means and its relation to the cut. Derive completeness from independently trusted inventory and evidence, not from the point's own claims. Use independent key custody and retain no key material. Refuse on unavailable or inconsistent authority.

**Never:** Substitute raw snapshots, timestamps alone, successful jobs or a restored Memories register for current proof. Do not absorb inventory, backup production or custody provisioning (8.4–8.6), monitoring (8.8), recovery execution and qualification (8.9–8.17), or G2 opening (8.19).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| R2, R10, R13 | Record a backup run | Exact inventory and class positions for one cut, verified compatible release/config/profile and Memories population/sequence | Record binds all identities, typed positions, immutable artifact versions, coverage and verification evidence | Refuse missing, extra, duplicate, mismatched or unproven members |
| R10 | Verify at write time | Native or allowlisted chain, exact artifact bytes and independent test decrypt | Publish usable metadata only after verified checksums, lineage/continuity, and test decrypt, then confirm exact off-site record | Refuse failed checks or unconfirmed write |
| R10 | Cover keys | Referenced generations and current surviving tombstone evidence | Cover every generation unless current proof of intentional erasure matches known lineage | Unexplained omission, unknown lineage or inconsistent erasure makes the point unusable |
| R10 | Bound export lag | Trusted policy plus durable Keycloak export frontier for this cut | Record lag and its bound | Refuse missing, inconclusive or over-bound evidence |
| R2, R10 | Prune | Open recovery, pending named recovery or unadopted staging reset reference, including same-candidate rerun | Preserve referenced points and their transitive artifacts; keep earliest pre-write point since last verified reset | Unknown, stale or concurrent reference change cannot authorize deletion |

</frozen-after-approval>

## Code Map

- `docs/contracts/recovery-hook-v1.md` and `eng/recovery-contract/validate.py` — reuse cut shape and `positions` identity rules. The hook validator performs offline conformance, not owner or provider verification.
- `src/Hexalith.Platform.AttemptStore/AttemptStore.cs` — `ReadAsync` supplies the verified holder and current epoch. Builds' `AttemptRecord` owns first mutation and entry timing. No recovery-point reference index or production mutation gate exists here.
- `_bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md` — Recovery point and freshness, retained-data precondition 9 and Recovery sequence step 3 govern acceptance.
- `docs/implementation/identity-event-capture-lag-measurement-proposal.md` records the missing ratified lag policy and exporter observations. `eng/staging-secrets/VERIFICATION-RECOVERY.md` and `eng/recovery-preparation/` document preparation and narrower artifact verification only.

## Tasks & Acceptance

**Execution**

- [x] `docs/contracts/recovery-point-v1.md` — define the exact metadata and trusted verification inputs, immutable publication semantics, attempt binding and concurrent pin/delete rules.
- [x] `eng/recovery-contract/recovery_point.py` — build the provider-neutral recorder and verifier. Consume trusted inventory and typed owner evidence, verify exact artifact chains and independent decrypt through the owning adapters, and require confirmed off-site write/readback.
- [x] `eng/recovery-contract/recovery_point.py` — enforce attempt binding and guarded pruning through the trusted authority seams. Protect shared ancestors still needed by any retained point.
- [x] `eng/recovery-contract/test_recovery_point.py` and `eng/recovery-contract/README.md` — exercise a complete synthetic cut plus the refusal matrix and document provider obligations.

**Acceptance criteria**

- R2, R10, R13 — When called for an approved retained-data attempt, including compatible G1 repair, the recorder shall require a point cut after acquisition for that exact production instance, attempt and current epoch, with verification and confirmed metadata before first mutation.
- R2, R10 — When evaluating eligibility at the trusted executor boundary, the guard shall refuse pre-lock, periodic, stale-epoch, post-mutation or cross-attempt evidence and refuse unavailable point or authority. Exercise this path with synthetic adapters without enabling production use.

## Implementation Notes

- Added the provider-neutral recorder, immutable v1 metadata contract, first-effect guard, and revision-fenced pruning. No hosted adapter or production mutation path was enabled.
- Matrix audit passed. Complete cut and manifest checks cover inventory and positions. Exact artifact, decrypt and immutable readback checks cover publication. Current tombstone and lineage tests cover key omissions. Export tests cover the ratified bound and durable frontier. Reference tests cover mixed selections, earliest staging pre-writes, shared ancestors and stale revisions. Attempt tests cover post-lock binding, takeover and first effect.
- Verification passed all 132 recovery-contract tests and checked whitespace. Left the unrelated Rancher story edit untouched.
- Post-review verification passed all 135 recovery-contract tests and whitespace checks, including new cases for exact-byte reconciliation, conflicting staging cuts, and rejection of extended metadata.
- Handoff: Story 8.8 must monitor confirmed v1 metadata and verify current key coverage without key access. Story 8.16 must qualify the attempt-bound guard with real executor and reference authority. The executor must be connected and qualified before any approved retained-data attempt, including a compatible G1 repair. The ticket store declined a note on this entry because it already has a plan, so the handoff is retained here.

## Plan Change Log

## Review Triage Log

Quick pass — high 1, medium 2, low 0, false 1, maybe-false 0.

| Finding | Verdict | Route | Evidence and action |
|---|---|---|---|
| Keycloak database omitted from point when omitted from both proposal and inventory | false | reject | The verifier compares against independently enrolled inventory, which the contract explicitly requires to include the Keycloak database as well as export. Removing a unit only from the proposal is refused. Removing it from the enrolled inventory changes the trusted input and violates the 8.4 adapter obligation. The frontier does not replace an inventoried backup, and the synthetic scope supplies no authority enrollment. |
| Uncertain publication cannot be reconciled by rerunning the recorder with fresh verification time | medium | patch | The store accepts exact-content replays and denies a new payload at an immutable cut key. Verification time changes on a fresh invocation. Clarify that the store reconciles uncertain creation using the exact bytes within the adapter or through its own pending operation, and verify recovery from a lost acknowledgment without replacing bytes. |
| Contradictory time for one staging pre-write across candidate windows | high | patch | Only the reset anchor is currently checked across windows. The same cut can have different reported times and displace the true earliest protected point; compare cut identity and time across all windows before any deletion. |
| Authority dataclass subclasses extend retained metadata | medium | patch | Recursive serialization includes subclass fields and exact readback preserves rather than filters the bytes. Reject extended authority record types before producing closed metadata and test that the store remains unchanged. |

## Design Notes

Keep the point format adjacent to the recovery-hook contract without changing the existing hook wire schema. Require executor serialization and atomic reference checks at the effect boundary. A separately read snapshot of the holder or pin list is not authority for a later mutation or delete. Record provider evidence references instead of accepting applicant-supplied success flags.

## Verification

- `run-with-temp bash -c 'UV_PROJECT_ENVIRONMENT="$TMPDIR/recovery-contract-venv" uv run --locked --project eng/recovery-contract python -B -m unittest discover -s eng/recovery-contract -p "test_*.py"'` — point refusal matrix and existing hook tests pass.
- `git diff --check` — no whitespace errors.
