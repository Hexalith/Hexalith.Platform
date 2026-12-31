---
title: "Enroll one consumer and prove a live candidate decision"
ticket: 18
status: blocked
interactive: true
review: medium
baseline_revision: "8409b119102b3f131e1202a1da382b9cd62cace3"
blocked_at: "2026-12-30"
blocked_reason: "Local reproducibility verified. Protected runner inputs, authorized releases, exact-source qualification, one reviewed enrollment and a successful live decision with verified cleanup remain outstanding."
---

# Story 3.18 preparation, updated 2026-12-31

**Blocked before enrollment.** The offline exercises give no candidate, release or merge credit. [Story 3.9](story-prove-candidate-artifact-identity-in-ci-evidence-result.md) stays blocked. No live attempt or receipt exists.

## Inputs and next decision

The local Platform HEAD at verification was `1a6198ef` (story baseline record only). The working changes also span Builds `70cc26f5` and Memories `af74487d`. CiCd `028108d4` is unchanged. These are local bases. Recheck the remote tips and exact-source runs before delivery.

Platform and Memories both select Builds `1d72b642` (6.26.0). Their tool manifests still select 6.25.1 and 6.25.0 respectively. Memories selects Platform `504e7ebf`. Platform selects Memories `ca80acd8`. The supplemental lock still selects Builds `4abb3245` (6.25.0). Preserve the historical 6.25.0 adoption. No current combination qualifies the changed executor.

