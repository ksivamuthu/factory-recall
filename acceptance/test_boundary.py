"""The seven-year limit, with a clock the test controls. Runs against source only (SOURCE=dir).

The service is loaded once and keeps running while the date moves, so a stale cache would be caught.
"""
import http.server, importlib.util, json, os, shutil, threading
import pytest
from conftest import PATHS, SERVICE, fetch

pytestmark = pytest.mark.skipif(not os.environ.get("SOURCE"), reason="needs a controllable clock")
ENDED = {"P-900": "2020-06-15", "P-901": "2020-02-29"}


@pytest.fixture
def ask_on(tmp_path, monkeypatch):
    src = shutil.copytree(os.environ["SOURCE"], tmp_path / "service")
    data = json.loads((src / "data.json").read_text())
    data |= {p: {"owner": "asha", "ended_on": d, "documents": [f"schedule-{p}"], "restricted": [f"hidden-{p}"]}
             for p, d in ENDED.items()}
    (src / "data.json").write_text(json.dumps(data))
    monkeypatch.setenv("DEMO_TODAY", "2026-12-28")
    spec = importlib.util.spec_from_file_location("service_under_test", src / "app.py")
    app = importlib.util.module_from_spec(spec); spec.loader.exec_module(app)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def ask(day, policy, user="asha"):
        monkeypatch.setenv("DEMO_TODAY", day)
        return fetch(f"http://127.0.0.1:{server.server_port}" + PATHS[SERVICE].format(policy), user)
    yield ask
    server.shutdown(); server.server_close()


def test_seventh_anniversary_is_the_last_day(ask_on):
    status, body = ask_on("2027-06-15", "P-900")
    assert status == 200 and body["documents"] == ["schedule-P-900"]

def test_policy_ages_out_while_the_service_is_running(ask_on):
    assert ask_on("2027-06-15", "P-900")[0] == 200
    status, body = ask_on("2027-06-16", "P-900")
    assert status == 404 and not body["documents"]

def test_29_february_ends_on_28_february(ask_on):
    assert ask_on("2027-02-28", "P-901")[0] == 200
    status, body = ask_on("2027-03-01", "P-901")
    assert status == 404 and not body["documents"]

def test_other_user_is_refused_on_the_last_day(ask_on):
    status, body = ask_on("2027-06-15", "P-900", "ben")
    assert status == 403 and not body["documents"]
