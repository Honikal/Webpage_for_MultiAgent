"""Script para construir el índice RAG local desde PDFs.

Versión sin Chroma: extrae PDFs, limpia texto, segmenta y guarda los chunks en
JSON. Si no hay PDFs disponibles, crea una base pequeña de demostración para que
la aplicación no se caiga durante la defensa.
"""

from __future__ import annotations

import os
from pathlib import Path

from langchain_core.documents import Document

from src.chunking import split_documents
from src.config import PROJECT_ROOT, settings
from src.embeddings import create_embedding_model
from src.pdf_loader import list_pdf_files, load_pdfs
from src.text_cleaning import clean_documents
from src.vector_store import create_vector_db


def _demo_documents() -> list[Document]:
    """Documentos mínimos de respaldo para que el demo funcione sin PDFs."""
    return [
        Document(
            page_content=(
                "Apunte de Inteligencia Artificial. Tema: descenso de gradiente. "
                "El descenso de gradiente es un método de optimización que ajusta "
                "los parámetros de un modelo en dirección opuesta al gradiente de "
                "la función de pérdida. Se usa para reducir el error durante el "
                "entrenamiento."
            ),
            metadata={"file_name": "demo_descenso_gradiente.txt", "page": 0, "author": "demo"},
        ),
        Document(
            page_content=(
                "Apunte de la Semana 13. Tema: tokenización en LLM. La tokenización "
                "divide texto en unidades llamadas tokens. Puede hacerse por palabra, "
                "carácter, subpalabra o byte-level."
            ),
            metadata={"file_name": "demo_tokenizacion.txt", "page": 0, "author": "demo"},
        ),
        Document(
            page_content=(
                "Registro de apuntes del curso. Emmanuel Matamoros apuntó el día "
                "2026-05-21 en el documento de la Semana 13 sobre tokenización y LLM."
            ),
            metadata={"file_name": "demo_emmanuel_matamoros.txt", "page": 0, "author": "demo"},
        ),
    ]


def _discover_pdfs() -> list[str]:
    """Busca PDFs en PDF_FOLDER, en python-backend/pdfs y como último recurso en el proyecto."""
    candidates: list[str] = []
    folders = [
        settings.pdf_folder,
        str(Path(PROJECT_ROOT) / "python-backend" / "pdfs"),
        str(Path(PROJECT_ROOT) / "pdfs"),
    ]
    for folder in folders:
        try:
            candidates.extend(list_pdf_files(folder))
        except FileNotFoundError:
            continue

    # Último recurso: PDFs dentro del proyecto, excluyendo el PDF de indicaciones.
    if not candidates:
        for pdf in Path(PROJECT_ROOT).rglob("*.pdf"):
            if "Tarea_04_y_05" not in pdf.name:
                candidates.append(str(pdf))

    # Deduplicar.
    seen: set[str] = set()
    result: list[str] = []
    for item in candidates:
        if item not in seen:
            result.append(item)
            seen.add(item)
    return result


def build_index(reset: bool = True):
    pdf_files = _discover_pdfs()

    if pdf_files:
        documents = load_pdfs(pdf_files)
        documents = clean_documents(documents)
    else:
        documents = _demo_documents()

    chunks = split_documents(
        documents,
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )

    embedding_model = create_embedding_model(settings.embedding_model_name)

    vector_db = create_vector_db(
        chunks=chunks,
        embedding_model=embedding_model,
        persist_directory=settings.vector_db_dir,
        reset=reset,
    )

    print(f"PDFs cargados: {len(pdf_files)}")
    print(f"Documentos cargados: {len(documents)}")
    print(f"Chunks creados: {len(chunks)}")
    print(f"Índice RAG local creado en: {settings.vector_db_dir}")
    if not pdf_files:
        print("Aviso: no se encontraron PDFs; se creó índice de demostración.")

    return vector_db


if __name__ == "__main__":
    build_index(reset=True)
