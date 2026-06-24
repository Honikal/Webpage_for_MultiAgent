"""Consultas controladas a la base transaccional ficticia.

Este módulo NO expone ejecución SQL libre. Todas las funciones usan consultas
parametrizadas y devuelven datos anonimizados cuando corresponde.
"""

from __future__ import annotations

from typing import Any

import psycopg2
import psycopg2.extras

from src.config import settings


def _connect():
    return psycopg2.connect(
        host=settings.postgres_host,
        port=settings.postgres_port,
        dbname=settings.postgres_db,
        user=settings.postgres_user,
        password=settings.postgres_password,
    )


def _mask_account(account_number: str | None) -> str:
    if not account_number:
        return "****"
    return f"****{account_number[-4:]}"


def _sanitize_transaction(row: dict[str, Any]) -> dict[str, Any]:
    clean = dict(row)
    clean["account_number"] = _mask_account(clean.get("account_number"))
    return clean


def get_transaction_by_id(transaction_id: int, justification: str) -> dict[str, Any]:
    if not justification.strip():
        return {"error": "Toda llamada al MCP debe incluir una justificación."}

    query = """
    SELECT t.transaction_id, t.amount, t.currency, t.country, t.transaction_time,
           t.status, t.channel, t.is_flagged, t.flag_reason,
           a.account_number, c.customer_id, c.risk_level
    FROM transactions t
    JOIN accounts a ON t.account_id = a.account_id
    JOIN customers c ON a.customer_id = c.customer_id
    WHERE t.transaction_id = %s
    """
    with _connect() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(query, (transaction_id,))
        row = cur.fetchone()
    return _sanitize_transaction(row) if row else {"error": "Transacción no encontrada."}


def search_transactions(filters: dict[str, Any], justification: str, limit: int = 10) -> list[dict[str, Any]] | dict[str, str]:
    if not justification.strip():
        return {"error": "Toda llamada al MCP debe incluir una justificación."}
    if not filters:
        return {"error": "No se permiten consultas masivas sin filtros."}

    limit = min(max(int(limit), 1), 20)
    conditions: list[str] = []
    params: list[Any] = []

    if "customer_id" in filters:
        conditions.append("c.customer_id = %s")
        params.append(int(filters["customer_id"]))
    if "is_flagged" in filters:
        conditions.append("t.is_flagged = %s")
        params.append(bool(filters["is_flagged"]))
    if "status" in filters:
        conditions.append("t.status = %s")
        params.append(str(filters["status"]).upper())
    if "country" in filters:
        conditions.append("t.country = %s")
        params.append(filters["country"])
    if "date_from" in filters:
        conditions.append("t.transaction_time >= %s")
        params.append(filters["date_from"])
    if "date_to" in filters:
        conditions.append("t.transaction_time <= %s")
        params.append(filters["date_to"])

    if not conditions:
        return {"error": "Los filtros dados no son válidos."}

    query = f"""
    SELECT t.transaction_id, t.amount, t.currency, t.country, t.transaction_time,
           t.status, t.channel, t.is_flagged, t.flag_reason,
           a.account_number, c.customer_id, c.risk_level
    FROM transactions t
    JOIN accounts a ON t.account_id = a.account_id
    JOIN customers c ON a.customer_id = c.customer_id
    WHERE {' AND '.join(conditions)}
    ORDER BY t.transaction_time DESC
    LIMIT %s
    """
    params.append(limit)

    with _connect() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(query, tuple(params))
        rows = cur.fetchall()
    return [_sanitize_transaction(row) for row in rows]


def get_customer_risk_summary(customer_id: int, justification: str) -> dict[str, Any]:
    if not justification.strip():
        return {"error": "Toda llamada al MCP debe incluir una justificación."}

    query = """
    SELECT c.customer_id, c.risk_level,
           COUNT(t.transaction_id) AS total_transactions,
           SUM(CASE WHEN t.is_flagged THEN 1 ELSE 0 END) AS flagged_transactions,
           COALESCE(SUM(t.amount), 0) AS total_amount
    FROM customers c
    LEFT JOIN accounts a ON c.customer_id = a.customer_id
    LEFT JOIN transactions t ON a.account_id = t.account_id
    WHERE c.customer_id = %s
    GROUP BY c.customer_id, c.risk_level
    """
    with _connect() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(query, (customer_id,))
        row = cur.fetchone()
    return dict(row) if row else {"error": "Cliente no encontrado."}


def get_recent_flagged_transactions(days: int, justification: str) -> list[dict[str, Any]] | dict[str, str]:
    if not justification.strip():
        return {"error": "Toda llamada al MCP debe incluir una justificación."}
    days = min(max(int(days), 1), 90)
    return search_transactions(
        filters={"is_flagged": True, "date_from": f"2026-05-28 00:00:00"},
        justification=justification,
        limit=20,
    )


def create_fraud_case(transaction_id: int, reason: str, severity: str, justification: str) -> dict[str, Any]:
    if not justification.strip():
        return {"error": "Toda llamada al MCP debe incluir una justificación."}
    severity = severity.upper()
    if severity not in {"LOW", "MEDIUM", "HIGH"}:
        return {"error": "severity debe ser LOW, MEDIUM o HIGH."}

    query = """
    INSERT INTO fraud_cases(transaction_id, reason, severity)
    VALUES (%s, %s, %s)
    RETURNING case_id, transaction_id, reason, severity, created_at
    """
    with _connect() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(query, (transaction_id, reason, severity))
        row = cur.fetchone()
        conn.commit()
    return dict(row)
