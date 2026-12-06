"""Unit tests for Story 4.28 Stage P1 offline kubelet patcher and validator."""

from __future__ import annotations

import json
import pathlib
import tempfile
import unittest

import yaml

from stage_p1_kubelet import (
    EXPECTED_BOUND_PVC_COUNT,
    StageP1ValidationError,
    _main,
    apply_stage_p1_patch,
    parse_cpu_millicores,
    parse_go_duration_seconds,
    parse_memory_bytes,
    verify_node_postcheck,
)

BASELINE_KUBELET_YAML = """\
apiVersion: kubelet.config.k8s.io/v1beta1
kind: KubeletConfiguration
cgroupDriver: systemd
clusterDNS:
- 169.254.25.10
clusterDomain: cluster.local
kubeReserved:
  cpu: 200m
  memory: 250Mi
systemReserved:
  cpu: 200m
  memory: 250Mi
evictionHard:
  memory.available: 5%
  pid.available: 10%
evictionSoft:
  memory.available: 10%
evictionSoftGracePeriod:
  memory.available: 2m0s
"""


def _make_node(cpu: str, memory: str, *, ready: str = "True", disk_pressure: str = "False") -> dict:
    return {
        "metadata": {"name": "node1"},
        "status": {
            "allocatable": {"cpu": cpu, "memory": memory},
            "conditions": [
                {"type": "Ready", "status": ready},
                {"type": "MemoryPressure", "status": "False"},
                {"type": "DiskPressure", "status": disk_pressure},
                {"type": "PIDPressure", "status": "False"},
            ],
        },
    }


def _make_pvcs(count: int = EXPECTED_BOUND_PVC_COUNT) -> list[tuple[str, str, str, str]]:
    return [(f"ns-{i}", f"pvc-{i}", f"uid-{i}", f"pv-{i}") for i in range(count)]


