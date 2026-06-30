"""Consultas controladas a una base transaccional ficticia SQLite.

Versión sin Docker/PostgreSQL para demo. No expone SQL libre. Todas las
herramientas son controladas, aplican justificación y anonimizan cuentas.
"""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any

from src.config import settings


def _db_path() -> str:
    base_dir = os.path.dirname(settings.memory_db_path) or "."
    os.makedirs(base_dir, exist_ok=True)
    return os.path.join(base_dir, "transactions_demo.db")


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    _init_db(conn)
    return conn


def _init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS customers (
            customer_id INTEGER PRIMARY KEY,
            full_name TEXT NOT NULL,
            risk_level TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS accounts (
            account_id INTEGER PRIMARY KEY,
            customer_id INTEGER NOT NULL,
            account_number TEXT NOT NULL,
            account_type TEXT NOT NULL,
            FOREIGN KEY(customer_id) REFERENCES customers(customer_id)
        );
        CREATE TABLE IF NOT EXISTS transactions (
            transaction_id INTEGER PRIMARY KEY,
            account_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            currency TEXT NOT NULL,
            country TEXT NOT NULL,
            transaction_time TEXT NOT NULL,
            status TEXT NOT NULL,
            channel TEXT NOT NULL,
            is_flagged INTEGER NOT NULL,
            flag_reason TEXT,
            FOREIGN KEY(account_id) REFERENCES accounts(account_id)
        );
        CREATE TABLE IF NOT EXISTS fraud_cases (
            case_id INTEGER PRIMARY KEY AUTOINCREMENT,
            transaction_id INTEGER NOT NULL,
            reason TEXT NOT NULL,
            severity TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(transaction_id) REFERENCES transactions(transaction_id)
        );
        """
    )
    count = conn.execute("SELECT COUNT(*) AS total FROM customers").fetchone()["total"]
    if count == 0:
        now = datetime.now(timezone.utc)
        customers = [
            (1, "Cliente Demo Bajo", "LOW"),
            (2, "Cliente Demo Medio", "MEDIUM"),
            (3, "Cliente Demo Alto", "HIGH"),
        ]
        accounts = [
            (1, 1, "1002003004001111", "SAVINGS"),
            (2, 2, "1002003004002222", "CHECKING"),
            (3, 3, "1002003004003333", "CHECKING"),
        ]
        transactions = [
            (1, 1, 50.25, "USD", "CR", (now - timedelta(days=1)).isoformat(), "APPROVED", "POS", 0, None),
            (2, 2, 6200.00, "USD", "US", (now - timedelta(days=2)).isoformat(), "APPROVED", "WEB", 1, "Monto inusualmente alto"),
            (3, 3, 9800.00, "USD", "PA", (now - timedelta(days=3)).isoformat(), "APPROVED", "WEB", 1, "Actividad inusual para cliente de alto riesgo"),
            (4, 3, 400.00, "USD", "CR", (now - timedelta(hours=3)).isoformat(), "FAILED", "ATM", 1, "Transacción fallida de madrugada"),
            (5, 3, 410.00, "USD", "CR", (now - timedelta(hours=2)).isoformat(), "APPROVED", "ATM", 1, "Fallida seguida por aprobada"),
            (6, 2, 75.00, "USD", "CR", (now - timedelta(days=5)).isoformat(), "APPROVED", "POS", 0, None),
        ]
        conn.executemany("INSERT INTO customers VALUES (?, ?, ?)", customers)
        conn.executemany("INSERT INTO accounts VALUES (?, ?, ?, ?)", accounts)
        conn.executemany("INSERT INTO transactions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", transactions)
        conn.commit()


def _mask_account(account_number: str | None) -> str:
    if not account_number:
        return "****"
    return f"****{str(account_number)[-4:]}"


def _sanitize_transaction(row: sqlite3.Row | dict[str, Any] | None) -> dict[str, Any]:
    if not row:
        return {}
    clean = dict(row)
    clean["account_number"] = _mask_account(clean.get("account_number"))
    if "full_name" in clean:
        clean["customer_name"] = "Cliente ficticio anonimizado"
        clean.pop("full_name", None)
    return clean


def get_transaction_by_id(transaction_id: int, justification: str) -> dict[str, Any]:
    if not justification.strip():
        return {"error": "Toda llamada al MCP debe incluir una justificación."}
    query = """
    SELECT t.transaction_id, t.amount, t.currency, t.country, t.transaction_time,
           t.status, t.channel, t.is_flagged, t.flag_reason,
           a.account_number, c.customer_id, c.full_name, c.risk_level
    FROM transactions t
    JOIN accounts a ON t.account_id = a.account_id
    JOIN customers c ON a.customer_id = c.customer_id
    WHERE t.transaction_id = ?
    """
    with _connect() as conn:
        row = conn.execute(query, (transaction_id,)).fetchone()
    return _sanitize_transaction(row) if row else {"error": "Transacción no encontrada."}


def search_transactions(filters: dict[str, Any], justification: str, limit: int = 10):
    if not justification.strip():
        return {"error": "Toda llamada al MCP debe incluir una justificación."}
    if not filters:
        return {"error": "No se permiten consultas masivas sin filtros."}

    limit = min(max(int(limit), 1), 20)
    conditions: list[str] = []
    params: list[Any] = []

    if "customer_id" in filters:
        conditions.append("c.customer_id = ?")
        params.append(int(filters["customer_id"]))
    if "is_flagged" in filters:
        conditions.append("t.is_flagged = ?")
        params.append(1 if bool(filters["is_flagged"]) else 0)
    if "status" in filters:
        conditions.append("t.status = ?")
        params.append(str(filters["status"]).upper())
    if "country" in filters:
        conditions.append("t.country = ?")
        params.append(str(filters["country"]).upper())
    if "date_from" in filters:
        conditions.append("t.transaction_time >= ?")
        params.append(filters["date_from"])
    if "date_to" in filters:
        conditions.append("t.transaction_time <= ?")
        params.append(filters["date_to"])

    if not conditions:
        return {"error": "Los filtros dados no son válidos."}

    query = f"""
    SELECT t.transaction_id, t.amount, t.currency, t.country, t.transaction_time,
           t.status, t.channel, t.is_flagged, t.flag_reason,
           a.account_number, c.customer_id, c.full_name, c.risk_level
    FROM transactions t
    JOIN accounts a ON t.account_id = a.account_id
    JOIN customers c ON a.customer_id = c.customer_id
    WHERE {' AND '.join(conditions)}
    ORDER BY t.transaction_time DESC
    LIMIT ?
    """
    params.append(limit)
    with _connect() as conn:
        rows = conn.execute(query, tuple(params)).fetchall()
    return [_sanitize_transaction(row) for row in rows]


def get_customer_risk_summary(customer_id: int, justification: str) -> dict[str, Any]:
    if not justification.strip():
        return {"error": "Toda llamada al MCP debe incluir una justificación."}
    with _connect() as conn:
        customer = conn.execute(
            "SELECT customer_id, full_name, risk_level FROM customers WHERE customer_id = ?",
            (customer_id,),
        ).fetchone()
        if not customer:
            return {"error": "Cliente no encontrado."}
        stats = conn.execute(
            """
            SELECT COUNT(*) AS total_transactions,
                   SUM(CASE WHEN t.is_flagged = 1 THEN 1 ELSE 0 END) AS flagged_transactions,
                   COALESCE(SUM(t.amount), 0) AS total_amount
            FROM transactions t
            JOIN accounts a ON t.account_id = a.account_id
            WHERE a.customer_id = ?
            """,
            (customer_id,),
        ).fetchone()
    return {
        "customer_id": customer["customer_id"],
        "customer_name": "Cliente ficticio anonimizado",
        "risk_level": customer["risk_level"],
        "total_transactions": stats["total_transactions"],
        "flagged_transactions": stats["flagged_transactions"],
        "total_amount": stats["total_amount"],
        "used_data": "Transacciones agregadas y nivel de riesgo. No se exponen números completos de cuenta.",
    }


def get_recent_flagged_transactions(days: int, justification: str):
    if not justification.strip():
        return {"error": "Toda llamada al MCP debe incluir una justificación."}
    days = min(max(int(days), 1), 90)
    date_from = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    return search_transactions({"is_flagged": True, "date_from": date_from}, justification, limit=20)


def create_fraud_case(transaction_id: int, reason: str, severity: str, justification: str) -> dict[str, Any]:
    if not justification.strip():
        return {"error": "Toda llamada al MCP debe incluir una justificación."}
    severity = severity.upper()
    if severity not in {"LOW", "MEDIUM", "HIGH"}:
        return {"error": "severity debe ser LOW, MEDIUM o HIGH."}
    tx = get_transaction_by_id(transaction_id, justification)
    if tx.get("error"):
        return tx
    with _connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO fraud_cases(transaction_id, reason, severity, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (transaction_id, reason, severity, datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
        case_id = cur.lastrowid
    return {
        "case_id": case_id,
        "transaction_id": transaction_id,
        "reason": reason,
        "severity": severity,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
