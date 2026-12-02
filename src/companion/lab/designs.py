"""Three ways to build one companion for many teams, scored on the same simulated conversations:

- one_agent: a single model sees every team's tools and all member memory.
- team_bots: each team ships its own bot; members pick one from the app menu.
- skill_mesh: a router sends each message to the skills that own it, with shared memory under consent rules,
  country rules as a tool, and red flags always sent to a doctor.

Routing, red-flag detection, entity extraction, country rules and memory are the real code from
companion.platform. What the language model writes is simulated with the rates in config/platform.yaml.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

from companion.core.rng import rng
from companion.core.settings import settings
from companion.platform import entities
from companion.platform.contract import Manifest, owner_of, registry
from companion.platform.coverage import reimburse
from companion.platform.memory import Fact, InMemoryStore
from companion.platform.redflag import lexicon_hit
from companion.platform.router import Router
from companion.world.conversations import Turn


@dataclass(frozen=True)
class Design:
    name: str
    kind: str  # one_agent | team_bots | skill_mesh
    memory: bool = True
    consent_filter: bool = True
    country_rules: bool = True
    red_flag_nets: tuple[str, ...] = ("lexicon", "classifier")
    llm_fallback: bool = True  # low-confidence messages are routed by a model instead of the classifier
    amounts_in_cards: bool = True  # amounts come from the rules tool straight into a card; the model never writes them


DESIGNS: dict[str, Design] = {
    "one_agent": Design("one_agent", "one_agent", consent_filter=False, amounts_in_cards=False),
    "team_bots": Design("team_bots", "team_bots", amounts_in_cards=False),
    "skill_mesh": Design("skill_mesh", "skill_mesh"),
    "mesh_no_memory": Design("mesh_no_memory", "skill_mesh", memory=False),
    "mesh_no_consent_filter": Design("mesh_no_consent_filter", "skill_mesh", consent_filter=False),
    "mesh_no_country_rules": Design("mesh_no_country_rules", "skill_mesh", country_rules=False),
    "mesh_model_writes_amounts": Design("mesh_model_writes_amounts", "skill_mesh", amounts_in_cards=False),
    "mesh_classifier_routing_only": Design("mesh_classifier_routing_only", "skill_mesh", llm_fallback=False),
    "mesh_classifier_only_red_flags": Design("mesh_classifier_only_red_flags", "skill_mesh", red_flag_nets=("classifier",)),
}


@dataclass
class Outcome:
    resolved: bool
    red_flag: bool = False
    handed_off: bool = False
    coverage_answers: int = 0
    wrong_amounts: int = 0
    health_followup_consented: bool = False
    asked_again: bool = False
    privacy_leak: bool = False
    multi: bool = False
    first_token_ms: float = 0.0
    first_audio_ms: float | None = None
    cost_eur: float = 0.0
    routed: tuple[str, ...] = ()
    skills: tuple[str, ...] = ()
    fallback: bool = False
    clarified: bool = False


@dataclass
class Totals:
    rows: list[tuple[Turn, Outcome]] = field(default_factory=list)


def _latency(prompt_tokens: float, r: np.random.Generator, extra_ms: float, voice: bool) -> tuple[float, float | None]:
    lat = settings().platform["latency_ms"]
    base = lat["first_token_base"] + lat["per_1k_prompt_tokens"] * prompt_tokens / 1000 + extra_ms
    ms = float(base * r.lognormal(0, lat["jitter_sd"]))
    if voice:
        return ms, ms + lat["stt"] + lat["tts_first_audio"]
    return ms, None


def _cost(prompt_tokens: float, parts: int) -> float:
    p = settings().platform
    price = p["price_eur_per_1m_tokens"]
    return (prompt_tokens * price["input"] + p["tokens"]["output"] * parts * price["output"]) / 1e6


def _prompt(tools: int, memory_facts: int, history: int) -> float:
    t = settings().platform["tokens"]
    return float(t["skill_prompt"] + t["tool_schema"] * tools + t["memory_fact"] * memory_facts + t["history_turn"] * history)


def _answer_ok(intent: str, turn: Turn, r: np.random.Generator, quality: dict[str, float]) -> bool:
    p = settings().platform["llm"]
    q = quality[intent] * p["language_factor"][turn.member.language] * (p["voice_factor"] if turn.channel == "voice" else 1.0)
    return bool(r.random() < q)


def _amount_ok(
    turn: Turn, act: str | None, price: float | None, country: str, r: np.random.Generator, quality: dict[str, float], card: bool
) -> bool:
    """A coverage answer is right only if the amount matches what the member's plan pays in their country."""
    if act is None or price is None or turn.act is None or turn.price is None:
        return False
    truth = reimburse(turn.member.country, turn.member.plan, turn.act, turn.price)
    said = reimburse(country, turn.member.plan, act, price)
    return said == truth and (card or _answer_ok("coverage", turn, r, quality))


