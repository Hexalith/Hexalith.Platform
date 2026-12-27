#!/usr/bin/env python3
"""Verify Works Story 6.1 Registry routing, policy, and live Dapr + Redis qualification.

Official mode requires GitHub-hosted Linux X64 CI, a stable EventStore v7.2.0+ producer tag
bound to the exact commit, nuget.org provenance on EVERY restored Hexalith.EventStore.* package,
and a qualified Platform Dapr runtime.

Local development runs may pass ``--development-feed`` to test an unpublished candidate feed;
those runs are always marked ``officialRelease: false`` and ``development-feed-non-qualifying``.
"""

from __future__ import annotations

import argparse
import base64
import secrets
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

ENG_DIR = Path(__file__).resolve().parent
if str(ENG_DIR) not in sys.path:
    sys.path.insert(0, str(ENG_DIR))

import works_registry_evidence as evidence
import verify_works_producer
import works_toolchain

ROOT = ENG_DIR.parent
OFFICIAL_NUGET_SOURCE = "https://api.nuget.org/v3/index.json"
OFFICIAL_REPOSITORY_URL = "https://github.com/Hexalith/Hexalith.EventStore"
MIN_OFFICIAL_EVENTSTORE_VERSION = (7, 2, 0)
STABLE_SEMVER_RE = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
COMMIT_SHA_RE = re.compile(r"^[0-9a-f]{40}$")
REQUIRED_LIVE_TEST_COUNT = 5
FIXTURE_CLASS = "Hexalith.Platform.Works.Tests.WorksRegistryLiveQualificationTests"
FIXTURE_METHODS = {
    "GH88_01_RegistryCommandPersistsPublishesAndDeliversToDeclarativeWorkTreeSubscriberAsync",
    "GH88_02_AuthorizedChildCreateCommitsOnceReplaysAfterAttachAndEnforcesGuardsAsync",
    "GH88_03_WrongWorkloadPurposeOrTenantIsDeniedWithZeroMutationAsync",
    "GH88_04_EqualChildIdsAcrossTenantsStayIsolatedAsync",
    "GH88_05_DepthAndQuotaGuardsRefuseBeforeEdgeReservedAsync",
}
CORE_EVENTSTORE_PACKAGES = frozenset(
    {
        "Hexalith.EventStore.Contracts",
        "Hexalith.EventStore.Client",
        "Hexalith.EventStore.DomainService",
        "Hexalith.EventStore.ServiceDefaults",
        "Hexalith.EventStore.Aspire",
        "Hexalith.EventStore.Server",
        "Hexalith.EventStore.Gateway",
    }
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_stable_version(version: str) -> tuple[int, int, int]:
    match = STABLE_SEMVER_RE.fullmatch(version or "")
    if not match:
        raise ValueError(
            f"Official qualification requires an exact stable EventStore version >= 7.2.0; got {version!r}."
        )
    parsed = (int(match.group(1)), int(match.group(2)), int(match.group(3)))
    if parsed < MIN_OFFICIAL_EVENTSTORE_VERSION:
        raise ValueError(
            f"Official qualification requires EventStore >= 7.2.0; got {version!r}."
        )
    return parsed


def validate_commit_sha(commit: str) -> str:
    if not COMMIT_SHA_RE.fullmatch(commit or ""):
        raise ValueError(f"EventStore commit must be a 40-character lowercase hex SHA; got {commit!r}.")
    return commit


def require_github_hosted_ci(environ: dict[str, str] | None = None) -> dict[str, str]:
    """Enforce official hosted CI runner provenance and return CI metadata for ledger.json."""
    env = os.environ if environ is None else environ
    required = {
        "GITHUB_ACTIONS": "true",
        "CI": "true",
        "RUNNER_ENVIRONMENT": "github-hosted",
        "RUNNER_OS": "Linux",
        "RUNNER_ARCH": "X64",
    }
    mismatches = [
        f"{key}={env.get(key)!r} (expected {expected!r})"
        for key, expected in required.items()
        if env.get(key) != expected
    ]
    if mismatches:
        raise ValueError(
            "Official Works Registry qualification requires a GitHub-hosted Linux X64 CI runner: "
            + ", ".join(mismatches)
        )

    non_empty_keys = (
        "GITHUB_REPOSITORY",
        "GITHUB_RUN_ID",
        "GITHUB_RUN_ATTEMPT",
        "GITHUB_SHA",
        "GITHUB_WORKFLOW",
        "GITHUB_JOB",
        "GITHUB_REF",
    )
    missing_fields = [key for key in non_empty_keys if not (env.get(key) or "").strip()]
    if missing_fields:
        raise ValueError(
            "Official Works Registry qualification requires non-empty GitHub CI identity fields: "
            + ", ".join(missing_fields)
        )

    github_sha = env["GITHUB_SHA"].strip()
    if not COMMIT_SHA_RE.fullmatch(github_sha):
        raise ValueError(
            f"Official Works Registry qualification requires a 40-character lowercase hex GITHUB_SHA; got {github_sha!r}."
        )

    repository = env["GITHUB_REPOSITORY"].strip()
    run_id = env["GITHUB_RUN_ID"].strip()
    run_attempt = env["GITHUB_RUN_ATTEMPT"].strip()
    server_url = env.get("GITHUB_SERVER_URL", "https://github.com").rstrip("/")
    if (repository != "Hexalith/Hexalith.Platform" or server_url != "https://github.com"
            or env["GITHUB_JOB"] != "works-registry-qualification"
            or not all(re.fullmatch(r"[1-9][0-9]*", item) for item in (run_id, run_attempt))):
        raise ValueError("Unexpected Registry repository, job, run or attempt.")
    run_url = f"{server_url}/{repository}/actions/runs/{run_id}"

    return {
        "githubActions": env["GITHUB_ACTIONS"],
        "ci": env["CI"],
        "runnerEnvironment": env["RUNNER_ENVIRONMENT"],
        "runnerOs": env["RUNNER_OS"],
        "runnerArch": env["RUNNER_ARCH"],
        "runnerName": env.get("RUNNER_NAME", ""),
        "githubRepository": repository,
        "githubSha": github_sha,
        "githubRef": env["GITHUB_REF"].strip(),
        "githubWorkflow": env["GITHUB_WORKFLOW"].strip(),
        "githubJob": env["GITHUB_JOB"],
        "githubRunId": run_id,
        "githubRunAttempt": run_attempt,
        "runUrl": run_url,
    }


def require_clean_official_platform_checkout(root: Path, expected_sha: str) -> str:
    """Require a clean Platform checkout whose HEAD matches GITHUB_SHA in official mode."""
    root = Path(root).resolve()
    head_sha = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    if head_sha != expected_sha:
        raise ValueError(
            f"Official Works Registry qualification requires HEAD ({head_sha}) to match GITHUB_SHA ({expected_sha})."
        )
    dirty = subprocess.check_output(
        ["git", "-C", str(root), "status", "--porcelain", "--untracked-files=all"],
        text=True,
    )
    if dirty.strip():
        raise ValueError(
            "Official Works Registry qualification requires a clean Platform working tree (no modified or untracked files)."
        )
    return head_sha


def _is_stripped_catalog_override(key: str) -> bool:
    lowered = key.lower()
    return (lowered.startswith("hexalith") and lowered.endswith("version")) or lowered.startswith("hexalithredisimage")


def pinned_builds_environment(root: Path, base_environ: dict[str, str] | None = None) -> dict[str, str]:
    """Pin HexalithBuildsRoot strictly to <root>/references/Hexalith.Builds and strip ambient catalog overrides."""
    builds_root = (Path(root).resolve() / "references/Hexalith.Builds").resolve()
    if not (builds_root / "Props/Directory.Packages.props").is_file():
        raise FileNotFoundError(
            f"Pinned Builds catalog is missing under {builds_root / 'Props/Directory.Packages.props'}."
        )
    source_env = os.environ if base_environ is None else base_environ
    env = {key: value for key, value in source_env.items() if not _is_stripped_catalog_override(key)}
    env["HexalithBuildsRoot"] = str(builds_root)
    return env


def _normalize_repo_url(url: str) -> str:
    cleaned = (url or "").strip().rstrip("/")
    if cleaned.endswith(".git"):
        cleaned = cleaned[:-4]
    return cleaned


def discover_restored_eventstore_packages(assets_path: Path) -> dict[str, str]:
    """Discover every restored Hexalith.EventStore.* package from project.assets.json."""
    if not assets_path.is_file():
        raise FileNotFoundError(f"Restore assets file not found: {assets_path}")
    data = json.loads(assets_path.read_text(encoding="utf-8"))
    libraries = data.get("libraries")
    if not isinstance(libraries, dict) or not libraries:
        raise ValueError(f"Restore assets file contains no libraries: {assets_path}")

    discovered: dict[str, str] = {}
    for key, info in libraries.items():
        if not isinstance(info, dict) or info.get("type") != "package":
            continue
        if "/" not in key:
            continue
        pkg_id, pkg_version = key.split("/", 1)
        if pkg_id.lower().startswith("hexalith.eventstore."):
            if pkg_id in discovered and discovered[pkg_id] != pkg_version:
                raise ValueError(
                    f"Conflicting restored versions for {pkg_id}: {discovered[pkg_id]} vs {pkg_version}"
                )
            discovered[pkg_id] = pkg_version

    if not discovered:
        raise ValueError(f"No Hexalith.EventStore.* packages were discovered in {assets_path}")
    return dict(sorted(discovered.items()))


def verify_restored_official_packages(
    assets_path: Path,
    packages_cache: Path,
    expected_version: str,
    expected_commit: str,
    official: bool,
    development_feed: Path | None = None,
) -> list[dict[str, str]]:
    """Verify every restored Hexalith.EventStore.* package in project.assets.json and packages_cache."""
    discovered = discover_restored_eventstore_packages(assets_path)
    missing_core = sorted(CORE_EVENTSTORE_PACKAGES - set(discovered))
    if missing_core:
        raise ValueError(
            "Restored package graph is missing required core EventStore packages: "
            + ", ".join(missing_core)
        )

    expected_source = OFFICIAL_NUGET_SOURCE if official else str(development_feed.resolve()) if development_feed else ""
    verified: list[dict[str, str]] = []

    for pkg_id, restored_version in discovered.items():
        if restored_version != expected_version:
            raise ValueError(
                f"Restored package {pkg_id} has version {restored_version!r}; expected {expected_version!r}."
            )

        pkg_dir = packages_cache / pkg_id.lower() / restored_version.lower()
        nupkg_path = pkg_dir / f"{pkg_id.lower()}.{restored_version.lower()}.nupkg"
        metadata_path = pkg_dir / ".nupkg.metadata"

        if not nupkg_path.is_file():
            raise FileNotFoundError(f"Restored package archive missing from isolated cache: {nupkg_path}")
        if not metadata_path.is_file():
            raise FileNotFoundError(f"Restored package metadata missing from isolated cache: {metadata_path}")

        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        source = str(metadata.get("source", "")).strip()
        if official:
            if source != OFFICIAL_NUGET_SOURCE:
                raise ValueError(
                    f"Package {pkg_id} {restored_version} was restored from {source!r}; "
                    f"official mode requires {OFFICIAL_NUGET_SOURCE!r}."
                )
        else:
            if development_feed is not None:
                resolved_source = Path(source).resolve() if source and not source.startswith("http") else None
                if resolved_source != development_feed.resolve():
                    raise ValueError(
                        f"Development-feed package {pkg_id} {restored_version} was restored from {source!r}; "
                        f"expected {str(development_feed.resolve())!r}."
                    )

        with zipfile.ZipFile(nupkg_path, "r") as archive:
            nuspec_names = [name for name in archive.namelist() if name.endswith(".nuspec")]
            if len(nuspec_names) != 1:
                raise ValueError(f"Package {nupkg_path} must contain exactly one .nuspec; found {len(nuspec_names)}.")
            nuspec_root = ET.fromstring(archive.read(nuspec_names[0]))

        repo_elem = next((elem for elem in nuspec_root.iter() if elem.tag.endswith("repository")), None)
        if repo_elem is None:
            raise ValueError(f"Package {pkg_id} {restored_version} has no <repository> element in .nuspec.")
        repo_url = _normalize_repo_url(repo_elem.attrib.get("url", ""))
        repo_commit = (repo_elem.attrib.get("commit") or "").strip()

        if repo_url != OFFICIAL_REPOSITORY_URL:
            raise ValueError(
                f"Package {pkg_id} {restored_version} declares repository {repo_url!r}; "
                f"expected {OFFICIAL_REPOSITORY_URL!r}."
            )
        if repo_commit != expected_commit:
            raise ValueError(
                f"Package {pkg_id} {restored_version} declares commit {repo_commit!r}; "
                f"expected {expected_commit!r}."
            )

        verified.append(
            {
                "id": pkg_id,
                "version": restored_version,
                "source": source,
                "repositoryUrl": repo_url,
                "repositoryCommit": repo_commit,
                "nupkgSha256": sha256_file(nupkg_path),
            }
        )

    return verified


def _parse_yaml_metadata_pairs(yaml_text: str) -> dict[str, str]:
    """Parse Dapr Component spec.metadata name/value pairs deterministically without external YAML libs."""
    pairs: dict[str, str] = {}
    current_name: str | None = None
    for raw_line in yaml_text.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue
        name_match = re.match(r'^-\s*name:\s*["\']?([^"\']+)["\']?$', line)
        if name_match:
            current_name = name_match.group(1).strip()
            continue
        value_match = re.match(r'^value:\s*"([^"]*)"$', line) or re.match(r"^value:\s*'([^']*)'$", line) or re.match(
            r"^value:\s*(.*)$", line
        )
        if value_match and current_name is not None:
            pairs[current_name] = value_match.group(1).strip()
            current_name = None
    return pairs


def _parse_yaml_scopes(yaml_text: str) -> list[str]:
    scopes: list[str] = []
    in_scopes = False
    for raw_line in yaml_text.splitlines():
        stripped = raw_line.split("#", 1)[0].rstrip()
        if not stripped.strip():
            continue
        if re.match(r"^scopes:\s*$", stripped):
            in_scopes = True
            continue
        if in_scopes:
            if not raw_line.startswith((" ", "\t")):
                break
            item_match = re.match(r"^\s*-\s*([^\s]+)\s*$", stripped)
            if item_match:
                scopes.append(item_match.group(1).strip("\"'"))
    return scopes


def _parse_subscription_summary(path: Path, root: Path) -> dict[str, object]:
    """Parse one declarative Dapr Subscription YAML relative to caller root."""
    text = path.read_text(encoding="utf-8")

    def extract(pattern: str, field: str) -> str:
        match = re.search(pattern, text, re.MULTILINE)
        if not match:
            raise ValueError(f"Subscription {path} is missing required field {field}.")
        return match.group(1).strip().strip("\"'")

    return {
        "file": path.relative_to(root).as_posix(),
        "name": extract(r"^\s*name:\s*(.+)$", "metadata.name"),
        "pubsubname": extract(r"^\s*pubsubname:\s*(.+)$", "spec.pubsubname"),
        "topic": extract(r"^\s*topic:\s*(.+)$", "spec.topic"),
        "route": extract(r"^\s*default:\s*(.+)$", "spec.routes.default"),
        "deadLetterTopic": extract(r"^\s*deadLetterTopic:\s*(.+)$", "spec.deadLetterTopic"),
        "scopes": _parse_yaml_scopes(text),
    }


def _parse_access_control_summary(path: Path, root: Path) -> dict[str, object]:
    text = path.read_text(encoding="utf-8")
    mtls_match = re.search(r"mtls:\s*\n\s*enabled:\s*(true|false)", text)
    default_action_match = re.search(r"accessControl:\s*\n\s*defaultAction:\s*(\w+)", text)
    trust_domain_match = re.search(r'accessControl:[\s\S]*?trustDomain:\s*"([^"]+)"', text)

    callers: dict[str, list[dict[str, object]]] = {}
    current_app: str | None = None
    current_op: dict[str, object] | None = None

    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        app_match = re.match(r"^\s*-\s*appId:\s*([^\s]+)\s*$", line)
        if app_match:
            current_app = app_match.group(1).strip("\"'")
            callers[current_app] = []
            current_op = None
            continue
        if current_app is None:
            continue
        op_match = re.match(r"^\s*-\s*name:\s*([^\s]+)\s*$", line)
        if op_match:
            current_op = {"name": op_match.group(1).strip("\"'"), "httpVerb": [], "action": ""}
            callers[current_app].append(current_op)
            continue
        if current_op is not None:
            verb_match = re.match(r"^\s*httpVerb:\s*\[([^\]]+)\]\s*$", line)
            if verb_match:
                current_op["httpVerb"] = [
                    item.strip().strip("\"'") for item in verb_match.group(1).split(",") if item.strip()
                ]
                continue
            action_match = re.match(r"^\s*action:\s*(\w+)\s*$", line)
            if action_match:
                current_op["action"] = action_match.group(1)

    return {
        "file": path.relative_to(root).as_posix(),
        "mtlsEnabled": mtls_match.group(1) == "true" if mtls_match else False,
        "defaultAction": default_action_match.group(1) if default_action_match else "",
        "trustDomain": trust_domain_match.group(1) if trust_domain_match else "",
        "policies": callers,
    }


def _parse_works_preview_routing(root: Path) -> dict[str, object]:
    source = (root / "src/Hexalith.Platform.Composition/WorksPreviewModel.cs").read_text(encoding="utf-8")
    env_pairs = re.findall(r'\.WithEnvironment\("([^"]+)",\s*"([^"]*)"\)', source)

    registrations: dict[str, dict[str, str]] = {}
    topic_overrides: dict[str, str] = {}
    dead_letter_prefix = ""

    for key, value in env_pairs:
        reg_match = re.match(r"^EventStore__DomainServices__Registrations__([^_]+_[^_]+_[^_]+)__(.+)$", key)
        if reg_match:
            registrations.setdefault(reg_match.group(1), {})[reg_match.group(2)] = value
        elif key.startswith("EventStore__Publisher__TopicOverrides__"):
            domain = key.removeprefix("EventStore__Publisher__TopicOverrides__")
            topic_overrides[domain] = value
        elif key == "EventStore__Publisher__DeadLetterTopicPrefix":
            dead_letter_prefix = value

    return {
        "source": "src/Hexalith.Platform.Composition/WorksPreviewModel.cs",
        "domainServiceRegistrations": dict(sorted(registrations.items())),
        "topicOverrides": dict(sorted(topic_overrides.items())),
        "deadLetterTopicPrefix": dead_letter_prefix,
    }


def _parse_trusted_effect_rules(root: Path) -> list[dict[str, str]]:
    source = (root / "src/Hexalith.Platform.Works.Runtime/WorksTrustedEffectPolicy.cs").read_text(encoding="utf-8")
    constants = dict(re.findall(r'public\s+const\s+string\s+(\w+)\s*=\s*"([^"]+)";', source))

    def resolve(token: str) -> str:
        token = token.strip()
        if token.startswith('"') and token.endswith('"'):
            return token[1:-1]
        if token in constants:
            return constants[token]
        raise ValueError(f"Unresolved constant token {token!r} in WorksTrustedEffectPolicy.cs")

    rules_block_match = re.search(
        r"public\s+static\s+IReadOnlyList<WorksTrustedEffectRule>\s+Rules\s*\{\s*get;\s*\}\s*=\s*\[([\s\S]*?)\];",
        source,
    )
    if not rules_block_match:
        raise ValueError("Could not parse WorksTrustedEffectPolicy.Rules from WorksTrustedEffectPolicy.cs.")

    rules: list[dict[str, str]] = []
    for match in re.finditer(r"new\(\s*([^,]+),\s*([^,]+),\s*([^,]+),\s*([^)]+)\)", rules_block_match.group(1)):
        rules.append(
            {
                "workload": resolve(match.group(1)),
                "purpose": resolve(match.group(2)),
                "targetDomain": resolve(match.group(3)),
                "commandType": resolve(match.group(4)),
            }
        )
    if len(rules) != 12 or len({rule["purpose"] for rule in rules}) != 12 or rules[-2] != {
        "workload": "works", "purpose": "works.registry-admit", "targetDomain": "work", "commandType": "AdmitChild",
    } or rules[-1] != {
        "workload": "works", "purpose": "works.registry-conflict", "targetDomain": "work", "commandType": "RecordChildConflict",
    }:
        raise ValueError("The exact Registry admission or conflict grant is missing or duplicated.")
    return rules


def _parse_work_tree_policy(root: Path) -> dict[str, object]:
    source = (root / "src/Hexalith.Platform.Works.Runtime/WorksWorkTreePolicy.cs").read_text(encoding="utf-8")
    default_depth_match = re.search(r"public\s+const\s+int\s+DefaultMaxDepth\s*=\s*(\d+);", source)
    config_section_match = re.search(r'public\s+const\s+string\s+ConfigurationSection\s*=\s*"([^"]+)";', source)
    runtime_section_match = re.search(r'public\s+const\s+string\s+RuntimeConfigurationSection\s*=\s*"([^"]+)";', source)
    env_prefix_match = re.search(r'public\s+const\s+string\s+EnvironmentPrefix\s*=\s*"([^"]+)";', source)
    if not all((default_depth_match, config_section_match, runtime_section_match, env_prefix_match)):
        raise ValueError("Could not parse required constants from WorksWorkTreePolicy.cs.")

    schema_path = root / "config/works-production-profile.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    props = schema.get("properties", {})

    realm_source = (root / "src/Hexalith.Platform.Composition/PlatformLocalRealm.cs").read_text(encoding="utf-8")
    works_binding_match = re.search(
        r'"works-bound-gateway"[^;]*Bindings\(\[([^\]]+)\],\s*syntheticTenantId\)',
        realm_source,
    )
    if not works_binding_match:
        raise ValueError("Could not parse works-bound-gateway domain bindings from PlatformLocalRealm.cs.")
    bound_domains = [item.strip().strip('"') for item in works_binding_match.group(1).split(",") if item.strip()]

    return {
        "configurationSection": config_section_match.group(1),
        "runtimeConfigurationSection": runtime_section_match.group(1),
        "environmentPrefix": env_prefix_match.group(1),
        "defaultMaxDepth": int(default_depth_match.group(1)),
        "requirePositivePerTenantQuota": True,
        "realmBoundDomains": bound_domains,
        "productionProfile": {
            "schema": "config/works-production-profile.schema.json",
            "required": sorted(
                key for key in schema.get("required", []) if key in ("workTreeMaxDepth", "workTreeTenantQuotaPolicy")
            ),
            "workTreeMaxDepth": props.get("workTreeMaxDepth", {}),
            "workTreeTenantQuotaPolicy": props.get("workTreeTenantQuotaPolicy", {}),
        },
    }


def build_effective_routing_and_tenant_policy(root: Path) -> dict[str, object]:
    """Dynamically extract effective routing, broker scopes, ACLs, trusted rules, and tenant policy relative to root."""
    root = Path(root).resolve()
    pubsub_path = root / "DaprComponents/pubsub.yaml"
    pubsub_text = pubsub_path.read_text(encoding="utf-8")
    pubsub_meta = _parse_yaml_metadata_pairs(pubsub_text)

    subscriptions = [
        _parse_subscription_summary(root / "DaprComponents/works/subscription.work.events.yaml", root),
        _parse_subscription_summary(root / "DaprComponents/works/subscription.work-tree.events.yaml", root),
    ]

    access_controls = [
        _parse_access_control_summary(root / "DaprComponents/accesscontrol.yaml", root),
        _parse_access_control_summary(root / "DaprComponents/accesscontrol.works.yaml", root),
    ]

    return {
        "platformRoot": str(root),
        "routing": _parse_works_preview_routing(root),
        "broker": {
            "file": "DaprComponents/pubsub.yaml",
            "publishingScopes": pubsub_meta.get("publishingScopes", ""),
            "subscriptionScopes": pubsub_meta.get("subscriptionScopes", ""),
            "allowedTopics": pubsub_meta.get("allowedTopics", ""),
            "protectedTopics": pubsub_meta.get("protectedTopics", ""),
            "scopes": _parse_yaml_scopes(pubsub_text),
        },
        "subscriptions": subscriptions,
        "accessControls": access_controls,
        "trustedEffectRules": _parse_trusted_effect_rules(root),
        "workTreeTenantPolicy": _parse_work_tree_policy(root),
    }


def verify_gate_xml(xml_path: Path, expected_total: int = REQUIRED_LIVE_TEST_COUNT) -> dict[str, int]:
    """Parse xUnit v2/v3 XML and require exact expected count with zero skips, failures, or errors."""
    if not xml_path.is_file():
        raise FileNotFoundError(f"Gate XML report was not generated: {xml_path}")
    tree = ET.parse(xml_path)
    root = tree.getroot()
    assemblies = root.findall(".//assembly")
    tests = root.findall(".//test")
    if (len(assemblies) != 1 or len(tests) != expected_total
            or {test.get("method") for test in tests} != FIXTURE_METHODS
            or any(t.get("type") != FIXTURE_CLASS or t.get("result") != "Pass" for t in tests)
            or any(key not in assemblies[0].attrib for key in ("total", "passed", "failed", "skipped", "errors"))
            or assemblies[0].get("not-run", "0") != "0"):
        raise ValueError("Missing or substituted GH88 fixture methods.")

    total = sum(int(item.attrib.get("total", "0")) for item in assemblies)
    passed = sum(int(item.attrib.get("passed", "0")) for item in assemblies)
    failed = sum(int(item.attrib.get("failed", "0")) for item in assemblies)
    skipped = sum(int(item.attrib.get("skipped", "0")) for item in assemblies)
    errors = sum(int(item.attrib.get("errors", "0")) for item in assemblies)

    if failed != 0 or skipped != 0 or errors != 0 or total != expected_total or passed != expected_total:
        raise ValueError(
            f"Gate XML {xml_path} failed requirements: total={total}, passed={passed}, "
            f"failed={failed}, skipped={skipped}, errors={errors} (expected {expected_total} passed, 0 failed/skipped/errors)."
        )
    return {"total": total, "passed": passed, "failed": failed, "skipped": skipped, "errors": errors}


def _run_checked(
    command: list[str],
    cwd: Path,
    env: dict[str, str],
    log_path: Path,
    commands_ledger: list[dict[str, object]] | None = None,
    timeout: int = 300,
) -> dict[str, object]:
    started = datetime.now(timezone.utc)
    result = subprocess.run(command, cwd=cwd, env=env, text=True, capture_output=True, check=False, timeout=timeout)
    finished = datetime.now(timezone.utc)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(
        f"$ {' '.join(command)}\n\n--- STDOUT ---\n{result.stdout}\n--- STDERR ---\n{result.stderr}\n",
        encoding="utf-8",
    )
    record = {
        "command": command,
        "cwd": str(cwd),
        "exitCode": result.returncode,
        "startedAtUtc": started.isoformat(),
        "finishedAtUtc": finished.isoformat(),
        "logFile": str(log_path),
        "logSha256": sha256_file(log_path),
    }
    if commands_ledger is not None:
        commands_ledger.append(record)
    if result.returncode != 0:
        raise RuntimeError(
            f"Command failed (exit {result.returncode}): {' '.join(command)}\n"
            f"See log: {log_path}\n--- STDERR ---\n{result.stderr[-2000:]}\n--- STDOUT ---\n{result.stdout[-2000:]}"
        )
    return record


def _git_head_sha(root: Path) -> str:
    try:
        return subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    except (subprocess.SubprocessError, OSError):
        return ""


def _write_isolated_nuget_config(path: Path, official: bool, development_feed: Path | None) -> None:
    if official:
        sources = f'    <add key="nuget.org" value="{OFFICIAL_NUGET_SOURCE}" />'
    else:
        assert development_feed is not None
        sources = (
            f'    <add key="works-dev-feed" value="{development_feed.resolve()}" />\n'
            f'    <add key="nuget.org" value="{OFFICIAL_NUGET_SOURCE}" />'
        )
    content = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        "<configuration>\n"
        "  <packageSources>\n"
        "    <clear />\n"
        f"{sources}\n"
        "  </packageSources>\n"
        "</configuration>\n"
    )
    path.write_text(content, encoding="utf-8")


