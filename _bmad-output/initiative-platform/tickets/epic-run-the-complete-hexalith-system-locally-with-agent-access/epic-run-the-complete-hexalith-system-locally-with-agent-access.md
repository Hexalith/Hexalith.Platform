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

### Candidate qualification

- Decision: 2026-12-27. The sole owner authorized planning a dedicated path under the unchanged [candidate policy v1](../../../../docs/contracts/candidate-and-attachment-policy-v1.md) and [test environment v1](../../../../docs/contracts/test-environment-v1.md). Keep [Story 3.9](tickets/story-prove-candidate-artifact-identity-in-ci-evidence-result.md) blocked. Retain the Builds 6.25.0 adoption at `4abb324547789db4f304f0a56fda67b3f90f1866` and Platform CI on `f311290218fb7758b4c37e293f2c0b99165e7077`. All 544 required tests passed with no skips. All three profiles reported `candidateAcceptance=false`. Neither the newer Builds main `29b3dcba` nor the current Platform checkout inherits that proof.
- Decision: 2026-12-27. Separate selection from implementation because Memories needs a new package entry, compatible declaration, library boundaries and genuine McpCli loads. Only one owner advances. Exclude Parties and Projects as candidates. Preserve EventStore’s hosted `platform-package` diagnostics as `baseline-only`. No new candidate path through those diagnostics.
- Decision: 2026-12-27. Use one ordered sequence. Each step consumes the preceding output. Shared Builds gate code and protected evidence must agree before enrollment. Keep Stories 3.6–3.8, 3.10 and 3.11 independent. Story 3.12 retains the all-module and lifecycle evidence scope. A single candidate cannot satisfy it.
- Decision: 2026-12-27. Apply R16 ([AR-47](../../archive-v6/epics.md#L535-L541)) to selection, execution and validation of the generic client. Preserve frozen module-specific surfaces outside Platform. No legacy retirement or eligibility expansion here.

The [Builds selection contract](../../../../references/Hexalith.Builds/README.md#authenticated-candidate-selection-policy-v1) still matches the candidate implementation on Builds main `29b3dcba9735912b0e321dc5b2287313eb6d490e` (6.25.1) at review. The changes from 6.25.0 affect package declarations and audit data. The issuer already exists. The consumer proof still points to the ordinary domain workflow, the writers leave suite and tool proof unavailable, and final validation still refuses unauthenticated qualifications. Build on the existing Release producer and load observer.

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

1. **Approve the delivery boundary.** Resolve CiCd’s planned legacy issuer deletion with Builds under [AD-10 and AD-20](../../../../references/Hexalith.CiCd/_bmad-output/initiative-cicd/architecture-cicd-2026-11-07/architecture-cicd-2026-11-07.md). Confirm the managed caller, supported release reference and independent trust configuration. Establish exact tool qualification before live use.
2. **Configure the new environment before enabling the caller.** In Settings → Environments, create `candidate-policy`. Require `@jpiquot` as reviewer. Leave **Prevent self-review** off for this new environment and disable **Allow administrators to bypass configured protection rules**. Use selected deployment branches, initially `main` only for release dispatch. A future PR lane must explicitly admit `refs/pull/*/merge` and enforce exact-pair verification and a blocking check at merge. Preserve existing rules elsewhere. If stronger review requirements apply, stop for a distinct eligible reviewer. [GitHub setup](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments) and [deployment ref rules](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments#deployment-branches-and-tags)
3. **Check Actions access.** Allow the approved reusable workflows and pinned actions. Grant only the [dedicated job permissions](tickets/story-authenticate-the-issuer-and-opt-in-candidate-workflow.md#invariants--boundaries). Confirm the read-only workflow identity can inspect [environment protection](https://docs.github.com/en/rest/deployments/environments#get-an-environment), [approval history](https://docs.github.com/en/rest/actions/workflow-runs#get-the-review-history-for-a-workflow-run), source and attempt jobs. No personal token, publication permission, staging or production credential belongs in this environment.
4. **Authorize a real decision and review it.** At the live step, select the exact intended main revision through existing release authority. Use **Review deployments → Approve and deploy** only after matching the waiting issuer to that decision. Never bypass it. Require verifiable approval for the issuing attempt, including retries. If attribution is unclear, the run cannot qualify. [GitHub deployment review](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/review-deployments)
5. **Keep the gates separate.** Human review permits issuance only. It supplies none of the tool, suite, producer, runtime or cleanup proof. It grants no PR review, merge, publication or staging authority. No settings change, publication, CI rerun or live dispatch is requested during this replan.

### First implementation prompt

```text
$bmad-agent-dev Implement only Platform Story 3.13, “Select a candidate consumer and design its package suite.” Stay on main. Read the ticket, Story 3.9’s blocked result, both v1 contracts and current Builds and Memories sources against Platform’s pins. Evaluate Hexalith.Memories first. Deliver the eligibility decision, package suite design, required test IDs, artifact-to-process matrix and reproducible offline checks. Record any blocker. Preserve Builds 6.25.0 and all policy restrictions. Exclude Parties and Projects. Keep EventStore diagnostics baseline-only. No enrollment, settings or pin changes, push, publication or CI dispatch. Keep Story 3.9 blocked.
```
