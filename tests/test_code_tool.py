from __future__ import annotations

from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, patch

from pr_agent.agent.pr_agent import PRAgent
from pr_agent.git_providers import DiffFile, ProviderError, PullRequest
from pr_agent.tools import code


class _RecorderProvider:
    def __init__(self) -> None:
        self.comments: list[str] = []

    async def publish_comment(self, body: str) -> None:
        self.comments.append(body)


def _make_pr(files: list[DiffFile]) -> PullRequest:
    return PullRequest(
        url="https://github.com/octocat/Hello-World/pull/42",
        title="Add feature",
        description="A test pull request.",
        head_branch="feature",
        base_branch="main",
        diff="",
        files=tuple(files),
    )


class CodeToolTests(IsolatedAsyncioTestCase):
    async def test_run_posts_full_diff_when_no_filters(self) -> None:
        provider = _RecorderProvider()
        pr = _make_pr(
            [
                DiffFile(path="src/foo.py", patch="@@\n+print('foo')", additions=1, deletions=0),
                DiffFile(path="src/bar.py", patch="@@\n+print('bar')", additions=1, deletions=0),
            ]
        )

        result = await code.run(pr, provider, filters=(), publish=True)

        self.assertEqual(result["file_count"], 2)
        self.assertEqual(len(provider.comments), 1)
        comment = provider.comments[0]
        self.assertIn(code.COMMENT_HEADER, comment)
        self.assertIn("```diff", comment)
        self.assertIn("src/foo.py", comment)
        self.assertIn("src/bar.py", comment)

    async def test_run_filters_files_by_path_token(self) -> None:
        provider = _RecorderProvider()
        pr = _make_pr(
            [
                DiffFile(path="src/foo.py", patch="@@\n+print('foo')", additions=1, deletions=0),
                DiffFile(path="tests/test_bar.py", patch="@@\n+print('bar')", additions=1, deletions=0),
            ]
        )

        result = await code.run(pr, provider, filters=("tests",), publish=False)

        self.assertEqual(result["file_count"], 1)
        self.assertEqual(provider.comments, [])
        self.assertIn("tests/test_bar.py", result["comment"])
        self.assertNotIn("src/foo.py", result["comment"])

    async def test_run_raises_when_no_matching_files(self) -> None:
        provider = _RecorderProvider()
        pr = _make_pr(
            [DiffFile(path="src/foo.py", patch="@@\n+print('foo')", additions=1, deletions=0)]
        )

        with self.assertRaises(ProviderError):
            await code.run(pr, provider, filters=("docs",), publish=False)


class PRAgentCodeCommandTests(IsolatedAsyncioTestCase):
    async def test_agent_dispatches_code_command(self) -> None:
        agent = PRAgent()
        fake_provider = SimpleNamespace(fetch=AsyncMock(return_value="pr"))

        with patch("pr_agent.agent.pr_agent.get_provider", return_value=fake_provider), patch(
            "pr_agent.agent.pr_agent.code.run", new_callable=AsyncMock
        ) as mock_run:
            result = await agent.handle_request(
                "https://github.com/octocat/Hello-World/pull/42",
                "code src/foo.py tests/test_bar.py",
            )

        self.assertTrue(result)
        fake_provider.fetch.assert_awaited_once()
        mock_run.assert_awaited_once_with(
            "pr", fake_provider, filters=["src/foo.py", "tests/test_bar.py"], publish=True
        )




