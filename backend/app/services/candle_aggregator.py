from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from threading import RLock
from typing import Any

from backend.app.db.session import SessionLocal
from backend.app.repositories.market_data import MarketDataRepository
from backend.app.services.paper_trading import monitor_paper_position


class CandleAggregator:
    """Aggregate Angel One NSE ticks into completed 1-minute and 5-minute OHLCV candles."""

    def __init__(self) -> None:
        self._states: dict[tuple[str, str, int], dict[str, Any]] = {}
        self._last_daily_volume: dict[str, tuple[object, int]] = {}
        self._lock = RLock()
        self.last_error: str | None = None

    @staticmethod
    def _to_price(raw: Any) -> Decimal:
        # SmartAPI WebSocket prices are represented in paise.
        return Decimal(str(raw)) / Decimal("100")

    def process_tick(self, message: dict[str, Any]) -> None:
        try:
            token = str(message.get("token") or "")
            raw_price = message.get("last_traded_price")
            raw_timestamp = message.get("exchange_timestamp")
            if not token or raw_price is None or raw_timestamp is None:
                return
            if int(message.get("exchange_type", 1)) != 1:
                return

            timestamp = datetime.fromtimestamp(float(raw_timestamp) / 1000, tz=timezone.utc)
            price = self._to_price(raw_price)
            total_volume = max(0, int(message.get("volume_trade_for_the_day") or 0))
            exchange_day = timestamp.date()

            # Daily traded volume resets at the start of each exchange session.
            # On the first observed tick, only add its last-traded quantity; do not
            # incorrectly add the entire day-to-date volume to this partial candle.
            with self._lock:
                previous = self._last_daily_volume.get(token)
                if previous is None or previous[0] != exchange_day:
                    volume_delta = max(0, int(message.get("last_traded_quantity") or 0))
                else:
                    volume_delta = max(0, total_volume - previous[1])
                self._last_daily_volume[token] = (exchange_day, total_volume)

                completed: list[dict] = []
                for interval_seconds in (60, 300):
                    bucket_epoch = int(timestamp.timestamp() // interval_seconds) * interval_seconds
                    key = ("NSE", token, interval_seconds)
                    state = self._states.get(key)
                    if state is None or state["bucket_epoch"] != bucket_epoch:
                        if state is not None:
                            completed.append(self._as_row(state))
                        self._states[key] = {
                            "exchange": "NSE", "symbol_token": token,
                            "interval": "ONE_MINUTE" if interval_seconds == 60 else "FIVE_MINUTE",
                            "bucket_epoch": bucket_epoch,
                            "candle_time": datetime.fromtimestamp(bucket_epoch, tz=timezone.utc).replace(tzinfo=None),
                            "open": price, "high": price, "low": price, "close": price,
                            "volume": volume_delta, "provider": "ANGEL_ONE_WEBSOCKET",
                        }
                    else:
                        state["high"] = max(state["high"], price)
                        state["low"] = min(state["low"], price)
                        state["close"] = price
                        state["volume"] += volume_delta

            if completed:
                with SessionLocal() as db:
                    MarketDataRepository(db).upsert_candles(completed)
            with SessionLocal() as db:
                monitor_paper_position(db, token, price, timestamp)
            self.last_error = None
        except Exception as exc:
            self.last_error = str(exc)

    @staticmethod
    def _as_row(state: dict[str, Any]) -> dict[str, Any]:
        return {key: value for key, value in state.items() if key != "bucket_epoch"}

    def flush(self) -> int:
        with self._lock:
            rows = [self._as_row(value) for value in self._states.values()]
            self._states.clear()
        if not rows:
            return 0
        with SessionLocal() as db:
            return MarketDataRepository(db).upsert_candles(rows)


candle_aggregator = CandleAggregator()
