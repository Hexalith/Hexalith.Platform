# Story 3.6 local tuple verification on 2026-12-04

These are local diagnostics, not hosted CI or candidate acceptance. Both selectors were run from a clean disposable checkout of Platform `b8a9f92697f5849eb86b23fd36c9001e2d8b81de`, with direct references only and Builds `6.13.1+f484b4f1f0b0c614ceca920e11a34cc46b4f9a51`. The selectors used the same Platform revision but resolved the distinct source and package views for their respective modes.

The [registry receipt](released-image-indexes.json) matches all seven required published image indexes for Tenants 8.1.3, Folders 2.5.0, Projects 2.2.0 and Conversations 2.4.0 to intake. It records each verified Linux/amd64 manifest and config digest. These are registry observations, not loaded-image observations.

## Package mode

Run `0cd3263756070236844c66c6f549823a` refused with `HXR020` at 20.116 seconds of the effective 600-second deadline (no override). The mapped McpCli's `Directory.Build.props` pins `Hexalith.Commons.UniqueIds` to 3.0.4. The exact Projects.Contracts 2.2.0 package requires 3.0.5 or later, and the 6.13.1 catalog selects 3.0.5. NuGet rejected the downgrade with `NU1109` before the runner could start any workloads. No readiness descriptor or loaded images were produced.

The latest published McpCli release, 5.0.3, and its available committed descendants retained the same 3.0.4 override. Replacing the declared Projects package, bypassing transitive pinning, or substituting an unreleased owner checkout was not used. Package readiness needs a compatible owner revision that restores the exact authenticated catalog graph.

Exact-run teardown returned `HXI001`. No run resource, named Docker network or workspace remained. The [package receipt](package-run.json) records the allocation, refusal, deadline, and independent cleanup check.

## Source mode

Run `abf77c6f401311d75a7849dda41d8e53` produced a composed run plan and built the run-scoped Debug McpCli under its authenticated mapping. The tool printed its help. Seven run-tagged infrastructure containers were observed with Docker image IDs, but those observations do not establish module readiness or loaded gateway extension identities.

The runner refused with `HXR027` at 600.281 seconds of the effective 600-second deadline (no override), at writer cutover with `health-request-timeout`. The first retained resource snapshot arrived about 534 seconds after the request and showed only Redis healthy. The final diagnostic names the unready resources. The timeout does not establish a permanent gateway or issuer failure, and the retained evidence does not establish why the HTTP operation timed out. Gateway extension loading and the Tenants synthetic startup task were not proven. The authorized Folders happy-path and denial calls also remain unverified. Story 3.7 still defers local human caller onboarding.

Exact-run teardown returned `HXI001` with an empty runner inventory, but a separate Docker check found the empty nonpersistent Aspire session network previously attached to this run's containers. Only its exact network ID was removed, then checked absent. The [source receipt](source-run.json) records the plan, mapping, McpCli build, support image IDs, readiness diagnostics, and both cleanup observations. This is not a pass for exact-run teardown alone.

## Component verification

The Release controls passed all 36 complete-environment tests, 23 package qualification tests and six realm transport tests, with no failures or skips. The intake history check passed against the pre-change baseline. The regenerated Builds tool lock matched, the owner lock and snapshots verified all 24 selected packages, the platform pins passed, and the clean current tuple audit verified all 33 project graphs.

All three catalog-builder verifiers passed. The SDK gate ran 355 evaluations, the catalog verifier used EventStore 5.8.0 and Tenants 8.1.3, and the owner package lock reader passed 22 cases. None of these checks grants runtime or candidate credit.
