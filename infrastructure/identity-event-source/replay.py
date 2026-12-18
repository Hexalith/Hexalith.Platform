"""Recompute both frontiers from independently pinned offline observations."""

import argparse
import itertools
import json
import re
from collections import Counter
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCHEMA = "hexalith.identity-source.v2"
STREAMS = ("admin", "user")
PRODUCERS = ["removal", "witnessed-re-add", "login", "logout"]
# Scoped cases only. Each row declares path, terminal HTTP status and *all*
# expected event kinds (including secondary writes) before any request.
MAP = {
    "removed": ["removal", 204, ["GROUP_MEMBERSHIP_DELETE"]],
    "absent": ["removal", 204, []],
    "rollback": ["removal", 500, []],
    "restored": ["witnessed-re-add", 204, ["GROUP_MEMBERSHIP_CREATE"]],
    "login": ["login", 302, ["LOGIN"]],
    "error": ["login", 200, ["LOGIN_ERROR"]],
    "logout": ["logout", 200, ["LOGOUT"]],
}
CASES = {
    "remove": "removed",
    "login": "login",
    "no-change": "absent",
    "readd": "restored",
    "abort": "rollback",
    "tie-a": "removed",
    "tie-b": "restored",
    "tie-c": "removed",
    "logout": "logout",
    "error": "error",
    "again": "login",
    "later-admin": "restored",
    "later-user": "logout",
    "contradiction": "removed",
}


HOOKS = {
    "org/keycloak/services/resources/admin/AdminRoot",
    "org/keycloak/services/resources/admin/AdminEventBuilder",
    "org/keycloak/services/resources/admin/UserResource",
    "org/keycloak/services/resources/LoginActionsService",
    "org/keycloak/protocol/oidc/endpoints/AuthorizationEndpoint",
    "org/keycloak/protocol/oidc/endpoints/LogoutEndpoint",
    "org/keycloak/events/jpa/JpaEventStoreProvider",
}
SPLIT = "remove"


def valid_digest(value):
    return isinstance(value, str) and re.fullmatch(r"sha256:[0-9a-f]{64}", value)


def validate_hooks(hooks):
    check(set(hooks) == HOOKS, "missing-hooks")
    for record in hooks.values():
        check(
            set(record) == {"original", "loaded"}
            and all(valid_digest(v) for v in record.values())
            and record["original"] != record["loaded"],
            "invalid-hook",
        )
    return canonical(hooks)


def digest(raw):
    return "sha256:" + sha256(raw).hexdigest()


def canonical(obj):
    return digest(
        json.dumps(obj, allow_nan=False, sort_keys=True, separators=(",", ":")).encode()
    )


class Refusal(ValueError):
    pass


def check(ok, reason):
    if not ok:
        raise Refusal(reason)


def parse(raw):
    def unique(items):
        obj = dict(items)
        check(len(obj) == len(items), "duplicate-key")
        return obj

    def invalid(_):
        raise ValueError("invalid-number")

    return json.loads(
        raw, object_pairs_hook=unique, parse_constant=invalid, parse_float=invalid
    )


def load(path):
    return parse(path.read_bytes())


def positive(value):
    return type(value) is int and value > 0


def flatten(snapshot):
    inventory = []
    check(set(snapshot["ranges"]) == set(STREAMS), "incomplete-range")
    for stream in STREAMS:
        extent = snapshot["ranges"][stream]
        pages = extent["pages"]
        check(
            pages
            and type(extent["jpaPagesMatched"]) is int
            and extent["jpaPagesMatched"] == len(pages)
            and pages[-1] == []
            and all(len(p) == 2 for p in pages[:-2])
            and (len(pages) == 1 or 1 <= len(pages[-2]) <= 2),
            "incomplete-range",
        )
        rows = [e for page in pages for e in page]
        keys = [(e["time"], e["native"]) for e in rows]
        check(
            type(extent["count"]) is int
            and len(rows) == extent["count"] <= 256
            and all(positive(t) and isinstance(n, str) and n for t, n in keys)
            and keys == sorted(set(keys))
            and len(rows) == len({e["native"] for e in rows}),
            "unresolved-tie",
        )
        check(
            canonical(extent["jpaKeys"])
            == canonical([[[e["time"], e["native"]] for e in page] for page in pages]),
            "jpa-page-disagreement",
        )
        inventory.extend(dict(e, stream=stream) for e in rows)
    return inventory


