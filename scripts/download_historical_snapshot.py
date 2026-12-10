from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "historical_test_data"
SYMBOLS = (
    "RELIANCE", "HDFCBANK", "ICICIBANK", "SBIN", "TCS",
    "INFY", "ITC", "LT", "AXISBANK", "BHARTIARTL",
)


def normalize_columns(frame: pd.DataFrame) -> pd.DataFrame:
    data = frame.copy()
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = [str(col[0]).lower() for col in data.columns]
    else:
        data.columns = [str(col).lower() for col in data.columns]
    return data


def download_one(symbol: str, interval: str, period: str) -> tuple[pd.DataFrame, str | None]:
    last_error = None
    for attempt in range(3):
        try:
            frame = yf.download(
                f"{symbol}.NS", period=period, interval=interval,
                auto_adjust=False, progress=False, threads=False,
                timeout=30, multi_level_index=False,
            )
            frame = normalize_columns(frame)
            required = {"open", "high", "low", "close", "volume"}
            if frame.empty or not required.issubset(frame.columns):
                last_error = "Empty response or missing OHLCV columns"
            else:
                frame = frame.dropna(subset=["open", "high", "low", "close"])
                frame = frame[(frame["open"] > 0) & (frame["high"] > 0) & (frame["low"] > 0) & (frame["close"] > 0)]
                if not frame.empty:
                    return frame, None
                last_error = "No valid OHLCV rows after validation"
        except Exception as exc:  # provider/network errors are recorded per symbol
            last_error = f"{type(exc).__name__}: {exc}"
        if attempt < 2:
            time.sleep(2 ** attempt)
    return pd.DataFrame(), last_error


def main() -> int:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    manifest = {
        "source": "Yahoo Finance chart API via yfinance",
        "classification": "HISTORICAL_TEST_DATA_NOT_OFFICIAL_NSE_NOT_LIVE",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "symbols": list(SYMBOLS),
        "datasets": [],
    }

    # Intraday history is limited by Yahoo Finance to a recent rolling window; daily history requests the maximum available period.
    for interval, period in (("5m", "5d"), ("1d", "max")):
        for symbol in SYMBOLS:
            frame, error = download_one(symbol, interval, period)
            record = {
                "symbol": symbol,
                "interval": interval,
                "period_requested": period,
                "rows": int(len(frame)),
                "status": "DOWNLOADED" if not frame.empty else "NO_DATA",
            }
            if not frame.empty:
                frame.insert(0, "symbol", symbol)
                frame.insert(1, "source", "YAHOO_FINANCE_HISTORICAL_TEST_DATA")
                frame.to_csv(OUTPUT / f"{symbol}_{interval}.csv", index_label="timestamp")
                record["first_timestamp"] = str(frame.index.min())
                record["last_timestamp"] = str(frame.index.max())
            else:
                record["error"] = error
            manifest["datasets"].append(record)

    manifest["total_rows"] = sum(item["rows"] for item in manifest["datasets"])
    manifest["successful_datasets"] = sum(item["rows"] > 0 for item in manifest["datasets"])
    (OUTPUT / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))

    if manifest["total_rows"] <= 0:
        raise SystemExit("No historical candles downloaded. Refusing to report a successful data update.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
