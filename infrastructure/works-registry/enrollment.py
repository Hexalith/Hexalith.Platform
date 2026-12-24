"""Private operator calls for one reserved two-start run. No listener or CLI.

The infrastructure owner supplies root-only handoff-N.json, admin-N and
interactive-N in BOOT. The immutable handoff binds the independently obtained
realm key, actual read-only SPI setting and one confidential placeholder to
the decision and selection digests. The owner delivers the random interactive
password and registry-<enrollment UUID> username privately to the mapped human.
The password file is needed only for import. The realm-local admin capability
is never used for cleanup. Neither credential enters STATE.

STATE is a separate, durable, root-only directory dedicated to this run.
Never replace or reset it on realm recreation. Under its exclusive lock each
start gets a create-only intent, optional activation, withdrawal and receipt.
A torn record quarantines the run. Only independent observation can retire it.
"""
import fcntl
import os
import re
import time
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path

import operator_service as decisions
import recovery
from keycloak_admin import CLIENT, PLACEHOLDER, POLICY, PREFIX, ImportConflict, KeycloakAdmin
from operator_service import (
    WorksRegistryRun, _canonical, _digest, _directory, _file, _hash, _parse, _require, _uuid,
)


_BOOT = Path("/run/hexalith/works-registry")
_STATE = Path("/var/lib/hexalith/works-registry-enrollment")
_OWNER = 0


@dataclass(frozen=True, slots=True, repr=False)
class WorksRegistryResource:
    RunId: str
    EnrollmentId: str
    RealmInstance: str


@dataclass(frozen=True, slots=True, repr=False)
class WorksRegistryStart:
    Run: WorksRegistryRun
    Number: int
    EnrollmentId: str
    RealmInstance: str
    SigningKey: str
    TaskId: str
    ParentId: str
    ChildId: str


@dataclass(frozen=True, slots=True, repr=False)
class WorksRegistryObservation:
    Selection: WorksRegistryStart
    IdentityApproved: bool
    OperatorApproved: bool
    ExecutionReleased: bool
    RealmReady: bool
    OrdinarySubject: bool
    EnrollmentActive: bool
    ClientId: str
    Surfaces: tuple
    Audiences: tuple
    Tenants: tuple
    Domains: tuple
    Permissions: tuple
    ActiveDirectSession: str | None

    def serialize(self):
        return _canonical(asdict(self))


@dataclass(frozen=True, slots=True, repr=False)
class WorksRegistryRemoval:
    Resource: WorksRegistryResource
    SessionsRevoked: bool = False
    GrantsRemoved: bool = False
    ClientRemoved: bool = False
    SubjectRemoved: bool = False
    RealmRemoved: bool = False
    CredentialsRemoved: bool = False
    FilesRemoved: bool = False
    ProcessesStopped: bool = False
    IsolatedResourcesRemoved: bool = False


def _private(name):
    with _directory(_BOOT, _OWNER) as directory:
        return _file(directory, name, _OWNER)[1]


def _clock():
    return time.time()


def _admin(journal, entry):
    with journal.guard():
        decisions._remaining()
        token = _private(f"admin-{entry['number']}").decode("ascii")
        return KeycloakAdmin(entry, token, _clock, journal.guard)


def _current(run_id, number):
    # Bracket read_run with the same protected generation. The public run
    # intentionally omits the private reference behind its subject UUID.
    snapshot = decisions._snapshot(decisions._ROOTS, _OWNER)
    selection, subject = decisions._selection(snapshot[1], run_id)
    run = decisions.read_run(run_id)
    _require(run and run.Subject == subject)
    raw = _private(f"handoff-{number}.json")
    handoff = _parse(raw)
    resource = WorksRegistryResource(run_id, _uuid(handoff["enrollment"]), _uuid(handoff["realm"]))
    principal, client = _uuid(handoff["principal"]), _uuid(handoff["clientId"])
    ids = {run_id, run.IdentityDecision, run.OperatorDecision, run.ExecutionRelease,
           subject, resource.EnrollmentId, resource.RealmInstance, principal, client}
    _require(len(ids) == 9 and principal != selection["ordinarySubjectRef"])
    secret = handoff["secret"]
    _require(re.fullmatch(r"[a-zA-Z0-9._~-]{32,128}", secret))
    expected = {
        "version": "26.6.4", "runDigest": _digest(run.serialize()),
        "selectionDigest": _digest(_canonical(selection)), "number": number,
        "enrollment": resource.EnrollmentId, "realm": resource.RealmInstance,
        "issuer": run.Issuer, "subjectRef": selection["ordinarySubjectRef"], "subject": subject,
        "inventoryRef": selection["inventoryRef"], "enrollmentRef": selection["enrollmentRef"],
        "scopeRef": selection["scopeRefs"][number - 1], "operatorRef": selection["operatorRef"],
        "principal": principal, "clientId": client, "client": CLIENT, "placeholder": PLACEHOLDER,
        "secret": secret, "signingKey": handoff["signingKey"],
        "interactiveDigest": _hash(handoff["interactiveDigest"]),
        "KC_SPI_USER_PROFILE__DECLARATIVE_USER_PROFILE__READ_ONLY_ATTRIBUTES": PREFIX + "*",
    }
    _require(_canonical(handoff) == _canonical(expected))
    decisions._recheck(decisions._ROOTS, _OWNER, snapshot[0])
    entry = {
        "resource": asdict(resource), "number": number, "handoff": _digest(raw),
        "run": expected["runDigest"], "selection": expected["selectionDigest"],
        "subject": subject, "principal": principal, "client": client, "key": handoff["signingKey"],
        "secret": _digest(secret.encode("ascii")), "interactive": expected["interactiveDigest"],
    }
    _require(entry["secret"] != entry["interactive"])
    return run, entry, secret, selection["maximumAccessSeconds"]