def vector(scope, snapshot, events, horizon):
    operations = [o for o in snapshot["operations"] if o["generation"] <= horizon]
    ops = {o["op"] for o in operations}
    records = [e for e in events if e["op"] in ops]
    extents = {}
    for stream in STREAMS:
        positions = [[e["time"], e["native"]] for e in records if e["stream"] == stream]
        extents[stream] = {
            "count": len(positions),
            "first": positions[0] if positions else None,
            "last": positions[-1] if positions else None,
        }
    effects = {op: snapshot["effects"].get(op) for op in ops}
    entries = [row for row in snapshot["entries"] if row["op"] in ops]
    # Match the independent transaction to the witnessed request interval.
    intervals = [
        (r["paused"]["tx"], effects[r["op"]]["after"]["tx"])
        for r in entries
        if effects[r["op"]]
    ]
    changes = [
        c
        for c in snapshot["changes"]
        if any(start < c["tx"] < end for start, end in intervals)
    ]
    return {
        "changes": canonical(changes),
        "rollback": snapshot["rollback"]
        if any(CASES.get(op) == "rollback" for op in ops)
        else None,
        "scope": scope,
        "horizon": horizon,
        "ranges": extents,
        "operations": canonical(operations),
        "entries": canonical(entries),
        "effects": canonical(effects),
        "events": canonical(records),
    }


