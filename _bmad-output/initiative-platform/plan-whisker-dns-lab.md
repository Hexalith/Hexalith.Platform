---
title: 'Isolated Whisker DNS fallback lab'
type: chore
ticket: ''
created: '2026-12-05'
status: built
baseline_revision: '2af8016d59d2c16dc3ee7d16098ed9aa28306925'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: [eng/cluster-management/RANCHER-WHISKER-DNS-TEST-DESIGN.md]
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem.** Retained evidence does not show whether Whisker itself retries truncated DNS over TCP or uses the recovered address.

**Approach.** Run each of the three synthetic cases once against a fresh unmodified Whisker backend. Success means the client-side trace, mTLS List call and complementary controls agree. If any required evidence is absent, record “TCP fallback not proven.”

## Boundaries & Constraints

**Always.** Use a clean disposable worktree and `run-with-temp`. Use the retained linux/amd64 image pin, original command and image-selected Go resolver mode. Stage public immutable dependencies before execution. Use synthetic DNS, Goldmane and certificate material only. Save only sanitized evidence outside scratch.

**Never.** No Story 4.28 execution, cluster reads/writes, validation request signing/execution, baseline acceptance, hold release or live qualification. No cluster DNS route, upstream forwards, production trust, host shortcuts or helper DNS queries.

## I/O & Edge-Case Matrix

| Case | DNS response for the pinned A question | Required outcome |
| --- | --- | --- |
| Normal UDP | Complete A, TC=0 | Same address used, mTLS List observed, HTTP success, no TCP DNS for A |
| Truncated UDP | TC=1 without A, complete A only on TCP | Client-side TC=1 then same question to same resolver over TCP, matching complete answer and subsequent mTLS List and HTTP success |
| Missing TCP answer | Same TC=1, withhold TCP answer through observation deadline | No complete TCP answer, List or HTTP success. Record whether TCP question arrived |

</frozen-after-approval>

## Code Map

