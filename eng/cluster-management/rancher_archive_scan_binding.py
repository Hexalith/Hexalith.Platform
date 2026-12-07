#!/usr/bin/env python3
"""Bind a legacy Docker-save image ID to verified image config and scan contents."""

import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile

from rancher_image_scan_binding import (
    BindingError, DIGEST, MANIFEST_TYPES, REPO, no_duplicates, read_record, ref, require, verify,
)


SCHEMA2 = "application/vnd.docker.distribution.manifest.v2+json"
CONFIG = "application/vnd.docker.container.image.v1+json"
LAYER = "application/vnd.docker.image.rootfs.diff.tar"
DOCUMENT_LIMIT = 4 * 1024**2
MAX_TAR_BYTES = 2 * 1024**3
COMPRESSED_MAGIC = (b"\x1f\x8b", b"\x28\xb5\x2f\xfd", b"BZh", b"\xfd7zXZ\x00")


def sha(raw):
    return "sha256:" + sha256(raw).hexdigest()


def member_data(tar, name):
    require(isinstance(name, str) and name and str(PurePosixPath(name)) == name
            and not name.startswith("/") and all(part not in ("", ".", "..") for part in name.split("/")),
            "archive-member-name-invalid")
    member = tar.getmember(name)
    require(member.isreg() and 0 < member.size <= MAX_TAR_BYTES, "archive-member-not-regular")
    return member, tar.extractfile(member)


def small_member(tar, name):
    entry, data = member_data(tar, name)
    with data:
        require(entry.size <= DOCUMENT_LIMIT, "archive-document-too-large")
        raw = data.read()
        require(len(raw) == entry.size, "archive-document-truncated")
        return raw


def docker_archive(path, declared, expected_hash):
    require(re.fullmatch(rf"{REPO}:[A-Za-z0-9_][A-Za-z0-9_.-]{{0,127}}", declared), "declared-tag-required")
    tag = declared.removeprefix("docker.io/")
    require(path.is_file() and 0 < path.stat().st_size <= MAX_TAR_BYTES, "archive-size-or-type")
    with path.open("rb") as source:
        archive_hash = file_digest(source, "sha256").hexdigest()
        require(expected_hash is None or expected_hash == archive_hash, "archive-file-digest-mismatch")
        source.seek(0)
        with tarfile.open(fileobj=source, mode="r:") as tar:
            names = tar.getnames()
            require(len(names) == len(set(names)) and not {"oci-layout", "index.json"} & set(names),
                    "archive-is-not-legacy-docker-save")
            entries = json.loads(small_member(tar, "manifest.json"), object_pairs_hook=no_duplicates)
            require(isinstance(entries, list) and len(entries) == 1, "archive-image-not-unique")
            entry = entries[0]
            require(tag in [x.removeprefix("docker.io/") for x in entry["RepoTags"]], "archive-tag-does-not-match")
            config = small_member(tar, entry["Config"])
            cfg = json.loads(config, object_pairs_hook=no_duplicates)
            require((cfg.get("os"), cfg.get("architecture")) == ("linux", "amd64"), "archive-platform-mismatch")
            diff_ids = cfg["rootfs"]["diff_ids"]
            require(cfg["rootfs"]["type"] == "layers" and isinstance(diff_ids, list) and bool(diff_ids)
                    and len(diff_ids) == len(entry["Layers"]), "archive-layer-count-mismatch")
            layers = []
            for name, diff_id in zip(entry["Layers"], diff_ids, strict=True):
                member, data = member_data(tar, name)
                with data:
                    require(not data.read(8).startswith(COMPRESSED_MAGIC), "archive-layer-not-uncompressed")
                    data.seek(0)
                    actual = "sha256:" + file_digest(data, "sha256").hexdigest()
                require(actual == diff_id, "archive-layer-diff-id-mismatch")
                layers.append({"mediaType": LAYER, "digest": actual, "size": member.size})
    # Field order and omission match the Docker-save branch of containerd's Go importer.
    manifest = {"schemaVersion": 2, "mediaType": SCHEMA2,
                "config": {"mediaType": CONFIG, "digest": sha(config), "size": len(config)}, "layers": layers}
    encoded = json.dumps(manifest, separators=(",", ":")).encode("ascii")
    return archive_hash, manifest, sha(encoded)


