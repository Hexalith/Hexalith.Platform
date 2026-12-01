---
title: 'Close IR-2026-12-01-2 EventStore exact-pin publication authority evidence gap and re-gate implementation readiness'
type: 'chore'
created: '2026-12-01'
status: 'in-progress'
route: 'oneshot'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/planning-artifacts/sprint-change-proposal-2026-12-01.md'
  - '{project-root}/_bmad-output/planning-artifacts/sprint-change-proposal-2026-11-29-eventstore-ad26-alignment.md'
  - '{project-root}/_bmad-output/planning-artifacts/implementation-readiness.md'
  - '{project-root}/eng/tuple-source-preparation.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Implementation-readiness finding `IR-2026-12-01-2` blocks refreshing `_bmad-output/implementation-artifacts/sprint-status.yaml` because Platform's pinned `references/Hexalith.EventStore` gitlink and `eng/current-tuple-source.json` bind `d8f53d92d44596fe1648b54817a291f51ccb5826`, which has zero hosted `.github/workflows/publication-authority.yml` runs.

**Approach:** Advance `references/Hexalith.EventStore` on `main` (without touching unrelated Story 4.1 working-tree changes or pushing to remotes) to EventStore `main` commit `d118c1f86b53b1bc723fcecb7107335b993f5951`, whose hosted `Publication authority fixtures` job (`46698401056` / job `142824745664`) completed with `conclusion: success` at `2026-12-01T17:19:04Z` with all fixture steps passing; regenerate owner package lock/provenance and `eng/current-tuple-source.json` in exact repository commit order; update the handoff, Story 4.9 code map, and December 1 checklist records; run all required offline, pin, lock, catalog, and clean-worktree tuple audit checks; append the passing re-gate entry to `implementation-readiness.md`; and validate and refresh `last_updated` in `sprint-status.yaml` in place while preserving all 12 epics, 151 stories, statuses (including backlogged `4-28`), comments, and action items.

</frozen-after-approval>

## Implementation Notes
