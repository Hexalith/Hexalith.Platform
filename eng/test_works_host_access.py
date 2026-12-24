"""Non-listening entry, authenticated preparation and independent observation tests."""
import base64
import copy
import io
import json
import os
import subprocess
import sys
import unittest
from contextlib import ExitStack, contextmanager, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import verify_works_host as verifier
import works_host_access as access

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "infrastructure/works-registry"))
try:
    from test_prepare import machine
    from test_recovery import publish
    from decision_fixtures import RUN, write
    import enrollment
    import linux_host as host
    import operator_service as decisions
    import providers
    import recovery
finally:
    sys.path.pop(0)


def transcript(number):
    rows = []
    for i, name in enumerate(access.CASES, 1):
        changed = {1: 0, 4: 0, 6: 0, 11: 1, 14: 3}.get(i)
        if changed is not None:
            code, decision, metadata, payload, status = 202, 0, 5, 2, 1
        elif i in (2, 5, 7, 12, 15):
            code, decision, metadata, payload, status = 200, 1, 3, 1, 1
        elif i <= 17:
            code, decision, metadata, payload, status = 200, 2, 0, 0, 0
        else:
            code, decision, metadata, payload, status = (403 if i <= 40 else 401), 3, int(i == 39), 0, 0
        rows.append(dict(CaseId=name, Status=code, Effects=dict(Run=RUN, Start=number, Case=i, Decision=decision,
            MetadataReads=metadata, PayloadReads=payload, StatusReads=status, StreamMetadataReads=int(decision == 2),
            StreamReads=int(decision == 2), Dispatches=int(decision == 0), Appends=int(decision == 0),
            HeadsEqual=[target != changed for target in range(4)])))
    return rows


@contextmanager
def isolated(fault=None):
    with machine() as vm, ExitStack() as stack:
        sample = vm.first.sample
        root = host._ROOT
        lock = root / "eng/owner-packages.lock.json"
        lock.parent.mkdir()
        packages = {key: dict(id=key, version="1.0.1", contentHash=base64.b64encode(bytes(64)).decode()) for key in
                    ("Hexalith.Works.Server", "Hexalith.Works.Contracts", "Hexalith.EventStore.Gateway", "Hexalith.EventStore.Server")}
        write(lock, {"packages": list(packages.values())})
        release = dict(source=vm.config["source"], packages=packages, catalog=sample.selection["evidence"]["catalog"]["digest"],
                       intents={k: decisions._digest(k.encode()) for k in (*access.EXCLUDED, "CreateWorkItem", "AssignWorkItem",
                                "ClaimWorkItem", "RequestChild")}, assemblies={k: decisions._digest(k.encode()) for k in packages})
        write(vm.base / "host/release.json", release)
        sample.selection["evidence"]["source"]["digest"] = decisions._digest(decisions._canonical(release))
        sample.write_inputs()
        sample.approve()
        stack.enter_context(patch.object(verifier, "__file__", str(root / "eng/verify_works_host.py")))
        stack.enter_context(patch.object(access.snapshot, "origin_files", return_value={}))
        stack.enter_context(patch.object(access.snapshot, "pinned_owner", return_value="5" * 40))
        stack.enter_context(patch.object(access.snapshot, "registry_owner_identity", return_value={"commit": "5" * 40}))
        stack.enter_context(patch.object(access.retained_works_host, "prepare", return_value={}))
        stack.enter_context(patch.object(access.retained_works_host, "verify", return_value=True))
        stack.enter_context(patch.dict(os.environ, {"WORKS_REGISTRY_TENANT": "sdk415-tree-q131-01",
            "WORKS_REGISTRY_BEARER_FILE": str(recovery._CUSTODY / "access")}, clear=True))
        stack.enter_context(patch.object(sys, "argv", ["verify_works_host.py", "--registry-access-only"]))
        calls = []
        def facility(provider, action, **args):
            if "WORKS_REGISTRY_BEARER_FILE" in os.environ or str(recovery._CUSTODY / "access") in str(args):
                raise AssertionError("caller path escaped")
            if action.startswith("prepare-"):
                vm.launch = args["selection"]["standalone"]
            if action == "inspect-binding":
                role = args["processRole"]
                return dict(process=args["process"], role=role, launch=vm.launch, catalog=release["catalog"],
                    scope=sample.selection["scopeRefs"][vm.active.number - 1], intents=release["intents"],
                    assemblies={k: v for k, v in release["assemblies"].items() if role == "gateway" or k.startswith("Hexalith.Works.")})
            if action in ("login", "exercise"):
                vm.admit(args["label"], action, args["server"])
                calls.append((action, vm.active.number))
                try:
                    providers.authorize_apphost()
                except ValueError:
                    pass
                else:
                    raise AssertionError("Unexpected AppHost admission")
                selected = vm.active.resource
                if action == "login":
                    assert enrollment.selection(RUN).Number == vm.active.number
                    vm.active.login()
                assert enrollment.read_registry_start(selected.EnrollmentId, selected.RealmInstance, vm.active.session, run_id=RUN)
                assert enrollment.read_registry_start(selected.RealmInstance, selected.EnrollmentId, run_id=RUN) is None
                publish(vm.active)
                if action == "login":
                    return True
                if fault == "lost":
                    raise TimeoutError("private-canary")
                if fault == "cancel":
                    raise KeyboardInterrupt
                if fault == "unavailable":
                    return {"outcome": "accepted-status-unavailable"}
                return transcript(vm.active.number)
            if action in ("read-start", "reconcile", "dispose"):
                assert not vm.outstanding and providers._journal()["flight"] is None
            if action == "read-start":
                observed = [row["Effects"] for row in transcript(vm.active.number)]
                if fault == "disconnect":
                    raise OSError("private-canary")
                if fault == "missing":
                    del observed[3]["Dispatches"]
                return observed
            if action in ("dispose", "reconcile"):
                calls.append((action, vm.active.number))
                return fault != "cleanup"
            return vm.facility(provider, action, **args)

        def observe(binding, action, label, identity=None):
            if label.get("kind") == "access":
                return vm.active.host.call(binding, action, label, identity)
            return vm.call(binding, action, label, identity)
        stack.enter_context(patch.object(host, "facility", autospec=True, side_effect=facility))
        stack.enter_context(patch.object(recovery, "_call", observe))
        spies = [stack.enter_context(patch.object(verifier, method, side_effect=AssertionError))
                 for method in ("run_registry", "run_verification", "run_owned")]
        yield vm, calls
        for spy in spies:
            spy.assert_not_called()
        assert not list(vm.base.rglob("*.xml"))


