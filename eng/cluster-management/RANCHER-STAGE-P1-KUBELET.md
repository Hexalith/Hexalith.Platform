# Story 4.28 Stage P1 — `node1` kubelet reservation and disk-eviction packet (Executed & Verified)

**Status: Executed and verified (2026-12-06). Stage P1 complete.** The Administrator's detached SSH signature on [decision.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p1-kubelet-20261206/decision.json) ([decision.json.sig](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p1-kubelet-20261206/decision.json.sig), [SHA256SUMS](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p1-kubelet-20261206/SHA256SUMS)) verified offline under namespace `hexalith-stage-p1-kubelet` for `jpiquot@itaneo.com` with pinned key `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`:

- `decision.json` SHA-256: `ccd110cb8deffdda3cc74218610f9299bd0cfb2ab9048b503119aa6ae089089e`
- `decision.json.sig` SHA-256: `a78c9a567836b35c2f90de0371ead307f2d63ea45288581d92d2988bbb7cbf62`
- Authorized UTC window: `2026-12-06T11:18:54Z` → `2026-12-06T13:18:54Z`
- Verified execution outcome ([result.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p1-kubelet-20261206/result.json), SHA-256 `3f89ad5d3f6dc457ecae087bd1ff444581b9a8805f5bb913f7d497e2990d4a81`, executed `2026-12-06T11:40:13Z`):
  - Pre-flight shared-root headroom: `85.38%` free space, `98.61%` free inodes.
  - `Node.status.allocatable`: CPU `31600m` → `25100m` (`-6500m` exact), Memory `127653983951` B → `100391007951` B (`-27262976000` B = `-26000Mi` exact).
  - Post-restart state: `Ready=True`, zero pressure (`MemoryPressure=False`, `DiskPressure=False`, `PIDPressure=False`), **28 Bound PVCs** preserved identically.
  - Readback digests: host `/var/lib/kubelet/config.yaml` before `7f65e73efae2b8959614bf245300e165b0545392a16db5017f683cd0734e4a3d` → after `bb15b1501857f50539a10974907f01129cbe63bafa618b9c3f59515a631efe9d`; `ConfigMap/kube-system/kubelet-config` after `b719ad1d8a212da7e7dde4c0da2ae5f84f317fdfc219b66aebe8eba49ba02959`.

Grounded in the signed [placement policy decision](RANCHER-PLACEMENT-DECISION.md) (`s428-placement-policy-20261206`) and signed [Path B Calico baseline decision](RANCHER-CALICO-BASELINE-DECISION.md) (`s428-calico-baseline-20261206`). This Stage P1 authorization is now spent; Stage P2, Stage P3, Rancher install/import, cleanup, isolated restore, staging 4.14, and G1 remain held pending their separate signed decisions.

## 1. Exact mutation boundary (narrow scope on `node1`)

Only these two kubelet configuration surfaces may be modified during Stage P1:

1. Host file `/var/lib/kubelet/config.yaml` on `node1` (preserving file owner/mode, after capturing a timestamped backup and verifying its SHA-256 readback).
2. Cluster ConfigMap `kube-system/kubelet-config` (`data.kubelet`) via optimistic concurrency (`resourceVersion`) so future `kubeadm upgrade` operations preserve the guardrails.

Only four keys inside `KubeletConfiguration` (`kubelet.config.k8s.io/v1beta1`) change, rendered and verified locally by [stage_p1_kubelet.py](stage_p1_kubelet.py) (SHA-256 `e2da33cc889f4507c995081c015fa4d72f16ba078b9629fa5cd2ea56234ded83`):

| Key | Verified pre-change baseline | Approved Stage P1 value |
| --- | --- | --- |
| `kubeReserved` | `cpu: 200m`, `memory: 250Mi` | **Unchanged** (asserted before & after) |
| `systemReserved` | `cpu: 200m`, `memory: 250Mi` | `cpu: 6700m`, `memory: 26250Mi` |
| `evictionHard` | `memory.available: 5%`, `pid.available: 10%` | Add `nodefs.available: 15%`, `nodefs.inodesFree: 5%`, `imagefs.available: 15%`, `imagefs.inodesFree: 5%` |
| `evictionSoft` | `memory.available: 10%` | Add `nodefs.available: 20%` |
| `evictionSoftGracePeriod` | `memory.available: 2m0s` (or `2m`) | Keep `memory.available: 2m0s`, add `nodefs.available: 5m0s` |

**Explicitly excluded from Stage P1:** no `libvirtd` activation, no `virbr-mgmt` bridge, no VM creation, no firewall edits, no DNS/CA/TLS edits, no pod evictions/deletions, no Calico/NetworkPolicy/Dapr/etcd/OpenEBS changes, no Rancher install or import.

## 2. Pre-flight stop conditions (abort before any write)

Stop immediately with zero mutations if any check fails:

