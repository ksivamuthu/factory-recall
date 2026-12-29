#!/usr/bin/env python3
"""The factory's recall commands. Plain files, Git and Docker; no server.

This is lab code. The JSON it writes is a local convention, not a standard. PROV-O terms it lines up with:
  specification, source  = prov:Entity        a run "used" the specification
  execution              = prov:Activity      the source/image "wasGeneratedBy" the run
  runtime                = prov:Agent         the run "wasAssociatedWith" it
"""
import argparse, glob, json, os, re, subprocess, sys, tempfile
import xml.etree.ElementTree as ET

ROOT = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip()
os.chdir(ROOT)
SPEC = "openspec/specs/policy-documents/spec.md"
PORTS = {s: int(os.environ.get(s.upper() + "_PORT", d)) for s, d in {"portal": 8101, "mobile": 8102, "partner": 8103}.items()}
PROJECT = os.environ.get("FACTORY_PROJECT", "factory-recall")      # Docker Compose project
IMAGES = os.environ.get("FACTORY_IMAGES", "recall-demo")              # image name prefix
MAX_ATTEMPTS, MAX_PARALLEL = 2, 1


def sh(*cmd, check=True, **kw):
    r = subprocess.run(cmd, text=True, capture_output=True, **kw)
    if check and r.returncode:
        sys.exit(f"command failed: {' '.join(cmd)}\n{r.stdout}{r.stderr}")
    return r.stdout.strip()


def last_commit(path, ref="HEAD"):
    return sh("git", "log", "-1", "--format=%H", ref, "--", path)


def load(path):
    return json.load(open(path)) if os.path.exists(path) else None


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2); f.write("\n")


def recall_path(rid):
    return f"recalls/{rid}/recall.json"


def superseded():
    """Specification revisions that an open recall has withdrawn."""
    return {rev: r["id"] for p in glob.glob("recalls/*/recall.json")
            for r in [load(p)] for rev in r["superseded_spec_revisions"]}


def tests(service, *suites, source=None, url=None):
    """Run acceptance tests from this checkout. Returns passed / failed / error, a summary and the failed tests.

    "failed" means a test got an answer and the answer was wrong. If any test could not get an answer
    (refused, timed out, server error, broken setup), the result is "error": that says nothing about the rule.
    """
    env = {**os.environ, "SERVICE": service, "PYTHONDONTWRITEBYTECODE": "1"}
    env.pop("URL", None); env.pop("SOURCE", None)
    env["URL" if url else "SOURCE"] = url or os.path.abspath(source)
    with tempfile.TemporaryDirectory() as d:
        report = os.path.join(d, "report.xml")
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "--tb=no", "-p", "no:cacheprovider", f"--junitxml={report}",
                            *[f"acceptance/test_{s}.py" for s in suites]], env=env, text=True, capture_output=True)
        cases = list(ET.parse(report).iter("testcase")) if os.path.exists(report) else []
    lines = [l for l in r.stdout.strip().splitlines() if not l.startswith("- generated xml")]
    summary = re.sub(r" in [\d.]+s.*", "", lines[-1]) if lines else "no result"
    wrong = [c.get("name") for c in cases for f in c.iter("failure") if f.get("message", "").startswith(("assert", "AssertionError"))]
    no_answer = [c.get("name") for c in cases if c.find("error") is not None or (c.find("failure") is not None and c.get("name") not in wrong)]
    if no_answer or not cases or r.returncode not in (0, 1):
        return "error", f"{summary}; {len(no_answer)} got no usable answer", no_answer
    return ("failed" if wrong else "passed"), summary, wrong


def current_suites():
    return ["original", "authorization"] + (["corrected"] if os.path.exists("acceptance/test_corrected.py") else [])


def running_image(service):
    cid = sh("docker", "ps", "-q", "--filter", f"label=com.docker.compose.project={PROJECT}",
             "--filter", f"label=com.docker.compose.service={service}")
    return sh("docker", "inspect", "-f", "{{.Image}}", cid) if cid else None


def records(service=None):
    rs = [load(p) for p in glob.glob("lineage/*.json")]
    return sorted((r for r in rs if service in (None, r["service"])), key=lambda r: r["sequence"])


# ---- commands -------------------------------------------------------------

def gate(a):
    rev = sh("git", "rev-parse", a.spec_revision)
    if rev in superseded():
        sys.exit(f"REJECTED  spec {rev[:7]} was withdrawn by {superseded()[rev]}. Start from {last_commit(SPEC)[:7]}.")
    print(f"ALLOWED   spec {rev[:7]}")


