"""Pulls the care act, the price and the body part out of a member's message, in any of the four languages."""

from __future__ import annotations

import re
import unicodedata

ACT_WORDS: dict[str, tuple[str, ...]] = {
    "gp_visit": ("gp", "generaliste", "huisarts", "cabecera"),
    "physio_session": ("physio", "kine", "kinesitherapie", "fisioterapia"),
    "dental_crown": ("crown", "couronne", "tandkroon", "corona"),
    "glasses": ("glasses", "lunettes", "bril", "gafas"),
    "therapy_session": ("therapy", "psy", "psycholoog", "psicologo"),
    "specialist_visit": ("specialist", "specialiste", "especialista"),
}
BODY_WORDS: dict[str, tuple[str, ...]] = {
    "knee": ("knee", "genou", "knie", "rodilla"),
    "back": ("back", "dos", "rug", "espalda"),
    "shoulder": ("shoulder", "epaule", "schouder", "hombro"),
    "ankle": ("ankle", "cheville", "enkel", "tobillo"),
}
_PRICE = re.compile(r"(?:€\s*(\d+(?:[.,]\d{1,2})?))|(?:(\d+(?:[.,]\d{1,2})?)\s*(?:€|(?:eur|euro|euros)\b))")


def fold(text: str) -> str:
    """Lower case without accents, so 'kiné' and 'kine' match."""
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c))


def _find(text: str, table: dict[str, tuple[str, ...]]) -> str | None:
    words = set(re.findall(r"[a-z]+", fold(text)))
    for key, stems in table.items():
        if any(s in words for s in stems):
            return key
    return None


def act(text: str) -> str | None:
    return _find(text, ACT_WORDS)


def body(text: str) -> str | None:
    return _find(text, BODY_WORDS)


def price(text: str) -> float | None:
    m = _PRICE.search(fold(text))
    if not m:
        return None
    return float((m.group(1) or m.group(2)).replace(",", "."))
