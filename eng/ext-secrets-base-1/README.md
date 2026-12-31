# Operational Secrets verifier v1

The Platform Maintainer can check the plan for `EXT-SECRETS-BASE-1` offline. The installed command remains **Uncommitted**. The [owner draft](owner-draft.md) lists the inputs that still need approval. The verifier never changes the register or readiness.

## Check the plan offline

Use a clean Hexalith.Platform root at the verifier revision on Linux x64. Initialize only the direct Agents and Builds references at the recorded gitlinks. Use Git, Bash, util-linux with user and network namespaces, `run-with-temp`, Python 3.14.4, SDK 11.0.101 selected by `global.json`, and the restored Release packages in `$HOME/.nuget/packages`. The inputs include Dapr.Client 1.19.1 and EventStore.Contracts 8.2.0. No Dapr sidecar, OpenBao, application host or credential is needed.

1. Run the literal preflight from that root.

   ```bash
   run-with-temp unshare -Urn bash -eu -c '
     bash eng/ext-secrets-base-1/build.sh "$TMPDIR/out"
     dotnet "$TMPDIR/out/bin/SecretsVerifier/release/SecretsVerifier.dll" preflight
   '
   ```

2. Check for `offline-only`, 131 unique case IDs, zero credentials and calls, and `receipt=false`. The [inventory](synthetic/cases.json) fixes the order, scenario, outcome and count of single-object data reads. The two slots identify separately enrolled hosts, callers and tenants. Each row lists the Dapr services and any peers it exercises. Local validation can end before any external call. The expected count includes the observer, selection, activation and catalog calls where applicable.
3. To repeat the CLI mutations and isolated adapter campaign, run `run-with-temp unshare -Urn bash eng/ext-secrets-base-1/check.sh`. The check injects only external services and owner inputs. The CLI child gets a private home without credentials. It also checks refusal of the installed command from this synthetic build.

The [manifest](synthetic/manifest.json) binds exact UTF-8 bytes with SHA-256. Supply `preflight DIRECTORY` to check a different copy against the same independently compiled [offline pins](offline-pins.json). The synthetic clock is fixed at 2026-12-27T12:00:00Z. Synthetic image and service identities are test values. The previous installation, expired October references, reversed grant, old commands and historical timestamp bytes remain untouched.

[Build](build.sh) selects direct source roots and maps absolute compiler paths to stable prefixes. [Release comparison](release.py) checks direct gitlinks, the Platform source digest, each project path and its package closure. It emits the platform revision, artifact hashes and `release.json` with the SDK, roots, catalog, observer, extension API, NuGet content and archive SHA-512 hashes. Compare this graph and each loaded binary against the independent owner selection. Compare the entire release directory by `bundle.sha256`, the SHA-256 of compact JSON of sorted relative filenames and their lowercase SHA-256 digests, excluding that checksum file. Assembly informational versions include the source commit. Rebuild and re-pin after any target change. Keep the approved comparison outside the directory. A local checksum alone cannot authorize an installation.

## Installed invocation for a later owner run

Only the named authenticated owner may use this command from the clean Platform root at the registered commit. No installation or registration is supplied. Do not run during offline development.

```bash
dotnet /opt/hexalith/secrets-v1/SecretsVerifier.dll installed
```

Exit 0 in installed mode prints one JSON receipt with a complete verified result set. Save stdout outside the checkout. Exit 2 means refusal before transport. Exit 3 means the installed attempt failed after transport initialization and has no passing receipt. Stderr contains only a refusal code. A later owner can check retained proof with `dotnet /opt/hexalith/secrets-v1/SecretsVerifier.dll review /absolute/path/to/receipt.json` in the same context. Review repeats the registration, input, bundle, timing and signature checks with no service calls. It cannot establish current remote health or renew a receipt.

### Installation contract

