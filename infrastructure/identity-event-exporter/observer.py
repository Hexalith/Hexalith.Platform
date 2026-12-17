"""Independent rolling proof and replay over separately observed read surfaces."""
import json
import sqlite3

from common import Refused, database, encode, require
from exporter import event_object, head_history, read_generation, verify_members
from source import MAX_RECORDS, verify_observation
from storage import Version


MAX_VERSIONS = MAX_RECORDS * 8


class Observation:
    """An independently collected, value-free record of the proof inputs."""

    @staticmethod
    def collect(source, versions):
        status = source.status()
        require(-1 <= status["sealed"] <= status["requested"] < MAX_RECORDS, "source-status-invalid")
        latest = versions.get(versions.prefix + "head.json")
        inventory, exact = [], []
        for entry in versions.inventory():
            require(len(inventory) < MAX_VERSIONS, "inventory-budget-exhausted")
            inventory.append(entry)
            result = versions.get(entry["key"], version=entry["version"])
            require(result is not None and result.inventory_entry() == entry, "inventory-readback-mismatch")
            if latest is not None and (result.key, result.version) == (latest.key, latest.version):
                require(result == latest, "head-exact-readback-mismatch")
            exact.append(None if result.body is None else result.body.decode("ascii"))
        cuts = [source.observe(horizon) for horizon in range(status["sealed"] + 1)]
        activity = source.activity(status)
        require(latest == versions.get(versions.prefix + "head.json") and status == source.status(),
                "observation-overlapped-change")
        return {"source": status, "cuts": cuts, "activity": activity, "prefix": versions.prefix, "inventory": inventory,
                "exact": exact, "headVersion": None if latest is None else latest.version}

    def __init__(self, data):
        self.prefix = data["prefix"]
        self.head_version = data["headVersion"]
        self.entries = data["inventory"]
        self.versions = {}
        require(len(self.entries) == len(data["exact"]) <= MAX_VERSIONS, "inventory-readback-mismatch")
        for entry, content in zip(self.entries, data["exact"]):
            key, version = entry["key"], entry["version"]
            require(key.startswith(self.prefix) and (key, version) not in self.versions
                    and entry["deleted"] == (content is None) and not entry["deleted"],
                    "unexplained-object-version")
            self.versions[key, version] = Version(key, version, entry["etag"], content.encode("ascii"))

    def get(self, key, *, version=None):
        require(version is not None, "exact-version-required")
        return self.versions.get((key, version))


