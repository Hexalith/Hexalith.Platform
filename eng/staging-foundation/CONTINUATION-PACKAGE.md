# Staging foundation continuation

## Current checkpoint — 2026-12-13

All five prerequisites (4.1, 4.2, 4.3, 4.27 and 4.28) are accepted.
The verified `s428-closeout-20261208` decision releases Story 4.28 only.
Story 4.14 stays **in-progress** and **BLOCKED_NOT_FOR_EXECUTION**.
Authenticated identity qualification for the four replacement staging
principals completed on 2026-12-12 under signed Administrator decisions
`s414-qualification-20261212` and `s414-qualification-readback-20261212`, and
`identities.qualificationEvidence` is bound in
[successor inputs](inputs.post-428.candidate.json). A subsequent zero-mutation
read-only cluster inventory (`s414-read-only-inventory-20261212t163825z`)
confirmed `kubelet` `clusterDNS: ["169.254.25.10"]` backed by `hostNetwork`
`nodelocaldns` (`1.26.4`) on Calico `Iptables` + `kube-proxy` `ipvs` (binding
`network.dns.peers` to `169.254.25.10/32`), confirmed the OpenEBS LocalPV
`4.6.0` (helper `4.6.0`) and binder ServiceAccount principals, confirmed only
system PriorityClasses exist (`hexalith-production` absent) alongside
`rancher.cattle.io` `Fail`-policy validating webhooks on `namespaces`,
`resourcequotas`, and `limitranges`, and measured `11.810` CPU / `39` pods
remaining on `node1`. Administrator then right-sized staging budgets to **`8`
CPU limits** (`2`/`4` app + `2`/`4` data) and **`25` pods** (`15` app + `10`
data) — leaving `+3.810` CPU and `+14` pod headroom and binding
`capacity.compositionEvidence` — and formally reserved `hexalith-production`
(`1000`). Four zero-`node1`-contact disposable local Kubernetes `v1.36.7` lab
qualifications (`s414-disposable-lab-qualification-20261212`) subsequently
qualified and bound `storage.compatibilityEvidence`,
`priority.productionEvidence`, `network.dns.qualificationEvidence`, and
`network.qualificationEvidence` as pre-apply receipts (catching and fixing the
`staging-owned-objects` `globalDefault` `omitempty` CEL bug in `candidate.py`
and omitted `apiVersion` on Kubernetes `Endpoints`/`EndpointSlice` Pod
`targetRef` in `candidate_probe.py`).

On 2026-12-13, both remaining evidence tracks were prepared, locally qualified,
and then live-qualified under signed Administrator OpenSSH decisions
`s414-node1-mount-guard-20261213` and `s414-scaleway-custody-rehearsal-20261213`
(both bound in [successor inputs](inputs.post-428.candidate.json); Stage 1
remains **HELD** and Story 4.14 stays **`in-progress`**):
- **`storage.encryptionEvidence` (bound):**
  Added [staging_mount_guard.sh](staging_mount_guard.sh),
  [hexalith-staging-mount-fence.service](hexalith-staging-mount-fence.service),
  and [test_staging_mount_guard.py](test_staging_mount_guard.py); qualified in a
  private `unshare -m` sandbox
  ([mount-guard-lab-qualification.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-storage-guard-and-custody-prep-20261213/mount-guard-lab-qualification.json));
  then under signed `s414-node1-mount-guard-20261213` installed
  `/usr/local/sbin/hexalith-staging-mount-guard` and enabled staging-only
  `hexalith-staging-mount-fence.service` (`Before=kubelet.service`) on `node1`
  with zero downtime, and completed live `verify-fence-reopen` (`boot-fence`
  empty + `chattr +i`, `EPERM` write denial, interactive UUID-pinned LUKS2 + XFS
  `prjquota` reopen with `Accounting/Enforcement ON`, `/var/openebs/local`
  unchanged, zero edits to `fstab`/`crypttab`/`kubelet.service`,
  [storage-encryption-qualification.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-node1-mount-guard-20261213/storage-encryption-qualification.json)).
