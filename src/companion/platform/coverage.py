"""The country rules tool: what the public system pays, what the member's plan adds, what is left to pay.
The same function scores the simulation's truth and answers members, so a design that skips it can be measured."""

from __future__ import annotations

from dataclasses import dataclass

from companion.core.settings import settings


@dataclass(frozen=True)
class Reimbursement:
    statutory: float
    plan: float
    left_to_pay: float


def reimburse(country: str, plan: str, act: str, price: float) -> Reimbursement:
    c = settings().countries
    rule = c["countries"][country]["acts"][act]
    level = c["plans"][country][plan]
    statutory = max(0.0, rule["base"] * rule["statutory_rate"] - rule["deductible"])
    statutory = min(statutory, price)
    top = min(level["cap"], level["top_up"] * (price - statutory))
    top = round(max(0.0, top), 2)
    statutory = round(statutory, 2)
    return Reimbursement(statutory, top, round(price - statutory - top, 2))
