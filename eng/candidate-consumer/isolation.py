"""Exercise simultaneous private and published restores plus separate temporary Redis Stack instances."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import base64
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import threading
import time
import xml.etree.ElementTree as ET

from replay import CACHE, ROOT, require


def invoke(*args, **kwargs):
    return subprocess.check_output(args, timeout=90, text=True, **kwargs).strip()


def restore(directory, package, version, feed=None):
    directory.mkdir()
    cache = directory / "packages"
    config = ET.fromstring("<configuration><packageSources><clear/></packageSources><packageSourceMapping/></configuration>")
    sources = [("offline", CACHE, "*")]
    if feed is not None:
        sources.append(("private", feed, "Hexalith.Memories.*"))
    for key, path, pattern in sources:
        ET.SubElement(config.find("packageSources"), "add", key=key, value=str(path))
        source = ET.SubElement(config.find("packageSourceMapping"), "packageSource", key=key)
        ET.SubElement(source, "package", pattern=pattern)
    ET.ElementTree(config).write(directory / "NuGet.Config")
    project = directory / "consumer.csproj"
    project.write_text(f"""<Project Sdk="Microsoft.NET.Sdk">
      <PropertyGroup><TargetFramework>net11.0</TargetFramework></PropertyGroup>
      <ItemGroup><PackageReference Include="{package}" Version="[{version}]" /></ItemGroup></Project>""")
    invoke("dotnet", "restore", project, "--configfile", directory / "NuGet.Config", "--packages", cache,
           "-p:NuGetAudit=false", cwd=directory, env=dict(os.environ, HOME=str(directory), NUGET_PACKAGES=str(cache)))
    artifact = cache / package.lower() / version / f"{package.lower()}.{version}.nupkg"
    return base64.b64encode(hashlib.sha512(artifact.read_bytes()).digest()).decode()


def verify(work, feed, version, candidate_hash):
    package = "Hexalith.Memories.Contracts"
    published = json.loads((ROOT / "eng/owner-packages.lock.json").read_bytes())["packages"]
    baseline_hash, = (r["contentHash"] for r in published if r["id"] == package and r["version"] == version)
    require(baseline_hash != candidate_hash, package + " indistinguishable")
    markers = [secrets.token_hex(16) for _ in range(2)]
    barrier = threading.Barrier(2, timeout=120)

    def run(index):
        directory = work / ("baseline" if index == 0 else "private")
        with ExitStack() as cleanup:
            image = "redis/redis-stack:latest@sha256:880df9c228597cb0d15b585f39a4327d6ee2d8b0d0f155e3f75dba9a761d4ec3"
            name = "candidate-isolation-" + markers[index]
            cleanup.callback(invoke, "docker", "rm", "-fv", name)
            invoke("docker", "run", "--pull=never", "--network=none", "--name", name, "-d", image)

            def redis(*args):
                return invoke("docker", "exec", name, "redis-cli", "--raw", *args)

            barrier.wait()
            actual = restore(directory, package, version, feed if index else None)
            require(actual == (candidate_hash if index else baseline_hash), package + " cross-run restore")
            require(redis("FT.CREATE", "scope", "ON", "HASH", "SCHEMA", "marker", "TEXT") == "OK", "index")
            require(redis("HSET", "marker", "marker", markers[index]) == "1", "marker")
            barrier.wait()
            for _ in range(50):
                if redis("FT.SEARCH", "scope", markers[index], "NOCONTENT") == "1\nmarker":
                    break
                time.sleep(.1)
            else:
                raise RuntimeError("local marker unavailable")
            require(redis("FT.SEARCH", "scope", markers[1-index], "NOCONTENT") == "0", "foreign marker")
            barrier.wait()
        require(not invoke("docker", "ps", "-aq", "--filter", "name=^/" + name + "$"), "container cleanup")

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(run, (0, 1)))
    print("Separate same-version restores and simultaneous Redis Stack marker searches passed. Both containers removed.")


def verify_during_run(root, version, published, finished):
    """Check a released consumer alongside the real signed mapping and run-owned Redis."""
    package = "Hexalith.Memories.Contracts"
    relative = Path(package.lower()) / version / f"{package.lower()}.{version}.nupkg"
    baseline = root / "baseline"
    require(restore(baseline, package, version) == published, "published restore")
    while not finished.wait(.5):
        runs = list((root / "runs").glob("*/candidate/handoff.json"))
        if runs:
            handoff, = runs
            run = handoff.parents[1]
            name = "hexalith-g4-" + run.name + "-redis"
            if name in invoke("docker", "ps", "--format", "{{.Names}}").splitlines():
                break
    else:
        raise RuntimeError("no concurrent service window")

    labels = json.loads(invoke("docker", "inspect", "--format", "{{json .Config.Labels}}", name))
    require(run.name in labels.values(), "Redis run label")
    private = handoff.parent / "packages" / relative
    feed = handoff.parent / "feed" / f"{package}.{version}.nupkg"
    candidate = base64.b64encode(hashlib.sha512(feed.read_bytes()).digest()).decode()
    require(candidate != published and private.read_bytes() == feed.read_bytes(), "private restore")

    markers = [secrets.token_hex(18) for _ in range(2)]
    other = "candidate-baseline-" + markers[1]
    image = "redis/redis-stack:latest@sha256:880df9c228597cb0d15b585f39a4327d6ee2d8b0d0f155e3f75dba9a761d4ec3"
    invoke("docker", "run", "--pull=never", "--network=none", "--name", other, "-d", image)
    try:
        def redis(index, *args):
            return invoke("docker", "exec", (name, other)[index], "redis-cli", "--raw", *args)

        for i in (0, 1):
            for _ in range(30):
                try:
                    if redis(i, "PING") == "PONG":
                        break
                except subprocess.CalledProcessError:
                    pass
                time.sleep(.2)
            require(redis(i, "SET", "story314:" + markers[i], markers[i], "EX", "90", "NX") == "OK", "write")
        for i in (0, 1):
            require(redis(i, "GET", "story314:" + markers[i]) == markers[i], "own marker")
            require(redis(i, "EXISTS", "story314:" + markers[1-i]) == "0", "foreign marker")
        for path, digest in [(baseline / "packages" / relative, published), (private, candidate)]:
            require(base64.b64encode(hashlib.sha512(path.read_bytes()).digest()).decode() == digest, "cache drift")
    finally:
        invoke("docker", "rm", "-fv", other)
    require(not invoke("docker", "ps", "-aq", "--filter", "name=^/" + other + "$"), "baseline cleanup")
    print("Separate private caches", run.name, published, candidate)
    print("Both own-marker reads and foreign-marker misses verified. Cache identities unchanged.")
    print("Baseline removed", flush=True)
