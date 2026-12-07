import datetime as dt
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import rancher_management_capture as live
from test_rancher_management_inventory import MANAGEMENT_UID, capture


class ManagementCaptureTests(unittest.TestCase):
    def setUp(self):
        self.end = live.native.timestamp() + dt.timedelta(minutes=5)
        self.events = []

    def keep(self, filename, receipt):
        self.events.append(("readback", receipt["target"]))
        self.assertRegex(filename, r"^get-\d{3}\.json\.age$")
        self.assertEqual(receipt["method"], "GET")

    def fetch_records(self, records):
        rows = iter(records)

        def fetch(target, timeout, limit):
            _, expected, status, raw = next(rows)
            self.events.append(("fetch", target))
            self.assertEqual(expected, target)
            self.assertGreater(timeout, 0)
            self.assertLessEqual(timeout, 12)
            self.assertLessEqual(len(raw), limit)
            return status, raw

        return fetch

    def test_collection_drives_exact_paths_and_waits_for_each_readback(self):
        rows = capture(ready="plans.upgrade.cattle.io")
        result = live.collect(MANAGEMENT_UID, "fixture", "bound", self.end, self.fetch_records(rows), self.keep)
        self.assertEqual(result["requests"], len(rows))
        self.assertTrue(result["confirmedCrds"]["plans.upgrade.cattle.io"])
        self.assertEqual(self.events, [(phase, row[1]) for row in rows for phase in ("fetch", "readback")])

    def test_custody_and_identity_failure_prevent_second_get(self):
        rows = capture()[:1]
        with self.assertRaisesRegex(ValueError, "management-uid-mismatch"):
            live.collect("110d995b-1636-41f0-9140-c882a6fc97c1", "fixture", "bound", self.end,
                         self.fetch_records(rows), self.keep)
        self.assertEqual(len(self.events), 2)

        def refuse(filename, receipt):
            raise ValueError("readback-failed")

        self.events.clear()
        with self.assertRaisesRegex(ValueError, "readback-failed"):
            live.collect(MANAGEMENT_UID, "fixture", "bound", self.end, self.fetch_records(rows), refuse)
        self.assertEqual(len(self.events), 1)

    def test_past_window_and_overlong_read_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "inventory-time-budget-exhausted"):
            live.collect(MANAGEMENT_UID, "fixture", "bound", live.native.timestamp(),
                         self.fetch_records([]), self.keep)
        self.assertEqual(self.events, [])
        ticks = iter([0.0, 13.0])
        with self.assertRaisesRegex(ValueError, "inventory-read-outside-budget"):
            live.collect(MANAGEMENT_UID, "fixture", "bound", self.end, self.fetch_records(capture()[:1]),
                         self.keep, monotonic=lambda: next(ticks))
        self.assertEqual(len(self.events), 2)

    def test_oversize_response_does_not_store_partial_body_or_continue(self):
        stored = []

        def oversized(target, timeout, limit):
            self.assertEqual(target, live.inventory.IDENTITY_PATH)
            return 200, b"a" * (limit + 1)

        with patch.object(live.inventory, "RESPONSE_CAP", 32), self.assertRaisesRegex(ValueError, "budget-exhausted"):
            live.collect(MANAGEMENT_UID, "fixture", "bound", self.end, oversized,
                         lambda name, receipt: stored.append(receipt))
        self.assertEqual(len(stored), 1)
        self.assertNotIn("bodyBase64", stored[0])
        self.assertTrue(stored[0]["overLimit"])

    def test_missing_signature_stops_before_inputs_or_network(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work).resolve() / "s428-management-inventory-fixture"
            path.mkdir(mode=0o700)
            decision = path / "approval.json"
            decision.write_text("{}")
            decision.chmod(0o600)
            with (patch.object(live, "custody_inputs") as custody, patch.object(live.native, "wire_get") as fetch):
                result = live.main(["execute", "--request-dir", str(path), "--prior", "unused",
                                    "--custody", "unused", "--kubeconfig", "unused", "--age", "unused"])
                self.assertEqual(result, 1)
                custody.assert_not_called()
                fetch.assert_not_called()
                self.assertFalse((path / "evidence").exists())

    def test_claim_survives_stop_and_cannot_be_reused(self):
        with tempfile.TemporaryDirectory() as work:
            evidence = Path(work) / "evidence"
            packet = {"attemptId": "fixture", "scopeSha256": "scope", "custody": {},
                      "priorIdentity": {"uid": MANAGEMENT_UID}}
            validated = (packet, "decision", live.native.timestamp(), self.end, None, None, evidence)
            with (patch.object(live, "validate_request", return_value=validated),
                  patch.object(live.native, "store") as store,
                  patch.object(live, "collect", side_effect=ValueError("stop")) as collect):
                with self.assertRaisesRegex(ValueError, "stop"):
                    live.run(None)
                self.assertEqual([call.args[0].name for call in store.call_args_list],
                                 ["intent.json.age", "stopped.json.age"])
                with self.assertRaises(FileExistsError):
                    live.run(None)
                collect.assert_called_once()


if __name__ == "__main__":
    unittest.main()
