from datetime import datetime, timezone\nfrom decimal import Decimal\nfrom pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.db.session import get_db
from backend.app.repositories.market_data import MarketDataRepository
from backend.app.services.instrument_master import InstrumentMasterService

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
    return {"count": len(rows), "items": [{"symbol": x.symbol, "token": x.symbol_token, "exchange": x.exchange, "name": x.name} for x in rows]}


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
        "time": int(row.candle_time.timestamp()), "open": float(row.open),
        "high": float(row.high), "low": float(row.low), "close": float(row.close),
        "volume": row.volume, "provider": row.provider,
    } for row in rows]}
