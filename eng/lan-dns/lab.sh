#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
: "${TMPDIR:?use run-with-temp}"
./fetch.sh "$TMPDIR/pkg"
uv venv --quiet "$TMPDIR/venv"
python="$TMPDIR/venv/bin/python"
uv pip install --quiet --python "$python" dnspython==2.8.0
sudo -n env TMPDIR="$TMPDIR" unshare -n bash -eu -c '
    ip link set lo up
    ip addr add 192.168.1.30/32 dev lo
    ip addr add 192.168.1.254/32 dev lo
    sysctl -qw net.ipv4.ip_unprivileged_port_start=0
    setpriv --reuid="$SUDO_UID" --regid="$SUDO_GID" --init-groups "$1" -B qualify.py "$TMPDIR/pkg/smartdns" "$2" --namespace
    sysctl -qw net.ipv4.ip_unprivileged_port_start=1024
    "$1" -B service_lab.py "$2"
' bash "$python" "$1"
