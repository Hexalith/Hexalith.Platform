# Story 4.14 · Stage 1 Administrator handoff · December 13, 2026

**HELD. Do not sign or execute this r4 packet.** The target expires at
`19:44:30Z`, before the last r3 certificate expires at `20:30:16Z`. The two
issuances use the same Kubernetes usernames. The public evidence does not
establish that earlier credentials are fenced. The [unsigned draft](authorization.draft.json)
keeps `currentRecoveryPoint` and both decision-window fields null. The
application principal remains unissued and unbound. Story 4.14 stays
`in-progress`.

## What the public records establish

All times below are UTC on December 13 unless otherwise stated.

1. The [recovery decision](../s414-stage1-recovery-20261213/reviewed/authorization.json)
   covered an external-etcd snapshot and a fenced restore. The [signed public
   attestation](../s414-stage1-recovery-20261213/current-recovery-point.json)
   records revision `59193310`, 2,628 keys, an independent read of the same
   immutable version, equal restored state and distinct cluster and member IDs.
   The Administrator verified it at `19:06:19Z`. Its deadline is
   **December 14 at 17:45:39Z**. The private originals remain in restricted custody.
2. The [19:09:14Z refresh](../s414-stage1-recovery-20261213/target-refresh-refusal.json)
   stopped when all three [r3 requests](../s414-op-certs-20261213-r3/issuance-readback.json)
   returned `NotFound`. Missing requests do not establish certificate revocation.
3. A [new inventory](../s414-stage1-prep-20261213-op-reissue-r4/target-observation.json)
   preceded the [signed r4 issuance](../s414-op-certs-20261213-r4/authorization.json).
   The [19:29:16Z readback](../s414-op-certs-20261213-r4/issuance-readback.json)
   shows three new CSR UIDs and public keys for the same request names and
   principals. Both generations could authenticate as the same users during
   the overlap. A grant to a username cannot distinguish those generations.
4. The [post-issuance observation](../s414-stage1-prep-20261213-r4/target-observation.json)
   at `19:29:30Z` matched the r4 identities. Only **12 of 16** lookups support
   absence. We withdraw the four ValidatingAdmissionPolicy absence claims for
   `staging-owned-objects`, `staging-pod`, `staging-pv` and `staging-pvc`.
   The pinned collector queried `validatingadmissionpolicys`. A `NotFound`
   response on that invalid endpoint leaves each policy's existence unknown.
   It records zero mutations and zero Secret queries. The offline preparation
   reused those public bytes without contacting the cluster.

| Principal | r3 expiry | r4 expiry |
| --- | --- | --- |
| Shared | 20:30:15Z | 23:29:14Z |
| Environment | 20:30:16Z | 23:29:15Z |
| Observer | 20:30:16Z | 23:29:15Z |

## Offline verification

The pinned Administrator signatures and artifact digests verified for both
issuances at their readback times and for the recovery decision. The public
attestation and its [detached signature](../s414-stage1-recovery-20261213/current-recovery-point.json.sig)
verified against the recovery namespace. At `19:34:02Z`, the unmodified
`validate_stage1` checked the [exact recovery references](current-recovery-point.ref.json)
and the r4 observer reference together on an in-memory copy of the draft.
That check releases no hold. The pinned validator does not enforce disposition
of earlier credentials. The blocked plan's `principalEvidence` points to
December 12 qualification fingerprints and cannot establish the identities
of the operational certificates.
The [assessment](assessment.json), five manifests and [plan](plan.json)
reproduced byte for byte from the [separate inputs](../s414-stage1-prep-20261213-r4/inputs.stage1-rendered.json).
The plan records `planSha256` `9309a31814ca07f8274344d155d9dfaf29d7817079353fdb014132325c563a36`.
All live and approval flags remain false. No signing, server dry-run,
execution or independent live verification occurred during this offline check.

| Artifact | SHA-256 |
| --- | --- |
| Target receipt | `43b4e1519a60a2f92e41145804a02d877e5002868bc1abcd19318089ced3f651` |
| Render inputs | `888f9ac6b706ca25c18ecefb067b8a26ccf4ab057b43e48ae3071e3a24628c57` |
| Issuance readback | `0cbbb247d7ebb68770927f0796d0524365f86c2f877dfb5d0829980a91d1feeb` |
| Plan file | `0a669c39cca5acd135387e0e687608b196cff0c89c8eae099f889668b6b3243b` |
| Stage 1 unsigned draft | `37137458738f39d13073c63245adde8b170bfdca6afc378550fac5d856444dd8` |
| [Four cluster RBAC objects](rendered-manifests/00-access-cluster.yaml) | `df9c9d565820e2fd91ce5d3107697b1bf5a7031ac3ae0ff95b80f7939ad92fac` |

## Before any later decision

Before refreshing, correct and verify
`/apis/admissionregistration.k8s.io/v1/validatingadmissionpolicies/<name>`
in a separately reviewed successor. Repeating the pinned collector cannot
resolve the four unknowns. Independently confirm earlier credential expiry
or effective fencing and account for custody, including the separate observer.
Before any apply, require fresh authorized target and collision evidence for
all 16 names and bind each operational principal to its exact current certificate
fingerprint from the verified issuance readback. Stop on missing CSRs, identity drift
or expiry. Regenerate a separate unsigned packet. Revalidate the recovery
references for the full proposed window, then bind them as `currentRecoveryPoint`
only while valid. Refresh expired evidence through its own authorized path.

The [Administrator contract](../../../../../../eng/staging-foundation/POST-428-ADMINISTRATOR-HANDOFF.md#public-recovery-attestation-for-stage-1)
and executor remain byte-pinned by the recovery decision. Stage 1 still requires
a separate signed decision for the four cluster RBAC objects alone and a
separate observer readback. Namespace creation, later stages and application
deployment remain withheld.
