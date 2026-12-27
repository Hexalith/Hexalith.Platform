# External tool qualifications v1

The public validator checks the three tool records independently of the submitted v1 documents. This checkout enrolls no issuer. The [publication index](active.v1.json) is empty. The fixture proves only the tool check. A complete fixture still reaches HXP301 `candidate-observation-authentication-unavailable` pending independent suite and producer capture. Local and baseline diagnostics and the attachment adoption threshold are unchanged.

## Trust and custody

Before live use, the Builds and Platform owners must authorize the exact protected issuer workflows, signing custody, source commits and deployment of the public verification inputs. This is separate from the candidate reviewer, enrollment, normal CI and release authority. No permission increase is implied. If the read-only credential cannot see required observations, leave qualification unavailable.

Provision the Linux host directory `/etc/hexalith/tool-qualification` independently on the protected runner and validator, read-only to both, outside all candidate checkouts. Provision only `policy.json` and the three original GitHub artifact ZIPs named by kind there. Never mount an issuer directory, signing key or issuer credential on either host. No request field, candidate configuration or environment variable selects a trust root, lookup URL or test mode. The in-process fixture file provider and HTTP handler are internal to the test assembly and its friend interface. The CLI has no fixture switch.

Use `hexalith.tool-trust.v1` with these fields. The public test vector in Builds at `test/fixtures/module/tool-qualification-v1.json` shows the exact shape under `policy`. Its example identifiers and keys have no standing.

| Field | Provisioned value |
| --- | --- |
| `scope.release` | Stable CLI `version`, lowercase 40-hex `buildsCommit`, `packageHash` (base64 SHA-512 of signed NuGet archive), `contentIdentity` of the measured manifest |
| `scope` | That release, exact `platformCommit`, released Parties `referenceCommit` and SHA-256 `ownerLock` of the Platform package lock |
| `issuers.<kind>.origin` | Exact repository and numeric ID, protected workflow path, numeric workflow ID, SHA-256 of workflow bytes, immutable source commit, run ID and attempt. Use separate workflow paths and runs. Pin the protected workflow at its actual revision. |
| `issuers.buildsAdoption.requiredTests` | Map each conformance group to its complete, unique list of required case names. Pin this inventory before collecting results. |
| `issuers.<kind>.key` | Distinct base64 DER SubjectPublicKeyInfo RSA public key for that purpose, at least 2048 bits |
| `issuers.<kind>.evidenceDigest` | SHA-256 of the exact compact UTF-8 input from the protected evidence collector. The collector must check the original reports and supply this pin out of band. Never derive it from a candidate, a caller-supplied file or a passing label. |
| `issuers.<kind>.publication` | After successful issue, pin the immutable numeric `artifactId`, archive `digest`, `recordDigest` and `status` independently. Only `active` applies. |

All SHA-256 identifiers have the lowercase `sha256:` prefix and 64 lowercase hex digits. The current workflow release, catalog and CLI version must agree. Each issuing host gets its own origin, evidence pin, key and all prior pins, public archives and keys. Only that issuer holds its own private key as `<kind>.pem`. Its protected read credential is mounted at `read-token`. Keep both outside Git and retained evidence. Restrict signing to the pinned protected job. Install the trusted Builds helper from `Tools/tool-qualification` at `/opt/hexalith/Tools/tool-qualification` for Platform. Do not execute code from the tested repository on issuer hosts.

## Issuance order

Stage the exact two DLLs in `executor/` and the authenticated collector output as `<kind>.evidence.json` on each issuer. Use compact UTF-8 JSON with no duplicate keys or trailing newline. The role-specific input layouts are exercised in [the fixture generator](test_records.py). Stage the conformance results in `reports/<group>.json` on Builds and the nine lifecycle reports in `reports/<scenario>.json` on Platform. For hosted runs, release and tuple evidence, keep each original authenticated ZIP as `reports/<artifactId>.zip`. Check the run attempt and preserve the original ZIP encoding. Execute each command with a fresh external output directory.

