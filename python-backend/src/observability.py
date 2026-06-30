"""Integración opcional con Langfuse.

Además del CallbackHandler de LangChain, este módulo crea una traza manual por
cada llamada a /ask. Esto ayuda cuando el frontend no enviaba use_langfuse=True o
cuando algunas herramientas no generan trazas automáticas.
"""

from __future__ import annotations

import os
from typing import Any


def configure_langfuse(public_key: str | None, secret_key: str | None, host: str) -> bool:
    """Configura variables de entorno para Langfuse. Retorna True si hay claves."""
    if public_key:
        os.environ["LANGFUSE_PUBLIC_KEY"] = public_key
    if secret_key:
        os.environ["LANGFUSE_SECRET_KEY"] = secret_key
    if host:
        os.environ["LANGFUSE_HOST"] = host
    return bool(os.environ.get("LANGFUSE_PUBLIC_KEY") and os.environ.get("LANGFUSE_SECRET_KEY"))


def create_langfuse_handler():
    """Crea CallbackHandler de Langfuse si está disponible."""
    try:
        from langfuse.langchain import CallbackHandler
        return CallbackHandler()
    except Exception as exc:
        print(f"[Langfuse] No se pudo crear CallbackHandler: {exc}")
        return None


def record_langfuse_trace(
    *,
    name: str,
    session_id: str,
    question: str,
    result: dict[str, Any],
    metadata: dict[str, Any] | None = None,
) -> None:
    """Registra una traza manual compatible con Langfuse SDK reciente.

    Si falla, no rompe la API; imprime el error para depuración.
    """
    try:
        from langfuse import get_client
    except Exception as exc:
        print(f"[Langfuse] SDK no disponible: {exc}")
        return

    try:
        langfuse = get_client()
        output = {
            "answer": result.get("answer", ""),
            "route": result.get("route", ""),
            "tools_used": result.get("tools_used", []),
            "retrieved_docs_count": len(result.get("retrieved_docs", []) or []),
            "mcp_results": result.get("mcp_results", {}),
        }
        meta = metadata or {}
        meta.update(
            {
                "route": result.get("route", ""),
                "tools_used": result.get("tools_used", []),
                "traces": result.get("traces", []),
                "retrieved_docs": result.get("retrieved_docs", []),
            }
        )

        # SDK v4: observation-centric API.
        if hasattr(langfuse, "start_as_current_observation"):
            with langfuse.start_as_current_observation(
                name=name,
                input={"question": question},
                as_type="span",
            ) as obs:
                if hasattr(obs, "update"):
                    obs.update(output=output, metadata=meta)
                if hasattr(obs, "update_trace"):
                    obs.update_trace(
                        name=name,
                        session_id=session_id,
                        user_id="web-user",
                        input={"question": question},
                        output=output,
                        tags=["multi-agent", "api", str(result.get("route", ""))],
                    )
        # SDK v3/v4 fallback.
        elif hasattr(langfuse, "start_as_current_span"):
            with langfuse.start_as_current_span(name=name, input={"question": question}) as span:
                if hasattr(span, "update"):
                    span.update(output=output, metadata=meta)
                if hasattr(span, "update_trace"):
                    span.update_trace(
                        name=name,
                        session_id=session_id,
                        user_id="web-user",
                        input={"question": question},
                        output=output,
                    )
        elif hasattr(langfuse, "trace"):
            trace = langfuse.trace(
                name=name,
                session_id=session_id,
                user_id="web-user",
                input={"question": question},
                output=output,
                metadata=meta,
            )
            if hasattr(trace, "span"):
                trace.span(name="orchestrator", input={"question": question}, output=output)

        if hasattr(langfuse, "flush"):
            langfuse.flush()
    except Exception as exc:
        print(f"[Langfuse] No se pudo registrar traza manual: {exc}")
