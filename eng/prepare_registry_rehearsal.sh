#!/usr/bin/env bash
# Source inside run-with-temp. Construct reproducible local snapshots, without changing owner indexes.
set -euo pipefail
: "${TMPDIR:?use run-with-temp}" "${WORKS_REVIEW:?Works 13.10 review checkout}" "${EVENTSTORE_REPO:?}" "${BUILDS_REPO:?}" "${PARTIES_REPO:?}"
export GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1 GIT_OPTIONAL_LOCKS=0
registry_fixture=$(mktemp -d "$TMPDIR/registry-sources.XXXXXXXX")
export WORKS_ROOT="$registry_fixture/works" EVENTSTORE_ROOT="$registry_fixture/eventstore"
export HexalithBuildsRoot="$registry_fixture/builds" HexalithPartiesRoot="$registry_fixture/parties"

registry_checkout() {
    git -c submodule.recurse=false clone -q --no-checkout --shared -- "$1" "$2"
    git -C "$2" sparse-checkout set --no-cone '/*' '!/_bmad-output/'
    git -C "$2" -c submodule.recurse=false checkout -q --detach "$3"
}

registry_snapshot() (
    cd "$1" || exit 1
    export GIT_AUTHOR_NAME='Offline rehearsal' GIT_AUTHOR_EMAIL='offline@example.invalid' GIT_AUTHOR_DATE='2026-12-24T00:00:00Z'
    export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL" GIT_COMMITTER_DATE="$GIT_AUTHOR_DATE"
    git apply --index "$2"
    git checkout -q --detach "$(git commit-tree "$(git write-tree)" -p HEAD -m "$3")"
)

registry_checkout "$WORKS_REVIEW" "$WORKS_ROOT" f52027da10aa4ae0c4f3f605bd77339b50854c4d
git -C "$WORKS_REVIEW" diff --binary --abbrev=8 f52027da10aa4ae0c4f3f605bd77339b50854c4d -- . ':(exclude)references' > "$registry_fixture/works.patch"
test "$(sha256sum < "$registry_fixture/works.patch")" = 'ba029f33c3fe4a26d5bcb665ae77450bc1642056087fe27e1d11e3d7f50c62f0  -'
registry_snapshot "$WORKS_ROOT" "$registry_fixture/works.patch" "Works 13.10 reviewed fixture"
test "$(git -C "$WORKS_ROOT" rev-parse HEAD)" = dd9e418155152473615bfa30c990529276ba56f0
registry_checkout "$EVENTSTORE_REPO" "$EVENTSTORE_ROOT" 25f11e44ef5eedc2f5b468e6521bcb990d679084
registry_checkout "$PARTIES_REPO" "$HexalithPartiesRoot" 48760d1d822e7b7d8fc817e9addb87adb7eea314
registry_checkout "$BUILDS_REPO" "$HexalithBuildsRoot" bdd9c38a72ce734356d5b3eab053025baf7a60c4
