# Local lifecycle scenarios

`scenarios.py` runs the Story 2.10 lifecycle scenarios locally on the reference
composition (Parties) with the released `hexalith-module` that Parties pins. It
drives Parties' committed `lifecycle-package` and `attached-lifecycle-package`
fixtures through their `control.json` files and writes one compact
`summary.json` plus a `README.md` table. Epic 3 reruns use the same command.
For Story 2.10, the 2026-12-01 waiver permits published CLI `6.10.0` on
the local `../parties` branch `qual/2-10-cli-6-10-0` at
`ed7cebc86fa6d316ec8484819e6930032129b4ba` (based on Parties `v4.0.3`).
That CLI includes the `HXT006` fix and matches the EventStore `5.6.0` cohort.
The branch pins nested Platform `v2.11.1`
(`5b2102ec4cb11b008ab904cb26c8deb550f5c62c`) and nested Builds `v6.10.0`
(`aebabdadadffa108801992253c7910f37437b115`). The Builds gitlink supplies the
package catalog and is recorded separately from the CLI release. Do not push
the local branch or move Platform's own Parties gitlink.

It replaces the 4.47.0 controller (`local.py`, `prepare.py` and their tests),
which remains in git history.

## Prerequisites

- Linux with Docker running and able to pull the module images from
  `registry.hexalith.com`, the .NET SDK from Parties' `global.json`, Python 3
  and `pwsh` (looked up in `~/.dotnet/tools`).
- Confirm Docker is quiescent before starting. Run the campaign while other
  suites that create or remove containers are idle. Do not have another process
  attach to the owners created by this driver.
- The toolchain that the pinned Builds selects, which the tool probes before it
  allocates anything:
  - `HEXALITH_DAPR_HOME` names the isolated
    `~/.hexalith/dapr/cli-1.19.1-runtime-1.19.2` home for Story 2.10:
    `tools/dapr` and
    `.dapr/bin/{daprd,placement,scheduler}` at the `HexalithDaprCliVersion`
    and `HexalithDaprRuntimeVersion` of the nested Builds
    `Props/Directory.Packages.props`. Builds CI
    downloads those archives and checks them against
    `Props/dapr-toolchain-sha256.json`; do the same locally without changing
    shell profiles. Otherwise the owner stops with HXR012 or HXR013.
  - The Aspire CLI on `PATH` matches `Aspire.AppHost.Sdk`.
- A scratch worktree of the approved local Parties revision, with only its nested
  `references/Hexalith.Builds` initialized at its own gitlink, from local
  objects and without a fetch.
  The released tool's workspace resolver then initializes the other nested
  references it maps (for example `references/Hexalith.Platform`) from their
  recorded remotes during `prepare-build` and `test`.

- Leave `CI` and `GITHUB_ACTIONS` unset. The driver also strips them, and every
  `GITHUB_*`, `RUNNER_*` and `XDG_DATA_HOME` value, from the tool's environment.
  Runner state stays in `~/.local/share/hexalith-builds`.

## Run

```bash
run-with-temp python3 -B -m unittest discover -s eng/lifecycle-qualification -v

# Give each rerun a fresh evidence path outside the scratch workspace.
run-with-temp bash -c '
  set -e
  checkout="$TMPDIR/parties"
  trap '\''git -C ../parties worktree remove --force --force "$checkout"'\'' EXIT
  git -C ../parties worktree add --detach "$checkout" ed7cebc86fa6d316ec8484819e6930032129b4ba
  builds_git=$(git -C ../builds rev-parse --absolute-git-dir)
  git -C "$checkout" -c protocol.file.allow=always -c submodule.recurse=false \
    -c submodule.Hexalith.Builds.url="$builds_git" \
    submodule update --init --no-fetch -- references/Hexalith.Builds
  unset CI GITHUB_ACTIONS
  export HEXALITH_DAPR_HOME="$HOME/.hexalith/dapr/cli-1.19.1-runtime-1.19.2"

  driver_pid=
  pending_signal=
  forward_signal() {
    pending_signal=$1
    if [ -n "$driver_pid" ]; then
      kill -s "$1" "$driver_pid" 2>/dev/null || true
    fi
  }
  trap '\''forward_signal INT'\'' INT
  trap '\''forward_signal TERM'\'' TERM
  trap '\''forward_signal HUP'\'' HUP
  env --default-signal=INT,TERM,HUP setsid --wait -- \
    python3 -B eng/lifecycle-qualification/scenarios.py --checkout "$checkout" --evidence "$1" <&0 &
  driver_pid=$!
  if [ -n "$pending_signal" ]; then
    forward_signal "$pending_signal"
  fi
  while :; do
    pending_signal=
    status=0
    wait "$driver_pid" || status=$?
    [ -n "$pending_signal" ] || break
  done
  exit "$status"
' lifecycle _bmad-output/implementation-artifacts/evidence/2-10/local-6-10-0-rerun/
```

