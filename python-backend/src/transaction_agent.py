"""Agente transaccional.

Este agente decide qué herramienta controlada usar para consultar la base ficticia.
No ejecuta SQL libre ni muestra números de cuenta completos.
"""

from __future__ import annotations

import re
from typing import Any

from src.transaction_db import (
    create_fraud_case,
    get_customer_risk_summary,
    get_recent_flagged_transactions,
    get_transaction_by_id,
    search_transactions,
)


def _first_int(text: str) -> int | None:
    match = re.search(r"\b\d+\b", text)
    return int(match.group()) if match else None


def handle_transaction_question(question: str, llm) -> tuple[str, dict[str, Any], dict[str, Any]]:
    """Responde preguntas transaccionales usando herramientas controladas."""
    q = question.lower()
    justification = f"El usuario preguntó: {question}"
    tool_name = "search_transactions"

    if "crear" in q and ("caso" in q or "fraude" in q or "revisión" in q or "revision" in q):
        transaction_id = _first_int(question)
        if transaction_id is None:
            result = {"error": "Para crear un caso se necesita el ID de transacción."}
        else:
            severity = "HIGH" if "alta" in q or "high" in q else "MEDIUM"
            result = create_fraud_case(
                transaction_id=transaction_id,
                reason="Caso creado desde el agente transaccional por solicitud del usuario.",
                severity=severity,
                justification=justification,
            )
        tool_name = "create_fraud_case"

    elif "riesgo" in q and "cliente" in q:
        customer_id = _first_int(question)
        if customer_id is None:
            result = {"error": "Para consultar riesgo se necesita el ID del cliente."}
        else:
            result = get_customer_risk_summary(customer_id, justification)
        tool_name = "get_customer_risk_summary"

    elif "transacción" in q or "transaccion" in q:
        transaction_id = _first_int(question)
        if transaction_id is not None and "sospech" not in q and "reciente" not in q:
            result = get_transaction_by_id(transaction_id, justification)
            tool_name = "get_transaction_by_id"
        elif "sospech" in q or "marcad" in q or "flag" in q:
            result = get_recent_flagged_transactions(days=30, justification=justification)
            tool_name = "get_recent_flagged_transactions"
        else:
            result = search_transactions({"is_flagged": True}, justification, limit=10)
            tool_name = "search_transactions"

    elif "sospech" in q or "fraude" in q or "marcad" in q:
        result = get_recent_flagged_transactions(days=30, justification=justification)
        tool_name = "get_recent_flagged_transactions"

    else:
        result = {"error": "La pregunta parece transaccional, pero no se identificó una herramienta segura aplicable."}

    prompt = f"""
Respondé al usuario usando solamente el resultado de la herramienta transaccional.
Reglas:
- No inventes datos.
- No muestres números de cuenta completos.
- Explicá brevemente qué herramienta se usó y por qué.
- Si hay error, explicalo de forma clara.

Pregunta:
{question}

Herramienta usada:
{tool_name}

Resultado:
{result}
"""
    response = llm.invoke(prompt)

    trace = {
        "tool": tool_name,
        "justification": justification,
        "safe_access": True,
        "result_preview": str(result)[:500],
    }
    return response.content, {"tool": tool_name, "result": result}, trace
