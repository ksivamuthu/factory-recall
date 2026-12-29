"""Black-box client. Runs against source (SOURCE=dir) or a running service (URL=http://...)."""
import json, os, socket, subprocess, sys, time, urllib.error, urllib.request
import pytest

PATHS = {"portal": "/documents?policy={}",
         "mobile": "/m/v1/policies/{}/documents",
         "partner": "/partner/policies/{}/documents"}
SERVICE = os.environ["SERVICE"]


def fetch(url, user=None):
    req = urllib.request.Request(url, headers={"X-User": user} if user else {})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        if e.code >= 500:
            raise RuntimeError(f"server error {e.code}: no usable answer")
        return e.code, json.loads(e.read() or b"{}")


@pytest.fixture(scope="session")
def ask():
    url, proc = os.environ.get("URL"), None
    if not url:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
        proc = subprocess.Popen([sys.executable, os.path.join(os.environ["SOURCE"], "app.py")],
                                env={**os.environ, "PORT": str(port), "DEMO_TODAY": "2026-12-28"})
        url = f"http://127.0.0.1:{port}"
    deadline = time.time() + 10
    while True:
        try:
            fetch(url + "/health"); break
        except (OSError, RuntimeError, ValueError):
            if time.time() > deadline:
                if proc: proc.terminate()
                raise RuntimeError(f"{SERVICE} is not reachable")
            time.sleep(0.05)
    yield lambda policy, user=None: fetch(url + PATHS[SERVICE].format(policy), user)
    if proc:
        proc.terminate()
