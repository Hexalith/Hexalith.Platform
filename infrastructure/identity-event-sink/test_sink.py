"""Comprehensive offline unittest suite for Story 4.33 (AC1–AC6, zero skips)."""

from __future__ import annotations

from copy import deepcopy
import fcntl
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import adapter  # noqa: E402
from adapter import (  # noqa: E402
    Conflict,
    Refused,
    S3AuditObserver,
    S3CheckpointPublisher,
    S3Exporter,
    S3HeadPublisherClient,
    S3ObjectWriter,
    S3ReadOnlyObserver,
    S3TargetScope,
    Uncertain,
    create_immutable,
    encode,
    event_object,
    generation_object,
    namespace,
    raw_digest,
)
import handoff  # noqa: E402
import harness  # noqa: E402
import replay  # noqa: E402
from s3_fixture import AUTH_SCHEME, FaultRule, LocalVersionedS3Fixture, sha256_b64  # noqa: E402


def _retained_digest() -> str:
    # The plan is outside the generated bundle and is never updated by --generate.
    plan = handoff.REPO / (
        "_bmad-output/initiative-platform/tickets/"
        "epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/"
        "story-prove-the-s3-sink-and-checkpoint-lineage-adapter-offline-plan.md"
    )
    (digest,) = re.findall(
        r"^  - `infrastructure/identity-event-sink/evidence/report\.json`: `(sha256:[0-9a-f]{64})`$",
        plan.read_text(encoding="utf-8"), re.MULTILINE,
    )
    return digest


class _FixtureTestBase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="hx433-test-")
        self.addCleanup(self._tmp.cleanup)
        self.workspace = Path(self._tmp.name)
        self.bucket = "hx433-test-bucket"
        self.run_id = "offline"
        self.attempt_id = "unit-attempt"
        self.prefix = namespace(self.run_id, self.attempt_id)
        self.source_scope = {
            "instance": "offline-source-unit",
            "realm": f"hx419-{self.run_id}-{self.attempt_id}",
            "epoch": "epoch-unit-01",
            "baseline": "baseline-unit-01",
        }
        self.cuts = harness.build_source_cuts(self.source_scope, count=5)
        self.cut_fn = harness._cut_provider(self.cuts)
        self.fixture = LocalVersionedS3Fixture(
            bucket=self.bucket,
            prefix=self.prefix,
            kms_key_ref=harness.KMS_KEY_REF,
            workspace=self.workspace,
            default_max_keys=2,
        )
        self.addCleanup(self._close_fixture)
        self.scope, self.writer, self.head_client, self.ro_client = harness._make_clients(self.fixture)
        self.publisher = S3CheckpointPublisher(self.head_client, self.source_scope, max_keys=2)
        self.observer = S3AuditObserver(self.ro_client, max_keys=2)

    def _close_fixture(self) -> None:
        port = self.fixture.port
        db_path = self.fixture.db_path
        self.fixture.close()
        self.assertTrue(self.fixture.closed)
        self.assertFalse(db_path.exists())
        with self.assertRaises(ConnectionRefusedError):
            with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                pass
        self.assertFalse(any(self.workspace.iterdir()))

    def _raw_http(self, method: str, path: str, *, role: str | None, body: bytes = b"", headers: dict[str, str] | None = None) -> tuple[int, bytes]:
        req_headers = {"Content-Length": str(len(body))}
        if role is not None:
            req_headers["Authorization"] = f"{AUTH_SCHEME} role={role},token={self.fixture.token_for(role)}"
        if headers:
            req_headers.update(headers)
        conn = http.client.HTTPConnection(self.fixture.host, self.fixture.port, timeout=5.0)
        try:
            conn.request(method, path, body=body if body else None, headers=req_headers)
            resp = conn.getresponse()
            return resp.status, resp.read()
        finally:
            conn.close()


class TestFixtureCleanup(unittest.TestCase):
    def test_setup_failure_closes_server_and_workspace(self) -> None:
        case = TestAC1IsolationAndRoles("test_foreign_targets_and_role_violations_open_zero_sockets_pre_contact")
        with patch.object(harness, "_make_clients", side_effect=RuntimeError("setup-failed")):
            result = case.run()
        self.assertEqual(len(result.errors), 1)
        self.assertIn("setup-failed", result.errors[0][1])
        self.assertTrue(case.fixture.closed)
        self.assertFalse(case.workspace.exists())


class TestAC1IsolationAndRoles(_FixtureTestBase):
    def test_foreign_targets_and_role_violations_open_zero_sockets_pre_contact(self) -> None:
        with patch.object(socket, "create_connection", side_effect=AssertionError("unexpected-connection")) as connect:
            for bad_endpoint in (
                "https://s3.fr-par.scw.cloud",
                "https://s3.amazonaws.com",
                "http://example.com:80",
                "http://127.0.0.1:9000/extra",
                f"http://127.0.0.1:{self.fixture.port}/",
            ):
                with self.assertRaisesRegex(Refused, "foreign-endpoint-refused"):
                    S3TargetScope(
                        endpoint=bad_endpoint,
                        bucket=self.bucket,
                        prefix=self.prefix,
                        kms_key_ref=harness.KMS_KEY_REF,
                    )

            with self.assertRaisesRegex(Refused, "foreign-port-refused"):
                S3TargetScope(
                    endpoint=f"http://127.0.0.1:{self.fixture.port + 1}",
                    bucket=self.bucket,
                    prefix=self.prefix,
                    kms_key_ref=harness.KMS_KEY_REF,
                    expected_port=self.fixture.port,
                )

            for bad_prefix in (
                "hx419/",
                "hx419/run/",
                "hx419/run/./attempt/",
                "hx419/run/attempt/extra/",
                "hx419/run/attempt",
            ):
                with self.assertRaisesRegex(Refused, "prefix-out-of-scope"):
                    S3TargetScope(
                        endpoint=self.fixture.endpoint,
                        bucket=self.bucket,
                        prefix=bad_prefix,
                        kms_key_ref=harness.KMS_KEY_REF,
                    )

            with self.assertRaisesRegex(Refused, "write-retries-must-be-zero"):
                S3TargetScope(
                    endpoint=self.fixture.endpoint,
                    bucket=self.bucket,
                    prefix=self.prefix,
                    kms_key_ref=harness.KMS_KEY_REF,
                    sdk_write_retries=1,
                )

            with self.assertRaisesRegex(Refused, "foreign-endpoint-refused"):
                self.writer.get(self.prefix + "head.json", endpoint=f"http://127.0.0.1:{self.fixture.port + 1}")
            with self.assertRaisesRegex(Refused, "bucket-out-of-scope"):
                self.writer.get(self.prefix + "head.json", bucket="foreign-bucket")
            with self.assertRaisesRegex(Refused, "object-out-of-scope"):
                self.writer.put_immutable("hx419/other/attempt/events/a.json", b"{}")
            with self.assertRaisesRegex(Refused, "object-out-of-scope"):
                self.writer.put_immutable(self.prefix + "../escape.json", b"{}")
            with self.assertRaisesRegex(Refused, "immutable-writer-scope"):
                self.writer.put_immutable(self.prefix + "head.json", b"{}")
            with self.assertRaisesRegex(Refused, "head-writer-scope"):
                self.head_client.put_head_genesis(b"{}", key=self.prefix + "events/a.json")
            with self.assertRaisesRegex(Refused, "observer-read-only"):
                self.ro_client.put(self.prefix + "events/a.json", b"{}")
            with self.assertRaisesRegex(Refused, "observer-read-only"):
                self.ro_client.delete(self.prefix + "head.json")

        connect.assert_not_called()

    def test_server_side_role_and_prefix_denials_return_403_without_mutation(self) -> None:
        self.publisher.initialize()
        before_inventory = self.ro_client.inventory()
        body = encode({"test": 1})
        valid_headers = {
            "If-None-Match": "*",
            "x-amz-checksum-sha256": sha256_b64(body),
            "x-amz-storage-class": "STANDARD",
            "x-amz-server-side-encryption": "aws:kms",
            "x-amz-server-side-encryption-aws-kms-key-id": harness.KMS_KEY_REF,
        }

        cas_headers = dict(valid_headers)
        del cas_headers["If-None-Match"]
        cas_headers["If-Match"] = self.head_client.get(self.prefix + "head.json").etag
        cases = [
            ("GET", f"/{self.bucket}/{self.prefix}head.json", None, b"", {}),
            ("GET", f"/{self.bucket}/hx419/other/attempt/head.json", "read-only-observer", b"", {}),
            ("GET", f"/foreign-bucket/{self.prefix}head.json", "read-only-observer", b"", {}),
            ("GET", f"/{self.bucket}?versions&prefix=hx419/other/", "read-only-observer", b"", {}),
            ("PUT", f"/{self.bucket}/{self.prefix}head.json", "object-writer", body, valid_headers),
            ("PUT", f"/{self.bucket}/{self.prefix}head.json", "read-only-observer", body, cas_headers),
            ("PUT", f"/{self.bucket}/{self.prefix}events/e.json", "head-publisher", body, valid_headers),
            ("PUT", f"/{self.bucket}/{self.prefix}events/e.json", "read-only-observer", body, valid_headers),
            ("PUT", f"/{self.bucket}/hx419/other/attempt/events/e.json", "object-writer", body, valid_headers),
            ("DELETE", f"/{self.bucket}/{self.prefix}head.json", "read-only-observer", b"", {}),
            ("DELETE", f"/{self.bucket}/{self.prefix}head.json", "object-writer", b"", {}),
            ("DELETE", f"/{self.bucket}/{self.prefix}head.json", "head-publisher", b"", {}),
        ]
        for method, path, role, payload, hdrs in cases:
            status, _ = self._raw_http(method, path, role=role, body=payload, headers=hdrs)
            self.assertEqual(status, 403, f"Expected 403 for {method} {path} as {role}")

        self.assertEqual(self.ro_client.inventory(), before_inventory)


