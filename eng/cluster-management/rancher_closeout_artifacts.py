#!/usr/bin/env python3
"""Reproduce the retained Story 4.28 AC10 checks without contacting any service."""

import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import sys

from authority_lineage import AuthorityLineageError, verify_detached_signature
from rancher_image_scan_binding import BindingError, DIGEST, no_duplicates, read_record, ref, require, verify


EVIDENCE = (Path(__file__).resolve().parents[2]
            / "_bmad-output/implementation-artifacts/evidence/epic-4/4-28")
BUNDLE_P3_KEYS = {
    "k3s": ("k3s_v1_36_7_k3s1_amd64_binary", "sha256"),
    "images/k3s-airgap-images-amd64.tar.zst": ("k3s_v1_36_7_k3s1_airgap_images_amd64_tar_zst", "sha256"),
    "rancher-2.16.0.tgz": ("rancher_2_16_0_chart_tgz", "sha256"),
    "rancher-backup-111.0.0+up12.0.0.tgz": ("rancher_backup_111_0_0_up12_0_0", "tgzSha256"),
    "rancher-backup-crd-111.0.0+up12.0.0.tgz": ("rancher_backup_crd_111_0_0_up12_0_0", "tgzSha256"),
}
P4_REPOS = {
    "rancher-webhook": "rancher/rancher-webhook",
    "rancher-fleet": "rancher/fleet",
    "rancher-fleet-agent": "rancher/fleet-agent",
    "rancher-system-upgrade-controller": "rancher/system-upgrade-controller",
    "rancher-turtles": "rancher/turtles",
}


def directory(stage):
    return EVIDENCE / f"s428-stage-{stage}-20261206"


def signed_decision(stage):
    root = directory(stage)
    raw = (root / "decision.json").read_bytes()
    verify_detached_signature(raw, (root / "decision.json.sig").read_text(encoding="ascii"),
                              namespace=f"hexalith-stage-{stage}")
    result = json.loads(raw, object_pairs_hook=no_duplicates)
    require(result["story"] == "4.28" and result["decisionId"] == root.name,
            "unexpected-decision-identity")
    return result


def read_receipt(stage, digest):
    root = directory(stage)
    result = read_record(root / "result.json", digest, "receipt-digest-mismatch")
    require(result["story"] == "4.28" and result["decisionId"] == root.name
            and result["status"] == "passed", "unexpected-receipt-identity")
    return result


def bundle_files(root, manifest_digest, ledger):
    raw = (root / "SHA256SUMS").read_bytes()
    require(sha256(raw).hexdigest() == manifest_digest, "p4-bundle-manifest-digest-mismatch")
    matched = {}
    for line in raw.decode("ascii").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  ((?:images/)?[a-zA-Z0-9][a-zA-Z0-9.+_-]*)", line)
        require(match is not None, "invalid-bundle-manifest-row")
        digest, name = match.groups()
        require(name not in matched, "duplicate-bundle-file")
        with (root / name).open("rb") as stream:
            require(file_digest(stream, "sha256").hexdigest() == digest, "p4-bundle-file-digest-mismatch")
        matched[name] = digest
    for name, (entry, field) in BUNDLE_P3_KEYS.items():
        require(matched.get(name) == ledger[entry][field], "p3-p4-artifact-mismatch")
    return len(matched)


def scan_pair(root, row, subject, runtime=None, index_path=None):
    key = row["key"]
    require(re.fullmatch(r"[a-z0-9-]+", key), "invalid-image-key")
    return verify(runtime or subject, subject, root / "sboms" / f"{key}.cdx.json", row["sbomSha256"],
                  root / "scans" / f"{key}.vuln.json", row["vulnScanSha256"], index_path)


def p6_image_ids(receipt):
    observed = set()
    for pod in receipt["addedSystemSurface"]["pods"]:
        require(isinstance(pod["imageIDs"], list) and len(pod["imageIDs"]) == len(pod["images"]) > 0,
                "incomplete-p6-image-ids")
        observed.update(ref(value) for value in pod["imageIDs"])
    require(ref(receipt["agentVerification"]["imageID"]) in observed, "p6-agent-not-in-pod-image-ids")
    return observed


