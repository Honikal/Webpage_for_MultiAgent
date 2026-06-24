"""Agente resumidor: resume historial, conversaciones o textos largos."""

from __future__ import annotations

from src.memory import get_recent_interactions, save_session_summary


def summarize_session(session_id: str, llm, limit: int = 10) -> str:
    interactions = get_recent_interactions(session_id, limit=limit)
    if not interactions:
        return "No hay interacciones guardadas para resumir en esta sesión."

    conversation = "\n".join(
        f"Usuario: {item['question']}\nSistema: {item['answer']}"
        for item in interactions
    )
    prompt = f"""
Resume la siguiente sesión de forma breve.
Incluye temas consultados, herramientas usadas si aparecen y puntos importantes.

Sesión:
{conversation}
"""
    response = llm.invoke(prompt)
    summary = response.content
    save_session_summary(session_id, summary)
    return summary
