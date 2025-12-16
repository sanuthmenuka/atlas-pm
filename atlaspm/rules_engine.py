from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Union

try:
    import yaml  # type: ignore
except Exception:  # noqa: BLE001
    yaml = None

from . import simple_yaml


@dataclass
class Rules:
    pr_stalled_days: int
    jira_at_risk_days: int
    k8s_restarts_threshold: int
    k8s_crashloop_threshold: int
    k8s_rollout_timeout_minutes: int


class RulesEngine:
    def __init__(self, rules: Rules):
        self.rules = rules

    @classmethod
    def from_yaml(cls, path: Union[str, Path]) -> "RulesEngine":
        text = Path(path).read_text()
        data = (yaml.safe_load(text) if yaml else simple_yaml.safe_load(text)) or {}
        rules_data = data.get("rules", {})
        k8s = rules_data.get("k8s", {})
        rules = Rules(
            pr_stalled_days=int(rules_data.get("pr_stalled_days", 3)),
            jira_at_risk_days=int(rules_data.get("jira_at_risk_days", 4)),
            k8s_restarts_threshold=int(k8s.get("restarts_threshold", 3)),
            k8s_crashloop_threshold=int(k8s.get("crashloop_threshold", 1)),
            k8s_rollout_timeout_minutes=int(k8s.get("rollout_timeout_minutes", 10)),
        )
        return cls(rules)

    def is_pr_stalled(self, days_without_review: int) -> bool:
        return days_without_review >= self.rules.pr_stalled_days

    def is_jira_at_risk(self, days_without_movement: int) -> bool:
        return days_without_movement >= self.rules.jira_at_risk_days

    def is_k8s_unhealthy(self, restarts: int, crashloops: int, rollout_minutes: int) -> bool:
        return (
            restarts >= self.rules.k8s_restarts_threshold
            or crashloops >= self.rules.k8s_crashloop_threshold
            or rollout_minutes >= self.rules.k8s_rollout_timeout_minutes
        )
