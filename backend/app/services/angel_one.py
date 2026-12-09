from __future__ import annotations

from datetime import datetime
from threading import RLock, Thread
import time
from typing import Any

import pyotp
from SmartApi import SmartConnect
from SmartApi.smartWebSocketV2 import SmartWebSocketV2

from backend.app.core.config import get_settings
from backend.app.services.candle_aggregator import candle_aggregator


class AngelOneNotConfiguredError(RuntimeError):
    pass


class AngelOneService:
    """Small server-side SmartAPI adapter. No broker tokens are sent to the browser."""

    def __init__(self) -> None:
        self._client: Any | None = None
        self._profile: dict[str, Any] | None = None
        self._connected_at: datetime | None = None
        self._jwt_token: str | None = None
        self._feed_token: str | None = None
        self._websocket: Any | None = None
        self._stream_thread: Thread | None = None
        self._latest_ticks: dict[str, Any] = {}
        self._stream_error: str | None = None
        self._last_historical_request_at: float = 0.0
        self._lock = RLock()

    def status(self) -> dict[str, Any]:
        settings = get_settings()
        return {
            "configured": settings.angel_credentials_configured,
            "connected": self._client is not None,
            "connected_at": self._connected_at.isoformat() if self._connected_at else None,
            "client_name": self._profile.get("name") if self._profile else None,
            "streaming": bool(self._stream_thread and self._stream_thread.is_alive()),
            "stream_error": self._stream_error,
            "candle_aggregator_error": candle_aggregator.last_error,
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
            self._jwt_token = session["data"]["jwtToken"]
            self._feed_token = session["data"]["feedToken"]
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

    def start_stream(self, token_list: list[dict[str, Any]], mode: int = 2) -> dict[str, Any]:
        if mode not in {1, 2, 3}:
            raise ValueError("WebSocket mode must be 1 (LTP), 2 (Quote) or 3 (Snap Quote).")
        if not token_list:
            raise ValueError("At least one token group is required.")
        total_tokens = sum(len(group.get("tokens", [])) for group in token_list)
        if total_tokens < 1 or total_tokens > 1000:
            raise ValueError("A stream session must subscribe to between 1 and 1000 tokens.")

        with self._lock:
            if self._jwt_token is None or self._feed_token is None:
                raise RuntimeError("Connect Angel One before starting the live stream.")
            if self._stream_thread and self._stream_thread.is_alive():
                raise RuntimeError("A market-data stream is already running.")

            settings = get_settings()
            websocket = SmartWebSocketV2(
                self._jwt_token, settings.angel_api_key,
                settings.angel_client_code, self._feed_token,
            )
            self._websocket = websocket
            self._stream_error = None
            correlation_id = "HTGSTRM01"

            def on_open(wsapp: Any) -> None:
                websocket.subscribe(correlation_id, mode, token_list)

            def on_data(wsapp: Any, message: Any) -> None:
                if isinstance(message, dict):
                    token = str(message.get("token", "unknown"))
                    self._latest_ticks[token] = message
                    candle_aggregator.process_tick(message)

            def on_error(wsapp: Any, error: Any) -> None:
                self._stream_error = str(error)

            websocket.on_open = on_open
            websocket.on_data = on_data
            websocket.on_error = on_error
            websocket.on_close = lambda wsapp: None

            def run_socket() -> None:
                try:
                    websocket.connect()
                except Exception as exc:
                    self._stream_error = str(exc)

            self._stream_thread = Thread(target=run_socket, name="angel-one-market-stream", daemon=True)
            self._stream_thread.start()
            return {"started": True, "subscribed_tokens": total_tokens, "mode": mode}

    def latest_ticks(self) -> dict[str, Any]:
        return {
            "ticks": list(self._latest_ticks.values()),
            "streaming": bool(self._stream_thread and self._stream_thread.is_alive()),
            "stream_error": self._stream_error,
        }

    def stop_stream(self) -> dict[str, bool]:
        with self._lock:
            if self._websocket is not None:
                self._websocket.close_connection()
            return {"stopped": True}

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

    
    def place_order(self, order_params: dict[str, Any]) -> dict[str, Any]:
        response = self._require_client().placeOrder(order_params)
        if isinstance(response, dict):
            if not response.get("status"):
                raise RuntimeError(response.get("message", "Angel One rejected the order request."))
            data = response.get("data") or {}
            order_id = data.get("orderid") or data.get("order_id")
            if not order_id:
                raise RuntimeError("Angel One response did not include an order ID.")
            return {"order_id": str(order_id), "response": response}
        if isinstance(response, str) and response.strip():
            return {"order_id": response.strip(), "response": {"raw": response}}
        raise RuntimeError("Angel One did not confirm an order ID.")

    def order_book(self) -> dict[str, Any]:
        response = self._require_client().orderBook()
        if not isinstance(response, dict) or not response.get("status"):
            raise RuntimeError("Angel One order-book verification failed.")
        return response


angel_one_service = AngelOneService()