- **`storage.custodyEvidence` (bound):**
  Added [staging_custody_rehearsal.py](staging_custody_rehearsal.py) and
  [test_staging_custody_rehearsal.py](test_staging_custody_rehearsal.py);
  captured read-only Scaleway preflight
  ([preflight-scaleway.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-scaleway-custody-rehearsal-20261213/preflight-scaleway.json))
  and offline loopback rehearsal
  ([custody-local-rehearsal.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-storage-guard-and-custody-prep-20261213/custody-local-rehearsal.json));
  then under signed `s414-scaleway-custody-rehearsal-20261213` provisioned
  `scaleway:iam:app/hexalith-staging-recovery`, least-privilege IAM policy,
  protected KMS key (`protected=true`), additive `hexalith-recovery-points`
  bucket policy preserving Story 4.0 verbatim while denying all 7 non-recovery
  apps + `user_id:97a06b64-82d5-47bc-8642-06f84b86db99` on `staging-storage/*`,
  restricted external custody (`~/.config/hexalith-staging-recovery/`,
  `0700`/`0600`), 30-day `COMPLIANCE` Object Lock + exact `VersionId` readback +
  fenced local restore (`188.09 ms`, `integrityBaselineMatched=true`), `24/24`
  live HTTP `403` denials, `7/7` non-recovery IAM rule audits, and `7` live
  Scaleway Audit Trail events
  ([storage-custody-qualification.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-scaleway-custody-rehearsal-20261213/storage-custody-qualification.json)).

The [Stage 1 preparation tool](staging_stage1_prep.py) collects a fresh native
target and collision observation before offline assessment, render and plan. It
replaces only the `target` block in a separate input file, with a 15-minute
expiry. The preserved [successor inputs](inputs.post-428.candidate.json) still
refuse assessment on the expired attempt. See the [post-4.28 Administrator
handoff](POST-428-ADMINISTRATOR-HANDOFF.md) for the preparation artifacts and
exact pre-signing requirements.

Stage 1 remains **HELD**. Its unsigned decision is limited to the four cluster
RBAC objects in `00-access-cluster.yaml`. It requires a current scoped recovery
point, a fresh target and collision receipt, and an independently custodied
operational observer credential before signing or any server operation. The
separate operational-certificate draft covers the shared, environment, and
observer principals only. Application authority remains withheld. The five
foundation manifest files and their plan represent an offline assessment with
`approvalGranted=false`, `liveAcceptance=false`, and `executable=false`.

## Approved offline design baseline — 2026-11-02

`BLOCKED_NOT_FOR_EXECUTION`. `approvalGranted=false`, `liveAcceptance=false`.
Story 4.14 stays **in-progress**. The instruction “apply recommended” approved
this additive offline implementation, including the four previously pending
decision groups. It supplied no operational facts, accepted dependency evidence,
credentials or authority to contact or mutate a cluster. No generated operation
has been executed.

The entry point is [candidate.py](candidate.py). The original design input
[inputs.candidate.json](inputs.candidate.json) retains its selected values and
explicit nulls. The historical
renderer, six Story 4.15 source pins, assessments and receipts retain their bytes.
The prior reports describe their original evidence cut; their unanswered design
choices are superseded only to the extent recorded by this approved candidate.

## Selected definitions and required facts

| Area | Selected candidate definition | Required operational facts and evidence |
| --- | --- | --- |
| Storage | `openebs.io/local`; new `hexalith-staging` class, empty `parameters`, annotation-configured `StorageType=hostpath` and BasePath; `WaitForFirstConsumer`, `Retain`, no expansion or default-class selection | Actual production class, separate staging/production mounts and devices, encryption and qualified recovery custody, actual provisioner/binder usernames, compatible provider/admission versions and supported local-PV binding behavior |
| Filesystem quota | Proposed XFS with `prjquota`; OpenEBS `XFSQuota` enabled, zero soft/hard grace | Actual OpenEBS support for the exact annotation and filesystem project-quota behavior, backing mount/device identity, capacity/reserve and encryption/custody proof. These are candidate defaults, not an observation of a filesystem |
| Priority | Staging `-1000`, `preemptionPolicy=Never`; planned production `1000` | Actual distinct production class and value qualification; fresh admission/defaulting and controller-created Pod proof |
| Identities | Separate Administrator, shared deploy, environment deploy, application deploy and observer principals; distinct provisioner/binder principals; reject anonymous authority and privileged ServiceAccounts in either workload namespace or the observer's own probe namespace | Exact principals, public credential/identity qualification, group and inherited-grant audit; no credential or binding to application deploy is issued |
| Network | Calico; default deny both directions, actual DNS peers on TCP/UDP 53; one source/destination selector and native TLS port per service | Actual resolver addresses/NodeLocal or host-network behavior, complete data-service inventory, provider TLS contracts, explicit replication/HA/monitoring/backup/custody flow review and narrowly selected additional staging flows |
| RBAC inventory | Environment owns Dapr Components, HTTPEndpoints and MCPServers; application package owns its approved Configurations, WorkflowAccessPolicies, Subscriptions and Resiliencies alongside workload/Service/HTTPRoute kinds | Explicit complete namespaced provider-CRD and application-package resource inventories, source evidence and actual effective permissions; provider CRD scope is independently qualified, never inferred from a kind name |
| Target | No observed server, identity, CA, UID, tool, image or service is adopted | Exact context/API HTTPS origin with a valid DNS host or IP, kube-system UID, CA digest, public credential identity digest, absolute kubectl path/digest/version, attempt ID and fresh observation/expiry; digest-pinned image qualified for non-root `sh`, UTC `date +%s`, `timeout -s KILL`, `httpd -f` and `nc -z -w` |

