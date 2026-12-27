---
title: "Works 6.1 — Platform provenance and Registry evidence"
ticket: ""
source: "/mnt/data/works-story-6-1-handoffs-2026-12-27.md"
status: blocked
blocked_reason: "The Platform gitlinks do not select a reviewed, synchronized Works, EventStore and CiCd tuple. Same-candidate remote and hosted verification remains open."
interactive: false
review: high
baseline_revision: "6a870ca208faadc75623bfa2de8e7d0ddb3ca3d1"
---

# One Parent Wins the Child

**C passed for Builds. P passed the local Platform checks. Deployment remains unqualified.** Keep Works 6.1 in progress. No writer clearance, cutover, Registry UI, standalone access, production admission or 6.2 start. No changes were made to owner checkouts, gitlinks, locks, CI/CD delivery or workflows. No commit, push or publication.

## Revisions and provenance

Platform started at `6a870ca208faadc75623bfa2de8e7d0ddb3ca3d1`. Concurrent custody work moved HEAD to `da1b6d3b64aa2a3591dc3a3fcb4a6d2e17de3112`. The implementation tests used the starting tree plus the scoped changes in `platform-inputs.sha256`. Those changes have no commit identity. Published-tool checks used clean, recorded checkouts. All disposable jobs ran under `run-with-temp`.

| Platform revision | Observed result |
| --- | --- |
| `34471c12c03c5d264e46a73815b746ef45ef0ef3` | Reproduced the recorded preparation refusal. v6.24.5 names `0818c1c0401f41507392b5a58382f57395c9d5c3`, while the gitlink records `f5af7809e9d9a1e0428c9661afc5d5089fa453a4`. |
| `e292b9f6d093578a5e31882fb18843ddd85b180e`, starting HEAD and updated HEAD | Real `eng/prepare_builds_artifacts.py --require-recorded` passed. The v6.25.0 release marker, tag and Builds gitlink agree on `4abb324547789db4f304f0a56fda67b3f90f1866`. Release ID 499431199. |

| Published input | SHA-256 |
| --- | --- |
| Hexalith.Builds.Module.Cli.6.25.0.nupkg | `6b29d43af4e28d884ab7819643e6111143b1418556eeff113310e6fb34c562d5` |
| Hexalith.Builds.Module.Cli.dll | `a6999faaa613551ed109df7e2123fbfd3ca4f1e20611ce42d3598ed55bb9f962` |
| Hexalith.Builds.Tooling.dll | `9a9c38eb5cb47db415a9976651d38ad64d5f5ef52ae36a662e400ea3bf164a32` |

I inspected the uncommitted Works remediation at base `67fad561a87d429dd9c44008948ce563fa49f6ba` in a disposable copy. The initial pinned owner defaulted to EventStore 7.6.0 against Builds' 8.0.0 requirement. The initial remediation copy also hit a dispatcher ambiguity. During the run the sibling checkout advanced externally to clean `7aa1c2aa15c99dd17fb046a063d9eb9918de32bc`. I rebuilt that immutable revision with its declared direct dependencies and no dispatcher override. Its own published-tool preparation matched byte for byte. The SDK proof and the final diagnostic runs use that revision. Review and selection as the deployed owner are still required. After the clean comparison, an external staged gitlink change appeared inside ../works/references/Hexalith.Platform selecting 7aa1c2aa. I left it untouched. That index change provides no committed Platform revision or deployment evidence. Recheck coordinator cleanliness before qualification.

