from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Iterable
from urllib.parse import quote_plus, urlparse

import requests

from .base import DiffFile, PullRequest, ProviderError


_API_URL = os.environ.get("GITLAB_API_URL", "https://gitlab.com/api/v4").rstrip("/")


@dataclass(slots=True)
class _ParsedMRUrl:
    project: str
    iid: int


def _parse_mr_url(pr_url: str) -> _ParsedMRUrl:
    parsed = urlparse(pr_url)
    parts = parsed.path.strip("/").split("/")
    if "-/merge_requests" not in pr_url:
        raise ProviderError(f"Unsupported GitLab merge request URL: {pr_url}")
    try:
        mr_index = parts.index("merge_requests")
    except ValueError as exc:
        raise ProviderError(f"Unsupported GitLab merge request URL: {pr_url}") from exc

    project_path = "/".join(parts[: mr_index - 1])
    try:
        iid = int(parts[mr_index + 1])
    except (IndexError, ValueError) as exc:
        raise ProviderError(f"Invalid merge request URL: {pr_url}") from exc

    return _ParsedMRUrl(project=project_path, iid=iid)


class GitlabProvider:
    """Minimal GitLab REST API wrapper."""

    def __init__(self, pr_url: str):
        self.pr_url = pr_url
        self._parsed = _parse_mr_url(pr_url)
        token = os.environ.get("GITLAB_TOKEN")
        if not token:
            raise ProviderError("Set GITLAB_TOKEN to access the GitLab API")
        self._headers = {
            "Private-Token": token,
            "Content-Type": "application/json",
            "User-Agent": "pr-agent-minimal",
        }

    def _request(self, method: str, path: str, **kwargs) -> requests.Response:
        url = f"{_API_URL}{path}"
        headers = {**self._headers, **kwargs.pop("headers", {})}
        resp = requests.request(method, url, headers=headers, timeout=30, **kwargs)
        if resp.status_code >= 400:
            raise ProviderError(f"GitLab API error {resp.status_code}: {resp.text}")
        return resp

    async def fetch(self) -> PullRequest:
        project = quote_plus(self._parsed.project)
        details = self._request(
            "GET",
            f"/projects/{project}/merge_requests/{self._parsed.iid}",
        ).json()

        changes = self._request(
            "GET",
            f"/projects/{project}/merge_requests/{self._parsed.iid}/changes",
        ).json().get("changes", [])

        diff_text = "\n".join(change.get("diff", "") for change in changes)
        files: Iterable[DiffFile] = tuple(
            DiffFile(
                path=change.get("new_path", change.get("old_path", "")),
                patch=change.get("diff", ""),
                additions=change.get("additions", 0),
                deletions=change.get("deletions", 0),
            )
            for change in changes
        )

        return PullRequest(
            url=self.pr_url,
            title=details.get("title", ""),
            description=details.get("description", ""),
            head_branch=details.get("source_branch", ""),
            base_branch=details.get("target_branch", ""),
            diff=diff_text,
            files=files,
        )

    async def publish_comment(self, body: str) -> None:
        project = quote_plus(self._parsed.project)
        self._request(
            "POST",
            f"/projects/{project}/merge_requests/{self._parsed.iid}/notes",
            json={"body": body},
        )

    async def update_description(self, title: str, body: str) -> None:
        project = quote_plus(self._parsed.project)
        self._request(
            "PUT",
            f"/projects/{project}/merge_requests/{self._parsed.iid}",
            json={"title": title, "description": body},
        )


def can_handle(pr_url: str) -> bool:
    return "gitlab" in pr_url


