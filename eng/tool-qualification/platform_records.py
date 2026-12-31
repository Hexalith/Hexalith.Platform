"""Protected Platform issuers for the Parties reference and the accepted release."""
import gzip
import io
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

# The trusted release installation supplies Builds' common record code.
sys.path.insert(0, "/opt/hexalith/Tools/tool-qualification")
ENG = Path(__file__).resolve().parents[1]
sys.path.extend([str(ENG), str(ENG/"lifecycle-qualification")])
import builds_tuple
import builds_publication
import builds_tool_lock
import scenarios
try:
    from qualification import (contents, encode, NoRedirect, POLICY, BUILDS, DLLS, PARTIES, PLATFORM,
                               command, digest, parse, positive, require, sha, verify_run, verify_release)
except ImportError:
    sys.exit("tool-qualification-refused")

LOCAL = {
    "success": ("passed", "not-retained"),
    "failure": ("failed", "failure-retained"),
    "startup-timeout": ("failed", "failure-retained"),
    "cancellation": ("cancelled", "not-retained"),
    "collision": ("passed", "not-retained"),
    "owner-finish-hold": ("passed", "not-retained"),
    "owner-cancel-attached": ("cancelled", "not-retained"),
    "attached-failure-expiry": ("passed", "failure-retained"),
    "failure-then-cancellation": ("cancelled", "failure-retained"),
}
HOSTED = {"success": "passed", "failure": "failed", "startup-cancellation": "cancelled",
          "execution-cancellation": "cancelled"}
PACKAGE = "Hexalith.Builds.Module.Cli"
RELEASE_ENTRIES = {
    "Hexalith.Builds.Module.AppHost": "g4-host/Hexalith.Builds.Module.AppHost.dll",
    "Hexalith.Builds.Module.EventStoreHost": "g4-host/bin/EventStoreHost/Hexalith.Builds.Module.EventStoreHost.dll",
}


def bound_json(bundle, name, expected=None):
    entry = bundle.getinfo(name)
    require(0 < entry.file_size <= 1048576)
    raw = bundle.read(entry)
    require(expected is None or digest(raw) == expected)
    return parse(raw)


def artifact(root, get, repository, run, revision, artifact_id, expected, name):
    require(positive(artifact_id) and sha(expected))
    metadata = get(f"repos/{repository}/actions/artifacts/{artifact_id}")
    require(metadata["name"] == name and metadata["id"] == artifact_id and metadata["digest"] == expected and metadata["expired"] is False
            and metadata["workflow_run"]["id"] == run and metadata["workflow_run"]["head_sha"] == revision)
    raw = (root/"reports"/f"{artifact_id}.zip").read_bytes()
    require(digest(raw) == expected)
    bundle = zipfile.ZipFile(io.BytesIO(raw))
    require(len(set(bundle.namelist())) == len(bundle.namelist()))
    return bundle


def local_report(root, row, scope, seen):
    name = row["scenario"]
    raw = (root/"reports"/(name+".json")).read_bytes()
    require(digest(raw) == row["reportDigest"])
    report = parse(raw)
    release = scope["release"]
    require(report["scenario"] == name and report["sourceRevision"] == scope["referenceCommit"]
            and not scenarios.verdict(name, report, release["version"]))
    owner, = [r for r in report["runs"] if r["role"] == "owner"]
    require(owner["runId"] == row["ownerRunId"] and owner["environmentId"] == row["environmentId"]
            and owner["startup"]["actualDurationSeconds"] == row["actualSeconds"]
            and owner["outcome"] == row["outcome"] and owner["retentionAtExit"] == row["retention"]
            and digest(encode(owner)) == row["cleanupDigest"])
    for run in report["runs"]:
        if run["runId"]:
            require(run["toolVersion"] == release["version"] and run["toolContentIdentity"] == release["contentIdentity"]
                    and run["runId"] not in seen and run["leftovers"] == [])
            seen.add(run["runId"])


