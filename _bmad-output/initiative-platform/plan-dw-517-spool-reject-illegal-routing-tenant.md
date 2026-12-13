---
title: 'Reject a security-spool routing tenant that cannot form an aggregate identity before drain'
type: bugfix
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: '188d552d6a23650302cc90a24557b917481f4516'
route: oneshot
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
followup_review_recommended: false
context: []
warnings: []
deferred:
  - summary: >-
      A persisted pending spool record with an unsupported SourceVersion still passes Capture and silently blocks every drain.
    evidence: |-
      SourceStream throws InvalidOperationException when SourceVersion is not 0 or 2. CaptureCore checks SourceVersion only indirectly, through Exact on receipted records, and Capture maps only ArgumentException/OverflowException to MalformedSecuritySpoolException. So a pending record with SourceVersion 1 makes the DrainAsync GroupBy(SourceStream) throw, and the generic catch returns 0 on every drain. A receipted one returns 0 instead of surfacing malformed state. This predates the change, and a different field causes it than the routing tenant this item covers.
    location: >-
      src/Hexalith.Platform.Custody/ReplicatedSecurityObservationSpool.cs:310
    severity: medium
---

<intent-contract>

## Intent

**Problem:** Deferred-work ledger line 517 (EH04, from the code review of `spec-plat-actor-history-1-t1-immutable-custody-contracts.md`): `ReplicatedSecurityObservationSpool.ValidateIntent` checks `RoutingTenantId` only with the length/UTF-8 `Text` rule, never with EventStore's `AggregateIdentity` tenant rules (`^[a-z0-9]([a-z0-9-]*[a-z0-9])?$` after lowercasing, at most 64 chars). So `CaptureCore` accepts a persisted pending record with an illegal tenant. `DrainAsync` then groups by `SourceStream`, which builds an `AggregateIdentity` and throws `ArgumentException`. The generic catch swallows that and returns 0 on every drain, so the whole batch is blocked silently instead of being reported as malformed. `ObserveAsync` refuses such an intent only as a side effect of `FitsWithReceiptReserve`.

**Approach:** Make `ValidateIntent` explicitly refuse a routing tenant that cannot form an aggregate identity. It delegates to the owner's own `AggregateIdentity` constructor rather than copying its regex, and throws the existing constant-message `ArgumentException`, so no tenant value appears in the error. Every intake path (`ObserveAsync`, `LookupAsync`, `RecoverOriginalAsync`, `IntentDigest`) now refuses the tenant up front. Persisted state holding such a record now fails `Capture` as structurally malformed before any drain grouping. `DrainAsync` therefore surfaces its documented `MalformedSecuritySpoolException` without calling the recorder or mutating state, matching how acknowledged records with such a tenant already fail capture through `Exact`/`SourceStream`.

</intent-contract>

## Tasks & Acceptance

**Execution:**
- [x] `src/Hexalith.Platform.Custody/ReplicatedSecurityObservationSpool.cs`: in `ValidateIntent`, also reject when `RoutingTenantId` cannot form an `AggregateIdentity` (new private static `FormsAggregateIdentity` helper that constructs `new AggregateIdentity(tenant, "security-event-log", ...)` and maps `ArgumentException` to false). This closes the gap at intake and at capture with one rule.
- [x] `tests/Hexalith.Platform.Custody.Tests/ReplicatedSecurityObservationSpoolTests.cs`: add a theory `IllegalRoutingTenantIsRejectedBeforeDrain` over illegal tenants (underscore, leading hyphen, 65 chars, non-ASCII). Persisted pending record with that tenant: `DrainAsync` throws `MalformedSecuritySpoolException`, the recorder receives no calls, and persisted bytes are unchanged. `ObserveAsync` of that intent on an empty spool returns null and persists nothing. `IntentDigest` throws `ArgumentException` whose message does not contain the tenant.

**Acceptance Criteria:**
- WHEN persisted spool state holds a pending record whose `RoutingTenantId` cannot form an `AggregateIdentity`, `DrainAsync` shall throw `MalformedSecuritySpoolException` without calling the recorder or changing persisted state.
- WHEN `ObserveAsync` receives an intent whose `RoutingTenantId` cannot form an `AggregateIdentity`, it shall return null and persist nothing.
- WHEN `IntentDigest` receives such an intent, it shall throw `ArgumentException` with a constant message that does not echo the tenant.
- Valid tenants (including `system` and existing `tenant-a`/`tenant-b` fixtures) shall behave unchanged.

## Implementation Notes

Oneshot route: one validation rule plus one test theory, well under 100 lines in two files. `ReplicatedSecurityObservationSpoolTests` is not tracked by `eng/tuple-ci-*-suites.json` requiredCount bookkeeping (grep shows no match), so no CI bookkeeping changes are needed. Preserve CRLF line endings in both files. Tenant case is left to `AggregateIdentity` semantics (it lowercases), so an uppercase tenant that already formed an identity stays accepted. Making it canonical would be a behavior change outside this item.

