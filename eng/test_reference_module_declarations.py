"""Regression tests for scripts/test-reference-module-declarations.py.

Ensures every validation check uses explicit raises (never ``assert``) so
checks remain enforced when Python runs with ``-O`` / ``-OO``.
"""

from __future__ import annotations

import ast
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/test-reference-module-declarations.py"
PRODUCTION_ACL = ROOT / "references/Hexalith.EventStore/deploy/dapr/accesscontrol.yaml"
TENANTS_ACL = ROOT / "references/Hexalith.Tenants/deploy/dapr/accesscontrol.eventstore.yaml"
MANIFEST_PATHS = [
    ROOT / f"references/Hexalith.{name}/module/hexalith.module-manifest.v2.json"
    for name in ("EventStore", "Memories", "Tenants")
]


def _baseline_reference_documents() -> list[dict]:
    """Load the three current pinned owner declarations verbatim."""
    return [json.loads(path.read_text(encoding="utf-8")) for path in MANIFEST_PATHS]


def _run_optimized(code: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-O", "-B", "-c", code, str(SCRIPT), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )


class ReferenceModuleDeclarationsCheckerTests(unittest.TestCase):
    def test_checker_contains_no_assert_statements(self) -> None:
        tree = ast.parse(SCRIPT.read_text(encoding="utf-8"), filename=str(SCRIPT))
        asserts = [
            (node.lineno, ast.unparse(node))
            for node in ast.walk(tree)
            if isinstance(node, ast.Assert)
        ]
        self.assertEqual(asserts, [], f"Found ast.Assert statements stripped under python -O: {asserts}")
        require_calls = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "require"
        ]
        self.assertGreaterEqual(len(require_calls), 119)

    def test_require_helper_enforces_checks_and_preserves_args_under_python_O(self) -> None:
        driver = """
import importlib.util, sys
if __debug__:
    raise SystemExit("Expected python -O (__debug__ must be False)")
spec = importlib.util.spec_from_file_location("ref_decl", sys.argv[1])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

mod.require(True)
mod.require(1, "unused")

try:
    mod.require(False)
except AssertionError as exc:
    if exc.args != ():
        raise SystemExit(f"Expected empty args, got {exc.args!r}")
else:
    raise SystemExit("require(False) did not raise under -O")

try:
    mod.require(False, "explicit detail")
except AssertionError as exc:
    if exc.args != ("explicit detail",):
        raise SystemExit(f"Expected single detail arg, got {exc.args!r}")
else:
    raise SystemExit("require(False, detail) did not raise under -O")

payload = [{"source": "a.json", "field": "$"}]
try:
    mod.require(False, payload)
except AssertionError as exc:
    if exc.args != (payload,) or exc.args[0] is not payload:
        raise SystemExit(f"Expected exact payload arg, got {exc.args!r}")
else:
    raise SystemExit("require(False, payload) did not raise under -O")

try:
    mod.require(False, None)
except AssertionError as exc:
    if exc.args != (None,):
        raise SystemExit(f"Expected (None,), got {exc.args!r}")
else:
    raise SystemExit("require(False, None) did not raise under -O")
"""
        for opt_flag in ("-O", "-OO"):
            with self.subTest(flag=opt_flag):
                result = subprocess.run(
                    [sys.executable, opt_flag, "-B", "-c", driver, str(SCRIPT)],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    check=False,
                    timeout=60,
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_optimized_process_enforces_all_acl_checks_and_refuses_mutations(self) -> None:
        production_acl = PRODUCTION_ACL.read_text(encoding="utf-8")
        api_prefix, marker, after_api = production_acl.partition("      - appId: tenants-api\n")
        self.assertTrue(marker)
        api_body, domain_marker, domain_body = after_api.partition("      - appId: tenants\n")
        self.assertTrue(domain_marker)

        mutations = {
            "comment-only deny": production_acl.replace(
                "defaultAction: deny  # Deny-by-default security posture (D4, AC #4)",
                "defaultAction: allow  # defaultAction: deny",
                1,
            ),
            "tab indentation": production_acl.replace("    defaultAction: deny", "\tdefaultAction: deny", 1),
            "yaml anchor": production_acl.replace("appId: tenants", "appId: &anchor tenants", 1),
            "duplicate field": production_acl.replace(
                "    defaultAction: deny", "    defaultAction: deny\n    defaultAction: deny", 1
            ),
            "duplicate spec": production_acl + "\nspec:\n  accessControl:\n    defaultAction: allow\n",
            "duplicate accessControl": production_acl + "\n  accessControl:\n    defaultAction: allow\n",
            "caller namespace drift": (
                api_prefix
                + marker
                + api_body.replace('namespace: "{env:DAPR_NAMESPACE|hexalith}"', 'namespace: "other"', 1)
                + domain_marker
                + domain_body
            ),
            "caller trust-domain drift": (
                api_prefix
                + marker
                + api_body.replace('trustDomain: "{env:DAPR_TRUST_DOMAIN|hexalith.io}"', 'trustDomain: "other"', 1)
                + domain_marker
                + domain_body
            ),
            "extra caller": production_acl
            + (
                "      - appId: unexpected-caller\n"
                "        defaultAction: deny\n"
                '        trustDomain: "{env:DAPR_TRUST_DOMAIN|hexalith.io}"\n'
                '        namespace: "{env:DAPR_NAMESPACE|hexalith}"\n'
                "        operations:\n"
                "          - name: /ready\n"
                "            httpVerb: ['GET']\n"
                "            action: allow\n"
            ),
            "widened admin rule": production_acl.replace(
                "httpVerb: ['GET', 'POST', 'PUT']", "httpVerb: ['GET', 'POST', 'PUT', 'DELETE']", 1
            ),
            "resource kind drift": production_acl.replace("kind: Configuration", "kind: Service", 1),
            "resource name drift": production_acl.replace("  name: accesscontrol\n", "  name: other\n", 1),
        }

        with tempfile.TemporaryDirectory(prefix="ref-decl-acl-") as temp_dir:
            payload_path = Path(temp_dir) / "acl-cases.json"
            payload_path.write_text(
                json.dumps({"valid": production_acl, "mutations": mutations}),
                encoding="utf-8",
            )
            driver = """
import importlib.util, json, pathlib, sys
if __debug__:
    raise SystemExit("Expected python -O (__debug__ must be False)")
spec = importlib.util.spec_from_file_location("ref_decl", sys.argv[1])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

cases = json.loads(pathlib.Path(sys.argv[2]).read_text(encoding="utf-8"))
mod.inspect_acl(cases["valid"])

for name, mutated in cases["mutations"].items():
    if mutated == cases["valid"]:
        raise SystemExit(f"Mutation {name!r} did not alter ACL")
    try:
        mod.inspect_acl(mutated)
    except AssertionError:
        pass
    else:
        raise SystemExit(f"Mutation {name!r} escaped inspect_acl under python -O")
"""
            result = _run_optimized(driver, str(payload_path))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_optimized_process_enforces_inventory_materialization_and_validated_documents(self) -> None:
        baseline = _baseline_reference_documents()
        mutations: dict[str, list[dict]] = {}

        def add_mutation(label: str, mutator) -> None:
            variant = copy.deepcopy(baseline)
            mutator(variant)
            mutations[label] = variant

        add_mutation(
            "stale 6-server inventory",
            lambda docs: docs[1]["modules"][0]["identity"].update(
                servers=[
                    server for server in docs[1]["modules"][0]["identity"]["servers"]
                    if server["appId"] != "memories-domain-service"
                ]
            ),
        )
        add_mutation(
            "extra server",
            lambda docs: docs[1]["modules"][0]["identity"]["servers"].append(
                {
                    "id": "extra",
                    "appId": "memories-extra",
                    "resourceId": "memories-extra",
                    "enabled": True,
                    "required": False,
                }
            ),
        )
        add_mutation(
            "unexpected eventstore task",
            lambda docs: docs[0]["modules"][0]["lifecycle"]["tasks"].append({"name": "unexpected-task"}),
        )
        add_mutation(
            "missing tenants synthetic task",
            lambda docs: docs[2]["modules"][0]["lifecycle"]["tasks"].clear(),
        )
        add_mutation(
            "extra tenants task",
            lambda docs: docs[2]["modules"][0]["lifecycle"]["tasks"].append({"name": "unexpected-task"}),
        )
        add_mutation(
            "missing readiness",
            lambda docs: docs[0]["modules"][0]["lifecycle"]["readiness"].clear(),
        )
        add_mutation(
            "wrong dependency",
            lambda docs: docs[0]["modules"][0]["identity"]["dependencies"].append("tenants"),
        )
        add_mutation(
            "extra secret",
            lambda docs: docs[0]["modules"][0]["integration"]["secrets"].append(
                {"name": "unexpected-secret", "configurationKey": "Unexpected:Secret"}
            ),
        )
        add_mutation(
            "extra egress",
            lambda docs: docs[1]["modules"][0]["integration"]["egress"].append(
                {"name": "unexpected-egress", "protocol": "https", "destination": "https://example.invalid"}
            ),
        )
        for inventory, name in (
            ("secrets", "memories-bound-stream-read-private-key"),
            ("secrets", "memories-bound-command-private-key"),
            ("secrets", "workload-issuer-client-secret"),
            ("egress", "workload-issuer-explicit-token"),
            ("egress", "workload-issuer-discovered-token"),
        ):
            for change in ("missing", "duplicate"):
                variant = copy.deepcopy(baseline)
                records = variant[1]["modules"][0]["integration"][inventory]
                record = next(item for item in records if item["name"] == name)
                if change == "missing":
                    records.remove(record)
                else:
                    records.append(record)
                mutations[f"{change} {name}"] = variant

        def memories_server_case(label: str) -> tuple[list[dict], dict]:
            variant = copy.deepcopy(baseline)
            mutations[label] = variant
            extensions = variant[1]["modules"][0]["runtime"]["extensions"]
            return extensions, next(item for item in extensions if item["packageId"] == "Hexalith.Memories.Server")

        for key, wrong_reference in (
            ("Authentication:BoundStreamRead:PrivateKey", "memories-bound-command-private-key"),
            ("Authentication:WorkloadIssuer:TokenEndpoint", "workloadissuerclientid"),
        ):
            _, server = memories_server_case(f"misbound {key}")
            binding = next(item for item in server["configurationInputs"] if item["key"] == key)
            binding["reference"] = wrong_reference

        token_key = "Authentication:WorkloadIssuer:TokenEndpoint"
        _, server = memories_server_case("conflicting duplicate issuer endpoint")
        inputs = server["configurationInputs"]
        binding = next(item for item in inputs if item["key"] == token_key)
        inputs.append(dict(binding, reference="workloadissuerclientid"))

        extensions, server = memories_server_case("issuer endpoint split across two server extensions")
        inputs = server["configurationInputs"]
        binding = next(item for item in inputs if item["key"] == token_key)
        inputs.remove(binding)
        extensions.append(dict(server, configurationInputs=[binding]))

        variant = copy.deepcopy(baseline)
        egress = variant[1]["modules"][0]["integration"]["egress"]
        endpoint = next(item for item in egress if item["name"] == "workload-issuer-explicit-token")
        endpoint["destination"] = "https://example.invalid"
        mutations["changed issuer destination"] = variant
        add_mutation(
            "duplicate interface name",
            lambda docs: docs[2]["modules"][0]["surfaces"]["interfaces"].append(
                copy.deepcopy(docs[2]["modules"][0]["surfaces"]["interfaces"][0])
            ),
        )
        add_mutation(
            "duplicate operation name",
            lambda docs: docs[2]["modules"][0]["surfaces"]["interfaces"][0]["operations"].append(
                copy.deepcopy(docs[2]["modules"][0]["surfaces"]["interfaces"][0]["operations"][0])
            ),
        )

        with tempfile.TemporaryDirectory(prefix="ref-decl-inv-") as temp_dir:
            payload_path = Path(temp_dir) / "inventory-cases.json"
            payload_path.write_text(
                json.dumps({"valid": baseline, "mutations": mutations}),
                encoding="utf-8",
            )
            driver = """
import importlib.util, json, pathlib, sys, tempfile
if __debug__:
    raise SystemExit("Expected python -O (__debug__ must be False)")
spec = importlib.util.spec_from_file_location("ref_decl", sys.argv[1])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

cases = json.loads(pathlib.Path(sys.argv[2]).read_text(encoding="utf-8"))
mod.inspect_inventory(cases["valid"])

for name, mutated in cases["mutations"].items():
    try:
        mod.inspect_inventory(mutated)
    except AssertionError:
        pass
    else:
        raise SystemExit(f"Mutation {name!r} escaped inspect_inventory under python -O")

with tempfile.TemporaryDirectory() as sandbox:
    root = pathlib.Path(sandbox)
    try:
        mod.materialize_declared_entries(root, [{"tests": [{"entry": "../outside.csproj"}]}])
    except AssertionError as exc:
        if exc.args != ("../outside.csproj",):
            raise SystemExit(f"Unexpected path traversal error args: {exc.args!r}")
    else:
        raise SystemExit("Path traversal escaped materialize_declared_entries under python -O")

sentinel_diag = [{"source": "bad.json", "field": "$"}]
mod.validate = lambda paths: (False, sentinel_diag, sentinel_diag)
try:
    mod.validated_documents([])
except AssertionError as exc:
    if exc.args != (sentinel_diag,):
        raise SystemExit(f"validated_documents lost diagnostics payload: {exc.args!r}")
else:
    raise SystemExit("validated_documents did not raise under python -O")
"""
            result = _run_optimized(driver, str(payload_path))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_optimized_process_runs_main_end_to_end_and_fails_on_drift(self) -> None:
        baseline = _baseline_reference_documents()
        production_acl = PRODUCTION_ACL.read_text(encoding="utf-8")
        tenants_acl = TENANTS_ACL.read_text(encoding="utf-8")
        self.assertNotEqual(tenants_acl, production_acl)

        with tempfile.TemporaryDirectory(prefix="ref-decl-main-") as temp_dir:
            root = Path(temp_dir)
            fixture_paths = []
            for index, document in enumerate(baseline):
                path = root / f"owner-{index}.json"
                path.write_text(json.dumps(document), encoding="utf-8")
                fixture_paths.append(str(path))
            acl_path = root / "accesscontrol.yaml"
            acl_path.write_text(production_acl, encoding="utf-8")
            tenants_acl_path = root / "accesscontrol.eventstore.yaml"
            tenants_acl_path.write_text(tenants_acl, encoding="utf-8")

            driver = """
import importlib.util, json, pathlib, subprocess, sys
if __debug__:
    raise SystemExit("Expected python -O (__debug__ must be False)")
spec = importlib.util.spec_from_file_location("ref_decl", sys.argv[1])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

fixture_paths = [pathlib.Path(p) for p in sys.argv[2:5]]
acl_path = pathlib.Path(sys.argv[5])
tenants_acl_path = pathlib.Path(sys.argv[6])
mode = sys.argv[7]

def stub_validate_cli(paths):
    diagnostics = []
    seen_ids = {}
    for p in paths:
        raw = p.read_bytes()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            diagnostics.append({"source": str(p), "field": "$"})
            continue
        try:
            doc = json.loads(text)
        except json.JSONDecodeError:
            diagnostics.append({"source": str(p), "field": "$"})
            continue
        if not isinstance(doc, dict):
            diagnostics.append({"source": str(p), "field": "schema"})
            continue
        for idx, module in enumerate(doc.get("modules", [])):
            if "identity" not in module:
                diagnostics.append({"source": str(p), "field": f"modules[{idx}].identity"})
                continue
            mid = module["identity"].get("moduleId")
            if mid in seen_ids:
                diagnostics.append({"source": str(p), "field": f"modules[{idx}].identity.moduleId"})
            seen_ids[mid] = p
            if not module.get("lifecycle", {}).get("readiness"):
                diagnostics.append({"source": str(p), "field": f"modules[{idx}].lifecycle.readiness"})
            if "runtime" not in module:
                diagnostics.append({"source": str(p), "field": f"modules[{idx}].runtime"})
                continue
            for pos, ex in enumerate(module["runtime"].get("providerExceptions", [])):
                if not isinstance(ex, dict):
                    diagnostics.append({"source": str(p), "field": f"modules[{idx}].runtime.providerExceptions[{pos}]"})
                elif not isinstance(ex.get("name"), str):
                    diagnostics.append({"source": str(p), "field": f"modules[{idx}].runtime.providerExceptions[{pos}].name"})
    status = "validated" if not diagnostics else "invalid"
    return (0 if not diagnostics else 1), json.dumps({"status": status, "diagnostics": diagnostics})

def fake_run(command, **kwargs):
    if command[:2] == ["dotnet", "build"]:
        rc = 1 if mode == "build-fail" else 0
        return subprocess.CompletedProcess(command, rc, "", "synthetic build error" if rc else "")
    if command[:2] == ["dotnet", "run"]:
        if mode == "validator-bypass":
            return subprocess.CompletedProcess(
                command, 0, json.dumps({"status": "validated", "diagnostics": []}), ""
            )
        manifest_paths = [
            pathlib.Path(command[i + 1])
            for i, token in enumerate(command)
            if token == "--manifest"
        ]
        rc, stdout = stub_validate_cli(manifest_paths)
        return subprocess.CompletedProcess(command, rc, stdout, "")
    raise AssertionError(f"Unexpected subprocess command: {command}")

mod.PATHS = fixture_paths
mod.ACL = acl_path
mod.TENANTS_ACL = tenants_acl_path
mod.subprocess.run = fake_run

if mode == "acl-drift":
    drifted_acl = tenants_acl_path.with_name("accesscontrol.eventstore.drifted.yaml")
    drifted_acl.write_text(
        tenants_acl_path.read_text(encoding="utf-8").replace(
            "kind: Configuration", "kind: Service", 1
        ),
        encoding="utf-8",
    )
    mod.TENANTS_ACL = drifted_acl
elif mode == "inventory-drift":
    drifted_owner = fixture_paths[2].with_name("owner-2-drifted.json")
    doc = json.loads(fixture_paths[2].read_text(encoding="utf-8"))
    doc["modules"][0]["lifecycle"]["tasks"] = [{"name": "unexpected-task"}]
    drifted_owner.write_text(json.dumps(doc), encoding="utf-8")
    mod.PATHS = [fixture_paths[0], fixture_paths[1], drifted_owner]

mod.main()
"""
            ok = _run_optimized(driver, *fixture_paths, str(acl_path), str(tenants_acl_path), "ok")
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
            self.assertIn(
                "PASS joint declaration set, readiness, routes, inventories and tasks",
                ok.stdout,
            )

            build_fail = _run_optimized(
                driver, *fixture_paths, str(acl_path), str(tenants_acl_path), "build-fail"
            )
            self.assertNotEqual(build_fail.returncode, 0)
            self.assertIn("Validator build failed:", build_fail.stderr)

            validator_bypass = _run_optimized(
                driver, *fixture_paths, str(acl_path), str(tenants_acl_path), "validator-bypass"
            )
            self.assertNotEqual(validator_bypass.returncode, 0)
            self.assertIn("yielded a partial declaration set", validator_bypass.stderr)

            acl_drift = _run_optimized(
                driver, *fixture_paths, str(acl_path), str(tenants_acl_path), "acl-drift"
            )
            self.assertNotEqual(acl_drift.returncode, 0)
            self.assertIn("AssertionError", acl_drift.stderr)

            inventory_drift = _run_optimized(
                driver, *fixture_paths, str(acl_path), str(tenants_acl_path), "inventory-drift"
            )
            self.assertNotEqual(inventory_drift.returncode, 0)
            self.assertIn("AssertionError", inventory_drift.stderr)


if __name__ == "__main__":
    unittest.main()
