# Factory recall lab

Companion to "Your Software Factory Needs a Recall Plan". A specification was wrong. Three services were built from it.
This repository finds which are affected, corrects them, and closes only when the corrected images are running.

Needs Git, Docker with Compose, Python 3.13, pytest, pyyaml and jsonschema. OpenSpec 2.4.2 is needed only to change specifications.
All people, policies and rules here are made up.

## Replay it

    ./replay.sh

One command, no agent and no credentials. In a scratch folder it delivers the original services, corrects the specification,
opens the recall, applies the two corrections, deploys the portal only (recall stays open), then deploys mobile (recall closes).
The corrections are the commits the Claude agents made in the original run, applied as fixtures and labelled `replayed-agent-commit`.
It needs this repository's full history, so clone without `--depth`. It picks free ports, uses its own Compose project and image names,
and removes only the containers and images it created. It fails if a step that should be refused is allowed, or if the last status is anything other than plain `CLOSED`.
It adds one step the original run did not have: it pauses the portal container to show that a service that can't answer is `INCONCLUSIVE`, not affected.
Commit and image IDs differ on every machine. 

| Evidence | What it is |
| --- | --- |
| `1-` to `4-` | The original run, made at commit `58aac8e` |
| `5-boundary.txt` | Added later: the seven-year boundary rule and its tests, against original and corrected source |
| `6-inconclusive.txt` | Added later: `assess` logic against endpoints that refuse, drop, crash or return junk |
| `7-ci-simulation.txt` | Added later: the CI script run locally, not on GitHub |
| `8-ofs-check-rejects.txt` | Added later: `ofs.py check` refusing four broken versions of the factory files |
| `replay.txt` | One full replay with the current `factory.py` |

## The factory as Open Factory Spec files

