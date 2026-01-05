from __future__ import annotations

from datetime import date
from typing import Optional

from .base import MCPConnector


class GCalClient(MCPConnector):
    def get_meetings(self, calendars: list[str], day: Optional[str] = None, timeout_s: int = 10):
        return self.call(
            "gcal.get_meetings",
            {"calendars": calendars, "day": day or str(date.today())},
            timeout_s=timeout_s,
        )
