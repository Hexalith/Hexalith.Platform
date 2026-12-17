"""Fresh-component synthetic replay with deterministic commit and outage boundaries."""
from pathlib import Path
import re

from common import require
from exporter import Exporter, Publisher
from observer import Monitor
from source import ACTIONS, EffectReader, MembershipWitness, Producer, RetainedReader
from storage import Interrupted, ReadOnlyVersions, ScopedPuts, Uncertain, initialize_storage, namespace


SCOPE = {"instance": "synthetic-keycloak", "realm": "synthetic-realm",
         "epoch": "synthetic-epoch", "baseline": "synthetic-empty-baseline"}
PREFIX = namespace("synthetic-run", "synthetic-attempt")
CADENCE_MS = 10
SUBJECT = "synthetic-user"
GROUP = "synthetic-group"
ACTOR = "synthetic-actor"


class Components:
    def __init__(self, path):
        self.source_db = path / "source.sqlite"
        self.sink_db = path / "versions.sqlite"
        self.monitor_db = path / "monitor.sqlite"

    def initialize(self):
        producer = Producer.initialize(self.source_db, SCOPE)
        producer.enroll_fixture(SUBJECT, GROUP)
        initialize_storage(self.sink_db)
        self.publisher().initialize()
        return producer

    def reader(self):
        return RetainedReader(self.source_db, EffectReader(self.source_db))

    def versions(self):
        return ReadOnlyVersions(self.sink_db, PREFIX)

    def publisher(self, fault=None):
        return Publisher(self.versions(), ScopedPuts(self.sink_db, PREFIX, head=True, fault=fault),
                         self.reader(), SCOPE)

    def exporter(self, owner, *, event_fault=None, head_fault=None, boundary=None):
        publisher = self.publisher(head_fault)
        fence = publisher.takeover(owner)
        return Exporter(self.reader(), self.versions(), ScopedPuts(self.sink_db, PREFIX, fault=event_fault),
                        publisher, fence, fault=boundary)

    def monitor(self):
        return Monitor(self.monitor_db, cadence_ms=CADENCE_MS)


def register(producer, operation, action, at_ms, resource=GROUP, *, reverses=None):
    producer.register(operation, action, SUBJECT, resource, ACTOR, at_ms, reverses=reverses)


def commit(producer, operation, action, at_ms, *, stamp=None, native=None):
    producer.effect(operation, "committed", at_ms)
    if action in ("remove", "restore"):
        MembershipWitness(producer.path).observe(operation, at_ms + 1)
    if stamp is not None:
        finish(producer, operation, action, stamp, native=native)


def finish(producer, operation, action, stamp, *, native=None):
    stream, kind = ACTIONS[action]
    producer.finish(operation, [(stream, kind, native or operation, stamp)])


class Once:
    """Inject a single fault at one operation and record where it fired."""

    def __init__(self, match, error):
        self.match = match
        self.error = error
        self.calls = []

    def __call__(self, *point):
        if not self.calls and self.match(*point):
            self.calls.append(list(point))
            raise self.error("synthetic-fault")


