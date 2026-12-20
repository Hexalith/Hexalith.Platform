"""Comprehensive offline unittest suite for Story 4.33 (AC1–AC6, zero skips)."""

from __future__ import annotations

from copy import deepcopy
import http.client
import importlib.util
import json
from pathlib import Path
import re
import select
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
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


class _FixtureTestBase(unittest.TestCase):
    def setUp(self) -> None:
        self.workspace = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="hx433-test-")))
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

    def _close_fixture(self):
        self.fixture.close()
        self.assertTrue(self.fixture.closed)
        self.assertTrue(self.fixture.sockets_closed)
        self.assertFalse(self.fixture.db_path.exists())

    def _raw_http(
        self,
        method: str,
        path: str,
        *,
        role: str | None,
        body: bytes = b"",
        headers: dict[str, str] | None = None,
    ) -> tuple[int, bytes]:
        status, _, raw = self._raw_http_full(method, path, role=role, body=body, headers=headers)
        return status, raw

    def _raw_http_full(
        self,
        method: str,
        path: str,
        *,
        role: str | None,
        body: bytes = b"",
        headers: dict[str, str] | None = None,
        include_content_length: bool | None = None,
    ) -> tuple[int, dict[str, str], bytes]:
        req_headers: dict[str, str] = {}
        if include_content_length is True or (include_content_length is None and (body or method in ("PUT", "POST"))):
            req_headers["Content-Length"] = str(len(body))
        if role is not None:
            req_headers["Authorization"] = f"{AUTH_SCHEME} role={role},token={self.fixture.token_for(role)}"
        if headers:
            req_headers.update(headers)
        conn = http.client.HTTPConnection(self.fixture.host, self.fixture.port, timeout=5.0)
        try:
            conn.request(method, path, body=body if body else None, headers=req_headers)
            resp = conn.getresponse()
            raw = resp.read()
            resp_headers = {k.lower(): v for k, v in resp.getheaders()}
            return resp.status, resp_headers, raw
        finally:
            conn.close()


class TestFixtureLifecycle(_FixtureTestBase):
    def test_workspace_reuse_preserves_existing_database(self):
        self.publisher.initialize()
        previous = self.fixture.db_path.read_bytes()
        with self.assertRaises(FileExistsError):
            LocalVersionedS3Fixture(bucket=self.bucket, prefix=self.prefix, workspace=self.workspace)
        self.assertEqual(self.fixture.db_path.read_bytes(), previous)
        self.assertEqual(len(self.publisher.history()), 1)

    def test_failed_setup_releases_fixture_and_workspace(self):
        case = self.__class__("test_workspace_reuse_preserves_existing_database")
        with patch.object(harness, "_make_clients", side_effect=RuntimeError("setup-failed")):
            result = case.run()
        self.assertEqual(len(result.errors), 1)
        self.assertIn("setup-failed", result.errors[0][1])
        self.assertTrue(case.fixture.sockets_closed)
        self.assertTrue(case.fixture.closed)
        self.assertFalse(case.workspace.exists())

    def test_close_unblocks_and_joins_incomplete_put(self):
        started = threading.Event()
        handler_threads = []
        handle = self.fixture._handle_put

        def track(handler):
            handler_threads.append(threading.current_thread())
            started.set()
            handle(handler)

        with patch.object(self.fixture, "_handle_put", track), socket.create_connection(
            (self.fixture.host, self.fixture.port), timeout=5
        ) as sock:
            sock.sendall((
                f"PUT /{self.bucket}/{self.prefix}events/block.json HTTP/1.1\r\n"
                f"Authorization: {AUTH_SCHEME} role=object-writer,token={self.fixture.token_for('object-writer')}\r\n"
                "If-None-Match: *\r\nContent-Length: 100\r\n\r\n{}"
            ).encode())
            self.assertTrue(started.wait(5))
            with patch.object(socket, "create_connection", side_effect=AssertionError("released-port-probe")):
                harness._assert_teardown(self.fixture, self.workspace)
            self.assertFalse(handler_threads[0].is_alive())
            self.assertEqual(sock.recv(1), b"")
            self.assertFalse(self.fixture.db_path.exists())

    def test_unexpected_denied_writes_abort_capture(self):
        with self.assertRaisesRegex(RuntimeError, "unexpected-write-denial"):
            harness._writes([{"method": "PUT", "status": 403}])

        request = harness._raw_http_request
        def doubled(*args, **kwargs):
            if args[1] == "PUT":
                request(*args, **kwargs)
            return request(*args, **kwargs)

        with patch.object(harness, "_raw_http_request", doubled):
            with self.assertRaisesRegex(RuntimeError, "role-probe-mismatch"):
                harness.run_capture(run_id="offline", attempt_id="duplicate", bucket=self.bucket,
                                    epoch="e", baseline="b")


