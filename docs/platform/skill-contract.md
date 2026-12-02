# Plugging a team's use case into the companion

A skill is a team's use case behind a contract. The platform owns routing, memory, consent, country rules, red flags,
streaming and the release gate; the team owns its intents, its tools, its prompt and its golden set.

## The manifest

```yaml
travel_cover:
  team: Travel (PM + 2 engineers)          # required: every skill has an owner
  intents: [travel_question]               # no other skill may own these
  tools: [member_contract, country_rules]  # from the platform tool catalogue
  countries: [FR, BE, ES]
  channels: [chat, voice]
  memory: [contract]                       # health memory needs the member_memory tool, which applies consent
  latency_budget_ms: 1200                  # p95 to first token; red-flag skills must stay under 1000
  objective: {resolved_min: 0.85}
  guardrails: {routing_recall_min: 0.90}
```

Check it before opening a pull request: `POST /v1/skills/validate` with the manifest as JSON, or `pytest -k contract`.

## What the gate runs on every change

1. The team's golden set: answer quality must not drop by more than 2 points.
2. Every other team's golden set through the retrained router: no team's routing recall may drop by more than 2 points.
3. Red-flag recall on all golden sets, both nets on: at least 98%.
4. The skill's p95 latency against its budget.

A change that improves the team's own numbers and pulls another team's messages fails step 2. That is the change own
tests never catch.

## What the platform guarantees a skill

- It only sees messages routed to its intents, in countries and channels it declared.
- Memory it reads has already been filtered by consent.
- Amounts come from the rules tool and reach the member as cards; the skill's text may be rephrased, its numbers may not.
- If a message also carries a red flag, the doctor handoff answers first.
