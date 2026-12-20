"""Disposable local versioned S3 HTTP/XML fixture for offline Story 4.33 proofs.

Binds strictly to loopback 127.0.0.1 on an ephemeral port with a per-run SQLite
store inside a caller-provided workspace or TMPDIR. Enforces role-separated
capability headers, path-style S3 operations, conditional writes, explicit
SHA-256 checksums, S3 Standard storage class, SSE-KMS headers, opaque ETags,
paginated ListObjectVersions with delete markers, and deterministic fault hooks.
"""

from __future__ import annotations

import base64
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import secrets
import shutil
import socket
import sqlite3
import tempfile
import threading
from urllib.parse import parse_qs, unquote, urlsplit
import xml.etree.ElementTree as ET


S3_XMLNS = "http://s3.amazonaws.com/doc/2006-03-01/"
AUTH_SCHEME = "HexalithFixture-Cap"
ROLES = ("object-writer", "head-publisher", "read-only-observer", "fault-admin")
REQUIRED_STORAGE_CLASS = "STANDARD"
REQUIRED_SSE = "aws:kms"


def sha256_b64(data: bytes) -> str:
    return base64.b64encode(hashlib.sha256(data).digest()).decode("ascii")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _xml_error(code: str, message: str, resource: str = "") -> bytes:
    root = ET.Element("Error")
    ET.SubElement(root, "Code").text = code
    ET.SubElement(root, "Message").text = message
    if resource:
        ET.SubElement(root, "Resource").text = resource
    return b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="utf-8")


def _parse_capability(header_value: str | None) -> tuple[str | None, str | None]:
    if not header_value or not header_value.startswith(AUTH_SCHEME + " "):
        return None, None
    rest = header_value[len(AUTH_SCHEME) + 1 :]
    fields: dict[str, str] = {}
    for part in rest.split(","):
        if "=" not in part:
            return None, None
        key, value = part.split("=", 1)
        fields[key.strip()] = value.strip()
    return fields.get("role"), fields.get("token")


@dataclass
class FaultRule:
    """One-shot or repeatable deterministic fault injected by test/harness code."""

    action: str
    method: str | None = None
    relative_key: str | None = None
    remaining: int = 1
    value: str | None = None
    after_commit_callback: object = None


class _Server(ThreadingHTTPServer):
    # ThreadingMixIn.server_close joins all non-daemon handlers. Track accepted
    # sockets before dispatch so even a worker still starting can be unblocked.
    daemon_threads = False
    allow_reuse_address = False

    def __init__(self, address, handler):
        self._lock = threading.Lock()
        self._connections = set()
        super().__init__(address, handler)

    def process_request(self, request, client_address):
        with self._lock:
            self._connections.add(request)
        super().process_request(request, client_address)

    def shutdown_request(self, request):
        try:
            super().shutdown_request(request)
        finally:
            with self._lock:
                self._connections.discard(request)

    def drain(self):
        # The accept loop has exited. No new sockets can enter the set.
        with self._lock:
            for connection in self._connections:
                try:
                    connection.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass  # The worker may already have closed this socket.
        self.server_close()

    @property
    def drained(self):
        with self._lock:
            return self.fileno() == -1 and not self._connections


