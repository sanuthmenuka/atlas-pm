from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from typing import Any, Optional


class SQLiteStore:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()

    def _conn(self):
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        with self._conn() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS projects_config (
                  project_key TEXT PRIMARY KEY,
                  config_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS last_runs (
                  command TEXT NOT NULL,
                  target TEXT NOT NULL,
                  last_run_at TEXT NOT NULL,
                  PRIMARY KEY(command, target)
                );

                CREATE TABLE IF NOT EXISTS audit_logs (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  ts TEXT NOT NULL,
                  actor TEXT,
                  action TEXT NOT NULL,
                  target TEXT NOT NULL,
                  dry_run INTEGER NOT NULL,
                  confirmed INTEGER NOT NULL,
                  status TEXT NOT NULL,
                  input_json TEXT,
                  output_json TEXT,
                  error TEXT
                );
                """
            )

    def upsert_project_config(self, project_key: str, config: dict[str, Any]):
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO projects_config(project_key, config_json)
                VALUES (?, ?)
                ON CONFLICT(project_key) DO UPDATE SET config_json = excluded.config_json
                """,
                (project_key, json.dumps(config)),
            )

    def get_project_config(self, project_key: str) -> Optional[dict[str, Any]]:
        with self._conn() as conn:
            cur = conn.execute("SELECT config_json FROM projects_config WHERE project_key = ?", (project_key,))
            row = cur.fetchone()
        return json.loads(row[0]) if row else None

    def set_last_run(self, command: str, target: str):
        now = datetime.utcnow().isoformat()
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO last_runs(command, target, last_run_at)
                VALUES (?, ?, ?)
                ON CONFLICT(command, target) DO UPDATE SET last_run_at = excluded.last_run_at
                """,
                (command, target, now),
            )

    def get_last_run(self, command: str, target: str) -> Optional[str]:
        with self._conn() as conn:
            cur = conn.execute("SELECT last_run_at FROM last_runs WHERE command = ? AND target = ?", (command, target))
            row = cur.fetchone()
        return row[0] if row else None

    def log_audit(
        self,
        *,
        actor: str,
        action: str,
        target: str,
        dry_run: bool,
        confirmed: bool,
        status: str,
        input_payload: Optional[dict[str, Any]],
        output_payload: Optional[dict[str, Any]],
        error: Optional[str] = None,
    ):
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO audit_logs(ts, actor, action, target, dry_run, confirmed, status, input_json, output_json, error)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.utcnow().isoformat(),
                    actor,
                    action,
                    target,
                    int(dry_run),
                    int(confirmed),
                    status,
                    json.dumps(input_payload or {}),
                    json.dumps(output_payload or {}),
                    error,
                ),
            )
