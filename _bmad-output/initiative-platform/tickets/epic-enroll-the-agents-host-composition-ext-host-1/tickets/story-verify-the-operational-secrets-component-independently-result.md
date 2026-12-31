---
title: "Verify the operational Secrets component independently"
ticket: 5
status: built
interactive: true
review: "medium"
baseline_revision: "955e77bcdbf45750ddb0102349da5bc2f6f7b4ca"
---

# Story 12.5 · Independent Secrets verification

**2026-12-31 · Offline only. Installed Level 4 NOT VERIFIED.** [Story](story-verify-the-operational-secrets-component-independently.md) · [Runbook](../../../../../eng/ext-secrets-base-1/README.md) · [Owner draft](../../../../../eng/ext-secrets-base-1/owner-draft.md)

## Reproduction

Use a clean Platform checkout at the verifier revision. The baseline above supplies the unchanged runtime, observer registration, historical packets and direct gitlinks. Agents uses `references/Hexalith.Agents` at `a468454564b5d423ce23fa24f5df7eadd0afdd12`. Builds uses `references/Hexalith.Builds` at `a075c39633016a6fd249d6afef4a844c9b009f50`. Linux x64, Git 2.53.0, Python 3.14.4, SDK 11.0.101, Dapr.Client 1.19.1, EventStore.Contracts 8.2.0. No sibling fallback or nested checkout.

```bash
run-with-temp unshare -Urn bash -eu -c '
  bash eng/ext-secrets-base-1/build.sh "$TMPDIR/out"
  dotnet "$TMPDIR/out/bin/SecretsVerifier/release/SecretsVerifier.dll" preflight
'
run-with-temp unshare -Urn bash eng/ext-secrets-base-1/check.sh
```

The [case inventory](../../../../../eng/ext-secrets-base-1/synthetic/cases.json) records each ID, expected result and data reads in execution order. The CLI comparison checked all printed IDs and outcomes. The isolated campaign verified each outcome and the independent signed readback. The Release graph contained 91 packages with SHA-256 `af6dc2f699e9e368d1a438b3e3e9611de51fe8f34969510ffceada94492e29de`. The build emits the source revision, individual assembly hashes and revision-specific bundle digest. Keep installed pins independent.

```text
offline-only EXT-SECRETS-BASE-1 v1 cases=131 inputs=6bd7e9f37ca44536a92d1e278e7a4a113d728ff86ec1a472652ab460fb848c3f credentials=0 calls=0 receipt=false
11 expected CLI refusals, zero installed receipts
No synthetic markers in retained outputs
```

Both commands exited 0. Each refusal exited 2 before transport. All 12 xUnit tests passed with 0 skipped. The handler tests used synthetic external services and owner inputs. They counted 112 data reads, including 71 cases with zero reads. Outcomes matched 14 Succeeded, 6 Resolvable, 41 Unavailable, 18 InvalidTag, 14 StaleProfile, 12 Invalid, 8 Denied, 6 OutsideKeyWindow, 4 RevokedKey, 2 ScopeMismatch and one each of FutureIssued, Expired, Missing, NotConfigured, Unresolved and Cancelled.

## Verification & AC Proof

