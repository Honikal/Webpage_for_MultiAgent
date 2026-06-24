"""Contratos formales de agentes estilo A2A.

No implementa el protocolo A2A oficial. Define contratos claros de entrada,
salida, herramientas permitidas y restricciones para evidenciar comunicación
controlada entre agentes.
"""

from __future__ import annotations

from typing import Any


AGENT_CONTRACTS: dict[str, dict[str, Any]] = {
    "orchestrator": {
        "agent_name": "OrchestratorAgent",
        "description": "Recibe la pregunta del usuario, decide el flujo y coordina agentes especializados.",
        "role": "router_and_coordinator",
        "skills": ["classify_question", "select_agent", "build_final_state"],
        "allowed_tools": ["router_llm"],
        "inputs": {"question": "str", "session_id": "str | None"},
        "outputs": {"route": "str", "answer": "str", "traces": "list", "tools_used": "list"},
        "restrictions": [
            "Debe registrar la decisión tomada.",
            "No debe activar Web Search si el usuario no lo pide explícitamente.",
            "Debe delegar datos transaccionales al agente transaccional.",
        ],
    },
    "rag": {
        "agent_name": "NotesRAGAgent",
        "description": "Recupera información desde los apuntes del curso y responde con base documental.",
        "role": "academic_notes_retrieval",
        "skills": ["search_notes", "answer_from_notes", "cite_retrieved_chunks"],
        "allowed_tools": ["rag_tool", "vector_db"],
        "inputs": {"question": "str"},
        "outputs": {"answer": "str", "retrieved_docs": "list", "retrieval_trace": "dict"},
        "restrictions": [
            "Debe usar únicamente documentos recuperados.",
            "No debe inventar fuentes.",
            "No debe usar búsqueda web.",
        ],
    },
    "web": {
        "agent_name": "WebSearchAgent",
        "description": "Realiza búsqueda web controlada únicamente bajo solicitud explícita.",
        "role": "external_information_search",
        "skills": ["search_web", "summarize_results"],
        "allowed_tools": ["web_search_tool"],
        "inputs": {"question": "str"},
        "outputs": {"answer": "str", "web_results": "list"},
        "restrictions": [
            "Solo se activa si la pregunta contiene solicitud explícita de internet/web/búsqueda externa.",
            "Debe registrar la herramienta usada.",
        ],
    },
    "summarizer": {
        "agent_name": "SummarizerAgent",
        "description": "Resume sesiones, historial o respuestas largas usando un modelo económico.",
        "role": "conversation_summarization",
        "skills": ["summarize_session", "summarize_history"],
        "allowed_tools": ["memory_tool", "small_llm"],
        "inputs": {"session_id": "str"},
        "outputs": {"summary": "str"},
        "restrictions": ["Debe indicar si no hay historial suficiente."],
    },
    "transaction": {
        "agent_name": "TransactionAgent",
        "description": "Consulta transacciones ficticias a través de herramientas MCP controladas.",
        "role": "safe_transaction_query",
        "skills": ["get_transaction_by_id", "search_transactions", "get_customer_risk_summary", "create_fraud_case"],
        "allowed_tools": ["mcp_transaction_tool"],
        "inputs": {"question": "str", "justification": "str"},
        "outputs": {"answer": "str", "mcp_results": "dict", "trace": "dict"},
        "restrictions": [
            "No debe ejecutar SQL libre.",
            "Debe incluir justificación por llamada.",
            "Debe anonimizar números de cuenta.",
            "Debe rechazar consultas masivas sin filtros.",
        ],
    },
    "memory": {
        "agent_name": "MemoryAgent",
        "description": "Consulta memoria temporal de sesión e histórica persistente.",
        "role": "conversation_memory",
        "skills": ["get_recent_interactions", "search_history", "save_interaction"],
        "allowed_tools": ["memory_tool"],
        "inputs": {"question": "str", "session_id": "str"},
        "outputs": {"answer": "str", "memory_context": "list"},
        "restrictions": ["Debe usar solo interacciones guardadas por el sistema."],
    },
}


def get_contract(agent_key: str) -> dict[str, Any]:
    """Devuelve el contrato de un agente por clave."""
    if agent_key not in AGENT_CONTRACTS:
        raise KeyError(f"No existe contrato para el agente: {agent_key}")
    return AGENT_CONTRACTS[agent_key]


def list_contracts() -> list[dict[str, Any]]:
    """Devuelve todos los contratos para mostrarlos en la API o documentación."""
    return list(AGENT_CONTRACTS.values())
