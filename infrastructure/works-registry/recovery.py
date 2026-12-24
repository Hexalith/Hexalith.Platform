"""Cleanup-only Linux operator. Never installs units, allocates resources or opens a listener.

The run owner supplies both triples to arm(), then holds allocation() around
each host change. The yielded label is the exact ownership contract. The
protected host provides two independent, fixed-purpose facilities (see _call).
The observer must retain exact deletion and zero-link proofs across restarts.
An empty lookup, failed command or missing facility is never a receipt.

One dedicated, durable journal per reservation, outside BOOT and the enrollment
inventory. Lock order is always journal then enrollment. Never reset a journal
on reboot or on realm replacement. Retry exhaustion requires reconciliation.
"""
import fcntl
import os
import re
import select
import signal
import stat
import subprocess
import time
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
from uuid import uuid4

import operator_service as decisions
from operator_service import _canonical, _digest, _directory, _file, _parse, _remaining, _require, _time, _uuid


_JOURNAL = Path("/var/lib/hexalith/works-registry-recovery")
_CUSTODY = Path("/run/hexalith/works-registry-access")
_OWNER = 0
_SHARED = ("dns", "trust", "private", "shared", "custody", "server")
_SECRETS = ("admin", "interactive", "handoff")
_LOCAL = ("scope", "container", "realm", "client", *_SECRETS, "gateway", "writer")
_PROCESSES = {"writer", "gateway", "server"}
_CALLER_COMMANDS = ("deliver-interactive", "handover")
# Per-operation deadlines remain enforced by the confidential server. The
# manager waits for the bounded sequence, never past the signed release.
_CALLER_SECONDS = {"login": 30, "exercise": 30 * (54 + 1)}
_EXERCISE_COMMANDS = (*_CALLER_COMMANDS, *_CALLER_SECONDS)
_MAX_ATTEMPTS = 3


class _Busy(BlockingIOError):
    """A concurrent lock holder is expected on periodic timer ticks."""


def _now():
    return int(time.time())


def _boot():
    return _uuid(Path("/proc/sys/kernel/random/boot_id").read_text().strip())


def _process(pid):
    _require(type(pid) is int and pid > 1)
    try:
        fields = Path(f"/proc/{pid}/stat").read_bytes().rsplit(b") ", 1)[1].split()
    except (FileNotFoundError, ProcessLookupError):
        return None
    if fields[0] in (b"Z", b"X"):
        return None
    return {"pid": pid, "boot": _boot(), "start": int(fields[19])}


def _stop(identity):
    # Pin before comparing. A numeric PID is never a signal target.
    fd = os.pidfd_open(identity["pid"])
    try:
        _require(_process(identity["pid"]) == identity)
        signal.pidfd_send_signal(fd, signal.SIGTERM)
        poll = select.poll()
        poll.register(fd, select.POLLIN)
        if not poll.poll(int(_remaining(2) * 1000)):
            signal.pidfd_send_signal(fd, signal.SIGKILL)
            _require(poll.poll(int(_remaining(2) * 1000)))
        _require(_process(identity["pid"]) is None)
    finally:
        os.close(fd)


