# Factory Recall

[![Independent verification](https://github.com/ksivamuthu/factory-recall/actions/workflows/ci.yml/badge.svg)](https://github.com/ksivamuthu/factory-recall/actions/workflows/ci.yml)

**Your software factory shipped a wrong decision to several services. How do you find them, fix only the broken ones, and prove the fix is live?**

This repository is a small, working demo of that. You can run the whole thing with one command.

📖 **Read the article: [Your Software Factory Needs a Recall Plan](https://www.sivamuthukumar.com/blog/software-factory-recall-plan)**

## Why this exists

AI coding agents can turn one specification into code in many services. If the specification was wrong, correcting it only helps new work. The services you already shipped stay wrong, and nothing tells you which ones they are.

Car companies handle this with a recall. This demo shows what the same idea looks like for software. It is for platform engineers and architects who are building with GitHub Copilot, Claude or other coding agents.

It is a learning demo, not a product or a framework.

## The story

An insurance company lets customers read their policy documents. The specification said **active policies only**. Three services were built from it, and all their tests passed.

Later the business corrected the rule: customers can also read policies that **ended in the last seven years**.

![Portal and mobile return 404 for a policy that ended in 2024. The partner API returns 200](docs/images/three-code-paths.png)

All three came from the same wrong rule, but only two are broken. The company, the rule and the data are made up.

## What the demo does

| Step | What happens | Result |
| --- | --- | --- |
| 1. Ship | Build and deploy three services, and save which specification version each one came from | 3 services live |
| 2. Find | Withdraw the old specification, look up what was built from it, and test each running service | 3 suspects, 2 affected |
| 3. Fix | Correct only those two, each in its own branch, and check them with tests the fixer may not change | 2 fixes verified |
| 4. Prove | Deploy only the portal first. The recall stays open until mobile is live too | `OPEN`, then `CLOSED` |

It also shows two refusals: work that started from the withdrawn specification can't ship, and a service that doesn't answer is marked `INCONCLUSIVE`, not affected.

![Both fixes are merged but only the portal is live, so the recall is open. After mobile is deployed it is closed](docs/images/merged-is-not-live.png)

## Run it

You need Git, Docker with Compose (running), and Python 3.13. You don't need an AI account or any credentials.

```bash
git clone https://github.com/ksivamuthu/factory-recall.git
cd factory-recall
python3 -m pip install pytest pyyaml jsonschema
./replay.sh
```

Clone the full history, without `--depth`. The replay takes about a minute here once the Python base image is downloaded, and ends like this:

```txt
R-001: CLOSED

REPLAY OK: every step gave the expected result
```

It works in a temporary folder with its own containers, image names and ports, and removes the containers and images it created. Your commit and image IDs will be different from the ones in the article.

**Are agents running?** Not in the replay. Claude agents did the audit and wrote the two fixes on December 28, 2026. The replay applies those same commits, then really builds, tests and deploys the services.

## Look around

| Folder | What is inside |
| --- | --- |
| [`replay.sh`](replay.sh) | The full story in one script |
| [`services/`](services) | The portal, mobile and partner services |
| [`openspec/`](openspec) | The specification and its corrections, managed with [OpenSpec](https://github.com/Fission-AI/OpenSpec) |
| [`acceptance/`](acceptance) | The tests that decide if a service follows the rule |
| [`factory/factory.py`](factory/factory.py) | The recall commands: open, assess, start, verify, deliver, deploy, status |
| [`ofs/`](ofs) | The factory described in Warp's [Open Factory Spec](https://github.com/warpdotdev/open-factory-spec) v0.2.0: workers, stages, skills and automations |
| [`.claude/skills/`](.claude/skills) | The two agent skills: `feature-audit` (read-only) and `recall-remediation` |
| [`lineage/`](lineage) and [`recalls/`](recalls) | Delivery records and the recall record from the original run |
| [`evidence/`](evidence) | Saved output. Files `1-` to `4-` are the original run, `replay.txt` is a full replay, the rest are later checks |

## Commands

`replay.sh` runs these for you. Use them if you want to go step by step.

```bash
python3 factory/ofs.py check                                 # validate the factory files
python3 factory/ofs.py start correct portal --recall R-001   # save the run note, print the agent's task

python3 factory/factory.py deliver <service>                 # test, build and record. Add --run <id> for agent work
python3 factory/factory.py deploy <service>                  # run the latest recorded image
python3 factory/factory.py open <id> --old <rev> --change <name> --canary <service> --reason "..."
python3 factory/factory.py assess <id>                       # affected, unaffected or inconclusive
python3 factory/factory.py start <id> <service>              # open an isolated branch and worktree
python3 factory/factory.py verify <id> <service>             # check the changed files and run the tests
python3 factory/factory.py status <id>                       # open or closed, from what is running
```

## What it doesn't do

- **It is not production-ready.** One machine, no locking, no signing and no access control. The record files can be edited by hand.
- **The factory files have not run in Warp's product.** They pass the official schemas, and a small local script reads them. It doesn't start agents, wait for approvals or listen for GitHub events.
- **GitHub Actions runs only the acceptance tests.** The [workflow](.github/workflows/ci.yml) passes on `main`. Its pull request path was tested only on a local machine, and the recall itself doesn't run there. Copilot was not used.
- **`CLOSED` covers only what the tests check.** It doesn't prove that the whole business rule is met.

The full list is in [docs/limitations.md](docs/limitations.md). Ideas for doing this in a real company are in [docs/design-notes.md](docs/design-notes.md).

## More

- Article: [Your Software Factory Needs a Recall Plan](https://www.sivamuthukumar.com/blog/software-factory-recall-plan)
- Related: [Rethinking Continuous Integration in the Agentic SDLC](https://www.sivamuthukumar.com/blog/rethinking-continuous-integration-agentic-sdlc)
- Built by [Sivamuthu Kumar](https://www.sivamuthukumar.com). Questions and ideas are welcome in the issues.

The JSON schemas in [`ofs/schemas/`](ofs/schemas) are from the Open Factory Spec, copyright Warp, under the MIT License.
