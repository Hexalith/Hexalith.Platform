"""Test the signed stage shape against a local, non-networked fake crictl."""

import copy
import json
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest

from whisker_inspect_projection import CRI_MARKER, LABEL_KEYS, render_inspection, verified_pid


CONTAINER_ID = "a" * 64
WORKLOAD = {"historicalContainerID": "containerd://" + CONTAINER_ID,
            "containerName": "whisker-backend", "name": "whisker-synthetic",
            "namespace": "calico-system", "uid": "a0b1c2d3-1234-5678-9876-123456789012"}
BIG = "ignored-field-value-" * 3000


def inspection():
    return {
        "status": {
            "id": CONTAINER_ID,
            "metadata": {"attempt": 0, "name": WORKLOAD["containerName"]},
            "state": "CONTAINER_RUNNING",
            "labels": {**{k: WORKLOAD[v] for k, v in LABEL_KEYS.items()}, "fixture.label": BIG},
            "mounts": [{"containerPath": "/fixture", "hostPath": "not-retained"}]
        },
        "info": {
            "sandboxID": "not-retained", "pid": 123,
            "config": {"pid": 777, "securityContext": {"labels": {"name": "not-retained"}, "deep": BIG}},
        },
    }


def indented(doc):
    return (json.dumps(doc, indent=2) + "\n").encode()


class InspectProjectionTests(unittest.TestCase):
    def invoke(self, payload, result=0):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "response").write_bytes(payload)
            tool = root / "crictl"
            tool.write_text(
                f"#!/bin/sh\n"
                f"[ \"$*\" = '--config /dev/null --runtime-endpoint unix:///run/containerd/containerd.sock "
                f"--timeout 2s inspect -o json {CONTAINER_ID}' ] || exit 90\n"
                f"printf 'inspect\\n' >> {shlex.quote(str(root / 'calls'))}\n"
                f"cat {shlex.quote(str(root / 'response'))}\n"
                f"exit {result}\n", encoding="utf-8",
            )
            tool.chmod(0o700)
            stage = render_inspection(CONTAINER_ID).replace("/usr/bin/crictl", shlex.quote(str(tool)))
            r = subprocess.run(["/bin/sh", "-s"], input=stage.encode(), capture_output=True, timeout=5)
            self.assertEqual("inspect\n", (root / "calls").read_text(encoding="utf-8"))
            return r

    def test_oversize_inspection_yields_compact_identity_projection(self):
        src = indented(inspection())
        self.assertGreater(len(src), 16_384)
        r = self.invoke(src)
        self.assertEqual((r.returncode, r.stderr), (0, b""))
        projected = r.stdout.removesuffix(CRI_MARKER)
        self.assertEqual(r.stdout, projected + CRI_MARKER)
        self.assertLess(len(r.stdout), 512)
        self.assertNotIn(b"ignored-field", r.stdout)
        self.assertEqual(123, verified_pid(projected, WORKLOAD))

    def test_truncation_duplicate_required_key_missing_fields_or_cri_error_emit_no_marker(self):
        good = indented(inspection())
        examples = (
            (good[:-21], 0),
            (good.replace(b'    "pid": 123,', b'    "pid": 999,\n    "pid": 123,'), 0),
            (good.replace(b'    "id": "', b'    "unexpected_key": "'), 0),
            (good.replace(b'      "name": "whisker-backend"', b'      "name": "whisker-backend",\n      "name": "duplicate"'), 0),
            (good.replace(b'      "io.kubernetes.pod.uid": ', b'      "irrelevant.uid": '), 0),
            (good.replace(b'    "pid": 123,', b'    "pid": "123",'), 0),
            (good.replace(b'    "pid": 123,', b'    "pid": 1.25,'), 0),
            (good.replace(b'    "pid": 123,', b'    "pid": 0,'), 0),
            (good.replace(b'    "pid": 123,', b'    "pid": 0123,'), 0),
            (good.replace(b'      "name": "whisker-backend"', b'      "name": "whisker"backend"'), 0),
            (good.replace(b'      "name": "whisker-backend"', b'      "name": "whisker\\backend"'), 0),
            (good.replace(b'    "id": "', b' "one_space": 1,\n    "id": "'), 0),
            (good.replace(b'    "id": "', b'   "three_space": 1,\n    "id": "'), 0),
            (good, 1),
            (good.replace(b'ignored-field-value-', b'x' * 24_000, 50), 0),
        )
        for idx, (raw, exit_status) in enumerate(examples):
            with self.subTest(case=idx):
                r = self.invoke(raw, exit_status)
                self.assertNotEqual(0, r.returncode)
                self.assertEqual(b"", r.stdout)

    def test_client_rejects_mismatches_duplicate_keys_malformed_frames_and_bad_pid(self):
        r = self.invoke(indented(inspection()))
        doc = json.loads(r.stdout.removesuffix(CRI_MARKER))
        bad = []
        for key in ("id", "state"):
            altered = copy.deepcopy(doc)
            altered["status"][key] = "incorrect"
            bad.append(altered)
        for key in LABEL_KEYS:
            altered = copy.deepcopy(doc)
            altered["status"]["labels"][key] = "wrong-label"
            bad.append(altered)
        altered = copy.deepcopy(doc)
        altered["status"]["metadata"]["name"] = "wrong-container-name"
        bad.append(altered)
        for pid in (0, -1, 2147483648, True, "123", 1.5):
            altered = copy.deepcopy(doc)
            altered["info"]["pid"] = pid
            bad.append(altered)
        for altered in bad:
            with self.assertRaises(ValueError):
                verified_pid((json.dumps(altered) + "\n").encode(), WORKLOAD)
        for bad_raw in (b'{"status":{},"status":{},"info":{"pid":123}}\n',
                        r.stdout, r.stdout.removesuffix(CRI_MARKER)[:-1],
                        r.stdout.removesuffix(CRI_MARKER).replace(b"\n", b"\r\n")):
            with self.assertRaises(ValueError):
                verified_pid(bad_raw, WORKLOAD)
        projected = r.stdout.removesuffix(CRI_MARKER)
        for bad_cid in (CONTAINER_ID, "cri-o://" + CONTAINER_ID, "containerd://" + "g" * 64, "containerd://abc", 123):
            bad_workload = {**WORKLOAD, "historicalContainerID": bad_cid}
            with self.subTest(bad_cid=bad_cid):
                with self.assertRaises(ValueError):
                    verified_pid(projected, bad_workload)
