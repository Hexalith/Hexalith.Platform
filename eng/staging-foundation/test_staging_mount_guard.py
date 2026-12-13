#!/usr/bin/env python3
"""Offline behavioral unit tests for staging_mount_guard.sh and hexalith-staging-mount-fence.service."""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import pathlib
import re
import stat
import subprocess
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
SCRIPT = HERE / "staging_mount_guard.sh"
UNIT = HERE / "hexalith-staging-mount-fence.service"

SIGNER_PRINCIPAL = "jpiquot@itaneo.com"
SIGNATURE_NAMESPACE = "hexalith-s414-node1-mount-guard"
PINNED_ADMIN_SSH_PUBKEY = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIL0Kt34ByT8WvAx325SbxYRNLKBZ3ggbgWomqD1nCHq4"

PINNED_CONSTANTS = {
    "PINNED_HOSTNAME": "node1",
    "PINNED_ROOT_UUID": "6db75537-eccf-4048-abe8-a414616435ea",
    "PINNED_PRODUCTION_PATH": "/var/openebs/local",
    "PINNED_PRODUCTION_UUID": "05c40d42-3ca5-4b99-ae62-f8e06aaf0e84",
    "PINNED_IMAGE_DIR": "/var/lib/hexalith-staging-storage",
    "PINNED_IMAGE": "/var/lib/hexalith-staging-storage/staging-localpv.luks",
    "PINNED_IMAGE_BYTES": "128849018880",
    "PINNED_TARGET": "/var/lib/hexalith-staging-localpv",
    "PINNED_MAPPER_NAME": "hexalith-staging-localpv",
    "PINNED_LUKS_UUID": "41335311-f6f7-40a8-b904-4897a4b51142",
    "PINNED_XFS_UUID": "6b6997d2-fd66-46d5-a82d-8d7a6761cfdf",
    "PINNED_ADMIN_SSH_PUBKEY": PINNED_ADMIN_SSH_PUBKEY,
}


