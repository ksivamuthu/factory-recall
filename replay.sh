#!/usr/bin/env bash
# Replays the whole recall in a scratch folder, without an agent or any credentials.
# The two corrections are the commits the Claude agents made (3c0dfec, 3bb2c96), applied as fixtures.
# Needs Git with this repository's full history, Docker with Compose, Python 3 and pytest.
# It uses its own Compose project, image names and free ports, and removes only the containers and images it created.
set -euo pipefail
lab="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
ORIGINAL=0471193 CORRECTED=e45c96b PORTAL_FIX=3c0dfec MOBILE_FIX=3bb2c96
fail() { echo "REPLAY FAILED: $*" >&2; exit 1; }
docker compose version >/dev/null 2>&1 && docker info >/dev/null 2>&1 || fail "Docker with Compose must be running"
python3 -c "import pytest" 2>/dev/null || fail "pytest is not installed"
python3 -c "import yaml, jsonschema" 2>/dev/null || fail "pyyaml and jsonschema are not installed"
for c in $ORIGINAL $CORRECTED $PORTAL_FIX $MOBILE_FIX; do
  git -C "$lab" cat-file -e "$c^{commit}" 2>/dev/null || fail "commit $c is missing; clone without --depth"; done
work="$(mktemp -d)"; repo="$work/repo"; mkdir "$repo"
export FACTORY_PROJECT="factory-recall-replay-$(basename "$work" | tr 'A-Z.' 'a-z-')"
read -r PORTAL_PORT MOBILE_PORT PARTNER_PORT < <(python3 -c '
import socket
s = [socket.socket() for _ in range(3)]
[x.bind(("127.0.0.1", 0)) for x in s]; print(*[x.getsockname()[1] for x in s])')
export PORTAL_PORT MOBILE_PORT PARTNER_PORT FACTORY_IMAGES="$FACTORY_PROJECT"
cleanup() {
  ids="$(docker ps -aq --filter "label=com.docker.compose.project=$FACTORY_PROJECT")"; [ -z "$ids" ] || docker rm -f $ids >/dev/null
  docker network rm "${FACTORY_PROJECT}_default" >/dev/null 2>&1 || true
  for t in $(cat "$repo"/lineage/*.json 2>/dev/null | sed -n 's/.*"tag": "\(.*\)".*/\1/p'); do docker image rm "$t" >/dev/null 2>&1 || true; done
  rm -rf "$work"; }
trap cleanup EXIT
expect() { # expected text, then a command that must exit non-zero and print it
  local want="$1" out; shift; echo; echo "\$ factory.py $*"
  if out="$(python3 -B factory/factory.py "$@" 2>&1)"; then echo "$out"; fail "'$1' should have been refused"; fi
  echo "$out"; [[ "$out" == *"$want"* ]] || fail "expected: $want"; }
from() { git -C "$lab" archive "$@" | tar -x -C "${dest:-$repo}"; }     # from <commit> <paths>
shows() { # expected line (regex), then a command that must succeed and print it
  local want="$1" out; shift; echo; echo "\$ factory.py $*"
  out="$(python3 -B factory/factory.py "$@" 2>&1)" || { echo "$out"; fail "'$1' failed"; }
  echo "$out"; grep -Eq "$want" <<<"$out" || fail "expected: $want"; }
o() { echo; echo "\$ ofs.py $*"; python3 -B factory/ofs.py "$@"; }
f() { echo; echo "\$ factory.py $*"; python3 -B factory/factory.py "$@"; }
say() { printf '\n== %s\n' "$1"; }
save() { git add -A; git commit -qm "$1"; }

cd "$repo"; git init -q -b main .; git config user.name replay; git config user.email replay@example.com
from HEAD factory ofs compose.yaml .gitignore .claude/skills/feature-audit .claude/skills/recall-remediation
from $ORIGINAL services acceptance openspec/specs; from HEAD acceptance/conftest.py
save "Original specification and services"; old="$(git rev-parse HEAD)"

say "Stage 1: build and deliver from the original specification"
for s in portal mobile partner; do f deliver $s; f deploy $s; done; save "Original deliveries"
say "Stage 1: check the factory definition, and start ordinary work on the portal"
o check; o start implement portal; save "run-001 started from the original specification"
say "Stage 1: correct the specification, then test the original source"
from $CORRECTED openspec acceptance; from HEAD acceptance/conftest.py; save "Correct the policy document access rule"
for s in portal mobile partner; do f replay $s "$old"; done
say "Stage 2: open the recall and assess what is running"
f open R-001 --old "$old" --change correct-historical-document-access --canary portal --reason "Eligible historical documents were left out"
expect "was withdrawn by R-001" gate "$old"
echo; echo "(run-001 started before the recall and still holds the old specification)"
expect "was withdrawn by R-001" deliver portal --run run-001
portal="$(docker ps -q --filter "label=com.docker.compose.project=$FACTORY_PROJECT" --filter label=com.docker.compose.service=portal)"
echo; echo "(portal container paused: it cannot answer, so it must not be called affected)"; docker pause "$portal" >/dev/null
shows "^INCONCLUSIVE +portal" assess R-001
docker unpause "$portal" >/dev/null; echo; echo "(portal container running again)"
shows "^AFFECTED +portal" assess R-001; save "R-001: assessed"
correct() { # service, commit that holds the agent's correction
  say "Stage 3: correct $1"; f start R-001 "$1"; o start correct "$1" --recall R-001; run="$(ls runs | tail -1)"; run="${run%.json}"; save "$run started"
  dest="$work/recall-worktrees/$1-1" from "$2" "services/$1" "recalls/R-001/$1"
  git -C "$work/recall-worktrees/$1-1" add -A; git -C "$work/recall-worktrees/$1-1" commit -qm "R-001: correct $1"
  f verify R-001 "$1" --runtime replayed-agent-commit --execution-id "$run"
  save "R-001: $1 verified"; git merge -q --no-ff -m "R-001: merge $1" "recall/R-001-$1-1"; }
expect "mobile waits for the canary, portal" start R-001 mobile
expect "partner is not confirmed affected" start R-001 partner
correct portal $PORTAL_FIX; correct mobile $MOBILE_FIX
say "Stage 4: build both, deploy only the portal"
f deliver portal --run run-002 --runtime replayed-agent-commit; f deliver mobile --run run-003 --runtime replayed-agent-commit; save "Corrected deliveries"
f deploy portal; expect "R-001: OPEN, 1 item(s) left" status R-001
say "Stage 4: deploy mobile"
f deploy mobile; shows "^R-001: CLOSED$" status R-001
echo; echo "REPLAY OK: every step gave the expected result"
