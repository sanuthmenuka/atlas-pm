from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

import os
try:
    import yaml  # type: ignore
except Exception:  # noqa: BLE001
    yaml = None

try:
    from dotenv import load_dotenv
except Exception:  # noqa: BLE001
    def load_dotenv():
        return None

from . import simple_yaml


@dataclass
class AppConfig:
    env: str
    mcp_mode: str
    db_path: str
    config_path: str
    slack_signing_secret: str
    raw: dict[str, Any]

    def project(self, project_key: str) -> dict[str, Any]:
        return self.raw.get("projects", {}).get(project_key, {})

    def service_env(self, service: str, env: str) -> dict[str, Any]:
        return self.raw.get("services", {}).get(service, {}).get("environments", {}).get(env, {})



def load_config(config_path: Optional[str] = None) -> AppConfig:
    load_dotenv()
    path = config_path or os.getenv("ATLASPM_CONFIG_PATH", "./config.yaml")
    if Path(path).exists():
        text = Path(path).read_text()
        raw = yaml.safe_load(text) if yaml else simple_yaml.safe_load(text)
    else:
        raw = {}
    return AppConfig(
        env=os.getenv("ATLASPM_ENV", "dev"),
        mcp_mode=os.getenv("ATLASPM_MCP_MODE", "mock"),
        db_path=os.getenv("ATLASPM_DB_PATH", "./atlaspm.db"),
        config_path=path,
        slack_signing_secret=os.getenv("ATLASPM_SLACK_SIGNING_SECRET", ""),
        raw=raw,
    )
