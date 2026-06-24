"""Limpieza y normalización de texto extraído desde PDFs."""

from __future__ import annotations

import re
import unicodedata

from langchain_core.documents import Document


def clean_text(text: str | None) -> str:
    """Limpia texto extraído de PDFs antes de generar chunks.

    Esta función replica la limpieza agregada en el notebook:
    normaliza Unicode, corrige acentos separados, elimina caracteres
    invisibles, une palabras cortadas por guion y ajusta espacios.
    """
    if not text:
        return ""

    text = unicodedata.normalize("NFKC", text)
    text = text.replace(" ́", "\u0301")
    text = text.replace(" ̃", "\u0303")
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", text)
    text = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", text)
    text = re.sub(r"\n+", " ", text)
    text = re.sub(r"([a-záéíóúñ])([A-ZÁÉÍÓÚÑ])", r"\1 \2", text)
    text = re.sub(r"([a-zA-ZáéíóúñÁÉÍÓÚÑ])(\d)", r"\1 \2", text)
    text = re.sub(r"(\d)([a-zA-ZáéíóúñÁÉÍÓÚÑ])", r"\1 \2", text)
    text = re.sub(r"\s+([,.!?;:])", r"\1", text)
    text = re.sub(r"([,.!?;:])([^\s])", r"\1 \2", text)
    text = re.sub(r"\s{2,}", " ", text)
    text = text.strip()
    text = re.sub(r"^[\.\,\;\:\-\s]+", "", text)

    return text


def remove_noise(text: str | None) -> str:
    """Elimina etiquetas o secciones repetitivas que generan ruido."""
    if not text:
        return ""

    patterns = [
        r"Figura\s+\d+\.?,?",
        r"Cuadro\s+\d+\.?,?",
        r"Tabla\s+\d+\.?,?",
        r"Referencias",
        r"Bibliograf[ií]a",
        r"Resumen",
        r"Abstract",
    ]

    for pattern in patterns:
        text = re.sub(pattern, " ", text, flags=re.IGNORECASE)

    text = re.sub(r"\s{2,}", " ", text)
    return text.strip()


def clean_document(doc: Document, remove_document_noise: bool = True) -> Document:
    """Limpia el contenido de un Document manteniendo su metadata."""
    text = clean_text(doc.page_content)
    if remove_document_noise:
        text = remove_noise(text)
    doc.page_content = text
    return doc


def clean_documents(
    documents: list[Document],
    remove_document_noise: bool = True,
) -> list[Document]:
    """Limpia una lista de documentos antes del chunking."""
    return [clean_document(doc, remove_document_noise) for doc in documents]
