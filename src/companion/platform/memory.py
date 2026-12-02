"""Member memory. Health details are kept between conversations only with the member's consent; withdrawing consent
deletes them. Contract and programme facts are part of the insurance relationship and need no extra consent."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Protocol

KINDS = ("health", "contract", "programme")
NEEDS_CONSENT = {"health"}


@dataclass(frozen=True)
class Fact:
    kind: str
    key: str
    value: str


class MemoryStore(Protocol):
    def set_consent(self, member: str, health: bool) -> None: ...
    def consent(self, member: str) -> bool: ...
    def remember(self, member: str, fact: Fact) -> bool: ...
    def recall(self, member: str, kinds: tuple[str, ...]) -> list[Fact]: ...
    def erase(self, member: str) -> None: ...


class InMemoryStore:
    """Same behaviour as the PostgreSQL store; used by the simulation and in tests."""

    def __init__(self, enforce_consent: bool = True) -> None:
        self.enforce = enforce_consent
        self._consent: dict[str, bool] = {}
        self._facts: dict[str, dict[tuple[str, str], Fact]] = defaultdict(dict)

    def set_consent(self, member: str, health: bool) -> None:
        self._consent[member] = health
        if not health and self.enforce:
            self._facts[member] = {k: f for k, f in self._facts[member].items() if f.kind not in NEEDS_CONSENT}

    def consent(self, member: str) -> bool:
        return self._consent.get(member, False)

    def remember(self, member: str, fact: Fact) -> bool:
        if fact.kind not in KINDS:
            raise ValueError(f"unknown memory kind {fact.kind!r}")
        if self.enforce and fact.kind in NEEDS_CONSENT and not self.consent(member):
            return False
        self._facts[member][(fact.kind, fact.key)] = fact
        return True

    def recall(self, member: str, kinds: tuple[str, ...]) -> list[Fact]:
        return [f for f in self._facts[member].values() if f.kind in kinds]

    def erase(self, member: str) -> None:
        self._facts.pop(member, None)
        self._consent.pop(member, None)