def hosted_report(bundle, row, scope, seen):
    profiles = row["profiles"]
    require(profiles and set(profiles) <= {"platform-package", "lifecycle-package", "attached-lifecycle-package"})
    if row["jobStatus"] == "success":
        require(set(profiles) == set(row["passedProfiles"]))
    owners = {}
    attached = lifecycle_owner = None
    outcomes = set()
    for profile, location in profiles.items():
        require(location["result"].endswith("/test-result.json"))
        result = bound_json(bundle, location["result"], location["digest"])
        b = result["bindings"]
        run, env, tool = b["run"], b["environment"], b["tool"]
        context = env["executionContext"]
        startup = b["deadlines"]["startup"]
        require(startup["state"] == "populated" and startup["effectiveSeconds"] == 600
                and startup["override"]["state"] == "not-overridden" and startup["actualDurationSeconds"] >= 0)
        if run["runId"] == row["ownerRunId"]:
            require(startup["actualDurationSeconds"] == row["actualSeconds"])
            if row["jobStatus"] == "cancelled":
                require((env["readiness"].get("status") == "ready") == (row["scenario"] == "execution-cancellation"))
        require(result["schema"] == "hexalith.test-result.v1" and result["policyId"] == POLICY
                and env["mode"] == "package" and context["repository"] == PARTIES and context["kind"] == "ci"
                and context["workflowRunId"] == str(row["runId"]) and context["workflowAttempt"] == row["attempt"]
                and context["runnerKind"] == "github-hosted" and context["operatingSystem"] == "Linux"
                and context["disposable"] is True and b["candidate"]["classification"] == "baseline-only"
                and tool["state"] == "populated" and tool["contentIdentity"] == scope["release"]["contentIdentity"]
                and tool["version"] == scope["release"]["version"] and tool["name"] == "hexalith-module"
                and env["catalog"]["commit"] == scope["release"]["buildsCommit"]
                and re.fullmatch("[0-9a-f]{32}", run["runId"]) and run["runId"] not in seen
                and re.fullmatch("[0-9a-f]{32}", run["environmentId"])
                and result["cleanup"]["leftoverResourceIds"] == [] and result["cleanup"]["failures"] == [])
        seen.add(run["runId"])
        outcomes.add(result["terminal"]["outcome"])
        if profile == "attached-lifecycle-package":
            require(run["role"] == "attached")
            attached = run
            continue
        require(run["role"] == "owner" and run["ownerRunId"] == run["runId"]
                and run["environmentId"] not in owners.values() and result["cleanup"]["disposition"] == "complete")
        if profile == "lifecycle-package":
            lifecycle_owner = run["runId"]
        owners[run["runId"]] = run["environmentId"]
        require(re.fullmatch(r".*/cleanup-[1-9][0-9]*\.json", location["finalizer"]))
        cleanup = bound_json(bundle, location["finalizer"], location["cleanupDigest"])
        down = cleanup["result"]
        resources = down["remainingResources"]
        require(cleanup["schema"] == "hexalith.module.ci-integration-cleanup.v1" and cleanup["executionContext"] == context
                and cleanup["jobStatus"] == row["jobStatus"] and cleanup["runId"] == down["runId"] == run["runId"]
                and cleanup["status"] == "completed" and cleanup["verified"] is True and cleanup["outputParsed"] is True
                and type(cleanup["processExitCode"]) is int and cleanup["processExitCode"] == 0
                and down["outcome"]["exitCode"] == "Success" and resources["unverified"] is False
                and all(resources[k] == [] for k in ("containerIds", "processIds", "workspaceIds", "claimIds", "discoveryFailures")))
        if run["runId"] == row["ownerRunId"]:
            require(location["digest"] == row["reportDigest"] and location["cleanupDigest"] == row["cleanupDigest"])
    require(owners[row["ownerRunId"]] == row["environmentId"] and row["outcome"] in outcomes
            and outcomes <= {"passed", row["outcome"]})
    if attached:
        require(attached["ownerRunId"] == lifecycle_owner and owners[attached["ownerRunId"]] == attached["environmentId"] and "lifecycle-package" in profiles)


