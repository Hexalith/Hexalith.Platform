"""Disposable offline feasibility experiment. Never starts an environment or issues evidence."""
import argparse
import shutil
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile

from replay import (CACHE, CLIENT, CLIENT_OBJECTS, HERE, MANIFEST, MEM, READER, ROOT, TEST,
                    compare, digest, index, read_plan, require, select, suite, unique)
from root_probe import export, resolve


def check_report(trx, required, body):
    definitions = {}
    for unit in trx.findall("./{*}TestDefinitions/{*}UnitTest"):
        method = unit.find("{*}TestMethod")
        identity = method.get("className") + "." + method.get("name")
        require(Path(method.get("codeBase")) == body and unit.get("id") not in definitions, identity)
        definitions[unit.get("id")] = (unit.find("{*}Execution").get("id"), identity)
    require(sorted(name for _, name in definitions.values()) == required, "native definitions")
    for result in trx.findall("./{*}Results/{*}UnitTestResult"):
        name = result.get("testName")
        require(definitions.pop(result.get("testId"), None) == (result.get("executionId"), name), name)
        require(result.get("outcome") == "Failed" and
                result.findtext("{*}Output/{*}ErrorInfo/{*}Message") == "offline probe - no environment", name)
    require(not definitions, "missing native IDs")
    print("Both required IDs mapped to deliberate offline failures.")


def project(root, name):
    return root / ("tests" if name == TEST else "src") / name / (name + ".csproj")


def package_edges(path):
    # Simulate the owner package branch only in a copy. Preserve the external SDK conditions.
    tree = ET.parse(path)
    existing = {p.get("Include") for p in tree.findall(".//PackageReference")}
    for group in tree.findall("ItemGroup"):
        for ref in list(group.findall("ProjectReference")):
            name = Path(ref.get("Include").replace("\\", "/")).stem
            if name.startswith(MEM):
                group.remove(ref)
                if name not in existing:
                    ET.SubElement(group, "PackageReference", Include=name)
    if path.stem == MEM + "AccessTelemetry.Contracts":
        tree.find(".//IsPackable").text = "true"
    tree.write(path)


