from __future__ import annotations

from datetime import datetime
from threading import RLock
from typing import Any

import pyotp
from SmartApi import SmartConnect

from backend.app.core.config import get_settings


class AngelOneNotConfiguredError(RuntimeError):
    pass


class AngelOneService:
    """Small server-side SmartAPI adapter. No broker tokens are sent to the browser."""

    def __init__(self) -> None:
        self._client: Any | None = None
        self._profile: dict[str, Any] | None = None
        self._connected_at: datetime | None = None
        self._lock = RLock()

    def status(self) -> dict[str, Any]:
        settings = get_settings()
        return {
            "configured": settings.angel_credentials_configured,
            "connected": self._client is not None,
            "connected_at": self._connected_at.isoformat() if self._connected_at else None,
            "client_name": self._profile.get("name") if self._profile else None,
        }

    def connect(self) -> dict[str, Any]:
        settings = get_settings()
        if not settings.angel_credentials_configured:
            raise AngelOneNotConfiguredError(
                "Angel One credentials are not configured. Add API key, client code, PIN and TOTP seed to your local .env file."
            )

        with self._lock:
            client = SmartConnect(api_key=settings.angel_api_key)
            current_totp = pyotp.TOTP(settings.angel_totp_secret).now()
            session = client.generateSession(
                settings.angel_client_code,
                settings.angel_pin,
                current_totp,
            )
            if not isinstance(session, dict) or not session.get("status"):
                message = session.get("message", "Angel One authentication failed") if isinstance(session, dict) else "Invalid Angel One response"
                raise RuntimeError(message)

            profile_response = client.getProfile(session["data"]["refreshToken"])
            if not isinstance(profile_response, dict) or not profile_response.get("status"):
                raise RuntimeError("Angel One login succeeded but profile verification failed.")

            self._client = client
            self._profile = profile_response.get("data") or {}
            self._connected_at = datetime.now().astimezone()
            return {
                "connected": True,
                "client_name": self._profile.get("name"),
                "exchanges": self._profile.get("exchanges"),
                "products": self._profile.get("products"),
            }

    def _require_client(self) -> Any:
        if self._client is None:
            raise RuntimeError("Connect Angel One before requesting market data.")
        return self._client

    def market_quote(self, mode: str, exchange_tokens: dict[str, list[str]]) -> dict[str, Any]:
        if mode not in {"LTP", "OHLC", "FULL"}:
            raise ValueError("mode must be LTP, OHLC or FULL.")
        if not exchange_tokens or any(not tokens for tokens in exchange_tokens.values()):
            raise ValueError("At least one exchange and symbol token is required.")
        response = self._require_client().getMarketData(mode, exchange_tokens)
        if not isinstance(response, dict) or not response.get("status"):
            raise RuntimeError("Angel One market quote request failed.")
        return response

    def historical_candles(self, params: dict[str, str]) -> dict[str, Any]:
        response = self._require_client().getCandleData(params)
        if not isinstance(response, dict) or not response.get("status"):
            raise RuntimeError("Angel One historical candle request failed.")
        return response


angel_one_service = AngelOneService()
