from __future__ import annotations

from ..git_providers import GitProvider, PullRequest
from ..llm import chat
from ..prompts import review_prompt


async def run(pr: PullRequest, provider: GitProvider, publish: bool = True) -> str:
    response = await chat(user=review_prompt(pr))
    cleaned = _remove_review_effort(response)
    if publish:
        await provider.publish_comment(cleaned)
    return cleaned


def _remove_review_effort(text: str) -> str:
    """Strip legacy 'Review effort' labels sometimes produced by upstream configs."""
    lines = [
        line for line in text.splitlines()
        if "review effort" not in line.lower()
    ]
    # Collapse leading/trailing whitespace introduced by removal.
    return "\n".join(lines).strip()

