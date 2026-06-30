"""Capa de compatibilidad para embeddings.

Versión ligera: no usa HuggingFace, Chroma ni sentence-transformers para evitar
problemas de instalación en Python 3.13/Windows. Se mantiene esta función para no
romper imports del resto del proyecto.
"""

from __future__ import annotations


class NoEmbeddingModel:
    """Objeto dummy usado por la versión RAG local."""

    def __init__(self, model_name: str = "local-keyword-search"):
        self.model_name = model_name

    def embed_query(self, text: str):  # pragma: no cover - compatibilidad
        return []

    def embed_documents(self, texts: list[str]):  # pragma: no cover - compatibilidad
        return [[] for _ in texts]


def create_embedding_model(model_name: str | None = None):
    """Retorna un modelo dummy.

    La búsqueda real se hace por coincidencia léxica y ranking simple en
    vector_store.py. Esto evita instalar dependencias pesadas como Chroma o
    sentence-transformers.
    """
    return NoEmbeddingModel(model_name or "local-keyword-search")
