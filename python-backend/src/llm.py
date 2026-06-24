"""Configuración del modelo de lenguaje."""

from __future__ import annotations

from langchain_openai import ChatOpenAI


def create_llm(
    model: str,
    api_key: str | None,
    temperature: float = 0,
    max_tokens: int = 500,
):
    """Crea el LLM de OpenAI usado por el sistema.

    max_tokens limita el tamaño de las respuestas para evitar salidas largas,
    divagaciones o respuestas fuera del alcance esperado.
    """
    if not api_key:
        raise ValueError("Falta OPENAI_API_KEY en las variables de entorno.")

    return ChatOpenAI(
        model=model,
        api_key=api_key,
        temperature=temperature,
        max_tokens=max_tokens,
    )