def run(path):
    components = Components(path)
    producer = components.initialize()
    writer = components.exporter("writer-one")
    samples = []

    def sample(at_ms, reader=None):
        data, verdict = components.monitor().tick(at_ms, reader or components.reader(), components.versions())
        samples.append({"atMs": at_ms, "observation": data, "verdict": verdict})
        return verdict

    producer.seal(producer.rotate())
    writer.publish_next()
    sample(10)

    register(producer, "remove-one", "remove", 11)
    commit(producer, "remove-one", "remove", 12)
    register(producer, "restore-one", "restore", 14, reverses="remove-one")
    commit(producer, "restore-one", "restore", 15, stamp=25)
    register(producer, "login-one", "login", 17, "session-one")
    commit(producer, "login-one", "login", 18, stamp=25)
    register(producer, "logout-one", "logout", 19, "session-one")
    commit(producer, "logout-one", "logout", 20, stamp=25)
    register(producer, "login-two", "login", 21, "session-two")
    commit(producer, "login-two", "login", 22, stamp=25)
    register(producer, "remove-two", "remove", 23)
    commit(producer, "remove-two", "remove", 24, stamp=25)
    earlier = producer.rotate()

    # A newer generation commits while the earlier removal write is still pending.
    register(producer, "login-three", "login", 26, "session-three")
    commit(producer, "login-three", "login", 27, stamp=27)
    sample(30)
    producer = Producer(components.source_db)
    finish(producer, "remove-one", "remove", 25)
    producer.seal(earlier)

    event_ack = Once(lambda phase, key: phase == "after" and key.startswith("events/"), Uncertain)
    stopped = Once(lambda boundary: boundary == "before-checkpoint", Interrupted)
    try:
        components.exporter("writer-two", event_fault=event_ack, boundary=stopped).publish_next()
    except Interrupted:
        require(bool(stopped.calls) and bool(event_ack.calls), "synthetic-fault-missed")
    else:
        raise AssertionError("checkpoint stop did not fire")
    sample(35)

    # Arm the lost-head response after takeover so only publication loses its ack.
    head_ack = Once(lambda phase, key: phase == "after" and key == "head.json", Uncertain)
    replacement = components.exporter("writer-three")
    replacement.publisher = components.publisher(head_ack)
    replacement.publish_next()
    require(bool(head_ack.calls), "synthetic-fault-missed")
    sample(40)

    # The original source path is absent during this probe. The sink is still readable.
    unavailable = RetainedReader(path / "unavailable.sqlite", EffectReader(path / "unavailable.sqlite"))
    sample(50, unavailable)
    producer.seal(producer.rotate())
    components.exporter("writer-four").publish_next()
    sample(60)
    producer.seal(producer.rotate())
    components.exporter("writer-five").publish_next()
    sample(70)
    return {
        "schema": "hexalith.story-429.offline-observations.v1",
        "synthetic": True,
        "clock": {"kind": "synthetic-logical-ms", "cadenceMs": CADENCE_MS},
        "faults": {"eventAcknowledgementLost": event_ack.calls, "restartBeforeCheckpoint": stopped.calls,
                   "headAcknowledgementLost": head_ack.calls},
        "samples": samples,
        "runReady": False, "ratifiedMaximumMs": None, "independentMonitorOwner": None,
    }


def replay(evidence, state_path):
    require(isinstance(evidence, dict) and {"schema", "synthetic", "clock", "faults", "samples",
            "runReady", "ratifiedMaximumMs", "independentMonitorOwner"} <= evidence.keys()
            and evidence["schema"] == "hexalith.story-429.offline-observations.v1"
            and evidence["synthetic"] is True and evidence["runReady"] is False
            and evidence["ratifiedMaximumMs"] is None and evidence["independentMonitorOwner"] is None,
            "offline-evidence-invalid")
    require(evidence["clock"] == {"kind": "synthetic-logical-ms", "cadenceMs": CADENCE_MS},
            "offline-evidence-invalid")
    faults = evidence["faults"]
    require(isinstance(faults, dict) and faults.keys() == {
        "eventAcknowledgementLost", "restartBeforeCheckpoint", "headAcknowledgementLost"
    } and faults["restartBeforeCheckpoint"] == [["before-checkpoint"]]
            and faults["headAcknowledgementLost"] == [["after", "head.json"]], "offline-fault-evidence-invalid")
    event = faults["eventAcknowledgementLost"]
    require(isinstance(event, list) and len(event) == 1 and isinstance(event[0], list) and len(event[0]) == 2
            and event[0][0] == "after" and isinstance(event[0][1], str)
            and re.fullmatch(r"events/[0-9a-f]{64}\.json", event[0][1]), "offline-fault-evidence-invalid")
    samples = evidence["samples"]
    require(isinstance(samples, list)
            and all(isinstance(sample, dict) and sample.keys() == {"atMs", "observation", "verdict"}
                    for sample in samples)
            and [sample["atMs"] for sample in samples] == [10, 30, 35, 40, 50, 60, 70],
            "offline-sample-evidence-invalid")
    for sample in samples:
        monitor = Monitor(state_path, cadence_ms=evidence["clock"]["cadenceMs"])
        require(monitor.replay(sample["atMs"], sample["observation"]) == sample["verdict"],
                "synthetic-replay-diverged")
    return len(samples)
