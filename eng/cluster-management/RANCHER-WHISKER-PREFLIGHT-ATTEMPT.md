# Story 4.28 Whisker DNS pre-rollout review worksheet

**Unsigned, unbound and unexecuted.** This is an offline preparation aid for the [current Administrator review request](../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-deploy-rancher-and-register-the-existing-cluster-plan.md#unsigned-administrator-review-request--whisker-dns-pre-rollout-resolver-and-transport-validation-only), not an executable input or a request to replay discovery. The Administrator approved the [DNS policy design](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-calico-order-20261205t083342z/whisker-dns-proposal.md) for offline planning only. The [isolated lab](../../_bmad-output/lab-evidence/whisker-dns-fallback/summary.json) observed fallback with synthetic DNS. The proposed live scope observes resolver configuration and standalone UDP and TCP transport only. **Live `TC=1` fallback remains intentionally unproven.**

## Bind from retained evidence before requesting approval

Complete the exact input in encrypted owner-only custody outside Git. Resolve gaps from retained authorized evidence, not by reading the cluster or host under this worksheet. If a binding cannot be supplied offline, leave the input unsigned and return the gap to the Administrator. Keep the detached decision separate from the input it signs or hashes.

The [offline binding preparation recorded in the packet](../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-deploy-rancher-and-register-the-existing-cluster-plan.md#plan-change-log) supplies historical Pod, image and Goldmane Service comparison inputs and a verified host tool fingerprint receipt. It does not supply an exact attempt or establish current identity. Select and bind the actual tool set and ordered command bytes from those inputs. The operator, UTC window and new receipt destination are still open. Do not copy the historical discovery input or infer a new window, command allowance or custody destination from its signature.

| Binding | Enter in the private copy |
| --- | --- |
| Attempt and authorization | Fresh attempt ID, operator and approved vantage, Administrator approver, UTC start/end, procedure and exact input SHA-256, independent Administrator trust identity and signature namespace. Bind the five literal API paths, one fixed SSH procedure and all comparison inputs by digest. |
| Native API | Direct HTTPS origin, bound TLS name, independently retained CA digest and existing private native credential reference and principal. No proxy, redirects, discovery or fallback trust. |
| Workload and expected answer | Exact Whisker Pod name and UID, `node1`, `whisker-backend` container name and `containerID`, pinned image manifest and index digests, exact retained Whisker rules and tier order, and retained `calico-system/goldmane` ClusterIP. Use the retained native Pod list and historical Goldmane Service export as comparison inputs, not evidence that these values are current. No extra reads to fill in or refresh the bindings. |
| Host and tools | Exact `node1` SSH endpoint and retained pinned host key, exact ordered commands, fixed binaries and arguments, and SHA-256 of every host binary used. Bind process/container correlation, read-only resolver inspection, and a DNS tool with separately bounded UDP-only and direct TCP modes, no retries or automatic TCP fallback. Bind the procedure and tool evidence before seeking a signature. |
| Custody | New encrypted owner-only receipt destination, encryption and independent readback identities and method, and the sanitized outcome to retain. No full response, process or credential inventory goes in Git. |

For review, group the private digest bindings by API scope, comparison inputs, host commands and receipts. The API scope records the five literal GET rows in order with expected status and validation checks. The comparison inputs bind the expected Pod and container identities, the retained tier and Whisker rule projections, and the Goldmane answer. The host record binds the SSH identity, absolute executable paths and digests, and exact arguments or procedure bytes. The receipt plan binds the new destination and independent readback. A live GET can verify the pre-bound container ID, but cannot select a different container ID or Pod for the SSH phase.

## Scope for the exact approval input

At most five sequential authenticated HTTPS GETs on the bound direct API, in this order. Allow 10 seconds and 256 KiB per response, no request body, query strings, retries, redirects, pagination or additional inventory. Verify the first result and its encrypted receipt readback before fetching the remaining scoped paths. Record and independently read back the encrypted receipts before any host-side read. Stop on mismatch, incomplete output, changed applicable order or rules, or an occupied proposed name.

| Order | Literal path after binding | Required result |
| --- | --- | --- |
| 1 | `/api/v1/namespaces/kube-system` | `200`, `v1` Namespace `kube-system`, UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557`. |
| 2 | `/api/v1/namespaces/calico-system/pods/<bound-whisker-pod>` | `200`, exact bound Pod name and UID on `node1`, `k8s-app=whisker`, service account `whisker`, `ClusterFirst` with no DNS override, matching `whisker-backend` container and `containerID`. Match the pinned `linux/amd64` image `sha256:d634dbcf4e8e00de92fea436a9becacd173359f449fe7d57f593918a495cfbe2` with index `sha256:785ad4b727954d4fa6ec2129f3a7097c864a109717f027d6098ab0dad149c9a9`. |
| 3 | `/apis/projectcalico.org/v3/tiers` | `200`, complete matching applicable tier order, `platform-whisker-dns` absent, proposed order 90 ahead of `calico-system` at 100 with default `Deny`. |
| 4 | `/apis/projectcalico.org/v3/namespaces/calico-system/networkpolicies/calico-system.whisker` | `200`, exact policy identity and current rules match the retained rules. |
| 5 | `/apis/projectcalico.org/v3/namespaces/calico-system/networkpolicies/platform-whisker-dns.whisker-to-nodelocal` | `404 NotFound` for precisely the proposed object, not a missing route or a proxy response. |

Only after all five checks pass, the proposed host scope permits one pinned-host SSH session, with at most 30 seconds total and 16 KiB of output. Resolve the running `whisker-backend` PID through containerd using the verified Pod UID and `containerID`. Reject mismatch or ambiguity and do not probe a different Pod or container. Read `/proc/<pid>/root/etc/resolv.conf` and retain its `nameserver`, `search` and `options` lines privately. Stop before any lookup if the configured resolver does not match `169.254.25.10`.

Use only the bound existing DNS tool in the verified Pod network namespace. The proposed scope permits one UDP-only and one direct TCP query to `169.254.25.10:53` for `goldmane.calico-system.svc.cluster.local.` (`IN A`), each bounded to five seconds, with the private bound Goldmane ClusterIP as the expected answer. Bind commands that ignore user DNS-tool configuration and search/default targets, send at most one lookup per transport, and suppress TCP fallback on a truncated UDP reply. The namespace entry is network-only, with no files written and no mount, UTS, IPC or PID namespace changes. Do not retry, follow up with a different name or type, install tools, exec into a container, inject an ephemeral container, restart a workload, capture or mangle packets, or change DNS or policy. Missing tool evidence, deadline breach or unreadable receipts stop the attempt.

Review the UDP and TCP commands separately. The direct TCP query is a separately bound step, not a retry or a continuation of UDP. A truncated UDP reply does not prove a matching answer, and a DNS error reply is a response without a matching answer. Keep those distinct from a timeout, an inconclusive tool result or a step not run because an earlier gate stopped the attempt.

## Review and disposition

Present the exact private input and procedure digests for a fresh detached Administrator signature. A future decision would authorize only the bounded ordered read-only scope for the named operator, targets and UTC window. Verify it and its bindings before any connection. The worksheet, a missing or expired signature, and every prior approval grant no permission to run it.

### Proposed decision text for the private review

Use only after the bindings are complete.

> I approve only the read-only Whisker resolver and standalone UDP and TCP transport checks defined by the attached exact attempt input and procedure digests, for the named operator, targets and UTC window. Stop on any failed gate. This decision leaves live truncation fallback unproven and does not approve any policy rollout, baseline acceptance, placement decision or other live work.

Retain an independently read-back encrypted record of the API and host observations. In the sanitized result, record identity and tier/rule/name checks, whether the effective resolver matched, and separate UDP and TCP outcomes (response, answer match, timeout, inconclusive or not run). Label them **transport reachability only. Live `TC=1` fallback remains unproven.** A timeout does not identify a blocking rule. Neither a successful nor a stopped attempt accepts the local baseline, demonstrates enforcement of the unapplied proposal, or releases remediation, placement, VM allocation, Rancher installation or registration, staging, or G1.
