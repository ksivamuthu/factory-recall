# What was run, and what is missing

Back to the [README](../README.md).

## What was run, and what was not

- Run on 28 December 2026, locally: everything in `evidence/`, with real containers.
- Written by hand for the lab: the three original services. Their records say `fixture`.
- Done by Claude agents started from a Claude session: the feature audit and both corrections.
- The GitHub Actions workflow first ran on 29 December 2026, on `main`, and passed for all three services. Its pull request path was only simulated locally (`evidence/7-ci-simulation.txt`).
- Not run: GitHub issues, Copilot, and `claude -p` (not signed in where this was built).
- Owner review was not performed. In the lab, a verified branch is merged straight away.

Agent commands to try yourself, from the worktree that `start` prints:

    claude -p "Use the recall-remediation skill for recall R-001, service portal."
    copilot -p "Use the recall-remediation skill for recall R-001, service portal." --allow-tool='write, shell(python3:*), shell(git:*)' --no-ask-user

## Known gaps

- Without `--run`, `deliver` records the newest committed specification and skills **at build time**. With `--run`, it uses what was pinned when the run started. Neither proves what an agent paid attention to.
- `--execution-id` and `--runtime` are supplied by the caller and trusted.
- `start` refuses a second sequential start. It has no lock, so two processes at the same moment could both pass.
- The canary rule needs a verified branch. It does not wait for a healthy live deployment.
- `verify` uses the tests in the current checkout. Someone who can edit that checkout can edit the tests. It is a demonstration, not a security boundary.
- `recall.json`, including its exceptions, can be edited. The candidate list is fixed when the recall opens and cannot show services with no record.
- `CLOSED` means the tested scenarios pass on the running images. It is not proof that the whole business rule is met.
- The seven-year boundary was settled after the original run. `acceptance/test_boundary.py` covers the last day, the next day, 29 February and a policy that ages out while the service runs. These tests move the clock, so they run against source and not against the deployed containers. `deliver`, `verify` and `status` do not run them; run `SERVICE=portal SOURCE=$PWD/services/portal python3 -m pytest acceptance`.
- `assess` calls a service affected only when it answered and the answer was wrong. Refused connections, timeouts, 5xx responses and unreadable replies give `inconclusive`. A 4xx from a proxy or a wrong address could still look like a wrong answer.
- `gate` protects only work that goes through `factory.py`.
- One repository and one machine. There is no signing, access control or retention policy.

## Open Factory Spec

What this does not do:

- `factory/ofs.py` is a small local reader. It does not route between stages, wait at the human gate, run hooks or listen for GitHub events. It prints the task and something else has to give it to an agent.
- The tree has not been run in Warp Factories or any other Open Factory Spec runtime. `check` covers the schemas and the rules listed in the file, not every rule in the specification.
- Stage transitions in the specification are written in plain language and followed by an agent. So the checks that matter (withdrawn revision, scope, tests, closure) stay in `factory.py`, where an agent's judgment can't skip them.
- In `replay.sh`, the two corrections are still the commits that Claude agents made on 28 December 2026. No agent has worked from these run notes yet.
- The specification has no field for a delivery record or a recall. `x-recall` uses its `x-` extension prefix and means nothing to other tools.
