from datetime import datetime, time, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db.session import get_db
from backend.app.models.entities import Candle, Instrument, ScanRun, Signal\nfrom backend.app.services.risk import build_trade_plan
from backend.app.repositories.market_data import MarketDataRepository
from backend.app.services.indicators import calculate_indicators
from backend.app.services.instrument_master import InstrumentMasterService
from backend.app.services.scanner import scan_candidates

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
        if row["high"] < max(row["open"], row["close"], row["low"]) or row["low"] > min(row["open"], row["close"], row["high"]):
            raise HTTPException(status_code=422, detail="Candle OHLC values are inconsistent.")
    count = MarketDataRepository(db).upsert_candles(rows)
    return {"stored": count, "provider": "source-labeled", "received_at": datetime.now(timezone.utc).isoformat()}


@router.get("/candles")
def get_candles(exchange: str, token: str, interval: str, start: datetime, end: datetime, db: Session = Depends(get_db)) -> dict:
    if start >= end:
        raise HTTPException(status_code=422, detail="start must be earlier than end.")
    rows = MarketDataRepository(db).candles(exchange, token, interval, start, end)
    return {"count": len(rows), "items": [{
        "time": int(row.candle_time.replace(tzinfo=timezone.utc).timestamp()) if row.candle_time.tzinfo is None else int(row.candle_time.timestamp()),
        "open": float(row.open), "high": float(row.high), "low": float(row.low),
        "close": float(row.close), "volume": row.volume, "provider": row.provider,
    } for row in rows]}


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

    from datetime import timedelta\n    start = datetime.combine(now_ist.date(), time.min) - timedelta(days=7)
    rows = db.scalars(select(Candle).where(
        Candle.exchange == "NSE",
        Candle.interval == "FIVE_MINUTE",
        Candle.candle_time >= start,
    ).order_by(Candle.symbol_token, Candle.candle_time)).all()

    grouped: dict[str, list[Candle]] = {}
    for candle in rows:
        grouped.setdefault(candle.symbol_token, []).append(candle)

    candidates = []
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
        candidates.append({
            "symbol": instrument.symbol, "symbol_token": token, "exchange": "NSE",
            "timestamp": candle_time.isoformat(), "close": float(latest["close"]),
            "indicators": {key: latest.get(key) for key in (
                "close", "ema_9", "ema_20", "ema_50", "vwap", "rsi_14",
                "macd", "macd_signal", "volume_ratio", "atr_14"
            )},
        })

    result = scan_candidates(candidates)\n    scan = ScanRun(data_provider="ANGEL_ONE", data_status="FRESH" if candidates else "NO_QUALIFIED_DATA", scanned_count=len(grouped), result_count=result["total"])\n    db.add(scan)\n    db.flush()\n    for signal_item in result["buy"] + result["sell"]:\n        db.add(Signal(scan_run_id=scan.id, exchange="NSE", symbol=signal_item["symbol"],\n            symbol_token=signal_item["symbol_token"], direction=signal_item["direction"],\n            last_price=Decimal(str(signal_item["close"])), score=signal_item["score"],\n            reasons=signal_item["reasons"], risks=signal_item["risks"],\n            data_timestamp=datetime.fromisoformat(signal_item["timestamp"])))\n    scan.completed_at = datetime.now(timezone.utc)\n    db.commit()
    result.update({
        "scanned_instruments": len(grouped), "eligible_candidates": len(candidates),
        "data_provider": "Angel One candle store", "data_timestamp": now_ist.isoformat(),
        "note": "Only stored, fresh five-minute candles are scanned. Insufficient or stale data produces no signal.",
    })
    return result
