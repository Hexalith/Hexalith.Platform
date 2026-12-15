# Story 4.14 · Certificate fencing feasibility

**Isolated experiment only. Stage 1 held.** Read the [sanitized results](result.json) alongside the [Administrator custody review](../README.md).

The experiment used the cached Kubernetes v1.36.7 API server, etcd and Python images. All test components shared a loopback-only network namespace. The lab had its own temporary CA and synthetic identities. No published ports, external connections, live credentials or live target were used. Cleanup removed the test containers, data and keys.

## What was measured

Every identity attempted a native self-review and a read of the default namespace. A synthetic grant made the read succeed before the restriction. The test authorizer was placed before Node and RBAC. Its selection was limited to the four synthetic retired usernames with the specified certificate identifiers or missing or ambiguous identifier metadata. The four healthy matches were checked by both username and full certificate fingerprint. Missing or ambiguous metadata handling was not independently exercised.

| Phase | Four retired certificates, eight requests | Six controls, twelve requests |
|---|---|---|
| Baseline | All succeeded | All succeeded |
| Restriction active | Eight explicit HTTP 403 denials | All succeeded |
| Authorizer unavailable | Eight HTTP 500 errors | All succeeded |
| Authorizer restored | Eight explicit HTTP 403 denials | All succeeded |

The controls were an Administrator, an unrelated user, a replacement certificate with the same username as the retired shared certificate, and fresh shared, environment and observer identities. No fresh application identity was issued. Each successful self-review checked the exact authenticated username and certificate fingerprint.

**Outage finding.** The original expectation of explicit denial during an outage failed. Eight server errors correlated with eight refused connections to the stopped lab webhook. None of the tested retired requests succeeded. An error is inconclusive for verification. The final harness records this outcome separately and requires explicit denials again after recovery.

## Limits and next decision

The test covered only two API operations and a running, synthetic authorization policy. It did not revoke certificates, establish current production custody, demonstrate all request paths, or establish that a shared control plane can be changed without interruption. The webhook is a lab fixture. Do not deploy it.

Before considering any live proposal, rehearse a controlled configuration transition and recovery from invalid configuration, verify that independent Administrator access survives, and define the evidence that will demonstrate enforcement for each original fingerprint without using retired keys. Include how to detect drift and how to stop on missing data, server errors or a failed control. Keep the three-principal issuance decision, full target observation, recovery attestation and Stage 1 signature separate.

## Reproduction within an authorized disposable lab

The [runner](run.py) pins the three local image IDs, creates temporary keys, orchestrates the phases and checks cleanup. It uses the [synthetic client](probe.py) and [test-only denial responder](deny.py). The receipt includes their SHA-256 digests. The following command prints a new result to standard output and preserves the retained result.

```sh
run-with-temp python3 -B _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/lab/run.py
```

## Transition and recovery rehearsal · Authorization 6

**Recovery verified in the lab. Continuous access failed.** The [rehearsal receipt](rehearsal-result.json) records an isolated second run with fresh synthetic credentials. The same disposable etcd instance held the role and binding across every API server restart. The independent Administrator used a separate key in its own client container with an explicit role binding and only the authenticated group. The test checked its identity, role and binding UIDs, and role rule digest at every available phase.

| Phase | Result |
|---|---|
| Baseline | All ten matrix identities passed both checks. The independent Administrator read the protected role and binding. |
| Configuration transition | The single API endpoint refused the independent connection between processes. The test deliberately stopped the old process before starting the new one. It provides no production downtime estimate. |
| Restriction active | Eight explicit denials for retired credentials, twelve successful controls, independent access preserved. |
| Invalid configuration reload | The running server logged rejection of the injected invalid authorizer type. All eight denials, twelve controls and independent access persisted. |
| Restart with the same invalid configuration | The API server exited with code 1. Its log identified the injected error. The independent connection was refused. |
| Recovery | The lab controller restored the exact previously verified **restricted** configuration outside the Kubernetes API. The API restarted with eight explicit denials, twelve successful controls and the original Administrator binding and control role intact. |

