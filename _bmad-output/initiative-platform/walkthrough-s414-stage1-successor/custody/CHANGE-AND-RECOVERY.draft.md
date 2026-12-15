# Story 4.14 · Proposed certificate fencing change and recovery

**Unsigned · Do not execute · Stage 1 held**

Prepared for Administrator review on December 14, 2026. The [evidence index](change-and-recovery.draft.json) binds the public inputs and lists unresolved live fields. This draft grants no authority to access a host, restart an API server, sign, issue credentials, modify RBAC or deploy applications.

## Decision requested next

Assess whether the Administrator can recover the API server from outside Kubernetes. The [historical host recovery record](../../../../eng/cluster-management/QUALIFICATION.md#L33) describes an independent route. The current review has no proof that an operator can use it during an outage. Obtain separate, limited read authorization before checking the host. A successful login alone cannot prove restoration.

## Scope and evidence

The proposed change would restrict requests authenticated with the four original December 8 certificates, covering shared, environment, application and observer. Use the complete fingerprint and username pairs in the [public inventory](local-inventory.json). All four expire on December 8, 2027 at 20:21:46 UTC. The [custody review](README.md#local-possession-check) leaves other copies and historical use unresolved.

The [earlier observation](authorization-modes-20261214T130030Z.json) reported Node and RBAC authorizers. The proposal evaluates a narrowly matched denial before those authorizers. The [offline experiment](lab/README.md) distinguished a replacement with the same username. The lab checked two operations. It does not establish certificate revocation, every API path, existing sessions, or coverage of other endpoints. The lab responder and generated credentials are disposable fixtures. Never install them on the target.

| Evidence | Decision consequence |
|---|---|
| [Preflight](lab/preflight-result.json) | Invalid startup failed in a separate sandbox. The baseline process and independent access survived. The valid configuration gave eight explicit denials and twelve successful controls. |
| [Transition rehearsal](lab/rehearsal-result.json) | A bad reload left the running restrictions intact. Cold startup failed with the same invalid configuration. An independent host action restored the known restricted configuration. |
| [Webhook outage](lab/result.json) | Eight HTTP 500 responses during outage provide no explicit denial evidence. Stop verification on any error. |
| [Role review](retired-access-20261214T093331Z.json) | No direct grants were observed. Permission reviews alone cannot establish an effective certificate fence. |

## Conditions before requesting a live change

1. **Recovery and availability.** Identify the responsible operator and independent verifier. Verify a host route independent of the Kubernetes API, tested recovery material available outside the API, the current host identity, and a bounded interruption budget. Agree on a deadline for abandoning the change early enough to recover. Verify snapshot, restore and recovery evidence for the entire applicable window. The [retained Stage 1 recovery attestation](../../../implementation-artifacts/evidence/epic-4/4-14/s414-stage1-recovery-20261213/current-recovery-point.json#L7) expires at 17:45:39 UTC on December 14. It cannot authorize this change.
2. **Exact implementation.** Identify the owner of the actual control-plane configuration, every serving instance and every route in scope. Review a production implementation with protected transport, availability, error handling, logging, independent health checks and a documented lifetime. Account for requests lacking the expected credential identifier, cached grants, long-running requests, maintenance and restarts. Stop if complete coverage cannot be demonstrated.
3. **Preflight and recovery bytes.** Bind the source revision, target UID, server and CA, deployed binary digest, present configuration digest, proposed configuration, dependency digests, and independently stored restricted recovery configuration. Validate exact proposed and recovery inputs in an isolated matching environment with a reviewed mapping for synthetic credentials. Verify the proposed bytes again immediately before use. The current [template](lab/authorization.template.json) and [preflight](lab/preflight.py) qualify only the synthetic lab contract. They do not validate arbitrary live bytes.
4. **Proof design.** Before rollout, agree on direct enforcement evidence for each original fingerprint on every applicable instance, trusted attribution and freshness, plus an independently authenticated positive control. A review of usernames, a missing CSR or a generic failure is insufficient. Neither retired key use nor new certificate issuance is authorized. If a valid proof cannot be obtained without additional access, stop for a separate decision.
5. **Explicit authority.** Require reviewed exact operations, effects, digests, UTC window, interruption budget, stop criteria, independently authorized recovery actions and accountable operators. A fencing change and the four-object Stage 1 decision are separate. No decision is ready to sign in this packet.

## Proposed sequence after separate authorization

| Phase | Required evidence or stop |
|---|---|
| Before change | Recheck identities, inputs, current access, recovery readiness, time remaining and independent controls. Stop before touching the target if any differ. |
| Change | Use only the approved target and bytes within the approved window. Preserve existing roles and bindings. Stop on configuration drift, failed readiness, partial activation, any unexpected impact or exhausted recovery margin. |
| Independent verification | Confirm the loaded policy on every serving instance. Require direct evidence for each old fingerprint, the expected fresh identity controls when separately issued, unrelated access, independent Administrator access and an unaffected application boundary. Verify again after any reload or restart. |
| Closeout | Retain sanitized observations with timestamps and digests, denial causes, controls and verifier identity. Keep all holds on an incomplete or inconclusive result. |

## Recovery and failure handling

- **Invalid candidate before activation** — Reject it and keep the running configuration untouched. Rebuild and recheck the complete candidate.
- **Rejected reload** — Confirm which configuration is loaded. Pause changes and prevent a restart with rejected bytes. A surviving process alone does not demonstrate a safe cold start.
- **Unavailable API or failed startup** — Use only the independently authorized host recovery path and the reviewed restricted recovery bytes. Recheck their digest, API health, target, Administrator, original role and binding identities, denials and unaffected controls. If no such action is authorized, stop and escalate to the named recovery owner.
- **Webhook failure, wrong denial or unexpected grant** — Keep issuance and Stage 1 closed. Treat HTTP 500, timeouts and missing results as inconclusive. Require independent re-verification following recovery. Returning to an unfenced configuration would invalidate any fence claim and requires its own explicit risk decision.

## Separate decisions still outstanding

Follow the [successor handoff](../../../../eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md#L11). Reconcile all earlier custody and later attempts. Obtain separate authority for the issuance preflight and three-principal issuance with authenticated readback. Keep the application identity unissued and unbound. Bind the actual public disposition to the fresh receipt. Collect the separately authorized full target last and recheck recovery for the window. Stage 1 remains subject to its own four-object decision and independent readback.
