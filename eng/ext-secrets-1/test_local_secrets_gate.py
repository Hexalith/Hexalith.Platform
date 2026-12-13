"""Executable regressions for verify-ext-secrets-1.ps1 -Mode Local secrets suite gates. No Live/owner effects."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

GATE = Path(__file__).resolve().parents[1] / "verify-ext-secrets-1.ps1"

SUITE_CLASSES = {
    "Hexalith.Platform.Secrets.Runtime.Tests.dll": [
        "Hexalith.Platform.Secrets.Runtime.Tests.SecretsRuntimeAdapterTests",
        "Hexalith.Platform.Secrets.Runtime.Tests.SecretsAuthorityFailureTests",
        "Hexalith.Platform.Secrets.Runtime.Tests.QualificationHostTests",
        "Hexalith.Platform.Secrets.Runtime.Tests.ObserverJournalDurabilityTests",
    ],
    "Hexalith.Platform.Secrets.Authority.Tests.dll": [
        "Hexalith.Platform.Secrets.Authority.Tests.AdministratorChannelTests",
        "Hexalith.Platform.Secrets.Authority.Tests.AuthorityEvaluatorTests",
        "Hexalith.Platform.Secrets.Authority.Tests.AuthorityHttpTests",
        "Hexalith.Platform.Secrets.Authority.Tests.AuthorityRepositoryTests",
    ],
    "Hexalith.Platform.Secrets.Inventory.Tests.dll": [
        "Hexalith.Platform.Secrets.Inventory.Tests.IndependentHmacTrustTests",
        "Hexalith.Platform.Secrets.Inventory.Tests.InventoryAuthorityTests",
        "Hexalith.Platform.Secrets.Inventory.Tests.InventoryBoundaryTests",
        "Hexalith.Platform.Secrets.Inventory.Tests.InventoryHttpTests",
        "Hexalith.Platform.Secrets.Inventory.Tests.InventorySourceTransportTests",
        "Hexalith.Platform.Secrets.Inventory.Tests.InventoryWorkloadTokenTests",
        "Hexalith.Platform.Secrets.Inventory.Tests.TenantRegistryHostRequestLimitTests",
    ],
    "Hexalith.Platform.Secrets.Custody.Tests.dll": [
        "Hexalith.Platform.Secrets.Custody.Tests.CustodyTests",
        "Hexalith.Platform.Secrets.Custody.Tests.PermittedReferencesStartupTests",
    ],
}

SHIM_BODY = """import json
import os
from pathlib import Path
import sys
from xml.sax.saxutils import quoteattr

SUITE_CLASSES = __SUITE_CLASSES__
REAL_DOTNET = __REAL_DOTNET__
SCENARIO = os.environ.get("LOCAL_GATE_SCENARIO", "pass")
TARGET_SUITE = os.environ.get("LOCAL_GATE_TARGET", "Hexalith.Platform.Secrets.Inventory.Tests")
args = sys.argv[1:]

if args and args[0] == "build":
    project = args[1] if len(args) > 1 else ""
    if SCENARIO == "build-warning" and TARGET_SUITE in project:
        print("    1 Warning(s)")
        print("    0 Error(s)")
        raise SystemExit(0)
    print("    0 Warning(s)")
    print("    0 Error(s)")
    raise SystemExit(0)

if not args:
    raise SystemExit(2)

assembly = Path(args[0]).name
if assembly == "Hexalith.Platform.Custody.Dapr.Tests.dll":
    print("sourceComponentOnly=true physicalQualification=false passed=3 failed=0")
    raise SystemExit(0)

xml_path = None
classes = []
index = 1
while index < len(args):
    if args[index] == "-result-xml" and index + 1 < len(args):
        xml_path = Path(args[index + 1])
        index += 2
    elif args[index] == "-class" and index + 1 < len(args):
        classes.append(args[index + 1])
        index += 2
    else:
        index += 1

if assembly == "Hexalith.Platform.Custody.Tests.dll":
    report_path = os.environ.get("HEXALITH_CUSTODY_MODEL_REPORT")
    if report_path:
        Path(report_path).write_text(json.dumps({
            "Kind": "OfflineModelOnly",
            "EvidenceProducer": "BoundedExplorationAndUnsafeCounterexamplesProduceValueFreeEvidence",
            "LiveReady": False,
            "DependencyAvailable": False,
        }))
    tests = []
    for cls in classes:
        method = (
            "BoundedExplorationAndUnsafeCounterexamplesProduceValueFreeEvidence"
            if cls == "Hexalith.Platform.Custody.Tests.CustodySharedCutModelTests"
            else "Pass"
        )
        tests.append(f'<test type={quoteattr(cls)} method={quoteattr(method)} result="Pass" />')
    total = len(tests)
    xml_path.write_text(
        f'<assemblies><assembly total="{total}" passed="{total}" failed="0" errors="0" skipped="0" not-run="0">'
        f'<collection>{"".join(tests)}</collection></assembly></assemblies>'
    )
    raise SystemExit(0)

if assembly not in SUITE_CLASSES:
    os.execv(REAL_DOTNET, [REAL_DOTNET, *args])

