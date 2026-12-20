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
- [ ] [Review][Decision] High · Protected host selection [WorksRegistryServer.cs:38] — The protected login and callback adapters are implemented offline. A concrete run must supply the approved HTTPS host, protected operator check, authoritative enrollment and verified teardown provider.
- [ ] [Review][Decision] High · Owner deployment absent [WorksRegistryUiGateway.cs:24] — Offline source integration was approved for the initial three commits. Re-review the follow-up changes, select a clean successor, and repeat affected guard checks before selecting a candidate.
- [x] [Review][Decision] High · Authorization before status [RestrictedHumanGateway.cs:116] — The owner selected the protected lookup. EventStore now writes a payload-free ownership record with the restricted archive and checks it before reading the payload or status. Provider transaction, TTL and consistency behavior still require qualification.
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

### 2026-12-20 · Final independent review

Four reviewers reported 29 observations in 24 groups. Four require operational decisions, 20 are offline patches, none deferred or rejected. Locations refer to the reviewed input. The operator requested all offline fixes and reserved live decisions for later approval.

- [ ] [Review][Decision] High · Gateway TLS [WorksPreviewModel.cs:269] — The preview offers HTTP and the client requires HTTPS. No approved protected route exists.
  - Approve the proposed design subject to separate protected authorization and evidence (recommended because offline tests cannot establish the live result).
  - Keep the hold and revise the proposal.
- [ ] [Review][Decision] High · Approval and providers [WorksPreviewModel.cs:183] — The approved preparation lacks real protected enrollment, revocation and host providers. Activation remains blocked.
  - Approve the proposed design subject to separate protected authorization and evidence (recommended because offline tests cannot establish the live result).
  - Keep the hold and revise the proposal.
- [ ] [Review][Decision] Medium · Operational matrix [WorksRegistryServerTests.Gateway.cs:72] — Substitutes cannot establish independent persisted effects, both starts or unchanged heads.
  - Approve the proposed design subject to separate protected authorization and evidence (recommended because offline tests cannot establish the live result).
  - Keep the hold and revise the proposal.
- [ ] [Review][Decision] Medium · Operational cleanup [WorksRegistryServerTests.Browser.cs:148] — Simulated callback decisions cannot establish actual operator teardown or realm recreation.
  - Approve the proposed design subject to separate protected authorization and evidence (recommended because offline tests cannot establish the live result).
  - Keep the hold and revise the proposal.
- [x] [Review][Patch] High · Isolation [WorksRegistryServer.cs:63] — Direct binding accepts missing Registry admission and conflicting profiles, exposing routes before permitted.
- [x] [Review][Patch] High · Revocation report [WorksRegistryServer.cs:157, WorksRegistryServer.cs:310] — Guard catches unconfirmed teardown and reports generic denial, masking incomplete cleanup.
- [x] [Review][Patch] High · Stream integrity [WorksRegistryServer.cs:255] — A correct address alone admits pages with inconsistent cursors and event counts into evidence.
- [x] [Review][Patch] High · Advisory archive [SubmitCommandHandler.cs:647] — Advisory failure leaves a dispatched submission advertising a poll that cannot be authorized.
- [x] [Review][Patch] High · Stale ownership [DaprCommandArchiveStore.cs:42] — An ordinary write can replace the payload under an unexpired receipt. The unrelated command is read before denial.
- [x] [Review][Patch] High · Restart readiness [WorksRegistryServer.cs:162] — A failed readiness check leaves the new realm available for a later login without another completed transition.
- [x] [Review][Patch] High · Retired inode [WorksRegistryCredentialFile.cs:65] — The previous inode may survive rotation via a link created after the last check and disposal loses the evidence.
- [x] [Review][Patch] Medium · Readiness [WorksRegistryServer.cs:75] — Binding returns before login and a host has no bounded way to synchronize requests. Early traffic clears pending login.
- [x] [Review][Patch] Medium · Pending browser [WorksRegistryBrowserLogin.cs:52] — An abandoned login leaves the old cookie binding across restart. New login cannot start.
- [x] [Review][Patch] Medium · Route overlap [WorksRegistryBrowserLogin.cs:31] — Trailing slash aliases can make the two POST routes ambiguous.
- [x] [Review][Patch] Medium · Interactive timeout [WorksRegistryServer.cs:169] — A slow exchange outlasts the login timer while the operation timer is active, losing timeout diagnosis.
- [x] [Review][Patch] Medium · Read consistency [DaprCommandArchiveStore.cs:88] — Default consistency can return an earlier payload after the strong ownership lookup, breaking immediate polls.
- [x] [Review][Patch] Medium · HTTP integration [WorksRegistryServerTests.Gateway.cs:72] — Manual controller calls bypass routing and body binding and reuse authentication for several submissions.
- [x] [Review][Patch] Medium · CI selection [tuple-ci.yml:287] — The existing Identity class filter excludes the complete server test suite.
- [x] [Review][Patch] Medium · Active restart coverage [WorksRegistryServerTests.cs:143] — Prior refusal already cleared the session, hiding stale refresh reuse during successful transition.
- [x] [Review][Patch] Medium · Actor registration coverage [WorksRegistryStartupTests.cs:35] — Startup tests omit UI enablement and explicit disablement. A registration regression could be missed.
- [x] [Review][Patch] Medium · Lifetime coverage [WorksRegistryServerTests.cs:52] — All valid signatures use the allowed duration. Overlong access could escape detection.
- [x] [Review][Patch] Medium · Shape coverage [WorksRegistryServerTests.Gateway.cs:135] — Polling previously admitted a matching archive without a negative parented payload case to prove shape enforcement.
- [x] [Review][Patch] Medium · Execution ID coverage [WorksRegistryServerTests.cs:132] — The unkeyed matching fixture cannot detect wrong keyed polling or unkeyed mismatches.
- [x] [Review][Patch] Low · Stale report [story-plan.md:133] — Only the previous selection and counts are reported. The new tests and review need an updated record.

