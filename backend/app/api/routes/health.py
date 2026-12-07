from fastapi import APIRouter
from backend.app.core.config import get_settings

router = APIRouter()


@router.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "AyazTradingSystem"}


@router.get("/system/status", tags=["system"])
def system_status() -> dict[str, object]:
    settings = get_settings()
    return {
        "app_name": settings.app_name,
        "environment": settings.app_env,
        "trading_mode": settings.trading_mode,
        "auto_trading_enabled": settings.auto_trading_enabled,
        "broker_connected": False,
        "live_orders_enabled": False,
    }
