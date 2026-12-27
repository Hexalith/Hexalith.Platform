"""Platform-owned toolchain selected by the complete Works parity qualification.

The Builds catalog (``HexalithDaprRuntimeVersion`` / ``HexalithDaprCliVersion``) is the single version authority
for the Works fleet. Platform composes the Dapr control plane from it, and this helper derives the sidecar
runtime and CLI from the same catalog. Platform records the qualified Linux daprd digest for each runtime in
``config/works-proof-toolchains/``. The original record in ``config/works-proof-toolchain.json`` covers 1.19.1.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import subprocess
import time
import xml.etree.ElementTree as ET

PIN = "config/works-proof-toolchain.json"
STABLE = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
DIGEST = re.compile(r"[a-f0-9]{64}")
DEFAULT_TIMEOUT = 30
HASH_CHUNK_SIZE = 65536


def builds_catalog(root, environ=None):
    """Resolve the Builds catalog exactly as Platform's Directory.Build.props resolves HexalithBuildsRoot."""
    root = Path(root)
    environ = os.environ if environ is None else environ
    configured = environ.get("HexalithBuildsRoot", "").strip()
    if configured:
        builds = Path(configured) if Path(configured).is_absolute() else root / configured
    elif (root.parent / "Hexalith.Builds/Props/Directory.Packages.props").is_file():
        builds = root.parent / "Hexalith.Builds"
    else:
        builds = root / "references/Hexalith.Builds"
    return builds / "Props/Directory.Packages.props"


def catalog_version(catalog, name):
    """Read one exact stable Builds catalog pin; conditional or repeated selections are refused."""
    values = [item for item in ET.parse(catalog).getroot().iter(name)]
    if len(values) != 1 or values[0].get("Condition") is not None:
        raise ValueError("The Builds catalog must select exactly one unconditional " + name + ": " + str(catalog))
    value = values[0].text or ""
    if not STABLE.fullmatch(value):
        raise ValueError("The Builds catalog " + name + " must be an exact stable version: " + repr(value))
    return value


def load(root, environ=None):
    """Derive the Works proof toolchain from the Builds catalog and bind its qualified Linux runtime hash."""
    catalog = builds_catalog(root, environ)
    runtime = catalog_version(catalog, "HexalithDaprRuntimeVersion")
    cli = catalog_version(catalog, "HexalithDaprCliVersion")
    versioned = Path(root) / "config/works-proof-toolchains" / (runtime + ".json")
    path = versioned if versioned.is_file() else Path(root) / PIN
    contents = path.read_bytes()
    pins = json.loads(contents)
    if not isinstance(pins, dict) or set(pins) != {"qualifiedDaprRuntime", "linuxAmd64DaprdSha256"} or not isinstance(
        pins["qualifiedDaprRuntime"], str
    ) or not STABLE.fullmatch(pins["qualifiedDaprRuntime"]) or not isinstance(
        pins["linuxAmd64DaprdSha256"], str
    ) or not DIGEST.fullmatch(pins["linuxAmd64DaprdSha256"]):
        raise ValueError("Platform Works proof toolchain requires an exact stable qualified runtime and a lowercase Linux runtime hash")
    if runtime != pins["qualifiedDaprRuntime"]:
        raise ValueError("The Builds catalog selects Dapr runtime " + runtime + " but Platform qualified the Works proof runtime hash for "
                         + pins["qualifiedDaprRuntime"] + "; requalify the Linux runtime before using the new catalog pin")
    return {"daprCli": cli, "daprRuntime": runtime, "linuxAmd64DaprdSha256": pins["linuxAmd64DaprdSha256"],
            "pinSha256": hashlib.sha256(contents).hexdigest(),
            "catalog": str(catalog), "catalogSha256": hashlib.sha256(catalog.read_bytes()).hexdigest()}


def _validate_timeout(timeout):
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Toolchain qualification timeout must be a positive finite number")
    return timeout


