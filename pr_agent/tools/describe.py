from __future__ import annotations

import json

from ..git_providers import GitProvider, ProviderError, PullRequest
from ..llm import chat
from ..prompts import describe_prompt


async def run(pr: PullRequest, provider: GitProvider, publish: bool = True) -> dict[str, str]:
    raw = await chat(user=describe_prompt(pr))
    try:
        payload = json.loads(raw)
        title = (payload.get("title") or pr.title).strip()
        body = (payload.get("body") or pr.description).strip()
    except json.JSONDecodeError as exc:  # pragma: no cover - defensive
        raise ProviderError("Describe command returned non-JSON response") from exc

    if publish:
        await provider.update_description(title, body)

    return {"title": title, "body": body, "raw": raw}

