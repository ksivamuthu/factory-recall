"""Partner API: GET /partner/policies/P-100/documents (X-User is the policyholder who gave consent)"""
import datetime, json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

POLICIES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")))
HISTORY_YEARS = 7       # brokers asked for past schedules when this API was built


def today():
    return datetime.date.fromisoformat(os.environ.get("DEMO_TODAY", datetime.date.today().isoformat()))


def in_window(policy):
    if policy["ended_on"] is None:
        return True
    ended, now = datetime.date.fromisoformat(policy["ended_on"]), today()
    return (ended.year + HISTORY_YEARS, ended.month, ended.day) >= (now.year, now.month, now.day)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parts, user = self.path.strip("/").split("/"), self.headers.get("X-User")
        if parts == ["health"]:
            return self.reply(200, {"ok": True})
        if len(parts) != 4 or parts[:2] != ["partner", "policies"] or parts[3] != "documents":
            return self.reply(404, {})
        if not user:
            return self.reply(401, {"documents": []})
        policy = POLICIES.get(parts[2])
        if policy and policy["owner"] != user:
            return self.reply(403, {"documents": []})
        if not policy or not in_window(policy):
            return self.reply(404, {"documents": []})
        self.reply(200, {"documents": policy["documents"]})

    def reply(self, status, body):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", 8000))), Handler).serve_forever()
