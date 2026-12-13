"""Bounded disposable component lifetime and prebuilt xUnit execution."""
import collections
import contextlib
import io
import json
import os
from pathlib import Path
import re
import selectors
import shutil
import secrets
import signal
import subprocess
import sys
import tempfile
import threading
import time
import xml.etree.ElementTree as ET

import run_owned as owned_processes

DEFAULT_MAX_CAPTURE_BYTES = 1024 * 1024
CAPTURE_CHUNK_BYTES = 65536
READER_JOIN_TIMEOUT = 2.0
_BOUNDARY_REDACTION_MARGIN = 8192
_JWT_PATTERN = re.compile(r"(?<![A-Za-z0-9_-])[A-Za-z0-9_-]{10,}+\.[A-Za-z0-9_-]{10,}+\.[A-Za-z0-9_-]++")
_KV_SECRET_PATTERN = re.compile(r'(?i)("?(?:secret|client_secret|password|access_token)"?\s*[:=]\s*)[^\s,}]+')


class TerminationRequested(BaseException):
    """Scoped SIGTERM cancellation that unwinds fixture and child cleanup."""

    def __init__(self, signum=signal.SIGTERM):
        super().__init__(f"Component verification terminated by signal {int(signum)}.")
        self.signum = signum
        self.code = 128 + int(signum)


class _TerminationScope:
    def __init__(self):
        self.terminating = False

    def suppress(self):
        self.terminating = True


@contextlib.contextmanager
def sigterm_scope():
    """Install a scoped SIGTERM handler on the main thread and always restore it."""
    state = _TerminationScope()
    if not hasattr(signal, "SIGTERM") or threading.current_thread() is not threading.main_thread():
        yield state
        return

    def handle(signum, _frame):
        if state.terminating:
            return
        state.terminating = True
        raise TerminationRequested(signum)

    try:
        previous = signal.signal(signal.SIGTERM, handle)
    except ValueError:
        yield state
        return
    try:
        yield state
    finally:
        state.terminating = True
        signal.signal(signal.SIGTERM, previous)


class ChildFailure(RuntimeError):
    """Preserve the test runner's native nonzero status."""

    def __init__(self, code):
        super().__init__("Component test child failed.")
        self.code = code


