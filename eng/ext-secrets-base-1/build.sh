#!/usr/bin/env bash
set -euo pipefail
out=${1:?supply a fresh artifact directory}
v=eng/ext-secrets-base-1
test ! -e "$out"
dotnet build "$v/Verifier/SecretsVerifier.csproj" -c Release --artifacts-path "$out" \
  -p:PathMap="$out=/_out%2C$PWD=/_src" \
  -p:UseHexalithProjectReferences=false -p:HexalithBuildsRoot="$PWD/references/Hexalith.Builds" \
  -p:RestoreSources="$HOME/.nuget/packages"
python3 -B "$v/release.py" "$out"
