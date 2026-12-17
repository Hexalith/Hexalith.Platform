"""Exact-version checkpoint publication and recovery."""
import json
from uuid import uuid4

from common import digest, encode, require
from source import MAX_RECORDS, identifier
from storage import Conflict, Uncertain, create_immutable, read_exact, require_unique_version


def document(version, fields):
    require(version is not None and version.body is not None, "checkpoint-missing")
    try:
        body = json.loads(version.body)
    except (ValueError, UnicodeError):
        require(False, "checkpoint-invalid")
    require(isinstance(body, dict) and body.keys() == fields and encode(body) == version.body,
            "checkpoint-invalid")
    return body


HEAD_FIELDS = {"revision", "previousHead", "fence", "generation", "sourceScope"}
GENERATION_FIELDS = {"preparedAt", "fence", "predecessor", "cut", "members"}
GENESIS = {"revision": 0, "previousHead": None, "fence": {"epoch": 0, "owner": None}, "generation": None}


def event_object(prefix, key):
    return prefix + "events/" + key + ".json"


def generation_object(prefix, body):
    return prefix + "generations/" + digest(body) + ".json"


def read_generation(reader, prefix, reference, *, unique=False):
    version = read_exact(reader, reference)
    require(version.key.startswith(prefix + "generations/"), "generation-out-of-scope")
    require(version.key == generation_object(prefix, version.body), "generation-key-mismatch")
    if unique:
        require_unique_version(reader, version)
    return document(version, GENERATION_FIELDS)


def head_history(reader, prefix, latest):
    """Follow exact prior head versions and validate every fencing transition."""
    head_key = prefix + "head.json"
    version = latest
    chain = []
    seen = set()
    while version is not None:
        reference = version.reference()
        require(version.key == head_key and version.version not in seen, "head-lineage-invalid")
        seen.add(version.version)
        require(len(seen) <= MAX_RECORDS * 4, "head-history-budget-exhausted")
        head = document(version, HEAD_FIELDS)
        chain.append((version, head))
        previous = head["previousHead"]
        if previous is None:
            scope = head["sourceScope"]
            require(head == {**GENESIS, "sourceScope": scope} and isinstance(scope, dict)
                    and scope.keys() == {"instance", "realm", "epoch", "baseline"}
                    and all(map(identifier, scope.values())), "head-genesis-invalid")
            break
        require(isinstance(previous, dict) and previous.get("key") == head_key, "head-lineage-invalid")
        version = read_exact(reader, previous)
    require(chain, "checkpoint-missing")
    chain.reverse()
    prior_generation = None
    for (_, before), (_, after) in zip(chain, chain[1:]):
        require(after["sourceScope"] == before["sourceScope"]
                and after["revision"] == before["revision"] + 1, "head-revision-regressed")
        fence = after["fence"]
        require(isinstance(fence, dict) and fence.keys() == {"epoch", "owner"}
                and type(fence["epoch"]) is int and identifier(fence["owner"]), "invalid-writer-fence")
        if after["generation"] == before["generation"]:
            require(fence["epoch"] == before["fence"]["epoch"] + 1
                    and fence["owner"] != before["fence"]["owner"], "invalid-takeover")
        else:
            require(fence == before["fence"] and fence["epoch"] > 0
                    and after["generation"] is not None, "invalid-publication")
            generation = read_generation(reader, prefix, after["generation"])
            require(generation["fence"] == fence and generation["predecessor"] == before["generation"]
                    and generation["preparedAt"] == after["previousHead"], "generation-lineage-invalid")
            verify_successor(prior_generation, generation)
            require(generation["cut"]["scope"] == after["sourceScope"], "source-reset-or-retention-loss")
            prior_generation = generation
    return chain


