---
title: "Story 4.14 · Implementation-readiness specification pack (draft)"
status: draft
version: 0.1.0-draft
created: "2026-12-18"
updated: "2026-12-18"
story: "4.14"
operationalStatus: proposed-spec-uncommissioned-held
authorizationGranted: false
offlinePrototypeAuthorized: false
provisioningAuthorized: false
liveQualificationAuthorized: false
storageChangesAuthorized: false
signerEnrollmentAuthorized: false
credentialIssuanceAuthorized: false
liveAcceptance: false
stage1Released: false
timesheetsDeploymentAuthorized: false
applicationDeploymentAuthority: withheld
---

# Story 4.14 · Implementation-readiness specification pack (draft)

**Status: `draft` · Uncommissioned · All operational HOLDs remain active.** This companion specification defines the wire contracts, serialization, PostgreSQL 18 DDL, state-transition tables, GCS object vocabulary, draft cloud policies (`DRAFT — DO NOT APPLY`), cross-host evidence staging, and formal-verification invariants required to close findings **C-03–C-06**, **H-01–H-10**, **M-01**, **M-03**, and **M-04** before authorizing even an offline prototype.

Nothing in this file authorizes provisioning, deployment, credential issuance, or prototype execution, and it preserves all pinned v1 artifacts unchanged.

## Table of Contents

