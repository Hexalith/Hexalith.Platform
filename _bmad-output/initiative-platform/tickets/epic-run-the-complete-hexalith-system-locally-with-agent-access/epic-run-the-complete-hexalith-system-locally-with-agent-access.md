---
type: "epic"
title: "Run the complete Hexalith system locally with agent access"
parent: "initiative-platform"
covers: ["R1", "R2", "R4", "R12"]
sources: ["_bmad-output/initiative-platform/archive-v6/epics.md", "_bmad-output/initiative-platform/prd-platform-2026-09-27/prd-platform-2026-09-27.md"]
after: ["epic-develop-a-module-against-its-minimum-environment", "epic-test-modules-against-real-services-locally-and-in-ci"]
risk: "medium"
status: "in-progress"
---

# Run the complete Hexalith system locally with agent access

## Description

A developer starts all seven MVP modules together with one command. They run through the Platform-composed `eventstore` host with extension packages, a run-scoped catalog, a local realm generated from the realm contract and the synthetic tenant. The local McpCli CLI and stdio MCP discover and execute agent-eligible operations and refuse everything else. CI candidate evidence proves exactly which artifacts were loaded. The epic closes with the SM-1, SM-2 and SM-3 evidence stories across all seven modules.

## Outcome

The seven-module target and connected McpCli behavior are proven locally. SM-1–3 are evidenced.

## Requirements

- R1 (parent R1; FR-1): Start the complete local environment. A developer can start the MVP module set and its required supporting components through Platform.
- R2 (parent R2; FR-2): Debug the active module checkout. A developer can run and debug a domain module (Tenants, Parties, Folders, Projects) from that module's workspace using Platform and only the components specified by the module configuration. EventStore, Memories, and McpCli must be directly declared in Platform and run and debugged from source in the Platform workspace; this is an enrollment requirement, not a claim that every declaration already exists.
- R3 (parent R4; FR-4): Provision real-service integration tests locally and in CI. A developer or automated CI workflow can provision the configured environment through Platform and execute integration tests against its real services.
- R4 (parent R12; FR-12): Access enabled-module operations in the selected environment. A user can discover and invoke the commands and queries published by enabled modules through McpCli, subject to the user's permissions in the selected environment. In the MVP, McpCli executes only operations that their owning module declares eligible for agent use; operations restricted to a module UI or requiring human confirmation remain available only through that UI.
- R5 (AR-5): (AD-4) *Active-root source identity:
- R6 (AR-6): (Local tool and readiness) the tool provides stable `run`, `down`, `test` and `debug` commands. Startup follows the FR-4 deadline and override rules, and the tool records actual startup duration, readiness and effective deadline.
- R7 (AR-7): (AD-13) *Composed EventStore host:
- R8 (AR-11): (Catalogs) *Routing catalog:
- R9 (AR-12): (AD-5) *CI integration:
- R10 (AR-14): Test environment descriptor and result contract* (Platform-defined, implemented in `hexalith-module`): run and owner identity, expected and loaded artifact identities, candidate revision or baseline-only label, attachment holds and withdrawn outcomes. It precedes fixture migration and any candidate or attachment evidence.
- R11 (AR-16): Enforce the [candidate evidence and attachment policy v1](../../../../docs/contracts/candidate-and-attachment-policy-v1.md) in the runner and descriptor contract. A merge requires the committed result for its exact head/base pair. Each new merge or release decision needs its own run. Attachment holds default to 30 minutes and have a four-hour maximum.
- R12 (AR-25): (AD-6) *Identity realms and admission:
- R13 (AR-26): (AD-14) *Calling surfaces:
- R14 (AR-27): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R15 (AR-46): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R16 (AR-47): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R17 (AR-48): (Connected McpCli owned work) amend McpCli's availability, token, actor, profile-source, source-mapped Contracts manifest and publication contracts. Migrate its test AppHost to the AD-10 descriptor, with no new `Parties.Aspire`. Prove digest compatibility, served eligibility, freshness and token renewal before FR-12 acceptance.
- R18 (AR-50): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R19 (AR-62): First shared versions:* dependencies owned outside Platform that module adoption waits for.

## Constraints

