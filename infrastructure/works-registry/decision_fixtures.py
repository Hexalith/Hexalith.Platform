"""Inert, short-lived test inputs. No operational paths, trust or clock."""

import copy
import os
import subprocess
import tempfile
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

import operator_service as service


NAMESPACE = "hexalith-works-registry-fixture-"
NOW = datetime(2031, 1, 2, 12, 0, tzinfo=UTC)


def uid(number):
    return str(UUID(int=number))


RUN = uid(1)
SUBJECT = uid(5)


def write(path, value):
    data = value if isinstance(value, bytes) else service._canonical(value)
    with path.open("wb") as target:
        os.fchmod(target.fileno(), 0o600)
        target.write(data)


def _ssh(*args, data=b""):
    return subprocess.run(
        ["/usr/bin/ssh-keygen", *args], input=data, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, env={}, timeout=5, check=True).stdout


def _selection():
    evidence = {
        label: {"reference": uid(100 + index), "digest": service._digest(label.encode()),
                "validFromUtc": "2031-01-02T10:00:00Z", "expiresAtUtc": "2031-01-02T13:00:00Z"}
        for index, label in enumerate(service._EVIDENCE)
    }
    return {
        "schemaVersion": 1, "runId": RUN, "policy": copy.deepcopy(service._PROPOSAL),
        "maximumAccessSeconds": 300, "scopeRefs": [uid(6), uid(7)],
        "cleanupDeadlineUtc": "2031-01-02T14:00:00Z", "evidence": evidence,
        **{label: uid(200 + i) for i, label in enumerate(service._REFERENCES)},
    }


class Fixture:
    def __init__(self, base):
        self.base = base
        self.config, self.current, self.history = self.roots = tuple(
            base / name for name in ("config", "current", "history"))
        for path in self.roots:
            path.mkdir(mode=0o700)
        self.selection = _selection()
        self.mapping = {"runId": RUN, "subjectRef": self.selection["ordinarySubjectRef"],
                        "kind": "ordinary", "subject": SUBJECT}
        self.selection["mappingDigest"] = service._digest(service._canonical(self.mapping))
        self.keys = {}
        self.trust = {"namespace": NAMESPACE, "principals": {}}
        # One holder has both Identity and realm assignments. Execution is separate.
        for i, purpose in enumerate(service._ROLES):
            holder = 20 if i < 2 else 21
            path = base / str(holder)
            if not path.exists():
                _ssh("-q", "-t", "ed25519", "-N", "", "-C", "inert", "-f", str(path))
            self.keys[purpose] = path
            self.trust["principals"][purpose] = {
                "role": service._ROLES[purpose], "approverRef": uid(holder),
                "publicKey": path.with_suffix(".pub").read_text().split()[1],
            }
        self.generation = 1
        self.retired = set()
        self.ids = {p: uid(i + 2) for i, p in enumerate(service._ROLES)}
        self.cards = {}
        self.write_inputs()
        self.approve()

    def write_inputs(self):
        write(self.config / "selection.json", self.selection)
        write(self.config / "trust.json", self.trust)
        write(self.config / "subject.json", self.mapping)
        write(self.current / "evidence.json", self.selection["evidence"])

    def sign(self, purpose, raw=None, *, signer=None, namespace_for=None):
        data = service._canonical(self.cards[purpose]) if raw is None else raw
        signature = _ssh("-Y", "sign", "-f", str(self.keys[signer or purpose]),
                         "-n", NAMESPACE + (namespace_for or purpose), "-", data=data)
        write(self.current / (purpose + ".json"), data)
        write(self.current / (purpose + ".json.sig"), signature)
        self.decisions[purpose] = {"decisionId": self.ids[purpose], "digest": service._digest(data)}

    def approve(self):
        self.decisions = {}
        for i, purpose in enumerate(service._ROLES):
            request = service._request(self.selection, purpose, self.decisions)
            self.cards[purpose] = request | {
                "decisionId": self.ids[purpose], "decisionRef": uid(300 + 3 * self.generation + i),
                "approverRef": self.trust["principals"][purpose]["approverRef"],
                "disposition": "APPROVED", "decidedAtUtc": f"2031-01-02T11:{48 + i}:00Z",
                "validFromUtc": f"2031-01-02T11:{55 + i}:00Z", "expiresAtUtc": "2031-01-02T13:30:00Z",
            }
            self.sign(purpose)
        self.publish()

    def publish(self, disposition="ACTIVE"):
        common = {"runId": RUN, "generation": self.generation,
                  "revocationRef": self.selection["revocationRef"]}
        index = common | {"disposition": disposition, "decisions": self.decisions if disposition == "ACTIVE" else {}}
        revocations = common | {"revoked": sorted(self.retired)}
        write(self.history / f"{self.generation}.json", {"index": index, "revocations": revocations})
        write(self.current / "current.json", index)
        write(self.current / "revocations.json", revocations)

    def advance(self, disposition="ACTIVE"):
        self.retired.update(self.ids.values())
        self.generation += 1
        if disposition == "ACTIVE":
            self.ids = {p: uid(1000 * self.generation + i) for i, p in enumerate(service._ROLES)}
            self.approve()
        else:
            self.publish(disposition)

    def read(self, *, run_id=RUN, clock=lambda: NOW):
        return service._read(run_id, self.roots, os.geteuid(), NAMESPACE, clock)


@contextmanager
def fixture():
    with tempfile.TemporaryDirectory(prefix="inert-registry-") as directory:
        base = Path(directory).resolve()
        service._require(not any(base.is_relative_to(path) for path in service._ROOTS))
        service._require(not base.is_relative_to(Path(__file__).resolve().parents[2]))
        yield Fixture(base)


def fixture_check():
    """Only this inert return value is used by the private contract test."""
    with fixture() as sample:
        run = sample.read()
        service._require(run is not None and run.RunId == RUN and run.Subject == SUBJECT)
        sample.advance("WITHDRAWN")
        service._require(sample.read() is None)
        return run.serialize()
