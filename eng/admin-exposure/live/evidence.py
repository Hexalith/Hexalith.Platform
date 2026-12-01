"""Write access-controlled JSON evidence from live checks."""

import json
import os
import tempfile
from pathlib import Path


def refuse_credential_output(credential, report):
    try:
        aliases = os.path.samefile(credential, report)
    except FileNotFoundError:
        return
    if aliases:
        raise ValueError("report aliases credential input")


def write_report(path, report, *, indent):
    target = Path(path)
    if target.is_symlink():
        raise ValueError("report path is a symlink")
    fd, temporary = tempfile.mkstemp(prefix=f".{target.name}.", dir=target.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            os.fchmod(stream.fileno(), 0o600)
            json.dump(report, stream, indent=indent)
        if target.is_symlink():
            raise ValueError("report path is a symlink")
        os.replace(temporary, target)
    finally:
        Path(temporary).unlink(missing_ok=True)
