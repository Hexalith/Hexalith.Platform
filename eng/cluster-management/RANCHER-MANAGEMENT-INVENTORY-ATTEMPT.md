# Story 4.28 management K3s inventory review packet

**Procedure, not approval.** The [signed identity-only capture](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-management-identity-20261206t230524z/result.json) recorded one successful CA-verified direct K3s GET and observed a management `kube-system` UID distinct from the workload cluster. Its scope is spent. The private UID remains in the independently read-back encrypted receipt. This packet defines the next separate management inventory attempt. It grants no access and does not approve any image, controller or prior execution.

## Proposed decision

> I approve one attempt of only the management K3s GETs, conditional CRD-gated reads and continuation pages in the attached exact scope. Use the named operator, direct management API origin, workstation, reviewed management UID and UTC window. Stop on identity, version, scope, status, budget or custody failure. No mutation, other vantage, Rancher proxy, credential issuance, restore or follow-on attempt is authorized.

The ordered machine-readable scope is produced by [the offline inventory protocol](rancher_management_inventory.py). It does not read credentials or make requests.

```bash
python3 -B eng/cluster-management/rancher_management_inventory.py --scope
```

| Sequence | Proposed reads and release checks |
| --- | --- |
| Identity and version | After private CA and direct origin validation, `GET /api/v1/namespaces/kube-system` must return the Administrator-reviewed private management UID and never the downstream UID. Verify encrypted readback before anything else. `GET /version` must then return `v1.36.7+k3s1`. A different source requires a reviewed scope, not a discovery fallback. |
| Image inventory | List namespaces, nodes and Pods, then ReplicationControllers, Deployments, ReplicaSets, StatefulSets, DaemonSets, CronJobs and Jobs. Include all namespaces and completed Pods still in the API. Read the exact `continuous-delivery` Feature to separate the recorded setting from the existence of reconcilers. |
| Reconciler inventory | In order, read the exact CRD for Plans, GitRepos, HelmOps, Bundles and BundleDeployments. Issue each corresponding fixed list only if the CRD reports the expected namespaced kind/list kind and served version and is Established. A `404` counts only when the Kubernetes Status identifies the exact missing CRD. It skips just its paired list. A route-level `404`, different served version, failed list or incomplete pagination is held, not a zero count. |

Allow **68 GETs** at most, with **12 seconds** per request, **360 seconds** maximum cumulative time on the wire, **8 MiB** per response and **96 MiB** aggregate response bytes. Allow at most four pages per list, with `limit=100` and only the percent-encoded opaque continuation returned by that list. Check the same list `resourceVersion` on every page and stop on duplicate identity, duplicate token, an expired continuation, or an unfinished list. No redirects, retries, watches, new endpoints or unbounded fallback. Record collection times and treat separate lists as distinct snapshots. No SSH, runtime cache inspection, public/unauthorized access probes, workload API, Secret or Token reads, Helm release storage reads, access-review POSTs, login or proxy calls.

## Bind privately before signing

1. Verify the pinned Administrator signature on the earlier identity-only decision and match the decision, procedure and ciphertext hashes from its sanitized result. Independently decrypt the retained receipt and verify the direct identity response and its body digest. Bind its reviewed UID and receipt digest, the existing independent management client certificate reference and fingerprint, K3s direct TLS origin/server name, independently retained CA digest and named operator/workstation. Do not select the UID from an unverified response or put the UID, kubeconfig or private key in Git.
2. Use the [capture entrypoint](rancher_management_capture.py) to prepare a new attempt. It binds the UTC window, exact scope output, tool and comparison input digests, and one fresh owner-only evidence destination outside Git. It verifies the pinned Administrator signature under `hexalith-rancher-management-inventory` and the encrypted input before any connection. The transport is direct, CA-verified, and does not follow redirects or use a proxy or credential plugin.
3. Encrypt raw responses before writing them and independently verify each receipt before releasing the next request. Retain the request ordinal, method, exact reconstructed route, timing, status, response hash and ciphertext digest under the same attempt. Do not put raw Kubernetes specs, identities, or credential-bearing fields in logs or Git. At a stop, retain the receipt and reason and require another decision for any retry. Verify the complete approved capture against the offline protocol before crediting its scope.

## Prepare, review and execute

Use the owner-held prior request directory, custody configuration, explicit management kubeconfig and retained `age` binary. The request directory must be new, absolute and outside the checkout, under an owner-only directory. `prepare` and `check` make no live requests. `prepare` writes encrypted inputs, `scope.json` and unsigned `approval.json`. Use `--begin-utc` and `--end-utc` with `prepare` if a planned window is needed. The default opens at preparation and expires after two hours.

```bash
python3 -B eng/cluster-management/rancher_management_capture.py prepare \
  --request-dir "$inventory_request_dir" --prior "$inventory_identity_request_dir" \
  --custody "$inventory_custody_json" --kubeconfig "$inventory_management_kubeconfig" \
  --age "$inventory_age_binary"
```

Run the same command with `check` in place of `prepare` and without window flags to verify the retained packet offline. Review `scope.json` and `approval.json` together. The Administrator signs the exact `approval.json` with the pinned key, producing `approval.json.sig` in the same directory.

```bash
ssh-keygen -Y sign -f "$inventory_administrator_signing_key" \
  -n hexalith-rancher-management-inventory "$inventory_request_dir/approval.json"
chmod 600 "$inventory_request_dir/approval.json.sig"
```

After the signature is present and the window is open, run the same entrypoint with `execute` in place of `prepare` and without window flags. It atomically claims the `evidence` directory before its first request, writes only encrypted receipts and produces an encrypted result on success. A claimed attempt is spent even if it stops before a response. An expired or stopped attempt needs new inputs and a new signature. Do not remove the claim directory to replay a decision.

## Review the encrypted readback

Use the replay helper after independently checking approval, custody, direct TLS and elapsed budgets. Its input is the ordered in-memory response sequence. It checks paths, statuses, response types, list snapshots and contents, and permitted CRD branches. Its projection keeps each regular, init and ephemeral slot by name, ties Pod status to its declared slot and node OS/architecture, and reports controller templates separately. `reported-digest` is a qualified image ID string from the API, not proof it is a registry manifest or has a matching SBOM. Bare, unqualified and missing IDs require further evidence. Keep the replayed inventory private and publish only reviewed digests and outcomes.

Compare observed slots and rendered declarations in both directions against signed P3 tuple and P4 bundle inputs, P4 receipt-only extra scans and the [offline artifact replay](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/closeout-readiness.md#artifact-and-runtime-image-evidence). Resolve `cluster-api-controller` presence from controller/Pod evidence, not the retained archive. An absent Pod image does not establish historical non-use or runtime cache absence. Explicitly leave removed workloads, runtime-managed images not represented in Pod status, publisher authenticity, exact index bytes, pre-use dispositions and missing renders unresolved until independently evidenced. AC10 does not pass on this capture alone.

For Plans and Fleet, compare exact controller and Plan selectors, target clusters, Bundle and BundleDeployment ownership, and the continuous-delivery setting. Distinguish an installed controller without an active plan from an applied or unattributed plan. Zero GitRepo and HelmOp does not prove that internal Fleet cannot write to applications. Effective RBAC, staging/workload/executor denials, direct native maintenance, private browser access and public denial remain independently scoped. Do not resolve an inventory difference by deleting or modifying a resource.
