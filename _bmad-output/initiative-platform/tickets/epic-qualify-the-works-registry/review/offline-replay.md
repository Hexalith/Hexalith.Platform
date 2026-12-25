# Repeat the Epic 13 offline checks

Run from the shared Platform root on the same local object stores and caches. These commands apply to the **final integration selection**. The earlier attempts in the receipts preserve their original inputs. Several prior worktrees changed concurrently. The replay reconstructs historical sources directly from their pinned objects and retained patches.

Jobs use `run-with-temp`, private namespaces, a listener-denial rule and a serial SDK worker. Disposable copies, feeds, SDK files and build outputs live beneath the wrapper's private directory. Keep verification results in a new external evidence folder. A missing object, stale revocation or audit cache, or different source stops verification. Do not fetch, change audit settings, disable warnings or start services to clear a failure.

## Verify the existing records

```bash
set -euo pipefail
D="$HOME/.local/state/epic13.L2V86rSb"
S="$D/last"
J="$D/final-joined"
P="$D/bound-policy"
V="$D/bound26"
M="$D/policy-joined"
W=$(realpath ../works-registry-13-25-final)
export BUILDS_REPO=$(realpath ../builds-registry-13-24-sealed)
export GIT_OPTIONAL_LOCKS=0 GIT_ALLOW_PROTOCOL=file GIT_NO_LAZY_FETCH=1 UV_OFFLINE=1
unset GH_TOKEN GITHUB_TOKEN
(cd "$D/bound-owners" && sha256sum --quiet -c ../bound-owners.sha256)
for owner in Builds Works CiCd Platform
do
  bash "$D/namespace.sh" bash "$D/capture-bound.sh" "$owner"
done
for dir in producer25 integrate24 integrate25 shallow26
do
  (cd "$D/$dir" && sha256sum --quiet -c SHA256SUMS)
done
(cd "$M" && sha256sum --quiet -c integration.sha256)
(cd "$V" && sha256sum --quiet -c SHA256SUMS)
(cd "$D/extended26/final" && sha256sum --quiet -c results.sha256)
(cd "$D/history-final" && sha256sum --quiet -c results.sha256)
bash "$D/namespace.sh" bash "$D/replay24.sh" count
python3 -IB "$D/count-sealed.py" | diff - "$D/close/count-sealed.json"
bash "$D/namespace.sh" bash "$D/check-sealed.sh"
python3 -IB "$J/verify-joined-cache.py" "$S/packages25/sealed"
```

[The exact-source producer commands](/home/administrator/.local/state/epic13.L2V86rSb/producer25/REPRODUCE.md), [Builds draft and CI controls](/home/administrator/.local/state/epic13.L2V86rSb/integrate24/report.md), [G5 controls](/home/administrator/.local/state/epic13.L2V86rSb/integrate25/result.md) and [renderer checks](/home/administrator/.local/state/epic13.L2V86rSb/shallow26/report.md) explain the underlying fixtures. Use the final paths below for the current export. The pinned Builds catalog and the unpublished enforcing source are separate inputs.

## Repeat the historical and final jobs separately

