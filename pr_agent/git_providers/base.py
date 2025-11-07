from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Protocol


@dataclass(slots=True)
class DiffFile:
    path: str
    patch: str
    additions: int
    deletions: int


@dataclass(slots=True)
class PullRequest:
    url: str
    title: str
    description: str
    head_branch: str
    base_branch: str
    diff: str
    files: Iterable[DiffFile]


class GitProvider(Protocol):
    pr_url: str

    async def fetch(self) -> PullRequest:  # pragma: no cover - interface
        ...

    async def publish_comment(self, body: str) -> None:  # pragma: no cover - interface
        ...

    async def update_description(self, title: str, body: str) -> None:  # pragma: no cover - interface
        ...


class ProviderError(RuntimeError):
    """Raised when communication with the git provider fails."""


