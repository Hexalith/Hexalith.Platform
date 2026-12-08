#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C PATH=/usr/sbin:/usr/bin:/sbin:/bin
umask 077
work=$1
case "$work" in /*/boot-guard-sandbox) ;; *) exit 2 ;; esac
[[ -d "$work" && ! -L "$work" && -z $(find "$work" -mindepth 1 -maxdepth 1 -print -quit) ]]
stage="$work/staging"
control="$work/other-storage-class"
image="$work/staging.luks"
key="$work/lab-only.key"
name="hx414-lab-$(cat /proc/sys/kernel/random/uuid)"
dev="/dev/mapper/$name"
loop=""
sealed=0
opened=0
on_exit() {
  local rc=$? cleanup=0
  set +e
  if mountpoint -q "$stage"; then umount "$stage" || cleanup=1; fi
  if (( opened )); then cryptsetup close "$name" || cleanup=1; fi
  if [[ -n "$loop" ]]; then losetup --detach "$loop" || cleanup=1; fi
  if (( sealed )) && ! mountpoint -q "$stage"; then chattr -i "$stage" || cleanup=1; fi
  if (( cleanup )); then printf '%s\n' 'cleanup=failed' >&2; exit 1; fi
  rm -r --one-file-system -- "$work" || exit 1
  printf '%s\n' 'cleanup=complete'
  exit "$rc"
}
trap on_exit EXIT
mkdir -- "$stage" "$control"
[[ ! -e "$dev" ]]
[[ $(findmnt -rn -o FSTYPE --target "$stage") == ext4 ]]
[[ $(findmnt -rn -o PROPAGATION --target "$stage") == private ]]
chattr +i "$stage"
sealed=1
lsattr -d "$stage" | awk 'index($1,"i") {ok=1} END{exit !ok}'

assert_fenced() {
  local phase=$1
  ! mountpoint -q "$stage"
  [[ -z $(find "$stage" -mindepth 1 -maxdepth 1 -print -quit) ]]
  python3 -I -B - "$stage" <<'PY'
import errno, os, sys
try:
    os.mkdir(os.path.join(sys.argv[1], "synthetic-pvc"))
except OSError as exc:
    if exc.errno not in (errno.EPERM, errno.EACCES, errno.EROFS):
        raise
    print("stagingmkdir_errno=" + errno.errorcode[exc.errno])
else:
    raise SystemExit("FAIL: protected fallback accepted a staging write")
PY
  [[ -z $(find "$stage" -mindepth 1 -maxdepth 1 -print -quit) ]]
  mkdir "$control/$phase"
  printf '%s' "$phase" >"$control/$phase/readback"
  [[ $(cat "$control/$phase/readback") == "$phase" ]]
  printf 'phase=%s fallback=empty other-directory=write-read-ok\n' "$phase"
}
assert_fenced unavailable_before_open
truncate -s 512M "$image"
dd if=/dev/urandom of="$key" bs=64 count=1 status=none
loop=$(losetup --find --show --nooverlap "$image")
[[ "$loop" =~ ^/dev/loop[0-9]+$ ]]
[[ $(losetup --noheadings --output BACK-FILE "$loop") == "$image" ]]
cryptsetup luksFormat --type luks2 --batch-mode --key-file "$key" "$loop"
cryptsetup isLuks --type luks2 "$loop"
cryptsetup open --type luks2 --key-file "$key" "$loop" "$name"
opened=1
[[ -b "$dev" ]]
cryptsetup status "$name" | awk -v expected="$loop" '$1=="device:" && $2==expected {ok=1} END{exit !ok}'
mkfs.xfs -q -K -L HX414LAB "$dev"
mount -t xfs -o prjquota,nodev,nosuid "$dev" "$stage"
[[ $(findmnt -rn -o FSTYPE --mountpoint "$stage") == xfs ]]
[[ $(readlink -f "$(findmnt -rn -o SOURCE --mountpoint "$stage")") == "$(readlink -f "$dev")" ]]
quota=$(xfs_quota -x -c 'state -p' "$stage")
grep -Eq '^[[:space:]]*Accounting:[[:space:]]+ON[[:space:]]*$' <<<"$quota"
grep -Eq '^[[:space:]]*Enforcement:[[:space:]]+ON[[:space:]]*$' <<<"$quota"
mkdir "$stage/synthetic-pvc" "$control/encrypted_mounted"
printf '%s' fixture >"$stage/synthetic-pvc/readback"
printf '%s' fixture >"$control/encrypted_mounted/readback"
[[ $(cat "$stage/synthetic-pvc/readback") == fixture && $(cat "$control/encrypted_mounted/readback") == fixture ]]
printf '%s\n' 'phase=encrypted_mounted staging=write-read-ok mapper=luks2 filesystem=xfs project-quota=accounting-and-enforcement-on other-directory=write-read-ok'
umount "$stage"
cryptsetup close "$name"
opened=0
assert_fenced unavailable_after_close
cryptsetup open --type luks2 --key-file "$key" "$loop" "$name"
opened=1
mount -t xfs -o prjquota,nodev,nosuid "$dev" "$stage"
[[ $(cat "$stage/synthetic-pvc/readback") == fixture ]]
printf '%s\n' 'phase=reopened staging=original-fixture-readback-ok'