def integration(evidence, root, binaries, get, pin):
    scope = evidence["scope"]
    require(evidence["repository"] == PARTIES and evidence["mode"] == "package"
            and evidence["classification"] == "reference" and evidence["configuration"] == "Release"
            and evidence["releasedCommit"] == scope["referenceCommit"] and sha(evidence["compositionDigest"])
            and sha(evidence["catalogDigest"]) and sha(evidence["imageDigest"]) and sha(evidence["suiteDigest"]))
    require(set(evidence["local"]) == set(LOCAL) and set(evidence["hosted"]) == set(HOSTED))
    verify_release(get, PARTIES, evidence["referenceTag"], scope["referenceCommit"])
    catalog = get(f"repos/{BUILDS}/contents/{builds_tuple.CATALOG}?ref=" + scope["release"]["buildsCommit"])
    require(evidence["catalogDigest"] == digest(contents(catalog)))
    ids, reports, hosted_runs, artifacts = set(), set(), set(), set()
    seen = set()
    for lane in ("local", "hosted"):
        for name, row in evidence[lane].items():
            outcome, retention = LOCAL[name] if lane == "local" else (HOSTED[name], "not-retained")
            require(row["scenario"] == name and row["scope"] == scope and row["verdict"] == "passed"
                    and row["outcome"] == outcome and row["retention"] == retention
                    and row["foreignUnchanged"] is True and row["leftovers"] == []
                    and row["cleanup"] == "complete" and row["cleanupVerified"] is True
                    and row["remainingResourcesUnverified"] is False and sha(row["reportDigest"])
                    and row["reportDigest"] not in reports and sha(row["cleanupDigest"])
                    and row["startupOverride"] == "not-overridden" and row["startupSeconds"] == 600
                    and type(row["actualSeconds"]) in (int, float) and math.isfinite(row["actualSeconds"])
                    and row["actualSeconds"] >= 0 and sha(row["daprCli"]) and sha(row["daprd"]))
            reports.add(row["reportDigest"])
            for field in ("ownerRunId", "environmentId"):
                require(re.fullmatch("[0-9a-f]{32}", row[field]) and row[field] not in ids)
                ids.add(row[field])
            require(row["cleanupOwner"] == row["ownerRunId"] and row["cleanupEnvironment"] == row["environmentId"])
            if name == "startup-timeout":
                require(row["actualSeconds"] >= 600 and row["partialStartup"] is True and row["cause"] == name)
            if lane == "local":
                local_report(root, row, scope, seen)
            else:
                require(row["repository"] == PARTIES and row["runner"] == "github-hosted-linux"
                        and row["isolatedFirst"] is True and row["finalizer"] == "success"
                        and row["jobStatus"] == (name if name in ("success", "failure") else "cancelled")
                        and row["workflowCommit"] == scope["release"]["buildsCommit"]
                        and positive(row["runId"]) and positive(row["attempt"]) and positive(row["artifactId"])
                        and sha(row["artifactDigest"]) and row["runId"] not in hosted_runs)
                require(row["artifactId"] not in artifacts)
                artifacts.add(row["artifactId"])
                hosted_runs.add(row["runId"])
                observed = verify_run(get, PARTIES, row["runId"], row["attempt"], scope["referenceCommit"],
                                      row["workflow"], row["jobStatus"])
                require(any(w["sha"] == row["workflowCommit"] and w["path"] == f"{BUILDS}/.github/workflows/ci.yml@v" +
                            scope["release"]["version"] for w in observed["referenced_workflows"]))
                with artifact(root, get, PARTIES, row["runId"], scope["referenceCommit"],
                              row["artifactId"], row["artifactDigest"], "hexalith-ci-results") as bundle:
                    hosted_report(bundle, row, scope, seen)
                if name == "success":
                    require(row["passedProfiles"] == ["platform-package", "lifecycle-package", "attached-lifecycle-package"])


def registration(url, bound):
    require(url.startswith(("https://api.nuget.org/v3/catalog0/", builds_tool_lock.REGISTRATION)))
    with urllib.request.build_opener(NoRedirect).open(url, timeout=30) as response:
        require(response.status == 200)
        raw = response.read(bound + 1)
        require(len(raw) <= bound)
        if response.headers.get("Content-Encoding") == "gzip":
            with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
                raw = stream.read(bound + 1)
        require(len(raw) <= bound)
        return raw