def _bound(entry):
    run, current, secret, maximum = _current(entry["resource"]["RunId"], entry["number"])
    _require(current | {"since": entry["since"]} == entry)
    return run, secret, maximum


def _append(directory, name, value):
    data = _canonical(value | {"phase": name})
    _require(len(data) <= 32768)
    decisions._remaining()
    fd = os.open(name, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600, dir_fd=directory)
    try:
        _require(os.write(fd, data) == len(data))
        os.fsync(fd)
    finally:
        os.close(fd)
    os.fsync(directory)


def _record(directory, name):
    record = _parse(_file(directory, name, _OWNER)[1])
    _require(record.pop("phase") == name)
    return record


def _check_next(first, second):
    _require(first["run"] == second["run"] and first["selection"] == second["selection"]
             and first["subject"] == second["subject"] and first["since"] <= second["since"]
             and first["resource"]["RunId"] == second["resource"]["RunId"]
             and first["key"] != second["key"] and first["client"] != second["client"]
             and {first["secret"], first["interactive"]}.isdisjoint({second["secret"], second["interactive"]}))
    ids = {e["resource"][k] for e in (first, second) for k in ("EnrollmentId", "RealmInstance")}
    _require(len(ids) == 4)


@contextmanager
def _inventory():
    with _directory(_STATE, _OWNER) as directory:
        fcntl.flock(directory, fcntl.LOCK_EX | fcntl.LOCK_NB)
        entries = {}
        names = set(os.listdir(directory))
        for number in (1, 2):
            prefix = str(number) + "."
            if prefix + "intent" not in names:
                break
            names.remove(prefix + "intent")
            intent = _record(directory, prefix + "intent")
            _require(intent["number"] == number)
            resource = WorksRegistryResource(**intent["resource"])
            _require(len({_uuid(value) for value in asdict(resource).values()}) == 3)
            if number == 2:
                _require("active" in entries[1] and "retired" in entries[1])
                _check_next(entries[1]["intent"], intent)
            receipt = {"intent": _digest(_canonical(intent)), "resource": intent["resource"]}
            state = {"intent": intent, "receipt": receipt}
            for phase in ("conflict", "active", "withdrawing", "absent", "retired"):
                name = prefix + phase
                if name in names:
                    names.remove(name)
                    record = _record(directory, name)
                    if phase == "active":
                        state[phase] = _uuid(record.pop("credential"))
                    else:
                        state[phase] = True
                    _require(record == receipt)
            _require("absent" not in state or "withdrawing" in state)
            _require("retired" not in state or "absent" in state)
            _require("conflict" not in state or len(state) == 3)
            entries[number] = state
        _require(not names)
        yield directory, entries


def _observation(journal, entry, admin, session, credential=None):
    run, secret, maximum = _bound(entry)
    not_before = admin.policy(secret, maximum)
    actual, user_not_before = admin.grants()
    with journal.guard():
        _require(credential is None or actual == credential)
    if session is not None:
        live = admin.direct(session, max(not_before, user_not_before), actual)
        # A session lookup and a grant lookup are separate Admin REST reads.
        # Withhold the result on drift across the login evidence.
        _require(admin.policy(secret, maximum) == not_before)
        current = admin.grants()
        with journal.guard():
            _require(current[0] == actual)
        _require(current[1] == user_not_before and admin.get(admin.user + "/sessions") == [live])
    else:
        _require(credential is not None or admin.get(admin.user + "/sessions") == [])
    admin.fence()
    _bound(entry)
    number = entry["number"]
    addresses = POLICY["streams"][number - 1]
    work = [name.removeprefix("work/") for name in addresses[:3]]
    _require(len(set(work)) == 3 and not set(addresses[:3]).intersection(POLICY["streams"][2 - number]))
    start = WorksRegistryStart(run, number, entry["resource"]["EnrollmentId"],
                               entry["resource"]["RealmInstance"], entry["key"], *work)
    return WorksRegistryObservation(
        start, True, True, True, True, True, True, CLIENT, (POLICY["surface"],),
        (POLICY["audience"],), (run.Tenant,), tuple(POLICY["domains"]), tuple(POLICY["permissions"]), session,
    ), actual


