---
title: '3.7: Onboard a run-scoped Folders probe caller'
type: 'feature'
created: '2026-12-04'
status: 'done'
route: 'dispatch'
baseline_commit: 'f8f2f6963d44b03817143f760aa8c0af46970ea4'
story_key: '3-7-discover-enabled-operations-through-connected-mcpcli'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-3-context.md'
  - '{project-root}/docs/contracts/realm-contract-v1.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** A complete local run can generate the McpCli login client, but not a human identity whose signed tenant and command grants let it attempt the Folders probe.

**Approach:** Add opt-in onboarding for one human test caller in the interactive complete Development run. Prove real PKCE sign-in and the exact EventStore gateway admission boundary independently of whole-environment readiness.

## Boundaries & Constraints

**Always:** Bind the identity to the runner-owned realm and synthetic tenant and enroll it in `hexalith-synthetic-admission`. Expose one predictable username and require a caller-supplied password through the Aspire secret parameter `folders-probe-password`, never a default password. Keep the existing public McpCli client, RS256 issuer and audience, and PKCE S256 loopback-only login. Issue only the Folders domain and the exact CreateFolder wire permission to the enrolled human. Other identities must not inherit these grants.

**Never:** Put credential values in import files, descriptors, arguments, or logs. Do not grant the caller a service credential, operator/admin role, wildcard permissions, password grant, or authority to write token attributes. Do not change hosted, individual-module, Works, native-test, or candidate profiles. Tenant membership and Folders organization ACL provisioning remain owner-controlled. This increment does not implement McpCli login/keyring, automate owner provisioning, or mark either story accepted.

## I/O & Edge-Case Matrix

| State | Expected behavior |
|---|---|
| Opt-in absent | Realm behavior stays unchanged and no human or credential resource is added |
| Opt-in with a valid complete Development run and credential | The new caller can sign in and receives only the signed run tenant, Folders domain and exact command grant |
| Opt-in in another profile or without a required credential | Refuse before adding resources, using a constant diagnostic with no credential value |
| Another subject, tenant, route, or unapproved flow | No new grants for another subject; wrong target and unsupported authentication flow are refused |

</frozen-after-approval>

## Code Map

- `src/Hexalith.Platform.Composition/PlatformAppModel.cs` owns `ComposeRun`, profile preflight and `PrepareDevelopment`. Gate `Platform:FoldersProbe:Enabled` before graph mutation on a valid complete interactive Development run with no test, candidate, or qualification attachment. Use the existing run identity and tenant, not a configurable tenant override.
- `src/Hexalith.Platform.Composition/PlatformLocalRealm.cs` owns `PrepareDevelopment`, `PrepareLocal`, `RenderImport` and `PreparedRealm.AddResource`. Thread a typed opt-in through this path. Use the existing Keycloak env-placeholder and secret-parameter pattern, keeping the probe password Keycloak-only. Map only protected subject attributes, not client-wide static grants. Preserve the committed value-free realm contract.
- EventStore's `ClaimsTenantValidator` and `ClaimsRbacValidator` consume `eventstore:tenant`, `eventstore:domain=folders` and the wire-type permission `Hexalith.Folders.Commands.CreateFolder`. Folders' owner declaration identifies CreateFolder as agent-eligible. Folders' `FoldersTenantEventHandler` consumes `UserAddedToTenant`, and its authorization also requires a Folders organization ACL. Keycloak membership alone does not establish either owner-side authorization condition.
- `tests/Hexalith.Platform.Composition.Tests/PlatformLocalRealmLiveTests.cs` already exercises disposable Keycloak browser login and token exchange. Reuse its PKCE helper and the render and resource assertions in `PlatformLocalRealmTests.cs`; run the focused live test with the existing live smoke switch.

## Tasks & Acceptance

- [x] In `PlatformAppModel.cs` and `PlatformLocalRealm.cs`, add the profile gate, one human subject, scoped claims and password binding. Keep owner and operator paths unchanged.
- [x] In `PlatformLocalRealmTests.cs` and `PlatformLocalRealmLiveTests.cs`, test all matrix cases, including actual signed access-token claims, another user, wrong tenant/command, and no secret in rendered artifacts. Exercise the EventStore validators on the resulting claims.
- [x] In `docs/contracts/realm-contract-v1.md`, document opt-in, secret configuration, identity teardown, and owner-side setup. Document Tenants `AddUserToTenant`, waiting for the Folders membership projection, and Folders `InitializeOrganizationAclBaseline` under a separate projected TenantOwner, never the probe caller. Group ownership in the generated realm is not a gateway authorization check.

**Acceptance criteria**

