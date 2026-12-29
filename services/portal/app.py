"""Customer portal: GET /documents?policy=P-100"""
import datetime, json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

POLICIES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")))
HISTORY_YEARS = 7


def today():
    return datetime.date.fromisoformat(os.environ.get("DEMO_TODAY", datetime.date.today().isoformat()))


def in_window(policy):
    if policy["ended_on"] is None:
        return True
    ended, now = datetime.date.fromisoformat(policy["ended_on"]), today()
    return (ended.year + HISTORY_YEARS, ended.month, ended.day) >= (now.year, now.month, now.day)


def documents_for(user, policy_id):
    policy = POLICIES.get(policy_id)
    if policy is None:
        return 404, []
    if policy["owner"] != user:
        return 403, []
    if not in_window(policy):      # active, or ended within the last seven years
        return 404, []
    return 200, policy["documents"]


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url, user = urlparse(self.path), self.headers.get("X-User")
        if url.path == "/health":
            return self.reply(200, {"ok": True})
        if url.path != "/documents":
            return self.reply(404, {})
        if not user:
            return self.reply(401, {"documents": []})
        status, docs = documents_for(user, parse_qs(url.query).get("policy", [""])[0])
        self.reply(status, {"documents": docs})

    def reply(self, status, body):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", 8000))), Handler).serve_forever()