Paths start at [eng/ext-secrets-base-1](../../../../../eng/ext-secrets-base-1/). Test names refer to [VerifierTests.cs](../../../../../eng/ext-secrets-base-1/Tests/VerifierTests.cs). Campaign means `CampaignAndReceiptAsync`. Eligibility means `OwnerAndDependencyEligibility`.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| R6 — Invocation | README.md:5, Verifier/Program.cs:19 | check-cli.py | Documented preflight passed. Synthetic installed command refused. |
| R6 — Inputs | Verifier/Plan.cs:30, offline-pins.json:1 | InputSubstitution | Separate compiled pins rejected recomputed packets. |
| R6 — Preflight | Verifier/Program.cs:27 | check-cli.py | Listed 131 unique IDs, Dapr routes, peers, outcomes, reads and evidence. |
| R6 — Isolation | Verifier/Program.cs:27 | check-cli.py | Empty CLI home, isolated network, no credentials, calls or receipt. |
| R6 — Refusal | Verifier/Plan.cs:33 | check-cli.py, InputSubstitution | Invalid packets failed closed with bounded output. |
| R6 — Execution | Verifier/Program.cs:75, Verifier/Campaign.cs:17 | Campaign, WrongReplyAsync | Real adapter and scoped observer ran with external substitutes. Wrong reply stopped at case one. Live Dapr/OpenBao NOT VERIFIED. |
| R6 — Authority | Verifier/Campaign.cs:29, Verifier/Receipt.cs:30 | Campaign K4 | Denied preauthorization made zero data reads. In-flight changes prevented success. |
| R6 — Observation | Verifier/ProviderProbe.cs:19 | InvalidObservationAsync, LatePositiveIsNotCancellationAsync | Rejected stale, future, non-UTC and late positive results. |
| R13 — Provenance | release.py:17, build.sh:5 | build.sh, InputSubstitution | Matched explicit roots, SDK, catalog, package closure and extension API across fresh builds. |
| R13 — Drift | Verifier/Program.cs:119, Verifier/Receipt.cs:88 | InputSubstitution, Campaign | Rejected changed loaded identities, harness, graph and installation. |
| R14 — Submission | owner-draft.md:5 | Compared owner response and resolved relative links | Nine fields. Platform Maintainer owns outstanding target, date and contract evidence. |
| R14 — Status | owner-draft.md:13 | Eligibility | Uncommitted blocked execution. No register edits. |
| R14 — Reacceptance | Verifier/Registration.cs:14 | Eligibility | Each removed or changed record field refused. |
| R14 — Authority | Verifier/Registration.cs:28 | Eligibility, check-cli.py | Only exact registered model passed. Wrong UID and self-selected command refused. |
| R14 — Dependencies | Verifier/Plan.cs:118, Verifier/Registration.cs:46 | Eligibility | Direct plan needs no peer. Modeled gateway required exact passing availability or approved joint procedure. |
| R6 — Receipt | Verifier/Receipt.cs:11, Verifier/Campaign.cs:55 | Campaign | Verified run, installation, harness, input, time, outcomes, persisted state and content links offline. |
| R6 — Completeness | Verifier/Receipt.cs:88 | Campaign, WrongReplyAsync | Required all 131 independent readbacks in order. Wrong counts failed. |
| C1 | Verifier/Program.cs:75 | Campaign | Only Dapr invocations and single-object reads through service boundaries. |
| C2 | Verifier/Receipt.cs:13 | Campaign, check-cli.py | Synthetic evidence bound to offline-model. No installed receipt. |
| INV-1 | Verifier/Campaign.cs:43 | Campaign, git diff | No inference, persisted dispatch, replay or advanced custody. Pins and preservation gap unchanged. |
| INV-2 | Verifier/Program.cs:39 | check-cli.py, git diff | Default refusals, historical qualifier, readiness and all consumer gates unchanged. |
| INV-3 | Verifier/Program.cs:83, Verifier/Receipt.cs:78 | Campaign, check.sh | No synthetic markers in output. Negative diagnostic control detected. |
| A · R6, C2 | check-cli.py:39 | check-cli.py | Missing, duplicate, disabled and replaced cases refused. |
| B · R6, R13 | Verifier/Plan.cs:39 | InputSubstitution, check-cli.py | Rejected transport, images, trust, authority, observer, profile, versions, policies, October, reversed and bundled inputs. |
| C · R13 | release.py:17, Verifier/Program.cs:119 | InputSubstitution, Campaign | Root, catalog, package, API, profile and image substitutions failed. Different harness failed even with same target and list. |
| D · R14 | Verifier/Registration.cs:28 | Eligibility | Dated accepted control passed. Declined, incomplete, unregistered or wrong caller failed. |
| E · R14 | Verifier/Plan.cs:137 | Eligibility | Direct and exact Available passed. Missing, failed, wrong-target, Uncommitted and sole Committed peer failed. |
| F · R14 | Verifier/Registration.cs:58 | Eligibility | Checked joint participants, approvals, order, predecessor proof and criteria. No active joint procedure. |
| G · R6, R13 | Verifier/Receipt.cs:88 | Campaign | Refused incomplete, mixed, duplicate, stale, simulated, failed, skipped, refusal-only and changed signed evidence. |
| H · R13, R14 | owner-draft.md:1 | Owner response comparison | Unsupported values remain TBD. Six open references. |
| R6 · D1–D3 | Verifier/AdapterProbe.cs:64 | Campaign | 35 profile, timing, HMAC, rotation and redispatch cases. Checked 300/301 s, 30/31 s, 599/600 s, 86400 s and 604800 s bounds. |
| R6 · K1–K3 and M1–M6 | Verifier/AdapterProbe.cs:111 | Campaign, SubstitutedVectorAsync | 28 isolation and rotation cases plus 32 canonicalization, malformed and tamper cases. Installed wire agreement outstanding. |
| R6 · K4, C1 | Verifier/Receipt.cs:30 | Campaign, WrongReplyAsync | 16 cases across two slots checked grants, challenges, version and read evidence through completion. |
| R6 · P1–P5, S1 | Verifier/ProviderProbe.cs:19 | Campaign, RejectUnchangedVersionAsync, LatePositiveIsNotCancellationAsync | 19 cases exercised scope, cancellation, rotation and real Agents verdicts. No durable dispatch. |
| R6 · S2, INV-1–3 | Tests/VerifierTests.cs:22, check.sh:15 | Campaign, check.sh | One scan case and checks throughout. No unexpected activities, sinks or canaries. Remote surface checks modeled only. |