def exercise(work, plan, implementation=False, signed=None):
    owner = work / "Hexalith.Memories"
    feed, cache, out = work / "feed", work / "cache", work / "outputs"
    feed.mkdir()
    builds = owner / "references/Hexalith.Builds"
    version = plan["version"]
    candidate = plan["memories"]
    if implementation:
        candidate = "a276183a4dcd3d92202ba6265d991620ff904448"
    export("../memories" if implementation else "references/Hexalith.Memories", candidate, owner, "Directory.Build.props", "Directory.Build.targets",
           "Directory.Packages.props", "global.json", "module", "deploy/dapr/components/conversation-llm.yaml", "tools/verify-access-telemetry-lifecycle.py",
           "tests/Directory.Build.props", "tests/Directory.Packages.props",
           *["src/" + row["id"] for row in plan["candidate"] if row["kind"] != "test"])
    catalog = builds / "Props/Directory.Packages.props"
    nuget = work / "NuGet.Config"
    config = ET.fromstring("""<configuration><packageSources><clear/></packageSources>
      <packageSourceMapping><packageSource key="candidate"><package pattern="Hexalith.Memories.*"/></packageSource>
      <packageSource key="offline"><package pattern="*"/></packageSource></packageSourceMapping></configuration>""")
    for key, source in [("candidate", feed), ("offline", CACHE)]:
        ET.SubElement(config.find("packageSources"), "add", key=key, value=str(source))
    ET.ElementTree(config).write(nuget)
    env = dict(PATH=os.environ["PATH"], HOME=str(work), TMPDIR=str(work), TEMP=str(work), TMP=str(work),
               DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1", DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1",
               NUGET_PACKAGES=str(cache), MSBUILDDISABLENODEREUSE="1", GIT_NO_LAZY_FETCH="1")

    def run(*cmd, cwd=owner, expected=0, **extra):
        result = subprocess.run(cmd, cwd=cwd, env={**env, **extra}, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, timeout=180)
        require(result.returncode == expected, f"{cmd[0]} {cmd[1]} exited {result.returncode}\n{result.stdout[-3000:]}")
        return result.stdout

    def build(path, *props, pack=False):
        print("Checking", path.stem, flush=True)
        args = [path, "-c", "Release", "--artifacts-path", out, "--disable-build-servers", "-m:1",
                "-p:GeneratePackageOnBuild=false", "-p:UseHexalithProjectReferences=false",
                "-p:CentralPackageTransitivePinningEnabled=true", f"-p:RestoreConfigFile={nuget}", *props]
        run("dotnet", "build", *args, cwd=path.parent)
        if pack:
            run("dotnet", "pack", *args, "--no-build", "--output", feed, cwd=path.parent)
        return out / "bin" / path.stem / "release" / (path.stem + ".dll")

    if implementation:
        source = ROOT.parent / "memories"
        for row in plan["candidate"]:
            path = Path(row["project"])
            if row["kind"] == "test":
                (owner / path.parent).mkdir()
                for file in (source / path.parent).glob("*.cs"):
                    shutil.copy(file, owner / path.parent)
            shutil.copy(source / path, owner / path)
        for path in ("src/Hexalith.Memories.Server/Program.cs", "src/Hexalith.Memories.Server/Ingestion/EmbeddingProviderDefaults.cs", "src/Hexalith.Memories.Server/Hosting/CandidateCaseFixture.cs"):
            shutil.copy(source / path, owner / path)
        shutil.copy(source / MANIFEST, owner / MANIFEST)
        require((source / ".config/dotnet-tools.json").read_bytes() == (ROOT / ".config/dotnet-tools.json").read_bytes(), "tool")
        declaration = json.loads((owner / MANIFEST).read_bytes())
        require(declaration["modules"][0]["tests"].pop() == plan["profile"], "package profile")
    else:
        # Append only the new entry. The two intentionally failing facts test native identity transport.
        entry = project(owner, TEST)
        entry.parent.mkdir(parents=True)
        entry.write_text("""<Project Sdk="Microsoft.NET.Sdk">
      <PropertyGroup><OutputType>Exe</OutputType><IsTestProject>true</IsTestProject>
        <UseMicrosoftTestingPlatformRunner>true</UseMicrosoftTestingPlatformRunner></PropertyGroup>
      <ItemGroup><PackageReference Include="xunit.v3"/><PackageReference Include="Hexalith.Memories.Contracts"/>
        <PackageReference Include="Hexalith.Memories.AccessTelemetry.Contracts"/></ItemGroup>
    </Project>""")
        entry.with_suffix(".cs").write_text("""namespace Hexalith.Memories.Platform.CandidateTests;
public sealed class IngestSearch
{
    [Fact] public void FindsAcceptedItem()
        {
        string nonce = new AccessTelemetry.Contracts.MonotonicRecordIdGenerator().NewId();
        var input = new Contracts.V1.IngestionInput {
            TenantId = "offline", CaseId = nonce, SourceUri = "file:///" + nonce + ".txt",
            SourceType = Contracts.V1.SourceType.File, ContentType = "text/plain", IngestedBy = "offline",
            IdempotencyToken = nonce, ContentBytes = System.Text.Encoding.UTF8.GetBytes(nonce) };
        Assert.Equal(nonce, input.IdempotencyToken);
        Assert.Fail("offline probe - no environment");
        }
    [Fact] public void RejectsAnonymousSearch() => Assert.Fail("offline probe - no environment");
}
""")
        declaration = json.loads((owner / MANIFEST).read_bytes())
        (owner / MANIFEST).write_bytes(suite(plan, declaration["modules"][0]))
        for row in plan["candidate"]:
            if row["kind"] != "test":
                package_edges(project(owner, row["id"]))
    # The disposable private catalog derives the missing leaf from the selected family version.
    if signed is not None:
        return signed(owner, resolve(work, owner, plan, fixture=True))
    tree = ET.parse(owner / "Directory.Packages.props")
    group = ET.SubElement(tree.getroot(), "ItemGroup")
    ET.SubElement(group, "PackageVersion", Include=MEM+"AccessTelemetry.Contracts", Version="$(HexalithMemoriesVersion)")
    tree.write(owner / "Directory.Packages.props")
    revision = resolve(work, owner, plan)
    cli = CACHE / "hexalith.builds.module.cli/6.25.0/tools/net11.0/any/Hexalith.Builds.Module.Cli.dll"
    require(run("dotnet", cli, "--version").strip() == "6.25.0+" + plan["builds"], "tool identity")
    run("dotnet", cli, "validate", "--manifest", MANIFEST)

    def helper(name, source, items="", output="Library", props=()):
        path = work / name / (name + ".csproj")
        path.parent.mkdir()
        path.write_text(f"""<Project Sdk="Microsoft.NET.Sdk">
          <PropertyGroup><TargetFramework>net11.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings>
          <OutputType>{output}</OutputType></PropertyGroup><ItemGroup>{items}</ItemGroup></Project>""")
        path.with_suffix(".cs").write_bytes((HERE / source).read_bytes())
        return build(path, *props)

    selector = helper("Selector", "Select.cs.txt",
                      f'<Reference Include="Hexalith.Builds.Tooling" HintPath="{cli.parent}/Hexalith.Builds.Tooling.dll"/>', "Exe")
    suites = declaration["modules"][0]["tests"] + [plan["profile"]]
    mapping = work / "aligned/source-mapping/mapping.json"
    selected = run("dotnet", selector, owner / MANIFEST, mapping, json.loads(mapping.read_bytes())["ContentHash"],
                   *[x["name"] for x in suites])
    require([json.loads(line) for line in selected.splitlines()] == [
        {key[0].upper() + key[1:]: value for key, value in x.items() if key not in {"reportFormat", "daprRuntimeVersion"}}
        for x in suites], "suite selection")
    print("Both profiles selectable. Ordinary package closure rejected the proposed declaration.")

    lock = json.loads((ROOT / "eng/owner-packages.lock.json").read_bytes())
    packages = index(lock["packages"])
    bodies, outputs = {}, {}
    released = index(plan["released"])
    for row in plan["candidate"]:
        name = row["id"]
        path = project(owner, name)
        run("git", "ls-files", "--error-unmatch", str(path.relative_to(owner)))
        pack = row["kind"] in {"contracts", "server", "extension"}
        body = build(path, f"-p:Hexalith1BuildPackageProps={catalog}", f"-p:HexalithCandidatePackages={implementation}", "-p:HexalithUsePublishedSdkForHostedTests=true",
                     f"-p:Version={version}", f"-p:PackageVersion={version}", f"-p:RepositoryCommit={revision}",
                     "-p:RepositoryUrl=https://github.com/Hexalith/Hexalith.Memories", pack=pack)
        outputs[name] = body
        bodies[name] = digest(body.read_bytes())
        assets = json.loads((out / "obj" / name / "project.assets.json").read_bytes())
        libraries = assets["libraries"]
        require(not any(lib["type"] == "project" for lib in libraries.values()), name + " project edge")
        for identity, library in libraries.items():
            dep, resolved = identity.split("/")
            if not dep.startswith("Hexalith."):
                continue
            require(dep in released or (dep in bodies and dep in packages), name + " unplanned " + dep)
            version_pin = released.get(dep) or packages[dep]
            require(library["type"] == "package" and resolved == version_pin["version"], name + " pin " + dep)
            archive = cache / library["path"] / (identity.replace("/", ".").lower() + ".nupkg")
            expected = version_pin["archiveSha512"] if dep in released else version_pin["contentHash"]
            require(base64.b64encode(hashlib.sha512(archive.read_bytes()).digest()).decode() == expected,
                    name + " archive " + dep)
        for dep in row["packages"]:
            require(dep + "/" + packages[dep]["version"] in libraries, name + " boundary " + dep)
        if pack:
            archive = feed / f"{name}.{version}.nupkg"
            with zipfile.ZipFile(archive) as z:
                metadata = ET.fromstring(z.read(name + ".nuspec")).find("{*}metadata")
                require(metadata.find("{*}repository").get("commit") == revision
                        and metadata.find("{*}repository").get("url") == "https://github.com/Hexalith/Hexalith.Memories"
                        and metadata.findtext("{*}id") == name and metadata.findtext("{*}version") == version,
                        name + " provenance")
                require(z.read("lib/net11.0/" + name + ".dll") == body.read_bytes(), name + " member")
            packages[name] = dict(id=name, version=version, contentHash=base64.b64encode(
                hashlib.sha512(archive.read_bytes()).digest()).decode())
    require(not run("git", "status", "--porcelain", "--ignored=matching"), "candidate inputs changed")

    if implementation:
        from isolation import verify
        verify(work, feed, version, packages[MEM + "Contracts"]["contentHash"])

    if implementation:
        print("Release entries", revision, json.dumps(bodies, sort_keys=True), flush=True)
        print("Private archives", json.dumps({key: packages[key]["contentHash"] for key in bodies if key in packages
              and (feed / f"{key}.{version}.nupkg").exists()}, sort_keys=True), flush=True)
    hook = helper("Observe", "Observe.cs.txt")

    def observed(key, dll, *args, expected=0):
        log = work / (dll.stem + ".log")
        text = run("dotnet", dll, *args, expected=expected, DOTNET_STARTUP_HOOKS=str(hook), OFFLINE_LOG=str(log))
        seen = unique(line.split() for line in log.read_text().splitlines())
        required = {r["id"] for r in plan["candidate"] if key in r["loads"]}
        # GatewayProbe exercises registration only. It never counts as a live seed process.
        tools = {r["id"] for r in plan["tools"] if key in r["loads"] and key != "gateway"}
        expected = {name for name, row in released.items() if key in row["loads"]}
        if key == "gateway":
            expected -= {"Hexalith.EventStore." + suffix for suffix in ("Admin.Abstractions", "Client", "Gateway")}
            expected.remove("Hexalith.Commons.UniqueIds")
        hashes = {name: bodies[name] for name in required}
        hashes.update({name: released[name]["assemblySha256"] for name in expected})
        hashes.update({name: digest((dll.parent / (name + ".dll")).read_bytes()) for name in tools})
        # A refused handoff can stop before the first DTO is used. Measure only what ran.
        if key == "suite" and implementation:
            required = {TEST} | (required & seen.keys())
            hashes = {name: value for name, value in hashes.items() if name in required or name in seen}
        compare(hashes, seen, key + " load")
        if implementation:
            print("Measured", key, json.dumps(seen, sort_keys=True), flush=True)
        print(dll.stem, "observed", *sorted(required), flush=True)
        return text

    result = work / "report"
    test_dll = outputs[TEST]
    observed("suite", test_dll, "--results-directory", result, "--report-xunit-trx", "--report-xunit-trx-filename",
             "native.trx", expected=2)
    if implementation:
        report = ET.parse(result / "native.trx")
        require(sorted(r.get("testName") for r in report.findall("./{*}Results/{*}UnitTestResult") if r.get("outcome") == "Failed" and
                       "Invalid private candidate handoff" in r.findtext("{*}Output/{*}ErrorInfo/{*}Message")) == plan["requiredTestIds"], "missing descriptor refusal")
    else:
        check_report(ET.parse(result / "native.trx"), plan["requiredTestIds"], test_dll)

    # Build the actual mapped tool and inspect the real discovery process.
    client = work / "client"
    export(CLIENT_OBJECTS, plan["client"], client, "src", "README.md", "global.json")
    (client / "Directory.Build.props").write_text("""<Project><PropertyGroup><TargetFramework>net11.0</TargetFramework>
      <ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable></PropertyGroup></Project>""")
    core = project(client, CLIENT + ".Core")
    tool = project(client, CLIENT)
    if implementation:
        for path in (core, tool, tool.parent / "Build/CandidateContracts.props"):
            shutil.copy(ROOT.parent / "mcpcli" / path.relative_to(client), path)
    else:
        core.write_text(core.read_text().replace('<ProjectReference Include="../Hexalith.McpCli.Abstractions/Hexalith.McpCli.Abstractions.csproj"',
                                                 '<PackageReference Include="Hexalith.McpCli.Abstractions"'))
        tool = project(client, CLIENT)
        tree = ET.parse(tool)
        for suffix in ["Contracts", "AccessTelemetry.Contracts"]:
            ET.SubElement(ET.SubElement(tree.getroot(), "ItemGroup"), "PackageReference", Include=MEM+suffix, HexalithContracts="true")
        tree.write(tool)
    projection = client / "Directory.Packages.props"
    projection.write_text(f"""<Project><Import Project="{catalog}"/><ItemGroup>
        <PackageVersion Include="{MEM}AccessTelemetry.Contracts" Version="{version}"/>
        </ItemGroup></Project>""")
    shared = [f"-p:DirectoryPackagesPropsPath={projection}", "-p:ManagePackageVersionsCentrally=true"]
    client_props = ["-p:HexalithCandidatePackages=true", ] if implementation else []
    if implementation:
        env["HexalithCandidateContracts"] = f"{MEM}Contracts;{MEM}AccessTelemetry.Contracts"
    dll = build(tool, *shared, *client_props)
    output = observed("client", dll, "modules", "--strict")
    require("memories" not in output.lower(), "generic discovery")
    if implementation:
        # Keep the private tool and ABI identical, but omit both discovery entries in this copy.
        props = tool.parent / "Build/CandidateContracts.props"
        tree = ET.parse(props)
        for group in tree.findall("ItemGroup"):
            for reference in group.findall("PackageReference[@HexalithContracts='true']"):
                group.remove(reference)
        tree.write(props)
        (work / (dll.stem + ".log")).unlink()
        rebuilt = build(tool, *shared, *client_props)
        try:
            observed("client", rebuilt, "modules", "--strict")
        except ValueError as failure:
            require(str(failure) == "client load " + MEM + "AccessTelemetry.Contracts", str(failure))
            print("Successful discovery with missing Contracts rejected by ID.", flush=True)
        else:
            raise ValueError("unexpected client eligibility")
    reader = work / "reader"
    export(".", plan["ownerDirect"]["Platform"], reader, "src/" + READER)
    path = project(reader, READER)
    tree = ET.parse(path)
    owners = [dict(assembly=MEM+"EventStore", adapterAssembly=MEM+"EventStoreExtensions", appId="memories-domain-service"),
              dict(assembly="Hexalith.Tenants.Contracts", adapterAssembly="Hexalith.Tenants.Server", appId="tenants")]
    for pair in owners:
        for key in ["assembly", "adapterAssembly"]:
            ET.SubElement(ET.SubElement(tree.getroot(), "ItemGroup"), "PackageReference", Include=pair[key])
    tree.write(path)
    (reader / "Directory.Build.props").write_bytes((client / "Directory.Build.props").read_bytes())
    dll = build(path, *shared)
    private = work / "private-lock.json"
    private.write_text(json.dumps(dict(schemaVersion=1, packages=list(packages.values()))))
    request = work / "request.json"
    request.write_text(json.dumps(dict(generation=1, instanceId="offline-catalog", gatewayAppId="eventstore",
                                       ownerPackageLock=str(private), packageFolders=[str(cache)], owners=owners,
                                       outputDirectory=str(work), mode="package")))
    observed("reader", dll, request)
    gateway = helper("GatewayProbe", "Gateway.cs.txt",
                     '<FrameworkReference Include="Microsoft.AspNetCore.App"/>'
                     '<PackageReference Include="Hexalith.EventStore.Gateway"/>', "Exe", shared)
    observed("gateway", gateway, work / "receipt.json")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=os.environ["TMPDIR"]) as scratch:
        design = read_plan()
        parser = argparse.ArgumentParser()
        parser.add_argument("--implementation", action="store_true")
        current = parser.parse_args().implementation
        if not current:
            select(design)
        exercise(Path(scratch), design, current)
