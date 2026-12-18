---
title: "Story 4.14 · N = 43 timing budget and engineering-effort model (draft)"
status: draft
version: 0.1.0-draft
created: "2026-12-18"
updated: "2026-12-18"
story: "4.14"
operationalStatus: illustrative-unmeasured-held
authorizationGranted: false
liveTestsRun: 0
offlinePrototypeAuthorized: false
---

# Story 4.14 · `N = 43` timing budget and engineering-effort model (draft)

**Status: `draft` · Illustrative and unmeasured (`illustrativeNotMeasured: true`).** Addresses findings **H-03** (900-second budget realism and missing `N = 43` operation math) and **M-04** (missing engineering-effort estimate). This model is **not** a measured timing receipt and grants no authorization.

---

## 1. Reference inventory size (`N = 43`)

Measured directly from [test_staging_stage1_receipt_trust.py](../../../../../eng/staging-foundation/test_staging_stage1_receipt_trust.py) via `evidence_files()` ([staging_stage1_receipt_trust.py](../../../../../eng/staging-foundation/staging_stage1_receipt_trust.py#L138-L171)):

| Phase | Object count | Breakdown | Logical archive ops (`3×`) |
| --- | ---: | --- | ---: |
| Primary | **43** | Policy (1), packet (1), Stage 1 decision + sig (2), readback (1), validation (1), apply receipt (1), `permissions.json` containing all 257 SubjectAccessReviews (1), `preDryRun` + `preCreate` (2), workloads (2), apply/observer statements + sigs (4), plan + 5 manifests (6), issuance decision/sig/readback/inputs/target/allowed-signers (6), prior custody + 4 fence files (5), recovery attestation + sig (2), target + inputs + 6 pinned repo files (8) | **129** (43 creates, 43 version GETs, 43 retention GETs) |
| Seal (closing) | **4** | `audit.json`, `inventory.json`, `witness.json`, `witness.sig` | **12** (4 creates, 4 version GETs, 4 retention GETs) |
| **Total** | **47** | Real runs with extra prior-credential `fenceEvidence` or `prerequisiteEvidence` may reach **45–55** | **141** |

- **Admission caps required:** Set explicit `N_MAX = 60` primary objects and `M_MAX = 6` self-hosted fenceable authorities in the run contract; refuse runs exceeding either cap at `RESERVE`.
- **Direct S3 readback & inventory overhead (added by C-03 / H-10):**
  - Closing-only direct readback: `4` objects × `3` S3 calls (`HeadObject`, `GetObjectVersion`, `GetObjectRetention`) = `12` calls.
  - Full primary + closing direct readback: `47` objects × `3` = `141` calls (parallelizable with bounded concurrency `K`).
  - Full-run-prefix `ListObjectVersions`: `1–2` paginated calls in Stage 1 (`2–4` in qualification, before + after `CTRL-CONFLICT-01`).

---

## 2. Hop-count math (129 primary + 12 seal archive ops)

Per logical **create** (8 sequential hops when unpipelined):
1. `client → R` (`POST /intents`, plus synchronous external anchor = +1 cross-cloud hop, or `9` total if anchored to GCP; `8` shown below for local/regional anchor, and `9` noted in sensitivity)
2. `client → recorder → engine` (`PUT /objects/{key}`)
3. `engine → PG standby` (`PENDING` reserve, `remote_apply`)
4. `engine → S3` (`PutObject` with `If-None-Match: *`)
5. `engine → S3` (`HeadObject` — required for `Last-Modified` / metadata)
6. `engine → S3` (`GetObjectRetention` — required for Object Lock metadata)
7. `engine → PG standby` (`PUBLISHED` commit, `remote_apply` + `flush_lsn`)
8. `recorder → R` (`POST /captures`)

Per logical **read** (`GetObject` or `GetObjectRetention`, 6 sequential hops when unpipelined):
1. `client → R` (`POST /intents`)
2. `client → recorder → engine` (`GET`)
3. `engine → PG standby` (`PENDING` reserve)
4. `engine → S3` (`GetObject` or `GetObjectRetention`)
5. `engine → PG standby` (`PUBLISHED` commit)
6. `recorder → R` (`POST /captures`)

### Primary phase (43 creates + 86 reads = 129 ops)

- **Strictly sequential (`K = 1`):** `43 × 8 + 86 × 6 = 344 + 516 =` **860 sequential hops** (plus `129` cross-cloud anchor hops = `989` if every single intent synchronously hits GCP `europe-west9`).
- **Bounded pipelining (`K = 8` concurrent in-flight creates, then `K = 8` concurrent reads; batched intent/anchor reservation per phase-wave):** `ceil(43 / 8) = 6` create waves (`6 × 7 = 42` hops, excluding batched intents) + `ceil(86 / 8) = 11` read waves (`11 × 5 = 55` hops) ≈ **~100–130 critical-path hops** (including 1–2 batched intent reservations, subject to PG connection-pool and S3/KMS rate limits).

| Mode (129 primary ops, *before* cutoffs, GCS writes, or direct readbacks) | Critical-path hops | @ `80 ms`/hop (optimistic) | @ `140 ms`/hop (typical cross-AZ/TLS) | @ `200 ms`/hop (degraded) |
| --- | ---: | ---: | ---: | ---: |
| Strictly sequential (`K = 1`, no external intent anchor) | 860 | **68.8 s** | **120.4 s** | **172.0 s** |
| Strictly sequential (`K = 1`, +129 GCP intent anchors) | 989 | **79.1 s** | **138.5 s** | **197.8 s** |
| Bounded pipeline (`K = 4`, batched wave intents) | ~210 | **16.8 s** | **29.4 s** | **42.0 s** |
| Bounded pipeline (`K = 8`, batched wave intents) | ~120 | **9.6 s** | **16.8 s** | **24.0 s** |

*(Note: cross-cloud `eu-west-3` ↔ `europe-west9` RTT is small in Paris — typically a few ms to tens of ms — so TLS handshakes without connection reuse, PG synchronous `remote_apply`, KMS calls, and HSM signing dominate per-hop latency rather than speed-of-light distance. Exact numbers must be measured.)*

### Seal phase (4 creates + 8 reads = 12 ops)

- Ordering requires `audit.json` create → `inventory.json` create → `witness` signing → `witness.json` + `witness.sig` creates (`3` sequential waves even with pipelining), then `8` seal reads (`K = 4` → `2` waves) + `4` direct S3 readbacks (`K = 4` → `1` wave):
  - Strictly sequential (`K = 1`): `4 × 8 + 8 × 6 = 80` hops (`6.4–16.0 s` at `80–200 ms`/hop).
  - Pipelined (`K = 4`): ~`40` critical-path hops (`3.2–8.0 s`).

### Cutoffs, GCS dual-writes, and dual-call `auditVersionReader` readbacks

For each closure challenge (`S` streams: `requests`, `operations/recorder`, `security-refusals`, plus `M` control authorities):
- Challenge → drain → PG commit + sign → GCS `insert` range (`g1`) → GCS `insert` ack (`g2`) → `auditVersionReader` `alt=json` (`g1`) + `alt=media` (`g1`) + `alt=json` (`g2`) + `alt=media` (`g2`) + sign readback ≈ **~10 sequential hops per stream** (parallelized across streams `S`, wait on slowest stream: `~1.0–3.0 s` normal, `~5–15 s` with mild delay, plus drain latency).

---

## 3. Segment budget comparison (`900 s` pinned vs. rebalanced vs. `DEC-05` extended)

| Segment | V1 pinned (`900 s`) | V2 draft rebalanced (`900 s`) | Indicative `DEC-05` extended (`1800 s`)* | Key cost drivers inside segment |
| --- | ---: | ---: | ---: | --- |
| 1. `RESERVE`, `observe-target`, render/plan/validate, offline human review & signing, `BIND_SCOPE` | 120 s | **180 s** *(still tight)* | **720 s** (incl. 600 s calm human review + air-gap transfer) | ~45+ sequential `kubectl` calls (`20 s` per-call cap in `staging_stage1_prep.py:172` = 900 s worst case if un-clamped), packet edit, air-gap transfer, exact-byte review of 4 RBAC objects, hardware-key `ssh-keygen -Y sign`, return transfer. |
| 2. Apply (`2× pre-submit`, 4 dry-runs, 4 creates), apply sign, **early apply-bundle deposit**, observer (257 SARs), observer sign, `validate-readback` | 240 s | **210 s** | **270 s** | `2 × 16` list calls + bracketing, 4 dry-runs, 4 creates, 3–5 apply-bundle uploads before observer starts, 257 SARs (must be bounded-parallel or kept fast; sequential at 100 ms = 25.7 s, at 500 ms = 128.5 s), `validate-readback` (~0.4–2 s). |
| 3. Primary reconciliation (remaining primary creates + reads), direct S3 readback, primary cutoffs, GCS dual-writes, `D` dual-call readbacks | 145 s | **160 s** | **240 s** | **Requires `K >= 4` pipelining.** Strictly sequential `K = 1` consumes `69–198 s` before cutoffs or direct readbacks and overflows 145 s. |
| 4. Seal (12 ops: `audit` → `inventory` → witness sign → `witness` + `sig`), seal + direct S3 readbacks, `ListObjectVersions`, permanent close, final request/recorder closure | 145 s | **60 s** | **120 s** | Only 12 archive ops (`~3–16 s`), witness signing, 12 direct S3 calls, `ListObjectVersions`, permanent close, and 2–3 cutoff streams. |
| 5. Control fences (`M <= 6`), raw-envelope verification, Step 3 commit, GCS dual-write, dual `D` readbacks, Step 4 `ACK_PENDING_TIME → ACKNOWLEDGED`, final cert archive, `Release` | 100 s | **140 s** | **210 s** | Parallel across `M <= 6` self-hosted authorities (external cloud IAM propagation drain occurs **pre-window** before `RESERVE`, not inside Segment 5!). Includes `2ε` wait if wall-clock check kept. |
| **Subtotal planned work** | **750 s** | **750 s** | **1560 s** | |
| **Uncertainty & variance reserve** | **150 s** | **150 s** | **240 s** | Covers clock uncertainty `2ε`, transient jitter, and bounded **lost-response lookup** only (NOT manual PG failover or custody recovery). |
| **Outer ceiling** | **900 s** | **900 s** | **1800 s** | *Changing `900 s` requires a separate `DEC-05` update to `staging_stage1_prep.py` `FRESHNESS`.* |

### Critical timing conclusions

1. **Sequential `K = 1` is non-viable inside `900 s`:** On `N = 43`, `K = 1` eats `69–198 s` for primary archive ops alone before cutoffs, GCS writes, direct readbacks, or jitter. Bounded pipelining (`K = 4..8`) with batched wave intents is required.
2. **Segment 1 is the #1 operational risk inside `900 s`:** Even at `180 s`, asking a sole operator to inspect `observe-target`, transfer a packet to an offline terminal, genuinely verify exact bytes of four cluster RBAC grants, sign with a hardware key, transfer back, and execute `BIND_SCOPE` before `windowStartUtc` pressures the operator into skipping real review. `DEC-05` should strongly consider extending `FRESHNESS` or splitting pre-rendered manifest review from the live collision-check freshness timer.
3. **Subprocess & HTTP timeout clamping:** Every external call (`kubectl`, S3, GCS, KMS, HSM, registry, engine) must set `timeout = min(per_op_cap, D - now.upper - remaining_reserve)` rather than static `20 s` timeouts (`staging_stage1_prep.py:172`).
4. **Separate timed rehearsal:** A small-marker qualification run (e.g., 4–8 synthetic objects) proves access denials and `CTRL-CONFLICT-01` only; it **cannot** produce `measuredTimingBudgetReceiptN43Plus`. Run a dedicated `N >= 43` synthetic rehearsal (normal, delayed delivery, and lost-response lookup) before recommending qualification acceptance.

---

## 4. Engineering-effort estimate & phased offline prototype plan (M-04)

> **Unmeasured planning estimate** for a single experienced engineer (sole contributor). Excludes cloud-provider account setup, legal/support inquiries, and live qualification execution. Does **not** authorize starting any phase.

| Phase | Scope | Estimated effort (person-days) | Exit gate |
| --- | --- | ---: | --- |
| **Phase 0 · Decisions & formal check** | Administrator decisions `DEC-01`–`DEC-05`; finalize `implementation-spec-pack.draft.md`; commission v2 authority map & checklist; update `check_authority_package.py` to assert all 4 SHA-256 pins; write & run **TLA+ / TLC** model for all 7 invariants (including `P = C`, `P = R`, partial `Prepare`, `R` loss, emergency invalidation). | **5–10 d** | Signed `DEC-01`–`DEC-05` (or negative-feasibility exit); zero TLC invariant violations. |
| **Phase 1 · Shared crypto & canonical library** | RFC 8785 JCS serializer (no floats/NaN), `hexalith-s414-env-v2` envelope signer/verifier (Ed25519 + optional ECDSA per `DEC-03`), 26 purpose tags, `v<sha256>` helper (pre-hash `null`/`latest` reject), `pid-`/`tx-` generators, `CLOCK_BOOTTIME` + NTS/Marzullo wrapper, cross-language golden vectors (C# ↔ Python). | **5–8 d** | Golden-vector parity tests pass across both languages; 4 KB KMS input check passes. |
| **Phase 2 · Offline fixture & validator alignment** | Extend `signed_audit.py` (or write v2 verifier) for 3-stream intent/source/recorder join, multi-partition, `txid != protectedId`, child rows, and non-200 refusals/conflicts; fix 4 divergences in `signed_registry.py`; align `audit_model.py` (`runs/` keys) and `staging_stage1_receipt_trust.py` / `staging_stage1_successor.py` per `DEC-04`/`DEC-05`. | **8–12 d** | All existing + new unit/refusal tests pass under `run-with-temp` with zero skips. |
| **Phase 3 · Four-service offline prototype** | Build `protected-run-registry`, `object-engine`, `audit-custody`, and `protected-client-recorder` plus `archiveDirectReadbackReader` / `archiveVersionInventoryReader` / `auditVersionReader` against local PostgreSQL 18 primary+standby and local S3/GCS contract mocks (strictly offline, ephemeral test keys). | **25–40 d** | End-to-end `N = 47` synthetic run, `K = 4..8` pipelining, and fault-injection suite (crash post-`PutObject`, crash pre-ack, rollback no-equivocation, `UNLOCKED_REFUSAL`, partial `Prepare`, lost/late `Release`, emergency race, simulated engine fabrication caught by direct S3 readback, `boot_id` change, deadline crossing). |
| **Phase 4 · Policy templates & negative-test harness** | Concrete draft AWS (bucket/KMS/SCP) and GCP (IAM/Bucket Lock/Org Policy/KMS/VPC-SC) IaC templates; fork `store-plan.draft.json` & `check_package.py`; offline policy-linter/simulator checks for 17 + 44 negative cases and `CTRL-BOOTSTRAP-01..06`. | **6–10 d** | Draft policies pass static/offline validation; forked provisioning package passes consistency checks; pinned v1 artifacts unchanged. |
| **Total (through offline prototype)** | | **49–80 person-days** (~10–16 weeks solo) | Independent verifier re-review before any `DEC-06` provider-replacement or provisioning proposal. |

*(Ongoing operational burden post-provisioning — maintaining 3 separate PostgreSQL 18 primary/standby pairs with STONITH, 4 hardened services, 2 cloud organizations, 6 bootstrap runbooks, 15+ concrete hardware-backed signing keys, and recovery drills — is not included above and should be weighed explicitly in `DEC-01`/`DEC-02` against simpler alternatives.)*
