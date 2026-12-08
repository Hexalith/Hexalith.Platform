import datetime, json, os, re, shutil, socket, stat, subprocess
from pathlib import Path

os.environ["LC_ALL"] = "C"
os.environ["PATH"] = "/usr/sbin:/usr/bin:/sbin:/bin"
host = socket.gethostname().split(".")[0]
if host != "node1":
    raise SystemExit("Unexpected host name; no inventory collected")

def read(*argv):
    return subprocess.run(argv, capture_output=True, text=True, timeout=6, check=False)

def mount(path, exact=False):
    selector = "--mountpoint" if exact else "--target"
    result = read("findmnt", "--json", "--list", "--output",
                  "TARGET,SOURCE,FSTYPE,OPTIONS,UUID,MAJ:MIN", selector, path)
    if result.returncode == 1 and not result.stderr.strip() and exact:
        return {"requestedPath": path, "mounted": False}
    if result.returncode != 0:
        return {"requestedPath": path, "mounted": None, "inspectionExit": result.returncode}
    rows = json.loads(result.stdout)["filesystems"]
    if len(rows) != 1:
        return {"requestedPath": path, "mounted": None, "matchCount": len(rows)}
    row = rows[0]
    if row["fstype"] not in ("ext4", "xfs", "btrfs"):
        return {"requestedPath": path, "mounted": True, "filesystem": row["fstype"],
                "detailsWithheld": "Unexpected filesystem type"}
    options = set(row["options"].split(","))
    allowed = {"rw", "ro", "relatime", "rw", "prjquota", "pquota",
               "prjquota", "usrquota", "grpquota", "noquota", "nosuid", "nodev", "noexec"}
    source = row["source"]
    block = source.split("[", 1)[0]
    backing = None
    if block.startswith("/dev/") and os.path.exists(block) and stat.S_ISBLK(os.stat(block).st_mode):
        req = read("lsblk", "--json", "--bytes", "--inverse", "--output",
                   "NAME,KNAME,PKNAME,TYPE,FSTYPE,SIZE,UUID", "--", block)
        if req.returncode == 0:
            backing = json.loads(req.stdout)["blockdevices"]
    v = os.statvfs(path)
    return {"requestedPath": path, "mounted": True, "mountpoint": row["target"],
            "source": source, "filesystem": row["fstype"], "uuid": row["uuid"],
            "majorMinor": row["maj:min"], "selectedOptions": sorted(options & allowed),
            "totalBytes": v.f_blocks * v.f_frsize, "availableBytes": v.f_bavail * v.f_frsize,
            "blockAncestry": backing}

def metadata(path):
    try:
        s = os.lstat(path)
    except FileNotFoundError:
        return {"present": False}
    except PermissionError:
        return {"present": None, "reason": "permission-denied"}
    kind = ("regular" if stat.S_ISREG(s.st_mode) else "directory" if stat.S_ISDIR(s.st_mode)
            else "symlink" if stat.S_ISLNK(s.st_mode) else "block" if stat.S_ISBLK(s.st_mode) else "other")
    return {"present": True, "type": kind, "sizeBytes": s.st_size,
            "allocatedBytes": s.st_blocks * 512 if kind == "regular" else None}

def threshold_config():
    values = {}
    file = Path("/var/lib/kubelet/config.yaml")
    current = None
    sought = {"evictionHard", "evictionSoft", "evictionMinimumReclaim"}
    try:
        with file.open() as stream:
            for line in stream:
                top = re.match(r'^([a-zA-Z][a-zA-Z0-9]*):', line)
                if top:
                    current = top[1] if top[1] in sought else None
                field = re.fullmatch(r'\s+(nodefs\.available|imagefs\.available|containerfs\.available):\s*["\']?([0-9.]+(?:%|Mi|Gi|Ki)?)["\']?\s*(?:#.*)?', line)
                if current and field:
                    values.setdefault(current, {})[field[1]] = field[2]
    except (FileNotFoundError, PermissionError):
        return {"file": str(file), "readable": False}
    return {"file": str(file), "readable": True, "recorded": values,
            "effectiveConfigurationVerified": False}

stage = "/var/lib/hexalith-staging-localpv"
image = "/var/lib/hexalith-staging-storage/staging-localpv.luks"
mapper = "/dev/mapper/hexalith-staging-localpv"
staging = mount(stage, exact=True)
image_meta = metadata(image)
mapper_meta = metadata(mapper)
luks = {"verified": None, "reason": "No readable known regular image or cryptsetup unavailable"}
if image_meta.get("type") == "regular" and os.access(image, os.R_OK) and shutil.which("cryptsetup"):
    probe = read("cryptsetup", "isLuks", "--type", "luks2", image)
    luks = {"verified": True if probe.returncode == 0 else None, "inspectionExit": probe.returncode}
stage_source = staging.get("source", "").split("[", 1)[0]
loops = []
if stage_source.startswith("/dev/"):
    for block in (staging.get("blockAncestry") or []):
        current = [block]
        while current:
            item = current.pop()
            current.extend(item.get("children") or [])
            if item.get("type") == "loop" and re.fullmatch(r"loop[0-9]+", item.get("kname", "")):
                entry = Path("/sys/class/block") / item["kname"] / "loop/backing_file"
                try:
                    value = entry.read_text().strip()
                except OSError:
                    value = None
                loops.append({"device": "/dev/" + item["kname"], "backingFile": value})
xfs = {"accounting": None, "enforcement": None}
if staging.get("filesystem") == "xfs" and shutil.which("xfs_quota"):
    quota = read("xfs_quota", "-x", "-c", "state -p", stage)
    xfs["inspectionExit"] = quota.returncode
    if quota.returncode == 0:
        for key in ("accounting", "enforcement"):
            state = re.search(r"^\s*" + key + r":\s*(ON|OFF)\s*$", quota.stdout,
                              flags=re.IGNORECASE | re.MULTILINE)
            xfs[key] = state[1].upper() == "ON" if state else None

print(json.dumps({
   "kind": "story-4.14-node1-storage-read-only-observation-v1",
   "observedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
   "node": host,
   "bootId": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
   "root": mount("/"),
   "productionOpenEbs": mount("/var/openebs/local"),
   "staging": staging,
   "stagingMountpointPath": metadata(stage),
   "stagingImage": {"path": image, **image_meta},
   "stagingMapper": {"path": mapper, **mapper_meta},
   "stagingLoopBackings": loops,
   "luks2ImageProbe": luks,
   "xfsProjectQuota": xfs,
   "kubeletEvictionConfig": threshold_config(),
   "toolsPresent": {name: shutil.which(name) is not None for name in ("cryptsetup", "mkfs.xfs", "xfs_quota")},
   "hostMutationPerformed": False,
   "kubernetesContacted": False
}, indent=2, sort_keys=True))

