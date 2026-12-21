from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from typing import Any


def parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def age_days(value: str | None, *, now: datetime) -> int | None:
    parsed = parse_time(value)
    if parsed is None:
        return None
    return max(0, (now - parsed).days)


def analyze(data: dict[str, Any], *, stale_days: int = 30, now: datetime | None = None) -> dict[str, Any]:
    """Turn raw GitHub API payloads into a transparent maintainer summary.

    The score is intentionally simple and documented in the README. It is a
    triage aid, not a judgement of a project's worth.
    """
    now = now or datetime.now(timezone.utc)
    repo = data.get("repository") or {}
    items = data.get("issues") or []
    releases = data.get("releases") or []
    commits = data.get("commits") or []

    issues = [item for item in items if "pull_request" not in item]
    pull_requests = [item for item in items if "pull_request" in item]

    def is_stale(item: dict[str, Any]) -> bool:
        age = age_days(item.get("updated_at"), now=now)
        return age is not None and age >= stale_days

    stale_issues = [item for item in issues if is_stale(item)]
    stale_prs = [item for item in pull_requests if is_stale(item)]
    unlabeled = [item for item in items if not item.get("labels")]
    uncommented = [item for item in items if int(item.get("comments") or 0) == 0]
    labels = Counter(
        label.get("name", "")
        for item in items
        for label in (item.get("labels") or [])
        if label.get("name")
    )

    pushed_age = age_days(repo.get("pushed_at"), now=now)
    latest_release = releases[0] if releases else None
    release_age = age_days((latest_release or {}).get("published_at"), now=now)

    score = 100
    reasons: list[str] = []
    if repo.get("archived"):
        score -= 50
        reasons.append("Repository is archived (-50).")
    if not repo.get("license"):
        score -= 15
        reasons.append("No license detected by GitHub (-15).")
    if pushed_age is None or pushed_age > 180:
        score -= 20
        reasons.append("No push in the last 180 days, or push date is unknown (-20).")
    elif pushed_age > 90:
        score -= 10
        reasons.append("No push in the last 90 days (-10).")
    if stale_issues:
        penalty = min(20, len(stale_issues) * 2)
        score -= penalty
        reasons.append(f"{len(stale_issues)} stale open issue(s) (-{penalty}).")
    if stale_prs:
        penalty = min(20, len(stale_prs) * 4)
        score -= penalty
        reasons.append(f"{len(stale_prs)} stale open pull request(s) (-{penalty}).")
    if unlabeled:
        penalty = min(10, len(unlabeled))
        score -= penalty
        reasons.append(f"{len(unlabeled)} open item(s) without labels (-{penalty}).")
    if not latest_release:
        score -= 5
        reasons.append("No GitHub release found (-5).")

    actions: list[str] = []
    if stale_prs:
        actions.append("Review or close the oldest stale pull requests first; contributors are waiting on a decision.")
    if stale_issues:
        actions.append("Triage stale issues: reproduce, label, ask for missing details, or close with a clear reason.")
    if uncommented:
        actions.append("Reply to open items with no comments so reporters know they have been seen.")
    if unlabeled:
        actions.append("Add labels to unlabeled items to make the next triage pass faster.")
    if not repo.get("license"):
        actions.append("Add a license file so users know how they may use the project.")
    if not actions:
        actions.append("No urgent triage action found in the sampled open items. Keep the current cadence.")

    return {
        "generated_at": now.isoformat(),
        "repository": {
            "full_name": repo.get("full_name"),
            "html_url": repo.get("html_url"),
            "description": repo.get("description"),
            "stars": repo.get("stargazers_count", 0),
            "forks": repo.get("forks_count", 0),
            "watchers": repo.get("subscribers_count", repo.get("watchers_count", 0)),
            "open_items_reported_by_github": repo.get("open_issues_count", 0),
            "default_branch": repo.get("default_branch"),
            "license": ((repo.get("license") or {}).get("spdx_id") or (repo.get("license") or {}).get("name")),
            "archived": bool(repo.get("archived")),
            "fork": bool(repo.get("fork")),
            "pushed_at": repo.get("pushed_at"),
            "days_since_push": pushed_age,
            "topics": repo.get("topics") or [],
        },
        "sample": {
            "open_items_sampled": len(items),
            "open_issues_sampled": len(issues),
            "open_pull_requests_sampled": len(pull_requests),
            "stale_threshold_days": stale_days,
            "stale_issues": len(stale_issues),
            "stale_pull_requests": len(stale_prs),
            "unlabeled_items": len(unlabeled),
            "items_without_comments": len(uncommented),
            "top_labels": labels.most_common(10),
        },
        "latest_release": {
            "tag": (latest_release or {}).get("tag_name"),
            "name": (latest_release or {}).get("name"),
            "published_at": (latest_release or {}).get("published_at"),
            "days_since_release": release_age,
            "html_url": (latest_release or {}).get("html_url"),
        } if latest_release else None,
        "recent_commits": [
            {
                "sha": (commit.get("sha") or "")[:7],
                "message": ((commit.get("commit") or {}).get("message") or "").splitlines()[0] if (commit.get("commit") or {}).get("message") else "",
                "date": (((commit.get("commit") or {}).get("author") or {}).get("date")),
                "html_url": commit.get("html_url"),
            }
            for commit in commits[:5]
        ],
        "oldest_open_items": [
            {
                "number": item.get("number"),
                "title": item.get("title"),
                "type": "pull_request" if "pull_request" in item else "issue",
                "updated_at": item.get("updated_at"),
                "days_since_update": age_days(item.get("updated_at"), now=now),
                "comments": item.get("comments", 0),
                "html_url": item.get("html_url"),
            }
            for item in sorted(items, key=lambda x: x.get("updated_at") or "")[:10]
        ],
        "health_score": max(0, min(100, score)),
        "score_reasons": reasons,
        "suggested_actions": actions,
    }


