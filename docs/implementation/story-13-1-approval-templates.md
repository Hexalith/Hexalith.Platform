# Story 13.1 approval requests and closure

**Unsigned planning templates · all permissions withheld · 2026-12-20.** [Proposal 1](story-13-1-operator-decision.md) authorizes offline preparation only. These worksheets cannot be submitted to the operator service. Never fill them in here. Automation prepares a separate exact record in the protected system for each action. Only a verified decision from the authorized role can release that action.

## Minimum human actions

1. **Release owners** authorize the exact producer changes and CI scope when ready. Reuse an existing qualifying release with verified provenance where possible. One review session can cover the release sequence and conditional adoption. Confirm final source agreement against the resolved digests, including Works approval of disposable scopes and controls. Stop for changed inputs. Works CI currently requires the held race. If the selected release needs an independent package path, Works, Builds and CiCd must explicitly approve that policy and its delivery first.
2. **Infrastructure owner** authorizes one bounded component rehearsal and its cleanup. Select an isolated host and approved trust facility. If operator or signing identities do not exist, the responsible authority must enroll them independently first. The runner cannot authorize its own trust roots.
3. **Platform Identity and the realm operator** attest their scopes separately. An authorized execution owner then releases one specific window. One person may perform every role they actually hold, using separate authenticated decisions. Repository access supplies no role. Review the generated bindings together without copying technical values.
4. **Operator and ordinary user** authenticate independently. Initiate login from the protected browser session and complete the ordinary interactive login on each start. Repeat only for explicitly approved isolated controls or a new window. No manual token handling. Review the resulting two reports and independent closure before deciding 13.1 separately.

Automation collects identities by reference, prepares requests, checks freshness, performs only authorized changes, observes outcomes and initiates cleanup even on cancellation. A missing approval, expired window, uncertain effect or incomplete cleanup stops forward work. No request covers 13.2, Step 5b, the race, acceptance, cutover or production.

## Shared envelope

Copy this field list into the protected request generator. Empty, unsigned, placeholder, duplicate or unrecognized values always fail. Use opaque nonsecret references for people and resources. Keep the protected mapping, exact decision bytes, signatures and trust data outside the repository and reports.

```text
schemaVersion = 1
purpose = <one purpose below>
decisionId = <unique UUID>
requestDigest = <immutable scope digest>
selectionDigest = <exact inputs for this stage>
runId = <reserved UUID>
role = <authorized role for this purpose>
approverRef = <protected role-holder reference>
decisionRef = <immutable decision reference>
decidedAtUtc = <UTC>
validFromUtc = <UTC>
expiresAtUtc = <UTC>
disposition = WITHHELD
allowedActions = []
dependencies = []
revocationRef = <current protected register>
```

Sign the exact final record separately for each purpose under `hexalith-works-registry-<purpose>`. Pin principals, role assignments and verification trust independently of the request. A later denial or withdrawal wins. A replacement needs new decision IDs. Reserve a run ID before technical preparation. Bind the final candidate and infrastructure reports as they become available. An earlier approval never claims a future observation. No missing value may be inferred from this file.

## Purpose-specific request cards

Each row adds fields to the shared envelope. Generate one record per applicable owner and purpose. Default to no actions. List only named actions the owner explicitly allows.

| Purpose and holder | Required scope and dependencies | Limit |
| --- | --- | --- |
| `release` · respective owner | Repository, reviewed commit/tree, package IDs, intended stable versions, predecessor constraints, approved workflow and CI actions, applicable package eligibility policy and its owner decisions, delivery revision, authorized operator, rollback owner | Only the named release or adoption action. Verify actual tags and hashes before the next action. No caller infrastructure |
| `source` · Platform, Works, EventStore separately | Final Platform, deployed Works, distinct coordinator and EventStore commits/trees, Builds, CiCd, tool and lock hashes, archives, guard deltas, all 20 intents, catalog, exact CI and compatibility report references, controls and two disposable scopes | Source agreement only. Include Works approval of scope isolation. No writer |
| `infrastructure` · infrastructure owner | Source references, VM and isolation policy, DNS records, port reservations, certificate profiles and trust changes, pinned images and tools, component test list, cleanup identity, cancellation contact, rollback inventory and deadline | Only the declared host changes, disposable component probes and teardown. No caller, selected run realm, Works writer or business dispatch |
| `identity` · Platform Identity | Source and component evidence references, exact endpoints, client, issuer, direct human flow, custody and file boundary, private peers, grant matrix, observation controls, lifetime, rotation, revocation policy | One Development selection under proposal 1 |
| `realm` · realm operator | Same selection, protected ordinary subject reference, tenant availability, start-specific addresses, two empty scopes, direct session provider, administration boundary, enrollment method, observer, cleanup owner and independent inventory reference | One subject across two fresh realms. Operator has no Works permissions |
| `execute` · execution authority | Same selection, exact Identity and realm decision IDs and digests, evidence references, actions, starts, approved controls, operator reference, cancellation route, cleanup deadline and independent recovery authority | Explicit caller provisioning and exercise only. At most 60 minutes from authorization, shortened by every applicable expiry |

The effective live window starts no earlier than the latest applicable start and ends at the earliest applicable expiry or 60 minutes from release. Never extend it by refresh or restart. Revalidate immutable historical receipts for the authorized action at its time and all current grants before use. Recovery authority survives caller expiry and only permits fenced teardown. Separate destructive repetitions require fresh scoped permission. No auto-renewal of decisions.

## Generated records for review

- **Per start** record run and start references, protected enrollment and realm references, verified issuer and public key references, policy and catalog digests, readiness UTC, effective expiry, scope reference and observation source. Check these before login. No hand-entered readiness flag.
- **Closure** binds both report digests, each required case outcome and observer check, rotation, prior revocation, per-resource removal results, independent verifier reference and UTC, unresolved exceptions by constant code and a separate review disposition initially withheld. Preserve a failed attempt even after successful cleanup.

Use the [readiness contract](story-13-1-readiness.md) for proof boundaries. Do not retain subject values, keys, credentials, approvals containing private data, cookies, tokens, private paths, raw receipts, delegations, request payloads or event bodies in evidence.