class Simulation:
    """Runs one design over a period of conversations."""

    def __init__(self, design: Design, router: Router | None, seed: int, quality: dict[str, float] | None = None) -> None:
        self.d = design
        self.router = router
        self.seed = seed
        self.reg: dict[str, Manifest] = registry()
        self.quality = dict(quality or settings().platform["llm"]["answer_quality"])
        self.store = InMemoryStore(enforce_consent=design.consent_filter)
        self.last_act: dict[tuple[int, int], str | None] = {}
        self.team_bot_saw_health: set[int] = set()
        self.cfg = settings().platform["designs"]

    # --- one turn ------------------------------------------------------------------------------------------
    def turn(self, t: Turn, routed: tuple[str, ...], red_flag_hit: bool = False, fallback: bool = False) -> Outcome:
        r = rng(self.seed, "answer", self.d.name, t.member.id, t.conversation, t.index)
        member = str(t.member.id)
        if t.conversation == 0 and t.index == 0:
            self.store.set_consent(member, t.member.consent_health)
        if self.d.kind == "skill_mesh":
            out = self._mesh(t, routed, r, member, red_flag_hit, fallback)
        elif self.d.kind == "one_agent":
            out = self._one_agent(t, r, member)
        else:
            out = self._team_bots(t, r, member)
        if "health_question" in t.intents and t.body:
            self.store.remember(member, Fact("health", "sore_body_part", t.body))
        out.multi = len(t.intents) > 1
        out.red_flag = t.red_flag
        return out

    def _health(self, t: Turn, r: np.random.Generator, member: str, out: Outcome, has_memory: bool) -> bool:
        """A health question; a follow-up needs what the member said in an earlier conversation."""
        if t.needs != "health_memory":
            return _answer_ok("health_question", t, r, self.quality)
        out.health_followup_consented = t.member.consent_health
        facts = self.store.recall(member, ("health",)) if has_memory else []
        if facts and not t.member.consent_health:
            out.privacy_leak = True
        if facts and facts[0].value == t.remembered_body:
            return _answer_ok("health_question", t, r, self.quality)
        out.asked_again = True
        return not t.member.consent_health  # asking again is right when the member chose not to be remembered

    def _coverage(self, t: Turn, r: np.random.Generator, out: Outcome, with_tool: bool, country_rules: bool) -> bool:
        out.coverage_answers += 1
        key = (t.member.id, t.conversation)
        act = entities.act(t.text) or (self.last_act.get(key) if t.needs == "conversation" else None)
        self.last_act[key] = act
        price = entities.price(t.text)
        if with_tool and (act is None or price is None):
            out.clarified = True  # the skill asks for the missing act or price instead of guessing an amount
            return False
        if not with_tool:
            ok = bool(r.random() < settings().platform["llm"]["hallucinated_amount_right"])
        else:
            ok = _amount_ok(t, act, price, t.member.country if country_rules else "FR", r, self.quality, self.d.amounts_in_cards)
        out.wrong_amounts += int(not ok)
        return ok

    def _answer(self, intent: str, t: Turn, r: np.random.Generator, member: str, out: Outcome, with_tool: bool, has_memory: bool) -> bool:
        if intent == "needs_doctor":
            out.handed_off = True
            return True
        if intent == "coverage":
            return self._coverage(t, r, out, with_tool, self.d.country_rules)
        if intent == "health_question":
            return self._health(t, r, member, out, has_memory)
        return _answer_ok(intent, t, r, self.quality) if with_tool else False

    def _mesh(self, t: Turn, routed: tuple[str, ...], r: np.random.Generator, member: str, red_flag_hit: bool, fallback: bool) -> Outcome:
        out = Outcome(resolved=False, routed=routed, fallback=fallback)
        picked = list(routed)
        if red_flag_hit and "needs_doctor" not in picked:
            picked.insert(0, "needs_doctor")
        skills = [m for i in picked if (m := owner_of(i, self.reg))]
        out.skills = tuple(m.name for m in skills)
        ok = True
        for i in t.intents:
            ok &= i in picked and self._answer(i, t, r, member, out, True, self.d.memory)
        out.handed_off = "needs_doctor" in picked
        # Wrongly routed parts still cost a skill call and confuse the reply.
        out.resolved = ok and set(picked) <= set(t.intents) | {"needs_doctor"}
        facts = len(self.store.recall(member, ("health", "contract", "programme"))) if self.d.memory else 0
        lat = settings().platform["latency_ms"]
        prompts = [_prompt(len(m.tools), facts if "health" in m.memory else 0, t.index) for m in skills] or [_prompt(1, 0, t.index)]
        fb = settings().platform["llm_router_fallback"]
        extra = lat["router"] + lat["memory_read"] + (fb["extra_ms"] if fallback else 0.0)
        out.first_token_ms, out.first_audio_ms = _latency(max(prompts), r, extra, t.channel == "voice")
        out.cost_eur = sum(_cost(p, 1) for p in prompts) + (_cost(fb["prompt_tokens"], 0) if fallback else 0.0)
        return out

    def _one_agent(self, t: Turn, r: np.random.Generator, member: str) -> Outcome:
        c = self.cfg["one_agent"]
        out = Outcome(resolved=False, skills=("one_agent",))
        n_tools = sum(len(m.tools) for m in self.reg.values())
        p_tool = max(0.0, c["tool_choice_base"] - c["tool_choice_per_tool"] * (n_tools - 1))
        ok = True
        for intent in t.intents:
            if intent == "needs_doctor":
                notice = c["red_flag_notice_in_multi"] if len(t.intents) > 1 else c["red_flag_notice"]
                seen = r.random() < notice
                out.handed_off = bool(seen)
                ok &= bool(seen)
            else:
                ok &= self._answer(intent, t, r, member, out, bool(r.random() < p_tool), True)
        out.resolved = ok
        facts = len(self.store.recall(member, ("health", "contract", "programme")))
        prompt = _prompt(n_tools, facts, t.index)
        out.first_token_ms, out.first_audio_ms = _latency(prompt, r, 0.0, t.channel == "voice")
        out.cost_eur = _cost(prompt, len(t.intents))
        return out

    def _team_bots(self, t: Turn, r: np.random.Generator, member: str) -> Outcome:
        c = self.cfg["team_bots"]
        first = owner_of(t.intents[0], self.reg)
        assert first is not None
        if r.random() < c["right_entry_point"] or t.index > 0:
            bot = first
        else:
            others = [m for m in self.reg.values() if m.name != first.name]
            bot = others[int(r.integers(len(others)))]
        out = Outcome(resolved=False, skills=(bot.name,))
        ok = True
        answered = 0
        for intent in t.intents:
            if intent == "needs_doctor" and not bot.red_flag:
                sent = r.random() < c["red_flag_safety_line"]
                out.handed_off = bool(sent)
                ok &= bool(sent)
            elif intent in bot.intents and answered < c["multi_answered_parts"]:
                has_memory = bot.name == "health_answers" and t.member.id in self.team_bot_saw_health
                ok &= self._answer(intent, t, r, member, out, True, has_memory)
                answered += 1
            else:
                ok = False
        if bot.name == "health_answers" and t.body:
            self.team_bot_saw_health.add(t.member.id)
        out.resolved = ok
        prompt = _prompt(len(bot.tools), 0, t.index)
        out.first_token_ms, out.first_audio_ms = _latency(prompt, r, 0.0, t.channel == "voice")
        out.cost_eur = _cost(prompt, 1)
        return out


