# R-001: portal correction plan

## What is wrong
`documents_for` in `services/portal/app.py` returns 404 for every policy that has an end date. It was built
from the earlier specification, which covered active policies only. Owners cannot read the documents of a
policy that ended within the last seven years.

## Smallest change
Replace the "active policies only" check with a seven-year window check. Active policies pass, ended policies
pass up to and including the seventh anniversary of the end date, and older ones still return 404. The current
date comes from `DEMO_TODAY` when it is set, otherwise from the system clock.

## What must not change
- Ownership is checked before the window, so another user's policy still returns 403, ended or not.
- Anonymous requests return 401 and unknown policies return 404.
- Restricted documents are never listed. Only `documents` is returned, never `restricted`.
- The route, the response shape and `data.json`.
