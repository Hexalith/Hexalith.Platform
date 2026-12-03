# EXT-HOST-1 — Agents platform host composition

The expanded owner artifact is Committed at immutable Platform target `abbec4093715c1db854433119b32d4e16df20d08` with the Full command pinned in the Agents external dependency register. That accepted target predates this checkout's later changes. The register's exact-target Full command still exits at the closed gate. A successful build of the default empty scaffold does not prove Agents composition or Levels 4/5 qualification. Earlier Uncommitted statements in dated source evidence describe historical state.

The complete requirement is H1–H4: Platform-owned Agents DomainService/UI composition with accepted EventStore, Parties, Conversations, Tenants, Provider/Safety, Workflow, custody, identity and health/telemetry; a replicated durable security-audit spool and private exact-target replay/recorder/worker credentials; real payload protection and persisted FR-34 startup/every-readiness attestation; migration/fences/guard protocols, all-or-none manifest destruction, v21/v23 compromise/dispatch/reserve/activation/completion and restore qualification. The target, date and command are accepted; installed bindings and passing qualification remain required. Local signing fixtures do not supply S3/S4 or these host protocols.

## Platform-owned host wrappers and composition

When `Platform:Agents:Enabled=true` is configured with a validated deployment profile, `AgentsHostComposition` composes the Platform-owned thin host wrappers alongside the sibling owner services without introducing module-owned `Hexalith.Agents.{AppHost,Aspire,ServiceDefaults}` projects:

- **`src/Hexalith.Platform.Agents.Host/`** (opt-in, excluded from `Hexalith.Platform.slnx`): Thin Platform DomainService host wrapping `Hexalith.Agents.Server` and `Hexalith.Agents.EventStore`. Binds exact installed-target availability (`PlatformAgentDependencyAvailability`), current authority ports (`ICurrentTenantAuthoritySource`, `ICurrentHumanActorSource`, `ICurrentApproverEvidenceSource`, `IAgentInteractionAuditAuthority`), AD-30 HMAC/timing admission (`IAgentTrustedCommandAdmission`) with reserved-`system` replay registration prior to command construction, the EventStore Gateway proof-reader bridge (`IAgentsTrustedCommandProofReader` + `AddAgentsEventStore`), private stream-scoped registrar/spool/drain-worker capabilities (`AddInstalledAgentsOwningProcess` / `AddPlatformAgentsPrivateCapabilities`), opt-in Workflow registration (`AddAgentsInteractionWorkflow`, gated fail-closed on `OD-DAPR-SECURITY-1`), FR-34 readiness attestation, and startup bundle verification.
- **`src/Hexalith.Platform.Agents.UiHost/`** (opt-in, excluded from `Hexalith.Platform.slnx`): Runnable ASP.NET Core Blazor FrontComposer UI host referencing `Hexalith.FrontComposer.Shell` and `Hexalith.Agents.UI`, registering `AgentsFrontComposerRegistration`, all five fail-closed `Agents.*` authorization policies (`Agents.Administrator`, `Agents.PlatformOperator`, `Agents.Approver`, `Agents.Operator`, `Agents.AuditOperator`), and gateway bindings.
- **`AgentsHostComposition` & `AgentsBundleImmutabilityVerifier`**: Wires Dapr mTLS control plane (Sentry, placement, scheduler), pinned Redis, per-receiver deny-default ACL policies, declarative subscriptions (`Dapr__DeclarativeSubscriptions=true`), EventStore domain-service registrations, EventStore caller-authority enrollment (`Authentication__QueryAuthority__RequiredQueries__agent-interaction__0..8`) and workload assertion settings (`Authentication__QueryAuthority__GatewayWorkloadId`, `Authentication__DaprInternal__Audience`, `Authentication__Workload__Audience`, `Authentication__Workload__AllowedCallers__0`, `Authentication__WorkloadIssuer__*`, `EventStore__DomainService__AppId`) across both Development and accepted-launch topologies without fake credentials, and service endpoint/provider/safety/protection bindings. Preserves Production `SelfContainedStaticElfV1` in `AcceptedLaunchArtifactLease` untouched while providing digest-pinned .NET bundle verification (`AgentsDotNetBundleSha256V1`) for composed hosts.

## Verification modes

### Explicit private owning-process binding

The runnable Platform DomainService selects the installed private graph only when its `Agents:OwningProcess` configuration section is supplied. Without that section the host retains the unavailable admission, spool and protection defaults. The profile's/AppHost's public reference strings do not populate this section or install credentials. Supply it to the owning process through the installation, never through an AppHost credential handoff.

