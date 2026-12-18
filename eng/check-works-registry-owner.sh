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
git -c submodule.recurse=false clone -q --shared -- "$owner" "$scratch/works"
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
    export WorksRegistryOwnerRoot="$scratch/works" WorksRegistryOwnerRevision="$works_revision"
    export WORKS_REGISTRY_BINDINGS_OUTPUT="$scratch/bindings"
    export HEXALITH_PLATFORM_ROOT="$root" WORKS_REGISTRY_DAPRD_PATH="$HOME/.dapr/bin/daprd"
    python3 -B -c "import pathlib, sys; sys.path.insert(0, 'eng'); import works_toolchain; works_toolchain.qualify(pathlib.Path.cwd(), pathlib.Path.home()/'.dapr/bin/daprd')"
    export WORKS_REGISTRY_OBSERVATIONS="$output"
    export HEXALITH_WORKS_REGISTRY_RUN_ID="${HEXALITH_WORKS_REGISTRY_RUN_ID:-$(python3 -B -c 'import secrets; print(secrets.token_hex(24))')}"
    dotnet build tests/Hexalith.Platform.Works.Tests/Hexalith.Platform.Works.Tests.csproj \
        -c Release --artifacts-path "$scratch/diagnostics" -p:HexalithWorksRegistryQualification=true
    dotnet "$scratch/diagnostics/bin/Hexalith.Platform.Works.Tests/release/Hexalith.Platform.Works.Tests.dll" \
        -class Hexalith.Platform.Works.Tests.WorksRegistryOwnerTests \
        -class Hexalith.Platform.Works.Tests.WorksRegistryOwnerLiveTests -result-xml "$output/owner.xml"
    python3 -B - "$output" "$works_revision" <<'PYTHON'
import os
from pathlib import Path
import sys
sys.path.insert(0, "eng")
from works_registry_evidence import verify_owner
verify_owner(Path(sys.argv[1]), os.environ["HEXALITH_WORKS_REGISTRY_RUN_ID"], sys.argv[2])
PYTHON
    dotnet build src/Hexalith.Platform.EventStoreHost/Hexalith.Platform.EventStoreHost.csproj \
        -c Release --artifacts-path "$scratch/actor" \
        -p:PlatformEventStoreExtensionBindings="$scratch/bindings/works-registry.props"
    (cd "$scratch/actor/bin/Hexalith.Platform.EventStoreHost/release" &&
        sha256sum Hexalith.Platform.EventStoreHost.dll Hexalith.Works.Server.dll Hexalith.EventStore.Server.dll) > "$output/actor.sha256"
fi
