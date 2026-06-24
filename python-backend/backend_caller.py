"""Servidor FastAPI integrado para AI-MA.

Ejecución recomendada desde python-backend:
    uvicorn backend_caller:app --reload --host 0.0.0.0 --port 8000

También se puede ejecutar:
    uvicorn src.api:app --reload --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import sys
from pathlib import Path

# Permite importar el paquete src cuando se ejecuta desde python-backend.
BACKEND_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_ROOT.parent
sys.path.insert(0, str(BACKEND_ROOT))
sys.path.insert(0, str(PROJECT_ROOT))

from src.api import app  # noqa: E402


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend_caller:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
