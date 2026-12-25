"""Offline checks for the disposable rehearsal guardrails. No Docker or HTTP."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import lab


class RehearsalTests(unittest.TestCase):
    def test_exact_inputs_are_local_and_separate(self):
        requests = {name: json.loads(lab.checked(lab.ROOT / "requests" / name, digest))
                    for name, digest in lab.REQUESTS.items()}
        seed = requests["seed.json"]
        self.assertEqual("hexalith-staging", seed["realm"])
        self.assertEqual(f"https://{lab.HOST}:{lab.PORTS[0]}", seed["attributes"]["frontendUrl"])
        self.assertFalse(seed["enabled"] or seed["registrationAllowed"])
        self.assertEqual({"account", "account-console", "admin-cli", "broker", "security-admin-console"},
                         {client["clientId"] for client in seed["clients"]})
        self.assertTrue(all(not client["enabled"] for client in seed["clients"]))
        manager = requests["manager.json"]
        self.assertEqual("platform-staging-manager", manager["clientId"])
        self.assertNotIn("secret", manager)
        self.assertEqual({"enabled": True}, requests["enable.json"])

    def test_one_extra_byte_stops_before_docker(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(lab, "docker") as docker:
            seed = Path(temp) / "requests/seed.json"
            seed.parent.mkdir()
            seed.write_bytes((lab.ROOT / "requests/seed.json").read_bytes() + b"\n")
            with patch.object(lab, "ROOT", Path(temp)), self.assertRaises(RuntimeError):
                lab.preflight()
            docker.assert_not_called()

    def test_only_local_docker_and_explicit_job_environment(self):
        with patch("subprocess.run") as run:
            run.return_value.returncode = 0
            lab.docker("image", "inspect", lab.KEYCLOAK)
            args, kwargs = run.call_args
            self.assertEqual(["docker", "--host", "unix:///var/run/docker.sock"], args[0][:3])
            self.assertEqual({"PATH", "DOCKER_CONFIG"}, set(kwargs["env"]))

    def test_relay_has_only_loopback_publications_and_no_tls_secrets(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(lab, "docker") as docker:
            docker.side_effect = ["", "relay", "127.0.0.1:18443", "127.0.0.1:18444"]
            lab.publish(Path(temp), "lab", "label", ["first", "second"])
            args = docker.call_args_list[1].args
            self.assertEqual(["127.0.0.1:18443:18443", "127.0.0.1:18444:18444"],
                             [args[i+1] for i, flag in enumerate(args) if flag == "--publish"])
            self.assertEqual([f"{temp}/tcp.toml:/tcp.toml:ro"],
                             [args[i+1] for i, flag in enumerate(args) if flag == "--volume"])

    def test_cleanup_targets_only_owned_ids(self):
        with patch.object(lab, "docker") as docker:
            docker.side_effect = ["one\ntwo", "", "private\nlocal", "", "", ""]
            lab.cleanup("hexalith.rehearsal=unique")
            calls = [call.args for call in docker.call_args_list]
            self.assertTrue(all(args[-1] == "label=hexalith.rehearsal=unique" for args in calls if args[1] == "ls"))
            self.assertEqual([("container", "rm", "-f", "-v", "one", "two"),
                              ("network", "rm", "private", "local")], [args for args in calls if args[1] == "rm"])

    def test_uncertain_cleanup_is_not_success(self):
        with patch.object(lab, "docker", side_effect=["", "", "leftover"]):
            with self.assertRaises(RuntimeError):
                lab.cleanup("hexalith.rehearsal=unique")
