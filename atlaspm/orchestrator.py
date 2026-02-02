from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, TimeoutError
from typing import Any, Callable

from .errors import ConfirmRequiredError
from .models import ActionItem, EvidenceCheck, ProjectPulse, ReleaseCheckReport, RiskItem, TriageItem, TriageReport


class Orchestrator:
    def __init__(self, *, config: Any, rules_engine: Any, store: Any, clients: dict[str, Any], timeout_s: int = 12):
        self.config = config
        self.rules_engine = rules_engine
        self.store = store
        self.clients = clients
        self.timeout_s = timeout_s

    def _call_with_timeout(self, fn: Callable[[], Any], source: str):
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(fn)
            try:
                return future.result(timeout=self.timeout_s)
            except TimeoutError:
                return {"ok": False, "data": None, "error": f"{source} timed out"}
            except Exception as exc:  # noqa: BLE001
                return {"ok": False, "data": None, "error": str(exc)}

    @staticmethod
    def _unwrap(result: Any) -> dict[str, Any]:
        if isinstance(result, dict) and "ok" in result:
            return result
        if hasattr(result, "ok"):
            return {"ok": result.ok, "data": result.data, "error": result.error}
        return {"ok": True, "data": result, "error": None}

    def pulse(self, project_key: str, actor: str = "system") -> ProjectPulse:
        project_cfg = self.config.project(project_key)

        jira = self._unwrap(
            self._call_with_timeout(lambda: self.clients["jira"].get_project_state(project_key), "jira.get_project_state")
        )
        gh = self._unwrap(
            self._call_with_timeout(
                lambda: self.clients["github"].get_project_prs(project_key, project_cfg.get("github_repos", [])),
                "github.get_project_prs",
            )
        )
        slack = self._unwrap(
            self._call_with_timeout(
                lambda: self.clients["slack"].get_channel_activity(project_cfg.get("slack_channels", []), hours=24),
                "slack.get_channel_activity",
            )
        )
        notion = self._unwrap(
            self._call_with_timeout(
                lambda: self.clients["notion"].get_updates(project_cfg.get("notion_pages", [])),
                "notion.get_updates",
            )
        )
        gcal = self._unwrap(
            self._call_with_timeout(
                lambda: self.clients["gcal"].get_meetings(project_cfg.get("gcal_calendars", [])), "gcal.get_meetings"
            )
        )

        changed = []
        risks: list[RiskItem] = []
        actions: list[ActionItem] = []

        if jira["ok"]:
            j = jira["data"]
            changed.append(f"{len(j.get('active_items', []))} active sprint items")
            if j.get("blockers"):
                risks.append(RiskItem("Jira blockers", f"Open blockers: {', '.join(j['blockers'])}"))
            if j.get("unassigned"):
                actions.append(ActionItem(f"Assign owners for {', '.join(j['unassigned'])}"))
        else:
            risks.append(RiskItem("Jira data unavailable", jira["error"] or "unknown"))

        if gh["ok"]:
            prs = gh["data"].get("prs", [])
            changed.append(f"{len(prs)} relevant PRs")
            for pr in prs:
                if self.rules_engine.is_pr_stalled(pr.get("days_without_review", 0)):
                    risks.append(RiskItem("Stalled PR", pr["title"], pr.get("url")))
                if pr.get("failing_checks"):
                    actions.append(ActionItem(f"Fix failing checks for PR #{pr['id']}", pr.get("author", "needs owner"), pr.get("url")))
        else:
            risks.append(RiskItem("GitHub data unavailable", gh["error"] or "unknown"))

        if slack["ok"]:
            changed.extend(slack["data"].get("highlights", [])[:2])
        if notion["ok"]:
            for u in notion["data"].get("updates", [])[:1]:
                changed.append(f"Notion: {u['title']} updated")
                actions.append(ActionItem(f"Review Notion update: {u['title']}", evidence_url=u.get("url")))
        if gcal["ok"]:
            meetings = gcal["data"].get("meetings", [])
            if meetings:
                changed.append(f"{len(meetings)} meeting(s) today")

        report = ProjectPulse(project_key=project_key, changed_since_yesterday=changed[:6], top_risks=risks[:3], next_actions=actions[:5])

        self.store.set_last_run("pulse", project_key)
        self.store.log_audit(
            actor=actor,
            action="pulse",
            target=project_key,
            dry_run=True,
            confirmed=False,
            status="ok",
            input_payload={"project_key": project_key},
            output_payload=report.to_json(),
        )
        return report

    def triage(
        self,
        project_key: str,
        *,
        actor: str = "system",
        confirm: bool = False,
        post_nudges: bool = False,
    ) -> TriageReport:
        if post_nudges and not confirm:
            raise ConfirmRequiredError("post_nudges=True requires --confirm")

        project_cfg = self.config.project(project_key)
        jira = self._unwrap(
            self._call_with_timeout(lambda: self.clients["jira"].get_project_state(project_key), "jira.get_project_state")
        )
        gh = self._unwrap(
            self._call_with_timeout(
                lambda: self.clients["github"].get_project_prs(project_key, project_cfg.get("github_repos", [])),
                "github.get_project_prs",
            )
        )
        slack = self._unwrap(
            self._call_with_timeout(
                lambda: self.clients["slack"].get_channel_activity(project_cfg.get("slack_channels", []), hours=24),
                "slack.get_channel_activity",
            )
        )

        items: list[TriageItem] = []
        rank = 1

        if jira["ok"]:
            for s in jira["data"].get("stale", []):
                if self.rules_engine.is_jira_at_risk(s.get("days_without_movement", 0)):
                    items.append(
                        TriageItem(
                            rank=rank,
                            item_type="Jira",
                            key=s["key"],
                            reason=f"Stale for {s['days_without_movement']}d",
                            suggested_nudge=f"Please update {s['key']} status and unblock next step.",
                        )
                    )
                    rank += 1
            for key in jira["data"].get("unassigned", []):
                items.append(
                    TriageItem(
                        rank=rank,
                        item_type="Jira",
                        key=key,
                        reason="No assignee",
                        suggested_nudge=f"Assign an owner for {key} today.",
                    )
                )
                rank += 1

        if gh["ok"]:
            for pr in gh["data"].get("prs", []):
                if self.rules_engine.is_pr_stalled(pr.get("days_without_review", 0)) or pr.get("failing_checks"):
                    reason = "Stalled in review" if self.rules_engine.is_pr_stalled(pr.get("days_without_review", 0)) else "Failing checks"
                    items.append(
                        TriageItem(
                            rank=rank,
                            item_type="PR",
                            key=f"PR-{pr['id']}",
                            reason=reason,
                            owner=pr.get("author", "needs owner"),
                            suggested_nudge=f"@{pr.get('author', 'team')} please resolve {reason.lower()} for PR #{pr['id']}",
                        )
                    )
                    rank += 1

        if slack["ok"]:
            for th in slack["data"].get("unanswered_threads", []):
                items.append(
                    TriageItem(
                        rank=rank,
                        item_type="Slack",
                        key=th["id"],
                        reason="Unanswered question",
                        owner=th.get("owner", "needs owner"),
                        suggested_nudge=f"Respond in thread {th['id']}: {th['question']}",
                    )
                )
                rank += 1

        items = sorted(items, key=lambda x: x.rank)

        nudges_posted = False
        if post_nudges and confirm and items:
            channel = (project_cfg.get("slack_channels") or ["general"])[0]
            for item in items[:5]:
                self.clients["slack"].post_message(channel, item.suggested_nudge)
            nudges_posted = True

        report = TriageReport(project_key=project_key, items=items, dry_run=not confirm, nudges_posted=nudges_posted)

        self.store.set_last_run("triage", project_key)
        self.store.log_audit(
            actor=actor,
            action="triage",
            target=project_key,
            dry_run=not confirm,
            confirmed=confirm,
            status="ok",
            input_payload={"project_key": project_key, "post_nudges": post_nudges},
            output_payload=report.to_json(),
        )
        return report

    def release_check(self, service: str, env: str, *, actor: str = "system") -> ReleaseCheckReport:
        svc = self.config.raw.get("services", {}).get(service, {})
        project_key = svc.get("project_key", "UNKNOWN")
        project_cfg = self.config.project(project_key)

        gh = self._unwrap(
            self._call_with_timeout(
                lambda: self.clients["github"].get_project_prs(project_key, project_cfg.get("github_repos", [])),
                "github.get_project_prs",
            )
        )
        kube = self._unwrap(
            self._call_with_timeout(lambda: self.clients["kube"].get_release_state(service, env), "kube.get_release_state")
        )
        jira = self._unwrap(
            self._call_with_timeout(lambda: self.clients["jira"].get_project_state(project_key), "jira.get_project_state")
        )

        evidence: list[EvidenceCheck] = []

        if gh["ok"]:
            expected = gh["data"].get("expected_version", "unknown")
            evidence.append(EvidenceCheck("Expected version resolved", expected != "unknown", f"Expected: {expected}"))
        else:
            evidence.append(EvidenceCheck("Expected version resolved", False, gh["error"] or "GitHub unavailable"))

        if kube["ok"]:
            k = kube["data"]
            health_ok = not self.rules_engine.is_k8s_unhealthy(
                k.get("restarts", 0),
                k.get("crashloops", 0),
                k.get("rollout_minutes", 0),
            )
            evidence.append(EvidenceCheck("Kubernetes health", health_ok, str(k)))
        else:
            evidence.append(EvidenceCheck("Kubernetes health", False, kube["error"] or "Kubernetes unavailable"))

        if jira["ok"]:
            open_blockers = jira["data"].get("release_blockers_open", [])
            evidence.append(EvidenceCheck("Jira release blockers closed", len(open_blockers) == 0, f"Open blockers: {open_blockers}"))
        else:
            evidence.append(EvidenceCheck("Jira release blockers closed", False, jira["error"] or "Jira unavailable"))

        go = all(e.passed for e in evidence)
        decision = "GO" if go else "NO-GO"
        next_steps = []
        if not go:
            next_steps = [
                "Do not proceed with release.",
                "Resolve failing checks in evidence table.",
                "Prepare rollback plan to last known good version.",
            ]

        report = ReleaseCheckReport(service=service, env=env, decision=decision, evidence=evidence, next_steps=next_steps)

        self.store.set_last_run("release-check", f"{service}:{env}")
        self.store.log_audit(
            actor=actor,
            action="release-check",
            target=f"{service}:{env}",
            dry_run=True,
            confirmed=False,
            status="ok",
            input_payload={"service": service, "env": env},
            output_payload=report.to_json(),
        )
        return report
