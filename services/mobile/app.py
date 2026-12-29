"""Mobile service: GET /m/v1/policies/P-100/documents"""
import datetime, json, os, re
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

_raw = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")))
OWNERS = {pid: p["owner"] for pid, p in _raw.items()}

# Small per-user cache so the app opens quickly: user -> policy -> (end date, documents)
WALLET = defaultdict(dict)
for pid, p in _raw.items():
    WALLET[p["owner"]][pid] = (p["ended_on"], p["documents"])

ROUTE = re.compile(r"^/m/v1/policies/([^/]+)/documents$")
HISTORY_YEARS = 7


def today():
    return datetime.date.fromisoformat(os.environ.get("DEMO_TODAY", datetime.date.today().isoformat()))


def in_window(ended_on):
    """Active, or ended within the last seven years. Checked per request because the cache outlives the day."""
    if not ended_on:
        return True
    ended, now = datetime.date.fromisoformat(ended_on), today()
    return (ended.year + HISTORY_YEARS, ended.month, ended.day) >= (now.year, now.month, now.day)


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
        ended_on, docs = WALLET[user].get(pid, (None, []))
        if not in_window(ended_on):
            docs = []
        self.reply(200 if docs else 404, {"documents": docs})

    def reply(self, status, body):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", 8000))), Handler).serve_forever()
