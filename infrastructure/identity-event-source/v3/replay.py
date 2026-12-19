"""Reconcile private-source observations without a running provider or database."""

import argparse
import re
from collections import Counter
from pathlib import Path

from replay import (
    PRODUCERS,
    STREAMS,
    Refusal,
    canonical,
    check,
    digest,
    flatten,
    parse,
    positive,
    valid_digest,
    validate_hooks,
)

SCHEMA = "hexalith.identity-source.v3"
DELETE = "GROUP_MEMBERSHIP_DELETE"
MAP = {
    "interrupted": ["removal", None, [DELETE]],
    "removed": ["removal", 204, [DELETE]],
    "secondary": ["removal", 204, [DELETE, DELETE]],
    "absent": ["removal", 204, []],
    "admin-error": ["removal", 403, []],
    "rollback": ["removal", 500, []],
    "restored": ["witnessed-re-add", 204, ["GROUP_MEMBERSHIP_CREATE"]],
    "login": ["login", 302, ["LOGIN"]],
    "login-error": ["login", 200, ["LOGIN_ERROR"]],
    "login-rollback": ["login", 500, []],
    "logout": ["logout", 200, ["LOGOUT"]],
    "logout-error": ["logout", 400, ["LOGOUT_ERROR"]],
}
CASES = {
    "recovery": [
        "interrupted",
        "login",
        "absent",
        "restored",
        "rollback",
        "removed",
        "restored",
        "removed",
        "logout",
        "login-error",
        "login",
        "restored",
        "logout",
        "login-rollback",
        "admin-error",
        "logout-error",
        "secondary",
        "restored",
        "removed",
    ],
    "permanent": ["interrupted", "login"],
    "invalid": ["login"],
    "changed": ["removed", "restored"],
    "deleted": ["removed", "restored"],
    "reset": ["removed", "restored"],
}
FAULTS = ("changed", "deleted", "reset")


def initial(scope):
    return {
        "scope": scope,
        "seals": [],
        "streamSeals": [],
        "invalidated": [],
        "aliases": {},
        "pending": {},
    }


def hex64(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value)


def flatten_stream(item, stream):
    extent = item["ranges"][stream]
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
    return [dict(e, stream=stream) for e in rows]


def witness_seal(scope, item, horizon):
    ops = [o for o in item["operations"] if o["generation"] <= horizon]
    names = {o["op"] for o in ops}
    entries = [e for e in item["entries"] if e["op"] in names]
    effects = {k: v for k, v in item["effects"].items() if k in names}
    end = max((v["after"]["tx"] for v in effects.values()), default=0)
    return canonical(
        [
            scope,
            horizon,
            ops,
            entries,
            effects,
            [c for c in item["changes"] if c["tx"] <= end],
            [j for j in item["joins"] if j[1] in names],
        ]
    )


def stream_seal(scope, item, stream_events, stream, horizon):
    ops = [o for o in item["operations"] if o["generation"] <= horizon]
    names = {o["op"] for o in ops}
    retained = [e for e in stream_events if e.get("op") in names]
    keys = [[e["time"], e["native"]] for e in retained]
    extent = {
        "count": len(keys),
        "first": keys[0] if keys else None,
        "last": keys[-1] if keys else None,
    }
    return canonical(
        [
            scope,
            horizon,
            stream,
            extent,
            retained,
            witness_seal(scope, item, horizon),
        ]
    )


def seal(scope, item, events, horizon):
    ops = [o for o in item["operations"] if o["generation"] <= horizon]
    names = {o["op"] for o in ops}
    retained = [e for e in events if e.get("op") in names]
    entries = [e for e in item["entries"] if e["op"] in names]
    effects = {k: v for k, v in item["effects"].items() if k in names}
    end = max((v["after"]["tx"] for v in effects.values()), default=0)
    ranges = {}
    for stream in STREAMS:
        keys = [[e["time"], e["native"]] for e in retained if e["stream"] == stream]
        ranges[stream] = {
            "count": len(keys),
            "first": keys[0] if keys else None,
            "last": keys[-1] if keys else None,
        }
    proof = [
        scope,
        horizon,
        ranges,
        ops,
        entries,
        effects,
        retained,
        [c for c in item["changes"] if c["tx"] <= end],
        [j for j in item["joins"] if j[1] in names],
    ]
    return canonical(proof), ranges


def attempts(request, start, end):
    rows = request["attempts"]
    check(
        request["released"] is True
        and rows
        and all(
            positive(t)
            and start < t < end
            and status in ("committed", "aborted", "in progress")
            for _, t, status in rows
        ),
        "attempt",
    )
    result = {phase: (tx, status) for phase, tx, status in rows}
    check(len(result) == len(rows) and "request" in result, "attempt")
    return result


