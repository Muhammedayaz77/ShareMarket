from datetime import datetime, timezone
import ipaddress

import httpx
from zoneinfo import ZoneInfo
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from sqlalchemy import select
from backend.app.db.session import get_db
from backend.app.repositories.market_data import MarketDataRepository
from pydantic import BaseModel, Field, SecretStr

from backend.app.core.config import get_settings
from backend.app.core.personal_session import SESSION_COOKIE, CSRF_COOKIE, issue_session, SESSION_TTL_SECONDS
from backend.app.services.angel_one import AngelOneNotConfiguredError, AngelOneService, angel_one_service
from backend.app.services.credential_vault import CredentialVaultError, get_saved_credentials, save_credentials
from backend.app.models.entities import AppRuntimeSetting, OptionQuoteSnapshot
from backend.app.core.dependencies import get_angel_one_service, get_market_data_repository

router = APIRouter(prefix="/broker/angelone", tags=["broker"])


def normalize_candle_timestamp(value: str) -> datetime:
    """Angel One candle strings without offsets represent exchange-local IST."""
    parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=ZoneInfo("Asia/Kolkata"))
    return parsed.astimezone(timezone.utc).replace(tzinfo=None)


class ConnectRequest(BaseModel):
    pin: SecretStr = Field(min_length=4, max_length=6)


class AngelCredentialsUpdate(BaseModel):
    api_key: SecretStr = Field(min_length=8, max_length=128)
    client_code: SecretStr = Field(min_length=2, max_length=64)
    totp_secret: SecretStr = Field(min_length=16, max_length=128)


@router.get("/settings")
def get_angel_settings() -> dict:
    settings = get_settings()
    try:
        saved = get_saved_credentials()
        status = angel_one_service.status()
    except CredentialVaultError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {
        "configured_fields": status["configured_fields"],
        "configured": status["configured"],
        "credential_source": "encrypted_database" if saved else "backend_environment",
        "storage_ready": bool(settings.angel_credentials_encryption_key),
        "updated_at": None,
    }


@router.put("/settings")
def update_angel_settings(request: AngelCredentialsUpdate) -> dict:
    settings = get_settings()
    if not settings.angel_credentials_encryption_key:
        raise HTTPException(status_code=503, detail="Secure credential storage is not configured. Add ANGEL_CREDENTIALS_ENCRYPTION_KEY to the backend environment first.")
    payload = {
        "api_key": request.api_key.get_secret_value().strip(),
        "client_code": request.client_code.get_secret_value().strip(),
        "totp_secret": request.totp_secret.get_secret_value().replace(" ", "").upper(),
    }
    if not all(payload.values()):
        raise HTTPException(status_code=422, detail="All three Angel One credential fields are required.")
    try:
        save_credentials(payload)
        angel_one_service.disconnect()
        return {
            "updated": True,
            "message": "Angel One credentials encrypted and saved. Connect again using your Angel One MPIN.",
            "configured_fields": {"api_key": True, "client_code": True, "totp_secret": True},
        }
    except CredentialVaultError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    finally:
        payload = {key: "" for key in payload}

class QuoteRequest(BaseModel):
    mode: Literal["LTP", "OHLC", "FULL"] = "FULL"
    exchange_tokens: dict[str, list[str]] = Field(
        min_length=1,
        description='Example: {"NSE": ["3045"]}. Use the official Angel One instrument master token.',
    )


class StreamTokenGroup(BaseModel):
    exchangeType: int = Field(ge=1, le=13)
    tokens: list[str] = Field(min_length=1, max_length=1000)


class StreamStartRequest(BaseModel):
    mode: Literal[1, 2, 3] = 2
    token_list: list[StreamTokenGroup] = Field(min_length=1)


class CandleRequest(BaseModel):
    exchange: Literal["NSE", "BSE"] = "NSE"
    symboltoken: str = Field(min_length=1, max_length=32)
    interval: Literal["ONE_MINUTE", "THREE_MINUTE", "FIVE_MINUTE", "TEN_MINUTE", "FIFTEEN_MINUTE", "THIRTY_MINUTE", "ONE_HOUR", "ONE_DAY"]
    fromdate: datetime
    todate: datetime


@router.get("/account")
def broker_account_snapshot(angel_service: AngelOneService = Depends(get_angel_one_service)) -> dict:
    try:
        return angel_service.account_snapshot()
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Angel One account data request failed: {exc}") from exc


