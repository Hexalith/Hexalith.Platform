import datetime as dt
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import rancher_anonymous_access_capture as access


class AnonymousAccessCaptureTests(unittest.TestCase):
    def setUp(self):
        self.end = access.native.timestamp() + dt.timedelta(minutes=1)

    def test_exact_conditional_gets_keep_receipts_in_order(self):
        events = []

        def get(path, timeout):
            events.append(("get", path))
            self.assertLessEqual(timeout, 8)
            return (401, "application/json", None, b"{}") if path != "/" else (302, None, "/dashboard/", b"")

        def keep(i, rec):
            self.assertEqual(rec["ordinal"], i)
            self.assertEqual(rec["method"], "GET")
            events.append(("readback", rec["path"]))

        result = access.collect(self.end, get, keep)
        self.assertEqual(events, [(step, path) for path in access.ROUTES for step in ("get", "readback")])
        self.assertEqual(result["/"]["classification"], "ui-response-only-no-authentication-tested")
        self.assertFalse(access.scope()["sendCredentials"] or access.scope()["followRedirects"])

    def test_unexpected_api_success_is_retained_and_stops_before_next_get(self):
        recorded = []

        def get(path, timeout):
            self.assertEqual(path, access.ROUTES[0])
            return 200, "application/json", None, b"{}"

        with self.assertRaisesRegex(ValueError, "protected-endpoint-did-not-deny"):
            access.collect(self.end, get, lambda i, rec: recorded.append(rec))
        self.assertEqual(len(recorded), 1)
        self.assertEqual(recorded[0]["httpStatus"], 200)

    def test_receipt_failure_and_expired_window_do_not_progress(self):
        fetched = []

        def get(path, timeout):
            fetched.append(path)
            return 403, "application/json", None, b"{}"

        def failed(i, rec):
            raise OSError("readback failed")

        with self.assertRaisesRegex(OSError, "readback failed"):
            access.collect(self.end, get, failed)
        with self.assertRaisesRegex(ValueError, "approval-window-closed"):
            access.collect(access.native.timestamp(), get, failed)
        self.assertEqual(fetched, [access.ROUTES[0]])

    def test_api_redirect_is_not_followed_or_treated_as_denial(self):
        def get(path, timeout):
            self.assertEqual(path, access.ROUTES[0])
            return 302, None, "https://example.invalid/login", b""

        with self.assertRaisesRegex(ValueError, "protected-endpoint-did-not-deny"):
            access.collect(self.end, get, lambda i, rec: None)

    def test_unsigned_attempt_never_loads_live_inputs_or_fetches(self):
        with tempfile.TemporaryDirectory() as work:
            directory = Path(work).resolve() / "s428-rancher-anonymous-fixture"
            directory.mkdir(mode=0o700)
            approval = directory / "approval.json"
            approval.write_bytes(b"{}")
            approval.chmod(0o600)
            with (patch.object(access, "local_inputs") as inputs, patch.object(access, "fetch") as fetch):
                result = access.main(["execute", "--request-dir", str(directory), "--custody", "unused",
                                      "--age", "unused", "--ca", "unused"])
                self.assertEqual(result, 1)
                inputs.assert_not_called()
                fetch.assert_not_called()
                self.assertFalse((directory / "evidence").exists())


if __name__ == "__main__":
    unittest.main()
