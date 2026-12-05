# Story 4.28 Calico five-GET investigation and offline decision brief

**Disposition — the DNS owner-reference check was incorrect. The three policy changes are expected operator output, but local baseline acceptance is pending.** No new live read or change is requested.

The Administrator signed the exact five-GET scope. The historical investigation made five authenticated GETs at 08:38:53 UTC on 2026-12-05, with five HTTP 200 responses, five encrypted receipt readbacks and zero writes. It stopped at the DNS provenance check. The offline review preserved that stop result, checked the scope signature and receipt bindings, and compared the retained responses against the [signed retirement result](../../4-27/s427-accept-20261130t1623z/result.json) and the [signed Calico postflight binding](../../4-1/20261202t1310z-hop2/summary.md). The offline review made no live requests.

## What the evidence establishes

The cached Tigera Operator v1.42.8 image for Calico v3.32.4 matched the signed postflight digest `sha256:db77b1299670e4978451c175fdcfb8f1aa3059a6ec1d2f3e139f463bc0de0474`. Static inspection of its compiled renderer covered `calicoSystemAPIServerPolicy`, the Goldmane and Whisker policy routines and shared DNS egress helper, and `calicoSystemClusterDNSPolicy` with the tiers reconciliation path. The Helm chart alone does not render these reconciled policies.

| Item | Captured configuration and pinned operator behavior |
| --- | --- |
| `kube-system/calico-system.cluster-dns` | The tiers controller reconciles this shared policy without assigning a controller owner reference. It allows ingress from `calico-system`, passes other ingress to later policy evaluation, and allows egress from the selected DNS Pods. Its matching shape, `operator` managed fields on the spec, rollout-time creation and signed postflight listing corroborate provenance. None authenticates the writer. If formal attribution is required, use a retained API audit event linking the object UID and write to the authenticated operator service account. Do not add an owner reference or replay the read to satisfy the old check. |
| API-server ingress | The old policy allowed TCP 5443 only and did not govern egress. The operator replacement allows TCP 443, 5443, 8080 and 10443 from all IPv4 and IPv6 sources and adds explicit egress with a final Pass. The retained Pod inventory matched the same API-server cohort. The captured tier was first, at order 100 with default Deny, the observed global collection was empty, and none of the captured companion policies shadowed the wider ingress for that cohort. This is not a reachability finding. |
| Goldmane egress | The replacement retains ingress TCP 7443. Unlike the ingress-only baseline, it also governs egress, allowing UDP 53 to selected DNS Pods and TCP to the Kubernetes API Service. |
| Whisker DNS | The replacement still has no ingress Allow and retains TCP 7443 to Goldmane in the same namespace. The DNS egress rule recognizes both kube-dns and coredns labels but allows UDP 53 only. Legacy TCP 53 is absent. The DNS companion's ingress Allow does not restore Whisker's source-side egress allowance. TCP fallback and live packet enforcement were not tested. |

## Administrator decision pending

Decide whether to adopt the exact policy changes as a new local baseline or request a remediation proposal. The wider API-server ingress, newly governed Goldmane egress, and loss of Whisker TCP DNS fallback can be assessed separately. The signed upgrade authorized the rollout and recorded policy names and health checks. It did not separately accept these rule bodies or establish live enforcement. Adopting a new baseline would not establish equivalence to the retirement baseline.

The Administrator directed the recommended offline follow-up. The [port and peer review](port-and-peer-review.md) identifies the Kubernetes aggregation path, the unresolved Goldmane Guardian push configuration, and the Whisker resolver evidence needed before choosing an exact fallback rule. The local baseline decision remains pending. The expected DNS owner-reference behavior needs no remediation.

No new live evidence is indispensable to choose a direction. The historical approvals do not authorize any further query, probe, or change. Equivalence, remediation, placement, VM allocation, Rancher installation and registration, staging, and G1 all remain on hold.

## Evidence bindings

- Encrypted five-GET scope SHA-256 `2bd4504cb3475d5287887741bccf904d6eacd75d2c2c77115f10d71b31e898b5`
- Administrator detached scope signature SHA-256 `a8d0f9e37b55939481c4299e1b32b864aeb8a09930bc564e413c77fdfbb25629`
- Encrypted capture outcome SHA-256 `11b58bd559b73542828d8bff566359d6698a42edf906299d8f172b08ec1f8946`
- Encrypted comparison SHA-256 `6a7e82aaf8e7b59759acf5de96b6f695e7c84d13b883e77e45182606fa24a962`
- Signed Calico postflight SHA-256 `8887df9eb1f9784bbb84b9526af0f35412f0498b438b351887c86ac626799a15`

The exact signed scope, raw receipts and comparison remain in owner-only custody. This summary records an offline assessment, not an Administrator decision or a new approval.
