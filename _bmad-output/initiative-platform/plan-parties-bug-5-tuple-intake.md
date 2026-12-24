---
title: 'Restore package image intake for the Platform tuple blocking Parties Bug #5'
type: bugfix
ticket: ''
created: '2026-12-24'
status: built
baseline_revision: '9e2eb47d543c5e470b6243d2cfa955b8c51aa4d9'
route: oneshot
route_source: auto
risk: high
review: thorough
review_source: pinned
lenses_ran: [blind-hunter, edge-case-hunter, verification-gap, intent-alignment]
review_loop_iteration: 0
context: [docs/contracts/module-intake-v1.md, eng/tuple-source-preparation.md]
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

The [failed preflight](https://github.com/Hexalith/Hexalith.Platform/actions/runs/51563370672) stops at current group 29. Three of its 13 cases fail because package provenance now requires Tenants 8.2.4 while intake ends at 8.1.3. The same drift affects Folders 2.7.3 and Conversations 2.5.3. Restore the exact published image and package records for those owners and strengthen the existing regression check without changing selection or counts.

Success requires all 13 cases and all current, base and extension groups to pass at their recorded counts with the existing audits. Report local diagnostics separately from mandatory GitHub Actions and release acceptance. Keep Builds 6.23.2, EventStore 7.5.1 and Tenants 8.2.4, CiCd ownership and all refusal paths intact.

</frozen-after-approval>

## Implementation Notes

The change is a small test adjustment and generated append-only intake data. Keep production resolution strict. In eng/module-intake.json use the existing intake tool with tagged declaration bytes, NuGet packages and registry index digests. Cross-check publication receipts and owner commits. Extend the existing recorded-image case in tests/Hexalith.Platform.Composition.Tests/PlatformCompleteEnvironmentTests.cs to make simultaneous missing or crossed release identities observable.

Generated three new releases and classification entries with eng/module_intake.py. Cross-checked the 17 NuGet payloads against the owner publication file hashes, the locked subset against owner package hashes and seven OCI indexes against their raw registry bytes. Tenants used its successful recovery run. No verified image attestation identity was established, so admission remains closed.

The existing test now compares each executable owner's version, commit and declaration hash before resolving images. With the original intake it reports all three missing releases. The solution builds with 12 warnings. The three local graph audits passed. Party handoff checks require a clean Git revision and will be repeated after committing.

The owner lock check verified 24 packages against the catalog and NuGet.org. The initial local base group correctly rejected four stale Memories archives in the shared cache. Use an isolated NuGet cache for the clean checkout. The signed fixture component and source SDK controls passed locally.

## Plan Change Log

## Review Triage Log

Four lenses ran. No high or medium findings. Four low findings were addressed, two low suggestions were rejected and two concerns were resolved by independent verification.

- Blind review and edge review, low each. A repeated version with only one matching commit could evade aggregation. Select by version first and require exactly one entry.
- Blind review and edge review, low each. Null commit or classification fields could interrupt the summary. Use null-safe access for intake values.
- Blind review, low, rejected. A permanent second fixture to exercise the test's own diagnostic adds complexity. Reproduce the original drift and crossed identities in a disposable checkout.
- Blind review, low, rejected. Duplicating lifecycle classification logic in the image test expands its scope. The intake tool derives the classifications directly and all three match the tagged Git blobs.
- Verification review, false for these records. Independent Buildx raw index hashes verified all seven repository and version pairs, including both Conversations indexes. Keep live registry checks separate from the offline test.
- Intent review, false for missing publication checks. All 17 package payloads and seven indexes including Folders UI were checked independently. The offline regression targets owner identity drift. Hosted qualification remains outstanding.

## Verification

- Check the retained artifact digest and review stdout, stderr and XML.
- Run `python3 -B eng/module_intake.py --check` and `python3 -B eng/test_module_intake.py`. Check the release inputs against independent sources.
- Run `python3 -B eng/run_tuple_ci.py --audit-only --suite current --evidence <fresh-directory>` and repeat for base and extensions.
- Build Release using the verified published tool, exercise all selectors, check XML totals 480, 29 and 27 with zero skips, and run related controls. Document any blocked checks. Only the hosted workflow can qualify the exact source.