## Verification & AC Proof

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| C · F6 | eng/bound_builds.py:112, eng/builds_publication.py:72, eng/prepare_builds_artifacts.py:82 | Recorded producer, release check, archive verification and Works prepare-platform-builds.py | Passed with the hashes above. Baseline tuple audit reported graph-verified only. |
| P · owner preparation | eng/check-works-registry-owner.sh:35 | PublishedSdkPreparesTheRealDeclaredProofAndGuardsItsStartAsync | 1/1 passed with verified HexalithBuildsPublishedToolRoot. The full pinned workflow remains blocked. |
| P · F1 · E06-REQ-04 | WorksTrustedEffectPolicy.cs:87, WorksDelegationChannel.cs:39, WorksDelegationAuthority.cs:65 | DelegationBindsTheOriginalOccurrenceAndRequiresNewEvidenceOnRetry | Seven legs passed. Rule 11 grants only works.registry-conflict on work/RecordChildConflict to works. Registry v1, primary ordinal zero, same tenant and original parent required. |
| P · F5 · INV-3 | WorksDelegationSource.cs:55,90, WorksDelegationTests.cs:169 | IssuerFoldsTheOriginalRequestAndUnitBeforeSigningSelfConsistentBytes | Reproduced issuance on a wrong Unit with a recomputed digest before repair. Now denied. The owner reducers verify admission and conflict through the addressed envelope. Later effort changes cannot supply earlier evidence. Missing Estimated, altered request, historical refusal without OriginalDigest, wrong digests, malformed source, position, message, receipt keys or bytes fail closed. |
| P · caller controls | RegistryCaller.cs:63, WorksRegistryServer.Controls.cs:72, WorksRegistryServerTests.Caller.cs:260 | Joined Identity server class and works_host_access.validate_rows | 24 ordered inputs. First parented index 22, 19 denied inputs. Both 55-row starts had 5 × 202, 12 × 200, 24 × 403 and 14 × 401. Conflict, Spawn and both parented Create controls had no dispatch, append or head change. |
| P · owner registration | WorksRegistryActorServices.cs:119,176, WorksRegistryOwnerTests.cs:192,213 | ActorHostValidatesRunScopedOwnerIntentsBeforeServing and five startup combinations | Actual Release child process, empty startup substitution, one revision-matched evidence adapter and verifier, 21 declarations, exact owner bytes. Missing parent intents, modified grants and bad root refused. The SDK stopped before listening because the probe deliberately supplied no sidecar channel credential. |
| A1 · E06-REQ-02 | WorksRegistryOwnerLiveTests.cs:174, WorksDelegationRealmTests.cs:36 | OwnerAdmissionAndFencedCreationPersistAcrossActorRestart and KeycloakRecognizesOnlyTheWorksTrustedEffectGrant | Signed admission advanced the requested parent 4 to 5 once. Registry source at 1. |
| A2 | WorksDelegationVerifier.cs:31, WorksRegistryOwnerLiveTests.cs:193 | Signed authority controls and DeniesIndependentlySignedInvalidDelegation | Eleven workload, purpose, token, tenant, domain, command, target, occurrence, source, ordinal and byte controls returned 401/403 before admission. Other parent stayed at 4. Wrong audience, expiry and missing authority refused separately. |
| C1 · F7 · INV-1 | WorksRegistryOwnerLiveTests.cs:103,283 | Independent Creating and Attached receipt misses | Success created one child. On a separate store, signed authorization 3 was withheld until attachment 4. Confirmed no receipt before delivery. The actor returned HTTP 200 with disposition Denied, no replay, zero dispatches and no child facts. It persisted a separate denial receipt. |
| C2 | WorksRegistryOwnerLiveTests.cs:243 | Absent and duplicate adapters, unreadable Registry history | Three retryable HTTP 503 responses. No receipt, child or creation invocation. |
| C3 · E06-REQ-03 | WorksRegistryOwnerLiveTests.cs:294 | Post-attachment restart, reissue and exact replay | Same successful receipt and stored child bytes. One dispatch, parent 5, Registry 4, child 1. Separate signed conflict replay at Registry 5 yielded one conflict and parent head 6. |
| P · callbacks | eng/verify_works_host.py:680, eng/test_verify_works_host.py:1218 | Five GH88 transport tests and callback collector controls | Fixture delivery on /work-tree/events passed. Missing second process, repeated PID, wrong tenant or route and symlink refused. Both routes on both real writer starts remain **NOT VERIFIED**. |
| P · E06-REQ-14 | eng/verify_works_registry.py:672,705, eng/verify_works_producer.py:145 | Package body verification, official Git tree check, works_delivery and Works registry_revision | Eight EventStore package assemblies matched the lock and archive bytes. Producer matched 3,087 files. Product comparison refused 74 differences, including 14 non-Platform gitlinks. |
| F12 · live gateway | WorksRegistryServerTests.Gateway.cs:335 | Joined gateway denials | Local 403 and unchanged effects passed. Same-deployment authorization_denied with missing-stream observations **NOT VERIFIED**. |
| Plan 70 · one winner and one refusal | WorksPreviewModel.cs:684 | Clean coordinator comparison | Blocked before live dispatch. No race, winning topology or visibility credit. |
| Plan 71 · restart and replay | eng/verify_works_host.py:680 | Signed fixture restart and collector tests | Same-candidate seven observations, four stream folds, checkpoints, R1–R11 and rollback **NOT VERIFIED**. |

## Evidence

Use the sanitized packet `platform-works-61-evidence.zip` and its SHA256SUMS. XML omits machine identifiers, private paths and captured console output. The original XML hashes are in `test-results.json`. The owner report and executable observation share run `07625e56e27ffb9df1d7b8851f81e4e3aa362a615ba021ec`. The broader joined run also retains its own actor, signed and transport reports. Separate tests and retries are never combined for qualification.

