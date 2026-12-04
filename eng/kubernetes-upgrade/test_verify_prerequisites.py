#!/usr/bin/env python3
"""Unit tests for eng/kubernetes-upgrade/verify_prerequisites.py."""

from __future__ import annotations

from datetime import datetime, timezone
from functools import partial
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_prerequisites as vp


def _write_ticket_states(root: Path, story40: str, story427: str) -> None:
    breakdown = root / vp.BREAKDOWN
    breakdown.parent.mkdir(parents=True, exist_ok=True)
    breakdown.write_text(
        f'[[entry]]\nid = 0\nv6_key = "{vp.STORY_40}"\n\n'
        f'[[entry]]\nid = 27\nv6_key = "{vp.STORY_427}"\n',
        encoding="utf-8",
    )
    for ident, status in ((0, story40), (27, story427)):
        (breakdown.parent / f"story-{ident}-plan.md").write_text(
            f'---\nticket: {ident}\nstatus: "{status}"\ntype: feature\n---\n', encoding="utf-8",
        )


def _write_json(path: Path, payload: dict) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode("utf-8")
    path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def _sign(key_path: Path, namespace: str, target: Path) -> None:
    Path(f"{target}.sig").unlink(missing_ok=True)
    subprocess.run(
        ["ssh-keygen", "-Y", "sign", "-f", str(key_path), "-n", namespace, str(target)],
        check=True,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )


def _create_keypair(
    tmpdir: Path,
    principal: str,
    namespaces: str,
    name: str = "admin",
) -> tuple[Path, Path, str]:
    key_path = tmpdir / f"key_{name}"
    subprocess.run(
        ["ssh-keygen", "-t", "ed25519", "-N", "", "-f", str(key_path), "-q"],
        check=True,
    )
    pub = Path(f"{key_path}.pub").read_text(encoding="utf-8").strip().split()
    signers = tmpdir / f"allowed_signers_{name}"
    signers.write_text(
        f'{principal} namespaces="{namespaces}" {pub[0]} {pub[1]}\n',
        encoding="utf-8",
    )
    fp = vp._ssh_public_key_fingerprint(pub[0], pub[1])
    assert fp is not None
    return key_path, signers, fp


