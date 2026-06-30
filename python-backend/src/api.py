"""API FastAPI para conectar el frontend con el orquestador.

Ejecución:
    uvicorn src.api:app --reload --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from src.config import settings
from src.agent_contracts import list_contracts
from src.audit_log import get_recent_tool_calls, init_audit_db
from src.main import load_app
from src.memory import init_memory_db, save_interaction
from src.observability import configure_langfuse, record_langfuse_trace


class AskRequest(BaseModel):
    question: str
    session_id: str | None = None
    use_langfuse: bool = False


class AskResponse(BaseModel):
    answer: str
    route: str
    traces: list[dict[str, Any]] = []
    retrieved_docs: list[dict[str, Any]] = []
    # Alias para compatibilidad con el frontend anterior
    sources: list[dict[str, Any]] = []
    tools_used: list[str] = []
    memory_context: list[dict[str, Any]] = []
    mcp_results: dict[str, Any] | None = None
    session_id: str


app = FastAPI(title="Sistema Multiagente IA")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_event():
    init_memory_db()
    init_audit_db()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/agent-contracts")
def agent_contracts():
    return {"contracts": list_contracts()}


@app.get("/audit-logs")
def audit_logs(session_id: str | None = None, limit: int = 20):
    return {"logs": get_recent_tool_calls(session_id=session_id, limit=limit)}


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest):
    session_id = request.session_id or settings.default_session_id
    langfuse_requested = request.use_langfuse or settings.langfuse_enabled
    langfuse_ready = configure_langfuse(settings.langfuse_public_key, settings.langfuse_secret_key, settings.langfuse_host)
    _vector_db, _llm, orchestrator, _callbacks = load_app(langfuse_requested and langfuse_ready)

    initial_state = {
        "question": request.question,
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
    save_interaction(
        session_id=session_id,
        question=request.question,
        answer=result.get("answer", ""),
        route=result.get("route", ""),
        tools_used=result.get("tools_used", []),
    )

    if langfuse_requested and langfuse_ready:
        record_langfuse_trace(
            name="assistant-question",
            session_id=session_id,
            question=request.question,
            result=result,
            metadata={"endpoint": "/ask", "source": "FastAPI"},
        )

    return AskResponse(
        answer=result.get("answer", ""),
        route=result.get("route", ""),
        traces=result.get("traces", []),
        retrieved_docs=result.get("retrieved_docs", []),
        sources=[{"content": doc.get("content_preview", ""), "metadata": {"file_name": doc.get("file_name", ""), "page": doc.get("page", "")}} for doc in result.get("retrieved_docs", [])],
        tools_used=result.get("tools_used", []),
        memory_context=result.get("memory_context", []),
        mcp_results=result.get("mcp_results", {}),
        session_id=session_id,
    )
