from decimal import Decimal
import pandas as pd

from backend.app.services.charges import estimate_intraday_equity_charges
from backend.app.services.indicators import calculate_indicators
from backend.app.services.ranking import score_candidate


def run_backtest(candles: pd.DataFrame, starting_capital: Decimal = Decimal("5000"),
                 risk_per_trade: Decimal = Decimal("25")) -> dict:
    if len(candles) < 60:
        raise ValueError("At least 60 historical candles are required.")
    if starting_capital <= 0 or starting_capital > Decimal("10000"):
        raise ValueError("Starting capital must be between ₹1 and ₹10,000.")
    if risk_per_trade < Decimal("25") or risk_per_trade > Decimal("50"):
        raise ValueError("Risk per trade must be ₹25–₹50.")
    if "timestamp" not in candles.columns:
        raise ValueError("Backtest candles must include timestamps.")

    frame = calculate_indicators(candles).reset_index(drop=True)
    trades: list[dict] = []
    position = None
    equity = starting_capital
    equity_curve = [equity]
    daily_pnl: dict[str, Decimal] = {}
    daily_loss_limit = Decimal("100")
    max_capital = Decimal("10000")

    def close_position(exit_price: Decimal, exit_time: str, reason: str) -> None:
        nonlocal position, equity
        direction = Decimal("1") if position["side"] == "BUY" else Decimal("-1")
        gross = (exit_price - position["entry"]) * position["quantity"] * direction
        charges = estimate_intraday_equity_charges(position["entry"], exit_price, position["quantity"]).total
        net = gross - charges
        trade_day = position["session_date"]
        daily_pnl[trade_day] = daily_pnl.get(trade_day, Decimal("0")) + net
        equity += net
        equity_curve.append(equity)
        trades.append({
            "side": position["side"], "entry": str(position["entry"]), "exit": str(exit_price),
            "quantity": position["quantity"], "gross_pnl": str(gross),
            "charges": str(charges), "net_pnl": str(net),
            "entry_time": position["entry_time"], "exit_time": exit_time, "exit_reason": reason,
        })
        position = None

    for index in range(50, len(frame)):
        bar = frame.iloc[index]
        timestamp = pd.Timestamp(bar["timestamp"])
        session_date = timestamp.date().isoformat()

        if position is not None and position["session_date"] != session_date:
            previous = frame.iloc[index - 1]
            close_position(Decimal(str(previous["close"])), str(previous["timestamp"]), "END_OF_DAY")
            # Never carry an intraday position overnight.

        if position is not None:
            is_long = position["side"] == "BUY"
            stop_hit = bar["low"] <= position["stop"] if is_long else bar["high"] >= position["stop"]
            target_hit = bar["high"] >= position["target"] if is_long else bar["low"] <= position["target"]
            if stop_hit or target_hit:
                # Conservative assumption: stop fills first if both levels touch in one candle.
                exit_price = position["stop"] if stop_hit else position["target"]
                close_position(exit_price, str(bar["timestamp"]), "STOP_LOSS" if stop_hit else "TARGET")
            continue

        if daily_pnl.get(session_date, Decimal("0")) <= -daily_loss_limit:
            continue

        row = {
            key: (None if pd.isna(bar.get(key)) else float(bar.get(key)))
            for key in ("close", "ema_9", "ema_20", "ema_50", "vwap", "rsi_14",
                        "macd", "macd_signal", "volume_ratio", "atr_14")
        }
        signal = score_candidate(row)
        if signal is None or index + 1 >= len(frame):
            continue

        next_bar = frame.iloc[index + 1]
        next_time = pd.Timestamp(next_bar["timestamp"])
        if next_time.date() != timestamp.date():
            continue
        entry = Decimal(str(next_bar["open"]))
        atr = Decimal(str(bar["atr_14"]))
        distance = atr * Decimal("1.5")
        if distance <= 0:
            continue
        available_capital = min(max_capital, max(Decimal("0"), equity))
        quantity = min(int(risk_per_trade / distance), int(available_capital / entry))
        is_long = signal.direction == "BUY"
        stop = entry - distance if is_long else entry + distance
        target = entry + distance * 2 if is_long else entry - distance * 2
        while quantity > 0:
            estimated = estimate_intraday_equity_charges(entry, stop, quantity)
            if distance * quantity + estimated.total <= risk_per_trade:
                break
            quantity -= 1
        if quantity <= 0:
            continue
        position = {
            "side": signal.direction, "entry": entry, "stop": stop, "target": target,
            "quantity": quantity, "session_date": session_date,
            "entry_time": str(next_bar["timestamp"]),
        }

    if position is not None:
        last = frame.iloc[-1]
        close_position(Decimal(str(last["close"])), str(last["timestamp"]), "END_OF_DAY")

    net_values = [Decimal(t["net_pnl"]) for t in trades]
    gross_values = [Decimal(t["gross_pnl"]) for t in trades]
    charge_values = [Decimal(t["charges"]) for t in trades]
    wins = [value for value in net_values if value > 0]
    losses = [value for value in net_values if value < 0]
    gross_profit = sum(wins, Decimal("0"))
    gross_loss = abs(sum(losses, Decimal("0")))
    running_peak = starting_capital
    max_drawdown = Decimal("0")
    for value in equity_curve:
        running_peak = max(running_peak, value)
        if running_peak > 0:
            max_drawdown = max(max_drawdown, (running_peak - value) / running_peak * Decimal("100"))

    return {
        "starting_capital": str(starting_capital),
        "ending_equity": str(equity),
        "trades": trades,
        "closed_trade_count": len(trades),
        "wins": len(wins),
        "losses": len(losses),
        "win_rate_percent": str((Decimal(len(wins)) / Decimal(len(trades)) * 100) if trades else Decimal("0")),
        "gross_pnl": str(sum(gross_values, Decimal("0"))),
        "estimated_charges_and_slippage": str(sum(charge_values, Decimal("0"))),
        "net_pnl": str(sum(net_values, Decimal("0"))),
        "profit_factor": str(gross_profit / gross_loss) if gross_loss else ("Infinity" if gross_profit else "0"),
        "maximum_drawdown_percent": str(max_drawdown),
        "maximum_daily_net_loss": str(min(daily_pnl.values(), default=Decimal("0"))),
        "open_position_at_end": False,
        "methodology": "Signal evaluated on closed candle; entry at next candle open; stop-first if stop and target both touch; estimated Angel One charges/slippage; one position; ₹100 daily loss stop; end-of-day square-off; no overnight positions.",
    }
