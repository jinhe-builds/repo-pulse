# Repo Pulse

Repo Pulse is a small, dependency-free command-line tool that turns public
GitHub repository data into a transparent maintainer triage report.

It answers a practical weekly question:

> What should a maintainer look at first?

The report highlights stale issues, stale pull requests, unlabeled items,
items with no comments, the latest release, recent commits, and a simple
health score whose deductions are printed next to the score.

## Why this exists

Maintainers often know a repository needs attention but still have to click
through several GitHub views to decide where to start. Repo Pulse puts the
oldest sampled open items and the next suggested actions in one Markdown or
JSON report that can be pasted into an issue, a release note, or a weekly
maintainer check-in.

## Quick start

Python 3.10 or newer is required. There are no runtime dependencies.

```bash
git clone https://github.com/jinhe-builds/repo-pulse.git
cd repo-pulse
PYTHONPATH=src python3 -m repo_pulse octocat/Hello-World
```

Write a Markdown report to a file:

```bash
PYTHONPATH=src python3 -m repo_pulse OWNER/REPO \
  --stale-days 30 \
  --output repo-pulse-report.md
```

Get JSON for another tool:

```bash
PYTHONPATH=src python3 -m repo_pulse OWNER/REPO --format json
```

Run it offline from a saved payload:

```bash
PYTHONPATH=src python3 -m repo_pulse \
  --from-json tests/fixtures/sample.json
```

The sample payload is test data for `example/sample-project`; it is not a
real project and its numbers must not be presented as real usage.

## GitHub API access

Repo Pulse reads public repository, issue, pull request, release, and commit
data from the GitHub API. No token is required for public repositories, but
GitHub applies a lower rate limit to unauthenticated requests. If you need a
higher limit, provide your own token through the environment:

```bash
GITHUB_TOKEN=... PYTHONPATH=src python3 -m repo_pulse OWNER/REPO
```

The token is only sent to `api.github.com`. It is never written to disk or
included in a report.

## How the health score works

Every report starts at 100 points. Deductions are deliberately simple and are
listed in the report:

- archived repository: -50
- no license detected by GitHub: -15
- no push for more than 180 days, or unknown push date: -20
- no push for more than 90 days: -10
- each stale issue: -2, up to -20
- each stale pull request: -4, up to -20
- each unlabeled open item: -1, up to -10
- no GitHub release: -5

The score is a triage aid, not a ranking of project worth. A small, finished,
stable project can be healthy even when it changes rarely; maintainers should
read the reasons, not only the number.

## Current limits

- The issue sample is the 100 least recently updated open items returned by
  GitHub. Very large repositories need pagination before the sample can be
  treated as complete.
- “No comments” does not prove that nobody has read an item.
- Repo Pulse does not write to GitHub. It will not label, close, comment on,
  or otherwise modify a repository.

## Roadmap

- Pagination for large repositories
- A comparison mode for two saved reports
- Release-note drafts from merged pull requests
- Optional GitHub Actions summary output

## Development

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.
Security reports should follow [SECURITY.md](SECURITY.md).

## 中文说明

Repo Pulse 是一个无第三方依赖的命令行工具，用公开的 GitHub 仓库数据生成
维护者分诊报告：哪些 issue 和 PR 已经太久没更新、哪些还没打标签、哪些
还没有任何回复、最近一次发布是什么时候，以及维护者下一步最值得先处理
什么。

健康分只是透明的分诊辅助，不是项目价值排名。报告会把每一项扣分原因
写出来，方便维护者判断这个分数是否适用于自己的项目。

## License

MIT. See [LICENSE](LICENSE).
