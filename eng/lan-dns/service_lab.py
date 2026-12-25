"""Rehearse the systemd service in the lab network namespace only."""
import os
import secrets
import socket
import subprocess
import sys
import time
from pathlib import Path

from lan_dns import HERE, HOST, check_free, inventory, render
from probe import ask, private_pass, require


def main():
    require(socket.if_nameindex() == [(1, "lo")], "lab namespace required")
    root = Path(os.environ["TMPDIR"])
    names = inventory(sys.argv[1])
    config = root / "smartdns.conf"
    config.write_text(render(names, [HOST + "/32"]))
    unit = "hexalith-dns-lab-" + secrets.token_hex(6) + ".service"
    source = (HERE / "hexalith-lan-dns.service").read_text()
    service = source.split("[Service]\n")[1].split("[Install]")[0]
    mount = f"/run/{unit}"
    command = ["systemd-run", "--collect", "--unit=" + unit,
               f"--property=NetworkNamespacePath=/proc/{os.getpid()}/ns/net",
               f"--property=BindReadOnlyPaths={root}/pkg/smartdns:{mount}/smartdns"]
    for row in service.splitlines():
        if row.startswith("ExecStart="):
            start = row.split("=", 1)[1].replace("/opt/hexalith-lan-dns", mount).replace("%d", "${CREDENTIALS_DIRECTORY}").split()
        elif row:
            command.append("--property=" + row.replace("/opt/hexalith-lan-dns/smartdns.conf", str(config)))

    def ready(previous):
        for _ in range(60):
            pid = int(subprocess.check_output(["systemctl", "show", unit, "-p", "MainPID", "--value"]))
            if pid and pid != previous:
                lines = subprocess.check_output(["ss", "-Hlnutp"], text=True).splitlines()
                owned = [line.split() for line in lines if f"pid={pid}," in line]
                if sorted((r[0], r[4]) for r in owned) == [("tcp", HOST + ":53"), ("udp", HOST + ":53")]:
                    private_pass(names, ask)
                    return pid
            time.sleep(0.2)
        raise RuntimeError("unit not ready")

    check_free()
    try:
        subprocess.run(command + ["/usr/bin/env"] + start, check=True)
        pid = ready(0)
        subprocess.run(["systemctl", "restart", unit], check=True)
        pid = ready(pid)
        subprocess.run(["systemctl", "kill", "--signal=SIGKILL", unit], check=True)
        ready(pid)
    finally:
        subprocess.run(["systemctl", "stop", unit], check=False)
    check_free()
    print("systemd sockets, manual restart, restart on failure and withdrawal OK")


if __name__ == "__main__":
    main()