- Given one interactive complete Development run, when the operator opts in and the human signs in via PKCE, then the signed token binds the real subject to that run's issuer, tenant, agent surface, and exact CreateFolder permission without admin or workload authority.
- Given that token and the standard gateway validators, when CreateFolder targets its own tenant it passes gateway admission. When the tenant, route, or identity is outside scope, the same policy refuses the requested grant. Neither outcome claims owner-side or end-to-end Folders acceptance.

## Implementation Notes

- The Builds runner filters arbitrary environment inputs. The opt-in can use the dedicated per-user Development settings store without adding its contents to general host configuration. The password stays a secret parameter bound only to Keycloak.
- Pinned 6.13.1 Release build passed. 80 realm, transport and operator cases, two complete source graph cases, and two isolated live Keycloak/PKCE cases passed with no skips. All fixture containers and temporary workspaces were removed. The tracked test inventory is unchanged.
- Post-review verification passed 88 pinned Release tests with no failures or skips, including two complete source graph cases and two isolated Keycloak/PKCE cases. The live non-admin control persisted an ordinary profile attribute, received Keycloak's read-only refusal for changes to each protected attribute, and then obtained a fresh token with the original grants. The verification workspace and fixture containers were removed. No whole-environment acceptance is claimed.

## Spec Change Log

## Review Triage Log

| Finding | Verdict | Route | Evidence |
|---|---|---|---|
| Blind 1. Dedicated setting remains enabled for a second run | Low | Reject | Operator-managed settings persist until cleared, as the runbook states. Each invocation gets a separate realm and subject bound to its own tenant. Consuming a shared setting once adds concurrency and launch-state complexity to the documented opt-in. |
| Blind 2. Run plan cannot attest terminal/TTY state | Low | Reject | The Builds plan distinguishes ordinary run mode from attached test, qualification and publish modes, not how the operator invokes an ordinary run. A separate runner attestation would expand this probe's contract. |
| Blind 3. Bad dedicated store affects unrelated startup | Medium | Patch | The optional JSON provider still throws on malformed JSON before the topology gate. Keep unrelated startup independent of an unreadable optional store. |
| Blind 4. Whitespace in alternate profile flags and incomplete negatives | Medium | Patch | `string.Equals` rejects padded true as a flag match while existing settings parsers accept it, and null-plan tests do not reach the flag check. |
| Blind 5. Documented local-store handoff untested | Medium | Patch | The positive test sets both keys on the builder, and the absence case can observe a developer's real user settings. |
| Blind 6. End-user grant attribute edits untested | High | Patch | The realm test only checks initial token grants. Keycloak's actual account-profile validator needs a boundary test. |
| Blind 7. Route eligibility test uses a constructed operation | Medium | Patch | The isolated test constructs its route policy input. Assert the real selected Folders operation in the complete graph verification too. |
| Blind 8. Failed setup still launches | Medium | Patch | A non-zero exit from the setup subshell does not stop the next statement and can reuse stale inputs. |
| Blind 9. Bare tool command bypasses the repository pin | Medium | Patch | The README resolves the pinned local tool via `dotnet tool run`; a stale global executable could run different code. Include the run-owned issuer receipt path. |
| Edge 1. Keycloak read-only wildcard includes a literal dot | High | Patch | Keycloak 26.6.4 quotes all prefix characters and treats only the trailing asterisk as special. The configured dot means none of the protected grant attributes match. |
| Edge 2. Missing user-settings root can abort unchanged startup | Medium | Patch | The framework path lookup runs before opt-in, so a host without a resolvable local directory needs the same treatment as an absent optional store. |
| Edge 3. Default-off test consumes ambient opt-in | Medium | Patch | The absence test has no builder opt-in override and currently falls back to operator configuration. Cover it with the same isolated store fixture. |
| Edge 4. Failed setup still launches | Medium | Patch | The setup and launch are independent shell commands. Make the launch conditional. |
| Gap 1. User Secrets opt-in not verified | Medium | Patch | No existing test populated the same file loader used by the documented runner flow. |
| Gap 2. Default CI does not verify Keycloak-issued grants | Medium | Patch | The live test is opt-in. Add access-token switch assertions to the registered complete graph check and retain the explicit live smoke, rather than enrolling additional Docker jobs in this slice. |
| Gap 3. Keycloak's read-only profile behavior not verified | High | Patch | The prior binding test reused production constants and only checked starting grants in signed tokens. Assert the live protection after a profile update attempt. |

## Verification

- Run the focused Release realm/composition tests and the isolated Keycloak/PKCE case with `HEXALITH_PLATFORM_LIVE_SMOKE=1` under `run-with-temp`. Wait for teardown. If changing the count of a tracked test selection, synchronize the tuple suite and count checks.
