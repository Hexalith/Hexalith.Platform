"""Prepare and compare unsigned Works policy worksheets. No signing or activation path."""
import argparse
from contextlib import contextmanager
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parent))
from works_registry_evidence import digest, exact, parse_report, require

HOLD = {"qualifying": False, "publication": "withheld", "allowedActions": []}
ROLES = ("Works", "Builds", "CiCd")
PINS = ("ci", "config", "gitlink", "preparePackage", "prepareParity", "publish", "release")
INPUT_OWNER = {
    name: owner for owner, names in {
        "Works": """works.json package-inputs.json package-action.yml verify-package-inputs.py
                    manifest.json november-rule.md gitlinks g5.json""",
        "Builds": "builds.json report.json comparison.json packs.json ledger",
        "CiCd": """cicd.json render.py Hexalith.Works.yml review.json tree.log render02.sha256
                   dependabot.yml hexalith-ci.json ci.yml qualification.yml release.yml
                   Hexalith.Works.perimeter.json proposal-fixture.json""",
        "EventStore": "provenance.json summary.json signatures.json",
        "Platform": """story-13-18-release-decision.md story-13-18-release-approval-request.md
                       story-13-1-approval-templates.md joined.json""",
    }.items() for name in names.split()
}
BLOCKING = {"coordinator-only", "delivery-only", "manual-ci", "pull_request", "push"}
MANUAL = {"package", "default"}
REFUSED = set("""blank branch caseRef effectiveExtra list missing nightly null packageAlias parity parityAlias
                 rawAlias rawExtra rawMismatch schedule space tag unknown""".split())
MISSING = ("decisionId", "requestDigest", "selectionDigest", "runId", "approverRef", "decisionRef",
           "decidedAtUtc", "validFromUtc", "expiresAtUtc", "revocationRef")
