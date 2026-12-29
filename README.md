# Factory recall lab

Companion to "Your Software Factory Needs a Recall Plan". A specification was wrong. Three services were built from it.
This repository finds which are affected, corrects them, and closes only when the corrected images are running.

Needs Git, Docker with Compose, Python 3.13 and pytest. OpenSpec 2.4.2 is needed only to change specifications.
All people, policies and rules here are made up.

## Replay it

    ./replay.sh

One command, no agent and no credentials. In a scratch folder it delivers the original services, corrects the specification,
opens the recall, applies the two corrections, deploys the portal only (recall stays open), then deploys mobile (recall closes).
The corrections are the commits the Claude agents made in the original run, applied as fixtures and labelled `replayed-agent-commit`.
It needs this repository's full history, so clone without `--depth`. It picks free ports, uses its own Compose project,
removes only the containers and images it created, and fails if a step that should be refused is allowed.
Commit and image IDs differ on every machine. `evidence/replay.txt` is one replay; the other files in `evidence/` are the original run, made at commit `58aac8e`.

## Commands

    python3 factory/factory.py deliver <service>          test, build, record
    python3 factory/factory.py deploy <service>           run the latest recorded image
    python3 factory/factory.py open <id> --old <rev> --change <name> --canary <service> --reason "..."
    python3 factory/factory.py assess <id>                affected / unaffected / inconclusive
    python3 factory/factory.py start <id> <service>       isolated branch and worktree
    python3 factory/factory.py verify <id> <service>      scope check and independent tests
    python3 factory/factory.py status <id>                works out open or closed from running containers

## What was run, and what was not

- Run on 28 December 2026, locally: everything in `evidence/`, with real containers.
- Written by hand for the lab: the three original services. Their records say `fixture`.
- Done by Claude agents started from a Claude session: the feature audit and both corrections.
- Not run: the GitHub Actions workflow, GitHub issues, Copilot, and `claude -p` (not signed in where this was built).
- Owner review was not performed. In the lab, a verified branch is merged straight away.

Agent commands to try yourself, from the worktree that `start` prints:

    claude -p "Use the recall-remediation skill for recall R-001, service portal."
    copilot -p "Use the recall-remediation skill for recall R-001, service portal." --allow-tool='write, shell(python3:*), shell(git:*)' --no-ask-user

## Known gaps

- `deliver` records the newest committed specification and skills **at build time**. It does not prove what an agent read. Capture that when the run starts.
- `--execution-id` and `--runtime` are supplied by the caller and trusted.
- `start` refuses a second sequential start. It has no lock, so two processes at the same moment could both pass.
- The canary rule needs a verified branch. It does not wait for a healthy live deployment.
- `verify` uses the tests in the current checkout. Someone who can edit that checkout can edit the tests. It is a demonstration, not a security boundary.
- `recall.json`, including its exceptions, can be edited. The candidate list is fixed when the recall opens and cannot show services with no record.
- `CLOSED` means the tested scenarios pass on the running images. It is not proof that the whole business rule is met.
- No test covers the exact seven-year boundary, or a policy that ages out while a service is running.
- `gate` protects only work that goes through `factory.py`.
- One repository and one machine. There is no signing, access control or retention policy.
