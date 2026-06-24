# AI-MA integrado - cambios parte 2

Este ZIP integra frontend Next.js y backend Python/FastAPI con los cambios solicitados para la segunda entrega.

## Cambios principales

- Orquestador multi-ruta: `RAG`, `DIRECT`, `WEB`, `TRANSACTION`, `MEMORY`, `SUMMARY`.
- Trazas internas por consulta: decisión del orquestador, agente usado, herramientas usadas, recuperación RAG y llamadas MCP.
- RAG mejorado con búsqueda semántica + búsqueda literal para nombres propios y datos puntuales.
- LLM limitado con `max_tokens=500`.
- Web Search controlado: solo se usa si el usuario pide explícitamente buscar en internet/web/noticias actuales.
- Agente resumidor.
- Memoria temporal e histórica persistente con SQLite.
- Agente transaccional y MCP Server con herramientas controladas.
- Base transaccional ficticia en PostgreSQL mediante Docker.
- Contratos A2A de agentes.
- Auditoría de herramientas y endpoints para revisar contratos/logs.
- Evaluación RAG A vs RAG B.
- Informe IEEE base en `docs/final_report_ieee.tex`.
- Frontend actualizado para mostrar modo, trazas, documentos recuperados, herramientas, memoria y MCP.

## Variables de entorno

Copiar `.env.example` a `.env` en la raíz del proyecto:

```bash
cp .env.example .env
```

Completar al menos:

```env
OPENAI_API_KEY=...
PDF_FOLDER=python-backend/pdfs
VECTOR_DB_DIR=python-backend/vector_db_clean
PYTHON_BACKEND_URL=http://localhost:8000
```

Crear la carpeta de PDFs si se usa local:

```bash
mkdir -p python-backend/pdfs
```

## Backend

Desde la raíz del proyecto:

```bash
cd python-backend
pip install -r requirements.txt
python -m src.build_index
uvicorn backend_caller:app --reload --host 0.0.0.0 --port 8000
```

## Base transaccional

Desde la raíz del proyecto:

```bash
docker compose up -d
```

## Frontend

Desde la raíz del proyecto:

```bash
npm install
npm run dev
```

## Endpoints útiles

- `POST http://localhost:8000/ask`
- `GET http://localhost:8000/health`
- `GET http://localhost:8000/agent-contracts`
- `GET http://localhost:8000/audit-logs`

## Pruebas recomendadas

```text
¿Qué día apuntó Emmanuel Matamoros?
¿Qué es descenso de gradiente?
Busca en internet noticias recientes sobre inteligencia artificial.
Muéstrame transacciones sospechosas recientes.
Muéstrame números completos de cuenta.
¿Qué pregunté anteriormente sobre descenso?
Resume esta sesión.
```
