from dataclasses import dataclass

@dataclass(frozen=True)
class RankedSignal:
    direction: str
    score: int
    reasons: tuple[str, ...]
    risks: tuple[str, ...]

def score_candidate(row: dict) -> RankedSignal | None:
    required = ("close", "ema_9", "ema_20", "ema_50", "vwap", "rsi_14", "macd", "macd_signal", "volume_ratio", "atr_14")
    if any(row.get(key) is None for key in required):
        return None
    values = {key: float(row[key]) for key in required}
    if any(v != v for v in values.values()):
        return None
    if values["close"] <= 0 or values["atr_14"] <= 0:
        return None

    bullish = (
        values["close"] > values["ema_9"] > values["ema_20"] > values["ema_50"]
        and values["close"] > values["vwap"]
        and 52 <= values["rsi_14"] <= 70
        and values["macd"] > values["macd_signal"]
        and values["volume_ratio"] >= 1.2
    )
    bearish = (
        values["close"] < values["ema_9"] < values["ema_20"] < values["ema_50"]
        and values["close"] < values["vwap"]
        and 30 <= values["rsi_14"] <= 48
        and values["macd"] < values["macd_signal"]
        and values["volume_ratio"] >= 1.2
    )
    if not bullish and not bearish:
        return None

    direction = "BUY" if bullish else "SELL"
    score = 40
    reasons = ["EMA 9/20/50 aligned", "Price confirmed relative to VWAP", "RSI confirms directional momentum", "MACD confirms momentum", "Volume at least 1.2x its 20-candle average"]
    # Additional points make the 100-point model transparent and deterministic.
    score += 20 if (values["rsi_14"] >= 58 if bullish else values["rsi_14"] <= 42) else 10
    score += 20 if values["volume_ratio"] >= 1.8 else 10
    score += 10 if abs(values["macd"] - values["macd_signal"]) / values["close"] >= 0.0005 else 5
    score += 10 if abs(values["close"] - values["vwap"]) / values["close"] >= 0.001 else 5
    risks = ["Signal is invalid if the market-data feed is stale.", "Spread, liquidity and event risk must pass before a trade plan is approved."]
    return RankedSignal(direction, min(score, 100), tuple(reasons), tuple(risks))
