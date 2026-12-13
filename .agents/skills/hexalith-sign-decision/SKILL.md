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

Check `--help` for optional flags (`--dry-run`, `--window-hours`, `--ssh-dir`); keep `--window-hours` within the decision's policy limit when overriding the default.

## Read the result

- After `prepare`: note `windowStartUtc` and `windowEndUtc`, and put only the exact `signingCommand` strings from `decisions[]` in one plain `bash` code block (one line per decision — heredocs, shell functions, or multiline glue can stall on a terminal `>` continuation prompt).
- Stop and wait for the Administrator to sign; never run `ssh-keygen -Y sign`, access private keys, or sign via an agent, because authorization requires the human Administrator's direct custody of the pinned key.
- After `verify`: proceed to the authorized executor only when the command exits 0.

## When it fails

On a non-zero exit, report the stderr line and stop — never hand-edit authorization JSON or craft signing commands, because that bypasses digest and quoting guarantees enforced by fail-closed executors. Exception: if `verify` fails on an expired window, run `prepare --refresh` and present the new command as above.