def reconcile(snapshot, events):
    ops = {row["op"]: row for row in snapshot["operations"]}
    check(len(ops) == len(snapshot["operations"]), "ambiguous-operation")
    check(set(snapshot["effects"]) <= ops.keys(), "unregistered-effect")
    check(set(snapshot["effects"]) == ops.keys(), "unresolved-timeout")
    check(
        snapshot["rollback"] is None or any(CASES.get(op) == "rollback" for op in ops),
        "rollback-proof",
    )
    check(all(e["op"] in ops for e in events), "unregistered-write")
    joins = {
        (realm, stream, native): (op, tx)
        for native, op, tx, realm, stream in snapshot["joins"]
    }
    check(
        all(
            realm == snapshot["realm"]
            and stream in STREAMS
            and isinstance(n, str)
            and n
            and positive(tx)
            for n, _, tx, realm, stream in snapshot["joins"]
        ),
        "ambiguous-join",
    )
    check(len(joins) == len(snapshot["joins"]), "ambiguous-join")
    for event in events:
        check(
            joins.pop((snapshot["realm"], event["stream"], event["native"]), None)
            == (event["op"], event["tx"]),
            "ambiguous-join",
        )
    check({r["op"] for r in snapshot["entries"]} == ops.keys(), "registration-gap")
    member, session, reversal = True, None, None
    last_witness = 0
    changes = iter(snapshot["changes"])
    missing = pending = False
    for op, o in ops.items():
        check(op in CASES, "unregistered-operation")
        outcome = CASES[op]
        path, status, kinds = MAP[outcome]
        admin = path in PRODUCERS[:2]
        check(
            o["path"] == path
            and positive(o["generation"])
            and o["generation"] <= snapshot["horizon"],
            "wrong-generation",
        )
        entries = [r for r in snapshot["entries"] if r["op"] == op]
        check(
            [r["path"] for r in entries]
            == ([path] if admin else [path, path + "-post"])
            and positive(o["tx"])
            and entries[0]["entered"] == o["tx"]
            and (admin or entries[0]["paused"]["tx"] < entries[1]["before"]["tx"]),
            "continuation",
        )
        before = member if admin else session
        for r in entries:
            check(
                positive(r["generation"])
                and r["generation"] == o["generation"]
                and positive(r["started"])
                and positive(o["started"])
                and positive(r["before"]["tx"])
                and positive(r["entered"])
                and positive(r["paused"]["tx"])
                and (
                    not admin
                    or (
                        r["before"]["state"] is before
                        and r["paused"]["state"] is before
                    )
                )
                and r["started"] == o["started"]
                and r["before"]["state"] == r["paused"]["state"] == before
                and r["before"]["tx"] < r["entered"] < r["paused"]["tx"],
                "entry-proof",
            )
        result = snapshot["effects"][op]
        after = result["after"]["state"]
        check(
            positive(result["after"]["tx"])
            and entries[-1]["paused"]["tx"]
            < result["after"]["tx"]
            < snapshot["snapshotTx"],
            "effect-order",
        )
        if outcome == "removed":
            check(member is True and after is False, "removal")
            member = False
            reversal = op
        elif outcome == "restored":
            check(
                member is False
                and after is True
                and result["reverses"] == reversal
                and reversal
                and snapshot["effects"][reversal]["after"]["tx"]
                < entries[0]["before"]["tx"],
                "unwitnessed-reversal",
            )
            member = True
            reversal = None
        elif outcome == "login":
            check(
                session is None
                and isinstance(after, str)
                and re.fullmatch(r"[a-f0-9]{64}", after),
                "login",
            )
            session = after
        elif outcome == "logout":
            check(session and after is None, "logout")
            session = None
        else:
            check((before is after if admin else before == after), "unexpected-effect")
        # The driver observes each effect before starting the next operation,
        # even when the split removal's event is still pending.
        check(last_witness < entries[0]["before"]["tx"], "effect-order")
        last_witness = result["after"]["tx"]
        if not admin:
            check(
                o["requestTx"] is not None
                and entries[-1]["paused"]["tx"]
                < o["requestTx"]
                < result["after"]["tx"],
                "request-transaction",
            )
        else:
            check(o["requestTx"] is None, "request-transaction")
        change = None
        if outcome in ("removed", "restored", "login", "logout"):
            change = next(changes, None)
        if outcome == "logout" and change and change["verb"] == "REFRESH":
            # A same-second GET may leave the last refresh unchanged.
            refresh = change
            check(
                refresh
                and refresh["verb"] == "REFRESH"
                and refresh["category"] == "session"
                and refresh["target"] == before
                and refresh["subject"] == "subject"
                and entries[0]["paused"]["tx"]
                < refresh["tx"]
                < entries[1]["before"]["tx"],
                "logout-refresh",
            )
            change = next(changes, None)
        if outcome in ("removed", "restored", "login", "logout"):
            check(
                change
                and entries[-1]["paused"]["tx"] < change["tx"] < result["after"]["tx"]
                and change["verb"] == ("INSERT" if after else "DELETE")
                and change["subject"] == "subject"
                and change["category"] == ("membership" if admin else "session")
                and change["target"] == ("ordinary" if admin else before or after),
                "effect-gap",
            )
        if outcome in ("login", "logout"):
            # Attribute the authoritative transition even if both retained
            # records disappeared. Only an attributed loss proves a contradiction.
            check(change["tx"] == o["requestTx"] + 1, "session-transaction")
        if outcome == "rollback":
            check(
                snapshot["rollback"]
                and snapshot["rollback"][1] == "aborted"
                and entries[-1]["paused"]["tx"]
                < snapshot["rollback"][0]
                < result["after"]["tx"],
                "rollback-proof",
            )
        records = [e for e in events if e["op"] == op]
        # A unique, attributable join can outlive a missing mandatory event.
        # Check its transaction too, but never count the join as an event.
        transactions = [e["tx"] for e in records]
        orphan = [key for key, value in joins.items() if value[0] == op]
        if orphan:
            check(result["status"] is not None, "ambiguous-join")
            check(
                len(orphan) == len(kinds) == 1
                and orphan[0][1] == ("admin" if admin else "user")
                and not records,
                "ambiguous-join",
            )
            transactions.append(joins.pop(orphan[0])[1])
        for tx in transactions:
            check(
                entries[-1]["paused"]["tx"] < tx < result["after"]["tx"],
                "event-transaction",
            )
            if admin and change:
                check(
                    tx > change["tx"] if op == SPLIT else tx == change["tx"],
                    "membership-transaction",
                )
            if outcome in ("login", "logout"):
                check(tx == o["requestTx"], "session-transaction")
            if outcome == "error":
                check(tx > o["requestTx"], "error-transaction")
        for event in records:
            check(
                valid_digest(event["rowDigest"])
                and o["started"] <= event["time"] <= snapshot["observedMs"]
                and event["actor"] is True
                and event["client"] is True
                and event["resource"] is True
                and (not admin or event["details"] is True)
                and event["stream"] == ("admin" if admin else "user")
                and event["error"]
                == ("invalid_user_credentials" if outcome == "error" else None)
                and event["session"] == (None if admin else before or after),
                "projection",
            )
        if result["status"] is None:
            check(
                op == SPLIT
                and not records
                and len(snapshot["blocked"]) == 1
                and change["tx"] < snapshot["blocked"][0] < result["after"]["tx"],
                "unresolved-timeout",
            )
            pending = True
            continue
        check(result["status"] == status, "unknown-outcome")
        missing |= Counter(kinds) != Counter(e["kind"] for e in records)
    check(not joins, "ambiguous-join")
    ordered = list(ops.values())
    check(
        all(
            a["tx"] < b["tx"]
            and a["generation"] <= b["generation"]
            and a["started"] <= b["started"]
            for a, b in itertools.pairwise(ordered)
        ),
        "enrollment-order",
    )
    check(next(changes, None) is None, "unregistered-effect")
    check(not missing, "coverage-failure")
    check(not pending, "pending-event")
    check(not snapshot["blocked"], "pending-writer")


