from datetime import datetime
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
