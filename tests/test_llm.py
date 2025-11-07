from __future__ import annotations

import os
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from pr_agent import llm


class _FakeGeminiModel:
    def __init__(self, response_text: str = "gemini output"):
        self.response_text = response_text
        self.calls: list[tuple[str, dict[str, float]]] = []

    def generate_content(self, prompt: str, generation_config: dict[str, float] | None = None):
        self.calls.append((prompt, generation_config or {}))
        return SimpleNamespace(text=self.response_text)


class LLMGeminiTests(IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        llm._gemini_model.cache_clear()

    async def asyncTearDown(self) -> None:
        llm._gemini_model.cache_clear()

    async def test_chat_uses_gemini_when_model_prefix_matches(self) -> None:
        fake_model = _FakeGeminiModel()

        fake_genai = SimpleNamespace(
            GenerativeModel=lambda name: fake_model,
            configure=lambda api_key: None,
        )

        with patch.object(llm, "genai", fake_genai), patch.dict(
            os.environ,
            {"GEMINI_API_KEY": "test-key"},
            clear=True,
        ):
            response = await llm.chat(
                user="Hello",
                system="You are helpful",
                model="gemini-1.5-flash",
                temperature=0.42,
            )

        self.assertEqual(response, "gemini output")
        self.assertEqual(
            fake_model.calls,
            [("You are helpful\n\nHello", {"temperature": 0.42})],
        )