- C1 (parent C4): Platform composes owner capabilities and respects declared owner boundaries.
- C2 (parent C5): Preserve case-specific evidence requirements and distinguish preparation or local checks from acceptance.

## Done when

- The seven-module target and connected McpCli behavior are proven locally. SM-1–3 are evidenced.
- The original epic evidence and acceptance scope in the v6 breakdown are covered, with every required owner prerequisite evidenced.

## Boundaries

- Do not claim acceptance from migration status or a local check.

## References

- parent — [initiative-platform.md](../../initiative-platform.md)
- v6 breakdown — [epics.md](../../archive-v6/epics.md)
- retained evidence — [3-2](../../../implementation-artifacts/evidence/3-2)
- retained evidence — [3-3](../../../implementation-artifacts/evidence/3-3)
- retained evidence — [story-3-6](../../../implementation-artifacts/evidence/story-3-6)

## Notes

- Waits on epic-develop-a-module-against-its-minimum-environment because Use the minimum composition and source mapping.
- Waits on epic-test-modules-against-real-services-locally-and-in-ci because Use the run-owned lifecycle and published candidate-and-attachment policy.
- Decision: 2026-12-26. Returned Stories 3.7 and 3.8 from review to `in-progress`: Slice 1 landed in `Hexalith.McpCli` `v6.0.4`, while Slices 2–3 (PKCE/keyring token source, EventStore actor/surface attestation, and live 7-module proofs waiting on Story 3.6) remain open in `deferred-work.md`.

### Recovery order for all seven modules

- Decision: 2026-12-31. The blocked results below change sequencing under R1–R19. Keep 3.1–3.5 done, 3.6–3.8 in progress and 3.13–3.17 in review. Pause dependent retries until their inputs exist. Preserve every plan, receipt and failed attempt. No scope, policy, architecture, pin, release, environment or CI change is authorized by this replan.
- Decision: 2026-12-31. First reconcile the published executor with the committed catalog and released EventStore declarations. Separate the read-only comparison from approved adoption. The [version procedure](../../../../eng/tuple-source-preparation.md) from 2.14 and [domain kit](../../../../docs/domain-module-enrollment.md) from 1.13 already exist. Reuse 2.2, 2.4, 2.8–2.12 for descriptors, provisioning, fixtures, CI and lifecycle. The reference acceptance of Epic 2 grants no current result.
- Decision: 2026-12-31. Use the reference gateway first, then the two independent technical consumers. The complete start needs the McpCli package restore. The protected suite needs the Tenants task as well as the Memories and McpCli inputs. Tenants needs Memories. Parties and Folders can proceed independently once Tenants works. Projects consumes both. Each story owns its repository changes. Serialize shared Platform registration, Builds or CiCd changes through their owners and recheck all affected rows after any input change. Keep the three success measures independent. The legacy 3.1–3.8 plans lack some literal requirement IDs. Use the existing coverage in the breakdown for navigation and preserve the original plans.
- Decision: 2026-12-31. Run the lifecycle campaign as soon as Parties is ready. Reconcile the inactive Memories definition independently of the hosted campaign. Both feed executor qualification. The freeze precedes any candidate-capable release. Repeat the affected alignment, adoption and lifecycle checks for the **actual** executor before signing. Keep the single-consumer limit from December 27.

#### Evidence at the stop

| Dated record | Finding | Resume condition |
| --- | --- | --- |
| [3.10 · complete startup](tickets/story-record-sm-1-evidence-for-the-complete-local-environment-result.md) on `a8d8eb10` | `HXR027` after 600.35 s with 15 unready resources, no tenant task proof, empty source client catalog. Package `HXR020/NU1109`. | 3.6 owns writer cutover and simultaneous readiness. 3.7 owns discovery and 3.8 owns execution. Re-run [SM-1](../../../../evidence/story-3-10-platform/2026-12-27/README.md) only after all three. |
| [3.11 · active source](tickets/story-record-sm-2-evidence-across-every-workspace-result.md) on `1f67b050` | Five isolated breakpoint/edit pairs, none for Tenants or Parties. Zero ready minima. | After the owner rows below, repeat [SM-2](../../../../evidence/story-3-11-platform/2026-12-31/README.md) in each ready workspace, including the final integrated tuple and reachable sources (F5). |
| 3.12 · runner evidence on `39bd1513` | Five roots, 66 direct references. Four failed adoptions, three valid technical declarations. Zero of ten declared profiles passed. Three owners lacked suites. | Require all seven owner records, current lifecycle and 3.9. Keep an individual missing result open even when every prerequisite ticket is done. |
| [3.18 · live decision](tickets/story-enroll-one-consumer-and-prove-a-live-candidate-decision-result.md) and [3.9 · candidate identity](tickets/story-prove-candidate-artifact-identity-in-ci-evidence-result.md) | No protected live verdict. 544 historical passes and three `candidateAcceptance=false` results at `f3112902` cover only those inputs. | After 3.30, resume 3.18 for one authorized Memories decision. Reconcile 3.9 separately. No other module inherits it. |