def decide(scope, snapshot, seals):
    previous = None
    try:
        previous = seals[-1][0] if seals else None
        h = snapshot["horizon"]
        check(
            positive(h)
            and positive(snapshot["snapshotTx"])
            and positive(snapshot["observedMs"]),
            "snapshot",
        )
        check(
            isinstance(scope.get("epoch"), str)
            and scope["epoch"].strip()
            and isinstance(scope.get("realm"), str)
            and scope["realm"].strip()
            and positive(scope["baseline"])
            and scope["baseline"] == 1
            and (previous or h == 1),
            "baseline",
        )
        check(
            snapshot["realm"] == scope["realm"] and snapshot["epoch"] == scope["epoch"],
            "epoch-reset",
        )
        check(
            snapshot["seals"] == seals and (previous is None or h > previous),
            "seal-readback",
        )
        check(
            snapshot["isolation"] == "repeatable read" and snapshot["readonly"] == "on",
            "snapshot",
        )
        check(
            all(positive(g) and valid_digest(d) for g, d in snapshot["seals"]),
            "seal-readback",
        )
        if snapshot.get("label") == "timeout" or "deadlineMs" in snapshot:
            check(
                snapshot.get("label") == "timeout"
                and type(snapshot.get("deadlineMs")) is int
                and snapshot["deadlineMs"] == 10,
                "deadline",
            )
        events = flatten(snapshot)
        check(
            all(
                positive(t) and t < snapshot["snapshotTx"] for t in snapshot["blocked"]
            ),
            "pending-writer",
        )
        check(
            all(
                positive(o["started"]) and o["started"] <= snapshot["observedMs"]
                for o in snapshot["operations"]
            ),
            "clock",
        )
        ages = {
            o["op"]: snapshot["observedMs"] - o["started"]
            for o in snapshot["operations"]
            if snapshot["effects"].get(o["op"], {}).get("status") is None
        }
        if "deadlineMs" in snapshot:
            check(ages.get(SPLIT, -1) >= snapshot["deadlineMs"], "deadline")
        for generation, seal in seals:
            check(
                canonical(vector(scope, snapshot, events, generation)) == seal,
                "continuity-loss",
            )
        reconcile(snapshot, events)
        check(snapshot["pendingAgeMs"] == ages, "pending-age")
        proof = vector(scope, snapshot, events, h)
        return {
            "status": "closed",
            "frontier": [h, h],
            "seal": canonical(proof),
            "ranges": proof["ranges"],
        }
    except (
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        AttributeError,
        OverflowError,
    ) as exc:
        reason = str(exc) if isinstance(exc, Refusal) else "malformed"
        return {"status": reason, "frontier": [previous, previous], "seal": None}


