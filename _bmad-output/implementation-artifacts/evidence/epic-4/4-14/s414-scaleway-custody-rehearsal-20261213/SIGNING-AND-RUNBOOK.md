# Story 4.14 — Scaleway Off-Host Recovery Custody Signing & Execution Runbook (`s414-scaleway-custody-rehearsal-20261213`)

**Status:** UNSIGNED DRAFT (`authorizationGranted: false`, `stage1Released: false`, `liveAcceptance: false`).
Do NOT run `execute-authorized` until the Administrator reviews the read-only preflight, proposed additive bucket policy, and script SHA-256 digests below, sets a bounded UTC window, and signs `authorization.json` with a detached OpenSSH signature.

## 1. Pinned Artifacts & Preflight Observations

| Item | Path | SHA-256 |
| --- | --- | --- |
| Custody rehearsal tool | `eng/staging-foundation/staging_custody_rehearsal.py` | `ac507f0151a47fbad830bded0c108de883fa1366827db60fa6e263c2f5552276` |
| Read-only Scaleway preflight | `preflight-scaleway.json` | `f32166f891328a46c8db0675bc875e54bd69f16c5956ca73f872f4d620206f4b` |
| Proposed additive bucket policy | `proposed-bucket-policy.json` | `7b712a286b9011a135f652bebd6073bcb358160a3c7632dee699d77e529f7a26` |
| Allowed signers | `allowed-signers` (`jpiquot@itaneo.com`, ns `hexalith-s414-scaleway-custody-rehearsal`) | `f500a4b2740335232a75efec299b4b32fe95c5a95f9a5e2af827a82d7a4357b6` |
| Local loopback rehearsal | `../s414-storage-guard-and-custody-prep-20261213/custody-local-rehearsal.json` | `981e1e7dc98deb07c7ca0af70af9d2bb4939b9fba044847189db2a6b08d577cb` |

Zero-mutation Scaleway preflight observations (`2026-12-13T11:47:59Z`):
- Organization `473492ff-94c0-44dc-bc87-4f0bb3a463b7`, Project `hexalith-recovery` (`bed84924-0e48-4275-8b7c-5d9a1f57a8dd`), Region `fr-par`.
- `hexalith-staging-recovery` IAM application is currently absent (`stagingRecoveryAppPresent: false`); all seven non-recovery Scaleway IAM applications are present and pinned by UUID in `proposed-bucket-policy.json`.
- Scaleway KMS (`fr-par`, project `hexalith-recovery`) has `0` existing keys (`HTTP 200`).
- S3 bucket `hexalith-recovery-points` has `versioningStatus: Enabled`, `ObjectLockEnabled: Enabled`, default `COMPLIANCE` `30` days, exact Story 4.0 policy (`OwnerAdministration`, `BackupWriterNoDelete`, `IndependentValidatorReadOnly`), and empty `staging-storage/` prefix (`stagingPrefixEmpty: true`).
- Scaleway Audit Trail API (`fr-par`) returned `HTTP 200` (`productsCount: 27`, `0` recent events in default query window at preflight).

## 2. Administrator Signing Steps (Protected Workstation)

1. Verify local artifact digests match the table above:
   ```bash
   sha256sum \
     eng/staging-foundation/staging_custody_rehearsal.py \
     _bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-scaleway-custody-rehearsal-20261213/preflight-scaleway.json \
     _bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-scaleway-custody-rehearsal-20261213/proposed-bucket-policy.json \
     _bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-scaleway-custody-rehearsal-20261213/allowed-signers
   ```
2. Copy `authorization.draft.json` to `authorization.json`, set:
   - `"status": "authorized-signed"`
   - `"authorizationGranted": true`
   - `"windowStartUtc": "<UTC ISO-8601 Z>"` and `"windowEndUtc": "<UTC ISO-8601 Z>"` (recommended 2-hour window)
3. Sign with the Administrator's pinned Ed25519 key (`SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`) and verify locally:
   ```bash
   AUTH_DIR="_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-scaleway-custody-rehearsal-20261213"
   ssh-keygen -Y sign \
     -f ~/.ssh/<administrator-signing-key> \
     -n hexalith-s414-scaleway-custody-rehearsal \
     "$AUTH_DIR/authorization.json"

   ssh-keygen -Y verify \
     -f "$AUTH_DIR/allowed-signers" \
     -I jpiquot@itaneo.com \
     -n hexalith-s414-scaleway-custody-rehearsal \
     -s "$AUTH_DIR/authorization.json.sig" < "$AUTH_DIR/authorization.json"
   ```

## 3. Authorized Live Scaleway Execution

1. Run the fail-closed executor (verifies signature, UTC window, and script SHA-256 before any Scaleway API call; stores the new `hexalith-staging-recovery` key exclusively in `~/.config/hexalith-staging-recovery/credentials.env` mode `0600` inside `0700`; writes sanitized receipt with zero secrets):
   ```bash
   AUTH_DIR="_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-scaleway-custody-rehearsal-20261213"
   python3 -B eng/staging-foundation/staging_custody_rehearsal.py execute-authorized \
     --auth-dir "$AUTH_DIR" \
     --admin-env ~/.config/hexalith-recovery/admin.env \
     --custody-dir ~/.config/hexalith-staging-recovery \
     --output "$AUTH_DIR/storage-custody-qualification.json"
   ```
2. Verify restricted custody permissions and sanitized output:
   ```bash
   stat -c '%a %n' ~/.config/hexalith-staging-recovery ~/.config/hexalith-staging-recovery/credentials.env
   sha256sum "$AUTH_DIR/storage-custody-qualification.json"
   ```
3. Confirm in `storage-custody-qualification.json` that:
   - `scalewayResources.kmsKeyProtected` is `true` and `iamPermissions` contains only the 6 least-privilege permissions (no delete, no IAM/AuditTrail write)
   - `rehearsalObject.lockMode` is `COMPLIANCE` (>= 30 days) and `integrityBaselineMatched` is `true`
   - `negativeDenials.allDenied` is `true`
   - `auditTrailCapture.httpStatus` is `200`
   - Zero credentials or `SCW...` access keys appear anywhere in the receipt
4. Bind `storage-custody-qualification.json` (path + SHA-256) to `storage.custodyEvidence` in `eng/staging-foundation/inputs.post-428.candidate.json`.
