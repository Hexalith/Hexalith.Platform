"""One-use Linux allocation fences and independent recovery command handlers.

Observers take no journal lock. The supervising process holds it during a
provider call. A separate lock shared with the allocator closes and drains a
label before the observer can acknowledge a fence. Lost or incomplete receipts
are never interpreted as an unused label.
"""
import fcntl
import os
import stat
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import enrollment
import linux_host as host
import operator_service as decisions
import recovery
from operator_service import _canonical, _digest, _directory, _file, _parse, _require, _uuid

_STORE = Path("/var/lib/hexalith/works-registry-providers")
_PINS = Path("/run/hexalith/works-registry-inodes")
_READ = {"probe-observer", "inspect", "inspect-enrollment", "inspect-fence"}
_WRITE = {"probe-recovery", "fence", "retire", "deactivate", "revoke"}


def _journal():
    with _directory(recovery._JOURNAL, recovery._OWNER) as directory:
        return recovery._load(directory)


def _pin(binding, observer):
    # Installed separately from the live approvals so teardown remains
    # authorized after expiry, withdrawal and loss of the owner.
    role = "observer" if observer else "recovery"
    pin = _parse(host._private(role + ".json"))
    _require(pin == {"run": binding["runId"], "inventory": binding["inventoryRef"],
                     "authority": binding["observerRef" if observer else "recoveryAuthorityRef"]})
    return pin


def _receipt(directory, nonce, name):
    key = _uuid(nonce) + "." + name
    if key not in os.listdir(directory):
        return None
    return _parse(_file(directory, key, recovery._OWNER)[1])


def _put(directory, nonce, name, value):
    raw = _canonical(value)
    _require(len(raw) <= 32768)
    fd = os.open(_uuid(nonce) + "." + name, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_WRONLY,
                 0o600, dir_fd=directory)
    try:
        _require(os.write(fd, raw) == len(raw))
        os.fsync(fd)
    finally:
        os.close(fd)
    os.fsync(directory)


def _index(data, label):
    index, = [i for i, start in enumerate(data["starts"]) if start["resource"] == label["resource"]]
    kind = label["kind"]
    item = recovery._item(data, index, "realm" if kind == "enrollment" else kind)
    _require(recovery._label(data, index, kind, item) == label)
    return index


def gate(label, binding):
    _require(time.time() < label["deadline"] and _journal()["binding"] == binding)
    return recovery.authorize_allocation(label)


def _policy(binding):
    # The exact signed bytes are retained alongside the one-use receipts.
    # Do not resolve source, catalog, evidence or build paths during teardown.
    with _directory(_STORE, recovery._OWNER) as directory:
        raw = _file(directory, _uuid(binding["runId"]) + ".policy", recovery._OWNER)[1]
    _require(_digest(raw) == binding["hostDigest"])
    return _parse(raw)


@contextmanager
def creating(label, binding):
    nonce = label["allocation"]
    with _directory(_STORE, recovery._OWNER) as directory:
        fcntl.flock(directory, fcntl.LOCK_EX | fcntl.LOCK_NB)
        recheck = gate(label, binding)
        _require(not any(name.startswith(nonce + ".") for name in os.listdir(directory)))
        if label["kind"] == "shared":
            raw = host._private("host.json")
            _require(_digest(raw) == binding["hostDigest"])
            host._write(_STORE / (_uuid(binding["runId"]) + ".policy"), raw)
        _policy(binding)
        _put(directory, nonce, "intent", label)
        def progress(name, value):
            _put(directory, nonce, "step-" + name, value)
        def commit(identity, proof):
            data = _journal()
            index = _index(data, label)
            recovery._validate_id(data, index, label["kind"], identity)
            _put(directory, nonce, "owned", {"identity": identity, "proof": proof})
        yield commit, recheck, progress
        _require(_receipt(directory, nonce, "owned") is not None)


