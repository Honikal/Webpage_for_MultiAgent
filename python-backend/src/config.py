"""Configuración central del proyecto integrado frontend + backend."""

from __future__ import annotations

import os
from pathlib import Path
from dataclasses import dataclass
from dotenv import load_dotenv

# Este archivo está en: Webpage_for_MultiAgent/python-backend/src/config.py
CURRENT_FILE = Path(__file__).resolve()
BACKEND_ROOT = CURRENT_FILE.parents[1]      # python-backend
PROJECT_ROOT = CURRENT_FILE.parents[2]      # Webpage_for_MultiAgent

# Cargar .env desde raíz del proyecto y desde python-backend, si existen.
load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(BACKEND_ROOT / ".env")


def _abs_path(value: str | None, default: str) -> str:
    """Convierte rutas relativas a absolutas desde la raíz del proyecto."""
    raw = value or default
    path = Path(raw)
    if path.is_absolute():
        return str(path)
    return str(PROJECT_ROOT / path)


@dataclass(frozen=True)
class Settings:
    """Variables de configuración usadas por la aplicación."""

    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")
    pdf_folder: str = _abs_path(os.getenv("PDF_FOLDER"), "python-backend/pdfs")
    vector_db_dir: str = _abs_path(os.getenv("VECTOR_DB_DIR"), "python-backend/vector_db_clean")
    embedding_model_name: str = os.getenv(
        "EMBEDDING_MODEL_NAME",
        "local-keyword-search",
    )
    llm_model: str = os.getenv("LLM_MODEL", "gpt-4o-mini")
    temperature: float = float(os.getenv("LLM_TEMPERATURE", "0"))
    max_tokens: int = int(os.getenv("LLM_MAX_TOKENS", "500"))
    chunk_size: int = int(os.getenv("CHUNK_SIZE", "700"))
    chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "100"))

    langfuse_public_key: str | None = os.getenv("LANGFUSE_PUBLIC_KEY")
    langfuse_secret_key: str | None = os.getenv("LANGFUSE_SECRET_KEY")
    langfuse_host: str = os.getenv("LANGFUSE_HOST", "https://us.cloud.langfuse.com")

    api_host: str = os.getenv("API_HOST", "0.0.0.0")
    api_port: int = int(os.getenv("API_PORT", "8000"))

    memory_db_path: str = _abs_path(os.getenv("MEMORY_DB_PATH"), "python-backend/data/memory.db")
    default_session_id: str = os.getenv("DEFAULT_SESSION_ID", "demo-session")

    postgres_host: str = os.getenv("POSTGRES_HOST", "localhost")
    postgres_port: int = int(os.getenv("POSTGRES_PORT", "5432"))
    postgres_db: str = os.getenv("POSTGRES_DB", "multiagent_transactions")
    postgres_user: str = os.getenv("POSTGRES_USER", "multiagent_user")
    postgres_password: str = os.getenv("POSTGRES_PASSWORD", "multiagent_password")

    rag_a_vector_db_dir: str = _abs_path(os.getenv("RAG_A_VECTOR_DB_DIR"), "python-backend/vector_db_rag_a")
    rag_b_vector_db_dir: str = _abs_path(os.getenv("RAG_B_VECTOR_DB_DIR"), "python-backend/vector_db_rag_b")
    langfuse_enabled: bool = os.getenv("LANGFUSE_ENABLED", "true").lower() in {"1", "true", "yes", "on"}


settings = Settings()
