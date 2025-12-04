from __future__ import annotations

from typing import Iterable, Sequence

from ..git_providers import DiffFile, GitProvider, ProviderError, PullRequest

COMMENT_HEADER = "### PR Diff Selection"


async def run(
    pr: PullRequest,
    provider: GitProvider,
    *,
    filters: Sequence[str] | None = None,
    publish: bool = True,
) -> dict[str, object]:
    files = _select_files(pr.files, filters or ())
    comment = _format_comment(files)

    if publish:
        await provider.publish_comment(comment)

    return {"comment": comment, "file_count": len(files)}


def _select_files(files: Iterable[DiffFile], filters: Sequence[str]) -> list[DiffFile]:
    needles = tuple(token.lower() for token in filters if token.strip())
    selected: list[DiffFile] = []

    for diff_file in files:
        if not diff_file.patch:
            continue
        if needles and not any(needle in diff_file.path.lower() for needle in needles):
            continue
        selected.append(diff_file)

    return selected


def _format_comment(files: Sequence[DiffFile]) -> str:
    if not files:
        raise ProviderError("No matching files with diff content found.")

    sections = [COMMENT_HEADER]
    for diff_file in files:
        patch = diff_file.patch.rstrip()
        if not patch:
            continue
        sections.append(f"#### `{diff_file.path}`\n\n```diff\n{patch}\n```")

    if len(sections) == 1:
        raise ProviderError("Diff content is empty for the selected files.")

    return "\n\n".join(sections)




