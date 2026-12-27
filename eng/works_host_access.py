"""Private host coordinator for the standalone Registry caller. No parity or harness imports."""
import base64
import os
import re
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path

import retained_works_host
import works_host_snapshot as snapshot
from works_verifier_command import _termination_interrupt

# Use the same signed operator, command fences, fleet ownership and rollback as preparation.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "infrastructure/works-registry"))
try:
    import linux_host as host
    import operator_service as decisions
    import prepare
    # Required by the manager and its lazy imports after this path is removed.
    import peers
    import providers
    import recovery
    from operator_service import _canonical, _digest, _hash, _parse, _require, _time
finally:
    sys.path.pop(0)


EXCLUDED = ("QueueWorkItem", "SuspendWorkItem", "ResumeWorkItem", "CompleteWorkItem", "ReportProgress",
            "ReEstimate", "RescheduleWorkItem", "LinkConversation", "CancelWorkItem", "RejectWorkItem",
            "ExpireWorkItem", "AdmitChild", "RecordChildConflict", "ReserveWorkTreeEdge", "AuthorizeChildCreation",
            "AttachWorkTreeEdge", "SpawnChild")
PERMITS = ("task", "task-poll", "calibration-1", "assign", "assign-poll", "claim", "claim-poll",
           "task-page-1", "task-page-2", "task-page-3", "parent", "parent-poll", "parent-page-1",
           "request-child", "request-child-poll", "tree-page-1", "child-page-1")
FORBIDDEN = (*EXCLUDED, "parented", "parented-proof", "OtherDomain", "OtherOperation", "OtherStream",
             "UnrelatedPoll", "OtherTenant")
UNAUTHORIZED = ("ForgedHeader", "OtherSubject", "OtherEnrollment", "WrongIssuer", "WrongAudience", "Expired",
                "MissingSurface", "DuplicateSurface", "Agent", "Service", "ChainedService",
                "AudienceOnly", "Exchange", "Revoked")
CASES = (*PERMITS, *FORBIDDEN, *UNAUTHORIZED)
SUBMITS = {"task": 0, "assign": 0, "claim": 0, "parent": 1, "request-child": 3}
# These retire authority. Each needs its own release, fresh login and independent teardown.
ISOLATED = ("local-other-tenant-submit", "invalid-file", "abandoned-callback", "failed-renewal", "interrupted-publication")
REPORT = "registry-access.json"


def validate_rows(rows, run, start):
    """Match the confidential transcript to the independent EventStore effects, in order."""
    _require(type(rows) is list and len(rows) == len(CASES))
    safe = []
    for index, (case, row) in enumerate(zip(CASES, rows, strict=True), 1):
        changed = SUBMITS.get(case)
        heads = [changed != i for i in range(4)]
        if changed is not None:
            code, decision, counts = 202, 0, (5, 2, 1, 0, 0, 1, 1)
        elif case.endswith("-poll"):
            code, decision, counts = 200, 1, (3, 1, 1, 0, 0, 0, 0)
        elif case in PERMITS:
            code, decision, counts = 200, 2, (0, 0, 0, 1, 1, 0, 0)
        else:
            code, decision = (403 if case in FORBIDDEN else 401), 3
            counts = (int(case == "UnrelatedPoll"), 0, 0, 0, 0, 0, 0)
        keys = ("MetadataReads", "PayloadReads", "StatusReads", "StreamMetadataReads", "StreamReads",
                "Dispatches", "Appends")
        effects = dict(zip(keys, counts, strict=True), Run=run, Start=start, Case=index,
                       Decision=decision, HeadsEqual=heads)
        expected = dict(CaseId=case, Status=code, Effects=effects)
        _require(_canonical(row) == _canonical(expected))
        safe.append({"case": case, "boundary": "gateway", "expected": "permit" if case in PERMITS else "deny",
                     "status": code, "headsEqual": heads, **dict(zip(keys, counts, strict=True))})
    return safe