def isolated_faults(scope, cases):
    control = dict(cases["reset"], epoch=scope["epoch"])
    reference = decide(scope, control, control["seals"])
    check(
        cases["reset"]["epoch"] == "reset"
        and control["epoch"] != cases["reset"]["epoch"]
        and reference["frontier"] == [8, 8]
        and reference["status"] == "closed",
        "reset-control",
    )
    # Each fault must differ from the repaired control by exactly its own
    # row mutation. Independent counts and native page keys are checked too.
    normal = flatten(control)
    for label, op in (
        ("missing", "contradiction"),
        ("bypass", None),
        ("changed", SPLIT),
        ("retention", SPLIT),
    ):
        item = cases[label]
        actual = flatten(item)
        check(
            [e for e in actual if e["op"] != op]
            == [e for e in normal if e["op"] != op],
            "fault-isolation",
        )
        delta = [e for e in actual if e["op"] == op]
        if label == "changed":
            (original,) = (e for e in normal if e["op"] == op)
            check(
                len(delta) == 1
                and delta[0]["rowDigest"] != original["rowDigest"]
                and valid_digest(delta[0]["rowDigest"])
                and delta[0]
                == dict(
                    original, time=original["time"] + 1, rowDigest=delta[0]["rowDigest"]
                ),
                "changed-proof",
            )
        elif label == "bypass":
            check(
                len(delta) == 1
                and delta[0]["stream"] == "user"
                and delta[0]["kind"] == "LOGIN"
                and delta[0]["time"] == 1
                and valid_digest(delta[0].get("rowDigest"))
                and positive(delta[0]["tx"])
                and cases["missing"]["snapshotTx"] < delta[0]["tx"] < item["snapshotTx"]
                and delta[0]["actor"]
                is delta[0]["client"]
                is delta[0]["session"]
                is delta[0]["error"]
                is None
                and delta[0]["details"] is delta[0]["resource"] is False,
                "bypass-proof",
            )
        else:
            check(not delta, "loss-proof")
        check(
            item["joins"] == control["joins"]
            and decide(scope, dict(item, ranges=control["ranges"]), item["seals"])
            == reference,
            "fault-isolation",
        )


def replay(packet):
    try:
        return replay_checked(packet)
    except (KeyError, IndexError, TypeError, AttributeError, OverflowError) as exc:
        raise ValueError("malformed") from exc


