from contextlib import asynccontextmanager
from pathlib import Path
from collections.abc import AsyncIterator
import logging

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.app.api.routes.analysis import router as analysis_router
from backend.app.api.routes.backtest import router as backtest_router
from backend.app.api.routes.broker import router as broker_router
from backend.app.api.routes.health import router as health_router
from backend.app.api.routes.market import router as market_router
from backend.app.api.routes.trading import router as trading_router
from backend.app.core.config import get_settings
from backend.app.db.session import SessionLocal, init_db
from backend.app.services.database_handler import seed_historical_csv_data

settings = get_settings()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    init_db()
    # Committed CSV snapshots are loaded into the configured SQL database once.
    with SessionLocal() as db:
        try:
            app.state.historical_seed_status = seed_historical_csv_data(db)
        except Exception:
            db.rollback()
            logger.exception("Could not seed committed historical market data")
            app.state.historical_seed_status = {"status": "FAILED", "candles_imported": 0}
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.4.0",
    description=f"Personal NSE intraday trading workspace by {settings.company_name}.",
    lifespan=lifespan,
)

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = REPOSITORY_ROOT / "frontend"
STATIC_DIR = FRONTEND_DIR / "static"

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.include_router(health_router, prefix="/api/v1")
app.include_router(broker_router, prefix="/api/v1")
app.include_router(market_router, prefix="/api/v1")
app.include_router(analysis_router, prefix="/api/v1")
app.include_router(trading_router, prefix="/api/v1")
app.include_router(backtest_router, prefix="/api/v1")


@app.get("/api/health", tags=["system"])
def legacy_health_check() -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name}


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(FRONTEND_DIR / "index.html")
