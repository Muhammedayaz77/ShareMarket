from __future__ import annotations

from typing import Any

import pandas as pd

from backend.app.services.indicators import calculate_indicators

INDEX_UNIVERSE: dict[str, dict[str, str]] = {
    "nifty50": {
        "key": "nifty50",
        "name": "NIFTY 50",
        "exchange": "NSE",
        "symbol_token": "99926000",
        "trading_symbol": "Nifty 50",
        "exchange_type": "1",
    },
    "sensex": {
        "key": "sensex",
        "name": "SENSEX",
        "exchange": "BSE",
        "symbol_token": "99919000",
        "trading_symbol": "SENSEX",
        "exchange_type": "3",
    },
}


def build_index_analysis(frame: pd.DataFrame, interval: str) -> dict[str, Any]:
    """Build a transparent, price-only index read. Index volume is not meaningful."""
    if len(frame) < 50:
        return {
            "status": "INSUFFICIENT_DATA",
            "candles_available": len(frame),
            "candles_required": 50,
            "direction": "WAIT",
            "score": 0,
            "reasons": ["At least 50 completed candles are required for EMA 50 analysis."],
            "risks": ["Do not create a directional plan from an incomplete candle history."],
        }

    calculated = calculate_indicators(frame)
    latest = calculated.iloc[-1]
    previous = calculated.iloc[-2]
    required = ["ema_9", "ema_20", "ema_50", "rsi_14", "macd", "macd_signal", "atr_14"]
    if any(pd.isna(latest.get(column)) for column in required):
        return {
            "status": "INDICATORS_NOT_READY",
            "candles_available": len(frame),
            "direction": "WAIT",
            "score": 0,
            "reasons": ["Indicator warm-up is incomplete."],
            "risks": ["Wait for more valid candles."],
        }

    close = float(latest["close"])
    ema9, ema20, ema50 = (float(latest[x]) for x in ("ema_9", "ema_20", "ema_50"))
    rsi = float(latest["rsi_14"])
    macd, signal = float(latest["macd"]), float(latest["macd_signal"])
    atr = float(latest["atr_14"])
    score = 0
    reasons: list[str] = []
    risks: list[str] = []

    if close > ema9 > ema20 > ema50:
        score += 30
        reasons.append("Price is above EMA 9, EMA 20 and EMA 50 in bullish order.")
    elif close < ema9 < ema20 < ema50:
        score -= 30
        reasons.append("Price is below EMA 9, EMA 20 and EMA 50 in bearish order.")
    else:
        reasons.append("EMA structure is mixed; trend confirmation is weak.")

    if macd > signal:
        score += 20
        reasons.append("MACD is above its signal line.")
    elif macd < signal:
        score -= 20
        reasons.append("MACD is below its signal line.")

    if rsi >= 55:
        score += 15
        reasons.append("RSI shows positive momentum (55 or higher).")
    elif rsi <= 45:
        score -= 15
        reasons.append("RSI shows negative momentum (45 or lower).")
    else:
        reasons.append("RSI is in the neutral zone.")

    if close > float(previous["close"]):
        score += 5
    elif close < float(previous["close"]):
        score -= 5

    recent = calculated.tail(21).iloc[:-1]
    support = float(recent["low"].min())
    resistance = float(recent["high"].max())
    if close >= resistance:
        reasons.append("Latest close is testing or breaking the recent 20-candle resistance.")
    if close <= support:
        reasons.append("Latest close is testing or breaking the recent 20-candle support.")
    if rsi >= 70:
        risks.append("RSI is overbought; chasing an extended move is risky.")
    elif rsi <= 30:
        risks.append("RSI is oversold; a sharp counter-trend bounce is possible.")
    if atr <= 0 or (atr / close) > 0.012:
        risks.append("Volatility is elevated relative to index price.")
    if abs(score) < 35:
        direction = "WAIT"
        risks.append("Directional evidence is not strong enough for a directional setup.")
    else:
        direction = "BULLISH" if score > 0 else "BEARISH"

    return {
        "status": "READY",
        "interval": interval,
        "candles_available": len(calculated),
        "direction": direction,
        "score": score,
        "score_scale": "-70 to +70; positive is bullish, negative is bearish",
        "last_price": close,
        "change_from_previous_candle": close - float(previous["close"]),
        "indicators": {
            "ema_9": ema9, "ema_20": ema20, "ema_50": ema50,
            "rsi_14": rsi, "macd": macd, "macd_signal": signal,
            "atr_14": atr,
        },
        "levels": {"support": support, "resistance": resistance},
        "observation": (
            "Bullish bias; wait for a confirmed hold or retest before considering a long setup."
            if direction == "BULLISH" else
            "Bearish bias; wait for a confirmed rejection or retest before considering a short setup."
            if direction == "BEARISH" else
            "No clear directional edge. Preserve capital and wait."
        ),
        "reasons": reasons,
        "risks": risks,
        "volume_note": "Index volume is not supplied as traded volume by Angel One; volume-based confirmation is intentionally excluded.",
        "trade_execution": "RESEARCH_ONLY_MANUAL_DECISION_REQUIRED",
    }
