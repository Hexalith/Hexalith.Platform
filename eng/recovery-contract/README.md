# Recovery contract conformance tooling

The [normative contract](../../docs/contracts/recovery-hook-v1.md) and
[Draft 2020-12 schema](../../schemas/hexalith.recovery-hook.v1.json) define version
`1.0.0`. This Python 3.11+ CLI uses locked `jsonschema` and its required
`rfc3339-validator` date-time checker. It checks
wire shape, IDs, typed positions, dependencies, ordering, retry identity, result
gates and independently supplied authority bindings. It performs no live work.

From the repository root, reproduce the checks with uv:

```bash
uv sync --locked --project eng/recovery-contract
uv run --locked --project eng/recovery-contract python -m unittest discover -s eng/recovery-contract -p 'test_*.py'
uv run --locked --project eng/recovery-contract python eng/recovery-contract/validate.py \
  eng/recovery-contract/fixtures/valid-chain.json \
  --context eng/recovery-contract/fixtures/expected-context.json \
  --commit-context eng/recovery-contract/fixtures/expected-commit-context.json
git diff --check
```

The valid chain produces exactly:

```json
{"conformant":true,"outcome":"complete","reopeningEligible":true,"runtimeQualified":false}
```

Full chain validation requires both independent contexts. The invocation context
represents the expected admission authority, and the commit context represents
current authority at completion. Both are separate files; consumers MUST populate
them from trusted state, never copy assertions out of the submitted request.
All deliveries and commits are checked. The commit snapshot follows the results
in time, and its changed epoch invalidates the chain. A single offline snapshot
cannot prove current authority at each actual runtime operation.

For a standalone declaration, invocation, result, context or chain shape check:

```bash
uv run --locked --project eng/recovery-contract python eng/recovery-contract/validate.py \
  eng/recovery-contract/fixtures/result.json --schema-only
```

That mode reports `outcome: shape-valid`, with both reopening eligibility and
runtime qualification false. The schema carries every rule a single record can
express. ID uniqueness within arrays, phase-dependent rules (position due phases,
premature gate and reopening claims) and all cross-record semantics need full
chain validation.

The CLI writes one compact JSON report to stdout. Success is deterministic;
diagnostics contain stable codes and never reflect JSON values, property names,
paths or library exception messages. Exit codes are:

| Code | Meaning |
| --- | --- |
| 0 | Complete offline conformance, or explicitly requested shape validation. A complete chain can still have reopening eligibility false when reissue is pending or final module gates withhold eligibility. |
| 2 | Refusal: malformed JSON (including duplicate keys or nonfinite numbers), unsupported version, invalid shape, identity/authority mismatch or other cross-record contradiction. |
| 3 | Structurally and semantically conforming chain with `failed`, `incomplete` or `unqualified` outcome; reopening is blocked. |

All files in `fixtures/` are **synthetic offline examples**. None is release,
authentication, fencing or recovery-qualification evidence. They retain only
credential references and binding metadata, never credential values. The valid
chain includes all three recovery classes, scoped opaque EventStore/Memories
positions, dependency ordering and a custody fence. `declaration.json`,
`invocation.json` and `result.json` are individual shape examples extracted from
that chain. The matrix rows map to fixtures as follows: `valid-chain.json` is the
conforming chain, `invalid-shape.json` the invalid shape, `takeover-context.json`
the authority mismatch, and `incomplete-chain.json` and `failed-chain.json` the
incomplete recovery. Tests also derive unqualified, in-place, retry,
replay-exception, cycle and mismatch cases from the valid chain.

To exercise independent epoch takeover, replace the commit-context argument with
`eng/recovery-contract/fixtures/takeover-context.json`; expect exit 2 and
`commit-context-changed`. Replace the chain path with `incomplete-chain.json` or
`failed-chain.json` while keeping the normal contexts; expect exit 3 and the
explicit preserved outcome. `invalid-shape.json --schema-only` returns exit 2.

Consumers remain responsible for exact release/version selection and retention,
module-specific position proofs, qualification of declarations/evidence, private
endpoint routing, authenticated issuer/credential validation, workload/custody
isolation, current-attempt reads at every retry and atomic guarded commit,
authority fencing, idempotency, and all operator reopening gates. The wire
metadata and offline contexts implement none of those controls. This directory
does not integrate with release records or publication workflows.

## Recovery inventory intake

[Recovery inventory v1](../../docs/contracts/recovery-inventory-v1.md) defines
the release-bound census and exact-cut handoff. The `recovery_inventory.py`
Python API verifies a submission against independently supplied Administrator
deployment and owner evidence before producing an `Inventory` for the
recorder's `CutAuthority.inventory`. An inventory scope is not a cut position,
and surviving authorities are fenced outside backup units. No hosted adapter
is connected and there is no inventory CLI or new hook or point wire format.

For [single-operator backup custody](../../docs/contracts/recovery-inventory-v1.md#single-operator-backup-custody),
the Administrator enrolls separate backup and verification access per unit in
`Deployment.single_operator_custody`. The custodian adapter must supply both
`test_decrypt` and [verified restore evidence](../../docs/contracts/recovery-point-v1.md#single-operator-restore-evidence)
for the exact chain. See the synthetic Keycloak example in
`test_recovery_inventory.py`. The recorder only verifies evidence and never
initiates a restore.

The [production evidence handoff](../../docs/contracts/recovery-inventory-v1.md#current-production-handoff--unqualified)
lists the missing owner and Administrator evidence. Do not derive deployed
membership from composition snapshots, historical restores, synthetic examples
or the backup proposal. The production inventory is unqualified.

The disposable conformance command below also runs the inventory refusal matrix
and synthetic recorder handoff. It covers shared dependencies omitted from
both the submission and proposal, distinct Rancher recovery scopes, independent
management custody, and rejected mixed or unproven backup coverage.

## Recovery point recorder and guards

[Recovery point v1](../../docs/contracts/recovery-point-v1.md) defines a
separate metadata format that reuses the hook cut shape. The provider-neutral
`recovery_point.py` Python API records a verified cut, gates the first mutation
of an approved retained-data attempt and prunes through a trusted reference
authority. It is not a backup job, CLI, runtime integration or restore executor.

Adapters must independently resolve the cut, authorized inventory and typed
owner proofs. The artifact adapter must validate complete native or allowlisted
chains and stream exact immutable off-site versions. Independent custody must
verify decryptability and key-backup coverage without exporting any key material.
Key lineage, current surviving tombstones and the ratified policy and durable
Keycloak frontier must come from their current authorities, not restored state
or submitted claims.

The point store is create-only and must coordinate complete dependency
registration and strong exact readback. The executor must coordinate the live
attempt holder, epoch and first-mutation state with a durable reference and the
actual effect. Pruning must read the authoritative, complete retained graph and
references, then compare and exclude the exact versions at deletion under the
same authority. A snapshot check followed by an unguarded write or delete is
insufficient. These protocols express provider obligations, not established
hosting or provider qualification.

Reproduce the synthetic refusal matrix and existing hook tests in a disposable
environment from the repository root:

```bash
run-with-temp bash -c 'UV_PROJECT_ENVIRONMENT="$TMPDIR/recovery-contract-venv" uv run --locked --project eng/recovery-contract python -B -m unittest discover -s eng/recovery-contract -p "test_*.py"'
git diff --check
```

The synthetic suite covers an exact cut and its proof bindings, tampered or
missing chains, independent custody, lineage and erasure, lag and immutable
readback, pre-lock and cross-attempt refusal, first-effect races, shared
ancestors and concurrent pin/delete safety. None of these tests enables
production use or supplies the operational or owner evidence needed to do so.
