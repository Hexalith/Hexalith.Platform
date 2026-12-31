"""Reconstruct the Release inputs independently of the submitted plan."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def collect(artifacts):
    root = Path.cwd()
    agents = Path("references/Hexalith.Agents")
    builds = Path("references/Hexalith.Builds")
    roots = {}
    for folder in (agents, builds):
        revision = git("rev-parse", "HEAD:" + str(folder))
        if (folder.resolve() != root / folder or git("-C", folder, "rev-parse", "HEAD") != revision
                or git("-C", folder, "status", "--porcelain", "--ignore-submodules=none")):
            raise ValueError("direct source mismatch")
        roots[str(folder)] = revision
    obj = artifacts / "obj"
    binary = artifacts / "bin/SecretsVerifier/release"
    graph = {}
    packages = {}
    pending = ["SecretsVerifier"]
    while pending:
        project = pending.pop()
        if project in graph:
            continue
        data = json.loads((obj / project / "project.assets.json").read_bytes())
        path = Path(data["project"]["restore"]["projectPath"]).resolve().relative_to(root)
        if project.startswith("Hexalith.Agents") and not path.is_relative_to(agents / "src"):
            raise ValueError("Agents source mismatch")
        if project.startswith("Hexalith.Platform") and not path.is_relative_to("src"):
            raise ValueError("Platform source mismatch")
        graph[project] = {"root": str(path), "packages": []}
        for name, lib in sorted(data["libraries"].items()):
            if lib["type"] == "project":
                pending.append(name.split("/")[0])
                continue
            digest = lib["sha512"]
            if name not in packages:
                package = lib["path"]
                archive = next(p for base in data["packageFolders"]
                               if (p := Path(base) / package / (package.replace("/", ".") + ".nupkg")).is_file())
                packages[name] = dict(nuget=digest, archiveSha512=base64.b64encode(hashlib.sha512(archive.read_bytes()).digest()).decode())
            if packages[name]["nuget"] != digest:
                raise ValueError("package mismatch")
            graph[project]["packages"].append(name)
    sources = [Path(p) for p in ("Directory.Build.props", "Directory.Packages.props", "eng/SourceRestore.props",
               "eng/HistoricalPackageSecurity.props", "src/Hexalith.Platform.Agents.Host/OperationalSecretsComposition.cs")]
    for item in graph.values():
        folder = Path(item["root"]).parent
        if folder.is_relative_to("src"):
            sources.extend(f for f in folder.rglob("*") if f.is_file() and f.suffix in {".cs", ".csproj"}
                           and not {"bin", "obj"}.intersection(f.parts))
    source_hash = hashlib.sha256()
    for path in sorted(sources):
        source_hash.update(f"{path} {sha(path)}\n".encode())
    api = "Hexalith.EventStore.Contracts.dll"
    return dict(roots=roots, sdk=subprocess.check_output(["dotnet", "--version"], text=True).strip(),
                platform=".", platformSource=source_hash.hexdigest(), catalog=sha(builds / "Props/Directory.Packages.props"),
                observer=sha(agents / "src/Hexalith.Agents.Server/Ports/IProviderSecretReferenceObserver.cs"),
                extensionApi=sha(binary / api), projects=graph, packages=packages)


if __name__ == "__main__":
    artifacts = Path(sys.argv[1])
    target = artifacts / "bin/SecretsVerifier/release"
    graph = collect(artifacts)
    (target / "release.json").write_text(json.dumps(graph, sort_keys=True, indent=2) + "\n")
    print("Release graph", len(graph["packages"]), "packages", sha(target / "release.json"))
    print("Platform", git("rev-parse", "HEAD"))
    for name in sorted(target.glob("*.dll")):
        print(sha(name), name.name)
    hashes = {str(f.relative_to(target)): sha(f) for f in sorted(target.rglob("*"))
              if f.is_file() and f.name != "bundle.sha256"}
    digest = hashlib.sha256(json.dumps(hashes, separators=(",", ":"), sort_keys=True).encode()).hexdigest()
    (target / "bundle.sha256").write_text(digest + "\n")
    print("Harness", digest)
