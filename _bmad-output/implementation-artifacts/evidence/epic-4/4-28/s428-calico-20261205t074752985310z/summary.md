# Story 4.28 Calico follow-up

**Disposition — stopped on API-server policy drift. Configuration equivalence and placement remain held.** The Administrator approved the four-path read-only follow-up in conversation. On 2026-12-05 at 07:47:53 UTC the attempt issued two authenticated HTTPS GETs to the pinned direct native API. Both returned HTTP 200, and their encrypted receipts passed independent readback. The first matched the accepted cluster UID. The second verified presence of `calico-system.apiserver-access` in the `calico-system` tier with the expected Tigera operator owner. No retry or additional request followed.

The [signed retirement result](../../4-27/s427-accept-20261130t1623z/result.json) binds the encrypted legacy policy export. Its `allow-apiserver` NetworkPolicy declared ingress on TCP 5443 only and did not govern egress. The live replacement declares broader ingress on TCP 443, 5443, 8080 and 10443 for all IPv4 and IPv6 sources and adds explicit egress rules. The two selectors matched the same two API-server Pods in the [retained discovery](../s428-native-20261205t072931z/summary.md), not a newly read Pod inventory. The [signed upgrade closeout](../../4-1/20261202t1310z-hop2/summary.md) binds the Calico postflight's replacement name but does not establish approval of those additional ingress allowances.

The observed difference is in declared policy, not proof that the added ports are listening or reachable, or that application isolation has failed. Goldmane and Whisker were not read because the attempt stopped on the first rule mismatch. Effective policy ordering, companion policies and packet-level enforcement were not tested. No SSH, probes, mutations, VM allocation, Rancher installation or registration occurred.

## Evidence bindings

- Encrypted approved scope SHA-256 `4ae19b45207c80b75dc064302dc6d07009e2a0dc56b02ea3a31d8cfc5e4a2abd`
- Encrypted cluster identity receipt SHA-256 `8fc7aacc355aed6faa28618f7fe1466d011e0b9e91ac35413cd54a1284315d84`
- Encrypted API-server policy receipt SHA-256 `2c176eac4a91a201ab4d1e31250894e076b4eb99da7b0ad632b531e29c0a87ec`
- Encrypted capture outcome SHA-256 `8fe947655ed41e8f3e7eb8408800b86a10faad4c388c4893efee969d7c2dc0cb`

The exact scope, raw responses and private input bindings remain in owner-only custody.
