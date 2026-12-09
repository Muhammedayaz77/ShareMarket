from datetime import datetime, timezone
import httpx

from backend.app.repositories.market_data import MarketDataRepository

INSTRUMENT_MASTER_URL = "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"


def normalize_nse_equities(payload: list[dict]) -> list[dict]:
    rows = []
    for item in payload:
        segment = str(item.get("exch_seg") or "").upper()
        if segment not in {"NSE", "NSE_CM"}:
            continue
        instrument_type = str(item.get("instrumenttype") or "").upper()
        if instrument_type not in {"", "EQ"}:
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
            "tick_size": float(item.get("tick_size") or 5) / 100,
            "is_active": True,
            "source": "angel_one_instrument_master",
        })
    return rows


class InstrumentMasterService:
    def __init__(self, repository: MarketDataRepository):
        self.repository = repository

    async def sync_nse_equities(self) -> dict:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.get(INSTRUMENT_MASTER_URL)
            response.raise_for_status()
            payload = response.json()
        rows = normalize_nse_equities(payload)
        count = self.repository.upsert_instruments(rows)
        return {
            "source": "Angel One instrument master",
            "as_of": datetime.now(timezone.utc).isoformat(),
            "nse_equities_upserted": count,
        }
