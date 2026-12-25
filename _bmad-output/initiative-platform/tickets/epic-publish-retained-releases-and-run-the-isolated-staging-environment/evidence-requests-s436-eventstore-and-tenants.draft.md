# Story 4.36 · Requests for EventStore and Tenants

**Unsent drafts · 25 December 2026.** [Platform review](tickets/story-obtain-the-eventstore-staging-admission-predicate-result.md) · [Story and acceptance cases](tickets/story-obtain-the-eventstore-staging-admission-predicate.md)

Please return existing owner qualification records for the **same released gateway and Tenants build**, or identify unsupported cases and the responsible owner. Include the common evidence below with each reply. This request grants no access, deployment, test run, group change or contact with production.

## To EventStore

**Subject — Released gateway support for the staging tenant lifecycle**

Which release enforces the staging exception for a non-administrator synthetic actor? Platform selects `Hexalith.EventStore.Gateway` 7.5.1. We also reviewed 7.6.0. We could not establish the following from either release.

1. Supply the published Gateway package and matching contracts, configuration reference and release qualification. Define the issuer, audience, authenticated client and surface, actor and workload identities, exact `eventstore:synthetic` name, type, value and handling of missing or conflicting claims. Platform currently maps the string `"true"`. Explain how current human or synthetic group membership is verified. Neither a flag nor a tenant claim grants admission.
2. Identify the trusted binding from `hexalith.realm-contract.v1` to the gateway. Cover the environment, single configured synthetic tenant, admission groups, `platform.stagingTenantLifecycle`, flow declaration, allowed operations, run and target tenant. Specify disabled and invalid settings and the production validator. Include the exact creation marker format, how it stays immutable and how the gateway attests the creation, original actor and originating surface. Distinguish the fixed tenant, managed tenant ID and command storage scope.
3. Show how later reads, writes and cleanup match that attestation and recheck current admission and normal permissions. For chains, identify how the original actor, effective surface and task-bound operations survive each hop. Identify any unsupported paths explicitly.
4. Before the first asynchronous cross-module step, supply the live projection from realm admin events, its declared maximum staleness with units, freshness and revocation checks, restore invalidation and rebuild evidence. Show the replay result after group removal. Keep asynchronous paths blocked without this proof. The export lag decision in Story 4.9 cannot supply the projection bound.

## To Tenants

**Subject — Review of `tenant-management` on `tenant-api` and its cleanup**

Which owner-approved operation sequence can a synthetic actor complete under normal authorization? The 8.2.4 declaration lists `create-tenant` and `get-tenant`. The aggregate requires a verified global administrator for creation. The read requires membership or current administrator authority. Please return an approved mapping or identify the exact missing operation or permission.

1. Identify the release and declaration, surface, route and command/query identities, required ordinary permissions, run-scoped ID rules, marker and creation evidence, allowed use and cleanup operation. Show how admission and domain authorization both hold without granting administrators' rights or access to other tenants. Keep the fixed `create-synthetic-tenant` operator task separate.
2. Supply the Tenants reviewer identity and disposition bound to the exact declaration and flow-to-check mapping digests, including stable check IDs. Identify how the aggregate and projections preserve the marker and exclude attested synthetic creations from real-tenant views and totals. Specify cleanup confirmation and how any leftovers are reported with the creating run. A leftover report cannot establish that an untested cleanup was authorized.
3. Correlate the allowed trace and denied cleanup below with EventStore. Return before/after tenant state and authoritative event or projection references. For [4.37](tickets/story-clear-the-tenants-checks-for-retained-publication.md), separately identify a safe read-only `tenant-read-smoke` against the fixed tenant and, with the Administrator, an authorized positive `global-administrator-management` scenario. If either is unsupported, leave it blocked. No administrative credentials for a suite.

## Common evidence for both replies

**Identify the build once per run.** Supply owner and reviewer, repository, release tag and full source commit, package IDs and versions, SHA-256 of exact archives, locked content hashes, expected and loaded assembly identities, applicable image digests, release provenance and immutable qualification run and artifact references with digests and UTC times. Bind the results to the tested gateway, Tenants services, configuration and declaration digests, surface, flow, mapping and run. Identify the test profile and any skipped or unsupported cases. Use an isolated production-profile receipt for production cases.

**Correlate the two traces.** Use opaque actor, tenant, run and correlation references. For each step show the authenticated client class, current grant decision, actor and original actor, creation attestation reference, expected and observed gateway and domain outcomes, and independent state readback. For each refusal demonstrate no tenant change, including no effective creation, mutation or cleanup. Distinguish refusal audit records from business effects. Keep credentials, raw tokens, user data and event bodies out of the reply.

| Case | Evidence requested |
| --- | --- |
| Ordinary access | Admit an authorized human with the appropriate group. Admit a standing synthetic group member only for the configured tenant. Refuse missing group, wrong tenant or missing normal permission, even with the flag. |
| Allowed lifecycle | In staging with the clause enabled and declared flow, synthetic client and group member A creates marked run tenant T. Show persisted creation naming A, authorized use by A, then cleanup by A. Include a verified original-actor hop for each supported chain. |
| Different actor | While T still exists, independently admitted synthetic actor B in the same group attempts use and cleanup of A’s T. Refuse both. Show unchanged T before A cleans up. Repeat with a mismatched original actor. |
| Creation controls | Separately refuse flag alone, marker alone, absent marker, non-synthetic client, absent grant, disabled or absent clause, undeclared flow or operation, and a target outside the run. |
| Continuity and replay | Refuse marker change, missing or mismatched creation evidence, wrong tenant, and substitution of a workload for the actor. After removal of A’s group grant, replay a previously valid chain. No further operation may be authorized. |
| Asynchronous boundary | Refuse unknown, unavailable, stale, revoked or restored projection state. Show denial until rebuilt from live authority after restore, including continued denial for revoked A. |
| Production | Return two independent receipts. The validator rejects configuration containing the staging clause. A valid production profile denies marked run-scoped creation even for an otherwise authorized synthetic member. No production tenant creation or deletion. |
