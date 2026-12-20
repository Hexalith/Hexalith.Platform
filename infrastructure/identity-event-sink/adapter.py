"""Pure-Python stdlib S3 wire-protocol adapter, fenced checkpoint publisher, and observer.

Mirrors Story 4.29's immutable event/generation and fenced head-lineage protocol
over real path-style S3 HTTP/XML semantics without vendor SDKs (C1). Automatic
write retries are disabled (sdkWriteRetries=0). ETags act strictly as conditional
validators while content integrity is bound to explicit SHA-256 digests.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass
import hashlib
import http.client
import json
import math
import re
from urllib.parse import quote, urlencode, urlsplit
from uuid import uuid4
import xml.etree.ElementTree as ET


AUTH_SCHEME = "HexalithFixture-Cap"
REQUIRED_STORAGE_CLASS = "STANDARD"
REQUIRED_SSE = "aws:kms"
S3_NS = "{http://s3.amazonaws.com/doc/2006-03-01/}"
MAX_RECORDS = 256
MAX_VERSIONS = MAX_RECORDS * 8

HEAD_FIELDS = {"revision", "previousHead", "fence", "generation", "sourceScope"}
GENERATION_FIELDS = {"preparedAt", "fence", "predecessor", "cut", "members"}
GENESIS = {
    "revision": 0,
    "previousHead": None,
    "fence": {"epoch": 0, "owner": None},
    "generation": None,
}
KNOWN_REFUSAL_STATUSES = frozenset({400, 401, 403, 404, 405, 411, 413, 415})
KNOWN_S3_ERROR_CODES = frozenset(
    {
        "AccessDenied",
        "BadDigest",
        "ConditionalRequestConflict",
        "InvalidArgument",
        "InvalidRequest",
        "InvalidStorageClass",
        "MalformedErrorXml",
        "MethodNotAllowed",
        "MissingContentLength",
        "NoSuchBucket",
        "NoSuchKey",
        "NoSuchVersion",
        "PreconditionFailed",
        "UnknownError",
    }
)


class Refused(Exception):
    """Fail-closed refusal when evidence or preconditions cannot prove progress."""


class Conflict(Refused):
    """S3 rejected a conditional PUT with 412 PreconditionFailed or 409 ConditionalRequestConflict."""

    def __init__(self, reason: str, *, status: int | None = None, code: str | None = None):
        super().__init__(reason)
        self.status = status
        self.code = code


class Uncertain(Refused):
    """PUT outcome is unprovable because the response was lost or ambiguous."""


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise Refused(reason)


def encode(value: object) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def raw_digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def prefixed_digest(data: bytes) -> str:
    return "sha256:" + raw_digest(data)


def sha256_b64(data: bytes) -> str:
    return base64.b64encode(hashlib.sha256(data).digest()).decode("ascii")


def identifier(value: object) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", value) is not None


def namespace(run: str, attempt: str) -> str:
    require(identifier(run) and identifier(attempt), "invalid-attempt-scope")
    return f"hx419/{run}/{attempt}/"


def event_object(prefix: str, key: str) -> str:
    require(
        isinstance(prefix, str)
        and prefix.endswith("/")
        and isinstance(key, str)
        and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", key) is not None,
        "invalid-event-key",
    )
    return prefix + "events/" + key + ".json"


def generation_object(prefix: str, body: bytes) -> str:
    return prefix + "generations/" + raw_digest(body) + ".json"


def _is_valid_immutable_relative_key(relative: str) -> bool:
    for folder in ("events/", "generations/"):
        if relative.startswith(folder):
            leaf = relative.removeprefix(folder)
            return bool(leaf) and "/" not in leaf and leaf not in (".", "..")
    return False


def _valid_header_value(value: object, *, forbid_chars: str = "") -> bool:
    return (
        isinstance(value, str)
        and bool(value)
        and all(33 <= ord(ch) <= 126 and ch not in forbid_chars for ch in value)
    )


def _resolve_response_storage_class(resp_headers: dict[str, str], expected: str) -> str:
    if "x-amz-storage-class" not in resp_headers:
        return REQUIRED_STORAGE_CLASS if expected == REQUIRED_STORAGE_CLASS else ""
    return resp_headers["x-amz-storage-class"]


def _valid_version_id(value: object) -> bool:
    return isinstance(value, str) and bool(value) and value == value.strip() and value != "null"


def _parse_s3_error(raw: bytes) -> tuple[str, str]:
    if not raw:
        return "UnknownError", ""
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return "MalformedErrorXml", ""
    raw_code = root.findtext("Code") or root.findtext(f"{S3_NS}Code") or "UnknownError"
    code = raw_code if raw_code in KNOWN_S3_ERROR_CODES else "UnknownError"
    message = root.findtext("Message") or root.findtext(f"{S3_NS}Message") or ""
    return code, message


def _parse_loopback_endpoint(endpoint: str) -> tuple[str, int]:
    require(isinstance(endpoint, str) and bool(endpoint), "foreign-endpoint-refused")
    try:
        parsed = urlsplit(endpoint)
        port = parsed.port
    except ValueError as exc:
        raise Refused("foreign-endpoint-refused") from exc
    require(
        parsed.scheme == "http"
        and parsed.hostname == "127.0.0.1"
        and port is not None
        and 1 <= port <= 65535
        and parsed.username is None
        and parsed.password is None
        and parsed.path in ("", "/")
        and not parsed.query
        and not parsed.fragment,
        "foreign-endpoint-refused",
    )
    return "127.0.0.1", int(port)


@dataclass(frozen=True)
class S3TargetScope:
    """Immutable pre-contact isolation guard binding one disposable loopback fixture."""

    endpoint: str
    bucket: str
    prefix: str
    kms_key_ref: str
    expected_port: int | None = None
    storage_class: str = REQUIRED_STORAGE_CLASS
    sse: str = REQUIRED_SSE
    sdk_write_retries: int = 0

    def __post_init__(self) -> None:
        host, port = _parse_loopback_endpoint(self.endpoint)
        require(self.endpoint == f"http://{host}:{port}", "foreign-endpoint-refused")
        if self.expected_port is not None:
            require(type(self.expected_port) is int and port == self.expected_port, "foreign-port-refused")
        require(identifier(self.bucket), "bucket-out-of-scope")
        parts = self.prefix.split("/") if isinstance(self.prefix, str) else []
        require(
            isinstance(self.prefix, str)
            and len(parts) == 4
            and parts[0] == "hx419"
            and identifier(parts[1])
            and identifier(parts[2])
            and parts[3] == "",
            "prefix-out-of-scope",
        )
        require(_valid_header_value(self.kms_key_ref), "kms-key-ref-invalid")
        require(self.storage_class == REQUIRED_STORAGE_CLASS, "storage-class-invalid")
        require(self.sse == REQUIRED_SSE, "sse-mode-invalid")
        require(type(self.sdk_write_retries) is int and self.sdk_write_retries == 0, "write-retries-must-be-zero")

    @property
    def host(self) -> str:
        return "127.0.0.1"

    @property
    def port(self) -> int:
        return _parse_loopback_endpoint(self.endpoint)[1]

    def require_target(self, *, endpoint: str | None = None, bucket: str | None = None, key: str | None = None) -> None:
        if endpoint is not None:
            _parse_loopback_endpoint(endpoint)
            require(endpoint == self.endpoint, "foreign-endpoint-refused")
        if bucket is not None:
            require(bucket == self.bucket, "bucket-out-of-scope")
        if key is not None:
            require(
                isinstance(key, str)
                and key.startswith(self.prefix)
                and key != self.prefix
                and ".." not in key.split("/"),
                "object-out-of-scope",
            )


@dataclass(frozen=True)
class Version:
    key: str
    version: str
    etag: str
    body: bytes | None
    checksum_sha256: str | None = None
    storage_class: str | None = None
    sse: str | None = None
    kms_key_ref: str | None = None

    def reference(self) -> dict[str, str]:
        require(self.body is not None and _valid_version_id(self.version), "invalid-version-receipt")
        return {"key": self.key, "version": self.version, "sha256": raw_digest(self.body)}

    def inventory_entry(self) -> dict[str, object]:
        return {
            "key": self.key,
            "version": self.version,
            "etag": self.etag,
            "deleted": self.body is None,
        }


class _S3RoleClient:
    """Stdlib http.client path-style S3 client bound to one scope and capability role."""

    def __init__(self, scope: S3TargetScope, *, role: str, token: str, timeout: float = 5.0) -> None:
        require(isinstance(scope, S3TargetScope), "invalid-target-scope")
        require(identifier(role), "invalid-role")
        require(_valid_header_value(token, forbid_chars=",="), "invalid-token")
        require(
            not isinstance(timeout, bool) and isinstance(timeout, (int, float)) and math.isfinite(timeout) and timeout > 0,
            "invalid-timeout",
        )
        self.scope = scope
        self.prefix = scope.prefix
        self.role = role
        self._token = token
        self._timeout = float(timeout)

    def _auth_headers(self) -> dict[str, str]:
        return {"Authorization": f"{AUTH_SCHEME} role={self.role},token={self._token}"}

    def _request(
        self,
        method: str,
        path: str,
        *,
        body: bytes = b"",
        headers: dict[str, str] | None = None,
        endpoint: str | None = None,
        bucket: str | None = None,
    ) -> tuple[int, dict[str, str], bytes]:
        # Pre-contact isolation guard: fail closed before opening any socket.
        self.scope.require_target(endpoint=endpoint, bucket=bucket)
        req_headers = self._auth_headers()
        if headers:
            req_headers.update(headers)
        if body or method in ("PUT", "POST"):
            req_headers["Content-Length"] = str(len(body))
        conn = http.client.HTTPConnection(self.scope.host, self.scope.port, timeout=self._timeout)
        try:
            conn.request(method, path, body=body if body else None, headers=req_headers)
            response = conn.getresponse()
            raw = response.read()
            resp_headers: dict[str, str] = {}
            for k, v in response.getheaders():
                lk = k.lower()
                if lk in resp_headers:
                    raise Uncertain("duplicate-http-header")
                resp_headers[lk] = v
            if "content-length" in resp_headers:
                cl_raw = resp_headers["content-length"].strip()
                if not (cl_raw.isascii() and cl_raw.isdigit()):
                    raise Uncertain("invalid-content-length")
                declared = int(cl_raw)
                if declared != len(raw):
                    raise Uncertain("truncated-http-body")
            return response.status, resp_headers, raw
        finally:
            conn.close()

    def _object_path(self, key: str, *, version: str | None = None) -> str:
        encoded_key = quote(key, safe="/-._~")
        base = f"/{quote(self.scope.bucket, safe='')}/{encoded_key}"
        if version is not None:
            return base + "?" + urlencode({"versionId": version})
        return base

    def get(
        self,
        key: str,
        *,
        version: str | None = None,
        endpoint: str | None = None,
        bucket: str | None = None,
    ) -> Version | None:
        self.scope.require_target(endpoint=endpoint, bucket=bucket, key=key)
        if version is not None:
            require(_valid_version_id(version), "invalid-version-reference")
        try:
            status, headers, raw = self._request(
                "GET",
                self._object_path(key, version=version),
                headers={"x-amz-checksum-mode": "ENABLED"},
                endpoint=endpoint,
                bucket=bucket,
            )
        except (http.client.HTTPException, OSError) as exc:
            raise Uncertain("read-transport-error") from exc

        is_delete_marker = headers.get("x-amz-delete-marker", "").lower() == "true"
        if status == 404:
            if is_delete_marker:
                vid = headers.get("x-amz-version-id", "")
                require(_valid_version_id(vid), "invalid-version-receipt")
                if version is not None:
                    require(vid == version, "exact-version-mismatch")
                return Version(key=key, version=vid, etag="", body=None)
            code, _ = _parse_s3_error(raw)
            if code in ("NoSuchKey", "NoSuchVersion"):
                return None
            raise Refused(f"http-404-{code}")
        if status == 405 and is_delete_marker:
            vid = headers.get("x-amz-version-id", "")
            require(_valid_version_id(vid), "invalid-version-receipt")
            if version is not None:
                require(vid == version, "exact-version-mismatch")
            return Version(key=key, version=vid, etag="", body=None)
        if status != 200:
            code, _ = _parse_s3_error(raw)
            if status in KNOWN_REFUSAL_STATUSES:
                raise Refused(f"http-{status}-{code}")
            raise Uncertain(f"http-{status}-{code}")

        require(not is_delete_marker, "delete-marker-conflict")
        vid = headers.get("x-amz-version-id", "")
        require(_valid_version_id(vid), "invalid-version-receipt")
        if version is not None:
            require(vid == version, "exact-version-mismatch")
        etag = headers.get("etag", "")
        require(bool(etag), "missing-etag")
        checksum = headers.get("x-amz-checksum-sha256", "")
        require(checksum == sha256_b64(raw), "readback-checksum-mismatch")
        storage_class = _resolve_response_storage_class(headers, self.scope.storage_class)
        sse = headers.get("x-amz-server-side-encryption", "")
        kms_ref = headers.get("x-amz-server-side-encryption-aws-kms-key-id", "")
        require(storage_class == self.scope.storage_class, "storage-class-mismatch")
        require(sse == self.scope.sse and kms_ref == self.scope.kms_key_ref, "sse-kms-mismatch")
        return Version(
            key=key,
            version=vid,
            etag=etag,
            body=raw,
            checksum_sha256=checksum,
            storage_class=storage_class,
            sse=sse,
            kms_key_ref=kms_ref,
        )

    def inventory_pages(
        self,
        *,
        for_key: str | None = None,
        max_keys: int | None = None,
        endpoint: str | None = None,
        bucket: str | None = None,
    ) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
        """Walk ListObjectVersions across NextKeyMarker and NextVersionIdMarker."""
        self.scope.require_target(endpoint=endpoint, bucket=bucket)
        list_prefix = self.scope.prefix if for_key is None else for_key
        if for_key is not None:
            self.scope.require_target(key=for_key)
        if max_keys is not None:
            require(type(max_keys) is int and 1 <= max_keys <= 1000, "invalid-max-keys")

        entries: list[dict[str, object]] = []
        pages: list[dict[str, object]] = []
        key_marker = ""
        version_id_marker = ""
        seen_markers: set[tuple[str, str]] = set()
        seen_entries: set[tuple[str, str]] = set()
        previous_key = ""

        while True:
            require(len(pages) < MAX_VERSIONS, "inventory-budget-exhausted")
            params: list[tuple[str, str]] = [("versions", ""), ("prefix", list_prefix)]
            if max_keys is not None:
                params.append(("max-keys", str(max_keys)))
            if key_marker:
                params.append(("key-marker", key_marker))
            if version_id_marker:
                params.append(("version-id-marker", version_id_marker))
            path = f"/{quote(self.scope.bucket, safe='')}?{urlencode(params)}"
            try:
                status, _, raw = self._request("GET", path, endpoint=endpoint, bucket=bucket)
            except (http.client.HTTPException, OSError) as exc:
                raise Uncertain("inventory-transport-error") from exc
            if status != 200:
                code, _ = _parse_s3_error(raw)
                if status in KNOWN_REFUSAL_STATUSES:
                    raise Refused(f"http-{status}-{code}")
                raise Uncertain(f"http-{status}-{code}")

            try:
                root = ET.fromstring(raw)
            except ET.ParseError as exc:
                raise Refused("inventory-xml-invalid") from exc

            require(root.tag in ("ListVersionsResult", f"{S3_NS}ListVersionsResult"), "inventory-xml-invalid")

            def _text(elem: ET.Element, tag: str) -> str:
                nodes = elem.findall(f"{S3_NS}{tag}") + elem.findall(tag)
                require(len(nodes) <= 1, "inventory-xml-invalid")
                return (nodes[0].text or "") if nodes else ""

            require(_text(root, "Name") == self.scope.bucket, "inventory-xml-invalid")
            require(_text(root, "Prefix") == list_prefix, "inventory-xml-invalid")
            is_truncated_raw = _text(root, "IsTruncated").lower()
            require(is_truncated_raw in ("true", "false"), "inventory-xml-invalid")
            is_truncated = is_truncated_raw == "true"
            next_key_marker = _text(root, "NextKeyMarker")
            next_version_id_marker = _text(root, "NextVersionIdMarker")

            page_entries: list[dict[str, object]] = []
            boundary = None
            for child in list(root):
                tag = child.tag.removeprefix(S3_NS)
                if tag not in ("Version", "DeleteMarker"):
                    continue
                k = _text(child, "Key")
                vid = _text(child, "VersionId")
                is_latest_raw = _text(child, "IsLatest").lower()
                self.scope.require_target(key=k)
                require(k.startswith(list_prefix), "object-out-of-scope")
                require(_valid_version_id(vid), "invalid-version-receipt")
                require(is_latest_raw in ("true", "false"), "inventory-xml-invalid")
                require((k, vid) not in seen_entries, "inventory-duplicate-version")
                seen_entries.add((k, vid))
                require(len(seen_entries) <= MAX_VERSIONS, "inventory-budget-exhausted")
                require(k >= previous_key, "inventory-pagination-invalid")
                is_latest = is_latest_raw == "true"
                require(is_latest == (k != previous_key), "inventory-xml-invalid")
                previous_key = k
                boundary = (k, vid)
                if tag == "Version":
                    etag = _text(child, "ETag")
                    storage_class = _text(child, "StorageClass")
                    require(bool(etag), "missing-etag")
                    require(storage_class == self.scope.storage_class, "storage-class-mismatch")
                    item: dict[str, object] = {
                        "key": k,
                        "version": vid,
                        "etag": etag,
                        "deleted": False,
                        "isLatest": is_latest,
                    }
                else:
                    item = {
                        "key": k,
                        "version": vid,
                        "etag": "",
                        "deleted": True,
                        "isLatest": is_latest,
                    }
                if for_key is not None and k != for_key:
                    continue
                page_entries.append(item)
                entries.append(item)
                require(len(entries) <= MAX_VERSIONS, "inventory-budget-exhausted")

            pages.append(
                {
                    "keyMarker": key_marker,
                    "versionIdMarker": version_id_marker,
                    "isTruncated": is_truncated,
                    "nextKeyMarker": next_key_marker,
                    "nextVersionIdMarker": next_version_id_marker,
                    "count": len(page_entries),
                }
            )

            require(_text(root, "KeyMarker") == key_marker
                    and _text(root, "VersionIdMarker") == version_id_marker, "inventory-pagination-invalid")
            if not is_truncated:
                require(not next_key_marker and not next_version_id_marker, "inventory-pagination-invalid")
                require(not key_marker or boundary is not None, "inventory-pagination-truncated")
                break
            require(
                boundary == (next_key_marker, next_version_id_marker),
                "inventory-pagination-truncated",
            )
            cursor = (next_key_marker, next_version_id_marker)
            require(cursor not in seen_markers, "inventory-pagination-stalled")
            seen_markers.add(cursor)
            key_marker, version_id_marker = cursor

        return entries, pages

    def inventory(
        self,
        *,
        for_key: str | None = None,
        max_keys: int | None = None,
        endpoint: str | None = None,
        bucket: str | None = None,
    ) -> list[dict[str, object]]:
        entries, _ = self.inventory_pages(for_key=for_key, max_keys=max_keys, endpoint=endpoint, bucket=bucket)
        return entries

    def _put_once(
        self,
        key: str,
        body: bytes,
        *,
        if_none_match: str | None = None,
        if_match: str | None = None,
        endpoint: str | None = None,
        bucket: str | None = None,
    ) -> Version:
        """Issue exactly ONE conditional PutObject with sdkWriteRetries=0."""
        self.scope.require_target(endpoint=endpoint, bucket=bucket, key=key)
        require(isinstance(body, (bytes, bytearray)), "invalid-body")
        payload = bytes(body)
        has_none_match = if_none_match == "*" and if_match is None
        has_match = if_none_match is None and _valid_header_value(if_match) and if_match != "*"
        require(has_none_match or has_match, "conditional-put-required")

        checksum = sha256_b64(payload)
        headers = {
            "Content-Type": "application/json",
            "x-amz-checksum-sha256": checksum,
            "x-amz-storage-class": self.scope.storage_class,
            "x-amz-server-side-encryption": self.scope.sse,
            "x-amz-server-side-encryption-aws-kms-key-id": self.scope.kms_key_ref,
        }
        if has_none_match:
            headers["If-None-Match"] = "*"
        else:
            headers["If-Match"] = str(if_match)

        try:
            status, resp_headers, raw = self._request(
                "PUT",
                self._object_path(key),
                body=payload,
                headers=headers,
                endpoint=endpoint,
                bucket=bucket,
            )
        except (http.client.HTTPException, OSError) as exc:
            raise Uncertain("write-outcome-uncertain") from exc

        if status == 200:
            vid = resp_headers.get("x-amz-version-id", "")
            require(_valid_version_id(vid), "invalid-version-receipt")
            etag = resp_headers.get("etag", "")
            require(bool(etag), "missing-etag")
            resp_checksum = resp_headers.get("x-amz-checksum-sha256", "")
            require(resp_checksum == checksum, "put-checksum-mismatch")
            resp_storage_class = _resolve_response_storage_class(resp_headers, self.scope.storage_class)
            require(resp_storage_class == self.scope.storage_class, "storage-class-mismatch")
            require(
                resp_headers.get("x-amz-server-side-encryption", "") == self.scope.sse
                and resp_headers.get("x-amz-server-side-encryption-aws-kms-key-id", "") == self.scope.kms_key_ref,
                "sse-kms-mismatch",
            )
            return Version(
                key=key,
                version=vid,
                etag=etag,
                body=payload,
                checksum_sha256=checksum,
                storage_class=resp_storage_class,
                sse=self.scope.sse,
                kms_key_ref=self.scope.kms_key_ref,
            )

        code, _ = _parse_s3_error(raw)
        if status == 412 or (status == 409 and code == "ConditionalRequestConflict"):
            raise Conflict("conditional-conflict", status=status, code=code)
        if status in KNOWN_REFUSAL_STATUSES:
            raise Refused(f"http-{status}-{code}")
        raise Uncertain(f"unexpected-put-status-{status}")


class S3ReadOnlyObserver(_S3RoleClient):
    """Read-only S3 observer capability: GetObject and ListObjectVersions only."""

    def __init__(self, scope: S3TargetScope, *, token: str, timeout: float = 5.0) -> None:
        super().__init__(scope, role="read-only-observer", token=token, timeout=timeout)

    def _put_once(self, *args: object, **kwargs: object) -> Version:
        raise Refused("observer-read-only")

    def put(self, *args: object, **kwargs: object) -> None:
        raise Refused("observer-read-only")

    def delete(self, *args: object, **kwargs: object) -> None:
        raise Refused("observer-read-only")


class S3ObjectWriter(_S3RoleClient):
    """Immutable object-writer capability: If-None-Match: * on events/* and generations/* only."""

    def __init__(self, scope: S3TargetScope, *, token: str, timeout: float = 5.0) -> None:
        super().__init__(scope, role="object-writer", token=token, timeout=timeout)

    def put_immutable(
        self,
        key: str,
        body: bytes,
        *,
        endpoint: str | None = None,
        bucket: str | None = None,
    ) -> Version:
        self.scope.require_target(endpoint=endpoint, bucket=bucket, key=key)
        relative = key.removeprefix(self.scope.prefix)
        require(_is_valid_immutable_relative_key(relative), "immutable-writer-scope")
        return self._put_once(key, body, if_none_match="*", endpoint=endpoint, bucket=bucket)


class S3HeadPublisherClient(_S3RoleClient):
    """Sole head-publisher capability: conditional PUT on head.json only."""

    def __init__(self, scope: S3TargetScope, *, token: str, timeout: float = 5.0) -> None:
        super().__init__(scope, role="head-publisher", token=token, timeout=timeout)

    def put_head_genesis(
        self,
        body: bytes,
        *,
        key: str | None = None,
        endpoint: str | None = None,
        bucket: str | None = None,
    ) -> Version:
        target_key = self.scope.prefix + "head.json" if key is None else key
        self.scope.require_target(endpoint=endpoint, bucket=bucket, key=target_key)
        require(target_key.removeprefix(self.scope.prefix) == "head.json", "head-writer-scope")
        return self._put_once(target_key, body, if_none_match="*", endpoint=endpoint, bucket=bucket)

    def put_head_cas(
        self,
        body: bytes,
        *,
        if_match: str,
        key: str | None = None,
        endpoint: str | None = None,
        bucket: str | None = None,
    ) -> Version:
        target_key = self.scope.prefix + "head.json" if key is None else key
        self.scope.require_target(endpoint=endpoint, bucket=bucket, key=target_key)
        require(target_key.removeprefix(self.scope.prefix) == "head.json", "head-writer-scope")
        return self._put_once(target_key, body, if_match=if_match, endpoint=endpoint, bucket=bucket)


def read_exact(reader, reference: dict[str, str]) -> Version:
    require(
        isinstance(reference, dict)
        and reference.keys() == {"key", "version", "sha256"}
        and all(isinstance(value, str) and bool(value) for value in reference.values())
        and _valid_version_id(reference["version"]),
        "invalid-version-reference",
    )
    result = reader.get(reference["key"], version=reference["version"])
    require(result is not None and result.body is not None and result.reference() == reference, "exact-version-mismatch")
    return result


def require_unique_version(reader, version: Version, *, max_keys: int | None = None) -> None:
    listed = reader.inventory(for_key=version.key, max_keys=max_keys)
    require(all(not entry["deleted"] for entry in listed), "delete-marker-conflict")
    require(len(listed) == 1, "immutable-version-conflict")
    entry = listed[0]
    expected = version.inventory_entry()
    require(
        entry["key"] == expected["key"]
        and entry["version"] == expected["version"]
        and entry["etag"] == expected["etag"]
        and entry["deleted"] is False,
        "immutable-version-conflict",
    )


def create_immutable(reader, writer: S3ObjectWriter, key: str, body: bytes, *, max_keys: int | None = None) -> dict[str, str]:
    """Create an immutable object once (sdkWriteRetries=0) and reconcile via exact version readback."""
    try:
        receipt = writer.put_immutable(key, body)
    except (Conflict, Uncertain) as exc:
        try:
            listed = reader.inventory(for_key=key, max_keys=max_keys)
        except Uncertain as inv_exc:
            raise Uncertain("immutable-write-unresolved") from inv_exc
        if any(entry["deleted"] for entry in listed):
            raise Refused("delete-marker-conflict") from exc
        if not listed:
            raise Uncertain("immutable-write-unresolved") from exc
        if len(listed) != 1:
            raise Refused("immutable-version-conflict") from exc
        sole = listed[0]
        try:
            receipt = reader.get(key, version=str(sole["version"]))
        except Uncertain as get_exc:
            raise Uncertain("immutable-write-unresolved") from get_exc
        if receipt is None:
            raise Uncertain("immutable-write-unresolved") from exc
        if receipt.body is None:
            raise Refused("delete-marker-conflict") from exc
        require(
            receipt.key == key
            and receipt.etag == sole["etag"]
            and receipt.body == body
            and raw_digest(receipt.body) == raw_digest(body),
            "immutable-content-conflict",
        )
        return receipt.reference()

    require(receipt.key == key and receipt.body == body, "immutable-content-conflict")
    require_unique_version(reader, receipt, max_keys=max_keys)
    verified = read_exact(reader, receipt.reference())
    return verified.reference()


def document(version: Version | None, fields: set[str]) -> dict:
    require(version is not None and version.body is not None, "checkpoint-missing")

    def _reject_constant(_token: str) -> object:
        raise ValueError("non-finite-constant")

    try:
        body = json.loads(version.body.decode("ascii"), parse_constant=_reject_constant)
        canonical = encode(body)
    except (ValueError, UnicodeError, TypeError, RecursionError) as exc:
        raise Refused("checkpoint-invalid") from exc
    require(isinstance(body, dict) and body.keys() == fields and canonical == version.body, "checkpoint-invalid")
    return body


def read_generation(reader, prefix: str, reference: dict[str, str], *, unique: bool = False, max_keys: int | None = None) -> dict:
    version = read_exact(reader, reference)
    require(version.key.startswith(prefix + "generations/"), "generation-out-of-scope")
    require(version.key == generation_object(prefix, version.body), "generation-key-mismatch")
    if unique:
        require_unique_version(reader, version, max_keys=max_keys)
    return document(version, GENERATION_FIELDS)


def verify_successor(previous: dict | None, generation: dict) -> None:
    cut = generation["cut"]
    require(
        isinstance(cut, dict) and type(cut.get("horizon")) is int and isinstance(cut.get("scope"), dict),
        "checkpoint-cut-mismatch",
    )
    if previous is None:
        require(cut["horizon"] == 0, "checkpoint-cut-mismatch")
    else:
        old_cut = previous["cut"]
        require(
            cut["horizon"] == old_cut["horizon"] + 1 and cut["scope"] == old_cut["scope"],
            "checkpoint-cut-mismatch",
        )


def verify_members(reader, prefix: str, generation: dict, records: dict[str, dict], *, unique: bool = False, max_keys: int | None = None) -> None:
    members = generation["members"]
    require(isinstance(members, dict) and members.keys() == records.keys(), "checkpoint-membership-mismatch")
    for key, event in records.items():
        reference = members[key]
        require(isinstance(reference, dict) and reference.get("key") == event_object(prefix, key), "checkpoint-event-key-mismatch")
        version = read_exact(reader, reference)
        require(version.body == encode(event), "checkpoint-event-content-mismatch")
        if unique:
            require_unique_version(reader, version, max_keys=max_keys)


def head_history(reader, prefix: str, latest: Version | None) -> list[tuple[Version, dict]]:
    """Follow exact prior head versions back to genesis and validate every fence transition."""
    head_key = prefix + "head.json"
    if latest is None:
        raise Refused("head-missing")
    require(latest.body is not None, "delete-marker-conflict")
    version: Version | None = latest
    chain: list[tuple[Version, dict]] = []
    seen: set[str] = set()
    while version is not None:
        version.reference()
        require(version.key == head_key and version.version not in seen, "head-lineage-invalid")
        seen.add(version.version)
        require(len(seen) <= MAX_RECORDS * 4, "head-history-budget-exhausted")
        head = document(version, HEAD_FIELDS)
        chain.append((version, head))
        previous = head["previousHead"]
        if previous is None:
            scope = head["sourceScope"]
            genesis_fence = head["fence"]
            require(
                type(head["revision"]) is int
                and head["revision"] == 0
                and isinstance(genesis_fence, dict)
                and genesis_fence.keys() == {"epoch", "owner"}
                and type(genesis_fence["epoch"]) is int
                and genesis_fence["epoch"] == 0
                and genesis_fence["owner"] is None
                and head == {**GENESIS, "sourceScope": scope}
                and isinstance(scope, dict)
                and scope.keys() == {"instance", "realm", "epoch", "baseline"}
                and all(identifier(val) for val in scope.values()),
                "head-genesis-invalid",
            )
            break
        require(isinstance(previous, dict) and previous.get("key") == head_key, "head-lineage-invalid")
        version = read_exact(reader, previous)
    require(bool(chain), "head-missing")
    chain.reverse()
    prior_generation: dict | None = None
    seen_owners: set[str] = set()
    for (_, before), (_, after) in zip(chain, chain[1:]):
        require(
            after["sourceScope"] == before["sourceScope"]
            and type(after["revision"]) is int
            and after["revision"] == before["revision"] + 1,
            "head-revision-regressed",
        )
        fence = after["fence"]
        require(
            isinstance(fence, dict)
            and fence.keys() == {"epoch", "owner"}
            and type(fence["epoch"]) is int
            and identifier(fence["owner"]),
            "invalid-writer-fence",
        )
        if after["generation"] == before["generation"]:
            require(
                fence["epoch"] == before["fence"]["epoch"] + 1
                and fence["owner"] != before["fence"]["owner"]
                and fence["owner"] not in seen_owners,
                "invalid-takeover",
            )
            seen_owners.add(str(fence["owner"]))
        else:
            require(
                fence == before["fence"] and fence["epoch"] > 0 and after["generation"] is not None,
                "invalid-publication",
            )
            generation = read_generation(reader, prefix, after["generation"])
            require(
                encode(generation["fence"]) == encode(fence)
                and generation["predecessor"] == before["generation"]
                and generation["preparedAt"] == after["previousHead"],
                "generation-lineage-invalid",
            )
            verify_successor(prior_generation, generation)
            require(generation["cut"]["scope"] == after["sourceScope"], "source-reset-or-retention-loss")
            prior_generation = generation
    return chain


class S3CheckpointPublisher:
    """Sole component authorized to create genesis and update head.json via If-Match CAS."""

    def __init__(
        self,
        head_client: S3HeadPublisherClient,
        source_scope: dict[str, str],
        *,
        max_keys: int | None = None,
    ) -> None:
        self.client = head_client
        self.source_scope = dict(source_scope)
        self.prefix = head_client.prefix
        self.key = self.prefix + "head.json"
        self.max_keys = max_keys

    def initialize(self) -> dict[str, str]:
        """Provision genesis head.json once on an empty prefix via If-None-Match: *."""
        require(
            isinstance(self.source_scope, dict)
            and self.source_scope.keys() == {"instance", "realm", "epoch", "baseline"}
            and all(identifier(val) for val in self.source_scope.values()),
            "head-genesis-invalid",
        )
        existing = self.client.get(self.key)
        if existing is not None:
            raise Refused("cannot-reinitialize-existing-head")
        require(not self.client.inventory(max_keys=self.max_keys), "cannot-reinitialize-nonempty-attempt")
        genesis_bytes = encode({**GENESIS, "sourceScope": self.source_scope})
        try:
            receipt = self.client.put_head_genesis(genesis_bytes)
        except Conflict as exc:
            raise Refused("cannot-reinitialize-existing-head") from exc
        except Uncertain as exc:
            try:
                history = self.history()
            except Refused as hist_exc:
                raise Uncertain("genesis-write-unresolved") from hist_exc
            if history[0][0].body != genesis_bytes:
                raise Uncertain("genesis-write-unresolved") from exc
            return history[0][0].reference()
        require(receipt.key == self.key and receipt.body == genesis_bytes, "head-receipt-mismatch")
        self.history()
        return read_exact(self.client, receipt.reference()).reference()

    def history(self) -> list[tuple[Version, dict]]:
        latest = self.client.get(self.key)
        chain = head_history(self.client, self.prefix, latest)
        require(chain[0][1]["sourceScope"] == self.source_scope, "source-reset-or-retention-loss")
        expected_versions = {entry.version: entry.inventory_entry() for entry, _ in chain}
        listed = self.client.inventory(for_key=self.key, max_keys=self.max_keys)
        for row in listed:
            require(not row["deleted"], "delete-marker-conflict")
            normalized = {
                "key": row["key"],
                "version": row["version"],
                "etag": row["etag"],
                "deleted": row["deleted"],
            }
            require(expected_versions.pop(str(row["version"]), None) == normalized, "head-version-unexplained")
        require(not expected_versions, "head-version-unexplained")
        return chain

    def _cas(self, previous: Version, body: dict) -> dict[str, str]:
        require(body["revision"] < MAX_RECORDS * 4, "head-history-budget-exhausted")
        readback = encode(body)
        try:
            receipt = self.client.put_head_cas(readback, if_match=previous.etag)
        except (Conflict, Uncertain) as exc:
            # Walk accepted prior head.json versions; accept committed transition even after a later takeover.
            try:
                chain = self.history()
            except Uncertain as hist_exc:
                raise Uncertain("head-update-unresolved") from hist_exc
            for version, _ in reversed(chain):
                if version.body == readback:
                    return version.reference()
            if isinstance(exc, Conflict):
                raise Conflict("head-cas-conflict", status=exc.status, code=exc.code) from exc
            raise Uncertain("head-update-unresolved") from exc
        require(receipt.key == self.key and receipt.body == readback, "head-receipt-mismatch")
        return read_exact(self.client, receipt.reference()).reference()

    def takeover(self, owner: str | None = None, *, cut_provider) -> tuple[dict[str, object], dict[str, str]]:
        owner_id = uuid4().hex[:16] if owner is None else owner
        require(identifier(owner_id), "invalid-writer-fence")
        chain = self.history()
        require(all(entry["fence"]["owner"] != owner_id for _, entry in chain), "writer-token-reused")
        previous, head = chain[-1]
        self._verify_prefix_inventory(chain, cut_provider)
        fence: dict[str, object] = {"epoch": head["fence"]["epoch"] + 1, "owner": owner_id}
        head_ref = self._cas(
            previous,
            {
                **head,
                "revision": head["revision"] + 1,
                "previousHead": previous.reference(),
                "fence": fence,
            },
        )
        return fence, head_ref

    def publish(
        self,
        fence: dict[str, object],
        predecessor: dict[str, str] | None,
        generation_ref: dict[str, str],
        *,
        cut_provider,
    ) -> dict[str, str]:
        chain = self.history()
        previous, head = chain[-1]
        require(head["fence"] == fence and type(fence.get("epoch")) is int and fence["epoch"] > 0, "stale-writer")
        require(head["generation"] == predecessor, "checkpoint-predecessor-changed")
        generation = read_generation(self.client, self.prefix, generation_ref, unique=True, max_keys=self.max_keys)
        require(
            encode(generation["fence"]) == encode(fence)
            and generation["predecessor"] == predecessor
            and generation["preparedAt"] == previous.reference(),
            "generation-lineage-invalid",
        )
        prior = read_generation(self.client, self.prefix, predecessor) if predecessor is not None else None
        verify_successor(prior, generation)
        self._verify_prefix_inventory(chain, cut_provider, generation_ref)
        return self._cas(
            previous,
            {
                **head,
                "revision": head["revision"] + 1,
                "previousHead": previous.reference(),
                "generation": generation_ref,
            },
        )

    def _verify_prefix_inventory(
        self,
        chain: list[tuple[Version, dict]],
        cut_provider,
        candidate: dict[str, str] | None = None,
    ) -> None:
        # Resolve all references *through the complete listing*. A successful
        # key-specific GET cannot make up for a hole in the prefix inventory.
        inventory = self.client.inventory(max_keys=self.max_keys)
        exact = []
        immutable_keys: set[str] = set()
        for row in inventory:
            require(not row["deleted"], "delete-marker-conflict")
            key = row["key"]
            if key != self.key:
                require(key not in immutable_keys, "immutable-version-conflict")
                immutable_keys.add(key)
            version = self.client.get(key, version=row["version"])
            require(version is not None and version.body is not None and version.key == key
                    and version.version == row["version"] and version.etag == row["etag"],
                    "inventory-event-content-mismatch" if key.startswith(self.prefix + "events/")
                    else "inventory-readback-mismatch")
            try:
                exact.append(version.body.decode("ascii"))
            except UnicodeError as exc:
                raise Refused("non-ascii-object-body") from exc
        view = CapturedVersionView(self.prefix, inventory, exact)
        prepared = {}
        accepted = set()
        seals = {}

        def sealed(horizon):
            if horizon not in seals:
                cut, records = cut_provider(horizon)
                require(isinstance(cut, dict) and type(cut.get("horizon")) is int
                        and cut["horizon"] == horizon and cut.get("scope") == self.source_scope
                        and isinstance(records, dict), "checkpoint-cut-mismatch")
                if horizon:
                    prior = seals[horizon - 1][1]
                    require(all(k in records and encode(records[k]) == encode(v) for k, v in prior.items()),
                            "source-reset-or-retention-loss")
                seals[horizon] = cut, records
            return seals[horizon]

        def verify_generation(ref, horizon):
            generation = read_generation(view, self.prefix, ref)
            cut, records = sealed(horizon)
            require(encode(cut) == encode(generation["cut"]), "checkpoint-cut-mismatch")
            verify_members(view, self.prefix, generation, records)
            accepted.add((ref["key"], ref["version"]))

        following = 0
        for version, head in chain:
            listed = read_exact(view, version.reference())
            require(listed.etag == version.etag, "inventory-readback-mismatch")
            accepted.add((version.key, version.version))
            ref = head["generation"]
            if ref is not None and (ref["key"], ref["version"]) not in accepted:
                verify_generation(ref, following)
                following += 1
            prepared[version.version] = (version.reference(), head, following)

        if candidate is not None:
            verify_generation(candidate, following)

        # A writer may have stopped after creating only some next-cut events,
        # or after preparing a generation against an earlier writer fence.
        known_events = {}

        def include_events(horizon):
            _, records = sealed(horizon)
            known_events.update({event_object(self.prefix, k): encode(v) for k, v in records.items()})

        if seals:
            include_events(max(seals))
        for row in inventory:
            key, vid = row["key"], row["version"]
            if (key, vid) in accepted:
                continue
            result = view.get(key, version=vid)
            if key.startswith(self.prefix + "events/"):
                if key not in known_events and following not in seals:
                    include_events(following)
                require(key in known_events, "unexplained-object-version")
                require(result.body == known_events[key], "inventory-event-content-mismatch")
            elif key.startswith(self.prefix + "generations/"):
                gen = read_generation(view, self.prefix, result.reference())
                anchor = gen["preparedAt"]
                require(isinstance(anchor, dict) and _valid_version_id(anchor.get("version")),
                        "unexplained-generation")
                prepare = prepared.get(anchor["version"])
                require(prepare is not None, "unexplained-generation")
                ref, head, horizon = prepare
                require(ref == anchor and encode(gen["fence"]) == encode(head["fence"])
                        and head["fence"]["epoch"] > 0 and gen["predecessor"] == head["generation"],
                        "unexplained-generation")
                cut, records = sealed(horizon)
                require(encode(gen["cut"]) == encode(cut), "unexplained-generation")
                verify_members(view, self.prefix, gen, records)
            else:
                raise Refused("unexplained-object-version")


class S3Exporter:
    """Stateless exporter that always recovers authoritative frontier from S3 head.json."""

    def __init__(
        self,
        cut_provider,
        object_writer: S3ObjectWriter,
        publisher: S3CheckpointPublisher,
        fence: dict[str, object],
        *,
        max_keys: int | None = None,
    ) -> None:
        require(isinstance(object_writer, S3ObjectWriter), "invalid-object-writer")
        require(isinstance(publisher, S3CheckpointPublisher), "invalid-publisher")
        require(object_writer.scope == publisher.client.scope, "scope-mismatch")
        self.cut_provider = cut_provider
        self.writer = object_writer
        self.publisher = publisher
        self.fence = dict(fence)
        self.max_keys = max_keys

    def prepare_next(self) -> tuple[dict[str, str] | None, dict[str, str], int]:
        """Write immutable events and generation only (without committing head CAS)."""
        previous, head = self.publisher.history()[-1]
        require(
            isinstance(self.fence, dict)
            and self.fence.keys() == {"epoch", "owner"}
            and type(self.fence["epoch"]) is int
            and self.fence["epoch"] > 0
            and identifier(self.fence["owner"])
            and head["fence"] == self.fence,
            "stale-writer",
        )
        predecessor = head["generation"]
        horizon = 0
        prior_records: dict[str, dict] | None = None
        if predecessor is not None:
            old_generation = read_generation(self.writer, self.writer.prefix, predecessor, max_keys=self.max_keys)
            old_cut = old_generation["cut"]
            old_provider_cut, prior_records = self.cut_provider(old_cut["horizon"])
            require(encode(old_provider_cut) == encode(old_cut), "source-reset-or-retention-loss")
            verify_members(self.writer, self.writer.prefix, old_generation, prior_records, max_keys=self.max_keys)
            horizon = old_provider_cut["horizon"] + 1
        cut, records = self.cut_provider(horizon)
        require(
            isinstance(cut, dict)
            and type(cut.get("horizon")) is int
            and cut["horizon"] == horizon
            and cut.get("scope") == self.publisher.source_scope
            and isinstance(records, dict),
            "checkpoint-cut-mismatch",
        )
        if prior_records is not None:
            require(
                all(k in records and encode(records[k]) == encode(ev) for k, ev in prior_records.items()),
                "source-reset-or-retention-loss",
            )
        encoded_events: list[tuple[str, str, bytes]] = []
        for key, event in sorted(records.items()):
            obj_key = event_object(self.writer.prefix, key)
            try:
                payload = encode(event)
            except (TypeError, ValueError) as exc:
                raise Refused("checkpoint-event-invalid") from exc
            encoded_events.append((key, obj_key, payload))
        members: dict[str, dict[str, str]] = {}
        for key, obj_key, payload in encoded_events:
            members[key] = create_immutable(
                self.writer,
                self.writer,
                obj_key,
                payload,
                max_keys=self.max_keys,
            )
        generation = {
            "preparedAt": previous.reference(),
            "fence": self.fence,
            "predecessor": predecessor,
            "cut": cut,
            "members": members,
        }
        body = encode(generation)
        gen_ref = create_immutable(
            self.writer,
            self.writer,
            generation_object(self.writer.prefix, body),
            body,
            max_keys=self.max_keys,
        )
        return predecessor, gen_ref, horizon

    def publish_next(self) -> tuple[dict[str, str], dict[str, str], int]:
        predecessor, gen_ref, horizon = self.prepare_next()
        head_ref = self.publisher.publish(
            self.fence,
            predecessor,
            gen_ref,
            cut_provider=self.cut_provider,
        )
        return gen_ref, head_ref, horizon


class CapturedVersionView:
    """In-memory read-only version view used for deterministic offline replay."""

    def __init__(self, prefix: str, inventory: list[dict[str, object]], exact: list[str | None]) -> None:
        require(isinstance(prefix, str) and bool(prefix) and prefix.endswith("/"), "unexplained-object-version")
        require(isinstance(inventory, list) and isinstance(exact, list), "inventory-readback-mismatch")
        self.prefix = prefix
        self.entries = inventory
        self._versions: dict[tuple[str, str], Version] = {}
        require(len(inventory) == len(exact) <= MAX_VERSIONS, "inventory-readback-mismatch")
        for entry, content in zip(inventory, exact):
            require(isinstance(entry, dict), "unexplained-object-version")
            key = entry.get("key")
            vid = entry.get("version")
            deleted = entry.get("deleted")
            etag = entry.get("etag")
            require(
                isinstance(key, str)
                and key.startswith(prefix)
                and key != prefix
                and ".." not in key.split("/")
                and _valid_version_id(vid)
                and type(deleted) is bool
                and isinstance(etag, str)
                and ((deleted and etag == "") or (not deleted and bool(etag)))
                and (key, vid) not in self._versions
                and deleted == (content is None)
                and (deleted or isinstance(content, str)),
                "unexplained-object-version",
            )
            if content is None:
                body = None
            else:
                try:
                    body = content.encode("ascii")
                except UnicodeError as exc:
                    raise Refused("non-ascii-object-body") from exc
            self._versions[(key, vid)] = Version(key=key, version=vid, etag=etag, body=body)

    def get(self, key: str, *, version: str | None = None) -> Version | None:
        require(version is not None, "exact-version-required")
        return self._versions.get((key, version))

    def inventory(self, *, for_key: str | None = None, max_keys: int | None = None) -> list[dict[str, object]]:
        if for_key is None:
            return list(self.entries)
        return [entry for entry in self.entries if entry["key"] == for_key]


def reconcile_snapshot(
    snapshot: dict,
    source_cuts: list[dict],
    historical: dict,
) -> tuple[int, dict[str, str] | None, dict[str, str], int]:
    """Reconcile a captured S3 inventory + exact readbacks against sealed cuts and prior frontier."""
    prefix = snapshot["prefix"]
    head_version = snapshot["headVersion"]
    inventory = snapshot["inventory"]
    exact = snapshot["exact"]
    view = CapturedVersionView(prefix, inventory, exact)

    # Any delete marker in the scoped prefix fails closed.
    for entry in inventory:
        require(not bool(entry["deleted"]), "unexplained-object-version")

    cuts = [item["cut"] for item in source_cuts]
    records_by_horizon = [item["records"] for item in source_cuts]
    require(bool(cuts), "source-status-invalid")
    scope = cuts[0]["scope"]
    for idx, (cut, recs) in enumerate(zip(cuts, records_by_horizon)):
        require(
            isinstance(cut, dict)
            and cut.get("scope") == scope
            and type(cut.get("horizon")) is int
            and cut["horizon"] == idx
            and isinstance(recs, dict),
            "source-cut-mismatch",
        )
        if idx > 0:
            require(
                all(k in recs and encode(recs[k]) == encode(ev) for k, ev in records_by_horizon[idx - 1].items()),
                "source-reset-or-retention-loss",
            )
    if historical.get("scope") is not None:
        require(scope == historical["scope"], "source-reset-or-retention-loss")

    head_key = prefix + "head.json"
    latest_head = view.get(head_key, version=head_version) if head_version is not None else None
    chain = head_history(view, prefix, latest_head)
    require(chain[0][1]["sourceScope"] == scope, "source-reset-or-retention-loss")
    if historical.get("head") is not None:
        require(
            any(version.reference() == historical["head"] for version, _ in chain),
            "accepted-head-regressed",
        )

    prepared: dict[str, tuple[dict[str, str], dict, int]] = {}
    accepted: list[dict[str, str]] = []
    accepted_keys: set[tuple[str, str]] = set()
    horizon = -1
    for version, head in chain:
        accepted_keys.add((version.key, version.version))
        ref = head["generation"]
        if ref is not None and (not accepted or ref != accepted[-1]):
            generation = read_generation(view, prefix, ref)
            horizon += 1
            require(horizon < len(cuts) and encode(generation["cut"]) == encode(cuts[horizon]), "checkpoint-cut-mismatch")
            verify_members(view, prefix, generation, records_by_horizon[horizon])
            accepted.append(ref)
            accepted_keys.add((ref["key"], ref["version"]))
        prepared[version.version] = (version.reference(), head, horizon + 1)

    if historical.get("generation") is not None:
        hist_horizon = historical.get("horizon")
        require(
            type(hist_horizon) is int
            and 0 <= hist_horizon <= horizon
            and accepted[hist_horizon] == historical["generation"],
            "accepted-frontier-regressed",
        )

    known_events = {
        event_object(prefix, key): encode(event)
        for key, event in records_by_horizon[-1].items()
    }
    immutable_keys: set[str] = set()
    for entry in inventory:
        key = str(entry["key"])
        vid = str(entry["version"])
        if key != head_key:
            require(key not in immutable_keys, "unexplained-object-version")
            immutable_keys.add(key)
        if (key, vid) in accepted_keys:
            continue
        result = view.get(key, version=vid)
        require(result is not None and result.body is not None, "unexplained-object-version")
        if key in known_events:
            require(result.body == known_events[key], "inventory-event-content-mismatch")
        elif key.startswith(prefix + "generations/"):
            generation = read_generation(view, prefix, result.reference())
            anchor = generation["preparedAt"]
            require(
                isinstance(anchor, dict)
                and anchor.keys() == {"key", "version", "sha256"}
                and all(isinstance(v, str) and bool(v) for v in anchor.values())
                and _valid_version_id(anchor["version"]),
                "unexplained-generation",
            )
            prepare = prepared.get(anchor["version"])
            require(prepare is not None, "unexplained-generation")
            ref, head, following = prepare
            require(
                ref == anchor
                and encode(generation["fence"]) == encode(head["fence"])
                and head["fence"]["epoch"] > 0
                and generation["predecessor"] == head["generation"]
                and following < len(cuts)
                and encode(generation["cut"]) == encode(cuts[following]),
                "unexplained-generation",
            )
            verify_members(view, prefix, generation, records_by_horizon[following])
        else:
            raise Refused("unexplained-object-version")

    latest_version, latest_doc = chain[-1]
    return (
        horizon,
        accepted[-1] if accepted else None,
        latest_version.reference(),
        int(latest_doc["fence"]["epoch"]),
    )


class S3AuditObserver:
    """Independent read-only observer holding last proven frontier across ticks."""

    def __init__(self, reader: S3ReadOnlyObserver, *, max_keys: int | None = None) -> None:
        self.reader = reader
        self.max_keys = max_keys
        self.state: dict[str, object] = {
            "scope": None,
            "head": None,
            "generation": None,
            "horizon": -1,
            "epoch": 0,
        }

    def collect(self, *, override_head_version: str | None = None) -> dict:
        latest = self.reader.get(self.reader.prefix + "head.json")
        inventory, pages = self.reader.inventory_pages(max_keys=self.max_keys)
        exact: list[str | None] = []
        for entry in inventory:
            if entry["deleted"]:
                exact.append(None)
                continue
            result = self.reader.get(str(entry["key"]), version=str(entry["version"]))
            require(
                result is not None
                and result.body is not None
                and result.key == entry["key"]
                and result.version == entry["version"]
                and result.etag == entry["etag"],
                "inventory-readback-mismatch",
            )
            if latest is not None and (result.key, result.version) == (latest.key, latest.version):
                require(result.body == latest.body and result.etag == latest.etag, "head-exact-readback-mismatch")
            try:
                exact.append(result.body.decode("ascii"))
            except UnicodeError as exc:
                raise Refused("non-ascii-object-body") from exc
        after_latest = self.reader.get(self.reader.prefix + "head.json")
        require(after_latest == latest, "observation-overlapped-change")
        head_version = override_head_version if override_head_version is not None else (
            None if latest is None else latest.version
        )
        return {
            "prefix": self.reader.prefix,
            "inventory": inventory,
            "pages": pages,
            "exact": exact,
            "headVersion": head_version,
        }

    def observe(self, source_cuts: list[dict], *, override_head_version: str | None = None) -> tuple[dict, dict]:
        try:
            snapshot = self.collect(override_head_version=override_head_version)
        except Refused as exc:
            return (
                {"prefix": self.reader.prefix, "collectionRefused": str(exc)},
                {
                    "status": "refused",
                    "reason": str(exc),
                    "horizon": self.state["horizon"],
                    "epoch": self.state["epoch"],
                    "head": self.state["head"],
                    "generation": self.state["generation"],
                },
            )
        return snapshot, self.verify_snapshot(snapshot, source_cuts)

    def verify_snapshot(self, snapshot: dict, source_cuts: list[dict]) -> dict:
        try:
            horizon, generation, head_ref, epoch = reconcile_snapshot(snapshot, source_cuts, self.state)
        except Refused as exc:
            return {
                "status": "refused",
                "reason": str(exc),
                "horizon": self.state["horizon"],
                "epoch": self.state["epoch"],
                "head": self.state["head"],
                "generation": self.state["generation"],
            }
        self.state.update(
            {
                "scope": source_cuts[0]["cut"]["scope"],
                "head": head_ref,
                "generation": generation,
                "horizon": horizon,
                "epoch": epoch,
            }
        )
        return {
            "status": "proven",
            "reason": None,
            "horizon": horizon,
            "epoch": epoch,
            "head": head_ref,
            "generation": generation,
        }
