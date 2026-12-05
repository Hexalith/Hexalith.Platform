"""Exercise the actual pipe handoff with local shells and synthetic tools only."""

import hashlib
import os
from pathlib import Path
import select
import shlex
import subprocess
import tempfile
import time
import unittest

from whisker_shell_handoff import OPEN_SHELL, SHELL_READY, SPENT_OPEN_SHELL, release_inspection


HASH_OK = b"__S428_HASHES_OK__\n"
CRI_OK = b"__S428_CRI_OK__\n"
INSPECT = """set -eu
export LC_ALL=C
unset ENV BASH_ENV CDPATH CONTAINER_RUNTIME_ENDPOINT IMAGE_SERVICE_ENDPOINT CRI_CONFIG_FILE
/usr/bin/crictl --config /dev/null --runtime-endpoint unix:///run/containerd/containerd.sock --timeout 2s inspect -o json {}
printf '%s\\n' '__S428_CRI_OK__'
"""
CONTAINER_ID = "a" * 64
CRI_JSON = b'{"status":{"state":"CONTAINER_RUNNING"},"info":{"pid":123}}\n'


def read_frame(child, marker, seconds):
    """Read both pipes until a marker, exit, or one fixture deadline."""
    deadline = time.monotonic() + seconds
    streams = {child.stdout: bytearray(), child.stderr: bytearray()}
    live = set(streams)
    while live and time.monotonic() < deadline:
        timeout = 0 if marker in streams[child.stdout] else max(0, deadline - time.monotonic())
        readable, _, _ = select.select(live, [], [], timeout)
        if not readable:
            break
        for stream in readable:
            chunk = os.read(stream.fileno(), 4096)
            if chunk:
                streams[stream].extend(chunk)
                if sum(map(len, streams.values())) > 16_384:
                    raise AssertionError("fixture output cap exceeded")
            else:
                live.remove(stream)
    return tuple(bytes(streams[stream]) for stream in (child.stdout, child.stderr))


class ShellHandoffTests(unittest.TestCase):
    def setUp(self):
        """Only scratch stand-ins are invoked for sudo and crictl."""
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.calls = self.root / "calls"
        self.entered = self.root / "entered"
        self.sudo = self.tool("sudo", """#!/bin/sh
set -eu
[ "$1" = -n ] && [ "$2" = -k ] && [ "$3" = -- ] || exit 91
shift 3
[ "$1" = /bin/sh ] || exit 92
case "$MODE" in
    refuse) printf '%s\\n' 'fixture privilege refusal' >&2; exit 1 ;;
    silent) IFS= read -r unused || exit 1; exit 93 ;;
    bogus) printf '%s\\n' '__S428_SHELL_REAdY__'; exit 94 ;;
    duplicate) printf '%s\\n' '__S428_SHELL_READY__' '__S428_SHELL_READY__'; exit 95 ;;
    diagnostic) printf '%s\\n' 'fixture diagnostic' >&2 ;;
esac
printf '%s\\n' handoff >> "$ENTERED"
exec "$@"
""")
        self.crictl = self.tool("crictl", f"""#!/bin/sh
set -eu
[ "$*" = '--config /dev/null --runtime-endpoint unix:///run/containerd/containerd.sock --timeout 2s inspect -o json {CONTAINER_ID}' ] || exit 96
printf '%s\\n' inspect >> "$CALLS"
if [ "$MODE" = cri-silent ]; then
    IFS= read -r unused || exit 1
    exit 97
fi
printf '%s\\n' '{CRI_JSON.decode().strip()}'
""")

    def tool(self, name, text):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        path.chmod(0o700)
        return path

    def child(self, mode="normal"):
        command = ["/bin/sh", "-s"]
        child = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, env={
                                     "MODE": mode, "CALLS": str(self.calls), "ENTERED": str(self.entered),
                                 })
        self.addCleanup(self.close_child, child)
        tools = tuple(map(Path, ("/bin/sh", "/usr/bin/sha256sum", self.sudo, self.crictl)))
        hashes = [f"{hashlib.sha256(tool.read_bytes()).hexdigest()}  {tool}" for tool in tools]
        stage01 = ("set -eu\nexport LC_ALL=C\nprintf '%s\\n' " + " ".join(map(shlex.quote, hashes))
                   + " | /usr/bin/sha256sum --strict --check -\nprintf '%s\\n' '__S428_HASHES_OK__'\n")
        self.send(child, stage01)
        expected = b"".join(f"{p}: OK\n".encode() for p in tools) + HASH_OK
        self.assertEqual((expected, b""), read_frame(child, HASH_OK, 2))
        return child

    @staticmethod
    def close_child(child):
        child.stdin.close()
        try:
            child.wait(timeout=2)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait(timeout=2)
        finally:
            child.stdout.close()
            child.stderr.close()

    @staticmethod
    def send(child, text):
        child.stdin.write(text.encode())
        child.stdin.flush()

    def handoff(self, child, command=OPEN_SHELL):
        self.send(child, command.replace("/usr/bin/sudo", shlex.quote(str(self.sudo))))

    def inspection(self):
        return INSPECT.format(CONTAINER_ID).replace("/usr/bin/crictl", shlex.quote(str(self.crictl)))

    def release(self, child, seconds):
        frame = read_frame(child, SHELL_READY, seconds)
        return release_inspection(*frame, lambda: self.send(child, self.inspection()))

    def test_spent_combined_handoff_loses_inspect_before_it_runs(self):
        if Path("/bin/sh").resolve().name != "dash":
            self.skipTest("the read-ahead reproduction requires dash as /bin/sh")
        child = self.child()
        # A single pipe write models both stages reaching the original shell together.
        self.handoff(child, SPENT_OPEN_SHELL + self.inspection())
        self.assertEqual((b"", b""), read_frame(child, CRI_OK, 0.25))
        self.assertIsNone(child.poll())
        self.assertEqual("handoff\n", self.entered.read_text(encoding="utf-8"))
        self.assertFalse(self.calls.exists())

    def test_ready_frame_releases_one_inspect(self):
        child = self.child()
        self.handoff(child)
        self.assertFalse(self.calls.exists())
        self.assertTrue(self.release(child, 2))
        self.assertEqual((CRI_JSON + CRI_OK, b""), read_frame(child, CRI_OK, 2))
        self.assertEqual("inspect\n", self.calls.read_text(encoding="utf-8"))

    def test_bad_or_missing_ready_withholds_inspect(self):
        for mode in ("refuse", "silent", "bogus", "duplicate", "diagnostic"):
            with self.subTest(mode=mode):
                child = self.child(mode)
                self.handoff(child)
                self.assertFalse(self.release(child, 0.25))
                self.assertFalse(self.calls.exists())

    def test_ready_distinguishes_a_later_unfinished_inspection(self):
        child = self.child("cri-silent")
        self.handoff(child)
        self.assertTrue(self.release(child, 2))
        self.assertEqual((b"", b""), read_frame(child, CRI_OK, 0.25))
        self.assertEqual("inspect\n", self.calls.read_text(encoding="utf-8"))
