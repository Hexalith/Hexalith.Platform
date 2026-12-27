# Test environment and terminal result v1

Platform owns these schemas and semantics:

- [`hexalith.test-environment.v1`](schemas/hexalith.test-environment.v1.json) describes the runner environment handed to module tests.
- [`hexalith.test-result.v1`](schemas/hexalith.test-result.v1.json) records the first terminal outcome and its environment snapshot.

Both require the exact `policyId`
`hexalith.platform.candidate-and-attachment-policy.v1`, defined by the immutable
[candidate and attachment policy](candidate-and-attachment-policy-v1.md).
Builds owns the offline consumer reader and ships byte-identical schema mirrors
with `hexalith-module`. Publication, successful parsing and the illustrative
[samples](https://github.com/Hexalith/Hexalith.Builds/tree/main/test/fixtures/module/test-environment-v1)
confer no runner adoption, runtime qualification, attachment permission or
candidate-evidence acceptance. No tool or catalog pin changes here.

## Shape, versions and population

Each document is a closed JSON object containing `schema`, `policyId`, `bindings`
and `diagnostics`. Results additionally require `terminal`, `termination`,
`retention` and `cleanup`. All nested objects are closed: unknown properties and
incorrect casing fail. Each schema is self-contained Draft 2020-12; its `$ref`
values reference only its own `$defs`. Validators must assert formats, including
`uri` and `date-time`, as well as schema types and bounds.

Readers select a document kind explicitly. Descriptor reads support only
`hexalith.test-environment.v1`; result reads support only
`hexalith.test-result.v1`. Missing, unsupported, wrongly typed or other-kind
versions fail and name the supported versions for the requested kind. Missing,
unknown or mismatched policy identifiers fail closed. There is no latest-version
selection, legacy-status translation or policy fallback. Changed semantics need
a new published version and explicit consumer adoption.

Every reserved binding is required, even when its producer is unavailable. It
uses exactly `{"state":"not-yet-populated"}` until that producer can populate
its defined typed shape. A populated binding uses `"state":"populated"` and
all fields required by that branch. Composition and catalog identities retain
their direct known-value objects (`id`/`contentIdentity` and `commit`/`instanceId`).
Composition, catalog and `environment.resources` also accept the same explicit
`not-yet-populated` object while unavailable; resources otherwise use their
defined array of observed resources. When `environment.resources` is
`not-yet-populated`, `environment.readiness` must also be `not-yet-populated`.
The reader refuses populated readiness, including an empty readiness array,
as `HXT104` when resources are unavailable. This cross-field rule applies in
addition to schema validation.
Do not use null, an omitted binding, an empty
object, fabricated identities, catalog identities substituted for candidate
identities, or a configured tool pin substituted for the executing tool.
`execution` deadlines also permit `{"state":"not-declared"}` when the test
configuration declares no deadline. That branch may also carry the existing
`origin`, `originAt` and `actualDurationSeconds` observations after execution
starts, without inventing `effectiveSeconds` or `expiresAt`. This is distinct
from an unavailable value.
`not-overridden` identifies the default startup budget.

Identities contain 1–2,048 characters with no leading or trailing whitespace,
and without C0/C1 control characters at any
position (U+0000–U+001F and U+007F–U+009F); committed revisions are complete 40- or
64-digit hexadecimal SHAs. Content identities are `sha256:` followed by 64
lowercase hexadecimal digits, not version labels. UTC timestamps use
`YYYY-MM-DDTHH:mm:ss[.fffffff]Z`, with valid calendar/time values and at most seven
fractional digits and seconds from 00 through 59; leap seconds, numeric offsets,
local times and null timestamps fail.
Durations are finite seconds. Counts, attempt sequences, CI workflow attempts
and hold seconds use plain JSON Int32 integers (maximum 2,147,483,647, with the
stricter field-specific bounds still applying). The reader rejects decimal and
exponent spellings in these integer fields, including `300.0` and `3e2`, so a
validated document can be consumed with `JsonElement.GetInt32`. Counts are
nonnegative; sequences and attempts are positive. Numeric values must be finite.
The reader accepts strict UTF-8 JSON of at most 1 MiB, including
an optional UTF-8 BOM, and at most 64 nesting levels. It rejects duplicate keys
at any depth, comments, trailing commas, malformed UTF-8/JSON and excess size or
depth before returning a document.

On 2026-10-25, the contract owner approved an in-place v1 amendment before any
fixture consumer had adopted v1: unavailable `environment.resources` may use
`not-yet-populated`, and Builds `hexalith.module-run-evidence.v1`
`remainingResources` includes workspace IDs, claim IDs and discovery-failure
categories. This approval applies to that amendment only; subsequent semantic
changes still require versioning and explicit consumer adoption.

## Shared bindings

The descriptor and result carry the same `bindings` structure. The result is the
runner's snapshot for that same run/attempt, not a new identity. A
`hexalith.test-result.v1` document always snapshots `hexalith.test-environment.v1`
bindings, so neither records the other's version; a new descriptor version
requires a new result version. Immutable fields
must agree across both documents; readiness, startup tasks, observed loaded
artifacts, completion, actual durations and hold end records can advance as their
producers report observations. A later result cannot relabel a decision, reset an
attachment expiry, replace a prior terminal outcome or fabricate missing proof.
The runner and eventual evidence/attachment consumers must verify this agreement
and authenticate references; the offline reader validates one document at a time.

| Binding in `bindings` | Defined representation and responsibility |
| --- | --- |
| `run` | Required `runId`, distinct `attemptId`, issuer-ordered positive `attemptSequence`, `ownerRunId`, `environmentId` and `role` (`owner` or `attached`). Owners require `runId == ownerRunId`; attached runs require `runId == attachedRunId` and differ from the owner. `attachedRunId` is the attached role's explicit alias of the producing run, not a second run. The runner issues identities and preserves producing attempts. |
| `environment.composition`, `mode` | Composition `id` and `contentIdentity`, or explicit `not-yet-populated`; `source` or `package` artifact mode. The runner must resolve known identities against the actual composed resources. |
| `environment.executionContext` | `kind: local`, or `kind: ci` with repository, exact `workflowRunId`, positive `workflowAttempt`, `jobId`, `runnerKind`, `operatingSystem` and `disposable`. Declaring CI does not authenticate the job. Candidate acceptance requires disposable Linux GitHub-hosted package-mode CI; attachment must remain in the owner's exact job. |
| `environment.catalog` | Exact catalog `commit` and run-specific `instanceId`, or explicit `not-yet-populated`. The runner binds known values to the selected catalog instance. |
| `environment.isolation` | Reserved `syntheticTenantId`, `dataIsolationId`, `resourceScopeId` and `catalogScopeId`. The runner supplies synthetic, run-scoped data isolation; none identify hosted customer data. |
| `environment.resources` | Per-resource `resourceId`, owning `moduleId` and `endpoints` with `name`, `protocol` and absolute `uri`, or explicit `not-yet-populated` before ownership and endpoints have been observed. An empty array means an observed empty set and must not substitute for an unavailable observation. The reader additionally requires every endpoint to be representable as an absolute `System.Uri`, refusing invalid hosts or ports atomically as `HXT104`; HTTP, IPv6, gRPC and custom schemes remain supported. Endpoint URIs exclude userinfo, query strings and fragments; credentials travel through a separate channel and must never enter retained snapshots. Resource IDs must be unique within the environment, and endpoint names must be unique within their resource (ordinal, case-sensitive comparisons). The same endpoint name may appear on different resources. Tests consume these endpoints and never start AppHosts. Empty endpoint lists can describe non-network resources. |
| `environment.readiness` | Reserved overall `status` (`pending`, `ready`, `failed`), `observedAt` and per-resource status/time/`diagnosticIds`. Each resource ID occurs at most once and resolves to `environment.resources`. The runner observes readiness, rather than inferring it from a successful descriptor read. |
| `environment.startupTasks` | Reserved task list with unique `taskId`, `required`, status (`pending`, `running`, `passed`, `failed`, `cancelled`), optional actual `startedAt`/`finishedAt`, and diagnostics. Attachment and evidence consumers require every required task to pass. |
| `tool` | Reserved actual executing `name`, `version`, `contentIdentity` and three independently reserved qualifications: `buildsAdoption`, `platformAcceptance`, `integrationQualification`. Each qualification requires a `referenceId`, exact tool version/content identity and exact policy. Builds owns adoption; Platform owns acceptance/qualification. A reference's authenticity and applicability are checked downstream. |
| `candidate` | Reserved classification: `baseline-only` requires a diagnostic `reason`; `candidate` requires repository, `moduleId`, exact `committedRevision` and optional structured `pr`. PR merge evidence must populate `pr.id`, exact `headCommit`, `baseCommit`, `mergeResultCommit`, with the merge result equal to the candidate revision. Epic 3 supplies and verifies this proof; an unpopulated classification grants none. |
| `decision` | Reserved trusted `requestId` and issuer `id`/`authenticationReference`, repository/module/policy, `kind` (`pr-merge` or `release`), exact `targetCommit`, `requestState` (`pending`, `completed`, `closed`), producing run/attempt and ordered attempt sequence. `pr-merge` requires structured PR/head/base/merge-result identity. The gate authenticates immutable bindings, selects only the latest pending attempt, and issues a fresh identity for reopened/new decisions. |
| `reuseLineage` | Reserved producing run and decision identities; `producingDecisionId` references `decision.requestId`. Requires `reuseAllowed: false` and explicitly empty `sourceRunIds` and `sourceDecisionIds`. No cross-decision evidence reuse is representable in v1. Missing producer values remain unpopulated and cannot qualify. |
| `artifacts.expected` | Expected `items`, each identifying artifact/module/kind, version, repository, committed revision, `configuration` (`Debug` or `Release`) and content identity. Candidate artifacts must come from that revision's own Release build; other modules remain catalog-pinned. |
| `artifacts.loaded` | Observed `items`, each binding artifact/module/content identity to `consumerKind` (`composed-host`, `mcpcli`, `tests`) and `consumerId`. The runner must supply all consumed identities and verify expected/loaded content matches; matching versions alone never suffice. |
| `suite.declared` | Reserved `suiteId`, suite/configuration content identities, required-test-set content identity and unique `requiredTestIds`. The declaration producer records the exact intended suite/configuration. |
| `suite.completion` | Reserved executed suite/configuration and required-test-set content identities, `counts` for `required`, `executed`, `completed`, `passed`, `failed`, `skipped`, plus unique individual test IDs/outcomes. The execution/evidence consumer must match declared identities, reconcile all counts with individual results and a nonempty required set, and refuse skipped or incomplete required coverage. |
| `attachments` | Reserved `holds` list with unique `originalAttachmentRequestId` and unique `attachedRunId`, covering accepted attachments to this environment, including the current run when attached and any holds an owner must await. Every hold matches `run.environmentId` and `run.ownerRunId`, and its attached run differs from the owner. When populated for an attached run, the list includes its own `attachedRunId`. The runner accounts for every live hold, resolves reconnect lineage and verifies owner/environment/run/job compatibility before admission. |
| `deadlines` | Independent reserved `startup` and `execution` budgets described below. Neither changes a hold. |

Every populated candidate/decision/artifact/qualification/suite object is only a
representation of its producer's claim. The reader deliberately does not accept
candidate evidence, authenticate gate requests, reconcile suite results, compare
artifact content, contact an endpoint or admit an attachment. A `passed` result
is necessary but insufficient for candidate acceptance; all local and
`baseline-only` runs remain diagnostic. Downstream consumers must refuse missing,
mismatched or inapplicable proof, including declarations of CI or qualification
that do not match actual execution.

## Attachment holds and independent deadlines

Each accepted hold requires `originalAttachmentRequestId`, `environmentId`,
`ownerRunId`, `attachedRunId`, `acceptedAt`, `effectiveHoldSeconds`, `expiresAt`
and `end`. Only `requestedHoldSeconds` is optional:

| Original request | Required representation |
| --- | --- |
| Omitted | Omit `requestedHoldSeconds`; effective hold is exactly 1,800 seconds. |
| Explicit whole seconds 1–14,400 inclusive | Preserve `requestedHoldSeconds`; effective hold equals it exactly. An explicit 1,800 remains distinguishable from omission. |
| Null, zero, negative, fractional, string/empty, malformed, non-finite or over 14,400 | Refuse; never default or clamp an invalid request. |

The original runner acceptance establishes immutable `acceptedAt` and
`expiresAt = acceptedAt + effectiveHoldSeconds`. Schema validation enforces the
request's type/range and the omitted default; the reader additionally verifies
explicit request/effective equality and timestamp arithmetic. `end` is either
`{"state":"active"}` or `{"state":"ended","endedAt":...,"reason":...}`.
Actual end cannot precede acceptance and never moves the original expiry. An
`expired` end cannot precede `expiresAt`; every other end reason must precede
`expiresAt`, since expiry wins once that instant is reached. An own terminal
outcome can end the hold at acceptance itself. End
reasons cover own terminal outcome, expiry and the policy's owner/developer/CI
withdrawal causes. Expiry is exclusive: the runner's UTC clock reaching
`expiresAt` ends active access, regardless of a process's later success report.

The runner records and authenticates the original request lineage, bound to
owner/environment, and recognizes every retry/reconnect presenting it or its
issued attached-run identity. Such retries preserve the first acceptance/expiry;
unknown identities or expired lineage fail. A fresh request gets a new identity
and finite hold only after new admission checks. Single-document validation
cannot establish historical immutability, compatibility or owner state.

`deadlines.startup` when populated records `origin: environment-requested`,
`originAt`, `effectiveSeconds`, `expiresAt`, optional `actualDurationSeconds` and
`override`. The default is 600 seconds from the environment request, excluding
execution. `override` is `not-overridden`, or `declared` with finite positive
`requestedSeconds` and nonblank `justification`; effective seconds must equal the
override. A populated `deadlines.execution` records
`origin: test-execution-started`, its own origin/time/effective seconds/expiry,
optional actual duration and the configuration content identity that supplied
it. A `not-declared` execution can retain its origin/time and actual duration
without any timeout or expiry. The reader verifies both absolute deadline
calculations independently using exact integral 100-nanosecond ticks. Positive
budgets and startup overrides must be exact multiples of 0.0000001 seconds and
fit within signed 64-bit ticks; smaller, fractional-tick, underflowing or
unrepresentable budgets are refused without rounding. Decimal and exponent JSON
spellings representing the same supported budget compare exactly.
Neither execution retries nor startup/execution deadlines extend attachment
expiry. A hold may end before execution's independent deadline.

## Terminal results, termination and resource disposition

`terminal.outcome` permits precisely `passed`, `failed`, `cancelled`, `withdrawn`.
`terminal.recordedAt` is the UTC time of the first recorded terminal outcome;
`cause` records tests completing/failing, startup failure/timeout, execution
timeout, cancellation or the policy withdrawal cause. `diagnosticIds` bind its
classified diagnostics. The schema couples each outcome to its valid causes:

| Outcome | Allowed causes |
| --- | --- |
| `passed` | `tests-completed` |
| `failed` | `test-failure`, `startup-failure`, `startup-timeout`, `execution-timeout` |
| `cancelled` | `run-cancelled` |
| `withdrawn` (attached role only) | `hold-expired`, `owner-cancelled`, `developer-stop`, `cleanup`, `ci-job-completed`, `ci-job-cancelled` |

The runner must durably record the first outcome
immediately, including an owner with live attachments. Later cleanup, failure
retention, cancellation or withdrawal must never replace it. Expiry or environment
withdrawal turns an active attached run into `withdrawn`; no late pass can undo
that outcome. An attached run's own cancellation affects only that run.

For an attached result with populated `attachments`, the reader checks the
outcome against the run's own hold. Because expiry is exclusive and the runner's
record decides it, `cause` is `hold-expired` exactly when `recordedAt` is at or
after that hold's `expiresAt`; no other outcome or withdrawal cause can be
recorded then. An ended hold's `reason` must match the outcome: `terminal-outcome`
for `passed`, `failed` or `cancelled`, `expired` for `hold-expired`, and each
withdrawal reason for the same withdrawal cause. A still-`active` hold record may
lag the outcome. Contradictions refuse as `HXT107`; owner outcomes are
independent of the holds of other runs.

The following result objects are required reserved fields, so a terminal outcome
can be recorded before later stopping and cleanup finish:

| Field | Defined representation and responsibility |
| --- | --- |
| `termination` | `ownedWork` and `environmentAccess` item lists with ID, `status` (`pending`, `terminated`, `failed`, `not-applicable`), observation time and diagnostic IDs; explicit `leftoverWorkIds` and `failures`. Item IDs are unique across both lists; every failure ID resolves to an item in those lists. The runner must stop owned work/end access on expiry, withdrawal or cancellation, preserve other runs, report failures honestly and retry without extending holds. |
| `retention` | `disposition` (`not-retained`, `failure-retained`, `released`), `failureRunIds`, `retainedResourceIds`, reason and UTC record time. Local owner/attached test/startup failures retain surviving resources through later cancellation/expiry until explicit cleanup; retained resources grant no continued attachment access. CI never applies local failure retention. |
| `cleanup` | `disposition` (`not-requested`, `pending`, `in-progress`, `incomplete`, `complete`), cleanup attempt ID (optional for `not-requested`, required for a represented `pending`, `in-progress`, `incomplete` or `complete` attempt), observation time, owned/leftover resource IDs, failures and diagnostic IDs. Every failure ID resolves to `ownedResourceIds` in that cleanup object; explanations use the separate classified `diagnosticIds`. The runner performs idempotent, retryable, ownership-limited deletion and must never claim incomplete deletion is complete. |
| `diagnostics` | References with ID, classification (`public`, `internal`, `restricted`), `redacted: true`, reference and content identity. Producers classify/redact content and preserve results/diagnostics after resource deletion; a declared redaction flag alone does not sanitize content. Top-level diagnostic IDs must be unique, and every `diagnosticIds` entry anywhere in the document must resolve to one of these classified diagnostics. References are opaque and their contents are never fetched by the reader. |

Terminal outcomes are independent of cleanup disposition. Owner success waits
for all holds before automatic local cleanup. CI completion/cancellation withdraws
attachments before cleanup even when holds remain; CI cleans after all outcomes
and partial startup. Ready local failure-retained environments are the policy's
explicit exception for new attachments after owner completion/cancellation;
explicit stop/cleanup ends that exception. These lifecycle and evidence checks
belong to later runner stories, not schema validity.

## Offline Builds consumption and refusals

Use `TestEnvironmentContractReader.ReadDescriptor(path)` or
`ReadResult(path)` from `Hexalith.Builds.Tooling.TestEnvironment`.
`TestEnvironmentContractReadResult` returns a detached `JsonElement` only after
all parsing, version, policy, shape and timing checks pass. Any refusal returns
`Document: null` and stable metadata-only diagnostics; no partial values escape.
Cancellation propagates as cancellation. Schemas are embedded in Tooling and
packaged under `tools/net10.0/any/schemas/`; remote schema retrieval is disabled.
File reads are non-blocking and bounded: a FIFO or other non-seekable input is
refused as `HXT105`. A symlink in the final path component and a file held under
an exclusive lock are refused as `HXT106`; the reader requires a regular file
opened without following that final link and with shared-read access.
No source checkout is needed by the installed reader. Tooling is not published as
a standalone package: the reader runs inside the installed `hexalith-module` tool,
and module fixtures that validate descriptors themselves use the published schemas.

| Diagnostic | Meaning |
| --- | --- |
| `HXT101` | Missing/unsupported/wrong-kind contract version; names supported versions. |
| `HXT102` | Missing/unknown/wrongly typed policy; names the exact supported policy. |
| `HXT103` | Invalid strict JSON/UTF-8, duplicate keys, non-finite numbers, excessive depth or hold/deadline/attached-outcome timestamps that cannot be represented by the reader. |
| `HXT104` | Closed schema shape/type/value violation, non-plain/out-of-range Int32, inconsistent run/hold identities, duplicate scoped identities or unresolved document-local resource/item/diagnostic references. |
| `HXT105` | Input exceeds the byte bound or is not a seekable file. |
| `HXT106` | Invalid/unreadable file. |
| `HXT107` | Inconsistent request/effective hold, acceptance/expiry/end or deadline/default/override bindings, including unsupported deadline tick precision, or an attached run's terminal outcome contradicting its own hold expiry or end. |

Diagnostic source is the requested contract identity, field is a fixed metadata
location, and messages never echo input values, unknown keys, file paths,
exception messages or contents. Refusal is atomic; diagnostic enumeration and
messages do not depend on embedded secrets in invalid input.

Stories 2.3–2.10 own isolation, provisioning, attachment admission, withdrawal,
retention, cleanup, CI, fixture adoption and lifecycle qualification. Epic 3 owns
candidate selection, gate authentication, latest-attempt acceptance, no-reuse
checks, catalog/composition identity and loaded-artifact proof. Existing native
environment-variable handoff and internal run records remain separate transports;
this contract does not migrate them or the executable module descriptor ABI.

## Runner handoff

For declared v2 suites, `hexalith-module test --profile <suite>` now provisions
a fresh owned environment, observes readiness and successful required startup
tasks, and writes a private validated descriptor before launching tests.
Repeated `--profile` values from one manifest share that environment only when
mode, composition and profile-specific resource/runtime requirements agree;
execution is sequential. Multi-entry batches refuse legacy `--evidence` export
before provisioning because that format represents only one timing/report/count
set; normal batch execution retains each inspected diagnostic report. Tests
consume absolute `HEXALITH_TEST_ENVIRONMENT_PATH` and the observed endpoint
list. Credentials remain in the existing separate private channel and never
enter this descriptor. Every resource needs explicit ownership from an actual
declaration. Shared runner infrastructure belongs to the active selected module's
declaration, falling back to the selected suite's declaring module when no active
module is set. Servers and Memories stores retain their own declaring modules.
EventStore, Tenants and Memories closures therefore carry ownership without a
separate module named `platform`; unavailable declaration ownership still refuses
handoff.

A suite may explicitly request a Dapr invocation endpoint with a separate
`DaprInvocation` fixture requirement. The descriptor carries only the actual
allocated loopback invocation URI, including its declared public route prefix.
`HEXALITH_TEST_ENDPOINT_CREDENTIALS_PATH` names the fixed private
`native-endpoint-credentials.json` beside the descriptor in the owned workspace.
The strict `hexalith.test-endpoint-credentials.v1` channel binds run, synthetic
tenant, data isolation, resource, module, endpoint name and exact URI to one
`dapr-api-token` header value. It is created atomically with private permissions
only after actual owner preparation succeeds, validated before client allocation
and native launch, included in exact-value report scanning, excluded from all
retained evidence, and deleted with the owned workspace. Missing or conflicting
credentials refuse; no credential is inferred from an endpoint name. The client
confines this key to the supplied invocation prefix and rejects Dapr target
header/Basic-auth overrides, path escapes and redirects. The native bearer
remains a distinct credential. `APP_API_TOKEN` remains exclusively on the
sidecar-to-application channel. Ordinary HTTP fixture bindings are unchanged.
This private transport does not add fields or change semantics in descriptor v1.

The startup clock begins at the environment request (600 seconds by default,
with justified finite declaration overrides). A non-600 caller fallback requires
an existing justified declaration override before provisioning. Unsupported or
incomplete actual CI metadata also refuses before services start; this handoff
supports local context and complete actual GitHub Actions context without
inventing metadata. Actual execution timing activates and is persisted after
readiness, separately for each entry; a compatible batch also has a finite
combined limit covering execution and each entry's stopping/processing
allowance. Immutable source selection and legacy evidence bindings are
preserved. Stopping and cleanup use the active entry's declared bound;
descriptor/report archives use bounded validated snapshots within that same
original budget. A missing verified catalog identity, source drift, invalid
endpoint observation or descriptor validation failure prevents child launch.
Managed exclusive-resource conflicts identify the blocking owner; independent
fresh runs can coexist. No implicit attachment is performed.

The source qualification fixture is
`eng/test-environment-provisioning/manifest.v2.json`. Its gated Platform test
runs one declared suite in two concurrent fresh environments, consumes each
validated descriptor, persists identical keys through each owned Redis endpoint,
verifies its own value and absence of the peer's unique key, and cleans only its
recorded run identities. This local proof supplies
no package-mode CI, candidate or tool acceptance credit.

## Attachment admission and holds

`hexalith-module attach` admits an explicit attachment to a runner-owned local or CI
environment under `hexalith.platform.candidate-and-attachment-policy.v1`. Hosted,
developer-started, unknown and cross-job targets, incompatible composition, mode,
artifact identity, readiness or isolation, and finished owners (except a ready local
failure-retained one) are refused with stable `HXR033` to `HXR035` reasons, and a retry naming an unknown, ended or
expired lineage with `HXR036`; an invalid
hold is an `HXR032` usage refusal and is never clamped or defaulted. Accepted holds are
recorded by the runner (omission or the explicit request, acceptance time, effective
seconds, absolute expiry, actual end) and populate `attachments.holds` as a point-in-time
snapshot: the descriptor carries the holds recorded when it is written, and the result
carries those recorded when it is written. A retry presenting the issued lineage keeps its first acceptance and expiry;
unknown, ended and expired lineages are refused. An owner that passed waits for every live
hold before automatic local cleanup, unless a local attached run records `failed`; that
failure retains the environment until explicit `down`. Ending one attachment affects only
that attachment and records its first outcome (`passed`, `failed` or `cancelled`). Expiry,
owner cancellation and explicit `down` end active holds as `withdrawn` with reason
`expired`, `owner-cancelled` or `developer-stop`, recorded and reported before any teardown.
Artifact-identity matching is refused as unverifiable until Epic 3 populates
expected and loaded identities. Compatible active CI owners admit attachments only within the exact
repository, workflow run, attempt and job. CI completion/cancellation closes admission and ends active
holds as `withdrawn` (`ci-job-completed` or `ci-job-cancelled`) before resources stop. CI never waits
for a hold beyond its job or retains failure resources. First terminal outcomes and original expiry
remain immutable; finished CI owners refuse new attachments.

The former blanket refusal of every CI owner, `HXR035` reason `owner-ci-holds-unsupported`, is retired:
runners never emit it, and a consumer must not treat it as a current reason. `HXR035` remains the
owner-state refusal, with exactly these current reasons: `owner-starting`, `owner-passed`,
`owner-failed`, `owner-cancelled`, `owner-withdrawn`, `owner-finished`, `owner-cleaning` and
`owner-cleaned`.

The CI finalizer passes its actual workflow job status to the exact `down` as
`HEXALITH_CI_JOB_STATUS` (`success`, `failure`, `cancelled` or empty). Only `cancelled`, a missing
terminal outcome, or a `cancelled`/`withdrawn` terminal ends active holds as `ci-job-cancelled`. Every
other terminal, including a failed job whose owner recorded a failed outcome, ends them as
`ci-job-completed`. The owner is recorded as cancelled only for an actual cancellation.
The helper's own timeout interrupt counts as one: the tool records the owner
`cancelled` and ends active holds as `ci-job-cancelled`, while the helper's
`execution.json` records `timedOut` and the step returns 124.

## CI ownership recovery and finalization

`hexalith-module test --manifest <v2> --mode package --profile <declared-suite>
--ci-owner-receipt <external-path>` durably publishes exact owner run, attempt,
environment and actual CI job identities before allocating a run workspace or service.
The receipt must be writable, link-free and outside deleted run workspaces. It cannot
be rebound to another allocation. It is operational recovery metadata, outside the
immutable descriptor/result schemas, and confers no candidate acceptance.

The workflow first requires successful isolated tests, then uses the exact local
pinned tool, generated Release/package imports and real services for blocking
integration. The integration step runs the helper as the step process, so the runner's
cancellation reaches it. The helper delivers it, and its own timeout, only to the tool's
own processes: the gated muxer and the tool it runs. The helper never forwards a
cancellation or timeout to composed processes, so the tool records withdrawal before it
stops them. The tool handles only SIGINT cooperatively. A tool that has not recorded
withdrawal by the helper's in-grace SIGTERM (6 s, or a second runner signal), its
8.5-second kill or its 120-second timeout kill is ended first, and a CI AppHost then
stops on losing its stdin. The runner's own process-tree kill after its cancellation
grace can do the same. Even then, the exact `down` below withdraws active attachments
before it stops what remains. After normal completion or its own timeout, the helper
runs exact `down --run-id`. The timeout is derived from the step and the job's remaining time, so
the timeout path and the finalizer both fit. After a cancellation the helper leaves
the exact down to an independent `always()` step, which also retries it after failure
or partial startup. That step first stops the surviving tool processes, then re-reads
the receipt:

- Without a receipt, it stops every other recorded-session process, then re-reads the
  receipt. A receipt that a tool orphaned by its muxer wrote meanwhile still leads to the
  exact `down`; only a still-absent receipt is `not-allocated`.
- With a receipt, it leaves owned composed processes, which carry the owner's run tag,
  to the exact `down`.

Before invoking down, it verifies repository/run/attempt/job and durable owner
bindings. A missing, unexecutable or unverifiable tool is recorded as
`tool-unavailable` unverified cleanup, and declared diagnostics are still retained. Cleanup completion requires zero owned resources and verified discovery.
Unknown discovery or leftovers fail with retryable metadata. Only classified,
redacted result and attachment documents are retained outside deleted workspaces;
private tokens, endpoint credentials and raw logs are excluded.

Reference package publication, accepted tool/catalog pins, release provenance and
revision-bound hosted cancellation/partial-startup qualification remain separate
prerequisites. Local controls and staged CI enrollment do not establish those gates.

## Local lifecycle results and cleanup

For declared suites in both local source/Debug and package/Release modes, the
runner now publishes validated `test-result.json` before cleanup and optional
archives. It reuses the immutable pre-launch descriptor bindings held by the
runner; partial startup uses the original issued run/attempt/environment identities
and explicit unavailable observations. The first outcome/cause/time survives
cancellation, explicit stop, cleanup errors and retries. Owner cancellation is
`cancelled`, and a later attach to that owner is refused as `owner-cancelled`.
`withdrawn` ends attached runs and their holds on expiry or environment withdrawal.
`owner-withdrawn` refuses an attach only to an owner whose recorded terminal is itself
`withdrawn`.

Command terminal status and outcome preserve that committed observation. Later
archive and cleanup errors remain visible as diagnostics and cleanup disposition;
they do not relabel a completed test. A finite metadata commit allowance remains
available when stopping has exhausted its allowance, without extending execution,
archive processing or cleanup. Unreadable existing outcome documents refuse
replacement rather than being treated as missing.

Successful local owners clean automatically after a reader-valid terminal result
has been published. Publication failure leaves owned resources and discoverable
pending cleanup available for exact retry without replacing the first outcome.
Test/startup failure and
startup/execution timeout retain surviving owned resources until
`hexalith-module down --run-id <owner-run-id>`. Cancellation without prior failure
cleans up. CI withdraws live attachments before bounded exact-owner cleanup on every terminal path. Exact cleanup is bounded and
retryable; separately started applications and other owners keep their resources
and data. Resource, workspace, claim and discovery failures remain visible, and
uncertain deletion is never `complete`.

`hexalith-module list --output human|json` reads validated durable state without
loading current manifests. It shows owner/environment/attempt, age from the original
request, failed owners, retention, cleanup status and recorded independent
deadlines. Legacy missing creation/identity fields stay unavailable. Attached run
identities and their absolute hold deadlines are listed, and a passed local owner with
live holds shows cleanup as pending.
Valid environments remain listed when another tracked file is invalid; the command
reports the listing as incomplete. Human and JSON output both expose known
leftovers and discovery uncertainty. Explicit down returns the surviving result
path as well as its cleanup observation.

Results, inspected native reports and classified redacted diagnostics remain in
`<state-directory>/diagnostics/<run-id>/` after workspace deletion. The default
state directory is `<local-application-data>/hexalith-builds/g4-runs`.
`test-result.json` names immutable diagnostic files and their SHA-256 identities;
no credential channel is retained in these snapshots. Unsupported termination or
artifact observations remain `not-yet-populated` and grant no proof.

The gated `PlatformLocalRunLifecycleTests` proof uses
`HEXALITH_PLATFORM_LIFECYCLE_LIVE=1` and `HEXALITH_DAPR_HOME`, retains evidence under
`_bmad-output/implementation-artifacts/evidence/2-5/`, and audits real success,
failed/partial-startup retention, timeout, explicit cleanup/retry and an
independently started peer's unchanged Redis data. Package runtime qualification
still requires published authoritative artifacts; local source proof grants none.

## Candidate selection and acceptance enforcement

Builds' `hexalith-module test` accepts an explicit `--candidate-request` signed
GitHub gate issuance for a declared package-mode suite. The independently enrolled
Builds reusable `candidate-policy.yml` workflow selects the committed PR merge
result for the exact repository/module/PR/head/base and current open/reopen/retarget
epoch, or the exact committed revision independently selected by a release workflow
dispatch on `refs/heads/main`. Other release-dispatch refs are refused. Host-owned workflow coordinates, protected-environment approval settings,
GitHub OIDC signatures and fresh authenticated GitHub API observations establish
its authority. Saved request or observation JSON is insufficient. Unavailable
approval, authentication, immutable source, request state or committed merge-parent
proof refuses before service startup. Candidate checkouts must be clean and exact.
Each job attempt permits one candidate invocation; the producing identity stays
reserved by its diagnostics after active state cleanup. A repeated invocation
refuses without changing the original owner, workspace or result.
No live issuer enrollment or release-publication authority is supplied here.

The executing consumer also obtains a fresh nonce-bound OIDC proof from the
approved Builds consumer workflow at that same enrolled Builds revision. That
opt-in workflow and its Builds-owned enrollment arrive with live issuer
enrollment; `domain-ci.yml` carries no candidate wiring and keeps `contents: read`
so existing callers are unaffected. Copying a signed issuance and CI
environment variables cannot authenticate a local invocation; the fresh proof
binds the current run, attempt and candidate and is not retained in snapshots.

The original workflow-run request identity remains immutable across pending
retries. GitHub's `run_attempt` supplies the issuer-ordered sequence and each retry
has distinct producing run and attempt identities. Reopened, retargeted or changed
requests require a fresh workflow decision; a distinct release dispatch always
creates a new request. The latest registered PR workflow request and latest issued
attempt govern, including pending, failed and cancelled successors. A completed
release request or closed PR refuses; terminal evidence never reopens its request.

The descriptor and terminal result now populate the selected `candidate`,
`decision` and `reuseLineage` representations already reserved by v1. Both preserve
the issued sequence, producing run/attempt and explicitly empty reused-source
lists; partial-startup results retain those same immutable bindings. Runs without
an authenticated candidate request are explicitly `baseline-only` diagnostics.
No test outcome, attachment hold, first outcome or cleanup semantics change.

`hexalith-module validate-result --candidate-request <issuance> --environment
<descriptor> --result <result>` performs fresh authority checks and compares
immutable bindings under the exact policy. It refuses foreign or unchanged-module
reuse, local/baseline/source evidence, wrong CI jobs/hosts, non-passing outcomes,
missing or mismatched expected/loaded identities, non-Release candidate artifacts,
wrong/empty/skipped/incomplete required suites and missing/inapplicable tool
qualifications. Refusals use stable `HXP301` conditions. The offline reader remains
an independent shape/timing validator and grants no acceptance.

Signed local HTTP/workflow fixtures verify selection and refusal paths only.
Authentic applicable tool adoption, Platform acceptance and integration qualification
remain mandatory independent prerequisites. Even complete JSON references
cannot authenticate their own qualifications. The final acceptance path refuses
`tool-qualification-authentication-unavailable` until an independently accepted
qualification authority is available. These checks do not claim live package-mode
CI qualification or change schemas, tool/catalog pins, publication or staging gates.

### Candidate artifact production

The Builds host must enroll the complete assembly inventory in
`CandidateGateConfiguration.Artifacts` independently of the request and tested
repository. Each entry supplies the assembly ID, kind, version and required
consumer entry assemblies with their v1 roles. Candidate entries select tracked
projects. List libraries in dependency order within each build stage. The
runner packs Contracts first, then server and extension packages, then builds
executables and test assemblies. Released dependencies supply a separate
catalog pin, including the
repository, commit and assembly hash. Their package archives must match the
Platform owner lock. Missing enrollment blocks candidate startup.

The runner checks the selected Git revision and working tree, including ignored
inputs. It builds Release outputs in a private attempt directory. Contracts,
server and extension packages go through a private NuGet feed and fresh cache.
The package ID, version, repository, commit and managed assembly must match the
build. The runner authenticates the archive hashes, selected mapping, revision
and attempt with the AppHost handoff key. Platform verifies the handoff and
uses a private copy of the package lock for the model and catalog reader.
It preserves the other owners’ entries and checks their released image digests.
Platform selects candidate services from the mapped service project list
and starts their Release DLLs. A missing entry cannot select a released image.
The composed host description also records its generated extension bindings and
project digests. These identify composition inputs and grant no load proof.

For enrolled Linux .NET processes the startup hook reports assembly loads to
the runner. The runner checks the process mappings and hashes the mapped DLLs.
Service processes use the `composed-host` role. McpCli uses `mcpcli` and the
suite uses `tests`. Enroll each managed test entry and the candidate assemblies
loaded by the private reader and gateway. The native runner launches the
measured test DLL and checks complete coverage after the final profile.
The descriptor preserves the expected inventory and loads
observed by handoff. The terminal result must retain those observations and add
all required consumers. A missing load, unknown assembly, changed hash or wrong
consumer fails closed. The runner writes `candidate-producer.json` in the
attempt diagnostics on success. A trusted workflow must independently retain
the aggregate `ArtifactEvidenceIdentity` and per-assembly
`ArtifactContentIdentities` and supply them to the gate at validation.
Recomputing them from submitted JSON does not authenticate the producer.

[Builds 6.25.0](https://github.com/Hexalith/Hexalith.Builds/releases/tag/v6.25.0)
ships the producer. Platform pins the tool and catalog in
[`eng/builds-tuple.json`](../../eng/builds-tuple.json). The pin and the Platform
tuple checks establish package provenance and collector output identities.
Candidate acceptance also requires the authenticated live load observations above.

No protected consumer is enrolled. Parties and Projects exclude candidates.
EventStore’s hosted `platform-package` diagnostics require a `baseline-only`
invocation. Keep that classification. A candidate needs a separate eligible
package suite, a protected issuer and consumer, independent producer digests,
required-test completion evidence and authenticated tool qualification.

## Accepted Platform qualification plan — publication and adoption pending

The Platform owner accepted [Q1–Q6 of the EventStore 4.16 handoff plan](../../_bmad-output/planning-artifacts/sprint-change-proposal-2026-11-09.md)
with “I accept” on 2026-11-09. The owning planning work is
[PLAT-ES416-QH](../../_bmad-output/implementation-artifacts/spec-plat-es416-qh-qualification-handoff.md).
This accepts Platform's plan and planned contract semantics. Builds' acceptance,
published schemas, runner/reader implementation, EventStore adoption and actual
qualification are still pending. The current reader continues to accept only the
v1 versions specified above. No v2 schema or consumer support is published here.

The accepted Platform design requires paired `hexalith.test-environment.v2`
and `hexalith.test-result.v2`, preserving policy v1 and all existing lifecycle,
candidate, artifact, deadline and outcome semantics. Qualification executions add
typed `bindings.qualification`; the result snapshots the same immutable identity
and advances only permitted observations. Q2 defines the planned groups:

| Group | Planned binding and refusal boundary |
| --- | --- |
| `profile` | Purpose and definition content identity; supported SDK/runtime/embedded component type and API version; backend/configuration and capability identities; expected inputs distinct from actually loaded observations and verifier readiness. |
| `hosts` | Distinct writer host/sidecar/cache instances with owned resource references, shared logical actor identity, writer/reader roles, observed protocol endpoints and placement membership. A peer URL alone supplies no independent-host proof. |
| `operations` | Owner-supplied lawful operations, fresh owning-actor read route, synthetic partition scope, semantic barriers and exact required-test-set identity. No provider command or private actor-key field. |
| `controls` | Allowlisted versioned run/owner/attempt/environment/profile/suite-bound operations, owned endpoint references, permitted host/partition/phase, finite deadlines and uses, reset and cleanup obligations. No arbitrary target or shell. |
| `observations` | Actual loaded identities/capabilities; host/barrier/placement transitions; requested/applied/released/reset control outcomes, times, affected resources and classified diagnostics. Unavailable producers block their required lanes. |

All references must resolve and agree with the existing run/resources/readiness,
artifact, suite and lifecycle bindings. Wrong versions/policy, foreign or duplicate
identities, contradictory observations, missing required controls and excessive
inputs refuse atomically. Publication and explicit adoption must precede handoff;
there is no in-place v1 amendment, automatic version selection or silent downgrade.
Existing v1 suites retain their current contract. `--profile` still selects an
owner-declared suite, and `HEXALITH_TEST_ENVIRONMENT_PATH` remains its descriptor
transport. No new module-manifest field is assumed available.

The plan also requires explicitly adopted private
`hexalith.test-endpoint-credentials.v2` for the new protocol/control credential
kinds, exact endpoint and run/attempt/environment/profile bindings, control scope
and expiry. Ordinary v1 Dapr invocation suites retain their existing channel.
Credentials stay outside descriptor/result snapshots, TRX, logs and retained
diagnostics. Module tests receive no backend principal or erasure signing key;
qualified HMAC receiver inputs remain in the existing OpenBao/Dapr secret boundary.

Builds must accept and deliver the exact design, mirrors, embedded schemas,
selection/readers/writers and private-channel support; EventStore must adopt it.
Platform then qualifies the exact executing tool/profile independently. Missing
supported Dapr revision/create-once/whole-batch/authorized-erasure capability
continues to block semantic execution. This planning acceptance changes no tool
qualification field, pin, readiness verdict or production gate.

The [unpublished v2 design](test-environment-v2.md#synthetic-review-fixtures) now
provides synthetic review fragments for this accepted planning work. It publishes
no schema and supplies no reader support, adoption or qualification.
