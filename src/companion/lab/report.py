"""Writes the held-out results into the README between the results markers. Never edit that part by hand."""

from __future__ import annotations

import json
from typing import Any

from companion.core.settings import ROOT

START, END = "<!-- results:start -->", "<!-- results:end -->"

LABEL = {
    "one_agent": "One agent with every team's tools and all member memory",
    "team_bots": "A bot per team, picked by the member from the app",
    "skill_mesh": "**Skill mesh: router, team skills, shared memory under consent, rules as tools**",
    "mesh_no_memory": "Mesh without memory between conversations",
    "mesh_no_consent_filter": "Mesh that stores health details without consent",
    "mesh_no_country_rules": "Mesh using French rules for every country",
    "mesh_model_writes_amounts": "Mesh where the model writes amounts instead of a card",
    "mesh_classifier_routing_only": "Mesh without the model fallback for unsure routing",
    "mesh_classifier_only_red_flags": "Mesh with the classifier as the only red-flag net",
}
MAIN = ("one_agent", "team_bots", "skill_mesh")
POLICY = {
    "ship_all": "Ship every change",
    "own_tests_only": "Each team runs its own tests",
    "platform_gate": "**Platform gate: every team's tests, red flags, latency budget**",
}
STATUS = {"green": "🟢 green", "amber": "🟠 amber", "red": "🔴 red"}


def pct(x: float, d: int = 1) -> str:
    return f"{100 * x:.{d}f}%"


def num(x: float, d: int = 0) -> str:
    return f"{x:,.{d}f}"


def render(r: dict[str, Any]) -> str:
    d = r["designs"]
    out = [
        f"Held-out seeds {', '.join(map(str, r['seeds']))}, run once (config `{r['config_hash']}`): **{num(r['members'])} simulated members** in France, "
        f"Belgium and Spain writing in French, Dutch, Spanish and English, **{num(r['turns'])} turns** per design, "
        f"{pct(d['skill_mesh']['red_flags'] / d['skill_mesh']['turns'])} of them red flags. Same members, same messages and same luck for every design. "
        f"The router trained on {num(r['router_training_examples'])} messages from separate seeds and never saw one phrasing per intent and language.",
        "",
        "**One companion, three ways to build it**",
        "",
        "| Design | Resolved | Two-part messages resolved | Red flags sent to a doctor | Wrong amounts per 1k coverage answers | Health details used without consent, per 1k follow-ups | Chat p95 to first token | Voice p95 to first audio | Cost per 1k turns |",
        "|---|--:|--:|--:|--:|--:|--:|--:|--:|",
    ]
    for i, k in enumerate(LABEL):
        if k not in d:
            continue
        if i == len(MAIN):
            out.append("| *Ablations of the mesh* | | | | | | | | |")
        m = d[k]
        out.append(
            f"| {LABEL[k]} | {pct(m['resolved'])} | {pct(m['resolved_multi'])} | {pct(m['red_flags_handed_off'])} | {num(m['wrong_amounts_per_1k'], 1)} | "
            f"{num(m['privacy_leaks_per_1k_followups'])} | {num(m['chat_p95_first_token_ms'])} ms | {num(m['voice_p95_first_audio_ms'])} ms | €{m['cost_per_1k_turns_eur']:.2f} |"
        )
    mesh = d["skill_mesh"]
    out += [
        "",
        f"The mesh sends {pct(mesh['routed_by_model_fallback'])} of messages, the ones its classifier is unsure about, to a model that reads the skill "
        f"descriptions; that fallback is most of its p95 latency. When a coverage question lacks the care or the price, the skill asks "
        f"({num(mesh['asked_for_missing_detail_per_1k'], 1)} per 1k turns) instead of guessing an amount.",
        "",
        "**By country** (resolved, and wrong amounts per 1k coverage answers)",
        "",
        "| Design | France | Belgium | Spain | Wrong amounts FR | BE | ES |",
        "|---|--:|--:|--:|--:|--:|--:|",
    ]
    for k in ("one_agent", "skill_mesh", "mesh_no_country_rules"):
        m = d[k]
        out.append(
            f"| {LABEL[k]} | {pct(m['resolved_FR'])} | {pct(m['resolved_BE'])} | {pct(m['resolved_ES'])} | "
            f"{num(m['wrong_amounts_per_1k_FR'], 1)} | {num(m['wrong_amounts_per_1k_BE'], 1)} | {num(m['wrong_amounts_per_1k_ES'], 1)} |"
        )
    rel = r["release"]
    out += [
        "",
        f"**Teams shipping changes** ({num(rel['changes'])} simulated changes over the period, {num(rel['harmful'])} of them harmful: a worse prompt, "
        "a skill over its latency budget, or new training phrases that pull another team's messages)",
        "",
        "| Policy | Changes shipped | Harmful changes shipped | Good changes blocked | Routing recall after | Red-flag recall after |",
        "|---|--:|--:|--:|--:|--:|",
    ]
    for k, lab in POLICY.items():
        p = rel["policies"][k]
        out.append(
            f"| {lab} | {num(p['shipped'])} | {num(p['harmful_shipped'])} of {num(rel['harmful'])} | {num(p['good_blocked'])} of {num(rel['good'])} | "
            f"{pct(p['routing_recall_after'])} | {pct(p['red_flag_recall_after'])} |"
        )
    out += [
        "",
        "Overlapping training phrases pass a team's own tests because they raise its own recall. The red-flag lexicon kept doctor handoffs safe "
        "under every policy; what those changes broke was routing for the other teams.",
        "",
        "**As more teams plug in** (router retrained per step, measured on phrasings it never saw)",
        "",
        "| Skills | Mesh routing accuracy | Classifier sure, no model call | One agent picks the right tool | One agent prompt | Mesh prompt | One agent first token | Mesh first token |",
        "|--:|--:|--:|--:|--:|--:|--:|--:|",
    ]
    for s in r["scaling"]:
        out.append(
            f"| {int(s['skills'])} | {pct(s['mesh_routing_accuracy'])} | {pct(s['mesh_classifier_sure_share'], 0)} | {pct(s['one_agent_tool_choice'])} | "
            f"{num(s['one_agent_prompt_tokens'])} tokens | {num(s['mesh_prompt_tokens'])} tokens | {num(s['one_agent_first_token_ms'])} ms | {num(s['mesh_first_token_ms'])} ms |"
        )
    out += [
        "",
        "**Scorecard per skill** (owners, objectives and guardrails from `config/skills.yaml`)",
        "",
        "| Skill | Team | Status | Resolved | Guardrails missed |",
        "|---|---|---|--:|---|",
    ]
    for s in r["scorecard"]:
        missed = [f"{g['name']}: {g['value']:.3g} vs {g['limit']:.3g}" for g in s["guardrails"] if not g["ok"]]
        out.append(
            f"| {s['skill'].replace('_', ' ')} | {s['team']} | {STATUS[s['status']]} | {pct(s['objective']['value'])} (≥ {pct(s['objective']['limit'], 0)}) | {'; '.join(missed) or 'none'} |"
        )
    return "\n".join(out)


def write_readme() -> None:
    r = json.loads((ROOT / "results" / "heldout.json").read_text())
    p = ROOT / "README.md"
    s = p.read_text()
    a, b = s.index(START) + len(START), s.index(END)
    p.write_text(s[:a] + "\n" + render(r) + "\n" + s[b:])
