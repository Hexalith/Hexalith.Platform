import copy
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
from threading import Barrier, Event
import unittest

from common import Refused, database, encode
from exporter import generation_object
from harness import Components, PREFIX, Once, commit, finish, register, replay, run
from source import EffectReader, MembershipWitness, Producer, RetainedReader
from storage import Interrupted, ScopedPuts, Uncertain, create_immutable


HERE = Path(__file__).resolve().parent


class CandidateChecks(unittest.TestCase):
    def setUp(self):
        storage = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(storage)
        self.components = Components(self.path)
        self.producer = self.components.initialize()
        self.writer = self.components.exporter("first-writer")

    def login(self, operation="login-one", start=1, stamp=5, native=None):
        register(self.producer, operation, "login", start, operation)
        commit(self.producer, operation, "login", start + 1)
        finish(self.producer, operation, "login", stamp, native=native)

    def cut(self):
        return self.producer.seal(self.producer.rotate())

    def observe(self, at_ms):
        return self.components.monitor().tick(at_ms, self.components.reader(), self.components.versions())[1]

    def duplicate_version(self, key):
        with database(self.components.sink_db) as db:
            db.execute("""INSERT INTO versions(key, etag, body)
                SELECT key, etag, body FROM versions WHERE key = ? ORDER BY id DESC LIMIT 1""", (key,))

    def test_tied_keyset_pages_and_quiet_common_cut(self):
        for name in ("login-c", "login-a", "login-b", "login-d", "login-e"):
            self.login(name)
        cut = self.cut()
        evidence = self.components.reader().observe(0)
        pages = evidence["pages"]
        self.assertEqual(pages["admin"], [])
        self.assertEqual([[event["native"] for event in page] for page in pages["user"]],
                         [["login-a", "login-b"], ["login-c", "login-d"], ["login-e"]])
        self.assertEqual(cut["ranges"]["user"], {"count": 5, "first": [5, "login-a"], "last": [5, "login-e"]})
        self.writer.publish_next()
        first = self.observe(10)
        quiet = self.cut()
        self.assertEqual(quiet["ranges"], cut["ranges"])
        self.assertGreater(quiet["horizon"], cut["horizon"])
        self.writer.publish_next()
        following = self.observe(20)
        self.assertEqual(following["historicalHorizon"], 1)
        self.assertEqual(following["first"], first["first"])

    def test_unwitnessed_reversal_missing_event_and_unresolved_timeout_refuse(self):
        self.cut()
        self.writer.publish_next()
        self.assertEqual(self.observe(10)["verdict"], "available")
        register(self.producer, "remove-one", "remove", 11)
        self.producer.effect("remove-one", "committed", 12)
        with self.assertRaisesRegex(Refused, "reversal-removal-unwitnessed"):
            register(self.producer, "restore-one", "restore", 13, reverses="remove-one")
        MembershipWitness(self.producer.path).observe("remove-one", 13)
        self.producer.finish("remove-one")
        register(self.producer, "pending", "login", 14, "pending-session")
        horizon = self.producer.rotate()
        with self.assertRaisesRegex(Refused, "producer-pending"):
            self.producer.seal(horizon)
        with self.assertRaisesRegex(Refused, "effect-unresolved"):
            self.producer.finish("pending")
        self.producer.effect("pending", "rolled-back", 16)
        self.producer.finish("pending", [("user", "LOGIN_ERROR", "error-one", 16)])
        with self.assertRaisesRegex(Refused, "mandatory-event-mismatch"):
            self.producer.seal(horizon)
        self.assertEqual(self.observe(20)["historicalHorizon"], 0)

    def test_no_effect_and_known_rollback_close_without_fabricated_success(self):
        register(self.producer, "remove-one", "remove", 1)
        commit(self.producer, "remove-one", "remove", 2, stamp=4)
        register(self.producer, "remove-noop", "remove", 5)
        self.producer.effect("remove-noop", "no-effect", 6)
        self.producer.finish("remove-noop")
        register(self.producer, "login-error", "login", 7, "session-err")
        self.producer.effect("login-error", "rolled-back", 8)
        self.producer.finish("login-error", [("user", "LOGIN_ERROR", "error-one", 8)])
        cut = self.cut()
        self.assertEqual([cut["ranges"][stream]["count"] for stream in ("admin", "user")], [1, 1])
        self.writer.publish_next()
        self.assertEqual(self.observe(10)["verdict"], "available")

    def test_committed_reversal_cannot_link_to_an_already_reversed_removal(self):
        register(self.producer, "remove-first", "remove", 1)
        commit(self.producer, "remove-first", "remove", 2, stamp=3)
        register(self.producer, "restore-first", "restore", 4, reverses="remove-first")
        # A concurrent registration must also lose at commit if it obtains the link before the first reversal.
        register(self.producer, "restore-concurrent", "restore", 5, reverses="remove-first")
        commit(self.producer, "restore-first", "restore", 6, stamp=7)
        register(self.producer, "remove-second", "remove", 8)
        commit(self.producer, "remove-second", "remove", 9, stamp=10)
        with self.assertRaisesRegex(Refused, "removal-already-reversed"):
            self.producer.effect("restore-concurrent", "committed", 11)
        self.producer.effect("restore-concurrent", "rolled-back", 11)
        self.producer.finish("restore-concurrent", [("admin", "GROUP_MEMBERSHIP_CREATE_ERROR", "error", 11)])
        with self.assertRaisesRegex(Refused, "removal-already-reversed"):
            register(self.producer, "restore-second", "restore", 12, reverses="remove-first")
        register(self.producer, "restore-second", "restore", 12, reverses="remove-second")
        commit(self.producer, "restore-second", "restore", 13, stamp=14)
        self.cut()
        self.writer.publish_next()
        self.assertEqual(self.observe(20)["verdict"], "available")

    def test_duplicate_native_key_poison_survives_restart(self):
        self.login(native="same-native")
        with self.assertRaisesRegex(Refused, "ambiguous-source-key"):
            self.login("login-two", native="same-native")
        with self.assertRaisesRegex(Refused, "source-producer-bypass"):
            Producer(self.producer.path).rotate()

    def test_older_delayed_removal_blocks_new_login_across_generation_rotation(self):
        register(self.producer, "remove-one", "remove", 1)
        commit(self.producer, "remove-one", "remove", 2)
        first_horizon = self.producer.rotate()
        self.login(start=5, stamp=7)
        second_horizon = self.producer.rotate()
        with self.assertRaisesRegex(Refused, "producer-pending"):
            self.producer.seal(first_horizon)
        with self.assertRaisesRegex(Refused, "common-cut-open"):
            self.producer.seal(second_horizon)
        self.assertEqual(self.observe(10)["historicalHorizon"], -1)
        finish(Producer(self.producer.path), "remove-one", "remove", 4)
        for horizon in (first_horizon, second_horizon):
            self.producer.seal(horizon)
            self.writer.publish_next()
        observed = self.observe(20)
        self.assertEqual(observed["historicalHorizon"], 1)
        self.assertEqual({value["effectMs"] for value in observed["first"].values()}, {2, 6})

    def test_newer_generation_older_effect_blocks_login_and_keeps_original_pending_age(self):
        register(self.producer, "login-one", "login", 1, "session-one")
        earlier = self.producer.rotate()
        register(self.producer, "remove-one", "remove", 2)
        commit(self.producer, "remove-one", "remove", 3)
        commit(self.producer, "login-one", "login", 4, stamp=5)
        self.producer.seal(earlier)
        self.writer.publish_next()
        blocked = self.observe(10)
        self.assertEqual(blocked["reason"], "older-effect-pending")
        self.assertEqual(blocked["historicalHorizon"], -1)
        self.assertEqual(blocked["oldestPending"], {"operation": "remove-one", "generation": 1,
                                                     "startMs": 3, "ageMs": 7})
        missing = self.path / "missing.sqlite"
        _, outage = self.components.monitor().tick(20, RetainedReader(missing, EffectReader(missing)),
                                                    self.components.versions())
        self.assertEqual(outage["oldestPending"], {**blocked["oldestPending"], "ageMs": 17})
        finish(Producer(self.producer.path), "remove-one", "remove", 6)
        self.cut()
        self.writer.publish_next()
        caught_up = self.observe(30)
        self.assertEqual(caught_up["verdict"], "available")
        self.assertIsNone(caught_up["oldestPending"])
        self.assertEqual(caught_up["gaps"][-1]["oldestPending"], {**blocked["oldestPending"], "ageMs": 27})

    def test_open_effect_uses_pre_submit_bound_until_outcome_is_known(self):
        register(self.producer, "login-one", "login", 1, "session-one")
        earlier = self.producer.rotate()
        register(self.producer, "remove-one", "remove", 2)
        commit(self.producer, "login-one", "login", 4, stamp=5)
        self.producer.seal(earlier)
        self.writer.publish_next()
        blocked = self.observe(10)
        self.assertEqual(blocked["reason"], "older-effect-pending")
        self.assertEqual(blocked["oldestPending"]["startMs"], 2)
        commit(self.producer, "remove-one", "remove", 12)
        accepted = self.observe(20)
        self.assertEqual(accepted["verdict"], "available")
        self.assertEqual(accepted["oldestPending"], {**blocked["oldestPending"], "ageMs": 18})

    def test_accepted_cut_cannot_precede_a_required_membership_witness(self):
        register(self.producer, "remove-one", "remove", 1)
        self.producer.effect("remove-one", "committed", 2)
        MembershipWitness(self.producer.path).observe("remove-one", 100)
        finish(self.producer, "remove-one", "remove", 3)
        self.cut()
        self.writer.publish_next()
        early = self.observe(10)
        self.assertEqual(early["reason"], "source-clock-ahead")
        self.assertEqual(early["first"], {})
        self.assertEqual(self.observe(100)["verdict"], "available")

    def test_seal_and_rotation_serialize_with_an_open_event_transaction(self):
        register(self.producer, "login-one", "login", 1, "session-one")
        self.producer.effect("login-one", "committed", 2)
        finishing, contended, release = Event(), Event(), Event()

        def delayed_events():
            finishing.set()
            if not release.wait(5):
                raise TimeoutError("event transaction was not released")
            yield "user", "LOGIN", "login-one", 3

        def rotate_and_seal():
            # A zero-wait attempt demonstrates contention while the other component holds the write lock.
            with closing(sqlite3.connect(self.producer.path, timeout=0)) as connection:
                try:
                    connection.execute("BEGIN IMMEDIATE")
                except sqlite3.OperationalError as error:
                    if "locked" not in str(error):
                        raise
                    contended.set()
                else:
                    raise AssertionError("event write did not retain the transaction lock")
            cutter = Producer(self.producer.path)
            return cutter.seal(cutter.rotate())

        with ThreadPoolExecutor(max_workers=2) as pool:
            writer = pool.submit(Producer(self.producer.path).finish, "login-one", delayed_events())
            self.assertTrue(finishing.wait(5))
            cutter = pool.submit(rotate_and_seal)
            try:
                self.assertTrue(contended.wait(5))
                self.assertEqual(self.components.reader().status()["sealed"], -1)
                self.assertFalse(cutter.done())
            finally:
                release.set()
            writer.result()
            cut = cutter.result()
        self.assertEqual(cut["ranges"]["user"]["count"], 1)
        self.assertEqual(cut["ranges"]["admin"]["count"], 0)

    def test_source_retention_loss_and_reset_preserve_historical_frontier(self):
        self.login()
        self.cut()
        self.writer.publish_next()
        proved = self.observe(10)
        with database(self.producer.path) as db:
            db.execute("DELETE FROM events")
        rejected = self.observe(20)
        self.assertEqual(rejected["generation"], proved["generation"])
        self.assertEqual(rejected["verdict"], "unavailable")
        with self.assertRaises(Refused):
            self.writer.publish_next()
        with database(self.producer.path) as db:
            scope = self.components.reader().status()["scope"]
            db.execute("UPDATE barrier SET scope = ?", (encode({**scope, "epoch": "reset-epoch"}),))
        rejected = self.observe(30)
        self.assertEqual(rejected["reason"], "source-reset-or-retention-loss")
        self.assertEqual(rejected["generation"], proved["generation"])

    def test_restart_before_event_commit_and_after_checkpoint(self):
        self.login()
        self.cut()
        stop = Once(lambda phase, key: phase == "before" and key.startswith("events/"), Interrupted)
        stopped = self.components.exporter("stop-before-put", event_fault=stop)
        with self.assertRaises(Interrupted):
            stopped.publish_next()
        self.assertFalse(any(row["key"].startswith(PREFIX + "events/") for row in self.components.versions().inventory()))
        crash = Once(lambda boundary: boundary == "after-checkpoint", Interrupted)
        replacement = self.components.exporter("stop-after-head", boundary=crash)
        with self.assertRaises(Interrupted):
            replacement.publish_next()
        first = self.observe(10)
        self.cut()
        self.components.exporter("restart-after-head").publish_next()
        second = self.observe(20)
        self.assertEqual(first["historicalHorizon"], 0)
        self.assertEqual(second["historicalHorizon"], 1)
        self.assertEqual(second["first"], first["first"])

    def test_lost_head_ack_reconciles_exact_accepted_generation_after_takeover(self):
        self.login()
        self.cut()
        takeover = self.components.publisher()

        def lose_after_commit(phase, _):
            if phase == "after":
                takeover.takeover("later-owner")
                raise Uncertain("lost-head-ack")

        self.writer.publisher = self.components.publisher(lose_after_commit)
        published = self.writer.publish_next()
        self.assertEqual(self.observe(10)["generation"], published)
        with self.assertRaisesRegex(Refused, "stale-writer"):
            self.writer.publish_next()

    def test_stale_writer_cannot_publish_after_fenced_takeover(self):
        self.login()
        self.cut()

        def takeover(_):
            self.components.publisher().takeover("second-owner")

        self.writer.fault = takeover
        with self.assertRaisesRegex(Refused, "stale-writer"):
            self.writer.publish_next()
        self.assertEqual(self.observe(10)["reason"], "checkpoint-behind-requested-cut")
        self.components.exporter("replacement").publish_next()
        self.assertEqual(self.observe(20)["verdict"], "available")

    def test_concurrent_takeovers_have_one_conditional_head_winner(self):
        rendezvous = Barrier(2, timeout=5)

        def wait_before_put(phase, _):
            if phase == "before":
                rendezvous.wait()

        def takeover(owner):
            try:
                return self.components.publisher(wait_before_put).takeover(owner)
            except Uncertain:
                return None

        with ThreadPoolExecutor(max_workers=2) as pool:
            fences = list(pool.map(takeover, ("concurrent-left", "concurrent-right")))
        winners = [fence for fence in fences if fence]
        self.assertEqual(len(winners), 1)
        self.assertEqual(self.components.publisher().history()[-1][1]["fence"], winners[0])

    def test_takeover_between_old_publishers_head_read_and_conditional_put(self):
        self.login()
        self.cut()
        successor = self.components.publisher()

        def intervene(phase, _):
            if phase == "before":
                successor.takeover("intervening-owner")

        self.writer.publisher = self.components.publisher(intervene)
        with self.assertRaisesRegex(Uncertain, "head-update-unresolved"):
            self.writer.publish_next()
        history = successor.history()
        self.assertEqual(history[-1][1]["fence"]["owner"], "intervening-owner")
        self.assertTrue(all(head["generation"] is None for _, head in history))
        self.assertEqual(self.observe(10)["reason"], "checkpoint-behind-requested-cut")
        self.components.exporter("after-intervention").publish_next()
        self.assertEqual(self.observe(20)["verdict"], "available")

    def test_first_publication_cannot_bind_a_reset_source(self):
        with database(self.producer.path) as db:
            scope = self.components.reader().status()["scope"]
            db.execute("UPDATE barrier SET scope = ?", (encode({**scope, "epoch": "unexpected-epoch"}),))
        self.cut()
        with self.assertRaisesRegex(Refused, "checkpoint-cut-mismatch"):
            self.writer.publish_next()
        self.assertEqual(self.observe(10)["reason"], "source-reset-or-retention-loss")

    def test_observer_rejects_rollback_of_a_takeover_at_the_same_generation(self):
        self.login()
        self.cut()
        self.writer.publish_next()
        first = self.observe(10)
        publisher = self.components.publisher()
        publisher.takeover("later-owner")
        second = self.observe(20)
        self.assertEqual(second["generation"], first["generation"])
        self.assertNotEqual(second["head"], first["head"])
        with database(self.components.sink_db) as db:
            db.execute("DELETE FROM versions WHERE id = ?", (second["head"]["version"],))
        refused = self.observe(30)
        self.assertEqual(refused["reason"], "accepted-head-regressed")
        self.assertEqual(refused["head"], second["head"])

    def test_publisher_recovery_refuses_listed_head_version_outside_ancestry(self):
        self.components.publisher().takeover("second-owner")
        self.duplicate_version(PREFIX + "head.json")
        with self.assertRaisesRegex(Refused, "head-version-unexplained"):
            self.components.publisher().takeover("third-owner")

    def assert_duplicate_blocks_publish(self, segment):
        self.login()
        self.cut()

        def duplicate(_):
            entry = next(row for row in self.components.versions().inventory() if segment in row["key"])
            self.duplicate_version(entry["key"])

        self.writer.fault = duplicate
        with self.assertRaisesRegex(Refused, "immutable-version-conflict"):
            self.writer.publish_next()
        self.assertIsNone(self.writer.publisher.history()[-1][1]["generation"])

    def test_publisher_refuses_duplicate_exact_member_versions(self):
        self.assert_duplicate_blocks_publish("/events/")

    def test_publisher_refuses_duplicate_exact_generation_versions(self):
        self.assert_duplicate_blocks_publish("/generations/")

    def test_publisher_refuses_wrong_checkpoint_version(self):
        self.login()
        self.cut()
        head, body = self.writer.publisher.history()[-1]
        cut, events = self.components.reader().prove(0)
        key = next(iter(events))
        archive = ScopedPuts(self.components.sink_db, PREFIX)
        real = create_immutable(self.components.versions(), archive, PREFIX + f"events/{key}.json", encode(events[key]))
        generation = {"preparedAt": head.reference(), "fence": self.writer.fence, "predecessor": None,
                      "cut": cut, "members": {key: {**real, "version": "missing-version"}}}
        payload = encode(generation)
        ref = create_immutable(self.components.versions(), archive, generation_object(PREFIX, payload), payload)
        with self.assertRaisesRegex(Refused, "exact-version-mismatch"):
            self.writer.publisher.publish(self.writer.fence, body["generation"], ref)
        self.assertEqual(self.writer.publisher.history()[-1][0], head)

    def test_observer_refuses_lost_exact_version_even_with_identical_latest_bytes(self):
        self.login()
        self.cut()
        published = self.writer.publish_next()
        old = next(row for row in self.components.versions().inventory() if "/events/" in row["key"])
        version = self.components.versions().get(old["key"], version=old["version"])
        self.assertEqual(self.observe(10)["generation"], published)
        with database(self.components.sink_db) as db:
            db.execute("DELETE FROM versions WHERE id = ?", (old["version"],))
            db.execute("INSERT INTO versions(key, etag, body) VALUES(?, ?, ?)",
                       (old["key"], old["etag"], version.body))
        self.assertEqual(self.observe(20)["reason"], "exact-version-mismatch")
        self.assertEqual(self.observe(30)["generation"], published)

    def test_observer_refuses_delete_marker(self):
        self.login()
        self.cut()
        self.writer.publish_next()
        key = next(row["key"] for row in self.components.versions().inventory() if "/events/" in row["key"])
        with database(self.components.sink_db) as db:
            db.execute("INSERT INTO versions(key, etag, body) VALUES(?, 'deleted', NULL)", (key,))
        self.assertEqual(self.observe(10)["reason"], "unexplained-object-version")

    def test_independent_observer_detects_unexplained_objects_and_enforces_scope(self):
        self.login()
        self.cut()
        self.writer.publish_next()
        first = self.observe(10)
        with self.assertRaisesRegex(Refused, "object-out-of-scope"):
            self.components.versions().get("hx419/other/attempt/head.json")
        self.assertFalse(hasattr(self.components.versions(), "put"))
        self.assertFalse(hasattr(self.components.reader(), "register"))
        with self.assertRaisesRegex(Refused, "immutable-writer-scope"):
            ScopedPuts(self.components.sink_db, PREFIX).put(PREFIX + "head.json", b"{}", if_none_match="*")
        writer = ScopedPuts(self.components.sink_db, PREFIX)
        writer.put(PREFIX + "events/unexplained.json", b"{}", if_none_match="*")
        second = self.observe(20)
        self.assertEqual(second["reason"], "unexplained-object-version")
        self.assertEqual(second["generation"], first["generation"])

    def test_retained_evidence_replays_and_catches_tampered_version(self):
        generated_dir = self.path / "scenario"
        generated_dir.mkdir()
        evidence = run(generated_dir)
        retained = json.loads((HERE / "evidence" / "observations.json").read_bytes())
        self.assertEqual(evidence, retained)
        self.assertEqual(replay(retained, self.path / "replay.sqlite"), 7)
        verdicts = [sample["verdict"] for sample in evidence["samples"]]
        self.assertEqual([verdict["verdict"] for verdict in verdicts],
                         ["available", "unavailable", "unavailable", "available",
                          "unavailable", "available", "available"])
        ages = verdicts[3]["first"]
        self.assertEqual(next(value for value in ages.values() if value["effectMs"] == 12)["ageMs"], 28)
        self.assertEqual(verdicts[-1]["gaps"],
                         [{"startMs": 20, "endMs": 40, "verdict": "inconclusive",
                           "oldestPending": {"operation": "remove-one", "generation": 1, "startMs": 12, "ageMs": 28}},
                          {"startMs": 50, "endMs": 60, "verdict": "inconclusive",
                           "oldestPending": {"operation": "login-three", "generation": 2, "startMs": 27, "ageMs": 33}}])
        changed = copy.deepcopy(retained)
        observation = changed["samples"][3]["observation"]
        event = next(i for i, row in enumerate(observation["inventory"]) if "/events/" in row["key"])
        observation["exact"][event] = "{}"
        with self.assertRaisesRegex(Refused, "synthetic-replay-diverged"):
            replay(changed, self.path / "replay-tampered.sqlite")

    def test_replay_rejects_empty_samples_and_missing_fault_records(self):
        evidence = json.loads((HERE / "evidence" / "observations.json").read_bytes())
        with self.assertRaisesRegex(Refused, "offline-sample-evidence-invalid"):
            replay({**evidence, "samples": []}, self.path / "no-samples.sqlite")
        for fault in evidence["faults"]:
            with self.subTest(fault=fault):
                changed = {**evidence, "faults": {key: value for key, value in evidence["faults"].items() if key != fault}}
                with self.assertRaisesRegex(Refused, "offline-fault-evidence-invalid"):
                    replay(changed, self.path / "missing-fault.sqlite")


if __name__ == "__main__":
    unittest.main()