The local 3.12 result is `tickets/story-record-sm-3-evidence-across-every-mvp-module-result.md`. Its uncommitted evidence lives in `evidence/story-3-12-platform/2026-12-31/`. Preserve `README.md`, `observations.json` and `verify.py` together. The following rechecks consistency with local Git objects from Platform and the four sibling roots. Missing evidence is a gap. Never reconstruct a passing receipt.

```bash
run-with-temp python3 -B evidence/story-3-12-platform/2026-12-31/verify.py
```

Six exact-ID cleanups were locally empty. Three retained startup failures remained failed and baseline-only after cleanup. Two Parties preparations stopped at `HXW009` before any lifecycle row. Of six ordinary push runs only EventStore passed, every finalizer was skipped and Projects had no exact-head run. Ten archive digest checks yielded no candidate receipt. Refresh owner heads at pickup. The recorded Tenants root, for example, already moved after collection.

#### Build order and owners

| Story | Accountable repositories | Input and output |
| --- | --- | --- |
| [3.19 · compatibility](tickets/story-check-builds-and-eventstore-compatibility-before-changing-pins.md) | Hexalith.Platform with Builds and EventStore | Compare released sources without moving pins. Supply a reproducible decision or a named stop. |
| [3.20 · aligned release set](tickets/story-align-platform-with-released-builds-and-eventstore-packages.md) | Hexalith.Platform, Builds, EventStore, CiCd | After approval, resolve the source and package mismatches and hand off one verified revision. |
| [3.21 · EventStore](tickets/story-run-eventstore-checks-from-the-direct-platform-workspace.md) | Hexalith.EventStore + Platform | **Open** · `23bcf15b` in Platform. Correct direct-only isolated tests and both gateway profiles. |
| [3.22 · Memories](tickets/story-run-memories-retention-with-the-declared-secure-binding.md) | Hexalith.Memories + Platform | **Open** · `29f3715e` in Platform. Dapr fixture, bound read and ordinary package checks. Reserve the private profile for 3.18. |
| [3.23 · McpCli](tickets/story-move-mcpcli-integration-tests-to-the-runner-descriptor.md) | Hexalith.McpCli + Builds | **Open** · `7409a8b5` in Platform. Replace test AppHost ownership with descriptors and fix Linux conformance. |
| [3.24 · Tenants](tickets/story-run-tenants-with-memories-and-the-synthetic-tenant.md) | Hexalith.Tenants + CiCd | **Open** · `50463663`. Supply the missing CLI, dependency and suites. Restore the gateway hook. |
| [3.25 · Parties](tickets/story-restore-the-parties-reference-runner-and-attached-profiles.md) | Hexalith.Parties + Builds | **Open** · `eb242e26`. Match the producer and diagnose `HXT007` across four profiles. |
| [3.26 · Folders](tickets/story-run-the-folders-domain-and-workers-through-declared-suites.md) | Hexalith.Folders + CiCd | **Open** · `f7237679`. Exercise the secure binding, parity generator and new suites. |
| [3.27 · Projects](tickets/story-run-projects-durable-checks-with-a-sealed-native-build.md) | Hexalith.Projects + Platform + CiCd | **Open** · `72e01186`. Reuse CiCd 1.323 → 1.18 for native preparation and migration. |
| [3.28 · lifecycle](tickets/story-verify-the-current-parties-lifecycle-and-hosted-cleanup.md) | Hexalith.Platform + Parties + Builds + CiCd | Replay 2.10 on the released reference, then retain hosted cleanup across outcomes. |
| [3.29 · inactive definition](tickets/story-freeze-the-inactive-memories-candidate-definition.md) | Hexalith.Builds + Memories + Platform + CiCd | Reconcile 3.13–3.17 against current inputs before freezing one consumer. |
| [3.30 · executor](tickets/story-qualify-and-deliver-the-exact-candidate-executor.md) | Hexalith.Builds + Platform | Qualify the final delivered executor. Supply verified public inputs for 3.18. |

