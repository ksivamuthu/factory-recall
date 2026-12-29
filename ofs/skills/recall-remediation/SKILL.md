---
name: recall-remediation
description: Correct one service that a recall has confirmed as affected. Use only inside the worktree that the recall opened for that service.
---

# Recall remediation

You are given a recall ID, one service, and a worktree. Work only in that worktree.

1. Read the corrected specification and `recalls/<id>/recall.json`.
2. Read the service. Write a short plan in `recalls/<id>/<service>/plan.md`: what is wrong in this service, the smallest change that fixes it, and what must not change.
3. Make that change in `services/<service>/`. Fit the design that is already there.
4. Run `SERVICE=<service> SOURCE=services/<service> python3 -B -m pytest -q -p no:cacheprovider acceptance`.
5. Commit on the current branch, with the recall ID in the message.

You may change only `services/<service>/` and `recalls/<id>/<service>/`. Never edit `acceptance/`, the specification, another service or the factory. If the tests cannot pass within those limits, stop and say why.

Your own test run is not the approval. The factory checks the branch again with its own copy of the tests, and the service owner reviews it.
