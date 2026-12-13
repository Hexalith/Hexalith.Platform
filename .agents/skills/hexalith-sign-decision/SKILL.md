---
name: hexalith-sign-decision
description: "Prepares and verifies Administrator OpenSSH decision signatures. Use when the user says 'sign this decision', 'give me the signing command', 'sign authorization.json', 'refresh the signing window', or 'verify the decision signature', or when an Administrator-signed authorization.draft.json awaits a detached ssh-keygen signature."
---
# Hexalith Decision Signer

Prepares unsigned Administrator `authorization.json` files with a fresh bounded UTC window and verifies detached `.sig` files against pinned `allowed-signers` so fail-closed executors can proceed.

## Run

Prepare one or more decision directories (from `authorization.draft.json`, or pass `--refresh` to renew an expired UTC window on an existing `authorization.json`):

```bash
uv run "{skill-root}/scripts/sign_decision.py" prepare <decision-dir> [<decision-dir> ...]
```

Verify signed decisions after the Administrator signs:

```bash
uv run "{skill-root}/scripts/sign_decision.py" verify <decision-dir> [<decision-dir> ...]
```

See `--help` for optional flags (`--dry-run`, `--window-hours`, `--ssh-dir`); keep `--window-hours` within the decision's policy limit (default `2`, max `24`).

## Read the result

- After `prepare`: check `ok: true`, note `windowStartUtc` and `windowEndUtc`, and put only the exact `signingCommand` strings from `decisions[]` in one plain `bash` block, one line per decision — no heredocs, shell functions, or multiline glue (those stall on a terminal `>` prompt).
- Stop and wait for the Administrator to sign; never run `ssh-keygen -Y sign` yourself or read private key files, because authorization requires the human Administrator's direct custody of the pinned key.
- After `verify`: proceed to the authorized executor only when exit code is 0, `ok: true`, and every entry reports `signatureVerified: true`, `windowActive: true`, and `authorizationGranted: true`.

## When it fails

On a non-zero exit, report the stderr line and stop — never hand-edit authorization JSON or craft signing commands, because that bypasses digest and quoting guarantees enforced by fail-closed executors:

- **Artifact SHA-256 mismatch:** tell the user which file drifted so they review it or regenerate the draft before signing.
- **No matching local SSH public key:** tell the user the expected `pinnedSshKeyFingerprint` to sign on the workstation holding that key (or retry with `--ssh-dir`).
- **Expired window on `verify`:** run `prepare --refresh` and present the new single-line command.
