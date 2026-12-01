"""External probes: every closed administrative path/alias must be refused or not routed, for GET and POST, on every public host.

Usage: external_probe.py OUT.json [--public-ip IP] [--vantage DESCRIPTION]
"""
import argparse, collections, datetime, http.client, json, socket, ssl, urllib.request

if __package__:
    from .evidence import write_report
else:
    from evidence import write_report

PUB = "82.67.127.189"
KEYCLOAK_HOST = "auth.tache.ai"
CONSOLE_HOST = "kube.hexalith.com"
# Public prefixes deliberately routed to Keycloak; a backend refusal of an alias under them is not admin exposure.
APPROVED_PREFIXES = {KEYCLOAK_HOST: ("/realms/tache", "/resources")}
TRAEFIK_NOT_ROUTED = b"404 page not found\n"
PATHS = {
 KEYCLOAK_HOST: ["/", "/admin", "/admin/", "/admin/master/console/", "/admin/realms", "/admin/realms/master", "/admin/serverinfo",
   "/%61dmin/", "/admin%2F", "/ADMIN/", "//admin/", "/./admin/", "/admin/..;/admin/",
   "/realms/master", "/realms/master/", "/realms/master/protocol/openid-connect/token", "/realms/master/protocol/openid-connect/token/",
   "/realms/master/.well-known/openid-configuration", "/realms/master/protocol/openid-connect/certs",
   "/realms/master/protocol/openid-connect/auth", "/realms/%6daster/protocol/openid-connect/token", "/realms/Master/protocol/openid-connect/token",
   "/realms/tache/../master/protocol/openid-connect/token", "/realms/tache/..%2Fmaster/protocol/openid-connect/token",
   "/realms/tache/%2e%2e/master/protocol/openid-connect/token", "/realms/tache/..%2F..%2Fadmin/master/console/",
   "/realms/tache/%2e%2e/%2e%2e/admin/realms",
   "/resources/..%2F..%2Fadmin/master/console/", "/resources/%2e%2e/admin/realms", "/resources/../admin/",
   "/resources/..%2Frealms/master/protocol/openid-connect/token",
   "/js/", "/health", "/health/ready", "/metrics", "/robots.txt", "/welcome"],
 CONSOLE_HOST: ["/", "/login", "/kapis/", "/api/v1/namespaces", "/oauth/token"],
}
# Host-header variants that could hit a default or catch-all router.
HOST_VARIANTS = ["auth.tache.ai.", "AUTH.TACHE.AI", "kube.hexalith.com.", "KUBE.HEXALITH.COM", "unknown.invalid"]
VARIANT_PATHS = ["/admin/", "/realms/master", "/login"]


def classify(r, results_by_key):
    """Return the closure verdict for one probe result; only 'not-routed', 'redirect-to-closed-https' and
    'approved-prefix-backend-refusal' count as closed."""
    status = r["status"]
    if isinstance(status, str):
        return "inconclusive"
    if status == 404 and r["traefikNotRouted"]:
        return "not-routed"
    if r["port"] == 80 and status in (301, 302, 308) and r["redirectToRequestHttps"]:
        method = "GET" if status in (301, 302) and r["method"] == "POST" else r["method"]
        https = results_by_key.get((r["host"], 443, method, r["path"]))
        return "redirect-to-closed-https" if https and https["verdict"] in ("not-routed", "approved-prefix-backend-refusal") else "redirect-to-open"
    prefixes = APPROVED_PREFIXES.get(r["host"], ())
    if status == 404 and not r.get("jsonResponse") and any(
        r["path"] == prefix or r["path"].startswith(prefix + "/") for prefix in prefixes
    ):
        return "approved-prefix-backend-refusal"
    if status == 405 and r["method"] == "POST" and "/resources" in prefixes and r["path"].startswith("/resources/"):
        return "approved-prefix-backend-refusal"
    return "open"


CLOSED = {"not-routed", "redirect-to-closed-https", "approved-prefix-backend-refusal"}
VERIFIED_TLS = ssl.create_default_context()
CONSOLE_ROUTING_TLS = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
CONSOLE_ROUTING_TLS.check_hostname = False
CONSOLE_ROUTING_TLS.verify_mode = ssl.CERT_NONE


