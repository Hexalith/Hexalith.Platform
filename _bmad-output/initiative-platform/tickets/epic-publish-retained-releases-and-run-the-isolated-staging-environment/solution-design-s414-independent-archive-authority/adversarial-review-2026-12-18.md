---
title: "Story 4.14 · Offline adversarial architecture review (2026-12-18)"
status: recorded
reviewedVersion: "1.0.0"
revisedVersion: "1.1.0-draft"
created: "2026-12-18"
story: "4.14"
operationalStatus: reviewed-operationally-held
verdict: NO-GO-offline-prototype-pending-decisions-and-model-check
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
liveTestsRun: 0
verifierSignOff: null
---

# Story 4.14 · Offline adversarial architecture review (2026-12-18)

**Verdict:** **HOLD — `NO-GO` for a 4-service offline implementation prototype against `v1.0.0`.** All operational HOLDs remain active and all four pinned v1 artifacts are preserved byte-identical.

## Scope and method

Reviewed [solution-design-s414-independent-archive-authority.md](solution-design-s414-independent-archive-authority.md) (`v1.0.0`, `status: final`) against:

1. [verifier-review-s414-independent-archive-authority.md](../verifier-review-s414-independent-archive-authority.md)
2. [principal-and-coverage-map.draft.json](../../../walkthrough-s414-stage1-successor/custody/authority/principal-and-coverage-map.draft.json) (`SHA-256: 56d9717241695b2d248626d6e48c7aa08c9625680d7861c709e3261d4609d375`)
3. [verifier-review-checklist.draft.json](../../../walkthrough-s414-stage1-successor/custody/authority/verifier-review-checklist.draft.json) (`SHA-256: 2419b7e36c397a41425388f3be5d4c10e0f71373a13553bab7310afebde40e97`)
4. [verification.draft.json](../../../walkthrough-s414-stage1-successor/custody/provisioning/verification.draft.json) (`SHA-256: 9cac451954b76a8a53f685c97297d106c7aa707911b8d4be74cc28ea070c684b`)
5. [receipt-role-review-20261214.json](../../../walkthrough-s414-stage1-successor/custody/receipt-role-review-20261214.json) (`SHA-256: b56a17774c62ee35ac50e70229faf1e7de56896cdb87c6850cb1ebc1fe0d15b5`)
6. Cited repository validators, fixtures, and current AWS / Google Cloud public documentation.

Executed via `bmad-review` using two independent lenses — `adversarial` (**22** findings, `A-01`–`A-22`) and `edge-case-hunter` (**62** findings, `E-01`–`E-62`) — totaling **84** raw findings synthesized into **23** severity-ranked findings (`6` Critical, `10` High, `5` Medium, `2` Low) with zero findings dropped and cross-lens overlap noted.

### Cross-check adjustments against vendor documentation

1. **GCS Bucket Lock + Object Versioning:** Raw `A-04` claimed Object Versioning precludes a locked Bucket Lock. Verified against Google Cloud documentation: both can coexist on the same bucket, so a locked 31-day Bucket Lock provides a viable server-side retention floor alongside Object Retention Lock (`C-04`).
2. **Cloud KMS `destroyScheduledDuration`:** Raw `A-04` called 24 hours the default. Verified: the default is **30 days** (still zero margin for skew/late acks), and **24 hours** is the configurable minimum unless enforced via `constraints/cloudkms.minimumDestroyScheduledDuration` (`C-04`).
3. **Cloud KMS Ed25519 HSM (added):** Google Cloud KMS `EC_SIGN_ED25519` supports **`SOFTWARE` protection level only** (not Cloud HSM), blocking the literal `v1.0.0` combination of hardware-backed signing keys + Ed25519 on Cloud HSM (`C-04`, `H-06`, `DEC-03`).

---

## Baseline verification (`v1.0.0`)

- All four pinned SHA-256 digests matched before and after review.
- All 16 `sources`, all relative links, and all `#anchors` in `v1.0.0` resolved cleanly.
- Permutation counts (`4/0`, `6/2`, `15/11`) were arithmetically exact (though the 6-event model is insufficient to prove protocol safety; see `H-04`).
- Offline suites: authority `9` OK (`check_authority_package.py` prints digests without asserting them), provisioning `6` OK, v1 receipt trust `10` OK, audit `30` OK with `run-with-temp` (`14` errors without), registry `40` OK with `run-with-temp` (`18` errors without).
- Stage 1 fixture primary inventory count: `N = 43` primary files (`257` reviews inside `permissions.json`) + `4` closing = `47` total objects (`141` logical archive operations).

