# ShareMarket

**Hind Tech Group (HTG)** — personal, single-user NSE equity intraday research and paper-trading workspace.

## Technology

- Frontend: HTML5, CSS3, vanilla JavaScript ES modules, TradingView Lightweight Charts.
- Backend: Python 3.11+, FastAPI, SQLAlchemy.
- Local database: SQLite. Production database: MySQL via PyMySQL.
- Broker: Angel One SmartAPI / SmartWebSocketV2.
- Theme: HTG Medical Green, Light/Dark toggle; no frontend framework migration.

## Current implementation status

- Dashboard, responsive navigation, Medical Green theme, safe read-only settings.
- SQLAlchemy models for instruments, OHLCV candles, scan runs, signals, orders, positions and trade journal.
- NSE equity instrument-master synchronization and Angel One historical candle persistence.
- Deterministic RSI 14, EMA 9/20/50, session VWAP, MACD, ATR and relative volume calculations.
- Initial deterministic BUY/SELL confirmation rules and score ranking; up to 3 per side, never force a signal.
- Lightweight Charts candlestick workspace and history fetch action.
- Risk-based trade-plan calculator, estimated intraday charges/slippage, paper orders, one-position guard and trade journal.
- Initial historical backtest endpoint.
- Live order placement is explicitly blocked unless three server-side gates are deliberately enabled: manual-live permission, verified static IP and verified execution controls, and verified personal authentication. All default to OFF. Public deployment is not safe until private login/session and CSRF protections are implemented. Auto Trading remains OFF. The current order adapter is not production-ready until protective stop placement, partial fills, broker position reconciliation and compliance review are completed.

This is an actively developed foundation. Do not use it for live trading until live feed lifecycle, liquidity/spread checks, full order reconciliation, charge reconciliation, paper-trading validation and compliance gates have passed.

## Local setup

```powershell
python -m venv .venv
.venv\\Scripts\\Activate.ps1
pip install -r backend/requirements.txt
copy .env.example .env
python -m uvicorn backend.app.main:app --reload
```

Open http://127.0.0.1:8000 and http://127.0.0.1:8000/docs.

## Database configuration

Initialize/update schema with Alembic after installing dependencies:

```bash
alembic upgrade head
```


Local SQLite:
`DATABASE_URL=sqlite:///./data/sharemarket.db`

Production MySQL example (server-side only):
`DATABASE_URL=mysql+pymysql://USER:PASSWORD@HOST:3306/DATABASE?charset=utf8mb4`

Never commit .env or broker credentials.

## Main endpoints

- `GET /api/v1/system/status`, `GET /api/v1/system/settings`
- `POST /api/v1/market/instruments/sync`, `GET /api/v1/market/instruments`
- `POST /api/v1/broker/angelone/connect`, `GET /api/v1/broker/angelone/status`
- `POST /api/v1/broker/angelone/market-data/candles` (historical candles; requires verified broker session)
- `GET /api/v1/market/candles`, `POST /api/v1/market/scan`
- `POST /api/v1/analysis/indicators`, `POST /api/v1/analysis/scan/rank`
- `POST /api/v1/trading/plan`, `POST /api/v1/trading/paper/orders`
- `GET /api/v1/trading/positions`, `POST /api/v1/trading/paper/positions/{id}/close`, `GET /api/v1/trading/journal`
- `POST /api/v1/backtest/run`
- `POST /api/v1/trading/live/orders` returns 403 by design until compliance checks are completed.

## Capital and risk defaults

- Starting capital ₹5,000; maximum ₹10,000.
- Risk per trade ₹25–₹50; daily loss limit ₹100.
- One simultaneous position.
- Auto Trading OFF; live orders disabled.

## Tests

```bash
python -m pytest -q
```

## Roadmap

See [docs/development-roadmap.md](docs/development-roadmap.md). Deployment to https://sharemarket.hindtechgroup.co.in is not approved until local and CI verification are complete and you explicitly approve deployment.