#### Verifying an owner row

These checks bind 3.21–3.27 and the 3.12 rerun. Use a fresh Linux `run-with-temp bash` session per probe with Docker, jq, the selected SDK, exact Aspire and verified isolated `HEXALITH_DAPR_HOME`. Use disposable detached clones beneath `$TMPDIR` from local objects with preserved origins, release tags and only the mode-160000 direct references at their recorded SHAs. Never initialize their children. Use the procedure in the recorded SM-3 README under Reproduction. For authenticated GitHub HTTPS operations follow the profile check below and use `gh auth git-credential` with that same command-local environment. For technical owners start in the Platform clone. For each domain start in that owner's clone. Use separate clean copies for isolated tests and runner work if outputs would affect source checks.

```bash
set -uo pipefail
export XDG_DATA_HOME="$TMPDIR/data" XDG_STATE_HOME="$TMPDIR/state" XDG_CACHE_HOME="$TMPDIR/cache"
export DOTNET_PROCESSOR_COUNT=4 MSBUILDDISABLENODEREUSE=1 UseSharedCompilation=false
owner_workspace() {
  owner=$1
  root=.
  adoption=(--adoption)
  case "$owner" in
    EventStore|Memories|McpCli) root="references/Hexalith.$owner"; adoption=() ;;
  esac
  m="$root/module/hexalith.module-manifest.v2.json"
  p="Hexalith.$owner.Contracts.Tests"
  if [[ $owner == McpCli ]]; then p=Hexalith.McpCli.Abstractions.Tests; fi
  git rev-parse HEAD || return
  git ls-tree HEAD:references || return
  git -C "$root" rev-parse HEAD
}
module_cli() { dotnet tool run hexalith-module -- "$@"; }
isolated_project() { (cd "$root" && dotnet test --project "tests/$p/$p.csproj" -c Release); }
validate_owner() {
  dotnet tool restore || return
  module_cli --version || return
  for format in human json; do
    module_cli validate --manifest "$m" "${adoption[@]}" --output "$format" || return
  done
}
run_profile() { module_cli test --manifest "$m" --mode "$1" --profile "$2" --output json "${@:3}"; }
declared_pair() {
  local mode profile
  for mode in source package; do
    profile=$(jq -er --arg mode "$mode" '[.modules[].tests[] | select(.mode==$mode) | .name] | if length==1 then .[0] else error("expected one profile per mode") end' "$m") || return
    run_profile "$mode" "$profile" || return
  done
}
```

1. Run the story commands one at a time in this shell. Check each exit code. On an unexpected failure save the status, stop further probes, complete step 4 and return the original failure. The isolated project is the recorded regression probe. Run the owner's **full** required isolated inventory without Platform before integration both locally and in CI. Retain the names and per-test reports. A failure, missing test or required skip stops progression. The generator build in Folders precedes its isolated tests.
2. For domains apply the enrollment kit, resolve all reported fields including tool pin, dependency selectors and Dapr subscriptions, and review `module/platform-handoff.md` with both owners. Verify direct Platform release, executable, route, task, configuration, ACL and image bindings. Keep the handoff pending until observed. Technical tests use direct manifests under Platform. CI owners use the same validated mapping and the managed CiCd caller. A standalone AppHost, static validation or ordinary CI stage cannot substitute.
3. For each minimum also run `module_cli run --manifest "$m" --mode source --output json`. Compare the selected resource set with the actual declaration closure. Require HTTP `/ready`, task results including `create-synthetic-tenant` wherever Tenants occurs, a unique run, isolated stores, measured loads, actual startup duration, effective deadline (600 s by default), justified override if any, separate execution timings and diagnostics. Stop that run before the next probe. Each test requires its own v1 descriptor, terminal result and nonempty passing required IDs against real services. Run ordinary package suites in blocking disposable Linux CI after the isolated tier. Dedicated candidate profiles require their own protected jobs. Keep all ordinary results baseline-only.
4. On success or failure, inspect `module_cli list --output json`. Before leaving the wrapper capture the first outcome, inspect retention and run `module_cli down --run-id "$OWNED_RUN_ID" --output json` for each remaining verified owner from this probe. List again. Require empty verified inventory, no discovery failures, unchanged peers and no overwritten outcome. Wait for child work. Retain redacted evidence outside scratch per exact root, direct SHAs, catalog, tool digest, run/attempt/job and profile. Never retain credentials. If a probe aborts, perform this cleanup in the still-live session before retrying.
5. For existing CI observations use the exact committed owner SHA and repository suffix in `OWNER`. Verify the associated Platform and Builds SHAs separately. For any authorized GitHub read use the standing profile only. No dispatch follows from inspection.

