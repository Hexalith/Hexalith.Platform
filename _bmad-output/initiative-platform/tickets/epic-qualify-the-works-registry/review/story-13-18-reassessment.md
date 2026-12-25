# Story 13.18 reassessment worksheet

**Pending and unsigned.** This is preparation for a protected review. The [existing 13.18 finding](../tickets/story-qualify-works-package-inputs-independently-of-the-race-result.md) remains in force. No decision has been recorded or sent. `qualifying=false`, `publication=withheld`, `allowedActions=[]`.

| Protected field | State |
| --- | --- |
| Review UTC and reviewer reference | Missing. The independent reviewer records these only after checking the protected register. |
| Common reserved run, policy request digest and selection digest | Pending. A digest of offline inputs can identify the material for review. It cannot bind an unknown protected principal, run, scope or owner revision. |
| Decision references, validity and revocation | No protected role records supplied. No assumptions about the identity or authority of a contributor. |
| Works 1B | **WITHHELD**. Identify the applicable scope under the 17 November publication rule. If full parity applies, stop. The held race cannot be used to resolve this. |
| Builds 2B | **WITHHELD**. Bind the enforcing source and release plan, custodians, switch, trusted issuers, immutable transport and single-use creation. |
| CiCd 3B | **WITHHELD**. Bind the renderer, complete proposed delivery, protected controller, seven consistent pins, trigger policy, operators and rollback. |

## Evidence to reconsider

| Evidence | Reviewer test |
| --- | --- |
| [13.19 resolver](../tickets/story-gate-both-works-release-paths-in-builds-result.md) and [13.24 enforcement](../tickets/story-enforce-create-only-works-releases-with-artifact-reuse-result.md) | Confirm creation is the only eligible operation. Refuse all current and historical draft resumptions. Recheck after every wait and before transfer. No local recording sink grants authority. |
| [13.20 product staging](../tickets/story-stage-the-immutable-works-product-for-package-checks-result.md) and [13.25 sources](../tickets/story-align-the-five-works-packages-with-verified-dependencies-result.md) | Match the producer, retained Platform reference, catalog, CLI, serializer, manifest, five stable inputs, predecessor and original archive custody. Reject v2.2.1 reuse. Require exclusion of readers that lose authorization or required types before any new writer. |
| [13.21 comparison](../tickets/story-verify-the-proposed-works-delivery-without-dispatch-result.md) and [13.26 render](../tickets/story-render-manual-works-qualification-on-main-with-parity-held-result.md) | Check action and rendered bytes against the proposed revision. Keep the existing accepted delivery separate. Stop on any partial transition, weak pin, unsafe nightly path or rollback. |
| [13.22 compatibility](../tickets/story-recheck-works-compatibility-with-audited-inputs-result.md) and [13.23 caller comparison](../tickets/story-reconcile-the-two-caller-reports-offline-result.md) | Preserve the historical incompatibility, both starts and the five incomplete controls per simulated start. A simulation cannot establish deployed behavior. |
| [13.27 requests](../tickets/story-prepare-the-three-works-package-policy-records-result.md) | Compare every record with the independently selected proposal. Remove a decision, change one binding and substitute all three obsolete records. Each challenge must retain the hold. Verify the current register again at decision time. |

## How to disposition the existing hold

1. Recompute the immutable proposal, including target revisions, scope, issuer identities, operators, environment and rollback owner. Resolve every role’s gaps. A missing proposal leaves the review pending.
2. Authenticate three separate, current decisions on one request, selection, run and policy. Match purpose, unique IDs, references, validity, dependencies and revocation. An absent, conflicting, stale, withdrawn or superseded decision keeps 13.18 blocked. Record any unmet condition and its owner against the relevant story.
3. Only an explicit positive policy ruling permits a separate board update for 13.18. Recheck G5 and caller findings before considering 13.13. Leave 13.1 open, 13.2 held and Step 5b NO-GO. The reviewer must keep this policy decision separate from technical readiness, later actions and joint acceptance.

A future hosted attempt, accepted successor and later coordinator are unnecessary for this policy review. They belong to later gates. Before each 13.14 action, obtain fresh scope-specific permission and check the actual accepted delivery and source. Bind the original hosted report, checks, attempt and ten archives when they exist. Never substitute the inert evidence. Platform pins the product before Works selects the later coordinator in 13.15. Protected production still requires successful push CI and complete qualification on the exact current main commit. The independent 13.3 acceptance by Works, Platform and EventStore remains outstanding.

## Exact materials for the next reviewer

[Unsigned Works](requests/works-release-request.json), [Builds](requests/builds-release-request.json) and [CiCd](requests/cicd-release-request.json) refer to [one local proposal](requests/proposal.json). Review the [missing bindings](requests/gaps.json) first. The review-only selection is `bfec6581fe28337030a89f8bbd3ca90f8f84e80fe2eb1b6ee6f67860399646a6` and the review-only request is `66d4f25a8ad4a4f2a8748e68d9e8b28157f1c2edf028bbaaf5e81e3ea0af8569`. [Recheck the sealed attempt and all five files](offline-replay.md). The [final 13.25 evidence](13-25-final.md) distinguishes the diagnostic and temporary Create verifier. Resolution requires immutable owner-controlled action and verifier inputs.

No authenticated protected reservation or decisions exist in this packet. Preserve **13.18 BLOCKED**. Protected decision, reviewer and time fields remain for the authorized reviewer. Any new revision, policy, environment or actor requires recomputation and a new common scope before the decisions can be considered together.

The [additional CiCd findings](13-26-final.md) include the central nightly aggregate failure while Works is held, an active bootstrap that predates the hold and the absent callback upload. The future Works upload correction was checked only in scratch. Rebind the action and repeat every affected check before any future parity proposal. Keep these operational concerns separate from package policy.
