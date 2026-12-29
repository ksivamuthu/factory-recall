# Factory recall lab

Companion to "Your Software Factory Needs a Recall Plan". A specification was wrong. Three services were built from it.
This repository finds which are affected, corrects them, and closes only when the corrected images are running.

Needs Git, Docker with Compose, Python 3.13 and pytest. OpenSpec 2.4.2 is needed only to change specifications.
All people, policies and rules here are made up.

## Commands

    python3 factory/factory.py deliver <service>          test, build, record
    python3 factory/factory.py deploy <service>           run the latest recorded image
    python3 factory/factory.py open <id> --old <rev> --change <name> --canary <service> --reason "..."
    python3 factory/factory.py assess <id>                affected / unaffected / inconclusive
    python3 factory/factory.py start <id> <service>       isolated branch and worktree
    python3 factory/factory.py verify <id> <service>      scope check and independent tests
    python3 factory/factory.py status <id>                works out open or closed from running containers

To repeat it without an agent, use the Git history: the branches `recall/R-001-portal-1` and `recall/R-001-mobile-1` hold the corrections.
Image IDs will differ on your machine, so deliver and deploy the services again before `assess` or `status`.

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

- No test covers the exact seven-year boundary, or a policy that ages out while a service is running.
- `gate` protects only work that goes through `factory.py`.
- One repository and one machine. There is no signing, access control or retention policy.
