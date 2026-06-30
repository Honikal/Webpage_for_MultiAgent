"""Punto de entrada para probar el sistema RAG/orquestador."""

from __future__ import annotations

from pathlib import Path
from pprint import pprint

from src.audit_log import init_audit_db
from src.build_index import build_index
from src.config import settings
from src.embeddings import create_embedding_model
from src.llm import create_llm
from src.memory import init_memory_db
from src.observability import configure_langfuse, create_langfuse_handler
from src.orchestrator import build_orchestrator
from src.rag import rag_answer, print_sources, serialize_retrieved_docs
from src.vector_store import load_vector_db


def _ensure_index_exists():
    index_path = Path(settings.vector_db_dir) / "chunks.json"
    if not index_path.exists():
        print("No se encontró índice RAG local. Construyendo índice...")
        build_index(reset=True)


def load_app(use_langfuse: bool = False):
    """Carga índice local, LLM y opcionalmente Langfuse."""
    _ensure_index_exists()
    embedding_model = create_embedding_model(settings.embedding_model_name)
    vector_db = load_vector_db(embedding_model, settings.vector_db_dir)
    llm = create_llm(
        model=settings.llm_model,
        api_key=settings.openai_api_key,
        temperature=settings.temperature,
        max_tokens=settings.max_tokens,
    )

    callbacks = None
    if use_langfuse:
        configure_langfuse(
            settings.langfuse_public_key,
            settings.langfuse_secret_key,
            settings.langfuse_host,
        )
        callbacks = [create_langfuse_handler()]

    orchestrator = build_orchestrator(vector_db, llm, callbacks)
    return vector_db, llm, orchestrator, callbacks


def ask_rag(question: str, use_langfuse: bool = False):
    vector_db, llm, _orchestrator, callbacks = load_app(use_langfuse)
    answer, docs, retrieval_trace = rag_answer(question, vector_db, llm, callbacks=callbacks)
    print("RESPUESTA:")
    print(answer)
    print("\nTRAZA DE RECUPERACIÓN:")
    pprint(retrieval_trace)
    print("\nFUENTES:")
    print_sources(docs)
    return answer, docs, retrieval_trace


def ask_orchestrator(question: str, use_langfuse: bool = False, session_id: str | None = None):
    _vector_db, _llm, orchestrator, _callbacks = load_app(use_langfuse)
    session_id = session_id or settings.default_session_id
    init_memory_db()
    init_audit_db()
    initial_state = {
        "question": question,
        "answer": "",
        "route": "",
        "session_id": session_id,
        "traces": [],
        "retrieved_docs": [],
        "tools_used": [],
        "memory_context": [],
        "mcp_results": {},
    }
    result = orchestrator.invoke(initial_state)

    print("RESPUESTA:")
    print(result.get("answer", ""))
    print("\nDECISIÓN DEL ORQUESTADOR:")
    print(result.get("route", ""))
    print("\nTRAZAS:")
    for trace in result.get("traces", []):
        pprint(trace)
    print("\nDOCUMENTOS RECUPERADOS:")
    for doc in result.get("retrieved_docs", []):
        pprint(doc)
    print("\nHERRAMIENTAS USADAS:")
    print(result.get("tools_used", []))
    return result


def debug_retrieval(question: str, use_langfuse: bool = False):
    vector_db, llm, _orchestrator, callbacks = load_app(use_langfuse)
    _answer, docs, retrieval_trace = rag_answer(question, vector_db, llm, callbacks=callbacks)
    print("TRAZA DE RECUPERACIÓN:")
    pprint(retrieval_trace)
    print("\nDOCUMENTOS RECUPERADOS:")
    for doc in serialize_retrieved_docs(docs):
        pprint(doc)
    return docs, retrieval_trace


if __name__ == "__main__":
    ask_orchestrator("¿Qué día apuntó Emmanuel Matamoros?", use_langfuse=True)
