"""LLM client · 大模型只做翻译，绝不参与算数.

Talks to any OpenAI-compatible endpoint: the LLaMA-Factory api server
(`llamafactory-cli api ...`), a vLLM deployment of the finetuned Qwen
adapter, or a hosted model during development.

The client's contract is translation only: natural language in, structured
JSON out. Every numeric result in the system comes from the deterministic
engine, never from here.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

import httpx

SYSTEM_CONTRACT = (
    "You are the semantic translation layer of the ÉTÈ decision-intelligence "
    "gateway. You translate legal clauses, standards and user intent into "
    "structured JSON. You never perform arithmetic, geometry, distance or "
    "probability computation; those belong to the deterministic engine. "
    "Respond with a single JSON object and nothing else."
)


class LLMClient:
    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        api_key: str | None = None,
        timeout_s: float = 120.0,
    ):
        self.base_url = (base_url or os.environ.get("ETE_LLM_BASE_URL", "http://localhost:8000/v1")).rstrip("/")
        self.model = model or os.environ.get("ETE_LLM_MODEL", "ete-legal-to-logic")
        self.api_key = api_key or os.environ.get("ETE_LLM_API_KEY", "none")
        self.timeout_s = timeout_s

    def translate(self, task_prompt: str, user_content: str) -> dict[str, Any]:
        """One translation call. Returns parsed JSON; raises on malformed output."""
        resp = httpx.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={
                "model": self.model,
                "temperature": 0.1,
                "messages": [
                    {"role": "system", "content": SYSTEM_CONTRACT},
                    {"role": "user", "content": f"{task_prompt}\n\n---\n\n{user_content}"},
                ],
            },
            timeout=self.timeout_s,
        )
        resp.raise_for_status()
        text = resp.json()["choices"][0]["message"]["content"]
        return _parse_json(text)


def _parse_json(text: str) -> dict[str, Any]:
    """Tolerate fenced output; require a single JSON object."""
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    raw = fenced.group(1) if fenced else text.strip()
    return json.loads(raw)
