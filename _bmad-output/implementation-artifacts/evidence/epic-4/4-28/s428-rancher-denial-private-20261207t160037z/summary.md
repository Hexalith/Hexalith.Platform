# Story 4.28 signed private-non-allowlisted Rancher network denial capture

**Guest Wi-Fi DNS returned `NXDOMAIN` for `rancher.mgmt.hexalith.com` while the paired positive control succeeded.** From an isolated laptop on a separate private RFC 1918 Guest Wi-Fi subnet outside the allowlisted `/24` LAN (zero VPN, zero proxy, zero `/etc/hosts` or split-DNS overrides, zero static `10.250.28.*` routes, and zero pinned Rancher CA in Windows Trusted Root stores), the signed capture ran within the UTC window with zero mutations and independently read back all five encrypted receipts. [Sanitized result](result.json)

| Check | Observed outcome |
| --- | --- |
| Positive control DNS (`example.com.` via bound resolver) | `NOERROR` (2 public IPv4 `A` answers) |
| Positive control HTTPS (`https://example.com/`, system CA, no redirects/credentials) | TCP connected, system TLS verified, HTTP `200` (577 bytes) |
| Target DNS (`rancher.mgmt.hexalith.com.` via same bound resolver) | `NXDOMAIN` (0 answers) |
| Target route / TLS / HTTP | Not attempted (`not-attempted-dns-absent`, 0 Rancher HTTP requests) |

The signed decision (`hexalith-rancher-network-denial`, `9ba2851a…`) is spent. This proves lack of DNS reachability from an isolated private non-allowlisted network paired with a working positive control — not direct IP firewall drop counters or application authorization. Fresh Keycloak MFA browser login, authenticated unentitled principals, preservation, and a running fenced restore remain independently scoped. Story 4.28, staging, and G1 remain open.