def req(host, method, path, port=443, sni=None, *, public_ip=PUB):
    """Send one request to the public IP with the given Host header (and SNI on 443); return a result record."""
    rec = {"host": host, "port": port, "method": method, "path": path, "status": None,
           "redirectToRequestHttps": False, "traefikNotRouted": False, "jsonResponse": False}
    try:
        server_name = sni or host.rstrip(".")
        context = VERIFIED_TLS if server_name.lower() == KEYCLOAK_HOST else CONSOLE_ROUTING_TLS
        c = http.client.HTTPConnection(host, port, timeout=15)
        with socket.create_connection((public_ip, port), timeout=15) as raw:
            c.sock = context.wrap_socket(raw, server_hostname=server_name) if port == 443 else raw
            try:
                c.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
                c.putheader("Host", host)
                c.putheader("User-Agent", "story-4-2-closure-probe")
                body = b"grant_type=password&client_id=admin-cli&username=x&password=y" if method == "POST" else b""
                if method == "POST":
                    c.putheader("Content-Type", "application/x-www-form-urlencoded")
                c.putheader("Content-Length", str(len(body)))
                c.endheaders(body)
                with c.getresponse() as resp:
                    limit = len(TRAEFIK_NOT_ROUTED) + 1
                    body = resp.read(limit)
                    content_type = (resp.getheader("Content-Type") or "").split(";", 1)[0].strip().lower()
                    stripped = body.lstrip()
                    json_response = (content_type == "application/json" or content_type.endswith("+json")
                                     or stripped.startswith((b"{", b"["))
                                     or (len(body) == limit and not stripped))
                    rec.update(status=resp.status, traefikNotRouted=body == TRAEFIK_NOT_ROUTED and not json_response,
                               jsonResponse=json_response,
                           redirectToRequestHttps=resp.getheader("Location") == f"https://{host}{path}")
            finally:
                c.close()
    except Exception as e:
        rec["status"] = type(e).__name__
    return rec


def public_dns(name):
    """Public A/AAAA answers via DNS-over-HTTPS (the LAN resolver returns private addresses)."""
    out = {"status": {}, "hasAnswer": {}}
    for t, code in (("A", 1), ("AAAA", 28)):
        q = urllib.request.Request(f"https://cloudflare-dns.com/dns-query?name={name}&type={t}", headers={"accept": "application/dns-json"})
        try:
            with urllib.request.urlopen(q, timeout=15) as r:
                response = json.load(r)
            status = response["Status"]
            answers = response.get("Answer")
            if answers is None:
                answers = []
            if type(status) is not int or not isinstance(answers, list) or any(
                not isinstance(answer, dict) or type(answer.get("type")) is not int
                or not isinstance(answer.get("data"), str) for answer in answers
            ):
                raise ValueError("invalid DNS response")
            addresses = sorted(answer["data"] for answer in answers if answer["type"] == code)
        except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, RecursionError) as error:
            status, answers, addresses = type(error).__name__, [], []
        out["status"][t] = status
        out["hasAnswer"][t] = bool(answers)
        out[t] = addresses
    return out


def dns_matches(host, answers, public_ip=PUB):
    status = answers["status"]
    if host == CONSOLE_HOST:
        return status == {"A": 3, "AAAA": 3} and not any(answers["hasAnswer"].values())
    return status == {"A": 0, "AAAA": 0} and answers["A"] == [public_ip] and not answers["AAAA"]


def main(out_path, public_ip=PUB, vantage=None):
    dns = {h: public_dns(h) for h in PATHS}
    dns_ok = all(dns_matches(h, answers, public_ip) for h, answers in dns.items())
    control = req(KEYCLOAK_HOST, "GET", "/realms/tache/.well-known/openid-configuration", public_ip=public_ip)
    control_ok = control["status"] == 200
    results = [req(h, m, p, port, public_ip=public_ip)
               for h, ps in PATHS.items() for p in ps for m in ("GET", "POST") for port in (443, 80)]
    results += [req(h, m, p, port, sni=KEYCLOAK_HOST, public_ip=public_ip)
                for h in (*HOST_VARIANTS, public_ip) for p in VARIANT_PATHS for m in ("GET", "POST") for port in (443, 80)]
    by_key = {}
    for r in sorted(results, key=lambda r: r["port"] != 443):  # HTTPS verdicts first, redirects consult them
        r["verdict"] = classify(r, by_key)
        by_key[(r["host"], r["port"], r["method"], r["path"])] = r
    bad = [r for r in results if r["verdict"] not in CLOSED]
    out = {"capturedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
           "vantage": vantage if vantage is not None else f"LAN client via public IP {public_ip} (hairpin)",
           "publicDns": dns, "publicDnsMatches": dns_ok, "positiveControl": {"path": control["path"], "status": control["status"], "pass": control_ok},
           "probeCount": len(results), "verdictCounts": dict(collections.Counter(r["verdict"] for r in results)),
           "notClosed": bad, "pass": control_ok and dns_ok and not bad, "results": results}
    write_report(out_path, out, indent=1)
    print("probes", len(results), "notClosed", len(bad), "control", control["status"], "dns", dns_ok, "pass", out["pass"])
    for r in bad:
        print("  OPEN?", r)
    print(out["verdictCounts"])
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out_path")
    parser.add_argument("--public-ip", default=PUB)
    parser.add_argument("--vantage")
    raise SystemExit(0 if main(**vars(parser.parse_args()))["pass"] else 1)
