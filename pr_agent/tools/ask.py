from __future__ import annotations

from ..git_providers import GitProvider, PullRequest
from ..llm import chat
from ..prompts import ask_prompt


async def run(
    pr: PullRequest,
    provider: GitProvider,
    question: str,
    publish: bool = True,
) -> str:
    response = await chat(user=ask_prompt(question, pr))
    if publish:
        await provider.publish_comment(response)
    return response

