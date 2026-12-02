"""The skill contract: what a team declares to plug a use case into the companion, and the checks a manifest must
pass before the platform loads it. See docs/platform/skill-contract.md."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from companion.core.settings import settings
from companion.platform.memory import KINDS

TOOLS = {
    "medical_knowledge",
    "member_memory",
    "member_contract",
    "country_rules",
    "claims",
    "programme_progress",
    "orders",
    "doctor_queue",
}
CHANNELS = {"chat", "voice"}
COUNTRIES = {"FR", "BE", "ES"}
RED_FLAG_LATENCY_MAX_MS = 1000


@dataclass(frozen=True)
class Manifest:
    name: str
    team: str
    intents: tuple[str, ...]
    tools: tuple[str, ...]
    countries: tuple[str, ...]
    channels: tuple[str, ...]
    memory: tuple[str, ...]
    latency_budget_ms: int
    red_flag: bool = False
    objective: dict[str, float] = field(default_factory=dict)
    guardrails: dict[str, float] = field(default_factory=dict)

    @staticmethod
    def parse(name: str, d: dict[str, Any]) -> Manifest:
        return Manifest(
            name=name,
            team=str(d.get("team", "")),
            intents=tuple(d.get("intents", ())),
            tools=tuple(d.get("tools", ())),
            countries=tuple(d.get("countries", ())),
            channels=tuple(d.get("channels", ())),
            memory=tuple(d.get("memory", ())),
            latency_budget_ms=int(d.get("latency_budget_ms", 0)),
            red_flag=bool(d.get("red_flag", False)),
            objective=dict(d.get("objective", {})),
            guardrails=dict(d.get("guardrails", {})),
        )


def validate(m: Manifest, registry: dict[str, Manifest]) -> list[str]:
    """Problems that stop a manifest from loading; an empty list means it can ship to the gate."""
    errs: list[str] = []
    if not m.team:
        errs.append("team is required: every skill has an owner")
    if not m.intents:
        errs.append("declare at least one intent")
    for other in registry.values():
        if other.name != m.name and set(other.intents) & set(m.intents):
            errs.append(f"intents {sorted(set(other.intents) & set(m.intents))} already belong to {other.name} ({other.team})")
    if unknown := set(m.tools) - TOOLS:
        errs.append(f"unknown tools {sorted(unknown)}")
    if bad := set(m.channels) - CHANNELS:
        errs.append(f"unknown channels {sorted(bad)}")
    if not m.channels:
        errs.append("declare at least one channel")
    if bad := set(m.countries) - COUNTRIES:
        errs.append(f"unknown countries {sorted(bad)}")
    if bad := set(m.memory) - set(KINDS):
        errs.append(f"unknown memory kinds {sorted(bad)}")
    limit = int(settings().skills["platform_max_latency_ms"])
    if not 0 < m.latency_budget_ms <= limit:
        errs.append(f"latency budget must be between 1 and {limit} ms")
    if m.red_flag and m.latency_budget_ms > RED_FLAG_LATENCY_MAX_MS:
        errs.append(f"a red-flag skill must answer within {RED_FLAG_LATENCY_MAX_MS} ms")
    if "health" in m.memory and "member_memory" not in m.tools and not m.red_flag:
        errs.append("reading health memory needs the member_memory tool, which applies consent")
    if "resolved_min" not in m.objective:
        errs.append("objective.resolved_min is required")
    return errs


def registry() -> dict[str, Manifest]:
    return {name: Manifest.parse(name, d) for name, d in settings().skills["skills"].items()}


def owner_of(intent: str, reg: dict[str, Manifest]) -> Manifest | None:
    return next((m for m in reg.values() if intent in m.intents), None)