def _before_effect(journal, entry, admin, *, password=False):
    # The journal probes external providers. Recheck the live realm and
    # immutable handoff after those probes before changing the subject.
    with journal.guard():
        if password:
            admin.grants(before_password=True)
        admin.fence()
        _bound(entry)
        journal.current()


def enroll(run_id: str, number: int) -> WorksRegistryObservation | None:
    """Import once per start, then positively verify identity and grants before activation."""
    try:
        _require(type(number) is int and number in (1, 2))
        with recovery.locked() as journal, _inventory() as (directory, entries):
            journal.verify(number)
            _require(number == len(entries) + 1)
            if number == 2:
                _require("active" in entries[1] and "retired" in entries[1])
            _require(run_id == journal.data["binding"]["runId"])
            with journal.guard():
                _, entry, secret, maximum = _current(run_id, number)
                entry["since"] = int(_clock())
                journal.verify(number, entry)
                if number == 2:
                    _check_next(entries[1]["intent"], entry)
            password = _private(f"interactive-{number}")
            _require(re.fullmatch(rb"[A-Za-z0-9_-]{32,128}", password) and _digest(password) == entry["interactive"])
            admin = _admin(journal, entry)
            update = admin.policy(secret, maximum, preparing=True)
            with journal.guard():
                _require(admin.find() is None)
            journal.mutation(entry, "intent", _digest(_canonical(entry)))
            _append(directory, f"{number}.intent", entry)
            admin.fence()
            _bound(entry)
            if update is not None:
                journal.mutation(entry, "profile", entry["resource"]["RealmInstance"])
                admin.install_profile(update, lambda: _before_effect(journal, entry, admin))
            admin.policy(secret, maximum)
            with journal.guard():
                _require(admin.find() is None)
            admin.fence()
            _bound(entry)
            try:
                journal.mutation(entry, "subject", _digest(entry["subject"].encode()))
                _before_effect(journal, entry, admin)
                admin.import_user()
            except ImportConflict:
                _append(directory, f"{number}.conflict", {
                    "intent": _digest(_canonical(entry)), "resource": entry["resource"],
                })
                return None
            admin.grants(before_password=True)
            admin.fence()
            _bound(entry)
            journal.mutation(entry, "password", entry["interactive"])
            _before_effect(journal, entry, admin, password=True)
            admin.set_interactive(password.decode("ascii"))
            observation, credential = _observation(journal, entry, admin, None)
            journal.mutation(entry, "credential", credential)
            _append(directory, f"{number}.active", {
                "intent": _digest(_canonical(entry)), "resource": entry["resource"], "credential": credential,
            })
            journal.verify(number, entry)
            return observation
    except Exception:
        return None


def _active(entries, resource=None):
    state = entries[len(entries)]
    entry = state["intent"]
    _require("active" in state and "withdrawing" not in state
             and (resource is None or entry["resource"] == asdict(resource)))
    return state


def _fresh(journal, state, session_id, *, pending=False):
    entry = state["intent"]
    journal.verify(entry["number"], entry, pending=pending)
    with journal.guard():
        journal.check_receipt(state)
        _bound(entry)
    result = _observation(journal, entry, _admin(journal, entry), session_id, state["active"])[0]
    journal.verify(entry["number"], entry, pending=pending)
    return result


def _server_handover(journal, state):
    return recovery._in_flight(journal.data, state["intent"]["number"] - 1, "handover")


def selection(run_id: str, *, server=False) -> WorksRegistryStart:
    """Independent, secret-free bootstrap for either authenticated process."""
    with recovery.locked() as journal, _inventory() as (_, entries):
        state = _active(entries)
        _require(state["intent"]["resource"]["RunId"] == run_id)
        return _fresh(journal, state, None, pending=(server and _server_handover(journal, state))
                      or (not server and recovery._in_flight(journal.data, state["intent"]["number"] - 1, "login"))).Selection


