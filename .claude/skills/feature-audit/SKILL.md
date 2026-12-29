---
name: feature-audit
description: Check whether a service meets a corrected specification. Use during a recall, when a specification revision was withdrawn and you must say if one service is affected, unaffected or inconclusive.
---

# Feature audit

You are given one service name and one specification path. You report. You do not fix anything.

1. Read the specification. List each requirement the correction changed.
2. Read `services/<service>/app.py`. For each changed requirement, find the lines that decide the outcome.
3. Run the independent tests against the source:
   `SERVICE=<service> SOURCE=services/<service> python3 -B -m pytest -q -p no:cacheprovider acceptance`
4. Give one verdict:
   - **affected**: a test for a changed requirement fails, and you can point to the lines that cause it.
   - **unaffected**: every test passes, and you can point to the lines that meet the requirement.
   - **inconclusive**: anything else, including a test that cannot run or code you cannot explain. Missing evidence is never "unaffected".

Report: verdict, `file:line` evidence, the test summary line, and one sentence on why.

Do not edit files, change tests, commit, or deploy.
