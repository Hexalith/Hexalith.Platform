# Story 4.4 repository controls

**In progress. All live work remains on hold.** The CiCd maintainer and
Administrator need to review the CiCd App and Codex connector scopes offline.
Keep both private repositories on hold. The
[December 28 decisions 1A–8A](../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/epic-publish-retained-releases-and-run-the-isolated-staging-environment.md#notes)
cover planning and this runbook only. They authorize no GitHub reads, changes,
probes, credential collection, execution or deployment.

The [October work](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-4/20261007T135137Z-live/summary.md)
published CODEOWNERS and recorded five settings changes under earlier authority.
The [December 2 recheck](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-4/20261202T215444Z-verification-recheck/summary.md)
was blocked. Preserve those results. Apply the
[December 2 approvals 1B, 2B and 3B](../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-apply-publication-and-operations-repository-controls-plan.md#spec-change-log)
when interpreting the reported drift. Neither snapshot establishes current state.

[The policy](desired-state.json) pins Hexalith, Platform, Builds ruleset `19196298`,
Administrator `jpiquot` (6775094), and second owner `tinouit` (183023925). The only
private writers are those two existing owners. Ownership and billing stay
unchanged. GitHub Free remains required. Story 4.12 owns the future publication
identity and its qualification. Grant no publication App bypass here.

## Local commands

Run from the Platform root with Python 3 and its standard library. The test
suite and the three commands below operate offline. Replace the example paths
with owner-controlled paths outside Git. Use a new output file for each run.
There is no apply command. Keep live discovery disabled during offline review.

```sh
run-with-temp python3 -B -m unittest discover -s eng/repository-controls -p 'test_*.py'
python3 eng/repository-controls/controls.py propose \
  --discovery /owner-only/path/reviewed-discovery.json \
  --output /owner-only/path/reviewed-proposal.json
python3 eng/repository-controls/controls.py preflight \
  --baseline /owner-only/path/reviewed-discovery.json \
  --proposal /owner-only/path/reviewed-proposal.json \
  --discovery /owner-only/path/fresh-discovery.json \
  --output /owner-only/path/pre-change-check.json
python3 eng/repository-controls/controls.py verify \
  --baseline /owner-only/path/reviewed-preservation-baseline.json \
  --discovery /owner-only/path/fresh-readback.json \
  --custody /owner-only/path/owner-custody.json \
  --output /owner-only/path/verification.json
```

`verify` and `preflight` return exit code 1 for blocked evidence, 2 for invalid
input, and 0 for passing local consistency. Proposal generation returns 0 even
when it reports observation gaps. Independently review the generated proposal
before preflight. Every report keeps `mutation_authorized` and `operational_acceptance`
false. The verifier also keeps `complete` false. An operator must establish the
authenticity of supplied observations and owner statements and record live
acceptance independently before changing story status.

The retained `20261007T101349Z` snapshot has no pagination proof, contains failed
PAT queries and repository lookup 404s, and lacks owner custody evidence. It
supports draft payloads only. Do not add completeness claims to it, replace its
timestamp, or treat candidate lookup 404s as authoritative absence.

## Separately authorized operational sequence

### Authorization and checkpoints

1. Obtain separate, recorded authorization for live reads and for each proposed
   change. Establish Administrator access and independent owner recovery first.
   For interactive GitHub operations use only the existing `jpiquot` CLI profile.
   Run each authenticated command with
   `env -u GH_TOKEN -u GITHUB_TOKEN GH_CONFIG_DIR="$HOME/.config/gh"`.
   After read approval, verify that `gh api user --jq .login` with that prefix
   returns `jpiquot`. Stop if the profile is unavailable or access is denied.
   Use `gh auth git-credential` for authorized GitHub HTTPS operations. Never
   switch profiles, change defaults, pass token values or expand permissions.
2. With the same prefix and read approval, run
   `python3 eng/repository-controls/controls.py discover --live-read-only --output /owner-only/path/discovery.json`.
   Confirm the pinned Administrator, organization, two owners and Free plan.
   Retain complete paginated GET observations and errors. Reject partial or
   duplicate results, truncated trees, unknown actors and unsupported fields.
   Keep inherited rules in the inspection even if organization rulesets are
   unavailable. Only the specific [owner evidence exceptions](#restricted-api-evidence)
   below apply to restricted App and token listings.
3. Before each action, generate and independently review the exact proposal.
   Retain the policy, discovery and proposal hashes. Check the method, endpoint,
   payload and preconditions against another fresh discovery with `preflight`.
   The 900-second limit applies to current observations, checkpoints and final
   custody evidence. Stop the affected action on drift, missing evidence or a
   rejected field. Rediscover and review a new proposal instead of editing a
   reviewed payload. Retain the immediate readback after each authorized change.
4. Review the individual action and all human prerequisites. Manual App rows
   always report blocked for operator selection and readback. A creation row can
   report `ready-for-human-review` even with restricted App listings. Neither
   result grants authority or establishes preservation. Keep the approved
   pre-change preservation baseline for `verify` separate from later action
   checkpoints. Never substitute the final readback for that baseline.

### Recheck existing protections

Inspect these controls before proposing any repair. Leave matching controls
unchanged. Stop on ambiguous, duplicate or inherited matches to a required
repository ruleset.

| Control | Required observation |
| --- | --- |
| Organization and Platform main | Base permission `read`. Active rule `24657106` on `refs/heads/main` requires a PR and one approving code-owner review, denies force pushes and deletion, and allows only `jpiquot` to bypass. Inspect effective rules too. |
| [Published CODEOWNERS](../../.github/CODEOWNERS) | On Platform `main`, verify `*`, `/.github/workflows/**` and `/.github/CODEOWNERS` all name `@jpiquot`, with zero resolution errors. Any repair needs a reviewed PR with a different author and Administrator approval. Recheck publication before a main ruleset change. |
| Tag creation, December 2 decision 1B | Active rule `24657217` covers `~ALL` with only the Administrator bypass and one interim exclusion, `refs/tags/v[0-9]*`. This lets [source release](../../.github/workflows/source-release.yml) publish with `GITHUB_TOKEN`. The exclusion applies by tag name and cannot restrict creation to that workflow. Story 4.12 must qualify a restricted publication App and remove the exclusion. |
| Tag immutability | Active rule `24657570` denies updates and deletion on `~ALL`, including version tags, with **no exclusions and no bypass**. Keep the creation exception out of this rule. |
| Builds main, December 2 decision 2B | Compare rule `19196298` with the [approved December 2 discovery](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-4/20261202T215444Z-verification-recheck/discovery.json). Preserve deletion and non-fast-forward protection and the entire remaining writable model. Accept an empty bypass list or Administrator alone. Leave an empty list empty. |

Do not restore the superseded Builds PR or status checks. For an authorized
bypass repair, change only `bypass_actors` and compare the entire before and
after models. Unknown fields block the PUT. Leave Builds source, workflows and
submodule untouched.

Retain the separate requirement to test creation and denial of existing-tag
updates and deletion on expressly authorized test refs. Account for permanent
retention of any created tag. Never weaken immutability for cleanup. Settings
readback alone cannot demonstrate these behaviors or establish acceptance.

### Installed Apps before creation

The December 2 baseline (decision 3B) recorded seven Apps and 67 repositories.
Five installations selected all repositories and two already used selected
mode. All seven repository listings returned 403. Use a fresh, complete
owner-visible organization inventory for the actual IDs. A failed listing
leaves membership unknown. Never apply an empty proposed list derived from it.

| December 28 decision | Required owner review and preservation |
| --- | --- |
| 1A · `hexalith-cicd` | **Pending CiCd maintainer and Administrator review.** [AD-7 credentials](../../references/Hexalith.CiCd/_bmad-output/initiative-cicd/architecture-cicd-2026-11-07/architecture-cicd-2026-11-07.md#L220) and [AD-21 onboarding](../../references/Hexalith.CiCd/_bmad-output/initiative-cicd/architecture-cicd-2026-11-07/architecture-cicd-2026-11-07.md#L605) still require all repositories. Obtain approval to move to selected mode, preserve existing grants and workflow restrictions, explicitly enroll future eligible repositories and exclude both private repositories. Job token scope cannot establish installation exclusion. |
| 2A · `chatgpt-codex-connector` | **Pending owner reconciliation.** Agree on the permitted module IDs under [CiCd’s agent App policy](../../references/Hexalith.CiCd/_bmad-output/initiative-cicd/architecture-cicd-2026-11-07/architecture-cicd-2026-11-07.md#L232). Exclude CiCd and Builds. Handle any removals under separate authorization outside 4.4. Use the agreed baseline only after fresh verification. |
| 3A · `codacy-production`, `codecov`, `sonarqubecloud` | For each installation independently, preserve the complete existing organization repository ID set and all permissions when moving to selected mode. |
| 4A · `travis-ci`, `cursor` | Leave both selections unchanged. Verify exact membership separately and confirm Cursor excludes every CiCd-managed repository. Return conflicts to the owners. |

For each separately authorized conversion, use the owner's installation
settings. Recheck every installation after each change. Preserve App identity,
permissions, suspension state and approved repository access. Do not uninstall
integrations or remove unrelated access. Stop for rediscovery and review if
the installation or repository inventory changes.

**Before either creation**, require complete API evidence of
`repository_selection == "selected"` for every installation, including read-only
Apps. Confirm preserved access with exact before and after inventories. Where
a listing returns 403, retain authenticated owner UI evidence of the selection
and preservation at this checkpoint. The final exclusion attestation needs
both real private IDs and can only follow creation.

### Private repositories and workflow audit (6A)

1. Review a fresh checkpoint before **each** creation. Confirm the organization
   read default, App prerequisites, owner identity and name absence in the
   complete organization inventory. A lookup 404 alone proves nothing. Stop
   if the repository already exists. With specific authorization, create
   `Hexalith.Operations` and `Hexalith.Notifications` as private repositories
   with `auto_init: false`. Retain both creation receipts and IDs.
2. Keep the repositories empty. Verify each App excludes both IDs and preserves
   previous access. Prepare fresh post-creation checkpoints for each repository
   to set and read back `default_workflow_permissions: read` and
   `can_approve_pull_request_reviews: false`. A pre-creation checkpoint cannot
   qualify a token change.
3. Measure effective access for all collaborators, owners, members, outside
   collaborators and team members. Inspect repository team grants, inherited
   permissions, custom roles and each user's effective permissions. Only
   `jpiquot` and `tinouit` may write. Reject writable deploy keys.
4. Only after these checks may a named writer add a non-executable README to
   each repository under separate authority. Empty repositories, zero size
   and 404/409 responses cannot prove workflow absence. Inspect every branch
   and tag, resolving nested annotated tags to complete recursive trees.
   Missing objects, cycles or truncation block verification. Audit workflows
   in memory and retain hashes and results only. Add no executable content,
   bots, collaborators, teams, executors, deployment credentials or notification delivery.

### Restricted API evidence

Use complete API observations when available. Preserve failures and never infer
absence from them. Under December 2 decision 3B, only the following fresh GET
failures qualify for authenticated owner evidence from GitHub Settings.
Record the applicable entries under `ui_attestations` in the final custody
input. Each needs an `evidence_reference` and `evidence_sha256` for the
sanitized owner evidence, bound to the exact fresh discovery.

- **App listing, HTTP 403 only.** For each restricted
  `/user/installations/{id}/repositories` listing, record an entry in
  `app_exclusions` keyed by the installation ID as a string. Verify zero Apps
  on both private repositories and confirm existing access was preserved.
  Require `repository_selection: "selected"`,
  `existing_repository_access_preserved: true` and both actual IDs in
  `excluded_private_repository_ids`. The API must still prove selected mode.
- **Organization fine-grained personal access tokens, HTTP 403 or 404 (5A).**
  Inspect both active grants and pending requests, including owners, permission
  extent and repository coverage for writable entries. Record
  `org_pat_inventory` with `complete: true`,
  `no_unauthorized_writable_grants_or_requests: true` and the matching numeric
  `api_unavailable_status`. The verifier accepts one status here. If the two
  restricted reads differ in status, leave verification blocked. Do not
  introduce credentials or expand permissions to obtain access.

Missing, partial, stale or mismatched evidence remains blocked. These exceptions
cannot replace either owner's separate custody statement.

## Workflow permissions and credential custody

Read-only default workflow tokens do **not** cap workflow `permissions` overrides.
The checker inspects every local workflow on every retained branch/tag. It rejects
write scopes, `write-all`, secret credential references and ambiguous YAML forms
such as aliases or escaped mapping keys. It accepts only a conservative subset
with read/none overrides, `{}`, `read-all` or inherited read defaults. More complex
syntax requires review and a supported parser before it can qualify. Keep the
audit intact. Remote reusable workflow internals and runtime custody remain
unproved by this check. This story introduces no execution credentials or executors.

### Separate owner statements (7A)

`jpiquot` and `tinouit` each complete the same checklist independently.
Keep credential values, private keys and raw inventories on the named writers'
devices outside Git. Confirm no other device, runner or secret store holds
credentials able to write to either private repository.

| Inventory kind | Check for each owner |
| --- | --- |
| `classic-pat` | Classic personal access tokens and their write authority |
| `fine-grained-pat` | Owner tokens, permissions and repository scope alongside the separate organization review |
| `app-credentials` | App private keys and installation tokens |
| `deploy-keys` | Both repositories’ key inventories, rejecting any writable deploy key |
| `cached-credentials` | CLI, Git and browser caches |
| `workflow-and-admin-credentials` | Workflow, SSH signing and administration credentials, including runner and secret store access |

Use an authenticated statement per owner with a sanitized reference and
SHA-256 evidence hash per category. Bind both statements and any UI evidence
to the same fresh final discovery digest (`controls.digest(controls.load(path))`)
and both actual numeric repository IDs. The input below illustrates just
one inventory entry. Verification requires all six for each owner. Placeholders
cannot establish custody.

```json
{
  "captured_at_utc": "<fresh UTC timestamp>",
  "discovery_sha256": "<canonical digest of exact readback>",
  "private_repository_ids": ["<Operations ID>", "<Notifications ID>"],
  "no_writable_credentials_outside_named_writer_devices": true,
  "owners": [
    {
      "id": 6775094,
      "login": "jpiquot",
      "inventories": [
        {
          "kind": "classic-pat",
          "complete": true,
          "writable_credentials_on_named_writer_devices_only": true,
          "evidence_reference": "<owner-retained inventory reference>",
          "evidence_sha256": "<SHA-256 of independently reviewed evidence>"
        }
      ]
    }
  ]
}
```

## Operational acceptance

Successful PAT API inventories must include permission extent and writable
grant/request repository coverage. Reject unauthorized writable owners.
Missing, empty or undocumented permission values and missing scope data stay
blocked. Sanitization that discards permission metadata blocks the observation.
Block unknown effective permission levels. Positive collaborator push, maintain
or admin flags still count as writable authority when a separate permission
response omits those capabilities.

1. Confirm the reviewed preservation baseline contains the approved Builds
   model and the complete pre-change installation inventory. For each API
   comparison use the complete historical organization
   repository list for an all-repository App or its original membership list
   for a selected App. Historical baselines do not expire. Failed GETs cannot
   establish preservation. Use the [restricted listing procedure](#restricted-api-evidence)
   only where applicable.
2. Run `verify` against the fresh full readback, reviewed preservation baseline
   and bound custody input. Resolve any finding before acceptance. Keep the
   original observations, failures, sanitized evidence and hashes.
3. A human reviewer must authenticate both statements and check identities,
   coverage, storage locations, evidence hashes and any UI records. Confirm
   all controls and required probe results. Local checks, boolean assertions
   and synthetic fixtures cannot establish operational acceptance.
4. Record explicit operational acceptance before updating Story 4.4. Until
   then keep it `in-progress`. No downstream work or other hold is released
   by this runbook.

## Rollback and Administrator recovery

Retain pre-change JSON, exact reviewed payloads and fresh checkpoints before
each mutation. Record results, readbacks and SHA-256 hashes. Keep the Administrator's
authenticated device and independent owner recovery access available throughout.
Organization owners retain the power to edit rulesets.

If an API rejects a payload or readback differs, stop that action and retain its
error. Prefer repairing the scoped change while retaining the intended boundary.
Any rollback that restores write defaults or a broader bypass requires a separate
reviewed incident decision and leaves 4.4 incomplete. Restore Builds only from its
exact reviewed previous writable model, preserving all checks. An App selection
rollback must preserve the previous repository set and continue excluding private
repositories. Switching back to all would violate the boundary. Do not delete a
repository or revoke unrelated integrations/credentials as an automatic rollback.

Administrator's creation bypass cannot change/delete an existing tag because the
immutable ruleset has no bypass. Exceptional recovery requires an explicitly
reviewed owner policy edit, retained lineage and restored verification.
Do not use recovery to grant a speculative publication identity or change
organization ownership, billing or cluster state.

For future operational review, consult the API contracts for
[repository rulesets](https://docs.github.com/en/rest/repos/rules) and
[workflow defaults and overrides](https://docs.github.com/en/organizations/managing-organization-settings/disabling-or-limiting-github-actions-for-your-organization).
