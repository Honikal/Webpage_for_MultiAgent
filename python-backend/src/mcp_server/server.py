"""MCP Server con herramientas controladas para transacciones ficticias.

Ejecución:
    python -m src.mcp_server.server
"""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from src.transaction_db import (
    create_fraud_case,
    get_customer_risk_summary,
    get_recent_flagged_transactions,
    get_transaction_by_id,
    search_transactions,
)

mcp = FastMCP("transaction-mcp-server")


@mcp.tool()
def mcp_get_transaction_by_id(transaction_id: int, justification: str):
    """Consulta una transacción por ID. Siempre anonimiza número de cuenta."""
    return get_transaction_by_id(transaction_id, justification)


@mcp.tool()
def mcp_search_transactions(filters: dict, justification: str, limit: int = 10):
    """Busca transacciones con filtros controlados. No permite consultas masivas."""
    return search_transactions(filters, justification, limit)


@mcp.tool()
def mcp_get_customer_risk_summary(customer_id: int, justification: str):
    """Resumen de riesgo de un cliente ficticio."""
    return get_customer_risk_summary(customer_id, justification)


@mcp.tool()
def mcp_get_recent_flagged_transactions(days: int, justification: str):
    """Devuelve transacciones marcadas como sospechosas dentro de un rango limitado."""
    return get_recent_flagged_transactions(days, justification)


@mcp.tool()
def mcp_create_fraud_case(transaction_id: int, reason: str, severity: str, justification: str):
    """Crea un caso de revisión/fraude. No modifica transacciones existentes."""
    return create_fraud_case(transaction_id, reason, severity, justification)


if __name__ == "__main__":
    mcp.run()