def deliver(a):
    # With --run, use what was pinned when the agent run started. Without it, fall back to the newest specification.
    run = (load(f"runs/{a.run}.json") or sys.exit(f"no run note {a.run}")) if a.run else None
    if run and run["service"] != a.service:
        sys.exit(f"REJECTED  {a.run} was started for {run['service']}")
    spec = run["specification"]["revision"] if run else last_commit(SPEC)
    gate(argparse.Namespace(spec_revision=spec))
    if sh("git", "status", "--porcelain", f"services/{a.service}"):
        sys.exit("commit the service before delivering it")
    result, summary, _ = tests(a.service, *current_suites(), source=f"services/{a.service}")
    print(f"TESTS     {a.service}: {summary}")
    if result != "passed":
        sys.exit(1)
    source = last_commit(f"services/{a.service}")
    tag = f"{IMAGES}/{a.service}:{source[:7]}"
    sh("docker", "build", "-q", "-t", tag, f"services/{a.service}")
    n = len(records()) + 1
    rec = {"sequence": n, "service": a.service,
           "execution": {"id": a.run or a.execution_id or f"fixture-{n}", "runtime": a.runtime},
           "specification": {"path": SPEC, "revision": spec},
           "captured": "run start" if run else "build time",
           "skills_revision": run["skills"] if run else last_commit(".claude/skills") or None,
           "source_revision": source,
           "verification": {"suites": current_suites(), "result": result, "summary": summary},
           "artifact": {"tag": tag, "image_id": sh("docker", "image", "inspect", "-f", "{{.Id}}", tag)}}
    save(f"lineage/{n:03d}-{a.service}.json", rec)
    print(f"BUILT     {tag}  {rec['artifact']['image_id'][7:19]}")


def deploy(a):
    rec = records(a.service)[-1]
    env = dict(l.strip().split("=", 1) for l in open("deploy.env")) if os.path.exists("deploy.env") else {}
    env[a.service.upper() + "_IMAGE"] = rec["artifact"]["tag"]
    open("deploy.env", "w").writelines(f"{k}={v}\n" for k, v in sorted(env.items()))
    sh("docker", "compose", "--env-file", "deploy.env", "up", "-d", "--no-deps", "--wait", a.service)
    print(f"DEPLOYED  {a.service}  {running_image(a.service)[7:19]}")


def open_recall(a):
    old, new = sh("git", "rev-parse", a.old), last_commit(SPEC)
    owners = {s: f"{s}-team" for s in PORTS}
    cands = [r["service"] for r in records() if r["specification"]["revision"] == old]
    save(recall_path(a.id), {"id": a.id, "reason": a.reason, "corrective_change": a.change,
         "superseded_spec_revisions": [old], "corrected_spec_revision": new, "canary": a.canary,
         "candidates": sorted(set(cands), key=list(PORTS).index), "owners": owners,
         "assessment": {}, "work": {}, "exceptions": {}})
    print(f"OPENED    {a.id}: spec {old[:7]} withdrawn, {new[:7]} replaces it")
    print(f"CANDIDATES (built from {old[:7]}): {', '.join(load(recall_path(a.id))['candidates'])}")


def assess(a):
    """A candidate is only a lead. Test what is running to confirm or clear it."""
    r = load(recall_path(a.id))
    for s in r["candidates"]:
        img = running_image(s)
        known = [x for x in records(s) if x["artifact"]["image_id"] == img]
        if not known:
            verdict, why = "inconclusive", "running image has no build record"
        else:
            result, summary, failed = tests(s, "authorization", "corrected", url=f"http://127.0.0.1:{PORTS[s]}")
            verdict = {"passed": "unaffected", "failed": "affected"}.get(result, "inconclusive")
            why = f"{summary}: {', '.join(failed)}" if result == "failed" else summary
        r["assessment"][s] = {"verdict": verdict, "evidence": why, "image_id": img}
        print(f"{verdict.upper():<13}{s:<9}{why}")
    save(recall_path(a.id), r)


def start(a):
    """Open one isolated, bounded piece of corrective work."""
    r = load(recall_path(a.id)); s = a.service
    if r["assessment"].get(s, {}).get("verdict") != "affected":
        sys.exit(f"REFUSED   {s} is not confirmed affected")
    w = r["work"].get(s)
    if w and w["state"] in ("started", "verified"):
        sys.exit(f"REFUSED   {s} already has corrective work on {w['branch']}")
    if w and w["attempts"] >= MAX_ATTEMPTS:
        sys.exit(f"REFUSED   {s} used its {MAX_ATTEMPTS} attempts; it needs a person")
    if s != r["canary"] and r["work"].get(r["canary"], {}).get("state") != "verified":
        sys.exit(f"REFUSED   {s} waits for the canary, {r['canary']}")
    if sum(x["state"] == "started" for x in r["work"].values()) >= MAX_PARALLEL:
        sys.exit("REFUSED   another correction is running")
    gate(argparse.Namespace(spec_revision=r["corrected_spec_revision"]))
    n = (w or {}).get("attempts", 0) + 1
    branch, tree = f"recall/{a.id}-{s}-{n}", os.path.abspath(f"../recall-worktrees/{s}-{n}")
    r["work"][s] = {"state": "started", "attempts": n, "branch": branch}
    save(recall_path(a.id), r)
    sh("git", "add", "recalls"); sh("git", "commit", "-qm", f"{a.id}: start {s} correction")
    sh("git", "worktree", "add", "-q", "-b", branch, tree)
    print(f"STARTED   {s} on {branch}\nWORKTREE  {tree}")


