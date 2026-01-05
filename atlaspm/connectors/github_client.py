from __future__ import annotations

from .base import MCPConnector


class GitHubClient(MCPConnector):
    def get_project_prs(self, project_key: str, repos: list[str], timeout_s: int = 10):
        return self.call("github.get_project_prs", {"project_key": project_key, "repos": repos}, timeout_s=timeout_s)
