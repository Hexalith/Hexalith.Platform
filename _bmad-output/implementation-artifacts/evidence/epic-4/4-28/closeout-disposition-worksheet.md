# Story 4.28 Administrator disposition worksheet

**Unsigned review material. No operational authority.** Use this worksheet to prepare separate decisions for the historical authorization gaps and the exact image gaps. It does not backdate an approval, approve a restore or change, or release Story 4.28, staging 4.14, G1, or reconnection. Keep signed private decisions, raw inputs and custody details outside Git.

## Historical attempt decisions

| Decision to prepare | Exact observed evidence to bind | Choice to record |
| --- | --- | --- |
| P2 launch, `2026-12-06T12:03:18Z` | [Launch receipt](s428-stage-p2-vm-20261206/launch-result.json) SHA-256 `2d05e380a52169604cd5e32956fdc78d32151cd41041791e67f2c5868bbb5a10`, recorded seed ISO SHA-256 `9e40ce83d3807c278899af4dabaa8c10109e94773785c11050a262d84e9a51be`, and the extracted NoCloud digests from private custody. Attach the earlier decision comparison and [later signed decision](s428-stage-p2-vm-20261206/decision.json). | Recover a contemporaneous signature covering both the time and observed launch bytes, or state which observations can be credited and what separately approved successor evidence is required. The earlier decision's window fits but its `user-data` differs. The later decision's bytes fit but its window does not. |
| Passing P8 procedure, `2026-12-06T17:22:31Z` | [Result](s428-stage-p8-backup-restore-20261206/result.json) SHA-256 `4d1dcdf97d4ddccfd4783d2833c12fc8c297d54f4843707626484f642abda428`, observed runner SHA-256 `0bf7bca45fa761b317ffd77a97d9363ab1ac0ee45b578eb20e1164657cd0911c`, and [signed decision](s428-stage-p8-backup-restore-20261206/decision.json), which binds runner SHA-256 `ba83366943062ba0c1d86b5465ffd8e7aa37ce1e0439f73022ba7908448a5c09`. | Recover a contemporaneous amendment covering the observed runner, or state which backup/readback and archive findings can be credited and what must be requalified. Even an applicable amendment would not turn archive inspection into a running restore. |

The [historical reconciliation](closeout-evidence-review.md#historical-input-and-receipt-reconciliation) records the source comparisons. The exact P1 worksheet and original P8 decision-bound runner were recovered. Neither recovery supplies authorization for the observed P2 launch or the passing P8 runner.

## Artifact dispositions by exact image

The [machine-readable reconciliation](management-image-archive-reconciliation.json) supplies the runtime IDs, archive hashes and exact report hashes for these rows. Its SHA-256 is `78fdd7f51e08eb1c6cdb1d62adbe8f3668444b6534da262460af95f30ec0a195`. Use the exact `linux/amd64` scan subject alongside the observed identity form. A registry platform manifest, a locally reproduced Docker-save manifest and a bare config ID are different identities.

| Repository | Scanned platform digest | Retained evidence |
| --- | --- | --- |
| `rancher/rancher-webhook` | `sha256:12a2fd191cbe9f077e8f0a9f582f3f2929f7d648e8a6a56ec7b0cd61e5f5b2a3` | P4 receipt scan and verified management archive content. Retained raw workload index also matches this child. |
| `rancher/fleet` | `sha256:e79808afc915b5cd6a83a436e0a78c51b155bc202cd5cf23460c8b46ff0fe843` | P4 receipt scan and verified management archive content. |
| `rancher/fleet-agent` | `sha256:c1b119219cbdc427f09f52cfb7d2d8503fe2e13dae4f970040b1706a4acc2537` | P4 receipt scan and verified management archive content. |
| `rancher/system-upgrade-controller` | `sha256:b5666f458b20a13c0c0cebfd34b05d24b6be29f5e0780f52738aa03dc835f3df` | P4 receipt scan and verified management archive content. |
| `rancher/turtles` | `sha256:24bbd9e500fb86f391989e8e23acadd770120e51cb2af121bf414554d483bb06` | P4 receipt scan and verified management archive content. |
| `rancher/cluster-api-controller` | `sha256:9338369cbe4c00e2a3765283b153a55b26522b749388b8d6a115885563957fb4` | Local scan, with one high, three medium and one unknown findings. The running controller reports a bare config ID, not a runtime manifest. |

For each exact digest, record two distinct outcomes.

1. **Historical** — attach contemporaneous pre-use provenance, scan, scanner/database identity and approval if recovered. Otherwise record how the unmet gate affects historical credit and which proof is required next. Neither an exact content match nor a later decision establishes that the pre-use gate passed.
2. **Forward** — bind the exact intended use and render, publisher evidence or exact equivalent provenance, runtime identity, and current digest-bound SBOM and scan with scanner/database identity. Record whether to exclude or replace the digest, or accept a specific exception with its scope, findings, mitigation, owner and expiry. Do not treat the Cluster API controller's config-only match as manifest-level proof. A forward disposition is not an install or restore decision.

The six rows are the known gaps, not the complete realized inventory. AC10 still requires comparing observed, rendered and approved sets for both clusters, including runtime-only and removed or completed containers where relevant, and checking the original Helm signature and exact OS/stack evidence. [Artifact and runtime evidence checklist](closeout-readiness.md#artifact-and-runtime-image-evidence)

## Separate forward scopes

Once an operator and target inputs are available, prepare separate decisions for the missing access and preservation results, native continuity and the fenced restore. Bind each expected result to an exact vantage or principal, operation, authorized window, reviewed procedure digest and independently read-back encrypted receipt. Reuse the positive browser evidence and signed captures only within their demonstrated scope. Do not repeat deployment, registration or credential cleanup to create evidence.

- Use the [remaining evidence matrix](closeout-readiness.md#operational-evidence-still-to-collect) for independent network refusals, named-principal denials, management administration and representative application smoke, policy and effective deployment authority, and outage and direct maintenance outcomes.
- Qualify the separate native and application restore paths and effective authority under [the successor recovery procedure](../../../../../eng/cluster-management/RANCHER-RECOVERY.md#running-restore-qualification). Keep the target fenced even after a passing drill.
- Request signed Administrator closeout only after the remaining outcomes and historical dispositions are complete. Treat restoration, downstream reconnection, staging 4.14 and G1 as separate decisions.
