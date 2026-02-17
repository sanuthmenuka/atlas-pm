import tempfile
import unittest
from pathlib import Path

from atlaspm.rules_engine import RulesEngine


class TestRulesEngine(unittest.TestCase):
    def test_thresholds(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "config.yaml"
            p.write_text(
                """
rules:
  pr_stalled_days: 2
  jira_at_risk_days: 5
  k8s:
    restarts_threshold: 4
    crashloop_threshold: 2
    rollout_timeout_minutes: 15
""".strip()
            )
            rules = RulesEngine.from_yaml(p)

        self.assertTrue(rules.is_pr_stalled(2))
        self.assertFalse(rules.is_pr_stalled(1))
        self.assertTrue(rules.is_jira_at_risk(6))
        self.assertFalse(rules.is_jira_at_risk(2))
        self.assertTrue(rules.is_k8s_unhealthy(0, 2, 0))
        self.assertFalse(rules.is_k8s_unhealthy(1, 0, 2))


if __name__ == "__main__":
    unittest.main()
