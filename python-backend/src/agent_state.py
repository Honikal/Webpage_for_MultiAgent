"""Estado compartido del agente LangGraph."""

from __future__ import annotations

from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    """Estado usado por el orquestador.

    route puede ser: RAG, DIRECT, WEB, TRANSACTION, MEMORY o SUMMARY.
    """

    question: str
    answer: str
    route: str
    session_id: str
    traces: list[dict[str, Any]]
    retrieved_docs: list[dict[str, Any]]
    tools_used: list[str]
    memory_context: list[dict[str, Any]]
    mcp_results: dict[str, Any]