class Publisher:
    """Only this component receives the conditional head-write capability."""

    def __init__(self, reader, writer, source, source_scope):
        self.reader = reader
        self.writer = writer
        self.source = source
        self.source_scope = source_scope
        self.prefix = reader.prefix
        self.key = self.prefix + "head.json"

    def initialize(self):
        if self.reader.get(self.key) is None:
            require(not list(self.reader.inventory()), "cannot-reinitialize-nonempty-attempt")
            try:
                require(self.source.status()["scope"] == self.source_scope, "source-reset-or-retention-loss")
                self.writer.put(self.key, encode({**GENESIS, "sourceScope": self.source_scope}), if_none_match="*")
            except (Conflict, Uncertain):
                pass
        self.history()

    def history(self):
        history = head_history(self.reader, self.prefix, self.reader.get(self.key))
        require(history[0][1]["sourceScope"] == self.source_scope, "source-reset-or-retention-loss")
        versions = {entry.version: entry.inventory_entry() for entry, _ in history}
        for row in self.reader.inventory(for_key=self.key):
            require(versions.pop(row["version"], None) == row, "head-version-unexplained")
        require(not versions, "head-version-unexplained")
        return history

    def _cas(self, previous, body):
        readback = encode(body)
        try:
            receipt = self.writer.put(self.key, readback, if_match=previous.etag)
        except (Conflict, Uncertain):
            # A subsequent takeover may already be current. Read accepted ancestry.
            for version, _ in reversed(self.history()):
                if version.body == readback:
                    return version.reference()
            raise Uncertain("head-update-unresolved")
        require(receipt.key == self.key and receipt.body == readback, "head-receipt-mismatch")
        return read_exact(self.reader, receipt.reference()).reference()

    def takeover(self, owner=None):
        owner = uuid4().hex if owner is None else owner
        require(identifier(owner), "invalid-writer-fence")
        history = self.history()
        require(all(entry["fence"]["owner"] != owner for _, entry in history), "writer-token-reused")
        previous, head = history[-1]
        fence = {"epoch": head["fence"]["epoch"] + 1, "owner": owner}
        self._cas(previous, {**head, "revision": head["revision"] + 1,
                             "previousHead": previous.reference(), "fence": fence})
        return fence

    def publish(self, fence, predecessor, generation_ref):
        previous, head = self.history()[-1]
        require(head["fence"] == fence and fence["epoch"] > 0, "stale-writer")
        require(head["generation"] == predecessor, "checkpoint-predecessor-changed")
        generation = read_generation(self.reader, self.prefix, generation_ref, unique=True)
        require(generation["fence"] == fence and generation["predecessor"] == predecessor
                and generation["preparedAt"] == previous.reference(), "generation-lineage-invalid")
        prior = read_generation(self.reader, self.prefix, predecessor) if predecessor is not None else None
        verify_successor(prior, generation)
        cut, records = self.source.prove(generation["cut"]["horizon"])
        require(cut == generation["cut"] and cut["scope"] == self.source_scope, "checkpoint-cut-mismatch")
        verify_members(self.reader, self.prefix, generation, records, unique=True)
        self._cas(previous, {**head, "revision": head["revision"] + 1,
                             "previousHead": previous.reference(), "generation": generation_ref})


class Exporter:
    def __init__(self, source, reader, writer, publisher, fence, fault=None):
        self.source = source
        self.reader = reader
        self.writer = writer
        self.publisher = publisher
        self.fence = fence
        self.fault = fault

    def publish_next(self):
        previous, head = self.publisher.history()[-1]
        require(head["fence"] == self.fence, "stale-writer")
        predecessor = head["generation"]
        horizon = 0
        if predecessor is not None:
            old_generation = read_generation(self.reader, self.reader.prefix, predecessor)
            old_cut = old_generation["cut"]
            cut, prior_records = self.source.prove(old_cut["horizon"])
            require(cut == old_cut, "source-reset-or-retention-loss")
            verify_members(self.reader, self.reader.prefix, old_generation, prior_records)
            horizon = cut["horizon"] + 1
        cut, records = self.source.prove(horizon)
        members = {}
        for key, event in sorted(records.items()):
            members[key] = create_immutable(self.reader, self.writer, event_object(self.reader.prefix, key),
                                            encode(event))
        generation = {"preparedAt": previous.reference(), "fence": self.fence,
                      "predecessor": predecessor, "cut": cut, "members": members}
        body = encode(generation)
        reference = create_immutable(self.reader, self.writer, generation_object(self.reader.prefix, body), body)
        if self.fault:
            self.fault("before-checkpoint")
        self.publisher.publish(self.fence, predecessor, reference)
        if self.fault:
            self.fault("after-checkpoint")
        return reference


def verify_members(reader, prefix, generation, records, *, unique=False):
    members = generation["members"]
    require(isinstance(members, dict) and members.keys() == records.keys(), "checkpoint-membership-mismatch")
    for key, event in records.items():
        reference = members[key]
        require(reference["key"] == event_object(prefix, key), "checkpoint-event-key-mismatch")
        version = read_exact(reader, reference)
        require(version.body == encode(event), "checkpoint-event-content-mismatch")
        if unique:
            require_unique_version(reader, version)


def verify_successor(previous, generation):
    cut = generation["cut"]
    require(isinstance(cut, dict) and type(cut.get("horizon")) is int and isinstance(cut.get("scope"), dict),
            "checkpoint-cut-mismatch")
    if previous is None:
        require(cut["horizon"] == 0, "checkpoint-cut-mismatch")
    else:
        old_cut = previous["cut"]
        require(cut["horizon"] == old_cut["horizon"] + 1 and cut["scope"] == old_cut["scope"],
                "checkpoint-cut-mismatch")
