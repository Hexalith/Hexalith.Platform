#!/usr/bin/env python3
"""Unit tests for rancher_closeout_disposition.py."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from authority_lineage import AuthorityLineageError
import rancher_closeout_disposition as disp
from rancher_image_scan_binding import BindingError


def completed_disposition(
    *,
    principal: str = disp.DEFAULT_PRINCIPAL,
    pinned_fp: str = disp.DEFAULT_PINNED_FP,
) -> dict:
    payload = disp.build_template(principal=principal, pinned_fp=pinned_fp)
    payload["decisionId"] = "s428-closeout-disposition-20261208"
    payload["decidedAtUtc"] = "2026-12-08T10:00:00Z"

    p2 = payload["p2LaunchDiscrepancy"]
    p2["disposition"] = "credit-with-later-verified-final-state"
    p2["rationale"] = (
        "Launch occurred 29 minutes before the final decision window; "
        "seed ISO matches the later signed render and final P2 verification passed."
    )
    p2["successorProofRequired"] = [
        "Final P2 verification receipt 263370dd and signed dec-7 access captures"
    ]

    p8 = payload["p8RunnerDiscrepancy"]
    p8["disposition"] = "credit-backup-and-archive-check-only-require-running-restore"
    p8["rationale"] = (
        "Runner bytes were edited after attempt start; credit immutable S3 backup "
        "and archive check only while requiring a fresh running isolated restore."
    )

    for item in payload["ac10ExtraImages"]:
        item["historical"]["omissionImpact"] = (
            "Image entered management install before signed pre-use disposition; "
            "content-to-scan binding was verified offline after install."
        )
        fwd = item["forward"]
        fwd["scannerImageDigest"] = (
            "aquasec/trivy@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36"
        )
        fwd["vulnerabilityDbUpdatedAtUtc"] = "2026-12-06T07:04:57Z"
        fwd["provenanceBasis"] = "Verified Docker-save archive config and ordered layers match public amd64 manifest"
        fwd["expiresAtUtc"] = "2027-03-08T10:00:00Z"
        if item["repository"] == "rancher/cluster-api-controller":
            fwd["action"] = "retain-with-accepted-residual-risk"
            fwd["mitigation"] = "Isolated airgap management VM with zero public ingress; schedule patch in Epic 9."
            fwd["runtimeManifestResolution"] = "accepted-at-config-and-layer-level"
        else:
            fwd["action"] = "retain-with-equivalent-provenance"
            fwd["mitigation"] = "Zero critical/high findings; pinned airgap image on private management VM."

    wh = payload["p6WorkloadWebhookDisposition"]
    wh["historical"]["omissionImpact"] = (
        "Workload webhook OCI index was not bound to P4 scan prior to import; exact index verified offline."
    )
    wh["forward"]["action"] = "retain-with-equivalent-provenance"
    wh["forward"]["scannerImageDigest"] = (
        "aquasec/trivy@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36"
    )
    wh["forward"]["vulnerabilityDbUpdatedAtUtc"] = "2026-12-06T07:04:57Z"
    wh["forward"]["provenanceBasis"] = "Exact OCI index maps to P4 scanned amd64 image with zero findings."
    wh["forward"]["mitigation"] = "Pinned private Rancher management; no public ingress."
    wh["forward"]["expiresAtUtc"] = "2027-03-08T10:00:00Z"
    return payload


def ssh_sign_temp(payload: dict, td: Path, namespace: str) -> tuple[Path, Path, str]:
    td.mkdir(parents=True, exist_ok=True)
    key_path = td / "id_ed25519"
    subprocess.run(
        ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key_path)],
        stdin=subprocess.DEVNULL,
        check=True,
    )
    fp = (
        subprocess.check_output(["ssh-keygen", "-lf", str(key_path.with_suffix(".pub"))])
        .decode("ascii")
        .split()[1]
    )
    data = copy.deepcopy(payload)
    data["pinnedKeyFingerprint"] = fp
    in_file = td / "disposition.json"
    in_file.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    subprocess.run(
        [
            "ssh-keygen",
            "-q",
            "-Y",
            "sign",
            "-f",
            str(key_path),
            "-n",
            namespace,
            str(in_file),
        ],
        stdin=subprocess.DEVNULL,
        check=True,
    )
    return in_file, in_file.with_suffix(".json.sig"), fp


class CloseoutDispositionTests(unittest.TestCase):
    def test_template_binds_six_extra_images_and_p6_webhook_and_rejects_placeholders(self) -> None:
        tpl = disp.build_template()
        self.assertEqual(len(tpl["ac10ExtraImages"]), 6)
        self.assertIn("p6WorkloadWebhookDisposition", tpl)
        self.assertEqual(
            tpl["p6WorkloadWebhookDisposition"]["observed"],
            "rancher/rancher-webhook@sha256:260378e718254ce96f2f7cf288bd8a3ccebbaac40836a6be50c0e8f8d264ba02",
        )
        with self.assertRaisesRegex(BindingError, "unresolved-placeholder"):
            disp.validate_disposition(tpl)

    def test_completed_disposition_validates_and_verifies_signature_without_monkeypatching(self) -> None:
        summary = disp.validate_disposition(completed_disposition())
        self.assertEqual(summary["status"], "valid-disposition-schema-and-bindings")
        self.assertEqual(summary["ac10ImageCount"], 6)
        self.assertEqual(summary["p6WorkloadWebhookAction"], "retain-with-equivalent-provenance")
        self.assertEqual(summary["releasesGranted"], [])

        with tempfile.TemporaryDirectory() as td_str:
            td = Path(td_str)
            alt_principal = "test-admin@example.com"
            in_file, sig_file, fp = ssh_sign_temp(
                completed_disposition(principal=alt_principal), td / "good", disp.NAMESPACE
            )
            verified = disp.verify_signed_disposition(
                in_file, sig_file, principal=alt_principal, pinned_fp=fp
            )
            self.assertEqual(verified["status"], "verified-signed-disposition")
            self.assertEqual(verified["verifiedSignerFingerprint"], fp)
            self.assertEqual(verified["signatureSha256"], hashlib.sha256(sig_file.read_bytes()).hexdigest())

            # CRLF signature file hashes raw bytes, not newline-normalized text
            crlf_sig = td / "good/disposition.crlf.sig"
            crlf_bytes = sig_file.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            crlf_sig.write_bytes(crlf_bytes)
            verified_crlf = disp.verify_signed_disposition(
                in_file, crlf_sig, principal=alt_principal, pinned_fp=fp
            )
            self.assertEqual(verified_crlf["signatureSha256"], hashlib.sha256(crlf_bytes).hexdigest())

            # Wrong namespace fails closed
            bad_in, bad_sig, bad_fp = ssh_sign_temp(
                completed_disposition(principal=alt_principal), td / "wrong_ns", "wrong-ns"
            )
            with self.assertRaises(AuthorityLineageError):
                disp.verify_signed_disposition(
                    bad_in, bad_sig, principal=alt_principal, pinned_fp=bad_fp
                )

    def test_refuses_tampered_findings_and_future_vuln_db_timestamp(self) -> None:
        base = completed_disposition()

        # Zeroing cluster-api-controller high finding to bypass risk acceptance fails closed
        bad_findings = copy.deepcopy(base)
        for item in bad_findings["ac10ExtraImages"]:
            if item["repository"] == "rancher/cluster-api-controller":
                item["forward"]["findings"]["high"] = 0
                item["forward"]["action"] = "retain-with-equivalent-provenance"
        with self.assertRaisesRegex(BindingError, "ac10-findings-mismatch:rancher/cluster-api-controller"):
            disp.validate_disposition(bad_findings)

        # Tampering a P4 image's findings fails closed
        bad_p4_findings = copy.deepcopy(base)
        bad_p4_findings["ac10ExtraImages"][1]["forward"]["findings"]["medium"] = 2
        with self.assertRaisesRegex(BindingError, "ac10-findings-mismatch"):
            disp.validate_disposition(bad_p4_findings)

        # Future vulnerabilityDbUpdatedAtUtc fails closed
        bad_future_db = copy.deepcopy(base)
        bad_future_db["ac10ExtraImages"][0]["forward"]["vulnerabilityDbUpdatedAtUtc"] = "2026-12-08T10:00:01Z"
        with self.assertRaisesRegex(BindingError, "ac10-vuln-db-time-in-future"):
            disp.validate_disposition(bad_future_db)

    def test_p6_workload_webhook_disposition_binding_and_refusals(self) -> None:
        base = completed_disposition()

        bad_missing = copy.deepcopy(base)
        del bad_missing["p6WorkloadWebhookDisposition"]
        with self.assertRaisesRegex(BindingError, "missing-p6-workload-webhook-disposition"):
            disp.validate_disposition(bad_missing)

        bad_obs = copy.deepcopy(base)
        bad_obs["p6WorkloadWebhookDisposition"]["observed"] = "rancher/rancher-webhook@sha256:" + "0" * 64
        with self.assertRaisesRegex(BindingError, "p6-workload-webhook-mismatch:observed"):
            disp.validate_disposition(bad_obs)

        bad_wh_findings = copy.deepcopy(base)
        bad_wh_findings["p6WorkloadWebhookDisposition"]["forward"]["findings"]["low"] = 1
        with self.assertRaisesRegex(BindingError, "ac10-findings-mismatch:p6-workload-webhook"):
            disp.validate_disposition(bad_wh_findings)

        bad_wh_db = copy.deepcopy(base)
        bad_wh_db["p6WorkloadWebhookDisposition"]["forward"]["vulnerabilityDbUpdatedAtUtc"] = "2026-12-09T00:00:00Z"
        with self.assertRaisesRegex(BindingError, "ac10-vuln-db-time-in-future:p6-workload-webhook"):
            disp.validate_disposition(bad_wh_db)

    def test_branch_consistency_for_p2_p8_and_capi(self) -> None:
        base = completed_disposition()

        # P8 full rerun must set creditsArchiveVerificationOnly=False
        p8_rerun_bad = copy.deepcopy(base)
        p8_rerun_bad["p8RunnerDiscrepancy"]["disposition"] = "require-full-p8-rerun"
        p8_rerun_bad["p8RunnerDiscrepancy"]["creditsArchiveVerificationOnly"] = True
        with self.assertRaisesRegex(BindingError, "p8-full-rerun-cannot-credit-archive-verification"):
            disp.validate_disposition(p8_rerun_bad)

        p8_rerun_ok = copy.deepcopy(p8_rerun_bad)
        p8_rerun_ok["p8RunnerDiscrepancy"]["creditsArchiveVerificationOnly"] = False
        self.assertEqual(disp.validate_disposition(p8_rerun_ok)["p8Disposition"], "require-full-p8-rerun")

        # P2 recovered-contemporaneous-signature refuses known non-covering digests and equal doc/sig digests
        p2_rec = copy.deepcopy(base)
        p2_rec["p2LaunchDiscrepancy"]["disposition"] = "recovered-contemporaneous-signature"
        p2_rec["p2LaunchDiscrepancy"]["contemporaneousSignatureSha256"] = "1" * 64
        for non_cov_p2 in (
            disp.RECONSTRUCTED_EARLIER_P2_DECISION_SHA256,
            p2_rec["p2LaunchDiscrepancy"]["p2DecisionSha256"],
            disp.file_sha256(disp.P2_DIR / "decision.json.sig"),
            p2_rec["p2LaunchDiscrepancy"]["p2LaunchReceiptSha256"],
            p2_rec["p2LaunchDiscrepancy"]["p2FinalResultSha256"],
            p2_rec["procedureSha256"],
            p2_rec["reconciliationSha256"],
        ):
            p2_rec["p2LaunchDiscrepancy"]["contemporaneousDecisionSha256"] = non_cov_p2
            with self.assertRaisesRegex(BindingError, "p2-contemporaneous-decision-sha256-required"):
                disp.validate_disposition(p2_rec)

        p2_rec["p2LaunchDiscrepancy"]["contemporaneousDecisionSha256"] = "2" * 64
        for non_cov_p2_sig in (
            "2" * 64,
            disp.RECONSTRUCTED_EARLIER_P2_DECISION_SHA256,
            p2_rec["p2LaunchDiscrepancy"]["p2DecisionSha256"],
            disp.file_sha256(disp.P2_DIR / "decision.json.sig"),
            p2_rec["p2LaunchDiscrepancy"]["p2LaunchReceiptSha256"],
            p2_rec["p2LaunchDiscrepancy"]["p2FinalResultSha256"],
        ):
            p2_rec["p2LaunchDiscrepancy"]["contemporaneousSignatureSha256"] = non_cov_p2_sig
            with self.assertRaisesRegex(BindingError, "p2-contemporaneous-signature-sha256-required"):
                disp.validate_disposition(p2_rec)

        p2_rec["p2LaunchDiscrepancy"]["contemporaneousSignatureSha256"] = "1" * 64
        p2_rec["p2LaunchDiscrepancy"]["successorProofRequired"] = []
        self.assertEqual(
            disp.validate_disposition(p2_rec)["p2Disposition"],
            "recovered-contemporaneous-signature",
        )

        # P8 recovered-signed-amendment refuses known non-covering digests and equal doc/sig digests
        p8_amend = copy.deepcopy(base)
        p8_amend["p8RunnerDiscrepancy"]["disposition"] = "recovered-signed-amendment"
        p8_amend["p8RunnerDiscrepancy"]["signedAmendmentSignatureSha256"] = "3" * 64
        for non_covering in (
            p8_amend["p8RunnerDiscrepancy"]["p8DecisionSha256"],
            disp.file_sha256(disp.P8_DIR / "decision.json.sig"),
            p8_amend["p8RunnerDiscrepancy"]["p8ResultSha256"],
            p8_amend["p8RunnerDiscrepancy"]["decisionBoundRunnerSha256"],
            p8_amend["p8RunnerDiscrepancy"]["executedCheckoutRunnerSha256"],
            p8_amend["procedureSha256"],
            p8_amend["reconciliationSha256"],
        ):
            p8_amend["p8RunnerDiscrepancy"]["signedAmendmentSha256"] = non_covering
            with self.assertRaisesRegex(BindingError, "p8-signed-amendment-sha256-required"):
                disp.validate_disposition(p8_amend)
        p8_amend["p8RunnerDiscrepancy"]["signedAmendmentSha256"] = "4" * 64
        for non_covering_sig in (
            "4" * 64,
            p8_amend["p8RunnerDiscrepancy"]["p8DecisionSha256"],
            disp.file_sha256(disp.P8_DIR / "decision.json.sig"),
            p8_amend["p8RunnerDiscrepancy"]["p8ResultSha256"],
            p8_amend["p8RunnerDiscrepancy"]["decisionBoundRunnerSha256"],
            p8_amend["p8RunnerDiscrepancy"]["executedCheckoutRunnerSha256"],
        ):
            p8_amend["p8RunnerDiscrepancy"]["signedAmendmentSignatureSha256"] = non_covering_sig
            with self.assertRaisesRegex(BindingError, "p8-signed-amendment-signature-sha256-required"):
                disp.validate_disposition(p8_amend)
        p8_amend["p8RunnerDiscrepancy"]["signedAmendmentSignatureSha256"] = "3" * 64
        self.assertEqual(
            disp.validate_disposition(p8_amend)["p8Disposition"],
            "recovered-signed-amendment",
        )

        # AC10 preUseApprovalEstablished rejects known non-covering committed P3/P4/P6, archive/scan/procedure/reconciliation digests and requires distinct detached signature digest
        bad_ac10_contemp = copy.deepcopy(base)
        bad_ac10_contemp["ac10ExtraImages"][0]["historical"]["preUseApprovalEstablished"] = True
        bad_ac10_contemp["ac10ExtraImages"][0]["historical"]["contemporaneousApprovalSignatureSha256"] = "5" * 64
        for non_cov in (
            disp.file_sha256(disp.P4_DIR / "decision.json"),
            bad_ac10_contemp["ac10ExtraImages"][0]["archiveSha256"],
            bad_ac10_contemp["ac10ExtraImages"][0]["sbomSha256"],
            bad_ac10_contemp["ac10ExtraImages"][0]["scanSha256"],
            bad_ac10_contemp["procedureSha256"],
            bad_ac10_contemp["reconciliationSha256"],
        ):
            bad_ac10_contemp["ac10ExtraImages"][0]["historical"]["contemporaneousApprovalSha256"] = non_cov
            with self.assertRaisesRegex(BindingError, "ac10-pre-use-approval-requires-contemporaneous-sha256"):
                disp.validate_disposition(bad_ac10_contemp)

        # Missing or identical contemporaneousApprovalSignatureSha256 refused when preUseApprovalEstablished=True
        bad_ac10_contemp["ac10ExtraImages"][0]["historical"]["contemporaneousApprovalSha256"] = "6" * 64
        for bad_sig in (None, "6" * 64, disp.file_sha256(disp.P4_DIR / "decision.json.sig")):
            bad_ac10_contemp["ac10ExtraImages"][0]["historical"]["contemporaneousApprovalSignatureSha256"] = bad_sig
            with self.assertRaisesRegex(
                BindingError, "ac10-pre-use-approval-requires-contemporaneous-signature-sha256"
            ):
                disp.validate_disposition(bad_ac10_contemp)
        bad_ac10_contemp["ac10ExtraImages"][0]["historical"]["contemporaneousApprovalSignatureSha256"] = "5" * 64
        self.assertEqual(disp.validate_disposition(bad_ac10_contemp)["ac10ImageCount"], 6)

        bad_wh_contemp = copy.deepcopy(base)
        bad_wh_contemp["p6WorkloadWebhookDisposition"]["historical"]["preUseApprovalEstablished"] = True
        bad_wh_contemp["p6WorkloadWebhookDisposition"]["historical"]["contemporaneousApprovalSha256"] = disp.file_sha256(
            disp.P6_DIR / "decision.json"
        )
        bad_wh_contemp["p6WorkloadWebhookDisposition"]["historical"]["contemporaneousApprovalSignatureSha256"] = "7" * 64
        with self.assertRaisesRegex(
            BindingError, "ac10-pre-use-approval-requires-contemporaneous-sha256:p6-workload-webhook"
        ):
            disp.validate_disposition(bad_wh_contemp)

        # P2 require-remediation-before-closeout refuses empty successorProofRequired
        p2_rem = copy.deepcopy(base)
        p2_rem["p2LaunchDiscrepancy"]["disposition"] = "require-remediation-before-closeout"
        p2_rem["p2LaunchDiscrepancy"]["successorProofRequired"] = []
        with self.assertRaisesRegex(BindingError, "p2-remediation-requires-successor-proof"):
            disp.validate_disposition(p2_rem)

        # CAPI resolved-via-runtime-manifest requires resolvedRuntimeManifestDigest distinct from bare config runtimeImageId
        capi_res = copy.deepcopy(base)
        for item in capi_res["ac10ExtraImages"]:
            if item["repository"] == "rancher/cluster-api-controller":
                item["forward"]["runtimeManifestResolution"] = "resolved-via-runtime-manifest"
                item["forward"]["resolvedRuntimeManifestDigest"] = None
        with self.assertRaisesRegex(BindingError, "capi-resolved-runtime-manifest-digest-required"):
            disp.validate_disposition(capi_res)

        for item in capi_res["ac10ExtraImages"]:
            if item["repository"] == "rancher/cluster-api-controller":
                item["forward"]["resolvedRuntimeManifestDigest"] = item["runtimeImageId"]
        with self.assertRaisesRegex(BindingError, "capi-resolved-runtime-manifest-digest-required"):
            disp.validate_disposition(capi_res)

        for item in capi_res["ac10ExtraImages"]:
            if item["repository"] == "rancher/cluster-api-controller":
                item["forward"]["resolvedRuntimeManifestDigest"] = "sha256:" + "a" * 64
        self.assertEqual(disp.validate_disposition(capi_res)["ac10ImageCount"], 6)

        # CAPI contradictory action vs runtimeManifestResolution fails closed
        capi_contra = copy.deepcopy(base)
        for item in capi_contra["ac10ExtraImages"]:
            if item["repository"] == "rancher/cluster-api-controller":
                item["forward"]["action"] = "replace-before-closeout"
                item["forward"]["runtimeManifestResolution"] = "accepted-at-config-and-layer-level"
        with self.assertRaisesRegex(BindingError, "capi-action-and-resolution-contradiction"):
            disp.validate_disposition(capi_contra)

    def test_refuses_backdated_and_gate_releases(self) -> None:
        base = completed_disposition()
        bad_p2 = copy.deepcopy(base)
        bad_p2["p2LaunchDiscrepancy"]["backdatedApprovalClaimed"] = True
        with self.assertRaisesRegex(BindingError, "p2-backdated-approval-forbidden"):
            disp.validate_disposition(bad_p2)

        # Boolean schemaVersion=True refused
        bad_bool_ver = copy.deepcopy(base)
        bad_bool_ver["schemaVersion"] = True
        with self.assertRaisesRegex(BindingError, "unsupported-schema-version"):
            disp.validate_disposition(bad_bool_ver)

        # Backdated decidedAtUtc prior to historical P8 completion refused
        bad_early_ts = copy.deepcopy(base)
        bad_early_ts["decidedAtUtc"] = "2026-12-06T08:00:00Z"
        with self.assertRaisesRegex(BindingError, "decided-at-before-historical-execution"):
            disp.validate_disposition(bad_early_ts)

        for gate in (
            "liveOperations",
            "story428Acceptance",
            "restoredManagerReconnection",
            "staging414",
            "g1",
        ):
            bad = completed_disposition()
            bad["releases"][gate] = True
            with self.assertRaisesRegex(BindingError, f"disposition-cannot-release:{gate}"):
                disp.validate_disposition(bad)

    def test_cli_template_enforces_outside_repo_no_symlink_and_0600_mode(self) -> None:
        # Refuses path inside REPO_ROOT
        inside_repo = disp.REPO_ROOT / "should-never-write-disposition.json"
        self.assertEqual(disp.main(["template", "--output", str(inside_repo)]), 1)
        self.assertFalse(inside_repo.exists())

        with tempfile.TemporaryDirectory() as td_str:
            td = Path(td_str)
            out = td / "tpl.json"
            self.assertEqual(disp.main(["template", "--output", str(out)]), 0)
            self.assertTrue(out.is_file())
            self.assertEqual(stat.S_IMODE(out.stat().st_mode), 0o600)
            # Refuses overwriting existing output
            self.assertEqual(disp.main(["template", "--output", str(out)]), 1)
            # Refuses symlink target/parent
            sym_dir = td / "symdir"
            sym_dir.symlink_to(td)
            self.assertEqual(disp.main(["template", "--output", str(sym_dir / "x.json")]), 1)
            # Refuses checking unfinished template
            self.assertEqual(disp.main(["check", "--input", str(out)]), 1)
            # Completed disposition passes CLI check; malformed signature fails closed with exit 1
            done = td / "done.json"
            done.write_text(json.dumps(completed_disposition(), indent=2) + "\n", encoding="utf-8")
            self.assertEqual(disp.main(["check", "--input", str(done)]), 0)
            bad_sig = td / "bad.sig"
            bad_sig.write_text("-----BEGIN SSH SIGNATURE-----\nnot-b64!!!\n-----END SSH SIGNATURE-----\n", encoding="utf-8")
            self.assertEqual(disp.main(["verify", "--input", str(done), "--signature", str(bad_sig)]), 1)

    def test_refuses_cross_stage_committed_digests_and_custom_p4_result_path(self) -> None:
        base = completed_disposition()
        p5_dec_sha = disp.file_sha256(disp.EVIDENCE / "s428-stage-p5-auth-20261206/decision.json")
        p5_sig_sha = disp.file_sha256(disp.EVIDENCE / "s428-stage-p5-auth-20261206/decision.json.sig")
        dec7_app_sha = disp.file_sha256(disp.EVIDENCE / "s428-rancher-admin-20261207t175214z/approval.json")
        dec7_sig_sha = disp.file_sha256(disp.EVIDENCE / "s428-rancher-admin-20261207t175214z/approval.json.sig")

        # Cross-stage P5 decision/sig refused for P2 contemporaneous recovery
        p2_cross = copy.deepcopy(base)
        p2_cross["p2LaunchDiscrepancy"]["disposition"] = "recovered-contemporaneous-signature"
        p2_cross["p2LaunchDiscrepancy"]["contemporaneousDecisionSha256"] = p5_dec_sha
        p2_cross["p2LaunchDiscrepancy"]["contemporaneousSignatureSha256"] = "9" * 64
        with self.assertRaisesRegex(BindingError, "p2-contemporaneous-decision-sha256-required"):
            disp.validate_disposition(p2_cross)

        p2_cross["p2LaunchDiscrepancy"]["contemporaneousDecisionSha256"] = "8" * 64
        p2_cross["p2LaunchDiscrepancy"]["contemporaneousSignatureSha256"] = p5_sig_sha
        with self.assertRaisesRegex(BindingError, "p2-contemporaneous-signature-sha256-required"):
            disp.validate_disposition(p2_cross)

        # Cross-stage Dec 7 approval/sig refused for P8 amendment recovery
        p8_cross = copy.deepcopy(base)
        p8_cross["p8RunnerDiscrepancy"]["disposition"] = "recovered-signed-amendment"
        p8_cross["p8RunnerDiscrepancy"]["signedAmendmentSha256"] = dec7_app_sha
        p8_cross["p8RunnerDiscrepancy"]["signedAmendmentSignatureSha256"] = "9" * 64
        with self.assertRaisesRegex(BindingError, "p8-signed-amendment-sha256-required"):
            disp.validate_disposition(p8_cross)

        p8_cross["p8RunnerDiscrepancy"]["signedAmendmentSha256"] = "8" * 64
        p8_cross["p8RunnerDiscrepancy"]["signedAmendmentSignatureSha256"] = dec7_sig_sha
        with self.assertRaisesRegex(BindingError, "p8-signed-amendment-signature-sha256-required"):
            disp.validate_disposition(p8_cross)

        # Cross-stage P5 decision refused for AC10 pre-use approval
        ac10_cross = copy.deepcopy(base)
        ac10_cross["ac10ExtraImages"][0]["historical"]["preUseApprovalEstablished"] = True
        ac10_cross["ac10ExtraImages"][0]["historical"]["contemporaneousApprovalSha256"] = p5_dec_sha
        ac10_cross["ac10ExtraImages"][0]["historical"]["contemporaneousApprovalSignatureSha256"] = "9" * 64
        with self.assertRaisesRegex(BindingError, "ac10-pre-use-approval-requires-contemporaneous-sha256"):
            disp.validate_disposition(ac10_cross)

        # Custom p4_result_path digest is also excluded from AC10 contemporaneousApprovalSha256
        with tempfile.TemporaryDirectory() as td_str:
            custom_p4 = Path(td_str) / "custom-p4-result.json"
            custom_p4.write_bytes(disp.P4_RESULT.read_bytes() + b"\n")
            custom_sha = disp.file_sha256(custom_p4)
            ac10_custom = copy.deepcopy(base)
            ac10_custom["ac10ExtraImages"][0]["historical"]["preUseApprovalEstablished"] = True
            ac10_custom["ac10ExtraImages"][0]["historical"]["contemporaneousApprovalSha256"] = custom_sha
            ac10_custom["ac10ExtraImages"][0]["historical"]["contemporaneousApprovalSignatureSha256"] = "9" * 64
            with self.assertRaisesRegex(BindingError, "ac10-pre-use-approval-requires-contemporaneous-sha256"):
                disp.validate_disposition(ac10_custom, p4_result_path=custom_p4)

        # Out-of-EVIDENCE cross-stage non-covering digests (P2 earlier decision, P8 bound/executed runner) refused everywhere
        p8_exec_sha = disp.file_sha256(disp.P8_RUNNER)
        for digest in (disp.P8_DECISION_BOUND_RUNNER_SHA256, p8_exec_sha):
            p2_bad = copy.deepcopy(base)
            p2_bad["p2LaunchDiscrepancy"]["disposition"] = "recovered-contemporaneous-signature"
            p2_bad["p2LaunchDiscrepancy"]["contemporaneousDecisionSha256"] = digest
            p2_bad["p2LaunchDiscrepancy"]["contemporaneousSignatureSha256"] = "9" * 64
            with self.assertRaisesRegex(BindingError, "p2-contemporaneous-decision-sha256-required"):
                disp.validate_disposition(p2_bad)

        p8_bad = copy.deepcopy(base)
        p8_bad["p8RunnerDiscrepancy"]["disposition"] = "recovered-signed-amendment"
        p8_bad["p8RunnerDiscrepancy"]["signedAmendmentSha256"] = disp.RECONSTRUCTED_EARLIER_P2_DECISION_SHA256
        p8_bad["p8RunnerDiscrepancy"]["signedAmendmentSignatureSha256"] = "9" * 64
        with self.assertRaisesRegex(BindingError, "p8-signed-amendment-sha256-required"):
            disp.validate_disposition(p8_bad)

        for digest in (disp.RECONSTRUCTED_EARLIER_P2_DECISION_SHA256, disp.P8_DECISION_BOUND_RUNNER_SHA256, p8_exec_sha):
            ac10_bad = copy.deepcopy(base)
            ac10_bad["ac10ExtraImages"][0]["historical"]["preUseApprovalEstablished"] = True
            ac10_bad["ac10ExtraImages"][0]["historical"]["contemporaneousApprovalSha256"] = digest
            ac10_bad["ac10ExtraImages"][0]["historical"]["contemporaneousApprovalSignatureSha256"] = "9" * 64
            with self.assertRaisesRegex(BindingError, "ac10-pre-use-approval-requires-contemporaneous-sha256"):
                disp.validate_disposition(ac10_bad)

        # Duplicate P4 scan key raises BindingError instead of silently overwriting
        with tempfile.TemporaryDirectory() as td_str:
            dup_p4 = Path(td_str) / "dup-p4.json"
            p4_data = json.loads(disp.P4_RESULT.read_text(encoding="utf-8"))
            p4_data["internalSystemImagesVerifiedAndScanned"][1]["key"] = (
                p4_data["internalSystemImagesVerifiedAndScanned"][0]["key"]
            )
            dup_p4.write_text(json.dumps(p4_data, indent=2) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(BindingError, "duplicate-p4-scan-key"):
                disp.load_committed_scan_findings(dup_p4)

    def test_refuses_decided_at_before_management_inventory_capture(self) -> None:
        # After Stage P8 (2026-12-06T17:22:31Z) but before bound management-inventory capture (2026-12-07T01:03:38.077976Z)
        early = completed_disposition()
        early["decidedAtUtc"] = "2026-12-06T20:00:00Z"
        with self.assertRaisesRegex(BindingError, "decided-at-before-historical-execution"):
            disp.validate_disposition(early)

        just_after = completed_disposition()
        just_after["decidedAtUtc"] = "2026-12-07T01:03:39Z"
        summary = disp.validate_disposition(just_after)
        self.assertEqual(summary["status"], "valid-disposition-schema-and-bindings")

    def test_refuses_cross_stage_recovery_digest_reuse_extra_release_keys_and_forwards_mgmt_capture_path(self) -> None:
        doc_sha = "1" * 64
        sig_sha = "2" * 64
        p8_doc_sha = "3" * 64
        p8_sig_sha = "4" * 64

        # Reuse of P2 contemporaneous recovery digest in P8 amendment is refused
        p2_p8_dup = completed_disposition()
        p2_p8_dup["p2LaunchDiscrepancy"]["disposition"] = "recovered-contemporaneous-signature"
        p2_p8_dup["p2LaunchDiscrepancy"]["contemporaneousDecisionSha256"] = doc_sha
        p2_p8_dup["p2LaunchDiscrepancy"]["contemporaneousSignatureSha256"] = sig_sha
        p2_p8_dup["p8RunnerDiscrepancy"]["disposition"] = "recovered-signed-amendment"
        p2_p8_dup["p8RunnerDiscrepancy"]["signedAmendmentSha256"] = doc_sha
        p2_p8_dup["p8RunnerDiscrepancy"]["signedAmendmentSignatureSha256"] = p8_sig_sha
        with self.assertRaisesRegex(BindingError, "p8-signed-amendment-sha256-required"):
            disp.validate_disposition(p2_p8_dup)

        # Reuse of P2 or P8 recovery signature/doc digest in AC10 pre-use approval is refused
        p2_ac10_dup = completed_disposition()
        p2_ac10_dup["p2LaunchDiscrepancy"]["disposition"] = "recovered-contemporaneous-signature"
        p2_ac10_dup["p2LaunchDiscrepancy"]["contemporaneousDecisionSha256"] = doc_sha
        p2_ac10_dup["p2LaunchDiscrepancy"]["contemporaneousSignatureSha256"] = sig_sha
        p2_ac10_dup["ac10ExtraImages"][0]["historical"]["preUseApprovalEstablished"] = True
        p2_ac10_dup["ac10ExtraImages"][0]["historical"]["contemporaneousApprovalSha256"] = doc_sha
        p2_ac10_dup["ac10ExtraImages"][0]["historical"]["contemporaneousApprovalSignatureSha256"] = "5" * 64
        with self.assertRaisesRegex(BindingError, "ac10-pre-use-approval-requires-contemporaneous-sha256"):
            disp.validate_disposition(p2_ac10_dup)

        p8_ac10_dup = completed_disposition()
        p8_ac10_dup["p8RunnerDiscrepancy"]["disposition"] = "recovered-signed-amendment"
        p8_ac10_dup["p8RunnerDiscrepancy"]["signedAmendmentSha256"] = p8_doc_sha
        p8_ac10_dup["p8RunnerDiscrepancy"]["signedAmendmentSignatureSha256"] = p8_sig_sha
        p8_ac10_dup["p6WorkloadWebhookDisposition"]["historical"]["preUseApprovalEstablished"] = True
        p8_ac10_dup["p6WorkloadWebhookDisposition"]["historical"]["contemporaneousApprovalSha256"] = "6" * 64
        p8_ac10_dup["p6WorkloadWebhookDisposition"]["historical"]["contemporaneousApprovalSignatureSha256"] = p8_sig_sha
        with self.assertRaisesRegex(BindingError, "ac10-pre-use-approval-requires-contemporaneous-signature-sha256"):
            disp.validate_disposition(p8_ac10_dup)

        # Extra unknown gate flag inside releases is refused
        extra_rel = completed_disposition()
        extra_rel["releases"]["unexpectedGate"] = True
        with self.assertRaisesRegex(BindingError, "unexpected-releases-keys"):
            disp.validate_disposition(extra_rel)

        # verify_signed_disposition forwards custom mgmt_capture_result_path matching custom reconciliation_path
        with tempfile.TemporaryDirectory() as td_str:
            td = Path(td_str)
            custom_mgmt = td / "mgmt-result.json"
            mgmt_obj = json.loads(disp.MGMT_CAPTURE_RESULT.read_text(encoding="utf-8"))
            mgmt_obj["lastRequestUtc"] = "2026-12-07T02:00:00Z"
            custom_mgmt.write_text(json.dumps(mgmt_obj, indent=2) + "\n", encoding="utf-8")

            custom_rec = td / "reconciliation.json"
            rec_obj = json.loads(disp.RECONCILIATION.read_text(encoding="utf-8"))
            rec_obj["managementCaptureResultSha256"] = disp.file_sha256(custom_mgmt)
            custom_rec.write_text(json.dumps(rec_obj, indent=2) + "\n", encoding="utf-8")

            payload = completed_disposition()
            payload["reconciliationSha256"] = disp.file_sha256(custom_rec)
            payload_path, sig_path, fp = ssh_sign_temp(payload, td / "sig", disp.NAMESPACE)
            payload["pinnedKeyFingerprint"] = fp
            # Re-sign with pinned fp matching temp key
            payload_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
            sig_path.unlink()
            subprocess.run(
                ["ssh-keygen", "-Y", "sign", "-f", str(td / "sig/id_ed25519"), "-n", disp.NAMESPACE, str(payload_path)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            verified = disp.verify_signed_disposition(
                payload_path,
                sig_path,
                reconciliation_path=custom_rec,
                mgmt_capture_result_path=custom_mgmt,
                pinned_fp=fp,
            )
            self.assertEqual(verified["status"], "verified-signed-disposition")

            # Non-finite JSON constants (NaN / Infinity) fail closed in check CLI and verify_signed_disposition
            nan_payload = completed_disposition()
            nan_payload["pinnedKeyFingerprint"] = fp
            nan_payload["extraNote"] = "SENTINEL_NAN"
            nan_path = td / "nan-disp.json"
            nan_path.write_text(
                json.dumps(nan_payload, indent=2).replace('"SENTINEL_NAN"', "NaN") + "\n",
                encoding="utf-8",
            )
            self.assertEqual(disp.main(["check", "--input", str(nan_path)]), 1)
            subprocess.run(
                ["ssh-keygen", "-Y", "sign", "-f", str(td / "sig/id_ed25519"), "-n", disp.NAMESPACE, str(nan_path)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            with self.assertRaisesRegex(BindingError, "non-finite-json-constant:NaN"):
                disp.verify_signed_disposition(
                    nan_path,
                    nan_path.with_suffix(".json.sig"),
                    pinned_fp=fp,
                )


if __name__ == "__main__":
    unittest.main()
