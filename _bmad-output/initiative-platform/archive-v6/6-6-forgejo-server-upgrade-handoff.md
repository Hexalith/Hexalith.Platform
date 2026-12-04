# Story 6.6 — Forgejo server upgrade handoff

**State:** Approved for implementation preparation on 2026-12-03. Read-only observations and exact candidate image verified. No restore rehearsal, CI dispatch, or live change has run. The server still reports `16.0.5+gitea-1.22.0`. [Approved course correction](../planning-artifacts/sprint-change-proposal-2026-12-03.md)

## Source and candidate

| Field | Verified value |
| --- | --- |
| Deployment | `Deployment/forgejo` in `forgejo`, container `forgejo`, one replica on `node1` (`linux/amd64`) |
| Persistent claim | `forgejo/forgejo-data`, `Bound`, `openebs-hostpath`. This observation alone does not identify every configured datastore. |
| Current selected image | `codeberg.org/forgejo/forgejo:16.0.5@sha256:cf5f5ae6acf2ababca0ee3d255705b83a47f35b25e07fc931d694d60664053fe`. The ready Pod reports the same digest. |
| Candidate image | `codeberg.org/forgejo/forgejo:17.0.2@sha256:879f4f10a98e3e167b32cde5f7ae3af0163d50bfacf567559a27a0e95a95670c` |
| Candidate platform manifest | `sha256:b0a270dd6dc15c48c8845d40ea2d4320ce4443fbf9cb95efaf18fc85c527e40b` for `linux/amd64`, image config version `17.0.2` |

The upstream tag resolved to the OCI index above. Both the index and its `linux/amd64` manifest were fetched by digest and their SHA-256 values matched. The current pin also resolves to an OCI index, so the candidate preserves the existing pin convention and standard image variant. Recheck upstream stable and the live baseline before execution freeze. If the target changes, requalify the new digest and observed platform manifest. [Official release index](https://forgejo.org/releases/) · [Official container download](https://forgejo.org/download/#container-image)

The live Deployment has no Helm/GitOps ownership marker or owner reference. Its field-manager history includes `kube-migration` and kubectl operations. No maintained Forgejo Deployment manifest was identified in this checkout, and the metadata does not establish who currently maintains desired state. Administrator must identify the owning source or confirm that the native Deployment itself is authoritative. Once identified, prepare this single-field change on the approved path, preserving its other configuration:

```diff
- image: codeberg.org/forgejo/forgejo:16.0.5@sha256:cf5f5ae6acf2ababca0ee3d255705b83a47f35b25e07fc931d694d60664053fe
+ image: codeberg.org/forgejo/forgejo:17.0.2@sha256:879f4f10a98e3e167b32cde5f7ae3af0163d50bfacf567559a27a0e95a95670c
```

## Before the maintenance window

1. **Developer and Administrator:** Confirm the source of truth, actual datastore and app configuration scope, and active webhooks, OIDC, Git transports, LFS, attachments, Actions, and package/OCI storage. Define which checks apply and identify a controlled canary repository. Read the applicable 17.x release notes and check the rendered-link behavior and deprecated Actions webhook events against current use. This is a server-only operation. [Upgrade guide](https://forgejo.org/docs/latest/admin/upgrade/) · [17.0 changes](https://forgejo.org/2026-10-release-v17-0/) · [17.x patches](https://forgejo.org/releases/17.x/)
2. **Developer and Administrator:** Verify a consistent off-node cut covers all actual Forgejo data and configuration, including any external stores. Restore it in isolation. Disable public traffic and live side effects such as runner scheduling, webhook delivery, email and mirror pushes. Verify the prior version on the restored cut, then rehearse the exact candidate and measure time to recover and migrate. The earlier completed Velero job and five existing orphaned OAuth2 authorization codes are baseline observations only. Repeat the read-only consistency check and record the disposition of reproduced warnings. Unexplained or new findings require investigation before cutover. No data repair is in scope. [Prior Kubernetes closeout](evidence/epic-4/4-1/20261202t1310z-hop2/summary.md) · [Backup and restore guide](https://forgejo.org/docs/latest/admin/setup/backup/)
3. **Administrator:** Set the outage window, the latest safe recovery-start time based on the rehearsal, the person authorized to reopen traffic, and the exact scope. Coordinate with CI owners and keep the window separate from Rancher and other infrastructure changes. Do not start without the restore rehearsal and agreed operational window.

## During the authorized window

1. Fence normal writes and new jobs, drain active jobs and queues, and take a fresh consistent pre-upgrade cut. Verify its storage and readback. Record exact deployment identity, source revision or resource version, backup identity and recovery timing privately.
2. Deliver the prepared image through the authoritative path. Capture observed version, running image digest, storage binding, migration outcome and read-only consistency comparison. Verify the returned runtime identity against the candidate index or expected platform manifest, as appropriate for the runtime reporting format. Keep traffic fenced if acceptance is incomplete.
3. Run authenticated Keycloak OIDC, UI and API checks, and Git clone/fetch plus a controlled canary push. Check the LFS, registry and webhook paths identified in the baseline. Permit only the approved canary while normal writes and scheduling are fenced. Run fresh [runner validation](../../.forgejo/workflows/runner-validation.yml) on the existing rootless `v12.13.3` runner using an active approved label and new evidence identifiers. Verify the run, including isolation checks, without changing runner placement, registration, privileges or allowlist. [Story 4.3 baseline](evidence/epic-4/4-3/20261202t1735z-relocation/summary.md)
4. If a check fails or the recovery cutoff is reached, keep fencing in place. If the candidate may have migrated any state, use the rehearsed recovery pair of prior image and matching pre-upgrade data/configuration. Do not start the old image on migrated state. Repeat required service and runner checks before reopening. [Upstream downgrade behavior](https://forgejo.org/docs/latest/admin/upgrade/#unexpected-database-version)

## Acceptance evidence and follow-up

Administrator retains the redacted version and digest readbacks, authoritative source revision, coordinated backup and isolated restore receipts, rehearsal timings, consistency disposition, authenticated smoke and runner receipts, and reopen/recovery decision. Platform feeds the accepted server identity to Story 4.9's shared-facet ratification and to Story 6.23's G1 evidence. The Forgejo result is one part of Story 6.6 and establishes no release qualification or G1 completion. Keep secret values, credentials and sensitive diagnostics outside Git. Track the 17.x January 28, 2027 support deadline and plan the successor within support. [Release schedule](https://forgejo.org/docs/latest/admin/release-schedule/)
