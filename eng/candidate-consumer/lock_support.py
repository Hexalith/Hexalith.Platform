"""Generate the candidate-only supplement without changing the adopted owner lock."""
import json
import sys
import xml.etree.ElementTree as ET

from replay import CACHE, ROOT, PROPS, blob, read_plan, require

sys.path.insert(0, str(ROOT / "eng"))
from builds_tool_lock import content_hash, published_package_hash, verify_signature


def generate():
    builds = read_plan()["platformDirect"]["Builds"]
    catalog = ET.fromstring(blob("Builds", builds, PROPS))
    name = "Hexalith.Commons.UniqueIds"
    pin, = catalog.findall(f".//PackageVersion[@Include='{name}']")
    version = catalog.findtext(".//HexalithCommonsVersion")
    require(version and pin.get("Version") == "$(HexalithCommonsVersion)", name)
    archive = CACHE / name.lower() / version / f"{name.lower()}.{version}.nupkg"
    require(verify_signature(archive).returncode == 0, name + " repository signature")
    digest = published_package_hash(version, name)
    require(content_hash(archive.read_bytes()) == digest, name + " archive")
    output = dict(schemaVersion=1, catalogCommit=builds,
                  packages=[dict(id=name, version=version, contentHash=digest)])
    (ROOT / "eng/candidate-consumer/support.lock.json").write_text(json.dumps(output, indent=2) + "\n")


if __name__ == "__main__":
    generate()
