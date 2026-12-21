from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .github import GitHubError, fetch_repository
from .report import analyze, render_markdown


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="repo-pulse",
        description="Generate a transparent maintainer triage report for a public GitHub repository.",
    )
    parser.add_argument("repository", nargs="?", help="Public repository in OWNER/REPO form")
    parser.add_argument("--from-json", type=Path, help="Read a saved GitHub API payload instead of calling GitHub")
    parser.add_argument("--stale-days", type=int, default=30, help="Days without an update before an item is stale (default: 30)")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--output", type=Path, help="Write the report to this file instead of stdout")
    parser.add_argument("--version", action="version", version=f"repo-pulse {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.stale_days < 1:
        print("error: --stale-days must be at least 1", file=sys.stderr)
        return 2
    if not args.repository and not args.from_json:
        print("error: provide OWNER/REPO or --from-json PATH", file=sys.stderr)
        return 2

    try:
        if args.from_json:
            data = json.loads(args.from_json.read_text(encoding="utf-8"))
        else:
            data = fetch_repository(args.repository)
    except (OSError, ValueError, json.JSONDecodeError, GitHubError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    report = analyze(data, stale_days=args.stale_days)
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n" if args.format == "json" else render_markdown(report)
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
