#!/usr/bin/env python3
"""Offline fail-closed patcher and validator for Story 4.28 Stage P1 (node1 kubelet guardrails).

Pure offline tool: performs zero SSH, network, or Kubernetes API calls.
Validates pre-change KubeletConfiguration baseline, shared-root disk/inode headroom,
applies only the four signed Stage P1 fields, and verifies post-change allocatable
deltas and protected PVC preservation.
"""

from __future__ import annotations

import argparse
import copy
import json
import pathlib
import re
import sys
from typing import Any

import yaml

EXPECTED_PRE_KUBE_RESERVED = {"cpu": "200m", "memory": "250Mi"}
EXPECTED_PRE_SYSTEM_RESERVED = {"cpu": "200m", "memory": "250Mi"}
EXPECTED_PRE_EVICTION_HARD = {"memory.available": "5%", "pid.available": "10%"}
EXPECTED_PRE_EVICTION_SOFT = {"memory.available": "10%"}
EXPECTED_PRE_EVICTION_SOFT_GRACE_SECONDS = {"memory.available": 120}

TARGET_KUBE_RESERVED = {"cpu": "200m", "memory": "250Mi"}
TARGET_SYSTEM_RESERVED = {"cpu": "6700m", "memory": "26250Mi"}
TARGET_EVICTION_HARD = {
    "memory.available": "5%",
    "pid.available": "10%",
    "nodefs.available": "15%",
    "nodefs.inodesFree": "5%",
    "imagefs.available": "15%",
    "imagefs.inodesFree": "5%",
}
TARGET_EVICTION_SOFT = {
    "memory.available": "10%",
    "nodefs.available": "20%",
}
TARGET_EVICTION_SOFT_GRACE_PERIOD = {
    "memory.available": "2m0s",
    "nodefs.available": "5m0s",
}

MIN_NODEFS_AVAILABLE_PCT = 25.0
MIN_NODEFS_INODES_FREE_PCT = 15.0
EXPECTED_CPU_DELTA_MILLICORES = -6500
EXPECTED_MEMORY_DELTA_BYTES = -26000 * 1024 * 1024
EXPECTED_BOUND_PVC_COUNT = 28

_DURATION_RE = re.compile(r"^(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?$")
_CPU_RE = re.compile(r"^(\d+(?:\.\d+)?)(m?)$")
_MEM_RE = re.compile(r"^(\d+)(Ki|Mi|Gi|Ti|K|M|G|T)?$")

_MEM_MULTIPLIERS = {
    None: 1,
    "Ki": 1024,
    "Mi": 1024**2,
    "Gi": 1024**3,
    "Ti": 1024**4,
    "K": 1000,
    "M": 1000**2,
    "G": 1000**3,
    "T": 1000**4,
}


class StageP1ValidationError(ValueError):
    """Raised when a Stage P1 precondition, patch invariant, or postcheck fails."""


def parse_go_duration_seconds(value: Any) -> int:
    if not isinstance(value, str) or not value:
        raise StageP1ValidationError(f"Invalid duration value: {value!r}")
    match = _DURATION_RE.fullmatch(value)
    if not match or not any(match.groups()):
        raise StageP1ValidationError(f"Unsupported duration format: {value!r}")
    hours = int(match.group(1) or 0)
    minutes = int(match.group(2) or 0)
    seconds = int(match.group(3) or 0)
    return hours * 3600 + minutes * 60 + seconds


def parse_cpu_millicores(value: Any) -> int:
    if not isinstance(value, str):
        raise StageP1ValidationError(f"Invalid CPU quantity: {value!r}")
    match = _CPU_RE.fullmatch(value.strip())
    if not match:
        raise StageP1ValidationError(f"Unsupported CPU quantity: {value!r}")
    num_str, unit = match.groups()
    if unit == "m":
        if "." in num_str:
            raise StageP1ValidationError(f"Fractional millicores unsupported: {value!r}")
        return int(num_str)
    # Exact decimal conversion to millicores without binary float drift
    if "." in num_str:
        whole, frac = num_str.split(".", 1)
        if len(frac) > 3:
            raise StageP1ValidationError(f"Sub-millicore precision unsupported: {value!r}")
        return int(whole) * 1000 + int(frac.ljust(3, "0"))
    return int(num_str) * 1000


