# Story 4.14 — `node1` Staging Mount Guard Signing & Execution Runbook (`s414-node1-mount-guard-20261213`)

**Status:** UNSIGNED DRAFT (`authorizationGranted: false`, `stage1Released: false`, `liveAcceptance: false`).
Do NOT run `install-guard` or `verify-fence-reopen` on `node1` until the Administrator reviews the exact artifact digests below, finalizes a bounded UTC window, and signs `authorization.json` with a detached OpenSSH signature.

## 1. Pinned Artifacts & Host Identities

| Item | Value / Path | SHA-256 |
| --- | --- | --- |
| Mount guard script | `eng/staging-foundation/staging_mount_guard.sh` | `36f8d7fdcce9fa6fb6c56dcdc8a6ef13f5864a2e6b86a3ad4ccbd59dc8ce7942` |
| Systemd boot-fence unit | `eng/staging-foundation/hexalith-staging-mount-fence.service` | `e80897c3eecab6d87091ce41086bb3fab1f23fab93236a76525635801339227a` |
| Allowed signers | `allowed-signers` (`jpiquot@itaneo.com`, ns `hexalith-s414-node1-mount-guard`) | `23ca7105419769f290a9863fb5e36c5663326d6a0b137c3144ad1cbc2e639caf` |
| Disposable lab qualification | `../s414-storage-guard-and-custody-prep-20261213/mount-guard-lab-qualification.json` | `bd2d54ee0577d01015802362d9c782e4c0308e0f6845b71f5f33ca43b403ca31` |

Pinned `node1` identities (`192.168.1.30`, SSH Ed25519 host fingerprint `SHA256:cC09u9n08cO/+GKfx4TL6xMuFHQUiQXm3UFaF3TWFGw`):
- Root `/` UUID: `6db75537-eccf-4048-abe8-a414616435ea` (`/dev/nvme0n1p2`)
- Production OpenEBS `/var/openebs/local` UUID: `05c40d42-3ca5-4b99-ae62-f8e06aaf0e84` (`/dev/nvme1n1p1`, read-only checked before & after; never modified)
- Staging LUKS2 image: `/var/lib/hexalith-staging-storage/staging-localpv.luks` (`128849018880` bytes, LUKS UUID `41335311-f6f7-40a8-b904-4897a4b51142`)
- Staging XFS target: `/var/lib/hexalith-staging-localpv` (mapper `hexalith-staging-localpv`, XFS UUID `6b6997d2-fd66-46d5-a82d-8d7a6761cfdf`, `prjquota` accounting + enforcement ON)

Safety guarantees: never modifies `/etc/fstab`, `/etc/crypttab`, `kubelet.service`, or `/var/openebs/local`; never contacts Kubernetes; never passes a LUKS passphrase on the command line or via key file in host mode.

## 2. Administrator Signing Steps (Protected Workstation)

1. Verify local artifact SHA-256 digests match the table above:
   ```bash
   sha256sum \
     eng/staging-foundation/staging_mount_guard.sh \
     eng/staging-foundation/hexalith-staging-mount-fence.service \
     _bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-node1-mount-guard-20261213/allowed-signers
   ```
2. Copy `authorization.draft.json` to `authorization.json`, set:
   - `"status": "authorized-signed"`
   - `"authorizationGranted": true`
   - `"windowStartUtc": "<UTC ISO-8601 Z>"` and `"windowEndUtc": "<UTC ISO-8601 Z>"` (recommended 2-hour window)
3. Sign with the Administrator's pinned Ed25519 key (`SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`) and verify locally:
   ```bash
   AUTH_DIR="_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-node1-mount-guard-20261213"
   ssh-keygen -Y sign \
     -f ~/.ssh/<administrator-signing-key> \
     -n hexalith-s414-node1-mount-guard \
     "$AUTH_DIR/authorization.json"

   ssh-keygen -Y verify \
     -f "$AUTH_DIR/allowed-signers" \
     -I jpiquot@itaneo.com \
     -n hexalith-s414-node1-mount-guard \
     -s "$AUTH_DIR/authorization.json.sig" < "$AUTH_DIR/authorization.json"
   ```

## 3. Authorized Execution on `node1` (Interactive Terminal)

1. Stage the verified files into a temporary directory on `node1` (confirm SSH host key fingerprint `SHA256:cC09u9n08cO/+GKfx4TL6xMuFHQUiQXm3UFaF3TWFGw`):
   ```bash
   AUTH_DIR="_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-node1-mount-guard-20261213"
   ssh jpiquot@192.168.1.30 'mkdir -m 0700 -p /tmp/s414-mount-guard-exec/auth'
   scp eng/staging-foundation/staging_mount_guard.sh \
       eng/staging-foundation/hexalith-staging-mount-fence.service \
       jpiquot@192.168.1.30:/tmp/s414-mount-guard-exec/
   scp "$AUTH_DIR/authorization.json" \
       "$AUTH_DIR/authorization.json.sig" \
       "$AUTH_DIR/allowed-signers" \
       jpiquot@192.168.1.30:/tmp/s414-mount-guard-exec/auth/
   ```
2. On `node1` (interactive SSH terminal), capture pre-change read-only status (including `/var/openebs/local`):
   ```bash
   sudo /tmp/s414-mount-guard-exec/staging_mount_guard.sh status | tee /tmp/s414-mount-guard-exec/status-before.json
   findmnt -no TARGET,SOURCE,FSTYPE,UUID,OPTIONS --mountpoint /var/openebs/local
   ```
3. Run zero-downtime `install-guard` (fences the underlying uncovered directory via private bind-mount while XFS stays mounted, installs `/usr/local/sbin/hexalith-staging-mount-guard` + `/etc/systemd/system/hexalith-staging-mount-fence.service`, enables the unit, and checks `/var/openebs/local` unchanged):
   ```bash
   sudo /tmp/s414-mount-guard-exec/staging_mount_guard.sh \
     --auth-dir /tmp/s414-mount-guard-exec/auth \
     --unit-source /tmp/s414-mount-guard-exec/hexalith-staging-mount-fence.service \
     install-guard
   ```
4. Run bounded `verify-fence-reopen` (interactive LUKS2 passphrase prompt — NEVER pass passphrase on CLI; proves unmount/close -> `boot-fence` `chattr +i` + `EPERM` write denial -> UUID-pinned interactive reopen + XFS `prjquota` ON/ON -> `/var/openebs/local` unchanged):
   ```bash
   sudo /usr/local/sbin/hexalith-staging-mount-guard \
     --auth-dir /tmp/s414-mount-guard-exec/auth \
     verify-fence-reopen
   ```
5. Capture post-change read-only status and systemd verification, then clean up `/tmp/s414-mount-guard-exec`:
   ```bash
   sudo /usr/local/sbin/hexalith-staging-mount-guard status | tee /tmp/s414-mount-guard-exec/status-after.json
   systemctl is-enabled hexalith-staging-mount-fence.service
   findmnt -no TARGET,SOURCE,FSTYPE,UUID,OPTIONS --mountpoint /var/openebs/local
   ```
6. Retain the sanitized before/after status, verification output, and signed `authorization.json` + `.sig` in `_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-node1-mount-guard-20261213/` and bind the final sanitized receipt path + SHA-256 to `storage.encryptionEvidence` in `eng/staging-foundation/inputs.post-428.candidate.json`.
