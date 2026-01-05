from __future__ import annotations

from .base import MCPConnector


class SlackClient(MCPConnector):
    def get_channel_activity(self, channels: list[str], hours: int = 24, timeout_s: int = 10):
        return self.call("slack.get_channel_activity", {"channels": channels, "hours": hours}, timeout_s=timeout_s)

    def post_message(self, channel: str, text: str, timeout_s: int = 10):
        return self.call("slack.post_message", {"channel": channel, "text": text}, timeout_s=timeout_s)
