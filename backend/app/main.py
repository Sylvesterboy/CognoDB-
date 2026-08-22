from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .db import close_driver, health_check
from .routers import packages, risk


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    close_driver()


app = FastAPI(
    title="DepGraph — Software Supply Chain Risk Explorer",
    description="A graph-database-backed explorer for npm dependency, "
                 "maintainer, and vulnerability exposure, built on CognoDB.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(risk.router)
app.include_router(packages.router)


@app.get("/api/health", tags=["meta"])
def health():
    """Used by the frontend to show a friendly banner instead of a broken
    UI if CognoDB is unreachable (e.g. a paused free-tier instance)."""
    ok = health_check()
    return {"status": "ok" if ok else "unreachable"}


# Set-ExecutionPolicy -Scope Process Bypass
# .\.venv\Scripts\Activate.ps1