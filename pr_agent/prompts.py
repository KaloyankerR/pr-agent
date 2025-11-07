"""Prompt helpers for minimal PR-Agent."""

from __future__ import annotations

from textwrap import dedent

from .git_providers import PullRequest

_DIFF_LIMIT = 20_000  # characters


def _short_diff(diff: str) -> str:
    if len(diff) <= _DIFF_LIMIT:
        return diff
    return diff[:_DIFF_LIMIT] + "\n[diff truncated]"


def review_prompt(pr: PullRequest) -> str:
    return dedent(
        f"""
        Repository PR title: {pr.title}
        Source branch: {pr.head_branch}
        Target branch: {pr.base_branch}

        Provide a concise code review of the diff below. Focus on correctness, readability, and risky changes.
        Use bullet points. Keep suggestions actionable.

        Diff:
        {_short_diff(pr.diff)}
        """
    ).strip()


def describe_prompt(pr: PullRequest) -> str:
    return dedent(
        f"""
        The following diff belongs to a pull request titled "{pr.title}".
        Craft a short PR title (max 90 chars) and a markdown summary.
        Return JSON with two keys exactly:
        {{
          "title": "string",
          "body": "markdown"
        }}

        The markdown summary should contain:
        - Overview paragraph (<=2 sentences)
        - Bullet list of key changes (<=5 items)
        - "Tests: ..." line (state "Tests: not specified" if unknown)

        Diff:
        {_short_diff(pr.diff)}
        """
    ).strip()


def improve_prompt(pr: PullRequest) -> str:
    return dedent(
        f"""
        Review the diff below and propose concrete code improvements.
        Return markdown with:
        - Summary paragraph.
        - Bullet list of refactoring or bug fixes.
        - Code block examples only when necessary.

        Diff:
        {_short_diff(pr.diff)}
        """
    ).strip()


def ask_prompt(question: str, pr: PullRequest) -> str:
    return dedent(
        f"""
        Question: {question.strip() or 'Explain this change.'}
        Use the pull request context to answer succinctly.

        Diff:
        {_short_diff(pr.diff)}
        """
    ).strip()