def _fence(directory, label, action, identity):
    nonce = label["allocation"]
    _require(identity == nonce)
    if action == "fence":
        fcntl.flock(directory, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if _receipt(directory, nonce, "fence") is None:
            # The local lock drains the synchronous allocator. A crashed
            # parent can leave an external command in progress, so close
            # and drain the same label at the VM boundary as well.
            host.facility("recovery", "drain-allocation", label=label)
            _require(host.facility("observer", "inspect-fence", label=label) ==
                     {"allocation": nonce, "drained": True})
            _put(directory, nonce, "fence", label)
    proof = _receipt(directory, nonce, "fence")
    _require(proof in (None, label))
    return "fenced" if proof else "open"


def _anonymous(directory, label, identity):
    """Retain the server's O_TMPFILE via a private bind mount, never a hard link."""
    server = label["server"]
    pid = server["pid"]
    _require(recovery._process(pid) == server)
    uid = _journal()["shared"]["custody"]["identity"]["uid"]
    for entry in Path(f"/proc/{pid}/fd").iterdir():
        try:
            fd = os.open(entry, os.O_PATH)
        except FileNotFoundError:
            continue
        try:
            info = os.fstat(fd)
            if recovery._file_id(info) != identity:
                continue
            _require(stat.S_ISREG(info.st_mode) and info.st_uid == uid and not info.st_nlink
                     and info.st_size == 0 and stat.S_IMODE(info.st_mode) == 0o600
                     and recovery._process(pid) == server)
            nonce = _uuid(label["allocation"])
            target = _PINS / nonce
            target.touch(mode=0o600, exist_ok=False)
            host._command("mount", "--no-canonicalize", "--bind", f"/proc/{os.getpid()}/fd/{fd}", str(target))
            _require(recovery._file_id(target.stat()) == identity)
            _put(directory, nonce, "pinned", {"label": label, "identity": identity})
            return
        finally:
            os.close(fd)
    raise ValueError("registry-unavailable")


def _access(directory, data, label, identity):
    nonce = _uuid(label["allocation"])
    index, = [i for i, start in enumerate(data["starts"]) if start["resource"] == label["resource"]]
    item, = [item for item in data["files"] if item["id"] == nonce and item["index"] == index]
    _require(recovery._label(data, index, "access", item) == label)
    with _directory(_PINS, recovery._OWNER):
        known = _receipt(directory, nonce, "pinned")
        target = _PINS / nonce
        if known is None:
            _require(not os.path.lexists(target) and _receipt(directory, nonce, "linked") is None
                     and _receipt(directory, nonce, "removed") is None)
            if identity is None:
                return "unused", None
            _anonymous(directory, label, identity)
            known = _receipt(directory, nonce, "pinned")
        if identity is None:
            identity = known["identity"]
        _require(known == {"label": label, "identity": identity})
        removed = _receipt(directory, nonce, "removed")
        if removed is not None:
            _require(removed == known and not os.path.lexists(target))
            return "removed", identity
        info = target.lstat()
        _require(recovery._file_id(info) == identity and info.st_nlink <= 1)
        if info.st_nlink:
            if not _receipt(directory, nonce, "linked"):
                _put(directory, nonce, "linked", known)
            return "owned", identity
        if not _receipt(directory, nonce, "linked") and recovery._process(label["server"]["pid"]) == label["server"]:
            return "anonymous", identity
        host._command("umount", str(target))
        target.unlink()
        _put(directory, nonce, "removed", known)
        return "removed", identity


def _revoke(data, label, identity, command):
    index = _index(data, label)
    with _directory(enrollment._STATE, recovery._OWNER) as directory:
        entry = enrollment._record(directory, f"{index + 1}.intent")
        _require(f"{index + 1}.conflict" not in os.listdir(directory))
    start = data["starts"][index]
    _require(identity == {"intent": _digest(_canonical(entry)), "realm": label["resource"]["RealmInstance"],
                          "client": entry["client"], "key": _digest(entry["key"].encode()),
                          "subject": _digest(entry["subject"].encode()), "principal": entry["principal"],
                          "importAttempted": "subject" in start["enrollment"]}
             and entry["resource"] == label["resource"] and entry["selection"] == data["binding"]["selection"]
             and entry["client"] == start["items"]["client"]["identity"]
             and identity["intent"] == start["enrollment"]["intent"])
    role = "recovery" if command else "observer"
    with _directory(_STORE, recovery._OWNER) as directory:
        accounts = _receipt(directory, label["allocation"], "owned")["proof"]["administration"]["accounts"]
    grant = host.facility(role, "realm-only", label=label, identity=identity)
    _require(grant["principal"] == accounts[role]["principal"] != entry["principal"]
             and grant["realm"] == identity["realm"] and grant["scope"] == role)
    admin = enrollment.KeycloakAdmin(entry, grant["token"], time.time, token_principal=_uuid(grant["principal"]), role=role)
    user = admin.find()
    if user is not None:
        _require(identity["importAttempted"])
        admin._owned(user)
    elif identity["importAttempted"]:
        admin._owned({"createdTimestamp": entry["since"] * 1000})
    if command:
        admin.remove()
        return
    if user is not None:
        return "owned"
    admin.confirm_absence()
    try:
        admin.confirm_sessions_revoked()
        return "revoked"
    except Exception:
        return "absent"


def _scope_resource(directory, data, action, label, index, owned, inactive):
    nonce, proof = label["allocation"], owned["proof"]
    config = _policy(data["binding"])

    def recorded(name):
        value = _receipt(directory, nonce, name)
        if value is None:
            return False
        _require(value == owned and _receipt(directory, nonce, "fence") == label)
        return True

    def record(name):
        if not recorded(name):
            _put(directory, nonce, name, owned)

    stopping = recorded("stopping")
    removing = recorded("remove-container")
    volume = recorded("remove-volume")
    audit = recorded("remove-audit")
    folder = recorded("remove-folder")
    was_running = proof.get("running", True)
    if "interrupted" in proof:
        prefix = nonce + ".step-"
        _require(proof["interrupted"] == {
            name[len(prefix):]: _receipt(directory, nonce, name[len(nonce) + 1:])
            for name in os.listdir(directory) if name.startswith(prefix)})
    _require(not stopping or was_running and proof["redis"])
    _require(not inactive or stopping or not was_running)
    _require(not removing or proof["redis"] and (stopping or not was_running))
    _require(not volume or proof["volume"] and (removing or not proof["redis"]))
    _require(not audit or volume and proof["audit"])
    _require(not folder or volume and proof["folder"] and (audit or not proof["audit"]))
    stage = "folder" if folder else "audit" if audit else "volume" if volume else "container" if removing else None
    if stage:
        _require(data["phase"] in ("closing", "quarantine"))
        if action == "inspect":
            host._removing(label, config, index + 1, proof, stage)
            if host._scope_files(label, config, index + 1, proof, stage=stage):
                return "removed"
            return "inactive"
    if action == "inspect":
        # A stopped container is admissible only after a fenced, recorded
        # stop of this exact scope. A retained scope must stay stopped.
        reconciling = stopping and not inactive and data["phase"] in ("transition", "closing", "quarantine")
        running = host._scope_check(label, config, index + 1, proof, inactive=None if reconciling else inactive)
        return "inactive" if inactive or reconciling and not running else "owned"
    retain = action == "deactivate"
    _require(data["phase"] == "transition" and index == 0 if retain
             else action == "retire" and data["phase"] in ("closing", "quarantine"))
    host._scope_retire(label, config, index + 1, proof, inactive=inactive, retain=retain, record=record, stage=stage)
    return "inactive" if retain else "removed"


def _inspect(data, label, index, identity, proof, *, retire=False, retiring=False):
    binding = data["binding"]
    nonce, kind = label["allocation"], label["kind"]
    if kind in ("shared", "dns", "trust"):
        config = _policy(binding)
    if kind == "shared":
        if not binding.get("components") and data["phase"] == "open":
            import peers
            peers.verify_supervisor(binding, config)
        if retire:
            host._lease(config, binding, "release", label)
        # A release reply can be lost. Only the matching durable intent
        # permits the independent broker read to report an absent lease.
        held = host._lease(config, binding, "inspect", label, released=None if retiring else False)
        _require(not retire or not held)
        return "owned" if held else "removed"
    elif kind == "dns":
        _require(host._dns(config, nonce, "inspect"))
        if retire:
            host._dns(config, nonce, "retire")
            _require(not host._dns(config, nonce, "inspect"))
    elif kind == "trust":
        host._browser(config, label, "retire" if retire else "inspect", proof["browser"])
    elif kind in ("private", "custody"):
        path = enrollment._BOOT if kind == "private" else recovery._CUSTODY
        _require(kind == "private" or identity == proof["mount"]["root"])
        host._check_mount(path, nonce, proof["mount"])
        if kind == "private":
            host._check_roles(proof["roles"], remove=retire)
        if retire:
            host._check_mount(path, nonce, proof["mount"], remove=True)
    elif kind in recovery._SECRETS:
        _require(recovery._secret(index, kind) == identity)
        if retire:
            with _directory(enrollment._BOOT, recovery._OWNER) as boot:
                name = recovery._secret_names(index)[kind]
                fd = os.open(name, os.O_PATH | os.O_NOFOLLOW, dir_fd=boot)
                try:
                    _require(recovery._file_id(os.fstat(fd)) == identity["file"])
                    os.unlink(name, dir_fd=boot)
                    os.fsync(boot)
                    _require(os.fstat(fd).st_nlink == 0)
                finally:
                    os.close(fd)
    elif kind in recovery._PROCESSES:
        _require(not retire)
        actual = recovery._process(identity["pid"])
        if actual is None:
            return "removed"
        _require(actual == identity)
        observed = host.facility("observer", "inspect-allocation", label=label)
        _require(_canonical(observed) == _canonical({"label": label, "identity": identity, "state": "owned"}))
    else:
        _require(kind in ("container", "realm", "client"))
        if retire:
            host.facility("recovery", "retire", label=label, identity=identity)
        observed = host.facility("observer", "inspect", label=label, identity=identity)
        if retiring and observed == {"label": label, "identity": identity, "state": "removed"}:
            if kind == "realm":
                _require(host.facility("observer", "inspect-administration", label=label) == {})
            if kind == "container":
                _require(host.facility("observer", "inspect-catalog", label=label, identity=identity) == {})
                _require(host.facility("observer", "inspect-scheduler", label=label, identity=identity) == {})
            return "removed"
        _require(not retire and observed == {"label": label, "identity": identity, "state": "owned"})
        if kind == "realm":
            _require(_canonical(host.facility("observer", "inspect-administration", label=label)) ==
                     _canonical(proof["administration"]))
    return "removed" if retire else "owned"


def _confirm_removal(data, label, owned):
    """The recovery process's receipt alone cannot attest current absence."""
    kind, nonce = label["kind"], label["allocation"]
    if kind == "shared":
        binding = data["binding"]
        host._lease(_policy(binding), binding, "inspect", label, released=True)
    elif kind == "dns":
        _require(not host._dns(_policy(data["binding"]), nonce, "inspect"))
    elif kind == "trust":
        _require(not os.path.lexists(host._LINUX / "works-registry-browser"))
    elif kind == "private":
        _require(not os.path.lexists(enrollment._BOOT) and all(
            not os.path.lexists(host._LINUX / ("works-registry-" + role)) for role in ("server", "gateway")))
    elif kind == "custody":
        _require(not os.path.lexists(recovery._CUSTODY))
    elif kind == "scope":
        host._scope_absent(label)
        if owned["proof"]["redis"]:
            _require(not host._command("docker", "ps", "-aq", "--filter", "id=" + owned["proof"]["redis"]).strip())
    elif kind in ("container", "realm", "client"):
        expected = {"label": label, "identity": owned["identity"]}
        _require(host.facility("observer", "inspect", **expected) == expected | {"state": "removed"})
        if kind == "realm":
            _require(host.facility("observer", "inspect-administration", label=label) == {})
        if kind == "container":
            _require(host.facility("observer", "inspect-catalog", **expected) == {})
            _require(host.facility("observer", "inspect-scheduler", **expected) == {})
    else:
        # The supervisor independently checks the original PID or file.
        _require(kind in recovery._PROCESSES or kind in recovery._SECRETS)


def _resource(directory, data, action, label, identity):
    nonce = _uuid(label["allocation"])
    if label["kind"] == "access":
        _require(action == "inspect")
        return _access(directory, data, label, identity)
    index = _index(data, label)
    if action in ("fence", "inspect-fence"):
        return _fence(directory, label, action, identity), identity
    if action in ("revoke", "inspect-enrollment"):
        _require(label["kind"] == "enrollment")
        return _revoke(data, label, identity, action == "revoke"), identity
    intent = _receipt(directory, nonce, "intent")
    owned = _receipt(directory, nonce, "owned")
    if owned is None:
        _require(action == "inspect" and identity is None and intent in (None, label))
        fenced = _receipt(directory, nonce, "fence")
        _require(fenced in (None, label))
        if label["kind"] in ("scope", "private", "custody", "trust"):
            if intent is None:
                if label["kind"] == "scope":
                    host._scope_absent(label)
                else:
                    _confirm_removal(data, label, {})
                return "unused", None
            _require(fenced == label and data["phase"] in ("closing", "quarantine", "closed"))
            prefix = nonce + ".step-"
            progress = {name[len(prefix):]: _receipt(directory, nonce, name[len(nonce) + 1:])
                        for name in os.listdir(directory) if name.startswith(prefix)}
            config = _policy(data["binding"])
            if label["kind"] == "scope":
                proof = host._interrupted(label, config, index + 1, progress)
                owned = {"identity": label["scope"], "proof": proof}
            elif label["kind"] == "trust":
                browser = host._partial_browser(config, label, progress)
                if browser is None:
                    return "unused", None
                owned = {"identity": nonce, "proof": {"browser": browser}}
            else:
                proof = host._partial_mount(config, label, progress)
                if proof is None:
                    return "unused", None
                found = nonce if label["kind"] == "private" else proof["mount"]["root"]
                owned = {"identity": found, "proof": proof}
        elif intent == label and label["kind"] == "dns" and fenced == label:
            # Only the nonce in both exact entries proves ownership.
            if not host._dns(_policy(data["binding"]), nonce, "inspect"):
                return "unused", None
            owned = {"identity": nonce, "proof": {}}
        elif intent == label and fenced == label and label["kind"] in recovery._SECRETS:
            name = recovery._secret_names(index)[label["kind"]]
            private = data["shared"]["private"]["id"]
            if not os.path.lexists(enrollment._BOOT):
                removed = _receipt(directory, private, "removed")
                _require(removed and removed == _receipt(directory, private, "owned"))
                return "unused", None
            with _directory(enrollment._BOOT, recovery._OWNER) as boot:
                _require(recovery._file_id(os.fstat(boot)) | {"uid": recovery._OWNER} ==
                         _receipt(directory, private, "owned")["proof"]["mount"]["root"])
                if name not in os.listdir(boot):
                    return "unused", None
                _require(_receipt(directory, nonce, "step-secret") ==
                         {"digest": _digest(_file(boot, name, recovery._OWNER)[1])})
            owned = {"identity": recovery._secret(index, label["kind"]), "proof": {}}
        elif fenced == label:
            # A local receipt can be lost when a protected command committed
            # just before process death. Require the drained VM inventory to
            # identify the allocation, then re-inspect the actual resource.
            observed = host.facility("observer", "inspect-allocation", label=label)
            _require(observed["label"] == label)
            if observed["state"] == "unused":
                # An intent precedes the first forward gate. Only a drained,
                # exact observation without contrary local evidence can clear it.
                _require(_canonical(observed) == _canonical({"label": label, "identity": None, "state": "unused"})
                         and data["phase"] in ("closing", "quarantine", "closed")
                         and {name for name in os.listdir(directory) if name.startswith(nonce + ".")}
                         <= {nonce + ".intent", nonce + ".fence"})
                if intent is not None:
                    _require(label["kind"] in ("shared", "container", "realm", "client", *recovery._PROCESSES))
                    if label["kind"] == "shared":
                        _confirm_removal(data, label, {})
                return "unused", None
            kind = label["kind"]
            _require(data["phase"] in ("closing", "quarantine")
                     and intent == label and observed["state"] == "owned"
                     and kind in ("shared", "container", "realm", "client", *recovery._PROCESSES))
            found = observed["identity"]
            recovery._validate_id(data, index, kind, found)
            proof = {}
            if kind == "shared":
                _require(found == nonce)
            elif kind == "realm":
                _require(_receipt(directory, nonce, "step-realm") in (None, {"identity": found}))
                proof["administration"] = host.facility("observer", "inspect-administration", label=label)
            owned = {"identity": found, "proof": proof}
        else:
            _require(intent is None)
            return "unused", None
        _require(data["phase"] in ("closing", "quarantine"))
        _put(directory, nonce, "owned", owned)
    _require(owned and intent == label and identity in (None, owned["identity"]))
    identity = owned["identity"]
    removed = _receipt(directory, nonce, "removed")
    if removed:
        _require(removed == owned and action == "inspect")
        _confirm_removal(data, label, owned)
        return "removed", identity
    inactive = _receipt(directory, nonce, "inactive")
    _require(inactive in (None, owned))
    retire = action in ("deactivate", "retire")
    if retire:
        _require(_receipt(directory, nonce, "fence") == label)
    retiring = _receipt(directory, nonce, "retiring")
    if label["kind"] in ("shared", "container", "realm", "client") and (retire or retiring):
        _require(data["phase"] in ("transition", "closing", "quarantine")
                 and _receipt(directory, nonce, "fence") == label)
        if retiring is None:
            _put(directory, nonce, "retiring", owned)
            retiring = owned
        _require(retiring == owned)
    if label["kind"] == "scope":
        state = _scope_resource(directory, data, action, label, index, owned, bool(inactive))
    else:
        _require(action != "deactivate" and inactive is None)
        state = _inspect(data, label, index, identity, owned["proof"], retire=retire, retiring=bool(retiring))
    if state == "removed" or state == "inactive" and not inactive:
        _put(directory, nonce, state, owned)
    return state, identity


def handle(observer, request):
    _require(set(request) == {"request", "action", "label", "authority", "identity"})
    action, label = request["action"], request["label"]
    _require(action in (_READ if observer else _WRITE))
    reply = {"request": _uuid(request["request"]), "label": label}
    role = "observer" if observer else "recovery"
    with _directory(_STORE, recovery._OWNER) as directory:
        if action.startswith("probe-"):
            pin = _parse(host._private(role + ".json"))
            _require(pin == label | {"authority": request["authority"]} and request["identity"] is None)
            _require(host.facility(role, "probe", **pin) is True)
            return reply | {"identity": request["authority"], "state": "ready"}
        data = _journal()
        _require(_pin(data["binding"], observer)["authority"] == request["authority"])
        state, identity = _resource(directory, data, action, label, request["identity"])
        return reply | {"state": state, "identity": identity}


def main(observer):
    try:
        _require(sys.argv[1:] == [] and os.geteuid() == 0)
        raw = sys.stdin.buffer.read(8193)
        _require(len(raw) <= 8192)
        with decisions._budget(time.monotonic() + 3):
            reply = handle(observer, _parse(raw))
        sys.stdout.buffer.write(_canonical(reply))
        return 0
    except BaseException:
        return 1


def authorize_apphost():
    """Only the registered Aspire process can obtain its own scoped selection.

    Do not hold the journal lock while the protected process manager replies.
    The immutable resource and process must still match at the second read.
    """
    pid = os.getppid()
    process = recovery._process(pid)
    _require(process and os.geteuid() == recovery._OWNER)

    def verify():
        with recovery.locked() as journal:
            data = journal.data
            number = data["current"]
            _require(not data["binding"].get("components"))
            _require(not data["flight"] or data["flight"]["kind"] not in recovery._EXERCISE_COMMANDS)
            journal.verify(number, pending=True)
            index = number - 1
            item = recovery._item(data, index, "scope")
            label = recovery._label(data, index, "scope", item)
            _require(item["identity"] == label["scope"])
            container = recovery._item(data, index, "container")
            _require(container["pending"] and (container["identity"] is not None
                     or recovery._in_flight(data, index, "container")))
            return data["binding"], number, label

    binding, number, label = verify()
    grant = host.facility("aspire", "read-apphost", resource=label["resource"], process=process)
    _require(grant["process"] == process and grant["resource"] == label["resource"])
    with _directory(_STORE, recovery._OWNER) as directory:
        proof = _receipt(directory, label["allocation"], "owned")["proof"]
    config = host._host_config(binding)
    _, files = decisions.preparation_snapshot(False, recovery._OWNER)
    selection, _ = decisions._selection(files, binding["runId"])
    _require(_digest(_canonical(selection)) == binding["selection"])
    result = host.composition_selection(config, selection, label, proof, number,
                                        grant["composition"]["Client"], grant["composition"]["Secret"])
    _require(_canonical(result) == _canonical(grant["composition"]) and verify() == (binding, number, label)
             and os.getppid() == pid and recovery._process(pid) == process)
    return _canonical(result)


def apphost_main():
    try:
        _require(not sys.argv[1:])
        with decisions._budget(time.monotonic() + 10):
            response = authorize_apphost()
        sys.stdout.buffer.write(response)
        return 0
    except BaseException:
        return 1