#### Rejected

None.

#### Final offline remediation and verification

All 20 offline patches are addressed. On 2026-12-20 the contributor approved
all four choices in [proposal 1](../../../../../docs/implementation/story-13-1-operator-decision.md)
for preparation only. The four operational checks above remain open until
protected authorization and live evidence exist.
See the [readiness plan](../../../../../docs/implementation/story-13-1-readiness.md)
for full source identities, guard hashes, missing providers and the order of
qualification. The earlier reports describe prior revisions.

- EventStore `4d5a30f2` binds a payload-free receipt to a unique version, retires ownership on ordinary replacement in the dedicated store and checks the receipt again before status. An accepted command without verified correspondence advertises no poll or retry.
- Works `a1c880c9` checks the permitted domain, target and action before archive payload lookup. Works retains responsibility for public command shapes.
- Platform `368aeb7a` isolates opt-in, binds the browser callback, waits for login on each start and verifies session, renewal, teardown, file rotation and response integrity. The joined cases include in-memory ASP.NET routing, bearer authentication, body binding, polling and both stream domains. The Linux tuple workflow now selects the server class.

| Linux offline check | Passed |
| --- | ---: |
| EventStore server, 21 classes | 442 |
| Identity with joined gateway | 70 |
| Works policy | 12 |
| Works harness helpers | 103 |
| Realm generation and selection | 90 |
| Access and restart | 24 |
| Registry actor startup | 5 |
| Host verifier, snapshot and retention | 142 |
| Registry verifier | 15 |
| **Distinct tests** | **903** |

The 68 package-mode Identity tests also passed and are counted once in the
joined run. No skips. Release used SDK 11.0.100. The generated source binding
built EventStoreHost with all three components, zero errors and zero warnings.
Some test builds still report existing Aspire deprecations. Platform pins
matched and the inert standalone check exited 1 without creating evidence.
These checks used simulated session and storage decisions and no live listener.
No provider, package adoption, exact-source CI, real login, persisted effect
or verified operator cleanup is established. Story 13.1 remains open,
Story 13.2 and Step 5b remain on hold.

#### 2026-12-20 · Approved offline preparation

Platform `963bdfda` adds separate confidential and gateway authority views,
direct-session introspection, proactive renewal, TLS and Origin checks and
independently verified cleanup callbacks. The [adapter instructions](../../../../../docs/implementation/story-13-1-readiness.md#adapter-integration)
record 408 distinct passing checks for this change and the remaining work.
Works and EventStore remain at the reviewed engineering commits. The
protected service, authenticated channel, live infrastructure and operational
evidence remain outstanding. Preparation confers no execution authority.
