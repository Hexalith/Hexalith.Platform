---
id: 18
type: story
title: "Qualify Works package inputs independently of the race"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation/story-13-1-readiness.md, docs/implementation/story-13-1-operator-decision.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md]
after: [11, 27]
refined: true
hitl: true
risk: high
---

# Qualify Works package inputs independently of the race

## Description

**Offline engineering only**

**Repository owner** · Works and CiCd · delivery with Builds release owners

The reviewer reassesses independent package eligibility against fresh records satisfying 13.27 and three protected policy decisions. Readiness requires an explicit positive 13.18 disposition.

**31 December 2026 · Blocked.** [Current release evidence and owner decisions](../epic-qualify-the-works-registry.md#reassess-1318) govern the next review. EventStore 8.1.0 passed producer qualification. Works 2.3.0 used EventStore 8.0.0 in Release and draft completion. The standard release changes grant no pre-parity exception. [13.30](../review/13-30-advisory-comparison.json) invalidated the original 13.27 packet. Preserve it as a refusal case only. [Works 1B, Builds 2B and CiCd 3B](../epic-qualify-the-works-registry.md#owner-decisions-for-readiness) are **approved for this campaign** by the owner for replanning and [offline engineering preparation](../epic-qualify-the-works-registry.md#offline-engineering-preparation) only. Retain EventStore 8.1.0 at `9a7bdde3d0a35aca1f08101754628cdf54eaeacf` and limit the exception to the five packages from one reviewed immutable Works product. Protected authorization remains **WITHHELD** pending three authenticated records for one fresh selection and independent review. Preserve every operational hold and full runtime qualification.

**Original review scope · 25 December 2026.** Preserve the [13.11 input](story-rehearse-the-released-registry-binding-offline.md) and [original blocked result](story-qualify-works-package-inputs-independently-of-the-race-result.md). Require [13.27 · Owner records](story-prepare-the-three-works-package-policy-records.md) and independently authenticated Works, Builds and CiCd decisions before [explicit review](../epic-qualify-the-works-registry.md#reassess-1318). Use the [13.26 locked offline checks](story-render-manual-works-qualification-on-main-with-parity-held.md#verification) for the new render. Record the disposition separately from any action permission. Keep [13.13 · Readiness](story-check-registry-readiness-and-redact-evidence-automatically.md) held on any gap.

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
| Campaign approval alone, missing protected role, a sixth package or a changed product | Refuse protected eligibility. Keep all operational holds and the separate readiness hold. Require fresh review on changed inputs. |
| Current delivered graph | Detect automatic `custom-platform-parity` and the required race. Check Create (accepted delivery and exact-SHA ordinary CI) separately from Complete (marked draft, possibly an ancestor, without those Create checks). Refuse both while held. |
| Rehearsed package-only job on disposable owner exports | Use the real product and package checks, verified prerequisite versions, exact test inventory and hashes. No parity command, Registry host, XML, credentials or side effects. |
| Proposed delivery and latest-run fixtures | Show the exact owner decision needed for a supported package-only release. Fail on missing approval, stale SHA, changed product, missing check, cancelled or superseded attempt. |
| Feed the package report to full parity validation | Reject it. Preserve all R1–R11 proofs, callback checks, rollback and the race requirement for later independently authorized work. |

The commands below document the original rehearsal under the [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). For reassessment use the locked successor checks linked above.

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
