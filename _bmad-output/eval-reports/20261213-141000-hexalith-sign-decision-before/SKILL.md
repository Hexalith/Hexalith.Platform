---
name: hexalith-sign-decision
description: "Prepares and verifies Administrator OpenSSH decision signatures. Use when the user says 'sign this decision', 'give me the signing command', 'sign authorization.json', 'refresh the signing window', or 'verify the decision signature', or when an Administrator-signed authorization.draft.json awaits a detached ssh-keygen signature."
---
# Hexalith Decision Signer

Prepares unsigned Administrator `authorization.json` files with a fresh bounded UTC window, emits one paste-safe single-line `ssh-keygen -Y sign` command per decision, and verifies detached `.sig` files against pinned `allowed-signers` so fail-closed executors can proceed. The script does the work; this file says how to run it and what to hand the Administrator.

## Run

Prepare one or more decision directories (from `authorization.draft.json`, or pass `--refresh` to renew an expired UTC window on an existing `authorization.json`):

```bash
uv run "{skill-root}/scripts/sign_decision.py" prepare <decision-dir> [<decision-dir> ...]
```

Verify signed decisions after the Administrator signs:

```bash
uv run "{skill-root}/scripts/sign_decision.py" verify <decision-dir> [<decision-dir> ...]
```

`--help` lists optional flags (`--window-hours`, `--refresh`, `--ssh-dir`, `--dry-run`). Keep `--window-hours` within the decision's policy limit (default `2`, max `24`).

## Read the result

Both subcommands print one JSON object on stdout with `ok` and `decisions[]`.

- After `prepare`: check `ok: true`, note `windowStartUtc` and `windowEndUtc`, and present **only** the exact `signingCommand` strings from `decisions[]` in one plain `bash` code block — one line per decision, with no heredocs, shell functions, or multiline glue that can stall on a terminal `>` continuation prompt. Stop and wait for the Administrator to sign; never run `ssh-keygen -Y sign` yourself or read private key files.
- After `verify`: proceed to the authorized executor only when `ok: true` and every entry has `signatureVerified: true`, `windowActive: true`, and `authorizationGranted: true`.

## When it fails

A non-zero exit prints one line on stderr saying why. Report that line to the user; do not rewrite JSON or craft signing commands by hand.

- **Artifact SHA-256 mismatch:** tell the user which artifact drifted so they review or regenerate the draft before signing.
- **No matching local SSH public key:** tell the user the expected `pinnedSshKeyFingerprint` and ask them to sign on the workstation holding that key (or pass `--ssh-dir`).
- **Expired window on `verify`:** run `prepare --refresh` to issue a fresh UTC window and give the new single-line `ssh-keygen -Y sign` command.