def verify_signature(raw):
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "module.nupkg"
        path.write_bytes(raw)
        subprocess.run(["dotnet", "nuget", "verify", str(path), "--all"], capture_output=True, check=True)


def original_package(evidence, root, get):
    version, commit = evidence["scope"]["release"]["version"], evidence["releaseCommit"]
    publication = builds_publication.verify_release(evidence, commit, lambda path: get(f"repos/{BUILDS}/" + path))
    markers = publication["markers"]
    run, artifact_id, checksum = evidence["releaseRun"], evidence["releaseArtifactId"], evidence["releaseArtifactDigest"]
    packages = ["Hexalith.Builds.Evidence.Cli", PACKAGE]
    require(markers["hexalith-release-run"] == str(run)
            and markers["hexalith-release-artifact"] == f"{artifact_id} {checksum}"
            and markers["hexalith-release-packages"] == ",".join(packages)
            and markers["hexalith-release-containers"] == "")
    with artifact(root, get, BUILDS, run, commit, artifact_id, checksum, "release") as bundle:
        manifest = bound_json(bundle, "release-manifest.json", evidence["releaseManifestDigest"])
        require(manifest["sha"] == commit and manifest["version"] == version and manifest["containers"] == []
                and [item["id"] for item in manifest["packages"]] == packages)
        for item in manifest["packages"]:
            require(item["path"] == f"packages/{item['id']}.{version}.nupkg" and item["path"] in bundle.namelist())
        path = manifest["packages"][1]["path"]
        require(0 < bundle.getinfo(path).file_size <= builds_tool_lock.PACKAGE_BOUND)
        return bundle.read(path)


