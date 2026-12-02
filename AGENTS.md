# AGENTS.md

Instructions for anyone (person or coding agent) changing this repository.

## Invariants

1. **Designs see what the platform sees, never the truth.** `src/companion/world/` holds the truth for scoring; designs
   get the message text, the channel and the member's records.
2. **Numbers come from tools.** Reimbursement amounts come from `companion.platform.coverage` and reach members as cards.
   No model writes an amount.
3. **Health memory needs consent.** Only `MemoryStore` implementations write memory; health facts need consent and
   withdrawing it deletes them. The in-memory and SQL stores share one test suite and must behave the same.
4. **Red flags go to a doctor first.** Both nets (lexicon and classifier) stay on; the handoff is answered before any
   other part of the message.
5. **Every skill has a manifest** in `config/skills.yaml` that passes `contract.validate`; the scorecard checks each one.
6. **Every tunable lives in `config/`.** No magic numbers in code.
7. **Same luck for every design.** Randomness comes from `companion.core.rng.rng(*keys)`.
8. **Held-out seeds run once.** `companion heldout` refuses to run when `results/heldout.lock.json` exists; changing
   `config/` after the lock fails CI. Tune on dev seeds only.
9. **Reports are generated.** Never edit the README between the results markers or `ui/public/snapshot.json` by hand.
10. **The router never trains on the held-back phrasing** (the last template per intent and language).

## Commands

```bash
pip install -e ".[dev]"
ruff check src tests scripts && ruff format --check src tests scripts
mypy
pytest -q                         # DATABASE_URL=postgresql+psycopg://... also runs the PostgreSQL test
companion dev | companion heldout | companion report | companion snapshot | companion serve
python scripts/lock.py --check
cd ui && npm ci && npm test && npm run build
```

## Conventions

- Python 3.12+, typed, `mypy` clean, `ruff` formatted (line length 140).
- New design or ablation: add it to `DESIGNS` in `src/companion/lab/designs.py`, label it in `src/companion/lab/report.py`,
  and assert in `tests/test_designs.py` the metric it should move.
- Clients take an `httpx` transport; tests use `httpx.MockTransport`; no test touches the network.
- API errors are JSON `{"error": ...}` with 400, 404 or 422.
- UI: feature folders under `ui/src/features`, tokens in `ui/src/theme/theme.css`, loading, error and empty states on
  every view, Framer Motion only for the one entrance and for changes the user causes; respect reduced motion.
