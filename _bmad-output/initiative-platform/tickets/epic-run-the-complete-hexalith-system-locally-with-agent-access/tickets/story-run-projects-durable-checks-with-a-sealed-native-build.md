---
id: 27
type: story
title: "Run Projects durable checks with a sealed native build"
parent: epic-run-the-complete-hexalith-system-locally-with-agent-access
covers: [R2, R3, R5, R9, R10]
invariants: [C1, C2]
context: [_bmad-output/initiative-platform/success-measures.md, docs/contracts/candidate-and-attachment-policy-v1.md, docs/contracts/test-environment-v1.md, _bmad-output/initiative-platform/tickets/epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-record-sm-2-evidence-across-every-workspace-result.md, docs/domain-module-enrollment.md]
after: [25, 26, '1.13']
refined: true
hitl: true
risk: high
---

# Run Projects durable checks with a sealed native build

## Description

**Repositories** · Hexalith.Projects owns adoption and durable suites. Hexalith.Platform owns native composition. Hexalith.Builds owns sealing. Hexalith.CiCd owns the managed job.

**Depends on** · 3.25, 3.26, 1.13.

After 3.25 and 3.26, the Projects and Platform maintainers review the pending 1.13 handoff. Require the compatible published repair from [CiCd 1.323](../../../../../references/Hexalith.CiCd/_bmad-output/initiative-cicd/tickets/epic-cicd/tickets/story-fix-platform-native-preparation-for-projects-result.md) before relying on [1.18 migration](../../../../../references/Hexalith.CiCd/_bmad-output/initiative-cicd/tickets/epic-cicd/tickets/story-migrate-projects-plan.md). Reuse those repairs.

## Requirements

- **R2** · WHEN resolving Projects, Platform shall load one compatible Aspire CLI and hosting assembly across the declared closure including Conversations.
- **R5** · WHEN preparing package tests, Builds shall seal the audited Release outputs under the exact tagged Platform and matching producer.
- **R3** · WHEN running durable tests, Projects shall verify persisted state through both real-service profiles.
- **R10** · IF a native receipt or its independent digest is missing or changed, THEN the runner shall refuse the package profile.
- **R9** · WHEN verifying the owner SHA, CiCd shall retain the exact durable package results and finalizer.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope.
- Apply the [shared owner checks](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#verifying-an-owner-row) in full. Keep SM-2, SM-3 and candidate acceptance separate.

## Verification

Use the shell functions and isolation procedure in [Verifying an owner row](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#verifying-an-owner-row). Retain local and exact-source CI results separately.

```bash
owner_workspace Projects
isolated_project
validate_owner
aspire --version
run_profile source durable-story-7-1
module_cli prepare-build --manifest "$m" --mode package --workspace "$TMPDIR/project-prep" --output json > "$TMPDIR/prep.json"
project="$PWD/tests/Hexalith.Projects.Platform.IntegrationTests"
csproj="$project/Hexalith.Projects.Platform.IntegrationTests.csproj"
python3 - "$TMPDIR/prep.json" "$csproj" <<'PY'
import json, os, subprocess, sys
env = dict(os.environ, **json.load(open(sys.argv[1]))["buildPreparation"]["environment"])
subprocess.run(["dotnet", "build", sys.argv[2], "-c", "Release", "--disable-build-servers"], env=env, check=True)
PY
jq -n --arg p "$csproj" --arg d "$project" '[{role:"test.durable-story-7-1-package",project:$p,entry:($d+"/bin/Release/net11.0/Hexalith.Projects.Platform.IntegrationTests.dll"),assets:($d+"/obj/project.assets.json")}]' > "$TMPDIR/inputs.json"
module_cli prepare-native-build --manifest "$m" --build-inputs "$TMPDIR/inputs.json" --workspace "$TMPDIR/native" --output json > "$TMPDIR/seal.json"
digest=$(jq -er 'select(.status=="prepared") | .nativeBuildReceiptSha256' "$TMPDIR/seal.json")
run_profile package durable-story-7-1-package --prepared-native-build "$TMPDIR/native/receipt.json" --prepared-native-build-sha256 "$digest"
```

Verify the actual audited output paths before sealing. Resolve `HXW011` untagged Platform `b27394c7`, `HXW009` Builds `4abb3245` versus `0818c1c0`, `HXW010` CLI 6.23.2 below 6.24.5 and `HXR015/HXP020` Aspire 17.0.1 versus 17.0.2. Check hosting inventory, selectors, Dapr and tracked EventStore image findings. Require named `HXW013` refusal without sealing. No exact CI existed for `72e01186`. Ordinary integration output cannot replace the durable receipt.

## References

- Parent — [Epic 3 requirements](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#requirements) and [recorded blockers](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#evidence-at-the-stop).
- Evidence — [success measures](../../../success-measures.md) and the 2026-12-31 SM-3 observations for Story 3.12.
- Contracts — [test environment](../../../../../docs/contracts/test-environment-v1.md) and [candidate and attachment policy](../../../../../docs/contracts/candidate-and-attachment-policy-v1.md).
- Adoption — [domain enrollment](../../../../../docs/domain-module-enrollment.md).

## Notes

- High risk. A rebuilt test could replace the sealed one. Replace one DLL in scratch and verify the runner refuses it. Projects remains excluded as a candidate.
