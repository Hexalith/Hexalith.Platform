# Story 4.17 — offline broker remediation intake (2026-11-13)

**The owner approved a Kafka-only successor on Dapr 1.19.2.** The prepared
workflow, Kafka configuration, EventStore `d8f53d92d` gitlink, Builds `v6.12.2`
pins, and derived locks are verified offline on Platform's working tree. Hosted
dispatch awaits commit and publication authorization to freeze the Platform
dispatch commit SHA and bind the existing single-attempt approval before
dispatch. RabbitMQ is deferred under DW-28.
Platform 4.17 and EventStore 3.21 remain **in-progress**. The latest retained result is
candidate-02's technical **FAIL, 20/24**. All five historical guarantees remain
**REJECTED/open**. Broker selection is **null** and production eligibility **FAIL**.

[Current Kafka-only intake](#dapr-1192-kafka-phase-a-dispatch-preparation) ·
[Comparison-profile admission check and toolchain verification](#1192-hosted-admission-recheck--2026-11-26) ·
[Original 1.19.2 intake decision and prepared attempt](#dapr-1192-candidate-intake--2026-11-26)

**Previous handoff (2026-11-14):** packet preservation and both public RabbitMQ submissions are
complete; [EventStore dependency tracking is reconciled and published](#eventstore-reconciliation-publication--2026-11-14).
The [Package A code contribution](#rabbitmq-package-a-code-contribution-submitted--2026-11-14) is now submitted as PR #4767; supported remedies and exact successor admission/execution remain outstanding. Earlier preparation
statuses below retain their dated context; approved acceptance criteria remain binding.

**Accepted priority:** [RabbitMQ error propagation first, then mandatory returns](#accepted-remediation-priority--2026-11-14).
Kafka work retains its concrete re-entry conditions; this decision supplies no new candidate.

The owner selected the three recommended routes: preserve the Kafka pressure guarantee and
investigate a genuine rejecting fault; analyze Kafka rotation causality offline; and prepare
the RabbitMQ supported-delivery intake while retaining its requirements. These decisions
authorize this analysis, not a changed predicate, exception, private runtime or new run.

## Governing baseline

The [candidate-02 assessment](../../_bmad-output/implementation-artifacts/evidence/4-17/candidate-02-hosted-attempt-1/attempt-assessment.json)
governs the [hosted report](story-4-17-broker-candidate-02-hosted-attempt-1.md). Its
[vector assessment](../../_bmad-output/implementation-artifacts/evidence/4-17/candidate-02-hosted-attempt-1/vector-assessment.json)
records 20 verified PASS and four verified FAIL, with integrity verified and cleanup credited.

| Historical guarantee | Candidate-02 observation | Current disposition |
| --- | --- | --- |
| Kafka pressure | No attributable rejection; acknowledged loss 0 | REJECTED/open |
| Kafka rotation | Attributable authorization denial, new effect once, no stale effect within the observation window | One verified PASS; historical failure unadjudicated, REJECTED/open |
| RabbitMQ pressure | No attributable rejection; acknowledged loss 3 at the bound | REJECTED/open |
| RabbitMQ rotation | Stale publish timed out, synthetic status 599 | REJECTED/open |
| RabbitMQ missing binding | Physically absent binding; unbound publish returned 204 | REJECTED/open |

Run 43386723091 used Platform `4d66ff5584e4f62239551bb02311649334171a84`, EventStore
`495dd24943031ec75e2822c6168ada3c8b9fdb82` and original configuration SHA-256
`b8601e3a6d4e8460d039573ca2f7e1728e52aa67e61fc0710d74cab5d072580b`.
Current checkout identity is not substituted for those execution identities.

## Kafka pressure: the replacement fault remains an engineering dependency

The accepted [`pressure_rejection`](../../references/Hexalith.EventStore/tools/dapr_broker_qualification.py)
requires the Dapr publish error to identify Kafka's throttling-quota rejection on
`qualification.backpressure`. The producer currently applies `producer_byte_rate=1024`.
Candidate-02 removed the fixture-retention loss, but its two 204s and six 500s still supply
no accepted rejection. A timeout remains an uncertain publication, including when it later persists.

Kafka 4.3.1 resolves to `26b251a451ce941d3d7a55e6487bcb7f16b5ad48`. Its
[Produce handler](https://github.com/apache/kafka/blob/26b251a451ce941d3d7a55e6487bcb7f16b5ad48/core/src/main/scala/kafka/server/KafkaApis.scala#L485-L553)
applies bandwidth/request quotas through channel throttling and returns partition results with
a delay; quota excess does not replace those results with error 89. The
[strict controller-mutation quota](https://github.com/apache/kafka/blob/26b251a451ce941d3d7a55e6487bcb7f16b5ad48/server/src/main/java/org/apache/kafka/server/quota/StrictControllerMutationQuota.java#L55-L64)
can throw that error, but it serves administrative mutations, as illustrated by
[topic creation](https://github.com/apache/kafka/blob/26b251a451ce941d3d7a55e6487bcb7f16b5ad48/core/src/main/scala/kafka/server/ControllerApis.scala#L362-L387).
It is not evidence of rejection of a Dapr publication to the already-declared topic.

**Conclusion from these sources:** the present fault cannot meet the unchanged predicate.
No supported Produce quota mechanism yielding that predicate was identified. This is not a
universal claim about every possible fault or future Kafka implementation. Request-rate quotas,
fetch throttling, administrative rejection, message-size errors and ordinary timeouts are not
demonstrated replacements for the accepted producer-pressure proof.

**EventStore 3.21 intake:** identify and demonstrate a supported, command-bound producer-pressure
fault reaching the accepted Dapr rejection. Preserve the full matrix, real publishing path,
cancellation bound, exact acknowledged-ID reconciliation, retention and recovery. If feasibility
cannot be demonstrated, retain FAIL and bring any proposed guarantee/predicate change back to
the owner as a separate decision. No executable replacement fault is supplied by this analysis.

## Kafka rotation: source comparison narrows, but does not establish, causality

| Capture | Available result | Evidence authority |
| --- | --- | --- |
| November 9 runs 42532773702 / 42532776864 | Stale publish returned 204 and its ID persisted after the deny ACL | Historical result in the [dated dispositions](story-4-17-local-broker-dispositions-2026-11-10.md); recovered receipts/readback agree |
| Candidate-01 attempt 2, run 43333995506 | Producer reported PASS | Packet verifier rejected integrity; no guarantee credit |
| Candidate-02, run 43386723091 | Stale publish returned an attributable Kafka authorization error after 0.41 s; no stale effect observed | Independently verified PASS for this capture |

The rotation scenario and denial predicate are unchanged across historical EventStore
`0a6725d51bb17a9eae28a24a53f3636bab9d48d7`, candidate-01
`02a4d3b2c9fedd18ea2da4d754ab4b68f7e29213` and candidate-02
`495dd24943031ec75e2822c6168ada3c8b9fdb82`. All keep the old publisher alive while creating the
new credential generation, restart the startup-loaded consumer/new publisher, revoke the old
principal through topic ACLs, inspect ACL state and test the old endpoint.

Historical-to-candidate tuning changes affect consume retry (1 s to 200 ms) and initial group
rebalance delay (0 to 100 ms). Candidate-01-to-02 leaves the Kafka tuning and rotation sequence
unchanged. These facts do not establish that either tuning caused the denial to start working.
Recovered packets show the historical failures waited about 17.91 s and 17.67 s after the
`qualification.events` deny command completed, versus 12.50 s and 12.44 s for the later passes.
All four list the same logical ACL entries before the stale
publish. Thus a simple explanation that the passing runs merely allowed more propagation time
is contradicted by the observed timing. This does not exclude a propagation fault.

| Capture | Deny receipts (events first; stride 2) | ACL list / stale publish | Events deny → stale start | Last deny → stale start |
| --- | --- | --- | --- | --- |
| Nov9 standalone | 852–864 | 866 / 867 | 17.908967 s | 2.499353 s |
| Nov9 fixture | 844–856 | 858 / 859 | 17.671233 s | 2.560966 s |
| Candidate-01, diagnostic only | 1330–1342 | 1344 / 1345 | 12.499999 s | 1.761552 s |
| Candidate-02, verified | 884–896 | 898 / 899 | 12.438183 s | 1.722227 s |

Indexes are zero-based in each packet's `commands.json`. Intervals subtract the deny command's
`endedUtc` from the stale request's `startedUtc`; these are worker wall-clock observations,
not independently attested monotonic timing. The ACL list includes the old principal's DENY
alongside its existing allows and the rotated principal's allows. The stale request starts
about 0.00012–0.00013 s after the list command finishes in all four packets.

This sanitized receipt comparison is retained here so its arithmetic survives artifact expiry.
Times are UTC, copied from the above receipts; the run labels use the historical November 9
designation even where the receipt's UTC date is November 8.

| Capture | UTC date | Events deny ended | Last deny ended | ACL list ended | Stale started |
| --- | --- | --- | --- | --- | --- |
| Nov9 standalone | 2026-11-08 | 23:02:46.971212 | 23:03:02.380826 | 23:03:04.880057 | 23:03:04.880179 |
| Nov9 fixture | 2026-11-08 | 23:06:01.672103 | 23:06:16.782370 | 23:06:19.343206 | 23:06:19.343336 |
| Candidate-01, diagnostic only | 2026-11-13 | 00:09:33.572874 | 00:09:44.311321 | 00:09:46.072747 | 00:09:46.072873 |
| Candidate-02, verified | 2026-11-13 | 07:38:53.745269 | 07:39:04.461225 | 07:39:06.183323 | 07:39:06.183452 |

For a recovered packet, read the indexes from `observation.json`'s `denialObservation`,
subtract the referenced `commands.json` times, and count the stale ID's effect rows in
`application-readback.json`. All four have one new-generation effect; stale effects are
respectively 1, 1, 0 and 0. Normalize the ACL-list output by stripping each line containing
`principal=`, sorting those lines, and joining with LF without a trailing newline. The normalized
set hashes to `f989dd74ef7b01a5a934ec979136437aed34539eb59e9910bd991615d36406de` in every packet.
These retained values permit arithmetic/comparison checks after expiry; re-examining the raw
packet still requires the original archive or independent retained custody.

An administrative ACL list does not prove the authorizer state seen by the next Produce request,
and the harness does not bind that request to a measured authenticated broker principal.
ACL propagation/request timing and effective-principal identity remain hypotheses rather than
an established cause. The unchanged mTLS identity model supplies no basis for a SASL reauthentication remedy.

**EventStore 3.21 intake:** adjudicate the source/receipt comparison and identify the minimum
missing observations needed to distinguish propagation from identity. A future evidence plan
must bind the actual old publisher/process and credential generation, effective principal,
installed and applied ACL state, stale request and persisted readback. Retain the positive
new-generation control. Cold old-generation denial remains unproved. The owner has selected
analysis rather than another run or acceptance of the lone PASS; no guarantee is closed here.

### Recovered artifact identities

All four ZIPs were retrieved read-only into temporary storage, checked against their API or
retained SHA-256 commitments and inspected for unsafe entries before extraction. They were not
added to the repository. Candidate-01 remains diagnostic-only despite matching archive bytes.

| Capture | Artifact ID | ZIP SHA-256 |
| --- | --- | --- |
| Nov9 standalone | 13638347236 | `20a1719b753c7379207bbeb92cc73f70af99b7fa7e71734fd4a58ec7427cf223` |
| Nov9 fixture | 13638293057 | `20643dbd7d3702f3f504b0a4ce5fd3fe627ff32493d00624d37dca40e81b8a27` |
| Candidate-01 attempt 2 | 13995674927 | `906c0d943e7a0ee8393bb83b96c4c917477fe18820afe37fe6ba7274afe7aeb7` |
| Candidate-02 | 14018214306 | `a26b848840ca8061a00d8ea7598b52b6a91b5331822645c23bc527278e40949a` |

The November artifacts belong to `Hexalith.EventStore`; the candidate artifacts belong to
`Hexalith.Platform`. Retrieve by artifact ID under those repositories' Actions APIs and verify
the ZIP hash before inspecting the packet. Relevant packet-relative files are `commands.json`,
`kafka/secret-rotation/{observation,application-readback,broker-diagnostics}.json` and
`execution-tools/qualify-dapr-brokers.py`. Historical readback places the stale receipt/effect
at `/ledger/49` and `/ledger/59`; later readbacks contain no stale-ID row within their bounds.

Within class `Run`, select method `scenario` (not `reconcile`). Hash its original bytes from the
eight-space-indented `if scenario == "secret-rotation":` line through immediately before the
eight-space-indented `if scenario == "cancellation-backpressure":` line, retaining indentation
and line endings. This block has identical SHA-256
`4e021674fcc83ce239cc0974abd1bf4f085b1f736e58f717214a4029b3de6613` in all four archived tools.
Runtime/CLI/component
versions and Dapr-binary/Kafka-image digests also match. These checks narrow the comparison;
they do not authenticate a missing broker principal or confer new qualification credit.

## RabbitMQ: supported delivery required through the entire publish path

Checked read-only on November 13: latest releases remain
[Dapr 1.19.1](https://github.com/dapr/dapr/releases/tag/v1.19.1) (October 31) and
[components-contrib 1.19.0](https://github.com/dapr/components-contrib/releases/tag/v1.19.0)
(October 22). The [NACK backport #4748](https://github.com/dapr/components-contrib/pull/4748)
merged November 6, so neither release supplies it.

The inspected upstream `release-1.19` source is
[`46cf4f95b0c84ecb4014b6f79103a1b1ca9c5fbc`](https://github.com/dapr/components-contrib/blob/46cf4f95b0c84ecb4014b6f79103a1b1ca9c5fbc/pubsub/rabbitmq/rabbitmq.go#L282-L345);
`main` is
[`440b15349565bb15f7a88636477864e5a9f8cc72`](https://github.com/dapr/components-contrib/blob/440b15349565bb15f7a88636477864e5a9f8cc72/pubsub/rabbitmq/rabbitmq.go#L282-L345).
Both return a confirmation error from `publishSync`, but `Publish` still retries with two-second
waits, returns success on cancellation in those waits, and discards reconnect errors. Both still
publish with `mandatory=false`; no return handler was found in the inspected component file.
**Inference:** the backport is a necessary candidate input for the observed NACK defect, not a
demonstrated end-to-end remedy. In particular, failure propagation under the outbound deadline
must be proven rather than inferred from its lower-level fix.

| Owning work | Required supported delivery | Closure evidence |
| --- | --- | --- |
| EventStore 3.21 / upstream RabbitMQ component: pressure | Surface NACK through retry/cancellation/deadline handling to Dapr | Effective reject-publish policy, attributable error on the exact topic, zero acknowledged loss, bounded cancellation and persisted readback |
| EventStore 3.21 / upstream component: rotation | Surface revoked-credential denial rather than discarding reconnect failure or reporting success on cancellation | Attributable ACCESS_REFUSED, new-generation effect once, controlled restart and stale-effect observation; outstanding cold-generation control retained |
| EventStore 3.21 / upstream component: missing binding | Mandatory publishing with correlated return handling, not only negative confirmations | Bound positive control, measured binding absence before/after and rejected unbound publication |
| EventStore 3.21 then Builds | Released supported runtime embedding the accepted fixes, exact profile/tool identities | Independent lock admission and runtime/component inventory, followed by Platform-owned full-matrix execution under an exact approved proposal |

These are prepared dependency requests against existing owning work, not owner acceptance or
claims that upstream delivery exists. An alternate exchange would route the message rather than
prove rejection of the missing binding. No private build, exception or catalog-pin change is
part of this handoff.

## Diagnostic proposal and qualification readiness

1. EventStore 3.21 accepts the bounded question, assertions and evidence plan. A diagnostic
   proposal may investigate an unproved remedy or unresolved rotation behavior using supported
   inputs; it must label its hypotheses and expected failures. Presenting a remedy as available
   requires demonstrated fault feasibility or supported delivery.
2. Platform prepares exact source, lock, original configuration hash, worker/tool requirements,
   predicted results and independent verifier calls. Reuse the existing producer and manual
   workflow; preserve all 24 vectors and the immutable candidate-02 source.
3. Obtain the separate exact execution decision. A future diagnostic proposal may explicitly
   expect failures; those remain FAIL and cannot grant technical or production eligibility.

Missing fixes or unresolved rotation evidence block qualification claims; they do not forbid an
explicitly bounded diagnostic proposal addressing a useful question. Undeclared/unsupported
inputs or identity drift block execution admission. An impossible pressure-attribution path
cannot be advertised as a remedy or satisfy qualification. No further diagnostic proposal is
authorized by this offline decision. Broker selection additionally requires authenticated AD-26 decisions and
the Story 4.9 profile inventory. Staging acceptance still needs 4.14–4.16 and exact shared-host
rehearsal/restore evidence. Existing declaration-derived Subscription rendering must be consumed,
not duplicated. This offline slice supplies none of those later acceptance results.

## Offline verification

- Reconciled the two governing JSON assessments: 24 observed, 20 PASS, four FAIL, five historically
  rejected rows, verified integrity, credited cleanup, null selection and production FAIL.
- Matched the original candidate-02 JSON to its assessment SHA-256. No current source was
  substituted for an execution input, and no historical assessment was rewritten.
- Compared the rotation source across the three canonical EventStore revisions and inspected
  primary immutable Kafka/RabbitMQ sources. Residual causal uncertainty remains explicit.
- Checked local links and changed-file whitespace. No new broker run or qualification packet
  was produced; this report is an intake, not a verifier result.

## Successor proposal — offline assessment continuation (2026-11-13)

**Offline scope and evidence criteria approved by the owner; exact implementation inputs and
execution remain conditional.** The published
reconciliation baselines were checked before editing: Platform local/remote main
`44756d1db8a38ac305cbb5247ae9cd52985b1d76` and its root-declared EventStore checkout
local/remote main `5f4db84502c7c54b316dd9429dccd12ae881e759`, both clean. The separate
EventStore sibling checkout has divergent history and concurrent tenant-boundary edits;
this continuation uses the baseline-matching checkout and leaves that sibling untouched.
These documentation identities do not replace the run identities above.

EventStore's proposed [remediation evidence contract](../../references/Hexalith.EventStore/docs/implementation/story-3-21-broker-remediation-evidence-contract.md)
owns the detailed source findings, minimum rotation observations and Given/When/Then acceptance
criteria. This is a local cross-repository proposal, with publication/adoption still outstanding.

### Workstreams and acceptance dependencies

These workstreams can advance independently. A supported-input diagnostic may address a bounded
rotation question while explicitly predicting unresolved pressure/RabbitMQ failures; delivery of
every remedy is required for qualification claims, not for proposing that diagnostic. Every run
still needs its own exact acceptance and the complete matrix. The numbered rows describe local
dependencies, not a requirement to finish all remediation before useful analysis can proceed.

| Order / owner | Concrete successor work | Proposed acceptance before moving on |
| --- | --- | --- |
| 1 — EventStore 3.21, Kafka pressure | Identify a supported Produce-pressure path yielding the unchanged exact Dapr quota rejection. Current byte-rate and request quotas throttle. A strict controller-mutation quota is administrative, not proof of the pressure publication. No such alternative was identified. | Given an exact supported tuple, when its source path is inspected, then the genuine Produce rejection and Dapr error mapping are identified. Without that mechanism, report unresolved feasibility and retain FAIL; no configuration-only retry is a remedy. |
| 2 — EventStore 3.21, pressure producer/verifier | Only after feasibility, specify fault application/removal receipts and independent verification. The current `validate_observations` also requires the literal `producer_byte_rate=1024` command; Platform's bounded schema has no replacement-fault field. | Given an accepted mechanism, when a future contract is reviewed, then producer and verifier bind that exact fault without changing `pressure_rejection`, the cancellation/readback bounds, retention, zero acknowledged loss or the full matrix. Implementation requires its own accepted scope; no code/profile changes occur here. |
| 3 — EventStore 3.21, Kafka rotation | Audit historical failures and candidate-02 using a joined publisher/process/generation → actual broker principal → installed and applied ACL → stale request → persisted readback record. Keep the new-generation positive control and unproved cold-generation question. | Given the original captures, when a cause is asserted, then the necessary joined observations support it. Missing principal/applied-state evidence yields an explicit unadjudicable historical cause. A future instrumented capture tests hypotheses; it cannot fill absent historical observations. The single verified PASS grants no closure. |
| 4 — EventStore/upstream, RabbitMQ | Obtain NACK propagation through retries/cancellation, revoked-credential/reconnect error propagation, and mandatory publishing with correlated returns completed before success. | Given the real Dapr publish path, when each existing fault is applied, then its unchanged attributable-error/effect predicate passes with bounded cancellation and persisted readback. A lower-level fix or native client test alone is insufficient. |
| 5 — EventStore, Builds, then Platform | Identify a supported official runtime embedding the required fixes, independently admit exact locks, and obtain Builds catalog/CLI/runner acceptance. Then prepare exact Platform source/configuration/worker identities, predictions and verifier calls. | Given accepted supported inputs and a separately accepted diagnostic question, when the execution proposal is reviewed, then all 24 vectors and separate capture/integrity/technical/cleanup/authority outcomes remain. A later exact execution decision is required. No attempt is dispatched by this proposal. |

Current upstream delivery was rechecked read-only on November 13. Dapr v1.19.1 resolves to
`cfb5ee090dda7cfc26145c7703605d831350aa2a`; its
[go.mod](https://github.com/dapr/dapr/blob/cfb5ee090dda7cfc26145c7703605d831350aa2a/go.mod)
embeds components v1.19.0, `1d331c389f11baaa1d664022b6b6c2f59811ce11`.
The latest runtime/component releases still predate the NACK backport. The exact main and
release-1.19 heads and remaining publish-path defects listed above were reconfirmed; the
EventStore contract links every inspected source. **No supported complete remedy is available
from those checked releases.** Source defects are demonstrated; proposed error propagation and
return handling are required delivery, not demonstrated end-to-end remedies. The particular
path causing the historical RabbitMQ 599 remains a hypothesis.

### Packet custody: decision and completion before expiry

The read-only [artifact listing for run 43386723091](https://api.github.com/repos/Hexalith/Hexalith.Platform/actions/runs/43386723091/artifacts)
still reports artifact `14018214306` unexpired, 1,650,434 bytes, digest
`a26b848840ca8061a00d8ea7598b52b6a91b5331822645c23bc527278e40949a`, with expiry
**2026-12-13T07:40:43Z**. The retained assessment records 544 entries and `bytesCommitted=false`.
A temporary verified download and retained assessment links do not establish durable custody.

**Required Platform owner decision:** name the accepted durable destination/failure domain,
retention period, access/deletion rules, transfer operator and independent verifier. Decide
preservation of the two historical Kafka failure packets as well as candidate-02; retain
candidate-01 only with its diagnostic-only label if it remains part of the comparison. Their
identities/digests are in the recovered-artifact table above. Read-only artifact APIs confirmed
the following separate deadlines; **the earliest preservation deadline is December 8**:

| Archive / evidence authority retained | Artifact | Recorded expiry (UTC) |
| --- | --- | --- |
| [Historical standalone failure](https://api.github.com/repos/Hexalith/Hexalith.EventStore/actions/runs/42532773702/artifacts) | `13638347236` | `2026-12-08T23:05:01Z` |
| [Historical fixture failure](https://api.github.com/repos/Hexalith/Hexalith.EventStore/actions/runs/42532776864/artifacts) | `13638293057` | `2026-12-08T23:08:16Z` |
| [Candidate-01, diagnostic-only](https://api.github.com/repos/Hexalith/Hexalith.Platform/actions/runs/43333995506/artifacts) | `13995674927` | `2026-12-13T00:11:32Z` |
| Candidate-02, independently verified packet with technical FAIL | `14018214306` | `2026-12-13T07:40:43Z` |

All four were reported unexpired with the retained digests. Candidate-02's deadline does not
extend the others. No destination or transfer is authorized here.

**Proposed custody acceptance:** Given that decision, when the separately authorized operator
preserves each selected archive, then retain its exact original sanitized ZIP without repacking,
API identity/run/source metadata, own archive digest, complete per-entry inventory, manifest/schema
identity and original evidence-authority label. Independently retrieve each archive from the chosen
destination, verify its own digest and every entry against its complete custody inventory, also
validate its packet manifest using its original schema, inspect extraction safety/private-material
exclusion, and record any original validation failure without upgrading evidence authority.
Candidate-02 specifically has 544 archive entries and 520 manifest artifacts; those counts do not
apply to other packets. Record a durable custody receipt per archive with destination, retention,
operator/verifier and completion time **before that archive's expiry**. Retain original commands,
loaded configuration, publisher/ACL diagnostics and persisted
readback needed for adjudication, plus original verifier/configuration identities. A reduced
summary is not the full packet. No custody receipt or transfer result is claimed by this assessment.

### Scope submitted for owner decision

1. **EventStore:** accept pressure feasibility investigation and the conditional producer/evidence
   contract scope, retaining FAIL if no supported mechanism meets the current predicate.
2. **EventStore / Platform:** accept the rotation minimum-evidence contract and decide whether
   historical causality is unadjudicable; approve exact supported observation/cold-generation
   scope before implementation. No historical principal or applied-state observation is invented.
3. **EventStore / upstream / Builds:** accept the three RabbitMQ delivery requirements and
   end-to-end criteria; identify an official supported tuple before any pin-adoption proposal.
4. **Platform custody owner:** choose custody terms, operator and verifier, then authorize and
   complete independently verified preservation before each recorded expiry, starting
   **2026-12-08T23:05:01Z** for the relied-on historical packets and no later than
   **2026-12-13T07:40:43Z** for candidate-02.

After those decisions, any exact execution proposal still requires separate acceptance. Both
parent statuses remain **in-progress**, all five historical guarantees **REJECTED/open**,
technical qualification **FAIL (20/24)**, selection **null** and production eligibility **FAIL**.
AD-26, profile inventory and staging/shared-host/restore prerequisites remain unchanged.

### Owner approval and active next steps — 2026-11-13

The owner's subsequent **“approve”** accepts this offline proposal: pressure-feasibility
investigation and conditional producer/evidence-contract scope, the minimum rotation evidence
criteria, the three RabbitMQ delivery requirements and the per-archive custody acceptance
criteria. This is the owner's acceptance of the requirements, not an upstream delivery receipt,
Builds catalog adoption, guarantee closure or approval of an unspecified execution.

Proceed with the independent offline workstreams under the existing predicates. Pressure
implementation remains conditional on an identified supported rejecting mechanism. Rotation
instrumentation must still establish a supported request/principal/applied-state join and exact
capture/admission changes. The approved treatment of missing historical observations is to
retain an unadjudicable cause and the open guarantee; later evidence cannot manufacture those
observations. No available remedy or qualified broker is inferred from approval.

An additional read-only recheck matched the recorded ZIP digests of both historical failure
packets and candidate-02. Searches of retained non-source JSON/log/text outputs found none of
the stock principal/request audit markers needed for that join; the EventStore contract records
the bounded search and its limits. No new qualification credit was produced.

**Still required for custody:** the actual destination/failure domain, retention/access/deletion
terms, transfer operator and independent verifier. Story 4.13 remains backlog and supplies no
accepted destination for these packets. Approval accepts preservation criteria but supplies none
of those missing values; the information request is pending. No transfer has started.

**Still required for execution:** an exact source/lock/configuration/worker/tool proposal and
its separate execution decision. No run, runtime-pin change, broker selection, commit or push
is authorized by this recorded offline acceptance. Both parent stories and all qualification
dispositions above remain unchanged.

## Applied recommendations — 2026-11-14

The owner's **“apply recommended”** direction is applied through the following concrete offline
deliverables. Existing qualification/runtime inputs and both main revisions remain unchanged.

| Recommendation | Completed action | Remaining dependency |
| --- | --- | --- |
| Preserve packets first, using an existing archive | [Preservation preparation](story-4-17-packet-custody-preparation-2026-11-14.md): all four untouched ZIPs staged locally with one complete inventory/manifest; independent verification passed for 2,215 entries and 2,059 packet artifacts. | No accepted off-site archive/allocation/access was identified in the inspected handoffs. Destination/access and real operator/verifier bindings are needed for transfer. Local staging uses hard links to the original cached files after disk-space recovery; it is not independent custody. |
| Bound Kafka pressure investigation | [Kafka work package](../../references/Hexalith.EventStore/docs/implementation/story-3-21-kafka-bounded-investigation.md): bounded source review complete, precise upstream question prepared, and stop condition applied. | No supported Produce-pressure rejection path was identified. Do not implement a replacement fault or tune the current quota without that path; unchanged predicate remains FAIL. |
| Prepare minimal Kafka rotation observations | The same package identifies supported dynamic broker logger controls, exact source capabilities, targeted full-log retention and prospective producer/verifier/admission changes. | Process/socket ownership, stale-ID/request correlation and audit/request association are still unresolved. Logging is a supported candidate input, not demonstrated causality or an implementation-ready remedy. |
| Prepare two RabbitMQ upstream packages | [Local issue-ready drafts](../../references/Hexalith.EventStore/docs/implementation/story-3-21-rabbitmq-upstream-work-packages.md): A combines pressure/rotation publish-error propagation; B covers optional mandatory publishing and correlated returns. Existing issue #4697's closed-but-unresolved mandatory half is referenced. | No issue posted, upstream acceptance or supported release delivery. EventStore/Builds alignment and Platform exact full-matrix execution remain later steps. |

The retained-packet hold is now concrete: keep the originals while the guarantees remain open,
then review deletion against applicable retention/backup/rollback requirements; no automatic
expiry is introduced. Prefer an already approved off-site archive over provisioning a new service.
The search result is limited to inspected handoffs, not a claim that no archive exists anywhere.

A future full-matrix diagnostic must answer a specific observation question with explicit expected
remaining failures, exact supported inputs and separate execution acceptance. No retry was run.
Both parent statuses remain **in-progress**, all five historical guarantees **REJECTED/open**,
technical qualification **FAIL (20/24)**, broker selection **null**, production eligibility **FAIL**.

## Packet preservation completed — 2026-11-14

The owner subsequently admitted all four exact sanitized ZIPs and the unchanged inventory
manifest to the existing Scaleway archive. The [custody receipt](story-4-17-custody/receipt.json)
accepts all five exact versions under `hexalith-recovery-points`, `fr-par`, prefix
`evidence/4-17/20261114t010116z-5574db84/`, completed at
**2026-11-14T01:14:47.503827Z**, before every respective GitHub expiry. The
[completed preservation record](story-4-17-packet-custody-preparation-2026-11-14.md#off-site-custody-completed--2026-11-14)
retains object versions, protection and the links to the inspected plan, current preflight,
conditional upload intents/results and separate validator-only download evidence.

The independent automated readback matched all five digests, **2,215 entry inventories**,
**2,059 packet artifact hashes**, original schemas, safety and bounded private-material
exclusions. All original identities and authority labels remain, including candidate-01's
diagnostic-only/original integrity rejection. This is separate agent execution on a shared
host; it supplies no independent human accountability or security boundary. Existing AES256,
thirty-day COMPLIANCE minimum and no-expiry `evidence/` lifecycle were verified. The
Administrator owns the no-deletion hold until guarantees close, followed by policy review.
Original cache/staging bytes and the manifest's historical local-only/null fields are unchanged.

**The destination decision and packet-preservation dependency above are now resolved.**
Kafka pressure feasibility, historical rotation adjudication/instrumentation, RabbitMQ delivery,
EventStore/Builds alignment, exact future execution acceptance, staging and Subscription
prerequisites remain open. No new qualification was dispatched. Platform 4.17 and EventStore
3.21 remain **in-progress**; five guarantees **REJECTED/open**, technical **FAIL (20/24)**,
selection **null**, production **FAIL**.

The [post-review record](story-4-17-custody/post-review-verification.md) documents local tooling
corrections, the historical transport-count limit, a passing manifest scan and current ACL
privacy established by stable-inventory inference. [Final local checks](story-4-17-custody/post-review-checks.json)
pass 49 controls while preserving original transfer/verification evidence. No transfer was
replayed and no qualification outcome changed.

## Rotation observation feasibility — 2026-11-14

The next approved offline investigation is recorded in the
[rotation feasibility decision](story-4-17-kafka-rotation-observation-feasibility.md).
The existing TCP forwarder emits no socket-pair association; Kafka's default Log4j pattern
omits thread identity while request/authorizer records use separate appenders. A handler
TRACE entry is a useful source lead, but levels alone do not establish an audit/request join.
The stock Produce request-log path still omits the stale HTTP message ID.

**No complete supported correlation method is demonstrated; instrumentation is not ready.**
The report maps conditional producer/forwarder/verifier/admission changes and refusal controls,
preserving the separate cold-generation question. No causal verifier, source/profile change,
upstream message or diagnostic run was implemented or authorized. Packet custody stays complete.
Both parents remain **in-progress**, five guarantees **REJECTED/open**, technical **FAIL (20/24)**,
selection **null**, production eligibility **FAIL**.

## Controlled publication association — 2026-11-14

The next bounded source-only task is complete in the
[controlled-association decision](story-4-17-kafka-controlled-association.md).
Dapr's outbound timeout can return without joining the component invocation; the pinned Kafka
component ignores that context. Sarama's synchronous result establishes completion for one
message, while its exposed drain path closes the producer. No nonclosing witness covering all
earlier Dapr invocations and their Produce attempts was established for the same live publisher.
A later HTTP success, a sentinel, readback or a calculated wait therefore cannot establish the
empty-other-work invariant. These are source conclusions, not a demonstrated historical cause.

**The source-path stop criterion applies: no causal instrumentation or logging-only retry is
ready from this construction.** Reopening needs a concrete supported completion/discrimination
witness, or a separately accepted alternative correlation design. Forwarding/principal,
serving-ACL/audit and cold-old-generation evidence remain separate dependencies; Kafka pressure
and RabbitMQ delivery remain open. No new implementation, candidate, run or upstream message
was produced. Packet custody remains complete; Platform 4.17/EventStore 3.21 remain
**in-progress**, five guarantees **REJECTED/open**, technical **FAIL (20/24)**, selection
**null**, production eligibility **FAIL**.

## RabbitMQ upstream handoff submitted — 2026-11-14

The owner's **“yes”** approved exactly the two prepared public issue titles, bodies and
`dapr/components-contrib` destination bound by the [publication plan](story-4-17-upstream/plan.json).
Fresh [preflight checks](story-4-17-upstream/preflight.json) matched the approved body/source
hashes and inspected public source/release identities. Bounded duplicate searches found no exact
new duplicate; the known closed/completed #4697 remains the linked predecessor for Package B.
These searches do not prove global absence.

| Prepared dependency | Actual public submission | Created (UTC) |
| --- | --- | --- |
| Package A: preserve publish errors through cancellation and reconnect | [dapr/components-contrib #4764](https://github.com/dapr/components-contrib/issues/4764) | 2026-11-14T03:22:27Z |
| Package B: opt-in mandatory publishing and correlated unroutable returns | [dapr/components-contrib #4765](https://github.com/dapr/components-contrib/issues/4765) | 2026-11-14T03:22:57Z |

The [submission receipts](story-4-17-upstream/receipts.json) retain each exact content commitment,
request/result time, repository, issue identity and separate remote readback. Both retrieved
titles and full bodies match the approved files byte for byte. The connected GitHub write first
returned a definitive 403, “Resource not accessible by integration,” with no issue identity;
post-refusal exact-title searches were empty. The same approved submissions then succeeded
sequentially through the existing authenticated `gh` CLI under the spec's recorded transport
fallback. The refusal, reconciliation and partial first success were retained before proceeding.
No comment, label, assignment, existing-issue update, attachment or credential change was made.

**The public submission handoff is complete; upstream acceptance, implementation and supported
release delivery remain outstanding.** The issues are dependency requests, with source findings,
historical observations and unexecuted recipes kept distinct. No reproduction, broker run or
diagnostic was executed. Kafka pressure and controlled-association stop rules remain binding;
principal, applied-ACL and cold-old-generation gaps remain separate, and packet custody stays
complete.

EventStore 3.21 still owns assertions and admission of the exact supported runtime/component/lock
identities after upstream delivery; Builds still owns catalog/CLI/runner alignment. Platform still
needs a separately accepted exact source/configuration/worker/tool execution proposal and all 24
vectors. AD-26 and Story 4.9 profile inventory, staging 4.14–4.16, shared-host rehearsal/restore
evidence and reuse of the existing declaration-derived Subscription renderer remain required.
No input, predicate, timeout, historical evidence or authority outcome changes through publication.
Platform 4.17 and EventStore 3.21 remain **in-progress**; five guarantees **REJECTED/open**,
technical **FAIL (20/24)**, broker selection **null**, production eligibility **FAIL**.

### Handoff clarification after review — 2026-11-14

The public recipes assume an existing owned TLS fixture with setup, controlled restart,
credential-generation and ID-based persisted-readback facilities. They are not a self-contained
fixture and do not admit execution. Historical measurements summarized in the issues are indirect
reports of candidate-02 evidence: the [immutable public summary](https://github.com/Hexalith/Hexalith.Platform/blob/3ebb3ac3ff9da06afa4ceb43ec85a5388d6326bc/docs/implementation/story-4-17-broker-candidate-02-hosted-attempt-1.md)
identifies [run 43386723091, attempt 1](https://github.com/Hexalith/Hexalith.Platform/actions/runs/43386723091),
executed from Platform `4d66ff5584e4f62239551bb02311649334171a84` and EventStore
`495dd24943031ec75e2822c6168ada3c8b9fdb82`. These summaries do not replace the retained packet
or supply a fresh reproduction.

Follow-up remains with the existing EventStore 3.21 supported-delivery work. Re-entry requires
upstream implementation plus an official supported Dapr runtime release embedding the required
fixes; EventStore must then admit the exact supported inputs. Builds alignment and a separate
exact Platform full-matrix execution proposal/decision remain required. Publication supplies no
technical acceptance, broker selection or production eligibility.

## EventStore dependency tracking reconciled locally — 2026-11-14

The root-declared EventStore checkout's
[current parent tracking](../../references/Hexalith.EventStore/_bmad-output/implementation-artifacts/spec-3-21-production-dapr-runtime-pin-and-durable-broker-qualification.md#completed-platform-dependency-handoff--2026-11-14),
[owning evidence contract](../../references/Hexalith.EventStore/docs/implementation/story-3-21-broker-remediation-evidence-contract.md#completed-platform-handoff-reconciliation--2026-11-14)
and existing deferred entry now consume the published Platform receipts at
`bad341e575ffc936ab8d36705e9bbd142f74604d`. They distinguish completed off-site custody and
actual issues #4764/#4765 from outstanding supported delivery, and retain the Kafka source
stop rules and concrete re-entry dependencies. Their earlier dated pending-custody/unposted
statements remain history; the original RabbitMQ/Kafka work packages and submission commitments
are unchanged.

This reconciliation is local documentation on EventStore
`51dd68b86a690ffe9e11c565dccec49b2d401a94`, not a published/adopted successor input. Neither
checkout revision, index nor gitlink was changed. No storage operation, upstream message,
source/profile/pin change or execution occurred. Both parents stay **in-progress**, five
guarantees **REJECTED/open**, technical **FAIL (20/24)**, selection **null**, production **FAIL**.

## EventStore reconciliation publication — 2026-11-14

Following the completed local review, the owner requested publication of all changes. The
EventStore documentation reconciliation is now published on main at
[`cf803659c8bdb965d26b479fc6547a6be08801c7`](https://github.com/Hexalith/Hexalith.EventStore/commit/cf803659c8bdb965d26b479fc6547a6be08801c7),
after a clean rebase onto `889d42845e048567663ba6b373bff881cdd3021b`.
The reviewed parent/contract text and ledger disposition were preserved, and the retained
94-input/24-vector offline audit passed again. Platform records this verified published
EventStore revision in its gitlink. The preceding local-only statements describe preparation
before this separate publication request. Publication supplies no supported fix, new execution,
guarantee closure, input admission or broker selection; all parent and qualification states remain.

## Accepted remediation priority — 2026-11-14

The owner's **“apply recommended”** following the detailed tradeoff assessment accepts
RabbitMQ-first engineering priority. Use the existing EventStore supported-delivery work
and the two already submitted issues; their requirements and original submission bytes
remain unchanged. This records priority, not upstream acceptance or implementation.

| Order | Work | Required outcome |
| --- | --- | --- |
| First | [Package A / #4764](https://github.com/dapr/components-contrib/issues/4764) | Preserve broker NACK and revoked-credential errors through confirmation, retry, reconnect and cancellation. Bound blocking paths and propagate the real outcome through Dapr under existing acceptance criteria. |
| Next | [Package B / #4765](https://github.com/dapr/components-contrib/issues/4765) | Opt-in mandatory publishing with returns associated with the actual attempt/channel and resolved before success, including concurrency and reconnect controls. |

The [owning EventStore priority and re-entry contract](../../references/Hexalith.EventStore/docs/implementation/story-3-21-broker-remediation-evidence-contract.md#accepted-remediation-priority--2026-11-14)
carries the implementation requirements. A focused upstream contribution is a possible
future acceleration route with its own concrete implementation scope; this priority
decision starts no contribution or new external communication.

Kafka pressure remains paused until a supported Produce-pressure mechanism satisfies
the unchanged rejection predicate. If Kafka is strategically necessary, resolve the
pressure-contract question before more speculative work; no contract change is approved
here. Rotation remains paused until a concrete supported completion/discrimination
witness or separately accepted correlation design establishes the missing evidence joins.
Do not add logging-only retries, fixed waits or correlation infrastructure. Historical
causality remains unadjudicable on existing evidence. Kafka may re-enter independently
when its own input and EventStore admission are concrete.

When the existing broker item is discussed in normal sprint planning, the EventStore 3.21
maintainer checks the existing issues and official release records manually, recording
material changes in the existing reopened broker item and owning evidence contract
linked above. No monitoring service, scheduler or automatic retry is added.
For RabbitMQ, a component merge, partial package delivery or closed issue is insufficient:
identify an official supported Dapr release embedding the required fixes, then obtain
EventStore exact runtime/component/source/binary/image/lock admission and Builds tool
alignment. Platform then prepares a separately accepted exact configuration/worker/tool
full-matrix proposal. No new execution is admitted by this priority decision.

RabbitMQ remediation alone does not make the current 24-vector aggregate pass. Retain
Kafka failures and historical open guarantees, AD-26/profile selection, staging 4.14–4.16,
shared-host/restore prerequisites and existing Subscription rendering. Both parents remain
**in-progress**, five guarantees **REJECTED/open**, technical **FAIL (20/24)**, selection
**null** and production eligibility **FAIL**. Packet custody and its December 13 manual
review obligation continue unchanged. This local decision is not publication or delivery.

## RabbitMQ Package A code contribution submitted — 2026-11-14

After the owner approved the exact prepared code and texts with “do”, Platform forked
`dapr/components-contrib` to `jpiquot/components-contrib`, pushed the tested branch
`fix/rabbitmq-publish-errors-4764`, and opened
[PR #4767](https://github.com/dapr/components-contrib/pull/4767). The PR was observed
**OPEN**, with one DCO-signed commit `96c3259b7c12a476edd208848153d3cf72a8c4f0`,
base `440b15349565bb15f7a88636477864e5a9f8cc72` and tree
`055ab8a8a908eacb09828847232c94ed1c74b07f`. Exact UTF-8 title/body, commit message,
head, tree and parent readbacks matched the approved package.

The [submission receipt](story-4-17-upstream/package-a-pr-2026-11-14/submission-receipt.json)
retains stage-by-stage writes, fresh account observations and upstream preflights before
the first write and PR creation. Main remained at the approved base and #4766 remained
OPEN at its reviewed head. The [package record](story-4-17-upstream/package-a-pr-2026-11-14/README.md)
retains all 14 component/static checks, 89 procedure assertions, the unchanged reviewed
contribution plus logging/lint delta, and source/text identities. All disposable jobs
finished and were removed.

This partially addresses #4764. Integration, certification and conformance suites, real
broker recovery/redelivery, Dapr runtime mapping and Package B/#4765 are not delivered
by this PR. Its shared-transport cancellation consequence and SDK observation limits
remain disclosed. Earlier statements that no code contribution started describe the
prior priority/preparation stages; this section records the subsequent approved submission.

Submission is not upstream acceptance, merge or supported-runtime delivery. The gate remains
an **official supported Dapr release embedding the required fixes**, then EventStore exact
runtime/component/source/binary/image/lock admission, Builds alignment and a separately
accepted Platform full-matrix proposal. Both parent stories remain **in-progress**;
technical qualification **FAIL (20/24)**, five historical guarantees **REJECTED/open**,
selection **null** and production eligibility **FAIL** are unchanged. Kafka re-entry,
packet custody and the December 13 Administrator review remain unchanged. Platform and
EventStore have not been pushed as part of this submission.

## RabbitMQ Package B local contribution prepared — 2026-11-14

Package A [PR #4767](https://github.com/dapr/components-contrib/pull/4767) remained OPEN. All
six upstream workflows awaited maintainer approval (`action_required`), with no reviews or
comments as of 2026-11-14T11:54Z, so nothing on it was actionable. The owner's **"Adopt all"**
fixed three decisions. The base is Package A's head `96c3259b7c12a476edd208848153d3cf72a8c4f0`.
An unroutable return is terminal (`pubsub.NewTerminalError`, FailedPrecondition, no retry).
`publishMandatory=true` without `publisherConfirm` fails `Init`.

The [local package record](story-4-17-upstream/package-b-local-2026-11-14/README.md) retains
[contribution.patch](story-4-17-upstream/package-b-local-2026-11-14/contribution.patch)
(SHA-256 `7d55faea09b30fe31228566601e72e04b2158bc64a65d9d45fb086c16a31e392`), relative to
`96c3259b`. It changes only seven `pubsub/rabbitmq` files. Opt-in `publishMandatory` publishes
with `mandatory=true`, never `immediate`, and registers one capacity-one return listener per
channel generation. Each attempt resolves a buffered return only after its own ACK, using Package
A's one-outstanding-publication invariant. A return then fails that call at once with
`312 NO_ROUTE`, never replaced by cancellation, timeout or retry exhaustion. A mismatched return
fails closed as non-conclusive. A generation with an unresolved mandatory attempt is never
published on again; the next attempt reconnects. The default is unchanged, and correlation
ignores application message IDs.

Fresh disposable jobs fetched the official base by SHA and Package A's head from its retained
bundle. A read-only `ls-remote` found `refs/pull/4767/head` still at `96c3259b`. The jobs
applied the patch unchanged to a local signed-off test commit. Its tree
`50f8ef2d3d3a240595d6088917f9d51afe04ec3c` equals base plus patch. The
[test results](story-4-17-upstream/package-b-local-2026-11-14/test-results.json) are **PASS**
for all 15 required receipts: Package A's 14-check set rebased to `96c3259b`, plus
`make check-component-metadata`. Both lint runs report `0 issues.` The full unit suite passed
73/232 (floor 62/196), the focused race run 330/1000 (floor 230/720) and the legacy fixture 10/10.
gofmt, vet and `diff --check` are empty, and no tidy diffs remain. Eighteen negative controls each
failed the tests when one Package B behavior was removed. All eight I/O-matrix rows, plus the
concurrent duplicate-ID case, map to passing tests. Both jobs finished and were removed, and no
remote write occurred.

Nothing was pushed, forked, opened, commented on or labeled (#4764–#4767). No broker, Dapr
runtime, conformance/certification suite or qualification ran. The
[integration proposal](story-4-17-upstream/package-b-local-2026-11-14/integration-proposal.md)
is unexecuted, and no Dapr HTTP mapping, upstream acceptance or delivery gate is claimed. A forced
reconnect resets the shared connection, as Package A's cancellation abort does; this remains an
implementation consequence awaiting broker evidence. Submission waits for Package A, or ships as
a stacked PR, in a later separately approved slice. Review round 1 ran three independent layers
and applied 15 test, wording and record fixes, including exchange-only and routing-key mismatch
controls. Its only production edit folds the unroutable check into the existing terminal condition.
One shared-submodule hazard was deferred to the ledger. Another session's Platform commit
`70a016a98c97c19656a4c279a93b88e255d41b07` published the draft spec; this slice pushed nothing.

The gate remains an **official supported Dapr release embedding the required fixes**, then
EventStore exact runtime/component/source/binary/image/lock admission, Builds alignment and a
separately accepted Platform full-matrix proposal. Both parent stories remain **in-progress**;
technical qualification **FAIL (20/24)**, five historical guarantees **REJECTED/open**,
selection **null** and production eligibility **FAIL** are unchanged. Kafka stop rules, packet
custody and the December 13 Administrator review remain unchanged. Platform and EventStore have
not been pushed.

## RabbitMQ Package B exact submission proposal prepared — 2026-11-14

The reviewed Package B source is complete. A new [local submission proposal](story-4-17-upstream/package-b-submission-2026-11-14/README.md)
now supplies the exact proposed PR title/body, signed-off commit message, destination,
source diffs and hash manifest for an explicit publication decision. It proposes a new
`fix/rabbitmq-mandatory-returns-4765` branch in the existing `jpiquot/components-contrib`
fork and one PR to `dapr/components-contrib:main`, preserving the unchanged A commit
then adding one B commit. It is **prepared, not approved or submitted**.

Read-only observations at 2026-11-14T17:41:04Z found A/#4767 still OPEN at
`96c3259b7c12a476edd208848153d3cf72a8c4f0`, main still
`440b15349565bb15f7a88636477864e5a9f8cc72`, no discussion comments and six
`action_required` workflows; #4765 remains OPEN. An upstream PR against main currently
includes A+B: eight files, 2786 insertions and 72 deletions. The separately retained
B-only patch remains the reviewed seven-file change (1015 insertions, 10 deletions),
SHA-256 `7d55faea09b30fe31228566601e72e04b2158bc64a65d9d45fb086c16a31e392`.
The proposal discloses the dependency and requires A to be resolved first, followed
by a fresh B rebase. Waiting for A is the alternative; changed bases or text require
a fresh exact proposal and owner decision. A PR targeting the fork's A branch would
not be an upstream submission.

One `run-with-temp` job reconstructed both diffs to reviewed tree
`50f8ef2d3d3a240595d6088917f9d51afe04ec3c` and revalidated the existing 15 check
receipts and 18 negative controls in a private copy. The recomputed summary was
byte-identical. Both private directories were removed. This was source/integrity
verification, with no source change, new tests, broker or Dapr runtime execution.

No branch, commit, fork, PR, comment, issue edit, push or qualification was created
by this preparation slice. Both parent stories remain **in-progress**, technical
qualification **FAIL (20/24)**, five guarantees **REJECTED/open**, selection **null**
and production eligibility **FAIL**. Supported Dapr delivery, EventStore admission,
Builds alignment and a separate full-matrix proposal still gate execution. Kafka
stop rules, packet custody and the December 13 review remain unchanged.

The independent blind review identified ten publication/audit wording gaps, all
resolved within this preparation. The packet now retains its verification procedure
and command/tree outputs, binds workflow records and commit identities, identifies
append-only preservation explicitly, links public immutable check evidence and
SDK source, and requires atomic create-only branch publication. It distinguishes
compiled versus executed integration coverage and explains that A's squash merge
alone may not remove A from the comparison before B is rebased and reapproved.
No source behavior changed and nothing new was deferred.

## RabbitMQ Package B submitted upstream — 2026-11-14

The owner approved the exact A+B publication proposal with **“yes”**. Platform
created `jpiquot/components-contrib:fix/rabbitmq-mandatory-returns-4765` and opened
[upstream PR #4768](https://github.com/dapr/components-contrib/pull/4768), observed
OPEN and non-draft. Its new DCO-signed B commit is
`c6ba13793f181461afb3c74c9300f5876879861f`, sole parent Package A
`96c3259b7c12a476edd208848153d3cf72a8c4f0`, reviewed tree
`50f8ef2d3d3a240595d6088917f9d51afe04ec3c`. The remote raw commit and
incremental diff match exactly, as do the approved PR title/body and identities.
The upstream comparison contains two commits, eight files, 2786 insertions and
72 deletions. The [submission record](story-4-17-upstream/package-b-submission-2026-11-14/SUBMISSION.md)
retains the receipt, preflights, public bundle and exact readbacks.

The GitHub connector's PR creation was denied with an integration 403; after
confirming no PR existed, the authenticated GitHub CLI created the same approved
PR. The branch used an atomic absence lease. All child jobs finished and temporary
workspaces were removed. The original 17-artifact approval packet is unchanged.
No existing issue/PR/comment/label or Package A branch was edited. Platform and
EventStore were not committed or pushed.

Submission is not upstream acceptance or delivery. A/#4767 still precedes B;
any rebase needs a fresh checked diff and owner approval. Both parents remain
**in-progress**, technical qualification **FAIL (20/24)**, five guarantees
**REJECTED/open**, selection **null** and production eligibility **FAIL**.
No new tests, broker, Dapr runtime or qualification ran. Official supported Dapr
delivery, EventStore exact admission, Builds alignment and a separate accepted
full-matrix proposal still gate execution. Kafka stop rules, packet custody and
the December 13 review remain unchanged.

## Dapr 1.19.2 candidate intake — 2026-11-26

This section records the initial intake at EventStore `82c9d21d`. The later
[admission recheck](#1192-hosted-admission-recheck--2026-11-26) records the prepared
profile, committed EventStore Builds pin and released package verification.

Accept EventStore 3.21's D5 handoff for Platform preparation under the
November 23 approval. Hold execution admission. The 1.19.2 lock identifies the
official release, but EventStore's installer and capture entry point refuse that
tuple before installing tools or creating a packet. Supported RabbitMQ publish-path
fixes and Kafka witnesses are still missing. This decision supplies the preparation
handoff for EventStore 8.7 and Parties DW-97. [Platform preparation approval](../../_bmad-output/planning-artifacts/sprint-change-proposal-2026-11-23.md) ·
[EventStore 3.21 intake](https://github.com/Hexalith/Hexalith.EventStore/blob/e2cb52894a208aed81e22b80f57341a77254851d/_bmad-output/implementation-artifacts/spec-3-21-production-dapr-runtime-pin-and-durable-broker-qualification.md#1192-candidate-intake--2026-11-25) ·
[EventStore D5 approval](https://github.com/Hexalith/Hexalith.EventStore/blob/e2cb52894a208aed81e22b80f57341a77254851d/_bmad-output/planning-artifacts/sprint-change-proposal-2026-11-25.md#71-approval-record)

### Prepared input bindings

| Input | Identity |
| --- | --- |
| Platform preparation baseline | `4d5bbd13fea875467a1c4964e07639fec6fc8543`. Its EventStore gitlink is `295b5a6ba584167f21cfef40787477b8814e32da`. The existing manual workflow is candidate-02, SHA-256 `13ebcd5a80b5419d522f268415d911de134fb71e8d8d345e30d6e9b7716007cb`, and guards the older `495dd24943031ec75e2822c6168ada3c8b9fdb82` gitlink and 1.19.1 profile. A distinct frozen dispatch revision is required. |
| EventStore intake source | `82c9d21dc26081a49e453c3c2cd792b3f6b1dbd2`, from the owning checkout's committed main tree. Lock introduced at `e2cb52894a208aed81e22b80f57341a77254851d`. The November 26 Story 8.7 prerequisite review was read from the working copy of `_bmad-output/implementation-artifacts/spec-8-7-server-persistence-and-snapshot-integration.md` in that checkout. It is planning context outside the archived verification subject. |
| Dapr runtime and control plane | `1.19.2`, `dapr/dapr@66efc169ba72dca18ab73394c98381d68cda88f0`. Official Helm chart and app version `1.19.2`, archive SHA-256 `3c0e68d61dccf6dc30bf153cb7bd47b50dbe5f8cb889ec2d72b2ec38fa725efa`. Linux amd64 `daprd` SHA-256 `96d2a0aeaafc8993ed41151e184e2b1c67dc03fc21c9ba561c92e34cb5696596`. |
| Embedded components-contrib | `1.19.2`, `dapr/components-contrib@ab395ab88023febfb824de46d474c6d299e74fb1`. Retained runtime `go.mod` and `daprd` build metadata identify `v1.19.2`, with module checksum `h1:kYC84yK7I7ZiB/ibjBhHuAClsoJAHedqdxTqpKr4s5A=` in the binary and Story 4.5 record. |
| CLI and .NET SDK | CLI `1.19.1`, `dapr/cli@e6263a6e5e6aa63b73ae24ea76a685d074c21d96`, Linux amd64 executable SHA-256 `b651f5fcfe0b261ca6b26058dde31927efc8e17b12267d6743bdbeddca09bafd`. SDK `1.19.1`, `dapr/dotnet-sdk@70499eb50a5d24dd2511263feec23dac14077fc3`, verified in locally cached `Dapr.Client` and `Dapr.Protos` package metadata. The SDK is a Builds input. The Python broker harness exercises Dapr over HTTP. |
| EventStore runtime lock | `deploy/dapr/qualification/runtime-lock-1.19.2.json`, SHA-256 `c6d02b1f73a733a5bae6c23789ea99138579b3c7c797ff80dc738a72c0ec8d21`. The 42-input inventory binds ten release checksum records, the official chart, nine OCI indexes and their Linux amd64/arm64 children, and the scoped broker/Subscription inputs. It identifies RabbitMQ `4.3.6-management`, Kafka `4.3.1` and OpenBao `2.6.2` by digest. Use the exact amd64 children and archives on the proposed worker. This is the intake lock. The explicit 1.19.2 Platform execution profile and its locked tool inventory are due from 3.21. |
| Builds binding | Platform pins Builds `6.8.4` at `a6abb7908ec38dcb3fbd99d69e7ed29ae25794d2`. Its source props select the same runtime/CLI/SDK versions. EventStore intake records the released catalog check. EventStore still pins tool `6.3.1`, whose catalog selects runtime `1.19.1`. The EventStore Builds gitlink is `62876129eaa035e78bd0324419231f07d43a07b8`. |
| Bounded configuration baseline | Reuse the exact prepared [candidate-02 configuration](story-4-17-broker-candidate-02.json), SHA-256 `b8601e3a6d4e8460d039573ca2f7e1728e52aa67e61fc0710d74cab5d072580b`, as the comparison input. RabbitMQ reconnect wait is 1 s, outbound timeout 3000 ms. Kafka consume retry is 200 ms, initial group rebalance delay 100 ms. Schema 1's declared revision `aa921804b5e3fcf698bf333f40ec50c390646692` identifies the configuration's origin. The hosted receipt must separately measure the dispatch SHA and actual configuration bytes. |

The lock's component inputs are `rabbitmq.yaml` (`c5ffe100825ceb25fe10b1b1192dab2e150b9c88b2a3450f612168b4b95d90cf`),
`kafka.yaml` (`1fd1e9b139f40b15c1684be588a65ededfb7c245b8698b61325c14f60ae560e6`)
and `subscriptions.yaml` (`55981fed2d78738ae730a9a1845a5070b415e4fe46b2cc43534357b8306ac971`)
under `deploy/dapr/qualification/`. Offline rendering with the baseline configuration leaves
RabbitMQ's component bytes unchanged and sets Kafka's consume retry to 200 ms, yielding Kafka
component SHA-256 `e8e494157c2f9eaa84ca3bc383872bf1354fde9a7d301901a3069e40466565c6`. The current schema
admits neither a RabbitMQ mandatory-publish knob nor a replacement Kafka pressure fault. If an
admitted remedy changes the component, tuning or fault/instrumentation inputs, freeze and review the
actual replacement bytes and their hashes before requesting execution. [EventStore lock](https://github.com/Hexalith/Hexalith.EventStore/blob/82c9d21dc26081a49e453c3c2cd792b3f6b1dbd2/deploy/dapr/qualification/runtime-lock-1.19.2.json) ·
[Platform 4.5 release identities](../../eng/helm-qualification/dapr-1.19.2.json)

### Hosted attempt and evidence requirements

- Prepare one manual, non-promoting dispatch in `Hexalith/Hexalith.Platform` from an immutable ref at
  the final Platform revision. Bind the clean Platform SHA, workflow hash and pinned actions, clean
  EventStore SHA equal to the gitlink, exact execution profile hash and configuration hash to that
  subject. Before dispatch, verify the source/ref, idle workflow, provider and applicable ruleset
  preflights, including that creating the tag starts no run. The approved attempt is consumed on
  dispatch. Carry forward the 30-minute no-job rule for an unallocated run in the approval request.
  Retry or rerun requires a new decision. Use the previous hosted workflow as the reference for guard
  and evidence controls. [Historical execution proposal](story-4-17-broker-candidate-02-proposal.md)
- Allocate one fresh GitHub-hosted `ubuntu-24.04` job, 40 minutes, `contents: read`. Guard
  `RUNNER_ENVIRONMENT=github-hosted`, Linux/X64, `ImageOS=ubuntu24`, Ubuntu 24.04 x86_64,
  Python 3.11+ and OpenSSL. Record the observed `ImageVersion`, run, job and attempt and the
  allocation they identify. Bind the canonical local Unix Docker socket by device/inode and a
  linux/amd64 daemon by ID, reject external Docker selectors, and recheck custody throughout the
  run. These are worker observations made at allocation. The prepared lane uses disposable Docker
  only. [Existing worker controls](../../.github/workflows/broker-candidate-qualification.yml)
- Run the same 12 scenarios on both `rabbitmq` and `kafka`. The scenarios are
  `crash-redelivery`, `broker-restart`,
  `durable-quarantine`, `failed-diversion`, `retention-expiry`, `stable-id-deduplication`,
  `app-topic-scopes`, `tls-negative`, `missing-secret`, `secret-rotation`,
  `cancellation-backpressure` and `missing-bindings`. Retain all **24** result rows, including
  explicit FAIL for missing observations. Apply the existing producer and independent verifier
  predicates. Require loaded input/identity receipts, actual Dapr request and persisted readback,
  broker diagnostics, exact-ID reconciliation and bounded fault/recovery observations, with
  cleanup and preservation of unrelated resources. [Governing predicates](https://github.com/Hexalith/Hexalith.EventStore/blob/82c9d21dc26081a49e453c3c2cd792b3f6b1dbd2/tools/dapr_broker_qualification.py)
- Retain a sanitized 30-day packet with run/ref/attempt and phase/exit receipts, runtime/tool and
  configuration commitments, rendered/loaded inputs, command timestamps and exits, observations,
  application readback, broker diagnostics, closed manifest, and owned/unrelated before/after
  inventory and cleanup receipts. Keep credentials and private transcripts outside the artifact.
  Retain byte counts and SHA-256 commitments for each hosted verifier's stdout and stderr.
  Retrieve the artifact, match the ZIP SHA-256 to the provider-reported digest and check safe
  extraction. Independently reproduce all three verifier exits and stdout/stderr commitments from
  an isolated archive of the same EventStore SHA using configuration bytes read from the exact
  Platform dispatch revision. Credit cleanup only after verified inventory and integrity.
- Keep separate results for capture, integrity (`--allow-failures`), technical qualification
  and production authority (`--require-production-authority`). Integrity requires exit 0.
  Technical PASS requires all 24 verified PASS, complete observation and verified cleanup.
  The non-promoting authority check requires exit 1, the agreed exact refusal text and empty
  stderr, with eligibility FAIL and selection null. An incomplete or integrity-invalid packet
  earns no vector credit. [Historical result and evidence separation](story-4-17-broker-candidate-02-hosted-attempt-1.md)

### Admission blockers and resumption

Each owner supplies the supported mechanism, provenance or preflight witness before the attempt
is proposed for approval. The complete hosted run must still observe each unchanged pass predicate
on the approved inputs.

| Owner | Required proof before resuming |
| --- | --- |
| EventStore 3.21, execution admission | Deliver a versioned Platform execution profile on an immutable EventStore revision. Bind the intake lock's exact release identities and the complete installer, producer, verifier and execution-source inventory. Prove offline that the new profile and configuration route through install, capture and packet verification with the current integrity, private-material, diagnostic, cleanup and production-refusal checks intact. The allowlist, explicit profile selection, installer, packet schema dispatch and 1.19.1-specific evidence branches all need equivalent 1.19.2 handling. Preserve admission and interpretation of historical locks and packets. |
| EventStore 3.21 with RabbitMQ component maintainers, pressure | **Released NACK backport verified.** [#4748](https://github.com/dapr/components-contrib/pull/4748) at `ac89e0966ca5d9ff4dce4ae2ef0045c33e2660ee` is in the EventStore-verified components 1.19.2 source and makes the confirmation helper return an error for NACK. Supported delivery of [#4767](https://github.com/dapr/components-contrib/pull/4767) must preserve that error through the public publish, retry, reconnect and cancellation path. Require the effective exact-queue `reject-publish` / `max-length: 4` policy and a real Dapr `ErrorInfo` on `qualification.backpressure` with `did not receive confirmation of publishing`, plus bounded cancellation, recovery and zero acknowledged loss. Candidate-02 had three acknowledged IDs missing. Pressure remains open. |
| EventStore 3.21 with RabbitMQ component maintainers, rotation and missing binding | Supply official supported Dapr release provenance for the publish-failure/reconnect remedy ([#4767](https://github.com/dapr/components-contrib/pull/4767)) and correlated mandatory-return remedy ([#4768](https://github.com/dapr/components-contrib/pull/4768), stacked on #4767). The retained 1.19.2 release intake proves only the NACK backport. Require a stale-generation Dapr publish denial with `Exception (403)…ACCESS_REFUSED` through retry/reconnect, and a broker return correlated to the unbound publication before success. Candidate-02's 599 and 204 respectively fail those predicates. For missing binding, retain pre/post physical absence, the positive bound control, allowed effect 1 and the unbound HTTP 400–598 outcome. |
| EventStore 3.21, Kafka pressure | Demonstrate a supported producer-pressure fault with a command-bound Dapr `ErrorInfo` on `qualification.backpressure` carrying `kafka server: The throttling quota has been exceeded`, and exact-ID persisted readback with zero acknowledged loss. The byte-rate fault only throttles and the present verifier requires its command receipt. Admit the replacement receipt and reproduce it through the real Dapr path. Candidate-02's zero loss supplies no attributable rejection. Any guarantee or predicate change goes to the owner for a separate decision. |
| EventStore 3.21, Kafka rotation | Supply a supported completion/discrimination witness for earlier invocations and retries on the same live old publisher, or a separately accepted correlation design. Join the stale publisher process/endpoint and loaded credential generation to the actual Produce connection/request, effective broker principal and applied deny ACL. Bind the response, exact ID and persisted readback, keeping the positive new-generation control and tracking the unproved cold old-generation case. Carry forward the existing Kafka authorization denial and timing requirements. One verified candidate-02 PASS leaves the historical failure unadjudicated. |
| Hexalith.Builds with EventStore 3.21 | Record owner-approved EventStore pin adoption and restore/readback from the exact released catalog/package or immutable Builds source. Bind actual runtime/CLI executable identities and the resolved .NET SDK package IDs, versions and content hashes against the approved tuple. Local source/catalog agreement supplies version verification. EventStore's current manifest still prevents that toolchain claim for the execution subject. |
| Platform 4.17 and execution owner | After 3.21 delivers supported fixes, witnesses and an admitted profile, and Builds readback matches, freeze the actual Platform dispatch revision and clean gitlink, workflow, admitted component/configuration bytes, worker guards and evidence bundle. Present that one-attempt scope for separate execution approval. Re-intake if the supported fixes require a different runtime or component revision. |

Both pressure vectors retain the separate paused-broker synthetic 599 as a cancellation control
within 10 s. This control is distinct from attributable pressure rejection. Preserve the RabbitMQ
5 s and Kafka 12 s pressure-publish timeouts and 10 s recovery/readback window. Both rotations
retain the 5 s stale HTTP timeout, attributable 400–598 denial, controlled restart, exactly one
new-generation effect and zero stale effects in the 3 s observation window. [EventStore remediation evidence contract](https://github.com/Hexalith/Hexalith.EventStore/blob/82c9d21dc26081a49e453c3c2cd792b3f6b1dbd2/docs/implementation/story-3-21-broker-remediation-evidence-contract.md)

Candidate-02 run `43386723091` remains the latest retained result, **20/24 PASS, technical FAIL**,
with integrity verified and cleanup credited. All five historical guarantees remain **REJECTED/open**.
Platform 4.17 and EventStore 3.21 and 8.7 remain **in-progress**. Story 4.5's accepted isolated
Helm record SHA-256 is `a8a65dec91542830255ba2a650716b728e3b797295c1c3cd04b75d236aef8c3a`.
It binds the approved graph and fixture configuration with standalone Placement and in-memory
Scheduler. Before selection or Story 4.22, the Platform 4.9 owner must reconcile that chart result,
the 4.16 envelope and 4.17 broker evidence against the same hosted inventory. Shared control-plane
upgrade and persistent Scheduler evidence remain open. The deployment owner still owes composed
workload, Kubernetes and restore evidence, AD-26 and accepted 5.7/3.19 bindings. The 1.19.2 tuple
is ineligible for protected-actor writes under the current 4.16 capability screen. Target custody
qualification remains pending.
[Story 4.9 handoff](../../_bmad-output/implementation-artifacts/spec-4-9-ratify-the-hosted-runtime-and-identity-event-contracts.md#implementation-notes) ·
[Protected-write recheck](https://github.com/Hexalith/Hexalith.EventStore/blob/82c9d21dc26081a49e453c3c2cd792b3f6b1dbd2/_bmad-output/implementation-artifacts/spec-4-16-append-write-once-conformance-through-enforced-envelope.md#capability-recheck--1192-tuple-2026-11-25)

G5 stays pending, with Parties 8.7 blocked and DW-97 open, until **EventStore Story 8.11**
closes on the exact provider package or
source revision. The final packet covers Server, packaged consumer, Parties parity and rollback.
It requires authenticated approval at the same packet hash from EventStore, Security, Release,
Operations, the Parties maintainer and Test/Vector review at least 24 hours after the last authored
change. Broker selection remains null and production eligibility remains FAIL.
[Historical assessment](story-4-17-broker-candidate-02-hosted-attempt-1.md) ·
[Parties DW-97](https://github.com/Hexalith/Hexalith.Parties/blob/9bb45df43669c7a225aad799fcf088d37d86bcfe/_bmad-output/implementation-artifacts/deferred-work.md#dw-97-complete-story-87-data-protection-extraction) ·
[G5 approval criteria](https://github.com/Hexalith/Hexalith.EventStore/blob/82c9d21dc26081a49e453c3c2cd792b3f6b1dbd2/_bmad-output/planning-artifacts/epics.md#story-811-g5-evidence-and-approval-closure)

### Focused offline verification

- Checked the 42 intake lock inputs, ten archive checksum records, nine OCI indexes and all
  18 Linux child manifests. Compared the chart and six Dapr OCI identities with Platform 4.5.
  Read SHA-256 and embedded metadata from the retained `daprd` binary without starting it.
  Matched the local CLI executable and the cached SDK package metadata to the bound sources.
  Builds 6.8.4 source pins agree. The released catalog observation comes from EventStore's D5 intake.
- In disposable Git archives, the EventStore validator admitted the historical 1.19.1 Platform
  profiles at both the candidate-02 execution revision (94 locked inputs) and the current intake
  revision (96 locked inputs). Checked the configuration hash and component render, exact 24-vector
  inventory, 20/4 results, five historical rejections, three verifier exits and credited cleanup
  in the retained candidate-02 assessments.
- Ran the current EventStore installer and producer against the 1.19.2 intake lock with network
  and process creation trapped. Both exited 1 with `runtime: changed candidates require
  requalification`. Neither created its output directory. The EventStore broker, Platform
  configuration and runtime suites passed 25, 32 and 102 tests respectively. Platform's existing
  hosted workflow passed all 53 offline fixture tests.

Reproduce the lock, configuration and refusal checks from Platform with the adjacent EventStore
Git checkout available.

```bash
run-with-temp bash -s <<'BASH'
set -euo pipefail
config="$PWD/docs/implementation/story-4-17-broker-candidate-02.json"
git -C ../eventstore archive 82c9d21dc26081a49e453c3c2cd792b3f6b1dbd2 -- \
  tools deploy/dapr/qualification | tar -xf - -C "$TMPDIR"
cd "$TMPDIR"
python3 -I -B - "$config" <<'PY'
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy
import socket
import subprocess
import sys
import urllib.request

sys.path.insert(0, str(Path("tools").resolve()))
from dapr_platform_broker_configuration import component_source, load_configuration

component_dir = Path("deploy/dapr/qualification")
lock = component_dir / "runtime-lock-1.19.2.json"
assert sha256(lock.read_bytes()).hexdigest() == "c6d02b1f73a733a5bae6c23789ea99138579b3c7c797ff80dc738a72c0ec8d21"
inputs = json.loads(lock.read_bytes())["inputs"]
assert len(inputs) == 42
for name, expected in inputs.items():
    assert sha256(Path(name).read_bytes()).hexdigest() == expected, name
config_path = sys.argv[1]
data, config = load_configuration(Path(config_path))
assert sha256(data).hexdigest() == "b8601e3a6d4e8460d039573ca2f7e1728e52aa67e61fc0710d74cab5d072580b"
for broker, expected in {
    "rabbitmq": inputs[str(component_dir / "rabbitmq.yaml")],
    "kafka": "e8e494157c2f9eaa84ca3bc383872bf1354fde9a7d301901a3069e40466565c6",
}.items():
    source = (component_dir / (broker + ".yaml")).read_text()
    assert sha256(component_source(source, broker, config).encode()).hexdigest() == expected

def unexpected(*args, **kwargs):
    raise AssertionError("attempted I/O outside offline admission")

socket.socket = subprocess.Popen = urllib.request.urlopen = unexpected
message = "runtime: changed candidates require requalification"
for script, args, output in [
    ("install-dapr-qualification-tools.py", ["--destination", "new-tools"], "new-tools"),
    ("qualify-dapr-brokers.py",
     ["--platform-config", config_path, "--brokers", "rabbitmq,kafka", "--output", "new-packet"],
     "new-packet"),
]:
    path = str(Path("tools") / script)
    sys.argv = [path, "--profile", str(lock), *args]
    result = StringIO()
    with redirect_stdout(result):
        try:
            runpy.run_path(path, run_name="__main__")
        except ValueError as exc:
            assert str(exc) == message
        except SystemExit as exc:
            assert exc.code == 1 and message in result.getvalue()
        else:
            raise AssertionError("unexpected acceptance")
    assert not Path(output).exists()
print("PASS: exact intake inputs, component render and offline refusal before side effects")
PY
BASH
```

## 1.19.2 hosted admission recheck — 2026-11-26

This recheck describes the two-broker comparison profile. The later
[Kafka-only decision](#kafka-only-successor--2026-11-26) governs the successor.

EventStore committed its Builds 6.8.5 adoption at
`3575d76428187dd979cfa9d9d1e145c99709c156`. The published package and local Dapr
executables match the approved comparison tuple. These results apply to that
EventStore revision. For an executable successor, pin its exact EventStore
gitlink, reconcile Platform's separately pinned Builds version with the EventStore
catalog, and repeat the restore, SDK package ID/version/content-hash and executable
checks against the final execution inputs. Measure the loaded toolchain and
image identities on the allocated worker.
[EventStore Builds adoption](https://github.com/Hexalith/Hexalith.EventStore/commit/3575d76428187dd979cfa9d9d1e145c99709c156) ·
[EventStore toolchain and SDK inventory](https://github.com/Hexalith/Hexalith.EventStore/blob/3575d76428187dd979cfa9d9d1e145c99709c156/_bmad-output/implementation-artifacts/spec-3-21-production-dapr-runtime-pin-and-durable-broker-qualification.md#builds-adoption-and-toolchain-readback--2026-11-26)

| Check | Verified result |
| --- | --- |
| EventStore tool manifest and Builds gitlink | Manifest SHA-256 `1e1cc3759efa85ca78ed30b2dea2da9def15445c87e5967869ded2a53a7b091b`. Both the gitlink and the restored tool's `--version` identify Builds `6.8.5+deccbc3bcf4ed687ecf4d556ebe356fe57148777`. |
| Published Builds tool | Restored `Hexalith.Builds.Module.Cli` 6.8.5 from NuGet.org with the committed EventStore manifest and an empty package directory. The nupkg SHA-256 `a1cd19f0e1390011d20712a2731fbd1620db58bf203bf6d978188af2b04f06da` and restored `Hexalith.Builds.Tooling.dll` SHA-256 `421e3755833f5da5aa9cc2140d976f53f532e12c4b54977b53d57e0f93e01a77` match the release publication record. The SHA-256 of `hexalith-package-publication.v1.json` is `58bad3064d7bebbd71080ef93a30def9e8cf2a84123ea15de689383068f219e8`, matching the release API asset digest. [NuGet package](https://www.nuget.org/packages/Hexalith.Builds.Module.Cli/6.8.5) · [Publication record](https://github.com/Hexalith/Hexalith.Builds/releases/download/v6.8.5/hexalith-package-publication.v1.json) · [Release asset metadata](https://api.github.com/repos/Hexalith/Hexalith.Builds/releases/assets/795014434) |
| Embedded catalog | The catalog read from the restored assembly has SHA-256 `14b5c73d1a666966ceb1931255c9b8f5cf6c38995b0a9dee59490c8cb133fb39`, matching the source-generated catalog in EventStore's record. It selects runtime `1.19.2`, CLI `1.19.1` and .NET SDK `1.19.1`. |
| EventStore SDK resolution | A clean Release solution restore from NuGet.org at `3575d764` with the pinned Builds props produced 66 new `project.assets.json` files. All six resolved Dapr SDK packages, including `Dapr.Common` and `Dapr.Protos`, matched the retained package IDs, `1.19.1` versions, archive SHA-256 values and NuGet content hashes. [SDK hash inventory](https://github.com/Hexalith/Hexalith.EventStore/blob/3575d76428187dd979cfa9d9d1e145c99709c156/_bmad-output/implementation-artifacts/spec-3-21-production-dapr-runtime-pin-and-durable-broker-qualification.md#684-comparison-and-baseline-readback) |
| Prepared EventStore profile | Profile SHA-256 `e44e0cc3e67ad6a769d64bd19d325728eb8cf2e695d8f8a503111c0c41579d00`. The installer and producer passed `--validate-only`. The producer reported 64 locked inputs, all 24 vectors, the [original comparison configuration and rendered component hashes](#prepared-input-bindings), and `captureAdmission: blocked`. The live entry point exited `1` with `Dapr 1.19.2 capture admission is blocked` before creating a packet. [Exact EventStore profile](https://github.com/Hexalith/Hexalith.EventStore/blob/3575d76428187dd979cfa9d9d1e145c99709c156/deploy/dapr/qualification/runtime-lock-1.19.2-platform-config-v1.json) |
| Linux amd64 Dapr tools | The profile's installer verified both official archive and executable hashes in disposable storage. The binaries reported CLI `1.19.1` (`b651f5fcfe0b261ca6b26058dde31927efc8e17b12267d6743bdbeddca09bafd`) and runtime `1.19.2` (`96d2a0aeaafc8993ed41151e184e2b1c67dc03fc21c9ba561c92e34cb5696596`). The runtime build metadata identifies Dapr `66efc169ba72dca18ab73394c98381d68cda88f0` and components-contrib `v1.19.2` with checksum `h1:kYC84yK7I7ZiB/ibjBhHuAClsoJAHedqdxTqpKr4s5A=`. |

Reproduce the prepared-profile check from Platform with the adjacent EventStore
checkout available.

```bash
run-with-temp bash -s <<'BASH'
set -euo pipefail
config="$PWD/docs/implementation/story-4-17-broker-candidate-02.json"
git -C ../eventstore archive 3575d76428187dd979cfa9d9d1e145c99709c156 -- \
  tools deploy/dapr/qualification tests/Hexalith.EventStore.IntegrationTests | tar -xf - -C "$TMPDIR"
cd "$TMPDIR"
profile=deploy/dapr/qualification/runtime-lock-1.19.2-platform-config-v1.json
packet="$TMPDIR/packet"
python3 -B tools/install-dapr-qualification-tools.py --profile "$profile" --validate-only
python3 -B tools/qualify-dapr-brokers.py --profile "$profile" --platform-config "$config" --validate-only
status=0
python3 -B tools/qualify-dapr-brokers.py --profile "$profile" --platform-config "$config" \
  --output "$packet" > "$TMPDIR/capture.log" 2>&1 || status=$?
test "$status" = 1
grep -F 'Dapr 1.19.2 capture admission is blocked' "$TMPDIR/capture.log"
test ! -e "$packet"
BASH
```

**Hosted admission remains blocked.** Dapr's current stable runtime is 1.19.2.
The RabbitMQ publish-failure and mandatory-return PRs are open and unmerged, so
pressure, rotation and missing bindings still need supported release delivery.
The deleted-user rotation path must also produce Dapr `ErrorInfo` with
`Exception (403)…ACCESS_REFUSED`. The publish-failure PR documents that reconnect
authentication can return the AMQP client's generic `ErrCredentials` instead,
so release delivery still leaves that exact denial to prove.
[Dapr release](https://github.com/dapr/dapr/releases/tag/v1.19.2) ·
[RabbitMQ publish failures](https://github.com/dapr/components-contrib/pull/4767) ·
[RabbitMQ mandatory returns](https://github.com/dapr/components-contrib/pull/4768) ·
[Deferred work DW-28](../../_bmad-output/implementation-artifacts/deferred-work.md#dw-28-qualify-the-rabbitmq-fixes-in-a-supported-dapr-release)

Kafka pressure still needs an attributable Produce error 89. For Kafka rotation,
prove earlier invocations and detached retries on the same live old publisher
have finished, or demonstrate a supported per-request discriminator. Join the
stale input to the authenticated principal, effective deny ACL and actual Produce
requests. Once those broker dependencies are resolved, EventStore can admit a
capture-enabled profile and Platform can seek approval for one frozen full-matrix
attempt. [Kafka source investigation](https://github.com/Hexalith/Hexalith.EventStore/blob/3575d76428187dd979cfa9d9d1e145c99709c156/docs/implementation/story-3-21-kafka-bounded-investigation.md) ·
[EventStore rotation handoff](https://github.com/Hexalith/Hexalith.EventStore/blob/3575d76428187dd979cfa9d9d1e145c99709c156/_bmad-output/implementation-artifacts/spec-3-21-production-dapr-runtime-pin-and-durable-broker-qualification.md#evidence-required-to-resume)

Candidate-02 remains the latest retained hosted result at **20/24, technical FAIL**.
The artifact digest matched on readback. Replay at the original EventStore revision
with the configuration from the original dispatch reproduced integrity, technical
and authority exits `0/1/1`, byte-identical stdout and empty stderr. All five
historical guarantees remain open, broker selection is null and production
eligibility is FAIL. [Independently verified Candidate-02 result](story-4-17-broker-candidate-02-hosted-attempt-1.md)

## Dapr 1.19.2 Kafka Phase A dispatch preparation — 2026-12-01

**Historical — Phase A attempt 1 consumed.** The inputs and preparation below
describe [run 46678385439](#hosted-attempt-1-observed-result--2026-12-01-run-46678385439).
The [December 1 successor plan](#kafka-phase-a-successor-plan--2026-12-01) governs
further work.

The [manual workflow](../../.github/workflows/broker-candidate-qualification.yml)
(`kafka-phase-a`, non-promoting, `contents: read`, `ubuntu-24.04`, 40-minute timeout)
pins Dapr runtime and embedded components-contrib `1.19.2`, Dapr CLI and .NET SDK
`1.19.1` (`dapr/dotnet-sdk@70499eb50a5d24dd2511263feec23dac14077fc3`), and all 12
Kafka vectors with EventStore `diagnosticVersion: 2`. The intake uses the
owner-approved `A1` dynamic `min.insync.replicas=2` (`NOT_ENOUGH_REPLICAS`)
pressure fault, `B1-lean` dedicated live old-publisher + stock Kafka
`StandardAuthorizerData` `DENY` audit (`/opt/kafka/logs/kafka-authorizer.log` and
hourly segments), and `C1` Builds `v6.12.2` pin alignment.

### Frozen inputs and dispatch handoff

| Binding | Exact identity |
| --- | --- |
| Platform preparation base commit | `895c88296e7ae714af674e2c5f3e86bb968d1cfb` |
| Platform dispatch commit SHA (`platform_revision`) | `78dbcb81ab2643e3d2a3a7006744029eabcefc8b`, tag `qualification/kafka-phase-a/attempt-1-78dbcb81`, run `46678385439` |
| EventStore source & Platform gitlink | `d8f53d92d44596fe1648b54817a291f51ccb5826` (on `Hexalith/Hexalith.EventStore` `origin/main`, declaration SHA-256 `8bff132b15500a47a8d655ca8df668efac6d80ed1e9136ec7bb8710effaf828d`) |
| Hexalith.Builds release, gitlink & tool lock | `v6.12.2` (`9ebef3185051adc0dc0c0393e9c33998f048d712`, `Hexalith.Builds.Module.Cli` `6.12.2` NuGet SHA-512 `contentHash`: `a7Yxs8SY7LCOBVVhXPjRTl3SZAE9SRb8kN3wnG2vc+Z8s6QRF4WGV+8xdvqmFpjByvLzoUGp7DE27kw3VcNAPg==`, catalog blob `bacf3f862fd82ef691a7537eb9fe5a11ec3bdc90`, SHA-256 `e167d8f9783c99d782eb05507f2f88122aa45c54e329c3171619fc0fa9a09550`) |
| Kafka-only profile (`deploy/dapr/qualification/runtime-lock-1.19.2-kafka-only-v1.json`) SHA-256 | `b7d623c28462732159b685663f61c5a815858a41ad0f0201c17be34f15fa7ab0` (`61` locked inputs, `brokers: ["kafka"]`, `12` vectors, `diagnosticVersion: 2`) |
| [Kafka configuration](story-4-17-kafka-phase-a.json) SHA-256 | `f715a06e23a79d43f6819bf65d11a68703a03ea0ca75befcb9b99573d32b7fca` (schema 1; `consumeRetryIntervalMilliseconds: 200`, `group.initial.rebalance.delay.ms: 100`; rendered Kafka component SHA-256 `e8e494157c2f9eaa84ca3bc383872bf1354fde9a7d301901a3069e40466565c6`; origin provenance fields `platformRevision: e1be7961…`, `platformPath: docs/implementation/story-4-17-broker-candidate-02.json` preserved verbatim) |
| [Workflow](../../.github/workflows/broker-candidate-qualification.yml) SHA-256 | `efbd9d844c457644077098c9723ae41635d5ff011d71fbed0e9247869a6f95c3` (pinned `actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1` and `actions/upload-artifact@043fb46d1a93c77aae656e7c1c64a875d1fc6a0a`) |
| Exclusive worker guard | Fresh GitHub-hosted `ubuntu-24.04` VM (`RUNNER_ENVIRONMENT=github-hosted`, `Linux/X64`, `ImageOS=ubuntu24`, `Ubuntu/24.04`, `Linux/x86_64`, Python ≥ 3.11, OpenSSL, `GITHUB_JOB=kafka-phase-a`, `GITHUB_RUN_ATTEMPT=1`, `GITHUB_SHA == inputs.platform_revision`); rejects any pre-existing `DOCKER_HOST`/`DOCKER_CONTEXT`/`DOCKER_TLS_VERIFY`/`DOCKER_CERT_PATH`; binds canonical `/var/run/docker.sock` (`st_dev`/`st_ino`) and local `linux/amd64` daemon ID into exclusive `$RUNNER_TEMP/platform-kafka-phase-a/worker.json` (`open('x')`, `workerId=<RUN_ID>-kafka-phase-a-1`) |

### Offline verification results — 2026-12-01

- `actionlint -no-color .github/workflows/broker-candidate-qualification.yml` — **PASS** (`0` findings); EventStore's `.github/workflows/dapr-broker-qualification.yml` — **PASS** (`0` findings).
- `npm run test:source-release` (`node --test tests/source-release/*.test.mjs`) — **97/97 PASS** (including all `64/64` `broker-candidate-workflow.test.mjs` controls proving that wrong `inputs.platform_revision`, `GITHUB_RUN_ATTEMPT != 1`, wrong `PROFILE_SHA256`, wrong `CONFIGURATION_SHA256`, wrong EventStore gitlink/revision, wrong Dapr runtime/components `1.19.2`, wrong CLI/SDK `1.19.1` or SDK commit, extra broker scope, wrong `diagnosticVersion`, or missing scenario all fail in `sources` before installer, worker allocation, or broker startup).
- Isolated `git archive` of EventStore `d8f53d92d44596fe1648b54817a291f51ccb5826` with Platform's `docs/implementation/story-4-17-kafka-phase-a.json`:
  - `tools/install-dapr-qualification-tools.py --profile deploy/dapr/qualification/runtime-lock-1.19.2-kafka-only-v1.json --validate-only` — **PASS** (`profileSha256: b7d623c2…`, `daprdSha256: 96d2a0ae…`, `cliSha256: b651f5fc…`).
  - `tools/qualify-dapr-brokers.py --profile deploy/dapr/qualification/runtime-lock-1.19.2-kafka-only-v1.json --platform-config docs/implementation/story-4-17-kafka-phase-a.json --brokers kafka --validate-only` — **PASS** (`61` locked inputs, `12` vectors, `brokers: ["kafka"]`, `diagnosticVersion: 2`, rendered Kafka component SHA-256 `e8e49415…`).
  - Exact workflow `owner-admission` block with socket/subprocess/HTTP trapped — **PASS** on valid inputs; **FAIL closed** before broker startup on mutated `PROFILE_SHA256`, mutated `CONFIGURATION_SHA256`, and added `rabbitmq` config key.
  - EventStore offline unit suites at `d8f53d92d`: `test_dapr_broker_execution_profile.py` (**6/6 PASS**), `test_dapr_broker_qualification.py` (**25/25 PASS**), `test_dapr_kafka_only_qualification.py` (**14/15 pass**; all 1.19.2 Kafka-only tests pass, with only the 2 historical 1.19.1 lock subtests failing on the pre-existing DW-714 `DevelopmentRouteCatalogTransport.cs` archive omission noted in EventStore `spec-3-21`); `test_builds_pin_alignment.py --verify-repo` in `/home/administrator/projects/hexalith/eventstore` — **PASS** (`exit 0`).
- Platform pin and derived-lock verification:
  - Regenerated `eng/builds-tool.lock.json` with `python3 -B eng/builds_tool_lock.py --archive ~/.nuget/packages/hexalith.builds.module.cli/6.12.2/hexalith.builds.module.cli.6.12.2.nupkg` (`dotnet nuget verify --all` and `nuget.org` `packageHash` matched).
  - Regenerated `eng/current-tuple-source.json` with `python3 -B eng/prepare_tuple_sources.py binding --source <prepared-tree>` (EventStore `sourceRevision` updated to `d8f53d92d…`, `declarationSha256` unchanged `8bff132b…`, `packageProvenanceSha256` unchanged `38c32819…`).
  - Verified in a disposable detached worktree with a clean aligned commit: `python3 -B eng/owner_packages_lock.py --check` (**PASS**, all `24` owner packages and `release_declarations.py --check` current for Builds `v6.12.2`), `python3 -B eng/verify-platform-pins.py` (**PASS**), and `python3 -B eng/run_tuple_ci.py --audit-only --suite current` (**PASS**, exit `0`).
  - Platform unit tests (`test_builds_tool_lock.py` **8/8**, `test_current_tuple_source.py` **17/17**, `test_owner_packages_lock.py` **11/11**, `test_verify_platform_pins.py` **19/19**) all **PASS**; `test_builds_tuple.py` reports 1 expected failure solely while `HEAD` still points to `v6.12.1` prior to committing the `v6.12.2` bump.
  - Dapr `1.19.2` Helm chart hash, `dapr/dapr` and `dapr/components-contrib` revisions, 6 OCI index digests, and 6 `linux/amd64` child digests match [Platform Story 4.5 lock](../../eng/helm-qualification/dapr-1.19.2.json) 100%.

### Hosted attempt 1 observed result — 2026-12-01 (Run `46678385439`)

The owner authorized committing only the 12 aligned Story 4.17 / Builds `v6.12.2` / EventStore `d8f53d92d` files on dedicated branch `qualification/kafka-phase-a-dapr-1-19-2`, creating immutable tag `qualification/kafka-phase-a/attempt-1-78dbcb81`, and running the single hosted Dapr `1.19.2` Kafka Phase A attempt. The single approved attempt is now **consumed** (no retry or rerun without a new decision).

| Receipt | Verified value |
| --- | --- |
| Workflow run & job | [Run `46678385439`](https://github.com/Hexalith/Hexalith.Platform/actions/runs/46678385439), job `kafka-phase-a` (`142752562584`), attempt `1`, duration `5m10s` |
| Dispatch ref & commit | Tag `qualification/kafka-phase-a/attempt-1-78dbcb81` (and branch `qualification/kafka-phase-a-dapr-1-19-2`) at `78dbcb81ab2643e3d2a3a7006744029eabcefc8b` (zero side-effect runs on push/tag) |
| Bound EventStore, profile & config | EventStore `d8f53d92d44596fe1648b54817a291f51ccb5826`, profile `b7d623c28462732159b685663f61c5a815858a41ad0f0201c17be34f15fa7ab0`, config `f715a06e23a79d43f6819bf65d11a68703a03ea0ca75befcb9b99573d32b7fca`, workflow `efbd9d844c457644077098c9723ae41635d5ff011d71fbed0e9247869a6f95c3` |
| Worker allocation | Exclusive GitHub-hosted `ubuntu-24.04` VM (`workerId: 46678385439-kafka-phase-a-1`, `endpoint: unix:///run/docker.sock`, `socketIdentity: [29, 1047]`, `daemonId: 72ca0c03-076f-4de6-ac00-c2b8de456479`, Python `3.12.3`) |
| Artifact & digest | `platform-kafka-phase-a-46678385439-1` (ID `15504377499`, `770,185` B, `337` entries, safe extract verified); ZIP SHA-256 `957c934efe4688413c46e6be7f44e78da1c68370f2da9b7d1ff06f4886362a58` matches GitHub provider digest |
| Integrity, cleanup & authority | Integrity **PASS** (exit `0`, stdout SHA-256 `d3271ceb2543f2cf8d8b60c8574f79934bea3474c2871f3bdb9e3b9521b40a45`, empty stderr); cleanup **COMPLETE & CREDITED** (`complete: true`, `errors: []`, `ownedResourcesRemaining: []`, `privateMaterialRemoved: true`, `unrelatedContainersUnchanged: true`); authority **EXPECTED REJECTION** (exit `1`, stdout SHA-256 `a03a64c636f11983070c15c80f8e47c6ca725f5559cdd659b3ab41b389801163`, empty stderr) |
| Independent local replay | Isolated `git archive` of EventStore `d8f53d92d44596fe1648b54817a291f51ccb5826` + config from `78dbcb81` reproduced `integrity`/`technical`/`authority` exits `0/1/1`, byte-identical stdout SHA-256s (`d3271ceb…`, `a662ccf4…`, `a03a64c6…`), and empty stderr |
| Technical qualification | **FAIL — 10/12 PASS, 2/12 FAIL** (`kafka/cancellation-backpressure`, `kafka/secret-rotation`); `productionEligibility: FAIL`, `selectedBroker: null`, both parent stories remain **`in-progress`** |

- **10/12 PASS:** `app-topic-scopes`, `broker-restart`, `crash-redelivery`, `durable-quarantine`, `failed-diversion`, `missing-bindings`, `missing-secret`, `retention-expiry`, `stable-id-deduplication`, `tls-negative`.
- **Root cause 1 — `kafka/secret-rotation` (real broker denial observed; verifier regex casing mismatch):** Live `old_publisher` (PID `24298`, port `50129`) passed pre-rotation (`HTTP 204`, `0.0115s < 2.5s`, `1` effect), new-generation positive control passed (`HTTP 204`, `1` effect), stale publish returned `HTTP 500` in `0.408s` with exact `google.rpc.ErrorInfo` (`kafka server: The client is not authorized to access this topic`), `staleEffects: 0`, and `kafka-authorizer.log` captured 3 complete untruncated `StandardAuthorizerData` `DENY` audit lines (`INFO Principal = User:CN=client is Denied operation = WRITE from host = 172.17.0.1 on resource = Topic:LITERAL:qualification.events for request = Produce ... (kafka.authorizer.logger)`). EventStore's `KAFKA_B1_DENY_AUDIT_PATTERN` expected Title-Case `Operation = Write` instead of Kafka `4.3.1`'s actual `operation = WRITE`, setting `brokerAuditDenyMatched: false`.
- **Root cause 2 — `kafka/cancellation-backpressure` (real Dapr `pubsub.kafka` `acks` durability finding):** `kafka-configs.sh --alter --add-config min.insync.replicas=2` succeeded and `--describe --all` confirmed `DYNAMIC_TOPIC_CONFIG:min.insync.replicas=2` was active on `qualification.backpressure`, yet all 3 fault-window publishes returned `HTTP 204` in ~`4.8 ms` (`negativeConfirmRejected: false`; `acknowledgedLoss: 0`; cancellation control passed in `1.00s`). Kafka only enforces `min.insync.replicas` when producers send `acks=all` (`-1`), showing that Dapr `1.19.2`'s `pubsub.kafka` component did not send `acks=all` under the tested `kafka.yaml` configuration. EventStore 3.21 owns investigating explicit `acks=all` configuration (or Dapr `pubsub.kafka` `RequiredAcks` support) and fixing the `operation = WRITE` audit regex in a successor EventStore revision before requesting any new hosted attempt.

### Hosted attempt 2 preparation (Option A, `v2`, `diagnosticVersion: 3`) — 2026-12-01

EventStore PR #414 (`d118c1f86b53b1bc723fcecb7107335b993f5951`) resolved both Attempt 1 failures under owner-approved **Option A** without changing the approved `NOT_ENOUGH_REPLICAS` error predicate or historical locks:
- Primary-source inspection proved Dapr `components-contrib@ab395ab88023febfb824de46d474c6d299e74fb1` already defaults to `sarama.WaitForAll` (`acks=-1`), while Apache Kafka `4.3.1` (`Partition.scala:241-248,1230-1238`) clamps `effectiveMinIsr` to `min(min.insync.replicas, remoteReplicasMap.size + 1) = 1` on any single-broker `RF=1` topic.
- `deploy/dapr/qualification/runtime-lock-1.19.2-kafka-only-v2.json` (`profileId: "kafka-only-1.19.2-v2"`, `diagnosticVersion: 3`, SHA-256 `36c4c5b157e7931cba494ad2bf9b36b4b5a2ef2210d495aa58c1a435959c4265`) upgrades the disposable Phase A Kafka fixture to a 2-broker KRaft cluster on an owned Docker network (`--replica-assignment 1:2` on `qualification.backpressure`, follower stop/ISR shrink `2 -> 1` + `min.insync.replicas=2` + verified follower restart/ISR recovery/network cleanup) and fixes `StandardAuthorizerData` audit matching to exact `operation = WRITE` while keeping executed `v1` (`b7d623c2…`) byte-identical.

| Binding (Attempt 2 preparation) | Exact identity |
| --- | --- |
| EventStore source & Platform gitlink | `d118c1f86b53b1bc723fcecb7107335b993f5951` (on `Hexalith/Hexalith.EventStore` `origin/main`, declaration SHA-256 `8bff132b15500a47a8d655ca8df668efac6d80ed1e9136ec7bb8710effaf828d`) |
| Kafka-only `v2` profile (`runtime-lock-1.19.2-kafka-only-v2.json`) SHA-256 | `36c4c5b157e7931cba494ad2bf9b36b4b5a2ef2210d495aa58c1a435959c4265` (`61` locked inputs, `brokers: ["kafka"]`, `12` vectors, `diagnosticVersion: 3`) |
| [Kafka configuration](story-4-17-kafka-phase-a.json) SHA-256 | `f715a06e23a79d43f6819bf65d11a68703a03ea0ca75befcb9b99573d32b7fca` (unchanged) |
| [Workflow](../../.github/workflows/broker-candidate-qualification.yml) SHA-256 | `e52c6829aa3304d89031d472cf6fcc89daa6be93d91565ef3821f1863b1e942e` |

Offline verification passed (`actionlint` 0 findings; `tests/source-release/broker-candidate-workflow.test.mjs` **65/65 PASS**; isolated `git archive` `d118c1f8…` `install-dapr-qualification-tools.py --validate-only`, `qualify-dapr-brokers.py --validate-only`, and exact `owner-admission` block **PASS**; `eng/test_current_tuple_source.py` **17/17 PASS**).

### Hosted attempt 2 observed result — 2026-12-01 (Run `46700491285`, **12/12 PASS**)

The owner authorized creating immutable tag `qualification/kafka-phase-a/attempt-2-f61055a6` at `f61055a69cdbfa49bd6653d873256c7b22de1bca` and dispatching the single Hosted Attempt 2 run. The attempt completed with **12/12 Kafka vectors independently verified PASS** and exact local replay parity:

| Receipt | Verified value |
| --- | --- |
| Workflow run & job | [Run `46700491285`](https://github.com/Hexalith/Hexalith.Platform/actions/runs/46700491285), job `kafka-phase-a` (`142832335572`), attempt `1`, duration `5m11s`, `conclusion: success` |
| Dispatch ref & commit | Tag `qualification/kafka-phase-a/attempt-2-f61055a6` at `f61055a69cdbfa49bd6653d873256c7b22de1bca` (zero tag-triggered side-effect runs) |
| Bound EventStore, profile & config | EventStore `d118c1f86b53b1bc723fcecb7107335b993f5951`, profile `runtime-lock-1.19.2-kafka-only-v2.json` (`36c4c5b157e7931cba494ad2bf9b36b4b5a2ef2210d495aa58c1a435959c4265`, `diagnosticVersion: 3`), config `f715a06e23a79d43f6819bf65d11a68703a03ea0ca75befcb9b99573d32b7fca`, workflow `e52c6829aa3304d89031d472cf6fcc89daa6be93d91565ef3821f1863b1e942e` |
| Worker allocation | Exclusive GitHub-hosted `ubuntu-24.04` VM (`workerId: 46700491285-kafka-phase-a-1`, `endpoint: unix:///run/docker.sock`, `socketIdentity: [28, 1499]`, `daemonId: 7bca11c5-e6dc-4432-9e79-f33dc5ca379b`, Python `3.12.3`) |
| Artifact & digest | `platform-kafka-phase-a-46700491285-1` (ID `15515797311`, `852,755` B, `338` entries, safe extract verified); ZIP SHA-256 `a493bb4c1b1363b4ce6d1ca6fc200552ebb6ace656584db5fc9c822b9e6d29f8` matches GitHub provider digest |
| Integrity, technical, cleanup & authority | Integrity **PASS** (exit `0`, stdout SHA-256 `e618bbfc7071fb917f28dc34ac2e004ac8ad4571c2e8d4114766ee894799c2de`, empty stderr); Technical **PASS — 12/12** (exit `0`, `failedScenarios: []`, stdout SHA-256 `e618bbfc7071fb917f28dc34ac2e004ac8ad4571c2e8d4114766ee894799c2de`, empty stderr); Cleanup **COMPLETE & CREDITED** (`complete: true`, `errors: []`, `ownedResourcesRemaining: []`, `privateMaterialRemoved: true`, `unrelatedContainersUnchanged: true`); Authority **EXPECTED REJECTION** (exit `1`, stdout SHA-256 `a03a64c636f11983070c15c80f8e47c6ca725f5559cdd659b3ab41b389801163`, empty stderr) |
| Independent local replay | Isolated `git archive` of EventStore `d118c1f86b53b1bc723fcecb7107335b993f5951` + Platform `f61055a6` config reproduced `integrity`/`technical`/`authority` exits `0/0/1`, byte-identical stdout SHA-256s (`e618bbfc…`, `e618bbfc…`, `a03a64c6…`), and empty stderr |
| Non-authorizing boundary | `productionEligibility: FAIL`, `selectedBroker: null`, Candidate-02 remains `20/24` FAIL, RabbitMQ remains deferred (DW-28), and both **Platform Story 4.17** and **EventStore Story 3.21** remain **`in-progress`** pending Phase B staging/Kubernetes rehearsal, adopted AD-26 PR/CI/maintainer merge, Story 4.16 Path C1 proof, Story 7.22 restore posture, and Story 5.7/3.19 handoffs |

- **`kafka/cancellation-backpressure` — PASS:** `2` pre-fault + `2` post-fault `HTTP 204` controls (`acknowledgedLoss: 0`), `3/3` fault-window publishes rejected `HTTP 500` with exact `NOT_ENOUGH_REPLICAS` (`rejectedPersistedEffects: 0`, `negativeConfirmRejected: true`), all 8 `pressureFaultObservation` receipts verified (follower stop, ISR `2 -> 1`, follower restart, ISR `1 -> 1,2`), and paused-broker `599` cancellation in `1.002s <= 10s`.
- **`kafka/secret-rotation` — PASS:** Pre-rotation `204`/`1` effect, new-generation `204`/`1` effect, stale publish `500`/`0` effects, `oldGenerationDenied: true`, `brokerAuditDenyMatched: true` (`authorizer-log-file`, exact `operation = WRITE`).
- **All 10 other Kafka vectors — PASS:** `app-topic-scopes`, `broker-restart`, `crash-redelivery`, `durable-quarantine`, `failed-diversion`, `missing-bindings`, `missing-secret`, `retention-expiry`, `stable-id-deduplication`, `tls-negative`.
- **Phase A technical gate satisfied:** Ready to proceed to **Phase B staging/Kubernetes rehearsal** binding the exact same immutable Dapr `1.19.2` / Kafka `4.3.1` / Builds `v6.12.2` inputs.

### Historical dispatch authorization — Phase A attempt 1 consumed

The original handoff scoped publication to the aligned Story 4.17 / Builds
`v6.12.2` / EventStore `d8f53d92d` files, excluding the unrelated Story 4.3 edits.
It called for an immutable tag from the scoped commit after checking provider
health, rulesets, tag availability and workflow state, then a single manual
`broker-candidate-qualification.yml` dispatch with `platform_revision` set to the
tagged SHA. The binding included the exact EventStore, profile, configuration and
workflow identities and exclusive worker guard above. It allowed
`GITHUB_RUN_ATTEMPT=1` with a 30-minute no-job limit. The approved dispatch used
tag `qualification/kafka-phase-a/attempt-1-78dbcb81` and consumed the authorization.
The [observed receipt](#hosted-attempt-1-observed-result--2026-12-01-run-46678385439)
records the result. A retry or rerun requires a fresh decision.

The original intake treated CiCd's then-current Builds pin and the sibling
EventStore worktree edits, including the historical 1.19.1 archive restoration,
as adjacent work. The hosted dispatch used committed EventStore `d8f53d92d`.

## Kafka Phase A successor plan — 2026-12-01

Platform 4.17 and EventStore 3.21 carry forward the two failed vectors under the
approved December 1 `diagnosticVersion: 2` A1/B1-lean/C1 criteria. The November 26
error 89 approach is historical. [Approved EventStore admission](https://github.com/Hexalith/Hexalith.EventStore/blob/d8f53d92d44596fe1648b54817a291f51ccb5826/_bmad-output/planning-artifacts/sprint-change-proposal-2026-12-01-story-3-21-kafka-phase-a-admission.md)

| Failed vector | EventStore 3.21 successor work and acceptance |
| --- | --- |
| `kafka/cancellation-backpressure` | Establish supported Dapr Kafka producer configuration or component support that actually uses `acks=all`. Prove the approved A1 `NOT_ENOUGH_REPLICAS` (error 19) rejection through the real Dapr Produce path with `min.insync.replicas=2` active during the fault window. Preserve the verifier's fault-window predicates, bounded cancellation, pre- and post-fault positive controls, exact-ID readback, zero rejected effects and zero acknowledged loss. |
| `kafka/secret-rotation` | Correct the narrowly scoped audit matcher used by the producer and independent verifier for Kafka 4.3.1's genuine `operation = WRITE` DENY form. Test retained positive and negative audit fixtures. Preserve the live old-publisher identity, exact Dapr denial, principal/topic/Produce correlation, zero stale effects and new-generation positive control. |

EventStore versions the amended Kafka-only execution profile, lock, producer and
verifier inputs. Platform 4.17 freezes the exact EventStore and Platform
revisions, workflow, supported runtime and embedded components, configuration,
Builds/SDK readback and worker guard. The two owners verify installer and
producer admission and independent verifier checks offline before requesting
fresh one-attempt authorization. A newly authorized run must pass all 12 Kafka
vectors in one independently verified packet before Phase B. Preserve separate
integrity, technical, cleanup and authority outcomes.

Platform Story 4.17 and EventStore Story 3.21 remain in progress. The recorded
selection is `null` and production eligibility is `FAIL`. Candidate-02 retains
its historical 20/24 technical failure and RabbitMQ remains deferred under DW-28.
Phase B and AD-26/3.19 acceptance still govern selection and the staging handoff.

## Kafka-only successor — 2026-11-26

This section records the November 26 scope and witnesses considered at the
time. The [December 1 successor plan](#kafka-phase-a-successor-plan--2026-12-01)
uses the owner-approved A1 and B1-lean predicates.

The owner approved Kafka as the sole broker in scope for the next qualification.
The candidate must pass all 12 Kafka scenarios from the existing inventory.
The runtime and component provenance, broker-derived errors, time bounds,
exact-ID persisted readback, independent verification and cleanup controls apply
to the Kafka successor. RabbitMQ remains open under DW-28 and needs separate
qualification before it can enter a hosted candidate. Candidate-02's 24-vector
record retains its 20/24 technical FAIL. [Approved change](../../_bmad-output/planning-artifacts/sprint-change-proposal-2026-11-26-kafka-only.md) ·
[RabbitMQ deferred work](../../_bmad-output/implementation-artifacts/deferred-work.md#dw-28-qualify-the-rabbitmq-fixes-in-a-supported-dapr-release)

| Remaining requirement | What qualifies |
| --- | --- |
| Kafka backpressure, historical approach | The earlier plan sought an attributable Produce error 89 on `qualification.backpressure` with zero acknowledged loss and bounded cancellation and recovery. The retained byte-rate quota throttled Produce without yielding that rejection. |
| Kafka credential rotation | Completion of earlier work, including detached retries, on the same live old publisher or an accepted per-request discriminator. Join the stale publish and persisted readback to the actual Produce request, authenticated principal and effective deny ACL. Keep the positive new-generation control. |
| Capture profile and dispatch | EventStore must version an exact Kafka-only profile whose installer, producer and verifier agree on broker `kafka` and all 12 Kafka vectors. Reject absent vectors and extra brokers. The existing two-broker comparison profile requires both brokers and refuses live capture. Bind the exact supported inputs and qualify the new profile offline before requesting one hosted attempt. |
| Hosted broker selection | Under adopted EventStore AD-26, hand the verified 12/12 Kafka pass and matching staging broker proof to Story 4.9. Bind them to Story 4.16's staging Dapr envelope and Story 4.5's Dapr candidate lock. Selection stays null until EventStore 3.19 accepts and publishes the matching canonical profile through exact-subject PR/release review with passing qualification CI and explicit maintainer approval. |
| Production eligibility | The later promotion gate requires the accepted canonical profile, exact production binding, release-available subjects, exact-release staging evidence and applicable EventStore qualification proofs, including recovery and append protection, with authenticated maintainer PR/release approval. Eligibility stays FAIL while any prerequisite is missing. |

### Pre-ratification candidate inputs and AD-26 reconciliation — 2026-11-29

Before Story 4.9 ratifies `ProductionProfileV2`, Story 4.17 consumes immutable, non-authorizing candidate inputs (breaking the former 4.9 ↔ 4.16 ↔ 4.17 cycle):

| Phase | Exact candidate inputs | Supplier |
| --- | --- | --- |
| Phase A (disposable 12-vector Kafka run) | Versioned Kafka-only execution profile & runtime lock (`deploy/dapr/qualification/<kafka-profile>.json`), Kafka fix provenance, independent verifier; hash-bound candidate configuration JSON & frozen dispatch revision; reconciled Builds CLI/SDK readback; Dapr runtime/embedded-component parity with `eng/helm-qualification/dapr-1.19.2.json` | EventStore 3.21; Platform 4.17; Hexalith.Builds; Platform 4.5 |
| Phase B (staging broker qualification) | Verified Phase A 12/12 Kafka packet; Story 4.16 staging Dapr envelope evidence (bound to Story 4.5's candidate lock); Stories 4.14–4.15 staging foundation; declaration-derived Subscription renderer | Platform 4.17 + EventStore 3.21; Platform 4.16; Platform 4.14–4.15; Platform Composition |

Story 4.9 reconciles the exact observed Dapr and Kafka constituent digests into the profile accepted by EventStore 3.19. Story 4.22 verifies the accepted profile and the evidence-validated server package before staging. Identity drift invalidates affected evidence. Story 6.14 verifies the separate production prerequisites before rollout. The current course correction supersedes the earlier approval sequence. [AD-26 course correction](../../_bmad-output/planning-artifacts/sprint-change-proposal-2026-11-29-ad26-staging-and-promotion.md) · [Historical AD-26 review index](../contracts/ad26-preparation/review-index.json)
