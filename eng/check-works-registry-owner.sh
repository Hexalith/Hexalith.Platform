#!/usr/bin/env bash
# Run against the physical Works owner pinned by this clean Platform snapshot.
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
test "$owner" = "$root/references/Hexalith.Works"
python3 -B - "$works_revision" <<'PYTHON'
import sys
from pathlib import Path
sys.path.insert(0, "eng")
from works_host_snapshot import pinned_owner, registry_owner_identity
root = Path.cwd()
identity = registry_owner_identity(root, pinned_owner(root))
if identity["commit"] != sys.argv[1]:
    raise SystemExit("Works owner changed during preparation.")
PYTHON
echo "Platform $platform_revision Works $works_revision"
python3 -B eng/verify-platform-pins.py
python3 -B eng/run_tuple_ci.py --audit-only --suite current --evidence "$scratch/audit"
cp "$scratch/audit/tuple-ci-result.json" "$output/"
cp "$scratch/audit/builds/artifact-identity.json" "$output/"

# Select the audited Platform SDK for the owner and its child builds. Works
# independently compares this selection with its committed Builds catalog.
HexalithEventStoreVersion="$(python3 -B - <<'PYTHON'
import json
from pathlib import Path
from sys import path
path.insert(0, "eng")
from verify_works_registry import parse_stable_version
packages = json.loads(Path("eng/owner-packages.lock.json").read_bytes())["packages"]
version, = {item["version"] for item in packages if item["id"].startswith("Hexalith.EventStore.")}
parse_stable_version(version)
print(version)
PYTHON
)"
export HexalithEventStoreVersion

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
        -class Hexalith.Platform.Works.Tests.WorksDelegationTests \
        -class Hexalith.Platform.Works.Tests.WorksDelegationRefusalTests \
        -class Hexalith.Platform.Works.Tests.WorksRegistryOwnerTests \
        -class Hexalith.Platform.Works.Tests.WorksRegistryStartupTests \
        -class Hexalith.Platform.Works.Tests.WorksRegistryActorHostTests \
        -class Hexalith.Platform.Works.Tests.WorksRegistryOwnerLiveTests \
        -result-xml "$output/owner-diagnostic.xml"
    test -s "$WORKS_REGISTRY_DIAGNOSTIC_PATH"
    test -s "$WORKS_REGISTRY_HOST_REPORT"
    python3 -B - "$output/owner-diagnostic.xml" <<'PYTHON'
import os
from collections import Counter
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
required = Counter({
    "IssuerFoldsTheOriginalRequestAndUnitBeforeSigningSelfConsistentBytes",
    "OnlyTheRequestedParentInTheOriginalTenantCanAdmit",
    "ActorRegistrationReadsOwnerBytesAndRequiresCurrentCreating",
    "ActorHostValidatesRunScopedOwnerIntentsBeforeServing",
    "OwnerAdmissionAndFencedCreationPersistAcrossActorRestart",
})
required["ActorStartupRequiresOneOwnerAdapterAndOneDelegationVerifier"] = 5
required["DelegationBindsTheOriginalOccurrenceAndRequiresNewEvidenceOnRetry"] = 7
required["DeniesIndependentlySignedInvalidDelegation"] = 3
if Counter(t.get("method") for t in tests) != required or any(t.get("result") != "Pass" for t in tests):
    raise SystemExit("Incomplete Works Registry owner diagnostics.")
PYTHON
fi