## Regression checks

The Release checks ran inside `run-with-temp unshare -Urn bash` with private loopback enabled for fixture servers. Use a persistent filesystem under the wrapper. Set `name` to each project below and run the following from the Platform root.

```bash
ip link set dev lo up
args=(--artifacts-path "$TMPDIR/out" -p:UseHexalithProjectReferences=false
  -p:HexalithBuildsRoot="$PWD/references/Hexalith.Builds"
  -p:HexalithAgentsRoot="$PWD/references/Hexalith.Agents/"
  -p:RestoreSources="$HOME/.nuget/packages")
dotnet test --project "tests/$name/$name.csproj" -c Release "${args[@]}"
```

For the serial comparison, build the same project with `dotnet build "tests/$name/$name.csproj" -c Release "${args[@]}"` and run `dotnet "$TMPDIR/out/bin/$name/release/$name.dll" -parallel none -noColor -noLogo`.

- `Hexalith.Platform.Custody.Tests` passed 976, skipped 0, exit 0.
- `Hexalith.Platform.Secrets.Runtime.Tests` with `-class Hexalith.Platform.Secrets.Runtime.Tests.OperationalSecretsBindingTests` passed 73, skipped 0, exit 0.
- The parallel Runtime run passed 965 of 967, skipped 0, exit 2. `JointPhaseFinalizerEntrypointTests.AcyclicPinnedInstallationsAdmitRealMetadataOnlyEntrypointWithoutNormalRuntimeOrSecondEffect` (phase-success) exceeded its archive publication budget. `QualificationOwningLifetimeTests.ActualOwnerWrapperRetainsOneStartupSnapshotAndIndependentCallerLifetime` (expireDuringStartup true) did not observe startup cancellation. Both classes passed all 7 checks with 0 skipped, exit 0 on the clean baseline using `-parallelMode none`.
- The full serial Runtime run passed 967 of 967, skipped 0, exit 0 in 1864.886 seconds. Both timing failures cleared without changes to the runtime or tests.
- `Hexalith.Platform.Agents.Host.Tests` passed 51 of 57 with 0 skipped. The direct serial run exited 1. All 25 Provider observer checks passed. The seven existing AddProject obsolescence warnings remain.
- An independent clean checkout of `955e77bcdbf45750ddb0102349da5bc2f6f7b4ca` with the direct Agents, Builds and EventStore gitlinks reproduced all six Host failures, 51 passed, 0 skipped, exit 1. The Host project needs the EventStore plan resource at `7790b3606e44b853e657155bbe679669b994816d`. The verifier never starts Host.
- The shared JWT validation contract rejected `Bearer` in `AgentsComposedHostQualificationTests.WebApplicationHostsWireHealthChecksAuthPoliciesAndBundleGuards`. It rejected `EventStoreWorkload` in these five `AgentsAuditQueryCallerAuthorityTests` methods.
  - `AclBindingRefusedWorkloadGrantBlocksAuditQueriesBeforeAgentsHandler`
  - `CrossTenantIsolationAndTamperedDigestDenyAuditQueriesBeforeReads`
  - `AclUnenrolledGatewayAndNonHumanOriginsDenyAuditQueriesBeforeReads`
  - `AclDirectHumanAuditQueriesBindCallerAuthorityAcrossAllNineQueriesAndFallbackTenantReader`
  - `AclDelegatedOwnerAuditQueriesBindOriginatingCallerAcrossAllNineQueriesAndRejectUntrusted`

## Review

Medium. Two independent reviews covered the campaign and the plan, registration and receipt checks. All findings addressed. No rejected findings. Added regression tests for unchanged rotation version, a late positive on cancellation, substituted handles and vectors, and a mismatched signed result commitment. Offline checks passed after corrections.

## Operational boundary

**Ruling:** The installed interface assumes an isolated authenticated Linux owner UID, independently administered read-only installation and Agents register snapshots, and distinct signed controller and observer services behind Dapr. The current flat endpoints cannot provide these observations. The owner must enroll compatible challenged authorities and confirm the wire vectors, effective grants, immutable target, pins and overlapping dates. A change requires renewed acceptance.

Host, Secrets and Parties remain Uncommitted. No deployment, live service access, grant, owner decision, register edit, recovery, release candidate, availability or Level 5 claim. The preservation gap, dropped 12.2 and consumer gates remain open. Story 12.9 retains the cross-owner comparison.