@router.get("/option-chain")
def nifty_option_chain(
    expiry: str | None = None,
    strikes_each_side: int = 10,
    db: Session = Depends(get_db),
    angel_service: AngelOneService = Depends(get_angel_one_service),
) -> dict:
    from datetime import date
    import re
    import time
    from sqlalchemy import select
    from backend.app.models.entities import Instrument

    if not 1 <= strikes_each_side <= 20:
        raise HTTPException(status_code=422, detail="strikes_each_side must be between 1 and 20.")
    if not angel_service.status().get("connected"):
        raise HTTPException(status_code=409, detail="Connect Angel One before loading the live NIFTY option chain.")
    contracts = db.scalars(select(Instrument).where(
        Instrument.exchange == "NFO", Instrument.name == "NIFTY",
        Instrument.instrument_type == "OPTIDX", Instrument.is_active.is_(True),
    )).all()
    if not contracts:
        raise HTTPException(status_code=409, detail="NIFTY option contracts are not synced. Use Sync NIFTY contracts first.")
    expiries = list({str(item.expiry).upper() for item in contracts if item.expiry})
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    def expiry_date(value: str):
        for fmt in ("%d%b%Y", "%d%b%y", "%Y-%m-%d"):
            try:
                return datetime.strptime(value.upper(), fmt).date()
            except ValueError:
                pass
        return date.max
    expiries.sort(key=expiry_date)
    valid_expiries = [value for value in expiries if expiry_date(value) >= today]
    selected_expiry = (expiry or (min(valid_expiries, key=expiry_date) if valid_expiries else None))
    if not selected_expiry or selected_expiry not in expiries or expiry_date(selected_expiry) < today:
        raise HTTPException(status_code=422, detail="Selected NIFTY expiry is invalid or expired. Refresh the NFO contract master.")
    selected = [item for item in contracts if str(item.expiry).upper() == selected_expiry]
    def strike_of(item):
        symbol = item.symbol.upper()
        expiry_prefix = "NIFTY" + str(item.expiry or "").upper()
        if not symbol.startswith(expiry_prefix):
            return None
        contract_suffix = symbol[len(expiry_prefix):]
        match = re.fullmatch(r"([0-9]+(?:[.][0-9]+)?)(CE|PE)", contract_suffix)
        return float(match.group(1)) if match else None
    by_strike = {}
    for item in selected:
        strike = strike_of(item)
        if strike is not None:
            by_strike.setdefault(strike, {})[item.symbol[-2:].upper()] = item
    if not by_strike:
        raise HTTPException(status_code=502, detail="Could not parse NIFTY strikes from the current instrument master.")
    try:
        spot_response = angel_service.market_quote("LTP", {"NSE": ["99926000"]})
        spot_rows = (spot_response.get("data") or {}).get("fetched") or []
        spot = float(spot_rows[0].get("ltp")) if spot_rows and spot_rows[0].get("ltp") is not None else None
        if not spot or spot <= 0:
            raise RuntimeError("NIFTY spot quote is unavailable.")
        strikes = sorted(by_strike)
        atm = min(strikes, key=lambda value: abs(value - spot))
        atm_index = strikes.index(atm)
        chosen = strikes[max(0, atm_index-strikes_each_side):min(len(strikes), atm_index+strikes_each_side+1)]
        chosen_contracts = [by_strike[strike][side] for strike in chosen for side in ("CE", "PE") if side in by_strike[strike]]
        tokens = [item.symbol_token for item in chosen_contracts]
        quotes = {}
        if tokens:
            time.sleep(1.05)
        for batch_index in range(0, len(tokens), 50):
            if batch_index:
                time.sleep(1.05)  # SmartAPI FULL quote is limited to 1 request/second and 50 tokens/request.
            batch = tokens[batch_index:batch_index + 50]
            quote_response = angel_service.market_quote("FULL", {"NFO": batch})
            quotes.update({
                str(item.get("symbolToken")): item
                for item in ((quote_response.get("data") or {}).get("fetched") or [])
            })
        greek_response = angel_service.option_greeks("NIFTY", selected_expiry)
        greek_rows = greek_response.get("data") or []
        greeks = {}
        for item in greek_rows:
            try:
                key = (round(float(item.get("strikePrice")), 2), str(item.get("optionType")).upper())
                greeks[key] = item
            except (TypeError, ValueError):
                continue
        snapshot_time = datetime.now(timezone.utc)
        oi_changes: dict[str, int | None] = {}
        for contract in chosen_contracts:
            quote = quotes.get(contract.symbol_token, {})
            current_oi = quote.get("opnInterest")
            previous = db.scalars(select(OptionQuoteSnapshot).where(
                OptionQuoteSnapshot.symbol_token == contract.symbol_token,
                OptionQuoteSnapshot.expiry == selected_expiry,
            ).order_by(OptionQuoteSnapshot.captured_at.desc()).limit(1)).first()
            oi_changes[contract.symbol_token] = (
                int(current_oi) - int(previous.open_interest)
                if current_oi is not None and previous is not None and previous.open_interest is not None
                else None
            )
            db.add(OptionQuoteSnapshot(
                symbol_token=contract.symbol_token, expiry=selected_expiry,
                strike=strike_of(contract), option_type=contract.symbol[-2:].upper(),
                open_interest=int(current_oi) if current_oi is not None else None,
                ltp=quote.get("ltp"), captured_at=snapshot_time,
            ))
        # Retain 30 days of snapshots for comparison without unbounded growth.
        db.query(OptionQuoteSnapshot).filter(
            OptionQuoteSnapshot.captured_at < snapshot_time.replace(tzinfo=None) - __import__("datetime").timedelta(days=30)
        ).delete(synchronize_session=False)
        db.commit()
        rows = []
        for strike in chosen:
            call = by_strike[strike].get("CE")
            put = by_strike[strike].get("PE")
            def leg(contract, side):
                if contract is None:
                    return None
                quote = quotes.get(contract.symbol_token, {})
                greek = greeks.get((round(strike, 2), side), {})
                intrinsic = max(0.0, spot-strike) if side == "CE" else max(0.0, strike-spot)
                moneyness = "ATM" if strike == atm else ("ITM" if intrinsic > 0 else "OTM")
                return {
                    "symbol": contract.symbol, "token": contract.symbol_token,
                    "ltp": quote.get("ltp"), "change": quote.get("netChange"),
                    "change_percent": quote.get("percentChange"),
                    "volume": quote.get("tradeVolume", greek.get("tradeVolume")),
                    "oi": quote.get("opnInterest"),
                    "oi_change_since_last_refresh": oi_changes.get(contract.symbol_token),
                    "bid": ((quote.get("depth") or {}).get("buy") or [{}])[0].get("price"),
                    "ask": ((quote.get("depth") or {}).get("sell") or [{}])[0].get("price"),
                    "delta": greek.get("delta"), "gamma": greek.get("gamma"),
                    "theta": greek.get("theta"), "vega": greek.get("vega"),
                    "iv": greek.get("impliedVolatility"), "moneyness": moneyness,
                    "lot_size": contract.lot_size,
                }
            rows.append({"strike": strike, "call": leg(call, "CE"), "put": leg(put, "PE")})
        quote_feed_times = [str(item.get("exchFeedTime")) for item in quotes.values() if item.get("exchFeedTime")]
        quote_response_data = quote_response.get("data") or {}
        return {
            "underlying": "NIFTY 50", "spot": spot, "atm_strike": atm,
            "expiry": selected_expiry, "available_expiries": expiries,
            "strikes_each_side": strikes_each_side, "items": rows,
            "provider": "Angel One SmartAPI",
            "data_status": "BROKER_QUOTE_SNAPSHOT" if quotes else "NO_OPTION_QUOTES",
            "quote_coverage": {"received": len(quotes), "requested": len(tokens)},
            "quote_feed_time": quote_feed_times[0] if quote_feed_times else None,
            "spot_feed_time": spot_rows[0].get("exchFeedTime") if spot_rows else None,
            "unfetched": quote_response_data.get("unfetched") or [],
            "received_at": datetime.now(timezone.utc).isoformat(),
            "oi_change_note": "OI change is calculated by this application against its previous saved refresh. First refresh shows unavailable; it is not exchange-day OI change.",
            "greeks_status": "LIVE_API" if greeks else "UNAVAILABLE",
        }
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"NIFTY option-chain request failed: {exc}") from exc


