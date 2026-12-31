"""Generate public interoperability vectors with disposable issuer keys and no live APIs."""
import base64
import gzip
import hashlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

BUILD = Path(__file__).resolve().parents[3] / "builds"
sys.path.insert(0, str(BUILD / "Tools/tool-qualification"))
import qualification as q
import adopt
import platform_records as platform
from test_scenarios import passing_rows


def b64(raw):
    return base64.b64encode(raw).decode()


def file_response(raw):
    return dict(type="file", encoding="base64", content=b64(raw))


def write(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)


def archive(files):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as bundle:
        for name, body in files.items():
            bundle.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), body, zipfile.ZIP_DEFLATED)
    return stream.getvalue()


class Campaign:
    def __init__(self, root):
        self.root = root
        self.api = {}
        self.records = {}
        binaries = [b"original-cli", b"original-tooling"]
        package = {"tools/net11.0/any/" + name: body for name, body in zip(q.DLLS, binaries)}
        for name, path in platform.RELEASE_ENTRIES.items():
            package["tools/net11.0/any/" + path] = q.encode(name)
        for name, body in zip(q.DLLS, binaries):
            write(root/"executor"/name, body)
        commit = "f"*40
        version = "6.99.1"
        package["module.nuspec"] = (f'<package><metadata><id>{platform.PACKAGE}</id><version>{version}</version>'
                                    f'<repository url="https://github.com/{q.BUILDS}" commit="{commit}"/>'
                                    '</metadata></package>').encode()
        raw = archive(package)
        write(root/"module.nupkg", raw)
        release = dict(version=version, buildsCommit=commit, contentIdentity=q.manifest(binaries),
                       packageHash=b64(hashlib.sha512(raw).digest()))
        scope = dict(release=release, platformCommit="e"*40, referenceCommit="d"*40, ownerLock=q.digest(b"owners"))
        self.policy = dict(schema="hexalith.tool-trust.v1", scope=scope, issuers={})
        self.prepare_platform(scope)
        self.evidence = {}
        for i, kind in enumerate(q.KINDS):
            pem = root/(kind + ".pem")
            subprocess.run(["openssl", "genpkey", "-algorithm", "RSA", "-out", pem], capture_output=True, check=True)
            key = subprocess.check_output(["openssl", "pkey", "-in", pem, "-pubout", "-outform", "DER"])
            repo = q.PLATFORM if i else q.BUILDS
            origin = dict(repository=repo, repositoryId=22 if i else 11, workflowId=11+i,
                          workflow=f".github/workflows/{kind}.yml", source=commit if not i else "e"*40,
                          workflowDigest=q.digest(kind.encode()), runId=300+i, attempt=2)
            self.policy["issuers"][kind] = dict(origin=origin, key=b64(key))
            self.evidence[kind] = dict(purpose=kind, policyId=q.POLICY, scope=scope if i else release)
        self.prepare_reports(scope)
        self.evidence["platformAcceptance"]["releaseEntries"] = {
            name: q.digest(q.encode(name)) for name in platform.RELEASE_ENTRIES}
        for kind, evidence in self.evidence.items():
            self.policy["issuers"][kind]["evidenceDigest"] = q.digest(q.encode(evidence))

    def prepare_platform(self, scope):
        release = scope["release"]
        root = self.root/"platform"
        write(root/"hexalith-platform.json", q.encode(dict(toolVersionRange="[6.99.1, 7.0.0-0)")))
        write(root/".config/dotnet-tools.json", q.encode(dict(tools={platform.PACKAGE.lower(): dict(
            version="6.99.1", rollForward=False, commands=["hexalith-module"])})))
        write(root/"eng/builds-tuple.json", q.encode(dict(schemaVersion=2, version="6.99.1", releaseTag="v6.99.1")))
        write(root/"eng/builds-tool.lock.json", q.encode(dict(schemaVersion=1, packages=[dict(
            id=platform.PACKAGE, version="6.99.1", contentHash=release["packageHash"])])))
        write(root/"eng/owner-packages.lock.json", b"owners")

        for path in root.rglob("*"):
            if path.is_file():
                self.api[f"repos/{q.PLATFORM}/contents/{path.relative_to(root)}?ref="+scope["platformCommit"]] = file_response(path.read_bytes())
        self.api[f"repos/{q.PARTIES}/contents/.config/dotnet-tools.json?ref="+scope["referenceCommit"]] = file_response(
            (root/".config/dotnet-tools.json").read_bytes())
        for repo, source, target, sha in ((q.PLATFORM, "e"*40, q.BUILDS, "f"*40), (q.PARTIES, "d"*40, q.BUILDS, "f"*40),
                                         (q.PARTIES, "d"*40, q.PLATFORM, "e"*40)):
            self.api[f"repos/{repo}/contents/references/{target.split('/')[-1]}?ref={source}"] = dict(
                type="submodule", submodule_git_url="https://github.com/" + target + ".git", sha=sha)

    def api_run(self, repo, run, commit, workflow, conclusion="success"):
        for suffix in ("", "/attempts/1"):
            self.api[f"repos/{repo}/actions/runs/{run}" + suffix] = dict(id=run, run_attempt=1, status="completed",
                conclusion=conclusion, path=f".github/workflows/{workflow}.yml", head_sha=commit,
                repository=dict(full_name=repo), head_repository=dict(full_name=repo),
                referenced_workflows=[dict(sha="f"*40,path=q.BUILDS+"/.github/workflows/ci.yml@v6.99.1")])

    def hosted_bundle(self, row, scope):
        files, profiles = {}, {}
        names = row["passedProfiles"] or ["platform-package"]
        for index, name in enumerate(names):
            rid = row["ownerRunId"] if index == 0 else f"{1000+index:032x}"
            owner = rid if index < 2 else f"{1001:032x}"
            env = row["environmentId"] if index == 0 else f"{1101:032x}"
            context = dict(kind="ci",repository=q.PARTIES,workflowRunId=str(row["runId"]), workflowAttempt=1,
                           jobId="integration",runnerKind="github-hosted", operatingSystem="Linux",disposable=True)
            result = dict(schema="hexalith.test-result.v1",policyId=q.POLICY,
                bindings=dict(run=dict(runId=rid,ownerRunId=owner,environmentId=env,role="owner" if index<2 else "attached"),
                    environment=dict(mode="package",executionContext=context,catalog=dict(commit="f"*40),
                                     readiness=dict(status="pending" if row["scenario"]=="startup-cancellation" else "ready")),
                    deadlines=dict(startup=dict(state="populated",effectiveSeconds=600,
                                   override=dict(state="not-overridden"),actualDurationSeconds=60)),
                    candidate=dict(classification="baseline-only"),
                    tool=dict(state="populated",version="6.99.1",name="hexalith-module",contentIdentity=scope["release"]["contentIdentity"])),
                cleanup=dict(disposition="complete",leftoverResourceIds=[],failures=[]), terminal=dict(outcome=row["outcome"]))
            files[name+"/test-result.json"] = q.encode(result)
            profiles[name] = dict(result=name+"/test-result.json",digest=q.digest(q.encode(result)))
            if index < 2:
                cleanup = q.encode(dict(schema="hexalith.module.ci-integration-cleanup.v1", executionContext=context,
                    jobStatus=row["jobStatus"],runId=owner,status="completed",verified=True,outputParsed=True,processExitCode=0,
                    result=dict(runId=owner,outcome=dict(exitCode="Success"),remainingResources=dict(
                        unverified=False,containerIds=[],processIds=[],workspaceIds=[],claimIds=[],discoveryFailures=[]))))
                files[name+"/cleanup-2.json"] = cleanup
                profiles[name].update(finalizer=name+"/cleanup-2.json", cleanupDigest=q.digest(cleanup))
        raw = archive(files)
        row.update(profiles=profiles,reportDigest=profiles[names[0]]["digest"],
                   cleanupDigest=profiles[names[0]]["cleanupDigest"],artifactDigest=q.digest(raw))
        write(self.root/"reports"/(str(row["artifactId"])+".zip"),raw)

    def prepare_reports(self, scope):
        release = scope["release"]
        for repo, tag, sha in ((q.BUILDS, "v6.99.1", "f"*40), (q.PARTIES, "v4.1.1", "d"*40)):
            self.api[f"repos/{repo}/releases/tags/{tag}"] = dict(tag_name=tag, immutable=True, draft=False, prerelease=False)
            self.api[f"repos/{repo}/git/ref/tags/{tag}"] = dict(object=dict(type="commit", sha=sha))
        self.api_run(q.BUILDS, 10, "f"*40, "builds-ci")
        self.api_run(q.BUILDS, 12, "f"*40, "builds-release")
        self.api[f"repos/{q.BUILDS}/contents/{platform.builds_tuple.CATALOG}?ref="+"f"*40] = file_response(b"catalog")
        packages = ["Hexalith.Builds.Evidence.Cli", platform.PACKAGE]
        entries = [dict(id=name, path=f"packages/{name}.6.99.1.nupkg") for name in packages]
        manifest = q.encode(dict(version="6.99.1", sha="f"*40, containers=[], packages=entries))
        payload = archive({"release-manifest.json": manifest, entries[0]["path"]: b"evidence",
                           entries[1]["path"]: (self.root/"module.nupkg").read_bytes()})
        write(self.root/"reports/602.zip", payload)
        self.api[f"repos/{q.BUILDS}/actions/artifacts/602"] = dict(name="release", id=602, digest=q.digest(payload),
            expired=False, workflow_run=dict(id=12, head_sha="f"*40))
        self.api[f"repos/{q.BUILDS}/releases/tags/v6.99.1"].update(published_at="2026-01-01T12:00:00Z",
            body="hexalith-release: " + "f"*40 + "\nhexalith-release-run: 12\nhexalith-release-artifact: 602 " +
            q.digest(payload) + "\nhexalith-release-packages: " + ",".join(packages) + "\nhexalith-release-containers: ")
        self.registration = q.encode(dict(catalogEntry=dict(id=platform.PACKAGE, version="6.99.1",
            packageHashAlgorithm="SHA512", packageHash=release["packageHash"])))
        self.api_run(q.PLATFORM, 19, "e"*40, "tuple-ci")
        workflows = {}
        for name in ("candidate-policy.yml", "candidate-consumer.yml", "ci.yml"):
            self.api[f"repos/{q.BUILDS}/contents/.github/workflows/{name}?ref="+"f"*40] = file_response(name.encode())
            workflows[name] = q.digest(name.encode())
        self.evidence["buildsAdoption"].update(repository=q.BUILDS, tag="v6.99.1", ciRun=10, ciAttempt=1, source="f"*40, workflows=workflows,
            conformance={key: dict(required=3, passed=3, skipped=0, reportDigest=q.digest(key.encode()))
                         for key in ("runner", "issuer", "consumer", "selection", "no-reuse", "attachments",
                                     "deadlines", "withdrawal", "cleanup", "refusals")})
        adoption = self.evidence["buildsAdoption"]
        tests = self.policy["issuers"]["buildsAdoption"]["requiredTests"] = {}
        for group, test in adoption["conformance"].items():
            tests[group] = [f"{group}.{i}" for i in range(3)]
            report = q.encode(dict(scope=release, policyId=q.POLICY,group=group,runId=10,attempt=1,workflows=workflows,
                                   results={key:"passed" for key in tests[group]}))
            write(self.root/"reports"/(group+".json"),report)
            test["reportDigest"] = q.digest(report)
        reference = self.evidence["integrationQualification"]
        reference.update(repository=q.PARTIES, mode="package", classification="reference", configuration="Release",
                         referenceTag="v4.1.1", releasedCommit="d"*40, compositionDigest=q.digest(b"composition"), catalogDigest=q.digest(b"catalog"),
                         imageDigest=q.digest(b"image"), suiteDigest=q.digest(b"suite"), local={}, hosted={})
        number = 0
        for lane, names in (("local", platform.LOCAL), ("hosted", platform.HOSTED)):
            for name in names:
                number += 1
                outcome, retention = names[name] if lane == "local" else (names[name], "not-retained")
                owner, env = f"{number:032x}", f"{number+50:032x}"
                row = dict(scenario=name, scope=scope, verdict="passed", outcome=outcome, retention=retention,
                           foreignUnchanged=True, leftovers=[], cleanup="complete", cleanupVerified=True,
                           remainingResourcesUnverified=False, reportDigest=q.digest(owner.encode()),
                           cleanupDigest=q.digest(env.encode()), startupOverride="not-overridden", startupSeconds=600,
                           actualSeconds=600.1 if name == "startup-timeout" else 60, partialStartup=name == "startup-timeout",
                           cause=name, daprCli=q.digest(b"dapr"), daprd=q.digest(b"daprd"), ownerRunId=owner,
                           environmentId=env, cleanupOwner=owner, cleanupEnvironment=env)
                if lane == "local":
                    report = passing_rows()[name]
                    report["sourceRevision"] = scope["referenceCommit"]
                    for index, run in enumerate(report["runs"]):
                        if run["runId"]:
                            run.update(runId=owner if not index else f"{10000+10*number+index:032x}",environmentId=env,
                                       toolVersion=release["version"],toolContentIdentity=release["contentIdentity"])
                    original = report["runs"][0]
                    row.update(actualSeconds=original["startup"]["actualDurationSeconds"],
                               reportDigest=q.digest(q.encode(report)),cleanupDigest=q.digest(q.encode(original)))
                    write(self.root/"reports"/(name+".json"), q.encode(report))
                else:
                    row.update(repository=q.PARTIES, runner="github-hosted-linux", isolatedFirst=True, finalizer="success",
                               jobStatus=name if name in ("success", "failure") else "cancelled",
                               workflowCommit="f"*40, runId=400+number, attempt=1, artifactId=500+number,
                               artifactDigest=q.digest(str(number).encode()),
                               passedProfiles=["platform-package", "lifecycle-package", "attached-lifecycle-package"] if name=="success" else [])
                    row["workflow"] = ".github/workflows/ci.yml"
                    self.hosted_bundle(row,scope)
                    self.api_run(q.PARTIES, row["runId"], "d"*40, "ci", row["jobStatus"])
                    self.api[f"repos/{q.PARTIES}/actions/artifacts/" + str(row["artifactId"])] = dict(
                        name="hexalith-ci-results", id=row["artifactId"], digest=row["artifactDigest"], expired=False,
                        workflow_run=dict(id=row["runId"], head_sha="d"*40))
                reference[lane][name] = row
        bootstrap = dict(status="completed",candidateAcceptance=False,context=dict(PLATFORM_CANDIDATE_SHA="e"*40,
                         GITHUB_RUN_ID="19",GITHUB_RUN_ATTEMPT="1"))
        raw = archive({"tmp/platform-tuple-bootstrap/bootstrap.json":q.encode(bootstrap)})
        write(self.root/"reports/601.zip", raw)
        self.api[f"repos/{q.PLATFORM}/actions/artifacts/601"] = dict(name="platform-tuple-19-1",id=601, digest=q.digest(raw), expired=False,
                                                                      workflow_run=dict(id=19,head_sha="e"*40))
        self.evidence["platformAcceptance"].update(repository=q.BUILDS, releaseTag="v6.99.1", releaseCommit="f"*40,
            catalogCommit="f"*40, exactSourceCi="success", releaseConclusion="success", immutable=True, published=True,
            releaseRun=12, releaseAttempt=1, releaseManifestDigest=q.digest(manifest), registrationHash=release["packageHash"],
            releaseArtifactId=602, releaseArtifactDigest=q.digest(payload),
            tupleRepository=q.PLATFORM, tupleSource="e"*40, tupleConclusion="success", tupleRun=19, tupleAttempt=1,
            tupleArtifactId=601,tupleDigest=q.digest(raw), referencePin="6.99.1", referenceCatalog="f"*40)

    def issue(self, i):
        kind = q.KINDS[i]
        pin = self.policy["issuers"][kind]
        raw = q.encode(self.evidence[kind])
        pin["evidenceDigest"] = q.digest(raw)
        write(self.root/(kind+".evidence.json"), raw)
        write(self.root/"policy.json", q.encode(self.policy))
        output = self.root/kind
        self.api[q.ACTIVE] = file_response(q.encode(dict(schema="hexalith.tool-publications.v1", records=self.records)))
        # Only the NuGet repository signature is simulated for the synthetic package.
        with patch.object(platform, "verify_signature", return_value=None), patch.object(
                platform, "registration", return_value=self.registration):
            q.issue(kind, (adopt.check, platform.integration, platform.acceptance)[i], output, self.root, self.api.__getitem__)
        raw = (output/"record.json").read_bytes()
        bundle = archive({"record.json": raw, "record.sig": (output/"record.sig").read_bytes()})
        write(self.root/(kind+".zip"), bundle)
        pin["publication"] = dict(artifactId=900+i, digest=q.digest(bundle), recordDigest=q.digest(raw), status="active")
        self.records[kind] = dict(pin["publication"])
        o = pin["origin"]
        repo, rid, source, run = o["repository"], o["repositoryId"], o["source"], o["runId"]
        prefix = f"repos/{repo}/"
        self.api[prefix+"contents/"+o["workflow"]+"?ref="+source] = file_response(kind.encode())
        self.api[prefix+"actions/artifacts/"+str(900+i)] = dict(id=900+i, expired=False, digest=q.digest(bundle),
            name=f"{kind}-{run}-2", workflow_run=dict(id=run, repository_id=rid, head_repository_id=rid, head_sha=source))
        for suffix in ("", "/attempts/2"):
            self.api[prefix+"actions/runs/"+str(run)+suffix] = dict(id=run, run_attempt=2, status="completed",
                conclusion="success", path=o["workflow"], workflow_id=o["workflowId"], head_sha=source,
                head_branch="main", event="workflow_dispatch", repository=dict(full_name=repo, id=rid),
                head_repository=dict(full_name=repo, id=rid))

    def export(self):
        for i in range(3):
            self.issue(i)
        # Independent offline policy matching candidate-consumer/compare.py's synthetic inputs.
        entries = ("Hexalith.Platform.CatalogBuilder", "Hexalith.McpCli", "Hexalith.Memories.Platform.CandidateTests")
        self.policy["candidate"] = dict(repository="Hexalith/Hexalith.Memories", committedRevision="a"*40,
            platformAcceptance=self.records["platformAcceptance"]["recordDigest"],
            entries={name: q.digest(q.encode(name)) for name in entries},
            runtimeConfigSha256=q.digest(q.encode("runtime"))[7:], depsSha256=q.digest(q.encode("deps"))[7:])
        return q.encode(dict(policy=self.policy, records=self.records, api={p:v for p,v in self.api.items()
                             if any(k in p for k in ("Qualification.yml", "Adoption.yml", "Acceptance.yml", "runs/30", "artifacts/90"))},
                             archives={k:b64((self.root/(k+".zip")).read_bytes()) for k in q.KINDS}))