def parse_memory_bytes(value: Any) -> int:
    if not isinstance(value, str):
        raise StageP1ValidationError(f"Invalid memory quantity: {value!r}")
    match = _MEM_RE.fullmatch(value.strip())
    if not match:
        raise StageP1ValidationError(f"Unsupported memory quantity: {value!r}")
    num_str, unit = match.groups()
    return int(num_str) * _MEM_MULTIPLIERS[unit]


def _require_mapping(obj: Any, field: str) -> dict[str, Any]:
    if not isinstance(obj, dict):
        raise StageP1ValidationError(f"Expected mapping for {field}, got {type(obj).__name__}")
    return obj


def validate_disk_headroom(nodefs_available_pct: float, nodefs_inodes_free_pct: float) -> None:
    if nodefs_available_pct < MIN_NODEFS_AVAILABLE_PCT:
        raise StageP1ValidationError(
            f"Shared-root available space {nodefs_available_pct:.2f}% is below safe floor "
            f"{MIN_NODEFS_AVAILABLE_PCT:.1f}% (risk of immediate eviction under 20% soft / 15% hard thresholds)."
        )
    if nodefs_inodes_free_pct < MIN_NODEFS_INODES_FREE_PCT:
        raise StageP1ValidationError(
            f"Shared-root free inodes {nodefs_inodes_free_pct:.2f}% is below safe floor "
            f"{MIN_NODEFS_INODES_FREE_PCT:.1f}% (risk of immediate eviction under 5% hard threshold)."
        )


def validate_pre_config(config: dict[str, Any]) -> None:
    _require_mapping(config, "KubeletConfiguration")
    if config.get("apiVersion") != "kubelet.config.k8s.io/v1beta1":
        raise StageP1ValidationError(f"Unexpected apiVersion: {config.get('apiVersion')!r}")
    if config.get("kind") != "KubeletConfiguration":
        raise StageP1ValidationError(f"Unexpected kind: {config.get('kind')!r}")

    kube_res = _require_mapping(config.get("kubeReserved"), "kubeReserved")
    if kube_res != EXPECTED_PRE_KUBE_RESERVED:
        raise StageP1ValidationError(
            f"kubeReserved drifted from observed baseline: expected {EXPECTED_PRE_KUBE_RESERVED}, got {kube_res}"
        )

    sys_res = _require_mapping(config.get("systemReserved"), "systemReserved")
    if sys_res != EXPECTED_PRE_SYSTEM_RESERVED:
        raise StageP1ValidationError(
            f"systemReserved drifted from observed baseline: expected {EXPECTED_PRE_SYSTEM_RESERVED}, got {sys_res}"
        )

    evict_hard = _require_mapping(config.get("evictionHard"), "evictionHard")
    if evict_hard != EXPECTED_PRE_EVICTION_HARD:
        raise StageP1ValidationError(
            f"evictionHard drifted from observed baseline: expected {EXPECTED_PRE_EVICTION_HARD}, got {evict_hard}"
        )

    evict_soft = _require_mapping(config.get("evictionSoft"), "evictionSoft")
    if evict_soft != EXPECTED_PRE_EVICTION_SOFT:
        raise StageP1ValidationError(
            f"evictionSoft drifted from observed baseline: expected {EXPECTED_PRE_EVICTION_SOFT}, got {evict_soft}"
        )

    evict_soft_grace = _require_mapping(config.get("evictionSoftGracePeriod"), "evictionSoftGracePeriod")
    if set(evict_soft_grace.keys()) != set(EXPECTED_PRE_EVICTION_SOFT_GRACE_SECONDS.keys()):
        raise StageP1ValidationError(
            f"evictionSoftGracePeriod keys drifted: expected {sorted(EXPECTED_PRE_EVICTION_SOFT_GRACE_SECONDS)}, "
            f"got {sorted(evict_soft_grace)}"
        )
    for key, expected_secs in EXPECTED_PRE_EVICTION_SOFT_GRACE_SECONDS.items():
        actual_secs = parse_go_duration_seconds(evict_soft_grace[key])
        if actual_secs != expected_secs:
            raise StageP1ValidationError(
                f"evictionSoftGracePeriod[{key!r}] expected {expected_secs}s, got {actual_secs}s"
            )

    enforce = config.get("enforceNodeAllocatable")
    if enforce is not None:
        if not isinstance(enforce, list):
            raise StageP1ValidationError("enforceNodeAllocatable must be a list when present")
        if "system-reserved" in enforce and not config.get("systemReservedCgroup"):
            raise StageP1ValidationError(
                "enforceNodeAllocatable includes 'system-reserved' without systemReservedCgroup; "
                "kubelet would fail to start."
            )


