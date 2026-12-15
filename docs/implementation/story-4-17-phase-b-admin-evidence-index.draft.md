# Platform 4.17 Phase B Admin companion evidence index

**Draft · No observations recorded · `BLOCKED_NOT_FOR_EXECUTION`**

Use this Admin section of the Phase B companion evidence index for the [owner-query composition slice](story-4-17-phase-b-approval-package.md#platform-composition-slice). Platform 4.17 retains the index and sanitized evidence. EventStore supplies application assertions, Platform 4.16 supplies loaded readbacks, and Security, the DBA and affected workload owners attest their boundaries. Keep the closed EventStore 3.21 Phase B v1 receipt keys.

## Candidate and evidence binding

- Freeze the execution profile ID and SHA-256, Platform and owner workload commits, immutable declaration/package and workload image identities, and SHA-256 for the candidate render, expected policy, loaded-policy readback plan and assertion plan. Bind the approved decisions and their immutable references in the [attempt manifest](story-4-17-phase-b-owner-query-attempt-manifest.draft.json).
- For each observation record the candidate digest, exact qualification or rehearsal authorization and attempt ID, cluster ID, namespace UID, UTC interval, app and pod UID, app and sidecar image IDs, loaded policy/configuration digests, Component scopes, actual receiver and downstream principal and approved data target. Use the same candidate and readback plan for every result. Record any separately authorized update's exact before/after hashes and the consuming pod identities. Resolve any identity drift before crediting a result.
- Record each expected and observed outcome, producer, independent reviewer, result, sanitized artifact locator and raw-byte SHA-256. Link dated, authenticated owner attestations the same way. Qualification and rehearsal each get their own attempt-bound set of results. Bind accepted qualification evidence to the frozen inputs before rehearsal approval, and link rehearsal results back to the signed input digest after execution. Record refusals, skipped checks and stop reasons without pass credit.

## Required observations

| Check | Expected observation | Evidence and result |
| --- | --- | --- |
| Cold start | Start the final workload and sidecar under final default-deny policies and grants. Read back the loaded bindings and Admin's absent state and database access. Record `/alive` and readiness, then the first authenticated read of an owner-seeded synthetic record as an independent assertion. Correlate that read with the approved receiver and downstream principal. Show zero Admin DB sessions, DDL, DML, migration locks, fallback or elevation. | Pending |
| Fresh-pod restart | Replace the pod and sidecar and show new pod/session identities. Recheck loaded policy, scopes, grants and readiness and repeat the same protected read without retained sessions, caches or bootstrap credentials. With HotReload off, repeat readback and the protected read after each approved policy-only and HTTPEndpoint-only update, restarting all consuming sidecars before readiness. For applicable rotation, demonstrate fresh current-credential success and fresh retired-credential denial. | Pending |
| Runtime | Verify every approved read and its scope, provenance and bounded result. Record denial of wrong caller app, namespace or trust domain, route, verb, credential, role and tenant, and mismatched AD-28 context. Record denials for direct receiver app-port and sidecar access, raw actor and generic state APIs, direct DB access, writer-role assumption, mutating Admin jobs and Lifecycle signing. Verify no protected effects for denied operations, no direct Admin access to actor or Tenants storage, and lawful EventStore operational writes and actor persistence as positive controls. Compare before/after persisted state and owner effects across the configured health-history, retention/TTL, cleanup and retry windows. Attribute scheduled writes to authorized owners. | Pending |

Keep tokens, private keys, data payloads and secret values out of the index and retained evidence. Missing observations or an unapproved or mismatched candidate keep the corresponding result pending or failed.
