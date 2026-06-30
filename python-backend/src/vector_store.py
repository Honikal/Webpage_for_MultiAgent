"""Índice RAG local sin Chroma.

Esta implementación reemplaza Chroma para permitir correr el proyecto sin Docker,
sin compiladores de C++ y sin sentence-transformers. Guarda los chunks en JSON y
realiza recuperación por ranking léxico simple más búsqueda literal.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from langchain_core.documents import Document


def _normalize(text: str) -> str:
    text = text or ""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return text.lower()


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9áéíóúñü]+", _normalize(text))


@dataclass
class SimpleRAGStore:
    """Pequeño almacén local compatible con las funciones del RAG."""

    documents: list[Document]
    persist_directory: str

    @property
    def index_path(self) -> str:
        return str(Path(self.persist_directory) / "chunks.json")

    def persist(self) -> None:
        os.makedirs(self.persist_directory, exist_ok=True)
        payload = [
            {"page_content": doc.page_content, "metadata": doc.metadata}
            for doc in self.documents
        ]
        with open(self.index_path, "w", encoding="utf-8") as file:
            json.dump(payload, file, ensure_ascii=False, indent=2, default=str)

    @classmethod
    def load(cls, persist_directory: str) -> "SimpleRAGStore":
        path = Path(persist_directory) / "chunks.json"
        if not path.exists():
            return cls(documents=[], persist_directory=persist_directory)
        with open(path, "r", encoding="utf-8") as file:
            payload = json.load(file)
        docs = [
            Document(
                page_content=item.get("page_content", ""),
                metadata=item.get("metadata", {}) or {},
            )
            for item in payload
        ]
        return cls(documents=docs, persist_directory=persist_directory)

    def similarity_search(self, query: str, k: int = 3) -> list[Document]:
        """Ranking simple por coincidencia de tokens y frases.

        No es semántico real, pero es estable, reproducible y suficiente para la
        demo cuando no se puede instalar Chroma.
        """
        q_norm = _normalize(query)
        q_tokens = [tok for tok in _tokens(query) if len(tok) > 2]
        if not self.documents:
            return []

        scored: list[tuple[float, int, Document]] = []
        for idx, doc in enumerate(self.documents):
            content_norm = _normalize(doc.page_content)
            content_tokens = set(_tokens(doc.page_content))
            score = 0.0

            for token in q_tokens:
                if token in content_tokens:
                    score += 2.0
                if token in content_norm:
                    score += 0.5

            # Bonus por frases importantes del usuario.
            important_phrases = re.findall(
                r"\b[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+(?:\s+[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+)+\b",
                query,
            )
            for phrase in important_phrases:
                if _normalize(phrase) in content_norm:
                    score += 8.0

            if q_norm.strip() and q_norm.strip() in content_norm:
                score += 10.0

            if score > 0:
                scored.append((score, idx, doc))

        scored.sort(key=lambda item: (-item[0], item[1]))
        if scored:
            return [doc for _score, _idx, doc in scored[:k]]
        return self.documents[:k]

    def get(
        self,
        where_document: dict[str, Any] | None = None,
        include: list[str] | None = None,
        limit: int | None = None,
    ) -> dict[str, list[Any]]:
        """Compatibilidad mínima con Chroma.get(where_document={"$contains": term})."""
        contains = None
        if where_document:
            contains = where_document.get("$contains")
        docs = self.documents
        if contains:
            needle = _normalize(str(contains))
            docs = [doc for doc in docs if needle in _normalize(doc.page_content)]
        if limit is not None:
            docs = docs[:limit]
        return {
            "documents": [doc.page_content for doc in docs],
            "metadatas": [doc.metadata for doc in docs],
        }


def create_vector_db(
    chunks: list[Document],
    embedding_model=None,
    persist_directory: str = "vector_db_clean",
    reset: bool = False,
) -> SimpleRAGStore:
    if reset and os.path.exists(persist_directory):
        shutil.rmtree(persist_directory)
    store = SimpleRAGStore(documents=chunks, persist_directory=persist_directory)
    store.persist()
    return store


def load_vector_db(embedding_model=None, persist_directory: str = "vector_db_clean") -> SimpleRAGStore:
    return SimpleRAGStore.load(persist_directory)


def similarity_search(vector_db: SimpleRAGStore, query: str, k: int = 3) -> list[Document]:
    return vector_db.similarity_search(query, k=k)
