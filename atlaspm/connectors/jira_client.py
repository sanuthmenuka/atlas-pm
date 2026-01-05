from __future__ import annotations

from .base import MCPConnector


class JiraClient(MCPConnector):
    def get_project_state(self, project_key: str, timeout_s: int = 10):
        return self.call("jira.get_project_state", {"project_key": project_key}, timeout_s=timeout_s)
