from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from datetime import timedelta, time
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.db.session import get_db
from backend.app.models.entities import Instrument, Order, Position, TradeJournal
from backend.app.services.paper_trading import close_paper_position, open_paper_position
from backend.app.services.risk import build_trade_plan, remaining_daily_loss
from backend.app.services.angel_one import AngelOneService
from backend.app.core.dependencies import get_angel_one_service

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
            idempotency_key=idempotency_key, stop_loss=request.stop_loss, target=request.target)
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
def place_manual_live_order(request: LiveOrderRequest, db: Session = Depends(get_db), angel_service: AngelOneService = Depends(get_angel_one_service)) -> dict:
    settings = get_settings()
    if not settings.live_orders_enabled:
        raise HTTPException(status_code=403, detail="Manual live orders are locked. Verify static-IP registration, broker permissions and execution controls, then explicitly enable all server-side safety flags.")
    if settings.auto_trading_enabled:
        raise HTTPException(status_code=403, detail="Manual order endpoint is unavailable while auto trading is enabled.")

    now_ist = datetime.now(ZoneInfo("Asia/Kolkata"))
    if now_ist.time() < time(9, 15) or now_ist.time() > time(15, 30):
        raise HTTPException(status_code=422, detail="Live intraday orders are accepted only during NSE market hours (09:15–15:30 IST).")
    quote_time = request.quote_timestamp
    if quote_time.tzinfo is None:
        quote_time = quote_time.replace(tzinfo=timezone.utc)
    quote_age = (datetime.now(timezone.utc) - quote_time.astimezone(timezone.utc)).total_seconds()
    if quote_age > 60 or quote_age < -5:
        raise HTTPException(status_code=422, detail="Quote is stale or future-dated. Refresh live market data before placing an order.")

    instrument = db.scalar(select(Instrument).where(
        Instrument.exchange == "NSE", Instrument.symbol_token == request.symbol_token,
        Instrument.symbol == request.symbol, Instrument.is_active.is_(True),
    ))
    if instrument is None:
        raise HTTPException(status_code=422, detail="Instrument symbol/token mapping is not verified in the Angel One instrument master.")
    if instrument.tick_size:
        tick = Decimal(instrument.tick_size)
        if (request.limit_price / tick) % 1 != 0:
            raise HTTPException(status_code=422, detail=f"Limit price must align to the instrument tick size of ₹{tick}.")

    existing = db.scalar(select(Order).where(Order.idempotency_key == request.idempotency_key))
    if existing:
        return {"order_id": existing.broker_order_id, "status": existing.status, "duplicate": True}
    open_count = len(db.scalars(select(Position).where(Position.status == "OPEN")).all())
    try:
        _validate_daily_loss(db, request.requested_risk)
        plan = build_trade_plan(request.side, request.limit_price, request.stop_loss,
                                request.target, request.requested_risk, open_count)
        if request.quantity > plan.quantity:
            raise ValueError(f"Requested quantity exceeds risk-approved maximum of {plan.quantity}.")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    params = {
        "variety": "NORMAL", "tradingsymbol": request.symbol + "-EQ",
        "symboltoken": request.symbol_token, "transactiontype": request.side.upper(),
        "exchange": "NSE", "ordertype": "LIMIT", "producttype": "INTRADAY",
        "duration": "DAY", "price": str(request.limit_price), "quantity": str(request.quantity),
        "squareoff": "0", "stoploss": "0", "ordertag": "HTGSHAREMARKET",
    }
    order = Order(symbol=request.symbol, symbol_token=request.symbol_token,
        side=request.side.upper(), quantity=request.quantity, order_type="LIMIT",
        product_type="INTRADAY", status="SUBMITTING", mode="LIVE",
        idempotency_key=request.idempotency_key, request_payload=params, response_payload={})
    db.add(order)
    db.commit()
    db.refresh(order)
    try:
        placed = angel_service.place_order(params)
        order.broker_order_id = placed["order_id"]
        order.status = "SUBMITTED"
        order.response_payload = placed["response"]
        db.commit()
        return {"order_id": placed["order_id"], "status": "SUBMITTED", "verified": False,
                "message": "Broker accepted the request; reconcile order book and position before assuming fill."}
    except Exception as exc:
        order.status = "UNKNOWN"
        order.response_payload = {"error": str(exc), "reconciliation_required": True}
        db.commit()
        raise HTTPException(status_code=502, detail="Broker response is uncertain. Order was not retried automatically; reconcile the Angel One order book before taking further action.") from exc


@router.get("/orders")
def orders(db: Session = Depends(get_db)) -> dict:
    rows = db.scalars(select(Order).order_by(Order.created_at.desc()).limit(200)).all()
    return {"count": len(rows), "items": [{
        "id": x.id, "symbol": x.symbol, "side": x.side, "quantity": x.quantity,
        "status": x.status, "mode": x.mode, "created_at": x.created_at.isoformat(),
    } for x in rows]}


@router.post("/orders/reconcile")
def reconcile_live_orders(db: Session = Depends(get_db), angel_service: AngelOneService = Depends(get_angel_one_service)) -> dict:
    try:
        response = angel_service.order_book()
        broker_orders = response.get("data") or []
        updated = 0
        for broker_order in broker_orders:
            broker_id = str(broker_order.get("orderid") or "")
            if not broker_id:
                continue
            local = db.scalar(select(Order).where(Order.broker_order_id == broker_id))
            if local is None:
                continue
            local.status = str(broker_order.get("orderstatus") or broker_order.get("status") or local.status).upper()
            local.response_payload = broker_order
            updated += 1
        db.commit()
        return {"broker_orders_received": len(broker_orders), "local_orders_updated": updated}
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=502, detail=f"Order-book reconciliation failed: {exc}") from exc
