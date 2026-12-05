# Isolated Whisker DNS fallback lab

This lab checks whether the retained Calico Whisker backend uses a TCP DNS answer after a truncated UDP reply. It tests the pinned linux/amd64 image, in its image-selected resolver mode, against an isolated synthetic DNS and Goldmane fixture. It does not access a cluster, run Story 4.28 validation, or qualify the live DNS policy. The [test design](../RANCHER-WHISKER-DNS-TEST-DESIGN.md) defines the attribution standard.

From a clean source revision on a Linux amd64 host with Docker, Python 3, OpenSSL and `run-with-temp`, pass a new evidence directory. Docker must support isolated bridge gateway mode through the local Unix socket. Public immutable images and checksum-pinned wheels are staged before any test case. The runner creates a detached disposable worktree and
uses no external network during the cases.

```bash
eng/cluster-management/whisker-dns-lab/run-lab.sh \
  _bmad-output/lab-evidence/whisker-dns-fallback/new-run
```

Each case starts a private, IPv4-only bridge with no published ports and exactly two endpoints. The passive observer binds to the client-side interface before the original backend command starts in that namespace. The observer never sends a lookup. It retains only decoded DNS and connection metadata. The test resolver cannot forward queries, and the fixture sends exactly one HTTP request by numeric IP after the backend begins listening. Neither the CA nor any private key, raw packet, daemon output, or HTTP response body is retained.

The trigger uses the pinned backend's plain HTTP listener. Whisker passes TLS files to the server setup but calls `ListenAndServe`, which serves plain HTTP. It does not call `ListenAndServeTLS`. The trigger is direct and the separate Goldmane List call still requires mTLS. [Tagged Whisker startup](https://raw.githubusercontent.com/projectcalico/calico/v3.32.4/whisker-backend/cmd/app/app.go) · [Tagged server implementation](https://raw.githubusercontent.com/projectcalico/calico/v3.32.4/lib/httpmachinery/pkg/server/server.go)

The observer allows four seconds for Docker's virtual links to settle before binding. Whisker remains stopped during setup. Once active, the observer rejects any unexpected frame, including IPv6.

The three cases use fresh containers, certificates and networks. A successful lab needs all three dispositions to pass. In particular, the truncation case must show the UDP and TCP pairs, the mTLS List call from the matching connection, and the synthetic flow marker in the HTTP response. The missing-answer control can pass without an observed TCP query and cannot prove fallback. A missing required observation, unexpected traffic, capture loss or deadline breach leaves the report at **TCP fallback not proven**.

The result includes one JSON file per case, `summary.json` and `SHA256SUMS`. Check the recorded preflight, wire timestamps, disposition and cleanup fields. Network and container identities are disposable. The pinned image layers can remain in the local Docker cache.

Run the fixture-only tests without Docker or external traffic:

```bash
run-with-temp python3 -B -m unittest discover \
  -s eng/cluster-management/whisker-dns-lab -p 'test_*.py' -v
```
