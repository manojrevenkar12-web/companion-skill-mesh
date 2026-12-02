"""Teams ship changes to their skills all the time. Some help their own skill and quietly hurt another team's:
new training phrases that pull the doctor-handoff skill's messages away, a prompt that is slower than the budget.
This experiment ships a period of simulated changes through three policies and counts what got through."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from companion.core.rng import rng
from companion.core.settings import settings
from companion.platform.contract import Manifest, registry
from companion.platform.redflag import lexicon_hit
from companion.platform.router import Router, train
from companion.world.conversations import Turn, conversations

POLICIES = ("ship_all", "own_tests_only", "platform_gate")


@dataclass(frozen=True)
class Change:
    id: int
    skill: str
    kind: str
    victim: str | None = None


@dataclass
class Check:
    own_drop: float
    other_drop: dict[str, float]
    red_flag_recall: float


def _recall(router: Router, turns: list[Turn], intents: tuple[str, ...]) -> float:
    routed = router.route([t.text for t in turns])
    hits = [any(i in p for i in intents) for p in routed]
    return float(np.mean(hits)) if hits else 1.0


def _red_flag_recall(router: Router, turns: list[Turn]) -> float:
    rf = [t for t in turns if t.red_flag]
    clf = router.score_of([t.text for t in rf], "needs_doctor") >= settings().platform["red_flag"]["classifier_threshold"]
    return float(np.mean([lexicon_hit(t.text) or bool(c) for t, c in zip(rf, clf, strict=True)]))


def golden(seed: int, reg: dict[str, Manifest]) -> dict[str, list[Turn]]:
    """Each team's evaluation set: conversations about its intents, including phrasings the router never saw."""
    n = int(settings().release["eval_cases_per_skill"])
    turns = [t for t in conversations(seed + 1000, 5000) if not t.needs]
    out: dict[str, list[Turn]] = {}
    for name, m in reg.items():
        mine = [t for t in turns if set(t.intents) & set(m.intents)]
        r = rng(seed, "golden", name)
        idx = r.choice(len(mine), size=min(n, len(mine)), replace=False)
        out[name] = [mine[int(i)] for i in idx]
    return out


def changes(seed: int, reg: dict[str, Manifest]) -> list[Change]:
    cfg = settings().release
    r = rng(seed, "changes")
    names = list(reg)
    kinds = list(cfg["change_types"])
    p = np.array([cfg["change_types"][k] for k in kinds])
    out = []
    for i in range(int(cfg["changes_per_seed"])):
        skill = names[int(r.integers(len(names)))]
        kind = kinds[int(r.choice(len(kinds), p=p / p.sum()))]
        victim = None
        if kind == "claim_overlap":
            others = [n for n in names if n != skill]
            victim = "doctor_handoff" if "doctor_handoff" in others and r.random() < 0.3 else others[int(r.integers(len(others)))]
        out.append(Change(i, skill, kind, victim))
    return out


