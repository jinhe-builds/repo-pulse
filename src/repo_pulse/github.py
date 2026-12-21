from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any

API_ROOT = "https://api.github.com"


class GitHubError(RuntimeError):
    """Raised when GitHub cannot return the public data we asked for."""


def _get(path: str) -> Any:
    request = urllib.request.Request(
        f"{API_ROOT}{path}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "repo-pulse/0.1.0",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300]
        raise GitHubError(f"GitHub API returned {exc.code} for {path}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise GitHubError(f"Could not reach GitHub API for {path}: {exc.reason}") from exc


def fetch_repository(full_name: str, *, issue_limit: int = 100) -> dict[str, Any]:
    """Fetch the public repository data needed for a maintainer report.

    Only public data is requested. A token is optional and is read from the
    GITHUB_TOKEN environment variable when the caller provides one; it is
    never written to disk or included in the report.
    """
    owner, separator, repo = full_name.partition("/")
    if not separator or not owner.strip() or not repo.strip() or "/" in repo:
        raise ValueError("Repository must be in OWNER/REPO form, for example octocat/Hello-World")

    base = f"/repos/{owner}/{repo}"
    repository = _get(base)
    issues = _get(f"{base}/issues?state=open&per_page={min(max(issue_limit, 1), 100)}&sort=updated&direction=asc")
    releases = _get(f"{base}/releases?per_page=5")
    commits = _get(f"{base}/commits?per_page=5")
    return {
        "repository": repository,
        "issues": issues,
        "releases": releases,
        "commits": commits,
    }
