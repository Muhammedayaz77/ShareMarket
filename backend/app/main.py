from fastapi import FastAPI
from fastapi.responses import FileResponse
from pathlib import Path

from backend.app.api.routes.health import router as health_router
from backend.app.core.config import get_settings

settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0")

app.include_router(health_router, prefix="/api/v1")


@app.get("/api/health", tags=["system"])
def legacy_health_check() -> dict[str, str]:
    """Simple health path for local checks and hosting diagnostics."""
    return {"status": "ok", "service": settings.app_name}


@app.get("/", include_in_schema=False)
def dashboard():
    index_file = Path(__file__).resolve().parents[2] / "frontend" / "index.html"
    return FileResponse(index_file)
