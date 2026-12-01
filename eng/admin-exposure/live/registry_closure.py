"""Authenticated tag reachability snapshot and comparison across a GC run.

Usage: registry_closure.py READER_CREDENTIAL.json OUT.json [REPOSITORY ...]
       registry_closure.py --compare BEFORE.json AFTER.json

Manifests are fetched and digest-checked as the collector traverses index children
and OCI referrers. Blob availability is checked with HEAD.
"""

import concurrent.futures as cf, datetime, hashlib, json, sys, threading

if __package__:
    from .evidence import refuse_credential_output, write_report
    from .oci import ACC, REQUEST_ERRORS, Client, ListError, blob_descriptors, descriptor_digest, is_sha256, manifest_object, paged, sha256
else:
    from evidence import refuse_credential_output, write_report
    from oci import ACC, REQUEST_ERRORS, Client, ListError, blob_descriptors, descriptor_digest, is_sha256, manifest_object, paged, sha256


def repo_closure(client, repo):
    objects, visited, missing, lock = set(), set(), [], threading.Lock()

    def fail(ref, status):
        with lock:
            missing.append({"ref": ref, "status": status})

    def walk(ref):
        if ":" in ref and not is_sha256(ref):
            fail(ref, "invalid-digest")
            return None
        if is_sha256(ref):
            with lock:
                if ref in visited:
                    return ref
        try:
            status, _, body = client.call("GET", f"/v2/{repo}/manifests/{ref}", headers={"Accept": ACC})
        except REQUEST_ERRORS as error:
            fail(ref, type(error).__name__)
            return None
        if status != 200:
            fail(ref, status)
            return None
        digest = sha256(body)
        if is_sha256(ref) and digest != ref:
            fail(ref, "digest-mismatch")
            return None
        try:
            manifest = manifest_object(body)
            children = [descriptor_digest(item) for item in manifest.get("manifests", [])]
            blobs = [descriptor_digest(item) for item in blob_descriptors(manifest)]
        except ValueError as error:
            fail(ref, str(error))
            return None
        with lock:
            if digest in visited:
                return digest
            visited.add(digest)
            objects.add(digest)
        for child in children:
            walk(child)
        for blob in blobs:
            try:
                status, _, _ = client.call("HEAD", f"/v2/{repo}/blobs/{blob}")
            except REQUEST_ERRORS as error:
                status = type(error).__name__
            with lock:
                objects.add(blob)
            if status != 200:
                fail(blob, status)
        try:
            referrers = paged(client, f"/v2/{repo}/referrers/{digest}", "manifests")
        except ListError as error:
            fail("referrers:" + digest, error.status)
        else:
            for referrer in referrers:
                walk(referrer["digest"])
        return digest

    tags = paged(client, f"/v2/{repo}/tags/list?n=1000", "tags")
    with cf.ThreadPoolExecutor(8) as executor:
        tagmap = dict(zip(tags, executor.map(walk, tags)))
    return {"tags": tagmap, "objects": sorted(objects), "missing": sorted(missing, key=lambda item: (item["ref"], str(item["status"])))}


def inventory(snapshot):
    repositories = snapshot.get("repositories") if isinstance(snapshot, dict) else None
    if not isinstance(repositories, dict):
        return None
    for name, info in repositories.items():
        if not isinstance(name, str) or not name or not isinstance(info, dict):
            return None
        objects, tags, missing = info.get("objects"), info.get("tags"), info.get("missing", [])
        if (not isinstance(objects, list) or any(not isinstance(obj, str) or not obj for obj in objects)
                or not isinstance(tags, dict) or any(
                    not isinstance(tag, str) or not tag or (digest is not None and (not isinstance(digest, str) or not digest))
                    for tag, digest in tags.items()
                )
                or not isinstance(missing, list) or any(
                    not isinstance(item, dict) or not isinstance(item.get("ref"), str) or not item["ref"]
                    or (type(item.get("status")) is not int and not isinstance(item.get("status"), str))
                    for item in missing
                )):
            return None
    return repositories