A second Kubernetes credential cannot recover a stopped API process. Before a live change, verify a host recovery path independent of that API, validate the proposed configuration with the matching binary before activation, and agree on a service interruption plan. Keep an independently verified copy of the intended restricted configuration accessible through the recovery path. Stop on any unknown configuration, unavailable recovery path, failed control, authorization error or missing denial. The earlier webhook outage remains a separate unresolved availability risk.

The [rehearsal runner](rehearse.py) uses the original pinned lab sources and a [separate Administrator probe](recovery_probe.py). The invalid type tests semantic validation. The lab controller simulates host recovery and does not establish access to a real host. No real certificate, live network, host recovery credential or staging resource was used.

Reproduce only within a separately authorized offline lab.

```sh
run-with-temp python3 -I -B _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/lab/rehearse.py
```

## Offline preflight · Authorization 7

The [preflight](preflight.py) checks the [lab template](authorization.template.json) against the reviewed synthetic policy and starts the cached v1.36.7 API server in a fresh loopback-only environment. Each run generates new test credentials. The normal mode requires eight explicit denials, twelve successful controls, exact callback counts, independent access and unchanged bound inputs. It cannot operate on a live target.

The [retained self-test](preflight-result.json) adds an isolated baseline server and a negative startup test. It deliberately sends the invalid type to the disposable binary after the template check, to prove that the binary itself rejects it. The baseline remained available under its original process identity. The [regression cases](test_preflight.py) cover JSON errors, policy drift, omitted identities, results, callbacks, Administrator checks and file substitution. A deliberately weakened failure policy in a temporary copy returned exit 2 with no receipt.

Run from the repository root within an authorized lab session. Omit the self-test option to check only the valid synthetic candidate. Results contain no deployable policy or private material. See the [unsigned change and recovery plan](../CHANGE-AND-RECOVERY.draft.md).

```sh
run-with-temp python3 -I -B _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/lab/test_preflight.py -v
run-with-temp python3 -I -B _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/lab/preflight.py --self-test
```

## Observer custody rehearsal

On December 14 at 16:15:44 UTC, the [offline rehearsal](observer_rehearsal.py) ran eight cases in 16 disposable processes. The [result](observer-rehearsal-result.json) records 48 file checks. The [regression tests](test_observer_rehearsal.py) independently check each observation, incomplete inputs, broken controls and cleanup.

| Case | Expected and observed result |
|---|---|
| Separate access | The apply job read its own marker and received permission denials for both observer markers. The observer read both of its markers and received a denial for the apply marker. |
| Both directories shared | Shared access detected. |
| Only the observer key marker also readable by apply | Shared access detected. |
| Only the observer configuration marker also readable by apply | Shared access detected. |
| Observer also able to read the apply marker | Shared access detected. |
| Missing configuration marker | Inconclusive. Neither job could find the marker. |
| Observer unable to read its own markers | Inconclusive. Observer positive controls failed. |
| Apply unable to read its own marker | Inconclusive. Apply positive control failed. |

**Why the controls matter.** Both processes ran under the same underlying file owner. Directories had mode `0700` and files had mode `0600`. The two jobs saw the same read-only fixture tree through separate Bubblewrap sandboxes. Linux Landlock restricted reads for each process. The shared case let both jobs read both directories despite the owner-only modes. The test accepts isolation only when every expected read returns the intended marker and every cross-job read returns an explicit permission denial. Missing files, unexpected data and errors cannot establish isolation.

**Scope.** The experiment models reads of dummy files only. It does not evaluate real jobs, credential delivery, copies, inherited handles, signing or evidence retention. The [independent verifier requirements](../../../../../eng/staging-foundation/CONTINUATION-PACKAGE.md#L190) remain open. No real credentials or private custody directories were used. The fixture tree was removed and the wrapper cleaned up the temporary workspace.

Run on Linux with Bubblewrap, unprivileged user namespaces, Landlock, a compatible `setpriv` and system Python 3. The commands write their results to the terminal. A missing sandbox dependency stops the run.

```sh
run-with-temp python3 -I -B _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/lab/test_observer_rehearsal.py -v
run-with-temp python3 -I -B _bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/lab/observer_rehearsal.py
```
