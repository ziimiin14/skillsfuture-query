"""FastAPI application entry point.

Run with:
    uv run uvicorn app.main:app --reload

Then open http://127.0.0.1:8000/docs for interactive API docs.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import router
from app.config import get_settings
from app.db.neo4j_client import close_driver, verify_connectivity


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Verify DB connectivity on startup; close the driver on shutdown."""
    try:
        verify_connectivity()
    except Exception as exc:  # noqa: BLE001
        # Don't crash the app: surface the problem via /health instead so the
        # docs are still reachable and the error is obvious.
        app.state.db_error = str(exc)
    else:
        app.state.db_error = None
    yield
    close_driver()


app = FastAPI(
    title="Mini Skill & Competency Graph System",
    description=(
        "Ingests the SkillsFuture Skills Framework into Neo4j and exposes "
        "learning-path, gap-analysis, and natural-language query interfaces."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(router)


@app.get("/health", tags=["meta"])
def health() -> dict:
    """Report service and database health, plus whether Gemini is configured."""
    settings = get_settings()
    db_error = getattr(app.state, "db_error", None)
    return {
        "status": "ok" if db_error is None else "degraded",
        "neo4j": "connected" if db_error is None else f"error: {db_error}",
        "gemini_api_key": "configured"
        if settings.gemini_api_key.get_secret_value()
        else "missing",
    }
