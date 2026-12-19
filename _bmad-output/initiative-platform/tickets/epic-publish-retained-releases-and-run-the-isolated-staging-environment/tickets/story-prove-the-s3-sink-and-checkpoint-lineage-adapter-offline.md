---
id: 33
type: story
title: "Prove the S3 sink and checkpoint-lineage adapter offline"
parent: epic-publish-retained-releases-and-run-the-isolated-staging-environment
covers: [R3, R15]
invariants: [C1, C2, C3]
context:
  - infrastructure/identity-event-exporter/README.md
  - infrastructure/identity-event-exporter/evidence/staging-intended.json
  - infrastructure/identity-event-exporter/evidence/isolated-offline.json
  - infrastructure/identity-event-exporter/preflight/README.md
  - infrastructure/identity-event-exporter/preflight/attempt-manifest.draft.json
  - docs/contracts/attempt-store-v1.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prepare-the-isolated-identity-event-measurement-preflight-offline.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/administrator-review-s430-measurement-preflight.md
after: [29, 30]
refined: true
hitl: false
risk: high
---

# Prove the S3 sink and checkpoint-lineage adapter offline

## Description

Deliver and verify a bounded offline S3 provider adapter and fenced checkpoint publisher against a fresh disposable versioned S3 fixture using the accepted Story 4.29 protocol. Return two independent reproducible captures and an in-memory withheld Story 4.30 preflight handoff for rows 6 and 7 for separate Administrator review.

## Requirements

- **R3 — Isolation.** IF a target falls outside the fresh disposable S3 fixture, THEN the harness shall refuse it before contact.
- **R3 — Role separation.** The fixture shall separate create-only object writes, conditional head publication, and read-only version observation across distinct capabilities.
- **R15 — Conditional create.** WHEN writing an event or generation object, the S3 adapter shall send `If-None-Match: *` with an explicit SHA-256 checksum.
- **R15 — Version receipt.** IF a versioned create returns an empty or null version ID, THEN the S3 adapter shall refuse the receipt.
- **R15 — Exact readback.** WHEN reading a referenced object, the adapter shall fetch by exact version ID to verify canonical content against SHA-256.
- **R15 — Version inventory.** WHEN scanning the attempt prefix, the adapter shall walk paginated key and version markers while preserving delete-marker records.
- **R15 — Conditional conflict.** IF a conditional write receives a precondition or conflict error, THEN the adapter shall reconcile via scoped inventory before proceeding.
- **R15 — Uncertain write.** IF a write response is lost before acknowledgement, THEN the adapter shall stop unless exact readback proves the committed state.
- **R15 — Genesis head.** WHEN initializing an empty attempt prefix, the publisher shall create genesis head once via `If-None-Match: *`.
- **R15 — Head presence.** IF an existing prefix is reinitialized or a transition finds head absent, THEN the publisher shall refuse without mutating history.
- **R15 — Fenced head.** WHEN advancing the authoritative head, the publisher shall require a matching observed ETag, active writer fence, and exact predecessor.
- **R15 — Fenced takeover.** WHEN a successor takes over publication, the publisher shall advance the writer epoch through the same conditional head update.
- **R15 — Stale writer.** IF a stale writer submits a superseded epoch or ETag, THEN the publisher shall refuse the update without modifying history.
- **R15 — Empty-state restart.** WHEN the exporter restarts with empty local state, the publisher shall recover authoritative head and generation lineage from the store.
- **R15 — Wrong versions.** IF inventory or readback reveals a wrong version, delete marker, or unexplained object, THEN the verifier shall withhold frontier advancement.
- **R3 — Replay.** The verifier shall reproduce every decision from each of two independent sanitized captures with distinct attempt prefixes and epochs.
- **R3 — Integrity.** IF capture evidence is missing, altered, or exchanged between runs, THEN the verifier shall refuse replay.
- **R3 — Handoff.** The report shall distinguish demonstrated offline adapter claims from open custody claims for all eleven Story 4.30 rows 6–7 cases.

## Invariants & Boundaries

