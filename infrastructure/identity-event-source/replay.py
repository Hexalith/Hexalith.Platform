"""Recompute both frontiers from independently pinned offline observations."""

import argparse
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCHEMA = "hexalith.identity-source.v1"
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


def digest(raw):
    return "sha256:" + sha256(raw).hexdigest()


def canonical(obj):
    return digest(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode())


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def flatten(snapshot):
    inventory = []
    check(set(snapshot["ranges"]) == set(STREAMS), "incomplete-range")
    for stream in STREAMS:
        extent = snapshot["ranges"][stream]
        pages = extent["pages"]
        check(
            pages
            and extent["jpaPagesMatched"] == len(pages)
            and pages[-1] == []
            and all(len(p) == 2 for p in pages[:-2])
            and (len(pages) == 1 or 1 <= len(pages[-2]) <= 2),
            "incomplete-range",
        )
        rows = [e for page in pages for e in page]
        keys = [(e["time"], e["native"]) for e in rows]
        check(
            len(rows) == extent["count"]
            and keys == sorted(set(keys))
            and len(rows) == len({e["native"] for e in rows}),
            "unresolved-tie",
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
    # Audit rows are in effect order. Reopening an older seal includes
    # exactly the transitions attributable to its operations.
    transitions = sum(
        CASES.get(op) in ("removed", "restored", "login", "logout") for op in ops
    )
    return {
        "changes": canonical(snapshot["changes"][:transitions]),
        "rollback": snapshot["rollback"] if "abort" in ops else None,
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
    check(set(snapshot["effects"]) == ops.keys(), "unresolved-timeout")
    check(all(e["op"] in ops for e in events), "unregistered-write")
    joins = {native: (op, tx) for native, op, tx in snapshot["joins"]}
    check(len(joins) == len(snapshot["joins"]), "ambiguous-join")
    for event in events:
        check(
            joins.pop(event["native"], None) == (event["op"], event["tx"]),
            "ambiguous-join",
        )
    check({r["op"] for r in snapshot["entries"]} == ops.keys(), "registration-gap")
    member, session, reversal = True, None, None
    changes = iter(snapshot["changes"])
    missing = pending = False
    for op, o in ops.items():
        check(op in CASES, "unregistered-operation")
        outcome = CASES[op]
        path, status, kinds = MAP[outcome]
        admin = path in PRODUCERS[:2]
        check(
            o["path"] == path and 0 < o["generation"] <= snapshot["horizon"],
            "wrong-generation",
        )
        entries = [r for r in snapshot["entries"] if r["op"] == op]
        check(
            [r["path"] for r in entries]
            == ([path] if admin else [path, path + "-post"])
            and entries[0]["entered"] == o["tx"],
            "continuation",
        )
        before = member if admin else session
        for r in entries:
            check(
                r["generation"] == o["generation"]
                and r["started"] == o["started"]
                and r["before"]["state"] == r["paused"]["state"] == before
                and r["before"]["tx"] < r["entered"] < r["paused"]["tx"],
                "entry-proof",
            )
        result = snapshot["effects"][op]
        after = result["after"]["state"]
        check(entries[-1]["paused"]["tx"] < result["after"]["tx"], "effect-order")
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
            check(session is None and after, "login")
            session = after
        elif outcome == "logout":
            check(session and after is None, "logout")
            session = None
        else:
            check(before == after, "unexpected-effect")
        if path == "login":
            check(
                o["loginRequestTx"] is not None
                and entries[-1]["paused"]["tx"]
                < o["loginRequestTx"]
                < result["after"]["tx"],
                "login-request-transaction",
            )
        change = None
        if outcome in ("removed", "restored", "login", "logout"):
            change = next(changes, None)
            check(
                change
                and entries[-1]["paused"]["tx"] < change["tx"] < result["after"]["tx"]
                and change["verb"] == ("INSERT" if after else "DELETE")
                and change["subject"] == "subject"
                and change["category"] == ("membership" if admin else "session")
                and change["target"] == ("ordinary" if admin else before or after),
                "effect-gap",
            )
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
            check(len(orphan) == len(kinds) == 1 and not records, "ambiguous-join")
            transactions.append(joins.pop(orphan[0])[1])
        for tx in transactions:
            check(
                entries[-1]["paused"]["tx"] < tx < result["after"]["tx"],
                "event-transaction",
            )
            if admin and change:
                check(
                    (tx == change["tx"]) == (op != "remove"),
                    "membership-transaction",
                )
            if outcome == "error":
                check(tx != o["loginRequestTx"], "error-transaction")
        for event in records:
            check(
                event["rowDigest"].startswith("sha256:")
                and event["actor"]
                and event["client"]
                and event["resource"]
                and (not admin or event["details"] is True)
                and event["stream"] == ("admin" if admin else "user")
                and event["error"] == (outcome == "error")
                and event["session"] == (None if admin else before or after),
                "projection",
            )
        if result["status"] is None:
            check(
                op == "remove" and not records and len(snapshot["blocked"]) == 1,
                "unresolved-timeout",
            )
            pending = True
            continue
        check(result["status"] == status, "unknown-outcome")
        missing |= Counter(kinds) != Counter(e["kind"] for e in records)
    check(not joins, "ambiguous-join")
    check(next(changes, None) is None, "unregistered-effect")
    check(not pending, "pending-event")
    check(not snapshot["blocked"], "pending-writer")
    check(not missing, "coverage-failure")


def decide(scope, snapshot, seals):
    previous = seals[-1][0] if seals else None
    h = snapshot["horizon"]
    try:
        check(
            scope.get("epoch") and scope.get("baseline") == 1 and (previous or h == 1),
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
        events = flatten(snapshot)
        for generation, seal in seals:
            check(
                canonical(vector(scope, snapshot, events, generation)) == seal,
                "continuity-loss",
            )
        reconcile(snapshot, events)
        proof = vector(scope, snapshot, events, h)
        return {
            "status": "closed",
            "frontier": [h, h],
            "seal": canonical(proof),
            "ranges": proof["ranges"],
        }
    except ValueError as exc:
        return {"status": str(exc), "frontier": [previous, previous], "seal": None}


def replay(packet):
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
        packet["premature"] == "absence-required" and len(packet["hooks"]) == 7,
        "missing-hooks",
    )
    check(scope["realm"] == packet["inventory"]["realm"], "fixture-mismatch")
    for s in cuts:
        decision = decide(scope, s, seals)
        check(decision == s["decision"], "decision-drift")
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
        and before["tx"]
        < empty["snapshotTx"]
        < after["tx"]
        < timeout["entries"][0]["before"]["tx"],
        "baseline-membership",
    )
    check(
        timeout["deadlineMs"] == 10
        and not timeout["effects"]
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
        and held["blocked"] == [released["ranges"]["admin"]["pages"][0][0]["tx"]]
        and held["changes"][0]["tx"] < held["blocked"][0] < held["changes"][1]["tx"],
        "late-writer",
    )
    check(admin["ranges"]["user"] == held["ranges"]["user"], "quiet-stream")
    check(
        [o["op"] for o in by_label["missing"]["operations"]] == list(CASES),
        "missing-case",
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
            < deferred["effects"][late]["after"]["tx"]
            < deferred["snapshotTx"],
            "deferred-write",
        )
    return decisions


def verify(file, expected):
    raw = file.read_bytes()
    check(digest(raw) == expected, "evidence-digest")
    return replay(json.loads(raw))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--expected-digest", required=True)
    args = parser.parse_args()
    for result in verify(args.ledger, args.expected_digest):
        print(result["status"], result["frontier"])