def _sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _create_signed_auth_fixture(
    tmp: pathlib.Path,
    *,
    patch_script_pin: bool = True,
    use_real_pinned_signers_file: bool = False,
    extra_signer_line: bool = False,
    authorization_granted: bool = True,
    status: str = "authorized-signed",
    window_start_offset_s: int = -300,
    window_end_offset_s: int = 3600,
    script_sha_override: str | None = None,
    unit_sha_override: str | None = None,
    signers_sha_override: str | None = None,
    pinned_overrides: dict[str, object] | None = None,
    corrupt_sig: bool = False,
    omit_sig: bool = False,
) -> tuple[pathlib.Path, pathlib.Path]:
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

    if patch_script_pin:
        test_script = tmp / "staging_mount_guard_test.sh"
        patched = SCRIPT.read_text(encoding="utf-8").replace(PINNED_ADMIN_SSH_PUBKEY, test_pubkey)
        test_script.write_text(patched, encoding="utf-8")
        os.chmod(test_script, stat.S_IRWXU)
    else:
        test_script = SCRIPT

    pubkey_for_signers = PINNED_ADMIN_SSH_PUBKEY if use_real_pinned_signers_file else test_pubkey
    allowed_text = f'{SIGNER_PRINCIPAL} namespaces="{SIGNATURE_NAMESPACE}" {pubkey_for_signers}\n'
    if extra_signer_line:
        allowed_text += f'{SIGNER_PRINCIPAL} namespaces="{SIGNATURE_NAMESPACE}" {test_pubkey}\n'
    signers_file = auth_dir / "allowed-signers"
    signers_file.write_text(allowed_text, encoding="utf-8")

    now = datetime.datetime.now(datetime.timezone.utc)
    start_utc = (now + datetime.timedelta(seconds=window_start_offset_s)).strftime("%Y-%m-%dT%H:%M:%SZ")
    end_utc = (now + datetime.timedelta(seconds=window_end_offset_s)).strftime("%Y-%m-%dT%H:%M:%SZ")

    pinned_identities: dict[str, object] = {
        "rootUuid": PINNED_CONSTANTS["PINNED_ROOT_UUID"],
        "productionPath": PINNED_CONSTANTS["PINNED_PRODUCTION_PATH"],
        "productionUuid": PINNED_CONSTANTS["PINNED_PRODUCTION_UUID"],
        "imageDir": PINNED_CONSTANTS["PINNED_IMAGE_DIR"],
        "imagePath": PINNED_CONSTANTS["PINNED_IMAGE"],
        "imageBytes": int(PINNED_CONSTANTS["PINNED_IMAGE_BYTES"]),
        "targetPath": PINNED_CONSTANTS["PINNED_TARGET"],
        "mapperName": PINNED_CONSTANTS["PINNED_MAPPER_NAME"],
        "luksUuid": PINNED_CONSTANTS["PINNED_LUKS_UUID"],
        "xfsUuid": PINNED_CONSTANTS["PINNED_XFS_UUID"],
    }
    if pinned_overrides:
        pinned_identities.update(pinned_overrides)

    doc = {
        "schemaVersion": 1,
        "story": "4.14",
        "decisionId": "s414-test-unit-only",
        "status": status,
        "authorizationGranted": authorization_granted,
        "windowStartUtc": start_utc,
        "windowEndUtc": end_utc,
        "targetHost": {"hostname": "node1"},
        "administratorSignatory": {
            "principal": SIGNER_PRINCIPAL,
            "signatureNamespace": SIGNATURE_NAMESPACE,
            "allowedSigners": {
                "path": "test/allowed-signers",
                "sha256": signers_sha_override or _sha256(signers_file),
            },
        },
        "allowedOperations": ["install-guard", "verify-fence-reopen"],
        "pinnedIdentities": pinned_identities,
        "artifacts": {
            "mountGuardScript": {
                "path": "eng/staging-foundation/staging_mount_guard.sh",
                "sha256": script_sha_override or _sha256(test_script),
            },
            "systemdUnit": {
                "path": "eng/staging-foundation/hexalith-staging-mount-fence.service",
                "sha256": unit_sha_override or _sha256(UNIT),
            },
        },
    }
    auth_file = auth_dir / "authorization.json"
    auth_file.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    if not omit_sig:
        subprocess.run(
            ["ssh-keygen", "-Y", "sign", "-f", str(priv), "-n", SIGNATURE_NAMESPACE, str(auth_file)],
            check=True,
            capture_output=True,
        )
        sig_file = auth_dir / "authorization.json.sig"
        if corrupt_sig:
            lines = sig_file.read_text(encoding="utf-8").splitlines()
            lines[2] = "AAAA" + lines[2][4:]
            sig_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

    return test_script, auth_dir


