#!/usr/bin/env python3
"""Reads the Open Factory Spec files in ofs/. Two commands:

  check   validate the tree with the official v0.2.0 schemas, plus the cross-file rules this factory relies on
  start   start one stage for one service: check the specification, write a run note, print the agent's task

This is a small local reader, not a full Open Factory Spec runtime. It does not route between stages,
wait at human gates or listen for triggers. It prints the task; something else has to hand it to an agent.
"""
import argparse, glob, json, os, re, subprocess, sys
import yaml

ROOT = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip()
os.chdir(ROOT)
TREE, SPEC = "ofs", "openspec/specs/policy-documents/spec.md"


class Unique(yaml.SafeLoader):
    """The spec says duplicate keys must be rejected. PyYAML keeps the last one, so check."""
def mapping(loader, node, deep=False):
    keys = [loader.construct_object(k, deep=deep) for k, _ in node.value]
    if len(keys) != len(set(keys)):
        raise yaml.YAMLError(f"duplicate key near line {node.start_mark.line + 1}")
    return yaml.SafeLoader.construct_mapping(loader, node, deep)
Unique.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapping)


def read(path):
    text = open(path).read()
    if path.endswith(".md"):
        head, body = re.match(r"---\n(.*?)^---\n(.*)", text, re.S | re.M).groups()
        return yaml.load(head, Unique) or {}, body.strip()
    return yaml.load(text, Unique), ""


def name(path):
    return os.path.basename(os.path.dirname(path))


def commit(path):
    return subprocess.check_output(["git", "log", "-1", "--format=%H", "--", path], text=True).strip()


def factory():
    f, _ = read(f"{TREE}/factory.yaml")
    workers = {name(p): read(p) for p in sorted(glob.glob(f"{TREE}/workers/*/worker.md"))}
    return f, workers


def check(a):
    from jsonschema import Draft202012Validator
    from referencing import Registry, Resource
    schemas = {os.path.basename(p): json.load(open(p)) for p in glob.glob(f"{TREE}/schemas/*.json")}
    registry = Registry().with_resources((n, Resource.from_contents(s)) for n, s in schemas.items())
    problems = []
    def valid(path, schema):
        try:
            data, body = read(path)
        except (yaml.YAMLError, AttributeError) as e:
            problems.append(f"{path}: {e}"); return {}, ""
        errs = list(Draft202012Validator(schemas[schema], registry=registry).iter_errors(data))
        problems.extend(f"{path}: {'/'.join(map(str, e.path))} {e.message[:160]}" for e in errs)
        print(f"{'ok' if not errs else 'INVALID':<9}{path}")
        return data, body
    f, _ = valid(f"{TREE}/factory.yaml", "factory.schema.json")
    workers = {name(p): valid(p, "worker.schema.json")[0] for p in sorted(glob.glob(f"{TREE}/workers/*/worker.md"))}
    autos = {p: valid(p, "automation.schema.json")[0] for p in sorted(glob.glob(f"{TREE}/automations/*/automation.md"))}
    foremen = [w for w, d in workers.items() if d.get("workerRole") == "foreman"]
    if len(foremen) != 1: problems.append(f"need exactly one foreman, found {foremen}")
    bp = f.get("blueprint", {}); stages = bp.get("stages", {})
    if [bp.get("worker")] != foremen: problems.append("the blueprint must be driven by the foreman")
    edges = lambda to: [to] if isinstance(to, str) else [e["stage"] for e in to]
    for s, d in stages.items():
        if d["worker"] not in workers: problems.append(f"stage {s}: no worker {d['worker']}")
        if isinstance(d["prompt"], dict) and not os.path.isfile(f"{TREE}/{d['prompt']['file']}"): problems.append(f"stage {s}: missing {d['prompt']['file']}")
        problems += [f"stage {s}: unknown target {t}" for t in edges(d["to"]) if t != "end" and t not in stages]
    problems += [f"start: bad target {t}" for t in edges(bp["start"]["to"]) if t not in stages]
    seen, todo = set(), edges(bp["start"]["to"])
    while todo:
        s = todo.pop()
        if s in seen: continue
        seen.add(s); todo += edges(stages[s]["to"]) if s in stages else []
    if "end" not in seen: problems.append("end is not reachable")
    problems += [f"{p}: no stage {d['stage']}" for p, d in autos.items() if "stage" in d and d["stage"] not in stages]
    for p in glob.glob(f"{TREE}/skills/*/SKILL.md"):      # the same skills are kept where Claude Code and Copilot look
        if open(p).read() != open(f".claude/skills/{name(p)}/SKILL.md").read(): problems.append(f"{p} differs from .claude/skills")
    print("\n".join("PROBLEM  " + x for x in problems) or f"VALID    Open Factory Spec {f['schemaVersion']}: {len(workers)} workers, {len(stages)} stages, {len(autos)} automations")
    sys.exit(bool(problems))


def start(a):
    f, workers = factory()
    stage = f["blueprint"]["stages"].get(a.stage) or sys.exit(f"no stage {a.stage}")
    worker, (meta, system) = stage["worker"], workers[stage["worker"]]
    spec = a.spec or commit(SPEC)
    spec = subprocess.check_output(["git", "rev-parse", spec], text=True).strip()
    gate = subprocess.run([sys.executable, "factory/factory.py", "gate", spec], text=True, capture_output=True)
    if gate.returncode: sys.exit(gate.stderr.strip())
    harness = {**f["workerDefaults"].get("harness", {}), **meta.get("harness", {})}
    prompt = stage["prompt"] if isinstance(stage["prompt"], str) else open(f"{TREE}/{stage['prompt']['file']}").read().strip()
    skills = {name(p): commit(os.path.dirname(p)) for p in sorted(glob.glob(f"{TREE}/skills/*/SKILL.md")) if name(p) in system + prompt}
    folder = f["x-recall"]["runs"]; os.makedirs(folder, exist_ok=True)
    run = f"run-{len(glob.glob(f'{folder}/run-*.json')) + 1:03d}"
    note = {"run": run, "stage": a.stage, "worker": worker, "service": a.service, "recall": a.recall,
            "declared_harness": harness,
            "specification": {"path": SPEC, "revision": spec},
            "worker_revision": commit(f"{TREE}/workers/{worker}"), "blueprint_revision": commit(f"{TREE}/factory.yaml"),
            "skills": skills}
    with open(f"{folder}/{run}.json", "w") as o: json.dump(note, o, indent=2); o.write("\n")
    print(f"RUN       {run}  stage {a.stage}, worker {worker}, service {a.service}\nSPEC      {spec[:7]}")
    for s, c in skills.items(): print(f"SKILL     {s} {c[:7]}")
    task = prompt.replace("<service>", a.service).replace("<recall>", a.recall or "").replace("<run>", run)
    print("TASK\n" + "\n".join("  " + l for l in f"{system}\n\n{task}".splitlines()))


p = argparse.ArgumentParser(); sub = p.add_subparsers(required=True)
c = sub.add_parser("check"); c.set_defaults(fn=check)
c = sub.add_parser("start"); c.set_defaults(fn=start); c.add_argument("stage"); c.add_argument("service"); c.add_argument("--recall"); c.add_argument("--spec")
a = p.parse_args(); a.fn(a)
