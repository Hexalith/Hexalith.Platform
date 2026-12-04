---
ticket: 27
status: "done"
type: "feature"
v6_key: "4-27-retire-kubesphere-without-changing-workload-data"
v6_source: "_bmad-output/implementation-artifacts/4-27-retire-kubesphere-without-changing-workload-data.md"
baseline_revision: "3b09b03317d6486ec02d84942616ecb2b73595cd"
v6_record_status: "in-progress"
title: Retire KubeSphere without changing workload data
epic: 4
story: 27
created: 2026-10-01
baseline_commit: '3b09b03317d6486ec02d84942616ecb2b73595cd'
route: dispatch
context:
  - '{project-root}/_bmad-output/initiative-platform/archive-v6/epic-4-context.md'
  - '{project-root}/_bmad-output/initiative-platform/spec-kubesphere-to-rancher/spec-kubesphere-to-rancher.md'
depends_on:
  - 4-26-qualify-rancher-and-the-management-migration
  - 4-0-prove-off-node-backups-and-isolated-restores
---

# Story 4.27: Retire KubeSphere without changing workload data

As Administrator, I want KubeSphere removed through a rehearsed native procedure while applications and recovery inputs are preserved, so that its licensing and compatibility no longer block the supported Kubernetes hop.

**Repo:** Administrator operations. **Covers:** AR-59, AR-63, FR-9, NFR-3. **Dependencies:** 4.26 retirement qualification and current validated 4.0 proofs; precedes 4.1 mutation. No dependency on Rancher availability.

Acceptance criteria:

1. Before mutation, obtain approval bound to the exact removal procedure, resource allowlist, workload interruption scope, incident/recovery owner, window and stop conditions. Independently verify fresh encrypted immutable off-node native workload proofs, external-etcd recovery and node/configuration recovery inputs under the approved attempt policy. Preserve sources and qualifying prior evidence.
2. Capture pre-change native API, authenticated workload health, controllers/replicas, namespace/resource ownership, admissions, storage and PVC UID/binding census. Verify independent private Administrator access again. Drift from the qualified deletion/dependency inventory stops execution.
3. Archive KubeSphere configuration and required metadata under restricted encrypted custody. Rehome any required extension/controller or resource ownership before removing its reconciler. Preserve public application/OIDC service contracts.
4. Apply only the rehearsed, UID-bound uninstall steps to KubeSphere-owned resources. Do not delete application/data namespaces, PVCs/PVs, shared storage/CNI/ingress/identity components or unrelated CRDs. Any finalizer intervention or changed deletion propagation requires the specific approved resource decision; no blanket forced deletion is permitted.
5. Verify the retired releases/controllers, obsolete API services/admission references and public console route are absent; classify any intentionally retained inert archival resources with owner and cleanup date. No unresolved KubeSphere-only runtime/admission dependency may remain on the 1.35 path.
6. Prove native API and private administration, DNS/CNI/storage/admission health, unchanged application/data namespace and PVC identities/bindings, and authenticated protected-workload smoke outcomes. Check old public console access from outside the private path. A failed/unobserved result stops further work and does not mark retirement done.
7. Record signed before/after inventories, deletion identities, preserved-state comparisons, versioned runbook digest and accountable outcome. Prepare a fresh post-retirement etcd point and configuration inventory for 4.1; old-point restoration must explicitly reconcile retired controllers and authority before reopening.
8. Handoff to 4.1 only with accepted retirement evidence. Keep all remaining upgrade blockers, freshness checks and approvals in force; no Kubernetes binary change, drain or upgrade is implied by retirement completion.

## Implementation handoff

Administrator approved the [course correction](../../../sprint-change-proposal-2026-10-01/sprint-change-proposal-2026-10-01.md). This scoped input is backlog, not an executed qualification. Use the [migration spec](../../../spec-kubesphere-to-rancher/spec-kubesphere-to-rancher.md) and [operations handoff](../../../../../eng/cluster-management/README.md). Retain exact identities, sanitized attempt records and encrypted private inventories; require acceptance evidence and applicable exact procedure approvals before mutation or completion. No live inspection, deletion or installation is recorded by this file.

## Administrator decisions from Story 4.26 — 2026-10-03

- **Console route.** After the Story 4.2 closure, retirement removes the console Ingress, its Certificate and TLS Secret, and the manager Lease.
- **Namespaces.** Remove only the KubeSphere finalizer from the seven finalized namespaces, and keep the namespaces.

## 2026-10-04 owner decision and implementation handoff

- **Retained objects (Administrator decision G108).** The license Secrets, `Cluster/host` and app Category are inert archive. The five `jpiquot` objects in the [retained-object table](../../../../../eng/cluster-management/RETIRE-KUBESPHERE.md#approved-retirement-decisions-2026-10-04) form active authority, including a cluster-admin binding. The Administrator is custodian and approved a 2026-11-03 review date. The G108 decision leaves 4.27's scope unchanged; 4.28 removes the `jpiquot` path and its dangling ServiceAccount subject once the named credential is live.
- **Native administration first (review handoff G110).** Before any deletion, revalidate the recovered existing native client and its unowned cluster-admin authority as the independent path. The named one-year Administrator certificate with its own unowned binding is issued and tested in 4.28; its issuance does not gate 4.27. Sealed native break-glass remains independent of both managers, with custody specifics retained privately.
- **Recovery route (review clarification G111).** Before mutation, capture a fresh production external-etcd recovery point and prove a fenced isolated restore under 4.1's `external-etcd-recovery-point.json` / `external-etcd-isolated-restore.json` contract and 4.0's proof/custody policy, with matching node/configuration recovery. Never restore into the running cluster.
- **Exact execution bytes (review-derived prerequisite G109).** Name the executor issuing production requests. Rerun the full catalog retirement, seven-namespace interventions and fresh-node snapshot/restore fixtures with the exact procedure, driver and imported-module bytes 4.27 will execute, then regenerate the fresh source-bound production plan bound to that procedure digest and those receipts. The kind-bound qualification `Fixture` is not a production executor; a later procedure change requires renewed rehearsal and plan binding before approval.

The exact procedure and allowlist come from the Story 4.26 handoff. Each production change still needs its own approval.

## 2026-10-05 implementation and 2026-10-06 continuation

- [Production executor](../../../../../eng/cluster-management/retire.py) now makes a fresh explicit-native proposal, verifies original SSH signatures and current 4.0/4.1/4.2 prerequisite bindings, and issues requests only after an exact plan/allowlist/procedure/tool/receipt/outage/owner/window approval and matching explicit arm. Separate immutable planning and execution IDs prevent custody reuse. No production attempt was armed or executed by this implementation.
- [Shared phase guards](../../../../../eng/cluster-management/rehearse.py) are transport independent. The production client preserves the exact deletion, named finalizer and content-transition guards, retains every request and stops at the first refusal. Each subsequent mutation checks protected identities/storage, retained full content and authority, current source identity, bound tool/credential/trust/code bytes, unchanged signed evidence and remaining freshness/window. Partial outcomes require a new incident decision; no automatic restoration occurs.
- [Evidence custody](../../../../../eng/cluster-management/evidence.py) supports immutable private 4.27 attempts and signed sanitized receipt publication while preserving existing 4.26 receipts. Native inventories, command bodies/results, signed original inputs and diagnostics are encrypted for two recipients and read back before promotion to a receipt. This local readback does not claim independent off-node recovery custody.
- [Operator handoff](../../../../../eng/cluster-management/RETIRE-KUBESPHERE.md#production-executor-and-exact-attempt-handoff-2026-10-05) defines exact CLI inputs, private signed record contracts, plan/approval transfer, per-phase stops and postflight assessment. Successful phases remain `retired-awaiting-acceptance`; failed/unobserved health, external denial or fresh recovery inputs leave the story incomplete. A separate read-only assessment requires fresh signed authenticated Keycloak/OpenBao/Memories/Forgejo outcomes, private native access, external console denial, new post-retirement etcd/node configuration inputs and exact Administrator acceptance.
- Continuation verification: all **253** cluster-management tests passed with no skips, including all 73 retirement tests and the two new original-exception/custody-refusal checks. Verbose output is retained at `/tmp/story-4-27-final-suite.log`; [current-byte local audit](../../../../implementation-artifacts/evidence/epic-4/4-27/20261006t085341z-s427-verification/verification.json) records its checksum and every matrix row's actual passing test. A fixture timeout now retains its original exception, stack, exact command and partial output only in encrypted custody. Diagnostic custody refusal still seals a failed receipt and performs exact owned-resource cleanup; no command retry or phase-guard relaxation was added.
- Current-byte seven-namespace qualification [20261006t074119z-s427-namespaces](../../../../implementation-artifacts/evidence/epic-4/4-27/20261006t074119z-s427-namespaces/qualification.json) passed with seven exact UID/resourceVersion-bound PUTs, zero Namespace DELETEs, protected identity/storage/canary preservation, 85 verified encrypted exports and successful cleanup. Sequential full catalog/fresh-node qualification [20261006t074119z-s427-catalog](../../../../implementation-artifacts/evidence/epic-4/4-27/20261006t074119z-s427-catalog/qualification.json) passed the 118-object catalog check and 90 controller-cleared cleanup finalizers, all 19 retirement phases with 471 exact baseline removals and 46 retained CRDs, and fresh-node external-etcd restoration. The source node was destroyed before restore; fresh node/member identities, every baseline/CRD UID and canary readback passed. Restored KubeSphere runtime checks passed. All 846 encrypted exports were read back for both recipients, and source, restored-node and aggregate cleanup passed. These are synthetic, isolated fixture outcomes, with no independent off-node custody or production acceptance.
- The real `retire.validate_rehearsals` accepted both complete authoritative private manifests against the current executor, shared module, driver, imported-module, procedure and source-inventory bytes. [current-byte local audit](../../../../implementation-artifacts/evidence/epic-4/4-27/20261006t085341z-s427-verification/verification.json) also verifies every private checksum, unchanged frozen intent and unchanged baseline `MAINTENANCE.md`. The pure historical source planner found 2,596 resources, 19 phases, 482 proposed deletions and seven namespace interventions, with all five retained authority objects outside the removal scope. This uses the historical 4.26 census and creates no fresh production plan. The earlier unmocked synthetic native census `20261005t144246z-s427-native-census` and actual Lease observation below retain their original byte identities and prior meaning.
- Superseded attempts stay immutable: [20261005t142929z-s427-catalog](../../../../implementation-artifacts/evidence/epic-4/4-27/20261005t142929z-s427-catalog/qualification.json) stopped after 18 phases and originally failed cleanup; separate [conservative cleanup recovery](../../../../implementation-artifacts/evidence/epic-4/4-27/20261005t155006z-s427-fixture-cleanup/cleanup-recovery.json) and [read-only cleanup verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261005t155136z-s427-cleanup-verification/cleanup-recovery.json) retained the exact cleanup and proved owned-resource absence without altering that failure. [20261005t155319z-s427-catalog](../../../../implementation-artifacts/evidence/epic-4/4-27/20261005t155319z-s427-catalog/qualification.json) passed all 19 retirement phases but stopped on the third fresh-node CRI sandbox stop; cleanup passed. The [retained-image timeout probe](../../../../implementation-artifacts/evidence/epic-4/4-27/20261005t165533z-s427-cri-timeout-probe/observation.json) established the two-second CRI default; only exact fresh-node sandbox stops now use an explicit 30-second CRI bound within the unchanged 120-second subprocess bound. [20261005t170204z-s427-catalog](../../../../implementation-artifacts/evidence/epic-4/4-27/20261005t170204z-s427-catalog/qualification.json) failed closed on a command/custody error after 15 phase receipts, with 614 verified encrypted exports and successful cleanup. Its original exception was not retained, so the root cause remains unestablished. Its [matching namespace attempt](../../../../implementation-artifacts/evidence/epic-4/4-27/20261005t170204z-s427-namespaces/qualification.json) passed. All superseded full-fixture current-match flags are false; no failed attempt is relabelled as successful.

- **Measured operability gate:** the historical census includes 13 Leases. The retained [synthetic native observation](../../../../implementation-artifacts/evidence/epic-4/4-27/20261005t105545z-s427-lease-handoff/qualification.json) requested a 12-second pause and measured a 15.205-second response interval: the Node-Lease UID and every other desired-content field stayed unchanged while `spec.renewTime` and its full desired-content digest changed. Both actual command/results remain in four encrypted exports with verified two-recipient readback. This immutable observation records the pre-continuation strict-handoff limit. The approved continuation now permits only explicit signed-plan native Lease renewal with every other desired field fixed, validated monotonic/nonfuture time and the unchanged qualified manager checkpoint. The renewed [actual synthetic Lease pair](../../../../implementation-artifacts/evidence/epic-4/4-27/20261005t145105z-s427-lease-handoff/qualification.json) requested 12 seconds and measured a 15.151-second response interval. The real new binding/content validator accepted monotonic renewal on the same UID with every other desired field unchanged, no mutation authority, zero requests and no production plan; five encrypted/read-back exports retain both commands/results and the binding model. Its preceding generic-list-wrapper harness refusal remains a separate immutable failed outcome. This closes the measured local handoff limit under the approved binding contract; all production prerequisites and exact-attempt approval remain required.

- Local prerequisite metadata inspection found the retained 4.0 gate `20261001t061620z` expired at `2026-10-02T06:16:52Z`, and 4.1 records remain historical `20261001t075120z-backup-verified`. No current console-closure record, retirement policy or exact execution approval was found in the inspected retained roots. This read-only local discovery checked metadata/signature-file existence, performed no cryptographic signature validation and made zero remote operations; these historical records supply no current execution gate.

## 2026-10-06 local resume checkpoint

The [resume verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261006t091552z-s427-resume-verification/verification.json) reran all 253 tests with no skips and verified each acceptance-matrix covering test. The real rehearsal validator accepted the existing final-byte catalog and seven-namespace receipts; all 905 and 98 private-manifest files, their 846 and 85 encrypted exports, and retained two-recipient readback receipts passed checksum inspection. Executor, procedure, shared module, driver and test bytes are unchanged, so this audit repeated neither fixtures nor decryption. Frozen intent, baseline maintenance bytes, the historical 19-phase removal scope and all five retained authority objects remain verified.

Local prerequisite metadata still shows the historical 4.0 gate expired and no exact-named current retirement policy or console-closure record in the inspected retained roots. This unsigned local checkpoint performed no cryptographic validation of production prerequisites and made zero production observations or mutation requests. Next obtain accepted independent 4.2 console closure, fresh signed 4.0/4.1 proofs and matching recovery, then a fresh native plan bound to the final-byte receipts and separate exact-attempt approval. Production retirement, signed preservation/health acceptance and the post-retirement 4.1 recovery handoff remain pending.

**Current live gate: closed.** No fresh production plan bound to these final-byte receipts, accepted independent 4.2 console closure, fresh attempt-specific production recovery/readback, separate exact execution approval, production preservation/retirement acceptance or post-retirement 4.1 recovery inputs are supplied by this code change. Keep 4.27 `in-progress` and 4.1's native-hop gate closed. Preserve `jpiquot` authority for its separately approved removal in 4.28 and preserve hashed `MAINTENANCE.md`.

## 2026-10-14 offline Timesheets preparation

The [offline preparer](../../../../../eng/cluster-management/prepare_retirement.py) and
[operator prerequisites](../../../../../eng/cluster-management/STAGING-PREREQUISITES.md)
retain immutable consumed preparation source bytes and complete historical
fixture input lineage in owner-only external packet
`20261014t100941z-s427-reviewed-preparation` under
`/home/administrator/hexalith-retirement-preparation-evidence/`. The separate
[sanitized unsigned local audit](../../../../implementation-artifacts/evidence/epic-4/4-27/20261014t100941z-s427-reviewed-preparation/verification.json)
records the actual test, packet, archive and checksum inspection outcomes.
It is outside the consumed source set to avoid self-reference.

The exact external Timesheets handoff input is
`/home/administrator/projects/hexalith/timesheets/references/Hexalith.Platform/eng/timesheets-deployment/staging-dependency-handoff.md`,
SHA-256 `b12758d8a528a876314e7d49b02a864530fc1a7852f40818701ee0f8f789ef38`.
Its October 14 native observations and extended window are input claims, not
observations or approval by this continuation. Concurrent repository changes
supplied the existing local Timesheets handoff; this run preserves it and adds
only the continuation pointer.

The real pure rehearsal validator and all 905/98 private-manifest files plus
846/85 retained two-recipient export/readback records are checked against
unchanged bound execution/procedure/maintenance bytes and the historical
October 4 census. No fixture, decryption, off-node acceptance or current source
qualification is repeated. Recovery metadata originals and signatures remain
in existing private custody; the new packet contains measured path/digest
lineage and explicitly untrusted metadata summaries, never plaintext copies
of those signed originals. Every operational field remains null/not-run,
`signed=false`, `mutationAuthorized=false`, with no production `plan.json`.

Unresolved operator inputs remain: approved trust root/principal, static native
configuration, Administrator/distinct readback recipients and identity,
receipt key/signing scope, approved freshness policy; fresh signed 4.0 proofs,
independent off-node readback and matching production 4.1 point/fenced isolated
restore/node recovery; accepted independent 4.2 closure; private native access
and authenticated health; first fresh census, renewed source-bound fixtures,
second fresh plan and separate exact execution/outage/owner/window/stop/recovery
approval. The existing gate expired October 2; historical receipts/placeholders
and the extended window open no gate. Conditional commands use the unchanged
bound retirement handoff. No remote operation, signing, retirement, upgrade,
deployment, domain command, external publication or Git staging/commit occurs
in this continuation. 4.27 remains `in-progress`, 4.1 closed and Timesheets
Story 3.6 open/FAIL with all later owner gates/default-deny providers preserved.
## 2026-10-14 operational-prerequisite investigation

The [next operator action](../../../../../eng/cluster-management/NEXT-OPERATOR-ACTION.md)
identifies the first unmet prerequisite: current Administrator approval of
fresh recovery bundle `20261014t112353z`'s exact scope, interruption/window and
signing, plus protected signing unlock. The retained `new` interface allocated
only checksum-verified tools/RID/trust inputs offline; operational directories
remain empty, unsigned and unapproved. Standing 4.0 destination/RPO/retention/
maximum-age/single-signer decisions are retained within their scope.

Read-only investigation revalidated the known static `jpiquot@local` transport
(v1.34.9), expected absent console Ingress and source identities. This retained
client does not establish the separately recovered independent access gate.
At the current clock, retained historical validation returned FAIL: 641 of
648 checks pass, seven proof-age/RPO-staleness failures, zero skips, 553 of
553 immutable object versions matching provider readback. Eleven original
historical 4.0/4.1 signatures verified against retained historical trust.
Two bounded read-only Memories execs found Redis three keys, no tenant-registry
or active workflow/reminder counts, and FalkorDB zero keys/graphs; raw results
are encrypted in private investigation custody without claimed decryption.

October 7 accepted Story 4.2 closure is distinguished from the still-missing
fresh signed retirement `console-closure.json`. New sampled console/master-path
GETs were not routed, public OIDC-discovery returned 200 and established public
DNS matched; independent external vantage/authenticated OIDC remain unaccepted.
No capture, quiescence, restore, policy upload or signing was dispatched.

Offline packet `20261014t112004z-s427-prerequisite-investigation` and its
[separate sanitized unsigned verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261014t112004z-s427-prerequisite-investigation/verification.json)
bind final consumed source bytes and separately retained action/tool lineage.
The preparer's zero-remote/closed fields remain distinct from these actual
read-only observations. All original production tasks remain pending; retain
the old packet/receipt, frozen intent, bound executor/procedure/maintenance,
`jpiquot` authority and default-deny providers. 4.27 stays `in-progress`, 4.1
closed and Timesheets 3.6 `in-progress`/FAIL.
## Concrete current policy handoff — 2026-10-14T11:40:42Z

The retained read-only `precheck.py` and local `policy.py` produced an actual
unsigned policy for RID `20261014t112353z`, with no provider writes. The
[next operator action](../../../../../eng/cluster-management/NEXT-OPERATOR-ACTION.md)
binds its exact bytes and precheck before the separately deliberate signing
action; the composite uploading policy step is not proposed for this already
prepared bundle. Existing October 7–31 maintenance dates, this conversation
as incident channel and acknowledged Administrator incident/recovery/outage
roles remain reusable without reapproval. Exact new capture/signing policy
scope and protected signing unlock remain missing; no fresh recovery proof
or retirement authorization is supplied.

Final packet `20261014t114108z-s427-current-policy-preparation` and
[separate unsigned verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261014t114108z-s427-current-policy-preparation/verification.json)
retain corrected final sources and private policy/precheck lineage. The earlier
investigation packet/receipt/supplement retain their dated meaning and exact
bytes. Every original production task stays pending: 4.27 `in-progress`, 4.1
closed and Timesheets 3.6 `in-progress`/FAIL. No upload, signing, capture,
quiescence, restore, retirement, upgrade, deployment or domain mutation ran.

## Approved recovery signing refusal — 2026-10-14

The Administrator's current **“I approve”** binds the exact prepared RID
`20261014t112353z` policy/precheck/handoff/tools and described 4.0 scope to the
existing dates/channel/roles. The
[scope approval](../../../../implementation-artifacts/evidence/epic-4/4-27/20261014t120527z-s427-approved-recovery-signing/scope-approval.json)
is retained in new immutable owner-only private custody and sanitized here;
it remains valid and needs no repeated scope permission. Current VCS identity
is recorded separately from the unchanged legacy baseline.

Exact-byte, trust/fingerprint, policy-age/window and safe native cluster-identity
preflight passed. The approved bounded noninteractive
`./sign.sh policy/recovery-policy.json` returned 255 because protected-key
unlock is unavailable; no signature/uploads ledger or publication resulted.
Raw diagnostics are encrypted privately. The
[outcome verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261014t120527z-s427-approved-recovery-signing/verification.json)
retains the true refusal, unchanged inputs and zero dependent capture,
quiescence or restore commands. The
[handoff](../../../../../eng/cluster-management/NEXT-OPERATOR-ACTION.md#current-approval-retained-protected-signing-access-required--2026-10-14)
supplies the exact protected-terminal signing action and preserved approval
reference. The remaining input is signing access, not scope approval.

Fresh signed recovery/restore/cleanup/non-dry validation/readback remains
pending. No original retirement/upgrade/deployment acceptance is claimed;
4.27 stays `in-progress`, 4.1 closed and Timesheets 3.6 open/FAIL. Prior packets,
receipts, approved policy bytes and bound execution/procedure/maintenance
remain unchanged; no fixture rerun, Git staging/commit or domain mutation ran.


## Approved recovery strict stop — 2026-10-14T13:11:55Z

The Administrator completed private-terminal signing of exact policy RID
`20261014t112353z`. The original signature and two exact immutable provider
versions verified, including fresh validator readback, unchanged policy/precheck/
37 tool files/trust, current age/window, safe static native transport, source
identity/readiness and absent isolated targets. The prior signing refusal and
all preparation packets retain their historical meaning and exact bytes.

Twelve approved top-level commands then ran sequentially through the retained
Keycloak OIDC helper. Current Backup phase was `completed`; the isolated
PostgreSQL restore became Ready and all ten database/canary comparisons matched.
The isolated Keycloak app and temporary verifier bootstrap succeeded. The OIDC
helper returned process exit zero but recorded **`allPass=false`**:
`tokenRoleClaimsEqualLive=false`, with a missing live claims reference. Its
isolated client-credentials login returned 200 and seven of eight OIDC/admin/
count checks passed. The unchanged helper requests its live reference token
from `https://auth.tache.ai/realms/master/protocol/openid-connect/token`;
it does not record that reference request's HTTP status. This is a failed
acceptance check, not proof of a particular unrecorded HTTP failure or complete
recovery. The sequence stopped on that semantic result, with no retry.

At the stopped-state read, all four protected namespace UIDs, all 15 source
PVC UIDs/bindings and 15 PV UIDs/claim references were unchanged. Source
Keycloak/OpenBao/Redis/FalkorDB were ready; Memories MCP remained 2/2 and was
never paused. Only isolated `recovery-4-0-kc` remains, with namespace UID
`dafd75fd-65b7-4650-ab2a-7e0993bd68f1`, a new isolated PVC/PV and ready DB/app.
The CNPG watcher remains `keycloak,cnpg-system,recovery-4-0-kc`; other approved
restore targets are absent. Its temporary writer credential copy remains
inside that isolated namespace, pending the incident decision. The local
verifier scratch secret was removed by the retained helper. No later isolation,
OpenBao, Memories, cleanup, records/proofs/gate/validation or signing command
was dispatched. No retirement, upgrade or Timesheets deployment ran.

**Next required input:** the Administrator, as recorded incident owner, must
decide how to handle this preserved isolated target/watcher and the missing
live-reference prerequisite before any operational retry or cleanup. The
existing recovery-scope approval, October 7–31 dates, this conversation as
incident channel and roles persist; do not request them again. Do not rerun
`new`, `precheck.py`, `policy.py`, the uploading policy composite or the failed
helper automatically; do not change the approved/bound tools, reopen the
public master route or weaken the comparison. Fresh recovery remains
unaccepted; 4.27 stays `in-progress`, 4.1 closed and Timesheets 3.6 open/FAIL.

New immutable operator custody is
`/home/administrator/hexalith-retirement-investigation-evidence/20261014t125138z-s427-approved-recovery-run`.
It retains encrypted command/result and stopped-state diagnostics without a
recipient-decryption claim, exact original input/readback bindings, actual
sequential results, failure and protected-state checks. The separate
[sanitized unsigned verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261014t125138z-s427-approved-recovery-run/verification.json)
binds local integrity/preservation; it supplies no signed accepted recovery or
production-retirement gate. Bound retirement execution/procedure/maintenance,
frozen intent, original production tasks and older receipts remain preserved.


## Private OIDC investigation; exact incident action pending — 2026-10-14

The sealed strict-stop attempt retains all twelve completed authorized
Keycloak commands and zero further dependent operational dispatches. Its
failed canonical OIDC artifact remains unchanged, SHA-256
`014463ef76fd99431f6c268edbc41274b5031157f683a1630011956cb5738578`.
This mid-sequence failure followed an actual completed backup/partial restore;
the older zero-capture refusal describes the earlier unavailable-key gate.

Separate authorized investigation through explicit static `jpiquot@local` and
accepted loopback-only private source administration obtained source/restored/
existing-verifier HTTP 200, equal same-client claims digests and all eight
unchanged checks true. It read the existing isolated verifier credential with
bounded READ ONLY SQL and kept credentials/tokens only in memory. Both started
forwards terminated and listeners were absent. Distinct create-only diagnostic
SHA-256 is `38e70fa5cc0f48bcc40884dd0e62d3a04284190cb052aa29f41e503afa2249d7`;
this is investigation, not fresh accepted recovery or incident authorization.
The public master route remains closed and the failed original/37 approved
tools/policy/signature/old receipts remain intact.

The prepared private packet is
`/home/administrator/hexalith-retirement-investigation-evidence/20261014t131927z-s427-private-oidc-correction`.
Its `INCIDENT-ACTION.md` and create-only `incident-decision-final-pending.json`
(`incidentApproved=false`) bind the original approval/failure, corrected
helper/diagnostic, separate guarded proof consumer and actual retained target.
The concrete next owner decision is acceptance of those changed exact bytes
and continuation on the existing target, first replaying missing Keycloak
isolation/target identity. Original `proofs.py` still reads the failed canonical
file; the separate variant supplies only a guarded distinct reference plus
signed-proof provenance, with original acceptance logic byte-identical.
Seventeen meaningful offline tests pass, including changed-input/claims,
unknown/false checks, unavailable reference, create-only output, uncertain
forward cleanup and exact prospective/pending incident-decision boundaries.
No operational proof, isolation, later-system, cleanup or watcher change ran.

This is an incident decision, not repeat original recovery-scope/window/role
approval. Reuse those existing decisions within their narrow scope. A partial
abort needs a separate cleanup packet: unchanged full `cleanup_check.py`
assumes all three isolation records, which are absent, so no executable abort
is advertised. The retained target/watcher remains under the Administrator
incident owner. Keep 4.27 in progress, 4.1 closed and Timesheets 3.6 open/FAIL;
no retirement, upgrade or Timesheets deployment/acceptance is implied. The
[separate unsigned verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261014t131927z-s427-private-oidc-correction/verification.json)
retains exact action/source/checksum/preservation lineage without promoting
the diagnostic to recovery acceptance.


## Accepted OIDC continuation, resumed Memories and unsigned cleanup — 2026-10-14

The Administrator's actual **“Accept the OIDC correction and continue 20261014t112353z.”** decision is retained; original recovery scope, destination, October 7–31 maintenance dates, this conversation as incident channel and acknowledged Administrator incident/recovery/outage roles remain within their existing limits. No repeated scope or incident decision is pending. The supplied **“Freeze announced for this run”** C3 announcement enabled the single final Memories pre/census and approved pause/drain/capture sequence.

The new continuation completed 32 authorized bounded top-level commands with passing actual semantic gates: fresh full incident preflight; retained Keycloak isolation/identity; OpenBao snapshot, immutable transfer/readback, isolated restore and all 10 verification checks; the split paired Memories physical capture/readback/isolated restore and all 17 verification checks; each system's complete isolation/identity; immediate conditional Memories resume; guarded original cleanup; protected-source/watcher and actual cleanup-signing preflight reads. The older 12-command run and its failed canonical OIDC record remain unchanged. The accepted distinct all-eight-check diagnostic is consumed only by the future guarded proof variant; no failed record was overwritten or promoted.

Memories resumed at **2026-10-14T15:18:55Z** with MCP 2/2 ready, both source readiness probes HTTP 200/Healthy, a clean drain recheck, zero pending/in-flight/missing/duplicate work and an unchanged stream. The actual freeze end was announced in this conversation. Both source stores restarted and retained their comparable censuses/AOF health; the approved zero-tenant/zero-graph baseline supplies no logical verifier-pass claim. All three recorded isolated target namespace UIDs, all six target PVs and temporary credential/seal copies are absent. The CNPG controller identity is unchanged and `WATCH_NAMESPACE=keycloak,cnpg-system`. Fresh reads preserve the four protected source namespace UIDs and all 15 PVC/PV bindings. Host-directory removal was inferred from OpenEBS PV deletion; no node-directory inspection was claimed.

The actual cleanup record is **unsigned**, SHA-256 `3ae690daad23e6a0f028ab28ca023ba9a04d4c72f810d9129b117125d08d5b78`, and binds cleanup-check SHA-256 `ac945fb40b695e147f2e6e4dc2a9af5a8fcdb8ecb79fc0c2a814c1d6de997778`. The immediate remaining input is **the Administrator's protected signing access** for that reviewed exact record. [Concrete guarded protected-terminal signing action](/home/administrator/hexalith-retirement-investigation-evidence/20261014t144239z-s427-accepted-oidc-continuation/NEXT-PROTECTED-SIGNING-ACTION.md) binds 99 inputs, exact approved policy/precheck/tool/trust/incident bytes, actual cleanup and fresh native checks. The known noninteractive key refusal was not repeated. Authentic signature verification and fresh exact-version validator readbacks must pass before the separate guarded records prerequisite, original manifest and approved external proof consumer can run. No cleanup signature, manifest/proof writing, backup gate, non-dry final validation or later signatures was dispatched by this continuation at the recorded barrier.

Current read-only M1 preparation matched both live Redis/FalkorDB run IDs to the approved post-copy restart. The Administrator's current GET-only M2 investigation at **2026-10-14T15:32:00Z** enumerated all IAM policies/groups stably, found the sole approved writer policy with exact three permission sets/recovery-project scope and no group membership, and verified the exact current bucket policy's allowed writer actions with no delete/retention/legal-hold rights. The owner-only M2 v2 receipt SHA-256 is `08d587bb85da790b5bbb245eca259ec6ee15cf3d2ea1b27a952d707108dab32b`; encrypted raw readback and the first false local resource-syntax check/correction remain preserved. No IAM write/delete attempt occurred. Neither preparation is the later honest Administrator M1/M2 final-validation attestation; all eight required authentic signatures, immutable readbacks and final non-dry validation remain required.

The [separate unsigned continuation receipt](/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/evidence/epic-4/4-27/20261014t144239z-s427-accepted-oidc-continuation/verification.json) binds owner-only encrypted events, exact source archive, authentic approval, observed resume/freeze-end, provider/IAM read-only receipts and the current signing action. Earlier packets/receipts/archives, original 37 tools, frozen intent, original production Tasks & Acceptance, legacy baseline and bound retirement/procedure/maintenance bytes remain preserved. Concurrent unrelated deferred-work/spec-1-6 edits are retained as workspace activity, with private current snapshots and truthful digest drift; they are not consumed recovery inputs. Unchanged fixture/test suites were not rerun for this operational checkpoint; actual semantic/native gates, syntax, custody, archive and preservation checks supply the current evidence.

This completed recovery work supplies no accepted fresh backup gate, retirement plan/approval, independent native break-glass recovery, attempt/plan-bound signed console closure, 4.1 external-etcd/node recovery, upgrade, Rancher or Timesheets deployment/activation. **4.27 remains in-progress, 4.1 closed and Timesheets 3.6 open/FAIL.**


## Signed cleanup and concurrent unsigned records reconciled — 2026-10-15

At **2026-10-15T08:49:13Z**, this continuation independently authenticated the
unchanged original policy and cleanup signatures and freshly read their four
exact immutable provider versions with the validator credential. All hashes,
byte counts, AES256, COMPLIANCE and retention checks passed. Policy age was
76,105 seconds against 86,400; its earliest deadline remains
**2026-10-15T11:40:42Z (13:40:42 Europe/Paris)**. The maintenance window does not
extend freshness. No new scope/window/role approval is pending.

Separate concurrent custody `20261015t084001z-s427-signed-cleanup-continuation`
created the manifest at 08:45:16Z and three unsigned passing restore proofs at
08:46:19Z. Those stages were not dispatched by this continuation. Their actual
receipt/digest bindings, all 73 manifest local files, three proof results,
RPO/isolation/expiry and accepted OIDC-correction provenance independently
matched. Its manifest records 4,714 provider-version readbacks by that run;
this continuation freshly reread only the four policy/cleanup versions. The
failed original OIDC artifact and original 37 tools remain unchanged. Fresh
native reads preserve four source namespace UIDs, all 15 PVC/PV bindings and
CNPG identity/watch scope; isolated targets, their storage claim references
and temporary credential/seal copies are absent.

This run's new prerequisite command exited 1 without timeout at 08:46:02Z,
while the external records stage was progressing. Its exact stderr remains
sealed encrypted; no recipient decryption or particular original error is
claimed. No dependent stage was dispatched after that stop. A later offline
provider-disabled diagnosis refused the now-existing proof; that later error
does not establish the original failure. The subsequent authorized read-only
reconciliation passed and performed no remote write or record replay.

The immediate prerequisite is the Administrator's own signatures/publication
of the **existing manifest and three proofs**, using the verified
[guarded protected-terminal action](/home/administrator/hexalith-retirement-investigation-evidence/20261015t084001z-s427-signed-cleanup-continuation/NEXT-PROTECTED-SIGNING-ACTION.md)
(SHA-256 `a4cb7d9ce0ff2ccc51332e93bb4ab5525fc42a0417b2a20de0fd3b39d7873bfe`).
Its exact guard passed local-only checks with zero remote requests; its Bash
block passed syntax validation. Full terminal guard/signing was not invoked
and the known unlock refusal was not repeated. All four signatures, the gate
and final validation were absent at reconciliation. Authenticate actual
signatures and fresh immutable versions before any dependent gate; later gate
signing, non-dry validation and honest current M1/M2 remain required. Preserve
an expired attempt rather than changing timestamps or repeating completed
captures/restores/cleanup.

New owner-only custody `20261015t084153z-s427-signed-cleanup-resume` retains the
initial sources, stopped event, encrypted native diagnostics and distinct
read-only reconciliation. The [separate unsigned verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261015t084153z-s427-signed-cleanup-resume/verification.json)
records exact hashes and preservation checks without accepting fresh recovery.
Prior text and concurrent progress are preserved. No unchanged fixture or test
suite was rerun. Original retirement tasks remain pending: **4.27 in-progress,
4.1 closed and Timesheets 3.6 open/FAIL**. No retirement, node/etcd mutation,
upgrade, Rancher, Timesheets deployment/activation or Git staging/commit ran.


## Signed cleanup and prepared unsigned recovery proofs — 2026-10-15

The Administrator's cleanup signature verifies; independent validator readbacks match exact record/signature versions `1792053509510188` and `1792053509947219`. The prepared prerequisite passed, then the retained manifest and approved private-OIDC proof consumer ran sequentially. All 4,714 manifest versions were read back, and three unsigned restore proofs pass with exact policy/manifest/cleanup and accepted incident bindings. The original failed OIDC record is unchanged. No capture, restore, resume or cleanup was repeated.

The [current operator action](../../../../../eng/cluster-management/NEXT-OPERATOR-ACTION.md#authenticated-cleanup-and-prepared-unsigned-proofs--2026-10-15) identifies the concrete guarded Administrator manifest/proof signing action within existing exact approval. The policy age deadline is 2026-10-15T11:40:42Z. Gate creation/signing, non-dry validation, final M1/M2 and the remaining authentic immutable signature/readbacks are pending. The [new unsigned checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261015t084001z-s427-signed-cleanup-continuation/verification.json) preserves source/diagnostic/custody and local refusal/correction lineage. No production task or frozen intent is changed, and no fresh 4.0 or retirement acceptance is claimed. 4.27 stays in-progress, 4.1's operational gate closed and Timesheets 3.6 open/FAIL.


## Fresh signed 4.0 accepted; next recovery prerequisite prepared — 2026-10-15

Recovery `20261014t112353z` passed fresh signed acceptance at
**2026-10-15T11:27:34.340622Z**, valid only until
**2026-10-15T11:40:42Z (13:40:42 Paris)**. All eight original Administrator
signatures authenticate, and a separate validator independently reread all
**16 exact immutable record/signature versions**, matching bytes, hashes,
AES256 and COMPLIANCE retention. The actual non-dry validator completed at
11:12:03Z with **4,809/4,809 checks passing, zero failures/skips**, including
**4,714/4,714 manifest versions**. Actual M1 at 11:14:28Z matched both live
post-copy run IDs; M2 at 11:16:14Z confirmed the complete current writer
IAM/group and bucket-policy restrictions through GET-only evidence. The
Administrator's authentic final validation signature attests those manual
steps. Its record version is `1792063538323774`, signature version
`1792063538589066`; the signed validation SHA-256 is
`b269db6ab85f3a99d27560742921f0192d41925d9a3fe2bebd3adc95c6b234ae`.

The delegated manifest/three-proof signatures and eight uploads completed at
11:01:09Z; the temporary signing agent was stopped. The unchanged gate was
assembled once at 11:03:34Z and then signed by the Administrator in the
protected terminal, followed by the single non-dry validation and final owner
signature. No completed capture, restore or cleanup was repeated. The failed
original OIDC record, accepted distinct correction, all 37 original tools and
all 143 checksum-covered previous-checkpoint files remain unchanged. Earlier
pending receipts retain their dated meaning; this checkpoint resolves those
signing barriers. No repeat scope/window/role approval was requested.

After acceptance, the unchanged offline 4.1 preparer created a new private
packet `20261015t112841z-post-40-recovery-prerequisite`: 16 unsigned original
records, checksum manifest, exact read-back archive of 13 source files and a
separate acceptance/lineage supplement. Its own metadata-only/unvalidated
claims and closed gates were preserved. Preparation made **zero remote
requests** and expanded no operational authorization. The first missing
prerequisite is fresh production external-etcd recovery with a matching
isolated restore and encrypted off-node node/configuration recovery, plus
fresh independent private native/break-glass proof. The retained October 1
scripts hardcode stale paths and were not run. The dated upgrade targets
remain unvalidated. The new handoff binds concrete evidence requirements and
current interface gaps; no node/etcd capture, decryption, new native grant,
retirement, upgrade, Rancher or Timesheets operation was dispatched.

Freshness ends at the deadline above regardless of the maintenance window.
Preserve all completed evidence after expiry; no timestamp change or replay
of completed captures/restores/cleanup can extend this acceptance. **4.27
remains in-progress, 4.1's operational gate closed and Timesheets 3.6
open/FAIL**. Later retirement/console/native/recovery/health/execution,
release/provider/source/deployed-acceptance and default-deny gates remain.

[Unsigned audit of actual signed recovery](../../../../implementation-artifacts/evidence/epic-4/4-27/20261015t110948z-s427-signed-gate-final-validation/verification.json); [next offline prerequisite](/home/administrator/hexalith-upgrade-evidence/evidence/epic-4/4-1/20261015t112841z-post-40-recovery-prerequisite/NEXT-PREREQUISITE.md). Original production Tasks & Acceptance remain pending.


## Isolated offline recovery closeout — 2026-10-15

The [attempt-specific guarded procedure](../../../../../eng/kubernetes-upgrade/recovery-20261015t140709z/PROCEDURE.md) and its local-only
`readiness.py` / `test_readiness.py` complete this continuation's reviewable
offline preparation. Logical proposal/target stamp remains `20261015t140709z`,
with lineage `20261015t112841z-post-40-recovery-prerequisite`; the distinct
repository checkpoint is `20261015t143451z-s427-isolated-offline-closeout`. Full current VCS identity
is `55bee680e6901a45946dd8bf1e4a4060952bd7ea`, separate from the preserved legacy baseline.

The root's local audit authenticated the eight original 4.0 signatures and
preserved historical acceptance, but the earliest signed deadline remains
**2026-10-15T11:40:42Z**, basis `policy.preparedAt`. The actual isolated
readiness action at 14:38:15Z returned **exit 1**, `workload recovery expired or
future`, with that exact deadline, zero remote requests and authorization false.
Current provider freshness, new captures/restores and recovered access are not
claimed. No timestamp, historical receipt or failed OIDC record was replaced.

The focused isolated suite passed **19/19 tests**, no skips, including the
coherently rebound freshness case and a mutation that demonstrates omission of
non-approval record freshness is detected. It covers the declared zero-host-
mount isolation profile, retention duration from creation and both API results,
archive/plaintext digests, source/node and native-subject/binding/lineage
identity, event chronology, complete tool roles, custody and side-effect absence.
Metadata consistency remains untrusted and never authenticates or opens a gate.
The exact private bindings pin the public encryption recipient, all five
retained `jpiquot` UIDs, existing encrypted native client, source/tool hashes and
explicit unknowns. No live adapter or operational execution mode is supplied.

Unidentified concurrent edits affected the generic guard/tests/procedure and
shared packet. Those bytes and our earlier drafts/candidate snapshot remain
untouched and unaccepted; this implementation is isolated under
`eng/kubernetes-upgrade/recovery-20261015t140709z/`. New owner-only custody is
`/home/administrator/hexalith-retirement-investigation-evidence/20261015t140709z-s427-expired-recovery-preparation/closeout-20261015t143451z-4fbeb896`. Its actual local failed
rerun and reconstruction corrections, root review-diff paths and 162-file
historical-preservation snapshot are retained. The root independently reran
the final focused suite. Final checksum sealing awaits the root's final checks.

The [sanitized unsigned checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261015t143451z-s427-isolated-offline-closeout/verification.json) binds exact files and outcomes.
Uncovered actions remain fresh 4.0 prerequisite acceptance, exact 4.1 scope and
freshness policy, source snapshot/node capture, provider-prefix permissions,
recipient decryption/independent readback, qualified image-baked tools/stdin
delivery/extraction capacity, recovered authority lineage and 4.1 signing.
The original resolved Docker executable remains group-writable and blocked;
no concurrent staged copy is accepted and no tool repair or daemon call ran.
There was no production command, capture, restore, decryption, signature, new
grant, retirement, upgrade, Rancher, Timesheets deployment or Git staging/commit.
Unchanged broad tests/fixtures were not rerun. **4.27 remains in-progress, 4.1's
operational gate closed and Timesheets 3.6 open/FAIL**; all original production
tasks, later owner gates and default-deny controls remain pending/preserved.


## Timesheets reviewed offline prerequisite packet — 2026-10-15 14:43 UTC

Concurrent preparation and Timesheets checkpoint
`8f9b405c8de33ded25d018cf59194e5a578fa916` are reconciled. Platform HEAD
remains `55bee680e6901a45946dd8bf1e4a4060952bd7ea`. The [reviewed packet](../../../../../../../../hexalith-retirement-investigation-evidence/20261015t140709z-s427-expired-recovery-preparation/TIMESHEETS-REVIEWED-PACKET.md)
freezes exact procedure/guard/test bytes and a new offline binding revision,
without replacing original bindings, helpers or recovery evidence. Its binding
SHA-256 is `80bcbc6592e3c5918bf79b2b689c8d27bf53d9faa49d73e2dd1fda23dd9db08e`;
30 scoped local checksum entries match. This is unsigned offline preparation.

The frozen guard passed **26/26 tests in 1.142s**, zero skips, with matching
source hashes before/after. Its hash-checked `-I -S -B` launcher passes syntax
and refuses a synthetic Python startup hook. Actual readiness at
**14:41:10 UTC** exits **1** with the unchanged earliest expiry
**2026-10-15T11:40:42Z**, `operationalGate=closed` and zero remote requests.
Timesheets' existing launch-readiness lane passes **13/13 in 0.126s**. All 162
historical preservation files and eight signed original pairs still match at
14:43:26 UTC; historical validation/readbacks and the failed OIDC record remain
preserved. Earlier audit/test assertion failures and the concurrent 19-test /
14-failure intermediate fixture stop are retained, followed by the independent
passing frozen-source run. [Exact sanitized results](../../../../implementation-artifacts/evidence/epic-4/4-27/20261015t140709z-s427-expired-recovery-preparation/verification.json) bind these facts.

The next unresolved prerequisite is **separate exact authorization to prepare
fresh 4.0 policy/bundle and current source/tool/custody bindings**. No replacement
bundle is allocated. Review and cover those exact fresh bytes, then require
policy signature and immutable independent readback before capture, followed
by actual current recovery/restore/resume/cleanup, signed records/readbacks,
gate, non-dry validation and honest final Administrator M1/M2 acceptance.
The old RID approval and completed four-record delegation cannot cover that
replacement. Fresh accepted 4.0 precedes separately covered 4.1 external-etcd /
node/configuration recovery and independent recovered-native/SSH/break-glass
use. Current unknown identities, image/adapter/capacity qualification,
policy/IAM, recipient access and signing remain blocked; protected unlock is
supplied only in its private terminal at the actual prerequisite.

Preserve existing destination/principal/key, scope and incident decisions,
roles and October 7–31 window within their exact limits. Retirement, upgrades
and deployment retain separate exact approvals. No capture, restore,
decryption, infrastructure mutation, signing, publication, Git staging/commit/
push or dependency update ran. Original production tasks stay pending:
**4.27 in progress, 4.1 operational gate closed, Timesheets 3.6 in progress and
release FAIL**. The offline checklist can complete without accepting retirement.


## Current prerequisite reconciliation — 2026-10-22

The [current operator handoff](../../../../../eng/cluster-management/NEXT-OPERATOR-ACTION.md#current-prerequisite-reconciliation--2026-10-22)
reconciles later unsigned RID `20261017t143202z`, expired at the unchanged
**2026-10-18T14:32:02Z** ceiling, the disclosed three-file source-binding drift
and October 17's owner documentary self-review direction. Earlier absence/
reviewer summaries remain dated history. Current source/authority/custody,
provider/readback and qualified capture/restore/cleanup adapter facts still
precede an exact operational bundle and approval, then fresh accepted signed
4.0 recovery. No live recovery action is ready for final approval. The
[unsigned local reconciliation receipt](../../../../implementation-artifacts/evidence/epic-4/4-27/20261022t195505z-s427-prerequisite-reconciliation/verification.json)
binds checked hashes, expiry and preservation under HEAD
`dcb01b1bcbcfe678781674841697de383f25165d`. No operational command, old helper,
unchanged suite, new recovery allocation or timestamp change occurred. Original
production acceptance remains pending: **4.27 in-progress, 4.1 closed and
Timesheets 3.6 open/FAIL**.

## Current source and recovery adapter preparation — 2026-10-23

The [new preparation receipt](../../../../implementation-artifacts/evidence/epic-4/4-27/20261023t085529z-s427-recovery-command-preparation/README.md)
and [current handoff](../../../../../eng/cluster-management/NEXT-OPERATOR-ACTION.md#current-source-and-recovery-adapter-preparation--2026-10-23)
bind new read-only source/provider observations separately from offline adapter
tests. The private technical review bundle names exact available tools/inputs,
proposed isolated targets, effects/stops and guarded resume/cleanup procedures.
Added source storage has explicit coverage treatment; historical completeness
and old operational approval are not inherited. Missing system drivers and
actual runtime qualifications remain explicit closed prerequisites. No fresh
recovery RID/policy, signature, upload, capture, quiescence, restore, permission
change, retirement, upgrade or deployment was produced. Original production
acceptance remains pending; **4.27 in-progress, 4.1 closed, Timesheets 3.6
open/FAIL**. The historical frozen intent and checked original evidence/bound
execution bytes remain preserved.


## Recovery command bundle checkpoint — 2026-10-23

Telemetry PostgreSQL is explicitly included in the owner's recovery proposal.
The [verified preparation receipt](../../../../implementation-artifacts/evidence/epic-4/4-27/20261023t085529z-s427-recovery-command-preparation/verification.json)
binds the private revision-3 technical bundle, exact available tools/inputs,
94 common and 70 PostgreSQL offline tests, bounded local SQL checks and the
limited preservation audit. Current source volume bindings are resolved in
private custody. Offline consistency remains separate from actual qualification.

This is technical review material with explicit missing executable integration;
no operational approval is requested. Complete native/credential/readback/
signature-scope and system/target/proof-consumer drivers, then rebind a separately
covered fresh attempt before exact operational approval. Actual authenticated
policy/signature immutable readbacks precede capture; actual recovery, source
resume, target cleanup and signed/non-dry/manual acceptance precede later gates.
No prohibited source/provider operation or fresh recovery RID/policy occurred.
Story 4.27 remains in-progress, 4.1 closed and Timesheets 3.6 open/FAIL. Historical
expiry, signed originals, frozen intent and checked bound bytes are preserved.


Final selected bundle: revision 4, as bound by the sanitized verification receipt.
The revision 3 checksum packet remains unchanged. Its first verifier refused the
host's root-owned multicall env hardlink; revision 4 corrects only that runtime
inventory check, with private/tool single-link checks retained. Actual positive,
wrong-anchor and fabricated-qualification checks pass. Adapter/input bytes and
all 164 offline unit results are unchanged. No source/provider action followed.


## Authenticated execution boundary implementation — 2026-10-23

The [execution-boundary interface and fixture handoff](../../../../../eng/recovery-preparation/RECOVERY-EXECUTION-BOUNDARY.md) and
[separate implementation verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261023-recovery-execution-boundary/verification.json) record the new dormant native
execution, independent immutable-readback and original-buffer policy
authentication drivers. The new suites pass 37 offline cases: all four runner
operations compose with inert transports and distinct cluster/principal
bindings; real local processes exercise sealed fd 3, partial/stalled I/O,
bounded cancellation, and a pre-existing public OpenSSH signature verifies
without key generation or signing. The unchanged common/telemetry suites pass
all 164 cases (94 + 70); no skips or external test requests occurred.

These results qualify the documented fixtures only. Concrete independent
provider transport, actual credential/authority and runtime qualification,
store/system and isolated-target drivers, proof-consumer integration and actual
recovery/resume/cleanup acceptance remain prerequisites. Public activation
stays disabled; no credentials or production endpoints were accessed and no
recovery, infrastructure, signing or upload action occurred. The historical
prefixes, revision-4 packet, signed originals, frozen intent and retained scoped
decisions remain preserved; new evidence is bound separately. **4.27 remains
in-progress, 4.1 closed and Timesheets 3.6 open/FAIL.**

Parent verification found and corrected child credential delivery when the parent already owns fd 3. The final new suite has 38 cases; the occupied-descriptor regression also verifies the parent descriptor and its flags remain unchanged. Earlier 37-case results remain the initial implementation checkpoint.


## Reviewed execution-boundary correction — 2026-10-23

The [separate corrected-source verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261023-recovery-execution-boundary/review-1/verification.json) records 61 new driver cases and all 164 unchanged adapter cases passing (225 total, no skips). The initial 38-case packet remains byte-preserved as historical fixture evidence. The corrected boundary atomically owns each exchange, requires completed authentication, rechecks drain/fence freshness at dispatch, poisons cancellation and verifies time after final scans and cleanup. Process fixtures cover closed standard descriptors, credential fd 3, signal-before-reap ownership, independent cleanup and construction failures; wire/envelope tests check exact native mutation preconditions and original synthetic credentials.

These are offline fixtures only. Public live activation remains disabled. No actual credential, source/provider operation, signature generation or new recovery RID/policy was used. Concrete provider/system/target/proof-consumer integration and actual authority/runtime/recovery qualification remain open. Original signed material, revision-4 packet, approved frozen intent, measured historical files and prior handoff prefixes remain preserved. **4.27 remains in-progress, 4.1 closed and Timesheets 3.6 open/FAIL.**


## Final offline execution-boundary verification — 2026-10-23

The [final patched-source receipt](../../../../implementation-artifacts/evidence/epic-4/4-27/20261023-recovery-execution-boundary/review-1/final/verification.json) binds 233 passing tests (69 driver cases plus 164 unchanged adapter cases), no skips, and positive detection of in-memory wrong-bearer/empty-CA regressions. Both earlier candidate packets retain their original bytes and meaning. Immutable request dispatch, independently checked input bytes, local request/policy budgets, credential/CA wire assertions, cancellation ownership and cleanup regressions are verified offline.

The approved offline continuation is complete. Public activation stays disabled. Concrete independent provider transport, applicable native credential delivery, full system/target/proof-consumer integration and actual authority/runtime/recovery qualification remain open; non-daemonizing tools require separate qualification. No actual credential, production/provider request, signing, upload, recovery, retirement, upgrade or deployment occurred. Original Story 4.27 and sprint remain **in-progress**; 4.1 stays **closed** and Timesheets 3.6 **open/FAIL**.

## Independent immutable-provider transport implementation — 2026-10-23

The [new scoped spec](../../../archive-v6/spec-4-27-independent-immutable-provider-transport.md),
[provider interface handoff](../../../../../eng/recovery-preparation/RECOVERY-EXECUTION-BOUNDARY.md#independent-s3-transport-implementation--2026-10-23)
and [separate verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261023-immutable-provider-transport/verification.json)
record the next offline prerequisite: implemented `S3ImmutableProvider` behind
`ImmutableProvider.open_exact`. Retained evidence resolves the Scaleway S3
protocol, exact-version object/retention GETs and separate validator credentials.
The implementation pins endpoint, CA, region and credential identity/custody;
checks `AES256`, `COMPLIANCE`, both retention representations, streamed length
and SHA-256; and enforces bounded framing, absolute deadlines and owned cleanup.

All 32 focused inert-transport/synthetic-credential cases pass, including wrong
versions, metadata drift, truncated/oversized responses, timeout/cleanup failures
and composition with `ImmutableReadbackDriver` and all four boundary operations.
The provider remains dormant without an injected connector. Fixture success
continues to carry null operational qualification and recovery acceptance.

Remaining work includes actual credential/IAM/authority and connector/runtime
qualification; applicable native credential delivery; system/store, isolated
target and proof-consumer integrations; fresh exact attempt/policy/tool bindings;
and actual recovery/resume/cleanup and signed/non-dry/manual acceptance under
separate operational scope. No actual credentials/production endpoints,
recovery-attempt allocation, recovery-document signing, upload or recovery
operation occurred. Prior evidence, original handoff prefixes, revision 4 and
unrelated workspace changes remain preserved. **Story 4.27 stays in-progress,
4.1 closed, Timesheets 3.6 open/FAIL; public activation and operational gates
remain closed.**


## Reviewed immutable-provider verification — 2026-10-23

The [corrected-source verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261023-immutable-provider-transport/review-1/verification.json) records **275 passing tests, zero
skips**: 42 provider cases and 233 existing readback/boundary/authentication/
common/telemetry cases. Full command transcripts and source hashes are retained.
The initial 265-test candidate packet and both exact candidate source snapshots
remain separate and unchanged.

Review corrections cover dispatch binding after callbacks and inherited S3
providers, persistent stream ownership through cancellation and handoff,
standalone retention expiry/deadline clamping, exact TLS trust-anchor bytes,
large streamed objects and hostile second responses. An in-memory wrong-CA
substitution is now positively detected. All retained review items were resolved;
no work was deferred by this review. Remaining live credential/authority/runtime,
system/target/proof-consumer and actual recovery integrations stay as listed
above. Public activation remains disabled; **4.27 stays in-progress, 4.1 closed,
and Timesheets 3.6 open/FAIL**.


## Native client-certificate delivery — 2026-10-23

The [separate corrected-source verification](../../../../implementation-artifacts/evidence/epic-4/4-27/native-client-certificate-delivery/verification.json) records 297
passing offline tests, zero skips, including 21 focused certificate cases.
The explicitly selected, custody-bound `client-certificate` profile now loads
its exact PEM certificate/key envelope through sealed memory descriptors and
omits Authorization. The default bearer profile preserves its wire behavior.
Real socket-free mutual TLS checks exact source/target client identities and
rejects no-op/wrong-certificate loaders. All four plan fixtures retain distinct
cluster audiences, native requests and semantic guards; deadlines, cancellation,
descriptor preservation and independent cleanup are covered. The parent audit's
interruption-at-first-cleanup-line ownership gap is corrected and regressed.
First-candidate transcripts remain separate from current-source evidence.

Actual credential/custody/IAM/authority and client identity qualification,
live connector/TLS/runtime qualification and activation, complete store/system
and isolated-target orchestration including telemetry PostgreSQL, proof-consumer
integration, fresh exact attempt/policy/tool bindings, and actual recovery,
resume/cleanup plus signed/non-dry/manual acceptance remain pending. Synthetic
fixtures confer no authority. No actual credentials/configuration/endpoints,
recovery-attempt allocation, operational certificate issuance, recovery-document
signing, upload, recovery or infrastructure mutation occurred. Public activation
and operational gates remain closed. Historical evidence, earlier handoff
prefixes, revision 4, signed originals and frozen intent remain preserved;
**4.27 stays in-progress, 4.1 closed and Timesheets 3.6 open/FAIL**.


## Reviewed native client-certificate ownership — 2026-10-23

The [review-1 corrected-source verification](../../../../implementation-artifacts/evidence/epic-4/4-27/native-client-certificate-delivery/review-1/verification.json) records **305 passing tests, zero skips**: 29 certificate cases
and the 276 existing boundary/readback/authentication/S3/common/telemetry cases.
The initial 297-test packet, four exact candidate snapshots, first-candidate
transcripts and original spec receipt remain unchanged historical evidence.
The original spec receipt hash is reproducible from its retained
`spec-implementation-checkpoint.md`; the new packet binds the reviewed state
separately and retains the exact original parent probe invocation as an archive.

Certificate inputs now register persistent owners inside allocation, before
returning to installation. Registration itself retains ownership across entry,
append and constructor-return interruptions. C-level descriptor close state
prevents a completed close from retrying a reused descriptor number. Shared
failure state preserves an original loading interrupt through a later cleanup
transition interrupt, while the remaining owners receive cleanup attempts.
Independent parent probes and direct regressions verify these boundaries.

Real socket-free mutual TLS also covers traditional RSA and EC keys, a valid
intermediate certificate chain, and an isolated count-limit refusal below the
byte limits. Valid CRLF and missing-terminal-newline PEM forms retain their
original installed bytes. The isolated fd 3 fixture explicitly checks its
precondition, sentinel bytes and descriptor/status flags. All prior exact peer
DER/CA, no-op/wrong-loader, four-plan, native-wire/precondition, bearer, semantic
stop and null-qualification checks remain passing.

Actual credential/custody/IAM/authority and client identity qualification,
live connector/TLS/runtime qualification and activation, complete store/system
and isolated-target orchestration including telemetry PostgreSQL, proof-consumer
integration, fresh exact attempt/policy/tool bindings, and actual recovery,
resume/cleanup plus signed/non-dry/manual acceptance remain pending. Synthetic
fixtures confer no authority. No actual credentials/configuration/endpoints,
recovery-attempt allocation, operational certificate issuance, recovery-document
signing, upload, recovery or infrastructure mutation occurred. Public activation
and operational gates remain closed; **4.27 stays in-progress, 4.1 closed and
Timesheets 3.6 open/FAIL**. Earlier handoff prefixes and evidence are preserved.


## Review-2 native certificate allocation and cleanup — 2026-10-24

The [review-2 content-bound verification](../../../../implementation-artifacts/evidence/epic-4/4-27/native-client-certificate-delivery/review-2/verification.json) records **315 passing
tests, zero skips**: 39 certificate cases and the 276 existing boundary/readback/
authentication/S3/common/telemetry cases. All 305 review-1 tests and every one of
the 24 registration subcases remain covered. Both historical candidate packets,
source snapshots, logs and spec receipt checkpoints retain their original bytes.

Each custody-backed allocator now registers a unique process-local memory-file
identity before the raw memfd syscall. Recovery of an interrupted syscall result
matches that exact memory-file identity, including its pinned inode once known;
closed owners from an earlier allocation cannot suppress a new allocation that
reuses their descriptor number. Stateful close ownership prevents re-closing a
released raw number. Direct opcode regressions cover memfd and duplicate results
before assignment for both certificate/key inputs, while unrelated, similarly
named and reused descriptors remain open and unchanged. Legacy raw allocator
callers retain their compatibility behavior without inheriting this custody
qualification.

The whole native exchange retains stream/error custody through final cleanup.
The original interruption survives a second interruption during initial error
recording, inner cleanup or the guarded outer fallback. Direct real-MemoryBIO
regressions also interrupt both stream-close entries with an open peer and an
owned memory input. Independent release attempts complete before any success;
the tested guarantee covers these two-interrupt patterns, not indefinitely
repeated asynchronous exceptions. New regressions reach custody-backed duplicate,
write, chmod and seal failures, isolate material/count bounds with no loader
dispatch, and reject empty/mismatched fixture collections instead of defaulting
or truncating them.

The executable receipt checker verifies recorded source, snapshot, log and spec
checkpoint hashes by content, without requiring a particular Git HEAD or index.
Its isolated self-test proves that matching changes to working source and its
snapshot still fail the receipt's source hash. The prior review-1 preservation
checker is unchanged: it deliberately requires the preparation HEAD and an
unchanged index, so it is a historical precommit check, not a later content-only
receipt verifier. Python patch/interpreter identity, OpenSSL and OS/release/
architecture are recorded without hostnames. Unrelated concurrent Story 2.3,
deferred-ledger and submodule edits are outside this scoped implementation and
were preserved.

Actual credential/custody/IAM/authority and client identity qualification,
live connector/TLS/runtime qualification and activation, complete store/system
and isolated-target orchestration including telemetry PostgreSQL, proof-consumer
integration, fresh exact attempt/policy/tool bindings, and actual recovery,
resume/cleanup plus signed/non-dry/manual acceptance remain pending. Synthetic
fixtures confer no authority. No actual credentials/configuration/endpoints,
recovery-attempt allocation, operational certificate issuance, recovery-document
signing, upload, recovery or infrastructure mutation occurred. Public activation
and operational gates remain closed; **4.27 stays in-progress, 4.1 closed and
Timesheets 3.6 open/FAIL**. Earlier handoff prefixes and evidence are preserved.


## Review-3 native certificate handoffs and bounded release — 2026-10-24

The [review-3 content-bound verification](../../../../implementation-artifacts/evidence/epic-4/4-27/native-client-certificate-delivery/review-3/verification.json) records **325 passing tests,
zero skips**: 49 certificate cases plus the existing 276 boundary/readback/
authentication/S3/common/telemetry cases. All 315 review-2 behaviors, the 39 prior
focused test names and all 24 registration subcases remain. Historical packets,
including the review-2 checker and original adverse parent probes, are preserved.
The original baseline and shared-workspace history remain unchanged.

Native exchange now requires an explicitly supplied private owned connector.
Trusted connectors register a resource-free stream placeholder in shared custody
before constructor acquisition; prepared inert streams already have a shared
owner before transfer. Raw resource-returning callbacks refuse before credential
or context work. Safe partial construction and idempotent release are part of
that private contract; real descriptor release state must be C-owned. Two close
interruptions before release still receive an independent third attempt. Current
exchange cancellation survives secondary recording/cleanup errors, while an
already handled caller interruption cannot replace it. A completed C-level close
never retries a reused unrelated descriptor. Fixture-owned cleanup also closes
preallocated streams on invalid profile or CA refusal.

Memory allocation registers its placeholder before reserving C-owned recovery
scans and before creating a memory file. Recovery rechecks the expected allocator
identity at descriptor adoption and needs no new directory descriptor after raw
allocation. Isolated child tests exercise reservation failure and memfd/duplicate
raw-result transitions at the actual last descriptor slot, restore the child's
RLIMIT_NOFILE and preserve unrelated descriptor bytes/flags. This qualifies the
tested bounded process-local protocol; arbitrary hostile descriptor-table
mutation, unsupported/non-idempotent third-party closers, indefinitely repeated
interruptions, kernel stalls and actual connector/runtime remain unqualified.

The new checker binds sources/snapshots/logs and historical spec checkpoints by
content, then parses actual unittest totals/skips/outcomes. Isolated coherent
source/snapshot and count/skip/outcome metadata controls fail independently.
Historical spec checkpoints remain separate from later workflow status/triage
edits; frozen human intent is still compared exactly. The unsigned packet confers
no external authenticity or operational authority. Runtime/interpreter/OpenSSL
and OS/release/architecture are recorded without hostnames. Unrelated concurrent
Story 2.3/2.4, deferred-ledger, sprint-workflow and submodule edits are excluded.

Actual credential/custody/IAM/authority and client identity qualification,
live connector/TLS/runtime qualification and activation, complete store/system
and isolated-target orchestration including telemetry PostgreSQL, proof-consumer
integration, fresh exact attempt/policy/tool bindings, and actual recovery,
resume/cleanup plus signed/non-dry/manual acceptance remain pending. Synthetic
fixtures confer no authority. No actual credentials/configuration/endpoints,
recovery-attempt allocation, operational certificate issuance, recovery-document
signing, upload, recovery or infrastructure mutation occurred. Public activation
and operational gates remain closed; **4.27 stays in-progress, 4.1 closed and
Timesheets 3.6 open/FAIL**. Earlier handoff prefixes and evidence are preserved.


## Review-4 native certificate lifetime and evidence controls — 2026-10-24

The [review-4 content-bound verification](../../../../implementation-artifacts/evidence/epic-4/4-27/native-client-certificate-delivery/review-4/verification.json) records **331 passing tests,
zero skips**: 55 certificate cases plus the existing 276 boundary/readback/
authentication/S3/common/telemetry cases. All 325 review-3 behaviors, all 49 prior
focused names and the 24 registration subcases remain. Every earlier packet,
including the review-3 checker and original adverse trace results, is preserved.
The original baseline and full current preparation HEAD are recorded separately.

The native lifetime guard starts before custody initialization and retains the
prepared stream through constructor entry, partial initialization and return.
Three independent idempotent cleanup passes protect their invocation handoffs
and active stream/input cleanup through the tested finite cancellation patterns.
Direct controls cover two cleanup-invocation interruptions, a lost raw syscall
result followed by scan/registration interruption, and a trusted constructor
failing after acquiring a C-owned descriptor. Caller exception history neither
replaces current cancellation nor turns a successful exchange into refusal.
Acquire must return None and produce a supported owned stream before dispatch;
protocol violations release every known prepared/current stream. The cleanup
identity check uses an explicit bounded loop instead of a generator.

Linear bounded PEM framing accepts TLS-valid compact base64 and leading blank
lines, preserving original installed bytes. Real SSLContext loading and exact
MemoryBIO peer/CA/wire checks remain, along with malformed/encrypted/mismatched
material refusals and separate envelope/material/count limits. Current sweeps
cover 299 line targets, 2,309 opcode targets and 81 secondary-cancellation targets:
no leaks, swallowed cancellations or unraisable exceptions. Five secondary
terminal-propagation sites are classified separately only after descriptor and
peer release is verified; a new external interrupt there has no signal-atomic
primary-return guarantee. Arbitrary hostile descriptor mutation, unsupported
closers, indefinitely repeated interruptions and kernel stalls remain unqualified.

The new checker requires all seven named suites and their exact pinned command
mapping, while keeping counts as recorded data. It rejects non-passing summaries.
Its isolated self-test runs actual unittest failure, skip, expected-failure and
unexpected-success transcripts with the same bound count and unchanged success
claims, updates all referencing hashes coherently, and requires refusal. Coherent
suite omission, command drift, source/snapshot drift and metadata drift also
refuse. Historical checkers/receipts stay unchanged; the unsigned packet supplies
reproducibility only, with no external authenticity or operational authority.

Actual credential/custody/IAM/authority and client identity qualification,
live connector/TLS/runtime qualification and activation, complete store/system
and isolated-target orchestration including telemetry PostgreSQL, proof-consumer
integration, fresh exact attempt/policy/tool bindings, and actual recovery,
resume/cleanup plus signed/non-dry/manual acceptance remain pending. Synthetic
fixtures confer no authority. No actual credentials/configuration/endpoints,
recovery-attempt allocation, operational certificate issuance, recovery-document
signing, upload, recovery or infrastructure mutation occurred. Public activation
and operational gates remain closed; **4.27 stays in-progress, 4.1 closed and
Timesheets 3.6 open/FAIL**. Earlier handoff prefixes and evidence are preserved;
unrelated Story 2.3/2.4, deferred-ledger, sprint-workflow and submodule work is
excluded. This offline pass performed no staging, commit, push or operational helper replay.

Shared-workspace provenance: preparation HEAD remains
`56c783bcd005e3ce0c728dc72e440a696a91d034`; a concurrent operation recorded
`b2ff52312b01db65aef3e8b60fb56681ae97d70a` (`fix: story 4.27`) during this pass.
That history is preserved and the observed current HEAD is separately bound in
`review-4/current-head.txt`; this pass performed no Git staging/commit/push.


## Review-5 native certificate entry and reproducibility — 2026-10-24

The [review-5 content-bound verification](../../../../implementation-artifacts/evidence/epic-4/4-27/native-client-certificate-delivery/review-5/verification.json) records **335 passing tests,
zero skips**: 59 certificate cases plus the existing 276 boundary/readback/
authentication/S3/common/telemetry cases. All 331 review-4 behaviors, all 55
focused names and the 24 registration subcases remain. Earlier packets and
handoff prefixes are preserved; the original parent probes and complete
pre-correction independent run remain separate historical adverse evidence.

Exchange cleanup now starts at its first protected body transition, before
placeholder allocation and guard invocation/entry. Independent cleanup retains
prepared C-owned streams even when custody metadata is unavailable. Exact
current-call traceback provenance selects the loading interruption without
following stale saved exception history; re-raising the active caller's same
exception object is also a current failure. Direct no-dispatch regressions
check exact descriptor/flag preservation and C-owned release. Real socket-free
mutual TLS capped at TLS 1.2 verifies both negotiated versions, the original
client identity and exact native PATCH headers/body; default negotiation stays
covered.

Current finite sweeps pass 307 line, 2,369 opcode, 93 secondary-line and 32
prepared-entry targets, with no leaks, swallowed cancellations or unraisable
exceptions. One final cleanup-invocation target is separately classified only
after descriptor and peer release is verified. A new external cancellation
after completed release has no signal-atomic primary-return guarantee. Arbitrary
hostile descriptor mutation, unsupported/non-idempotent closers, indefinitely
repeated interruptions, kernel stalls and actual runtime remain unqualified.

The new receipt checker parses all bound sweep outcomes and reconciles counts,
terminal release/propagation and verified flags with the receipt. Independently
defined complete dependency-source and supporting-packet inventories prevent
empty/omitted inventory acceptance. Verbose executed test identities must equal
each required suite's source inventory, with no repeats. Isolated controls
coherently rebind adverse sweep bytes/hashes, count/terminal mismatches, omitted
dependency drift and same-count plain-OK unrelated/repeated transcripts and
require refusal. Real FAILED/skipped/expected-failure/unexpected-success controls
retain the expected test identities, keeping the hardcoded-parser mutation
control independent. Historical checkers/receipts remain unchanged; this unsigned
packet supplies reproducibility, not external authenticity or authority. Runtime,
source snapshots, spec checkpoints and current full HEAD are separately bound.

Actual credential/custody/IAM/authority and client identity qualification,
live connector/TLS/runtime qualification and activation, complete store/system
and isolated-target orchestration including telemetry PostgreSQL, proof-consumer
integration, fresh exact attempt/policy/tool bindings, and actual recovery,
resume/cleanup plus signed/non-dry/manual acceptance remain pending. Synthetic
fixtures confer no authority. No actual credentials/configuration/endpoints,
recovery-attempt allocation, operational certificate issuance, recovery-document
signing, upload, recovery or infrastructure mutation occurred. Public activation
and operational gates remain closed; **4.27 stays in-progress, 4.1 closed and
Timesheets 3.6 open/FAIL**. Unrelated concurrent work is preserved and excluded.
This pass performed no staging, commit, push or operational helper replay.


## Final native-certificate prerequisite verification — 2026-10-24

[Independent final verification](../../../../implementation-artifacts/evidence/epic-4/4-27/native-client-certificate-final-verification-20261024/verification.json).

Independent final verification records **336 passing tests, zero skips** (60
certificate plus 276 retained boundary/readback/authentication/S3/common/telemetry
cases). All 335 prior positive behaviors and the 24 registration subcases remain.
The invalid-method postcondition now uses an explicit bounded loop; its new
regression rejects the old generator in an isolated in-memory mutation control.
Descriptor snapshots include identity, descriptor flags and file status flags.

Current finite sweeps pass **307 line, 2,341 opcode, 93 secondary and 32
prepared-entry targets**, with zero findings/unraisable exceptions and one
external cancellation classified only after verified release. The checker
requires all five exact verification commands and independently pins 215
preserved historical files. The complete 335-test candidate and original adverse
probes remain separate and unchanged. Replay instructions use a fresh recorder
copy so bound evidence is preserved. Three unrelated concurrent Story 2.5
lifecycle findings are recorded separately in the deferred-work ledger.

This completes the offline native-certificate prerequisite only. Actual
credential/authority/runtime, system/target/proof-consumer integration and
recovery qualification remain pending. Public activation stays disabled;
**4.27 remains in-progress, 4.1 closed and Timesheets 3.6 open/FAIL**. No actual
credentials/configuration/endpoints, operational helper replay, recovery
allocation/signing/upload/recovery or infrastructure mutation occurred. The
scoped no-staging/commit/push instruction is retained.

## Authorized operational resume — 2026-10-31

The Administrator requests resuming and completing KubeSphere retirement while
preserving workloads and data. For this run the Administrator explicitly
authorizes remote checks and the gated live operations required by this story,
overriding the build workflow's local-only/no-remote restriction. Earlier
offline-only continuation boundaries do not prohibit this run's authorized work.

Refresh required backup and restore evidence, validate every prerequisite, and
complete retirement and private native-access verification. Use existing
approvals where their exact scope and validity still apply; request only missing
required decisions. This direction supplies no fabricated signature, expired
proof renewal or exact resource/attempt approval. Keep Story 4.1's upgrade gate
closed until all prerequisites pass. Report measured evidence and any remaining
blockers; preserve historical records and unrelated workspace changes. No Git
staging, commit or push is requested. At entry the sole unrelated untracked file
is `../../epic-test-modules-against-real-services-locally-and-in-ci/tickets/story-run-ci-integration-on-disposable-runners-with-guaranteed-cleanup-plan.md`
under this implementation-artifacts directory.


## Current guarded recovery packet — 2026-11-01

The explicit operational resume was reconciled with the preserved October 31
coordination pause and accepted amendments. The scheduling end is
**2026-11-02T23:00:00Z**; this exact attempt remains bounded earlier at
**2026-11-01T23:00:00Z**, inside the unchanged measured native/TLS horizon.
No signed proof or certificate freshness was extended. Existing RID
`20261031t175250z` and earlier evidence are retained; no replacement RID was
allocated by this continuation.

The [current unsigned preparation verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t000316z-s427-current-recovery-packet/verification.json) binds a concrete
[owner approval procedure](/home/administrator/hexalith-recovery-evidence/4-0/20261031t175250z/CURRENT-RECOVERY-APPROVAL.md) and
[protected-terminal signing action](/home/administrator/hexalith-recovery-evidence/4-0/20261031t175250z/NEXT-PROTECTED-SIGNING-ACTION.md).
Exact unsigned policy SHA-256: `bb5c1e4d86dffe48a4379cac4cc81c49210b38fe897250e6d6cd450c97291a51`.
The strict exact-byte local guard passes with zero remote requests and a closed
operational gate. The policy binds all 52 ordered steps, current source/target
proposals, tools, private SDK, original trust/custody and explicit native profile.

The corrected PostgreSQL v13 synthetic rehearsal passed actual snapshot capture,
decryption, empty-target restore, full canary comparison, creation-fence checks
and exact target namespace/PV/node-path cleanup; aggregate owned fixture cleanup
passed. Its scoped summary is `passed-limited`, without production data or
credentials. The v12 target crash/failure and cleanup remain immutable. The
parent independently passed all 93 changed-repository tests; the final current
caller suite passed 42 cases including 16 pre-dispatch CLI subcases. Actual
workflow-descendant cleanup now retains the leader until group death is observed;
the parent's immediate-state regressions passed. The private single-link SDK's
byte identity and actual three-call validator readback passed. Initial unsigned
candidate/schema/custody/manifest-order refusals and all superseded bytes remain
preserved. These are preparation/qualification outcomes, not whole-source
recovery acceptance.

Current known-source checks used 27 bounded native GETs, 19 destination reads
and three SDK validator reads, preserving protected identities/bindings/readiness
with encrypted raw custody and local readback. No production capture, pause,
restore, provider PUT, signature, retirement or upgrade ran.

**Next actual owner inputs:** review and approve the exact new policy/native/
interruption/custody/stop/resume scope, then sign/publish its original in the
protected terminal. Authenticate its exact immutable policy/signature readbacks
before capture. A separate actual current-RID C3 freeze announcement is required
before the final Memories pre/census/pause; an old reply or policy signature
supplies no such fact. Later authentic original signatures, non-dry validation
and honest current M1/M2 remain required. No repeat destination/key/role/channel
selection or second documentary reviewer is needed. Fresh accepted 4.0, actual
native/etcd/node recovery and separate exact retirement plan/approval/arm still
precede retirement. **4.27 stays in-progress, 4.1's upgrade gate closed and
Timesheets 3.6 open/FAIL**; original production tasks and frozen intent remain
unchanged.


## Current freeze acknowledgement — 2026-11-01

The Administrator replied **“Freeze announced for this run”** in response to the
current request to notify Memories API/operator callers and freeze operator-token
issuance. The owner-only announcement is bound to RID `20261031t175250z` and
policy SHA-256 `bb5c1e4d86dffe48a4379cac4cc81c49210b38fe897250e6d6cd450c97291a51`; the policy bytes are unchanged.

The [new acknowledgement checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t063953z-s427-current-freeze-acknowledgement/verification.json) records the actual message
provenance and the local guard's `currentC3AnnouncementSupplied=true`. This is an
unsigned owner statement, not an original policy signature or recovery acceptance.
The original policy signature and publication ledger are still absent. No remote
request, capture, pause, restore, publication or signing was performed.

The next actual owner action remains the [protected policy signing action](../../../../../../../../hexalith-recovery-evidence/4-0/20261031t175250z/NEXT-PROTECTED-SIGNING-ACTION.md).
The current C3 acknowledgement needs no repeat confirmation. Fresh authenticated
policy/signature readbacks still precede capture; all later signatures, manual
acceptance and exact retirement approval remain required. Story 4.27 remains
in-progress and the 4.1 upgrade gate remains closed.


## Authenticated policy continuation after protected signing — 2026-11-01

The Administrator replied **“done”** after the exact protected-terminal action.
The [new original-signature/readback checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t120715z-s427-authenticated-policy-continuation/verification.json) records independent
verification of policy `bb5c1e4d86dffe48a4379cac4cc81c49210b38fe897250e6d6cd450c97291a51`, its original Administrator SSH signature, both
actual immutable object versions with the distinct validator credential, current
code/trust/node bindings and the current RID C3 announcement. There are no prior
production step intents. This resolves the initial policy-signing/C3 barriers;
actual whole-source recovery remains unaccepted and no all-record signing
delegation is inferred. The exact attempt ends `2026-11-01T23:00:00Z`.

Resume the [exact reviewed 52-step procedure](../../../../../../../../hexalith-recovery-evidence/4-0/20261031t175250z/CURRENT-RECOVERY-APPROVAL.md) sequentially through
`tools-complete-v3/recovery_step.py`, beginning with the first unexecuted step.
Refresh actual source identity/configuration/health, grants, capacity and time
budget at the named gates; current policy authentication/readbacks precede every
dependent operation. Never replay an existing passed, failed or uncertain intent.
Stop on any nonzero, false or unobserved semantic result and retain encrypted raw
diagnostics. Use only the exact policy's conditional intact-source failure branch
when every stated ownership/content/semantic condition actually passes; an
unknown or changed source remains under the Administrator's incident decision.

After successful Memories recovery and clean drain recheck, resume the intact
source and intake immediately before waiting for later signatures. At each later
authentic original-record signing prerequisite, prepare the actual unsigned
record and exact protected-terminal action; preserve scope approval and request
only the missing real signature. Do not fabricate signatures or sign on the
Administrator's behalf. Fresh accepted 4.0 recovery still precedes the separately
bound native/node/etcd prerequisites. Actual retirement requires its fresh
source-bound plan, exact approval and arm; no upgrade, Rancher or Timesheets
deployment authority is supplied. Story 4.27 remains in-progress and 4.1 closed.


## Corrected recovery policy successor — 2026-11-01

The authenticated RID `20261031t175250z` completed `watch-on` and
`keycloak-pre`, then `keycloak-backup` refused before its intent or backup
request: the signed policy used a pretty raw-file hash for the compact semantic
proposal field required by the actual PostgreSQL consumers. No outage or restore
target began. The exact owned CNPG watch transition was reversed with the
unchanged signed UID/resourceVersion/full-spec guard and rollout passed. Source
intake/worker/clock remain 2/1/0. Original signed policy/signature, immutable
selectors, canonical source records, standing freeze statement and journal are
retained unchanged; no intent is replayed or relabelled successful.

The [new verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t123705z-s427-corrected-policy-successor/verification.json) binds unsigned successor RID
`20261101t121847z`, its [reviewable exact correction](../../../../../../../../hexalith-recovery-evidence/4-0/20261101t121847z/CURRENT-RECOVERY-APPROVAL.md)
and [protected-terminal signing action](../../../../../../../../hexalith-recovery-evidence/4-0/20261101t121847z/NEXT-PROTECTED-SIGNING-ACTION.md).
Final policy SHA-256: `fa4053b10c5ac9fc6e10f83de99493fc0ee01a9e29c4d0913c5bed941f7606bf`.
Compact semantic digest and legitimate raw-file/template/proof hashes are checked
separately. The actual producer→Live/record/plan/guard regression, wrong-encoding
controls, original standing-freeze lineage and actual node caller/emitter/RID
agreement pass. The regression also passes with an existing real canonical
policy while altering only disposable fixture copies. Forty-three distinct
current caller cases and nine rebound node guards pass; the parent independently
reran the settled cross-consumer regression and exact guard. The final guard
uses zero remote requests and remains closed pending the new original signature
and immutable readbacks. Unchanged synthetic primitive qualification is retained
without another production recovery claim.

Fresh identity/storage/readiness and measured capacity checks passed; twenty
read-only destination checks passed with encrypted raw custody/readback. The
original **“Freeze announced for this run”** remains the standing owner fact
under explicit predecessor RID/policy/hash lineage; it was neither overwritten
nor fabricated for the successor and needs no repeat announcement. Existing
operational scope approval persists. The concrete missing owner action is the
new exact original policy signature/publication/readback. The successor's fresh
journal starts at `watch-on` only after that barrier, with current source and
time gates remeasured. Later original signatures and honest M1/M2 remain required.

The exact attempt still ends **2026-11-01T23:00:00Z**, within the administrative
end **2026-11-02T23:00:00Z** and unchanged native/TLS horizon. No source measurement
time or old proof freshness was renewed. No backup request, quiescence, source
restore, target creation, successor PUT/signature, retirement, upgrade, Rancher
or Timesheets deployment occurred. Fresh accepted recovery and separate exact
retirement plan/approval/arm remain pending. **4.27 stays in-progress, 4.1 closed,
Timesheets 3.6 open/FAIL**; original production tasks and frozen intent remain
unchanged.


## Authenticated corrected successor continuation — 2026-11-01

The Administrator replied **“done”** after the exact corrected successor signing
block. The [new authenticated checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t124411z-s427-authenticated-successor-continuation/verification.json) records independent
verification of corrected policy `fa4053b10c5ac9fc6e10f83de99493fc0ee01a9e29c4d0913c5bed941f7606bf`, its original Administrator SSH
signature, both actual immutable policy/signature versions using the qualified
SDK and distinct validator, and the actual standing freeze through its unchanged
predecessor RID/policy/hash. Successor RID `20261101t121847z` has no step intents.
The signed predecessor remains stopped with watcher restored; never replay or
alter its signed inputs, completed intents or publication ledger.

Resume the [corrected exact 52-step procedure](../../../../../../../../hexalith-recovery-evidence/4-0/20261101t121847z/CURRENT-RECOVERY-APPROVAL.md) from fresh successor
`watch-on`, one exact signed `recovery_step.py` stage at a time. Recheck current
source identity/configuration/health/grants, capacity and remaining time before
mutation. This explicitly continues the already approved recovery scope under
the now-authenticated corrected policy; no repeat scope or freeze confirmation
is needed. The exact attempt ends `2026-11-01T23:00:00Z`.

Retain every result and stop on false/nonzero/unknown observations or uncertain
mutation; no automatic replay or adoption. Use only the policy's exact approved
owned-cleanup/intact-source failure branch when every condition actually passes.
After successful Memories restoration and clean drain recheck, resume the intact
source/intake immediately before later signature waits. No all-record signing
delegation was supplied: at each later original-signature barrier, prepare the
actual record and exact protected-terminal action for the Administrator. Honest
manual final acceptance and every later recovery/retirement gate remain required.
Actual whole-source recovery is still unaccepted; 4.27 stays in-progress and 4.1
closed. No retirement plan/arm, upgrade, Rancher or Timesheets deployment is
authorized by this continuation.


## Retained authenticated Keycloak point continuation — 2026-11-01

Signed RID `20261101t121847z` passed its first five stages: watcher enable,
Keycloak pre, actual fresh backup, WAL/RPO and post. The backup completed,
required WAL archived, pre/post canaries matched and source storage bindings
remained fixed. `keycloak-create-target` then failed at its first source GET
because a legacy call used bare kubectl under the deliberately stripped workflow
environment. No target apply/create occurred. Encrypted diagnostics, all five
passed journals, failed target intent/result, signed originals and four raw source
records remain unchanged. Six explicit read-only GETs proved all four target
namespaces absent, no target PV claims and the completed backup UID preserved.
Exact owned watcher restoration and rollout passed with the controller UID
preserved; intake/worker/clock remain 2/1/0. No source outage began.

The [new verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t133559z-s427-retained-keycloak-continuation/verification.json) binds unsigned completion RID
`20261101t131121z`, [exact reviewable scope and lineage](../../../../../../../../hexalith-recovery-evidence/4-0/20261101t131121z/CURRENT-RECOVERY-APPROVAL.md)
and [protected-terminal signing action](../../../../../../../../hexalith-recovery-evidence/4-0/20261101t131121z/NEXT-PROTECTED-SIGNING-ACTION.md).
Policy SHA-256: `b592cd01db298b4b1f556ee7ef9d9d7edb950e326b97653ee6729f2e322a67d4`.
All selected native call sites now use pinned explicit regular kubeconfig/context
and bounded timeouts. The actual stripped workflow environment and helper paths
pass their local tests without ambient defaults. The 49-step continuation omits
all five passed IDs; the prior capture entrypoint explicitly rejects recapture
under this policy. Distinct verification/watch/explicit-target stages precede the
remaining approved sequence; no fabricated successor passes or overwritten failed
intent exists.

The existing actual Keycloak point is imported byte-for-byte. Its source cutoff
**12:47:52Z**, durability/capture **12:48:05Z**, source observation **12:48:10Z**
and measured RPO **18 seconds** remain unchanged. Original encrypted policy/
signature readback at **12:47:16.821065Z** preceded source pre/capture under the
authentic origin policy. Actual restore, proof and final-validator consumers
verify that lineage, original versions, raw source/journal hashes and old age
rules. A later new policy does not renew the point or the original policy age
cap. Unauthorized/mismatched origin, rewritten clocks, expired point and stage
replay controls pass. Fifty-three caller cases and nine rebound node guards
passed; the parent independently passed all 11 selected lineage/transport/
producer-consumer cases and the exact signing guard. Test target outcomes remain
explicitly inert and supply no production restore evidence.

The standing original **“Freeze announced for this run”** record remains at its
actual predecessor RID/policy/hash. Existing operational scope approval persists.
The concrete missing action is the new exact original policy signature/publication
and independent immutable readbacks; no repeat broad scope or freeze confirmation
is requested. Current guard passes with zero remote requests and remains closed.
Original capture clocks, prior signed packets, native/TLS facts and history remain
preserved. The exact attempt still ends **2026-11-01T23:00:00Z** within the broader
administrative window. No new continuation step, signature or PUT ran.

Actual isolated recovery, Memories pause/resume/cleanup, later original signatures,
non-dry validation and honest current M1/M2 remain required. Fresh accepted 4.0
and separate native/node/etcd prerequisites still precede an exact retirement
plan/approval/arm. **4.27 stays in-progress, 4.1 closed, Timesheets 3.6 open/FAIL**.
No retirement, upgrade, Rancher or deployment ran; frozen intent and original
production tasks remain unchanged.


## Authenticated retained-point continuation — 2026-11-01

The Administrator replied **“done”** after the exact retained-point signing
block. The [new authenticated checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t140032z-s427-authenticated-retained-continuation/verification.json) records independent original
Administrator signature and exact immutable policy/signature readback verification
for policy `b592cd01db298b4b1f556ee7ef9d9d7edb950e326b97653ee6729f2e322a67d4`, RID `20261101t131121z`. The actual standing freeze and the
original Keycloak point authorization/readbacks also verify. Actual backup UID
`30186df2-2d23-4b3b-a5cc-13badb74db31`, cutoff `12:47:52Z`, durability
`12:48:05Z` and measured RPO 18 seconds remain unchanged; no recapture is claimed.
The continuation journal is empty. Old signed inputs and all stopped/passed/failed
intents remain immutable. The exact attempt ends `2026-11-01T23:00:00Z`.

Resume the [authenticated 49-step retained-point procedure](../../../../../../../../hexalith-recovery-evidence/4-0/20261101t131121z/CURRENT-RECOVERY-APPROVAL.md), one
exact current signed wrapper stage at a time. Begin with actual retained-point
and current-source verification, then the separately named watcher reenable and
explicit native target stages. Never replay the five passed source stages or the
failed old target intent; the current capture entrypoint forbids those replays.
Refresh source identity/configuration/health, grants, capacity and time at the
named gates. No repeat scope or freeze confirmation is needed.

Keep the original capture/durability/RPO clocks and original age caps throughout
restore, proofs and final validation. Stop on false/nonzero/unknown outcomes and
retain encrypted command/results. Apply only the exact approved owned-cleanup or
intact-source failure branch when its conditions actually hold. After successful
Memories restore and clean drain, resume intact source/intake before waiting for
later signatures. Later originals remain Administrator-only; prepare the actual
record and exact protected signing action at the real barrier, without inventing
a signature or all-record delegation. Fresh accepted 4.0 and separately bound
native/etcd/node recovery still precede a fresh exact retirement plan/approval/arm.
Story 4.27 remains in-progress, 4.1 closed; no upgrade, Rancher or Timesheets
deployment is authorized.


## OIDC listener incident: diagnostic passed, exact decision pending — 2026-11-01

The authenticated retained-point run completed its first nine stages and stopped
at the original private OIDC command. Its canonical result remains **allPass=false**,
**portForwardsClosed=false**, SHA-256
`2825e15794ba5f77c0c0971b0a21cdcff12b7133cd082901ea1c7992cb08ae38`.
All passed/failed journals, signed policy, original source point and clocks remain
unchanged. No later isolation, OpenBao or Memories stage followed that failure;
Memories intake/worker/clock remain 2/1/0. The known isolated Keycloak target,
existing verifier and temporary watch extension remain retained.

The [new checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t151655z-s427-oidc-listener-incident-preparation/verification.json) records the bounded read-only investigation.
The old bind predicate also refuses a real inert active-close/TIME_WAIT connection
after its owned process exits and no listener remains. The original failure's
exact transient TCP state was not captured; this is a supported diagnosis, not a
retroactive success. Corrected startup/cleanup inspect actual TCP/TCP6 LISTEN state,
require owned-child death and refuse unrelated listeners without signalling them.
All eight checks, claims-shape logic, custody and deadlines remain unchanged.
Eighteen helper tests and ten focused incident/consumer tests pass; the parent
independently passed both selected suites and the exact packet guard.

The distinct current-target read-only diagnostic observed all eight checks
strictly true and both loopback forwards terminated with no listener. Its
SHA-256 is `9a76b6930b63383a740d2991421c28851bca00ceeaa032361919304c3d16c341`.
It permanently remains diagnosticOnly=true and incidentApproved/operationalAcceptance=false.
The failed canonical artifact is neither overwritten nor promoted.

The [concrete narrow incident action](../../../../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/continuation-20261101t140315z/oidc-listener-correction/INCIDENT-ACTION.md) binds the unchanged current policy
`b592cd01db298b4b1f556ee7ef9d9d7edb950e326b97653ee6729f2e322a67d4`,
corrected helper, passing diagnostic, explicit guarded proof consumer, exact
retained target UIDs and separate no-replay 39-stage plan. Approval-bindings
SHA-256: `eab9bc79a217d4adffa61b8dd00e18c1a0033f710670d91e32037a9515d6a602`.
Actual owner acceptance is **pending**. Every selected entrypoint refuses before
remote calls while it remains pending; no continuation was dispatched. The
requested owner reply is **“Accept the OIDC listener correction and continue
20261101t131121z.”** This is the October 14 incident pattern on the existing target,
with no new policy/RID, recapture, bootstrap, broad scope or freeze request.

After actual exact acceptance only, recheck the original authorization, point
age, current source/UID/storage/health and remaining time; begin at the original
unexecuted `keycloak-isolation`. The signed manifest must bind both OIDC artifacts,
the actual decision and every accepted correction input. The explicit proof
variant changes only the guarded OIDC reference/provenance, preserving all original
acceptance and age rules. Target presence requires its exact UID; later absence
requires the authenticated approved cleanup stage and recorded target identity.
Later original signing remains Administrator-only at the real barriers. The
attempt still ends **2026-11-01T23:00:00Z**; no proof or TLS horizon is renewed.

The separately observed unrelated `mcpcli-417-20261101-00c6a713` namespace/PVC/PV
remain unowned and outside cleanup scope. All 85 original protected resource
identities/bindings were present in the encrypted census; no whole-global-census
unchanged claim is made. Existing node probes retain their own bounded before/
after checks and can refuse concurrent unrelated changes.

Fresh accepted recovery, later signatures/readbacks, non-dry validation and honest
current M1/M2 remain unfinished. **4.27 stays in-progress, 4.1 closed, Timesheets
3.6 open/FAIL**. No retirement, upgrade, Rancher or deployment ran. Original
production tasks and frozen intent remain unchanged.


## Actual OIDC listener incident acceptance — 2026-11-01

The Administrator first replied **“accept”**, retained verbatim in create-only
owner custody, then supplied the exact structured reply **“Accept the OIDC listener correction and continue 20261101t131121z.”**. The
[actual incident decision](../../../../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/owner-acceptance-20261101t162030z/incident-decision.json) SHA-256 `15ac76556f28dddfe8eba3dcc671d34f28b9fdb8afe157f88cd54c555d10f559` accepts the
[reviewed incident action](../../../../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/continuation-20261101t140315z/oidc-listener-correction/INCIDENT-ACTION.md), SHA-256
`a46f171ce44f5cd25be30485e7e297f07e9734706776372666aeeed3409a1725`, and unchanged approval bindings
`eab9bc79a217d4adffa61b8dd00e18c1a0033f710670d91e32037a9515d6a602`. The pending draft, original canonical
OIDC failure, distinct passing diagnostic, signed policy and all original capture
clocks remain unchanged. No repeat original policy/scope/freeze approval is pending.

The [authenticated checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t162335z-s427-accepted-oidc-listener-continuation/verification.json) records the parent's fresh
read-only exact incident guard: original signed policy and retained-point immutable
readbacks authenticate; current source/retained-target UID/storage/health checks
pass; all 85 original protected resources remain bound. Unrelated observed
namespace/storage remains unowned and outside cleanup scope. No resumed stage had
been dispatched at this checkpoint. The current policy is
`b592cd01db298b4b1f556ee7ef9d9d7edb950e326b97653ee6729f2e322a67d4`, RID `20261101t131121z`; the
exclusive attempt end remains **2026-11-01T23:00:00Z**.

Resume the separate accepted 39-stage dispatcher one exact stage at a time,
beginning at `keycloak-isolation`, using this actual decision path and digest.
Recheck the first-stage live preflight and every original semantic/ownership/time
gate. Do not replay bootstrap, capture or the failed OIDC stage, overwrite original
records, edit accepted bytes, adopt unrelated objects, or dispatch after a failed
or unknown result. Retain encrypted command/results and the distinct continuation
journal. The explicit proof variant must bind both OIDC artifacts, this actual
decision and accepted correction provenance in the signed manifest.

After successful Memories restoration and clean drain checks, resume the intact
source/intake immediately before later signature waits. Later original cleanup,
manifest/proof, gate and final-validation signatures remain Administrator-only;
prepare each exact actual signing action at its real barrier. Honest current
M1/M2 and non-dry validation remain required. Fresh accepted recovery and separate
native/node/etcd prerequisites still precede an exact retirement plan/approval/arm.
Story **4.27 remains in-progress**, 4.1 closed and Timesheets 3.6 open/FAIL.
No retirement, upgrade, Rancher or Timesheets deployment authority is added.


## Memories role-order refusal: source unpaused, exact correction pending — 2026-11-01

After the actual accepted OIDC decision, the separate continuation completed
**15 stages**: Keycloak isolation/identity; OpenBao pre/snapshot/off-node transfer/
post, target/TLS/voters, restore, verification/isolation/identity; and Memories
source-pre. All required Keycloak/OpenBao isolation checks and all 10 OpenBao
restore checks passed. The actual OpenBao off-node snapshot checksum, AES256/
COMPLIANCE readback and temporary source-reader deletion passed; isolated restore
returned HTTP 204. These are real stage observations, not whole-run acceptance.

The next `memories-final-census` returned nonzero before executing its tenant
census or writing `memories/census.json`. Source metadata SQL succeeded; the
original caller compared two role lists positionally. All 18 unique complete
role records match after canonical sorting; only sequence differs. System ID,
timeline, server version and extensions match. The failed original intent/result,
all 15 passed stages, source proposal, signed tools/policy and original clocks
remain unchanged. **No Memories pause, writer/store change or capture followed.**
At the bounded read-only held-state observation, intake/worker/clock remained
2/1/0 and Redis/FalkorDB/telemetry PostgreSQL remained 1/1 ready. Both known
Keycloak/OpenBao target namespaces and the temporary watcher extension remain
retained. No cleanup/adoption was dispatched.

The [new checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t165532z-s427-memories-role-order-incident/verification.json) binds the encrypted failure/metadata evidence and
the [concrete narrow correction action](../../../../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/continuation-20261101t140315z/memories-role-order-correction/INCIDENT-ACTION.md). A distinct read-only diagnostic
at **16:41:03Z** completed all remaining source predicates: exact source runtime/
storage identity, control/roles/extensions, complete table census and source
configuration/tools; actual Redis dbsize 3 with zero stream/workflow/reminders/
inflight, FalkorDB zero keys/graphs and the accepted zero-tenant profile.
Diagnostic SHA-256: `ff841d618995df227538256e5f5056694113a5a91e8034e3f2f19a96c0a106ac`.
Its diagnosticOnly=true, incidentApproved/operationalAcceptance=false and no
canonical-census/capture/outage flags remain unchanged.

The correction compares sorted canonical bytes of complete role records, retaining
all fields, duplicate/count/type checks and privileges. Actual producer/consumer
regressions reject changed, missing, extra, duplicate and wrong-type records.
No shell/SQL newline fix was needed: AST and actual runtime values match the
unchanged payload. The final selected Live v2 and supervisor v3 add exact decision
gates, explicit named imports and two pinned-original `mem.py` routes; their core
is equivalent to the actually observed diagnostic. They have **not** run live.
The static proof variant changes only the explicit combined guard/provenance,
preserving original OIDC/retained-point acceptance and clocks. It requires the
new approved cleanup lifecycle without editing the old stopped journal, and the
manifest must bind both OIDC artifacts/decisions and all correction provenance.

All **14 focused tests** pass, including actual old-vs-corrected Live consumer,
real unchanged `mem.py` execution to the inert native boundary under stripped
environment, all three selected CLI gates, canonical source-copy hashes,
new/old proof-guard wiring, exact 24-stage projection and both held target
lifecycle branches. The source remains unpaused. Exact local verification
authenticates original SSH/policy/tools and prior OIDC acceptance, verifies all
settled inputs and reports zero native/remote requests with the gate closed.

Approval-bindings SHA-256:
`f478d1aba1001b2772090aaba536649b183f6d0f719b99e453c31d2abe8ce227`.
Actual new correction acceptance is **pending**. The owner can reply **“accept”**
to the reviewed action; preserve the actual reply verbatim separately from the
canonical accepted statement **“Accept the Memories role-order correction and
continue 20261101t131121z.”** No repeat whole policy, scope, freeze, recapture or
bootstrap action is requested. Only after that exact decision, begin the distinct
`memories-census-role-order-correction` stage, then the original 23 unexecuted
stages. Fresh gates recheck all 85 original protected bindings, both exact held
workload/namespace/storage UIDs, source/intake/watch and remaining time. Unrelated
observed resources remain unowned and outside cleanup scope; no global-census
unchanged claim is made.

The current signed policy remains
`b592cd01db298b4b1f556ee7ef9d9d7edb950e326b97653ee6729f2e322a67d4`;
actual prior OIDC decision remains `15ac76556f28dddfe8eba3dcc671d34f28b9fdb8afe157f88cd54c555d10f559`.
The original Keycloak cutoff **12:47:52Z**, durability **12:48:05Z**, source
observation **12:48:10Z** and RPO **18 seconds** remain unchanged. Exact attempt
end remains **2026-11-01T23:00:00Z**; no point/proof/TLS horizon is renewed.
After successful actual Memories restoration and clean drain, resume intact
source/intake before any later Administrator-only original-signature wait.
Unknown/failed results stop without retry or an invented recovery decision.

Accepted complete recovery, later signatures/readbacks, non-dry validation and
honest M1/M2 remain unfinished. **4.27 stays in-progress, 4.1 closed, Timesheets
3.6 open/FAIL**. No retirement, upgrade, Rancher or deployment ran; frozen intent
and original production tasks remain unchanged.


## Actual Memories role-order incident acceptance — 2026-11-01

The Administrator replied **“accept”** to the exact
[reviewed role-order correction](../../../../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/continuation-20261101t140315z/memories-role-order-correction/INCIDENT-ACTION.md), SHA-256
`535623456c5d303bc9f2f381b5a2722af6c63dc3dff83ee59cc0ec276105cde1`. The actual reply is retained verbatim
in a new create-only [incident decision](../../../../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/role-order-owner-acceptance-20261101t165550z/incident-decision.json), SHA-256
`04d609a0ccd1388932fa80450bfb0f09e0225e851caf792247990f39d2d375ab`; the canonical accepted statement is recorded separately. This
accepts unchanged approval bindings `f478d1aba1001b2772090aaba536649b183f6d0f719b99e453c31d2abe8ce227`
and the separate 24-stage continuation. Prior OIDC acceptance
`15ac76556f28dddfe8eba3dcc671d34f28b9fdb8afe157f88cd54c555d10f559`, signed policy, original proposal,
all 15 prior passed stages, failed census intent/result and original point clocks
remain unchanged. No repeat policy/scope/freeze or incident decision is pending.

The [new authenticated checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t165731z-s427-accepted-memories-role-order-continuation/verification.json) records the parent's fresh
full read-only guard: original policy/retained-point immutable readbacks authenticate;
source metadata, complete table census, tools/configuration and zero-tenant profile
pass; all 85 protected bindings and both held namespace/workload/PVC/PV identities
match. Source intake/worker/clock remain 2/1/0. No canonical census or resumed
operation had been written at this checkpoint. Exact attempt end remains
**2026-11-01T23:00:00Z**; no native/TLS or recovery-point horizon is renewed.

Resume the exact accepted `role_order_step.py` dispatcher, one stage at a time,
starting `memories-census-role-order-correction` with this actual decision path/hash.
Recheck the mandatory first-stage live gates, retain encrypted results and the
new no-replay journal, and stop on any false/nonzero/unknown result. Keep signed
originals and accepted correction bytes fixed. Do not replay old stages, adopt
unowned resources or promote diagnostics. The combined proof guard must bind
both incident decisions/corrections, original OIDC failure and diagnostic, and
the legitimate cleanup in this new journal.

After successful Memories recovery and clean drain, resume intact source/intake
immediately before later signature waits. Original cleanup/manifest/proof/gate/
final-validation signatures remain Administrator-only at their real barriers;
prepare each exact actual signing action. Non-dry validation and honest current
M1/M2 remain required. Fresh accepted recovery and separate native/node/etcd
prerequisites still precede an exact retirement plan/approval/arm. **4.27 remains
in-progress, 4.1 closed and Timesheets 3.6 open/FAIL**. No retirement, upgrade,
Rancher or Timesheets deployment authority is added.


## Failed drain; intact intake-only recovery prepared — 2026-11-01

The accepted role-order continuation passed its distinct census and intake pause,
then `memories-drain` exited zero but failed its semantic gate. Both samples
counted one active unowned EventStore publisher in `mcpcli-417-20261101-00c6a713`;
actual EventStore and daprd containers and its Job remain Running/active. All seven
sample-equality checks and empty stream/workflow/reminder/inflight fields passed.
Failed quiescence SHA-256 `540dd7ef385d3ed5f43bd0ef5b227adaa1443e8c3f191ffa413814bb87247fd3` remains unchanged, with
intakePaused/drainPass false. No later stage, writer/store pause or capture ran.
Actual source intake/worker/clock are **0/1/0**; both held targets/watch remain.

The old signed resume branch requires passed drain and paused-writer/supervisor
evidence, which are absent. Do not force that branch, promote quiescence, retry
the failed stage or mutate/adopt the external Job. The [concrete intake-only
recovery action](../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/continuation-20261101t140315z/memories-drain-publisher-incident/intake-recovery/RECOVERY-ACTION.md) restores only owned MCP **0→original2**, with exact
UID/resourceVersion/full-spec tests and one patch. Its binding digest is
`ea6116785cea8598482f21dbd067119d329f9557f906b25c899024a52ad1f55a`.
Actual full intact-source read-only preflight and four focused tests pass; the
parent independently verified all four and 25 unchanged bound inputs.
The [checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t171406z-s427-drain-publisher-intake-recovery/verification.json) records pending owner recovery decision, zero
recovery mutation and no backup/continuation or external-Job authority.

The exact attempt still ends **2026-11-01T23:00:00Z**. Original signed policy,
proposal, both accepted corrections, failed records and point clocks remain fixed.
This recovery action grants no backup acceptance or later continuation. **4.27
remains in-progress, 4.1 closed and Timesheets 3.6 open/FAIL**; no retirement,
upgrade, Rancher or deployment ran.


## Actual intake-only recovery acceptance — 2026-11-01

The Administrator replied **“accept”** to the exact [intake-only recovery
action](../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/continuation-20261101t140315z/memories-drain-publisher-incident/intake-recovery/RECOVERY-ACTION.md). The actual create-only [decision](../../../../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/intake-recovery-owner-acceptance-20261101t171845z/incident-decision.json), SHA-256
`d0c380b2a8ad4a493c51e4dfe62bfb5c3a40dfca8b0a879b0c3a4f3906587ff6`,
retains that reply verbatim and binds unchanged recovery inputs
`ea6116785cea8598482f21dbd067119d329f9557f906b25c899024a52ad1f55a`.
No repeat recovery approval is pending.

Execute exactly one accepted `restore_intake.py` attempt with that decision/hash,
using its fresh intact-source/full-spec preflight, UID/resourceVersion/full-spec
JSON tests and encrypted no-replay outcome. Scope is only owned
`hexalith-memories/deployment/memories-mcp` UID
`a9bf6dde-593d-4313-af47-c55670e2a0a7`, **0→original2**, followed by actual
readiness verification. Keep failed quiescence and all accepted/signed records
unchanged. **No backup/capture/continuation, cleanup, source store/writer change,
or external Job/Pod mutation is authorized.** Stop on unknown outcome without
retry. Record actual source availability and the precise remaining drain blocker
afterward. Story4.27 remains in-progress, 4.1 closed and Timesheets3.6 open/FAIL.


## Intact source intake restored; recovery remains stopped — 2026-11-01

The actual intake-only decision `d0c380b2a8ad4a493c51e4dfe62bfb5c3a40dfca8b0a879b0c3a4f3906587ff6`
was executed **once** using the unchanged accepted driver and binding. Fresh
intact-source/full-spec preflight passed. One UID/resourceVersion/complete-spec
JSON patch restored only `hexalith-memories/deployment/memories-mcp`, UID
`a9bf6dde-593d-4313-af47-c55670e2a0a7`, from 0 to its original 2 replicas.
The patch outcome is known and actual two-ready rollout completed at
**2026-11-01T17:20:10Z**. The [actual recovery result](../../../../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/continuation-20261101t140315z/memories-drain-publisher-incident/intake-recovery/restore-result.json), SHA-256
`ea3f8b51c0cf89b9ef4187eb067b6f83f35fe5b98ae577f1bc6b91ea7ed2e595`, records
intake-restored, patchOutcomeKnown/intakeReady true and failedQuiescencePreserved
true, with backupAccepted/operationalContinuationAuthorized/externalJobMutationAuthorized
false. No archived data was restored and no failed stage was retried.

The [new checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t172332z-s427-intact-source-intake-restored/verification.json) records a separate read-only observation at
**17:21:29Z**: source intake/worker/clock are **2/1/0 ready**, Memories API is
2-ready, and Redis/FalkorDB/access-telemetry PostgreSQL are each 1-ready. Their
recorded UIDs are preserved. The parent independently verified the exact original
source Deployment specifications/UIDs, readiness and all three source stores.
The recorded intake pause at **16:59:03Z** to confirmed ready at **17:20:10Z**
spans **1267 seconds**; source stores and worker were never changed by this
intake recovery. This interval describes the recorded intake pause, not a claim
that the data services were stopped.

Both isolated targets remain held with exact recorded namespace/workload/PVC/PV
identities: Keycloak app/DB ready 1/1 and OpenBao voters ready 3. The CNPG watch
extension remains `keycloak,cnpg-system,recovery-4-0-kc`. No cleanup, target adoption,
source store/writer change, backup/capture or recovery continuation was dispatched.
All signed originals, accepted corrections, passed/failed journals and clocks
remain unchanged. Failed quiescence SHA-256
`540dd7ef385d3ed5f43bd0ef5b227adaa1443e8c3f191ffa413814bb87247fd3`
still records drainPass/intakePaused false; it has not been promoted.

The precise remaining drain blocker is the still active unowned
`mcpcli-417-20261101-00c6a713/eventstore-nkkwj` Pod, UID
`d888a907-5fb9-4684-9b52-a6f827582884`, controlled by Job `eventstore`, UID
`4b8f43cb-7875-43a6-a4a8-0c5f007879a6`. The final observation still found both
EventStore and daprd containers running/ready. It is not a retained terminal-Pod
false positive. No source-publisher exclusion, unrelated Job mutation, cleanup or
new continuation is authorized by the intake-only decision. Any later work must
respect the real failed drain and retained target state, without replay or
changing accepted bytes. Intake restoration itself supplies no backup acceptance.

The exact attempt still ends **2026-11-01T23:00:00Z**. Original Keycloak point
cutoff/durability/RPO and native/TLS horizons are not renewed. Complete accepted
recovery, later Administrator-only signatures/readbacks, non-dry validation and
honest M1/M2 remain unfinished. **4.27 stays in-progress, 4.1 closed and Timesheets
3.6 open/FAIL**. No retirement, upgrade, Rancher or deployment ran; frozen intent
and original production tasks remain unchanged.


## Publisher-owner handoff; recovery still stopped — 2026-11-01

The [concrete publisher-owner handoff](../../../../../eng/cluster-management/MEMORIES-DRAIN-OWNER-HANDOFF.md) names the exact unowned
EventStore Job/Pod, the owner's required disposition and the separately reviewed
conditions for a new recovery continuation. Owner release alone cannot authorize
replaying the failed drain. The unchanged global predicate counts every matching
Pod object; no exclusion, acceptance relaxation or unrelated mutation is proposed.

The [local-only reconciliation](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t180645z-s427-drain-owner-handoff/verification.json) passed all 23 accepted input hashes,
the five pre-append tracking hashes, the single intake restoration intent/result/
decision, unchanged failed quiescence and exact three-stage stopped journal.
These are retained-byte checks. Source/publisher readiness remains the historical
**2026-11-01T17:21:29Z** observation; this continuation made no live reads or
operational requests. Original records and clocks remain fixed, with the exclusive
attempt end **2026-11-01T23:00:00Z**. No new owner/incident approval or recovery
continuation is supplied. **4.27 stays in-progress, 4.1 closed and Timesheets
3.6 open/FAIL**; original production tasks and frozen intent remain unchanged.


## Drain publisher released by its owning workflow — 2026-11-02

The [disposition receipt](../../../../implementation-artifacts/evidence/epic-4/4-27/20261102t200246z-s427-drain-publisher-absence/disposition.json) supersedes the earlier "unowned"
label. Pod `mcpcli-417-20261101-00c6a713/eventstore-nkkwj` (UID
`d888a907-5fb9-4684-9b52-a6f827582884`, Job UID `4b8f43cb-…`) belonged to McpCli
Story 4.18's temporary operator environment. Its `mcpcli-417-` prefix comes from the
shared operator-setup helper.

**Root cause.** The user approved that environment at **2026-11-01T14:04:49Z**, and it
was deployed at 14:05:19Z. That was 53 minutes into this recovery attempt, and neither
approval checked the other workflow.

**Release.** The environment's approved scope included its own cleanup. McpCli 4.18
deleted the namespace with a server-enforced UID precondition at
**2026-11-01T19:50:54Z** and completed at 19:51:13Z, about 2.5 hours after the failed
drain. Its test Redis PV went with it under the reviewed `Delete` reclaim policy.
[Byte-identical copies](../../../../implementation-artifacts/evidence/epic-4/4-27/20261102t200246z-s427-drain-publisher-absence/mcpcli-4-18-cleanup-20261101/receipt.json) of McpCli's
git-ignored cleanup receipt are retained.

**Attribution.** When asked on 2026-11-02, the user did not recognize the removal ("Not
me / not sure"). The actor was identified afterwards from local Codex session logs, and
the user has not confirmed that attribution.

**Open custody gap.** The receipt says the 4.18 private backups and journals were kept,
but that private `/tmp` folder held only `clients/` on 2026-11-02. This is deferred to
McpCli 4.18 evidence retention.

**Second publisher.** A second McpCli environment, `mcpcli-417-20261102-6383083d`,
ran EventStore publisher `eventstore-q7qqz`. The user approved it at 11:26:33Z on
2026-11-02. It ran from 12:07Z and its reviewed runner cleaned it up by 14:15Z.
[Its records](../../../../implementation-artifacts/evidence/epic-4/4-27/20261102t200246z-s427-drain-publisher-absence/mcpcli-4-18-environment-20261102/cleanup.json) are retained.

The unchanged global predicate counts every Pod labelled `dapr.io/app-id=eventstore`
in any namespace. A successor outage must therefore freeze every EventStore-publishing
workflow, not only McpCli's. Approvals for such workflows must also check for an
open recovery window.

**Fresh observation.** A [read-only observation](../../../../implementation-artifacts/evidence/epic-4/4-27/20261102t200246z-s427-drain-publisher-absence/observation.json) at
**2026-11-02T20:02:46Z** used checksum-verified kubectl v1.34.9 against the same
cluster (kube-system UID `b5860674-…`). It made nine reads and found:
- zero Pods matching the `mem.py` selector, in two reads;
- both namespaces absent;
- no `mcpcli-*` namespaces;
- no PV claimed from them.

These reads are not the drain predicate, so `drainPass` stays false. No mutation,
signing, replay or stopped-attempt record change occurred.

**Successor attempt.** The stopped attempt still ends at **2026-11-01T23:00:00Z**. Earlier
analysis found that its tools and policy refuse every entrypoint after that time; this
run did not re-execute them. A successor needs:
- a new RID bundle and signed policy;
- fresh Keycloak/OpenBao/Memories captures and a TLS/node horizon;
- a reviewed cleanup of held targets `recovery-4-0-kc`/`recovery-4-0-bao`;
- the EventStore-publisher freeze above;
- Administrator decisions on the window, the freeze and the held targets.

**4.27 stays in-progress, 4.1 closed and Timesheets 3.6 open/FAIL.**

## Production KubeSphere retirement accepted — 2026-11-30

Story 4.27 completed native production KubeSphere retirement on `kube-system` UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557` (`node1` UID `46d8d528-420d-4501-a6d8-12680d8a6ac6`, Kubernetes `v1.34.9`) and reached a cryptographically verified Administrator-accepted outcome with zero workload data loss or namespace/PVC deletion.

- **Signed accepted receipt:** [s427-accept-20261130t1623z/result.json](../../../../implementation-artifacts/evidence/epic-4/4-27/s427-accept-20261130t1623z/result.json) (SHA-256 `4f3e49c841bd9d5fc48c7c461ee21f8afde680a782c4581fd497e23c668997c1`, `state: accepted`, `productionRetirementAccepted: true`, `finishedAt: 2026-11-30T16:25:32Z`, verified `hexalith-retirement` SSH signature by `jpiquot@itaneo.com` `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`).
- **Pre-retirement prerequisites verified:** Fresh signed Story 4.0 backup/restore bundle `20261129t163256z` (8/8 `hexalith-recovery` signatures verified including `access-telemetry-postgresql`), pre-retirement external-etcd + node recovery point (`s427-nodecap-20261129t2150z`, S3 `COMPLIANCE` versions `1795989093132148` / `1795989094981310`, isolated restore `s427-noderestore-20261129t2247z` passed), and Story 4.2 console closure verified.
- **Matching exact-byte rehearsals (`kindest/node:v1.34.11`):** [20261130t1455z-s427-namespaces](../../../../implementation-artifacts/evidence/epic-4/4-26/20261130t1455z-s427-namespaces/summary.json) and [20261130t1455z-s427-catalog](../../../../implementation-artifacts/evidence/epic-4/4-26/20261130t1455z-s427-catalog/summary.json) (`passed-limited`, full `ks-core` 1.2.4 chart + etcd rollback verified). Unit suites: `319/319` (`eng/cluster-management`) and `46/46` (`eng/kubernetes-upgrade`) passed.
- **19-phase execution trail & 4 Administrator-resolved incidents (all `status: resolved`, zero workload impact):**
  1. `s427-exec-20261130t093528z`: Phase 1 (`installed-extension`, `InstallPlan/ks-console-embed`) retired; stopped on K8s 1.34 Service `IPAddress` GC (`s427-incident-20261130t0941z`, resolved via `spec.parentRef`-scoped `IPAddress` handling in `retire.py`).
  2. `s427-exec-20261130t105252z`: Phases 2–5 (`global-role-bindings`, `workspace-role-bindings`, `workspace-roles`, `kubesphere-cluster-role-bindings`, 11 mutations) retired; stopped in Phase 6 pre-delete transition wait (`s427-incident-20261130t1111z`, resolved + added `derived_deletions` hook in `rehearse.py`/`retire.py`).
  3. `s427-exec-20261130t122921z`: Phase 6 (`users`: `User/admin`, `Secret/kubesphere-system/kubeconfig-admin`) retired; stopped on `ks-controller-manager` updating `v1/Secret/kubesphere-system/io.kubesphere.license.quota.v3.global` (`s427-incident-20261130t1252z`, resolved via narrow content-churn exemption for `kubesphere-system/io.kubesphere.license.quota.v3.*`).
  4. `s427-exec-20261130t140940z`: Phases 7–18 (171 mutations — all KubeSphere controllers, webhooks, catalog, app store, Helm releases, and `system-workspace` retired) plus `Namespace/kubekey-system` finalizer removal; stopped on Kubernetes omitting empty `metadata.finalizers` (`s427-incident-20261130t1454z`, resolved by normalizing empty `metadata.finalizers` and binding `rehearsalSourceCounts`).
  5. [s427-exec-20261130t160426z](../../../../implementation-artifacts/evidence/epic-4/4-27/s427-exec-20261130t160426z/result.json): Completed Phase 19 (`namespace-finalizers`) across the remaining 6 namespaces (`default`, `kube-node-lease`, `kube-public`, `kube-system`, `kubesphere-controls-system`, `kubesphere-system`) → `retired-awaiting-acceptance` at `2026-11-30T16:10:06Z`.
- **Retained authority for Story 4.28 (`reviewDate: 2026-12-31`):** All 4 surviving `jpiquot` authority UIDs preserved unchanged (`iam.kubesphere.io/v1beta1/User/jpiquot`, `GlobalRoleBinding/jpiquot-platform-admin`, `ClusterRoleBinding/jpiquot-cluster-admin`, `v1/Secret/kubesphere-system/kubeconfig-jpiquot`), with historical `LoginRecord/jpiquot-dgjhn` covered by the signed `retained-audit-absence-decision.json` (`bed002a9b43d338d6b1e236a16bd359a3409519167380abc27b34b1637c649dd`).
- **Post-retirement health & workload preservation:** 0 KubeSphere runtime pods remaining; 30/30 PVCs Bound with 0 UID mismatches against baseline; native API, unowned `cluster-admin` CRB (`362a1794-f95e-404e-bc80-75c25e86366c`), CoreDNS (2/2), Calico (1/1), OpenEBS LocalPV (1/1), cert-manager & CNPG webhooks, public OIDC (`auth.tache.ai/realms/tache`), Forgejo (`repository.tache.ai`), registries (`registry.tache.ai`, `registry.hexalith.com`), Keycloak, OpenBao (unsealed), and Memories (8/8 pods + authenticated `/ready` Healthy) all passed; external `kube.hexalith.com` and `auth.tache.ai/realms/master` remain denied (`404`/TLS rejected). Periodic housekeeping (`velero` 1/1 and both TLS-reloader CronJobs) resumed cleanly immediately after acceptance.
- **Fresh post-retirement Story 4.1 handoff:** External-etcd snapshot (`rev=53566208`, `2,238` keys) and 128-file node recovery bundle captured post-retirement, published to Scaleway S3 (`AES256` + 30-day `COMPLIANCE`) and validator-verified (`evidence/4-0/20261129t163256z/native-node/post/snapshot.db.age` version `1796055660731686`, `node-recovery.tar.gz.age` version `1796055686271932`), and isolated Docker restore verified (`s427-post-noderestore-20261130t1619z`: `sourceAndTargetVisibleStateEqual=true`, `nativeHashkvEqual=true`, 9/9 PKI cert/key pairs match). All raw encrypted archives and private custody files remain outside Git under `~/hexalith-management-evidence/`. Story 4.1's Kubernetes upgrade gate remains closed until Story 4.1 is separately executed.

**Story 4.27 is `done`; Story 4.1 receives fresh post-retirement recovery inputs and remains separately gated.**

## v6 story contract

As Administrator, I want KubeSphere removed through a rehearsed native procedure while applications and recovery inputs are preserved, so that its licensing and compatibility no longer block the supported Kubernetes hop.

**Repo:** Administrator operations. **Covers:** AR-59, AR-63, FR-9, NFR-3. **Dependencies:** accepted 4.26 retirement qualification, accepted 4.2 public-console closure, current validated 4.0 proofs and a fresh fenced isolated restore from a production external-etcd point under the 4.1 contract; precedes 4.1 mutation. No dependency on Rancher availability.

Acceptance criteria:

1. Before mutation, obtain approval bound to the exact removal procedure, resource allowlist, workload interruption scope, incident/recovery owner, window and stop conditions. Verify accepted 4.2 public-console closure. Independently verify fresh encrypted immutable off-node native workload proofs, a fresh production external-etcd point and its fenced isolated restore, and node/configuration recovery inputs under the approved attempt policy. Preserve sources and qualifying prior evidence.
2. Capture pre-change native API, authenticated workload health, controllers/replicas, namespace/resource ownership, admissions, storage and PVC UID/binding census. Verify independent private Administrator access again. Drift from the qualified deletion/dependency inventory stops execution.
3. Archive KubeSphere configuration and required metadata under restricted encrypted custody. Rehome any required extension/controller or resource ownership before removing its reconciler. Preserve public application/OIDC service contracts.
4. Apply only the rehearsed, UID-bound uninstall steps to KubeSphere-owned resources. Do not delete application/data namespaces, PVCs/PVs, shared storage/CNI/ingress/identity components or unrelated CRDs. Any finalizer intervention or changed deletion propagation requires the specific approved resource decision; no blanket forced deletion is permitted.
5. Verify the retired releases/controllers, obsolete API services/admission references and public console route are absent; classify any intentionally retained inert archival resources with owner and cleanup date. No unresolved KubeSphere-only runtime/admission dependency may remain on the 1.35 path.
6. Prove native API and private administration, DNS/CNI/storage/admission health, unchanged application/data namespace and PVC identities/bindings, and authenticated protected-workload smoke outcomes. Check old public console access from outside the private path. A failed/unobserved result stops further work and does not mark retirement done.
7. Record signed before/after inventories, deletion identities, preserved-state comparisons, versioned runbook digest and accountable outcome. Prepare a fresh post-retirement etcd point and configuration inventory for 4.1; old-point restoration must explicitly reconcile retired controllers and authority before reopening.
8. Handoff to 4.1 only with accepted retirement evidence. Keep all remaining upgrade blockers, freshness checks and approvals in force; no Kubernetes binary change, drain or upgrade is implied by retirement completion.

## Prior builds

### [spec-4-27-retire-kubesphere-without-changing-workload-data.md](../../../archive-v6/spec-4-27-retire-kubesphere-without-changing-workload-data.md)

- Original build status: done.
- Recorded baseline: 54920908f15a99b48e69861baf306365353fc6df.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Story 4.26 qualified isolated retirement, but no production executor or approved live attempt exists. Console-closure and recovery gates remain open.

**Approach:** Build an explicit-context production executor using qualified guards, bind a fresh plan and exact-byte rehearsals to an Administrator-approved attempt, then retire and verify KubeSphere after preflight. Retain failed attempts; incomplete outcomes keep the story open.

## Boundaries & Constraints

**Always:** Preserve application/data namespaces, PVC/PV UIDs and bindings, shared CNI/storage/ingress/identity, public application/OIDC contracts and independent native access. Close the public console under 4.2 first. Validate fresh signed 4.0 workload proofs, off-node readback, a fresh production external-etcd point and fenced isolated restore under 4.1's contract, plus matching node/configuration recovery. Obtain a separate approval for the exact executor/procedure, plan, allowlist, outage, owner, window and stop/recovery conditions. The signed plan may explicitly bind existing native `coordination.k8s.io/v1` Lease identities and their complete desired content except `spec.renewTime`; allow only valid monotonic renewal on those exact identities while every other desired field remains unchanged. Preserve the qualified exact manager Lease checkpoint after controller removal. Keep raw inventories, logs, credentials and signed originals in restricted encrypted custody; publish only sanitized outcomes.

**Never:** Treat design approval, historic fixtures, hashes or an old backup gate as live authorization. Do not restore into the running cluster, delete a Namespace/PVC/PV or shared component, use wildcard or blanket finalizer edits, invoke licensed KubeSphere writes, install Rancher, or start the Kubernetes hop. Preserve `jpiquot` authority for 4.28.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
| --- | --- | --- | --- |
| Approved attempt | Fresh matching recovery, 4.2 closure, signed exact plan and current native census | Execute 19 reviewed phases with UID/resourceVersion/full-content guards and phase preservation checks | Stop and retain a sealed failure receipt on any unexpected result |
| Stale or incomplete gate | Expired proof, changed procedure/driver/module, drifted UID or desired content outside explicitly bound Lease renewal, missing owner or approval | Zero mutation requests | Record the rejected gate without promoting a proposal to an allowlist |
| Bound Lease renewal | Exact signed-plan native Lease identity, valid nonfuture and non-regressing `spec.renewTime`, all other desired content unchanged | Planning/execution handoff and preservation checks accept only that observed renewal; renewals grant no mutation authority | Missing binding, UID/holder/owner/spec/metadata drift, malformed/future/regressing time, and expired approval stop with zero further mutation requests |
| Partial retirement | An observed deletion, finalizer conflict, controller recreation or failed smoke | Preserve source/recovery evidence, stop remaining phases and require incident decision | Never auto-restore an old point or mark retirement accepted |
| Completion | Manager absent and protected workloads, bindings, access and health verified | Signed before/after outcome and fresh post-retirement 4.1 recovery inputs | Any failed or unobserved check leaves story open |

</frozen-after-approval>

## Code Map

## Approved fresh recovery continuation — 2026-10-14

The human replied **"I approve"** to the final handoff for actual prepared RID `20261014t112353z`. This is current approval of the exact 4.0 policy SHA-256 `021a8c773366fc2cc5b36e5407e03fd0e0a4dca363df1da71704725443bdc85a`, destination-precheck SHA-256 `167fb54aa86d52498df18c5f962b050ec976b4844b9a08747a2c4756b904d4a7` and operator handoff SHA-256 `3e721fd9becad7ec6ef601281edec8e278ef52db424325aa21cdfa50756d3cca`. The retained tools manifest is `29228eca2d14a73048caaa6eddf597ecac52cd9620c151bb4e824e6b2a082669`. Approval binds this current policy/RID's described signing/publication and recovery/capture/isolated-restore/cleanup scope to existing October 7–31 dates, this conversation as incident channel and acknowledged sole-Administrator roles. No repeated scope permission is needed. Earlier offline-only paragraphs below describe historical runs. The approval grants no retirement, 4.1 node/etcd mutation, upgrade, Rancher, Timesheets deployment/activation, Git staging/commit or automatic whole-story acceptance.

Implement only these current continuation tasks:

- [x] Record the human approval in new immutable owner-only private custody and a sanitized repository receipt, binding exact policy/precheck/handoff/tool hashes and reused dates/roles. Preserve all previous packets/receipts and policy bytes. Record actual current VCS identity separately; keep the existing baseline and frozen intent unchanged.
- [x] Recheck current exact policy/precheck bytes and binding, tools/trust/key public fingerprint, safe static native `jpiquot@local` configuration and cluster identity, policy age and current maintenance window before any dependent operation. Inspect signing access without secret disclosure. The root found no usable SSH authentication agent; protected-key unlock remains unsupplied. Attempt the exact approved `sign.sh policy/recovery-policy.json` only with available safe signing access; use a bounded noninteractive attempt that cannot collect a passphrase in chat/logs or hang. Retain the true result and seal a refusal if signing requires unavailable unlock. Do not guess/decrypt/brute-force key material or fabricate a signature. If refusal occurs, no capture/quiescence/restore may run; give the Administrator the exact private-terminal action and preserved approval reference needed to continue, without asking for scope approval again.
- [ ] If signing/publication actually succeeds, independently verify exact original signature and immutable provider upload/readback before capture, then perform only the approved retained 4.0 sequence on the named source: watch-on, Keycloak, OpenBao, the corrected split Memories pre/census/pause/drain/capture/manifest/isolated-target/restore/verify/isolation/identity sequence, conditional approved resume, isolated cleanup, records/proofs, gate and non-dry final validation. Keep the same commands/approved bytes, at-run source/tenant/custody guards, strict stops, encrypted restricted diagnostics, signature ordering and M1/M2 requirements. Never overwrite signed input or run the composite policy stanza on the existing prepared policy. Any failed/unknown step stops; paused intake stays under incident-owner decision. Missing credential/custody/manual acceptance input must be named precisely rather than marked passed.
- [x] Append a truthful new approval/signing outcome checkpoint to the handoff, 4.27 story and this spec. Acceptance remains unproven until fresh signed recovery/restore/cleanup/non-dry validation/readback succeeds. Preserve old preparation source archives even though appended current tracking naturally has new bytes. Keep 4.27 in-progress, 4.1 closed and Timesheets 3.6 open/FAIL; leave original production tasks pending. Verify unchanged bound execution/procedure/maintenance and local receipt integrity; no unchanged fixture rerun or implementation-mirroring tests is needed for this operational checkpoint.

Current dependent-run state: protected-key signing refused with exit 255 and no signature/uploads ledger. The conditional third task remains pending; no capture/quiescence/restore ran. This refusal satisfies the unavailable-unlock acceptance path while preserving current scope approval.

### Policy signed by the Administrator — continuation after "done"

The human subsequently replied **"done"** after the private-terminal signing action. At `2026-10-14T12:45Z`, the root independently found the exact approved policy/precheck unchanged, verified the original policy signature as `jpiquot@itaneo.com` under `hexalith-recovery`, and found two matching policy/signature upload entries. Original signature SHA-256: `7f5dc8431113f6f5a993ed7cefda5a427673a3334fff2a380d8a1a3eab715f0e`. The earlier refusal/receipt remains historical. The conditional third task above is now the active work: independently re-read the exact immutable provider versions with the validator credential, revalidate current source/trust/tool/policy-age/window/isolation gates, and proceed through the authorized retained 4.0 sequence until a real failure or missing input. Do not rerun completed policy preparation or allocate another recovery RID. A signature and locally recorded readback alone are not acceptance.

Root also inspected current-user-owned, owner-only standard `/tmp/ssh-*/agent.*` sockets and the current agent environment; none is usable. Later cleanup/manifest/proofs/gate/validation signatures may therefore need the Administrator's same private-terminal action. This is missing credential access, not another scope-approval requirement. Do all authorized recovery/preparation independent of that future signature and stop only at the actual signed-record prerequisite; never pretend to have signing access or collect passphrases in chat/logs. If a signing credential path or owner-only agent socket is supplied later, verify its approved key identity/custody before using it. Keep the approved tool bytes unchanged. Retain raw capture/restore diagnostics encrypted in restricted custody and publish only sanitized outcomes.

Create a new immutable operator continuation receipt binding original policy/signature plus fresh provider readback and actual sequential command/results. Preserve prior refusal and preparation receipts. After successful Memories restore and clean drain recheck, use the existing approved resume immediately so the intake is not left paused while waiting for later signatures. On failed/uncertain recovery, stop and leave any paused state to the recorded incident owner; provide the exact observed state, failure and approved recovery/resume decision needed. At a normal later signing prerequisite, prepare the actual required unsigned record(s), give their exact guarded signing action and preserve approval; no repeat policy or scope question. Even full successful 4.0 recovery does not authorize 4.1/node/etcd mutation or retirement and cannot close Timesheets 3.6.

Continuation acceptance: Given the current approval, when exact-byte prerequisites pass and protected signing access is available, then only the described 4.0 scope executes with authentic signatures/readback and truthful outcomes. Given unavailable signing unlock or any failed dependent gate, when the operator continuation runs, then it records the exact failure, issues zero capture/quiescence/restore requests, preserves historical evidence, retains scope approval and supplies the concrete credential-unlock/signing action. Scope approval and a successful signer alone never prove fresh recovery or deployed acceptance.

### Failed OIDC reference — authorized investigation and separate incident preparation

The approved sequence stopped at `kc_oidc.py`: exit 0, but `allPass=false` and `tokenRoleClaimsEqualLive=false`, with a null live claims digest. The public master-realm endpoint is closed under accepted Story 4.2. Preserve the failed artifact SHA-256 `014463ef76fd99431f6c268edbc41274b5031157f683a1630011956cb5738578` and all original approved tools/signatures. Source workloads and protected storage identities remain unchanged; only `recovery-4-0-kc` and the temporary CNPG watch extension remain. No OpenBao/Memories operation followed, and Memories intake was never paused. The removed `.kcverifier` scratch file must not be recreated by automatic bootstrap or a credential mutation.

Authorized next work is read-only investigation and offline preparation, not operational continuation past the failed gate:

- Seal the stopped-run receipt and exact current isolated target/controller identities in restricted custody. Retain the historical failed proof and command diagnostics.
- Independently diagnose the same-client live/restored claims via the accepted loopback-only private native Keycloak path, with explicit regular static kubeconfig/context and source/target identity checks. Keep client secrets, tokens and any existing isolated verifier credential only in memory. A read-only SQL lookup of the existing isolated verifier secret is permitted; do not create/reset any credential, alter a realm, reopen a public route, or use executable authentication hooks. Publish only statuses, digest comparisons and sanitized outcomes. Close every temporary port-forward and fail on redirects, unexpected listeners, malformed output or unknown acceptance fields.
- Prepare a separate exact-byte read-only OIDC helper outside the 37-file approved tool bundle. Preserve all eight original acceptance checks and the unchanged claims-shape algorithm; select only the private source endpoint, read the existing isolated verifier credential without mutation, enforce identity/custody/failed-input bindings, and return nonzero for any failed/unknown check. Diagnostic output must be a distinct create-only record, never overwrite or promote the failed original. An investigative all-pass result is not recovery acceptance or incident authorization. Verify meaningful negative cases for mismatch, unavailable live reference, changed input and nonzero failure; keep the implementation small.
- Prepare the exact next incident-owner action, binding original approval, failed evidence, corrected helper/output hashes and the actual retained target. Explain whether accepting this correction and proceeding on that exact target is possible, versus an explicit abort/cleanup decision. Include the minimal offline proof-consumer variant needed to read the distinct corrected OIDC record: the original `proofs.py` currently reads the failed canonical filename. Preserve its acceptance logic and every approved original byte; bind the unchanged failed original, corrected helper/output and explicit incident decision before the variant can consume a replacement reference. Do not silently overwrite or rename the original failure or claim that a diagnostic has fixed the existing consumer. No retry of the operational sequence, original-record replacement, cleanup, watcher change or later-system mutation may run until the Administrator supplies the concrete incident decision for reviewed changed bytes. Reuse the existing policy/window/roles; do not ask for the original scope again. Append a distinct truthful checkpoint after offline preparation, keeping 4.27 in-progress, 4.1 closed and Timesheets 3.6 open/FAIL.

### Exact OIDC incident acceptance — current operational continuation

The human replied **"Accept the OIDC correction and continue 20261014t112353z."** This accepts the reviewed `INCIDENT-ACTION.md` SHA-256 `652894ca35acad46b24fbb4579e57565e5bf35c4df4975ff9c6920126318dd2f`, final pending decision SHA-256 `820ec36a92aa279dc41d14bb7009852cd197e73efbf625aa1b6daaa6634a4936`, and all named helper/diagnostic/target bindings. The root recorded a new create-only actual decision at `/home/administrator/hexalith-retirement-investigation-evidence/20261014t131927z-s427-private-oidc-correction/incident-decision.json`, SHA-256 `28b45cc0a30de866ad6fc7946256c966897cef3a21265e645404111eab5906c5`, at `2026-10-14T14:36:09.940957+00:00`. The pending drafts, sealed preparation, failed original and 37 original tools remain intact. Earlier preparation-only prohibitions above describe historical state; this exact incident acceptance now permits the reviewed correction and continuation on the retained target within the existing 4.0 approval/window/roles. It grants no new retirement, 4.1 mutation, upgrade, Rancher or Timesheets deployment/acceptance authority.

The root independently executed the reviewed **full native read-only incident guard** with the actual decision/digest. It passed exact source/retained-target/protected namespace/PVC/PV bindings, current policy signature/age/window, absent other restore targets and the extended watcher. Recorded policy age was 10,589.784 seconds, within 86,400. This supplied zero operational mutation requests and no recovery acceptance. Recheck the full guard in a new restricted run receipt before the first resumed command; use its approval-only mode for later decision checks after authorized new targets exist or cleanup removes them. Never edit any reviewed correction byte or original tool after this acceptance.

The human subsequently answered the actual C3 operational-input question **"Freeze announced for this run"**, confirming the question's stated freeze of direct Memories operator/automation API calls and no operator-token issuance until the recorded resume. Root retained create-only `/home/administrator/hexalith-retirement-investigation-evidence/20261014t144239z-s427-accepted-oidc-continuation/memories-c3-freeze-announcement.json`, SHA-256 `a18e0b84b0af5642ac1028be38e84f36503ccfe3e1f03cbe5545a61081a73629`, with the actual answer/question provenance. The C3 input is now supplied; recording it performed no intake pause. Before the later Memories phase, verify these exact owner-only bytes and the preceding recovery checks, then use the accepted one-final-pre/census/pause/drain sequence. Earlier pending-C3 paragraphs describe state before this response. Keep the freeze active through any failed/uncertain step; after approved successful resume, record and announce its end truthfully.

Current implementation tasks:

- Record and preserve this exact acceptance and fresh preflight in a unique owner-only continuation directory, with a sanitized repository receipt. Retain every earlier packet/source/archive/input digest. Preserve frozen intent, original production tasks, legacy baseline and bound retirement/maintenance/execution bytes; record actual current VCS identity separately. Keep all raw command/result diagnostics encrypted to the pinned Administrator recipient and credentials/tokens only in memory or established protected custody.
- Follow the accepted `INCIDENT-ACTION.md` argv/order sequentially through the missing Keycloak isolation/target-identity checks, original OpenBao capture/transfer/isolated-target/restore/verify/isolation/identity, then the corrected split Memories sequence and immediate conditional resume, isolated cleanup and later signed-record prerequisites. Create a new local encrypted sequential command wrapper/receipt, preserving the original sealed failed-run wrapper. Reverify exact approved input/custody/policy-age/window/decision bindings before dependent operations; explicitly unset `PYTHONOPTIMIZE`. Require actual semantic results, not process exit zero, including isolation/all-checks, transfer hashes/RPO, restore HTTP/raft checks, quiescence/restart/census, restore/identity/resume/reconciliation and cleanup absence/retention fields. Do not retry a failed/unknown step or dispatch any further dependent operation after it. Collect only read-only state and prepare a concrete incident action if a new failure occurs.
- The accepted action requires an **actual Administrator C3 freeze announcement** before any Memories intake pause. The root has asked for this missing operational input asynchronously while independent Keycloak/OpenBao work proceeds. Do not fabricate that announcement from scope approval or the incident-acceptance reply. If it remains absent, stop before Memories pause, keep intake unchanged, and give the precise announcement text/owner/channel needed; no repeat scope approval is required. Prefer waiting to write the one final Memories pre/census until the freeze announcement is actually available, so approved inputs are not overwritten. Once the owner supplies it, retain its actual message/provenance in new create-only custody and continue within this same approval. Never issue a Memories operator token/API session during the freeze. After successful restore/isolation and a clean drain recheck, use the existing approved resume immediately; do not leave intake paused for signatures. Failed/uncertain operations keep paused state under incident-owner decision.
- Continue until a real failure or missing signed/manual input. Signing unlock is still unavailable unless a verified approved-key agent/socket is explicitly supplied. At the actual cleanup/manifest/proof/gate/validation signature prerequisite, finish all authorized independent preparation, verify the actual unsigned record and give the guarded exact private-terminal signing command. Do not request scope approval again or modify signed records. A bounded safe noninteractive signing attempt is allowed only when warranted by newly available custody; do not repeat the already-known protected-key refusal just to rediscover it. Independently verify exact original signatures and immutable validator readback before each dependent stage. After signed cleanup, use the separate approved `proofs_private_oidc.py` and its exact incident-decision guard instead of the original failed OIDC reference; retain signed correction provenance. Required non-dry validation, honest M1/M2 and all eight required signed records remain acceptance conditions.
- Append a distinct truthful outcome checkpoint to the handoffs/story/spec and seal this new continuation evidence. Report actual completed authorized commands, zero **further** dispatches after any failure, current preserved source/target/intake state and the precise remaining owner input. Keep 4.27 in-progress, 4.1 closed and Timesheets 3.6 open/FAIL. Reuse existing decisions; no original recovery or incident correction approval question remains pending.

## Active operational-prerequisite investigation — 2026-10-14

The latest human instruction resumes this existing spec to advance the first operational prerequisite blocking a **fresh source-bound retirement plan**. The earlier offline continuation below is historical scope/evidence; its run-specific prohibitions do not replace this instruction. Preserve its completed packet and receipt. Current authorization covers read-only investigation of the already named source and local private evidence plus reversible offline preparation. Production mutation, capture/quiescence/restore, signing or publication requires an established approval whose exact scope actually covers the proposed action. Reuse recorded Administrator decisions within their scope; never broaden October 1's run-specific signing delegation, Story 4.2's waiver, the maintenance dates or fixture qualification into current retirement authority. No Git staging/commit, target discovery or change to executor, bound procedure, historical maintenance, frozen intent, default-deny providers or story acceptance is needed.

Implement only these new continuation tasks; the original operational tasks remain pending:

- [x] Investigate the latest checkpoint/receipt and the three existing evidence roots for current 4.0 signatures/validation/readback, 4.1 external-etcd/node recovery, accepted console closure, native access and approved signing/custody inputs. Read Story 4.0's final-run tools, existing private staged tool sources and October 7/8 Story 4.2 decisions. Distinguish actual accepted closure from absence of the executor's exact `console-closure.json`. Inspect credentials/configuration metadata without printing secret content. Read-only native GETs on the known `jpiquot@local` target and read-only historical provider validation may run if their exact transport/configuration can be safely established; refuse executable authentication hooks or unapproved signing. Record precise inspected scope and any transport failure. Do not invent current acceptance from old results.
- [x] Add `eng/cluster-management/NEXT-OPERATOR-ACTION.md` with the ordered gate assessment, the first unmet prerequisite, exact actionable local/conditional operator commands verified against retained tool sources, required non-secret input paths/identities, accountable owner, secure way to supply missing inputs and measurable acceptance evidence. Include existing reusable decisions and their limits. Prefer the concrete first prerequisite action over restating the entire retirement sequence; keep later commands linked to unchanged `STAGING-PREREQUISITES.md`/`RETIRE-KUBESPHERE.md`. Require fresh 4.0 recovery rather than extending historical timestamps. If exact current recovery/capture/signing scope or private unlock input is missing, prepare the command packet but do not dispatch the dependent operational steps.
- [x] Append links and truthful new checkpoint evidence to `eng/cluster-management/STAGING-PREREQUISITES.md`, `eng/timesheets-deployment/staging-dependency-handoff.md`, this spec and the existing 4.27 story. Preserve historical content and the old receipt. Verify documented Bash syntax, unchanged bound files and the relevant existing preparation tests; no new implementation-mirroring tests are needed for documentation. Run the existing offline preparer once with a new unused external packet ID after final documentation bytes settle. Keep a separate sanitized unsigned new verification receipt outside the consumed source set; inspect checksums/modes/archive and closed fields, and clearly separate any read-only observations from the offline preparer's zero-remote behavior. Keep 4.27 and Timesheets 3.6 in-progress/FAIL and 4.1 closed. Do not rerun unchanged fixtures or claim whole-story acceptance.

Acceptance for this continuation: Given the current evidence and reused decisions, when the handoff is read, then it identifies the first unmet prerequisite and supplies commands that match retained tool interfaces with exact input owners and acceptance requirements. Given missing exact operational authorization or unlock/custody input, when preparation completes, then no dependent operational mutation/signing occurs and the blocker is explicit. Given local packet publication, then historical evidence and bound execution bytes remain unchanged, custody/checksums pass and every operational gate stays closed.

Read-only census clarification: current authorization also covers necessary bounded pod execs of inspected read-only Redis INFO/SCAN/count queries to obtain a fresh Memories census. Keep authentication inside the pod, raw observations in private custody, and publish only sanitized counts/digests. An executable transport hook, unresolved credential authority, mutating domain action or inconsistent census stops that dependent investigation; it does not permit quiescence/capture/restore or signing. Record the actual census interface/lineage or the precise reason a fresh census cannot be fetched.

Offline preparation clarification: after verifying the retained staged manifest and inspecting the `new` branch, run `final-run-order.sh new` once to allocate/copy/checksum the new owner-only 4.0 tools bundle. This local allocation is already within the human's reversible offline scope and needs no further permission. Bind its exact RID/tools path and measured checksums in the handoff and receipt, with policy/capture/signing still pending and unapproved. The `policy` branch uploads to the provider and must not run without its established exact current scope. An empty unsigned tools bundle supplies no fresh recovery proof or approval.

Concrete approval preparation clarification: in the allocated fresh 4.0 bundle, run the inspected `precheck.py` with only validator reads/local output and then `policy.py` for an unsigned local policy. Do not invoke the uploading composite `final-run-order.sh policy`, upload helpers, signing or capture/restore/quiescence. Bind the resulting exact private policy/precheck bytes to the existing October 7–31 dates, conversation incident channel and acknowledged Administrator roles; dates/roles need no new selection. Preserve the already sealed first investigation packet/receipt/supplement and use one distinct final packet ID after corrected documentation settles, with each ID invoked once.

## Authorized continuation — 2026-10-14

This run resumes **reversible local preparation only** for Timesheets staging. The current human instruction excludes retirement, upgrades, deployment and domain mutations. Complete the preparation tasks below; the original production execution/acceptance tasks remain pending and are outside this run's authorization. Preserve the frozen intent, current executor/shared-module/driver/procedure bytes, historical maintenance, receipts, retained `jpiquot` authority, Timesheets default-deny providers and Story 3.6 `in-progress`/FAIL. Do not sign, publish externally, stage, commit, run remote commands or discover another target. Existing target: `jpiquot@local`.

Initial investigation: the requested `eng/timesheets-deployment/staging-dependency-handoff.md` was absent here; concurrent workspace activity subsequently supplied its preserved local copy. Read the existing source at `/home/administrator/projects/hexalith/timesheets/references/Hexalith.Platform/eng/timesheets-deployment/staging-dependency-handoff.md`, retain its exact bytes/digest as external handoff input and document this provenance. It reports dated native reads at 2026-10-14T06:43:46Z (server 1.34.9, absent staging namespaces/Gateway API); this run performs no live observation. Its extended window ending 2026-10-31T23:00:00Z grants no approval.

Local `retire.code_binding` still matches the 20261006t091552z audit. The real `retire.validate_rehearsals` accepts private `/home/administrator/hexalith-management-evidence/rehearsal/20261006t074119z-s427-catalog` and `.../20261006t074119z-s427-namespaces` against the exact `_bmad-output/implementation-artifacts/evidence/epic-4/4-26/20261004t085143z-census/inventory.json`. Verify every file in both private manifests and retained two-recipient readback records; this is checksum/retained-receipt verification, not fresh decryption, off-node acceptance or current source qualification. Existing receipts bind the historical source inventory; a new census must be compared and, as the existing runbook requires, source-bound fixtures renewed before the final plan. Do not rerun fixtures in this local-only preparation run.

Inspected roots: `/home/administrator/hexalith-{management,recovery,upgrade}-evidence`. Sole current local 4.0 gate is historical `4-0/20261001t061620z/gate/backup-gate.json`, expired 2026-10-02T06:16:52Z. Its original signed validation/proofs and 4.1 `20261001t075120z-backup-verified` point/restore/node records remain historical. New 4.1 `20261014t065220z-preparation` and `20261014t070550z-preparation` are unsigned not-run placeholders. No exact-named retirement-policy/console-closure/retirement-approval record was found in these roots. Signature presence is not signature validation or approval. Private trust root/principal, native static config, Administrator recipient, readback identity, signing scope and current approved freshness policy remain unselected; never infer them from synthetic keys or old recovery trust files.

Preparation tasks for this run:

- [x] `eng/cluster-management/prepare_retirement.py` — provide an offline-only, stdlib local packet preparer. No subprocess/network/signing/retirement dispatch. Read explicit local handoff, historical inventory, exact catalog/namespace manifests and recovery root metadata; reuse only pure existing code/receipt validators, retain complete immutable preparation source bytes and input lineage. Create a unique external owner-only packet (directories 0700, files 0600, checked SHA256SUMS), refusing repository/recovery/input destinations, existing IDs and symlink custody. Keep every operational field unobserved/null/not-run with `signed=false`, `mutationAuthorized=false`, live gate closed. No `plan.json` or pass-labelled operational records may be fabricated. Preserve sources and fail before publication on malformed required input. Metadata audit must distinguish untrusted record claims from measured local integrity and report exact inspected scope.
- [x] `eng/cluster-management/test_prepare_retirement.py` — meaningful tests for no command dispatch, refusal/preservation of unsafe or existing custody, source/archive/checksum lineage and inability of historical/passing/signed-placeholder metadata to open any gate.
- [x] `eng/cluster-management/STAGING-PREREQUISITES.md` — give executable local preparation command and concrete conditional operator command proposals for first native census, sequential namespace/catalog/fresh-node qualification, second fresh receipt-bound plan and original signature verification, using known retained tool paths where verified. Keep unresolved private parameters explicit and fail-closed; commands that sign or contact production require the separately approved scope and are not run here. Name all BACKUP_FILES/GATE_FILES, namespaces/principals, exact evidence fields, two distinct planning IDs and future execution ID, digest bindings, independent access/health/4.2 closure/recovery and exact remaining blockers. Refer to the unchanged bound retirement handoff for future armed execution. Explain that every bound-byte change forces renewed fixtures, exact approval and final plan; historical receipts/window do not establish current approval. Carry all later Timesheets owner/release/infrastructure/provider/source/deployed-acceptance gates unchanged.
- [x] `eng/timesheets-deployment/staging-dependency-handoff.md` — create a local continuation pointer (absent before this run) with external input provenance, packet/command/evidence links, closed gates and Story 3.6 FAIL; do not copy other checkout history as observations by this run.
- [x] Existing 4.27 story/spec — record new local packet evidence, verification and exact unresolved operator inputs without marking original production tasks or 4.27/4.1/Timesheets acceptance complete. Do not edit the pre-existing unrelated dirty files. Execute the preparer once with final bytes and inspect its private modes, all checksums and retained source archive; publish only a deliberately sanitized local unsigned receipt if useful. Verify the relevant test suite and unchanged bound execution/procedure/maintenance bytes.

Preparation acceptance: Given absent current approval/proofs, when the local preparer runs, then it emits only a checksummed unsigned closed-gate packet and concrete conditional commands, with zero remote calls/signing/mutation and truthful historical evidence limits. Given changed or unsafe input/custody, when preparation is attempted, then it refuses without overwriting prior evidence. Given completed local preparation, when the handoff is evaluated, then 4.27 remains in-progress, 4.1 closed and Timesheets 3.6 open/FAIL with exact missing operator evidence.

## Original execution code map

- `eng/cluster-management/rehearse.py` — pure `dependency_plan`, `validate_allowlist`, content/transition/phase guards and `Fixture.retire_phase`; reuse guards, separate fixture transport from production transport. Keep source credentials out of kind.
- `eng/cluster-management/rehearse_catalog.py`, `rehearse_namespaces.py` — exact catalog, seven-namespace and fresh-node fixtures; rerun after executor/shared-code changes.
- `eng/cluster-management/qualify.py` — explicit native census and encrypted raw exports; refresh before planning. `evidence.py` owns immutable two-recipient attempts but currently publishes only to 4.26.
- `eng/kubernetes-upgrade/README.md`, `prepare.py` — 4.1 recovery record contracts; `prepare.py` inspects metadata only, so it cannot validate signatures or approve recovery.
- `eng/cluster-management/RETIRE-KUBESPHERE.md`, `README.md` — retirement procedure, retained objects and operator handoff; preserve hashed `eng/kubernetes-upgrade/MAINTENANCE.md`.
- `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-close-public-admin-exposure-and-anonymous-registry-reads-plan.md` — 4.2 is in progress; closure requires independent external denial evidence.

## Tasks & Acceptance

**Execution:**
- [x] `eng/cluster-management/rehearse.py` — extract transport-independent phase execution and preserve all exact deletion, transition, namespace-finalizer and full-content guards for fixture and production use.
- [x] `eng/cluster-management/retire.py` — add explicit native context/tool/credential inputs, fresh census and plan construction, independent preflight evidence validation, exact signed approval binding, default non-mutating mode and an explicitly armed production path; record every request/phase and stop at the first refusal.
- [x] `eng/cluster-management/evidence.py` — support immutable 4.27 private attempts and sanitized publication without changing 4.26 receipts; encrypt/read back raw before/after inventories, commands and diagnostics.
- [x] `eng/cluster-management/test_retire.py` and existing fixture tests — exercise stale gate/approval, drift, conflict, unexpected deletion, retained authority, protected namespace/storage and failed health paths; verify zero requests before a complete gate and fail-closed mid-phase behavior.
- [x] `eng/cluster-management/retire.py`, `test_retire.py` — resolve the approved Lease handoff limit through exact signed-plan identity/content bindings and monotonic-renewal guards; preserve strict comparison for unbound objects and the shared post-controller manager Lease transition, verify renewed execution baselines during assessment, and test both accepted renewal and every refusal boundary.
- [ ] `eng/cluster-management/RETIRE-KUBESPHERE.md`, `README.md` — document exact command inputs, plan/approval handoff, per-phase stop/recovery and post-retirement checks. Rerun catalog, seven-namespace and fresh-node fixtures with final executor/shared-module bytes; bind receipts to the fresh production plan. **Local documentation and exact-byte fixtures are complete; the fresh production plan binding is pending.**
- [ ] `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-retire-kubesphere-without-changing-workload-data-plan.md`, `../../../archive-v6/sprint-status.yaml` — record current gate and attempt evidence; mark done only after signed production preservation and retirement acceptance. Hand fresh post-retirement recovery inputs to 4.1. **The local checkpoint is recorded; live retirement/acceptance and the recovery handoff remain pending.**

**Acceptance Criteria:**
- Given an approved plan bound to current identities and exact rehearsed bytes, when the production executor runs, then every requested deletion is within the approved phase allowlist and each phase proves protected identities/bindings unchanged before the next request.
- Given completed phases, when retirement is assessed, then the old console and manager runtime/admission references are absent, public console access is denied externally, native administration and authenticated Keycloak/OpenBao/Memories/Forgejo outcomes pass, and the signed result names retained archive objects and incidents.
- Given any missing prerequisite or failed/unobserved outcome, when the handoff is evaluated, then 4.27 remains incomplete and 4.1's upgrade gate stays closed.

## Implementation Notes

- 2026-10-14 offline preparation: [local operator prerequisites](../../../../../eng/cluster-management/STAGING-PREREQUISITES.md) provide an executable stdlib preparation command and conditional exact first-census, sequential seven-namespace/catalog/fresh-node, second-plan and original-signature-verification proposals. All preparation task deliverables are implemented; original production tasks below remain pending. The [separate unsigned local audit](../../../../implementation-artifacts/evidence/epic-4/4-27/20261014t100941z-s427-reviewed-preparation/verification.json) records final packet inspection/test results without being a consumed source. Packet ID `20261014t100941z-s427-reviewed-preparation` has external owner-only custody under `/home/administrator/hexalith-retirement-preparation-evidence/`, complete immutable preparation source bytes and historical manifest/export lineage. Signed recovery originals/signatures stay in existing private custody; only their measured path/digest/signature-presence lineage and explicitly untrusted metadata summaries are retained in the new packet. The exact external handoff SHA-256 is `b12758d8a528a876314e7d49b02a864530fc1a7852f40818701ee0f8f789ef38`. Concurrent repository activity supplied the existing local Timesheets handoff, so its history was preserved and only a continuation pointer appended. No new live observation, fixture rerun, decryption, off-node acceptance, plan, signing, retirement, upgrade, deployment, domain mutation, external publication, Git staging or commit is supplied. Unselected private trust/principal/static-config/recipient/readback/signing/freshness inputs and fresh accepted 4.0/4.1/4.2/native-access/health/first-census/source-bound-fixture/final-plan/exact-approval evidence remain concrete operator blockers. 4.27 stays `in-progress`, 4.1 closed and Timesheets 3.6 open/FAIL; retain `jpiquot` and all default-deny and later owner gates.

- Resume checkpoint: [20261006t091552z-s427-resume-verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261006t091552z-s427-resume-verification/verification.json) reran all 253 cluster-management tests with no skips and audited every acceptance-matrix covering test. The actual `retire.validate_rehearsals` again accepted the unchanged final-byte catalog and namespace receipts; all 905 catalog and 98 namespace private-manifest files matched their checksums, including 846 and 85 encrypted exports and their retained two-recipient readback receipts. No fixture or decryption was repeated in this audit because execution bytes remain unchanged. Frozen intent, baseline `MAINTENANCE.md`, historical removal scope and retained authority passed comparison. Local metadata still shows an expired 4.0 gate and no exact-named current retirement-policy or console-closure record in the inspected retained roots. The unsigned local receipt supplies no production observation, plan, approval or acceptance; 4.27 remains `in-progress` and 4.1 stays closed.
- `PhaseExecutor` shares the existing reviewed guards between kind and the explicit native production transport. Production dispatch independently checks action kind, approved phase root, UID/resourceVersion and exact named-finalizer body; it stops at the first refusal. Protected and retained state, source/tool/credential/trust/code/evidence identities and gate expiry are checked before subsequent requests.
- Immutable planning custody names a different future execution attempt. Original signatures and exact plan/receipt/procedure/allowlist/outage/owner/window bindings precede arming. A separate read-only assessment requires new signed postflight health/external-denial/recovery inputs and exact Administrator acceptance; successful deletion alone keeps the story open and the 4.1 gate closed.
- Continuation verification: all **253** cluster-management tests passed with no skips, including all 73 retirement tests and the two new original-exception/custody-refusal checks. Verbose output is retained at `/tmp/story-4-27-final-suite.log`; [current-byte local audit](../../../../implementation-artifacts/evidence/epic-4/4-27/20261006t085341z-s427-verification/verification.json) records its checksum and every matrix row's actual passing test. A fixture timeout now retains its original exception, stack, exact command and partial output only in encrypted custody. Diagnostic custody refusal still seals a failed receipt and performs exact owned-resource cleanup; no command retry or phase-guard relaxation was added.
- Current-byte seven-namespace qualification [20261006t074119z-s427-namespaces](../../../../implementation-artifacts/evidence/epic-4/4-27/20261006t074119z-s427-namespaces/qualification.json) passed with seven exact UID/resourceVersion-bound PUTs, zero Namespace DELETEs, protected identity/storage/canary preservation, 85 verified encrypted exports and successful cleanup. Sequential full catalog/fresh-node qualification [20261006t074119z-s427-catalog](../../../../implementation-artifacts/evidence/epic-4/4-27/20261006t074119z-s427-catalog/qualification.json) passed the 118-object catalog check and 90 controller-cleared cleanup finalizers, all 19 retirement phases with 471 exact baseline removals and 46 retained CRDs, and fresh-node external-etcd restoration. The source node was destroyed before restore; fresh node/member identities, every baseline/CRD UID and canary readback passed. Restored KubeSphere runtime checks passed. All 846 encrypted exports were read back for both recipients, and source, restored-node and aggregate cleanup passed. These are synthetic, isolated fixture outcomes, with no independent off-node custody or production acceptance.
- The real `retire.validate_rehearsals` accepted both complete authoritative private manifests against the current executor, shared module, driver, imported-module, procedure and source-inventory bytes. [current-byte local audit](../../../../implementation-artifacts/evidence/epic-4/4-27/20261006t085341z-s427-verification/verification.json) also verifies every private checksum, unchanged frozen intent and unchanged baseline `MAINTENANCE.md`. The pure historical source planner found 2,596 resources, 19 phases, 482 proposed deletions and seven namespace interventions, with all five retained authority objects outside the removal scope. This uses the historical 4.26 census and creates no fresh production plan. The earlier unmocked synthetic native census `20261005t144246z-s427-native-census` and actual Lease observation below retain their original byte identities and prior meaning.
- Superseded attempts stay immutable: [20261005t142929z-s427-catalog](../../../../implementation-artifacts/evidence/epic-4/4-27/20261005t142929z-s427-catalog/qualification.json) stopped after 18 phases and originally failed cleanup; separate [conservative cleanup recovery](../../../../implementation-artifacts/evidence/epic-4/4-27/20261005t155006z-s427-fixture-cleanup/cleanup-recovery.json) and [read-only cleanup verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261005t155136z-s427-cleanup-verification/cleanup-recovery.json) retained the exact cleanup and proved owned-resource absence without altering that failure. [20261005t155319z-s427-catalog](../../../../implementation-artifacts/evidence/epic-4/4-27/20261005t155319z-s427-catalog/qualification.json) passed all 19 retirement phases but stopped on the third fresh-node CRI sandbox stop; cleanup passed. The [retained-image timeout probe](../../../../implementation-artifacts/evidence/epic-4/4-27/20261005t165533z-s427-cri-timeout-probe/observation.json) established the two-second CRI default; only exact fresh-node sandbox stops now use an explicit 30-second CRI bound within the unchanged 120-second subprocess bound. [20261005t170204z-s427-catalog](../../../../implementation-artifacts/evidence/epic-4/4-27/20261005t170204z-s427-catalog/qualification.json) failed closed on a command/custody error after 15 phase receipts, with 614 verified encrypted exports and successful cleanup. Its original exception was not retained, so the root cause remains unestablished. Its [matching namespace attempt](../../../../implementation-artifacts/evidence/epic-4/4-27/20261005t170204z-s427-namespaces/qualification.json) passed. All superseded full-fixture current-match flags are false; no failed attempt is relabelled as successful.

- Remaining operational work: fresh native production plan bound to final-byte receipts, accepted 4.2 closure, fresh signed production 4.0/4.1 recovery/readback and matching node/configuration, separate exact execution approval, actual production retirement/preservation and signed postflight acceptance/4.1 recovery handoff. No production attempt was armed or run; story and sprint remain `in-progress`.

- **Measured operability gate:** the historical census includes 13 Leases. The retained [synthetic native observation](../../../../implementation-artifacts/evidence/epic-4/4-27/20261005t105545z-s427-lease-handoff/qualification.json) requested a 12-second pause and measured a 15.205-second response interval: the Node-Lease UID and every other desired-content field stayed unchanged while `spec.renewTime` and its full desired-content digest changed. Both actual command/results remain in four encrypted exports with verified two-recipient readback. This immutable observation records the pre-continuation strict-handoff limit. The approved continuation now permits only explicit signed-plan native Lease renewal with every other desired field fixed, validated monotonic/nonfuture time and the unchanged qualified manager checkpoint. The renewed [actual synthetic Lease pair](../../../../implementation-artifacts/evidence/epic-4/4-27/20261005t145105z-s427-lease-handoff/qualification.json) requested 12 seconds and measured a 15.151-second response interval. The real new binding/content validator accepted monotonic renewal on the same UID with every other desired field unchanged, no mutation authority, zero requests and no production plan; five encrypted/read-back exports retain both commands/results and the binding model. Its preceding generic-list-wrapper harness refusal remains a separate immutable failed outcome. This closes the measured local handoff limit under the approved binding contract; all production prerequisites and exact-attempt approval remain required.

- Local prerequisite metadata inspection found the retained 4.0 gate `20261001t061620z` expired at `2026-10-02T06:16:52Z`, and 4.1 records remain historical `20261001t075120z-backup-verified`. No current console-closure record, retirement policy or exact execution approval was found in the inspected retained roots. This read-only local discovery checked metadata/signature-file existence, performed no cryptographic signature validation and made zero remote operations; these historical records supply no current execution gate.

## Spec Change Log

- 2026-10-14: Completed only the authorized reversible offline preparation continuation, with immutable source archive/checksum lineage, zero command dispatch and fail-closed unsafe/historical input tests. Kept the frozen intent and original production execution/acceptance tasks unchanged and pending. Packet/test digests and inspection outcomes live in the separate unsigned local audit; concurrent unrelated repository changes are preserved.

- 2026-10-06: Revalidated unchanged software and complete current-byte private fixture manifests in the [resume checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261006t091552z-s427-resume-verification/verification.json). Refreshed local verification and gate metadata without changing frozen intent or executor/procedure bytes. Production prerequisites and acceptance remain pending.

- 2026-10-06: Continued implementation without changing frozen intent. Preserved original encrypted fixture failure diagnostics, renewed exact-byte namespace/catalog/fresh-node qualification, and completed the current local audit. Fresh production planning, prerequisite acceptance and exact execution approval remain pending.

- 2026-10-05: User replied "I approvce" after the documented Lease-renewal operability gate and pending 4.27 work. Continue implementation with the narrow signed-plan Lease-renewal exception above. Fresh production prerequisites and exact-attempt approval remain required. Existing qualification receipts retain their original byte identities; renew final-byte fixtures after this change.

## Review Triage Log

### 2026-10-14 local preparation review

All retained patch findings below are resolved. The parent inspected the corrections and reran the full suite: 284 tests passed with no skips, including 31 preparation tests and all frozen matrix covering tests. The original production tasks and acceptance remain pending. This review covers the current authorized preparation diff; unrelated historical changes since the preserved legacy baseline are outside this continuation.

| Finding | Verdict | Evidence and route |
| --- | --- | --- |
| Blind 1: manifest ciphertext absent from both receipt lists | medium | The final set guard compares only the two receipt lists; a manifest-covered ciphertext can bypass stanza/readback checks. Patch: include the manifest ciphertext set in that existing equality. |
| Blind 2: existing custody below writable ancestors | medium | The existing-root branch omits ancestor write checks, and its reversed ancestry predicate cannot select an ancestor. Patch: apply the existing custody safety rule to every ancestor, allowing sticky shared parents. |
| Blind 3: ancestor replacement between path check and open | low | Descriptor-relative traversal could further protect against an owner-controlled path substitution. The ancestor permission correction prevents replacement by other users in accepted custody; the remaining scenario requires the owner to concurrently replace its own private paths. Reject: this is not ordinary use of this local operator packet and descriptor plumbing adds substantial complexity. |
| Blind 4: private source modes dropped during final reread | medium | The final source loop calls read_source without its original privacy requirement; same bytes at 0644 can pass. Patch: recheck rehearsal input privacy and custody before publication. |
| Blind 5: selected project can archive a different preparer | medium | Retired code is compared to actual module files, but prepare_retirement.py itself is not. Patch: compare the retained preparer source with the actual executing file. |
| Blind 6: Git pointer-file checkouts are refused | low | The helper explicitly requires a local Git directory and refuses before allocating output. This run uses the existing standalone checkout, verified directly with git rev-parse. Reject: supporting additional worktree/submodule provenance is a new branch of behavior unnecessary for this operator run. |
| Blind 7: os.walk errors are silently omitted | medium | os.walk has no onerror callback; a PermissionError can yield absent-record counts and a completed packet. Patch: refuse on traversal error. This occurrence is introduced by the new preparer even though a related issue exists in the older deferred ledger. |
| Blind 8: added metadata/signatures are missed before publication | medium | The final check rechecks known records only, so a newly added matching record or signature is not compared. Patch: recheck the same exact-name metadata scope before allocating output. |
| Blind 9: validator can read different bytes from archived receipts | medium | validate_rehearsals performs its own reads; a replacement/restoration can leave returned receipt hashes different from captured bytes. Patch: compare returned manifest/record hashes with the captured source bytes. |
| Blind 10: partial output can claim preparationComplete | medium | The destination and attempt record appear before all records and checksums finish. Patch: validate serialization before allocation and publish only a completely checked staging packet into the exclusively reserved final directory. Preserve incomplete staging evidence on failure. |
| Verification gap: nested metadata inventory lacks regression coverage | medium | Existing tests place records at roots only; the review's root-only walk mutation still passes all sixteen tests. Patch: cover realistically nested records/signatures and their published count/path/digest lineage. |
| Verification other: unreadable subtrees disappear | medium | Independently demonstrated the same missing os.walk error handling as Blind 7. Patch with that shared correction; preserve the existing deferred ledger. |
| Edge 1: ciphertext set mismatch | medium | Independently demonstrated the same omitted-manifest ciphertext as Blind 1. Patch with the shared set equality. |
| Edge 2: traversal error | medium | Independently demonstrated the same silent subtree omission as Blind 7. Patch with the shared refusal. |
| Edge 3: writable ancestor | medium | Independently demonstrated existing 0700 custody beneath a nonsticky 0777 parent as Blind 2. Patch with the shared ancestor check. |
| Edge 4: overflowing metadata number fails after partial publication | medium | json.loads accepts 1e999 as infinity and canonical serialization refuses it only after attempt.json is written. Patch: validate serialization before allocating any published output and retain no false complete packet. |


### 2026-10-15 Timesheets independent offline preparation review

All three review layers returned before triage. These findings concern the current offline packet; the operational gate always remains closed. The original production acceptance matrix, frozen intent, legacy baseline and in-progress status are preserved. Corrections implement the existing offline refusal requirements without an execution mode. Original candidate bytes and failed checks remain in private custody.

| Finding | Verdict | Evidence and route |
| --- | --- | --- |
| Timesheets B01 | medium | patch: Document and actual target bindings require zero host mounts; guard and positive fixture require three. Align the current schema with the documented topology. |
| Timesheets B02 | medium | patch: Guard omits PID/IPC/device/capability/no-new-privileges assertions promised by the procedure. Require them for both isolated targets. |
| Timesheets B03 | medium | patch: Source current-observation flag, node UID and CA fingerprint are not required. Explicit historical or missing measurements must refuse. |
| Timesheets B04 | medium | patch: Authority current-lineage/custody fields are ignored and fingerprints use truthiness. Require typed identities and exact accepted custody/lineage. |
| Timesheets B05 | medium | patch: Only final approval window is tested; retained attempt window and record containment are omitted. Validate both. |
| Timesheets B06 | medium | patch: Final acceptance reference does not prove separately required pre-capture scope approval. Add a distinct bound approval checked before record chronology. |
| Timesheets B07 | medium | patch: Future retainUntil alone accepts less than the required 30 days from creation. Bind creation, retention API agreement and interval for records and payloads. |
| Timesheets B08 | medium | patch: Payload digest/readback checks omit exact endpoint, bucket, region and object key/prefix. Require destination/version lineage. |
| Timesheets B09 | medium | patch: Nonempty list does not establish completeness of the eleven existing local tool roles. Require each role and exact file binding. |
| Timesheets B10 | medium | patch: Cleanup checks omit source temporary, child-process and mount absence. Require those explicit outcomes for owned resources. |
| Timesheets B11 | medium | patch: Image, engine/context/daemon and capacity qualification are not checked. Require measured identifiers and explicit qualification. |
| Timesheets B12 | medium | patch: Original launcher inherits Python startup hooks. Preserve it as historical and supply a create-only reviewed launcher using -I -S -B with exact hash checks. |
| Timesheets B13 | low | patch: Deep JSON can raise uncaught RecursionError and reads are unbounded. Bound metadata size and sanitize parser resource refusals. |
| Timesheets E01 | medium | patch: Same verified topology mismatch as B01; independently filed source/mount declarations do not fix inconsistent schemas. |
| Timesheets E02 | medium | patch: Same verified isolation omission as B02; network=none does not establish host namespace/capability isolation. |
| Timesheets E03 | medium | patch: Truthiness admits whitespace/non-string authority/source identities and unknown writer identity. Require typed nonempty values. |
| Timesheets E04 | medium | patch: node.archiveSha256 lacks an independent digest-format check; matching null plaintext digests can pass. Require a SHA-256 value. |
| Timesheets E05 | medium | patch: Same verified 30-day retention omission as B07. |
| Timesheets V01 | medium | patch: Pre-verified test gap: bypassing either verification-receipt or immutable-readback check leaves all 13 tests passing. Add complete-envelope negative cases with rehashed references. |
| Timesheets V02 | medium | patch: Same independently verified zero-versus-three mount contradiction as B01. |
| Timesheets O01 | medium | patch: Original private bindings pin earlier guard/tests/procedure hashes. Preserve originals and create a reviewed revision after source stabilization; no original timestamp or operational record changes. |

## Design Notes

Approved Lease continuation: build explicit private plan bindings for existing native Lease UIDs, API identity/name/namespace, the original valid renewal time and a complete desired-content digest excluding only `spec.renewTime` (with the same existing status/server-bookkeeping normalization). Execution validates nonfuture, monotonic time and every other desired field against those bindings. Recheck retained Lease content during preservation rather than skipping all Lease desired fields. Seed the execution's private reviewed baseline only from the freshly validated objects so the unchanged shared manager Lease checkpoint still checks its exact post-controller transition. Assessment must verify the encrypted execution-before baseline against the same signed-plan bindings. No wildcard, blanket content exclusion, new Lease mutation, or expiry bypass is permitted. Old plans without renewal bindings retain their strict behavior. Document the explicit bindings in the operator handoff and rerun full catalog/fresh-node and seven-namespace qualification sequentially with settled final bytes; retain superseded attempts truthfully.

Use the established absolute retained-tool input contract consistently: resolve or refuse relative tool paths before hashing and execution so the recorded executable and the invoked executable are identical. Add a focused refusal/binding test for a relative basename that could otherwise resolve through PATH. Settle all changes and meaningful checks before renewing the long fixtures.

Renew the read-only synthetic native Lease observation with the settled executor. Validate its two actual samples through the real signed-plan Lease binding/content validator and retain a sanitized outcome proving monotonic renewal accepted, all other desired fields unchanged, and zero mutation requests or new mutation authority. Keep source credentials out of the fixture and preserve earlier immutable observations.

The renewed isolated restore stopped on the third fresh-sandbox stop with CRI `DeadlineExceeded`; the retained-image probe measured a two-second `crictl` default and no configuration timeout override. Set an explicit `--timeout 30s` only for stopping each exact listed sandbox in the fresh rollback node. Preserve the existing 120-second subprocess bound, validated node/sandbox identities, first nonzero-exit refusal and exact owned-resource cleanup. Verify that a stop failure permits no later sandbox stop or node-input/snapshot replacement. Settle the module and tests, then renew seven-namespace and full catalog/fresh-node qualification sequentially because the shared module bytes changed. Preserve the failed retirement/restore attempt and its successful cleanup; change no production phase guard or frozen intent.

The production executor must call the same reviewed phase guards as the synthetic fixtures through a separately injected native client. Its only mutation mode requires a verified, attempt-specific approval after the final plan and exact-byte fixture receipts exist. A stopped partial deletion is an incident requiring a new decision, never an automatic rollback.

## Verification

**Commands:**
- `python3 -m unittest discover -s eng/cluster-management -p 'test_*.py' -v` — latest resume run: 253 tests pass with no skips in 10.661 seconds; full output retained at `/tmp/story-4-27-resume-suite.log`. Its checksum and passing matrix tests are recorded in the [resume checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261006t091552z-s427-resume-verification/verification.json).
- `git diff --check HEAD` — no whitespace errors.

- [current-byte local audit](../../../../implementation-artifacts/evidence/epic-4/4-27/20261006t085341z-s427-verification/verification.json) passed actual current-byte `validate_rehearsals`, complete private-manifest/readback verification, historical source-scope validation, the 253-test matrix audit, frozen-intent comparison and baseline maintenance preservation. The earlier [local audit](../../../../implementation-artifacts/evidence/epic-4/4-27/20261005t104023z-s427-verification/verification.json) retains only its original prior-byte meaning. No audit supplies a fresh production gate.

**Matrix audit:** all covering tests ran and passed (`... ok`) in the 253-test verbose output; none was skipped. This verifies software behavior; live operational acceptance remains unobserved.

| Matrix row | Passing covering tests |
| --- | --- |
| Approved attempt | `test_shared_phase_execution_and_real_plan_to_execute_handoff` |
| Stale or incomplete prerequisite | `test_stale_approval_is_zero_mutations`, `test_missing_recovery_or_console_gate_is_zero_mutations`, `test_caller_verified_flag_cannot_replace_actual_signature` |
| Bound Lease renewal | `test_bound_node_lease_renewal_accepts_signed_handoff_without_lease_mutation`, `test_manager_checkpoint_object_get_refuses_nanosecond_regression_below_observed_floor`, `test_bound_lease_holder_drift_after_accepted_delete_stops_further_requests`, `test_assessment_accepts_validated_renewed_execution_baseline_and_later_renewal` |
| Partial retirement | `test_conflict_stops_first_request_without_retry`, `test_unexpected_protected_deletion_stops_before_next_request`, `test_recreated_controller_stops_before_next_request` |
| Completion | `test_signed_postflight_and_exact_administrator_acceptance`, `test_failed_post_retirement_health_leaves_acceptance_and_hop_closed` |

**Manual checks (if no CLI):**
- Inspect exact signed approvals, independent external denial, fresh recovery/readback and authenticated production outcomes before recording completion.


## Operational-prerequisite continuation checkpoint — 2026-10-14

Completed this continuation's local/read-only deliverables only. The
[next operator action](../../../../../eng/cluster-management/NEXT-OPERATOR-ACTION.md)
names concrete unsigned fresh recovery tools bundle `20261014t112353z`, created
with the retained offline `new` interface, and its exact current scope/signing/
protected-unlock blocker. All 37 staged tool checksums match; no operational
record, policy upload or approval is supplied by allocation. Commands preserve
the signed/uploaded-policy guard and split the retained Memories substeps so
its fresh census binds the one actual pre record before pause/capture.

At the current clock, historical provider/source validation returned FAIL
(641/648 pass, seven age/staleness failures, zero skips; all 553 objects freshly
reread with matching bytes). Eleven historical signatures verified against
retained historical recovery trust. Static `jpiquot@local` reads observed
v1.34.9 and expected absent console Ingress, without accepting the recovered
independent native path. Two bounded read-only Memories execs observed Redis
three keys/no tenant-registry or active workflow/reminder counts and FalkorDB
zero keys/graphs; raw outputs remain privately encrypted without readback.
Story 4.2's accepted October 7 closure and October 8 GC follow-up are reused
within scope; narrow current console/master-path GETs were not routed, discovery
returned 200 and public DNS matched, without accepting independent external
vantage/authenticated OIDC or supplying the exact signed retirement record.

The unchanged preparer and 31 existing preparation tests passed locally. New
packet `20261014t112004z-s427-prerequisite-investigation` retains final consumed
source bytes after documentation settles. A separate owner-only supplemental
packet retains the new action document and exact retained-tool/read-only
lineage; its digest and actual packet/source/mode/checksum/Bash/preservation
outcomes are in the
[separate sanitized unsigned verification receipt](../../../../implementation-artifacts/evidence/epic-4/4-27/20261014t112004z-s427-prerequisite-investigation/verification.json).
Actual read-only observations are separate from the offline preparer's zero
remote/signing/mutation behavior. No original execution/acceptance task is
completed. Historical packets/receipts, frozen intent, bound execution/procedure/
maintenance and unrelated dirty files remain preserved. Keep 4.27
`in-progress`, 4.1 closed and Timesheets 3.6 `in-progress`/FAIL.


## Final current-policy preparation checkpoint — 2026-10-14T11:40:42Z

Separate retained read-only `precheck.py` and local `policy.py` prepared actual
unsigned policy bytes in fresh RID `20261014t112353z`. No uploading composite,
signature, capture, quiescence or restore was dispatched. The
[next operator action](../../../../../eng/cluster-management/NEXT-OPERATOR-ACTION.md)
binds exact policy/precheck hashes and separately deliberate signing; a needed
refresh allocates a new bundle rather than overwriting this one. Existing
October 7–31 dates, conversation incident channel and Administrator roles
remain reusable within their scope. The missing approval binds this prepared
RID/policy to those decisions and the exact current capture/signing procedure.

Final offline packet `20261014t114108z-s427-current-policy-preparation` and
[separate unsigned verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261014t114108z-s427-current-policy-preparation/verification.json)
retain corrected final consumed sources and separately private policy/action/
tool/read-only lineage. The earlier `20261014t112004z-s427-prerequisite-investigation`
packet/receipt/supplement are unchanged historical checkpoints; both IDs were
used once. Relevant existing tests/Bash checks and unchanged frozen/operational/
execution/procedure/maintenance bytes are verified without rerunning fixtures.
All original operational tasks and live gates remain pending/closed: 4.27
`in-progress`, 4.1 closed and Timesheets 3.6 `in-progress`/FAIL.


## Current approved recovery signing outcome — 2026-10-14

The Administrator's **“I approve”** is retained in immutable owner-only
`20261014t120527z-s427-approved-recovery-signing` custody and the
[sanitized scope receipt](../../../../implementation-artifacts/evidence/epic-4/4-27/20261014t120527z-s427-approved-recovery-signing/scope-approval.json).
It binds the exact prepared policy/precheck/handoff/tools to the existing
October 7–31 dates, conversation incident channel and acknowledged roles.
Current VCS identity is `8580eb64ac8a9ac3c025dd6c7f64aa6f39ce5cbb`; the
legacy baseline/frozen intent remain unchanged. Scope permission persists.

All exact-byte/tool/trust/public-fingerprint/policy-age/window guards passed;
safe native static configuration and the same cluster UID/v1.34.9 were reread
with two bounded GETs. No signing agent or protected unlock was available.
The exact approved `./sign.sh policy/recovery-policy.json` attempt, with no
controlling terminal/askpass, stdin `/dev/null` and a 20-second bound, returned
255 without timeout because protected-key unlock is unavailable. No signature
or uploads ledger appeared and publication was not reached. Raw diagnostics
are encrypted privately. Zero capture/quiescence/restore or retirement/upgrade/
deployment commands followed. The
[separate unsigned outcome verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261014t120527z-s427-approved-recovery-signing/verification.json)
binds the actual refusal, archive/mode/checksum and preservation checks.

The [handoff's current approval checkpoint](../../../../../eng/cluster-management/NEXT-OPERATOR-ACTION.md#current-approval-retained-protected-signing-access-required--2026-10-14)
supplies the exact private-terminal signing action and preserved approval
reference. Request only protected signing access, not repeat scope approval.
Fresh authentic signature/provider readback precedes any approved capture;
fresh signed restore/cleanup/non-dry validation, M1/M2 and recovery acceptance
still remain pending. Previous packets/receipts/policy bytes and bound
execution/procedure/maintenance are preserved, with no fixture/test rerun or
Git staging/commit. 4.27 stays `in-progress`, 4.1 closed and Timesheets 3.6
open/FAIL; no original production task or whole-story acceptance is completed.


## Approved recovery strict stop — 2026-10-14T13:11:55Z

The Administrator completed private-terminal signing of exact policy RID
`20261014t112353z`. The original signature and two exact immutable provider
versions verified, including fresh validator readback, unchanged policy/precheck/
37 tool files/trust, current age/window, safe static native transport, source
identity/readiness and absent isolated targets. The prior signing refusal and
all preparation packets retain their historical meaning and exact bytes.

Twelve approved top-level commands then ran sequentially through the retained
Keycloak OIDC helper. Current Backup phase was `completed`; the isolated
PostgreSQL restore became Ready and all ten database/canary comparisons matched.
The isolated Keycloak app and temporary verifier bootstrap succeeded. The OIDC
helper returned process exit zero but recorded **`allPass=false`**:
`tokenRoleClaimsEqualLive=false`, with a missing live claims reference. Its
isolated client-credentials login returned 200 and seven of eight OIDC/admin/
count checks passed. The unchanged helper requests its live reference token
from `https://auth.tache.ai/realms/master/protocol/openid-connect/token`;
it does not record that reference request's HTTP status. This is a failed
acceptance check, not proof of a particular unrecorded HTTP failure or complete
recovery. The sequence stopped on that semantic result, with no retry.

At the stopped-state read, all four protected namespace UIDs, all 15 source
PVC UIDs/bindings and 15 PV UIDs/claim references were unchanged. Source
Keycloak/OpenBao/Redis/FalkorDB were ready; Memories MCP remained 2/2 and was
never paused. Only isolated `recovery-4-0-kc` remains, with namespace UID
`dafd75fd-65b7-4650-ab2a-7e0993bd68f1`, a new isolated PVC/PV and ready DB/app.
The CNPG watcher remains `keycloak,cnpg-system,recovery-4-0-kc`; other approved
restore targets are absent. Its temporary writer credential copy remains
inside that isolated namespace, pending the incident decision. The local
verifier scratch secret was removed by the retained helper. No later isolation,
OpenBao, Memories, cleanup, records/proofs/gate/validation or signing command
was dispatched. No retirement, upgrade or Timesheets deployment ran.

**Next required input:** the Administrator, as recorded incident owner, must
decide how to handle this preserved isolated target/watcher and the missing
live-reference prerequisite before any operational retry or cleanup. The
existing recovery-scope approval, October 7–31 dates, this conversation as
incident channel and roles persist; do not request them again. Do not rerun
`new`, `precheck.py`, `policy.py`, the uploading policy composite or the failed
helper automatically; do not change the approved/bound tools, reopen the
public master route or weaken the comparison. Fresh recovery remains
unaccepted; 4.27 stays `in-progress`, 4.1 closed and Timesheets 3.6 open/FAIL.

New immutable operator custody is
`/home/administrator/hexalith-retirement-investigation-evidence/20261014t125138z-s427-approved-recovery-run`.
It retains encrypted command/result and stopped-state diagnostics without a
recipient-decryption claim, exact original input/readback bindings, actual
sequential results, failure and protected-state checks. The separate
[sanitized unsigned verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261014t125138z-s427-approved-recovery-run/verification.json)
binds local integrity/preservation; it supplies no signed accepted recovery or
production-retirement gate. Bound retirement execution/procedure/maintenance,
frozen intent, original production tasks and older receipts remain preserved.


## Private OIDC investigation; exact incident action pending — 2026-10-14

The sealed strict-stop attempt retains all twelve completed authorized
Keycloak commands and zero further dependent operational dispatches. Its
failed canonical OIDC artifact remains unchanged, SHA-256
`014463ef76fd99431f6c268edbc41274b5031157f683a1630011956cb5738578`.
This mid-sequence failure followed an actual completed backup/partial restore;
the older zero-capture refusal describes the earlier unavailable-key gate.

Separate authorized investigation through explicit static `jpiquot@local` and
accepted loopback-only private source administration obtained source/restored/
existing-verifier HTTP 200, equal same-client claims digests and all eight
unchanged checks true. It read the existing isolated verifier credential with
bounded READ ONLY SQL and kept credentials/tokens only in memory. Both started
forwards terminated and listeners were absent. Distinct create-only diagnostic
SHA-256 is `38e70fa5cc0f48bcc40884dd0e62d3a04284190cb052aa29f41e503afa2249d7`;
this is investigation, not fresh accepted recovery or incident authorization.
The public master route remains closed and the failed original/37 approved
tools/policy/signature/old receipts remain intact.

The prepared private packet is
`/home/administrator/hexalith-retirement-investigation-evidence/20261014t131927z-s427-private-oidc-correction`.
Its `INCIDENT-ACTION.md` and create-only `incident-decision-final-pending.json`
(`incidentApproved=false`) bind the original approval/failure, corrected
helper/diagnostic, separate guarded proof consumer and actual retained target.
The concrete next owner decision is acceptance of those changed exact bytes
and continuation on the existing target, first replaying missing Keycloak
isolation/target identity. Original `proofs.py` still reads the failed canonical
file; the separate variant supplies only a guarded distinct reference plus
signed-proof provenance, with original acceptance logic byte-identical.
Seventeen meaningful offline tests pass, including changed-input/claims,
unknown/false checks, unavailable reference, create-only output, uncertain
forward cleanup and exact prospective/pending incident-decision boundaries.
No operational proof, isolation, later-system, cleanup or watcher change ran.

This is an incident decision, not repeat original recovery-scope/window/role
approval. Reuse those existing decisions within their narrow scope. A partial
abort needs a separate cleanup packet: unchanged full `cleanup_check.py`
assumes all three isolation records, which are absent, so no executable abort
is advertised. The retained target/watcher remains under the Administrator
incident owner. Keep 4.27 in progress, 4.1 closed and Timesheets 3.6 open/FAIL;
no retirement, upgrade or Timesheets deployment/acceptance is implied. The
[separate unsigned verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261014t131927z-s427-private-oidc-correction/verification.json)
retains exact action/source/checksum/preservation lineage without promoting
the diagnostic to recovery acceptance.


## Accepted OIDC continuation, resumed Memories and unsigned cleanup — 2026-10-14

The Administrator's actual **“Accept the OIDC correction and continue 20261014t112353z.”** decision is retained; original recovery scope, destination, October 7–31 maintenance dates, this conversation as incident channel and acknowledged Administrator incident/recovery/outage roles remain within their existing limits. No repeated scope or incident decision is pending. The supplied **“Freeze announced for this run”** C3 announcement enabled the single final Memories pre/census and approved pause/drain/capture sequence.

The new continuation completed 32 authorized bounded top-level commands with passing actual semantic gates: fresh full incident preflight; retained Keycloak isolation/identity; OpenBao snapshot, immutable transfer/readback, isolated restore and all 10 verification checks; the split paired Memories physical capture/readback/isolated restore and all 17 verification checks; each system's complete isolation/identity; immediate conditional Memories resume; guarded original cleanup; protected-source/watcher and actual cleanup-signing preflight reads. The older 12-command run and its failed canonical OIDC record remain unchanged. The accepted distinct all-eight-check diagnostic is consumed only by the future guarded proof variant; no failed record was overwritten or promoted.

Memories resumed at **2026-10-14T15:18:55Z** with MCP 2/2 ready, both source readiness probes HTTP 200/Healthy, a clean drain recheck, zero pending/in-flight/missing/duplicate work and an unchanged stream. The actual freeze end was announced in this conversation. Both source stores restarted and retained their comparable censuses/AOF health; the approved zero-tenant/zero-graph baseline supplies no logical verifier-pass claim. All three recorded isolated target namespace UIDs, all six target PVs and temporary credential/seal copies are absent. The CNPG controller identity is unchanged and `WATCH_NAMESPACE=keycloak,cnpg-system`. Fresh reads preserve the four protected source namespace UIDs and all 15 PVC/PV bindings. Host-directory removal was inferred from OpenEBS PV deletion; no node-directory inspection was claimed.

The actual cleanup record is **unsigned**, SHA-256 `3ae690daad23e6a0f028ab28ca023ba9a04d4c72f810d9129b117125d08d5b78`, and binds cleanup-check SHA-256 `ac945fb40b695e147f2e6e4dc2a9af5a8fcdb8ecb79fc0c2a814c1d6de997778`. The immediate remaining input is **the Administrator's protected signing access** for that reviewed exact record. [Concrete guarded protected-terminal signing action](/home/administrator/hexalith-retirement-investigation-evidence/20261014t144239z-s427-accepted-oidc-continuation/NEXT-PROTECTED-SIGNING-ACTION.md) binds 99 inputs, exact approved policy/precheck/tool/trust/incident bytes, actual cleanup and fresh native checks. The known noninteractive key refusal was not repeated. Authentic signature verification and fresh exact-version validator readbacks must pass before the separate guarded records prerequisite, original manifest and approved external proof consumer can run. No cleanup signature, manifest/proof writing, backup gate, non-dry final validation or later signatures was dispatched by this continuation at the recorded barrier.

Current read-only M1 preparation matched both live Redis/FalkorDB run IDs to the approved post-copy restart. The Administrator's current GET-only M2 investigation at **2026-10-14T15:32:00Z** enumerated all IAM policies/groups stably, found the sole approved writer policy with exact three permission sets/recovery-project scope and no group membership, and verified the exact current bucket policy's allowed writer actions with no delete/retention/legal-hold rights. The owner-only M2 v2 receipt SHA-256 is `08d587bb85da790b5bbb245eca259ec6ee15cf3d2ea1b27a952d707108dab32b`; encrypted raw readback and the first false local resource-syntax check/correction remain preserved. No IAM write/delete attempt occurred. Neither preparation is the later honest Administrator M1/M2 final-validation attestation; all eight required authentic signatures, immutable readbacks and final non-dry validation remain required.

The [separate unsigned continuation receipt](/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/evidence/epic-4/4-27/20261014t144239z-s427-accepted-oidc-continuation/verification.json) binds owner-only encrypted events, exact source archive, authentic approval, observed resume/freeze-end, provider/IAM read-only receipts and the current signing action. Earlier packets/receipts/archives, original 37 tools, frozen intent, original production Tasks & Acceptance, legacy baseline and bound retirement/procedure/maintenance bytes remain preserved. Concurrent unrelated deferred-work/spec-1-6 edits are retained as workspace activity, with private current snapshots and truthful digest drift; they are not consumed recovery inputs. Unchanged fixture/test suites were not rerun for this operational checkpoint; actual semantic/native gates, syntax, custody, archive and preservation checks supply the current evidence.

This completed recovery work supplies no accepted fresh backup gate, retirement plan/approval, independent native break-glass recovery, attempt/plan-bound signed console closure, 4.1 external-etcd/node recovery, upgrade, Rancher or Timesheets deployment/activation. **4.27 remains in-progress, 4.1 closed and Timesheets 3.6 open/FAIL.**


## Recovery validation resume — 2026-10-15

The current user explicitly resumes the latest recovery checkpoint for bundle `20261014t112353z`: check whether cleanup is signed; if pending present the existing protected-terminal action; authenticate actual signatures, obtain current exact immutable readbacks, check freshness, and finish the previously approved recovery validation only until an actual failed/unknown prerequisite. Reuse the original scope, accepted OIDC incident correction, October 7–31 window, conversation incident channel and Administrator roles. Preserve all historical failures and original bound bytes. Retirement, node/etcd mutation, upgrades and Timesheets deployment/activation still require their separate exact approvals. No Git staging, commit, branch, dependency update or fixture rerun is requested.

The owning repository is `/home/administrator/projects/hexalith/platform`; resolve this spec's `{project-root}` there. Initial read-only inspection found the cleanup signature now present and authentic under the pinned Administrator key, with original cleanup/policy bytes unchanged. The 99-file unsigned signing barrier differs only in its uploads ledger, as expected after signing; never rerun its unsigned-only guard or signing action against an existing signature. Independently inspect exact upload entries and verify current immutable validator readbacks before dependent work. The existing `records_prerequisite.py` and accepted external OIDC proof variant are the retained continuation interfaces. Read their actual guards and the original final-run/signing/validator interfaces before any dispatch. At 2026-10-15T08:40:30Z the policy was still within its 86,400-second limit (prepared 2026-10-14T11:40:42Z). Do not extend timestamps or allocate a replacement RID automatically.

Current continuation tasks:

- Preserve this run's exact initial custody and append new sequential encrypted diagnostics/receipts without altering earlier sealed packets. Current private run: `/home/administrator/hexalith-retirement-investigation-evidence/20261015t084153z-s427-signed-cleanup-resume`; `initial-preservation.json` binds the initial tracked sources. Keep current source revisions separate from legacy baseline.
- Verify the exact reviewed cleanup/policy originals, authentic signatures, original 37 tools, public trust identity, approved incident/source/custody, safe static native transport, current window/freshness and actual provider versions. Use only necessary read-only checks before records prerequisites. Any unexpected input drift or failed/unknown result stops dependent dispatch and is preserved.
- After successful authentic cleanup/readback gates, run the retained manifest and exact accepted guarded external proof consumer sequentially. Prepare required actual unsigned records and guarded protected-terminal signing actions at each missing signature barrier. Newly available verified signing custody may be used only within the existing exact authorization; never collect a passphrase in chat, repeat known unlock refusal, silently sign for the Administrator, or fabricate M1/M2. Advance through manifest/proof signatures, backup gate, final non-dry validation and honest final M1/M2 only while authentic prerequisites actually hold. A signed cleanup alone does not complete recovery.
- Record exact command exits and semantic results plus the next unresolved prerequisite for Timesheets Story 3.6, with local checks and source preservation. Append truthful checkpoint sections to this spec, the existing 4.27 story, operator/staging handoffs and a separate sanitized unsigned repository receipt. Leave all original production tasks pending, 4.27 in-progress, 4.1 closed and Timesheets 3.6 open/FAIL. Do not claim unexecuted tests or acceptance.

The latest user instruction is authorization to complete this recovery continuation within the already approved scope; it is not a request to repeat scope/window/role selection or to approve a new spec. An unavailable signing credential or required honest manual attestation is a concrete external prerequisite, not renewed scope approval.


## Signed cleanup and concurrent unsigned records reconciled — 2026-10-15

At **2026-10-15T08:49:13Z**, this continuation independently authenticated the
unchanged original policy and cleanup signatures and freshly read their four
exact immutable provider versions with the validator credential. All hashes,
byte counts, AES256, COMPLIANCE and retention checks passed. Policy age was
76,105 seconds against 86,400; its earliest deadline remains
**2026-10-15T11:40:42Z (13:40:42 Europe/Paris)**. The maintenance window does not
extend freshness. No new scope/window/role approval is pending.

Separate concurrent custody `20261015t084001z-s427-signed-cleanup-continuation`
created the manifest at 08:45:16Z and three unsigned passing restore proofs at
08:46:19Z. Those stages were not dispatched by this continuation. Their actual
receipt/digest bindings, all 73 manifest local files, three proof results,
RPO/isolation/expiry and accepted OIDC-correction provenance independently
matched. Its manifest records 4,714 provider-version readbacks by that run;
this continuation freshly reread only the four policy/cleanup versions. The
failed original OIDC artifact and original 37 tools remain unchanged. Fresh
native reads preserve four source namespace UIDs, all 15 PVC/PV bindings and
CNPG identity/watch scope; isolated targets, their storage claim references
and temporary credential/seal copies are absent.

This run's new prerequisite command exited 1 without timeout at 08:46:02Z,
while the external records stage was progressing. Its exact stderr remains
sealed encrypted; no recipient decryption or particular original error is
claimed. No dependent stage was dispatched after that stop. A later offline
provider-disabled diagnosis refused the now-existing proof; that later error
does not establish the original failure. The subsequent authorized read-only
reconciliation passed and performed no remote write or record replay.

The immediate prerequisite is the Administrator's own signatures/publication
of the **existing manifest and three proofs**, using the verified
[guarded protected-terminal action](/home/administrator/hexalith-retirement-investigation-evidence/20261015t084001z-s427-signed-cleanup-continuation/NEXT-PROTECTED-SIGNING-ACTION.md)
(SHA-256 `a4cb7d9ce0ff2ccc51332e93bb4ab5525fc42a0417b2a20de0fd3b39d7873bfe`).
Its exact guard passed local-only checks with zero remote requests; its Bash
block passed syntax validation. Full terminal guard/signing was not invoked
and the known unlock refusal was not repeated. All four signatures, the gate
and final validation were absent at reconciliation. Authenticate actual
signatures and fresh immutable versions before any dependent gate; later gate
signing, non-dry validation and honest current M1/M2 remain required. Preserve
an expired attempt rather than changing timestamps or repeating completed
captures/restores/cleanup.

New owner-only custody `20261015t084153z-s427-signed-cleanup-resume` retains the
initial sources, stopped event, encrypted native diagnostics and distinct
read-only reconciliation. The [separate unsigned verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261015t084153z-s427-signed-cleanup-resume/verification.json)
records exact hashes and preservation checks without accepting fresh recovery.
Prior text and concurrent progress are preserved. No unchanged fixture or test
suite was rerun. Original retirement tasks remain pending: **4.27 in-progress,
4.1 closed and Timesheets 3.6 open/FAIL**. No retirement, node/etcd mutation,
upgrade, Rancher, Timesheets deployment/activation or Git staging/commit ran.


## Fresh signed 4.0 accepted; next recovery prerequisite prepared — 2026-10-15

Recovery `20261014t112353z` passed fresh signed acceptance at
**2026-10-15T11:27:34.340622Z**, valid only until
**2026-10-15T11:40:42Z (13:40:42 Paris)**. All eight original Administrator
signatures authenticate, and a separate validator independently reread all
**16 exact immutable record/signature versions**, matching bytes, hashes,
AES256 and COMPLIANCE retention. The actual non-dry validator completed at
11:12:03Z with **4,809/4,809 checks passing, zero failures/skips**, including
**4,714/4,714 manifest versions**. Actual M1 at 11:14:28Z matched both live
post-copy run IDs; M2 at 11:16:14Z confirmed the complete current writer
IAM/group and bucket-policy restrictions through GET-only evidence. The
Administrator's authentic final validation signature attests those manual
steps. Its record version is `1792063538323774`, signature version
`1792063538589066`; the signed validation SHA-256 is
`b269db6ab85f3a99d27560742921f0192d41925d9a3fe2bebd3adc95c6b234ae`.

The delegated manifest/three-proof signatures and eight uploads completed at
11:01:09Z; the temporary signing agent was stopped. The unchanged gate was
assembled once at 11:03:34Z and then signed by the Administrator in the
protected terminal, followed by the single non-dry validation and final owner
signature. No completed capture, restore or cleanup was repeated. The failed
original OIDC record, accepted distinct correction, all 37 original tools and
all 143 checksum-covered previous-checkpoint files remain unchanged. Earlier
pending receipts retain their dated meaning; this checkpoint resolves those
signing barriers. No repeat scope/window/role approval was requested.

After acceptance, the unchanged offline 4.1 preparer created a new private
packet `20261015t112841z-post-40-recovery-prerequisite`: 16 unsigned original
records, checksum manifest, exact read-back archive of 13 source files and a
separate acceptance/lineage supplement. Its own metadata-only/unvalidated
claims and closed gates were preserved. Preparation made **zero remote
requests** and expanded no operational authorization. The first missing
prerequisite is fresh production external-etcd recovery with a matching
isolated restore and encrypted off-node node/configuration recovery, plus
fresh independent private native/break-glass proof. The retained October 1
scripts hardcode stale paths and were not run. The dated upgrade targets
remain unvalidated. The new handoff binds concrete evidence requirements and
current interface gaps; no node/etcd capture, decryption, new native grant,
retirement, upgrade, Rancher or Timesheets operation was dispatched.

Freshness ends at the deadline above regardless of the maintenance window.
Preserve all completed evidence after expiry; no timestamp change or replay
of completed captures/restores/cleanup can extend this acceptance. **4.27
remains in-progress, 4.1's operational gate closed and Timesheets 3.6
open/FAIL**. Later retirement/console/native/recovery/health/execution,
release/provider/source/deployed-acceptance and default-deny gates remain.

[Unsigned audit of actual signed recovery](../../../../implementation-artifacts/evidence/epic-4/4-27/20261015t110948z-s427-signed-gate-final-validation/verification.json); [next offline prerequisite](/home/administrator/hexalith-upgrade-evidence/evidence/epic-4/4-1/20261015t112841z-post-40-recovery-prerequisite/NEXT-PREREQUISITE.md). Frozen intent, legacy baseline and original production tasks remain unchanged.


### Current resumed scope — expired 4.0, guarded offline recovery preparation (2026-10-15)

This section records the user's current steering and is the sole active implementation scope for this build continuation. All earlier operational tasks and dated pending states retain their historical meaning; do not dispatch or complete them. Preserve frozen intent, original baseline and existing dirty workspace. No Git staging/commit/push. The full current HEAD is recorded independently in the new checkpoint. Story 4.27 remains in-progress, 4.1 operational gate closed and Timesheets 3.6 open/FAIL.

The root first verified all eight actual original 4.0 signatures and exact checkpoint hashes locally; recomputed earliest expiry from signed policy/manifest/cleanup/proofs as **2026-10-15T11:40:42Z**, basis `policy.preparedAt`; verified retained actual non-dry 4809/4809 checks, 4714 manifest versions and 16 retained independent immutable readbacks. Clock observation at 2026-10-15T14:08:06.988542Z is expired. New create-only private custody is `/home/administrator/hexalith-retirement-investigation-evidence/20261015t140709z-s427-expired-recovery-preparation`. Its `freshness-gate-closed.json`, `verify_expired_originals.py`, initial local harness stop and five-file pre-append archive are already created. Remote requests: zero. Do not replay this audit into existing outputs. Do not extend dates or replay completed capture/restore/resume/cleanup. Current provider freshness is not claimed.

Read fully: `eng/cluster-management/NEXT-OPERATOR-ACTION.md`, `eng/cluster-management/STAGING-PREREQUISITES.md`, `eng/timesheets-deployment/staging-dependency-handoff.md`, the checkpoint `../../../../implementation-artifacts/evidence/epic-4/4-27/20261015t110948z-s427-signed-gate-final-validation/verification.json` (relative to this spec directory), and `/home/administrator/hexalith-upgrade-evidence/evidence/epic-4/4-1/20261015t112841z-post-40-recovery-prerequisite/{NEXT-PREREQUISITE.md,preparation-lineage.json}`. Inspect relevant repository recovery contracts and retained historical scripts safely without printing secrets. Their four exact October 1 bytes must remain unchanged and never execute. The old preparer packet is sealed and must not be rerun or rewritten. Existing scope approvals, dates, roles, signing principal and destination decisions persist only within exact scope: 4.0 approval and four-record signing delegation do not authorize 4.1 production captures, decryption, restore, new grants or signing.

Implement only this cohesive offline preparation:

- [x] Prepare a concrete reviewable current-attempt guarded recovery procedure in `eng/kubernetes-upgrade/` and private attempt bindings in the new custody directory. Bind preparation lineage to `20261015t112841z-post-40-recovery-prerequisite`, distinguish historical observations from required current observations, and pin exact known source/target identities, endpoint/member/cluster/authority UIDs or fingerprints, private paths, allowed custody and tool hashes. Inspect existing data to resolve routine choices. Proposed target names/paths must be explicit and attempt-scoped, isolated/fenced and distinct from production; never imply they exist or were validated. Every still-unmeasured value or uncovered action must be an explicit closed operational blocker, never a guessed accepted identity. No generic command with stale October 1 paths. No production commands are run.
- [x] Specify source health/member revision and version/canary checks, fresh external-etcd capture/integrity, encrypted off-node snapshot readback by the distinct validator, matching fenced isolated restore and exact revision/hash/count/canary comparisons, owner/mode-preserving node/configuration archive and file inventory, immutable readbacks, recovered independent native/SSH and break-glass proof, authority independence from KubeSphere, exact signed records/namespace/trust and acceptance order. Pin all known tools, bounded timeout/stop behavior, target-only cleanup and absence evidence; stop without automatic production restore, grant or retry. Treat scopes unsupported by existing policy/IAM, recipient decryption/readback, recovered authority lineage and 4.1 signing/execution as explicit uncovered operational actions. Preserve failed OIDC and historical receipts.
- [x] Implement a small offline-only readiness guard and meaningful negative tests in `eng/kubernetes-upgrade/`. It must have no operational execution mode or credential loading. Refuse expired/future/unknown prerequisites, missing or mismatched approval and exact bindings, unsafe custody/symlinks, source/target collision or insufficient isolation, tool/hash drift, unsigned/unverified record or readback mismatch, wrong recovered authority/dependency, and incomplete cleanup. Test a wholly synthetic valid baseline to ensure failures are substantive; never change actual evidence timestamps to make it pass. Actual current attempt must refuse and produce no remote or mutation behavior. Do not write tests mirroring a trivial implementation; verify the safety boundaries and side-effect absence.
- [x] Append current truth to the five tracked handoff/story/spec documents without rewriting historical paragraphs. Add a sanitized checkpoint at `../../../../implementation-artifacts/evidence/epic-4/4-27/20261015t140709z-s427-expired-recovery-preparation/verification.json` under the implementation-artifacts directory. Record exact procedure/bindings/test/source hashes and full current VCS identifier, audit limitations, checks actually run, uncovered actions and unchanged closed story/gate status. Seal the new private packet with an exact checksum inventory after preparation. Preserve all earlier custody and record any real local preparation failures truthfully. No captures/restores/decryption/signing/new grants/infrastructure changes are authorized by preparation. No unchanged broad suite reruns.

Acceptance for this resumed preparation: Given authentic but expired signed 4.0 records, when current offline readiness is evaluated, then it refuses dependent live work, preserves historical acceptance and uses the unchanged earliest deadline. Given the exact next-prerequisite lineage, when preparation completes, then concrete source/target/tool/custody/signing/readback/stop/cleanup requirements and every uncovered action are reviewable, no historical executable runs, and substantive safety-boundary tests pass offline. Given missing operational acceptance, the story and dependent gates remain open/closed as above. This preparation cannot complete the original live retirement acceptance matrix or close the story.


### Review Triage Log — current offline recovery preparation, 2026-10-15

All three required review layers inspected the retained current-scope patch. The complete legacy-baseline diff is retained separately because this continuation preserves historical implementation. The user requires `in-progress`; no review or metadata result changes that status. All eighteen findings are classified individually below before grouping. These are corrections within the requested procedure/guard contract; no live adapter, credential or mutation authority is added.

| Finding | Verdict | Route | Evidence and disposition |
| --- | --- | --- | --- |
| Blind 1 | medium | patch | Guard requires three readonly host mounts while procedure requires zero; exact conflicting predicates were read. Consistency can accept prohibited mounts. Align the closed topology and its tests. |
| Blind 2 | medium | patch | Target predicate omits the explicitly specified PID/IPC/device/capability/no-new-privileges/tmpfs profile, so contradictory declared metadata is ignored. Require the declared isolation profile; operational acceptance remains closed. |
| Blind 3 | medium | patch | node.archiveSha256 and decryptedPlaintextSha256 are compared without requiring a valid archive digest; two nulls compare equal. Reject unknown plaintext digest. |
| Blind 4 | medium | patch | Record/payload retention checks require only a future deadline, not thirty days from creation; payload metadata lacks retention API agreement. Enforce the documented creation/interval/readback fields. |
| Blind 5 | medium | patch | Source/target IDs are checked for truthiness; non-string identities can receive metadataConsistent=true. Require nonblank string identities and the required source node binding. |
| Blind 6 | medium | patch | Authority fingerprints use truthiness and metadata omits subject/binding/lineage agreement required by procedure. Reject malformed identities and incomplete declared native lineage. |
| Blind 7 | medium | patch | Independent age checks do not order source/capture/readback/rehearsal/cleanup or final acceptance timestamps. Require nondecreasing declared dependency events. |
| Blind 8 | medium | patch | Any nonempty tools list passes even when known required tool roles are absent. Require the complete declared local tool roles in current-attempt bindings and test omission with otherwise coherent metadata. |
| Blind 9 | medium | patch | The proposed tar argv recursively traverses inventoried directories, defeating an exact member list. Use a validated null-delimited nonrecursive member inventory and require uniqueness. |
| Blind 10 | medium | patch | At the deliberately unsealed candidate stage, four handoff/story appends and the sanitized checkpoint are still absent. Finish the already specified finalization task before publication; this finding supplies no operational authority. |
| Edge 1 | medium | patch | Same verified zero-host-mount/three-mount predicate mismatch as Blind 1; retain this independent finding and resolve with that correction. |
| Edge 2 | medium | patch | Same verified null node archive/plaintext digest equality as Blind 3. |
| Edge 3 | medium | patch | Same verified insufficient retention predicate as Blind 4; enforce duration from object creation rather than thirty days remaining at readback. |
| Edge 4 | medium | patch | An empty validator identity differs from a nonempty writer and matches empty readback claims. Require named nonblank distinct provider identities. |
| Edge 5 | medium | patch | Same verified truthy non-string source identity acceptance as Blind 5. |
| Edge 6 | medium | patch | Same verified ignored host PID/isolation fields as Blind 2. |
| Verification gap 1 | medium | patch | Pre-verified mutation evidence: all thirteen tests survive skipping non-approval record freshness because the timestamp test leaves stale dependent hashes/approval. Rebuild all bindings after changing timestamps and verify the intended freshness refusal. |
| Verification other 1 | medium | patch | Same verified topology mismatch as Blind 1, with baseline tests actively encoding three mounts and rejecting zero. Correct the positive baseline to the documented topology. |

Shared fixes group topology (Blind 1 / Edge 1 / Verification other 1), isolation profile (Blind 2 / Edge 6), archive digest (Blind 3 / Edge 2), retention (Blind 4 / Edge 3), and source identity (Blind 5 / Edge 5). All other verified outcomes retain distinct fixes. No finding is deferred and no intent or frozen-scope change is required. The unsealed candidate/source snapshot and actual first test result remain preserved.


### Current preparation isolation decision — concurrent writers, 2026-10-15

Validation encountered repeated changes to the newly introduced generic `eng/kubernetes-upgrade/recovery_readiness.py`, its tests/procedure and the shared new private packet from a writer outside this root's implementation task. Root has not edited those code files; implementation agent reported guard signature/schema changes during its scoped 19-test run. Separately, `guard-review-results.json` and an unexecuted-by-this-continuation `staged-docker-cli` custody copy appeared in the shared packet. Their contents are retained as concurrent unaccepted material; no origin, trust, daemon observation or operational acceptance is inferred. The original group-writable Docker executable remains blocked. Do not remove or overwrite concurrent work or kill a process.

To complete the authorized offline preparation with stable reviewable bytes, publish this continuation's final guard, focused tests and procedure under the unique attempt-specific directory `eng/kubernetes-upgrade/recovery-20261015t140709z/`, named `readiness.py`, `test_readiness.py` and `PROCEDURE.md`. Start from the implementation task's own coherent snapshot plus the eighteen classified review corrections. Preserve generic files and shared draft custody; they are not this continuation's accepted runnable handoff. Allocate unique private final custody for the exact reviewed bindings/action/checks/source archive and record its actual path and new checkpoint identifier. Do not extend or change any original proof timestamp. The original audit at 14:08:06.988542Z still closes freshness at 11:40:42Z. Update final handoff links to the attempt-specific procedure and record the concurrent stop/failure and source-preservation audit honestly. No operational scope expands and all original story/gate states remain unchanged.


## Isolated offline recovery closeout — 2026-10-15

The [attempt-specific guarded procedure](../../../../../eng/kubernetes-upgrade/recovery-20261015t140709z/PROCEDURE.md) and its local-only
`readiness.py` / `test_readiness.py` complete this continuation's reviewable
offline preparation. Logical proposal/target stamp remains `20261015t140709z`,
with lineage `20261015t112841z-post-40-recovery-prerequisite`; the distinct
repository checkpoint is `20261015t143451z-s427-isolated-offline-closeout`. Full current VCS identity
is `55bee680e6901a45946dd8bf1e4a4060952bd7ea`, separate from the preserved legacy baseline.

The root's local audit authenticated the eight original 4.0 signatures and
preserved historical acceptance, but the earliest signed deadline remains
**2026-10-15T11:40:42Z**, basis `policy.preparedAt`. The actual isolated
readiness action at 14:38:15Z returned **exit 1**, `workload recovery expired or
future`, with that exact deadline, zero remote requests and authorization false.
Current provider freshness, new captures/restores and recovered access are not
claimed. No timestamp, historical receipt or failed OIDC record was replaced.

The focused isolated suite passed **19/19 tests**, no skips, including the
coherently rebound freshness case and a mutation that demonstrates omission of
non-approval record freshness is detected. It covers the declared zero-host-
mount isolation profile, retention duration from creation and both API results,
archive/plaintext digests, source/node and native-subject/binding/lineage
identity, event chronology, complete tool roles, custody and side-effect absence.
Metadata consistency remains untrusted and never authenticates or opens a gate.
The exact private bindings pin the public encryption recipient, all five
retained `jpiquot` UIDs, existing encrypted native client, source/tool hashes and
explicit unknowns. No live adapter or operational execution mode is supplied.

Unidentified concurrent edits affected the generic guard/tests/procedure and
shared packet. Those bytes and our earlier drafts/candidate snapshot remain
untouched and unaccepted; this implementation is isolated under
`eng/kubernetes-upgrade/recovery-20261015t140709z/`. New owner-only custody is
`/home/administrator/hexalith-retirement-investigation-evidence/20261015t140709z-s427-expired-recovery-preparation/closeout-20261015t143451z-4fbeb896`. Its actual local failed
rerun and reconstruction corrections, root review-diff paths and 162-file
historical-preservation snapshot are retained. The root independently reran
the final focused suite. Final checksum sealing awaits the root's final checks.

The [sanitized unsigned checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261015t143451z-s427-isolated-offline-closeout/verification.json) binds exact files and outcomes.
Uncovered actions remain fresh 4.0 prerequisite acceptance, exact 4.1 scope and
freshness policy, source snapshot/node capture, provider-prefix permissions,
recipient decryption/independent readback, qualified image-baked tools/stdin
delivery/extraction capacity, recovered authority lineage and 4.1 signing.
The original resolved Docker executable remains group-writable and blocked;
no concurrent staged copy is accepted and no tool repair or daemon call ran.
There was no production command, capture, restore, decryption, signature, new
grant, retirement, upgrade, Rancher, Timesheets deployment or Git staging/commit.
Unchanged broad tests/fixtures were not rerun. **4.27 remains in-progress, 4.1's
operational gate closed and Timesheets 3.6 open/FAIL**; all original production
tasks, later owner gates and default-deny controls remain pending/preserved.


## Timesheets reviewed offline prerequisite packet — 2026-10-15 14:43 UTC

Concurrent preparation and Timesheets checkpoint
`8f9b405c8de33ded25d018cf59194e5a578fa916` are reconciled. Platform HEAD
remains `55bee680e6901a45946dd8bf1e4a4060952bd7ea`. The [reviewed packet](../../../../../../../../hexalith-retirement-investigation-evidence/20261015t140709z-s427-expired-recovery-preparation/TIMESHEETS-REVIEWED-PACKET.md)
freezes exact procedure/guard/test bytes and a new offline binding revision,
without replacing original bindings, helpers or recovery evidence. Its binding
SHA-256 is `80bcbc6592e3c5918bf79b2b689c8d27bf53d9faa49d73e2dd1fda23dd9db08e`;
30 scoped local checksum entries match. This is unsigned offline preparation.

The frozen guard passed **26/26 tests in 1.142s**, zero skips, with matching
source hashes before/after. Its hash-checked `-I -S -B` launcher passes syntax
and refuses a synthetic Python startup hook. Actual readiness at
**14:41:10 UTC** exits **1** with the unchanged earliest expiry
**2026-10-15T11:40:42Z**, `operationalGate=closed` and zero remote requests.
Timesheets' existing launch-readiness lane passes **13/13 in 0.126s**. All 162
historical preservation files and eight signed original pairs still match at
14:43:26 UTC; historical validation/readbacks and the failed OIDC record remain
preserved. Earlier audit/test assertion failures and the concurrent 19-test /
14-failure intermediate fixture stop are retained, followed by the independent
passing frozen-source run. [Exact sanitized results](../../../../implementation-artifacts/evidence/epic-4/4-27/20261015t140709z-s427-expired-recovery-preparation/verification.json) bind these facts.

The next unresolved prerequisite is **separate exact authorization to prepare
fresh 4.0 policy/bundle and current source/tool/custody bindings**. No replacement
bundle is allocated. Review and cover those exact fresh bytes, then require
policy signature and immutable independent readback before capture, followed
by actual current recovery/restore/resume/cleanup, signed records/readbacks,
gate, non-dry validation and honest final Administrator M1/M2 acceptance.
The old RID approval and completed four-record delegation cannot cover that
replacement. Fresh accepted 4.0 precedes separately covered 4.1 external-etcd /
node/configuration recovery and independent recovered-native/SSH/break-glass
use. Current unknown identities, image/adapter/capacity qualification,
policy/IAM, recipient access and signing remain blocked; protected unlock is
supplied only in its private terminal at the actual prerequisite.

Preserve existing destination/principal/key, scope and incident decisions,
roles and October 7–31 window within their exact limits. Retirement, upgrades
and deployment retain separate exact approvals. No capture, restore,
decryption, infrastructure mutation, signing, publication, Git staging/commit/
push or dependency update ran. Original production tasks stay pending:
**4.27 in progress, 4.1 operational gate closed, Timesheets 3.6 in progress and
release FAIL**. The offline checklist can complete without accepting retirement.


## Current prerequisite reconciliation — 2026-10-22

Completed only local reconciliation of this spec's existing offline handoff
with the later October 17 preparation and owner documentary direction. The
[current operator handoff](../../../../../eng/cluster-management/NEXT-OPERATOR-ACTION.md#current-prerequisite-reconciliation--2026-10-22)
records unsigned RID `20261017t143202z`, its unchanged exclusive expiry
**2026-10-18T14:32:02Z**, three disclosed corrected-source binding differences
and permitted owner self-review. It replaces no historical approval/failure,
receipt, signed original, date or frozen intent. No old helper or verifier was
executed, source binding resealed, unchanged suite rerun or recovery RID allocated.

The [unsigned local receipt](../../../../implementation-artifacts/evidence/epic-4/4-27/20261022t195505z-s427-prerequisite-reconciliation/verification.json)
records actual checked-byte/expiry/preservation limits and full current HEAD
`dcb01b1bcbcfe678781674841697de383f25165d`, separately from the frozen baseline.
Current source/authority/custody/provider facts and qualified recovery adapters
remain the first technical prerequisites to an exact bounded operational bundle
and approval; fresh accepted signed 4.0 recovery and separately covered 4.1
recovery/independent access still precede retirement. This appendix opens no
operational scope and completes no original production task. **4.27 remains
in-progress, 4.1's operational gate closed and Timesheets 3.6 open/FAIL**;
preservation is limited to explicitly checked files and this continuation made
no writes to unrelated edits. Builds was observed through Git status only;
no content-integrity claim is made for its dirty submodule. All later gates
and default-deny providers remain unchanged.

### Review Triage Log — 2026-10-22 prerequisite reconciliation

The review covers this continuation's five document appends and unsigned
receipt. The retained 66,687,410-byte legacy-baseline diff was not re-reviewed
for code or runtime acceptance. Root verified these classifications:

| Finding | Verdict | Route and correction |
| --- | --- | --- |
| Blind 1 | medium | patch: state original policy-signature authentication and independent immutable policy/signature readback before capture. |
| Blind 2 | low | patch: state future fresh RID allocation and current identity/policy/tool rebinding while retaining the expired candidate unchanged. |
| Blind 3 | low | patch: limit preservation to checked bytes and no writes by this continuation; Builds status supplies no content-integrity proof. |
| Blind 4 | low | patch: add exact observed paths and retained/observed byte lengths and hashes to a separate supporting receipt. |
| Blind 5 | low | patch: attribute actual local audit command, source, interpreter and exit result; distinguish original execution from new checks. |

Edge Case Hunter returned `[]`; Verification Gap Reviewer found no gaps.
No survivors are deferred and frozen intent is unchanged. Status remains
`in-progress`. The sealed original receipt stays historical and unchanged;
the [supporting review verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261022t195505z-s427-prerequisite-reconciliation/review-verification.json)
binds corrected final document hashes.

## Current source and recovery adapter preparation — 2026-10-23

The separate [preparation spec](../../../archive-v6/spec-4-27-recovery-adapter-preparation.md) and
[sanitized receipt](../../../../implementation-artifacts/evidence/epic-4/4-27/20261023t085529z-s427-recovery-command-preparation/README.md)
record current bounded read-only investigation, new guarded adapter primitives
and a private exact-input technical review proposal. The original frozen intent,
baseline, production tasks and signed originals are unchanged. Offline success
supplies no live authorization, complete system driver, new recovery freshness
or runtime acceptance. The handoff names missing executable preparation and
actual execution qualifications before a separately covered new attempt and
exact operational approval. **4.27 stays in-progress, 4.1 closed and Timesheets
3.6 open/FAIL**; all original production acceptance remains pending.


## Recovery command bundle checkpoint — 2026-10-23

Telemetry PostgreSQL is explicitly included in the owner's recovery proposal.
The [verified preparation receipt](../../../../implementation-artifacts/evidence/epic-4/4-27/20261023t085529z-s427-recovery-command-preparation/verification.json)
binds the private revision-3 technical bundle, exact available tools/inputs,
94 common and 70 PostgreSQL offline tests, bounded local SQL checks and the
limited preservation audit. Current source volume bindings are resolved in
private custody. Offline consistency remains separate from actual qualification.

This is technical review material with explicit missing executable integration;
no operational approval is requested. Complete native/credential/readback/
signature-scope and system/target/proof-consumer drivers, then rebind a separately
covered fresh attempt before exact operational approval. Actual authenticated
policy/signature immutable readbacks precede capture; actual recovery, source
resume, target cleanup and signed/non-dry/manual acceptance precede later gates.
No prohibited source/provider operation or fresh recovery RID/policy occurred.
Story 4.27 remains in-progress, 4.1 closed and Timesheets 3.6 open/FAIL. Historical
expiry, signed originals, frozen intent and checked bound bytes are preserved.


Final selected bundle: revision 4, as bound by the sanitized verification receipt.
The revision 3 checksum packet remains unchanged. Its first verifier refused the
host's root-owned multicall env hardlink; revision 4 corrects only that runtime
inventory check, with private/tool single-link checks retained. Actual positive,
wrong-anchor and fabricated-qualification checks pass. Adapter/input bytes and
all 164 offline unit results are unchanged. No source/provider action followed.


## Current guarded recovery packet — 2026-11-01

The explicit operational resume was reconciled with the preserved October 31
coordination pause and accepted amendments. The scheduling end is
**2026-11-02T23:00:00Z**; this exact attempt remains bounded earlier at
**2026-11-01T23:00:00Z**, inside the unchanged measured native/TLS horizon.
No signed proof or certificate freshness was extended. Existing RID
`20261031t175250z` and earlier evidence are retained; no replacement RID was
allocated by this continuation.

The [current unsigned preparation verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t000316z-s427-current-recovery-packet/verification.json) binds a concrete
[owner approval procedure](../../../../../../../../hexalith-recovery-evidence/4-0/20261031t175250z/CURRENT-RECOVERY-APPROVAL.md) and
[protected-terminal signing action](../../../../../../../../hexalith-recovery-evidence/4-0/20261031t175250z/NEXT-PROTECTED-SIGNING-ACTION.md).
Exact unsigned policy SHA-256: `bb5c1e4d86dffe48a4379cac4cc81c49210b38fe897250e6d6cd450c97291a51`.
The strict exact-byte local guard passes with zero remote requests and a closed
operational gate. The policy binds all 52 ordered steps, current source/target
proposals, tools, private SDK, original trust/custody and explicit native profile.

The corrected PostgreSQL v13 synthetic rehearsal passed actual snapshot capture,
decryption, empty-target restore, full canary comparison, creation-fence checks
and exact target namespace/PV/node-path cleanup; aggregate owned fixture cleanup
passed. Its scoped summary is `passed-limited`, without production data or
credentials. The v12 target crash/failure and cleanup remain immutable. The
parent independently passed all 93 changed-repository tests; the final current
caller suite passed 42 cases including 16 pre-dispatch CLI subcases. Actual
workflow-descendant cleanup now retains the leader until group death is observed;
the parent's immediate-state regressions passed. The private single-link SDK's
byte identity and actual three-call validator readback passed. Initial unsigned
candidate/schema/custody/manifest-order refusals and all superseded bytes remain
preserved. These are preparation/qualification outcomes, not whole-source
recovery acceptance.

Current known-source checks used 27 bounded native GETs, 19 destination reads
and three SDK validator reads, preserving protected identities/bindings/readiness
with encrypted raw custody and local readback. No production capture, pause,
restore, provider PUT, signature, retirement or upgrade ran.

**Next actual owner inputs:** review and approve the exact new policy/native/
interruption/custody/stop/resume scope, then sign/publish its original in the
protected terminal. Authenticate its exact immutable policy/signature readbacks
before capture. A separate actual current-RID C3 freeze announcement is required
before the final Memories pre/census/pause; an old reply or policy signature
supplies no such fact. Later authentic original signatures, non-dry validation
and honest current M1/M2 remain required. No repeat destination/key/role/channel
selection or second documentary reviewer is needed. Fresh accepted 4.0, actual
native/etcd/node recovery and separate exact retirement plan/approval/arm still
precede retirement. **4.27 stays in-progress, 4.1's upgrade gate closed and
Timesheets 3.6 open/FAIL**; original production tasks and frozen intent remain
unchanged.


## Current freeze acknowledgement — 2026-11-01

The Administrator replied **“Freeze announced for this run”** in response to the
current request to notify Memories API/operator callers and freeze operator-token
issuance. The owner-only announcement is bound to RID `20261031t175250z` and
policy SHA-256 `bb5c1e4d86dffe48a4379cac4cc81c49210b38fe897250e6d6cd450c97291a51`; the policy bytes are unchanged.

The [new acknowledgement checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t063953z-s427-current-freeze-acknowledgement/verification.json) records the actual message
provenance and the local guard's `currentC3AnnouncementSupplied=true`. This is an
unsigned owner statement, not an original policy signature or recovery acceptance.
The original policy signature and publication ledger are still absent. No remote
request, capture, pause, restore, publication or signing was performed.

The next actual owner action remains the [protected policy signing action](../../../../../../../../hexalith-recovery-evidence/4-0/20261031t175250z/NEXT-PROTECTED-SIGNING-ACTION.md).
The current C3 acknowledgement needs no repeat confirmation. Fresh authenticated
policy/signature readbacks still precede capture; all later signatures, manual
acceptance and exact retirement approval remain required. Story 4.27 remains
in-progress and the 4.1 upgrade gate remains closed.


## Authenticated policy continuation after protected signing — 2026-11-01

The Administrator replied **“done”** after the exact protected-terminal action.
The [new original-signature/readback checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t120715z-s427-authenticated-policy-continuation/verification.json) records independent
verification of policy `bb5c1e4d86dffe48a4379cac4cc81c49210b38fe897250e6d6cd450c97291a51`, its original Administrator SSH signature, both
actual immutable object versions with the distinct validator credential, current
code/trust/node bindings and the current RID C3 announcement. There are no prior
production step intents. This resolves the initial policy-signing/C3 barriers;
actual whole-source recovery remains unaccepted and no all-record signing
delegation is inferred. The exact attempt ends `2026-11-01T23:00:00Z`.

Resume the [exact reviewed 52-step procedure](../../../../../../../../hexalith-recovery-evidence/4-0/20261031t175250z/CURRENT-RECOVERY-APPROVAL.md) sequentially through
`tools-complete-v3/recovery_step.py`, beginning with the first unexecuted step.
Refresh actual source identity/configuration/health, grants, capacity and time
budget at the named gates; current policy authentication/readbacks precede every
dependent operation. Never replay an existing passed, failed or uncertain intent.
Stop on any nonzero, false or unobserved semantic result and retain encrypted raw
diagnostics. Use only the exact policy's conditional intact-source failure branch
when every stated ownership/content/semantic condition actually passes; an
unknown or changed source remains under the Administrator's incident decision.

After successful Memories recovery and clean drain recheck, resume the intact
source and intake immediately before waiting for later signatures. At each later
authentic original-record signing prerequisite, prepare the actual unsigned
record and exact protected-terminal action; preserve scope approval and request
only the missing real signature. Do not fabricate signatures or sign on the
Administrator's behalf. Fresh accepted 4.0 recovery still precedes the separately
bound native/node/etcd prerequisites. Actual retirement requires its fresh
source-bound plan, exact approval and arm; no upgrade, Rancher or Timesheets
deployment authority is supplied. Story 4.27 remains in-progress and 4.1 closed.


## Corrected recovery policy successor — 2026-11-01

The authenticated RID `20261031t175250z` completed `watch-on` and
`keycloak-pre`, then `keycloak-backup` refused before its intent or backup
request: the signed policy used a pretty raw-file hash for the compact semantic
proposal field required by the actual PostgreSQL consumers. No outage or restore
target began. The exact owned CNPG watch transition was reversed with the
unchanged signed UID/resourceVersion/full-spec guard and rollout passed. Source
intake/worker/clock remain 2/1/0. Original signed policy/signature, immutable
selectors, canonical source records, standing freeze statement and journal are
retained unchanged; no intent is replayed or relabelled successful.

The [new verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t123705z-s427-corrected-policy-successor/verification.json) binds unsigned successor RID
`20261101t121847z`, its [reviewable exact correction](../../../../../../../../hexalith-recovery-evidence/4-0/20261101t121847z/CURRENT-RECOVERY-APPROVAL.md)
and [protected-terminal signing action](../../../../../../../../hexalith-recovery-evidence/4-0/20261101t121847z/NEXT-PROTECTED-SIGNING-ACTION.md).
Final policy SHA-256: `fa4053b10c5ac9fc6e10f83de99493fc0ee01a9e29c4d0913c5bed941f7606bf`.
Compact semantic digest and legitimate raw-file/template/proof hashes are checked
separately. The actual producer→Live/record/plan/guard regression, wrong-encoding
controls, original standing-freeze lineage and actual node caller/emitter/RID
agreement pass. The regression also passes with an existing real canonical
policy while altering only disposable fixture copies. Forty-three distinct
current caller cases and nine rebound node guards pass; the parent independently
reran the settled cross-consumer regression and exact guard. The final guard
uses zero remote requests and remains closed pending the new original signature
and immutable readbacks. Unchanged synthetic primitive qualification is retained
without another production recovery claim.

Fresh identity/storage/readiness and measured capacity checks passed; twenty
read-only destination checks passed with encrypted raw custody/readback. The
original **“Freeze announced for this run”** remains the standing owner fact
under explicit predecessor RID/policy/hash lineage; it was neither overwritten
nor fabricated for the successor and needs no repeat announcement. Existing
operational scope approval persists. The concrete missing owner action is the
new exact original policy signature/publication/readback. The successor's fresh
journal starts at `watch-on` only after that barrier, with current source and
time gates remeasured. Later original signatures and honest M1/M2 remain required.

The exact attempt still ends **2026-11-01T23:00:00Z**, within the administrative
end **2026-11-02T23:00:00Z** and unchanged native/TLS horizon. No source measurement
time or old proof freshness was renewed. No backup request, quiescence, source
restore, target creation, successor PUT/signature, retirement, upgrade, Rancher
or Timesheets deployment occurred. Fresh accepted recovery and separate exact
retirement plan/approval/arm remain pending. **4.27 stays in-progress, 4.1 closed,
Timesheets 3.6 open/FAIL**; original production tasks and frozen intent remain
unchanged.


## Authenticated corrected successor continuation — 2026-11-01

The Administrator replied **“done”** after the exact corrected successor signing
block. The [new authenticated checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t124411z-s427-authenticated-successor-continuation/verification.json) records independent
verification of corrected policy `fa4053b10c5ac9fc6e10f83de99493fc0ee01a9e29c4d0913c5bed941f7606bf`, its original Administrator SSH
signature, both actual immutable policy/signature versions using the qualified
SDK and distinct validator, and the actual standing freeze through its unchanged
predecessor RID/policy/hash. Successor RID `20261101t121847z` has no step intents.
The signed predecessor remains stopped with watcher restored; never replay or
alter its signed inputs, completed intents or publication ledger.

Resume the [corrected exact 52-step procedure](../../../../../../../../hexalith-recovery-evidence/4-0/20261101t121847z/CURRENT-RECOVERY-APPROVAL.md) from fresh successor
`watch-on`, one exact signed `recovery_step.py` stage at a time. Recheck current
source identity/configuration/health/grants, capacity and remaining time before
mutation. This explicitly continues the already approved recovery scope under
the now-authenticated corrected policy; no repeat scope or freeze confirmation
is needed. The exact attempt ends `2026-11-01T23:00:00Z`.

Retain every result and stop on false/nonzero/unknown observations or uncertain
mutation; no automatic replay or adoption. Use only the policy's exact approved
owned-cleanup/intact-source failure branch when every condition actually passes.
After successful Memories restoration and clean drain recheck, resume the intact
source/intake immediately before later signature waits. No all-record signing
delegation was supplied: at each later original-signature barrier, prepare the
actual record and exact protected-terminal action for the Administrator. Honest
manual final acceptance and every later recovery/retirement gate remain required.
Actual whole-source recovery is still unaccepted; 4.27 stays in-progress and 4.1
closed. No retirement plan/arm, upgrade, Rancher or Timesheets deployment is
authorized by this continuation.


## Retained authenticated Keycloak point continuation — 2026-11-01

Signed RID `20261101t121847z` passed its first five stages: watcher enable,
Keycloak pre, actual fresh backup, WAL/RPO and post. The backup completed,
required WAL archived, pre/post canaries matched and source storage bindings
remained fixed. `keycloak-create-target` then failed at its first source GET
because a legacy call used bare kubectl under the deliberately stripped workflow
environment. No target apply/create occurred. Encrypted diagnostics, all five
passed journals, failed target intent/result, signed originals and four raw source
records remain unchanged. Six explicit read-only GETs proved all four target
namespaces absent, no target PV claims and the completed backup UID preserved.
Exact owned watcher restoration and rollout passed with the controller UID
preserved; intake/worker/clock remain 2/1/0. No source outage began.

The [new verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t133559z-s427-retained-keycloak-continuation/verification.json) binds unsigned completion RID
`20261101t131121z`, [exact reviewable scope and lineage](../../../../../../../../hexalith-recovery-evidence/4-0/20261101t131121z/CURRENT-RECOVERY-APPROVAL.md)
and [protected-terminal signing action](../../../../../../../../hexalith-recovery-evidence/4-0/20261101t131121z/NEXT-PROTECTED-SIGNING-ACTION.md).
Policy SHA-256: `b592cd01db298b4b1f556ee7ef9d9d7edb950e326b97653ee6729f2e322a67d4`.
All selected native call sites now use pinned explicit regular kubeconfig/context
and bounded timeouts. The actual stripped workflow environment and helper paths
pass their local tests without ambient defaults. The 49-step continuation omits
all five passed IDs; the prior capture entrypoint explicitly rejects recapture
under this policy. Distinct verification/watch/explicit-target stages precede the
remaining approved sequence; no fabricated successor passes or overwritten failed
intent exists.

The existing actual Keycloak point is imported byte-for-byte. Its source cutoff
**12:47:52Z**, durability/capture **12:48:05Z**, source observation **12:48:10Z**
and measured RPO **18 seconds** remain unchanged. Original encrypted policy/
signature readback at **12:47:16.821065Z** preceded source pre/capture under the
authentic origin policy. Actual restore, proof and final-validator consumers
verify that lineage, original versions, raw source/journal hashes and old age
rules. A later new policy does not renew the point or the original policy age
cap. Unauthorized/mismatched origin, rewritten clocks, expired point and stage
replay controls pass. Fifty-three caller cases and nine rebound node guards
passed; the parent independently passed all 11 selected lineage/transport/
producer-consumer cases and the exact signing guard. Test target outcomes remain
explicitly inert and supply no production restore evidence.

The standing original **“Freeze announced for this run”** record remains at its
actual predecessor RID/policy/hash. Existing operational scope approval persists.
The concrete missing action is the new exact original policy signature/publication
and independent immutable readbacks; no repeat broad scope or freeze confirmation
is requested. Current guard passes with zero remote requests and remains closed.
Original capture clocks, prior signed packets, native/TLS facts and history remain
preserved. The exact attempt still ends **2026-11-01T23:00:00Z** within the broader
administrative window. No new continuation step, signature or PUT ran.

Actual isolated recovery, Memories pause/resume/cleanup, later original signatures,
non-dry validation and honest current M1/M2 remain required. Fresh accepted 4.0
and separate native/node/etcd prerequisites still precede an exact retirement
plan/approval/arm. **4.27 stays in-progress, 4.1 closed, Timesheets 3.6 open/FAIL**.
No retirement, upgrade, Rancher or deployment ran; frozen intent and original
production tasks remain unchanged.


## Authenticated retained-point continuation — 2026-11-01

The Administrator replied **“done”** after the exact retained-point signing
block. The [new authenticated checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t140032z-s427-authenticated-retained-continuation/verification.json) records independent original
Administrator signature and exact immutable policy/signature readback verification
for policy `b592cd01db298b4b1f556ee7ef9d9d7edb950e326b97653ee6729f2e322a67d4`, RID `20261101t131121z`. The actual standing freeze and the
original Keycloak point authorization/readbacks also verify. Actual backup UID
`30186df2-2d23-4b3b-a5cc-13badb74db31`, cutoff `12:47:52Z`, durability
`12:48:05Z` and measured RPO 18 seconds remain unchanged; no recapture is claimed.
The continuation journal is empty. Old signed inputs and all stopped/passed/failed
intents remain immutable. The exact attempt ends `2026-11-01T23:00:00Z`.

Resume the [authenticated 49-step retained-point procedure](../../../../../../../../hexalith-recovery-evidence/4-0/20261101t131121z/CURRENT-RECOVERY-APPROVAL.md), one
exact current signed wrapper stage at a time. Begin with actual retained-point
and current-source verification, then the separately named watcher reenable and
explicit native target stages. Never replay the five passed source stages or the
failed old target intent; the current capture entrypoint forbids those replays.
Refresh source identity/configuration/health, grants, capacity and time at the
named gates. No repeat scope or freeze confirmation is needed.

Keep the original capture/durability/RPO clocks and original age caps throughout
restore, proofs and final validation. Stop on false/nonzero/unknown outcomes and
retain encrypted command/results. Apply only the exact approved owned-cleanup or
intact-source failure branch when its conditions actually hold. After successful
Memories restore and clean drain, resume intact source/intake before waiting for
later signatures. Later originals remain Administrator-only; prepare the actual
record and exact protected signing action at the real barrier, without inventing
a signature or all-record delegation. Fresh accepted 4.0 and separately bound
native/etcd/node recovery still precede a fresh exact retirement plan/approval/arm.
Story 4.27 remains in-progress, 4.1 closed; no upgrade, Rancher or Timesheets
deployment is authorized.


## OIDC listener incident: diagnostic passed, exact decision pending — 2026-11-01

The authenticated retained-point run completed its first nine stages and stopped
at the original private OIDC command. Its canonical result remains **allPass=false**,
**portForwardsClosed=false**, SHA-256
`2825e15794ba5f77c0c0971b0a21cdcff12b7133cd082901ea1c7992cb08ae38`.
All passed/failed journals, signed policy, original source point and clocks remain
unchanged. No later isolation, OpenBao or Memories stage followed that failure;
Memories intake/worker/clock remain 2/1/0. The known isolated Keycloak target,
existing verifier and temporary watch extension remain retained.

The [new checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t151655z-s427-oidc-listener-incident-preparation/verification.json) records the bounded read-only investigation.
The old bind predicate also refuses a real inert active-close/TIME_WAIT connection
after its owned process exits and no listener remains. The original failure's
exact transient TCP state was not captured; this is a supported diagnosis, not a
retroactive success. Corrected startup/cleanup inspect actual TCP/TCP6 LISTEN state,
require owned-child death and refuse unrelated listeners without signalling them.
All eight checks, claims-shape logic, custody and deadlines remain unchanged.
Eighteen helper tests and ten focused incident/consumer tests pass; the parent
independently passed both selected suites and the exact packet guard.

The distinct current-target read-only diagnostic observed all eight checks
strictly true and both loopback forwards terminated with no listener. Its
SHA-256 is `9a76b6930b63383a740d2991421c28851bca00ceeaa032361919304c3d16c341`.
It permanently remains diagnosticOnly=true and incidentApproved/operationalAcceptance=false.
The failed canonical artifact is neither overwritten nor promoted.

The [concrete narrow incident action](../../../../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/continuation-20261101t140315z/oidc-listener-correction/INCIDENT-ACTION.md) binds the unchanged current policy
`b592cd01db298b4b1f556ee7ef9d9d7edb950e326b97653ee6729f2e322a67d4`,
corrected helper, passing diagnostic, explicit guarded proof consumer, exact
retained target UIDs and separate no-replay 39-stage plan. Approval-bindings
SHA-256: `eab9bc79a217d4adffa61b8dd00e18c1a0033f710670d91e32037a9515d6a602`.
Actual owner acceptance is **pending**. Every selected entrypoint refuses before
remote calls while it remains pending; no continuation was dispatched. The
requested owner reply is **“Accept the OIDC listener correction and continue
20261101t131121z.”** This is the October 14 incident pattern on the existing target,
with no new policy/RID, recapture, bootstrap, broad scope or freeze request.

After actual exact acceptance only, recheck the original authorization, point
age, current source/UID/storage/health and remaining time; begin at the original
unexecuted `keycloak-isolation`. The signed manifest must bind both OIDC artifacts,
the actual decision and every accepted correction input. The explicit proof
variant changes only the guarded OIDC reference/provenance, preserving all original
acceptance and age rules. Target presence requires its exact UID; later absence
requires the authenticated approved cleanup stage and recorded target identity.
Later original signing remains Administrator-only at the real barriers. The
attempt still ends **2026-11-01T23:00:00Z**; no proof or TLS horizon is renewed.

The separately observed unrelated `mcpcli-417-20261101-00c6a713` namespace/PVC/PV
remain unowned and outside cleanup scope. All 85 original protected resource
identities/bindings were present in the encrypted census; no whole-global-census
unchanged claim is made. Existing node probes retain their own bounded before/
after checks and can refuse concurrent unrelated changes.

Fresh accepted recovery, later signatures/readbacks, non-dry validation and honest
current M1/M2 remain unfinished. **4.27 stays in-progress, 4.1 closed, Timesheets
3.6 open/FAIL**. No retirement, upgrade, Rancher or deployment ran. Original
production tasks and frozen intent remain unchanged.


## Actual OIDC listener incident acceptance — 2026-11-01

The Administrator first replied **“accept”**, retained verbatim in create-only
owner custody, then supplied the exact structured reply **“Accept the OIDC listener correction and continue 20261101t131121z.”**. The
[actual incident decision](../../../../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/owner-acceptance-20261101t162030z/incident-decision.json) SHA-256 `15ac76556f28dddfe8eba3dcc671d34f28b9fdb8afe157f88cd54c555d10f559` accepts the
[reviewed incident action](../../../../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/continuation-20261101t140315z/oidc-listener-correction/INCIDENT-ACTION.md), SHA-256
`a46f171ce44f5cd25be30485e7e297f07e9734706776372666aeeed3409a1725`, and unchanged approval bindings
`eab9bc79a217d4adffa61b8dd00e18c1a0033f710670d91e32037a9515d6a602`. The pending draft, original canonical
OIDC failure, distinct passing diagnostic, signed policy and all original capture
clocks remain unchanged. No repeat original policy/scope/freeze approval is pending.

The [authenticated checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t162335z-s427-accepted-oidc-listener-continuation/verification.json) records the parent's fresh
read-only exact incident guard: original signed policy and retained-point immutable
readbacks authenticate; current source/retained-target UID/storage/health checks
pass; all 85 original protected resources remain bound. Unrelated observed
namespace/storage remains unowned and outside cleanup scope. No resumed stage had
been dispatched at this checkpoint. The current policy is
`b592cd01db298b4b1f556ee7ef9d9d7edb950e326b97653ee6729f2e322a67d4`, RID `20261101t131121z`; the
exclusive attempt end remains **2026-11-01T23:00:00Z**.

Resume the separate accepted 39-stage dispatcher one exact stage at a time,
beginning at `keycloak-isolation`, using this actual decision path and digest.
Recheck the first-stage live preflight and every original semantic/ownership/time
gate. Do not replay bootstrap, capture or the failed OIDC stage, overwrite original
records, edit accepted bytes, adopt unrelated objects, or dispatch after a failed
or unknown result. Retain encrypted command/results and the distinct continuation
journal. The explicit proof variant must bind both OIDC artifacts, this actual
decision and accepted correction provenance in the signed manifest.

After successful Memories restoration and clean drain checks, resume the intact
source/intake immediately before later signature waits. Later original cleanup,
manifest/proof, gate and final-validation signatures remain Administrator-only;
prepare each exact actual signing action at its real barrier. Honest current
M1/M2 and non-dry validation remain required. Fresh accepted recovery and separate
native/node/etcd prerequisites still precede an exact retirement plan/approval/arm.
Story **4.27 remains in-progress**, 4.1 closed and Timesheets 3.6 open/FAIL.
No retirement, upgrade, Rancher or Timesheets deployment authority is added.


## Memories role-order refusal: source unpaused, exact correction pending — 2026-11-01

After the actual accepted OIDC decision, the separate continuation completed
**15 stages**: Keycloak isolation/identity; OpenBao pre/snapshot/off-node transfer/
post, target/TLS/voters, restore, verification/isolation/identity; and Memories
source-pre. All required Keycloak/OpenBao isolation checks and all 10 OpenBao
restore checks passed. The actual OpenBao off-node snapshot checksum, AES256/
COMPLIANCE readback and temporary source-reader deletion passed; isolated restore
returned HTTP 204. These are real stage observations, not whole-run acceptance.

The next `memories-final-census` returned nonzero before executing its tenant
census or writing `memories/census.json`. Source metadata SQL succeeded; the
original caller compared two role lists positionally. All 18 unique complete
role records match after canonical sorting; only sequence differs. System ID,
timeline, server version and extensions match. The failed original intent/result,
all 15 passed stages, source proposal, signed tools/policy and original clocks
remain unchanged. **No Memories pause, writer/store change or capture followed.**
At the bounded read-only held-state observation, intake/worker/clock remained
2/1/0 and Redis/FalkorDB/telemetry PostgreSQL remained 1/1 ready. Both known
Keycloak/OpenBao target namespaces and the temporary watcher extension remain
retained. No cleanup/adoption was dispatched.

The [new checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t165532z-s427-memories-role-order-incident/verification.json) binds the encrypted failure/metadata evidence and
the [concrete narrow correction action](../../../../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/continuation-20261101t140315z/memories-role-order-correction/INCIDENT-ACTION.md). A distinct read-only diagnostic
at **16:41:03Z** completed all remaining source predicates: exact source runtime/
storage identity, control/roles/extensions, complete table census and source
configuration/tools; actual Redis dbsize 3 with zero stream/workflow/reminders/
inflight, FalkorDB zero keys/graphs and the accepted zero-tenant profile.
Diagnostic SHA-256: `ff841d618995df227538256e5f5056694113a5a91e8034e3f2f19a96c0a106ac`.
Its diagnosticOnly=true, incidentApproved/operationalAcceptance=false and no
canonical-census/capture/outage flags remain unchanged.

The correction compares sorted canonical bytes of complete role records, retaining
all fields, duplicate/count/type checks and privileges. Actual producer/consumer
regressions reject changed, missing, extra, duplicate and wrong-type records.
No shell/SQL newline fix was needed: AST and actual runtime values match the
unchanged payload. The final selected Live v2 and supervisor v3 add exact decision
gates, explicit named imports and two pinned-original `mem.py` routes; their core
is equivalent to the actually observed diagnostic. They have **not** run live.
The static proof variant changes only the explicit combined guard/provenance,
preserving original OIDC/retained-point acceptance and clocks. It requires the
new approved cleanup lifecycle without editing the old stopped journal, and the
manifest must bind both OIDC artifacts/decisions and all correction provenance.

All **14 focused tests** pass, including actual old-vs-corrected Live consumer,
real unchanged `mem.py` execution to the inert native boundary under stripped
environment, all three selected CLI gates, canonical source-copy hashes,
new/old proof-guard wiring, exact 24-stage projection and both held target
lifecycle branches. The source remains unpaused. Exact local verification
authenticates original SSH/policy/tools and prior OIDC acceptance, verifies all
settled inputs and reports zero native/remote requests with the gate closed.

Approval-bindings SHA-256:
`f478d1aba1001b2772090aaba536649b183f6d0f719b99e453c31d2abe8ce227`.
Actual new correction acceptance is **pending**. The owner can reply **“accept”**
to the reviewed action; preserve the actual reply verbatim separately from the
canonical accepted statement **“Accept the Memories role-order correction and
continue 20261101t131121z.”** No repeat whole policy, scope, freeze, recapture or
bootstrap action is requested. Only after that exact decision, begin the distinct
`memories-census-role-order-correction` stage, then the original 23 unexecuted
stages. Fresh gates recheck all 85 original protected bindings, both exact held
workload/namespace/storage UIDs, source/intake/watch and remaining time. Unrelated
observed resources remain unowned and outside cleanup scope; no global-census
unchanged claim is made.

The current signed policy remains
`b592cd01db298b4b1f556ee7ef9d9d7edb950e326b97653ee6729f2e322a67d4`;
actual prior OIDC decision remains `15ac76556f28dddfe8eba3dcc671d34f28b9fdb8afe157f88cd54c555d10f559`.
The original Keycloak cutoff **12:47:52Z**, durability **12:48:05Z**, source
observation **12:48:10Z** and RPO **18 seconds** remain unchanged. Exact attempt
end remains **2026-11-01T23:00:00Z**; no point/proof/TLS horizon is renewed.
After successful actual Memories restoration and clean drain, resume intact
source/intake before any later Administrator-only original-signature wait.
Unknown/failed results stop without retry or an invented recovery decision.

Accepted complete recovery, later signatures/readbacks, non-dry validation and
honest M1/M2 remain unfinished. **4.27 stays in-progress, 4.1 closed, Timesheets
3.6 open/FAIL**. No retirement, upgrade, Rancher or deployment ran; frozen intent
and original production tasks remain unchanged.


## Actual Memories role-order incident acceptance — 2026-11-01

The Administrator replied **“accept”** to the exact
[reviewed role-order correction](../../../../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/continuation-20261101t140315z/memories-role-order-correction/INCIDENT-ACTION.md), SHA-256
`535623456c5d303bc9f2f381b5a2722af6c63dc3dff83ee59cc0ec276105cde1`. The actual reply is retained verbatim
in a new create-only [incident decision](../../../../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/role-order-owner-acceptance-20261101t165550z/incident-decision.json), SHA-256
`04d609a0ccd1388932fa80450bfb0f09e0225e851caf792247990f39d2d375ab`; the canonical accepted statement is recorded separately. This
accepts unchanged approval bindings `f478d1aba1001b2772090aaba536649b183f6d0f719b99e453c31d2abe8ce227`
and the separate 24-stage continuation. Prior OIDC acceptance
`15ac76556f28dddfe8eba3dcc671d34f28b9fdb8afe157f88cd54c555d10f559`, signed policy, original proposal,
all 15 prior passed stages, failed census intent/result and original point clocks
remain unchanged. No repeat policy/scope/freeze or incident decision is pending.

The [new authenticated checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t165731z-s427-accepted-memories-role-order-continuation/verification.json) records the parent's fresh
full read-only guard: original policy/retained-point immutable readbacks authenticate;
source metadata, complete table census, tools/configuration and zero-tenant profile
pass; all 85 protected bindings and both held namespace/workload/PVC/PV identities
match. Source intake/worker/clock remain 2/1/0. No canonical census or resumed
operation had been written at this checkpoint. Exact attempt end remains
**2026-11-01T23:00:00Z**; no native/TLS or recovery-point horizon is renewed.

Resume the exact accepted `role_order_step.py` dispatcher, one stage at a time,
starting `memories-census-role-order-correction` with this actual decision path/hash.
Recheck the mandatory first-stage live gates, retain encrypted results and the
new no-replay journal, and stop on any false/nonzero/unknown result. Keep signed
originals and accepted correction bytes fixed. Do not replay old stages, adopt
unowned resources or promote diagnostics. The combined proof guard must bind
both incident decisions/corrections, original OIDC failure and diagnostic, and
the legitimate cleanup in this new journal.

After successful Memories recovery and clean drain, resume intact source/intake
immediately before later signature waits. Original cleanup/manifest/proof/gate/
final-validation signatures remain Administrator-only at their real barriers;
prepare each exact actual signing action. Non-dry validation and honest current
M1/M2 remain required. Fresh accepted recovery and separate native/node/etcd
prerequisites still precede an exact retirement plan/approval/arm. **4.27 remains
in-progress, 4.1 closed and Timesheets 3.6 open/FAIL**. No retirement, upgrade,
Rancher or Timesheets deployment authority is added.


## Failed drain; intact intake-only recovery prepared — 2026-11-01

The accepted role-order continuation passed its distinct census and intake pause,
then `memories-drain` exited zero but failed its semantic gate. Both samples
counted one active unowned EventStore publisher in `mcpcli-417-20261101-00c6a713`;
actual EventStore and daprd containers and its Job remain Running/active. All seven
sample-equality checks and empty stream/workflow/reminder/inflight fields passed.
Failed quiescence SHA-256 `540dd7ef385d3ed5f43bd0ef5b227adaa1443e8c3f191ffa413814bb87247fd3` remains unchanged, with
intakePaused/drainPass false. No later stage, writer/store pause or capture ran.
Actual source intake/worker/clock are **0/1/0**; both held targets/watch remain.

The old signed resume branch requires passed drain and paused-writer/supervisor
evidence, which are absent. Do not force that branch, promote quiescence, retry
the failed stage or mutate/adopt the external Job. The [concrete intake-only
recovery action](../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/continuation-20261101t140315z/memories-drain-publisher-incident/intake-recovery/RECOVERY-ACTION.md) restores only owned MCP **0→original2**, with exact
UID/resourceVersion/full-spec tests and one patch. Its binding digest is
`ea6116785cea8598482f21dbd067119d329f9557f906b25c899024a52ad1f55a`.
Actual full intact-source read-only preflight and four focused tests pass; the
parent independently verified all four and 25 unchanged bound inputs.
The [checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t171406z-s427-drain-publisher-intake-recovery/verification.json) records pending owner recovery decision, zero
recovery mutation and no backup/continuation or external-Job authority.

The exact attempt still ends **2026-11-01T23:00:00Z**. Original signed policy,
proposal, both accepted corrections, failed records and point clocks remain fixed.
This recovery action grants no backup acceptance or later continuation. **4.27
remains in-progress, 4.1 closed and Timesheets 3.6 open/FAIL**; no retirement,
upgrade, Rancher or deployment ran.


## Actual intake-only recovery acceptance — 2026-11-01

The Administrator replied **“accept”** to the exact [intake-only recovery
action](../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/continuation-20261101t140315z/memories-drain-publisher-incident/intake-recovery/RECOVERY-ACTION.md). The actual create-only [decision](../../../../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/intake-recovery-owner-acceptance-20261101t171845z/incident-decision.json), SHA-256
`d0c380b2a8ad4a493c51e4dfe62bfb5c3a40dfca8b0a879b0c3a4f3906587ff6`,
retains that reply verbatim and binds unchanged recovery inputs
`ea6116785cea8598482f21dbd067119d329f9557f906b25c899024a52ad1f55a`.
No repeat recovery approval is pending.

Execute exactly one accepted `restore_intake.py` attempt with that decision/hash,
using its fresh intact-source/full-spec preflight, UID/resourceVersion/full-spec
JSON tests and encrypted no-replay outcome. Scope is only owned
`hexalith-memories/deployment/memories-mcp` UID
`a9bf6dde-593d-4313-af47-c55670e2a0a7`, **0→original2**, followed by actual
readiness verification. Keep failed quiescence and all accepted/signed records
unchanged. **No backup/capture/continuation, cleanup, source store/writer change,
or external Job/Pod mutation is authorized.** Stop on unknown outcome without
retry. Record actual source availability and the precise remaining drain blocker
afterward. Story4.27 remains in-progress, 4.1 closed and Timesheets3.6 open/FAIL.


## Intact source intake restored; recovery remains stopped — 2026-11-01

The actual intake-only decision `d0c380b2a8ad4a493c51e4dfe62bfb5c3a40dfca8b0a879b0c3a4f3906587ff6`
was executed **once** using the unchanged accepted driver and binding. Fresh
intact-source/full-spec preflight passed. One UID/resourceVersion/complete-spec
JSON patch restored only `hexalith-memories/deployment/memories-mcp`, UID
`a9bf6dde-593d-4313-af47-c55670e2a0a7`, from 0 to its original 2 replicas.
The patch outcome is known and actual two-ready rollout completed at
**2026-11-01T17:20:10Z**. The [actual recovery result](../../../../../../../../hexalith-retirement-investigation-evidence/20261031t160723z-s427-operational-resume/continuation-20261101t140315z/memories-drain-publisher-incident/intake-recovery/restore-result.json), SHA-256
`ea3f8b51c0cf89b9ef4187eb067b6f83f35fe5b98ae577f1bc6b91ea7ed2e595`, records
intake-restored, patchOutcomeKnown/intakeReady true and failedQuiescencePreserved
true, with backupAccepted/operationalContinuationAuthorized/externalJobMutationAuthorized
false. No archived data was restored and no failed stage was retried.

The [new checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t172332z-s427-intact-source-intake-restored/verification.json) records a separate read-only observation at
**17:21:29Z**: source intake/worker/clock are **2/1/0 ready**, Memories API is
2-ready, and Redis/FalkorDB/access-telemetry PostgreSQL are each 1-ready. Their
recorded UIDs are preserved. The parent independently verified the exact original
source Deployment specifications/UIDs, readiness and all three source stores.
The recorded intake pause at **16:59:03Z** to confirmed ready at **17:20:10Z**
spans **1267 seconds**; source stores and worker were never changed by this
intake recovery. This interval describes the recorded intake pause, not a claim
that the data services were stopped.

Both isolated targets remain held with exact recorded namespace/workload/PVC/PV
identities: Keycloak app/DB ready 1/1 and OpenBao voters ready 3. The CNPG watch
extension remains `keycloak,cnpg-system,recovery-4-0-kc`. No cleanup, target adoption,
source store/writer change, backup/capture or recovery continuation was dispatched.
All signed originals, accepted corrections, passed/failed journals and clocks
remain unchanged. Failed quiescence SHA-256
`540dd7ef385d3ed5f43bd0ef5b227adaa1443e8c3f191ffa413814bb87247fd3`
still records drainPass/intakePaused false; it has not been promoted.

The precise remaining drain blocker is the still active unowned
`mcpcli-417-20261101-00c6a713/eventstore-nkkwj` Pod, UID
`d888a907-5fb9-4684-9b52-a6f827582884`, controlled by Job `eventstore`, UID
`4b8f43cb-7875-43a6-a4a8-0c5f007879a6`. The final observation still found both
EventStore and daprd containers running/ready. It is not a retained terminal-Pod
false positive. No source-publisher exclusion, unrelated Job mutation, cleanup or
new continuation is authorized by the intake-only decision. Any later work must
respect the real failed drain and retained target state, without replay or
changing accepted bytes. Intake restoration itself supplies no backup acceptance.

The exact attempt still ends **2026-11-01T23:00:00Z**. Original Keycloak point
cutoff/durability/RPO and native/TLS horizons are not renewed. Complete accepted
recovery, later Administrator-only signatures/readbacks, non-dry validation and
honest M1/M2 remain unfinished. **4.27 stays in-progress, 4.1 closed and Timesheets
3.6 open/FAIL**. No retirement, upgrade, Rancher or deployment ran; frozen intent
and original production tasks remain unchanged.


## Publisher-owner handoff; recovery still stopped — 2026-11-01

The [concrete publisher-owner handoff](../../../../../eng/cluster-management/MEMORIES-DRAIN-OWNER-HANDOFF.md) names the exact unowned
EventStore Job/Pod, the owner's required disposition and the separately reviewed
conditions for a new recovery continuation. Owner release alone cannot authorize
replaying the failed drain. The unchanged global predicate counts every matching
Pod object; no exclusion, acceptance relaxation or unrelated mutation is proposed.

The [local-only reconciliation](../../../../implementation-artifacts/evidence/epic-4/4-27/20261101t180645z-s427-drain-owner-handoff/verification.json) passed all 23 accepted input hashes,
the five pre-append tracking hashes, the single intake restoration intent/result/
decision, unchanged failed quiescence and exact three-stage stopped journal.
These are retained-byte checks. Source/publisher readiness remains the historical
**2026-11-01T17:21:29Z** observation; this continuation made no live reads or
operational requests. Original records and clocks remain fixed, with the exclusive
attempt end **2026-11-01T23:00:00Z**. No new owner/incident approval or recovery
continuation is supplied. **4.27 stays in-progress, 4.1 closed and Timesheets
3.6 open/FAIL**; original production tasks and frozen intent remain unchanged.


## Drain publisher released by its owning workflow — 2026-11-02

The [disposition receipt](../../../../implementation-artifacts/evidence/epic-4/4-27/20261102t200246z-s427-drain-publisher-absence/disposition.json) supersedes the earlier "unowned"
label. Pod `mcpcli-417-20261101-00c6a713/eventstore-nkkwj` (UID
`d888a907-5fb9-4684-9b52-a6f827582884`, Job UID `4b8f43cb-…`) belonged to McpCli
Story 4.18's temporary operator environment. Its `mcpcli-417-` prefix comes from the
shared operator-setup helper.

**Root cause.** The user approved that environment at **2026-11-01T14:04:49Z**, and it
was deployed at 14:05:19Z. That was 53 minutes into this recovery attempt, and neither
approval checked the other workflow.

**Release.** The environment's approved scope included its own cleanup. McpCli 4.18
deleted the namespace with a server-enforced UID precondition at
**2026-11-01T19:50:54Z** and completed at 19:51:13Z, about 2.5 hours after the failed
drain. Its test Redis PV went with it under the reviewed `Delete` reclaim policy.
[Byte-identical copies](../../../../implementation-artifacts/evidence/epic-4/4-27/20261102t200246z-s427-drain-publisher-absence/mcpcli-4-18-cleanup-20261101/receipt.json) of McpCli's
git-ignored cleanup receipt are retained.

**Attribution.** When asked on 2026-11-02, the user did not recognize the removal ("Not
me / not sure"). The actor was identified afterwards from local Codex session logs, and
the user has not confirmed that attribution.

**Open custody gap.** The receipt says the 4.18 private backups and journals were kept,
but that private `/tmp` folder held only `clients/` on 2026-11-02. This is deferred to
McpCli 4.18 evidence retention.

**Second publisher.** A second McpCli environment, `mcpcli-417-20261102-6383083d`,
ran EventStore publisher `eventstore-q7qqz`. The user approved it at 11:26:33Z on
2026-11-02. It ran from 12:07Z and its reviewed runner cleaned it up by 14:15Z.
[Its records](../../../../implementation-artifacts/evidence/epic-4/4-27/20261102t200246z-s427-drain-publisher-absence/mcpcli-4-18-environment-20261102/cleanup.json) are retained.

The unchanged global predicate counts every Pod labelled `dapr.io/app-id=eventstore`
in any namespace. A successor outage must therefore freeze every EventStore-publishing
workflow, not only McpCli's. Approvals for such workflows must also check for an
open recovery window.

**Fresh observation.** A [read-only observation](../../../../implementation-artifacts/evidence/epic-4/4-27/20261102t200246z-s427-drain-publisher-absence/observation.json) at
**2026-11-02T20:02:46Z** used checksum-verified kubectl v1.34.9 against the same
cluster (kube-system UID `b5860674-…`). It made nine reads and found:
- zero Pods matching the `mem.py` selector, in two reads;
- both namespaces absent;
- no `mcpcli-*` namespaces;
- no PV claimed from them.

These reads are not the drain predicate, so `drainPass` stays false. No mutation,
signing, replay or stopped-attempt record change occurred.

**Successor attempt.** The stopped attempt still ends at **2026-11-01T23:00:00Z**. Earlier
analysis found that its tools and policy refuse every entrypoint after that time; this
run did not re-execute them. A successor needs:
- a new RID bundle and signed policy;
- fresh Keycloak/OpenBao/Memories captures and a TLS/node horizon;
- a reviewed cleanup of held targets `recovery-4-0-kc`/`recovery-4-0-bao`;
- the EventStore-publisher freeze above;
- Administrator decisions on the window, the freeze and the held targets.

**4.27 stays in-progress, 4.1 closed and Timesheets 3.6 open/FAIL.**

## Production KubeSphere retirement accepted — 2026-11-30

Completed all 19 retirement phases natively on `kube-system` UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557` with zero workload/PVC/namespace loss, verified by signed Administrator-accepted outcome [s427-accept-20261130t1623z/result.json](../../../../implementation-artifacts/evidence/epic-4/4-27/s427-accept-20261130t1623z/result.json) (`SHA-256: 4f3e49c841bd9d5fc48c7c461ee21f8afde680a782c4581fd497e23c668997c1`, `state: accepted`, `productionRetirementAccepted: true`, `finishedAt: 2026-11-30T16:25:32Z`). Four Administrator-resolved incidents recorded (`s427-incident-20261130t{0941,1111,1252,1454}z`), 4 surviving `jpiquot` authority UIDs preserved for Story 4.28, 30/30 PVCs Bound with 0 UID mismatches, and fresh post-retirement external-etcd (`rev=53566208`, `2,238` keys, S3 version `1796055660731686`) + 128-file node recovery bundle (S3 version `1796055686271932`) isolated-restore verified and handed off to Story 4.1 (upgrade gate remains closed until Story 4.1 executes). See [4-27-retire-kubesphere-without-changing-workload-data.md](story-retire-kubesphere-without-changing-workload-data-plan.md) for the full closeout trail.

### [spec-4-27-record-drain-publisher-absence.md](../../../archive-v6/spec-4-27-record-drain-publisher-absence.md)

- Original build status: done.
- Recorded baseline: c869f1c7b6b86bd693911ad10e328235ea697da8.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The stopped 4.27 recovery attempt `20261101t131121z` failed its drain because Pod `mcpcli-417-20261101-00c6a713/eventstore-nkkwj` was publishing. `MEMORIES-DRAIN-OWNER-HANDOFF.md` asks for that workload's disposition, its time and its exact identities to be recorded. On 2026-11-02 the namespace was found already deleted. It belonged to McpCli Story 4.18's temporary environment, approved on 2026-11-01. No removal receipt exists in McpCli or Platform, and the 4.18 private `/tmp` working folder was emptied. Asked on 2026-11-02, the user answered "Not me / not sure", so the actor and time are unknown.

**Approach:** Record the release honestly. Using the checksum-verified kubectl v1.34.9 and context `jpiquot@local`, take one fresh read-only observation:
- the cluster identity;
- the namespace's absence;
- the count of Pods matching `dapr.io/app-id=eventstore` across all namespaces, which is the same selector `mem.py` uses;
- the absence of any PV whose claim belongs to the deleted namespace.

Check local session records for who removed it, and when, without assuming either. Save a sanitized evidence receipt under `evidence/epic-4/4-27/`. Add a dated checkpoint to the handoff, the 4.27 story and spec, and the operator docs.

**Decisions (2026-11-02):**
- The user chose "record the release only". Preparing the successor recovery is a separate later run. It needs a new RID bundle, a new signed policy, new captures and a held-target cleanup decision, plus the user's window, freeze and held-target choices.
- The removal is recorded as "observed absent, actor/time unrecorded" and flagged as an unexplained deletion, unless local records identify the actor.

**Limits:**
- This observation does not pass drain. A successor attempt must still prove a zero global publisher count in both drain samples, 65 seconds apart.
- Make no cluster mutation.
- Do not replay or overwrite any stopped-attempt record or tool.
- Do not run the recovery tools that are bound to the expired RID.
- Leave sprint story 4.27 `in-progress`. The workflow's review/done sprint sync is not applied to this broader story.
- Commit only this spec's files. Other sessions' working-tree changes stay untouched.

</frozen-after-approval>

## Implementation Notes

**Actor found.** Local Codex logs settled the "who and when":
- Session `rollout-2026-11-01T13-22-28-01a1970f…` was working McpCli 4.18. It deleted the namespace with a server-enforced UID precondition at 2026-11-01T19:50:54Z and finished at 19:51:13Z.
- This happened inside the approved packet's review window, roughly 2.5 hours after the 17:21Z drain failure.
- The receipt exists, but in McpCli's git-ignored `.artifacts/`. That is why it looked unrecorded. It is bound here by SHA-256.
- The disposition is recorded as "released by its owning workflow", and the user's "Not me / not sure" answer is noted.

**Surprise: a second publisher.** McpCli environment `mcpcli-417-20261102-6383083d` (Pod `eventstore-q7qqz`) ran from 12:07Z to 14:15Z on 2026-11-02 and was cleaned up. It is recorded as a lesson for the successor outage window.

**Discrepancy, recorded but not acted on.** The 4.18 private root claimed to keep its backups and journals, yet it held only `clients/` on 2026-11-02.

**Observation.** The read-only observation ran at 2026-11-02T20:02:46Z:
- kubectl v1.34.9, SHA-256 `73bb6f50…`, the same binary as McpCli's provenance record;
- `jpiquot@local` against `https://192.168.1.30:6443`, kube-system UID `b5860674…`, which matches earlier evidence;
- two reads of the `mem.py` selector, both zero;
- both namespaces absent, no `mcpcli-*` namespaces, no PVs claimed from them.

The script made only `get`, `version` and `config view` calls.

**Files changed:**
- New folder `../../../../implementation-artifacts/evidence/epic-4/4-27/20261102t200246z-s427-drain-publisher-absence/` with `observation.json`, `observe.py` and `disposition.json`.
- The same dated checkpoint appended to the handoff, `NEXT-OPERATOR-ACTION.md`, `STAGING-PREREQUISITES.md`, the Timesheets staging-dependency handoff, and the 4.27 story and spec.
- Sprint status unchanged: 4.27 is already in-progress.

**After review.** The patch round copied the McpCli cleanup and second-environment records into the evidence folder, byte-identical with their bound hashes. It also recorded:
- the root cause: environment approval at 14:04:49Z and deployment at 14:05:19Z, inside the recovery attempt;
- the second environment's user approval, at 11:26:33Z on 2026-11-02;
- the `mem.py` SHA-256 and the kubectl provenance;
- that the user has not confirmed the attribution.

The six-document checkpoint was regenerated. It now keeps "4.1 closed / Timesheets 3.6 open/FAIL" and requires a freeze of every EventStore-publishing workflow.

This frozen Intent said no removal receipt existed and the actor was unknown. That was what we knew before the McpCli `.artifacts/` receipt and the Codex logs were found. The receipt records the corrected facts.

**Verification.**
- All seven hashes of the copied records were recomputed and match.
- Every new relative link resolves from all six documents.
- `disposition.json` parses.
- `git diff --check` is clean.

## Review Triage Log

| Finding | Verdict | Route | Evidence |
|---|---|---|---|
| 4.1/Timesheets status wording changed | medium | patch | Earlier checkpoints said "4.1 closed, Timesheets 3.6 open/FAIL"; the new text said "blocked" and dropped Timesheets. Restored. |
| Root-cause timeline missing | medium | patch | McpCli `approval.json` shows 14:04:49Z, and infrastructure started at 14:05:19Z, inside RID 13:11:21Z–23:00Z. Added. |
| Lesson too narrow, never a requirement | medium | patch | The `mem.py:109` selector counts every Pod with the app-id. Generalized, and added to the successor requirements. A cross-repo guard was deferred. |
| Hashes bound to ephemeral files | medium | patch | The receipts were in git-ignored `.artifacts/` and in `/tmp`. Byte-identical copies are now retained, and the Codex call timestamp is cited. |
| Custody requirement vs PV deletion and missing backups | medium | patch + defer | The PV deletion follows the approved packet's reviewed cleanup lifecycle, now recorded. The private-root loss is unexplained, so it is deferred. |
| Second environment's authorization undocumented | medium | patch | The user approval at 11:26:33Z (review `26a2b4f2…`) and the reviewed-runner cleanup were found in the Codex log and added. PV absence is covered by the claimRef check. |
| Receipt thinner than its predecessor | low | patch (partial) | Added the read-only request count and Timesheets field. Pre-append tracking hashes were rejected as ceremony. |
| "Refuse every entrypoint" not verified this run | low | patch | Now marked as carried over and not re-executed. |
| observe.py self-proof gaps | low | patch (partial) | Added the `mem.py` SHA-256 and kubectl provenance. The `assert` under `-O` and per-read timestamps were rejected: a one-off script run with `-I`, and start/end times are recorded. |
| "Unowned" label and 417/418 naming | low | patch | Supersession and prefix origin added. |
| User never confirmed the attribution | medium | patch | Marked as not confirmed by the user, in both the receipt and the documents. |
| Spec gaps (frozen facts, verification, sanitization) | low | patch (partial) | Frozen Intent can't be edited, so a correction note and a verification list were added. Sanitization was rejected: session IDs and local paths are not secrets and are already common in this repo. |

### [spec-4-27-native-client-certificate-delivery.md](../../../archive-v6/spec-4-27-native-client-certificate-delivery.md)

- Original build status: done.
- Recorded baseline: 693390a790d95a9bad9b1bd9cc0f0f3052f3fbef.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The retained native recovery client uses a certificate/key pair, but `NativeTLS` delivers bearer tokens only.

**Approach:** Add explicitly selected, custody-bound certificate delivery alongside bearer authentication, verified offline with public activation disabled.

## Boundaries & Constraints

**Always:** Pin profile, principal, audience, credential bytes and identity/custody hashes. Preserve exact CA trust, deadlines, native requests, source/target separation and cleanup. Load keys through sealed memory descriptors. Preserve historical evidence: 4.27 in-progress, 4.1 closed, Timesheets 3.6 open/FAIL.

**Never:** Access actual credentials/configuration/endpoints; allocate recovery attempts/policies; issue operational certificates; sign recovery documents; upload, recover, mutate infrastructure or activate execution. No profile sniffing, fallback, mixed authentication or persistent/logged keys. Synthetic fixtures confer no authority.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
| --- | --- | --- | --- |
| Client certificate | Bound PEM pair, explicit profile | Install exact pair; omit Authorization | Cleanup/deadline before success |
| Bearer | Bound bearer profile | Preserve wire behavior and audience selection | No fallback |
| Binding drift | Unknown/mixed profile, altered principal/audience/identity/custody/secret | Refuse before dispatch | Sanitized refusal |
| Invalid material | Malformed/mismatched pair or unsupported encrypted key | Refuse without prompt or lookup | Close all owned descriptors |
| Timeout/cancellation | Expiry/interrupt during loading, exchange or cleanup | No late success; preserve primary interrupt | Independent cleanup; no retry |
| Default invocation | Missing connector or public activation request | Refuse before credential/config/network access | Gate stays closed |

</frozen-after-approval>

## Code Map

- Paths below are under `eng/recovery-preparation/` unless stated otherwise.
- `recovery_execution_boundary.py`: extend `NativeBinding`/`NativeTLS`; reuse `Credential.descriptor`, `sealed`, `_close_owned`, `remaining`. Explicit profile defaults to bearer for compatibility; certificate/key envelope stays inside hashed secret bytes.
- `_execution_boundary_fixtures.py`, `test_recovery_execution_boundary.py`: reuse distinct clusters/credentials and inert composition.
- `RECOVERY-EXECUTION-BOUNDARY.md:73` documents the gap; `eng/cluster-management/NEXT-OPERATOR-ACTION.md:91` records the certificate profile. Read documentation only.
- Preserve historical transport/enrollment modules, common schemas and S3. Story 4.26 keeps actual qualification separate from fixtures.

## Tasks & Acceptance

**Execution:**
- [x] `recovery_execution_boundary.py` — add bounded certificate parsing, sealed descriptor installation and header selection; retain mandatory connector injection and existing guards.
- [x] `test_native_client_certificate.py` (new), `_execution_boundary_fixtures.py`, `test_recovery_execution_boundary.py` — cover every matrix row using static synthetic fixtures, real `SSLContext` loading and socket-free `MemoryBIO` peer verification; include missing/wrong-key controls, sealing, cancellation, descriptor preservation and source/target composition.
- [x] `RECOVERY-EXECUTION-BOUNDARY.md`, `eng/cluster-management/NEXT-OPERATOR-ACTION.md`, `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-retire-kubesphere-without-changing-workload-data-plan.md` — append results and remaining prerequisites.
- [x] `_bmad-output/implementation-artifacts/evidence/epic-4/4-27/native-client-certificate-delivery/` (new) — record commands, results, matrix coverage and source hashes separately from historical evidence.

**Acceptance Criteria:**
- Given distinct credentials, when all four plans compose, then native exchanges preserve bound audiences, client identities and semantic guards.
- Given a no-op/wrong-certificate loader, when handshake tests run, then peer verification detects incorrect authentication.
- Given passing fixtures, when handoffs change, then credential/authority/runtime qualification, system/target/proof-consumer integration and actual recovery remain pending; gates stay closed.

## Implementation Notes

No intent gaps or irreversible effects; local code/tests/docs only. Clean starting tree on `main`, HEAD `693390a790d95a9bad9b1bd9cc0f0f3052f3fbef`. Capture this spec's baseline at implementation; preserve the parent baseline.

Implementation dispatch coordination: the parent session already rendered and owns the bmad-build workflow. This subagent task is its Step 3 handoff; implement from this file without recursively rendering or re-entering that workflow.

## Spec Change Log

### Review 5 — exchange entry, current-error provenance and complete evidence checks

Re-derive from exact `native-client-certificate-delivery/review-4/sources/`, preserving that complete 331-test candidate and every earlier packet. The four implementation/test files are returned to the original baseline before dispatch. KEEP all 331 positive behaviors, all 55 focused test names, all 24 registration subcases, every prior ownership/EMFILE/caller-history/cleanup regression, original-byte PEM and real TLS/CA/wire/composition controls, frozen intent, historical prefixes and closed operational gates. Adapt structural injection selectors only while preserving each actual reached transition and assertion.

The parent independently reran the seven suites (331/0), receipt/parser controls and original sweeps (299 line, 2,309 opcode, 81 secondary). Those passing results do not cover the newly reproduced defects. Preserve `/tmp/bmad427-blind-probes.py`, `/tmp/bmad427-parent-guard-entry.py` and `/tmp/bmad427-independent-vhepcj6t/` as adverse/pre-correction material in a separate new `review-5/` packet. Do not relabel prior candidate success as current qualification.

- Protect the earliest exchange-body transitions and lifetime-guard invocation for an already owned prepared stream. Parent C-owned probes interrupt placeholder allocation, the guard-call line and guard function entry; all currently leave the stream/file open. Retain independent cleanup and exact primary propagation even if metadata is unavailable or the helper never enters. Add direct no-dispatch, exact-descriptor and C-owned release regressions for each transition, and include a prepared-stream entry sweep/control alongside acquisition-created peers. The tested guarantee remains bounded; terminal interruptions after completed release remain separately classified.
- Select the current exchange's primary failure independently of stale exception-object history. A saved/reused loading KeyboardInterrupt whose pre-existing `__context__` contains an older handled KeyboardInterrupt currently propagates the older object when no handler is active at exchange entry. Track provenance within this exchange rather than treating the oldest historical context as current. Preserve existing secondary-interrupt and caller-handler tests; add this saved-context regression with exact object assertions and cleanup checks.
- Create a new receipt checker in `review-5/`; leave every historical checker/receipt unchanged. Parse all three bound cancellation-sweep results, require no findings/unraisable exceptions and reconcile target totals, terminal counts and verified release/propagation flags with receipt metadata. Add isolated hash-consistent adverse sweep and count/terminal mismatch controls. Require independently defined complete dependency-source and supporting-packet inventories; add coherent empty/omitted inventory controls and prove omitted dependencies cannot silently drift. Compare verbose executed test identities against each required suite's actual source test inventory; reject same-count plain-OK unrelated or repeated-test transcripts with coherently updated hashes and unchanged passing claims. These are reproducibility checks, not authenticity or operational authority.
- Add a socket-free real mutual TLS positive with both client/server contexts capped at TLS 1.2, asserting the negotiated version, original client identity and native header/body behavior. Preserve default negotiated-protocol tests.

Run all seven required suites after corrections, zero skips, plus updated finite cancellation controls and executable receipt self-tests. Bind new sources/snapshots/logs/runtime/checkpoints and current full HEAD separately from the original baseline. Append verified outcomes to the three handoffs. No actual credentials/configuration/endpoints, operational helpers, recovery allocation/signing/upload/recovery, activation, staging/commit/push or unrelated workspace edits. Original 4.27/sprint stay in-progress, 4.1 closed and Timesheets 3.6 open/FAIL.

### Review 4 — protected lifetime entry and executable qualification controls

Re-derive from exact `native-client-certificate-delivery/review-3/sources/`, preserving that complete 325-test candidate and every earlier packet. The four source/test files are returned to the original baseline. KEEP all 325 positive behaviors and 49 focused test names, 24 registration subcases, owned connector construction and prepared handoffs, exact expected-inode adoption, pre-acquisition C-owned scan reservations, all isolated EMFILE/constructor-return tests, scoped caller-context handling, bounded idempotent stream cleanup, byte/count bounds, exact real TLS peer/wire/CA checks, original frozen intent and closed operational gates. Adapt structural injection selectors when code changes, but each preserved transition must still be reached and asserted, never replaced by an early refusal.

Parent verified both new resource leaks and the remaining cancellation behavior. New adversarial scripts/results are `/tmp/bmad427-single-trace.py`, `/tmp/bmad427-single-trace.json`, `/tmp/bmad427-line748.py`, `/tmp/bmad427-double-trace.py`, `/tmp/bmad427-double-trace.json`, `/tmp/bmad427-opcode-trace.py`, `/tmp/bmad427-opcode-trace.json`. Retain these original adverse records separately in new `review-4/` evidence; current regressions and updated sweeps provide new results, not relabeled historical successes.

- Establish custody within the native lifetime guard. A prepared owned stream must close if `_DescriptorCustody.__init__` is interrupted at entry, during initialization or on return before the caller stores the result. Preserve safe ownership of the already-known prepared stream while custody metadata is partial or unassigned; no request may be dispatched. Add direct partial/return regressions with a C-owned synthetic descriptor where applicable.
- Remove unprotected cleanup and handler-entry transitions exposed by Python 3.14's exception table. A single cancellation at the initial stream-cleanup `try:` currently leaks a successfully authenticated peer; secondary cancellation at the fallback `except` header / `try:` currently bypasses active error custody. Restructure the lifetime coherently instead of adding another unprotected outer level. Verify exact primary interruption through acquisition/active cleanup, release of every known stream/input, no retry of effects and no late success. Qualify finite tested cancellation patterns; a new interrupt during terminal propagation after all cleanup is complete is a separate external cancellation, not a promised signal-atomic return boundary.
- Replace the cleanup identity `any(...)` generator with an explicit bounded loop. Parent reproduced KeyboardInterrupt becoming unraisable in generator-finalization opcodes while exchange returned success. Avoid that generator destructor path; check current success/cancellation sweeps for resource leaks and swallowed cancellations.
- Accept the demonstrated TLS-valid compact-base64 PEM and leading blank-line forms without normalizing installed bytes. Keep strict envelope fields, supported unencrypted labels, separate material/count/envelope limits, noninteractive loading and actual SSLContext key/certificate validation. Avoid ambiguous/unbounded regex backtracking when loosening whitespace/line wrapping. Add positive real-loader/peer and original-byte checks; retain malformed/encrypted/mismatch negative controls.
- Complete the direct qualification controls: combine a lost raw syscall result with a second interruption during scan/registration, asserting both injections and exact descriptor preservation; fail midway through a trusted owned stream constructor after a C-owned resource is acquired and prove partial cleanup. Retain all existing simpler transitions.
- Enforce the private acquire postconditions before native dispatch: its return must be None and the resulting stream must satisfy the owned-stream protocol. Parent demonstrated a wrapped acquire returning an object, or assigning an unsupported stream, currently reaches success. Refuse these protocol violations and retain ownership cleanup; add direct no-dispatch tests. This is no claim of safety for arbitrary hostile/unowned third-party resources.
- Extend the new receipt checker to require the seven expected named suites and their bound command mapping (counts remain data), reject expected-failure/non-passing summaries, and exercise actual hash-consistent FAILED, skipped and expected-failure transcript variants with unchanged success claims. Add a coherent suite-omission negative control. The prior self-test's metadata-only mutations do not catch a parser hardcoded to OK/zero skips. Preserve review-3 checker/receipts and put corrected checker and bound results only in review-4.

Run the required seven-suite verification after corrections, zero skips. Preserve all historical packets, source snapshots, prefixes, signing/recovery originals and unrelated workspace work. Record current full HEAD separately from the original baseline. No credential/configuration/endpoints, recovery allocation/signing/upload/recovery, activation, operational helper replay or Git staging/commit/push. Original 4.27/sprint remain in-progress, 4.1 closed and Timesheets 3.6 open/FAIL.

### Review 3 — complete ownership handoffs and bounded cleanup

Re-derive from the exact `native-client-certificate-delivery/review-2/sources/` candidate, preserving that entire 315-test packet and all earlier packets. Implementation files are returned to the original baseline before dispatch. KEEP all 315 passing behaviors, 39 focused test names, 24 registration subcases, the new raw-result/reuse/fallback tests, fixture collection checks, byte/count controls, exact TLS identities/wire/CA assertions, disabled activation and null operational qualification. Keep frozen intent and all historical handoff prefixes unchanged.

Parent independently reproduced the review probes with `/usr/bin/python3.14 -I -S -B /tmp/bmad427-blind-probes.py`; source and results are available at `/tmp/bmad427-blind-probes.py` and `/tmp/bmad427-blind-probes.json`. Retain them with their original adverse results in a new `review-3/` packet; supply updated executable regressions as current evidence, rather than relabeling old invocations as passing.

- Acquire native streams into shared custody before a connector can return or its caller can be interrupted before STORE_ATTR. Define an explicit private owned-connector handoff; audit repository callers and adapt fixtures consistently. A known stream must already have an owner during acquisition and constructor/return interruption. Keep explicit connector injection and refusal before live work; never silently select a native connector or authentication fallback. Preserve bearer wire behavior. Actual connector/runtime qualification remains pending.
- Enforce the expected allocator identity at registration, not only during an earlier enumeration. A descriptor replaced after discovery and before registration must not be adopted or closed. Preserve raw transfer recovery, completed-close/reuse safety and all registration interruptions. Qualify the tested process-local ownership protocol, without claiming protection from arbitrary hostile descriptor-table mutation outside that protocol.
- Recovery must work or refuse without leaking if the memory allocation consumes the last available descriptor. Do not depend on opening an extra `/proc/self/fd` directory after the interrupted allocation. Arrange recovery resources before acquisition, with owned C-level release state, or use another bounded mechanism that retains exact identity. Cover isolated RLIMIT_NOFILE exhaustion, including at least the raw memfd-result transition; restore the child process's limit and preserve unrelated descriptors. No actual host or operational limit changes.
- Scope primary-error recovery to the current exchange. A caller's already handled KeyboardInterrupt in `__context__` must not replace a new loading interruption. Retain the original current-exchange interrupt through secondary recording/cleanup failures, including the existing double-interrupt regressions.
- Give owned streams bounded independent cleanup covering two interruptions inside close before release, plus the already tested entry transitions. Preserve the first current-exchange cancellation and attempt all remaining resources. Define and test safe idempotent release semantics: a close that completed before Python bookkeeping/cancellation must not retry a reused unrelated descriptor. Do not claim safety for arbitrary unsupported/non-idempotent third-party closers, infinitely repeated interruptions or kernel stalls.
- Restore fixture-owned cleanup when Native.exchange allocates its inert stream before context/profile validation; invalid profile/CA refusal must leave no open fixture stream.
- Extend the new content checker to compare recorded unittest totals/skips/outcomes against the actual bound transcripts, with an isolated coherent metadata/count negative control. Preserve the review-2 checker unchanged and document historical spec checkpoints separately from later workflow status/triage edits. Produce a new review-3 source/log/runtime/checkpoint packet, not edits to review-2. The unsigned receipt confers no external authenticity or operational authority.

All changes remain local code/tests/docs. No credential/configuration/endpoints, operational certificate issuance, recovery attempt/policy allocation, signing/upload/recovery, staging/commit/push or operational helper replay. Another shared-workspace operation recorded candidate changes at `56c783bcd005e3ce0c728dc72e440a696a91d034`; preserve that history and unrelated work. Preserve the original baseline. Original story/sprint 4.27 remain in-progress, 4.1 closed and Timesheets 3.6 open/FAIL.

### Review 2 — raw allocation and outer cleanup

Re-derive from `../../../../implementation-artifacts/evidence/epic-4/4-27/native-client-certificate-delivery/review-1/sources/`, preserving that complete 305-test candidate and its packet. The implementation files are again returned to the original baseline before dispatch. KEEP every prior positive behavior, test name and logged preservation requirement, including stateful owners, format/chain tests and all 24 registration subcases.

Root reproduced raw memfd/duplicate handles lost before STORE_FAST assigns the syscall result. Ownership must cover that underlying handoff too. Establish a unique local allocation identity in shared custody before creating the memory file, and recover only this allocator's exact matching memory descriptors after an interrupted result transfer. A duplicate shares that new memory-file identity. Never claim, close or retry unrelated/reused descriptors. This is cleanup of newly allocated process-local memory, not recovery-attempt allocation, service discovery or operational scope. Preserve the compatibility contract of legacy raw callers without claiming those historical paths gain this qualification.

Root also reproduced primary interruption replacement while `remember` initially assigns the error and at exchange's final cleanup entry, plus an open owned stream when cancellation skips the outer stream-close line. Guard the whole native lifetime through final cleanup. Preserve the original active interruption even if initial recording or later cleanup is interrupted; its exception context is available when a second interruption occurs during the first handler. Keep the shared owner/error state available to the outer guard. Attempt release of all known owned streams and descriptors, including interruption at cleanup entry. Add direct regressions for these demonstrated transitions and custody-backed duplication, write, chmod and sealing failures; do not replace prior tests with early refusals that never reach their injection sites.

Correct the certificate-count test by asserting the over-limit loader mock was not called; its raised assertion currently supplies the expected refusal after a mutated count guard. Add independent material-size refusal checks whose envelopes remain within the other bounds and assert no loader dispatch. Fixture collections must distinguish None from explicit empty inputs and reject mismatched lengths instead of silently using defaults or truncating zip.

Retain a new `review-2/` packet and append final handoffs. Include a content-based executable receipt checker for recorded source/snapshot/log hashes and frozen spec checkpoints; demonstrate coherent working/snapshot drift still fails the receipt binding. Explain the prior checker's precommit HEAD/index restriction without modifying it. Record Python patch version, interpreter identity, OpenSSL version and OS/release/architecture, omitting hostnames. Preserve unrelated concurrent Story 2.3/deferred-ledger edits and identify their exclusion from this scoped work. No new permission checkpoint or operational action is required.

### Review 1 — descriptor ownership re-derivation

Re-derive the implementation from the exact initial snapshots in `../../../../implementation-artifacts/evidence/epic-4/4-27/native-client-certificate-delivery/sources/`; implementation files were returned to the preserved baseline before dispatch. Those snapshots and the initial receipts remain historical candidates. Do not replay historical recovery tools or replace prior packets.

The initial allocator returns a raw descriptor before its caller registers ownership; a return/opcode interruption leaks that descriptor. The shared closer can retry a descriptor number after a successful close and close a replacement opened by an interruption handler. A second cleanup-transition interrupt can also replace the original loading interrupt. Root reproduced all three using synthetic descriptors and no sockets. Keep ownership and the primary error available across allocation, installation, cleanup and exceptional returns. Register ownership within allocation before returning; use an owned close abstraction/state that cannot retry a released raw number. A loading interrupt must survive a later cleanup interrupt while all remaining owned resources receive cleanup attempts. Preserve existing callers and safe parent descriptors. These requirements add no public activation or credential acquisition.

Accept ordinary valid PEM CRLF and missing-terminal-newline forms without changing the original bytes installed. Keep strict envelope fields, material/count bounds and encrypted-key refusal. Add real loading/handshake coverage for traditional RSA and EC keys, a valid certificate chain and an independently isolated over-limit count case. Make the fd 3 precondition explicit in its isolated fixture, retaining its bytes/flags.

KEEP all 297 existing passing behaviors/tests, exact source/target peer DER and CA checks, no-op/wrong-loader controls, all four plans, native wire/preconditions, bearer compatibility, sealed memory custody, semantic stops, null qualifications and disabled activation. Preserve the approved frozen block, parent status and historical handoff prefixes. Retain a new corrected-source packet and append updated handoffs; do not overwrite the initial candidate. Keep the initial spec hash reproducible using `spec-implementation-checkpoint.md`, and retain the independent probe invocation with new evidence.

## Review Triage Log

### Review 1 — three independent layers

| Finding | Verdict | Evidence / route |
| --- | --- | --- |
| B1 allocator return before registration | medium | Root return-event probe leaked one sealed descriptor before append; register inside allocation and retain ownership across returns. Group with E1/V1; bad_spec. |
| B2 completed-close retry | medium | Root interrupted after close, opened a replacement with the same number, and observed the helper close that unrelated descriptor. Correct owned close semantics; bad_spec. |
| B3 valid PEM formatting | medium | Real SSLContext accepted CRLF/no-terminal-newline pairs while the boundary refused before dispatch. Preserve exact valid PEM forms; direct correction included in re-derivation. |
| B4 spec receipt hash | low | Review status legitimately changed after the initial receipt. Exact original bytes matching its hash are now retained in spec-implementation-checkpoint.md; preserve the receipt and bind final state separately. Direct evidence correction. |
| B5 traditional key positive coverage | low | Tests use EC PKCS#8 only while the parser/docs support traditional RSA/EC. Add direct real-loader regressions during re-derivation. |
| B6 chain/count coverage | low | The oversized repeated-chain case does not isolate the count limit, and no positive chain exists. Add direct chain and count cases during re-derivation. |
| B7 same-CA alternative negative control | low | Existing real-peer and composition checks independently assert exact DER, and the wrong-issuer control proves loader replacement fails. A new same-CA credential family adds fixture complexity without a demonstrated surviving defect; reject optional extension. |
| B8 implicit fd 3 precondition | low | Descriptor snapshots check all existing descriptors, but the fixture does not explicitly arrange fd 3 and its contents. Make the precondition explicit as a direct test correction. |
| B9 reverse mixed profile coverage | low | Both-certificate plans already exercise real TLS at both endpoints; mixed selection exercises source certificate/target bearer only. No incorrect selection was demonstrated; reject extra branch/fixture complexity. |
| B10 independent probe retention | low | Original report truthfully identifies parent tool-transcript provenance; preserve the exact executable invocation with corrected evidence for reproducibility. Direct evidence correction. |
| E1 allocator return before registration | medium | Root reproduced the same leaked descriptor on a sealed return event; group with B1/V1, bad_spec. |
| E2 primary interrupt replaced | medium | Root injected loading KeyboardInterrupt followed by cleanup-transition SystemExit; the latter escaped. Preserve the shared primary error through cleanup; bad_spec. |
| V1 allocator transfer Other finding | medium | Verified alongside B1: outer and helper lists are both empty at interrupted transfer; group with B1/E1, bad_spec. |

No findings are deferred. Ownership entries require coherent internal re-derivation; the remaining direct corrections are included in that pass. Frozen intent is unchanged and no new operational approval is inferred.

### Review 2 — corrected candidate

| Finding | Verdict | Evidence / route |
| --- | --- | --- |
| B21 raw syscall result before assignment | medium | Root opcode probes at STORE_FAST low/fd each left one descriptor open. Register a recoverable allocator identity before the raw syscall; group with E21, bad_spec. |
| B22 interruption during primary recording | medium | Root loading KeyboardInterrupt followed by SystemExit at remember's assignment propagated the secondary. Preserve the active original context through recording; bad_spec. |
| B23 outer descriptor cleanup transition | medium | Root reproduced secondary SystemExit escaping the final exchange cleanup line despite stored primary. Group with E23; bad_spec. |
| B24 custody-backed internal failure coverage | low | Existing failure cases mainly cover the compatibility branch or preallocation refusal; add direct new-branch duplication/write/chmod/sealing regressions during re-derivation. |
| B25 isolated material-size bounds | low | Existing oversized envelope/certificate cases conflate bounds. Add direct limit-isolating, no-loader-dispatch assertions during re-derivation. |
| B26 fixture default/truncation | low | Explicit empty collections are replaced by bearer defaults and zip silently truncates unequal lengths. Directly distinguish None and check lengths. |
| B27 executable receipt hash verification | low | Prior checker verifies preservation/snapshot equality, while root separately checked receipt hashes. Add a complete content-based receipt checker so later reviewers can reproduce that check directly. |
| B28 precommit-only checker | low | It intentionally binds the preparation HEAD/index; that limitation was not explicit beside its invocation. Document the limitation and supply the new content checker without rewriting prior evidence. |
| B29 missing runtime environment metadata | low | Interpreter/OpenSSL patch versions and platform are absent from the packet, limiting reproduction of strict TLS/opcode behavior. Record these nonsensitive runtime facts. |
| B30 unrelated Story 2.3/deferred edits | false | These appeared concurrently after the clean task baseline and were preserved by both implementation agents. They have no certificate dependency and are excluded from this scope; the workflow diff includes the entire shared tree. |
| E21 raw syscall result transfer | medium | Root verified the same two one-descriptor leaks; group with B21, bad_spec. |
| E22 outer stream cleanup entry | medium | Root interrupted after a successful real MemoryBIO exchange and observed stream.closed=False. The structure predates the feature but is exposed on the new certificate path; include its ownership in the outer native guard, bad_spec. |
| E23 final cleanup replaces primary | medium | Root verified stored KeyboardInterrupt is replaced by final-cleanup SystemExit; group with B23, bad_spec. |
| V21 count test false positive | low | Pre-verified in-memory {0,15} to {0,16} mutant still passes because the mocked loader raises the Refusal-producing error. Add assert_not_called; direct test correction included in re-derivation. |

No finding is deferred. Internal ownership findings require coherent re-derivation; all direct test/evidence corrections are included. The approved frozen intent and closed operational gates remain unchanged.

### Review 3 — review-2 candidate

| Finding | Verdict | Evidence / route |
| --- | --- | --- |
| B31 connector return before stream registration | medium | Parent reran the retained opcode probe: connector returned a real MemoryBIO stream, STORE_ATTR cancellation left it open. Exposed by the newly qualified lifetime; owned acquisition is required. bad_spec; shared with E31. |
| B32 discovery/registration identity gap | medium | Parent reran the probe replacing the discovered memory fd before register; cleanup closed the unrelated replacement. Expected identity must reach adoption. bad_spec. |
| B33 descriptor exhaustion | medium | Isolated parent probe consumed the last fd with memfd_create; listdir failed EMFILE and fd 3 leaked without an owner. Recovery resources must precede allocation. bad_spec. |
| B34 caller exception context | medium | Parent probe called exchange within a handled caller KeyboardInterrupt; remember propagated that older object instead of the new loading interrupt. Bound context traversal to this exchange. bad_spec. |
| B35 two close interruptions | medium | Parent probe made the first two close calls interrupt before release; stream remained open. Cover this supported bounded two-interrupt pattern. bad_spec. |
| B36 non-idempotent close/reuse | medium | Parent probe released the raw fd before bookkeeping, opened a same-number replacement, then observed a retry close it. The trusted stream release protocol needs explicit idempotent ownership and qualification; arbitrary unsupported closers gain no safety claim. bad_spec. |
| B37 exact byte-limit positives | low | Exact-limit positive parser tests are absent, but current <= guards accept those lengths and no incorrect behavior was demonstrated. Reject optional fixture construction; existing independent oversized/no-loader controls remain. |
| B38 repeated complete fd scans | low | Successful allocations are rescanned. No timeout/late-success or everyday fixture failure was shown, and remaining(deadline) rejects late success; reject speculative state/optimization complexity. Exhaustion correctness remains separately accepted as B33. |
| B39 unrelated Story 2.3 revision evidence | false | The qualification README is explicitly dated 2026-10-23 and links exact revision/source receipts; subsequent pointer movement does not change that historical assertion. No current certificate qualification consumes it. |
| B40 log-summary metadata cross-check | low | The checker binds log hashes and duplicated JSON totals without parsing actual unittest summaries. Current logs match 315, but an accidental coherent count error would escape. Direct checker/test correction, patch included in re-derivation. |
| E31 connector result ownership | medium | Same independently reproduced open-stream outcome as B31; preserve its own finding row and resolve with owned acquisition. bad_spec. |
| E32 removed fixture finally | low | Original baseline Native.exchange closed its already-created stream in finally; the current TLS delegation loses that cleanup before connector entry on invalid profile/CA. Direct finally restoration, patch included in re-derivation. |

Verification Gap Reviewer found no gaps and independently ran all 39 focused tests successfully. All six blind probes were rerun by the parent; no findings are deferred. Non-frozen ownership instructions are amended above; lower direct patches are included in this coherent re-derivation. Frozen intent is unchanged.

### Review 4 — review-3 candidate

| Finding | Verdict | Evidence / route |
| --- | --- | --- |
| B41 unprotected initial cleanup try | medium | Parent reran the line-748 reproducer: a single KeyboardInterrupt leaves a successfully authenticated MemoryStream open. Python exception-table coverage needs coherent lifetime repair. bad_spec. |
| B42 fallback-entry and terminal cancellation | medium | Parent reran all 72 secondary targets: headers at 759/760 replace the current primary before fallback handling. Protect active cleanup/error custody, bad_spec. Terminal sites 783/784 occur after every resource is closed; signal atomicity after completed cleanup is explicitly outside the finite qualification. |
| B43 compact / leading-blank PEM | medium | Parent loaded both exact synthetic cert/key forms with real SSLContext successfully, while the current boundary refused. Direct bounded grammar/original-byte correction, patch included in re-derivation. |
| B44 generator-finalization cancellation | medium | Parent separately hit recover genexpr opcodes 108/110: KeyboardInterrupt went to sys.unraisablehook and exchange returned success. Replace the short-circuit generator with a direct loop; patch included. |
| B45 combined raw-result / recovery cancellation | low | Existing tests cover raw-result and registration faults separately; the three-spare-scan rationale lacks its combined direct control. Add the exact two-injection regression as direct qualification work. |
| B46 partially acquired stream constructor | low | Existing transitions stop before constructor acquisition or on normal return. Direct C-owned mid-construction failure coverage pins the newly documented close-on-partial contract; patch included. |
| B47 acquire postconditions | low | Parent exercised both wrapped return-object and unsupported-stream assignment; each reached status 200 despite the private protocol. Direct return/type postcondition checks plus no-dispatch tests, patch included. |
| B48 required suite inventory | low | Parent coherently removed telemetry-postgres and adjusted hashes/totals in an isolated copy; checker accepted the incomplete required run. Add the fixed seven-suite name/command mapping and omission control; patch included. |
| B49 expected-failure outcome details | low | Parent parser returned tests=1/skips=0/outcome=OK for an expected-failure transcript, counting a non-pass as passed. Reject non-passing details and test a bound transcript variant; patch included. |
| B50 child interpreter selection | low | Recorded commands, parent interpreter/hash and isolated children all use the explicitly qualified /usr/bin/python3.14. Mixed runtimes require departing from that pinned invocation. Reject broader cross-interpreter support/qualification; retain the measured command. |
| E41 custody constructor before guard | medium | Parent injected __init__ return with a prepared stream: original interrupt propagated but stream remained open. Entry/partial/return ownership repair is required, bad_spec. |
| V41 failed/skipped transcript controls | low | Pre-verified reviewer mutation hardcoding parsed OK/zero skips survived self-test and accepted adverse copied transcripts. Add actual FAILED/skipped hash-consistent log controls, direct patch included. |

All 12 findings have individual verdicts. The verification reviewer otherwise found the native paths covered; parent also reproduced B43/B44/B47/B48/B49 using inert/local fixture data. No finding is deferred. Ownership defects require the non-frozen coherent re-derivation above; frozen intent remains unchanged and all three candidate packets remain historical evidence.

### Review 5 — review-4 candidate

| Finding | Verdict | Evidence / route |
| --- | --- | --- |
| B51 stale saved exception context | medium | Parent reran the inert probe: an existing older context on the current loading KeyboardInterrupt replaces it outside an active caller handler (`propagatedOld=True`, `propagatedCurrent=False`). Current-exchange error provenance needs coherent repair; bad_spec. |
| B52 exchange body before guard | medium | Parent C-owned probe interrupts placeholder allocation and guard invocation; exact cancellation propagates while both prepared stream and file remain open. Protect initial exchange ownership; bad_spec, shared root with E51. |
| B53 unchecked adverse sweep outcome | medium | Parent isolated-copy probe inserted a descriptor-preservation failure and coherently rebound its log hashes; verifier still accepted zero-findings metadata. Parse/reconcile actual sweep outcomes in a new checker; bad_spec. |
| B54 dependency inventory omission | low | Parent reproduced acceptance with empty sourceSha256; imported dependencies outside the four snapshots then lack their promised bindings. Direct fixed-inventory/checker controls included in re-derivation. |
| B55 packet inventory omission | low | Parent reproduced acceptance with empty packetFileSha256; supporting checker/sweep/runtime files lose their advertised checks. Direct complete-inventory correction included in re-derivation. |
| B56 same-count unrelated test identities | low | unittest_summary checks totals/plain OK, with no executed-name comparison; replacing only verbose test labels preserves acceptance. Direct suite-identity comparison and a same-count negative control included in re-derivation. |
| B57 sweep invocation occurrences | low | Sweep intentionally records unique function/location targets, and direct tests independently reach both input allocations, all 24 registration subcases and later cleanup passes. No additional incorrect later-invocation behavior was demonstrated. Reject expanded occurrence-wide sweep machinery; add the specifically demonstrated prepared-entry control under B52. |
| B58 TLS 1.2 positive | low | Both peers permit TLS 1.2 but no test caps negotiation there; the minimum-protocol authentication path lacks a positive control. Include one direct real-peer qualification test in re-derivation. |
| B59 composition disposal test shape | low | The cited test now exercises actual startup before hosted-service resolution, so its single disposal assertion no longer exercises a resolved owner. The same file separately marks failure then explicitly disposes PlatformCompositionWorkspace, and PlatformRunIsolationReviewTests covers registered owned workspace disposal. No runtime failure is shown; reject an additional unrelated integration fixture as disproportionate to this narrow assertion gap. |
| B60 macOS containment claim | maybe-false | The one-line macOS comparison change belongs to concurrent committed composition work, not certificate delivery. No failing macOS path was supplied and this Linux run cannot settle Path.GetRelativePath behavior on the proposed filesystem configurations. A native macOS reproduction is needed; reject this unverified low-impact documentation/implementation suggestion. |
| E51 guard helper entry | medium | Parent injects at _guard_native call entry with a prepared io.FileIO-backed stream; the body/finally never runs, leaving its exact descriptor open. Same ownership defect as B52; bad_spec. |

Verification Gap Reviewer found no gaps and independently passed all 55 focused cases and the receipt self-test. Every reported finding has its own verdict; nothing is deferred. Non-frozen implementation/evidence instructions are amended above and frozen intent stays exact.

### Review 6 — corrected review-5 candidate

| Finding | Verdict | Evidence / route |
| --- | --- | --- |
| B61 invalid-protocol generator finalization | medium | Parent reran the inert invalid-stream probe: GeneratorExit finalization receives KeyboardInterrupt, sys.unraisablehook records it and Refusal replaces the exact interrupt. Replace the existing bounded method-check generator with an equivalent explicit loop; same postconditions/state and no public surface, so direct patch with a regression. |
| B62 destructive replay instructions | low | README directly invokes run-seven-suites.py, whose own-directory log/result writes change timing bytes and invalidate the receipt. Correct the replay instructions to preserve bound evidence; direct documentation patch. |
| B63 omitted verification command records | low | Parent reproduced verificationCommands=[] being accepted while the recorded five commands disappear. Add the fixed existing command/log inventory and coherent omission control; direct metadata correction. |
| B64 omitted historical preservation inventory | low | Parent replaced the preservation inventory with an empty object, rebound its hash and corrupted a review-4 source; verifier accepted. Pin the complete preserved inventory independently and add this exact omission/corruption control; direct receipt correction. |
| B65 coherent sweep target reduction | low | Parent reproduced acceptance after coherently changing every recorded count and bound result to a smaller claimed run. The actual independent run reproduced all 307/2369/93/32 targets with no omissions. Proving arbitrary coherently rewritten execution histories would need another independently pinned trace enumeration or execution layer; reject that additional machinery for this rare unsigned-receipt scenario. Existing adverse-result and mismatched-count controls remain required. |
| B66 descriptor status flag snapshot | low | descriptors() includes fstat and F_GETFD but omits F_GETFL, so broad preservation assertions miss status-flag drift. Include the existing status flags in that snapshot; direct test-helper correction. |
| B67 peer ownership before readiness assertion | low | StartAsync normally attempts teardown on failed peer startup, but its returned RunId can still identify incomplete cleanup. The live test asserts readiness before adding that identity, losing its final retry when teardown is incomplete. Pre-existing concurrent Story 2.5 fixture; defer. |
| B68 independent final lifecycle cleanup | medium | The current live test's finally loop awaits down and asserts emptiness without per-owner error collection; one failure bypasses every later owner. Pre-existing concurrent Story 2.5 fixture; defer with E61. |
| B69 untyped peer container selection | medium | The scanner returns all containers labelled for a run; the live fixture calls redis-cli on the first ID without checking resource identity. The provisioning suite already selects resourceId=redis explicitly. Pre-existing concurrent Story 2.5 proof can fail on another container; defer. |
| B70 extra live cancellation variants | low | The scenario list contains four outcomes and no cancellation variants; no cancellation defect was demonstrated. Reject expanding this unrelated live fixture for an optional coverage suggestion. |
| E61 final cleanup abort | medium | The cited actual loop has no per-owner catch; an exception or leftover assertion skips later owners. Same pre-existing Story 2.5 defect as B68; defer together after preserving this separate verdict. |

Verification Gap Reviewer found no gaps and independently passed all 59 focused cases and the review-5 receipt self-test. The parent independently passed 335/0, all six frozen matrix rows, all receipt/parser controls and the full finite sweeps with unchanged source hashes. Scoped survivors are direct corrections to demonstrated existing states, so no re-derivation or review-loop increment is required. Preserve the entire 335-test candidate before patches; current corrected-source verification must be bound separately. Frozen intent and operational gates remain unchanged.

## Verification

- `/usr/bin/python3.14 -I -S -B eng/recovery-preparation/test_native_client_certificate.py` — all matrix rows pass; no skips/sockets/actual credentials.
- Run existing boundary/authentication/readback/S3 suites; broaden only for changed contracts or failures.
- `git diff --check`; verify preserved evidence and handoff prefixes. No staging, commits, push or historical executor replay.


### Implementation verification — 2026-10-23

- Captured the original spec bytes in `../../../../implementation-artifacts/evidence/epic-4/4-27/native-client-certificate-delivery/spec-baseline.md`; SHA-256 `f72434a4c132f84aa4da71cba698b701cd27e4ff3ecb4431002f9daae07afb1a`. Parent baseline `693390a790d95a9bad9b1bd9cc0f0f3052f3fbef` remains unchanged.
- Corrected-source seven-suite verification passes 297 tests, zero skips: certificate 21, boundary 45, readback 12, policy authentication 13, S3 42, common adapter 94 and telemetry 70. Full commands, transcripts, source hashes and matrix coverage are in the separate native-client-certificate-delivery packet.
- Parent independent cancellation audit first observed two unreleased sealed descriptors when interrupting the first installation-cleanup line. Exchange ownership now persists through that transition; the focused regression passes and the repeated parent probe reports zero unreleased descriptors with the primary interrupt preserved. The initial 296-test logs remain under `first-candidate/` and do not qualify corrected code.
- Handoff prefixes and tracked historical evidence are byte-preserved; frozen intent, historical executor/enrollment modules, common schemas, S3 and parent baseline remain unchanged. No staging, commits, push or historical executor replay occurred.
- Fixture results confer no operational authority. All actual credential/authority/runtime, store/system/target/proof-consumer and recovery qualifications remain pending. Public activation stays disabled; 4.27 stays in-progress, 4.1 closed and Timesheets 3.6 open/FAIL.

### Review-1 re-derivation verification — 2026-10-23

- Re-derived the four implementation/test sources from the exact initial `sources/` snapshots. The initial packet and snapshots remain byte-preserved; the new corrected-source packet is `native-client-certificate-delivery/review-1/`.
- Persistent, registered descriptor owners now span allocator return/opcode, registration entry/append and owner-constructor returns. A C-level close owner prevents retrying a released raw number. Shared error custody preserves the original loading `KeyboardInterrupt` through later cleanup-transition `SystemExit`; all remaining owned inputs receive cleanup attempts. Direct regressions and independent parent probes pass with zero unreleased descriptors and safe replacement descriptors preserved.
- Real TLS/MemoryBIO regressions add traditional RSA and EC keys, a positive intermediate chain with missing-chain control, isolated 16/17-certificate count checks below the byte limits, byte-exact CRLF/no-terminal-newline loading, and explicit isolated fd 3 sentinel/flag preservation. All 297 initial test names/behaviors remain covered; the seven suites pass **305 tests, zero skips** (29 certificate + 45 boundary + 12 readback + 13 authentication + 42 S3 + 94 common + 70 telemetry).
- The historical spec receipt's SHA-256 remains reproducible from `spec-implementation-checkpoint.md`; this review captures its dispatch spec and final verification checkpoint separately. The original independent parent probe invocation is archived byte-for-byte and labeled as historical; current structured-ownership regressions and their exact suite command provide current reproducibility.
- Three handoffs append the results and remaining prerequisites. Public activation remains disabled; actual credential/authority/runtime, system/target/proof-consumer and recovery qualification remain pending. Frozen intent and parent baseline remain unchanged; **4.27 stays in-progress, 4.1 closed and Timesheets 3.6 open/FAIL**. No staging, commits, push or historical executor replay occurred.


### Review-2 re-derivation verification — 2026-10-24

- Re-derived the four implementation/test files from the complete review-1 snapshots, preserving all 305 prior tests and all 24 registration subcases. The historical packets and checkpoints remain byte-preserved; new evidence is retained in `native-client-certificate-delivery/review-2/`.
- Unique shared allocator identities precede raw memory-file creation. Exact-identity recovery covers memfd/duplicate syscall results interrupted before local assignment, for both certificate/key allocations; inode-aware owners distinguish new allocations reusing old raw numbers and preserve unrelated/reused descriptors. Legacy raw callers keep their prior compatibility contract without gaining this qualification.
- Shared stream/error custody spans the whole exchange and guarded fallback cleanup. Original interruptions survive a second interruption during initial recording, either descriptor-cleanup entry or both stream-cleanup entries; all known owned inputs and the real MemoryBIO peer receive release attempts. These direct tests establish the specified two-interrupt patterns, not immunity to indefinitely repeated asynchronous cancellation.
- Added direct custody-backed duplicate/write/chmod/sealing failure regressions, independent material-size refusals with envelopes within other bounds, an explicit no-loader assertion for certificate-count refusal, and None/empty/length checks for fixture collections. All seven suites pass **315 tests, zero skips** (39 certificate + 45 boundary + 12 readback + 13 authentication + 42 S3 + 94 common + 70 telemetry).
- A new executable content-based receipt checker verifies recorded source/snapshot/log and frozen-spec checkpoint hashes. Its isolated mutation test changes both working source and snapshot coherently and confirms rejection against the receipt binding. The original review-1 checker remains unchanged and is explicitly documented as preparation-HEAD/index dependent. Runtime metadata records Python 3.14.4, exact interpreter identity, OpenSSL 3.5.5 and Linux/release/architecture without hostnames.
- Three handoffs append results and remaining prerequisites. Concurrent unrelated Story 2.3, deferred-ledger and submodule edits remain excluded and preserved. No staging, commits, push or historical executor replay occurred. Frozen intent and parent baseline remain unchanged; actual credential/authority/runtime, system/target/proof-consumer and recovery qualifications remain pending. Public activation stays disabled; **4.27 stays in-progress, 4.1 closed and Timesheets 3.6 open/FAIL**.


### Review-3 re-derivation verification — 2026-10-24

- Re-derived the four implementation/test files from exact review-2 snapshots; all historical packets, checkpoints, handoff prefixes and the parent's six original adverse probe results remain byte-preserved. The new packet is `native-client-certificate-delivery/review-3/`. The original baseline and shared-workspace history are preserved.
- Explicit private owned connectors register stream placeholders before constructor acquisition or retain prepared streams before handoff. Raw callbacks refuse before credential/context access; all repository callers were audited and adapted. Safe partial construction and idempotent C-owned release are required. Direct regressions cover constructor/connector returns, prepared STORE_ATTR cancellation, two inside-close interruptions and completed-close/reused-fd safety.
- Allocation placeholders enter custody before C-owned scan reservation and memory-file creation. Exact expected identity reaches adoption. Isolated child RLIMIT_NOFILE cases cover one-free-fd reservation failure, raw memfd/duplicate last-slot transitions and duplication EMFILE, restoring the child limit and preserving unrelated descriptors. Constructor/reservation/return interruptions also retain ownership. The tested process-local protocol does not claim protection from arbitrary hostile descriptor-table mutation.
- Current-exchange exception custody excludes already handled caller context and retains the original interrupt through secondary recording/cleanup failures. Fixture-owned finally cleanup closes already-created streams on invalid profile/CA refusal. All 315 prior behaviors, 39 focused names and 24 registration subcases remain. The seven suites pass **325 tests, zero skips** (49 certificate + 45 boundary + 12 readback + 13 authentication + 42 S3 + 94 common + 70 telemetry).
- The new content checker additionally parses bound unittest counts/skips/outcomes and rejects isolated coherent metadata drift, while retaining the coherent source/snapshot control. Review-2's checker is unchanged. Historical full spec checkpoints are separately bound from later workflow status/triage edits; frozen intent remains exact. The unsigned receipt provides reproducibility only, with no external authenticity or operational authority. Runtime metadata records exact interpreter/Python/OpenSSL and OS/release/architecture without hostnames.
- Three handoffs append the results and remaining prerequisites. Actual credential/authority/runtime, system/target/proof-consumer integration and recovery remain pending. Unsupported/non-idempotent third-party closers, infinitely repeated interruptions and kernel stalls remain unqualified. Public activation stays disabled; **4.27 stays in-progress, 4.1 closed and Timesheets 3.6 open/FAIL**. Unrelated concurrent Story 2.3/2.4, deferred-ledger, sprint-workflow and submodule edits are preserved and excluded. No staging, commit, push or historical executor replay occurred.


### Review-4 re-derivation verification — 2026-10-24

- Re-derived the four implementation/test sources from exact review-3 snapshots. All 107 historical packet files, all 325 prior behaviors, all 49 focused names, all 24 registration subcases, frozen intent and handoff prefixes remain preserved. The original adverse single/double/opcode scripts/results are archived unchanged in `native-client-certificate-delivery/review-4/`; current executable sweeps are separate. Original baseline `693390a790d95a9bad9b1bd9cc0f0f3052f3fbef` and preparation HEAD `56c783bcd005e3ce0c728dc72e440a696a91d034` remain separately recorded.
- One lifetime guard now covers custody constructor entry/partial/return and three independent cleanup-invocation passes. Exact current-primary cancellation survives the tested acquisition/active-cleanup transitions, every known prepared/current stream and input is released, and effects are never retried. Explicit loops avoid cleanup-generator finalization. Direct controls combine lost raw results with second scan/registration cancellation, fail trusted construction after C-owned acquisition, and reject non-None acquire results or unsupported streams before dispatch. Caller-handled cancellation/ordinary exceptions neither replace new acquisition/loading interruptions nor poison successful exchanges.
- Linear bounded PEM framing accepts compact-base64 and leading-blank forms without normalizing installed bytes; real loader/exact-peer positives and malformed/encrypted/mismatch, byte/count, CA/wire, source/target composition, descriptor preservation and deadline controls remain. The seven suites pass **331 tests, zero skips** (55 certificate + 45 boundary + 12 readback + 13 authentication + 42 S3 + 94 common + 70 telemetry).
- Current sweeps cover **299 single-line, 2,309 opcode and 81 secondary-line targets**, with no leaks, swallowed cancellations or unraisable exceptions. Five terminal secondary targets are separately recorded only after peer/descriptor release is proved; a new interrupt after completed cleanup is a separate external cancellation, with no signal-atomic return promise. Unsupported/non-idempotent third-party closers, arbitrary hostile descriptor mutation, infinitely repeated interruptions and kernel stalls remain outside qualification.
- The new content checker requires all seven suite names and pinned command mapping, parses actual bound summaries and rejects non-passing details. Its isolated controls run real same-count unittest FAILED/skipped/expected-failure/unexpected-success transcripts, coherently bind their bytes/hashes while preserving original success claims, and require rejection; coherent suite omission, command drift, metadata drift and source/snapshot drift also reject. Review-3 and earlier checkers remain unchanged. Runtime/interpreter/OpenSSL and OS/release/architecture omit hostnames; full spec checkpoints remain separate from later workflow status edits. The unsigned receipt confers no authenticity or authority.
- Three handoffs append results and remaining prerequisites. Actual credential/authority/runtime, system/target/proof-consumer integration and recovery remain pending. Public activation stays disabled; **4.27 stays in-progress, 4.1 closed and Timesheets 3.6 open/FAIL**. Unrelated concurrent work is preserved and excluded. This offline pass accessed no actual credential/configuration/endpoints and performed no allocation/signing/upload/recovery, staging/commit/push or operational helper replay.

Shared-workspace provenance: preparation HEAD remains
`56c783bcd005e3ce0c728dc72e440a696a91d034`; a concurrent operation recorded
`b2ff52312b01db65aef3e8b60fb56681ae97d70a` (`fix: story 4.27`) during this pass.
That history is preserved and the observed current HEAD is separately bound in
`review-4/current-head.txt`; this pass performed no Git staging/commit/push.


### Review-5 re-derivation verification — 2026-10-24

- Re-derived the four implementation/test sources from exact review-4 snapshots, preserving every prior packet, all 331 prior behaviors, all 55 focused names, all 24 registration subcases, historical handoff prefixes and frozen intent. Original parent probes and the complete independent pre-correction run remain byte-preserved in the new `native-client-certificate-delivery/review-5/` packet.
- The first exchange-body transition now begins the protected lifetime. Prepared C-owned stream release survives placeholder allocation, guard invocation and guard function-entry interruption even without metadata. Current-call traceback provenance excludes stale saved exception context and recognizes the same active caller exception re-raised by loading. Direct regressions assert exact primary objects, no credential/context/native dispatch where applicable, descriptor identity/flag preservation and C-owned release.
- Socket-free real mutual TLS capped at TLS 1.2 asserts both negotiated versions, original client identity and exact native PATCH headers/body. Default protocol negotiation and all earlier PEM/CA/wire/composition/deadline/cleanup controls remain. The seven required suites pass **335 tests, zero skips** (59 certificate plus 45 boundary, 12 readback, 13 authentication, 42 S3, 94 common and 70 telemetry).
- Updated finite controls pass **307 line, 2,369 opcode, 93 secondary-line and 32 prepared-entry targets**, with no findings or unraisable exceptions. One final cleanup-invocation target is classified only after descriptor/peer release is verified; a new cancellation after completed release remains an external cancellation, with no signal-atomic return promise. Unsupported closers, arbitrary hostile descriptor mutation, indefinitely repeated interruptions, kernel stalls and actual connector/runtime remain unqualified.
- The new receipt checker reconciles actual bound sweep outcomes/counts/terminal release/propagation flags, requires independent complete dependency-source/supporting-packet inventories and compares verbose executed identities with all seven actual source test inventories. Executable isolated controls reject hash-consistent adverse sweeps, count/terminal mismatches, empty/omitted inventories, omitted dependency drift and same-count plain-OK unrelated/repeated transcripts. Actual FAILED/skipped/expected-failure/unexpected-success controls retain required test identities, preserving an independent hardcoded-parser mutation control. Historical checkers/receipts remain unchanged. Full spec checkpoints, current full HEAD, source/snapshot/log and nonsensitive runtime bytes are separately bound. This unsigned packet confers reproducibility only, not authenticity or authority.
- Three handoffs append verified outcomes and remaining prerequisites. Actual credential/authority/runtime, system/target/proof-consumer integration and recovery remain pending. Public activation stays disabled; **4.27 stays in-progress, 4.1 closed and Timesheets 3.6 open/FAIL**. Unrelated concurrent work is preserved and excluded. No actual credentials/configuration/endpoints, operational helper replay, recovery allocation/signing/upload/recovery, staging/commit/push or infrastructure mutation occurred.


### Final direct-patch verification — 2026-10-24

- All scoped review survivors are corrected. Independent verification passes **336 tests, zero skips**, all six frozen matrix rows, all finite sweeps (307 line / 2,341 opcode / 93 secondary / 32 prepared-entry), receipt self-tests and both parser/invalid-protocol mutation controls. The invalid-protocol mutation is an intentionally adverse run and is not counted among passing qualification suites.
- The exact 335-test candidate, 215 pinned historical files, original adverse probes, every prior test name/behavior and frozen intent are preserved. Full final command transcripts/source hashes and review outcomes are retained in [independent final evidence](../../../../implementation-artifacts/evidence/epic-4/4-27/native-client-certificate-final-verification-20261024/verification.json).
- Three pre-existing concurrent Story 2.5 lifecycle findings are deferred; none blocks this native-certificate scope. The parent 4.27 story/sprint remains in-progress, 4.1 closed and Timesheets 3.6 open/FAIL. Actual operational prerequisites remain pending and public activation stays disabled. The scoped no-staging/commit/push instruction remains in force.

### [spec-4-27-independent-immutable-provider-transport.md](../../../archive-v6/spec-4-27-independent-immutable-provider-transport.md)

- Original build status: done.
- Recorded baseline: 95ee736dd43df51f328126ff48113e42b2bd4c6d.

<frozen-after-approval reason="user explicitly requested scoped specification and implementation">

## Intent

**Problem:** `ImmutableReadbackDriver` has an exact read contract but its provider interface refuses. Offline execution preparation needs a concrete independent provider implementation.

**Approach:** Implement a dormant, explicitly bound S3 HTTPS provider, exercising complete request/response mechanics through inert streams and synthetic credentials. Repository evidence identifies Scaleway Object Storage, `fr-par`, `https://s3.fr-par.scw.cloud`, and bucket `hexalith-recovery-points`; no production configuration is loaded or selected by default.

## Boundaries & Constraints

**Always:** Pin `ProviderBinding`, original CA bytes/hash, explicit region, reader identity/custody/secret and separate writer hashes. Retain the base refusing interface and default refusal before credentials/network without an injected connector. Independently check exact-version object metadata and `GetObjectRetention`. Preserve existing changes, historical evidence and public activation refusal. Story 4.27 stays in-progress, 4.1 closed, Timesheets 3.6 open/FAIL.

**Never:** Access real credentials/production endpoints; load environment/config/default credentials; allocate recovery attempts/policies; sign recovery documents; upload, mutate, recover, deploy or open operational gates. Only synthetic protocol authentication HMAC is exercised. No SDK defaults, proxy, redirects, retry, list/discovery, writer fallback or latest/null aliases.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
| --- | --- | --- | --- |
| Exact read | Bound validator, TLS CA, endpoint, version, matching GET and retention API | Owned metadata/read/close handle; verified length and SHA-256 at bounded EOF | Existing typed driver response only after cleanup |
| Binding drift | Wrong reader/writer/CA/store/endpoint, malformed secret envelope | No dispatch | Fixed refusal |
| Metadata drift | Wrong/missing version, length, encryption, lock, retention; API disagreement | Reject before exposing body | Close every owned stream |
| Hostile HTTP/XML | Duplicate/oversized headers, ambiguous length, encodings, redirect, malformed/DTD/duplicate XML | Bounded rejection, no fallback | Sanitized refusal |
| Body drift | Short/oversized/changed/nonbytes data, surplus after Content-Length | No successful EOF or driver result | Poison and release handle |
| Deadline/cleanup | Expiry during connector, writes, headers, retention/body/EOF/close; close failure or cancellation | One immutable absolute budget; no successful late result | Attempt cleanup independently; primary interrupt preserved |

</frozen-after-approval>

## Code Map

- `eng/recovery-preparation/immutable_readback_driver.py`: retain stable sibling bootstrap, `ProviderBinding`, base interface and driver. Add concrete `S3ImmutableProvider` here, keeping source inventory coverage without new source dependencies.
- `eng/recovery-preparation/recovery_execution_boundary.py`: reuse `Credential.descriptor`, deadline/refusal conventions and strict TLS patterns; preserve boundary and runner behavior.
- `eng/recovery-preparation/recovery_adapters.py`: reuse exact parsed `Artifact`, bounded sizes and timestamp/hash/schema helpers.
- `eng/recovery-preparation/_execution_boundary_fixtures.py`: synthetic credentials, public fixture CA, inert composition; no modifications required.
- `eng/kubernetes-upgrade/recovery_readiness.py:50` and `GUARDED-RECOVERY-PREPARATION.md:174`: both retention representations must match. `../../../../implementation-artifacts/evidence/epic-4/recovery-destination-setup.md` establishes S3 destination and separate applications.
- Previous completed Story 4.26: retain historical outcomes, custody separation and independent authority/runtime qualifications. Epic-4 context cache is current.

## Tasks & Acceptance

**Execution:**
- [x] `eng/recovery-preparation/immutable_readback_driver.py` — add explicit provider/CA/region constructor and inert connector injection; strict hostname-verifying TLS using only pinned CA; validate all bindings before connector work.
- [x] Same file — implement read-only SigV4 path-style exact `versionId` GET plus `retention=&versionId=...`; narrow JSON secret `{accessKeyId, secretAccessKey}`; canonical encoding and region/service/date authentication. Retention XML and GET lock headers must match the artifact. Bounded HTTP framing, partial writes, streaming count/hash, terminal EOF and owned cleanup share one absolute deadline.
- [x] `eng/recovery-preparation/test_immutable_s3_provider.py` — cover every matrix row with inert streams and synthetic credentials, verify actual wire authentication against an independent oracle/vector, default refusal, TLS/credential separation, cancellation/cleanup and composition with existing driver for policy/signature/recovery input.
- [x] `eng/recovery-preparation/RECOVERY-EXECUTION-BOUNDARY.md`, `eng/cluster-management/NEXT-OPERATOR-ACTION.md`, story file — append current protocol/results/remaining integrations without rewriting historical checkpoints.
- [x] New `../../../../implementation-artifacts/evidence/epic-4/4-27/20261023-immutable-provider-transport/` under implementation artifacts — record focused command/results, source hashes and offline limitations separately from historical evidence.

**Acceptance Criteria:**
- Given matching synthetic observations, when exact read completes, then both provider and driver verify streamed length/hash and all resources close before success.
- Given any matrix failure, when invoked, then no successful recovery input or sanitized success survives and no extra/fallback request occurs.
- Given the public entry point or absent connector, when invoked, then activation remains disabled without credential/config/network access.

## Implementation Notes

Intent gaps: none. Irreversibles: none; offline local changes only. Footprint: one provider module, one focused suite, appended handoffs and separate verification. User authorized preservation of the pre-existing dirty tree and specification followed by implementation; no additional approval checkpoint is needed.

Implemented in the inventoried provider module with 32 focused tests; 233 existing tests also pass (265 total, zero skips). Parent inspection added configuration snapshot, UTF-8/declaration validation and post-hash deadline regressions. Exact historical file and handoff-prefix checks pass. The unrelated Builds submodule changed concurrently; this task made no writes there and records that drift separately. Every matrix row has passing coverage in the focused suite.

Final corrections pass 42 provider tests plus all 233 existing tests (275 total, zero skips); complete final transcripts live in the separate review-1 packet. The exact-trust-anchor test detects an in-memory wrong-CA substitution. All eleven retained review items are resolved, one optional evidence extension was rejected, and no findings were deferred. The scoped implementation spec is done; the enclosing Story 4.27 and sprint remain in-progress by explicit user instruction.

## Spec Change Log

Review pass 1 adds direct implementation/test corrections without changing frozen intent: dispatch binding after callbacks, cancellation-safe ownership, standalone retention expiry, exact TLS trust-anchor assertions and boundary coverage. Keep inert defaults, exact wire authentication, both retention APIs, independently verified streaming, historical evidence and closed operational gates. Initial 265-test evidence/source snapshots remain separate from corrected-source verification.

## Review Triage Log

| Finding | Verdict | Evidence / route |
| --- | --- | --- |
| B1 driver callback binding drift | medium | The dispatch clock callback can change the concrete provider endpoint after the early check. Snapshot provider/binding and validate immediately before dispatch; patch. |
| B2 subclass binding-check bypass | medium | Exact-type check omits inherited S3 implementations. Include inherited providers in the same dispatch binding guard; patch with B1. |
| B3 expired standalone retention | medium | Matching metadata with expired retention can reach verified EOF outside driver composition. Refuse expired retention and clamp the standalone deadline to remaining retention; patch. |
| B4 malformed CA with matching digest untested | low | Digest mismatch cases do not exercise PEM parsing; add a coherent malformed-CA refusal case as a direct test correction; patch. |
| B5 successful body above 65536 bytes untested | medium | Existing small chunks do not establish full-size reads across the advertised cap. Add a large multichunk success test; patch. |
| B6 hostile second-response recv untested | low | Shared framing is tested on the first response, but independent release of both streams deserves explicit second-response cases; patch. |
| B7 shorter per-read deadline untested | medium | The current min is correct, but replacing it with the original deadline would evade existing tests. Cover shorter live and expired caller deadlines; patch. |
| B8 exclusive handle ownership undocumented | low | The driver uses one sequential owner; state that requirement in the private handle contract, avoiding an unnecessary concurrent API; direct documentation patch. |
| B9 vector derivation command not retained | low | Literal target/date/scope/secret, fixed result and independent wire parser already make the vector reproducible. No demonstrated incorrect result; reject optional extra derivation artifact. |
| B10 focused transcript absent | low | The initial record truthfully summarizes observed tool output. The required post-fix verification will capture a complete log; patch evidence then. |
| V1 TLS CA identity verification gap | medium | Reviewer substituted the other fixture CA in memory and all 32 tests still passed. Assert exact independently decoded DER trust anchors; patch. |
| R1 cancellation before release loses ownership | medium | Parent line-level synthetic interrupt before EOF close produced closed=false, retained-owner=false, closeCalls=0. Retain ownership through cleanup and handoff; add line-interruption regressions for open/read/close; patch. |

## Design Notes

Connector contract: `(SSLContext, exact_endpoint, absolute_deadline) -> owned stream` with bounded `settimeout/send/recv` and nonblocking `close`. It must enforce the deadline inside connection/TLS work and own any resources it cannot return. There is no automatically selected live connector. Each subsequent read clamps to the original deadline; later caller deadlines cannot extend it. Provider handles are terminal after failure/close. Failed closes get bounded best-effort release but still refuse success.

S3 has no mandatory stored SHA-256 metadata: normalized `sha256` is the pinned expected hash, verified independently from bytes at EOF by provider and driver; never describe it as a provider checksum. Optional provider hash metadata must not replace body verification. Retention timestamps may normalize zero fractional seconds to the artifact's exact UTC instant. Do not require an undocumented retention-response version header; check it if present and bind the exact query. No plaintext spool or whole-object provider buffering.

Protocol references: [Scaleway supported APIs](https://www.scaleway.com/en/docs/object-storage/api-cli/using-api-call-list/), [S3 GetObject](https://docs.aws.amazon.com/AmazonS3/latest/API/API_GetObject.html), [GetObjectRetention](https://docs.aws.amazon.com/AmazonS3/latest/API/API_GetObjectRetention.html), [SigV4](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_sigv-create-signed-request.html). Public documentation reads are separate from prohibited production endpoint access.

## Verification

Run `/usr/bin/python3.14 -I -S -B eng/recovery-preparation/test_immutable_s3_provider.py`, existing readback/boundary/authentication suites and unchanged common/telemetry suites. Require no skips, no external socket activity, no fabricated operational acceptance. Inspect public activation and append-only preservation separately.

### [spec-4-27-recovery-execution-boundary.md](../../../archive-v6/spec-4-27-recovery-execution-boundary.md)

- Original build status: done.
- Recorded baseline: 858d02c05eb837a4ee85c5215430201f117dc24d.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Revision-4 preparation lacks native execution, independent immutable readback and policy-authentication drivers.

**Approach:** Implement these drivers and test their composition with the existing runner using inert transports and local fixtures. Public live activation stays disabled; store orchestration and actual recovery remain separate prerequisites.

## Boundaries & Constraints

**Always:** Preserve existing sources/packets/signed originals and scoped destination, signer, validator, owner and maintenance decisions. Bind request/tool/dependency bytes and credential identities; enforce bounded I/O/deadlines and sanitized errors. Fixture success leaves qualification null, 4.27 in-progress, 4.1 closed and Timesheets 3.6 open/FAIL.

**Never:** Access actual credentials/endpoints or perform recovery/infrastructure/signing/upload operations. Supply no public activation, ambient authentication, discovery, shell, redirect, retry or historical-executor fallback. Allocate no RID/policy, refresh no expiry and trust no authentication boolean.

## I/O & Edge-Case Matrix

| Scenario | Input | Expected behavior | Failure |
| --- | --- | --- | --- |
| Composition | Bound requests and inert drivers | Typed responses; authentication before dependent requests | No operational acceptance |
| Identity drift | Wrong tool, dependency, cluster, CA, principal or credential custody | Refuse before dispatch | Sanitized stop |
| Immutable input | Exact version, bytes, hash, length, AES256, COMPLIANCE and retention | Return only independently checked input | Unknown/mismatch stops |
| Signature | Original buffers, pinned signer/trust/namespace and exact policy scope | Cryptographic verification then scope/window checks | Changed bytes/scope stops |
| Partial I/O | Drip, overflow, stalled stdin, expiry or uncertain write | Enforce one deadline and release owned resources | No retry or compensation |
| Live request | Public activation/configuration selector | Refuse before configuration/credential access | Zero external requests |

</frozen-after-approval>

## Code Map

- `eng/recovery-preparation/recovery_adapters.py` -- unchanged types, runner, exact signature inputs and deadlines.
- `eng/recovery-preparation/native_https_transport.py`, `static_transport_preflight.py` -- reference stream/process/custody mechanics; preserve historical bindings.
- `eng/cluster-management/retire.py:SignedInputs` -- signature reference; never import its executor.
- [Revision-4 receipt](../../../../implementation-artifacts/evidence/epic-4/4-27/20261023t085529z-s427-recovery-command-preparation/verification.json) -- completed preparation, preserved sources and remaining integration.

## Tasks & Acceptance

**Execution:**

- [x] `eng/recovery-preparation/recovery_execution_boundary.py` -- implement `exchange(Request, absolute_deadline)`, native TLS and bounded process protocols. Validate the bound plan, endpoint/CA/identity and tool/dependency bytes. Deliver sealed credential descriptors with fixed environment; bound partial I/O/cancellation, preserve uncertain effects and disable public activation.
- [x] `eng/recovery-preparation/immutable_readback_driver.py` -- implement an explicit injected validator/provider interface. Check raw metadata/bytes against version, identity, length/hash, AES256, COMPLIANCE, retention and principal separation. Unavailable concrete transport remains unresolved; never substitute writer credentials.
- [x] `eng/recovery-preparation/policy_authentication_driver.py` -- cryptographically verify original buffers with pinned trust/signer/namespace and bounded verifier. Check exact policy scope/dates/retained decisions before returning the existing authentication response; never reserialize signed input.
- [x] `eng/recovery-preparation/test_recovery_execution_boundary.py`, `test_immutable_readback_driver.py`, `test_policy_authentication_driver.py` -- cover every matrix row, runner ordering, distinct clusters/principals, real fixture-process bounds and stalled/partial I/O. Use synthetic credentials/public signatures; prohibit external requests.
- [x] `eng/recovery-preparation/RECOVERY-EXECUTION-BOUNDARY.md` -- document interfaces, trust/custody, safe fixture commands, cancellation limits and remaining provider/system/target/proof-consumer integration and actual qualifications.
- [x] `eng/cluster-management/NEXT-OPERATOR-ACTION.md` and `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-retire-kubesphere-without-changing-workload-data-plan.md` -- append verified implementation/test outcomes with unchanged historical prefixes and gates. Bind new evidence separately from revision 4.

**Acceptance Criteria:**

- Given matching fixtures, when drivers serve the runner, then authentication precedes dependent requests and semantic guards remain effective.
- Given drift/timeout/unknown evidence, when its boundary is reached, then dispatch stops, receipts persist and acceptance remains unestablished.
- Given completed implementation, when reviewing its handoff, then implemented interfaces and remaining dependencies are explicit; no actual recovery is claimed.

## Implementation Notes

- The scoped continuation is done. The approved frozen constraint retains parent Story 4.27 and sprint in-progress, overriding the generic review-status sync for whole stories. All operational gates remain closed/pending as recorded.

- Final patched-source verification passes 233 cases (69 new + 164 unchanged), no skips. Exact emitted credentials and CA installation are additionally checked by killed in-memory mutants. The expired-policy negative case now refuses before verifier work; other original coverage remains. Both earlier candidate packets and the 157-file historical inventory remain unchanged. [Final verification](../../../../implementation-artifacts/evidence/epic-4/4-27/20261023-recovery-execution-boundary/review-1/final/verification.json) records scope and remaining integrations; no operational qualification or parent-story completion is inferred.

- Review-1 corrections retain all original 38 test methods and add current regressions. Parent verification passes 225 cases (61 new + 164 unchanged), verifies all six matrix rows, and preserves the first candidate packet separately. [Current corrected-source evidence](../../../../implementation-artifacts/evidence/epic-4/4-27/20261023-recovery-execution-boundary/review-1/verification.json) remains unsigned, offline and unqualified.

- Implemented the three dormant drivers, shared synthetic fixtures, adversarial suites and append-only handoff. Parent corrected free/occupied fd-3 handling and retained the initial evidence before refreshing final verification. Actual provider transport, runtime qualification and later recovery integration remain explicitly unresolved.

- Owner approved this continuation and implementation on 2026-10-23. Preserve the approved frozen block and baseline. Unrelated concurrent composition, submodule and tracking edits are outside this change.

## Spec Change Log

### Review 1 re-derivation — 2026-10-23

The reviewed new source is archived privately at `/tmp/s427-execution-boundary-gtrm5ukv/review-1-source/`; its manifest pins exact positive implementation bytes. Re-derive the three drivers, shared fixture, tests and documentation from that snapshot, retaining the complete correction set below. Earlier implementation receipts/logs remain historical, unqualified fixture results. Do not overwrite any baseline source or revision-4 packet.

KEEP: all 38 existing new tests and all 164 unchanged adapter cases; exact original signature buffers and the real positive/negative public OpenSSH vector; typed interfaces and policy materialization; native source/target and validator separation; sealed credentials, checked source loading/no pyc, fixed environment, no ambient discovery, no public activation, null operational acceptance, and every historical preservation bound. Keep the 157-file inventory and two original document prefixes. The approved frozen block and baseline are unchanged.

Re-derivation requirements:

- `recovery_execution_boundary.py` -- atomically claim each exchange. Concurrent and reentrant calls cannot dispatch the same request, advance the index twice or skip authentication. Require completed authentication before any dependent native/system dispatch, independently of the numeric index. Add deterministic barrier-based concurrency and reentrancy tests with inert drivers, including the demonstrated duplicate signature-readback/authentication bypass.
- Same file -- retain timestamps only from successfully checked clean-drain and creation-fence observations. Recheck the exact relevant prerequisite immediately before guarded inventory, replica PATCH and owned DELETE dispatch, after custody/credential work. Clamp the delegated deadline to remaining prerequisite validity as well as request/policy limits. Direct ordered calls and runner composition must both stop on stale/future observations; test the 31-second cases and aging during dependency scans.
- Same file -- every escaping cancellation/BaseException path poisons the boundary, including an interrupted uncertain write; preserve appropriate interrupt propagation and pending receipts. No retry/compensation/complete receipt follows. Add the demonstrated KeyboardInterrupt/retry regression.
- All drivers/process mechanics -- recheck absolute time and policy validity after final dependency scans and owned cleanup, before returning success or advancing state. Tests must expire the clock/window only during the final scan/close; retain honest limits for uninterruptible kernels and arbitrary injected functions.
- `BoundedProcess` -- allocate executable and input descriptors above stdio and credential destinations; preserve parent-owned descriptors and originally closed standard descriptors. Test each closed standard descriptor in an isolated child as well as the existing free/occupied fd-3 cases. Keep process-group ownership until signalling is complete; observe exit without reaping before signalling, then reap. Never signal a potentially recycled identifier. Test the ordering without killing unrelated processes.
- Same process mechanics -- attempt every owned stream/descriptor close and bounded reap even if signalling/wait/close fails. Sanitize reported cleanup errors, preserve cancellation semantics and prove absence of avoidable leaks with injected cleanup failures. No raw cleanup diagnostic may replace the fixed boundary error.
- `policy_authentication_driver.py` -- require `type(schemaVersion) is int` and version 1 on the original verified payload; add a coherently rebound boolean-version refusal.
- `NativeTLS` -- require bounded EOF after the declared body for this single-request connection-closing profile. Reject surplus bytes and expiry during EOF/close. Add exact emitted PATCH/DELETE body, content length/type, method/path/host and UID/resourceVersion precondition assertions; they must detect the empty-body mutation.
- `_execution_boundary_fixtures.py` and the new suites -- validate the complete stage envelope in both the real sealed-fd process and inert all-operation protocol: routing/request digest plus both distinct audiences, principals, identity/custody hashes and original synthetic secret bytes. The [] credential mutation and altered-record variants must fail.
- `RECOVERY-EXECUTION-BOUNDARY.md` and append-only handoffs -- document the corrected state/ownership/timing contract and actual new checks. Refresh separately bound evidence only after current-source tests pass. Do not promote earlier fixture success to operational qualification or claim missing provider/system/target/proof-consumer integration is complete.

## Review Triage Log

### Review 2 — corrected current source

All fifteen findings were classified independently before grouping. Parent inert probes are retained privately; verification gaps include executed mutation evidence.

| Finding | Verdict | Route | Evidence and disposition |
| --- | --- | --- | --- |
| Blind 2.1 | high | patch | Parent reproduced bytearray stdin matching the approved request, changing during credential selection, emitting replicas 9 instead of 2 and returning fixture success. Dispatch the boundary-owned immutable expected request after matching; add a mutable-input regression. |
| Blind 2.2 | low | reject | Parent reproduced late poison after the active call had completed its final validation: one valid result returned, index advanced once, stopped=True, and the next request refused. No duplicate dispatch or authentication bypass occurs. This overlap can linearize the completed call before the failed duplicate; additional commit/cancellation machinery is unnecessary for this late observation window. |
| Blind 2.3 | medium | patch | A parent-injected first final close failure in read_custody exposed raw OSError text and leaked file/directory descriptors. Independent cleanup and fixed-error handling must also cover the duplicated bootstrap readers. |
| Blind 2.4 | medium | patch | The parent observed an original KeyboardInterrupt replaced by a cleanup KeyboardInterrupt. Preserve the original escaping interrupt while attempting the owned provider close. |
| Blind 2.5 | medium | patch | A mock-only connect interruption left the owned socket open because _connect catches Exception only. Catch cancellation, close owned raw/TLS handles and preserve the original interrupt. |
| Blind 2.6 | low | patch; group with direct driver budgets | An already expired standalone policy correctly refused authentication but still invoked the verifier. Preflight the binding window as part of local resource-budget enforcement; strengthen the old negative case to zero verifier calls rather than dropping it. |
| Blind 2.7 | medium | patch | Parent spies observed standalone reader and verifier forwarding a 120-second caller deadline despite the 15-second request limit. Clamp each direct driver to caller/request/policy budgets; preserve final expiry checks. |
| Blind 2.8 | medium | defer | Confirmed in pre-existing concurrent C# changes: MarkFailed suppresses marker-write failure while Dispose uses marker existence alone, so an existing failed workspace may be deleted. This continuation did not change composition source; retain the user edits and defer the separate correction. |
| Blind 2.9 | medium | defer | Confirmed in pre-existing Works preview code: nearest nested AppHost markers can become the supposed Platform checkout root, leaving other paths inside the actual checkout unprotected. This is outside the driver change and predates it in the captured worktree. |
| Blind 2.10 | medium | patch documentation | A process group cannot contain a descendant after setsid. Current fixtures cover descendants retaining that group only. Document the cooperative non-daemonizing tool qualification requirement and the absence of whole-tree sandbox/cancellation enforcement; do not add infrastructure or claim detached descendants are controlled. |
| Edge 2.1 | low | reject | Same late poison observation as Blind 2.2. The active valid response had already passed final guards; only one call commits, and all later requests refuse. No second request or new mutation follows the poison, so a new commit-lock protocol would add complexity without fixing the demonstrated authentication/data invariants. |
| Edge 2.2 | medium | patch | Parent interrupted Popen._execute_child after launch and confirmed that constructor failure left a live owned child while BoundedProcess had child=None. Retain construction ownership before initialization so cancellation can kill/reap that exact child. |
| Edge 2.3 | medium | patch | Same dormant-connector cancellation cleanup failure as Blind 2.5. Native TLS mechanics are part of the approved implementation even though live activation remains disabled. |
| Verification 2.1 | medium | patch | Pre-verified forcing all native bearer values to synthetic passed all 61 suites. Add full source/target exchanges asserting the exact selected secrets in emitted Authorization headers. |
| Verification 2.2 | medium | patch | Pre-verified returning an empty CA store passed all 61 suites. Observe connector get_ca_certs(binary_form=True) against each cluster's pinned certificate, retaining the existing hostname/CERT_REQUIRED checks. |

Groups: native connector interruption (Blind 2.5 / Edge 2.3) and direct-driver resource budgets (Blind 2.6 / 2.7). The late-commit observations are individually rejected as low-impact overlapping completion, with no duplicate dispatch or skipped authentication. Other survivors remain distinct. Existing public signatures, frozen intent, original packets and tests remain preserved; the expired-policy negative case is strengthened to refuse before work under an expired binding. All current-driver corrections are localized private implementation/test changes with no new public surface. Two unrelated composition defects are deferred; no intent gap or new spec loopback is needed.

### Parent precheck after re-derivation

| Finding | Verdict | Route | Evidence and correction |
| --- | --- | --- | --- |
| Memfd construction cleanup | medium | patch | Parent injected the initial low-descriptor close failure and observed two leaked descriptors plus raw OSError text. Allocation/duplication/low-close now share protected cleanup; two regressions cover close/duplication failures and interrupts. |

### Review 1 — authenticated execution boundary

Each finding was classified before grouping. Parent inert probes confirm the implementation failures; verification-gap claims include executed mutation evidence. No production/provider request or actual credential was used.

| Finding | Verdict | Route | Evidence and disposition |
| --- | --- | --- | --- |
| Blind 1 | high | bad_spec | Parent inert probes accepted resume PATCH and cleanup DELETE after their validated drain/fence observations aged 31 seconds. The boundary must retain and recheck these prerequisites after its own custody work. |
| Blind 2 | medium | bad_spec | KeyboardInterrupt during an ordered PATCH left stopped=False and permitted the same PATCH to be retried. Poison escaping cancellation paths while preserving interrupt propagation. |
| Blind 3 | medium | bad_spec | No atomic request claim protects the index. The reported duplicate PATCH is consistent with the verified concurrent readback race; serialize or refuse concurrent/reentrant exchanges. |
| Blind 4 | medium | bad_spec | Parent delayed the final dependency scan past the absolute deadline and exchange still returned 200. Apply final time/window checks after custody and owned cleanup. |
| Blind 5 | medium | patch; retain through re-derivation | Parent authenticated fixture policy schemaVersion=true because Python dictionary equality treats True as 1. Require the exact integer schema type. |
| Blind 6 | low | reject | Parent confirmed fabricated sys.modules annotations can select a cached object. This requires deliberate in-process module fabrication under private names; the caller already controls executable Python. It is outside ordinary use, and a provenance registry adds complexity without an independent in-process trust root. |
| Blind 7 | medium | patch; retain through re-derivation | Parent accepted a Content-Length-framed body with unread surplus bytes. Require bounded EOF for the declared single-request connection-closing protocol. |
| Blind 8 | medium | bad_spec | An isolated child with stdin closed refused an otherwise valid composition: low descriptor allocation can place the executable at the credential destination. Allocate executable/input descriptors above all reserved destinations. |
| Blind 9 | medium | bad_spec | An injected killpg PermissionError escaped its raw diagnostic and left five owned descriptors open. Attempt every cleanup independently and sanitize cleanup failure. |
| Blind 10 | medium | bad_spec | Parent observed group signalling after the leader had already been reaped; no ownership protection remains against identifier reuse during the final scan. Retain ownership until signalling is complete, then reap. |
| Edge 1 | high | bad_spec | Two concurrent signature-readback calls both succeeded, advanced index 1 to 3 and permitted native dispatch with zero verifier calls. This independently demonstrates an authentication bypass from the same request-claim race as Blind 3. |
| Edge 2 | high | bad_spec | Independently reported stale-drain PATCH is confirmed by the parent 31-second probe. Same drain-freshness root cause as Blind 1. |
| Edge 3 | high | bad_spec | Independently reported stale-fence DELETE is confirmed by the parent cleanup probe. Same fence-freshness root cause as Blind 1. |
| Edge 4 | medium | patch; retain through re-derivation | Same surplus native-response acceptance as Blind 7; parent reproduced unread EXTRA_RESPONSE_BYTES. |
| Edge 5 | medium | patch; retain through re-derivation | Same schemaVersion=true acceptance as Blind 5; parent fixture verification reached a successful authentication response. |
| Edge 6 | medium | bad_spec | Same post-scan late success as Blind 4. The parent advanced the monotonic clock only at the final inventory check and observed successful return. |
| Edge 7 | medium | bad_spec | Same reaped-leader signal ordering as Blind 10. Code and the parent event probe show child.returncode already populated before killpg. |
| Verification 1 | medium | patch; retain through re-derivation | Pre-verified mutation replacing every native body with empty bytes passed all 20 boundary tests. Add exact PATCH/DELETE wire body, length, content-type and precondition assertions. |
| Verification 2 | medium | patch; retain through re-derivation | Pre-verified mutation replacing the stage credentials list with [] passed all 20 boundary tests. Validate the complete real fd-3 envelope and all-operation inert envelope against bound synthetic credentials. |

Groups are freshness (Blind 1, Edge 2/3), atomic request ownership (Blind 3, Edge 1), final timing (Blind 4, Edge 6), schema type (Blind 5, Edge 5), framing (Blind 7, Edge 4), and process ownership (Blind 10, Edge 7). Cancellation, descriptor allocation, cleanup and both verification gaps remain distinct. Blind 6 is rejected under the low-impact complexity rule. No finding is deferred. Required non-frozen contract corrections trigger re-derivation; smaller patch findings are retained in that correction set.

## Verification

- Run the three new suites with `/usr/bin/python3.14 -I -S -B`; no skips/external requests.
- Run common and telemetry suites once after integration; preserve all 164 cases and existing source bytes.
- Audit matrix coverage, run `git diff --check` and compare preserved sources/packets to a pre-implementation hash inventory.

### [spec-4-27-recovery-adapter-preparation.md](../../../archive-v6/spec-4-27-recovery-adapter-preparation.md)

- Original build status: in-progress.
- Recorded baseline: 7c37f3f2c5e7e55693db70baa8885bdb10bd9ff6.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The October 17 unsigned recovery candidate is expired. Current source, authority, custody, provider protection and recovery adapter facts must be resolved before the owner can review a concrete next attempt.

**Approach:** Perform bounded read-only investigation, implement reversible local adapters, verify them offline, and assemble one exact command bundle. The user's October 23 instruction authorizes this preparation without intermediate permission checkpoints; actual operation remains prohibited in this run.

## Boundaries & Constraints

**Always:** Preserve the original Story 4.27 frozen intent, expired attempts, signed originals, bound retirement/procedure/maintenance bytes and original production acceptance. Retain scoped owner decisions, including sole-owner documentary self-review, existing destination/principal/key, roles, incident channel and October 7–31 window. Treat current authentication, grant lineage, provider protections and runtime success as separate facts. Use distinct validator credentials for immutable exact-version byte/hash/retention readback. Authenticate and independently read back a new policy and signature before any future capture. Bind source/target identity, exact tool bytes, stop behavior and source-resume/target-cleanup procedures. Keep raw source/provider/custody details encrypted privately; public output is a neutral sanitized projection.

**Never:** Capture, quiesce, restore, sign, upload, change permissions, retire, upgrade or deploy in this preparation. Never select a historical executor through a new RID, allocate a fresh recovery RID merely to refresh dates, reopen an old attempt or accept self-reported booleans as operational qualification. Keep 4.27 in-progress, 4.1 closed and Timesheets 3.6 open/FAIL.

**Owner scope decision, 2026-10-23:** Include telemetry PostgreSQL recovery in the proposal. This is preparation only and authorizes no recovery execution. Preserve the original Story 4.27 frozen intent; this is a new explicit source-coverage decision.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
| --- | --- | --- | --- |
| Offline plan | Exact current bindings and typed source/target objects | Deterministic capture/restore/resume/cleanup requests and required evidence | No credentials, sockets or live dispatcher invoked |
| Unsafe input | Expiry, hash/UID drift, alias, source-target collision, malformed data, ambiguous identity | Refuse before injected operation | Fixed sanitized failure; preserve earlier records |
| Capture/restore boundary | Approved fresh policy and independently checked immutable input | Explicit request bounds, source protection and verified isolated target | Unknown/failed semantic outcome stops; no automatic retry |
| Source resume | Recorded prior replicas, valid restore/isolation, healthy restarted stores and fresh clean drain | Guarded exact-identity replica patch and actual reconciliation requirement | Failed/uncertain path retains pause for incident owner |
| Target cleanup | Recorded owned namespace/PVC/PV UIDs and protected source set | UID/resourceVersion-preconditioned deletions, exact watcher restoration and independent absence checks | 403/timeouts/remaining storage/path cannot mean absence |

</frozen-after-approval>

## Code Map

- `eng/recovery-preparation/recovery_adapters.py` (new): typed guarded adapter request builders and injected-I/O state machine; CLI only local validation/rendering, no live activation. Current runtime qualification belongs to a separately approved driver, never these offline results.
- `eng/recovery-preparation/test_recovery_adapters.py` (new): adversarial synthetic request/state tests including every matrix row.
- `eng/recovery-preparation/RECOVERY-ADAPTERS.md` (new): interface, bounds, evidence requirements and qualification limits.
- `/home/administrator/hexalith-retirement-investigation-evidence/20261023t085529z-s427-recovery-command-preparation/review-1-source/` -- exact archived implementation/test/docs and manifest before review-loop reversion; restore as the reference implementation and re-derive with the non-frozen change-log requirements below. No operational artifacts or credentials are in this source snapshot.
- `eng/recovery-preparation/static_transport_preflight.py`, `native_https_transport.py`: reuse safe custody/schema patterns as reference; preserve their historical bindings and bytes.
- Historical private October 14 tools: reference algorithms for CNPG/WAL, OpenBao raft, paired Memories copy/drain, private OIDC, isolation and cleanup; never import/run/modify originals.
- `eng/cluster-management/NEXT-OPERATOR-ACTION.md:875`: append a new truthful handoff, preserve old bytes as prefix.

## Tasks & Acceptance

**Execution:**
- [x] `eng/recovery-preparation/recovery_adapters.py` -- implement typed capture/restore/resume/cleanup request builders and guarded transitions with injected backend; exact immutable reads, explicit resource identities, bounded argv/stdin, no ambient credentials, no retries, create-only receipts and safe failure states. Real-system acceptance fields remain unestablished without actual execution. Public CLI must refuse live activation before touching credentials. Do not claim these primitives implement complete CNPG/OpenBao/Memories orchestration.
- [x] `eng/recovery-preparation/test_recovery_adapters.py` -- test meaningful adversarial inputs, semantic failures, source protection, resume/cleanup handling, partial failure and offline/live separation.
- [x] `eng/recovery-preparation/RECOVERY-ADAPTERS.md` -- document how the adapters compose with exact future staged operations, explicit missing orchestration/qualification and failure recovery.
- [x] Private new preparation custody -- collect current bounded read-only native/provider/custody facts; retain exact request/tool/input identities and encrypted raw data; prepare one concrete reviewable bundle with commands, proposed targets, expected effects, dependencies, stops, resume and cleanup. Missing current authority/runtime facts stay explicit gates.
- [x] New sanitized evidence receipt and append-only handoff/story/spec checkpoint -- bind tools/tests/private packet, preserve historical bytes and gates; do not stage, commit or push.

**Acceptance Criteria:**
- Given the current read-only authorization, when observations complete, then measured facts and unknown PKI/recovery-access/provider/runtime qualifications are explicit and no prohibited operation occurred.
- Given synthetic adapter inputs, when tests run, then unsafe transitions issue no further requests and process success cannot override semantic failure.
- Given the completed preparation, when the owner reviews the bundle, then exact hashes, inputs, proposed targets, effects, stops and recovery procedures are available without a fresh RID or operational approval being inferred.

## Implementation Notes

Investigation and offline implementation are explicitly authorized by the current user. No intermediate skill approval is required. Existing unrelated dirty submodules are preserved. This spec covers preparation only; the original Story 4.27 production tasks remain pending.

Implementation dispatch owns the three new adapter/code-test/documentation files. The parent session owns current observations, private bundle assembly, preservation audit and append-only tracking; two investigation agents are collecting native/provider facts. Do not duplicate their remote reads or edit their private directories. Report parent-owned tasks as pending integration, not a reason to run operational work.

## Spec Change Log

2026-10-23 integrated review 2 — re-derive common files from the newest exact source snapshot at `/home/administrator/hexalith-retirement-investigation-evidence/20261023t085529z-s427-recovery-command-preparation/revision-2/source-recovery_adapters.py`, `source-test_recovery_adapters.py` and `source-RECOVERY-ADAPTERS.md` (not the older review-1 source). Parent owns telemetry correction/integration sequentially after this dispatch. KEEP every existing 76-test behavior, typed source volumes, external fence guards, exact signature bytes, no-change watcher path, source protection, no live dispatcher, null qualifications and all archived packets.

Common re-derivation requirements for this review:
- Separate complete read-only cleanup census from destructive authority. Add a required fully bound `cleanupCensus` Resource list for cleanup (null for other operations), including every owned deletion root plus normal generated children. Add bounded read-only kinds for Pod, ConfigMap, ServiceAccount, ReplicaSet, ControllerRevision, Job/CronJob, Role/RoleBinding, Endpoints/EndpointSlice, coordination Lease, PodDisruptionBudget and VolumeSnapshot/VolumeSnapshotContent. These extra kinds are GET-only census identities: their recognition cannot expand the existing deletion-root kind allowlist. Unsupported kinds must stop completeness before deletion, not be silently omitted. Qualified fence observation precedes complete census/identity readbacks. Compare actual inventory with the whole census and require independent exact absence of every census object before completion. Keep explicit source exclusions and cluster control/fence objects outside delete scope. Tests must include representative generated objects and distinguish full census from authorized roots, including unknown/extra-object failures and deletion-scope refusal.
- Reject non-null metadata.deletionTimestamp for protected source, target binding, paused and resume/watcher identity checks. Allow valid terminating resource bodies only as DELETE acceptance responses; actual absence is still separate.
- Capture must re-read protected source identities after its stage before primitive completion, with drift/no-completion regression. Capture's own already-approved controlled changes are outside this primitive, so no changed-source skip or weak success shortcut.
- Proposal must reject duplicate API paths with different UIDs, matching fully bound identity consistency.
- Namespace names specifically must obey Kubernetes DNS-label max63/no dots (both proposed and bound); other resource names retain their correct type profile.
- Clamp each backend deadline to remaining policy validity at dispatch, in addition to the request timeout, so a request is never given permission to run beyond expiry. Retain uncertain-effect failure semantics and the qualified driver's cancellation requirement; do not promise that local cancellation rolls back a server-side write. Add near-expiry deadline assertions.
- Add distinct source/target cluster fixtures covering capture, restore, resume and cleanup target GET/deletion routes, plus source preservation/watcher routes. They must fail under the review mutation forcing every _get target=False. This is a tests-only verification gap in the current correctly routed implementation.


2026-10-23 review 1 — non-frozen implementation contract needs explicit source-volume ownership and namespace-creation fencing. All seventeen findings below are verified against the retained diff. Re-derive the three implementation files from the exact private `review-1-source` snapshot, preserving its positive behavior and fixing the complete set below. Parent owns final packet rebinding/index and public tracking. No frozen text changes.

KEEP: offline-only CLI, unqualified/null acceptance, all 53 existing passing adversarial tests, exact readback bytes passed to signature verification, no historical executor or ambient credential loader, create-only records, semantic stops and source/target proposal separation. Existing snapshots and initial tool/input measurements remain unchanged; final revised hashes require a distinct explicit relation.

Re-derivation requirements:
- Replace fully bound `protectedPaths` string entries with typed source volume records `{pvUid,nodeUid,path}` (reuse VolumePath). Require exact one-to-one coverage of protected source PV UIDs. Reject missing/duplicate mappings and equal/ancestor/descendant overlap between any target path and any source path. Pass these bound source-volume records to dependent stage protocol requests. Proposal schema has no source paths and must remain compatible with actual current proposal inputs.
- Require sourceStores to be distinct UID/path objects of supported store kinds (StatefulSet, Deployment or CNPG Cluster) belonging to sourceNamespace; reject Namespace or unrelated resource entries. Protect watcher UID and path regardless of resourceVersion differences in ownedTargets.
- Reject noncanonical numeric port spellings before endpoint comparison, including leading zeros.
- Cleanup must verify a separately qualified creation fence immediately before complete owned inventory and again immediately before namespace deletion. Bind the actual fence Resource identity through a new required `creationFence` field for fully bound cleanup (null for other operations). Reuse supported Resource type NetworkPolicy as a separately qualified external fence reference only if appropriate; a NetworkPolicy is not itself a creation fence. Prefer an explicit typed fence identifier/reference (uid/version/namespaceUid) with protocol observation; never claim that this module creates/enforces the fence. Failed/unknown/changed fence prevents destructive requests. Proposal keeps the fence unestablished/null. No new live fence or permission mutation may execute.
- Validate native Kubernetes DELETE accepted status codes 200/202 and standard Status/resource response shapes, matching supplied UID/name/group where present; keep identity preconditions and require independent absence before completion. NotFound must validate exact requested name/plural/API group and allow standard optional Status fields. Wrong group, malformed response, forbidden and timeout still refuse. Use primary Kubernetes v0.34 API response fixtures, not a synthetic exact-dict-only schema.
- Recheck policy window and fresh drain after create-only intent persistence, immediately before backend dispatch, so slow persistence cannot permit expired/stale mutations. Add slow-receipt tests.
- The explicit external creation-fence reference may bind a ValidatingAdmissionPolicyBinding identity, namespace UID and qualification digest. It is never an owned cleanup target. Restrict cluster-scoped owned cleanup kinds to Namespace and PersistentVolume, so adding a fence reference type cannot broaden deletion authority to admission/cluster-control objects. This module neither creates nor qualifies the actual fence.
- Final cleanup source preservation must treat the intentionally restored watcher with matching UID and restored exact watch scope, allowing its legitimate resourceVersion change; all other protected resources retain strict identity checks. Include watcher in protectedSources in a synthetic fixture and verify successful cleanup plus wrong restored scope refusal.
- Add post-restore and post-cleanup source UID/resourceVersion drift tests that require failure/no completion. They must fail if all preserve-source requests are removed. Preserve every existing test, updating only changed source-volume/fence schema fixtures and real API-shape expectations.


## Review Triage Log

| Integrated finding | Verdict | Verified evidence / route |
| --- | --- | --- |
| Blind 1 | high | Complete census schema cannot represent ordinary generated children; bad_spec requires separate read-only census and deletion authority. |
| Blind 2 | high | Identity response with deletionTimestamp reaches primitive completion; reject terminating source/target inputs. |
| Blind 3 | medium | Capture lacks final source preservation checks; add checks and actual drift regression. |
| Blind 4 | medium | Proposal permits same API path with two different UIDs; require unique paths. |
| Blind 5 | medium | Telemetry restore artifact aliases caller binding; separate telemetry patch/re-derivation. |
| Blind 6 | high | Telemetry restore accepts retention year2000 without independent retention; bind retained policy and real readback fields. |
| Blind 7 | high | Equal row counts with different data pass proposed canaries; add deterministic full-table content checks. |
| Blind 8 | medium | Sequence view omits direct is_called/last_value; propose direct stable sequence-state observations. |
| Blind 9 | medium | Unescaped tuples-only output permits ambiguous result framing; emit typed tagged JSON. |
| Blind 10 | medium | CPU/memory requests exceeding limits render; normalize supported units and enforce limits. |
| Edge 1 | high | Per-request deadline exceeds remaining policy validity; clamp dispatch deadline and preserve unknown side-effect handling. |
| Edge 2 | medium | Dotted/overlength Namespace names accepted; type-specific DNS-label guard. |
| Edge 3 | medium | Same telemetry aliasing root cause as Blind5. |
| Verification 1 | medium | Forcing every target GET to source endpoint leaves all76 tests passing; add distinct-cluster route regressions. |

No findings are deferred. The full-census contract gap routes to bad_spec; remaining verified common corrections are retained re-derivation requirements and telemetry findings are handled sequentially in its separate spec. Parent must preserve revision-2 unchanged and explicitly rebind a new final packet after all code changes.

| Finding | Verdict | Verified evidence / route |
| --- | --- | --- |
| Blind 1 | high | Target/source ancestor paths pass equality-only check; source-volume contract loopback fixes containment. |
| Blind 2 | high | Empty source path list accepted despite source PV; bad_spec requires typed complete source volume mapping. |
| Blind 3 | medium | Namespace/duplicate sourceStores accepted; re-derivation restricts store kind and unique identities. |
| Blind 4 | high | Watcher owned-target comparison used dataclass RV equality; same UID/path with altered RV accepted. |
| Blind 5 | medium | Leading-zero port strings alias the same endpoint under different cluster UIDs. |
| Blind 6 | medium | Valid native DELETE Status fields/202 rejected after deletion; validate native shapes with mandatory later absence. |
| Blind 7 | medium | Real grouped-resource NotFound has details.group; exact synthetic dict rejects it. |
| Blind 8 | high | Namespace RV does not fence descendant creation; bad_spec requires bound creation-fence observation around inventory/deletion. |
| Blind 9 | medium | Initial private tool/proposal measurements predate auth-byte correction; parent will preserve v1 and explicitly rebind final revision. |
| Blind 10 | medium | Draft references not-yet-assembled bundle.json and local argv absent; parent will add final index and exact offline commands. |
| Edge 1 | high | Persistence can consume policy/drain freshness after the pre-write check; dispatch must recheck. |
| Edge 2 | high | Same containment root cause as Blind 1, independently verified. |
| Edge 3 | medium | Current proposal protects watcher; its authorized patch changes RV and strict final preservation wrongly refuses. |
| Edge 4 | medium | Same native DELETE schema root cause as Blind 6. |
| Edge 5 | medium | Same grouped NotFound schema root cause as Blind 7. |
| Edge 6 | medium | Same stale tool/proposal measurement root cause as Blind 9. |
| Verification 1 | medium | Removing every final preserve-source request still passes all 53 tests; add actual post-operation drift regressions. |

All findings are this preparation's issue; none are deferred. Source-volume/fence contract gaps route to bad_spec. Other code/test corrections are retained re-derivation requirements; parent packet index/hash corrections remain pending integration. Original Story 4.27 intent and production acceptance remain unchanged.

## Verification

- `/usr/bin/python3.14 -I -S -B eng/recovery-preparation/test_recovery_adapters.py` -- all meaningful offline cases pass, no live I/O.
- Compare preservation inventory and frozen block before/after; verify private checksums and exact public projections; `git diff --check`.

### Integrated review 3

| Finding | Verdict | Verified evidence / route |
| --- | --- | --- |
| Blind 1 | high | Content SQL uses to_jsonb(record), which normalizes native json duplicate keys/lexical representation; replace with native-preserving row JSON in existing content query. PostgreSQL runtime qualification remains separate. |
| Blind 2 | high | Parent pure reproduction accepts empty relations/columns with nonempty table census; require catalog references and table coverage. |
| Blind 3 | medium | Sequence definitions pass only string checks, so nonsensical numeric/range/cache values pass; validate supported native numeric profile and sampled range. |
| Blind 4 | medium | Parent pure reproduction accepts contentBytes16000000 for two one-byte rows; enforce count/maximum/total feasibility. |
| Blind 5 | high | Cleanup target_paths maps ownedTargets PVs, while cleanupCensus allows extra PV; reject census PV outside deletion-root inventory before request construction. |
| Blind 6 | medium | First fence observation can age across up to64 census GETs; refresh after identity binding before any deletion, while retaining per-dispatch freshness. |
| Blind 7 | high | Target role query checks only login/superuser although role SQL strips more authority; require full relevant authority flags/membership observations and explicit source/target profile. |
| Blind 8 | medium | View definitions are not observed; fail closed on unsupported views/materialized/foreign/partitioned relation profiles rather than imply their recovery verification. |
| Blind 9 | medium | User functions/triggers are not observed; explicitly census unsupported non-extension function/trigger objects and refuse them, retaining only pinned extension-owned objects as the limited profile. |
| Blind 10 | medium | Telemetry cleanup includes Pod as owned deletion root and has no separate census; align with common root/census contract and keep all future identities null. |
| Edge 1 | high | Same extra-PV path gap as Blind5, independently reproduced; small reject guard and regression. |
| Edge 2 | high | Same missing-catalog gap as Blind2, independently reproduced; schema completeness contract correction. |
| Verification 1 | medium | Pre-verified mutant removing source/target sequence equality passes34 tests; add stable target lastValue/isCalled disagreement regression. |
| Verification 2 | medium | Pre-verified mutant replacing set inventory comparison with ordered tuple passes90 tests; add reordered complete-census success regression. |

All fourteen findings are retained. Common PV/fence/order findings are patch corrections to existing demonstrated state and interfaces. Telemetry coverage/profile/authority contract corrections require re-derivation from the exact review-3-source snapshot, outside unchanged frozen intent; no finding is deferred. No real qualification or operational approval follows from this review.

### Integrated review 4

| Finding | Verdict | Verified evidence / route |
| --- | --- | --- |
| Blind 1 | medium | PG18 accepts smallint sequence increment100000; current range check falsely rejects valid native metadata. Use int64 nonzero increment independently of sequence value type. |
| Blind 2 | high | Generated column query omits attacl; column-level grants can change with identical canaries. Observe/compare column ACL. |
| Blind 3 | high | Column query omits resolved collation/database defaults; changed text comparison semantics can pass identical canaries. Observe portable column collation and database collation semantics. |
| Blind 4 | medium | relkind r admits UNLOGGED changes with identical canaries; observe relation persistence (and bounded native storage profile). |
| Blind 5 | medium | Unsupported-object query omits pg_statistic_ext; add explicit refusal census for extended statistics. |
| Blind 6 | medium | Identity flag can lack NOT NULL/internal sequence in matching malformed transcripts; cross-check native identity ownership and required properties. |
| Blind 7 | medium | Generated flag with missing expression passes; require a nonempty expression. |
| Blind 8 | medium | Structured index/constraint column references are absent, so malformed missing-column catalogs can pass the documented cross-check; bind structured references. |
| Blind 9 | medium | Sequence relation schema can omit log_cnt/is_called despite completeness claim; validate the native PG18 fixed column shape. |
| Verification 1 | medium | Pre-verified removing source builtin-profile guard passes47 tests; mutate all source builtin authority flags. |
| Verification 2 | medium | Pre-verified removing pinned source role projection check passes47 tests; mutate source custom canLogin/superuser independently. |

Edge-case layer returned no findings. All eleven findings are retained, none deferred. Telemetry catalog contract additions route to bad_spec outside frozen intent; preserve all47 positive cases and exact earlier packets. The two tests-only gaps and numeric/identity/generated/fixed-shape corrections are retained re-derivation requirements. Root's local cached-image SQL fixture v2 passed17 tagged outputs and the16-category parser replay, including changed-digest refusal; it qualifies only those exact earlier synthetic SQL bytes, not the next revision or any actual recovery.

### Integrated review 5

| Finding | Verdict | Verified evidence / route |
| --- | --- | --- |
| Blind 1 | high | Index validity/readiness/liveness omitted; add existing unsupported-census refusal for unusable indexes rather than a new payload interface. |
| Blind 2 | medium | Nondefault table/index replica identity omitted; explicitly exclude it through existing unsupported census. |
| Blind 3 | high | Internal FK triggers can be disabled while constraint flags remain true; refuse nonstandard internal constraint trigger enable state in existing census. |
| Blind 4 | low | Persistent CLUSTER selection omitted; direct unsupported-census correction rejects this nondefault profile with no new public surface. |
| Blind 5 | medium | Matching CHECK slot/dependency arrays can be cleared independently with counts; require set agreement, retaining legitimate zero-column checks. |
| Blind 6 | medium | Direct bigint index column accepts boolean native type; require supported direct-key base-type coherence and refuse unsupported operator-class physical key storage in existing census. |
| Blind 7 | medium | Index relation identity flag bypasses table-only owned-sequence guard; restrict identity/generated properties to ordinary table columns. |
| Blind 8 | medium | Bigint can carry collation; text[]/name[] can omit it. Tighten exact collation presence for the existing supported builtin scalar/array profile. |
| Blind 9 | medium | User-schema collation contradicts empty unsupported census; restrict referenced collations to supported pg_catalog identities. |
| Edge 1 | medium | Same collatable-array omission as Blind8; patch existing builtin-family guard. |
| Edge 2 | medium | Same non-table identity gap as Blind7; patch existing relation-kind guard. |
| Verification 1 | medium | Pre-verified removing supporting-index owner-table guard passes62 tests; add wrong-table existing-index rejection test. |
| Verification 2 | medium | Pre-verified removing deferred/deferrable guard passes62 tests; add positive and contradictory native constraint flag cases. |
| Verification 3 | medium | Pre-verified removing NOT NULL constraint guard passes62 tests; add native n constraint positive/nullable/wrong-column-count cases. |

All fourteen findings are retained. These route to patch: each corrects demonstrated state using existing payload fields or existing unsupportedObjects.otherObjects, with no new public interface. The limited heap/btree/system-collation profile is explicit; no universal PostgreSQL support is inferred. All62 previous tests and exact snapshots/engine evidence remain. No finding is deferred. New SQL bytes require a new local fixture receipt; earlier passes are not reused as qualifications.

## Verified offline checkpoint — 2026-10-23

The five review rounds are triaged above; all verified corrections are implemented and no finding is deferred. Common adapters pass 94 tests and telemetry adapters pass 70, with no skips. The final cached-image, network-disabled synthetic SQL fixture and 16-category parser replay pass, including identity/generated/FK/CHECK/sequence metadata and changed-digest refusal. Earlier SQL passes remain bound to their own bytes; the initial stdin harness failure is retained. These are offline checks, not actual recovery qualifications.

The owner explicitly included telemetry PostgreSQL. Two final bounded GETs resolve all 14 protected source PV local-path/node-UID bindings and all 30 current PV exclusions, matching earlier source identities/claimRefs/resourceVersions and Node incarnations. Total native observation scope is 90 read commands (82 GETs, 8 read-only execs), 3,404,041 response bytes under 4 MiB; provider scope remains 31 GET/HEAD calls. Security/host/custody detail stays private.

The single private revision-4 technical bundle binds exact current code/tool/input bytes, command proposals, expected effects, stop conditions and source-resume/target-cleanup procedures. Its final checksum/verifier results are linked from [the sanitized verification receipt](../../../../implementation-artifacts/evidence/epic-4/4-27/20261023t085529z-s427-recovery-command-preparation/verification.json). It remains non-runnable: credential/exact-version readback/signature-scope/native execution drivers, full system/target orchestration and proof-consumer integration are explicitly unimplemented. Actual authority/custody and execution qualifications remain separate closed gates. No operational approval is requested.

Original Story 4.27 remains in-progress, 4.1 closed and Timesheets 3.6 open/FAIL. No fresh recovery RID/policy, source/provider mutation, capture/quiescence/restore, signing/upload, permission change, retirement, upgrade or deployment occurred. Original frozen intent, checked historical/retirement/procedure bytes, expired attempts and signed originals retain their exact bytes and meaning.


Final selected bundle: revision 4, as bound by the sanitized verification receipt.
The revision 3 checksum packet remains unchanged. Its first verifier refused the
host's root-owned multicall env hardlink; revision 4 corrects only that runtime
inventory check, with private/tool single-link checks retained. Actual positive,
wrong-anchor and fabricated-qualification checks pass. Adapter/input bytes and
all 164 offline unit results are unchanged. No source/provider action followed.

### [spec-4-27-telemetry-postgresql-recovery-proposal.md](../../../archive-v6/spec-4-27-telemetry-postgresql-recovery-proposal.md)

- Original build status: in-progress.
- Recorded baseline: 1516a6be0e3b9500cbcaeb14da1c0101f88caafa.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Current Memories includes persisted access-telemetry PostgreSQL beyond the historical Redis/FalkorDB pair. The owner explicitly chose “Include telemetry PostgreSQL recovery in the proposal (Recommended)” in this session. Old paired-store completeness cannot cover this dataset.

**Approach:** Prepare a deterministic offline adapter that renders exact PostgreSQL 18 capture, isolated restore, source-resume and target-cleanup command proposals. Integrate its current inputs and hashes into the parent's single private review bundle. No recovery execution is authorized.

## Boundaries & Constraints

**Always:** Preserve historical/signed/frozen/bound bytes. Keep existing destination/principal/key/roles and maintenance decisions within scope. Bind source UID/image/container/PVC/PV, database/user, measured absolute tool hashes and proposed isolated targets. Keep raw metadata and all source/custody details private. Treat generated commands as unexecuted proposals. All missing actual policy/readback/snapshot/target/capacity/fence and runtime outcomes remain null and blocked. 4.27 remains in-progress, 4.1 closed and Timesheets 3.6 open/FAIL.

**Never:** Run a database dump, exported snapshot, capture, pause, restore, signing, upload, permission change, retirement, upgrade or deployment. Do not copy source passwords, use ambient auth, restore into the source, invent a runtime snapshot/target UID, infer coverage from old proofs or build a live dispatcher.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
| --- | --- | --- | --- |
| Current proposal | Exact source metadata, tools and owner scope | Concrete argv/templates/manifests and null run-dependent bindings | No I/O except bounded exact local input/output |
| Unsafe binding | Endpoint/tool/image/name/UID drift, source-target overlap, injection, missing table/tool | Refuse before render | Sanitized fixed failure, no secret/raw input echo |
| Capture plan | Proposed exported snapshot transaction and pg_dump | Peer-only explicit socket/user/DB/env, custom archive, exact snapshot placeholder null until separately bound | No capture command execution; snapshot holder lifetime/canary agreement remain qualification gates |
| Restore/resume/cleanup plan | New isolated PG18 target, source worker prior replicas | Exact pg_restore argv, guarded replica patch and owned-UID cleanup shape | Unknown target/fence/readback/drain keeps blocked; no source storage writes |

</frozen-after-approval>

## Code Map

- `eng/recovery-preparation/telemetry_postgres_adapter.py` and `test_telemetry_postgres_adapter.py` (new) -- offline source-bound planner and adversarial tests. Reuse sibling adapter's custody/JSON/hash primitives by compiling exact sibling source bytes; never import historical helpers.
- `eng/recovery-preparation/TELEMETRY-POSTGRES.md` (new) -- schema, proposed algorithm and actual qualification limits; no source credential locations or concrete sensitive source values in public docs.
- `/home/administrator/hexalith-retirement-investigation-evidence/20261023t085529z-s427-recovery-command-preparation/telemetry-postgresql-observation-v2/observation.json` -- actual StatefulSet/pod/configuration projection. Its preceding local observer failure is retained and made zero remote requests.
- `/home/administrator/hexalith-retirement-investigation-evidence/20261023t085529z-s427-telemetry-metadata/metadata.private.json` -- actual peer role/database, two source tables, roles/extensions and config hashes; no row content/passwords.
- `/home/administrator/hexalith-retirement-investigation-evidence/20261023t085529z-s427-native-observation/resolved-minimal.private.json` and `tool-hashes/tools.private.json` -- exact protected storage, source worker replicas and measured pg_dump/pg_restore/psql/image identities.
- PostgreSQL 18 primary references: `https://www.postgresql.org/docs/18/app-pgdump.html`, `https://www.postgresql.org/docs/18/app-pgrestore.html`, `https://www.postgresql.org/docs/18/functions-admin.html#FUNCTIONS-SNAPSHOT-SYNCHRONIZATION`.

## Tasks & Acceptance

**Execution:**
- [x] New planner -- closed JSON schema with source cluster/ns/StatefulSet/pod/container/image/PVC/PV/tools/database/user/tables/extensions/roles, paused telemetry worker with recorded replicas, proposed target namespace and exact limits. Use actual private metadata to design it; synthetic values only in tests. Parent constructs the private actual input. CLI accepts absolute 0600 exact-hash JSON, emits neutral summary and optional create-only private plan, no backend/subprocess/socket/credential loader. Validate PostgreSQL identifier and snapshot-ID values safely; no shell interpolation or connection-string override.
- [x] New planner -- generate explicit peer-only `env -i` psql/pg_dump/pg_restore argv using exact absolute binaries, Unix socket, user/database, PGPASSFILE/PGSERVICEFILE=/dev/null and no prompt. Future capture holds one REPEATABLE READ READ ONLY exported-snapshot transaction while same-snapshot source canaries and pg_dump custom archive complete. Dump snapshot ID is null in the proposal; provide a separate pure constructor validating an actual runtime snapshot binding before returning executable argv. No --clean/--create/source overwrite. Restore stdin must be a verified/decrypted exact immutable artifact, with separate checks for new target UID/image/PVC and empty schema. Two known source tables need schema/data-count/sequence/constraint/extension/ACL canaries; a whole-DB dump includes both schemas. Source roles/ACLs must be recorded without passwords; the target runtime role is proposed NOLOGIN to preserve isolation rather than inherit source activation authority, with that deliberate difference disclosed.
- [x] New planner -- propose isolated PG18 resources (new namespace, default-deny NetworkPolicy, new Delete-class PVC, nonroot StatefulSet, no Service/Ingress, no host/source mounts, no service-account token). Target bootstrap credentials are fresh run-owned material, null until supplied; no source password copy. Exact image is the source digest; UID/fsGroup/storage/startup assumptions are proposed inputs, not qualified facts. Plan guarded pause/resume of only the source telemetry consumer (observed prior replicas 1), preserve the already-zero clock, and integrate with parent MCP/paired-store resume prerequisites. Clean drain, paired restore and PG restore must all pass before source resume. Cleanup binds future owned UIDs/RVs/paths and creation fence; unknowns remain null. Transfer uses approved memories/ prefix and independent validator exact versions; no writer upload/abort implementation is claimed.
- [x] Tests -- cover all matrix rows plus command injection/connection string/ref alias, wrong image/tool hash, source-target storage overlap, missing required tables, snapshot binding/no snapshot execution, target missing UID/empty-schema gate, safe restore flags, no password env/file reads, patch preconditions/prior counts, null fence/artifact/run outcomes and CLI refusal before live access. No actual PG process/cluster/provider call.
- [x] Docs -- distinguish offline construction/tests, current read-only peer metadata success and all actual snapshot/dump/stdin/restore/capacity/fence/signature/acceptance qualifications. Full orchestration and proof-consumer updates remain explicitly required before an operational bundle; never imply this planner implements those drivers.

**Acceptance Criteria:**
- Given the explicit owner scope choice, when the final private bundle is assembled, then telemetry PostgreSQL is included with exact actual inputs/tool hashes and proposed recovery procedures, without broadening current execution authorization.
- Given synthetic or actual local proposal input, when the planner renders, then it makes zero backend calls, preserves missing runtime values as null, and cannot produce a source-overwriting restore command.

## Implementation Notes

This is the sequential second implementation dispatch, after the common adapter review revision finishes. Parent owns private current input construction, packet integration and tracking; implementation dispatch edits only the three new telemetry files. Original Story 4.27 intent/status and all other work remain untouched.

## Spec Change Log

2026-10-23 integrated review — after the common loop2 dispatch finishes, re-derive telemetry files from `/home/administrator/hexalith-retirement-investigation-evidence/20261023t085529z-s427-recovery-command-preparation/revision-2/source-telemetry_postgres_adapter.py`, `source-test_telemetry_postgres_adapter.py`, and `source-TELEMETRY-POSTGRES.md`. Update the exact sibling common-source hash to its new reviewed bytes. KEEP all existing 21-test behaviors, no live/backend calls, exact source pins, native identity, peer-only argv, exported-snapshot consistency, source census binding, plaintext/ciphertext distinction, isolated target resource guards, deliberate role/DB activation differences and null actual qualifications. Parent owns actual-input rebinding and the new final packet.

Re-derivation requirements:
- Return fully independent command/contract data: no returned artifact or nested object may alias caller input. Test mutation in both directions.
- Add explicit retained transfer policy fields `retentionDays=30` and `maximumProofAgeSeconds=86400` to the closed proposal input. Extend the runtime authenticated capture record with `capturedAt` and `expiresAt`, requiring capture no earlier than the bound source observation and expiry exactly capturedAt+86400 seconds. Independently read-back retention must include actual COMPLIANCE mode, retainUntil and AES256 encryption, equal to the exact immutable artifact and at least capturedAt+30days. A year2000/short/mismatched retention must refuse; never fabricate actual metadata into the proposal, whose runtime fields remain null. This constructor only checks consistency of supplied already-authenticated records; actual cryptography/provider readback stay separate null gates.
- Add deterministic full-table content SHA256 for BOTH bound tables under the same exported snapshot, not only row counts. Use canonical row JSON, stable representation settings (UTC/DateStyle/bytea/float as needed) and deterministic ordering preserving duplicates. Use PostgreSQL18 built-in hashing, no new extension/install. Bound query duration/row profile; no actual SQL/data hash runs in this implementation. New pure canary comparison logic must reject same counts with different content digests, missing/duplicate table data checks or changed metadata, and remain explicitly unqualified.
- Include direct per-sequence last_value AND is_called observations, beyond pg_sequences, matched to an explicit sequence census. Generated dynamic read-only sequence SQL must quote catalog-derived identifiers safely; the caller must retain quiescence and stable before/after sequence samples since sequence state is not MVCC-isolated. Zero-sequence census must be explicit and must not mask a missing observation. No source CHECKPOINT/nextval/setval/mutation is allowed.
- Replace ambiguous raw tuples with tagged JSON records: every result has a category and safely escaped structured payload, with explicit null/empty representation. Source/target portable schema/data/count/sequence/constraint/extension/ACL categories are compared independently from deliberate fresh bootstrap/current-user/role activation differences. Add meaningful synthetic comparison tests for separators/newlines/NULL and category spoofing/missing/duplicate records, not only SQL substring tests. The parser/consumer must remain bounded, data-only, and have no DB/client/provider access.
- Normalize the supported integer/millicore CPU and Mi/Gi memory quantities. Reject CPU memory-unit misuse, requests exceeding respective limits, malformed or unsupported quantities. Add actual impossible-request fixtures.

No new source/protected credential reads or runtime execution is needed for these fixes. Parent can add the two static transfer policy fields to a NEW actual input, preserving all revision-2 bytes.


## Review Triage Log

| Finding | Verdict | Route / evidence |
| --- | --- | --- |
| Integrated Blind5 / Edge3 | medium | Returned artifact aliases caller; copy complete returned contract and prove independence. |
| Integrated Blind6 | high | Year2000 retention accepted with no independent lock evidence; strengthen retained policy/actual runtime consistency contract. |
| Integrated Blind7 | high | Changed row contents with equal counts pass proposed checks; add deterministic content digests and comparator regression. |
| Integrated Blind8 | medium | Sequence view omits is_called/direct value; add direct stable sequence observations tied to census. |
| Integrated Blind9 | medium | Unescaped tuples make distinct metadata ambiguous; structured tagged JSON and bounded semantic comparison. |
| Integrated Blind10 | medium | CPU1000m request/500m limit renders; normalize units and enforce requests<=limits. |

These are this change's implementation/verification defects, none deferred. Missing content/sequence/framing and independent-retention contract details route to bad_spec outside the unchanged frozen owner intent; smaller corrections are retained re-derivation requirements. No actual runtime outcome is accepted.

## Verification

- `/usr/bin/python3.14 -I -S -B eng/recovery-preparation/test_telemetry_postgres_adapter.py` -- meaningful synthetic tests pass without live I/O.
- Scoped whitespace check and parent exact private packet consistency audit.

## Review 3 Re-derivation Contract

Re-derive ONLY the three telemetry code/test/docs files from exact private snapshots under `/home/administrator/hexalith-retirement-investigation-evidence/20261023t085529z-s427-recovery-command-preparation/review-3-source/source-telemetry_postgres_adapter.py`, `source-test_telemetry_postgres_adapter.py` and `source-TELEMETRY-POSTGRES.md`. Parent will dispatch after the common patch returns. Update the common-source pin to those then-current exact bytes. KEEP all34 existing tests and all prior positive source binding, independent readback, alias isolation, tagged parser, snapshot, resource, custody, CLI refusal and null-qualification behavior. Original frozen text, revision-2 and review-3 snapshots remain unchanged. Parent owns final actual input/packet rebinding.

Fix the complete review findings with a bounded supported database profile, not unverified blanket schema claims:
- Preserve native json field representations in content hashing: replace to_jsonb(record) normalization with row_to_json(record)::text under the existing stable GUCs and framing. Retain deterministic duplicate rows and full-content digest profile. Document exact representation limits and lack of actual SQL qualification. Add a focused regression ensuring the content SQL cannot use JSONB normalization; do not start a database to implement this.
- Cross-check schema namespaces/relations/columns against the two bound tables. Every bound table must have exact table relation and nonempty coherent column metadata; reject missing/orphan/duplicate references, unsupported relkinds, unknown table references and schema inconsistencies. Support only ordinary tables, indexes and sequences in this limited recovery profile. Refuse views/materialized views/foreign or partitioned tables rather than claim their definitions are checked.
- Add an explicit structured unsupported-object census for non-extension-owned functions/procedures, user triggers, RLS/policies, user-defined types or other unhandled executable schema objects. Keep supported pinned extensions (plpgsql and observed pgstattuple) as explicitly bounded extension identity/version coverage, not routine-body equality. Any nonempty unsupported census refuses comparison before agreement. Add SQL that observes those categories without mutation and representative nonempty/missing-census refusal tests. Do not execute SQL.
- Validate sequence definition numeric strings/type ranges (smallint/integer/bigint), minimum<maximum, nonzero increment and positive cache; start and observed lastValue must fit the supported type and sequence bounds. Before/after samples remain stable and source/target equal. Test each malformed/impossible case plus stable target lastValue and isCalled differences.
- Validate content statistics are feasible: nonempty rows have nonempty representation; maximum <= total <= rows*maximum and sufficient minimum bytes for remaining rows; zero-row digest is exact empty SHA256. Keep all bounds.
- Observe and verify target role authority beyond login/superuser: createdb, createrole, replication, bypassrls, inheritance and memberships. Source observations may record existing authority, but new target custom application roles must be NOLOGIN/NOSUPERUSER/NOCREATEDB/NOCREATEROLE/NOREPLICATION/NOBYPASSRLS with no activation-grant membership. Explicitly define/validate the supported source membership profile and target-local builtin/bootstrap exceptions; unsupported custom membership semantics stop rather than silently drop restoration meaning. These observations are runtime canary transcript fields, not invented current source facts in proposal input. Add authority/membership adversarial tests.
- Align telemetry cleanup with common contract: ownedTargets contains only allowed deletion roots; generated Pod is only a proposed cleanupCensus member. Complete census, target paths, bound owned UID/RV and qualified fence remain run-produced null gates. Add alignment tests preventing a Pod from becoming a destructive root.

This amends only non-frozen implementation contract. No new source reads, database startup, live SQL, provider or operational command is needed. Parent integrates the same actual proposal source facts and unchanged owner direction, updates only retained static transfer constants and tool/parent hashes in a new private input, then seals a distinct packet.

### Integrated review 3

| Finding | Verdict | Verified evidence / route |
| --- | --- | --- |
| Blind 1 | high | Content SQL uses to_jsonb(record), which normalizes native json duplicate keys/lexical representation; replace with native-preserving row JSON in existing content query. PostgreSQL runtime qualification remains separate. |
| Blind 2 | high | Parent pure reproduction accepts empty relations/columns with nonempty table census; require catalog references and table coverage. |
| Blind 3 | medium | Sequence definitions pass only string checks, so nonsensical numeric/range/cache values pass; validate supported native numeric profile and sampled range. |
| Blind 4 | medium | Parent pure reproduction accepts contentBytes16000000 for two one-byte rows; enforce count/maximum/total feasibility. |
| Blind 5 | high | Cleanup target_paths maps ownedTargets PVs, while cleanupCensus allows extra PV; reject census PV outside deletion-root inventory before request construction. |
| Blind 6 | medium | First fence observation can age across up to64 census GETs; refresh after identity binding before any deletion, while retaining per-dispatch freshness. |
| Blind 7 | high | Target role query checks only login/superuser although role SQL strips more authority; require full relevant authority flags/membership observations and explicit source/target profile. |
| Blind 8 | medium | View definitions are not observed; fail closed on unsupported views/materialized/foreign/partitioned relation profiles rather than imply their recovery verification. |
| Blind 9 | medium | User functions/triggers are not observed; explicitly census unsupported non-extension function/trigger objects and refuse them, retaining only pinned extension-owned objects as the limited profile. |
| Blind 10 | medium | Telemetry cleanup includes Pod as owned deletion root and has no separate census; align with common root/census contract and keep all future identities null. |
| Edge 1 | high | Same extra-PV path gap as Blind5, independently reproduced; small reject guard and regression. |
| Edge 2 | high | Same missing-catalog gap as Blind2, independently reproduced; schema completeness contract correction. |
| Verification 1 | medium | Pre-verified mutant removing source/target sequence equality passes34 tests; add stable target lastValue/isCalled disagreement regression. |
| Verification 2 | medium | Pre-verified mutant replacing set inventory comparison with ordered tuple passes90 tests; add reordered complete-census success regression. |

All fourteen findings are retained. Common PV/fence/order findings are patch corrections to existing demonstrated state and interfaces. Telemetry coverage/profile/authority contract corrections require re-derivation from the exact review-3-source snapshot, outside unchanged frozen intent; no finding is deferred. No real qualification or operational approval follows from this review.

## Review 4 Re-derivation Contract

Restore ONLY the three telemetry source/test/docs files from exact snapshots under `/home/administrator/hexalith-retirement-investigation-evidence/20261023t085529z-s427-recovery-command-preparation/review-4-source/source-telemetry_postgres_adapter.py`, `source-test_telemetry_postgres_adapter.py` and `source-TELEMETRY-POSTGRES.md`. Keep the common source pin c9330eacfe3ad174920d0def0ea1112fd75463dac52556f8ee6d92dfe67662e0 and every existing47 test behavior. Parent owns packet, fixture reruns, actual source input and tracking. Do not run a database, source/provider call or historical executor. Do not edit frozen text, common files or private snapshots.

Complete the bounded catalog comparison coherently:
- Add portable database semantics to the schema canary: encoding, locale provider, collate/ctype, locale and collation version as PG18 supplies them. Compare these across source and target. This is future runtime metadata; add no invented current values to proposal input. Add per-column ACL and portable resolved collation (schema/name and its provider/locale/collation semantics where applicable), never raw OID equality. Include stable native column storage/compression/statistics metadata if it changes pg_dump schema behavior, so a type/column comparison is explicit about what it covers.
- Add relation persistence to catalog records and validation. Accept only logged ordinary tables/indexes and native sequence metadata in this limited profile; a source unlogged/temp profile must refuse, not silently alter target durability. Include access method/options where applicable or explicitly refuse nondefault unsupported storage features. Census/refuse custom table/database tablespaces (no physical source paths), security labels, database/role-specific settings and extended statistics as unsupported until supported. Existing unsupportedObjects.otherObjects can contain their identifiers; nonempty still refuses. Never return secrets/conninfo/function bodies.
- Add structured referenced-column metadata to index and constraint canaries, derived from native pg_index/pg_constraint and expression dependencies as needed. Validate every referenced column/position belongs to its exact observed table, including FK referenced table/columns. Preserve expression-index semantics without parsing SQL, and refuse missing/orphan references. Existing SQL definitions remain compared as portable text; describe the exact reference checks rather than universal SQL validation.
- Sequence increment is a nonzero int64, independent of its smallint/integer/bigint value type; keep start/min/max/lastValue within the chosen native value bounds and cache positive int64. Add a valid smallint increment100000 regression and int64 overflow/zero refusals.
- Identity columns require NOT NULL, no generated flag, and exactly one matching internally owned (dependency i) sequence. Every i ownership edge must point to an identity column; serial a ownership remains distinct. Generated columns require a nonempty generation expression. Validate all three native sequence columns exactly by position/name/type/NOT NULL/no identity/generated/default: last_value bigint, log_cnt bigint, is_called boolean. Existing sequence samples remain separately observed/stable/equal.
- Add source-side builtin authority mutations (createDb/createRole/replication/bypassRls/inherit) and independent source custom canLogin/superuser drift tests. They must fail when the respective source builtin or pinned projection guard is removed.
- Cover the new structured metadata/profile fields with meaningful positive and negative tests: changed column ACL/collation/DB semantics; unlogged source; missing/duplicate/orphan references; nonempty extended-statistics/security-label/tablespace/settings census; incomplete sequence schema; identity/generated contradictions. All47 earlier cases remain, updating fixture shape where the explicitly revised schema requires it.

KEEP all prior alias isolation, exact immutable retention/readback, content SHA/native-json framing, structured bounded parser, resource/quantity guards, source snapshot consistency, source role pinning, membership isolation, owned-root/census distinction, live CLI refusal and null operational/acceptance fields. Current source facts and owner telemetry scope remain unchanged. These are implementation corrections; only actual later execution can establish the source profile, locale compatibility, captures/restores or cleanup.

### Integrated review 4

| Finding | Verdict | Verified evidence / route |
| --- | --- | --- |
| Blind 1 | medium | PG18 accepts smallint sequence increment100000; current range check falsely rejects valid native metadata. Use int64 nonzero increment independently of sequence value type. |
| Blind 2 | high | Generated column query omits attacl; column-level grants can change with identical canaries. Observe/compare column ACL. |
| Blind 3 | high | Column query omits resolved collation/database defaults; changed text comparison semantics can pass identical canaries. Observe portable column collation and database collation semantics. |
| Blind 4 | medium | relkind r admits UNLOGGED changes with identical canaries; observe relation persistence (and bounded native storage profile). |
| Blind 5 | medium | Unsupported-object query omits pg_statistic_ext; add explicit refusal census for extended statistics. |
| Blind 6 | medium | Identity flag can lack NOT NULL/internal sequence in matching malformed transcripts; cross-check native identity ownership and required properties. |
| Blind 7 | medium | Generated flag with missing expression passes; require a nonempty expression. |
| Blind 8 | medium | Structured index/constraint column references are absent, so malformed missing-column catalogs can pass the documented cross-check; bind structured references. |
| Blind 9 | medium | Sequence relation schema can omit log_cnt/is_called despite completeness claim; validate the native PG18 fixed column shape. |
| Verification 1 | medium | Pre-verified removing source builtin-profile guard passes47 tests; mutate all source builtin authority flags. |
| Verification 2 | medium | Pre-verified removing pinned source role projection check passes47 tests; mutate source custom canLogin/superuser independently. |

Edge-case layer returned no findings. All eleven findings are retained, none deferred. Telemetry catalog contract additions route to bad_spec outside frozen intent; preserve all47 positive cases and exact earlier packets. The two tests-only gaps and numeric/identity/generated/fixed-shape corrections are retained re-derivation requirements. Root's local cached-image SQL fixture v2 passed17 tagged outputs and the16-category parser replay, including changed-digest refusal; it qualifies only those exact earlier synthetic SQL bytes, not the next revision or any actual recovery.

### Integrated review 5

| Finding | Verdict | Verified evidence / route |
| --- | --- | --- |
| Blind 1 | high | Index validity/readiness/liveness omitted; add existing unsupported-census refusal for unusable indexes rather than a new payload interface. |
| Blind 2 | medium | Nondefault table/index replica identity omitted; explicitly exclude it through existing unsupported census. |
| Blind 3 | high | Internal FK triggers can be disabled while constraint flags remain true; refuse nonstandard internal constraint trigger enable state in existing census. |
| Blind 4 | low | Persistent CLUSTER selection omitted; direct unsupported-census correction rejects this nondefault profile with no new public surface. |
| Blind 5 | medium | Matching CHECK slot/dependency arrays can be cleared independently with counts; require set agreement, retaining legitimate zero-column checks. |
| Blind 6 | medium | Direct bigint index column accepts boolean native type; require supported direct-key base-type coherence and refuse unsupported operator-class physical key storage in existing census. |
| Blind 7 | medium | Index relation identity flag bypasses table-only owned-sequence guard; restrict identity/generated properties to ordinary table columns. |
| Blind 8 | medium | Bigint can carry collation; text[]/name[] can omit it. Tighten exact collation presence for the existing supported builtin scalar/array profile. |
| Blind 9 | medium | User-schema collation contradicts empty unsupported census; restrict referenced collations to supported pg_catalog identities. |
| Edge 1 | medium | Same collatable-array omission as Blind8; patch existing builtin-family guard. |
| Edge 2 | medium | Same non-table identity gap as Blind7; patch existing relation-kind guard. |
| Verification 1 | medium | Pre-verified removing supporting-index owner-table guard passes62 tests; add wrong-table existing-index rejection test. |
| Verification 2 | medium | Pre-verified removing deferred/deferrable guard passes62 tests; add positive and contradictory native constraint flag cases. |
| Verification 3 | medium | Pre-verified removing NOT NULL constraint guard passes62 tests; add native n constraint positive/nullable/wrong-column-count cases. |

All fourteen findings are retained. These route to patch: each corrects demonstrated state using existing payload fields or existing unsupportedObjects.otherObjects, with no new public interface. The limited heap/btree/system-collation profile is explicit; no universal PostgreSQL support is inferred. All62 previous tests and exact snapshots/engine evidence remain. No finding is deferred. New SQL bytes require a new local fixture receipt; earlier passes are not reused as qualifications.

## Verified offline checkpoint — 2026-10-23

The five review rounds are triaged above; all verified corrections are implemented and no finding is deferred. Common adapters pass 94 tests and telemetry adapters pass 70, with no skips. The final cached-image, network-disabled synthetic SQL fixture and 16-category parser replay pass, including identity/generated/FK/CHECK/sequence metadata and changed-digest refusal. Earlier SQL passes remain bound to their own bytes; the initial stdin harness failure is retained. These are offline checks, not actual recovery qualifications.

The owner explicitly included telemetry PostgreSQL. Two final bounded GETs resolve all 14 protected source PV local-path/node-UID bindings and all 30 current PV exclusions, matching earlier source identities/claimRefs/resourceVersions and Node incarnations. Total native observation scope is 90 read commands (82 GETs, 8 read-only execs), 3,404,041 response bytes under 4 MiB; provider scope remains 31 GET/HEAD calls. Security/host/custody detail stays private.

The single private revision-4 technical bundle binds exact current code/tool/input bytes, command proposals, expected effects, stop conditions and source-resume/target-cleanup procedures. Its final checksum/verifier results are linked from [the sanitized verification receipt](../../../../implementation-artifacts/evidence/epic-4/4-27/20261023t085529z-s427-recovery-command-preparation/verification.json). It remains non-runnable: credential/exact-version readback/signature-scope/native execution drivers, full system/target orchestration and proof-consumer integration are explicitly unimplemented. Actual authority/custody and execution qualifications remain separate closed gates. No operational approval is requested.

Original Story 4.27 remains in-progress, 4.1 closed and Timesheets 3.6 open/FAIL. No fresh recovery RID/policy, source/provider mutation, capture/quiescence/restore, signing/upload, permission change, retirement, upgrade or deployment occurred. Original frozen intent, checked historical/retirement/procedure bytes, expired attempts and signed originals retain their exact bytes and meaning.


Final selected bundle: revision 4, as bound by the sanitized verification receipt.
The revision 3 checksum packet remains unchanged. Its first verifier refused the
host's root-owned multicall env hardlink; revision 4 corrects only that runtime
inventory check, with private/tool single-link checks retained. Actual positive,
wrong-anchor and fabricated-qualification checks pass. Adapter/input bytes and
all 164 offline unit results are unchanged. No source/provider action followed.