The trusted installation must isolate the named owner's authenticated Linux account and its Dapr sidecar from other callers. Use an administrator-controlled read-only `/opt/hexalith/secrets-v1/` Release bundle and a separate read-only `/etc/hexalith/secrets-v1/` maintained independently of the caller and submission. No flags can select trust files. The installation owner supplies the following.

- `installation.json` contains `uid`, `target` (full Platform commit), `date` (supported integration date), `harness` (bundle digest), independent `pins` in the offline pins shape, and applicable `peers` and `joint` bindings. The owner must reconcile actual artifacts, workload identities, trust, image set and the Release graph before enrolling these pins.
- `agents-register.json` is the authoritative current export of the dated Agents decision. Use the exact nine-field record, acceptance and registration structure in [Registration](Verifier/Registration.cs) and the [eligibility tests](Tests/VerifierTests.cs). The export binds the installation, authenticated owner UID, Agents-confirmed vectors, decision source and validity. Refresh or withdraw it on any change. Every runtime route lists any extra dependency IDs, including gateway transit. The direct plan exercises none. Include exact `Available` passing bindings for those peers or a separately registered, mutually approved, ordered joint procedure. None is approved today.
- `inputs/` contains the six files in the [synthetic example](synthetic/), with `kind` set to `installed`, independently pinned real public references, strict UTC Z windows, and unchanged case bytes. No secrets, handles, key bytes, personal data or vault addresses belong in these files. Publish distinct P-256 public keys in `control.pem` and `observer.pem`. Pin their exact PEM digests in `trust`. The real Dapr sidecar must authenticate the enrolled workload and enforce service ACLs, mTLS and exact OpenBao 2.6.2 store bindings. HTTP and gRPC use loopback ports 3500 and 50001.

### Owner service protocol

The [campaign](Verifier/Campaign.cs) runs out of process from Dapr, OpenBao, the challenged profile, access and inventory authorities, and the independent controller and observer. Only the registered, isolated verification environment may support the controlled cases. No rollout, grant or recovery operation is provided. The existing flat inventory replies cannot satisfy this contract.

1. The controller receives `secrets-v1/begin` with `context` and case `id`. It must independently authenticate both the invoking workload and the selected case scope. Its reply binds the exact request, observed and exclusive expiry UTC instants (at most 30 seconds apart), authenticated `caller` and private `vector`. It coordinates the pinned fault or rotation in the isolated service environment. Negative scope probes require separately authenticated contexts. Never derive them from an observer argument.
2. Use the enrolled wire-vector set for each case. Delivery time probes supply `issued`, `nonce` and an independently calculated `tag` for the fixed identity and case lifetime (0, 300 or 301 seconds) in [AdapterProbe](Verifier/AdapterProbe.cs). Pin SHA-256 for each manifest case in `manifestVectors`. Manifest probes supply `manifest` as exact test text, including the reviewed malformed, wrong-purpose and correctly re-tagged examples. Provider probes supply the opaque `handle`. Keep the private vectors inside the run.
3. The independent observer receives `secrets-v1/readback` with the same context and ID plus the local result commitment. It must compare the operation with the registered vectors, observe actual loaded identities, verify effective permissions and independently read back persisted state and data-read counts. Inspect the eight named surfaces for canaries, inference and writes. Refuse on missing evidence or unexpected traffic. For every result, require signed readback at or after completion. For cancellation, hold the read across cancellation and confirm late completion has no positive result. Return the signed, content-free proof specified by [Receipt](Verifier/Receipt.cs). Evidence travels inline with a content-addressed SHA-256 link per result.
4. Sign each role's own compact UTF-8 JSON payload with ECDSA P-256 and SHA-256. Return exactly `payload` (string) and `signature` (base64 fixed-width IEEE P1363). Use the verifier's System.Text.Json encoding. The verifier checks the observer independently for every result and again over the complete ordered campaign. The entire run must remain current and younger than 15 minutes. Only an external owner decision can use the proof to support availability.
