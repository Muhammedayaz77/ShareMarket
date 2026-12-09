from datetime import datetime, time, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.db.session import get_db
from backend.app.models.entities import Candle, Instrument, Position, ScanRun, Signal
from backend.app.repositories.market_data import MarketDataRepository
from backend.app.services.indicators import calculate_indicators
from backend.app.services.instrument_master import InstrumentMasterService
from backend.app.services.ranking import score_candidate
from backend.app.services.scanner import scan_candidates
from backend.app.services.risk import build_trade_plan
from backend.app.services.angel_one import angel_one_service

router = APIRouter(prefix="/market", tags=["market-data"])


@router.post("/instruments/sync")
async def sync_instruments(db: Session = Depends(get_db)) -> dict:
    try:
        return await InstrumentMasterService(MarketDataRepository(db)).sync_nse_equities()
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Instrument master sync failed: {exc}") from exc


@router.get("/instruments")
def list_instruments(limit: int = 500, db: Session = Depends(get_db)) -> dict:
    if limit < 1 or limit > 2000:
        raise HTTPException(status_code=422, detail="limit must be between 1 and 2000")
    rows = MarketDataRepository(db).list_equity_instruments()[:limit]
    return {"count": len(rows), "items": [
        {"symbol": x.symbol, "token": x.symbol_token, "exchange": x.exchange, "name": x.name}
        for x in rows
    ]}


class CandleRow(BaseModel):
    exchange: str = "NSE"
    symbol_token: str = Field(min_length=1, max_length=32)
    interval: str = Field(min_length=1, max_length=16)
    candle_time: datetime
    open: Decimal = Field(gt=0)
    high: Decimal = Field(gt=0)
    low: Decimal = Field(gt=0)
    close: Decimal = Field(gt=0)
    volume: int = Field(ge=0)
    provider: str = "ANGEL_ONE"


class CandleImportRequest(BaseModel):
    candles: list[CandleRow] = Field(min_length=1, max_length=10000)


@router.post("/candles/import")
def import_candles(request: CandleImportRequest, db: Session = Depends(get_db)) -> dict:
    rows = [row.model_dump() for row in request.candles]
    for row in rows:
        if row["candle_time"].tzinfo is not None:
            row["candle_time"] = row["candle_time"].astimezone(timezone.utc).replace(tzinfo=None)
        if row["high"] < max(row["open"], row["close"], row["low"]) or row["low"] > min(row["open"], row["close"], row["high"]):
            raise HTTPException(status_code=422, detail="Candle OHLC values are inconsistent.")
    count = MarketDataRepository(db).upsert_candles(rows)
    return {"stored": count, "provider": "source-labeled", "received_at": datetime.now(timezone.utc).isoformat()}


@router.get("/candles")
def get_candles(exchange: str, token: str, interval: str, start: datetime, end: datetime, db: Session = Depends(get_db)) -> dict:
    if start >= end:
        raise HTTPException(status_code=422, detail="start must be earlier than end.")
    rows = MarketDataRepository(db).candles(exchange, token, interval, start, end)
    providers = sorted({row.provider for row in rows})
    return {"count": len(rows), "providers": providers,
            "data_type": "HISTORICAL_OR_LIVE_SOURCE_LABELLED", "items": [{
        "time": int(row.candle_time.replace(tzinfo=timezone.utc).timestamp()) if row.candle_time.tzinfo is None else int(row.candle_time.timestamp()),
        "open": float(row.open), "high": float(row.high), "low": float(row.low),
        "close": float(row.close), "volume": row.volume, "provider": row.provider,
    } for row in rows]}


@router.get("/data/status")
def market_data_status(db: Session = Depends(get_db)) -> dict:
    rows = db.execute(select(
        Candle.provider, Candle.interval, func.count(Candle.id),
        func.min(Candle.candle_time), func.max(Candle.candle_time),
    ).group_by(Candle.provider, Candle.interval).order_by(Candle.provider, Candle.interval)).all()
    instruments = db.scalar(select(func.count(Instrument.id)).where(Instrument.is_active.is_(True))) or 0
    return {
        "active_instruments": instruments,
        "datasets": [{
            "provider": provider, "interval": interval, "candle_count": count,
            "first_timestamp": first.isoformat() if first else None,
            "last_timestamp": last.isoformat() if last else None,
            "data_type": "HISTORICAL_TEST_DATA" if provider == "YAHOO_FINANCE" else "BROKER_OR_OTHER_SOURCE",
        } for provider, interval, count, first, last in rows],
    }


