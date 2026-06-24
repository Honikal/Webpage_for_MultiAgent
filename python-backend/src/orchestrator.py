"""Orquestador con LangGraph para decidir entre agentes y herramientas."""

from __future__ import annotations

from typing import Any

from langgraph.graph import END, StateGraph

from src.agent_state import AgentState
from src.agent_contracts import get_contract
from src.audit_log import log_tool_call
from src.memory import get_recent_interactions, search_history
from src.rag import rag_answer, serialize_retrieved_docs
from src.summarizer_agent import summarize_session
from src.transaction_agent import handle_transaction_question
from src.web_search_agent import answer_from_web


def _get_list(state: AgentState, key: str) -> list:
    value = state.get(key, [])
    return list(value) if value else []


def _append_trace(state: AgentState, trace: dict[str, Any]) -> list[dict[str, Any]]:
    traces = _get_list(state, "traces")
    traces.append(trace)
    return traces


def _append_tool(state: AgentState, tool_name: str) -> list[str]:
    tools_used = _get_list(state, "tools_used")
    tools_used.append(tool_name)
    return tools_used


def router_node_factory(llm):
    """Crea el nodo router que decide el agente/herramienta a utilizar."""

    def router_node(state: AgentState):
        question = state["question"]
        prompt = f"""
Decidí qué agente debe usar el sistema.

Opciones válidas:
RAG: preguntas sobre apuntes, clases, semanas, documentos, autores, fechas de apuntes o contenido del curso.
WEB: solo si el usuario pide explícitamente buscar en internet, web, Google, noticias actuales o información externa.
TRANSACTION: preguntas sobre transacciones, clientes, cuentas, fraude, riesgo, movimientos sospechosos o casos de revisión.
MEMORY: preguntas sobre lo que el usuario preguntó antes, historial, sesiones anteriores o comparaciones con preguntas previas.
SUMMARY: cuando el usuario pide resumir la conversación, la sesión o respuestas largas.
DIRECT: preguntas generales que no necesitan documentos, web, memoria ni transacciones.

Reglas estrictas:
- No elijas WEB si el usuario no pidió explícitamente internet/web/Google/búsqueda externa.
- Si hay duda entre RAG y DIRECT, elegí RAG.
- Si hay datos sensibles o transacciones, elegí TRANSACTION.
- Respondé solamente una palabra: RAG, WEB, TRANSACTION, MEMORY, SUMMARY o DIRECT.

Pregunta:
{question}
"""
        decision = llm.invoke(prompt).content.strip().upper()
        if decision not in {"RAG", "WEB", "TRANSACTION", "MEMORY", "SUMMARY", "DIRECT"}:
            decision = "DIRECT"

        traces = _append_trace(
            state,
            {
                "step": "router",
                "agent_contract": get_contract("orchestrator"),
                "decision": decision,
                "question": question,
            },
        )
        log_tool_call(
            session_id=state.get("session_id"),
            agent_name="OrchestratorAgent",
            tool_name="router_llm",
            justification="Clasificación de la consulta para seleccionar agente.",
            input_data={"question": question},
            output_data={"decision": decision},
        )
        print(f"Orchestrator decidió: {decision}")
        return {"route": decision, "traces": traces}

    return router_node


def rag_node_factory(vector_db, llm, callbacks: list | None = None):
    def rag_node(state: AgentState):
        answer, docs, retrieval_trace = rag_answer(
            question=state["question"], vector_db=vector_db, llm=llm, callbacks=callbacks
        )
        traces = _append_trace(
            state,
            {
                "step": "rag_agent",
                "agent_contract": get_contract("rag"),
                "retrieval": retrieval_trace,
            },
        )
        serialized_docs = serialize_retrieved_docs(docs)
        log_tool_call(
            session_id=state.get("session_id"),
            agent_name="NotesRAGAgent",
            tool_name="rag_tool",
            justification="Recuperar fragmentos relevantes de apuntes del curso.",
            input_data={"question": state["question"]},
            output_data={"retrieved_docs": serialized_docs, "retrieval_trace": retrieval_trace},
        )
        tools_used = _append_tool(state, "RAG_TOOL")
        return {
            "answer": answer,
            "retrieved_docs": serialized_docs,
            "traces": traces,
            "tools_used": tools_used,
        }

    return rag_node


def direct_node_factory(llm, callbacks: list | None = None):
    def direct_node(state: AgentState):
        prompt = f"""
Respondé de forma breve y clara.
No inventes información.
No uses internet.

Pregunta:
{state['question']}
"""
        config = {"callbacks": callbacks} if callbacks else None
        response = llm.invoke(prompt, config=config)
        traces = _append_trace(state, {"step": "direct_agent", "message": "Respuesta directa sin herramientas externas."})
        log_tool_call(
            session_id=state.get("session_id"),
            agent_name="DirectLLMAgent",
            tool_name="llm_direct",
            justification="Responder pregunta general sin herramientas externas.",
            input_data={"question": state["question"]},
            output_data={"answer_preview": response.content[:500]},
        )
        tools_used = _append_tool(state, "LLM_DIRECT")
        return {"answer": response.content, "traces": traces, "tools_used": tools_used}

    return direct_node


