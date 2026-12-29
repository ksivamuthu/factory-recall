---
displayName: Check open recalls every day
stage: prove
triggers:
  - provider: schedule
    event: cron_fired
    schedule:
      cron: "0 13 * * *"
---
Check every recall in `recalls/` that is not closed. What is running can change after a merge.
