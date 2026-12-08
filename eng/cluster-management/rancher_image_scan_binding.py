#!/usr/bin/env python3
"""Verify an offline linux/amd64 scan binding for a recorded Rancher image ID."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


INDEX_TYPES = {
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
}
MANIFEST_TYPES = {
    "application/vnd.oci.image.manifest.v1+json",
    "application/vnd.docker.distribution.manifest.v2+json",
}
DIGEST = r"sha256:[0-9a-f]{64}"
REPO = r"(?:docker\.io/)?rancher/[a-z0-9]+(?:[._-][a-z0-9]+)*"
REPO_DIGEST = "aquasecurity:trivy:RepoDigest"
MAX_INPUT_BYTES = 64 * 1024 * 1024


class BindingError(Exception):
    pass


def require(condition, reason):
    if not condition:
        raise BindingError(reason)


def no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate-json-key")
        result[key] = value
    return result


def read_record(path, digest, failure):
    with path.open("rb") as stream:
        raw = stream.read(MAX_INPUT_BYTES + 1)
    require(len(raw) <= MAX_INPUT_BYTES, "record-too-large")
    require(sha256(raw).hexdigest() == digest, failure)
    record = json.loads(raw, object_pairs_hook=no_duplicates)
    require(isinstance(record, dict), "record-not-object")
    return record


def ref(value):
    require(isinstance(value, str) and re.fullmatch(f"{REPO}@{DIGEST}", value),
            "expected-rancher-repository-digest")
    repo, digest = value.removeprefix("docker.io/").split("@")
    return repo, digest


def verify(runtime_ref, scanned_ref, sbom_path, sbom_sha256, scan_path, scan_sha256, index_path=None):
    repo, deployed = ref(runtime_ref)
    scanned_repo, scanned = ref(scanned_ref)
    require(scanned_repo == repo, "scan-repository-mismatch")
    if deployed != scanned:
        require(index_path is not None, "exact-runtime-index-required")
        index = read_record(index_path, deployed.removeprefix("sha256:"), "runtime-index-digest-mismatch")
        require(type(index.get("schemaVersion")) is int and index["schemaVersion"] == 2
                and index.get("mediaType") in INDEX_TYPES, "invalid-image-index")
        manifests = index.get("manifests")
        require(isinstance(manifests, list) and all(isinstance(item, dict) for item in manifests),
                "invalid-index-manifests")
        compatible = []
        for manifest in manifests:
            platform = manifest.get("platform")
            if isinstance(platform, dict) and (platform.get("os"), platform.get("architecture")) == ("linux", "amd64"):
                compatible.append(manifest)
        require(len(compatible) == 1, "linux-amd64-manifest-not-unique")
        manifest = compatible[0]
        require(manifest.get("mediaType") in MANIFEST_TYPES and manifest.get("digest") == scanned
                and type(manifest.get("size")) is int and manifest["size"] > 0,
                "linux-amd64-scan-digest-mismatch")
    else:
        require(index_path is None, "unexpected-index-for-direct-digest")
    sbom = read_record(sbom_path, sbom_sha256, "sbom-file-digest-mismatch")
    require(sbom.get("bomFormat") == "CycloneDX", "invalid-sbom-format")
    props = sbom.get("metadata", {}).get("component", {}).get("properties", [])
    sbom_digests = [prop["value"] for prop in props if prop.get("name") == REPO_DIGEST]
    require(len(sbom_digests) == 1 and ref(sbom_digests[0]) == (repo, scanned),
            "sbom-subject-mismatch")
    scan = read_record(scan_path, scan_sha256, "scan-file-digest-mismatch")
    require(ref(scan.get("ArtifactName")) == (repo, scanned), "scan-subject-mismatch")
    metadata = scan.get("Metadata", {})
    config = metadata.get("ImageConfig", {})
    require((config.get("os"), config.get("architecture")) == ("linux", "amd64"),
            "scan-platform-mismatch")
    repo_digests = metadata.get("RepoDigests")
    require(isinstance(repo_digests, list) and bool(repo_digests)
            and all(ref(subject) == (repo, scanned) for subject in repo_digests),
            "scan-metadata-subject-mismatch")
    return {
        "status": "verified",
        "scope": "recorded-image-and-scan-binding-only",
        "runtimeImage": f"{repo}@{deployed}",
        "scannedImage": f"{repo}@{scanned}",
        "linuxAmd64IndexVerified": index_path is not None,
        "sbomSha256": sbom_sha256,
        "scanSha256": scan_sha256,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime-ref", required=True)
    parser.add_argument("--scanned-ref", required=True)
    parser.add_argument("--sbom", type=Path, required=True)
    parser.add_argument("--sbom-sha256", required=True)
    parser.add_argument("--scan", type=Path, required=True)
    parser.add_argument("--scan-sha256", required=True)
    parser.add_argument("--index", type=Path, help="exact raw runtime index bytes, required for distinct digests")
    args = parser.parse_args(argv)
    try:
        result = verify(args.runtime_ref, args.scanned_ref, args.sbom, args.sbom_sha256,
                        args.scan, args.scan_sha256, args.index)
    except BindingError as exc:
        print(f"image binding refused: {exc}", file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        print("image binding refused: unreadable-or-invalid-record", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