@router.post("/scan")
def scan_saved_market_data(db: Session = Depends(get_db)) -> dict:
    now_ist = datetime.now(ZoneInfo("Asia/Kolkata"))
    if now_ist.time() < time(9, 30) or now_ist.time() > time(15, 30):
        return {
            "buy": [], "sell": [], "total": 0, "forced_signals": False,
            "scanned_instruments": 0, "eligible_candidates": 0,
            "data_provider": "Angel One candle store", "data_timestamp": now_ist.isoformat(),
            "note": "Scanner only generates intraday opportunities from 09:30 to 15:30 IST.",
        }

    start = datetime.combine(now_ist.date(), time.min, tzinfo=ZoneInfo("Asia/Kolkata")).astimezone(timezone.utc).replace(tzinfo=None) - timedelta(days=7)
    rows = db.scalars(select(Candle).where(
        Candle.exchange == "NSE",
        Candle.interval == "FIVE_MINUTE",
        Candle.provider.in_(["ANGEL_ONE_HISTORICAL", "ANGEL_ONE_WEBSOCKET"]),
        Candle.candle_time >= start,
    ).order_by(Candle.symbol_token, Candle.candle_time)).all()

    grouped: dict[str, list[Candle]] = {}
    for candle in rows:
        grouped.setdefault(candle.symbol_token, []).append(candle)

    candidates = []
    open_positions = db.scalars(select(Position).where(Position.status == "OPEN")).all()
    open_count = len(open_positions)
    for token, candles in grouped.items():
        if len(candles) < 50:
            continue
        frame = pd.DataFrame([{
            "timestamp": c.candle_time, "open": float(c.open), "high": float(c.high),
            "low": float(c.low), "close": float(c.close), "volume": c.volume,
        } for c in candles])
        calculated = calculate_indicators(frame)
        latest = calculated.iloc[-1].to_dict()
        instrument = db.scalar(select(Instrument).where(
            Instrument.exchange == "NSE", Instrument.symbol_token == token
        ))
        if instrument is None:
            continue
        candle_time = candles[-1].candle_time
        if candle_time.tzinfo is None:
            candle_time = candle_time.replace(tzinfo=ZoneInfo("Asia/Kolkata"))
        age_seconds = (now_ist - candle_time.astimezone(ZoneInfo("Asia/Kolkata"))).total_seconds()
        if age_seconds < -60 or age_seconds > 600:
            continue
        indicators = {key: latest.get(key) for key in (
            "close", "ema_9", "ema_20", "ema_50", "vwap", "rsi_14",
            "macd", "macd_signal", "volume_ratio", "atr_14"
        )}
        ranked = score_candidate(indicators)
        if ranked is None:
            continue
        entry = Decimal(str(latest["close"]))
        atr = Decimal(str(latest["atr_14"]))
        stop = entry - atr * Decimal("1.5") if ranked.direction == "BUY" else entry + atr * Decimal("1.5")
        target = entry + atr * Decimal("3") if ranked.direction == "BUY" else entry - atr * Decimal("3")
        try:
            plan = build_trade_plan(ranked.direction, entry, stop, target, Decimal("25"), open_count)
        except ValueError:
            continue
        candidates.append({
            "symbol": instrument.symbol, "symbol_token": token, "exchange": "NSE",
            "timestamp": candle_time.isoformat(), "close": float(latest["close"]),
            "indicators": indicators,
            "trade_plan": {
                "entry": str(entry), "stop_loss": str(stop), "target_1": str(target),
                "target_2": str(entry + (target-entry) * Decimal("1.5") if ranked.direction == "BUY" else entry - (entry-target) * Decimal("1.5")),
                "quantity": plan.quantity, "capital_required": str(plan.capital_required),
                "maximum_estimated_loss": str(plan.maximum_estimated_loss),
                "reward_risk": str(plan.reward_risk),
            },
            "direction": ranked.direction, "score": ranked.score,
            "reasons": list(ranked.reasons), "risks": list(ranked.risks),
        })

    result = scan_candidates(candidates)
    scan = ScanRun(data_provider="ANGEL_ONE", data_status="FRESH" if candidates else "NO_QUALIFIED_DATA",
                   scanned_count=len(grouped), result_count=result["total"])
    db.add(scan)
    db.flush()
    for item in result["buy"] + result["sell"]:
        db.add(Signal(
            scan_run_id=scan.id, exchange="NSE", symbol=item["symbol"],
            symbol_token=item["symbol_token"], direction=item["direction"],
            last_price=Decimal(str(item["close"])), score=item["score"],
            reasons=item["reasons"], risks=item["risks"],
            data_timestamp=datetime.fromisoformat(item["timestamp"]),
        ))
    scan.completed_at = datetime.now(timezone.utc)
    db.commit()
    result.update({
        "scanned_instruments": len(grouped), "eligible_candidates": len(candidates),
        "data_provider": "Angel One candle store", "data_timestamp": now_ist.isoformat(),
        "note": "Only stored, fresh five-minute candles are scanned. Insufficient or stale data produces no signal.",
    })
    return result


