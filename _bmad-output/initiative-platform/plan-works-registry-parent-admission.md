---
title: Qualify Works parent admission and fenced child creation
type: feature
ticket: ''
created: '2026-12-18'
status: in-progress
baseline_revision: 'fa4daf9260dec90721a64889d56fa4e27bee9a60'
route: full
route_source: auto
risk: high
review: ''
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context:
  - docs/works-host-parity.md
  - docs/contracts/candidate-and-attachment-policy-v1.md
  - eng/tuple-source-preparation.md
  - docs/package-catalog-qualification.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

The Works Registry needs a trusted path from a committed child request to a parent admission and a single fenced creation. The reported Builds mismatch predates the current release. Requalify that release, add an exact grant and compose the Works evidence reader in the remote EventStore actor host.

Success requires published SDK preparation and hosted evidence on one candidate showing the intended parent admitted, one child created and the original receipt replayed after attachment and restart.

## Boundaries & Constraints

**Always** preserve the single-writer restriction, production preview refusal, existing grants and tenant isolation. Keep domain decisions in Works and receipt enforcement in EventStore.

**Never** change shared sibling checkouts, downgrade Builds, hand-edit generated files, use a test startup or fixture as deployment evidence, or claim hosted acceptance from a local run.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected behavior | Failure handling |
|---|---|---|---|---|
| A1 | Parent admission | Attested works, Registry ordinal zero, committed ChildRequested | ChildAdmitted on the requested same-tenant parent | Refuse unverifiable source |
| A2 | Misaddressed admission | Wrong workload, purpose, tenant, domain, command or another parent | No parent head advances | Deny before mutation |
| C1 | Receipt miss | Current Creating, exact source and six matching fields | One WorkItemCreated and durable receipt | Deny stale or mismatched evidence without appending |
| C2 | Evidence unavailable | Zero or two adapters, unreadable history | Retryable unavailability | No terminal receipt or append |
| C3 | Retry | Exact submission after attachment and restart | Same receipt and stream head | No second dispatch |

</frozen-after-approval>

## Code Map

- `eng/builds-tuple.json`, `.config/dotnet-tools.json`, `hexalith-platform.json` and both package locks select Builds 6.22.0 at `b3f1e2a9c67a0c974a022697707aab8cfb7a3247` with EventStore 7.2.0 at `946688d8e2aa177e9117d54c9eef52fb5dbe836a`.
- `src/Hexalith.Platform.Composition/WorksPreviewModel.cs` projects authority rules but normally selects the sibling gateway. The Platform host runs AddEventStoreServer and MapActorsHandlers. Preserve its hashed project file.
- `references/Hexalith.EventStore/src/Hexalith.EventStore.Server/Commands/TrustedRegistryCreationPolicy.cs` checks cardinality, committed occurrence and creation tuple. The actor reads receipts first.
- `references/Hexalith.Works` lacks the new command and adapter. The local Works changes contain both, but Registry intents are offline and delegation disabled. Require the Works owner to supply a revision with live declarations and matching delegation before hosted proof.

## Tasks & Acceptance

- [ ] `eng/prepare_builds_artifacts.py` and `eng/run_tuple_ci.py` — verify release provenance and current tuple on clean source, then exercise Works published SDK preparation against the same candidate.
- [ ] `src/Hexalith.Platform.Works.Runtime/WorksTrustedEffectPolicy.cs` — append the proposed `works.registry-admit` grant for `works` → `work/AdmitChild`. Check the projected tuple and refusals in `tests/Hexalith.Platform.Works.Tests/{WorksWorkTreePolicyTests,WorksPreviewModelTests}.cs`.
- [ ] `src/Hexalith.Platform.EventStoreHost/Program.cs` and `src/Hexalith.Platform.Composition/{WorksPreviewModel,PlatformEventStoreExtensionBindings}.cs` — select the Platform actor host for this opt-in path and bind exactly one owner RegistryChildCreationEvidenceAdapter. Use declared intent, audit and SDK actor-backed source floor and joint retention. Refuse missing owner inputs without relaxing other hosts.
- [ ] `tests/Hexalith.Platform.Works.Tests/WorksRegistryLiveQualificationTests.cs` and adjacent tests — cover A1–C3 with synthetic tenants, real owner bytes, persisted heads and invocation counts. Keep the existing five fixture scenarios separate.
- [ ] `eng/{verify_works_registry,test_verify_works_registry}.py`, `.github/workflows/works-registry-qualification.yml` and `docs/works-host-parity.md` — verify effective policy, host and package provenance, actual outcomes and run identity. Reject missing or substituted proof.

**Acceptance criteria**

- WHEN the published SDK prepares the candidate, it shall authenticate the recorded Builds release.
- WHEN the hosted lane reports success, it shall retain the effective policy and persisted A1–C3 evidence for that same source.
- WHEN a required Works capability is absent, qualification shall report the missing dependency.

## Implementation Notes

Work exclusively in the approved separate worktree `/home/administrator/projects/hexalith/platform-works-61-integration`, the project root for all paths above. No pushes or remote operations. Before implementation, the current tuple audit, pin verification and the isolated Works published Builds preparation script passed on the baseline. Useful logs go in `../platform-works-61-evidence/`.

## Plan Change Log

2026-12-18 — Resume the same approved Platform handoff in this dedicated feature worktree from a snapshot of the concurrent admission worktree at the same baseline. The other worktrees are active and must stay untouched. Keep the existing work and close gaps. Verify the Works delivery against CiCd builds-version and rendered Works configuration, and test the actual actor host DI including the run-scoped catalog and declared intents. Document the joint owner handoff and any missing live evidence. Reconcile the direct Works and CiCd references with the committed Builds 6.22.0 delivery using local objects. Keep Registry enrollment closed pending confirmed live owner capabilities. Use run-with-temp with outputs in $TMPDIR and save useful logs outside scratch. Local commits on this feature branch are permitted to identify the exact revision for clean-source checks. No pushes. Direct submodule initialization from local copies is already in progress, allow it to finish before checking references. Keep work focused on Platform. For the owner diagnostic, use eng/check-works-registry-owner.sh with --live-diagnostic under run-with-temp. Record failure if the environment prevents hosted evidence.

## Review Triage Log

## Design Notes

Use the existing rule projection. A four-field grant alone cannot establish the exact parent. Require the Works producer to bind the request and original occurrence, and exercise a different valid parent as a negative control. Use an isolated copy of the pending Works code only for development checks. Keep deployment closed pending joint owner confirmation.

## Verification

Run in `run-with-temp` with disposable workspaces and outputs under `$TMPDIR`.

- `python3 -B eng/verify-platform-pins.py` and `python3 -B eng/run_tuple_ci.py --audit-only --suite current --evidence "$TMPDIR/audit"`
- From isolated Works, `python3 -B scripts/prepare-platform-builds.py` and the `WorksSdkProofPreparationTests` Release test.
- `dotnet test --project tests/Hexalith.Platform.Works.Tests/Hexalith.Platform.Works.Tests.csproj -c Release --artifacts-path "$TMPDIR/tests"`
- `(cd eng && python3 -B -m unittest test_verify_works_registry test_verify_works_host test_works_toolchain)`
- Run the Registry workflow against the exact release and inspect the persisted evidence before granting hosted credit.
