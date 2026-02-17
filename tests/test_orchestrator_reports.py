import tempfile
import unittest
from pathlib import Path

from atlaspm.app import build_orchestrator


CONFIG = """
rules:
  pr_stalled_days: 3
  jira_at_risk_days: 4
  k8s:
    restarts_threshold: 3
    crashloop_threshold: 1
    rollout_timeout_minutes: 10
projects:
  PROJ:
    jira_project_key: PROJ
    github_repos: [org/repo]
    notion_pages: [page1]
    slack_channels: [C1]
    gcal_calendars: [cal1]
services:
  api:
    project_key: PROJ
    environments:
      staging:
        namespace: api-staging
""".strip()


class TestOrchestratorReports(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.config_path = Path(self.tmp.name) / "config.yaml"
        self.config_path.write_text(CONFIG)

    def tearDown(self):
        self.tmp.cleanup()

    def test_pulse_contains_expected_sections(self):
        orch = build_orchestrator(str(self.config_path))
        report = orch.pulse("PROJ", actor="test")
        md = report.to_markdown()
        self.assertIn("What changed since yesterday", md)
        self.assertIn("Top 3 risks", md)

    def test_release_check_returns_decision(self):
        orch = build_orchestrator(str(self.config_path))
        report = orch.release_check("api", "staging", actor="test")
        self.assertIn(report.decision, ("GO", "NO-GO"))
        self.assertGreaterEqual(len(report.evidence), 3)


if __name__ == "__main__":
    unittest.main()