- [1. Transport, mTLS, and client-recorder topology](#1-transport-mtls-and-client-recorder-topology)
- [2. Wire APIs (four services)](#2-wire-apis-four-services)
- [3. Canonical serialization, signatures, and identifiers](#3-canonical-serialization-signatures-and-identifiers)
- [4. PostgreSQL 18 durability and DDL](#4-postgresql-18-durability-and-ddl)
- [5. State-transition tables and crash-recovery matrices](#5-state-transition-tables-and-crash-recovery-matrices)
- [6. Closed GCS path vocabulary and dual-object custody](#6-closed-gcs-path-vocabulary-and-dual-object-custody)
- [7. Timestamps, rounding, and clock bounds](#7-timestamps-rounding-and-clock-bounds)
- [8. Draft cloud policies (do not apply)](#8-draft-cloud-policies-do-not-apply)
- [9. Cross-host evidence distribution](#9-cross-host-evidence-distribution)
- [10. Formal state-machine verification invariants](#10-formal-state-machine-verification-invariants)

---

## 1. Transport, mTLS, and client-recorder topology

### Private endpoints and TLS verification (M-03)

- **AWS S3:** Route `archiveBackendEngine`, `archiveDirectReadbackReader`, and `archiveVersionInventoryReader` through a dedicated AWS **VPC Gateway/Interface Endpoint (PrivateLink)** in `eu-west-3` (not the public internet path to `A.s3.eu-west-3.amazonaws.com`).
- **Google Cloud Storage:** Route `auditCustody` and `auditVersionReader` through **Private Service Connect (PSC)** / regional `europe-west9` endpoints where supported, bounded by **VPC Service Controls**, rather than public global `storage.googleapis.com`.
- **TLS pinning:** Verify pinned **root CA trust stores** (Amazon Trust Services / Google Trust Services roots) plus exact SNI/hostname and `aws:SecureTransport: true`. **Do not pin rotating cloud leaf or intermediate certificates**, which break on automatic provider rotation.
- **Internal service links:** Use **TLS 1.3 mutual TLS (mTLS)** with short-lived certificates (TTL `<= 3600 s`, included in `D = min(...)`) issued by a private per-domain CA whose root is pinned in the public manifest.

### Double-hop mTLS + signed inner token for `protectedClientRecorder` (H-05)

An in-line proxy cannot inspect an end-to-end mTLS stream without either terminating TLS or sharing the client’s trust boundary. Use a **double-hop mTLS proxy with an end-to-end signed client inner token**:

1. **Client → `protectedClientRecorder` (hop 1 mTLS):** Client authenticates with its short-lived client cert and attaches a `X-S414-Client-Assertion` header — a signed compact envelope over `(runId, phase, index, protectedId, op, key, requestDigest, callerPrincipal, issuedAtBounds)` (or, for keyless `archiveIntake`, the registry-signed intent token bound to the client’s mTLS SPKI SHA-256).
2. **`protectedClientRecorder` → `object-engine` (hop 2 mTLS):** Recorder authenticates to the engine with the recorder’s own mTLS cert, forwards the verbatim client payload, registry-signed intent token, and client assertion (plus its own signed `X-S414-Hop1-Peer-Spki-Sha256` attestation over hop 1’s verified peer cert).
3. **Engine verification:** Engine verifies hop 2 mTLS is the pinned recorder, verifies the hop 1 SPKI matches the caller bound in the registry-signed intent token (and verifies the client signature when the client is a signing role), and processes the request.
4. **Response capture & dedupe:** Before returning the engine’s signed response to the client, the recorder computes `responseDigest = sha256(rawResponseBytes)`, records an entry in its own local hash-chained log (`recorder` stream), and synchronously posts the capture to `protectedRunRegistry` (`POST /v1/runs/{runId}/captures`).
   - **Retry/lookup deduplication:** Lookup calls (`GET /v1/operations/{protectedId}`) carry the same `protectedId`; if `responseDigest` matches the prior capture, the recorder marks `duplicateLookup: true` and does not double-count it; if `responseDigest` **differs**, the recorder persists both envelopes as an authenticated contradiction and triggers `TERMINAL_HOLD`.
   - **Crash before capture submission:** On restart, the recorder replays unsubmitted local-log captures before allowing the next intent index to advance (`protectedRunRegistry` rejects `index + 1` until `index` has a confirmed capture when operating sequentially, or rejects phase close until every acknowledged intent has a capture when pipelined).
   - **Cutoff stream:** `protectedClientRecorder` exposes its own verifier-challenged signed cutoff and quiet-interval stream (`hexalith-s414-client-recorder-v1`) acknowledged by `auditCustody`.

---

## 2. Wire APIs (four services)

All four services expose **HTTP/1.1 or HTTP/2 JSON REST over TLS 1.3 mTLS** (binary object payloads use `application/octet-stream` with raw SHA-256 header `X-S414-Body-Sha256` and exact `Content-Length`). Every non-2xx error returns `application/json` with `{"code": "<CONSTANT_CODE>", "runId": "...", "retryable": false}` and **never** interpolates credentials, tokens, or untrusted payload bytes. Every mutating request requires `Idempotency-Key` (for operations, equal to `protectedId`). Automatic SDK retries and HTTP redirects are disabled on all clients and servers.

### 2.1 `protected-run-registry` (`R`)

| Method & Path | Caller | Idempotency / Status | Purpose |
| --- | --- | --- | --- |
| `POST /v1/runs` | authorized controller / `stage1TargetObserver` | `Idempotency-Key = runId`; `201`/`200`/`409` | **Stage 1 `RESERVE`**: allocate unique `runId`, check `N_MAX`/`M_MAX` and `D - obs.upper >= MIN_MARGIN`, stamp `observationStartBounds` from `R`’s clock, pin initial stream heads/epochs, synchronously anchor externally. |
| `POST /v1/runs/{runId}/bind-scope` | authorized controller | `Idempotency-Key`; `200`/`409`/`422` | **Stage 2 `BIND_SCOPE`**: attach exact target, `attemptId`, collision evidence, packet, decision, `decisionSha256`, plan, manifests, policy, map, roster, and expiries; require unchanged heads, unique `(attemptId, decisionSha256)`, and `now.upper <= windowStartUtc.lower`. |
| `POST /v1/runs/{runId}/intents` | `archiveIntake`, `archiveWitnessReader`, `archiveSealReader` | Unique `(runId, phase, index)`; `201`/`200`/`409` | Allocate fresh `pid-<64hex>`; commit `requestDigest` (covering `runId, phase, index, caller, op, key, bodySha256OrCommittedVersion`); for reads require matching committed create. Same slot + same digest returns stored signed ack; different digest returns `409`. Externally anchored before returning. |
| `POST /v1/runs/{runId}/captures` | `protectedClientRecorder` | Unique `protectedId`; `201`/`200`/`409` | Persist recorder capture `(protectedId, txid, requestDigest, responseDigest, peerSpki, recorderSeq, recorderSig)`. Conflicting digest for same `protectedId` latches `TERMINAL_HOLD`. |
| `POST /v1/runs/{runId}/phase/{phase}/pin-proof` | `independentVerifier` | `Idempotency-Key`; `200`/`409` | Pin primary or seal proof digest, inventory object-map hash, and exact GCS audit generation references. |
| `POST /v1/runs/{runId}/fence/prepare` | `independentVerifier` / `R` coordinator | Unique `(runId, round)`; `200`/`409` | Freeze participant roster, `round`, and verifier-supplied `verifierNonce`; issue `Prepare` to every fenceable participant `P`. |
| `POST /v1/runs/{runId}/disposition/commit` | `independentVerifier` | Unique `runId`; `201`/`200`/`409` | Step 3: verify raw closure envelopes (`P`/`C`/`D`), fence vector, signer status, and `D`; atomically commit `COMMITTED_PENDING_ACK` binding `runId, round, verifierNonce, rosterDigest, vectorDigest, phaseDigests, sealedVersions, auditRefs`. |
| `POST /v1/runs/{runId}/disposition/acknowledge` | `independentVerifier` | Unique `runId`; `200`/`409` | Step 4: verify custody ack, **both** `D` readbacks (receipt + ack), verifier final check, raw envelopes, and live signer status; serialize against invalidation; transition `COMMITTED_PENDING_ACK → ACK_PENDING_TIME → ACKNOWLEDGED` (only if post-durability `clock.upper < D`) else `TERMINAL_HOLD`; return signed final disposition certificate to `V` and archive to `C`. |
| `POST /v1/emergency/invalidate` | `policyAdministrator` / authorized emergency operator | `Idempotency-Key`; `200` | Lock `runs` table; invalidate **all** active runs and block new reservations; persist and return idempotent signed invalidation cert + `HOLD` release cert. |
| `POST /v1/contradictions` | `independentVerifier`, `protectedClientRecorder`, `R` | Append-only; `201` | Insert per-run contradiction row; latch incident `HOLD` even post-release. |
| `GET /v1/runs/{runId}/release` | Any `P`, `V` | `200`/`404` | Pull endpoint serving persisted signed `ACKNOWLEDGED` or `TERMINAL_HOLD` release cert (accepted by `P` even after fence expiry). |

### 2.2 `object-engine` (`A` / `evidenceSource` + `archiveBackendEngine`)

| Method & Path | Caller (via recorder) | Status | Purpose |
| --- | --- | --- | --- |
| `PUT /v1/objects/{key}` | `archiveIntake` | `201`/`403`/`409`/`412`/`422`/`503` | Single-part conditional create (`If-None-Match: *`). Max body `<= MAX_OBJECT_BYTES` (default `16 MiB` unless raised in approved run scope). |
| `GET /v1/objects/{key}?versionId={v}` | `archiveWitnessReader` (primary), `archiveSealReader` (closing) | `200`/`403`/`404`/`409`/`503` | Exact-version read of committed mapping `v<64hex>`. Streams bounded by `MAX_OBJECT_BYTES` and `MAX_TOTAL_BUFFERED_BYTES`. |
| `GET /v1/objects/{key}/retention?versionId={v}` | `archiveWitnessReader`, `archiveSealReader` | `200`/`403`/`404`/`409`/`503` | Exact-version retention read (`GetObjectRetention`). S3 `404` (`NoSuchObjectLockConfiguration`) emits `UNLOCKED_REFUSAL` and latches `HOLD`. |
| `GET /v1/operations/{protectedId}` | Original authenticated caller | `200`/`404`/`409` | Lost-response lookup returning the exact already-committed signed response (and persisted body blob for reads if still held; otherwise `HOLD`). **Never** reissues a native S3 call. |
| `POST /v1/runs/{runId}/admission/{pause\|resume\|close}` | `independentVerifier` / `R` | `200`/`409` | `pause`/`resume` allowed in qualification only for `CTRL-CONFLICT-01`; `close` is permanent, logged in the control stream, and locks primary classes on primary close (with `archiveWitnessReader` revocation) or all classes on seal close. |
| `POST /v1/cutoffs/challenge` | `independentVerifier` | `200`/`409` | Close partition admission, drain admitted work, sign range + quiet-interval cutoff (only after PG commit durability returns), submit to `auditCustody`, return signed range + custody ack. |
| `POST /v1/fence/prepare` / `POST /v1/fence/release` | `protectedRunRegistry` | `200`/`409` | Control-plane fence prepare (idempotent for same `(runId, round)`) and release (accepts `HOLD` release with `partialVectorDigest` and post-expiry release). |

### 2.3 `audit-custody` (`C`)

| Method & Path | Caller | Status | Purpose |
| --- | --- | --- | --- |
| `POST /v1/cutoffs` | `evidenceSource`, `protectedClientRecorder`, `F` | `201`/`200`/`409` | Verify source signature, scope, nonce, epoch, and event hash chain **before** GCS insert. Insert range with `ifGenerationMatch=0`, `retention.mode=Locked`, `retainUntilTime`; insert signed ack in a separate locked generation; handle `412` on retry idempotently by reading back existing generation (`metageneration == 1`) and completing ack if missing; notify `D`. |
| `POST /v1/anchors` | `protectedRunRegistry` | `201`/`200` | Persist signed external anchor for `runId` reservation, `protectedId` intent, fence round, or `HOLD` latch before `R` acknowledges caller. |
| `POST /v1/dispositions` | `protectedRunRegistry` | `201`/`200`/`409` | Under `C`’s control-plane freeze (proof-write path exempted), verify `COMMITTED_PENDING_ACK` receipt and `V` attestation; store receipt and signed durable ack in two separate locked GCS generations; notify `D`; return `(receiptGen, ackGen, ackEnvelope)` to `V`. |
| `POST /v1/dispositions/{runId}/final-certificate` | `protectedRunRegistry` | `201`/`200` | Archive `R`’s signed final `ACKNOWLEDGED` or `TERMINAL_HOLD` certificate in a separate locked GCS generation. |
| `POST /v1/fence/prepare` / `POST /v1/fence/release` | `protectedRunRegistry` | `200`/`409` | Freezes `C`’s **control plane** (policy/keys/routing) only; never drain-waits on peer closures or blocks exempted append-only proof/anchor/receipt/ack writes, readbacks, KMS, or STS. |

### 2.4 `protected-client-recorder`

- Transparent double-hop mTLS proxy fronting `object-engine` `/v1/objects/*` and `/v1/operations/*`.
- `POST /v1/cutoffs/challenge`, `POST /v1/fence/prepare`, `POST /v1/fence/release` (same contract as `object-engine`).

---

## 3. Canonical serialization, signatures, and identifiers

### 3.1 Canonical JSON serialization (H-06)

- **Existing v1 boundary:** `candidate.py:50–51` uses `json.dumps(value, sort_keys=True, indent=2) + "\n"` (Python `ensure_ascii=True`, `allow_nan=True`). Keep it **only** for the immutable v1 receipt objects verified by `staging_stage1_receipt_trust.py`, and **strictly forbid** JSON floats, `NaN`, and `Infinity` (represent all timestamps as RFC 3339 strings, durations/counts/bytes as exact integers, and hashes/keys as ASCII strings).
- **New v2 polyglot envelopes (C#/.NET 11 ↔ Python):** Use **RFC 8785 JSON Canonicalization Scheme (JCS)**, UTF-8, no floats, no duplicate keys, no `NaN`/`Infinity`. Include golden cross-language test vectors in the offline prototype repo before any integration test runs.

### 3.2 Signature formats & 4,096-byte KMS cap (C-04, H-06)

- **Three v1 receipt signers (`applySigner`, `observerSigner`, `retentionWitness`) + `stage1DecisionSigner`:** Must remain **OpenSSH SSHSIG** (`/usr/bin/ssh-keygen -Y verify`) with a canonical **51-byte `ssh-ed25519`** public key blob (no `sk-ssh-ed25519`, per `staging_stage1_receipt_trust.py:43, 90`).
- **All non-v1 signers (`DEC-03` pending):** Use one unified envelope format:
  ```json
  {
    "format": "hexalith-s414-env-v2",
    "namespace": "<exact principal signingNamespace>",
    "purpose": "<closed purpose tag from table below>",
    "algorithm": "ed25519 | ecdsa-p256-sha256 | ecdsa-p384-sha384",
    "keyId": "<pinned key ID>",
    "payloadSha256": "<64 lowercase hex of canonical RFC 8785 payload>",
    "payload": { },
    "signature": "<lowercase hex or raw DER hex>"
  }
  ```
  - **Pre-hash signing input:** Sign the fixed-size canonical ASCII bytes `"hexalith-s414-env-v2\n" + namespace + "\n" + purpose + "\n" + keyId + "\n" + payloadSha256` (`< 256 bytes`), staying strictly below AWS KMS’s **4,096-byte** `MessageType: RAW` limit for `ECC_NIST_EDWARDS25519` (`ED25519_SHA_512`) regardless of payload size.
  - Note: `signed_audit.py:80` hardcodes `"domain": "s414-fixture-v1"` and ignores `Signer.domain`; it is **not** wire-compatible with `hexalith-s414-env-v2` and remains a synthetic v1 fixture until replaced or updated.

### 3.3 Closed purpose-tag registry (26 tags, H-06)

`run-reserve-anchor`, `run-bind-scope`, `intent-ack`, `client-assertion`, `recorder-hop1-attest`, `recorder-capture`, `operation-response`, `source-cutoff`, `recorder-cutoff`, `control-cutoff`, `custody-range-ack`, `audit-version-readback`, `archive-witness-readback`, `archive-seal-readback`, `archive-direct-readback`, `archive-inventory-capture`, `fence-prepare`, `fence-token`, `verifier-attestation`, `disposition-pending-ack`, `custody-disposition-ack`, `verifier-final-check`, `disposition-final-cert`, `fence-release`, `emergency-invalidation`, `contradiction-record` (26 distinct tags; reject any unknown tag or mismatched namespace).

### 3.4 Identifiers and `v<sha256>` authority version ID (H-07)

- **`protectedId`:** `"pid-" + 64 lowercase hex` (68 chars, 256-bit CSPRNG).
- **`txid`:** `"tx-" + 64 lowercase hex` (67 chars, 256-bit CSPRNG). Always enforce `protectedId != txid` and distinct unique indexes.
- **Canonical authority version ID:**
  1. **Reject before hashing:** If native S3 `versionId` is empty, missing, `"null"`, or `"latest"` (case-insensitive), immediately refuse and latch `HOLD` (prevents masking suspended-versioning `null` past `staging_stage1_receipt_trust.py:182`).
  2. Encode the exact 8-field JSON object using RFC 8785 JCS:
     ```json
     {"bucket":"<A>","endpoint":"<pinned-vpce-or-regional-host>","key":"<exact-key>","nativeVersionId":"<verbatim>","ownerAccountId":"<12-digit-aws-account-id>","provider":"aws-s3","region":"eu-west-3","schema":"s414-ver-v1"}
     ```
  3. Compute `authorityVersion = "v" + sha256(jcsBytes).hexdigest()` (65 chars; matches `identifier()`). Enforce a bidirectional unique mapping `(authorityVersion ↔ nativeVersionId)`.
- **Reversible `identifier()` alias table:** For any identifier checked by `staging_stage1_receipt_trust.py:38` (`^[a-zA-Z0-9][a-zA-Z0-9_.@+-]{0,127}$`), map concrete cloud identifiers containing `:`, `/`, `=`, or `> 128` chars (AWS ARNs, STS assumed-role ARNs, GCP `serviceAccount:...`, `x-amz-id-2`, `scaleway:iam:app/hexalith-staging-recovery`) to a unique, immutable `alias` matching `identifier()` in the pinned public manifest, enforcing a 1-to-1 bijection.
- **Path & `runId` canonicalization (M-03):** `runId` must match `identifier()` and contain no `/`, `..`, or whitespace. Relative object `path` must be canonical POSIX UTF-8 NFC with no leading `/`, no trailing `/`, no `//`, no `.` or `..` segments, and no control characters.

### 3.5 Step 5 signed operation response fields (H-05)

Every `operation-response` envelope must bind: `runId`, `phase`, `index`, `protectedId`, `txid`, `requestDigest`, `callerPrincipal`, `delegationChain`, `hop1PeerSpkiSha256`, `op`, `condition`, `ownerAccountId`, `region`, `bucket`, `key`, `authorityVersion`, `nativeVersionId`, `byteCount`, `sha256`, `sseAlgorithm`, `kmsKeyArn`, `retentionMode`, `retainUntilBounds`, `writtenAtBounds`, `publishedAtBounds`, `policyGeneration`, `sourceEpoch`, `seq`, `prevHead`, `httpStatus`, `outcomeCode`, `childRecordsDigest`, and `payloadSha256OrNull`.

---

## 4. PostgreSQL 18 durability and DDL

Applies to **all three** stateful services (`object-engine`, `protected-run-registry`, and `audit-custody`), each with its own **primary + synchronous standby**, **zero automatic promotion**, **separate hosts/hypervisors/credentials**, WAL archiving, and **mandatory STONITH** before any manual promotion (H-09).

### Durability settings

- `synchronous_commit = 'remote_apply'` (or `'on'` only if standby reads are strictly forbidden).
- Because `synchronous_commit` is `PGC_USERSET`, run application roles as least-privilege non-superusers, disallow `ALTER SYSTEM` / `pg_write_all_settings`, check `current_setting('synchronous_commit') = 'remote_apply'` inside every commit-critical function, and emit a `TERMINAL_HOLD` if lowered.
- **Cancel-during-wait guard:** Immediately after `COMMIT` returns and **before** calling the HSM/signer or releasing any signed response, verify `pg_current_wal_lsn() <= (SELECT flush_lsn FROM pg_stat_replication WHERE application_name = '<pinned_standby>')`. Never invoke the signing key inside an uncommitted PostgreSQL transaction (prevents log equivocation, **H-05**).

### Core DDL sketch (`protected-run-registry`)

```sql
CREATE TABLE runs (
  run_id                TEXT PRIMARY KEY,
  state                 TEXT NOT NULL CHECK (state IN (
    'RESERVED','SCOPE_BOUND','PRIMARY_CLOSED','SEAL_CLOSED',
    'FENCING','COMMITTED_PENDING_ACK','ACK_PENDING_TIME',
    'ACKNOWLEDGED','TERMINAL_HOLD','INVALIDATED')),
  attempt_id            TEXT UNIQUE,
  decision_sha256       TEXT UNIQUE,
  obs_start_lower_ns    BIGINT NOT NULL,
  obs_start_upper_ns    BIGINT NOT NULL,
  deadline_lower_ns     BIGINT NOT NULL, -- monotonically non-increasing
  clock_boot_id         TEXT NOT NULL,
  policy_generation     BIGINT NOT NULL,
  pinned_heads_json     JSONB NOT NULL,
  scope_json            JSONB,
  created_at_utc        TIMESTAMPTZ NOT NULL
);

CREATE TABLE intents (
  run_id                TEXT NOT NULL REFERENCES runs(run_id),
  phase                 TEXT NOT NULL CHECK (phase IN ('primary','seal')),
  seq_index             INTEGER NOT NULL CHECK (seq_index >= 0),
  protected_id          TEXT NOT NULL UNIQUE,
  caller                TEXT NOT NULL,
  op                    TEXT NOT NULL CHECK (op IN ('PutObject','GetObject','GetObjectRetention','QualConflictPut')),
  object_key            TEXT NOT NULL,
  request_digest        TEXT NOT NULL,
  signed_ack_json       JSONB NOT NULL,
  PRIMARY KEY (run_id, phase, seq_index)
);

CREATE TABLE captures (
  protected_id          TEXT PRIMARY KEY REFERENCES intents(protected_id),
  txid                  TEXT NOT NULL UNIQUE CHECK (txid <> protected_id),
  request_digest        TEXT NOT NULL,
  response_digest       TEXT NOT NULL,
  recorder_seq          BIGINT NOT NULL,
  envelope_json         JSONB NOT NULL
);

CREATE TABLE fence_rounds (
  run_id                TEXT NOT NULL REFERENCES runs(run_id),
  round_no              INTEGER NOT NULL CHECK (round_no >= 1),
  verifier_nonce        TEXT NOT NULL UNIQUE,
  roster_digest         TEXT NOT NULL,
  vector_digest         TEXT,
  partial_vector_digest TEXT,
  state                 TEXT NOT NULL CHECK (state IN ('PREPARING','PREPARED','RELEASED_ACK','RELEASED_HOLD')),
  PRIMARY KEY (run_id, round_no)
);

CREATE TABLE dispositions (
  run_id                TEXT PRIMARY KEY REFERENCES runs(run_id),
  commitment_sha256     TEXT NOT NULL UNIQUE,
  state                 TEXT NOT NULL CHECK (state IN ('COMMITTED_PENDING_ACK','ACK_PENDING_TIME','ACKNOWLEDGED','TERMINAL_HOLD')),
  payload_json          JSONB NOT NULL,
  ack_checked_upper_ns  BIGINT,
  final_cert_json       JSONB
);

CREATE TABLE release_certificates (
  run_id                TEXT NOT NULL REFERENCES runs(run_id),
  round_no              INTEGER NOT NULL,
  outcome               TEXT NOT NULL CHECK (outcome IN ('ACKNOWLEDGED','TERMINAL_HOLD','INVALIDATED')),
  cert_json             JSONB NOT NULL,
  PRIMARY KEY (run_id, round_no)
);

CREATE TABLE contradictions (
  id                    BIGSERIAL PRIMARY KEY, -- per-run, NOT id=1 singleton (H-04)
  run_id                TEXT NOT NULL REFERENCES runs(run_id),
  phase                 TEXT NOT NULL,
  reason_code           TEXT NOT NULL,
  proof_json            JSONB NOT NULL,
  recorded_at_utc       TIMESTAMPTZ NOT NULL
);
```

### Core DDL sketch (`object-engine` additions)

- `objects`: unique index on `(object_key)` covering **both** `PENDING` and `PUBLISHED` rows (`WHERE state IN ('PENDING','PUBLISHED')`), plus separate `UNIQUE (authority_version)` and `UNIQUE (native_version_id)` (non-null).
- `operations`: `UNIQUE (protected_id)`, `UNIQUE (txid)`, `CHECK (txid <> protected_id)`, `state IN ('PENDING','PUBLISHED','REFUSED','CONFLICT_412','UNLOCKED_REFUSAL','UNCERTAIN_DISPATCH')`.
- `operation_children`: ordered `(txid, child_seq, native_op, status, request_id, x_amz_id_2, outcome_json)` for `HeadObject`, `GetObjectRetention`, and `PutObject`.
- `orphan_versions`: records any S3 `versionId` created when child verification or publish fails, with mandatory `TERMINAL_HOLD` reference.
- `security_refusals`: separate hash-chained log for unauthenticated, forged, or `VR-07` negative probes lacking an acknowledged `protectedId` (excluded from the intent bijection unless explicitly registered).
- `response_blobs`: temporary encrypted store of read response bytes + signed envelope keyed by `protected_id` until capture confirmation or run termination (supports lost-response lookup without reissuing native `GET`).

---

## 5. State-transition tables and crash-recovery matrices

### 5.1 Run lifecycle (two-stage registration + finality)

| From | Event | Guard | To | Crash / failure action |
| --- | --- | --- | --- | --- |
| `(none)` | `RESERVE` | Unique `runId`, `N <= N_MAX`, `M <= M_MAX`, no active emergency lock, `D - obs.upper >= MIN_MARGIN` | `RESERVED` | Anchor externally before returning; retry with same `runId` is idempotent. |
| `RESERVED` | `BIND_SCOPE` | Unchanged initial heads/epochs, unique `(attemptId, decisionSha256)`, `now.upper <= windowStartUtc.lower`, `D <= D_prev` | `SCOPE_BOUND` | Drift or late bind → `TERMINAL_HOLD`. |
| `SCOPE_BOUND` | Primary close | All primary intents matched to source + recorder rows; cutoffs acked by `C` & read back by `D`; primary classes locked; `archiveWitnessReader` revoked | `PRIMARY_CLOSED` | Any mismatch/timeout → `TERMINAL_HOLD`. |
| `PRIMARY_CLOSED` | Seal close | `audit` deposited **before** `inventory`, then `witness.json` + `witness.sig` (both after `audit`/`inventory` writes); seal + direct S3 readbacks pass; run-prefix `ListObjectVersions` clean; permanent admission close logged; final request/recorder cutoffs acked | `SEAL_CLOSED` | Any mismatch/orphan → `TERMINAL_HOLD`. |
| `SEAL_CLOSED` | `Prepare` issued | `verifierNonce` fresh; `M <= M_MAX` | `FENCING` | Partial `Prepare` failure → `TERMINAL_HOLD` + `Release` cert with `partialVectorDigest`. |
| `FENCING` | Step 3 `Commit` | All `P` tokens present (matching `runId, round, verifierNonce, rosterDigest`); `R` verifies raw `P`/`C`/`D` closure envelopes; cryptographic happens-before verified; signers active; `now.upper < D` | `COMMITTED_PENDING_ACK` | Rollback leaves no disposition row; lost response recovered read-only. |
| `COMMITTED_PENDING_ACK` | Step 4 `Ack` tx 1 | Serialized against `runs` invalidation lock; verifies `C` ack + **both** `D` readbacks + `V` final check + live signers; `now.upper < D` | `ACK_PENDING_TIME` | On deadline expiry before ack → `TERMINAL_HOLD` + pullable `Release` cert. |
| `ACK_PENDING_TIME` | Post-durability time check tx 2 | After `remote_apply` + `flush_lsn` check: `clock.upper < D` | `ACKNOWLEDGED` | If `clock.upper >= D` → `TERMINAL_HOLD` (fixes `signed_registry.py:219–223` bug). Emit & archive final cert; emit `Release`. |
| Any active | Emergency invalidate / contradiction / `boot_id` change / clock loss | Locks `runs` table; invalidates **all** active runs | `INVALIDATED` / `TERMINAL_HOLD` | Emit & persist pullable `HOLD` release cert; post-release contradiction appends row to `contradictions` and flags incident `HOLD` without overwriting `ACKNOWLEDGED` history. |

### 5.2 Create & read operation crash-recovery (`object-engine`)

| Failure point | Action |
| --- | --- |
| Intent ack dropped / client crash pre-dispatch | Idempotent replay on `(runId, phase, index)` with same digest returns stored signed ack; if phase already closed, emit terminal refusal so intent never dangles. |
| Control-lock recheck **before** `PutObject` fails (closed admission, drift, expired `D`, existing `PENDING`/`PUBLISHED` key) | Refuse **before** calling S3 (avoids 31-day locked orphan at final key); commit `REFUSED` row. |
| Engine crash or timeout after `PutObject` before PG commit | On restart, convert lingering `PENDING` row to `UNCERTAIN_DISPATCH` (`nativeVersionId = NULL`) and latch run `TERMINAL_HOLD` — unblocks phase/`Prepare` drain without reissuing `PutObject`. |
| Crash or error between `PutObject` and child `HeadObject`/`GetObjectRetention` | Journal `nativeVersionId` into `orphan_versions`, mark operation `UNCERTAIN_DISPATCH`, latch `TERMINAL_HOLD`. |
| S3 `409`/`500`/`503`/timeout on normal create | Mark `UNCERTAIN_DISPATCH`, latch `TERMINAL_HOLD`. |
| S3 `412` on normal create | Mark `REFUSED` (orphan or unexpected prior version), latch `TERMINAL_HOLD`. |
| S3 `412` on registered `QualConflictPut` | Mark `CONFLICT_412` (exempted from 1-create rule); wait for post-conflict run-prefix `ListObjectVersions` + `archiveDirectReadbackReader` byte/retention check. |
| S3 `GetObjectRetention` returns `404` | Mark `UNLOCKED_REFUSAL`, latch `TERMINAL_HOLD`. |
| PG commit rolls back before durability | Never call HSM/signer before `COMMIT` + `flush_lsn`; prevents sequence equivocation. |
| Policy change, phase close, or deadline while `GetObject` / `GetObjectRetention` streams | Recheck under PG control lock before committing `200` (mirrors create); otherwise commit `REFUSED` and latch `HOLD`. |
| Crash after committing `GetObject` before sending body | Return persisted response blob + signed envelope on `GET /v1/operations/{protectedId}` (if absent, return `HOLD`; never reissue native `GET`). |

### 5.3 Overlapping fence, self-freeze, and break-glass recovery (C-06, H-04)

- **Control-plane vs. data-plane split at `P = C` and `P = R`:** Each maintains two strictly disjoint heads: `control_head` (policy, keys, IAM, routing — **frozen** by `Prepare`) and `data_head` (prefix-scoped append-only proof/anchor/receipt/ack/final-cert/invalidation/release writes, readbacks, KMS encrypt/decrypt, STS refresh — **exempt** from `Prepare` freeze). `P = C` never drain-waits on peer closures when preparing its own control freeze.
- **Signer revocation:** Keep the revocation authority append-only (exempt from freeze) so a compromised signer can be revoked during `FENCING`/`COMMITTED_PENDING_ACK`; Step 4 rechecks revocation head and races it against `ACK_PENDING_TIME`.
- **Concurrent rounds / runs:** Participant rejects `round + 1` or a second run’s `Prepare` while an existing freeze is unreleased (never overwrites an active freeze). On participant crash during drain, resume drain on restart and return either the signed token or a signed head-mismatch refusal (staying frozen until `HOLD` release cert).
- **Expiry vs. release:** Expiry ends eligibility; it does **not** automatically reopen writers under normal operation. `P` accepts a signed `Release` cert (for `ACKNOWLEDGED` or `TERMINAL_HOLD`, including `partialVectorDigest`) **even after fence expiry**, via push or `GET /v1/runs/{runId}/release`.
- **Break-glass on permanent `R` loss or revoked `R` key:** If `R` is provably unreachable/destroyed past `expiry.upper + cooldown`, participants may transition locally to `TERMINAL_HOLD` and release only upon either (a) an offline `policyAdministrator`-signed break-glass release + proof from `auditCustody` (and a third independent immutable witness) that no `ACKNOWLEDGED` cert was recorded, supporting rotated `R` verification keys, or (b) after `local_clock.lower > expiry.upper` strictly for `TERMINAL_HOLD` transition (never acceptance), preserving the audit record for incident review.
- **Total `R` restoration:** Never requires a signature from the dead registry; uses an offline Administrator-signed recovery decision + external witness high-water marks (covering `runId` reservations, `protectedId` intents, fence rounds, revocations, dispositions, and `HOLD`s) to verify zero rollback before resuming under a new fenced epoch.

---

## 6. Closed GCS path vocabulary and dual-object custody

Path template: `s414/audit/{runId}/{phase}/{kind}/{digest}` where `{digest}` is lowercase SHA-256 of the **verified raw signed envelope bytes** (so invalid signatures can never squat keys).

- **Closed `{phase}` enum:** `bootstrap`, `reserve`, `primary`, `seal`, `prepare`, `disposition`, `emergency`, `post-release`.
- **Closed `{kind}` enum:** `source-cutoff`, `source-records`, `recorder-cutoff`, `control-cutoff`, `fence-token`, `fence-vector`, `custody-ack`, `audit-readback`, `direct-s3-readback`, `inventory-capture`, `verifier-attestation`, `verifier-final-check`, `correlation-proof`, `registry-anchor`, `disposition-pending-ack`, `disposition-final-cert`, `fence-release`, `emergency-invalidation`, `contradiction`.
- **Dual-object write & `412` recovery (M-01):** Always verify signature, scope, nonce, epoch, and hash chain **before** inserting into GCS. Insert payload generation `g1` with `ifGenerationMatch=0`, `retention.mode=Locked`, `retainUntilTime = writeUpper + 2592000s + 86400s` (31 days). Then insert signed ack generation `g2` binding `g1` with `ifGenerationMatch=0` and the same locked retention. On retry hitting `412` (or `403` when locked object exists), `GET` the existing generation, confirm `sha256` matches, `metageneration == 1`, `retention.mode == Locked`, and no noncurrent version exists, then complete `g2` if missing.
- **Dual-call `auditVersionReader` readback (C-04, M-01):** For every generation `g`, execute **two** JSON API calls: (1) `GET ...?generation={g}&ifMetagenerationMatch=1&alt=json&projection=full` and (2) `GET ...?generation={g}&ifMetagenerationMatch=1&alt=media`. Verify `timeDeleted` is absent/null, `metageneration == "1"`, `kmsKeyName` matches the exact pinned key version, `retention.mode == "Locked"`, `retainUntilTime` satisfies the retention floor minus 30-day drift margin, and `sha256(media)` matches `{digest}` and metadata.

---

## 7. Timestamps, rounding, and clock bounds

- **Retention floor (H-08):** Canonical floor is `retainUntil.lower >= writtenAt.upper + 2592000 s` from each version’s actual backend write time (plus conservative 30-day clock-drift margin). This reconciles v1 line 166 vs. line 253 and matches `principal-and-coverage-map.draft.json:475, 490`.
- **Conservative v1 whole-second projection (H-08):** When projecting subsecond timestamps into `staging_stage1_receipt_trust.py` whole-second fields (`prep.utc()` floors subseconds): `writtenAtUtc = ceil(rawWrittenAt)` and `retainUntilUtc = floor(rawRetainUntil)`. Check raw bounds externally. Where `ceil(writtenAt)` or minor S3 clock skew could trip exact `<=` checks in `staging_stage1_receipt_trust.py:187, 205–213` or `audit_model.py:100`, wait `>= 1 s` past `times[role]` before issuing `PutObject` or record an explicit v1 validator compatibility update (deferred until code-change approval).
- **Bracketing S3/GCS clocks:** Because AWS and GCP do not publish per-request server-clock uncertainty, bracket every `PutObject`/`insert` with the service’s own bounded UTC `[t_before.lower, t_after.upper]` and set `writtenAt.upper = max(lastModified + 1s + max_provider_skew, t_after.upper)`. If `|lastModified - t_mid| > max_provider_skew`, refuse and latch `HOLD`.
- **Local clock (H-09):** Use `CLOCK_BOOTTIME` (does not pause during VM suspend/live-migration) paired with `boot_id`, cross-checked against `>= 3` independent authenticated UTC sources (e.g., NTS) via Marzullo intersection with `MAX_SYNC_AGE` and leap-smear tracking. Verify `|utc_delta - boot_delta| <= max_drift`. On `boot_id` change, permit transition **only** to `TERMINAL_HOLD` + `Release`.
- **Happens-before vs. `2ε` (H-04):** Replace the wall-clock `max(acq.upper) < commit.lower` check with the cryptographic happens-before chain (`R` generates/records `verifierNonce` in `Prepare` → `P` embeds `verifierNonce` in signed fence token → `R` embeds all tokens in Step 3 `Commit`). If a wall-clock overlap check is also retained, explicitly budget a mandatory `> 2ε` pause before Step 3 `Commit`.

---

## 8. Draft cloud policies (do not apply)

> **DRAFT — DO NOT APPLY.** Illustrative JSON skeletons only. Placeholder account/project IDs, ARNs, and VPCE IDs are synthetic; provisioning requires a separate Administrator-signed decision (`DEC-06`) and exact-resource review.

### 8.1 AWS S3 bucket policy sketch (C-05)

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "DenyInsecureOrNonVpceTransport",
      "Effect": "Deny",
      "Principal": "*",
      "Action": "s3:*",
      "Resource": ["arn:aws:s3:::BUCKET_A", "arn:aws:s3:::BUCKET_A/*"],
      "Condition": {
        "BoolIfExists": { "aws:SecureTransport": "false" }
      }
    },
    {
      "Sid": "DenyNonVpceAccess",
      "Effect": "Deny",
      "Principal": "*",
      "Action": "s3:*",
      "Resource": ["arn:aws:s3:::BUCKET_A", "arn:aws:s3:::BUCKET_A/*"],
      "Condition": {
        "StringNotEquals": { "aws:SourceVpce": "vpce-PLACEHOLDER" }
      }
    },
    {
      "Sid": "EnforceSinglePartConditionalPutAndChecksum",
      "Effect": "Deny",
      "Principal": "*",
      "Action": "s3:PutObject",
      "Resource": "arn:aws:s3:::BUCKET_A/*",
      "Condition": {
        "StringNotEquals": {
          "s3:if-none-match": "*",
          "s3:ObjectCreationOperation": "PutObject",
          "s3:x-amz-server-side-encryption": "aws:kms",
          "s3:x-amz-server-side-encryption-aws-kms-key-id": "arn:aws:kms:eu-west-3:111122223333:key/PLACEHOLDER",
          "s3:x-amz-checksum-algorithm": "SHA256"
        }
      }
    },
    {
      "Sid": "DenyCopyAndClientRetentionOverrides",
      "Effect": "Deny",
      "Principal": "*",
      "Action": "s3:PutObject",
      "Resource": "arn:aws:s3:::BUCKET_A/*",
      "Condition": {
        "Null": {
          "s3:x-amz-copy-source": "false"
        }
      }
    },
    {
      "Sid": "DenyObjectLockHeaderOverrideMode",
      "Effect": "Deny",
      "Principal": "*",
      "Action": "s3:PutObject",
      "Resource": "arn:aws:s3:::BUCKET_A/*",
      "Condition": { "Null": { "s3:object-lock-mode": "false" } }
    },
    {
      "Sid": "DenyObjectLockHeaderOverrideDate",
      "Effect": "Deny",
      "Principal": "*",
      "Action": "s3:PutObject",
      "Resource": "arn:aws:s3:::BUCKET_A/*",
      "Condition": { "Null": { "s3:object-lock-retain-until-date": "false" } }
    },
    {
      "Sid": "DenyObjectLockHeaderOverrideLegalHold",
      "Effect": "Deny",
      "Principal": "*",
      "Action": "s3:PutObject",
      "Resource": "arn:aws:s3:::BUCKET_A/*",
      "Condition": { "Null": { "s3:object-lock-legal-hold": "false" } }
    },
    {
      "Sid": "DenyDestructiveAndAuxiliaryMutations",
      "Effect": "Deny",
      "Principal": "*",
      "Action": [
        "s3:DeleteObject",
        "s3:DeleteObjectVersion",
        "s3:DeleteBucket",
        "s3:PutObjectRetention",
        "s3:BypassGovernanceRetention",
        "s3:PutBucketObjectLockConfiguration",
        "s3:PutBucketVersioning",
        "s3:PutLifecycleConfiguration",
        "s3:PutBucketReplication",
        "s3:PutBucketPublicAccessBlock",
        "s3:PutBucketAcl",
        "s3:PutObjectAcl",
        "s3:PutObjectTagging",
        "s3:DeleteObjectTagging",
        "s3:AbortMultipartUpload",
        "s3:ListMultipartUploadParts",
        "s3:CreateAccessPoint",
        "s3:CreateAccessPointForObjectLambda"
      ],
      "Resource": ["arn:aws:s3:::BUCKET_A", "arn:aws:s3:::BUCKET_A/*"]
    },
    {
      "Sid": "DenyDirectAccessOutsideThreeApprovedPrincipals",
      "Effect": "Deny",
      "Principal": "*",
      "Action": "s3:*",
      "Resource": ["arn:aws:s3:::BUCKET_A", "arn:aws:s3:::BUCKET_A/*"],
      "Condition": {
        "ArnNotLike": {
          "aws:PrincipalArn": [
            "arn:aws:iam::111122223333:role/s414-archive-backend-engine",
            "arn:aws:iam::111122223333:role/s414-archive-direct-readback-reader",
            "arn:aws:iam::111122223333:role/s414-archive-version-inventory-reader"
          ]
        }
      }
    }
  ]
}
```

### 8.2 AWS KMS & Organizations SCP sketch (C-05)

- **KMS key policy:** Allow `kms:GenerateDataKey*`, `kms:Decrypt`, `kms:DescribeKey` to `s414-archive-backend-engine` **only** with `kms:ViaService: s3.eu-west-3.amazonaws.com` and `StringLike` on `kms:EncryptionContext:aws:s3:arn: arn:aws:s3:::BUCKET_A/s414/stage1/*`. Allow `kms:Decrypt` + `kms:DescribeKey` (same `ViaService` & `EncryptionContext`) to `s414-archive-direct-readback-reader`. Set `PendingWindowInDays = 30`; disable automatic rotation; deny `kms:DisableKey`, `kms:ScheduleKeyDeletion`, `kms:PutKeyPolicy`, `kms:CreateGrant` to all runtime/routine roles.
- **AWS Organizations SCP (attached to dedicated member account):** Deny `s3:PutBucketPolicy`, `s3:DeleteBucketPolicy`, `s3:DeleteBucket`, `s3:PutBucketObjectLockConfiguration`, `kms:DisableKey`, `kms:ScheduleKeyDeletion`, `kms:PutKeyPolicy`, `account:CloseAccount`, and `organizations:LeaveOrganization` (note: SCPs restrict member-account root users, **never** the management account or its root — covered by `DEC-01`).

### 8.3 Google Cloud Storage, Org Policy & Cloud KMS sketch (C-04)

- **Bucket `C` creation settings (`europe-west9`):**
  - `iamConfiguration.uniformBucketLevelAccess.enabled = true`
  - `iamConfiguration.publicAccessPrevention = "enforced"`
  - `versioning.enabled = true`
  - `objectRetention.mode = "Enabled"` (at creation; irreversible)
  - `retentionPolicy = { "retentionPeriod": "2678400" }` (**31 days**, **locked** via Bucket Lock after verifying configuration — coexists with Object Versioning and Object Retention Lock to enforce a server-side minimum floor)
  - `encryption.defaultKmsKeyName = "projects/KMS_PROJECT/locations/europe-west9/keyRings/RING/cryptoKeys/KEY"`
  - `softDeletePolicy.retentionDurationSeconds = "0"` or explicit documented duration (never relied on for WORM)
  - No `lifecycle.rule`, no replication, no XML HMAC keys.
- **Org Policies:**
  - `constraints/storage.uniformBucketLevelAccess` (enforce)
  - `constraints/storage.publicAccessPrevention` (enforce)
  - `constraints/gcp.resourceLocations` (`in:europe-west9-locations`)
  - `constraints/gcp.restrictNonCmekServices` (`storage.googleapis.com`)
  - `constraints/gcp.restrictCmekCryptoKeyProjects` (`projects/KMS_PROJECT`)
  - `constraints/cloudkms.minimumDestroyScheduledDuration` (`>= 2678400s` / 31 days)
  - `constraints/iam.disableServiceAccountKeyCreation` (enforce; workload identity federation / short-lived tokens only)
- **IAM bindings (bucket `C`):**
  - `s414-audit-custody-authority`: custom role with `storage.objects.create`, `storage.objects.setRetention`, and `storage.objects.get` (for `412` retry only); omit `storage.objects.update`, `storage.objects.overrideUnlockedRetention`, `storage.objects.delete`, `storage.objects.list`, and patch permissions; add a separate narrow role for incident `eventBasedHold` only.
  - `s414-audit-version-reader`: custom role with `storage.objects.get` only (no `create`, `delete`, `update`, `setRetention`).
  - **Explicit caveat:** Because GCS IAM Conditions cannot inspect `retention.mode`, `retainUntilTime`, or `ifGenerationMatch`, the locked 31-day Bucket Lock provides the server-side deletion floor while `auditVersionReader` rejects any generation missing `retention.mode == Locked`, `metageneration == 1`, or the full retention floor.

---

## 9. Cross-host evidence distribution

`staging_stage1_receipt_trust.py:166–167` and `staging_stage1_successor.py:344, 358, 390` require the 43+ repo-relative evidence files to be present on disk while `git HEAD` remains equal to `observation.sourceRevision`.

- **Mechanism:** Do **not** commit run-time evidence files to the repository during a run. Instead, stage a read-only checkout pinned at the exact `sourceRevision` SHA on each isolated job host (`apply`, `observer`, `witness`, `seal`, `verifier`) and materialize the run’s untracked evidence files into the gitignored run workspace directory inside that checkout from **digest-verified, read-only bundles** transferred out-of-band (or fetched by exact digest from `protectedRunRegistry` / `object-engine` readbacks).
- **Integrity check:** Before and after each job step, assert `git rev-parse HEAD == sourceRevision`, `git status --porcelain --untracked-files=no` is empty (zero tracked-file drift), and every materialized evidence file matches its expected SHA-256 and canonical repo-relative path (no symlinks escaping the checkout root).

---

## 10. Formal state-machine verification invariants

Before writing service code for a prototype, verify the revised fence, operation, and recovery state machines in **TLA+ (TLC)** (or equivalent bounded model checker) across `>= 3` fenceable authorities (including `P = C` and `P = R`), `>= 2` concurrent runs, `>= 2` fence rounds, message loss/duplication/reordering, node crash/restart, `boot_id` change, permanent `R` loss, signer revocation, and emergency invalidation. Required invariants:

1. **No double disposition:** At most one non-rollback disposition row per `runId`; once `ACKNOWLEDGED`, `TERMINAL_HOLD`, or `INVALIDATED`, the terminal outcome never flips to `ACKNOWLEDGED`.
2. **Overlap / exclusivity:** No `control_head` mutation on any fenceable `P` can commit between `P`’s signed fence token and the `R` transaction that commits `ACKNOWLEDGED` (nor can a revoked signer or emergency invalidation coexist with `ACKNOWLEDGED`).
3. **No post-deadline acceptance:** If `clock.upper >= D` after `ACK_PENDING_TIME` durability, the final state is `TERMINAL_HOLD` (never `ACKNOWLEDGED`).
4. **No log equivocation:** No two distinct records share `(source, partition, epoch, seq)` with valid signatures.
5. **No silent expiry reopen:** No `P` unblocks its control barrier solely because `clock >= expiry` while `R` is reachable and a round is live.
6. **Eventual deadlock freedom (liveness):** Under fair delivery (or break-glass termination on permanent `R` loss), every prepared `P` — including after partial `Prepare` failure, lost `Release`, or emergency invalidation — eventually reaches a released state (`RELEASED_ACK` or `RELEASED_HOLD`).
7. **No round overwrite:** A `Prepare` for `round + 1` or `run 2` never overwrites an unreleased freeze on `P`.
