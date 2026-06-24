"""Evaluación experimental de RAG con dos estrategias de segmentación."""

from __future__ import annotations

import csv
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.chunking import split_documents
from src.config import settings
from src.embeddings import create_embedding_model
from src.pdf_loader import list_pdf_files, load_pdfs
from src.rag import rag_answer
from src.text_cleaning import clean_documents
from src.vector_store import create_vector_db, load_vector_db


@dataclass(frozen=True)
class RAGStrategy:
    name: str
    chunk_size: int
    chunk_overlap: int
    vector_dir: str


STRATEGY_A = RAGStrategy("A_chunks_700_100", 700, 100, settings.rag_a_vector_db_dir)
STRATEGY_B = RAGStrategy("B_chunks_1200_200", 1200, 200, settings.rag_b_vector_db_dir)
STRATEGIES = [STRATEGY_A, STRATEGY_B]


DEFAULT_TEST_QUESTIONS = [
    "¿Qué es descenso de gradiente?",
    "Cítame y explícame los tipos de aprendizaje automático.",
    "¿Cómo funciona la distancia de Manhattan y la distancia Euclidiana?",
    "¿Cuál es el significado de tokenización en un LLM?",
    "¿Qué día apuntó Emmanuel Matamoros?",
]


def build_strategy_index(strategy: RAGStrategy, reset: bool = True):
    """Construye una base vectorial para una estrategia de chunking."""
    pdf_files = list_pdf_files(settings.pdf_folder)
    documents = clean_documents(load_pdfs(pdf_files))
    chunks = split_documents(
        documents,
        chunk_size=strategy.chunk_size,
        chunk_overlap=strategy.chunk_overlap,
    )
    embedding_model = create_embedding_model(settings.embedding_model_name)
    vector_db = create_vector_db(chunks, embedding_model, strategy.vector_dir, reset=reset)
    return {"strategy": strategy.name, "pdfs": len(pdf_files), "chunks": len(chunks), "vector_dir": strategy.vector_dir}


def build_all_strategy_indexes(reset: bool = True) -> list[dict[str, Any]]:
    return [build_strategy_index(strategy, reset=reset) for strategy in STRATEGIES]


def evaluate_strategies(questions: list[str] | None = None, output_csv: str = "evaluation/rag_comparison.csv") -> list[dict[str, Any]]:
    """Evalúa las dos estrategias con preguntas de prueba.

    Métricas simples:
    - latencia aproximada
    - cantidad de documentos recuperados
    - cantidad de documentos por búsqueda literal
    - cantidad total después de eliminar duplicados
    """
    questions = questions or DEFAULT_TEST_QUESTIONS
    Path(output_csv).parent.mkdir(parents=True, exist_ok=True)

    embedding_model = create_embedding_model(settings.embedding_model_name)
    from src.llm import create_llm

    llm = create_llm(settings.llm_model, settings.openai_api_key, settings.temperature, settings.max_tokens)
    rows: list[dict[str, Any]] = []

    for strategy in STRATEGIES:
        vector_db = load_vector_db(embedding_model, strategy.vector_dir)
        for question in questions:
            start = time.perf_counter()
            answer, docs, trace = rag_answer(question, vector_db, llm, k=10)
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            rows.append(
                {
                    "strategy": strategy.name,
                    "chunk_size": strategy.chunk_size,
                    "chunk_overlap": strategy.chunk_overlap,
                    "question": question,
                    "latency_ms": latency_ms,
                    "docs_retrieved": len(docs),
                    "literal_docs": trace.get("literal_docs", 0),
                    "semantic_docs": trace.get("semantic_docs", 0),
                    "answer_preview": answer[:250],
                }
            )

    with open(output_csv, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    return rows


if __name__ == "__main__":
    print("Construyendo índices RAG A y B...")
    print(build_all_strategy_indexes(reset=True))
    print("Evaluando estrategias...")
    print(evaluate_strategies())
