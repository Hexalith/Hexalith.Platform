# Story 4.28 signed Whisker resolver and transport check

**Disposition — held at TCP classification. Transport reachability only. Live `TC=1` fallback remains unproven.** The Administrator's detached signature for `s428-whisker-dig-timeout-20261205t161002832230z` verified against the pinned key within the approved UTC window (`2026-12-05T16:10:00Z` to `2026-12-05T17:10:00Z`). From `16:32:42` to `16:32:51` UTC on `2026-12-05`, the attempt issued **5 authenticated HTTPS GETs** against the direct native Kubernetes API and **1 pinned-host SSH session** (`8.962s` elapsed, `1,550` bytes stdout, `0` bytes stderr), sending **1 standalone UDP query** and **1 standalone direct TCP query** with **zero mutation requests and zero retries**. All **7 encrypted records** passed independent readback in private custody, and all **6 operation ciphertext digests** matched the recorded outcome.

| Check | Observed result |
| --- | --- |
| Cluster identity (GET 1) | HTTP `200`; `kube-system` matched accepted UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557`. Verified before later reads. |
| Bound Whisker Pod (GET 2) | HTTP `200`; exact bound Pod UID, `node1`, `k8s-app=whisker`, service account `whisker`, `ClusterFirst` with no DNS override, and pinned `whisker-backend` image digest and `containerID` matched. |
| Calico tier order (GET 3) | HTTP `200`; complete applicable tier order matched, `platform-whisker-dns` was absent, and proposed order `90` remained ahead of `calico-system` at order `100` with default `Deny`. |
| Whisker policy rules (GET 4) | HTTP `200`; `calico-system.whisker` matched the retained rules. |
| Proposed policy name (GET 5) | HTTP `404` object-level `NotFound` for `platform-whisker-dns.whisker-to-nodelocal`. |
| Host pin, tools and process identity | Strict SSH host-key verification, all 8 pinned host tool SHA-256 checks, privileged-shell readiness gate, and exact container/process correlation (`410`-byte compact CRI projection) passed. |
| Running resolver | Matched `169.254.25.10` in the running `whisker-backend` process `/etc/resolv.conf`. |
| Standalone UDP 53 (`+notcp +ignore`) | Live recorded outcome: `tool-timeout` (`dig` exit `9`, `321`-byte frame, timeout diagnostic, no DNS reply). Released the independently bound direct TCP stage. |
| Standalone direct TCP 53 (`+tcp`) | Live recorded outcome: `inconclusive` (`stopReason: tcp-dns-inconclusive`). Completed within budget with `dig` exit `9`, empty stderr, `145`-byte frame containing BIND dig's TCP timeout diagnostic with parenthesized target address, and no DNS reply. |

**Offline replay note (2026-12-05).** After updating [the local timeout classifier](../../../../../../eng/cluster-management/whisker_dns_timeout.py) to accept BIND dig's exact `address#port(address)` TCP timeout target and enforce strict line/type/argument boundaries, read-only offline replay of the verified encrypted host receipt classified both the UDP frame (`321` bytes, exit `9`) and direct TCP frame (`145` bytes, exit `9`) as in-budget `tool-timeout` with no DNS reply while rejecting cross-transport classification.

These results cover **transport reachability only. Live `TC=1` fallback remains unproven.** A timeout does not identify which rule, if any, blocked the reply and does not prove enforcement of the unapplied [Whisker DNS proposal](../s428-calico-order-20261205t083342z/whisker-dns-proposal.md). The approval is spent, and the offline replay does not revise the historical stop. Local baseline acceptance, Calico network-policy equivalence, policy rollout, placement, VM allocation, Rancher installation or registration, staging, and G1 remain held.

## Evidence bindings

- Approval decision (`approval.json`) SHA-256 `b6f1a899198622053f82f349f0093e90236d08c0b764cdef2be8352360d365db`
- Administrator detached signature (`approval.json.sig`) SHA-256 `76bf1d7f4585dac46aae7e00adbac7205ba6b339a6b9d74e26978d7de84acd03`
- Encrypted attempt input (`input.json.age`) SHA-256 `4a6caa558d98d60ef1e5dbe95f46b3e4d7c2ffab91bbd9f87199bfdb7213c48c`
- Encrypted procedure (`procedure.json.age`) SHA-256 `9bc2ebcdea0a835d424cb7bd17bfeaf7285e3efa96dc4f73b79e27a92691efe5`
- Exact executor (`run-exact.py`) SHA-256 `b53e7ceadf3c1375a69d61d904bea05aaffb0f2f4cdd6559fcb76b3ce1b9c686`
- Encrypted API receipt 1 (`kube-system` identity) SHA-256 `f72a8f10f7edf8077fea1819b5ac4795aaaefa170230932e913f543efe00db4d`
- Encrypted API receipt 2 (bound Whisker Pod) SHA-256 `bcd8012506b5e08377fc5cbf1b45d2d1f90e7252361b54f62e3b5d79b514acb4`
- Encrypted API receipt 3 (Calico tiers) SHA-256 `b29cac5fde2ab8744676635eab1077d79ff6dc11a71b1ce5806ff6d7b0703e23`
- Encrypted API receipt 4 (`calico-system.whisker` policy) SHA-256 `ea986dab69e19154ce2cb943473b76cf36d2b79715ceb74f3d69cf2349044e84`
- Encrypted API receipt 5 (`platform-whisker-dns.whisker-to-nodelocal` 404) SHA-256 `aeab55eb0ce4634d999fe8558cf1bae8792cf91f220ad35df28d5cca376a87f8`
- Encrypted host session receipt (`host.json.age`) SHA-256 `6c8afe21ee147ea4562060835c7440eb02ee3fb36e9884f7cacde02b78642352`
- Encrypted outcome record (`outcome.json.age`) SHA-256 `50d071dea2217f81a23cc05f1a1d3566354354f58893cd120600061b5c6767eb`

The encrypted attempt, raw responses, resolver lines, and private bindings remain in owner-only custody. This sanitized summary does not accept Story 4.28.