def _systemd():
    for suffix in ("timer", "service"):
        unit = "works-registry-recovery." + suffix
        raw = subprocess.run(
            ["/usr/bin/systemctl", "show", "--all", unit, "--property=LoadState,NeedDaemonReload,ActiveState,"
             "UnitFileState,FragmentPath,DropInPaths,Result,ExecMainStatus"], capture_output=True, check=True,
            env={}, timeout=_remaining(3)).stdout.decode()
        state = dict(line.split("=", 1) for line in raw.splitlines())
        path = Path(state["FragmentPath"])
        _require(state["LoadState"] == "loaded" and state["NeedDaemonReload"] == "no"
                 and not state["DropInPaths"] and path.is_absolute()
                 and path.read_bytes() == (Path(__file__).parent / "systemd" / unit).read_bytes())
        if suffix == "timer":
            _require(state["ActiveState"] == "active" and state["UnitFileState"] == "enabled")
        else:
            _require(state["ActiveState"] in ("inactive", "activating", "active")
                     and state["Result"] == "success" and state["ExecMainStatus"] == "0")
    # Use the unit's isolated interpreter and installed location. Import
    # the worker and its lazy dependencies without invoking the job.
    subprocess.run(
        ["/usr/bin/python3", "-I", "-B", "-c",
         "import sys; sys.path.insert(0, '/usr/lib/hexalith/works-registry'); "
         "import recovery, enrollment, keycloak_admin, operator_service; "
         "sys.exit(0 if callable(recovery.service) and all(m.__file__ == sys.path[0] + '/' + m.__name__ + '.py' "
         "for m in (recovery, enrollment, keycloak_admin, operator_service)) else 1)"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, env={}, timeout=_remaining(3))


def _call(binding, action, label, identity=None):
    """Fixed host ABI. No executable, selector or capability from the peer.

    The observer returns {request, label, identity, state} after an exact ID
    AND label lookup. 'unused' attests no allocation, 'removed' a tombstone
    for the original identity (zero remaining links for an inode). 'inactive'
    is a retained offline scope. Retire compares the same pair atomically.
    Fence closes a single-use allocation label and drains any in-flight
    effect before inspect-fence can attest it. The allocator checks the
    deadline and authorize_allocation at commit under that same host fence.
    For access, observe the pinned server's anonymous inode before linking.
    For enrollment, compare the protected intent digest, original realm/key,
    client and subject CREATE ownership before logout/deletion. Only the
    observer may attest the subject absent and all direct/offline sessions
    revoked. No caller, enrollment credential or boot file is needed.
    Probe both independently provisioned identities before permitting work.
    """
    observer = action in ("inspect", "inspect-fence", "inspect-enrollment", "probe-observer")
    program = "/usr/libexec/hexalith/works-registry-" + ("observe" if observer else "retire")
    request = {"request": str(uuid4()), "authority": binding["observerRef" if observer else "recoveryAuthorityRef"],
               "action": action, "label": label, "identity": identity}
    result = subprocess.run([program], input=_canonical(request), stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, env={}, check=True, timeout=_remaining(3))
    if not observer and action != "probe-recovery":
        return
    _require(len(result.stdout) <= 8192)
    reply = _parse(result.stdout)
    _require(set(reply) == {"request", "label", "identity", "state"}
             and reply["request"] == request["request"] and reply["label"] == label)
    return reply


def _armed(binding):
    _systemd()
    label = {"run": binding["runId"], "inventory": binding["inventoryRef"]}
    for kind, ref in (("observer", "observerRef"), ("recovery", "recoveryAuthorityRef")):
        result = _call(binding, "probe-" + kind, label)
        _require(result["state"] == "ready" and result["identity"] == binding[ref])


def _triple(resource):
    value = asdict(resource)
    _require(set(value) == {"RunId", "EnrollmentId", "RealmInstance"}
             and len({_uuid(v) for v in value.values()}) == 3)
    return value


def _start(data, resource):
    triple = _triple(resource)
    index, = [i for i, item in enumerate(data["starts"]) if item["resource"] == triple]
    return index


def _record(directory, data):
    raw = _canonical({"state": data, "digest": _digest(_canonical(data))})
    _require(len(raw) <= 32768)
    fd = os.open(".writing", os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=directory)
    try:
        _require(os.write(fd, raw) == len(raw))
        os.fsync(fd)
    finally:
        os.close(fd)
    os.replace(".writing", "journal", src_dir_fd=directory, dst_dir_fd=directory)
    os.fsync(directory)


class _Journal:
    def __init__(self, directory, data):
        self.directory, self.data = directory, data
        self._approval_stamps = None

    def sync(self):
        _record(self.directory, self.data)

    @contextmanager
    def guard(self):
        try:
            yield
        except Exception:
            if self.data["phase"] == "open":
                _quarantine(self)
            raise ValueError("registry-unavailable") from None

    def current(self):
        """Check approval after the last provider call and immediately before use."""
        data = self.data
        binding = data["binding"]
        if self._approval_stamps is None:
            components = binding.get("components", False)
            self._approval_stamps, _ = decisions.preparation_snapshot(components, _OWNER)
            read = decisions.component_binding if components else decisions.recovery_binding
            _require(read(binding["runId"], _OWNER) == binding)
        # A lock never spans an allocator. Within it, the same signed files
        # must still be live after every external probe and durable write.
        decisions._recheck(decisions._INFRA_ROOTS if binding.get("components") else decisions._ROOTS,
                           _OWNER, self._approval_stamps)
        _require(_process(data["owner"]["pid"]) == data["owner"]
                 and "cancelled" not in os.listdir(self.directory)
                 and _now() < _time(binding["expires"]).timestamp())
        if data["flight"]:
            _require(_now() < data["flight"]["deadline"])
        _require(all(f["published"] or _now() < f["deadline"] for f in data["files"]))
        _remaining()

    def verify(self, number, entry=None, *, pending=False):
        data = self.data
        _require(data["phase"] == "open" and data["current"] == number)
        _require(pending or not data["flight"])
        with self.guard():
            self._verify_lease(number)
            if entry is not None:
                from enrollment import _private
                self.check_entry(number, entry)
                _require(_digest(_private(f"handoff-{number}.json")) == entry["handoff"])
                self.require_server_read_deadline(entry)
            self.current()

    def require_server_read_deadline(self, entry):
        from enrollment import _clock
        start = self.data["starts"][entry["number"] - 1]
        _require(start.get("serverRead") is True or _clock() < entry["since"] + 30)

    def confirm_server_read(self, entry):
        # A select or secret response alone does not establish that the
        # confidential server reached its first authority callback.
        start = self.data["starts"][entry["number"] - 1]
        if not start.get("serverRead"):
            with self.guard():
                self.require_server_read_deadline(entry)
                start["serverRead"] = True
                self.sync()
                self.current()

    def check_entry(self, number, entry):
        start = self.data["starts"][number - 1]
        binding = self.data["binding"]
        _require(entry["resource"] == start["resource"] and entry["run"] == binding["run"]
                 and entry["selection"] == binding["selection"]
                 and all(item["identity"] is not None for item in start["items"].values())
                 and all(item["identity"] is not None for item in self.data["shared"].values()))
        _require(start["items"]["client"]["identity"] == entry["client"])
        if start["enrollment"]:
            _require(start["enrollment"]["intent"] == _digest(_canonical(entry)))

    def check_receipt(self, state):
        entry = state["intent"]
        number = entry["number"]
        self.check_entry(number, entry)
        proof = self.data["starts"][number - 1]["enrollment"]
        _require(proof["intent"] == state["receipt"]["intent"])
        if "active" in state:
            _require(proof["credential"] == state["active"])
        if "subject" in proof:
            _require(proof["subject"] == _digest(entry["subject"].encode()))
        return proof

    def _verify_lease(self, number):
        data = self.data
        _armed(data["binding"])
        if number == 2:
            _require(_gone(self, 0, "writer") and _gone(self, 0, "realm")
                     and _inspect(self, 0, "scope", _item(data, 0, "scope")) == "inactive")
        for index, kinds in ((0, _SHARED), (number - 1, _LOCAL)):
            for kind in kinds:
                item = _item(data, index, kind)
                if item["pending"] and not _in_flight(data, index, kind):
                    _require(item["identity"] is not None and _inspect(self, index, kind, item) == "owned")
        if data["shared"]["custody"]["identity"] is not None:
            _check_files(self)

    def mutation(self, entry, name, identity):
        self.verify(entry["number"], entry)
        start = self.data["starts"][entry["number"] - 1]
        with self.guard():
            _require(name not in start["enrollment"])
            start["enrollment"][name] = identity
            self.sync()
            self.current()


def _load(directory):
    raw = _parse(_file(directory, "journal", _OWNER)[1])
    data = raw["state"]
    _require(set(raw) == {"state", "digest"} and _digest(_canonical(data)) == raw["digest"]
             and data["version"] == 2 and len(data["starts"]) == 2
             and set(data["shared"]) == set(_SHARED)
             and all(set(start["items"]) == set(_LOCAL) for start in data["starts"]))
    return data


@contextmanager
def locked(*, creating=False):
    with decisions._budget(time.monotonic() + 30), _directory(_JOURNAL, _OWNER) as directory:
        try:
            fcntl.flock(directory, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise _Busy() from None
        names = set(os.listdir(directory))
        if creating:
            _require(not names)
            yield _Journal(directory, {})
            return
        _require(names - {"cancelled"} in ({"journal"}, {"journal", ".writing"}))
        data = _load(directory)
        # An interrupted atomic write never licensed the next effect. The
        # previous durable intent still covers any effect awaiting readback.
        if ".writing" in names:
            info = os.stat(".writing", dir_fd=directory, follow_symlinks=False)
            _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == _OWNER
                     and stat.S_IMODE(info.st_mode) == 0o600)
            os.unlink(".writing", dir_fd=directory)
        yield _Journal(directory, data)


def arm(first, second, owner_pid, *, components=False, expected=None):
    """Reserve BOTH starts before the first allocation. No active caller needed later."""
    from enrollment import _inventory

    with decisions._budget(time.monotonic() + 30), locked(creating=True) as journal, _inventory() as (_, entries):
        resources = [_triple(first), _triple(second)]
        _require(not entries and first.RunId == second.RunId and len({
            value for resource in resources for value in resource.values()}) == 5)
        read = decisions.component_binding if components else decisions.recovery_binding
        binding = read(first.RunId, _OWNER)
        _require(expected is None or expected == binding)
        _armed(binding)
        owner = _process(owner_pid)
        _require(owner and _now() < _time(binding["expires"]).timestamp())

        def intents(kinds):
            return {kind: {"id": str(uuid4()), "pending": False, "identity": None} for kind in kinds}

        journal.data = {
            "version": 2, "flight": None, "binding": binding, "owner": owner, "phase": "open", "current": 1,
            "starts": [{"resource": r, "items": intents(_LOCAL), "enrollment": {}} for r in resources],
            "shared": intents(_SHARED), "files": [], "failures": 0, "attempts": [],
        }
        with journal.guard():
            journal.current()
            journal.sync()


def _item(data, index, kind):
    if kind in _SHARED:
        _require(index == 0)
        return data["shared"][kind]
    start = data["starts"][index]
    if kind in start.get("commands", {}):
        return start["commands"][kind]
    return start["items"][kind]


def _label(data, index, kind, item):
    binding = data["binding"]
    label = {"resource": data["starts"][index]["resource"], "kind": kind, "allocation": item["id"],
             "scope": binding["scopeRefs"][index], "owner": binding["cleanupOwnerRef"],
             "inventory": binding["inventoryRef"]}
    if kind == "access":
        label["server"] = data["shared"]["server"]["identity"]
    elif "deadline" in item:
        label["deadline"] = item["deadline"]
    return label


def _file_id(info):
    return {"device": os.major(info.st_dev) + (os.minor(info.st_dev) << 32), "inode": info.st_ino}


def _validate_id(data, index, kind, identity):
    if kind in _PROCESSES:
        _require(set(identity) == {"pid", "boot", "start"} and _uuid(identity["boot"]) == data["owner"]["boot"]
                 and type(identity["start"]) is int and identity["start"] > 0
                 and type(identity["pid"]) is int and identity["pid"] > 1 and identity != data["owner"])
    elif kind == "container":
        _require(re.fullmatch("[0-9a-f]{64}", identity))
    elif kind in _SECRETS:
        _require(set(identity) == {"directory", "file"})
        for file in identity.values():
            _validate_id(data, index, "access", file)
    elif kind in ("custody", "access"):
        extra = {"uid"} if kind == "custody" else set()
        _require(set(identity) == {"device", "inode"} | extra
                 and all(type(n) is int and n >= 0 for n in identity.values()) and identity["inode"] > 0)
    else:
        _uuid(identity)
        if kind == "realm":
            _require(identity == data["starts"][index]["resource"]["RealmInstance"])
        elif kind == "scope":
            _require(identity == data["binding"]["scopeRefs"][index])


def _secret_names(index):
    number = index + 1
    return {"admin": f"admin-{number}", "interactive": f"interactive-{number}", "handoff": f"handoff-{number}.json"}


def _secret(index, kind):
    from enrollment import _BOOT

    with _directory(_BOOT, _OWNER) as directory:
        return {"directory": _file_id(os.fstat(directory)),
                "file": _inspect_file(directory, _secret_names(index)[kind], _OWNER)}


def _check_secret(index, kind, state, identity):
    from enrollment import _BOOT

    if state == "owned":
        _require(_secret(index, kind) == identity)
    else:
        # Even loss of the entire tmpfs requires an independent tombstone.
        _require(state in ("removed", "unused"))
        try:
            _BOOT.lstat()
        except FileNotFoundError:
            return
        with _directory(_BOOT, _OWNER) as directory:
            _require(_secret_names(index)[kind] not in os.listdir(directory))


def _inspect(journal, index, kind, item):
    data = journal.data
    label = _label(data, index, kind, item)
    reply = _call(data["binding"], "inspect", label, item["identity"])
    state, identity = reply["state"], reply["identity"]
    _require(reply["label"] == label and (state in ("owned", "inactive", "removed", "unused")
                                          or kind == "access" and state == "anonymous"))
    if kind in _SECRETS:
        _check_secret(index, kind, state, identity)
    if state == "unused":
        _require(identity is None and item["identity"] is None)
    else:
        _require(item["pending"] and (state != "inactive" or kind == "scope"))
        _validate_id(data, index, kind, identity)
        if item["identity"] is None:
            _require(data["phase"] != "closed" and (kind != "access" or state == "removed"))
            # Lost allocation reply. Only the exact independent owner label
            # allows adoption, and the discovered ID is durable before use.
            item["identity"] = identity
            journal.sync()
        _require(identity == item["identity"])
        if kind in _PROCESSES:
            actual = _process(identity["pid"])
            if state == "owned":
                _require(actual == identity)
            else:
                _require(actual is None or actual["boot"] != identity["boot"])
    return state


def _in_flight(data, index, kind):
    flight = data["flight"]
    return flight and (flight["index"], flight["kind"]) == (index, kind)


def exercising(data, index):
    return data.get("caller") is True and any(_in_flight(data, index, kind) for kind in ("login", "exercise"))


def _fence(journal):
    """No effect may commit after the independent drain acknowledgement."""
    data = journal.data
    flight = data["flight"]
    if not flight:
        return
    index, kind = flight["index"], flight["kind"]
    item = _item(data, index, kind)
    label = _label(data, index, kind, item)

    def fenced():
        proof = _call(data["binding"], "inspect-fence", label, item["id"])
        _require(proof["label"] == label and proof["identity"] == item["id"]
                 and proof["state"] in ("open", "fenced"))
        return proof["state"] == "fenced"

    if not fenced():
        try:
            _call(data["binding"], "fence", label, item["id"])
        except Exception:
            data["failures"] += 1
            journal.sync()
        _require(fenced())
    data["flight"] = None
    journal.sync()


def authorize_allocation(label):
    """The protected allocator calls this at commit inside its one-use host fence."""
    with locked() as journal:
        data = journal.data
        flight = data["flight"]
        _require(flight)
        index, kind = flight["index"], flight["kind"]
        _require(kind in _SHARED or kind in _LOCAL)
        item = _item(data, index, kind)
        with journal.guard():
            _require(_label(data, index, kind, item) == label)
            if data["binding"].get("components"):
                _require(index == 0 and kind in decisions._COMPONENTS and kind in data["binding"]["operations"])
            _require(_inspect(journal, index, kind, item) == "unused")
            journal.verify(index + 1, pending=True)
            stamps, binding = journal._approval_stamps, data["binding"]

    def recheck():
        # A multi-step allocation can cross an external command boundary.
        # Recheck the original approval, cancellation and flight on each
        # subsequent effect without holding the journal across that command.
        with locked() as live:
            data = live.data
            _require(data["phase"] == "open" and data["binding"] == binding
                     and data["current"] == index + 1 and _in_flight(data, index, kind)
                     and _label(data, index, kind, _item(data, index, kind)) == label)
            live._approval_stamps = stamps
            # The in-flight resource has no final ownership proof yet. All
            # earlier leases, including the independent timer, must still hold.
            live.verify(index + 1, pending=True)

    return recheck


@contextmanager
def allocation(resource, kind):
    """Durably issue one bounded label. Never hold the journal across caller work."""
    _require(kind in _SHARED or kind in _LOCAL)
    with decisions._budget(time.monotonic() + 30):
        with locked() as journal:
            data = journal.data
            index = _start(data, resource)
            if data["binding"].get("components"):
                _require(index == 0 and kind in decisions._COMPONENTS and kind in data["binding"]["operations"])
            item = _item(data, index, kind)
            journal.verify(index + 1)
            _require(not item["pending"])
            with journal.guard():
                _require(_inspect(journal, index, kind, item) == "unused")
                deadline = min(_now() + 30, int(_time(data["binding"]["expires"]).timestamp()))
                item.update(pending=True, deadline=deadline)
                data["flight"] = {"index": index, "kind": kind, "deadline": deadline}
                journal.sync()
                label = _label(data, index, kind, item)
                journal.current()

        try:
            yield label
        except BaseException:
            # Even an uncatchable crash leaves the bounded flight for the timer.
            with locked() as journal:
                if journal.data["phase"] == "open" and _in_flight(journal.data, index, kind):
                    _quarantine(journal)
            raise
        with locked() as journal:
            data = journal.data
            _require(data["phase"] == "open" and _in_flight(data, index, kind))
            with journal.guard():
                item = _item(data, index, kind)
                _require(_label(data, index, kind, item) == label)
                _fence(journal)
                _require(_inspect(journal, index, kind, item) == "owned")
                journal.verify(index + 1)
                _require(_now() < deadline)


@contextmanager
def command(resource, kind, binding, *, check_catalog=None):
    """Issue a single-use VM command. Its drain is separate from all lifetime labels."""
    import enrollment

    budget = 30 + _CALLER_SECONDS.get(kind, 0)
    with decisions._budget(time.monotonic() + budget):
        with locked() as journal:
            data = journal.data
            index = _start(data, resource)
            number = index + 1
            _require(data["binding"] == binding)
            journal.verify(number)
            start = data["starts"][index]
            _require(_item(data, index, "scope")["identity"] == binding["scopeRefs"][index])
            commands = start.setdefault("commands", {})
            order = _EXERCISE_COMMANDS if data.get("caller") else _CALLER_COMMANDS
            deadline = min(_now() + budget, int(_time(binding["expires"]).timestamp()))
            if binding.get("components"):
                _require(index == 0 and "probe" in binding["operations"] and check_catalog is None)
                order = binding["probes"]
            else:
                exercising = kind in ("login", "exercise")
                _require(check_catalog is not None and bool(start.get("serverRead")) == exercising)
                with enrollment._inventory() as (_, entries):
                    state = enrollment._active(entries, resource)
                    journal.check_receipt(state)
                    if not exercising:
                        deadline = min(deadline, state["intent"]["since"] + 30)
            _require(len(commands) < len(order) and set(commands) == set(order[:len(commands)])
                     and all(item.get("complete") is True for item in commands.values())
                     and kind == order[len(commands)] and _now() < deadline)
            item = commands[kind] = {"id": str(uuid4()), "deadline": deadline}
            label = _label(data, index, kind, item)
            data["flight"] = {"index": index, "kind": kind, "deadline": deadline}
            journal.sync()
            # Recheck after the intent is durable. Release both locks before
            # the command so the timer and authenticated callbacks can run.
            if check_catalog is None:
                journal.verify(number, pending=True)
            else:
                with enrollment._inventory() as (_, entries):
                    current = enrollment._active(entries, resource)
                    _require(current == state)
                    check_catalog(journal, number)
                    enrollment._fresh(journal, current, None, pending=True)
            journal.current()

        yield label

        with locked() as journal:
            data = journal.data
            _require(data["phase"] == "open" and _in_flight(data, index, kind)
                     and _label(data, index, kind, _item(data, index, kind)) == label)
            with journal.guard():
                _fence(journal)
                journal.verify(number)
                _require(_now() < deadline)
                _item(data, index, kind)["complete"] = True
                journal.sync()
                journal.current()


@contextmanager
def _custody(data):
    identity = data["shared"]["custody"]["identity"]
    with _directory(_CUSTODY, identity["uid"]) as directory:
        _require(_file_id(os.fstat(directory)) | {"uid": identity["uid"]} == identity)
        yield directory, identity["uid"]


def _inspect_file(directory, name, uid):
    info = os.stat(name, dir_fd=directory, follow_symlinks=False)
    _require(stat.S_ISREG(info.st_mode) and info.st_uid == uid and info.st_nlink == 1
             and stat.S_IMODE(info.st_mode) in (0o400, 0o600) and info.st_size <= 32768
             and (name != "access" or info.st_size > 0))
    return _file_id(info)


def _staging(item):
    return "access." + item["id"].replace("-", "")


def _check_files(journal):
    """Retry only forward progress through the registered link and rename."""
    current = [f for f in journal.data["files"] if not f["retired"]]
    pending = current[-1] if current and not current[-1]["published"] else None
    original = current[:-1] if pending else current
    _require(len(original) <= 1 and all(f["published"] for f in original))
    base = {"access": original[0]["identity"]} if original else {}
    layouts = [base]
    states = [["owned"] * len(original)]
    if pending:
        identity = pending["identity"]
        states[0].append("anonymous" if identity else "unused")
        if identity:
            layouts.extend([base | {_staging(pending): identity}, {"access": identity}])
            states.extend([["owned"] * len(current), ["removed"] * len(original) + ["owned"]])

    def snapshot():
        with _custody(journal.data) as (directory, uid):
            names = os.listdir(directory)
            result = {}
            for name in names:
                try:
                    result[name] = _inspect_file(directory, name, uid)
                except FileNotFoundError:
                    # rename can consume the staging name after readdir.
                    _require(len(layouts) == 3 and name == _staging(pending)
                             and set(names) <= {"access", name} and os.listdir(directory) == ["access"]
                             and _inspect_file(directory, "access", uid) == pending["identity"])
                    return 2
            return layouts.index(result)

    before = snapshot()
    for _ in layouts:
        observed = [_inspect(journal, item["index"], "access", item) for item in current]
        after = snapshot()
        _require(after >= before)
        for i, state in enumerate(observed):
            _require(any(expected[i] == state for expected in states[before:after + 1]))
        if after == before:
            return
        before = after
    raise ValueError("registry-unavailable")


def track(resource, operation, value):
    """Pin an anonymous inode before acknowledging permission to create a link."""
    import enrollment

    nonce, device, inode = value.split(":")
    _uuid(nonce)
    _require(re.fullmatch(r"[0-9]{1,20}", device) and re.fullmatch(r"[0-9]{1,20}", inode))
    observed = {"device": int(device), "inode": int(inode)}
    with locked() as journal, enrollment._inventory() as (_, entries):
        data = journal.data
        index = _start(data, resource)
        entry = enrollment._active(entries, resource)["intent"]
        journal.verify(index + 1, entry, pending=exercising(data, index))
        with journal.guard():
            files = data["files"]
            with _custody(data) as (directory, uid):
                if operation == "stage":
                    _require(_file_id(os.fstat(directory)) == observed and all(f["published"] for f in files)
                             and all(f["id"] != nonce for f in files))
                    # Preserve space for the second enrollment and cleanup
                    # attempts even under repeated rotations.
                    _require(len(_canonical(data)) < 28672)
                    files.append({"id": nonce, "index": index, "identity": None, "pending": True,
                                  "published": False, "retired": False, "deadline": _now() + 30})
                else:
                    item = files[-1]
                    _require(item["id"] == nonce and item["index"] == index and not item["published"])
                    if operation == "created":
                        _require(item["identity"] is None and observed["device"] == _file_id(os.fstat(directory))["device"])
                        item["identity"] = observed
                        _require(_inspect(journal, index, "access", item) == "anonymous")
                    else:
                        _require(operation == "publish" and item["identity"] == observed
                                 and _inspect_file(directory, "access", uid) == observed)
                        for old in files[:-1]:
                            if not old["retired"]:
                                _require(_inspect(journal, old["index"], "access", old) == "removed")
                                old["retired"] = True
                        item["published"] = True
            journal.sync()
            enrollment._bound(entry)
            journal.verify(index + 1, entry, pending=exercising(data, index))


def _files_removed(journal, *, remove, index=None):
    data = journal.data
    names = {}
    for item in data["files"]:
        if index is not None and item["index"] != index:
            continue
        state = _inspect(journal, item["index"], "access", item)
        if state in ("removed", "unused"):
            continue
        _require(state == "owned" and remove)
        _require(not item["retired"])
        names[_staging(item)] = item
    custody = data["shared"]["custody"]
    if _inspect(journal, 0, "custody", custody) in ("unused", "removed"):
        try:
            _CUSTODY.lstat()
        except FileNotFoundError:
            return not names
        return False
    with _custody(data) as (directory, uid):
        # A crash can land after rename and before publication acknowledgement.
        # Enumerate the whole private directory and preflight all names first.
        owned = []
        for name in os.listdir(directory):
            identity = _inspect_file(directory, name, uid)
            key, = [k for k, item in names.items() if item["identity"] == identity]
            item = names.pop(key)
            _require(name == "access" or (name == key and not item["published"]))
            owned.append((name, item))
        _require(not names)
        for name, item in owned:
            fd = os.open(name, os.O_PATH | os.O_NOFOLLOW, dir_fd=directory)
            try:
                _require(_file_id(os.fstat(fd)) == item["identity"] == _inspect_file(directory, name, uid))
                os.unlink(name, dir_fd=directory)
                os.fsync(directory)
                _require(os.fstat(fd).st_nlink == 0)
            finally:
                os.close(fd)
            _require(_inspect(journal, item["index"], "access", item) == "removed")
        return not os.listdir(directory)


def _gone(journal, index, kind):
    item = _item(journal.data, index, kind)
    return _inspect(journal, index, kind, item) in ("unused", "removed")


def _retire(journal, index, kind, *, retain=False):
    data = journal.data
    item = _item(data, index, kind)
    expected = ("inactive",) if retain else ("removed", "unused")
    state = _inspect(journal, index, kind, item)
    if state in expected:
        return
    _require(state == "owned" or kind == "scope" and state == "inactive")
    try:
        if kind in _PROCESSES:
            _stop(item["identity"])
        else:
            _call(data["binding"], "deactivate" if retain else "retire",
                  _label(data, index, kind, item), item["identity"])
    except Exception:
        # A lost response says nothing about the effect.
        data["failures"] += 1
        journal.sync()
    _require(_inspect(journal, index, kind, item) in expected)


def revocation(journal, state, *, command):
    """Both protected programs must independently resolve this exact intent.

    'revoked' attests verified absence AND empty online/offline sessions.
    'absent' alone is partial proof. A failed or conflicting CREATE never
    licenses logout, even if an account happens to match the subject ID.
    """
    entry = state["intent"]
    index = entry["number"] - 1
    data = journal.data
    proof = journal.check_receipt(state)
    _require("conflict" not in state)
    realm = _item(data, index, "realm")
    _require(realm["identity"] == entry["resource"]["RealmInstance"])
    label = _label(data, index, "enrollment", realm)
    identity = {"intent": proof["intent"], "realm": realm["identity"], "client": entry["client"],
                "subject": _digest(entry["subject"].encode()), "principal": entry["principal"],
                "key": _digest(entry["key"].encode()), "importAttempted": "subject" in proof}
    if command:
        _call(data["binding"], "revoke", label, identity)
        return
    reply = _call(data["binding"], "inspect-enrollment", label, identity)
    _require(reply["label"] == label and reply["identity"] == identity
             and reply["state"] in ("owned", "absent", "revoked"))
    return reply["state"]


def _revoke(journal, index, *, transition=False):
    import enrollment

    start = journal.data["starts"][index]
    resource = enrollment.WorksRegistryResource(**start["resource"])
    with enrollment._inventory() as (directory, entries):
        if index + 1 not in entries:
            _require(not transition and not set(start["enrollment"]) - {"intent"})
            return
        state = enrollment._owned(entries, resource)
        _require(state["intent"]["number"] == index + 1 and "conflict" not in state
                 and (not transition or "active" in state))
        result = enrollment._observe(journal, directory, state, resource)
        if not result.SessionsRevoked and "absent" not in state:
            try:
                enrollment._withdraw(journal, directory, state)
            except Exception:
                journal.data["failures"] += 1
                journal.sync()
            result = enrollment._observe(journal, directory, state, resource)
        _require(result.Resource == resource and result.SessionsRevoked
                 and result.GrantsRemoved and result.SubjectRemoved)


def _retire_realm(journal, index, *, transition=False):
    _retire(journal, index, "gateway")
    _revoke(journal, index, transition=transition)
    for kind in ("client", "realm", "container", *_SECRETS):
        _retire(journal, index, kind)
    _retire(journal, index, "scope", retain=transition)


def _quarantine(journal):
    journal.data["phase"] = "quarantine"
    journal.data["failures"] += 1
    journal.sync()


def transition(resource):
    """Operator-only. No second allocation until the first writer and realm are gone."""
    with decisions._budget(time.monotonic() + 30), locked() as journal:
        data = journal.data
        _require(not data["binding"].get("components") and _start(data, resource) == 0)
        journal.verify(1)
        data["phase"] = "transition"
        journal.sync()
        try:
            _retire(journal, 0, "writer")
            _retire_realm(journal, 0, transition=True)
            _require(_inspect(journal, 0, "server", data["shared"]["server"]) == "owned")
            _require(all(item["published"] for item in data["files"]))
            _check_files(journal)
            _require(decisions.recovery_binding(resource.RunId, _OWNER) == data["binding"])
            data.update(current=2, phase="open")
            journal.verify(2)
            journal.sync()
        except Exception:
            _quarantine(journal)
            raise ValueError("registry-unavailable") from None


def _observe(journal, index):
    import enrollment

    data = journal.data
    start = data["starts"][index]
    resource = enrollment.WorksRegistryResource(**start["resource"])
    with enrollment._inventory() as (_, entries):
        enrolled = index + 1 in entries
        if enrolled:
            state = enrollment._owned(entries, resource)
            _require(state["intent"]["number"] == index + 1 and "retired" in state)
            journal.check_receipt(state)
        else:
            _require(not set(start["enrollment"]) - {"intent"})
    realm = _gone(journal, index, "realm")
    client = _gone(journal, index, "client")
    return enrollment.WorksRegistryRemoval(
        resource, SessionsRevoked=enrolled or realm,
        GrantsRemoved=enrolled or realm,
        ClientRemoved=client, SubjectRemoved=enrolled or realm,
        RealmRemoved=realm, CredentialsRemoved=all(_gone(journal, index, k) for k in _SECRETS),
        FilesRemoved=_files_removed(journal, remove=False, index=index) and _gone(journal, 0, "custody"),
        ProcessesStopped=all(_gone(journal, i, k) for i, k in
                             ((index, "writer"), (index, "gateway"), (0, "server"), (index, "container"))),
        IsolatedResourcesRemoved=_gone(journal, index, "scope") and all(
            _gone(journal, 0, k) for k in ("private", "dns", "trust", "shared")))


def _verified(journal):
    reports = [_observe(journal, i) for i in (0, 1)]
    for start, report in zip(journal.data["starts"], reports, strict=True):
        flags = asdict(report)
        _require(flags.pop("Resource") == start["resource"] and len(flags) == 9
                 and all(value is True for value in flags.values()))
    return reports


def observe_all(resource):
    """Read-only. Never command teardown or claim closure for just one start."""
    from enrollment import WorksRegistryRemoval

    try:
        with locked() as journal:
            index = _start(journal.data, resource)
            if journal.data["phase"] != "closed":
                return WorksRegistryRemoval(resource)
            return _verified(journal)[index]
    except _Busy:
        with _directory(_JOURNAL, _OWNER) as directory:
            _reserved(directory, resource)
        return WorksRegistryRemoval(resource)


def _cleanup(journal):
    data = journal.data
    if data["phase"] == "closed":
        try:
            _verified(journal)
            return True
        except Exception:
            _quarantine(journal)
            return False
    if len(data["attempts"]) >= _MAX_ATTEMPTS:
        if data["phase"] != "quarantine":
            _quarantine(journal)
        return False
    now = _now()
    attempt = {"at": now, "late": now >= _time(data["binding"]["cleanupDeadlineUtc"]).timestamp(),
               "outcome": "interrupted"}
    data["attempts"].append(attempt)
    data["phase"] = "closing"
    journal.sync()
    try:
        _fence(journal)
        # Never destroy the means of stopping a writer, or its data, while
        # any registered writer could still be active.
        for index in (0, 1):
            _retire(journal, index, "writer")
        _require(all(_gone(journal, i, "writer") for i in (0, 1)))
        _retire(journal, 0, "server")
        for index in (0, 1):
            _retire_realm(journal, index)
        _require(_files_removed(journal, remove=True))
        for kind in ("custody", "private", "dns", "trust", "shared"):
            _retire(journal, 0, kind)
        _verified(journal)
        data["phase"] = "closed"
        attempt["outcome"] = "verified"
        journal.sync()
        return True
    except Exception:
        attempt["outcome"] = "unconfirmed"
        _quarantine(journal)
        return False


def _snapshot(directory):
    # _file compares stat stamps around open. A concurrent atomic replacement
    # may invalidate those stamps without changing the immutable reservation.
    for attempt in range(3):
        try:
            return _load(directory)
        except ValueError:
            if attempt == 2:
                raise


def _reserved(directory, resource):
    snapshot = _snapshot(directory)
    _start(snapshot, resource)
    return snapshot


def remove_all(resource):
    """Authenticated operator cancellation, failed bind, timeout or final exit."""
    with decisions._budget(time.monotonic() + 30):
        # The immutable triple is readable from either side of an atomic
        # journal replacement. Persist withdrawal even if the worker is busy.
        with _directory(_JOURNAL, _OWNER) as directory:
            _reserved(directory, resource)
            try:
                fd = os.open("cancelled", os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW,
                             0o600, dir_fd=directory)
            except FileExistsError:
                pass
            else:
                try:
                    os.fsync(fd)
                finally:
                    os.close(fd)
            os.fsync(directory)
        try:
            with locked() as journal:
                _start(journal.data, resource)
                return _cleanup(journal)
        except _Busy:
            return False


def service():
    """systemd oneshot. Expiry, owner loss, withdrawal and interrupted cleanup."""
    from enrollment import _inventory

    try:
        with decisions._budget(time.monotonic() + 30), locked() as journal:
            data = journal.data
            if data["phase"] == "closed":
                return 0
            if data["phase"] == "open":
                try:
                    journal.verify(data["current"], pending=True)
                    # A live enrollment holds both locks through activation. An
                    # unfinished intent or withdrawal seen here is abandoned.
                    with _inventory() as (_, entries):
                        current = entries.get(data["current"])
                        if current is not None:
                            journal.check_receipt(current)
                            _require("active" in current and "withdrawing" not in current)
                            journal.require_server_read_deadline(current["intent"])
                        else:
                            _require(not data["starts"][data["current"] - 1]["enrollment"])
                    journal.current()
                    return 0
                except Exception:
                    pass
            return 0 if _cleanup(journal) else 1
    except _Busy:
        return 0
    except Exception:
        return 1
