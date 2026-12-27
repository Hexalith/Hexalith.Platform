---
title: "Execution and recovery plan: phishing-resistant Administrator MFA on shared Keycloak"
type: execution-and-recovery-plan
status: hold
created: "2026-12-27"
updated: "2026-12-27"
owner: "Platform Administrator & Identity Owner"
author: "Winston (System Architect)"
reconciles:
  - "_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-inventory-the-existing-keycloak-server-for-staging.md"
  - "_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-inventory-the-existing-keycloak-server-for-staging-result.md"
  - "_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md"
  - "_bmad-output/backlog/story-restrict-keycloak-https-administration-to-the-main-lan.md"
  - "Tenants Backlog/8 (local working copy on cc98de9f, 2026-12-27)"
  - "Signed Administrator response 2026-12-27 (private SHA-256 prefix fb0661dd6d3e875c)"
operational_status: "HOLD"
live_authority_granted: false
---

# Execution and Recovery Plan — Phishing-Resistant Administrator MFA (`master` Realm)

**2026-12-27 · PLANNING ONLY · EXECUTION ON HOLD (`live_authority_granted: false`).**
The requester approved the Administrator MFA change scope recorded in Tenants Backlog/8 on 2026-12-27. That approval closes the scope decision only. **Zero live access, configuration changes, credential changes, builds, publication, or deployment are authorized by this plan.** Keep `hexalith-tenants-api-backfill` disabled, withhold the Tenants 8.2.0 API build request, keep Story 4.35 shared realm creation and Story 4.39 exporter integration on hold, and allow Registry Operations to continue its independent 2B records review in parallel.

Keep all private origins, internal addresses, account/client UUIDs, credentials, tokens, session details, screenshots, raw responses, and raw audit logs **outside Git** in owner-only private custody (`0700`/`0600`).

---

## Table of Contents