def reconcile(p3, p4, realized, scans, indexes):
    gated, receipt_only = {}, {}
    for row in p3:
        repo, digest = ref(row["pinnedAmd64Ref"])
        index = row["indexDigest"]
        require(digest == row["amd64Digest"] and re.fullmatch(DIGEST, index)
                and repo not in gated, "invalid-or-duplicate-p3-image")
        scan_pair(scans, row, f"{repo}@{digest}")
        gated[repo] = row
    for row in p4:
        repo, digest = ref(f'{P4_REPOS[row["key"]]}@{row["amd64Digest"]}')
        require(repo not in gated and repo not in receipt_only, "duplicate-p4-image")
        scan_pair(scans, row, f"{repo}@{digest}")
        receipt_only[repo] = row
    require(len(gated) == 14 and len(receipt_only) == len(P4_REPOS), "incomplete-retained-scan-cohort")

    observations = []
    for repo, digest in sorted(realized):
        runtime = f"{repo}@{digest}"
        row = gated.get(repo) or receipt_only.get(repo)
        if row is None:
            observations.append({"observed": runtime, "scanBinding": "no-retained-scan",
                                 "approval": "not-established"})
            continue
        child = row["amd64Digest"]
        p3_exact = repo in gated and digest in (child, row["indexDigest"])
        index_path = indexes / (digest.removeprefix("sha256:") + ".json") if indexes else None
        if digest == child:
            binding = "direct-amd64-digest"
        elif index_path is not None and index_path.is_file():
            scan_pair(scans, row, f"{repo}@{child}", runtime, index_path)
            binding = "exact-runtime-index"
        elif p3_exact:
            binding = "signed-ledger-index-only"
        else:
            binding = "exact-runtime-index-required"
        observations.append({"observed": runtime, "retainedScanSubject": f"{repo}@{child}", "scanBinding": binding,
                             "approval": "exact-p3-identity" if p3_exact else "not-established"})
    return observations


def replay(bundle, scans, indexes):
    p3 = signed_decision("p3-artifacts")
    ledger = read_record(directory("p3-artifacts") / "artifact-ledger.json", p3["artifactLedgerSha256"],
                         "p3-ledger-digest-mismatch")
    require(p3["ac10Dispositions"]["communityEquivalentProvenanceAccepted"] is True
            and p3["ac10Dispositions"]["residualRiskAcceptedForExactPinnedDigests"] is True,
            "p3-artifact-dispositions-not-bound")
    p4 = signed_decision("p4-install")
    require(p4["prerequisitesSha256"]["stage_p3_artifact_ledger_json"] == p3["artifactLedgerSha256"],
            "p4-ledger-binding-mismatch")
    file_count = bundle_files(bundle, p4["prerequisitesSha256"]["stage_p4_bundle_sha256sums"],
                              ledger["binariesAndCharts"])
    p4_result = read_receipt("p4-install", signed_decision("p5-auth")["prerequisitesSha256"]["stage_p4_result_json"])
    p6 = signed_decision("p6-import")
    p6_result = read_receipt("p6-import", signed_decision("p7a-native-cert")["prerequisitesSha256"]["stage_p6_result_json"])
    require(p6["prerequisitesSha256"]["stage_p3_artifact_ledger_json"] == p3["artifactLedgerSha256"]
            and p6["prerequisitesSha256"]["stage_p6_import_manifest_yaml"] == p6_result["manifestSha256"],
            "p6-ledger-or-manifest-binding-mismatch")
    observed = reconcile(ledger["images"], p4_result["internalSystemImagesVerifiedAndScanned"],
                         p6_image_ids(p6_result), scans, indexes)
    return {
        "status": "retained-subset-checked",
        "scope": "historical-p3-p4-artifacts-and-p6-pod-image-ids-only",
        "bundleFilesMatchedSignedManifest": file_count,
        "bundleFilesAlsoMatchedP3": len(BUNDLE_P3_KEYS),
        "p3ScanPairsMatchedSignedLedger": len(ledger["images"]),
        "p4ScanPairsMatchedReceipt": len(p4_result["internalSystemImagesVerifiedAndScanned"]),
        "p6Observations": observed,
        "holds": [
            "complete-rendered-and-realized-image-inventory",
            "p4-extra-image-pre-use-approval-and-scanner-database-binding",
            "installed-os-and-current-support-and-advisory-verification",
            "story-4.28-acceptance",
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True, help="retained P4 bundle root")
    parser.add_argument("--scans", type=Path, required=True, help="retained scan and SBOM root")
    parser.add_argument("--indexes", type=Path, help="optional raw indexes named <sha256 hex>.json")
    args = parser.parse_args(argv)
    try:
        result = replay(args.bundle, args.scans, args.indexes)
    except BindingError as exc:
        print(f"artifact replay refused: {exc}", file=sys.stderr)
        return 1
    except (AuthorityLineageError, OSError, ValueError, TypeError, KeyError, AttributeError):
        print("artifact replay refused: invalid-or-unreadable-evidence", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