def render_markdown(report: dict[str, Any]) -> str:
    repo = report["repository"]
    sample = report["sample"]
    lines = [
        f"# Repo Pulse: {repo.get('full_name') or 'unknown repository'}",
        "",
        f"Generated: {report['generated_at']}",
        "",
        "## Snapshot",
        "",
        f"- Repository: {repo.get('html_url') or 'unknown'}",
        f"- Description: {repo.get('description') or 'No description provided.'}",
        f"- Stars / forks / watchers: {repo['stars']} / {repo['forks']} / {repo['watchers']}",
        f"- License: {repo.get('license') or 'Not detected'}",
        f"- Default branch: {repo.get('default_branch') or 'unknown'}",
        f"- Days since last push: {repo.get('days_since_push') if repo.get('days_since_push') is not None else 'unknown'}",
        f"- Health score: **{report['health_score']}/100**",
        "",
        "## Triage sample",
        "",
        f"- Open items sampled: {sample['open_items_sampled']} "
        f"({sample['open_issues_sampled']} issues, {sample['open_pull_requests_sampled']} pull requests)",
        f"- Stale threshold: {sample['stale_threshold_days']} days without an update",
        f"- Stale issues: {sample['stale_issues']}",
        f"- Stale pull requests: {sample['stale_pull_requests']}",
        f"- Unlabeled items: {sample['unlabeled_items']}",
        f"- Items without comments: {sample['items_without_comments']}",
        "",
        "## Why the score changed",
        "",
    ]
    lines.extend(f"- {reason}" for reason in report["score_reasons"] or ["No deductions."])
    lines.extend(["", "## Suggested next actions", ""])
    lines.extend(f"{index}. {action}" for index, action in enumerate(report["suggested_actions"], 1))

    release = report.get("latest_release")
    lines.extend(["", "## Latest release", ""])
    if release:
        lines.append(
            f"- {release.get('tag') or release.get('name') or 'Untitled'} "
            f"published {release.get('published_at') or 'unknown date'} "
            f"({release.get('days_since_release')} days ago)"
        )
    else:
        lines.append("- No GitHub release found.")

    lines.extend(["", "## Oldest sampled open items", ""])
    if report["oldest_open_items"]:
        for item in report["oldest_open_items"]:
            lines.append(
                f"- #{item['number']} [{item['type']}] {item['title']} "
                f"(updated {item['days_since_update']} days ago) {item.get('html_url') or ''}".rstrip()
            )
    else:
        lines.append("- No open items in the sample.")

    lines.extend([
        "",
        "---",
        "Generated by Repo Pulse. The score is a transparent triage aid, not a ranking of project worth.",
        "",
    ])
    return "\n".join(lines)
