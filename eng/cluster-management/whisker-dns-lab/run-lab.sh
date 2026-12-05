#!/usr/bin/env bash
# Execute the tracked lab from a clean, detached worktree under run-with-temp.
set -euo pipefail

if [[ $# != 1 ]]; then
    printf 'Usage: %s NEW_EVIDENCE_DIRECTORY\n' "$0" >&2
    exit 2
fi
root=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
revision=$(git -C "$root" rev-parse HEAD)
if [[ -n $(git -C "$root" status --porcelain --untracked-files=normal) ]]; then
    printf 'Run from a clean source revision so the exact fixture can be reproduced.\n' >&2
    exit 2
fi
evidence=$(realpath -m -- "$1")
run-with-temp bash -eu -s -- "$root" "$revision" "$evidence" <<'RUN'
repo=$1
rev=$2
output=$3
worktree=$TMPDIR/checkout
git -C "$repo" -c submodule.recurse=false worktree add --quiet --detach "$worktree" "$rev"
trap 'git -C "$repo" worktree remove --force "$worktree"' EXIT
python3 -B "$worktree/eng/cluster-management/whisker-dns-lab/runner.py" "$output"
RUN