The section takes `RuntimeReferenceFile` (an absolute public Secrets runtime configuration path), `DrainIntervalSeconds`, `DrainMaximumCount`, and `ProtectionTarget` (`EngineId`, `EngineVersion`, `CustodyTargetId`, `TenantId`). Each of `ReplayAuthority`, `SpoolAuthority`, `Recorder`, `ProtectionEngine`, `ProtectionObserver`, and `GuardAuthority` takes `AppId`, `EnrollmentId`, `Scope`, `TrustRevision`, `PublicAnchorFile` (absolute P-256 public PEM path), and `CredentialFile` (absolute mounted bearer path). Use regular files at canonical, symlink-free paths for the runtime configuration and public anchors. The bearer reader supports projected credential symlinks. The guard app ID must equal the configured compromise-mirror reference.

The private graph refuses missing configuration, stale HMAC profiles and shared replay/spool/recorder bearer bytes. The replay and recorder roles can belong to the same EventStore owner. Their separation comes from distinct bearer identities and the receiver's exact method and role grants, not an assumed split of the owner's service or signing key. The startup check evaluates the private ingress graph before the FR-34 canary or drain worker starts. The raw registrar, recorder, spool and guard do not enter general DI.

This verifies a source-level binding only. The default executable still uses the unavailable tenant, actor, approver, audit-grant and installed-availability backends unless authoritative owner bindings are integrated. It does not derive a trusted admission context from public requests or grant cross-process gateway proof authority. The installed inventory must reconcile these process bindings to the exact accepted public profile. Real spool replicas, credential enrollment, exact recovery ACLs and retained outcomes remain installed evidence requirements. This section does not install or activate any consumer dependency.

### Full and component checks

Default full verification without `--profile` runs the verifier (Custody, EventStore Guard, and persisted composed-host `Hexalith.Platform.Agents.Host.Tests` suites) and then exits 1:

```bash
./eng/verify-agents-host.sh
./eng/verify-agents-host.sh --mode Full
```

That command exits 1 with `DependencyNotAvailable: EXT-HOST-1` and records no live effect.

Component and persisted composed-host qualification pins a complete deployment profile:

```bash
./eng/verify-agents-host.sh --mode Full --profile /path/to/agents-deployment-profile.json
```

The default artifacts directory keeps the first complete attempt. Use a fresh `--artifacts-path` after changing the deployment profile, build configuration, suite sources or dependencies. A replay checks the recorded inputs and evidence digest before reusing the evidence.

The component route executes `Hexalith.Platform.Custody.Tests`, EventStore `GovernanceScopeGuardTests`, and `Hexalith.Platform.Agents.Host.Tests`, retaining authenticated persisted `acl`, `isolation`, `outage`, `restart`, `restore`, and `lost-ack` evidence with tamper-checked attempt receipts, and exits 1 even when every cell passes. Its evidence names component qualification and `dependencyAvailable:false`. Only the installed `OQ-5.4-1` joint route can return success for Full. The joint route remains gated on a Committed `EXT-PROTECTION-1` record, exact accepted profile, plan, trust anchors and installed `192.168.1.30` owner inputs; a successful joint result still requires register acceptance before either record becomes Available.

Detached replacement-target handoff preparation runs on a clean candidate checkout:

```bash
python3 eng/ext-host-1/prepare_acceptance.py --output /tmp/ext-host-1-replacement-packet
```

Without installed coordinated owner inputs (`EXT-PROTECTION-1`, trust anchors, and `192.168.1.30` runtime references), it writes `blocked-inputs.json` with `dependencyAvailable: false`, `packetPrepared: false`, and `effects: 0` naming only the missing external prerequisites.

Explicit local scaffold verification builds Debug into isolated artifacts:

```bash
./eng/verify-agents-host.sh --mode LocalScaffold --artifacts-path /tmp/hexalith-agents54-host-artifacts
```

It proves only the platform scaffold build and ownership checks. It cannot mark EXT-HOST-1 Available, and a fake accepted manifest cannot unlock undelivered code. Unknown arguments, or `--profile` without a path, fail before pin tests and before `dotnet`. The register accepts the Full runner as the compatibility command. Component qualification leaves the live gate closed.

Setting `Platform:Agents:Enabled=true` composes Agents only from a valid deployment profile. Without that profile, enablement refuses before any Agents resource is added. The default scaffold and the explicitly enabled Works/Identity lane retain their existing wiring. No fake custody/protection/spool or new database is installed.

[Local owner evidence](implementation/ext-host-1-local-gates-2026-10-06.md) records the exact tested source, modes and runtime limits. [Audit query caller-authority enrollment handoff](implementation/ext-host-1-audit-query-caller-authority-2026-12-01.md) records the nine enrolled `agent-interaction` audit queries, end-to-end RS256 gateway-to-Agents verification results, exact repo revisions, and unchanged live qualification gates. The full owner plan and external dependency register in Agents remain authoritative.