def compare(before, after):
    """Report changed or missing tag bindings and objects, and list newly added content."""
    before_repositories, after_repositories = inventory(before), inventory(after)
    out = {"objectsLost": {}, "tagsChanged": {}, "newObjects": {}, "newTags": {}, "repositoriesLost": []}
    invalid = [side for side, repositories in (("before", before_repositories), ("after", after_repositories))
               if repositories is None]
    if invalid:
        return {**out, "invalidSnapshots": invalid, "pass": False}
    out["repositoriesLost"] = sorted(before_repositories.keys() - after_repositories.keys())
    failed = [side for side, snapshot in (("before", before), ("after", after))
              if snapshot.get("pass", True) is not True]
    if failed:
        out["failedSnapshots"] = failed
    for repo in sorted(before_repositories.keys() | after_repositories.keys()):
        b, a = before_repositories.get(repo, {}), after_repositories.get(repo, {})
        bo, ao, bt, at = set(b.get("objects", [])), set(a.get("objects", [])), b.get("tags", {}), a.get("tags", {})
        for key, values in (("objectsLost", sorted(bo - ao)), ("newObjects", sorted(ao - bo)),
                            ("tagsChanged", sorted(tag for tag in bt if tag not in at or at[tag] != bt[tag])),
                            ("newTags", sorted(set(at) - set(bt)))):
            if values:
                out[key][repo] = values
    for side, repositories in (("before", before_repositories), ("after", after_repositories)):
        incomplete = {repo: info["missing"] for repo, info in repositories.items() if info.get("missing")}
        if incomplete:
            out.setdefault("missing", {})[side] = incomplete
        unresolved = {repo: sorted(tag for tag, digest in info["tags"].items() if digest is None)
                      for repo, info in repositories.items() if None in info["tags"].values()}
        if unresolved:
            out.setdefault("unresolvedTags", {})[side] = unresolved
    out["pass"] = bool(before_repositories and after_repositories) and not any(
        out.get(key) for key in ("objectsLost", "tagsChanged", "missing", "unresolvedTags", "repositoriesLost", "failedSnapshots")
    )
    return out


def main(argv):
    if argv[0] == "--compare":
        with open(argv[1]) as before, open(argv[2]) as after:
            res = compare(json.load(before), json.load(after))
        print(json.dumps(res, indent=1))
        return res
    refuse_credential_output(argv[0], argv[1])
    with open(argv[0]) as stream:
        cred = json.load(stream)
    client = Client("https://registry.hexalith.com", cred["username"], cred["password"])
    out = {"capturedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(), "principal": cred["username"]}
    closure = {}
    try:
        repos = argv[2:] or paged(client, "/v2/_catalog?n=1000", "repositories")
    except ListError as error:
        out["catalogStatus"] = error.status
    else:
        for repo in repos:
            try:
                closure[repo] = repo_closure(client, repo)
            except ListError as error:
                closure[repo] = {"tags": {}, "objects": [], "missing": [{"ref": "tags", "status": error.status}]}
    out["repositories"] = closure
    out["summary"] = {name: {key: len(value) for key, value in repo.items()} for name, repo in closure.items()}
    out["pass"] = bool(closure) and all(not repo["missing"] for repo in closure.values())
    out["closureSha256"] = hashlib.sha256(json.dumps(closure, sort_keys=True).encode()).hexdigest()
    write_report(argv[1], out, indent=1)
    print(json.dumps(out["summary"], indent=0))
    print("closureSha256", out["closureSha256"])
    for name, repo in closure.items():
        if repo["missing"]:
            print(name, "missing:", repo["missing"][:4])
    return out


if __name__ == "__main__":
    raise SystemExit(0 if main(sys.argv[1:])["pass"] else 1)
