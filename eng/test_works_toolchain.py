"""The Works gate and CI consume one Builds-derived, Platform-qualified runtime selection."""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import works_toolchain

QUALIFIED = hashlib.sha256(b"qualified runtime").hexdigest()


def catalog(runtime="1.18.7", cli="1.18.2", aspire="17.0.2", extra=""):
    return ("<Project><PropertyGroup><HexalithDaprRuntimeVersion>" + runtime + "</HexalithDaprRuntimeVersion>"
            "<HexalithDaprCliVersion>" + cli + "</HexalithDaprCliVersion>"
            "<HexalithAspireAppHostSdkVersion>" + aspire + "</HexalithAspireAppHostSdkVersion>" + extra + "</PropertyGroup></Project>")


class WorksToolchainTests(unittest.TestCase):
    def fixture(self, pins=None, props=None):
        """A Platform root whose Builds catalog resolves through its own references directory."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name) / "platform"
        (root / "config").mkdir(parents=True)
        (root / "references/Hexalith.Builds/Props").mkdir(parents=True)
        (root / works_toolchain.PIN).write_text(json.dumps(
            {"qualifiedDaprRuntime": "1.18.7", "linuxAmd64DaprdSha256": QUALIFIED} if pins is None else pins))
        (root / "references/Hexalith.Builds/Props/Directory.Packages.props").write_text(catalog() if props is None else props)
        return root

    def test_ci_outputs_the_owner_pins(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "output"
            subprocess.run([sys.executable, str(root / "eng/works_toolchain.py"), "--github-output", str(output)], check=True)
            pins = works_toolchain.load(root)
            self.assertEqual(output.read_text(), "dapr-cli=" + pins["daprCli"] + "\ndapr-runtime=" + pins["daprRuntime"] + "\n")

    def test_versions_are_derived_from_the_builds_catalog_that_composes_the_control_plane(self):
        root = self.fixture()
        pins = works_toolchain.load(root, environ={})
        self.assertEqual((pins["daprRuntime"], pins["daprCli"]), ("1.18.7", "1.18.2"))
        self.assertEqual(Path(pins["catalog"]), root / "references/Hexalith.Builds/Props/Directory.Packages.props")
        self.assertEqual(pins["linuxAmd64DaprdSha256"], QUALIFIED)
        # The same resolution order as Directory.Build.props: explicit root, then sibling, then references.
        sibling = root.parent / "Hexalith.Builds/Props"
        sibling.mkdir(parents=True)
        (sibling / "Directory.Packages.props").write_text(catalog(cli="1.18.3"))
        self.assertEqual(works_toolchain.load(root, environ={})["daprCli"], "1.18.3")
        explicit = root.parent / "explicit-builds/Props"
        explicit.mkdir(parents=True)
        (explicit / "Directory.Packages.props").write_text(catalog(cli="1.18.4"))
        self.assertEqual(works_toolchain.load(root, environ={"HexalithBuildsRoot": str(explicit.parent)})["daprCli"], "1.18.4")

    def test_selects_only_the_record_for_the_catalog_runtime(self):
        root = self.fixture(props=catalog(runtime="1.19.2", cli="1.19.1"))
        path = root / "config/works-proof-toolchains/1.19.2.json"
        path.parent.mkdir()
        path.write_text(json.dumps({"qualifiedDaprRuntime": "1.19.2", "linuxAmd64DaprdSha256": "a" * 64}))
        selected = works_toolchain.load(root, environ={})
        self.assertEqual("a" * 64, selected["linuxAmd64DaprdSha256"])
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), selected["pinSha256"])
        path.write_text(path.read_text().replace("1.19.2", "1.19.1"))
        with self.assertRaisesRegex(ValueError, "requalify"):
            works_toolchain.load(root, environ={})

    def test_a_catalog_runtime_without_a_requalified_hash_refuses(self):
        root = self.fixture(props=catalog(runtime="1.18.8"))
        with self.assertRaisesRegex(ValueError, "requalify"):
            works_toolchain.load(root, environ={})

    def test_invalid_pin_file_refuses(self):
        for name, pins in {
            "short-version": {"qualifiedDaprRuntime": "1.18", "linuxAmd64DaprdSha256": QUALIFIED},
            "prerelease-version": {"qualifiedDaprRuntime": "1.18.7-rc.1", "linuxAmd64DaprdSha256": QUALIFIED},
            "floating-version": {"qualifiedDaprRuntime": "latest", "linuxAmd64DaprdSha256": QUALIFIED},
            "numeric-version": {"qualifiedDaprRuntime": 1.18, "linuxAmd64DaprdSha256": QUALIFIED},
            "extra-key": {"qualifiedDaprRuntime": "1.18.7", "linuxAmd64DaprdSha256": QUALIFIED, "daprCli": "1.18.2"},
            "missing-hash": {"qualifiedDaprRuntime": "1.18.7"},
            "uppercase-hash": {"qualifiedDaprRuntime": "1.18.7", "linuxAmd64DaprdSha256": QUALIFIED.upper()},
            "short-hash": {"qualifiedDaprRuntime": "1.18.7", "linuxAmd64DaprdSha256": QUALIFIED[:63]},
            "not-an-object": ["1.18.7", QUALIFIED],
        }.items():
            with self.subTest(pins=name):
                with self.assertRaisesRegex(ValueError, "exact stable qualified runtime"):
                    works_toolchain.load(self.fixture(pins=pins), environ={})

    def test_invalid_builds_catalog_selection_refuses(self):
        for name, props in {
            "short-runtime": catalog(runtime="1.18"),
            "prerelease-runtime": catalog(runtime="1.18.7-rc.1"),
            "floating-runtime": catalog(runtime="latest"),
            "short-cli": catalog(cli="1.18"),
            "prerelease-cli": catalog(cli="1.18.2-rc.1"),
            "floating-cli": catalog(cli="latest"),
            "repeated-runtime": catalog(extra="<HexalithDaprRuntimeVersion>1.18.7</HexalithDaprRuntimeVersion>"),
            "conditional-cli": catalog().replace("<HexalithDaprCliVersion>", "<HexalithDaprCliVersion Condition=\"'$(X)' == ''\">"),
            "missing-cli": catalog().replace("<HexalithDaprCliVersion>1.18.2</HexalithDaprCliVersion>", ""),
        }.items():
            with self.subTest(catalog=name):
                with self.assertRaisesRegex(ValueError, "Builds catalog"):
                    works_toolchain.load(self.fixture(props=props), environ={})

    def test_registry_binds_all_versions_and_only_direct_catalog_and_executable_bytes(self):
        root = self.fixture()
        runtime = root / "daprd"
        runtime.write_bytes(b"qualified runtime")
        runtime.chmod(0o700)
        selected = dict(dotnet="11.0.100", aspire="17.0.2", dapr="1.18.2", daprd="1.18.7")
        with patch.dict(os.environ, {"HexalithBuildsRoot": "/untrusted"}):
            result = works_toolchain.registry_pins(root, runtime, versions=selected)
            self.assertEqual(result["linuxAmd64DaprdSha256"], QUALIFIED)
            for banner in ("Aspire CLI version: 17.0.2+build.9-a", "Aspire 17.0.2", "aspire: 17.0.2.0+123"):
                with self.subTest(banner=banner):
                    self.assertEqual(works_toolchain.registry_pins(
                        root, runtime, versions=selected | {"aspire": banner}), result)
            for banner in ("17.0.2-rc.1+build", "17.0.2.1", "17.0.2+", "17.0.2+v..1",
                           "Aspire CLI 17.0.1+meta", "version 17.0.2", "17.0.2\n17.0.2"):
                with self.subTest(banner=banner), self.assertRaises(ValueError):
                    works_toolchain.registry_pins(root, runtime, versions=selected | {"aspire": banner})
            for key in selected:
                with self.subTest(key=key), self.assertRaises(ValueError):
                    works_toolchain.registry_pins(root, runtime, versions=selected | {key: "17.0.1"})
        linked = root / "alias"
        linked.symlink_to(runtime)
        with self.assertRaises(ValueError):
            works_toolchain.registry_pins(root, linked, versions=selected)
        runtime.write_bytes(b"substitution")
        with self.assertRaises(ValueError):
            works_toolchain.registry_pins(root, runtime, versions=selected)

    def test_runtime_bytes_and_cli_version_must_match_the_owner(self):
        root = self.fixture()
        runtime = root / "daprd"
        for cli, changed, accepted in (
            ("1.18.2", False, True),
            ("1.18.0", False, False),
            ("1.18.2", True, False),
        ):
            with self.subTest(cli=cli, changed=changed):
                runtime.write_bytes(b"changed runtime" if changed else b"qualified runtime")
                runtime.chmod(0o755)
                # Dapr CLI can report a different runtime from the explicit path.
                with patch.object(works_toolchain.subprocess, "check_output",
                                  return_value="CLI version: " + cli + "\nRuntime version: 1.18.3") as execute:
                    if accepted:
                        qualified = works_toolchain.qualify(root, runtime, environ={})
                        self.assertEqual(qualified["runtimeSha256"], QUALIFIED)
                        self.assertEqual(qualified["daprRuntime"], "1.18.7")
                    else:
                        with self.assertRaisesRegex(ValueError, "qualified Works proof"):
                            works_toolchain.qualify(root, runtime, environ={})
                    if changed:
                        execute.assert_not_called()
                    else:
                        execute.assert_called_once_with(
                            ["dapr", "--version"], text=True, timeout=works_toolchain.DEFAULT_TIMEOUT
                        )

    def test_qualified_runtime_must_still_be_executable(self):
        root = self.fixture()
        runtime = root / "daprd"
        runtime.write_bytes(b"qualified runtime")
        runtime.chmod(0o600)
        with patch.object(works_toolchain.subprocess, "check_output") as execute:
            with self.assertRaises(PermissionError):
                works_toolchain.qualify(root, runtime, environ={})
        execute.assert_not_called()

    def test_wrong_hash_executable_is_refused_without_running_any_tool(self):
        root = self.fixture()
        marker = root / 'executed'
        runtime = root / 'daprd'
        runtime.write_text('#!/bin/sh\ntouch "' + str(marker) + '"\nprintf "1.18.7\\n"\n')
        runtime.chmod(0o755)
        with patch.object(works_toolchain.subprocess, 'check_output', wraps=subprocess.check_output) as execute:
            with self.assertRaisesRegex(ValueError, 'qualified Works proof runtime hash'):
                works_toolchain.qualify(root, runtime, environ={})
        execute.assert_not_called()
        self.assertFalse(marker.exists())

    def test_dapr_cli_probe_passes_explicit_timeout_and_fails_closed_on_timeout(self):
        root = self.fixture()
        runtime = root / "daprd"
        runtime.write_bytes(b"qualified runtime")
        runtime.chmod(0o755)
        with patch.object(
            works_toolchain.subprocess, "check_output", return_value="CLI version: 1.18.2\nRuntime version: 1.18.7"
        ) as execute:
            qualified = works_toolchain.qualify(root, runtime, environ={}, timeout=7)
            self.assertEqual(qualified["runtimeSha256"], QUALIFIED)
            execute.assert_called_once_with(["dapr", "--version"], text=True, timeout=7)
        with patch.object(
            works_toolchain.subprocess,
            "check_output",
            side_effect=subprocess.TimeoutExpired(["dapr", "--version"], 7),
        ) as execute:
            with self.assertRaises(subprocess.TimeoutExpired):
                works_toolchain.qualify(root, runtime, environ={}, timeout=7)
            execute.assert_called_once_with(["dapr", "--version"], text=True, timeout=7)
        for bad_timeout in (0, -5, False, True, float("nan"), float("inf"), "30"):
            with self.subTest(timeout=bad_timeout), patch.object(works_toolchain.subprocess, "check_output") as execute:
                with self.assertRaisesRegex(ValueError, "positive finite number"):
                    works_toolchain.qualify(root, runtime, environ={}, timeout=bad_timeout)
                execute.assert_not_called()

    def test_qualify_refuses_non_regular_daprd_paths_without_hanging(self):
        root = self.fixture()
        directory = root / "daprd-dir"
        directory.mkdir()
        with patch.object(works_toolchain.subprocess, "check_output") as execute:
            with self.assertRaisesRegex(ValueError, "regular file"):
                works_toolchain.qualify(root, directory, environ={})
        execute.assert_not_called()

        if hasattr(os, "mkfifo"):
            fifo = root / "daprd-fifo"
            os.mkfifo(fifo)
            with patch.object(works_toolchain.subprocess, "check_output") as execute:
                with self.assertRaisesRegex(ValueError, "regular file"):
                    works_toolchain.qualify(root, fifo, environ={})
            execute.assert_not_called()

        runtime = root / "daprd"
        runtime.write_bytes(b"qualified runtime")
        runtime.chmod(0o755)
        device_stat = os.stat_result((stat.S_IFCHR | 0o755, 0, 0, 1, 0, 0, 0, 0, 0, 0))
        with patch.object(works_toolchain.os, "stat", return_value=device_stat), \
                patch.object(works_toolchain.subprocess, "check_output") as execute:
            with self.assertRaisesRegex(ValueError, "regular file"):
                works_toolchain.qualify(root, runtime, environ={})
        execute.assert_not_called()

        # Verify TOCTOU protection: non-blocking open + fstat check refuses a swapped FIFO and closes fd.
        fifo_stat = os.stat_result((stat.S_IFIFO | 0o755, 0, 0, 1, 0, 0, 0, 0, 0, 0))
        observed_flags = []
        real_open = os.open

        def record_open(path, flags, *args, **kwargs):
            observed_flags.append(flags)
            return real_open(path, flags, *args, **kwargs)

        with patch.object(works_toolchain.os, "open", side_effect=record_open), \
                patch.object(works_toolchain.os, "fstat", return_value=fifo_stat), \
                patch.object(works_toolchain.subprocess, "check_output") as execute:
            with self.assertRaisesRegex(ValueError, "regular file"):
                works_toolchain.qualify(root, runtime, environ={})
        execute.assert_not_called()
        self.assertEqual(len(observed_flags), 1)
        if hasattr(os, "O_NONBLOCK"):
            self.assertTrue(observed_flags[0] & os.O_NONBLOCK)

    def test_qualify_enforces_deadline_when_hashing_daprd_exceeds_timeout(self):
        root = self.fixture()
        runtime = root / "daprd"
        runtime.write_bytes(b"qualified runtime")
        runtime.chmod(0o755)
        # Multi-chunk hashing within the timeout budget succeeds.
        with patch.object(works_toolchain, "HASH_CHUNK_SIZE", 4), \
                patch.object(
                    works_toolchain.subprocess,
                    "check_output",
                    return_value="CLI version: 1.18.2\nRuntime version: 1.18.7",
                ):
            qualified = works_toolchain.qualify(root, runtime, environ={}, timeout=5)
            self.assertEqual(qualified["runtimeSha256"], QUALIFIED)

        # Exceeding the deadline while hashing fails closed with TimeoutError before running dapr CLI.
        for label, ticks in (
            ("before_read", [100.0, 106.0]),
            ("after_read", [100.0, 101.0, 106.0]),
            ("mid_chunk", [100.0, 101.0, 102.0, 106.0]),
        ):
            with self.subTest(point=label), \
                    patch.object(works_toolchain, "HASH_CHUNK_SIZE", 4), \
                    patch.object(works_toolchain.time, "monotonic", side_effect=ticks), \
                    patch.object(works_toolchain.subprocess, "check_output") as execute:
                with self.assertRaisesRegex(TimeoutError, "Timed out hashing daprd"):
                    works_toolchain.qualify(root, runtime, environ={}, timeout=5)
                execute.assert_not_called()


if __name__ == "__main__":
    unittest.main()