def _access_inputs(platform, inputs):
    _require(sys.platform == "linux" and inputs.get("WORKS_REGISTRY_TENANT") == decisions._PROPOSAL["tenant"])
    for name in inputs:
        key = name.replace("__", ":").upper()
        if name not in ("WORKS_REGISTRY_BEARER_FILE", "WORKS_REGISTRY_TENANT"):
            _require(not key.startswith(("PLATFORM:", "PLATFORMEVENTSTORE", "WORKSREGISTRY", "WORKS:", "WORKS_", "EVENTSTORE:", "AUTHENTICATION:",
                                         "ASPNETCORE_", "KESTREL:", "REGISTRYBINDING", "HEXALITHWORKS",
                                         "HEXALITHEVENTSTORE", "HEXALITHBUILDS", "CUSTOMAFTER", "CUSTOMBEFORE",
                                         "DAPR_", "ASPIRE_", "CORECLR_", "COR_", "MSBUILD", "OTEL_"))
                     and key not in ("DOTNET_STARTUP_HOOKS", "DOTNET_ADDITIONAL_DEPS", "DOTNET_SHARED_STORE",
                                     "DOTNET_ENVIRONMENT", "LD_PRELOAD", "ARTIFACTSPATH", "USEHEXALITHPROJECTREFERENCES"))
    # Registration creates the mount later. A pre-existing parent is not an owned mount.
    parent = recovery._CUSTODY
    _require(inputs.get("WORKS_REGISTRY_BEARER_FILE") == str(parent / "access")
             and parent.is_absolute() and parent.parent.resolve(strict=True) == parent.parent
             and not os.path.lexists(parent) and not parent.is_relative_to(platform))
    _, files = decisions.preparation_snapshot(False, recovery._OWNER)
    selection, _ = decisions._selection(files, _parse(files["selection.json"])["runId"])
    now = decisions.datetime.now(decisions.UTC)
    register = decisions._register(files, selection)
    # Decision bytes remain opaque until the operator reader verifies every signature.
    for name, card in register.items():
        _require(card["digest"] == _digest(files[name + ".json"]))
    for item in selection["evidence"].values():
        _require(_time(item["validFromUtc"]) <= now < _time(item["expiresAtUtc"]))
    config = host._host_config({"hostDigest": selection["hostDigest"]})
    evidence = Path(config["evidence"])
    _require(host._ROOT == platform and not os.path.lexists(evidence / REPORT))
    for root in map(Path, config["roots"]):
        _require(not evidence.is_relative_to(root) and not root.is_relative_to(evidence))
    for root in [*map(Path, config["roots"]), evidence, platform]:
        _require(not parent.is_relative_to(root) and not root.is_relative_to(parent))
    release = _release(platform, config, selection)
    # No signature helper until the inert checks pass.
    binding, approved = prepare._selection(False)
    _require(approved == selection)
    return binding, selection, config, release


def _release(platform, config, selection):
    """Bind the deployed graph to the signed, stable release. A rehearsal report is never eligible."""
    lock = _parse((platform / "eng/owner-packages.lock.json").read_bytes())
    packages = {}
    for entry in lock["packages"]:
        name = entry["id"]
        if name in ("Hexalith.Works.Server", "Hexalith.Works.Contracts",
                    "Hexalith.EventStore.Gateway", "Hexalith.EventStore.Server"):
            _require(name not in packages and re.fullmatch(r"[1-9][0-9]*[.][0-9]+[.][0-9]+", entry["version"])
                     and not entry["version"].startswith("99.")
                     and len(base64.b64decode(entry["contentHash"], validate=True)) == 64)
            packages[name] = entry
    _require(len(packages) == 4)
    release = _parse(host._private("release.json"))
    _require(set(release) == {"source", "packages", "catalog", "intents", "assemblies"}
             and _digest(_canonical(release)) == selection["evidence"]["source"]["digest"]
             and release["source"] == config["source"] and release["packages"] == packages
             and _hash(release["catalog"]) == selection["evidence"]["catalog"]["digest"]
             and set(release["intents"]) == {*EXCLUDED, "CreateWorkItem", "AssignWorkItem",
                                            "ClaimWorkItem", "RequestChild"}
             and set(release["assemblies"]) == set(packages))
    for digest in (*release["intents"].values(), *release["assemblies"].values()):
        _hash(digest)
    owner = snapshot.registry_owner_identity(platform, snapshot.pinned_owner(platform))
    _require(owner["commit"] == config["source"]["Works"])
    return release


