"""Versioned S3 operation boundary and a disposable SQLite implementation."""
from dataclasses import dataclass

from common import Refused, database, digest, require
from source import identifier


class Conflict(Refused):
    """The service rejected a conditional PUT."""


class Uncertain(Refused):
    """The PUT response was lost before the caller could determine the outcome."""


class Interrupted(Exception):
    """Deterministic process stop at a harness boundary."""


@dataclass(frozen=True)
class Version:
    key: str
    version: str
    etag: str
    body: bytes | None

    def reference(self):
        require(self.body is not None and self.version not in ("", "null"), "invalid-version-receipt")
        return {"key": self.key, "version": self.version, "sha256": digest(self.body)}

    def inventory_entry(self):
        return {"key": self.key, "version": self.version, "etag": self.etag, "deleted": self.body is None}


def namespace(run, attempt):
    require(identifier(run) and identifier(attempt), "invalid-attempt-scope")
    return f"hx419/{run}/{attempt}/"


class ReadOnlyVersions:
    """GetObject (latest or versionId) and paginated ListObjectVersions."""

    def __init__(self, path, prefix):
        self.path = path
        self.prefix = prefix

    def get(self, key, *, version=None):
        require(key.startswith(self.prefix) and key != self.prefix, "object-out-of-scope")
        with database(self.path, read_only=True) as db:
            if version is not None:
                row = db.execute("SELECT * FROM versions WHERE key = ? AND id = ?", (key, version)).fetchone()
            else:
                row = db.execute("SELECT * FROM versions WHERE key = ? ORDER BY id DESC LIMIT 1", (key,)).fetchone()
            return object_row(row) if row is not None else None

    def inventory(self, *, for_key=None):
        """Keep continuation markers opaque to callers, as with S3's pair of markers."""
        require(for_key is None or for_key.startswith(self.prefix), "object-out-of-scope")
        with database(self.path, read_only=True) as db:
            marker = (self.prefix, 0)
            while True:
                rows = db.execute(
                    """SELECT key, id, etag, body IS NULL AS deleted FROM versions
                       WHERE substr(key, 1, ?) = ? AND (key, id) > (?, ?) AND (? IS NULL OR key = ?)
                       ORDER BY key, id LIMIT 2""", (len(self.prefix), self.prefix, *marker, for_key, for_key)).fetchall()
                if not rows:
                    return
                for row in rows:
                    yield {"key": row["key"], "version": str(row["id"]), "etag": row["etag"],
                           "deleted": bool(row["deleted"])}
                marker = (rows[-1]["key"], rows[-1]["id"])


def object_row(row):
    return Version(row["key"], str(row["id"]), row["etag"], row["body"])


class ScopedPuts:
    """Separate capabilities for immutable versions and the sole head publisher."""

    def __init__(self, path, prefix, *, head=False, fault=None):
        self.path = path
        self.prefix = prefix
        self.head = head
        self.fault = fault

    def put(self, key, body, *, if_none_match=None, if_match=None):
        relative = key.removeprefix(self.prefix)
        require(key.startswith(self.prefix), "object-out-of-scope")
        require(if_none_match == "*" and if_match is None
                or if_none_match is None and isinstance(if_match, str) and bool(if_match),
                "conditional-put-required")
        if self.head:
            require(relative == "head.json", "head-writer-scope")
        else:
            require(relative.startswith(("events/", "generations/")) and if_none_match == "*",
                    "immutable-writer-scope")
        if self.fault:
            self.fault("before", relative)
        with database(self.path) as db:
            latest = db.execute("SELECT * FROM versions WHERE key = ? ORDER BY id DESC LIMIT 1", (key,)).fetchone()
            if if_none_match == "*":
                if latest is not None and latest["body"] is not None:
                    raise Conflict("object-exists")
            elif latest is None or latest["body"] is None or latest["etag"] != if_match:
                raise Conflict("head-cas-conflict")
            # ETags are validators. Content integrity uses a separate SHA-256 reference.
            etag = '"' + digest(b"offline-etag\x00" + body) + '"'
            version = db.execute("INSERT INTO versions(key, etag, body) VALUES(?, ?, ?)", (key, etag, body)).lastrowid
        if self.fault:
            self.fault("after", relative)
        return Version(key, str(version), etag, body)


def initialize_storage(path):
    with database(path) as db:
        db.execute("""CREATE TABLE versions (
            id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT NOT NULL, etag TEXT NOT NULL, body BLOB)""")
        db.execute("CREATE INDEX version_cursor ON versions (key, id)")


def read_exact(reader, reference):
    require(isinstance(reference, dict) and reference.keys() == {"key", "version", "sha256"}
            and all(isinstance(value, str) and value for value in reference.values()),
            "invalid-version-reference")
    result = reader.get(reference["key"], version=reference["version"])
    require(result is not None and result.reference() == reference, "exact-version-mismatch")
    return result


def require_unique_version(reader, version):
    listed = reader.inventory(for_key=version.key)
    try:
        require(next(listed, None) == version.inventory_entry() and next(listed, None) is None,
                "immutable-version-conflict")
    finally:
        listed.close()


def create_immutable(reader, writer, key, body):
    # Reconciliation must find the sole committed version. A latest read alone
    # cannot rule out a delete marker or an unexpected historical version.
    try:
        receipt = writer.put(key, body, if_none_match="*")
    except (Conflict, Uncertain):
        receipt = reader.get(key)
        require(receipt is not None and receipt.body is not None, "immutable-write-unresolved")
    require(receipt.key == key and receipt.body == body, "immutable-content-conflict")
    require_unique_version(reader, receipt)
    return read_exact(reader, receipt.reference()).reference()
