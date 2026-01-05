from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class MCPResult:
    ok: bool
    data: Any
    error: Optional[str] = None


class MCPConnector:
    def __init__(self, transport: Any):
        self.transport = transport

    def call(self, tool_name: str, payload: dict[str, Any], timeout_s: int = 10) -> MCPResult:
        try:
            data = self.transport.call_tool(tool_name=tool_name, payload=payload, timeout_s=timeout_s)
            return MCPResult(ok=True, data=data)
        except Exception as exc:  # noqa: BLE001
            return MCPResult(ok=False, data=None, error=str(exc))
