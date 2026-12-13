#!/usr/bin/env bash
# Hardened staging-only host guard, boot-fence, zero-downtime install-guard,
# UUID-pinned interactive open, read-only status, and bounded verify-fence-reopen.
#
# Safety invariants:
# - Never edits /etc/fstab, /etc/crypttab, kubelet.service, or /var/openebs/local.
# - Never passes a LUKS passphrase on the command line in host mode.
# - Never contacts Kubernetes or cloud APIs.
# - Requires verified signed Administrator authorization (ssh-keygen -Y verify
#   within [windowStartUtc, windowEndUtc)) for install-guard and
#   verify-fence-reopen in host mode.
# - Supports --lab-config <file> ONLY for isolated local sandbox qualification.
set -euo pipefail
export LC_ALL=C PATH=/usr/sbin:/usr/bin:/sbin:/bin
umask 077

# Pinned December 8, 2026 observed node1 identities (immutable in host mode).
readonly PINNED_HOSTNAME="node1"
readonly PINNED_ROOT_UUID="6db75537-eccf-4048-abe8-a414616435ea"
readonly PINNED_PRODUCTION_PATH="/var/openebs/local"
readonly PINNED_PRODUCTION_UUID="05c40d42-3ca5-4b99-ae62-f8e06aaf0e84"
readonly PINNED_IMAGE_DIR="/var/lib/hexalith-staging-storage"
readonly PINNED_IMAGE="/var/lib/hexalith-staging-storage/staging-localpv.luks"
readonly PINNED_IMAGE_BYTES=128849018880
readonly PINNED_TARGET="/var/lib/hexalith-staging-localpv"
readonly PINNED_MAPPER_NAME="hexalith-staging-localpv"
readonly PINNED_LUKS_UUID="41335311-f6f7-40a8-b904-4897a4b51142"
readonly PINNED_XFS_UUID="6b6997d2-fd66-46d5-a82d-8d7a6761cfdf"

readonly INSTALL_SCRIPT_PATH="/usr/local/sbin/hexalith-staging-mount-guard"
readonly INSTALL_UNIT_PATH="/etc/systemd/system/hexalith-staging-mount-fence.service"
readonly UNIT_NAME="hexalith-staging-mount-fence.service"
readonly SIGNER_PRINCIPAL="jpiquot@itaneo.com"
readonly SIGNATURE_NAMESPACE="hexalith-s414-node1-mount-guard"
readonly PINNED_ADMIN_SSH_PUBKEY="ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIL0Kt34ByT8WvAx325SbxYRNLKBZ3ggbgWomqD1nCHq4"
readonly PINNED_ALLOWED_SIGNERS_LINE="${SIGNER_PRINCIPAL} namespaces=\"${SIGNATURE_NAMESPACE}\" ${PINNED_ADMIN_SSH_PUBKEY}"

# Active runtime parameters (default to pinned node1 constants).
EXPECTED_HOSTNAME="$PINNED_HOSTNAME"
ROOT_UUID="$PINNED_ROOT_UUID"
PRODUCTION_PATH="$PINNED_PRODUCTION_PATH"
PRODUCTION_UUID="$PINNED_PRODUCTION_UUID"
IMAGE_DIR="$PINNED_IMAGE_DIR"
IMAGE="$PINNED_IMAGE"
IMAGE_BYTES="$PINNED_IMAGE_BYTES"
TARGET="$PINNED_TARGET"
MAPPER_NAME="$PINNED_MAPPER_NAME"
MAPPER="/dev/mapper/$MAPPER_NAME"
LUKS_UUID="$PINNED_LUKS_UUID"
XFS_UUID="$PINNED_XFS_UUID"

LAB_MODE=0
LAB_CONFIG=""
AUTH_DIR=""
UNIT_SOURCE=""
KEY_FILE=""
SUBCOMMAND=""

SCRIPT_SELF=$(readlink -f "$0")
SCRIPT_DIR=$(dirname "$SCRIPT_SELF")

usage() {
    cat <<'EOF'
Usage: staging_mount_guard.sh [OPTIONS] <subcommand>

Subcommands:
  status               Read-only host and mount-fence status (no mutations).
  boot-fence           Ensure uncovered staging mountpoint is empty and immutable (+i).
  install-guard        Zero-downtime immutable fence install + systemd boot-fence setup
                       (requires signed Administrator authorization in host mode).
  open                 UUID-pinned interactive LUKS2 unlock and XFS prjquota mount.
  verify-fence-reopen  Bounded unmount/close -> boot-fence EPERM check -> UUID-pinned reopen
                       (requires signed Administrator authorization in host mode).

Options:
  --auth-dir <dir>       Directory containing authorization.json, authorization.json.sig,
                         and allowed-signers (required for host install-guard/verify-fence-reopen).
  --unit-source <file>   Path to hexalith-staging-mount-fence.service for install-guard.
  --lab-config <file>    Isolated local sandbox config ONLY (refused for host paths).
  --key-file <file>      LUKS key file (ONLY allowed with --lab-config; refused in host mode).
  -h, --help             Show this help message.
EOF
}

refuse() {
    printf 'Refused: %s\n' "$*" >&2
    exit 1
}

