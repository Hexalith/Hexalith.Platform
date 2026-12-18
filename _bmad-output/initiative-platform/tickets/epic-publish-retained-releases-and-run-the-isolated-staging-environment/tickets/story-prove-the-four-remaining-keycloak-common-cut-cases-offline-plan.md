---
title: "Prove the four remaining Keycloak common cut cases offline"
type: feature
ticket: 32
created: 2026-12-18
status: draft
baseline_revision: 71c03ebcd32d56f74ee4e52a005115ec6c7f8ead
risk: high
context:
  - infrastructure/identity-event-source/README.md
  - infrastructure/identity-event-source/evidence/report.json
  - infrastructure/identity-event-source/evidence/preflight.json
  - infrastructure/identity-event-exporter/evidence/staging-intended.json
  - infrastructure/identity-event-exporter/preflight/README.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prepare-the-isolated-identity-event-measurement-preflight-offline.md
  - _bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prove-a-common-cut-for-keycloak-identity-events-offline-plan.md
---

## Intent

Prepare the [Story 4.32 verification cases](story-prove-the-four-remaining-keycloak-common-cut-cases-offline.md#verification) for Epic 4 R3 and R15. This draft records proposed work only. Implementation, captures and independent review have not started.

## Boundaries & Constraints

**C1 — Module ownership.** Keep provider changes in infrastructure. **C2 — Evidence scope.** Treat every replay as offline component proof. **C3 — Isolation.** Refuse existing targets before contact and restrict all observations to the disposable realm and its private database.

Use the [option A baseline](story-prove-the-four-remaining-keycloak-common-cut-cases-offline.md#notes), PostgreSQL 15.15 at `sha256:86d2fe3ed4d43250d2865b551fca46478361c4cd7e359939ad6e8663be274f3a` and the existing Java 21 build with `javac 21.0.13.1`. Record missing offline prerequisites as blockers. Do not fetch images, tools or dependencies.

Keep all changes under `infrastructure/identity-event-source/`. The original handoff checks source hashes against disk. Preserve its files and evidence by isolating the new scenario and its versioned evidence from the original inventory. Reuse unchanged readers and helpers where possible. Keep raw values in private scratch. Use `run-with-temp` for each job, wait for children and verify disposal of owned resources before exit.

## Tasks & Acceptance

- [ ] **Baseline and controls.** Verify the [4.31 report and both ledgers](story-prove-a-common-cut-for-keycloak-identity-events-offline-plan.md#implementation-notes) against the retained digests. Reproduce the 13 decisions per ledger. Record the original declaration, effective event settings, loaded hooks, Java artifacts and image identities. Compare fixture and historical image versions, event mappings and unproved equivalence in a separate matrix.
- [ ] **AC1 — Server continuity.** Inspect the enrollment in `provider/Fence.java` and `schema.sql`. Replace driver-seeded correlation in the new scenario with server-owned registration before mutation. Trace a browser flow across generation rotation. Check the original identity and time from an independent read transaction. Exercise absent, duplicate, inconsistent and ambiguous continuations.
- [ ] **AC2 — Interrupted delivery.** Extend the scenarios from `fixture.py` and `reader.py`. Observe committed absence independently before interrupting event persistence. Capture a later login, restart the producer and reader independently and compare both frontiers. Separate real interruption from the earlier lock pause. Test a late completion, a lost callback and a retry. Preserve pending age across restart. Distinguish an open gap from a proved contradiction in a closed range.
- [ ] **AC3 — Outcome evidence.** Declare each expected event and multiplicity before submission for removal, witnessed re-add, login and logout. Include no effect, rollback, rejected login, logout failure, admin errors, secondary events and asynchronous completion. Compare independent transaction and effect observations with both retained streams. Check the observed session change at tx+1 separately from the event at tx. Avoid assuming atomicity or a universal rollback error. Record unexercised paths explicitly.
- [ ] **AC4 — Continuity loss.** Retain the breached baseline identity across reader restarts independently of the affected event rows. Exercise alteration, actual retention loss and epoch reset separately. Restore the visible rows, then replay an old seal. Check that the reader still refuses it. Require a new epoch or baseline identity, full inventory, both cursor ranges and independent outcomes before resuming.
- [ ] **AC5 — Reproducibility.** Extend the checks in `replay.py` and `test_source.py` through the new scenario. Compare two independent builds and captures with distinct realm and epoch identities. Require matching artifacts, hooks, verdicts and frontier transitions. Allow timestamps, transaction IDs and seals to vary between runs. Test missing, altered and swapped inputs against independently retained digests.
- [ ] **AC6 — Handoff.** Produce two sanitized ledgers, a versioned report, replay recipe, source and artifact hashes, per-path outcome matrix and seven-case index. Derive coverage only from demonstrated cases. Use the same producer set for rows 4 and 5. Map identities to row 2. Compare with the [preflight verifier](../../../../../infrastructure/identity-event-exporter/preflight/README.md#usage-and-verification) in memory only. Leave incomplete claims open and the story unfinished if a required proof fails.

## Verification and review

- [ ] Repeat tied pages, concurrent commits, quiet and empty cuts. Recheck target refusal before connection and the witnessed reversal guard. Repeat the original source suite with its comparison ledger and the five offline checks from the preflight guide. Record actual outcomes, exclusions and skips.
- [ ] Independently replay both new captures and inspect the four failure paths against the story. Record review findings before closure. A successful fixture never clears an attempt binding.
- [ ] Confirm the original draft still has ten pins, twelve gaps, pending appointment and placement, empty detached row 13, `runReady=false`, `frozenManifestSha256=null` and `ratifiedMaximumMs=null`. Keep the [Administrator review](../administrator-review-s430-measurement-preflight.md#held-gates-and-preserved-boundaries) separate.
- [ ] Confirm Story 4.14 stays in progress with provisioning, live qualification, credential issuance, Stage 1 and Scaleway `fr-par` on HOLD. All 17 access checks remain outstanding. No replacement approval, provider changes, namespace creation, Timesheets deployment or downstream gate changes. Keep isolated execution, primary-loss proof, Story 4.9 ratification and final Story 4.19 qualification separate.
