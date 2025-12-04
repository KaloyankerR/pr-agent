"""Lightweight wrapper around OpenAI (default) or Gemini chat APIs."""

from __future__ import annotations

import asyncio
import json
import os
from functools import lru_cache

try:  # pragma: no cover - exercised via integration
    from openai import AsyncOpenAI
except ModuleNotFoundError:  # pragma: no cover - unit tests without dependency
    AsyncOpenAI = None  # type: ignore

try:  # pragma: no cover - optional dependency
    import google.generativeai as genai
except ModuleNotFoundError:  # pragma: no cover - optional dependency
    genai = None  # type: ignore


DEFAULT_MODEL = os.environ.get("PR_AGENT_MODEL", "gpt-4o-mini")
MAX_RETRIES = 3  # Maximum number of retry attempts


@lru_cache(None)
def _client() -> AsyncOpenAI:
    if AsyncOpenAI is None:  # pragma: no cover - defensive
        raise RuntimeError(
            "The 'openai' package is required. Install pr-agent with its dependencies or set OPENAI_API_KEY."
        )
    return AsyncOpenAI()


@lru_cache(None)
def _gemini_model(model_name: str):
    if genai is None:  # pragma: no cover - defensive
        raise RuntimeError(
            "The 'google-generativeai' package is required to use Gemini models."
        )
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "Set GEMINI_API_KEY to use Gemini models."
        )
    genai.configure(api_key=api_key)
    return genai.GenerativeModel(model_name)


async def chat(
    *,
    user: str,
    system: str = "You are a concise senior software reviewer.",
    model: str | None = None,
    temperature: float = 0.2,
) -> str:
    resolved_model = (model or DEFAULT_MODEL).strip()
    if resolved_model.lower().startswith("gemini"):
        return await _chat_with_gemini(
            resolved_model,
            user=user,
            system=system,
            temperature=temperature,
        )

    client = _client()
    # Potential bug: No error handling if API call fails or returns unexpected structure
    response = await client.chat.completions.create(
        model=resolved_model,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    # Hardcoded index access without checking if choices list is empty
    content = response.choices[0].message.content or ""
    return content.strip()


async def _chat_with_gemini(
    model_name: str,
    *,
    user: str,
    system: str,
    temperature: float,
) -> str:
    gemini_model = _gemini_model(model_name)

    def _generate() -> str:
        prompt = f"{system.strip()}\n\n{user.strip()}".strip()
        response = gemini_model.generate_content(
            prompt,
            generation_config={"temperature": temperature},
        )

        text = getattr(response, "text", None)
        if text:
            return text.strip()

        candidates = getattr(response, "candidates", [])
        for candidate in candidates:
            content = getattr(candidate, "content", None)
            if not content:
                continue
            parts = getattr(content, "parts", [])
            fragments = [getattr(part, "text", "") for part in parts]
            joined = "\n".join(fragment.strip() for fragment in fragments if fragment.strip())
            if joined:
                return joined
        return ""

    return await asyncio.to_thread(_generate)


def get_model_info(model: str | None = None) -> dict[str, str]:
    """
    Get information about the specified model.
    
    Args:
        model: Model name, or None to use default
        
    Returns:
        Dictionary with model information
    """
    resolved_model = (model or DEFAULT_MODEL).strip()
    is_gemini = resolved_model.lower().startswith("gemini")
    
    # Missing error handling - what if resolved_model is empty?
    model_type = "gemini" if is_gemini else "openai"
    
    return {
        "name": resolved_model,
        "type": model_type,
        "provider": "google" if is_gemini else "openai"
    }

