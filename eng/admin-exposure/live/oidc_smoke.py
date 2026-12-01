"""Public tache OIDC regression smoke via the public IP (no credentials, no bodies retained).

Usage: oidc_smoke.py OUT.json [--public-ip IP] [--vantage DESCRIPTION]
"""
import argparse, http.cookiejar, json, re, socket, urllib.parse, urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser

if __package__:
    from .evidence import write_report
else:
    from evidence import write_report

PUBLIC_IP = "82.67.127.189"
AUTH_HOST = "auth.tache.ai"
PUBLIC_HOSTS = (AUTH_HOST, "registry.hexalith.com", "repository.tache.ai")
REDIRECTS = (302, 303, 307)
SENSITIVE_PARAMETERS = {
    "state", "nonce", "code_challenge", "session_code", "execution", "tab_id", "client_data",
    "code", "access_token", "id_token", "refresh_token", "token",
    "client_secret", "client_assertion", "password", "code_verifier", "session_state",
}
ASSET_EXTENSION = re.compile(r"\.(?:css|js|svg|png|ico|woff2?)(?:[?#]|$)")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class LoginPage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.action = None
        self.assets = set()

    def handle_starttag(self, tag, attributes):
        attributes = dict(attributes)
        if tag == "form" and attributes.get("id") == "kc-form-login":
            self.action = attributes.get("action")
        for name in ("href", "src"):
            asset = attributes.get(name)
            if asset and asset.startswith("/") and not asset.startswith("//") and ASSET_EXTENSION.search(asset):
                self.assets.add(asset)


def opener(cookies):
    return urllib.request.build_opener(
        urllib.request.ProxyHandler({}), NoRedirect(), urllib.request.HTTPCookieProcessor(cookies),
    )


def get(op, url, data=None):
    try:
        try:
            response = op.open(urllib.request.Request(
                url, data=data, headers={"User-Agent": "story-4-2-oidc-smoke"},
            ), timeout=15)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            status = response.code if isinstance(response, urllib.error.HTTPError) else response.status
            return status, response.headers, response.read()
    except Exception as error:
        return type(error).__name__, {}, b""


def strip(url):
    path, separator, query = url.partition("#")[0].partition("?")
    parameters = []
    for parameter in query.split("&"):
        key, equals, _ = parameter.partition("=")
        if equals and urllib.parse.unquote_plus(key).casefold() in SENSITIVE_PARAMETERS:
            parameter = key + "=X"
        parameters.append(parameter)
    return path + separator + "&".join(parameters)


def object_response(status, body):
    if status != 200:
        return {}
    try:
        value = json.loads(body)
    except (ValueError, RecursionError):
        return {}
    return value if isinstance(value, dict) else {}


def https_url(url, host, path=None):
    """Return parsed URL parts only for a URL on the expected HTTPS origin."""
    if not isinstance(url, str):
        return None
    try:
        parts = urllib.parse.urlsplit(url)
        if (parts.scheme == "https" and parts.hostname == host and parts.port in (None, 443)
                and parts.username is None and parts.password is None and (path is None or parts.path == path)):
            return parts
    except ValueError:
        pass
    return None


def main(out_path, public_ip=PUBLIC_IP, vantage=None):
    real_getaddrinfo = socket.getaddrinfo

    def via_public_ip(host, *args, **kwargs):
        if isinstance(host, str) and host.lower() in PUBLIC_HOSTS:
            host = public_ip
        return real_getaddrinfo(host, *args, **kwargs)

    socket.getaddrinfo = via_public_ip
    try:
        description = vantage if vantage is not None else f"LAN client via public IP hairpin {public_ip}"
        return collect(out_path, description)
    finally:
        socket.getaddrinfo = real_getaddrinfo