class TestAC2CreatesReadbackAndPaging(_FixtureTestBase):
    def test_put_wire_headers_opaque_etag_and_exact_readback(self) -> None:
        key = event_object(self.prefix, "ev01")
        body = encode({"event": "login", "seq": 1})
        self.fixture.clear_wire_log()
        ref = create_immutable(self.writer, self.writer, key, body, max_keys=2)
        put_entry = next(e for e in self.fixture.wire_log() if e["method"] == "PUT")
        self.assertEqual(put_entry["ifNoneMatch"], "*")
        self.assertEqual(put_entry["storageClass"], "STANDARD")
        self.assertEqual(put_entry["sse"], "aws:kms")
        self.assertEqual(put_entry["checksumSha256"], sha256_b64(body))
        self.assertNotEqual(put_entry["etag"].strip('"'), raw_digest(body))
        self.assertEqual(ref["sha256"], raw_digest(body))

        # Exact version readback validates explicit SHA-256
        exact = self.ro_client.get(key, version=ref["version"])
        self.assertIsNotNone(exact)
        assert exact is not None
        self.assertEqual(exact.body, body)
        self.assertEqual(exact.reference(), ref)

    def test_empty_and_null_version_id_and_corrupt_readback_refused(self) -> None:
        for bad_vid in ("", "null", " null ", " v1 ", "   "):
            self.assertFalse(adapter._valid_version_id(bad_vid))
        for bad_vid in ("", "null", " null "):
            rel = f"events/bad-{bad_vid.strip() or 'empty'}-{len(bad_vid)}.json"
            self.fixture.arm_fault(FaultRule(action="bad-version-id", method="PUT", relative_key=rel, value=bad_vid))
            with self.assertRaisesRegex(Refused, "invalid-version-receipt"):
                self.writer.put_immutable(self.prefix + rel, encode({"bad": bad_vid}))

        key = event_object(self.prefix, "ev-corrupt")
        body = encode({"ok": True})
        ref = create_immutable(self.writer, self.writer, key, body, max_keys=2)
        self.fixture.arm_fault(FaultRule(action="corrupt-readback-body", method="GET", relative_key="events/ev-corrupt.json"))
        with self.assertRaisesRegex(Refused, "readback-checksum-mismatch"):
            self.ro_client.get(key, version=ref["version"])

    def test_fixture_rejects_missing_or_bad_checksum_and_headers(self) -> None:
        body = encode({"x": 1})
        base = {
            "If-None-Match": "*",
            "x-amz-checksum-sha256": sha256_b64(body),
            "x-amz-storage-class": "STANDARD",
            "x-amz-server-side-encryption": "aws:kms",
            "x-amz-server-side-encryption-aws-kms-key-id": harness.KMS_KEY_REF,
        }
        # Bad checksum -> 400
        bad_cs = dict(base, **{"x-amz-checksum-sha256": sha256_b64(b"other")})
        status, _ = self._raw_http("PUT", f"/{self.bucket}/{self.prefix}events/h1.json", role="object-writer", body=body, headers=bad_cs)
        self.assertEqual(status, 400)
        # Wrong storage class -> 400
        bad_sc = dict(base, **{"x-amz-storage-class": "STANDARD_IA"})
        status, _ = self._raw_http("PUT", f"/{self.bucket}/{self.prefix}events/h2.json", role="object-writer", body=body, headers=bad_sc)
        self.assertEqual(status, 400)
        # Wrong KMS key -> 403
        bad_kms = dict(base, **{"x-amz-server-side-encryption-aws-kms-key-id": "wrong-kms-key"})
        status, _ = self._raw_http("PUT", f"/{self.bucket}/{self.prefix}events/h3.json", role="object-writer", body=body, headers=bad_kms)
        self.assertEqual(status, 403)

    def test_multipage_list_versions_preserves_delete_markers_and_refuses_truncation(self) -> None:
        for i in range(4):
            create_immutable(self.writer, self.writer, event_object(self.prefix, f"k{i}"), encode({"i": i}), max_keys=2)
        dm_key = event_object(self.prefix, "k2")
        dm_vid = self.fixture.inject_delete_marker(dm_key)

        entries, pages = self.ro_client.inventory_pages(max_keys=2)
        self.assertGreaterEqual(len(pages), 3)
        self.assertTrue(pages[0]["isTruncated"])
        self.assertTrue(pages[0]["nextKeyMarker"])
        self.assertTrue(pages[0]["nextVersionIdMarker"])
        self.assertFalse(pages[-1]["isTruncated"])
        self.assertEqual(len(entries), 5)
        dm_matches = [e for e in entries if e["deleted"]]
        self.assertEqual(len(dm_matches), 1)
        self.assertEqual(dm_matches[0]["key"], dm_key)
        self.assertEqual(dm_matches[0]["version"], dm_vid)

        # Truncated scan without markers refused fail-closed
        self.fixture.arm_fault(FaultRule(action="truncate-list", method="GET"))
        with self.assertRaisesRegex(Refused, "inventory-pagination-truncated"):
            self.ro_client.inventory_pages(max_keys=2)