def outcome(o, entries, effect, expected, before, changes, item):
    """Prove the effect and receipt ordering before inspecting retained events."""
    path, status, _kinds = MAP[expected]
    admin = path in PRODUCERS[:2]
    single = admin or expected == "logout-error"
    routes = [path] if single else [path, path + "-post"]
    requests = o["requests"]
    check(
        path == o["path"]
        and [e["path"] for e in entries] == routes
        and set(requests) == set(routes)
        and o["tx"] == entries[0]["entered"]
        and entries[0]["current"] == o["generation"],
        "continuation",
    )
    for e in entries:
        req = requests[e["path"]]
        check(
            all(positive(e[k]) for k in ("generation", "entered", "started", "current"))
            and e["generation"] == o["generation"]
            and e["started"] == o["started"]
            and req["entered"] == e["entered"]
            and req["current"] == e["current"]
            and o["generation"] <= e["current"] <= item["horizon"]
            and positive(e["before"]["tx"])
            and positive(e["paused"]["tx"])
            and e["before"]["tx"] < e["entered"] < e["paused"]["tx"]
            and canonical(e["before"]["state"])
            == canonical(e["paused"]["state"])
            == canonical(before),
            "entry-proof",
        )
    if single:
        check(
            o["continuation"] is None and requests[path]["binding"] is None,
            "continuation",
        )
    else:
        first, last = entries
        proof = requests[path]["binding"]
        issue = attempts(requests[path], first["paused"]["tx"], last["before"]["tx"])
        check(
            hex64(proof)
            and proof == requests[routes[1]]["binding"]
            and set(issue) == {"request"}
            and issue["request"][1] == "committed"
            and o["continuation"]
            == [
                proof,
                o["generation"],
                o["started"],
                issue["request"][0],
                last["entered"],
            ],
            "continuation",
        )
    after = effect["after"]["state"]
    end = effect["after"]["tx"]
    check(
        positive(end) and end < item["snapshotTx"] and effect["status"] == status,
        "effect",
    )
    final = entries[-1]
    receipts = attempts(
        requests[final["path"]], final["paused"]["tx"], item["snapshotTx"]
    )
    tx, verdict = receipts.pop("request")
    aborted = expected in ("admin-error", "rollback", "login-rollback")
    check(
        tx < end and verdict == ("aborted" if aborted else "committed"),
        "request-status",
    )
    if expected in ("interrupted", "removed", "secondary"):
        check(before is True and after is False, "removal")
    elif expected == "restored":
        check(before is False and after is True, "reversal")
    elif expected == "login":
        check(before is None and hex64(after), "login")
    elif expected == "logout":
        check(hex64(before) and after is None, "logout")
    else:
        check(
            canonical(before) == canonical(after)
            and (expected != "absent" or after is False),
            "no-effect",
        )
    if expected == "logout" and changes and changes[0]["verb"] == "REFRESH":
        refresh = changes.pop(0)
        check(
            refresh["subject"] == "subject"
            and refresh["category"] == "session"
            and refresh["target"] == before
            and refresh["tx"] == issue["request"][0] + 1
            and entries[0]["paused"]["tx"] < refresh["tx"] < final["before"]["tx"],
            "refresh",
        )
    if before != after:
        change_tx = tx if admin else tx + 1
        check(
            change_tx < end
            and changes
            and changes.pop(0)
            == {
                "tx": change_tx,
                "subject": "subject",
                "category": "membership" if admin else "session",
                "target": "ordinary" if admin else before or after,
                "verb": "INSERT" if after else "DELETE",
            },
            "audited-effect",
        )
    committed = []
    if expected in ("rollback", "login-rollback"):
        check("event" in receipts, "event-transaction")
    if "event" in receipts and expected not in ("admin-error", "interrupted"):
        event_tx, event_status = receipts.pop("event")
        separate = expected in ("login-error", "logout-error")
        check(
            (tx < event_tx if separate else tx == event_tx)
            and event_tx < end
            and event_status == verdict,
            "event-transaction",
        )
        if not aborted:
            committed.append(event_tx)
    pending = False
    if expected in ("interrupted", "secondary"):
        created, delivered, payload, native = o["outbox"]
        worker, state = receipts.pop("delivery")
        check(
            created == tx and hex64(payload) and tx < worker < end
            and re.fullmatch("[0-9a-f]{129}", native),
            "outbox",
        )
        if expected == "secondary":
            check(delivered == worker and state == "committed", "secondary")
            committed.append(worker)
        else:
            check(
                state in ("in progress", "aborted")
                and item["blocked"] == ([worker] if state == "in progress" else []),
                "interruption",
            )
            pending = delivered is None
            if not pending:
                check(
                    state == "aborted"
                    and receipts.pop("retry") == (delivered, "committed")
                    and end < delivered < item["snapshotTx"],
                    "retry",
                )
                committed.append(delivered)
    else:
        check(o["outbox"] is None, "unexpected-outbox")
    check(not receipts, "extra-attempt")
    return after, committed, pending


