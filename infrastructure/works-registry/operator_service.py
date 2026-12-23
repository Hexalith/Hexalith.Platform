"""Private, read-only Linux operator handler for one reserved Development run.

The operator maintains three root-owned 0700 directories outside source. Trust,
expected selection and the ordinary mapping live in CONFIG. CURRENT contains
the live evidence, index, revocations and detached approvals. HISTORY is an
independent, durable append-only register, never restored with CURRENT. Commit
each numbered generation there before publishing it, including withdrawals.
A gap, partial publication or stale current copy withholds the entire run.

The only request input is the reserved UUID. Never expose this return value
on a public route, through the command line, or in diagnostics.
"""

import base64
import hashlib
import json
import os
import re
import select
import stat
import subprocess
import sys
import time
from contextvars import ContextVar
from contextlib import ExitStack, contextmanager
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID


_CONFIG = Path("/etc/hexalith/works-registry")
_CURRENT = Path("/var/lib/hexalith/works-registry")
_HISTORY = Path("/var/lib/hexalith/works-registry-history")
_ROOTS = (_CONFIG, _CURRENT, _HISTORY)
_NAMESPACE = "hexalith-works-registry-"
_ROLES = {"identity": "platform-identity", "realm": "realm-operator", "execute": "execution-authority"}
_ACTIONS = {
    "identity": ["approve-confidential-ui"],
    "realm": ["approve-ordinary-enrollment"],
    "execute": ["provision-disposable-caller", "exercise-caller-matrix", "teardown"],
}
_EVIDENCE = ("source", "components", "exactSourceCi", "catalog", "g1", "ad26", "g5", "policy")
_REFERENCES = (
    "revocationRef", "ordinarySubjectRef", "operatorRef", "cancellationRef",
    "cleanupOwnerRef", "recoveryAuthorityRef", "observerRef", "inventoryRef",
    "sessionProviderRef", "enrollmentRef", "custodyRef", "peerPolicyRef",
)
_PROPOSAL = {
    "proposal": 1, "environment": "Development", "admission": "Registry",
    "platformIdentity": False, "syntheticIdentity": False, "foldersProbe": False,
    "productionProfile": False, "fixtureSigning": False,
    "tenant": "sdk415-tree-q131-01", "tenantAvailable": True,
    "depth": 32, "quota": 1, "writers": 1, "starts": [1, 2],
    "streams": [[f"work/q131-s{i}-{kind}" for kind in ("task", "parent", "child")]
                + ["work-tree/registry"] for i in (1, 2)],
    "login": "https://registry-ui.works.test/login",
    "redirectUri": "https://registry-ui.works.test/oidc/callback",
    "gatewayOrigin": "https://registry-gateway.works.test/",
    "issuer": "http://127.0.0.1:19090/realms/hexalith-local",
    "client": "works-registry-ui", "audience": "hexalith-eventstore", "surface": "ui",
    "flow": "direct-human-code-S256", "signature": "RS256",
    "fullScope": False, "serviceAccount": False, "exchange": False, "offlineAccess": False,
    "domains": ["work", "work-tree"],
    "permissions": ["CreateWorkItem", "AssignWorkItem", "ClaimWorkItem", "RequestChild", "StreamRead"],
    "create": "parentless", "requestChild": "public-registry", "status": "own-submissions-only",
    "custody": "confidential-server-private-tmpfs", "refresh": "server-memory-rotate-zero-reuse",
    "renewBeforeSeconds": 30, "loginSeconds": 30, "operationSeconds": 30,
    "revocation": "verify-every-transition-and-exit",
    "session": "active-direct-ordinary", "operator": "independent-no-works-permissions",
    "administration": "disposable-realm-only", "enrollment": "protected-access-only-attributes",
    "isolation": "fresh-realm-and-empty-scope-per-start",
    "controls": ["independent-read-only-observer", "positive-and-negative-caller-matrix",
                 "fresh-login", "stale-access-refusal", "verified-cleanup"],
}


