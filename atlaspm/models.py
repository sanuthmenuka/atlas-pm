from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any, Optional


@dataclass
class RiskItem:
    title: str
    reason: str
    evidence_url: Optional[str] = None


@dataclass
class ActionItem:
    text: str
    owner: str = "needs owner"
    evidence_url: Optional[str] = None


@dataclass
class EvidenceCheck:
    check: str
    passed: bool
    details: str


@dataclass
class ProjectPulse:
    project_key: str
    changed_since_yesterday: list[str]
    top_risks: list[RiskItem]
    next_actions: list[ActionItem]
    generated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_json(self) -> dict[str, Any]:
        return asdict(self)

    def to_markdown(self) -> str:
        lines = [f"## Project Pulse: {self.project_key}", "", "### What changed since yesterday"]
        lines.extend([f"- {item}" for item in self.changed_since_yesterday] or ["- No major changes captured."])
        lines.append("")
        lines.append("### Top 3 risks")
        for risk in self.top_risks[:3]:
            suffix = f" ([evidence]({risk.evidence_url}))" if risk.evidence_url else ""
            lines.append(f"- **{risk.title}**: {risk.reason}{suffix}")
        if not self.top_risks:
            lines.append("- No major risks detected.")
        lines.append("")
        lines.append("### Next 5 actions")
        for action in self.next_actions[:5]:
            suffix = f" ([evidence]({action.evidence_url}))" if action.evidence_url else ""
            lines.append(f"- {action.text} — `{action.owner}`{suffix}")
        if not self.next_actions:
            lines.append("- No immediate actions.")
        return "\n".join(lines)


@dataclass
class TriageItem:
    rank: int
    item_type: str
    key: str
    reason: str
    suggested_nudge: str
    owner: str = "needs owner"


@dataclass
class TriageReport:
    project_key: str
    items: list[TriageItem]
    dry_run: bool
    nudges_posted: bool
    generated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_json(self) -> dict[str, Any]:
        return asdict(self)

    def to_markdown(self) -> str:
        lines = [f"## Triage Report: {self.project_key}", ""]
        lines.append(f"Mode: {'dry-run' if self.dry_run else 'confirmed'}")
        lines.append(f"Nudges posted: {'yes' if self.nudges_posted else 'no'}")
        lines.append("")
        for item in self.items:
            lines.append(
                f"{item.rank}. **[{item.item_type}] {item.key}** - {item.reason} | owner: `{item.owner}` | nudge: {item.suggested_nudge}"
            )
        if not self.items:
            lines.append("No triage issues found.")
        return "\n".join(lines)


@dataclass
class ReleaseCheckReport:
    service: str
    env: str
    decision: str
    evidence: list[EvidenceCheck]
    next_steps: list[str]
    generated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_json(self) -> dict[str, Any]:
        return asdict(self)

    def to_markdown(self) -> str:
        lines = [f"## Release Check: {self.service} ({self.env})", "", f"**Decision**: `{self.decision}`", "", "### Evidence"]
        for row in self.evidence:
            status = "PASS" if row.passed else "FAIL"
            lines.append(f"- `{status}` {row.check}: {row.details}")
        lines.append("")
        lines.append("### Next steps")
        lines.extend([f"- {s}" for s in self.next_steps] or ["- None"])
        return "\n".join(lines)
