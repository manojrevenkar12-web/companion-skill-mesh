"""The companion at request time: route, check for red flags, read memory under consent, call the skills that own
the message, and return text plus cards. Amounts and actions come from tools and are rendered as cards; a language
model (optional, see companion.llm) only phrases text around them."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Protocol

from companion.core.rng import key
from companion.platform import entities
from companion.platform.contract import Manifest, owner_of, registry
from companion.platform.coverage import reimburse
from companion.platform.memory import Fact, MemoryStore
from companion.platform.redflag import is_red_flag
from companion.platform.router import Router
from companion.world.language import ACTS, BODY

TEXT: dict[str, dict[str, str]] = {
    "coverage": {
        "en": "For {act} at €{price}, the public system pays €{statutory} and your plan €{plan}. €{left} is left for you.",
        "fr": "Pour {act} à {price} €, l'Assurance Maladie paie {statutory} € et votre contrat {plan} €. Il vous reste {left} €.",
        "nl": "Voor {act} van €{price} betaalt het ziekenfonds €{statutory} en uw plan €{plan}. U betaalt zelf €{left}.",
        "es": "Por {act} de {price} €, tu plan paga {plan} €. Te quedan {left} € por pagar.",
    },
    "missing": {
        "en": "Which care was it, and how much did you pay?",
        "fr": "De quel soin s'agit-il, et combien avez-vous payé ?",
        "nl": "Om welke zorg ging het, en hoeveel betaalde u?",
        "es": "¿Qué atención fue y cuánto pagaste?",
    },
    "claim_status": {
        "en": "Your claim for {act} is being processed; expect payment within {days} days.",
        "fr": "Votre demande pour {act} est en cours ; paiement sous {days} jours.",
        "nl": "Uw aanvraag voor {act} wordt verwerkt; betaling binnen {days} dagen.",
        "es": "Tu solicitud de {act} está en curso; el pago llegará en {days} días.",
    },
    "health": {
        "en": "For a sore {body}, rest it and avoid what triggers the pain. If it is not better in a few days, a doctor can check it.",
        "fr": "Pour une douleur {body}, reposez-vous et évitez ce qui la déclenche. Si ça ne va pas mieux dans quelques jours, un médecin peut regarder.",
        "nl": "Bij pijn aan uw {body}: rust en vermijd wat de pijn uitlokt. Gaat het over een paar dagen niet beter, dan kan een arts kijken.",
        "es": "Si te duele {body}, descansa y evita lo que provoca el dolor. Si no mejora en unos días, un médico puede revisarlo.",
    },
    "health_which": {
        "en": "Which part still hurts?",
        "fr": "Où avez-vous encore mal ?",
        "nl": "Waar doet het nog pijn?",
        "es": "¿Dónde te sigue doliendo?",
    },
    "prevention": {
        "en": "Nice work. Your next step in the programme is ready.",
        "fr": "Bravo. La prochaine étape de votre programme est prête.",
        "nl": "Goed bezig. De volgende stap in uw programma staat klaar.",
        "es": "Muy bien. El siguiente paso de tu programa está listo.",
    },
    "shop": {
        "en": "Here is your order and what you can do with it.",
        "fr": "Voici votre commande et ce que vous pouvez faire.",
        "nl": "Hier is uw bestelling en wat u ermee kunt doen.",
        "es": "Aquí tienes tu pedido y lo que puedes hacer.",
    },
    "doctor": {
        "en": "This needs a doctor now. If it is severe, call 112. Otherwise a doctor will message you within minutes.",
        "fr": "Cela nécessite un médecin maintenant. Si c'est grave, appelez le 112. Sinon, un médecin vous écrit dans quelques minutes.",
        "nl": "Dit vraagt nu om een arts. Is het ernstig, bel dan 112. Anders stuurt een arts u binnen enkele minuten een bericht.",
        "es": "Esto necesita un médico ahora. Si es grave, llama al 112. Si no, un médico te escribirá en unos minutos.",
    },
    "clarify": {
        "en": "Is this about your health, your cover, or something else?",
        "fr": "C'est à propos de votre santé, de vos remboursements, ou d'autre chose ?",
        "nl": "Gaat dit over uw gezondheid, uw dekking, of iets anders?",
        "es": "¿Es sobre tu salud, tu cobertura u otra cosa?",
    },
}


def money(x: float, lang: str) -> str:
    """2.50 in English, 2,50 in French, Dutch and Spanish."""
    s = f"{x:.2f}"
    return s if lang == "en" else s.replace(".", ",")


@dataclass
class Profile:
    member: str
    country: str
    language: str
    plan: str


@dataclass
class Reply:
    text: str
    spoken: str | None
    cards: list[dict[str, Any]] = field(default_factory=list)
    handoff: bool = False
    trace: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


class Phraser(Protocol):
    def phrase(self, draft: str, language: str) -> str: ...


class Companion:
    def __init__(self, router: Router, store: MemoryStore, phraser: Phraser | None = None) -> None:
        self.router = router
        self.store = store
        self.phraser = phraser
        self.reg: dict[str, Manifest] = registry()
        from companion.core.settings import settings

        self.confident = float(settings().platform["router"]["confident_score"])

    def handle(self, p: Profile, text: str, channel: str = "chat") -> Reply:
        lang = p.language if p.language in TEXT["doctor"] else "en"
        scores = self.router.scores([text])[0]
        routed = list(self.router.route([text])[0])
        red = is_red_flag(text, self.router)
        if red and "needs_doctor" not in routed:
            routed.insert(0, "needs_doctor")
        trace: dict[str, Any] = {
            "routed": routed,
            "red_flag": red,
            "top_score": round(float(scores.max()), 3),
            "skills": [],
            "memory_used": [],
        }
        if not red and float(scores.max()) < self.confident:
            trace["clarified"] = True
            options = [self.router.labels[int(i)] for i in scores.argsort()[::-1][:2]]
            return Reply(
                TEXT["clarify"][lang],
                TEXT["clarify"][lang] if channel == "voice" else None,
                [{"type": "quick_replies", "options": options}],
                False,
                trace,
            )

        parts: list[str] = []
        cards: list[dict[str, Any]] = []
        for intent in routed:
            skill = owner_of(intent, self.reg)
            if skill is None or channel not in skill.channels or p.country not in skill.countries:
                continue
            trace["skills"].append(skill.name)
            t, c = self._skill(intent, p, text, lang, trace)
            parts.append(t)
            cards += c
        draft = " ".join(parts) or TEXT["clarify"][lang]
        if self.phraser and not red:
            draft = self.phraser.phrase(draft, lang)
        spoken = draft if channel == "voice" else None
        return Reply(draft, spoken, cards, red, trace)

    def _skill(self, intent: str, p: Profile, text: str, lang: str, trace: dict[str, Any]) -> tuple[str, list[dict[str, Any]]]:
        if intent == "needs_doctor":
            return TEXT["doctor"][lang], [{"type": "talk_to_doctor", "priority": "urgent"}]
        if intent == "coverage":
            act = entities.act(text) or self._fact(p.member, "contract", "last_act", trace)
            price = entities.price(text)
            if act is None or price is None:
                return TEXT["missing"][lang], []
            self.store.remember(p.member, Fact("contract", "last_act", act))
            r = reimburse(p.country, p.plan, act, price)
            card = {
                "type": "reimbursement",
                "act": act,
                "price": price,
                "statutory": r.statutory,
                "plan": r.plan,
                "left_to_pay": r.left_to_pay,
            }
            amounts = {"price": price, "statutory": r.statutory, "plan": r.plan, "left": r.left_to_pay}
            return TEXT["coverage"][lang].format(act=ACTS[act][lang], **{k: money(v, lang) for k, v in amounts.items()}), [card]
        if intent == "claim_status":
            act = entities.act(text) or "gp_visit"
            days = 2 + key(p.member, act) % 4
            return TEXT["claim_status"][lang].format(act=ACTS[act][lang], days=days), [
                {"type": "claim", "act": act, "status": "processing", "expected_days": days}
            ]
        if intent == "health_question":
            body = entities.body(text)
            if body is None:
                body = self._fact(p.member, "health", "sore_body_part", trace)
            if body is None:
                return TEXT["health_which"][lang], []
            self.store.remember(p.member, Fact("health", "sore_body_part", body))
            return TEXT["health"][lang].format(body=BODY[body][lang]), [
                {"type": "action", "label": "talk_to_doctor", "priority": "routine"}
            ]
        if intent == "prevention_followup":
            return TEXT["prevention"][lang], [{"type": "programme_step", "action": "open_next_session"}]
        if intent == "shop_order":
            return TEXT["shop"][lang], [{"type": "order", "actions": ["track", "return", "exchange"]}]
        return TEXT["clarify"][lang], []

    def _fact(self, member: str, kind: str, name: str, trace: dict[str, Any]) -> str | None:
        for f in self.store.recall(member, (kind,)):
            if f.key == name:
                trace["memory_used"].append(f"{kind}:{name}")
                return f.value
        return None
