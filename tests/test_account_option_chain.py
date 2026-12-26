from datetime import date, timedelta

from backend.app.services.instrument_master import normalize_nifty_options


def test_nifty_option_master_filters_and_normalizes_only_nfo_index_options():
    payload = [
        {"exch_seg":"NFO","instrumenttype":"OPTIDX","name":"NIFTY","symbol":"NIFTY29DEC2626000CE","token":"90001","expiry":"29DEC2026","lotsize":"65","tick_size":"5"},
        {"exch_seg":"NFO","instrumenttype":"OPTIDX","name":"NIFTY","symbol":"NIFTY29DEC2626000PE","token":"90002","expiry":"29DEC2026","lotsize":"65","tick_size":"5"},
        {"exch_seg":"NFO","instrumenttype":"OPTSTK","name":"SBIN","symbol":"SBIN29DEC261000CE","token":"90003","expiry":"29DEC2026"},
        {"exch_seg":"NSE","instrumenttype":"EQ","name":"NIFTY","symbol":"NIFTY-EQ","token":"90004"},
    ]
    rows = normalize_nifty_options(payload)
    assert len(rows) == 2
    assert {row["symbol_token"] for row in rows} == {"90001", "90002"}
    assert all(row["exchange"] == "NFO" and row["instrument_type"] == "OPTIDX" for row in rows)
    assert all(row["name"] == "NIFTY" and row["lot_size"] == 65 for row in rows)


def test_nifty_option_chain_returns_live_quotes_greeks_and_refresh_oi_delta(monkeypatch):
    from fastapi.testclient import TestClient
    from backend.app.main import app
    from backend.app.core.personal_session import issue_session
    from backend.app.core.dependencies import get_angel_one_service
    from backend.app.db.session import SessionLocal, init_db
    from backend.app.models.entities import Instrument, OptionQuoteSnapshot

    init_db()
    expiry = (date.today() + timedelta(days=7)).strftime("%d%b%Y").upper()
    suffix = expiry
    contracts = []
    for strike in (24950, 25000, 25050):
        for side in ("CE", "PE"):
            contracts.append(Instrument(
                exchange="NFO", symbol=f"NIFTY{suffix}{strike}{side}", name="NIFTY",
                symbol_token=f"test-{strike}-{side}", instrument_type="OPTIDX",
                expiry=expiry, lot_size=65, tick_size=0.05, is_active=True,
                source="test",
            ))
    with SessionLocal.begin() as db:
        for item in contracts:
            db.add(item)

    class FakeAngel:
        calls = 0
        def status(self):
            return {"connected": True}
        def market_quote(self, mode, exchange_tokens):
            if "NSE" in exchange_tokens:
                return {"status": True, "data": {"fetched": [{"ltp": 25000}]}}
            self.calls += 1
            return {"status": True, "data": {"fetched": [
                {"symbolToken": token, "ltp": 100+self.calls, "opnInterest": 1000+self.calls,
                 "tradeVolume": 500, "netChange": 1.0, "percentChange": 1.0,
                 "depth": {"buy":[{"price":99}], "sell":[{"price":101}]}}
                for token in exchange_tokens["NFO"]
            ]}}
        def option_greeks(self, underlying, requested_expiry):
            return {"status": True, "data": [
                {"strikePrice": str(strike), "optionType": side, "delta": "0.5",
                 "gamma": "0.01", "theta": "-2.0", "vega": "3.0",
                 "impliedVolatility": "14.0"}
                for strike in (24950,25000,25050) for side in ("CE","PE")
            ]}

    fake = FakeAngel()
    app.dependency_overrides[get_angel_one_service] = lambda: fake
    session_token, csrf_token = issue_session()
    client = TestClient(app)
    client.cookies.set("sharemarket_session", session_token)
    client.cookies.set("sharemarket_csrf", csrf_token)
    try:
        first = client.get(f"/api/v1/broker/angelone/option-chain?expiry={expiry}&strikes_each_side=1")
        assert first.status_code == 200, first.text
        body = first.json()
        assert body["spot"] == 25000
        assert body["atm_strike"] == 25000
        assert len(body["items"]) == 3
        assert body["items"][1]["call"]["moneyness"] == "ATM"
        assert body["items"][0]["call"]["moneyness"] == "ITM"
        assert body["items"][0]["put"]["moneyness"] == "OTM"
        assert body["items"][1]["call"]["delta"] == "0.5"
        assert body["items"][1]["call"]["oi_change_since_last_refresh"] is None
        second = client.get(f"/api/v1/broker/angelone/option-chain?expiry={expiry}&strikes_each_side=1")
        assert second.status_code == 200, second.text
        assert second.json()["items"][1]["call"]["oi_change_since_last_refresh"] == 1
    finally:
        app.dependency_overrides.pop(get_angel_one_service, None)
        with SessionLocal.begin() as db:
            db.query(OptionQuoteSnapshot).filter(OptionQuoteSnapshot.expiry == expiry).delete()
            db.query(Instrument).filter(Instrument.source == "test", Instrument.expiry == expiry).delete()