class TestRecords(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.c = Campaign(Path(temp.name))

    def test_rejects_small_rsa_key(self):
        pin = self.c.policy["issuers"]["buildsAdoption"]
        short_key = subprocess.check_output(["openssl", "genrsa", "1024"])
        public = subprocess.check_output(["openssl", "pkey", "-pubout", "-outform", "DER"], input=short_key)
        with patch.dict(pin, key=b64(public)), self.assertRaises(ValueError):
            q.validate_policy(self.c.policy, q.KINDS[:1])

    def test_unsupported_generation(self):
        evidence = self.c.evidence["platformAcceptance"]
        with patch.dict(evidence, releaseTag="v7.1.2",referencePin="7.1.2"), patch.dict(
                evidence["scope"]["release"],version="7.1.2"), self.assertRaisesRegex(ValueError, "major generation"):
            platform.acceptance(evidence,self.c.root,[],self.c.api.__getitem__,{})

    def test_report_substitution(self):
        c = self.c
        for path, i in [("runner.json",0),("owner-finish-hold.json",1),("510.zip",1),("601.zip",2),("602.zip",2)]:
            while len(c.records) < i:
                c.issue(len(c.records))
            file = c.root/"reports"/path
            original = file.read_bytes()
            try:
                file.write_bytes(original+b" ")
                with self.subTest(path=path), self.assertRaises(ValueError):
                    c.issue(i)
            finally:
                file.write_bytes(original)

    def test_different_dispatched_tuple_source(self):
        c = self.c
        evidence = c.evidence["platformAcceptance"]
        path = c.root/"reports/601.zip"
        original = path.read_bytes()
        with zipfile.ZipFile(path) as bundle:
            name, = bundle.namelist()
            raw = archive({name:bundle.read(name).replace(b"e"*40,b"a"*40)})
        try:
            path.write_bytes(raw)
            with patch.dict(c.api[f"repos/{q.PLATFORM}/actions/artifacts/601"], digest=q.digest(raw)), patch.dict(
                    evidence, tupleDigest=q.digest(raw)), self.assertRaises(ValueError):
                platform.acceptance(evidence,c.root,[],c.api.__getitem__,{})
        finally:
            path.write_bytes(original)

    def test_only_exact_packaged_hosts_can_be_accepted(self):
        c = self.c
        c.issue(0)
        c.issue(1)
        evidence = c.evidence["platformAcceptance"]
        pins = evidence["releaseEntries"]
        for changed in ({}, dict(pins, extra=q.digest(b"extra")),
                        *({**pins, name: q.digest(b"changed")} for name in pins)):
            with patch.dict(evidence, releaseEntries=changed), self.assertRaises(ValueError):
                c.issue(2)
            self.assertFalse((c.root/"platformAcceptance").exists())

    def test_release_member_substitution(self):
        c = self.c
        c.issue(0)
        c.issue(1)
        path = c.root/"reports/602.zip"
        with zipfile.ZipFile(path) as bundle:
            files = {name:bundle.read(name) for name in bundle.namelist()}
        package, = [name for name in files if platform.PACKAGE in name]
        with zipfile.ZipFile(io.BytesIO(files[package])) as original:
            members = {name:original.read(name) for name in original.namelist()}
        # Preserve both measured DLLs and change another file in the release build.
        members["tools/net11.0/any/other.dll"] = b"unexpected"
        files[package] = archive(members)
        raw = archive(files)
        path.write_bytes(raw)
        evidence = c.evidence["platformAcceptance"]
        release = c.api[f"repos/{q.BUILDS}/releases/tags/v6.99.1"]
        release["body"] = release["body"].replace(evidence["releaseArtifactDigest"], q.digest(raw))
        c.api[f"repos/{q.BUILDS}/actions/artifacts/602"]["digest"] = q.digest(raw)
        evidence["releaseArtifactDigest"] = q.digest(raw)
        with self.assertRaises(ValueError):
            c.issue(2)
        self.assertFalse((c.root/"platformAcceptance").exists())

    def test_registration_transport(self):
        url = platform.builds_tool_lock.REGISTRATION + "fixture/6.99.1.json"
        with patch.object(platform.urllib.request, "build_opener") as opener:
            response = opener.return_value.open.return_value.__enter__.return_value
            response.status = 200
            response.headers = {"Content-Encoding": "gzip"}
            response.read.return_value = gzip.compress(self.c.registration)
            self.assertEqual(platform.registration(url, 2048), self.c.registration)
            response.read.return_value = gzip.compress(b"x"*2049)
            with self.assertRaises(ValueError):
                platform.registration(url, 2048)
            response.status = 302
            with self.assertRaises(ValueError):
                platform.registration(url, 2048)
            with self.assertRaises(ValueError):
                platform.registration("https://example.invalid/fixture", 2048)

    def test_local_hold_and_hosted_cleanup(self):
        c = self.c
        evidence = c.evidence["integrationQualification"]
        path = c.root/"reports/owner-finish-hold.json"
        original = path.read_bytes()
        report = q.parse(original)
        report["facts"]["holdAdmitted"] = False
        raw = q.encode(report)
        try:
            path.write_bytes(raw)
            with patch.dict(evidence["local"]["owner-finish-hold"], reportDigest=q.digest(raw)), self.assertRaises(ValueError):
                platform.integration(evidence,c.root,[],c.api.__getitem__,{})
        finally:
            path.write_bytes(original)
        row = evidence["hosted"]["success"]
        location = row["profiles"]["lifecycle-package"]
        with zipfile.ZipFile(c.root/"reports/510.zip") as bundle:
            files = {name:bundle.read(name) for name in bundle.namelist()}
        cleanup = q.parse(files[location["finalizer"]])
        cleanup["result"]["remainingResources"]["workspaceIds"] = ["leftover"]
        files[location["finalizer"]] = q.encode(cleanup)
        with zipfile.ZipFile(io.BytesIO(archive(files))) as bundle, patch.dict(
                location, cleanupDigest=q.digest(q.encode(cleanup))), self.assertRaises(ValueError):
            platform.hosted_report(bundle,row,evidence["scope"],set())

    def test_chain(self):
        c = self.c
        for i, mutations in enumerate((
            [('conformance/runner/passed', True), ('conformance/attachments/required', 0), ('workflows/ci.yml', q.digest(b"x"))],
            [('repository', "Hexalith/Hexalith.Memories"), ('classification', "candidate"),
             ('hosted/startup-cancellation/cleanupVerified', False), ('hosted/failure/leftovers', ['resource']),
             ('hosted/success/cleanupOwner', 'other'), ('local/success/scope', {}), ('local/owner-finish-hold/verdict', 'failed'),
             ('local/failure/retention', 'not-retained'), ('local/startup-timeout/actualSeconds', 1)],
            [('referencePin', '6.25.0'), ('published', False), ('tupleSource', '0'*40), ('registrationHash', 'wrong'),
             ('releaseManifestDigest', q.digest(b'other'))],
        )):
            for path, replacement in mutations:
                with self.subTest(path=path):
                    parent = c.evidence[q.KINDS[i]]
                    *parts, key = path.split('/')
                    for part in parts:
                        parent = parent[part]
                    old, parent[key] = parent[key], replacement
                    with self.assertRaises(ValueError):
                        c.issue(i)
                    parent[key] = old
            if i == 1:
                with self.assertRaises(KeyError):
                    c.issue(2)
                self.assertFalse((c.root/"platformAcceptance").exists())
            if i == 2:
                release = c.api[f"repos/{q.BUILDS}/releases/tags/v6.99.1"]
                with patch.dict(release, body=release["body"].replace("f"*40, "e"*40)), self.assertRaises(ValueError):
                    c.issue(2)
                with patch.object(c, "registration", c.registration.replace(b"SHA512", b"SHA256")), self.assertRaises(ValueError):
                    c.issue(2)
                for kind in q.KINDS[:2]:
                    c.records[kind]['status'] = 'revoked'
                    with self.assertRaises(ValueError):
                        c.issue(2)
                    c.records[kind]['status'] = 'active'
                path = c.root/"module.nupkg"
                original = path.read_bytes()
                path.write_bytes(original+b'x')
                with self.assertRaises(ValueError):
                    c.issue(2)
                path.write_bytes(original)
            c.issue(i)
        self.assertEqual(len(c.records), 3)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--export":
        with tempfile.TemporaryDirectory() as temp:
            Path(sys.argv[2]).write_bytes(Campaign(Path(temp)).export()+b"\n")
    else:
        unittest.main()
