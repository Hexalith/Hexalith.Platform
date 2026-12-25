---
id: 1
type: story
title: "Serve 46 private LAN names on node1 within 32 MiB RSS"
okrs: []
invariants: []
context:
  - _bmad-output/initiative-platform/initiative-platform.md
  - eng/staging-foundation/POST-428-ADMINISTRATOR-HANDOFF.md
after: []
refined: false
hitl: true
risk: high
---

# Serve 46 private LAN names on node1 within 32 MiB RSS

## Description

Clients on the main LAN can query SmartDNS on `192.168.1.30` for the 46 approved names. The Freebox remains the resolver for other queries. The Administrator confirms the main LAN source ranges from the network configuration and checks the answers directly from a pilot workstation. No change to client settings is needed for this test.

## Requirements

- **REQ-01 — Listener.** WHEN started, SmartDNS shall listen for DNS only on `192.168.1.30:53` over UDP and TCP.
- **REQ-02 — Access.** IF a query originates outside the approved main LAN ranges, THEN the service shall deny resolution.
- **REQ-03 — IPv4.** WHEN an allowed client requests A for an exact inventory name, the service shall return only `192.168.1.30`.
- **REQ-04 — Private destinations.** WHEN an allowed client requests AAAA or HTTPS for an exact inventory name, the service shall return NOERROR with an empty answer section.
- **REQ-05 — Local handling.** WHEN an inventory query matches REQ-03 or REQ-04, the service shall answer locally without consulting an upstream resolver.
- **REQ-06 — Forwarding.** WHEN any other permitted query misses the cache, the service shall use only the Freebox at `192.168.1.254` as its upstream.
- **REQ-07 — Fidelity.** WHEN the Freebox answers a forwarded query, the service shall preserve the response code and answer records apart from normal TTL aging.
- **REQ-08 — Memory.** WHEN the workload below finishes on the target, the service shall use at most 32 MiB of resident memory (32,768 KiB RSS).
- **REQ-09 — Conflict.** IF either required socket is unavailable, THEN the installer shall stop without displacing any existing listener.
- **REQ-10 — Invalid inventory.** IF the input file does not match the approved inventory digest in Notes, THEN the installer shall leave the existing configuration unchanged.
- **REQ-11 — Cluster continuity.** WHILE the LAN service runs, the existing pod DNS path shall continue to resolve the Kubernetes service checked before installation.
- **REQ-12 — Recovery.** WHEN the operator rolls back, the host shall return to its recorded pre-installation DNS state.

## Invariants & Boundaries

- Preserve the host resolver, NodeLocal DNSCache, CoreDNS, public DNS, router settings, DHCP, workstation overrides and application routing. No change to Keycloak access.
- Match DNS names case-insensitively with or without a final dot. No wildcard, implicit descendants or extra administration name. Keep the inventory and client network details outside Git.
- Confirm actual LAN source ranges before enabling the listener. Never infer a subnet from the host address. Check that the Freebox does not forward back to this service.

## Verification

| Case | Input or condition | Observable outcome and check |
| --- | --- | --- |
| REQ-01, REQ-02 | Inspect socket ownership after a service restart. Query from an allowed pilot and a controlled excluded source using both transports. | SmartDNS owns only the requested DNS listeners. The pilot gets answers. The excluded source gets refusal or no response, with no upstream request. |
| REQ-03–05 | Query A, AAAA and HTTPS for all 46 names over UDP and TCP. Repeat with the upstream unavailable in isolation. | Each pass yields 92 private A answers and 184 empty NOERROR answers. The test upstream receives zero matching questions. |
| REQ-06, REQ-07 | Use a controlled upstream for MX and TXT on the listed apex, unlisted descendants in both domains, unrelated names, multiple A records, HTTPS hints and NXDOMAIN. Compare cold and repeated answers. | Records and result codes match. On the target, compare a permitted unlisted name with a direct Freebox query. Confirm the sole upstream from configuration. |
| REQ-06 | In isolation, stop the test upstream and request a new unlisted name. | The lookup fails. Outbound test traffic shows no attempt to use another resolver. |
| REQ-08 | With the 46 rules loaded, issue 1,000 distinct uncached A queries sequentially over UDP against a controlled test zone with positive answers. | Record the idle RSS and the total RSS of the service processes 250 ms after the final answer. The latter is at most 32,768 KiB. Exclude the load generator and test upstream. |
| REQ-09, REQ-10 | Rehearse each busy socket, a missing name, an extra name, a changed address and a substituted name with 46 unique names in isolation. | Each case stops before activation. A file with the same count but a different digest is rejected. Original sockets and DNS settings match the baseline. |
| REQ-11, REQ-12 | Compare host resolver settings, pod nameservers, NodeLocal forwarding to CoreDNS and the same service lookup before activation, after service restart and after a rehearsed rollback. | The path and lookup match the baseline throughout. Rollback removes the added listener and restores prior DNS settings. |

Verify: From the pilot workstation, explicitly query `192.168.1.30` for one listed name using A over UDP then TCP. Check the same name for AAAA and HTTPS. Compare an unlisted sibling with the Freebox. A browser visit alone cannot establish which resolver answered.

## References

- Hosting — [_bmad-output/initiative-platform/initiative-platform.md](../initiative-platform/initiative-platform.md#L118), Hosting.
- Existing DNS path — [eng/staging-foundation/POST-428-ADMINISTRATOR-HANDOFF.md](../../eng/staging-foundation/POST-428-ADMINISTRATOR-HANDOFF.md#L242), NodeLocal DNSCache and CoreDNS.
- Network access — [RFC 5358, section 4](https://www.rfc-editor.org/rfc/rfc5358.html#section-4).
- Service hints — [RFC 9460, section 7.3](https://www.rfc-editor.org/rfc/rfc9460.html#section-7.3).
- SmartDNS configuration — [Exact matching](https://pymumu.github.io/smartdns/en/config/domain-address/) and [response handling](https://pymumu.github.io/smartdns/en/configuration/).

## Notes

- Decision: On 2026-12-25 the Administrator selected a LAN service on node1 with the Freebox upstream for this proposal, replacing the earlier Freebox-only design. The 46 exact names and private IPv4, AAAA and HTTPS behavior come from the same decision. The RSS limit applies after 1,000 distinct queries.
- Decision: On 2026-12-25 the Administrator requested comparison and story preparation only. Installation requires a separate start decision.
- Decision: On 2026-12-25 the Administrator approved SmartDNS for the LAN resolver on node1. It had the lowest median RSS among the configurations that passed all isolated checks (10.3 MiB after load). Target verification remains pending.
- Assumption: The first delivery ends with direct pilot checks. Advertising the resolver to clients remains outside this draft.
- Input: Match the private 2026-12-25 inventory `DNS-LAN-46-noms-2026-12-25.hosts` (SHA-256 `db29e541d7e288094c64d9e43050506b67501d34be172c9b22df5f8d7ffe3045`). Validate 46 unique names, each mapped to the requested address.
- Risk: High because a wildcard listener or forwarding loop could disrupt a shared Kubernetes host. As an additional check, verify the Administrator can still reach the cluster through the existing independent management path after rollback.
