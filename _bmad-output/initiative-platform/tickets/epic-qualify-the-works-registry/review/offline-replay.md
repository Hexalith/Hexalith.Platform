# Reproduce the offline evidence

Run from the shared Platform root on the same local object stores and caches. These commands do not update a shipping pin or active workflow. The launchers use `run-with-temp` and private network and PID namespaces. The additional scratch mount prevents interference from unrelated jobs filling shared memory. The listener guard applies to all descendants, including SDK workers. Keep the CPU count and MSBuild workers at one. Use the original local copies with Git protocol `file` only. If a signed archive, certificate revocation list or advisory cache becomes stale, stop and request a new trusted snapshot.

## Verify the immutable inputs

```bash
set -euo pipefail
D="$HOME/.local/state/epic13.L2V86rSb"
S="$D/selection"
export GIT_OPTIONAL_LOCKS=0 GIT_ALLOW_PROTOCOL=file GIT_NO_LAZY_FETCH=1 UV_OFFLINE=1
unset GH_TOKEN GITHUB_TOKEN
for owner in Builds Works CiCd Platform
do
  bash "$D/namespace.sh" bash "$D/capture-owner.sh" "$owner"
done
(cd "$D/producer25" && sha256sum --quiet -c SHA256SUMS)
(cd "$D/g525" && sha256sum --quiet -c SHA256SUMS)
(cd "$D/gapfix" && sha256sum --quiet -c evidence.sha256)
(cd "$D/render26" && sha256sum --quiet -c SHA256SUMS)
(cd ../builds-registry-13-24-final && sha256sum --quiet -c "$D/gapfix/builds.sha256")
(cd "$D/repairs25" && sha256sum --quiet -c SHA256SUMS)
(cd "$D/repairs26/verify3" && sha256sum --quiet -c evidence.sha256)
python3 -IB "$D/count24.py" | diff - "$D/count24.json"
bash "$D/namespace.sh" bash "$D/check-final.sh"
python3 -IB "$D/joined25-final/verify-joined-cache.py" "$S/packages25/sealed"
```

[Story 13.24](../tickets/story-enforce-create-only-works-releases-with-artifact-reuse-result.md) documents the historical 296 methods, the reviewed repeat and final publisher fixes. [Producer reproduction](/home/administrator/.local/state/epic13.L2V86rSb/producer25/REPRODUCE.md), [G5 reproduction](/home/administrator/.local/state/epic13.L2V86rSb/g525/REPRODUCE.md), [publisher controls](/home/administrator/.local/state/epic13.L2V86rSb/gapfix/report.md) and [renderer checks](/home/administrator/.local/state/epic13.L2V86rSb/render26/report.md) contain the detailed launch commands and local cache requirements. Reuse an existing empty evidence parent only for a new, distinct output name.

## Repeat the historical and final jobs separately

```bash
N=$(mktemp -d "$HOME/.local/state/epic13-repeat.XXXXXXXX")
suffix=${N##*.}
bash "$D/namespace.sh" bash "$D/serial21.sh" "$N/history"
(cd "$N/history" && sha256sum --quiet -c results.sha256)
bash "$D/baseline26/check.sh"
(cd ../builds-registry-13-24-final && bash "$D/gapfix/run.sh" related && bash "$D/gapfix/cli.sh")
(cd ../works-registry-13-25-final && bash "$D/g525/namespace.sh" "repeat-$suffix" "$D/repairs25/guard.sh" && bash "$D/repairs25/validate.sh" "repeat-$suffix")
bash "$D/namespace.sh" bash "$D/repairs26/job" "verify-$suffix"
cmp "$D/repairs26/verify-$suffix/review.json" "$D/repairs26/verify3/review.json"
bash "$D/namespace.sh" bash "$D/repairs26/job" support
(cd ../works-registry-13-25-final && bash "$S/namespace.sh" bash "$S/packages25/run.sh" "staging-$suffix")
(cd ../platform-registry-13-27 && bash "$S/namespace.sh" bash "$S/render26/join" "create-$suffix" full)
(cd ../platform-registry-13-27 && JOIN_CALLBACK="$D/joined25-final/callback.sh" bash "$S/namespace.sh" bash "$S/render26/join" "bound-$suffix" one)
"$S/render26/canonical" "$S/packages25/bound-$suffix/report.json"
bash "$D/namespace.sh" bash "$D/check-final.sh" "create-$suffix" "staging-$suffix" "bound-$suffix"
python3 -IB "$D/joined25-final/verify-joined-cache.py" "$S/packages25/bound-$suffix"
```

The historical Platform adapter reconstructs the separate 13.20 and 13.21 copies. The serial launcher only changes MSBuild worker count through an SDK wrapper. The action and reviewed verifier stay byte-identical. The final job verifies all six render outputs and the real preflight, then uses reviewed Builds preparation in the inert driver. Bare execution of the package action cannot supply a protected export. The current released pin still lacks that capability. No hosted result follows from this command.

The positive control executes one production-shaped collection and recording publisher handoff. Its callback consumes the same ten files and checks the ledger on both sides. Each independent replay has new attempt-local hashes. Never use a diagnostic, different attempt or different render to fill missing evidence in a job. Preserve `qualifying=false`, `publication=withheld` and `allowedActions=[]`.