`ofs/` defines this factory in the [Open Factory Spec](https://github.com/warpdotdev/open-factory-spec) v0.2.0 format: five workers, seven stages, one human gate and two automations.
Ordinary work and a recall enter at different stages and leave through the same `verify` and `ship` stages.

    python3 factory/ofs.py check                               validate against the official v0.2.0 schemas and cross-file rules
    python3 factory/ofs.py start correct portal --recall R-001   check the specification, write runs/run-NNN.json, print the agent's task
    python3 factory/factory.py deliver portal --run run-002      ship what that run produced; refused if its specification was withdrawn since

`start` writes the note before the agent gets the task, so the note says which specification, worker and skill versions the run was given.

What this does not do:

- `factory/ofs.py` is a small local reader. It does not route between stages, wait at the human gate, run hooks or listen for GitHub events. It prints the task and something else has to give it to an agent.
- The tree has not been run in Warp Factories or any other Open Factory Spec runtime. `check` covers the schemas and the rules listed in the file, not every rule in the specification.
- Stage transitions in the specification are written in plain language and followed by an agent. So the checks that matter (withdrawn revision, scope, tests, closure) stay in `factory.py`, where an agent's judgment can't skip them.
- In `replay.sh`, the two corrections are still the commits that Claude agents made on 28 December 2026. No agent has worked from these run notes yet.
- The specification has no field for a delivery record or a recall. `x-recall` uses its `x-` extension prefix and means nothing to other tools.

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


## Design notes for a real factory

Nothing in this section is built here. It is the detail behind the article's "how this fits" section.

### What can be recalled

| What was defective | Example | How you find where it went |
| --- | --- | --- |
| Component | Vulnerable library or base image | SBOM, dependency inventory, VEX |
| Implementation | Faulty authorization pattern | Code analysis, conformance tests, lineage |
| Feature | Wrong business requirement | Specification history, acceptance tests |
| Process | Wrong verification policy or agent workflow | Execution records, policy versions |

### Existing building blocks

| Need | Existing building block | Where it stops |
| --- | --- | --- |
| Living specifications | [OpenSpec](https://github.com/Fission-AI/OpenSpec), [Spec Kit](https://github.com/github/spec-kit) | Manages the change, doesn't find what was built from the old version |
| Repeatable agent tasks | [Agent Skills](https://agentskills.io/) | Instructions to an agent. They don't enforce anything |
| Execution evidence | [Copilot hooks](https://docs.github.com/en/copilot/concepts/customizations/hooks), [Claude Code hooks](https://code.claude.com/docs/en/hooks), OpenTelemetry | Shows what was observed. It can have gaps |
| Vocabulary for lineage | [W3C PROV-O](https://www.w3.org/TR/prov-o/) | You still have to capture the data |
| Artifact provenance | [SLSA](https://slsa.dev/), [in-toto](https://github.com/in-toto/attestation), [GitHub artifact attestations](https://docs.github.com/en/actions/concepts/security/artifact-attestations) | Ties an artifact to its build, not to the decision behind it |
| Vulnerability status | [OpenVEX](https://github.com/openvex/spec) | Components only |
| Delivery events | [CDEvents](https://cdevents.dev/) | Transport, not judgment |

### A run record captured when the agent starts

The wrapper that launches the agent resolves the commits, saves them with the session ID, and then hands over the task.
CI and deployment add the rest. The requirement has its own ID because a typo fix changes a file's commit and not its rule.
The record proves which inputs were pinned and handed over. It can't prove what the model paid attention to.

```json
{
  "requirement": "POL-DOC-ACCESS",
  "specification": "policy-specs/policy-documents/spec.md@<commit>",
  "skills": { "recall-remediation": "<commit>" },
  "run": { "runtime": "copilot", "session": "<session id>" },
  "output": { "pull_request": "portal#<number>", "commit": "<commit>" },
  "artifact": "sha256:<digest>",
  "environments": ["production"]
}
```

### The recall issue

People read the issue. Verdicts, attempts, locks and digests belong in a store that automation reads and writes. A ticked box enforces nothing.

```markdown
Recall R-001: eligible historical documents were left out
Owner: <recall owner>       Approved by: <product owner>
Withdrawn: 0471193          Replaced by: e45c96b
- [ ] portal   affected     portal-team
- [ ] mobile   affected     mobile-team
- [x] partner  unaffected   partner-team
```

### Promoting tests that are meant to fail

The corrected tests fail on portal and mobile until those services are corrected. If every check is required everywhere, the first
correction can never merge, because the other service is still failing. The sequence in `ci.yml` and `.github/acceptance.sh`:

1. The corrected specification and its tests merge first, in their own pull request, approved by the specification and test owners. That pull request changes no service.
2. `main` now fails for portal and mobile. That is the honest state while the recall is open.
3. A corrective pull request is judged with the approved tests from its base branch. It must pass for every service it changes. For a service it doesn't touch, a failure is reported and doesn't block.

This works here because the services share no code. If they did, a change to the shared code would have to count as a change to each service.
A pull request can also edit the workflow itself, so a ruleset must require code owner review for `.github/`, `acceptance/` and `openspec/`.
CODEOWNERS uses placeholder teams and blocks nothing by itself. In separate repositories, pin a central, protected test revision instead.
The script was run locally. The workflow has not run on GitHub.

### A Copilot version

1. A workflow lists the candidates and runs the acceptance tests against each one.
2. A headless Copilot CLI job audits a failing or inconclusive service with read-only permissions, and posts its evidence on the issue.
3. The service owner approves. Only then does Copilot cloud agent get a correction task in that repository.
4. Required checks and the owner's review decide the merge.
5. After deployment, a job compares the running digest with the corrected one and tests the live service. Only then can the issue close.

Hooks are available in the Copilot app, Copilot CLI, Copilot cloud agent and VS Code (preview), but the supported events differ by surface.
Check the hooks reference for the surface you use, and keep the withdrawn-revision check in CI as well, where no surface can skip it.