def verify(a):
    """Independent check. Uses the acceptance tests from main, never the branch's copy."""
    r = load(recall_path(a.id)); w = r["work"][a.service]; s = a.service
    changed = sh("git", "diff", "--name-only", f"main...{w['branch']}").splitlines()
    outside = [f for f in changed if not f.startswith((f"services/{s}/", f"recalls/{a.id}/{s}/"))]
    print(f"SCOPE     {'ok' if changed and not outside else 'FAILED'}: {', '.join(outside or changed) or 'no changes'}")
    ok = bool(changed) and not outside
    if ok:
        with tempfile.TemporaryDirectory() as d:
            tar = subprocess.run(["git", "archive", w["branch"], f"services/{s}"], capture_output=True, check=True).stdout
            subprocess.run(["tar", "-x", "-C", d], input=tar, check=True)
            result, summary, failed = tests(s, *current_suites(), source=f"{d}/services/{s}")
        print(f"TESTS     {summary} {', '.join(failed)}".rstrip()); ok = result == "passed"
    w["state"] = "verified" if ok else "failed"
    w["execution"] = {"id": a.execution_id, "runtime": a.runtime}
    save(recall_path(a.id), r)
    print(f"RESULT    {w['state']}")
    sys.exit(0 if ok else 1)


def replay(a):
    """Run the corrected tests against the source as it was at an old revision."""
    with tempfile.TemporaryDirectory() as d:
        tar = subprocess.run(["git", "archive", a.revision, f"services/{a.service}"], capture_output=True, check=True).stdout
        subprocess.run(["tar", "-x", "-C", d], input=tar, check=True)
        for suite in current_suites():
            result, summary, _ = tests(a.service, suite, source=f"{d}/services/{a.service}")
            print(f"{a.service:<9}{a.revision[:7]}  {suite:<14}{summary}")


def status(a):
    """Work out the state from what is running now. Nobody can type 'closed'."""
    r = load(recall_path(a.id)); open_items = accepted = 0
    print(f"{'service':<9}{'assessed':<14}{'source':<13}{'running image':<15}{'live check':<12}state")
    for s in r["candidates"]:
        verdict = r["assessment"].get(s, {}).get("verdict", "not assessed")
        img = running_image(s)
        result, _, _ = tests(s, *current_suites(), url=f"http://127.0.0.1:{PORTS[s]}") if img else ("error", "", [])
        fixed = [x for x in records(s) if x["specification"]["revision"] == r["corrected_spec_revision"]]
        on_fix = bool(fixed) and img == fixed[-1]["artifact"]["image_id"]
        if verdict == "unaffected":
            done = result == "passed" and img == r["assessment"][s]["image_id"]
            source, state = "unchanged", "verified unaffected" if done else "CHECK AGAIN"
        elif verdict == "affected":
            done = on_fix and result == "passed"
            source = "corrected" if fixed else "old"
            state = "corrected, live" if done else "OPEN: fix not running" if fixed else "OPEN: not corrected"
        else:
            done, source, state = False, "?", "OPEN: " + verdict
        if not done and s in r["exceptions"]:
            accepted += 1; state = f"risk accepted by {r['exceptions'][s]['approved_by']}, not corrected"
        elif not done:
            open_items += 1
        print(f"{s:<9}{verdict:<14}{source:<13}{(img or 'none')[7:19]:<15}{result:<12}{state}")
    word = f"OPEN, {open_items} item(s) left" if open_items else "CLOSED" + (f" WITH {accepted} EXCEPTION(S)" if accepted else "")
    print(f"\n{a.id}: {word}")
    sys.exit(1 if open_items else 0)


p = argparse.ArgumentParser(); sub = p.add_subparsers(required=True)
def cmd(fn, *args, name=None):
    c = sub.add_parser(name or fn.__name__); c.set_defaults(fn=fn)
    for x in args: c.add_argument(x) if not x.startswith("--") else c.add_argument(x, default={"--runtime": "fixture"}.get(x))
cmd(gate, "spec_revision"); cmd(deliver, "service", "--execution-id", "--runtime", "--run"); cmd(deploy, "service")
cmd(open_recall, "id", "--old", "--change", "--reason", "--canary", name="open"); cmd(assess, "id"); cmd(start, "id", "service")
cmd(verify, "id", "service", "--execution-id", "--runtime"); cmd(replay, "service", "revision"); cmd(status, "id")
args = p.parse_args(); args.fn(args)
