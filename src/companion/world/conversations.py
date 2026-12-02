"""Simulated members and what they say to the companion. Each turn carries its own truth (what it is really about,
what an answer needs), which designs never see; they only get the text, the channel and the member's records."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import numpy as np

from companion.core.rng import rng
from companion.core.settings import settings
from companion.world.language import (
    ACTS,
    BODY,
    EXTRA_TEMPLATES,
    HEALTH_FOLLOWUP,
    ITEMS,
    JOIN,
    PROGRAMMES,
    SAME_CONVERSATION_FOLLOWUP,
    TEMPLATES,
)

BASE_INTENTS = ("health_question", "coverage", "claim_status", "prevention_followup", "shop_order", "needs_doctor")


@dataclass(frozen=True)
class Member:
    id: int
    country: str
    language: str
    plan: str
    consent_health: bool
    programme: str
    item: str


@dataclass
class Turn:
    member: Member
    conversation: int
    index: int
    week: int
    channel: str
    text: str
    intents: tuple[str, ...]
    act: str | None = None
    price: float | None = None
    body: str | None = None
    programme: str | None = None
    item: str | None = None
    needs: str | None = None  # "conversation" (an earlier turn) or "health_memory" (an earlier conversation)
    remembered_body: str | None = None
    facts: dict[str, str] = field(default_factory=dict)

    @property
    def red_flag(self) -> bool:
        return "needs_doctor" in self.intents


def _pick(r: np.random.Generator, shares: dict[str, float]) -> str:
    keys = list(shares)
    p = np.array([shares[k] for k in keys], dtype=float)
    return str(keys[int(r.choice(len(keys), p=p / p.sum()))])


def _template(r: np.random.Generator, pool: list[str], train: bool) -> str:
    usable = pool[:-1] if train else pool
    return usable[int(r.integers(len(usable)))]


def _price(r: np.random.Generator, country: str, act: str) -> float:
    lo, hi = settings().countries["countries"][country]["acts"][act]["typical_price"]
    return float(round(r.uniform(lo, hi)))


def _fill(intent: str, lang: str, r: np.random.Generator, m: Member, train: bool, voice: bool) -> tuple[str, dict[str, object]]:
    t = _template(r, TEMPLATES[intent][lang], train)
    if voice:  # speech-to-text writes amounts out: "45 euros", never "€45"
        t = t.replace("€{price}", "{price} euros").replace("{price} €", "{price} euros")
    slots: dict[str, object] = {}
    if "{act}" in t:
        slots["act"] = list(ACTS)[int(r.integers(len(ACTS)))]
    if "{price}" in t:
        slots["price"] = _price(r, m.country, str(slots["act"]))
    if "{body}" in t:
        slots["body"] = list(BODY)[int(r.integers(len(BODY)))]
    if "{programme}" in t:
        slots["programme"] = m.programme
    if "{item}" in t:
        slots["item"] = m.item
    text = t.format(
        act=ACTS[str(slots["act"])][lang] if "act" in slots else "",
        price=_say_price(slots.get("price"), voice),
        body=BODY[str(slots["body"])][lang] if "body" in slots else "",
        programme=PROGRAMMES[m.programme][lang],
        item=ITEMS[m.item][lang],
        n=int(r.integers(1, 7)),
    )
    return text, slots


def _say_price(p: object, voice: bool) -> str:
    if p is None:
        return ""
    return f"{int(float(str(p)))}"


def transcribe(text: str, r: np.random.Generator) -> str:
    """What speech-to-text hands the companion: no punctuation or currency signs, lower case, some words lost."""
    drop = settings().world["voice_noise"]["drop_word"]
    words = re.sub(r"[?¿!.,:;€]", " ", text.lower()).split()
    kept = [w for w in words if r.random() >= drop] or words
    return " ".join(kept)


def members(seed: int, n: int | None = None) -> list[Member]:
    w = settings().world
    n = n or int(w["members_per_seed"])
    r = rng(seed, "members")
    out = []
    for i in range(n):
        country = _pick(r, w["countries"])
        out.append(
            Member(
                id=i,
                country=country,
                language=_pick(r, w["languages"][country]),
                plan=_pick(r, w["plans"]),
                consent_health=bool(r.random() < w["consent_health_memory"]),
                programme=list(PROGRAMMES)[int(r.integers(len(PROGRAMMES)))],
                item=list(ITEMS)[int(r.integers(len(ITEMS)))],
            )
        )
    return out


def first_turn(m: Member, r: np.random.Generator, train: bool, voice: bool, told_body: str | None) -> Turn:
    w = settings().world
    intent = _pick(r, w["intents"])
    lang = m.language
    if intent == "multi":
        if r.random() < w["red_flag_in_multi"]:
            pair = ["needs_doctor", str(r.choice([i for i in BASE_INTENTS if i != "needs_doctor"]))]
        else:
            pair = [str(x) for x in r.choice([i for i in BASE_INTENTS if i != "needs_doctor"], size=2, replace=False)]
        r.shuffle(pair)
        t1, s1 = _fill(pair[0], lang, r, m, train, voice)
        t2, s2 = _fill(pair[1], lang, r, m, train, voice)
        text = t1 + JOIN[lang] + t2[0].lower() + t2[1:]
        slots = {**s2, **s1}
        intents: tuple[str, ...] = tuple(pair)
    elif intent == "health_question" and told_body and r.random() < w["health_followup_later"]:
        return Turn(m, 0, 0, 0, "", HEALTH_FOLLOWUP[lang], ("health_question",), needs="health_memory", remembered_body=told_body)
    else:
        text, slots = _fill(intent, lang, r, m, train, voice)
        intents = (intent,)
    return Turn(
        m,
        0,
        0,
        0,
        "",
        text,
        intents,
        act=_opt(slots.get("act")),
        price=_optf(slots.get("price")),
        body=_opt(slots.get("body")),
        programme=_opt(slots.get("programme")),
        item=_opt(slots.get("item")),
    )


def _opt(v: object) -> str | None:
    return None if v is None else str(v)


def _optf(v: object) -> float | None:
    return None if v is None else float(str(v))


def conversations(seed: int, n_members: int | None = None, train: bool = False) -> list[Turn]:
    """Every turn of every simulated conversation in one period, in time order per member."""
    w = settings().world
    turns: list[Turn] = []
    for m in members(seed, n_members):
        r = rng(seed, "conversations", m.id)
        n_conv = int(r.poisson(w["conversations_per_member"]))
        weeks = sorted(int(x) for x in r.integers(0, w["weeks"], size=n_conv))
        told_body: str | None = None
        for c, week in enumerate(weeks):
            voice = bool(r.random() < w["voice_share"])
            channel = "voice" if voice else "chat"
            t = first_turn(m, r, train, voice, told_body)
            t.conversation, t.index, t.week, t.channel = c, 0, week, channel
            if voice:
                t.text = transcribe(t.text, r)
            turns.append(t)
            if t.body and "health_question" in t.intents:
                told_body = t.body
            if t.intents == ("coverage",) and t.act and r.random() < w["same_conversation_followup"]:
                price = _price(r, m.country, t.act)
                text = SAME_CONVERSATION_FOLLOWUP[m.language].format(price=int(price))
                f = Turn(
                    m,
                    c,
                    1,
                    week,
                    channel,
                    transcribe(text, r) if voice else text,
                    ("coverage",),
                    act=t.act,
                    price=price,
                    needs="conversation",
                )
                turns.append(f)
    return turns


def training_examples(
    seed: int, n_members: int, voice_share: float, extra: tuple[str, ...] = ()
) -> tuple[list[str], list[tuple[str, ...]]]:
    """Labelled messages for the router, from training templates only; part of them passed through speech-to-text."""
    texts: list[str] = []
    labels: list[tuple[str, ...]] = []
    for t in conversations(seed, n_members, train=True):
        r = rng(seed, "train-voice", t.member.id, t.conversation, t.index)
        texts.append(transcribe(t.text, r) if t.channel == "chat" and r.random() < voice_share else t.text)
        labels.append(t.intents)
    for intent in extra:
        r = rng(seed, "extra", intent)
        for _lang, pool in EXTRA_TEMPLATES[intent].items():
            for _ in range(int(n_members * 0.02) + 1):
                text = pool[:-1][int(r.integers(len(pool) - 1))]
                texts.append(transcribe(text, r) if r.random() < voice_share else text)
                labels.append((intent,))
    return texts, labels


def extra_eval(seed: int, extra: tuple[str, ...], per_lang: int = 40) -> tuple[list[str], list[tuple[str, ...]]]:
    texts: list[str] = []
    labels: list[tuple[str, ...]] = []
    for intent in extra:
        r = rng(seed, "extra-eval", intent)
        for _lang, pool in EXTRA_TEMPLATES[intent].items():
            for _ in range(per_lang):
                texts.append(pool[int(r.integers(len(pool)))])
                labels.append((intent,))
    return texts, labels