Application quota requests are **2 CPU / 8Gi**, limits **4 CPU / 16Gi**,
**15 Pods**, **0 PVCs / 0 storage** (right-sized on 2026-12-12 from the
historical Nov 2 `4/8` CPU and `30`-pod proposal to fit post-Rancher `node1`
headroom). Data has the same CPU/memory budgets (**2 CPU / 8Gi** requests,
**4 CPU / 16Gi** limits), **10 Pods**, **12 PVCs / 100Gi**. Container defaults
are requests **100m / 128Mi**, limits **500m / 512Mi**. PVC bounds are
**1Gi–50Gi**.
Additional proposed temporary-storage defaults are **64Mi request / 256Mi
limit per container**, **2Gi request / 8Gi limit per namespace**, and a
**strictly positive disk emptyDir size up to 256Mi**, with zero/unbounded and
memory emptyDir refused. Quantity
validation reuses `preflight.quantity`, checks ordering and requires declared
staging capacity for the sum of namespace limits and data storage. Capacity
means staging capacity after production/system reservations. Composition,
headroom, actual filesystem enforcement, kubelet accounting and eviction
behavior still require qualification; offline arithmetic proves none of them.

`network.additionalFlows=[]` is permitted only with all five explicit flow-review
statements and source evidence. Additional flows are confined to exact staging
namespace/pod peers. Every APP-to-DATA allowance must appear in the authoritative
native-TLS service inventory; additional flows cannot add another APP-to-DATA
port or selector. Service input fields are closed and the TLS ConfigMap projects
only the public name, selectors, native-TLS port/requirement and evidence reference.
Credentials and extra service fields refuse assessment before any rendering.
External provider backup/monitoring requirements require a
reviewed forward policy change before bootstrap; a guessed external allowance
is never emitted. DNS peer definitions accept only a concrete namespace plus
pod selector or a string-valued single resolver CIDR `/32` or `/128`; numeric,
non-CIDR, unspecified and multicast resolver paths refuse. Actual reachability is
independently tested. Literal-only peers must cover exactly the declared resolver
addresses. Namespace names and label keys/values use Kubernetes syntax; selector
or NAT translation paths still require independent live qualification. TLS port
allowances do not terminate or enforce TLS.

## Sole-operator custody and acceptance

The current candidate selects `storage.custodyMode: sole-operator-off-host`.
The Administrator is the only human operator and approves the exact stage and
its final disposition. Shared deploy, environment deploy, future application
deploy, observer and Kubernetes controller permissions use distinct principals
and credentials. Use the read-only observer credential for verification and scope
active probe work separately. The application role stays unbound. The previous
deputy model remains available as `administrator-deputy`, which is also the
default for historical inputs that omit the mode.

| Input | Sole-operator requirement |
| --- | --- |
| `storage.administrator` | Name the Administrator responsible for the storage recovery procedure. |
| `storage.recoveryAuthority` | Record the public account or policy principal for release of the staging recovery material. Its authority and authentication must be separate from the Administrator's routine credential and all deployment, controller and observer credentials. Omit `storage.deputy` or leave it null. |
| `storage.custodyEvidence` | Pin pre-apply qualification. Identify the proposed source cluster and storage device, off-host recovery store, key or policy ID, recovery principal, authentication boundary, retention and audit settings. Include the isolated rehearsal's input version, expected integrity baseline, restore results and denial results. Use a sanitized repository-relative `path` and `sha256` reference. |

