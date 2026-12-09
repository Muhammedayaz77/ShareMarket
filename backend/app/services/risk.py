from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from decimal import Decimal, ROUND_FLOOR
from backend.app.core.config import get_settings
from backend.app.services.charges import estimate_intraday_equity_charges

@dataclass(frozen=True)
class TradePlan:
    quantity: int
    capital_required: Decimal
    gross_risk: Decimal
    estimated_charges_and_slippage: Decimal
    maximum_estimated_loss: Decimal
    reward_risk: Decimal


def build_trade_plan(direction: str, entry: Decimal, stop_loss: Decimal, target: Decimal,
                     requested_risk: Decimal, open_positions: int = 0) -> TradePlan:
    settings = get_settings()
    direction = direction.upper()
    if direction not in {"BUY", "SELL"}:
        raise ValueError("Direction must be BUY or SELL.")
    if min(entry, stop_loss, target, requested_risk) <= 0:
        raise ValueError("Entry, stop loss, target and risk must be positive.")
    if open_positions >= settings.max_simultaneous_positions:
        raise ValueError("Maximum simultaneous position limit reached.")
    if requested_risk < Decimal(str(settings.min_risk_per_trade_inr)) or requested_risk > Decimal(str(settings.max_risk_per_trade_inr)):
        raise ValueError("Requested risk is outside the configured per-trade risk range.")
    if direction == "BUY" and not stop_loss < entry < target:
        raise ValueError("BUY requires stop loss < entry < target.")
    if direction == "SELL" and not target < entry < stop_loss:
        raise ValueError("SELL requires target < entry < stop loss.")

    stop_distance = abs(entry - stop_loss)
    reward = abs(target - entry)
    if reward / stop_distance < Decimal("1.5"):
        raise ValueError("Reward/risk below the minimum 1.5:1 threshold.")
    max_capital = Decimal(str(settings.max_capital_inr))
    initial_capital = Decimal(str(settings.initial_capital_inr))
    capital_cap = min(max_capital, initial_capital)
    qty_by_capital = int((capital_cap / entry).to_integral_value(rounding=ROUND_FLOOR))
    qty_by_risk = int((requested_risk / stop_distance).to_integral_value(rounding=ROUND_FLOOR))
    quantity = min(qty_by_capital, qty_by_risk)
    while quantity > 0:
        charges = estimate_intraday_equity_charges(entry, stop_loss, quantity)
        gross_risk = stop_distance * quantity
        max_loss = gross_risk + charges.total
        if max_loss <= requested_risk and entry * quantity <= capital_cap:
            return TradePlan(quantity, entry * quantity, gross_risk, charges.total, max_loss, reward / stop_distance)
        quantity -= 1
    raise ValueError("No valid quantity fits configured capital and risk after estimated charges/slippage.")


def remaining_daily_loss(realized_daily_pnl: Decimal, daily_limit: Decimal | None = None) -> Decimal:
    limit = daily_limit if daily_limit is not None else Decimal(str(get_settings().daily_loss_limit_inr))
    if limit <= 0:
        return Decimal("0")
    return max(Decimal("0"), limit + min(Decimal("0"), realized_daily_pnl))