class TestAC3ConflictsAndUncertainWrites(_FixtureTestBase):
    def test_412_and_409_conflicts_including_delete_marker_with_zero_retries(self) -> None:
        self.publisher.initialize()
        key = event_object(self.prefix, "c1")
        body = encode({"v": 1})
        ref = create_immutable(self.writer, self.writer, key, body, max_keys=2)

        # 412 matching reconciles cleanly with 1 PUT attempt
        self.fixture.clear_wire_log()
        self.assertEqual(create_immutable(self.writer, self.writer, key, body, max_keys=2), ref)
        self.assertEqual(harness._count_puts(self.fixture.wire_log(), key=key), 1)

        # 409 matching reconciles cleanly with 1 PUT attempt
        self.fixture.clear_wire_log()
        self.fixture.arm_fault(FaultRule(action="conflict-409", method="PUT", relative_key="events/c1.json"))
        self.assertEqual(create_immutable(self.writer, self.writer, key, body, max_keys=2), ref)
        self.assertEqual(harness._count_puts(self.fixture.wire_log(), key=key), 1)

        # 409 content mismatch halts fail-closed with 1 PUT attempt
        self.fixture.clear_wire_log()
        self.fixture.arm_fault(FaultRule(action="conflict-409", method="PUT", relative_key="events/c1.json"))
        with self.assertRaisesRegex(Refused, "immutable-content-conflict"):
            create_immutable(self.writer, self.writer, key, encode({"v": 2}), max_keys=2)
        self.assertEqual(harness._count_puts(self.fixture.wire_log(), key=key), 1)

        # Delete-marker interactions:
        # (a) Injected 412 against delete marker halts fail-closed with 0 new versions
        dm_key = event_object(self.prefix, "c-dm")
        dm_rel = dm_key.removeprefix(self.prefix)
        self.fixture.inject_delete_marker(dm_key)
        self.fixture.clear_wire_log()
        self.fixture.arm_fault(FaultRule(action="conflict-412", method="PUT", relative_key=dm_rel))
        with self.assertRaisesRegex(Refused, "delete-marker-conflict"):
            create_immutable(self.writer, self.writer, dm_key, encode({"v": 3}), max_keys=2)
        self.assertEqual(harness._count_puts(self.fixture.wire_log(), key=dm_key), 1)
        self.assertEqual(len(self.ro_client.inventory(for_key=dm_key)), 1)

        # (b) Natural S3 200 over delete marker creates version, then require_unique_version fails closed
        self.fixture.clear_wire_log()
        with self.assertRaisesRegex(Refused, "delete-marker-conflict"):
            create_immutable(self.writer, self.writer, dm_key, encode({"v": 3}), max_keys=2)
        natural_put = next(e for e in self.fixture.wire_log() if e["method"] == "PUT" and e["key"] == dm_key)
        self.assertEqual(natural_put["status"], 200)
        self.assertEqual(harness._count_puts(self.fixture.wire_log(), key=dm_key), 1)
        self.assertEqual(len(self.ro_client.inventory(for_key=dm_key)), 2)

        # (c) head.json If-Match 412 against a delete marker fails closed without creating a new version
        latest_head = self.head_client.get(self.prefix + "head.json")
        assert latest_head is not None
        self.fixture.inject_delete_marker(self.prefix + "head.json")
        before_head_count = len(self.ro_client.inventory(for_key=self.prefix + "head.json"))
        self.fixture.clear_wire_log()
        with self.assertRaisesRegex(Conflict, "conditional-conflict"):
            self.head_client.put_head_cas(encode({"after": "dm"}), if_match=latest_head.etag)
        head_put = next(e for e in self.fixture.wire_log() if e["method"] == "PUT" and e["key"] == self.prefix + "head.json")
        self.assertEqual(head_put["status"], 412)
        self.assertTrue(head_put["againstDeleteMarker"])
        self.assertEqual(len(self.ro_client.inventory(for_key=self.prefix + "head.json")), before_head_count)

    def test_lost_responses_before_and_after_commit_on_event_generation_and_head(self) -> None:
        self.publisher.initialize()
        fence_1, _ = self.publisher.takeover("writer-1")

        # Event lost BEFORE commit -> Uncertain, 1 PUT attempt, nothing stored
        k0 = sorted(self.cuts[0]["records"])[0]
        ev0_key = event_object(self.prefix, k0)
        ev0_rel = ev0_key.removeprefix(self.prefix)
        ev0_body = encode(self.cuts[0]["records"][k0])
        self.fixture.clear_wire_log()
        self.fixture.arm_fault(FaultRule(action="drop-before-commit", method="PUT", relative_key=ev0_rel))
        with self.assertRaisesRegex(Uncertain, "immutable-write-unresolved"):
            create_immutable(self.writer, self.writer, ev0_key, ev0_body, max_keys=2)
        self.assertEqual(harness._count_puts(self.fixture.wire_log(), key=ev0_key), 1)
        self.assertIsNone(self.ro_client.get(ev0_key))

        # Event lost AFTER commit -> reconciles cleanly, 1 PUT attempt
        self.fixture.clear_wire_log()
        self.fixture.arm_fault(FaultRule(action="drop-after-commit", method="PUT", relative_key=ev0_rel))
        ref0 = create_immutable(self.writer, self.writer, ev0_key, ev0_body, max_keys=2)
        self.assertEqual(harness._count_puts(self.fixture.wire_log(), key=ev0_key), 1)
        self.assertEqual(self.ro_client.get(ev0_key, version=ref0["version"]).body, ev0_body)

        # Generation lost BEFORE commit -> Uncertain, 1 PUT attempt, nothing stored
        exporter = S3Exporter(self.cut_fn, self.writer, self.publisher, fence_1, max_keys=2)
        k1 = sorted(self.cuts[0]["records"])[1]
        ev1_key = event_object(self.prefix, k1)
        ref1 = create_immutable(self.writer, self.writer, ev1_key, encode(self.cuts[0]["records"][k1]), max_keys=2)
        prev_head_ver, _ = self.publisher.history()[-1]
        gen0_body = encode(
            {
                "preparedAt": prev_head_ver.reference(),
                "fence": fence_1,
                "predecessor": None,
                "cut": self.cuts[0]["cut"],
                "members": {k0: ref0, k1: ref1},
            }
        )
        gen0_key = generation_object(self.prefix, gen0_body)
        gen0_rel = gen0_key.removeprefix(self.prefix)
        self.fixture.clear_wire_log()
        self.fixture.arm_fault(FaultRule(action="drop-before-commit", method="PUT", relative_key=gen0_rel))
        with self.assertRaisesRegex(Uncertain, "immutable-write-unresolved"):
            create_immutable(self.writer, self.writer, gen0_key, gen0_body, max_keys=2)
        self.assertEqual(harness._count_puts(self.fixture.wire_log(), key=gen0_key), 1)
        self.assertIsNone(self.ro_client.get(gen0_key))

        # Generation lost AFTER commit -> reconciles cleanly, 1 PUT attempt
        self.fixture.clear_wire_log()
        self.fixture.arm_fault(FaultRule(action="drop-after-commit", method="PUT", relative_key=gen0_rel))
        gen0_ref = create_immutable(self.writer, self.writer, gen0_key, gen0_body, max_keys=2)
        self.assertEqual(harness._count_puts(self.fixture.wire_log(), key=gen0_key), 1)
        pred = None

        # Head lost BEFORE commit -> Uncertain, 1 PUT attempt, history intact
        self.fixture.clear_wire_log()
        self.fixture.arm_fault(FaultRule(action="drop-before-commit", method="PUT", relative_key="head.json"))
        with self.assertRaisesRegex(Uncertain, "head-update-unresolved"):
            self.publisher.publish(fence_1, pred, gen0_ref, cut_provider=self.cut_fn)
        self.assertEqual(harness._count_puts(self.fixture.wire_log(), key=self.prefix + "head.json"), 1)

        # Head lost AFTER commit followed immediately by concurrent writer-2 takeover -> accepted from lineage!
        takeover_done: dict[str, object] = {}

        def do_takeover() -> None:
            pub2 = S3CheckpointPublisher(self.head_client, self.source_scope, max_keys=2)
            takeover_done["result"] = pub2.takeover("writer-2")

        self.fixture.clear_wire_log()
        self.fixture.arm_fault(
            FaultRule(action="drop-after-commit", method="PUT", relative_key="head.json", after_commit_callback=do_takeover)
        )
        committed_head_ref = self.publisher.publish(fence_1, pred, gen0_ref, cut_provider=self.cut_fn)
        self.assertEqual(harness._count_puts(self.fixture.wire_log(), key=self.prefix + "head.json"), 2)
        self.assertIn("result", takeover_done)
        history = self.publisher.history()
        _, latest_after_takeover = history[-1]
        self.assertEqual(latest_after_takeover["fence"], {"epoch": 2, "owner": "writer-2"})
        published, head = history[-2]
        self.assertEqual(committed_head_ref, published.reference())
        self.assertEqual(committed_head_ref, latest_after_takeover["previousHead"])
        self.assertEqual((head["fence"], head["generation"]), (fence_1, gen0_ref))

    def test_publisher_loses_cas_to_competing_takeover(self) -> None:
        self.publisher.initialize()
        fence, _ = self.publisher.takeover("writer-1")
        _, _, other_client, _ = harness._make_clients(self.fixture)
        competitor = S3CheckpointPublisher(other_client, self.source_scope, max_keys=2)
        original_put = self.head_client.put_head_cas
        for status in (412, 409):
            with self.subTest(status=status):
                exporter = S3Exporter(self.cut_fn, self.writer, self.publisher, fence, max_keys=2)
                predecessor, candidate, _ = exporter.prepare_next()
                before = self.publisher.history()
                winning = []

                def race(body, *, if_match):
                    competitor.takeover(f"winner-{status}")
                    winning.extend(competitor.history())
                    if status == 409:
                        self.fixture.arm_fault(FaultRule(action="conflict-409", method="PUT", relative_key="head.json"))
                    return original_put(body, if_match=if_match)

                self.fixture.clear_wire_log()
                with patch.object(self.head_client, "put_head_cas", side_effect=race) as cas:
                    with self.assertRaisesRegex(Conflict, "head-cas-conflict") as raised:
                        self.publisher.publish(fence, predecessor, candidate, cut_provider=self.cut_fn)
                self.assertEqual(raised.exception.status, status)
                cas.assert_called_once()
                self.assertEqual(harness._count_puts(self.fixture.wire_log(), key=self.prefix + "head.json"), 2)
                self.assertEqual(winning[:-1], before)
                self.assertEqual(self.publisher.history(), winning)
                fence = winning[-1][1]["fence"]


