---
title: 'Authorize a Development UI caller across Works restarts'
type: feature
ticket: 1
created: '2026-12-20'
status: built
baseline_revision: 'bd9058270fce5b54f8155ce8aa9766ae5af211ae'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: [docs/contracts/realm-contract-v1.md, docs/works-host-parity.md, _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md, docs/contracts/candidate-and-attachment-policy-v1.md]
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E13-REQ-01, E13-REQ-02, E13-REQ-06, INV-1, INV-2, INV-3, INV-4

Works lacks an ordinary Registry UI caller. Prepare default-off realm support and test renewal offline. Keep activation and completion blocked until owners resolve custody and exact enforcement, humans approve and both starts pass [the story matrix](story-authorize-a-development-ui-caller-across-works-restarts.md#verification).

## Boundaries & Constraints

**Always** preserve INV-1 authority, McpCli agent mapping and workload bindings, INV-2 Development isolation and input guards, INV-3 sanitized evidence and INV-4 owner policies.

**Never** grant admin, wildcard, service, trusted, password, implicit, offline or exchange access. No Folders probe, test issuer, browser or CLI tokens, domain changes, competing writers, race, recovery XML or cutover. Independent deployment belongs to 13.2 and joint acceptance to 13.3.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected behavior | Failure handling |
|---|---|---|---|---|
| E13-REQ-01, INV-2 | Default | Absent or other profile | Realm shall stay unchanged | Refuse production Registry, Platform:Identity:Enabled and Platform:Works:SyntheticIdentity |
| E13-REQ-01, INV-1 | Approved Development Registry | One writer, canonical sdk415-tree-* tenant, depth 32, quota one | Realm shall compose one confidential hexalith-local code client with separate secret, exact non-loopback HTTPS redirect, full scope off and one eventstore:surface=ui mapper | Reject wildcard or conflicting configuration |
| E13-REQ-01, INV-4 | Both starts | Protected human enrollment, work and work-tree | Gateway shall permit only parentless CreateWorkItem, AssignWorkItem, ClaimWorkItem, public RequestChild, corresponding polls and authorized StreamRead | Reject missing or duplicate authenticated surface |
| E13-REQ-06, INV-1 | Invalid authority | Wrong subject, scope, issuer, audience, forged header, agent or service including chains, parented Create or any other catalog command | Gateway shall deny before privileged read, dispatch or append | Verify unchanged heads |
| E13-REQ-02, INV-3 | Restart or rotation | Stale file, recreated realm | Server shall atomically replace access alone at the same path | Block stale, expired or revoked authority |
| E13-REQ-06, INV-3 | Unsafe input | Missing or invalid tenant, blank, malformed, oversized, linked, shared or misplaced file | Consumer shall refuse access | Constant diagnostic without values |

</frozen-after-approval>

## Code Map

- `src/Hexalith.Platform.Composition/PlatformRealmContract.cs` selects all principal-less clients. Isolate UI selection. Reuse `PlatformLocalRealm.cs` secret placeholders and protected attribute mapping.
- `eng/verify_works_host.py` has a reusable registry_environment guard. run_registry invokes the race. Pinned Works `WorksAppHostSmokeHarness.cs` reads credentials in xUnit and caches one across stream pages.
- EventStore 7.4.0 `ClaimsRbacValidator` matches types. `CommandStatusController` permits tenant-wide status. Works `WorkItemEventStoreAggregate.Handle` checks parentage after dispatch. JWT validation alone cannot establish current enrollment.

## Tasks & Acceptance

- [x] `docs/contracts/schemas/hexalith.realm-contract.v1.json`, `src/Hexalith.Platform.Composition/{Declarations/realm-contract.v1.json,PlatformRealmContract.cs,PlatformLocalRealm.cs,WorksPreviewModel.cs}` — validate value-free opt-in, S256 and protected subject grants. Refuse activation while owner dependencies remain.
- [x] `src/Hexalith.Platform.Composition/WorksRegistryAccess.cs` — exercise bounded readiness, renewal and teardown offline with inert data. Require Linux absolute physical owner-only regular files outside source and evidence, 1–32768 bytes.
- [x] `eng/verify_works_host.py` — separate standalone access checks from race execution. Accept only WORKS_REGISTRY_TENANT and WORKS_REGISTRY_BEARER_FILE. Stop before launch pending an approved server consumer and gateway enforcement.
- [x] `tests/Hexalith.Platform.{Composition.Tests/PlatformLocalRealmTests,Works.Tests/WorksRegistryAccessTests}.cs`, `eng/test_verify_works_host.py` — cover matrix, interrupted replacement, cleanup and zero race calls.
- [x] `docs/{contracts/realm-contract-v1,works-host-parity}.md` — record deltas, owner gaps, approvals, setup, rotation, teardown and standalone handoff to 13.2.

**Acceptance criteria**

- E13-REQ-02 WHEN each realm becomes ready, the server shall verify issuer, hexalith-eventstore audience, subject, current grants and lifetime before every request including rereads on each page.
- E13-REQ-02 WHEN issuer or enrollment changes, the server shall require fresh login or re-enrollment with zero refresh reuse.
- E13-REQ-06 IF approval, custody, enrollment or renewal fails or times out, requests shall stop without fallback.
- E13-REQ-02 WHEN execution ends for any reason, the operator shall remove disposable access, sessions and files.

## Implementation Notes

- Reproduced the [reviewed selection](../epic-qualify-the-works-registry.md#selection-to-reproduce-before-engineering) in a disposable clone. The bundle hash, required base, Platform commit and tree, Works tree, 18 direct checkouts and eight guard hashes matched. Git warned about missing commit-graph files. The checkouts and content checks succeeded. Two planning commits preceded the implementation baseline. The plan was independently committed at `5b19b2eae9c9b616343a66bf08f909044c01a774`.
- Chose `Platform:Works:RegistryUi:Enabled` and `RedirectUri` for the offline template. The host refuses live activation. The [operator handoff](../../../../../docs/works-host-parity.md#registry-access-handoff-for-story-132) explains why the standalone metadata check must also refuse. Recorded the dependency on Story 13.2.
- Offline matrix coverage uses the ordinary and opt-in realm tests for selection and conflicts, the Works access tests for both simulated starts, exact permissions, rotation, cleanup and invalid files, and the Python verifier tests for refusal without launch or disclosure. The 20 action names match the reviewed catalog. Live gateway effects and actual session cleanup remain unverified.

- After review, isolated Linux checks passed on SDK 11.0.100 with the lock-matched Builds tool. Release passed 90 realm and 21 access cases without skips. Python passed 141 host and 15 Registry cases. Platform pins matched. Existing Aspire AddProject deprecation warnings remain. Standalone missing-input and inert-file calls each exited 1 with the expected prerequisite and no evidence output.
- Checkmarks cover offline tasks only. Live activation remains blocked on Identity and Works server custody, EventStore and Works permission enforcement, Identity and operator approvals, source agreement, G1, AD-26, G5 and fresh proof on both starts.

## Plan Change Log

## Review Triage Log

Quick review found 0 high, 4 medium, 0 low, 1 false and 0 maybe-false.

| Finding | Verdict | Route and evidence |
|---|---|---|
| Stale marker on coordinator restart | false | Reject. The two starts recreate the realm under one run-owned confidential consumer. Its existing marker is replaced after fresh login. An unrelated new consumer must refuse to overwrite a file it cannot establish it owns. Document and test that distinction. |
| Shared parent directory | medium | Patch. Both implementations checked the file but accepted a shared enclosing directory. Require a private owner directory. |
| Incomplete cleanup | medium | Patch. An alias could survive disposal without a report. Verify ownership and report incomplete removal without deleting foreign content. |
| Inherited UI settings | medium | Patch. The command filter excluded only WORKS_REGISTRY_* before preparation. Refuse unexpected caller settings before any subprocess. Keep the Registry gate after retained preflight. |
| RequestChild address | medium | Patch. The offline check matched only the work-tree domain. Require the exact Registry aggregate and cover absent and wrong targets. |

## Design Notes

The [reviewed selection](../epic-qualify-the-works-registry.md#selection-to-reproduce-before-engineering) reproduced in isolation including eight guards and 18 direct checkouts. Only planning documents differ. Recheck all deltas before qualification. Identity and Works must establish server custody. EventStore and Works must establish exact denials before dispatch.

## Verification

Run in isolated direct-reference copies under `run-with-temp`.

- `python3 -B -m unittest discover -s eng -p 'test_*works_host*.py'` and `python3 -B eng/verify-platform-pins.py` must pass.
- `for pair in Composition:PlatformLocalRealmTests Works:WorksRegistryAccessTests; do p=Hexalith.Platform.${pair%:*}.Tests; dotnet test --project tests/$p/$p.csproj -c Release --artifacts-path "$TMPDIR/$p" -- --filter-class "$p.${pair#*:}" || exit 1; done` must pass.
- Only after [pre-launch checks](../epic-qualify-the-works-registry.md#checks-before-live-work), source agreement and recorded Identity and operator approvals, verify independent roots twice. Retain sanitized issuer and policy IDs, decisions, renewal and cleanup outcomes. Require fresh access per run.

## Code Review

### 2026-12-20

Thorough review across Platform, Works and EventStore found 6 decisions, 18 patches, 0 deferred and 3 rejected reports. Locations refer to the reviewed input. The prior checks cover local engineering only.

- [ ] [Review][Decision] High · Activation blocked [WorksPreviewModel.cs:183] — Realm composition and the verifier intentionally refuse even approved inputs while integration is absent. Keep activation blocked until the complete integration is reviewed. Enabling now would omit custody.
- [ ] [Review][Decision] High · Protected host absent [WorksRegistryServer.cs:38] — There is no approved callback, current decision provider or session teardown implementation. Identity and the realm operator must select the protected host, callback, current authority and teardown providers before implementation.
- [ ] [Review][Decision] High · Owner deployment absent [WorksRegistryUiGateway.cs:24] — Only the joined test registers an enrollment. The selected owner commits predate the two local patches. Seek source agreement on all three successors and repeat affected guard checks before selecting a candidate.
- [ ] [Review][Decision] High · Authorization before status [RestrictedHumanGateway.cs:116] — The gateway reads a full archived payload to establish correspondence. A protected ownership check must precede that read. Obtain EventStore agreement on a protected enrollment-to-message lookup before payload access, or an approved metadata-only store operation.
- [ ] [Review][Decision] Medium · Two starts [WorksRegistryServerTests.cs:105] — No real grants, realm restart, persisted heads, or verified operator cleanup are present. Require authorized two-start observations with cleanup before any handoff.
- [ ] [Review][Decision] Medium · Deployment coverage [test_verify_works_host.py:519] — Mocked historical flow gives no evidence that the actual gate can pass. Require a separate approved standalone exercise. Keep the historical parity test mocked.
- [x] [Review][Patch] High · Renewal cancellation [WorksRegistryServer.cs:194] — A cancelled waiter misses state invalidation and can leave earlier access usable.
- [x] [Review][Patch] High · Session revocation [WorksRegistryServer.cs:101] — Renewal consults only the enrollment before sending refresh and misses revocation of the active session.
- [x] [Review][Patch] High · Staging cleanup [WorksRegistryCredentialFile.cs:47] — The file is pinned after revalidation. A failed publication may remove a replacement or miss a surviving link.
- [x] [Review][Patch] High · Moved parent cleanup [WorksRegistryCredentialFile.cs:161] — Target rejects the moved directory before its own published file is removed.
- [x] [Review][Patch] High · Fallback domain [SubmitCommandHandler.cs:620] — Received status lacks Domain and a corresponding poll fails the new comparison, terminating access.
- [x] [Review][Patch] High · Login deadline [WorksRegistryServer.cs:59] — Pending state outlives the deadline. Complete starts a new timeout.
- [x] [Review][Patch] High · Source exclusions [WorksRegistryCredentialFile.cs:16] — A single excluded source directory cannot express three separate owner checkouts.
- [x] [Review][Patch] High · Launch binding drift [PlatformEventStoreExtensionBindings.cs:190] — The generated project omits the optional binding used by the static prebuild.
- [x] [Review][Patch] Medium · Shutdown [WorksRegistryServer.cs:218] — Disposal queues without cancelling a pending request, delaying revocation.
- [x] [Review][Patch] Medium · Realm transition [WorksRegistryServer.cs:73] — Restart accepts a repeated realm and tests do not distinguish realm keys and decisions.
- [x] [Review][Patch] Medium · Joined test selection [Hexalith.Platform.Identity.Tests.csproj:7] — A requested joined build silently loses the test when an owner is missing.
- [x] [Review][Patch] Medium · Status and stream coverage [WorksRegistryServerTests.Gateway.cs:48] — Only Submit is authenticated. The joined path omits page, status and other allowed commands.
- [x] [Review][Patch] Medium · Server fixture [WorksRegistryServerTests.cs:113] — An empty Claim and unrelated message identity never prove the actual wire contract.
- [x] [Review][Patch] Medium · Excluded command shapes [WorksRegistryServerTests.Gateway.cs:75] — Create payloads cannot detect accidental admission of valid excluded commands.
- [x] [Review][Patch] Medium · Input inheritance [verify_works_host.py:1649] — Early helper processes can inherit the private path before child filtering.
- [x] [Review][Patch] Medium · Harness start [WorksSdkRecoveryPipelineSmokeTests.cs:280] — Direct explicit entry can start Redis before the harness refuses.
- [x] [Review][Patch] Medium · Disabled selection [WorksRegistryActorServices.cs:43] — Actor and preview disagree about explicit false.
- [x] [Review][Patch] Low · Plan evidence [story plan:77] — The prior plan records only the earlier subset of tests.

#### Offline remediation and verification

The server bounds login through callback and exchange, checks the active session before renewal, retires access on queued cancellation and cancels pending operations on disposal. Linux publication pins staging before callbacks, reports incomplete cleanup and follows the original directory on removal. Source launch imports the same Registry binding as prebuild. The verifier withholds both caller inputs from helpers. Works refuses even a direct explicit entry before Redis preparation. EventStore writes the domain on fallback status records and tests initial and completed polling through the handler stores.

The reviewed successor consists of uncommitted changes over Platform `56fe2462`, Works `c64fd838` and EventStore `713f7c77`. Local Linux Release checks used SDK 11.0.100. The realm suite passed 90 cases, file and restart rehearsal 24, host checks 142, Registry checks 15, joined Identity and gateway 28, Works policy 5, Works harness helpers 103 and the extended EventStore suite 348. Those 755 cases count the subset runs once. The joined test exercises typed owner payloads, authenticated controllers and substitutes. A disposable build using the generated Registry binding compiled the three owner components. Platform pins matched and the inert standalone gate refused with exit 1 and no evidence directory.

No signed decision, live login, real deployment, durable outcome or successful teardown is established by these checks. Keep the [handoff](../../../../../docs/works-host-parity.md#registry-access-handoff-for-story-132) blocked pending the decisions above, guard re-review, EventStore G1 and AD-26, Works G5 and a separately authorized two-start exercise.

#### Rejected

- R10 and R27, false — The second harness guard protects a separately callable builder entry point.
- R5, false — A failed session can be disposed and replaced after verified operator cleanup. Automatic same-session recovery is outside the approved plan.
