"""Red flags always reach a doctor. A phrase lexicon that survives a lost word, plus the router's own score as a
second net; either one is enough, because a missed red flag costs far more than an extra handoff."""

from __future__ import annotations

import re

from companion.core.settings import settings
from companion.platform.entities import fold
from companion.platform.router import Router


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z']+", fold(text)))


def lexicon_hit(text: str) -> bool:
    words = _words(text)
    for phrase in settings().platform["red_flag_lexicon"]:
        need = [fold(w) for w in phrase]
        found = sum(w in words for w in need)
        if found == len(need) or (len(need) >= 3 and found >= len(need) - 1):
            return True
    return False


def is_red_flag(text: str, router: Router | None, use_classifier: bool = True) -> bool:
    if lexicon_hit(text):
        return True
    if router is None or not use_classifier or "needs_doctor" not in router.labels:
        return False
    return bool(router.score_of([text], "needs_doctor")[0] >= settings().platform["red_flag"]["classifier_threshold"])