def collect(out_path, vantage=None):
    checks = []

    def record(name, url, status, ok, **extra):
        checks.append({"name": name, "url": strip(url), "status": status, "pass": ok, **extra})

    auth_origin = f"https://{AUTH_HOST}"
    realm_path = "/realms/tache"
    base = auth_origin + realm_path
    oidc_path = realm_path + "/protocol/openid-connect"
    discovery_url = base + "/.well-known/openid-configuration"
    op = opener(http.cookiejar.CookieJar())
    status, _, body = get(op, discovery_url)
    discovery = object_response(status, body)
    issuer = discovery.get("issuer")
    jwks_fallback = auth_origin + oidc_path + "/certs"
    token_fallback = auth_origin + oidc_path + "/token"
    jwks = discovery.get("jwks_uri")
    token = discovery.get("token_endpoint")
    discovery_ok = issuer == base and bool(
        https_url(jwks, AUTH_HOST, oidc_path + "/certs") and https_url(token, AUTH_HOST, oidc_path + "/token")
    )
    record("discovery", discovery_url, status, discovery_ok, issuer=base if issuer == base else None)
    jwks_url = jwks if discovery_ok else jwks_fallback
    token_url = token if discovery_ok else token_fallback
    status, _, body = get(op, jwks_url)
    keys = object_response(status, body).get("keys")
    keys_ok = isinstance(keys, list) and bool(keys) and all(
        isinstance(key, dict) and isinstance(key.get("kty"), str) and bool(key["kty"].strip()) for key in keys
    )
    record("jwks", jwks_url, status, keys_ok)
    status, _, _ = get(op, token_url)
    record("token-endpoint-routed", token_url, status, status in (400, 401, 405))

    for app, start in (("zot", "https://registry.hexalith.com/zot/auth/login?provider=oidc"),
                       ("forgejo", "https://repository.tache.ai/user/oauth2/Keycloak")):
        app_opener = opener(http.cookiejar.CookieJar())
        status, headers, _ = get(app_opener, start)
        location = headers.get("Location", "")
        login_started = status in REDIRECTS and https_url(location, AUTH_HOST, oidc_path + "/auth") is not None
        record(app + "-login-start", start, status, login_started)
        if not login_started:
            continue
        status, headers, body = get(app_opener, location)
        if app == "zot":
            hops = 0
            broker_prefix = realm_path + "/broker/"
            while status in (302, 303) and hops < 3:
                next_url = headers.get("Location")
                target = https_url(next_url, AUTH_HOST)
                if target is None or not target.path.startswith(broker_prefix):
                    break
                location = next_url
                hops += 1
                status, headers, _ = get(app_opener, location)
            microsoft = https_url(headers.get("Location"), "login.microsoftonline.com")
            callback = urllib.parse.parse_qs(microsoft.query).get("redirect_uri", [""])[0] if microsoft else ""
            target = https_url(callback, AUTH_HOST)
            handoff_ok = bool(hops and status in (302, 303) and target and target.path.startswith(broker_prefix))
            record(app + "-broker-handoff", location, status, handoff_ok, brokerHops=hops)
            if handoff_ok:
                status, _, _ = get(app_opener, callback)
                record(app + "-broker-callback-routed", callback, status, status in (200, 400, 401, 403))
            continue

        page = LoginPage()
        if status == 200:
            page.feed(body.decode("utf-8", "replace"))
        try:
            action = urllib.parse.urljoin(location, page.action) if page.action else ""
        except ValueError:
            action = ""
        form_ok = status == 200 and https_url(action, AUTH_HOST, realm_path + "/login-actions/authenticate") is not None
        record(app + "-login-page", location, status, form_ok)
        if not form_ok:
            continue
        bad_assets = []
        for asset in sorted(page.assets):
            status, _, _ = get(app_opener, auth_origin + asset)
            if status != 200:
                bad_assets.append({"path": strip(asset), "status": status})
        record(app + "-login-assets", location, sorted({asset["status"] for asset in bad_assets}, key=str) or [200],
               not bad_assets and bool(page.assets), assetCount=len(page.assets), failed=bad_assets)
        data = urllib.parse.urlencode({
            "username": "story-4-2-nonexistent-probe", "password": "invalid", "credentialId": "",
        }).encode()
        status, _, body = get(app_opener, action, data)
        refused = status in (200, 401) and (b"Invalid username or password" in body or b"kc-form-login" in body)
        record(app + "-login-post-invalid-user", action, status, refused)

    out = {"capturedAt": datetime.now(timezone.utc).isoformat(),
           "vantage": vantage if vantage is not None else f"LAN client via public IP hairpin {PUBLIC_IP}",
           "credentialsUsed": False, "responseBodiesRetained": False, "checks": checks, "pass": all(check["pass"] for check in checks)}
    write_report(out_path, out, indent=2)
    for check in checks:
        print(("PASS" if check["pass"] else "FAIL"), check["name"], check["status"], check.get("failed", ""))
    print("OVERALL", out["pass"])
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out_path")
    parser.add_argument("--public-ip", default=PUBLIC_IP)
    parser.add_argument("--vantage")
    raise SystemExit(0 if main(**vars(parser.parse_args()))["pass"] else 1)