| Exact owner diagnostic | SHA-256 |
| --- | --- |
| Catalog root and observed catalog | `47e2120c25e8535f53ba6aa47888acfe0fa16fe1a0d78217b6afad8b45ab14d6` |
| Successful receipt before and after restart | `b70ccef5f6c8aca8158520a5b0874ed90f605828b5bbe883f316ce685c6edd7f` |
| Child event before and after restart | `bec70e2f213fe500910ad5547f8097534b513196ff6839af27073dd0c3a311d0` |
| Independent stale denial receipt | `cb13422ab8f10c97c35f44e3acadafce9fbd86ab1ef0e1392dee36c90987610c` |

`binding.json` contains all 21 intent digests and loaded assembly hashes. `actor-startup.json` identifies the separate host binary and actual registration. The signed exercise uses real Dapr, Redis, EventStore actor code and Works command adapters with seeded histories, a synthetic issuer and test dispatch. It does not send those signed requests to the standalone process. Both candidate and deployment flags remain false.

Regression results, with overlapping jobs listed separately, are 268/268 Works Release, 360/360 Identity Release, 264/264 joined Works plus 32/32 preview in a fresh process, 163/163 joined Identity, 20/20 owner, 12/12 authority and 5/5 transport. Explicit owner XML checks ran from the diagnostic portion of the script after the independent SDK build. The source-mode caller used the selected Platform EventStore source. Registry binding export used Works version 2.2.1 as build metadata only. Python verification passed 181 tests. All 89 infrastructure recovery and preparation tests passed. Shell syntax and scoped whitespace checks passed.

## Review

High depth used four fresh session-model reviewers for control flow, cross-file behavior, test gaps and contract compliance, followed by one fresh gap sweep. This fallback is a developer review. Independent Works closure review remains open.

Confirmed and repaired missing Estimated evidence, signed use of simplified test intents, conflict sequence and actual head assertions, executable registration proof, authority XML coverage, callback completeness, stale Aspire fixture and operator counts. The current manifest and Builds specify Aspire 17.0.2. The historical 13.11 rehearsal requires a frozen 20-intent Works and MediatR-based EventStore pair. Its accepted source selection and signed historical records were preserved. Run it only on its historical Platform snapshot. A compatible new rehearsal requires separate owner selection. No unresolved speculative defect was used to claim a pass.

## Remaining gates and next executable handoff

1. Platform still records Works `4a0fc563d1ce44c0dc5fe459d820563c27f1060e`, which lacks the new command and adapter. The clean Works coordinator selects Platform `6a870ca2`. Obtain independent review of the product revision and authorization for the owner pin and generated provenance process. Only a separately approved, immutable, compatible product can become the sole deployed input. A coordinator may subsequently change only its Platform selection within the product comparison.
2. Platform records CiCd `7eb164fa771a552bd1448a1edf2b33a5e75567d5`, whose rendered Works configuration uses v6.24.3. Works' own CiCd `9d974a1dea48a1562272035678204c3775a1e857` renders its exact v6.25.0 configuration. The published Builds tool is verified independently of this delivery mismatch.
3. EventStore v8.0.0 and the eight package manifests name `2ecaf16cdea445be8310d0a1666528f8ddfd50a5`. Platform selects `062e2d883c616e4ac04f3b6b30ece28e7c869020` and Works selects `9a7bdde3d0a35aca1f08101754628cdf54eaeacf`. Their source inventories differ from the producer by 65 and 88 files. Exact Git blobs were compared because checkout attributes can transform global.json. A matching tuple requires coordinated release and source selection. Keep the existing tag, archive, gitlink and byte checks.
4. Only after owner synchronization can the clean pinned owner command, hosted deployment gate, sole remote actor and writer, signed A1 through C3 on that deployment and both starts with both callback routes receive candidate credit. E owns G1. H owns isolated hosted inputs. W requires zero product drift, G5 before writes, a single synchronized race, recovery and rollback run and independent R. Keep DW-103 and DW-104 open.

**Next prompt**

> In Works and EventStore, independently review the Works remediation at 7aa1c2aa15c99dd17fb046a063d9eb9918de32bc and execute handoff E against the exact v8.0.0 producer 2ecaf16cdea445be8310d0a1666528f8ddfd50a5. Reconcile all seven tuples, G1 and the actual adapter with the Platform evidence packet. Return the approved immutable Works product and compatible EventStore and CiCd selections, or the precise changes required from each owner. Use run-with-temp. Do not change pins or workflows, commit, push, publish, enable writers or open cutover. Request separate authorization for Platform pinning and clean hosted P once the selections agree.
