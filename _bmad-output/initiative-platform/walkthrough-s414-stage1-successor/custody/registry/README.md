# Story 4.14 · Offline registry prototype

**Authorization 25 · December 15, 2026 · Synthetic only · Stage 1 held**

**The result was `held-missing-coverage`.** The registry recorded all 24 operations over eight dummy objects. A clean history and an owner policy change followed by a reversal produced identical registry rows when the source omitted both changes. Neither history can be accepted without an independent guarantee of complete coverage.

This [prototype](registry.py) reuses the [audit fixture](../audit/test_audit_model.py) and [version and correlation checks](../audit/audit_model.py). It has one fixed synthetic run, no live adapter, no signer and no command-line inputs. The [test suite](test_registry.py) and [review record](review.json) document what was exercised. The prior review packages remain unchanged.

## State transitions

| Step | Evidence required to advance | Interruption behavior |
|---|---|---|
| Record intent | Serialize the next index, scope, run, actor, action, resource and creation condition or exact read version. Commit the intent digest and compare the acknowledgement. | A missing or mismatched acknowledgement prevents invocation. A committed pending intent blocks replay, including after reopening the database. |
| Record outcome | Preserve the unique transaction ID, returned version and digest of the normalized operation. Recheck the policy generation. | An effect without a committed outcome remains unresolved. A failed result transaction rolls back its fields together. No automatic retry occurs. |
| Acknowledge outcome | Match the committed intent, transaction, version and result digest before enabling the next index. | A lost result acknowledgement can be reconciled against the exact committed row. Confirmation never invokes the operation again. |
| Close primary evidence | Require all 12 primary operations, the original source checkpoints and the independently correlated phase digest. | The four closing objects cannot start with an incomplete primary interval. Each reader checks the version recorded by creation and exact dummy bytes. |
| Record final disposition | Reconcile both phases and recheck all rows, policy generation and deadline under one SQLite write transaction. Commit the disposition and digest together. | A rollback leaves both unset. Loss of the final acknowledgement leaves a single committed disposition that cannot be replaced through the registry. |

## Run locally

From the repository root, run

```sh
run-with-temp python3 -I -B _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/registry/registry.py
run-with-temp python3 -I -B _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/registry/test_registry.py -v
```

The demonstration uses in-memory SQLite. The tests create disposable databases, including a second connection for contention and a fresh connection after interruption. All times are simulated. The automatic path always leaves the missing-coverage hold in place. A test-only positive control supplies an invented complete checkpoint to exercise finalization. Even that result leaves every operational authorization false.

## What remains unproved

- The logical registry, provider and readers share a test process. A SQLite transaction serializes participating writers only. It cannot stop an external policy change or detect a source that hides one. The second-writer test observes lock contention. It gives no assurance that an external monitor can keep up.
- The mock archive exists only in memory. Reopening tests check persistent journal state and replay refusal. They do not recover an external object or establish durable independent custody. A production recovery procedure would need authoritative version evidence and an explicit review of any unresolved effect.
- This fixture supplies trusted expected bytes, version summaries, source digests, role labels and schedules. There is no independent attestation, authenticated clock, immutable registry storage or protection against a privileged database editor. The synthetic completeness input is deliberately unauthenticated.
- The [15-minute maximum](../AUDIT-FEASIBILITY-20261215.md#decision-deadline) still covers the entire decision. The [17 access checks](../provisioning/verification.draft.json) remain unexecuted. No changes were made to the [successor prerequisites](../../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#prerequisites-for-a-new-packet).

## Next Administrator decision

Seek a provider determination on the [four outstanding evidence questions](../AUDIT-FEASIBILITY-20261215.md#evidence-needed-from-a-provider) for Paris. Scope any separately authorized inquiry to published service capabilities and the required timing and retention. Exclude project, account and cluster identifiers, credentials, internal evidence and attachments. A reply is input to a feasibility review. It grants no provisioning, qualification, issuance or stage authority.
