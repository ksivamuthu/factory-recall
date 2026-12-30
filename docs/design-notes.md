# Design notes for a real factory

Nothing on this page is built in this repository, except the CI script in "Promoting tests that are meant to fail", which was run only locally.
It is extra detail for [Your Software Factory Needs a Recall Plan](https://www.sivamuthukumar.com/blog/software-factory-recall-plan).

## What can be recalled

| What was defective | Example | How you find where it went |
| --- | --- | --- |
| Component | Vulnerable library or base image | SBOM, dependency inventory, VEX |
| Implementation | Faulty authorization pattern | Code analysis, conformance tests, lineage |
| Feature | Wrong business requirement | Specification history, acceptance tests |
| Process | Wrong verification policy or agent workflow | Execution records, policy versions |

## Existing building blocks

| Need | Existing building block | Where it stops |
| --- | --- | --- |
| Living specifications | [OpenSpec](https://github.com/Fission-AI/OpenSpec), [Spec Kit](https://github.com/github/spec-kit) | Manages the change, doesn't find what was built from the old version |
| Repeatable agent tasks | [Agent Skills](https://agentskills.io/) | Instructions to an agent. They don't enforce anything |
| Execution evidence | [Copilot hooks](https://docs.github.com/en/copilot/concepts/customizations/hooks), [Claude Code hooks](https://code.claude.com/docs/en/hooks), OpenTelemetry | Shows what was observed. It can have gaps |
| Vocabulary for lineage | [W3C PROV-O](https://www.w3.org/TR/prov-o/) | You still have to capture the data |
| Artifact provenance | [SLSA](https://slsa.dev/), [in-toto](https://github.com/in-toto/attestation), [GitHub artifact attestations](https://docs.github.com/en/actions/concepts/security/artifact-attestations) | Ties an artifact to its build, not to the decision behind it |
| Vulnerability status | [OpenVEX](https://github.com/openvex/spec) | Components only |
| Delivery events | [CDEvents](https://cdevents.dev/) | Transport, not judgment |

## A run record captured when the agent starts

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

## The recall issue

People read the issue. Verdicts, attempts, locks and digests belong in a store that automation reads and writes. A ticked box enforces nothing.

```markdown
Recall R-001: eligible historical documents were left out
Owner: <recall owner>       Approved by: <product owner>
Withdrawn: 0471193          Replaced by: e45c96b
- [ ] portal   affected     portal-team
- [ ] mobile   affected     mobile-team
- [x] partner  unaffected   partner-team
```

## Promoting tests that are meant to fail

The corrected tests fail on portal and mobile until those services are corrected. If every check is required everywhere, the first
correction can never merge, because the other service is still failing. The sequence in `ci.yml` and `.github/acceptance.sh`:

1. The corrected specification and its tests merge first, in their own pull request, approved by the specification and test owners. That pull request changes no service.
2. `main` now fails for portal and mobile. That is the honest state while the recall is open.
3. A corrective pull request is judged with the approved tests from its base branch. It must pass for every service it changes. For a service it doesn't touch, a failure is reported and doesn't block.

This works here because the services share no code. If they did, a change to the shared code would have to count as a change to each service.
A pull request can also edit the workflow itself, so a ruleset must require code owner review for `.github/`, `acceptance/` and `openspec/`.
CODEOWNERS uses placeholder teams and blocks nothing by itself. In separate repositories, pin a central, protected test revision instead.
The script was run locally. The workflow has not run on GitHub.

## A Copilot version

1. A workflow lists the candidates and runs the acceptance tests against each one.
2. A headless Copilot CLI job audits a failing or inconclusive service with read-only permissions, and posts its evidence on the issue.
3. The service owner approves. Only then does Copilot cloud agent get a correction task in that repository.
4. Required checks and the owner's review decide the merge.
5. After deployment, a job compares the running digest with the corrected one and tests the live service. Only then can the issue close.

Hooks are available in the Copilot app, Copilot CLI, Copilot cloud agent and VS Code (preview), but the supported events differ by surface.
Check the hooks reference for the surface you use, and keep the withdrawn-revision check in CI as well, where no surface can skip it.
