#!/usr/bin/env python3
"""Offline unit tests for rancher_running_restore_capture.py."""

from __future__ import annotations

import contextlib
import datetime as dt
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rancher_running_restore_capture as cap
import rancher_successor_qualification as succ
from rancher_image_scan_binding import BindingError


class RunningRestoreCaptureTests(unittest.TestCase):
    def test_scope_invariants_and_zero_reconnection(self) -> None:
        doc = json.loads(cap.scope_bytes().decode("utf-8"))
        self.assertEqual(doc["story"], "4.28")
        self.assertEqual(doc["namespace"], "hexalith-rancher-running-restore-attempt")
        self.assertEqual(doc["qualificationNamespace"], "hexalith-rancher-running-restore")
        self.assertEqual(doc["budgets"]["standingMutations"], 0)
        self.assertEqual(doc["budgets"]["credentialsExported"], 0)
        self.assertIs(doc["budgets"]["reconnectionAuthorized"], False)
        self.assertEqual(set(doc["blockedLiveEndpoints"]), succ.REQUIRED_BLOCKED_ENDPOINTS)
        self.assertEqual(set(doc["requiredCredentialDenials"]), succ.REQUIRED_CREDENTIAL_DENIALS)
        self.assertIn("s428_ac78_rancher_unreach", cap.RANCHER_UNREACH_INSERT_CMD)
        self.assertIn("prerouting priority -150", cap.RANCHER_UNREACH_INSERT_CMD)
        self.assertIn("nft delete table ip s428_ac78_rancher_unreach", cap.RANCHER_UNREACH_DELETE_CMD)

    def test_parse_s3_object_lock_headers_positive_and_negative(self) -> None:
        now = dt.datetime(2026, 12, 8, 12, 0, 0, tzinfo=dt.timezone.utc)
        ok = cap.parse_s3_object_lock_headers(
            {
                "X-Amz-Object-Lock-Mode": "COMPLIANCE",
                "X-Amz-Object-Lock-Retain-Until-Date": "2027-01-08T12:00:00Z",
                "X-Amz-Version-Id": "v-1234567890",
            },
            now_utc=now,
        )
        self.assertEqual(ok["objectVersionId"], "v-1234567890")
        self.assertEqual(ok["objectLockMode"], "COMPLIANCE")
        self.assertGreaterEqual(ok["retentionDays"], 30)

        with self.assertRaisesRegex(BindingError, "s3-lock-mode-not-compliance"):
            cap.parse_s3_object_lock_headers(
                {
                    "x-amz-object-lock-mode": "GOVERNANCE",
                    "x-amz-object-lock-retain-until-date": "2027-01-08T12:00:00Z",
                    "x-amz-version-id": "v-1",
                },
                now_utc=now,
            )

        with self.assertRaisesRegex(BindingError, "s3-missing-version-id"):
            cap.parse_s3_object_lock_headers(
                {
                    "x-amz-object-lock-mode": "COMPLIANCE",
                    "x-amz-object-lock-retain-until-date": "2027-01-08T12:00:00Z",
                },
                now_utc=now,
            )

        with self.assertRaisesRegex(BindingError, "s3-retention-too-short"):
            cap.parse_s3_object_lock_headers(
                {
                    "x-amz-object-lock-mode": "COMPLIANCE",
                    "x-amz-object-lock-retain-until-date": "2026-12-20T12:00:00Z",
                    "x-amz-version-id": "v-1",
                },
                now_utc=now,
            )

    def test_prepare_ledger_advancement_links_seq3_to_seq5_idempotently(self) -> None:
        with tempfile.TemporaryDirectory() as td_str:
            ld = Path(td_str)
            seq3_bytes = b'{"schemaVersion": 1, "seq": 3}\n'
            (ld / "seq-0003.json").write_bytes(seq3_bytes)
            now = dt.datetime(2026, 12, 8, 12, 30, 0, tzinfo=dt.timezone.utc)
            res = cap.prepare_ledger_advancement(ld, now_utc=now)
            self.assertEqual(res["headSeq"], 5)
            self.assertEqual(len(res["filesToSign"]), 3)
            s4 = json.loads((ld / "seq-0004.json").read_text(encoding="utf-8"))
            s5 = json.loads((ld / "seq-0005.json").read_text(encoding="utf-8"))
            hd = json.loads((ld / "head.json").read_text(encoding="utf-8"))
            self.assertEqual(s4["prevEventSha256"], hashlib.sha256(seq3_bytes).hexdigest())
            self.assertEqual(s4["eventType"], "grant")
            self.assertEqual(s5["prevEventSha256"], hashlib.sha256((ld / "seq-0004.json").read_bytes()).hexdigest())
            self.assertEqual(s5["eventType"], "revoke")
            self.assertEqual(s5["targetGrantId"], s4["grantId"])
            self.assertEqual(hd["headEventSha256"], hashlib.sha256((ld / "seq-0005.json").read_bytes()).hexdigest())
            self.assertEqual(hd["headTimestampUtc"], "2026-12-08T12:30:00Z")

            # Re-running only refreshes head.json and never overwrites seq-0004 / seq-0005
            res2 = cap.prepare_ledger_advancement(ld, now_utc=now + dt.timedelta(minutes=5))
            self.assertEqual(len(res2["filesToSign"]), 1)
            self.assertTrue(res2["filesToSign"][0].endswith("head.json"))

    def test_emitted_qualification_schema_matches_successor_validator(self) -> None:
        baseline = succ.pinned_source_baseline()
        disp_sha = succ._verified_committed_ac10_disposition_sha256()
        self.assertIsNotNone(disp_sha)
        # Distinct synthetic 64-hex digests that never collide with committed files
        dig = lambda tag: hashlib.sha256(f"unit-test-unique-{tag}".encode()).hexdigest()
        qual = {
            "schemaVersion": 1,
            "story": "4.28",
            "attemptId": "s428-running-restore-20261208t124000z-request",
            "namespace": succ.RESTORE_NAMESPACE,
            "approver": "Administrator",
            "principal": cap.DEFAULT_PRINCIPAL,
            "pinnedKeyFingerprint": cap.DEFAULT_PINNED_FP,
            "procedureSha256": cap._sha256_file(succ.PROCEDURE),
            "recoveryRunbookSha256": cap._sha256_file(succ.RECOVERY_RUNBOOK),
            "ac10DispositionSha256": disp_sha,
            "restoreToolsAndCommandDigestsSha256": dig("tools"),
            "sourceTuple": baseline,
            "window": {
                "beginUtc": "2026-12-08T12:40:00Z",
                "endUtc": "2026-12-08T16:40:00Z",
            },
            "completedAtUtc": "2026-12-08T12:55:00Z",
            "phase1Fencing": {
                "targetKind": "isolated-netns-host",
                "targetIdentities": [
                    "s428-isolated-k3s-native-20261208t124000z",
                    "s428-isolated-rancher-app-20261208t124000z",
                ],
                "receiptSha256": dig("p1"),
                "preBootVerified": True,
                "postBootWithListenersVerified": True,
                "insideFencePositiveControl": {"target": "https://192.0.2.10:6443/readyz", "httpStatus": 200},
                "blockedLiveEndpoints": [
                    {
                        "endpoint": ep,
                        "outboundBlocked": True,
                        "inboundBlocked": True,
                        "method": "isolated-netns-and-connect-verify",
                    }
                    for ep in sorted(succ.REQUIRED_BLOCKED_ENDPOINTS)
                ],
            },
            "phase2BackupVerification": {
                "independentReaderPrincipal": f"{cap.DEFAULT_PRINCIPAL} (scaleway-s3-dedicated-iam-reader)",
                "receiptSha256": dig("p2"),
                "rancherAppBackup": {
                    "objectVersionId": "v-app-1",
                    "objectLockMode": "COMPLIANCE",
                    "retentionDays": 30,
                    "ciphertextSha256": dig("app-ct"),
                    "independentDecryptVerified": True,
                    "encryptionConfigCustodySeparate": True,
                    "backupCutSeq": 4,
                },
                "nativeK3sBackup": {
                    "objectVersionId": "v-k3s-1",
                    "objectLockMode": "COMPLIANCE",
                    "retentionDays": 30,
                    "ciphertextSha256": dig("k3s-ct"),
                    "independentDecryptVerified": True,
                    "encryptionKeyCustodySeparate": True,
                    "osAndDiskRecoveryMaterialsVerified": True,
                    "sqlitePragmaIntegrityCheck": "ok",
                    "configAndPkiPresent": True,
                    "backupCutSeq": 4,
                },
                "transferredOfflineIntoIsolate": True,
                "downstreamBusinessDataOrExternalEtcdCopied": False,
            },
            "phase3SeparateRunningRestores": {
                "separateTargetStatesUsed": True,
                "nativeK3sRestore": {
                    "targetIdentity": "s428-isolated-k3s-native-20261208t124000z",
                    "receiptSha256": dig("p3a"),
                    "bootedRunningK3s": True,
                    "k3sVersion": cap.EXPECTED_MANAGEMENT_VERSION,
                    "readyzOk": True,
                    "expectedCaVerified": True,
                    "independentNativeOperatorAccessOk": True,
                    "durationSeconds": 12.5,
                },
                "cleanRancherAppRestore": {
                    "targetIdentity": "s428-isolated-rancher-app-20261208t124000z",
                    "receiptSha256": dig("p3b"),
                    "cleanIsolatedApiUsed": True,
                    "k3sVersion": cap.EXPECTED_MANAGEMENT_VERSION,
                    "backupOperatorChartVersion": cap.EXPECTED_BACKUP_CHART_VERSION,
                    "backupCrdChartVersion": cap.EXPECTED_BACKUP_CHART_VERSION,
                    "backupOperatorRestoredSuccessfully": True,
                    "rancherServerReady": True,
                    "rancherVersion": cap.EXPECTED_RANCHER_VERSION,
                    "privateTlsVerified": True,
                    "hideLocalAuthProviderTrue": True,
                    "bootstrapLocalAdminDisabled": True,
                    "revivedUserLocalTokenCount": 0,
                    "keycloakOidcSoleAdminVerified": True,
                    "continuousDeliveryFalse": True,
                    "inheritedFromSqliteCountedAsAppRestore": False,
                    "durationSeconds": 95.3,
                },
            },
            "phase4AuthorityAndRevocation": {
                "receiptSha256": dig("p4"),
                "simulatedSourceLossWithoutDisruptingLive": True,
                "offsiteHeadIndependentlyAuthenticated": True,
                "lineageVerification": {
                    "verified": True,
                    "fencedPendingReconnectionApproval": True,
                    "deputyPresent": False,
                    "backupCutSeq": 4,
                    "headSeq": 5,
                    "headTimestampUtc": "2026-12-08T12:40:00Z",
                    "signedHeadSha256": dig("head"),
                    "postCutRevocationsApplied": [cap.CANARY_GRANT_ID],
                },
                "isolatedServicePositiveControl": {
                    "principal": cap.DEFAULT_PRINCIPAL,
                    "serviceSurface": "https://192.0.2.20:443/v3/clusters",
                    "httpStatus": 200,
                    "usedLiveEndpoint": False,
                },
                "credentialDenials": [
                    {
                        "category": "post-cut-revoked-credential",
                        "serviceSurface": "https://192.0.2.20:6443/api/v1/namespaces/cattle-system/configmaps",
                        "pairedPositiveControl": {
                            "principal": cap.DEFAULT_PRINCIPAL,
                            "serviceSurface": "https://192.0.2.20:6443/api/v1/namespaces/cattle-system/configmaps",
                            "httpStatus": 200,
                            "usedLiveEndpoint": False,
                        },
                        "serviceRefusalStatus": 403,
                        "boundaryDropCountedAsAuthDenial": False,
                        "observedOutcome": "denied",
                    },
                    {
                        "category": "stale-agent-credential",
                        "serviceSurface": "https://192.0.2.20:443/v3/clusters/c-ncwst",
                        "pairedPositiveControl": {
                            "principal": cap.DEFAULT_PRINCIPAL,
                            "serviceSurface": "https://192.0.2.20:443/v3/clusters/c-ncwst",
                            "httpStatus": 200,
                            "usedLiveEndpoint": False,
                        },
                        "serviceRefusalStatus": 401,
                        "boundaryDropCountedAsAuthDenial": False,
                        "observedOutcome": "denied",
                    },
                    {
                        "category": "stale-manager-credential",
                        "serviceSurface": "https://192.0.2.20:443/v3/clusters",
                        "pairedPositiveControl": {
                            "principal": cap.DEFAULT_PRINCIPAL,
                            "serviceSurface": "https://192.0.2.20:443/v3/clusters",
                            "httpStatus": 200,
                            "usedLiveEndpoint": False,
                        },
                        "serviceRefusalStatus": 401,
                        "boundaryDropCountedAsAuthDenial": False,
                        "observedOutcome": "denied",
                    },
                ],
                "reconciliationDurationSeconds": 4.2,
            },
            "phase5NativeContinuityAndFinalFence": {
                "receiptSha256": dig("p5"),
                "rancherUnreachableDuringNativeCheck": True,
                "directWorkloadKubeSystemUid": cap.WORKLOAD_KUBE_SYSTEM_UID,
                "representativeAuthorizedMaintenanceOperation": "Canary ConfigMap create/patch/delete/404",
                "isHealthReadOnly": False,
                "succeeded": True,
                "finalFencingReadbackPassed": True,
                "targetRemainsDisconnected": True,
                "reconnected": False,
                "timingsSeparatedFromArchiveAndLab": True,
            },
            "releases": {
                "restoredManagerReconnection": False,
                "story428Acceptance": False,
                "staging414": False,
                "g1": False,
            },
        }
        summary = succ.validate_restore_qualification(qual)
        self.assertEqual(summary["status"], "valid-running-restore-qualification")
        self.assertTrue(summary["targetRemainsDisconnected"])
        self.assertEqual(summary["releasesGranted"], [])

    def test_cli_refuses_repo_internal_request_dir(self) -> None:
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = cap.main([
                "prepare",
                "--request-dir", str(cap.REPO_ROOT / "forbidden-inside-git"),
                "--workload-kubeconfig", "/nonexistent/wl",
                "--management-kubeconfig", "/nonexistent/mg",
                "--prior-management-identity-dir", "/nonexistent/id",
                "--mgmt-ssh", "jpiquot@10.250.28.2",
                "--mgmt-known-hosts", "/nonexistent/kh",
                "--rancher-ca-crt", "/nonexistent/ca.crt",
                "--p4-bundle-dir", "/nonexistent/bundle",
                "--s3-env", "/nonexistent/s3.env",
                "--p8-custody-dir", "/nonexistent/p8",
                "--authority-ledger-dir", "/nonexistent/ledger",
                "--custody-json", "/nonexistent/custody.json",
                "--age-bin", "/nonexistent/age",
            ])
        self.assertEqual(rc, 1)
        self.assertIn("request-dir-must-be-outside-git", err.getvalue())


if __name__ == "__main__":
    unittest.main()