---

## Findings and resolution trace (`v1.0.0` → `v1.1.0-draft`)

| ID | Severity | Lenses | VR | Summary | Disposition in `v1.1.0-draft` package |
| --- | --- | --- | --- | --- | --- |
| **C-01** | Critical | `A-01, A-02` | VR-01, VR-02 | External control planes (AWS/GCP/DNS/CA/NTP/K8s) lack transactional prepare/freeze/drain barriers; IAM eventual consistency, surviving sessions, and provider interventions bypass fences. | **Gated (`DEC-01`)** + classified self-hosted vs. external planes, added pre-run IAM propagation drain & `aws:TokenIssueTime` revocation, and documented negative-feasibility exit. |
| **C-02** | Critical | `A-05` | VR-01, VR-04, VR-05 | "No common override across usernames" contradicts sole-operator ownership of both roots, Super Admin, DNS registrar, billing, and sealed spares. | **Gated (`DEC-02`)** — split threat model into containment vs. malicious sole-operator resistance; added root/registrar/billing/spare checks and exit options. |
| **C-03** | Critical | `A-06` | VR-03, VR-04 | Single-point trust collapse in object engine; zero independent direct S3 readback outside the engine. | **Addressed in design/v2 draft** — added isolated read-only `archiveDirectReadbackReader` (`CTRL-DIRECT-READ-01`) with direct S3/KMS decrypt outside the engine. |
| **C-04** | Critical | `A-04, E-25, E-26, E-47` + check | VR-01, VR-04, VR-06 | GCS IAM cannot enforce `retention.*` or `ifGenerationMatch=0`; Object Retention Lock has no bucket default; removable best-effort lien; billing suspension; KMS 24 h min destroy; Cloud KMS `EC_SIGN_ED25519` is `SOFTWARE`-only. | **Addressed in design/spec + `DEC-01`/`DEC-03`** — added locked 31-day Bucket Lock floor, Org Policies, `metageneration == 1`, `destroyScheduledDuration >= 31 d`, and open `DEC-03` for non-v1 hardware signing. |
| **C-05** | Critical | `A-03, E-06, E-07, E-12, E-22, E-47` | VR-01, VR-03, VR-04 | AWS profile omitted Org/SCP (and mgmt-account root exemption), mutable default retention, shared `s3:PutObject` multipart/copy, delete-marker `If-None-Match: *` bypass, missing `PutObject` headers, KMS 7-day min delete, and account closure. | **Addressed in design/spec + `DEC-01`** — added member-account SCP, draft bucket/KMS policy JSON, mandatory child `HeadObject`/`GetObjectRetention`, `PendingWindowInDays = 30`, and residual-risk disclosures. |
| **C-06** | Critical | `A-08–A-10, E-36, E-37, E-39–E-42` | VR-02, VR-04, VR-05 | Circular self-freeze (`P = C`, `P = R`, signer revocation, KMS/STS); circular registry recovery without external anchoring of reservations/intents/rounds/`HOLD`s; permanent expiry lockout contradicting v1 map/review/`design-s414`/`signed_registry.py`. | **Addressed in design/spec + v2 map** — split `control_head` vs. `data_head`, append-only revocation, synchronous external anchoring, break-glass `R` recovery, `partialVectorDigest` `HOLD` release, pullable post-expiry `Release`, unified non-expiry rule. |
| **H-01** | High | `A-17, E-55–E-58` | VR-05, VR-07 | Missing permissions/principals extend far beyond the 2 flagged in v1 line 235 (engine backend identity, 5 more bootstrap provisioners, recovery/KMS/service-agent roles, registry/verifier/workflow ops, `forbiddenDomains`). | **Addressed in `principal-and-coverage-map.v2.draft.json`** — expanded from 18 to 34 entries (33 concrete + 1 template), full `allowedOperations`/`forbiddenDomains`, `CTRL-BOOTSTRAP-01..06`. |
| **H-02** | High | `A-18, E-54` | VR-04, VR-05, VR-08 | `apply` collides with `routineAdministrator` (`prep.ADMIN`); `jpiquot@itaneo.com` vs. `policyAdministrator` unstated; `archiveWitnessReader`/`archiveSealReader` had `signingNamespace: null`. | **Gated (`DEC-04`) + addressed in v2 map** — added `stage1DecisionSigner`, flagged `apply`/`prep.ADMIN` reconciliation under `DEC-04`, assigned signing namespaces to both archive readers. |
| **H-03** | High | `A-19, E-52, E-53` | VR-06 | 900 s budget compresses offline human signing into 120 s; omits `N = 43` math (~860 sequential primary hops); equal 145 s for 129 vs. 12 ops; missing expiries in `D`; recovery-in-900 s ambiguity. | **Gated (`DEC-05`) + `timing-and-effort-model.draft.md`** — added `N = 43` hop math, bounded pipelining (`K = 4..8`), rebalanced `180/210/160/60/140 + 150` + indicative `1800 s` scenario, full `D` expiry list, timeout clamping, `N_MAX`/`M_MAX`. |
| **H-04** | High | `A-10, A-11, E-37, E-38, E-41, E-43–E-46` | VR-02, VR-06 | `max(acq.upper) < commit.lower` rejects fast runs `< 2ε`; final `R` cert not returned/archived; missing `C->>V` Step 1 ack; Step 3/4 envelope gaps; emergency invalidation row/single-run/release flaws; 4 `signed_registry.py` divergences; tautological permutation table. | **Addressed in design/spec** — cryptographic happens-before, archived final cert, `ACK_PENDING_TIME` 2-tx post-durability check, per-run `contradictions`, runs-table lock, 7 TLA+ invariants required before coding, and fixture divergences cataloged (code untouched). |
| **H-05** | High | `A-13, E-01, E-02, E-04–E-15` | VR-03 | `signed_audit.py` is 2-stream/1-partition/no-intents/no-non-200; recorder breaks mTLS; crash/orphan/equivocation/read-buffering/lost-read/probe-bijection/Step 5 field gaps. | **Addressed in design/spec** — double-hop mTLS + signed inner token + recorder cutoff stream, `PutObject` after control-lock recheck, post-commit signing, `UNCERTAIN_DISPATCH`, `security_refusals`, persisted read `response_blobs`, full Step 5 schema, fixture incompatibility noted. |
| **H-06** | High | `A-12, E-16, E-17` + check | VR-03, VR-05 | 9+ hardware Ed25519 constraints (Cloud HSM none, AWS KMS 4,096 B `RAW`, `sk-ssh-ed25519` rejected); 3 incompatible signature formats; Python-only `candidate.encoded` allows floats/`NaN`. | **Gated (`DEC-03`) + addressed in spec** — `hexalith-s414-env-v2` signing `< 256 B` digest string, 26 disjoint purpose tags, RFC 8785 JCS (no floats/`NaN`), SSHSIG 51-byte `ssh-ed25519` retained for 3 v1 signers. |
| **H-07** | High | `A-14, E-03, E-18, E-19` | VR-03, VR-08 | Unspecified `v<sha256>` tuple schema; hashing masks `null`/`latest`/empty `versionId`; `identifier()` rejects ARNs, `serviceAccount:`, `x-amz-id-2`, base64 IDs, and `recoveryPrincipal`. | **Addressed in design/spec/v2 map** — pre-hash rejection of empty/`null`/`latest`, pinned 8-field JCS tuple, `pid-`/`tx-` 64-hex IDs, reversible manifest alias table. |
| **H-08** | High | `A-15, E-20, E-21, E-52` | VR-04, VR-06 | Line 166 vs. 253 conflicting retention floors; unspecified whole-second truncation; unbounded S3 `Last-Modified` skew; raw `prep.utcnow()` and exact `<=` cross-clock checks in v1 validators. | **Addressed in design/spec/v2 map** — unified `writtenAt.upper + 2592000 s` floor, `ceil(written)`/`floor(retainUntil)`, bracketed UTC provider-skew estimation, validator skew-compatibility note. |
| **H-09** | High | `A-07, E-24, E-50, E-51` | VR-01, VR-02, VR-06 | PG `synchronous_commit` `PGC_USERSET`, `remote_write`, cancel-during-wait, missing STONITH & standbys for `R`/`C`; `CLOCK_MONOTONIC` suspend pause; `boot_id` cleanup block; unpinned peer clocks. | **Addressed in design/spec** — `remote_apply` + `flush_lsn` check + STONITH + 3 PG pairs, `CLOCK_BOOTTIME` + `>= 3` UTC Marzullo quorum, `boot_id` `HOLD`-only transition. |
| **H-10** | High | `A-16, A-17, E-27, E-28, E-60` | VR-03, VR-07 | `ListObjectVersions` is metadata-only; single-key scope misses siblings; qualification-only misses Stage 1 orphans; permanent-close & 1-create clash; 17 checks omit GCS/registry/engine/bootstrap/reverse-observer. | **Addressed in design/spec/v2 map** — full-run-prefix listing in qualification & Stage 1 + direct S3 readback, temporary pause, exempt registered `412`, 44 expanded negative checks + unexpected-`200` halt rule. |
| **M-01** | Medium | `A-21, E-25, E-26, E-29, E-30, E-35, E-47–E-49, E-58, E-59` | VR-01, VR-04, VR-08 | Inverted `inventory`/`audit` deposit order; incomplete `retentionDomains`; hardcoded Scaleway in `store-plan`/`check_package.py`; `qualification/`-only `audit_model.py`; single-proof `signed_audit.py`; impossible single-shot "Register once"; incident holds > 31 d; auto KMS rotation; dual-call GCS readback; `EP-05` pin omissions. | **Addressed in design/spec/v2 map** — `audit` before `inventory`, expanded `retentionDomains`, fork-not-mutate list, 2-stage `RESERVE`→`BIND_SCOPE`, S3 Legal Hold / GCS Event-Based Hold, disabled auto-rotation, dual-call GCS readbacks, expanded `EP-05` pins. |
| **M-02** | Medium | `A-20, E-61` | VR-07, VR-08 | Premature `status: final` & "closes the design questions"; "six review findings"; checklist omits 4 of 10 hold flags and 3 live-evidence slots; `check_authority_package.py` prints rather than asserts digests. | **Addressed in design/v2 checklist** — downgraded to `status: draft` / `1.1.0-draft`, aligned all 10 holds & 12 evidence slots in v2 checklist, noted `check_authority_package.py` limitation (code untouched). |
| **M-03** | Medium | `A-03, A-04, E-23, E-26, E-31–E-34` | VR-02, VR-04 | Public endpoints & leaf-cert pinning; quiet-partition epoch & extra split partitions; registry `Prepare` nonce; unlogged permanent close; late primary requests in Seal; cutoff boundary; path/GCS digest canonicalization. | **Addressed in design/spec** — VPCE/PSC + root trust stores, exact partition set + pinned epoch, verifier `Prepare` nonce, logged permanent close, primary-class lock + reader revoke, canonical POSIX NFC + verified-envelope `{digest}`. |
| **M-04** | Medium | `A-20, A-22` | VR-08 | `VR-08` summary omits named principals/CSRs/Dec 8–13 certs/RBAC names; missing wire/DDL/state-machine/policy/staging spec pack and zero effort estimate. | **Addressed in design + `implementation-spec-pack.draft.md` + `timing-and-effort-model.draft.md`** (49–80 person-days estimate). |
| **M-05** | Medium | `A-22, E-62` | VR-02, VR-03 | Flowchart `C --> R` contradicts sequence `C ->> V ->> R` and omits edges and client recorder. | **Addressed in `solution-design` `v1.1.0-draft`** flowchart and sequence diagram. |
| **L-01** | Low | `A-17, A-20, E-60, E-61` | — | Pin table omitted 2 of 4 SHA-256s; `sources` omitted 3 linked files; short-name aliases `intake`/`witnessReader`/`sealReader`. | **Addressed in `solution-design` `v1.1.0-draft` and v2 map.** |
| **L-02** | Low | `A-20` | — | Omitted `run-with-temp` in unittest command; companion docs (`design-s414:70`, `staging-sequence:29`, `tech-evaluation:108`) still cite stale `37` registry tests vs. `40`. | **Addressed in `solution-design` `v1.1.0-draft` and v2 checklist** (companion docs left untouched per non-mutation scope; drift explicitly noted). |

---

## Companion drafts created (all uncommissioned & non-mutating)

- [solution-design-s414-independent-archive-authority.md](solution-design-s414-independent-archive-authority.md) (revised to `1.1.0-draft`, `status: draft`)
- [principal-and-coverage-map.v2.draft.json](principal-and-coverage-map.v2.draft.json) (proposes amendment to pinned v1 map; does not supersede it)
- [verifier-review-checklist.v2.draft.json](verifier-review-checklist.v2.draft.json) (proposes amendment to pinned v1 checklist; does not supersede it)
- [implementation-spec-pack.draft.md](implementation-spec-pack.draft.md) (wire APIs, DDL, state machines, serialization, draft policies, TLA+ invariants)
- [timing-and-effort-model.draft.md](timing-and-effort-model.draft.md) (`N = 43` hop math, segment comparison, 49–80 person-day estimate)
