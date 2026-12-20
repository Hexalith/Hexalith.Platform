---
id: 1
type: story
title: "Authorize a Development UI caller across Works restarts"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-02, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/contracts/realm-contract-v1.md, docs/works-host-parity.md, _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md]
after: ['2.4', '3.4', '3.5']
refined: true
hitl: true
risk: high
---

# Authorize a Development UI caller across Works restarts

## Description

Platform Identity enables an ordinary caller for independent Registry qualification. The authorized operator provisions and renews access across both starts.

## Requirements

- **E13-REQ-01 — Opt-in:** WHEN the approved Development Registry run starts, Platform shall compose one distinct confidential server-side UI client in the run's `hexalith-local` realm.
- **E13-REQ-01 — Subject:** Platform shall derive tenant, domain and operation grants from the approved human subject's protected enrollment.
- **E13-REQ-01 — Surface:** EventStore shall require exactly one authenticated `eventstore:surface=ui` for the four public actions.
- **E13-REQ-01 — Scope:** Platform shall limit this subject to the permissions in the verification table.
- **E13-REQ-02 — Renewal:** WHEN the realm changes, the confidential client shall obtain fresh authority for the approved subject before resuming access.
- **E13-REQ-02 — Handoff:** The confidential client shall atomically replace the short-lived access credential at the same private path.
- **E13-REQ-02 — Cleanup:** WHEN the run ends, the operator shall remove disposable access, sessions and credential files.
- **E13-REQ-06 — Refusal:** IF approval, enrollment, custody or renewal fails, THEN the integration shall block affected requests without fallback.
- **E13-REQ-06 — Isolation:** IF the caller lacks authorization, THEN EventStore shall deny access without target mutation.

## Engineering work

1. Reproduce the [reviewed selection](../epic-qualify-the-works-registry.md#selection-to-reproduce-before-engineering). Extend the value-free realm declaration, validation, Works selection and import together. Document opt-in, operator setup, renewal and teardown. Keep all other profiles unchanged. Use separate run secrets, one surface mapper, full scope off and an approved interactive code flow with an exact non-loopback, non-wildcard redirect.
2. Keep tokens on the confidential server under AD-14. Establish that the approved private file and its consumer stay inside that boundary. Expose only `WORKS_REGISTRY_TENANT` and `WORKS_REGISTRY_BEARER_FILE` as caller inputs to the verifier. Never export tokens to a CLI, browser, CI input, arguments, environment, source, logs or evidence. No refresh material in the file.
3. Coordinate a bounded handoff after realm readiness on **each** start, before submission, polling or reads. Recheck issuer, audience, subject binding, current grants and lifetime. Honor refresh rotation and zero reuse. Require login or re-enrollment when the issuer or enrollment changes. Preserve rereading on every request. On timeout, report the missing prerequisite without secret values.
4. Add realm generation, permission, file and restart regression tests. Provide a standalone access check using the existing run-owned host, separate from the race. Apply the [pre-launch checks](../epic-qualify-the-works-registry.md#checks-before-live-work) before live verification. Supply sanitized per-start issuer and policy identifiers, permit/deny outcomes, renewal and cleanup results. Give 13.2 the standalone check, operator procedure and test evidence. Provision fresh access for each subsequent run.

## Human approvals and actions

**Pending.** Platform Identity approves the client, redirect, confidential server boundary, subject grant matrix and renewal procedure. An authorized realm operator selects one disposable canonical `sdk415-tree-*` tenant (depth 32, quota one), approves the ordinary subject and provisions the run. The human signs in again when required. Record approver, role, time, run scope, expiry and decision reference without secrets. Repository ownership confers no operator authority.

Engineering can implement disabled-by-default support and tests before approval. No real enrollment, live access or completion claim until approvals and both-start verification exist. If the harness would require a token outside the server, or exact grants cannot be expressed, stop that path and report the contract gap to Identity and the affected owner.

## Invariants & Boundaries

- INV-1 — Authority. No admin, wildcard, service account, trusted effect, password grant, offline access, token exchange or test issuer for this client. Preserve McpCli's agent class, Folders exclusion and existing workload bindings.
- INV-2 — Deployment. Keep Registry refusals for `Platform:Identity:Enabled` and `Platform:Works:SyntheticIdentity`. Preserve the input guard. No invocation of the race to test access.
- INV-3 — Evidence. Keep secret values out of the approval record and failure diagnostics.
- INV-4 — Ownership. Exercise existing authorization and catalog policies without changing domain behavior or eligibility.

## Verification

| Case | Input | Required observation and check |
| --- | --- | --- |
| E13-REQ-01 | Inspect generated import with opt-in absent, ordinary preview, other profiles and attempted production Registry | No new identity or grant by default. Production Registry still refuses. No conflicting mapper, broad scope or client secret in the declaration. |
| E13-REQ-01 | Approved ordinary user, run issuer, `hexalith-eventstore` audience, one tenant, only `work` and `work-tree` | On both starts exercise parentless `CreateWorkItem`, `AssignWorkItem`, `ClaimWorkItem`, public `RequestChild`, corresponding status polling and authorized `StreamRead` with valid state. Compare actual gateway outcomes to the allowlist. Use independent roots without contention. |
| E13-REQ-06 | Other tenant, domain, subject or operation, parented Create, AdmitChild, ReserveWorkTreeEdge, AuthorizeChildCreation, AttachWorkTreeEdge or SpawnChild | Denied. No privileged read, dispatch or append. Test all remaining catalog actions outside the allowlist. |
| E13-REQ-06 | Wrong issuer or audience, expired or revoked authority, missing or duplicate surface, forged header, agent or service origin including a chained call | Authentication or authorization fails. No new grants via exchange or via a correct audience alone. |
| E13-REQ-02 | Restart with a recreated realm, stale file, then fresh approved login | Old authority fails. New access works through the same file path for commands, polls and reads. Observe rereads after rotation and cleanup on success, cancellation and failure. |
| E13-REQ-06 | Missing tenant, wrong prefix, blank, malformed, oversized, linked, shared or misplaced file | Refuse unsafe input. Linux requires an absolute physical path outside source and evidence, no links, owner-only permissions such as 0600 and 1–32768 bytes. |

## References

- Parent — [Works Registry qualification](../epic-qualify-the-works-registry.md)
- Architecture — [AD-6 and AD-14](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md)
- Contracts — [realm generation and refresh](../../../../../docs/contracts/realm-contract-v1.md), [Registry qualification in Development](../../../../../docs/works-host-parity.md#registry-qualification-in-development)

## Notes

High risk because a broad grant would expose internal operations. As an additional check, inspect sanitized failure artifacts after interrupting credential replacement. Verify that no partial value or secret escaped.
