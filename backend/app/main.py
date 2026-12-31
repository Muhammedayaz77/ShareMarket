import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from collections.abc import AsyncIterator
import logging
import json
import time

from fastapi import FastAPI, Request
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.app.api.routes.analysis import router as analysis_router
from backend.app.api.routes.backtest import router as backtest_router
from backend.app.api.routes.broker import router as broker_router
from backend.app.api.routes.health import router as health_router
from backend.app.api.routes.indices import router as indices_router
from backend.app.api.routes.market import router as market_router
from backend.app.api.routes.trading import router as trading_router
from backend.app.core.config import get_settings
from backend.app.db.session import SessionLocal, init_db
from backend.app.services.database_handler import seed_historical_csv_data
from backend.app.services.api_audit_logger import api_audit_logger
from backend.app.core.personal_session import SESSION_COOKIE, validate_session, validate_csrf

settings = get_settings()
logger = logging.getLogger(__name__)


async def _audit_retention_cleanup_loop() -> None:
    """Recheck expiry periodically even when no new API request arrives."""
    while True:
        await asyncio.sleep(900)
        await asyncio.to_thread(api_audit_logger.purge_expired)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    init_db()
    api_audit_logger.purge_expired()
    startup_event = api_audit_logger.request("APPLICATION STARTUP", {"environment": settings.app_env})
    api_audit_logger.response(startup_event, "APPLICATION STARTUP", success=True,
        status_code=200, response={"version": "0.5.0"})
    cleanup_task = asyncio.create_task(_audit_retention_cleanup_loop())
    app.state.historical_seed_status = {"status": "DISABLED"}
    if settings.seed_historical_csv_on_startup:
        with SessionLocal() as db:
            try:
                app.state.historical_seed_status = seed_historical_csv_data(db)
            except Exception:
                db.rollback()
                logger.exception("Could not seed committed historical market data")
                app.state.historical_seed_status = {"status": "FAILED", "candles_imported": 0}
    try:
        yield
    finally:
        cleanup_task.cancel()
        try:
            await cleanup_task
        except asyncio.CancelledError:
            pass
        shutdown_event = api_audit_logger.request("APPLICATION SHUTDOWN", {"environment": settings.app_env})
        api_audit_logger.response(shutdown_event, "APPLICATION SHUTDOWN", success=True,
            status_code=200, response={"message": "Passenger application lifespan stopped"})


app = FastAPI(
    title=settings.app_name,
    version="0.5.0",
    description=f"Personal NSE intraday trading workspace by {settings.company_name}.",
    lifespan=lifespan,
)


@app.middleware("http")
async def require_personal_app_access(request: Request, call_next):
    path = request.url.path
    if path.startswith("/api/") and path not in {"/api/health", "/api/v1/health"}:
        client_environment = request.headers.get("x-sharemarket-client-environment", "").lower()
        if client_environment == "github-preview" and request.method not in {"GET", "HEAD", "OPTIONS"}:
            return JSONResponse(status_code=403, content={"detail": "GitHub preview is read-only. Use the production website for personal session workflows."})
        # MPIN connect and public-IP refresh are the only unauthenticated broker operations.
        public_paths = {
            ("/api/v1/broker/angelone/connect", "POST"),
            ("/api/v1/broker/angelone/network-info", "GET"),
            ("/api/v1/broker/angelone/network-info/refresh", "POST"),
            ("/api/v1/system/client-log", "POST"),
            ("/api/v1/system/diagnostics", "GET"),
        }
        if (path, request.method) not in public_paths:
            try:
                session_valid = validate_session(request.cookies.get(SESSION_COOKIE))
            except RuntimeError as exc:
                return JSONResponse(status_code=503, content={"detail": str(exc)})
            if not session_valid:
                return JSONResponse(status_code=401, content={"detail": "Personal session expired or missing. Connect Angel One using your MPIN."})
            if request.method not in {"GET", "HEAD", "OPTIONS"}:
                if not validate_csrf(request.cookies.get("sharemarket_csrf"), request.headers.get("x-csrf-token")):
                    return JSONResponse(status_code=403, content={"detail": "CSRF validation failed. Refresh the page and try again."})
    return await call_next(request)

# CORS is deliberately restricted to the exact GitHub Pages origin. The app
# continues to use same-origin requests on local and production deployments.
allowed_origins = [
    origin.strip()
    for origin in settings.cors_allowed_origins.split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=[
        "Accept",
        "Content-Type",
        "X-CSRF-Token",
        "X-ShareMarket-Client-Environment",
    ],
    max_age=600,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = REPOSITORY_ROOT / "frontend"
STATIC_DIR = FRONTEND_DIR / "static"

# Serve both asset prefixes. /app-static avoids legacy LiteSpeed /static handling;
# /static remains as a compatibility alias for older cached HTML pages.
app.mount("/app-static", StaticFiles(directory=STATIC_DIR), name="app-static")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/__deployment-check", include_in_schema=False)
def deployment_check():
    """Minimal public fingerprint to verify which application revision is serving traffic."""
    return {
        "build": "repo-served-frontend-20261231-1",
        "static_directory_available": STATIC_DIR.is_dir(),
        "javascript_available": (STATIC_DIR / "js" / "app.js").is_file(),
        "index_available": (FRONTEND_DIR / "index.html").is_file(),
    }
app.include_router(health_router, prefix="/api/v1")
app.include_router(broker_router, prefix="/api/v1")
app.include_router(market_router, prefix="/api/v1")
app.include_router(indices_router, prefix="/api/v1")
app.include_router(analysis_router, prefix="/api/v1")
app.include_router(trading_router, prefix="/api/v1")
app.include_router(backtest_router, prefix="/api/v1")


@app.middleware("http")
async def prevent_stale_dashboard_assets(request: Request, call_next):
    """Do not let browsers/CDNs retain an old dashboard shell or login JavaScript."""
    response = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/app-static/") or request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response


@app.get("/api/health", tags=["system"])
def legacy_health_check() -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name}


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.middleware("http")
async def audit_api_traffic(request: Request, call_next):
    """Capture API request/response/error metadata with credential redaction."""
    if not request.url.path.startswith("/api/") or request.url.path in {"/api/health", "/api/v1/health", "/api/v1/system/logs", "/api/v1/system/client-log"}:
        return await call_next(request)
    operation = f"{request.method} {request.url.path}"
    started = time.perf_counter()
    event_id = api_audit_logger.request(operation, {
        "method": request.method, "path": request.url.path,
        "query": request.url.query, "client": request.client.host if request.client else None,
    })
    try:
        response = await call_next(request)
        body = b"".join([chunk async for chunk in response.body_iterator])
        elapsed = (time.perf_counter() - started) * 1000
        payload: object = None
        content_type = response.headers.get("content-type", "")
        if body and "json" in content_type.lower():
            try:
                payload = json.loads(body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                payload = "[Non-JSON response body]"
        status = response.status_code
        api_audit_logger.response(event_id, operation, success=status < 400,
            status_code=status, response=payload, duration_ms=elapsed)
        if status >= 400:
            api_audit_logger.error(event_id, operation, status_code=status,
                error=payload if payload is not None else f"HTTP {status}", duration_ms=elapsed)
        return Response(content=body, status_code=status, headers=dict(response.headers),
            media_type=response.media_type, background=response.background)
    except Exception as exc:
        elapsed = (time.perf_counter() - started) * 1000
        api_audit_logger.error(event_id, operation,
            error=f"{type(exc).__name__}: {exc}", duration_ms=elapsed)
        raise