def reconcile(data, historical):
    """Prove E = D = C, including the authoritative head's full accepted ancestry."""
    evidence = Observation(data)
    prefix, status = evidence.prefix, data["source"]
    require(-1 <= status["sealed"] <= status["requested"] < MAX_RECORDS
            and len(data["cuts"]) == status["sealed"] + 1, "source-status-invalid")
    if historical["scope"] is not None:
        require(status["scope"] == historical["scope"], "source-reset-or-retention-loss")
    cuts, records = [], []
    for horizon, sample in enumerate(data["cuts"]):
        cut, events = verify_observation(sample)
        require(cut["scope"] == status["scope"] and cut["horizon"] == horizon, "source-cut-mismatch")
        if records:
            require(all(events.get(key) == event for key, event in records[-1].items()),
                    "source-reset-or-retention-loss")
        cuts.append(cut)
        records.append(events)

    head_key = prefix + "head.json"
    chain = head_history(evidence, prefix, evidence.get(head_key, version=evidence.head_version)
                         if evidence.head_version is not None else None)
    require(chain[0][1]["sourceScope"] == status["scope"], "source-reset-or-retention-loss")
    require(historical["head"] is None or any(version.reference() == historical["head"] for version, _ in chain),
            "accepted-head-regressed")
    prepared = {}
    accepted = []
    accepted_keys = set()
    horizon = -1
    for version, head in chain:
        accepted_keys.add((version.key, version.version))
        ref = head["generation"]
        if ref is not None and (not accepted or ref != accepted[-1]):
            generation = read_generation(evidence, prefix, ref)
            horizon += 1
            require(horizon < len(cuts) and generation["cut"] == cuts[horizon], "checkpoint-cut-mismatch")
            verify_members(evidence, prefix, generation, records[horizon])
            accepted.append(ref)
            accepted_keys.add((ref["key"], ref["version"]))
        prepared[version.version] = (version.reference(), head, horizon + 1)
    if historical["generation"] is not None:
        require(historical["horizon"] <= horizon
                and accepted[historical["horizon"]] == historical["generation"], "accepted-frontier-regressed")

    # Uncheckpointed objects must be exact sealed source versions or immutable
    # generations a prior fenced head could have prepared. Neither advances C.
    known = {} if not records else {event_object(prefix, key): encode(event) for key, event in records[-1].items()}
    immutable_keys = set()
    for entry in evidence.entries:
        key, version = entry["key"], entry["version"]
        if key != head_key:
            require(key not in immutable_keys, "unexplained-object-version")
            immutable_keys.add(key)
        if (key, version) in accepted_keys:
            continue
        result = evidence.get(key, version=version)
        if key in known:
            require(result.body == known[key], "inventory-event-content-mismatch")
        elif key.startswith(prefix + "generations/"):
            generation = read_generation(evidence, prefix, result.reference())
            anchor = generation["preparedAt"]
            prepare = prepared.get(anchor["version"])
            require(prepare is not None, "unexplained-generation")
            ref, head, following = prepare
            require(ref == anchor and generation["fence"] == head["fence"] and head["fence"]["epoch"] > 0
                    and generation["predecessor"] == head["generation"] and following < len(cuts)
                    and generation["cut"] == cuts[following], "unexplained-generation")
            verify_members(evidence, prefix, generation, records[following])
        else:
            raise Refused("unexplained-object-version")
    return horizon, accepted[-1] if accepted else None, chain[-1][0].reference(), records[horizon] if horizon >= 0 else {}


def pending_activity(data, state, at_ms):
    status, activity = data["source"], data["activity"]
    require(state["scope"] is None or status["scope"] == state["scope"], "source-reset-or-retention-loss")
    operations = {row["operation"]: row for row in activity["operations"]}
    effects = {row["operation"]: row for row in activity["effects"]}
    require(len(activity["operations"]) == len(operations) <= MAX_RECORDS
            and len(activity["effects"]) == len(effects) and effects.keys() <= operations.keys()
            and state["pending"].keys() <= operations.keys(), "operation-activity-mismatch")
    if data["cuts"]:
        sealed = data["cuts"][-1]
        for field in ("operations", "effects"):
            require([row for row in activity[field] if row["generation"] <= status["sealed"]] == sealed[field],
                    "operation-activity-mismatch")
    pending = {}
    for key, operation in operations.items():
        generation, start = operation["generation"], operation["startMs"]
        effect = effects.get(key)
        require(0 <= generation <= status["requested"] + 1 and 0 <= start <= at_ms,
                "operation-activity-mismatch")
        if effect is not None:
            require(all(effect[field] == operation[field] for field in ("generation", "subject", "resource"))
                    and effect["effectMs"] >= start, "operation-activity-mismatch")
        if generation > state["horizon"]:
            bound = effect["effectMs"] if effect is not None and effect["effectMs"] <= at_ms else start
            original = state["pending"].get(key)
            if original is not None:
                require(original["generation"] == generation, "operation-activity-mismatch")
            pending[key] = {"operation": key, "generation": generation, "orderMs": bound,
                            "startMs": bound if original is None else min(bound, original["startMs"])}
    return pending


def oldest_pending(pending):
    return min(pending.values(), key=lambda row: (row["startMs"], row["operation"]), default=None)


def with_age(pending, at_ms):
    if pending is None:
        return None
    return {"operation": pending["operation"], "generation": pending["generation"],
            "startMs": pending["startMs"], "ageMs": at_ms - pending["startMs"]}


