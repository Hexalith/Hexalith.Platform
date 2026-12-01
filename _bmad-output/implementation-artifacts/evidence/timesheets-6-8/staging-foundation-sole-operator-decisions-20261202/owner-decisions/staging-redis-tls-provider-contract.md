# Staging Data Services Native-TLS Provider Contract

- **Approved by:** Sole contributor and operator (`apply recommended`, 2026-12-02)
- **Scope:** Story 4.14 / Timesheets Story 6.8 offline staging foundation candidate (`network.dataServices`)
- **Live acceptance:** `false` (architectural/network provider contract only; exact Redis image digest, TLS CA/SAN certificate issuance, ACL/Secret delivery under Story 4.15, and live TLS handshake / plaintext-denial proof remain mandatory Stage 7/8 runtime gates)

## Approved Staging Data Services (`hexalith-staging-data`)

Two independent single-replica, persistent AOF, native-TLS-only Redis StatefulSets provide separate state and credential boundaries:

| `name` | Server `podLabels` (`hexalith-staging-data`) | Client `clientPodLabels` (`hexalith-staging`) | `tlsPort` | `nativeTlsRequired` | Boundary Purpose |
| --- | --- | --- | ---: | --- | --- |
| `timesheets-readmodels-redis` | `{"app.kubernetes.io/name": "timesheets-readmodels-redis"}` | `{"app.kubernetes.io/name": "timesheets"}` | `6379` | `true` | Dedicated Timesheets read-model state store (`state.redis`, `keyPrefix: none`, `actorStateStore: false`, `enableTLS: true`). Client selector matches `eng/timesheets-deployment/chart/templates/_helpers.tpl`. |
| `eventstore-catalog-redis` | `{"app.kubernetes.io/name": "eventstore-catalog-redis"}` | `{"hexalith.com/catalog-client": "true"}` | `6379` | `true` | Independent EventStore routing-authority state store (`hexalith.io/component-role: eventstore-routing-authority-v1`, `keyPrefix: name`, `actorStateStore: false`, `enableTLS: true`). Separate client label scopes access strictly to explicitly labeled catalog participants. |

## Mandatory Native-TLS & Isolation Requirements

1. **TLS-only transport:** Both Redis instances must disable plaintext listeners (`--port 0 --tls-port 6379`), require TLS 1.2+ with verified CA/SAN certificates, and reject plaintext connections.
2. **Restricted pod & storage posture:** Non-root restricted Pod Security (`runAsNonRoot: true`, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem: true`, `capabilities.drop: [ALL]`), staging priority `hexalith-staging` (`-1000`, `Never`), and dedicated `hexalith-staging` PVCs (`Retain`, `WaitForFirstConsumer`, XFS `prjquota`, LUKS2-encrypted staging mount).
3. **Separate credentials & ACLs:** Distinct ACL users and distinct namespace-local Secret references delivered through Story 4.15; no shared password or shared Redis database between read-models and catalog authority.
4. **Runtime qualification boundary:** Policy port allowances (`TCP/6379`) do not terminate or prove TLS. Stage 8 requires independent observer proof of certificate/SAN validation, ACL enforcement, plaintext denial, cross-peer denial, and AOF/off-host restore continuity.
