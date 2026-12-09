from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from datetime import timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.db.session import get_db
from backend.app.models.entities import Order, Position, TradeJournal
from backend.app.services.paper_trading import close_paper_position, open_paper_position
from backend.app.services.risk import build_trade_plan, remaining_daily_loss
from backend.app.services.angel_one import angel_one_service

router = APIRouter(prefix="/trading", tags=["trading"])


class PlanRequest(BaseModel):
    direction: str
    entry: Decimal = Field(gt=0)
    stop_loss: Decimal = Field(gt=0)
    target: Decimal = Field(gt=0)
    requested_risk: Decimal = Field(gt=0)


class PaperOrderRequest(BaseModel):
    symbol: str = Field(min_length=1, max_length=64)
    symbol_token: str = Field(min_length=1, max_length=32)
    side: str
    quantity: int = Field(gt=0)
    reference_price: Decimal = Field(gt=0)
    stop_loss: Decimal = Field(gt=0)
    target: Decimal = Field(gt=0)
    requested_risk: Decimal = Field(gt=0)
    idempotency_key: str | None = None


class LiveOrderRequest(BaseModel):
    symbol: str = Field(min_length=1, max_length=64)
    symbol_token: str = Field(min_length=1, max_length=32)
    side: str
    quantity: int = Field(gt=0)
    limit_price: Decimal = Field(gt=0)
    stop_loss: Decimal = Field(gt=0)
    target: Decimal = Field(gt=0)
    requested_risk: Decimal = Field(gt=0)
    quote_timestamp: datetime
    idempotency_key: str = Field(min_length=8, max_length=96)


class ClosePositionRequest(BaseModel):
    exit_price: Decimal = Field(gt=0)
    notes: str | None = None


def _daily_realized_pnl(db: Session) -> Decimal:
    today_ist = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    rows = db.scalars(select(TradeJournal).where(TradeJournal.exit_time.is_not(None))).all()
    total = Decimal("0")
    for row in rows:
        if row.exit_time is None:
            continue
        exit_time = row.exit_time
        if exit_time.tzinfo is None:
            exit_time = exit_time.replace(tzinfo=timezone.utc)
        if exit_time.astimezone(ZoneInfo("Asia/Kolkata")).date() == today_ist:
            total += Decimal(row.net_pnl or 0)
    return total


def _validate_daily_loss(db: Session, requested_risk: Decimal) -> Decimal:
    limit = Decimal(str(get_settings().daily_loss_limit_inr))
    remaining = remaining_daily_loss(_daily_realized_pnl(db), limit)
    if remaining <= 0:
        raise ValueError("Daily loss limit reached. No new trades are allowed today.")
    if requested_risk > remaining:
        raise ValueError(f"Requested risk exceeds remaining daily loss allowance of ₹{remaining}.")
    return remaining


@router.post("/plan")
def trade_plan(request: PlanRequest, db: Session = Depends(get_db)) -> dict:
    open_count = len(db.scalars(select(Position).where(Position.status == "OPEN")).all())
    try:
        remaining = _validate_daily_loss(db, request.requested_risk)
        plan = build_trade_plan(request.direction, request.entry, request.stop_loss,
                                request.target, request.requested_risk, open_count)
        return {
            **{key: str(value) if isinstance(value, Decimal) else value for key, value in plan.__dict__.items()},
            "remaining_daily_loss_allowance": str(remaining),
        }
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/paper/orders")
def place_paper_order(request: PaperOrderRequest, db: Session = Depends(get_db)) -> dict:
    try:
        idempotency_key = request.idempotency_key or str(uuid4())
        existing = db.scalar(select(Order).where(Order.idempotency_key == idempotency_key))
        if existing:
            return {"order_id": existing.id, "status": existing.status, "duplicate": True}
        open_count = len(db.scalars(select(Position).where(Position.status == "OPEN")).all())
        _validate_daily_loss(db, request.requested_risk)
        plan = build_trade_plan(request.side, request.reference_price, request.stop_loss,
                                request.target, request.requested_risk, open_count)
        if request.quantity > plan.quantity:
            raise ValueError(f"Requested quantity exceeds risk-approved maximum of {plan.quantity}.")
        return open_paper_position(db, symbol=request.symbol, token=request.symbol_token,
            side=request.side, quantity=request.quantity, price=request.reference_price,
            idempotency_key=idempotency_key)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/positions")
def positions(db: Session = Depends(get_db)) -> dict:
    rows = db.scalars(select(Position).order_by(Position.opened_at.desc())).all()
    return {"count": len(rows), "items": [{
        "id": x.id, "symbol": x.symbol, "side": x.side, "quantity": x.quantity,
        "average_price": str(x.average_price), "status": x.status,
        "opened_at": x.opened_at.isoformat(),
    } for x in rows]}


@router.post("/paper/positions/{position_id}/close")
def close_position(position_id: int, request: ClosePositionRequest, db: Session = Depends(get_db)) -> dict:
    try:
        return close_paper_position(db, position_id, request.exit_price, request.notes)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/journal")
def journal(db: Session = Depends(get_db)) -> dict:
    rows = db.scalars(select(TradeJournal).order_by(TradeJournal.entry_time.desc()).limit(500)).all()
    return {"count": len(rows), "items": [{
        "id": x.id, "symbol": x.symbol, "side": x.side, "quantity": x.quantity,
        "entry_price": str(x.entry_price),
        "exit_price": str(x.exit_price) if x.exit_price is not None else None,
        "gross_pnl": str(x.gross_pnl) if x.gross_pnl is not None else None,
        "charges": str(x.charges) if x.charges is not None else None,
        "net_pnl": str(x.net_pnl) if x.net_pnl is not None else None,
        "exit_time": x.exit_time.isoformat() if x.exit_time else None,
    } for x in rows]}


@router.post("/live/orders")
def live_order_blocked() -> dict:
    raise HTTPException(
        status_code=403,
        detail="Live order placement is disabled. Verify Angel One static-IP registration, API permissions, order tagging and applicable SEBI/NSE requirements before enabling.",
    )


@router.get("/orders")
def orders(db: Session = Depends(get_db)) -> dict:
    rows = db.scalars(select(Order).order_by(Order.created_at.desc()).limit(200)).all()
    return {"count": len(rows), "items": [{
        "id": x.id, "symbol": x.symbol, "side": x.side, "quantity": x.quantity,
        "status": x.status, "mode": x.mode, "created_at": x.created_at.isoformat(),
    } for x in rows]}
