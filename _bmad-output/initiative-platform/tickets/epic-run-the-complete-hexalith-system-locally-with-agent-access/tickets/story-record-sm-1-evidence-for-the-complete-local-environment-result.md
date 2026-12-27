---
title: "Record SM-1 evidence for the complete local environment"
ticket: 10
status: blocked
interactive: true
review: "medium"
baseline_revision: "a8d8eb107ede5472d99c1eb2be3da136f6c16d92"
blocked_at: "2026-12-27"
blocked_reason: "Source startup timed out at writer cutover (HXR027). McpCli generated an empty source manifest. Package restore failed on UniqueIds (HXR020/NU1109). No live invocation or refusal proof."
---

## Verification & AC Proof

[Local run records and reproduction](../../../../../evidence/story-3-10-platform/2026-12-27/README.md) cover the clean baseline above. The shared checkout advanced during the runs. These results do not qualify the later revision.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| SM-1 | [README.md:3](../../../../../evidence/story-3-10-platform/2026-12-27/README.md#L3) | Complete selector and run-scoped client | Blocked. Neither run reached readiness. Zero successful invocations. |
| R1 / FR-1 | [source-run.json:486](../../../../../evidence/story-3-10-platform/2026-12-27/source-run.json#L486) | `hexalith-module run --manifest module/hexalith.module-manifest.v2.json --mode source --output json` | Exit 3, `HXR027`. EventStore writer cutover timed out with 15 unready resources. No passing synthetic tenant task. |
| SM-C5 | [README.md:7](../../../../../evidence/story-3-10-platform/2026-12-27/README.md#L7) | Source and package runner timing | 600.3508527 s and 30.8769695 s respectively. Both used 600 s without override. Package mode failed during McpCli restore with `NU1109`. |
| Loaded identities and diagnostics | [source-run.json:76](../../../../../evidence/story-3-10-platform/2026-12-27/source-run.json#L76) | Catalog receipt, Docker inspection, process mappings, gateway `/ready` | 21 reader artifacts and seven support images recorded. HTTP 503. Parties, Projects and Tenants runtime identities NOT VERIFIED. |
| R4 / FR-12 | [source-run.json:254](../../../../../evidence/story-3-10-platform/2026-12-27/source-run.json#L254) | CLI `send` / `query` and MCP `send_command` / `run_query` | Seven named diagnostic probes for eligible routes on each surface stopped at `catalog_empty`. Expected results NOT VERIFIED. |
| Ineligible | [README.md:54](../../../../../evidence/story-3-10-platform/2026-12-27/README.md#L54) | UI-only query and confirmation-required command on both surfaces | NOT VERIFIED. Local catalog access failed first. |
| Disabled module | [README.md:55](../../../../../evidence/story-3-10-platform/2026-12-27/README.md#L55) | No disabled-module case reached execution | NOT VERIFIED. No executable client catalog. |
| Mismatched contract | [README.md:56](../../../../../evidence/story-3-10-platform/2026-12-27/README.md#L56) | No mismatch case reached comparison | NOT VERIFIED. No enrolled digest to compare. |
| Unauthorized invocation | [README.md:57](../../../../../evidence/story-3-10-platform/2026-12-27/README.md#L57) | CLI and stdio discovery and named calls without a bearer token | NOT VERIFIED. Only discovery reported `unauthorized`. |

## Review

Independent medium two-pass review covered both receipts, the selector, the realm, the owner lock and the McpCli execution path. The review confirmed the acceptance gaps. I retained the full sampled process mappings, documented the incomplete Folders command inputs and checked the offline operation names against the invocation script. The evidence checks matched both runner outcomes, durations, deadlines, baseline gitlinks, the final unready list, catalog identities, probe responses and teardown reports. No product files changed. Exact-source CI qualification remains NOT VERIFIED.
