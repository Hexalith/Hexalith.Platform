"""Keycloak recovery qualification: isolated client session, loopback only, recovery client credentials only.

Open the forward with `kubectl --context "$NATIVE_CONTEXT" --kubeconfig "$NATIVE_KUBECONFIG" -n keycloak port-forward --address 127.0.0.1 svc/keycloak 38080:8080`.
Usage: env -i PATH=/usr/bin:/bin python3 keycloak_recovery_check.py RECOVERY_CREDENTIAL.json OUT.json PHASE

The process blocks public Keycloak name resolution throughout its recovery checks.
The operator opens the forward separately using native cluster access.
"""
import datetime, json, os, socket, sys, urllib.parse, urllib.request, uuid
from contextlib import contextmanager

if __package__:
    from .evidence import refuse_credential_output, write_report
else:
    from evidence import refuse_credential_output, write_report

B = "http://127.0.0.1:38080"
PUBLIC_HOST = "auth.tache.ai"
ISOLATED_ENVIRONMENT = {"PATH", "PWD", "SHLVL", "_", "LC_CTYPE"}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())


def evaluate(res):
    """The recovery check passes only when every measured condition holds."""
    return (res["environmentIsolated"] and res["publicOidcBlockedInSession"]
            and res["recoveryTokenStatus"] == 200 and res.get("adminReadStatus") == 200
            and {"master", "tache"} <= set(res.get("realmNames") or [])
            and res.get("namedAdministratorPresent") is True and res["wrongSecretStatus"] == 401)


def call(url, data=None, headers=None):
    try:
        try:
            response = OPENER.open(urllib.request.Request(url, data=data, headers=headers or {}), timeout=20)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            return response.status, response.read()
    except Exception as error:
        return type(error).__name__, b""


@contextmanager
def public_oidc_blocked():
    real_getaddrinfo = socket.getaddrinfo
    blocked_lookup = False

    def blocked(h, *a, **k):
        nonlocal blocked_lookup
        if isinstance(h, str) and h.rstrip(".").lower() == PUBLIC_HOST:
            blocked_lookup = True
            raise socket.gaierror("public OIDC blocked for isolated recovery session")
        return real_getaddrinfo(h, *a, **k)

    socket.getaddrinfo = blocked
    try:
        status, _ = call(f"https://{PUBLIC_HOST}/realms/tache/.well-known/openid-configuration")
        yield blocked_lookup and status == "URLError"
    finally:
        socket.getaddrinfo = real_getaddrinfo


def read_json(status, body, expected_type):
    if status != 200:
        return None
    try:
        value = json.loads(body)
    except (ValueError, RecursionError):
        return None
    return value if isinstance(value, expected_type) else None


def read_names(status, body, field):
    records = read_json(status, body, list)
    if records is None or any(
        not isinstance(record, dict) or not isinstance(record.get(field), str) for record in records
    ):
        return None
    return sorted(record[field] for record in records)


def main(cred_path, out_path, phase):
    refuse_credential_output(cred_path, out_path)
    with open(cred_path) as stream:
        cred = json.load(stream)
    env = sorted(os.environ)
    res = {"phase": phase, "capturedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
           "qualificationScope": "isolated-client-session", "testSessionId": str(uuid.uuid4()),
           "publicOidcBlockScope": "process-local",
           "environment": env, "environmentIsolated": set(env) <= ISOLATED_ENVIRONMENT,
           "sessionCredential": "recovery client " + cred["clientId"] + " only",
           "transport": "loopback port-forward 127.0.0.1:38080 -> svc/keycloak:8080, opened by the operator with native cluster access"}
    def form(secret):
        return urllib.parse.urlencode({
            "grant_type": "client_credentials", "client_id": cred["clientId"], "client_secret": secret,
        }).encode()

    token_url = B + "/realms/master/protocol/openid-connect/token"
    with public_oidc_blocked() as blocked:
        res["publicOidcBlockedInSession"] = blocked
        status, body = call(token_url, form(cred["clientSecret"]))
        res["recoveryTokenStatus"] = status
        token = (read_json(status, body, dict) or {}).get("access_token")
        if isinstance(token, str) and token:
            auth = {"Authorization": "Bearer " + token}
            status, body = call(B + "/admin/realms", headers=auth)
            res["adminReadStatus"] = status
            res["realmNames"] = read_names(status, body, "realm")
            status, body = call(B + "/admin/realms/master/users?username=jpiquot&exact=true", headers=auth)
            res["namedAdministratorPresent"] = "jpiquot" in (read_names(status, body, "username") or ())
        res["wrongSecretStatus"] = call(token_url, form("wrong"))[0]
    res["pass"] = evaluate(res)
    write_report(out_path, res, indent=2)
    print(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    raise SystemExit(0 if main(*sys.argv[1:4])["pass"] else 1)