class TestAC1IsolationAndRoles(_FixtureTestBase):
    def test_foreign_targets_and_role_violations_open_zero_sockets_pre_contact(self) -> None:
        sockets_opened = 0

        def spy(*args, **kwargs):
            nonlocal sockets_opened
            sockets_opened += 1
            self.fail("unexpected-connection-attempt")

        with patch.object(socket, "create_connection", side_effect=spy):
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

        self.assertEqual(sockets_opened, 0)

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

        cases = [
            ("GET", f"/{self.bucket}/{self.prefix}head.json", None, b"", {}),
            ("GET", f"/{self.bucket}/hx419/other/attempt/head.json", "read-only-observer", b"", {}),
            ("GET", f"/foreign-bucket/{self.prefix}head.json", "read-only-observer", b"", {}),
            ("GET", f"/{self.bucket}?versions&prefix=hx419/other/", "read-only-observer", b"", {}),
            ("PUT", f"/{self.bucket}/{self.prefix}head.json", "object-writer", body, valid_headers),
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
        missing = dict(base)
        del missing["x-amz-checksum-sha256"]
        status, response = self._raw_http("PUT", f"/{self.bucket}/{self.prefix}events/h0.json",
                                          role="object-writer", body=body, headers=missing)
        self.assertEqual(status, 400)
        self.assertIn(b"<Code>BadDigest</Code>", response)
        self.assertEqual(self.ro_client.inventory(), [])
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
    def test_conflict_readback_with_wrong_success_receipt(self):
        key = event_object(self.prefix, "existing")
        self.writer.put_immutable(key, b"{}")
        before = self.writer.inventory()
        request = self.writer._request

        def wrong_receipt(method, path, **kwargs):
            status, headers, body = request(method, path, **kwargs)
            if method == "GET" and "versionId=" in path:
                self.assertEqual((status, body), (200, b"{}"))
                headers["x-amz-version-id"] = "unrelated-version"
            return status, headers, body

        self.fixture.clear_wire_log()
        with patch.object(self.writer, "_request", wrong_receipt):
            with self.assertRaisesRegex(Refused, "^exact-version-mismatch$"):
                create_immutable(self.writer, self.writer, key, b"{}")
        self.assertEqual([e["status"] for e in self.fixture.wire_log() if e["method"] == "PUT"], [412])
        self.assertEqual(self.writer.inventory(), before)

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
        fence_1, _ = self.publisher.takeover("writer-1", cut_provider=self.cut_fn)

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
            takeover_done["result"] = pub2.takeover("writer-2", cut_provider=self.cut_fn)

        self.fixture.clear_wire_log()
        self.fixture.arm_fault(
            FaultRule(action="drop-after-commit", method="PUT", relative_key="head.json", after_commit_callback=do_takeover)
        )
        committed_head_ref = self.publisher.publish(fence_1, pred, gen0_ref, cut_provider=self.cut_fn)
        self.assertEqual(harness._count_puts(self.fixture.wire_log(), key=self.prefix + "head.json"), 2)
        self.assertIn("result", takeover_done)
        chain = self.publisher.history()
        self.assertEqual(len(chain), 4)
        committed, publication = chain[-2]
        _, takeover = chain[-1]
        self.assertEqual(takeover["fence"], {"epoch": 2, "owner": "writer-2"})
        self.assertEqual(takeover["previousHead"], committed_head_ref)
        self.assertEqual(committed.reference(), committed_head_ref)
        self.assertEqual(publication["generation"], gen0_ref)
        self.assertEqual(publication["fence"], fence_1)
        self.assertEqual(publication["previousHead"], chain[-3][0].reference())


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
            takeover_done["result"] = pub2.takeover("writer-1", cut_provider=self.cut_fn)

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
            self.publisher.takeover("writer-1", cut_provider=self.cut_fn)

        # Genesis succeeds once; reinit refused with history intact
        genesis_ref = self.publisher.initialize()
        with self.assertRaisesRegex(Refused, "cannot-reinitialize-existing-head"):
            self.publisher.initialize()
        self.assertEqual(len(self.publisher.history()), 1)
        self.assertEqual(self.publisher.history()[0][0].reference(), genesis_ref)

        # Takeover advances epoch via If-Match; reused token refused
        fence_1, _ = self.publisher.takeover("writer-1", cut_provider=self.cut_fn)
        self.assertEqual(fence_1, {"epoch": 1, "owner": "writer-1"})
        with self.assertRaisesRegex(Refused, "writer-token-reused"):
            self.publisher.takeover("writer-1", cut_provider=self.cut_fn)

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
        fence_2, _ = pub_c.takeover("writer-2", cut_provider=self.cut_fn)
        self.assertEqual(fence_2, {"epoch": 2, "owner": "writer-2"})
        with self.assertRaisesRegex(Refused, "stale-writer"):
            exp_c.publish_next()

        # Replaying older valid head (head0_ref or head1_ref) refuses regression & holds frontier at 2
        _, dec_regressed = self.observer.observe(self.cuts, override_head_version=head0_ref["version"])
        self.assertEqual(dec_regressed["status"], "refused")
        self.assertEqual(dec_regressed["reason"], "accepted-head-regressed")
        self.assertEqual(dec_regressed["horizon"], 2)
        self.assertEqual(self.observer.state["horizon"], 2)
        self.assertNotEqual(head0_ref["version"], head2_ref["version"])
        self.assertNotEqual(head1_ref["version"], head2_ref["version"])


class TestAC5WrongVersionsAndExtras(_FixtureTestBase):
    def _seed_cut0(self):
        self.publisher.initialize()
        fence, _ = self.publisher.takeover("writer-1", cut_provider=self.cut_fn)
        exporter = S3Exporter(self.cut_fn, self.writer, self.publisher, fence, max_keys=2)
        gen0_ref, head0_ref, _ = exporter.publish_next()
        _, dec0 = self.observer.observe(self.cuts)
        self.assertEqual((dec0["status"], dec0["horizon"]), ("proven", 0))
        return fence, exporter, gen0_ref, head0_ref

    def _assert_transitions_refused(self, fence, pred, gen, reason, provider=None):
        provider = provider or self.cut_fn
        before = self.publisher.history()
        self.fixture.clear_wire_log()
        with self.assertRaisesRegex(Refused, reason):
            self.publisher.publish(fence, pred, gen, cut_provider=provider)
        with self.assertRaisesRegex(Refused, reason):
            self.publisher.takeover("next", cut_provider=provider)
        self.assertEqual(harness._count_puts(self.fixture.wire_log()), 0)
        self.assertEqual(self.publisher.history(), before)

    def test_stray_marker_prevents_advance_with_intact_references(self):
        fence, exporter, _, _ = self._seed_cut0()
        pred, gen, _ = exporter.prepare_next()
        self.fixture.inject_delete_marker(self.prefix + "elsewhere.json")
        self._assert_transitions_refused(fence, pred, gen, "delete-marker-conflict")
        _, dec = self.observer.observe(self.cuts)
        self.assertEqual((dec["status"], dec["reason"], dec["horizon"]),
                         ("refused", "unexplained-object-version", 0))

    def test_partial_events_and_prior_writer_preparations_survive_takeover(self):
        self._seed_cut0()
        key = min(self.cuts[1]["records"].keys() - self.cuts[0]["records"].keys())
        self.writer.put_immutable(event_object(self.prefix, key), encode(self.cuts[1]["records"][key]))
        fence, _ = self.publisher.takeover("second", cut_provider=self.cut_fn)
        S3Exporter(self.cut_fn, self.writer, self.publisher, fence).prepare_next()
        fence, _ = self.publisher.takeover("third", cut_provider=self.cut_fn)
        S3Exporter(self.cut_fn, self.writer, self.publisher, fence).publish_next()
        _, decision = self.observer.observe(self.cuts)
        self.assertEqual((decision["status"], decision["horizon"]), ("proven", 1))

    def test_both_transitions_require_all_listed_references(self):
        fence, exporter, _, head = self._seed_cut0()
        pred, gen, _ = exporter.prepare_next()
        inventory = self.head_client.inventory
        member = next(iter(adapter.read_generation(self.writer, self.prefix, pred)["members"].values()))
        for ref in (head, pred, member):
            def incomplete(**kwargs):
                rows = inventory(**kwargs)
                return rows if kwargs.get("for_key") else [r for r in rows if r["version"] != ref["version"]]
            with self.subTest(key=ref["key"]), patch.object(self.head_client, "inventory", incomplete):
                self._assert_transitions_refused(fence, pred, gen, "exact-version-mismatch")
        # A proposed generation is required even if its key-specific GET succeeds.
        ref = gen
        with patch.object(self.head_client, "inventory", incomplete):
            with self.assertRaisesRegex(Refused, "exact-version-mismatch"):
                self.publisher.publish(fence, pred, gen, cut_provider=self.cut_fn)

    def test_older_seal_drift_prevents_both_transitions(self):
        fence, exporter, _, _ = self._seed_cut0()
        exporter.publish_next()
        pred, gen, _ = exporter.prepare_next()
        altered = deepcopy(self.cuts)
        altered[0]["cut"]["ranges"]["admin"]["count"] = True
        self._assert_transitions_refused(fence, pred, gen, "checkpoint-cut-mismatch",
                                         harness._cut_provider(altered))
        _, dec = self.observer.observe(altered)
        self.assertEqual((dec["reason"], dec["horizon"]), ("checkpoint-cut-mismatch", 0))

    def test_bad_accepted_event_cannot_be_hidden_by_clean_successor(self):
        fence, exporter, _, _ = self._seed_cut0()
        pred, gen, _ = exporter.prepare_next()
        prepared = adapter.read_generation(self.writer, self.prefix, gen)
        member = next(iter(prepared["members"].values()))
        member["version"] = "missing"
        raw = encode(prepared)
        bad = self.writer.put_immutable(generation_object(self.prefix, raw), raw).reference()
        previous, head = self.publisher.history()[-1]
        forged = dict(head, revision=head["revision"] + 1, generation=bad, previousHead=previous.reference())
        anchor = self.head_client.put_head_cas(encode(forged), if_match=previous.etag)
        members = {k: create_immutable(self.writer, self.writer, event_object(self.prefix, k), encode(v))
                   for k, v in self.cuts[2]["records"].items()}
        successor = encode(dict(prepared, preparedAt=anchor.reference(), predecessor=bad,
                                cut=self.cuts[2]["cut"], members=members))
        candidate = self.writer.put_immutable(generation_object(self.prefix, successor), successor).reference()
        self._assert_transitions_refused(fence, bad, candidate, "exact-version-mismatch")
        _, decision = self.observer.observe(self.cuts)
        self.assertEqual((decision["reason"], decision["horizon"]), ("exact-version-mismatch", 0))

    def test_history_budget_checked_before_either_cas(self):
        self._seed_cut0()
        fence, _ = self.publisher.takeover("second", cut_provider=self.cut_fn)
        pred, gen, _ = S3Exporter(self.cut_fn, self.writer, self.publisher, fence).prepare_next()
        with patch.object(adapter, "MAX_RECORDS", 1):
            self._assert_transitions_refused(fence, pred, gen, "head-history-budget-exhausted")

    def test_deep_head_refuses_without_advancing_observer(self):
        self._seed_cut0()
        self.fixture.inject_raw_version(self.prefix + "head.json", b"[" * 2000 + b"0" + b"]" * 2000)
        with self.assertRaisesRegex(Refused, "checkpoint-invalid"):
            self.publisher.history()
        _, decision = self.observer.observe(self.cuts)
        self.assertEqual((decision["reason"], decision["horizon"]), ("checkpoint-invalid", 0))

    def _bad_generation(self, mutate, reason):
        self.publisher.initialize()
        fence, _ = self.publisher.takeover("first", cut_provider=self.cut_fn)
        pred, gen, _ = S3Exporter(self.cut_fn, self.writer, self.publisher, fence).prepare_next()
        prepared = adapter.read_generation(self.writer, self.prefix, gen)
        mutate(prepared)
        body = encode(prepared)
        bad = self.writer.put_immutable(generation_object(self.prefix, body), body).reference()
        with self.assertRaisesRegex(Refused, reason):
            self.publisher.publish(fence, pred, bad, cut_provider=self.cut_fn)
        self._assert_transitions_refused(fence, pred, gen, "unexplained-generation")
        _, decision = self.observer.observe(self.cuts)
        self.assertEqual((decision["reason"], decision["horizon"]), ("unexplained-generation", -1))

    def test_boolean_generation_epoch_is_not_integer_one(self):
        self._bad_generation(lambda g: g["fence"].update(epoch=True), "generation-lineage-invalid")

    def test_boolean_generation_count_is_not_integer_one(self):
        self._bad_generation(lambda g: g["cut"]["ranges"]["admin"].update(count=True), "checkpoint-cut-mismatch")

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
        self._assert_transitions_refused(fence, pred, gen1_ref, "unexplained-object-version")
        _, dec = self.observer.observe(self.cuts)
        self.assertEqual((dec["status"], dec["reason"], dec["horizon"]), ("refused", "unexplained-object-version", 0))

    def test_head_delete_marker_holds_frontier(self) -> None:
        fence, exporter, _, _ = self._seed_cut0()
        pred, gen1_ref, _ = exporter.prepare_next()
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
            self.publisher.takeover(f"concurrent-writer-{counter[0]}", cut_provider=self.cut_fn)
            return res

        with patch.object(self.ro_client, "inventory_pages", side_effect=racing_inventory_pages):
            with self.assertRaisesRegex(Refused, "observation-overlapped-change"):
                self.observer.collect()
        with patch.object(self.ro_client, "inventory_pages", side_effect=racing_inventory_pages):
            _, dec = self.observer.observe(self.cuts)
            self.assertEqual((dec["status"], dec["reason"], dec["horizon"]), ("refused", "observation-overlapped-change", 0))


REVIEWED_REPORT = "sha256:9421e49cc68ed5b4470833ed71c7f5cce4c9e6f5a6f76d10db3f37348718956b"


def _plan_digest() -> str:
    plan = handoff.REPO / (
        "_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/"
        "tickets/story-prove-the-s3-sink-and-checkpoint-lineage-adapter-offline-plan.md"
    )
    pin, = re.findall(r"`infrastructure/identity-event-sink/evidence/report\.json`: `(sha256:[0-9a-f]{64})`",
                      plan.read_text(encoding="utf-8"))
    return pin


class TestAC6ReplayAndStory430Handoff(unittest.TestCase):
    def test_strict_json_rejects_duplicate_keys_non_finite_floats_and_deep_nesting(self) -> None:
        with self.assertRaisesRegex(replay.ReplayRefusal, "duplicate-json-key"):
            replay.parse_strict_json(b'{"a":1,"a":2}')
        with self.assertRaisesRegex(replay.ReplayRefusal, "non-finite-float"):
            replay.parse_strict_json(b'{"a":NaN}')
        with self.assertRaisesRegex(replay.ReplayRefusal, "non-finite-float"):
            replay.parse_strict_json(b'{"a":Infinity}')
        deep = b'{"a":' * 127 + b"0" + b"}" * 127
        self.assertEqual(replay.parse_strict_json(deep), json.loads(deep))
        with self.assertRaisesRegex(replay.ReplayRefusal, "nesting-limit-exceeded"):
            replay.parse_strict_json(b'{"a":' + deep + b"}")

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

    def test_replay_verifies_every_proof_field_and_negative_probe_version_disjointness(self) -> None:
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

        # A made-up conflict receipt is now rejected during individual replay.
        t_comp = deepcopy(comparison)
        t_comp["negativeProbes"][idx_409]["reconciledRef"]["version"] = primary["negativeProbes"][idx_409]["reconciledRef"]["version"]
        with self.assertRaisesRegex(replay.ReplayRefusal, "probe-409-invalid"):
            replay.compare_captures(primary, t_comp)

        # Use a version with no generation references to test cross-run disjointness independently.
        idx = _by_label(primary["negativeProbes"], "empty-and-null-version-id")
        shared = primary["negativeProbes"][idx]["snapshot"]["inventory"][0]["version"]
        t_comp = deepcopy(comparison)
        snap = t_comp["negativeProbes"][idx]["snapshot"]
        snap["inventory"][0]["version"] = shared
        snap["readbacks"][0].update(requestedVersionId=shared, versionId=shared)
        replay.replay_capture(t_comp)
        with self.assertRaisesRegex(replay.ReplayRefusal, "reused-capture"):
            replay.compare_captures(primary, t_comp)

    def test_v3_rejects_altered_capture_fields_and_wire_evidence(self) -> None:
        primary = replay.load_capture(handoff.LEDGER)
        other = replay.load_capture(handoff.COMPARISON)
        self.assertEqual(primary["schema"], "hexalith.identity-sink.capture.v3")
        self.assertEqual(primary["teardown"]["fixtureCount"], 12)
        self.assertEqual(len(primary["negativeProbes"]), 11)
        # Each mutation has to fail independently, before the report digest is checked.
        cases = {
            "v1": lambda c, m, n: c.update(schema="hexalith.identity-sink.capture.v1"),
            "v2": lambda c, m, n: c.update(schema="hexalith.identity-sink.capture.v2"),
            "missing producer": lambda c, m, n: c.pop("producer"),
            "harness": lambda c, m, n: c["producer"].update(harnessSha256="sha256:" + "0" * 64),
            "fixture": lambda c, m, n: c["producer"].update(fixtureSha256="sha256:" + "0" * 64),
            "adapter": lambda c, m, n: c["adapter"].update(sha256="sha256:" + "0" * 64),
            "bucket": lambda c, m, n: c["scope"].update(bucket="invented"),
            "boolean retries": lambda c, m, n: c["protocol"].update(sdkWriteRetries=False),
            "numeric flag": lambda c, m, n: c["teardown"].update(allClosed=1),
            "float count": lambda c, m, n: m[1]["putProof"].update(putCount=1.0),
            "missing kind": lambda c, m, n: m[2].pop("kind"),
            "extra field": lambda c, m, n: m[3].update(unexpected=True),
            "source range": lambda c, m, n: c["sourceCuts"][0]["cut"]["ranges"]["admin"].update(count=999),
            "foreign pages": lambda c, m, n: m[5]["snapshot"].update(pages=other["mainLineage"][5]["snapshot"]["pages"]),
            "first marker": lambda c, m, n: m[5]["snapshot"]["pages"][0].update(keyMarker="skipped"),
            "last marker": lambda c, m, n: m[5]["snapshot"]["pages"][-1].update(nextVersionIdMarker="more"),
            "latest": lambda c, m, n: m[1]["snapshot"]["inventory"][0].pop("isLatest"),
            "etag drift": lambda c, m, n: m[2]["snapshot"]["inventory"][0].update(etag="changed"),
            "rollback body": lambda c, m, n: m[-1]["snapshot"]["exact"].__setitem__(0, "{}"),
            "embedded depth": lambda c, m, n: m[1]["snapshot"].update(exact=["[" * 1500 + "]" * 1500]),
            "missing GET": lambda c, m, n: m[5]["snapshot"]["readbacks"].pop(),
            "foreign GET": lambda c, m, n: m[5]["snapshot"]["writes"][0]["read"].update(requestedVersionId="other"),
            "missing head": lambda c, m, n: m[0]["headReadStatuses"].pop(),
            "conditional create": lambda c, m, n: m[5]["snapshot"]["writes"][0].update(ifNoneMatch=None),
            "checksum": lambda c, m, n: m[10]["snapshot"]["writes"][0].update(checksumSha256="wrong"),
            "head CAS": lambda c, m, n: m[11]["snapshot"]["writes"][-1].update(ifMatch="wrong"),
            "stale fence": lambda c, m, n: m[8]["submittedFence"].update(epoch=2),
            "prepared generation": lambda c, m, n: m[9]["preparedGenerationRef"].update(version="other"),
            "lost event": lambda c, m, n: m[6]["snapshot"]["writes"][0].update(fault=None),
            "lost generation": lambda c, m, n: m[6]["snapshot"]["writes"][-1].update(listed=1),
            "lost head": lambda c, m, n: m[7]["snapshot"]["writes"][-1]["historyReads"].pop(),
            "409": lambda c, m, n: n[0]["reconciledRef"].update(version="never-issued"),
            "marker head": lambda c, m, n: n[1]["snapshot"].update(headVersion="invented"),
            "marker publication": lambda c, m, n: n[1].pop("publisherRefusal"),
            "absent preparation": lambda c, m, n: n[2].update(snapshot=n[2]["baselineSnapshot"]),
            "valid receipt": lambda c, m, n: n[3]["snapshot"]["writes"][1].update(versionId="valid"),
            "complete page": lambda c, m, n: n[4]["page"].update(isTruncated=False),
            "attempt": lambda c, m, n: n[5]["attempted"]["generation"].update(version="wrong"),
            "readback": lambda c, m, n: n[6]["corruptRead"].update(fault=None),
            "rogue key": lambda c, m, n: n[8].update(rogueKey=n[8]["baselineSnapshot"]["inventory"][0]["key"]),
            "extra PUT": lambda c, m, n: n[9]["snapshot"]["writes"].append(n[9]["snapshot"]["writes"][0]),
            "generation receipt": lambda c, m, n: n[10]["reconciledRef"].update(version="other"),
        }
        for name, mutate in cases.items():
            with self.subTest(name=name):
                packet = deepcopy(primary)
                mutate(packet, packet["mainLineage"], packet["negativeProbes"])
                with self.assertRaises(replay.ReplayRefusal):
                    replay.replay_capture(packet)

    def test_v3_rejects_coordinated_substitutions(self) -> None:
        primary = replay.load_capture(handoff.LEDGER)
        packet = deepcopy(primary)
        steps = packet["mainLineage"]
        genesis = steps[1]["decision"]["head"]
        steps[7]["reconciledCut1HeadRef"] = genesis
        steps[-1]["replayedHeadVersion"] = steps[-1]["snapshot"]["headVersion"] = genesis["version"]
        with self.assertRaisesRegex(replay.ReplayRefusal, "post-takeover-ancestry-missing"):
            replay.replay_capture(packet)

        for target, source in ((5, 6), (7, 8)):
            packet = deepcopy(primary)
            probes = packet["negativeProbes"]
            for field in ("baselineSnapshot", "baselineDecision", "snapshot", "decision", "attempted"):
                probes[target][field], probes[source][field] = probes[source][field], probes[target][field]
            with self.subTest(target=target), self.assertRaisesRegex(replay.ReplayRefusal, "^malformed-capture$"):
                replay.replay_capture(packet)

        packet = deepcopy(primary)
        marker = packet["negativeProbes"][1]["snapshot"]
        i = next(i for i, row in enumerate(marker["inventory"]) if row["key"].endswith("/marker.json"))
        marker["inventory"][i].update(deleted=True, etag="")
        marker["exact"][i] = None
        marker["readbacks"].pop(i)
        with self.assertRaisesRegex(replay.ReplayRefusal, "probe-delete-marker-invalid"):
            replay.replay_capture(packet)

    def test_missing_event_drop_aborts_capture(self) -> None:
        arm = LocalVersionedS3Fixture.arm_fault

        def suppress_event_drop(fixture, rule):
            if rule.action == "drop-after-commit" and rule.relative_key.startswith("events/"):
                return
            arm(fixture, rule)

        with patch.object(LocalVersionedS3Fixture, "arm_fault", suppress_event_drop):
            with self.assertRaisesRegex(RuntimeError, "event-drop-not-observed"):
                harness.run_capture(run_id="offline", attempt_id="suppressed", bucket="offline-bucket",
                                    epoch="epoch-test", baseline="base-test")

    def test_seed_failures_release_listener_and_database(self) -> None:
        scope = replay.load_capture(handoff.LEDGER)["scope"]
        cuts = harness.build_source_cuts(scope["sourceScope"])
        fixtures = []

        def track(**kwargs):
            fixture = LocalVersionedS3Fixture(**kwargs)
            fixtures.append(fixture)
            self.addCleanup(fixture.close)
            return fixture

        for owner, method in ((harness, "_make_clients"), (S3Exporter, "publish_next"), (S3AuditObserver, "observe")):
            with self.subTest(method=method), tempfile.TemporaryDirectory() as tmp:
                with patch.object(harness, "LocalVersionedS3Fixture", side_effect=track), \
                     patch.object(owner, method, side_effect=RuntimeError("seed-failed")):
                    with self.assertRaisesRegex(RuntimeError, "seed-failed"):
                        harness._seed_cut0_fixture(scope["bucket"], scope["prefix"], scope["sourceScope"], cuts, Path(tmp))
                fixture = fixtures[-1]
                self.assertTrue(fixture.closed)
                self.assertFalse(fixture.db_path.exists())
                self.assertTrue(fixture.sockets_closed)

    def test_handoff_report_and_in_memory_story_430_partition_and_holds(self) -> None:
        self.assertEqual(_plan_digest(), REVIEWED_REPORT)
        doc = handoff.verify(REVIEWED_REPORT)
        historical = handoff.preflight.load_json_file(handoff.DRAFT_MANIFEST)["pinnedInputs"]
        additions = {path.relative_to(handoff.REPO).as_posix(): replay.digest(path.read_bytes())
                     for path in (handoff.REPORT, handoff.ADAPTER, handoff.LEDGER, handoff.COMPARISON)}
        self.assertEqual(len(historical), 10)
        self.assertEqual(len(doc["pinnedInputs"]), 14)
        self.assertEqual(doc["pinnedInputs"], historical | additions)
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
        custody = {"account", "bucket", "checkpointStoreId", "endpoint", "kmsKeyRef",
                   "prefix", "region", "retention", "sinkStoreId"}
        self.assertCountEqual(doc["openCustodyBindings"], custody)
        for row, refusal in (("6", "checkpoint-lineage-unproven"), ("7", "durable-inventory-unproven")):
            fields = handoff.preflight.BINDING_FIELDS[refusal].keys() - custody
            self.assertCountEqual(doc["rows"][row]["coveredClaims"], handoff.preflight.INTEGRATION_CLAIMS[refusal])
            self.assertCountEqual(doc["rows"][row]["coveredAdapterFields"], fields)
            self.assertCountEqual(doc["offlineAdapterFields"][refusal], fields)

        # Wrong report digest refused
        with self.assertRaisesRegex(replay.ReplayRefusal, "report-digest-mismatch"):
            handoff.verify("sha256:" + "f" * 64)

        # Story 4.14 hold drift or pin drift refused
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


    def test_independent_replays_sharing_only_epoch_fail_comparison(self):
        primary = replay.load_capture(handoff.LEDGER)
        shared = harness.run_capture(
            run_id="different", attempt_id="distinct", bucket="unique-bucket",
            epoch=primary["scope"]["sourceScope"]["epoch"], baseline="different-baseline",
        )
        first = replay.replay_capture(primary)
        second = replay.replay_capture(shared)
        self.assertTrue(set(first["versionIds"]).isdisjoint(second["versionIds"]))
        with self.assertRaisesRegex(replay.ReplayRefusal, "^reused-capture$"):
            replay.compare_captures(primary, shared)

    def test_fresh_harness_capture_replays_and_leaves_zero_surviving_resources(self) -> None:
        fresh = harness.run_capture(
            # Exercise collisions with the default negative targets.
            run_id="other",
            attempt_id="attempt",
            bucket="foreign-bucket",
            epoch="epoch-fresh-01",
            baseline="baseline-fresh-01",
        )
        replayed = replay.replay_capture(fresh)
        self.assertEqual(replayed["scope"]["attemptId"], "attempt")
        self.assertEqual(fresh["teardown"]["survivingSockets"], 0)
        self.assertEqual(fresh["teardown"]["survivingFiles"], 0)
        self.assertTrue(fresh["teardown"]["allClosed"])
        self.assertTrue(fresh["teardown"]["allTempScoped"])
        primary = replay.load_capture(handoff.LEDGER)
        compared = replay.compare_captures(primary, fresh)
        self.assertTrue(compared["decisionsMatch"])


class TestHandoffPublication(unittest.TestCase):
    def setUp(self) -> None:
        # Keep every fault, including abrupt child exits, inside a disposable checkout.
        repo = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="hx433-handoff-")))
        draft = handoff.preflight.load_json_file(handoff.DRAFT_MANIFEST)
        for src in (handoff.DRAFT_MANIFEST, handoff.VERIFY_PREFLIGHT_PATH,
                    *(handoff.REPO / rel for rel in draft["pinnedInputs"])):
            dest = repo / src.relative_to(handoff.REPO)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
        self.sink = repo / HERE.relative_to(handoff.REPO)
        shutil.copytree(HERE, self.sink, ignore=shutil.ignore_patterns("__pycache__"))
        spec = importlib.util.spec_from_file_location("test_publication", self.sink / "handoff.py")
        self.h = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.h)
        self.pin = _plan_digest()
        self.original = self.pair()

    def pair(self):
        return self.h.REPORT.read_bytes(), self.h.INDEX.read_bytes()

    def cli(self, *args):
        return subprocess.run([sys.executable, "-B", *args], cwd=self.sink, capture_output=True, text=True, timeout=30)

    def change_source(self):
        self.h.README.write_bytes(self.h.README.read_bytes() + b"\n")

    def test_generate_and_verify_independently_pinned_packet(self):
        self.change_source()
        result = self.cli("handoff.py", "--generate")
        self.assertEqual(result.returncode, 0, result.stderr)
        new_pin = result.stdout.splitlines()[0]
        self.assertEqual(new_pin, replay.digest(self.h.REPORT.read_bytes()))
        self.h.verify(new_pin)
        with self.assertRaisesRegex(replay.ReplayRefusal, "report-digest-mismatch"):
            self.h.verify(self.pin)
        self.assertFalse(self.h.RECOVERY.exists())
        self.assertFalse(self.h.INSTALL.exists())

    def test_isolated_artifact_and_reporting_source_drift(self):
        h = self.h
        for path, error in (
            (h.LEDGER, "capture-digest-mismatch"), (h.COMPARISON, "capture-digest-mismatch"),
            (h.REPORT, "report-digest-mismatch"), (h.INDEX, "preflight-index-drift"),
            (self.sink / "handoff.py", "report-content-drift"), (h.VERIFY_PREFLIGHT_PATH, "report-content-drift"),
        ):
            with self.subTest(path=path):
                data = path.read_bytes()
                path.write_bytes(data + b"\n")
                with self.assertRaisesRegex(replay.ReplayRefusal, error):
                    h.verify(self.pin)
                path.write_bytes(data)
        for name in ("harness.py", "s3_fixture.py"):
            path = self.sink / name
            data = path.read_bytes()
            path.write_bytes(data + b"\n")
            result = self.cli("handoff.py", "--generate")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("capture-producer-drift", result.stderr)
            path.write_bytes(data)
        self.assertEqual(self.pair(), self.original)

    def test_duplicate_digest_options_refused_in_either_order(self):
        wrong = "sha256:" + "0" * 64
        for args, pin in ((["handoff.py"], self.pin),
                          (["replay.py", str(self.h.LEDGER)], replay.digest(self.h.LEDGER.read_bytes()))):
            for first, last in ((wrong, pin), (pin, wrong), (pin, pin)):
                result = self.cli(*args, "--expected-digest", first, "--expected-digest", last)
                self.assertEqual(result.returncode, 2)
                self.assertIn("exactly once", result.stderr)

    def test_draft_repin_and_assigned_rows_refused(self):
        h = self.h
        draft = h.preflight.load_json_file(h.DRAFT_MANIFEST)
        rel = next(path for path in draft["pinnedInputs"] if path.endswith("verify_synthetic_evidence.py"))
        src = h.REPO / rel
        src.write_bytes(src.read_bytes() + b"\n")
        raw = h.DRAFT_MANIFEST.read_bytes()
        h.DRAFT_MANIFEST.write_bytes(raw.replace(draft["pinnedInputs"][rel].encode(), replay.digest(src.read_bytes()).encode()))
        with self.assertRaisesRegex(replay.ReplayRefusal, "historical-draft-drift"):
            h.publish()
        self.assertEqual(self.pair(), self.original)
        h.DRAFT_MANIFEST.write_bytes(raw)
        primary, _, report = h.review_inputs()
        for field in ("runId", "attemptId", "owner", "binding", "evidence"):
            assigned = deepcopy(draft)
            if field in ("runId", "attemptId"):
                assigned[field] = "assigned"
            else:
                assigned["bindings"][5][field] = "assigned"
            with patch.object(h.preflight, "load_json_bytes", return_value=assigned):
                with self.assertRaisesRegex(replay.ReplayRefusal, "draft-already-scoped|draft-row-assigned"):
                    h.build_handoff(primary, report)

    def test_claim_credit_requires_exact_contract_and_observations(self):
        h = self.h
        compared = json.loads(h.REPORT.read_bytes())["comparison"]
        with patch.dict(h.ROW_CLAIMS["6"], {"extra": ("unobserved", "open")}):
            with self.assertRaisesRegex(replay.ReplayRefusal, "claim-set-drift"):
                h.review_inputs()
        with patch.dict(h.OFFLINE_ADAPTER_FIELDS, {"7": ("provider", "account")}):
            with self.assertRaisesRegex(replay.ReplayRefusal, "adapter-field-drift"):
                h._check_claims(compared)
        for key in ("timeline", "probeTimeline"):
            altered = deepcopy(compared)
            altered[key][0]["horizon"] = 999
            with self.assertRaisesRegex(replay.ReplayRefusal, "claim-evidence-missing"):
                h._check_claims(altered)
            altered[key].pop(0)
            with self.assertRaisesRegex(replay.ReplayRefusal, "claim-evidence-missing"):
                h._check_claims(altered)

    def test_real_preflight_missing_sink_digest_is_a_blocker(self):
        h = self.h
        verify = h.preflight.verify_manifest
        blockers = []

        def omit_digest(draft, **kwargs):
            if draft["providerIdentities"]["sink"]:
                draft["providerIdentities"]["sink"].pop("sha256")
                self.assertIn("sha256", draft["bindings"][6]["binding"]["provider"])
            result = verify(draft, **kwargs)
            blockers.extend(result["blockers"])
            return result

        with patch.object(h.preflight, "verify_manifest", side_effect=omit_digest):
            with self.assertRaisesRegex(replay.ReplayRefusal, "preflight-hold-invariant"):
                h.verify(self.pin)
        self.assertIn("provider-identity-digest-missing:sink", blockers)

    def test_persistent_rename_failure_preserves_previous_pair(self):
        h = self.h
        self.change_source()
        replace = Path.replace
        for denied in (h.REPORT, h.INDEX):
            attempts = []

            def fail(path, dest):
                if dest == denied:
                    attempts.append(dest)
                    raise OSError("rename-denied")
                return replace(path, dest)

            with self.subTest(denied=denied), patch.object(Path, "replace", fail):
                with self.assertRaisesRegex(OSError, "rename-denied"):
                    h.publish()
                self.assertEqual(attempts, [denied])
                self.assertEqual(self.pair(), self.original)
                self.assertFalse(h.RECOVERY.exists())
                self.assertFalse(h.INSTALL.exists())

    def test_rollback_after_replacements_and_first_publication(self):
        h = self.h
        self.change_source()
        for method in ("build_handoff", "_verify_unlocked"):
            with patch.object(h, method, side_effect=ValueError("injected")):
                with self.assertRaisesRegex(ValueError, "injected"):
                    h.publish()
            self.assertEqual(self.pair(), self.original)
        h.REPORT.unlink()
        h.INDEX.unlink()
        with patch.object(h, "_verify_unlocked", side_effect=ValueError("injected")):
            with self.assertRaisesRegex(ValueError, "injected"):
                h.publish()
        self.assertFalse(h.REPORT.exists() or h.INDEX.exists() or h.RECOVERY.exists())

    def test_failed_index_restore_still_restores_report_and_retains_recovery(self):
        h = self.h
        self.change_source()
        install = h._install

        def fail_restore(path, data):
            if path == h.INDEX and data == self.original[1]:
                raise OSError("restore-denied")
            install(path, data)

        with patch.object(h, "_install", fail_restore), patch.object(h, "_verify_unlocked", side_effect=ValueError("bad-index")):
            with self.assertRaises(ExceptionGroup) as failure:
                h.publish()
        original, recovery = failure.exception.exceptions
        self.assertEqual(str(original), "bad-index")
        self.assertEqual(str(recovery.exceptions[0]), "restore-denied")
        self.assertEqual(h.REPORT.read_bytes(), self.original[0])
        self.assertTrue(h.RECOVERY.exists())
        with self.assertRaisesRegex(replay.ReplayRefusal, "publication-recovery-required"):
            h.verify(self.pin)
        self.check_restart()

    def check_restart(self):
        with patch.object(self.h, "review_inputs", side_effect=ValueError("stop-after-recovery")):
            with self.assertRaisesRegex(ValueError, "stop-after-recovery"):
                self.h.publish()
        self.assertEqual(self.pair(), self.original)
        self.assertFalse(self.h.RECOVERY.exists() or self.h.INSTALL.exists())

    def test_abrupt_exit_after_either_replace_recovers_before_next_run(self):
        self.change_source()
        for method in ("build_handoff", "_verify_unlocked"):
            result = self.cli("-c", f"import handoff as h, os; h.{method} = lambda *a: os._exit(71); h.publish()")
            self.assertEqual(result.returncode, 71, result.stderr)
            self.assertNotEqual(self.pair()[0], self.original[0])
            self.assertEqual(self.pair()[1] == self.original[1], method == "build_handoff")
            self.assertTrue(self.h.RECOVERY.exists())
            self.check_restart()

    def test_termination_before_and_after_commit(self):
        self.change_source()
        before = """
import handoff as h, signal
build = h.build_handoff
def cancel(*args):
    signal.raise_signal(signal.SIGTERM)
    return build(*args)
h.build_handoff = cancel
h.main()
"""
        result = self.cli("-c", before, "--generate")
        self.assertEqual(result.returncode, 143, result.stderr)
        self.assertEqual(self.pair(), self.original)
        after = """
import handoff as h, signal
sync = h._sync_dir
def cancel(directory):
    sync(directory)
    if not h.RECOVERY.exists():
        signal.raise_signal(signal.SIGTERM)
h._sync_dir = cancel
h.main()
"""
        result = self.cli("-c", after, "--generate")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.h.verify(result.stdout.splitlines()[0])

    def test_termination_between_final_check_and_recovery_unlink_commits(self):
        self.change_source()
        result = self.cli("-c", """
from pathlib import Path
import handoff as h, signal, sys
unlink = Path.unlink
def cancel(path, *args, **kwargs):
    if path == h.RECOVERY:
        signal.raise_signal(signal.SIGTERM)
        print("sent", file=sys.stderr)
    return unlink(path, *args, **kwargs)
Path.unlink = cancel
h.main()
""", "--generate")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr.strip(), "sent")
        self.assertFalse(self.h.RECOVERY.exists())
        self.assertNotEqual(self.pair(), self.original)
        digest = result.stdout.splitlines()[0]
        self.assertEqual(digest, replay.digest(self.h.REPORT.read_bytes()))
        self.h.verify(digest)

    def test_failed_writer_cannot_rollback_over_waiting_writer_or_expose_partial_pair(self):
        h = self.h
        self.change_source()
        # The children prove contention with a nonblocking lock attempt before waiting.
        child = """
import fcntl, handoff as h
lock = fcntl.flock
def contend(fd, mode):
    try:
        lock(fd, mode | fcntl.LOCK_NB)
    except BlockingIOError:
        print(mode, flush=True)
        return lock(fd, mode)
    raise RuntimeError("expected lock contention")
fcntl.flock = contend
h.main()
"""
        children = []

        def compete(*args):
            for flag, mode in ((["--generate"], h.fcntl.LOCK_EX), (["--expected-digest", self.pin], h.fcntl.LOCK_SH)):
                process = subprocess.Popen([sys.executable, "-B", "-c", child, *flag], cwd=self.sink,
                                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                children.append(process)
                self.assertTrue(select.select([process.stdout], [], [], 10)[0])
                self.assertEqual(process.stdout.readline().strip(), str(mode))
            raise ValueError("first-writer-failed")

        try:
            with patch.object(h, "build_handoff", compete):
                with self.assertRaisesRegex(ValueError, "first-writer-failed"):
                    h.publish()
        finally:
            errors = []
            timed_out = []
            for process in children:
                try:
                    _, stderr = process.communicate(timeout=30)
                except subprocess.TimeoutExpired:
                    timed_out.append(process.args)
                    process.kill()
                    _, stderr = process.communicate()
                errors.append(stderr)
            self.assertFalse(timed_out, timed_out)
        self.assertEqual(children[0].returncode, 0, errors[0])
        # Depending on acquisition order the reader sees the restored report
        # with changed source bytes, or the successful writer's new digest.
        self.assertEqual(children[1].returncode, 1, errors[1])
        self.assertRegex(errors[1].splitlines()[-1],
                         r"^replay\.ReplayRefusal: report-(content-drift|digest-mismatch)$")
        self.assertNotEqual(self.pair(), self.original)
        h.verify(replay.digest(h.REPORT.read_bytes()))


class TestGroup1WireAndFixtureHardening(_FixtureTestBase):
    def test_s3_checksum_mode_and_standard_storage_class_wire_semantics(self) -> None:
        key = event_object(self.prefix, "wire01")
        body = encode({"wire": 1})
        put_headers = {
            "If-None-Match": "*",
            "x-amz-checksum-sha256": sha256_b64(body),
            "x-amz-storage-class": "STANDARD",
            "x-amz-server-side-encryption": "aws:kms",
            "x-amz-server-side-encryption-aws-kms-key-id": harness.KMS_KEY_REF,
        }
        status, resp_headers, _ = self._raw_http_full(
            "PUT", f"/{self.bucket}/{key}", role="object-writer", body=body, headers=put_headers
        )
        self.assertEqual(status, 200)
        # Amazon S3 omits x-amz-storage-class for STANDARD objects on PutObject and GetObject.
        self.assertNotIn("x-amz-storage-class", resp_headers)
        vid = resp_headers["x-amz-version-id"]

        # Raw GET without x-amz-checksum-mode: ENABLED omits x-amz-checksum-sha256 and x-amz-storage-class.
        status_no_mode, hdrs_no_mode, raw_no_mode = self._raw_http_full(
            "GET", f"/{self.bucket}/{key}?versionId={vid}", role="read-only-observer"
        )
        self.assertEqual(status_no_mode, 200)
        self.assertEqual(raw_no_mode, body)
        self.assertNotIn("x-amz-checksum-sha256", hdrs_no_mode)
        self.assertNotIn("x-amz-storage-class", hdrs_no_mode)

        # Raw GET with x-amz-checksum-mode: ENABLED returns x-amz-checksum-sha256.
        status_mode, hdrs_mode, _ = self._raw_http_full(
            "GET",
            f"/{self.bucket}/{key}?versionId={vid}",
            role="read-only-observer",
            headers={"x-amz-checksum-mode": "ENABLED"},
        )
        self.assertEqual(status_mode, 200)
        self.assertEqual(hdrs_mode.get("x-amz-checksum-sha256"), sha256_b64(body))
        self.assertNotIn("x-amz-storage-class", hdrs_mode)

        # Adapter accepts absent OR explicit "STANDARD", and rejects "" or "STANDARD_IA".
        exact = self.ro_client.get(key, version=vid)
        assert exact is not None
        self.assertEqual(exact.storage_class, "STANDARD")
        base_ok_headers = {
            "etag": exact.etag,
            "x-amz-version-id": vid,
            "x-amz-checksum-sha256": sha256_b64(body),
            "x-amz-server-side-encryption": "aws:kms",
            "x-amz-server-side-encryption-aws-kms-key-id": harness.KMS_KEY_REF,
        }
        with patch.object(
            self.ro_client,
            "_request",
            return_value=(200, {**base_ok_headers, "x-amz-storage-class": "STANDARD"}, body),
        ):
            self.assertEqual(self.ro_client.get(key, version=vid).storage_class, "STANDARD")
        for bad_sc in ("", "STANDARD_IA"):
            with patch.object(
                self.ro_client,
                "_request",
                return_value=(200, {**base_ok_headers, "x-amz-storage-class": bad_sc}, body),
            ):
                with self.assertRaisesRegex(Refused, "storage-class-mismatch"):
                    self.ro_client.get(key, version=vid)
            with patch.object(
                self.writer,
                "_request",
                return_value=(200, {**base_ok_headers, "x-amz-storage-class": bad_sc}, b""),
            ):
                with self.assertRaisesRegex(Refused, "storage-class-mismatch"):
                    self.writer.put_immutable(event_object(self.prefix, "wire02"), body)

    def test_endpoint_boolean_header_key_and_observer_hardening(self) -> None:
        # Malformed endpoints raise Refused instead of ValueError
        for bad_ep in ("http://[::1", "http://127.0.0.1:99999", "http://127.0.0.1:abc", "http://127.0.0.1:0"):
            with self.assertRaisesRegex(Refused, "foreign-endpoint-refused"):
                S3TargetScope(endpoint=bad_ep, bucket=self.bucket, prefix=self.prefix, kms_key_ref=harness.KMS_KEY_REF)

        # Python bool/int bypass refused for expected_port, sdk_write_retries, timeout, and max_keys
        with self.assertRaisesRegex(Refused, "foreign-port-refused"):
            S3TargetScope(
                endpoint="http://127.0.0.1:1",
                bucket=self.bucket,
                prefix=self.prefix,
                kms_key_ref=harness.KMS_KEY_REF,
                expected_port=True,  # type: ignore[arg-type]
            )
        with self.assertRaisesRegex(Refused, "write-retries-must-be-zero"):
            S3TargetScope(
                endpoint=self.fixture.endpoint,
                bucket=self.bucket,
                prefix=self.prefix,
                kms_key_ref=harness.KMS_KEY_REF,
                sdk_write_retries=False,  # type: ignore[arg-type]
            )
        with self.assertRaisesRegex(Refused, "invalid-timeout"):
            S3ReadOnlyObserver(self.scope, token="tok", timeout=True)  # type: ignore[arg-type]
        with self.assertRaisesRegex(Refused, "invalid-max-keys"):
            self.ro_client.inventory_pages(max_keys=True)  # type: ignore[arg-type]

        # Header injection / whitespace / control chars rejected on kms_key_ref, role, token, if_match
        for bad_kms in ("", "   ", "key\r\nX-Injected: 1", "key with space", "key\x00"):
            with self.assertRaisesRegex(Refused, "kms-key-ref-invalid"):
                S3TargetScope(endpoint=self.fixture.endpoint, bucket=self.bucket, prefix=self.prefix, kms_key_ref=bad_kms)
        with self.assertRaisesRegex(Refused, "invalid-role"):
            adapter._S3RoleClient(self.scope, role="bad role\r\n", token="tok")
        for bad_tok in ("", "tok,role=fault-admin", "tok=1", "tok\r\n", "tok space"):
            with self.assertRaisesRegex(Refused, "invalid-token"):
                S3ReadOnlyObserver(self.scope, token=bad_tok)
        for bad_match in ("", "*", ' "etag" ', '"etag"\r\nX: 1', '"etag"\x00'):
            with self.assertRaisesRegex(Refused, "conditional-put-required"):
                self.head_client.put_head_cas(b"{}", if_match=bad_match)

        # event_object validates key; object-writer refuses bare events/ or generations/ keys client & server side
        for bad_key in ("", "../escape", "a/b", "UPPER", "a" * 65, "has space"):
            with self.assertRaisesRegex(Refused, "invalid-event-key"):
                event_object(self.prefix, bad_key)
        for bad_rel in ("events/", "generations/", "events/sub/x.json", "generations/sub/x.json"):
            with self.assertRaisesRegex(Refused, "immutable-writer-scope"):
                self.writer.put_immutable(self.prefix + bad_rel, b"{}")
            status, _ = self._raw_http(
                "PUT",
                f"/{self.bucket}/{self.prefix}{bad_rel}",
                role="object-writer",
                body=b"{}",
                headers={"If-None-Match": "*"},
            )
            self.assertEqual(status, 403)

        # S3ReadOnlyObserver overrides _put_once to fail closed
        with self.assertRaisesRegex(Refused, "observer-read-only"):
            self.ro_client._put_once(self.prefix + "events/a.json", b"{}", if_none_match="*")

    def test_http_framing_truncated_body_duplicate_headers_delete_marker_get_and_error_sanitization(self) -> None:
        self.publisher.initialize()
        body = encode({"f": 1})
        valid_headers = {
            "If-None-Match": "*",
            "x-amz-checksum-sha256": sha256_b64(body),
            "x-amz-storage-class": "STANDARD",
            "x-amz-server-side-encryption": "aws:kms",
            "x-amz-server-side-encryption-aws-kms-key-id": harness.KMS_KEY_REF,
        }

        # GET request from adapter omits Content-Length header
        sent_headers: list[dict[str, str]] = []
        orig_request = http.client.HTTPConnection.request

        def spy_request(conn_self, method, url, body=None, headers=None, **kw):
            sent_headers.append(dict(headers or {}))
            return orig_request(conn_self, method, url, body=body, headers=headers or {}, **kw)

        with patch.object(http.client.HTTPConnection, "request", autospec=True, side_effect=spy_request):
            self.ro_client.get(self.prefix + "head.json")
        self.assertTrue(sent_headers)
        self.assertNotIn("Content-Length", sent_headers[0])

        # Fixture HTTP framing checks on PUT: missing Content-Length -> 411, duplicate CL -> 400, Transfer-Encoding -> 400, bad CL -> 400
        self.fixture.clear_wire_log()
        with socket.create_connection((self.fixture.host, self.fixture.port), timeout=5.0) as sock:
            raw_no_cl = (
                f"PUT /{self.bucket}/{self.prefix}events/cl1.json HTTP/1.1\r\n"
                f"Host: 127.0.0.1:{self.fixture.port}\r\n"
                f"Authorization: {AUTH_SCHEME} role=object-writer,token={self.fixture.token_for('object-writer')}\r\n"
                f"If-None-Match: *\r\n\r\n"
            ).encode("ascii")
            sock.sendall(raw_no_cl)
            sock.shutdown(socket.SHUT_WR)
            with http.client.HTTPResponse(sock) as response:
                response.begin()
                self.assertEqual(response.status, 411)

        with socket.create_connection((self.fixture.host, self.fixture.port), timeout=5.0) as sock:
            raw_dup_cl = (
                f"PUT /{self.bucket}/{self.prefix}events/cl-dup.json HTTP/1.1\r\n"
                f"Host: 127.0.0.1:{self.fixture.port}\r\n"
                f"Authorization: {AUTH_SCHEME} role=object-writer,token={self.fixture.token_for('object-writer')}\r\n"
                f"If-None-Match: *\r\n"
                f"Content-Length: 2\r\n"
                f"Content-Length: 2\r\n\r\n"
                f"{{}}"
            ).encode("ascii")
            sock.sendall(raw_dup_cl)
            sock.shutdown(socket.SHUT_WR)
            with http.client.HTTPResponse(sock) as response:
                response.begin()
                self.assertEqual(response.status, 400)

        st_te, _ = self._raw_http(
            "PUT",
            f"/{self.bucket}/{self.prefix}events/cl2.json",
            role="object-writer",
            body=body,
            headers={**valid_headers, "Transfer-Encoding": "chunked"},
        )
        self.assertEqual(st_te, 400)

        st_bad_cl, _ = self._raw_http_full(
            "PUT",
            f"/{self.bucket}/{self.prefix}events/cl3.json",
            role="object-writer",
            body=b"",
            headers={**valid_headers, "Content-Length": "not-a-number"},
            include_content_length=False,
        )[:2]
        self.assertEqual(st_bad_cl, 400)

        # Short body read -> 400 (raw socket sending Content-Length: 100 then EOF after 2 bytes)
        with socket.create_connection((self.fixture.host, self.fixture.port), timeout=5.0) as sock:
            raw_req = (
                f"PUT /{self.bucket}/{self.prefix}events/short.json HTTP/1.1\r\n"
                f"Host: 127.0.0.1:{self.fixture.port}\r\n"
                f"Authorization: {AUTH_SCHEME} role=object-writer,token={self.fixture.token_for('object-writer')}\r\n"
                f"If-None-Match: *\r\n"
                f"x-amz-checksum-sha256: {sha256_b64(b'{}')}\r\n"
                f"x-amz-storage-class: STANDARD\r\n"
                f"x-amz-server-side-encryption: aws:kms\r\n"
                f"x-amz-server-side-encryption-aws-kms-key-id: {harness.KMS_KEY_REF}\r\n"
                f"Content-Length: 100\r\n\r\n"
                f"{{}}"
            ).encode("ascii")
            sock.sendall(raw_req)
            sock.shutdown(socket.SHUT_WR)
            with http.client.HTTPResponse(sock) as response:
                response.begin()
                self.assertEqual(response.status, 400)
                self.assertIn(b"Short read on request body.", response.read())
        self.assertIsNone(self.ro_client.get(self.prefix + "events/short.json"))

        logged_statuses = [e["status"] for e in self.fixture.wire_log() if e["method"] == "PUT"]
        self.assertIn(411, logged_statuses)
        self.assertGreaterEqual(logged_statuses.count(400), 3)

        # Truncated HTTP response body raises Uncertain (not plain Refused) -> PUT reconciles cleanly
        class _FakeResp:
            def __init__(self, status: int, hdrs: list[tuple[str, str]], data: bytes):
                self.status = status
                self._hdrs = hdrs
                self._data = data

            def getheaders(self):
                return list(self._hdrs)

            def read(self):
                return self._data

        with patch.object(
            http.client.HTTPConnection,
            "getresponse",
            return_value=_FakeResp(200, [("Content-Length", "10")], b"short"),
        ), patch.object(http.client.HTTPConnection, "request", return_value=None):
            with self.assertRaisesRegex(Uncertain, "truncated-http-body"):
                self.writer._put_once(event_object(self.prefix, "trunc"), body, if_none_match="*")

        # Duplicate HTTP response header raises Uncertain("duplicate-http-header")
        with patch.object(
            http.client.HTTPConnection,
            "getresponse",
            return_value=_FakeResp(200, [("ETag", '"a"'), ("etag", '"b"'), ("Content-Length", "0")], b""),
        ), patch.object(http.client.HTTPConnection, "request", return_value=None):
            with self.assertRaisesRegex(Uncertain, "duplicate-http-header"):
                self.ro_client._request("GET", f"/{self.bucket}/{self.prefix}head.json")

        # Transient read/inventory errors & missing readback during write reconciliation raise Uncertain
        ev_key = event_object(self.prefix, "reconcile-uncertain")
        with patch.object(self.writer, "put_immutable", side_effect=Uncertain("write-outcome-uncertain")), patch.object(
            self.writer, "inventory", side_effect=Uncertain("inventory-transport-error")
        ):
            with self.assertRaisesRegex(Uncertain, "immutable-write-unresolved"):
                create_immutable(self.writer, self.writer, ev_key, body, max_keys=2)
        with patch.object(self.writer, "put_immutable", side_effect=Uncertain("write-outcome-uncertain")), patch.object(
            self.writer, "inventory", return_value=[{"key": ev_key, "version": "v1", "etag": '"e"', "deleted": False}]
        ), patch.object(self.writer, "get", return_value=None):
            with self.assertRaisesRegex(Uncertain, "immutable-write-unresolved"):
                create_immutable(self.writer, self.writer, ev_key, body, max_keys=2)
        prev_ver, prev_doc = self.publisher.history()[-1]
        with patch.object(self.head_client, "put_head_cas", side_effect=Uncertain("write-outcome-uncertain")), patch.object(
            self.publisher, "history", side_effect=Uncertain("read-transport-error")
        ):
            with self.assertRaisesRegex(Uncertain, "head-update-unresolved"):
                self.publisher._cas(prev_ver, prev_doc)

        # HTTP 200 carrying x-amz-delete-marker: true refused
        with patch.object(
            self.ro_client,
            "_request",
            return_value=(200, {"x-amz-delete-marker": "true", "x-amz-version-id": "v1"}, b""),
        ):
            with self.assertRaisesRegex(Refused, "delete-marker-conflict"):
                self.ro_client.get(self.prefix + "head.json")

        # 404/405 delete-marker responses enforce vid == requested version
        for status_code in (404, 405):
            with patch.object(
                self.ro_client,
                "_request",
                return_value=(status_code, {"x-amz-delete-marker": "true", "x-amz-version-id": "v-other"}, b""),
            ):
                with self.assertRaisesRegex(Refused, "exact-version-mismatch"):
                    self.ro_client.get(self.prefix + "head.json", version="v-requested")

        # Untrusted S3 XML <Code> sanitized to UnknownError (never interpolated verbatim)
        evil_xml = b"<Error><Code>SECRET_TOKEN_LEAK_XYZ</Code><Message>bad</Message></Error>"
        with patch.object(self.ro_client, "_request", return_value=(403, {}, evil_xml)):
            with self.assertRaises(Refused) as ctx:
                self.ro_client.get(self.prefix + "head.json")
            self.assertEqual(str(ctx.exception), "http-403-UnknownError")
            self.assertNotIn("SECRET_TOKEN_LEAK_XYZ", str(ctx.exception))

    def test_pagination_requires_exact_raw_boundary_and_terminal_page(self):
        target = self.prefix + "events/a"
        keys = [target, target + "a", target + "b"]
        for key in keys:
            self.fixture.inject_delete_marker(key)
        entries, pages = self.ro_client.inventory_pages(for_key=target, max_keys=2)
        self.assertEqual([row["key"] for row in entries], [target])
        self.assertEqual(pages[0]["nextKeyMarker"], keys[1])
        self.assertEqual(pages[1]["count"], 0)

        request = self.ro_client._request
        for tag in ("NextKeyMarker", "NextVersionIdMarker", "KeyMarker", "VersionIdMarker", "terminal"):
            def tamper(method, path, **kwargs):
                status, headers, raw = request(method, path, **kwargs)
                if tag == "terminal" and b"<IsTruncated>false" in raw:
                    raw = raw.replace(b"</ListVersionsResult>", b"<NextKeyMarker>extra</NextKeyMarker></ListVersionsResult>")
                elif tag != "terminal":
                    start = f"<{tag}>".encode()
                    raw = raw.replace(start, start + b"bad-")
                return status, headers, raw

            reason = "inventory-pagination-truncated" if tag.startswith("Next") else "inventory-pagination-invalid"
            with self.subTest(tag=tag), patch.object(self.ro_client, "_request", tamper):
                with self.assertRaisesRegex(Refused, reason):
                    self.ro_client.inventory_pages(for_key=target, max_keys=2)

    def test_inventory_xml_envelope_islatest_and_bounded_pagination(self) -> None:
        # Wrong root tag, wrong bucket Name, wrong Prefix, .. key, and invalid IsLatest counts refused
        bad_xmls = [
            b"<WrongRoot><Name>x</Name></WrongRoot>",
            f'<ListVersionsResult><Name>other-bucket</Name><Prefix>{self.prefix}</Prefix><IsTruncated>false</IsTruncated></ListVersionsResult>'.encode(),
            f'<ListVersionsResult><Name>{self.bucket}</Name><Prefix>hx419/other/prefix/</Prefix><IsTruncated>false</IsTruncated></ListVersionsResult>'.encode(),
            f'<ListVersionsResult><Name>{self.bucket}</Name><Prefix>{self.prefix}</Prefix><IsTruncated>false</IsTruncated><Version><Key>{self.prefix}../escape</Key><VersionId>v1</VersionId><IsLatest>true</IsLatest><ETag>"e"</ETag><StorageClass>STANDARD</StorageClass></Version></ListVersionsResult>'.encode(),
            # Two IsLatest=true on same key
            f'<ListVersionsResult><Name>{self.bucket}</Name><Prefix>{self.prefix}</Prefix><IsTruncated>false</IsTruncated><Version><Key>{self.prefix}head.json</Key><VersionId>v1</VersionId><IsLatest>true</IsLatest><ETag>"e1"</ETag><StorageClass>STANDARD</StorageClass></Version><Version><Key>{self.prefix}head.json</Key><VersionId>v2</VersionId><IsLatest>true</IsLatest><ETag>"e2"</ETag><StorageClass>STANDARD</StorageClass></Version></ListVersionsResult>'.encode(),
            # Zero IsLatest=true on key
            f'<ListVersionsResult><Name>{self.bucket}</Name><Prefix>{self.prefix}</Prefix><IsTruncated>false</IsTruncated><Version><Key>{self.prefix}head.json</Key><VersionId>v1</VersionId><IsLatest>false</IsLatest><ETag>"e1"</ETag><StorageClass>STANDARD</StorageClass></Version></ListVersionsResult>'.encode(),
        ]
        for idx, xml_body in enumerate(bad_xmls):
            with patch.object(self.ro_client, "_request", return_value=(200, {}, xml_body)):
                with self.assertRaises(Refused, msg=f"bad_xmls[{idx}] should refuse"):
                    self.ro_client.inventory_pages()

        # Truncated empty page refuses immediately instead of looping
        empty_trunc = (
            f'<ListVersionsResult><Name>{self.bucket}</Name><Prefix>{self.prefix}</Prefix>'
            f'<IsTruncated>true</IsTruncated><NextKeyMarker>k1</NextKeyMarker><NextVersionIdMarker>v1</NextVersionIdMarker>'
            f'</ListVersionsResult>'
        ).encode()
        with patch.object(self.ro_client, "_request", return_value=(200, {}, empty_trunc)):
            with self.assertRaisesRegex(Refused, "inventory-pagination-truncated"):
                self.ro_client.inventory_pages()

        # Endless for_key-filtered pages bounded by MAX_VERSIONS
        page_counter = [0]

        def endless_filtered(*args, **kwargs):
            page_counter[0] += 1
            n = page_counter[0]
            xml = (
                f'<ListVersionsResult><Name>{self.bucket}</Name><Prefix>{self.prefix}head.json</Prefix>'
                + (f'<KeyMarker>{self.prefix}head.json.{n-1}</KeyMarker><VersionIdMarker>v{n-1}</VersionIdMarker>' if n > 1 else '')
                + f'<IsTruncated>true</IsTruncated><NextKeyMarker>{self.prefix}head.json.{n}</NextKeyMarker>'
                f'<NextVersionIdMarker>v{n}</NextVersionIdMarker>'
                f'<Version><Key>{self.prefix}head.json.{n}</Key><VersionId>v{n}</VersionId><IsLatest>true</IsLatest>'
                f'<ETag>"e{n}"</ETag><StorageClass>STANDARD</StorageClass></Version></ListVersionsResult>'
            ).encode()
            return 200, {}, xml

        with patch.object(adapter, "MAX_VERSIONS", 5), patch.object(
            self.ro_client, "_request", side_effect=endless_filtered
        ):
            with self.assertRaisesRegex(Refused, "inventory-budget-exhausted"):
                self.ro_client.inventory_pages(for_key=self.prefix + "head.json")

    def test_fixture_fault_consumption_cross_role_auth_lifecycle_and_delete_logging(self) -> None:
        # 1. Conflict fault armed on non-existent key is NOT consumed by initial 200 PUT; still fires on conflict
        key = event_object(self.prefix, "arm-check")
        rel = key.removeprefix(self.prefix)
        body = encode({"k": 1})
        self.fixture.arm_fault(FaultRule(action="conflict-409", method="PUT", relative_key=rel))
        ref = create_immutable(self.writer, self.writer, key, body, max_keys=2)
        self.fixture.clear_wire_log()
        self.assertEqual(create_immutable(self.writer, self.writer, key, body, max_keys=2), ref)
        put_409 = next(e for e in self.fixture.wire_log() if e["method"] == "PUT" and e["key"] == key)
        self.assertEqual(put_409["status"], 409)

        # 2. default_max_keys rejects bool True, 0, >1000; arm_fault rejects remaining <= 0
        for bad_mk in (True, False, 0, -1, 1001):
            with self.assertRaises(ValueError):
                LocalVersionedS3Fixture(bucket=self.bucket, prefix=self.prefix, default_max_keys=bad_mk)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            self.fixture.arm_fault(FaultRule(action="conflict-409", remaining=0))
        rule = FaultRule(action="conflict-409", method="PUT", relative_key=rel, remaining=1)
        self.fixture.arm_fault(rule)
        rule.remaining = 0
        self.assertIsNone(self.fixture._consume_fault("PUT", rel, ("conflict-409",)))

        # 3. mkdtemp cleaned up on init error
        created_dirs: list[Path] = []
        orig_mkdtemp = tempfile.mkdtemp

        def track_mkdtemp(*args, **kwargs):
            d = orig_mkdtemp(*args, **kwargs)
            created_dirs.append(Path(d))
            return d

        with patch.object(tempfile, "mkdtemp", side_effect=track_mkdtemp), patch.object(
            LocalVersionedS3Fixture, "_init_db", side_effect=RuntimeError("boom")
        ):
            with self.assertRaisesRegex(RuntimeError, "boom"):
                LocalVersionedS3Fixture(bucket=self.bucket, prefix=self.prefix)
        self.assertEqual(len(created_dirs), 1)
        self.assertFalse(created_dirs[0].exists())

        # 4. inject_* reject bare prefix and .. traversal
        for bad_k in (self.prefix, self.prefix + "../escape.json", "hx419/other/attempt/a.json"):
            with self.assertRaises(ValueError):
                self.fixture.inject_delete_marker(bad_k)
            with self.assertRaises(ValueError):
                self.fixture.inject_raw_version(bad_k, b"{}")

        # 5. HTTP DELETE by fault-admin logs method="DELETE", status=204; ListObjectVersions 400s logged
        self.fixture.clear_wire_log()
        st_del, _ = self._raw_http("DELETE", f"/{self.bucket}/{key}", role="fault-admin")
        self.assertEqual(st_del, 204)
        del_entries = [e for e in self.fixture.wire_log() if e.get("key") == key]
        self.assertTrue(any(e["method"] == "DELETE" and e["status"] == 204 for e in del_entries))
        self.assertFalse(any(e["method"] == "ADMIN_INJECT_DELETE_MARKER" for e in del_entries))

        self.fixture.clear_wire_log()
        for bad_qs in (
            f"versions&prefix={self.prefix}&max-keys=abc",
            f"versions&prefix={self.prefix}&max-keys=0",
            f"versions&prefix={self.prefix}&version-id-marker=v1",
            f"versions&prefix={self.prefix}&key-marker={key}&version-id-marker=v-unknown",
        ):
            st, _ = self._raw_http("GET", f"/{self.bucket}?{bad_qs}", role="read-only-observer")
            self.assertEqual(st, 400)
        list_400s = [e for e in self.fixture.wire_log() if e["method"] == "LIST_VERSIONS" and e["status"] == 400]
        self.assertEqual(len(list_400s), 4)

        # 6. Cross-role token binding and object-writer create-only (If-Match / unconditional PUT) -> 403
        cross_auth = f"{AUTH_SCHEME} role=head-publisher,token={self.fixture.token_for('object-writer')}"
        st_cross, _ = self._raw_http(
            "GET",
            f"/{self.bucket}/{key}",
            role=None,
            headers={"Authorization": cross_auth},
        )
        self.assertEqual(st_cross, 403)
        put_base = {
            "x-amz-checksum-sha256": sha256_b64(body),
            "x-amz-storage-class": "STANDARD",
            "x-amz-server-side-encryption": "aws:kms",
            "x-amz-server-side-encryption-aws-kms-key-id": harness.KMS_KEY_REF,
        }
        st_ifmatch, _ = self._raw_http(
            "PUT",
            f"/{self.bucket}/{self.prefix}events/ow1.json",
            role="object-writer",
            body=body,
            headers={**put_base, "If-Match": '"etag"'},
        )
        self.assertEqual(st_ifmatch, 403)
        st_uncond, _ = self._raw_http(
            "PUT",
            f"/{self.bucket}/{self.prefix}events/ow2.json",
            role="object-writer",
            body=body,
            headers=put_base,
        )
        self.assertEqual(st_uncond, 403)


class TestGroup1ProtocolAndVerificationGaps(_FixtureTestBase):
    def _seed_cut0(self):
        self.publisher.initialize()
        fence, _ = self.publisher.takeover("writer-1", cut_provider=self.cut_fn)
        exporter = S3Exporter(self.cut_fn, self.writer, self.publisher, fence, max_keys=2)
        gen0_ref, head0_ref, _ = exporter.publish_next()
        _, dec0 = self.observer.observe(self.cuts)
        self.assertEqual((dec0["status"], dec0["horizon"]), ("proven", 0))
        return fence, exporter, gen0_ref, head0_ref

    def test_uncommitted_generations_captured_view_and_reconcile_edge_cases(self) -> None:
        fence, exporter, gen0_ref, head0_ref = self._seed_cut0()

        # 1. Valid uncommitted generation prepared at current head accepted by observer AND publisher
        pred, gen1_ref, _ = exporter.prepare_next()
        _, dec_ok = self.observer.observe(self.cuts)
        self.assertEqual((dec_ok["status"], dec_ok["horizon"]), ("proven", 0))

        # 2. Malformed preparedAt (None, string, missing version) in uncommitted generation refuses (never crashes)
        for bad_anchor in (None, "not-a-dict", {}, {"key": "k", "version": "", "sha256": "s"}):
            with tempfile.TemporaryDirectory(prefix="hx433-anchor-") as tmp:
                fx = LocalVersionedS3Fixture(bucket=self.bucket, prefix=self.prefix, workspace=Path(tmp))
                try:
                    _, wr, hc, ro = harness._make_clients(fx)
                    pub = S3CheckpointPublisher(hc, self.source_scope, max_keys=2)
                    obs = S3AuditObserver(ro, max_keys=2)
                    pub.initialize()
                    f1, _ = pub.takeover("w1", cut_provider=self.cut_fn)
                    exp = S3Exporter(self.cut_fn, wr, pub, f1, max_keys=2)
                    g0, _, _ = exp.publish_next()
                    p1, g1, _ = exp.prepare_next()
                    bad_gen = encode(
                        {
                            "preparedAt": bad_anchor,
                            "fence": f1,
                            "predecessor": g0,
                            "cut": self.cuts[1]["cut"],
                            "members": {},
                        }
                    )
                    fx.inject_raw_version(generation_object(self.prefix, bad_gen), bad_gen)
                    with self.assertRaisesRegex(Refused, "unexplained-generation"):
                        pub.publish(f1, p1, g1, cut_provider=self.cut_fn)
                    _, dec_bad = obs.observe(self.cuts)
                    self.assertEqual((dec_bad["status"], dec_bad["reason"]), ("refused", "unexplained-generation"))
                finally:
                    fx.close()

        # 3. Uncommitted generation with wrong fence refused by publisher and observer
        bad_fence_gen = encode(
            {
                "preparedAt": head0_ref,
                "fence": {"epoch": 99, "owner": "rogue"},
                "predecessor": gen0_ref,
                "cut": self.cuts[1]["cut"],
                "members": {},
            }
        )
        self.fixture.inject_raw_version(generation_object(self.prefix, bad_fence_gen), bad_fence_gen)
        with self.assertRaisesRegex(Refused, "unexplained-generation"):
            self.publisher.publish(fence, pred, gen1_ref, cut_provider=self.cut_fn)
        _, dec_fence = self.observer.observe(self.cuts)
        self.assertEqual((dec_fence["status"], dec_fence["reason"]), ("refused", "unexplained-generation"))

        # 4. CapturedVersionView rejects malformed entries, string "false", .. keys, and bad ETags with Refused
        bad_views = [
            ([{"key": self.prefix + "head.json"}], ["{}"]),  # missing keys
            (["not-a-dict"], ["{}"]),
            ([{"key": self.prefix + "head.json", "version": "v1", "etag": '"e"', "deleted": "false"}], ["{}"]),
            ([{"key": self.prefix + "../escape.json", "version": "v1", "etag": '"e"', "deleted": False}], ["{}"]),
            ([{"key": self.prefix + "head.json", "version": "v1", "etag": "", "deleted": False}], ["{}"]),
            ([{"key": self.prefix + "head.json", "version": "v1", "etag": '"nonempty"', "deleted": True}], [None]),
        ]
        for inv, ex in bad_views:
            with self.assertRaises(Refused):
                adapter.CapturedVersionView(self.prefix, inv, ex)  # type: ignore[arg-type]

        # 5. reconcile_snapshot rejects negative/bool historical horizon, bool cut horizon, and deleted None-valued record
        snap = self.observer.collect()
        # Clean snapshot without the bad uncommitted generation
        with tempfile.TemporaryDirectory(prefix="hx433-rec-") as tmp:
            fx = LocalVersionedS3Fixture(bucket=self.bucket, prefix=self.prefix, workspace=Path(tmp))
            try:
                _, wr, hc, ro = harness._make_clients(fx)
                pub = S3CheckpointPublisher(hc, self.source_scope, max_keys=2)
                obs = S3AuditObserver(ro, max_keys=2)
                pub.initialize()
                f1, _ = pub.takeover("w1", cut_provider=self.cut_fn)
                g0, h0, _ = S3Exporter(self.cut_fn, wr, pub, f1, max_keys=2).publish_next()
                clean_snap = obs.collect()

                for bad_h in (-1, False, True, "0"):
                    with self.assertRaisesRegex(Refused, "accepted-frontier-regressed"):
                        adapter.reconcile_snapshot(
                            clean_snap,
                            self.cuts,
                            {"scope": self.source_scope, "head": h0, "generation": g0, "horizon": bad_h},
                        )

                bool_cuts = deepcopy(self.cuts)
                bool_cuts[0]["cut"]["horizon"] = False
                with self.assertRaisesRegex(Refused, "source-cut-mismatch"):
                    adapter.reconcile_snapshot(clean_snap, bool_cuts, {})

                none_cuts = [
                    {"cut": {"horizon": 0, "scope": self.source_scope}, "records": {"k0": None}},
                    {"cut": {"horizon": 1, "scope": self.source_scope}, "records": {}},
                ]
                with self.assertRaisesRegex(Refused, "source-reset-or-retention-loss"):
                    adapter.reconcile_snapshot(clean_snap, none_cuts, {})
            finally:
                fx.close()
        self.assertIsNotNone(snap)

    def test_exporter_scope_mismatch_epoch0_fence_and_prewrite_validation(self) -> None:
        # 1. Scope mismatch between object_writer and publisher refused
        other_scope = S3TargetScope(
            endpoint=self.fixture.endpoint,
            bucket=self.bucket,
            prefix=namespace("offline", "other-attempt"),
            kms_key_ref=harness.KMS_KEY_REF,
            expected_port=self.fixture.port,
        )
        other_writer = S3ObjectWriter(other_scope, token=self.fixture.token_for("object-writer"))
        with self.assertRaisesRegex(Refused, "scope-mismatch"):
            S3Exporter(self.cut_fn, other_writer, self.publisher, {"epoch": 1, "owner": "w1"})

        # 2. Epoch-0 genesis fence refused before writing any objects
        self.publisher.initialize()
        self.fixture.clear_wire_log()
        genesis_exp = S3Exporter(self.cut_fn, self.writer, self.publisher, {"epoch": 0, "owner": None}, max_keys=2)
        with self.assertRaisesRegex(Refused, "stale-writer"):
            genesis_exp.prepare_next()
        self.assertEqual(harness._count_puts(self.fixture.wire_log()), 0)

        # 3. Bad horizon, wrong scope, non-monotonic records, and invalid event key refuse with 0 PUTs
        fence, _ = self.publisher.takeover("writer-1", cut_provider=self.cut_fn)
        bad_providers = [
            (lambda h: ({"horizon": 99, "scope": self.source_scope}, self.cuts[0]["records"]), "checkpoint-cut-mismatch"),
            (lambda h: ({"horizon": 0, "scope": {**self.source_scope, "epoch": "wrong"}}, self.cuts[0]["records"]), "checkpoint-cut-mismatch"),
            (lambda h: (self.cuts[0]["cut"], {"INVALID/KEY": {"a": 1}}), "invalid-event-key"),
        ]
        for provider, expected_err in bad_providers:
            self.fixture.clear_wire_log()
            exp = S3Exporter(provider, self.writer, self.publisher, fence, max_keys=2)
            with self.assertRaisesRegex(Refused, expected_err):
                exp.prepare_next()
            self.assertEqual(harness._count_puts(self.fixture.wire_log()), 0)

        # Publish cut 0 cleanly, then test non-monotonic cut 1 refuses with 0 PUTs
        S3Exporter(self.cut_fn, self.writer, self.publisher, fence, max_keys=2).publish_next()
        non_mono_cut1 = deepcopy(self.cuts[1])
        first_k = next(iter(self.cuts[0]["records"]))
        non_mono_cut1["records"].pop(first_k)

        def non_mono_provider(h: int):
            return (self.cuts[0]["cut"], self.cuts[0]["records"]) if h == 0 else (non_mono_cut1["cut"], non_mono_cut1["records"])

        self.fixture.clear_wire_log()
        with self.assertRaisesRegex(Refused, "source-reset-or-retention-loss"):
            S3Exporter(non_mono_provider, self.writer, self.publisher, fence, max_keys=2).prepare_next()
        self.assertEqual(harness._count_puts(self.fixture.wire_log()), 0)

    def test_boolean_epochs_refused_independently_of_revision(self):
        genesis = {**adapter.GENESIS, "sourceScope": self.source_scope}
        key = self.prefix + "head.json"
        bad = adapter.Version(key, "v1", '"e1"', encode(dict(genesis, fence={"epoch": False, "owner": None})))
        with self.assertRaisesRegex(Refused, "head-genesis-invalid"):
            adapter.head_history(self.ro_client, self.prefix, bad)
        previous = self.publisher.initialize()
        takeover = dict(genesis, revision=1, fence={"epoch": True, "owner": "second"}, previousHead=previous)
        bad = adapter.Version(key, "v2", '"e2"', encode(takeover))
        with self.assertRaisesRegex(Refused, "invalid-writer-fence"):
            adapter.head_history(self.ro_client, self.prefix, bad)

    def test_head_history_non_adjacent_owner_reuse_and_boolean_revision_refused(self) -> None:
        self.publisher.initialize()
        self.publisher.takeover("writer-a", cut_provider=self.cut_fn)
        self.publisher.takeover("writer-b", cut_provider=self.cut_fn)
        latest_ver, latest_head = self.publisher.history()[-1]
        forged_reuse = {
            **latest_head,
            "revision": latest_head["revision"] + 1,
            "previousHead": latest_ver.reference(),
            "fence": {"epoch": latest_head["fence"]["epoch"] + 1, "owner": "writer-a"},
        }
        self.fixture.inject_raw_version(self.prefix + "head.json", encode(forged_reuse))
        with self.assertRaisesRegex(Refused, "invalid-takeover"):
            self.publisher.history()
        _, dec = self.observer.observe(self.cuts)
        self.assertEqual((dec["status"], dec["reason"]), ("refused", "invalid-takeover"))

        # Boolean revision / epoch in genesis and takeover refused
        bool_genesis = encode(
            {
                "revision": False,
                "previousHead": None,
                "fence": {"epoch": 0, "owner": None},
                "generation": None,
                "sourceScope": self.source_scope,
            }
        )
        v_gen = adapter.Version(self.prefix + "head.json", "v1", '"e1"', bool_genesis)
        with self.assertRaisesRegex(Refused, "head-genesis-invalid"):
            adapter.head_history(
                adapter.CapturedVersionView(
                    self.prefix,
                    [{"key": self.prefix + "head.json", "version": "v1", "etag": '"e1"', "deleted": False}],
                    [bool_genesis.decode("ascii")],
                ),
                self.prefix,
                v_gen,
            )

        real_gen = encode({**adapter.GENESIS, "sourceScope": self.source_scope})
        real_gen_ref = adapter.Version(self.prefix + "head.json", "v1", '"e1"', real_gen).reference()
        bool_rev = encode(
            {
                "revision": True,
                "previousHead": real_gen_ref,
                "fence": {"epoch": 1, "owner": "writer-a"},
                "generation": None,
                "sourceScope": self.source_scope,
            }
        )
        v_rev = adapter.Version(self.prefix + "head.json", "v2", '"e2"', bool_rev)
        with self.assertRaisesRegex(Refused, "head-revision-regressed"):
            adapter.head_history(
                adapter.CapturedVersionView(
                    self.prefix,
                    [
                        {"key": self.prefix + "head.json", "version": "v1", "etag": '"e1"', "deleted": False},
                        {"key": self.prefix + "head.json", "version": "v2", "etag": '"e2"', "deleted": False},
                    ],
                    [real_gen.decode("ascii"), bool_rev.decode("ascii")],
                ),
                self.prefix,
                v_rev,
            )

    def test_cas_conflicts_publish_preconditions_delete_marker_405_init_races_and_etag_checks(self) -> None:
        # 1. Item 25: initialize() drop-before-commit -> Uncertain; concurrent Conflict -> Refused
        self.fixture.arm_fault(FaultRule(action="drop-before-commit", method="PUT", relative_key="head.json"))
        with self.assertRaisesRegex(Uncertain, "genesis-write-unresolved"):
            self.publisher.initialize()
        with patch.object(self.head_client, "put_head_genesis", side_effect=Conflict("conditional-conflict", status=412)):
            with self.assertRaisesRegex(Refused, "cannot-reinitialize-existing-head"):
                self.publisher.initialize()

        # 2. Item 21: _cas() 412/409 conflict reconciliation (matching body in history succeeds; losing race raises Conflict)
        self.publisher.initialize()
        gen_ver, gen_doc = self.publisher.history()[-1]
        fence_1, head_tk1 = self.publisher.takeover("writer-1", cut_provider=self.cut_fn)
        # Re-submitting identical takeover body against stale genesis ETag hits 412 -> reconciles from history!
        same_takeover_body = {
            **gen_doc,
            "revision": 1,
            "previousHead": gen_ver.reference(),
            "fence": fence_1,
        }
        self.assertEqual(self.publisher._cas(gen_ver, same_takeover_body), head_tk1)
        # Competing takeover body against stale genesis ETag hits 409 -> Conflict("head-cas-conflict")
        competing_body = {
            **gen_doc,
            "revision": 1,
            "previousHead": gen_ver.reference(),
            "fence": {"epoch": 1, "owner": "writer-loser"},
        }
        before = self.publisher.history()
        self.fixture.clear_wire_log()
        self.fixture.arm_fault(FaultRule(action="conflict-409", method="PUT", relative_key="head.json"))
        with self.assertRaisesRegex(Conflict, "head-cas-conflict") as failure:
            self.publisher._cas(gen_ver, competing_body)
        self.assertEqual(failure.exception.status, 409)
        self.assertEqual([(e["key"], e["status"]) for e in self.fixture.wire_log() if e["method"] == "PUT"],
                         [(self.prefix + "head.json", 409)])
        self.assertEqual(self.publisher.history(), before)

        # 3. Item 22: publish() direct preconditions (stale fence, epoch-0, wrong predecessor, generation-lineage, successor horizon)
        exporter = S3Exporter(self.cut_fn, self.writer, self.publisher, fence_1, max_keys=2)
        pred0, gen0_ref, _ = exporter.prepare_next()
        with self.assertRaisesRegex(Refused, "stale-writer"):
            self.publisher.publish({"epoch": 0, "owner": None}, pred0, gen0_ref, cut_provider=self.cut_fn)
        with self.assertRaisesRegex(Refused, "stale-writer"):
            self.publisher.publish({"epoch": 9, "owner": "other"}, pred0, gen0_ref, cut_provider=self.cut_fn)
        with self.assertRaisesRegex(Refused, "checkpoint-predecessor-changed"):
            self.publisher.publish(fence_1, gen0_ref, gen0_ref, cut_provider=self.cut_fn)
        # Generation with wrong fence / preparedAt -> generation-lineage-invalid
        bad_lineage_body = encode(
            {
                "preparedAt": gen_ver.reference(),  # stale head, not current head_tk1
                "fence": fence_1,
                "predecessor": None,
                "cut": self.cuts[0]["cut"],
                "members": {},
            }
        )
        bad_lineage_ref = create_immutable(
            self.writer, self.writer, generation_object(self.prefix, bad_lineage_body), bad_lineage_body, max_keys=2
        )
        with self.assertRaisesRegex(Refused, "generation-lineage-invalid"):
            self.publisher.publish(fence_1, None, bad_lineage_ref, cut_provider=self.cut_fn)
        # verify_successor directly refuses non-0 first horizon, +2 jump, and scope change
        with self.assertRaisesRegex(Refused, "checkpoint-cut-mismatch"):
            adapter.verify_successor(None, {"cut": {"horizon": 1, "scope": self.source_scope}})
        with self.assertRaisesRegex(Refused, "checkpoint-cut-mismatch"):
            adapter.verify_successor(
                {"cut": {"horizon": 0, "scope": self.source_scope}},
                {"cut": {"horizon": 2, "scope": self.source_scope}},
            )
        with self.assertRaisesRegex(Refused, "checkpoint-cut-mismatch"):
            adapter.verify_successor(
                {"cut": {"horizon": 0, "scope": self.source_scope}},
                {"cut": {"horizon": 1, "scope": {**self.source_scope, "epoch": "changed"}}},
            )

        # 4. Item 24: exact-version delete-marker readback (HTTP 405) and generation referencing delete marker
        dm_key = event_object(self.prefix, "dm-405")
        dm_vid = self.fixture.inject_delete_marker(dm_key)
        st_405, _ = self._raw_http("GET", f"/{self.bucket}/{dm_key}?versionId={dm_vid}", role="read-only-observer")
        self.assertEqual(st_405, 405)
        dm_ver = self.ro_client.get(dm_key, version=dm_vid)
        self.assertIsNotNone(dm_ver)
        assert dm_ver is not None
        self.assertIsNone(dm_ver.body)
        self.assertEqual(dm_ver.version, dm_vid)
        with self.assertRaisesRegex(Refused, "exact-version-mismatch"):
            adapter.read_exact(self.ro_client, {"key": dm_key, "version": dm_vid, "sha256": "0" * 64})

        # 5. Item 29: ETag mismatch between inventory and get() refused in create_immutable recovery & _verify_prefix_inventory
        ev_key = event_object(self.prefix, "etag-check")
        ev_body = encode({"etag": "check"})
        ev_ref = create_immutable(self.writer, self.writer, ev_key, ev_body, max_keys=2)
        with patch.object(self.writer, "put_immutable", side_effect=Conflict("conditional-conflict", status=412)), patch.object(
            self.writer,
            "inventory",
            return_value=[{"key": ev_key, "version": ev_ref["version"], "etag": '"tampered-etag"', "deleted": False}],
        ):
            with self.assertRaisesRegex(Refused, "immutable-content-conflict"):
                create_immutable(self.writer, self.writer, ev_key, ev_body, max_keys=2)

        with tempfile.TemporaryDirectory(prefix="hx433-etag-") as tmp:
            fx = LocalVersionedS3Fixture(bucket=self.bucket, prefix=self.prefix, workspace=Path(tmp))
            try:
                _, wr, hc, _ = harness._make_clients(fx)
                pub = S3CheckpointPublisher(hc, self.source_scope, max_keys=2)
                pub.initialize()
                f1, _ = pub.takeover("w1", cut_provider=self.cut_fn)
                p0, g0, _ = S3Exporter(self.cut_fn, wr, pub, f1, max_keys=2).prepare_next()
                real_inv = hc.inventory(max_keys=2)
                tampered_inv = [
                    ({**e, "etag": '"wrong-inv-etag"'} if e["key"].startswith(self.prefix + "events/") else e)
                    for e in real_inv
                ]
                with patch.object(hc, "inventory", side_effect=lambda for_key=None, max_keys=None: (
                    [e for e in real_inv if e["key"] == for_key] if for_key is not None else tampered_inv
                )):
                    with self.assertRaisesRegex(Refused, "inventory-event-content-mismatch"):
                        pub.publish(f1, p0, g0, cut_provider=self.cut_fn)
            finally:
                fx.close()


if __name__ == "__main__":
    unittest.main()
