#!/usr/bin/env bash
# Operator-run host preparation only. This script makes no Kubernetes or cloud calls.
# Use an interactive node1 terminal. Never pass the LUKS passphrase on the command line.
set -euo pipefail
export LC_ALL=C PATH=/usr/sbin:/usr/bin:/sbin:/bin
umask 077

readonly ROOT_UUID=6db75537-eccf-4048-abe8-a414616435ea
readonly IMAGE_DIR=/var/lib/hexalith-staging-storage
readonly IMAGE="$IMAGE_DIR/staging-localpv.luks"
readonly TARGET=/var/lib/hexalith-staging-localpv
readonly MAPPER_NAME=hexalith-staging-localpv
readonly MAPPER="/dev/mapper/$MAPPER_NAME"
readonly IMAGE_BYTES=$((120 * 1024 * 1024 * 1024))
readonly MIN_USABLE_BYTES=$((110 * 1024 * 1024 * 1024))

usage() {
    printf '%s\n' 'Usage: sudo bash provision-node1-ssd.sh create|open'
    printf '%s\n' '  create   Create the new 120 GiB image, format it, and mount it once.'
    printf '%s\n' '  open     Unlock and mount the existing image after a reboot. Never formats.'
}

refuse() {
    printf 'Refused: %s\n' "$*" >&2
    exit 1
}

absent() {
    [[ ! -e "$1" && ! -L "$1" ]]
}

verify_image() {
    [[ -d "$IMAGE_DIR" && ! -L "$IMAGE_DIR" && ! -L "$IMAGE" && -f "$IMAGE" ]] ||
        refuse 'expected a regular image in the staging storage directory'
    [[ $(stat -c '%u:%a' "$IMAGE_DIR") == 0:700 &&
       $(stat -c '%u:%a:%h' "$IMAGE") == 0:600:1 ]] ||
        refuse 'unexpected image or directory ownership, mode, or link count'
    [[ $(findmnt -nro UUID --target "$IMAGE") == "$ROOT_UUID" ]] ||
        refuse 'the image is not on the accepted OS SSD filesystem'
    [[ $(stat -c %s "$IMAGE") == "$IMAGE_BYTES" ]] ||
        refuse 'the image size does not match the approved 120 GiB'
    local blocks block_bytes
    read -r blocks block_bytes < <(stat -c '%b %B' "$IMAGE")
    (( blocks * block_bytes >= IMAGE_BYTES )) ||
        refuse 'the image is not fully preallocated'
}

if [[ $# == 1 && ( $1 == --help || $1 == -h ) ]]; then
    usage
    exit 0
fi
[[ $# == 1 && ( $1 == create || $1 == open ) ]] || { usage >&2; exit 2; }
readonly MODE=$1
[[ $EUID == 0 && -t 0 ]] || refuse 'run via sudo in an interactive node1 terminal'
[[ $(hostname -s) == node1 ]] || refuse 'this procedure is pinned to node1'
[[ $(findmnt -nro UUID --mountpoint /) == "$ROOT_UUID" &&
   $(findmnt -nro UUID --target /var/lib) == "$ROOT_UUID" ]] ||
    refuse 'the OS or /var/lib filesystem does not match the observed SSD'
for command_name in cryptsetup mkfs.xfs xfs_quota; do
    command -v "$command_name" >/dev/null ||
        refuse "missing $command_name (install cryptsetup-bin and xfsprogs)"
done
absent "$MAPPER" || refuse "mapper already exists: $MAPPER"
! findmnt --mountpoint "$TARGET" >/dev/null ||
    refuse "already mounted: $TARGET"

if [[ $MODE == create ]]; then
    absent "$IMAGE_DIR" && absent "$TARGET" ||
        refuse 'a staging path already exists. Inspect it. Do not retry create.'
    read -r root_size root_avail < <(df -B1 --output=size,avail / | tail -n 1)
    # Keep root above the existing 20% nodefs soft-eviction threshold after allocation.
    (( (root_avail - IMAGE_BYTES) * 5 > root_size )) ||
        refuse 'allocation would leave root at or below 20% available'
else
    [[ -d "$TARGET" && ! -L "$TARGET" ]] || refuse 'expected the original mountpoint directory'
    [[ -z $(find "$TARGET" -mindepth 1 -maxdepth 1 -print -quit) ]] ||
        refuse 'the uncovered mountpoint is not empty. Inspect it before mounting.'
fi

trap 'rc=$?; printf "Stopped (exit %s). Inspect the image, mapper and mount before taking further action. Do not rerun create.\n" "$rc" >&2' ERR

if [[ $MODE == create ]]; then
    # Exclusive directory creation prevents a second create from adopting a prior file.
    mkdir -m 0700 -- "$IMAGE_DIR"
    (set -o noclobber; : > "$IMAGE")
    fallocate -l "$IMAGE_BYTES" -- "$IMAGE"
    verify_image
    cryptsetup luksFormat --type luks2 --verify-passphrase "$IMAGE"
else
    verify_image
fi

cryptsetup isLuks --type luks2 "$IMAGE" || refuse 'the image is not LUKS2'
cryptsetup open --type luks2 "$IMAGE" "$MAPPER_NAME"
[[ -b "$MAPPER" ]] || refuse 'the new encrypted mapping did not appear'

if [[ $MODE == create ]]; then
    # Never format a physical disk. No force and no discard of the preallocated backing.
    mkfs.xfs -K -L HEXSTAGING "$MAPPER"
    mkdir -m 0755 -- "$TARGET"
fi

[[ $(blkid -p -s TYPE -o value "$MAPPER") == xfs ]] ||
    refuse 'the encrypted mapping does not contain XFS'
mount -t xfs -o prjquota "$MAPPER" "$TARGET"

mounted_source=$(findmnt -nro SOURCE --mountpoint "$TARGET")
[[ $(readlink -f "$mounted_source") == "$(readlink -f "$MAPPER")" ]] ||
    refuse 'the mounted source does not match the staging mapper'
quota_state=$(xfs_quota -x -c 'state -p' "$TARGET")
printf '%s\n' "$quota_state"
grep -Eq '^[[:space:]]*Accounting:[[:space:]]+ON[[:space:]]*$' <<<"$quota_state" &&
    grep -Eq '^[[:space:]]*Enforcement:[[:space:]]+ON[[:space:]]*$' <<<"$quota_state" ||
    refuse 'XFS project quota accounting and enforcement must both be on'
read -r staging_avail < <(df -B1 --output=avail "$TARGET" | tail -n 1)
if [[ $MODE == create ]]; then
    (( staging_avail >= MIN_USABLE_BYTES )) || refuse 'less than 110 GiB is available'
fi

printf '\nVerified host mount. This is not Story 4.14 live acceptance.\n'
printf 'LUKS UUID: %s\n' "$(cryptsetup luksUUID "$IMAGE")"
printf 'XFS UUID: %s\n' "$(blkid -p -s UUID -o value "$MAPPER")"
findmnt --mountpoint "$TARGET" --output TARGET,SOURCE,FSTYPE,OPTIONS
df -hT / "$TARGET"
