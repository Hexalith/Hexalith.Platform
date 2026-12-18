"""Offline checks on retained observations plus optional second component capture."""

import itertools
import json
import os
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import replay

ROOT = Path(__file__).resolve().parent
LEDGER = ROOT / "evidence/ledger.json"


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packet = json.loads(LEDGER.read_bytes())
        cls.report = json.loads((ROOT / "evidence/report.json").read_bytes())
        cls.expected = cls.report["ledgerDigest"]

    def setUp(self):
        self.cuts = {s["label"]: deepcopy(s) for s in self.packet["cuts"]}

    def expect(self, label, status):
        s = self.cuts[label]
        result = replay.decide(self.packet["scope"], s, s["seals"])
        self.assertEqual(result["status"], status)
        historical = s["seals"][-1][0] if s["seals"] else None
        self.assertEqual(result["frontier"], [historical, historical])
        self.assertIsNone(result["seal"])

    def test_pinned_capture_and_source(self):
        decisions = replay.verify(LEDGER, self.expected)
        self.assertEqual(
            {
                s["label"]: d["frontier"][0]
                for s, d in zip(self.packet["cuts"], decisions, strict=True)
            },
            {
                "baseline": 1,
                "timeout": 1,
                "held": 1,
                "released": 3,
                "admin-only": 4,
                "paged": 5,
                "deferred": 6,
                "quiet": 7,
                "missing": 7,
                "bypass": 7,
                "changed": 7,
                "retention": 7,
                "reset": 7,
            },
        )
        for path, expected in self.packet["inventory"]["source"].items():
            self.assertEqual(replay.digest((ROOT / path).read_bytes()), expected)
        self.assertEqual(self.report["inventory"], self.packet["inventory"])
        self.assertEqual(self.report["hooks"], self.packet["hooks"])
        for row in ("4", "5"):
            self.assertEqual(
                self.report["rows"][row]["producerPaths"], replay.PRODUCERS
            )

    def test_owner_handoff(self):
        import handoff

        handoff.verify()
        broken = deepcopy(self.packet)
        broken["inventory"]["provider"]["agent"] = "sha256:" + "0" * 64
        with self.assertRaises(handoff.preflight.PreflightRefusal) as failure:
            handoff.handoff(broken, self.report)
        self.assertEqual(failure.exception.code, "provider-identity-digest-mismatch")

    def test_same_final_membership_needs_intermediate_witness(self):
        cut = self.cuts["admin-only"]
        self.assertTrue(cut["entries"][0]["before"]["state"])
        self.assertTrue(cut["effects"]["readd"]["after"]["state"])
        cut["changes"] = [c for c in cut["changes"] if c["category"] != "membership"]
        # Re-evaluate the cumulative range without assuming the earlier removal seal.
        cut["seals"] = cut["seals"][:1]
        self.expect("admin-only", "effect-gap")

    def test_unexpected_secondary_event_fails_coverage(self):
        cut = self.cuts["released"]
        stream = cut["ranges"]["user"]
        secondary = dict(stream["pages"][0][0], native="z", kind="SECONDARY")
        stream["pages"][0].append(secondary)
        stream["count"] += 1
        cut["joins"].append(["z", secondary["op"], secondary["tx"]])
        self.expect("released", "coverage-failure")

    def test_missing_modified_swapped_and_wrong_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "ledger.json"
            for change in ("missing", "modified", "swapped"):
                packet = deepcopy(self.packet)
                cuts = {s["label"]: s for s in packet["cuts"]}
                if change == "missing":
                    del cuts["released"]["operations"][0]
                elif change == "modified":
                    cuts["held"]["entries"][1]["started"] += 1
                else:
                    other = os.getenv("SECOND_LEDGER")
                    if other:
                        replacement = next(
                            s
                            for s in json.loads(Path(other).read_bytes())["cuts"]
                            if s["label"] == "held"
                        )
                        cuts["held"].update(replacement)
                    else:
                        cuts["held"]["realm"] = "other-fixture"
                file.write_bytes(
                    (
                        json.dumps(packet, sort_keys=True, separators=(",", ":")) + "\n"
                    ).encode()
                )
                with self.assertRaisesRegex(ValueError, "evidence-digest"):
                    replay.verify(file, self.expected)
        with self.assertRaisesRegex(ValueError, "evidence-digest"):
            replay.verify(LEDGER, "sha256:" + "0" * 64)

    def test_timeout_and_ambiguous_join(self):
        self.expect("timeout", "unresolved-timeout")
        self.assertEqual(self.cuts["timeout"]["blocked"], self.cuts["held"]["blocked"])
        del self.cuts["released"]["effects"]["login"]
        self.expect("released", "unresolved-timeout")
        self.cuts["admin-only"]["joins"].append(self.cuts["admin-only"]["joins"][0])
        self.expect("admin-only", "ambiguous-join")

    def test_held_login_requires_authoritative_session(self):
        self.cuts["held"]["effects"]["login"]["after"]["state"] = None
        self.expect("held", "login")

    def test_missing_quiet_proofs(self):
        del self.cuts["quiet"]["ranges"]["admin"]
        self.expect("quiet", "incomplete-range")
        self.cuts["baseline"]["epoch"] = None
        self.expect("baseline", "epoch-reset")
        self.cuts["admin-only"]["ranges"]["user"]["pages"].pop()
        self.expect("admin-only", "incomplete-range")

    def test_tied_cursor_does_not_repeat_or_advance(self):
        for stream in replay.STREAMS:
            pages = self.cuts["paged"]["ranges"][stream]["pages"]
            repeated = next(
                (left, right)
                for left, right in itertools.pairwise(pages)
                if left and right and left[-1]["time"] == right[0]["time"]
            )
            original = repeated[1][0]
            repeated[1][0] = repeated[0][-1]
            self.expect("paged", "unresolved-tie")
            repeated[1][0] = original

    def test_projection_and_rollback(self):
        self.cuts["released"]["ranges"]["admin"]["pages"][0][0]["actor"] = False
        self.expect("released", "projection")
        self.cuts["admin-only"]["rollback"][1] = "in progress"
        self.expect("admin-only", "rollback-proof")

    def test_admin_details_required_at_first_seal(self):
        self.cuts["released"]["ranges"]["admin"]["pages"][0][0]["details"] = False
        self.expect("released", "projection")

    def test_retained_loss_with_and_without_committed_join(self):
        cut = self.cuts["missing"]
        (join,) = (row for row in cut["joins"] if row[1] == "contradiction")
        self.expect("missing", "coverage-failure")
        cut["joins"].remove(join)
        self.expect("missing", "coverage-failure")

    def test_refusals_are_independent(self):
        # Undo each individual fault. Every repaired observation must prove
        # the same generation, including the final unsealed removal.
        control = self.cuts["reset"]
        control["epoch"] = self.packet["scope"]["epoch"]
        scope = self.packet["scope"]
        expected = replay.decide(scope, control, control["seals"])
        self.assertEqual(expected["frontier"], [8, 8])
        for label, op in (
            ("missing", "contradiction"),
            ("bypass", None),
            ("changed", "remove"),
            ("retention", "remove"),
        ):
            with self.subTest(label=label):
                cut = self.cuts[label]
                stream = "user" if label == "bypass" else "admin"
                self.assertEqual(
                    [e for e in replay.flatten(cut) if e["op"] != op],
                    [e for e in replay.flatten(control) if e["op"] != op],
                )
                cut["ranges"][stream] = control["ranges"][stream]
                self.assertEqual(replay.decide(scope, cut, cut["seals"]), expected)

    def test_registration_age_and_witness(self):
        self.cuts["released"]["entries"][-1]["started"] += 1
        self.expect("released", "entry-proof")
        self.cuts["admin-only"]["effects"]["readd"]["reverses"] = "no-change"
        self.expect("admin-only", "unwitnessed-reversal")

    def test_generation_and_unregistered_effect(self):
        self.cuts["released"]["operations"][0]["generation"] += 1
        self.expect("released", "entry-proof")
        self.cuts["quiet"]["changes"].append(self.cuts["quiet"]["changes"][0])
        self.expect("quiet", "unregistered-effect")

    def test_refuse_target_before_opening_any_connection(self):
        import fixture

        for key in (
            "KC_DB_URL",
            "KEYCLOAK_URL",
            "PGHOST",
            "PGHOSTADDR",
            "DOCKER_HOST",
            "KC_REALM",
        ):
            with (
                patch.dict(os.environ, {key: "existing-realm"}),
                patch.object(fixture, "docker") as command,
            ):
                with (
                    self.assertRaisesRegex(ValueError, "target-override"),
                    fixture.components(),
                ):
                    self.fail("foreign target")
                command.assert_not_called()

    def test_same_kind_events_cannot_swap_operations(self):
        cut = self.cuts["paged"]
        swap = {"tie-a": "tie-c", "tie-c": "tie-a"}
        for page in cut["ranges"]["admin"]["pages"]:
            for event in page:
                event["op"] = swap.get(event["op"], event["op"])
        for join in cut["joins"]:
            join[1] = swap.get(join[1], join[1])
        self.expect("paged", "event-transaction")

    def test_swapping_native_ids_in_join_table_cannot_seal(self):
        cut = self.cuts["paged"]
        a, b = [row for row in cut["joins"] if row[1] in ("tie-a", "tie-c")]
        a[1:], b[1:] = b[1:], a[1:]
        by_native = {native: op for native, op, _ in cut["joins"]}
        for event in itertools.chain.from_iterable(cut["ranges"]["admin"]["pages"]):
            event["op"] = by_native[event["native"]]
        self.expect("paged", "ambiguous-join")

    def test_login_error_must_commit_separately(self):
        cut = self.cuts["paged"]
        error = next(o for o in cut["operations"] if o["op"] == "error")
        error["loginRequestTx"] = next(
            e for e in replay.flatten(cut) if e["op"] == "error"
        )["tx"]
        self.expect("paged", "error-transaction")

    def test_lost_create_acknowledgements(self):
        for fail_at in (1, 2, 3):
            with self.subTest(fail_at=fail_at):
                self.check_lost_create(fail_at)

    def check_lost_create(self, fail_at):
        import fixture

        owned = {"container": [], "network": []}
        labels = set()
        checked = []

        def simulate(*args, data=None):
            if "create" in args:
                resource = "network" if args[0] == "network" else "container"
                labels.add(args[args.index("--label") + 1])
                identifier = (
                    "network" if resource == "network" else str(len(owned["container"]))
                )
                owned[resource].append(identifier)
                if sum(map(len, owned.values())) == fail_at:
                    raise TimeoutError("lost-response")
                return identifier
            if args[0] == "inspect":
                return fixture.PG.split("@")[1]
            if args[1] == "ls":
                self.assertIn(args[-1].removeprefix("label="), labels)
                if not owned[args[0]]:
                    checked.append(args[0])
                return "\n".join(owned[args[0]])
            resource = "network" if args[0] == "network" else "container"
            self.assertEqual(list(args[2:]), owned[resource])
            owned[resource].clear()

        with (
            patch.object(fixture, "docker", side_effect=simulate),
            self.assertRaisesRegex(TimeoutError, "lost-response"),
            fixture.components(),
        ):
            self.fail("unexpected setup completion")
        self.assertEqual(len(labels), 1)
        self.assertEqual(set(checked), set(owned))
        self.assertFalse(any(owned.values()))

    def test_comparison_if_supplied(self):
        if not (other := os.getenv("SECOND_LEDGER")):
            return
        fresh = json.loads(Path(other).read_bytes())
        self.assertNotEqual(fresh["scope"]["realm"], self.packet["scope"]["realm"])
        self.assertNotEqual(fresh["scope"]["epoch"], self.packet["scope"]["epoch"])
        self.assertEqual(
            fresh["inventory"]["provider"], self.packet["inventory"]["provider"]
        )
        self.assertEqual(fresh["hooks"], self.packet["hooks"])
        control = next(s for s in fresh["cuts"] if s["label"] == "baseline")
        self.assertEqual(control["changes"], [])
        self.assertEqual(control["decision"]["status"], "closed")
        reversal = self.cuts["admin-only"]
        self.assertEqual(
            [w["state"] for w in fresh["baselineMembership"]],
            [
                reversal["entries"][0]["before"]["state"],
                reversal["effects"]["readd"]["after"]["state"],
            ],
        )
        self.assertFalse(reversal["effects"]["remove"]["after"]["state"])

        def timeline(packet):
            return [(d["status"], d["frontier"]) for d in replay.replay(packet)]

        self.assertEqual(timeline(self.packet), timeline(fresh))
