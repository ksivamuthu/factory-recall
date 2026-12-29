#!/usr/bin/env bash
# Replays the whole recall in a scratch folder, without an agent or any credentials.
# The two corrections are the commits the Claude agents made (3c0dfec, 3bb2c96), applied as fixtures.
# Needs Git, Docker with Compose, Python 3 and pytest. Uses ports 8101 to 8103 and the Compose project "factory-recall".
set -euo pipefail
lab="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
ORIGINAL=0471193 CORRECTED=e45c96b PORTAL_FIX=3c0dfec MOBILE_FIX=3bb2c96
work="$(mktemp -d)"; repo="$work/repo"; mkdir "$repo"
cleanup() { docker rm -f $(docker ps -aq --filter label=com.docker.compose.project=factory-recall) >/dev/null 2>&1 || true; rm -rf "$work"; }
trap cleanup EXIT; docker rm -f $(docker ps -aq --filter label=com.docker.compose.project=factory-recall) >/dev/null 2>&1 || true
from() { git -C "$lab" archive "$@" | tar -x -C "${dest:-$repo}"; }     # from <commit> <paths>
f() { echo; echo "\$ factory.py $*"; python3 -B factory/factory.py "$@"; }
say() { printf '\n== %s\n' "$1"; }
save() { git add -A; git commit -qm "$1"; }

cd "$repo"; git init -q -b main .; git config user.name replay; git config user.email replay@example.com
from HEAD factory compose.yaml .gitignore .claude/skills/feature-audit .claude/skills/recall-remediation
from $ORIGINAL services acceptance openspec/specs
save "Original specification and services"; old="$(git rev-parse HEAD)"

say "Stage 1: build and deliver from the original specification"
for s in portal mobile partner; do f deliver $s; f deploy $s; done; save "Original deliveries"
say "Stage 1: correct the specification, then test the original source"
from $CORRECTED openspec acceptance; save "Correct the policy document access rule"
for s in portal mobile partner; do f replay $s "$old"; done
say "Stage 2: open the recall and assess what is running"
f open R-001 --old "$old" --change correct-historical-document-access --canary portal --reason "Eligible historical documents were left out"
f gate "$old" || true
f assess R-001; save "R-001: assessed"
correct() { # service, commit that holds the agent's correction
  say "Stage 3: correct $1"; f start R-001 "$1"
  dest="$work/recall-worktrees/$1-1" from "$2" "services/$1" "recalls/R-001/$1"
  git -C "$work/recall-worktrees/$1-1" add -A; git -C "$work/recall-worktrees/$1-1" commit -qm "R-001: correct $1"
  f verify R-001 "$1" --runtime replayed-agent-commit --execution-id "$2"
  save "R-001: $1 verified"; git merge -q --no-ff -m "R-001: merge $1" "recall/R-001-$1-1"; }
f start R-001 mobile || true
correct portal $PORTAL_FIX; correct mobile $MOBILE_FIX
say "Stage 4: build both, deploy only the portal"
f deliver portal --runtime replayed-agent-commit; f deliver mobile --runtime replayed-agent-commit; save "Corrected deliveries"
f deploy portal; f status R-001 && { echo "should still be open"; exit 1; }
say "Stage 4: deploy mobile"
f deploy mobile; f status R-001
