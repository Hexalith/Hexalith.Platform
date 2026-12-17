"""Canonical encoding and disposable database transactions."""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import sqlite3


class Refused(Exception):
    """The available evidence cannot prove progress."""


def require(condition, reason):
    if not condition:
        raise Refused(reason)


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


@contextmanager
def database(path, *, read_only=False):
    uri = Path(path).resolve().as_uri() + ("?mode=ro" if read_only else "?mode=rwc")
    connection = sqlite3.connect(uri, uri=True, isolation_level=None)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("BEGIN" if read_only else "BEGIN IMMEDIATE")
        yield connection
        connection.commit()
    finally:
        connection.close()
