#!/usr/bin/env python3
"""Offline behavioral unit tests for staging_custody_rehearsal.py."""

from __future__ import annotations

import base64
import copy
import datetime
import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

HERE = pathlib.Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import staging_custody_rehearsal as custody  # noqa: E402

VALIDATOR_USER_ID = "user_id:97a06b64-82d5-47bc-8642-06f84b86db99"

SAMPLE_STORY_4_0_POLICY = {
    "Version": "2023-04-17",
    "Id": "hexalith-recovery-points-story-4-0",
    "Statement": [
        {
            "Sid": "OwnerAdministration",
            "Effect": "Allow",
            "Principal": {"SCW": "user_id:31877e57-5937-4688-b018-a741852bf03f"},
            "Action": "s3:*",
            "Resource": ["hexalith-recovery-points", "hexalith-recovery-points/*"],
        },
        {
            "Sid": "BackupWriterNoDelete",
            "Effect": "Allow",
            "Principal": {"SCW": "application_id:9a7cff8d-cffc-4554-93fe-01ed8e0d0d04"},
            "Action": [
                "s3:AbortMultipartUpload",
                "s3:GetBucketLocation",
                "s3:GetObject",
                "s3:ListBucket",
                "s3:ListBucketMultipartUploads",
                "s3:ListMultipartUploadParts",
                "s3:PutObject",
            ],
            "Resource": ["hexalith-recovery-points", "hexalith-recovery-points/*"],
        },
        {
            "Sid": "IndependentValidatorReadOnly",
            "Effect": "Allow",
            "Principal": {
                "SCW": [
                    "application_id:406da2fa-5d02-4a49-bcbc-de0218c6460d",
                    VALIDATOR_USER_ID,
                ]
            },
            "Action": [
                "s3:GetBucketLocation",
                "s3:GetBucketObjectLockConfiguration",
                "s3:GetBucketVersioning",
                "s3:GetObject",
                "s3:GetObjectVersion",
                "s3:ListBucket",
                "s3:ListBucketVersions",
            ],
            "Resource": ["hexalith-recovery-points", "hexalith-recovery-points/*"],
        },
    ],
}

SAMPLE_NON_RECOVERY_IDS = {
    "hexalith-recovery-writer": "9a7cff8d-cffc-4554-93fe-01ed8e0d0d04",
    "hexalith-recovery-validator": "406da2fa-5d02-4a49-bcbc-de0218c6460d",
    "hexalith-velero": "4a02d719-515d-46a4-8328-c10894d338b8",
    "hexalith-rancher": "4241c30b-903b-4df0-ae57-45f509c48439",
    "hexalith-attempt-store-staging-writer": "e12a245d-56d3-4588-9b87-c9418ee9cf93",
    "hexalith-attempt-store-reader": "73572ce2-5911-4e67-b2be-0b2673b296d1",
    "hexalith-velero-qualification-runner": "d1235f4d-f1dd-40d7-9a8e-031b68c49420",
}


