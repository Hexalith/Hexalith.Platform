---
title: 'Build the recovery inventory'
type: feature
ticket: 4
created: '2026-12-05'
status: built
baseline_revision: 'be54a5fc558ee837b70737ea408d985e70983259'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - docs/contracts/recovery-hook-v1.md
  - docs/contracts/recovery-point-v1.md
  - eng/cluster-management/RANCHER.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** R2 (restore production from usable points), R10 (backup coverage), FR-9 (production state), AR-40 (recovery inventory).

**Problem:** A point can match every proposed backup yet omit state or authority that production needs. The owner catalog is not a deployed roster or evidence of recoverability.

**Approach:** Define and verify a release-bound inventory supplied by module owners and Administrator operations. Feed only a verified inventory to the recovery-point recorder. Publish the evidence handoff with the current production gaps explicit.

## Boundaries & Constraints

**Always:** Bind evidence to the exact target, release, configuration and resolved profile, and bind the recorder projection to its trusted cut. Resolve owner and Administrator evidence independently of the submission. Accept no credential or key material in inventory records. EventStore history is not proof of another module's recovery.

**Never:** Infer a production roster or clean bill of health from local composition, an empty owner declaration, a historical restore or synthetic tests. Do not execute live changes or absorb chains (8.5), key custody provisioning (8.6), point verification (8.7), the recovery drill (8.17) or G2 (8.19).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| R2, R10 | Module census | Exact deployed roster and authenticated owner state, erasure and integrity declarations | Cover authoritative databases, files and config, rebuild and live state by class and named owner, or explicit owner-attested statelessness | Refuse unknown coverage, missing or extra entries, duplicate IDs and scope or evidence mismatches |
| R10 | Shared census | Baseline controls plus exact dependency and environment instances independently enumerated | Cover Keycloak DB and export, each OpenBao, production access and revocations, release and recovery records, and Rancher dependencies with survival or restoration evidence | Refuse omissions even if the backup proposal omits the same dependency |
| R10 | Surviving authority | Authority and owner evidence or required independent custody | Each survivor has one named fence-and-reissue owner and procedure | Refuse missing, conflicting or unverified authority or custody |
| R10 | Backup unit | One declared class and owner, with optional incidental rebuild state | Incidental rebuild state must have owner-verified discard on restore, and is not unit coverage | Refuse mixed primary coverage, captured live-only state or unproven discard |

</frozen-after-approval>

## Code Map

- `eng/recovery-contract/recovery_point.py` — `CutAuthority.inventory`, `Inventory`, `Unit` and `Recorder._positions/_units` are the handoff. Preserve the existing hook and point wire formats.
- `eng/recovery-contract/validate.py` — reuse stable `Refusal` codes and typed position checks. `eng/recovery-contract/test_recovery_point.py` has synthetic recorder adapters.
- `src/Hexalith.Platform.Composition/Declarations/` — generated owner inputs, not production coverage. EventStore, Memories, Parties, Projects and McpCli have empty lifecycle inventories. The other entries describe rebuild state only, and the snapshots supply no recovery or fence hooks.
- `docs/contracts/hosted-profile-binding-v2.md` — precedent for independently enumerated profile coverage. `eng/staging-secrets/MISSING-INPUTS.md` and `eng/cluster-management/RANCHER.md` record outstanding operator inputs and the limits of historical evidence.

## Tasks & Acceptance

**Execution**

- [x] `docs/contracts/recovery-inventory-v1.md` — specify exact input, authority and membership rules, a shared dependency baseline and per-instance expansion, and the operator evidence checklist. Include surviving backup/custody stores, registry, record store, tombstone mirror, event-export sink and owner-declared external providers. Record current owner and Administrator evidence gaps, required proof and responsible roles.
- [x] `eng/recovery-contract/recovery_inventory.py` — add a provider-neutral validator and exact-cut projection to existing `Inventory`. Enforce complete membership from trusted scope and owner declarations, resolve scoped proof for survival/restore and fence/custody, and refuse invalid backup-unit membership. Do not connect a hosted adapter.
- [x] `eng/recovery-contract/test_recovery_inventory.py` — cover the matrix and one end-to-end synthetic recorder handoff, including omission from both inventory and proposal and mistaken Rancher substitutability.
- [x] `eng/recovery-contract/README.md` and `docs/contracts/recovery-point-v1.md` — link the intake, conformance and unqualified production handoff.

**Acceptance Criteria**

- R10 — When management recovery is inventoried, management-app resources and configuration, management-cluster native inputs, workload native data and downstream external etcd shall have distinct scopes and evidence. Management-backup decrypt configuration and keys, TLS and registration authority, and direct native access shall include independent Administrator and authorized deputy custody and fence/reissue proof requirements.
- R2, R10 — When a candidate inventory lacks the owner integrity/erasure inputs or independently verified deployment, survival/restore or authority evidence, it shall not yield an inventory for the recorder. Preparation may be retained, but the current production inventory shall remain unqualified until those inputs are supplied.

## Implementation Notes

- Added the closed intake records, independent deployment and owner evidence checks, exact-cut projection, and production evidence handoff. No hosted adapter or live change.
- Matrix audit passed in the full 149-test suite. Module census, typed positions, and explicit owner tests cover module scope. Shared baseline, distinct management scopes, and recorder tests cover independent coverage and joint omission. Evidence subjects, unique fences, and management custody tests cover surviving authority. Backup membership and discard tests cover single-class coverage. Whitespace checks passed.
- The concurrently changed Rancher story plan is outside 8.4 and was left untouched.
- All five quick-review findings were fixed. The final disposable suite passed all 153 tests, including 18 inventory tests. Whitespace checks passed for tracked and new files. Nothing was deferred from the review.

## Plan Change Log

## Review Triage Log

Quick pass — high 4, medium 1, low 0, false 0, maybe-false 0.

| Finding | Verdict | Route | Evidence and action |
|---|---|---|---|
| Discard proof accepted from the backup owner alone | high | patch | The fixture accepts EventStore's proof for Memories rebuild state. Require the exact existing discard proof from the captured state's owner. |
| Shared census substitutes for both mandatory owner declarations | high | patch | Required descriptor kinds are checked only after combining fragments. Prevent shared coverage from supplying EventStore and Memories builtin descriptors, so their independently signed owner fragments must supply them. |
| A restore claim can bypass named surviving-authority fences | high | patch | Registry, record store and export sink are explicit survivors in the architecture but can be marked restorable and thus avoid fence checks. Include them in the existing surviving store rule. |
| Rancher scope proofs reuse the same immutable reference | medium | patch | Recovery references are global but each fence resets the custody reference set. Apply the existing distinct-reference rule across management recovery, fence and custody proofs. |
| Ordinary unit can also capture tenant-key assets | high | patch | The designated unit is checked one way only. Refuse tenant-key primary membership for every other unit so the recorder cannot treat a second copy as ordinary. |

## Design Notes

Model inventory scope as distinct from cut positions. Not every fence authority is a backup unit. Carry only the verified descriptors and homogeneous units into the recorder, preserving the inventory evidence reference and the existing separate key and tombstone bindings.

## Verification

- `run-with-temp bash -c 'UV_PROJECT_ENVIRONMENT="$TMPDIR/recovery-contract-venv" uv run --locked --project eng/recovery-contract python -B -m unittest discover -s eng/recovery-contract -p "test_*.py"'` — inventory, recorder and hook conformance tests pass.
- `git diff --check` — no whitespace errors.
