"""Each skill against what its team signed up to in config/skills.yaml. Green: objective and guardrails met.
Amber: objective met, a guardrail missed. Red: objective missed."""

from __future__ import annotations

from typing import Any

from companion.platform.contract import registry


def scorecard(per_skill: dict[str, dict[str, float]]) -> list[dict[str, Any]]:
    out = []
    for name, m in registry().items():
        s = per_skill.get(name, {})
        value = float(s.get("resolved", 0.0))
        objective: dict[str, Any] = {
            "name": "resolved",
            "value": value,
            "limit": m.objective["resolved_min"],
            "kind": "min",
            "ok": value >= m.objective["resolved_min"],
        }
        guards: list[dict[str, Any]] = [
            {"name": "routing recall", "value": s.get("routing_recall", 0.0), "limit": m.guardrails["routing_recall_min"], "kind": "min"},
            {"name": "p95 first token (ms)", "value": s.get("p95_first_token_ms", 0.0), "limit": float(m.latency_budget_ms), "kind": "max"},
        ]
        if "wrong_amount_per_1k_max" in m.guardrails:
            guards.append(
                {
                    "name": "wrong amounts per 1k",
                    "value": s.get("wrong_amounts_per_1k", 0.0),
                    "limit": m.guardrails["wrong_amount_per_1k_max"],
                    "kind": "max",
                }
            )
        for g in guards:
            g["ok"] = g["value"] >= g["limit"] if g["kind"] == "min" else g["value"] <= g["limit"]
        status = "red" if not objective["ok"] else ("green" if all(g["ok"] for g in guards) else "amber")
        out.append(
            {"skill": name, "team": m.team, "intents": list(m.intents), "status": status, "objective": objective, "guardrails": guards}
        )
    return out