class Caller:
    def __init__(self, binding, selection, release):
        self.binding, self.release = binding, release
        self.launch = {"appHost": "WorksPreviewModel.ComposeStandalone", "configuration": "Release",
                       "writer": "RegistryWriterBuild", "actor": "RegistryPackageBuild",
                       "packageBinding": True, "source": release["source"]}
        self.policy = selection["evidence"]["policy"]["digest"]
        self.reports = []
        self.closed = False
        self.failed = False

    def _installed(self, machine, number):
        data = prepare.verify(machine.resource, number)
        index = number - 1
        for role in ("gateway", "writer"):
            process = recovery._item(data, index, role)["identity"]
            actual = host.facility("observer", "inspect-binding", process=process, processRole=role,
                                   resource=asdict(machine.resource), observer=self.binding["observerRef"])
            expected = {"process": process, "scope": self.binding["scopeRefs"][index], "role": role,
                        "launch": self.launch, "catalog": self.release["catalog"], "intents": self.release["intents"],
                        "assemblies": {k: v for k, v in self.release["assemblies"].items()
                                       if role == "gateway" or k.startswith("Hexalith.Works.")}}
            _require(_canonical(actual) == _canonical(expected))

    def exercise(self, machine, number):
        _require(number == len(self.reports) + 1 and machine.binding == self.binding)
        self._installed(machine, number)
        label = None
        try:
            for command in ("login", "exercise"):
                with recovery.command(machine.resource, command, self.binding,
                                      check_catalog=machine._verify_catalog) as label:
                    result = host.facility("aspire", command, label=label, start=number,
                                           server=machine.server_label, lease=machine.shared["allocation"])
                    if command == "login":
                        _require(result is True)
                # Read only after independent drain, including on an uncertain return.
                if command == "exercise":
                    observed = host.facility("observer", "read-start", label=label, observer=self.binding["observerRef"])
                    _require(_canonical(observed) == _canonical([r["Effects"] for r in result]))
                    rows = validate_rows(result, self.binding["runId"], number)
                data = prepare.verify(machine.resource, number)
                files = [f for f in data["files"] if f["index"] == number - 1]
                _require(len(files) >= (1 if command == "login" else 2) and all(f["published"] for f in files)
                         and not files[-1]["retired"] and all(f["retired"] for f in files[:-1]))
            self._installed(machine, number)
        except BaseException:
            self.failed = True
            if label is not None:
                self._drain()
                _require(host.facility("observer", "reconcile", label=label, observer=self.binding["observerRef"]) is True)
            raise
        self.reports.append({"start": number, "issuer": host._ISSUER, "policy": self.policy,
                             "catalog": self.release["catalog"], "renewed": True, "cases": rows,
                             "local": [{"case": name, "boundary": "local", "result": "incomplete"}
                                       for name in ISOLATED]})

    def _drain(self):
        with recovery.locked() as journal:
            _require(journal.data["binding"] == self.binding)
            recovery._fence(journal)

    def dispose(self, machine):
        # Teardown uses the retained server identity and survives loss of forward access.
        self._drain()
        _require(host.facility("aspire", "dispose", server=machine.server_label) is True)

    def report(self):
        _require(self.closed and not self.failed and len(self.reports) == 2)
        return {"run": self.binding["runId"], "qualifying": False, "cleanup": "verified",
                "starts": self.reports, "requiresSeparateRelease": list(ISOLATED)}


def exercise(platform, inputs):
    binding, selection, config, release = _access_inputs(platform, inputs)
    baseline = snapshot.origin_files(platform)
    with tempfile.TemporaryDirectory() as work, _termination_interrupt() as ready:
        ready()
        retained = retained_works_host.prepare(platform / "eng/retained-works-host",
                                               platform / snapshot.WORKS_OWNER, Path(work) / "retained")
        caller = Caller(binding, selection, release)
        prepare.apply(caller=caller)
        retained_works_host.verify(retained)
        _require(_release(platform, config, selection) == release and snapshot.origin_files(platform) == baseline)
        host._write(Path(config["evidence"]) / REPORT, _canonical(caller.report()))
