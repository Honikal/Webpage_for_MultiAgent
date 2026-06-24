"""Registro persistente de llamadas a agentes y herramientas.

Se guarda en SQLite junto con la memoria histórica para tener trazabilidad local
aunque Langfuse no esté configurado.
"""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from typing import Any

from src.config import settings


def _connect() -> sqlite3.Connection:
    path = settings.memory_db_path
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_audit_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tool_call_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                agent_name TEXT NOT NULL,
                tool_name TEXT NOT NULL,
                justification TEXT,
                input_preview TEXT,
                output_preview TEXT,
                status TEXT NOT NULL,
                latency_ms REAL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def log_tool_call(
    agent_name: str,
    tool_name: str,
    session_id: str | None = None,
    justification: str | None = None,
    input_data: Any | None = None,
    output_data: Any | None = None,
    status: str = "success",
    latency_ms: float | None = None,
) -> None:
    """Guarda una llamada a agente/herramienta.

    No guarda datos completos sensibles; solo previews truncados.
    """
    init_audit_db()
    input_preview = json.dumps(input_data, ensure_ascii=False, default=str)[:1000]
    output_preview = json.dumps(output_data, ensure_ascii=False, default=str)[:1000]
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO tool_call_logs(
                session_id, agent_name, tool_name, justification,
                input_preview, output_preview, status, latency_ms, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session_id or "",
                agent_name,
                tool_name,
                justification or "",
                input_preview,
                output_preview,
                status,
                latency_ms,
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        conn.commit()


def get_recent_tool_calls(session_id: str | None = None, limit: int = 20) -> list[dict[str, Any]]:
    init_audit_db()
    with _connect() as conn:
        if session_id:
            rows = conn.execute(
                """
                SELECT * FROM tool_call_logs
                WHERE session_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (session_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM tool_call_logs
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
    return [dict(row) for row in rows]
