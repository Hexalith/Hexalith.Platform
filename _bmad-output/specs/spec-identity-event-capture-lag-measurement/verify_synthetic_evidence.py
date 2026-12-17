#!/usr/bin/env python3
"""Replay Story 4.19 synthetic evidence. This checker has no runtime adapters."""

import hashlib
import json
from copy import deepcopy
from pathlib import Path


ROOT = Path(__file__).resolve().parent
AUTHORITIES = {
    "requests": "fixture-driver",
    "effects": "fixture-effect-witness",
    "source": "fixture-source-observer",
    "inventory": "fixture-inventory-observer",
    "receipts": "fixture-durable-service",
    "readback": "fixture-version-reader",
    "checkpoint": "fixture-checkpoint-observer",
    "clock": "fixture-clock-observer",
    "monitor": "fixture-verdict-observer",
}


class Refusal(Exception):
    def __init__(self, verdict, reason):
        self.verdict = verdict
        self.reason = reason


def require(condition, reason, verdict="refused"):
    if not condition:
        raise Refusal(verdict, reason)


def digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return "sha256:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()


def ledger_digest(scope, name, ledger):
    return digest([scope, name, ledger["issuer"], ledger["data"]])


def authenticated_data(scope, ledgers):
    require(set(ledgers) == set(AUTHORITIES), "ledger-inventory-mismatch")
    for name, issuer in AUTHORITIES.items():
        ledger = ledgers[name]
        require(ledger["issuer"] == issuer, "ledger-authority-mismatch")
        require(ledger["digest"] == ledger_digest(scope, name, ledger), "ledger-digest-mismatch")
    return {name: ledger["data"] for name, ledger in ledgers.items()}


def expected_events(requests, effects, horizon):
    require(effects["horizon"] == horizon, "effect-horizon-unproven", "inconclusive")
    require(effects["operations"].keys() == requests.keys(), "effect-coverage-unproven", "inconclusive")
    expected = []
    for operation, request in requests.items():
        outcome = effects["operations"][operation]
        require(outcome in request["outcomes"], "effect-outcome-unresolved", "inconclusive")
        for event_type in request["outcomes"][outcome]:
            expected.append((operation, request["stream"], event_type, request["subject"]))
    return sorted(expected)


def close_source(source, horizon):
    entries = source["entries"]
    streams = source["streams"]
    require(set(streams) == {"admin", "user"}, "source-stream-missing", "inconclusive")
    cuts = {}
    seen = set()
    for name, stream in streams.items():
        require(stream["horizon"] == horizon, "source-horizons-differ", "inconclusive")
        require(not stream["lateBeforeHorizon"], "late-source-record", "inconclusive")
        members = [key for page in stream["pages"] for key in page]
        require(len(members) == stream["end"], "source-pages-unproven", "inconclusive")
        for position, key in enumerate(members, 1):
            entry = entries.get(key)
            require(entry is not None and key not in seen, "source-pages-unproven", "inconclusive")
            require((entry["stream"], entry["position"]) == (name, position),
                    "source-pages-unproven", "inconclusive")
            seen.add(key)
        cuts[name] = stream["end"]
    require(seen == entries.keys(), "unreconciled-source-record", "inconclusive")
    return entries, cuts


def prove_versions(entries, inventory, receipts, readback):
    require(inventory.keys() == entries.keys(), "sink-inventory-mismatch", "failed")
    require(receipts.keys() == readback.keys() == entries.keys(),
            "version-proof-incomplete", "inconclusive")
    versions = {}
    for key, entry in entries.items():
        require(len(inventory[key]) == 1, "conflicting-sink-versions", "failed")
        version = inventory[key][0]
        require(version["kind"] == "record", "sink-delete-marker", "failed")
        projection = digest(entry)
        require(receipts[key] == {"version": version["id"], "content": projection},
                "durable-version-mismatch", "failed")
        require(readback[key] == {"version": version["id"], "entry": entry},
                "readback-mismatch", "failed")
        versions[key] = version["id"]
    return versions


def prove_checkpoint(checkpoint, horizon, cuts, versions):
    generations = checkpoint["generations"]
    require(bool(generations), "checkpoint-unavailable", "inconclusive")
    require(generations[0] == {
        "id": "g0", "previous": None, "fence": 1, "horizon": 0,
        "cuts": {"admin": 0, "user": 0}, "versions": {},
    }, "checkpoint-baseline-unproven", "inconclusive")
    seen = {"g0"}
    for prior, generation in zip(generations, generations[1:]):
        require(generation["id"] not in seen and generation["previous"] == prior["id"],
                "checkpoint-fork", "failed")
        require(generation["fence"] >= prior["fence"], "checkpoint-stale-writer", "failed")
        require(
            generation["horizon"] >= prior["horizon"]
            and all(generation["cuts"][stream] >= offset for stream, offset in prior["cuts"].items())
            and prior["versions"].items() <= generation["versions"].items(),
            "checkpoint-regressed", "failed",
        )
        seen.add(generation["id"])
    head = generations[-1]
    require(head["id"] == checkpoint["head"], "checkpoint-head-unproven", "inconclusive")
    require(head["fence"] == checkpoint["currentFence"], "checkpoint-stale-writer", "failed")
    require((head["horizon"], head["cuts"], head["versions"]) == (horizon, cuts, versions),
            "checkpoint-coverage-mismatch", "failed")
    # A missing acknowledgement is recovery evidence only if its effect was independently resolved.
    for lost in checkpoint["lostAcks"]:
        require(lost["kind"] in {"event", "checkpoint"}, "unknown-acknowledgement-kind")
        actual = versions.get(lost["key"]) if lost["kind"] == "event" else head["id"]
        require(actual is not None and lost["resolvedVersion"] == actual,
                "lost-ack-unresolved", "inconclusive")