def witness_reconcile(scope, item):
    check(isinstance(item["refusals"], list), "malformed")
    ops = item["operations"]
    cases = CASES[scope["case"]]
    names = [f"o{i + 1}" for i in range(len(ops))]
    check(
        len(ops) <= len(cases)
        and names == [o["op"] for o in ops]
        and set(names) == set(item["effects"]) == {r["op"] for r in item["entries"]},
        "registration",
    )
    proofs = [o["continuation"][0] for o in ops if o["continuation"]]
    check(len(set(proofs)) == len(proofs), "reused-continuation")
    changes = item["changes"].copy()
    membership, session, reversal = True, None, None
    sessions = set()
    last = gen = started = 0
    pending = {}
    rows = []
    for o, expected in zip(ops, cases):
        op = o["op"]
        path, _status, _kinds = MAP[expected]
        admin = path in PRODUCERS[:2]
        before = membership if admin else session
        entries = [r for r in item["entries"] if r["op"] == op]
        effect = item["effects"][op]
        check(
            positive(o["generation"])
            and gen <= o["generation"] <= item["horizon"]
            and positive(o["started"])
            and started <= o["started"] <= item["observedMs"]
            and last < entries[0]["before"]["tx"],
            "order",
        )
        after, txs, waiting = outcome(
            o, entries, effect, expected, before, changes, item
        )
        gen, started, last = o["generation"], o["started"], effect["after"]["tx"]
        if admin:
            if before and not after:
                reversal = op
            if expected == "restored":
                check(reversal and effect["reverses"] == reversal, "absence-required")
                reversal = None
            membership = after
        else:
            if expected == "login":
                check(after not in sessions, "reused-session")
                sessions.add(after)
            session = after
        if waiting:
            pending[op] = item["observedMs"] - started
        rows.append((o, expected, admin, before, after, txs, waiting))
    check(
        not changes
        and canonical(item["state"])
        == canonical([membership, [session] if session else []]),
        "inventory",
    )
    check(canonical(pending) == canonical(item["pendingAgeMs"]), "age")
    return {o["op"]: o for o in ops}, rows, set(pending)


def reconcile(scope, item, events, witness_state=None):
    ops_by_name, rows, delayed = witness_reconcile(scope, item)
    if witness_state is not None:
        witness_state["ok"] = True
        witness_state["ops"] = ops_by_name
        witness_state["delayed"] = delayed
    names = list(ops_by_name)
    check(all(e["op"] in names for e in events), "unregistered-write")
    joins = {(r, stream, n): (op, t) for n, op, t, r, stream in item["joins"]}
    check(len(joins) == len(item["joins"]), "ambiguous-join")
    for e in events:
        check(
            joins.pop((item["realm"], e["stream"], e["native"]), None)
            == (e["op"], e["tx"]),
            "ambiguous-join",
        )
    contradiction = False
    for o, expected, admin, before, after, txs, waiting in rows:
        op = o["op"]
        _path, _status, kinds = MAP[expected]
        records = [e for e in events if e["op"] == op]
        stream = "admin" if admin else "user"
        orphan = [k for k, v in joins.items() if v[0] == op]
        for key in orphan:
            check(
                key[:2] == (item["realm"], stream) and joins.pop(key)[1] in txs,
                "orphan",
            )
        if waiting:
            check(not records and not orphan, "pending-write")
            continue
        mismatch = Counter(kinds) != Counter(e["kind"] for e in records) or bool(orphan)
        if mismatch:
            contradiction = True
            if witness_state is not None:
                witness_state["unresolved"].add(op)
        if Counter(kinds) != Counter(e["kind"] for e in records):
            continue
        check(sorted(txs) == sorted(e["tx"] for e in records), "retained-transaction")
        if o["outbox"]:
            _, delivered, _, native = o["outbox"]
            check(
                [e["native"] for e in records if e["tx"] == delivered] == [native],
                "delivery-identity",
            )
        for e in records:
            logout_error = expected == "logout-error"
            check(
                e["stream"] == stream
                and valid_digest(e["rowDigest"])
                and o["started"] <= e["time"] <= item["observedMs"]
                and (
                    e["actor"] is None
                    and e["client"] is None
                    and e["resource"] is False
                    if logout_error
                    else e["actor"] is e["client"] is e["resource"] is True
                )
                and (not admin or e["details"] is True)
                and e["error"]
                == {
                    "login-error": "invalid_user_credentials",
                    "logout-error": "invalid_request",
                }.get(expected)
                and e["session"]
                == (None if admin or logout_error else before or after),
                "projection",
            )
    check(not joins, "inventory")
    check(not contradiction, "coverage-failure")
    check(not item["refusals"], "invalid-continuation")
    check(not delayed, "pending-event")
    check(not item["blocked"], "pending-writer")


