"""Unsigned Story 4.28 management inventory protocol and local replay helpers.

This module has no network client, credential loader, or live execution mode.
`--scope` prints the exact proposed GETs and budgets for Administrator review.
"""

import argparse
from dataclasses import dataclass
import json
import re
from urllib.parse import quote
from uuid import UUID


WORKLOAD_UID = "b5860674-1d1e-4a3b-b413-e1bb3b9a4557"
IDENTITY_PATH = "/api/v1/namespaces/kube-system"
VERSION = "v1.36.7+k3s1"
PAGE_SIZE = 100
PAGE_CAP = 4
REQUEST_SECONDS = 12
RESPONSE_CAP = 8 * 1024**2
TOTAL_CAP = 96 * 1024**2
WIRE_SECONDS = 360
_IMAGE_REF = re.compile(r"(?:[a-z0-9][a-z0-9.-]*(?::[0-9]+)?/)?(?:[a-z0-9][a-z0-9._-]*/)*"
                        r"[a-z0-9][a-z0-9._-]*(?::[A-Za-z0-9_.-]+)?@sha256:[0-9a-f]{64}")


@dataclass(frozen=True)
class Step:
    path: str
    api: str | None = None
    kind: str | None = None
    listing: bool = False
    gate: str | None = None


BUILTINS = (
    Step(IDENTITY_PATH, "v1", "Namespace"),
    Step("/version"),
    *(Step(f"/api/v1/{name}", "v1", kind, True) for name, kind in (
        ("namespaces", "Namespace"), ("nodes", "Node"), ("pods", "Pod"),
        ("replicationcontrollers", "ReplicationController"))),
    *(Step(f"/apis/apps/v1/{name}", "apps/v1", kind, True) for name, kind in (
        ("deployments", "Deployment"), ("replicasets", "ReplicaSet"),
        ("statefulsets", "StatefulSet"), ("daemonsets", "DaemonSet"))),
    *(Step(f"/apis/batch/v1/{name}", "batch/v1", kind, True) for name, kind in (
        ("cronjobs", "CronJob"), ("jobs", "Job"))),
    Step("/apis/management.cattle.io/v3/features/continuous-delivery", "management.cattle.io/v3", "Feature"),
)
OPTIONAL = (
    ("plans", "upgrade.cattle.io/v1", "Plan"),
    ("gitrepos", "fleet.cattle.io/v1alpha1", "GitRepo"),
    ("helmops", "fleet.cattle.io/v1alpha1", "HelmOp"),
    ("bundles", "fleet.cattle.io/v1alpha1", "Bundle"),
    ("bundledeployments", "fleet.cattle.io/v1alpha1", "BundleDeployment"),
)
CRD_PATH = "/apis/apiextensions.k8s.io/v1/customresourcedefinitions"
STEPS = BUILTINS + tuple(step for plural, api, kind in OPTIONAL
                        for crd in [f"{plural}.{api.split('/')[0]}"]
                        for step in (Step(f"{CRD_PATH}/{crd}", "apiextensions.k8s.io/v1", "CustomResourceDefinition"),
                                     Step(f"/apis/{api}/{plural}", api, kind, True, crd)))
GATED = {step.gate: step for step in STEPS if step.gate}
REQUEST_CAP = sum(PAGE_CAP if step.listing else 1 for step in STEPS)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def scope():
    return {
        "story": "4.28", "state": "unsigned-review-scope", "method": "GET",
        "identityBinding": "private-reviewed-management-kube-system-uid",
        "expectedGitVersion": VERSION,
        "budget": {"secondsPerRequest": REQUEST_SECONDS, "totalWireSeconds": WIRE_SECONDS,
                   "requests": REQUEST_CAP, "pagesPerList": PAGE_CAP,
                   "responseBytes": RESPONSE_CAP, "totalResponseBytes": TOTAL_CAP},
        "requests": [{"path": step.path, "accept": "application/json",
                      "status": [200, 404] if step.kind == "CustomResourceDefinition" else [200],
                      "query": {"limit": PAGE_SIZE} if step.listing else {},
                      "apiVersion": step.api,
                      "kind": step.kind + "List" if step.listing else step.kind,
                      **({"requiresServedCrd": step.gate} if step.gate else {})}
                     for step in STEPS],
    }


