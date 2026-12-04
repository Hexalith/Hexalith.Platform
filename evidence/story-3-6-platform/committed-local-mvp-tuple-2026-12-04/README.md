# Story 3.6 local replay on committed inputs

These are local receipts, not exact-source CI acceptance. Both selectors used the
same clean Platform revision `aef3f2c9888a7fdce3bc801a4362418abb7cb64c`, with
only that revision's direct references initialized. The pinned tool identified
itself as Builds `6.13.1+f484b4f1f0b0c614ceca920e11a34cc46b4f9a51`. The
environment used .NET SDK 11.0.100, Aspire 17.0.0, and the isolated Dapr
CLI 1.19.1 / runtime 1.19.2. Source mode used the run-scoped Folders probe
opt-in. No artifacts or deadline were substituted.

```bash
dotnet tool run hexalith-module -- run --manifest module/hexalith.module-manifest.v2.json --mode package --output json
dotnet tool run hexalith-module -- run --manifest module/hexalith.module-manifest.v2.json --mode source --output json
dotnet tool run hexalith-module -- down --run-id <run-id> --output json
```

| Mode | Run | Startup result | Exact-run teardown |
| --- | --- | --- | --- |
| [Package](package-run.json) | `1f3a4821deb0d5a743a801b43605e858` | `HXR020` / `NU1109` before resources at 15.338 s | `HXI001`, no independently observed resources left |
| [Source](source-run.json) | `509477122d0e209cdedf010e17eddc87` | `HXI010` at 314.635 s, 33 healthy resources and the synthetic tenant task passed | `HXI001` left one empty Aspire session network, removed by its observed ID |
| [Source denial probe](source-probes-run.json) | `05bb3daf596f8ca9f9ce40e428f39128` | `HXI010` at 309.209 s, 33 healthy resources and the synthetic tenant task passed | `HXI001` left one empty Aspire session network, removed by its observed ID |
| [Source creation attempt](source-happy-path-run.json) | `3ecef288239db31586cdb9a12ba699c2` | `HXR027` at 600.399 s, 15 resources named unready in the final failure report | `HXI001` left one empty Aspire session network, removed by its observed ID |

All runs reported a 600-second effective deadline without an override. Package
mode did not produce a startup descriptor or load runtime owner images.
McpCli's reviewed `Hexalith.Commons.UniqueIds` 3.0.4 override is below the
3.0.5 minimum in the locked Projects.Contracts 2.2.0 archive. The archive's
SHA-512 matched the owner lock and its dependency metadata confirmed the minimum.
No compatible McpCli input was substituted.

The recorded source mapping selects Folders commit
`1e764c8137253f869ad38072e3d5fde7e66a1c56` with the signed creation-permission
fix. The commit for the pinned Folders 2.5.0 tag does not have that fix. The
source run cannot stand in for the released Folders package probe even after
the McpCli restore input is corrected.

The source receipt includes the descriptor and mapping identity, all resource
results, the synthetic tenant task, seven support container image IDs, both
extensions mapped in the single running EventStore gateway, and the mapped Debug
McpCli with its successful `--help` and Contracts assembly hashes. The Folders
Server and Workers both had resource binding enabled, and the gateway enrolled
both for metadata-only source reads. The scoped Folders caller signed in with
PKCE and the expected wire-only claim. The first attempt's owner setup helper
rejected the loopback descriptor hostname before provisioning. This run alone
did not exercise a live Folders write or denial.

The second source run used the same committed inputs and provisioned a separate
run-owned synthetic owner. Both Tenants commands completed and both memberships
and the organization ACL baseline projected in Folders. Before a grant, the
unchanged wire-only caller received nonretryable `404 not_found_to_caller`. An
initial helper assertion did not allow the safe `traceId` field. A separate
request in the same run verified that the denial had only the expected Problem
Details metadata, including `details.visibility=metadata_only`, and that no
folder worker row was created. No grant or authorized create was attempted in
that run.

The third source run set out to repeat the denial and verify the authorized
create with a corrected probe helper. It never reached the probes. The runner
reported an EventStore writer-cutover timeout, and the independent gateway
sample showed unhealthy route-catalog and writer-protocol checks. Those
observations do not establish the underlying fault. The authorized create on the
clean committed inputs remains unverified. The earlier patched-source create
receipt is not reused as committed-input acceptance.

The source receipt distinguishes `down --run-id` from supplemental cleanup.
After the empty, run-observed network was removed by exact ID, no tagged
container, process or volume, observed network, workspace or private probe
settings remained. The pinned Builds resource scanner inventories containers
and processes, not Docker networks, so its successful status alone does not
cover the network acceptance criterion.

## Static verification

The intake history, Builds tuple, byte-for-byte regeneration of the tool lock,
owner package lock and declaration snapshots passed on a separate clean checkout
of the same Platform revision. All three catalog-builder verifiers passed,
including 355 SDK gate evaluations and 22 owner package lock reader cases.
The catalog verifier read its sample files from the declared EventStore release
commit in local Git objects, without contacting the source remote. The current
tuple audit verified the 33-project graph. None of these checks grants runtime
or candidate acceptance.

All 65 focused Release tests passed with no failures or skips across Complete
Environment (36), Package Catalog Qualification (23) and Realm Transport (6).
They exercised closed preflight for missing and crossed release inputs and
selection of the largest finite declared readiness override. The test build had
11 Aspire `AddProject` deprecation warnings and no errors. [Static receipt](static-verification.json)
