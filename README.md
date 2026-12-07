# AyazTradingSystem

Personal NSE equity intraday trading application built with FastAPI, vanilla JavaScript, SQLite (local), MySQL (production), and Angel One SmartAPI.

## Project status

**Stage 1 — Repository foundation.** This repository is the development source of truth. Live deployment and live order execution are not enabled.

## Scope and safety

- Personal, single-user application.
- NSE cash-equity intraday scanning; no options workflow is included in the current scope.
- Scan eligible liquid instruments and return up to 3 BUY and 3 SELL candidates only when deterministic validation criteria are met.
- Manual trading first. Auto trading must remain OFF by default and must not be enabled until paper testing, risk controls, broker permissions, and applicable compliance requirements are verified.
- Never commit API keys, TOTP secrets, passwords, session tokens, or real account data.
- Never fabricate prices, indicators, signals, fills, fees, or trading levels.
- Initial capital assumptions: ₹5,000 starting capital, ₹10,000 maximum capital, ₹25–₹50 planned risk per trade, ₹100 daily loss cap, and one simultaneous position.

## Technology

- Backend: Python 3.11+, FastAPI, Pydantic, Pandas, NumPy
- Frontend: HTML5, CSS3, vanilla JavaScript ES modules
- Charts: TradingView Lightweight Charts
- Database: SQLite for local development; MySQL for production
- Broker integration: Angel One SmartAPI (to be implemented after API/data validation)

## Architecture

See [docs/architecture.md](docs/architecture.md) and [docs/development-roadmap.md](docs/development-roadmap.md).

## Local setup

1. Create and activate a Python virtual environment.
2. Install dependencies with `pip install -r backend/requirements.txt`.
3. Copy `.env.example` to `.env` and set local configuration. Keep `.env` untracked.
4. Run the API from the repository root:

```bash
uvicorn backend.app.main:app --reload
```

5. Open `http://127.0.0.1:8000/docs` for the API docs and `http://127.0.0.1:8000/` for the dashboard shell.

## Current API endpoints

- `GET /api/health` — process health check.
- `GET /api/v1/system/status` — reports configured environment and trading mode; it does not connect to Angel One or place orders.

## Development rules

- Keep market data, indicators, scanning, ranking, risk, execution, persistence, and API layers separate.
- Use type hints, validation, structured logging, and tests.
- Do not implement broker order placement before the risk engine and paper-trading workflow are tested.
- Verify current Angel One, NSE, and SEBI requirements before any live automated execution.
