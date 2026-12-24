---
id: 12
type: story
title: "Exercise both caller starts without the race"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-02, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation/story-13-1-readiness.md, docs/implementation/story-13-1-operator-decision.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md, docs/contracts/realm-contract-v1.md]
after: [8, 11]
refined: true
hitl: false
risk: high
---

# Exercise both caller starts without the race

## Description

**Offline engineering only**

**Repository owner** · Platform · Works host verification and Identity

The standalone host uses the isolated starts, owner cases and independent observer to produce a caller report for readiness review.

Requires [13.8 · Prepare two isolated Development starts](story-prepare-two-isolated-development-starts.md), [13.11 · Rehearse the released Registry binding offline](story-rehearse-the-released-registry-binding-offline.md).

## Requirements

- **E13-REQ-01 — Admission:** Only the authorized standalone route shall enter the run-owned Aspire lifecycle after all preflight checks pass.
- **E13-REQ-01 — Exercise:** On each start, the confidential driver shall exercise every original permit and denial case against independent roots.
- **E13-REQ-01 — Observation:** The driver shall distinguish local refusal from authenticated gateway denial using independent observations.
- **E13-REQ-02 — Transition:** The driver shall retain one confidential process and access path through one fully quiesced realm replacement.
- **E13-REQ-02 — Renewal:** The server shall revalidate the current access file before every submission, poll and individual page.
- **E13-REQ-06 — Uncertainty:** IF an effect or denial cannot be confirmed, THEN the driver shall stop without resubmission.
- **E13-REQ-06 — Separation:** The standalone route shall produce zero race calls, fixture launches or recovery XML files.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

Use inert fixtures in isolated copies. No provisioning, listeners, live tests, package publication or activation. Keep Story 13.2 and Step 5b on hold.

## Verification

| Input or condition | Required observation |
| --- | --- |
| Missing decisions, stale owner evidence, unsafe paths or injected settings | Refuse before launching any child. Existing metadata-only check still refuses inert input. No file precreation to evade readiness. |
| Simulated protected approval with real routing and fixed Works payloads | Run task Create, Assign, Claim, separate parent Create and one RequestChild. Verify matching returned execution IDs, terminal polls, exact aggregate pages, exclusive cursor progress and observed effects. |
| All 16 excluded commands and every other negative row on both starts | Record boundary, expected denial, unchanged heads and zero unauthorized payload, status or stream reads, dispatches and appends. Missing independent counters invalidate results. |
| Rotation then fresh realm at the same issuer | Observe renewed reads, stale rejection, zero refresh reuse, independent old revocation, same protected subject and new secret, key, realm, enrollment and isolated scope. |
| Lost response, accepted-status-unavailable, cancellation or failed cleanup | Stop, reconcile without retry and close or quarantine. Assert race and explicit harness spies never fire even on success. |

Verify by running the following checks from Platform under the [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). New commands and suites are deliverables of this ticket or its prerequisites.

```bash
python3 -B -m unittest discover -s eng -p 'test_*works_host*.py'
python3 -B -m unittest discover -s eng -p 'test_verify_works_registry.py'
dotnet test --project tests/Hexalith.Platform.Works.Tests/Hexalith.Platform.Works.Tests.csproj -c Release --artifacts-path "$TMPDIR/access" -- --filter-class Hexalith.Platform.Works.Tests.WorksRegistryAccessTests --minimum-expected-tests 1
python3 -B eng/rehearse_works_registry_packages.py --works-root "$WORKS_ROOT" --eventstore-root "$EVENTSTORE_ROOT" --output "$TMPDIR/joined"
```

## References

- Parent — [Epic 13 requirements](../epic-qualify-the-works-registry.md#requirements), Platform AD-6 and AD-14
- Acceptance — [Story 13.1 verification](story-authorize-a-development-ui-caller-across-works-restarts.md#verification)
- Scope — [Proposal 1](../../../../../docs/implementation/story-13-1-operator-decision.md) and [readiness checks](../../../../../docs/implementation/story-13-1-readiness.md)

## Notes

Add `--registry-access-only` to `eng/verify_works_host.py` as a separate early branch. Preserve `--registry-access`, `require_registry_access`, `run_registry`, ordinary composition refusals and Works harness guards. Reuse snapshot, toolchain, retained checks, fleet ownership and process cleanup without entering parity or deployment. Validate two distinct disposable state scopes separately from the race's shared backend rule. Accept only the two existing caller inputs. Validate the intended private parent and absent leaf before bind. Require Linux physical paths outside every source, build and evidence root, a 0700 parent and one owner-only 0400 or 0600 regular file of 1–32768 bytes after publication. Reject symlinks, hard links and unknown replacements. Never pass the leaf to helpers or read its contents in Python, xUnit or the browser.

Wire the independent authenticated observer from EventStore and owner cases from Works. Use `BindAsync`, `WaitForLoginAsync`, `RenewAsync`, `RestartAsync` and disposal. Add a closed set of server-only controls with no arbitrary forwarding. Distinguish expected policy responses from transport failures and the special 202 ownership failure before normal response decoding. Keep session retirement on failure. Plan separately authorized isolated repetitions for destructive controls, with fresh login and cleanup. Never weaken a local guard, mint privileged credentials or infer a gateway denial. Test the actual branch with simulated external effects and the existing joined HTTP suite.

High risk. A false gateway denial could hide unauthorized effects. Also disconnect the observer after a successful calibration case.
- Story 13.8 — Connect the protected Aspire manager to WorksPreviewModel.ComposeStandalone and the confidential PrepareAsync entry at handover. Exercise both starts within prepare.apply before its mandatory rollback and preserve the original first-read deadline.
- Story 13.11 — Reuse RegistryWriterBuild and RegistryPackageBuild for the standalone Release graph. Require the exact clean deployed Works gitlink, matching writer and actor bytes and all 20 adapter digests. The disposable rehearsal snapshot grants no launch authority.