def confidential_bootstrap(resource: WorksRegistryResource):
    """Server only. Check the same active entry before and after fresh observation."""
    with recovery.locked() as journal, _inventory() as (_, entries):
        state = _active(entries, resource)
        pending = _server_handover(journal, state)
        selected = _fresh(journal, state, None, pending=pending).Selection
        with journal.guard():
            _, secret, _ = _bound(state["intent"])
        journal.verify(state["intent"]["number"], state["intent"], pending=pending)
        return selected, secret


def read_registry_start(enrollment: str, realm: str, session_id: str | None = None,
                        *, run_id: str | None = None) -> WorksRegistryObservation | None:
    try:
        with recovery.locked() as journal, _inventory() as (_, entries):
            state = _active(entries)
            resource = state["intent"]["resource"]
            _require(resource["EnrollmentId"] == enrollment and resource["RealmInstance"] == realm
                     and (run_id is None or resource["RunId"] == run_id))
            result = _fresh(journal, state, session_id,
                            pending=(session_id is None and _server_handover(journal, state))
                            or recovery.exercising(journal.data, state["intent"]["number"] - 1))
            journal.confirm_server_read(state["intent"])
            return result
    except Exception:
        return None


def _owned(entries, resource):
    _require(type(resource) is WorksRegistryResource)
    state, = [s for s in entries.values() if s["intent"]["resource"] == asdict(resource)]
    return state


def _withdraw(journal, directory, state):
    _require("conflict" not in state)
    journal.check_receipt(state)
    if "retired" in state:
        return
    if "withdrawing" not in state:
        _append(directory, f"{state['intent']['number']}.withdrawing", state["receipt"])
        state["withdrawing"] = True
    recovery.revocation(journal, state, command=True)


def remove(resource: WorksRegistryResource) -> bool:
    """Withdraw access before logout and deletion. Command success is never confirmation."""
    try:
        with recovery.locked() as journal, _inventory() as (directory, entries):
            state = _owned(entries, resource)
            with journal.guard():
                _withdraw(journal, directory, state)
            return True
    except Exception:
        return False


def _observe(journal, directory, state, resource):
    with journal.guard():
        journal.check_receipt(state)
    if "withdrawing" not in state:
        return WorksRegistryRemoval(resource)
    if "retired" not in state:
        number = state["intent"]["number"]
        try:
            result = recovery.revocation(journal, state, command=False)
            if result in ("absent", "revoked") and "absent" not in state:
                _append(directory, f"{number}.absent", state["receipt"])
                state["absent"] = True
            if result == "revoked":
                _append(directory, f"{number}.retired", state["receipt"])
                state["retired"] = True
        except Exception:
            # Previously confirmed partial absence is retained across outages.
            if journal.data["phase"] in ("transition", "closing"):
                raise
            if journal.data["phase"] == "open":
                recovery._quarantine(journal)
    absent = "absent" in state
    return WorksRegistryRemoval(resource, SessionsRevoked="retired" in state,
                                GrantsRemoved=absent, SubjectRemoved=absent)


def observe(resource: WorksRegistryResource) -> WorksRegistryRemoval | None:
    """Read the independent observer only. Retired proofs survive realm recreation."""
    try:
        with recovery.locked() as journal, _inventory() as (directory, entries):
            state = _owned(entries, resource)
            return _observe(journal, directory, state, resource)
    except Exception:
        return None


def handoff(binding, selection, resource, number, secret, interactive, grant):
    """Build the sole protected bootstrap from observed, decision-bound values."""
    run = decisions.read_run(resource.RunId)
    _require(run and _digest(run.serialize()) == binding["run"]
             and _digest(_canonical(selection)) == binding["selection"]
             and grant["version"] == "26.6.4" and grant["realm"] == resource.RealmInstance
             and grant["issuer"] == run.Issuer and grant["scope"] == "disposable-realm-only"
             and grant["readOnly"] == PREFIX + "*" and grant["placeholder"] == PLACEHOLDER)
    return _canonical({
        "version": grant["version"], "runDigest": binding["run"], "selectionDigest": binding["selection"],
        "number": number, "realm": resource.RealmInstance, "enrollment": resource.EnrollmentId,
        "issuer": run.Issuer, "subjectRef": selection["ordinarySubjectRef"], "subject": run.Subject,
        "inventoryRef": selection["inventoryRef"], "enrollmentRef": selection["enrollmentRef"],
        "scopeRef": selection["scopeRefs"][number - 1], "operatorRef": selection["operatorRef"],
        "principal": _uuid(grant["principal"]), "clientId": _uuid(grant["client"]),
        "client": CLIENT, "placeholder": PLACEHOLDER, "secret": secret, "signingKey": grant["signingKey"],
        "interactiveDigest": _digest(interactive.encode("ascii")),
        "KC_SPI_USER_PROFILE__DECLARATIVE_USER_PROFILE__READ_ONLY_ATTRIBUTES": PREFIX + "*",
    })
