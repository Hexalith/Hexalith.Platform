# Smithy Execution Plan: `hexalith-sign-decision`

- **Name:** `hexalith-sign-decision`
- **Purpose & consumer:** Prepares unsigned Administrator `authorization.json` files with a fresh bounded UTC window, hands the human Administrator one paste-safe single-line `ssh-keygen -Y sign` command per decision (no heredocs or multiline scripts), and verifies each detached `.sig` against pinned `allowed-signers` so downstream executors can run fail-closed.
- **Description:** `Prepares and verifies Administrator OpenSSH decision signatures. Use when the user says 'sign this decision', 'give me the signing command', 'sign authorization.json', 'refresh the signing window', or 'verify the decision signature', or when an Administrator-signed authorization.draft.json awaits a detached ssh-keygen signature.`
- **Shape:** `script-utility`
- **Registration:** `single-skill-module` (`bmod.toml` + `help/routing.toml`)
- **Approach:** `lean`
- **Target:** `.agents/skills/hexalith-sign-decision/`
- **Script unit tests:** `tests/hexalith-sign-decision/test_sign_decision.py`
- **Files:**
  - `SKILL.md` — concise destination-driven instructions directing the agent to run `scripts/sign_decision.py prepare`, present only its exact single-line `ssh-keygen -Y sign` command(s), and run `verify` once signed.
  - `scripts/sign_decision.py` — stdlib-only CLI with `prepare` (draft -> unsigned `authorization.json` or expired-window refresh, verifies pinned artifact SHA-256s and `allowed-signers`, resolves `~/.ssh/*.pub` matching `pinnedSshKeyFingerprint` without touching private keys, prints exact single-line `ssh-keygen -Y sign` commands) and `verify` (checks detached `.sig` via `ssh-keygen -Y verify`, `authorizationGranted: true`, and active UTC window).
  - `bmod.toml` — single-skill module manifest (`[bmod]`, `[skill]`, `[skill.help]`).
  - `help/routing.toml` — help routing entry.
  - `tests/hexalith-sign-decision/test_sign_decision.py` — offline unit tests outside the skill.

## Rests on

- Triggering failure in session: handing a multi-line bash script with a `python3 <<'PY'` heredoc caused the user's terminal to stall on a `>` continuation prompt instead of signing cleanly.
- Consumer bar: the human Administrator can copy-paste a single `ssh-keygen -Y sign` line per decision without shell quoting/heredoc traps, and downstream fail-closed executors receive a verified `authorization.json` + `.sig` inside an active UTC window.
- Scope confirmed by user (`yes`): covers `prepare`, single-line `ssh-keygen -Y sign` handoff, `verify`, and refreshing an expired UTC window on an existing `authorization.json`.
- Registration confirmed by user (`single`): single-skill module in `.agents/skills/hexalith-sign-decision/` with its own `bmod.toml` and `help/routing.toml`.
- Environment: Hexalith Platform repo with `.agents/skills/` as live skill root and BMad 7.2.1 installed.

## Changes

- Trial trace showed the subagent read all 473 lines of `scripts/sign_decision.py` just to check whether `--dry-run` existed; added `--dry-run` to the optional-flags summary in `SKILL.md`.