def _hash_regular_file(path, timeout=DEFAULT_TIMEOUT):
    """Hash a regular file in bounded chunks under a monotonic deadline so special files or stalled reads cannot hang."""
    timeout = _validate_timeout(timeout)
    deadline = time.monotonic() + timeout
    info = os.stat(path)
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("The qualified daprd must be a regular file: " + str(path))
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
    fd = os.open(path, flags)
    try:
        opened = os.fstat(fd)
        if not stat.S_ISREG(opened.st_mode):
            raise ValueError("The qualified daprd must be a regular file: " + str(path))
        digest = hashlib.sha256()
        while True:
            if time.monotonic() > deadline:
                raise TimeoutError("Timed out hashing daprd after " + str(timeout) + "s: " + str(path))
            chunk = os.read(fd, HASH_CHUNK_SIZE)
            if time.monotonic() > deadline:
                raise TimeoutError("Timed out hashing daprd after " + str(timeout) + "s: " + str(path))
            if not chunk:
                break
            digest.update(chunk)
        return digest.hexdigest()
    finally:
        os.close(fd)


def qualify(root, runtime, environ=None, timeout=DEFAULT_TIMEOUT):
    """Refuse an unqualified runtime before any live fleet starts; retain actual tool identity."""
    timeout = _validate_timeout(timeout)
    pins = load(root, environ)
    runtime = Path(runtime).resolve(strict=True)
    digest = _hash_regular_file(runtime, timeout=timeout)
    if digest != pins["linuxAmd64DaprdSha256"]:
        raise ValueError("Installed daprd differs from Platform's qualified Works proof runtime hash")
    # The catalog-selected qualification record binds these exact runtime bytes.
    # The CLI's runtime report can refer to a different installation.
    if not os.access(runtime, os.X_OK):
        raise PermissionError("The qualified daprd is not executable: " + str(runtime))
    cli = subprocess.check_output(["dapr", "--version"], text=True, timeout=timeout)
    if not re.search(
        r"(?m)^CLI version:\s*" + re.escape(pins["daprCli"]) + r"\s*$", cli
    ):
        raise ValueError("Installed Dapr differs from Platform's qualified Works proof toolchain")
    return pins | {"runtime": str(runtime), "runtimeSha256": digest}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--github-output", type=Path, required=True)
    args = parser.parse_args()
    pins = load(Path(__file__).resolve().parents[1])
    with args.github_output.open("a") as output:
        output.write("dapr-cli=" + pins["daprCli"] + "\ndapr-runtime=" + pins["daprRuntime"] + "\n")


def registry_pins(root, runtime, *, versions, timeout=DEFAULT_TIMEOUT):
    """Resolve the deployed direct Builds checkout, never a sibling or ambient override."""
    root = Path(root).resolve(strict=True)
    builds = root / "references/Hexalith.Builds"
    runtime = Path(runtime)
    if builds.resolve(strict=True) != builds or not runtime.is_absolute() or runtime.resolve(strict=True) != runtime:
        raise ValueError("Registry toolchain location refused")
    pins = load(root, {"HexalithBuildsRoot": str(builds)})
    catalog = Path(pins["catalog"])
    # Match CompositionPrerequisiteProbe's complete banner. Build metadata
    # does not affect release identity. A prerelease is never the pinned SDK.
    banner = re.fullmatch(r"(?:Aspire(?: CLI)?(?: version)?[: ]+)?([0-9]+(?:\.[0-9]+){2})(?:\.0)?"
                          r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?",
                          versions.get("aspire", "").strip(), re.ASCII | re.IGNORECASE)
    if not banner:
        raise ValueError("Registry toolchain refused")
    versions = versions | {"aspire": banner[1]}
    aspire_pin = catalog_version(catalog, "HexalithAspireAppHostSdkVersion")
    dotnet_version = versions.get("dotnet", "")
    if catalog.resolve(strict=True) != catalog or not re.fullmatch(r"11\.0\.1\d\d", dotnet_version) or {
        k: v for k, v in versions.items() if k != "dotnet"
    } != {
        "aspire": aspire_pin, "dapr": pins["daprCli"], "daprd": pins["daprRuntime"]
    } or not os.access(runtime, os.X_OK) or _hash_regular_file(runtime, timeout) != pins["linuxAmd64DaprdSha256"]:
        raise ValueError("Registry toolchain refused")
    return {name: pins[name] for name in ("catalogSha256", "linuxAmd64DaprdSha256", "pinSha256")}


if __name__ == "__main__":
    main()