class StandaloneAccessTests(unittest.TestCase):
    def test_clean_interpreter_resolves_protected_manager_dependencies(self):
        subprocess.run([sys.executable, "-B", "-c",
                        "import works_host_access, peers, providers, enrollment, recovery"],
                       cwd=Path(access.__file__).parent, check=True)

    def test_signed_starts_one_server_and_no_harness(self):
        with isolated() as (vm, calls):
            self.assertEqual(verifier.main(), 0)
            self.assertEqual(vm.server_actions, ["PrepareAsync", "RestartAsync"])
            self.assertEqual(calls, [("login", 1), ("exercise", 1), ("login", 2), ("exercise", 2), ("dispose", 2)])
            self.assertEqual(vm.effects.count(("created", "server")), 1)
            self.assertEqual(providers._journal()["phase"], "closed")
            self.assertFalse(recovery._CUSTODY.exists())
            report = json.loads((vm.base / "evidence" / access.REPORT).read_bytes())
            self.assertEqual([len(s["cases"]) for s in report["starts"]], [54, 54])
            self.assertEqual(report["cleanup"], "verified")
            self.assertNotIn(str(vm.base), str(report))
            self.assertFalse(report["qualifying"])
            for start in report["starts"]:
                self.assertEqual([row["case"] for row in start["local"]], list(access.ISOLATED))
                self.assertTrue(all(row["result"] == "incomplete" for row in start["local"]))

    def test_no_retry_or_handoff_after_ambiguity_or_unconfirmed_cleanup(self):
        for fault in ("lost", "cancel", "disconnect", "missing", "unavailable", "cleanup"):
            with self.subTest(fault=fault), isolated(fault) as (vm, calls), redirect_stdout(io.StringIO()) as log:
                self.assertEqual(verifier.main(), 1)
                self.assertEqual(calls.count(("exercise", 1)), 1)
                if fault != "cleanup":
                    self.assertIn(("reconcile", 1), calls)
                    self.assertNotIn(("login", 2), calls)
                self.assertIn("dispose", [kind for kind, _ in calls])
                self.assertNotIn("private-canary", log.getvalue())
                self.assertFalse((vm.base / "evidence" / access.REPORT).exists())
                self.assertIn(providers._journal()["phase"], ("closed", "quarantine"))

    def test_no_child_on_unsafe_inputs_or_stale_evidence(self):
        with isolated() as (vm, calls), redirect_stdout(io.StringIO()):
            for name, value in [("WORKS_REGISTRY_TENANT", ""), ("WORKS_REGISTRY_TENANT", "sdk415-tree-other"),
                                ("WORKS_REGISTRY_BEARER_FILE", str(vm.base / "build/access")),
                                ("WORKS_REGISTRY_BEARER_FILE", str(vm.base / "evidence/access")),
                                ("WORKS_REGISTRY_BEARER_FILE", "relative"), ("WORKS_REGISTRY_EXTRA", "bad"),
                                ("Platform:Works:SyntheticIdentity", "true"), ("Platform__FoldersProbe__Enabled", "true"),
                                ("DOTNET_STARTUP_HOOKS", "private-canary"), ("WorksRegistryPackageBinding", "true")]:
                with self.subTest(name=name), patch.dict(os.environ, {name: value}), patch.object(subprocess, "Popen") as spy:
                    self.assertEqual(verifier.main(), 1)
                    spy.assert_not_called()
            recovery._CUSTODY.mkdir(mode=0o700)
            with patch.object(subprocess, "Popen") as spy:
                self.assertEqual(verifier.main(), 1)
                self.assertFalse((recovery._CUSTODY / "access").exists())
                spy.assert_not_called()
            recovery._CUSTODY.rmdir()
            sample = vm.first.sample
            sample.selection["evidence"]["g5"]["expiresAtUtc"] = "2031-01-02T10:01:00Z"
            sample.write_inputs()
            sample.approve()
            with patch.object(subprocess, "Popen") as spy:
                self.assertEqual(verifier.main(), 1)
                (sample.current / "execute.json").unlink()
                self.assertEqual(verifier.main(), 1)
                spy.assert_not_called()
            self.assertEqual(calls, [])
            self.assertEqual(vm.effects, [])

    def test_standalone_checks_card_signatures_before_parsing(self):
        with isolated() as (vm, calls), redirect_stdout(io.StringIO()):
            sample = vm.first.sample
            path = sample.current / "execute.json"
            data = path.read_bytes() + b" "
            write(path, data)
            sample.decisions["execute"]["digest"] = decisions._digest(data)
            sample.publish()
            with patch.object(decisions, "_parse", wraps=decisions._parse) as parser, \
                    patch.object(access, "_parse", wraps=access._parse) as helper:
                self.assertEqual(verifier.main(), 1)
                for purpose in decisions._ROLES:
                    card = (sample.current / (purpose + ".json")).read_bytes()
                    self.assertNotIn(card, [c.args[0] for p in (parser, helper) for c in p.call_args_list])
            self.assertFalse(calls)
            self.assertFalse(vm.effects)

    def test_rehearsal_release_or_missing_adapter_cannot_admit_a_child(self):
        with isolated() as (vm, calls), redirect_stdout(io.StringIO()):
            path = vm.base / "host/release.json"
            original = json.loads(path.read_bytes())
            with patch.object(subprocess, "Popen") as spy:
                for key in ("intents", "packages", "assemblies", "source"):
                    release = copy.deepcopy(original)
                    release[key].popitem()
                    write(path, release)
                    self.assertEqual(verifier.main(), 1)
                write(path, original)
                lock = host._ROOT / "eng/owner-packages.lock.json"
                packages = json.loads(lock.read_bytes())
                packages["packages"][0]["version"] = "99.0.1"
                write(lock, packages)
                self.assertEqual(verifier.main(), 1)
                spy.assert_not_called()
            self.assertFalse(calls)
            self.assertFalse(vm.effects)

    def test_observer_must_cover_every_row_without_coercion_or_payload(self):
        self.assertEqual(recovery._CALLER_SECONDS["exercise"], 30 * (len(access.CASES) + 1))
        rows = transcript(1)
        for key in ("MetadataReads", "PayloadReads", "StatusReads", "StreamReads", "StreamMetadataReads",
                    "Dispatches", "Appends", "HeadsEqual", "private-canary"):
            for value in (None, True, 1):
                bad = copy.deepcopy(rows)
                bad[-1]["Effects"][key] = value
                with self.assertRaises(ValueError):
                    access.validate_rows(bad, RUN, 1)
        for bad in (rows[:-1], rows[::-1], rows + rows, transcript(2)):
            with self.assertRaises(ValueError):
                access.validate_rows(bad, RUN, 1)