require_cmd() {
    local cmd
    for cmd in "$@"; do
        command -v "$cmd" >/dev/null 2>&1 || refuse "missing required command: $cmd"
    done
}

is_valid_uuid() {
    [[ "$1" =~ ^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$ ]]
}

is_safe_lab_path() {
    local p=$1
    [[ -n "$p" ]] || return 1
    case "$p" in
        *..*|*$'\n'*|*$'\r'*) return 1 ;;
    esac
    local resolved
    resolved=$(python3 -I -B -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "$p" 2>/dev/null) || return 1
    [[ -n "$resolved" ]] || return 1
    case "$resolved" in
        /tmp/*|/run/*) ;;
        *) return 1 ;;
    esac
    case "$resolved" in
        /var/openebs*|/var/lib/hexalith-staging*|/etc/*|/usr/*) return 1 ;;
    esac
    return 0
}

load_lab_config() {
    local cfg=$1
    [[ -f "$cfg" && ! -L "$cfg" ]] || refuse "lab-config must be a regular non-symlink file: $cfg"
    local lab_marker=""
    local line key val
    while IFS= read -r line || [[ -n "$line" ]]; do
        [[ -z "$line" || "$line" =~ ^[[:space:]]*# ]] && continue
        [[ "$line" == *=* ]] || refuse "malformed line in lab-config"
        key=${line%%=*}
        val=${line#*=}
        case "$key" in
            LAB_MODE) lab_marker="$val" ;;
            EXPECTED_HOSTNAME) EXPECTED_HOSTNAME="$val" ;;
            ROOT_UUID) ROOT_UUID="$val" ;;
            PRODUCTION_PATH) PRODUCTION_PATH="$val" ;;
            PRODUCTION_UUID) PRODUCTION_UUID="$val" ;;
            IMAGE_DIR) IMAGE_DIR="$val" ;;
            IMAGE) IMAGE="$val" ;;
            IMAGE_BYTES) IMAGE_BYTES="$val" ;;
            TARGET) TARGET="$val" ;;
            MAPPER_NAME) MAPPER_NAME="$val" ;;
            LUKS_UUID) LUKS_UUID="$val" ;;
            XFS_UUID) XFS_UUID="$val" ;;
            *) refuse "disallowed key in lab-config: $key" ;;
        esac
    done < "$cfg"

    [[ "$lab_marker" == "isolated-sandbox-only" ]] ||
        refuse "lab-config must set LAB_MODE=isolated-sandbox-only"
    is_safe_lab_path "$TARGET" || refuse "lab TARGET must reside under /tmp/ or /run/: $TARGET"
    is_safe_lab_path "$IMAGE_DIR" || refuse "lab IMAGE_DIR must reside under /tmp/ or /run/: $IMAGE_DIR"
    is_safe_lab_path "$IMAGE" || refuse "lab IMAGE must reside under /tmp/ or /run/: $IMAGE"
    is_safe_lab_path "$PRODUCTION_PATH" || refuse "lab PRODUCTION_PATH must reside under /tmp/ or /run/: $PRODUCTION_PATH"
    [[ "$MAPPER_NAME" =~ ^hx414-lab-[A-Za-z0-9_-]+$ ]] ||
        refuse "lab MAPPER_NAME must start with hx414-lab-: $MAPPER_NAME"
    [[ "$IMAGE_BYTES" =~ ^[0-9]+$ && "$IMAGE_BYTES" -gt 0 ]] ||
        refuse "lab IMAGE_BYTES must be a positive integer"
    is_valid_uuid "$LUKS_UUID" || refuse "lab LUKS_UUID is not a valid UUID"
    is_valid_uuid "$XFS_UUID" || refuse "lab XFS_UUID is not a valid UUID"
    if [[ -n "$ROOT_UUID" ]]; then
        is_valid_uuid "$ROOT_UUID" || refuse "lab ROOT_UUID is not a valid UUID"
    fi
    if [[ -n "$PRODUCTION_UUID" ]]; then
        is_valid_uuid "$PRODUCTION_UUID" || refuse "lab PRODUCTION_UUID is not a valid UUID"
    fi
    MAPPER="/dev/mapper/$MAPPER_NAME"
    LAB_MODE=1
}

verify_hostname() {
    local current_host
    current_host=$(hostname -s)
    [[ "$current_host" == "$EXPECTED_HOSTNAME" ]] ||
        refuse "hostname mismatch: observed '$current_host', expected '$EXPECTED_HOSTNAME'"
}

verify_hostname_and_filesystems() {
    verify_hostname

    if (( LAB_MODE == 0 )); then
        local root_uuid varlib_uuid prod_uuid prod_fstype
        root_uuid=$(findmnt -nro UUID --mountpoint / 2>/dev/null || true)
        varlib_uuid=$(findmnt -nro UUID --target /var/lib 2>/dev/null || true)
        [[ "$root_uuid" == "$ROOT_UUID" && "$varlib_uuid" == "$ROOT_UUID" ]] ||
            refuse "root or /var/lib filesystem UUID mismatch (observed root='$root_uuid', varlib='$varlib_uuid', expected '$ROOT_UUID')"
        findmnt --mountpoint "$PRODUCTION_PATH" >/dev/null 2>&1 ||
            refuse "production mountpoint is not mounted: $PRODUCTION_PATH"
        prod_uuid=$(findmnt -nro UUID --mountpoint "$PRODUCTION_PATH" 2>/dev/null || true)
        prod_fstype=$(findmnt -nro FSTYPE --mountpoint "$PRODUCTION_PATH" 2>/dev/null || true)
        [[ "$prod_uuid" == "$PRODUCTION_UUID" ]] ||
            refuse "production mount UUID mismatch on $PRODUCTION_PATH (observed '$prod_uuid', expected '$PRODUCTION_UUID')"
        [[ "$prod_fstype" == "ext4" ]] ||
            refuse "unexpected production filesystem type on $PRODUCTION_PATH: $prod_fstype"
    else
        [[ -d "$PRODUCTION_PATH" && ! -L "$PRODUCTION_PATH" ]] ||
            refuse "lab production path missing: $PRODUCTION_PATH"
        if [[ -n "$PRODUCTION_UUID" ]]; then
            local lab_prod_uuid
            lab_prod_uuid=$(findmnt -nro UUID --target "$PRODUCTION_PATH" 2>/dev/null || true)
            [[ "$lab_prod_uuid" == "$PRODUCTION_UUID" ]] ||
                refuse "lab production UUID mismatch (observed '$lab_prod_uuid', expected '$PRODUCTION_UUID')"
        fi
    fi
}

snapshot_production_readback() {
    local target_path=$PRODUCTION_PATH
    local src fstype uuid opts
    src=$(findmnt -nro SOURCE --target "$target_path" 2>/dev/null || true)
    fstype=$(findmnt -nro FSTYPE --target "$target_path" 2>/dev/null || true)
    uuid=$(findmnt -nro UUID --target "$target_path" 2>/dev/null || true)
    opts=$(findmnt -nro OPTIONS --target "$target_path" 2>/dev/null || true)
    printf '%s|%s|%s|%s' "$src" "$fstype" "$uuid" "$opts"
}

verify_authorization() {
    local operation=$1
    local auth_dir=$2
    local unit_path=$3

    [[ -n "$auth_dir" ]] || refuse "signed Administrator --auth-dir is required for '$operation' in host mode"
    [[ -d "$auth_dir" && ! -L "$auth_dir" ]] || refuse "auth-dir must be a non-symlink directory: $auth_dir"

    local auth_file="$auth_dir/authorization.json"
    local sig_file="$auth_dir/authorization.json.sig"
    local signers_file="$auth_dir/allowed-signers"
    [[ -f "$auth_file" && ! -L "$auth_file" ]] || refuse "missing authorization.json in $auth_dir"
    [[ -f "$sig_file" && ! -L "$sig_file" ]] || refuse "missing authorization.json.sig in $auth_dir"
    [[ -f "$signers_file" && ! -L "$signers_file" ]] || refuse "missing allowed-signers in $auth_dir"

    require_cmd ssh-keygen python3 sha256sum

    # Step 0: Enforce that allowed-signers contains ONLY the single pinned Administrator key entry.
    python3 -I -B - "$signers_file" "$PINNED_ALLOWED_SIGNERS_LINE" <<'PY' || refuse "allowed-signers does not match pinned Administrator Ed25519 key"
import pathlib, sys
raw = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
expected = sys.argv[2]
lines = raw.splitlines()
if lines != [expected]:
    sys.stderr.write("allowed-signers must contain only the exact pinned Administrator key entry\n")
    sys.exit(1)
PY

    # Step 1: Verify detached OpenSSH signature against pinned allowed-signers & namespace.
    if ! ssh-keygen -Y verify \
        -f "$signers_file" \
        -I "$SIGNER_PRINCIPAL" \
        -n "$SIGNATURE_NAMESPACE" \
        -s "$sig_file" < "$auth_file" >/dev/null 2>&1; then
        refuse "detached OpenSSH signature verification failed for $auth_file"
    fi

    # Step 2: Validate authorization JSON schema, granted flag, UTC window, digests, and all 10 pinned identities.
    local script_sha signers_sha unit_sha=""
    script_sha=$(sha256sum "$SCRIPT_SELF" | awk '{print $1}')
    signers_sha=$(sha256sum "$signers_file" | awk '{print $1}')
    if [[ -n "$unit_path" ]]; then
        [[ -f "$unit_path" && ! -L "$unit_path" ]] || refuse "unit source missing or symlink: $unit_path"
        unit_sha=$(sha256sum "$unit_path" | awk '{print $1}')
    fi

    python3 -I -B - \
        "$auth_file" "$operation" "$EXPECTED_HOSTNAME" \
        "$SIGNER_PRINCIPAL" "$SIGNATURE_NAMESPACE" \
        "$script_sha" "$signers_sha" "$unit_sha" \
        "$PINNED_ROOT_UUID" "$PINNED_PRODUCTION_PATH" "$PINNED_PRODUCTION_UUID" \
        "$PINNED_IMAGE_DIR" "$PINNED_IMAGE" "$PINNED_IMAGE_BYTES" \
        "$PINNED_TARGET" "$PINNED_MAPPER_NAME" \
        "$PINNED_LUKS_UUID" "$PINNED_XFS_UUID" <<'PY' || refuse "authorization policy or time-window check failed"
import datetime
import json
import sys

(
    auth_path,
    operation,
    expected_host,
    expected_principal,
    expected_ns,
    script_sha,
    signers_sha,
    unit_sha,
    root_uuid,
    prod_path,
    prod_uuid,
    image_dir,
    image_path,
    image_bytes_str,
    target_path,
    mapper_name,
    luks_uuid,
    xfs_uuid,
) = sys.argv[1:]

with open(auth_path, "rb") as fh:
    doc = json.load(fh)

def fail(msg):
    sys.stderr.write(f"Authorization check failed: {msg}\n")
    sys.exit(1)

if doc.get("schemaVersion") != 1:
    fail("schemaVersion must be 1")
if doc.get("story") != "4.14":
    fail("story must be 4.14")
if doc.get("authorizationGranted") is not True:
    fail("authorizationGranted is not true (draft authorizations are refused)")
status = str(doc.get("status", ""))
if not status or status.startswith("draft"):
    fail(f"authorization status is not executable: {status!r}")

target = doc.get("targetHost") or {}
if target.get("hostname") != expected_host:
    fail(f"targetHost.hostname mismatch: {target.get('hostname')!r}")

sig = doc.get("administratorSignatory") or {}
if sig.get("principal") != expected_principal:
    fail("administratorSignatory.principal mismatch")
if sig.get("signatureNamespace") != expected_ns:
    fail("administratorSignatory.signatureNamespace mismatch")
if (sig.get("allowedSigners") or {}).get("sha256") != signers_sha:
    fail("administratorSignatory.allowedSigners.sha256 mismatch")

allowed_ops = doc.get("allowedOperations")
if not isinstance(allowed_ops, list) or operation not in allowed_ops:
    fail(f"operation {operation!r} not in allowedOperations")

pinned = doc.get("pinnedIdentities") or {}
expected_pinned = (
    ("rootUuid", root_uuid),
    ("productionPath", prod_path),
    ("productionUuid", prod_uuid),
    ("imageDir", image_dir),
    ("imagePath", image_path),
    ("imageBytes", int(image_bytes_str)),
    ("targetPath", target_path),
    ("mapperName", mapper_name),
    ("luksUuid", luks_uuid),
    ("xfsUuid", xfs_uuid),
)
for key, expected in expected_pinned:
    val = pinned.get(key)
    if type(val) is not type(expected) or val != expected:
        fail(f"pinnedIdentities.{key} mismatch")

artifacts = doc.get("artifacts") or {}
if (artifacts.get("mountGuardScript") or {}).get("sha256") != script_sha:
    fail("mountGuardScript sha256 mismatch")
if unit_sha:
    if (artifacts.get("systemdUnit") or {}).get("sha256") != unit_sha:
        fail("systemdUnit sha256 mismatch")

def parse_utc(raw, label):
    if not isinstance(raw, str) or not raw.endswith("Z"):
        fail(f"{label} must be an ISO-8601 UTC string ending in Z")
    try:
        dt = datetime.datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        fail(f"invalid {label}: {exc}")
    if dt.tzinfo is None:
        fail(f"{label} missing timezone")
    return dt.astimezone(datetime.timezone.utc)

start_dt = parse_utc(doc.get("windowStartUtc"), "windowStartUtc")
end_dt = parse_utc(doc.get("windowEndUtc"), "windowEndUtc")
if end_dt <= start_dt:
    fail("windowEndUtc must be after windowStartUtc")
if (end_dt - start_dt).total_seconds() > 86400:
    fail("authorization window exceeds 24 hours")

now_dt = datetime.datetime.now(datetime.timezone.utc)

if not (start_dt <= now_dt < end_dt):
    fail(f"current UTC time {now_dt.isoformat()} outside [{start_dt.isoformat()}, {end_dt.isoformat()})")
PY
}

dir_is_immutable() {
    local d=$1
    local attrs
    attrs=$(lsattr -d "$d" 2>/dev/null | awk '{print $1}') || return 1
    [[ "$attrs" == *i* ]]
}

ensure_empty_regular_dir() {
    local d=$1
    [[ -d "$d" && ! -L "$d" ]] || refuse "expected regular non-symlink directory: $d"
    local first_entry
    first_entry=$(find "$d" -mindepth 1 -maxdepth 1 -print -quit)
    [[ -z "$first_entry" ]] || refuse "uncovered mountpoint directory is not empty: $d (found: $first_entry)"
}

fence_underlying_dir_zero_downtime() {
    # Sets chattr +i on the uncovered directory beneath TARGET.
    # If TARGET is mounted, uses a private non-recursive bind-mount of TARGET's
    # parent directory so the active XFS mount stays uninterrupted.
    require_cmd findmnt mount umount chattr lsattr find

    if ! mountpoint -q "$TARGET"; then
        ensure_empty_regular_dir "$TARGET"
        chattr +i "$TARGET"
        dir_is_immutable "$TARGET" || refuse "failed to verify +i attribute on $TARGET"
        return 0
    fi

    # Run bind-mount inspection and chattr +i inside an isolated subshell so
    # trap-based cleanup always unmounts/removes tmp_bind without disabling set -e
    # in the parent shell.
    (
        set -euo pipefail
        parent=$(dirname "$TARGET")
        base=$(basename "$TARGET")
        tmp_bind=$(mktemp -d "${TMPDIR:-/tmp}/hx414-bind-XXXXXX")
        bind_mounted=0
        cleanup_bind() {
            local rc=$?
            set +e
            if (( bind_mounted )); then
                umount "$tmp_bind"
            fi
            rmdir "$tmp_bind" 2>/dev/null || true
            exit "$rc"
        }
        trap cleanup_bind EXIT

        chmod 0700 "$tmp_bind"
        mount --bind "$parent" "$tmp_bind" || refuse "failed private bind-mount of $parent"
        bind_mounted=1
        mount --make-private "$tmp_bind" || refuse "failed mount --make-private on $tmp_bind"

        under_target="$tmp_bind/$base"
        if mountpoint -q "$under_target"; then
            refuse "bind-mount unexpectedly propagated mountpoint at $under_target"
        fi
        if ! [[ -d "$under_target" && ! -L "$under_target" ]]; then
            refuse "underlying target is not a regular non-symlink directory: $under_target"
        fi
        first_entry=$(find "$under_target" -mindepth 1 -maxdepth 1 -print -quit)
        if [[ -n "$first_entry" ]]; then
            refuse "underlying uncovered mountpoint directory is not empty: $first_entry"
        fi
        chattr +i "$under_target" || refuse "chattr +i failed on underlying $TARGET"
        dir_is_immutable "$under_target" || refuse "immutable (+i) verification failed on underlying $TARGET"
    ) || exit 1
}

verify_mounted_staging() {
    local mounted_source mounted_fstype mounted_uuid quota_state
    mountpoint -q "$TARGET" || refuse "staging target is not mounted: $TARGET"
    mounted_source=$(findmnt -nro SOURCE --mountpoint "$TARGET")
    mounted_fstype=$(findmnt -nro FSTYPE --mountpoint "$TARGET")
    [[ "$mounted_fstype" == "xfs" ]] || refuse "staging mount fstype is '$mounted_fstype', expected 'xfs'"
    [[ $(readlink -f "$mounted_source") == "$(readlink -f "$MAPPER")" ]] ||
        refuse "mounted source '$mounted_source' does not match mapper '$MAPPER'"
    mounted_uuid=$(blkid -p -s UUID -o value "$MAPPER")
    [[ "$mounted_uuid" == "$XFS_UUID" ]] ||
        refuse "mounted XFS UUID '$mounted_uuid' does not match pinned '$XFS_UUID'"
    quota_state=$(xfs_quota -x -c 'state -p' "$TARGET")
    grep -Eq '^[[:space:]]*Accounting:[[:space:]]+ON[[:space:]]*$' <<<"$quota_state" &&
        grep -Eq '^[[:space:]]*Enforcement:[[:space:]]+ON[[:space:]]*$' <<<"$quota_state" ||
        refuse "XFS project quota accounting and enforcement must both be ON"
}

verify_image_file() {
    [[ -d "$IMAGE_DIR" && ! -L "$IMAGE_DIR" && -f "$IMAGE" && ! -L "$IMAGE" ]] ||
        refuse "expected regular non-symlink LUKS image in $IMAGE_DIR"
    if (( LAB_MODE == 0 )); then
        [[ $(stat -c '%u:%a' "$IMAGE_DIR") == "0:700" &&
           $(stat -c '%u:%a:%h' "$IMAGE") == "0:600:1" ]] ||
            refuse "unexpected staging image or directory ownership/mode/link count"
        [[ $(findmnt -nro UUID --target "$IMAGE") == "$ROOT_UUID" ]] ||
            refuse "staging image is not on pinned root filesystem UUID $ROOT_UUID"
        local blocks block_bytes
        read -r blocks block_bytes < <(stat -c '%b %B' "$IMAGE")
        (( blocks * block_bytes >= IMAGE_BYTES )) ||
            refuse "staging image is not fully preallocated"
    fi
    [[ $(stat -c %s "$IMAGE") == "$IMAGE_BYTES" ]] ||
        refuse "staging image size mismatch (observed $(stat -c %s "$IMAGE"), expected $IMAGE_BYTES)"
    cryptsetup isLuks --type luks2 "$IMAGE" ||
        refuse "staging image is not LUKS2: $IMAGE"
    local observed_luks_uuid
    observed_luks_uuid=$(cryptsetup luksUUID "$IMAGE")
    [[ "$observed_luks_uuid" == "$LUKS_UUID" ]] ||
        refuse "LUKS UUID mismatch (observed '$observed_luks_uuid', expected '$LUKS_UUID')"
}

cmd_status() {
    require_cmd findmnt python3
    local current_host root_uuid prod_src prod_fstype prod_uuid
    local staging_mounted="false" staging_src="" staging_fstype="" staging_opts=""
    local mapper_present="false" xfs_uuid="" luks_uuid=""
    local quota_accounting="null" quota_enforcement="null"
    local target_immutable="null" unit_enabled="null" unit_active="null"

    current_host=$(hostname -s)
    root_uuid=$(findmnt -nro UUID --mountpoint / 2>/dev/null || true)
    prod_src=$(findmnt -nro SOURCE --target "$PRODUCTION_PATH" 2>/dev/null || true)
    prod_fstype=$(findmnt -nro FSTYPE --target "$PRODUCTION_PATH" 2>/dev/null || true)
    prod_uuid=$(findmnt -nro UUID --target "$PRODUCTION_PATH" 2>/dev/null || true)

    if mountpoint -q "$TARGET" 2>/dev/null; then
        staging_mounted="true"
        staging_src=$(findmnt -nro SOURCE --mountpoint "$TARGET" 2>/dev/null || true)
        staging_fstype=$(findmnt -nro FSTYPE --mountpoint "$TARGET" 2>/dev/null || true)
        staging_opts=$(findmnt -nro OPTIONS --mountpoint "$TARGET" 2>/dev/null || true)
        if command -v xfs_quota >/dev/null 2>&1; then
            local qstate
            if qstate=$(xfs_quota -x -c 'state -p' "$TARGET" 2>/dev/null); then
                grep -Eq '^[[:space:]]*Accounting:[[:space:]]+ON[[:space:]]*$' <<<"$qstate" && quota_accounting="true" || quota_accounting="false"
                grep -Eq '^[[:space:]]*Enforcement:[[:space:]]+ON[[:space:]]*$' <<<"$qstate" && quota_enforcement="true" || quota_enforcement="false"
            fi
        fi
    elif [[ -d "$TARGET" && ! -L "$TARGET" ]] && command -v lsattr >/dev/null 2>&1; then
        if dir_is_immutable "$TARGET"; then
            target_immutable="true"
        else
            target_immutable="false"
        fi
    fi

    if [[ -b "$MAPPER" ]]; then
        mapper_present="true"
        if command -v blkid >/dev/null 2>&1; then
            xfs_uuid=$(blkid -p -s UUID -o value "$MAPPER" 2>/dev/null || true)
        fi
    fi
    if [[ -r "$IMAGE" ]] && command -v cryptsetup >/dev/null 2>&1; then
        luks_uuid=$(cryptsetup luksUUID "$IMAGE" 2>/dev/null || true)
    fi
    if (( LAB_MODE == 0 )) && command -v systemctl >/dev/null 2>&1; then
        unit_enabled=$(systemctl is-enabled "$UNIT_NAME" 2>/dev/null | head -n 1 || true)
        [[ -n "$unit_enabled" ]] || unit_enabled="not-installed"
        unit_active=$(systemctl is-active "$UNIT_NAME" 2>/dev/null | head -n 1 || true)
        [[ -n "$unit_active" ]] || unit_active="inactive"
    fi

    python3 -I -B - \
        "$current_host" "$EXPECTED_HOSTNAME" "$LAB_MODE" \
        "$root_uuid" "$ROOT_UUID" \
        "$PRODUCTION_PATH" "$prod_src" "$prod_fstype" "$prod_uuid" "$PRODUCTION_UUID" \
        "$TARGET" "$staging_mounted" "$staging_src" "$staging_fstype" "$staging_opts" \
        "$MAPPER" "$mapper_present" "$luks_uuid" "$LUKS_UUID" "$xfs_uuid" "$XFS_UUID" \
        "$quota_accounting" "$quota_enforcement" "$target_immutable" \
        "$unit_enabled" "$unit_active" <<'PY'
import json
import sys

(
    host, exp_host, lab_mode,
    root_uuid, exp_root_uuid,
    prod_path, prod_src, prod_fstype, prod_uuid, exp_prod_uuid,
    target, st_mounted, st_src, st_fstype, st_opts,
    mapper, mapper_present, luks_uuid, exp_luks_uuid, xfs_uuid, exp_xfs_uuid,
    q_acc, q_enf, tgt_imm, unit_en, unit_act,
) = sys.argv[1:]

def tri(v):
    if v == "true":
        return True
    if v == "false":
        return False
    return None

doc = {
    "kind": "staging-mount-guard-status-v1",
    "readOnly": True,
    "hostMutationPerformed": False,
    "labMode": lab_mode == "1",
    "hostname": host,
    "expectedHostname": exp_host,
    "hostnameMatches": host == exp_host,
    "rootUuid": root_uuid or None,
    "expectedRootUuid": exp_root_uuid or None,
    "production": {
        "path": prod_path,
        "source": prod_src or None,
        "fstype": prod_fstype or None,
        "uuid": prod_uuid or None,
        "expectedUuid": exp_prod_uuid or None,
        "uuidMatches": (prod_uuid == exp_prod_uuid) if exp_prod_uuid else None,
    },
    "staging": {
        "target": target,
        "mounted": st_mounted == "true",
        "source": st_src or None,
        "fstype": st_fstype or None,
        "options": st_opts.split(",") if st_opts else [],
        "mapper": mapper,
        "mapperPresent": mapper_present == "true",
        "luksUuid": luks_uuid or None,
        "expectedLuksUuid": exp_luks_uuid,
        "xfsUuid": xfs_uuid or None,
        "expectedXfsUuid": exp_xfs_uuid,
        "xfsProjectQuotaAccounting": tri(q_acc),
        "xfsProjectQuotaEnforcement": tri(q_enf),
        "uncoveredTargetImmutable": tri(tgt_imm),
    },
    "systemdUnit": {
        "name": "hexalith-staging-mount-fence.service",
        "enabled": None if unit_en == "null" else unit_en,
        "active": None if unit_act == "null" else unit_act,
    },
}
print(json.dumps(doc, indent=2, sort_keys=True))
PY
}

cmd_boot_fence() {
    verify_hostname
    [[ $EUID -eq 0 ]] || refuse "boot-fence requires root privileges"
    require_cmd findmnt mountpoint chattr lsattr find
    verify_hostname_and_filesystems

    if mountpoint -q "$TARGET"; then
        require_cmd blkid xfs_quota
        verify_mounted_staging
        fence_underlying_dir_zero_downtime
        printf 'boot-fence: active staging mount verified and underlying directory immutable (+i)\n'
    else
        ensure_empty_regular_dir "$TARGET"
        chattr +i "$TARGET"
        dir_is_immutable "$TARGET" || refuse "boot-fence failed to verify +i on $TARGET"
        printf 'boot-fence: uncovered staging mountpoint empty and immutable (+i): %s\n' "$TARGET"
    fi
}

cmd_install_guard() {
    local unit_src="$UNIT_SOURCE"
    if [[ -z "$unit_src" ]]; then
        unit_src="$SCRIPT_DIR/$UNIT_NAME"
    fi

    if (( LAB_MODE == 0 )); then
        verify_authorization "install-guard" "$AUTH_DIR" "$unit_src"
    fi

    verify_hostname_and_filesystems
    [[ $EUID -eq 0 ]] || refuse "install-guard requires root privileges"
    require_cmd findmnt mountpoint chattr lsattr find mount umount

    local prod_before prod_after
    prod_before=$(snapshot_production_readback)

    if mountpoint -q "$TARGET"; then
        require_cmd blkid xfs_quota
        verify_mounted_staging
    fi

    # Zero-downtime fence on underlying directory beneath TARGET.
    fence_underlying_dir_zero_downtime

    if (( LAB_MODE == 0 )); then
        require_cmd install systemctl
        [[ -f "$unit_src" && ! -L "$unit_src" ]] || refuse "systemd unit source missing: $unit_src"
        install -o root -g root -m 0755 "$SCRIPT_SELF" "$INSTALL_SCRIPT_PATH" ||
            refuse "failed installing $INSTALL_SCRIPT_PATH"
        install -o root -g root -m 0644 "$unit_src" "$INSTALL_UNIT_PATH" ||
            refuse "failed installing $INSTALL_UNIT_PATH"
        systemctl daemon-reload || refuse "systemctl daemon-reload failed"
        systemctl enable "$UNIT_NAME" || refuse "systemctl enable $UNIT_NAME failed"
    fi

    prod_after=$(snapshot_production_readback)
    [[ "$prod_before" == "$prod_after" ]] ||
        refuse "production mount readback changed during install-guard (before='$prod_before', after='$prod_after')"

    printf 'install-guard: zero-downtime fence verified on %s; production %s unchanged\n' "$TARGET" "$PRODUCTION_PATH"
}

cmd_open() {
    if (( LAB_MODE == 0 )); then
        [[ -z "$KEY_FILE" ]] || refuse "--key-file is forbidden in host mode; unlock interactively"
    fi
    verify_hostname
    [[ $EUID -eq 0 ]] || refuse "open requires root privileges"
    require_cmd findmnt mountpoint cryptsetup blkid mount xfs_quota find

    if (( LAB_MODE == 0 )); then
        [[ -t 0 ]] || refuse "open requires an interactive terminal in host mode"
    else
        [[ -n "$KEY_FILE" && -f "$KEY_FILE" && ! -L "$KEY_FILE" ]] ||
            refuse "lab open requires a regular non-symlink --key-file"
    fi

    verify_hostname_and_filesystems
    [[ ! -e "$MAPPER" && ! -L "$MAPPER" ]] || refuse "mapper already exists: $MAPPER"
    ! mountpoint -q "$TARGET" || refuse "staging target is already mounted: $TARGET"

    ensure_empty_regular_dir "$TARGET"
    verify_image_file

    local prod_before prod_after
    prod_before=$(snapshot_production_readback)

    if (( LAB_MODE == 0 )); then
        cryptsetup open --type luks2 "$IMAGE" "$MAPPER_NAME"
    else
        cryptsetup open --type luks2 --key-file "$KEY_FILE" "$IMAGE" "$MAPPER_NAME"
    fi

    if [[ ! -b "$MAPPER" ]]; then
        refuse "expected block mapper did not appear: $MAPPER"
    fi

    local observed_type observed_xfs_uuid
    observed_type=$(blkid -p -s TYPE -o value "$MAPPER" 2>/dev/null || true)
    observed_xfs_uuid=$(blkid -p -s UUID -o value "$MAPPER" 2>/dev/null || true)
    if [[ "$observed_type" != "xfs" || "$observed_xfs_uuid" != "$XFS_UUID" ]]; then
        cryptsetup close "$MAPPER_NAME" || true
        refuse "unlocked mapper filesystem mismatch (type='$observed_type', uuid='$observed_xfs_uuid', expected xfs/'$XFS_UUID')"
    fi

    if ! mount -t xfs -o prjquota,nodev,nosuid "$MAPPER" "$TARGET"; then
        cryptsetup close "$MAPPER_NAME" || true
        refuse "failed mounting XFS prjquota on $TARGET"
    fi

    if ! ( verify_mounted_staging ); then
        umount "$TARGET" || true
        cryptsetup close "$MAPPER_NAME" || true
        refuse "post-mount XFS/prjquota verification failed"
    fi

    prod_after=$(snapshot_production_readback)
    [[ "$prod_before" == "$prod_after" ]] ||
        refuse "production mount readback changed during open"

    printf 'open: verified LUKS2 (%s) + XFS prjquota (%s) mounted at %s\n' "$LUKS_UUID" "$XFS_UUID" "$TARGET"
}

cmd_verify_fence_reopen() {
    if (( LAB_MODE == 0 )); then
        [[ -z "$KEY_FILE" ]] || refuse "--key-file is forbidden in host mode"
        verify_authorization "verify-fence-reopen" "$AUTH_DIR" ""
        verify_hostname_and_filesystems
        [[ -t 0 ]] || refuse "verify-fence-reopen requires an interactive terminal in host mode"
    else
        verify_hostname_and_filesystems
    fi

    [[ $EUID -eq 0 ]] || refuse "verify-fence-reopen requires root privileges"
    require_cmd findmnt mountpoint cryptsetup blkid mount umount xfs_quota chattr lsattr find python3

    local prod_before prod_mid prod_after
    prod_before=$(snapshot_production_readback)

    if mountpoint -q "$TARGET"; then
        verify_mounted_staging
        umount "$TARGET" || refuse "could not unmount $TARGET (staging volume busy)"
    fi
    if [[ -b "$MAPPER" ]]; then
        cryptsetup close "$MAPPER_NAME" || refuse "could not close mapper $MAPPER_NAME"
    fi

    cmd_boot_fence

    # Prove uncovered mountpoint refuses writes with EPERM/EACCES/EROFS and stays empty.
    python3 -I -B - "$TARGET" <<'PY' || refuse "fenced uncovered target failed EPERM write-denial check"
import errno
import os
import sys

target = sys.argv[1]
probe = os.path.join(target, "s414-fence-write-probe")
try:
    os.mkdir(probe)
except OSError as exc:
    if exc.errno not in (errno.EPERM, errno.EACCES, errno.EROFS):
        sys.stderr.write(f"Unexpected errno {exc.errno} on fenced directory\n")
        sys.exit(1)
    print(f"fence-probe: denied with {errno.errorcode[exc.errno]}")
else:
    sys.stderr.write("FAIL: fenced directory accepted mkdir\n")
    sys.exit(1)
PY
    ensure_empty_regular_dir "$TARGET"

    prod_mid=$(snapshot_production_readback)
    [[ "$prod_before" == "$prod_mid" ]] ||
        refuse "production mount readback changed while staging was fenced"

    cmd_open

    prod_after=$(snapshot_production_readback)
    [[ "$prod_before" == "$prod_after" ]] ||
        refuse "production mount readback changed after reopen"

    printf 'verify-fence-reopen: fence denial and UUID-pinned reopen succeeded; production %s unchanged\n' "$PRODUCTION_PATH"
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --lab-config)
            [[ $# -ge 2 ]] || refuse "--lab-config requires a file argument"
            LAB_CONFIG=$2
            shift 2
            ;;
        --auth-dir)
            [[ $# -ge 2 ]] || refuse "--auth-dir requires a directory argument"
            AUTH_DIR=$2
            shift 2
            ;;
        --unit-source)
            [[ $# -ge 2 ]] || refuse "--unit-source requires a file argument"
            UNIT_SOURCE=$2
            shift 2
            ;;
        --key-file)
            [[ $# -ge 2 ]] || refuse "--key-file requires a file argument"
            KEY_FILE=$2
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        status|boot-fence|install-guard|open|verify-fence-reopen)
            [[ -z "$SUBCOMMAND" ]] || refuse "multiple subcommands supplied"
            SUBCOMMAND=$1
            shift
            ;;
        *)
            refuse "unknown argument: $1"
            ;;
    esac
done

[[ -n "$SUBCOMMAND" ]] || { usage >&2; exit 2; }

if [[ -n "$LAB_CONFIG" ]]; then
    load_lab_config "$LAB_CONFIG"
fi

case "$SUBCOMMAND" in
    status) cmd_status ;;
    boot-fence) cmd_boot_fence ;;
    install-guard) cmd_install_guard ;;
    open) cmd_open ;;
    verify-fence-reopen) cmd_verify_fence_reopen ;;
    *) usage >&2; exit 2 ;;
esac
