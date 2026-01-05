from __future__ import annotations

from datetime import date
from typing import Any


class MCPTransport:
    """Feature-flagged MCP transport. `mock` mode returns deterministic sample data."""

    def __init__(self, mode: str = "mock"):
        self.mode = mode

    def call_tool(self, tool_name: str, payload: dict[str, Any], timeout_s: int = 10) -> Any:
        if self.mode == "mock":
            return self._mock(tool_name, payload)
        raise NotImplementedError(
            f"Real MCP mode is not wired yet for tool '{tool_name}'. Set ATLASPM_MCP_MODE=mock for local runs."
        )

    def _mock(self, tool_name: str, payload: dict[str, Any]) -> Any:
        if tool_name == "jira.get_project_state":
            return {
                "active_items": [
                    {"key": f"{payload['project_key']}-101", "status": "In Progress", "assignee": "alex"},
                    {"key": f"{payload['project_key']}-102", "status": "Blocked", "assignee": "needs owner"},
                ],
                "blockers": [f"{payload['project_key']}-102"],
                "unassigned": [f"{payload['project_key']}-103"],
                "release_blockers_open": [f"{payload['project_key']}-200"],
                "stale": [{"key": f"{payload['project_key']}-104", "days_without_movement": 8}],
            }
        if tool_name == "github.get_project_prs":
            return {
                "prs": [
                    {
                        "id": 1,
                        "title": f"{payload['project_key']}: tighten validation",
                        "url": "https://github.com/org/repo/pull/1",
                        "days_without_review": 5,
                        "failing_checks": False,
                        "merge_queue": True,
                        "author": "alex",
                    },
                    {
                        "id": 2,
                        "title": f"{payload['project_key']}: release prep",
                        "url": "https://github.com/org/repo/pull/2",
                        "days_without_review": 1,
                        "failing_checks": True,
                        "merge_queue": False,
                        "author": "sam",
                    },
                ],
                "expected_version": "1.14.2",
            }
        if tool_name == "slack.get_channel_activity":
            return {
                "highlights": [
                    "Blocked on staging secrets rotation",
                    "Decision: postpone feature flag rollout",
                    "Question unanswered in #proj-eng: who owns ticket PROJ-103?",
                ],
                "unanswered_threads": [
                    {
                        "id": "thr-1",
                        "question": "Who owns PROJ-103?",
                        "owner": "needs owner",
                    }
                ],
            }
        if tool_name == "notion.get_updates":
            return {
                "updates": [
                    {
                        "title": "API contract v4",
                        "url": "https://notion.so/example-api-contract",
                        "summary": "Added breaking field migration notes",
                    }
                ]
            }
        if tool_name == "gcal.get_meetings":
            return {
                "date": str(date.today()),
                "meetings": [
                    {
                        "title": "Release readiness",
                        "start": "14:00",
                        "agenda": "Go/no-go criteria",
                    }
                ],
            }
        if tool_name == "kube.get_release_state":
            return {
                "rollout_status": "progressing",
                "rollout_minutes": 14,
                "restarts": 5,
                "crashloops": 1,
                "image_version": "1.14.1",
            }
        if tool_name == "slack.post_message":
            return {"posted": True, "channel": payload.get("channel"), "text": payload.get("text")}
        raise ValueError(f"Unknown MCP mock tool: {tool_name}")
