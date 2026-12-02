"""What happens as more teams plug in. The router is retrained with each new team's intents and measured on
phrasings it never saw; the single agent's tool choice and prompt size follow config/platform.yaml."""

from __future__ import annotations

import numpy as np

from companion.core.settings import settings
from companion.platform.contract import registry
from companion.platform.router import train
from companion.world.conversations import conversations, extra_eval, training_examples
from companion.world.language import EXTRA_TEMPLATES

EXTRA_TOOLS_PER_SKILL = 2


def run(seed: int) -> list[dict[str, float]]:
    eng = settings().engine
    p = settings().platform
    reg = registry()
    base_tools = sum(len(m.tools) for m in reg.values())
    base_eval = [t for t in conversations(seed, 3000) if not t.needs and len(t.intents) == 1]
    rows = []
    for n in eng["scaling_skill_counts"]:
        extra = tuple(list(EXTRA_TEMPLATES)[: max(0, int(n) - len(reg))])
        x, y = training_examples(
            int(eng["router_training_seed"]), int(eng["router_training_members"]), float(p["router"]["voice_augmented_share"]), extra
        )
        router = train(x, y)
        ex, ey = extra_eval(seed, extra)
        texts = [t.text for t in base_eval] + ex
        truth = [t.intents[0] for t in base_eval] + [lab[0] for lab in ey]
        scores = router.scores(texts)
        top = [router.labels[int(i)] for i in np.argmax(scores, axis=1)]
        sure = scores.max(axis=1) >= p["router"]["confident_score"]
        fb = p["llm_router_fallback"]
        right = [(a == b) if s else True for a, b, s in zip(top, truth, sure, strict=True)]
        acc = float(np.mean(right)) * 1.0 - float(np.mean(~sure)) * (1 - fb["intent_recall"])
        tools = base_tools + EXTRA_TOOLS_PER_SKILL * len(extra)
        c = p["designs"]["one_agent"]
        t = p["tokens"]
        lat = p["latency_ms"]
        one_prompt = t["skill_prompt"] + t["tool_schema"] * tools
        mesh_prompt = t["skill_prompt"] + t["tool_schema"] * 3
        rows.append(
            {
                "skills": float(n),
                "mesh_routing_accuracy": acc,
                "mesh_classifier_sure_share": float(np.mean(sure)),
                "one_agent_tool_choice": max(0.0, c["tool_choice_base"] - c["tool_choice_per_tool"] * (tools - 1)),
                "one_agent_prompt_tokens": float(one_prompt),
                "mesh_prompt_tokens": float(mesh_prompt),
                "one_agent_first_token_ms": lat["first_token_base"] + lat["per_1k_prompt_tokens"] * one_prompt / 1000,
                "mesh_first_token_ms": lat["first_token_base"]
                + lat["per_1k_prompt_tokens"] * mesh_prompt / 1000
                + lat["router"]
                + lat["memory_read"],
            }
        )
    return rows
