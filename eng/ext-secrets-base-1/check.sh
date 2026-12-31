#!/usr/bin/env bash
# Execute under run-with-temp in an empty network namespace.
set -euo pipefail
export DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE=true
v=eng/ext-secrets-base-1
out="${TMPDIR:?}/verifier"
bash "$v/build.sh" "$out" > "$TMPDIR/release.log" || { tail -30 "$TMPDIR/release.log"; exit 1; }
grep -E '^(Release graph|Platform |Harness )' "$TMPDIR/release.log"
export SECRETS_GRAPH="$out/bin/SecretsVerifier/release/release.json" SECRETS_SOURCE="$PWD"
python3 -B "$v/check-cli.py" "$out"
dotnet test --project "$v/Tests/SecretsVerifier.Tests.csproj" -c Release --artifacts-path "$out" \
  -p:PathMap="$out=/_out%2C$PWD=/_src" -p:UseHexalithProjectReferences=false \
  -p:HexalithBuildsRoot="$PWD/references/Hexalith.Builds" -p:RestoreSources="$HOME/.nuget/packages" \
  --results-directory "$TMPDIR/results" | tee "$TMPDIR/test.log"
if grep -Eiq 'canary-|2961168e356831f4|DecisionPins' "$TMPDIR"/{release,test}.log; then
  echo 'Marker detected' >&2
  exit 1
fi
echo 'No synthetic markers in retained outputs'