class TestAC4GenesisRestartTakeoverAndNonRegression(_FixtureTestBase):
    def test_genesis_refused_on_nonempty_prefix_without_head(self) -> None:
        create_immutable(self.writer, self.writer, event_object(self.prefix, "preexisting"), encode({"x": 1}), max_keys=2)
        with self.assertRaisesRegex(Refused, "cannot-reinitialize-nonempty-attempt"):
            self.publisher.initialize()
        self.assertIsNone(self.ro_client.get(self.prefix + "head.json"))

    def test_genesis_invalid_scope_refused_pre_put_and_lost_ack_recovers_after_takeover(self) -> None:
        bad_pub = S3CheckpointPublisher(self.head_client, {"instance": "BAD SPACE!", "realm": "r", "epoch": "e", "baseline": "b"}, max_keys=2)
        self.fixture.clear_wire_log()
        with self.assertRaisesRegex(Refused, "head-genesis-invalid"):
            bad_pub.initialize()
        self.assertEqual(harness._count_puts(self.fixture.wire_log()), 0)
        self.assertEqual(self.ro_client.inventory(), [])

        # Lost genesis ack AFTER commit followed immediately by concurrent takeover recovers genesis ref!
        takeover_done: dict[str, object] = {}

        def concurrent_takeover() -> None:
            pub2 = S3CheckpointPublisher(self.head_client, self.source_scope, max_keys=2)
            takeover_done["result"] = pub2.takeover("writer-1")

        self.fixture.arm_fault(
            FaultRule(action="drop-after-commit", method="PUT", relative_key="head.json", after_commit_callback=concurrent_takeover)
        )
        genesis_ref = self.publisher.initialize()
        self.assertIn("result", takeover_done)
        chain = self.publisher.history()
        self.assertEqual(len(chain), 2)
        self.assertEqual(chain[0][0].reference(), genesis_ref)
        self.assertEqual(chain[-1][1]["fence"], {"epoch": 1, "owner": "writer-1"})

    def test_genesis_reinit_missing_head_three_restarts_stale_writer_and_older_head_replay(self) -> None:
        # Missing head transitions refused
        with self.assertRaisesRegex(Refused, "head-missing"):
            self.publisher.history()
        with self.assertRaisesRegex(Refused, "head-missing"):
            self.publisher.takeover("writer-1")

        # Genesis succeeds once; reinit refused with history intact
        genesis_ref = self.publisher.initialize()
        with self.assertRaisesRegex(Refused, "cannot-reinitialize-existing-head"):
            self.publisher.initialize()
        self.assertEqual(len(self.publisher.history()), 1)
        self.assertEqual(self.publisher.history()[0][0].reference(), genesis_ref)

        # Takeover advances epoch via If-Match; reused token refused
        fence_1, _ = self.publisher.takeover("writer-1")
        self.assertEqual(fence_1, {"epoch": 1, "owner": "writer-1"})
        with self.assertRaisesRegex(Refused, "writer-token-reused"):
            self.publisher.takeover("writer-1")

        # Restart #1: discard local state before generation commit
        pub_a = S3CheckpointPublisher(self.head_client, self.source_scope, max_keys=2)
        exp_a = S3Exporter(self.cut_fn, self.writer, pub_a, fence_1, max_keys=2)
        _, head0_ref, h0 = exp_a.publish_next()
        self.assertEqual(h0, 0)
        _, dec0 = self.observer.observe(self.cuts)
        self.assertEqual((dec0["status"], dec0["horizon"]), ("proven", 0))

        # Restart #2: prepare cut 1 (events + generation), discard all local state BEFORE head CAS
        exp_a.prepare_next()
        del pub_a, exp_a
        pub_b = S3CheckpointPublisher(self.head_client, self.source_scope, max_keys=2)
        exp_b = S3Exporter(self.cut_fn, self.writer, pub_b, fence_1, max_keys=2)
        _, head1_ref, h1 = exp_b.publish_next()
        self.assertEqual(h1, 1)

        # Restart #3: discard all local state AFTER head CAS; fresh instance advances to cut 2
        del pub_b, exp_b
        pub_c = S3CheckpointPublisher(self.head_client, self.source_scope, max_keys=2)
        exp_c = S3Exporter(self.cut_fn, self.writer, pub_c, fence_1, max_keys=2)
        _, head2_ref, h2 = exp_c.publish_next()
        self.assertEqual(h2, 2)
        _, dec2 = self.observer.observe(self.cuts)
        self.assertEqual((dec2["status"], dec2["horizon"]), ("proven", 2))

        # Takeover to writer-2 fences out stale writer-1
        fence_2, _ = pub_c.takeover("writer-2")
        self.assertEqual(fence_2, {"epoch": 2, "owner": "writer-2"})
        with self.assertRaisesRegex(Refused, "stale-writer"):
            exp_c.publish_next()

        # A takeover changes the fence without changing the last accepted cut.
        _, takeover = self.observer.observe(self.cuts)
        self.assertEqual((takeover["status"], takeover["epoch"], takeover["horizon"]), ("proven", 2, 2))
        accepted = deepcopy(self.observer.state)
        _, same_cut = self.observer.observe(self.cuts, override_head_version=head2_ref["version"])
        self.assertEqual((same_cut["status"], same_cut["reason"]), ("refused", "accepted-head-regressed"))
        self.assertEqual(self.observer.state, accepted)

        # An earlier cut must also be refused.
        _, dec_regressed = self.observer.observe(self.cuts, override_head_version=head0_ref["version"])
        self.assertEqual(dec_regressed["status"], "refused")
        self.assertEqual(dec_regressed["reason"], "accepted-head-regressed")
        self.assertEqual(dec_regressed["horizon"], 2)
        self.assertEqual(self.observer.state["horizon"], 2)
        self.assertNotEqual(head0_ref["version"], head2_ref["version"])
        self.assertNotEqual(head1_ref["version"], head2_ref["version"])


    def test_publisher_rejects_stale_fence_with_current_predecessor(self) -> None:
        self.publisher.initialize()
        stale, _ = self.publisher.takeover("writer-1")
        current, current_head = self.publisher.takeover("writer-2")
        exporter = S3Exporter(self.cut_fn, self.writer, self.publisher, current, max_keys=2)
        pred, ref, _ = exporter.prepare_next()
        generation = adapter.read_generation(self.writer, self.prefix, ref)
        self.assertEqual(generation["preparedAt"], current_head)
        body = encode({**generation, "fence": stale})
        stale_ref = create_immutable(self.writer, self.writer, generation_object(self.prefix, body), body, max_keys=2)
        before = self.publisher.history()
        self.fixture.clear_wire_log()
        with self.assertRaisesRegex(Refused, "stale-writer"):
            self.publisher.publish(stale, pred, stale_ref, cut_provider=self.cut_fn)
        self.assertEqual(harness._count_puts(self.fixture.wire_log()), 0)
        self.assertEqual(self.publisher.history(), before)


