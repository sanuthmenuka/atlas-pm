# AtlasPM (Python MVP)

AtlasPM is an AI project manager service that orchestrates MCP-backed connectors for GitHub, Jira, Notion, Slack, Google Calendar, and Kubernetes.

## What this MVP includes
- Slack slash command endpoint:
  - `/pulse [projectKey]`
  - `/triage [projectKey] [--confirm] [--post-nudges]`
  - `/release-check <service> <env>`
- CLI using the same orchestrator flow:
  - `python -m atlaspm.cli pulse --project PROJ`
  - `python -m atlaspm.cli triage --project PROJ --confirm --post-nudges`
  - `python -m atlaspm.cli release-check --service api --env staging`
- SQLite persistence for project config snapshots, last runs, and audit logs.
- YAML rules engine for PR/Jira/K8s thresholds.
- Structured outputs: Markdown + JSON.
- Dry-run/confirm gating for write operations.

## Quick start
1. Install dependencies:
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
2. Configure:
```bash
cp .env.example .env
cp config.yaml.example config.yaml
```
3. Run CLI:
```bash
python -m atlaspm.cli pulse --project PROJ
python -m atlaspm.cli triage --project PROJ
python -m atlaspm.cli release-check --service api --env staging
```
4. Run Slack endpoint:
```bash
python -m atlaspm.slack_bot.app
```

## MCP integration mode
- `ATLASPM_MCP_MODE=mock` (default): deterministic sample responses.
- `ATLASPM_MCP_MODE=real`: connector transport is feature-flagged; wire your MCP client implementation in `atlaspm/connectors/mcp_transport.py`.

## Config model
- `.env` stores secrets and runtime env.
- `config.yaml` stores rules and mappings:
  - `projects.<key>` maps Jira/GitHub/Notion/Slack/GCal resources
  - `services.<service>.environments.<env>` maps release environments

## Tests
```bash
python -m unittest discover -s tests -v
```

## Example Slack output (`/release-check api staging`)
```markdown
## Release Check: api (staging)

**Decision**: `NO-GO`

### Evidence
- `PASS` Expected version resolved: Expected: 1.14.2
- `FAIL` Kubernetes health: {'rollout_status': 'progressing', 'rollout_minutes': 14, 'restarts': 5, 'crashloops': 1, 'image_version': '1.14.1'}
- `FAIL` Jira release blockers closed: Open blockers: ['PROJ-200']

### Next steps
- Do not proceed with release.
- Resolve failing checks in evidence table.
- Prepare rollback plan to last known good version.
```

## Repo layout
- `atlaspm/orchestrator.py`: core report generation and composition.
- `atlaspm/connectors/*`: MCP wrapper clients (`githubClient`, `jiraClient`, `notionClient`, `slackClient`, `gcalClient`, `kubeClient`).
- `atlaspm/storage/sqlite_store.py`: persistence and audit logging.
- `atlaspm/slack_bot/app.py`: slash command interface.
- `atlaspm/cli.py`: local debug CLI.
- `tests/`: unit tests for reports, rules, and confirm gating.