```bash
profile_read() { env -u GH_TOKEN -u GITHUB_TOKEN GH_CONFIG_DIR="$HOME/.config/gh" gh api "$@"; }
test "$(profile_read user --jq .login)" = jpiquot || exit 1
repo="repos/Hexalith/Hexalith.$OWNER"
profile_read "$repo/actions/runs?head_sha=$SHA&per_page=100"
# Select the matching workflow and latest attempt from that response.
profile_read "$repo/actions/runs/$RUN/attempts/$ATTEMPT/jobs?per_page=100"
profile_read "$repo/actions/runs/$RUN/artifacts?per_page=100"
```

Verify original reports, attempt identity, digests and finalizer receipts. Separately for **each** row, 3.12 requires authorized exact-source candidate evidence under v1 including the three tool records, independent expected and measured loads and substitution refusals. The [job-only commands](tickets/story-enroll-one-consumer-and-prove-a-live-candidate-decision.md#live-commands) apply only to an approved enrollment. Keep Parties and Projects excluded, and EventStore hosted `platform-package` baseline-only. Record these as unresolved eligibility limits. Any new path or additional consumer needs a separate owner decision. Do not copy Memories evidence, relax a refusal or infer acceptance from the lack of a path.

#### Resuming existing work

- **3.6 · Platform and EventStore** use the aligned tool, secure Memories binding and 3.23 package restore. Reproduce the complete selector in [both modes](../../../../evidence/story-3-10-platform/2026-12-27/README.md#reproduction). Trace exited Parties, Projects and Tenants processes through writer observations, route health and tenant startup. Require simultaneous readiness under the original clock and verified teardown including networks.
- **3.7–3.8 · McpCli, EventStore and Platform** finish source-mapped Contracts including Folders, PKCE/keyring renewal, served digests and actor/surface verification. Use one run-scoped client. For 3.10 repeat [the named probes](../../../../evidence/story-3-10-platform/2026-12-27/README.md#source-catalog-and-invocation-boundary) with valid setup, tenant, envelope and Folders task/idempotency inputs. Require expected commands and queries where declared through CLI and stdio MCP. Demonstrate ineligible, disabled, mismatched and unauthorized denials at the intended boundary. `catalog_empty` proves none.
- **3.11 · Platform with each owner** run `module_cli debug --manifest "$m"` using the same workspace selection. In a ready composition record the actual loaded checkout and PDB, breakpoint, reversible edit, observable runtime change and restoration for each owner. Capture mappings while processes live. Retain owner review and exact teardown.
- **3.12 · Platform** maintain a new dated seven-row matrix alongside the fixed snapshot. Require all checks above and the nine current scenarios after every lifecycle change. Reconcile each owner's local and CI receipts including attachment safety and cleanup. The [success measures](../../success-measures.md) require zero SM-C4 violations and visible SM-C5 timings. Keep any missing, stale or failed row open.

### First implementation prompt

```text
$bmad-agent-dev BUILD only Platform Story 3.19, “Check Builds and EventStore compatibility before changing pins”, in this session. Read the Epic 3 ticket, the blocked results for 3.9–3.12 and 3.18, and evidence/story-3-12-platform/2026-12-31/{README.md,observations.json,verify.py}. Reproduce the recorded drift, compare current committed inputs in disposable run-with-temp workspaces, and deliver the read-only compatibility report, repeatable checks, negative controls and exact recommendation or named blocker for 3.20. Preserve all existing changes and evidence. Do not change pins, gitlinks, locks, settings or owner repositories, publish, push, dispatch CI or start another story. Keep all seven modules and the blocked evidence stories open.
```

### Candidate qualification

- Decision: 2026-12-27. The sole owner authorized planning a dedicated path under the unchanged [candidate policy v1](../../../../docs/contracts/candidate-and-attachment-policy-v1.md) and [test environment v1](../../../../docs/contracts/test-environment-v1.md). Keep [Story 3.9](tickets/story-prove-candidate-artifact-identity-in-ci-evidence-result.md) blocked. Retain the Builds 6.25.0 adoption at `4abb324547789db4f304f0a56fda67b3f90f1866` and Platform CI on `f311290218fb7758b4c37e293f2c0b99165e7077`. All 544 required tests passed with no skips. All three profiles reported `candidateAcceptance=false`. Neither the newer Builds main `29b3dcba` nor the current Platform checkout inherits that proof.
- Decision: 2026-12-27. Separate selection from implementation because Memories needs a new package entry, compatible declaration, library boundaries and genuine McpCli loads. Only one owner advances. Exclude Parties and Projects as candidates. Preserve EventStore’s hosted `platform-package` diagnostics as `baseline-only`. No new candidate path through those diagnostics.
- Decision: 2026-12-27. Use one ordered sequence. Each step consumes the preceding output. Shared Builds gate code and protected evidence must agree before enrollment. Keep Stories 3.6–3.8, 3.10 and 3.11 independent. Story 3.12 retains the all-module and lifecycle evidence scope. A single candidate cannot satisfy it.
- Decision: 2026-12-27. Apply R16 ([AR-47](../../archive-v6/epics.md#L535-L541)) to selection, execution and validation of the generic client. Preserve frozen module-specific surfaces outside Platform. No legacy retirement or eligibility expansion here.

Historical review on 2026-12-27. The [Builds selection contract](../../../../references/Hexalith.Builds/README.md#authenticated-candidate-selection-policy-v1) matched the candidate implementation on Builds main `29b3dcba9735912b0e321dc5b2287313eb6d490e` (6.25.1) at review. The changes from 6.25.0 affect package declarations and audit data. The issuer already exists. The consumer proof still points to the ordinary domain workflow, the writers leave suite and tool proof unavailable, and final validation still refuses unauthenticated qualifications. Build on the existing Release producer and load observer.

All six stories retain the entire policy, including same-job CI attachment only, immutable holds (1,800 seconds by default, 1–14,400 whole seconds), separate startup and execution deadlines, withdrawal before cleanup and immutable first outcomes. The dedicated path uses a fresh owner. Local, source, baseline, cancelled, withdrawn, incomplete and reused evidence can never qualify. Leave unsupported bindings explicitly unavailable. No v1 schema or policy change is authorized.

| Order | Output needed by the next story | Acceptance check |
| --- | --- | --- |
| [3.13 · Select a consumer](tickets/story-select-a-candidate-consumer-and-design-its-package-suite.md) | Memories-first eligibility decision, dedicated suite, required IDs and load matrix | Replay the decision and refuse incomplete designs. |
| [3.14 · Implement the suite](tickets/story-run-the-dedicated-suite-through-one-candidate-mapping.md) | Working owner entry with one Release mapping | Observe the real flow, refusal and required processes under isolated test conditions. |
| [3.15 · Protect issuance](tickets/story-authenticate-the-issuer-and-opt-in-candidate-workflow.md) | Builds issuer, separate opt-in consumer, CiCd caller template | Authenticate exact PR and release fixtures. Refuse stale approval and source drift. |
| [3.16 · Qualify the executor](tickets/story-authenticate-all-three-qualifications-of-the-executing-tool.md) | Three independent tool record producers and verifier | Replace any authority or binary and observe refusal. |
| [3.17 · Verify tests and artifacts](tickets/story-verify-required-tests-and-measured-candidate-artifacts.md) | Trusted capture and full validation | Detect a substituted result even when both submitted documents agree. |
| [3.18 · Enroll and run](tickets/story-enroll-one-consumer-and-prove-a-live-candidate-decision.md) | Authorized hosted decision and retained audit record | Validate while pending, then verify workflow success and cleanup. |
| [3.9 · Prove candidate identity](tickets/story-prove-candidate-artifact-identity-in-ci-evidence-result.md) | Dated reconciliation of the original criteria | Close only on verified live evidence for R3, R5 and R9. |

**Closure belongs to Story 3.9.** Only after [the live receipt](tickets/story-enroll-one-consumer-and-prove-a-live-candidate-decision.md#closure-receipt) passes, append a dated reconciliation to the existing result. Check R3 against real services and passing required IDs, R5 against the complete expected and loaded identity matrix and named substitutions, and R9 against current decision authority, no reuse and baseline rejection. Preserve the historical adoption and failed attempts. Leave 3.9 blocked on any missing or superseded proof. Completion confers no all-module, release or staging acceptance.

### GitHub settings and human actions

**A sole contributor can approve this new environment under v1.** The [Story 3.1 decision](tickets/story-apply-the-candidate-selection-policy-to-the-runner-contract-plan.md#L210) requires authenticated approval and expressly permits the initiator to review. GitHub accepts a single required reviewer on these public repositories. Its optional self-review prohibition would block an initiator who is also the only reviewer. [GitHub environment rules](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments#required-reviewers)

Read-only check on 2026-12-27 as `jpiquot` found public Builds, Memories and Platform repositories with Actions enabled and no `candidate-policy` environment. No setting changed. The new environment belongs to the **calling repository**, provisionally [Hexalith.Memories](https://github.com/Hexalith/Hexalith.Memories/settings/environments). The reusable workflow uses the [caller’s GitHub context](https://docs.github.com/en/actions/reference/workflows-and-actions/reusing-workflow-configurations#github-context). Repeat the check at enrollment.

1. **Approve the delivery boundary.** Verify the approved [CiCd AD-20 exception](../../../../references/Hexalith.CiCd/docs/candidate-policy.md) from 3.15 retaining HXP301 and the governed workflows under [AD-10 and AD-20](../../../../references/Hexalith.CiCd/_bmad-output/initiative-cicd/architecture-cicd-2026-11-07/architecture-cicd-2026-11-07.md). Confirm the managed caller, supported release reference and independent trust configuration. Establish exact tool qualification before live use.
2. **Configure the new environment before enabling the caller.** In Settings → Environments, create `candidate-policy`. Require `@jpiquot` as reviewer. Leave **Prevent self-review** off for this new environment and disable **Allow administrators to bypass configured protection rules**. Use selected deployment branches, initially `main` only for release dispatch. A future PR lane must explicitly admit `refs/pull/*/merge` and enforce exact-pair verification and a blocking check at merge. Preserve existing rules elsewhere. If stronger review requirements apply, stop for a distinct eligible reviewer. [GitHub setup](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments) and [deployment ref rules](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments#deployment-branches-and-tags)
3. **Check Actions access.** Allow the approved reusable workflows and pinned actions. Grant only the [dedicated job permissions](tickets/story-authenticate-the-issuer-and-opt-in-candidate-workflow.md#invariants--boundaries). Confirm the read-only workflow identity can inspect [environment protection](https://docs.github.com/en/rest/deployments/environments#get-an-environment), [approval history](https://docs.github.com/en/rest/actions/workflow-runs#get-the-review-history-for-a-workflow-run), source and attempt jobs. No personal token, publication permission, staging or production credential belongs in this environment.
4. **Authorize a real decision and review it.** At the live step, select the exact intended main revision through existing release authority. Use **Review deployments → Approve and deploy** only after matching the waiting issuer to that decision. Never bypass it. Require verifiable approval for the issuing attempt, including retries. If attribution is unclear, the run cannot qualify. [GitHub deployment review](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/review-deployments)
5. **Keep the gates separate.** Human review permits issuance only. It supplies none of the tool, suite, producer, runtime or cleanup proof. It grants no PR review, merge, publication or staging authority. No settings change, publication, CI rerun or live dispatch is requested during this replan.
