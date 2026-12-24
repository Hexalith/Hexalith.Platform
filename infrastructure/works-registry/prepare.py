"""One disposable Development reservation. No operational inputs on the command line."""
import os
import sys
import time
from uuid import uuid4

import enrollment
import linux_host as host
import operator_service as decisions
import recovery
from operator_service import _canonical, _digest, _parse, _require, _uuid

# Planning consumes observations only. Never open a socket, invoke commands, create
# a certificate, allocate a UUID or consult caller credentials to render the plan.
def plan(observations):
    host.validate(observations)
    return _canonical({
        "mode": "Development", "admission": "Registry", "writers": 1, "depth": 32, "quota": 1,
        "shared": ["private-dns", "browser-trust", "loopback", "confidential-server", "private-tmpfs"],
        "starts": [1, 2], "perStart": ["discovery", "mtls", "scheduler", "redis", "digest-ring",
                                       "catalog-custody", "realm", "read-only-attributes"],
        "transition": "revoke-retain-offline", "cleanup": "independent", "activation": "withheld",
    })


def _selection(components):
    _, files = decisions.preparation_snapshot(components, recovery._OWNER)
    selection = _parse(files["selection.json"])
    run = _uuid(selection["runId"])
    read = decisions.component_binding if components else decisions.recovery_binding
    binding = read(run, recovery._OWNER)
    _require(_digest(_canonical(selection)) == binding["selection"])
    return binding, selection


def verify(resource, number):
    with recovery.locked() as journal:
        _require(recovery._start(journal.data, resource) == number - 1)
        journal.verify(number)
        return journal.data


def rollback(resource):
    _require(recovery.remove_all(resource))
    report = recovery.observe_all(resource)
    _require(report.Resource == resource and report.IsolatedResourcesRemoved and report.ProcessesStopped
             and report.SessionsRevoked and report.GrantsRemoved and report.SubjectRemoved
             and report.ClientRemoved and report.RealmRemoved and report.CredentialsRemoved and report.FilesRemoved)


def _completed(journal):
    data = journal.data
    # Lost replies also increment the diagnostic failure count. Only the
    # original completed preparation and positively observed cleanup count.
    _require(data["phase"] == "closed" and data.get("prepared") is True
             and data["flight"] is None
             and len(data["attempts"]) == 1 and data["attempts"][0]["outcome"] == "verified")
    expected = data["binding"].get("probes", recovery._EXERCISE_COMMANDS if data.get("caller") else recovery._CALLER_COMMANDS)
    for start in data["starts"][:data["current"]]:
        _require(set(start.get("commands", {})) == set(expected)
                 and all(item.get("complete") is True for item in start["commands"].values()))
    if data["binding"].get("components"):
        _require(data["current"] == 1 and all(recovery._item(data, 0, k)["identity"] is not None
                 for k in decisions._COMPONENTS))
    else:
        _require(data["current"] == 2 and all(start.get("serverRead") is True
                 and "credential" in start["enrollment"] for start in data["starts"]))
    recovery._verified(journal)


def _first_read(resource, number, deadline):
    with decisions._budget(deadline):
        while True:
            # A callback gets only one nonblocking attempt at the journal.
            # Read its marker from the same atomic snapshot as cancellation.
            with decisions._directory(recovery._JOURNAL, recovery._OWNER) as directory:
                data = recovery._reserved(directory, resource)
                _require(data["phase"] == "open" and data["current"] == number
                         and "cancelled" not in os.listdir(directory))
            if not data["starts"][number - 1].get("serverRead"):
                time.sleep(decisions._remaining(0.1))
                continue
            try:
                with recovery.locked() as journal, enrollment._inventory() as (_, entries):
                    active = enrollment._active(entries, resource)
                    journal.check_receipt(active)
                    _require(recovery._in_flight(journal.data, number - 1, "handover"))
                    journal.verify(number, active["intent"], pending=True)
                    _require(journal.data["starts"][number - 1].get("serverRead") is True)
                    return
            except recovery._Busy:
                # The first authority callback needs this very lock to record
                # its observation. Contention neither confirms nor extends it.
                pass
            time.sleep(decisions._remaining(0.1))


def apply(*, components=False, caller=None):
    _require(caller is None or not components)
    binding, selection = _selection(components)
    if caller is not None:
        _require(binding == caller.binding)
    run = binding["runId"]
    # Repeated invocations never reopen a closed run or take over a live one.
    if (recovery._JOURNAL / "journal").exists():
        _require(caller is None)
        with recovery.locked() as journal:
            _require(journal.data["binding"] == binding)
            _completed(journal)
            return
    machine = host.Machine(binding, selection)
    machine.caller = caller
    plan(machine.preflight())
    resources = [enrollment.WorksRegistryResource(run, str(uuid4()), str(uuid4())) for _ in range(2)]
    first, second = resources
    armed = False
    try:
        recovery.arm(first, second, os.getpid(), components=components, expected=binding)
        armed = True
        if caller is not None:
            with recovery.locked() as journal:
                journal.data["caller"] = True
                journal.sync()

        def allocate(resource, kind):
            with recovery.allocation(resource, kind) as label:
                machine.allocate(label)

        for kind in ("shared", "dns", "trust", "private"):
            allocate(first, kind)
        if components:
            allocate(first, "scope")
            verify(first, 1)
            machine.prove_empty(1)
            machine.probe(binding["probes"])
            verify(first, 1)
        else:
            allocate(first, "custody")
            for number, resource in enumerate(resources, 1):
                if number == 2:
                    recovery.transition(first)
                verify(resource, number)
                machine.select(number, resource)
                allocate(resource, "scope")
                machine.prove_empty(number)
                for kind in ("container", "realm", "client", "admin", "interactive", "handoff"):
                    allocate(resource, kind)
                machine.discovery(number)
                # The processes are suspended at their protected bootstrap until
                # all three identities have been independently recorded.
                if number == 1:
                    allocate(first, "server")
                for kind in ("gateway", "writer"):
                    allocate(resource, kind)
                verify(resource, number)
                machine.prove_empty(number, composed=True)
                _require(enrollment.enroll(run, number))
                machine.handover(number, _first_read)
                verify(resource, number)
                if caller is not None:
                    caller.exercise(machine, number)
                    verify(resource, number)
        with recovery.locked() as journal:
            journal.verify(1 if components else 2)
            journal.data["prepared"] = True
            journal.sync()
    finally:
        if armed:
            try:
                if caller is not None and hasattr(machine, "server_label"):
                    caller.dispose(machine)
            finally:
                rollback(first)
            if caller is not None:
                caller.closed = True


def _main(args):
    try:
        _require(len(args) == 1)
        mode, = args
        if mode == "--plan-only":
            print(plan(host.observations()).decode("ascii"))
            return 0
        _require(os.geteuid() == 0 and sys.platform == "linux")
        if mode in ("--apply", "--components-only"):
            apply(components=mode == "--components-only")
        else:
            _require(mode in ("--verify", "--rollback"))
            if mode == "--rollback":
                # Cancellation must reach remove_all even while the worker
                # holds the journal. Both immutable triples precede all effects.
                with decisions._budget(time.monotonic() + 30), decisions._directory(
                        recovery._JOURNAL, recovery._OWNER) as directory:
                    first = recovery._snapshot(directory)["starts"][0]
                rollback(enrollment.WorksRegistryResource(**first["resource"]))
            else:
                with recovery.locked() as journal:
                    _completed(journal)
        print("registry-preparation-verified-nonqualifying")
        return 0
    except BaseException:
        print("registry-preparation-refused")
        return 1


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