@dataclass(frozen=True, slots=True, repr=False)
class WorksRegistryRun:
    """Wire names and values for System.Text.Json's WorksRegistryRun."""

    RunId: str
    IdentityDecision: str
    OperatorDecision: str
    ExecutionRelease: str
    ValidFrom: str
    ExpiresAt: str
    MaximumAccessLifetime: str
    Subject: str
    Tenant: str
    Issuer: str
    RedirectUri: str
    GatewayOrigin: str

    def serialize(self) -> bytes:
        return _canonical(asdict(self))


def _require(condition):
    if not condition:
        raise ValueError("registry-unavailable")


_deadline = ContextVar("registry_deadline", default=float("inf"))


@contextmanager
def _budget(end):
    token = _deadline.set(min(_deadline.get(), end))
    try:
        _remaining()
        yield
        _remaining()
    finally:
        _deadline.reset(token)


def _remaining(maximum=float("inf"), end=float("inf")):
    limit = min(_deadline.get(), end)
    remaining = min(maximum, limit - time.monotonic())
    _require(remaining > 0)
    return remaining


def _reject(_):
    raise ValueError("registry-unavailable")


def _unique(pairs):
    result = dict(pairs)
    _require(len(result) == len(pairs))
    return result


def _parse(data):
    value = json.loads(data.decode("utf-8"), object_pairs_hook=_unique,
                       parse_constant=_reject, parse_float=_reject)
    _require(type(value) is dict)
    return value


def _canonical(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True, allow_nan=False).encode("ascii")


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _uuid(value):
    parsed = UUID(value)
    _require(parsed.int != 0 and str(parsed) == value)
    return value


def _hash(value):
    _require(re.fullmatch("[a-f0-9]{64}", value) and len(set(value)) > 1)
    return value


def _time(value):
    _require(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value))
    return datetime.fromisoformat(value)


def _utc(value):
    return value.isoformat().replace("+00:00", "Z")


@contextmanager
def _directory(path, owner):
    _remaining()
    _require(path.is_absolute() and ".." not in path.parts and path != Path("/"))
    source = Path(__file__).resolve().parents[2]
    _require(not path.is_relative_to(source))
    flags = os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY
    with ExitStack() as stack:
        fd = os.open("/", flags)
        stack.callback(os.close, fd)
        for part in path.parts[1:]:
            fd = os.open(part, flags, dir_fd=fd)
            stack.callback(os.close, fd)
            info = os.fstat(fd)
            _require(info.st_uid in (0, owner))
            _require(not info.st_mode & 0o022 or (info.st_uid == 0 and info.st_mode & stat.S_ISVTX))
        _require(info.st_uid == owner and stat.S_IMODE(info.st_mode) == 0o700)
        yield fd


def _stamp(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _file(directory, name, owner):
    _remaining()
    limit = 4096 if name.endswith(".sig") else 32768
    before = os.stat(name, dir_fd=directory, follow_symlinks=False)
    _require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_uid == owner
             and stat.S_IMODE(before.st_mode) in (0o400, 0o600) and 0 < before.st_size <= limit)
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    try:
        _require(_stamp(before) == _stamp(os.fstat(fd)))
        data = os.read(fd, limit + 1)
        _require(len(data) == before.st_size and _stamp(before) == _stamp(os.fstat(fd)))
        return _stamp(before), data
    finally:
        os.close(fd)


def _snapshot(roots, owner, *, roles=_ROLES):
    stamps, files = {}, {}
    cards = [p + suffix for p in roles for suffix in (".json", ".json.sig")]
    for path, names in zip(roots, [
        ["trust.json", "selection.json"] + (["subject.json"] if roles == _ROLES else []),
        ["evidence.json", *cards, "revocations.json", "current.json"],
        None,
    ], strict=True):
        with _directory(path, owner) as directory:
            start = _stamp(os.fstat(directory))
            file_stamps = {}
            if names is None:
                # The history directory is dedicated to this reserved run.
                count = 0
                with os.scandir(directory) as entries:
                    for _ in entries:
                        count += 1
                        _require(count <= 64)
                _require(count)
                names = [f"{i}.json" for i in range(1, count + 1)]
            for name in names:
                file_stamps[name], files[name] = _file(directory, name, owner)
            _require(start == _stamp(os.fstat(directory)))
            stamps[path] = start, file_stamps
    return stamps, files


