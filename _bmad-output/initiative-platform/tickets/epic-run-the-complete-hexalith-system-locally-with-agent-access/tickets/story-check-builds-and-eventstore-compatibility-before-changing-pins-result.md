---
title: "Check Builds and EventStore compatibility before changing pins"
ticket: 19
status: built
interactive: true
review: "none"
baseline_revision: "9c7418764052fb207cbd864d755de1b2ce7a6de8"
---

# Story 3.19 · Compatibility decision

[Report and ordered handoff](../../../../../evidence/story-3-19-platform/2026-12-31/README.md#decision-for-320) · [Measured identities](../../../../../evidence/story-3-19-platform/2026-12-31/matrix.json) · [Later domain revisions](../../../../../evidence/story-3-19-platform/2026-12-31/refresh.json) · [Replay](../../../../../evidence/story-3-19-platform/2026-12-31/README.md#replay-from-platform)

Recommend **Builds v6.27.1** at `2d3665a65ca6647b57537dffa4351f0e4e8e659d` with **EventStore v8.2.0** at `73f7c664e8323be142acf45e5019de3c5e33e31b` for the ordinary 3.20 baseline. Retain the active EventStore gitlink `23bcf15b2730e408a3cf2667663bda2960015d31`. The two EventStore revisions have identical source trees under `src/`. Builds 6.25.1 matches the old package lock but embeds Contracts 8.0.0. The proposed release matches both the active catalog and the 8.2.0 package body.

3.20 still needs separate approval and delivery. Actual loaded Contracts origin, secure Memories binding, full McpCli restore, exact-source CI, runtime and candidate acceptance remain **NOT VERIFIED**. No adoption or other story started.

## Verification & AC Proof

Paths below refer to [the dated evidence directory](../../../../../evidence/story-3-19-platform/2026-12-31/).

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| R5 · root identities | roots.py:14, README.md:25 | SM-3 verifier, Git objects, restore and version at each distinct root | Five recorded and five current rows. Platform and Tenants moved first. Folders and Projects advanced during collection. The later Projects Builds 7aba23eb shares the catalog but differs from the release. Tenants still has no local CLI. Direct Platform tool locks checked independently. |
| R19 · Builds agreement | replay.py:106, releases.py:74 | Pin verifier, current audit only, official tag, release marker, signed NuGet archive and CLI | File pins passed at both Platform revisions. Both audits refused 6.25.1+29b3dcba against 2d3665a6 at published-artifacts. Local v6.27.1 tag missing in Platform, confirmed in sibling and official stores. |
| R7 · EventStore | roots.py:74, releases.py:30, README.md:80 | Source reader, release manifest and DLL comparisons | 8.2.0 selected against eight 8.0.0 locks and 2ecaf16c provenance. Same declaration hash, distinct commits and Contracts DLLs. Recorded source 0x80131053 stays separate from package refusal. Four source bindings stale. |
| R5 · missing or crossed inputs | check.py:20, README.md:142 | `check.py --controls` and `--gate` | Matching pair passed. Five negative controls exited 1 by name. Actual alignment gate refused both mismatches independently. |
| R19 · alternatives and next action | releases.py:56, README.md:52, README.md:97 | 44 MSBuild views and four owner package restores per catalog | Both 24-entry closures verified. The proposed set changes 20 entries, six provenance records and one snapshot body. Follow the generated-file order after approval. |
| C1 | README.md:148 | Before and after status, direct-only scratch checkout checks | Platform evidence and result only. No owner edits. Concurrent sibling activity excluded. |
| C2 | README.md:104 | Fixed verifier, candidate source and publication inventories | Seven open modules. 3.9, 3.10, 3.11, 3.12 and 3.18 remain blocked. No live evidence credit. |
| R19 · repeatability | normalize.py:9, README.md:159 | Two full replays, two refresh runs, SHA-256 and cmp | Identical normalized matrices and identical refreshes. The Projects v6.25.0 local tag became available at the expected commit. A conflicting tag control failed by name. 98 reader tests passed. |
