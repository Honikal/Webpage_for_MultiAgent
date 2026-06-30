# Cómo correr esta versión sin Docker y sin Chroma

Esta versión fue ajustada para correr en Windows/Python 3.13 sin instalar Docker, Chroma ni sentence-transformers.

## 1. Backend

```powershell
cd python-backend
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m src.build_index
python -m uvicorn src.api:app --reload --host 0.0.0.0 --port 8000
```

Abrir:

```text
http://localhost:8000/docs
```

## 2. Frontend

En otra terminal, desde la raíz:

```powershell
npm install
npm run dev
```

Abrir:

```text
http://localhost:3000
```

## 3. PDFs

La ruta recomendada es:

```text
python-backend/pdfs
```

Coloca ahí los apuntes PDF y vuelve a ejecutar:

```powershell
python -m src.build_index
```

Si no hay PDFs, el sistema crea un índice demo para que la aplicación no se caiga.

## 4. Langfuse

En `.env` coloca:

```env
LANGFUSE_ENABLED=true
LANGFUSE_PUBLIC_KEY=...
LANGFUSE_SECRET_KEY=...
LANGFUSE_HOST=https://us.cloud.langfuse.com
```

El frontend envía `use_langfuse: true` y el backend registra una traza manual por cada llamada a `/ask`, además de intentar usar el callback de LangChain.

## 5. Pruebas rápidas

- `¿Qué es descenso de gradiente?`
- `¿Qué día apuntó Emmanuel Matamoros?`
- `Busca en internet noticias recientes sobre inteligencia artificial`
- `Muéstrame transacciones sospechosas recientes`
- `Dame el resumen de riesgo del cliente 3`
- `¿Qué pregunté anteriormente sobre descenso?`
- `Resume esta sesión`