def _uid(value):
    require(isinstance(value, str) and str(UUID(value)) == value and UUID(value).int != 0, "invalid-uid")
    return value


def _strict_object(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, "duplicate-json-key")
        obj[key] = value
    return obj


def _identity(doc, step, name=None, list_item=False):
    # Native list items may omit TypeMeta. The enclosing list has already been checked.
    require((doc.get("apiVersion", step.api if list_item else None), doc.get("kind", step.kind if list_item else None))
            == (step.api, step.kind), "unexpected-object-type")
    meta = doc["metadata"]
    require(isinstance(meta["name"], str) and meta["name"] and (name is None or meta["name"] == name),
            "unexpected-object-name")
    return _uid(meta["uid"])


def _check_crd(doc, name):
    expected = GATED[name]
    group, version = expected.api.split("/")
    spec = doc["spec"]
    require(spec["group"] == group and spec["scope"] == "Namespaced"
            and spec["names"]["plural"] == expected.path.rsplit("/", 1)[1]
            and spec["names"]["kind"] == expected.kind and spec["names"]["listKind"] == expected.kind + "List"
            and sum(row["name"] == version and row["served"] is True for row in spec["versions"]) == 1
            and any(row["type"] == "Established" and row["status"] == "True"
                    for row in doc["status"]["conditions"]), "crd-target-not-served")


def replay(expected_uid, receipts):
    """Check ordered, already read-back receipts in memory. No authority is inferred.

    Each tuple contains (method, literal_target, status, raw_body). Do not write plaintext
    receipts or the returned inventory. Caller must independently verify custody,
    approval and the direct TLS, sequence/window and request timing evidence.
    """
    rows = iter(receipts)
    missing = object()

    def receive(target, limit):
        row = next(rows, missing)
        require(row is not missing, "missing-inventory-receipt")
        method, recorded, status, raw = row
        require(method == "GET" and recorded == target, "unexpected-receipt")
        return status, raw

    result = walk(expected_uid, receive)
    require(next(rows, missing) is missing, "unexpected-follow-on-receipt")
    return result


def walk(expected_uid, receive):
    """Drive only the scoped GETs, validating each readback before the next one."""
    require(_uid(expected_uid) != WORKLOAD_UID, "workload-uid-is-not-management-uid")
    pages = {}
    gates = {}
    requests = total = 0
    for step in STEPS:
        if step.gate and not gates[step.gate]:
            continue
        version = token = ""
        seen_tokens, seen_ids, seen_keys = set(), set(), set()
        items = []
        for _ in range(PAGE_CAP if step.listing else 1):
            target = step.path
            if step.listing:
                target += f"?limit={PAGE_SIZE}"
                if token:
                    target += "&continue=" + quote(token, safe="")
            requests += 1
            limit = min(RESPONSE_CAP, TOTAL_CAP - total)
            require(requests <= REQUEST_CAP and limit > 0, "inventory-budget-exhausted")
            status, raw = receive(target, limit)
            require(type(status) is int and isinstance(raw, bytes), "unexpected-receipt")
            require(len(raw) <= limit, "inventory-budget-exhausted")
            total += len(raw)
            doc = json.loads(raw, object_pairs_hook=_strict_object)
            name = step.path.rsplit("/", 1)[1]
            if step.kind == "CustomResourceDefinition" and status == 404:
                require(doc["apiVersion"] == "v1" and doc["kind"] == "Status" and doc["reason"] == "NotFound"
                        and doc["code"] == 404 and doc["details"]["name"] == name
                        and doc["details"]["group"] == "apiextensions.k8s.io"
                        and doc["details"]["kind"] == "customresourcedefinitions", "crd-absence-not-proven")
                gates[name] = False
                break
            require(status == 200, "unexpected-inventory-status")
            if step.path == IDENTITY_PATH:
                require(_identity(doc, step, "kube-system") == expected_uid, "management-uid-mismatch")
            elif step.path == "/version":
                require(doc["gitVersion"] == VERSION, "management-version-mismatch")
            elif step.kind == "CustomResourceDefinition":
                _identity(doc, step, name)
                _check_crd(doc, name)
                gates[name] = True
            elif not step.listing:
                _identity(doc, step, name)
                items.append(doc)
            else:
                require(doc["apiVersion"] == step.api and doc["kind"] == step.kind + "List", "unexpected-list-type")
                revision = doc["metadata"]["resourceVersion"]
                require(isinstance(revision, str) and revision and (not version or version == revision),
                        "inventory-list-snapshot-changed")
                version = revision
                require(isinstance(doc["items"], list) and len(doc["items"]) <= PAGE_SIZE, "unexpected-list-items")
                for item in doc["items"]:
                    uid = _identity(item, step, list_item=True)
                    namespace = item["metadata"].get("namespace", "")
                    namespaced = step.kind not in ("Namespace", "Node")
                    require(isinstance(namespace, str) and bool(namespace) == namespaced, "unexpected-item-scope")
                    key = (namespace, item["metadata"]["name"])
                    require(uid not in seen_ids and key not in seen_keys, "duplicate-inventory-object")
                    seen_ids.add(uid)
                    seen_keys.add(key)
                    items.append(item)
                token = doc["metadata"].get("continue", "")
                require(isinstance(token, str) and len(token) <= 4096 and token not in seen_tokens,
                        "invalid-inventory-continuation")
                if token:
                    seen_tokens.add(token)
                    continue
            break
        else:
            raise ValueError("inventory-page-budget-exhausted")
        pages[step.path] = items
    return pages, gates


