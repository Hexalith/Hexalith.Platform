"""Exercise the decision model and independently pinned disposable captures."""

import copy
import json
import os
import re
import signal
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from replay import load
from v3 import check_schema, fixture, handoff, reader, replay


def ranges(events, label, tx):
    result = {}
    for stream in replay.STREAMS:
        rows = sorted(
            (dict(e) for e in events if e["stream"] == stream),
            key=lambda e: (e["time"], e["native"]),
        )
        for row in rows:
            del row["stream"]
        pages = [rows[i : i + 2] for i in range(0, len(rows), 2)] + [[]]
        result[stream] = {
            "count": len(rows),
            "pages": pages,
            "jpaPagesMatched": len(pages),
            "jpaKeys": [[[e["time"], e["native"]] for e in p] for p in pages],
            "interleave": {
                "afterPage": 2 if stream == "admin" else 1,
                "readerBefore": tx,
                "readerAfter": tx,
                "concurrentCount": len(rows) + 1,
            }
            if label == "paged"
            else None,
        }
    return result


def model_run(case, seed):
    """Supply deterministic input facts, never write model data as review evidence."""
    realm = f"hx419-offline-{seed:020x}"
    inv = {"realm": realm}
    hooks = load(fixture.old.ROOT / "evidence/report.json")["hooks"]
    scope = {
        "realm": realm,
        "epoch": f"{seed:024x}",
        "case": case,
        "baseline": f"{seed:032x}",
        "inventory": replay.canonical(inv),
        "hooks": replay.validate_hooks(hooks),
    }
    state = replay.initial(scope)
    operations = []
    entries = []
    effects = {}
    changes = []
    joins = []
    events = []
    cuts = []
    denials = []
    permit_reuses = []
    member = True
    reversal = session = None
    tick = seed * 100000
    generation = 1
    reader_id = producer_id = 1
    for label, h, _, count in replay.schedule(case):
        if label in ("reader", "restored"):
            reader_id += 1
        if label == "producer":
            producer_id += 1
        while len(operations) < count:
            number = len(operations) + 1
            name = f"o{number}"
            expected = replay.CASES[case][number - 1]
            path, status, kinds = replay.MAP[expected]
            admin = path in replay.PRODUCERS[:2]
            before = member if admin else session
            tick += 100
            op = {
                "op": name,
                "path": path,
                "generation": generation,
                "started": tick,
                "tx": tick + 1,
                "requests": {},
                "continuation": None,
                "outbox": None,
            }
            operations.append(op)
            dual = not admin and expected != "logout-error"
            proof = f"{tick:064x}" if dual else None
            for i, route in enumerate([path, path + "-post"] if dual else [path]):
                base = tick + i * 20
                current = generation + int(i and number <= 2)
                entries.append(
                    {
                        "op": name,
                        "path": route,
                        "before": {"state": before, "tx": base},
                        "entered": base + 1,
                        "paused": {"state": before, "tx": base + 2},
                        "generation": generation,
                        "current": current,
                        "started": tick,
                    }
                )
                tx = base + 3
                verdict = (
                    "aborted"
                    if expected in ("rollback", "login-rollback", "admin-error")
                    else "committed"
                )
                attempts = [["request", tx, verdict if i or not dual else "committed"]]
                op["requests"][route] = {
                    "entered": base + 1,
                    "released": True,
                    "current": current,
                    "binding": proof,
                    "attempts": attempts,
                }
            if dual:
                op["continuation"] = [proof, generation, tick, tick + 3, tick + 21]
            if expected in ("removed", "secondary", "interrupted"):
                member = False
                reversal = name
            if expected == "restored":
                member = True
            if expected == "login":
                session = f"{tick + 4:064x}"
            if expected == "logout":
                session = None
            after = member if admin else session
            effects[name] = {
                "after": {"tx": tick + 50, "state": after},
                "status": status,
            }
            if expected == "restored":
                effects[name]["reverses"] = reversal
            if case in replay.FAULTS and number == 1:
                permit_reuses.append(
                    [
                        "DELETE",
                        403,
                        {"tx": tick + 51, "state": False},
                        {"tx": tick + 52, "state": False},
                    ]
                )
            if case == "recovery" and number == 4:
                permit_reuses.append(
                    [
                        "PUT",
                        403,
                        {"tx": tick + 51, "state": True},
                        {"tx": tick + 52, "state": True},
                    ]
                )
            if before != after:
                changes.append(
                    {
                        "tx": tx if admin else tx + 1,
                        "verb": "INSERT" if after else "DELETE",
                        "subject": "subject",
                        "category": "membership" if admin else "session",
                        "target": "ordinary" if admin else before or after,
                    }
                )
            if expected in ("interrupted", "secondary"):
                op["outbox"] = [
                    tx,
                    None if expected == "interrupted" else tx + 1,
                    f"{tick:064x}",
                    "1" * 129 if expected == "interrupted" else f"{tick + 1:0129x}",
                ]
                attempts.append(
                    [
                        "delivery",
                        tx + 1,
                        "in progress" if expected == "interrupted" else "committed",
                    ]
                )
            if expected in ("rollback", "login-rollback"):
                attempts.append(["event", tx, verdict])
            for i, kind in enumerate(kinds):
                if expected == "interrupted":
                    continue
                logout_error = expected == "logout-error"
                xid = tx + i + int(expected in ("login-error", "logout-error"))
                if not i:
                    attempts.append(["event", xid, verdict])
                stream = "admin" if admin else "user"
                native = f"{tick + i:0129x}"
                events.append(
                    {
                        "kind": kind,
                        "op": name,
                        "tx": xid,
                        "native": native,
                        "stream": stream,
                        "time": tick + 10,
                        "rowDigest": replay.canonical([realm, native]),
                        "actor": None if logout_error else True,
                        "client": None if logout_error else True,
                        "resource": not logout_error,
                        "details": True,
                        "session": None if admin else before or after,
                        "error": {
                            "login-error": "invalid_user_credentials",
                            "logout-error": "invalid_request",
                        }.get(expected),
                    }
                )
                joins.append([native, name, xid, realm, stream])
            tick += 60
        if label == "refused":
            for reason, t in zip(
                ("missing", "substitute", "ambiguous", "reuse"),
                (tick - 54, tick - 51, tick - 48, tick - 2),
            ):
                value = session if reason == "reuse" else None
                denials.append(
                    [
                        reason,
                        403,
                        {"tx": t - 1, "state": value},
                        {"tx": t + 1, "state": value},
                    ]
                )
        if label == "aborted":
            operations[0]["requests"]["removal"]["attempts"][1][2] = "aborted"
        if label == "producer":
            permit_reuses.append(
                [
                    "DELETE",
                    403,
                    {"tx": tick + 1, "state": False},
                    {"tx": tick + 2, "state": False},
                ]
            )
        if label == "retry":
            tick += 1
            first = operations[0]
            first["requests"]["removal"]["attempts"].append(
                ["retry", tick, "committed"]
            )
            first["outbox"][1] = tick
            events.append(
                dict(
                    events[0],
                    op="o1",
                    native="1" * 129,
                    kind=replay.DELETE,
                    session=None,
                    stream="admin",
                    tx=tick,
                    time=first["started"] + 1,
                    rowDigest=replay.canonical(realm),
                )
            )
            joins.append(["1" * 129, "o1", tick, realm, "admin"])
        if label == "paged":
            for event in events:
                if int(event["op"][1:]) >= 6:
                    event["time"] = tick
        if label == "fresh":
            scope = dict(scope, baseline=f"{seed + 500:032x}")
        tick += 10
        generation = h + 1
        rows = copy.deepcopy(events)
        epoch = scope["epoch"]
        if label == "contradiction":
            rows.pop()
        if label == "breach":
            if case == "reset":
                epoch = "f" * 24
            if case == "deleted":
                rows.pop(0)
            if case == "changed":
                rows[0]["time"] += 1
                rows[0]["rowDigest"] = replay.canonical(0)
        item = copy.deepcopy(
            {
                "scope": scope,
                "realm": realm,
                "epoch": epoch,
                "horizon": h,
                "snapshotTx": tick,
                "observedMs": tick,
                "operations": operations,
                "entries": entries,
                "effects": effects,
                "changes": changes,
                "joins": sorted(joins),
                "state": [member, [session] if session else []],
                "isolation": "repeatable read",
                "readonly": "on",
                "blocked": [operations[0]["tx"] + 3]
                if label in ("blocked", "later")
                else [],
                "pendingAgeMs": {
                    o["op"]: tick - o["started"]
                    for o in operations
                    if o["outbox"] and o["outbox"][1] is None
                },
                "refusals": [r[2]["tx"] + 1 for r in denials],
                "ranges": ranges(rows, label, tick),
                "label": label,
                "reader": reader_id,
                "producer": producer_id,
                "seals": state["seals"],
                "invalidated": state["invalidated"],
                "fresh": label == "fresh",
                "renewal": {"inventory": inv, "hooks": hooks}
                if label == "fresh"
                else None,
            }
        )
        item["decision"] = replay.decide(state, item)
        cuts.append(item)
    return {
        "inventory": inv,
        "hooks": hooks,
        "cuts": cuts,
        "denials": denials,
        "permitReuse": permit_reuses,
    }


