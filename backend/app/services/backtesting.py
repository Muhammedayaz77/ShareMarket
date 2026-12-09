from decimal import Decimal
import pandas as pd
from backend.app.services.indicators import calculate_indicators
from backend.app.services.ranking import score_candidate
from backend.app.services.charges import estimate_intraday_equity_charges

def run_backtest(candles: pd.DataFrame, starting_capital: Decimal = Decimal("5000"),
                 risk_per_trade: Decimal = Decimal("25")) -> dict:
    if len(candles) < 60:
        raise ValueError("At least 60 historical candles are required.")
    frame = calculate_indicators(candles).reset_index(drop=True)
    trades = []
    position = None
    for index in range(50, len(frame) - 1):
        bar = frame.iloc[index]
        if position is not None:
            direction = Decimal("1") if position["side"] == "BUY" else Decimal("-1")
            stop_hit = (bar["low"] <= position["stop"] if direction > 0 else bar["high"] >= position["stop"])
            target_hit = (bar["high"] >= position["target"] if direction > 0 else bar["low"] <= position["target"])
            if stop_hit or target_hit:
                # Conservative fill: if both levels touch in one candle, assume stop loss first.
                exit_price = position["stop"] if stop_hit else position["target"]
                gross = (Decimal(str(exit_price)) - position["entry"]) * position["quantity"] * direction
                charges = estimate_intraday_equity_charges(position["entry"], Decimal(str(exit_price)), position["quantity"]).total
                trades.append({"side": position["side"], "entry": str(position["entry"]), "exit": str(exit_price),
                               "quantity": position["quantity"], "gross_pnl": str(gross),
                               "charges": str(charges), "net_pnl": str(gross - charges)})
                position = None
            continue

        row = {key: (None if pd.isna(bar.get(key)) else float(bar.get(key))) for key in
               ("close", "ema_9", "ema_20", "ema_50", "vwap", "rsi_14", "macd", "macd_signal", "volume_ratio", "atr_14")}
        signal = score_candidate(row)
        if signal is None:
            continue
        next_bar = frame.iloc[index + 1]  # Enter at next candle open; no same-bar lookahead.
        entry = Decimal(str(next_bar["open"]))
        atr = Decimal(str(bar["atr_14"]))
        distance = atr * Decimal("1.5")
        quantity = int(risk_per_trade / distance) if distance > 0 else 0
        quantity = min(quantity, int(starting_capital / entry))
        if quantity <= 0:
            continue
        side = signal.direction
        stop = entry - distance if side == "BUY" else entry + distance
        target = entry + distance * 2 if side == "BUY" else entry - distance * 2
        position = {"side": side, "entry": entry, "stop": stop, "target": target, "quantity": quantity}

    return {"starting_capital": str(starting_capital), "trades": trades, "closed_trade_count": len(trades),
            "net_pnl": str(sum((Decimal(t["net_pnl"]) for t in trades), Decimal("0"))),
            "open_position_at_end": position is not None,
            "methodology": "Deterministic indicators; signal evaluated on closed candle; entry on next candle open; conservative stop-first same-candle fill; estimated costs included."}
