from __future__ import annotations

from datetime import datetime, timezone
from threading import RLock, Thread
from typing import Any

import pyotp
from SmartApi import SmartConnect
from SmartApi.smartWebSocketV2 import SmartWebSocketV2

from backend.app.core.config import get_settings
from backend.app.services.candle_aggregator import candle_aggregator
from backend.app.services.api_audit_logger import api_audit_logger


class AngelOneNotConfiguredError(RuntimeError):
    pass


class AngelOneService:
    """Server-side SmartAPI adapter. Broker tokens never leave the backend."""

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
        self._stream_connected = False
        self._stream_started_at: datetime | None = None
        self._last_tick_at: datetime | None = None
        self._subscribed_tokens: list[str] = []
        self._stream_mode: int | None = None
        self._lock = RLock()

    def status(self) -> dict[str, Any]:
        settings = get_settings()
        with self._lock:
            return {
                "configured": settings.angel_credentials_configured,
                "configured_fields": {
                    "api_key": bool(settings.angel_api_key),
                    "client_code": bool(settings.angel_client_code),
                    "totp_secret": bool(settings.angel_totp_secret),
                },
                "connected": self._client is not None,
                "connected_at": self._connected_at.isoformat() if self._connected_at else None,
                "client_name": self._profile.get("name") if self._profile else None,
                "stream_state": self._stream_state(),
                "stream_connected": self._stream_connected,
                "streaming": bool(self._stream_thread and self._stream_thread.is_alive()),
                "stream_started_at": self._stream_started_at.isoformat() if self._stream_started_at else None,
                "last_tick_at": self._last_tick_at.isoformat() if self._last_tick_at else None,
                "subscribed_tokens": len(self._subscribed_tokens),
                "stream_mode": self._stream_mode,
                "stream_error": self._stream_error,
                "candle_aggregator_error": candle_aggregator.last_error,
            }

    def _stream_state(self) -> str:
        if self._stream_error:
            return "ERROR"
        if self._stream_connected:
            return "CONNECTED"
        if self._stream_thread and self._stream_thread.is_alive():
            return "CONNECTING"
        return "DISCONNECTED"

    def connect(self, pin: str) -> dict[str, Any]:
        settings = get_settings()
        if not settings.angel_credentials_configured:
            raise AngelOneNotConfiguredError(
                "Angel One API key, client code and TOTP seed must be configured in the backend environment."
            )

        if not pin or not pin.isdigit() or len(pin) < 4 or len(pin) > 6:
            raise ValueError("Enter the valid Angel One PIN (4 to 6 digits).")

        with self._lock:
            client = SmartConnect(api_key=settings.angel_api_key)
            current_totp = pyotp.TOTP(settings.angel_totp_secret).now()
            event_id = api_audit_logger.request("generateSession", {
                "client_code": settings.angel_client_code,
                "pin": pin,
                "totp": current_totp,
            })
            started = datetime.now(timezone.utc)
            try:
                session = client.generateSession(
                    settings.angel_client_code, pin, current_totp
                )
                api_audit_logger.response(
                    event_id,
                    "generateSession",
                    success=bool(isinstance(session, dict) and session.get("status")),
                    response=session,
                    duration_ms=(datetime.now(timezone.utc) - started).total_seconds() * 1000,
                )
            except Exception as exc:
                api_audit_logger.response(
                    event_id, "generateSession", success=False, error=str(exc),
                    duration_ms=(datetime.now(timezone.utc) - started).total_seconds() * 1000,
                )
                raise

            if not isinstance(session, dict) or not session.get("status"):
                message = session.get("message", "Angel One authentication failed") if isinstance(session, dict) else "Invalid Angel One response"
                raise RuntimeError(message)

            session_data = session.get("data") or {}
            refresh_token = session_data.get("refreshToken")
            jwt_token = session_data.get("jwtToken")
            feed_token = session_data.get("feedToken")
            if not all((refresh_token, jwt_token, feed_token)):
                raise RuntimeError("Angel One login response is missing required session tokens.")

            event_id = api_audit_logger.request("getProfile", {"refresh_token": refresh_token})
            started = datetime.now(timezone.utc)
            try:
                event_id = api_audit_logger.request("getProfile", {"refresh_token": refresh_token})
            started = datetime.now(timezone.utc)
            try:
                profile_response = client.getProfile(refresh_token)
                api_audit_logger.response(event_id, "getProfile",
                    success=bool(isinstance(profile_response, dict) and profile_response.get("status")),
                    response=profile_response, duration_ms=(datetime.now(timezone.utc) - started).total_seconds() * 1000)
            except Exception as exc:
                api_audit_logger.response(event_id, "getProfile", success=False, error=str(exc),
                    duration_ms=(datetime.now(timezone.utc) - started).total_seconds() * 1000)
                raise
                api_audit_logger.response(event_id, "getProfile",
                    success=bool(isinstance(profile_response, dict) and profile_response.get("status")),
                    response=profile_response,
                    duration_ms=(datetime.now(timezone.utc) - started).total_seconds() * 1000)
            except Exception as exc:
                api_audit_logger.response(event_id, "getProfile", success=False, error=str(exc),
                    duration_ms=(datetime.now(timezone.utc) - started).total_seconds() * 1000)
                raise
            if not isinstance(profile_response, dict) or not profile_response.get("status"):
                raise RuntimeError("Angel One login succeeded but profile verification failed.")

            self._client = client
            self._jwt_token = jwt_token
            self._feed_token = feed_token
            self._profile = profile_response.get("data") or {}
            self._connected_at = datetime.now(timezone.utc)
            return {
                "connected": True,
                "client_name": self._profile.get("name"),
                "exchanges": self._profile.get("exchanges"),
                "products": self._profile.get("products"),
            }

    def disconnect(self) -> dict[str, bool]:
        """Close the broker stream and clear in-memory session references."""
        with self._lock:
            websocket = self._websocket
            self._websocket = None
            self._stream_connected = False
            self._stream_thread = None
            self._latest_ticks.clear()
            self._stream_error = None
            self._stream_started_at = None
            self._last_tick_at = None
            self._subscribed_tokens.clear()
            self._stream_mode = None
            self._client = None
            self._profile = None
            self._connected_at = None
            self._jwt_token = None
            self._feed_token = None
            if websocket is not None:
                try:
                    websocket.close_connection()
                except Exception:
                    pass
            return {"disconnected": True}

    def _require_client(self) -> Any:
        if self._client is None:
            raise RuntimeError("Connect Angel One before requesting market data.")
        return self._client

    def start_stream(self, token_list: list[dict[str, Any]], mode: int = 2) -> dict[str, Any]:
        if mode not in {1, 2, 3}:
            raise ValueError("WebSocket mode must be 1 (LTP), 2 (Quote) or 3 (Snap Quote).")
        if not token_list:
            raise ValueError("At least one token group is required.")

        normalized: list[dict[str, Any]] = []
        all_tokens: list[str] = []
        for group in token_list:
            exchange_type = int(group.get("exchangeType", 0))
            tokens = [str(token) for token in group.get("tokens", [])]
            if exchange_type not in {1, 2, 3, 4, 5, 7, 13} or not tokens:
                raise ValueError("Each token group needs a supported exchangeType and at least one token.")
            normalized.append({"exchangeType": exchange_type, "tokens": tokens})
            all_tokens.extend(tokens)

        if not all_tokens or len(all_tokens) > 1000:
            raise ValueError("A stream session may subscribe to between 1 and 1000 tokens.")

        with self._lock:
            if self._jwt_token is None or self._feed_token is None:
                raise RuntimeError("Connect Angel One before starting the live stream.")
            if self._stream_thread and self._stream_thread.is_alive():
                raise RuntimeError("A market-data stream is already running.")

            settings = get_settings()
            websocket = SmartWebSocketV2(
                self._jwt_token, settings.angel_api_key,
                settings.angel_client_code, self._feed_token,
                max_retry_attempt=2, retry_strategy=1, retry_delay=2,
            )
            self._websocket = websocket
            self._stream_error = None
            self._stream_connected = False
            self._stream_started_at = datetime.now(timezone.utc)
            self._last_tick_at = None
            self._subscribed_tokens = all_tokens
            self._stream_mode = mode
            correlation_id = "HTGSTRM01"

            def on_open(wsapp: Any) -> None:
                event_id = api_audit_logger.request("websocket.subscribe", {
                    "correlation_id": correlation_id, "mode": mode, "token_list": normalized
                })
                try:
                    websocket.subscribe(correlation_id, mode, normalized)
                    api_audit_logger.response(event_id, "websocket.subscribe", success=True,
                        response={"state": "SUBSCRIBED"})
                    with self._lock:
                        self._stream_connected = True
                        self._stream_error = None
                except Exception as exc:
                    api_audit_logger.response(event_id, "websocket.subscribe", success=False, error=str(exc))
                    with self._lock:
                        self._stream_connected = False
                        self._stream_error = f"Subscription failed: {exc}"

            def on_data(wsapp: Any, message: Any) -> None:
                if not isinstance(message, dict):
                    return
                token = str(message.get("token") or "")
                if not token:
                    return
                received_at = datetime.now(timezone.utc)
                with self._lock:
                    self._latest_ticks[token] = message
                    self._last_tick_at = received_at
                # The aggregator accepts NSE cash-market ticks only. Other
                # exchange subscriptions remain visible in the raw tick cache.
                candle_aggregator.process_tick(message)

            def on_error(wsapp: Any, error: Any) -> None:
                api_audit_logger.write("response", {
                    "operation": "websocket.event", "success": False, "error": str(error)
                })
                with self._lock:
                    self._stream_connected = False
                    self._stream_error = str(error)

            def on_close(wsapp: Any) -> None:
                with self._lock:
                    self._stream_connected = False

            websocket.on_open = on_open
            websocket.on_data = on_data
            websocket.on_error = on_error
            websocket.on_close = on_close

            def run_socket() -> None:
                try:
                    event_id = api_audit_logger.request("websocket.connect", {
                        "mode": mode, "token_count": len(all_tokens)
                    })
                    started = datetime.now(timezone.utc)
                    websocket.connect()
                    api_audit_logger.response(event_id, "websocket.connect", success=True,
                        response={"state": "RETURNED"},
                        duration_ms=(datetime.now(timezone.utc) - started).total_seconds() * 1000)
                except Exception as exc:
                    api_audit_logger.response(locals().get("event_id", ""), "websocket.connect",
                        success=False, error=str(exc))
                    with self._lock:
                        self._stream_connected = False
                        self._stream_error = str(exc)
                finally:
                    with self._lock:
                        self._stream_connected = False

            self._stream_thread = Thread(
                target=run_socket, name="angel-one-market-stream", daemon=True
            )
            self._stream_thread.start()
            return {
                "state": "CONNECTING",
                "subscribed_tokens": len(all_tokens),
                "mode": mode,
                "message": "WebSocket connection started. Poll stream status and wait for CONNECTED before expecting ticks.",
            }

    def latest_ticks(self) -> dict[str, Any]:
        with self._lock:
            return {
                "ticks": list(self._latest_ticks.values()),
                "count": len(self._latest_ticks),
                "stream_state": self._stream_state(),
                "stream_connected": self._stream_connected,
                "last_tick_at": self._last_tick_at.isoformat() if self._last_tick_at else None,
                "stream_error": self._stream_error,
            }

    def stop_stream(self) -> dict[str, bool]:
        with self._lock:
            if self._websocket is not None:
                self._websocket.close_connection()
            self._stream_connected = False
            return {"stopped": True}

    def market_quote(self, mode: str, exchange_tokens: dict[str, list[str]]) -> dict[str, Any]:
        if mode not in {"LTP", "OHLC", "FULL"}:
            raise ValueError("mode must be LTP, OHLC or FULL.")
        if not exchange_tokens or any(not tokens for tokens in exchange_tokens.values()):
            raise ValueError("At least one exchange and symbol token is required.")
        event_id = api_audit_logger.request("getMarketData", {"mode": mode, "exchange_tokens": exchange_tokens})
        started = datetime.now(timezone.utc)
        try:
            event_id = api_audit_logger.request("getMarketData", {"mode": mode, "exchange_tokens": exchange_tokens})
        started = datetime.now(timezone.utc)
        try:
            response = self._require_client().getMarketData(mode, exchange_tokens)
            api_audit_logger.response(event_id, "getMarketData",
                success=bool(isinstance(response, dict) and response.get("status")), response=response,
                duration_ms=(datetime.now(timezone.utc) - started).total_seconds() * 1000)
        except Exception as exc:
            api_audit_logger.response(event_id, "getMarketData", success=False, error=str(exc),
                duration_ms=(datetime.now(timezone.utc) - started).total_seconds() * 1000)
            raise
            api_audit_logger.response(event_id, "getMarketData",
                success=bool(isinstance(response, dict) and response.get("status")), response=response,
                duration_ms=(datetime.now(timezone.utc) - started).total_seconds() * 1000)
        except Exception as exc:
            api_audit_logger.response(event_id, "getMarketData", success=False, error=str(exc),
                duration_ms=(datetime.now(timezone.utc) - started).total_seconds() * 1000)
            raise
        if not isinstance(response, dict) or not response.get("status"):
            raise RuntimeError("Angel One market quote request failed.")
        return response

    def historical_candles(self, params: dict[str, str]) -> dict[str, Any]:
        event_id = api_audit_logger.request("getCandleData", params)
        started = datetime.now(timezone.utc)
        try:
            event_id = api_audit_logger.request("getCandleData", params)
        started = datetime.now(timezone.utc)
        try:
            response = self._require_client().getCandleData(params)
            api_audit_logger.response(event_id, "getCandleData",
                success=bool(isinstance(response, dict) and response.get("status")), response=response,
                duration_ms=(datetime.now(timezone.utc) - started).total_seconds() * 1000)
        except Exception as exc:
            api_audit_logger.response(event_id, "getCandleData", success=False, error=str(exc),
                duration_ms=(datetime.now(timezone.utc) - started).total_seconds() * 1000)
            raise
            api_audit_logger.response(event_id, "getCandleData",
                success=bool(isinstance(response, dict) and response.get("status")), response=response,
                duration_ms=(datetime.now(timezone.utc) - started).total_seconds() * 1000)
        except Exception as exc:
            api_audit_logger.response(event_id, "getCandleData", success=False, error=str(exc),
                duration_ms=(datetime.now(timezone.utc) - started).total_seconds() * 1000)
            raise
        if not isinstance(response, dict) or not response.get("status"):
            raise RuntimeError("Angel One historical candle request failed.")
        return response

    def place_order(self, order_params: dict[str, Any]) -> dict[str, Any]:
        event_id = api_audit_logger.request("placeOrder", order_params)
        started = datetime.now(timezone.utc)
        try:
            event_id = api_audit_logger.request("placeOrder", order_params)
        started = datetime.now(timezone.utc)
        try:
            response = self._require_client().placeOrder(order_params)
            api_audit_logger.response(event_id, "placeOrder",
                success=bool(isinstance(response, dict) and response.get("status")) or isinstance(response, str),
                response=response, duration_ms=(datetime.now(timezone.utc) - started).total_seconds() * 1000)
        except Exception as exc:
            api_audit_logger.response(event_id, "placeOrder", success=False, error=str(exc),
                duration_ms=(datetime.now(timezone.utc) - started).total_seconds() * 1000)
            raise
            api_audit_logger.response(event_id, "placeOrder",
                success=bool(isinstance(response, dict) and response.get("status")) or isinstance(response, str),
                response=response,
                duration_ms=(datetime.now(timezone.utc) - started).total_seconds() * 1000)
        except Exception as exc:
            api_audit_logger.response(event_id, "placeOrder", success=False, error=str(exc),
                duration_ms=(datetime.now(timezone.utc) - started).total_seconds() * 1000)
            raise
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
        event_id = api_audit_logger.request("orderBook", {})
        started = datetime.now(timezone.utc)
        try:
            event_id = api_audit_logger.request("orderBook", {})
        started = datetime.now(timezone.utc)
        try:
            response = self._require_client().orderBook()
            api_audit_logger.response(event_id, "orderBook",
                success=bool(isinstance(response, dict) and response.get("status")), response=response,
                duration_ms=(datetime.now(timezone.utc) - started).total_seconds() * 1000)
        except Exception as exc:
            api_audit_logger.response(event_id, "orderBook", success=False, error=str(exc),
                duration_ms=(datetime.now(timezone.utc) - started).total_seconds() * 1000)
            raise
            api_audit_logger.response(event_id, "orderBook",
                success=bool(isinstance(response, dict) and response.get("status")), response=response,
                duration_ms=(datetime.now(timezone.utc) - started).total_seconds() * 1000)
        except Exception as exc:
            api_audit_logger.response(event_id, "orderBook", success=False, error=str(exc),
                duration_ms=(datetime.now(timezone.utc) - started).total_seconds() * 1000)
            raise
        if not isinstance(response, dict) or not response.get("status"):
            raise RuntimeError("Angel One order-book verification failed.")
        return response


angel_one_service = AngelOneService()