class LocalVersionedS3Fixture:
    """Disposable loopback S3 HTTP/XML server backed by a fresh SQLite DB."""

    def __init__(
        self,
        *,
        bucket: str,
        prefix: str,
        kms_key_ref: str = "offline-fixture-kms-key-01",
        workspace: Path | None = None,
        default_max_keys: int = 2,
    ) -> None:
        if not bucket or "/" in bucket:
            raise ValueError("invalid-bucket")
        if not prefix or not prefix.endswith("/") or ".." in prefix.split("/"):
            raise ValueError("invalid-prefix")
        if type(default_max_keys) is not int or default_max_keys <= 0 or default_max_keys > 1000:
            raise ValueError("invalid-max-keys")

        self.bucket = bucket
        self.prefix = prefix
        self.kms_key_ref = kms_key_ref
        self.default_max_keys = default_max_keys
        self._owns_dir = workspace is None
        if workspace is None:
            self._dir = Path(tempfile.mkdtemp(prefix="hx433-s3-fixture-"))
        else:
            self._dir = Path(workspace)
            self._dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self._dir / "s3_versions.sqlite"
        self._lock = threading.RLock()
        self._faults: list[FaultRule] = []
        self._wire_log: list[dict] = []
        self._tokens = {role: secrets.token_hex(16) for role in ROLES}
        self._closed = False
        self._server = None
        reserved = False
        try:
            self.db_path.touch(mode=0o600, exist_ok=False)
            reserved = True
            self._init_db()

            fixture = self

            class _Handler(BaseHTTPRequestHandler):
                protocol_version = "HTTP/1.1"

                def log_message(self, format: str, *args: object) -> None:  # noqa: A002
                    return

                def do_PUT(self) -> None:  # noqa: N802
                    fixture._handle_put(self)

                def do_GET(self) -> None:  # noqa: N802
                    fixture._handle_get(self)

                def do_DELETE(self) -> None:  # noqa: N802
                    fixture._handle_delete(self)

                def handle(self):
                    try:
                        super().handle()
                    except ConnectionError:
                        # Shutdown may interrupt an incomplete HTTP request.
                        self.close_connection = True

            self._server = _Server(("127.0.0.1", 0), _Handler)
            self.host = "127.0.0.1"
            self.port = int(self._server.server_address[1])
            self.endpoint = f"http://{self.host}:{self.port}"
            self._thread = threading.Thread(
                target=self._server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
            )
            self._thread.start()
        except BaseException:
            if self._server is not None:
                try:
                    self._server.server_close()
                except OSError:
                    pass
            if self._owns_dir:
                shutil.rmtree(self._dir, ignore_errors=True)
            elif reserved:
                self.db_path.unlink(missing_ok=True)
            raise

    def __enter__(self) -> LocalVersionedS3Fixture:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    @property
    def closed(self) -> bool:
        return self._closed

    def token_for(self, role: str) -> str:
        if role not in self._tokens:
            raise KeyError(role)
        return self._tokens[role]

    def wire_log(self) -> list[dict]:
        with self._lock:
            return [dict(item) for item in self._wire_log]

    def clear_wire_log(self) -> None:
        with self._lock:
            self._wire_log.clear()

    def arm_fault(self, rule: FaultRule) -> None:
        if type(rule.remaining) is not int or rule.remaining <= 0:
            raise ValueError("invalid-fault-remaining")
        with self._lock:
            self._faults.append(rule)

    def clear_faults(self) -> None:
        with self._lock:
            self._faults.clear()

    def _consume_fault(self, method: str, relative_key: str | None, actions: tuple[str, ...]) -> FaultRule | None:
        with self._lock:
            idx = 0
            while idx < len(self._faults):
                rule = self._faults[idx]
                if type(rule.remaining) is not int or rule.remaining <= 0:
                    self._faults.pop(idx)
                    continue
                if rule.action not in actions:
                    idx += 1
                    continue
                if rule.method is not None and rule.method != method:
                    idx += 1
                    continue
                if rule.relative_key is not None and rule.relative_key != relative_key:
                    idx += 1
                    continue
                rule.remaining -= 1
                if rule.remaining <= 0:
                    self._faults.pop(idx)
                return rule
        return None

    def _init_db(self) -> None:
        with self._db() as db:
            db.execute(
                """CREATE TABLE versions (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    bucket TEXT NOT NULL,
                    key TEXT NOT NULL,
                    version_id TEXT NOT NULL UNIQUE,
                    etag TEXT NOT NULL,
                    body BLOB,
                    checksum_sha256 TEXT,
                    storage_class TEXT,
                    sse TEXT,
                    kms_key_ref TEXT,
                    is_delete_marker INTEGER NOT NULL
                )"""
            )
            db.execute("CREATE INDEX idx_versions_bucket_key_seq ON versions (bucket, key, seq DESC)")

    @contextmanager
    def _db(self, *, read_only: bool = False):
        uri = self.db_path.resolve().as_uri() + ("?mode=ro" if read_only else "?mode=rw")
        conn = sqlite3.connect(uri, uri=True, isolation_level=None, timeout=5.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("BEGIN" if read_only else "BEGIN IMMEDIATE")
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _record_wire(self, entry: dict) -> None:
        with self._lock:
            self._wire_log.append(entry)

    def _authenticate(self, handler: BaseHTTPRequestHandler) -> str | None:
        role, token = _parse_capability(handler.headers.get("Authorization"))
        if role not in self._tokens or token is None:
            return None
        if not secrets.compare_digest(token, self._tokens[role]):
            return None
        return role

    def _parse_target(self, raw_path: str) -> tuple[str | None, str | None, dict[str, list[str]]]:
        parsed = urlsplit(raw_path)
        query = parse_qs(parsed.query, keep_blank_values=True)
        path = parsed.path
        if not path.startswith("/"):
            return None, None, query
        parts = path[1:].split("/", 1)
        bucket = unquote(parts[0]) if parts[0] else None
        key = unquote(parts[1]) if len(parts) == 2 and parts[1] != "" else None
        if key is not None and (".." in key.split("/") or key.startswith("/")):
            return None, None, query
        return bucket, key, query

    def _send_bytes(
        self,
        handler: BaseHTTPRequestHandler,
        status: int,
        body: bytes,
        *,
        content_type: str = "application/xml",
        headers: dict[str, str] | None = None,
    ) -> None:
        handler.send_response(status)
        handler.send_header("Content-Type", content_type)
        handler.send_header("Content-Length", str(len(body)))
        handler.send_header("Connection", "close")
        if headers:
            for name, value in headers.items():
                handler.send_header(name, value)
        handler.end_headers()
        if body:
            handler.wfile.write(body)
        handler.close_connection = True

    def _abort_socket(self, handler: BaseHTTPRequestHandler) -> None:
        handler.close_connection = True
        try:
            handler.connection.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            handler.connection.close()
        except OSError:
            pass

    def _make_version_and_etag(self, seq_hint: int, body: bytes | None) -> tuple[str, str]:
        nonce = secrets.token_hex(6)
        version_id = f"v{seq_hint:06d}-{nonce}"
        if body is None:
            return version_id, ""
        # Opaque validator intentionally distinct from raw SHA-256 or MD5 of body.
        opaque = hashlib.sha256(b"hx433-opaque-etag\x00" + version_id.encode("ascii") + b"\x00" + body).hexdigest()[:32]
        return version_id, f'"{opaque}"'

    def _validate_scoped_key(self, key: object) -> str:
        if not isinstance(key, str) or not key.startswith(self.prefix) or key == self.prefix or ".." in key.split("/"):
            raise ValueError("key-out-of-scope")
        return key

    def _insert_delete_marker(self, key: str) -> str:
        scoped_key = self._validate_scoped_key(key)
        with self._lock:
            with self._db() as db:
                next_seq = (db.execute("SELECT COALESCE(MAX(seq), 0) FROM versions").fetchone()[0]) + 1
                version_id, _ = self._make_version_and_etag(next_seq, None)
                db.execute(
                    """INSERT INTO versions(bucket, key, version_id, etag, body, checksum_sha256,
                                            storage_class, sse, kms_key_ref, is_delete_marker)
                       VALUES (?, ?, ?, '', NULL, NULL, NULL, NULL, NULL, 1)""",
                    (self.bucket, scoped_key, version_id),
                )
        return version_id

    def inject_delete_marker(self, key: str) -> str:
        """Test/harness fault-admin helper: insert a delete marker directly."""
        version_id = self._insert_delete_marker(key)
        self._record_wire(
            {
                "method": "ADMIN_INJECT_DELETE_MARKER",
                "key": key,
                "role": "fault-admin",
                "status": 200,
                "versionId": version_id,
            }
        )
        return version_id

    def inject_raw_version(self, key: str, body: bytes, *, etag: str | None = None) -> tuple[str, str]:
        """Test/harness fault-admin helper: insert an arbitrary version bypassing conditional checks."""
        scoped_key = self._validate_scoped_key(key)
        checksum = sha256_b64(body)
        with self._lock:
            with self._db() as db:
                next_seq = (db.execute("SELECT COALESCE(MAX(seq), 0) FROM versions").fetchone()[0]) + 1
                version_id, generated_etag = self._make_version_and_etag(next_seq, body)
                final_etag = etag if etag is not None else generated_etag
                db.execute(
                    """INSERT INTO versions(bucket, key, version_id, etag, body, checksum_sha256,
                                            storage_class, sse, kms_key_ref, is_delete_marker)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)""",
                    (
                        self.bucket,
                        scoped_key,
                        version_id,
                        final_etag,
                        body,
                        checksum,
                        REQUIRED_STORAGE_CLASS,
                        REQUIRED_SSE,
                        self.kms_key_ref,
                    ),
                )
        self._record_wire(
            {
                "method": "ADMIN_INJECT_VERSION",
                "key": scoped_key,
                "role": "fault-admin",
                "status": 200,
                "versionId": version_id,
                "sha256": sha256_hex(body),
            }
        )
        return version_id, final_etag

    @staticmethod
    def _is_valid_immutable_relative_key(relative: str) -> bool:
        for folder in ("events/", "generations/"):
            if relative.startswith(folder):
                leaf = relative.removeprefix(folder)
                return bool(leaf) and "/" not in leaf and leaf not in (".", "..")
        return False

    def _handle_put(self, handler: BaseHTTPRequestHandler) -> None:
        role = self._authenticate(handler)
        bucket, key, _ = self._parse_target(handler.path)
        if role is None:
            self._record_wire({"method": "PUT", "bucket": bucket, "key": key, "role": None, "status": 403, "error": "AccessDenied"})
            self._send_bytes(handler, 403, _xml_error("AccessDenied", "Missing or invalid capability token."))
            return
        if bucket != self.bucket or key is None or not key.startswith(self.prefix) or key == self.prefix:
            self._record_wire({"method": "PUT", "bucket": bucket, "key": key, "role": role, "status": 403, "error": "AccessDenied"})
            self._send_bytes(handler, 403, _xml_error("AccessDenied", "Bucket or key outside authorized scope."))
            return

        relative = key.removeprefix(self.prefix)
        if_none_match = handler.headers.get("If-None-Match")
        if_match = handler.headers.get("If-Match")
        checksum_hdr = handler.headers.get("x-amz-checksum-sha256")
        storage_class = handler.headers.get("x-amz-storage-class")
        sse = handler.headers.get("x-amz-server-side-encryption")
        kms_key = handler.headers.get("x-amz-server-side-encryption-aws-kms-key-id")

        # Role enforcement: strict capability separation.
        if role == "read-only-observer":
            self._record_wire({"method": "PUT", "key": key, "role": role, "status": 403, "error": "AccessDenied"})
            self._send_bytes(handler, 403, _xml_error("AccessDenied", "Observer role is strictly read-only."))
            return
        if role == "object-writer":
            if not self._is_valid_immutable_relative_key(relative) or if_none_match != "*" or if_match is not None:
                self._record_wire({"method": "PUT", "key": key, "role": role, "status": 403, "error": "AccessDenied"})
                self._send_bytes(handler, 403, _xml_error("AccessDenied", "Object writer may only create immutable event or generation objects."))
                return
        elif role == "head-publisher":
            if relative != "head.json":
                self._record_wire({"method": "PUT", "key": key, "role": role, "status": 403, "error": "AccessDenied"})
                self._send_bytes(handler, 403, _xml_error("AccessDenied", "Head publisher may only write head.json."))
                return
        elif role != "fault-admin":
            self._record_wire({"method": "PUT", "key": key, "role": role, "status": 403, "error": "AccessDenied"})
            self._send_bytes(handler, 403, _xml_error("AccessDenied", "Unauthorized role."))
            return

        # Strict HTTP framing checks after authentication and role authorization.
        if handler.headers.get("Transfer-Encoding") is not None:
            self._record_wire({"method": "PUT", "key": key, "role": role, "status": 400, "error": "InvalidRequest"})
            self._send_bytes(handler, 400, _xml_error("InvalidRequest", "Transfer-Encoding is not supported on PUT."))
            return
        cl_values = handler.headers.get_all("Content-Length") or []
        if not cl_values:
            self._record_wire({"method": "PUT", "key": key, "role": role, "status": 411, "error": "MissingContentLength"})
            self._send_bytes(handler, 411, _xml_error("MissingContentLength", "Content-Length header is required."))
            return
        if len(cl_values) != 1 or not (cl_values[0].isascii() and cl_values[0].isdigit()):
            self._record_wire({"method": "PUT", "key": key, "role": role, "status": 400, "error": "InvalidRequest"})
            self._send_bytes(handler, 400, _xml_error("InvalidRequest", "Invalid Content-Length."))
            return
        length = int(cl_values[0])
        if length > 1024 * 1024:
            self._record_wire({"method": "PUT", "key": key, "role": role, "status": 413, "error": "InvalidRequest"})
            self._send_bytes(handler, 413, _xml_error("InvalidRequest", "Payload too large."))
            return
        body = handler.rfile.read(length) if length > 0 else b""
        if len(body) != length:
            self._record_wire({"method": "PUT", "key": key, "role": role, "status": 400, "error": "InvalidRequest"})
            self._send_bytes(handler, 400, _xml_error("InvalidRequest", "Short read on request body."))
            return

        # Required S3 protocol headers.
        has_none_match = if_none_match == "*" and if_match is None
        has_match = if_none_match is None and isinstance(if_match, str) and bool(if_match) and if_match != "*"
        if not (has_none_match or has_match):
            self._record_wire({"method": "PUT", "key": key, "role": role, "status": 400, "error": "InvalidRequest"})
            self._send_bytes(handler, 400, _xml_error("InvalidRequest", "Conditional header If-None-Match: * or If-Match: <etag> required."))
            return
        if storage_class != REQUIRED_STORAGE_CLASS:
            self._record_wire({"method": "PUT", "key": key, "role": role, "status": 400, "error": "InvalidStorageClass"})
            self._send_bytes(handler, 400, _xml_error("InvalidStorageClass", "Storage class must be STANDARD."))
            return
        if sse != REQUIRED_SSE:
            self._record_wire({"method": "PUT", "key": key, "role": role, "status": 400, "error": "InvalidRequest"})
            self._send_bytes(handler, 400, _xml_error("InvalidRequest", "SSE-KMS header aws:kms is required."))
            return
        if kms_key != self.kms_key_ref:
            self._record_wire({"method": "PUT", "key": key, "role": role, "status": 403, "error": "AccessDenied"})
            self._send_bytes(handler, 403, _xml_error("AccessDenied", "KMS key reference outside authorized scope."))
            return
        actual_checksum = sha256_b64(body)
        if not checksum_hdr or checksum_hdr != actual_checksum:
            self._record_wire({"method": "PUT", "key": key, "role": role, "status": 400, "error": "BadDigest"})
            self._send_bytes(handler, 400, _xml_error("BadDigest", "SHA-256 checksum header missing or mismatched."))
            return

        # Keep the actual validated request fields for both successes and faults.
        put_fields = {
            "method": "PUT", "role": role, "bucket": bucket, "key": key,
            "ifNoneMatch": if_none_match, "ifMatch": if_match,
            "checksumSha256": checksum_hdr, "storageClass": storage_class,
            "sse": sse, "kmsKeyRef": kms_key,
        }
        # Fault before commit: abrupt socket close with zero store mutation.
        pre_fault = self._consume_fault("PUT", relative, ("drop-before-commit",))
        if pre_fault is not None:
            self._record_wire(
                {
                    **put_fields,
                    "status": None,
                    "fault": "drop-before-commit",
                }
            )
            self._abort_socket(handler)
            return

        with self._lock:
            with self._db() as db:
                latest = db.execute(
                    "SELECT * FROM versions WHERE bucket = ? AND key = ? ORDER BY seq DESC LIMIT 1",
                    (self.bucket, key),
                ).fetchone()
                if has_none_match:
                    is_live_object = latest is not None and not bool(latest["is_delete_marker"])
                    is_dm = latest is not None and bool(latest["is_delete_marker"])
                    conflict_fault = (
                        self._consume_fault("PUT", relative, ("conflict-409", "conflict-412"))
                        if (is_live_object or is_dm)
                        else None
                    )
                    if is_live_object or (is_dm and conflict_fault is not None):
                        status_code = 409 if (conflict_fault is not None and conflict_fault.action == "conflict-409") else 412
                        error_code = "ConditionalRequestConflict" if status_code == 409 else "PreconditionFailed"
                        self._record_wire(
                            {
                                **put_fields,
                                "status": status_code,
                                "error": error_code,
                                "fault": conflict_fault.action if conflict_fault else None,
                                "againstDeleteMarker": bool(latest["is_delete_marker"]),
                            }
                        )
                        self._send_bytes(handler, status_code, _xml_error(error_code, "Object or delete marker conflict."))
                        return
                else:
                    if latest is None or bool(latest["is_delete_marker"]) or latest["etag"] != if_match:
                        conflict_fault = self._consume_fault("PUT", relative, ("conflict-409", "conflict-412"))
                        status_code = 409 if (conflict_fault is not None and conflict_fault.action == "conflict-409") else 412
                        error_code = "ConditionalRequestConflict" if status_code == 409 else "PreconditionFailed"
                        self._record_wire(
                            {
                                **put_fields,
                                "status": status_code,
                                "error": error_code,
                                "fault": conflict_fault.action if conflict_fault else None,
                                "againstDeleteMarker": bool(latest["is_delete_marker"]) if latest is not None else False,
                            }
                        )
                        self._send_bytes(handler, status_code, _xml_error(error_code, "Observed ETag does not match current version."))
                        return

                next_seq = (db.execute("SELECT COALESCE(MAX(seq), 0) FROM versions").fetchone()[0]) + 1
                version_id, etag = self._make_version_and_etag(next_seq, body)
                db.execute(
                    """INSERT INTO versions(bucket, key, version_id, etag, body, checksum_sha256,
                                            storage_class, sse, kms_key_ref, is_delete_marker)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)""",
                    (
                        self.bucket,
                        key,
                        version_id,
                        etag,
                        body,
                        actual_checksum,
                        storage_class,
                        sse,
                        kms_key,
                    ),
                )
            # Consume post-commit fault under self._lock to avoid races between concurrent PUTs,
            # then run any callback outside the lock so callbacks (e.g. takeover) do not deadlock.
            post_fault = self._consume_fault("PUT", relative, ("drop-after-commit", "bad-version-id"))

        if post_fault is not None and post_fault.action == "drop-after-commit":
            if callable(post_fault.after_commit_callback):
                post_fault.after_commit_callback()
            self._record_wire(
                {
                    **put_fields,
                    "status": None,
                    "committedVersionId": version_id,
                    "fault": "drop-after-commit",
                }
            )
            self._abort_socket(handler)
            return

        returned_version_id = post_fault.value if (post_fault is not None and post_fault.action == "bad-version-id") else version_id
        self._record_wire(
            {
                **put_fields,
                "status": 200,
                "versionId": returned_version_id,
                "etag": etag,
                "fault": post_fault.action if post_fault is not None else None,
            }
        )
        put_resp_headers = {
            "ETag": etag,
            "x-amz-version-id": returned_version_id if returned_version_id is not None else "",
            "x-amz-checksum-sha256": actual_checksum,
            "x-amz-server-side-encryption": sse,
            "x-amz-server-side-encryption-aws-kms-key-id": kms_key,
        }
        if storage_class != REQUIRED_STORAGE_CLASS:
            put_resp_headers["x-amz-storage-class"] = storage_class
        self._send_bytes(
            handler,
            200,
            b"",
            content_type="application/octet-stream",
            headers=put_resp_headers,
        )

    def _handle_get(self, handler: BaseHTTPRequestHandler) -> None:
        role = self._authenticate(handler)
        bucket, key, query = self._parse_target(handler.path)
        if role is None:
            self._record_wire({"method": "GET", "bucket": bucket, "key": key, "role": None, "status": 403, "error": "AccessDenied"})
            self._send_bytes(handler, 403, _xml_error("AccessDenied", "Missing or invalid capability token."))
            return
        if bucket != self.bucket:
            self._record_wire({"method": "GET", "bucket": bucket, "key": key, "role": role, "status": 403, "error": "AccessDenied"})
            self._send_bytes(handler, 403, _xml_error("AccessDenied", "Bucket outside authorized scope."))
            return
        if key is None and "versions" in query:
            self._handle_list_versions(handler, role, query)
            return
        if key is None or not key.startswith(self.prefix) or key == self.prefix:
            self._record_wire({"method": "GET", "bucket": bucket, "key": key, "role": role, "status": 403, "error": "AccessDenied"})
            self._send_bytes(handler, 403, _xml_error("AccessDenied", "Key outside authorized scope."))
            return

        requested_version = query.get("versionId", [None])[0]
        relative = key.removeprefix(self.prefix)
        with self._lock:
            with self._db(read_only=True) as db:
                if requested_version is not None:
                    row = db.execute(
                        "SELECT * FROM versions WHERE bucket = ? AND key = ? AND version_id = ?",
                        (self.bucket, key, requested_version),
                    ).fetchone()
                else:
                    row = db.execute(
                        "SELECT * FROM versions WHERE bucket = ? AND key = ? ORDER BY seq DESC LIMIT 1",
                        (self.bucket, key),
                    ).fetchone()

        if row is None:
            code = "NoSuchVersion" if requested_version is not None else "NoSuchKey"
            self._record_wire({"method": "GET", "key": key, "versionId": requested_version, "role": role, "status": 404, "error": code})
            self._send_bytes(handler, 404, _xml_error(code, "Requested object or version does not exist."))
            return

        if bool(row["is_delete_marker"]):
            status = 405 if requested_version is not None else 404
            code = "MethodNotAllowed" if requested_version is not None else "NoSuchKey"
            self._record_wire(
                {
                    "method": "GET",
                    "key": key,
                    "versionId": row["version_id"],
                    "role": role,
                    "status": status,
                    "error": code,
                    "deleteMarker": True,
                }
            )
            self._send_bytes(
                handler,
                status,
                _xml_error(code, "Target version is a delete marker."),
                headers={"x-amz-delete-marker": "true", "x-amz-version-id": row["version_id"]},
            )
            return

        body = bytes(row["body"])
        read_fault = self._consume_fault("GET", relative, ("corrupt-readback-body",))
        if read_fault is not None:
            body = body + b" "
        checksum_mode = (handler.headers.get("x-amz-checksum-mode") or "").upper()
        get_resp_headers = {
            "ETag": row["etag"],
            "x-amz-version-id": row["version_id"],
            "x-amz-server-side-encryption": row["sse"],
            "x-amz-server-side-encryption-aws-kms-key-id": row["kms_key_ref"],
        }
        if checksum_mode == "ENABLED":
            get_resp_headers["x-amz-checksum-sha256"] = row["checksum_sha256"]
        if row["storage_class"] != REQUIRED_STORAGE_CLASS:
            get_resp_headers["x-amz-storage-class"] = row["storage_class"]
        self._record_wire(
            {
                "method": "GET",
                "key": key,
                "versionId": row["version_id"],
                "role": role,
                "bucket": bucket,
                "requestedVersionId": requested_version,
                "bodySha256": sha256_hex(body),
                "checksumMode": checksum_mode or None,
                "status": 200,
                "etag": row["etag"],
                "fault": read_fault.action if read_fault is not None else None,
            }
        )
        self._send_bytes(
            handler,
            200,
            body,
            content_type="application/json",
            headers=get_resp_headers,
        )

    def _handle_list_versions(self, handler: BaseHTTPRequestHandler, role: str, query: dict[str, list[str]]) -> None:
        prefix = query.get("prefix", [""])[0]
        if not prefix.startswith(self.prefix):
            self._record_wire({"method": "LIST_VERSIONS", "prefix": prefix, "role": role, "status": 403, "error": "AccessDenied"})
            self._send_bytes(handler, 403, _xml_error("AccessDenied", "List prefix outside authorized scope."))
            return
        max_keys_raw = query.get("max-keys", [str(self.default_max_keys)])[0]
        try:
            max_keys = int(max_keys_raw)
        except ValueError:
            self._record_wire({"method": "LIST_VERSIONS", "prefix": prefix, "role": role, "status": 400, "error": "InvalidArgument"})
            self._send_bytes(handler, 400, _xml_error("InvalidArgument", "max-keys must be a positive integer."))
            return
        if max_keys <= 0 or max_keys > 1000:
            self._record_wire({"method": "LIST_VERSIONS", "prefix": prefix, "role": role, "status": 400, "error": "InvalidArgument"})
            self._send_bytes(handler, 400, _xml_error("InvalidArgument", "max-keys out of bounds."))
            return

        key_marker = query.get("key-marker", [""])[0]
        version_id_marker = query.get("version-id-marker", [""])[0]
        if version_id_marker and not key_marker:
            self._record_wire({"method": "LIST_VERSIONS", "prefix": prefix, "role": role, "status": 400, "error": "InvalidArgument"})
            self._send_bytes(handler, 400, _xml_error("InvalidArgument", "version-id-marker requires key-marker."))
            return

        with self._lock:
            with self._db(read_only=True) as db:
                latest_by_key = {
                    row["key"]: row["max_seq"]
                    for row in db.execute(
                        "SELECT key, MAX(seq) AS max_seq FROM versions WHERE bucket = ? AND substr(key, 1, ?) = ? GROUP BY key",
                        (self.bucket, len(prefix), prefix),
                    ).fetchall()
                }
                if key_marker:
                    if version_id_marker:
                        marker_row = db.execute(
                            "SELECT seq FROM versions WHERE bucket = ? AND key = ? AND version_id = ?",
                            (self.bucket, key_marker, version_id_marker),
                        ).fetchone()
                        if marker_row is None:
                            self._record_wire({"method": "LIST_VERSIONS", "prefix": prefix, "role": role, "status": 400, "error": "InvalidArgument"})
                            self._send_bytes(handler, 400, _xml_error("InvalidArgument", "Unknown version-id-marker."))
                            return
                        marker_seq = marker_row["seq"]
                        rows = db.execute(
                            """SELECT * FROM versions
                               WHERE bucket = ? AND substr(key, 1, ?) = ?
                                 AND (key > ? OR (key = ? AND seq < ?))
                               ORDER BY key ASC, seq DESC
                               LIMIT ?""",
                            (self.bucket, len(prefix), prefix, key_marker, key_marker, marker_seq, max_keys + 1),
                        ).fetchall()
                    else:
                        rows = db.execute(
                            """SELECT * FROM versions
                               WHERE bucket = ? AND substr(key, 1, ?) = ? AND key > ?
                               ORDER BY key ASC, seq DESC
                               LIMIT ?""",
                            (self.bucket, len(prefix), prefix, key_marker, max_keys + 1),
                        ).fetchall()
                else:
                    rows = db.execute(
                        """SELECT * FROM versions
                           WHERE bucket = ? AND substr(key, 1, ?) = ?
                           ORDER BY key ASC, seq DESC
                           LIMIT ?""",
                        (self.bucket, len(prefix), prefix, max_keys + 1),
                    ).fetchall()

        is_truncated = len(rows) > max_keys
        page = rows[:max_keys]
        list_fault = self._consume_fault("GET", None, ("truncate-list",))

        root = ET.Element("ListVersionsResult", xmlns=S3_XMLNS)
        ET.SubElement(root, "Name").text = self.bucket
        ET.SubElement(root, "Prefix").text = prefix
        ET.SubElement(root, "KeyMarker").text = key_marker
        ET.SubElement(root, "VersionIdMarker").text = version_id_marker
        ET.SubElement(root, "MaxKeys").text = str(max_keys)
        reported_truncated = True if list_fault is not None else is_truncated
        ET.SubElement(root, "IsTruncated").text = "true" if reported_truncated else "false"

        next_key_marker = ""
        next_version_id_marker = ""
        if reported_truncated and page and list_fault is None:
            next_key_marker = page[-1]["key"]
            next_version_id_marker = page[-1]["version_id"]
            ET.SubElement(root, "NextKeyMarker").text = next_key_marker
            ET.SubElement(root, "NextVersionIdMarker").text = next_version_id_marker

        for row in page:
            is_latest = "true" if latest_by_key.get(row["key"]) == row["seq"] else "false"
            if bool(row["is_delete_marker"]):
                dm = ET.SubElement(root, "DeleteMarker")
                ET.SubElement(dm, "Key").text = row["key"]
                ET.SubElement(dm, "VersionId").text = row["version_id"]
                ET.SubElement(dm, "IsLatest").text = is_latest
            else:
                ver = ET.SubElement(root, "Version")
                ET.SubElement(ver, "Key").text = row["key"]
                ET.SubElement(ver, "VersionId").text = row["version_id"]
                ET.SubElement(ver, "IsLatest").text = is_latest
                ET.SubElement(ver, "ETag").text = row["etag"]
                ET.SubElement(ver, "Size").text = str(len(row["body"]))
                ET.SubElement(ver, "StorageClass").text = row["storage_class"]

        payload = b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="utf-8")
        self._record_wire(
            {
                "method": "LIST_VERSIONS",
                "bucket": self.bucket,
                "prefix": prefix,
                "role": role,
                "maxKeys": max_keys,
                "keyMarker": key_marker,
                "versionIdMarker": version_id_marker,
                "isTruncated": reported_truncated,
                "nextKeyMarker": next_key_marker,
                "nextVersionIdMarker": next_version_id_marker,
                "returned": len(page),
                "status": 200,
                "fault": list_fault.action if list_fault is not None else None,
            }
        )
        self._send_bytes(handler, 200, payload, content_type="application/xml")

    def _handle_delete(self, handler: BaseHTTPRequestHandler) -> None:
        role = self._authenticate(handler)
        bucket, key, _ = self._parse_target(handler.path)
        if role != "fault-admin":
            self._record_wire({"method": "DELETE", "bucket": bucket, "key": key, "role": role, "status": 403, "error": "AccessDenied"})
            self._send_bytes(handler, 403, _xml_error("AccessDenied", "Operational roles have no DELETE permission."))
            return
        if bucket != self.bucket or key is None or not key.startswith(self.prefix) or key == self.prefix:
            self._record_wire({"method": "DELETE", "bucket": bucket, "key": key, "role": role, "status": 403, "error": "AccessDenied"})
            self._send_bytes(handler, 403, _xml_error("AccessDenied", "Delete key outside authorized scope."))
            return
        version_id = self._insert_delete_marker(key)
        self._record_wire(
            {
                "method": "DELETE",
                "bucket": bucket,
                "key": key,
                "role": role,
                "status": 204,
                "versionId": version_id,
            }
        )
        self._send_bytes(
            handler,
            204,
            b"",
            content_type="application/octet-stream",
            headers={"x-amz-delete-marker": "true", "x-amz-version-id": version_id},
        )

    @property
    def sockets_closed(self) -> bool:
        return not self._thread.is_alive() and self._server.drained

    def close(self) -> None:
        if self._closed:
            return
        self._server.shutdown()
        self._thread.join()
        self._server.drain()
        if not self.sockets_closed:
            raise RuntimeError("fixture-teardown-incomplete")
        if self._owns_dir:
            shutil.rmtree(self._dir)
        else:
            self.db_path.unlink(missing_ok=True)
        self._closed = True