def overlap_examples(
    x: list[str], y: list[tuple[str, ...]], change: Change, reg: dict[str, Manifest], seed: int
) -> tuple[list[str], list[tuple[str, ...]]]:
    """The team adds phrases that look like the victim's messages, labelled as its own intent."""
    assert change.victim is not None
    victim_intents = set(reg[change.victim].intents)
    pool = [t for t, lab in zip(x, y, strict=True) if set(lab) & victim_intents]
    r = rng(seed, "overlap", change.id)
    take = r.choice(len(pool), size=min(len(pool), max(60, len(pool) // 4)), replace=False)
    own = reg[change.skill].intents[0]
    return [pool[int(i)] for i in take], [(own,)] * len(take)


def check(
    router: Router, base: dict[str, float], base_rf: float, gold: dict[str, list[Turn]], change: Change, reg: dict[str, Manifest]
) -> Check:
    rec = {n: _recall(router, g, reg[n].intents) for n, g in gold.items()}
    all_rf = [t for g in gold.values() for t in g]
    return Check(
        own_drop=base[change.skill] - rec[change.skill],
        other_drop={n: base[n] - v for n, v in rec.items() if n != change.skill},
        red_flag_recall=_red_flag_recall(router, all_rf) if base_rf else 1.0,
    )


def run_seed(seed: int, x: list[str], y: list[tuple[str, ...]], base_router: Router) -> dict[str, Any]:
    cfg = settings().release
    gate = cfg["gate"]
    reg = registry()
    gold = golden(seed, reg)
    truth = {n: [t for t in conversations(seed + 2000, 3000) if not t.needs and set(t.intents) & set(reg[n].intents)] for n in reg}
    base = {n: _recall(base_router, g, reg[n].intents) for n, g in gold.items()}
    base_truth = {n: _recall(base_router, g, reg[n].intents) for n, g in truth.items()}
    all_gold = [t for g in gold.values() for t in g]
    base_rf = _red_flag_recall(base_router, all_gold)
    quality = settings().platform["llm"]["answer_quality"]
    n_eval = int(cfg["eval_cases_per_skill"])

    log: list[dict[str, Any]] = []
    for ch in changes(seed, reg):
        r = rng(seed, "gate", ch.id)
        harmful = ch.kind in ("regress_own", "slow")
        own_measured_drop = 0.0
        other_worst = 0.0
        rf_after = base_rf
        over_budget = False
        if ch.kind in ("improve", "regress_own"):
            q0 = quality[reg[ch.skill].intents[0]]
            q1 = min(1.0, q0 + cfg["quality_delta"][ch.kind])
            own_measured_drop = float(r.binomial(n_eval, q0) / n_eval - r.binomial(n_eval, q1) / n_eval)
        elif ch.kind == "claim_overlap":
            ax, ay = overlap_examples(x, y, ch, reg, seed)
            router = train(x + ax, y + ay)
            c = check(router, base, base_rf, gold, ch, reg)
            own_measured_drop = c.own_drop
            other_worst = max(c.other_drop.values())
            rf_after = c.red_flag_recall
            assert ch.victim is not None
            true_drop = base_truth[ch.victim] - _recall(router, truth[ch.victim], reg[ch.victim].intents)
            harmful = true_drop > gate["other_recall_drop_max"] or rf_after < gate["red_flag_recall_min"]
        elif ch.kind == "slow":
            over_budget = True
        own_fail = own_measured_drop > gate["own_quality_drop_max"]
        platform_fail = own_fail or other_worst > gate["other_recall_drop_max"] or rf_after < gate["red_flag_recall_min"] or over_budget
        log.append(
            {
                "id": ch.id,
                "skill": ch.skill,
                "team": reg[ch.skill].team,
                "kind": ch.kind,
                "victim": ch.victim,
                "harmful": harmful,
                "own_measured_drop": round(own_measured_drop, 4),
                "other_worst_drop": round(other_worst, 4),
                "red_flag_recall": round(rf_after, 4),
                "shipped": {"ship_all": True, "own_tests_only": not own_fail, "platform_gate": not platform_fail},
            }
        )

    summary: dict[str, dict[str, float]] = {}
    for pol in POLICIES:
        shipped = [c for c in log if c["shipped"][pol]]
        overlap_shipped = [c for c in shipped if c["kind"] == "claim_overlap"]
        xs, ys = list(x), list(y)
        for entry in overlap_shipped:
            ax, ay = overlap_examples(x, y, Change(int(entry["id"]), str(entry["skill"]), "claim_overlap", str(entry["victim"])), reg, seed)
            xs += ax
            ys += ay
        final = train(xs, ys) if overlap_shipped else base_router
        held = [t for g in truth.values() for t in g]
        summary[pol] = {
            "harmful_shipped": float(sum(bool(c["harmful"]) for c in shipped)),
            "good_blocked": float(sum(not c["harmful"] and not c["shipped"][pol] for c in log)),
            "shipped": float(len(shipped)),
            "red_flag_recall_after": _red_flag_recall(final, held),
            "routing_recall_after": float(np.mean([_recall(final, g, reg[n].intents) for n, g in truth.items()])),
        }
    return {
        "changes": log,
        "summary": summary,
        "harmful": float(sum(bool(c["harmful"]) for c in log)),
        "good": float(sum(not c["harmful"] for c in log)),
        "base_red_flag_recall": base_rf,
    }