class TestStagingMountGuard(unittest.TestCase):
    def test_script_syntax_and_pinned_node1_identities(self) -> None:
        res = subprocess.run(["bash", "-n", str(SCRIPT)], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, msg=res.stderr)

        content = SCRIPT.read_text(encoding="utf-8")
        for var_name, expected_val in PINNED_CONSTANTS.items():
            pattern = rf'readonly\s+{re.escape(var_name)}="?' + re.escape(expected_val) + r'"?'
            self.assertRegex(content, pattern, f"missing pinned constant {var_name}")

        # Must never mutate /etc/fstab, /etc/crypttab, kubelet.service, or /var/openebs/local
        code_lines = "\n".join(
            line for line in content.splitlines() if not line.lstrip().startswith("#")
        )
        for forbidden_pattern in (
            r">\s*/etc/fstab",
            r">\s*/etc/crypttab",
            r"kubelet\.service",
            r"chattr.*/var/openebs",
            r"umount.*/var/openebs",
            r"mkfs\.",
        ):
            self.assertNotRegex(code_lines, forbidden_pattern)

        # Verify subshell isolation for bind cleanup and post-mount verify_mounted_staging
        self.assertIn("trap cleanup_bind EXIT", code_lines)
        self.assertIn("if ! ( verify_mounted_staging ); then", code_lines)

    def test_systemd_unit_ordering_and_non_blocking_guarantees(self) -> None:
        unit_text = UNIT.read_text(encoding="utf-8")
        self.assertIn("DefaultDependencies=no", unit_text)
        self.assertIn("After=local-fs.target", unit_text)
        self.assertIn("Before=kubelet.service", unit_text)
        self.assertIn("ConditionPathIsDirectory=/var/lib/hexalith-staging-localpv", unit_text)
        self.assertIn("Type=oneshot", unit_text)
        self.assertIn("ExecStart=/usr/local/sbin/hexalith-staging-mount-guard boot-fence", unit_text)
        for forbidden in ("Requires=", "BindsTo=", "RequiredBy=", "fstab", "crypttab", "/var/openebs"):
            self.assertNotIn(forbidden, unit_text)

    def test_status_is_read_only_json(self) -> None:
        res = subprocess.run([str(SCRIPT), "status"], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        doc = json.loads(res.stdout)
        self.assertEqual(doc["kind"], "staging-mount-guard-status-v1")
        self.assertIs(doc["readOnly"], True)
        self.assertIs(doc["hostMutationPerformed"], False)
        self.assertEqual(doc["expectedHostname"], "node1")
        self.assertEqual(doc["expectedRootUuid"], PINNED_CONSTANTS["PINNED_ROOT_UUID"])
        self.assertEqual(doc["production"]["expectedUuid"], PINNED_CONSTANTS["PINNED_PRODUCTION_UUID"])
        self.assertEqual(doc["staging"]["expectedLuksUuid"], PINNED_CONSTANTS["PINNED_LUKS_UUID"])
        self.assertEqual(doc["staging"]["expectedXfsUuid"], PINNED_CONSTANTS["PINNED_XFS_UUID"])

    def test_refuses_missing_auth_dir_for_privileged_host_ops(self) -> None:
        for op in ("install-guard", "verify-fence-reopen"):
            with self.subTest(operation=op):
                res = subprocess.run([str(SCRIPT), op], capture_output=True, text=True)
                self.assertNotEqual(res.returncode, 0)
                self.assertIn("signed Administrator --auth-dir is required", res.stderr)

    def test_real_script_refuses_throwaway_and_extra_keys_in_allowed_signers(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)

            # 1. Throwaway keypair placed into allowed-signers -> refused BEFORE ssh-keygen verify!
            real_script, throwaway_auth = _create_signed_auth_fixture(
                root / "throwaway", patch_script_pin=False, use_real_pinned_signers_file=False
            )
            res = subprocess.run(
                [str(real_script), "--auth-dir", str(throwaway_auth), "install-guard"],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("allowed-signers does not match pinned Administrator Ed25519 key", res.stderr)

            # 2. Real pinned key + extra throwaway key appended -> refused!
            _, extra_auth = _create_signed_auth_fixture(
                root / "extra",
                patch_script_pin=False,
                use_real_pinned_signers_file=True,
                extra_signer_line=True,
            )
            res_extra = subprocess.run(
                [str(SCRIPT), "--auth-dir", str(extra_auth), "install-guard"],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(res_extra.returncode, 0)
            self.assertIn("allowed-signers does not match pinned Administrator Ed25519 key", res_extra.stderr)

            # 3. Real pinned allowed-signers + signature made by throwaway key -> ssh-keygen verify fails!
            _, wrong_sig_auth = _create_signed_auth_fixture(
                root / "wrongsig", patch_script_pin=False, use_real_pinned_signers_file=True
            )
            res_ws = subprocess.run(
                [str(SCRIPT), "--auth-dir", str(wrong_sig_auth), "install-guard"],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(res_ws.returncode, 0)
            self.assertIn("detached OpenSSH signature verification failed", res_ws.stderr)

    def test_refuses_missing_or_corrupt_signature(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            ts_m, auth_missing = _create_signed_auth_fixture(root / "m", omit_sig=True)
            res = subprocess.run(
                [str(ts_m), "--auth-dir", str(auth_missing), "--unit-source", str(UNIT), "install-guard"],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("missing authorization.json.sig", res.stderr)

            ts_b, auth_bad = _create_signed_auth_fixture(root / "b", corrupt_sig=True)
            res2 = subprocess.run(
                [str(ts_b), "--auth-dir", str(auth_bad), "--unit-source", str(UNIT), "install-guard"],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(res2.returncode, 0)
            self.assertIn("detached OpenSSH signature verification failed", res2.stderr)

    def test_refuses_draft_expired_digest_or_pinned_identity_mismatches(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            cases = [
                (
                    "draft",
                    {"authorization_granted": False, "status": "draft-awaiting-administrator-signature"},
                    "authorizationGranted is not true",
                ),
                (
                    "expired",
                    {"window_start_offset_s": -7200, "window_end_offset_s": -3600},
                    "outside",
                ),
                (
                    "bad_script_sha",
                    {"script_sha_override": "0" * 64},
                    "mountGuardScript sha256 mismatch",
                ),
                (
                    "bad_signers_sha",
                    {"signers_sha_override": "0" * 64},
                    "administratorSignatory.allowedSigners.sha256 mismatch",
                ),
                (
                    "bad_prod_path",
                    {"pinned_overrides": {"productionPath": "/var/other"}},
                    "pinnedIdentities.productionPath mismatch",
                ),
                (
                    "bad_image_bytes",
                    {"pinned_overrides": {"imageBytes": 1234}},
                    "pinnedIdentities.imageBytes mismatch",
                ),
                (
                    "bad_mapper_name",
                    {"pinned_overrides": {"mapperName": "wrong-mapper"}},
                    "pinnedIdentities.mapperName mismatch",
                ),
            ]
            for name, kwargs, expected_err in cases:
                with self.subTest(case=name):
                    ts, auth_dir = _create_signed_auth_fixture(root / name, **kwargs)
                    res = subprocess.run(
                        [str(ts), "--auth-dir", str(auth_dir), "--unit-source", str(UNIT), "install-guard"],
                        capture_output=True,
                        text=True,
                    )
                    self.assertNotEqual(res.returncode, 0)
                    self.assertIn(expected_err, res.stderr)

    def test_valid_signed_auth_refuses_wrong_hostname_offline(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ts, auth_dir = _create_signed_auth_fixture(pathlib.Path(td))
            res = subprocess.run(
                [str(ts), "--auth-dir", str(auth_dir), "--unit-source", str(UNIT), "install-guard"],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("hostname mismatch", res.stderr)

    def test_host_mode_refuses_key_file_and_wrong_hostname(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            kf = pathlib.Path(td) / "k"
            kf.write_bytes(b"synthetic")
            res = subprocess.run(
                [str(SCRIPT), "--key-file", str(kf), "open"],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("--key-file is forbidden in host mode", res.stderr)

            res_bf = subprocess.run([str(SCRIPT), "boot-fence"], capture_output=True, text=True)
            self.assertNotEqual(res_bf.returncode, 0)
            self.assertIn("hostname mismatch", res_bf.stderr)

    def test_lab_config_refusals_including_intermediate_symlink_escape(self) -> None:
        base_cfg = {
            "LAB_MODE": "isolated-sandbox-only",
            "EXPECTED_HOSTNAME": "lab-host",
            "ROOT_UUID": "",
            "PRODUCTION_PATH": "/tmp/hx414-test/prod",
            "PRODUCTION_UUID": "",
            "IMAGE_DIR": "/tmp/hx414-test/imgdir",
            "IMAGE": "/tmp/hx414-test/imgdir/staging.luks",
            "IMAGE_BYTES": "134217728",
            "TARGET": "/tmp/hx414-test/target",
            "MAPPER_NAME": "hx414-lab-unit",
            "LUKS_UUID": "41335311-f6f7-40a8-b904-4897a4b51142",
            "XFS_UUID": "6b6997d2-fd66-46d5-a82d-8d7a6761cfdf",
        }
        with tempfile.TemporaryDirectory() as td:
            escape_link = pathlib.Path(td) / "escape"
            escape_link.symlink_to("/var/openebs")

            cases = [
                ("missing_marker", {**base_cfg, "LAB_MODE": "host"}, "LAB_MODE=isolated-sandbox-only"),
                ("production_target", {**base_cfg, "TARGET": "/var/lib/hexalith-staging-localpv"}, "must reside under /tmp/ or /run/"),
                ("production_path", {**base_cfg, "PRODUCTION_PATH": "/var/openebs/local"}, "must reside under /tmp/ or /run/"),
                ("path_traversal", {**base_cfg, "TARGET": "/tmp/hx414/../var/openebs/local"}, "must reside under /tmp/ or /run/"),
                ("intermediate_symlink_escape", {**base_cfg, "TARGET": str(escape_link / "local")}, "must reside under /tmp/ or /run/"),
                ("prod_mapper", {**base_cfg, "MAPPER_NAME": "hexalith-staging-localpv"}, "must start with hx414-lab-"),
                ("bad_luks_uuid", {**base_cfg, "LUKS_UUID": "not-a-uuid"}, "not a valid UUID"),
                ("disallowed_key", {**base_cfg, "EVIL_KEY": "1"}, "disallowed key"),
            ]
            for name, cfg_map, expected_err in cases:
                with self.subTest(case=name):
                    cfg_file = pathlib.Path(td) / f"{name}.cfg"
                    cfg_file.write_text(
                        "\n".join(f"{k}={v}" for k, v in cfg_map.items()) + "\n",
                        encoding="utf-8",
                    )
                    res = subprocess.run(
                        [str(SCRIPT), "--lab-config", str(cfg_file), "status"],
                        capture_output=True,
                        text=True,
                    )
                    self.assertNotEqual(res.returncode, 0)
                    self.assertIn(expected_err, res.stderr)

            # Symlink lab-config refused
            real_cfg = pathlib.Path(td) / "real.cfg"
            real_cfg.write_text(
                "\n".join(f"{k}={v}" for k, v in base_cfg.items()) + "\n",
                encoding="utf-8",
            )
            link_cfg = pathlib.Path(td) / "link.cfg"
            link_cfg.symlink_to(real_cfg)
            res_link = subprocess.run(
                [str(SCRIPT), "--lab-config", str(link_cfg), "status"],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(res_link.returncode, 0)
            self.assertIn("regular non-symlink", res_link.stderr)

    def test_committed_unsigned_draft_and_lab_receipt_digests(self) -> None:
        repo_root = HERE.parent.parent
        draft_path = (
            repo_root
            / "_bmad-output/implementation-artifacts/evidence/epic-4/4-14"
            / "s414-node1-mount-guard-20261213/authorization.draft.json"
        )
        draft = json.loads(draft_path.read_text(encoding="utf-8"))
        self.assertIs(draft["authorizationGranted"], False)
        self.assertIs(draft["stage1Released"], False)
        self.assertIs(draft["liveAcceptance"], False)
        self.assertEqual(draft["status"], "draft-awaiting-administrator-signature")
        self.assertEqual(draft["artifacts"]["mountGuardScript"]["sha256"], _sha256(SCRIPT))
        self.assertEqual(draft["artifacts"]["systemdUnit"]["sha256"], _sha256(UNIT))
        signers_ref = draft["administratorSignatory"]["allowedSigners"]
        self.assertEqual(signers_ref["sha256"], _sha256(repo_root / signers_ref["path"]))

        lab_ref = draft["prerequisiteEvidence"]["disposableMountGuardLabQualification"]
        lab_path = repo_root / lab_ref["path"]
        self.assertEqual(lab_ref["sha256"], _sha256(lab_path))
        lab = json.loads(lab_path.read_text(encoding="utf-8"))
        self.assertIs(lab["disposableLocalMountNamespaceOnly"], True)
        self.assertIs(lab["node1Contacted"], False)
        self.assertIs(lab["liveClusterContacted"], False)
        self.assertIs(lab["approvalGranted"], False)
        self.assertIs(lab["liveAcceptance"], False)
        self.assertIs(lab["stage1Released"], False)
        self.assertIs(lab["phaseA_zeroDowntimeInstallGuard"]["passed"], True)
        self.assertIs(lab["phaseB_simulatedRebootAndBootFence"]["passed"], True)
        self.assertIs(lab["phaseC_negativeRefusals"]["allRefused"], True)
        self.assertIs(lab["phaseD_uuidPinnedReopenAndVerifyFenceReopen"]["passed"], True)


if __name__ == "__main__":
    unittest.main()