class TestAC5WrongVersionsAndExtras(_FixtureTestBase):
    def _seed_cut0(self):
        self.publisher.initialize()
        fence, _ = self.publisher.takeover("writer-1")
        exporter = S3Exporter(self.cut_fn, self.writer, self.publisher, fence, max_keys=2)
        gen0_ref, head0_ref, _ = exporter.publish_next()
        _, dec0 = self.observer.observe(self.cuts)
        self.assertEqual((dec0["status"], dec0["horizon"]), ("proven", 0))
        return fence, exporter, gen0_ref, head0_ref

    def test_generation_wrong_version_id_and_sha256_mismatch(self) -> None:
        fence, _, gen0_ref, head0_ref = self._seed_cut0()
        prior = adapter.read_generation(self.writer, self.prefix, gen0_ref, max_keys=2)
        bad_members = dict(prior["members"])
        k0 = sorted(bad_members)[0]
        bad_members[k0] = {**bad_members[k0], "version": "v999999-missing"}
        for k in sorted(set(self.cuts[1]["records"]) - set(self.cuts[0]["records"])):
            bad_members[k] = create_immutable(self.writer, self.writer, event_object(self.prefix, k), encode(self.cuts[1]["records"][k]), max_keys=2)
        bad_body = encode({"preparedAt": head0_ref, "fence": fence, "predecessor": gen0_ref, "cut": self.cuts[1]["cut"], "members": bad_members})
        bad_ref = create_immutable(self.writer, self.writer, generation_object(self.prefix, bad_body), bad_body, max_keys=2)
        with self.assertRaisesRegex(Refused, "exact-version-mismatch"):
            self.publisher.publish(fence, gen0_ref, bad_ref, cut_provider=self.cut_fn)
        _, dec = self.observer.observe(self.cuts)
        self.assertEqual((dec["status"], dec["reason"], dec["horizon"]), ("refused", "exact-version-mismatch", 0))

    def test_generation_sha256_mismatch_refused_by_publisher_and_observer(self) -> None:
        fence, _, gen0_ref, head0_ref = self._seed_cut0()
        prior = adapter.read_generation(self.writer, self.prefix, gen0_ref, max_keys=2)
        bad_members = dict(prior["members"])
        k0 = sorted(bad_members)[0]
        bad_members[k0] = {**bad_members[k0], "sha256": "0" * 64}
        for k in sorted(set(self.cuts[1]["records"]) - set(self.cuts[0]["records"])):
            bad_members[k] = create_immutable(self.writer, self.writer, event_object(self.prefix, k), encode(self.cuts[1]["records"][k]), max_keys=2)
        bad_body = encode({"preparedAt": head0_ref, "fence": fence, "predecessor": gen0_ref, "cut": self.cuts[1]["cut"], "members": bad_members})
        bad_ref = create_immutable(self.writer, self.writer, generation_object(self.prefix, bad_body), bad_body, max_keys=2)
        with self.assertRaisesRegex(Refused, "exact-version-mismatch"):
            self.publisher.publish(fence, gen0_ref, bad_ref, cut_provider=self.cut_fn)
        _, dec = self.observer.observe(self.cuts)
        self.assertEqual((dec["status"], dec["reason"], dec["horizon"]), ("refused", "exact-version-mismatch", 0))

    def test_head_wrong_version_id_and_tampered_sha256_rejected(self) -> None:
        fence, _, gen0_ref, head0_ref = self._seed_cut0()
        _, current_head = self.publisher.history()[-1]
        # (a) Tampered previousHead.sha256 rejected by both publisher and observer
        tampered_sha_head = {
            **current_head,
            "revision": current_head["revision"] + 1,
            "previousHead": {**head0_ref, "sha256": "0" * 64},
            "fence": {"epoch": fence["epoch"] + 1, "owner": "rogue-sha"},
            "generation": gen0_ref,
        }
        self.fixture.inject_raw_version(self.prefix + "head.json", encode(tampered_sha_head))
        with self.assertRaisesRegex(Refused, "exact-version-mismatch"):
            self.publisher.history()
        _, dec_sha = self.observer.observe(self.cuts)
        self.assertEqual((dec_sha["status"], dec_sha["reason"], dec_sha["horizon"]), ("refused", "exact-version-mismatch", 0))

        # (b) Tampered previousHead.version rejected by both publisher and observer
        tampered_vid_head = {
            **current_head,
            "revision": current_head["revision"] + 1,
            "previousHead": {**head0_ref, "version": "v999999-bogus"},
            "fence": {"epoch": fence["epoch"] + 1, "owner": "rogue-writer"},
            "generation": gen0_ref,
        }
        self.fixture.inject_raw_version(self.prefix + "head.json", encode(tampered_vid_head))
        with self.assertRaisesRegex(Refused, "exact-version-mismatch"):
            self.publisher.history()
        _, dec = self.observer.observe(self.cuts)
        self.assertEqual((dec["status"], dec["reason"], dec["horizon"]), ("refused", "exact-version-mismatch", 0))

    def test_non_unique_version_delete_marker_and_unexplained_object(self) -> None:
        fence, exporter, _, _ = self._seed_cut0()
        pred, gen1_ref, _ = exporter.prepare_next()
        k0 = sorted(self.cuts[0]["records"])[0]
        self.fixture.inject_raw_version(event_object(self.prefix, k0), encode(self.cuts[0]["records"][k0]))
        with self.assertRaisesRegex(Refused, "immutable-version-conflict"):
            self.publisher.publish(fence, pred, gen1_ref, cut_provider=self.cut_fn)
        _, dec = self.observer.observe(self.cuts)
        self.assertEqual((dec["status"], dec["reason"], dec["horizon"]), ("refused", "unexplained-object-version", 0))

    def test_unexplained_extra_object_holds_frontier(self) -> None:
        fence, exporter, _, _ = self._seed_cut0()
        pred, gen1_ref, _ = exporter.prepare_next()
        self.fixture.inject_raw_version(self.prefix + "extra/unexplained.json", encode({"x": 1}))
        with self.assertRaisesRegex(Refused, "unexplained-object-version"):
            self.publisher.publish(fence, pred, gen1_ref, cut_provider=self.cut_fn)
        _, dec = self.observer.observe(self.cuts)
        self.assertEqual((dec["status"], dec["reason"], dec["horizon"]), ("refused", "unexplained-object-version", 0))

    def test_head_delete_marker_alone_holds_frontier(self) -> None:
        fence, exporter, _, _ = self._seed_cut0()
        pred, gen1_ref, _ = exporter.prepare_next()
        _, before = self.observer.observe(self.cuts)
        self.assertEqual((before["status"], before["horizon"]), ("proven", 0))
        self.fixture.inject_delete_marker(self.prefix + "head.json")
        with self.assertRaisesRegex(Refused, "delete-marker-conflict"):
            self.publisher.publish(fence, pred, gen1_ref, cut_provider=self.cut_fn)
        _, dec_dm = self.observer.observe(self.cuts)
        self.assertEqual((dec_dm["status"], dec_dm["reason"], dec_dm["horizon"]), ("refused", "unexplained-object-version", 0))

    def test_non_finite_document_non_ascii_bodies_and_overlapped_head_change_refused(self) -> None:
        # Non-finite JSON constants refused by document()
        for bad_json in (
            b'{"fence":NaN,"generation":null,"previousHead":null,"revision":0,"sourceScope":{}}',
            b'{"fence":Infinity,"generation":null,"previousHead":null,"revision":0,"sourceScope":{}}',
        ):
            ver = adapter.Version(self.prefix + "head.json", "v1", '"e"', bad_json)
            with self.assertRaisesRegex(Refused, "checkpoint-invalid"):
                adapter.document(ver, adapter.HEAD_FIELDS)

        # Non-ASCII string in CapturedVersionView raises Refused instead of UnicodeError
        with self.assertRaisesRegex(Refused, "non-ascii-object-body"):
            adapter.CapturedVersionView(
                self.prefix,
                [{"key": self.prefix + "head.json", "version": "v1", "etag": '"e"', "deleted": False}],
                ["caf\u00e9"],
            )

        # Non-ASCII bytes in S3 object body raises Refused in S3AuditObserver.collect()
        self._seed_cut0()
        self.fixture.inject_raw_version(self.prefix + "extra/nonascii.json", b"\xff\xfe")
        with self.assertRaisesRegex(Refused, "non-ascii-object-body"):
            self.observer.collect()

    def test_observer_collect_refuses_concurrent_head_change(self) -> None:
        self._seed_cut0()
        orig_inventory_pages = self.ro_client.inventory_pages
        counter = [0]

        def racing_inventory_pages(*args, **kwargs):
            res = orig_inventory_pages(*args, **kwargs)
            counter[0] += 1
            self.publisher.takeover(f"concurrent-writer-{counter[0]}")
            return res

        with patch.object(self.ro_client, "inventory_pages", side_effect=racing_inventory_pages):
            with self.assertRaisesRegex(Refused, "observation-overlapped-change"):
                self.observer.collect()
        with patch.object(self.ro_client, "inventory_pages", side_effect=racing_inventory_pages):
            _, dec = self.observer.observe(self.cuts)
            self.assertEqual((dec["status"], dec["reason"], dec["horizon"]), ("refused", "observation-overlapped-change", 0))


