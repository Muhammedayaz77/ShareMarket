from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo
from decimal import Decimal
from sqlalchemy import select
from backend.app.models.entities import Order
from sqlalchemy.orm import Session
from backend.app.models.entities import Order, Position, TradeJournal
from backend.app.services.charges import estimate_intraday_equity_charges

def open_paper_position(db: Session, *, symbol: str, token: str, side: str, quantity: int,
                        price: Decimal, idempotency_key: str, stop_loss: Decimal | None = None, target: Decimal | None = None) -> dict:
    side = side.upper()
    if side not in {"BUY", "SELL"} or quantity <= 0 or price <= 0:
        raise ValueError("Invalid paper order parameters.")
    existing_order = db.scalar(select(Order).where(Order.idempotency_key == idempotency_key))
    if existing_order:
        return {"order_id": existing_order.id, "status": existing_order.status, "duplicate": True}
    open_position = db.scalar(select(Position).where(Position.status == "OPEN"))
    if open_position:
        raise ValueError("Only one simultaneous position is allowed.")
    order = Order(symbol=symbol, symbol_token=token, side=side, quantity=quantity,
                  order_type="MARKET_SIMULATED", product_type="INTRADAY", status="FILLED",
                  mode="PAPER", idempotency_key=idempotency_key,
                  request_payload={"price": str(price), "stop_loss": str(stop_loss) if stop_loss else None, "target": str(target) if target else None}, response_payload={"simulated": True})
    position = Position(symbol=symbol, symbol_token=token, side=side, quantity=quantity,
                        average_price=price, status="OPEN")
    db.add(order)
    db.add(position)
    db.commit()
    db.refresh(order)
    db.refresh(position)
    return {"order_id": order.id, "position_id": position.id, "status": order.status, "mode": "PAPER", "duplicate": False}


def close_paper_position(db: Session, position_id: int, exit_price: Decimal, notes: str | None = None) -> dict:
    position = db.scalar(select(Position).where(Position.id == position_id, Position.status == "OPEN"))
    if position is None:
        raise ValueError("Open paper position not found.")
    if exit_price <= 0:
        raise ValueError("Exit price must be positive.")
    entry = Decimal(position.average_price)
    quantity = position.quantity
    direction = Decimal("1") if position.side == "BUY" else Decimal("-1")
    gross = (exit_price - entry) * quantity * direction
    charges = estimate_intraday_equity_charges(entry, exit_price, quantity).total
    net = gross - charges
    position.status = "CLOSED"
    position.closed_at = datetime.now(timezone.utc)
    journal = TradeJournal(symbol=position.symbol, side=position.side, entry_price=entry,
        exit_price=exit_price, quantity=quantity, gross_pnl=gross, charges=charges,
        net_pnl=net, notes=notes, entry_time=position.opened_at, exit_time=position.closed_at)
    db.add(journal)
    db.commit()
    db.refresh(journal)
    return {"journal_id": journal.id, "gross_pnl": str(gross), "charges": str(charges), "net_pnl": str(net), "status": "CLOSED"}


def monitor_paper_position(db: Session, token: str, last_price: Decimal, market_time: datetime) -> dict | None:
    position = db.scalar(select(Position).where(Position.status == "OPEN", Position.symbol_token == token))
    if position is None:
        return None
    order = db.scalar(select(Order).where(
        Order.mode == "PAPER", Order.symbol_token == token
    ).order_by(Order.created_at.desc()))
    if order is None:
        return None
    stop = Decimal(order.request_payload["stop_loss"]) if order.request_payload.get("stop_loss") else None
    target = Decimal(order.request_payload["target"]) if order.request_payload.get("target") else None
    is_long = position.side == "BUY"
    reason = None
    if market_time.astimezone(ZoneInfo("Asia/Kolkata")).time() >= time(15, 30):
        reason = "END_OF_DAY"
    elif stop is not None and ((is_long and last_price <= stop) or (not is_long and last_price >= stop)):
        reason = "STOP_LOSS"
    elif target is not None and ((is_long and last_price >= target) or (not is_long and last_price <= target)):
        reason = "TARGET"
    if reason is None:
        return None
    return {**close_paper_position(db, position.id, last_price, reason), "exit_reason": reason}
