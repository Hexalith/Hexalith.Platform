---
title: Reconcile Epic 4 staging dependencies
type: chore
ticket: ''
created: '2026-12-04'
status: built
baseline_revision: '1369f8cf96375b5aba5b3d954675ad0d56a22bd1'
route: oneshot
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The migrated Epic 4 store preserved story status but left 28 of 29 `after` arrays empty. Its ready queue therefore includes work whose staging or publication prerequisites are not accepted.

**Approach:** Restore the evidenced story-level links and document phase-specific and owner gates separately. Success means the scoped BMad board identifies 4.28 as the sole dependency-ready Epic 4 entry, with a precise distinction between preparing that story and authorizing its live work. Preserve existing status, acceptance criteria, qualified evidence and frozen plan text. This reconciliation does not start the identified story or contact live infrastructure.

</frozen-after-approval>

## Implementation Notes

Oneshot for two TOML manifests, a sequencing companion and read-only verification. The risk is medium because false readiness in this board can mislead later operators. Restore the urgent, foundation, publication and deployment paths in Epic 4's breakdown. Declare the Epic 3 relationship in the initiative breakdown without gating the entire epic. Keep 4.17 Phase B and 4.19's isolated measurement as named evidence handoffs to 4.9, not reverse whole-ticket edges. The scoped board keeps 4.14 in progress even while its live phase is blocked.

The scoped queue returns 4.28 alone as ready and flags Administrator involvement. Thirteen unstarted rows are blocked. The before/after snapshots preserve all 151 story IDs and statuses and all 12 epic states and actual epic gates. Verification found no Epic 4 graph warnings and confirmed the local handoff targets and clean changed-line whitespace. No hosted action or new qualification was performed.

Review expanded the graph edit only to the two direct consumers of Epic 4 proof and their initiative declarations. Neither downstream epic is gated as a whole.

Final post-review verification confirmed both consumer edges and their references, kept all original story and epic states, and found no new initiative warnings or Epic 4 graph warnings.

## Plan Change Log

## Review Triage Log

Quick independent review: four material findings, all patched, none deferred.

- Medium, patch — 4.13 registry controls and the replica writer have to exist at publication under AR-17/18. Recorded setup as a pre-publication evidence gate and kept digest retrieval after 4.12.
- Medium, patch — 4.20 must enforce 4.11's Builds v1 invocation contract under AR-21. Linked the completed contract slice without blocking on the unrelated remaining 4.11 suite coverage.
- Medium, patch — 5.6 could be offered without 4.23's required first synthetic restore under AR-56. Added the story edge and linked the accepted-evidence requirement at the consumer.
- Medium, patch — 7.6 could be offered without the 4.25 results needed to complete the AD-8 isolation matrix. Added the story edge and linked the accepted-evidence requirement at the consumer.

## Verification

- Run `tickets.py next` for the Epic 4 folder and `tickets.py status` for the initiative. Verify one Epic 4 ready entry, no Epic 4 cycles or undeclared cross-epic dependencies, and identical story IDs and statuses. Check the dependencies and guard text against the retained evidence and run `git diff --check`. No runtime qualification is inferred.
