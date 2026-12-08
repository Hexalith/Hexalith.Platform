import json
import re
import subprocess
from pathlib import Path

def read(*argv):
    return subprocess.run(argv, capture_output=True, text=True, timeout=6, check=False)

def query(selector, path):
    out = read("/usr/bin/findmnt", "--json", "--list", "--output",
               "TARGET,SOURCE,FSTYPE,UUID", selector, path)
    if out.returncode != 0:
        return None
    rows = json.loads(out.stdout)["filesystems"]
    if len(rows) != 1:
        return None
    return rows[0]

boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
mount = query("--mountpoint", "/var/lib/hexalith-staging-localpv")
if boot != "aa2d975a-20a5-43dd-b6f7-2682465803a6" or not mount or mount["source"] != "/dev/mapper/hexalith-staging-localpv" or mount["uuid"] != "6b6997d2-fd66-46d5-a82d-8d7a6761cfdf":
    raise SystemExit("Boot, staging source or filesystem changed; collect a new inventory before citing it")
mapper = Path(mount["source"]).resolve(strict=True).name
if not re.fullmatch(r"dm-[0-9]+", mapper):
    raise SystemExit("Unrecognized staging mapper")
dev = Path("/sys/class/block") / mapper
mapper_uuid = (dev / "dm/uuid").read_text().strip()
slave = sorted((dev / "slaves").iterdir())
if len(slave) != 1 or not re.fullmatch(r"loop[0-9]+", slave[0].name):
    raise SystemExit("Unrecognized staging backing chain")
loop = slave[0].name
image = (slave[0] / "loop/backing_file").read_text().strip()
if image != "/var/lib/hexalith-staging-storage/staging-localpv.luks":
    raise SystemExit("Staging image path changed")
details = read("/usr/bin/lsblk", "--json", "--nodeps", "--output", "NAME,FSTYPE,FSVER,UUID", "--", "/dev/" + loop)
print(json.dumps({
    "bootId": boot,
    "mount": mount,
    "mapperDevice": "/dev/" + mapper,
    "mapperUuid": mapper_uuid if re.fullmatch(r"CRYPT-LUKS[12]-[0-9a-f]{32}-hexalith-staging-localpv", mapper_uuid) else None,
    "loopDevice": "/dev/" + loop,
    "loopBlockMetadata": json.loads(details.stdout)["blockdevices"] if details.returncode == 0 else None,
    "backingImage": image,
    "imageParentFilesystem": query("--target", str(Path(image).parent)),
    "parentIsSeparateMount": query("--mountpoint", str(Path(image).parent)) is not None
}, sort_keys=True, indent=2))

