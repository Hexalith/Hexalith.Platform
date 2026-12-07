import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest

import rancher_archive_scan_binding as binding


REPO = "rancher/synthetic"
TAG = REPO + ":fixture"
LAYERS = (b"first uncompressed fixture", b"second uncompressed fixture")


def encoded(value):
    return json.dumps(value, separators=(",", ":")).encode()


class ArchiveScanBindingTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.archive = self.root / "image.tar"
        self.diff_ids = [binding.sha(layer) for layer in LAYERS]
        self.config = encoded({"os": "linux", "architecture": "amd64", "rootfs": {
            "type": "layers", "diff_ids": self.diff_ids}})
        self.config_digest = binding.sha(self.config)
        publisher = {"schemaVersion": 2, "mediaType": binding.SCHEMA2,
                     "config": {"digest": self.config_digest, "size": len(self.config)},
                     "layers": [{"digest": binding.sha(b"compressed" + layer), "size": len(layer) + 10}
                                for layer in LAYERS]}
        self.registry = self.root / "registry.json"
        self.scanned = REPO + "@" + self.write(self.registry, publisher)
        self.sbom = self.root / "sbom.json"
        self.sbom_hash = self.write(self.sbom, {"bomFormat": "CycloneDX", "metadata": {"component": {"properties": [
            {"name": "aquasecurity:trivy:RepoDigest", "value": self.scanned}]}}})[7:]
        self.scan = self.root / "scan.json"
        self.scan_doc = {"ArtifactName": self.scanned, "Metadata": {"ImageID": self.config_digest, "DiffIDs": self.diff_ids,
                         "RepoDigests": [self.scanned], "ImageConfig": {"os": "linux", "architecture": "amd64"}}}
        self.scan_hash = self.write(self.scan, self.scan_doc)[7:]
        self.write_archive()
        raw = (b'{"schemaVersion":2,"mediaType":"application/vnd.docker.distribution.manifest.v2+json",'
               b'"config":{"mediaType":"application/vnd.docker.container.image.v1+json","digest":"'
               + self.config_digest.encode() + b'","size":' + str(len(self.config)).encode() + b'},"layers":['
               + b','.join(b'{"mediaType":"application/vnd.docker.image.rootfs.diff.tar","digest":"' + digest.encode()
                           + b'","size":' + str(len(data)).encode() + b'}' for digest, data in zip(self.diff_ids, LAYERS))
               + b']}')
        self.runtime = "docker-pullable://docker.io/" + REPO + "@" + binding.sha(raw)

    def write(self, path, value):
        raw = encoded(value)
        path.write_bytes(raw)
        return binding.sha(raw)

    def write_archive(self, layers=LAYERS, names=("layer1.tar", "layer2.tar"), config_path="config.json"):
        manifest = [{"Config": config_path, "RepoTags": [TAG], "Layers": list(names)}]
        with tarfile.open(self.archive, "w:") as tar:
            for name, raw in [("manifest.json", encoded(manifest)), ("config.json", self.config), *zip(names, layers)]:
                info = tarfile.TarInfo(name)
                info.size = len(raw)
                tar.addfile(info, io.BytesIO(raw))

    def replay(self, observed=None, archive_hash=None):
        return binding.verify_binding(self.archive, TAG, observed or self.runtime, self.scanned, self.registry,
                                      self.sbom, self.sbom_hash, self.scan, self.scan_hash, archive_hash)

    def test_exact_import_manifest_joins_runtime_to_scanned_contents(self):
        digest = binding.sha(self.archive.read_bytes())[7:]
        result = self.replay(archive_hash=digest)
        self.assertEqual(result["runtimeBinding"], "runtime-docker-save-manifest-reproduced")
        self.assertEqual(result["uncompressedLayersVerified"], 2)
        self.assertTrue(result["archiveBoundByExpectedSha256"])

    def test_bare_config_id_does_not_claim_a_manifest(self):
        result = self.replay("containerd://" + self.config_digest)
        self.assertEqual(result["runtimeBinding"], "runtime-config-id-only")
        self.assertFalse(result["archiveBoundByExpectedSha256"])

    def test_unmatched_runtime_or_archive_hash_refuses(self):
        with self.assertRaisesRegex(binding.BindingError, "runtime-archive-manifest-digest-mismatch"):
            self.replay(REPO + "@sha256:" + "a" * 64)
        with self.assertRaisesRegex(binding.BindingError, "archive-file-digest-mismatch"):
            self.replay(archive_hash="a" * 64)

    def test_modified_layer_and_unsafe_member_path_refuse(self):
        self.write_archive(layers=(LAYERS[1], LAYERS[0]))
        with self.assertRaisesRegex(binding.BindingError, "archive-layer-diff-id-mismatch"):
            self.replay()
        self.write_archive(config_path="../config.json")
        with self.assertRaisesRegex(binding.BindingError, "archive-member-name-invalid"):
            self.replay()

    def test_publisher_manifest_digest_mistake_refuses(self):
        self.registry.write_bytes(self.registry.read_bytes() + b"\n")
        with self.assertRaisesRegex(binding.BindingError, "publisher-platform-manifest-digest-mismatch"):
            self.replay()

    def test_report_for_correct_subject_but_different_layers_refuses(self):
        self.scan_doc["Metadata"]["DiffIDs"] = list(reversed(self.diff_ids))
        self.scan_hash = self.write(self.scan, self.scan_doc)[7:]
        with self.assertRaisesRegex(binding.BindingError, "scan-config-or-layer-order-does-not-match"):
            self.replay()


if __name__ == "__main__":
    unittest.main()
