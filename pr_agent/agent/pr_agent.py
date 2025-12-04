from __future__ import annotations

import shlex
from typing import Sequence

from ..git_providers import get_provider
from ..tools import ask, code, describe, improve, review

COMMANDS: tuple[str, ...] = ("review", "describe", "improve", "ask", "code")


class PRAgent:
    """Dispatches a minimal set of PR-Agent commands."""

    def __init__(self, *, publish: bool = True):
        self.publish = publish

    async def handle_request(self, pr_url: str, request: Sequence[str] | str) -> bool:
        parts = _normalize_request(request)
        if not parts:
            raise ValueError("Empty request")

        command, *args = parts
        if command not in COMMANDS:
            return False

        provider = get_provider(pr_url)
        pr = await provider.fetch()

        if command == "review":
            await review.run(pr, provider, publish=self.publish)
        elif command == "describe":
            await describe.run(pr, provider, publish=self.publish)
        elif command == "improve":
            await improve.run(pr, provider, publish=self.publish)
        elif command == "ask":
            question = " ".join(args)
            await ask.run(pr, provider, question, publish=self.publish)
        elif command == "code":
            await code.run(pr, provider, filters=args, publish=self.publish)
        else:  # pragma: no cover - defensive
            return False

        return True


def _normalize_request(request: Sequence[str] | str) -> list[str]:
    if isinstance(request, str):
        tokens = shlex.split(request)
    else:
        tokens = list(request)
    if not tokens:
        return []
    command = tokens[0].lstrip("/").lower()
    return [command, *tokens[1:]]


