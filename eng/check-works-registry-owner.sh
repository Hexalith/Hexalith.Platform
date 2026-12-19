#!/usr/bin/env bash
# Run from a clean Platform snapshot. An alternate local Works checkout is diagnostic only.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"
owner="$(realpath "${1:-$root/references/Hexalith.Works}")"
output="${2:?supply a fresh output directory}"
mkdir "$output"
output="$(realpath "$output")"
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
export TMPDIR="$scratch" TMP="$scratch" TEMP="$scratch" RUNNER_TEMP="$scratch"
export DOTNET_PROCESSOR_COUNT="${DOTNET_PROCESSOR_COUNT:-4}"
export DOTNET_CLI_DO_NOT_USE_MSBUILD_SERVER=1 MSBUILDDISABLENODEREUSE=1 UseSharedCompilation=false
unset GITHUB_ENV PlatformWorksRuntimeRoot WorksAllowLocalEventStoreCandidate
platform_revision="$(git rev-parse HEAD)"
works_revision="$(git -C "$owner" rev-parse HEAD)"
if [[ "${3:-}" != "--live-diagnostic" || "${GITHUB_ACTIONS:-}" == "true" ]]; then
    test "$(realpath "$owner")" = "$root/references/Hexalith.Works"
    test "$works_revision" = "$(git rev-parse HEAD:references/Hexalith.Works)"
fi
echo "Platform $platform_revision Works $works_revision"
python3 -B eng/verify-platform-pins.py
python3 -B eng/run_tuple_ci.py --audit-only --suite current --evidence "$scratch/audit"
cp "$scratch/audit/tuple-ci-result.json" "$output/"
cp "$scratch/audit/builds/artifact-identity.json" "$output/"

# Use only direct dependencies. Never initialize a nested submodule.
# A normal Git object database lets Source Link stamp the loaded Works.Server
# assembly with the actual revision. Alternates can leave the revision unset.
git -c submodule.recurse=false clone -q --no-local -- "$owner" "$scratch/works"
cd "$scratch/works"
git checkout -q --detach "$works_revision"
for name in Builds Commons EventStore McpCli Parties PolymorphicSerializations Tenants; do
    peer="Hexalith.$name"
    test -d "$root/references/$peer/src"
    rmdir "references/$peer"
    ln -s "$root/references/$peer" "references/$peer"
done
rmdir references/Hexalith.Platform
git -c submodule.recurse=false clone -q --shared -- "$root" references/Hexalith.Platform
git -C references/Hexalith.Platform checkout -q --detach "$platform_revision"
export HexalithBuildsRoot="$root/references/Hexalith.Builds"
export HexalithEventStoreRoot="$root/references/Hexalith.EventStore"
HexalithBuildsPublishedToolRoot="$(python3 -B scripts/prepare-platform-builds.py)"
export HexalithBuildsPublishedToolRoot
cmp "$HexalithBuildsPublishedToolRoot/Hexalith.Builds.Tooling.dll" \
    "$scratch/audit/builds/published/tools/net11.0/any/Hexalith.Builds.Tooling.dll"
test "$(git -C "$root" rev-parse HEAD)" = "$platform_revision"
dotnet build tests/Hexalith.Works.IntegrationTests/Hexalith.Works.IntegrationTests.csproj \
    -c Release --artifacts-path "$scratch/sdk"
dotnet "$scratch/sdk/bin/Hexalith.Works.IntegrationTests/release/Hexalith.Works.IntegrationTests.dll" \
    -class Hexalith.Works.IntegrationTests.WorksSdkProofPreparationTests -result-xml "$output/preparation.xml"
python3 -B - "$output/preparation.xml" <<'PYTHON'
import sys
import xml.etree.ElementTree as ET
tests = ET.parse(sys.argv[1]).findall(".//test")
if len(tests) != 1 or tests[0].get("result") != "Pass" or tests[0].get("method") != "PublishedSdkPreparesTheRealDeclaredProofAndGuardsItsStartAsync":
    raise SystemExit("Published SDK preparation test did not pass exactly once.")
PYTHON
if [[ "${3:-}" == "--live-diagnostic" ]]; then
    cd "$root"
    # Bind the binaries from the exact SDK preparation above. Platform CI rejects
    # foreign project references, including the disposable owner checkout.
    export WorksRegistryOwnerBin="$scratch/sdk/bin/Hexalith.Works.IntegrationTests/release"
    export WorksRegistryOwnerRoot="$scratch/works" WorksRegistryOwnerRevision="$works_revision"
    export HEXALITH_PLATFORM_ROOT="$root" WORKS_REGISTRY_DAPRD_PATH="$HOME/.dapr/bin/daprd"
    python3 -B -c "import pathlib, sys; sys.path.insert(0, 'eng'); import works_toolchain; works_toolchain.qualify(pathlib.Path.cwd(), pathlib.Path.home()/'.dapr/bin/daprd')"
    export WORKS_REGISTRY_DIAGNOSTIC_PATH="$output/owner-diagnostic.json"
    export WORKS_REGISTRY_PLATFORM_REVISION="$platform_revision"
    export HEXALITH_WORKS_REGISTRY_RUN_ID="${HEXALITH_WORKS_REGISTRY_RUN_ID:-$(python3 -B -c 'import secrets; print(secrets.token_hex(24))')}"
    export WORKS_REGISTRY_HOST_REPORT="$output/actor-startup.json"
    dotnet build tests/Hexalith.Platform.Works.Tests/Hexalith.Platform.Works.Tests.csproj \
        -c Release --artifacts-path "$scratch/diagnostics" -p:HexalithWorksRegistryQualification=true
    dotnet "$scratch/diagnostics/bin/Hexalith.Platform.Works.Tests/release/Hexalith.Platform.Works.Tests.dll" \
        -class Hexalith.Platform.Works.Tests.WorksRegistryOwnerTests \
        -class Hexalith.Platform.Works.Tests.WorksRegistryActorHostTests \
        -class Hexalith.Platform.Works.Tests.WorksRegistryOwnerLiveTests \
        -result-xml "$output/owner-diagnostic.xml"
    test -s "$WORKS_REGISTRY_DIAGNOSTIC_PATH"
    test -s "$WORKS_REGISTRY_HOST_REPORT"
    python3 -B - "$output/owner-diagnostic.xml" <<'PYTHON'
import os
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
sys.path.insert(0, "eng")
from works_registry_evidence import load_report, verify_owner_diagnostics
verify_owner_diagnostics(load_report(Path(os.environ["WORKS_REGISTRY_HOST_REPORT"])),
                         load_report(Path(os.environ["WORKS_REGISTRY_DIAGNOSTIC_PATH"])),
                         os.environ["HEXALITH_WORKS_REGISTRY_RUN_ID"], os.environ["WORKS_REGISTRY_PLATFORM_REVISION"],
                         os.environ["WorksRegistryOwnerRevision"])
tests = ET.parse(sys.argv[1]).findall(".//test")
required = {
    "OnlyTheRequestedParentInTheOriginalTenantCanAdmit",
    "ActorRegistrationReadsOwnerBytesAndRequiresCurrentCreating",
    "ActorHostValidatesRunScopedOwnerIntentsBeforeServing",
    "OwnerAdmissionAndFencedCreationPersistAcrossActorRestart",
}
if len(tests) != len(required) or {t.get("method") for t in tests if t.get("result") == "Pass"} != required:
    raise SystemExit("Incomplete Works Registry owner diagnostics.")
PYTHON
fi