```bash
N=$(mktemp -d "$HOME/.local/state/epic13-repeat.XXXXXXXX")
suffix=${N##*.}
bash "$D/namespace.sh" bash "$D/serial21.sh" "$N/history"
(cd "$N/history" && sha256sum --quiet -c results.sha256)
for suite in fixtures images release additional frozen diagnostics
do
  bash "$D/namespace.sh" bash "$D/replay24.sh" "$suite" "$suite-$suffix"
done
(cd "$BUILDS_REPO" && bash "$D/namespace.sh" bash "$D/integrate24/run.sh" all)
(cd "$BUILDS_REPO" && bash "$D/namespace.sh" bash "$D/gapfix/run.sh" related)
(cd "$BUILDS_REPO" && bash "$D/namespace.sh" bash "$D/gapfix/cli.sh")
(cd "$W" && bash "$D/g525/namespace.sh" "repeat-$suffix" "$D/repairs25/guard.sh" &&
  bash "$D/integrate25/reject.sh" "repeat-$suffix" &&
  bash "$D/integrate25/validate.sh" "repeat-$suffix")
mkdir "$N/review26"
cp -r "$V"/{check-bundle,verify,successor,tree,render02.sha256,controls,support-extended,audit-owner.py,audit-evidence.py,verify-full-before,verify-shallow-before,works-before.json,builds-before.json,cicd-before.json,red-parameters.log,red-custody.log} "$N/review26/"
bash "$N/review26/check-bundle"
cmp "$N/review26/verify-full/review.json" "$V/verify-full/review.json"
cmp "$N/review26/tests.json" "$V/tests.json"
bash "$V/aggregate.sh"
bash "$D/namespace.sh" bash "$D/extended26/check.sh" "$N/extended"
cmp "$N/extended/methods.json" "$D/extended26/final/methods.json"
bash "$D/namespace.sh" "$HOME/.cache/uv/archive-v0/wnboKW-SH9uyICir/bin/python3" -IB "$V/callback-paths.py" > "$N/callback.diff" 2> "$N/paths.json"
cmp "$N/callback.diff" "$V/callback-proposal.diff"
cmp "$N/paths.json" "$V/callback-paths.json"
(cd "$W" && bash "$S/namespace.sh" bash "$S/packages25/run.sh" "staging-$suffix")
(cd ../platform-registry-13-27 && bash "$S/namespace.sh" bash "$S/render26/join" "create-$suffix" full)
(cd ../platform-registry-13-27 && JOIN_CALLBACK="$J/callback.sh" bash "$S/namespace.sh" bash "$S/render26/join" "bound-$suffix" one)
bash "$V/canonical" "$S/packages25/bound-$suffix/report.json"
bash "$D/namespace.sh" bash "$D/check-sealed.sh" "create-$suffix" "staging-$suffix" "bound-$suffix"
python3 -IB "$J/verify-joined-cache.py" "$S/packages25/bound-$suffix"
```

The two earlier CiCd runs are retained solely for checking the historical inventory. The current CiCd checks run against `../cicd-registry-13-26-bound`. An expected refusal in the central nightly example is part of the proof. The callback comparison uses filename patterns only.

The historical Platform adapter reconstructs separate 13.20 and 13.21 copies. The serial launcher changes MSBuild worker count through an SDK wrapper. The frozen product and the aligned successor have separate inventories. The positive creation control exercises one collection, one original ZIP and a recording publisher. Its callback consumes the same ten files in both modes. The runner writes its checksum list only after the callback and final feed checks. The nine-test regression, two diagnostics and any repeats are different attempts. Never fill gaps across attempts. No hosted preparation or protected transport is present.

## Recheck the unsigned set

The fixed expectation below was measured from the selected inputs independently of the cards. The red control reproduces the earlier missing-result defect in a disposable copy. The green checks use the repaired verifier.

```bash
N=${N:-$(mktemp -d "$HOME/.local/state/epic13-cards.XXXXXXXX")}
CARD_DIR="_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/review/requests"
PIN=66d4f25a8ad4a4f2a8748e68d9e8b28157f1c2edf028bbaaf5e81e3ea0af8569
(cd "$CARD_DIR" && sha256sum --quiet -c "$P/final.sha256")
bash "$D/namespace.sh" bash "$M/check-joined.sh" red
bash "$D/namespace.sh" bash "$M/check-joined.sh" green
bash "$D/namespace.sh" bash "$M/check-seal.sh"
bash "$D/namespace.sh" "$P/prepare" --measure
bash "$D/namespace.sh" "$P/prepare" test
bash "$D/namespace.sh" "$P/prepare" --expected "$PIN" --check "$CARD_DIR"
python3 -IB "$D/close/check-bound.py" "$CARD_DIR"
bash "$D/namespace.sh" "$P/prepare" --expected "$PIN" --export "$N/worksheets"
diff -r "$CARD_DIR" "$N/worksheets"
```

A fresh source, run or recording requires renewed scrutiny and a new common expectation before exporting anything. Preserve all three independent holds. `qualifying=false`, `publication=withheld`, `allowedActions=[]`.
