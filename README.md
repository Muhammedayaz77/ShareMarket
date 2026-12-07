# AyazTradingSystem

**A Hind Tech Group (HTG) project** — a personal, single-user NSE equity intraday trading workspace.

## Current release: 0.2.0

- HTG-branded responsive dashboard homepage.
- FastAPI health and system status endpoints.
- Angel One SmartAPI integration adapter for TOTP login, profile, full market quotes and historical candles.
- Auto trading remains OFF. Broker order placement is intentionally not implemented in this stage.

## Technology

- Backend: Python 3.11+, FastAPI, Pydantic Settings
- Frontend: HTML5, CSS3, vanilla JavaScript ES modules
- Database: SQLite local / MySQL production (database layer is next)
- Market data: Angel One SmartAPI; NSE public information only as a secondary reference, not scraped

## Security

Never commit `.env`, API keys, client codes, PINs, TOTP seeds, JWTs, refresh tokens or feed tokens. Keep broker credentials on the backend only. The browser must never receive SmartAPI secrets or session tokens.

## Local setup

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -r backend/requirements.txt
copy .env.example .env
uvicorn backend.app.main:app --reload
```

Open `http://127.0.0.1:8000` and `http://127.0.0.1:8000/docs`.

Configure Angel One credentials only in local `.env` after creating/confirming a SmartAPI app and callback settings in the Angel One developer portal. Then use **Connect Angel One** in the dashboard. Do not send credentials in chat or commit them to GitHub.

## API endpoints

- `GET /api/health` and `GET /api/v1/health`
- `GET /api/v1/system/status`
- `POST /api/v1/broker/angelone/connect`
- `GET /api/v1/broker/angelone/status`
- `POST /api/v1/broker/angelone/stream/start` — WebSocket V2 subscription (up to 1,000 tokens per session).
- `GET /api/v1/broker/angelone/stream/ticks` — latest in-memory ticks.
- `POST /api/v1/broker/angelone/stream/stop`.
- `POST /api/v1/broker/angelone/market-data/quote`
- `POST /api/v1/broker/angelone/market-data/candles`

Broker endpoints require credentials and a valid Angel One session. They do not place orders.

## NSE data policy

NSE's website is not treated as a free unrestricted live market-data API. Automated scraping is prohibited by NSE website terms. NSE's AI/MCP data offering is useful for research and delayed reference data, but is not a substitute for a real-time execution feed. See official NSE terms and market-data information pages before any future use.

## Roadmap

See [docs/development-roadmap.md](docs/development-roadmap.md). The sequence is data validation → deterministic indicators → scanner/ranking → risk controls → manual/paper trading → compliance-gated auto trading.