def witness_identity(item, op, delayed):
    """Keep the original delivery xid and witness facts during a gap."""
    name = op["op"]
    if delayed:
        # Only the blocked attempt's status, retry receipt and delivery marker
        # may change. The same worker must abort before the retry can commit.
        request = op["requests"]["removal"]
        attempts = [
            row[:2] if row[0] == "delivery" else row
            for row in request["attempts"]
            if row[0] != "retry"
        ]
        op = dict(
            op,
            outbox=[op["outbox"][0], *op["outbox"][2:]],
            requests={"removal": dict(request, attempts=attempts)},
        )
    return canonical(
        [
            op,
            [e for e in item["entries"] if e["op"] == name],
            item["effects"][name],
        ]
    )


def verify_pending(pending, item, ops, events):
    if not pending:
        return
    prior_refusals = pending.get("refusals", [])
    check(
        item["observedMs"] >= pending["observedMs"]
        and item["snapshotTx"] > pending["snapshotTx"]
        and item["horizon"] >= pending["horizon"]
        and (pending["blocked"] or not item["blocked"])
        and isinstance(item["refusals"], list)
        and item["refusals"][: len(prior_refusals)] == prior_refusals,
        "pending-drift",
    )
    for name, identity in pending["operations"].items():
        delayed = name in pending["delayed"]
        check(
            name in ops
            and name in item["effects"]
            and (
                not delayed
                or (ops[name]["outbox"] and "removal" in ops[name]["requests"])
            )
            and witness_identity(item, ops[name], delayed) == identity["witness"],
            "pending-drift",
        )
        if events is not None and identity["events"] is not None:
            check(
                canonical([e for e in events if e["op"] == name])
                == identity["events"],
                "pending-drift",
            )
        if delayed:
            delivered = ops[name]["outbox"][1]
            check(
                delivered is None or delivered > pending["snapshotTx"],
                "pending-drift",
            )


def record_pending(state, item, ops, delayed, horizon, events, unresolved):
    prior = state["pending"].get("operations", {})
    recorded = {}
    for name, op in ops.items():
        is_delayed = name in delayed
        if events is not None and not is_delayed and name not in unresolved:
            op_events = canonical([e for e in events if e["op"] == name])
        else:
            op_events = prior.get(name, {}).get("events")
        recorded[name] = {
            "witness": witness_identity(item, op, is_delayed),
            "events": op_events,
        }
    check(isinstance(item["refusals"], list), "pending-drift")
    state["pending"] = {
        "observedMs": item["observedMs"],
        "snapshotTx": item["snapshotTx"],
        "horizon": horizon,
        "blocked": bool(item["blocked"]),
        "delayed": sorted(delayed),
        "refusals": list(item["refusals"]),
        "operations": recorded,
    }


def decide(state, item):
    """Only a successful full read creates a baseline or advances both streams."""
    seals = state["seals"]
    previous = seals[-1][0] if seals else None
    scope = state["scope"]
    invalid = state["invalidated"]
    fresh = False
    events = None
    witness_state = {"ok": False, "ops": {}, "delayed": set(), "unresolved": set()}
    try:
        h = item["horizon"]
        check(item["seals"] == seals and item["invalidated"] == invalid, "history")
        check(
            type(h) is int
            and h >= 0
            and positive(item["snapshotTx"])
            and positive(item["observedMs"])
            and item["isolation"] == "repeatable read"
            and item["readonly"] == "on",
            "snapshot",
        )
        fresh = item["fresh"]
        check(type(fresh) is bool, "fresh")
        if fresh:
            new = item["scope"]
            check(
                invalid
                and scope["baseline"] in invalid
                and re.fullmatch("[a-f0-9]{32}", new["baseline"])
                and re.fullmatch("[a-f0-9]{24}", new["epoch"])
                and new["baseline"] not in invalid
                and new == dict(scope, baseline=new["baseline"], epoch=item["epoch"])
                and len(item["operations"]) == len(CASES[scope["case"]])
                and previous
                and h > previous,
                "new-baseline",
            )
            renewed = item.get("renewal")
            check(
                renewed
                and canonical(renewed["inventory"]) == new["inventory"]
                and validate_hooks(renewed["hooks"]) == new["hooks"],
                "fresh-inventory",
            )
            scope = new
        else:
            check(item.get("renewal") is None, "fresh-inventory")
            check(scope == item["scope"], "scope")
            check(scope["baseline"] not in invalid, "invalidated")
        check(
            scope["realm"] == item["realm"] and scope["epoch"] == item["epoch"],
            "epoch-reset",
        )
        check(positive(h), "snapshot")
        ranges_map = item["ranges"]
        range_error = None
        if not isinstance(ranges_map, dict) or set(ranges_map) != set(STREAMS):
            range_error = Refusal("incomplete-range")
        complete = {}
        suspect = {}
        if isinstance(ranges_map, dict):
            for stream in STREAMS:
                if stream not in ranges_map:
                    continue
                try:
                    complete[stream] = flatten_stream(item, stream)
                except Refusal as error:
                    if range_error is None:
                        range_error = error
                    if str(error) in ("unresolved-tie", "jpa-page-disagreement"):
                        extent = ranges_map[stream]
                        rows = [r for page in extent["pages"] for r in page]
                        suspect[stream] = [dict(r, stream=stream) for r in rows]
                except (
                    ValueError,
                    TypeError,
                    KeyError,
                    IndexError,
                    AttributeError,
                    OverflowError,
                ) as error:
                    if range_error is None:
                        range_error = error
        if range_error is not None:
            if previous and not fresh:
                stream_seals = state.get("streamSeals", [])
                if [g for g, _ in stream_seals] == [g for g, _ in seals]:
                    for g, per_stream in stream_seals:
                        if "witness" in per_stream:
                            check(
                                witness_seal(scope, item, g) == per_stream["witness"],
                                "continuity-loss",
                            )
                        for stream, rows in {**complete, **suspect}.items():
                            check(
                                stream_seal(scope, item, rows, stream, g)
                                == per_stream[stream],
                                "continuity-loss",
                            )
                elif suspect and (set(complete) | set(suspect)) == set(STREAMS):
                    observed = [
                        r
                        for s in STREAMS
                        for r in (complete[s] if s in complete else suspect[s])
                    ]
                    for g, d in seals:
                        check(seal(scope, item, observed, g)[0] == d, "continuity-loss")
            if not fresh and (
                h > previous if previous else h == 1 and not item["operations"]
            ):
                try:
                    ops_map = {o["op"]: o for o in item["operations"]}
                    if state["pending"]:
                        verify_pending(state["pending"], item, ops_map, None)
                    ops_by_name, _, delayed_set = witness_reconcile(scope, item)
                    if (
                        any(
                            o["generation"] > (previous or 0)
                            for o in item["operations"]
                        )
                        or delayed_set
                        or item["refusals"]
                        or state["pending"]
                    ):
                        record_pending(
                            state, item, ops_by_name, delayed_set, h, None, set()
                        )
                except Refusal as exc:
                    if str(exc) == "pending-drift":
                        raise
                except (
                    ValueError,
                    TypeError,
                    KeyError,
                    IndexError,
                    AttributeError,
                    OverflowError,
                ):
                    pass
            raise range_error
        events = [r for s in STREAMS for r in complete[s]]
        if not fresh:
            for g, d in seals:
                check(seal(scope, item, events, g)[0] == d, "continuity-loss")
            check(
                h > previous
                if previous
                else h == 1 and not events and not item["operations"],
                "baseline",
            )
        # A newer, internally consistent snapshot cannot silently discard or
        # re-enroll a known gap, even if the earlier cut was empty.
        ops = {o["op"]: o for o in item["operations"]}
        if state["pending"] and not fresh:
            verify_pending(state["pending"], item, ops, events)
        reconcile(scope, item, events, witness_state)
        value, ranges = seal(scope, item, events, h)
        per_stream = {
            **{s: stream_seal(scope, item, complete[s], s, h) for s in STREAMS},
            "witness": witness_seal(scope, item, h),
        }
        if fresh:
            state["archive"] = state.get("archive", []) + [[state["scope"], seals]]
            state.update(scope=scope, seals=[], streamSeals=[])
        state["seals"].append([h, value])
        state.setdefault("streamSeals", []).append([h, per_stream])
        state["pending"].clear()
        return {"status": "closed", "frontier": [h, h], "seal": value, "ranges": ranges}
    except (
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        AttributeError,
        OverflowError,
    ) as exc:
        reason = str(exc) if isinstance(exc, Refusal) else "malformed"
        if witness_state["ok"] and not fresh:
            if (
                any(o["generation"] > (previous or 0) for o in item["operations"])
                or witness_state["delayed"]
                or item["refusals"]
                or state["pending"]
            ):
                post_loop = reason in (
                    "pending-event",
                    "coverage-failure",
                    "invalid-continuation",
                    "pending-writer",
                )
                record_pending(
                    state,
                    item,
                    witness_state["ops"],
                    witness_state["delayed"],
                    h,
                    events if post_loop else None,
                    witness_state["unresolved"] if post_loop else set(),
                )
        if reason in ("epoch-reset", "continuity-loss") and scope == state["scope"]:
            state["invalidated"].append(scope["baseline"])
        return {"status": reason, "frontier": [previous, previous], "seal": None}


