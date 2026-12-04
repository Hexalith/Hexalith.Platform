---
title: 'Prepare the Timesheets Story 6.8 Release staging composition'
type: 'feature'
created: '2026-12-01'
status: 'done'
baseline_commit: '895c88296e7ae714af674e2c5f3e86bb968d1cfb'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/AGENTS.md'
  - '{project-root}/eng/timesheets-deployment/README.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem.** The Platform source binding is Development-only, and the retained hosted package omits Project capture-to-ledger ingress and enrollment.

**Approach.** Prepare the Platform Helm Release profile for the owner HTTP host and its EventStore dependencies. Validate the composition offline and give the release operator a sanitized Story 6.8 handoff.

## Boundaries & Constraints

**Always:** Reuse the Timesheets owner providers, EventStore SDK, existing staging foundation, including its required Pod priority, and module-owned projection semantics. Require digest-pinned images, HTTPS asymmetric trust, credential references, one enrolled tenant/Project and fail-closed configuration. Retain the source binding and historical Story 3.6 evidence. Keep the public and SDK listeners distinct. Identify unavailable activation inputs by owning team. Obtain explicit permission for live changes. Close Story 6.8 only after deployed qualification and evidence recording.

**Never:** Substitute Development catalog trust, fixture grants, unsigned activation, fake provider data, public SDK routes or a generic Dapr subscription for EventStore delivery.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|
| Project staging | Explicit profile, retained image, scope, authority and catalog inputs | Owner provider opt-in and HTTPS POST routes for capture, submit, approve, correct and ledger | Missing or invalid input refuses rendering or admission |
| Private SDK | Query, process, delivery or rebuild | EventStore workload and app-channel checks on 8081, private authorized runner access | Public path remains unreachable |
| Recovery | Recovery or workload removal | Human ingress closed, retained state preserved | Existing rollback procedure applies |

</frozen-after-approval>

## Code Map

- `src/Hexalith.Platform.Composition/PlatformTimesheetsBinding.cs` owns the local Builds entry. The maintained hosted fallback lives in `eng/timesheets-deployment/{chart,environment-chart}`.
- Timesheets `f100d2fed37af1bd2ab469b05acae2bc57100dac` provides `docs/project-capture-to-ledger.md`, `AddTimesheetsProjectWorkflow`, `ProjectWorkflowEndpoints` and the qualification CLI. Platform retains owner gitlink `979fff962d437f24541db64b3fc0a0072b784526`. Record these separately from retained image provenance. The owner draft is `spec-6-8-qualify-the-deployed-project-workflow-2.md`.
- EventStore 5.8.0 (`b100b81c756c257dd3b58fe21a465890323d1680`) supplies route guards and projection dispatch. Its default validator is Development-only. Production catalog trust, independent host observations, and committed activation require supported receiver host bindings.

## Tasks & Acceptance

- [x] `eng/timesheets-deployment/chart/` — Bind opt-in workflow scope, approved policy decisions, HTTPS gateway authority client and workload issuer; use existing Secret references. Add only the five authenticated POST matchers with a controller-qualified anchored match for entry IDs.
- [x] `eng/timesheets-deployment/environment-chart/` and hosted enrollment inputs — Preserve Dapr admission and listener isolation. Bind tenant-scoped EventStore registration, delegated query requirements and the committed owner inventory for the four process receivers, ledger query, and `approved-time-ledger` and Activity Type delivery. Require a supported production activation and opening generations before opening ingress.
- [x] `eng/timesheets-deployment/test_hosted_chart.py` — Test values refusals, exact match reachability and negative paths, listener isolation, recovery, Secret refs and packaged rendering. Verify Release host composition and catalog contracts against pinned packages.
- [x] `eng/timesheets-deployment/story-6-8-operator-handoff.md` — Record revisions, digests and missing inputs, HTTPS public and private endpoints, tenant and approval scope, Secret reference inventory, SDK signer and bounded restart/rebuild hooks. Describe correlated receiver admission, authoritative second-tenant stream comparisons, populated-comment suppression and committed generation promotion evidence. Name EventStore, Timesheets, Platform, Identity, Tenant, Legal and Release owner inputs.

**Deployed qualification gate**

- [ ] After owner inputs and authorization, verify that the named second tenant receives an opaque denial, including cases with existing state. Record zero persisted effects and committed promotion evidence in the Timesheets Story 6.8 record.

**Acceptance criteria**

- Given a complete staging input set, when the charts are rendered, then Project providers are configured and only the five human Project POST routes reach public port 8080.
- Given production catalog trust or deployment inputs are unavailable, when the package is reviewed, then each missing input has an owner and deployed activation remains gated.
- Given an authorized deployed run, when CLI and EventStore evidence are recorded, then Story 6.8 advances only after restart, rebuild, persisted isolation and promotion pass.