def validate_post_config(config: dict[str, Any]) -> None:
    _require_mapping(config, "KubeletConfiguration")
    if config.get("kubeReserved") != TARGET_KUBE_RESERVED:
        raise StageP1ValidationError(f"Post kubeReserved mismatch: {config.get('kubeReserved')!r}")
    if config.get("systemReserved") != TARGET_SYSTEM_RESERVED:
        raise StageP1ValidationError(f"Post systemReserved mismatch: {config.get('systemReserved')!r}")
    if config.get("evictionHard") != TARGET_EVICTION_HARD:
        raise StageP1ValidationError(f"Post evictionHard mismatch: {config.get('evictionHard')!r}")
    if config.get("evictionSoft") != TARGET_EVICTION_SOFT:
        raise StageP1ValidationError(f"Post evictionSoft mismatch: {config.get('evictionSoft')!r}")

    grace = _require_mapping(config.get("evictionSoftGracePeriod"), "evictionSoftGracePeriod")
    if set(grace.keys()) != set(TARGET_EVICTION_SOFT.keys()):
        raise StageP1ValidationError(
            "evictionSoftGracePeriod keys must exactly match evictionSoft keys"
        )
    if parse_go_duration_seconds(grace["memory.available"]) != 120:
        raise StageP1ValidationError(f"Unexpected memory.available grace period: {grace['memory.available']!r}")
    if parse_go_duration_seconds(grace["nodefs.available"]) != 300:
        raise StageP1ValidationError(f"Unexpected nodefs.available grace period: {grace['nodefs.available']!r}")

    # Guard against invalid '<' prefix in KubeletConfiguration thresholds
    for map_name in ("evictionHard", "evictionSoft"):
        for k, v in config[map_name].items():
            if not isinstance(v, str) or "<" in v:
                raise StageP1ValidationError(f"Invalid threshold syntax in {map_name}[{k!r}]: {v!r}")


def apply_stage_p1_patch(
    raw_yaml: str,
    *,
    nodefs_available_pct: float,
    nodefs_inodes_free_pct: float,
) -> str:
    validate_disk_headroom(nodefs_available_pct, nodefs_inodes_free_pct)
    parsed = yaml.safe_load(raw_yaml)
    if not isinstance(parsed, dict):
        raise StageP1ValidationError("KubeletConfiguration YAML must parse to a mapping")
    validate_pre_config(parsed)

    patched = copy.deepcopy(parsed)
    patched["systemReserved"] = dict(TARGET_SYSTEM_RESERVED)
    patched["evictionHard"] = dict(TARGET_EVICTION_HARD)
    patched["evictionSoft"] = dict(TARGET_EVICTION_SOFT)
    patched["evictionSoftGracePeriod"] = dict(TARGET_EVICTION_SOFT_GRACE_PERIOD)

    # Confirm no unrelated top-level key was added, removed, or mutated
    allowed_changed = {
        "systemReserved",
        "evictionHard",
        "evictionSoft",
        "evictionSoftGracePeriod",
    }
    for key in set(parsed.keys()) | set(patched.keys()):
        if key not in allowed_changed and parsed.get(key) != patched.get(key):
            raise StageP1ValidationError(f"Unexpected mutation outside Stage P1 scope on key {key!r}")

    validate_post_config(patched)
    rendered = yaml.safe_dump(patched, sort_keys=False)
    reparsed = yaml.safe_load(rendered)
    validate_post_config(reparsed)
    return rendered