def pinned_sources(root, eventstore_version, eventstore_commit):
    sources = {}
    for owner in ("Builds", "EventStore", "Works", "CiCd"):
        relative = "references/Hexalith." + owner
        path = root / relative
        pin = subprocess.check_output(["git", "rev-parse", "HEAD:" + relative], cwd=root, text=True).strip()
        if path.is_symlink() or not (path / ".git").exists():
            raise ValueError("DependencyNotAvailable: pinned " + owner + " checkout.")
        sources[owner] = require_clean_official_platform_checkout(path, pin)
    if sources["EventStore"] != eventstore_commit:
        raise ValueError("The requested EventStore revision differs from the Platform gitlink.")
    lock = evidence.load_report(root / "eng/owner-packages.lock.json")
    versions = {p["version"] for p in lock["packages"] if p["id"].startswith("Hexalith.EventStore.")}
    if versions != {eventstore_version}:
        raise ValueError("The requested EventStore version differs from the Platform lock.")
    return sources


def works_delivery(root: Path, owner: Path, cicd: Path, sources: dict[str, str]) -> dict:
    """Compare Git objects from the selected Works delivery, independently of its local CLI."""
    def read(repo, revision, path):
        return subprocess.check_output(["git", "show", revision + ":" + path], cwd=repo)

    expected = evidence.load_report(root / "eng/builds-tuple.json")["releaseTag"]
    rendered = read(cicd, sources["CiCd"], "rendered/Hexalith.Works/.github/hexalith-ci.json")
    delivered = read(owner, sources["Works"], ".github/hexalith-ci.json")
    tag = read(cicd, sources["CiCd"], "builds-version").decode().strip()
    links = {name: subprocess.check_output(
        ["git", "rev-parse", sources["Works"] + ":references/Hexalith." + name], cwd=owner, text=True
    ).strip() for name in ("Builds", "EventStore")}
    gaps = []
    if delivered != rendered:
        gaps.append("Works CI configuration differs from CiCd rendering")
    if tag != expected or evidence.parse_report(rendered).get("buildsTag") != expected:
        gaps.append("CiCd builds-version and rendered Works configuration must select " + expected)
    for name, revision in links.items():
        if revision != sources[name]:
            gaps.append("Works " + name + " gitlink differs from Platform")
    return {"buildsTag": tag, "expectedBuildsTag": expected, "worksGitlinks": links,
            "renderedSha256": hashlib.sha256(rendered).hexdigest(),
            "deliveredSha256": hashlib.sha256(delivered).hexdigest(), "gaps": gaps}


