"""Offline checks on retained observations plus optional second component capture."""

import itertools
import json
import os
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import MagicMock, patch

import fixture
import handoff
import reader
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

        handoff.verify(replay.digest(handoff.REPORT.read_bytes()))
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
        stream["jpaKeys"][0].append([secondary["time"], "z"])
        cut["joins"].append(
            ["z", secondary["op"], secondary["tx"], cut["realm"], "user"]
        )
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
                with self.assertRaises(ValueError):
                    replay.verify(file, replay.digest(file.read_bytes()))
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

    def test_witness_must_precede_next_request(self):
        admin = self.cuts["admin-only"]
        admin["effects"]["no-change"]["after"]["tx"] = admin["snapshotTx"] - 1
        self.expect("admin-only", "effect-order")
        paged = self.cuts["paged"]
        paged["effects"]["error"]["after"]["tx"] = next(
            r["before"]["tx"] for r in paged["entries"] if r["op"] == "again"
        )
        self.expect("paged", "effect-order")

    def test_generation_and_unregistered_effect(self):
        self.cuts["released"]["operations"][0]["generation"] += 1
        self.expect("released", "entry-proof")
        self.cuts["quiet"]["changes"].append(
            dict(
                self.cuts["quiet"]["changes"][0],
                tx=self.cuts["quiet"]["snapshotTx"] - 1,
            )
        )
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
            "KC_HOSTNAME",
            "PGSERVICE",
            "DATABASE_URL",
            "DOCKER_CONTEXT",
            "JAVA_TOOL_OPTIONS",
            "PGOPTIONS",
            "PGPORT",
            "DOCKER_CONFIG",
            "JDK_JAVA_OPTIONS",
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

    def test_event_settings_cannot_override_disposable_realm(self):
        for key in ("realm", "id"):
            profile = replay.load(fixture.BASE)
            profile["realmEventSettings"][key] = "existing-realm"
            with (
                self.subTest(key=key),
                patch.object(fixture, "BASE") as base,
                patch.object(fixture, "docker") as command,
            ):
                base.read_bytes.return_value = json.dumps(profile).encode()
                with self.assertRaisesRegex(ValueError, "target-override"), fixture.components():
                    self.fail("foreign realm")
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
        by_native = {native: op for native, op, *_ in cut["joins"]}
        for event in itertools.chain.from_iterable(cut["ranges"]["admin"]["pages"]):
            event["op"] = by_native[event["native"]]
        self.expect("paged", "ambiguous-join")

    def test_login_error_must_commit_separately(self):
        cut = self.cuts["paged"]
        error = next(o for o in cut["operations"] if o["op"] == "error")
        error["requestTx"] = next(e for e in replay.flatten(cut) if e["op"] == "error")[
            "tx"
        ]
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
            if args[0] in ("inspect", "image"):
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
            self.skipTest("SECOND_LEDGER absent")
        fresh = replay.load(Path(other))
        handoff.compare(self.packet, fresh)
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

    def test_strict_json(self):
        for raw in ('{"x":0,"x":1}', "NaN", "Infinity", "-Infinity", "1e999"):
            with self.assertRaises(ValueError):
                replay.parse(raw)
        with self.assertRaises(ValueError):
            replay.canonical(float("nan"))

    def test_hooks_and_scope_binding(self):
        for fault in ("duplicate", "wrong", "same", "invalid"):
            records = deepcopy(self.packet["hooks"])
            name, receipt = next(iter(records.items()))
            if fault == "wrong":
                records["other"] = records.pop(name)
            if fault == "same":
                receipt["loaded"] = receipt["original"]
            if fault == "invalid":
                receipt["loaded"] = "sha256:" + "z" * 64
            log = [
                "HX-HOOK " + key + " " + r["original"][7:] + " " + r["loaded"][7:]
                for key, r in records.items()
            ]
            if fault == "duplicate":
                log.append(log[0])
            with (
                patch.object(fixture, "docker", return_value="\n".join(log)),
                self.assertRaises(ValueError),
            ):
                fixture.hooks("fixture")
        packet = deepcopy(self.packet)
        next(iter(packet["hooks"].values()))["loaded"] = "sha256:" + "1" * 64
        with self.assertRaisesRegex(ValueError, "missing-hooks"):
            replay.replay(packet)
        packet["scope"]["hooks"] = replay.validate_hooks(packet["hooks"])
        with self.assertRaisesRegex(ValueError, "decision-drift"):
            replay.replay(packet)

    def test_snapshot_and_baseline_guards(self):
        cut = self.cuts["released"]
        for field, value, reason in (
            ("isolation", "read committed", "snapshot"),
            ("readonly", "off", "snapshot"),
            ("seals", [], "seal-readback"),
            ("realm", "other", "epoch-reset"),
            ("snapshotTx", True, "snapshot"),
            ("horizon", True, "snapshot"),
        ):
            result = replay.decide(
                self.packet["scope"], dict(cut, **{field: value}), cut["seals"]
            )
            self.assertEqual(result["status"], reason)
        for field, value in (
            ("epoch", None),
            ("baseline", True),
            ("realm", ""),
            ("realm", None),
        ):
            scope = dict(self.packet["scope"], **{field: value})
            result = replay.decide(scope, dict(cut, realm=scope["realm"]), cut["seals"])
            self.assertEqual(result["status"], "baseline")
        del cut["realm"]
        self.expect("released", "malformed")
        del self.cuts["admin-only"]["effects"]["readd"]["reverses"]
        self.expect("admin-only", "malformed")
        self.cuts["timeout"]["deadlineMs"] = 0
        self.expect("timeout", "deadline")
        self.cuts["held"]["operations"] = None
        self.expect("held", "malformed")

    def test_page_guards_independently(self):
        extent = self.cuts["paged"]["ranges"]["admin"]
        original = deepcopy(extent)
        for fault, reason in (
            ("jpa", "incomplete-range"),
            ("end", "incomplete-range"),
            ("oversize", "incomplete-range"),
            ("empty", "incomplete-range"),
            ("order", "unresolved-tie"),
            ("count", "unresolved-tie"),
            ("keys", "jpa-page-disagreement"),
        ):
            with self.subTest(fault=fault):
                extent.update(deepcopy(original))
                pages = extent["pages"]
                if fault == "jpa":
                    extent["jpaPagesMatched"] -= 1
                if fault == "end":
                    pages[-1] = pages[0]
                if fault == "oversize":
                    pages[0].append(pages[1].pop())
                if fault == "empty":
                    pages[-2].clear()
                if fault == "order":
                    pages[0].reverse()
                if fault == "count":
                    extent["count"] -= 1
                if fault == "keys":
                    extent["jpaKeys"][0].reverse()
                self.expect("paged", reason)
        self.cuts["baseline"]["ranges"]["user"]["count"] = False
        self.expect("baseline", "unresolved-tie")

    def test_entry_paths_and_generation(self):
        for field, value, reason in (
            ("path", "logout-post", "continuation"),
            ("generation", True, "entry-proof"),
            ("entered", 0, "entry-proof"),
        ):
            self.setUp()
            self.cuts["held"]["entries"][-1][field] = value
            self.expect("held", reason)
        self.setUp()
        self.cuts["held"]["entries"][-1]["before"]["tx"] = self.cuts["held"]["entries"][
            1
        ]["paused"]["tx"]
        self.expect("held", "continuation")
        self.cuts["released"]["operations"][0]["generation"] = 4
        self.expect("released", "wrong-generation")
        self.cuts["admin-only"]["entries"][4]["before"]["tx"] = self.cuts["admin-only"][
            "effects"
        ]["remove"]["after"]["tx"]
        self.expect("admin-only", "unwitnessed-reversal")
        self.cuts["deferred"]["entries"][-1]["paused"]["state"] = None
        self.expect("deferred", "entry-proof")

    def test_orphans_and_contradiction_precedence(self):
        held = self.cuts["held"]
        held["joins"].append(
            ["absent", "remove", held["blocked"][0], held["realm"], "admin"]
        )
        self.expect("held", "ambiguous-join")
        held["joins"].pop()
        held["ranges"]["user"] = deepcopy(self.cuts["baseline"]["ranges"]["user"])
        self.expect("held", "coverage-failure")
        missing = self.cuts["missing"]
        orphan = next(r for r in missing["joins"] if r[1] == "contradiction")
        orphan[2] = missing["snapshotTx"]
        self.expect("missing", "event-transaction")
        orphan[1] = "dangling"
        self.expect("missing", "ambiguous-join")
        cut = self.cuts["released"]
        for op in ("login", "no-change"):
            cut["joins"].append(["duplicate", op, 1, cut["realm"], "user"])
            self.expect("released", "ambiguous-join")
            cut["joins"].pop()
        cut["joins"][0][3] = "foreign"
        self.expect("released", "ambiguous-join")

    def test_session_change_requires_request_even_without_join_or_event(self):
        for label, op in (("released", "login"), ("deferred", "later-user")):
            with self.subTest(op=op):
                cut = self.cuts[label]
                cut["joins"] = [row for row in cut["joins"] if row[1] != op]
                cut["ranges"]["user"] = self.cuts[
                    "baseline" if op == "login" else "paged"
                ]["ranges"]["user"]
                self.expect(label, "coverage-failure")
                cut["changes"][-1]["tx"] -= 1
                self.expect(label, "session-transaction")

    def test_snapshot_cannot_overtake_next_request(self):
        packet = deepcopy(self.packet)
        released, admin = packet["cuts"][3:5]
        for marker in (admin["entries"][3]["before"]["tx"], admin["operations"][2]["tx"]):
            released["snapshotTx"] = marker
            with self.assertRaisesRegex(ValueError, "snapshot-enrollment"):
                replay.replay(packet)

    def test_report_hashes_replayed_buffers(self):
        for path in (LEDGER, handoff.SECOND):
            with self.subTest(path=path):
                raw = path.read_bytes()
                original = Path.read_bytes
                reads = []

                def replace_after_read(file):
                    if file == path:
                        reads.append(file)
                        return raw if len(reads) == 1 else raw + b" "
                    return original(file)

                with patch.object(Path, "read_bytes", replace_after_read):
                    _, report = handoff.review_inputs()
                self.assertEqual(reads, [path])
                digest = (report["ledgerDigest"] if path == LEDGER else
                          report["freshRebuild"]["disposableComparisonDigest"])
                self.assertEqual(digest, replay.digest(raw))

    def test_retained_build_requires_exact_sources_and_bytes(self):
        with patch.object(fixture, "sources", return_value={}):
            with self.assertRaisesRegex(fixture.Refusal, "provider-source"):
                fixture.retained_build()
        with (
            tempfile.TemporaryDirectory() as temp,
            patch.object(fixture, "retained_build", return_value={"agent": "wrong"}),
            patch.object(fixture, "docker") as docker,
            self.assertRaisesRegex(fixture.Refusal, "provider-artifact"),
        ):
            fixture.install_retained("unused", Path(temp))
        docker.assert_not_called()

    def test_pending_guards_and_transaction_splits(self):
        cut = self.cuts["released"]
        cut["blocked"] = [cut["snapshotTx"] - 1]
        self.expect("released", "pending-writer")
        cut["blocked"] = []
        cut["effects"]["login"]["status"] = None
        self.expect("released", "unresolved-timeout")
        cut["effects"]["login"]["status"] = 302
        cut["operations"][1]["requestTx"] += 1
        self.expect("released", "session-transaction")
        cut["operations"][1]["requestTx"] -= 1
        cut["changes"][1]["tx"] -= 1
        self.expect("released", "session-transaction")
        cut["changes"][1]["tx"] += 1
        event = cut["ranges"]["admin"]["pages"][0][0]
        event["tx"] = cut["changes"][0]["tx"]
        next(r for r in cut["joins"] if r[1] == "remove")[2] = event["tx"]
        self.expect("released", "membership-transaction")
        self.cuts["held"]["blocked"] = []
        self.expect("held", "unresolved-timeout")
        self.cuts["paged"]["operations"][8]["requestTx"] = None
        self.expect("paged", "request-transaction")
        self.cuts["admin-only"]["operations"][-1]["requestTx"] = 1
        self.expect("admin-only", "request-transaction")

    def test_effect_projection_types(self):
        for field, value in (
            ("actor", 1),
            ("client", 1),
            ("resource", 1),
            ("rowDigest", "sha256:" + "g" * 64),
            ("error", "other"),
        ):
            self.setUp()
            self.cuts["released"]["ranges"]["admin"]["pages"][0][0][field] = value
            self.expect("released", "projection")
        self.cuts["held"]["effects"]["extra"] = {}
        self.expect("held", "unregistered-effect")
        self.cuts["deferred"]["effects"]["later-user"]["after"]["tx"] = self.cuts[
            "deferred"
        ]["snapshotTx"]
        self.expect("deferred", "effect-order")
        self.cuts["baseline"]["rollback"] = [1, "aborted"]
        self.expect("baseline", "rollback-proof")

    def test_cross_cut_replay_refusals(self):
        for label, field, reason in (
            ("timeout", "blocked", "timeout-proof"),
            ("held", "age", "pending-age"),
            ("baseline", "baseline", "baseline-membership"),
            ("quiet", "snapshotTx", "snapshot-order"),
            ("paged", "interleave", "page-interleave"),
            ("retention", "fault", "fault-isolation"),
            ("changed", "changed", "changed-proof"),
            ("reset", "realm", "fixture-mismatch"),
            ("held", "deadline", "decision-drift"),
            ("released", "decision", "decision-drift"),
            ("quiet", "schema", "declarations"),
        ):
            with self.subTest(field=field):
                packet = deepcopy(self.packet)
                s = next(c for c in packet["cuts"] if c["label"] == label)
                if field == "blocked":
                    s["blocked"] = []
                elif field == "age":
                    s["pendingAgeMs"]["remove"] += 1
                elif field == "baseline":
                    packet["baselineMembership"][0]["state"] = False
                elif field == "snapshotTx":
                    s["snapshotTx"] = 1
                elif field == "interleave":
                    s["ranges"]["admin"]["interleave"]["concurrentCount"] += 1
                elif field == "fault":
                    s["joins"].pop()
                elif field == "changed":
                    s["ranges"]["admin"]["pages"][0][0]["actor"] = False
                elif field == "realm":
                    s["realm"] = "other"
                elif field == "deadline":
                    s["deadlineMs"] = 10
                elif field == "decision":
                    s["decision"]["seal"] = "unknown"
                else:
                    packet["schema"] = "other"
                with self.assertRaisesRegex(ValueError, reason):
                    replay.replay(packet)

    def test_scratch_and_output_before_contact(self):
        for tmp in ("", str(ROOT)):
            with (
                patch.dict(os.environ, TMPDIR=tmp),
                patch.object(fixture, "docker") as command,
            ):
                with (
                    self.assertRaisesRegex(ValueError, "private-scratch-required"),
                    fixture.components(),
                ):
                    self.fail()
                command.assert_not_called()
        with tempfile.TemporaryDirectory() as tmp:
            link = Path(tmp) / "hexalith-job.link"
            link.symlink_to(tmp)
            with (
                patch.dict(os.environ, TMPDIR=str(link)),
                self.assertRaisesRegex(ValueError, "private-scratch"),
            ):
                fixture.workspace()
            output = Path(tmp) / "out"
            fixture.publish(output, b"ok")
            with self.assertRaises(FileExistsError):
                fixture.publish(output, b"changed")
            self.assertEqual(output.read_bytes(), b"ok")
            for path in (output, Path(tmp) / "missing" / "out"):
                with (
                    patch.object(sys, "argv", ["fixture", "--output", str(path)]),
                    patch.object(fixture, "run") as run,
                ):
                    with self.assertRaisesRegex(ValueError, "output"):
                        fixture.main()
                    run.assert_not_called()

    def test_driver_scope(self):
        driver = object.__new__(fixture.Driver)
        driver.member = "http://127.0.0.1:123/admin/realms/x/users/u/groups/g"
        driver.oidc = "http://127.0.0.1:123/realms/x/protocol/openid-connect/"
        driver.witnessed = None
        driver.browser = MagicMock()
        for bad in ("../auth", "%2e%2e/auth", "auth#fragment", "auth/..", "auth/"):
            with self.assertRaisesRegex(ValueError, "foreign-target"):
                driver.submit("login", "login", "GET", driver.oidc + bad)
        with self.assertRaisesRegex(ValueError, "absence-required"):
            driver.submit("readd", "witnessed-re-add", "PUT", driver.member)
        with self.assertRaisesRegex(ValueError, "undeclared-operation"):
            driver.submit("login", "removal", "DELETE", driver.member)
        driver.browser.cookies = [MagicMock(domain="other")]
        with self.assertRaisesRegex(ValueError, "foreign-cookie"):
            driver.submit("login", "login", "GET", driver.oidc + "auth")
        for value in (
            "0.0.0.0:123",
            "127.0.0.1:65536",
            "127.0.0.1:0",
            "localhost:8080",
        ):
            with (
                patch.object(fixture, "docker", return_value=value),
                self.assertRaisesRegex(ValueError, "foreign-port"),
            ):
                fixture.port("owned", 8080)

    def test_transport_refusal_releases_request(self):
        driver = object.__new__(fixture.Driver)
        driver.member = "http://127.0.0.1/admin/realms/test/users/u/groups/g"
        driver.oidc = "http://127.0.0.1/realms/test/protocol/openid-connect/"
        driver.browser = driver.writer = MagicMock()
        driver.writer.refresh_at = 0
        driver.observe = MagicMock(return_value={"state": True, "tx": 1})
        driver.connect = MagicMock()
        driver.connect.return_value.__enter__.return_value.execute.return_value.fetchone.return_value = None
        driver.db = MagicMock()
        driver.pool = MagicMock()
        driver.pool.submit.return_value.result.side_effect = ConnectionError()
        with self.assertRaises(ConnectionError):
            driver.submit("remove", "removal", "DELETE", driver.member)
        driver.writer.refresh.assert_called_once()
        self.assertIn("released=true", driver.db.execute.call_args.args[0])
        driver.writer.request.side_effect = ConnectionError()
        with self.assertRaises(ConnectionError):
            driver.pool.submit.call_args.args[0]()
        self.assertIn("finished=true", driver.db.execute.call_args.args[0])

    def test_network_cleanup_after_container_error(self):
        with patch.object(
            fixture, "docker", side_effect=["c", OSError(), "n", "", ""]
        ) as docker:
            with self.assertRaisesRegex(ValueError, "cleanup-residue"):
                fixture.remove_owned("owner")
            self.assertEqual(docker.call_args_list[-2].args, ("network", "rm", "n"))

    def test_reader_protocol_and_budget(self):
        process = MagicMock()
        with (
            patch.object(reader.select, "select", return_value=([], [], [])),
            self.assertRaisesRegex(ValueError, "jpa-timeout"),
        ):
            reader.compare_keys(process, [])
        with (
            patch.object(reader.select, "select", return_value=([1], [], [])),
            patch.object(
                reader.os, "read", side_effect=[b"page 12:", b"YSAvYg==\n", b"page\n"]
            ),
        ):
            self.assertEqual(
                reader.compare_keys(process, [(12, "a /b")]), [(12, "a /b")]
            )
            with self.assertRaisesRegex(ValueError, "jpa-page-disagreement"):
                reader.compare_keys(process, [(12, "a /b")])
        db = MagicMock()
        db.execute.return_value.fetchone.return_value = (257,)
        with self.assertRaisesRegex(ValueError, "record-budget"):
            reader.read_stream(db, MagicMock(), "admin", reader.Aliases(), None)

    def test_extreme_aliases(self):
        for ids in (range(512), reversed(range(512))):
            aliases = reader.Aliases()
            ranks = {n: aliases.rank(f"~{n:03}") for n in ids}
            self.assertEqual(
                [ranks[i] for i in range(512)], sorted(set(ranks.values()))
            )
            self.assertEqual(aliases.rank("~000"), ranks[0])

    def test_report_and_preflight_refusals(self):
        expected = replay.digest(handoff.REPORT.read_bytes())
        with self.assertRaisesRegex(ValueError, "report-digest"):
            handoff.verify("wrong")
        with (
            patch.object(fixture, "sources", return_value={}),
            self.assertRaisesRegex(ValueError, "disk-source"),
        ):
            handoff.verify(expected)
        with (
            patch.object(handoff, "INDEX", LEDGER),
            self.assertRaisesRegex(ValueError, "index"),
        ):
            handoff.verify(expected)
        for key in (
            "runReady",
            "authorization",
            "freshRebuild",
            "baseRevision",
            "uncovered",
        ):
            raw = handoff.render(dict(self.report, **{key: "substitute"}))
            with (
                patch.object(handoff, "REPORT") as report,
                self.assertRaisesRegex(ValueError, "report$"),
            ):
                report.read_bytes.return_value = raw
                handoff.verify(replay.digest(raw))
        verify = handoff.preflight.verify_manifest
        for key, value, reason in (
            ("story414HoldsIntact", False, "preflight"),
            ("pinnedInputsVerified", 10, "preflight"),
            (
                "unresolvedBindings",
                [{"refusal": r, "reasons": []} for r in handoff.REFUSALS.values()],
                "handoff",
            ),
        ):

            def altered(*a, key=key, value=value, **kw):
                return dict(verify(*a, **kw), **{key: value})

            with (
                patch.object(handoff.preflight, "verify_manifest", side_effect=altered),
                self.assertRaisesRegex(ValueError, reason),
            ):
                handoff.handoff(self.packet, self.report)
        index = replay.load(handoff.INDEX)
        self.assertEqual(set(index["missingProof"]), handoff.OPEN)
        self.assertFalse(
            set(index["rows"]["5"]["evidence"][0]["covers"]) & handoff.OPEN
        )

    def test_comparison_integrity(self):
        for fault in ("realm", "epoch", "inventory", "hooks"):
            fresh = replay.load(handoff.SECOND)
            if fault == "inventory":
                fresh["inventory"]["version"] = "other"
            elif fault == "hooks":
                fresh["hooks"].popitem()
            else:
                fresh["scope"][fault] = self.packet["scope"][fault]
            with self.assertRaises(ValueError):
                handoff.compare(self.packet, fresh)

    def test_cli(self):
        for script, args, digest in (
            ("replay.py", [str(LEDGER)], self.expected),
            ("handoff.py", [], replay.digest(handoff.REPORT.read_bytes())),
        ):
            for expected, ok in ((digest, True), ("wrong", False)):
                result = subprocess.run(
                    [
                        sys.executable,
                        "-B",
                        str(ROOT / script),
                        *args,
                        "--expected-digest",
                        expected,
                    ],
                    capture_output=True,
                    check=False,
                )
                self.assertEqual(result.returncode == 0, ok)

    def test_matching_unrelated_wait_is_not_release(self):
        packet = deepcopy(self.packet)
        timeout, held = packet["cuts"][1:3]
        unrelated = timeout["blocked"][0] + 1
        self.assertLess(unrelated, timeout["snapshotTx"])
        for cut in (timeout, held):
            cut["blocked"] = [unrelated]
        with self.assertRaisesRegex(ValueError, "late-writer"):
            replay.replay(packet)

    def test_valid_but_different_inventory(self):
        other = replay.load(handoff.SECOND)
        other["inventory"]["version"] = "other"
        other["scope"]["inventory"] = replay.canonical(other["inventory"])
        seals = []
        for cut in other["cuts"]:
            cut["seals"] = deepcopy(seals)
            decision = replay.decide(other["scope"], cut, seals)
            cut["decision"] = decision
            if decision["seal"]:
                seals.append([cut["horizon"], decision["seal"]])
        replay.replay(other)
        with self.assertRaisesRegex(ValueError, "fresh-inventory"):
            handoff.compare(self.packet, other)

    def test_foreign_form_origins(self):
        driver = object.__new__(fixture.Driver)
        driver.member = "http://127.0.0.1:123/admin/realms/x/users/u/groups/g"
        driver.oidc = "http://127.0.0.1:123/realms/x/protocol/openid-connect/"
        driver.observe, driver.db, driver.pool = MagicMock(), MagicMock(), MagicMock()
        for origin in (
            "http://other.invalid:123",
            "https://127.0.0.1:123",
            "http://127.0.0.1:124",
        ):
            with self.assertRaisesRegex(ValueError, "foreign-target"):
                driver.submit(
                    "login",
                    "login-post",
                    "POST",
                    origin + "/realms/x/login-actions/authenticate",
                )
        driver.observe.assert_not_called()
        driver.db.execute.assert_not_called()
        driver.pool.submit.assert_not_called()

    def test_logout_refresh_scope_and_interval(self):
        for fault in ("target", "tx"):
            self.setUp()
            cut = self.cuts["paged"]
            post = next(r for r in cut["entries"] if r["path"] == "logout-post")
            index = next(
                i
                for i, c in enumerate(cut["changes"])
                if c["category"] == "session" and c["verb"] == "DELETE"
            )
            if cut["changes"][index - 1]["verb"] != "REFRESH":
                cut["changes"].insert(
                    index,
                    dict(
                        cut["changes"][index],
                        verb="REFRESH",
                        tx=post["before"]["tx"] - 1,
                    ),
                )
            update = next(c for c in cut["changes"] if c["verb"] == "REFRESH")
            update[fault] = "other" if fault == "target" else post["before"]["tx"]
            self.expect("paged", "logout-refresh")

    def test_isolated_fault_evidence(self):
        for label, field, reason in (
            ("reset", "seals", "seal-readback"),
            ("reset", "epoch", "reset-control"),
            ("timeout", "rollback", "timeout-proof"),
            ("bypass", "tx", "bypass-proof"),
            ("bypass", "rowDigest", "bypass-proof"),
        ):
            packet = deepcopy(self.packet)
            cut = next(c for c in packet["cuts"] if c["label"] == label)
            if field == "seals":
                cut[field].pop()
            elif field == "epoch":
                cut[field] = None
            elif field == "rollback":
                cut[field] = [1, "aborted"]
            else:
                cut["ranges"]["user"]["pages"][0][0][field] = cut["snapshotTx"]
            with self.assertRaisesRegex(ValueError, reason):
                replay.replay(packet)

    def test_publication_restores_previous_pair(self):
        with tempfile.TemporaryDirectory() as tmp:
            report, index = Path(tmp) / "report", Path(tmp) / "index"
            report.write_bytes(b"old")
            index.write_bytes(b"previous")
            with (
                patch.object(handoff, "EVIDENCE", Path(tmp)),
                patch.object(handoff, "REPORT", report),
                patch.object(handoff, "INDEX", index),
                patch.object(
                    handoff, "handoff", side_effect=ValueError("invalid-index")
                ),
                self.assertRaisesRegex(ValueError, "invalid-index"),
            ):
                handoff.publish()
            self.assertEqual(report.read_bytes(), b"old")
            self.assertEqual(index.read_bytes(), b"previous")
