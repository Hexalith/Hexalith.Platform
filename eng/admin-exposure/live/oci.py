"""Minimal OCI distribution client: exact-byte push from an OCI layout, uncached digest-verified pull, permission probes."""

import base64, hashlib, http.client, json, os, re, urllib.error, urllib.parse, urllib.request

ACC = ", ".join(["application/vnd.oci.image.index.v1+json", "application/vnd.docker.distribution.manifest.list.v2+json",
                 "application/vnd.oci.image.manifest.v1+json", "application/vnd.docker.distribution.manifest.v2+json",
                 "application/vnd.oci.artifact.manifest.v1+json"])
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
REQUEST_ERRORS = (OSError, http.client.HTTPException, ValueError)
LINK_PARAMETER = r'\s*;\s*([^=;,\s"<>]+)(?:\s*=\s*("(?:[^"\\]|\\.)*"|[^;,\s"<>\\]+))?'
LINK_VALUE = re.compile(r'<([^>]*)>((?:' + LINK_PARAMETER + r')*)')
INVALID_LINK_TARGET = re.compile(r'[\x00-\x20\x7f<>"\\]|%(?![0-9a-fA-F]{2})')


def is_sha256(value):
    return isinstance(value, str) and DIGEST.fullmatch(value) is not None


def sha256(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def descriptor_digest(descriptor):
    if not isinstance(descriptor, dict) or not is_sha256(descriptor.get("digest")):
        raise ValueError("invalid-descriptor")
    return descriptor["digest"]


def blob_descriptors(manifest):
    config = manifest.get("config")
    layers = manifest.get("layers", [])
    blobs = manifest.get("blobs", [])
    if not isinstance(layers, list) or not isinstance(blobs, list):
        raise ValueError("invalid-manifest")
    return ([] if config is None else [config]) + layers + blobs


def manifest_object(body):
    try:
        manifest = json.loads(body)
    except (ValueError, RecursionError):
        raise ValueError("invalid-manifest") from None
    if not isinstance(manifest, dict):
        raise ValueError("invalid-manifest")
    fields = manifest.keys() & {"manifests", "config", "layers", "blobs"}
    if fields == {"manifests"} and isinstance(manifest["manifests"], list):
        return manifest
    if fields == {"blobs"} and isinstance(manifest["blobs"], list):
        return manifest
    if fields != {"config", "layers"} or not isinstance(manifest["layers"], list) or not isinstance(manifest["config"], dict):
        raise ValueError("invalid-manifest")
    return manifest


def origin(url):
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username is not None:
        raise ValueError("invalid registry URL")
    port = parts.port if parts.port is not None else (443 if parts.scheme == "https" else 80)
    return parts.scheme, parts.hostname, port


def next_link(headers):
    values = headers.get_all("Link", []) if hasattr(headers, "get_all") else [headers.get("Link") or ""]
    target = None
    for value in values:
        while value := value.lstrip(" ,\t"):
            link = LINK_VALUE.match(value)
            if not link:
                raise ValueError("invalid pagination link")
            for name, relation in re.findall(LINK_PARAMETER, link[2]):
                if name.lower() == "rel" and "next" in relation.strip('"').lower().split():
                    if not link[1] or INVALID_LINK_TARGET.search(link[1]) or (target is not None and target != link[1]):
                        raise ValueError("invalid pagination target")
                    target = link[1]
            value = value[link.end():].lstrip()
            if value and not value.startswith(","):
                raise ValueError("invalid pagination link")
    return target


def continuation(client, current, target, listing_path):
    if target is None:
        return None
    declared = urllib.parse.urlsplit(target)
    if (declared.scheme and not declared.netloc) or "#" in target:
        raise ValueError("invalid pagination target")
    resolved = urllib.parse.urlsplit(urllib.parse.urljoin(current, target))
    if resolved.netloc and origin(urllib.parse.urljoin(client.base, resolved.geturl())) != client.origin:
        raise ValueError("pagination left registry origin")
    if resolved.path != listing_path:
        raise ValueError("pagination left listing path")
    return urllib.parse.urlunsplit(("", "", resolved.path, resolved.query, ""))


class ListError(Exception):
    def __init__(self, status):
        self.status = status
        super().__init__(f"Registry list request failed ({status})")


def paged(client, path, key):
    """Follow registry list pagination and reject failed pages or invalid list structures."""
    items, url, seen = [], path, set()
    listing_path = urllib.parse.urlsplit(path).path
    while url:
        if url in seen:
            raise ListError("pagination-loop")
        seen.add(url)
        try:
            status, headers, body = client.call("GET", url, same_path_redirect=True)
        except REQUEST_ERRORS as error:
            raise ListError(type(error).__name__) from None
        if status != 200:
            raise ListError(status)
        try:
            page = json.loads(body)
            if not isinstance(page, dict) or key not in page:
                raise ValueError
            entries = page[key]
            if entries is None and key != "manifests":
                entries = []
            if not isinstance(entries, list):
                raise ValueError
            if key == "manifests":
                for entry in entries:
                    descriptor_digest(entry)
            elif any(not isinstance(entry, str) or not entry for entry in entries):
                raise ValueError
            url = continuation(client, url, next_link(headers), listing_path)
        except (ValueError, RecursionError):
            raise ListError("invalid-list") from None
        items.extend(entries)
    return items


class RegistryRedirect(urllib.request.HTTPRedirectHandler):
    def http_error_302(self, req, fp, code, msg, headers):
        # urllib parses the Location before invoking redirect_request.
        try:
            return super().http_error_302(req, fp, code, msg, headers)
        except ValueError:
            return None

    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        try:
            location = headers.get("Location", headers.get("URI", newurl))
            target = urllib.parse.urlsplit(location)
            if target.scheme and not target.netloc:
                return None
            listing_path = getattr(req, "listing_path", None)
            if origin(req.full_url) != origin(newurl) or (
                listing_path is not None and urllib.parse.urlsplit(newurl).path != listing_path
            ):
                return None
        except ValueError:
            return None
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if listing_path is not None:
            redirected.listing_path = listing_path
        return redirected


class Client:
    def __init__(self, base, user=None, password=None):
        if user and password is None:
            raise ValueError("registry username requires a password")
        self.base = base.rstrip("/")
        self.origin = origin(self.base)
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), RegistryRedirect())
        self.auth = ("Basic " + base64.b64encode(f"{user}:{password}".encode()).decode()) if user else None

    def call(self, method, path, data=None, headers=None, full=False, *, same_path_redirect=False):
        url = urllib.parse.urljoin(self.base + "/", path)
        if origin(url) != self.origin:
            raise ValueError("registry request outside configured origin")
        h = dict(headers or {})
        if self.auth:
            h["Authorization"] = self.auth
        req = urllib.request.Request(url, data=data, method=method, headers=h)
        if same_path_redirect:
            req.listing_path = urllib.parse.urlsplit(url).path
        try:
            with self.opener.open(req, timeout=120) as r:
                return r.status, r.headers, r.read()
        except urllib.error.HTTPError as error:
            with error:
                return error.code, error.headers, error.read()

    def push_layout(self, layout, repo, tag):
        def read_blob(digest):
            with open(os.path.join(layout, "blobs", "sha256", digest.removeprefix("sha256:")), "rb") as stream:
                return stream.read()

        try:
            with open(os.path.join(layout, "index.json")) as stream:
                index = json.load(stream)
            descriptor = index["manifests"][0]
            manifest_digest = descriptor_digest(descriptor)
            media_type = descriptor["mediaType"]
            manifest_bytes = read_blob(manifest_digest)
            if sha256(manifest_bytes) != manifest_digest:
                return {"ok": False, "step": "manifest-digest-mismatch"}
            manifest = manifest_object(manifest_bytes)
            blob_digests = [descriptor_digest(item) for item in [manifest["config"], *manifest["layers"]]]
        except (OSError, ValueError, KeyError, TypeError, IndexError, RecursionError):
            return {"ok": False, "step": "invalid-layout"}

        results = []
        for digest in blob_digests:
            status, _, _ = self.call("HEAD", f"/v2/{repo}/blobs/{digest}")
            if status == 200:
                results.append((digest, "exists"))
                continue
            try:
                data = read_blob(digest)
            except OSError:
                return {"ok": False, "step": "read-blob", "digest": digest}
            if sha256(data) != digest:
                return {"ok": False, "step": "blob-digest-mismatch", "digest": digest}
            upload_path = f"/v2/{repo}/blobs/uploads/"
            status, headers, _ = self.call("POST", upload_path)
            if status != 202:
                return {"ok": False, "step": "start-upload", "status": status}
            location = headers.get("Location")
            if not location:
                return {"ok": False, "step": "start-upload", "status": status}
            url = urllib.parse.urljoin(self.base + upload_path, location)
            separator = "&" if "?" in url else "?"
            status, _, _ = self.call("PUT", f"{url}{separator}digest={urllib.parse.quote(digest)}", data=data,
                                     headers={"Content-Type": "application/octet-stream", "Content-Length": str(len(data))})
            if status != 201:
                return {"ok": False, "step": "put-blob", "status": status}
            results.append((digest, "uploaded"))
        status, headers, _ = self.call("PUT", f"/v2/{repo}/manifests/{tag}", data=manifest_bytes,
                                       headers={"Content-Type": media_type})
        returned_digest = headers.get("Docker-Content-Digest")
        return {"ok": status == 201 and returned_digest == manifest_digest, "status": status,
                "digest": returned_digest, "blobs": results}

    def pull(self, repo, ref):
        """Uncached, SHA-256-verified pull of the manifest and its reachable children, blobs and referrers."""
        visited = {}
        blobs = {}

        def fetch(method, path, **kwargs):
            try:
                return self.call(method, path, **kwargs)
            except REQUEST_ERRORS as error:
                return type(error).__name__, {}, b""

        def walk(reference):
            if ":" in reference and not is_sha256(reference):
                return {"ok": False, "manifestStatus": "invalid-digest"}
            if reference in visited:
                return {"ok": visited[reference]["ok"]}
            status, _, body = fetch("GET", f"/v2/{repo}/manifests/{reference}", headers={"Accept": ACC})
            if status != 200:
                result = {"ok": False, "manifestStatus": status}
                visited[reference] = result
                return result
            digest = sha256(body)
            if is_sha256(reference) and digest != reference:
                result = {"ok": False, "manifestDigestMismatch": digest}
                visited[reference] = result
                return result
            try:
                manifest = manifest_object(body)
                children = [descriptor_digest(child) for child in manifest.get("manifests", [])]
                blob_digests = [descriptor_digest(blob) for blob in blob_descriptors(manifest)]
            except ValueError as error:
                result = {"ok": False, "manifestStatus": str(error)}
                visited[reference] = result
                return result
            result = {"ok": True, "manifestDigest": digest, "mediaType": manifest.get("mediaType"),
                      "children": [], "blobs": 0, "bytes": len(body)}
            visited[reference] = visited[digest] = result

            def traverse(descriptors, key):
                for child in descriptors:
                    child_result = walk(child)
                    result.setdefault(key, []).append({"digest": child, "ok": child_result["ok"]})
                    result["ok"] &= child_result["ok"]
                    result["blobs"] += child_result.get("blobs", 0)
                    result["bytes"] += child_result.get("bytes", 0)

            traverse(children, "children")
            for blob in blob_digests:
                if blob not in blobs:
                    status, _, data = fetch("GET", f"/v2/{repo}/blobs/{blob}")
                    ok = status == 200 and sha256(data) == blob
                    blobs[blob] = ok, status
                    if ok:
                        result["blobs"] += 1
                        result["bytes"] += len(data)
                ok, status = blobs[blob]
                if not ok:
                    result["ok"] = False
                    result.setdefault("failedBlobs", []).append({"digest": blob, "status": status})

            try:
                referrers = paged(self, f"/v2/{repo}/referrers/{digest}", "manifests")
            except ListError as error:
                result["referrersStatus"] = error.status
                result["ok"] = False
            else:
                traverse([descriptor["digest"] for descriptor in referrers], "referrers")
            return result

        return walk(ref)

    def probe(self, repo, ref, blob_digest=None):
        """Report GET statuses for anonymous or authenticated registry reads."""
        statuses = {"catalog": self.call("GET", "/v2/_catalog")[0],
                    "tags": self.call("GET", f"/v2/{repo}/tags/list")[0],
                    "manifest": self.call("GET", f"/v2/{repo}/manifests/{ref}", headers={"Accept": ACC})[0]}
        if blob_digest is not None:
            statuses["blob"] = self.call("GET", f"/v2/{repo}/blobs/{blob_digest}")[0]
        return statuses