def measure(entries, effects, monitor, clock):
    start_error = clock["startErrorMs"]
    end_error = clock["endErrorMs"]
    require(clock["comparable"] and not clock["discontinuity"] and min(start_error, end_error) >= 0,
            "clock-unproven", "inconclusive")
    proof_times = monitor["proofAtMs"]
    require(set(proof_times) == {"effect", "source", "commit", "readback", "checkpoint", "reconcile"},
            "endpoint-unproven", "inconclusive")
    end = monitor["verdictAtMs"]
    require(proof_times["reconcile"] >= max(proof_times.values())
            and proof_times["reconcile"] <= end, "endpoint-backdated", "failed")
    starts = effects["startMsByOperation"]
    require({entry["operation"] for entry in entries.values()} <= starts.keys(),
            "effect-start-unproven", "inconclusive")
    by_event = {key: starts[entry["operation"]] for key, entry in entries.items()}
    for gap in monitor["gaps"]:
        start = by_event.get(gap["pending"])
        channel = gap["channel"]
        require(channel in {"source", "readback", "checkpoint"}, "blackout-channel-unknown")
        require(start is not None and start <= gap["fromMs"]
                < gap["throughMs"] <= proof_times[channel], "blackout-coverage-unproven", "inconclusive")
        require(gap["verdict"] == "unavailable" and gap["frontier"] is None,
                "blackout-stale-success", "failed")
    require(not monitor["gaps"], "observation-unavailable", "inconclusive")
    require(monitor["verdict"] == "verified", "endpoint-unproven", "inconclusive")
    require(all(end >= start for start in by_event.values()), "negative-elapsed", "failed")
    require(all(start - start_error <= proof_times["effect"] + end_error for start in starts.values()),
            "effect-proof-predates-effect", "failed")
    return {key: end + end_error - start + start_error for key, start in by_event.items()}


def review(scope, ledgers):
    try:
        require(scope["kind"] == "synthetic-only" and scope["ratifiedMaximumMs"] is None,
                "fixture-scope-invalid")
        data = authenticated_data(scope, ledgers)
        horizon = scope["horizon"]
        expected = expected_events(data["requests"], data["effects"], horizon)
        entries, cuts = close_source(data["source"], horizon)
        observed = sorted((entry["operation"], entry["stream"], entry["type"], entry["subject"])
                          for entry in entries.values())
        require(observed == expected, "event-coverage-mismatch", "failed")
        versions = prove_versions(entries, data["inventory"], data["receipts"], data["readback"])
        prove_checkpoint(data["checkpoint"], horizon, cuts, versions)
        require(data["monitor"]["horizon"] == horizon, "monitor-cut-unproven", "inconclusive")
        intervals = measure(entries, data["effects"], data["monitor"], data["clock"])
        return {"verdict": "verified-fixture", "upperMsByEvent": intervals}
    except Refusal as refusal:
        return {"verdict": refusal.verdict, "reason": refusal.reason}
    except (AttributeError, KeyError, TypeError, ValueError):
        return {"verdict": "refused", "reason": "malformed-ledger"}


def variant(scope, baseline, case):
    ledgers = deepcopy(baseline)
    for change in case["changes"]:
        name, *path = change["path"]
        if path:
            parent = ledgers[name]["data"]
            for step in path[:-1]:
                parent = parent[step]
            key = path[-1]
        elif change["action"] == "delete":
            parent, key = ledgers, name
        else:
            parent, key = ledgers[name], "data"
        if change["action"] == "delete":
            del parent[key]
        elif change["action"] == "append":
            parent[key].append(change["value"])
        elif change["action"] == "replace":
            parent[key] = change["value"]
        else:
            raise ValueError("fixture-action-unknown")
    # Fixture authors can issue deliberately adverse evidence. A tamper case leaves the seal unchanged.
    for name in case["reseal"]:
        ledger = ledgers[name]
        ledger["digest"] = ledger_digest(scope, name, ledger)
    return ledgers


def replay(packet):
    require(packet["schema"] == "hexalith.story-419.synthetic-evidence.v1", "fixture-schema-invalid")
    results = {}
    for case in packet["cases"]:
        name = case["name"]
        require(name not in results, "fixture-name-reused")
        scope = packet["scope"] | case.get("scopeOverride", {})
        observed = review(scope, variant(scope, packet["ledgers"], case))
        results[name] = {"matched": observed == case["expected"], **observed}
    require(bool(results), "fixture-cases-missing")
    return results


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("duplicate-json-field")
    return fields


def load_json(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"), object_pairs_hook=unique_fields)


def main():
    packet = load_json("synthetic-evidence.json")
    results = replay(packet)
    manifest = load_json("attempt-manifest.template.json")
    blockers = [item["refusal"] for item in manifest["bindings"]
                if any(item[field] is None for field in ("owner", "binding", "evidence"))]
    require(len(blockers) == len(manifest["bindings"]) > 0 and manifest["runReady"] is False
            and manifest["ratifiedMaximumMs"] is None, "template-execution-state-invalid")
    require(manifest["story414"] == {
        "status": "in-progress",
        "provisioning": "HOLD",
        "liveQualification": "HOLD",
        "credentialIssuance": "HOLD",
        "stage1": "HOLD",
        "outstandingAccessChecks": 17,
        "scalewayFrPar": "HOLD",
        "replacementApproved": False,
        "downstreamGatesOpen": False,
    }, "story-414-hold-changed")
    print(json.dumps({"scope": "synthetic-only", "runReady": False, "cases": results,
                      "unresolvedAttemptPrerequisites": blockers}, indent=2))
    return 0 if all(result["matched"] for result in results.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