1. [Reconciliation: Story 4.34, Backlog/2, Tenants Backlog/8, and Signed Response (2026-12-27)](#1-reconciliation-story-434-backlog2-tenants-backlog8-and-signed-response-2026-12-27)
2. [Scope, Architecture Invariants, and Key Design Decisions](#2-scope-architecture-invariants-and-key-design-decisions)
3. [Exact Prerequisites and Responsibilities](#3-exact-prerequisites-and-responsibilities)
4. [Independent, Tested Break-Glass Recovery (Required Before Enforcement)](#4-independent-tested-break-glass-recovery-required-before-enforcement)
5. [WebAuthn Passkey Enrollment and Verification](#5-webauthn-passkey-enrollment-and-verification)
6. [Keycloak `master` Administrator Flow and API Hardening](#6-keycloak-master-administrator-flow-and-api-hardening)
7. [Rollback, Lockout Prevention, and Audit Requirements](#7-rollback-lockout-prevention-and-audit-requirements)
8. [Positive and Negative Authentication Verification Matrix](#8-positive-and-negative-authentication-verification-matrix)
9. [UTC Change Window Contract and Phased Execution Runbook](#9-utc-change-window-contract-and-phased-execution-runbook)
10. [Missing Evidence Inventory and Parallel Tracks](#10-missing-evidence-inventory-and-parallel-tracks)
11. [Administrator GO / HOLD Decision Form](#11-administrator-go--hold-decision-form)

---

## 1. Reconciliation: Story 4.34, Backlog/2, Tenants Backlog/8, and Signed Response (2026-12-27)

### 1.1 Check-by-Check State Reconciliation

Platform `HEAD` (`3b0bae54`) contains four 2026-12-27 staging reconciliation commits newer than Tenants Backlog/8's pinned Platform reference (`986d16de`), while Tenants' local working tree (on top of `cc98de9f`, ahead of Platform's `references/Hexalith.Tenants` gitlink `f7c7b7e6`) records the signed Administrator response (`fb0661dd6d3e875c`) and requester scope approval that Platform has not yet received privately.

| Check | Platform [Story 4.34](tickets/story-inventory-the-existing-keycloak-server-for-staging.md#after-a-route-match) & [Backlog/2](../../../backlog/story-restrict-keycloak-https-administration-to-the-main-lan.md) (`3b0bae54`) | Signed Administrator Response (`fb0661dd6d3e875c`, via Tenants Backlog/8) | Reconciled Engineering Verdict |
| --- | --- | --- | --- |
| **1 · Private HTTPS** | **Accepted** (2026-12-27) for 26 Dec 20:33:32 UTC closeout (`75f0bd1c4082181b`) and route continuity; residual uncertainty on earlier loopback-to-HTTPS master issuer change accepted under sole-contributor review (`adeb1a08dfdc9470`). | **Pass.** No public DNS record, LAN-only source allowlist, TLS passthrough to Keycloak 26.7.4 replicas from 24 Dec inventory. Resolves 25 Dec route conflict. | **Aligned — Pass for recorded baseline.** No route redeployment needed. Staging issuer routing (`auth-staging.hexalith.com`) and per-replica running image verification remain separate checks. |
| **2 · TLS trust** | **Offline-verified** (`9f82793a07d8bc5e`) for 26 Dec observations (19:40:07, 19:49:28, 20:33:32 UTC): single DNS SAN, leaf `39213501560c6f2c` chaining to approved root `bf897ea213a9f6e2`. Pilot normal resolution and full browser redirect chain stay open in Backlog/2. | **Pass.** Private hostname verifies against the approved private root, superseding both 25 Dec failures. | **Aligned — Pass for recorded observations.** Reuse only while certificate/route stay unchanged. |
| **3 · Phishing-resistant MFA** | **Open / HOLD.** Records Administrator's verbal report of using *either* a Dashlane passkey or Microsoft Authenticator code, with audit and policy classification pending. | **FAIL.** Signed finding establishes that the `master` browser flow and the Administrator account use **password and TOTP only, with zero WebAuthn credentials enrolled**. | **Hard Control Failure — Blocks Story 4.34 & Backlog/2 REQ-10/11.** Cannot be closed by records review. Requires this separately authorized MFA change, tested break-glass, and fresh post-change verification. |
| **4 · Exact realm name (`hexalith-staging`)** | **Open / HOLD (Unconfirmed).** Retains 25 Dec Administrator full-visibility absence attestation (`3c4e64169cd90f1d`), but Platform has no attached authenticated Admin REST receipt; prefilled draft `220e4fc10f7b5900` stays unauthenticated. | **Pass in signed reply.** Authenticated Admin REST `GET /admin/realms/hexalith-staging` returned 404 in the same session that read `master`, supporting 25 Dec disabled-realm visibility attestation. | **Divergent — Unreconciled in Platform & Invalidated by MFA Change.** Platform has not yet privately inspected `fb0661dd6d3e875c`. Moreover, `fb0661dd6d3e875c` expires `2027-01-03` **or immediately on any route, certificate, flow, or image change**. Performing this MFA flow change invalidates reuse; do **not** run a realm lookup inside the MFA window. |

### 1.2 Four Concrete Reconciliation Rules

1. **No records-only shortcut for Check 3.** The signed response (`fb0661dd6d3e875c`) supersedes Platform's earlier assumption that an existing Dashlane passkey audit might exist for `master`. Under [AD-6](../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#ad-6--environment-specific-identity-realms-adopted-amended) and [NIST SP 800-63B-4](https://pages.nist.gov/800-63-4/sp800-63b.html), manually entered TOTP codes are not phishing-resistant and cannot pass Check 3 or Backlog/2 `REQ-10`.
2. **Preserve strict boundary between MFA remediation and Check 4 / Story 4.35 / Zot.** Tenants Backlog/8 explicitly excludes realm lookup, realm creation, Zot changes or tests, publisher access, and all Tenants operations from the approved MFA scope. Deliver `fb0661dd6d3e875c` privately to Platform for historical lineage reconciliation only; after MFA enforcement succeeds, schedule any fresh aligned Check 1–4 read/re-attestation under its own separate decision.
3. **Separate sole-contributor *records* review from *live execution* safeguards.** Platform's [2026-12-27 sole-contributor review procedure](staging-sequence.md#sole-contributor-review) covers saved-evidence comparison in Backlog/2 and Story 4.34 only. It does **not** waive live shared-change controls, break-glass witnessing requirements, or dual-lock fencing.
4. **Do not block Registry Operations.** Registry Operations' independent 2B records review (reconciling `hexalith-legacy-publish` grants on `tenants`, `tenants/**`, `tenants-api`, `tenants-api/**`, mounted Zot policy vs ConfigMap `61004838`, and retained sessions/API keys/groups/admin rights) has zero dependency on Keycloak Administrator MFA and continues in parallel.

---

## 2. Scope, Architecture Invariants, and Key Design Decisions

### 2.1 Change Classification and Blast Radius

- **Target:** Shared Kubernetes Keycloak installation (`keycloak` namespace, Deployment `keycloak`, 2/2 replicas pinned historically to `quay.io/keycloak/keycloak@sha256:82a77884f3af238beab1e7afd63b5f530e1b5c0590bd7aa60b40a40463e29b2c` — Keycloak **26.7.4**; CloudNativePG `keycloak-postgres`, PostgreSQL **15.15**, 2/2 ready).
- **Tier Classification:** **Shared-infrastructure / identity-authority change** under [AD-6](../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#ad-6--environment-specific-identity-realms-adopted-amended) and [Backlog/2 invariants](../../../backlog/story-restrict-keycloak-https-administration-to-the-main-lan.md#invariants--boundaries). Even though the mutations touch only the `master` realm configuration (zero Kubernetes pod restarts, zero custom JARs, zero database DDL, zero `tache` realm edits, zero Traefik route edits), `master` governs administrative authority over the entire shared Keycloak server serving both `tache` (production) and future `hexalith-staging`. Therefore, full shared-change safeguards apply: isolated rehearsal, current recovery point, verified isolated restore, both environment locks (`staging` + `production`), fencing, audit, bounded UTC window, and approved rollback/containment.
- **Explicit Exclusions (Zero-Touch Invariants):**
  - Realm `tache` (production applications, `rancher-mgmt` OIDC client and its `Browser with 2FA` override, Zot `zot-private`, Forgejo, Microsoft/Google brokers, user memberships, issuers).
  - Public HTTPS routing (`auth.tache.ai`), public `/admin` and `/realms/master` closures, and the 46 pinned LAN DNS mappings.
  - Private HTTPS Traefik TCP passthrough route and TLS certificates (already active per Check 1/2; verified read-only, not redeployed).
  - Staging realm lookup or creation (`hexalith-staging`), Story 4.35, Story 4.38, Story 4.39, Story 4.14 Stage 1, Zot staging tests, `hexalith-tenants-api-backfill`, and all Tenants build/publish/deploy operations.

### 2.2 Adopted Pragmatic Architecture Bundle (No Over-Engineering)

To avoid unnecessary custom Keycloak plugins, new infrastructure, or throwaway test clients, this plan adopts the pragmatic six-part bundle below as the default candidate for the Administrator's GO/HOLD sign-off (each item remains subject to explicit Administrator confirmation or override on Section 11):

| Area | Adopted Default Candidate | How It Works & Rejected Over-Engineering | Explicit Override / Guardrail |
| --- | --- | --- | --- |
| **D1 · Factor Policy (NIST SP 800-63B-4)** | **Option A — 2× Hardware-Bound FIDO2 Keys (AAL3)** (`cross-platform`, `UV=required`, `avoidSameAuthenticatorRegister=true`) | Non-exportable roaming FIDO2 keys (daily primary + sealed offline backup) bound to `rpId = <private-admin-host>`. Completely independent of Dashlane or cloud vaults. | **Option B (AAL2 Synced Passkey)** is permitted *only* if hardware keys are not on hand, the `master` password is **not** stored in the same password manager as the passkey (**single-vault trap:** Password + Dashlane Passkey inside the same Dashlane vault collapses two factors into one vault), and the Administrator signs AAL2 residual-risk acceptance + a hardware follow-up date. |
| **D2 · `master` Flow + API Closure** | **Option A — Password + Mandatory WebAuthn 2FA** (`browser-admin-webauthn`) + **Direct Grant Closed** (`admin-cli` `directAccessGrantsEnabled=false` + `direct-grant-admin-disabled` `Deny Access`) | Copy built-in `browser` (leaving original `browser` untouched for `< 5 min` rollback); place `WebAuthn Authenticator` (`REQUIRED`) directly under `forms`, disable `OTP Form`, remove `Condition - user configured`. Close Direct Grant so password+TOTP cannot mint Admin REST tokens via `admin-cli`. | **Option B (Passwordless Passkey)** (`webauthn-authenticator-passwordless` REQUIRED, `requireResidentKey=Yes`) is allowed only if explicitly selected on Section 11 and proven on the target LAN browser/key in P2 rehearsal. |
| **Pre-Switch Proof** | **Canary `account-console` flow override** (if already enabled) **else Profile A / Profile B dual-browser overlap** | Proves live `navigator.credentials.get` + `UV=true` on the private HTTPS origin with **zero new clients**. Built-in `browser` stays untouched and Profile A + `hexalith-recovery` keep instant rollback available. | Never enable a disabled `account-console` unapproved or create a throwaway OIDC client in `master`. |
| **Audit Binding (Check 3)** | Native user and admin events, structural flow binding and built-in AMR | For P2, apply the [approved Record D criteria](../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#revised-acceptance-criteria). Require a fresh WebAuthn assertion with UV. The cookie alternative prevents inference from flow structure alone. | No diagnostic PUT or custom SPI. The live evidence method needs separate approval. |
| **Break-Glass & Alert-on-Use** | **Existing `hexalith-recovery` (`client_credentials`) + `age` offline seal + lightweight log/event watcher → existing private notification channel** | Reuses existing Story 4.2 `hexalith-recovery` service client and Story 4.28 native K8s cert (`CN=hexalith-admin-jpiquot-20261206`). Secret sealed in an `age`-encrypted offline envelope (Story 4.1/4.26 pattern) outside `$HOME`/browser vaults. Lightweight read-only watcher polls every 1–5 min for `clientId=hexalith-recovery` events and alerts the private notification repo/channel; paired with custody-unseal notification. | **Rejected:** HSM/Shamir ceremony or full SIEM/ELK stack. Verify post-26-Dec loopback HTTPS 8443 vs HTTP 8080 transport in P2 lab. |
| **D3 · Witness & `V5` Non-Admin Check** | **Option B (Signed sole-operator technical witness exception)** unless a distinct second human is available; **`V5` = existing non-admin `master` user OR one GO-authorized temporary zero-role `master` user (deleted + `404` verified) + `tache` token check** | Deterministic capture + SHA-256 manifests + Codex offline review (matching `B4-H01` and 2026-12-27 sole-contributor review) with honest single-human residual-risk sign-off. `V5` proves real HTTP `403` for an authenticated non-admin `master` caller, not just cross-realm/anonymous `401`. | If a trusted second human is available for the 90-minute window, select **D3 Option A** on Section 11. |

---

## 3. Exact Prerequisites and Responsibilities

### 3.1 Mandatory Pre-Execution Prerequisites (All Must Pass Before Signing GO)

| # | Prerequisite | Concrete Acceptance Bar | Accountable Owner | Current Status (2026-12-27) |
| --- | --- | --- | --- | --- |
| **P1** | **Approved factor policy & flow design** | Administrator selects D1 (AAL3 vs AAL2), D2 (2FA vs Passwordless), D3 (witness model), exact `rpId` (redacted ref to approved private HTTPS origin), `userVerificationRequirement=required`, and exact flow/client JSON payloads with SHA-256 digests. | Administrator & Platform Identity Owner | **MISSING** |
| **P2** | **Isolated Keycloak 26.7.4 rehearsal** | Executed on disposable Keycloak 26.7.4 (`sha256:82a77884...`) + PostgreSQL 15.15 (`sha256:86d2fe3e...`) + private HTTPS Traefik fixture (`eng/admin-exposure/keycloak_https_lab.py` pattern). Proves exact flow JSON, WebAuthn enrollment + UV auth, Direct Grant API denial, exact Keycloak 26.7.4 audit event fields, `hexalith-recovery` flow restoration + rotation, and Tier 1 rollback. | Platform Maintainer / Operator | [**ACCEPTED · offline only, 27 December 2026**](../../decision-record-s434-administrator-mfa-record-d-result.md#administrator-acceptance) |
| **P3** | **Current complete `master` & server baseline** | Dated read-only baseline confirming: 2/2 Keycloak pods running exact digest `sha256:82a77884...` (per-replica, closing `370aef56f5fff214`), 2/2 PostgreSQL 15.15 ready at zero replication lag, all effective `master` admin holders (direct, group, composite, service accounts), all `master` clients & grant flags, current `browserFlow`/`directGrantFlow` JSON, current `master` event/audit config, realm list, and before-state digests of `tache` and production authorization policy. | Administrator / Keycloak Owner & DBA | **MISSING / PARTIAL** |
| **P4** | **Fresh recovery point & verified isolated restore** | Fresh off-node encrypted immutable PostgreSQL 15.15 backup under single-operator custody (separate writer and read-only reader credentials per [recovery-inventory-v1.md](../../../../docs/contracts/recovery-inventory-v1.md#single-operator-backup-custody)), plus isolated restore verifying WAL replay through the required log boundary (`pg_last_xact_replay_timestamp()` + source evidence per [recovery-point-v1.md](../../../../docs/contracts/recovery-point-v1.md#single-operator-restore-evidence)), external config/password-denylist mount parity, Keycloak 26.7.4 readiness/discovery, and cleanup. Unexpired through `windowEndExclusiveUtc`. | DBA / Recovery Owner | **MISSING (All prior points expired; 26 Dec WAL boundary unproven)** |
| **P5** | **Both environment locks & fences** | Fresh in-progress `shared-infrastructure` attempts acquired on both `staging` and `production` heads in `AttemptStore` (`zero` active promotion stops, distinct attempt and fence digests, verified `holders.json` via `AttemptStore.ReadPendingSharedInfrastructureAsync`, deadlines strictly enclosing `windowEndExclusiveUtc`). | Change Owner | **MISSING (26 Dec locks closed)** |
| **P6** | **Sealed break-glass custody & alert-on-use** | `hexalith-recovery` secret sealed in an **`age`-encrypted offline envelope** (matching Story 4.1/4.26 custody, outside `$HOME`, shell history, browser password managers, and Git, with dedicated unseal passphrase) alongside native K8s recovery access (`CN=hexalith-admin-jpiquot-20261206`); **lightweight read-only log/event watcher** (1–5 min cadence, zero Keycloak plugins, zero SIEM) firing to the existing private notification repository/channel on `clientId=hexalith-recovery` (`CLIENT_LOGIN`, `CLIENT_LOGIN_ERROR`, `ADMIN_EVENT`), paired with custody-unseal notification; post-26-Dec loopback transport verified (HTTPS 8443 vs HTTP 8080 in `keycloak_recovery_check.py`). | Recovery Custodian & Administrator | **MISSING (Custody move open since 4.2; watcher alert unbuilt; post-26-Dec transport untested)** |
| **P7** | **Audit destination & baseline continuity list** | Private off-Git audit archive destination (`0700`/`0600`) prepared; approved public application list for `REQ-12` before/after completed sign-in comparison finalized; Negative Case 2 non-admin caller method explicitly approved (existing non-admin account vs time-bounded temporary non-admin `master` principal with verified deletion + cross-realm `tache` token denial). | Administrator & Application Owners | **MISSING** |
| **P8** | **Private reconciliation of `fb0661dd6d3e875c`** | Administrator supplies private copy/reference of the 2026-12-27 signed response (`fb0661dd6d3e875c`) to Platform custody so Story 4.34's historical record aligns with Tenants Backlog/8 (no live read needed). | Administrator | **MISSING IN PLATFORM** |
| **P9** | **Signed GO Decision with Exact UTC Window** | Administrator completes and signs Section 11 (detached OpenSSH signature via pinned key `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`) binding all digests, roles, policy choices, and exact `windowStartUtc` / `windowEndExclusiveUtc`. | Administrator | **PENDING** |

### 3.2 Responsibilities Matrix

| Role | Named Holder / Boundary | Accountable Duties |
| --- | --- | --- |
| **Administrator (Decision Authority)** | `jpiquot@itaneo.com` (pinned key `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`) | Approves factor policy (D1–D3), signs GO/HOLD and UTC window, executes human WebAuthn enrollment & login, owns private custody, accepts findings and residual risk. |
| **Platform Identity Owner** | Named on GO form *(disclose if same human as Administrator)* | Certifies `master` flow JSON, WebAuthn policy (`rpId`, `UV=required`), Direct Grant closure, audit correlation chain, and Check 3 policy classification. |
| **Operator (Change Executor)** | Named on GO form (`jpiquot` under sole-administrator policy) | Runs pre-mutation drift checks, break-glass rehearsal, reviewed flow mutations, positive/negative checks, and closeout ledger within the UTC window. Never puts human tokens in scripts. |
| **Independent Witness / Technical Reviewer** | Distinct human witness **or** Codex offline technical verification under explicit signed D3 exception | Compares before/after digests, audit events, flow bindings, denials, and break-glass seal/rotation receipts; flags any discrepancy as `HOLD`. Supplies no human signature. |
| **Recovery / Break-Glass Custodian** | Named on GO form (separate technical writer/reader credentials per single-operator custody) | Controls sealed `hexalith-recovery` envelope, verifies seal break & alert-on-use, rotates secret and reseals after rehearsal or emergency use. |
| **Rollback & Containment Owner** | Named on GO form | Holds pre-approved authority to execute Tier 1 flow rollback or Tier 2 private-route containment immediately upon any stop trigger. |
| **DBA / Backup-Restore Owner** | Named on GO form | Produces fresh PostgreSQL 15.15 off-node encrypted backup and WAL-boundary isolated restore receipt before GO; confirms 2/2 PG health before/after. |
| **Registry Operations (Parallel)** | Independent track (Tenants Backlog/8 2B) | Continues read-only records review of Zot `hexalith-legacy-publish` grants, mounted policy, and retained access. Zero overlap with this change. |

---

## 4. Independent, Tested Break-Glass Recovery (Required Before Enforcement)

> **Hard Gate (Tenants Backlog/8 Step 2 & AD-6):** Complete and verify every step below **before** switching the `master` browser flow or disabling Direct Grant. If **any** step is unproven, **HOLD before enforcement**.

### 4.1 Why Browser Passkey Cannot Double as Break-Glass

WebAuthn credentials are cryptographically bound to the Relying Party ID (`rpId` = exact private HTTPS administration hostname). If the private HTTPS proxy, LAN DNS, private CA trust, or the Administrator's passkey/device fails, a WebAuthn passkey **will not authenticate** over native Kubernetes loopback (`localhost:38080`). Therefore, break-glass recovery **must** be fully independent of:
- human password, TOTP, and WebAuthn authenticators,
- the `master` browser flow and Direct Grant flow,
- the private HTTPS Traefik TCP route and LAN DNS,
- public OIDC (`auth.tache.ai`) and Rancher.

### 4.2 Independent Break-Glass Architecture

```mermaid
flowchart LR
    subgraph Ordinary["Ordinary Admin Path (Under MFA Change)"]
        Admin["Named Human Administrator"] -->|"Main LAN HTTPS + Private CA"| Proxy["Private Traefik TCP/TLS Proxy"]
        Proxy -->|"master Browser Flow (WebAuthn REQUIRED)"| KC["Keycloak 26.7.4 (2 replicas)"]
    end

    subgraph BreakGlass["Independent Break-Glass Path (Proven BEFORE Enforcement)"]
        Custody["Sealed Custody Envelope\n(hexalith-recovery secret + native cert)"] -->|"Unseal triggers Alert #1"| Iso["Isolated Recovery Client\n(ordinary HOME/browser/public OIDC blocked)"]
        Iso -->|"Native K8s API (CN=hexalith-admin-jpiquot-20261206)\nLoopback port-forward to keycloak svc"| KC
        Iso -->|"grant_type=client_credentials\n(bypasses Browser & Direct Grant flows)"| KC
        KC -->|"CLIENT_LOGIN + ADMIN_EVENT"| Alert["Alert #2 (Use Notification)\n+ Immutable Audit Capture"]
    end
```

### 4.3 Pragmatic Custody, Lightweight Alerting, and Mandatory Rehearsal Sequence

**Sealed custody (boring & reusable):** Store `hexalith-recovery`'s client secret inside an `age`-encrypted offline archive (matching the Story 4.1/4.26 custody pattern, outside `$HOME`, browser password managers, `ssh-agent`, and Git) with a dedicated unseal passphrase and recorded ciphertext SHA-256 seal digest. No HSM or Shamir ceremony is needed for a single-operator platform.

**Lightweight alert-on-use (AD-6 compliant, zero SIEM / zero Java SPI):** Deploy a ~30-line read-only watcher (e.g., `systemd` timer or lightweight scheduled check outside Keycloak polling every 1–5 minutes against Keycloak pod JSON logs or `master` event exports) that alerts the existing private notification repository/channel immediately on any `clientId=hexalith-recovery` `CLIENT_LOGIN`, `CLIENT_LOGIN_ERROR`, or `ADMIN_EVENT`, paired with a custody-unseal notification step. Polling latency of 1–5 minutes is sufficient for break-glass detection and directly testable in Phase 1.

1. **Verify sealed custody before unsealing:** Record the pre-rehearsal `age` ciphertext SHA-256 seal digest for `hexalith-recovery`. Confirm the secret is **absent** from ordinary workstation shells, browser profiles, password managers, Git checkouts, and CI.
2. **Isolate the recovery client (ordinary sign-in unavailable, zero global outage):** Launch an isolated client session (e.g., `bubblewrap` / clean `env -i` environment per [keycloak-recovery-summary.json](../../../implementation-artifacts/evidence/epic-4/4-2/20261201t113720z-g3d2-keycloak-recovery/keycloak-recovery-summary.json)) where:
   - ordinary Administrator browser sessions, password/passkey stores, everyday `~/.kube/config`, and public OIDC (`auth.tache.ai`) resolution are **unavailable inside the isolated client**;
   - ordinary production accounts and public `tache` OIDC remain **100% available to other clients** (verified contemporaneously, per [eng/admin-exposure/README.md](../../../../eng/admin-exposure/README.md#keycloak-administration-closure)).
   - Transport uses the **independent native Kubernetes recovery path** (not Rancher, not the private HTTPS proxy, not public ingress). Note: Existing [keycloak_recovery_check.py](../../../../eng/admin-exposure/live/keycloak_recovery_check.py#L17) targets `http://127.0.0.1:38080`; verify in the P2 26.7.4 lab whether post-26-Dec `KC_HOSTNAME_ADMIN` / `sslRequired` settings require `https://127.0.0.1:38443` (port-forward to `svc/keycloak 8443` verified against the backend CA) instead.
3. **Unseal custody & verify Alert #1:** Open the `age`-sealed envelope under the approved rehearsal authorization and confirm the custody-unseal alert/notification is emitted with UTC timestamp and delivery receipt.
4. **Authenticate `hexalith-recovery` & verify Alert #2 + Audit Capture:**
   - Obtain a short-lived bearer token via `POST /realms/master/protocol/openid-connect/token` (`grant_type=client_credentials`, `client_id=hexalith-recovery`, no redirects, no retries). Require HTTP `200` for the valid secret and HTTP `401` for a deliberately wrong secret.
   - Verify Keycloak emitted a `CLIENT_LOGIN` user event (and `CLIENT_LOGIN_ERROR` for the wrong-secret probe) identifying `clientId=hexalith-recovery` and the UTC timestamp.
   - Verify the lightweight watcher detected the event within its polling interval and delivered **Alert #2** to the private notification channel with an independently timestamped receipt.
5. **Prove restoration capability (normal access recovery):**
   - In the **P2 isolated 26.7.4 rehearsal**, deliberately simulate total human lockout (broken WebAuthn binding on `browser-admin-webauthn`), then use **only** `hexalith-recovery` to: (a) read `GET /admin/realms/master`, (b) execute `PUT /admin/realms/master` rebinding `browserFlow` back to the untouched pre-change flow, (c) verify ordinary Administrator login is restored and `tache` is untouched.
   - In the **live Phase 1 rehearsal**, verify via `hexalith-recovery` that: (a) `GET /admin/realms`, `GET /admin/realms/master`, `GET /admin/realms/master/authentication/flows`, and `GET /admin/realms/master/users?username=<admin>&exact=true` succeed (`200`), (b) `hexalith-recovery`'s service account holds the exact effective `master` management permission required to update `master.browserFlow` and clear/assign user required actions (verified by effective role readback, without making an unnecessary live flow write during rehearsal — or by exercising an idempotent, pre-approved benign restoration check if required by the Administrator on the GO form), and (c) every action appears in the `master` `ADMIN_EVENT` audit stream.
6. **Withdraw, rotate, and reseal emergency access:**
   - Immediately revoke active `hexalith-recovery` sessions/tokens and rotate the `hexalith-recovery` client secret (`POST /admin/realms/master/clients/{recoveryUuid}/client-secret`) directly into a **new** `age`-encrypted offline custody envelope.
   - Verify the **pre-rehearsal secret now fails with HTTP `401`** on **both** Keycloak replicas.
   - Close the isolated loopback transport and confirm zero lingering port-forwards, temp files, or environment variables.
   - Record the new `age` seal digest, rotation timestamp, both alert delivery receipts, and audit event references in the private rehearsal receipt.
7. **Gate decision:** Proceed to Phase 2 **only** when all six break-glass criteria (independence, sealed custody, alert on use, audit capture, verified restoration path, rotation/reseal) pass.

---

## 5. WebAuthn Passkey Enrollment and Verification

> **Hard Gate (Tenants Backlog/8 Step 3):** Limit enrollment strictly to the named human Administrator and the verified private HTTPS origin. Prove the enrolled passkey works with **User Verification (`UV=true`)** **before** switching `master.browserFlow` to mandatory enforcement.

### 5.1 Required Keycloak `master` WebAuthn Policy Settings

Configure on `master` (apply to `webAuthnPolicy*` for D2 Option A, or `webAuthnPolicyPasswordless*` for D2 Option B — bind exact JSON values in the private GO packet):

| Keycloak 26.7.4 Setting | Required Value | Rationale & Guardrail |
| --- | --- | --- |
| `rpEntityName` | `Hexalith Keycloak Master Admin` (or approved non-secret label) | Clear authenticator prompt tied to master administration. |
| `rpId` | **Exact private HTTPS admin hostname** (from protected access brief v9 `812df74b0f578ba6`) | Cryptographically binds the passkey to the private LAN HTTPS origin; prevents phishing and public-origin replay. **Never** leave blank, wildcard, `auth.tache.ai`, or `localhost`. |
| `signatureAlgorithms` | `["ES256", "EdDSA", "RS256"]` (or approved subset matching selected authenticators) | Strong modern COSE algorithms; refuse deprecated algorithms. |
| `userVerificationRequirement` | **`required`** | Mandatory local biometric/PIN verification on every ceremony (required for NIST SP 800-63B-4 AAL2/AAL3 phishing-resistant MFA). Never `preferred` or `discouraged`. |
| `authenticatorAttachment` | `cross-platform` (for D1 Option A hardware keys) **or** `not specified` / `platform` (only if D1 Option B approved) | Matches approved factor policy D1. |
| `requireResidentKey` | `Yes` (mandatory for D2 Option B passwordless; recommended `Yes` or `not specified` for Option A) | Enables discoverable passkey ceremonies where supported. |
| `attestationConveyancePreference` | `direct` (if enforcing specific hardware AAGUIDs under Option A) or `none` (if synced/mixed authenticators explicitly allowed under Option B) | Explicit policy match; record chosen value and any AAGUID allowlist in private GO packet. |
| `avoidSameAuthenticatorRegister` | **`true`** | Prevents accidentally registering the same physical key twice as "primary" and "backup". |
| `createTimeout` | `60`–`120` seconds (finite) | Bounded ceremony window. |

### 5.2 Enrollment & Pre-Enforcement Verification Steps

1. **Pre-check `master` scope:** Confirm the list of affected human Administrator accounts in `master` (expected: sole Administrator `jpiquot`). No other human account receives enrollment under this change.
2. **Enable WebAuthn Required Action:** Enable `webauthn-register` (for D2 Option A) or `webauthn-register-passwordless` (for D2 Option B) on `master`, keeping `defaultAction=false` (so no unrelated user or service account is affected), and assign that required action to the named human Administrator only.
3. **Human enrollment on the verified private HTTPS origin ONLY:**
   - From a main LAN workstation whose trust store validates the private leaf (`39213501560c6f2c`) to the approved root (`bf897ea213a9f6e2`) with zero warnings/bypasses, sign in to the verified private HTTPS origin.
   - Complete the WebAuthn registration ceremony with **User Verification (`UV=true`)** for the **primary authenticator** (label clearly, e.g., `admin-primary-20261227`).
   - **Recommended Lockout Guard:** Immediately register a **second, independent WebAuthn authenticator** (e.g., sealed backup hardware key `admin-backup-20261227`, verified by `avoidSameAuthenticatorRegister=true`) and verify it before placing it in sealed custody.
4. **Verify enrollment via Admin API readback:**
   - Read `GET /admin/realms/master/users/{adminId}/credentials` and confirm the new credential entry shows type `webauthn` (or `webauthn-passwordless`), non-empty credential ID, creation timestamp within the UTC window, and `UPDATE_CREDENTIAL` user event recorded in `master`.
5. **Prove WebAuthn authentication (`navigator.credentials.get` + `UV=true`) BEFORE switching `master.browserFlow`:**
   - **Preferred zero-new-client canary method:** If built-in `account-console` is enabled in `master`, temporarily set `account-console`'s client-level `authenticationFlowBindingOverrides.browser` to the newly created `browser-admin-webauthn` flow (leaving `master.browserFlow` and `security-admin-console` untouched). In a fresh private/incognito browser window on the verified private HTTPS origin, sign in to `/realms/master/account/`, complete the WebAuthn assertion with **User Verification**, confirm `LOGIN` audit capture, then remove the temporary `account-console` override (or leave `account-console` protected by `browser-admin-webauthn` once `master.browserFlow` switches).
   - **Fallback if `account-console` is disabled in `master`:** Do NOT enable `account-console` unapproved or create a new client. Instead, verify in P2 isolated rehearsal that the exact `browser-admin-webauthn` JSON works, keep the pre-switch Administrator session open in Browser Profile A plus the verified `hexalith-recovery` rollback command ready, switch `master.browserFlow`, and immediately test fresh login in incognito Browser Profile B (reverting in < 5 seconds if Profile B fails).

---

## 6. Keycloak `master` Administrator Flow and API Hardening

### 6.1 Closing BOTH Console and API Paths (Critical Architectural Requirement)

Modifying only `master.browserFlow` is **insufficient**. Under stock Keycloak 26, `admin-cli` has `directAccessGrantsEnabled=true` and uses `master.directGrantFlow` (OAuth2 ROPC: `username` + `password` + `totp`). Because WebAuthn cannot run inside ROPC Direct Grant, leaving Direct Grant open allows an attacker or negative-test caller with password + TOTP to mint an admin bearer token and invoke `/admin/realms/*` directly — **violating Backlog/2 `REQ-11` and Tenants Backlog/8 Step 4**.

| `master` Auth Surface | Pre-Change State (per `fb0661dd6d3e875c`) | Target Enforced State | Effect on `hexalith-recovery` |
| --- | --- | --- | --- |
| **Browser Flow** (`security-admin-console` & interactive `master` logins) | Built-in `browser` flow: password + TOTP (`OTP Form`), no WebAuthn. | New copied flow **`browser-admin-webauthn`** bound to `master.browserFlow`. Built-in `browser` kept **untouched** as rollback target. | **None** (`hexalith-recovery` uses `client_credentials`, not Browser flow). |
| **Direct Grant Flow & `admin-cli`** (Token endpoint ROPC `grant_type=password`) | Potentially enabled on `admin-cli` / `master.directGrantFlow` (verify exact baseline in P3). | **`directAccessGrantsEnabled=false`** on `admin-cli` and every human-usable `master` client; AND bind a hardened custom **`direct-grant-admin-disabled`** flow (single `Deny Access` execution = `REQUIRED`) to `master.directGrantFlow` as defense-in-depth. | **None** (`client_credentials` does not invoke Direct Grant flow). |
| **Client Credentials Flow** (`hexalith-recovery`) | Active service account (`client_credentials`). | **Preserved** exclusively for `hexalith-recovery` (and any audited system-required service accounts in P3 baseline). No human password/TOTP accepted. | **Preserved & protected.** |
| **Standing TOTP Credential & Sessions** | Standing `otp` credential present on Administrator account; pre-MFA sessions may exist. | After fresh WebAuthn sign-in passes (Phase 4), **revoke all pre-change Administrator sessions**, confirm `offline_access` is absent on `security-admin-console`/`admin-cli`, and **remove the standing `otp` credential** from the Administrator account (zero standing TOTP fallback). | **None.** |

### 6.2 Exact Target Flow Structure (`browser-admin-webauthn`)

Create by copying built-in `browser` (never mutate the built-in `browser` flow in place!):

#### Adopted Default — Password + Mandatory WebAuthn 2FA (`browser-admin-webauthn`)
1. `Cookie` — `ALTERNATIVE` *(fresh-login verification uses a clean/incognito profile with zero cookies; review SSO session idle/max bounds in P3 baseline)*
2. `Kerberos` — `DISABLED`
3. `Identity Provider Redirector` — `DISABLED` *(no broker fallback on `master`)*
4. `browser-admin-webauthn forms` (sub-flow) — **`ALTERNATIVE`** (sole interactive branch):
   - `Username Password Form` — **`REQUIRED`**
   - `WebAuthn Authenticator` — **`REQUIRED`** *(placed directly under `forms` — NOT inside `Conditional 2FA` and NOT behind `Condition - user configured`, so an unenrolled account is **denied**, never allowed to skip MFA!)*
   - `OTP Form` — **`DISABLED` / removed**
   - `Recovery Authentication Code Form` — **`DISABLED` / removed** *(break-glass is independent via `hexalith-recovery`, never standing browser codes)*

*(Override only if Administrator elects D2 Option B Passwordless Passkey on Section 11 after passing discoverable-passkey verification on the exact LAN workstation browser in P2: replace `Username Password Form` + `WebAuthn Authenticator` with `Username Form` + `WebAuthn Passwordless Authenticator` (`REQUIRED`, `userVerificationRequirement=required`, `requireResidentKey=Yes`) and disable `Password Form` and `OTP Form`.)*

### 6.3 Multi-Replica Convergence Verification

Because the shared deployment runs **2 ready Keycloak 26.7.4 replicas**, verify after binding `browser-admin-webauthn` and `direct-grant-admin-disabled` that **both replicas** return the updated flow configuration and enforce the same denials (testing via targeted per-pod/replica verification or repeated readbacks verified in P2 rehearsal). Never assume instant convergence without verification.

---

## 7. Rollback, Lockout Prevention, and Audit Requirements

### 7.1 Lockout Prevention Controls (Layered Safety Rails)

1. **Untouched baseline flow:** Built-in `browser` (and original `direct grant`) flow is **never edited or deleted** — switching back is a single `PUT /admin/realms/master` payload.
2. **Pre-proven independent break-glass:** Phase 1 proves `hexalith-recovery` works end-to-end with ordinary sign-in unavailable *before* Phase 2/3 begins.
3. **Two-profile browser overlap:** Keep the authenticated pre-switch Administrator session open in Browser Profile A while verifying fresh WebAuthn login in clean Browser Profile B. Revoke pre-change sessions and remove the standing TOTP credential **only after** Profile B proves full WebAuthn admin sign-in and Admin API readback.
4. **Dual WebAuthn authenticators (recommended):** Registering both a primary and an independent sealed backup WebAuthn authenticator prevents single-device loss from causing an operational outage.
5. **Pre-verified PostgreSQL 15.15 recovery point:** Fresh off-node backup + verified isolated WAL-boundary restore (P4) backs catastrophic recovery without ever being used as routine rollback.

### 7.2 Tiered Rollback & Containment Procedure (Zero Database Rewind!)

> **Invariant ([AD-3](../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md), [staging-realm-bootstrap.md](../../../../docs/contracts/staging-realm-bootstrap.md#witness-checklist-and-containment)):** Never rewind the shared PostgreSQL database, delete or reimport realms, or weaken `tache` / public closures to recover from an MFA change failure.

| Trigger | Tier | Exact Action | Post-Rollback Verification & Disposition |
| --- | --- | --- | --- |
| Pre-execution drift, lock/fence loss, expired window before Phase 3, or any Phase 1 break-glass failure | **Tier 0 · Pre-Mutation Stop** | Execute **zero** `master` flow mutations. Close locks cleanly, preserve evidence. | Confirm zero changes against P3 before-state digests. Return **HOLD**. |
| Phase 2/3/4 WebAuthn login failure, replica disagreement, missing audit correlation, unexpected error, or window expiry before Phase 4 passes | **Tier 1 · Fast Forward Flow Rebind (< 5 min)** | Using still-open Browser Profile A (if still valid) OR `hexalith-recovery` over native loopback: `PUT /admin/realms/master` restoring `browserFlow` to the untouched baseline flow name (and restoring pre-change `directGrantFlow` / `admin-cli` flag only if needed to match baseline). Preserve `browser-admin-webauthn` offline/unbound for post-incident analysis. | Confirm baseline admin access works, `tache` & public apps match before-state digests, both replicas agree. If `hexalith-recovery` was used, rotate secret + verify old secret `401` + reseal. Return **HOLD** (no blind retry!). |
| Total `master` lockout (both Profile A and `hexalith-recovery` fail), unexpected privilege escalation, unauthorized access, or unexplained `tache` / route drift | **Tier 2 · Containment & Escalation** | 1. **Freeze all writes** immediately; keep public `/admin` & `/realms/master` closures intact (never reopen public catch-all!).<br>2. If private admin exposure or unauthorized access is suspected, withdraw ONLY the private `IngressRouteTCP` per [Backlog/2 containment](../../../../eng/admin-exposure/keycloak-https.md#shared-change-decision-and-stop-rehearsal), keeping `auth.tache.ai` public routes intact.<br>3. Preserve all pod logs, Keycloak DB state, and audit events.<br>4. Escalate to Administrator for a separately approved native `kc.sh` emergency recovery or isolated DB recovery decision. | Never run automatic DR restore. Hold all downstream stories (4.34, 4.35, 4.39, Tenants Backlog/8) until forensic reconciliation completes. |

### 7.3 Audit Requirements (Solving Keycloak 26's Native `LOGIN` Detail Gap)

**Offline amendment · 27 December 2026.** The Administrator approved [session-bound GET receipts](../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md) for Story 4.41’s pinned disposable P2 rehearsal only. The [first run](plan-s434-administrator-mfa-execution-and-recovery-result.md) showed that Keycloak 26.7.4 LOGIN includes the credential ID and UV evidence. The built-in AMR mapper worked. The successful GET produced no native READ. A separate UPDATE lacked session attribution. Retain the original failed result. The [subsequent rerun](../../decision-record-s434-administrator-mfa-record-d-result.md) passed the offline Record D checks. The Administrator accepted the reviewed P2 result on 27 December 2026. This closes the offline Record D blocker.

Keep the five-part audit chain. The offline amendment changes only how the fixture proves the privileged read. Live Phase 4 remains on HOLD under the original requirements. No custom JARs or restarts.

1. **Enable & verify `master` event recording before mutations:** Confirm `eventsEnabled=true` (covering `LOGIN`, `LOGIN_ERROR`, `CODE_TO_TOKEN`, `CLIENT_LOGIN`, `CLIENT_LOGIN_ERROR`, `UPDATE_CREDENTIAL`, `REMOVE_CREDENTIAL`, `LOGOUT`) and `adminEventsEnabled=true` + `adminEventsDetailsEnabled=true` with retention exceeding review closeout, and capture an immutable SHA-256-hashed redacted export outside Git.
2. **AMR binding.** Require the built-in mapper and exactly `pwd` and `webauthn` on the validated ID and access tokens in P2. Retain no tokens. Any live mapper configuration requires separate write and rollback approval.
3. **Authoritative structural proof bound in the same audit timeline:**
   - **Record A (`ADMIN_EVENT`, timestamp $T_1$):** `REALM` `UPDATE` binding `browserFlow = browser-admin-webauthn` (with exact SHA-256 of the exported flow JSON showing `WebAuthn Authenticator = REQUIRED`, `OTP Form = DISABLED`, `Condition - user configured` absent, `webAuthnPolicyRpId = <private-host>`, `userVerificationRequirement = required`) and `directGrantFlow = direct-grant-admin-disabled` + `admin-cli` `directAccessGrantsEnabled = false`.
   - **Record B (`USER_EVENT` `UPDATE_CREDENTIAL` + credential inventory, timestamp $T_0 \le T_1$):** Named human Administrator holds enrolled `webauthn` (or `webauthn-passwordless`) credential(s) and, after cleanup ($T_3$), zero `otp` credentials.
   - **Record C (`USER_EVENT` `LOGIN`, timestamp $T_2 > T_1$):** Fresh login on `master` for `userId = <named human>`, `clientId = security-admin-console`, `redirect_uri` on the verified private HTTPS origin, with unique `sessionId` and exact UTC time $T_2$.
   - **Record D · P2 only.** Apply [all approved checks](../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#revised-acceptance-criteria) to the primary, backup and fresh post-cleanup sign-ins. Verify each replica’s authenticated `GET /admin/realms/master` against the exact access token from the corresponding code exchange. Require both 200 responses and independent review. Never substitute an UPDATE. Missing or conflicting attribution keeps P2 on HOLD.
   - **Record D · Live Phase 4 remains on HOLD.** Retain the original native administrative read requirement for the same master realm, console client, named human, session and UTC window pending a separate decision. This amendment grants no exception to §4.3 recovery auditing.
   - **Record E (Policy Classification & Redacted Reference):** Bind Records A–D + D1 policy classification (`NIST SP 800-63B-4 AAL3` or `AAL2`) + installation digest (`sha256:82a77884...`) into one redacted audit reference (`SHA-256` digest of the private correlation bundle stored outside Git).
4. **Strict redaction rule:** Never include raw bearer/ID/refresh tokens, cookies, passwords, TOTP codes, private keys, WebAuthn attestation/assertion secrets, private origins, internal IPs, raw session IDs, or full raw logs in Git or the sanitized Story 4.34 handoff.

---

## 8. Positive and Negative Authentication Verification Matrix

For the disposable rehearsal, use the [approved Record D rule](../../../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#revised-acceptance-criteria) for V1, V2 and the V1 repeat. Withhold cleanup until V1–V5 and the pre-cleanup audit chain pass under the current binding.

Every row below must execute **within the approved UTC window** after Phase 3 enforcement (and be rehearsed first in P2 on disposable Keycloak 26.7.4). Any single failure or inconclusive result triggers **Tier 1 Rollback** and returns **HOLD**.

| ID | Category | Surface | Test Input / Condition | Exact Expected Outcome | Required Redacted Evidence |
| --- | --- | --- | --- | --- | --- |
| **V1** | **Positive · Enforced Passkey Sign-In** | Console + Admin REST API (Private HTTPS Origin) | Fresh clean/incognito browser on main LAN opens verified private HTTPS origin; named human signs in under `browser-admin-webauthn` completing WebAuthn ceremony with **User Verification (`UV=true`)** (repeat after standing TOTP removal). | Login succeeds with zero TLS warnings, zero loopback/public redirects; console loads; authenticated Admin REST `GET /admin/realms/master` returns HTTP `200` on **both replicas**. | Correlated Records A–E binding human, installation, policy class (AAL2/AAL3), UTC time, private origin, and same-session admin read. |
| **V2** | **Positive · Backup Authenticator** *(if dual-key selected)* | Console (Private HTTPS Origin) | Fresh clean/incognito browser signs in using the second registered WebAuthn authenticator with `UV=true`. | Login succeeds; `LOGIN` event captured. | Redacted audit reference confirming second distinct credential ID succeeded. |
| **V3** | **Negative · Password + TOTP Without WebAuthn (Console)** | Console (Private HTTPS Origin) | Fresh clean/incognito browser submits valid username + password (with valid TOTP code available, no WebAuthn assertion completed). | Keycloak prompts **exclusively** for WebAuthn; zero "Try Another Way → OTP" option exists; cancelling/failing WebAuthn produces `LOGIN_ERROR`, zero session, zero cookie/token, and zero access to `/admin/`. | Redacted `LOGIN_ERROR` timestamp, flow-export digest proving `OTP Form` disabled, and zero-session confirmation. |
| **V4** | **Negative · Password + TOTP Without WebAuthn (API)** | Token Endpoint + Admin REST API | 1. Submit `POST /realms/master/protocol/openid-connect/token` (`grant_type=password`, `client_id=admin-cli`, valid username + password + TOTP).<br>2. Submit `GET /admin/realms` without a WebAuthn-authenticated admin bearer token (anonymous & rejected attempt). | 1. Token endpoint denies grant (`400 unauthorized_client` / `invalid_grant`; zero token issued) on **both replicas**.<br>2. Admin REST returns `401 Unauthorized` on **both replicas**. | Redacted HTTP status ledger (`400` / `401`), per-replica check, and `admin-cli` / `directGrantFlow` readback digest. |
| **V5** | **Negative · Caller Without Admin Rights (Console & API)** | Console + Admin REST API | Present **both**: (a) an existing verified non-admin `master` user (if present in P3 baseline) **or** one GO-authorized temporary zero-role `master` user (`mfa-verify-nonadmin-<date>`) authenticated with WebAuthn, **and** (b) an authenticated non-admin `tache` token against `/admin/` and `GET /admin/realms/master` / `GET /admin/realms`. *(Cross-realm/anonymous `401` alone is insufficient because it does not prove an authenticated `master` user without admin roles receives `403`.)* | 1. Console denies administrative access (`403 Forbidden` / access denied, zero admin operations).<br>2. Admin REST API returns **`403 Forbidden`** (for the authenticated zero-role `master` token) and **`401`/`403`** (for the cross-realm `tache` token).<br>3. If the temporary zero-role `master` test account was created under Section B, delete it immediately and verify HTTP `404` / absence before closeout. | Redacted HTTP `403`/`401` responses, exact caller role proof (zero `admin` / `realm-management` roles), and temporary-user deletion `404` receipt if used. |
| **V6** | **Baseline Continuity · Unrelated Apps & Issuers (`REQ-12`)** | Public HTTPS (`auth.tache.ai` & approved apps) | Compare completed sign-ins and discovery issuers for every approved public application (e.g., `tache` clients, Zot/Forgejo/Rancher OIDC per P7 baseline) against pre-change baseline; compare full realm list and `tache` + production authorization policy SHA-256 digests before vs after. | 100% pass matching pre-change baseline; exact issuers unchanged; zero diff on realm list, `tache` config digest, and production policy digest; public `/admin` & `/realms/master` remain closed (`404` / not routed). | Before/after SHA-256 comparison ledger + completed app sign-in results (discovery metadata alone cannot pass). |
| **V7** | **Baseline Continuity · Independent Break-Glass (`REQ-13`)** | Isolated Loopback Recovery Client | Confirm post-change break-glass readiness (from Phase 1 rotated/resealed state — or post-change isolated readback if specified on GO form) remains functional with ordinary admin sign-in unavailable, without disrupting other clients, followed by rotation/reseal if exercised. | Independent recovery remains intact after flow enforcement and Direct Grant closure. | Sealed custody digest + alert/audit reference confirming post-change independence. |

---

## 9. UTC Change Window Contract and Phased Execution Runbook

### 9.1 UTC Window Constraints (No Window Pre-Authorized Here)

- **No UTC window is scheduled or approved in this plan.** The Administrator must enter exact RFC 3339 UTC bounds (`windowStartUtc`, `windowEndExclusiveUtc`) on Section 11 after Prerequisites P1–P9 are satisfied.
- **Recommended duration:** **90 minutes** (hard maximum **120 minutes**).
- **Strict containment invariant:**
  $$\text{nowUtc} < \text{windowStartUtc} < \text{windowEndExclusiveUtc} < \min(\text{recoveryPointExpiryUtc},\; \text{stagingLockDeadlineUtc},\; \text{productionLockDeadlineUtc},\; \text{tlsCertExpiryUtc})$$
- **No silent extension or renewal:** Reaching `windowEndExclusiveUtc` before Phase 3 stops execution with zero mutations; reaching it after Phase 3 without passing V1–V7 triggers **Tier 1 Rollback** and returns **HOLD**.

### 9.2 Phased Execution Sequence

| Phase | Target Window Budget | Owner | Concrete Actions | Exit Gate (Must Pass to Advance) | Abort / Rollback Path |
| --- | --- | --- | --- | --- | --- |
| **Phase 0 · Drift & Gate Verification** | `T+00` → `T+10m` | Operator + Witness/Reviewer | Verify signed GO decision is active & unexpired; re-read `AttemptStore` `staging` & `production` heads (`holders.json`, zero stops, current epochs/fences); verify P4 recovery point freshness; verify 2/2 Keycloak (`sha256:82a77884...`) & 2/2 PG 15.15 ready; capture P3 before-state digests (`master`, `tache`, realm list, prod auth policy, public closure, app sign-in baseline). | Zero drift; all P1–P9 gates green; before-state digests sealed. | **Tier 0 Stop** (zero changes) → `HOLD`. |
| **Phase 1 · Independent Break-Glass Rehearsal** | `T+10m` → `T+30m` | Recovery Custodian + Operator + Witness | Run Section 4.3 end-to-end: verify seal, isolate recovery client (ordinary sign-in unavailable; other clients unaffected), unseal (Alert #1), authenticate `hexalith-recovery` (`200` valid / `401` wrong secret), confirm Alert #2 + audit capture, verify restoration capability/permissions, rotate secret (`200`), prove old secret `401` on both replicas, reseal, close loopback. | All 6 break-glass requirements proven and recorded. | **Tier 0 Stop** (zero `master` flow changes; reseal custody) → `HOLD`. |
| **Phase 2 · WebAuthn Policy, Flow Prep & Enrollment** | `T+30m` → `T+45m` | Administrator (Human) + Identity Owner | Keep Browser Profile A open. Set `master` WebAuthn policy (`rpId` = private host, `UV=required`, D1 policy params). Create copied `browser-admin-webauthn` (and `direct-grant-admin-disabled`) leaving built-in `browser` untouched. Enable WebAuthn Required Action for named human only; enroll primary (+ backup) authenticator on private HTTPS origin; verify credential readback and pre-switch UV authentication (Section 5.2 step 5). | Enrolled credential(s) verified with `UV=true` on exact private origin; baseline flow still untouched. | **Tier 0/1 Stop** (remove pending required action/unused flow if needed) → `HOLD`. |
| **Phase 3 · Enforce Flow & Close API Direct Grant** | `T+45m` → `T+55m` | Operator + Identity Owner | Bind `master.browserFlow = browser-admin-webauthn`; bind `master.directGrantFlow = direct-grant-admin-disabled` and set `admin-cli` (and human-usable `master` clients) `directAccessGrantsEnabled = false`. Confirm `ADMIN_EVENT` recorded ($T_1$) and both Keycloak replicas serve the enforced config. | Flow & Direct Grant bindings confirmed on **both replicas**; Browser Profile A still open as safety rail. | **Tier 1 Rollback** (rebind `browserFlow` to untouched `browser` via Profile A or `hexalith-recovery`) → `HOLD`. |
| **Phase 4 · Positive, Negative & Continuity Verification** | `T+55m` → `T+75m` | Administrator + Operator + Witness | 1. Run **V1** (and **V2**) in clean Browser Profile B.<br>2. Run **V3**, **V4**, and **V5** (console + API denials on both replicas).<br>3. Only after V1–V5 and the required pre-cleanup audit chain pass: revoke all pre-change Administrator sessions (closing Profile A), remove standing `otp` credential from Administrator account, and **re-run V1** to prove zero TOTP dependence.<br>4. Run **V6** (`tache`/app sign-ins, issuers, before/after digests, public closure) and confirm **V7** (break-glass continuity). Delete & verify absence of any temporary non-admin test account. | **V1–V7 all PASS**; redacted audit correlation chain (Records A–E) complete; zero `tache` drift. | **Tier 1 Rollback** (or **Tier 2 Containment** on lockout/unexpected access) → `HOLD`. |
| **Phase 5 · Closeout, Locks & Story 4.34 Handoff** | `T+75m` → `T+90m` | Operator + Administrator | Capture final after-state digests, complete/release `staging` and `production` `AttemptStore` attempts, archive raw evidence outside Git (`0700`/`0600`) with SHA-256 manifest, and prepare the single authenticated, redacted private receipt for [Story 4.34 `#private-reply`](tickets/story-inventory-the-existing-keycloak-server-for-staging.md#private-reply) and Backlog/2 `REQ-10/11/15`. | Locks cleanly closed; zero lingering temp resources; private receipt ready for Administrator acceptance. | Retain failed evidence; leave locks/stops reconciled per `AttemptStore` contract; return `HOLD`. |

---

## 10. Missing Evidence Inventory and Parallel Tracks

### 10.1 Evidence Missing Before This Plan Can Move From `HOLD` to `GO`

1. **Approved Factor Policy & Design Choices (D1, D2, D3)** — *Owner: Administrator & Platform Identity Owner.* Must decide AAL3 hardware FIDO2 vs AAL2 synced passkey (with written residual-risk acceptance if AAL2), 2FA vs Passwordless flow, dual-key count, and distinct human witness vs signed sole-operator exception.
2. **Private Copy of 2026-12-27 Signed Response (`fb0661dd6d3e875c`) in Platform** — *Owner: Administrator.* Needed to reconcile Platform Story 4.34 (`3b0bae54`) with Tenants Backlog/8 (historical record only; MFA flow change will supersede reuse for Check 1–4 alignment).
3. **Remaining offline recovery evidence.** The Administrator [accepted the pinned P2 rehearsal](../../decision-record-s434-administrator-mfa-record-d-result.md#administrator-acceptance). The Platform Maintainer still needs to demonstrate recovery after revocation and OTP removal, and the containment cases in [Story 4.41](tickets/story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak.md#verification).
4. **Current `master` Realm & Per-Replica Runtime Inventory** — *Owner: Administrator / Keycloak Owner.* Running image digest on **each** of the 2 Keycloak pods (`370aef56f5fff214`), all effective `master` admin role holders, all `master` clients & grant flags, current `master` event config, and before-state digests of `tache` and production authorization policy.
5. **Break-Glass Sealed Custody & Tested Alert-on-Use Mechanism** — *Owner: Recovery Custodian & Administrator.* Current sealed custody reference for `hexalith-recovery` and native recovery key, plus a concrete alerting pipeline that fires on custody unseal and `hexalith-recovery` `CLIENT_LOGIN` / `ADMIN_EVENT` (AD-6 requirement).
6. **Fresh Off-Node PostgreSQL 15.15 Recovery Point & Verified WAL-Boundary Isolated Restore** — *Owner: DBA / Recovery Owner.* Replaces expired proofs (`2026-11-30`, `2026-12-03`, `2026-12-14`, `2026-12-26`) and closes the Backlog/2 WAL-boundary gap (`recovery-point-v1.md#single-operator-restore-evidence`).
7. **Fresh `staging` + `production` Shared-Infrastructure Locks & Fences** — *Owner: Change Owner.* Replaces closed 26 Dec locks (`d07c21e6742befdd`) with active pre-mutation attempts and verified `holders.json`.
8. **Approved `REQ-12` Application Sign-In Baseline & Negative Case 2 Caller Scope** — *Owner: Administrator & Application Owners.* Names exact public applications to test before/after and approves how the non-admin caller check (V5) is executed without leaving residual accounts.

### 10.2 Separate Open Evidence (Out of Scope of MFA Change — Do Not Mix)

- **Post-MFA Fresh Check 1–4 Alignment (Story 4.34):** Because the MFA flow change invalidates `fb0661dd6d3e875c`, closing Story 4.34 after MFA passes will still require a separately authorized post-change Check 4 exact-name confirmation (if needed for 4.35) plus the remaining Story 4.34 owner evidence (staging issuer DNS/TLS/routing mapping, per-replica loaded provider JAR hashes, exchange policies, event export/retention for Story 4.39, synthetic tenant & callback ownership).
- **Remaining Backlog/2 Acceptance Gaps:** Wired & Wi-Fi pilot normal DNS/AAAA/HTTPS resolution and full browser redirect chain (`REQ-05`/`06`/`08`/`09`), plus post-activation denial proof from guest Wi-Fi, VPN, and external Internet (`REQ-07`).
- **Tenants Backlog/8 Parallel Track (Unblocked by MFA Planning):**
  - **Registry Operations (2B):** Continues independent read-only records review (`019d3e237484`, `3f18f840dc37`, ConfigMap `61004838`, effective `hexalith-legacy-publish` rights, retained sessions/API keys/groups/admin rights) in parallel.
  - **Platform Identity Publisher Exclusivity:** Remains unverified and separate from Administrator MFA.
  - **Publisher & Build Hold:** `hexalith-tenants-api-backfill` stays disabled; Tenants 8.2.0 API build request stays withheld; dependency order remains **Tenants #8 → #5 → #6 → #7 → Folders 5.13/5.14 → McpCli 6.1**.

---

## 11. Administrator GO / HOLD Decision Form

> **HOLD.** The accepted P2 result covers the offline rehearsal only. It does not complete this private form or authorize a live substitute for READ.

> **Instructions for Private Completion Outside Git:** Copy this form (or its equivalent canonical JSON projection) into the private owner-only attempt directory (`mode 0700`, file `mode 0600`) outside every Git worktree. Populate all redacted references, digests, and UTC bounds **only after Prerequisites P1–P8 are complete**. Keep raw origins, IPs, credentials, tokens, and UUIDs out of Git. Sign the completed private copy with the pinned Administrator OpenSSH key (`jpiquot@itaneo.com`, fingerprint `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`, suggested namespace `hexalith-admin-mfa-change`). **Default disposition is `HOLD`. Any unchecked gate or blank field invalidates `GO`.**

```text
================================================================================
HEXALITH PLATFORM — ADMINISTRATOR DECISION FORM (GO / HOLD)
Change: Phishing-Resistant Administrator MFA on Shared Keycloak (master realm)
Plan Reference: plan-s434-administrator-mfa-execution-and-recovery.md (2026-12-27)
================================================================================

A. DECISION METADATA & TARGET BINDING (Private Custody Copy Only)
--------------------------------------------------------------------------------
Decision Reference ID:             [                                          ]
Decision Date/Time (UTC):          [ YYYY-MM-DDTHH:MM:SSZ                     ]
Administrator Principal:           jpiquot@itaneo.com
Pinned SSH Key Fingerprint:        SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk
Target Installation Digest SHA256: [                                          ]
Private HTTPS Origin Ref (No raw): [ ref:protected-access-brief-v9 / digest   ]
Private Evidence Destination Ref:  [ ref:outside-git-0700-directory           ]
Reconciled 2026-12-27 Reply Ref:   fb0661dd6d3e875c (superseded upon flow write)

B. ARCHITECTURAL & POLICY SELECTIONS (Confirm Recommended Defaults or Override)
--------------------------------------------------------------------------------
D1 · Approved Factor Policy (NIST SP 800-63B-4):
  [ ] Option A (Recommended) — 2x Hardware-bound FIDO2 / AAL3 (cross-platform,
        non-exportable, UV=required, avoidSameAuthenticatorRegister=true)
        Primary + Sealed Backup Hardware Key count: [ ] 2 (Recommended)  [ ] 1
  [ ] Option B (Override only if hardware keys unavailable) — Synced Passkey /
        AAL2 (UV=required; single-vault guard confirmed below — master password
        NOT stored in same cloud vault as passkey; hardware follow-up date set)
        Single-vault separation confirmed: [ ] Yes    Hardware follow-up: [    ]

D2 · Keycloak master Browser Flow & API Direct Grant Closure:
  [ ] Option A (Recommended) — Password + WebAuthn 2FA (webauthn-authenticator
        REQUIRED, OTP DISABLED, Condition-user-configured removed) + Direct Grant
        closed (admin-cli directAccessGrantsEnabled=false + Deny Access flow)
  [ ] Option B (Override) — Passwordless Passkey (webauthn-authenticator-
        passwordless REQUIRED, requireResidentKey=Yes) + Direct Grant closed
  Target Browser Flow Name:        [ browser-admin-webauthn                   ]
  Target Direct Grant Flow Name:   [ direct-grant-admin-disabled              ]
  Pre-Switch Verification Mode:    [ ] Canary account-console (if enabled)
                                   [ ] Profile A / Profile B overlap (fallback)
  Audit Method (Adopted):          [ ] Built-in master User+Admin Events +
                                       structural flow binding (+ built-in amr
                                       mapper if clean in P2; zero custom JARs)
  Reviewed Flow/Policy Bundle SHA: [ sha256:...                               ]

D3 · Rehearsal Witnessing Model:
  [ ] Option A — Distinct Human Witness named in Section E (if available)
  [ ] Option B (Recommended for sole operator) — Sole-Operator Technical Witness
        Exception (deterministic capture + immutable SHA-256 ledgers + Codex
        offline technical verification; residual risk accepted below)

Negative Case 2 (Non-Admin Caller V5) Approved Scope:
  [ ] Existing verified non-admin master principal (if present in P3): [      ]
  [ ] (Recommended if master has no non-admin user) One temporary zero-role
        master test user (created, verified 403 on console+API, deleted with 404
        proof inside this UTC window) + cross-realm tache token check

C. MANDATORY PRE-EXECUTION GATE CHECKLIST (ALL MUST BE [X] FOR GO)
--------------------------------------------------------------------------------
  [ ] P1 · Factor policy (D1–D3), rpId, UV=required, and flow/client JSON frozen
           Digest: [ sha256:...                                               ]
  [ ] P2 · Isolated Keycloak 26.7.4 + PG 15.15 rehearsal PASSED (enrollment, UV,
           API Direct Grant denial, audit fields, post-26-Dec recovery transport,
           break-glass flow restoration + rotation, Tier 1 rollback)
           Rehearsal Receipt SHA256: [                                        ]
  [ ] P3 · Current baseline verified: 2/2 Keycloak pods exact digest 82a77884...,
           2/2 PG 15.15 ready, all master admins/clients/flows inventoried,
           tache + prod auth policy before-state digests sealed
           Baseline Digest SHA256:   [                                        ]
  [ ] P4 · Fresh off-node encrypted PG 15.15 recovery point & verified isolated
           WAL-boundary restore PASSED and valid past windowEndExclusiveUtc
           Recovery Point Ref & Expiry UTC: [              / YYYY-MM-DDTHH:MMZ]
           Isolated Restore Receipt SHA256: [                                 ]
  [ ] P5 · Both AttemptStore locks (staging + production, shared-infrastructure)
           acquired, zero active stops, distinct fence receipts, holders.json verified
           Staging Attempt / Epoch / Fence SHA:    [          /     /         ]
           Production Attempt / Epoch / Fence SHA: [          /     /         ]
  [ ] P6 · Break-glass age-encrypted offline custody seal verified, post-26-Dec
           loopback transport confirmed, and lightweight log/event watcher
           alert-on-use configured for private notification channel
           Age Seal Ref & Watcher/Alert Dest Ref:  [            /             ]
  [ ] P7 · Private audit archive destination ready & REQ-12 app sign-in baseline
           list frozen
           Baseline App List Ref:    [                                        ]
  [ ] P8 · 2026-12-27 signed response (fb0661dd6d3e875c) privately archived in
           Platform Story 4.34 custody
  [ ] P9 · Zero-touch exclusions verified (tache, public routes, LAN DNS,
           hexalith-staging lookup/creation, Zot, Tenants publisher untouched)

D. AUTHORIZED UTC CHANGE WINDOW (Strict Bounds — No Auto-Renewal)
--------------------------------------------------------------------------------
Window Start (UTC):                [ YYYY-MM-DDTHH:MM:SSZ                     ]
Window End Exclusive (UTC):        [ YYYY-MM-DDTHH:MM:SSZ                     ]
Max Total Duration (<= 120 min):   [     minutes                              ]
Earliest Prerequisite Expiry UTC:  [ YYYY-MM-DDTHH:MM:SSZ                     ]
  (Must satisfy: Window End Exclusive < Earliest Prerequisite Expiry)
Permitted Writes (Closed Set):
  1. master WebAuthn policy + named-human WebAuthn Required Action
  2. master custom flows (browser-admin-webauthn, direct-grant-admin-disabled)
  3. master browserFlow & directGrantFlow bindings + admin-cli direct grant off
  4. hexalith-recovery post-rehearsal secret rotation (mandatory)
  5. Pre-change admin session revocation & standing OTP credential removal
     (ONLY after V1–V5 pass)
  6. Temporary non-admin test account create/delete (ONLY if checked in Section B)
  7. Tier 1 rollback / Tier 2 containment on any stop trigger

E. ACCOUNTABLE ROLES
--------------------------------------------------------------------------------
Administrator (Decision Authority): jpiquot@itaneo.com
Platform Identity Owner:            [                                         ]
Operator (Change Executor):         [                                         ]
Witness / Technical Reviewer:       [                                         ]
Recovery / Break-Glass Custodian:   [                                         ]
Rollback & Containment Owner:       [                                         ]
DBA / Backup-Restore Owner:         [                                         ]

F. PRESERVED HOLDS & EXPLICIT EXCLUSIONS (Mandatory)
--------------------------------------------------------------------------------
  [X] Keep hexalith-tenants-api-backfill DISABLED and build request WITHHELD.
  [X] NO staging realm lookup or creation (hexalith-staging) in this window.
  [X] NO Story 4.35, 4.38, 4.39, 4.14 Stage 1, Zot, or Tenants operations.
  [X] NO edits to tache, public routes, LAN DNS, or Keycloak container images.
  [X] NO database rewind; Tier 1 forward flow rebind / Tier 2 containment only.
  [X] NO credentials, tokens, private origins, raw logs, or UUIDs committed to Git.
  [X] Registry Operations 2B records review continues independently in parallel.

G. ADMINISTRATOR DISPOSITION & SIGNATURE
--------------------------------------------------------------------------------
Disposition (Select One — Default HOLD):
  [ ] HOLD — Execution withheld. Named blocking gates / owners:
      ________________________________________________________________________
      ________________________________________________________________________

  [ ] GO — Authorize strictly bounded execution within Section D UTC window,
      contingent on Phase 1 break-glass rehearsal passing BEFORE Phase 3
      enforcement, and immediate Tier 1 rollback / HOLD on any failed check
      or stop trigger.

Residual Risk Acceptance (Required if D1=Option B and/or D3=Option B):
  ____________________________________________________________________________
  ____________________________________________________________________________

Administrator Name / Principal:    jpiquot@itaneo.com
Signed At (UTC):                   [ YYYY-MM-DDTHH:MM:SSZ                     ]
Detached Signature File:           [ <decision-file>.sig (ssh-keygen -Y sign) ]
Signing Namespace:                 hexalith-admin-mfa-change
================================================================================
```