@router.get("/network-info")
def broker_network_info(db: Session = Depends(get_db)) -> dict[str, str | None]:
    """Return the saved server public IP without changing it on page load."""
    row = db.get(AppRuntimeSetting, "angelone_public_ip")
    return {
        "public_ip": row.value if row else None,
        "updated_at": row.updated_at.isoformat() if row and row.updated_at else None,
        "purpose": "saved_server_egress_ip",
        "note": "Register this observed server IP separately with Angel One.",
    }


@router.post("/network-info/refresh")
def refresh_broker_network_info(db: Session = Depends(get_db)) -> dict[str, str | None]:
    """Fetch the current server public IP and persist it."""
    try:
        response = httpx.get("https://api.ipify.org?format=json", timeout=8.0)
        response.raise_for_status()
        public_ip = str(response.json().get("ip") or "").strip()
        ipaddress.ip_address(public_ip)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Could not detect a valid server public IP. The previously saved IP was not changed.") from exc
    row = db.get(AppRuntimeSetting, "angelone_public_ip")
    now = datetime.now(timezone.utc)
    if row is None:
        row = AppRuntimeSetting(key="angelone_public_ip", value=public_ip, updated_at=now)
        db.add(row)
    else:
        row.value = public_ip
        row.updated_at = now
    db.commit()
    db.refresh(row)
    return {
        "public_ip": row.value,
        "updated_at": row.updated_at.isoformat() if row.updated_at else now.isoformat(),
        "message": "Current server public IP saved. Update Angel One's IP whitelist manually if required.",
    }