- Binding invariants: `C1` (module and infrastructure ownership), `C2` (offline component evidence vs acceptance), `C3` (isolation and non-functional guarantees).
- Keep the provider adapter isolated under `infrastructure/` without adding vendor SDK dependencies to `src/` or modifying Platform composition, Story 4.29's five retained artifacts, Story 4.30's ten historical pins, or Story 4.31/4.32 source evidence.
- Disable SDK write retries on conditional puts, treat ETags strictly as conditional validators while binding content integrity to explicit SHA-256 digests, and keep raw values and scratch private under `run-with-temp` with zero surviving disposable fixture resources.
- Exclude live AWS or Scaleway accounts, hosted or shared buckets, real KMS keys, production or staging credentials, IAM or bucket policy provisioning, failure-domain independence claims, live measurement, and all Story 4.14 archive or Stage 1 resources.
- Preserve all [preflight restrictions and downstream gates](story-prepare-the-isolated-identity-event-measurement-preflight-offline.md#invariants--boundaries): keep `ownerReview: "pending"`, all 12 Story 4.30 owner gaps open, independent monitor appointment pending, `runReady=false`, `ratifiedMaximumMs=null`, `frozenManifestSha256=null`, detached row #13 unset, and **Story 4.14 Stage 1 strictly on HOLD** (`17` outstanding access checks, Scaleway `fr-par` on HOLD, no replacement approved, all downstream gates closed).

## Verification

| Case | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| AC1 · Isolation & role separation | Supply a foreign endpoint, out-of-prefix key, head write from the object writer, or delete/put from the read-only observer. | Foreign target receives zero connections; unauthorized role or prefix action fails closed without mutating the store. | Negative unit and fixture isolation tests. |
| AC2 · Conditional creates, readback & pagination (Row 7) | Write events and generations with `If-None-Match: *`, SHA-256 checksum, `STANDARD`, and SSE-KMS parameters; inject empty/null version IDs, multi-page versions, and delete markers. | Valid writes return non-empty version IDs verified by exact `VersionId` readback; empty/null version IDs refuse; paginated `ListObjectVersions` walks both continuation markers and surfaces delete markers. | Offline disposable S3 fixture and negative tests. |
| AC3 · Conflicts & uncertain writes (Row 7) | Inject `412`/`409` conditional conflicts (including against a delete marker) and lost responses before acknowledgement on event, generation, and head writes with zero SDK retries. | Proven unique committed versions reconcile cleanly; lost head acknowledgements reconcile by walking prior head versions (accepting a committed transition even after a subsequent takeover); unprovable outcomes or delete-marker conflicts halt fail-closed without duplicate versions. | Deterministic fault-injection tests. |
| AC4 · Genesis, checkpoint lineage, restart & takeover (Row 6) | Provision genesis head via `If-None-Match: *`, attempt reinitialization and missing-head transitions, discard exporter local state and restart before commit, after commit before head CAS, and after head CAS, then run fenced takeover and a stale writer. | Genesis succeeds once on an empty prefix while reinitialization and missing-head transitions fail closed; clean restart recovers authoritative head and lineage from the store; takeover advances epoch via `If-Match` CAS; stale writers and reused tokens refuse with history intact. | Offline restart and concurrency fault tests. |
| AC5 · Wrong versions & unexplained objects (Row 6 & 7) | Point a generation or head at a wrong `VersionId`, mismatched SHA-256, non-unique key version, delete marker, or unexplained prefix object. | Publisher and independent read-only observer reject the tampered or unexplained state and hold the frontier at the last proven cut. | Negative lineage and observer replay tests. |
| AC6 · Reproducibility & Story 4.30 handoff | Capture two independent runs with distinct attempt prefixes and epochs; omit, alter, or swap capture records; exercise Story 4.30's preflight verifier in memory for rows 6 (`checkpoint-lineage-unproven`) and 7 (`durable-inventory-unproven`) plus `providerIdentities.sink`. | Both captures replay identically; tampered inputs fail closed; report covers all 5 row-6 claims (`lost-event-and-head-acks`, `empty-local-state-restart`, `stale-writers`, `wrong-versions`, `fenced-takeover`) and all 6 row-7 claims (`checksum-bound-conditional-create`, `exact-version-readback`, `version-and-delete-marker-pagination`, `fenced-head-publication`, `conditional-conflicts`, `uncertain-writes`) while partitioning offline adapter fields (`provider`, `headProtocol`, `generationLineage`, `durableCommit`) from open custody bindings (`sinkStoreId`, `checkpointStoreId`, `account`, `region`, `endpoint`, `bucket`, `prefix`, `kmsKeyRef`, `retention`) and keeping all 12 Story 4.30 gaps withheld. | Independent rehash, replay, and all five Story 4.30/4.14 offline boundary checks. |

Verify: Replay two independent captures against the disposable versioned S3 fixture, confirm lost event/head acknowledgements, empty-state restart, stale-writer fencing, and wrong-version/delete-marker refusals match expectations, and verify all 10 historical pins and Story 4.14 holds remain unchanged.

## References

- Parent — [Epic 4 requirements](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#requirements)
- S3 and checkpoint protocol — [Exporter persistence and publisher handoff](../../../../../infrastructure/identity-event-exporter/README.md#persistence-and-publisher-handoff)
- Owner evidence checklist — [Story 4.30 rows 6–7](story-prepare-the-isolated-identity-event-measurement-preflight-offline.md#owner-evidence-before-freeze)
- Preflight verifier — [Story 4.30 preflight README](../../../../../infrastructure/identity-event-exporter/preflight/README.md#preparing-binding-evidence-and-the-appointment)
- Staging-intended baseline — [Staging-intended settings](../../../../../infrastructure/identity-event-exporter/evidence/staging-intended.json)
- Conditional head CAS pattern — [Attempt store v1](../../../../../docs/contracts/attempt-store-v1.md#objects-and-conditional-writes)

## Notes

- Decision: 2026-12-19. Confirmed offline S3 wire-protocol scope (conditional headers, explicit SHA-256 checksums, `VersionId` readback, `NextKeyMarker`/`NextVersionIdMarker` pagination, delete markers, and SSE-KMS request metadata) against a fresh disposable local S3-compatible fixture (specific local fixture implementation left to the build plan). Live AWS/Scaleway account, region, bucket, KMS key custody, IAM/bucket policy enforcement, failure-domain independence, and Story 4.14 Stage 1 remain explicitly open or on HOLD in Story 4.30.
- Risk is high because a faulty conditional create, unverified version readback, or broken head CAS could conceal lost identity events or accept a stale writer in later capture-lag measurement. Additional check — replay an older valid head version after a fenced takeover and verify it cannot regress or fork the accepted lineage.
