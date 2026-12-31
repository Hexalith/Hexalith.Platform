# EXT-SECRETS-BASE-1 submission for Agents

**Uncommitted · 2026-12-31 · Draft only.** The [scope return](../../_bmad-output/initiative-platform/tickets/epic-enroll-the-agents-host-composition-ext-host-1/EXT-SECRETS-BASE-1-owner-response-2026-12-27.md) records the 2026-12-27 decision. No full acceptance, installation or execution authority follows.

| Field | Proposed value and supporting evidence |
| --- | --- |
| Owner | Platform Maintainer |
| Repository | Hexalith.Platform |
| RequiredArtifact | Dapr-backed OpenBao 2.6.2, operational envelope and replay profile, retained tenant digests, separate system observation and SoloOperatorV1 manifest keys, authenticated opaque Provider observations. See [adapter](../../src/Hexalith.Platform.Secrets.Runtime/OperationalSecrets.cs) and [observer composition](../../src/Hexalith.Platform.Agents.Host/OperationalSecretsComposition.cs). |
| TargetVersionOrCommit | **TBD**. Platform Maintainer must nominate the immutable adapter, verifier revision and Release bundle with compatible installed authorities. The [comparison procedure](README.md#check-the-plan-offline) supplies local evidence only. |
| TargetIntegrationDate | **TBD**. Platform Maintainer must reconcile dated inventory/HMAC, OpenBao, cluster access, service, verifier and Agents interoperability windows through delivery of reviewable evidence. |
| CompatibilityContractAndVerificationCommand | Agents AD-9/14/16/17/21/22/29/30, [131 cases](synthetic/cases.json). From the clean Platform root run `dotnet /opt/hexalith/secrets-v1/SecretsVerifier.dll installed` only after registration. [Invocation and input contract](README.md#installed-invocation-for-a-later-owner-run). **TBD** for independent installed pins, compatible challenged services, owners' signed observations and Agents-confirmed wire vectors. |
| RequiredEvidenceLevel | Live installed Level 4 for availability. Consuming Level 5 remains separate. |
| AcceptedStatus | **Uncommitted**. Platform Maintainer must explicitly accept all nine fields in the Agents register with date and source. Reaccept after owner, artifact, target, behavior, command or evidence-level changes. |
| ConsumingStories | Agents 5.26, prospective 5.27, 5.5, 5.6 including installed proof for 5.25, 5.7, 5.8, 6.1, 6.3, 6.4, 7.3, 8.4 and RQ-R0/R1a/R1b with all additional gates. |

The [owner form](../../docs/implementation/story-5-4-coupled-delivery-2026-10-25/owner-decisions.json) still has six open operational references. Platform inventory/HMAC owes the current accepted profile and strict timestamp compatibility. OpenBao and cluster owners owe metadata-only identity provenance and effective workload grant evidence. Operational service and key owners owe fresh readiness, rotation and revocation evidence. Separate intended pins from subsequent installed observations.

Preserve the [execution and consumer boundaries](../../_bmad-output/initiative-platform/tickets/epic-enroll-the-agents-host-composition-ext-host-1/operational-control-plane.md#commitment-and-execution) and historical write-coverage gap. No joint procedure, maintenance, recovery, release decision, register edit or legacy qualification change. Host, Secrets and Parties identity remain Uncommitted. No 5.27 split or 5.26 run.