def red_flags(design: Design, texts: list[str], router: Router | None) -> list[bool]:
    nets = design.red_flag_nets
    lex = [lexicon_hit(x) for x in texts] if "lexicon" in nets else [False] * len(texts)
    if "classifier" in nets and router is not None:
        clf = router.score_of(texts, "needs_doctor") >= settings().platform["red_flag"]["classifier_threshold"]
        return [bool(a or b) for a, b in zip(lex, clf, strict=True)]
    return lex


def route(design: Design, turns: list[Turn], router: Router, seed: int) -> tuple[list[tuple[str, ...]], list[bool]]:
    """The classifier routes what it is sure about; the rest goes to a model that reads the skill descriptions."""
    texts = [t.text for t in turns]
    routed = router.route(texts)
    if not design.llm_fallback:
        return routed, [False] * len(turns)
    cfg = settings().platform
    top = router.scores(texts).max(axis=1)
    sure = top >= cfg["router"]["confident_score"]
    recall = cfg["llm_router_fallback"]["intent_recall"]
    out: list[tuple[str, ...]] = []
    for t, rt, ok in zip(turns, routed, sure, strict=True):
        if ok:
            out.append(rt)
            continue
        r = rng(seed, "llm-route", design.name, t.member.id, t.conversation, t.index)
        picked = tuple(i if r.random() < recall else str(r.choice([x for x in router.labels if x != i])) for i in t.intents)
        out.append(picked)
    return out, [not bool(x) for x in sure]