Read-only GitHub preflight on 2026-12-31 found protected `main` at Builds `1d72b642` ([CI passed](https://github.com/Hexalith/Hexalith.Builds/actions/runs/52173244876)), Platform `298e5001` ([tuple](https://github.com/Hexalith/Hexalith.Platform/actions/runs/52296111861) and [release](https://github.com/Hexalith/Hexalith.Platform/actions/runs/52296916173) failed), Memories `af74487d` ([CI](https://github.com/Hexalith/Hexalith.Memories/actions/runs/52320812884) and [release](https://github.com/Hexalith/Hexalith.Memories/actions/runs/52720330662) failed) and CiCd `028108d4` ([delivery passed](https://github.com/Hexalith/Hexalith.CiCd/actions/runs/52867764267)). Memories has neither a candidate caller nor a `candidate-policy` environment. No candidate job appeared in its latest 100 runs.

1. **Resolve the failed source checks before release.** Inspect Platform source resolution and the Memories after-unit-tests hook. Verify the final sources separately. Keep the existing job permissions. An interactive maintainer read cannot prove job access.
2. Reconcile the final catalog, owner and support locks, image pins, suite sources, caller bytes and exact 25-artifact, 75-load matrix. Follow the [handoff](../../../../../eng/candidate-consumer/README.md#story-318-handoff). Freeze one reviewed Memories definition in Builds before releasing, with the caller inactive. No enrollment was added here.
3. Obtain separate delivery authorizations. Qualify the exact Builds source and publish its successor. Deliver managed references and regenerated locks in order. Complete Builds adoption, the released Parties reference qualification and Platform acceptance for that executor. Verify the Platform release, Memories and CiCd caller at exact revisions. Independently rebuild and approve the [final measurements](../../../../../eng/tool-qualification/README.md#memories-measurements). Never copy diagnostic pins.
4. Obtain owner approval for settings, caller activation and a genuine pending main release decision separately. Verify environment protection, scoped read access, rootless isolation and the exact caller. Review the actual deployment and comment `candidate-policy RUN_ID/ATTEMPT`. Require isolated tests, both dedicated facts, fresh services, verified loads, a positive in-job verdict, successful final job and workflow, and verified cleanup. Retain redacted receipts for every attempt. Independently retrieve and compare the retained evidence before a separate 3.9 review.

## Hosted provisioning

The Builds controller now stages the [reviewed policy and three signed ZIPs](../../../../../eng/tool-qualification/README.md#hosted-delivery) from one protected Builds commit. It never requests Actions ZIP downloads. It checks the source, acceptance, original artifact metadata, archive bytes and signing chain through the existing verifier. It compares all four files again after staging, before launch and before validation. The workflow installs just those four public files read-only, tests worker access and hands the worker a separate package cache. Signing keys remain on issuer hosts.

The Builds and Platform owners still need to approve the issuer inputs, issue the records for the exact release and approve publication of the four files together. The files are absent and the active index and enrollment are empty. Before activation, verify hosted file permissions and the Memories job's read access to the four files, protected branch, Platform index, workflows, runs and artifact metadata. A denied read stops the attempt. No new workflow inputs, permissions or services were added.

## Verification & AC Proof

Paths below use the owning repository. Local commands and logs are in `$HOME/platform-story318-checks`. Run each named replay with `bash "$HOME/platform-story318-checks/<name>-replay.sh"` from Platform. Replays use `run-with-temp`. They are machine-local diagnostics and never establish acceptance.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| R9 · Preparation | Platform `eng/candidate-consumer/README.md:209` | Read Builds `Github/governed-provenance/candidate-enrollment.json` | Empty. Final reviewed freeze NOT VERIFIED. |
| R9 · Delivery | Platform `eng/tool-qualification/platform_records.py:316` | `python`, `composition` | 9 issuer tests and 4 Release composition tests passed. Verified 6.25.1 package SHA-512 and NuGet signature. Successor delivery NOT VERIFIED. |
| R11 · Enrollment | Builds `ToolQualification.cs:113` | `builds` | Synthetic signed hosts and reviewed pins resolve at launch and validation. Protected installation NOT VERIFIED. |
| R11 · Provisioning | Builds `Github/governed-provenance/candidate_provision.py:32`, `candidate_consumer.py:231`, `.github/workflows/candidate-consumer.yml:154` | `provision`, `mirror-http` | 112 controller and provenance tests passed, including nine provisioning cases. Missing, changed, revoked and expired inputs refused. Loopback HTTP preserved three signed fixture ZIPs and refused an archive redirect. Actionlint passed on 14 workflows. Hosted delivery NOT VERIFIED. |
| R3 · Worker prerequisites | Builds `Github/governed-provenance/candidate_provision.py:90`, `candidate_consumer.py:47` | `provision`, `prepare-integration` | Cold restore against a local mirror verified all 14 historical archive hashes and both pinned Linux Aspire executables. With synthetic GitHub responses and a stub CLI, the controller removed authentication variables before starting child tools. The real empty enrollment refused before staging. Final release inputs NOT VERIFIED. |
| R11 · Human action | Builds `.github/workflows/candidate-consumer.yml:145` | Read workflow and publication index | No dispatch, settings change or approval. NOT VERIFIED. |
| R3 · Live execution | Builds `CandidateRelease.cs:129` | `producer` | Two fresh offline Release builds. Hosted services, isolation, readiness and actual facts NOT VERIFIED. |
| R5 · Identity | Builds `CandidateRelease.cs:146`, Memories server csproj:74 | `producer` | 25 identities, six private archive SHA-512s and test DLL, runtimeconfig and deps hashes matched. Actual 75 loads NOT VERIFIED. |
| R16 · Client | Builds `PlatformManifestCommand.cs:234`, Platform `PlatformRoutingCatalog.cs:152` | `support` | Both copied-source entry DLLs repeated byte for byte. Actual client PID and loads NOT VERIFIED. |
| R10 · Completion | Builds `CandidatePolicyValidator.cs:80` | `builds` | Signed fixtures exercise the original executor and protected capture. Hosted completion NOT VERIFIED. |
| R11 · Live decision | Builds `CandidateRunnerTests.Qualification.cs:116` | `FreshReleaseAttemptsBindSeparateEvidenceAsync` | Two synthetic dispatch verdicts passed with identical member pins and different evidence aggregates. Prior issuance refused. Live decision NOT VERIFIED. |
| R9 · Retention | Platform `eng/candidate-consumer/README.md:224` | `python` | 33 controller tests passed. Live evidence retention and cleanup NOT VERIFIED. |
| R11 · Stop | This result | Read 3.9 status | Both tickets blocked. |
| R9 · Handoff | This result | Checked for a live receipt | No handoff. NOT VERIFIED. |
| C1 | Memories server csproj:80 | `memories` | 23 provider-boundary checks passed. Only generated SDK paths are excluded in candidate mode. |
| C2 | Platform `eng/candidate-consumer/README.md:178` | `python` | 4 comparison and 4 contract checks passed. Historical comparison unchanged. |
| R9, R11 · Preflight | Platform `eng/tool-qualification/README.md:45` | Read protected heads, workflows, environments and run metadata as `jpiquot` | No caller or live records. Job identity access NOT VERIFIED. |
| R3, R10 · Hosted run | Story verification table | No live job | NOT VERIFIED. |
| R5, R16 · Producer comparison | Builds `CandidateArtifactTests.cs:70` | `producer`, `support`, `builds` | Repeated production and synthetic 25/75 matrix checked separately. Live matrix NOT VERIFIED. |
| R9, R11 · Public verdict | Builds `CandidateRunnerTests.Qualification.cs:116` | `builds` | Public command exercised offline. Hosted verdict and cleanup NOT VERIFIED. |
| R5, R11 · Controls | Builds `CandidateRunnerTests.Qualification.cs:106` | `builds` | 394 focused tests passed, zero skips. Includes substitution, changed configuration, wrong revision, stale attempt, missing authority, skipped tests and baseline refusal. |

## Diagnostic limits and review

Before the mirror change, the local Builds Python 3.12 run passed 17 of 19 groups in about 35 minutes. The disposable checkout initially lacked the locked Node dependencies and the verified linter cache. After installing those, all 3 commitlint and 46 CI policy tests passed on separate reruns. This exceeds the hosted Python job's 30-minute budget locally. The workflow lint found no new findings. All 85 integration lifecycle tests passed. For the mirror change, reran the provenance suite, 9 Platform issuer tests, 5 package family tests, actionlint, the offline restore and the loopback check. Full CI and hosted timing remain NOT VERIFIED.

The full producer replay used a disposable local revision of Memories with the server fix, a local NuGet mirror, the historical 6.25.0 catalog and owner lock from Platform `a5301c56`. It compared independent outputs under one fixed checkout path. A separate 4.6.0 test-project probe covered the two private Contracts packages and executable. The support probe used copied projects and McpCli `f2a3fd9b`. Neither probe launched services. The public validator fixtures used synthetic inputs and disposable keys. Repeat all measurements against the final reviewed inputs before activation.

## Review

Medium review used two independent two-pass reviewers. Both identified the unmapped CatalogBuilder and McpCli paths. Separate builds reproduced the drift before the fix and matched afterwards. The full producer replay also exposed two SDK-generated paths in Server metadata. Follow-up review found no remaining defect in these fixes. A separate two-pass provisioning review identified a documentation gap. Both guides now specify the protected mirror and refusal of redirects. No findings were rejected.

The independent two-pass mirror review found no defects in the controller, verifier, callers, tests or guides. Hosted reads, protected delivery, isolation and live acceptance remain unverified.