is_target = assembly == TARGET_SUITE + ".dll"
if is_target and SCENARIO == "missing-xml":
    raise SystemExit(0)
if is_target and SCENARIO == "suite-fail":
    xml_path.write_text(
        '<assemblies><assembly total="1" passed="0" failed="1" errors="0" skipped="0" not-run="0">'
        '<collection><test type="Failed" method="Fail" result="Fail" /></collection></assembly></assemblies>'
    )
    raise SystemExit(1)

selected = list(SUITE_CLASSES[assembly])
if is_target and SCENARIO == "missing-class":
    selected = selected[:-1]

tests = [f'<test type={quoteattr(cls)} method="Pass" result="Pass" />' for cls in selected]
skipped = 0
if is_target and SCENARIO == "skipped-test":
    tests.append(f'<test type={quoteattr(selected[0])} method="Skipped" result="Skip" />')
    skipped = 1

total = len(tests)
passed = total - skipped
xml_path.write_text(
    f'<assemblies><assembly total="{total}" passed="{passed}" failed="0" errors="0" skipped="{skipped}" not-run="0">'
    f'<collection>{"".join(tests)}</collection></assembly></assemblies>'
)
raise SystemExit(0)
"""


@unittest.skipUnless(shutil.which("pwsh") and shutil.which("dotnet"), "PowerShell and dotnet are required for the real Local entrypoint")
class LocalSecretsGateTests(unittest.TestCase):
    def _run_gate(self, scenario="pass", target="Hexalith.Platform.Secrets.Inventory.Tests"):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shim_dir = root / "bin"
            shim_dir.mkdir()
            dotnet_shim = shim_dir / "dotnet"
            dotnet_shim.write_text(
                f"#!{sys.executable}\n"
                + SHIM_BODY.replace("__SUITE_CLASSES__", repr(SUITE_CLASSES)).replace(
                    "__REAL_DOTNET__", repr(shutil.which("dotnet"))
                )
            )
            dotnet_shim.chmod(0o700)
            python_shim = shim_dir / "python3"
            python_shim.write_text("#!/bin/sh\nexit 0\n")
            python_shim.chmod(0o700)
            evidence_dir = root / "evidence"
            env = dict(
                os.environ,
                PATH=str(shim_dir) + os.pathsep + os.environ["PATH"],
                LOCAL_GATE_SCENARIO=scenario,
                LOCAL_GATE_TARGET=target,
            )
            run = subprocess.run(
                [
                    shutil.which("pwsh"),
                    "-NoProfile",
                    "-File",
                    str(GATE),
                    "-Mode",
                    "Local",
                    "-ArtifactsDirectory",
                    str(root / "artifacts"),
                    "-EvidenceDirectory",
                    str(evidence_dir),
                ],
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            evidence_file = evidence_dir / "local-evidence.json"
            evidence = json.loads(evidence_file.read_text()) if evidence_file.exists() else None
            xml_hashes = {
                prefix: hashlib.sha256((evidence_dir / f"{prefix}-tests.xml").read_bytes()).hexdigest()
                for prefix in ("authority", "inventory", "secrets-custody")
                if (evidence_dir / f"{prefix}-tests.xml").exists()
            }
            return run, evidence, xml_hashes

    def test_passing_local_gate_records_all_secrets_suite_counts_and_xml_hashes(self):
        run, evidence, xml_hashes = self._run_gate(scenario="pass")
        self.assertEqual(0, run.returncode, run.stdout + run.stderr)
        self.assertIsNotNone(evidence)
        self.assertIs(False, evidence["LiveReady"])
        self.assertIs(False, evidence["DependencyAvailable"])
        self.assertEqual(4, evidence["AuthorityPassed"])
        self.assertEqual(7, evidence["InventoryPassed"])
        self.assertEqual(2, evidence["SecretsCustodyPassed"])
        self.assertEqual(xml_hashes["authority"], evidence["AuthorityXmlSha256"])
        self.assertEqual(xml_hashes["inventory"], evidence["InventoryXmlSha256"])
        self.assertEqual(xml_hashes["secrets-custody"], evidence["SecretsCustodyXmlSha256"])

    def test_secrets_suite_regressions_fail_closed_without_local_evidence(self):
        cases = [
            ("suite-fail", "Hexalith.Platform.Secrets.Authority.Tests", "Local secrets authority tests failed"),
            ("skipped-test", "Hexalith.Platform.Secrets.Inventory.Tests", "missing, failed, skipped or unrun"),
            ("build-warning", "Hexalith.Platform.Secrets.Custody.Tests", "was not warning/error free"),
            ("missing-class", "Hexalith.Platform.Secrets.Inventory.Tests", "did not execute"),
            ("missing-xml", "Hexalith.Platform.Secrets.Authority.Tests", "test XML was not produced"),
        ]
        for scenario, target, expected_message in cases:
            with self.subTest(scenario=scenario, target=target):
                run, evidence, _ = self._run_gate(scenario=scenario, target=target)
                self.assertNotEqual(0, run.returncode, run.stdout + run.stderr)
                self.assertIn(expected_message, run.stderr)
                self.assertIsNone(evidence)


if __name__ == "__main__":
    unittest.main()