class StageP1KubeletTests(unittest.TestCase):
    def test_parsers(self) -> None:
        self.assertEqual(parse_go_duration_seconds("2m"), 120)
        self.assertEqual(parse_go_duration_seconds("2m0s"), 120)
        self.assertEqual(parse_go_duration_seconds("5m"), 300)
        self.assertEqual(parse_cpu_millicores("31600m"), 31600)
        self.assertEqual(parse_cpu_millicores("31.6"), 31600)
        self.assertEqual(parse_cpu_millicores("25100m"), 25100)
        self.assertEqual(parse_memory_bytes("124665204Ki"), 124665204 * 1024)
        self.assertEqual(parse_memory_bytes("26250Mi"), 26250 * 1024 * 1024)

    def test_apply_patch_preserves_unrelated_fields_and_sets_exact_guardrails(self) -> None:
        rendered = apply_stage_p1_patch(
            BASELINE_KUBELET_YAML,
            nodefs_available_pct=78.5,
            nodefs_inodes_free_pct=92.0,
        )
        doc = yaml.safe_load(rendered)
        self.assertEqual(doc["cgroupDriver"], "systemd")
        self.assertEqual(doc["clusterDNS"], ["169.254.25.10"])
        self.assertEqual(doc["kubeReserved"], {"cpu": "200m", "memory": "250Mi"})
        self.assertEqual(doc["systemReserved"], {"cpu": "6700m", "memory": "26250Mi"})
        self.assertEqual(
            doc["evictionHard"],
            {
                "memory.available": "5%",
                "pid.available": "10%",
                "nodefs.available": "15%",
                "nodefs.inodesFree": "5%",
                "imagefs.available": "15%",
                "imagefs.inodesFree": "5%",
            },
        )
        self.assertEqual(
            doc["evictionSoft"],
            {"memory.available": "10%", "nodefs.available": "20%"},
        )
        self.assertEqual(
            doc["evictionSoftGracePeriod"],
            {"memory.available": "2m0s", "nodefs.available": "5m0s"},
        )

    def test_accepts_short_2m_grace_period_in_baseline(self) -> None:
        alt = BASELINE_KUBELET_YAML.replace("2m0s", "2m")
        rendered = apply_stage_p1_patch(alt, nodefs_available_pct=50.0, nodefs_inodes_free_pct=50.0)
        self.assertIn("nodefs.available: 5m0s", rendered)

    def test_rejects_low_disk_or_inode_headroom(self) -> None:
        with self.assertRaises(StageP1ValidationError):
            apply_stage_p1_patch(BASELINE_KUBELET_YAML, nodefs_available_pct=24.9, nodefs_inodes_free_pct=90.0)
        with self.assertRaises(StageP1ValidationError):
            apply_stage_p1_patch(BASELINE_KUBELET_YAML, nodefs_available_pct=80.0, nodefs_inodes_free_pct=14.9)

    def test_rejects_drifted_baseline(self) -> None:
        drifted = BASELINE_KUBELET_YAML.replace("memory: 250Mi", "memory: 500Mi", 1)
        with self.assertRaises(StageP1ValidationError):
            apply_stage_p1_patch(drifted, nodefs_available_pct=80.0, nodefs_inodes_free_pct=90.0)

    def test_rejects_system_reserved_enforcement_without_cgroup(self) -> None:
        trapped = BASELINE_KUBELET_YAML + "enforceNodeAllocatable:\n- pods\n- system-reserved\n"
        with self.assertRaises(StageP1ValidationError):
            apply_stage_p1_patch(trapped, nodefs_available_pct=80.0, nodefs_inodes_free_pct=90.0)

    def test_verify_node_postcheck_accepts_exact_delta_and_pvcs(self) -> None:
        pre_mem_ki = 124665204
        post_mem_ki = pre_mem_ki - (26000 * 1024)
        pre_node = _make_node("31600m", f"{pre_mem_ki}Ki")
        post_node = _make_node("25100m", f"{post_mem_ki}Ki")
        pvcs = _make_pvcs()
        summary = verify_node_postcheck(pre_node, post_node, pre_pvc_tuples=pvcs, post_pvc_tuples=list(reversed(pvcs)))
        self.assertEqual(summary["cpuDeltaMillicores"], -6500)
        self.assertEqual(summary["memoryDeltaBytes"], -26000 * 1024 * 1024)
        self.assertEqual(summary["boundPvcCount"], 28)

    def test_verify_node_postcheck_rejects_wrong_delta_pressure_or_pvc_drift(self) -> None:
        pre_mem_ki = 124665204
        post_mem_ki = pre_mem_ki - (26000 * 1024)
        pvcs = _make_pvcs()

        with self.assertRaises(StageP1ValidationError):
            verify_node_postcheck(
                _make_node("31600m", f"{pre_mem_ki}Ki"),
                _make_node("25200m", f"{post_mem_ki}Ki"),
                pre_pvc_tuples=pvcs,
                post_pvc_tuples=pvcs,
            )

        with self.assertRaises(StageP1ValidationError):
            verify_node_postcheck(
                _make_node("31600m", f"{pre_mem_ki}Ki"),
                _make_node("25100m", f"{post_mem_ki}Ki", disk_pressure="True"),
                pre_pvc_tuples=pvcs,
                post_pvc_tuples=pvcs,
            )

        with self.assertRaises(StageP1ValidationError):
            verify_node_postcheck(
                _make_node("31600m", f"{pre_mem_ki}Ki"),
                _make_node("25100m", f"{post_mem_ki}Ki"),
                pre_pvc_tuples=pvcs,
                post_pvc_tuples=pvcs[:-1],
            )

    def test_cli_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            inp = root / "in.yaml"
            out = root / "out.yaml"
            inp.write_text(BASELINE_KUBELET_YAML, encoding="utf-8")
            rc = _main([
                "patch",
                "--input", str(inp),
                "--output", str(out),
                "--nodefs-available-pct", "75.0",
                "--nodefs-inodes-free-pct", "95.0",
            ])
            self.assertEqual(rc, 0)
            self.assertEqual(yaml.safe_load(out.read_text(encoding="utf-8"))["systemReserved"]["cpu"], "6700m")

            pre_mem_ki = 124665204
            post_mem_ki = pre_mem_ki - (26000 * 1024)
            (root / "pre_node.json").write_text(json.dumps(_make_node("31600m", f"{pre_mem_ki}Ki")), encoding="utf-8")
            (root / "post_node.json").write_text(json.dumps(_make_node("25100m", f"{post_mem_ki}Ki")), encoding="utf-8")
            pvcs = [list(t) for t in _make_pvcs()]
            (root / "pre_pvcs.json").write_text(json.dumps(pvcs), encoding="utf-8")
            (root / "post_pvcs.json").write_text(json.dumps(pvcs), encoding="utf-8")
            rc2 = _main([
                "verify-post",
                "--pre-node", str(root / "pre_node.json"),
                "--post-node", str(root / "post_node.json"),
                "--pre-pvcs", str(root / "pre_pvcs.json"),
                "--post-pvcs", str(root / "post_pvcs.json"),
            ])
            self.assertEqual(rc2, 0)


if __name__ == "__main__":
    unittest.main()
