# 1. Team skills behind a router, not one agent with every tool

Status: accepted

## Context
More teams want their use cases in the companion. One agent with every tool picks the wrong tool more often as tools
are added, its prompt grows with every team, and it sees all member memory. A bot per team keeps teams independent but
members land in the wrong bot and two-part messages lose a part.

## Decision
Each team ships a skill behind a declared contract. A classifier routes what it is sure about; unsure messages go to a
model that reads the skill descriptions. Two-part messages call both skills in parallel.

## Consequences
Held-out: 92.4% resolved against 86.1% for one agent and 63.6% for team bots, at about half the one agent's cost. p95
latency is level with the single agent today (the model fallback costs ~220 ms) and stays flat as skills are added.
