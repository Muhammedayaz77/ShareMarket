from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.app.models.entities import Order, Position, TradeJournal
from backend.app.services.charges import estimate_intraday_equity_charges

def open_paper_position(db: Session, *, symbol: str, token: str, side: str, quantity: int,
                        price: Decimal, idempotency_key: str) -> dict:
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
                  request_payload={"price": str(price)}, response_payload={"simulated": True})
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
