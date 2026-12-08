import json
import unittest
from uuid import UUID

import rancher_management_inventory as inventory


MANAGEMENT_UID = str(UUID(int=1))
PODS = "/api/v1/pods"
NODE = "/api/v1/nodes"
PLAN_CRD = inventory.CRD_PATH + "/plans.upgrade.cattle.io"
PLAN = "/apis/upgrade.cattle.io/v1/plans"


def body(kind, api, name, uid=2, namespace=None):
    metadata = {"name": name, "uid": str(UUID(int=uid))}
    if namespace:
        metadata["namespace"] = namespace
    return {"apiVersion": api, "kind": kind, "metadata": metadata}


def page(step, entries=(), token="", revision="100"):
    return {"apiVersion": step.api, "kind": step.kind + "List", "items": list(entries),
            "metadata": {"resourceVersion": revision, "continue": token}}


def receipt(target, doc, status=200, method="GET"):
    return method, target, status, json.dumps(doc).encode()


def capture(pods=(), nodes=(), ready=None):
    result = []
    for step in inventory.STEPS:
        name = step.path.rsplit("/", 1)[1]
        if step.gate and step.gate != ready:
            continue
        if step.path == inventory.IDENTITY_PATH:
            result.append(receipt(step.path, body("Namespace", "v1", "kube-system", uid=1)))
        elif step.path == "/version":
            result.append(receipt(step.path, {"gitVersion": inventory.VERSION}))
        elif step.kind == "CustomResourceDefinition":
            if name == ready:
                gate = inventory.GATED[name]
                group, version = gate.api.split("/")
                doc = body(step.kind, step.api, name)
                doc["spec"] = {"group": group, "scope": "Namespaced",
                               "names": {"plural": gate.path.rsplit("/", 1)[1], "kind": gate.kind,
                                         "listKind": gate.kind + "List"},
                               "versions": [{"name": version, "served": True}]}
                doc["status"] = {"conditions": [{"type": "Established", "status": "True"}]}
                result.append(receipt(step.path, doc))
            else:
                result.append(receipt(step.path, {"apiVersion": "v1", "kind": "Status", "code": 404,
                                                  "reason": "NotFound", "details": {"name": name,
                                                  "group": "apiextensions.k8s.io",
                                                  "kind": "customresourcedefinitions"}}, 404))
        elif step.listing:
            entries = pods if step.path == PODS else nodes if step.path == NODE else ()
            result.append(receipt(f"{step.path}?limit=100", page(step, entries)))
        else:
            result.append(receipt(step.path, body(step.kind, step.api, name)))
    return result