def replay_checked(packet):
    check(
        packet["schema"] == SCHEMA
        and packet["cases"] == CASES
        and packet["outcomes"] == MAP,
        "declarations",
    )
    scope = packet["scope"]
    check(
        scope["baseline"] == 1 and scope["inventory"] == canonical(packet["inventory"]),
        "inventory",
    )
    seals = []
    decisions = []
    cuts = packet["cuts"]
    expected = [
        ("baseline", 1, "closed"),
        ("timeout", 2, "unresolved-timeout"),
        ("held", 3, "pending-event"),
        ("released", 3, "closed"),
        ("admin-only", 4, "closed"),
        ("paged", 5, "closed"),
        ("deferred", 6, "closed"),
        ("quiet", 7, "closed"),
        ("missing", 8, "coverage-failure"),
        ("bypass", 8, "unregistered-write"),
        ("changed", 8, "continuity-loss"),
        ("retention", 8, "continuity-loss"),
        ("reset", 8, "epoch-reset"),
    ]
    check(
        [(s["label"], s["horizon"], s["decision"]["status"]) for s in cuts] == expected,
        "case-list",
    )
    check(
        packet["premature"] == "absence-required"
        and scope["hooks"] == validate_hooks(packet["hooks"]),
        "missing-hooks",
    )
    check(scope["realm"] == packet["inventory"]["realm"], "fixture-mismatch")
    last_tx = last_time = last_horizon = 0
    seen = set()
    for s in cuts:
        check(
            positive(s["snapshotTx"])
            and last_tx < s["snapshotTx"]
            and last_time <= s["observedMs"],
            "snapshot-order",
        )
        # The single driver starts each new request after the preceding
        # snapshot opens, including the two interleaved page callbacks.
        for op in s["operations"]:
            if op["op"] not in seen:
                check(
                    op["generation"] == last_horizon + 1
                    and last_tx < op["tx"] < s["snapshotTx"]
                    and last_time <= op["started"],
                    "snapshot-enrollment",
                )
        for entry in s["entries"]:
            if entry["op"] not in seen:
                check(last_tx < entry["before"]["tx"], "snapshot-enrollment")
        seen.update(o["op"] for o in s["operations"])
        last_horizon = s["horizon"]
        last_tx, last_time = s["snapshotTx"], s["observedMs"]
        check(s["realm"] == scope["realm"], "fixture-mismatch")
        ages = {
            o["op"]: s["observedMs"] - o["started"]
            for o in s["operations"]
            if s["effects"].get(o["op"], {}).get("status") is None
        }
        check(canonical(ages) == canonical(s["pendingAgeMs"]), "pending-age")
        check(s["seals"] == seals, "seal-readback")
        decision = decide(scope, s, seals)
        check(canonical(decision) == canonical(s["decision"]), "decision-drift")
        decisions.append(decision)
        if decision["seal"]:
            seals.append([s["horizon"], decision["seal"]])
    by_label = {s["label"]: s for s in cuts}
    empty, timeout, held, released, admin, paged, deferred, quiet = (
        by_label[key]
        for key in (
            "baseline",
            "timeout",
            "held",
            "released",
            "admin-only",
            "paged",
            "deferred",
            "quiet",
        )
    )
    before, after = packet["baselineMembership"]
    check(
        before["state"] is True
        and after["state"] is True
        and positive(before["tx"])
        and positive(after["tx"])
        and before["tx"]
        < empty["snapshotTx"]
        < after["tx"]
        < timeout["entries"][0]["before"]["tx"],
        "baseline-membership",
    )
    check(
        timeout["deadlineMs"] == 10
        and timeout["rollback"] is None
        and not timeout["effects"]
        and not timeout["joins"]
        and timeout["pendingAgeMs"][SPLIT] <= held["pendingAgeMs"][SPLIT]
        and timeout["operations"] == held["operations"][:1]
        and timeout["entries"] == held["entries"][:1]
        and timeout["blocked"] == held["blocked"]
        and timeout["changes"] == held["changes"][:1]
        and not flatten(timeout)
        and timeout["snapshotTx"] < held["effects"]["remove"]["after"]["tx"],
        "timeout-proof",
    )
    check(not empty["operations"] and not flatten(empty), "baseline-not-empty")
    check(
        held["operations"] == released["operations"]
        and held["entries"] == released["entries"]
        and held["changes"] == released["changes"]
        and [(o["op"], o["generation"]) for o in held["operations"]]
        == [("remove", 2), ("login", 3)]
        and held["effects"]["login"] == released["effects"]["login"]
        and held["effects"]["remove"]["after"] == released["effects"]["remove"]["after"]
        and held["ranges"]["user"] == released["ranges"]["user"]
        and held["ranges"]["user"]["count"] == 1
        and held["ranges"]["admin"]["count"] == 0
        and held["blocked"]
        == [released["ranges"]["admin"]["pages"][0][0]["tx"] & 0xFFFFFFFF]
        and held["changes"][0]["tx"] < held["blocked"][0] < held["changes"][1]["tx"],
        "late-writer",
    )
    check(admin["ranges"]["user"] == held["ranges"]["user"], "quiet-stream")
    check(
        [o["op"] for o in by_label["missing"]["operations"]] == list(CASES),
        "missing-case",
    )
    tied = [
        e
        for e in flatten(paged)
        if e["op"] in ("tie-a", "tie-b", "tie-c", "logout", "error", "again")
    ]
    check(
        len(tied) == 6
        and len({e["op"] for e in tied}) == 6
        and len({e["time"] for e in tied}) == 1,
        "tie-set",
    )
    for stream in STREAMS:
        extent = paged["ranges"][stream]
        pages = extent["pages"]
        boundary = 2 if stream == "admin" else 1
        check(
            len(pages) > boundary
            and pages[boundary]
            and pages[boundary - 1][-1]["time"] == pages[boundary][0]["time"],
            "missing-tie",
        )
        check(
            extent["interleave"]
            == {
                "afterPage": boundary,
                "readerBefore": paged["snapshotTx"],
                "readerAfter": paged["snapshotTx"],
                "concurrentCount": extent["count"] + 1,
            },
            "page-interleave",
        )
        late = "later-" + stream
        after = deferred["ranges"][stream]
        check(
            after["count"] == extent["count"] + 1
            and after == quiet["ranges"][stream]
            and late not in paged["effects"]
            and late in deferred["effects"]
            and paged["snapshotTx"]
            < next(r["before"]["tx"] for r in deferred["entries"] if r["op"] == late)
            < deferred["effects"][late]["after"]["tx"]
            < deferred["snapshotTx"],
            "deferred-write",
        )
    isolated_faults(scope, by_label)
    return decisions


def verify(file, expected):
    raw = file.read_bytes()
    check(digest(raw) == expected, "evidence-digest")
    return replay(parse(raw))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--expected-digest", required=True)
    args = parser.parse_args()
    for result in verify(args.ledger, args.expected_digest):
        print(result["status"], result["frontier"])
