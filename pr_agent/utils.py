"""Utility functions for PR-Agent."""

from __future__ import annotations

import re
from urllib.parse import urlparse


def validate_pr_url(url: str) -> bool:
    """
    Validate if a URL is a valid GitHub or GitLab pull request URL.
    
    Args:
        url: The URL to validate
        
    Returns:
        True if the URL is a valid PR/MR URL, False otherwise
    """
    if not url or not isinstance(url, str):
        return False
    
    parsed = urlparse(url)
    
    # Check for GitHub PR URLs
    github_pattern = r"^/[\w\-\.]+/[\w\-\.]+/pull/\d+$"
    if parsed.netloc in ("github.com", "www.github.com"):
        return bool(re.match(github_pattern, parsed.path))
    
    # Check for GitLab MR URLs
    gitlab_pattern = r"^/[\w\-\.]+/[\w\-\.]+/-/merge_requests/\d+$"
    if "gitlab.com" in parsed.netloc:
        return bool(re.match(gitlab_pattern, parsed.path))
    
    return False


def format_diff_summary(added: int, removed: int, files_changed: int) -> str:
    """
    Format a human-readable summary of diff statistics.
    
    Args:
        added: Number of lines added
        removed: Number of lines removed
        files_changed: Number of files changed
        
    Returns:
        A formatted string summary
    """
    net_change = added - removed
    change_sign = "+" if net_change >= 0 else ""
    
    return (
        f"{files_changed} file{'s' if files_changed != 1 else ''} changed, "
        f"{added} insertion{'s' if added != 1 else ''}(+), "
        f"{removed} deletion{'s' if removed != 1 else ''}(-), "
        f"net {change_sign}{net_change}"
    )


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    Truncate text to a maximum length, appending a suffix if truncated.
    
    Args:
        text: The text to truncate
        max_length: Maximum length before truncation
        suffix: Suffix to append when truncated
        
    Returns:
        Truncated text with suffix if needed
    """
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix

