import json
import unittest
from datetime import datetime, timezone
from pathlib import Path

from repo_pulse.report import analyze, render_markdown

FIXTURE = Path(__file__).parent / "fixtures" / "sample.json"
NOW = datetime(2026, 12, 21, tzinfo=timezone.utc)


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(FIXTURE.read_text(encoding="utf-8"))
        self.report = analyze(self.data, stale_days=30, now=NOW)

    def test_counts_issues_and_pull_requests_separately(self):
        self.assertEqual(self.report["sample"]["open_issues_sampled"], 2)
        self.assertEqual(self.report["sample"]["open_pull_requests_sampled"], 1)

    def test_detects_stale_and_unlabeled_items(self):
        self.assertEqual(self.report["sample"]["stale_issues"], 1)
        self.assertEqual(self.report["sample"]["stale_pull_requests"], 1)
        self.assertEqual(self.report["sample"]["unlabeled_items"], 1)
        self.assertEqual(self.report["sample"]["items_without_comments"], 1)

    def test_score_is_explained_and_bounded(self):
        self.assertGreaterEqual(self.report["health_score"], 0)
        self.assertLessEqual(self.report["health_score"], 100)
        self.assertTrue(self.report["score_reasons"])

    def test_markdown_contains_actions(self):
        markdown = render_markdown(self.report)
        self.assertIn("# Repo Pulse: example/sample-project", markdown)
        self.assertIn("Suggested next actions", markdown)
        self.assertIn("Old bug report waiting for triage", markdown)


if __name__ == "__main__":
    unittest.main()