def model(seed):
    return {
        "schema": replay.SCHEMA,
        "runs": {
            case: model_run(case, seed + i) for i, case in enumerate(replay.CASES)
        },
        "cases": replay.CASES,
        "outcomes": replay.MAP,
    }


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packets = [model(1), model(20)]
        cls.cuts = {i["label"]: i for i in cls.packets[0]["runs"]["recovery"]["cuts"]}

    def test_decisions(self):
        for packet in self.packets:
            for case, run in packet["runs"].items():
                for item, expected in zip(
                    run["cuts"], replay.schedule(case), strict=True
                ):
                    self.assertEqual(
                        item["decision"]["status"], expected[2], (case, item["label"])
                    )
        handoff.compare(*self.packets)
        with self.assertRaises(ValueError):
            handoff.compare(self.packets[0], self.packets[0])

    def test_only_the_delivered_retry_advances_both_streams(self):
        for packet in self.packets:
            for case in ("permanent", "recovery"):
                cuts = {c["label"]: c for c in packet["runs"][case]["cuts"]}
                pending = ["blocked", "later", "aborted", "producer", "reader"]
                if case == "permanent":
                    pending.append("lost")
                start = cuts["blocked"]["operations"][0]["started"]
                for label in pending:
                    cut = cuts[label]
                    self.assertEqual(cut["decision"], {
                        "status": "pending-event", "frontier": [1, 1], "seal": None,
                    })
                    self.assertEqual(cut["pendingAgeMs"], {"o1": cut["observedMs"] - start})
                    self.assertEqual(cut["ranges"]["admin"]["count"], 0)
                    self.assertEqual(cut["ranges"]["user"]["count"], int(label != "blocked"))
                if case == "recovery":
                    retry = cuts["retry"]["decision"]
                    self.assertEqual(retry["frontier"], [4, 4])
                    self.assertTrue(replay.valid_digest(retry["seal"]))
                    for stream in replay.STREAMS:
                        self.assertEqual(retry["ranges"][stream]["count"], 1)

    def test_refuse_foreign_before_contact(self):
        d = object.__new__(fixture.Driver)
        d.oidc = "http://127.0.0.1:8000/realms/fake/protocol/openid-connect/"
        d.member = "http://127.0.0.1:8000/admin/realms/fake/ordinary"
        d.pool = Mock()
        d.browser = Mock()
        d.observe = Mock()
        d.witnessed = None
        with (
            patch("socket.socket.connect") as connect,
            patch.object(fixture, "docker") as docker,
        ):
            for origin in (
                "http://example.invalid",
                "https://127.0.0.1:8000",
                "http://127.0.0.1:7777",
            ):
                with self.assertRaisesRegex(ValueError, "foreign-target"):
                    d.submit(
                        "o1",
                        "login",
                        "GET",
                        origin + "/realms/fake/protocol/openid-connect/auth",
                    )
                with self.assertRaisesRegex(ValueError, "foreign-target"):
                    d.refuse(
                        origin + "/realms/fake/login-actions/authenticate", {}, "reuse"
                    )
            with self.assertRaisesRegex(ValueError, "foreign-target"):
                d.submit(
                    "o1",
                    "login",
                    "GET",
                    "http://127.0.0.1:8000/realms/other/protocol/openid-connect/auth",
                )
            with self.assertRaisesRegex(ValueError, "foreign-target"):
                d.refuse(
                    "http://127.0.0.1:8000/realms/other/login-actions/authenticate",
                    {},
                    "reuse",
                )
            with self.assertRaisesRegex(ValueError, "foreign-target"):
                d.submit(
                    "o1",
                    "removal",
                    "DELETE",
                    "http://127.0.0.1:8000/admin/realms/other/ordinary",
                )
            with self.assertRaisesRegex(ValueError, "absence-required"):
                d.submit("o2", "witnessed-re-add", "PUT", d.member)
            with (
                patch.dict(os.environ, {"KC_DB_URL": "foreign"}),
                self.assertRaises(ValueError),
                fixture.components(),
            ):
                self.fail()
            with (
                patch.object(
                    fixture.subprocess, "check_output", return_value="javac 25"
                ),
                self.assertRaisesRegex(ValueError, "compiler"),
                fixture.components(),
            ):
                self.fail()
            connect.assert_not_called()
            docker.assert_not_called()
            d.pool.submit.assert_not_called()
            d.browser.post.assert_not_called()
            d.observe.assert_not_called()

    def test_restarts_have_separate_receipts_and_no_unrecorded_boot(self):
        for case, label, key in (
            ("recovery", "producer", "reader"),
            ("permanent", "reader", "producer"),
            ("deleted", "resumed", "reader"),
            ("invalid", "refused", "producer"),
        ):
            run = copy.deepcopy(self.packets[0]["runs"][case])
            next(c for c in run["cuts"] if c["label"] == label)[key] += 1
            with self.assertRaisesRegex(ValueError, "restart"):
                replay.verify_run(case, run)

    def test_ledger_integrity(self):
        self.perturb(self.packets)

    def perturb(self, packets):
        for i, packet in enumerate(packets):
            other = packets[1 - i]
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "ledger"
                raw = json.dumps(packet).encode()
                path.write_bytes(raw)
                pin = replay.digest(raw)
                replay.verify(path, pin)
                for action in ("remove", "alter", "exchange"):
                    broken = copy.deepcopy(packet)
                    cut = broken["runs"]["recovery"]["cuts"][2]
                    if action == "remove":
                        cut["operations"].pop()
                    elif action == "alter":
                        cut["operations"][1]["started"] += 1
                    else:
                        cut["operations"][1] = other["runs"]["recovery"]["cuts"][2][
                            "operations"
                        ][1]
                    path.write_text(json.dumps(broken))
                    with self.assertRaisesRegex(ValueError, "evidence-digest"):
                        replay.verify(path, pin)
                    with self.assertRaises(ValueError):
                        replay.verify(path, replay.digest(path.read_bytes()))
                path.unlink()
                with self.assertRaises(OSError):
                    replay.verify(path, pin)

    def test_preflight(self):
        draft = handoff.preflight.load_json_file(
            handoff.EXPORTER / "preflight/attempt-manifest.draft.json"
        )
        handoff.withheld(
            handoff.preflight.verify_manifest(draft, repo_root=handoff.REPO), 10
        )
        self.assertEqual(set(handoff.CLAIMS), set(handoff.previous.CLAIMS))

    def test_handoff_overlay_is_withheld(self):
        # Exercise the actual preflight pin rehash in private scratch. No
        # simulated report or row is ever written to the evidence directory.
        original = load(fixture.old.ROOT / "evidence/report.json")["inventory"]
        packet = copy.deepcopy(self.packets[0])
        run = packet["runs"]["recovery"]
        run["inventory"] = dict(original, realm=run["inventory"]["realm"])
        rows = handoff.bindings(packet)
        self.assertEqual(rows["4"]["producerPaths"], rows["5"]["producerPaths"])
        self.assertEqual(
            rows["5"]["cursors"], self.cuts["transactions"]["decision"]["ranges"]
        )
        draft = load(handoff.EXPORTER / "preflight/attempt-manifest.draft.json")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in draft["pinnedInputs"]:
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(handoff.REPO / name, root / name)

            def local(path):
                return root / path.relative_to(handoff.REPO)

            binaries = {name: local(p) for name, p in handoff.BINARIES.items()}
            local(handoff.REPORT).parent.mkdir(parents=True)
            for path in binaries.values():
                shutil.copyfile(fixture.old.ROOT / "evidence" / path.name, path)
            captures = []
            for path, model_packet in zip(
                (handoff.LEDGER, handoff.SECOND), self.packets
            ):
                raw = handoff.render(model_packet)
                local(path).write_bytes(raw)
                captures.append({"digest": replay.digest(raw)})
            report = {"captures": captures, "rows": rows, "cases": handoff.CLAIMS}
            local(handoff.REPORT).write_bytes(handoff.render(report))
            with patch.multiple(
                handoff,
                REPO=root,
                REPORT=local(handoff.REPORT),
                LEDGER=local(handoff.LEDGER),
                SECOND=local(handoff.SECOND),
                BINARIES=binaries,
            ):
                index = handoff.handoff(packet, report)
                self.assertEqual(index["status"], "WITHHELD_INCOMPLETE_EVIDENCE")
                self.assertEqual(set(index["missingProof"]), handoff.OPEN)
                handoff.SECOND.write_bytes(b"altered")
                with self.assertRaises(handoff.preflight.PreflightRefusal):
                    handoff.handoff(packet, report)

    def decide(self, item, expected):
        state = replay.initial(item["scope"])
        state["seals"] = copy.deepcopy(item["seals"])
        before = state["seals"][-1][0] if state["seals"] else None
        result = replay.decide(state, item)
        self.assertEqual(result["status"], expected)
        self.assertIsNone(result["seal"])
        self.assertEqual(result["frontier"], [before, before])

    def test_continuation_absent_mismatched_and_reused(self):
        for key, new in [
            ("binding", None),
            ("binding", "0" * 64),
            ("entered", 1),
            ("current", 0),
            ("released", False),
        ]:
            item = copy.deepcopy(self.cuts["retry"])
            item["operations"][1]["requests"]["login-post"][key] = new
            self.assertNotEqual(
                replay.decide(
                    dict(replay.initial(item["scope"]), seals=item["seals"].copy()),
                    item,
                )["status"],
                "closed",
            )
        for field in range(5):
            item = copy.deepcopy(self.cuts["retry"])
            item["operations"][1]["continuation"][field] = None
            self.decide(item, "continuation")
        item = copy.deepcopy(self.cuts["retry"])
        item["entries"].append(item["entries"][-1])
        self.decide(item, "continuation")

    def test_consumed_browser_proof_cannot_identify_another_login(self):
        item = copy.deepcopy(self.cuts["paged"])
        proof = item["operations"][1]["continuation"][0]
        later = item["operations"][10]
        later["continuation"][0] = proof
        for request in later["requests"].values():
            request["binding"] = proof
        self.decide(item, "reused-continuation")

    def test_ranges_and_ties(self):
        for stream in replay.STREAMS:
            for label in ("baseline", "retry", "quiet"):
                item = copy.deepcopy(self.cuts[label])
                item["ranges"][stream]["pages"].pop()
                self.decide(item, "incomplete-range")
            item = copy.deepcopy(self.cuts["paged"])
            row = item["ranges"][stream]["pages"][-2]
            row[-1] = item["ranges"][stream]["pages"][-3][-1]
            self.decide(item, "unresolved-tie")
            packet = copy.deepcopy(self.packets[0])
            next(
                c for c in packet["runs"]["recovery"]["cuts"] if c["label"] == "paged"
            )["ranges"][stream]["interleave"]["concurrentCount"] -= 1
            with self.assertRaisesRegex(ValueError, "interleave"):
                replay.replay(packet)

    def test_pending_survives_reader_restart_until_original_delivery(self):
        state = replay.initial(self.cuts["baseline"]["scope"])
        for label in ("baseline", "blocked", "later", "aborted", "producer", "reader"):
            item = self.cuts[label]
            self.assertEqual(replay.decide(state, item), item["decision"])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reader.json"
            reader.persist(path, state)
            state = load(path)
        # A complete-looking empty cut could pass all local checks in isolation.
        empty = dict(
            self.cuts["baseline"],
            horizon=4,
            seals=state["seals"],
            observedMs=self.cuts["retry"]["observedMs"],
        )
        changed = copy.deepcopy(self.cuts["retry"])
        changed["operations"][0]["started"] -= 1
        changed["entries"][0]["started"] -= 1
        swapped = copy.deepcopy(self.cuts["retry"])
        swapped["operations"][0]["outbox"][2] = "f" * 64
        clock = dict(
            self.cuts["retry"], observedMs=self.cuts["reader"]["observedMs"] - 1
        )
        for observation in (empty, changed, swapped, clock):
            decision = replay.decide(state, observation)
            self.assertEqual(decision["status"], "pending-drift")
            self.assertEqual(decision["frontier"], [1, 1])
            self.assertIsNone(decision["seal"])
        retry = self.cuts["retry"]
        self.assertEqual(replay.decide(state, retry), retry["decision"])
        self.assertEqual(state["pending"], {})

    def test_retry_cannot_replace_the_aborted_worker_or_erase_the_newer_login(self):
        state = replay.initial(self.cuts["baseline"]["scope"])
        for label in ("baseline", "blocked", "later", "aborted", "producer", "reader"):
            replay.decide(state, self.cuts[label])
        replaced = copy.deepcopy(self.cuts["retry"])
        replaced["operations"][0]["requests"]["removal"]["attempts"][1][1] += 1
        lost = copy.deepcopy(self.cuts["retry"])
        lost["operations"].pop()
        del lost["effects"]["o2"]
        lost["entries"] = lost["entries"][:1]
        lost["changes"].pop()
        lost["state"][1].clear()
        lost["joins"] = [j for j in lost["joins"] if j[1] == "o1"]
        lost["ranges"]["user"] = ranges([], "retry", 0)["user"]
        for item in (replaced, lost):
            # Each standalone cut is internally consistent. Only the prior
            # observations reveal the change.
            clean = dict(replay.initial(item["scope"]), seals=item["seals"].copy())
            self.assertEqual(replay.decide(clean, item)["status"], "closed")
            self.assertEqual(replay.decide(state, item)["status"], "pending-drift")
        self.assertEqual(replay.decide(state, self.cuts["retry"])["status"], "closed")

    def test_receipt_and_audit(self):
        for label, number in (("retry", 1), ("transactions", 17)):
            item = copy.deepcopy(self.cuts[label])
            item["operations"][number - 1]["outbox"][3] = "0" * 129
            self.decide(item, "delivery-identity")
        item = copy.deepcopy(self.cuts["reader"])
        item["pendingAgeMs"]["o1"] = 0
        self.decide(item, "age")
        item = copy.deepcopy(self.cuts["retry"])
        item["operations"][0]["requests"]["removal"]["attempts"][1][2] = "committed"
        self.decide(item, "interruption")
        item = copy.deepcopy(self.cuts["retry"])
        item["changes"][-1]["tx"] -= 1
        self.decide(item, "audited-effect")
        item = copy.deepcopy(self.cuts["admin-only"])
        item["effects"]["o4"]["reverses"] = "o3"
        self.decide(item, "absence-required")
        for number, path in [
            (14, "login-post"),
            (15, "removal"),
            (16, "logout"),
            (17, "removal"),
        ]:
            item = copy.deepcopy(self.cuts["transactions"])
            item["operations"][number - 1]["requests"][path]["attempts"].clear()
            self.decide(item, "attempt")
        for label, number, path in (
            ("paged", 10, "login-post"),
            ("transactions", 16, "logout"),
        ):
            item = copy.deepcopy(self.cuts[label])
            op = item["operations"][number - 1]
            attempts = op["requests"][path]["attempts"]
            req_tx = next(t for p, t, _ in attempts if p == "request")
            for attempt in attempts:
                if attempt[0] == "event":
                    attempt[1] = req_tx
            for join in item["joins"]:
                if join[1] == op["op"]:
                    join[2] = req_tx
            rows = replay.flatten(item)
            for row in rows:
                if row["op"] == op["op"]:
                    row["tx"] = req_tx
            item["ranges"] = ranges(rows, label, item["snapshotTx"])
            self.decide(item, "event-transaction")

    def test_logout_refresh_follows_issuing_transaction(self):
        item = copy.deepcopy(self.cuts["paged"])
        logout = item["operations"][8]
        logout["continuation"][3] += 1
        issued = logout["continuation"][3]
        logout["requests"]["logout"]["attempts"][0][1] = issued
        changes = item["changes"]
        index = next(i for i, c in enumerate(changes) if c["tx"] > issued)
        refresh = dict(changes[index], verb="REFRESH", tx=issued + 1)
        changes.insert(index, refresh)
        state = replay.initial(item["scope"])
        state["seals"] = item["seals"].copy()
        self.assertEqual(replay.decide(state, item)["status"], "closed")
        for tx in (issued - 1, issued, issued + 2):
            refresh["tx"] = tx
            self.decide(item, "refresh")

    def test_closed_contradictions(self):
        for label, op in [
            ("retry", "o1"),
            ("retry", "o2"),
            ("paged", "o10"),
            ("transactions", "o16"),
            ("transactions", "o17"),
        ]:
            item = copy.deepcopy(self.cuts[label])
            rows = replay.flatten(item)
            rows.remove(next(r for r in rows if r["op"] == op))
            item["ranges"] = ranges(rows, label, item["snapshotTx"])
            self.decide(item, "coverage-failure")
        item = copy.deepcopy(self.cuts["admin-only"])
        rows = replay.flatten(item)
        row = dict(rows[0], op="o3", native="a" * 129)
        item["joins"].append(
            [row["native"], "o3", row["tx"], item["realm"], row["stream"]]
        )
        item["ranges"] = ranges(rows + [row], "admin-only", item["snapshotTx"])
        self.decide(item, "coverage-failure")
        attempts = item["operations"][2]["requests"]["removal"]["attempts"]
        tx = attempts[0][1]
        attempts.append(["event", tx, "committed"])
        row.update(tx=tx, time=item["operations"][2]["started"])
        item["joins"][-1][2] = tx
        item["ranges"] = ranges(rows + [row], "admin-only", item["snapshotTx"])
        self.decide(item, "coverage-failure")
        # Wrong event type at unchanged multiplicity still fails coverage.
        wrong_kind = copy.deepcopy(self.cuts["retry"])
        rows = replay.flatten(wrong_kind)
        for row in rows:
            if row["op"] == "o1":
                row["kind"] = "GROUP_MEMBERSHIP_CREATE"
        wrong_kind["ranges"] = ranges(rows, "retry", wrong_kind["snapshotTx"])
        self.decide(wrong_kind, "coverage-failure")
        # Missing mandatory callback (no event receipt and no join) is a coverage failure.
        no_callback = copy.deepcopy(self.cuts["contradiction"])
        no_callback["operations"][18]["requests"]["removal"]["attempts"] = [
            row
            for row in no_callback["operations"][18]["requests"]["removal"]["attempts"]
            if row[0] != "event"
        ]
        no_callback["joins"] = [j for j in no_callback["joins"] if j[1] != "o19"]
        self.decide(no_callback, "coverage-failure")

    def test_pending_persists_through_range_errors_and_contradiction_restarts(self):
        # Missing user terminal page on the first blocked read still persists o1.
        state = replay.initial(self.cuts["baseline"]["scope"])
        self.assertEqual(replay.decide(state, self.cuts["baseline"])["status"], "closed")
        incomplete = copy.deepcopy(self.cuts["blocked"])
        incomplete["ranges"]["user"]["pages"].pop()
        self.assertEqual(replay.decide(state, incomplete)["status"], "incomplete-range")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reader.json"
            reader.persist(path, state)
            state = load(path)
        tampered = copy.deepcopy(self.cuts["retry"])
        tampered["operations"][0]["outbox"][2] = "f" * 64
        self.assertEqual(replay.decide(state, tampered)["status"], "pending-drift")
        # Count mismatch on blocked followed by later and restart also protects o1.
        state = replay.initial(self.cuts["baseline"]["scope"])
        self.assertEqual(replay.decide(state, self.cuts["baseline"])["status"], "closed")
        mismatched = copy.deepcopy(self.cuts["blocked"])
        mismatched["ranges"]["user"]["count"] = 1
        self.assertEqual(replay.decide(state, mismatched)["status"], "unresolved-tie")
        self.assertEqual(replay.decide(state, self.cuts["later"])["status"], "pending-event")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reader.json"
            reader.persist(path, state)
            state = load(path)
        self.assertEqual(replay.decide(state, tampered)["status"], "pending-drift")
        # Contradicted o19 cannot be dropped after restart to close horizon 10.
        state = replay.initial(self.cuts["baseline"]["scope"])
        for label in (
            "baseline",
            "blocked",
            "later",
            "aborted",
            "producer",
            "reader",
            "retry",
            "admin-only",
            "paged",
            "deferred",
            "quiet",
            "transactions",
            "contradiction",
        ):
            cut = self.cuts[label]
            self.assertEqual(replay.decide(state, cut), cut["decision"])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reader.json"
            reader.persist(path, state)
            state = load(path)
        dropped = copy.deepcopy(self.cuts["transactions"])
        dropped["horizon"] = 10
        dropped["seals"] = copy.deepcopy(state["seals"])
        dropped["snapshotTx"] = self.cuts["contradiction"]["snapshotTx"] + 10
        dropped["observedMs"] = self.cuts["contradiction"]["observedMs"] + 10
        result = replay.decide(state, dropped)
        self.assertEqual(result["status"], "pending-drift")
        self.assertEqual(result["frontier"], [9, 9])
        self.assertIsNone(result["seal"])
        # Keeping o19 without its mandatory event stays coverage-failure; supplying it closes 10.
        still_missing = copy.deepcopy(self.cuts["contradiction"])
        still_missing["snapshotTx"] += 10
        still_missing["observedMs"] += 10
        self.assertEqual(replay.decide(state, still_missing)["status"], "coverage-failure")
        reconciled = copy.deepcopy(still_missing)
        reconciled["snapshotTx"] += 10
        reconciled["observedMs"] += 10
        o19 = reconciled["operations"][18]
        (o19_join,) = [j for j in reconciled["joins"] if j[1] == "o19"]
        rows = replay.flatten(reconciled)
        rows.append(
            {
                "kind": replay.DELETE,
                "op": "o19",
                "tx": o19_join[2],
                "native": o19_join[0],
                "stream": "admin",
                "time": o19["started"] + 1,
                "rowDigest": replay.canonical([reconciled["realm"], o19_join[0]]),
                "actor": True,
                "client": True,
                "resource": True,
                "details": True,
                "session": None,
                "error": None,
            }
        )
        reconciled["ranges"] = ranges(rows, "contradiction", reconciled["snapshotTx"])
        closed = replay.decide(state, reconciled)
        self.assertEqual(closed["status"], "closed")
        self.assertEqual(closed["frontier"], [10, 10])
        self.assertEqual(state["pending"], {})
        # Mid-reconcile event/join refusals still persist witnessed pending/contradicted ops.
        state = replay.initial(self.cuts["baseline"]["scope"])
        self.assertEqual(replay.decide(state, self.cuts["baseline"])["status"], "closed")
        stray = copy.deepcopy(self.cuts["blocked"])
        extra = dict(
            replay.flatten(self.cuts["later"])[0],
            op="o99",
            native="9" * 129,
        )
        stray["ranges"] = ranges([extra], "blocked", stray["snapshotTx"])
        self.assertEqual(replay.decide(state, stray)["status"], "unregistered-write")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reader.json"
            reader.persist(path, state)
            state = load(path)
        self.assertEqual(replay.decide(state, tampered)["status"], "pending-drift")
        state = replay.initial(self.cuts["baseline"]["scope"])
        for label in (
            "baseline",
            "blocked",
            "later",
            "aborted",
            "producer",
            "reader",
            "retry",
            "admin-only",
            "paged",
            "deferred",
            "quiet",
            "transactions",
        ):
            self.assertEqual(replay.decide(state, self.cuts[label]), self.cuts[label]["decision"])
        bad_orphan = copy.deepcopy(self.cuts["contradiction"])
        for join in bad_orphan["joins"]:
            if join[1] == "o19":
                join[2] += 1
        self.assertEqual(replay.decide(state, bad_orphan)["status"], "orphan")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reader.json"
            reader.persist(path, state)
            state = load(path)
        self.assertEqual(replay.decide(state, dropped)["status"], "pending-drift")

    def test_breach_detection_survives_incomplete_other_stream_and_horizon_zero(self):
        for case in ("changed", "deleted"):
            cuts = copy.deepcopy(self.packets[0]["runs"][case]["cuts"])
            state = replay.initial(cuts[0]["scope"])
            for cut in cuts[:2]:
                self.assertEqual(replay.decide(state, cut)["status"], "closed")
            breach = cuts[2]
            breach["ranges"]["user"]["pages"].pop()
            self.assertEqual(replay.decide(state, breach)["status"], "continuity-loss")
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "reader.json"
                reader.persist(path, state)
                state = load(path)
            self.assertEqual(replay.decide(state, cuts[3])["status"], "invalidated")
        # Intact admin with incomplete user stream must not falsely invalidate.
        cuts = copy.deepcopy(self.packets[0]["runs"]["changed"]["cuts"])
        state = replay.initial(cuts[0]["scope"])
        for cut in cuts[:2]:
            self.assertEqual(replay.decide(state, cut)["status"], "closed")
        intact = copy.deepcopy(cuts[3])
        intact["invalidated"] = []
        intact["ranges"]["user"]["pages"].pop()
        self.assertEqual(replay.decide(state, intact)["status"], "incomplete-range")
        self.assertEqual(state["invalidated"], [])
        # Epoch reset at horizon 0 records invalidation before rejecting empty horizon.
        cuts = copy.deepcopy(self.packets[0]["runs"]["reset"]["cuts"])
        state = replay.initial(cuts[0]["scope"])
        for cut in cuts[:2]:
            self.assertEqual(replay.decide(state, cut)["status"], "closed")
        zero_reset = copy.deepcopy(cuts[2])
        zero_reset["horizon"] = 0
        self.assertEqual(replay.decide(state, zero_reset)["status"], "epoch-reset")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reader.json"
            reader.persist(path, state)
            state = load(path)
        self.assertEqual(replay.decide(state, cuts[3])["status"], "invalidated")
        # Horizon 0 without an epoch change fails snapshot without invalidating the baseline.
        fresh_state = replay.initial(cuts[0]["scope"])
        for cut in cuts[:2]:
            self.assertEqual(replay.decide(fresh_state, cut)["status"], "closed")
        zero_same_epoch = copy.deepcopy(cuts[2])
        zero_same_epoch["epoch"] = cuts[0]["scope"]["epoch"]
        zero_same_epoch["horizon"] = 0
        self.assertEqual(replay.decide(fresh_state, zero_same_epoch)["status"], "snapshot")
        self.assertEqual(fresh_state["invalidated"], [])
        # Restoration with null or mismatched scope must not pass as baseline revocation.
        null_scope = copy.deepcopy(cuts[3])
        null_scope["scope"] = None
        self.assertEqual(replay.decide(state, null_scope)["status"], "scope")

    def test_distinct_refusal_intervals_reused_session_and_permit_reuse(self):
        # Duplicated refusal transaction and interval must fail semantic verification.
        invalid_run = copy.deepcopy(self.packets[0]["runs"]["invalid"])
        first = invalid_run["denials"][0]
        invalid_run["denials"][1] = ["substitute", *first[1:]]
        invalid_run["denials"][2] = ["ambiguous", *first[1:]]
        invalid_run["cuts"][-1]["refusals"][1] = invalid_run["cuts"][-1]["refusals"][0]
        invalid_run["cuts"][-1]["refusals"][2] = invalid_run["cuts"][-1]["refusals"][0]
        with self.assertRaisesRegex(ValueError, "denial-proof"):
            replay.verify_run("invalid", invalid_run)
        # Reusing the first login's session alias after logout must be rejected.
        paged = copy.deepcopy(self.cuts["paged"])
        first_session = paged["effects"]["o2"]["after"]["state"]
        second_session = paged["effects"]["o11"]["after"]["state"]
        paged["effects"]["o11"]["after"]["state"] = first_session
        for change in paged["changes"]:
            if change["target"] == second_session:
                change["target"] = first_session
        paged["state"][1] = [first_session]
        rows = replay.flatten(paged)
        for row in rows:
            if row["session"] == second_session:
                row["session"] = first_session
        paged["ranges"] = ranges(rows, "paged", paged["snapshotTx"])
        self.decide(paged, "reused-session")
        # Consumed writer permit reuse probe refuses missing or tampered proof.
        recovery_run = copy.deepcopy(self.packets[0]["runs"]["recovery"])
        recovery_run["permitReuse"].pop()
        with self.assertRaisesRegex(ValueError, "permit-reuse"):
            replay.verify_run("recovery", recovery_run)
        # Driver.reuse_permit refuses non-403, leftover permit, changed state or new enrollment.
        for status, permits, after_state, after_ops in (
            (204, 0, False, 1),
            (403, 1, False, 1),
            (403, 0, True, 1),
            (403, 0, False, 2),
        ):
            d = object.__new__(fixture.Driver)
            d.oidc = "http://127.0.0.1:8000/realms/fake/protocol/openid-connect/"
            d.member = "http://127.0.0.1:8000/admin/realms/fake/ordinary"
            d.spent_permit = ("DELETE", d.member, {"X-Fixture-Permit": "spent"})
            d.writer = Mock(refresh_at=10**18)
            d.writer.request.return_value = Mock(status_code=status)
            d.db = Mock()
            d.db.execute.side_effect = [
                Mock(fetchone=Mock(return_value=(1, 1, permits))),
                Mock(fetchone=Mock(return_value=(after_ops, 1))),
            ]
            d.observe = Mock(
                side_effect=[
                    {"tx": 10, "state": False},
                    {"tx": 11, "state": after_state},
                ]
            )
            d.trial = Mock(permit_reuses=[])
            with self.assertRaisesRegex(ValueError, "permit-reuse"):
                d.reuse_permit()

    def test_malformed_empty_native_key_persists_continuity_loss(self):
        cuts = copy.deepcopy(self.packets[0]["runs"]["deleted"]["cuts"])
        aliases = reader.SafeAliases()
        self.assertEqual(aliases.rank(""), "")
        self.assertEqual(aliases.ids, {})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history"
            driver = Mock()
            driver.entries = []
            driver.effects = {}
            for cut in cuts[:2]:
                driver.pages.pid = cut["reader"]
                driver.entries = cut["entries"]
                driver.effects = cut["effects"]
                raw = {
                    k: v
                    for k, v in cut.items()
                    if k
                    not in (
                        "seals",
                        "scope",
                        "invalidated",
                        "fresh",
                        "renewal",
                        "label",
                        "decision",
                        "entries",
                        "effects",
                        "reader",
                    )
                }
                with patch.object(reader, "snapshot", return_value=raw):
                    observed = reader.read(path, cut["scope"], driver, cut["label"])
                self.assertEqual(observed["decision"]["status"], "closed")
            malformed = copy.deepcopy(cuts[2])
            row = copy.deepcopy(cuts[1]["ranges"]["admin"]["pages"][0][0])
            row["native"] = ""
            malformed["ranges"]["admin"]["pages"][0].insert(0, row)
            malformed["ranges"]["admin"]["jpaKeys"][0].insert(0, [row["time"], ""])
            malformed["ranges"]["admin"]["count"] = 2
            driver.pages.pid = malformed["reader"]
            driver.entries = malformed["entries"]
            driver.effects = malformed["effects"]
            raw = {
                k: v
                for k, v in malformed.items()
                if k
                not in (
                    "seals",
                    "scope",
                    "invalidated",
                    "fresh",
                    "renewal",
                    "label",
                    "decision",
                    "entries",
                    "effects",
                    "reader",
                )
            }
            with patch.object(reader, "snapshot", return_value=raw):
                observed = reader.read(path, malformed["scope"], driver, "breach")
            self.assertEqual(observed["decision"]["status"], "continuity-loss")
            restored = cuts[3]
            driver.pages.pid = restored["reader"]
            driver.entries = restored["entries"]
            driver.effects = restored["effects"]
            raw = {
                k: v
                for k, v in restored.items()
                if k
                not in (
                    "seals",
                    "scope",
                    "invalidated",
                    "fresh",
                    "renewal",
                    "label",
                    "decision",
                    "entries",
                    "effects",
                    "reader",
                )
            }
            with patch.object(reader, "snapshot", return_value=raw):
                observed = reader.read(path, restored["scope"], driver, "restored")
            self.assertEqual(observed["decision"]["status"], "invalidated")

    def test_handoff_publish_defers_sigterm_across_pair_and_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report_path = root / "report.json"
            index_path = root / "preflight.json"
            report_path.write_bytes(b'{"old":1}\n')
            index_path.write_bytes(b'{"old":2}\n')
            new_report = {"new": 1}
            new_index = {"new": 2}
            expected_report = handoff.render(new_report)
            expected_index = handoff.render(new_index)
            expected_digest = replay.digest(expected_report)

            def sigterm_between(_packet, _report):
                signal.raise_signal(signal.SIGTERM)
                return new_index

            def verify_pair(digest_value):
                self.assertEqual(digest_value, expected_digest)
                self.assertEqual(report_path.read_bytes(), expected_report)
                self.assertEqual(index_path.read_bytes(), expected_index)

            with (
                patch.multiple(
                    handoff,
                    EVIDENCE=root,
                    REPORT=report_path,
                    INDEX=index_path,
                    review_inputs=lambda: ({}, new_report),
                    handoff=sigterm_between,
                    verify=verify_pair,
                ),
                self.assertRaises(SystemExit) as stopped,
            ):
                handoff.publish()
            self.assertEqual(stopped.exception.code, 143)
            self.assertEqual(report_path.read_bytes(), expected_report)
            self.assertEqual(index_path.read_bytes(), expected_index)

            # A failure plus SIGTERM during rollback still restores the original pair.
            report_path.write_bytes(b'{"old":1}\n')
            index_path.write_bytes(b'{"old":2}\n')

            def fail_after_sigterm(_packet, _report):
                signal.raise_signal(signal.SIGTERM)
                raise ValueError("handoff-failed")

            with (
                patch.multiple(
                    handoff,
                    EVIDENCE=root,
                    REPORT=report_path,
                    INDEX=index_path,
                    review_inputs=lambda: ({}, new_report),
                    handoff=fail_after_sigterm,
                ),
                self.assertRaisesRegex(ValueError, "handoff-failed"),
            ):
                handoff.publish()
            self.assertEqual(report_path.read_bytes(), b'{"old":1}\n')
            self.assertEqual(index_path.read_bytes(), b'{"old":2}\n')

    def test_invalid_sealed_timestamp_survives_restoration(self):
        cuts = copy.deepcopy(self.packets[0]["runs"]["changed"]["cuts"])
        state = replay.initial(cuts[0]["scope"])
        for cut in cuts[:2]:
            replay.decide(state, cut)
        broken = cuts[2]
        broken["ranges"]["admin"]["pages"][0][0]["time"] = 0
        broken["ranges"]["admin"]["jpaKeys"][0][0][0] = 0
        self.assertEqual(replay.decide(state, broken)["status"], "continuity-loss")
        self.assertEqual(replay.decide(state, cuts[3])["status"], "invalidated")
        # A null or below-cursor time is counted by SQL but not seen by
        # either page reader. Compare the remaining prefix with the old seal.
        state = replay.initial(cuts[0]["scope"])
        for cut in cuts[:2]:
            replay.decide(state, cut)
        extent = broken["ranges"]["admin"]
        extent["pages"][0].pop(0)
        extent["jpaKeys"][0].pop(0)
        self.assertEqual(replay.decide(state, broken)["status"], "continuity-loss")
        self.assertEqual(replay.decide(state, cuts[3])["status"], "invalidated")
        unsealed = copy.deepcopy(self.cuts["paged"])
        unsealed["ranges"]["admin"]["count"] += 1
        self.decide(unsealed, "unresolved-tie")
        unsealed["ranges"]["admin"]["count"] -= 1
        unsealed["ranges"]["admin"]["pages"][-2][-1]["time"] = 0
        self.decide(unsealed, "unresolved-tie")

    def test_schema_sigterm_cleans_owned_resources(self):
        def terminate(*args, **kwargs):
            signal.raise_signal(signal.SIGTERM)

        with (
            patch.object(check_schema, "workspace"),
            patch.object(check_schema, "docker", side_effect=terminate) as docker,
            patch.object(check_schema, "remove_owned") as cleanup,
            self.assertRaises(SystemExit) as stopped,
        ):
            check_schema.main()
        self.assertEqual(stopped.exception.code, 143)
        args = docker.call_args.args
        cleanup.assert_called_once_with(args[args.index("--label") + 1])

    def test_restart_and_fresh_baseline(self):
        for case in replay.FAULTS:
            cuts = copy.deepcopy(self.packets[0]["runs"][case]["cuts"])
            state = replay.initial(cuts[0]["scope"])
            for item in cuts[:3]:
                replay.decide(state, item)
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "history"
                state["aliases"] = {"private": 123}
                reader.persist(path, state)
                state = load(path)
                self.assertEqual(state["aliases"], {"private": 123})
            self.assertEqual(replay.decide(state, cuts[3])["status"], "invalidated")
            old = copy.deepcopy(cuts[4])
            old["scope"] = cuts[0]["scope"]
            self.assertEqual(replay.decide(state, old)["status"], "new-baseline")
            empty_epoch = copy.deepcopy(cuts[4])
            empty_epoch["scope"]["epoch"] = empty_epoch["epoch"] = ""
            self.assertEqual(replay.decide(state, empty_epoch)["status"], "new-baseline")
            for renewal in (None, {"inventory": {}, "hooks": cuts[4]["renewal"]["hooks"]}):
                refused = replay.decide(state, dict(cuts[4], renewal=renewal))
                self.assertEqual(refused["status"], "fresh-inventory")
                self.assertIsNone(refused["seal"])
            wrong_hooks = copy.deepcopy(cuts[4])
            hook = next(iter(wrong_hooks["renewal"]["hooks"].values()))
            hook["loaded"] = replay.canonical("changed")
            self.assertEqual(replay.decide(state, wrong_hooks)["status"], "fresh-inventory")
            for key in ("operations", "effects", "changes", "ranges"):
                missing = copy.deepcopy(cuts[4])
                missing[key].clear()
                self.assertIsNone(replay.decide(state, missing)["seal"])
            self.assertEqual(replay.decide(state, cuts[4])["status"], "closed")
            self.assertEqual(state["archive"][0][1], cuts[3]["seals"])
            self.assertIsNone(replay.decide(state, cuts[3])["seal"])

    def test_decision_subprocess(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history"
            driver = Mock()
            driver.entries = []
            driver.effects = {}
            for cut in self.packets[0]["runs"]["deleted"]["cuts"]:
                driver.pages.pid = cut["reader"]
                driver.entries = cut["entries"]
                driver.effects = cut["effects"]
                raw = {
                    k: v
                    for k, v in cut.items()
                    if k
                    not in (
                        "seals",
                        "scope",
                        "invalidated",
                        "fresh",
                        "renewal",
                        "label",
                        "decision",
                        "entries",
                        "effects",
                        "reader",
                    )
                }
                with patch.object(reader, "snapshot", return_value=raw):
                    observed = reader.read(
                        path, cut["scope"], driver, cut["label"], cut["fresh"], cut["renewal"]
                    )
                self.assertEqual(observed["decision"], cut["decision"])
            self.assertEqual(len(load(path)["archive"]), 1)

    def test_independent_captures(self):
        pins = [
            os.environ.get(k)
            for k in ("V3_LEDGER_SHA256", "V3_COMPARISON_SHA256", "V3_REPORT_SHA256")
        ]
        if all(pin is None for pin in pins):
            # The review pins must come from outside the generated evidence.
            plan = handoff.REPO / (
                "_bmad-output/initiative-platform/tickets/"
                "epic-publish-retained-releases-and-run-the-isolated-staging-environment/"
                "tickets/story-prove-the-four-remaining-keycloak-common-cut-cases-offline-plan.md"
            )
            text = plan.read_text(encoding="utf-8")
            for index, name in enumerate(("Ledger", "Comparison", "Report")):
                (pins[index],) = re.findall(
                    rf"^- {name} `(sha256:[0-9a-f]{{64}})`$", text, re.MULTILINE
                )
        self.assertTrue(all(replay.valid_digest(pin) for pin in pins))
        for path, pin in zip((handoff.LEDGER, handoff.SECOND), pins):
            replay.verify(path, pin)
        handoff.verify(pins[2])
        self.perturb([load(handoff.LEDGER), load(handoff.SECOND)])