def verify_binding(archive_path, declared, image_id, scanned, publisher_path, sbom_path, sbom_sha256,
                   scan_path, scan_sha256, expected_archive_sha256=None):
    report = verify(scanned, scanned, sbom_path, sbom_sha256, scan_path, scan_sha256)
    repo, platform_digest = ref(scanned)
    archive_hash, synthesized, synthesized_digest = docker_archive(archive_path, declared, expected_archive_sha256)
    require(declared.removeprefix("docker.io/").split(":", 1)[0] == repo, "declaration-repository-mismatch")
    value = image_id.removeprefix("docker-pullable://").removeprefix("containerd://")
    config = synthesized["config"]
    if re.fullmatch(DIGEST, value):
        require(value == config["digest"], "runtime-config-digest-mismatch")
        form = "runtime-config-id-only"
    else:
        require(ref(value) == (repo, synthesized_digest), "runtime-archive-manifest-digest-mismatch")
        form = "runtime-docker-save-manifest-reproduced"
    publisher = read_record(publisher_path, platform_digest[7:], "publisher-platform-manifest-digest-mismatch")
    layers = publisher["layers"]
    require(type(publisher.get("schemaVersion")) is int and publisher["schemaVersion"] == 2
            and publisher.get("mediaType") in MANIFEST_TYPES and isinstance(layers, list)
            and len(layers) == len(synthesized["layers"]), "unexpected-publisher-platform-manifest")
    pub_config = publisher["config"]
    require(pub_config["digest"] == config["digest"] and pub_config["size"] == config["size"],
            "publisher-config-does-not-match-archive")
    require(all(re.fullmatch(DIGEST, row["digest"]) and type(row["size"]) is int and row["size"] > 0 for row in layers),
            "invalid-publisher-layer-descriptor")
    metadata = read_record(scan_path, scan_sha256, "scan-file-digest-mismatch")["Metadata"]
    require(metadata.get("ImageID") == config["digest"]
            and metadata.get("DiffIDs") == [row["digest"] for row in synthesized["layers"]],
            "scan-config-or-layer-order-does-not-match")
    return {"status": "verified", "scope": "image-config-and-uncompressed-layer-identity-only",
            "runtimeBinding": form, "runtimeImageId": image_id, "scannedImage": report["scannedImage"],
            "archiveSha256": archive_hash, "archiveBoundByExpectedSha256": expected_archive_sha256 is not None,
            "synthesizedManifestDigest": synthesized_digest, "configDigest": config["digest"],
            "uncompressedLayersVerified": len(layers), "sbomSha256": sbom_sha256, "scanSha256": scan_sha256}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("archive", "publisher-manifest", "sbom", "scan"):
        parser.add_argument(f"--{arg}", required=True, type=Path)
    for arg in ("declared-ref", "runtime-id", "scanned-ref", "sbom-sha256", "scan-sha256"):
        parser.add_argument(f"--{arg}", required=True)
    parser.add_argument("--expected-archive-sha256")
    ns = parser.parse_args(argv)
    try:
        print(json.dumps(verify_binding(ns.archive, ns.declared_ref, ns.runtime_id, ns.scanned_ref,
                                        ns.publisher_manifest, ns.sbom, ns.sbom_sha256, ns.scan, ns.scan_sha256,
                                        ns.expected_archive_sha256), indent=2))
    except BindingError as exc:
        print(f"archive binding refused: {exc}", file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError, KeyError, AttributeError, tarfile.TarError):
        print("archive binding refused: unreadable-or-invalid-record", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
