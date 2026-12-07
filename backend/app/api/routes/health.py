from fastapi import APIRouter

from backend.app.core.config import get_settings
from backend.app.services.angel_one import angel_one_service

router = APIRouter()


@router.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    settings = get_settings()
    return {"status": "ok", "service": settings.app_name}


@router.get("/system/status", tags=["system"])
def system_status() -> dict[str, object]:
    settings = get_settings()
    broker = angel_one_service.status()
    return {
        "app_name": settings.app_name,
        "company_name": settings.company_name,
        "environment": settings.app_env,
        "trading_mode": settings.trading_mode,
        "auto_trading_enabled": settings.auto_trading_enabled,
        "broker_configured": broker["configured"],
        "broker_connected": broker["connected"],
        "live_orders_enabled": False,
    }
