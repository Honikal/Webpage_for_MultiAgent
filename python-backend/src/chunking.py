"""División de documentos en chunks."""

from __future__ import annotations

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document


DEFAULT_SEPARATORS = ["\n\n", ". ", "; ", ", ", " "]


def split_documents(
    documents: list[Document],
    chunk_size: int = 700,
    chunk_overlap: int = 100,
    separators: list[str] | None = None,
) -> list[Document]:
    """Divide los documentos en fragmentos para RAG.

    Los valores por defecto reflejan el notebook actualizado:
    chunks de 700 caracteres, traslape de 100 y separadores orientados
    a cortar primero por párrafos/frases antes de cortar por espacios.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=separators or DEFAULT_SEPARATORS,
    )
    return splitter.split_documents(documents)