def verify_node_postcheck(
    pre_node: dict[str, Any],
    post_node: dict[str, Any],
    *,
    pre_pvc_tuples: list[tuple[str, str, str, str]],
    post_pvc_tuples: list[tuple[str, str, str, str]],
) -> dict[str, Any]:
    """Verify node readiness, allocatable deltas, zero pressure, and 28 Bound PVC preservation."""
    pre_alloc = _require_mapping(pre_node.get("status", {}).get("allocatable"), "pre.status.allocatable")
    post_alloc = _require_mapping(post_node.get("status", {}).get("allocatable"), "post.status.allocatable")

    pre_cpu = parse_cpu_millicores(pre_alloc.get("cpu"))
    post_cpu = parse_cpu_millicores(post_alloc.get("cpu"))
    cpu_delta = post_cpu - pre_cpu
    if cpu_delta != EXPECTED_CPU_DELTA_MILLICORES:
        raise StageP1ValidationError(
            f"Unexpected allocatable CPU delta: expected {EXPECTED_CPU_DELTA_MILLICORES}m, "
            f"got {cpu_delta}m ({pre_alloc.get('cpu')} -> {post_alloc.get('cpu')})"
        )

    pre_mem = parse_memory_bytes(pre_alloc.get("memory"))
    post_mem = parse_memory_bytes(post_alloc.get("memory"))
    mem_delta = post_mem - pre_mem
    if mem_delta != EXPECTED_MEMORY_DELTA_BYTES:
        raise StageP1ValidationError(
            f"Unexpected allocatable memory delta: expected {EXPECTED_MEMORY_DELTA_BYTES} B, "
            f"got {mem_delta} B ({pre_alloc.get('memory')} -> {post_alloc.get('memory')})"
        )

    conditions = {
        c.get("type"): c.get("status")
        for c in post_node.get("status", {}).get("conditions", [])
        if isinstance(c, dict)
    }
    if conditions.get("Ready") != "True":
        raise StageP1ValidationError(f"Node is not Ready: {conditions.get('Ready')!r}")
    for pressure in ("MemoryPressure", "DiskPressure", "PIDPressure"):
        if conditions.get(pressure) != "False":
            raise StageP1ValidationError(f"Node pressure condition {pressure} is {conditions.get(pressure)!r}")

    if len(pre_pvc_tuples) != EXPECTED_BOUND_PVC_COUNT:
        raise StageP1ValidationError(
            f"Expected {EXPECTED_BOUND_PVC_COUNT} pre-change Bound PVCs, got {len(pre_pvc_tuples)}"
        )
    if sorted(pre_pvc_tuples) != sorted(post_pvc_tuples):
        raise StageP1ValidationError("Bound PVC inventory drifted during Stage P1")

    return {
        "cpuAllocatableBefore": pre_alloc["cpu"],
        "cpuAllocatableAfter": post_alloc["cpu"],
        "cpuDeltaMillicores": cpu_delta,
        "memoryAllocatableBefore": pre_alloc["memory"],
        "memoryAllocatableAfter": post_alloc["memory"],
        "memoryDeltaBytes": mem_delta,
        "nodeReady": True,
        "pressureFree": True,
        "boundPvcCount": len(post_pvc_tuples),
    }


def _main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Story 4.28 Stage P1 offline kubelet config patcher/validator")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_patch = sub.add_parser("patch", help="Validate and patch a local copy of kubelet config.yaml")
    p_patch.add_argument("--input", required=True, type=pathlib.Path)
    p_patch.add_argument("--output", required=True, type=pathlib.Path)
    p_patch.add_argument("--nodefs-available-pct", required=True, type=float)
    p_patch.add_argument("--nodefs-inodes-free-pct", required=True, type=float)

    p_check = sub.add_parser("verify-post", help="Verify pre/post node JSON and PVC tuple lists")
    p_check.add_argument("--pre-node", required=True, type=pathlib.Path)
    p_check.add_argument("--post-node", required=True, type=pathlib.Path)
    p_check.add_argument("--pre-pvcs", required=True, type=pathlib.Path)
    p_check.add_argument("--post-pvcs", required=True, type=pathlib.Path)

    args = parser.parse_args(argv)
    if args.cmd == "patch":
        raw = args.input.read_text(encoding="utf-8")
        rendered = apply_stage_p1_patch(
            raw,
            nodefs_available_pct=args.nodefs_available_pct,
            nodefs_inodes_free_pct=args.nodefs_inodes_free_pct,
        )
        args.output.write_text(rendered, encoding="utf-8")
        print(f"Patched KubeletConfiguration written to {args.output}")
        return 0

    if args.cmd == "verify-post":
        pre_node = json.loads(args.pre_node.read_text(encoding="utf-8"))
        post_node = json.loads(args.post_node.read_text(encoding="utf-8"))
        pre_pvcs = [tuple(x) for x in json.loads(args.pre_pvcs.read_text(encoding="utf-8"))]
        post_pvcs = [tuple(x) for x in json.loads(args.post_pvcs.read_text(encoding="utf-8"))]
        summary = verify_node_postcheck(
            pre_node,
            post_node,
            pre_pvc_tuples=pre_pvcs,
            post_pvc_tuples=post_pvcs,
        )
        print(json.dumps(summary, indent=2))
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(_main())
