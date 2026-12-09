from datetime import datetime, timezone
import httpx
from backend.app.repositories.market_data import MarketDataRepository

INSTRUMENT_MASTER_URL = "https://margincalculator.angelone.in/OpenAPI_File/files/OpenAPIScripMaster.json"

class InstrumentMasterService:
    def __init__(self, repository: MarketDataRepository):
        self.repository = repository

    async def sync_nse_equities(self) -> dict:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.get(INSTRUMENT_MASTER_URL)
            response.raise_for_status()
            payload = response.json()
        rows = []
        for item in payload:
            if item.get("exch_seg") != "NSE" or item.get("instrumenttype") not in ("", "EQ"):
                continue
            symbol = str(item.get("symbol") or "")
            token = str(item.get("token") or "")
            if not symbol.endswith("-EQ") or not token:
                continue
            rows.append({
                "exchange": "NSE",
                "symbol": symbol.removesuffix("-EQ"),
                "name": item.get("name") or symbol,
                "symbol_token": token,
                "instrument_type": "EQ",
                "expiry": item.get("expiry") or None,
                "lot_size": int(item.get("lotsize") or 1),
                "tick_size": float(item.get("tick_size") or 0.05) / 100,
                "is_active": True,
                "source": "angel_one_instrument_master",
            })
        count = self.repository.upsert_instruments(rows)
        return {"source": "Angel One instrument master", "as_of": datetime.now(timezone.utc).isoformat(), "nse_equities_upserted": count}