def image_slots(pages):
    """Project current Pod status and built-in workload templates by container slot.

    A qualified name with a digest is a reported identity, not proof it is a
    manifest digest, a matching scan, an approved image or a complete census.
    """
    nodes = {}
    for node in pages["/api/v1/nodes"]:
        info = node.get("status", {}).get("nodeInfo", {})
        nodes[node["metadata"]["name"]] = (info.get("operatingSystem"), info.get("architecture"))
    slots = []
    for step in BUILTINS:
        if step.kind in (None, "Namespace", "Node", "Feature"):
            continue
        for item in pages[step.path]:
            is_pod = step.kind == "Pod"
            podspec = item["spec"]
            if not is_pod:
                if step.kind == "CronJob":
                    podspec = podspec["jobTemplate"]["spec"]
                if step.kind == "ReplicationController" and "template" not in podspec:
                    continue
                podspec = podspec["template"]["spec"]
            meta = item["metadata"]
            for name in ("containers", "initContainers", "ephemeralContainers"):
                status_key = "containerStatuses" if name == "containers" else name.removesuffix("s") + "Statuses"
                statuses, spec_slots = {}, {}
                for status in item.get("status", {}).get(status_key, []) if is_pod else []:
                    require(status["name"] not in statuses, "duplicate-container-status")
                    statuses[status["name"]] = status
                for container in podspec.get(name, []):
                    require(container["name"] not in spec_slots, "duplicate-container-slot")
                    spec_slots[container["name"]] = container
                require(statuses.keys() <= spec_slots.keys(), "unmatched-container-status")
                for slot, container in spec_slots.items():
                    image_id = statuses.get(slot, {}).get("imageID", "")
                    require(isinstance(image_id, str), "invalid-image-id")
                    ref = image_id.removeprefix("docker-pullable://")
                    state = "reported-digest" if _IMAGE_REF.fullmatch(ref) else (
                        "unresolved-image-id" if image_id else "spec-only")
                    slots.append({"kind": step.kind, "namespace": meta["namespace"], "name": meta["name"],
                                  "uid": meta["uid"], "ownerReferences": meta.get("ownerReferences", []),
                                  "phase": item.get("status", {}).get("phase") if is_pod else None,
                                  "platform": nodes.get(podspec.get("nodeName")) if is_pod else None,
                                  "class": name, "slot": slot, "image": container["image"],
                                  "imageID": image_id, "state": state})
    return slots


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope", action="store_true", required=True, help="print the unsigned public scope only")
    parser.parse_args(argv)
    print(json.dumps(scope(), indent=2))


if __name__ == "__main__":
    main()
