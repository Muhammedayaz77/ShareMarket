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


def normalize_nifty_options(payload: list[dict]) -> list[dict]:
    """Normalize NIFTY index-option contracts from Angel One's official scrip master."""
    rows = []
    for item in payload:
        if str(item.get("exch_seg") or "").upper() != "NFO":
            continue
        if str(item.get("instrumenttype") or "").upper() != "OPTIDX":
            continue
        if str(item.get("name") or "").upper() != "NIFTY":
            continue
        symbol = str(item.get("symbol") or "").strip()
        token = str(item.get("token") or "").strip()
        expiry = str(item.get("expiry") or "").strip().upper()
        if not token or not expiry or not symbol.endswith(("CE", "PE")):
            continue
        rows.append({
            "exchange": "NFO", "symbol": symbol, "name": "NIFTY",
            "symbol_token": token, "instrument_type": "OPTIDX",
            "expiry": expiry, "lot_size": int(item.get("lotsize") or 0) or 1,
            "tick_size": float(item.get("tick_size") or 5) / 100,
            "is_active": True, "source": "angel_one_instrument_master",
        })
    return rows


class InstrumentMasterService:
    def __init__(self, repository: MarketDataRepository):
        self.repository = repository

    async def _download_master(self) -> list[dict]:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.get(INSTRUMENT_MASTER_URL)
            response.raise_for_status()
            return response.json()

    async def sync_nse_equities(self) -> dict:
        payload = await self._download_master()
        rows = normalize_nse_equities(payload)
        count = self.repository.upsert_instruments(rows)
        return {
            "source": "Angel One instrument master",
            "as_of": datetime.now(timezone.utc).isoformat(),
            "nse_equities_upserted": count,
        }

    async def sync_nifty_options(self) -> dict:
        payload = await self._download_master()
        rows = normalize_nifty_options(payload)
        count = self.repository.upsert_instruments(rows)
        expiries = sorted({row["expiry"] for row in rows})
        return {
            "source": "Angel One official NFO instrument master",
            "as_of": datetime.now(timezone.utc).isoformat(),
            "nifty_option_contracts_upserted": count,
            "expiries": expiries,
        }
