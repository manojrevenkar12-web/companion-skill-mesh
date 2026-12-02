"""Writes ui/public/snapshot.json: held-out results plus one member's conversation, answered by the real runtime."""

from __future__ import annotations

import json
from typing import Any

from companion.core.settings import ROOT
from companion.lab.experiments import router
from companion.platform.memory import InMemoryStore
from companion.platform.runtime import Companion, Profile

KEEP = (
    "resolved",
    "resolved_multi",
    "red_flags_handed_off",
    "wrong_amounts_per_1k",
    "privacy_leaks_per_1k_followups",
    "chat_p95_first_token_ms",
    "voice_p95_first_audio_ms",
    "cost_per_1k_turns_eur",
    "resolved_FR",
    "resolved_BE",
    "resolved_ES",
    "routed_by_model_fallback",
    "asked_again_with_consent",
)

SCRIPT = [
    ("chat", "Ik betaalde €48 voor een sessie kinesitherapie, hoeveel krijg ik terug?"),
    ("chat", "En voor een tweede van 30 euro?"),
    ("chat", "Mijn knie doet pijn na het lopen, wat kan ik nemen?"),
    ("voice", "het doet nog steeds pijn moet ik me zorgen maken"),
    ("chat", "Waar is mijn bestelling van de kniebrace? En ook, ik voel een zware druk op mijn borst als ik de trap op loop"),
]


def conversation() -> dict[str, Any]:
    rtr, _, _ = router()
    store = InMemoryStore()
    c = Companion(rtr, store)
    p = Profile("demo-be-1", "BE", "nl", "standard")
    store.set_consent(p.member, True)
    turns = []
    for channel, text in SCRIPT:
        reply = c.handle(p, text, channel)
        turns.append({"channel": channel, "member": text, **reply.as_dict()})
    return {"member": {"country": p.country, "language": p.language, "plan": p.plan, "consent_health": True}, "turns": turns}


def write_snapshot() -> None:
    r = json.loads((ROOT / "results" / "heldout.json").read_text())
    snap = {
        "split": r["split"],
        "seeds": r["seeds"],
        "config_hash": r["config_hash"],
        "members": r["members"],
        "turns": r["turns"],
        "designs": {k: {m: v[m] for m in KEEP} for k, v in r["designs"].items()},
        "skills": r["skills"],
        "scorecard": r["scorecard"],
        "release": {k: r["release"][k] for k in ("policies", "changes", "harmful", "good")},
        "scaling": r["scaling"],
        "conversation": conversation(),
    }
    out = ROOT / "ui" / "public" / "snapshot.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(snap, indent=1, ensure_ascii=False) + "\n")
