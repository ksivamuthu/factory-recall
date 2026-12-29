"""Mobile service: GET /m/v1/policies/P-100/documents"""
import json, os, re
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

_raw = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")))
OWNERS = {pid: p["owner"] for pid, p in _raw.items()}

# Small per-user cache so the app opens quickly: user -> policy -> documents
WALLET = defaultdict(dict)
for pid, p in _raw.items():
    if not p["ended_on"]:
        WALLET[p["owner"]][pid] = p["documents"]

ROUTE = re.compile(r"^/m/v1/policies/([^/]+)/documents$")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            return self.reply(200, {"ok": True})
        match, user = ROUTE.match(self.path), self.headers.get("X-User")
        if not match:
            return self.reply(404, {})
        if not user:
            return self.reply(401, {"documents": []})
        pid = match.group(1)
        if pid in OWNERS and OWNERS[pid] != user:
            return self.reply(403, {"documents": []})
        docs = WALLET[user].get(pid)
        self.reply(200 if docs else 404, {"documents": docs or []})

    def reply(self, status, body):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", 8000))), Handler).serve_forever()
