---
id: 18
type: story
title: "Qualify Works package inputs independently of the race"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation/story-13-1-readiness.md, docs/implementation/story-13-1-operator-decision.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md]
after: [11]
refined: true
hitl: false
risk: high
---

# Qualify Works package inputs independently of the race

## Description

**Offline engineering only**

**Repository owner** · Works and CiCd · delivery with Builds release owners

Owners can verify exactly which candidate package checks are independent of full parity before readiness requests any release.

Requires [13.11 · Rehearse the released Registry binding offline](story-rehearse-the-released-registry-binding-offline.md).

## Requirements

- **E13-REQ-01 — Producer:** The owner check shall bind package compilation, tests, archive validation and provenance to one immutable Works product commit.
- **E13-REQ-01 — Delivery:** The renderer shall isolate package verification from the unchanged full parity invocation.
- **E13-REQ-06 — Authority:** IF existing owner policy requires full parity, THEN the release resolver shall withhold publication until an applicable authorized release decision exists.
- **E13-REQ-06 — Separation:** The complete Works gate shall continue requiring its original race, callback, restart and rollback evidence.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

Use inert fixtures in isolated copies. No provisioning, listeners, live tests, package publication or activation. Keep Story 13.2 and Step 5b on hold.

## Verification

| Input or condition | Required observation |
| --- | --- |
| Current delivered graph | Detect that ci.yml includes custom-platform-parity, the coordinator requires exactly one race, and Builds requires eligible green CI for the exact release SHA. Refuse this path while held. |
| Rehearsed package-only job on disposable owner exports | Use the real product and package checks, verified prerequisite versions, exact test inventory and hashes. No parity command, Registry host, XML, credentials or side effects. |
| Proposed delivery and latest-run fixtures | Show the exact owner decision needed for a supported package-only release. Fail on missing approval, stale SHA, changed product, missing check, cancelled or superseded attempt. |
| Feed the package report to full parity validation | Reject it. Preserve all R1–R11 proofs, callback checks, rollback and the race requirement for later independently authorized work. |

Verify by running the following checks from Platform under the [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). New commands and suites are deliverables of this ticket or its prerequisites.

```bash
(cd "$WORKS_ROOT" && python3 -B -m unittest discover -s scripts/tests -p 'test_platform_parity_ci.py' -v)
(cd "$CICD_ROOT" && python3 -B tools/tests/test_works_package_qualification.py -v)
(cd "$HexalithBuildsRoot" && python3 -B -m unittest discover -s Github/lib/tests -p 'test_release_state.py' -k ReleaseStateTests -v)
```

## References

- Parent — [Epic 13 requirements](../epic-qualify-the-works-registry.md#requirements), Platform AD-6 and AD-14
- Acceptance — [Story 13.1 verification](story-authorize-a-development-ui-caller-across-works-restarts.md#verification)
- Scope — [Proposal 1](../../../../../docs/implementation/story-13-1-operator-decision.md) and [readiness checks](../../../../../docs/implementation/story-13-1-readiness.md)

## Notes

Trace the selected Works `.github/actions/platform-parity`, `scripts/verify-platform-parity-ci.py` and Builds `Github/lib/release_state.py`. Use the CiCd renderer and `setup/Hexalith.Works.yml` to prepare an isolated package check through the existing product actions. Test release eligibility with offline inputs. Keep the current delivery and release controls in force. No edits to generated workflows, skip markers, forced green results or substitution of a partial job for a required check.

Provide the proposed delivery delta, dependency order and evidence contract to readiness. Prefer an existing compliant stable release if available. If no qualifying release exists, separate candidate package verification from canonical parity in the owner-controlled workflow design. Require express Works, Builds and CiCd approval of any changed publication policy before adoption. Keep the result blocked if policy still requires the held race. The historical cadence proposal alone cannot authorize release. Verify that PR, push, delivery and coordinator update triggers cannot implicitly invoke held work. No pushes or remote runs here.

Run from Platform with `CICD_ROOT` pointing to an isolated CiCd export. The new CiCd test owns the offline render and trigger assertions.

High risk. An automatic CI trigger could invoke held work. Also test a coordinator-only Platform gitlink change before any owner push.
