from __future__ import annotations
import pandas as pd

REQUIRED_COLUMNS = {"open", "high", "low", "close", "volume"}

def calculate_indicators(candles: pd.DataFrame) -> pd.DataFrame:
    missing = REQUIRED_COLUMNS.difference(candles.columns)
    if missing:
        raise ValueError(f"Missing OHLCV columns: {', '.join(sorted(missing))}")
    if candles.empty:
        return candles.copy()
    frame = candles.copy()\n    if "timestamp" in frame.columns:\n        frame = frame.sort_values("timestamp")\n    frame = frame.reset_index(drop=True)
    for column in REQUIRED_COLUMNS:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    if frame[list(REQUIRED_COLUMNS)].isna().any().any():
        raise ValueError("OHLCV data contains missing or non-numeric values.")
    if (frame["high"] < frame["low"]).any() or (frame["volume"] < 0).any():
        raise ValueError("Invalid candle high/low or negative volume.")

    close = frame["close"]
    frame["ema_9"] = close.ewm(span=9, adjust=False, min_periods=9).mean()
    frame["ema_20"] = close.ewm(span=20, adjust=False, min_periods=20).mean()
    frame["ema_50"] = close.ewm(span=50, adjust=False, min_periods=50).mean()

    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    avg_loss = loss.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    relative_strength = avg_gain / avg_loss.where(avg_loss != 0)
    frame["rsi_14"] = 100 - (100 / (1 + relative_strength))
    frame.loc[(avg_loss == 0) & (avg_gain > 0), "rsi_14"] = 100
    frame.loc[(avg_loss == 0) & (avg_gain == 0), "rsi_14"] = 50

    typical = (frame["high"] + frame["low"] + close) / 3
    volume_sum = frame["volume"].cumsum().replace(0, pd.NA)
    frame["vwap"] = (typical * frame["volume"]).cumsum() / volume_sum

    ema12 = close.ewm(span=12, adjust=False, min_periods=12).mean()
    ema26 = close.ewm(span=26, adjust=False, min_periods=26).mean()
    frame["macd"] = ema12 - ema26
    frame["macd_signal"] = frame["macd"].ewm(span=9, adjust=False, min_periods=9).mean()
    frame["macd_histogram"] = frame["macd"] - frame["macd_signal"]

    previous_close = close.shift(1)
    true_range = pd.concat([
        frame["high"] - frame["low"],
        (frame["high"] - previous_close).abs(),
        (frame["low"] - previous_close).abs(),
    ], axis=1).max(axis=1)
    frame["atr_14"] = true_range.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    frame["volume_sma_20"] = frame["volume"].rolling(20, min_periods=20).mean()
    frame["volume_ratio"] = frame["volume"] / frame["volume_sma_20"].replace(0, pd.NA)
    return frame