def web_node_factory(llm, callbacks: list | None = None):
    def web_node(state: AgentState):
        answer, web_result, web_trace = answer_from_web(state["question"], llm)
        traces = _append_trace(
            state,
            {
                "step": "web_agent",
                "agent_contract": get_contract("web"),
                "message": "Web Search seleccionado porque el usuario lo pidió explícitamente.",
                "web_trace": web_trace,
            },
        )
        log_tool_call(
            session_id=state.get("session_id"),
            agent_name="WebSearchAgent",
            tool_name="web_search_tool",
            justification="El usuario solicitó explícitamente búsqueda web.",
            input_data={"question": state["question"]},
            output_data=web_result,
            status="success" if not web_result.get("error") else "error",
        )
        tools_used = _append_tool(state, "WEB_SEARCH_TOOL")
        return {
            "answer": answer,
            "traces": traces,
            "tools_used": tools_used,
            "retrieved_docs": [],
        }

    return web_node


def transaction_node_factory(llm):
    def transaction_node(state: AgentState):
        answer, mcp_result, trace = handle_transaction_question(state["question"], llm)
        traces = _append_trace(
            state,
            {
                "step": "transaction_agent",
                "agent_contract": get_contract("transaction"),
                "mcp_call": trace,
            },
        )
        log_tool_call(
            session_id=state.get("session_id"),
            agent_name="TransactionAgent",
            tool_name=mcp_result.get("tool", "unknown"),
            justification=trace.get("justification", "Consulta transaccional solicitada por el usuario."),
            input_data={"question": state["question"]},
            output_data=mcp_result,
            status="success" if "error" not in str(mcp_result.get("result", "")).lower() else "error",
        )
        tools_used = _append_tool(state, f"MCP_TRANSACTION_TOOL:{mcp_result.get('tool', 'unknown')}")
        return {
            "answer": answer,
            "mcp_results": mcp_result,
            "traces": traces,
            "tools_used": tools_used,
            "retrieved_docs": [],
        }

    return transaction_node


def memory_node_factory(llm):
    def memory_node(state: AgentState):
        session_id = state.get("session_id", "demo-session")
        question = state["question"]
        recent = get_recent_interactions(session_id, limit=6)
        history = search_history(question, session_id=session_id, limit=5)
        prompt = f"""
Respondé usando la memoria recuperada.
Si no hay memoria suficiente, indicá que no se encontró información previa.

Pregunta actual:
{question}

Memoria temporal reciente:
{recent}

Memoria histórica encontrada:
{history}
"""
        response = llm.invoke(prompt)
        traces = _append_trace(
            state,
            {
                "step": "memory_agent",
                "agent_contract": get_contract("memory"),
                "recent_items": len(recent),
                "history_items": len(history),
            },
        )
        log_tool_call(
            session_id=session_id,
            agent_name="MemoryAgent",
            tool_name="memory_tool",
            justification="Consultar memoria temporal e histórica para responder seguimiento.",
            input_data={"question": question},
            output_data={"recent_items": len(recent), "history_items": len(history)},
        )
        tools_used = _append_tool(state, "MEMORY_TOOL")
        return {
            "answer": response.content,
            "memory_context": recent + history,
            "traces": traces,
            "tools_used": tools_used,
        }

    return memory_node


def summary_node_factory(llm):
    def summary_node(state: AgentState):
        session_id = state.get("session_id", "demo-session")
        answer = summarize_session(session_id, llm, limit=10)
        traces = _append_trace(
            state,
            {
                "step": "summarizer_agent",
                "agent_contract": get_contract("summarizer"),
                "session_id": session_id,
            },
        )
        log_tool_call(
            session_id=session_id,
            agent_name="SummarizerAgent",
            tool_name="summarizer_agent",
            justification="Resumir la sesión actual usando memoria guardada.",
            input_data={"session_id": session_id},
            output_data={"summary_preview": answer[:500]},
        )
        tools_used = _append_tool(state, "SUMMARIZER_AGENT")
        return {"answer": answer, "traces": traces, "tools_used": tools_used}

    return summary_node


def route_decision(state: AgentState) -> str:
    route = state["route"]
    if route == "RAG":
        return "rag"
    if route == "WEB":
        return "web"
    if route == "TRANSACTION":
        return "transaction"
    if route == "MEMORY":
        return "memory"
    if route == "SUMMARY":
        return "summary"
    return "direct"


def build_orchestrator(vector_db, llm, callbacks: list | None = None):
    graph = StateGraph(AgentState)
    graph.add_node("router", router_node_factory(llm))
    graph.add_node("rag", rag_node_factory(vector_db, llm, callbacks))
    graph.add_node("direct", direct_node_factory(llm, callbacks))
    graph.add_node("web", web_node_factory(llm, callbacks))
    graph.add_node("transaction", transaction_node_factory(llm))
    graph.add_node("memory", memory_node_factory(llm))
    graph.add_node("summary", summary_node_factory(llm))

    graph.set_entry_point("router")
    graph.add_conditional_edges(
        "router",
        route_decision,
        {
            "rag": "rag",
            "web": "web",
            "transaction": "transaction",
            "memory": "memory",
            "summary": "summary",
            "direct": "direct",
        },
    )
    for node in ["rag", "web", "transaction", "memory", "summary", "direct"]:
        graph.add_edge(node, END)
    return graph.compile()