@router.get("/status")
def broker_status(angel_service: AngelOneService = Depends(get_angel_one_service)) -> dict:
    return angel_service.status()


@router.post("/connect")
def connect_broker(response: Response, request: ConnectRequest, angel_service: AngelOneService = Depends(get_angel_one_service)) -> dict:
    pin = request.pin.get_secret_value()
    try:
        result = angel_service.connect(pin)
        session_token, csrf_token = issue_session()
        secure_cookie = get_settings().app_env.lower() == "production"
        response.set_cookie(SESSION_COOKIE, session_token, max_age=SESSION_TTL_SECONDS, httponly=True, secure=secure_cookie, samesite="lax", path="/")
        response.set_cookie(CSRF_COOKIE, csrf_token, max_age=SESSION_TTL_SECONDS, httponly=False, secure=secure_cookie, samesite="lax", path="/")
        return result
    except AngelOneNotConfiguredError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Angel One connection failed: {exc}") from exc
    finally:
        pin = ""
        request.pin = SecretStr("")


@router.post("/disconnect")
def disconnect_broker(response: Response, angel_service: AngelOneService = Depends(get_angel_one_service)) -> dict:
    result = angel_service.disconnect()
    response.delete_cookie(SESSION_COOKIE, path="/", httponly=True, samesite="lax")
    response.delete_cookie(CSRF_COOKIE, path="/", httponly=False, samesite="lax")
    return result


@router.post("/disconnect")
def disconnect_broker(angel_service: AngelOneService = Depends(get_angel_one_service)) -> dict:
    return angel_service.disconnect()


@router.post("/stream/start")
def start_market_stream(request: StreamStartRequest, angel_service: AngelOneService = Depends(get_angel_one_service)) -> dict:
    try:
        groups = [group.model_dump() for group in request.token_list]
        return angel_service.start_stream(groups, request.mode)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/stream/ticks")
def latest_market_ticks(angel_service: AngelOneService = Depends(get_angel_one_service)) -> dict:
    return angel_service.latest_ticks()


@router.post("/stream/stop")
def stop_market_stream(angel_service: AngelOneService = Depends(get_angel_one_service)) -> dict:
    return angel_service.stop_stream()


@router.post("/market-data/quote")
def market_quote(request: QuoteRequest, angel_service: AngelOneService = Depends(get_angel_one_service)) -> dict:
    try:
        return angel_service.market_quote(request.mode, request.exchange_tokens)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/market-data/candles")
def historical_candles(request: CandleRequest, db: Session = Depends(get_db), angel_service: AngelOneService = Depends(get_angel_one_service), repository: MarketDataRepository = Depends(get_market_data_repository)) -> dict:
    if request.fromdate >= request.todate:
        raise HTTPException(status_code=422, detail="fromdate must be earlier than todate.")
    settings = get_settings()
    _ = settings  # Keep configuration validation in the API process before broker access.
    params = {
        "exchange": request.exchange,
        "symboltoken": request.symboltoken,
        "interval": request.interval,
        "fromdate": request.fromdate.strftime("%Y-%m-%d %H:%M"),
        "todate": request.todate.strftime("%Y-%m-%d %H:%M"),
    }
    try:
        response = angel_service.historical_candles(params)
        raw_rows = response.get("data") or []
        normalized = []
        for row in raw_rows:
            if not isinstance(row, (list, tuple)) or len(row) < 6:
                continue
            candle_time = normalize_candle_timestamp(str(row[0]))
            open_price, high_price, low_price, close_price = map(float, row[1:5])
            if min(open_price, high_price, low_price, close_price) <= 0:
                continue
            if high_price < max(open_price, close_price, low_price) or low_price > min(open_price, close_price, high_price):
                continue
            normalized.append({
                "exchange": request.exchange, "symbol_token": request.symboltoken,
                "interval": request.interval, "candle_time": candle_time,
                "open": open_price, "high": high_price, "low": low_price,
                "close": close_price, "volume": max(0, int(row[5])), "provider": "ANGEL_ONE_HISTORICAL",
            })
        stored = repository.upsert_candles(normalized) if normalized else 0
        response["stored_candles"] = stored
        response["data_provider"] = "Angel One SmartAPI historical candles"
        return response
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
