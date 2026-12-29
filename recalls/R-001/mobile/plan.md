# R-001: mobile correction plan

## What is wrong
`services/mobile/app.py` fills the `WALLET` cache once at startup and leaves out every policy that has an end
date. It was built from the earlier specification, which covered active policies only. The handler answers from
that cache, so owners get 404 for a policy that ended within the last seven years.

## Smallest change
Keep ended policies in `WALLET`, with their end date next to their documents, and check the seven-year window
on each request. Active policies pass, ended policies pass up to and including the seventh anniversary of the
end date, and older ones still return 404. The current date comes from `DEMO_TODAY` when it is set, otherwise
from the system clock.

The window is not applied while filling the cache. The cache lives as long as the process, so a policy that
passed its seventh anniversary would stay readable until the next restart.

## What must not change
- Ownership is checked before the cache, so another user's policy still returns 403, ended or not.
- Anonymous requests return 401 and unknown policies return 404.
- Restricted documents are never listed and are never put in the cache.
- The per-user cache, the route, the response shape and `data.json`.
