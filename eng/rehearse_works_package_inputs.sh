#!/usr/bin/env bash
# Offline owner fixture only. Run from a Platform copy inside run-with-temp.
set -euo pipefail
: "${WORKS_PROPOSAL:?}" "${CICD_PROPOSAL:?}" "${BUILDS_PROPOSAL:?}" "${POLYMORPHIC_REPO:?}" "${EVIDENCE:?}"
source eng/prepare_registry_rehearsal.sh
export WORKS_PRODUCT="$WORKS_ROOT" WORKS_PRODUCT_REVISION
WORKS_PRODUCT_REVISION=$(git -C "$WORKS_PRODUCT" rev-parse HEAD)
export WORKS_ROOT="$registry_fixture/coordinator" CICD_ROOT="$registry_fixture/cicd"
export HexalithBuildsRoot="$CICD_ROOT/references/Hexalith.Builds"
builds=27a6f6b1123fdc961388b149a0145ffa406a9f97

# Use only the named changes from the three local successor worktrees.
proposal_copy() {
    local source=$1 target=$2 revision=$3 path
    shift 3
    test "$(git -C "$source" rev-parse HEAD)" = "$revision"
    registry_checkout "$source" "$target" "$revision"
    for path in "$@"; do
        install -D -m 644 "$source/$path" "$target/$path"
    done
}

proposal_copy "$WORKS_PROPOSAL" "$WORKS_ROOT" f52027da10aa4ae0c4f3f605bd77339b50854c4d \
    scripts/verify-package-inputs.py scripts/tests/test_platform_parity_ci.py .github/actions/package-inputs/action.yml
proposal_copy "$CICD_PROPOSAL" "$CICD_ROOT" 22d62df6ce9fc4a7816c70e97b8132be537571fe \
    tools/works_package_qualification.py tools/tests/test_works_package_qualification.py tools/tests/test_works_package_qualification.py.lock
proposal_copy "$BUILDS_PROPOSAL" "$HexalithBuildsRoot" "$builds" \
    Github/lib/works_package_rehearsal.py Github/lib/tests/test_release_state.py
registry_checkout "$PWD" "$WORKS_ROOT/references/Hexalith.Platform" 5c9e5cabe0d923a0bc2187c0567e0effe203d9d7
registry_checkout "$BUILDS_REPO" "$WORKS_PRODUCT/references/Hexalith.Builds" "$builds"
registry_checkout "$EVENTSTORE_REPO" "$WORKS_PRODUCT/references/Hexalith.EventStore" 713f7c77071133f39b4246d3fc15b7ec63d9880f
registry_checkout "$POLYMORPHIC_REPO" "$WORKS_PRODUCT/references/Hexalith.PolymorphicSerializations" 42d990413c128f735d73cbffa4382d7a8a617d03

(cd "$WORKS_ROOT" && python3 -B -m unittest discover -s scripts/tests -p 'test_platform_parity_ci.py' -v)
(cd "$CICD_ROOT" && python3 -B tools/tests/test_works_package_qualification.py -v)
(cd "$HexalithBuildsRoot" && python3 -B -m unittest discover -s Github/lib/tests -p 'test_release_state.py' -k ReleaseStateTests -v)

# Execute the staged composite step, without Actions, then challenge the full validator
# with the actual package report. Never call the coordinator entry point.
cd "$WORKS_ROOT"
python3 -B - <<'PY'
import os
from pathlib import Path
import runpy
import subprocess
import yaml

step, = yaml.safe_load(Path(".github/actions/package-inputs/action.yml").read_bytes())["runs"]["steps"]
subprocess.run(["bash", "-eu", "-o", "pipefail", "-c", step["run"]], check=True)
scratch = Path(os.environ["TMPDIR"])
report = (scratch / "works-packages/report.json").read_bytes()
gate = scratch / "gate"
gate.mkdir()
(gate / "ledger.json").write_bytes(report)
check = runpy.run_path("scripts/verify-platform-parity-ci.py")["require_complete_gate"]
try:
    check(scratch, "0" * 64)
except ValueError as error:
    if str(error) != "Canonical gate did not use the Release/package CI profile":
        raise
else:
    raise ValueError("Package inputs incorrectly accepted as full parity")
with (Path(os.environ["EVIDENCE"]) / "works-package-inputs.json").open("xb") as result:
    result.write(report)
PY