1. In Builds run `python3 -IB Tools/tool-qualification/adopt.py "$OUTPUT"`. Verify the released source and CI, runner conformance counts, refusal cases and the bytes of the issuer, consumer and shared workflows.
2. In Platform run `python3 -IB eng/tool-qualification/platform_records.py integrationQualification "$OUTPUT"`. Require Builds adoption and the released Parties reference composition. Check nine local scenarios and hosted success, failure and both cancellation phases. Each row binds the original tool and catalog, owner and environment, cleanup receipt and report. Record observed Dapr identities and unchanged foreign resources. The hosted runs retain their actual conclusions. The independent issuer itself must succeed.
3. In Platform run `python3 -IB eng/tool-qualification/platform_records.py platformAcceptance "$OUTPUT"`. Stage the authenticated source snapshot under `platform/` and the signed archive as `module.nupkg`. Require both earlier records. Match the official release markers and original package to the published archive, verify the NuGet registration hash and repository signature, and check the supported range, tuple bootstrap, owner lock and reference gitlinks.

For each successful job retain only `record.json` and `record.sig` as one GitHub artifact named `<kind>-<runId>-<attempt>`. The signature is RSA PKCS#1 v1.5 with SHA-256 over the exact JSON bytes. Each record signs the purpose, policy, origin, scope, complete verified evidence and preceding record digests. The SHA-256 of those signed payload bytes is the v1 `referenceId`. Preserve the exact ZIP, including its original encoding. Pin its digest and immutable ID after upload. The protected Platform authority records that publication under `records.<kind>` in the current index before the next stage. Removing, revoking or superseding a publication invalidates dependent evidence. Publish no example values.

At launch and validation the client checks the candidate revision’s Platform gitlink against the approved scope. It rereads the index through GitHub, checks immutable workflow bytes, the exact attempt and current successful run, repository identities and artifact metadata. The independent ZIP mirror must match the authenticated archive digest. It avoids following download redirects. Check both file digests and the pinned purpose signature before parsing the payload. Recheck the index after resolution. Missing or inconsistent proof leaves unavailable references and denies acceptance. The 6.25.0 adoption receipt and earlier lifecycle runs cannot qualify a successor. Those runs used 6.10.0 locally, 6.24.3 for hosted success, 6.23.4 and 6.23.2 for failures, and 4.44.13 for cancellation.

## Offline verification

Run `run-with-temp python3 -B eng/tool-qualification/test_records.py -v` with sibling Builds. The test generates temporary RSA keys, uses isolated GitHub and NuGet responses and a synthetic archive, and substitutes the NuGet signature subprocess. Production always invokes `dotnet nuget verify --all`. To regenerate the public vector use `run-with-temp python3 -B eng/tool-qualification/test_records.py --export ../builds/test/fixtures/module/tool-qualification-v1.json`. Key generation changes signatures. No private material enters the vector.

The canonical manifest uses the existing Builds writer, compact UTF-8 JSON in schema, algorithm, binaries order. Ordinal filenames are `Hexalith.Builds.Module.Cli.dll` and `Hexalith.Builds.Tooling.dll`. The fixture bytes `original-cli` and `original-tooling` give `sha256:ac09464fcbaff24c7362c712232124dda71d867ac4ac442bfb1548087cdf0b14`.

| Fixture | Expected result |
| --- | --- |
| Signed records and original executor after both local files disappear | All references preserved, tool check passes, remaining observation gate refuses |
| Missing suite, inventory, member identity or aggregate | Named suite, inventory or producer refusal |
| Either DLL replaced at the same version, wrong scope, release or catalog | Tool refusal |
| Wrong signer, kind, workflow bytes, workflow path, origin, attempt, source, artifact ID or ZIP | Tool refusal |
| Revoked, superseded, duplicate, redirected, missing or adoption-only records | Tool refusal |
| Candidate as reference, absent prerequisites, retained leftovers, failed conformance or changed package | No record issued |

Use Builds `CandidateRunnerTests.ValidateResultAuthenticatesOriginalExecutorAsync` for the public command matrix. The downstream command remains `hexalith-module validate-result --candidate-request REQUEST --environment DESCRIPTOR --result RESULT --output json`. All refusals are HXP301. No fixture grants candidate, release or staging acceptance.
