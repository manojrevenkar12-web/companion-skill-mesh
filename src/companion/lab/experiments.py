"""Runs every design, the release experiment and the scaling experiment on one split of seeds."""

from __future__ import annotations

import json
from typing import Any

import numpy as np

from companion.core.settings import ROOT, config_hash, settings
from companion.governance.scorecard import scorecard
from companion.lab import release, scaling
from companion.lab.designs import DESIGNS, Outcome, metrics, run
from companion.platform.contract import registry
from companion.platform.router import Router, train
from companion.world.conversations import Turn, conversations, training_examples


def router() -> tuple[Router, list[str], list[tuple[str, ...]]]:
    eng = settings().engine
    x, y = training_examples(
        int(eng["router_training_seed"]), int(eng["router_training_members"]), float(settings().platform["router"]["voice_augmented_share"])
    )
    return train(x, y), x, y


def per_skill(rows: list[tuple[Turn, Outcome]]) -> dict[str, dict[str, float]]:
    out: dict[str, dict[str, float]] = {}
    for name, m in registry().items():
        mine = [(t, o) for t, o in rows if len(t.intents) == 1 and t.intents[0] in m.intents]
        if not mine:
            continue
        routed = [any(i in o.routed for i in t.intents) or (t.red_flag and o.handed_off) for t, o in mine]
        cov = sum(o.coverage_answers for _, o in mine)
        out[name] = {
            "turns": float(len(mine)),
            "resolved": float(np.mean([o.resolved for _, o in mine])),
            "routing_recall": float(np.mean(routed)),
            "p95_first_token_ms": float(np.percentile([o.first_token_ms for _, o in mine], 95)),
            "wrong_amounts_per_1k": 1000 * sum(o.wrong_amounts for _, o in mine) / max(cov, 1),
        }
    return out


def run_split(split: str) -> dict[str, Any]:
    seeds = [int(s) for s in settings().engine["seeds"][split]]
    rtr, x, y = router()
    rows: dict[str, list[tuple[Turn, Outcome]]] = {n: [] for n in DESIGNS}
    rel: list[dict[str, Any]] = []
    n_members = 0
    for seed in seeds:
        turns = conversations(seed)
        n_members += len({t.member.id for t in turns})
        for name, d in DESIGNS.items():
            rows[name] += run(d, turns, rtr, seed)
        rel.append(release.run_seed(seed, x, y, rtr))
    designs = {n: metrics(r) for n, r in rows.items()}
    skills = per_skill(rows["skill_mesh"])
    policies = list(rel[0]["summary"])
    release_summary = {
        p: {
            k: float(np.sum([r["summary"][p][k] for r in rel]))
            if k in ("harmful_shipped", "good_blocked", "shipped")
            else float(np.mean([r["summary"][p][k] for r in rel]))
            for k in rel[0]["summary"][p]
        }
        for p in policies
    }
    by_kind: dict[str, float] = {}
    for r in rel:
        for c in r["changes"]:
            by_kind[c["kind"]] = by_kind.get(c["kind"], 0.0) + 1
    return {
        "split": split,
        "seeds": seeds,
        "config_hash": config_hash(),
        "members": n_members,
        "turns": int(designs["skill_mesh"]["turns"]),
        "router_training_examples": len(x),
        "designs": designs,
        "skills": skills,
        "scorecard": scorecard(skills),
        "release": {
            "policies": release_summary,
            "changes": float(sum(len(r["changes"]) for r in rel)),
            "harmful": float(sum(r["harmful"] for r in rel)),
            "good": float(sum(r["good"] for r in rel)),
            "by_kind": by_kind,
            "examples": [c for c in rel[0]["changes"] if c["kind"] in ("claim_overlap", "slow")][:4],
        },
        "scaling": scaling.run(seeds[0]),
    }


def write(split: str) -> dict[str, Any]:
    res = run_split(split)
    path = ROOT / "results" / f"{split}.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(res, indent=2, default=float) + "\n")
    return res
