# First foundation stage scope approval

On 2026-12-01, the user replied “approve” to the reconciliation that proposed the four-object `access-bootstrap` stage on `jpiquot@local`. This records approval of the proposed scope for preparation. The future execution packet still needs exact manifest bytes, a qualified Administrator credential and a target-bound operational approval window. [Reconciliation](RECONCILIATION.md#smallest-first-stage-proposal)

The scope is `00-access-cluster.yaml` for context `jpiquot@local`, API `https://192.168.1.30:6443`, and `kube-system` UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557`. It covers a ClusterRole and ClusterRoleBinding named `staging-shared-deploy` and a ClusterRole and ClusterRoleBinding named `staging-verification-observer`. The two bindings require distinct named shared and observer Users. The separate Gateway API operation and its ordering still need an Administrator decision. [Target receipt](target-observation.json)

The offline recheck at Platform `0620502c6d1681f7d1c7a2468b086f5b6556a23b` matched all five dependency source hashes. Assessment exited 2 with the same 39 missing inputs plus the expired target observation. The accepted 4.1, 4.3 and 4.28 closeouts, the exact grant bytes and plan digest, and the fresh target and recovery binding remain outstanding. The recorded owner requests still apply. [Input and owner table](RECONCILIATION.md#reconciliation-of-the-original-42-checks) · [Operational gates](RECONCILIATION.md#operational-gates-for-the-foundation-sequence)

No cluster request was made for this approval acknowledgment. Timesheets Story 6.8 stays open pending deployed qualification and passing EventStore evidence.

## Sole operator

The user confirmed they are the sole contributor and operator. Address project decisions and evidence requests to them. Role names in this packet express responsibilities and Kubernetes access boundaries. The first grant stage still needs the actual Administrator username and credential evidence, plus the two exact usernames for the shared and observer bindings. The full candidate also needs the environment and future application principals. A single operator can prepare the evidence for these roles, and each role's access must be verified with its own principal and effective grants.

Story 4.14 now supports sole-operator custody. The active candidate replaces the deputy field with a distinct off-host recovery authority. The same Administrator records acceptance from authenticated read-only verification and fenced restore evidence. A successor package needs the exact recovery authority, custody receipt and observer evidence, and a fresh target and approval window. The retained assessment records the earlier design. [Sole-operator foundation design](../../../../../eng/staging-foundation/CONTINUATION-PACKAGE.md#sole-operator-custody-and-acceptance) · [Design change](../../../spec-staging-foundation-sole-operator.md)

## Sole-operator authorization

On 2026-12-01, the user replied “I authorize” after delivery of the sole-operator design in Platform commit `bf71a5b00e5559693f5992b7ebda785f59adb85b`. This authorizes using that design for the first-stage packet and carries forward the approved four-object RBAC scope.

The migrated real inputs select `sole-operator-off-host` and preserve the observed controller and resolver values. The previous missing deputy field is now the missing off-host recovery authority. Assessment, render and plan each returned 2 with 39 missing substantive inputs and the expired target observation. All five dependency source hashes matched. Stories 4.1, 4.3 and 4.28 still lack accepted closeouts, and the renderer produced no manifest or plan. The exact principals, recovery authority and qualified rehearsal evidence are still required. [Migrated inputs](candidate.sole-operator.inputs.json) · [Actual assessment](candidate.sole-operator.assessment.json)

No cluster request was made. Timesheets Story 6.8 remains open pending deployed qualification and passing EventStore evidence.