def _create_signed_custody_auth(
    tmp: pathlib.Path,
    *,
    authorization_granted: bool = True,
    status: str = "authorized-signed",
    window_start_offset_s: int = -300,
    window_end_offset_s: int = 3600,
    script_sha_override: str | None = None,
    signers_sha_override: str | None = None,
    policy_sha_override: str | None = None,
    preflight_sha_override: str | None = None,
    scw_overrides: dict[str, object] | None = None,
    extra_signer_line: bool = False,
    corrupt_sig: bool = False,
    omit_sig: bool = False,
) -> tuple[pathlib.Path, str]:
    key_dir = tmp / "keys"
    auth_dir = tmp / "auth"
    key_dir.mkdir(parents=True)
    auth_dir.mkdir(parents=True)

    priv = key_dir / "test_ed25519"
    subprocess.run(
        ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(priv)],
        check=True,
        capture_output=True,
    )
    pub_parts = (key_dir / "test_ed25519.pub").read_text(encoding="utf-8").strip().split()
    test_pubkey = f"{pub_parts[0]} {pub_parts[1]}"

    signers_text = f'{custody.SIGNER_PRINCIPAL} namespaces="{custody.SIGNATURE_NAMESPACE}" {test_pubkey}\n'
    if extra_signer_line:
        signers_text += f'{custody.SIGNER_PRINCIPAL} namespaces="{custody.SIGNATURE_NAMESPACE}" {custody.PINNED_ADMIN_SSH_PUBKEY}\n'
    signers_file = auth_dir / "allowed-signers"
    signers_file.write_text(signers_text, encoding="utf-8")

    bpol_rel = "_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-scaleway-custody-rehearsal-20261213/proposed-bucket-policy.json"
    pre_rel = "_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-scaleway-custody-rehearsal-20261213/preflight-scaleway.json"
    loc_rel = "_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-storage-guard-and-custody-prep-20261213/custody-local-rehearsal.json"

    scw_target: dict[str, object] = {
        "organizationId": custody.ORGANIZATION_ID,
        "projectId": custody.PROJECT_ID,
        "bucket": custody.BUCKET,
        "region": custody.REGION,
        "recoveryAuthority": custody.RECOVERY_AUTHORITY,
        "iamPermissions": list(custody.ALLOWED_IAM_PERMISSIONS),
        "kmsKeyName": custody.KMS_KEY_NAME,
        "kmsKeyProtected": True,
        "objectLockMode": "COMPLIANCE",
        "objectLockRetentionDays": 30,
    }
    if scw_overrides:
        scw_target.update(scw_overrides)

    now = datetime.datetime.now(datetime.timezone.utc)
    doc = {
        "schemaVersion": 1,
        "story": "4.14",
        "decisionId": "s414-custody-unit-test",
        "status": status,
        "authorizationGranted": authorization_granted,
        "windowStartUtc": custody.iso_utc(now + datetime.timedelta(seconds=window_start_offset_s)),
        "windowEndUtc": custody.iso_utc(now + datetime.timedelta(seconds=window_end_offset_s)),
        "administratorSignatory": {
            "principal": custody.SIGNER_PRINCIPAL,
            "signatureNamespace": custody.SIGNATURE_NAMESPACE,
            "allowedSigners": {
                "path": "test/allowed-signers",
                "sha256": signers_sha_override or custody.sha256_file(signers_file),
            },
        },
        "scalewayTarget": scw_target,
        "artifacts": {
            "custodyRehearsalScript": {
                "path": "eng/staging-foundation/staging_custody_rehearsal.py",
                "sha256": script_sha_override or custody.sha256_file(pathlib.Path(custody.__file__).resolve()),
            },
            "proposedBucketPolicy": {
                "path": bpol_rel,
                "sha256": policy_sha_override or custody.sha256_file(REPO_ROOT / bpol_rel),
            },
        },
        "prerequisiteEvidence": {
            "scalewayReadOnlyPreflight": {
                "path": pre_rel,
                "sha256": preflight_sha_override or custody.sha256_file(REPO_ROOT / pre_rel),
            },
            "localLoopbackCustodyRehearsal": {
                "path": loc_rel,
                "sha256": custody.sha256_file(REPO_ROOT / loc_rel),
            },
        },
    }
    auth_file = auth_dir / "authorization.json"
    auth_file.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    if not omit_sig:
        subprocess.run(
            ["ssh-keygen", "-Y", "sign", "-f", str(priv), "-n", custody.SIGNATURE_NAMESPACE, str(auth_file)],
            check=True,
            capture_output=True,
        )
        if corrupt_sig:
            sig_file = auth_dir / "authorization.json.sig"
            lines = sig_file.read_text(encoding="utf-8").splitlines()
            lines[2] = "BBBB" + lines[2][4:]
            sig_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

    return auth_dir, test_pubkey


