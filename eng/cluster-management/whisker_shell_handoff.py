"""Wire contract for the story 4.28 staged shell handoff. No I/O."""

from collections.abc import Callable

SHELL_READY = b"__S428_SHELL_READY__\n"
SPENT_OPEN_SHELL = "exec /usr/bin/sudo -n -k -- /bin/sh -s\n"
OPEN_SHELL = (
    "exec /usr/bin/sudo -n -k -- /bin/sh -c "
    """'printf "%s\\n" "__S428_SHELL_READY__" && exec /bin/sh -s'\n"""
)


def release_inspection(stdout: bytes, stderr: bytes, send: Callable[[], None]) -> bool:
    """Release stage 03 only after the caller reads the exact stage 02 frame."""
    if stdout != SHELL_READY or stderr:
        return False
    send()
    return True