Store encrypted recovery material off the workload cluster, with versioned,
retention-protected backup and audit records. Keep ordinary Kubernetes, node,
workload and deploy credentials outside the recovery trust boundary. The sole
operator uses separate recovery authentication held off the cluster. Qualify
unavailability of the original node and ordinary Administrator credential in a
fenced restore target. Check that routine Administrator, node and deploy
credentials lack authority to unlock or alter the material, disable or delete
the recovery key, change recovery authorization or retention, or redirect or
remove the audit and evidence records. Use effective permission checks and a
disposable denial exercise. Verify that the recovery authority can restore the
exact version, match the expected filesystem/data identity and integrity checks,
and leave the live cluster fenced from the restore. Record the observed recovery
duration and audit record. Sole-operator availability depends on the operator's
access to the recovery credential.

After applying the approved foundation, qualify the actual storage with a
separate authenticated recovery receipt. Bind the receipt to the approved plan
and manifest digests, source cluster UID, staging volume UID and device, protected
key or policy identity, exact backup version and time, retained expected integrity
baseline, restore target identity, fence checks, and denial and restore results.
Retain this receipt alongside the approved plan and its pre-apply evidence.

For live acceptance, run the established positive and negative checks with
separate observation and mutation authority. Collect the observer's readback
through a read-only verifier outside the apply job. Pin the verifier source,
runtime, trigger inputs and signer trust before the window. Keep verifier
execution, signing and evidence retention outside the apply identity's
authority. Authenticate active probe results through the protected measurement
run and correlate them with separately observed policy and Pod identities.
Bind observations to the exact target, window, manifest and plan digests, object
UIDs and observed policy outcomes. The Administrator records acceptance only
after the verifier results and recovery receipts pass. For each stage, use the
shared cluster/tool identity from `targetBinding` and the approved stage-specific
username, groups and public credential fingerprint from `principalEvidence`.
The inventory credential in `targetBinding` records the observation context.
Offline path and hash validation does not authenticate these receipts. The
existing dependency, target and operational approval requirements apply before
the corresponding live stages.

## Ordered owners and acceptance boundaries

Every stage is blocked and `executable=false`. Generated manifests are split so
namespaced grants and environment server dry-runs cannot precede namespace
creation. There is no executable dispatcher or command runner.

| Order | Owner | Exact candidate scope |
| --- | --- | --- |
| 1 | Administrator | `00-access-cluster.yaml`: install shared deploy and separate observer cluster grants after exact authorization; create no credentials |
| 2 | Shared infrastructure | `10-admission.yaml`: reviewed native admission policies/bindings, followed by isolated API type-check and runtime qualification |
| 3 | Shared infrastructure | `20-shared-infrastructure.yaml`: restricted staging namespaces, staging StorageClass and PriorityClass; requires accepted **4.1, 4.2, 4.3, 4.27 and 4.28**, plus exact namespace-creation authorization |
| 4 | Administrator | `25-access-namespaced.yaml`: environment/observer grants and an **unbound** application role; existing shared privileges cannot bootstrap or escalate these grants |
| 5 | Environment layer | `30-environment-layer.yaml`: quotas, defaults, DNS, default-deny and per-service/explicit flow rules plus the TLS contract; namespace existence precedes dry-run |
| 6 | Separate observer | Limited foundation milestone: positive/negative permission, restricted Pod, priority, storage/binding, encryption/custody, quota, DNS and independent CNI-direction checks |
| 7 | Environment layer | Separately authorized, bounded provider bootstrap using separately reviewed exact provider bytes, digests, accounts, credential custody, services, deadlines and forward recovery; no provider workload/secret values are generated here |
| 8 | Separate observer and entitled acceptance owner | Actual-provider native TLS certificate/identity and handshake proof; plaintext, cross-environment and unauthorized-peer denial with positive controls; final acceptance based on independent runtime evidence |

**Application deployment authority stays withheld at every stage**, including
after a synthetic or limited foundation pass. No application RoleBinding is
rendered. Future application authority requires a separate decision and accepted
live criteria. Stories 4.15/4.16 provide downstream provider material; their story
acceptance is never a reverse gate in foundation definitions.

The historical 4.27 attempt expired **2026-11-01T23:00:00Z**.
Later acceptance of 4.27 and the other four predecessors does not renew any
historical attempt or recovery window. The candidate checks target observation
freshness (15 minutes) and finite attempt validity (at most one hour).
These design bounds do not authenticate a clock, observer or operational approval.

