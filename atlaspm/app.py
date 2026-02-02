from __future__ import annotations

from typing import Optional

from .config import load_config
from .connectors import GCalClient, GitHubClient, JiraClient, KubeClient, MCPTransport, NotionClient, SlackClient
from .orchestrator import Orchestrator
from .rules_engine import RulesEngine
from .storage import SQLiteStore


def build_orchestrator(config_path: Optional[str] = None) -> Orchestrator:
    config = load_config(config_path)
    transport = MCPTransport(mode=config.mcp_mode)
    clients = {
        "github": GitHubClient(transport),
        "jira": JiraClient(transport),
        "notion": NotionClient(transport),
        "slack": SlackClient(transport),
        "gcal": GCalClient(transport),
        "kube": KubeClient(transport),
    }
    store = SQLiteStore(config.db_path)
    for key, val in config.raw.get("projects", {}).items():
        store.upsert_project_config(key, val)
    rules = RulesEngine.from_yaml(config.config_path)
    return Orchestrator(config=config, rules_engine=rules, store=store, clients=clients)