def schedule(case):
    rows = [("baseline", 1, "closed", 0)]
    if case in FAULTS:
        return rows + [
            ("sealed", 2, "closed", 2),
            ("breach", 3, "epoch-reset" if case == "reset" else "continuity-loss", 2),
            ("restored", 3, "invalidated", 2),
            ("fresh", 3, "closed", 2),
            ("resumed", 4, "closed", 2),
        ]
    if case == "invalid":
        return rows + [("refused", 3, "invalid-continuation", 1)]
    rows.append(("blocked", 2, "pending-event", 1))
    rows.extend(
        (label, 4, "pending-event", 2)
        for label in ("later", "aborted", "producer", "reader")
    )
    if case == "permanent":
        return rows + [("lost", 5, "pending-event", 2)]
    return rows + [
        ("retry", 4, "closed", 2),
        ("admin-only", 5, "closed", 5),
        ("paged", 6, "closed", 11),
        ("deferred", 7, "closed", 13),
        ("quiet", 8, "closed", 13),
        ("transactions", 9, "closed", 18),
        ("contradiction", 10, "coverage-failure", 19),
    ]


def verify_fault(case, cuts):
    original = cuts["sealed"]
    breach = cuts["breach"]
    for label in ("breach", "restored", "fresh", "resumed"):
        current = cuts[label]
        for field in (
            "operations",
            "changes",
            "state",
            "effects",
            "entries",
            "joins",
            "blocked",
            "pendingAgeMs",
            "refusals",
        ):
            check(
                canonical(current[field]) == canonical(original[field]),
                "fault-isolation",
            )
        if label != "breach":
            check(
                current["epoch"] == original["epoch"]
                and current["ranges"] == original["ranges"],
                "restoration",
            )
    check(
        cuts["restored"]["reader"] != breach["reader"]
        and cuts["fresh"]["decision"]["seal"] != original["decision"]["seal"],
        "reader-restart",
    )
    normal = flatten(original)
    if case == "reset":
        check(
            re.fullmatch("[a-f0-9]{24}", breach["epoch"])
            and breach["epoch"] != original["epoch"]
            and normal == flatten(breach),
            "reset",
        )
    else:
        check(breach["epoch"] == original["epoch"], "fault-isolation")
        actual = flatten(breach)
        check(
            [e for e in actual if e["op"] != "o1"]
            == [e for e in normal if e["op"] != "o1"],
            "fault-isolation",
        )
        delta = [e for e in actual if e["op"] == "o1"]
        (base,) = [e for e in normal if e["op"] == "o1"]
        if case == "changed":
            check(
                len(delta) == 1
                and valid_digest(delta[0]["rowDigest"])
                and delta[0]["rowDigest"] != base["rowDigest"]
                and delta
                == [dict(base, time=base["time"] + 1, rowDigest=delta[0]["rowDigest"])],
                "changed",
            )
        else:
            check(not delta, "deleted")


