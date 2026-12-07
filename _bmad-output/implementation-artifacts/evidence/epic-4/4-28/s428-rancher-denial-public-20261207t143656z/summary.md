# Story 4.28 signed independent-public Rancher network denial capture

**Public DNS returned `NXDOMAIN` for `rancher.mgmt.hexalith.com` while the paired public positive control succeeded.** From an isolated laptop on cellular 5G (zero VPN, zero proxy, zero `/etc/hosts` or split-DNS overrides, zero static `10.250.28.*` routes, and zero pinned Rancher CA in Windows Trusted Root stores), the signed capture ran within the UTC window with zero mutations and independently read back all five encrypted receipts. [Sanitized result](result.json)

| Check | Observed outcome |
| --- | --- |
| Positive control DNS (`example.com.` via bound resolver) | `NOERROR` (2 public IPv4 `A` answers) |
| Positive control HTTPS (`https://example.com/`, system CA, no redirects/credentials) | TCP connected, system TLS verified, HTTP `200` (577 bytes) |
| Target DNS (`rancher.mgmt.hexalith.com.` via same bound resolver) | `NXDOMAIN` (0 answers) |
| Target route / TLS / HTTP | Not attempted (`not-attempted-dns-absent`, 0 Rancher HTTP requests) |

The signed decision (`hexalith-rancher-network-denial`, `6f8dcaaa…`) is spent. This proves lack of public DNS reachability from the independent cellular 5G vantage paired with a working positive control — not application authorization or private non-allowlisted network denial. The private non-allowlisted vantage, fresh Keycloak MFA browser login, authenticated unentitled principals, preservation, and a running fenced restore remain independently scoped. Story 4.28, staging, and G1 remain open.