## Admission, permissions and their limits

Staging PVC admission requires the explicit staging class, permits claims only
in the data namespace and rejects omitted/other classes, static selectors,
cloning/population references and user prebinding. Only the qualified binder
may set the initial `volumeName`; a previously bound claim retains its volume.
PV admission covers both old and new staging classes and staging claimRefs,
requires the staging-data claim UID and a retained local path below BasePath,
and permits only the qualified provisioning/binding controller identities.
Preparation requires canonical, non-root mount and device paths. It refuses
double-leading-slash spellings because they resolve like a single slash on the
Linux host and could otherwise conceal staging and production path overlap.
It also refuses embedded NUL characters, which Linux paths cannot contain.
Controller-added binding metadata can change while claim name/namespace/UID and
local volume identity stay fixed. Actual controller identities and implementation
compatibility remain mandatory; CEL source inspection is **not runtime CEL
execution or proof of legitimate binding**.

Every staging Pod must resolve to staging priority `-1000` and Never preemption.
Direct inline/external volumes are excluded through a volume-type whitelist;
PVC, configuration and bounded disk emptyDir volumes remain possible. Namespace
Pod Security is restricted. The package must be server type-checked, then tested
against omitted/default/other/system priorities, controller-created Pods,
ephemeral-container updates, restricted-Pod violations and storage bypass paths
before use. The installed Kubernetes quantity CEL library and admission
defaulting behavior are compatibility inputs, not assumed runtime results.

Protected objects use fixed names/resource identities, with old/new ownership
labels additionally protecting environment ConfigMaps from label removal or
spoofing. Quotas, LimitRanges, NetworkPolicies, environment ConfigMaps and grants
cannot be modified by application callers. Shared create grants for namespaces,
StorageClasses and PriorityClasses are constrained to staging names by admission.
Kubernetes deliberately excludes native admission policies/bindings themselves
from native policy matching; those two kinds use **RBAC and the trusted exact-byte
shared deployment workflow**. RBAC cannot scope `create` by resourceName, so
shared policy-creation authority is trusted, isolated and independently audited.
It is not a claim of native admission self-protection. There are no shared
workload/Secret permissions, environment shared/RBAC permissions, wildcard,
bind/escalate, impersonation or token-request grants. The separate observer
uses create-only SubjectAccessReview queries for exact deploy users and qualified
group context; that query grants no deployment authority. Impersonation cannot
be restricted to permission queries by RBAC, so no impersonation grant is emitted.
The observer has no Secret read or workload mutation grant. Effective inherited/group
permissions and controller/service-account paths require independent live audit.

## Probe proposal, evidence and cleanup

[candidate_probe.py](candidate_probe.py) reuses the existing attempt, security,
namespace, policy and UID helpers. It proposes one fresh uniquely named probe
namespace and fixed client/peer identities under a finite deadline (at most one
hour), rejects collisions and pins the image by digest. Pods have finite active
deadlines, staging `priorityClassName=hexalith-staging`, Never preemption and
bounded scratch owned through `fsGroup=65532`. Each Pod command checks the
absolute UTC cleanup epoch before starting and wraps its payload in a finite
`timeout`; delayed starts at/after the deadline exit. `activeDeadlineSeconds`
remains a relative fallback. Image command compatibility, volume ownership,
clock accuracy and actual deadline behavior require runtime qualification.
The supported image-reference subset is a lower-case repository path of
alphanumeric components with single `.`, `_` or `-` separators, optionally
preceded by a DNS/IPv4 registry and numeric port, optionally followed by a
1–128-character alphanumeric/underscore/dot/hyphen tag, and always followed by
`@sha256:<64 lower-case hex>`. Tags start with alphanumeric or underscore;
IPv6 registry literals and other repository syntax need a reviewed parser change.
Creation proposals require creation within five minutes;
evaluation accepts an existing attempt for its complete finite window.

Every proposal, evaluation and cleanup request requires explicit `target` and
`observer` arguments. `target` has the same closed public metadata shape and
freshness validation as `candidate.py`: context, HTTPS server, kube-system UID,
CA/public credential hashes, local identity-evidence path/hash, absolute kubectl
path/hash/version, attempt ID, observation and expiry. Its attempt ID must match
the probe. No historical target context or observer is defaulted. Collision and
cleanup identity-read argv use that exact tool/context/server; separate immediate
CA/UID/credential/tool checks remain mandatory. These argv contain no impersonation
flag and must run under the exact observer's own credentials. Inputs authenticate
neither the target nor the observer offline.

