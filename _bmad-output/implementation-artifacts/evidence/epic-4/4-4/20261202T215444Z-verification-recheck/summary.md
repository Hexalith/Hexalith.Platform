# Story 4.4 verification recheck (2026-12-02)

Story 4.4 remains **in-progress**. Fresh sanitized read-only GET discovery completed
at `2026-12-02T21:54:44.184935+00:00` as `jpiquot` (`6775094`), retaining 44
observations and 67 organization repositories. No remote mutation, commit, push,
or owner custody assertion was made.

## Still-passing controls

- Organization `Hexalith` (`80614290`): GitHub Free plan, `default_repository_permission`
  is `read`, owners are exactly `jpiquot` (`6775094`) and `tinouit` (`183023925`),
  with zero additional members, outside collaborators, or teams.
- `.github/CODEOWNERS` on Platform `main`: exact policy audit passes (`result: pass`)
  and GitHub returns zero resolution errors (`errors: []`).
- Platform `main` ruleset `24657106` (`Platform main reviewed changes`): active,
  `refs/heads/main`, deletion and non-fast-forward denied, PR with 1 approving
  code-owner review required, sole bypass `jpiquot` (`6775094`).
- Platform immutable tags ruleset `24657570` (`Platform immutable tags`): active,
  `~ALL`, `exclude: []`, update and deletion denied, empty bypass list (`[]`).

## Live drift detected since 2026-10-07 (requires human review / reconciliation)

1. **Platform tag creation authorization (`24657217`)**: updated on
   `2026-11-07T00:20:46.245+01:00` to set `conditions.ref_name.exclude` to
   `["refs/tags/v[0-9]*"]` (previously `[]`). This fails
   `platform-ruleset-policy-mismatch` against the frozen Story 4.4 policy, which
   requires `~ALL` with no exclusions until Story 4.12 supplies a qualified
   publication identity. Reverting it unilaterally could break
   `.github/workflows/source-release.yml`; per the drift rule, no mutation was
   applied without human review.
2. **Builds `Protect main` ruleset (`19196298`)**: updated on
   `2026-11-08T21:25:52.675+01:00`. `bypass_actors` is now `[]` (previously
   `[jpiquot]`), and both `pull_request` (squash) and `required_status_checks`
   (Codacy, SonarCloud, commitlint) were removed, leaving only `deletion` and
   `non_fast_forward`. A separate tag ruleset `26812219` (`v tags`) was also
   added on `2026-11-08`. This fails `builds-settings-or-checks-changed` against
   the reviewed 2026-10-07 baseline; no mutation was applied without human review.
3. **Installed GitHub Apps set (`organization_installations`)**: changed from 8
   Apps on 2026-10-07 to 7 Apps on 2026-12-02 (`installed-app-set-changed-from-reviewed-baseline`).
   Removed: `semgrep-app` (`31617019`), `cursor` (`71268337`), `claude` (`93548476`).
   Added: `hexalith-cicd` (`179966090`, `all`) and `cursor` (`182926560`, `selected`).
   Current 7 Apps:
   - Selecting `all` (5): `31626264` (`codacy-production`), `31641834` (`codecov`),
     `77847816` (`chatgpt-codex-connector`), `97329264` (`sonarqubecloud`),
     `179966090` (`hexalith-cicd`).
   - Selecting `selected` (2): `31615326` (`travis-ci`), `182926560` (`cursor`).

## Unresolved external / human blockers

- **App selection conversion & coverage (403):** All 7 `/user/installations/{id}/repositories`
  queries return HTTP 403 under `gh`'s classic OAuth token (`gho_*`). GitHub's REST
  API exposes no endpoint to switch `repository_selection` from `all` to `selected`;
  an organization owner must manually convert the 5 `all`-repository Apps to
  `selected` (preserving all 67 existing repositories) in GitHub Organization
  Settings and capture verifiable per-App repository coverage readbacks (including
  `travis-ci` and `cursor`).
- **Fine-grained PAT inventories (404):** Both `orgs/Hexalith/personal-access-tokens`
  and `orgs/Hexalith/personal-access-token-requests` return HTTP 404 under the
  classic OAuth token. GitHub requires a fine-grained PAT or GitHub App token with
  organization PAT read permissions; 404 is retained as unavailable, never absence.
- **Private repositories (`Hexalith.Operations`, `Hexalith.Notifications`):**
  Both remain absent from the complete 67-repository organization inventory (lookup
  404). Creation remains blocked (`exclude-all-repository-apps-first`) until all
  installed Apps are converted to `selected` and their existing access is proved
  preserved.
- **Dual-owner credential custody:** Authenticated custody statements from both
  `jpiquot` (`6775094`) and `tinouit` (`183023925`) covering all six inventory
  kinds and bound to the created private repository IDs and fresh final discovery
  digest remain outstanding.

## Verification results

- `python3 -m unittest discover -s eng/repository-controls -p 'test_*.py'` -- 56/56 pass.
- `preflight.json` -- `blocked` (exit 1), `mutation_authorized: false`, `operational_acceptance: false`.
- `verification.json` -- `blocked` (exit 1), 71 issues, `complete: false`, `operational_acceptance: false`.
- `git diff --check` and `sprint-status.yaml` parse checks pass; Story 4.4 stays `in-progress`.
- `SHA256SUMS` hashes every retained evidence file in this directory except itself.
