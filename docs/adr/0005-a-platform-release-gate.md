# 5. A team's change ships only if every team's golden set still passes

Status: accepted

## Context
Teams ship changes to their own skills. Adding phrases that look like another team's messages raises the team's own
recall, so its own tests pass, while the other team quietly loses traffic.

## Decision
The gate retrains the router with the change and runs every team's golden set, red-flag recall and the latency budget.

## Consequences
Held-out: 0 of 25 harmful changes shipped against 14 when teams run their own tests; 4 of 47 good changes blocked by
noise in 300-case golden sets. Bigger golden sets for the clinic are on the roadmap.