def verify_delivery(case, cuts):
    first = cuts["blocked"]
    check(first["blocked"] and not flatten(first), "blocked")
    check(first["producer"] == 1, "producer")
    for label in ("later", "aborted", "producer", "reader", "lost"):
        if label not in cuts:
            continue
        item = cuts[label]
        check(
            item["ranges"]["user"] == cuts["later"]["ranges"]["user"]
            and item["blocked"] == (first["blocked"] if label == "later" else [])
            and [e["kind"] for e in flatten(item)] == ["LOGIN"]
            and item["operations"][0]["outbox"] == first["operations"][0]["outbox"]
            and item["pendingAgeMs"]["o1"] >= first["pendingAgeMs"]["o1"],
            "late-login",
        )
        check(
            item["producer"] == (1 if label in ("later", "aborted") else 2)
            and (item["reader"] == first["reader"])
            == (label in ("later", "aborted", "producer")),
            "restart",
        )
    if case == "permanent":
        return
    retry = cuts["retry"]
    check(
        retry["producer"] == 2
        and retry["reader"] == cuts["reader"]["reader"]
        and retry["operations"][0]["outbox"][1] > cuts["reader"]["snapshotTx"]
        and retry["ranges"]["user"]
        == cuts["later"]["ranges"]["user"]
        == cuts["admin-only"]["ranges"]["user"],
        "retry-order",
    )
    paged = cuts["paged"]
    deferred = cuts["deferred"]
    tied = [e for e in flatten(paged) if e["op"] in [f"o{i}" for i in range(6, 12)]]
    check(len(tied) == 6 and len({e["time"] for e in tied}) == 1, "ties")
    for stream, boundary in (("admin", 2), ("user", 1)):
        extent = paged["ranges"][stream]
        pages = extent["pages"]
        check(
            pages[boundary - 1][-1]["time"] == pages[boundary][0]["time"]
            and extent["interleave"]
            == {
                "afterPage": boundary,
                "readerBefore": paged["snapshotTx"],
                "readerAfter": paged["snapshotTx"],
                "concurrentCount": extent["count"] + 1,
            }
            and deferred["ranges"][stream]["count"] == extent["count"] + 1
            and deferred["ranges"][stream] == cuts["quiet"]["ranges"][stream],
            "interleave",
        )
    missing = cuts["contradiction"]
    check(
        not any(e["op"] == "o19" for e in flatten(missing))
        and [j[1] for j in missing["joins"]].count("o19") == 1,
        "contradiction",
    )