The initial documents include a per-attempt namespaced `cni-probe-observer` Role
and RoleBinding for that exact observer. Administrator installs these only after
separately authorized namespace creation; the role reads Pods, named Pod logs,
Services, Endpoints, EndpointSlices and NetworkPolicies, with no exec, mutation,
Secret access or impersonation. Namespace identity inspection uses the separate
foundation observer's cluster read grant. Policy/Pod creation and local-listener
health evidence need independently authorized authority; the read-only observer
cannot execute into a Pod or mutate policies. Complete cleanup inventory,
including the per-attempt grants, also needs an independently authorized reader.
No identity or credential is issued here.

The five ordered phases are:

1. Both peers connect before denial.
2. Ingress to the denied peer is blocked while client egress to both peers stays
   allowed and the other peer remains a positive control.
3. Both peers connect again after ingress restoration.
4. Egress to the denied peer is blocked while both peers' ingress stays allowed
   and the other peer remains a positive control.
5. Both peers connect after egress restoration.

Each phase includes a blocked command/exec proposal that preserves the original
client Pod UID, prints `PROBE_ATTEMPT` and `PROBE_PHASE` markers and measures both
peers with `nc -z -w 3`, a five-second outer bound per connection and a fifteen-second
overall measurement bound, also guarded by the absolute cleanup deadline. A
separately authorized active-measurement principal runs that measurement and
local-listener checks; it captures stdout, stderr and exit status. Exec stdout is
separate from Pod logs. A separately authorized writer applies the exact phase
policies and observes convergence. The read-only observer collects policy,
Pod/Service/endpoint identity and health immediately around each measurement;
the proposal includes those read argv. These are proposal data, never a dispatcher
or a grant of exec/mutation authority to the observer.

Each phase requires current independent readiness, local listening and endpoint
health for **both** unchanged peers. Evidence binds attempt ID, namespace UID,
client/peer creation-time Pod UIDs, marked client output, ordered phase/ordinal
and strictly increasing timestamps inside the current attempt. Each record's
`policies` lists exactly `client-egress`, `allowed-server-ingress` and
`denied-server-ingress` with namespace, stable observed UID and `specSha256`
matching that phase's `expectedPolicyFingerprints`. Hashes use SHA-256 of sorted,
indented JSON plus newline (`candidate.encoded`), after normalizing omitted empty
rules for declared policy directions. Missing/wrong-direction/replaced/duplicate
policies refuse consistency. Missing controls, dead/replaced peers,
wrong identity, duplicate/replayed phase, failed restoration or stale evidence
refuse consistency. A supplied consistent JSON log yields only
`offlineConsistent=true`: **`passed=false`, `evidenceAuthenticated=false`,
`liveAcceptance=false` and action/cleanup qualification remain false**. No
caller-supplied log or namespace observation authenticates runtime evidence.
The result envelope must also match the supplied public target binding and
observer exactly. Malformed nested metadata refuses with a structured failure.

Cleanup proposal requires fresh complete exact resource inventory, unchanged
Pod UIDs, namespace UID/attempt ownership and deadline, and records an atomic UID
precondition plus immediate recheck requirement. It emits **no delete action**.
Grant rules/subjects, authoritative Service routing fields and policy specs must
match the proposal definitions, allowing API metadata, Service allocation/defaults
and one complete actual phase state. The proposal saves the DNS policy spec hash
in Namespace annotation `hexalith.com/probe-dns-spec-sha256`; cleanup compares that
fingerprint through the existing namespace observation. This is supplied,
unverified provenance: the later live verifier must authenticate the saved proposal
and Namespace annotation independently before relying on it.
Normal namespace-controller `default` ServiceAccount and `kube-root-ca.crt`,
Service-attributed Endpoints/EndpointSlices and Events referring to exact known
object UIDs are accounted for separately with exact namespace, UID and creation
window checks. They need no attempt labels and are never claimed as attempt-owned.
EndpointSlices require the known Service owner UID; Endpoints use the exact
Service name and any target addresses must reference its exact peer Pod UID.
Foreign, credential-bearing or unattributed extra contents still refuse cleanup.
Creation time must precede or equal inventory observation, which must be at or
before now and no older than one minute. An expired finite attempt can still
have a later cleanup proposal using fresh target/ownership/inventory observations.
This scope never deletes namespaces, PVCs or PVs. Finite Pod deadlines bound
probe execution; resource cleanup still needs independent content/target
verification and separate exact authorization. Read/check and effect are not
atomic. An expired probe never qualifies isolation; a fresh owned inventory may
still be proposed for later authorized cleanup.

