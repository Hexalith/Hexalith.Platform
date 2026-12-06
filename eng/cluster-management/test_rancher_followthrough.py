import errno
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from contextlib import closing
from unittest.mock import patch

import rancher_image_scan_binding as image
import rancher_native_restore_lab as lab


class ImageScanBindingTests(unittest.TestCase):
    repo = "rancher/rancher-webhook"
    child = "sha256:" + "a" * 64

    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.subject = f"{self.repo}@{self.child}"
        self.sbom = {
            "bomFormat": "CycloneDX",
            "metadata": {"component": {"properties": [
                {"name": image.REPO_DIGEST, "value": self.subject}
            ]}},
        }
        self.scan = {
            "ArtifactName": f"docker.io/{self.subject}",
            "Metadata": {"RepoDigests": [self.subject],
                         "ImageConfig": {"os": "linux", "architecture": "amd64"}},
        }
        self.manifest = {
            "mediaType": "application/vnd.oci.image.manifest.v1+json",
            "digest": self.child,
            "size": 1,
            "platform": {"os": "linux", "architecture": "amd64"},
        }
        self.index = {
            "schemaVersion": 2,
            "mediaType": "application/vnd.oci.image.index.v1+json",
            "manifests": [self.manifest],
        }

    def write(self, name, obj):
        path = self.root / name
        data = json.dumps(obj).encode()
        path.write_bytes(data)
        return path, sha256(data).hexdigest()

    def verify(self, runtime=None, include_index=True, sbom_hash=None):
        index_path, index_hash = self.write("index", self.index)
        sbom_path, sbom_digest = self.write("sbom", self.sbom)
        scan_path, scan_digest = self.write("scan", self.scan)
        return image.verify(runtime or f"{self.repo}@sha256:{index_hash}", self.subject,
                            sbom_path, sbom_hash or sbom_digest, scan_path, scan_digest,
                            index_path if include_index else None)

    def test_exact_index_and_direct_manifest(self):
        self.assertTrue(self.verify()["linuxAmd64IndexVerified"])
        self.assertFalse(self.verify(runtime=self.subject, include_index=False)["linuxAmd64IndexVerified"])

    def test_platform_mismatch_and_ambiguous_platform_are_refused(self):
        self.manifest["platform"]["architecture"] = "arm64"
        with self.assertRaisesRegex(image.BindingError, "manifest-not-unique"):
            self.verify()
        self.manifest["platform"]["architecture"] = "amd64"
        self.index["manifests"].append(dict(self.manifest))
        with self.assertRaisesRegex(image.BindingError, "manifest-not-unique"):
            self.verify()

    def test_correct_tag_cannot_substitute_for_exact_runtime_index(self):
        with self.assertRaisesRegex(image.BindingError, "runtime-index-required"):
            self.verify(include_index=False)
        with self.assertRaisesRegex(image.BindingError, "index-digest-mismatch"):
            self.verify(runtime=f"{self.repo}@sha256:{'b' * 64}")
        with self.assertRaisesRegex(image.BindingError, "repository-digest"):
            self.verify(runtime=f"{self.repo}:v0.12.1")

    def test_factually_wrong_child_or_scan_subject_is_refused(self):
        self.manifest["digest"] = "sha256:" + "b" * 64
        with self.assertRaisesRegex(image.BindingError, "scan-digest-mismatch"):
            self.verify()
        self.manifest["digest"] = self.child
        self.scan["Metadata"]["RepoDigests"] = [f"rancher/other@{self.child}"]
        with self.assertRaisesRegex(image.BindingError, "metadata-subject-mismatch"):
            self.verify()

    def test_report_hash_and_sbom_subject_are_independent_checks(self):
        with self.assertRaisesRegex(image.BindingError, "sbom-file-digest-mismatch"):
            self.verify(sbom_hash="b" * 64)
        self.sbom["metadata"]["component"]["properties"][0]["value"] = f"rancher/other@{self.child}"
        with self.assertRaisesRegex(image.BindingError, "sbom-subject-mismatch"):
            self.verify()

    def test_scan_of_other_platform_is_refused_even_for_direct_subject(self):
        self.scan["Metadata"]["ImageConfig"]["architecture"] = "arm64"
        with self.assertRaisesRegex(image.BindingError, "scan-platform-mismatch"):
            self.verify(runtime=self.subject, include_index=False)


class NativeRestoreLabTests(unittest.TestCase):
    def test_cannot_read_the_runtime_with_a_different_binary(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "not-k3s"
            path.write_bytes(b"synthetic-wrong-binary")
            with patch.object(lab.subprocess, "run") as process:
                with self.assertRaisesRegex(lab.LabError, "k3s-binary-digest-mismatch"):
                    lab.main([str(path)])
                process.assert_not_called()

    def test_fence_refuses_host_process_before_mount_or_network_checks(self):
        with patch.object(lab.os, "getpid", return_value=2), patch.object(lab, "run_command") as runner:
            with self.assertRaisesRegex(lab.LabError, "not-in-rootless-namespaces"):
                lab.establish_fence(lab.namespaces())
            runner.assert_not_called()

    def test_fence_refuses_any_non_loopback_interface(self):
        with patch.object(lab, "run_command", return_value='[{"ifname":"lo"},{"ifname":"eth0"}]'):
            with self.assertRaisesRegex(lab.LabError, "non-loopback-interface"):
                lab.assert_fenced()

    def test_fence_requires_both_routes_to_be_absent(self):
        with patch.object(lab, "run_command", return_value='[{"ifname":"lo"}]'), \
                patch.object(lab.socket, "socket") as sock:
            connect = sock.return_value.__enter__.return_value.connect_ex
            connect.side_effect = [errno.ENETUNREACH, errno.ENETUNREACH]
            lab.assert_fenced()
            self.assertEqual(connect.call_count, 2)
            connect.side_effect = [errno.ENETUNREACH, 0]
            with self.assertRaisesRegex(lab.LabError, "external-route-present"):
                lab.assert_fenced()

    def test_authentication_failure_does_not_count_as_revocation(self):
        server = lab.Server(Path("unused"), Path("unused"))
        with patch.object(server, "canary_access", return_value=401):
            with self.assertRaisesRegex(lab.LabError, "unexpected-canary-authentication"):
                server.await_canary_access("synthetic", 403)

    def test_online_sqlite_snapshot_is_independent_of_later_updates(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            source = lab.Server(root / "unused", root / "source")
            restored = lab.Server(root / "unused", root / "restored")
            live = source.state / "server"
            (live / "db").mkdir(parents=True)
            (live / "tls").mkdir()
            (live / "token").write_text("synthetic")
            source.ca().write_text("synthetic-ca")
            with closing(sqlite3.connect(live / "db/state.db")) as db:
                db.execute("PRAGMA journal_mode=WAL")
                db.execute("CREATE TABLE kine (value TEXT)")
                db.execute("INSERT INTO kine VALUES ('cut')")
                db.commit()
                lab.snapshot(source, restored)
                db.execute("UPDATE kine SET value='later'")
                db.commit()
            with closing(sqlite3.connect(restored.state / "server/db/state.db")) as copied:
                self.assertEqual(copied.execute("SELECT value FROM kine").fetchall(), [("cut",)])
            self.assertFalse(restored.ca().exists())
            self.assertEqual((restored.state / "server/token").read_text(), "synthetic")


if __name__ == "__main__":
    unittest.main()
