---
type: migration
title: "TEA settings from v6 to v7"
status: draft
created: 2026-12-24
---

# TEA settings from v6 to v7

**Decision requested** — Approve normalizing three booleans and removing five obsolete keys. Separately decide whether to retire the two tracked installer files in a dedicated commit. No live TEA settings changed.

## Settings inventory

The active values are in `_bmad/config.toml` under `[modules.tea]`. Neither custom configuration layer overrides them. The legacy column indicates a matching value in `_bmad/tea/config.yaml`. There are no conflicting legacy answers to restore. The shared project and personal settings in the YAML file are outside TEA.

| Key | Current value | Legacy YAML | Proposed v7 destination |
|---|---|---|---|
| `test_artifacts` | `{project-root}/_bmad-output/test-artifacts` | Yes | Keep in module |
| `tea_use_playwright_utils` | `true` | Yes | Store as `"true"` in module |
| `tea_use_pactjs_utils` | `true` | Yes | Store as `"true"` in module |
| `tea_pact_mcp` | `mcp` | Yes | Keep in module |
| `tea_browser_automation` | `auto` | Yes | Keep in module |
| `tea_execution_mode` | `auto` | Yes | Keep in module |
| `tea_capability_probe` | `true` | Yes | Store as `"true"` in module |
| `test_stack_type` | `auto` | Yes | Keep in module |
| `test_framework` | `auto` | Yes | Keep in module |
| `auto_validate` | `"true"` | No | Keep in module |
| `auto_heal_failures` | `"true"` | No | Keep in module |
| `max_healing_iterations` | `"3"` | No | Keep in module |
| `use_mcp_healing` | `"true"` | No | Keep in module |
| `ci_platform` | `auto` | Yes | Remove and use the Framework default |
| `risk_threshold` | `p1` | Yes | Remove unused key |
| `test_design_output` | `_bmad-output/test-artifacts/test-design` | Yes | Remove unused key |
| `test_review_output` | `_bmad-output/test-artifacts/test-reviews` | Yes | Remove unused key |
| `trace_output` | `_bmad-output/test-artifacts/traceability` | Yes | Remove unused key |

No `tea_evaluations_folder` is set. Keep the Evaluate default `evals`. Neither Framework nor Evaluate needs a customization file. Leave unrelated keys, tables, comments, project files and test artifacts unchanged.

## Installer files and checks

The two tracked candidates are `_bmad/tea/config.yaml` and `_bmad/tea/module-help.csv`. The current skills use TOML. Retaining those files will cause discovery to offer this migration again. The pre-cleanup backup is `.v6-v7-migration-backup-20261224-1402/_bmad/`.

- [x] In an isolated copy, verify all 13 proposed module values are strings and match TEA 4.10.3 defaults. Check all other TOML tables are unchanged.
- [x] Confirm the isolated configuration resolves Framework CI to `auto` and Evaluate to `evals`.
- [ ] After approval, apply only the approved changes. Run the TEA v4 customization migration and check for conflicts.
- [ ] Verify the live merged module settings and both skill defaults again. Record the fate of both installer files and rerun discovery.
