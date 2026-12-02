# SKILLS.md

Repeatable tasks in this repository.

## Add a team's skill
1. Write the manifest in `config/skills.yaml` (see `docs/platform/skill-contract.md`); `POST /v1/skills/validate` must return ok.
2. Add its replies to `companion.platform.runtime` (texts per language, cards from tools).
3. Add its golden set and run the gate: `pytest -k release`.

## Add a country
1. Add its acts and plans to `config/countries.yaml` and its languages to `config/world.yaml`.
2. Add the language to `companion.world.language` (every intent, four phrasings, the last held back) and to `runtime.TEXT`.
3. Check the per-country table in `companion dev` before touching held-out seeds.

## Add a red-flag phrase
Add it to `red_flag_lexicon` in `config/platform.yaml` (accent-free, lower case); `tests/test_platform.py` shows the
lost-word tolerance. This changes config, so it needs a new held-out run on new seeds.

## Refresh the README and dashboard after a held-out run
`companion report && companion snapshot`, then `cd ui && npm run build` and retake `docs/dashboard.png`.
