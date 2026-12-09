# ShareMarket

**A Hind Tech Group (HTG) product** — a personal, single-user NSE equity intraday market intelligence workspace.

## Current development stage: foundation

- HTG-branded responsive ShareMarket dashboard with Medical Green theme, Light/Dark mode, responsive mobile navigation and a settings section.
- Read-only `/api/v1/system/settings` endpoint exposes safe capital/risk defaults without exposing broker credentials.
- FastAPI health and system-status endpoints.
- Initial Angel One SmartAPI adapter for TOTP login, profile verification, quotes, historical candles and WebSocket V2 tick streaming.
- Auto trading is OFF. Live order placement is not implemented.
- Market scanner, technical indicator engine, ranking engine, database persistence, trade journal and trading execution are not yet implemented. Settings currently display backend defaults read-only; they are not editable or database-persisted.

## Technology

- Backend: Python 3.11+, FastAPI, Pydantic Settings
- Frontend: HTML5, CSS3, vanilla JavaScript ES modules
- Database target: SQLite local / MySQL production (persistence layer is not implemented yet)
- Primary market-data provider: Angel One SmartAPI
- NSE public data: secondary reference only; not scraped or treated as an unrestricted live feed

## Security

Never commit .env, API keys, client codes, PINs, TOTP seeds, JWTs, refresh tokens or feed tokens. Keep broker credentials on the backend only. The browser must never receive SmartAPI secrets or session tokens. Configure secrets only in your local untracked .env file or an approved server-side secret store.

## Local setup

```bash
python -m venv .venv
# Windows PowerShell:
.venv\\Scripts\\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -r backend/requirements.txt
copy .env.example .env
python -m uvicorn backend.app.main:app --reload
```

Open http://127.0.0.1:8000 and http://127.0.0.1:8000/docs.

Configure Angel One credentials only in local .env after creating/confirming a SmartAPI app and callback settings in the Angel One developer portal. Then use Connect Angel One in the dashboard. Do not send credentials in chat or commit them to GitHub.

## API endpoints

- GET /api/health and GET /api/v1/health
- GET /api/v1/system/status
- POST /api/v1/broker/angelone/connect
- GET /api/v1/broker/angelone/status
- POST /api/v1/broker/angelone/stream/start
- GET /api/v1/broker/angelone/stream/ticks
- POST /api/v1/broker/angelone/stream/stop
- POST /api/v1/broker/angelone/market-data/quote
- POST /api/v1/broker/angelone/market-data/candles

Broker endpoints require valid Angel One credentials and a working session. They do not place orders. Live broker connectivity has not been verified because no account credentials were supplied.

## Risk defaults

- Initial capital: ₹5,000; maximum capital: ₹10,000
- Risk per trade: ₹25–₹50
- Daily loss limit: ₹100
- Maximum simultaneous positions: 1
- Auto trading: OFF
- Live orders: disabled

## Roadmap

1. Verify Angel One login, instrument master and live market feed.
2. Build instrument and market-data persistence (SQLite first).
3. Implement deterministic RSI, EMA, VWAP, MACD, ATR, volume and price-action calculations.
4. Build NSE equity scanner and transparent 100-point ranking.
5. Add trade-plan generation, current statutory charges and risk validation.
6. Build charts and scanner dashboard.
7. Add manual order flow and order/position reconciliation.
8. Add backtesting and paper trading.
9. Review current Angel One/NSE/SEBI API and retail-algo compliance before any controlled auto-trading work.
10. Deploy to https://sharemarket.hindtechgroup.co.in only after local verification and explicit deployment approval.

## Tests

```bash
python -m pip install -r backend/requirements.txt
python -m pytest -q
```
