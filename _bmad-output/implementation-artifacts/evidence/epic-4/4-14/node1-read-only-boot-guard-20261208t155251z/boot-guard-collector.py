import datetime, json, os, re, socket, subprocess
from pathlib import Path

os.environ["LC_ALL"] = "C"
os.environ["PATH"] = "/usr/sbin:/usr/bin:/sbin:/bin"
host = socket.gethostname().split(".")[0]
if host != "node1":
    raise SystemExit("Unexpected host name")
stage = "/var/lib/hexalith-staging-localpv"
mapper = "hexalith-staging-localpv"
expected = {"hexalith-staging-shared", "hexalith-staging-env", "hexalith-staging-app", "hexalith-staging-observer"}

def read(*argv):
    return subprocess.run(argv, capture_output=True, text=True, timeout=6, check=False)

def show(unit, *fields):
    result = read("systemctl", "show", "--no-pager", *["--property=" + f for f in fields], "--", unit)
    return {k: v for row in result.stdout.splitlines() if "=" in row
            for k, v in [row.split("=", 1)] if k in fields}

def table(path, pred):
    try:
        with open(path) as stream:
            return {"status": "readable", "matchingEntryCount": sum(1 for line in stream
                    if (s := line.split("#", 1)[0].split()) and pred(s))}
    except FileNotFoundError:
        return {"status": "absent"}
    except PermissionError:
        return {"status": "unreadable"}

def certs(folder):
    if not folder.is_dir():
        return {"directoryPresent": False, "matches": {}, "notSeen": sorted(expected)}
    found = {}
    unreadable = 0
    for p in sorted(folder.glob("*.crt")) + sorted(folder.glob("*.cer")) + sorted(folder.glob("*/*.crt")) + sorted(folder.glob("*/*.cer")):
        if p.is_symlink() or p.parent.is_symlink() or not p.is_file():
            continue
        result = read("openssl", "x509", "-in", str(p), "-noout", "-subject", "-nameopt", "RFC2253",
                      "-fingerprint", "-sha256", "-enddate")
        if result.returncode:
            unreadable += 1
            continue
        fields = {}
        for line in result.stdout.splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                fields[key.lower()] = value.strip()
        m = re.search(r"(?:^|,)CN=([a-z0-9-]+)(?:,|$)", fields.get("subject", ""))
        if m and m[1] in expected:
            found.setdefault(m[1], []).append({"subject": fields.get("subject"),
                "fingerprintSha256": fields.get("sha256 fingerprint"), "notAfter": fields.get("notafter")})
    return {"directoryPresent": True, "matches": found, "notSeen": sorted(expected - found.keys()),
            "unreadableOrNonCertificateFiles": unreadable}

mount_unit = read("systemd-escape", "--path", "--suffix=mount", stage).stdout.strip()
crypt_unit = "systemd-cryptsetup@" + read("systemd-escape", mapper).stdout.strip() + ".service"
if not mount_unit or not crypt_unit:
    raise SystemExit("Unable to resolve stage-specific unit names")
props = ("LoadState", "ActiveState", "UnitFileState", "FragmentPath", "SourcePath")
units = read("systemctl", "list-unit-files", "--no-legend", "--no-pager", "*staging*", "*localpv*")
names = [line.split()[0] for line in units.stdout.splitlines() if line.split()
         and re.fullmatch(r"[a-zA-Z0-9_.@\\-]+", line.split()[0])]
kubelet = show("kubelet.service", "LoadState", "ActiveState", "RequiresMountsFor", "WantsMountsFor",
               "Requires", "After", "BindsTo", "Requisite")
guard = {k: [p for p in v.split() if any(item in p for item in (mount_unit, crypt_unit, mapper, stage))]
         for k, v in kubelet.items() if k not in ("LoadState", "ActiveState")}
print(json.dumps({
  "kind": "story-4.14-node1-boot-guard-read-only-observation-v1",
  "observedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
  "node": host,
  "bootId": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
  "fstab": table("/etc/fstab", lambda s: len(s) >= 2 and s[1] == stage),
  "crypttab": table("/etc/crypttab", lambda s: s[0] == mapper),
  "systemd": {
    "mount": {"unit": mount_unit, **show(mount_unit, *props, "What", "Where")},
    "cryptsetup": {"unit": crypt_unit, **show(crypt_unit, *props)},
    "matchingInstalledUnitNames": sorted(set(names)),
    "matchingInstalledUnitQueryExit": units.returncode,
    "kubeletStagingDependencies": guard,
    "kubeletActiveState": kubelet.get("ActiveState")
  },
  "nodeRoleCertificateInventory": certs(Path.home() / ".config" / "hexalith-staging-foundation"),
  "hostMutationPerformed": False,
  "kubernetesContacted": False
}, sort_keys=True, indent=2))

