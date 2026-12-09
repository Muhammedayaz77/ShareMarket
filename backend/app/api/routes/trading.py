from decimal import Decimal\nfrom datetime import datetime\nfrom zoneinfo import ZoneInfo
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.app.core.config import get_settings
from backend.app.db.session import get_db
from backend.app.models.entities import Position, TradeJournal\nfrom backend.app.services.risk import remaining_daily_loss
from backend.app.services.paper_trading import close_paper_position, open_paper_position
from backend.app.services.risk import build_trade_plan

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

class ClosePositionRequest(BaseModel):
    exit_price: Decimal = Field(gt=0)
    notes: str | None = None

@router.post("/plan")
def trade_plan(request: PlanRequest, db: Session = Depends(get_db)) -> dict:
    open_count = len(db.scalars(select(Position).where(Position.status == "OPEN")).all())
    try:
        plan = build_trade_plan(request.direction, request.entry, request.stop_loss,
                                request.target, request.requested_risk, open_count)
        return {key: str(value) if isinstance(value, Decimal) else value for key, value in plan.__dict__.items()}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@router.post("/paper/orders")
def place_paper_order(request: PaperOrderRequest, db: Session = Depends(get_db)) -> dict:
    try:
        open_count = len(db.scalars(select(Position).where(Position.status == "OPEN")).all())
        plan = build_trade_plan(request.side, request.reference_price, request.stop_loss,
                                request.target, request.requested_risk, open_count)
        if request.quantity > plan.quantity:
            raise ValueError(f"Requested quantity exceeds risk-approved maximum of {plan.quantity}.")
        return open_paper_position(db, symbol=request.symbol, token=request.symbol_token,
            side=request.side, quantity=request.quantity, price=request.reference_price,
            idempotency_key=request.idempotency_key or str(uuid4()))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/positions")
def positions(db: Session = Depends(get_db)) -> dict:
    rows = db.scalars(select(Position).order_by(Position.opened_at.desc())).all()
    return {"count": len(rows), "items": [{"id": x.id, "symbol": x.symbol, "side": x.side,
        "quantity": x.quantity, "average_price": str(x.average_price), "status": x.status,
        "opened_at": x.opened_at.isoformat()} for x in rows]}

@router.post("/paper/positions/{position_id}/close")
def close_position(position_id: int, request: ClosePositionRequest, db: Session = Depends(get_db)) -> dict:
    try:
        return close_paper_position(db, position_id, request.exit_price, request.notes)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@router.get("/journal")
def journal(db: Session = Depends(get_db)) -> dict:
    rows = db.scalars(select(TradeJournal).order_by(TradeJournal.entry_time.desc()).limit(500)).all()
    return {"count": len(rows), "items": [{"id": x.id, "symbol": x.symbol, "side": x.side,
        "quantity": x.quantity, "entry_price": str(x.entry_price),
        "exit_price": str(x.exit_price) if x.exit_price is not None else None,
        "gross_pnl": str(x.gross_pnl) if x.gross_pnl is not None else None,
        "charges": str(x.charges) if x.charges is not None else None,
        "net_pnl": str(x.net_pnl) if x.net_pnl is not None else None} for x in rows]}

@router.post("/live/orders")
def live_order_blocked() -> dict:
    # Manual live order routing is deliberately unavailable until static-IP/API compliance is verified.
    raise HTTPException(status_code=403, detail="Live order placement is disabled. Verify Angel One static-IP registration, API permissions, order tagging and applicable SEBI/NSE requirements before enabling.")
