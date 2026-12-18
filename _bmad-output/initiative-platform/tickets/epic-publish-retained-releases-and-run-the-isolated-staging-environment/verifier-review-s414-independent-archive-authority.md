# Story 4.14 independent archive authority — Verifier review package

**December 18, 2026 · Status: `design-commissioned-operationally-held` · Story 4.14 `in-progress`**

On **2026-12-18**, the Administrator commissioned the bounded offline independent archive authority design under Platform's sole-operator model. Provisioning, live qualification, credential issuance, Stage 1 (`00-access-cluster.yaml`), namespace creation, and Timesheets deployment remain strictly on **HOLD** (`authorizationGranted: false`, `provisioningAuthorized: false`, `liveQualificationAuthorized: false`, `credentialIssuanceAuthorized: false`, `stage1Released: false`, `applicationDeploymentAuthority: withheld`).

This package prepares the exact proposed sole-operator technical principal roster, complete effect-path coverage map, retention/timing contracts, carried-forward qualification controls, and 8-area review checklist for independent verifier review before any package returns to the Administrator.

## Pinned offline artifacts

| Artifact | SHA-256 | Role |
| --- | --- | --- |
| [Principal and coverage map](../../walkthrough-s414-stage1-successor/custody/authority/principal-and-coverage-map.draft.json) | `56d9717241695b2d248626d6e48c7aa08c9625680d7861c709e3261d4609d375` | 18 disjoint proposed technical principals, 6 effect-path coverage rows, dual retention domains, 900 s timing budget, 17 access checks + 4 extra controls |
| [Verifier review checklist](../../walkthrough-s414-stage1-successor/custody/authority/verifier-review-checklist.draft.json) | `2419b7e36c397a41425388f3be5d4c10e0f71373a13553bab7310afebde40e97` | 8 review areas (`VR-01`–`VR-08`), zero live runs, null sign-off and live evidence pointers |
| [Historical 17-check verification draft](../../walkthrough-s414-stage1-successor/custody/provisioning/verification.draft.json) | `9cac451954b76a8a53f685c97297d106c7aa707911b8d4be74cc28ea070c684b` | Pinned unchanged source for the 17 carried-forward prohibited operations |
| [Confirmed v1 role review](../../walkthrough-s414-stage1-successor/custody/receipt-role-review-20261214.json) | `b56a17774c62ee35ac50e70229faf1e7de56896cdb87c6850cb1ebc1fe0d15b5` | Pinned unchanged source for the three Stage 1 v1 signer namespaces |

## Sole-operator technical principal roster (18 principals)

One human (Jérôme Piquot) serves as Platform owner, evidence-source owner, and Administrator. Separation relies on **18 distinct technical principals** with non-overlapping proposed identities, key custody domains, signing namespaces, and execution environments:

| Duty group | Proposed technical principals | Separation boundary |
| --- | --- | --- |
| Policy | `s414-policy-administrator` (`hexalith-s414-archive-policy-v1`) | Off-cluster Administrator terminal; approves policy digests and trust roots; no direct archive or audit-custody administration rights. |
| Evidence source | `s414-archive-evidence-source` (`hexalith-s414-archive-source-v1`) | Archive authority service; records ordered effects and signs cutoffs/quiet intervals; forbidden from audit custody admin, key release, routing, or retention changes. |
| Archive runtime | `s414-archive-intake`, `s414-archive-witness-reader`, `s414-archive-seal-reader` | Scoped strictly to registered conditional creates (`If-None-Match: *`) or exact-version/retention reads on primary (`inputs..validation`) vs. closing (`inventory..witness`) classes. |
| Audit custody | `s414-audit-custody-authority` (`hexalith-s414-audit-custody-v1`), `s414-audit-version-reader` (`hexalith-s414-audit-version-readback-v1`) | Independent off-cluster custody boundary with separate keys and off-host recovery; zero archive object write or source-signing authority; separate read-only audit version reader. |
| Independent verification | `s414-independent-verifier` (`hexalith-s414-independent-verifier-v1`) | Isolated read-only verifier job outside apply/source jobs; challenges cutoffs, verifies v1 receipts, joins, fences, and timing; produces read-only attestations for Administrator review. |
| Protected registry | `s414-protected-run-registry` (`hexalith-s414-run-registry-v1`) | Pins run scope/heads/deadlines, acknowledges intents, commits guarded disposition once, and latches terminal HOLD; recovery cannot rewind run IDs, heads, signer status, or dispositions. |
| Stage 1 workflow & v1 signers | `s414-stage1-apply-job`, `hexalith-staging-observer-20261212`, `s414-stage1-apply-signer`, `s414-stage1-observer-signer`, `s414-stage1-retention-witness` | Preserves all three confirmed v1 signer namespaces (`apply-evidence-v1`, `observer-evidence-v1`, `retention-evidence-v1`); zero direct archive or audit-custody access; apply and observer jobs/signers/triggers strictly separated. |
| Excluded adjacent & bootstrap | `hexalith-admin-jpiquot-20261206`, `s414-attempt-store-writer`, `scaleway:iam:app/hexalith-staging-recovery`, `s414-archive-bootstrap-provisioner` | Routine cluster Admin and existing `hexalith-staging-attempt-store` / `hexalith-recovery-points` principals have zero archive/custody rights; bootstrap provisioner terminates and is verified absent before qualification. |