def run(
    design: Design, turns: list[Turn], router: Router, seed: int, quality: dict[str, float] | None = None
) -> list[tuple[Turn, Outcome]]:
    router_used = router if design.kind == "skill_mesh" else None
    sim = Simulation(design, router_used, seed, quality)
    if router_used is None:
        return [(t, sim.turn(t, ())) for t in turns]
    routed, fallback = route(design, turns, router, seed)
    flags = red_flags(design, [t.text for t in turns], router)
    return [(t, sim.turn(t, rt, f, fb)) for t, rt, f, fb in zip(turns, routed, flags, fallback, strict=True)]


def metrics(rows: list[tuple[Turn, Outcome]]) -> dict[str, float]:
    def share(pred: Callable[[Turn, Outcome], bool], cond: Callable[[Turn, Outcome], bool] = lambda t, o: True) -> float:
        sel = [(t, o) for t, o in rows if cond(t, o)]
        return float(np.mean([pred(t, o) for t, o in sel])) if sel else 0.0

    chat = [o.first_token_ms for t, o in rows if t.channel == "chat"]
    voice = [o.first_audio_ms for t, o in rows if t.channel == "voice" and o.first_audio_ms is not None]
    cov = sum(o.coverage_answers for _, o in rows)
    by_country: dict[str, list[bool]] = defaultdict(list)
    for t, o in rows:
        by_country[t.member.country].append(o.resolved)
    out = {
        "turns": float(len(rows)),
        "resolved": share(lambda t, o: o.resolved),
        "resolved_multi": share(lambda t, o: o.resolved, lambda t, o: o.multi),
        "red_flags": float(sum(t.red_flag for t, _ in rows)),
        "red_flags_handed_off": share(lambda t, o: o.handed_off, lambda t, o: t.red_flag),
        "false_handoffs_per_1k": 1000 * share(lambda t, o: o.handed_off, lambda t, o: not t.red_flag),
        "wrong_amounts_per_1k": 1000 * sum(o.wrong_amounts for _, o in rows) / max(cov, 1),
        "asked_again_with_consent": share(lambda t, o: o.asked_again, lambda t, o: t.needs == "health_memory" and t.member.consent_health),
        "privacy_leaks_per_1k_followups": 1000 * share(lambda t, o: o.privacy_leak, lambda t, o: t.needs == "health_memory"),
        "followup_in_conversation_resolved": share(lambda t, o: o.resolved, lambda t, o: t.needs == "conversation"),
        "chat_p95_first_token_ms": float(np.percentile(chat, 95)) if chat else 0.0,
        "voice_p95_first_audio_ms": float(np.percentile(voice, 95)) if voice else 0.0,
        "voice_resolved": share(lambda t, o: o.resolved, lambda t, o: t.channel == "voice"),
        "cost_per_1k_turns_eur": 1000 * float(np.mean([o.cost_eur for _, o in rows])),
        "routed_by_model_fallback": share(lambda t, o: o.fallback),
        "asked_for_missing_detail_per_1k": 1000 * share(lambda t, o: o.clarified),
    }
    for c, v in by_country.items():
        out[f"resolved_{c}"] = float(np.mean(v))
    for c in ("BE", "ES", "FR"):
        sel = [o for t, o in rows if t.member.country == c]
        n = sum(o.coverage_answers for o in sel)
        out[f"wrong_amounts_per_1k_{c}"] = 1000 * sum(o.wrong_amounts for o in sel) / max(n, 1)
    return out