- Touched `src/Hexalith.Platform.Custody/ReplicatedSecurityObservationSpool.cs` (`ValidateIntent` now also requires `FormsAggregateIdentity(RoutingTenantId)`; new private helper builds `new AggregateIdentity(tenant, "security-event-log", "routing-tenant")` and maps `ArgumentException` to false). Also touched `tests/Hexalith.Platform.Custody.Tests/ReplicatedSecurityObservationSpoolTests.cs` (new theory `IllegalRoutingTenantIsRejectedBeforeDrain`, 6 vectors). CRLF endings preserved.
- Red check: with the baseline spool source, all 6 vectors fail. They fail first at the `IntentDigest` assertion. With the intake assertions temporarily removed, they fail at the drain assertion ("should throw but did not"): the baseline drain silently returned instead of surfacing malformed state.

## Plan Change Log

## Review Triage Log

### 2026-12-13 — Review pass
- verdicts: 5 findings — high 0, medium 1, low 2, false 2, maybe-false 0
- findings:
  - `[low]` `[patch]` The new comment claimed a drain "never throws out of its source-stream grouping", but an unsupported pending `SourceVersion` still makes `SourceStream` throw there. Reworded the comment to say only that the tenant can no longer cause that throw. The `[medium]` `[defer]` `SourceVersion` gap itself predates this change and has a different cause; it is recorded in frontmatter `deferred`.
  - `[low]` `[patch]` The `ObserveAsync` step of the new theory also passed on the baseline, which refused the intent later as a side effect of `FitsWithReceiptReserve`. Added the assertion that `ObserveAsync` makes no authority or state-store call (received calls cleared first). It fails on the baseline, where `CurrentAsync` runs after `ValidateIntent`.
  - `[false]` `[reject]` "Fail-closed scope is wider than the plan describes." The plan's Approach states that persisted state holding such a record "now fails Capture as structurally malformed". Every `ReadAsync` captures the head, so lookups and retries refuse, exactly as they already do for any other malformed record, including an acknowledged record with the same illegal tenant, which already failed capture through `Exact`/`SourceStream`. `ObserveAsync` cannot write such a record, so it arises only from corrupt or forged persisted state.
  - `[false]` `[reject]` Plan bookkeeping: the execution boxes are unticked and Verification has no results. This names no code defect; the boxes are ticked and the results recorded in `## Auto Run Result` at Finalize, per the workflow.
  - `[medium]` `[patch]` Verification gap: `EventStorePrivateRecordingPort` calls `IntentDigest`/`SourceStream`, and the Protection suite is not executed by tuple-ci. Ran `tests/Hexalith.Platform.Protection.Tests` directly (result in Auto Run Result). The Agents host fixtures (`PersistedAgentsHostFixture`, `AgentsComposedHostQualificationTests`) use only `tenant-a`/`system`, which stay valid, and this change does not touch Agents composition, so `eng/verify-agents-host.sh` was not run.

## Verification

**Commands:**
- `dotnet build tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release -p:TreatWarningsAsErrors=true -p:WarningsNotAsErrors=NU1903`: expected build succeeds with 0 errors.
- `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release --no-build -- --filter-class Hexalith.Platform.Custody.Tests.ReplicatedSecurityObservationSpoolTests`: expected all pass, including the new theory.
- `dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj -c Release --no-build`: expected the whole custody suite passes.

## Auto Run Result

Status: built

- Summary: `ReplicatedSecurityObservationSpool.ValidateIntent` now refuses a `RoutingTenantId` that cannot form an EventStore `AggregateIdentity`. It delegates to the owner constructor and throws the existing constant `ArgumentException`, which never echoes the tenant. Every intake path (`ObserveAsync`, `LookupAsync`, `RecoverOriginalAsync`, `IntentDigest`) now refuses the tenant before any authority or state-store call. Persisted state holding such a record now fails `Capture` as structurally malformed, so `DrainAsync` throws its documented `MalformedSecuritySpoolException` without a recorder call or mutation. Before this change it silently returned 0 on every drain.
- Files changed:
  - `src/Hexalith.Platform.Custody/ReplicatedSecurityObservationSpool.cs`: aggregate-identity tenant rule in `ValidateIntent`, through the new private `FormsAggregateIdentity`.
  - `tests/Hexalith.Platform.Custody.Tests/ReplicatedSecurityObservationSpoolTests.cs`: new theory `IllegalRoutingTenantIsRejectedBeforeDrain` (6 illegal tenants).
- Review findings: 3 patches applied (1 medium: also ran the Protection suite; 2 low: narrowed a comment's claim, added a no-authority/no-client-call assertion that fails on the baseline). 1 item deferred (medium: a pending record with an unsupported `SourceVersion` still silently blocks drain; it predates this change and has a different cause). 2 rejected: the fail-closed scope for lookups on malformed state is the Approach as written and the existing malformed-state policy; plan bookkeeping names no code defect.
- Follow-up review recommendation: false (patched: high 0, medium 1, low 2).
- Verification:
  - Release build of `Hexalith.Platform.Custody.Tests` with warnings as errors (0 errors; only the existing NU1903 audit warning).
  - `ReplicatedSecurityObservationSpoolTests` passed 91/91.
  - Full `Hexalith.Platform.Custody.Tests` passed 861/861.
  - `Hexalith.Platform.Protection.Tests` passed 562, 0 failed, 8 skipped (existing skips).
  - Every new theory case was confirmed failing against the baseline spool source, at both the intake and the drain assertions.
- Residual risks:
  - Uppercase tenants remain accepted, as `AggregateIdentity` lowercases them.
  - A corrupt persisted record with an illegal tenant now blocks all reads of that spool head as malformed until an operator repairs the state, the same as other malformed state.
