"""Memoria temporal e histórica persistente usando SQLite.

- Memoria temporal: últimas interacciones de una sesión.
- Memoria histórica: búsqueda en interacciones guardadas en disco.
"""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from typing import Any

from src.config import settings


def _connect(db_path: str | None = None) -> sqlite3.Connection:
    path = db_path or settings.memory_db_path
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_memory_db(db_path: str | None = None) -> None:
    """Crea las tablas de memoria si no existen."""
    with _connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS interactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                route TEXT,
                tools_used TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS session_summaries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                summary TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def save_interaction(
    session_id: str,
    question: str,
    answer: str,
    route: str | None = None,
    tools_used: list[str] | None = None,
) -> None:
    """Guarda una interacción para memoria histórica."""
    init_memory_db()
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO interactions(session_id, question, answer, route, tools_used, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                question,
                answer,
                route or "",
                ",".join(tools_used or []),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        conn.commit()


def get_recent_interactions(session_id: str, limit: int = 5) -> list[dict[str, Any]]:
    """Obtiene las últimas interacciones de la sesión actual."""
    init_memory_db()
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT question, answer, route, tools_used, created_at
            FROM interactions
            WHERE session_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (session_id, limit),
        ).fetchall()
    return [dict(row) for row in reversed(rows)]


def search_history(query: str, session_id: str | None = None, limit: int = 10) -> list[dict[str, Any]]:
    """Busca preguntas/respuestas anteriores.

    No usa SQL libre desde el usuario; solo LIKE parametrizado.
    """
    init_memory_db()
    pattern = f"%{query}%"
    with _connect() as conn:
        if session_id:
            rows = conn.execute(
                """
                SELECT session_id, question, answer, route, tools_used, created_at
                FROM interactions
                WHERE session_id = ? AND (question LIKE ? OR answer LIKE ?)
                ORDER BY id DESC
                LIMIT ?
                """,
                (session_id, pattern, pattern, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT session_id, question, answer, route, tools_used, created_at
                FROM interactions
                WHERE question LIKE ? OR answer LIKE ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (pattern, pattern, limit),
            ).fetchall()
    return [dict(row) for row in rows]


def save_session_summary(session_id: str, summary: str) -> None:
    init_memory_db()
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO session_summaries(session_id, summary, created_at)
            VALUES (?, ?, ?)
            """,
            (session_id, summary, datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