- `--scenario NAME` (repeatable) runs a subset. The names are `success`,
  `failure`, `startup-timeout`, `cancellation`, `collision`,
  `owner-finish-hold`, `owner-cancel-attached`, `attached-failure-expiry` and
  `failure-then-cancellation`.
- `--work DIR` holds the private logs and prepared imports. It defaults to a
  sibling of the checkout and is never evidence.
- `--skip-prepare` reuses an earlier package preparation.

The full campaign takes about an hour, mostly owner startups and the
startup-timeout row's 600 s default deadline. The exit code is 0 only when every
selected row passed and no issued run or container remains.
An interrupted driver returns 130 and still writes both evidence files before
the scratch worktree is removed. If `run-with-temp` itself receives TERM, it
may return 143 independently of the driver's status.

## What it does

1. **Preflight.** Requires a clean checkout with Builds at its gitlink, runs
   `dotnet tool restore` and launches the restored entry assembly directly, so
   each owner tool leads its own process group.
2. **Package preparation.** Runs `prepare-build --mode package` and builds both
   suites in Release with the prepared imports, before any service starts. A
   suite that does not build is a product defect: the driver stops and names
   the suite and its compiler error codes.
3. **Rows.** Each row snapshots non-owned containers and `list` entries before
   and after itself. It finds its run ids from new `g4-runs/*.json` states
   bound to this manifest and to the CLI's provisioning lease or its AppHost
   process group. It also reads the run id from the launched CLI's terminal
   output when cleanup needs it. Signals are SIGINT for cooperative shutdown and
   SIGSTOP/SIGCONT of the owned starting AppHost. No timeout is overridden.
4. **Cleanup.** Every exit path, including SIGINT, SIGTERM and SIGHUP, stops the
   launched processes and runs `down` for every issued owner. The summary
   records any issued run that `list` still shows and any container left. If
   Docker or runner inventory fails, the driver records the check as unverified
   and fails the affected row or the campaign's final cleanup check.

A row whose expectations fail is recorded as `failed` with its failed checks
and rule ids, and the campaign continues. A row that fails is re-run once unless
the foreign snapshot proves something changed. If the re-run passes, the row
is marked `flaky` and keeps the first attempt, and
the flaky test is recorded as a bug. A nonzero owner or attached-suite exit
before readiness stops the campaign and records the available diagnostics. The
remaining rows are recorded as `not-run`.

## Evidence

`summary.json` records, for each run of each row:

- the source revision, run, attempt and environment ids, and the tool version
  and content identity;
- the first outcome and cause, the effective startup deadline, the actual
  startup duration and the override state;
- the rule and diagnostic ids, the retention and cleanup disposition at exit
  and after `down`, the leftovers, and whether the owner or peer was still
  listed at either point;
- the row's foreign-resource check.

No logs, archives, credentials or absolute paths are written. The CI part of
Story 2.10 and the Platform-accepted `6.24.3` tool record are recorded
separately in
`_bmad-output/implementation-artifacts/evidence/2-10/ci-and-tool-acceptance-6-24-3-20261226/README.md`
(counting Story 2.8's hosted cancellation runs and Parties' hosted CI through
the shared CiCd workflow).
