"""Keep the published test-contract schemas identical to independent Builds mirrors."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
MIRRORED_SCHEMAS = (
    "hexalith.test-environment.v1.json",
    "hexalith.test-result.v1.json",
)
CONTRACT_MIRROR_DISCOVERY_COMMAND = "python3 -B -m unittest discover -s tests/contracts -p 'test_*.py' -v"


def verify_test_environment_contract_mirrors(
    root: Path = ROOT,
    *,
    builds_root: Path | None = None,
) -> tuple[str, ...]:
    """Require Platform canonical test-contract schemas to match their Builds mirrors byte-for-byte."""
    canonical_dir = root / "docs" / "contracts" / "schemas"
    mirror_dir = (builds_root if builds_root is not None else root / "references" / "Hexalith.Builds") / "schemas"
    mismatches: list[str] = []
    for name in MIRRORED_SCHEMAS:
        canonical_path = canonical_dir / name
        mirror_path = mirror_dir / name
        if not canonical_path.is_file():
            mismatches.append(f"{name}: missing canonical schema at {canonical_path}")
            continue
        if not mirror_path.is_file():
            mismatches.append(f"{name}: missing Builds mirror schema at {mirror_path}")
            continue
        if canonical_path.read_bytes() != mirror_path.read_bytes():
            mismatches.append(
                f"{name}: canonical schema ({canonical_path}) differs from Builds mirror ({mirror_path})"
            )
    if mismatches:
        raise ValueError("Test-environment contract mirror drift detected: " + "; ".join(mismatches))
    return MIRRORED_SCHEMAS


class TestEnvironmentContractMirrorsTests(unittest.TestCase):
    def test_canonical_contracts_match_builds_mirrors(self):
        for name in MIRRORED_SCHEMAS:
            with self.subTest(schema=name):
                self.assertEqual(
                    (ROOT / "docs" / "contracts" / "schemas" / name).read_bytes(),
                    (ROOT / "references" / "Hexalith.Builds" / "schemas" / name).read_bytes(),
                )
        self.assertEqual(verify_test_environment_contract_mirrors(ROOT), MIRRORED_SCHEMAS)

    def test_divergent_or_missing_schema_is_refused(self):
        with tempfile.TemporaryDirectory() as scratch:
            temp_root = Path(scratch)
            canonical_dir = temp_root / "docs" / "contracts" / "schemas"
            mirror_dir = temp_root / "references" / "Hexalith.Builds" / "schemas"
            external_builds = temp_root / "external-builds"
            external_mirror_dir = external_builds / "schemas"
            canonical_dir.mkdir(parents=True)
            mirror_dir.mkdir(parents=True)
            external_mirror_dir.mkdir(parents=True)

            baseline = {name: f'{{"$id": "{name}", "version": 1}}\n'.encode("utf-8") for name in MIRRORED_SCHEMAS}
            for name, payload in baseline.items():
                (canonical_dir / name).write_bytes(payload)
                (mirror_dir / name).write_bytes(payload)
                (external_mirror_dir / name).write_bytes(payload)

            self.assertEqual(verify_test_environment_contract_mirrors(temp_root), MIRRORED_SCHEMAS)
            self.assertEqual(
                verify_test_environment_contract_mirrors(temp_root, builds_root=external_builds),
                MIRRORED_SCHEMAS,
            )

            for name in MIRRORED_SCHEMAS:
                with self.subTest(fault="canonical-edit", schema=name):
                    (canonical_dir / name).write_bytes(baseline[name] + b" ")
                    try:
                        with self.assertRaisesRegex(ValueError, name):
                            verify_test_environment_contract_mirrors(temp_root)
                    finally:
                        (canonical_dir / name).write_bytes(baseline[name])

                with self.subTest(fault="mirror-edit", schema=name):
                    (mirror_dir / name).write_bytes(baseline[name] + b"\n")
                    try:
                        with self.assertRaisesRegex(ValueError, name):
                            verify_test_environment_contract_mirrors(temp_root)
                    finally:
                        (mirror_dir / name).write_bytes(baseline[name])

                with self.subTest(fault="missing-canonical", schema=name):
                    (canonical_dir / name).unlink()
                    try:
                        with self.assertRaisesRegex(ValueError, f"{name}: missing canonical"):
                            verify_test_environment_contract_mirrors(temp_root)
                    finally:
                        (canonical_dir / name).write_bytes(baseline[name])

                with self.subTest(fault="missing-mirror", schema=name):
                    (mirror_dir / name).unlink()
                    try:
                        with self.assertRaisesRegex(ValueError, f"{name}: missing Builds mirror"):
                            verify_test_environment_contract_mirrors(temp_root)
                    finally:
                        (mirror_dir / name).write_bytes(baseline[name])

    def test_unittest_discovery_from_tests_root_discovers_mirror_suite(self):
        self.assertTrue((ROOT / "tests" / "contracts" / "__init__.py").is_file())
        probe = (
            "import unittest\n"
            "suite = unittest.TestLoader().discover(start_dir='tests', pattern='test_*.py')\n"
            "def walk(node):\n"
            "    for item in node:\n"
            "        if isinstance(item, unittest.TestSuite):\n"
            "            yield from walk(item)\n"
            "        else:\n"
            "            yield item.id()\n"
            "print('\\n'.join(sorted(walk(suite))))\n"
        )
        completed = subprocess.run(
            [sys.executable, "-B", "-c", probe],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        discovered = [line for line in completed.stdout.splitlines() if line.strip()]
        self.assertIn(
            "contracts.test_test_environment_contract_mirrors."
            "TestEnvironmentContractMirrorsTests.test_canonical_contracts_match_builds_mirrors",
            discovered,
        )
        self.assertTrue(
            all(item.startswith("contracts.") for item in discovered),
            f"Unexpected tests discovered under tests/: {discovered}",
        )

    def test_tuple_ci_workflow_and_runner_wire_contract_mirror_parity(self):
        workflow_text = (ROOT / ".github" / "workflows" / "tuple-ci.yml").read_text(encoding="utf-8")
        init_pos = workflow_text.find("git submodule update --init")
        mirror_pos = workflow_text.find(CONTRACT_MIRROR_DISCOVERY_COMMAND)
        preflight_pos = workflow_text.find("python3 eng/run_tuple_ci.py")
        self.assertGreater(init_pos, 0, "tuple-ci.yml must initialize direct submodules before checking mirrors.")
        self.assertGreater(mirror_pos, init_pos, "tuple-ci.yml must run contract mirror parity after submodule init.")
        self.assertGreater(preflight_pos, mirror_pos, "tuple-ci.yml must run contract mirror parity before preflight.")

        runner_text = (ROOT / "eng" / "run_tuple_ci.py").read_text(encoding="utf-8")
        self.assertIn("test-environment-contract-mirror-controls", runner_text)
        self.assertIn('"tests/contracts"', runner_text)


if __name__ == "__main__":
    unittest.main()