## Offline reproduction and recovery

Run from the repository root:

```sh
python3 -B eng/staging-foundation/candidate.py assess --inputs eng/staging-foundation/inputs.post-428.candidate.json
run-with-temp bash -c 'python3 -B eng/staging-foundation/candidate.py render --inputs eng/staging-foundation/inputs.post-428.candidate.json --output "$TMPDIR/staging-candidate-not-created"'
run-with-temp python3 -B -m unittest discover -s eng/staging-foundation -v
run-with-temp python3 -B -m unittest discover -s eng/staging-secrets -v
```

The current assessment and render exit **2**, list field-specific missing facts,
and render creates **no output directory**. Complete inputs can render to a new,
non-symlink directory. `candidate.py plan --inputs <completed-file>
--manifest-dir <rendered-directory>` refuses changed/missing/extra/symlink
manifests and binds exact input bytes, all five manifest bytes, ordered owner
identities, source receipts/pins, implementation hashes and server/UID/CA/public
credential/tool/attempt metadata into a deterministic hashed **blocked** plan.
Evidence paths must be real repository files with matching SHA-256, without
traversal or symlinks. That validates local provenance, never signatures or
acceptance. Synthetic complete facts exist only in tests and temporary paths.

`candidate_probe.py proposal|evaluate|cleanup-proposal --request <JSON>` accepts
the following named arguments. All fields are required; `now` is an internal
test seam and is omitted from operational request files.

| Command | Request fields |
| --- | --- |
| `proposal` | `image`, `dns_peers`, `attempt_id`, `created_at`, `cleanup_deadline`, `collision_observation`, `target`, `observer` |
| `evaluate` | `records`, `attempt_id`, `created_at`, `cleanup_deadline`, `namespace_uid`, `pod_uids`, `observed_namespace`, `target`, `observer` |
| `cleanup-proposal` | `attempt_id`, `created_at`, `cleanup_deadline`, `namespace_uid`, `pod_uids`, `observed_namespace`, `inventory`, `observed_at`, `target`, `observer` |

`collision_observation` is exactly `{"checkedNamespace": <derived namespace>,
"exists": false}`. `observed_namespace` is a resource object with object-valued
`metadata`, ownership `labels` and attempt-timing `annotations`. `pod_uids` names
exactly `client`, `allowed-server` and `denied-server`. `records` uses the proposal's
`resultEnvelope`, replacing its descriptions with actual observations and the
five ordered records; it includes exact `targetBinding` and `observer`, each
phase's `policies` identity/hash list and marked `clientLog` matching its results.
`inventory` contains every declared Pod, Service, NetworkPolicy and per-attempt
Role/RoleBinding, plus observed ordinary controller objects described above, each
with its exact namespace/UID and controller creation timestamp. Other content
refuses the proposal and requires a separately reviewed ownership procedure.
It prints reviewable JSON and runs nothing. Evaluation returns exit 0 for offline
consistency and exit 2 for inconsistency; malformed request files return structured
JSON refusals with every action/live/pass flag false. The tests give synthetic consistency
examples. No current image, target, observer or real UID is supplied.

Tests exercise missing facts/no writes, deterministic source/byte binding,
storage/controller and priority definition guards, layer/role boundaries,
both directions of every service/additional flow, exact role-to-principal mappings,
service/DNS peers, quantities/capacity, dependency/authorization refusal,
stale/probe failure cases, source pins and absence of process/network calls.
Static CEL inspection and Python tests do not prove live admission, effective
RBAC, encryption, filesystem quotas, DNS, CNI or native TLS. Final acceptance
requires the separate authorized runtime path described above.

Recovery is forward convergence through reviewed server dry-runs and exact
re-application/corrections after immediate pre/post target checks. Stop on drift
or partial failure. Immutable StorageClass/PriorityClass changes require new
reviewed class names and definitions. Never delete namespaces/PVCs/PVs, rewind
credentials/data or use Helm rollback. Offline completion never advances the
broader sprint story to review/done.
