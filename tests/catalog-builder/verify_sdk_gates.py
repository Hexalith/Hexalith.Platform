#!/usr/bin/env python3
"""Evaluate the real host, reader and extension projects' SDK version-range gates without restoring or building."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import tempfile
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[2]
CATALOG = "HEXALITH_PLATFORM_CATALOG_SDK"
V2 = "HEXALITH_PLATFORM_V2_CATALOG"
SOURCE = "HEXALITH_PLATFORM_SOURCE_CATALOG"
TECHNICAL = "HEXALITH_PLATFORM_TECHNICAL_CATALOG_SDK"
SCOPED = "HEXALITH_SCOPED_CONSUMER_BINDING"
EXTENSION = "HEXALITH_PLATFORM_EXTENSION_SDK"
CANONICAL = "HEXALITH_PLATFORM_CANONICAL_SCOPES"
FLAGS = {CATALOG, V2, SOURCE, TECHNICAL, SCOPED, EXTENSION, CANONICAL}
LEGACY = ["3.130.0", "3.130.1", "3.130.2"]
ALIASES = [alias for version in LEGACY for alias in
           [version + ".0", version + "+metadata", version + ".0+build.1"]]
VERSIONS = ["3.129.0", *LEGACY, "3.132.1", "3.132.2", "3.133.0", "4.0.0", "4.0.2", "4.0.3", "4.0.4", "4.1.0", "4.2.0", *ALIASES,
            "3.128.4", "3.131.0", "3.132.0", "4.0.1", "4.0.5",
            "4.0.2-preview.1", "4.0.2+metadata", "4.0.2.0", "4.0.2.1",
            "4.0.3-preview.1", "4.0.3+metadata", "4.0.3.0", "4.0.3.1",
            "4.1.1", "4.1.0-preview.1", "4.1.0+metadata", "4.1.0.0", "4.1.0.1",
            "4.2.0-preview.1", "4.2.0+metadata", "4.2.0.0", "4.2.0.1", "4.2.1", "4.3.0",
            "04.2.0", "4.02.0", "4.2.00", "v4.2.0",
            "4.0.4-preview.1", "4.0.4+metadata", "4.0.4.0", "4.0.4.1",
            "3.132.1-preview.1", "3.132.1+metadata", "3.132.1.0", "3.132.1.1",
            "3.133.0-preview.1", "3.133.0+metadata", "3.133.0.0",
            "03.132.1", "3.132.01", "v3.132.1", "5.2.0", "5.4.0", "invalid-version"]
PROJECTS = {
    "host": "src/Hexalith.Platform.EventStoreHost/Hexalith.Platform.EventStoreHost.csproj",
    "composition": "src/Hexalith.Platform.Composition/Hexalith.Platform.Composition.csproj",
    "tests": "tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj",
    "tool": "src/Hexalith.Platform.CatalogBuilder/Hexalith.Platform.CatalogBuilder.csproj",
    "extension": "tests/fixtures/Hexalith.Platform.TestExtension/Hexalith.Platform.TestExtension.csproj",
}


# Each package-mode capability is a version-range rule: the first SDK that ships the API and every later one.
FLOORS = {CATALOG: "3.129.0", V2: "3.130.0", SCOPED: "3.130.0", TECHNICAL: "3.132.1", CANONICAL: "4.0.0", EXTENSION: "4.2.0"}
RANGED = {"host": {CATALOG, TECHNICAL, EXTENSION}, "composition": {CATALOG, V2, CANONICAL, EXTENSION},
          "tests": {CATALOG, V2, CANONICAL, EXTENSION}, "tool": {SCOPED}}


def parsed(version):
    """MSBuild's version-function reading: optional leading v, one to four numeric parts, any -/+ suffix ignored."""
    text = version[1:] if version.startswith(("v", "V")) else version
    parts = re.split(r"[-+]", text, maxsplit=1)[0].split(".")
    if not 1 <= len(parts) <= 4 or not all(part.isascii() and part.isdigit() for part in parts):
        return None
    return tuple(int(part) for part in parts) + (0,) * (4 - len(parts))


