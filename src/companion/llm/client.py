"""Optional phrasing model behind an OpenAI-compatible chat completions API (Azure OpenAI, Mistral, a self-hosted
gateway). It only rewrites the draft for tone; numbers and actions stay in cards. If the call fails or the rewrite
changes a number, the draft is used as is."""

from __future__ import annotations

import re

import httpx

SYSTEM = (
    "You rewrite a health insurer's companion reply so it reads warm and plain, in the member's language ({lang}). "
    "Keep every number, amount and instruction exactly. Do not add medical advice. Answer with the rewritten text only."
)
_NUM = re.compile(r"\d+(?:[.,]\d+)?")


class ChatPhraser:
    def __init__(self, base_url: str, api_key: str, model: str, transport: httpx.BaseTransport | None = None, timeout: float = 2.0) -> None:
        self.client = httpx.Client(base_url=base_url, headers={"Authorization": f"Bearer {api_key}"}, transport=transport, timeout=timeout)
        self.model = model

    def phrase(self, draft: str, language: str) -> str:
        try:
            r = self.client.post(
                "/chat/completions",
                json={
                    "model": self.model,
                    "temperature": 0.2,
                    "messages": [{"role": "system", "content": SYSTEM.format(lang=language)}, {"role": "user", "content": draft}],
                },
            )
            r.raise_for_status()
            text = str(r.json()["choices"][0]["message"]["content"]).strip()
        except (httpx.HTTPError, KeyError, IndexError, ValueError):
            return draft
        if sorted(_NUM.findall(text)) != sorted(_NUM.findall(draft)) or not text:
            return draft
        return text