def _recheck(roots, owner, stamps):
    # A replacement may have occurred while the second pass read the history.
    # Check live revocations and the current index last, in snapshot order.
    config, current, history = roots
    for path in (config, history, current):
        start, file_stamps = stamps[path]
        with _directory(path, owner) as directory:
            for name, stamp in file_stamps.items():
                _require(stamp == _stamp(os.stat(name, dir_fd=directory, follow_symlinks=False)))
            _require(start == _stamp(os.fstat(directory)) == _stamp(path.lstat()))


def _register(files, selection, roles=_ROLES):
    """Each replacement retires all prior IDs. A denial has no active IDs."""
    retired = set()
    for number in range(1, 65):
        name = f"{number}.json"
        if name not in files:
            break
        generation = _parse(files[name])
        index, revocations = generation["index"], generation["revocations"]
        common = {"generation": number, "runId": selection["runId"],
                  "revocationRef": selection["revocationRef"]}
        state = index["disposition"]
        _require(state in ("ACTIVE", "WITHDRAWN", "DENIED"))
        decisions = index["decisions"]
        _require(type(decisions) is dict and set(decisions) == (set(roles) if state == "ACTIVE" else set()))
        _require(_canonical(generation) == _canonical({
            "index": common | {"disposition": state, "decisions": decisions},
            "revocations": common | {"revoked": sorted(retired)},
        }))
        for decision in decisions.values():
            _require(set(decision) == {"decisionId", "digest"})
            key = _uuid(decision["decisionId"])
            _require(key != selection["runId"] and key not in retired)
            _hash(decision["digest"])
            retired.add(key)
    _require(state == "ACTIVE")
    _require(_canonical(index) == _canonical(_parse(files["current.json"])))
    _require(_canonical(revocations) == _canonical(_parse(files["revocations.json"])))
    return decisions


def _selection(files, run_id):
    selection = _parse(files["selection.json"])
    # A caller decision for the standalone host must sign the exact VM policy.
    # Older approvals can still be read but cannot authorize preparation.
    if "hostDigest" in selection:
        _hash(selection["hostDigest"])
    _require(set(selection) - {"hostDigest"} == {
        "schemaVersion", "runId", "policy", "maximumAccessSeconds", "mappingDigest",
        "scopeRefs", "cleanupDeadlineUtc", "evidence", *_REFERENCES,
    })
    _require(type(selection["schemaVersion"]) is int and selection["schemaVersion"] == 1)
    _require(_uuid(selection["runId"]) == run_id and _canonical(selection["policy"]) == _canonical(_PROPOSAL))
    seconds = selection["maximumAccessSeconds"]
    _require(type(seconds) is int and 0 < seconds <= 300)
    for name in _REFERENCES:
        _uuid(selection[name])
    scopes = selection["scopeRefs"]
    _require(isinstance(scopes, list) and len(scopes) == 2 and _uuid(scopes[0]) != _uuid(scopes[1]))
    _require(selection["ordinarySubjectRef"] != selection["operatorRef"])
    _require(selection["mappingDigest"] == _digest(files["subject.json"]))
    mapping = _parse(files["subject.json"])
    _require(mapping == {"runId": run_id, "subjectRef": selection["ordinarySubjectRef"],
                         "kind": "ordinary", "subject": _uuid(mapping["subject"])})
    _require(mapping["subject"] != selection["operatorRef"])
    evidence = _parse(files["evidence.json"])
    _require(set(evidence) == set(_EVIDENCE) and _canonical(evidence) == _canonical(selection["evidence"]))
    references = set()
    for item in evidence.values():
        _require(set(item) == {"reference", "digest", "validFromUtc", "expiresAtUtc"})
        _hash(item["digest"])
        references.add(_uuid(item["reference"]))
    _require(len(references) == len(_EVIDENCE))
    return selection, mapping["subject"]


