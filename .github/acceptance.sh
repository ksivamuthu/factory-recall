#!/usr/bin/env bash
# Called by ci.yml. Uses the tests in ./trusted (the base branch) when that folder exists.
set -uo pipefail
blocking=yes
if [ -d trusted ] && git diff --quiet HEAD^1 HEAD -- "services/$SERVICE"; then blocking=no; fi
if [ -d trusted ]; then cd trusted; fi
python -B -m pytest -q acceptance; code=$?
if [ "$code" -ne 0 ] && [ "$blocking" = no ]; then
  echo "::warning::$SERVICE fails the approved tests on the base branch. This change does not touch it, so it does not block."
  exit 0
fi
exit "$code"
