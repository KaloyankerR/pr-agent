from __future__ import annotations

import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from pr_agent.agent import pr_agent as agent_module
from pr_agent.agent.pr_agent import COMMANDS, PRAgent, _normalize_request
from pr_agent.git_providers.base import DiffFile, PullRequest


class StubProvider:
    def __init__(self):
        self.comments: list[str] = []
        self.updated: tuple[str, str] | None = None

    async def fetch(self) -> PullRequest:
        return PullRequest(
            url="https://github.com/org/repo/pull/1",
            title="Original title",
            description="Original body",
            head_branch="feature",
            base_branch="main",
            diff="diff contents",
            files=(DiffFile(path="file.py", patch="+1", additions=1, deletions=0),),
        )

    async def publish_comment(self, body: str) -> None:
        self.comments.append(body)

    async def update_description(self, title: str, body: str) -> None:
        self.updated = (title, body)


class AgentTests(unittest.TestCase):
    def test_normalize_request(self) -> None:
        self.assertEqual(_normalize_request("review"), ["review"])
        self.assertEqual(_normalize_request(["/Describe", "extra"]), ["describe", "extra"])

    def test_available_commands(self) -> None:
        self.assertEqual(set(COMMANDS), {"review", "describe", "improve", "ask"})

    def test_review_command_dispatch(self) -> None:
        provider = StubProvider()
        agent = PRAgent()

        with (
            patch.object(agent_module, "get_provider", return_value=provider),
            patch("pr_agent.tools.review.chat", AsyncMock(return_value="review output")),
        ):
            asyncio.run(agent.handle_request("https://github.com/org/repo/pull/1", ["review"]))

        self.assertEqual(provider.comments, ["review output"])

    def test_describe_updates_description(self) -> None:
        provider = StubProvider()
        agent = PRAgent()

        with (
            patch.object(agent_module, "get_provider", return_value=provider),
            patch(
                "pr_agent.tools.describe.chat",
                AsyncMock(return_value='{"title": "New", "body": "Summary"}'),
            ),
        ):
            asyncio.run(agent.handle_request("https://github.com/org/repo/pull/1", ["describe"]))

        self.assertEqual(provider.updated, ("New", "Summary"))

    def test_improve_command_dispatch(self) -> None:
        provider = StubProvider()
        agent = PRAgent()

        with (
            patch.object(agent_module, "get_provider", return_value=provider),
            patch("pr_agent.tools.improve.chat", AsyncMock(return_value="improve output")),
        ):
            asyncio.run(agent.handle_request("https://github.com/org/repo/pull/1", ["improve"]))

        self.assertEqual(provider.comments, ["improve output"])

    def test_ask_command_dispatch(self) -> None:
        provider = StubProvider()
        agent = PRAgent()

        with (
            patch.object(agent_module, "get_provider", return_value=provider),
            patch("pr_agent.tools.ask.chat", AsyncMock(return_value="answer")) as mock_chat,
        ):
            asyncio.run(
                agent.handle_request(
                    "https://github.com/org/repo/pull/1",
                    ["ask", "Is", "this", "safe?"],
                )
            )

        self.assertEqual(provider.comments, ["answer"])
        mock_chat.assert_awaited()


if __name__ == "__main__":  # pragma: no cover
    unittest.main()