def command(*args):
    """Do not disclose command arguments or protected command output."""
    try:
        return subprocess.check_output(args, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", timeout=45, start_new_session=True).strip()
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        raise RuntimeError("Component command failed or exceeded its deadline; protected arguments and output withheld.") from None


def _apply_redaction_with_cut(text, cut, side, pattern, replacement):
    cut = max(0, min(cut, len(text)))
    parts = []
    position = 0
    new_cut = cut
    delta = 0
    straddled = False
    for match in pattern.finditer(text):
        start, end = match.span()
        parts.append(text[position:start])
        replaced = match.expand(replacement) if "\\" in replacement else replacement
        rep_start = start + delta
        parts.append(replaced)
        rep_end = rep_start + len(replaced)
        if end <= cut:
            delta += len(replaced) - (end - start)
            if not straddled:
                new_cut = cut + delta
        elif start < cut < end:
            straddled = True
            new_cut = rep_end if side == "head" else rep_start
            delta += len(replaced) - (end - start)
        else:
            delta += len(replaced) - (end - start)
        position = end
    if position == 0:
        return text, cut
    parts.append(text[position:])
    return "".join(parts), new_cut


def _sanitize_with_cut(text, cut, side, secrets):
    ordered = sorted((value for value in secrets if value), key=len, reverse=True)
    if ordered:
        literal_pattern = re.compile("|".join(re.escape(value) for value in ordered))
        text, cut = _apply_redaction_with_cut(text, cut, side, literal_pattern, "[redacted]")
    text, cut = _apply_redaction_with_cut(text, cut, side, _JWT_PATTERN, "[redacted-token]")
    text, cut = _apply_redaction_with_cut(text, cut, side, _KV_SECRET_PATTERN, r"\1[redacted]")
    return text[:cut] if side == "head" else text[cut:]


def sanitize(output, secrets=(), limit=16000):
    """Redact credentials and tokens; bound emitted diagnostics by default."""
    for secret in sorted((value for value in secrets if value), key=len, reverse=True):
        output = output.replace(secret, "[redacted]")
    output = _JWT_PATTERN.sub("[redacted-token]", output)
    output = _KV_SECRET_PATTERN.sub(r"\1[redacted]", output)
    return output[-limit:] if limit is not None else output


class BoundedOutputCapture:
    """Keep a strictly bounded head+tail window while draining child output on the fly."""

    def __init__(self, max_bytes=DEFAULT_MAX_CAPTURE_BYTES, secrets=()):
        if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes < 1:
            raise ValueError("max_bytes must be a positive integer.")
        self.max_bytes = max_bytes
        self.secrets = tuple(value for value in secrets if value)
        self.head_budget = max_bytes // 4
        self.tail_budget = max_bytes - self.head_budget
        max_secret_bytes = max((len(value.encode("utf-8", errors="replace")) for value in self.secrets), default=0)
        self._margin = max(_BOUNDARY_REDACTION_MARGIN, max_secret_bytes + 64)
        self._head_limit = self.head_budget + self._margin if self.head_budget > 0 else 0
        self._tail_limit = self.tail_budget + self._margin
        self._lock = threading.Lock()
        self._head = bytearray()
        self._tail = collections.deque()
        self._tail_bytes = 0
        self.total_bytes = 0
        self.peak_buffered_bytes = 0

    def append(self, chunk):
        if not chunk:
            return
        with self._lock:
            self.total_bytes += len(chunk)
            if len(self._head) < self._head_limit:
                needed = self._head_limit - len(self._head)
                self._head.extend(chunk[:needed])
            if len(chunk) >= self._tail_limit:
                self._tail.clear()
                self._tail.append(chunk[-self._tail_limit:])
                self._tail_bytes = self._tail_limit
            else:
                self._tail.append(chunk)
                self._tail_bytes += len(chunk)
                excess = self._tail_bytes - self._tail_limit
                while excess > 0 and self._tail:
                    oldest = self._tail[0]
                    if len(oldest) <= excess:
                        self._tail.popleft()
                        self._tail_bytes -= len(oldest)
                        excess -= len(oldest)
                    else:
                        self._tail[0] = oldest[excess:]
                        self._tail_bytes -= excess
                        excess = 0
            buffered = len(self._head) + self._tail_bytes
            if buffered > self.peak_buffered_bytes:
                self.peak_buffered_bytes = buffered

    @property
    def truncated(self):
        with self._lock:
            return self.total_bytes > self.max_bytes

    @property
    def omitted_bytes(self):
        with self._lock:
            return max(0, self.total_bytes - self.max_bytes)

    def truncation_marker(self):
        with self._lock:
            if self.total_bytes <= self.max_bytes:
                return ""
            omitted = self.total_bytes - self.max_bytes
            return f"[component output truncated: omitted {omitted} of {self.total_bytes} bytes]"

    def finish(self):
        with self._lock:
            total = self.total_bytes
            head_raw = bytes(self._head)
            tail_raw = b"".join(self._tail)
        if total <= self.max_bytes:
            head_len = min(self.head_budget, total)
            tail_len = total - head_len
            parts = []
            if head_len:
                parts.append(head_raw[:head_len])
            if tail_len:
                parts.append(tail_raw[-tail_len:])
            return b"".join(parts).decode("utf-8", errors="replace")
        omitted = total - self.max_bytes
        marker = f"[component output truncated: omitted {omitted} of {total} bytes]"
        head_text = ""
        if self.head_budget > 0:
            head_keep_chars = len(head_raw[:self.head_budget].decode("utf-8", errors="replace"))
            head_full = head_raw.decode("utf-8", errors="replace")
            head_text = _sanitize_with_cut(head_full, head_keep_chars, "head", self.secrets)[:self.head_budget]
        tail_full = tail_raw.decode("utf-8", errors="replace")
        tail_drop_bytes = tail_raw[:-self.tail_budget] if len(tail_raw) > self.tail_budget else b""
        tail_cut_chars = min(len(tail_full), len(tail_drop_bytes.decode("utf-8", errors="replace")))
        tail_text = _sanitize_with_cut(tail_full, tail_cut_chars, "tail", self.secrets)[-self.tail_budget:]
        if head_text:
            return f"{head_text}\n{marker}\n{tail_text}"
        return f"{marker}\n{tail_text}"


def _drain_stream(stream, capture, stop_event, chunk_size=CAPTURE_CHUNK_BYTES, drain_grace=1.0):
    """Drain a child stream in fixed chunks until EOF or stop_event after child shutdown."""
    fd = None
    try:
        fileno = getattr(stream, "fileno", None)
        if callable(fileno):
            candidate = fileno()
            if isinstance(candidate, int) and candidate >= 0:
                fd = candidate
    except (OSError, ValueError, io.UnsupportedOperation):
        fd = None
    if fd is not None:
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(fd, selectors.EVENT_READ)
                stop_deadline = None
                while True:
                    if stop_event.is_set() and stop_deadline is None:
                        stop_deadline = time.monotonic() + drain_grace
                    wait_timeout = 0.05 if stop_deadline is None else max(0.0, min(0.05, stop_deadline - time.monotonic()))
                    events = selector.select(timeout=wait_timeout)
                    if events:
                        chunk = os.read(fd, chunk_size)
                        if not chunk:
                            return
                        capture.append(chunk)
                        if stop_deadline is not None and time.monotonic() >= stop_deadline:
                            return
                    elif stop_event.is_set():
                        return
        except PermissionError:
            pass
        except (OSError, ValueError):
            return
    read_chunk = getattr(stream, "read1", stream.read)
    stop_deadline = None
    try:
        while True:
            if stop_event.is_set() and stop_deadline is None:
                stop_deadline = time.monotonic() + drain_grace
            chunk = read_chunk(chunk_size)
            if not chunk:
                return
            if isinstance(chunk, str):
                chunk = chunk.encode("utf-8", errors="replace")
            capture.append(chunk)
            if stop_deadline is not None and time.monotonic() >= stop_deadline:
                return
    except (OSError, ValueError):
        return


def verify_execution(output, result_file, project, complete):
    """Require one successful nonempty summary and actual passing security cases."""
    pattern = (r"(?m)^\s*" + re.escape(project) + r"\s+Total:\s*(\d+),\s*Errors:\s*(\d+),\s*Failed:\s*(\d+),"
               r"\s*Skipped:\s*(\d+),\s*Not Run:\s*(\d+)(?:,\s*Time:\s*\d+(?:\.\d+)?s)?\s*$")
    summaries = re.findall(pattern, output)
    if len(summaries) != 1 or int(summaries[0][0]) < 1 or any(int(value) for value in summaries[0][1:]):
        raise RuntimeError("Component child did not report one nonempty successful execution with zero error/failure/skip/not-run counters.")
    try:
        assemblies = ET.parse(result_file).getroot().findall("assembly")
        tests = [test for assembly in assemblies for test in assembly.findall(".//test")]
        if len(assemblies) != 1 or len(tests) != int(summaries[0][0]) or any(test.get("result") != "Pass" for test in tests):
            raise ValueError()
        assembly = assemblies[0]
        if int(assembly.get("total", "-1")) != len(tests) or int(assembly.get("passed", "-1")) != len(tests) \
                or any(int(assembly.attrib[counter]) != 0 for counter in ("errors", "failed", "skipped", "not-run")) or assembly.findall(".//error"):
            raise ValueError()
        if assembly.find("errors") is not None and len(assembly.find("errors")):
            raise ValueError()
        security = [test for test in tests if test.get("type") == "Hexalith.Folders.Server.Tests.EnrolledWorkloadSourceBoundaryTests"
                    and test.get("method") == "ActualIssuerAndIndependentSdkGuardEverySourceRequest"]
        faults = ("none", "credential", "caller", "tenant", "audience", "signature", "scope", "expired", "malformed", "missing-proof", "cancelled")
        names = [test.get("name", "").replace(chr(92) + '"', '"') for test in security]
        if len(names) != 11 or len(set(names)) != 11 or any(sum(f'fault: "{fault}"' in name for name in names) != 1 for fault in faults):
            raise ValueError()
        if complete and len(tests) <= 11:
            raise ValueError()
    except (OSError, ET.ParseError, ValueError, KeyError):
        raise RuntimeError("Component child XML does not prove the required executed test inventory.") from None
    return dict(total=len(tests), errors=0, failed=0, skipped=0, notRun=0, securityCases=len(security), completeProject=complete)


class ComponentFixture:
    """Clean only this invocation's container and private directory, including failures."""

    def __init__(self, name, runner=command, max_output_bytes=DEFAULT_MAX_CAPTURE_BYTES):
        if isinstance(max_output_bytes, bool) or not isinstance(max_output_bytes, int) or max_output_bytes < 1:
            raise ValueError("max_output_bytes must be a positive integer.")
        self.name = name
        self.owner_token = secrets.token_hex(16)
        self.runner = runner
        self.max_output_bytes = max_output_bytes
        self.last_capture = None
        self.directory = None
        self.old_umask = None
        self.secrets = []
        self._previous_sigterm = None
        self._sigterm_installed = False
        self._terminating = False
        self._defer_termination = False
        self._pending_signum = None

    def _install_sigterm_handler(self):
        if not hasattr(signal, "SIGTERM") or threading.current_thread() is not threading.main_thread():
            return
        try:
            self._previous_sigterm = signal.signal(signal.SIGTERM, self._handle_sigterm)
            self._sigterm_installed = True
        except ValueError:
            self._previous_sigterm = None
            self._sigterm_installed = False

    def _restore_sigterm_handler(self):
        if self._sigterm_installed:
            signal.signal(signal.SIGTERM, self._previous_sigterm)
            self._sigterm_installed = False
            self._previous_sigterm = None

    def _handle_sigterm(self, signum, _frame):
        if self._terminating:
            return
        if self._defer_termination:
            self._pending_signum = signum
            return
        self._terminating = True
        raise TerminationRequested(signum)

    def check_terminated(self):
        if self._pending_signum is not None:
            signum = self._pending_signum
            self._pending_signum = None
            self._terminating = True
            raise TerminationRequested(signum)

    def __enter__(self):
        self._terminating = False
        self._defer_termination = False
        self._pending_signum = None
        self._sigterm_installed = False
        self._previous_sigterm = None
        self.directory = None
        self.old_umask = None
        previous_mask = None
        if hasattr(signal, "pthread_sigmask") and hasattr(signal, "SIGTERM") and threading.current_thread() is threading.main_thread():
            previous_mask = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM})
        try:
            self._install_sigterm_handler()
            self.directory = Path(tempfile.mkdtemp(prefix=self.name + "-"))
            self.old_umask = os.umask(0o077)
        except BaseException:
            try:
                if self.directory is not None and self.directory.exists():
                    shutil.rmtree(self.directory, ignore_errors=True)
            finally:
                if self.old_umask is not None:
                    os.umask(self.old_umask)
                self._restore_sigterm_handler()
                if previous_mask is not None:
                    signal.pthread_sigmask(signal.SIG_SETMASK, previous_mask)
            raise
        try:
            if previous_mask is not None:
                signal.pthread_sigmask(signal.SIG_SETMASK, previous_mask)
        except BaseException:
            self.__exit__(*sys.exc_info())
            raise
        return self

    def __exit__(self, exc_type, exc, traceback):
        previous_defer = self._defer_termination
        if exc_type is not None and issubclass(exc_type, TerminationRequested):
            self._terminating = True
        else:
            self._defer_termination = True
        failures = []
        remaining = None
        try:
            try:
                remaining = self.runner("docker", "ps", "--all", "--no-trunc", "--filter", "name=^/" + self.name + "$", "--filter", "label=hexalith.component.fixture=" + self.owner_token, "--format", "{{.ID}}")
                if remaining:
                    self.runner("docker", "rm", "--force", "--volumes", remaining)
                remaining = self.runner("docker", "ps", "--all", "--no-trunc", "--filter", "name=^/" + self.name + "$", "--filter", "label=hexalith.component.fixture=" + self.owner_token, "--format", "{{.ID}}")
                if remaining:
                    failures.append("owned-container-cleanup-incomplete")
            except (OSError, RuntimeError):
                failures.append("owned-container-cleanup-unverified")
            try:
                shutil.rmtree(self.directory)
                if self.directory.exists():
                    failures.append("owned-private-material-cleanup-incomplete")
            except OSError:
                failures.append("owned-private-material-cleanup-incomplete")
            finally:
                if self.old_umask is not None:
                    os.umask(self.old_umask)
            terminated_signal = None
            if exc_type is not None and issubclass(exc_type, TerminationRequested):
                terminated_signal = getattr(exc, "signum", signal.SIGTERM)
            elif self._pending_signum is not None:
                terminated_signal = self._pending_signum
            observation = dict(componentFixtureCleanup=True, observedRemainingContainers=0 if remaining == "" else None,
                               observedRemainingTemporaryPaths=int(self.directory.exists()), failures=failures)
            if terminated_signal is not None:
                observation["terminatedBySignal"] = int(terminated_signal)
            self.emit(observation)
            if failures:
                raise RuntimeError("; ".join(failures)) from None
            if exc_type is None and self._pending_signum is not None:
                signum = self._pending_signum
                self._pending_signum = None
                self._terminating = True
                raise TerminationRequested(signum)
        finally:
            self._defer_termination = previous_defer
            self._restore_sigterm_handler()

    def run_child(self, args, environment=None, timeout=600, max_output_bytes=None):
        """Launch one owned child session, reap its entire tree on exit, timeout or SIGTERM."""
        limit = self.max_output_bytes if max_output_bytes is None else max_output_bytes
        capture = BoundedOutputCapture(max_bytes=limit, secrets=self.secrets)
        self.last_capture = capture
        owned_processes.enable_subreaper()
        existing_children = owned_processes.existing_process_tree()
        timed_out = False
        stop_event = threading.Event()
        child = None
        reader = None
        previous_defer = self._defer_termination
        self._defer_termination = True
        try:
            try:
                child = subprocess.Popen(
                    args,
                    env=environment,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    start_new_session=True,
                )
            finally:
                self._defer_termination = previous_defer
            if child.stdout is not None:
                reader = threading.Thread(
                    target=_drain_stream,
                    args=(child.stdout, capture, stop_event),
                    name="component-child-output-reader",
                    daemon=True,
                )
                reader.start()
            self.check_terminated()
            child.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
        finally:
            # Reuse the owned launcher's subreaper and PID-identity checks so
            # descendants that escape their group are also observed and reaped.
            # Defer outer SIGTERM until child-tree cleanup finishes so descendants are never orphaned.
            self._defer_termination = True
            try:
                if child is not None:
                    owned_processes.stop_child(child, existing_children)
                    child.wait()
            finally:
                stop_event.set()
                if reader is not None:
                    reader.join(timeout=READER_JOIN_TIMEOUT)
                if child is not None and child.stdout is not None and (reader is None or not reader.is_alive()):
                    try:
                        child.stdout.close()
                    except (OSError, ValueError):
                        pass
                self._defer_termination = previous_defer
        self.check_terminated()
        captured = capture.finish()
        return child.returncode, captured, timed_out

    def emit_child_output(self, captured):
        """Print sanitized bounded child output, preserving any capture truncation notice."""
        sanitized = sanitize(captured, self.secrets)
        marker = self.last_capture.truncation_marker() if self.last_capture is not None else ""
        if marker and marker not in sanitized:
            print(marker, flush=True)
        print(sanitized, end="", flush=True)

    def run_tests(self, assembly, complete=False, timeout=600, evidence_file=None, max_output_bytes=None):
        """Launch once, await the whole process group and validate native/semantic results."""
        assembly = Path(assembly).resolve(strict=True)
        result_file = self.directory / "sdk-results.xml"
        args = ["dotnet", str(assembly), "-noLogo", "-noColor", "-explicit", "on", "-xml", str(result_file)]
        if not complete:
            args += ["-class", "Hexalith.Folders.Server.Tests.EnrolledWorkloadSourceBoundaryTests"]
        environment = dict(os.environ, HEXALITH_WORKLOAD_COMPONENT_FILE=str(self.directory / "sdk-component.json"))
        returncode, captured, timed_out = self.run_child(
            args,
            environment=environment,
            timeout=timeout,
            max_output_bytes=max_output_bytes,
        )
        self.emit_child_output(captured)
        evidence_errors = self.record_evidence(captured, result_file, evidence_file)
        if timed_out:
            raise RuntimeError("Component test child deadline elapsed.")
        if returncode != 0:
            raise ChildFailure(returncode)
        if evidence_errors:
            raise RuntimeError("Component child produced malformed or unretainable evidence.")
        return verify_execution(captured, result_file, assembly.stem, complete)

    def emit(self, value):
        """Sanitize and bound every structured diagnostic before emission."""
        # Redact values before JSON encoding too, so escaped credentials cannot evade matching.
        def clean(item):
            if isinstance(item, str):
                return sanitize(item, self.secrets)
            if isinstance(item, dict):
                return {sanitize(str(key), self.secrets): clean(value) for key, value in item.items()}
            if isinstance(item, list):
                return [clean(value) for value in item]
            return item
        encoded = json.dumps(clean(value))
        if len(encoded) > 16000:
            encoded = json.dumps(dict(componentDiagnosticTruncated=True, tail=encoded[-7000:]))
        print(encoded, flush=True)

    def record_evidence(self, captured, result_file, evidence_file):
        """Retain sanitized observations best-effort without masking child status."""
        errors = []
        bindings = []
        for match in re.finditer(r"(?m)^COMPONENT_RUNTIME_BINDING (\{[^\n]+\})$", captured):
            try:
                binding = json.loads(match.group(1))
                allowed = {key: binding[key] for key in ("name", "authority", "version", "packageId", "packageVersion", "runtimeAsset", "packageSha512", "archiveSha512", "sha256", "mvid") if key in binding}
                bindings.append(allowed)
            except (ValueError, TypeError):
                errors.append("malformed-runtime-binding")
        if result_file.exists():
            try:
                result = ET.parse(result_file)
                for element in result.iter():
                    element.attrib = {key: sanitize(value, self.secrets, limit=None) for key, value in element.attrib.items()}
                    if element.text:
                        element.text = sanitize(element.text, self.secrets, limit=None)
                    if element.tail:
                        element.tail = sanitize(element.tail, self.secrets, limit=None)
                tests = result.getroot().findall(".//test")
                security = [test for test in tests if test.get("type") == "Hexalith.Folders.Server.Tests.EnrolledWorkloadSourceBoundaryTests"]
                self.emit(dict(componentExecutionObservation=True, total=len(tests), securityCases=len(security),
                    securityPassed=sum(test.get("result") == "Pass" for test in security),
                    securityOutcomes=[dict(name=test.get("name"), result=test.get("result")) for test in security]))
                failures = [test for test in tests if test.get("result") == "Fail"]
                if failures:
                    print(sanitize("\n".join(ET.tostring(test, encoding="unicode") for test in failures), self.secrets))
                if evidence_file:
                    result.write(Path(evidence_file).resolve(), encoding="utf-8", xml_declaration=True)
            except (OSError, ET.ParseError, ValueError):
                errors.append("malformed-or-unretainable-xunit-evidence")
        if bindings:
            self.emit(dict(componentRuntimeBindings=bindings))
        if errors:
            self.emit(dict(componentEvidenceErrors=errors))
        return errors
