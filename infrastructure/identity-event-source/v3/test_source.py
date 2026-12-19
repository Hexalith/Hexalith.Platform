"""Exercise the decision model and independently pinned disposable captures."""

import copy
import json
import os
import re
import signal
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import nullcontext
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
        cls.stream_seals = {}
        for packet in cls.packets:
            for run in packet["runs"].values():
                state = replay.initial(run["cuts"][0]["scope"])
                for cut in run["cuts"]:
                    decision = replay.decide(state, cut)
                    if decision["status"] == "closed":
                        cls.stream_seals[decision["seal"]] = copy.deepcopy(
                            state["streamSeals"][-1][1]
                        )

    def state_for(self, item):
        state = replay.initial(item["scope"])
        state["seals"] = copy.deepcopy(item["seals"])
        state["streamSeals"] = [
            [g, copy.deepcopy(self.stream_seals[d])] for g, d in item["seals"]
        ]
        return state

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
        state = self.state_for(item)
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
                replay.decide(self.state_for(item), item)["status"],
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
            clean = self.state_for(item)
            self.assertEqual(replay.decide(clean, item)["status"], "closed")
            self.assertEqual(replay.decide(state, item)["status"], "pending-drift")
        # Retained-event drift on o2 is also caught even when witness facts match,
        # and prior event digests survive intermediate range/reconcile refusals + restart.
        altered_o2 = copy.deepcopy(self.cuts["retry"])
        rows = replay.flatten(altered_o2)
        for row in rows:
            if row["op"] == "o2":
                row["rowDigest"] = replay.canonical("altered-o2-event")
        altered_o2["ranges"] = ranges(rows, "retry", altered_o2["snapshotTx"])
        self.assertEqual(
            replay.decide(self.state_for(altered_o2), altered_o2)["status"], "closed"
        )
        self.assertEqual(replay.decide(state, altered_o2)["status"], "pending-drift")
        saved_o2_events = state["pending"]["operations"]["o2"]["events"]
        self.assertIsNotNone(saved_o2_events)
        ranged_state = copy.deepcopy(state)
        ranged = copy.deepcopy(self.cuts["reader"])
        ranged["snapshotTx"] += 1
        ranged["observedMs"] += 1
        ranged["pendingAgeMs"]["o1"] = (
            ranged["observedMs"] - ranged["operations"][0]["started"]
        )
        ranged["ranges"]["user"]["pages"].pop()
        self.assertEqual(
            replay.decide(ranged_state, ranged)["status"], "incomplete-range"
        )
        self.assertEqual(
            ranged_state["pending"]["operations"]["o2"]["events"], saved_o2_events
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reader.json"
            reader.persist(path, ranged_state)
            ranged_state = load(path)
        altered_after = copy.deepcopy(altered_o2)
        altered_after["snapshotTx"] = ranged["snapshotTx"] + 5
        altered_after["observedMs"] = ranged["observedMs"] + 5
        self.assertEqual(
            replay.decide(ranged_state, altered_after)["status"], "pending-drift"
        )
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
        # Missing event receipt on rollback / login-rollback fails event-transaction.
        for label, number, path in (
            ("admin-only", 5, "removal"),
            ("transactions", 14, "login-post"),
        ):
            item = copy.deepcopy(self.cuts[label])
            item["operations"][number - 1]["requests"][path]["attempts"] = [
                row
                for row in item["operations"][number - 1]["requests"][path]["attempts"]
                if row[0] != "event"
            ]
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
        state = self.state_for(item)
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
        # When state["pending"] is non-empty, range_error propagates pending-drift
        # (never swallowing it) and keeps state["pending"] intact, while a valid
        # snapshot with a range error still persists newly witnessed operations.
        state = replay.initial(self.cuts["baseline"]["scope"])
        self.assertEqual(replay.decide(state, self.cuts["baseline"])["status"], "closed")
        self.assertEqual(
            replay.decide(state, self.cuts["blocked"])["status"], "pending-event"
        )
        saved_pending = copy.deepcopy(state["pending"])
        drifted_incomplete = copy.deepcopy(self.cuts["later"])
        drifted_incomplete["operations"][0]["outbox"][2] = "f" * 64
        drifted_incomplete["ranges"]["user"]["pages"].pop()
        self.assertEqual(
            replay.decide(state, drifted_incomplete)["status"], "pending-drift"
        )
        self.assertEqual(state["pending"], saved_pending)
        valid_incomplete = copy.deepcopy(self.cuts["later"])
        valid_incomplete["ranges"]["user"]["pages"].pop()
        self.assertEqual(
            replay.decide(state, valid_incomplete)["status"], "incomplete-range"
        )
        self.assertEqual(set(state["pending"]["operations"]), {"o1", "o2"})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reader.json"
            reader.persist(path, state)
            state = load(path)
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
        # post_loop=False must not freeze empty events on unresolved o19.
        self.assertIsNone(state["pending"]["operations"]["o19"]["events"])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reader.json"
            reader.persist(path, state)
            state = load(path)
        self.assertEqual(replay.decide(state, dropped)["status"], "pending-drift")
        self.assertEqual(replay.decide(state, reconciled)["status"], "closed")
        self.assertEqual(state["pending"], {})
        # Mid-reconcile unregistered-write on contradiction also leaves o19 events
        # unfrozen so a later reconciled snapshot closes horizon 10.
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
            self.assertEqual(
                replay.decide(state, self.cuts[label]), self.cuts[label]["decision"]
            )
        stray_contradiction = copy.deepcopy(self.cuts["contradiction"])
        stray_rows = replay.flatten(stray_contradiction) + [extra]
        stray_contradiction["ranges"] = ranges(
            stray_rows, "contradiction", stray_contradiction["snapshotTx"]
        )
        self.assertEqual(
            replay.decide(state, stray_contradiction)["status"], "unregistered-write"
        )
        self.assertIsNone(state["pending"]["operations"]["o19"]["events"])
        self.assertEqual(replay.decide(state, dropped)["status"], "pending-drift")
        self.assertEqual(replay.decide(state, reconciled)["status"], "closed")
        # Witnessed hx_refusal rows persist across restarts (including range errors)
        # so an invalid-continuation cut cannot close after wiping hx_refusal.
        inv_cuts = copy.deepcopy(self.packets[0]["runs"]["invalid"]["cuts"])
        inv_state = replay.initial(inv_cuts[0]["scope"])
        self.assertEqual(replay.decide(inv_state, inv_cuts[0])["status"], "closed")
        self.assertEqual(
            replay.decide(inv_state, inv_cuts[1])["status"], "invalid-continuation"
        )
        self.assertEqual(inv_state["pending"]["refusals"], inv_cuts[1]["refusals"])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reader.json"
            reader.persist(path, inv_state)
            inv_state = load(path)
        wiped = copy.deepcopy(inv_cuts[1])
        wiped["snapshotTx"] += 10
        wiped["observedMs"] += 10
        wiped["refusals"] = []
        self.assertEqual(replay.decide(inv_state, wiped)["status"], "pending-drift")
        self.assertEqual(inv_state["pending"]["refusals"], inv_cuts[1]["refusals"])
        still_refused = copy.deepcopy(inv_cuts[1])
        still_refused["snapshotTx"] += 10
        still_refused["observedMs"] += 10
        self.assertEqual(
            replay.decide(inv_state, still_refused)["status"], "invalid-continuation"
        )
        # Refusals are also persisted when the first refused read has a range error.
        inv_state2 = replay.initial(inv_cuts[0]["scope"])
        self.assertEqual(replay.decide(inv_state2, inv_cuts[0])["status"], "closed")
        ranged_refusal = copy.deepcopy(inv_cuts[1])
        ranged_refusal["ranges"]["user"]["pages"].pop()
        self.assertEqual(
            replay.decide(inv_state2, ranged_refusal)["status"], "incomplete-range"
        )
        self.assertEqual(inv_state2["pending"]["refusals"], inv_cuts[1]["refusals"])
        wiped_ranged = copy.deepcopy(wiped)
        wiped_ranged["ranges"]["user"]["pages"].pop()
        self.assertEqual(
            replay.decide(inv_state2, wiped_ranged)["status"], "pending-drift"
        )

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
        # Tampered sealed witness during single-stream or both-stream range errors
        # must raise continuity-loss and never poison state["pending"].
        for drop_streams in (("user",), ("admin", "user")):
            cuts = copy.deepcopy(self.packets[0]["runs"]["changed"]["cuts"])
            state = replay.initial(cuts[0]["scope"])
            for cut in cuts[:2]:
                self.assertEqual(replay.decide(state, cut)["status"], "closed")
            tampered_witness = copy.deepcopy(cuts[3])
            tampered_witness["invalidated"] = []
            tampered_witness["operations"][0]["started"] += 1
            tampered_witness["entries"][0]["started"] += 1
            for s in drop_streams:
                tampered_witness["ranges"][s]["pages"].pop()
            self.assertEqual(
                replay.decide(state, tampered_witness)["status"], "continuity-loss"
            )
            self.assertEqual(state["pending"], {})
            self.assertEqual(state["invalidated"], [cuts[0]["scope"]["baseline"]])
        # stream_seal itself commits sealed witness records even when stream events match.
        sealed_cut = copy.deepcopy(self.packets[0]["runs"]["changed"]["cuts"][1])
        admin_rows = replay.flatten_stream(sealed_cut, "admin")
        before_seal = replay.stream_seal(
            sealed_cut["scope"], sealed_cut, admin_rows, "admin", 2
        )
        mutated_cut = copy.deepcopy(sealed_cut)
        mutated_cut["operations"][0]["started"] += 1
        after_seal = replay.stream_seal(
            mutated_cut["scope"], mutated_cut, admin_rows, "admin", 2
        )
        self.assertNotEqual(before_seal, after_seal)
        # Confirmed sealed-row loss is caught on jpa-page-disagreement and non-bad
        # unresolved-tie (duplicate sealed key, out-of-order, count < len).
        for mode in ("jpa-disagree", "duplicate", "out-of-order", "count-low"):
            cuts = copy.deepcopy(self.packets[0]["runs"]["changed"]["cuts"])
            state = replay.initial(cuts[0]["scope"])
            for cut in cuts[:2]:
                self.assertEqual(replay.decide(state, cut)["status"], "closed")
            broken = copy.deepcopy(cuts[2])
            admin_extent = broken["ranges"]["admin"]
            if mode == "jpa-disagree":
                admin_extent["jpaKeys"] = copy.deepcopy(
                    cuts[1]["ranges"]["admin"]["jpaKeys"]
                )
            elif mode == "duplicate":
                row = copy.deepcopy(cuts[1]["ranges"]["admin"]["pages"][0][0])
                admin_extent["pages"][0] = [row, copy.deepcopy(row)]
                admin_extent["jpaKeys"][0] = [[row["time"], row["native"]]] * 2
            elif mode == "out-of-order":
                admin_extent["pages"][0].reverse()
                admin_extent["jpaKeys"][0].reverse()
            else:
                admin_extent["count"] = 1
            self.assertEqual(
                replay.decide(state, broken)["status"], "continuity-loss", mode
            )
            self.assertEqual(
                replay.decide(state, cuts[3])["status"], "invalidated", mode
            )
        # Unsealed jpa-page-disagreement must not falsely invalidate a valid baseline.
        unsealed_jpa = copy.deepcopy(self.cuts["paged"])
        unsealed_jpa["ranges"]["admin"]["jpaKeys"][-2][-1][0] += 1
        self.decide(unsealed_jpa, "jpa-page-disagreement")
        # Fallback continuity check without streamSeals handles an empty complete stream
        # without raising KeyError ("malformed").
        cuts = copy.deepcopy(self.packets[0]["runs"]["changed"]["cuts"])
        state = replay.initial(cuts[0]["scope"])
        for cut in cuts[:2]:
            self.assertEqual(replay.decide(state, cut)["status"], "closed")
        state["streamSeals"] = []
        fallback_broken = copy.deepcopy(cuts[2])
        self.assertEqual(fallback_broken["ranges"]["user"]["count"], 0)
        fallback_broken["ranges"]["admin"]["pages"][0][0]["time"] = 0
        fallback_broken["ranges"]["admin"]["jpaKeys"][0][0][0] = 0
        self.assertEqual(
            replay.decide(state, fallback_broken)["status"], "continuity-loss"
        )
        self.assertEqual(state["invalidated"], [cuts[0]["scope"]["baseline"]])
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
        # Overlapping refusal intervals with distinct strictly increasing txids also fail.
        for offset in (0, -1):
            overlap = copy.deepcopy(self.packets[0]["runs"]["invalid"])
            overlap["denials"][1][2]["tx"] = overlap["denials"][0][3]["tx"] + offset
            with self.assertRaisesRegex(ValueError, "denial-proof"):
                replay.verify_run("invalid", overlap)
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
        invalid_with_reuse = copy.deepcopy(self.packets[0]["runs"]["invalid"])
        invalid_with_reuse["permitReuse"].append(
            ["DELETE", 403, {"tx": 10, "state": False}, {"tx": 11, "state": False}]
        )
        with self.assertRaisesRegex(ValueError, "permit-reuse"):
            replay.verify_run("invalid", invalid_with_reuse)
        for mutate in (
            lambda r: r["permitReuse"][1].__setitem__(0, "DELETE"),
            lambda r: r["permitReuse"][0].__setitem__(1, 204),
            lambda r: (
                r["permitReuse"][0][2].__setitem__("state", True),
                r["permitReuse"][0][3].__setitem__("state", True),
            ),
            lambda r: r["permitReuse"][0][3].__setitem__("state", True),
            lambda r: (
                r["permitReuse"][1][2].__setitem__("state", False),
                r["permitReuse"][1][3].__setitem__("state", False),
            ),
            lambda r: r["permitReuse"][0][3].__setitem__(
                "tx", r["permitReuse"][0][2]["tx"]
            ),
            lambda r: r["permitReuse"][0][2].__setitem__(
                "tx",
                next(c for c in r["cuts"] if c["label"] == "aborted")["snapshotTx"],
            ),
            lambda r: r["permitReuse"][0][3].__setitem__(
                "tx",
                next(c for c in r["cuts"] if c["label"] == "producer")["snapshotTx"],
            ),
            lambda r: r["permitReuse"][1][2].__setitem__(
                "tx",
                next(c for c in r["cuts"] if c["label"] == "admin-only")["effects"][
                    "o4"
                ]["after"]["tx"],
            ),
            lambda r: r["permitReuse"][1][3].__setitem__(
                "tx",
                next(
                    e["before"]["tx"]
                    for e in next(
                        c for c in r["cuts"] if c["label"] == "admin-only"
                    )["entries"]
                    if e["op"] == "o5"
                ),
            ),
        ):
            tampered_run = copy.deepcopy(self.packets[0]["runs"]["recovery"])
            mutate(tampered_run)
            with self.assertRaisesRegex(ValueError, "permit-reuse"):
                replay.verify_run("recovery", tampered_run)
        for mutate in (
            lambda r: r["permitReuse"][0][2].__setitem__(
                "tx",
                next(c for c in r["cuts"] if c["label"] == "sealed")["effects"]["o1"][
                    "after"
                ]["tx"],
            ),
            lambda r: r["permitReuse"][0][3].__setitem__(
                "tx",
                next(
                    e["before"]["tx"]
                    for e in next(c for c in r["cuts"] if c["label"] == "sealed")[
                        "entries"
                    ]
                    if e["op"] == "o2"
                ),
            ),
        ):
            tampered_fault = copy.deepcopy(self.packets[0]["runs"]["changed"])
            mutate(tampered_fault)
            with self.assertRaisesRegex(ValueError, "permit-reuse"):
                replay.verify_run("changed", tampered_fault)
        # Driver.reuse_permit refuses non-403, leftover permit, changed state,
        # new enrollment (ops or requests), or foreign target, and records valid DELETE/PUT.
        for status, permits, after_state, after_ops, after_reqs in (
            (204, 0, False, 1, 1),
            (403, 1, False, 1, 1),
            (403, 0, True, 1, 1),
            (403, 0, False, 2, 1),
            (403, 0, False, 1, 2),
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
                Mock(fetchone=Mock(return_value=(after_ops, after_reqs))),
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
        for method, member_state in (("DELETE", False), ("PUT", True)):
            d = object.__new__(fixture.Driver)
            d.oidc = "http://127.0.0.1:8000/realms/fake/protocol/openid-connect/"
            d.member = "http://127.0.0.1:8000/admin/realms/fake/ordinary"
            d.spent_permit = (method, d.member, {"X-Fixture-Permit": "spent"})
            d.writer = Mock(refresh_at=10**18)
            d.writer.request.return_value = Mock(status_code=403)
            d.db = Mock()
            d.db.execute.side_effect = [
                Mock(fetchone=Mock(return_value=(1, 1, 0))),
                Mock(fetchone=Mock(return_value=(1, 1))),
            ]
            d.observe = Mock(
                side_effect=[
                    {"tx": 10, "state": member_state},
                    {"tx": 11, "state": member_state},
                ]
            )
            d.trial = Mock(permit_reuses=[])
            d.reuse_permit()
            self.assertEqual(
                d.trial.permit_reuses,
                [
                    [
                        method,
                        403,
                        {"tx": 10, "state": member_state},
                        {"tx": 11, "state": member_state},
                    ]
                ],
            )
        d = object.__new__(fixture.Driver)
        d.oidc = "http://127.0.0.1:8000/realms/fake/protocol/openid-connect/"
        d.member = "http://127.0.0.1:8000/admin/realms/fake/ordinary"
        d.spent_permit = (
            "PUT",
            "http://127.0.0.1:8000/admin/realms/other/ordinary",
            {"X-Fixture-Permit": "spent"},
        )
        d.writer = Mock(refresh_at=10**18)
        d.db = Mock()
        with self.assertRaisesRegex(ValueError, "foreign-target"):
            d.reuse_permit()
        d.writer.request.assert_not_called()
        d.db.execute.assert_not_called()

    def test_malformed_empty_native_key_persists_continuity_loss(self):
        cuts = copy.deepcopy(self.packets[0]["runs"]["deleted"]["cuts"])
        aliases = reader.SafeAliases()
        self.assertEqual(aliases.rank(""), "")
        self.assertEqual(aliases.ids, {})
        for invalid in (None, 123):
            with self.assertRaises(TypeError):
                aliases.rank(invalid)

        # Exercise the real reader.read() -> reader.snapshot() -> SafeAliases ->
        # original.read_stream() wiring without mocking reader.snapshot().
        def fake_db(cut, admin_rows):
            state_cursor = {"admin": 0, "user": 0}

            class FakeResult:
                def __init__(self, rows):
                    self._rows = rows

                def __iter__(self):
                    return iter(self._rows)

                def fetchone(self):
                    return self._rows[0] if self._rows else None

                def fetchall(self):
                    return list(self._rows)

            class FakeDB:
                def __enter__(self):
                    return self

                def __exit__(self, *exc):
                    return False

                def transaction(self):
                    return nullcontext()

                def execute(self, sql, params=()):
                    q = " ".join(sql.split()).lower()
                    if q.startswith("set transaction"):
                        return FakeResult([])
                    if "from hx_fence" in q:
                        return FakeResult(
                            [(cut["realm"], cut["epoch"], cut["horizon"] + 1)]
                        )
                    if "current_setting('transaction_isolation')" in q:
                        return FakeResult(
                            [
                                (
                                    cut["isolation"],
                                    cut["readonly"],
                                    cut["snapshotTx"],
                                    cut["observedMs"],
                                )
                            ]
                        )
                    if "from hx_change" in q:
                        return FakeResult(
                            [
                                (
                                    c["verb"],
                                    c["category"],
                                    "subj" if c["subject"] == "subject" else "other",
                                    "grp" if c["target"] == "ordinary" else c["target"],
                                    c["tx"],
                                )
                                for c in cut["changes"]
                            ]
                        )
                    if "from user_group_membership" in q:
                        return FakeResult(
                            [(cut["state"][0], [], cut["snapshotTx"])]
                        )
                    if "from pg_locks" in q:
                        return FakeResult([(x,) for x in cut["blocked"]])
                    if "from hx_op" in q:
                        return FakeResult(
                            [
                                (o["op"], o["path"], o["generation"], o["started"], o["tx"])
                                for o in cut["operations"]
                            ]
                        )
                    if "from hx_receipts" in q:
                        (op_name,) = params
                        op = next(o for o in cut["operations"] if o["op"] == op_name)
                        rows = []
                        for route, req in op["requests"].items():
                            for phase, xid, status in req["attempts"]:
                                rows.append(
                                    (
                                        route,
                                        req["entered"],
                                        req["current"],
                                        req["binding"],
                                        req["released"],
                                        phase,
                                        xid,
                                        status,
                                    )
                                )
                        return FakeResult(rows)
                    if "from hx_continuation" in q:
                        return FakeResult([])
                    if "from hx_pending" in q:
                        return FakeResult([])
                    if "from hx_join" in q:
                        return FakeResult(
                            [
                                ("nat-" + j[1], j[1], j[2], j[3], j[4])
                                for j in cut["joins"]
                            ]
                        )
                    if "pg_export_snapshot" in q:
                        return FakeResult([("snap-1",)])
                    if "select count(*) from admin_event_entity" in q:
                        return FakeResult([(len(admin_rows),)])
                    if "select count(*) from event_entity" in q:
                        return FakeResult([(0,)])
                    if "from admin_event_entity" in q:
                        pos = state_cursor["admin"]
                        batch = admin_rows[pos : pos + 2]
                        state_cursor["admin"] = pos + len(batch)
                        return FakeResult(batch)
                    if "from event_entity" in q:
                        return FakeResult([])
                    if "from hx_refusal" in q:
                        return FakeResult([(t,) for t in cut["refusals"]])
                    raise AssertionError(f"unexpected sql: {q}")

            return FakeDB()

        def admin_tuples(cut, empty_first=False):
            rows = []
            for row in replay.flatten_stream(cut, "admin"):
                native = "" if (empty_first and row["op"] == "o1") else "nat-" + row["op"]
                rows.append(
                    (
                        row["time"],
                        native,
                        row["op"],
                        row["tx"],
                        row["error"],
                        row["kind"],
                        row["actor"],
                        row["client"],
                        row["resource"],
                        row["details"],
                        row["session"],
                        row["rowDigest"].removeprefix("sha256:"),
                    )
                )
            return rows

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history"
            driver = Mock()
            driver.realm = cuts[0]["realm"]
            driver.subject = "subj"
            driver.group = "grp"
            driver.actor = "actor"
            driver.client_id = "client"
            driver.resource = "resource"
            with patch.object(
                reader.original,
                "compare_keys",
                side_effect=lambda _pages, rows: [r[:2] for r in rows],
            ):
                for cut in cuts[:2]:
                    driver.pages.pid = cut["reader"]
                    driver.entries = cut["entries"]
                    driver.effects = cut["effects"]
                    rows = admin_tuples(cut)
                    driver.connect = lambda _u, c=cut, r=rows: fake_db(c, r)
                    observed = reader.read(path, cut["scope"], driver, cut["label"])
                    self.assertEqual(observed["decision"]["status"], "closed")
                malformed = copy.deepcopy(cuts[2])
                malformed_rows = admin_tuples(cuts[1], empty_first=True)
                driver.pages.pid = malformed["reader"]
                driver.entries = malformed["entries"]
                driver.effects = malformed["effects"]
                driver.connect = lambda _u: fake_db(malformed, malformed_rows)
                observed = reader.read(path, malformed["scope"], driver, "breach")
                self.assertEqual(observed["decision"]["status"], "continuity-loss")
                self.assertEqual(
                    observed["ranges"]["admin"]["pages"][0][0]["native"], ""
                )
                self.assertNotIn("", load(path)["aliases"])
                restored = cuts[3]
                restored_rows = admin_tuples(cuts[1])
                driver.pages.pid = restored["reader"]
                driver.entries = restored["entries"]
                driver.effects = restored["effects"]
                driver.connect = lambda _u: fake_db(restored, restored_rows)
                observed = reader.read(path, restored["scope"], driver, "restored")
                self.assertEqual(observed["decision"]["status"], "invalidated")

    def test_handoff_publish_defers_sigterm_across_pair_and_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report_path = root / "report.json"
            index_path = root / "preflight.json"
            new_report = {"new": 1}
            new_index = {"new": 2}
            expected_report = handoff.render(new_report)
            expected_index = handoff.render(new_index)
            expected_digest = replay.digest(expected_report)

            # SIGTERM, SIGINT, and SIGHUP are all deferred across pair replacement
            # and fsync is invoked on staged files, backups, and evidence directory.
            for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
                report_path.write_bytes(b'{"old":1}\n')
                index_path.write_bytes(b'{"old":2}\n')
                fsynced = []
                real_fsync = os.fsync

                def track_fsync(fd):
                    fsynced.append(fd)
                    return real_fsync(fd)

                def signal_between(_packet, _report, s=sig):
                    signal.raise_signal(s)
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
                        handoff=signal_between,
                        verify=verify_pair,
                    ),
                    patch.object(handoff.os, "fsync", side_effect=track_fsync),
                    self.assertRaises(SystemExit) as stopped,
                ):
                    handoff.publish()
                self.assertEqual(stopped.exception.code, 128 + sig)
                self.assertEqual(report_path.read_bytes(), expected_report)
                self.assertEqual(index_path.read_bytes(), expected_index)
                # 2 backups + 2 staged files + 1 directory sync = 5 fsync calls.
                self.assertGreaterEqual(len(fsynced), 5)

            # Existing SIG_IGN handlers must be preserved rather than overwritten.
            report_path.write_bytes(b'{"old":1}\n')
            index_path.write_bytes(b'{"old":2}\n')
            prev_hup = signal.signal(signal.SIGHUP, signal.SIG_IGN)
            try:
                seen_hup = []

                def check_ign(_packet, _report):
                    seen_hup.append(signal.getsignal(signal.SIGHUP))
                    return new_index

                with patch.multiple(
                    handoff,
                    EVIDENCE=root,
                    REPORT=report_path,
                    INDEX=index_path,
                    review_inputs=lambda: ({}, new_report),
                    handoff=check_ign,
                    verify=lambda _d: None,
                ):
                    handoff.publish()
                self.assertEqual(seen_hup, [signal.SIG_IGN])
                self.assertEqual(signal.getsignal(signal.SIGHUP), signal.SIG_IGN)
            finally:
                signal.signal(signal.SIGHUP, prev_hup)

            # A failure plus SIGTERM during rollback still restores the original pair
            # and fsyncs the directory; failure during verify rolls back both files.
            for fail_stage in ("handoff", "verify"):
                report_path.write_bytes(b'{"old":1}\n')
                index_path.write_bytes(b'{"old":2}\n')
                fsynced = []
                real_fsync = os.fsync

                def track_fsync(fd):
                    fsynced.append(fd)
                    return real_fsync(fd)

                def fail_handoff(_packet, _report):
                    signal.raise_signal(signal.SIGTERM)
                    raise ValueError("handoff-failed")

                def fail_verify(_digest):
                    signal.raise_signal(signal.SIGINT)
                    raise ValueError("verify-failed")

                with (
                    patch.multiple(
                        handoff,
                        EVIDENCE=root,
                        REPORT=report_path,
                        INDEX=index_path,
                        review_inputs=lambda: ({}, new_report),
                        handoff=fail_handoff
                        if fail_stage == "handoff"
                        else (lambda _p, _r: new_index),
                        verify=fail_verify
                        if fail_stage == "verify"
                        else (lambda _d: None),
                    ),
                    patch.object(handoff.os, "fsync", side_effect=track_fsync),
                    self.assertRaisesRegex(ValueError, f"{fail_stage}-failed"),
                ):
                    handoff.publish()
                self.assertEqual(report_path.read_bytes(), b'{"old":1}\n')
                self.assertEqual(index_path.read_bytes(), b'{"old":2}\n')
                self.assertGreaterEqual(len(fsynced), 4)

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
            self.assertEqual(
                [g for g, _ in state["streamSeals"]], [cuts[4]["horizon"]]
            )
            self.assertIsNone(replay.decide(state, cuts[3])["seal"])
            # Fresh streamSeals checks resumed reads against the new baseline only.
            resumed_incomplete = copy.deepcopy(cuts[5])
            resumed_incomplete["ranges"]["user"]["pages"].pop()
            self.assertEqual(
                replay.decide(copy.deepcopy(state), resumed_incomplete)["status"],
                "incomplete-range",
            )
            resumed_breach = copy.deepcopy(resumed_incomplete)
            resumed_breach["ranges"]["admin"]["pages"][0][0]["time"] += 1
            resumed_breach["ranges"]["admin"]["jpaKeys"][0][0][0] += 1
            self.assertEqual(
                replay.decide(copy.deepcopy(state), resumed_breach)["status"],
                "continuity-loss",
            )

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

    def test_gate_enter_refusal_and_sql_error_separation(self):
        gate_jar = handoff.BINARIES["gate"]
        gate_sha = replay.digest(gate_jar.read_bytes()).removeprefix("sha256:")
        stubs = {
            "jakarta/ws/rs/WebApplicationException.java": (
                "package jakarta.ws.rs;\n"
                "public class WebApplicationException extends RuntimeException {}\n"
            ),
            "jakarta/ws/rs/ForbiddenException.java": (
                "package jakarta.ws.rs;\n"
                "public class ForbiddenException extends WebApplicationException {}\n"
            ),
            "jakarta/persistence/EntityManager.java": "package jakarta.persistence; public interface EntityManager {}\n",
            "org/keycloak/events/EventStoreProvider.java": "package org.keycloak.events; public interface EventStoreProvider {}\n",
            "org/keycloak/events/admin/AdminEvent.java": "package org.keycloak.events.admin; public class AdminEvent {}\n",
            "org/keycloak/models/KeycloakSessionFactory.java": "package org.keycloak.models; public interface KeycloakSessionFactory {}\n",
            "jakarta/ws/rs/core/MultivaluedMap.java": (
                "package jakarta.ws.rs.core;\n"
                "import java.util.*;\n"
                "public interface MultivaluedMap<K, V> extends Map<K, List<V>> { V getFirst(K key); }\n"
            ),
            "jakarta/ws/rs/core/HttpHeaders.java": (
                "package jakarta.ws.rs.core;\n"
                "public interface HttpHeaders {}\n"
            ),
            "org/keycloak/http/HttpRequest.java": (
                "package org.keycloak.http;\n"
                "import jakarta.ws.rs.core.MultivaluedMap;\n"
                "public interface HttpRequest { MultivaluedMap<String, String> getDecodedFormParameters(); }\n"
            ),
            "org/keycloak/models/RealmModel.java": (
                "package org.keycloak.models;\n"
                "public interface RealmModel { String getId(); }\n"
            ),
            "org/keycloak/models/ClientModel.java": (
                "package org.keycloak.models;\n"
                "public interface ClientModel { String getId(); }\n"
            ),
            "org/keycloak/models/ClientProvider.java": (
                "package org.keycloak.models;\n"
                "public interface ClientProvider { ClientModel getClientByClientId(RealmModel r, String id); }\n"
            ),
            "org/keycloak/models/KeycloakUriInfo.java": (
                "package org.keycloak.models;\n"
                "import jakarta.ws.rs.core.MultivaluedMap;\n"
                "public class KeycloakUriInfo {\n"
                "  private final MultivaluedMap<String, String> q;\n"
                "  public KeycloakUriInfo(MultivaluedMap<String, String> q) { this.q = q; }\n"
                "  public MultivaluedMap<String, String> getQueryParameters() { return q; }\n"
                "}\n"
            ),
            "org/keycloak/models/KeycloakContext.java": (
                "package org.keycloak.models;\n"
                "import jakarta.ws.rs.core.HttpHeaders;\n"
                "import org.keycloak.http.HttpRequest;\n"
                "public interface KeycloakContext {\n"
                "  RealmModel getRealm();\n"
                "  KeycloakUriInfo getUri();\n"
                "  HttpRequest getHttpRequest();\n"
                "  HttpHeaders getRequestHeaders();\n"
                "}\n"
            ),
            "org/keycloak/models/KeycloakTransaction.java": "package org.keycloak.models; public interface KeycloakTransaction {}\n",
            "org/keycloak/models/AbstractKeycloakTransaction.java": (
                "package org.keycloak.models;\n"
                "public abstract class AbstractKeycloakTransaction implements KeycloakTransaction {\n"
                "  protected abstract void commitImpl();\n"
                "  protected abstract void rollbackImpl();\n"
                "}\n"
            ),
            "org/keycloak/models/KeycloakTransactionManager.java": (
                "package org.keycloak.models;\n"
                "public interface KeycloakTransactionManager {\n"
                "  void enlistAfterCompletion(KeycloakTransaction tx);\n"
                "  void setRollbackOnly();\n"
                "}\n"
            ),
            "org/keycloak/models/KeycloakSession.java": (
                "package org.keycloak.models;\n"
                "public interface KeycloakSession {\n"
                "  KeycloakContext getContext();\n"
                "  ClientProvider clients();\n"
                "  KeycloakTransactionManager getTransactionManager();\n"
                "  void setAttribute(String name, Object value);\n"
                "}\n"
            ),
            "org/keycloak/sessions/RootAuthenticationSessionModel.java": (
                "package org.keycloak.sessions;\n"
                "public interface RootAuthenticationSessionModel { String getId(); }\n"
            ),
            "org/keycloak/sessions/AuthenticationSessionModel.java": (
                "package org.keycloak.sessions;\n"
                "import org.keycloak.models.*;\n"
                "public interface AuthenticationSessionModel {\n"
                "  String getAuthNote(String name);\n"
                "  RealmModel getRealm();\n"
                "  RootAuthenticationSessionModel getParentSession();\n"
                "  ClientModel getClient();\n"
                "  String getTabId();\n"
                "}\n"
            ),
            "org/keycloak/services/managers/AuthenticationSessionManager.java": (
                "package org.keycloak.services.managers;\n"
                "import org.keycloak.models.*;\n"
                "import org.keycloak.sessions.AuthenticationSessionModel;\n"
                "public class AuthenticationSessionManager {\n"
                "  public static AuthenticationSessionModel current;\n"
                "  public AuthenticationSessionManager(KeycloakSession s) {}\n"
                "  public AuthenticationSessionModel getCurrentAuthenticationSession(RealmModel r, ClientModel c, String tab) {\n"
                "    return current;\n"
                "  }\n"
                "}\n"
            ),
            "org/keycloak/services/resources/admin/UserResource.java": "package org.keycloak.services.resources.admin; public class UserResource {}\n",
            "org/keycloak/services/resources/admin/AdminEventBuilder.java": "package org.keycloak.services.resources.admin; public class AdminEventBuilder {}\n",
            "org/keycloak/services/resources/LoginActionsService.java": "package org.keycloak.services.resources; public class LoginActionsService {}\n",
            "org/keycloak/protocol/oidc/endpoints/LogoutEndpoint.java": "package org.keycloak.protocol.oidc.endpoints; public class LogoutEndpoint {}\n",
            "org/keycloak/protocol/oidc/endpoints/AuthorizationEndpoint.java": "package org.keycloak.protocol.oidc.endpoints; public class AuthorizationEndpoint {}\n",
            "org/keycloak/events/jpa/JpaEventStoreProvider.java": "package org.keycloak.events.jpa; public class JpaEventStoreProvider {}\n",
            "GateBehaviorTest.java": """
import fixture.Gate;
import jakarta.ws.rs.ForbiddenException;
import jakarta.ws.rs.core.MultivaluedMap;
import java.lang.reflect.Proxy;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.sql.*;
import java.util.*;
import java.util.logging.Logger;
import org.keycloak.models.*;
import org.keycloak.services.managers.AuthenticationSessionManager;
import org.keycloak.sessions.*;

public final class GateBehaviorTest {
    static boolean realmKnown = true;
    static SQLException enterFailure = null;
    static int refusals = 0;
    static int enterCalls = 0;
    static int uriCalls = 0;

    static final class MapStub extends HashMap<String, List<String>> implements MultivaluedMap<String, String> {
        @Override public String getFirst(String k) {
            var v = get(k);
            return (v == null || v.isEmpty()) ? null : v.get(0);
        }
        void putOne(String k, String v) { put(k, List.of(v)); }
    }

    static <T> T proxy(Class<T> iface, java.lang.reflect.InvocationHandler h) {
        return iface.cast(Proxy.newProxyInstance(iface.getClassLoader(), new Class<?>[] { iface }, h));
    }

    static Connection fakeConnection() {
        return proxy(Connection.class, (p, m, args) -> switch (m.getName()) {
            case "close" -> null;
            case "createStatement" -> proxy(Statement.class, (sp, sm, sa) -> {
                if ("execute".equals(sm.getName()) && sa[0].toString().contains("hx_refusal")) {
                    refusals++;
                    return false;
                }
                return null;
            });
            case "prepareStatement" -> {
                String sql = args[0].toString();
                yield proxy(PreparedStatement.class, (pp, pm, pa) -> {
                    if ("close".equals(pm.getName()) || "setString".equals(pm.getName())) return null;
                    if ("executeQuery".equals(pm.getName()) && sql.contains("hx_fence")) {
                        return proxy(ResultSet.class, (rp, rm, ra) -> {
                            if ("next".equals(rm.getName())) return realmKnown;
                            return null;
                        });
                    }
                    if ("execute".equals(pm.getName()) && sql.contains("hx_enter")) {
                        enterCalls++;
                        if (enterFailure != null) throw enterFailure;
                        return true;
                    }
                    return null;
                });
            }
            default -> null;
        });
    }

    static KeycloakSession fakeSession(String realmId, boolean validRecover) throws Exception {
        RealmModel realm = proxy(RealmModel.class, (p, m, a) -> "getId".equals(m.getName()) ? realmId : null);
        ClientModel client = proxy(ClientModel.class, (p, m, a) -> "getId".equals(m.getName()) ? "cid" : null);
        RootAuthenticationSessionModel root = proxy(RootAuthenticationSessionModel.class,
            (p, m, a) -> "getId".equals(m.getName()) ? "root" : null);
        String state = String.join("\\n", realmId, "login-post", "root", "cid", "tab", "code");
        String proof = HexFormat.of().formatHex(
            MessageDigest.getInstance("SHA-256").digest(state.getBytes(StandardCharsets.UTF_8)));
        AuthenticationSessionManager.current = proxy(AuthenticationSessionModel.class, (p, m, a) -> switch (m.getName()) {
            case "getAuthNote" -> "active_code".equals(a[0]) ? "code" : ("hx-proof".equals(a[0]) ? proof : null);
            case "getRealm" -> realm;
            case "getParentSession" -> root;
            case "getClient" -> client;
            case "getTabId" -> "tab";
            default -> null;
        });
        MapStub q = new MapStub();
        if (validRecover) {
            q.putOne("client_id", "browser");
            q.putOne("tab_id", "tab");
            q.putOne("session_code", "code");
        }
        KeycloakUriInfo uri = new KeycloakUriInfo(q);
        KeycloakContext ctx = proxy(KeycloakContext.class, (p, m, a) -> switch (m.getName()) {
            case "getRealm" -> realm;
            case "getUri" -> { uriCalls++; yield uri; }
            default -> null;
        });
        ClientProvider clients = proxy(ClientProvider.class, (p, m, a) -> client);
        return proxy(KeycloakSession.class, (p, m, a) -> switch (m.getName()) {
            case "getContext" -> ctx;
            case "clients" -> clients;
            default -> null;
        });
    }

    static void check(boolean ok, String msg) {
        if (!ok) throw new AssertionError(msg);
    }

    public static void main(String[] args) throws Exception {
        DriverManager.registerDriver(new Driver() {
            @Override public Connection connect(String url, Properties info) { return fakeConnection(); }
            @Override public boolean acceptsURL(String url) { return "jdbc:hxtest:gate".equals(url); }
            @Override public DriverPropertyInfo[] getPropertyInfo(String u, Properties i) { return new DriverPropertyInfo[0]; }
            @Override public int getMajorVersion() { return 1; }
            @Override public int getMinorVersion() { return 0; }
            @Override public boolean jdbcCompliant() { return false; }
            @Override public Logger getParentLogger() { return Logger.getGlobal(); }
        });

        // 1. Foreign realm on -post fails before recover() and never writes hx_refusal.
        realmKnown = false; enterFailure = null; refusals = 0; enterCalls = 0; uriCalls = 0;
        try {
            Gate.enter(fakeSession("foreign-realm", false), "login-post");
            check(false, "expected unknown-realm");
        } catch (IllegalStateException e) {
            check("unknown-realm".equals(e.getMessage()), "foreign-msg:" + e.getMessage());
        }
        check(uriCalls == 0 && enterCalls == 0 && refusals == 0, "foreign-side-effect");

        // 2. In-realm recover() ForbiddenException on -post records hx_refusal and rethrows 403.
        realmKnown = true; enterFailure = null; refusals = 0; enterCalls = 0; uriCalls = 0;
        try {
            Gate.enter(fakeSession("fixture", false), "login-post");
            check(false, "expected ForbiddenException");
        } catch (ForbiddenException expected) {}
        check(uriCalls == 1 && enterCalls == 0 && refusals == 1, "recover-refusal");

        // 3. In-realm hx_enter P0002 on -post records hx_refusal and throws ForbiddenException.
        realmKnown = true; enterFailure = new SQLException("no_data_found", "P0002"); refusals = 0; enterCalls = 0;
        try {
            Gate.enter(fakeSession("fixture", true), "login-post");
            check(false, "expected ForbiddenException on P0002");
        } catch (ForbiddenException expected) {}
        check(enterCalls == 1 && refusals == 1, "p0002-refusal");

        // 4. Operational SQL errors (40001, P0001) on -post rethrow SQLException with zero hx_refusal.
        for (String sqlState : new String[] { "40001", "P0001" }) {
            realmKnown = true; enterFailure = new SQLException("op-err", sqlState); refusals = 0; enterCalls = 0;
            try {
                Gate.enter(fakeSession("fixture", true), "login-post");
                check(false, "expected SQLException " + sqlState);
            } catch (SQLException e) {
                check(sqlState.equals(e.getSQLState()), "sqlstate:" + e.getSQLState());
            }
            check(enterCalls == 1 && refusals == 0, "op-err-refusal:" + sqlState);
        }

        // 5. P0002 on non--post route rethrows SQLException with zero hx_refusal.
        realmKnown = true; enterFailure = new SQLException("no_data_found", "P0002"); refusals = 0; enterCalls = 0;
        try {
            Gate.enter(fakeSession("fixture", true), "login");
            check(false, "expected SQLException on non-post");
        } catch (SQLException e) {
            check("P0002".equals(e.getSQLState()), "non-post-state");
        }
        check(enterCalls == 1 && refusals == 0, "non-post-refusal");
        System.out.println("GATE-BEHAVIOR-OK");
    }
}
""",
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sources = []
            for rel, code in stubs.items():
                dest = root / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(code, encoding="utf-8")
                sources.append(str(dest))
            subprocess.run(
                ["javac", "-cp", str(gate_jar), "-d", str(root), *sources],
                check=True,
                timeout=30,
            )
            env = dict(
                os.environ,
                KC_DB_URL="jdbc:hxtest:gate",
                KC_DB_USERNAME="u",
                KC_DB_PASSWORD="p",
            )
            result = subprocess.run(
                [
                    "java",
                    "-cp",
                    f"{root}{os.pathsep}{gate_jar}",
                    "GateBehaviorTest",
                ],
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("HX-GATE " + gate_sha, result.stdout)
            self.assertIn("GATE-BEHAVIOR-OK", result.stdout)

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
        report = load(handoff.REPORT)
        ledgers = [load(handoff.LEDGER), load(handoff.SECOND)]
        for capture, packet in zip(report["captures"], ledgers, strict=True):
            for case, run in packet["runs"].items():
                self.assertEqual(
                    capture["runs"][case]["permitReuse"], run["permitReuse"]
                )
        self.perturb(ledgers)