def verify_package_bodies(root, cache, packages, output):
    lock = evidence.load_report(root / "eng/owner-packages.lock.json")
    locked = {item["id"]: item for item in lock["packages"]}
    for item in packages:
        name, version = item["id"], item["version"]
        package = cache / name.lower() / version / f"{name.lower()}.{version}.nupkg"
        evidence.require(name in locked, "locked package " + name)
        actual = base64.b64encode(hashlib.sha512(package.read_bytes()).digest()).decode()
        evidence.exact(locked[name], version=version, contentHash=actual)
        with zipfile.ZipFile(package) as archive:
            members = [entry for entry in archive.namelist() if entry.startswith("lib/") and entry.endswith("/" + name + ".dll")]
            dll = output / (name + ".dll")
            if name in CORE_EVENTSTORE_PACKAGES or dll.exists():
                if len(members) != 1 or archive.read(members[0]) != dll.read_bytes():
                    raise ValueError("Substituted EventStore assembly: " + name)
                item["outputSha256"] = sha256_file(dll)


def run_qualification(
    root: Path,
    eventstore_version: str,
    eventstore_commit: str,
    artifacts_path: Path,
    daprd_path: Path,
    development_feed: Path | None = None,
    environ: dict[str, str] | None = None,
    fetch=None,
    scope: str = "deployment",
) -> dict[str, object]:
    root = Path(root).resolve()
    artifacts_path = Path(artifacts_path).resolve()
    if artifacts_path.exists() and any(artifacts_path.iterdir()):
        raise ValueError(f"Artifacts path must be fresh and empty: {artifacts_path}")
    artifacts_path.mkdir(parents=True, exist_ok=True)

    official = development_feed is None
    if scope not in ("deployment", "transport"):
        raise ValueError("Invalid Registry scope.")
    validate_commit_sha(eventstore_commit)
    if official:
        parse_stable_version(eventstore_version)
        ci_context = require_github_hosted_ci(environ)
        platform_commit = require_clean_official_platform_checkout(root, ci_context["githubSha"])
        tag_receipt = verify_works_producer._named_tag("v" + eventstore_version, eventstore_commit, fetch or verify_works_producer._fetch)
    else:
        if not development_feed.is_dir():
            raise FileNotFoundError(f"Development feed directory does not exist: {development_feed}")
        ci_context = None
        tag_receipt = None
        platform_commit = _git_head_sha(root)

    pinned_env = pinned_builds_environment(root, environ)
    dapr_toolchain = works_toolchain.qualify(root, daprd_path, environ=pinned_env)
    pinned_env["WORKS_REGISTRY_DAPRD_PATH"] = dapr_toolchain["runtime"]

    ledger: dict[str, object] = {
        "officialRelease": official,
        "qualificationStatus": "running",
        "scope": scope if official else "transport",
        "candidateAcceptance": False,
        "registryDeploymentQualified": False,
        "runId": secrets.token_hex(24),
        "platformRoot": str(root),
        "platformCommit": platform_commit,
        "eventStoreVersion": eventstore_version,
        "eventStoreCommit": eventstore_commit,
        "developmentFeed": str(development_feed.resolve()) if development_feed else None,
        "daprToolchain": dapr_toolchain,
        "ciContext": ci_context,
        "officialTagReceipt": tag_receipt,
        "commands": [],
    }

    def save_ledger() -> None:
        (artifacts_path / "ledger.json").write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8")

    save_ledger()
    try:
        effective_policy = build_effective_routing_and_tenant_policy(root)
        policy_path = artifacts_path / "effective-routing-and-tenant-policy.json"
        policy_path.write_text(json.dumps(effective_policy, indent=2) + "\n", encoding="utf-8")

        logs_dir = artifacts_path / "logs"
        packages_cache = artifacts_path / "packages_cache"
        packages_cache.mkdir(parents=True, exist_ok=True)

        # Both modes consume the published tool. A source build cannot authenticate the release.
        if official:
            ledger["sources"] = pinned_sources(root, eventstore_version, eventstore_commit)
            owner = root / "references/Hexalith.Works"
            ledger["worksDelivery"] = works_delivery(root, owner, root / "references/Hexalith.CiCd", ledger["sources"])
            ledger["missingOwnerCapabilities"] = evidence.owner_gaps(owner) + ledger["worksDelivery"]["gaps"]
            save_ledger()
        tooling_artifacts = artifacts_path / "builds-tooling"
        tooling_cmd = [sys.executable, "-B", "eng/prepare_builds_artifacts.py", "--output", str(tooling_artifacts)]
        if official:
            tooling_cmd.append("--require-recorded")
        _run_checked(tooling_cmd, root, pinned_env, logs_dir / "builds-tooling.log", commands_ledger=ledger["commands"])
        receipt = evidence.load_report(tooling_artifacts / "artifact-identity.json")
        if official:
            evidence.exact(receipt, platformRevision=platform_commit, buildsRevision=ledger["sources"]["Builds"])
        tooling_dll = Path(receipt["toolingAssembly"])
        pinned_env["HexalithBuildsPublishedToolRoot"] = str(tooling_dll.parent)
        ledger["publishedToolingSha256"] = sha256_file(tooling_dll)

        # 2. Restore Hexalith.Platform.Works.Tests with isolated NuGet config + isolated package cache.
        nuget_config = artifacts_path / "NuGet.qualification.config"
        _write_isolated_nuget_config(nuget_config, official=official, development_feed=development_feed)

        tests_artifacts = artifacts_path / "works-tests-build"
        tests_project = root / "tests/Hexalith.Platform.Works.Tests/Hexalith.Platform.Works.Tests.csproj"
        common_msbuild_props = [
            "-p:Configuration=Release",
            "-p:UseHexalithProjectReferences=false",
            "-p:HexalithWorksRegistryQualification=true",
            f"-p:HexalithEventStoreVersion={eventstore_version}",
            f"-p:HexalithBuildsRoot={pinned_env['HexalithBuildsRoot']}",
            f"-p:BuildsToolingAssemblyPath={tooling_dll}",
            f"-p:ArtifactsPath={tests_artifacts}",
            "-p:UseArtifactsOutput=true",
        ]

        restore_cmd = [
            "dotnet",
            "restore",
            str(tests_project),
            "--configfile",
            str(nuget_config),
            "--packages",
            str(packages_cache),
            "--no-cache",
            "--force",
            *common_msbuild_props,
        ]
        _run_checked(restore_cmd, root, pinned_env, logs_dir / "restore.log", commands_ledger=ledger["commands"])

        assets_path = tests_artifacts / "obj/Hexalith.Platform.Works.Tests/project.assets.json"
        restored_packages = verify_restored_official_packages(
            assets_path=assets_path,
            packages_cache=packages_cache,
            expected_version=eventstore_version,
            expected_commit=eventstore_commit,
            official=official,
            development_feed=development_feed,
        )
        ledger["restoredEventStorePackages"] = restored_packages

        # 3. Build Hexalith.Platform.Works.Tests without restoring again.
        build_cmd = [
            "dotnet",
            "build",
            str(tests_project),
            "--no-restore",
            "--configuration",
            "Release",
            *common_msbuild_props,
        ]
        _run_checked(build_cmd, root, pinned_env, logs_dir / "build.log", commands_ledger=ledger["commands"])

        test_dll = tests_artifacts / "bin/Hexalith.Platform.Works.Tests/release/Hexalith.Platform.Works.Tests.dll"
        if not test_dll.is_file():
            raise FileNotFoundError(f"Built Hexalith.Platform.Works.Tests.dll not found under {tests_artifacts}")

        if official:
            verify_package_bodies(root, packages_cache, restored_packages, test_dll.parent)
        evidence.require(sha256_file(test_dll.parent / "Hexalith.Builds.Tooling.dll") == ledger["publishedToolingSha256"],
                         "published Builds tooling")
        ledger["fixtureAssemblySha256"] = sha256_file(test_dll)

        # 4. Execute live Dapr 1.19.3 + Redis Registry qualification suite.
        gate_xml = artifacts_path / "gate/platform-recovery.xml"
        gate_xml.parent.mkdir(parents=True, exist_ok=True)
        stream_evidence_path = artifacts_path / "registry-stream-evidence.json"

        run_env = dict(pinned_env)
        run_env["HEXALITH_WORKS_REGISTRY_RUN_ID"] = ledger["runId"]
        run_env["HEXALITH_PLATFORM_ROOT"] = str(root)
        run_env["HEXALITH_WORKS_REGISTRY_EVIDENCE_PATH"] = str(stream_evidence_path)
        run_cmd = [
            "dotnet",
            str(test_dll),
            "-noLogo",
            "-class",
            FIXTURE_CLASS,
            "-result-xml",
            str(gate_xml),
        ]
        _run_checked(run_cmd, root, run_env, logs_dir / "live-tests.log", commands_ledger=ledger["commands"])

        test_summary = verify_gate_xml(gate_xml, expected_total=REQUIRED_LIVE_TEST_COUNT)
        if not stream_evidence_path.is_file():
            raise FileNotFoundError(f"Live Registry stream evidence was not emitted: {stream_evidence_path}")
        stream_evidence = evidence.load_report(stream_evidence_path)
        evidence.verify_fixture(stream_evidence, ledger["runId"], effective_policy["trustedEffectRules"], dapr_toolchain["runtime"])
        if official:
            require_clean_official_platform_checkout(root, platform_commit)
            evidence.require(pinned_sources(root, eventstore_version, eventstore_commit) == ledger["sources"], "owner source closure")
            evidence.require(sha256_file(test_dll) == ledger["fixtureAssemblySha256"], "fixture output closure")
            verify_package_bodies(root, packages_cache, restored_packages, test_dll.parent)

        ledger["testSummary"] = test_summary
        ledger["artifacts"] = {
            "gateXml": str(gate_xml),
            "gateXmlSha256": sha256_file(gate_xml),
            "effectivePolicy": str(policy_path),
            "effectivePolicySha256": sha256_file(policy_path),
            "registryStreamEvidence": str(stream_evidence_path),
            "registryStreamEvidenceSha256": sha256_file(stream_evidence_path),
        }
        if official:
            ledger["fixtureStatus"] = "passed"
            save_ledger()
        if official and scope == "deployment" and not ledger["worksDelivery"]["gaps"]:
            diagnostics = ["bash", "eng/check-works-registry-owner.sh", str(owner), str(artifacts_path / "owner-sdk")]
            missing = ledger["missingOwnerCapabilities"]
            if not missing:
                diagnostics.append("--live-diagnostic")
            _run_checked(diagnostics, root, run_env, logs_dir / "owner-sdk.log",
                         commands_ledger=ledger["commands"], timeout=1200)
            sdk_receipt = evidence.load_report(artifacts_path / "owner-sdk/artifact-identity.json")
            evidence.exact(sdk_receipt, platformRevision=platform_commit, buildsRevision=ledger["sources"]["Builds"],
                           archiveSha256=receipt["archiveSha256"])
            ledger["artifacts"]["sdkPreparationSha256"] = sha256_file(artifacts_path / "owner-sdk/preparation.xml")
            if "--live-diagnostic" in diagnostics:
                directory = artifacts_path / "owner-sdk"
                evidence.verify_owner_diagnostics(evidence.load_report(directory / "actor-startup.json"),
                                                  evidence.load_report(directory / "owner-diagnostic.json"),
                                                  ledger["runId"], platform_commit, ledger["sources"]["Works"])
                for file in ("actor-startup.json", "owner-diagnostic.json", "owner-diagnostic.xml"):
                    ledger["artifacts"][file] = sha256_file(directory / file)
            require_clean_official_platform_checkout(root, platform_commit)
            evidence.require(pinned_sources(root, eventstore_version, eventstore_commit) == ledger["sources"], "SDK source closure")
        ledger["qualificationStatus"] = "development-feed-non-qualifying"
        if official:
            ledger["qualificationStatus"] = "deployment-unqualified"
            missing = ledger["missingOwnerCapabilities"]
            ledger["blocker"] = "DependencyNotAvailable: " + (
                "Works " + ", ".join(missing) if missing else "joint Works admission and Platform actor-host A1–C3 evidence"
            )
            level = "warning" if scope == "transport" else "error"
            print(f"::{level}::" + ledger["blocker"] + ". The GH88 fixture grants no deployment credit.", file=sys.stderr)
        save_ledger()
        return ledger
    except BaseException as exc:
        ledger["qualificationStatus"] = "failed"
        ledger["error"] = f"{type(exc).__name__}: {exc}"
        save_ledger()
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope", choices=("deployment", "transport"), default="deployment")
    parser.add_argument("--eventstore-version", required=True)
    parser.add_argument("--eventstore-commit", required=True)
    parser.add_argument("--artifacts-path", type=Path, required=True)
    parser.add_argument("--development-feed", type=Path, default=None)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--daprd", type=Path, default=Path.home() / ".dapr/bin/daprd")
    args = parser.parse_args(argv)

    ledger = run_qualification(
        root=args.root,
        eventstore_version=args.eventstore_version,
        eventstore_commit=args.eventstore_commit,
        artifacts_path=args.artifacts_path,
        daprd_path=args.daprd,
        development_feed=args.development_feed,
        scope=args.scope,
    )
    print(
        f"GH88 transport fixture completed: status={ledger['qualificationStatus']}, "
        f"officialRelease={ledger['officialRelease']}, "
        f"passed={ledger['testSummary']['passed']}/{ledger['testSummary']['total']}"
    )
    return 1 if ledger["scope"] == "deployment" and not ledger["registryDeploymentQualified"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
