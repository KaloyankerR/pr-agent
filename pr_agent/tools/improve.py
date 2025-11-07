from __future__ import annotations

from ..git_providers import GitProvider, PullRequest
from ..llm import chat
from ..prompts import improve_prompt


async def run(pr: PullRequest, provider: GitProvider, publish: bool = True) -> str:
    response = await chat(user=improve_prompt(pr))
    if publish:
        await provider.publish_comment(response)
    return response

