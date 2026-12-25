# Story 13.18 · Works package eligibility decision

**25 December 2026 · Withhold release and delivery. Keep 13.18 blocked.**

Use a separate package check for offline engineering. Reject reuse of Works
`v2.2.1` and reject the three-file delivery proposal. The tag lacks the Registry
caller and policy. The proposal removes automatic parity while leaving both
release paths on Builds code that can proceed without the package check.

This is the Platform review of the [three-owner request](story-13-18-release-approval-request.md).
The request remains unsigned and unsent. No authenticated decision has been
received for any role. All three permissions remain **WITHHELD** with
`allowedActions = []`.

## Decisions for the next review

| Scope | Decision |
| --- | --- |
| Works product | Keep Contracts, Server, Projections, Reactor and Testing together on one immutable Works product and tree. Retain its Platform test reference and exclude older readers. Keep the later coordinator separate. Compute the stable successor from the highest reachable stable tag and its target. Neither the simulated `2.2.2` nor the disposable `99.0.1` reserves a version. |
| Builds release | Rehearse `works-package-create-only/v1` from 13.19. Require successful `ci.yml` on the exact main commit (push or manual) and one successful `custom-package-inputs` check on the latest issued attempt. Refuse every marked draft, including older targets and nightly retries. Recheck decisions, delivery, predecessor and actual archive bytes before handoff. A new attempt, revocation or mismatch invalidates the earlier pass. |
| CiCd delivery | Keep ordinary push and PR checks blocking. Rehearse manual `qualification.yml` on `refs/heads/main` only. Default to `package-inputs`. Keep `platform-parity` explicit and forbidden while held. No schedule, delivery, coordinator update or invalid input may select either job automatically. Reject mixed preparation, release and publish pins. Rollback must stop release and automatic parity. |

Preserve [full qualification](../works-host-parity.md#qualification-cadence-and-command-evidence).
The 17 November Works decision in `_bmad-output/implementation-artifacts/spec-reduce-works-ci-duration.md`
requires complete qualification before publication. Changing the schedule
alone cannot authorize an earlier release. Unless all three owners identify
a permitted pre-parity scope, **withhold publication**. Protected production
still requires push CI and full qualification on the exact current main commit.

## Evidence checked locally

- Platform `97d8f6ad` pins Works `cbb9cd59d3f22d84b46b56dff5e28ea06d58fb78`,
  tree `381b829f67ba8f6af848ee24e207f0c5ad471428`. Its Platform test reference
  is `a5c7d1dc`. Works `508c184e` changes that reference to `870c4470` and
  updates the G5 check. Neither revision is the [13.18 fixture](../../_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-qualify-works-package-inputs-independently-of-the-race-result.md#decision-for-readiness).
- Both revisions match the configuration, CI, release and Dependabot files
  in local CiCd `delivered/Hexalith.Works` at `fc047cf3ecef89418838b367e7134e8e7d57abb5`.
  CI still selects the held race. Builds v6.23.2 has the same
  `Github/lib/release_state.py` and `Github/prepare/prepare_linux.py` as v6.22.4.
  The local render contains neither the package job nor the enforcing changes.
- All 53 offline [13.19 resolver checks](../../_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-gate-both-works-release-paths-in-builds.md#verification)
  passed with zero skips on the isolated Builds patch
  `4e7443d1ba1343b637d0ce06743b49f4e5e6863c79a13b67ffe8c59dbf37c41b`.
  Even a match withheld release. The simulated approvals and the 919-test
  package report confer no permission.
- **Check EventStore 7.6.0 first for reuse.** Both Works revisions specify
  7.5.1 but link source `219a37ff`. The cached 7.5.1 Gateway and Server
  archives name `964bf9c0` and lack the `RestrictedHumanGateway` and
  `ReadStatusOwnershipAsync` markers respectively. Both markers occur in
  the 7.6.0 pair whose metadata matches local tag `v7.6.0` and Platform's
  EventStore pin `7642e92e54ded6f5337a0ab8f86929b34c1ce515`. This comparison
  leaves provenance, compatibility and runtime behavior unverified.

## Conditions for reconsideration

1. Works and Builds must demonstrate independent immutable staging in
   [13.20](../../_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-stage-the-immutable-works-product-for-package-checks.md).
   CiCd must verify the complete render in
   [13.21](../../_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-verify-the-proposed-works-delivery-without-dispatch.md),
   including nightly release dispatch, old and mixed states, and rollback.
   Require Builds enforcement before any delivery change. Works must keep
   publication disabled during transition and CiCd must prevent automatic
   delivery and nightly dispatch from starting held work.
2. Obtain [three protected policy decisions](story-13-18-release-approval-request.md#shared-decision-record)
   on the same product, dependencies, versions, predecessors, checks, proposed
   delivery, operator, rollback owner and scope. No proposed delivery revision
   or enforcing Builds pin is available to approve today. Keep actual delivery
   verification and permission for each action separate in 13.14.
3. Reassess [13.18 explicitly](../../_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/epic-qualify-the-works-registry.md#release-dependency).
   Readiness in 13.13 also needs the independent 13.22 and 13.23 findings.
   Keep 13.1 open, 13.2 on HOLD and Step 5b NO-GO.