@router.get("/candles/indicators")
def get_candles_with_indicators(exchange: str, token: str, interval: str,
                                start: datetime, end: datetime,
                                db: Session = Depends(get_db)) -> dict:
    if start >= end:
        raise HTTPException(status_code=422, detail="start must be earlier than end.")
    rows = MarketDataRepository(db).candles(exchange, token, interval, start, end)
    if not rows:
        return {"count": 0, "items": [], "provider": None}
    frame = pd.DataFrame([{
        "timestamp": row.candle_time, "open": float(row.open), "high": float(row.high),
        "low": float(row.low), "close": float(row.close), "volume": row.volume,
    } for row in rows])
    calculated = calculate_indicators(frame)
    items = []
    for row in calculated.to_dict(orient="records"):
        timestamp = row["timestamp"]
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        items.append({
            "time": int(timestamp.timestamp()), "open": row["open"], "high": row["high"],
            "low": row["low"], "close": row["close"], "volume": row["volume"],
            "ema_9": None if pd.isna(row["ema_9"]) else float(row["ema_9"]),
            "ema_20": None if pd.isna(row["ema_20"]) else float(row["ema_20"]),
            "ema_50": None if pd.isna(row["ema_50"]) else float(row["ema_50"]),
            "vwap": None if pd.isna(row["vwap"]) else float(row["vwap"]),
            "rsi_14": None if pd.isna(row["rsi_14"]) else float(row["rsi_14"]),
            "macd": None if pd.isna(row["macd"]) else float(row["macd"]),
            "macd_signal": None if pd.isna(row["macd_signal"]) else float(row["macd_signal"]),
            "atr_14": None if pd.isna(row["atr_14"]) else float(row["atr_14"]),
        })
    providers = sorted({row.provider for row in rows})
    return {"count": len(items), "items": items, "providers": providers,
            "data_type": "HISTORICAL_TEST_DATA" if providers and set(providers) == {"YAHOO_FINANCE"} else "SOURCE_LABELLED_MARKET_DATA"}



@router.get("/depth")
def get_market_depth(token: str, db: Session = Depends(get_db)) -> dict:
    instrument = db.scalar(select(Instrument).where(
        Instrument.exchange == "NSE",
        Instrument.symbol_token == token,
        Instrument.is_active.is_(True),
    ))
    if instrument is None:
        raise HTTPException(status_code=404, detail="NSE equity token not found in the synced instrument master.")
    try:
        response = angel_one_service.market_quote("FULL", {"NSE": [token]})
        data = (response.get("data") or {}).get("fetched") or []
        if not data:
            raise RuntimeError("Angel One returned no depth snapshot for this token.")
        quote = data[0]
        depth = quote.get("depth") or {}
        return {
            "symbol": instrument.symbol,
            "token": token,
            "provider": "ANGEL_ONE_SMARTAPI_FULL",
            "status": "LIVE_SNAPSHOT",
            "timestamp": quote.get("exchFeedTime"),
            "ltp": quote.get("ltp"),
            "total_buy_quantity": quote.get("totBuyQuan"),
            "total_sell_quantity": quote.get("totSellQuan"),
            "bids": depth.get("buy") or [],
            "asks": depth.get("sell") or [],
        }
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Angel One market-depth request failed: {exc}") from exc