GAPS = {
    "Works": [
        "Identify the policy permitting this five-package scope under the 17 November 2026 publication rule.",
        "Confirm the exact producer graph and release scope. Supply the immutable package action revision.",
        "Supply the immutable verifier and input binding for the computed version and proposed delivery. "
        "The diagnostic fixture and its temporary substitution are not releasable.",
        "Name the release operator and fleet rollback owner. Confirm the plan to exclude older readers.",
    ],
    "Builds": [
        "Supply the enforcing source revision, tree and real pin. The observed catalog lacks enforcement.",
        "Identify trusted source, issuance and check authorities and the protected original artifact route.",
        "Name the release switch owner, operator and rollback owner. Bind revocation and stop procedures.",
    ],
    "CiCd": [
        "Supply immutable renderer and proposed delivery revisions and trees with all seven enforcing pins.",
        "Bind the protected controller and bootstrap revision, environment and evidence route.",
        "Name the delivery operator and rollback owner. Verify the independent nightly and delivery holds.",
    ],
}
TERMS = {
    "Works": {
        "option": "1B",
        "question": "Which applicable policy permits just these five packages before full parity under the "
                    "17 November 2026 rule? If complete qualification applies, withhold publication.",
        "product": "Keep all five on one immutable product and tree. Retain the Platform test reference. "
                   "Platform pins the product before Works selects the later coordinator.",
        "predecessor": "Recheck the highest reachable stable tag and target and the computed successor. "
                       "Stop on tag drift, reuse, a different increment or an existing draft.",
        "inventory": "Require all named tests and zero skips. Require five independent package-only consumers, "
                     "audited graphs, five primary and five symbol archives, DLL, PDB and producer identity.",
        "fleet": "Exclude readers that lose authorization or lack required types before any new writer.",
    },
    "Builds": {
        "option": "2B",
        "question": "Can the exact enforcing release guarantee creation only and single-use original custody?",
        "creation": "Require the exact current main commit and tree, accepted delivery, ordinary green CI and "
                    "one distinct successful package check. Refuse every marked draft, direct completion, "
                    "resumption, retry, older target and nightly request.",
        "issuance": "Use the latest authenticated issuance order. A newer pending, cancelled, failed or "
                    "withdrawn attempt invalidates prior success. Require current authority at every handoff.",
        "custody": "Build once at the computed version. Bind the report, provenance, ZIP, ten original byte "
                   "strings, immutable artifact, ledger, predecessor and producer run and attempt to a distinct "
                   "consuming release. Recheck metadata, download and bytes after waits and before draft and "
                   "publication. Never repack. Stop and revoke on drift, deletion, expiry or lost ownership.",
        "stop": "Invalidate pending decisions and uploads on any change. Hold creation and completion. "
                "Preserve protected evidence and clean only the job-owned private workspace.",
    },
    "CiCd": {
        "option": "3B",
        "question": "Can this full render retain automatic blocking CI and hold parity on every path?",
        "ordinary": "Automatic PRs targeting main and pushes to main stay blocking, including delivery and "
                    "coordinator changes. No path exemptions.",
        "selector": "Require exact case before preparation. Only the default or explicit package-inputs "
                    "choice on manual main can run. Refuse extra inputs, schedules and explicit platform-parity.",
        "permissions": "Qualification workflow and preflight have no grants. Both jobs have contents read only. No inherited "
                       "secrets, registry, Aspire or Dapr for packages. Stage independently and seal original "
                       "artifacts via the protected Builds transport.",
        "parity": "Keep disabled. Preserve explicit parameters, green CI, 180 minutes, Aspire, Dapr, isolated "
                  "SDK 11.0.100, checkout and scratch checks, DOTNET_ROOT_X64, action and coordinator command.",
        "rollback": "Hold central nightly dispatch, automatic delivery, direct release and old drafts. Stop on "
                    "partial application. Roll back only to a separately verified coherent enforcing state. "
                    "Never restore automatic parity or unguarded creation or completion.",
    },
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(value):
    return sha(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())


ERRORS = (ValueError, KeyError, TypeError, IndexError, OSError, AttributeError, RecursionError)


class Gap(ValueError):
    """Only statically assigned binding names and owners may appear in a refusal."""


@contextmanager
def checking(owner, binding):
    try:
        yield
    except Gap:
        raise
    except ERRORS:
        raise Gap(f"Works policy review withheld. owner={owner} binding={binding}") from None


def recorded_creation(data, script, report, transfer, fixture, baseline, detached, hashes):
    """Replay the existing inert create fixture, without issuing or exporting decisions."""
    request = data["request"]
    exact(data, fixtureVersion="99.0.1")
    exact(request, action="compare-create", version="2.3.0")
    exact(request["target"]["proposal"], action=hashes["package-action.yml"],
          dependencies=fingerprint(report["dependencies"]))
    observed = transfer["simulatedAcceptance"]
    revision = fingerprint([baseline, detached])[:40]
    expected = dict(revision=revision, tree=detached, rendered=hashes["qualification.yml"],
                    qualifying=False, publication="withheld")
    require(fixture == expected and fixture["qualifying"] is False, "detached fixture")
    exact(observed, deliveryTree=detached, revision=revision, predecessor=request["predecessor"])
    issue = dict(issued=3, run=11, attempt=2, check=31)
    require(fingerprint(observed["issued"]) == fingerprint(issue), "issued attempt")
    bound = deepcopy(data)
    bound["fixtureVersion"] = request["version"]
    bound["request"]["action"] = "create"
    bound["request"]["target"]["proposal"].update(revision=revision, tree=detached, rendered=expected["rendered"])
    before, after = fingerprint(data), fingerprint(bound)
    require(script.count(before.encode()) == 1, "diagnostic verifier")
    verifier = sha(script.replace(before.encode(), after.encode()))
    exact(report, inputs=after, request=fingerprint(bound["request"]),
          **{key: data[key] for key in ("audit", "restoreAudit", "graphs", "dependencies", "sdk", "serializerProducer")})
    exact(transfer, verifier=verifier, downloads=5)
    require(type(transfer["metadataReads"]) is int and transfer["metadataReads"] >= 10, "metadata checks")
    binding = transfer["binding"]
    exact(binding, **issue, stage=report["attempt"], id=41, releaseRun=20, releaseAttempt=1)
    attempt = UUID(binding["stage"])
    require(attempt.version == 4 and str(attempt) == binding["stage"], "stage identity")
    require(binding["digest"].startswith("sha256:") and digest(binding["digest"][7:]), "artifact checksum")
    # Match the in-memory Builds fixture independently, including its synthetic check and ordinary CI.
    replay = {name: request[name] for name in ("version", "predecessor", "packages", "tests")}
    replay.update(request=report["request"], archives=report["archives"], binding=binding,
                  ci=dict(workflow="ci.yml", run=10, attempt=1, event="push", product=report["product"]),
                  proof=dict(**issue, report=hashes["report.json"], artifact=41, completedAtUtc="2026-12-24T10:02:00Z"))
    exact(transfer, selection=fingerprint(replay))
    return {
        "diagnosticOnly": {"version": data["fixtureVersion"], "inputsSha256": before,
                           "verifierSha256": sha(script)},
        "temporaryCreateOnly": {"version": bound["fixtureVersion"], "inputsSha256": after,
                                "verifierSha256": verifier, "requestSha256": report["request"],
                                "selectionSha256": transfer["selection"], "reportSha256": hashes["report.json"],
                                "comparisonSha256": hashes["comparison.json"]},
        **HOLD,
    }


def check_producer(signed, g5, data, producer):
    successor = g5["loadedAssemblies"]["successor"]
    exact(successor, eventStore="7.6.0", release=producer["commit"])
    pair = {}
    groups = [(g5["integrationBinaries"], {"Admin.Abstractions", "Aspire", "Gateway", "Server", "Testing"}),
              (successor["sha256"], {"Client", "Contracts", "DomainService", "ServiceDefaults"})]
    for loaded, names in groups:
        require({k for k in loaded if k.startswith("Hexalith.EventStore.")} ==
                {"Hexalith.EventStore." + name for name in names}, "loaded inventory")
        for name in names:
            key = "Hexalith.EventStore." + name
            pkg = signed["packages"][key]
            exact(pkg, version="7.6.0", nugetVerify="success", warnings=0)
            exact(pkg["repository"], commit=producer["commit"])
            require(digest(loaded[key]) and pkg["dllSha256"][key + ".dll"] == loaded[key], "loaded DLL")
            if name in ("Gateway", "Server"):
                pair[name] = pkg["archiveSha256"]
            if name == "Contracts":
                require(data["packages"][key + "/7.6.0"] == pkg["archiveSha256"], "Contracts archive")
    return {
        "tree": producer["tree"], "signedArchiveSha256": pair, "testedCases": 159,
        "g5IntegrationDllSha256": {k: v for k, v in g5["integrationBinaries"].items()
                                   if k.startswith("Hexalith.EventStore.")},
        "g5SuccessorLoadedDllSha256": {k: v for k, v in successor["sha256"].items()
                                       if k.startswith("Hexalith.EventStore.")},
    }


def check_joined(joined, report, hashes, signed, event_store, g5):
    """Match both isolated consumer modes to this recording and the independently checked dependencies."""
    deps = report["dependencies"]
    exact(joined, **HOLD, result="passed", writerClearance="withheld", worksReportSha256=hashes["report.json"],
          ledgerSha256=hashes["ledger"], signaturesSha256=hashes["signatures.json"], sdk=report["sdk"],
          catalog=deps["Builds"][0], tool=deps["publishedBuilds"][0],
          negativeControls=["stale-signed-content", "stale-signed-archive", "stale-works-ledger"])
    sources = joined["inputs"]
    exact(sources["works"], revision=report["product"], tree=report["tree"])
    exact(sources["eventstore"], revision=signed["commit"], tree=signed["tree"])
    exact(sources["platform"], revision=deps["Platform"])
    exact(sources["builds"], revision=deps["Builds"][1])
    require(set(sources) == {"works", "eventstore", "builds", "parties", "platform"}
            and all(row["overlaySha256"] == sha(b"") for row in sources.values()), "consumer source overlays")
    require(fingerprint(joined["sourceProjects"]) == "74136ebb5a166558aaaabdd44075833c35bc46ddfbdfb73c17e48290d28a64ce",
            "source project inventory")
    packages = joined["archives"]
    binaries = event_store["g5IntegrationDllSha256"] | event_store["g5SuccessorLoadedDllSha256"]
    require(set(packages) == set(report["consumers"]) | set(binaries), "consumer inventory")
    for name in report["consumers"]:
        dll = report["consumerProofs"][name]["dll"]
        require(digest(dll), "Works runtime")
        exact(packages[name], version=report["version"], assemblySha256=dll,
              archiveSha256=report["archives"][name + "." + report["version"] + ".nupkg"])
    for name, dll in binaries.items():
        pkg = signed["packages"][name]
        exact(packages[name], version=pkg["version"], assemblySha256=dll, archiveSha256=pkg["archiveSha256"],
              contentHash=pkg["archiveSha512"], nugetContentHash=pkg["nugetContentHash"])

    # Match the 13.11 catalog and the reviewed successor test names, including the four added caller cases.
    mode = joined["source"]
    require(mode == joined["package"] and mode["selection"] == joined["prebuildSelection"]
            and mode["selection"]["root"] == joined["catalogDigest"]
            and fingerprint(mode["selection"]) == "589a7d9883775705ddbfc45378d76f9d36b5436d0968cb82a38c46f5807d7138",
            "source and package intent catalog")
    tests = [joined["WorksRegistryStartupTests"], joined["WorksRegistryBindingTests"],
             mode["tests"], joined["prebuildStartup"]]
    require(fingerprint(tests) == "a9e966611640a82657cb8649950fb6ce7a1ae05dd619ac15a1825533cfa446db", "test inventory")
    require(fingerprint(joined["validatedCallerRows"]) == fingerprint(dict(source=[54, 54], package=[54, 54])),
            "caller rows")

    counts = dict(launcher=7, package=4, prebuild=7, source=11, standalone=2, startup=6, writer=8)
    require(set(joined["audit"]) == set(joined["runtime"]) == set(joined["restoreGraphs"]) == set(counts),
            "seven release builds")
    cache = dict(checked=True, audit=report["audit"], restoreAudit=report["restoreAudit"])
    serializer = "Hexalith.PolymorphicSerializations"
    dlls = {serializer: g5["loadedAssemblies"]["successor"]["sha256"][serializer],
            "YamlDotNet": g5["integrationBinaries"]["YamlDotNet"]}
    snapshot = dict(g5Sha256=hashes["g5.json"], extracted=dlls, outputs={})
    selections, paths = {}, {}
    for key, count in counts.items():
        graph, audit = joined["restoreGraphs"][key], joined["audit"][key]
        selections[key] = graph["selected"]
        exact(graph["audit"], enableAudit="true", auditLevel="low", auditMode="all")
        exact(graph["warnings"], allWarningsAsErrors=True)
        exact(audit, advisoryCodes=[], restoreGraphs=count, pages=["vulnerabilities", "base", "update"])
        require(not any(code.startswith("NU19") for code in audit["warningCodes"] + graph["warnings"].get("noWarn", [])),
                "advisory failure")
        for point in ("before", "after"):
            require(audit[point] == cache and audit[point]["checked"] is True, "audit pages")
        runtime = joined["runtime"][key]
        outputs = runtime["after"]["outputs"]
        paths[key] = sorted(outputs)
        exact(runtime, before=snapshot, after=dict(snapshot, outputs=outputs))
        for path, actual in outputs.items():
            require(dlls[Path(path).stem] == actual, "runtime output")
    # These inventories fix the package vs source references and all 14 relative output paths.
    require(fingerprint(selections) == "b11e3a3559f873a06f0f5ef68e7dfbe467dda385fc9840c7ead470a5d008188a"
            and fingerprint(paths) == "8062a0fb733ddab1d0be07dae823eca3ed306f651a63c6f514210c351a899433",
            "restore and runtime inventory")
    return {"reportSha256": hashes["joined.json"], "ledgerSha256": hashes["ledger"],
            "catalogDigest": joined["catalogDigest"], "callerRows": joined["validatedCallerRows"],
            "auditedGraphs": sum(counts.values()), **HOLD}


def check_triggers(triggers):
    require(set(triggers) == BLOCKING | MANUAL | REFUSED, "trigger inventory")
    for event, result in triggers.items():
        require(set(result) == {"blockingCI", "selected"}, "trigger record")
        exact(result, blockingCI=event in BLOCKING, selected=["custom-package-inputs"] if event in MANUAL else [])


def selection(inputs):
    """Bind the independently reviewed offline inputs without importing a simulated grant."""
    raw = {}
    with checking("Platform", "inventory"):
        require(not inputs.is_symlink() and inputs.is_dir(), "input directory")
        for name, owner in INPUT_OWNER.items():
            with checking(owner, name):
                path = inputs / name
                require(not path.is_symlink() and path.is_file(), "regular input")
                raw[name] = path.read_bytes()
                require(raw[name], "empty input")
        require({p.name for p in inputs.iterdir()} == set(INPUT_OWNER), "input inventory")
    hashes = {name: sha(data) for name, data in raw.items()}

    def read(name):
        filename = name + ".json"
        with checking(INPUT_OWNER[filename], filename):
            return parse_report(raw[filename])

    owners, overlays = {}, {}
    for role in ROLES:
        with checking(role, "overlay"):
            record = read(role.lower())
            exact(record, owner=role, **HOLD)
            require(fingerprint(record["changes"]) == record["changesSha256"], "owner overlay")
            overlays[role] = {item["path"]: item["sha256"] for item in record["changes"]}
            require(len(overlays[role]) == len(record["changes"]), "unique inventory")
            owners[role] = {k: record[k] for k in ("baseline", "baselineTree", "uncommittedTree", "changesSha256")}
    works, cicd = owners["Works"], owners["CiCd"]
    product, tree = works["baseline"], works["baselineTree"]
    review, g5, report, transfer = map(read, ("review", "g5", "report", "comparison"))
    with checking("CiCd", "review.json"):
        require({"enforcingRevision", "proposedDelivery"} <= review.keys(), "explicit holds")
        exact(review, **HOLD, product=product, tree=tree, baseline=cicd["baseline"],
              enforcingRevision=None, proposedDelivery=None)
    with checking("Works", "g5.json"):
        exact(g5, **HOLD, product=product, productTree=tree, result="offline-pass", skipped=0,
              writerClearance="withheld", oldReaderExclusion="required", loadedEventStore=["7.0.1", "7.6.0"])
    with checking("Builds", "report-and-handoff"):
        exact(report, product=product, tree=tree, scope="works-package-inputs", qualifying=False, publication="withheld",
              sdk="11.0.100", ledger=hashes["ledger"])
        exact(transfer, version=report["version"], request=report["request"], qualifying=False, publication="withheld")
        exact(transfer["binding"], report=hashes["report.json"], ledger=hashes["ledger"], inputs=report["inputs"])
        exact(transfer["simulatedAcceptance"], product=product, tree=tree, previous=cicd["baseline"],
              rendered=hashes["qualification.yml"], action=hashes["package-action.yml"])
    with checking("Works", "package-inputs-and-consumers"):
        data = read("package-inputs")
        request = data["request"]
        exact(request, purpose="release", policy="works-package-create-only/v1", ref="refs/heads/main",
              predecessor=transfer["predecessor"], version=report["version"], tests=report["tests"])
        exact(request["target"], product=product, tree=tree, delivery=cicd["baseline"], gitlinks=hashes["gitlinks"])
        exact(report["tests"], passed=919, skipped=0,
              sha256="ee53a23208f663e16e7ca8066c7bc8e9a05c40f1612a811c11dff8375eb9e27c")
        names = [e["id"] for e in read("manifest")["packages"]]
        require(len(set(names)) == len(names) == 5 and sorted(names) == request["packages"] == report["consumers"]
                and set(names) == set(report["consumerProofs"]), "five consumers")
        version = request["version"]
        require(json.loads(raw["packs.json"]) == request["packages"], "single pack trace")
        for name in names:
            exact(report["consumerProofs"][name], identity=f"{name}|{version}+{product}")
        require(digest(report["testIds"]), "test IDs")
        archives = {f"{p}.{version}.{suffix}" for p in names for suffix in ("nupkg", "snupkg")}
        require(set(report["archives"]) == archives and all(map(digest, report["archives"].values())) and raw["ledger"] ==
                "".join(f"{h}  {n}\n" for n, h in sorted(report["archives"].items())).encode(), "archive inventory")
    with checking("Builds", "artifact-reuse"):
        stages = transfer["hashes"]
        require(set(stages) == {"collected", "build", "draft", "outcome", "authenticated", "publisher"}
                and all(row == report["archives"] for row in stages.values()), "original bytes")

    with checking("Works", "source-graph"):
        deps = report["dependencies"]
        links = {line.split("\t")[1]: line.split()[2] for line in raw["gitlinks"].decode().splitlines()}
        require(deps == data["dependencies"] and
                {k: links[k] for k in review["works"]["links"]} == review["works"]["links"], "source graph")
        for owner in ("Builds", "CiCd", "EventStore", "Platform", "PolymorphicSerializations"):
            expected = deps[owner] if owner in ("CiCd", "Platform") else deps[owner][1]
            require(links["references/Hexalith." + owner] == expected, "owner gitlink")
        for owner in ("EventStore", "PolymorphicSerializations"):
            version_pin, revision = deps[owner]
            exact(report["sourcePairs"]["references/Hexalith." + owner], releaseVersion=version_pin,
                  sourceRevision=revision)
    signed, producer, provenance = map(read, ("signatures", "summary", "provenance"))
    with checking("EventStore", "producer-and-G5-binaries"):
        exact(producer, **HOLD, distinctPassed=159, failed=0, skips=0, commit=deps["EventStore"][1])
        exact(producer["reportSha256"], signatures=hashes["signatures.json"], provenance=hashes["provenance.json"])
        exact(signed, commit=producer["commit"], tree=producer["tree"], tag="v7.6.0")
        event_store = check_producer(signed, g5, data, producer)
    with checking("Works", "serializer-and-tool"):
        exact(provenance, retainedPlatform=deps["Platform"])
        tool = provenance["retainedTool"]
        exact(tool, verified=True, version=deps["publishedBuilds"][0], commit=deps["publishedBuilds"][1])
        exact(g5["publishedTool"], version=tool["version"])
        exact(g5["serializer"], producer=report["serializerProducer"], version=deps["PolymorphicSerializations"][0],
              source=deps["PolymorphicSerializations"][1])

    with checking("CiCd", "pins-and-transitions"):
        require(review["pins"] == dict.fromkeys(PINS, review["releasedTag"])
                and [review["releasedTag"][1:], review["releasedCommit"]] == deps["Builds"], "seven pins")
        for suite, width in (("transitions", 7), ("fileTransitions", 3)):
            matrix = review[suite]
            require(set(matrix) == {format(n, f"0{width}b") for n in range(2 ** width)}
                    and all(isinstance(row["blocked"], list) and row["blocked"] for row in matrix.values()), "blocked transitions")
    with checking("CiCd", "triggers"):
        check_triggers(review["triggers"])
    with checking("CiCd", "detached-render"):
        require(len(review["held"]) == 6 and all(hashes[Path(k).name] == v for k, v in review["held"].items())
                and raw["render02.sha256"] == "".join(f"{h}  ./{k}\n" for k, h in sorted(review["held"].items())).encode(),
                "held render")
        trees = {row.split()[1]: row.split()[0] for row in raw["tree.log"].decode().splitlines() if "\t" not in row}
        require(trees["Hexalith.Works"] == "9216ca3dd498ad0102f156eb561a690b755364a2"
                and trees["."] == "0edc1e5b0ec4065df21afe26719ee99870b0df95", "measured detached trees")
    with checking("Works", "action-inventory"):
        actions = review["works"]["actions"]
        for path, name in (("scripts/verify-package-inputs.py", "verify-package-inputs.py"),
                           ("scripts/tests/works-package-inputs.json", "package-inputs.json"),
                           (".github/actions/package-inputs/action.yml", "package-action.yml")):
            require(actions[path] == hashes[name] == overlays["Works"][path], "action inventory")
    with checking("CiCd", "renderer-inventory"):
        require(overlays["CiCd"]["tools/render.py"] == hashes["render.py"]
                and overlays["CiCd"]["setup/Hexalith.Works.yml"] == hashes["Hexalith.Works.yml"], "renderer inventory")
    with checking("Builds", "recorded-creation"):
        comparison = recorded_creation(data, raw["verify-package-inputs.py"], report, transfer,
                                       read("proposal-fixture"), cicd["baseline"], trees["Hexalith.Works"], hashes)
    with checking("Platform", "joined.json"):
        comparison["joinedConsumers"] = check_joined(read("joined"), report, hashes, signed, event_store, g5)
    return {
        "packageVerifierRevision": None, "offlineComparison": comparison,
        "product": product, "tree": tree, "manifestSha256": hashes["manifest.json"], "gitlinks": links,
        "retainedPlatform": deps["Platform"], "laterCoordinator": "separate after Platform pins Works",
        "packages": dict.fromkeys(names, version), "highestReachableStable": transfer["predecessor"],
        "testInventory": report["tests"], "independentConsumers": report["consumers"], "packageActionRevision": None,
        "dependencies": deps, "publishedToolArchiveSha256": tool["archiveSha256"],
        "eventStore": event_store,
        "serializer": g5["serializer"], "oldReaderExclusion": "required", "writerClearance": "withheld",
        "offlineSourceInventories": owners, "enforcingBuildsRevision": None, "enforcingBuildsTree": None,
        "enforcingPin": None, "releaseSwitchOwner": None, "trustedIssuerRefs": None, "artifactRouteRef": None,
        "localAcceptedDeliveryComparison": {"revision": cicd["baseline"], "tree": cicd["baselineTree"],
                                            "filesSha256": review["accepted"]},
        "proposedDelivery": {"revision": None, "tree": None, "rendererRevision": None,
                             "rendererTree": None, "protectedControllerRef": None, "bootstrapRevision": None,
                             "detachedFilesTree": trees["Hexalith.Works"], "detachedBundleTree": trees["."],
                             "rendererSha256": hashes["render.py"], "setupSha256": hashes["Hexalith.Works.yml"],
                             "detachedFilesSha256": review["held"], "observedNonEnforcingPins": review["pins"],
                             "requiredPins": dict.fromkeys(PINS), "diagnosticActionFilesSha256": actions},
        "offlineEvidenceSha256": hashes,
    }


def worksheets(selected):
    scope = {
        "schemaVersion": 1, "purpose": "release", "repository": "Hexalith/Hexalith.Works",
        "policy": "works-package-create-only/v1", "applicablePreParityPolicyRef": None,
        "runId": None, "targetEnvironmentRef": None, "operators": dict.fromkeys(ROLES),
        "rollbackOwners": dict.fromkeys(ROLES), "ref": "refs/heads/main",
        "checks": {"ordinary": {"workflow": "ci.yml", "job": "ci", "events": ["push", "workflow_dispatch"]},
                   "package": {"workflow": "qualification.yml", "job": "custom-package-inputs",
                               "event": "workflow_dispatch", "selector": "package-inputs", "issuer": "github-actions"}},
        "production": "Exact current main push CI and complete qualification remain mandatory.",
        "transition": "Hold nightly, direct and automated delivery until a protected controller and bootstrap "
                      "enforce the same stop. Invalidate this entire set on any change.",
        "limits": "Policy review only. No action, release, delivery, writer, parity, race or production permission. "
                  "Require fresh permission per future action. Keep the existing readiness hold.",
        "questions": TERMS, "offlineSelectionSha256": fingerprint(selected), **HOLD,
    }
    link = {"offlineRequestSha256": fingerprint(scope), "offlineSelectionSha256": fingerprint(selected)}
    common = ["Provide the common protected reservation, environment and exact role assignments.",
              "Resolve all three owner lists before computing the protected request and selection digests.",
              "Obtain separate current authenticated decisions and independent review. Hold on any change."]
    files = {"proposal.json": {**HOLD, **link, "offlineRequest": scope, "offlineSelection": selected},
             "gaps.json": {**HOLD, **link, "common": common, "owners": GAPS, "protectedFields": list(MISSING)}}
    for owner in ROLES:
        envelope = {**dict.fromkeys(MISSING), "role": owner, "schemaVersion": 1, "purpose": "release",
                    "disposition": "WITHHELD", "dependencies": [], "allowedActions": []}
        files[f"{owner.lower()}-release-request.json"] = {
            **HOLD, **link, "status": "INCOMPLETE", "unsigned": True, "envelope": envelope,
            "commonProposal": "proposal.json", "scope": TERMS[owner], "ownerGaps": GAPS[owner],
            "commonGaps": common, "repository": scope["repository"], "policy": scope["policy"],
            "product": selected["product"], "tree": selected["tree"], "packages": selected["packages"],
            "highestReachableStable": selected["highestReachableStable"],
            "checks": scope["checks"], "ref": scope["ref"], "operatorRef": None, "rollbackOwnerRef": None,
            "targetEnvironmentRef": None, "applicablePolicyRef": None, "limits": scope["limits"],
            "bindings": {key: selected[key] for key in {
                "Works": ("testInventory", "independentConsumers", "retainedPlatform", "oldReaderExclusion",
                          "dependencies", "manifestSha256", "packageActionRevision", "packageVerifierRevision",
                          "offlineComparison"),
                "Builds": ("enforcingBuildsRevision", "enforcingBuildsTree", "enforcingPin", "releaseSwitchOwner",
                           "trustedIssuerRefs", "artifactRouteRef", "dependencies", "offlineComparison"),
                "CiCd": ("localAcceptedDeliveryComparison", "proposedDelivery", "artifactRouteRef"),
            }[owner]},
        }
    return files


def render(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def compare(directory, files):
    require(not directory.is_symlink() and {p.name for p in directory.iterdir()} == set(files), "request inventory")
    for name, value in files.items():
        path = directory / name
        require(not path.is_symlink() and path.is_file() and path.read_bytes() == render(value), "stale request")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Works policy review withheld. owner=Platform binding=arguments\n")


def main():
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--expected", help="Independent current offline request SHA-256, never read from a card")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--measure", action="store_true")
    mode.add_argument("--export", type=Path)
    mode.add_argument("--check", type=Path)
    options = [item.split("=", 1)[0] for item in sys.argv[1:] if item.startswith("--")]
    if len(options) != len(set(options)):
        parser.error("duplicate option")
    args = parser.parse_args()
    if args.measure and args.expected is not None:
        parser.error("unexpected expectation")
    try:
        files = worksheets(selection(args.inputs))
        request = files["proposal.json"]["offlineRequestSha256"]
        if not args.measure:
            require(request == args.expected, "independent current proposal")
            if args.check:
                compare(args.check, files)
            else:
                require(not args.export.exists() and not args.export.is_symlink(), "new output")
                with tempfile.TemporaryDirectory(dir=args.export.parent) as temp:
                    packet = Path(temp) / "pending"
                    packet.mkdir(mode=0o700)
                    for name, value in files.items():
                        (packet / name).write_bytes(render(value))
                    compare(packet, files)
                    packet.rename(args.export)
        print(json.dumps({**HOLD, "status": "INCOMPLETE", "offlineRequestSha256": request,
                          "offlineSelectionSha256": files["proposal.json"]["offlineSelectionSha256"]}))
    except Gap as gap:
        sys.exit(str(gap))
    except ERRORS:
        sys.exit("Works policy review withheld. owner=Platform binding=proposal-or-worksheets")


if __name__ == "__main__":
    main()
