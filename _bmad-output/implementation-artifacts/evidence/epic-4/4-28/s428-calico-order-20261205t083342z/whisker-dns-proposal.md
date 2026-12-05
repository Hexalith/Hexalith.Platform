# Story 4.28 offline Whisker DNS policy proposal

**Offline design approved by the Administrator in conversation on 2026-12-05. Deployment is not approved.** Preserve Whisker's UDP DNS and TCP fallback to the node-local resolver without changing any operator-owned object.

## Evidence and decision

- **Captured configuration.** The 4.28 Pod receipt shows `calico-system/whisker` on `node1` with `ClusterFirst`, no DNS override, and workload label `k8s-app=whisker`. The kubelet configuration and ConfigMap from the signed Hop 2 recovery materials specify `169.254.25.10`. The 4.28 host-networked `kube-system/nodelocaldns` DaemonSet declares that local IP and both UDP and TCP 53. This is the configured first hop. Its upstream `force_tcp` is separate from Whisker's own fallback on a truncated DNS response. The CoreDNS Pod selector in Whisker's generated policy does not express this host-local destination. [Port and peer review](port-and-peer-review.md) · [Hop 2 evidence bindings](../../4-1/20261202t1310z-hop2/summary.md)
- **Pinned upstream behavior.** Tigera Operator v1.42.8 looks for the DaemonSet name `node-local-dns`, not the locally captured `nodelocaldns`. Its conditional NodeLocal DNS policy is not a Whisker-specific TCP fallback mechanism. Calico v3.32.4 supports a separate namespaced policy in a custom tier. The captured `calico-system` tier is order 100 and defaults to `Deny`. A separate tier at order 90 can allow the exact first-hop tuple before that deny, while passing all unmatched traffic onward. The operator reconciles its own named resources, not the two names below. [Five-GET capture and operator binding](summary.md)
- **Approval and enforcement.** The signed upgrade and five-GET scope did not approve this design or the widened local baseline. The subsequent conversational approval covers this offline design only. It is not a signed operational release or baseline acceptance. The offline evidence does not establish Whisker's live resolver contents, UDP delivery, TCP fallback, behavior on the workload-to-host path, or dataplane enforcement.

## Proposed objects

Review-only YAML. The names are Platform-owned and do not replace or label any Tigera-managed resource. The namespace, workload label, and service account match the captured Whisker cohort. The destination is an IP rather than a Pod or Service selector because the NodeLocal listener is host-networked. UDP is explicit because the captured CoreDNS-only UDP rule does not cover this address by design. Only the exact matches are allowed by the earlier tier. Ingress and all other egress, including Whisker to Goldmane TCP 7443, continue through existing policy.

```yaml
apiVersion: projectcalico.org/v3
kind: Tier
metadata:
  name: platform-whisker-dns
spec:
  order: 90
  defaultAction: Pass
---
apiVersion: projectcalico.org/v3
kind: NetworkPolicy
metadata:
  name: platform-whisker-dns.whisker-to-nodelocal
  namespace: calico-system
spec:
  tier: platform-whisker-dns
  order: 10
  selector: "k8s-app == 'whisker'"
  serviceAccountSelector: "projectcalico.org/name == 'whisker'"
  types:
    - Egress
  egress:
    - action: Allow
      protocol: UDP
      destination:
        nets:
          - 169.254.25.10/32
        ports:
          - 53
    - action: Allow
      protocol: TCP
      destination:
        nets:
          - 169.254.25.10/32
        ports:
          - 53
```

## Conditions for any later rollout decision

- Separately confirm that the Whisker cohort's resolver still matches the proposed address, the tier and policy names are unused, and the proposed order precedes the applicable Deny. If the resolver or relevant policy order differs, return to design review.
- Require separately authorized evidence that Whisker can use both UDP and TCP 53 to this node-local listener, including TCP fallback after truncation. Verify that Whisker to Goldmane TCP 7443 remains available and that the new rule does not grant another workload, address, or port access. An API admission response alone does not establish enforcement on this host-networked path.
- If an approved rollout later has to be reversed, remove only the owner-managed policy and then its tier once it has no other references. Leave the operator's objects untouched.

**Unchanged boundaries.** The retained Goldmane mount points to a ConfigMap captured with `emitFlows: false` after the Calico upgrade. This proposal adds no Guardian egress. Preserve the Calico aggregation path through Service TCP 443 to backend TCP 5443, and leave all-source Pod ingress on TCP 443, 8080, and 10443 unaccepted. Do not change Dapr mTLS, invocation ACLs, or network policy. No cluster query, probe, edit, or rollout is authorized. Equivalence, remediation, placement, VM allocation, Rancher installation and registration, staging, and G1 remain on hold.
