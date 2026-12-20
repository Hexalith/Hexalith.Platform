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