class VerifyPrerequisitesTests(unittest.TestCase):
    def _build_story40_bundle(
        self,
        root: Path,
        key_path: Path,
        *,
        rid: str = "20261130t163256z",
        gate_expires: str = "2026-12-01T16:33:07Z",
        policy_window_end: str | None = "2026-12-01T16:00:00Z",
        include_maintenance_window: bool = True,
        prepared_at: str = "2026-11-30T16:33:07Z",
        validated_at: str = "2026-11-30T16:35:00Z",
        proof_expires: str = "2026-12-01T17:14:32Z",
        keycloak_proof_result: str = "pass",
        cleanup_result: str = "pass",
        dry_run: bool = False,
        max_age: object = 86400,
        cleanup_rid: str | None = None,
        gate_policy_sha_override: str | None = None,
        omit_manifest_input: bool = False,
    ) -> Path:
        bundle = root / "s40"
        hashes: dict[str, str] = {}
        policy_payload: dict = {"recoveryId": rid, "preparedAt": prepared_at}
        if include_maintenance_window:
            policy_payload["maintenanceWindow"] = (
                {"exclusiveEnd": policy_window_end} if policy_window_end is not None else {}
            )
        hashes["policy/recovery-policy.json"] = _write_json(
            bundle / "policy/recovery-policy.json", policy_payload
        )
        hashes["cleanup/restore-target-cleanup.json"] = _write_json(
            bundle / "cleanup/restore-target-cleanup.json",
            {
                "recoveryId": cleanup_rid if cleanup_rid is not None else rid,
                "verificationResult": cleanup_result,
            },
        )
        hashes["manifest/evidence-manifest.json"] = _write_json(
            bundle / "manifest/evidence-manifest.json",
            {"recoveryId": rid},
        )
        for rel, vr in (
            ("keycloak/keycloak-restore-proof.json", keycloak_proof_result),
            ("openbao/openbao-restore-proof.json", "pass"),
            ("memories/memories-restore-proof.json", "pass"),
        ):
            hashes[rel] = _write_json(
                bundle / rel,
                {
                    "recoveryId": rid,
                    "verificationResult": vr,
                    "expiresAt": proof_expires,
                },
            )
        hashes["gate/backup-gate.json"] = _write_json(
            bundle / "gate/backup-gate.json",
            {
                "recoveryId": rid,
                "verificationResult": "pass",
                "expiresAt": gate_expires,
                "maximumProofAgeSeconds": max_age,
                "policySha256": (
                    gate_policy_sha_override
                    if gate_policy_sha_override is not None
                    else hashes["policy/recovery-policy.json"]
                ),
                "evidenceManifestSha256": hashes["manifest/evidence-manifest.json"],
            },
        )
        inputs_map = {k: {"sha256": v} for k, v in hashes.items()}
        if omit_manifest_input:
            inputs_map.pop("manifest/evidence-manifest.json", None)
        _write_json(
            bundle / "validation/validation.json",
            {
                "recoveryId": rid,
                "verificationResult": "pass",
                "dryRun": dry_run,
                "validatedAt": validated_at,
                "policySha256": hashes["policy/recovery-policy.json"],
                "gateSha256": hashes["gate/backup-gate.json"],
                "evidenceManifestSha256": hashes["manifest/evidence-manifest.json"],
                "inputs": inputs_map,
            },
        )
        for rel in vp.STORY_40_SIGNED_FILES:
            _sign(key_path, "hexalith-recovery", bundle / rel)
        return bundle

    def _build_story427_bundle(
        self,
        root: Path,
        key_path: Path,
        *,
        etcd_expires: str = "2026-12-01T16:21:00Z",
        acceptance_expires: str = "2026-12-01T16:00:00Z",
        health_expires: str = "2026-12-01T16:00:00Z",
        console_expires: str = "2026-12-01T16:00:00Z",
        native_expires: str = "2026-12-01T16:22:14Z",
        break_cross_hash: bool = False,
        ret_accepted: bool = True,
        incident_required: bool = False,
        auth_postflight: str = "passed",
        acceptance_sha_override: str | None = None,
        mutate_postflight_input_key: bool = False,
        native_ok: bool = True,
        health_vr: str = "pass",
        console_vr: str = "pass",
        node_certs_ok: bool = True,
        native_cluster_uid: str | None = None,
        non_dict_restoration: bool = False,
        none_etcd_fields: bool = False,
    ) -> tuple[Path, Path]:
        accept_path = root / "s427-accept/result.json"
        post_dir = root / "s427-post"
        cluster_uid = "b5860674-1d1e-4a3b-b413-e1bb3b9a4557"
        config_sha = None if none_etcd_fields else "0d1ec4a860a21e2efb94de79674b0e8ad09575684c6f19312d17b96ed29ce452"
        exec_id = "s427-exec-20261130t160426z"

        _write_json(
            post_dir / "native-access.json",
            {
                "verificationResult": "pass" if native_ok else "fail",
                "administratorAccessVerified": native_ok,
                "directPrivateAccess": native_ok,
                "sourceClusterUid": native_cluster_uid if native_cluster_uid is not None else cluster_uid,
                "expiresAt": native_expires,
            },
        )
        etcd_pt_sha = _write_json(
            post_dir / "external-etcd-recovery-point.json",
            {
                "verificationResult": "pass",
                "snapshotIntegrityVerified": True,
                "independentReadbackVerified": True,
                "encrypted": True,
                "sourceClusterUid": cluster_uid,
                "configurationSha256": config_sha,
                "revision": None if none_etcd_fields else 53566208,
                "keyCount": None if none_etcd_fields else 2238,
                "keyHash": None if none_etcd_fields else "abc123",
                "immutableOffNodeVersion": "1796055660731686",
                "expiresAt": etcd_expires,
            },
        )
        _write_json(
            post_dir / "external-etcd-isolated-restore.json",
            {
                "verificationResult": "pass",
                "isolated": True,
                "sourceFenced": True,
                "memberHealthy": True,
                "cleanupVerified": True,
                "recoveryPointSha256": "wrong-sha" if break_cross_hash else etcd_pt_sha,
                "sourceClusterUid": cluster_uid,
                "revision": None if none_etcd_fields else 53566208,
                "keyCount": None if none_etcd_fields else 2238,
                "keyHash": None if none_etcd_fields else "abc123",
                "actualEtcdRestoration": (
                    "not-a-dict"
                    if non_dict_restoration
                    else {
                        "restoration": {
                            "sourceAndTargetVisibleStateEqual": True,
                            "nativeHashkvEqual": True,
                        }
                    }
                ),
                "expiresAt": etcd_expires,
            },
        )
        node_sha = _write_json(
            post_dir / "node-recovery-bundle.json",
            {
                "verificationResult": "pass",
                "encrypted": True,
                "independentReadbackVerified": True,
                "ownerModesPreserved": True,
                "testedRecoveryProcedure": True,
                "recoveryPointSha256": etcd_pt_sha,
                "configurationSha256": config_sha,
                "sourceClusterUid": cluster_uid,
                "immutableOffNodeVersion": "1796055686271932",
                "actualFileRestoration": (
                    ["not-a-dict"]
                    if non_dict_restoration
                    else {
                        "restoration": {
                            "allIncludedDiscoveredCertificateKeyPairsMatch": node_certs_ok,
                        }
                    }
                ),
                "expiresAt": etcd_expires,
            },
        )
        health_sha = _write_json(
            post_dir / "post-retirement-health.json",
            {
                "verificationResult": health_vr,
                "sourceClusterUid": cluster_uid,
                "expiresAt": health_expires,
            },
        )
        console_sha = _write_json(
            post_dir / "external-console-denial.json",
            {
                "verificationResult": console_vr,
                "sourceClusterUid": cluster_uid,
                "expiresAt": console_expires,
            },
        )

        pf_inputs = {
            "external-console-denial.json": console_sha,
            "external-etcd-recovery-point.json": etcd_pt_sha,
            "node-recovery-bundle.json": node_sha,
            "post-retirement-health.json": health_sha,
        }
        acc_sha = _write_json(
            post_dir / "retirement-acceptance.json",
            {
                "accepted": ret_accepted,
                "executionAttemptId": exec_id,
                "postflightInputs": pf_inputs,
                "expiresAt": acceptance_expires,
            },
        )
        outcome_pf_inputs = dict(pf_inputs)
        if mutate_postflight_input_key:
            outcome_pf_inputs["post-retirement-health.json"] = "0" * 64
        _write_json(
            accept_path,
            {
                "attemptId": "s427-accept-test",
                "state": "accepted",
                "productionRetirementAccepted": True,
                "incidentDecisionRequired": incident_required,
                "outcome": {
                    "acceptanceSha256": (
                        acceptance_sha_override if acceptance_sha_override is not None else acc_sha
                    ),
                    "authenticatedPostflight": auth_postflight,
                    "executionAttemptId": exec_id,
                    "managerAndAdmissionAbsent": True,
                    "namespaceStorageAndRetainedContentPreserved": True,
                    "postflightInputs": outcome_pf_inputs,
                },
            },
        )

        _sign(key_path, "hexalith-retirement", accept_path)
        for rel in vp.STORY_427_POSTFLIGHT_FILES:
            _sign(key_path, "hexalith-retirement", post_dir / rel)
        return accept_path, post_dir

    # ---- Story 4.0 tests ----

    def test_story40_valid_fresh_passes_and_window_gate_proof_expiries_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            key, signers, fp = _create_keypair(
                root, vp.PINNED_ADMIN_PRINCIPAL, "hexalith-recovery"
            )
            bundle = self._build_story40_bundle(root, key)

            fresh_now = datetime(2026, 11, 30, 17, 0, 0, tzinfo=timezone.utc)
            fresh_res = vp.verify_story_40(bundle, signers, fresh_now, expected_fingerprint=fp)
            self.assertTrue(fresh_res["passed"], fresh_res["blockingReasons"])
            self.assertEqual(fresh_res["bundleId"], "20261130t163256z")
            self.assertNotIn("bundlePath", fresh_res)

            window_exp = vp.verify_story_40(
                bundle, signers, datetime(2026, 12, 1, 16, 10, 0, tzinfo=timezone.utc),
                expected_fingerprint=fp,
            )
            self.assertFalse(window_exp["passed"])
            self.assertIn("story-4.0-policy-window-expired", window_exp["blockingReasons"])

            gate_exp = vp.verify_story_40(
                bundle, signers, datetime(2026, 12, 1, 16, 40, 0, tzinfo=timezone.utc),
                expected_fingerprint=fp,
            )
            self.assertFalse(gate_exp["passed"])
            self.assertIn("story-4.0-backup-gate-expired", gate_exp["blockingReasons"])

    def test_story40_proof_expiry_and_fail_result_refuse(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            key, signers, fp = _create_keypair(
                root, vp.PINNED_ADMIN_PRINCIPAL, "hexalith-recovery"
            )
            now = datetime(2026, 11, 30, 17, 0, 0, tzinfo=timezone.utc)
            b_exp = self._build_story40_bundle(
                root / "exp", key, proof_expires="2026-11-30T16:59:59Z"
            )
            r_exp = vp.verify_story_40(b_exp, signers, now, expected_fingerprint=fp)
            self.assertFalse(r_exp["passed"])
            self.assertIn(
                "story-4.0-proof-expired-or-failed:keycloak/keycloak-restore-proof.json",
                r_exp["blockingReasons"],
            )

            b_fail = self._build_story40_bundle(
                root / "fail", key, keycloak_proof_result="fail"
            )
            r_fail = vp.verify_story_40(b_fail, signers, now, expected_fingerprint=fp)
            self.assertFalse(r_fail["passed"])
            self.assertIn(
                "story-4.0-proof-expired-or-failed:keycloak/keycloak-restore-proof.json",
                r_fail["blockingReasons"],
            )

    def test_story40_isolated_policy_age_subsecond_negative_and_future_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            key, signers, fp = _create_keypair(
                root, vp.PINNED_ADMIN_PRINCIPAL, "hexalith-recovery"
            )
            # Isolated policy age exceeded (gate/window/proofs still future)
            b_age = self._build_story40_bundle(
                root / "age",
                key,
                prepared_at="2026-11-29T16:00:00Z",
                gate_expires="2026-12-02T00:00:00Z",
                policy_window_end="2026-12-02T00:00:00Z",
                proof_expires="2026-12-02T00:00:00Z",
            )
            r_age = vp.verify_story_40(
                b_age, signers, datetime(2026, 11, 30, 17, 0, 0, tzinfo=timezone.utc),
                expected_fingerprint=fp,
            )
            self.assertFalse(r_age["passed"])
            self.assertEqual(r_age["blockingReasons"], ["story-4.0-policy-age-exceeded"])

            # Sub-second negative delta (now < preparedAt by 0.5s) must fail closed
            b_neg = self._build_story40_bundle(
                root / "neg",
                key,
                prepared_at="2026-11-30T16:33:07Z",
                validated_at="2026-11-30T16:33:06Z",
            )
            r_neg = vp.verify_story_40(
                b_neg, signers, datetime(2026, 11, 30, 16, 33, 6, 500000, tzinfo=timezone.utc),
                expected_fingerprint=fp,
            )
            self.assertFalse(r_neg["passed"])
            self.assertIn("story-4.0-policy-age-exceeded", r_neg["blockingReasons"])

            # Future validatedAt fails closed
            b_fut = self._build_story40_bundle(
                root / "fut", key, validated_at="2026-11-30T18:00:00Z"
            )
            r_fut = vp.verify_story_40(
                b_fut, signers, datetime(2026, 11, 30, 17, 0, 0, tzinfo=timezone.utc),
                expected_fingerprint=fp,
            )
            self.assertFalse(r_fut["passed"])
            self.assertIn("story-4.0-validation-timestamp-invalid", r_fut["blockingReasons"])

    def test_story40_fail_closed_cleanup_rid_dryrun_window_bool_maxage_bindings_symlinks_fingerprint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            key, signers, fp = _create_keypair(
                root, vp.PINNED_ADMIN_PRINCIPAL, "hexalith-recovery"
            )
            now = datetime(2026, 11, 30, 17, 0, 0, tzinfo=timezone.utc)

            # Cleanup failure
            r_cl = vp.verify_story_40(
                self._build_story40_bundle(root / "cl", key, cleanup_result="fail"),
                signers, now, expected_fingerprint=fp,
            )
            self.assertFalse(r_cl["passed"])
            self.assertIn("story-4.0-binding-failed:cleanupPass", r_cl["blockingReasons"])

            # recoveryId mismatch
            r_rid = vp.verify_story_40(
                self._build_story40_bundle(root / "rid", key, cleanup_rid="other-rid"),
                signers, now, expected_fingerprint=fp,
            )
            self.assertFalse(r_rid["passed"])
            self.assertIn(
                "story-4.0-binding-failed:recoveryId:cleanup/restore-target-cleanup.json",
                r_rid["blockingReasons"],
            )

            # dryRun: True
            r_dry = vp.verify_story_40(
                self._build_story40_bundle(root / "dry", key, dry_run=True),
                signers, now, expected_fingerprint=fp,
            )
            self.assertFalse(r_dry["passed"])
            self.assertIn("story-4.0-binding-failed:validationNotDryRun", r_dry["blockingReasons"])

            # Missing maintenanceWindow fails closed
            r_mw = vp.verify_story_40(
                self._build_story40_bundle(root / "mw", key, include_maintenance_window=False),
                signers, now, expected_fingerprint=fp,
            )
            self.assertFalse(r_mw["passed"])
            self.assertIn("story-4.0-policy-window-expired", r_mw["blockingReasons"])

            # bool max_age rejected
            r_bool = vp.verify_story_40(
                self._build_story40_bundle(root / "bool", key, max_age=True),
                signers, now, expected_fingerprint=fp,
            )
            self.assertFalse(r_bool["passed"])
            self.assertIn("story-4.0-policy-age-exceeded", r_bool["blockingReasons"])

            # gate.policySha256 mismatch
            r_gpol = vp.verify_story_40(
                self._build_story40_bundle(root / "gpol", key, gate_policy_sha_override="0" * 64),
                signers, now, expected_fingerprint=fp,
            )
            self.assertFalse(r_gpol["passed"])
            self.assertIn("story-4.0-binding-failed:gatePolicySha256Matches", r_gpol["blockingReasons"])

            # Missing input hash (no None == None bypass)
            r_inp = vp.verify_story_40(
                self._build_story40_bundle(root / "inp", key, omit_manifest_input=True),
                signers, now, expected_fingerprint=fp,
            )
            self.assertFalse(r_inp["passed"])
            self.assertIn(
                "story-4.0-binding-failed:input:manifest/evidence-manifest.json",
                r_inp["blockingReasons"],
            )

            # Pinned fingerprint mismatch
            b_ok = self._build_story40_bundle(root / "fp", key)
            r_fp = vp.verify_story_40(
                b_ok, signers, now, expected_fingerprint="SHA256:WrongFingerprint"
            )
            self.assertFalse(r_fp["passed"])
            self.assertFalse(r_fp["trustRootValid"])

            # Symlink refusal on signed record
            gate_p = b_ok / "gate/backup-gate.json"
            real_copy = root / "real_gate.json"
            real_copy.write_bytes(gate_p.read_bytes())
            gate_p.unlink()
            gate_p.symlink_to(real_copy)
            r_sym = vp.verify_story_40(b_ok, signers, now, expected_fingerprint=fp)
            self.assertFalse(r_sym["passed"])
            self.assertIn("story-4.0-missing:gate/backup-gate.json", r_sym["blockingReasons"])

    def test_story40_tampered_and_duplicate_json_key_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            key, signers, fp = _create_keypair(
                root, vp.PINNED_ADMIN_PRINCIPAL, "hexalith-recovery"
            )
            now = datetime(2026, 11, 30, 17, 0, 0, tzinfo=timezone.utc)
            bundle = self._build_story40_bundle(root, key)
            gate_path = bundle / "gate/backup-gate.json"
            gate_path.write_text('{"a": 1, "a": 2}\n', encoding="utf-8")
            res = vp.verify_story_40(bundle, signers, now, expected_fingerprint=fp)
            self.assertFalse(res["passed"])
            self.assertIn("story-4.0-signature-failed:gate/backup-gate.json", res["blockingReasons"])
            self.assertIn("story-4.0-malformed:gate/backup-gate.json", res["blockingReasons"])

    def test_story40_authenticates_only_the_pinned_signer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            principal = vp.PINNED_ADMIN_PRINCIPAL
            namespace = "hexalith-recovery"
            key, signers, fp = _create_keypair(root, principal, namespace)
            other, _, _ = _create_keypair(root, principal, namespace, name="other")
            other_type, other_key, *_ = Path(f"{other}.pub").read_text(encoding="utf-8").split()
            trusted_entry = signers.read_text(encoding="utf-8")
            bundle = self._build_story40_bundle(root, key)
            gate = bundle / "gate/backup-gate.json"
            now = datetime(2026, 11, 30, 17, tzinfo=timezone.utc)
            for other_entry in (
                f'* namespaces="{namespace}" {other_type} {other_key}',
                f'{principal} namespaces="hexalith-*" {other_type} {other_key}',
            ):
                with self.subTest(entry=other_entry.split()[0]):
                    signers.write_text(f"{trusted_entry}{other_entry}\n", encoding="utf-8")
                    _sign(key, namespace, gate)
                    trusted = vp.verify_story_40(bundle, signers, now, expected_fingerprint=fp)
                    self.assertTrue(trusted["passed"], trusted["blockingReasons"])

                    _sign(other, namespace, gate)
                    rejected = vp.verify_story_40(bundle, signers, now, expected_fingerprint=fp)
                    self.assertTrue(rejected["trustRootValid"])
                    self.assertFalse(rejected["passed"])
                    self.assertIn(
                        "story-4.0-signature-failed:gate/backup-gate.json",
                        rejected["blockingReasons"],
                    )

            for certificate_option in ("cert-authority", "Cert-Authority"):
                with self.subTest(certificate_option=certificate_option):
                    signers.write_text(
                        trusted_entry.replace(" namespaces=", f" {certificate_option},namespaces="),
                        encoding="utf-8",
                    )
                    pinned_signers, reason = vp.read_pinned_allowed_signers(
                        signers, principal, namespace, fp
                    )
                    self.assertIsNone(pinned_signers)
                    self.assertEqual("trust-root-certificate-authority-not-permitted", reason)

    # ---- Story 4.27 tests ----

    def test_story427_verified_and_earliest_expiry_includes_all_seven_postflight_records(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            key, signers, fp = _create_keypair(
                root, vp.PINNED_ADMIN_PRINCIPAL, "hexalith-retirement"
            )
            now = datetime(2026, 11, 30, 16, 40, 0, tzinfo=timezone.utc)
            accept_p, post_d = self._build_story427_bundle(
                root / "ok", key,
                etcd_expires="2026-12-01T16:21:00Z",
                acceptance_expires="2026-12-01T16:00:00Z",
                health_expires="2026-12-01T15:30:00Z",
                console_expires="2026-12-01T16:00:00Z",
            )
            res = vp.verify_story_427(accept_p, post_d, signers, now, expected_fingerprint=fp)
            self.assertTrue(res["passed"], res["blockingReasons"])
            self.assertEqual(res["postRetirementRecovery"]["earliestExpiry"], "2026-12-01T15:30:00Z")

    def test_story427_negative_cases_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            key, signers, fp = _create_keypair(
                root, vp.PINNED_ADMIN_PRINCIPAL, "hexalith-retirement"
            )
            now = datetime(2026, 11, 30, 16, 40, 0, tzinfo=timezone.utc)

            # Cross-hash mismatch
            a, p = self._build_story427_bundle(root / "cross", key, break_cross_hash=True)
            r = vp.verify_story_427(a, p, signers, now, expected_fingerprint=fp)
            self.assertFalse(r["passed"])
            self.assertIn("post-retirement-etcd-isolated-restore-invalid-or-expired", r["blockingReasons"])

            # retirement-acceptance.json accepted=False and expired
            a, p = self._build_story427_bundle(root / "ra_false", key, ret_accepted=False)
            r = vp.verify_story_427(a, p, signers, now, expected_fingerprint=fp)
            self.assertFalse(r["passed"])
            self.assertIn("story-4.27-retirement-acceptance-invalid-or-expired", r["blockingReasons"])

            a, p = self._build_story427_bundle(
                root / "ra_exp", key, acceptance_expires="2026-11-30T16:00:00Z"
            )
            r = vp.verify_story_427(a, p, signers, now, expected_fingerprint=fp)
            self.assertFalse(r["passed"])
            self.assertIn("story-4.27-retirement-acceptance-invalid-or-expired", r["blockingReasons"])

            # accept-result acceptanceSha256, postflightInputs, authenticatedPostflight, incidentDecisionRequired
            for label, kwargs in (
                ("acc_sha", {"acceptance_sha_override": "f" * 64}),
                ("pf_inp", {"mutate_postflight_input_key": True}),
                ("auth_pf", {"auth_postflight": "failed"}),
                ("inc_req", {"incident_required": True}),
            ):
                a, p = self._build_story427_bundle(root / label, key, **kwargs)
                r = vp.verify_story_427(a, p, signers, now, expected_fingerprint=fp)
                self.assertFalse(r["passed"], label)
                self.assertIn("story-4.27-retirement-not-accepted", r["blockingReasons"], label)

            # native-access, health, console-denial, node-bundle failures, sourceClusterUid mismatch
            a, p = self._build_story427_bundle(root / "nat", key, native_ok=False)
            self.assertIn(
                "story-4.27-native-access-invalid-or-expired",
                vp.verify_story_427(a, p, signers, now, expected_fingerprint=fp)["blockingReasons"],
            )
            a, p = self._build_story427_bundle(root / "hlth", key, health_vr="fail")
            self.assertIn(
                "story-4.27-post-retirement-health-invalid-or-expired",
                vp.verify_story_427(a, p, signers, now, expected_fingerprint=fp)["blockingReasons"],
            )
            a, p = self._build_story427_bundle(root / "cons", key, console_vr="fail")
            self.assertIn(
                "story-4.27-external-console-denial-invalid-or-expired",
                vp.verify_story_427(a, p, signers, now, expected_fingerprint=fp)["blockingReasons"],
            )
            a, p = self._build_story427_bundle(root / "node", key, node_certs_ok=False)
            self.assertIn(
                "post-retirement-node-bundle-invalid-or-expired",
                vp.verify_story_427(a, p, signers, now, expected_fingerprint=fp)["blockingReasons"],
            )
            a, p = self._build_story427_bundle(root / "uid", key, native_cluster_uid="other-uid")
            self.assertIn(
                "story-4.27-source-cluster-uid-mismatch",
                vp.verify_story_427(a, p, signers, now, expected_fingerprint=fp)["blockingReasons"],
            )

            # Non-dict nested restoration does not crash and fails closed
            a, p = self._build_story427_bundle(root / "nondict", key, non_dict_restoration=True)
            r = vp.verify_story_427(a, p, signers, now, expected_fingerprint=fp)
            self.assertFalse(r["passed"])
            self.assertIn("post-retirement-etcd-isolated-restore-invalid-or-expired", r["blockingReasons"])
            self.assertIn("post-retirement-node-bundle-invalid-or-expired", r["blockingReasons"])

            # None == None missing etcd fields fail closed
            a, p = self._build_story427_bundle(root / "nonef", key, none_etcd_fields=True)
            r = vp.verify_story_427(a, p, signers, now, expected_fingerprint=fp)
            self.assertFalse(r["passed"])
            self.assertIn("post-retirement-etcd-point-invalid-or-expired", r["blockingReasons"])
            self.assertIn("post-retirement-etcd-isolated-restore-invalid-or-expired", r["blockingReasons"])
            self.assertIn("post-retirement-node-bundle-invalid-or-expired", r["blockingReasons"])

            # Signature tamper & pinned key mismatch
            a, p = self._build_story427_bundle(root / "sig", key)
            (p / "native-access.json").write_text(
                (p / "native-access.json").read_text(encoding="utf-8") + " ",
                encoding="utf-8",
            )
            r = vp.verify_story_427(a, p, signers, now, expected_fingerprint=fp)
            self.assertFalse(r["passed"])
            self.assertIn("story-4.27-signature-failed:native-access.json", r["blockingReasons"])

            r_fp = vp.verify_story_427(
                a, p, signers, now, expected_fingerprint="SHA256:WrongFingerprint"
            )
            self.assertFalse(r_fp["trustRootValid"])

    # ---- Procedure verification tests ----

    def test_verify_procedures_repo_and_fail_closed_cases(self) -> None:
        repo_root = Path(__file__).resolve().parents[2]
        proc = vp.verify_procedures(repo_root)
        self.assertTrue(proc["historicalMaintenancePreserved"])
        self.assertEqual(proc["historicalMaintenanceSha256"], vp.HISTORICAL_MAINTENANCE_SHA256)
        self.assertTrue(proc["successorBindsHistoricalDigest"])
        self.assertTrue(proc["successorBindsStory427AcceptanceDigest"])
        self.assertFalse(proc["successorSignatureValid"])
        self.assertFalse(proc["successorApproved"])

        real_hist = (repo_root / "eng/kubernetes-upgrade/MAINTENANCE.md").read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            key, signers, fp = _create_keypair(
                root, vp.PINNED_ADMIN_PRINCIPAL, "hexalith-upgrade"
            )

            # Drift + missing successor
            r1 = root / "r1"
            (r1 / "eng/kubernetes-upgrade").mkdir(parents=True)
            (r1 / "eng/kubernetes-upgrade/MAINTENANCE.md").write_text("drifted\n", encoding="utf-8")
            p1 = vp.verify_procedures(r1)
            self.assertIn("historical-maintenance-digest-drifted", p1["blockingReasons"])
            self.assertIn("successor-procedure-missing", p1["blockingReasons"])

            # Body spoof and unsigned frontmatter procedure_approved: true both fail closed
            r2 = root / "r2"
            (r2 / "eng/kubernetes-upgrade").mkdir(parents=True)
            (r2 / "eng/kubernetes-upgrade/MAINTENANCE.md").write_bytes(real_hist)
            succ2 = r2 / "eng/kubernetes-upgrade/MAINTENANCE-V2.md"
            succ2.write_text(
                "---\n"
                f"historical_proposal_sha256: '{vp.HISTORICAL_MAINTENANCE_SHA256}'\n"
                f"bound_story_427_acceptance_sha256: '{vp.STORY_427_ACCEPTED_RESULT_SHA256}'\n"
                "procedure_approved: false\n"
                "---\n\nprocedure_approved: true\n",
                encoding="utf-8",
            )
            p2 = vp.verify_procedures(r2, allowed_signers=signers, expected_fingerprint=fp)
            self.assertFalse(p2["successorApproved"])

            # Unsigned frontmatter procedure_approved: true still fails without SSH signature
            succ2.write_text(
                "---\n"
                f"historical_proposal_sha256: '{vp.HISTORICAL_MAINTENANCE_SHA256}'\n"
                f"bound_story_427_acceptance_sha256: '{vp.STORY_427_ACCEPTED_RESULT_SHA256}'\n"
                "procedure_approved: true\n"
                "---\n\n# Body\n",
                encoding="utf-8",
            )
            p2_unsigned = vp.verify_procedures(r2, allowed_signers=signers, expected_fingerprint=fp)
            self.assertFalse(p2_unsigned["successorApproved"])
            self.assertFalse(p2_unsigned["successorSignatureValid"])

            # With valid external signature, approval succeeds
            _sign(key, "hexalith-upgrade", succ2)
            p2_signed = vp.verify_procedures(r2, allowed_signers=signers, expected_fingerprint=fp)
            self.assertTrue(p2_signed["successorSignatureValid"])
            self.assertTrue(p2_signed["successorApproved"], p2_signed["blockingReasons"])

            # Wrong bound_story_427_acceptance_sha256 fails closed even if signed
            succ2.write_text(
                "---\n"
                f"historical_proposal_sha256: '{vp.HISTORICAL_MAINTENANCE_SHA256}'\n"
                "bound_story_427_acceptance_sha256: '0000'\n"
                "procedure_approved: true\n"
                "---\n",
                encoding="utf-8",
            )
            _sign(key, "hexalith-upgrade", succ2)
            p2_bad427 = vp.verify_procedures(r2, allowed_signers=signers, expected_fingerprint=fp)
            self.assertFalse(p2_bad427["successorApproved"])
            self.assertIn(
                "successor-procedure-missing-story-4.27-acceptance-digest",
                p2_bad427["blockingReasons"],
            )

            # Symlink refusal on MAINTENANCE-V2.md
            real_succ = root / "real_v2.md"
            real_succ.write_bytes(succ2.read_bytes())
            succ2.unlink()
            succ2.symlink_to(real_succ)
            p2_sym = vp.verify_procedures(r2)
            self.assertIn("successor-procedure-missing", p2_sym["blockingReasons"])

    def test_detached_procedure_approval_requires_exact_runbook_and_trust(self) -> None:
        relative = Path("eng/kubernetes-upgrade")
        source = Path(__file__).resolve().parents[2] / relative
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            key, signers, fp = _create_keypair(
                root, vp.PINNED_ADMIN_PRINCIPAL, "hexalith-upgrade"
            )
            (root / relative).mkdir(parents=True)
            historical = root / relative / "MAINTENANCE.md"
            successor = root / relative / "MAINTENANCE-V2.md"
            historical.write_bytes((source / historical.name).read_bytes())
            approved = (source / successor.name).read_bytes()
            successor.write_bytes(approved)
            approval_copy = root / successor.name
            approval_copy.write_bytes(approved)
            _sign(key, "hexalith-upgrade", approval_copy)
            signature = approval_copy.with_suffix(".md.sig")

            def verify():
                return vp.verify_procedures(
                    root,
                    allowed_signers=signers,
                    expected_fingerprint=fp,
                    procedure_signature=signature,
                )

            self.assertTrue(verify()["successorApproved"])
            self.assertFalse(
                vp.verify_procedures(root, allowed_signers=signers, procedure_signature=signature)[
                    "successorApproved"
                ]
            )

            report_path = root / "prerequisites.json"
            missing = root / "no-evidence"
            with patch.object(
                vp, "evaluate_all", partial(vp.evaluate_all, expected_fingerprint=fp)
            ):
                exit_code = vp.main(
                    [
                        "--project-root", str(root),
                        "--story40-bundle", str(missing),
                        "--story40-trust", str(missing),
                        "--story427-accept", str(missing),
                        "--story427-postflight", str(missing),
                        "--story427-trust", str(missing),
                        "--procedure-signature", str(signature),
                        "--procedure-trust", str(signers),
                        "--now", "2026-11-30T17:00:00Z",
                        "--output", str(report_path),
                    ]
                )
            self.assertEqual(exit_code, 0)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertTrue(report["procedureVerification"]["successorApproved"])
            self.assertEqual(report["gateState"], "closed")
            self.assertFalse(report["mutationAuthorized"])

            historical.write_bytes(b"Changed historical proposal\n")
            self.assertFalse(verify()["successorApproved"])
            historical.write_bytes((source / historical.name).read_bytes())

            modified = approved.replace(b"procedure_approved: false", b"procedure_approved: true")
            successor.write_bytes(modified)
            approval_copy.write_bytes(modified)
            _sign(key, "hexalith-upgrade", approval_copy)
            report = verify()
            self.assertTrue(report["successorSignatureValid"])
            self.assertFalse(report["successorApproved"])

    # ---- Compatibility & semver tests ----

    def test_hop_compatibility_and_semver_edge_cases(self) -> None:
        hop1 = vp.evaluate_hop_compatibility("1.35", vp.DEFAULT_POST_RETIREMENT_COMPONENTS)
        self.assertTrue(hop1["compatible"], hop1["blockingReasons"])
        self.assertTrue(any("ipvs" in w for w in hop1["warnings"]))

        hop2 = vp.evaluate_hop_compatibility("1.36", vp.DEFAULT_POST_RETIREMENT_COMPONENTS)
        self.assertFalse(hop2["compatible"])
        self.assertIn("calico-upgrade-required-for-1.36", hop2["blockingReasons"])
        self.assertIn("velero-upgrade-required-for-1.36", hop2["blockingReasons"])
        self.assertIn("openebs-localpv-1.36-verification-or-upgrade-required", hop2["blockingReasons"])

        # Hop 1 OpenEBS failure must append blocker and flip compatible to False
        bad_openebs = dict(vp.DEFAULT_POST_RETIREMENT_COMPONENTS, openebsLocalpv="4.3.0")
        r_oebs = vp.evaluate_hop_compatibility("1.35", bad_openebs)
        self.assertFalse(r_oebs["compatible"])
        self.assertIn("openebs-localpv-incompatible-for-1.35", r_oebs["blockingReasons"])

        # Pre-release semver rejected
        self.assertIsNone(vp.parse_semver("3.32.0-rc.1"))
        self.assertIsNone(vp.parse_semver("containerd://2.3.3-beta.1"))
        self.assertEqual(vp.parse_semver("containerd://2.3.3"), (2, 3, 3))
        self.assertEqual(vp.parse_semver("v3.32.0"), (3, 32, 0))

        # Boolean False == 0 rejected for KubeSphere counts
        for bad_ks in (
            {"kubesphereRuntimePods": False},
            {"kubesphereWebhooks": False},
            {"kubesphereRuntimePods": 1},
            {"kubesphereWebhooks": 1},
        ):
            comp = dict(vp.DEFAULT_POST_RETIREMENT_COMPONENTS, **bad_ks)
            self.assertFalse(vp.evaluate_hop_compatibility("1.35", comp)["compatible"])
            self.assertFalse(vp.evaluate_hop_compatibility("1.36", comp)["compatible"])

        # Invalid/removed/None kubeProxyMode rejected; iptables/nftables accepted
        for bad_mode in (None, "", "userspace", "unknown"):
            comp = dict(vp.DEFAULT_POST_RETIREMENT_COMPONENTS, kubeProxyMode=bad_mode)
            r_pm = vp.evaluate_hop_compatibility("1.35", comp)
            self.assertFalse(r_pm["compatible"])
            self.assertIn(f"kube-proxy-mode-unsupported:{bad_mode}", r_pm["blockingReasons"])
        for ok_mode in ("iptables", "nftables"):
            comp = dict(vp.DEFAULT_POST_RETIREMENT_COMPONENTS, kubeProxyMode=ok_mode)
            r_pm = vp.evaluate_hop_compatibility("1.35", comp)
            self.assertTrue(r_pm["compatible"])
            self.assertEqual(r_pm["warnings"], [])

        # Every component below minimum or None/unparseable fails on both 1.35 and 1.36
        below_cases = {
            "containerd": "1.7.20",
            "calico": "3.30.9",
            "velero": "1.17.9",
            "openebsLocalpv": "4.3.9",
            "cloudnativePg": "1.29.0",
            "certManager": "1.20.9",
            "dapr": "1.18.9",
            "traefik": "3.6.9",
            "metricsServer": "0.8.9",
            "coredns": "1.11.9",
        }
        for key, bad_val in below_cases.items():
            for minor in ("1.35", "1.36"):
                for val in (bad_val, None, "not-a-version"):
                    comp = dict(vp.DEFAULT_POST_RETIREMENT_COMPONENTS, **{key: val})
                    res = vp.evaluate_hop_compatibility(minor, comp)
                    self.assertFalse(res["compatible"], f"{key}={val} on {minor}")

        # Calico/Velero supportedRange on None vs <1.35
        r_none = vp.evaluate_hop_compatibility(
            "1.35", dict(vp.DEFAULT_POST_RETIREMENT_COMPONENTS, calico=None, velero=None)
        )
        self.assertEqual(r_none["componentMatrix"]["Calico/CNI"]["supportedRange"], "unknown")
        self.assertEqual(r_none["componentMatrix"]["Velero"]["supportedRange"], "unknown")
        r_old = vp.evaluate_hop_compatibility(
            "1.35", dict(vp.DEFAULT_POST_RETIREMENT_COMPONENTS, calico="3.30.0", velero="1.17.0")
        )
        self.assertEqual(r_old["componentMatrix"]["Calico/CNI"]["supportedRange"], "<1.35")
        self.assertEqual(r_old["componentMatrix"]["Velero"]["supportedRange"], "<1.35")

        # Unsupported target minor raises ValueError
        with self.assertRaises(ValueError):
            vp.evaluate_hop_compatibility("1.37", vp.DEFAULT_POST_RETIREMENT_COMPONENTS)

    def test_hop2_procedure_requires_its_own_approval_and_exact_hop1_lineage(self) -> None:
        source = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            key, signers, fp = _create_keypair(
                root, vp.PINNED_ADMIN_PRINCIPAL, "hexalith-upgrade"
            )
            target = root / "eng/kubernetes-upgrade"
            target.mkdir(parents=True)
            for name in ("MAINTENANCE.md", "MAINTENANCE-V2.md", "MAINTENANCE-V3.md"):
                (target / name).write_bytes((source / name).read_bytes())
            v2 = target / "MAINTENANCE-V2.md"
            v3 = target / "MAINTENANCE-V3.md"
            draft = v3.read_bytes()

            def verify(signature: Path) -> dict:
                return vp.verify_procedures(
                    root, allowed_signers=signers, expected_fingerprint=fp,
                    procedure_signature=signature, hop2=True,
                )

            _sign(key, "hexalith-upgrade", v2)
            self.assertFalse(verify(Path(f"{v2}.sig"))["successorSignatureValid"])

            # Exact pinned MAINTENANCE-V3.md with detached Administrator signature passes.
            _sign(key, "hexalith-upgrade", v3)
            v3_signature = Path(f"{v3}.sig")
            pinned_result = verify(v3_signature)
            self.assertTrue(pinned_result["successorSignatureValid"])
            self.assertTrue(pinned_result["successorApproved"])

            # Modified procedure_approved: false draft fails closed even when signed.
            modified_draft = draft + b"\n"
            v3.write_bytes(modified_draft)
            _sign(key, "hexalith-upgrade", v3)
            draft_result = verify(v3_signature)
            self.assertTrue(draft_result["successorSignatureValid"])
            self.assertFalse(draft_result["successorApproved"])

            approved = draft.replace(b"procedure_approved: false", b"procedure_approved: true")
            v3.write_bytes(approved)
            _sign(key, "hexalith-upgrade", v3)
            self.assertTrue(verify(v3_signature)["successorApproved"])

            v2.write_bytes(v2.read_bytes() + b"\n")
            self.assertIn(
                "successor-procedure-missing-hop-1-lineage",
                verify(v3_signature)["blockingReasons"],
            )

    def test_hop1_closeout_rejects_resigned_drift_and_future_records(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            key, signers, fp = _create_keypair(
                root, vp.PINNED_ADMIN_PRINCIPAL, "hexalith-upgrade"
            )
            outcome = root / "minor-hop-1.34-to-1.35.json"
            health = root / "post-upgrade-health.json"
            payload = {"recordedAt": "2026-11-30T19:12:17.025721Z", "targetVersion": "v1.35.11",
                       "versions": {"kubelet": "v1.35.11"}}
            with (
                patch.object(vp, "HOP_1_OUTCOME_SHA256", _write_json(outcome, payload)),
                patch.object(vp, "HOP_1_HEALTH_SHA256", _write_json(health, payload)),
            ):
                for path in (outcome, health):
                    _sign(key, "hexalith-upgrade", path)
                now = vp.parse_timestamp("2026-11-30T19:12:18Z")
                earlier = vp.parse_timestamp("2026-11-30T19:12:17Z")
                verified = vp.verify_hop1_closeout(root, signers, now, fp)
                self.assertTrue(verified["passed"])
                self.assertEqual(verified["acceptedOutcome"], payload)
                self.assertFalse(vp.verify_hop1_closeout(root, signers, earlier, fp)["passed"])

                _write_json(health, {**payload, "modified": True})
                _sign(key, "hexalith-upgrade", health)
                drift = vp.verify_hop1_closeout(root, signers, now, fp)
                self.assertFalse(drift["passed"])
                self.assertIsNone(drift["acceptedOutcome"])
                self.assertTrue(drift["records"][health.name]["signatureValid"])

    def test_hop2_historical_retirement_keeps_current_evidence_requirement(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            key, signers, fp = _create_keypair(
                root, vp.PINNED_ADMIN_PRINCIPAL, "hexalith-retirement"
            )
            acceptance, postflight = self._build_story427_bundle(root, key)
            document = json.loads(acceptance.read_bytes())
            document["finishedAt"] = "2026-11-30T16:25:32Z"
            digest = _write_json(acceptance, document)
            _sign(key, "hexalith-retirement", acceptance)
            after_expiry = vp.parse_timestamp("2026-12-02T00:00:00Z")
            with patch.object(vp, "STORY_427_ACCEPTED_RESULT_SHA256", digest):
                current = vp.verify_story_427(
                    acceptance, postflight, signers, after_expiry, expected_fingerprint=fp,
                )
                historical = vp.verify_story_427(
                    acceptance, postflight, signers, after_expiry, expected_fingerprint=fp,
                    historical_acceptance=True,
                )
            self.assertFalse(current["passed"])
            self.assertTrue(historical["passed"], historical["blockingReasons"])

    # ---- read_story_status, evaluate_all & CLI main() tests ----

    def test_read_story_status_and_evaluate_all_blockers_and_naive_now(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(vp.read_story_status(root, vp.STORY_40), "missing")
            _write_ticket_states(root, "in-progress", "done")
            dup = (root / vp.BREAKDOWN).parent / "story-duplicate-plan.md"
            dup.write_text('---\nticket: 0\nstatus: done\n---\n', encoding="utf-8")
            self.assertEqual(vp.read_story_status(root, vp.STORY_40), "unresolved")

            repo = root / "repo"
            _write_ticket_states(repo, "in-progress", "in-progress")
            archived = repo / "_bmad-output/initiative-platform/archive-v6/sprint-status.yaml"
            archived.parent.mkdir(parents=True)
            archived.write_text(f"  {vp.STORY_40}: done\n  {vp.STORY_427}: done\n", encoding="utf-8")
            (repo / "eng/kubernetes-upgrade").mkdir(parents=True)
            real_repo = Path(__file__).resolve().parents[2]
            (repo / "eng/kubernetes-upgrade/MAINTENANCE.md").write_bytes(
                (real_repo / "eng/kubernetes-upgrade/MAINTENANCE.md").read_bytes()
            )
            (repo / "eng/kubernetes-upgrade/MAINTENANCE-V2.md").write_bytes(
                (real_repo / "eng/kubernetes-upgrade/MAINTENANCE-V2.md").read_bytes()
            )
            key, signers, fp = _create_keypair(
                root, vp.PINNED_ADMIN_PRINCIPAL, "hexalith-recovery,hexalith-retirement"
            )
            b40 = self._build_story40_bundle(root, key)
            a427, p427 = self._build_story427_bundle(root, key)

            with self.assertRaises(ValueError):
                vp.evaluate_all(repo, b40, signers, a427, p427, signers, datetime(2026, 11, 30, 17, 0))

            report = vp.evaluate_all(
                repo, b40, signers, a427, p427, signers,
                datetime(2026, 11, 30, 17, 0, tzinfo=timezone.utc),
                expected_fingerprint=fp,
            )
            self.assertEqual(report["gateState"], "closed")
            self.assertFalse(report["mutationAuthorized"])
            self.assertIn("story-4.0-sprint-status:in-progress", report["hop1BlockingReasons"])
            self.assertIn("story-4.27-sprint-status:in-progress", report["hop1BlockingReasons"])
            self.assertIn("calico-upgrade-required-for-1.36", report["hop2BlockingReasons"])
            self.assertIn(
                "current-private-native-access-and-retirement-clearance-required",
                report["hop2BlockingReasons"],
            )
            self.assertIn(
                "fresh-post-hop-1-component-inventory-required", report["hop2BlockingReasons"]
            )

    def test_cli_main_flags_and_guards(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # --now "" and invalid/naive --now exit with code 2
            for bad_now in ("", "not-a-date", "2026-11-30T17:00:00"):
                with self.assertRaises(SystemExit) as ctx:
                    vp.main(["--now", bad_now])
                self.assertEqual(ctx.exception.code, 2, bad_now)

            # Symlink --output exits 2
            target = root / "real_out.json"
            target.write_text("{}", encoding="utf-8")
            sym_out = root / "sym_out.json"
            sym_out.symlink_to(target)
            with self.assertRaises(SystemExit) as ctx:
                vp.main(["--output", str(sym_out)])
            self.assertEqual(ctx.exception.code, 2)

            # Symlink --components and malformed --components exit 2
            bad_comp = root / "bad_comp.json"
            bad_comp.write_text('{"a": 1, "a": 2}\n', encoding="utf-8")
            with self.assertRaises(SystemExit) as ctx:
                vp.main(["--components", str(bad_comp)])
            self.assertEqual(ctx.exception.code, 2)

            sym_comp = root / "sym_comp.json"
            sym_comp.symlink_to(bad_comp)
            with self.assertRaises(SystemExit) as ctx:
                vp.main(["--components", str(sym_comp)])
            self.assertEqual(ctx.exception.code, 2)

            # Valid --components + --output + --now writes sanitized JSON
            comp_file = root / "comp.json"
            upgraded = dict(
                vp.DEFAULT_POST_RETIREMENT_COMPONENTS,
                calico="3.32.0",
                velero="1.19.0",
                openebsLocalpv="4.6.0",
            )
            comp_file.write_text(json.dumps(upgraded), encoding="utf-8")
            out_file = root / "out.json"
            rc = vp.main(
                [
                    "--components", str(comp_file),
                    "--now", "2026-11-30T17:00:00Z",
                    "--output", str(out_file),
                ]
            )
            self.assertEqual(rc, 0)
            parsed = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertTrue(parsed["compatibility"]["hop2_1_35_to_1_36"]["compatible"])
            self.assertEqual(parsed["evaluatedAt"], "2026-11-30T17:00:00Z")
            self.assertNotIn("/home/", out_file.read_text(encoding="utf-8"))

    def test_hop2_closeout_verifies_signed_packet_and_fails_closed_on_unsigned_or_drifted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            key, signers, fp = _create_keypair(
                root, vp.PINNED_ADMIN_PRINCIPAL, "hexalith-upgrade"
            )
            now = vp.parse_timestamp("2026-12-02T15:10:00Z")
            pvc_digest = "b7cfe9b7f663fa10d03e51f09313feb1e3015f6bdcaa3079d64eb1f103fe260b"
            versions = {
                "apiServer": "v1.36.7",
                "controllerManager": "v1.36.7",
                "scheduler": "v1.36.7",
                "kubeadm": "v1.36.7",
                "kubelet": "v1.36.7",
                "kubectl": "v1.36.7",
                "kubeProxy": "v1.36.7",
                "coreDNS": "v1.14.2",
                "containerd": "2.3.3",
                "externalEtcd": "3.6.5",
            }
            closeout_dir = root / "closeout"
            closeout_dir.mkdir()
            health_path = closeout_dir / "post-upgrade-health.json"
            hop2_path = closeout_dir / "minor-hop-1.35-to-1.36.json"
            result_path = closeout_dir / "upgrade-result.json"
            summary_path = root / "summary.md"

            def build_all(
                *,
                sign_all: bool = True,
                health_overrides: dict | None = None,
                hop2_overrides: dict | None = None,
                result_overrides: dict | None = None,
                sign_summary: bool = True,
                summary_bytes: bytes | None = None,
            ) -> tuple[str, str, str]:
                health_doc = {
                    "schemaVersion": 1,
                    "story": "4.1",
                    "recordedAt": "2026-12-02T15:01:00Z",
                    "verificationResult": "pass",
                    "kubernetesVersion": "v1.36.7",
                    "readyAndSchedulable": True,
                    "restoredWorkloadScope": True,
                    "preservedWorkloadPvcs": 30,
                    "pvcIdentityDigest": pvc_digest,
                }
                if health_overrides:
                    health_doc.update(health_overrides)
                h_sha = _write_json(health_path, health_doc)

                hop2_doc = {
                    "schemaVersion": 1,
                    "story": "4.1",
                    "recordedAt": "2026-12-02T15:01:00Z",
                    "verificationResult": "pass",
                    "sourceVersion": "v1.35.11",
                    "targetVersion": "v1.36.7",
                    "nodeReady": True,
                    "nodeUnschedulable": False,
                    "versions": dict(versions),
                    "hop1LineageSha256": {
                        "minor-hop-1.34-to-1.35.json": vp.HOP_1_OUTCOME_SHA256,
                        "post-upgrade-health.json": vp.HOP_1_HEALTH_SHA256,
                    },
                    "recordSha256": {"post-upgrade-health.json": h_sha},
                }
                if hop2_overrides:
                    hop2_doc.update(hop2_overrides)
                m_sha = _write_json(hop2_path, hop2_doc)

                result_doc = {
                    "schemaVersion": 1,
                    "story": "4.1",
                    "completedAt": "2026-12-02T15:01:00Z",
                    "verificationResult": "pass",
                    "sourceVersion": "v1.34.9",
                    "targetVersion": "v1.36.7",
                    "finalClusterVersions": dict(hop2_doc["versions"])
                    if isinstance(hop2_doc.get("versions"), dict)
                    else dict(versions),
                    "pvcCount": 30,
                    "pvcIdentityDigest": pvc_digest,
                    "hop1": {
                        "result": "pass",
                        "outcomeSha256": vp.HOP_1_OUTCOME_SHA256,
                        "healthSha256": vp.HOP_1_HEALTH_SHA256,
                    },
                    "hop2": {
                        "result": "pass",
                        "outcomeSha256": m_sha,
                        "healthSha256": h_sha,
                    },
                    "workloadOutcomes": {
                        "keycloak": {"result": "pass"},
                        "openbao": {"result": "pass"},
                        "memories": {"result": "pass"},
                        "forgejoAndRunner": {"result": "pass"},
                    },
                }
                if result_overrides:
                    result_doc.update(result_overrides)
                r_sha = _write_json(result_path, result_doc)

                if summary_bytes is None:
                    summary_path.write_text(
                        f"# Sanitized Hop 2 closeout\n{m_sha}\n{h_sha}\n{r_sha}\n",
                        encoding="utf-8",
                    )
                else:
                    summary_path.write_bytes(summary_bytes)

                for p in (health_path, hop2_path, result_path):
                    sig = Path(f"{p}.sig")
                    if sig.exists():
                        sig.unlink()
                    if sign_all:
                        _sign(key, "hexalith-upgrade", p)
                sum_sig = Path(f"{summary_path}.sig")
                if sum_sig.exists():
                    sum_sig.unlink()
                if sign_summary:
                    _sign(key, "hexalith-upgrade", summary_path)
                return m_sha, h_sha, r_sha

            # 1. Valid signed packet + bound signed summary passes
            build_all()
            ok = vp.verify_hop2_closeout(
                closeout_dir, signers, now, expected_fingerprint=fp, summary_path=summary_path
            )
            self.assertTrue(ok["passed"], ok["blockingReasons"])
            self.assertTrue(ok["storyCompletionEligible"])
            self.assertTrue(ok["summaryVerified"])
            self.assertEqual(ok["acceptedResult"]["targetVersion"], "v1.36.7")

            # 2. Symlinked directory & non-directory file fail closed
            sym_dir = root / "sym-closeout"
            sym_dir.symlink_to(closeout_dir)
            sym_res = vp.verify_hop2_closeout(
                sym_dir, signers, now, expected_fingerprint=fp, summary_path=summary_path
            )
            self.assertFalse(sym_res["passed"])
            self.assertIn("signed-hop-2-closeout-directory-invalid", sym_res["blockingReasons"])

            file_not_dir = vp.verify_hop2_closeout(
                summary_path, signers, now, expected_fingerprint=fp, summary_path=summary_path
            )
            self.assertFalse(file_not_dir["passed"])
            self.assertIn("signed-hop-2-closeout-directory-invalid", file_not_dir["blockingReasons"])

            # 3. Missing summary signature, cross-artifact substitution, and non-UTF-8 summary fail closed
            build_all(sign_summary=False)
            no_sum = vp.verify_hop2_closeout(
                closeout_dir, signers, now, expected_fingerprint=fp, summary_path=summary_path
            )
            self.assertFalse(no_sum["passed"])
            self.assertIn("signed-sanitized-summary-required", no_sum["blockingReasons"])

            build_all(summary_bytes=b"# Unrelated signed hexalith-upgrade artifact\n")
            sub = vp.verify_hop2_closeout(
                closeout_dir, signers, now, expected_fingerprint=fp, summary_path=summary_path
            )
            self.assertFalse(sub["passed"])
            self.assertFalse(sub["summaryVerified"])
            self.assertIn("signed-sanitized-summary-binding-mismatch", sub["blockingReasons"])

            build_all(summary_bytes=b"\xff\xfeinvalid-utf8")
            bad_utf8 = vp.verify_hop2_closeout(
                closeout_dir, signers, now, expected_fingerprint=fp, summary_path=summary_path
            )
            self.assertFalse(bad_utf8["passed"])
            self.assertFalse(bad_utf8["summaryVerified"])
            self.assertIn("signed-sanitized-summary-binding-mismatch", bad_utf8["blockingReasons"])

            # 4. Unsigned JSON records, invalid schemaVersion, non-passing result / wrong story
            build_all(sign_all=False, sign_summary=False)
            unsigned = vp.verify_hop2_closeout(
                closeout_dir, signers, now, expected_fingerprint=fp, summary_path=summary_path
            )
            self.assertFalse(unsigned["passed"])
            self.assertIn(
                "hop-2-closeout-signature-failed:upgrade-result.json",
                unsigned["blockingReasons"],
            )

            build_all(
                hop2_overrides={"schemaVersion": True, "story": "4.2"},
                health_overrides={"schemaVersion": 2, "verificationResult": "fail"},
                result_overrides={"schemaVersion": "1", "verificationResult": "incomplete"},
            )
            bad_meta = vp.verify_hop2_closeout(
                closeout_dir, signers, now, expected_fingerprint=fp, summary_path=summary_path
            )
            self.assertFalse(bad_meta["passed"])
            for expected_code in (
                "hop-2-closeout-schema-invalid:minor-hop-1.35-to-1.36.json",
                "hop-2-closeout-schema-invalid:post-upgrade-health.json",
                "hop-2-closeout-schema-invalid:upgrade-result.json",
                "hop-2-closeout-result-failed:minor-hop-1.35-to-1.36.json",
                "hop-2-closeout-result-failed:post-upgrade-health.json",
                "hop-2-closeout-result-failed:upgrade-result.json",
            ):
                self.assertIn(expected_code, bad_meta["blockingReasons"])

            # 5. Future timestamp and out-of-order completedAt < max(hop2_ts, health_ts) fail closed
            build_all(result_overrides={"completedAt": "2026-12-02T15:11:00Z"})
            fut = vp.verify_hop2_closeout(
                closeout_dir, signers, now, expected_fingerprint=fp, summary_path=summary_path
            )
            self.assertFalse(fut["passed"])
            self.assertIn(
                "hop-2-closeout-timestamp-invalid:upgrade-result.json",
                fut["blockingReasons"],
            )

            build_all(
                health_overrides={"recordedAt": "2026-12-02T15:05:00Z"},
                result_overrides={"completedAt": "2026-12-02T15:04:59Z"},
            )
            order = vp.verify_hop2_closeout(
                closeout_dir, signers, now, expected_fingerprint=fp, summary_path=summary_path
            )
            self.assertFalse(order["passed"])
            self.assertIn("hop-2-closeout-timestamp-order-invalid", order["blockingReasons"])

            # 6. URI-prefixed / whitespace versions, non-semver extras, nodeReady/nodeUnschedulable, sourceVersion
            build_all(
                hop2_overrides={
                    "sourceVersion": "v1.34.9",
                    "targetVersion": "k8s://v1.36.7",
                    "nodeReady": False,
                    "nodeUnschedulable": True,
                    "versions": {
                        **versions,
                        "kubelet": " v1.36.7",
                        "coreDNS": "registry://v1.14.2",
                        "containerd": "2.3.3 ",
                        "externalEtcd": "3.6.5-rc.1",
                    },
                },
                result_overrides={"sourceVersion": "v1.35.11"},
            )
            bad_ver = vp.verify_hop2_closeout(
                closeout_dir, signers, now, expected_fingerprint=fp, summary_path=summary_path
            )
            self.assertFalse(bad_ver["passed"])
            for expected_code in (
                "hop-2-closeout-target-version-invalid",
                "hop-2-closeout-source-version-mismatch",
                "hop-2-closeout-node-not-ready-and-schedulable",
                "hop-2-closeout-component-version-mismatch:kubelet",
                "hop-2-closeout-component-missing-or-invalid:coreDNS",
                "hop-2-closeout-component-missing-or-invalid:containerd",
                "hop-2-closeout-component-missing-or-invalid:externalEtcd",
                "upgrade-result-source-version-mismatch",
            ):
                self.assertIn(expected_code, bad_ver["blockingReasons"])

            # 7. Drifted Hop 1 lineage, recordSha256, result hop1/hop2, finalClusterVersions, pvcIdentityDigest, pvcCount, health_overrides, extra workloadOutcomes
            build_all(
                health_overrides={
                    "readyAndSchedulable": False,
                    "restoredWorkloadScope": False,
                    "preservedWorkloadPvcs": 30,
                    "kubernetesVersion": "v1.35.11",
                    "pvcIdentityDigest": "a" * 64,
                },
                hop2_overrides={
                    "hop1LineageSha256": {
                        "minor-hop-1.34-to-1.35.json": "0" * 64,
                        "post-upgrade-health.json": vp.HOP_1_HEALTH_SHA256,
                    },
                    "recordSha256": {"post-upgrade-health.json": "0" * 64},
                },
                result_overrides={
                    "finalClusterVersions": {**versions, "coreDNS": "v1.13.1"},
                    "pvcCount": 29,
                    "pvcIdentityDigest": "b" * 64,
                    "hop1": {
                        "result": "pass",
                        "outcomeSha256": "0" * 64,
                        "healthSha256": vp.HOP_1_HEALTH_SHA256,
                    },
                    "hop2": {
                        "result": "pass",
                        "outcomeSha256": "0" * 64,
                        "healthSha256": "0" * 64,
                    },
                    "workloadOutcomes": {
                        "keycloak": {"result": "pass"},
                        "openbao": {"result": "pass"},
                        "memories": {"result": "pass"},
                        "forgejoAndRunner": {"result": "pass"},
                        "registries": {"result": "fail"},
                    },
                },
            )
            drifted = vp.verify_hop2_closeout(
                closeout_dir, signers, now, expected_fingerprint=fp, summary_path=summary_path
            )
            self.assertFalse(drifted["passed"])
            for expected_code in (
                "hop-2-closeout-hop1-lineage-mismatch",
                "hop-2-closeout-health-binding-mismatch",
                "hop-2-closeout-post-upgrade-health-invalid",
                "upgrade-result-final-versions-mismatch",
                "upgrade-result-pvc-count-mismatch",
                "upgrade-result-pvc-identity-digest-mismatch",
                "upgrade-result-hop1-binding-mismatch",
                "upgrade-result-hop2-binding-mismatch",
                "upgrade-result-workload-outcome-failed:registries",
            ):
                self.assertIn(expected_code, drifted["blockingReasons"])

            # Bool pvcCount fails pvc-count-invalid
            build_all(result_overrides={"pvcCount": True})
            bool_pvc = vp.verify_hop2_closeout(
                closeout_dir, signers, now, expected_fingerprint=fp, summary_path=summary_path
            )
            self.assertFalse(bool_pvc["passed"])
            self.assertIn("upgrade-result-pvc-count-invalid", bool_pvc["blockingReasons"])

            # 8. None directory and wrong fingerprint fail closed
            none_dir = vp.verify_hop2_closeout(None, signers, now, expected_fingerprint=fp)
            self.assertFalse(none_dir["passed"])
            build_all()
            bad_fp = vp.verify_hop2_closeout(
                closeout_dir, signers, now, expected_fingerprint="SHA256:wrong", summary_path=summary_path
            )
            self.assertFalse(bad_fp["passed"])

    def test_evaluate_all_and_cli_hop2_closeout_prerequisite_gating_and_summary_signature(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            real_repo = Path(__file__).resolve().parents[2]
            repo = root / "repo"
            _write_ticket_states(repo, "done", "done")
            proc_dir = repo / "eng/kubernetes-upgrade"
            proc_dir.mkdir(parents=True)
            for name in ("MAINTENANCE.md", "MAINTENANCE-V2.md", "MAINTENANCE-V3.md"):
                (proc_dir / name).write_bytes(
                    (real_repo / "eng/kubernetes-upgrade" / name).read_bytes()
                )

            key, signers, fp = _create_keypair(
                root,
                vp.PINNED_ADMIN_PRINCIPAL,
                "hexalith-recovery,hexalith-retirement,hexalith-upgrade",
            )
            b40 = self._build_story40_bundle(root, key)
            a427, p427 = self._build_story427_bundle(root, key)
            acc_doc = json.loads(a427.read_bytes())
            acc_doc["finishedAt"] = "2026-11-30T16:25:32Z"
            acc_sha = _write_json(a427, acc_doc)
            _sign(key, "hexalith-retirement", a427)

            _sign(key, "hexalith-upgrade", proc_dir / "MAINTENANCE-V2.md")
            _sign(key, "hexalith-upgrade", proc_dir / "MAINTENANCE-V3.md")
            v2_sig = proc_dir / "MAINTENANCE-V2.md.sig"
            v3_sig = proc_dir / "MAINTENANCE-V3.md.sig"

            hop1_dir = root / "hop1"
            hop1_dir.mkdir()
            h1_payload = {
                "recordedAt": "2026-11-30T19:12:17Z",
                "targetVersion": "v1.35.11",
                "versions": {"kubelet": "v1.35.11"},
            }
            h1_out_sha = _write_json(hop1_dir / "minor-hop-1.34-to-1.35.json", h1_payload)
            h1_hlth_sha = _write_json(hop1_dir / "post-upgrade-health.json", h1_payload)
            _sign(key, "hexalith-upgrade", hop1_dir / "minor-hop-1.34-to-1.35.json")
            _sign(key, "hexalith-upgrade", hop1_dir / "post-upgrade-health.json")

            pvc_digest = "b7cfe9b7f663fa10d03e51f09313feb1e3015f6bdcaa3079d64eb1f103fe260b"
            versions = {
                "apiServer": "v1.36.7",
                "controllerManager": "v1.36.7",
                "scheduler": "v1.36.7",
                "kubeadm": "v1.36.7",
                "kubelet": "v1.36.7",
                "kubectl": "v1.36.7",
                "kubeProxy": "v1.36.7",
                "coreDNS": "v1.14.2",
                "containerd": "2.3.3",
                "externalEtcd": "3.6.5",
            }
            hop2_dir = root / "hop2"
            hop2_dir.mkdir()
            h2_hlth_sha = _write_json(
                hop2_dir / "post-upgrade-health.json",
                {
                    "schemaVersion": 1,
                    "story": "4.1",
                    "recordedAt": "2026-12-02T15:01:00Z",
                    "verificationResult": "pass",
                    "kubernetesVersion": "v1.36.7",
                    "readyAndSchedulable": True,
                    "restoredWorkloadScope": True,
                    "preservedWorkloadPvcs": 30,
                    "pvcIdentityDigest": pvc_digest,
                },
            )
            h2_out_sha = _write_json(
                hop2_dir / "minor-hop-1.35-to-1.36.json",
                {
                    "schemaVersion": 1,
                    "story": "4.1",
                    "recordedAt": "2026-12-02T15:01:00Z",
                    "verificationResult": "pass",
                    "sourceVersion": "v1.35.11",
                    "targetVersion": "v1.36.7",
                    "nodeReady": True,
                    "nodeUnschedulable": False,
                    "versions": versions,
                    "hop1LineageSha256": {
                        "minor-hop-1.34-to-1.35.json": h1_out_sha,
                        "post-upgrade-health.json": h1_hlth_sha,
                    },
                    "recordSha256": {"post-upgrade-health.json": h2_hlth_sha},
                },
            )
            h2_res_sha = _write_json(
                hop2_dir / "upgrade-result.json",
                {
                    "schemaVersion": 1,
                    "story": "4.1",
                    "completedAt": "2026-12-02T15:01:00Z",
                    "verificationResult": "pass",
                    "sourceVersion": "v1.34.9",
                    "targetVersion": "v1.36.7",
                    "finalClusterVersions": versions,
                    "pvcCount": 30,
                    "pvcIdentityDigest": pvc_digest,
                    "hop1": {
                        "result": "pass",
                        "outcomeSha256": h1_out_sha,
                        "healthSha256": h1_hlth_sha,
                    },
                    "hop2": {
                        "result": "pass",
                        "outcomeSha256": h2_out_sha,
                        "healthSha256": h2_hlth_sha,
                    },
                    "workloadOutcomes": {
                        "keycloak": {"result": "pass"},
                        "openbao": {"result": "pass"},
                        "memories": {"result": "pass"},
                        "forgejoAndRunner": {"result": "pass"},
                    },
                },
            )
            for fname in ("post-upgrade-health.json", "minor-hop-1.35-to-1.36.json", "upgrade-result.json"):
                _sign(key, "hexalith-upgrade", hop2_dir / fname)

            summary_path = root / "summary.md"
            summary_path.write_text(
                f"# Summary\n{h2_out_sha}\n{h2_hlth_sha}\n{h2_res_sha}\n",
                encoding="utf-8",
            )
            _sign(key, "hexalith-upgrade", summary_path)
            detached_sig = root / "detached-summary.sig"
            detached_sig.write_bytes(Path(f"{summary_path}.sig").read_bytes())
            Path(f"{summary_path}.sig").unlink()

            now = datetime(2026, 12, 2, 15, 10, tzinfo=timezone.utc)
            with (
                patch.object(vp, "STORY_427_ACCEPTED_RESULT_SHA256", acc_sha),
                patch.object(vp, "HOP_1_OUTCOME_SHA256", h1_out_sha),
                patch.object(vp, "HOP_1_HEALTH_SHA256", h1_hlth_sha),
            ):
                # Re-sign V3 with matching patched Hop 1 lineage + procedure_approved: true
                v3_text = (proc_dir / "MAINTENANCE-V3.md").read_text(encoding="utf-8")
                v3_text = (
                    v3_text.replace(
                        "bound_story_427_acceptance_sha256: '4f3e49c841bd9d5fc48c7c461ee21f8afde680a782c4581fd497e23c668997c1'",
                        f"bound_story_427_acceptance_sha256: '{acc_sha}'",
                    )
                    .replace(
                        "bound_previous_hop_sha256: 'dc2d66ed33c6586c5526f69e748a040d83b19f75db26c016d1aaa4b8f6fd58fb'",
                        f"bound_previous_hop_sha256: '{h1_out_sha}'",
                    )
                    .replace(
                        "bound_previous_health_sha256: 'a8b9b582557b17386076c92d146dd8001bd2ae84e6ed7f9a73741bdd821fa317'",
                        f"bound_previous_health_sha256: '{h1_hlth_sha}'",
                    )
                    .replace("procedure_approved: false", "procedure_approved: true")
                )
                (proc_dir / "MAINTENANCE-V3.md").write_text(v3_text, encoding="utf-8")
                _sign(key, "hexalith-upgrade", proc_dir / "MAINTENANCE-V3.md")

                # Full passing prerequisites + closeout + detached summary signature
                rep_ok = vp.evaluate_all(
                    repo, b40, signers, a427, p427, signers, now,
                    expected_fingerprint=fp,
                    procedure_signature=v2_sig,
                    procedure_trust=signers,
                    hop2_procedure_signature=v3_sig,
                    hop1_closeout=hop1_dir,
                    hop2_closeout=hop2_dir,
                    summary_path=summary_path,
                    summary_signature=detached_sig,
                )
                h2_res = rep_ok["hop2CloseoutVerification"]
                self.assertTrue(h2_res["passed"], h2_res["blockingReasons"])
                self.assertTrue(h2_res["storyCompletionEligible"], h2_res["blockingReasons"])
                self.assertEqual(h2_res["prerequisiteBlockingReasons"], [])

                # Missing hop1_closeout or non-done ticket status blocks storyCompletionEligible.
                _write_ticket_states(repo, "in-progress", "done")
                rep_gated = vp.evaluate_all(
                    repo, b40, signers, a427, p427, signers, now,
                    expected_fingerprint=fp,
                    procedure_signature=v2_sig,
                    procedure_trust=signers,
                    hop2_procedure_signature=v3_sig,
                    hop1_closeout=None,
                    hop2_closeout=hop2_dir,
                    summary_path=summary_path,
                    summary_signature=detached_sig,
                )
                h2_gated = rep_gated["hop2CloseoutVerification"]
                self.assertTrue(h2_gated["passed"])
                self.assertFalse(h2_gated["storyCompletionEligible"])
                self.assertIn("story-4.0-sprint-status:in-progress", h2_gated["prerequisiteBlockingReasons"])
                self.assertIn("hop-1-closeout-not-verified", h2_gated["prerequisiteBlockingReasons"])

                # Passing --summary without --hop2-closeout does NOT silently drop closeout verification
                _write_ticket_states(repo, "done", "done")
                rep_sum_only = vp.evaluate_all(
                    repo, b40, signers, a427, p427, signers, now,
                    expected_fingerprint=fp,
                    procedure_signature=v2_sig,
                    procedure_trust=signers,
                    hop2_procedure_signature=v3_sig,
                    hop1_closeout=hop1_dir,
                    hop2_closeout=None,
                    summary_path=summary_path,
                    summary_signature=detached_sig,
                )
                self.assertIn("hop2CloseoutVerification", rep_sum_only)
                self.assertFalse(rep_sum_only["hop2CloseoutVerification"]["storyCompletionEligible"])
                self.assertIn(
                    "signed-hop-2-closeout-directory-required",
                    rep_sum_only["hop2CloseoutVerification"]["blockingReasons"],
                )

                # CLI main() wiring with --hop2-closeout, --summary, and explicit --summary-signature
                out_json = root / "cli-out.json"
                with patch.object(
                    vp, "evaluate_all", partial(vp.evaluate_all, expected_fingerprint=fp)
                ):
                    rc = vp.main([
                        "--project-root", str(repo),
                        "--story40-bundle", str(b40),
                        "--story40-trust", str(signers),
                        "--story427-accept", str(a427),
                        "--story427-postflight", str(p427),
                        "--story427-trust", str(signers),
                        "--procedure-signature", str(v2_sig),
                        "--procedure-trust", str(signers),
                        "--hop2-procedure-signature", str(v3_sig),
                        "--hop1-closeout", str(hop1_dir),
                        "--hop2-closeout", str(hop2_dir),
                        "--summary", str(summary_path),
                        "--summary-signature", str(detached_sig),
                        "--now", "2026-12-02T15:10:00Z",
                        "--output", str(out_json),
                    ])
                self.assertEqual(rc, 0)
                cli_parsed = json.loads(out_json.read_text(encoding="utf-8"))
                self.assertTrue(cli_parsed["hop2CloseoutVerification"]["storyCompletionEligible"])
                self.assertTrue(cli_parsed["hop2CloseoutVerification"]["summaryVerified"])


if __name__ == "__main__":
    unittest.main()
