# Matriz de cumplimiento - Segunda entrega

| Requisito | Estado | Evidencia en código |
|---|---:|---|
| Correcciones primera entrega | Implementado | `src/text_cleaning.py`, `src/rag.py`, `src/orchestrator.py` |
| LLM limitado | Implementado | `src/llm.py`, `LLM_MAX_TOKENS` en `.env.example` |
| RAG sobre apuntes | Implementado | `src/rag.py`, `src/build_index.py` |
| Dos estrategias RAG | Implementado | `src/rag_evaluation.py`, `vector_db_rag_a`, `vector_db_rag_b` |
| Comparación experimental RAG | Implementado | `evaluation/test_questions.csv`, salida `evaluation/rag_comparison.csv` |
| Orquestador mejorado | Implementado | `src/orchestrator.py` |
| Contratos A2A formales | Implementado | `src/agent_contracts.py`, endpoint `/agent-contracts` |
| Web Search controlado | Implementado | `src/web_search_agent.py`; solo por solicitud explícita |
| Agente Resumidor | Implementado | `src/summarizer_agent.py` |
| Agente Transaccional | Implementado | `src/transaction_agent.py` |
| MCP Server | Implementado | `src/mcp_server/server.py` |
| Base transaccional en Docker | Implementado | `docker-compose.yml`, `db/schema.sql`, `db/seed.sql` |
| Reglas de seguridad MCP | Implementado | `src/transaction_db.py`, `src/transaction_agent.py` |
| Memoria temporal | Implementado | `src/memory.py`, `get_recent_interactions()` |
| Memoria histórica persistente | Implementado | `src/memory.py`, SQLite `data/memory.db` |
| Registro de llamadas | Implementado | `src/audit_log.py`, endpoint `/audit-logs` |
| Observabilidad Langfuse | Implementado parcialmente/opcional | `src/observability.py`, `use_langfuse=True` |
| Frontend con trazas | Implementado en ZIP frontend previo | `Webpage_for_MultiAgent_con_debug.zip` |
| Informe final IEEE | Borrador agregado | `docs/final_report_ieee.tex` |
