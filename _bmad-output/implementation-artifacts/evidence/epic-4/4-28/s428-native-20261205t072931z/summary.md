# Story 4.28 signed native discovery result

**Disposition — native capture completed. Network-policy equivalence and placement remain unqualified.** The Administrator's detached signature for `s428-native-20261205t072931z` verified against the pinned key. From 07:32:39 to 07:32:40 UTC on 2026-12-05, the attempt made **33 HTTPS GETs** against the direct native Kubernetes API, including one continuation page. Every native receipt was encrypted and independently read back. There were **zero mutation requests and zero SSH connections** in this attempt. Earlier host observations were used offline.

| Area | Observed result |
| --- | --- |
| Direct access | The expected cluster identity and Kubernetes v1.36.7 verified. The node was Ready and schedulable, with neither disk nor memory pressure. The credential-free request received HTTP 403. This was not a public access test. |
| Workload and namespace preservation | All 23 remaining namespace identities and Pod Security labels matched. After accounting for the separately signed runner removal, the 37 Deployments, 9 StatefulSets, 5 DaemonSets and 3 CronJobs matched their protected cohorts and reported readiness or expected inactivity. All 68 running Pods were Ready. Two failed Jobs were historical objects created on 2026-08-25. |
| Storage | All 28 remaining PVCs were Bound. Claim, volume and host-path identities reproduced the signed Hop 2 digest after the two signed runner removals were added to the offline comparison only. Both removed volumes remained absent. |
| Admission, health and authority | The 139 CRDs, five admission configurations and two available aggregated APIs matched the Hop 2 observations. The named Calico, Velero and Keycloak/CNPG checks passed. The retained authority objects and independent native binding matched the signed baseline. The LoginRecord and dangling ServiceAccount remained absent. The Secret was captured as metadata only. |
| Kubernetes NetworkPolicies | All 18 observed policies retained their UIDs and specs. One historical policy belonged to the removed runner namespace. Three other historical policies in `calico-system` were absent. They were operator-owned. The signed 4.1 Calico postflight records corresponding policies in the Calico system tier, but the current replacement objects were outside this attempt's scope. Their equivalence and current enforcement are unverified. No policy was changed. |

The approved scope did not exercise application behavior, SSO/MFA, data consistency, admission writes, or isolated management recovery. The guest address, CA issuance and trust distribution, operating costs and a safe shared-root reservation remain open. No Rancher installation, import, native authority cleanup, recovery qualification, staging release or G1 advancement followed.

## Evidence bindings

- Approval input SHA-256 `0d5f4b2d79bd8512b5423debdaf0219d4a395e627c7ca47140263908b53d9749`
- Administrator detached signature SHA-256 `515bb91f2289b096f28d2a75566c3cefa84ec651f7ca994f12e00da6e49b6896`
- Encrypted comparison SHA-256 `0a27218c5a1522d965679e4aa9d285fb2b901215f691ad3c93da5f27258e8655`
- Encrypted network-policy reconciliation SHA-256 `915ae320e63f54ce9ed708e340199eb240a6d240498b547cb75ce60b34730b2c`
- Signed 4.1 Calico postflight evidence SHA-256 `8887df9eb1f9784bbb84b9526af0f35412f0498b438b351887c86ac626799a15`

The encrypted attempt and exact inventories remain in owner-only custody. This sanitized summary and the successful native capture do not accept Story 4.28.
