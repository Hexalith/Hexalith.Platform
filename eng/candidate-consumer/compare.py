"""Reconcile both historical diagnostic runs and emit a portable synthetic validator vector."""
import base64
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
TICKETS = HERE.parents[1] / "_bmad-output/initiative-platform/tickets"
OBSERVATIONS = TICKETS / "epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-3-14-local-observations.json"
EXTRA = {"Hexalith.McpCli.Abstractions": ["gateway", "model"],
         "Hexalith.Commons.UniqueIds": ["server", "domain"]}


def digest(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(data).hexdigest()


def require(value, name):
    if not value:
        raise ValueError(name)


def inventory(design):
    rows = []
    for row in design["candidate"] + design["released"]:
        name = row["id"]
        loads = [design["processes"][key] for key in row["loads"] + EXTRA.get(name, [])]
        consumers = {item["entry"]: item["role"] for item in loads}
        require(len(consumers) == len(loads), name)
        pin = None
        if "repository" in row:
            pin = dict(ModuleId=name.split(".")[1].lower(), Repository=row["repository"],
                       CommittedRevision=row["commit"], ContentIdentity="sha256:" + row["assemblySha256"])
        rows.append(dict(Id=name, Kind=row["kind"], Version=row.get("version", design["version"]),
                         Consumers=consumers, Project=row.get("project"), Catalog=pin))
    require(len({x["Id"] for x in rows}) == len(rows) == 25, "inventory")
    require(sum(len(x["Consumers"]) for x in rows) == 75, "matrix")
    return rows


def compare(design, history):
    rows = inventory(design)
    tests = design["requiredTestIds"]
    require(tests == sorted(set(tests)) == history["requiredNativeIds"] and tests, "required IDs")
    images = {tag["image"].split("/")[-1].split(":")[0]:
              dict(reference=tag["image"], index=tag["index"], manifest=tag["linuxAmd64"], config=tag["config"])
              for tag in history["tagChecks"]}
    require({v["reference"].split(":")[0]: v["index"] for v in images.values()} ==
            {row["name"]: row["digest"] for row in design["images"]} and len(images) == 2, "images")
    runs = []
    for name in ("services31", "services32"):
        run = history["signedFixtures"][name]
        inputs = run["producerInputs"]
        require(run["passed"] and run["cleanupVerified"] and run["services"], name)
        require(run["trx"] == {test: "Passed" for test in tests}, "individual results")
        require(set(inputs["archiveSha512"]) == {row["id"] for row in design["candidate"]
                                                if row["proof"] == "private-nupkg"}, "archives")
        for package, archive in inputs["archiveSha512"].items():
            require(len(base64.b64decode(archive, validate=True)) == 64, package)
        for pin in images.values():
            container = run["containers"][pin["reference"].split(":")[0]]
            require(container["runLabel"] == inputs["runId"] and container["loaded"] == pin["manifest"], pin["reference"])
        expected = {}
        require(len(run["handoffSha256"]) == len(rows), "members")
        for row in rows:
            member = row["Id"]
            identity = run["handoffSha256"][member]
            require(len(bytes.fromhex(identity)) == 32, member)
            if row["Catalog"]:
                require("sha256:" + identity == row["Catalog"]["ContentIdentity"], member)
            for entry in row["Consumers"]:
                expected.setdefault(entry, {})[member] = identity
                require(run["runnerObserver"].get(entry, {}).get(member) == identity, member + "/" + entry)
        require(expected == run["runnerObserver"], "extra observation")
        require(not run["mismatchesWithAvailableReferences"] and run["requiredLoadsVerified"] == 75, name)
        maps = run["diagnosticProcessMaps"]
        require(set(maps) == set(expected) - {"Hexalith.McpCli"}, "diagnostic entry set")
        for entry, mapped in maps.items():
            require(len(bytes.fromhex(mapped.get(entry, ""))) == 32, entry)
            for member, identity in expected[entry].items():
                require(mapped.get(member) == identity, member + "/" + entry)
        runs.append(dict(name=name, run=inputs["runId"], attempt=inputs["attemptId"], observedMatrixSha256=digest(expected),
                         passed=tests, matched=75, mismatches=[], artifactEvidenceIdentity=run["artifactEvidenceIdentity"],
                         artifactContentIdentities={k: "sha256:" + v for k, v in run["handoffSha256"].items()},
                         privateArchiveSha512=inputs["archiveSha512"], images=run["containers"],
                         diagnosticEntrySha256={entry: mapped[entry] for entry, mapped in maps.items()},
                         missingDiagnosticEntries=["Hexalith.McpCli"]))
    require(runs[0]["run"] != runs[1]["run"] and runs[0]["attempt"] != runs[1]["attempt"], "replayed attempt")
    return rows, images, runs


def vector(design, rows, images):
    """Fixed synthetic identities. Never use these as enrollment or as expected live bytes."""
    tests = design["requiredTestIds"]
    profile = design["profile"]
    entry = Path(profile["entry"]).stem
    content = {r["Id"]: r["Catalog"]["ContentIdentity"] if r["Catalog"] else "sha256:" + digest(r["Id"]) for r in rows}
    support = {v["entry"]: "sha256:" + digest(v["entry"]) for v in design["processes"].values() if v["entry"] not in content}
    released = {r["id"]: r["archiveSha512"] for r in design["released"]}
    support[entry] = content[entry]
    files = ["Directory.Build.props", "Directory.Build.targets", "Directory.Packages.props",
             "tests/Directory.Build.props", "tests/Directory.Packages.props",
             *(f"tests/{entry}/{name}.cs" for name in ("CandidateOperations", "CandidateSession", "IngestSearch"))]
    suite = dict(Profile=profile, Configuration=design["configuration"], RequiredTestIds=tests,
                 ManifestSha256=digest("manifest"), ProjectSha256=digest("project"), Sources={k: digest(k) for k in files},
                 RuntimeConfigSha256=digest("runtime"), DepsSha256=digest("deps"),
                 ReleasedArchives=released, EntryIdentities=support, Images=images)
    inputs = dict(argv=["dotnet", f"/fixture/candidate/release/bin/{entry}/release/{entry}.dll", "--results-directory",
                        "/fixture/native-tests", "--report-xunit-trx", "--report-xunit-trx-filename", "native.trx"],
                  manifestSha256=suite["ManifestSha256"], projectSha256=suite["ProjectSha256"], sources=suite["Sources"],
                  entrySha256=content[entry][7:], runtimeConfigSha256=digest("runtime"), depsSha256=digest("deps"),
                  mappingSha256=digest("mapping"))
    definition = {k: inputs[k] for k in ("manifestSha256", "projectSha256", "sources", "entrySha256")}
    definition.update(profile=profile, requiredSetSha256=digest(tests), mapping=[[*t.rsplit(".", 1), t] for t in tests])
    config = {k: inputs[k] for k in ("argv", "runtimeConfigSha256", "depsSha256", "mappingSha256")}
    config.update(configuration=suite["Configuration"], profile=profile, composition={"id": "memories", "contentIdentity": "sha256:" + "1"*64},
                  catalog={"commit": "f"*40, "instanceId": "fixture-catalog"},
                  isolation=dict(state="populated", syntheticTenantId="tenant", dataIsolationId="data",
                                 resourceScopeId="fixture", catalogScopeId="fixture-catalog"),
                  run=dict(runId="owner", ownerRunId="owner", attemptId="attempt", environmentId="fixture", attemptSequence=1, role="owner"),
                  endpoint=dict(name="dapr-invocation", protocol="http", uri="http://127.0.0.1:18080" + suite["Configuration"]["invocationPrefix"]))
    return dict(scope="synthetic-only", Artifacts=rows, Suite=suite, inputs=inputs, content=content, configuration=config,
                digests=dict(required=digest(tests), suite=digest(definition), configuration=digest(config)))


def report():
    design = json.loads((HERE / "inventory.v1.json").read_bytes())
    history = json.loads(OBSERVATIONS.read_bytes())
    require(hashlib.sha256((HERE / "inventory.v1.json").read_bytes()).hexdigest() == history["inventorySha256"], "design")
    rows, images, runs = compare(design, history)
    fixture = vector(design, rows, images)
    return fixture, dict(scope="historical local diagnostics", candidateAcceptance=False, runs=runs,
                         inventorySha256=history["inventorySha256"], images=images,
                         matrix={row["Id"]: row["Consumers"] for row in rows}, vectors=fixture["digests"],
                         syntheticFixtureSha256=digest(fixture))


if __name__ == "__main__":
    print(json.dumps(report()[1], indent=2))
