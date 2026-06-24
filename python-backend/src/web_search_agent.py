"""Agente Web Search controlado.

La búsqueda web solo debe llamarse cuando el orquestador haya decidido WEB por
solicitud explícita del usuario.
"""

from __future__ import annotations

import re
from typing import Any


def is_explicit_web_request(question: str) -> bool:
    """Detecta si el usuario pidió internet de forma explícita."""
    q = question.lower()
    patterns = [
        r"\bbusca(r)?\s+en\s+(internet|web|google)",
        r"\bb[uú]squeda\s+(web|en internet|externa)",
        r"\ben\s+(internet|la web|google)\b",
        r"\bnoticias\s+actuales\b",
        r"\binformaci[oó]n\s+actual\b",
        r"\bweb search\b",
    ]
    return any(re.search(pattern, q) for pattern in patterns)


def search_web(question: str, max_results: int = 5) -> dict[str, Any]:
    """Realiza una búsqueda web usando DuckDuckGo si la dependencia existe.

    Si la dependencia o el internet no están disponibles, devuelve un error
    controlado sin romper el flujo del sistema.
    """
    if not is_explicit_web_request(question):
        return {
            "allowed": False,
            "error": "La búsqueda web fue bloqueada porque el usuario no la pidió explícitamente.",
            "results": [],
        }

    try:
        from duckduckgo_search import DDGS
    except ImportError:
        return {
            "allowed": True,
            "error": "Falta instalar duckduckgo-search para usar Web Search real.",
            "results": [],
        }

    try:
        with DDGS() as ddgs:
            raw_results = list(ddgs.text(question, max_results=max_results))
    except Exception as exc:
        return {
            "allowed": True,
            "error": f"No se pudo ejecutar la búsqueda web: {exc}",
            "results": [],
        }

    results = []
    for item in raw_results:
        results.append(
            {
                "title": item.get("title", ""),
                "url": item.get("href", ""),
                "snippet": item.get("body", ""),
            }
        )
    return {"allowed": True, "error": None, "results": results}


def answer_from_web(question: str, llm) -> tuple[str, dict[str, Any], dict[str, Any]]:
    """Busca en web y genera una respuesta breve con resultados recuperados."""
    result = search_web(question)
    if not result.get("allowed"):
        return result["error"], result, {"allowed": False, "results_count": 0}

    if result.get("error"):
        return result["error"], result, {"allowed": True, "results_count": 0, "error": result["error"]}

    prompt = f"""
Respondé usando únicamente estos resultados web.
No inventes datos ni fuentes.
Incluí los títulos o URLs relevantes de forma breve.

Pregunta:
{question}

Resultados:
{result['results']}
"""
    response = llm.invoke(prompt)
    trace = {"allowed": True, "results_count": len(result["results"])}
    return response.content, result, trace