## Effect-path coverage map (`EP-01` through `EP-06`)

All six effect-path rows across the four required families are mapped in [principal-and-coverage-map.draft.json](../../walkthrough-s414-stage1-successor/custody/authority/principal-and-coverage-map.draft.json) with `verifiedLive: false`:

1. **`EP-01` (Object requests):** Archive authority commits staged encrypted bytes, immutable version, `writtenAtUtc`, policy generation, and protected request/response ID atomically; fenced after seal readback and closed via signed cutoffs acknowledged by `auditCustody`.
2. **`EP-02` (Archive configuration):** Every policy, Object Lock/COMPLIANCE default, versioning, encryption, lifecycle, or public-access change is serialized in the control log (including reversal-and-restore); `routineAdministrator` is explicitly denied; control head is fenced through durable acknowledgement.
3. **`EP-03` (Host/backend/KMS/emergency):** Direct backend payload writes, retention shortening, deletion, and alternate endpoints are denied by effective immutability and KMS policies; any emergency activation must durably mark the run ineligible in `protectedRunRegistry` before taking effect.
4. **`EP-04` (IAM & bootstrap):** Principal/IAM mutations emit signed control events; cross-domain role assumption is denied; `temporaryProvisioner` termination is independently verified before qualification registration.
5. **`EP-05` (Policy, jobs, signers & registry):** Policy/run digests are pinned independently of receipt bundles; job runtimes/triggers are pinned; signer validity is checked pre- and post-witnessing; registry writer lock holds fence until durable custody acknowledgement or deadline expiry.
6. **`EP-06` (Source publishing & independent custody):** Verifier challenges each source/partition (including quiet zero-event intervals preserving head); `auditCustody` persists immutable audit proof and signs durable acknowledgements under separate off-host keys/recovery; `auditVersionReader` independently reads back exact versions and retention.

## Verifier review areas (`VR-01` through `VR-08`) and open substantiation gaps

| ID | Area | Offline status | Substantiation still required before any live qualification recommendation |
| --- | --- | --- | --- |
| `VR-01` | Independent change history | Rehearsed in fixtures (`30` audit + `40` registry tests) | Concrete provider/host/KMS effective policies proving no single authority can alter evidence and suppress its own control record. |
| `VR-02` | Complete delivery through each cutoff | Rehearsed in fixtures (including commit-to-ack fence) | Cross-authority overlapping fence enforcement beyond single-SQLite local serialization and measured drain/acknowledgement bounds. |
| `VR-03` | Exact actor, bytes, and version | Rehearsed in fixtures | Selected archive implementation proof of one-to-one protected request/response ID binding and repeat conditional-write conflict with independent version inventory proving no second version. |
| `VR-04` | Independent retention | Rehearsed in fixtures (`COMPLIANCE`, `2,592,000 s` from `writtenAtUtc`) | Separate off-cluster custody key/recovery domain proof and independent exact-version retention readbacks in both archive and audit custody domains. |
| `VR-05` | Sole-operator separation | Validated in offline authority map (`18` principals) | Concrete principal IDs, public keys, pinned job definitions/triggers/runtimes, and off-host recovery authentication evidence. |
| `VR-06` | Timing budget (`< 900 s`) | Allocated (`750 s` planned + `150 s` reserve; unmeasured) | Measured critical-path elapsed timing under approved inventory size, delayed delivery, and recovery with protected time source and measured clock uncertainty. |
| `VR-07` | Carried-forward qualification controls | Bound (`17` prohibited operations + `4` extra controls) | Separately signed live qualification execution recording explicit effective permission/denial outcomes (missing targets, timeouts, and generic errors remain inconclusive). |
| `VR-08` | Stage 1 hold boundary | Held | Separate Stage 1 successor packet (prior credential disposition, fresh operational issuance/readback, fresh signed external-etcd recovery attestation, corrected 16-object target/collision receipt) and separate exact-byte 4-object RBAC decision + independent observer readback. |

## Reproducible offline checks

```sh
python3 -B _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/authority/check_authority_package.py
python3 -B -m unittest discover -s _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/authority -v
```

All operational flags stay `false`, `liveTestsRun: 0`, and `applicationDeploymentAuthority: withheld`. Scaleway `fr-par`, archive provisioning, live qualification, credential issuance, Stage 1, and Timesheets deployment remain on **HOLD**. [Independent archive authority design](design-s414-independent-archive-authority.md) · [Staging sequence](staging-sequence.md#administrator-decision) · [Stage 1 prerequisites](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#prerequisites-for-a-new-packet)