class TestFixtureTeardown(_FixtureTestBase):
    def test_workspace_must_be_empty(self) -> None:
        leftover = self.workspace / "unexpected"
        leftover.touch()
        self.addCleanup(leftover.unlink)
        with self.assertRaisesRegex(RuntimeError, "fixture-teardown-incomplete"):
            harness._assert_teardown(self.fixture, self.workspace)

    def test_connection_timeout_is_inconclusive(self) -> None:
        with patch.object(socket, "create_connection", side_effect=TimeoutError):
            with self.assertRaisesRegex(RuntimeError, "fixture-teardown-unverified"):
                harness._assert_teardown(self.fixture, self.workspace)


class TestAC6ReplayAndStory430Handoff(unittest.TestCase):
    def test_strict_json_rejects_duplicate_keys_non_finite_floats_and_deep_nesting(self) -> None:
        with self.assertRaisesRegex(replay.ReplayRefusal, "duplicate-json-key"):
            replay.parse_strict_json(b'{"a":1,"a":2}')
        with self.assertRaisesRegex(replay.ReplayRefusal, "non-finite-float"):
            replay.parse_strict_json(b'{"a":NaN}')
        with self.assertRaisesRegex(replay.ReplayRefusal, "non-finite-float"):
            replay.parse_strict_json(b'{"a":Infinity}')
        deep = b"[" * 130 + b"0" + b"]" * 130
        with self.assertRaisesRegex(replay.ReplayRefusal, "nesting-limit-exceeded"):
            replay.parse_strict_json(b'{"deep":' + deep + b"}")

    def test_retained_captures_replay_and_refuse_omission_alteration_and_swap(self) -> None:
        primary = replay.load_capture(handoff.LEDGER)
        comparison = replay.load_capture(handoff.COMPARISON)
        compared = replay.compare_captures(primary, comparison)
        self.assertTrue(compared["decisionsMatch"])

        # Reusing the same capture twice refused
        with self.assertRaisesRegex(replay.ReplayRefusal, "reused-capture"):
            replay.compare_captures(primary, deepcopy(primary))

        # Omitting a main step refused
        omitted_main = deepcopy(primary)
        omitted_main["mainLineage"].pop()
        with self.assertRaisesRegex(replay.ReplayRefusal, "missing-main-step"):
            replay.replay_capture(omitted_main)

        # Omitting a negative probe refused
        omitted_probe = deepcopy(primary)
        omitted_probe["negativeProbes"].pop()
        with self.assertRaisesRegex(replay.ReplayRefusal, "missing-negative-probe"):
            replay.replay_capture(omitted_probe)

        # Altering a recorded decision refused
        altered = deepcopy(primary)
        altered["mainLineage"][5]["decision"]["horizon"] = 99
        with self.assertRaisesRegex(replay.ReplayRefusal, "decision-drift"):
            replay.replay_capture(altered)

        # Cross-run swap of a main step refused
        swapped_step = deepcopy(primary)
        swapped_step["mainLineage"][5] = deepcopy(comparison["mainLineage"][5])
        with self.assertRaisesRegex(replay.ReplayRefusal, "step-order-or-scope-mismatch"):
            replay.replay_capture(swapped_step)

        # Cross-run swap of an inner snapshot only (preserving outer step prefix) refused
        swapped_snap = deepcopy(primary)
        swapped_snap["mainLineage"][5]["snapshot"] = deepcopy(comparison["mainLineage"][5]["snapshot"])
        with self.assertRaisesRegex(replay.ReplayRefusal, "cross-run-swap"):
            replay.replay_capture(swapped_snap)

        # Cross-run swap of a negative probe refused
        swapped_probe = deepcopy(primary)
        swapped_probe["negativeProbes"][1] = deepcopy(comparison["negativeProbes"][1])
        with self.assertRaisesRegex(replay.ReplayRefusal, "probe-order-or-scope-mismatch"):
            replay.replay_capture(swapped_probe)

        # Digest mismatch refused
        with self.assertRaisesRegex(replay.ReplayRefusal, "capture-digest-mismatch"):
            replay.verify_file(handoff.LEDGER, "sha256:" + "0" * 64)

    def test_replay_rejects_tampered_receipts_and_cross_run_probe_evidence(self) -> None:
        primary = replay.load_capture(handoff.LEDGER)
        comparison = replay.load_capture(handoff.COMPARISON)

        def _by_label(items, label):
            return next(i for i, item in enumerate(items) if item["label"] == label)

        # 1. Tamper genesis putProof.etag
        t = deepcopy(primary)
        t["mainLineage"][_by_label(t["mainLineage"], "genesis")]["putProof"]["etag"] = '"wrong-etag"'
        with self.assertRaisesRegex(replay.ReplayRefusal, "genesis-proof-invalid"):
            replay.replay_capture(t)

        # 2. Tamper generationRef / reconciledGenerationRef / headRef on cuts 0, 2, 3, 4
        for label, field, err in (
            ("cut-0-normal", "generationRef", "cut0-proof-invalid"),
            ("cut-0-normal", "headRef", "cut0-proof-invalid"),
            ("cut-2-empty-state-restart-before-head-cas", "reconciledGenerationRef", "cut2-proof-invalid"),
            ("cut-2-empty-state-restart-before-head-cas", "headRef", "cut2-proof-invalid"),
            ("cut-3-before-post-cas-restart", "generationRef", "cut3-proof-invalid"),
            ("cut-4-after-post-cas-restart", "headRef", "pagination-depth-invalid"),
        ):
            t = deepcopy(primary)
            t["mainLineage"][_by_label(t["mainLineage"], label)][field]["version"] = "v-tampered"
            with self.assertRaisesRegex(replay.ReplayRefusal, err):
                replay.replay_capture(t)

        # 3. Tamper lostEventAck.reconciledRef and lostGenBeforeCommit.key on cut 1
        t = deepcopy(primary)
        idx1 = _by_label(t["mainLineage"], "cut-1-lost-event-ack-and-lost-gen-before-commit")
        t["mainLineage"][idx1]["lostEventAck"]["reconciledRef"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(replay.ReplayRefusal, "lost-ack-proof-invalid"):
            replay.replay_capture(t)

        t = deepcopy(primary)
        t["mainLineage"][idx1]["lostGenBeforeCommit"]["key"] = primary["scope"]["prefix"] + "generations/" + "0" * 64 + ".json"
        with self.assertRaisesRegex(replay.ReplayRefusal, "lost-ack-proof-invalid"):
            replay.replay_capture(t)

        # 4. Tamper snap.headVersion mismatch vs replayedHeadVersion on older-head-replay-refused
        t = deepcopy(primary)
        idx_old = _by_label(t["mainLineage"], "older-head-replay-refused")
        t["mainLineage"][idx_old]["snapshot"]["headVersion"] = t["mainLineage"][_by_label(t["mainLineage"], "cut-0-normal")]["headRef"]["version"]
        with self.assertRaisesRegex(replay.ReplayRefusal, "older-head-proof-invalid"):
            replay.replay_capture(t)

        # 5. Tamper conflict-409-conditional reconciledRef sha256
        t = deepcopy(primary)
        idx_409 = _by_label(t["negativeProbes"], "conflict-409-conditional")
        t["negativeProbes"][idx_409]["reconciledRef"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(replay.ReplayRefusal, "probe-409-invalid"):
            replay.replay_capture(t)

        # 6. Tamper rogueKey on tampered-unexplained-extra-object so it is absent from snap.inventory
        t = deepcopy(primary)
        idx_rogue = _by_label(t["negativeProbes"], "tampered-unexplained-extra-object")
        t["negativeProbes"][idx_rogue]["rogueKey"] = primary["scope"]["prefix"] + "extra/not-present.json"
        with self.assertRaisesRegex(replay.ReplayRefusal, "probe-rogue-key-invalid"):
            replay.replay_capture(t)

        # A fresh-looking receipt must still match the independently observed version.
        for version in ("v-unobserved", comparison["negativeProbes"][idx_409]["reconciledRef"]["version"]):
            t = deepcopy(primary)
            t["negativeProbes"][idx_409]["reconciledRef"]["version"] = version
            with self.assertRaisesRegex(replay.ReplayRefusal, "probe-409-invalid"):
                replay.compare_captures(t, comparison)

        # A complete observation from the other fixture cannot stand in for this one.
        t = deepcopy(primary)
        t["negativeProbes"][idx_409]["snapshot"] = comparison["negativeProbes"][idx_409]["snapshot"]
        with self.assertRaisesRegex(replay.ReplayRefusal, "cross-run-swap"):
            replay.compare_captures(t, comparison)

        t = deepcopy(primary)
        t["mainLineage"][idx1]["lostEventAck"]["fault"] = None
        with self.assertRaisesRegex(replay.ReplayRefusal, "lost-ack-proof-invalid"):
            replay.replay_capture(t)

    def test_replay_rejects_exchanged_pagination_even_with_matching_counts(self) -> None:
        packet = replay.load_capture(handoff.LEDGER)
        other = replay.load_capture(handoff.COMPARISON)
        snap = packet["negativeProbes"][0]["snapshot"]
        snap["pages"] = other["negativeProbes"][0]["snapshot"]["pages"]
        with self.assertRaisesRegex(replay.ReplayRefusal, "pagination-boundary-mismatch"):
            replay.compare_captures(packet, other)

    def test_replay_distinguishes_wrong_version_from_wrong_digest(self) -> None:
        for target, source in ((5, 6), (6, 5)):
            with self.subTest(target=target):
                packet = replay.load_capture(handoff.LEDGER)
                probes = packet["negativeProbes"]
                for field in ("baselineSnapshot", "baselineDecision", "snapshot", "decision"):
                    probes[target][field] = probes[source][field]
                with self.assertRaisesRegex(replay.ReplayRefusal, "probe-(member-fault|wire-checksum)-invalid"):
                    replay.replay_capture(packet)

    def test_head_drop_stale_validator_and_preparation_are_required(self) -> None:
        primary = replay.load_capture(handoff.LEDGER)
        steps = {s["label"]: s for s in primary["mainLineage"]}
        stale = steps["stale-writer-and-token-reuse-refused"]
        for label, field, key, value, reason in (
            ("cut-1-restart-and-lost-head-ack-post-takeover", "lostHeadAck", "status", 200, "lost-head-drop-invalid"),
            ("cut-1-restart-and-lost-head-ack-post-takeover", "lostHeadAck", "fault", None, "lost-head-drop-invalid"),
            ("cut-1-restart-and-lost-head-ack-post-takeover", "lostHeadAck", "committedVersionId",
             "v-unobserved", "lost-head-drop-invalid"),
            ("stale-writer-and-token-reuse-refused", "staleCas", "status", 409, "stale-cas-invalid"),
            ("stale-writer-and-token-reuse-refused", "staleCas", "ifMatch",
             stale["staleCas"]["currentEtag"], "stale-cas-invalid"),
            ("cut-2-empty-state-restart-before-head-cas", "preparedPredecessor", "version",
             "v-unobserved", "restart-preparation-invalid"),
        ):
            with self.subTest(label=label, key=key):
                packet = deepcopy(primary)
                step = next(s for s in packet["mainLineage"] if s["label"] == label)
                step[field][key] = value
                with self.assertRaisesRegex(replay.ReplayRefusal, reason):
                    replay.replay_capture(packet)

        for substitute in ("prior", "published"):
            with self.subTest(substitute=substitute):
                packet = deepcopy(primary)
                restart = next(s for s in packet["mainLineage"] if s["label"] == "cut-2-empty-state-restart-before-head-cas")
                restart["preparedSnapshot"] = stale["snapshot"] if substitute == "prior" else restart["snapshot"]
                with self.assertRaises(replay.ReplayRefusal):
                    replay.replay_capture(packet)

    def test_successful_head_response_cannot_prove_lost_ack(self) -> None:
        consume = LocalVersionedS3Fixture._consume_fault
        packet = replay.load_capture(handoff.LEDGER)
        scope = packet["scope"]

        def acknowledge(fixture, method, relative_key, actions):
            rule = consume(fixture, method, relative_key, actions)
            if rule and relative_key == "head.json" and rule.action == "drop-after-commit":
                rule.after_commit_callback()
                return None  # Same takeover, ordinary 200 response.
            return rule

        with patch.object(LocalVersionedS3Fixture, "_consume_fault", acknowledge):
            with self.assertRaisesRegex(RuntimeError, "head-drop-unproven"):
                harness._run_main_lineage(
                    bucket=scope["bucket"], prefix=scope["prefix"],
                    source_scope=scope["sourceScope"], source_cuts=packet["sourceCuts"],
                )

    def test_replay_requires_original_fault_inputs(self) -> None:
        primary = replay.load_capture(handoff.LEDGER)
        probes = primary["negativeProbes"]
        for index, field, key, value, error in (
            (0, "mismatchRequest", "checksumSha256", probes[0]["matchingRequest"]["checksumSha256"], "409"),
            (0, "matchingRequest", "key", probes[0]["prefix"] + "head.json", "409"),
            (1, "natural200Receipt", "versionId", probes[1]["deleteMarkerVersionId"], "delete-marker"),
            (3, "receipts", 1, dict(probes[3]["receipts"][1], versionId=""), "version-id"),
            (4, "page", "nextKeyMarker", "unexpected", "truncation"),
            (4, "decision", "head", None, "truncation"),
            (6, "corruptGet", "bodySha256", probes[6]["corruptGet"]["checksumSha256"], "wire-checksum"),
        ):
            with self.subTest(field=field, key=key):
                packet = deepcopy(primary)
                packet["negativeProbes"][index][field][key] = value
                with self.assertRaisesRegex(replay.ReplayRefusal, f"probe-{error}-invalid"):
                    replay.replay_capture(packet)

    def test_marker_identity_and_post_create_body_are_bound(self) -> None:
        for change in ("marker", "body"):
            with self.subTest(change=change):
                packet = replay.load_capture(handoff.LEDGER)
                probe = packet["negativeProbes"][1]
                if change == "marker":
                    probe["inventoryAfterInjected412"][0]["version"] = "v-unobserved"
                else:
                    snap = probe["snapshot"]
                    version = probe["natural200Receipt"]["versionId"]
                    index = next(i for i, e in enumerate(snap["inventory"]) if e["version"] == version)
                    snap["exact"][index] = "{}"
                with self.assertRaisesRegex(replay.ReplayRefusal, "probe-delete-marker-invalid"):
                    replay.replay_capture(packet)

    def test_rejects_consistent_substitution_of_genesis_for_lost_head(self) -> None:
        packet = replay.load_capture(handoff.LEDGER)
        steps = {step["label"]: step for step in packet["mainLineage"]}
        genesis = steps["genesis"]["decision"]["head"]
        steps["cut-1-restart-and-lost-head-ack-post-takeover"]["reconciledCut1HeadRef"] = genesis
        older = steps["older-head-replay-refused"]
        older["snapshot"]["headVersion"] = older["replayedHeadVersion"] = genesis["version"]
        with self.assertRaisesRegex(replay.ReplayRefusal, "post-takeover-ancestry-missing"):
            replay.replay_capture(packet)

    def test_handoff_report_and_in_memory_story_430_partition_and_holds(self) -> None:
        report_digest = _retained_digest()
        doc = handoff.verify(report_digest)
        self.assertEqual(doc["schema"], "hexalith.story-433.fixture-handoff.v1")
        self.assertEqual(doc["ownerReview"], "pending")
        self.assertEqual(doc["status"], "WITHHELD_INCOMPLETE_EVIDENCE")
        self.assertEqual(doc["unresolvedCount"], 12)
        self.assertEqual(doc["pinnedInputsVerified"], 14)
        self.assertTrue(doc["providerIdentitySinkBound"])
        self.assertFalse(doc["runReady"])
        self.assertIsNone(doc["ratifiedMaximumMs"])
        self.assertIsNone(doc["frozenManifestSha256"])
        self.assertTrue(doc["detachedAuthorizationUnset"])
        self.assertTrue(doc["story414HoldsIntact"])

        # Exact row 6 & 7 covers vs open custody partition
        self.assertEqual(
            doc["remainingRowGaps"]["checkpoint-lineage-unproven"],
            ["missing-offline-owner-evidence", "owner-proof-missing:checkpointStoreId"],
        )
        self.assertEqual(
            doc["remainingRowGaps"]["durable-inventory-unproven"],
            sorted(["missing-offline-owner-evidence"] + [f"owner-proof-missing:{f}" for f in handoff.OPEN_CUSTODY_BINDINGS]),
        )
        self.assertEqual(len(doc["openCustodyBindings"]), 9)
        self.assertEqual(
            len(doc["rows"]["6"]["coveredClaims"]) + len(doc["rows"]["7"]["coveredClaims"]),
            11,
        )
        self.assertEqual(
            len(doc["rows"]["6"]["coveredAdapterFields"]) + len(doc["rows"]["7"]["coveredAdapterFields"]),
            4,
        )

        # Wrong report digest refused
        with self.assertRaisesRegex(replay.ReplayRefusal, "report-digest-mismatch"):
            handoff.verify("sha256:" + "f" * 64)

        # Story 4.14 hold drift refused
        bad_result = {
            "unresolvedCount": 12,
            "runReady": False,
            "pinnedInputsVerified": 14,
            "status": "WITHHELD_INCOMPLETE_EVIDENCE",
            "story414HoldsIntact": False,
            "detachedAuthorizationUnset": True,
            "ratifiedMaximumMs": None,
            "frozenManifestSha256": None,
            "monitorAppointment": {"status": "PENDING_ADMINISTRATOR_APPOINTMENT", "appointed": False},
            "placementReconciliation": {"verified": False, "status": "UNRESOLVED_PLACEMENT_PENDING"},
            "blockers": [],
        }
        with self.assertRaisesRegex(replay.ReplayRefusal, "preflight-hold-invariant"):
            handoff._check_withheld(bad_result, 14, sink_bound=True)


    def test_fresh_harness_capture_replays_and_leaves_zero_surviving_resources(self) -> None:
        fresh = harness.run_capture(
            run_id="offline",
            attempt_id="s433-fresh-test",
            bucket="hx433-fresh-bucket",
            epoch="epoch-fresh-01",
            baseline="baseline-fresh-01",
        )
        replayed = replay.replay_capture(fresh)
        self.assertEqual(replayed["scope"]["attemptId"], "s433-fresh-test")
        self.assertEqual(fresh["teardown"]["survivingSockets"], 0)
        self.assertEqual(fresh["teardown"]["survivingFiles"], 0)
        self.assertTrue(fresh["teardown"]["allClosed"])
        self.assertTrue(fresh["teardown"]["allTempScoped"])
        primary = replay.load_capture(handoff.LEDGER)
        compared = replay.compare_captures(primary, fresh)
        self.assertTrue(compared["decisionsMatch"])


class TestHandoffPublication(unittest.TestCase):
    def setUp(self) -> None:
        # Keep the actual checkout and its evidence untouched, including on hard exits.
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.pin = _retained_digest()
        manifest = json.loads(handoff.DRAFT_MANIFEST.read_bytes())
        for path in [handoff.DRAFT_MANIFEST, handoff.VERIFY_PREFLIGHT_PATH,
                     *(handoff.REPO / name for name in manifest["pinnedInputs"])]:
            copy = root / path.relative_to(handoff.REPO)
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, copy)
        sink = root / HERE.relative_to(handoff.REPO)
        shutil.copytree(HERE, sink, ignore=shutil.ignore_patterns("__pycache__", ".handoff-*"))
        paths = {
            name: root / path.relative_to(handoff.REPO)
            for name, path in vars(handoff).items() if name.isupper() and isinstance(path, Path)
        }
        self.enterContext(patch.multiple(handoff, **paths))

    def test_draft_repinning_does_not_change_the_reviewed_baseline(self) -> None:
        draft = handoff.DRAFT_MANIFEST.read_bytes()
        pins = json.loads(draft)["pinnedInputs"]
        name = next(k for k in pins if k.endswith("/verify_synthetic_evidence.py"))
        path = handoff.REPO / name
        path.write_bytes(path.read_bytes() + b"\n")
        changed = replay.digest(path.read_bytes())
        handoff.DRAFT_MANIFEST.write_bytes(draft.replace(pins[name].encode(), changed.encode()))
        with self.assertRaisesRegex(replay.ReplayRefusal, "historical-pins-drift"):
            handoff.verify(self.pin)

    def test_swapped_regenerated_bundle_fails_retained_pin(self) -> None:
        primary, comparison = handoff.LEDGER.read_bytes(), handoff.COMPARISON.read_bytes()
        handoff.LEDGER.write_bytes(comparison)
        handoff.COMPARISON.write_bytes(primary)
        new_pin = handoff.publish()
        self.assertNotEqual(new_pin, self.pin)
        with self.assertRaisesRegex(replay.ReplayRefusal, "report-digest-mismatch"):
            handoff.verify(self.pin)

    def test_unknown_scope_fields_cannot_enter_either_report_capture(self) -> None:
        for path in (handoff.LEDGER, handoff.COMPARISON):
            original = path.read_bytes()
            capture = json.loads(original)
            capture["scope"]["unreviewed"] = "synthetic-extra-field"
            path.write_bytes(handoff.render(capture))
            with self.assertRaisesRegex(replay.ReplayRefusal, "scope-invalid"):
                handoff.publish()
            path.write_bytes(original)

    def test_changed_index_with_correct_report_pin_is_refused(self) -> None:
        index = json.loads(handoff.INDEX.read_bytes())
        index["ownerReview"] = "approved"
        handoff.INDEX.write_bytes(handoff.render(index))
        with self.assertRaisesRegex(replay.ReplayRefusal, "preflight-index-drift"):
            handoff.verify(self.pin)

    def test_lock_and_rollback_after_first_replacement(self) -> None:
        handoff.REPORT.write_bytes(b"old report")
        handoff.INDEX.write_bytes(b"old index")

        def fail_between_writes(*args):
            self.assertEqual(replay.digest(handoff.REPORT.read_bytes()), self.pin)
            fd = os.open(handoff.EVIDENCE, os.O_DIRECTORY)
            try:
                with self.assertRaises(BlockingIOError):
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            finally:
                os.close(fd)
            raise RuntimeError("interrupted")

        with patch.object(handoff, "build_handoff", side_effect=fail_between_writes):
            with self.assertRaisesRegex(RuntimeError, "interrupted"):
                handoff.publish()
        self.assertEqual(handoff.REPORT.read_bytes(), b"old report")
        self.assertEqual(handoff.INDEX.read_bytes(), b"old index")

    def test_failed_index_restore_preserves_both_backups_for_retry(self) -> None:
        before = handoff.REPORT.read_bytes(), handoff.INDEX.read_bytes()
        handoff.README.write_bytes(handoff.README.read_bytes() + b"\n")
        replace = handoff._replace

        def fail_index_restore(path, data, fd):
            if path == handoff.INDEX and data == before[1]:
                raise OSError("index-restore-failed")
            replace(path, data, fd)

        with patch.object(handoff, "_verify_locked", side_effect=RuntimeError("failed")), \
                patch.object(handoff, "_replace", side_effect=fail_index_restore):
            with self.assertRaisesRegex(ExceptionGroup, "handoff-restore-failed"):
                handoff.publish()
        self.assertEqual(handoff.REPORT.read_bytes(), before[0])
        self.assertNotEqual(handoff.INDEX.read_bytes(), before[1])
        handoff.README.write_bytes(handoff.README.read_bytes()[:-1])
        handoff.verify(self.pin)
        self.assertEqual((handoff.REPORT.read_bytes(), handoff.INDEX.read_bytes()), before)

    def test_next_verification_recovers_after_hard_exit(self) -> None:
        original = handoff.README.read_bytes()
        handoff.README.write_bytes(original + b"\n")
        result = subprocess.run(
            [sys.executable, "-B", "-c",
             "import handoff, os; handoff.build_handoff = lambda *_: os._exit(73); handoff.publish()"],
            cwd=handoff.ROOT, timeout=30, check=False,
        )
        self.assertEqual(result.returncode, 73)
        self.assertNotEqual(replay.digest(handoff.REPORT.read_bytes()), self.pin)
        handoff.README.write_bytes(original)
        handoff.verify(self.pin)
        self.assertEqual(replay.digest(handoff.REPORT.read_bytes()), self.pin)
        self.assertFalse(list(handoff.EVIDENCE.glob(".handoff-*")))


if __name__ == "__main__":
    unittest.main()
