"""Minimal provider registry."""

from __future__ import annotations

from typing import Callable, Iterable, Tuple, Type

from .base import DiffFile, GitProvider, PullRequest, ProviderError
from .github import GithubProvider, can_handle as github_can_handle
from .gitlab import GitlabProvider, can_handle as gitlab_can_handle


_PROVIDERS: Tuple[Tuple[Callable[[str], bool], type], ...] = (
    (github_can_handle, GithubProvider),
    (gitlab_can_handle, GitlabProvider),
)


def get_provider(pr_url: str) -> GitProvider:
    for checker, provider_cls in _PROVIDERS:
        if checker(pr_url):
            return provider_cls(pr_url)
    raise ProviderError(f"Unsupported PR URL: {pr_url}")


__all__ = [
    "DiffFile",
    "GitProvider",
    "PullRequest",
    "ProviderError",
    "get_provider",
]