def expected_flags(project, version, source, *, catalog_sdk=None):
    """The expected constants, or None when MSBuild must refuse the version expression (MSB4184)."""
    if source:
        # The tool's source binding deliberately retains its prior unqualified path.
        return {"host": {SOURCE, TECHNICAL, CATALOG, EXTENSION},
                "composition": {SOURCE, CATALOG, V2, EXTENSION, CANONICAL},
                "tests": {SOURCE, CATALOG, V2, EXTENSION, CANONICAL},
                "tool": set(), "extension": {EXTENSION}}[project]
    if project == "extension":
        return {EXTENSION} if version in ("4.2.0", catalog_sdk) else set()
    value = parsed(version)
    if value is None:
        return None
    return {flag for flag in RANGED[project] if value >= parsed(FLOORS[flag])}


def verify(evidence, builds_root=None):
    report = {"status": "running", "runtimeAcceptance": False, "cases": [],
              "scope": "Real full-project MSBuild evaluation only; no restore, build or runtime acceptance."}
    evidence.parent.mkdir(parents=True, exist_ok=True)
    if evidence.exists():
        raise ValueError("Choose a fresh evidence file.")
    catalog_root = builds_root or ROOT / "references/Hexalith.Builds"
    catalog_path = (catalog_root / "Props/Directory.Packages.props").resolve(strict=True)

    def checkpoint():
        temporary = evidence.with_name(evidence.name + ".tmp")
        temporary.write_text(json.dumps(report, indent=2) + "\n")
        temporary.replace(evidence)

    def interrupted(signum, _frame):
        raise SystemExit(128 + signum)

    previous_handlers = {signum: signal.signal(signum, interrupted) for signum in [signal.SIGINT, signal.SIGTERM]}
    msbuild_env = {**os.environ, "DOTNET_CLI_USE_MSBUILD_SERVER": "0", "DOTNET_NOLOGO": "1", "DOTNET_CLI_TELEMETRY_OPTOUT": "1"}
    workers = min(8, max(2, os.cpu_count() or 4))

    def probe_project(item):
        project, relative = item
        with tempfile.TemporaryDirectory(prefix="platform-sdk-catalog-") as directory:
            probe = Path(directory) / (Path(relative).stem + ".proj")
            document = ET.Element("Project")
            ET.SubElement(document, "Import", Project=str(catalog_path))
            ET.ElementTree(document).write(probe, encoding="unicode")
            probe_command = ["dotnet", "msbuild", str(probe), "-nologo",
                             "-getProperty:HexalithEventStoreVersion,HexalithCatalogEventStoreVersion"]
            result = subprocess.run(probe_command, cwd=ROOT, env=msbuild_env, text=True, capture_output=True,
                                    check=True, timeout=60)
            properties = json.loads(result.stdout)["Properties"]
            catalog_default = properties["HexalithEventStoreVersion"]
            catalog_sdk = properties["HexalithCatalogEventStoreVersion"]
            if not catalog_default:
                raise ValueError("The selected Builds catalog has no default EventStore version.")
            return project, {
                "version": catalog_default, "catalogSdk": catalog_sdk, "command": probe_command,
                "probe": ET.tostring(document, encoding="unicode"), "exitCode": result.returncode}

    def run_case(spec):
        relative, version, source, command, expected_version, expected = spec
        case = {"project": relative, "version": version, "source": source,
                "catalogDefault": version is None, "status": "pending", "command": command,
                "expectedVersion": expected_version,
                "expected": "MSB4184" if expected is None else sorted(expected)}
        try:
            result = subprocess.run(command, cwd=ROOT, env=msbuild_env, text=True, capture_output=True, check=False, timeout=60)
        except subprocess.TimeoutExpired as error:
            def decoded(value):
                return value.decode(errors="replace") if isinstance(value, bytes) else value or ""
            case.update(status="timed-out", stdout=decoded(error.stdout), stderr=decoded(error.stderr),
                        timeoutSeconds=error.timeout, exitCode=None)
            return case, error
        case.update(status="completed", exitCode=result.returncode, stdout=result.stdout, stderr=result.stderr)
        if expected is None:
            # An unparseable version must stop evaluation, never select a capability.
            if not result.returncode or "MSB4184" not in result.stdout + result.stderr:
                return case, AssertionError(f"{relative}: {version}: expected MSB4184, exit {result.returncode}")
            case["status"] = "passed"
            return case, None
        if result.returncode:
            return case, AssertionError(f"{relative}: {version}, source={source}: exit {result.returncode}")
        properties = json.loads(result.stdout)["Properties"]
        actual = FLAGS.intersection(properties["DefineConstants"].split(";"))
        case.update(actual=sorted(actual), actualVersion=properties["HexalithEventStoreVersion"])
        if actual != expected or case["actualVersion"] != expected_version:
            return case, AssertionError(f"{relative}: {version}, source={source}: {sorted(actual)} != {sorted(expected)}")
        case["status"] = "passed"
        return case, None

    try:
        checkpoint()
        # Evaluate the catalog independently for each exact consumer name. The first
        # declaration can be a conditional compatibility view rather than its default.
        with ThreadPoolExecutor(max_workers=min(workers, len(PROJECTS))) as pool:
            probed = list(pool.map(probe_project, PROJECTS.items()))
        report["catalogDefaults"] = dict(probed)
        checkpoint()

        specs = []
        for project, relative in PROJECTS.items():
            catalog_default = report["catalogDefaults"][project]["version"]
            catalog_sdk = report["catalogDefaults"][project]["catalogSdk"]
            # Both valid and invalid package inputs must retain explicit source-mode semantics.
            cases = [(version, False) for version in VERSIONS] + [("3.132.1", True), ("3.132.2", True), (None, False)]
            for version, source in cases:
                command = ["dotnet", "msbuild", str(ROOT / relative), "-nologo",
                           "-p:Configuration=Release", f"-p:UseHexalithProjectReferences={str(source).lower()}",
                           "-getProperty:DefineConstants,HexalithEventStoreVersion"]
                if version is not None:
                    # Literal cases isolate the gates and require no nested source dependencies.
                    command.extend([f"-p:HexalithEventStoreVersion={version}", "-p:ImportDirectoryPackagesProps=false"])
                if builds_root is not None:
                    command.append(f"-p:HexalithBuildsRoot={builds_root}")
                expected_version = version or catalog_default
                expected = expected_flags(project, expected_version, source, catalog_sdk=catalog_sdk if version is None else None)
                specs.append((relative, version, source, command, expected_version, expected))

        with ThreadPoolExecutor(max_workers=workers) as pool:
            outcomes = list(pool.map(run_case, specs))

        first_error = None
        for case, error in outcomes:
            report["cases"].append(case)
            if error is not None and first_error is None:
                first_error = error
        if first_error is not None:
            raise first_error
        report.update(status="passed", count=len(report["cases"]))
    except BaseException as error:
        if report["cases"] and report["cases"][-1]["status"] == "pending":
            report["cases"][-1]["status"] = "interrupted"
        report.update(status="failed", error=f"{type(error).__name__}: {error}")
        raise
    finally:
        checkpoint()
        for signum, previous in previous_handlers.items():
            signal.signal(signum, previous)
    print(f"Passed {report['count']} SDK gate evaluations; no runtime acceptance.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--builds-root", type=Path, help="Existing shared catalog checkout; defaults to normal project resolution.")
    args = parser.parse_args()
    verify(args.evidence.resolve(), args.builds_root.resolve() if args.builds_root else None)


if __name__ == "__main__":
    main()