- `eng/cluster-management/RANCHER-WHISKER-DNS-TEST-DESIGN.md` governs attribution, controls and evidence. Keep it unchanged.
- `_bmad-output/implementation-artifacts/evidence/epic-4/4-1/20261130t1955z-hop2-preparation/registry-digests.tsv` binds Whisker v3.32.4 index `sha256:785ad4b727954d4fa6ec2129f3a7097c864a109717f027d6098ab0dad149c9a9` and linux/amd64 manifest `sha256:d634dbcf4e8e00de92fea436a9becacd173359f449fe7d57f593918a495cfbe2`. Quay returned matching manifest bytes and the original `/whisker-backend` CMD. The retained Hop 2 closeout reports a match for all running image digests, but the per-Pod postflight receipt is not available here.
- [Tagged Whisker configuration](https://raw.githubusercontent.com/projectcalico/calico/v3.32.4/whisker-backend/pkg/config/api.go) accepts `GOLDMANE_HOST`, `TLS_CERT_PATH`, `TLS_KEY_PATH` and `CA_CERT_PATH`. The successful trigger was direct HTTP GET `/flows` on 8080 with no watch parameter. The pinned app calls the plain `ListenAndServe` path. Its separate Goldmane connection uses mTLS. [Tagged Goldmane protocol](https://raw.githubusercontent.com/projectcalico/calico/v3.32.4/goldmane/proto/api.proto) defines `/goldmane.Flows/List` and its result metadata. Return one distinctive synthetic flow and require its marker in the positive HTTP response.

## Tasks & Acceptance

**Execution**

- [x] `eng/cluster-management/whisker-dns-lab/` — add a standalone runner, deterministic responder, client-side observer and fixture-only tests.
- [x] `_bmad-output/lab-evidence/whisker-dns-fallback/` — save JSON per case plus a summary and checksums outside the scratch tree. Do not mix with operational evidence.

**Acceptance criteria**

- Before starting Whisker, confirm an isolated internal bridge, no published ports or external routes, only lab peers, verified resolver file with no hosts shortcut, and active client-side capture. Stop and record a reason if any check fails.
- When a positive case finishes, correlate the exclusive Whisker address, question and resolver endpoint in order and validate the transaction ID separately per transport. Correlate complete DNS answer with the fixture RPC peer and HTTP result.
- When a case has missing evidence, capture loss, an unexpected question or peer, or a deadline breach, do not claim fallback. Record the test image, fixture digest, resolver setting, trigger, UTC window and per-case disposition.

## Implementation Notes

- The retained image pin ran unmodified. Link setup, strict synthetic CA validation and the image’s plain HTTP listener were resolved before any `/flows` GET. Sanitized aborted-attempt evidence is retained separately. The successful fixture run is bound to the disposable source snapshot `a209afbe2a532968c9468379a52dee86c69f4fa9`.
- All three cases passed with zero capture drops. The truncated A reply preceded the matching TCP question and complete response, then the authenticated synthetic List call and the HTTP flow marker. The missing-answer control attempted TCP twice but had no RPC and returned HTTP 500.
- The lab used `192.0.2.3:53`, not the retained node-local candidate `169.254.25.10:53`. The live process resolver was not checked.
- Quick review tightened preflight, deadline, verdict and cleanup checks for future runs. All 25 fixture-only tests passed. The tightened verifier independently accepted all three saved cases, including all preflight checks and the observed deadlines. No application trigger was repeated, and no evidence files were regenerated.

## Plan Change Log

## Review Triage Log

Quick review found 0 high, 5 medium, 0 low, 0 false and 0 maybe-false findings.

| Finding | Verdict | Route | Evidence |
| --- | --- | --- | --- |
| Missing named preflight checks | medium | patch | The launch and offline verdict guards accepted all present values without requiring every check. All named checks were true in the saved run. |
| Relative HTTP deadline and unchecked timeout | medium | patch | The fixture socket timeout applied per operation, and the negative verdict accepted any timeout. The saved control returned HTTP 500 after about two seconds, inside the eight-second window. |
| Positive case verdict before controls | medium | patch | A truncated-case JSON could say proven even if a later control failed. All three saved dispositions passed. |
| Interruption can bypass cleanup | medium | patch | A signal during collection could skip cleanup and synthesize an unstarted, cleanup-verified record. The saved run completed cleanup for all three cases and independent Docker inventory checks found no remaining lab resources. |
| TLS preparation omitted from startup deadline | medium | patch | The startup deadline began after certificate generation even though the recorded case start preceded it. The saved cases reached listener readiness in about six to seven seconds from their recorded starts. |

## Design Notes

Use a fresh Docker `--internal` isolated-gateway bridge for each case with IPv6 disabled. Bind Whisker to synthetic `192.0.2.2`, the resolver and Goldmane to `192.0.2.3`. Replace the test resolver file only with `nameserver 192.0.2.3` and `options ndots:1 timeout:2 attempts:1`. Record the retained first-hop candidate `169.254.25.10` and that the live process resolver and search configuration were not captured. Do not force a resolver implementation.

Pin `goldmane.whisker.test.`, class IN, A = `192.0.2.3`, AAAA = complete NODATA on UDP in all cases. Allow A and AAAA for that name and ancillary IN TXT for `_grpc_config.goldmane.whisker.test.`, answered with complete UDP NODATA. Observe the client-facing namespace before backend startup. Use one HTTP request per fresh backend. Bound each case to 10 seconds for startup, 8 seconds for the request/observation window, and 5 seconds for orderly collection and teardown. The missing-answer case's planned observation deadline is a negative control, not an infrastructure timeout. Persist decoded synthetic observations only.

## Verification

- Run fixture-only parser and verdict tests, including wrong transaction ID, wrong peer, reordered evidence and missing-answer checks.
- Run the three cases under `run-with-temp` and verify all disposable networks and containers are removed. Check saved evidence against the three criteria and keep the verdict separate from live qualification.
