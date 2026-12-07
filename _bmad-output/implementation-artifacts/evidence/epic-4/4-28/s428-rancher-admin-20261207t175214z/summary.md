# Story 4.28 signed allowlisted-administrator Rancher access capture

**Private TLS 1.3, fresh Keycloak MFA browser login, and all three read-only Rancher API/proxy checks passed on the allowlisted workstation.** With Windows Current User Trusted Root trust verified for the pinned P4 Rancher CA (`1` Current User match, `0` Local Machine matches), the signed capture ran within the UTC window with zero mutations, zero exported credentials, and independent readback of all seven encrypted receipts. [Sanitized result](result.json)

| Check | Observed outcome |
| --- | --- |
| Live pinned-CA TLS handshake (`rancher.mgmt.hexalith.com:443`) | `TLSv1.3`, hostname and pinned CA verified, peer leaf DER SHA-256 `87bd7735…` (matches P4 `tls.crt`) |
| Fresh private browser Keycloak MFA login | Secure TLS lock at `https://rancher.mgmt.hexalith.com`, `Browser with 2FA` completed at `https://auth.tache.ai/realms/tache` (`rancher-mgmt`), `hexalith-node1` / `node1` visible `Active`, `0` mutations |
| `GET /v3/clusters/c-ncwst` (normally issued `R_SESS`, no redirects/retries) | HTTP `200` (9,025 bytes): `id=c-ncwst`, `name=hexalith-node1`, `state=active`, `driver=imported`, `v1.36.7` |
| `GET /v3/clusters/c-ncwst/nodes` | HTTP `200` (5,416 bytes): `1` node, `node1` (`state=active`) |
| `GET /k8s/clusters/c-ncwst/api/v1/namespaces/kube-system` | HTTP `200` (1,797 bytes): `Namespace/kube-system`, UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557` |

The signed decision (`hexalith-rancher-admin-access`, `3d97da58…`) is spent. Proxy success confirms Rancher proxy visibility only and is not independent native workload access proof. Unentitled authenticated principals, Keycloak outage drill, post-import preservation/smoke, AC10 and historical P2/P8 dispositions, and a running fenced restore remain independently scoped. Story 4.28, staging, and G1 remain open.
