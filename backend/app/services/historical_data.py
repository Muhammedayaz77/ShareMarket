from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy.orm import Session

from backend.app.models.entities import Instrument
from backend.app.repositories.market_data import MarketDataRepository

YAHOO_SYMBOLS = (
    "RELIANCE", "HDFCBANK", "ICICIBANK", "SBIN", "TCS",
    "INFY", "ITC", "LT", "AXISBANK", "BHARTIARTL",
)
INTERVAL_MAP = {"5m": "FIVE_MINUTE", "15m": "FIFTEEN_MINUTE", "1d": "ONE_DAY"}


def _flat_columns(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    if isinstance(result.columns, pd.MultiIndex):
        result.columns = [str(column[0]).lower() for column in result.columns]
    else:
        result.columns = [str(column).lower() for column in result.columns]
    return result


def store_yahoo_history(
    db: Session, symbol: str, frame: pd.DataFrame, interval: str = "5m"
) -> dict[str, Any]:
    """Persist downloaded Yahoo Finance candles as explicitly non-live test data."""
    if interval not in INTERVAL_MAP:
        raise ValueError(f"Unsupported Yahoo interval: {interval}")
    if frame is None or frame.empty:
        return {"symbol": symbol, "stored": 0, "status": "NO_DATA"}

    data = _flat_columns(frame)
    required = {"open", "high", "low", "close", "volume"}
    if not required.issubset(data.columns):
        raise ValueError("Yahoo response is missing OHLCV columns.")

    token = f"YF:{symbol.upper()}"
    repository = MarketDataRepository(db)
    repository.upsert_instruments([{
        "exchange": "NSE",
        "symbol": symbol.upper(),
        "name": f"{symbol.upper()} (Yahoo Finance historical test data)",
        "symbol_token": token,
        "instrument_type": "EQ",
        "is_active": True,
        "source": "YAHOO_FINANCE",
    }])

    rows = []
    for timestamp, candle in data.iterrows():
        values = {key: pd.to_numeric(candle[key], errors="coerce") for key in required}
        if any(pd.isna(value) for value in values.values()):
            continue
        open_price, high, low, close = (Decimal(str(values[key])) for key in ("open", "high", "low", "close"))
        volume = max(0, int(values["volume"]))
        if min(open_price, high, low, close) <= 0:
            continue
        if high < max(open_price, close, low) or low > min(open_price, close, high):
            continue
        candle_time = pd.Timestamp(timestamp)
        if candle_time.tzinfo is None:
            candle_time = candle_time.tz_localize("Asia/Kolkata")
        candle_time = candle_time.tz_convert("UTC").to_pydatetime().replace(tzinfo=None)
        rows.append({
            "exchange": "NSE", "symbol_token": token,
            "interval": INTERVAL_MAP[interval], "candle_time": candle_time,
            "open": open_price, "high": high, "low": low, "close": close,
            "volume": volume, "provider": "YAHOO_FINANCE",
        })

    stored = repository.upsert_candles(rows) if rows else 0
    return {
        "symbol": symbol.upper(), "token": token, "stored": stored,
        "interval": INTERVAL_MAP[interval], "provider": "YAHOO_FINANCE",
        "data_type": "HISTORICAL_TEST_DATA",
        "first_timestamp": rows[0]["candle_time"].isoformat() if rows else None,
        "last_timestamp": rows[-1]["candle_time"].isoformat() if rows else None,
    }


def download_and_store_yahoo_history(
    db: Session, symbols: tuple[str, ...] = YAHOO_SYMBOLS,
    period: str = "30d", interval: str = "5m",
    export_dir: str | Path | None = None,
) -> dict[str, Any]:
    try:
        import yfinance as yf
    except ImportError as exc:
        raise RuntimeError("Install dependencies with: pip install -r backend/requirements.txt") from exc

    if interval not in INTERVAL_MAP:
        raise ValueError("Allowed intervals: 5m, 15m, 1d.")
    if interval in {"5m", "15m"} and period not in {"1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "ytd", "max"}:
        raise ValueError("Invalid Yahoo Finance period.")
    results = []
    for symbol in symbols:
        frame = yf.download(
            f"{symbol}.NS", period=period, interval=interval,
            auto_adjust=False, progress=False, threads=False,
        )
        if export_dir is not None and frame is not None and not frame.empty:
            output_dir = Path(export_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
            export_frame = _flat_columns(frame).copy()
            export_frame.insert(0, "source", "YAHOO_FINANCE_HISTORICAL_TEST_DATA")
            export_frame.insert(1, "symbol", symbol.upper())
            export_frame.to_csv(output_dir / f"{symbol.upper()}_{interval}.csv", index_label="timestamp")
        results.append(store_yahoo_history(db, symbol, frame, interval))
    return {
        "provider": "YAHOO_FINANCE",
        "data_type": "HISTORICAL_TEST_DATA_NOT_LIVE",
        "period": period, "interval": interval,
        "symbols_requested": len(symbols),
        "candles_stored": sum(item["stored"] for item in results),
        "results": results,
        "downloaded_at": datetime.now(timezone.utc).isoformat(),
    }