def verify_run(case, run):
    cuts = run["cuts"]
    scope = cuts[0]["scope"]
    inv = run["inventory"]
    check(
        scope["realm"] == inv["realm"]
        and re.fullmatch("hx419-offline-[0-9a-f]{20}", scope["realm"])
        and scope["case"] == case
        and scope["inventory"] == canonical(inv)
        and scope["hooks"] == validate_hooks(run["hooks"])
        and re.fullmatch("[a-f0-9]{32}", scope["baseline"])
        and re.fullmatch("[a-f0-9]{24}", scope["epoch"]),
        "scope",
    )
    state = initial(scope)
    last = None
    boot = 1
    reader = cuts[0]["reader"]
    results = []
    for item, (label, h, status, count) in zip(cuts, schedule(case), strict=True):
        check(
            (item["label"], item["horizon"], len(item["operations"]))
            == (label, h, count)
            and item["fresh"] is (label == "fresh")
            and positive(item["reader"])
            and positive(item["producer"]),
            "schedule",
        )
        if label == "producer":
            boot += 1
        if label in ("reader", "restored"):
            check(item["reader"] != reader, "reader-restart")
            reader = item["reader"]
        check(item["producer"] == boot and item["reader"] == reader, "restart")
        if last:
            check(
                last["snapshotTx"] < item["snapshotTx"]
                and last["observedMs"] <= item["observedMs"],
                "clock",
            )
            previous = len(last["operations"])
            for index, o in enumerate(item["operations"]):
                if index >= previous:
                    check(
                        o["generation"] == last["horizon"] + 1
                        and last["snapshotTx"] < o["tx"]
                        and o["started"] >= last["observedMs"]
                        and all(
                            last["snapshotTx"] < e["before"]["tx"]
                            for e in item["entries"]
                            if e["op"] == o["op"]
                        ),
                        "enrollment",
                    )
                else:
                    old = last["operations"][index]
                    check(
                        all(
                            o[k] == old[k]
                            for k in (
                                "op",
                                "path",
                                "started",
                                "tx",
                                "generation",
                                "continuation",
                            )
                        )
                        and last["effects"][o["op"]] == item["effects"][o["op"]],
                        "operation-drift",
                    )
                    if index == 0 and case in ("permanent", "recovery"):
                        req = o["requests"]["removal"]
                        prior = old["requests"]["removal"]
                        check(
                            all(
                                req[k] == prior[k]
                                for k in ("entered", "current", "binding", "released")
                            )
                            and all(
                                any(
                                    a[:2] == b[:2]
                                    and (a[2] == b[2] or a[2] == "in progress")
                                    for b in req["attempts"]
                                )
                                for a in prior["attempts"]
                            )
                            and o["outbox"][0] == old["outbox"][0]
                            and o["outbox"][2:] == old["outbox"][2:],
                            "attempt-drift",
                        )
                    else:
                        check(o == old, "operation-drift")
            check(
                item["entries"][: len(last["entries"])] == last["entries"]
                and item["changes"][: len(last["changes"])] == last["changes"],
                "witness-drift",
            )
        result = decide(state, item)
        check(
            result["status"] == status
            and canonical(result) == canonical(item["decision"]),
            "decision",
        )
        last = item
        results.append(result)
    index = {c["label"]: c for c in cuts}
    if case == "invalid":
        check(run["permitReuse"] == [], "permit-reuse")
    else:
        reuses = run["permitReuse"]
        expected_methods = ["DELETE", "PUT"] if case == "recovery" else ["DELETE"]
        check([r[0] for r in reuses] == expected_methods, "permit-reuse")
        last_reuse_after = 0
        for method, http, before, after in reuses:
            check(
                http == 403
                and positive(before["tx"])
                and positive(after["tx"])
                and last_reuse_after < before["tx"] < after["tx"] < cuts[-1]["snapshotTx"]
                and before["state"] is after["state"] is (method == "PUT"),
                "permit-reuse",
            )
            if method == "DELETE":
                if case in FAULTS:
                    o1_after = index["sealed"]["effects"]["o1"]["after"]["tx"]
                    o2_before = next(
                        e["before"]["tx"]
                        for e in index["sealed"]["entries"]
                        if e["op"] == "o2"
                    )
                    check(o1_after < before["tx"] and after["tx"] < o2_before, "permit-reuse")
                else:
                    check(
                        index["aborted"]["snapshotTx"] < before["tx"]
                        and after["tx"] < index["producer"]["snapshotTx"],
                        "permit-reuse",
                    )
            else:
                o4_after = index["admin-only"]["effects"]["o4"]["after"]["tx"]
                o5_before = next(
                    e["before"]["tx"]
                    for e in index["admin-only"]["entries"]
                    if e["op"] == "o5"
                )
                check(o4_after < before["tx"] and after["tx"] < o5_before, "permit-reuse")
            last_reuse_after = after["tx"]
    if case in FAULTS:
        verify_fault(case, index)
    else:
        login = cuts[-1]["operations"][0 if case == "invalid" else 1]
        check(
            login["requests"]["login-post"]["current"] == login["generation"] + 1,
            "rotation",
        )
        if case == "invalid":
            final = cuts[-1]
            denials = run["denials"]
            check(
                [d[0] for d in denials]
                == ["missing", "substitute", "ambiguous", "reuse"],
                "denials",
            )
            last_after = 0
            last_tx = 0
            for (name, http, before, after), tx in zip(
                denials, final["refusals"], strict=True
            ):
                check(
                    http == 403
                    and positive(before["tx"])
                    and positive(tx)
                    and positive(after["tx"])
                    and last_after < before["tx"] < tx < after["tx"] < final["snapshotTx"]
                    and last_tx < tx
                    and before["state"]
                    == after["state"]
                    == (
                        final["effects"]["o1"]["after"]["state"]
                        if name == "reuse"
                        else None
                    )
                    and (
                        final["effects"]["o1"]["after"]["tx"] < before["tx"]
                        if name == "reuse"
                        else login["continuation"][3] < before["tx"]
                        and after["tx"] < login["continuation"][4]
                    ),
                    "denial-proof",
                )
                last_after = after["tx"]
                last_tx = tx
        else:
            verify_delivery(case, index)
    return results


def replay(packet):
    try:
        check(
            packet["schema"] == SCHEMA
            and packet["cases"] == CASES
            and canonical(packet["outcomes"]) == canonical(MAP)
            and set(packet["runs"]) == set(CASES),
            "declarations",
        )
        runs = packet["runs"]
        baselines = [
            item["scope"]["baseline"]
            for run in runs.values()
            for item in run["cuts"]
            if item["label"] == "baseline" or item["fresh"]
        ]
        check(len(set(baselines)) == len(baselines), "reuse")
        for field in ("realm", "epoch"):
            check(
                len({run["cuts"][0]["scope"][field] for run in runs.values()})
                == len(runs),
                "reuse",
            )
        return {case: verify_run(case, runs[case]) for case in CASES}
    except (KeyError, IndexError, TypeError, AttributeError, OverflowError) as exc:
        raise ValueError("malformed") from exc


def verify(path, expected):
    raw = path.read_bytes()
    check(digest(raw) == expected, "evidence-digest")
    return replay(parse(raw))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(allow_abbrev=False)
    cli.add_argument("ledger", type=Path)
    cli.add_argument("--expected-digest", required=True)
    args = cli.parse_args()
    for case, results in verify(args.ledger, args.expected_digest).items():
        for result in results:
            print(case, result["status"], result["frontier"])
