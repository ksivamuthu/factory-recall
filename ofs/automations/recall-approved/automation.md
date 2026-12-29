---
displayName: Start an approved recall
stage: find
triggers:
  - provider: github
    event: issue_labeled
    filter:
      repos: [ksivamuthu/factory-recall]
      labels:
        in: [recall-approved]
---
A product owner approved the recall in this issue. Read the recall ID, the withdrawn revision and the corrected revision from it, and start.