class ManagementInventoryTests(unittest.TestCase):
    def test_scope_is_exact_and_get_only(self):
        scope = inventory.scope()
        paths = [row["path"] for row in scope["requests"]]
        self.assertEqual(paths[:2], [inventory.IDENTITY_PATH, "/version"])
        self.assertEqual(len(paths), len(set(paths)))
        self.assertEqual(scope["method"], "GET")
        self.assertEqual(scope["budget"]["requests"], 68)
        self.assertFalse(any(set(path.split("/")) & {"secrets", "tokens", "proxy", "exec", "watch"} for path in paths))
        self.assertNotIn(MANAGEMENT_UID, json.dumps(scope))

    def test_bad_management_identity_stops_before_reading_second_receipt(self):
        def records():
            yield capture()[0]
            self.fail("second receipt consumed after failed UID check")

        with self.assertRaisesRegex(ValueError, "management-uid-mismatch"):
            inventory.replay(str(UUID(int=123)), records())
        with self.assertRaisesRegex(ValueError, "workload-uid-is-not-management-uid"):
            inventory.replay(inventory.WORKLOAD_UID, records())

    def test_crd_presence_and_absence_allow_only_expected_branch(self):
        rows = capture(ready="plans.upgrade.cattle.io")
        pages, gates = inventory.replay(MANAGEMENT_UID, rows)
        self.assertEqual(pages[PLAN], [])
        self.assertTrue(gates["plans.upgrade.cattle.io"])
        self.assertFalse(gates["helmops.fleet.cattle.io"])
        self.assertNotIn("/apis/fleet.cattle.io/v1alpha1/helmops", pages)

        idx = next(i for i, row in enumerate(rows) if row[1] == PLAN_CRD)
        doc = json.loads(rows[idx][3])
        doc["spec"]["versions"][0]["served"] = False
        rows[idx] = receipt(PLAN_CRD, doc)
        with self.assertRaisesRegex(ValueError, "crd-target-not-served"):
            inventory.replay(MANAGEMENT_UID, rows)

        rows = capture()
        doc = json.loads(rows[idx][3])
        doc["details"]["name"] = "some-other-crd"
        rows[idx] = receipt(PLAN_CRD, doc, 404)
        with self.assertRaisesRegex(ValueError, "crd-absence-not-proven"):
            inventory.replay(MANAGEMENT_UID, rows)

        rows = capture()
        rows.insert(idx + 1, receipt(PLAN + "?limit=100", {}))
        with self.assertRaisesRegex(ValueError, "unexpected-receipt"):
            inventory.replay(MANAGEMENT_UID, rows)

    def test_page_token_snapshot_and_repeat_detection(self):
        step = next(s for s in inventory.STEPS if s.path == PODS)
        rows = capture()
        idx = next(i for i, row in enumerate(rows) if row[1].startswith(PODS + "?"))
        rows[idx] = receipt(PODS + "?limit=100", page(step, token="next+/="))
        target = PODS + "?limit=100&continue=next%2B%2F%3D"
        rows.insert(idx + 1, receipt(target, page(step)))
        inventory.replay(MANAGEMENT_UID, rows)
        rows[idx + 1] = receipt(target, page(step, revision="101"))
        with self.assertRaisesRegex(ValueError, "inventory-list-snapshot-changed"):
            inventory.replay(MANAGEMENT_UID, rows)
        rows[idx + 1] = receipt(target, page(step, token="next+/="))
        with self.assertRaisesRegex(ValueError, "invalid-inventory-continuation"):
            inventory.replay(MANAGEMENT_UID, rows)

    def test_pod_image_states_and_completed_and_non_regular_slots(self):
        node = body("Node", "v1", "lab-node", uid=3)
        node["status"] = {"nodeInfo": {"operatingSystem": "linux", "architecture": "amd64"}}
        pod = body("Pod", "v1", "past-job", uid=4, namespace="lab")
        del pod["kind"], pod["apiVersion"]
        pod["spec"] = {"nodeName": "lab-node", "containers": [{"name": "job", "image": "example/job:tag"}],
                       "initContainers": [{"name": "setup", "image": "example/setup"}],
                       "ephemeralContainers": [{"name": "diag", "image": "example/diag"}]}
        pod["status"] = {"phase": "Succeeded", "containerStatuses": [
            {"name": "job", "imageID": "docker-pullable://example/job@sha256:" + "a" * 64}],
            "initContainerStatuses": [{"name": "setup", "imageID": "sha256:" + "b" * 64}]}
        pages, _ = inventory.replay(MANAGEMENT_UID, capture(pods=[pod], nodes=[node]))
        slots = inventory.image_slots(pages)
        self.assertEqual([(i["class"], i["state"]) for i in slots], [
            ("containers", "reported-digest"), ("initContainers", "unresolved-image-id"),
            ("ephemeralContainers", "spec-only")])
        self.assertTrue(all(i["phase"] == "Succeeded" and i["platform"] == ("linux", "amd64") for i in slots))
        pages[PODS][0]["status"]["ephemeralContainerStatuses"] = [{"name": "not-in-spec"}]
        with self.assertRaisesRegex(ValueError, "unmatched-container-status"):
            inventory.image_slots(pages)

    def test_cronjob_controller_slot_is_rendered_only(self):
        cron = body("CronJob", "batch/v1", "sample-cron", namespace="lab")
        cron["spec"] = {"jobTemplate": {"spec": {"template": {"spec": {
            "containers": [{"name": "job", "image": "example/job@sha256:" + "a" * 64}]}}}}}
        pages, _ = inventory.replay(MANAGEMENT_UID, capture())
        pages["/apis/batch/v1/cronjobs"] = [cron]
        slot, = inventory.image_slots(pages)
        self.assertEqual((slot["kind"], slot["state"], slot["imageID"]), ("CronJob", "spec-only", ""))

    def test_unexpected_and_missing_receipts_are_rejected(self):
        rows = capture()
        for added in (None, receipt("/api/v1/secrets", {})):
            with self.subTest(added=added), self.assertRaisesRegex(ValueError, "unexpected-follow-on-receipt"):
                inventory.replay(MANAGEMENT_UID, rows + [added])
        with self.assertRaisesRegex(ValueError, "missing-inventory-receipt"):
            inventory.replay(MANAGEMENT_UID, rows[:-1])

    def test_receipt_must_record_get_even_when_route_and_body_match(self):
        rows = capture()
        _, target, status, raw = rows[0]
        rows[0] = ("POST", target, status, raw)
        with self.assertRaisesRegex(ValueError, "unexpected-receipt"):
            inventory.replay(MANAGEMENT_UID, rows)


if __name__ == "__main__":
    unittest.main()