class TestStagingCustodyRehearsal(unittest.TestCase):
    def test_build_bucket_policy_preserves_story_4_0_and_denies_apps_and_validator_user(self) -> None:
        recovery_id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
        built = custody.build_bucket_policy(SAMPLE_STORY_4_0_POLICY, recovery_id, SAMPLE_NON_RECOVERY_IDS)

        by_sid = {s["Sid"]: s for s in built["Statement"]}
        orig_by_sid = {s["Sid"]: s for s in SAMPLE_STORY_4_0_POLICY["Statement"]}

        # Exact verbatim preservation of all Story 4.0 statements
        for sid in custody.STORY_4_0_REQUIRED_SIDS:
            self.assertEqual(by_sid[sid], orig_by_sid[sid])

        # Scoped recovery authority statement with zero delete/policy-write permissions
        allow_stmt = by_sid["StagingRecoveryAuthorityReadWriteNoDelete"]
        self.assertEqual(allow_stmt["Effect"], "Allow")
        self.assertEqual(allow_stmt["Principal"]["SCW"], f"application_id:{recovery_id}")
        self.assertEqual(
            allow_stmt["Resource"],
            ["hexalith-recovery-points", "hexalith-recovery-points/staging-storage/*"],
        )
        for forbidden in custody.FORBIDDEN_S3_ACTIONS_FOR_RECOVERY:
            self.assertNotIn(forbidden, allow_stmt["Action"])

        # Explicit deny for all 7 non-recovery apps PLUS non-owner validator user (sorted, deduplicated)
        deny_stmt = by_sid["DenyNonRecoveryAppsStagingStorage"]
        self.assertEqual(deny_stmt["Effect"], "Deny")
        self.assertEqual(deny_stmt["Resource"], ["hexalith-recovery-points/staging-storage/*"])
        self.assertEqual(deny_stmt["Action"], ["s3:*"])
        denied_list = deny_stmt["Principal"]["SCW"]
        self.assertEqual(denied_list, sorted(set(denied_list)))
        self.assertEqual(len(denied_list), 8)
        for app_name in custody.NON_RECOVERY_APP_NAMES:
            self.assertIn(f"application_id:{SAMPLE_NON_RECOVERY_IDS[app_name]}", denied_list)
        self.assertIn(VALIDATOR_USER_ID, denied_list)
        self.assertNotIn("user_id:31877e57-5937-4688-b018-a741852bf03f", denied_list)

        # Idempotent re-application
        rebuilt = custody.build_bucket_policy(built, recovery_id, SAMPLE_NON_RECOVERY_IDS)
        self.assertEqual(rebuilt, built)

    def test_build_bucket_policy_refuses_incomplete_or_colliding_inputs(self) -> None:
        recovery_id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
        bad_policy = copy.deepcopy(SAMPLE_STORY_4_0_POLICY)
        bad_policy["Statement"].pop()
        with self.assertRaises(custody.CustodyError):
            custody.build_bucket_policy(bad_policy, recovery_id, SAMPLE_NON_RECOVERY_IDS)

        missing_apps = copy.deepcopy(SAMPLE_NON_RECOVERY_IDS)
        del missing_apps["hexalith-velero"]
        with self.assertRaises(custody.CustodyError):
            custody.build_bucket_policy(SAMPLE_STORY_4_0_POLICY, recovery_id, missing_apps)

        with self.assertRaises(custody.CustodyError):
            custody.build_bucket_policy(
                SAMPLE_STORY_4_0_POLICY,
                SAMPLE_NON_RECOVERY_IDS["hexalith-recovery-writer"],
                SAMPLE_NON_RECOVERY_IDS,
            )

    def test_envelope_encryption_roundtrip_and_tamper_refusals(self) -> None:
        kek = os.urandom(32)

        def mock_kms_enc(_key_id: str, dek: bytes, aad_bytes: bytes) -> str:
            nonce = os.urandom(12)
            return base64.b64encode(nonce + AESGCM(kek).encrypt(nonce, dek, aad_bytes)).decode("ascii")

        def mock_kms_dec(_key_id: str, wrapped: str, aad_bytes: bytes) -> bytes:
            raw = base64.b64decode(wrapped)
            return AESGCM(kek).decrypt(raw[:12], raw[12:], aad_bytes)

        aad = custody.build_envelope_aad(
            cluster_uid=custody.PINNED_CLUSTER_UID,
            backing_device=custody.PINNED_BACKING_DEVICE,
            luks_uuid=custody.PINNED_LUKS_UUID,
            xfs_uuid=custody.PINNED_XFS_UUID,
            backup_version="v1-unit",
            object_key="staging-storage/unit/envelope.json",
        )
        plaintext = b"synthetic-staging-recovery-payload-bytes"
        env = custody.encrypt_envelope(plaintext, aad, mock_kms_enc, "key-unit-1")
        custody.assert_no_secrets(env)

        recovered = custody.decrypt_envelope(env, aad, mock_kms_dec)
        self.assertEqual(recovered, plaintext)

        tampered_ct = copy.deepcopy(env)
        ct_bytes = bytearray(base64.b64decode(tampered_ct["ciphertextB64"]))
        ct_bytes[0] ^= 0x01
        tampered_ct["ciphertextB64"] = base64.b64encode(bytes(ct_bytes)).decode("ascii")
        tampered_ct["ciphertextSha256"] = custody.sha256_bytes(bytes(ct_bytes))
        with self.assertRaises(custody.CustodyError):
            custody.decrypt_envelope(tampered_ct, aad, mock_kms_dec)

        wrong_aad = {**aad, "xfsUuid": "00000000-0000-4000-8000-000000000099"}
        with self.assertRaises(custody.CustodyError):
            custody.decrypt_envelope(env, wrong_aad, mock_kms_dec)

    def test_rehearse_local_end_to_end_positive_and_negative_matrix(self) -> None:
        receipt, forbidden = custody.run_rehearse_local()
        custody.assert_no_secrets(receipt, forbidden)

        self.assertEqual(receipt["kind"], "story-4.14-staging-custody-local-rehearsal-v1")
        self.assertIs(receipt["localLoopbackMockOnly"], True)
        self.assertIs(receipt["liveCloudContacted"], False)
        self.assertIs(receipt["liveClusterContacted"], False)
        self.assertIs(receipt["node1Contacted"], False)
        self.assertIs(receipt["liveClusterFenced"], True)
        self.assertIs(receipt["originalNodeUnavailable"], True)
        self.assertIs(receipt["routineAdministratorUnavailable"], True)
        self.assertIs(receipt["approvalGranted"], False)
        self.assertIs(receipt["liveAcceptance"], False)
        self.assertIs(receipt["stage1Released"], False)

        self.assertEqual(receipt["objectLockUploadAndReadback"]["lockMode"], "COMPLIANCE")
        self.assertIs(receipt["objectLockUploadAndReadback"]["readbackSha256Matched"], True)
        self.assertIs(receipt["fencedRestoreVerification"]["integrityBaselineMatched"], True)
        self.assertIs(receipt["envelopeEncryption"]["ciphertextTamperRefused"], True)
        self.assertIs(receipt["envelopeEncryption"]["aadTamperRefused"], True)
        self.assertEqual(receipt["bucketPolicyInvariants"]["deniedNonOwnerPrincipalCount"], 8)

        matrix = receipt["negativeDenialMatrix"]
        self.assertIs(matrix["allDeniedWith403"], True)
        self.assertEqual(matrix["totalChecks"], matrix["deniedCount"])
        # 3 admin + 10 node/k8s + 28 non-recovery apps + 4 validator user + 8 recovery self-protection = 53
        self.assertGreaterEqual(matrix["totalChecks"], 53)

        categories = {row["category"] for row in matrix["checks"]}
        for required_cat in (
            "routine-k8s-administrator",
            "node-or-k8s-staging-principal",
            "non-recovery-scaleway-iam-app",
            "non-recovery-scaleway-iam-user",
            "recovery-app-self-delete",
            "recovery-app-retention-shorten",
            "recovery-app-policy-tamper-put",
            "recovery-app-kms-delete",
            "recovery-app-audit-trail-tamper",
        ):
            self.assertIn(required_cat, categories)

    def test_verify_signed_authorization_refuses_throwaway_key_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            # Without monkeypatching PINNED_ADMIN_SSH_PUBKEY, a throwaway keypair MUST be refused!
            auth_dir, _ = _create_signed_custody_auth(root / "throwaway")
            with self.assertRaisesRegex(custody.CustodyError, "pinned Administrator Ed25519 key"):
                custody.verify_signed_authorization(auth_dir)

            extra_dir, test_pub = _create_signed_custody_auth(root / "extra", extra_signer_line=True)
            with mock.patch.object(custody, "PINNED_ADMIN_SSH_PUBKEY", test_pub):
                with self.assertRaisesRegex(custody.CustodyError, "pinned Administrator Ed25519 key"):
                    custody.verify_signed_authorization(extra_dir)

    def test_execute_authorized_fails_closed_without_any_network_call(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            dummy_env = root / "admin.env"
            dummy_env.write_text("SCW_ACCESS_KEY=dummy\nSCW_SECRET_KEY=dummy\n", encoding="utf-8")
            out_path = root / "out.json"
            cust_dir = root / "custody"

            cases = [
                ("missing_sig", {"omit_sig": True}),
                ("bad_sig", {"corrupt_sig": True}),
                ("draft_auth", {"authorization_granted": False, "status": "draft-awaiting-administrator-signature"}),
                ("expired_window", {"window_start_offset_s": -7200, "window_end_offset_s": -3600}),
                ("script_sha_mismatch", {"script_sha_override": "f" * 64}),
                ("signers_sha_mismatch", {"signers_sha_override": "f" * 64}),
                ("policy_sha_mismatch", {"policy_sha_override": "f" * 64}),
                ("preflight_sha_mismatch", {"preflight_sha_override": "f" * 64}),
                ("org_mismatch", {"scw_overrides": {"organizationId": "00000000-0000-4000-8000-000000000000"}}),
                ("iam_perms_mismatch", {"scw_overrides": {"iamPermissions": ["AllProductsFullAccess"]}}),
                ("kms_unprotected", {"scw_overrides": {"kmsKeyProtected": False}}),
                ("short_retention", {"scw_overrides": {"objectLockRetentionDays": 7}}),
            ]
            with mock.patch("urllib.request.urlopen", side_effect=AssertionError("network call forbidden")):
                for name, kwargs in cases:
                    with self.subTest(case=name):
                        auth_dir, test_pub = _create_signed_custody_auth(root / name, **kwargs)
                        with mock.patch.object(custody, "PINNED_ADMIN_SSH_PUBKEY", test_pub):
                            stderr = io.StringIO()
                            with mock.patch("sys.stderr", stderr):
                                rc = custody.main(
                                    [
                                        "execute-authorized",
                                        "--auth-dir",
                                        str(auth_dir),
                                        "--admin-env",
                                        str(dummy_env),
                                        "--custody-dir",
                                        str(cust_dir),
                                        "--output",
                                        str(out_path),
                                    ]
                                )
                        self.assertEqual(rc, 2)
                        self.assertFalse(out_path.exists())
                        self.assertFalse(cust_dir.exists())

    def test_custody_directory_boundary_and_non_recovery_iam_rules_checks(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cdir = pathlib.Path(td) / "custody"
            cdir.mkdir(mode=0o700)
            os.chmod(cdir, 0o700)
            cred = cdir / "credentials.env"
            cred.write_text("SCW_ACCESS_KEY=a\nSCW_SECRET_KEY=b\n", encoding="utf-8")
            os.chmod(cred, 0o600)
            res = custody._verify_custody_directory_boundary(cdir)
            self.assertIs(res["onlyCredentialsEnvPresent"], True)
            self.assertIs(res["kubeconfigOrNode1MaterialPresent"], False)

            # Loose file mode refused
            os.chmod(cred, 0o644)
            with self.assertRaisesRegex(custody.CustodyError, "mode must be 0600"):
                custody._verify_custody_directory_boundary(cdir)
            os.chmod(cred, 0o600)

            # Foreign kubeconfig file inside custody dir refused
            (cdir / "node1.kubeconfig").write_text("apiVersion: v1\n", encoding="utf-8")
            with self.assertRaisesRegex(custody.CustodyError, "unexpected files"):
                custody._verify_custody_directory_boundary(cdir)

        # Non-recovery IAM rules audit refuses any KeyManager* permission
        fake_policies = [{"id": "pol-1", "applicationId": SAMPLE_NON_RECOVERY_IDS["hexalith-velero"]}]
        with mock.patch.object(
            custody,
            "scw_api_request",
            return_value=(200, {"rules": [{"permission_set_names": ["ObjectStorageObjectsRead", "KeyManagerKeyDecrypt"]}]}),
        ):
            with self.assertRaisesRegex(custody.CustodyError, "forbidden KMS permissions"):
                custody._verify_non_recovery_iam_rules_have_no_kms(
                    "https://api.scaleway.invalid", "sk", fake_policies, SAMPLE_NON_RECOVERY_IDS
                )

    def test_secret_redaction_and_read_only_guards(self) -> None:
        with self.assertRaises(custody.CustodyError):
            custody.assert_no_secrets({"nested": {"secret_key": "anything"}})
        with self.assertRaises(custody.CustodyError):
            custody.assert_no_secrets({"note": "leaked SCW1234567890ABCDEFG here"})
        with self.assertRaises(custody.CustodyError):
            custody.assert_no_secrets({"nested": ["ok", "contains-my-super-secret-value"]}, ("my-super-secret-value",))

        with self.assertRaises(custody.CustodyError):
            custody.s3_request("PUT", "https://example.invalid", "b", "k", "ak", "sk", read_only=True)
        with self.assertRaises(custody.CustodyError):
            custody.scw_api_request("POST", "https://example.invalid", "/x", "sk", {}, read_only=True)

    def test_committed_unsigned_draft_preflight_policy_and_rehearsal_digests(self) -> None:
        draft_path = (
            REPO_ROOT
            / "_bmad-output/implementation-artifacts/evidence/epic-4/4-14"
            / "s414-scaleway-custody-rehearsal-20261213/authorization.draft.json"
        )
        draft = json.loads(draft_path.read_text(encoding="utf-8"))
        custody.assert_no_secrets(draft)
        self.assertIs(draft["authorizationGranted"], False)
        self.assertIs(draft["stage1Released"], False)
        self.assertIs(draft["liveAcceptance"], False)
        self.assertEqual(draft["status"], "draft-awaiting-administrator-signature")
        self.assertEqual(
            draft["artifacts"]["custodyRehearsalScript"]["sha256"],
            custody.sha256_file(pathlib.Path(custody.__file__).resolve()),
        )
        for ref in (
            draft["administratorSignatory"]["allowedSigners"],
            draft["artifacts"]["proposedBucketPolicy"],
            draft["prerequisiteEvidence"]["scalewayReadOnlyPreflight"],
            draft["prerequisiteEvidence"]["localLoopbackCustodyRehearsal"],
        ):
            p = REPO_ROOT / ref["path"]
            self.assertEqual(ref["sha256"], custody.sha256_file(p), ref["path"])
            if p.suffix == ".json":
                custody.assert_no_secrets(json.loads(p.read_text(encoding="utf-8")))

        proposed_policy = json.loads(
            (REPO_ROOT / draft["artifacts"]["proposedBucketPolicy"]["path"]).read_text(encoding="utf-8")
        )
        deny_stmt = next(s for s in proposed_policy["Statement"] if s["Sid"] == "DenyNonRecoveryAppsStagingStorage")
        self.assertIn(VALIDATOR_USER_ID, deny_stmt["Principal"]["SCW"])
        self.assertEqual(len(deny_stmt["Principal"]["SCW"]), 8)

        preflight = json.loads(
            (REPO_ROOT / draft["prerequisiteEvidence"]["scalewayReadOnlyPreflight"]["path"]).read_text(
                encoding="utf-8"
            )
        )
        self.assertIs(preflight["readOnly"], True)
        self.assertIs(preflight["cloudMutationPerformed"], False)
        self.assertIs(preflight["scaleway"]["iam"]["allSevenNonRecoveryAppsFound"], True)
        self.assertIs(preflight["scaleway"]["s3"]["stagingPrefixEmpty"], True)
        self.assertEqual(preflight["scaleway"]["s3"]["objectLock"]["defaultMode"], "COMPLIANCE")

        local_rec = json.loads(
            (REPO_ROOT / draft["prerequisiteEvidence"]["localLoopbackCustodyRehearsal"]["path"]).read_text(
                encoding="utf-8"
            )
        )
        self.assertIs(local_rec["localLoopbackMockOnly"], True)
        self.assertIs(local_rec["liveCloudContacted"], False)
        self.assertIs(local_rec["liveClusterFenced"], True)
        self.assertIs(local_rec["negativeDenialMatrix"]["allDeniedWith403"], True)
        self.assertEqual(local_rec["negativeDenialMatrix"]["totalChecks"], 53)
        self.assertIs(local_rec["fencedRestoreVerification"]["integrityBaselineMatched"], True)


if __name__ == "__main__":
    unittest.main()