def _trust(raw, namespace, roles=_ROLES):
    trust = _parse(raw)
    _require(set(trust) == {"namespace", "principals"} and trust["namespace"] == namespace)
    principals = trust["principals"]
    _require(set(principals) == set(roles))
    for purpose, role in roles.items():
        pin = principals[purpose]
        _require(set(pin) == {"role", "approverRef", "publicKey"} and pin["role"] == role)
        _uuid(pin["approverRef"])
        key = base64.b64decode(pin["publicKey"], validate=True)
        _require(key.startswith(b"\0\0\0\x0bssh-ed25519\0\0\0\x20") and len(key) == 51
                 and base64.b64encode(key).decode("ascii") == pin["publicKey"])
    for a in principals.values():
        for b in principals.values():
            _require(a["publicKey"] != b["publicKey"] or a["approverRef"] == b["approverRef"])
    return principals


@contextmanager
def _private_bytes(data):
    fd = os.memfd_create("registry")
    try:
        _require(os.write(fd, data) == len(data))
        os.lseek(fd, 0, os.SEEK_SET)
        yield fd
    finally:
        os.close(fd)


def _verify(data, signature, pin, namespace):
    principal = pin["approverRef"]
    signers = f"{principal} ssh-ed25519 {pin['publicKey']}\n".encode("ascii")
    _require(re.fullmatch(rb"-----BEGIN SSH SIGNATURE-----\n[A-Za-z0-9+/=\n]+-----END SSH SIGNATURE-----\n", signature))
    with _private_bytes(signers) as trust, _private_bytes(signature) as sig:
        result = subprocess.run(
            ["/usr/bin/ssh-keygen", "-Y", "verify", "-f", f"/proc/self/fd/{trust}",
             "-I", principal, "-n", namespace, "-s", f"/proc/self/fd/{sig}"],
            pass_fds=(trust, sig), input=data, timeout=_remaining(5), env={},
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        _require(result.returncode == 0)


def _request(selection, purpose, decisions):
    # Reconstruct the *expected* request. No card supplies defaults or authority.
    fields = {
        "identity": ["custodyRef", "peerPolicyRef", "maximumAccessSeconds"],
        "realm": ["ordinarySubjectRef", "mappingDigest", "scopeRefs", "sessionProviderRef",
                  "enrollmentRef", "observerRef", "cleanupOwnerRef", "inventoryRef"],
        "execute": ["scopeRefs", "operatorRef", "cancellationRef", "cleanupDeadlineUtc", "recoveryAuthorityRef"],
    }
    scope = {name: selection[name] for name in ["policy", "evidence", *fields[purpose]]}
    if "hostDigest" in selection:
        scope["hostDigest"] = selection["hostDigest"]
    request = {
        "schemaVersion": 1, "purpose": purpose, "role": _ROLES[purpose],
        "runId": selection["runId"], "selectionDigest": _digest(_canonical(selection)),
        "allowedActions": _ACTIONS[purpose], "revocationRef": selection["revocationRef"],
        "scope": scope, "dependencies": [{"purpose": p, **decisions[p]} for p in ("identity", "realm")]
        if purpose == "execute" else [],
    }
    return request | {"requestDigest": _digest(_canonical(request))}


def _approvals(files, selection, decisions, namespace, *, roles=_ROLES, request=_request):
    pins = _trust(files["trust.json"], namespace, roles)
    for purpose, pin in pins.items():
        _require(pin["approverRef"] != selection.get("ordinarySubjectRef"))
        data = files[purpose + ".json"]
        _require(_digest(data) == decisions[purpose]["digest"])
        _verify(data, files[purpose + ".json.sig"], pin, namespace + purpose)

    starts, ends, decided = [], [], {}
    refs = set()
    for purpose in roles:
        card = _parse(files[purpose + ".json"])
        expected = request(selection, purpose, decisions) | {
            "decisionId": decisions[purpose]["decisionId"], "decisionRef": _uuid(card["decisionRef"]),
            "approverRef": pins[purpose]["approverRef"], "disposition": "APPROVED",
            **{name: card[name] for name in ("decidedAtUtc", "validFromUtc", "expiresAtUtc")},
        }
        _require(_canonical(card) == _canonical(expected))
        refs.add(card["decisionRef"])
        decided[purpose] = _time(card["decidedAtUtc"])
        starts.extend([decided[purpose], _time(card["validFromUtc"])])
        ends.append(_time(card["expiresAtUtc"]))
    _require(len(refs) == len(roles))
    release = decided["execute" if roles == _ROLES else "infrastructure"]
    _require(max(decided.values()) == release)
    for item in selection["evidence"].values():
        starts.append(_time(item["validFromUtc"]))
        ends.append(_time(item["expiresAtUtc"]))
    end = min(*ends, release + timedelta(hours=1))
    _require(end <= _time(selection["cleanupDeadlineUtc"]))
    return max(starts), end


def _read(run_id, roots, owner, namespace, clock):
    try:
        _require(sys.platform == "linux" and type(run_id) is str and _uuid(run_id))
        now = clock()
        snapshot = _snapshot(roots, owner)
        files = snapshot[1]
        selection, subject = _selection(files, run_id)
        decisions = _register(files, selection)
        start, end = _approvals(files, selection, decisions, namespace)
        minutes, seconds = divmod(selection["maximumAccessSeconds"], 60)
        result = WorksRegistryRun(
            run_id, *(decisions[p]["decisionId"] for p in _ROLES),
            _utc(start), _utc(end), f"00:{minutes:02}:{seconds:02}", subject,
            _PROPOSAL["tenant"], _PROPOSAL["issuer"], _PROPOSAL["redirectUri"], _PROPOSAL["gatewayOrigin"])
        _require(snapshot == _snapshot(roots, owner))
        _recheck(roots, owner, snapshot[0])
        _require(start <= now <= clock() < end)
        return result
    except Exception:
        # Never relay JSON, path, tool or clock diagnostics to the caller.
        return None


def read_run(run_id: str) -> WorksRegistryRun | None:
    """Return a fresh private decision or withhold it. No caller-supplied configuration."""
    return _read(run_id, _ROOTS, 0, _NAMESPACE, lambda: datetime.now(UTC))


def recovery_binding(run_id, owner):
    """Pin only the authorized cleanup scope, while the same generation is live."""
    snapshot = _snapshot(_ROOTS, owner)
    selection, subject = _selection(snapshot[1], run_id)
    run = read_run(run_id)
    _require(run and run.Subject == subject)
    _recheck(_ROOTS, owner, snapshot[0])
    refs = {k: selection[k] for k in ("inventoryRef", "cleanupOwnerRef", "recoveryAuthorityRef",
                                     "observerRef", "custodyRef", "scopeRefs", "cleanupDeadlineUtc")}
    _require(len({refs[k] for k in ("cleanupOwnerRef", "recoveryAuthorityRef", "observerRef")}) == 3)
    if "hostDigest" in selection:
        refs["hostDigest"] = selection["hostDigest"]
    return refs | {"runId": run_id, "run": _digest(run.serialize()), "selection": _digest(_canonical(selection)),
                   "expires": run.ExpiresAt}


_INFRA_ROOTS = tuple(path.with_name(path.name + "-infrastructure") for path in _ROOTS)
_INFRA_ROLES = {"infrastructure": "infrastructure-owner"}
_COMPONENTS = ("dns", "trust", "private", "shared", "scope")
_INFRA_REFS = ("inventoryRef", "cleanupOwnerRef", "recoveryAuthorityRef", "observerRef",
               "cancellationRef", "revocationRef", "hostRef")


def _component_request(selection, purpose, decisions):
    _require(purpose == "infrastructure")
    request = {
        "schemaVersion": 1, "purpose": purpose, "role": _INFRA_ROLES[purpose],
        "runId": selection["runId"], "selectionDigest": _digest(_canonical(selection)),
        "allowedActions": selection["operations"], "revocationRef": selection["revocationRef"],
        "scope": selection, "dependencies": [],
    }
    return request | {"requestDigest": _digest(_canonical(request))}


def component_binding(run_id, owner):
    """The infrastructure register has its own trust, history and action vocabulary.

    No subject mapping or caller release is consulted. One disposable scope only.
    The second ID remains reserved for recovery inventory compatibility.
    """
    now = datetime.now(UTC)
    stamps, files = _snapshot(_INFRA_ROOTS, owner, roles=_INFRA_ROLES)
    selection = _parse(files["selection.json"])
    _require(set(selection) == {
        "schemaVersion", "runId", "scopeRefs", "cleanupDeadlineUtc", "evidence", "hostDigest",
        "operations", "probes", *_INFRA_REFS,
    } and _uuid(selection["runId"]) == run_id and type(selection["schemaVersion"]) is int
             and selection["schemaVersion"] == 1)
    scopes = selection["scopeRefs"]
    _require(type(scopes) is list and len(scopes) == 2 and
             len({_uuid(v) for v in [run_id, *scopes, *(selection[k] for k in _INFRA_REFS)]})
             == len(_INFRA_REFS) + 3)
    _hash(selection["hostDigest"])
    evidence = selection["evidence"]
    _require(set(evidence) == {"source"} and _parse(files["evidence.json"]) == evidence)
    source = evidence["source"]
    _require(set(source) == {"reference", "digest", "validFromUtc", "expiresAtUtc"})
    _uuid(source["reference"])
    _hash(source["digest"])
    operations = selection["operations"]
    _require(operations == [*_COMPONENTS, "probe", "teardown"]
             and selection["probes"] == ["empty-redis", "isolated-discovery", "isolated-scheduler"])
    current = _register(files, selection, _INFRA_ROLES)
    start, end = _approvals(files, selection, current, _NAMESPACE, roles=_INFRA_ROLES,
                            request=_component_request)
    _require((stamps, files) == _snapshot(_INFRA_ROOTS, owner, roles=_INFRA_ROLES))
    _recheck(_INFRA_ROOTS, owner, stamps)
    _require(start <= now <= datetime.now(UTC) < end)
    return {k: selection[k] for k in (*_INFRA_REFS, "scopeRefs", "cleanupDeadlineUtc",
                                      "runId", "hostDigest", "operations", "probes")} | {
        "components": True, "selection": _digest(_canonical(selection)),
        "decision": current["infrastructure"]["digest"], "expires": _utc(end),
    }


def preparation_snapshot(components, owner):
    return (_snapshot(_INFRA_ROOTS, owner, roles=_INFRA_ROLES) if components
            else _snapshot(_ROOTS, owner))


def _main():
    try:
        _require(sys.argv[1:] == ["--verify-only", "--fixture-check"])
        _require(not any(os.path.lexists(root) for root in _ROOTS))
        blocked = ("WORKS_REGISTRY", "HEXALITH_WORKS_REGISTRY", "REGISTRY_",
                   "PLATFORM__WORKS__REGISTRY", "WORKS_SDK_REGISTRY",
                   "HEXALITH_LOCAL_REALM_SECRET_WORKS_REGISTRY", "HEXALITH_LOCAL_REALM_BINDINGS_WORKS_REGISTRY")
        _require(not any(key.upper().replace(":", "__").startswith(blocked) for key in os.environ))
        if not sys.stdin.isatty():
            _require(select.select([sys.stdin], [], [], 0)[0] and not os.read(0, 1))
        from decision_fixtures import fixture_check
        fixture_check()
    except Exception:
        print("registry-unavailable")
        return 1
    print("registry-fixture-passed-nonqualifying")
    return 0


if __name__ == "__main__":
    sys.exit(_main())
