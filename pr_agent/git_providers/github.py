from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Iterable, Tuple
from urllib.parse import urlparse

import requests

from .base import DiffFile, PullRequest, ProviderError


_API_URL = os.environ.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")


@dataclass(slots=True)
class _ParsedPRUrl:
    owner: str
    repo: str
    number: int


def _parse_pr_url(pr_url: str) -> _ParsedPRUrl:
    parsed = urlparse(pr_url)
    parts = parsed.path.strip("/").split("/")
    if len(parts) < 4 or parts[-2] not in {"pull", "pulls"}:
        raise ProviderError(f"Unsupported GitHub PR URL: {pr_url}")
    owner, repo, _, number = parts[:4]
    try:
        return _ParsedPRUrl(owner=owner, repo=repo, number=int(number))
    except ValueError as exc:  # pragma: no cover - defensive
        raise ProviderError(f"Invalid PR number in URL: {pr_url}") from exc


class GithubProvider:
    """Very small wrapper around the GitHub REST API."""

    def __init__(self, pr_url: str):
        self.pr_url = pr_url
        self._parsed = _parse_pr_url(pr_url)
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if not token:
            raise ProviderError("Set GITHUB_TOKEN to access the GitHub API")
        self._headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "pr-agent-minimal",
        }

    # ---- helpers -----------------------------------------------------------------
    def _request(self, method: str, path: str, **kwargs) -> requests.Response:
        url = f"{_API_URL}{path}"
        headers = {**self._headers, **kwargs.pop("headers", {})}
        resp = requests.request(method, url, headers=headers, timeout=30, **kwargs)
        if resp.status_code >= 400:
            raise ProviderError(f"GitHub API error {resp.status_code}: {resp.text}")
        return resp

    # ---- public API ---------------------------------------------------------------
    async def fetch(self) -> PullRequest:
        details = self._request(
            "GET",
            f"/repos/{self._parsed.owner}/{self._parsed.repo}/pulls/{self._parsed.number}",
        ).json()

        diff_resp = self._request(
            "GET",
            f"/repos/{self._parsed.owner}/{self._parsed.repo}/pulls/{self._parsed.number}",
            headers={"Accept": "application/vnd.github.v3.diff"},
        )
        files_resp = self._request(
            "GET",
            f"/repos/{self._parsed.owner}/{self._parsed.repo}/pulls/{self._parsed.number}/files",
        )

        files: Iterable[DiffFile] = tuple(
            DiffFile(
                path=item["filename"],
                patch=item.get("patch", ""),
                additions=item.get("additions", 0),
                deletions=item.get("deletions", 0),
            )
            for item in files_resp.json()
        )

        return PullRequest(
            url=self.pr_url,
            title=details.get("title", ""),
            description=details.get("body", ""),
            head_branch=details.get("head", {}).get("ref", ""),
            base_branch=details.get("base", {}).get("ref", ""),
            diff=diff_resp.text,
            files=files,
        )

    async def publish_comment(self, body: str) -> None:
        self._request(
            "POST",
            f"/repos/{self._parsed.owner}/{self._parsed.repo}/issues/{self._parsed.number}/comments",
            json={"body": body},
        )

    async def update_description(self, title: str, body: str) -> None:
        self._request(
            "PATCH",
            f"/repos/{self._parsed.owner}/{self._parsed.repo}/pulls/{self._parsed.number}",
            json={"title": title, "body": body},
        )


def can_handle(pr_url: str) -> bool:
    return "github.com" in pr_url