class Monitor:
    """Store prior proof, first observations and inconclusive intervals durably."""

    def __init__(self, path, *, cadence_ms):
        self.path = path
        require(type(cadence_ms) is int and cadence_ms > 0, "invalid-observation-cadence")
        self.cadence_ms = cadence_ms
        with database(path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS monitor (id INTEGER PRIMARY KEY CHECK(id = 1), state BLOB)")
            initial = {"scope": None, "generation": None, "head": None, "horizon": -1, "lastMs": None,
                       "gapStartMs": None, "gapOldest": None, "gaps": [], "pending": {},
                       "first": {}, "cadenceMs": cadence_ms}
            db.execute("INSERT OR IGNORE INTO monitor VALUES (1, ?)", (encode(initial),))
            actual = json.loads(db.execute("SELECT state FROM monitor").fetchone()[0])
            require(actual["cadenceMs"] == cadence_ms, "observation-cadence-changed")

    def tick(self, at_ms, source, versions):
        try:
            observation = Observation.collect(source, versions)
        except (Refused, sqlite3.Error, OSError, ValueError, TypeError, KeyError) as error:
            reason = str(error) if isinstance(error, Refused) else "proof-path-unavailable"
            observation = {"unavailable": reason}
        return observation, self.replay(at_ms, observation)

    def replay(self, at_ms, observation):
        with database(self.path) as db:
            state = json.loads(db.execute("SELECT state FROM monitor").fetchone()[0])
            last = state["lastMs"]
            require(type(at_ms) is int and at_ms >= 0 and (last is None or at_ms > last),
                    "observation-clock-regressed")
            if last is not None and at_ms - last > self.cadence_ms and state["gapStartMs"] is None:
                state["gapStartMs"] = last + self.cadence_ms
            verdict = "available"
            reason = None
            try:
                require("unavailable" not in observation, observation.get("unavailable"))
                state["pending"] = pending_activity(observation, state, at_ms)
                horizon, ref, head, records = reconcile(observation, state)
                state["head"] = head
                state["scope"] = observation["source"]["scope"]
                require(horizon >= 0 and horizon == observation["source"]["requested"],
                        "checkpoint-behind-requested-cut")
                accepted = observation["cuts"][horizon]
                effects = accepted["effects"]
                require(all(effect["effectMs"] <= at_ms and
                            (effect["observedMs"] is None or effect["observedMs"] <= at_ms) for effect in effects),
                        "source-clock-ahead")
                remaining = {key: row for key, row in state["pending"].items() if row["generation"] > horizon}
                newest_effect = max((effect["effectMs"] for effect in effects), default=-1)
                require(all(row["orderMs"] > newest_effect for row in remaining.values()),
                        "older-effect-pending")
                for key, event in records.items():
                    state["first"].setdefault(key, {"effectMs": event["effectMs"], "firstVerifiedMs": at_ms,
                                                    "ageMs": at_ms - event["effectMs"]})
                state.update({"generation": ref, "horizon": horizon})
                if state["gapStartMs"] is not None:
                    track_gap_pending(state)
                    state["gaps"].append({"startMs": state["gapStartMs"], "endMs": at_ms,
                                          "verdict": "inconclusive",
                                          "oldestPending": with_age(state["gapOldest"], at_ms)})
                    state["gapStartMs"] = None
                    state["gapOldest"] = None
                state["pending"] = remaining
            except (Refused, KeyError, ValueError, TypeError, IndexError, AttributeError) as error:
                verdict = "unavailable"
                reason = str(error) if isinstance(error, Refused) else "proof-observation-invalid"
                if state["gapStartMs"] is None:
                    state["gapStartMs"] = at_ms
                track_gap_pending(state)
            state["lastMs"] = at_ms
            db.execute("UPDATE monitor SET state = ? WHERE id = 1", (encode(state),))
            return {"verdict": verdict, "reason": reason, "atMs": at_ms,
                    "historicalHorizon": state["horizon"], "generation": state["generation"], "head": state["head"],
                    "oldestPending": with_age(oldest_pending(state["pending"]), at_ms),
                    "gapStartMs": state["gapStartMs"], "gaps": state["gaps"], "first": state["first"]}


def track_gap_pending(state):
    candidates = [row for row in (state["gapOldest"], oldest_pending(state["pending"])) if row is not None]
    state["gapOldest"] = min(candidates, key=lambda row: (row["startMs"], row["operation"]), default=None)
