"""Lab-only authorizer. Never grants access. Logs synthetic labels only."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import ssl

expected = json.loads(Path("/lab/expected.json").read_text())


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        check = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        spec = check["spec"]
        ids = spec.get("extra", {}).get("authentication.kubernetes.io/credential-id", [])
        record = expected.get(spec["user"])
        match = bool(record and ids == [record["id"]])
        print(record["label"] if match else "unexpected", flush=True)
        response = json.dumps({"apiVersion": "authorization.k8s.io/v1", "kind": "SubjectAccessReview",
                               "status": {"allowed": False, "denied": True, "reason": "lab restriction"}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)


server = HTTPServer(("127.0.0.1", 9443), Handler)
context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
context.load_cert_chain("/lab/server.crt", "/lab/server.key")
server.socket = context.wrap_socket(server.socket, server_side=True)
print("ready", flush=True)
server.serve_forever()