def acceptance(evidence, root, binaries, get, pin):
    scope = evidence["scope"]
    release = scope["release"]
    version, commit = release["version"], release["buildsCommit"]
    require(evidence["repository"] == BUILDS and evidence["releaseTag"] == "v" + version
            and evidence["releaseCommit"] == commit and evidence["catalogCommit"] == commit
            and evidence["exactSourceCi"] == "success" and evidence["releaseConclusion"] == "success"
            and evidence["immutable"] is True and evidence["published"] is True
            and positive(evidence["releaseRun"]) and positive(evidence["releaseAttempt"])
            and sha(evidence["releaseManifestDigest"]) and evidence["registrationHash"] == release["packageHash"])
    require(evidence["tupleRepository"] == PLATFORM and evidence["tupleSource"] == scope["platformCommit"]
            and evidence["tupleConclusion"] == "success" and positive(evidence["tupleRun"])
            and positive(evidence["tupleAttempt"]) and sha(evidence["tupleDigest"])
            and evidence["referencePin"] == version and evidence["referenceCatalog"] == commit)
    builds_tuple.validate_binding(dict(schemaVersion=2, version=version, releaseTag=evidence["releaseTag"]))
    verify_release(get, BUILDS, evidence["releaseTag"], commit)
    verify_run(get, BUILDS, evidence["releaseRun"], evidence["releaseAttempt"], commit,
               ".github/workflows/builds-release.yml", "success")
    original = original_package(evidence, root, get)
    verify_run(get, PLATFORM, evidence["tupleRun"], evidence["tupleAttempt"], scope["platformCommit"],
               ".github/workflows/tuple-ci.yml", "success")
    with artifact(root, get, PLATFORM, evidence["tupleRun"], scope["platformCommit"],
                  evidence["tupleArtifactId"], evidence["tupleDigest"],
                  f"platform-tuple-{evidence['tupleRun']}-{evidence['tupleAttempt']}") as bundle:
        name, = [n for n in bundle.namelist() if n.endswith("platform-tuple-bootstrap/bootstrap.json")]
        bootstrap = bound_json(bundle, name)
        ctx = bootstrap["context"]
        require(bootstrap["status"] == "completed" and bootstrap["candidateAcceptance"] is False
                and ctx["PLATFORM_CANDIDATE_SHA"] == scope["platformCommit"]
                and ctx["GITHUB_RUN_ID"] == str(evidence["tupleRun"])
                and ctx["GITHUB_RUN_ATTEMPT"] == str(evidence["tupleAttempt"]))
    platform = root / "platform"
    for path in ("hexalith-platform.json", ".config/dotnet-tools.json", "eng/builds-tuple.json",
                 "eng/builds-tool.lock.json", "eng/owner-packages.lock.json"):
        require((platform/path).read_bytes() == contents(get(f"repos/{PLATFORM}/contents/{path}?ref=" + scope["platformCommit"])))
    for repo, source, target, sha_expected in ((PLATFORM, scope["platformCommit"], BUILDS, commit),
                                                (PARTIES, scope["referenceCommit"], BUILDS, commit),
                                                (PARTIES, scope["referenceCommit"], PLATFORM, scope["platformCommit"])):
        link = get(f"repos/{repo}/contents/references/{target.split('/')[-1]}?ref={source}")
        require(link["type"] == "submodule" and link["submodule_git_url"] == "https://github.com/" + target + ".git"
                and link["sha"] == sha_expected)
    reference = parse(contents(get(f"repos/{PARTIES}/contents/.config/dotnet-tools.json?ref=" + scope["referenceCommit"])))
    require(reference["tools"][PACKAGE.lower()]["version"] == version)
    binding = builds_tuple.validate_binding(parse((platform / "eng/builds-tuple.json").read_bytes()))
    require(binding["version"] == version)
    supported = parse((platform / "hexalith-platform.json").read_bytes())["toolVersionRange"]
    require(supported == builds_tuple.tool_version_range(version))
    tool = parse((platform / ".config/dotnet-tools.json").read_bytes())["tools"][PACKAGE.lower()]
    require(tool["version"] == version and tool["rollForward"] is False and tool["commands"] == ["hexalith-module"])
    require(parse((platform / "eng/builds-tool.lock.json").read_bytes()) ==
            dict(schemaVersion=1, packages=[dict(id=PACKAGE, version=version, contentHash=release["packageHash"])]))
    require(digest((platform / "eng/owner-packages.lock.json").read_bytes()) == scope["ownerLock"])
    raw = (root / "module.nupkg").read_bytes()
    require(builds_tool_lock.content_hash(raw) == release["packageHash"]
            == builds_tool_lock.published_package_hash(version, get=registration))
    verify_signature(raw)
    with zipfile.ZipFile(io.BytesIO(raw)) as archive, zipfile.ZipFile(io.BytesIO(original)) as built:
        require(len(set(archive.namelist())) == len(archive.namelist()))
        require(len(set(built.namelist())) == len(built.namelist()))
        # NuGet adds the repository signature after the release build.
        members = set(archive.namelist()) - {".signature.p7s"}
        require(members == set(built.namelist()) - {".signature.p7s"}
                and all(archive.read(path) == built.read(path) for path in members))
        spec, = [name for name in archive.namelist() if name.endswith(".nuspec")]
        metadata = ET.fromstring(archive.read(spec)).find("{*}metadata")
        require(metadata is not None and metadata.findtext("{*}id") == PACKAGE
                and metadata.findtext("{*}version") == version)
        repository, = metadata.findall("{*}repository")
        require(repository.get("url") == "https://github.com/" + BUILDS and repository.get("commit") == commit)
        prefix = "tools/" + builds_tuple.tool_framework(version) + "/any/"
        for name, binary in zip(DLLS, binaries, strict=True):
            require(archive.read(prefix + name) == binary)
        hosts = {}
        for name, path in RELEASE_ENTRIES.items():
            require(prefix + path in members and archive.getinfo(prefix + path).file_size > 0)
            hosts[name] = digest(archive.read(prefix + path))
        require(evidence.get("releaseEntries") == hosts)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("integrationQualification", "platformAcceptance"):
        sys.exit("tool-qualification-refused")
    purpose = sys.argv.pop(1)
    command(purpose, integration if purpose == "integrationQualification" else acceptance)
