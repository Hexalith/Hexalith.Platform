"""Render and validate the scalar-only stage 03 for the Whisker read-only scope."""

import json
from pathlib import Path
import re


SOURCE = Path(__file__).with_suffix(".sh")
CRI_MARKER = b"__S428_CRI_OK__\n"
MAX_PROJECTED_JSON_BYTES = 2250
LABEL_KEYS = {
    "io.kubernetes.pod.uid": "uid",
    "io.kubernetes.pod.name": "name",
    "io.kubernetes.pod.namespace": "namespace",
    "io.kubernetes.container.name": "containerName",
}


def render_inspection(container_id: str) -> str:
    if not re.fullmatch(r"[a-f0-9]{64}", container_id):
        raise ValueError("invalid-bound-container-id")
    template = SOURCE.read_text(encoding="utf-8")
    if template.count("BOUND_CONTAINER_ID") != 1:
        raise ValueError("unexpected-inspect-template")
    return template.replace("BOUND_CONTAINER_ID", container_id)


def _unique_pairs(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise ValueError("duplicate-projected-key")
        seen[key] = value
    return seen


def _invalid_number(_):
    raise ValueError("invalid-projected-number")


def verified_pid(raw: bytes, workload: dict) -> int:
    """Validate the compact JSON payload before admitting the PID into stage 04."""
    if len(raw) > MAX_PROJECTED_JSON_BYTES or raw.count(b"\n") != 1 or not raw.endswith(b"\n") or b"\r" in raw:
        raise ValueError("unexpected-cri-payload-size-or-framing")
    historical = workload["historicalContainerID"]
    if not isinstance(historical, str) or not historical.startswith("containerd://"):
        raise ValueError("invalid-bound-container-id")
    expected_id = historical.removeprefix("containerd://")
    if not re.fullmatch(r"[a-f0-9]{64}", expected_id):
        raise ValueError("invalid-bound-container-id")
    outcome = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_pairs,
                         parse_float=_invalid_number, parse_constant=_invalid_number)
    if not isinstance(outcome, dict) or set(outcome) != {"status", "info"}:
        raise ValueError("unexpected-cri-projection")
    status, info = outcome["status"], outcome["info"]
    if not isinstance(status, dict) or set(status) != {"id", "state", "metadata", "labels"}:
        raise ValueError("unexpected-cri-status-projection")
    expected_labels = {key: workload[value] for key, value in LABEL_KEYS.items()}
    if (status["id"] != expected_id
            or status["state"] != "CONTAINER_RUNNING"
            or status["metadata"] != {"name": workload["containerName"]}
            or status["labels"] != expected_labels):
        raise ValueError("projected-container-or-pod-identity-mismatch")
    if not isinstance(info, dict) or set(info) != {"pid"} or type(info["pid"]) is not int or not 0 < info["pid"] <= 2147483647:
        raise ValueError("projected-pid-invalid")
    return info["pid"]