## Implementation Notes

The environment chart renders the exact registration and catalog requirements for the retained EventStore Gateway. Live activation and the named second-tenant existing-state result remain owner-provided qualification gates. The 24 passing hosted tests cover the Project staging, private SDK and recovery matrix rows through actual Helm renders. The pinned owner host passed 2 Release workflow tests and its CLI passed 15 stub tests. The 31 historical preparation tests passed from the identical Platform baseline with its direct owner references, and the 16 inspection tests and foundation compatibility test passed in the isolated worktree.

The Project profile exports the exact private Gateway workload command and status paths and scopes. Review tightened path and URI validation, added distinct catalog Secret bindings and matched each projection and evidence annotation in the rendered output. The operator handoff identifies the exact chart Git trees and the live control, admission and withdrawal procedure.

## Spec Change Log

## Review Triage Log

| Finding | Verdict and route | Evidence |
| --- | --- | --- |
| Blind 1 | Medium, patch | The owner requires alphanumeric ID edges. The ingress and positive test permitted punctuation. |
| Blind 2 | Medium, patch | Annotations carry digests only. Release preflight must compare evidence to the exact rendered release and actual TLS listener. |
| Blind 3 | Medium, patch | The two Helm input documents can drift. Derive and compare scopes before release to protect both independently retained packages. |
| Blind 4 | Medium, patch | The SDK requires a dedicated Redis component and a DNS-label name. The generic chart name was broader. |
| Blind 5 | Medium, patch | The private app store Secret was the only allowed Kubernetes Secret, leaving no credential access for a dedicated authority Redis component. |
| Blind 6 | Medium, patch | The ordinary Service waits for ready endpoints and the app waits for commit. Require the owner's pre-readiness private control path. |
| Blind 7 | Medium, patch | The SDK parses port and normalized path. The chart compared unparsed strings. |
| Blind 8 | Medium, patch | The CLI needs a private TLS origin distinct from the HTTP app channel. The peer selector must identify the terminating proxy workload. |
| Blind 9 | Medium, patch | Planned staging application RBAC omits delete. The handoff needs approved withdrawal and removal authority. |
| Blind 10 | High, defer | The offline probe assertion does not exercise a production Timesheets receiver. The EventStore and Timesheets owners must supply supported host bindings and committed activation. |
| Blind 11 | Medium, patch | A Redis-only test fixture left the issuer, DNS, Dapr and authority gateway flows unrepresented. |
| Edge 1 | Medium, patch | The same ingress ID mismatch permits owner-rejected IDs. |
| Edge 2 | Medium, patch | Invalid ports and authority path normalization are demonstrated SDK refusal cases. |
| Edge 3 | Medium, patch | Malformed matchLabels can render and be refused by Kubernetes. Validate label names and values. |
| Edge 4 | Medium, patch | The CLI accepts punctuation-edge IDs that the owner refuses. The handoff needs the server rule. |
| Edge 5 | Medium, patch | The CLI reads HTTP rebuild histories after restart. Refresh complete histories after the four writes and before the restart hook returns. |
| Edge 6 | High, defer | The package graph compiled and passed owner tests. Positive and negative readiness transitions still require the real production binding and catalog. |
| Verification 1 | Medium, patch | The reviewer removed an opening receipt annotation and the prior tests passed. Assert the exact annotation map. |
| Verification 2 | Medium, patch | Swapped projection names and a dropped Party query escaped tests. Assert exact route bindings and authority inputs. |
| Verification 3 | High, defer | The owner Release fixture substitutes the catalog. It cannot prove the chart-configured receiver readiness transition. |
| Verification other 1 | Medium, patch | Helm accepted port 65536 and .NET rejected that origin. |
| Verification other 2 | Medium, patch | The owner refuses punctuation-edge IDs treated as positive by the chart test. |

## Verification

- Run Helm chart tests and package/render checks with synthetic values. Build Timesheets against pinned Release packages and run the focused Project workflow tests. Validate the operator CLI against its existing stub tests.

Planning baseline on Platform `895c88296e7ae714af674e2c5f3e86bb968d1cfb`. Existing Helm chart tests passed 15/15. On the exact Timesheets source and its pinned Builds catalog, the Release build passed with zero warnings and focused Project qualification passed 2/2. CLI stub tests passed 15/15. These results precede chart implementation.

Final verification after review passed 24 Helm chart tests, 16 inspection tests, one foundation compatibility test and 31 historical preparation tests. The exact Timesheets Release package-mode build passed with zero warnings and errors, both focused workflow tests passed, and all 15 CLI stub tests passed. Production catalog readiness, authoritative receiver and isolation evidence, and Story 6.8 closure remain gated.
