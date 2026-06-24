"""Funciones principales de RAG."""

from __future__ import annotations

import re
from typing import Any

from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document


def build_context(docs: list[Document]) -> str:
    """Une el contenido de los documentos recuperados."""
    return "\n\n".join(doc.page_content for doc in docs)


def build_rag_prompt(question: str, context: str) -> str:
    """Construye el prompt usado para responder con base en los apuntes."""
    return f"""
Responde únicamente utilizando la información proporcionada en el contexto.

Reglas:
- No inventes información.
- Si el dato aparece en el contexto, extraelo de forma directa.
- Si el contexto no contiene la respuesta, indicá que no se encontró en los documentos recuperados.
- Si la pregunta pide una fecha, día, nombre o dato puntual, buscá ese dato de forma literal en el contexto.

Contexto:
{context}

Pregunta:
{question}
"""


def _deduplicate_docs(docs: list[Document]) -> list[Document]:
    """Elimina chunks duplicados conservando el orden."""
    unique_docs: list[Document] = []
    seen: set[tuple[str, str, Any]] = set()

    for doc in docs:
        key = (
            doc.metadata.get("file_name", doc.metadata.get("source", "")),
            str(doc.metadata.get("page", "")),
            doc.page_content[:200],
        )
        if key not in seen:
            unique_docs.append(doc)
            seen.add(key)

    return unique_docs


def _extract_literal_terms(question: str) -> list[str]:
    """Extrae posibles términos importantes para búsqueda literal.

    Esto ayuda con casos donde el embedding no recupera nombres propios,
    por ejemplo: "Emmanuel Matamoros".
    """
    terms: list[str] = []

    # Frases con palabras iniciadas en mayúscula: Emmanuel Matamoros.
    capitalized_phrases = re.findall(
        r"\b[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+(?:\s+[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+)+\b",
        question,
    )
    terms.extend(capitalized_phrases)

    # Palabras largas que podrían ser apellidos, conceptos o entidades.
    stopwords = {
        "qué", "que", "cuál", "cual", "cuándo", "cuando", "dónde", "donde",
        "cómo", "como", "día", "dia", "apuntó", "apunto", "apuntes", "internet",
        "web", "buscar", "busca", "información", "informacion",
    }
    words = re.findall(r"[A-Za-zÁÉÍÓÚÑáéíóúñ]{4,}", question)
    for word in words:
        if word.lower() not in stopwords:
            terms.append(word)

    # Quitar duplicados manteniendo orden.
    clean_terms: list[str] = []
    seen: set[str] = set()
    for term in terms:
        normalized = term.strip()
        key = normalized.lower()
        if normalized and key not in seen:
            clean_terms.append(normalized)
            seen.add(key)

    return clean_terms


def _literal_search(vector_db: Chroma, terms: list[str], limit_per_term: int = 5) -> list[Document]:
    """Busca chunks que contengan literalmente los términos importantes.

    Usa where_document de Chroma cuando está disponible. Si la versión de Chroma
    no soporta esta operación, simplemente retorna una lista vacía y el RAG sigue
    funcionando con recuperación semántica.
    """
    docs: list[Document] = []

    for term in terms:
        try:
            raw_results = vector_db.get(
                where_document={"$contains": term},
                include=["documents", "metadatas"],
                limit=limit_per_term,
            )
        except Exception:
            continue

        raw_documents = raw_results.get("documents") or []
        raw_metadatas = raw_results.get("metadatas") or []

        for content, metadata in zip(raw_documents, raw_metadatas):
            docs.append(Document(page_content=content or "", metadata=metadata or {}))

    return docs


def retrieve_docs(
    question: str,
    vector_db: Chroma,
    k: int = 10,
) -> tuple[list[Document], dict[str, Any]]:
    """Recupera documentos usando búsqueda semántica + búsqueda literal.

    La búsqueda literal mejora preguntas por datos puntuales como nombres,
    fechas, días o personas, donde la similitud semántica puede fallar.
    """
    semantic_docs = vector_db.similarity_search(question, k=k)

    literal_terms = _extract_literal_terms(question)
    literal_docs = _literal_search(vector_db, literal_terms, limit_per_term=5)

    docs = _deduplicate_docs(literal_docs + semantic_docs)

    retrieval_trace = {
        "semantic_k": k,
        "semantic_docs": len(semantic_docs),
        "literal_terms": literal_terms,
        "literal_docs": len(literal_docs),
        "total_docs_after_dedup": len(docs),
    }

    return docs, retrieval_trace


def serialize_retrieved_docs(docs: list[Document]) -> list[dict[str, Any]]:
    """Convierte los documentos recuperados a un formato imprimible/JSON."""
    serialized: list[dict[str, Any]] = []

    for doc in docs:
        serialized.append(
            {
                "file_name": doc.metadata.get("file_name", doc.metadata.get("source", "sin_nombre")),
                "page": doc.metadata.get("page", "sin_pagina"),
                "content_preview": doc.page_content[:300],
            }
        )

    return serialized


def rag_answer(
    question: str,
    vector_db: Chroma,
    llm,
    k: int = 10,
    callbacks: list | None = None,
) -> tuple[str, list[Document], dict[str, Any]]:
    """Responde una pregunta usando recuperación semántica/literal + LLM."""
    docs, retrieval_trace = retrieve_docs(question, vector_db, k=k)
    context = build_context(docs)
    prompt = build_rag_prompt(question, context)

    config = {"callbacks": callbacks} if callbacks else None
    response = llm.invoke(prompt, config=config)

    return response.content, docs, retrieval_trace


def print_sources(docs: list[Document]) -> None:
    """Imprime las fuentes usadas para la respuesta."""
    for doc in docs:
        file_name = doc.metadata.get("file_name", "Fuente desconocida")
        page = doc.metadata.get("page", "sin_pagina")
        print(f"{file_name} | página: {page}")
