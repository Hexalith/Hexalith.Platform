"""Strict classification of a completed, in-budget Whisker dig timeout frame."""

import re
import shlex


_SUMMARY = ";; no servers could be reached"
_SERVER_COUNT = "; (1 server found)"
_GLOBAL_OPTIONS = ";; global options: +cmd"
_VERSION_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9.+~-]{0,95}")
_ARG_RE = re.compile(r"[A-Za-z0-9@.+:_=-]+")


def bound_dig_argv(stage: str) -> list[str]:
    """Get exactly the dig arguments echoed by a staged probe."""
    found = None
    for line in stage.splitlines():
        if line.startswith("/usr/bin/nsenter "):
            if found is not None:
                raise ValueError("unexpected-dig-stage")
            lexer = shlex.shlex(line, posix=True, punctuation_chars=True)
            lexer.whitespace_split = True
            words = list(lexer)
            if (words[:4] != ["/usr/bin/nsenter", "--net=/proc/self/fd/8", "--", "/usr/bin/dig"]
                    or words[-2:] != ["||", "rc=$?"]):
                raise ValueError("unexpected-dig-stage")
            argv = words[4:-2]
            if not argv or any(not _ARG_RE.fullmatch(arg) for arg in argv):
                raise ValueError("unexpected-dig-stage")
            found = argv
        elif "nsenter" in line or "dig" in line:
            raise ValueError("unexpected-dig-stage")
    if found is None:
        raise ValueError("unexpected-dig-stage")
    return found


def timeout_banner(version: str, arguments: list[str]) -> str:
    if type(version) is not str or not _VERSION_RE.fullmatch(version):
        raise ValueError("unexpected-dig-version")
    if not isinstance(arguments, list) or not arguments or any(type(arg) is not str or not _ARG_RE.fullmatch(arg) for arg in arguments):
        raise ValueError("unexpected-dig-banner-argument")
    return f"; <<>> DiG {version} <<>> {' '.join(arguments)}"


def _arguments_match(arguments: list[str], *, address: str, port: int, question: str, transport: str) -> bool:
    targets = [arg for arg in arguments if arg.startswith("@")]
    if targets != [f"@{address}"]:
        return False
    ports = [idx for idx, arg in enumerate(arguments) if arg == "-p"]
    if len(ports) != 1 or ports[0] + 1 >= len(arguments) or arguments[ports[0] + 1] != str(port):
        return False
    questions = [idx for idx, arg in enumerate(arguments) if arg == "-q"]
    if len(questions) != 1 or questions[0] + 1 >= len(arguments) or arguments[questions[0] + 1] != question:
        return False
    if transport == "udp":
        return "+notcp" in arguments and "+ignore" in arguments and "+tcp" not in arguments
    return "+tcp" in arguments and "+notcp" not in arguments and "+ignore" not in arguments


def is_dig_timeout(
    stdout: bytes, stderr: bytes, rc: int, *, address: str, port: int, question: str,
    transport: str, version: str, arguments: list[str],
) -> bool:
    """Recognize only the expected diagnostic and an optional exact command banner."""
    if (type(stdout) is not bytes or type(stderr) is not bytes
            or type(rc) is not int or rc != 9 or stderr
            or transport not in {"udp", "tcp"}
            or type(address) is not str or not address
            or type(port) is not int or not 1 <= port <= 65535
            or type(question) is not str or not question
            or not isinstance(arguments, list) or any(type(arg) is not str for arg in arguments)):
        return False
    if not _arguments_match(arguments, address=address, port=port, question=question, transport=transport):
        return False
    try:
        text = stdout.decode("ascii")
        banner = timeout_banner(version, arguments)
    except ValueError:
        return False
    if not text.endswith("\n") or "\r" in text:
        return False
    lines = text[:-1].split("\n")
    if not lines:
        return False
    comm_err = f";; communications error to {address}#{port}: timed out"
    no_banner = [_SUMMARY]
    with_banner = ["", banner, _SERVER_COUNT, _GLOBAL_OPTIONS, _SUMMARY]
    if transport == "udp":
        return lines[0] == comm_err and lines[1:] in (no_banner, with_banner)
    tcp_conn = {
        f";; Connection to {target} for {question} failed: timed out{dot}"
        for target in (f"{address}#{port}", f"{address}#{port}({address})")
        for dot in ("", ".")
    }
    return ((lines[0] in tcp_conn and lines[1:] in (no_banner, with_banner))
            or (lines[0] == comm_err and lines[1:] == with_banner))
