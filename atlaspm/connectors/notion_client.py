from __future__ import annotations

from .base import MCPConnector


class NotionClient(MCPConnector):
    def get_updates(self, pages: list[str], timeout_s: int = 10):
        return self.call("notion.get_updates", {"pages": pages}, timeout_s=timeout_s)
