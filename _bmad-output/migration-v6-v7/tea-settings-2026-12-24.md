---
type: migration
title: "TEA settings from v6 to v7"
status: done
created: 2026-12-24
---

# TEA settings from v6 to v7

The user approved migration and a dedicated local commit for both legacy files. Commit `7eb0f4d7` normalized three booleans and removed five obsolete keys. Commit `6fe7c11c` removed the two installer files after the live settings passed verification.

The TEA v4 customization tool found no legacy overrides. The merged configuration contained exactly 13 string values before and after the removal. Framework CI resolved to `auto` and Evaluate to `evals`. No customization files were needed. All other TOML tables were unchanged. BMAD reported all seven modules current, no problems, and no pending settings.

## Verified module settings

~~~toml
[modules.tea]
test_artifacts = "{project-root}/_bmad-output/test-artifacts"
tea_use_playwright_utils = "true"
tea_use_pactjs_utils = "true"
tea_pact_mcp = "mcp"
tea_browser_automation = "auto"
tea_execution_mode = "auto"
tea_capability_probe = "true"
test_stack_type = "auto"
test_framework = "auto"
auto_validate = "true"
auto_heal_failures = "true"
max_healing_iterations = "3"
use_mcp_healing = "true"
~~~

## Settings before migration

The values came from `_bmad/config.toml` under `[modules.tea]`. Neither custom configuration layer overrides them. The legacy column records a matching value in `_bmad/tea/config.yaml`. There are no conflicting legacy answers to restore. The shared project and personal settings in the YAML file are outside TEA.

| Key | Previous value | Legacy YAML | Final v7 destination |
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

No `tea_evaluations_folder` was set. The migration preserved the Evaluate default and left test artifacts in place.

## Installer files and checks

The two files removed were `_bmad/tea/config.yaml` and `_bmad/tea/module-help.csv`. The current skills use TOML. The pre-cleanup backup is `.v6-v7-migration-backup-20261224-1402/_bmad/`.

- [x] In an isolated copy, verify all 13 proposed module values are strings and match TEA 4.10.3 defaults. Check all other TOML tables are unchanged.
- [x] Confirm the isolated configuration resolves Framework CI to `auto` and Evaluate to `evals`.
- [x] After approval, apply only the approved changes. Run the TEA v4 customization migration and check for conflicts.
- [x] Verify the live merged module settings and both skill defaults again. Record the fate of both installer files and rerun discovery.