1. Direct CA-verified native API confirms `kube-system` UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557`, Kubernetes `v1.36.7`, `node1` `Ready=True` and schedulable, `MemoryPressure=False`, `DiskPressure=False`, `PIDPressure=False`, and exactly **28 Bound PVCs**.
2. Shared-root filesystem (`/` backing `/var/lib/kubelet` and `/var/lib/containerd`) reports `>= 25%` free space and `>= 15%` free inodes (prevents immediate eviction when enabling `20%` soft / `15%` hard thresholds).
3. Local offline run of `python3 eng/cluster-management/stage_p1_kubelet.py patch` against the fetched `/var/lib/kubelet/config.yaml` succeeds (proves zero baseline drift, `kubeReserved` unchanged, no unsafe `enforceNodeAllocatable: system-reserved` without `systemReservedCgroup`, and exact 4-key diff).
4. Timestamped backup of `/var/lib/kubelet/config.yaml` and `kube-system/kubelet-config` is written and SHA-256 readback verified before applying the patched file.

## 3. Execution, post-checks, and automatic rollback trigger

1. Atomically install the verified candidate `/var/lib/kubelet/config.yaml` (verifying remote SHA-256 matches the local rendered candidate before restarting) and run `systemctl restart kubelet`.
2. **Automatic rollback trigger:** if `systemctl is-active kubelet` is not `active` within 30 s, or `node1` does not report `Ready=True` and pressure-free within 60 s, immediately restore the timestamped backup `/var/lib/kubelet/config.yaml`, restart `kubelet`, verify `Ready=True`, preserve evidence, and stop.
3. Run `python3 eng/cluster-management/stage_p1_kubelet.py verify-post` on pre/post `node1` JSON and pre/post Bound PVC tuples, requiring:
   - Exact `Node.status.allocatable` delta of `-6500m` CPU (`31600m` → `25100m`) and `-26000Mi` RAM (`-27262976000` bytes).
   - `Ready=True`, `MemoryPressure=False`, `DiskPressure=False`, `PIDPressure=False`.
   - Zero pod evictions/disruptions and all **28 Bound PVCs** identical (namespace, name, UID, PV).
4. Only after steps 1–3 pass, update `kube-system/kubelet-config` ConfigMap `data.kubelet` with the exact same verified YAML (optimistic concurrency on `resourceVersion`) and read back its SHA-256 to confirm parity with `/var/lib/kubelet/config.yaml`.
5. Retain sanitized execution summary and encrypted raw receipts outside Git.

## 4. Signed Stage P1 execution authorization payload (reference copy)

The verified signed record is retained in [decision.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p1-kubelet-20261206/decision.json) (`decidedAtUtc: 2026-12-06T11:18:54Z`, window `2026-12-06T11:18:54Z` → `2026-12-06T13:18:54Z`), with detached signature [decision.json.sig](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p1-kubelet-20261206/decision.json.sig) and checksum ledger [SHA256SUMS](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p1-kubelet-20261206/SHA256SUMS) (signed via [sign_stage_p1_decision.sh](sign_stage_p1_decision.sh)). Execute with [run_stage_p1_kubelet.sh](run_stage_p1_kubelet.sh) (`--dry-run` first, then `--apply`).

```json
{
  "schemaVersion": 1,
  "story": "4.28",
  "decisionId": "s428-stage-p1-kubelet-20261206",
  "stage": "P1",
  "mode": "bounded-live-kubelet-guardrail-update",
  "approver": "Administrator",
  "principal": "jpiquot@itaneo.com",
  "pinnedKeyFingerprint": "SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk",
  "signatureNamespace": "hexalith-stage-p1-kubelet",
  "decidedAtUtc": "<YYYY-MM-DDTHH:MM:SSZ>",
  "windowStartUtc": "<YYYY-MM-DDTHH:MM:SSZ>",
  "windowEndUtc": "<YYYY-MM-DDTHH:MM:SSZ>",
  "target": {
    "kubeSystemUid": "b5860674-1d1e-4a3b-b413-e1bb3b9a4557",
    "hostName": "node1",
    "kubernetesVersion": "v1.36.7",
    "allowedHostFiles": [
      "/var/lib/kubelet/config.yaml"
    ],
    "allowedClusterObjects": [
      "ConfigMap/kube-system/kubelet-config"
    ],
    "allowedSystemdUnits": [
      "kubelet.service"
    ]
  },
  "prerequisitesSha256": {
    "calico_baseline_decision_json": "9f97d6eec50a46f7e04f71cc5258e28135ec764759996aac1ea0e0291021250a",
    "placement_policy_decision_json": "7c0153559afb74ecc93e11bd5c7919ec91dc03e29d76de08e99980c1bd09ea6c",
    "placement_decision_md": "fcc7ce27714ab6fc2126dc0c327416cafd54e739490f18a8312c43bcc7108adf",
    "stage_p1_kubelet_py": "e2da33cc889f4507c995081c015fa4d72f16ba078b9629fa5cd2ea56234ded83"
  },
  "authorizedMutation": {
    "kubeReservedUnchanged": {
      "cpu": "200m",
      "memory": "250Mi"
    },
    "systemReserved": {
      "cpu": "6700m",
      "memory": "26250Mi"
    },
    "evictionHard": {
      "memory.available": "5%",
      "pid.available": "10%",
      "nodefs.available": "15%",
      "nodefs.inodesFree": "5%",
      "imagefs.available": "15%",
      "imagefs.inodesFree": "5%"
    },
    "evictionSoft": {
      "memory.available": "10%",
      "nodefs.available": "20%"
    },
    "evictionSoftGracePeriod": {
      "memory.available": "2m0s",
      "nodefs.available": "5m0s"
    },
    "expectedAllocatableDelta": {
      "cpuMillicores": -6500,
      "memoryBytes": -27262976000
    },
    "minPreflightHeadroomPct": {
      "nodefsAvailable": 25.0,
      "nodefsInodesFree": 15.0
    },
    "expectedBoundPvcCount": 28
  },
  "liveOperationsAuthorized": true,
  "authorizedScope": "stage-p1-node1-kubelet-config-and-configmap-only",
  "holdsReleased": [
    "story-4.28-stage-p1-kubelet-reservation-execution"
  ],
  "holdsRetained": [
    "story-4.28-stage-p2-private-bindings-and-guest-allocation",
    "story-4.28-artifact-requalification-and-sbom-gate",
    "story-4.28-rancher-installation-and-import",
    "story-4.28-named-native-credential-and-legacy-cleanup",
    "story-4.28-isolated-management-restore",
    "story-4.28-completion",
    "story-4.14-staging-foundation",
    "g1"
  ]
}
```
