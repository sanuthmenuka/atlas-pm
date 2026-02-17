import tempfile
import unittest
from pathlib import Path

from atlaspm.app import build_orchestrator
from atlaspm.errors import ConfirmRequiredError


class TestConfirmGating(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.config_path = Path(self.tmp.name) / "config.yaml"
        self.config_path.write_text(
            """
rules:
  pr_stalled_days: 3
  jira_at_risk_days: 4
  k8s:
    restarts_threshold: 3
    crashloop_threshold: 1
    rollout_timeout_minutes: 10
projects:
  PROJ:
    github_repos: [org/repo]
    slack_channels: [C1]
services:
  api:
    project_key: PROJ
    environments:
      staging: {namespace: api-staging}
""".strip()
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_triage_requires_confirm_for_writes(self):
        orch = build_orchestrator(str(self.config_path))
        with self.assertRaises(ConfirmRequiredError):
            orch.triage("PROJ", actor="test", confirm=False, post_nudges=True)

    def test_triage_allows_confirmed_write(self):
        orch = build_orchestrator(str(self.config_path))
        report = orch.triage("PROJ", actor="test", confirm=True, post_nudges=True)
        self.assertTrue(report.nudges_posted)


if __name__ == "__main__":
    unittest.main()
