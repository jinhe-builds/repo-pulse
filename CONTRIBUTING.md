# Contributing

Thanks for helping make Repo Pulse more useful for maintainers.

## Before you start

- Search existing issues before opening a new one.
- For a bug, include the command you ran, the repository form you used
  (`OWNER/REPO` or `--from-json`), and the output or error. Never paste a
  GitHub token.
- For a feature, explain the maintainer decision it helps with. A report
  feature should make triage clearer, not merely add another number.

## Development

Repo Pulse uses only the Python standard library at runtime.

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m repo_pulse --from-json tests/fixtures/sample.json
```

## Pull requests

- Keep changes focused and explain the user-visible effect.
- Add or update tests for behavior changes.
- Update the README when commands, output, or scoring rules change.
- Do not add a runtime dependency without discussing it in an issue first.
- Sample data must stay clearly labelled as sample data.

## Maintainer response goal

The maintainer aims to acknowledge new issues and pull requests within seven
days. That is a goal for a small volunteer project, not a service-level
guarantee.
