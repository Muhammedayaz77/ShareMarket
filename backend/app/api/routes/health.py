from typing import Literal
from pydantic import BaseModel, Field

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from backend.app.db.session import get_db

from backend.app.core.config import get_settings
from backend.app.services.api_audit_logger import api_audit_logger
from backend.app.services.angel_one import AngelOneService
from backend.app.core.dependencies import get_angel_one_service

router = APIRouter()


@router.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    settings = get_settings()
    return {"status": "ok", "service": settings.app_name}


@router.get("/system/status", tags=["system"])
def system_status(angel_service: AngelOneService = Depends(get_angel_one_service)) -> dict[str, object]:
    settings = get_settings()
    broker = angel_service.status()
    return {
        "app_name": settings.app_name,
        "company_name": settings.company_name,
        "environment": settings.app_env,
        "trading_mode": settings.trading_mode,
        "market_data_mode": settings.market_data_mode,
        "auto_trading_enabled": settings.auto_trading_enabled,
        "broker_configured": broker["configured"],
        "broker_connected": broker["connected"],
        "live_orders_enabled": settings.live_orders_enabled,
        "manual_live_orders_enabled": settings.manual_live_orders_enabled,
        "static_ip_verified": settings.angel_static_ip_verified,
    }


@router.get("/system/settings", tags=["system"])
def system_settings() -> dict[str, object]:
    """Expose safe, non-secret configuration for the personal dashboard."""
    settings = get_settings()
    return {
        "initial_capital_inr": settings.initial_capital_inr,
        "max_capital_inr": settings.max_capital_inr,
        "min_risk_per_trade_inr": settings.min_risk_per_trade_inr,
        "max_risk_per_trade_inr": settings.max_risk_per_trade_inr,
        "daily_loss_limit_inr": settings.daily_loss_limit_inr,
        "max_simultaneous_positions": settings.max_simultaneous_positions,
        "trading_mode": settings.trading_mode,
        "market_data_mode": settings.market_data_mode,
        "auto_trading_enabled": settings.auto_trading_enabled,
        "live_orders_enabled": settings.live_orders_enabled,
        "manual_live_orders_enabled": settings.manual_live_orders_enabled,
        "static_ip_verified": settings.angel_static_ip_verified,
        "live_execution_controls_verified": settings.live_execution_controls_verified,
        "personal_auth_verified": settings.personal_auth_verified,
    }


class FrontendDiagnosticEvent(BaseModel):
    event: Literal[
        "app_boot", "connect_button_clicked", "broker_status_check_failed",
        "mpin_dialog_opened", "mpin_dialog_cancelled", "mpin_submit_started",
        "mpin_login_succeeded", "mpin_login_failed", "frontend_runtime_error",
    ]
    level: Literal["info", "error"] = "info"
    message: str = Field(default="", max_length=300)


@router.post("/system/client-log", include_in_schema=False)
def record_frontend_diagnostic(payload: FrontendDiagnosticEvent, request: Request) -> dict[str, bool]:
    """Accept only allow-listed browser events; never accept credentials or arbitrary payloads."""
    operation = f"FRONTEND {payload.event}"
    event_id = api_audit_logger.request(operation, {
        "level": payload.level,
        "message": payload.message,
        "client": request.client.host if request.client else None,
    })
    if payload.level == "error":
        api_audit_logger.error(event_id, operation, error=payload.message or payload.event)
    else:
        api_audit_logger.response(
            event_id, operation, success=True, status_code=200,
            response={"message": payload.message or payload.event},
        )
    return {"recorded": True}


class LogRetentionUpdate(BaseModel):
    days: int = Field(ge=1, le=30)


@router.get("/system/log-retention", tags=["system"])
def get_log_retention(db: Session = Depends(get_db)) -> dict[str, int]:
    return {"days": api_audit_logger.retention_days(db), "minimum_days": 1, "maximum_days": 30}


@router.put("/system/log-retention", tags=["system"])
def update_log_retention(payload: LogRetentionUpdate, db: Session = Depends(get_db)) -> dict[str, int | str]:
    days = api_audit_logger.set_retention_days(payload.days, db)
    return {"days": days, "message": f"API logs will be retained for {days} days; older records are automatically deleted."}


@router.get("/system/logs", tags=["system"])
def system_api_logs(
    category: Literal["request", "response", "error"] = Query(default="request"),
    limit: int = Query(default=100, ge=1, le=200),
) -> dict[str, object]:
    items = api_audit_logger.records(category, limit)
    return {"category": category, "count": len(items), "items": items}


@router.get("/system/diagnostics", tags=["system"])
def system_diagnostics(
    category: Literal["request", "response", "error"] = Query(default="request"),
    limit: int = Query(default=100, ge=1, le=200),
) -> dict[str, object]:
    """Expose only safe startup and browser diagnostics before MPIN session exists."""
    records = api_audit_logger.records(category, limit)
    safe_items = [
        item for item in records
        if str(item.get("operation", "")).startswith("FRONTEND ")
        or item.get("operation") in {"APPLICATION STARTUP", "APPLICATION SHUTDOWN"}
    ]
    return {"category": category, "count": len(safe_items), "items": safe_items}
